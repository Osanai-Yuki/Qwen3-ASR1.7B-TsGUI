"""Persistent batch-transcription queue storage.

Single-file store at ``data/queue/queue.json``: the whole queue state
(``{"version", "paused", "items"}``) is rewritten atomically (temp file +
``os.replace``) on every mutation.  A single file keeps frequent reordering
trivial and gives a natural monotonic ``version`` counter the frontend uses
to skip no-op re-renders.

Staged uploads live next to it in ``data/queue/uploads/<id><suffix>`` and are
deleted once an item reaches ``done`` (kept on ``error``/``cancelled`` so the
item can be retried). An incomplete snapshot cannot prove an upload is
disposable. Only the normal task lifecycle removes staged files.
"""
import json
import logging
import os
import re
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger("asr")

# Same id shape as history.py: first 12 hex chars of a UUID4. Rejecting any
# other shape at the storage layer defeats path traversal through staged
# file names regardless of how the id reaches us.
_VALID_ID = re.compile(r"[0-9a-f]{12}")

# Ceiling for the state file itself — a corrupted/oversized queue.json must
# not exhaust memory while parsing.
MAX_QUEUE_FILE_BYTES = 10 * 1024 * 1024  # 10 MiB

STATUSES = {"queued", "running", "done", "error", "cancelled"}
TERMINAL_STATUSES = {"done", "error", "cancelled"}
SORT_KEYS = {"name", "size", "added_at"}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


class QueueStore:
    """Thread-safe persistent queue. All public methods take the lock."""

    def __init__(self, root: Path):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.uploads_dir = self.root / "uploads"
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self._file = self.root / "queue.json"
        self._preserve_snapshot = False
        self._lock = threading.Lock()
        self._state: dict = {"version": 0, "paused": False, "items": []}
        self._load()

    # persistence

    def _load(self) -> None:
        """Recover valid jobs without sweeping uploads or overwriting a damaged snapshot."""
        try:
            if self._file.stat().st_size > MAX_QUEUE_FILE_BYTES:
                raise ValueError("queue.json exceeds size ceiling")
            data = json.loads(self._file.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not isinstance(data.get("items"), list):
                raise ValueError("queue.json must contain an items list")
            items = [
                it for it in data["items"]
                if isinstance(it, dict)
                and isinstance(it.get("id"), str)
                and _VALID_ID.fullmatch(it["id"])
                and isinstance(it.get("status"), str)
                and it["status"] in STATUSES
                and (it.get("staged_name") is None or isinstance(it["staged_name"], str))
            ]
            self._state = {
                "version": int(data.get("version", 0)),
                "paused": bool(data.get("paused", False)),
                "items": items,
            }
        except FileNotFoundError:
            return
        except (OSError, ValueError, TypeError, OverflowError, RecursionError) as e:
            self._preserve_snapshot = True
            logger.warning("Queue unreadable (%s); retaining queue.json and uploads", e)
            return
        skipped = len(data["items"]) - len(items)
        if skipped:
            self._preserve_snapshot = True
            logger.warning("Skipped %d invalid queue entries; retaining snapshot and uploads", skipped)

        recovered = stale_claims = 0
        for it in items:
            if it.get("status") == "running":
                it["status"] = "queued"
                it["error"] = None
                recovered += 1
            # Claims belong to the previous process. Reconciliation restores
            # retry capabilities only if the payload is actually readable.
            if it.get("persistence_state") == "saving":
                it["persistence_state"] = "failed"
                it["temporary_result_available"] = False
                it["can_retry_save"] = False
                stale_claims += 1
        if recovered:
            logger.info("Queue recovery: reset %d running item(s) to queued", recovered)
        if stale_claims:
            logger.info("Queue recovery: released %d stale save claim(s)", stale_claims)

        if (recovered or stale_claims) and not self._preserve_snapshot:
            self._save_locked()

    def _save_locked(self) -> None:
        """Atomic write: temp file in the same dir + os.replace."""
        self._state["version"] += 1
        tmp = self._file.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps(self._state, ensure_ascii=False, indent=1),
            encoding="utf-8",
        )
        if self._preserve_snapshot:
            # Delay archival until a replacement is ready. Never discard the
            # original if the directory cannot be written or the rename fails.
            backup = self.root / f"queue.{_new_id()}.unreadable"
            if not self._file.is_file():
                raise OSError("Cannot archive queue.json")
            self._file.rename(backup)
            self._preserve_snapshot = False
            logger.warning("Preserved original queue as %s", backup.name)
        os.replace(tmp, self._file)

    # helpers

    def _find_locked(self, qid: str) -> dict | None:
        if not isinstance(qid, str) or not _VALID_ID.fullmatch(qid):
            return None
        return next((it for it in self._state["items"] if it["id"] == qid), None)

    def staged_path(self, item: dict) -> Path:
        """Containment-validated absolute path for an item's staged upload."""
        name = item.get("staged_name") or ""
        if not name:
            raise ValueError("no staged file")
        path = (self.uploads_dir / Path(name).name).resolve()
        if path.parent != self.uploads_dir.resolve():
            raise ValueError("invalid staged name")
        return path

    def staged_total_bytes(self) -> int:
        total = 0
        for p in self.uploads_dir.iterdir():
            try:
                if p.is_file():
                    total += p.stat().st_size
            except OSError:
                pass
        return total

    def _unlink_staged(self, item: dict) -> None:
        try:
            self.staged_path(item).unlink(missing_ok=True)
        except (OSError, ValueError):
            pass

    def unlink_staged(self, item: dict) -> None:
        """Public best-effort removal of an item's staged upload."""
        self._unlink_staged(item)

    # public API

    def new_id(self) -> str:
        return _new_id()

    def is_paused(self) -> bool:
        with self._lock:
            return bool(self._state["paused"])

    def set_paused(self, paused: bool) -> None:
        with self._lock:
            self._state["paused"] = bool(paused)
            self._save_locked()

    def snapshot(self) -> dict:
        """Deep-enough copy of the whole state for the API response."""
        with self._lock:
            active = next(
                (it["id"] for it in self._state["items"] if it["status"] == "running"),
                None,
            )
            return {
                "version": self._state["version"],
                "paused": self._state["paused"],
                "active_id": active,
                "items": [dict(it) for it in self._state["items"]],
            }

    def pending_count(self) -> int:
        with self._lock:
            return sum(
                1 for it in self._state["items"]
                if it["status"] not in TERMINAL_STATUSES
            )

    def get(self, qid: str) -> dict | None:
        with self._lock:
            it = self._find_locked(qid)
            return dict(it) if it else None

    def detach_history(self, history_id: str | None = None) -> int:
        """Clear deleted history links while keeping the batch task visible.

        The persistence flags must be reset with the link: leaving
        ``persistence_state="saved"`` on a row whose ``history_id`` is now None
        makes the batch summary claim a durable result that no longer exists,
        and the task page would keep showing a saved state with nothing to open.
        """
        changed = 0
        with self._lock:
            for it in self._state["items"]:
                if it.get("history_id") and (history_id is None or it["history_id"] == history_id):
                    it["history_id"] = None
                    it["error"] = "history_deleted"
                    it["persistence_state"] = "unavailable"
                    it["temporary_result_available"] = False
                    it["can_retry_save"] = False
                    it["save_error"] = None
                    it["attempt_id"] = None
                    it["result_version"] = None
                    changed += 1
            if changed:
                self._save_locked()
        return changed

    def add(self, *, qid: str, filename: str, staged_name: str | None, size: int,
            align: bool, batch_id: str | None = None,
            batch_name: str | None = None, source_path: str | None = None,
            title: str | None = None,
            client_import_id: str | None = None,
            source_mode: str = "upload", root_id: str | None = None) -> dict:
        item = {
            "id": qid,
            "filename": filename or "unknown",
            "title": title or Path(filename or "transcript").stem or "transcript",
            "batch_id": batch_id,
            "batch_name": batch_name,
            "source_path": source_path,
            "source_mode": source_mode if source_mode in ("upload", "reference") else "upload",
            "root_id": root_id,
            "staged_name": staged_name,
            "size": int(size),
            "align": bool(align),
            "status": "queued",
            "integrity": None,
            "missing_ranges": [],
            "alignment_fallback": False,
            "history_id": None,
            "error": None,
            # Attempt/persistence identity.  ``attempt_id`` is minted when a
            # real execution starts (begin_attempt) and is what a save retry
            # must reuse; ``persistence_state`` is orthogonal to ``status`` so
            # "transcription finished" and "the text reached durable storage"
            # are never conflated.
            "attempt_id": None,
            "result_version": None,
            "persistence_state": "unavailable",
            "temporary_result_available": False,
            "can_retry_save": False,
            "save_error": None,
            "client_import_id": client_import_id,
            "added_at": _now_iso(),
            "finished_at": None,
            "export_state": "pending",
            "export_paths": [],
            "export_error": None,
            "summary_state": "pending",
            "summary_error": None,
        }
        with self._lock:
            previous_version = self._state["version"]
            self._state["items"].append(item)
            try:
                self._save_locked()
            except Exception:
                # A rejected enqueue must not be picked up by the worker.
                self._state["items"].pop()
                self._state["version"] = previous_version
                raise
        return dict(item)

    def begin_attempt(self, qid: str) -> dict | None:
        """Mint a fresh ``attempt_id`` for the execution about to start.

        A retry (re-process from the original file) must produce a *new*
        attempt, so any previous attempt id is replaced.  The reserved
        ``result_version`` is filled in by the caller (which has to consult
        the history store for the task's version counter) via
        :meth:`set_attempt_version`.
        """
        with self._lock:
            it = self._find_locked(qid)
            if it is None:
                return None
            it["attempt_id"] = _new_id()
            it["result_version"] = None
            it["persistence_state"] = "pending"
            it["temporary_result_available"] = False
            it["can_retry_save"] = False
            it["save_error"] = None
            self._save_locked()
            return dict(it)

    def set_attempt_version(self, qid: str, version: int) -> bool:
        with self._lock:
            it = self._find_locked(qid)
            if it is None:
                return False
            it["result_version"] = int(version)
            self._save_locked()
            return True

    def try_claim_save(self, qid: str, attempt_id: str) -> str:
        """Atomically claim the right to save one attempt.

        Returns ``"claimed"`` to exactly one caller, ``"conflict"`` when another
        caller already holds the claim, and ``"absent"`` when the item does not
        exist or the attempt does not match.  Without this, two overlapping save
        requests both pass the ``history_id is None`` check and both commit,
        producing two history records for one attempt.
        """
        with self._lock:
            it = self._find_locked(qid)
            if it is None or it.get("attempt_id") != attempt_id:
                return "absent"
            state = it.get("persistence_state")
            if state == "saving":
                return "conflict"
            if state in ("saved", "pending", "unavailable"):
                return "conflict"
            it["persistence_state"] = "saving"
            self._save_locked()
            return "claimed"

    def release_save_claim(self, qid: str, *, failed: bool, attempt_id: str | None = None) -> bool:
        """Give the claim back so a failed save can be retried."""
        with self._lock:
            it = self._find_locked(qid)
            if it is None:
                return False
            if attempt_id is not None and it.get("attempt_id") != attempt_id:
                return False
            if it.get("persistence_state") != "saving":
                return False
            it["persistence_state"] = "failed" if failed else "saved"
            self._save_locked()
            return True

    def requeue_for_reprocess(self, qid: str) -> str:
        """Atomically move a retryable item back to ``queued``.

        Returns ``"queued"``, ``"absent"``, ``"not_retryable"`` or
        ``"saving"``.  Refusing a retry while a save claim is held is what
        stops a re-process from racing the save: otherwise the late save
        rewrites the fresh attempt back to ``done`` and deletes its source.
        """
        with self._lock:
            it = self._find_locked(qid)
            if it is None:
                return "absent"
            if it.get("status") not in ("error", "cancelled"):
                return "not_retryable"
            if it.get("persistence_state") == "saving":
                return "saving"
            it["status"] = "queued"
            it["error"] = None
            it["finished_at"] = None
            it["attempt_id"] = None
            it["result_version"] = None
            it["persistence_state"] = "unavailable"
            it["temporary_result_available"] = False
            it["can_retry_save"] = False
            it["save_error"] = None
            self._save_locked()
            return "queued"

    def commit_save(
        self,
        qid: str,
        attempt_id: str,
        history_id: str,
        *,
        intended_status: str,
        result: dict | None = None,
    ) -> bool:
        """Attach a committed history record to the still-current attempt.

        The save ran outside the lock; before reporting success it must prove
        nobody re-processed or deleted the task meanwhile.  Returns False when
        the attempt/claim is no longer ours, so a late save cannot overwrite
        newer ownership.
        """
        if intended_status not in STATUSES:
            return False
        with self._lock:
            it = self._find_locked(qid)
            if it is None or it.get("attempt_id") != attempt_id:
                return False
            if it.get("persistence_state") != "saving":
                return False
            it["status"] = intended_status
            it["history_id"] = history_id
            it["error"] = None
            if result:
                it["integrity"] = result.get("integrity", it.get("integrity"))
                it["missing_ranges"] = result.get("missing_ranges", it.get("missing_ranges", []))
                it["alignment_fallback"] = bool(result.get("alignment_fallback", it.get("alignment_fallback", False)))
            if intended_status in TERMINAL_STATUSES:
                it["finished_at"] = _now_iso()
            it["persistence_state"] = "saved"
            it["temporary_result_available"] = False
            it["can_retry_save"] = False
            it["save_error"] = None
            self._save_locked()
            return True

    def set_persistence(
        self,
        qid: str,
        *,
        state: str,
        history_id: str | None = None,
        attempt_id: str | None = None,
        temporary: bool = False,
        can_retry_save: bool = False,
        save_error: str | None = None,
        integrity: str | None = None,
    ) -> bool:
        """Update only the persistence fields, leaving ``status`` alone."""
        if state not in ("pending", "saved", "failed", "unavailable", "saving"):
            return False
        with self._lock:
            it = self._find_locked(qid)
            if it is None:
                return False
            it["persistence_state"] = state
            if history_id is not None:
                it["history_id"] = history_id
            if attempt_id is not None:
                it["attempt_id"] = attempt_id
            it["temporary_result_available"] = bool(temporary)
            it["can_retry_save"] = bool(can_retry_save)
            it["save_error"] = save_error
            if integrity:
                it["integrity"] = integrity
            self._save_locked()
            return True

    def set_export(self, qid: str, state: str, *, paths: list | None = None,
                   error: str | None = None) -> bool:
        if state not in ("pending", "done", "failed", "skipped"):
            return False
        with self._lock:
            it = self._find_locked(qid)
            if it is None:
                return False
            it["export_state"] = state
            it["export_paths"] = list(paths or [])
            it["export_error"] = error
            self._save_locked()
            return True

    def set_summary(self, qid: str, state: str, error: str | None = None) -> bool:
        if state not in ("pending", "done", "failed", "skipped"):
            return False
        with self._lock:
            it = self._find_locked(qid)
            if it is None:
                return False
            it["summary_state"] = state
            it["summary_error"] = error
            self._save_locked()
            return True

    def set_status(self, qid: str, status: str, *, history_id: str | None = None,
                   error: str | None = None, clear_history: bool = False,
                   result: dict | None = None) -> bool:
        if status not in STATUSES:
            return False
        with self._lock:
            it = self._find_locked(qid)
            if it is None:
                return False
            it["status"] = status
            if clear_history:
                it["history_id"] = None
            elif history_id is not None:
                it["history_id"] = history_id
            if result:
                it["integrity"] = result.get("integrity", it.get("integrity"))
                it["missing_ranges"] = result.get("missing_ranges", it.get("missing_ranges", []))
                it["alignment_fallback"] = bool(result.get("alignment_fallback", it.get("alignment_fallback", False)))
            if status in ("queued", "running"):
                # retry / new attempt / slot-busy release: wipe stale failure
                # metadata.  A retry is a *new* execution, so the previous
                # attempt id must not survive to be mistaken for this run's.
                it["error"] = None
                it["finished_at"] = None
                if status == "queued":
                    it["attempt_id"] = None
                    it["result_version"] = None
                    it["persistence_state"] = "unavailable"
                    it["temporary_result_available"] = False
                    it["can_retry_save"] = False
                    it["save_error"] = None
            else:
                it["error"] = error
                if status in TERMINAL_STATUSES:
                    it["finished_at"] = _now_iso()
            self._save_locked()
            return True

    def next_queued(self) -> dict | None:
        with self._lock:
            it = next(
                (it for it in self._state["items"] if it["status"] == "queued"),
                None,
            )
            return dict(it) if it else None

    def reorder(self, ids: list[str]) -> bool:
        """Rearrange queued items into the given id order.

        Only status=queued items participate; running/terminal items keep
        their positions. ``ids`` must be exactly the current queued ids
        (a permutation), otherwise the call is rejected — the store is the
        authority, the frontend restriction is cosmetic.
        """
        with self._lock:
            queued = [it for it in self._state["items"] if it["status"] == "queued"]
            if sorted(ids) != sorted(it["id"] for it in queued):
                return False
            by_id = {it["id"]: it for it in queued}
            replacement = iter(by_id[i] for i in ids)
            self._state["items"] = [
                next(replacement) if it["status"] == "queued" else it
                for it in self._state["items"]
            ]
            self._save_locked()
            return True

    def sort_by(self, key: str, desc: bool = False) -> bool:
        """One-shot rule sort of the queued items (same fixed-slot scheme)."""
        if key not in SORT_KEYS:
            return False
        key_fn = {
            "name": lambda it: (it.get("filename") or "").lower(),
            "size": lambda it: it.get("size", 0),
            "added_at": lambda it: it.get("added_at") or "",
        }[key]
        with self._lock:
            queued = [it for it in self._state["items"] if it["status"] == "queued"]
            queued.sort(key=key_fn, reverse=desc)
            replacement = iter(queued)
            self._state["items"] = [
                next(replacement) if it["status"] == "queued" else it
                for it in self._state["items"]
            ]
            self._save_locked()
            return True

    def remove(self, qid: str) -> dict | None:
        """Remove a non-running item and its staged file."""
        with self._lock:
            it = self._find_locked(qid)
            if it is None or it["status"] == "running":
                return None
            self._state["items"].remove(it)
            self._unlink_staged(it)
            self._save_locked()
            return dict(it)

    def clear_finished(self) -> int:
        """Drop completed items only; failed and cancelled items stay actionable.

        A transcription whose *save* failed also carries ``status == "done"``,
        but its text only exists as a recoverable payload — dropping it here
        would destroy the only readable copy.  Those stay until the user
        re-saves or explicitly deletes them.
        """
        with self._lock:
            finished = [
                it for it in self._state["items"]
                if it["status"] == "done"
                and it.get("persistence_state") != "failed"
                and it.get("save_error") != "history_save_failed"
            ]
            finished_ids = {it["id"] for it in finished}
            for it in finished:
                self._unlink_staged(it)
            self._state["items"] = [
                it for it in self._state["items"]
                if it["id"] not in finished_ids
            ]
            self._save_locked()
            return len(finished)
