# 可复用语音模块

本目录统一管理语音识别、语音合成、火山引擎 API 配置、浏览器录音播放程序和调用示例。既可由 Jarvis 导入，也可供其他应用独立调用，无需启动聊天程序。

## 文件位置

| 位置 | 用途 |
| --- | --- |
| `.env` | 实际 API 凭据、音色、语速、音调和本机服务令牌 |
| `.env.example` | 不含真实凭据的配置模板 |
| `__init__.py` | Python 公共接口 |
| `asr.py` | 音频解码与语音识别，支持火山主链路和可选本地模型 |
| `volc.py` | 火山 ASR 2.0 与 TTS 2.0 接口 |
| `config.py` | 从本目录加载配置，与调用程序的工作目录无关 |
| `cli.py`、`__main__.py` | 命令行入口 |
| `service.py`、`start-service.bat` | 供其他应用调用的本机 HTTP 服务 |
| `web/` | 可复用的浏览器录音、识别预览、朗读、停止与声音设置 |
| `samples/` | 已生成的示例音频 |
| `models/`、`setup_model.py` | 可选本地 ASR 模型和下载脚本 |
| `examples/` | Python 直接调用及 HTTP 客户端示例 |
| `requirements.txt` | 语音功能的 Python 依赖 |

## 配置

实际凭据已经迁移到 `D:\Ai\Voice\.env`，Jarvis 根目录不再存放语音设置。系统环境变量优先于本目录 `.env`；修改文件后重启使用本模块的进程。不要把整个目录连同 `.env` 分享给其他人。

现有变量名为兼容原 Jarvis 而保留：`JARVIS_ASR_PROVIDER` 选择 `volc` 或 `local`；`JARVIS_TTS_PROVIDER` 控制 Jarvis 页面使用火山合成或浏览器朗读。Python `synthesize` 和独立服务的合成接口调用火山 TTS；浏览器朗读只在网页中执行。

火山语音使用 `VOLC_APP_ID`、`VOLC_ACCESS_TOKEN`、`VOLC_ASR_RESOURCE_ID` 和 `VOLC_TTS_RESOURCE_ID`。默认音色、语速、音调分别为 `VOLC_TTS_SPEAKER`、`VOLC_TTS_RATE`、`VOLC_TTS_PITCH`。仅使用语音凭据，不使用云账户 AK/SK。

`VOICE_API_TOKEN` 是本机 HTTP 服务自己的令牌，与火山 Token 不同。迁移时已生成并保存在 `.env`。新环境中如果未设置，则首次启动服务时生成到 `Voice/data/api.token`。调用端只需本机服务令牌，无须持有火山凭据。

## 命令行调用

下列命令可在任意工作目录运行：

```powershell
python D:\Ai\Voice\cli.py status
python D:\Ai\Voice\cli.py transcribe D:\Ai\Voice\samples\jarvis_voice_demo_v4.wav
python D:\Ai\Voice\cli.py speak --text "你好，我是贾维斯" --rate 20 --pitch 2 --out D:\Ai\Voice\outputs\hello.mp3
python D:\Ai\Voice\cli.py speak --text-file D:\文字.txt --out D:\回复.mp3
```

合成会保存音频，不自动通过扬声器播放。识别返回 JSON，包含 `text`、音频时长和处理耗时。首次安装依赖可运行 `python -m pip install -r D:\Ai\Voice\requirements.txt`。

## Python 直接调用

将 `D:\Ai` 加入应用的 Python 模块搜索路径：

```python
import sys
from pathlib import Path

sys.path.insert(0, r"D:\Ai")
from Voice import transcribe, synthesize, status

result = transcribe(Path(r"D:\输入.wav").read_bytes())
print(result["text"])
Path(r"D:\回复.mp3").write_bytes(synthesize("你好", rate=20, pitch=2))
```

这些同步函数适合普通脚本；异步应用应在线程执行器中调用，避免阻塞事件循环。此方式不导入 Jarvis，也不启动本机服务。

## HTTP 调用

双击 `start-service.bat`，或运行：

```powershell
python D:\Ai\Voice\cli.py serve --port 8766
```

服务仅监听 `127.0.0.1`，不向局域网公开。调用需携带 `Authorization: Bearer <VOICE_API_TOKEN>`，服务不会在响应或日志中返回火山凭据。停止启动终端或按 Ctrl+C 可结束服务；隐藏运行时可按 PID 结束对应进程。

| 方法和路径 | 输入 | 返回 |
| --- | --- | --- |
| `GET /v1/status` | 无请求体 | 不含密钥的配置状态 JSON |
| `POST /v1/transcribe` | 音频原始字节，使用音频 Content-Type | 识别结果 JSON |
| `POST /v1/speak` | JSON：`text`、可选 `rate`、`pitch` | MP3 原始字节，`audio/mpeg` |

调用端可将本机服务令牌放入自己的环境变量 `VOICE_API_TOKEN`，参考 `examples/http_client.py`：

```python
import json
import os
import urllib.request

req = urllib.request.Request(
    "http://127.0.0.1:8766/v1/speak",
    data=json.dumps({"text": "你好", "rate": 20, "pitch": 2}).encode(),
    headers={"Authorization": "Bearer " + os.environ["VOICE_API_TOKEN"],
             "Content-Type": "application/json"},
)
with urllib.request.urlopen(req, timeout=90) as response:
    audio = response.read()
```

此接口面向本机应用后端，不开放跨站浏览器 CORS。网页应用应由自己的后端转发请求，避免把服务令牌放到公开页面。忙碌时返回 HTTP 409，由调用端稍后重试。

## 浏览器组件

`web/voice.js` 提供 `createVoiceController(options)`。Jarvis 使用自己的后端代理 `/api/transcribe` 和 `/api/speak`，与其他应用共用 Python 实现及配置。组件不持有火山凭据。

组件的 UI 片段位于 `web/header.html`、`web/toolbar.html`、`web/settings.html`，样式位于 `web/voice.css`。宿主将片段插入页面，提供 `input` 输入框和 `voice-notice` 提示元素，并通过 `getState`、`isBusy`、`setBusy`、`status`、`requestHeaders` 回调对接应用。可以覆盖 `transcribeUrl` 和 `speakUrl`。创建后返回 `speak`、`stopSpeech`、`setBusy`、`updateNotice` 和 `enabled` 方法。

录音由用户点击并授权麦克风后开始，支持停止和取消。识别结果填入输入框，不自动发送聊天，也不自动执行操作。当前是停止录音后识别，尚未实现边说边显示文字。朗读在收到完整回复后分段合成，支持停止本机播放。停止播放不会撤销已发往云端的请求或费用。

## 范围与验证

音频单次最大 8MB、最长60秒，支持 WAV、WebM、MP3、M4A 和 OGG；合成单次文本为1到1500字符。音频不自动长期保存，命令行明确指定的输出文件和示例除外。火山主链路将音频或朗读文字发送到火山引擎，消耗对应资源额度。

本地备用识别模型默认位于 `Voice/models/asr-small`。在 `D:\Ai` 运行 `python -m Voice.setup_model` 下载；下载脚本固定版本并核验哈希。当前火山主链路不要求本地模型下载完整。

在 `D:\Ai` 执行检查：

```powershell
python -m unittest -v test_jarvis.py Voice.test_voice Voice.test_package
node --check Voice/web/voice.js
node --check web/app.js
```

实际麦克风的设备、权限、噪声和口音仍需使用者录音验收。
