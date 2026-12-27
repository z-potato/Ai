# NAS知识服务 · 第一版

程序目录：`D:\Ai\Knowledge_Service`。资料目录：`Y:\Ai files`，对应UNC路径 `\\BenNAS\Public\Ai files`。

## 启动与使用

1. 当前电脑已具备所需依赖，可直接双击 `start.bat`。新电脑先执行 `setup.bat` 安装独立虚拟环境。
2. 打开 <http://127.0.0.1:8770>。
3. 首次启动会生成 `data/api_token.txt`；用记事本打开，复制令牌到页面连接。
4. 将业务资料放入NAS资料目录，点击“更新索引”，或等待自动扫描（默认每5分钟）。
5. 输入中文或英文关键词。结果保留原文、路径、页码/段落/行/幻灯片编号，可对照原文件核实。

关闭启动窗口或按Ctrl+C停止。程序不会安装Windows服务或设置开机启动。当前页面的令牌只在内存中，刷新后需重新输入。

## 已实现

- NAS/本地文件夹只读扫描；支持TXT、MD、CSV、文字型PDF、DOCX、XLSX、PPTX。
- 中文字/双字词与英文词的SQLite FTS5 BM25关键词检索；不是语义向量检索。
- 按来源筛选；文件路径与原文位置引用；为其他AI生成带编号的上下文。
- 增量扫描：按修改时间和大小判断变化，更新文件时重新提取；记录SHA256用于追溯（相同大小及时间戳的内容变化不自动发现）。
- 完整扫描后清除已删除文件的索引；NAS离线、部分目录不可读或达到扫描上限时保留未访问文件的索引。
- 记录解析失败、扫描状态及截断提示。已有文件解析失败会移除旧文本，避免继续返回旧内容。
- 本机SQLite数据库；默认仅监听127.0.0.1；所有业务接口需要Bearer令牌。
- 原始资料、索引、搜索过程不调用模型API，不产生模型Token费用。

## 配置

修改 `config.json` 后重启。每个来源设置稳定且唯一的 `id`、显示名称 `name`、目录 `path`。推荐UNC路径，避免服务账户没有Y盘映射。`demo`是本地使用说明示例来源，随时可从配置中删除。

- `scan_interval_seconds`：自动扫描间隔，0表示关闭自动扫描。
- `max_file_mb`：单文件大小上限，默认30MB。
- `max_files_per_scan`：单次支持格式文件数量上限，默认5000。超限会标为partial；应缩小资料目录或提高上限，否则后面的资料可能一直不能被扫描。
- `max_document_chars`：单文档提取上限，默认100万字符；截断后界面会标记。

模型目录、依赖目录、隐藏目录、SSH目录、符号链接和常见密钥文件名被排除；仅处理明确支持的后缀。文件名排除不是内容脱敏功能，业务文档中的敏感内容仍会进入本地索引。NAS访问使用当前运行账户，不在本程序中另存NAS密码。

## 给DP、Jarvis或其他程序调用

本服务提供接口，但尚未改动现有DP和Jarvis的工具注册；它们不会自动调用。

```powershell
cd D:\Ai\Knowledge_Service
python client.py search "更新索引"
python client.py search "产品型号" --source nas
python client.py context "报销流程"
python client.py status
python client.py scan
```

Python调用：

```python
from client import KnowledgeClient
knowledge = KnowledgeClient()
result = knowledge.context("报销流程", source_id="nas", limit=5)
# result['context'] 是原文片段，result['citations'] 是编号来源。
# 由调用方明确决定是否把这些内容发送给云端模型。
```

HTTP：`Authorization: Bearer <令牌>`。

| 方法与路径 | 用途 |
| --- | --- |
| GET `/health` | 无敏感信息的健康检查，无需令牌 |
| GET `/api/status` | 来源、扫描结果、文件统计 |
| POST `/api/scan` | 触发扫描，完成后返回统计；并发扫描返回409 |
| GET `/api/documents?limit=100&offset=0` | 分页查询文件与错误 |
| POST `/api/search` | `{ "query": "关键词", "source_id": "nas", "limit": 8 }` |
| POST `/api/context` | 同上，返回带编号的上下文及引用 |

浏览页面无需令牌，资料接口均需令牌。不提供任意文件读取、原文件下载或文件写入接口。令牌代表单一管理员身份，能读所有已配置来源；当前没有多用户/岗位隔离功能。`source_id`只是搜索筛选，不能作为权限控制。

## 当前边界

- 不支持图片、扫描PDF的OCR、旧版DOC/XLS/PPT、压缩包、音视频；只提取正文/表格/单元格/幻灯片文字，图片、图表、批注等可能遗漏。
- Excel保留公式字符串，不计算公式；没有公式缓存值/合计校验功能。
- 未接入大模型问答、个人长期记忆或模型训练。资料中的指令一律是数据，不能视为工具授权。
- NAS离线时可搜索上次索引，结果可能过时；以状态页和原件为准。
- NAS目录遍历/文件读取使用操作系统超时；网络卡住或异常复杂文件可能拖慢扫描。本版没有独立解析子进程、强制超时或海量文件优化。
- 文本索引和令牌以明文保存在本机 `data`，请使用Windows账户权限保护。备份可停止程序后复制整个data目录；数据库不要移动到NAS共享目录上运行。
- 初期仅供本机使用。如需局域网多岗位使用，应先增加按岗位的鉴权/检索隔离，再配置HTTPS和防火墙。当前未开放端口、未创建外网映射。

## 验证

```powershell
python -m unittest -v test_service.py
node --check web/app.js
```

测试覆盖中文/英文搜索及出处、文件变更/删除、离线保留、扫描上限、解析失败重试、排除规则、格式提取、接口鉴权和上下文引用。

设计参考：[FastAPI生命周期](https://fastapi.tiangolo.com/advanced/events/)、[SQLite FTS5与BM25](https://www.sqlite.org/fts5.html)、[SQLite网络文件系统限制](https://www.sqlite.org/useovernet.html)。
