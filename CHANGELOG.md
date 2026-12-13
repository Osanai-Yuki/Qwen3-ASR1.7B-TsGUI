# 更新日志 / Changelog

## 2026-12-13 · 工作台与转写可靠性 / Workbench and transcription reliability

### 中文

- **文件夹选择**（`3c30c51`）在本机 Windows 上可以浏览文件夹。选中路径后仍需点击“批准”才能扫描。取消选择会保留原输入，也可以手动填写路径。改进了长路径和窄窗口下的布局。
- **批次总结**（`af1effb`）总结请求沿用本地模型服务的认证。摘要写入失败时保留转写原文并标记失败。最后一个任务取消或失败后，已保存的结果仍可自动总结。模型占用时避免重启正在使用的服务。换回识别模型失败时，可在工作台重试并恢复原模型参数。
- **视频音轨缓存**（`5c48a0a`）按文件内容的 SHA-256 复用音轨，避免同名同大小的视频串音。旧缓存仍可供历史记录回听。怀疑曾使用错误音轨的记录需要重新转写。
- **队列恢复**（`14e9e2c`）启动时保留无法关联任务的暂存文件，它们仍计入容量限制。队列损坏或部分记录无效时，在下次写入前将原快照另存为 `data/queue/queue.<id>.unreadable`。入队写入失败的任务不会交给后台执行。
- **前端清理**（`411fed0`）移除旧界面独占的 14 个文件，共 2,786 行。此次清理的对照构建中，CSS 从 67,676 字节降至 44,834 字节，JavaScript 内容一致。

**验证范围**　207 项后端测试、前端导出和工作台测试、类型检查及生产构建均通过。使用真实 FFmpeg 验证音轨选择，使用 Chrome 和带认证的模拟模型服务验证总结恢复。未实测真实总结模型的 GPU 换模或 Windows 原生文件夹对话框。

### English

- **Folder picker** (`3c30c51`) — Browse folders on a local Windows machine, then explicitly approve the selected path before scanning. Canceling keeps the current input. Manual entry remains available. Long paths now fit better in narrow windows.
- **Batch summaries** (`af1effb`) — Summary requests use the local model server’s authentication. A failed summary write leaves the transcript intact and reports a failure. Saved results remain eligible for automatic summarization when the last task fails or is canceled. An occupied model stays running. If restoring ASR fails, retry from the workbench with the previous model settings.
- **Video audio cache** (`5c48a0a`) — A SHA-256 digest of the file contents prevents different videos with the same name and size from sharing the wrong audio. Existing history entries can still play their cached audio. Re-transcribe any recordings suspected of using an incorrect track.
- **Queue recovery** (`14e9e2c`) — Unmatched staged files survive startup and still count toward the storage limit. Before the next write, the app preserves a damaged or partially invalid snapshot as `data/queue/queue.<id>.unreadable`. A failed enqueue no longer leaves a job for the worker to run.
- **Frontend cleanup** (`411fed0`) — Removed 14 files and 2,786 lines used only by the retired interface. In paired builds of this change, CSS fell from 67,676 to 44,834 bytes and JavaScript remained byte-identical.

**Verification**　All 207 backend tests, both frontend test suites, type checking and the production build passed. Audio selection was verified with FFmpeg. Chrome recovery tests used an authenticated model stub. GPU swaps with a real summary model and the native Windows folder dialog remain unverified.
