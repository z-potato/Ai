# ChatGPT / Codex 与 DEEPSEEK-HARNESS 接续开发

流程参考 `D:\Stock\gpt_dp`。两边各自开发和验证，通过明确的提交与验收记录交接。`D:\Ai` 是现有项目和本机运行目录，`D:\Ai_DP` 是同一 Git 仓库的独立开发工作树。角色、分支与交接文件见 [交接入口](HANDOFF.md)。

## 接手

1. 在自己的工作树运行 `git status --short --branch`，确认分支、未提交改动和暂存区。遇到与任务重叠的改动，先核对归属并保留现场。需要从共享服务接续时，核对实际进程、端口、数据目录和正在进行的写入，再接手。
2. 在本机从交出方分支读取记录。两套工作树共享 Git 分支引用，可以直接核对提交。跨机器接手时，等交出方发布后运行 `git fetch origin`，将命令中的 `refs/heads/` 换成 `refs/remotes/origin/`。本机分支与远程记录含义不同时，按本次交接注明的来源读取。

   ```powershell
   # Codex 接手 DeepSeek 的交付
   git -C D:/Ai show refs/heads/DEEPSEEK_V1.0:gpt_dp/HANDOFF_CHATGPT.md

   # DeepSeek 接手 Codex 的交付
   git -C D:/Ai_DP show refs/heads/GPT_V1.0:gpt_dp/HANDOFF_DEEPSEEK.md
   ```

3. 用 `git show <提交号>` 审查记录列出的业务提交、基线与依赖。只接入本轮需要的提交，必要时按依赖顺序用 `git cherry-pick -x <提交号>`。只留本机的改动按交接记录中的路径逐项核对。保留两边各自的未提交工作，避免整目录覆盖。遇到冲突时先核对双方改动的用途，再处理或记录阻塞。
4. 从受影响模块的正常入口复核结果。Jarvis 主程序用 `python -B -m unittest -v test_jarvis.py`，主站前端用 `node --check web/app.js`。其他模块按各自 README 执行，记录实测、失败项和待验证项。

## 交出

1. 在自己的分支审查并提交本轮改动。把业务提交和交接记录分开提交，便于接手方选择性接入。
2. 用 [统一模板](TEMPLATE.md) 更新自己负责的交接文件，写明北京时间、范围、已验证基线、本轮提交、验收证据、下一步及未完成事项。临时进程或只存在于本机的产物要记录可核对的位置和状态。用 `git show HEAD:gpt_dp/<交接文件名>` 检查已提交的交接记录。
3. 同机交接直接使用本地提交。需要跨机器且用户要求发布时，从自己的分支推送到对应远程分支，用 `git ls-remote --heads origin refs/heads/<交出分支>` 核对远程提交号。`main` 的集成独立处理。

   ```powershell
   # 对应角色只运行自己的一条
   git -C D:/Ai push -u origin refs/heads/GPT_V1.0:refs/heads/GPT_V1.0
   git -C D:/Ai_DP push -u origin refs/heads/DEEPSEEK_V1.0:refs/heads/DEEPSEEK_V1.0
   ```

## Jarvis 本机资源

- 主程序、Voice、知识服务默认使用 `127.0.0.1` 的 `8765`、`8766`、`8770` 端口。本机运行实例仍从 `D:\Ai` 管理。开发验证优先使用临时数据与独立端口。操作共用实例、SQLite 数据或设备前，确认上一方已停止相关操作，再在交接中记录影响范围和验证结果。
- `.env`、数据库、知识索引、个人资料、模型、虚拟环境和任务运行记录留在所属本机目录。新工作树按需要单独准备环境，知识服务对 NAS 保持只读。[项目硬性约束](../README.md#硬性约束改动前必读)
- DEEPSEEK-HARNESS 按本流程接手本机代码开发。`Ai_Assistant/` 是项目已有的 API 分派入口，负责交付受限草案并由主助手验收。[DP 协作助手说明](../Ai_Assistant/SKILL.md)
