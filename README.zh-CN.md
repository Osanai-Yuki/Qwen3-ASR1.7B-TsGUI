# Qwen3-ASR-Ts GUI · 本地音视频转写

[English](README.md) · **简体中文** · [更新日志](CHANGELOG.md)

Qwen3-ASR-Ts GUI 是一款基于 Qwen3-ASR 模型的 Windows 图形界面应用。你可以用它整理采访录音、给视频制作字幕，也可以一次处理整个文件夹的会议录音。

应用默认通过 llama.cpp 运行 `Qwen3-ASR-1.7B-Q8_0`（Q8 量化版）。装好依赖和所需模型后，转写、时间戳对齐和会议总结都可以在本机完成。

[安装与启动](#start) · [第一次转写](#first) · [文件夹批处理](#batch) · [排障与恢复](#recovery) · [开发指南](#dev) · [API](#api)

| 你想做什么 | 从哪里开始 |
|---|---|
| 转写一个文件，或临时处理一组文件 | 点击 **新建转写**，选择文件或文件夹，也可以直接拖入音视频文件 |
| 定期处理同一目录下的录音，自动导出结果 | 在 **工作台** 批准并扫描目录，勾选文件，设置导出规则 |
| 查看进度、暂停队列、取消或重试任务 | 在 **任务中心** 按批次查看每个文件的处理状态 |
| 查找以前的记录、继续阅读或下载字幕 | 在 **结果库** 搜索并打开相应记录 |

<a id="start"></a>

## 安装与启动

### 1. 准备运行环境

运行环境需要 Windows 10 或 11、NVIDIA 显卡，以及与所用 CUDA 版本兼容的显卡驱动。使用独立桌面窗口还需要 WebView2。

如果从源码安装，请先准备好 [Miniconda](https://docs.conda.io/en/latest/miniconda.html) 或 Anaconda，并安装 Node.js 和 npm。建议使用 Node.js 24。项目的前端 CI 使用 Node.js 22。

**如果已下载打包版**，可以跳过源码安装和前端构建。检查可执行文件所在目录下的 `bin/` 和 `models/` 是否齐全，确认能从 PATH 找到 `ffmpeg` 和 `ffprobe`，然后运行 `asr-app.exe`（浏览器版）或 `asr-shell.exe`（桌面版）。

### 2. 准备源码和模型

可以下载仓库的 ZIP 压缩包并解压，也可以用 Git 克隆仓库。下文的相对路径都以项目根目录为准。

```powershell
git clone https://github.com/Osanai-Yuki/Qwen3-ASR1.7B-TsGUI.git
Set-Location Qwen3-ASR1.7B-TsGUI
```

推理程序和模型需要单独下载。请按以下目录结构放置文件。

1. 下载 [llama.cpp 的 Windows CUDA 版本](https://github.com/ggml-org/llama.cpp/releases)，把 `llama-server.exe` 和配套的 DLL 一起解压到 `bin/`。
2. 从 [Qwen3-ASR-1.7B-GGUF 文件列表](https://huggingface.co/ggml-org/Qwen3-ASR-1.7B-GGUF/tree/main)下载下面两个 Q8_0 文件，保留原文件名。

```text
bin/
  llama-server.exe
  *.dll
models/asr/
  Qwen3-ASR-1.7B-Q8_0.gguf
  mmproj-Qwen3-ASR-1.7B-Q8_0.gguf
```

两个 GGUF 文件缺一不可。第一个是识别模型，第二个是配套的音频投影器。只需要转写文字时，可以跳过对齐器和总结模型的安装。

### 3. 从源码启动

在项目根目录打开 PowerShell，确认能运行 `conda`。首次使用时依次执行以下命令，等安装脚本结束后再启动应用。

```powershell
.\setup.bat
.\start.bat
```

`setup.bat` 会创建或更新 `qwen3asr` 环境，安装 Python 3.13、FFmpeg 和前后端依赖，并检查所需文件是否齐全。

`start.bat` 会在首次启动时构建前端。模型就绪后，浏览器会自动打开[本地页面](http://127.0.0.1:8000/)。以后直接运行 `.\start.bat` 即可。

<details>
<summary>手动安装与桌面版启动方式</summary>

如果想手动安装，请依次执行以下命令。已有同名环境时，将第一行替换为 `conda env update -f environment.yml`。

```powershell
conda env create -f environment.yml
conda activate qwen3asr
npm --prefix frontend ci
npm --prefix frontend run build
python run.py
```

**切换到桌面版时**，先停止浏览器版的后端服务。确认 `frontend/dist/index.html` 已生成，再运行 `.\shell\start-shell.bat`。

桌面版使用独立的本机端口和会话 Cookie，但两个版本都要使用模型服务的 `8080` 端口。同一份项目一次只启动一个版本。

</details>

<a id="first"></a>

## 完成第一次转写

1. 点击 **新建转写**，选一段短录音，核对文件清单和批次名。第一次试用时，可以先关闭词级对齐，确认语音识别能正常工作。
2. 提交任务后，在 **任务中心** 查看进度。队列一次处理一个文件。暂停队列后，当前文件会继续处理到结束。取消当前任务时，应用会在处理完当前分块后停止，可能只保留已识别的部分文字。
3. 在 **结果库** 按文件名、批次、正文、摘要或关键词搜索。打开记录后，用页内查找定位原文。阅读页支持在段落和字幕行之间切换，也会显示处理耗时、实时率（RTF）和时间戳精度。如果音轨仍在缓存中，还可以边读边听。
4. 点击 **导出此份**，按用途选择格式。只要文字就选 TXT，需要保留原文、分段和统计信息就选 JSON，制作字幕可选 SRT、VTT 或 ASS。一次导出多份记录或多种格式时，应用会生成附带文件清单的 ZIP 压缩包。手动批量导出时，默认跳过内容不完整的记录。

**支持的媒体**

- 音频 · WAV, MP3, FLAC, OGG, M4A
- 视频 · MP4, MKV, MOV, AVI, WebM, FLV, M4V, WMV, MPG, MPEG, TS, 3GP, VOB, OGV

<a id="batch"></a>

## 批量处理会议录音

**新建转写** 和 **工作台** 都能选择文件夹。区别在于，前者会把上传的文件暂存到 `data/queue/uploads/`，后者只在入队时记录文件相对于已批准目录的路径，省去一份暂存副本。

使用工作台时，请在任务完成前保留原文件，不要移动文件或撤销目录授权。处理过程中仍需预留临时磁盘空间。

假设每周的例会录音都放在 `D:\Meetings`，你希望把转写结果自动保存到 `D:\Transcripts`，可以这样设置。

1. 在 **工作台** 浏览文件夹，或直接输入 `D:\Meetings`。点击 **批准** 后再点击 **扫描**，检查勾选的文件是否正确。
2. 将导出根目录设为 `D:\Transcripts` 并保存。启用自动导出，选择所需格式。默认勾选 SRT、TXT 和 JSON。如果不填写导出根目录，结果仍会保存在本地结果库中，但不会自动导出文件。
3. 将批次名设为 `Weekly`，保存命名模板 `{stem}_{date}`，然后点击 **顺序转写所选**。

按这套设置，2026 年 12 月 13 日导出 `review.mp4` 的 SRT 字幕时，文件会保存到 `D:\Transcripts\Weekly\review_20261213.srt`。

命名模板最多 120 个字符，必须包含 `{stem}`，即去掉扩展名的原文件名。还可以加入 `{date}`、`{time}`、`{model}`、`{batch}` 和 `{id}`。日期和时间以导出时的本地时间为准。遇到重名文件，应用会自动加上后缀。

如果只想更换文件名，修改模板后点击 **批量重导** 即可，无需重新转写。

> **移除已完成任务前，请先完成批量重导或重新总结。** 移除任务后，结果库仍保留历史记录，但工作台会移除对应的行，你也无法再从这里对这些任务执行批量操作。
>
> 工作台表格只显示从已批准目录添加的任务。自动导出和自动总结的设置也适用于通过“新建转写”上传到队列的文件。

### 需要更精确的字幕时间轴？

在导入弹窗中勾选 **请求词级时间戳**，或在工作台勾选 **词级对齐**。应用会根据停顿、标点和行宽，把对齐后的词重新组合成字幕。你可以在阅读页查看实际的时间戳精度。

如果只有录音总时长，没有分段时间，导出的字幕就只有一条，覆盖整段录音。连总时长也无法确定时，建议导出 TXT 或 JSON。

- **使用 GPU 对齐（默认）**　把 [Qwen3-ForcedAligner-0.6B](https://huggingface.co/Qwen/Qwen3-ForcedAligner-0.6B) 的完整模型文件放入 `models/aligner/official/`，在 `qwen3asr` 环境中安装与本机 CUDA 版本兼容的 PyTorch、`transformers` 和 `qwen-asr`。转写结束后，应用会先卸载识别模型以释放显存，再加载对齐器。
- **使用 CPU 对齐**　将兼容 [CrispASR](https://github.com/CrispStrobe/CrispASR) 的运行库放在 `bin/crispasr/crispasr.dll`，将[对齐模型](https://huggingface.co/cstr/qwen3-forced-aligner-0.6b-GGUF/tree/main)放在 `models/aligner/qwen3-forced-aligner-0.6b-q8_0.gguf`。启动前设置 `$env:ALIGNER_BACKEND = "cpu"`。这只影响时间戳对齐，语音识别仍使用原来的配置。

### 需要会议摘要？

把支持 llama-server 聊天接口的指令模型文件（`.gguf`）放入 `models/summary/`。重新进入工作台，选择模型，勾选 **批次完成后自动总结**。

转写和总结共用一块显卡。整批文件处理结束后，应用会切换到总结模型，逐条为已保存的转写生成摘要，完成后再切回识别模型。

- 点击 **总结本批次**，只处理尚未生成摘要或上次总结失败的记录。修改提示词后，如果希望重新生成所有摘要，请点击 **重总结本批次**。
- 自定义提示词最多 4,000 个字符。请在提示词中要求模型只返回 JSON。`summary` 必须是非空字符串，`title` 是标题，`keywords` 和 `highlights` 都是字符串数组。
- **长录音的摘要只覆盖转写正文的前 12,000 个字符。** 会议后半段的内容可能没有进入摘要。涉及决议、日期和数字时，请回到原文核对。

<a id="recovery"></a>

## 排障与数据恢复

| 现象 | 建议操作 |
|---|---|
| 浏览器没有自动打开 | 先看启动终端里的报错和[服务就绪状态](http://127.0.0.1:8000/api/readiness)。确认两个 GGUF 文件和运行库都已就位，再检查端口 `8000` 和 `8080` 是否被其他程序占用。 |
| 找不到 FFmpeg 或 Python | 激活 `qwen3asr` 环境，运行 `where.exe ffmpeg` 和 `where.exe ffprobe` 检查路径。如果重建环境后启动器仍选错 Python，可删除项目根目录下的 `.qwen3asr_python.cache`，然后重新启动。 |
| 更新代码后仍看到旧界面 | 启动器会沿用上次构建的前端。在项目根目录执行 `npm --prefix frontend run build`，然后重启应用并刷新页面。 |
| 批量导入失败，或扫描结果不全 | 默认情况下，单个文件最大 2 GiB、最长 12 小时，队列中最多可有 500 个未完成的任务。工作台每次扫描只显示前 2,000 个匹配的文件。文件更多时，可以分别批准并扫描各个子目录。 |
| 能看到文字，但保存失败 | **先别关闭应用。** 如果临时结果只保存在内存里，退出后就会丢失。检查磁盘剩余空间和目录写入权限，再点 **重新保存**。只有需要从头识别时才点 **重新转写**。 |
| 任务中断或一直在等待 | 检查队列是否暂停、模型是否正在生成摘要。重启后，运行中被打断的任务会重新排队。工作台任务还需要确认原文件仍在原处，目录授权仍然有效。 |
| 导出或总结失败 | 已保存的转写仍可阅读。检查导出目录或总结模型，解决问题后单独重试失败的操作。如果无法切回识别模型，点击 **重试启动识别模型**。 |
| 以前转写的视频，回听时音轨与文字不符 | 请用原视频重新转写。应用现在根据文件内容的 SHA-256 值判断能否复用音轨。旧记录仍引用原来的缓存，已经生成的错误转写不会自动修正。 |

### 备份哪些文件？

先保存还能恢复的临时结果，退出应用，再复制整个 `data/` 目录、原始音视频文件和你设置的导出目录。

`data/` 在源码版中位于项目根目录，在打包版中位于可执行文件所在目录。工作台只记录原文件的路径。如果只备份 `data/`，就会漏掉这些原文件。

| 位置 | 保存的内容与清理注意事项 |
|---|---|
| `data/history/` | 转写正文、版本信息、摘要和阅读位置。清理音轨缓存不会删除转写文字。 |
| `data/queue/` | 队列文件 `queue.json` 和暂存的上传文件。队列文件损坏时，应用会在下次写入前将原文件另存为 `queue.<id>.unreadable`。找不到对应任务的音频仍会占用暂存空间，请核对后再决定是否清理。 |
| `data/pending_results/` | 转写结果保存失败时，应用会尝试在这里写入临时副本。可用的恢复空间耗尽后，队列会暂停。 |
| `data/audio_cache/` | 从视频中提取的 MP3。缓存文件被手动清除或自动移除后，对应记录可能无法回听。 |
| `data/workbench.json`、`data/summary_phase.json` | 分别记录工作台设置（已批准的目录、导出规则和提示词）及当前的总结进度。 |

**建议仅在本机访问。** 应用默认监听 `127.0.0.1`。浏览器版没有登录验证，如果改为监听 `0.0.0.0`，网络上的其他人可能读取你的记录或操作队列。`ASR_ALLOWED_HOSTS` 只能限制请求中的 Host，不能代替身份验证。请勿公开 `data/` 目录、会话令牌或含有私人路径的日志。

<a id="dev"></a>

## 开发指南

### 从哪里改起

浏览器版由 [run.py](run.py) 启动，桌面版由[桌面启动程序](shell/shell_main.py)启动，两者共用同一个 FastAPI 应用。后端负责管理 llama-server 子进程，并为每次启动生成独立的访问密钥。

前端从 [main.tsx](frontend/src/main.tsx) 加载 [Workspace.tsx](frontend/src/Workspace.tsx)，通过 [api.ts](frontend/src/api.ts) 调用后端接口。

| 要改的功能 | 相关源码 | 回归测试重点 |
|---|---|---|
| 导入、任务和队列 | [importSession.ts](frontend/src/utils/importSession.ts) · [queue_api.py](backend/queue_api.py) · [queue_store.py](backend/queue_store.py) | 即使文件同名且大小相同，也要分别返回入队回执。调整列表排序不能改变处理顺序。取消任务后，仍能用原文件重试。 |
| 识别与字幕质量 | [main.py](backend/main.py) · [audio_chunk.py](backend/audio_chunk.py) · [text_clean.py](backend/text_clean.py) · [resegment.py](backend/resegment.py) | 长音频相邻分块之间有重叠。某一块重试后仍失败时，可以将它对半切开再试。检查分块交界处有没有重复或时间偏移，并核对缺失区间。 |
| 历史、保存与阅读 | [history.py](backend/history.py) · [pending_results.py](backend/pending_results.py) · [useHistoryResults.ts](frontend/src/hooks/useHistoryResults.ts) | 重新保存时沿用原来的 `attempt_id`，按 `result_version` 选取最新版本。后台任务完成时，正在阅读的正文和播放的音轨都应保持不变。 |
| 扫描、导出与命名 | [workbench.py](backend/workbench.py) · [export_formats.py](backend/export_formats.py) · [subtitle.ts](frontend/src/utils/subtitle.ts) · [exportPlan.ts](frontend/src/utils/exportPlan.ts) | 入队和执行时都要确认路径位于已批准的目录内。对照手动和自动导出的结果，检查重名后缀、ZIP 清单和时长未知时的处理方式。 |
| 模型与总结 | [llamarunner.py](backend/llamarunner.py) · [summary.py](backend/summary.py) · [aligner_gpu.py](backend/aligner_gpu.py) · [forced_aligner.py](backend/forced_aligner.py) | 同一时间只允许一个任务占用模型。访问本机模型服务时保留认证和 `trust_env=False`。测试模型切换、写入失败和原参数恢复。 |

### 本地开发与测试

**请在独立的项目副本中运行测试。** 只要导入 `backend.main`，应用就会初始化本地存储并尝试恢复队列。即使设置了 `SKIP_LLAMA=1`，也只是跳过了识别模型的启动。应用仍会读写 `data/`。

在副本中装好依赖后，进入项目根目录执行以下命令。

```powershell
conda activate qwen3asr
$env:SKIP_LLAMA = "1"
python -m pytest backend -q
npm --prefix frontend run typecheck
npm --prefix frontend run test:export-plan
npm --prefix frontend run test:workbench
npm --prefix frontend run build
```

如果只调试界面，在刚才的终端中运行下方命令启动 API 服务。再打开一个终端，进入项目根目录，运行 `npm --prefix frontend run dev`，然后在浏览器中打开 Vite 输出的地址。Vite 会把 `/api` 请求转发到 `127.0.0.1:8000`。

要用真实模型转写，先停止开发服务。在启动后端的终端中执行 `Remove-Item Env:SKIP_LLAMA`，或另开一个终端启动应用。

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

[CI](.github/workflows/ci.yml) 会检查前端，并运行指定的后端测试。本地执行 `pytest backend` 还会覆盖队列、桌面版、字幕和 VAD 测试。

修改识别流程后，建议用同一段录音生成字幕，再与人工校对的版本对照。以下命令会报告词错误率（WER）、字符错误率（CER）和时间偏移。

```powershell
python tools\subcompare.py reference.srt result.vtt --min-iou 0.3 --html report.html
```

<a id="api"></a>

### 调用本地 API

启动浏览器版后，可以查看本机的 [OpenAPI 定义](http://127.0.0.1:8000/openapi.json)。下面的示例依次查询服务状态、直接转写一个文件、将两个文件加入队列，以及搜索历史记录。运行前请把示例文件名换成本地文件路径。

```powershell
$api = "http://127.0.0.1:8000/api"
Invoke-RestMethod "$api/readiness"
curl.exe -F "file=@interview.wav" -F "align=true" "$api/transcribe"
curl.exe -F "files=@one.mp3" -F "files=@two.mp4" "$api/queue/items"
Invoke-RestMethod "$api/history/search?q=meeting&offset=0&limit=20"
```

调用 `/transcribe` 时，请求会一直等到处理结束。批量提交时，`/queue/items` 会先返回入队回执，之后可以轮询 `/queue` 查看进度。

任务结束时，文字可能还只是临时可读。请检查响应中的 `error`、`history_id` 和 `persistence_state`，确认结果是否已保存到历史记录。模型正忙时，接口可能返回 HTTP 409。

| 操作 | 接口路径（均以 `/api` 开头） |
|---|---|
| 状态与恢复 | `GET /health`、`GET /limits`、`GET /readiness`、`POST /readiness/retry`、`GET /status` |
| 识别与模型 | `POST /transcribe`、`POST /abort`、`POST /align`（CrispASR）、`GET /models`、`POST /models/switch` |
| 队列 | `POST /queue/items`、`POST /queue/reference`、`GET /queue`、`POST /queue/pause`、`POST /queue/resume` |
| 恢复与重试 | `GET /queue/items/{qid}/result`、`POST /queue/items/{qid}/save`（传 `attempt_id`）、`POST /queue/items/{qid}/retry` |
| 历史与续读 | `GET /batches`、`GET /history/search`、`GET /history/{hid}`、`PATCH /history/{hid}/view` |
| 目录与设置 | `POST /workbench/roots`、`GET /workbench/scan?root={rid}`、`GET /workbench/config`、`PUT /workbench/config` |
| 导出与总结 | `POST /queue/items/{qid}/export`、`POST /queue/reexport-batch`、`POST /workbench/summarize`、`POST /workbench/summarize-item`、`GET /workbench/summary-state` |

**用脚本批量处理已批准目录中的文件**

1. 在工作台批准目录，调用 `GET /workbench/config` 获取对应的 `roots[].id`。
2. 用该 ID 扫描目录，从返回的 `items[].rel_path` 中选出要处理的文件。
3. 将这些相对路径提交到 `POST /queue/reference`。请把下方请求体中的目录 ID 和文件路径替换为实际值。

```json
{
  "root_id": "a1b2c3d4e5f6",
  "rel_paths": ["review.mp4", "interviews/guest.wav"],
  "batch_name": "Weekly",
  "align": false
}
```

`GET /history` 最多返回 200 条记录。要遍历全部历史，请用 `/history/search` 分页查询，每页最多 100 条。可以用 `batch_id` 限定批次，用 `filter` 选择全部（`all`）、未查看（`unseen`）或内容不完整（`partial`）的记录。

### 调整显存与处理限制

`start.bat` 和 `shell/start-shell.bat` 都会设置 `CTX_SIZE=32768`、`KV_QUANT=q8_0` 和 `CHUNK_SECONDS=25`。即使启动前已设置这些环境变量，脚本也会覆盖它们。

如果希望后端根据显存自动选择参数，或想手动调参，请先构建前端，再直接运行 `python run.py`。显存不足时，可以尝试以下配置。

```powershell
conda activate qwen3asr
$env:CTX_SIZE = "16384"
$env:KV_QUANT = "q4_0"
python run.py
```

<details>
<summary>环境变量与默认值</summary>

如果没有设置 `CTX_SIZE` 和 `KV_QUANT`，后端会优先采用 `VRAM_GB` 指定的显存容量。未指定时，后端通过 `nvidia-smi` 探测显存，探测失败则按 8 GB 处理。

| 显存容量 | 上下文长度 | KV 缓存量化 |
|---|---|---|
| 不超过 4.5 GB | 16384 | q4_0 |
| 超过 4.5 GB，不超过 8.5 GB | 32768 | q8_0 |
| 超过 8.5 GB | 32768 | f16 |

| 环境变量 | 默认值 | 用途 |
|---|---|---|
| `NGL` / `THREADS` | 99 / 自动 | 加载到 GPU 的模型层数和 CPU 线程数 |
| `CHUNK_SECONDS` / `CHUNK_OVERLAP` | 25 / 1.5 | 每块的时长和相邻块的重叠时长，单位为秒 |
| `ASR_LANGUAGE` / `ASR_TEMPERATURE` | 自动 / 0 | 识别语言和采样温度 |
| `ASR_MAX_RETRIES` / `ASR_RESPLIT` | 2 / 1 | 每块的重试次数，以及重试失败后是否将该块对半切分 |
| `ASR_PROMPT_MAX_CHARS` | 200 | 从上一块提取上下文时的字符数上限 |
| `ALIGNER_BACKEND` / `GPU_ALIGNER_MODEL_PATH` | gpu / `models/aligner/official/` | 对齐后端和本地 GPU 模型目录 |
| `ALIGN_N_THREADS` / `ALIGN_MAX_WORKERS` | 4 / 3 | 每次 CPU 对齐使用的线程数和并行处理的分块数，后者限制在 1–4 |
| `ALIGN_MAX_CHARS` / `ASR_MAX_ALIGN_TEXT_CHARS` | 400 / 50000 | 单个分块和独立对齐请求各自的字符数上限 |
| `ASR_MAX_UPLOAD_BYTES` / `ASR_MAX_AUDIO_DURATION` | 2 GiB / 43200 s | 上传大小和媒体时长上限。一次上传多个文件时，整个请求的 Content-Length 也受大小限制。 |
| `ASR_QUEUE_MAX_ENTRIES` / `ASR_QUEUE_MAX_BYTES` | 500 / 16 GiB | 队列中未完成的任务数上限和暂存上传文件的总容量上限 |
| `ASR_PENDING_MAX_BYTES` | 64 MiB | 保存失败时，临时结果可占用的空间上限 |
| `ASR_AUDIO_CACHE_MAX_BYTES` / `ASR_AUDIO_CACHE_MAX_ENTRIES` | 4 GiB / 200 | 音轨缓存的总容量和文件数量上限 |
| `HOST` / `PORT` / `ASR_ALLOWED_HOSTS` | 127.0.0.1 / 8000 / 空 | 监听地址、端口，以及监听非回环地址时允许的 Host 列表 |
| `ASR_NO_BROWSER` / `SKIP_LLAMA` | 0 / 0 | 前者设为 1 时不自动打开浏览器，后者设为 1 时跳过识别模型的启动 |

设置容量上限时，请填写以**字节**为单位的整数。应用启动后，可查看[当前生效的限制](http://127.0.0.1:8000/api/limits)。

</details>

### 构建 Windows 发行包

> **重新打包前，请先备份旧版中的用户数据。** [build.bat](build.bat) 会删除项目根目录下的 `build/` 和 `dist/`，还会删除本次构建目标对应的旧发行目录，连同其中的 `data/` 一起删除。请把需要保留的文件备份到这些目录之外。

```powershell
.\build.bat both
```

只构建一个版本时，把 `both` 换成 `app`（浏览器版）或 `shell`（桌面版）。两个版本的可执行文件分别为 `Qwen3-ASR\asr-app.exe` 和 `Qwen3-ASR-Shell\asr-shell.exe`。

打包脚本会复制本机的 `bin/` 和 `models/`。发布前，请核对包内文件和模型，确认第三方许可条款，并在目标机器上测试 FFmpeg、语音识别和计划提供的可选功能。

### 反馈问题

提交 [Issue](https://github.com/Osanai-Yuki/Qwen3-ASR1.7B-TsGUI/issues) 时，请说明如何复现问题，并附上提交号、启动方式、显卡型号和显存容量、媒体格式和时长，以及是否启用了对齐或总结。

桌面版日志位于 `data/logs/asr.log`。粘贴报错前，请先隐去敏感信息。如果是字幕问题，请附上一小段可以公开的样例，并标明预期的起止时间。

### 许可说明

应用代码按现状提供。模型、运行库和[内置字体](frontend/public/fonts/)分别遵循各自发布方的许可条款。
