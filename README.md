# JARVIS · 中文个人助理

第一版以中文连续对话为主。Python 3.11+，文字聊天无需第三方依赖；语音功能使用可选依赖。

后续开发路线见 [Jarvis 个人模型与代理实现计划](IMPLEMENTATION_PLAN.md)，先建立文字与语音沟通，再从个人记忆、知识检索、任务执行逐步推进到专属模型微调。

## 启动

双击 `start.bat`，或在本文件夹运行：

```powershell
python jarvis.py
```

浏览器访问 http://127.0.0.1:8765 。关闭终端或按 Ctrl+C 停止服务。
如果端口被占用，可运行 `python jarvis.py --port 8766`。

## 模型配置

默认读取系统环境变量：存在 `DASHSCOPE_API_KEY` 时使用通义千问 `qwen-plus`；否则尝试 Ollama。
密钥只在 Python 后端使用，不会发送给浏览器。可以复制 `.env.example` 为 `.env` 覆盖默认配置；已有系统环境变量优先，修改后需重启服务。

通义千问及其他兼容服务：设置 `JARVIS_PROVIDER`、`JARVIS_MODEL`、`JARVIS_BASE_URL`、`JARVIS_API_KEY`。API 地址与密钥的地域必须匹配。

Ollama：先安装并启动 Ollama，下载支持工具调用的模型，然后配置：

```ini
JARVIS_PROVIDER=ollama
JARVIS_MODEL=qwen3:8b
OLLAMA_SERVER_URL=http://127.0.0.1:11434
```

模型大小应按显存和内存选择；此项目不会自动下载模型。

## 已有能力

- 中文流式回复：有文字生成时立即显示，无需等待整段结束。
- 多会话历史：保存在 `data/jarvis.db`，重启后可从侧栏继续。
- 上下文控制：按完整用户轮次保留近期约32000字符上下文；最新一轮完整保留，可能超过此预算。旧聊天仍在本地，但不会全部发送给模型；没有自动语义检索或摘要。
- 长期记忆：可说“请记住我喜欢简洁的中文回答”，确认后保存；也可要求忘记。
- 火山豆包语音识别 2.0：点击“说话”录音，再点“停止并识别”；结果填入输入框，可修改后发送。支持导入音频，单段最长60秒、最大8MB。
- 火山豆包语音合成 2.0：可开启自动朗读，或点击回复下方“朗读”。“声音”设置中可调语速与音调，支持试听和停止播报。当前音色为晓荷。
- 文件工具：仅访问 `workspace`，支持列目录、读取 UTF-8 文本、确认后创建或替换文本。单文件读取上限100KB。
- 软件工具：确认后启动记事本、计算器或工作区文件管理器。
- 所有工具结果可在对话中展开查看；确认操作持久化，重启后仍可处理。

## 数据和限制

会话、记忆、工具审计记录存储在本地 SQLite 数据库，未加密。仅监听本机回环地址，使用请求令牌和来源校验；不要通过反向代理或端口映射暴露到互联网。

**云端模式下，发送给模型的内容包括近期对话、长期记忆和工具读取结果，并可能产生模型服务费用。** 改为本机 Ollama 可避免发送到云端模型；若将 Ollama 地址设置为远程服务器，数据仍会发送到该服务器。

目前没有联网搜索、屏幕理解、任意命令执行、后台自主工作、视觉输入或真正的电影级全能能力。模型可能出错，以实际工具结果为准。文件和记忆是输入数据，不能充当授权；写文件和启动软件均需界面确认。没有文件删除工具。

## 语音配置与使用

语音程序、API 配置、浏览器组件、依赖和示例已统一迁移至 [Voice](Voice/README.md)。实际语音配置只保存在 `Voice/.env`，Jarvis 自动加载。

点击“说话”录音，停止后检查识别文字再发送；可开启朗读并调整声音。其他应用可直接导入 `Voice`，或调用独立本机服务 `http://127.0.0.1:8766`。详细调用方式、鉴权和命令行示例见 [语音模块说明](Voice/README.md)。

## 验证与扩展

```powershell
python -m unittest -v test_jarvis.py Voice.test_voice Voice.test_package
node --check web/app.js
```

`jarvis.py` 包含服务端、模型适配器、工具注册表 `TOOLS` 和工具执行器 `run_tool`。`web/` 为本地界面。新增有副作用的工具时，应加入 `MUTATING`，让执行经过确认流程。密钥放在环境变量或 `.env`，不要写进代码。

接口参考：[通义千问 OpenAI 兼容接口](https://www.alibabacloud.com/help/en/model-studio/compatibility-of-openai-with-dashscope)、[Ollama API](https://docs.ollama.com/api)。

语音接口：[豆包一句话识别](https://docs.volcengine.com/docs/doubao-voice/unidirectional-streaming-automatic-speech-recognition-websocket?lang=zh)、[豆包语音合成](https://docs.volcengine.com/docs/doubao-voice/unidirectional-streaming-text-to-speech-http?lang=zh)。


## 环境重建与仓库规则

虚拟环境、依赖目录和密钥**只存在于本机**，仓库里只保存依赖清单与重建命令。

### 一键重建环境

```powershell
.\setup_env.ps1                        # 重建全部
.\setup_env.ps1 -Project Invoice       # 只重建报销助手
.\setup_env.ps1 -Project Voice -Force  # 强制删除后重建
```

脚本优先读取 `requirements.lock.txt`（版本精确），没有则用 `requirements.txt`，在本机创建 `venv` 并安装依赖，默认走清华镜像。

| 项目 | 依赖清单 | 说明 |
|---|---|---|
| Invoice | requirements.lock.txt | PyQt6 报销助手，原环境 Python 3.13.1 |
| Knowledge_Service | requirements.txt | FastAPI 知识服务 |
| Voice | requirements.txt | faster-whisper 语音模块 |

`jarvis.py` 与 `web/` 只用标准库，无需虚拟环境。

### 不入库的内容

`venv/`、`node_modules/`、`__pycache__/`、`.env`、`*.log` 由三层规则拦截：

1. **全局忽略** `hooks/gitignore_global`（规则模板存于仓库）→ 由脚本安装为 `~/.gitignore_global`，对本机所有仓库生效
2. **仓库忽略** `.gitignore`——本仓库生效
3. **提交拦截** `hooks/pre-commit`——误加进索引时直接拒绝提交

三层规则源文件全部放在 `hooks/` 下随仓库同步，**不需要手动复制任何文件**。

新机器克隆后执行一次：

```powershell
.\install_rules.ps1   # 安装全局忽略 + 启用提交拦截 + 自检
.\setup_env.ps1       # 按依赖清单重建虚拟环境
```

`.env` 等密钥不随仓库同步，需从密码管理器或私有备份恢复；字段参考各项目的 `.env.example`。