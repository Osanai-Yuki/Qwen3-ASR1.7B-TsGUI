# Qwen3-ASR · 本地音视频转写

[English](README.md) · **简体中文** · [更新日志](CHANGELOG.md)

把一段采访转成文字，给视频制作字幕，或把一整个文件夹的会议录音按批次整理。应用在 Windows 上通过 llama.cpp 运行 Qwen3-ASR-1.7B，模型和依赖就绪后，转写、对齐和可选总结都在本机完成。

[安装与启动](#start) · [第一次转写](#first) · [文件夹批处理](#batch) · [排障与恢复](#recovery) · [开发指南](#dev) · [API](#api)

| 你想做什么 | 从哪里开始 |
|---|---|
| 先试一个文件，或临时导入一组文件 | **新建转写**，选择文件、文件夹或拖入媒体 |
| 从固定目录批量处理，按规则自动保存文件 | **工作台**，批准目录、扫描、选择并设置导出 |
| 看进度、暂停、取消或重试 | **任务中心**，按批次查看每个文件 |
| 找回上周的记录、接着读或下载字幕 | **结果库**，搜索后打开阅读页 |

<a id="start"></a>

## 安装与启动

### 1. 准备运行环境

使用 Windows 10/11、NVIDIA 显卡和与所选 CUDA 构建匹配的驱动。源码安装需要 [Miniconda](https://docs.conda.io/en/latest/miniconda.html) 或 Anaconda，以及 Node.js 和 npm。建议使用 Node.js 24，前端 CI 使用 Node.js 22。桌面窗口还需要 WebView2。

**已有打包版？** 检查可执行文件旁边的 `bin/` 和 `models/` 是否齐全，确认 `ffmpeg`、`ffprobe` 在 PATH 中，再运行 `asr-app.exe` 或 `asr-shell.exe`。下文的源码安装和前端构建步骤可以跳过。

### 2. 准备源码和模型

如果还没有源码，可下载仓库 ZIP 并解压，或使用 Git 克隆。以下路径都以项目根目录为准。

```powershell
git clone https://github.com/Osanai-Yuki/Qwen3-ASR1.7B-TsGUI.git
Set-Location Qwen3-ASR1.7B-TsGUI
```

仓库和安装脚本不包含模型或推理程序。下载 [llama.cpp 的 Windows CUDA 构建](https://github.com/ggml-org/llama.cpp/releases)，将 `llama-server.exe` 和配套 DLL 一起解压到 `bin/`。从 [Qwen3-ASR-1.7B-GGUF 文件列表](https://huggingface.co/ggml-org/Qwen3-ASR-1.7B-GGUF/tree/main) 下载下面两个 Q8_0 文件，保留文件名。

```text
bin/
  llama-server.exe
  *.dll
models/asr/
  Qwen3-ASR-1.7B-Q8_0.gguf
  mmproj-Qwen3-ASR-1.7B-Q8_0.gguf
```

第二个文件是音频投影器，缺少它会导致默认识别模型启动失败。只做转写时无需安装对齐器或总结模型。

### 3. 从源码启动

在项目根目录打开能使用 `conda` 的 PowerShell。首次运行以下两条命令，安装脚本结束后再启动。

```powershell
.\setup.bat
.\start.bat
```

`setup.bat` 创建或更新 `qwen3asr` 环境，安装 Python 3.13、FFmpeg、后端和前端依赖，并检查本地文件。`start.bat` 首次构建前端，模型就绪后自动打开 [本地页面](http://127.0.0.1:8000/)。以后只需运行 `.\start.bat`。

<details>
<summary>手动安装，或使用独立桌面窗口</summary>

首次手动安装可执行以下命令。环境已存在时，将第一行换成 `conda env update -f environment.yml`。

```powershell
conda env create -f environment.yml
conda activate qwen3asr
npm --prefix frontend ci
npm --prefix frontend run build
python run.py
```

桌面模式请先退出浏览器版后端，确保 `frontend/dist/index.html` 已生成，再运行 `.\shell\start-shell.bat`。桌面壳使用独立的本机端口和会话 Cookie。浏览器版和桌面版共用内部模型端口 `8080`，同一份项目一次只启动一种模式。

</details>

<a id="first"></a>

## 完成第一次转写

1. 点 **新建转写**，先选一段短录音，核对文件清单和批次名。第一次可以关闭词级对齐，先确认识别正常。
2. 开始处理，在 **任务中心** 查看进度。队列一次处理一个文件。暂停会等当前文件结束，取消则会在处理边界停止，可能留下部分文字。
3. 在 **结果库** 打开记录。可以按文件名、批次、正文、摘要或关键词搜索，再用阅读页内查找定位原文。可以切换段落和字幕行，查看耗时、实时率（RTF）和实际时间戳精度。有缓存音轨时可以回听。
4. 点 **导出此份**。需要纯文字选 TXT，保留原文、分段和统计选 JSON，制作字幕选 SRT、VTT 或 ASS。多份记录或多种格式会生成带清单的 ZIP。手动批量导出默认排除有缺失的结果。

**支持的媒体**

- 音频 · WAV, MP3, FLAC, OGG, M4A
- 视频 · MP4, MKV, MOV, AVI, WebM, FLV, M4V, WMV, MPG, MPEG, TS, 3GP, VOB, OGV

<a id="batch"></a>

## 批量处理会议录音

通过“新建转写”选择文件夹会将文件暂存到 `data/queue/uploads/`。工作台记录已批准目录下的相对路径，入队时省去暂存副本，执行时仍需要临时空间。请保留源文件和目录授权，直到任务完成。

以每周例会为例，把 `D:\Meetings` 中的录音转写后，把结果导出到 `D:\Transcripts`。

1. 进入 **工作台**，浏览或输入 `D:\Meetings`，先点 **批准**，再点 **扫描**，核对勾选的文件。
2. 保存导出根目录 `D:\Transcripts`，启用自动导出并选择格式。默认是 SRT、TXT、JSON。未设置导出根目录时只保存本地结果。
3. 输入批次名 `Weekly`，保存命名模板 `{stem}_{date}`，点击 **顺序转写所选**。假设在 2026 年 12 月 13 日导出 `review.mp4`，其中一份文件是 `D:\Transcripts\Weekly\review_20261213.srt`。

命名模板最长 120 个字符，必须包含 `{stem}`。还可使用 `{date}`、`{time}`、`{model}`、`{batch}`、`{id}`。日期和时间取导出时的本地时间。重名时会追加后缀。改完模板后用 **批量重导**，无需重新识别。

> 工作台的自动导出和自动总结设置也会作用于普通上传队列。工作台表格只列出目录引用任务。移除已完成任务后，历史仍在结果库，但相应的工作台行及批量操作入口会消失。需要重导或重总结时，请先完成这些操作。

### 需要更精确的字幕时间轴？

在导入弹窗勾选 **请求词级时间戳**，或在工作台勾选 **词级对齐**。对齐后的词会按停顿、标点和行宽重新分句。阅读页会显示实际使用的时间戳。缺少分段时间时，若已知总时长，字幕导出会把全文放入一个覆盖整段的时间范围。时长也未知时，建议导出 TXT 或 JSON。

- **GPU**（默认）将 [Qwen3-ForcedAligner-0.6B](https://huggingface.co/Qwen/Qwen3-ForcedAligner-0.6B) 的完整模型目录放在 `models/aligner/official/`。在 `qwen3asr` 环境中安装支持本机 CUDA 的 PyTorch、`transformers` 和 `qwen-asr`。识别结束后，应用会先释放识别模型占用的显存，再加载对齐器。
- **CPU** 将 [CrispASR](https://github.com/CrispStrobe/CrispASR) 兼容运行库放在 `bin/crispasr/crispasr.dll`，将[对齐模型](https://huggingface.co/cstr/qwen3-forced-aligner-0.6b-GGUF/tree/main)放在 `models/aligner/qwen3-forced-aligner-0.6b-q8_0.gguf`。启动前设置 `$env:ALIGNER_BACKEND = "cpu"`。此选项只改变对齐方式。

### 需要会议摘要？

将兼容 llama-server 聊天接口的指令模型 `.gguf` 放到 `models/summary/`，重新进入工作台，选择模型并打开 **批次完成后自动总结**。转写和总结共用显卡。批次结束后，应用换入总结模型，逐条处理已保存的结果，再换回识别模型。

- **总结本批次** 处理待总结和总结失败的记录。**重总结本批次** 也会重新生成已完成的摘要，适合修改提示词后使用。
- 自定义提示词最多 4,000 个字符。要求模型只返回 JSON，其中 `summary` 必须是非空字符串，`title` 为标题，`keywords` 和 `highlights` 为字符串数组。
- **长录音的摘要范围**　总结只读取转写正文的前 12,000 个字符。请在原文中核对决议、日期和数字，尤其是会议后半段。

<a id="recovery"></a>

## 排障与数据恢复

| 现象 | 建议操作 |
|---|---|
| 浏览器没有自动打开 | 查看启动终端和 [就绪状态](http://127.0.0.1:8000/api/readiness)。核对两个 GGUF 文件、运行库及端口 `8000`、`8080` 是否被占用。 |
| 找不到 FFmpeg 或 Python | 激活 `qwen3asr` 后运行 `where.exe ffmpeg` 和 `where.exe ffprobe`。重建环境后，若启动器仍选错 Python，可移除根目录的 `.qwen3asr_python.cache` 再启动。 |
| 更新代码后仍看到旧界面 | 在项目根目录执行 `npm --prefix frontend run build`，重启并刷新页面。启动器会复用现有构建。 |
| 一次导入很多文件失败 | 单个文件默认不超过 2 GiB、12 小时。队列默认最多 500 个未结束任务。工作台每次扫描显示前 2,000 个匹配项，更多文件可分子目录批准和扫描。 |
| 文字已出现，但保存失败 | 保持应用运行，检查磁盘空间和目录写权限，优先点 **重新保存**。仅存在内存中的临时结果会随进程退出而丢失。**重新转写** 会从头识别。 |
| 任务中断或一直等待 | 检查是否暂停、正在总结或缺少源文件。重启会将中断的运行项重新排队。目录引用任务需要原文件和授权仍有效。 |
| 导出或总结失败 | 已保存的转写仍可阅读。检查输出目录或总结模型，修正后单独重试。若换回识别模型失败，点击 **重试启动识别模型**。 |
| 旧视频的音轨和文字不符 | 用原视频重新转写。现在按文件内容的 SHA-256 复用音轨，旧记录仍引用原缓存，历史错误不会自动修正。 |

### 备份哪些文件？

先保存可恢复的临时结果，退出应用，再复制整个 `data/`、原始媒体和自选的导出目录。源码版的 `data/` 在项目根目录，打包版的在可执行文件旁。目录引用只保存路径，备份 `data/` 不会备份这些原文件。

| 位置 | 内容及清理影响 |
|---|---|
| `data/history/` | 转写、版本、摘要和阅读位置。清理音轨缓存不会删除文字。 |
| `data/queue/` | `queue.json` 和暂存上传。队列损坏时，下一次写入前会保留 `queue.<id>.unreadable`。无法关联的音频仍占用暂存额度，请核对后再处置。 |
| `data/pending_results/` | 保存失败时成功落盘的临时结果。恢复空间耗尽时队列会暂停。 |
| `data/audio_cache/` | 视频抽取的 MP3。清空或自动淘汰后，相应历史可能无法回听。 |
| `data/workbench.json`、`data/summary_phase.json` | 已批准路径、导出配置、提示词和总结阶段。 |

**本地访问边界**　默认仅监听 `127.0.0.1`。浏览器版没有用户登录，改为 `0.0.0.0` 可能让网络上的其他人读取记录或操作任务。`ASR_ALLOWED_HOSTS` 只限制 Host，不能代替身份验证。请勿公开 `data/`、会话令牌或包含私人路径的日志。

<a id="dev"></a>

## 开发指南

### 从哪里改起

[run.py](run.py) 和 [桌面壳](shell/shell_main.py) 启动同一个 FastAPI 应用。React 入口 [main.tsx](frontend/src/main.tsx) 挂载 [Workspace.tsx](frontend/src/Workspace.tsx)。浏览器通过 [api.ts](frontend/src/api.ts) 调用应用层，后端统一管理内部 llama-server 和进程级密钥。

| 改动 | 入口 | 回归时要确认 |
|---|---|---|
| 导入、任务和队列 | [importSession.ts](frontend/src/utils/importSession.ts) · [queue_api.py](backend/queue_api.py) · [queue_store.py](backend/queue_store.py) | 同名同大小文件各有回执。查看排序不改变执行顺序，取消后保留可重试来源。 |
| 识别与字幕质量 | [main.py](backend/main.py) · [audio_chunk.py](backend/audio_chunk.py) · [text_clean.py](backend/text_clean.py) · [resegment.py](backend/resegment.py) | 长音频按重叠块处理。重试失败后可二分重试。检查接缝重复、缺失区间和时间偏移。 |
| 历史、保存与阅读 | [history.py](backend/history.py) · [pending_results.py](backend/pending_results.py) · [useHistoryResults.ts](frontend/src/hooks/useHistoryResults.ts) | 重试保存沿用同一次 `attempt_id`，最新版本按 `result_version` 选择。读 A 时 B 完成不能切换正文或音轨。 |
| 扫描、导出与命名 | [workbench.py](backend/workbench.py) · [export_formats.py](backend/export_formats.py) · [subtitle.ts](frontend/src/utils/subtitle.ts) · [exportPlan.ts](frontend/src/utils/exportPlan.ts) | 入队和执行时都校验路径。对照手动与自动导出，核对同名后缀、ZIP 清单及未知时长。 |
| 模型与总结 | [llamarunner.py](backend/llamarunner.py) · [summary.py](backend/summary.py) · [aligner_gpu.py](backend/aligner_gpu.py) · [forced_aligner.py](backend/forced_aligner.py) | 保持单任务占用、回环请求认证和 `trust_env=False`。测试换模、写盘失败以及恢复原参数。 |

### 本地开发与测试

**请在独立副本中测试。** 导入 `backend.main` 就会初始化本地存储并尝试恢复队列。`SKIP_LLAMA=1` 仅跳过启动识别模型，仍会读写 `data/`。以下命令从已安装依赖的干净副本根目录运行。

```powershell
conda activate qwen3asr
$env:SKIP_LLAMA = "1"
python -m pytest backend -q
npm --prefix frontend run typecheck
npm --prefix frontend run test:export-plan
npm --prefix frontend run test:workbench
npm --prefix frontend run build
```

只调界面时，在同一个终端运行以下 API 命令。再从另一个终端的项目根目录运行 `npm --prefix frontend run dev`，打开 Vite 打印的地址。Vite 将 `/api` 转发到 `127.0.0.1:8000`。恢复真实识别前，停止开发服务器并执行 `Remove-Item Env:SKIP_LLAMA`，或新开终端。

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

[CI](.github/workflows/ci.yml) 运行前端检查和指定的后端测试文件。本地 `pytest backend` 还覆盖队列、桌面壳、字幕和 VAD 测试。修改识别链路后，用同一份音频和人工校对的字幕检查真实输出。下面的命令报告 WER、CER 和时间偏移。

```powershell
python tools\subcompare.py reference.srt result.vtt --min-iou 0.3 --html report.html
```

<a id="api"></a>

### 调用本地 API

以浏览器模式启动后，可查看 [OpenAPI 定义](http://127.0.0.1:8000/openapi.json)。以下示例分别展示直接识别、加入队列和查询历史。先把示例文件名替换成本地文件。

```powershell
$api = "http://127.0.0.1:8000/api"
Invoke-RestMethod "$api/readiness"
curl.exe -F "file=@interview.wav" -F "align=true" "$api/transcribe"
curl.exe -F "files=@one.mp3" -F "files=@two.mp4" "$api/queue/items"
Invoke-RestMethod "$api/history/search?q=meeting&offset=0&limit=20"
```

`/transcribe` 等待本次处理结束。`/queue/items` 返回入队回执，可轮询 `/queue`。检查响应中的 `error`、`history_id` 和 `persistence_state`，区分处理结束、临时可读和已持久化。模型被占用时可能返回 HTTP 409。

| 操作 | 路由，统一以 `/api` 开头 |
|---|---|
| 状态与恢复 | `GET /health`, `GET /limits`, `GET /readiness`, `POST /readiness/retry`, `GET /status` |
| 识别与模型 | `POST /transcribe`, `POST /abort`, `POST /align`（CrispASR）, `GET /models`, `POST /models/switch` |
| 队列 | `POST /queue/items`, `POST /queue/reference`, `GET /queue`, `POST /queue/pause`, `POST /queue/resume` |
| 恢复与重试 | `GET /queue/items/{qid}/result`, `POST /queue/items/{qid}/save`（传 `attempt_id`）, `POST /queue/items/{qid}/retry` |
| 历史与续读 | `GET /batches`, `GET /history/search`, `GET /history/{hid}`, `PATCH /history/{hid}/view` |
| 目录与设置 | `POST /workbench/roots`, `GET /workbench/scan?root={rid}`, `GET /workbench/config`, `PUT /workbench/config` |
| 导出与总结 | `POST /queue/items/{qid}/export`, `POST /queue/reexport-batch`, `POST /workbench/summarize`, `POST /workbench/summarize-item`, `GET /workbench/summary-state` |

**接入已有的批处理脚本**　先在工作台批准目录，通过 `GET /workbench/config` 取得 `roots[].id`，再用该 ID 扫描。将选中的 `items[].rel_path` 作为相对路径提交到 `POST /queue/reference`。下面是请求体示例，请替换目录 ID 和文件路径。

```json
{
  "root_id": "a1b2c3d4e5f6",
  "rel_paths": ["review.mp4", "interviews/guest.wav"],
  "batch_name": "Weekly",
  "align": false
}
```

`GET /history` 最多返回 200 条记录。需要遍历历史时用 `/history/search`，每页上限 100，支持 `batch_id` 和 `filter`（`all`、`unseen` 或 `partial`）。

### 调整显存与处理限制

`start.bat` 和 `shell/start-shell.bat` 都会设置 `CTX_SIZE=32768`、`KV_QUANT=q8_0`、`CHUNK_SECONDS=25`，覆盖同名环境变量。要让后端自动选择显存预设或自行调参，先构建前端，再直接运行 `python run.py`。以下是显存紧张时可尝试的配置。

```powershell
conda activate qwen3asr
$env:CTX_SIZE = "16384"
$env:KV_QUANT = "q4_0"
python run.py
```

<details>
<summary>环境变量与默认值</summary>

不指定 `CTX_SIZE`、`KV_QUANT` 时，后端按 `VRAM_GB` 或 `nvidia-smi` 探测值设置。显存 ≤ 4.5 GB 用 16384 / q4_0，超过 4.5 至 8.5 GB 用 32768 / q8_0，更大用 32768 / f16。探测失败按 8 GB 处理。

| 环境变量 | 默认值 | 用途 |
|---|---|---|
| `NGL` / `THREADS` | 99 / 自动 | GPU 卸载层数和 CPU 线程数 |
| `CHUNK_SECONDS` / `CHUNK_OVERLAP` | 25 / 1.5 | 分块和重叠时长，单位为秒 |
| `ASR_LANGUAGE` / `ASR_TEMPERATURE` | 自动 / 0 | 识别语言和采样温度 |
| `ASR_MAX_RETRIES` / `ASR_RESPLIT` | 2 / 1 | 分块重试次数，是否二分失败块 |
| `ASR_PROMPT_MAX_CHARS` | 200 | 从上一块带入的上下文字符数上限 |
| `ALIGNER_BACKEND` / `GPU_ALIGNER_MODEL_PATH` | gpu / `models/aligner/official/` | 对齐后端和本地 GPU 模型目录 |
| `ALIGN_N_THREADS` / `ALIGN_MAX_WORKERS` | 4 / 3 | CPU 对齐线程数和并发块数，后者限制在 1–4 |
| `ALIGN_MAX_CHARS` / `ASR_MAX_ALIGN_TEXT_CHARS` | 400 / 50000 | 每块对齐字符上限和独立对齐请求上限 |
| `ASR_MAX_UPLOAD_BYTES` / `ASR_MAX_AUDIO_DURATION` | 2 GiB / 43200 s | 上传字节上限和媒体时长上限。多文件请求的总 Content-Length 也受限。 |
| `ASR_QUEUE_MAX_ENTRIES` / `ASR_QUEUE_MAX_BYTES` | 500 / 16 GiB | 未结束任务数和上传暂存总量 |
| `ASR_PENDING_MAX_BYTES` | 64 MiB | 保存失败结果的恢复预算 |
| `ASR_AUDIO_CACHE_MAX_BYTES` / `ASR_AUDIO_CACHE_MAX_ENTRIES` | 4 GiB / 200 | 音轨缓存总量和文件数 |
| `HOST` / `PORT` / `ASR_ALLOWED_HOSTS` | 127.0.0.1 / 8000 / 空 | 应用绑定地址、端口及非回环模式的 Host 白名单 |
| `ASR_NO_BROWSER` / `SKIP_LLAMA` | 0 / 0 | 设为 1 分别关闭自动打开浏览器、跳过模型启动 |

容量变量以整数 **字节** 为单位。运行时可查询 [当前限制](http://127.0.0.1:8000/api/limits)。

</details>

### 构建 Windows 发行包

> **先备份打包版的用户数据。** [build.bat](build.bat) 会删除根目录的 `build/`、`dist/` 和所选的旧发行目录，包括其中的 `data/`。请先把要保留的内容复制到这些目录之外。

```powershell
.\build.bat both
```

单独构建可将 `both` 换成 `app` 或 `shell`。输出分别为 `Qwen3-ASR\asr-app.exe`、`Qwen3-ASR-Shell\asr-shell.exe`。打包会复制本机的 `bin/` 和 `models/`。发布前请检查实际包含的文件、模型及第三方许可，并在目标机器验证 FFmpeg、识别和所选的可选功能。

### 反馈问题

在 [Issues](https://github.com/Osanai-Yuki/Qwen3-ASR1.7B-TsGUI/issues) 中附上提交号、启动方式、GPU 和显存、媒体格式与时长、是否开启对齐或总结、复现步骤和脱敏后的错误信息。桌面版日志位于 `data/logs/asr.log`。字幕问题请附一小段可公开的示例和预期时间范围。

### 许可说明

应用代码按现状提供。模型、运行库及[内置字体](frontend/public/fonts/)各自适用原发布方的许可条款。
