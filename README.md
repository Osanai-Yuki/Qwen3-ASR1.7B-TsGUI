# Qwen3-ASR-Ts GUI · Local audio and video transcription

**English** · [简体中文](README.zh-CN.md) · [Changelog](CHANGELOG.md)

Qwen3-ASR-Ts GUI is a Windows graphical interface for the Qwen3-ASR model. Use it to transcribe interviews, subtitle videos or process a folder of meeting recordings.

By default, the app runs `Qwen3-ASR-1.7B-Q8_0` (Q8 quantization) through llama.cpp. Once the models and dependencies are in place, transcription, alignment and optional summaries run locally.

[Setup](#start) · [First transcript](#first) · [Folder batches](#batch) · [Recovery](#recovery) · [Developer guide](#dev) · [API](#api)

| What do you want to do? | Where to start in the Chinese UI |
|---|---|
| Try a file or import several at once | **新建转写** (New transcription). Select files, pick a folder or drop media. |
| Process a local directory and write named files automatically | **工作台** (Workbench). Approve a folder, scan, select files and configure export. |
| Check progress, pause, cancel or retry | **任务中心** (Tasks). Inspect each file in its batch. |
| Find a past recording, resume reading or download subtitles | **结果库** (Library). Search, then open the reader. |

<a id="start"></a>

## Setup and launch

### 1. Prepare the runtime

Use Windows 10 or 11 with an NVIDIA GPU and a driver compatible with your CUDA build. For a source installation, install [Miniconda](https://docs.conda.io/en/latest/miniconda.html) or Anaconda, Node.js and npm. Node.js 24 is recommended. Frontend CI uses Node.js 22. The desktop window also needs WebView2.

**Using a packaged build?** Check `bin/` and `models/` beside the executable, make sure `ffmpeg` and `ffprobe` are on PATH, then run `asr-app.exe` or `asr-shell.exe`. You can skip the source installation and frontend build.

### 2. Get the source and models

Download and extract the repository ZIP or clone it with Git. All paths below are relative to the repository root.

```powershell
git clone https://github.com/Osanai-Yuki/Qwen3-ASR1.7B-TsGUI.git
Set-Location Qwen3-ASR1.7B-TsGUI
```

The repository and setup script omit model weights and the inference runtime. Extract `llama-server.exe` and its companion DLLs from a [Windows CUDA build of llama.cpp](https://github.com/ggml-org/llama.cpp/releases) into `bin/`. Download both Q8_0 files from [Qwen3-ASR-1.7B-GGUF](https://huggingface.co/ggml-org/Qwen3-ASR-1.7B-GGUF/tree/main) and keep the exact filenames.

```text
bin/
  llama-server.exe
  *.dll
models/asr/
  Qwen3-ASR-1.7B-Q8_0.gguf
  mmproj-Qwen3-ASR-1.7B-Q8_0.gguf
```

The second GGUF is the audio projector. The default recognizer requires both files. You can transcribe without an aligner or a summary model.

### 3. Launch from source

Open PowerShell at the repository root with `conda` available. On the first run, let setup finish before starting the app.

```powershell
.\setup.bat
.\start.bat
```

`setup.bat` creates or updates the `qwen3asr` environment, installs Python 3.13, FFmpeg and project dependencies, then checks local files. `start.bat` builds the frontend on first launch and opens the [local app](http://127.0.0.1:8000/) once the model is ready. On subsequent launches, run `.\start.bat` alone.

<details>
<summary>Manual installation or a standalone desktop window</summary>

For a manual installation, run the following. If the environment already exists, replace the first line with `conda env update -f environment.yml`.

```powershell
conda env create -f environment.yml
conda activate qwen3asr
npm --prefix frontend ci
npm --prefix frontend run build
python run.py
```

For desktop mode, stop the browser backend, make sure `frontend/dist/index.html` exists, then run `.\shell\start-shell.bat`. The shell uses a local port and a session cookie. Both launch modes use internal model port `8080`. Run one mode at a time per installation.

</details>

<a id="first"></a>

## Make your first transcript

1. Choose **新建转写** and select a short recording. Check the file list and batch name. Leave word alignment off for a first test.
2. Start the job and follow it in **任务中心**. Files run one at a time. Pausing lets the current file finish. Canceling stops at a processing boundary and may leave a partial transcript.
3. Open the result in **结果库**. Search by filename, batch, transcript, summary or keyword. Reader search locates passages within the full text. Switch between paragraphs and subtitle lines, check elapsed time, real-time factor (RTF) and timing precision, or listen when cached audio is available.
4. Choose **导出此份** (Export). Use TXT for plain text, JSON for text, segments and statistics, or SRT, VTT and ASS for subtitles. Multiple records or formats produce a ZIP with a manifest. Manual bulk export excludes partial results by default.

**Supported media**

- Audio · WAV, MP3, FLAC, OGG, M4A
- Video · MP4, MKV, MOV, AVI, WebM, FLV, M4V, WMV, MPG, MPEG, TS, 3GP, VOB, OGV

<a id="batch"></a>

## Process a folder of meetings

**New transcription** stages uploads under `data/queue/uploads/`. Workbench queues relative paths under an approved directory, avoiding a staging copy at enqueue time. Processing still uses temporary disk space. Keep the files in place and the folder approved until processing finishes.

For example, to process recordings in `D:\Meetings` and save results under `D:\Transcripts`, follow these steps.

1. In **工作台**, browse to or enter `D:\Meetings`. Click **批准** (Approve), then **扫描** (Scan). Review the selected files.
2. Save `D:\Transcripts` as the export root. Enable automatic export and select formats. The defaults are SRT, TXT and JSON. Without an export root, results stay in the library.
3. Name the batch `Weekly`, save the template `{stem}_{date}` and click **顺序转写所选** (Queue selected files). Exporting `review.mp4` on December 13, 2026 produces `D:\Transcripts\Weekly\review_20261213.srt` among the selected files.

Templates allow up to 120 characters and must contain `{stem}`. Optional fields are `{date}`, `{time}`, `{model}`, `{batch}` and `{id}`. Dates and times use the local export time. Name collisions get a suffix. After changing a template, use **批量重导** to export again without rerunning ASR.

> Automatic export and summary settings also apply to queued uploads. The workbench table lists folder references only. Clearing completed tasks keeps library records but removes those workbench rows and their batch actions. Finish re-exporting or regenerating summaries before clearing tasks.

### Need more precise subtitle timing?

Enable **请求词级时间戳** in the import dialog or **词级对齐** in Workbench. The app regroups aligned words using pauses, punctuation and line width. Check the reader for the actual timing level. If segment times are missing but duration is known, timed export uses one cue spanning the recording. If duration is also unknown, choose TXT or JSON.

- **GPU** (default). Place the complete [Qwen3-ForcedAligner-0.6B](https://huggingface.co/Qwen/Qwen3-ForcedAligner-0.6B) model directory under `models/aligner/official/`. Install a CUDA-compatible PyTorch build, `transformers` and `qwen-asr` in `qwen3asr`. The app unloads the recognizer before loading the GPU aligner.
- **CPU**. Place a compatible [CrispASR](https://github.com/CrispStrobe/CrispASR) runtime at `bin/crispasr/crispasr.dll` and the [aligner GGUF](https://huggingface.co/cstr/qwen3-forced-aligner-0.6b-GGUF/tree/main) at `models/aligner/qwen3-forced-aligner-0.6b-q8_0.gguf`. Set `$env:ALIGNER_BACKEND = "cpu"` before launch. This affects alignment only.

### Need meeting summaries?

Place an instruction-tuned `.gguf` compatible with llama-server’s chat endpoint in `models/summary/`. Reopen Workbench, select the model and enable **批次完成后自动总结**. After transcription, the app swaps in the summary model, processes saved results one at a time, then restores the recognizer.

- **总结本批次** processes pending and failed summaries. **重总结本批次** also regenerates completed summaries, useful after editing the prompt.
- Custom prompts accept up to 4,000 characters. Ask for JSON only, with a nonempty `summary` string, a `title` and arrays of strings for `keywords` and `highlights`.
- For **long recordings**, summarization uses only the first 12,000 characters of the transcript. Check decisions, dates and figures against the original, especially near the end.

<a id="recovery"></a>

## Troubleshooting and recovery

| Symptom | What to do |
|---|---|
| Browser did not open | Check the terminal and [readiness](http://127.0.0.1:8000/api/readiness). Check both GGUFs, the runtime DLLs and whether ports `8000` or `8080` are already in use. |
| Python or FFmpeg missing | Activate `qwen3asr` and run `where.exe ffmpeg` and `where.exe ffprobe`. If the launcher still selects an old Python after an environment change, remove `.qwen3asr_python.cache` at the project root and relaunch. |
| Old UI after updating | Run `npm --prefix frontend run build` at the root, restart and refresh. The launchers reuse the existing build. |
| Large import fails | Defaults are 2 GiB and 12 hours per file, with up to 500 unfinished jobs. Workbench shows the first 2,000 matches per scan. Approve and scan smaller subfolders for larger collections. |
| Text appeared but saving failed | Keep the app running. Check free space and write access, then choose **重新保存** (Retry save). Memory-only results are lost at exit. **重新转写** starts recognition from scratch. |
| Job interrupted or waiting | Check for a paused queue, an active summary or a missing source. Interrupted jobs return to the queue on restart. References require the original file and folder approval. |
| Export or summarization failed | Saved transcripts remain readable. Check the destination or summary model and retry that step. If ASR restoration failed, click **重试启动识别模型**. |
| Old transcript uses the wrong audio | Re-transcribe the original video. New jobs use SHA-256 content keys. Older records retain their original cache references and are not corrected automatically. |

### What should I back up?

Save any recoverable results, exit the app, then copy `data/`, your original media and any export folders. Source runs use the repository root. Packaged builds store `data/` beside the executable. Folder references store paths, so backing up `data/` alone misses the original files.

| Location | Contents and retention |
|---|---|
| `data/history/` | Transcripts, versions, summaries and reading positions survive audio cache cleanup. |
| `data/queue/` | `queue.json` and staged uploads. A damaged snapshot is preserved as `queue.<id>.unreadable` before the next write. Unmatched files count toward the staging limit. Inspect them before removal. |
| `data/pending_results/` | Temporary results that reached disk after a failed save. Exhausting the recovery budget pauses the queue. |
| `data/audio_cache/` | MP3s extracted from videos. Clearing or evicting them may disable playback for older records. |
| `data/workbench.json`, `data/summary_phase.json` | Approved paths, export preferences, prompts and summary progress. |

**Local access**　Keep the default `127.0.0.1` binding. The browser app has no user login. Binding to `0.0.0.0` can expose records and task controls to others on the network. `ASR_ALLOWED_HOSTS` restricts Host values only. Keep `data/`, session tokens and logs with private paths out of public reports.

<a id="dev"></a>

## Developer guide

### Where to make a change

[run.py](run.py) and the [desktop shell](shell/shell_main.py) start the same FastAPI app. React mounts [Workspace.tsx](frontend/src/Workspace.tsx) from [main.tsx](frontend/src/main.tsx). The UI calls the app through [api.ts](frontend/src/api.ts). The backend owns the internal llama-server process and its per-process key.

| Change | Start here | Check before merging |
|---|---|---|
| Import and queue | [importSession.ts](frontend/src/utils/importSession.ts) · [queue_api.py](backend/queue_api.py) · [queue_store.py](backend/queue_store.py) | Keep receipts distinct for equal names and sizes. View sorting must preserve execution order. Keep canceled sources retryable. |
| ASR and subtitles | [main.py](backend/main.py) · [audio_chunk.py](backend/audio_chunk.py) · [text_clean.py](backend/text_clean.py) · [resegment.py](backend/resegment.py) | Long inputs use overlapping chunks. Failed chunks can retry as two halves. Check seams, gaps and time offsets. |
| History and reading | [history.py](backend/history.py) · [pending_results.py](backend/pending_results.py) · [useHistoryResults.ts](frontend/src/hooks/useHistoryResults.ts) | Retry saves with the same `attempt_id`. Select the latest `result_version`. Finishing B must leave A’s reader and playback intact. |
| Scanning and export | [workbench.py](backend/workbench.py) · [export_formats.py](backend/export_formats.py) · [subtitle.ts](frontend/src/utils/subtitle.ts) · [exportPlan.ts](frontend/src/utils/exportPlan.ts) | Validate containment at enqueue and execution. Compare both exporters, name collisions, ZIP manifests and unknown durations. |
| Models and summaries | [llamarunner.py](backend/llamarunner.py) · [summary.py](backend/summary.py) · [aligner_gpu.py](backend/aligner_gpu.py) · [forced_aligner.py](backend/forced_aligner.py) | Preserve exclusive model access, authenticated loopback requests and `trust_env=False`. Exercise swap failures, failed writes and configuration restoration. |

### Local development and tests

**Test in a separate checkout.** Importing `backend.main` initializes storage and reconciles the queue. `SKIP_LLAMA=1` skips recognizer startup but still allows reads and writes to `data/`. Run the following from a clean checkout with dependencies installed.

```powershell
conda activate qwen3asr
$env:SKIP_LLAMA = "1"
python -m pytest backend -q
npm --prefix frontend run typecheck
npm --prefix frontend run test:export-plan
npm --prefix frontend run test:workbench
npm --prefix frontend run build
```

For UI work, start the API below in the same terminal. From the project root in another terminal, run `npm --prefix frontend run dev` and open the URL printed by Vite. Vite proxies `/api` to `127.0.0.1:8000`. Stop the dev servers and run `Remove-Item Env:SKIP_LLAMA` or open a fresh terminal before testing real ASR.

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

[CI](.github/workflows/ci.yml) checks the frontend and selected backend suites. Local `pytest backend` also covers queue, shell, subtitle and VAD tests. For recognition changes, compare real output against a reviewed reference for the same recording. The command below reports WER, CER and timing drift.

```powershell
python tools\subcompare.py reference.srt result.vtt --min-iou 0.3 --html report.html
```

<a id="api"></a>

### Use the local API

Start in browser mode to access the [OpenAPI schema](http://127.0.0.1:8000/openapi.json). These examples show direct transcription, queuing and history search. Substitute your own media paths.

```powershell
$api = "http://127.0.0.1:8000/api"
Invoke-RestMethod "$api/readiness"
curl.exe -F "file=@interview.wav" -F "align=true" "$api/transcribe"
curl.exe -F "files=@one.mp3" -F "files=@two.mp4" "$api/queue/items"
Invoke-RestMethod "$api/history/search?q=meeting&offset=0&limit=20"
```

`/transcribe` waits for processing. `/queue/items` returns enqueue receipts. Poll `/queue` for progress. Inspect `error`, `history_id` and `persistence_state` where available to distinguish finished processing, temporary results and durable saves. A busy model can return HTTP 409.

| Operation | Routes relative to `/api` |
|---|---|
| Health and recovery | `GET /health`, `GET /limits`, `GET /readiness`, `POST /readiness/retry`, `GET /status` |
| Recognition and models | `POST /transcribe`, `POST /abort`, `POST /align` (CrispASR), `GET /models`, `POST /models/switch` |
| Queue | `POST /queue/items`, `POST /queue/reference`, `GET /queue`, `POST /queue/pause`, `POST /queue/resume` |
| Save and retry | `GET /queue/items/{qid}/result`, `POST /queue/items/{qid}/save` (send `attempt_id`), `POST /queue/items/{qid}/retry` |
| History and reading | `GET /batches`, `GET /history/search`, `GET /history/{hid}`, `PATCH /history/{hid}/view` |
| Folders and settings | `POST /workbench/roots`, `GET /workbench/scan?root={rid}`, `GET /workbench/config`, `PUT /workbench/config` |
| Export and summaries | `POST /queue/items/{qid}/export`, `POST /queue/reexport-batch`, `POST /workbench/summarize`, `POST /workbench/summarize-item`, `GET /workbench/summary-state` |

**Integrating a batch script**　Approve a folder in Workbench, read its `roots[].id` from `GET /workbench/config`, then scan with that ID. Pass selected `items[].rel_path` values to `POST /queue/reference`. Replace the root ID and relative paths in this sample request body.

```json
{
  "root_id": "a1b2c3d4e5f6",
  "rel_paths": ["review.mp4", "interviews/guest.wav"],
  "batch_name": "Weekly",
  "align": false
}
```

`GET /history` returns at most 200 entries. For complete history, page through `/history/search` with up to 100 results per request. Use `batch_id` and choose `all`, `unseen` or `partial` for `filter`.

### Tune GPU memory and processing limits

Both `start.bat` and `shell/start-shell.bat` set `CTX_SIZE=32768`, `KV_QUANT=q8_0` and `CHUNK_SECONDS=25`, overriding those environment variables. For automatic VRAM presets or custom tuning, build the frontend and run `python run.py` directly. Try the following on a memory-constrained GPU.

```powershell
conda activate qwen3asr
$env:CTX_SIZE = "16384"
$env:KV_QUANT = "q4_0"
python run.py
```

<details>
<summary>Environment variables and defaults</summary>

With `CTX_SIZE` and `KV_QUANT` unset, the backend uses `VRAM_GB` or probes `nvidia-smi`. Up to 4.5 GB selects 16384 / q4_0, above 4.5 through 8.5 GB selects 32768 / q8_0, and larger GPUs use 32768 / f16. A failed probe assumes 8 GB.

| Variable | Default | Purpose |
|---|---|---|
| `NGL` / `THREADS` | 99 / auto | GPU layers and CPU threads |
| `CHUNK_SECONDS` / `CHUNK_OVERLAP` | 25 / 1.5 | Chunk length and overlap in seconds |
| `ASR_LANGUAGE` / `ASR_TEMPERATURE` | auto / 0 | Recognition language and sampling temperature |
| `ASR_MAX_RETRIES` / `ASR_RESPLIT` | 2 / 1 | Retries per chunk and whether to bisect a failed chunk |
| `ASR_PROMPT_MAX_CHARS` | 200 | Context characters carried from the preceding chunk |
| `ALIGNER_BACKEND` / `GPU_ALIGNER_MODEL_PATH` | gpu / `models/aligner/official/` | Alignment backend and local GPU model directory |
| `ALIGN_N_THREADS` / `ALIGN_MAX_WORKERS` | 4 / 3 | CPU threads per alignment call and concurrent chunks (1–4) |
| `ALIGN_MAX_CHARS` / `ASR_MAX_ALIGN_TEXT_CHARS` | 400 / 50000 | Alignment characters per chunk and per standalone request |
| `ASR_MAX_UPLOAD_BYTES` / `ASR_MAX_AUDIO_DURATION` | 2 GiB / 43200 s | Upload size and media duration. The total Content-Length of a multipart request is also checked. |
| `ASR_QUEUE_MAX_ENTRIES` / `ASR_QUEUE_MAX_BYTES` | 500 / 16 GiB | Nonterminal jobs and total staged uploads |
| `ASR_PENDING_MAX_BYTES` | 64 MiB | Recovery budget for unsaved results |
| `ASR_AUDIO_CACHE_MAX_BYTES` / `ASR_AUDIO_CACHE_MAX_ENTRIES` | 4 GiB / 200 | Audio cache size and file count |
| `HOST` / `PORT` / `ASR_ALLOWED_HOSTS` | 127.0.0.1 / 8000 / empty | App bind address, port and optional Host allowlist for non-loopback mode |
| `ASR_NO_BROWSER` / `SKIP_LLAMA` | 0 / 0 | Set to 1 to suppress browser launch or skip model startup, respectively |

Size variables take integer **bytes**. Check [active limits](http://127.0.0.1:8000/api/limits) while the app is running.

</details>

### Package for Windows

> **Back up packaged user data first.** [build.bat](build.bat) removes the root `build/` and `dist/` directories and the selected previous distribution folders, including their `data/` directories. Copy anything you need outside these paths before building.

```powershell
.\build.bat both
```

Use `app` or `shell` instead of `both` for a single target. Outputs are `Qwen3-ASR\asr-app.exe` and `Qwen3-ASR-Shell\asr-shell.exe`. Packaging copies the local `bin/` and `models/` directories. Check the included files, model terms and third-party licenses before distributing. Verify FFmpeg, recognition and any optional features on the target machine.

### Report a problem

When opening an [issue](https://github.com/Osanai-Yuki/Qwen3-ASR1.7B-TsGUI/issues), include the commit, launch mode, GPU and VRAM, file type and duration, alignment and summary settings, reproduction steps and a redacted error message. Desktop logs are in `data/logs/asr.log`. For subtitle problems, include a short shareable sample and the expected time range.

### Licensing

The application code is provided as is. Models, runtimes and [bundled fonts](frontend/public/fonts/) retain their respective license terms.
