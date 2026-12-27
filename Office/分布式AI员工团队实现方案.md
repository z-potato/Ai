# 分布式 AI 员工团队实现方案（AI主管 + 多岗位AI节点）

> 场景定义：不是一台电脑上"一个模型扮演多个角色"，而是**十几台不同岗位的电脑各自运行一个 AI 节点，由中央 AI 主管统一调度**。
> 文档整理日期：2026-12-03

---

## 一、架构总览：控制平面 + 执行平面

### 1. 控制平面：AI 主管（中央调度中心）

部署在一台主服务器或云端，只做管理，不做具体业务执行。

| 职能 | 说明 |
| ---- | ---- |
| 任务接收与拆解 | 接收人类指令，把大任务拆成多个子任务并匹配岗位 |
| 任务分发与路由 | 把子任务推送到对应电脑的 AI 节点执行 |
| 状态全局管控 | 实时监控每台电脑的任务进度、运行状态、负载 |
| 成果审核与回流 | 回收产出、质量校验，不合格打回重跑 |
| 依赖编排 | 控制串行/并行/条件分支（如财务算完预算，策划才能出方案） |
| 异常兜底 | 节点宕机、超时、失败时自动重试或转派 |

### 2. 执行平面：AI 员工（分布式节点）

每台岗位电脑运行一个独立 Agent 节点，只听调度中心指令。

- **独立本地环境**：设计岗有 GPU + 画图模型；财务岗连本地财务系统；开发岗有代码仓库权限
- **专属工具权限**：只调用本岗位授权的工具与数据，符合权限隔离
- **本地数据处理**：敏感数据不出本机，只回传结果
- **长连接待命**：平时待机，收到指令启动执行，完成后上报

---

## 二、通信机制（三种模式）

### 1. 消息队列模式（最主流）
调度中心把任务写入消息队列（RabbitMQ / Kafka / Redis），各节点订阅自己的岗位队列，执行完写回结果队列。

- 优点：强解耦、任务可持久化、可重试，单机掉线不影响整体
- 适用：十几到上百台节点的企业级场景

### 2. API 回调模式（简单场景）
调度中心提供任务 API，节点轮询拉取，或节点暴露接口由中心推送。

- 优点：实现简单
- 缺点：规模大时管理成本高、实时性一般

### 3. Agent 点对点通信（复杂协作）
岗位节点之间可直接通信（如设计节点把素材推给文案节点），基于 P2P 或服务网格实现。

---

## 三、每台电脑上的 AI 节点组成

1. **节点客户端**：常驻后台程序（Python 服务 / Windows 服务 / Docker 容器），负责通信、心跳、收发任务
2. **岗位大模型**：本地部署开源模型（敏感岗）或调用云端 API（通用岗）；不同岗位可用不同模型
3. **本地工具集**：真正能操作本机软件与数据
   - 设计岗：PS、Stable Diffusion、素材库
   - 财务岗：Excel、金蝶/用友、报表生成
   - 开发岗：代码仓库、编译工具、测试
   - 办公岗：Outlook、企业微信、本地文档
4. **本地知识库**：岗位专属业务数据与规范，存本地向量库，不上传中央

---

## 四、AI 主管的任务调度生命周期

1. **任务接入**：管理后台下发需求，或业务系统自动触发
2. **任务拆解与规划**：主管大模型输出结构化任务清单（岗位、输入、输出、依赖、超时）
3. **任务分发**：调度引擎按节点负载与在线状态派发
4. **状态追踪**：节点定时上报进度（排队/执行中/完成/失败），看板可视化
5. **结果审核**：主管大模型按标准校验，不通过则附修改意见打回原节点
6. **成果汇总**：全部完成后整合交付给人或业务系统
7. **日志审计**：全流程留痕，可追溯（哪台机器、什么时间、做了什么、输出什么）

---

## 五、技术栈选型

| 层级 | 可选方案 |
| ---- | ---- |
| 调度中心框架 | LangGraph、Celery、自研 FastAPI 服务 |
| 消息中间件 | RabbitMQ / Redis / Kafka |
| 节点运行时 | 基于 LangChain / CrewAI + 本地工具封装 |
| 模型层 | 云端 API（通用岗）+ 本地开源模型（敏感岗）混合 |
| 管理后台 | Web 看板（节点状态、任务进度、日志）|
| 部署方式 | 每台电脑跑 Docker 容器或 Windows 服务，开机自启 |

---

## 六、为什么必须分布式，而不是集中一台服务器

1. **数据安全**：财务、研发、人事敏感数据不出本机，符合合规要求
2. **环境隔离**：各岗位依赖不同软件、硬件、权限，放一起会冲突
3. **资源适配**：设计岗要 GPU，办公岗只需 CPU，按需配硬件，成本更低
4. **稳定性**：单机故障不影响全局，可冗余备份
5. **权限管控**：每个节点只有本岗位权限，避免一个 AI 拥有全公司权限

---

## 七、最简可运行骨架代码（FastAPI + Redis + Python 节点）

### 依赖安装

```bash
pip install fastapi uvicorn redis pydantic
```

Redis 部署在一台可被所有电脑访问的机器上（Docker 或本地服务均可）。

### 1. 公共配置 `common.py`

```python
import redis
from pydantic import BaseModel
from typing import Optional, Dict

# ========== 全局配置 ==========
REDIS_HOST = "127.0.0.1"   # 生产环境换成 Redis 服务器 IP
REDIS_PORT = 6379
REDIS_DB = 0

# 岗位队列映射，新增岗位在此扩展
QUEUE_MAP = {
    "copywriter": "task_queue:copywriter",  # 文案岗
    "designer": "task_queue:designer",      # 设计岗
}

STATUS_PENDING = "pending"
STATUS_RUNNING = "running"
STATUS_SUCCESS = "success"
STATUS_FAILED = "failed"

# ========== 任务数据模型 ==========
class Task(BaseModel):
    task_id: str
    role: str
    input_data: Dict
    status: str = STATUS_PENDING
    output_data: Optional[Dict] = None
    error_msg: Optional[str] = None

# ========== Redis 工具 ==========
def get_redis_client() -> redis.Redis:
    return redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB, decode_responses=True)
```

### 2. 主管调度服务 `master.py`（部署在主控机）

```python
import uuid
from fastapi import FastAPI, HTTPException
from common import get_redis_client, Task, QUEUE_MAP, STATUS_PENDING

app = FastAPI(title="AI主管调度中心")
r = get_redis_client()

@app.post("/submit_task", summary="提交任务给指定岗位AI员工")
def submit_task(role: str, input_data: dict):
    if role not in QUEUE_MAP:
        raise HTTPException(status_code=400,
            detail=f"未知岗位：{role}，可选：{list(QUEUE_MAP.keys())}")

    task_id = str(uuid.uuid4())
    task = Task(task_id=task_id, role=role, input_data=input_data, status=STATUS_PENDING)

    r.hset(f"task:{task_id}", mapping=task.model_dump())   # 存任务详情
    r.lpush(QUEUE_MAP[role], task_id)                        # 推入岗位队列

    return {"code": 0, "msg": "任务已下发", "task_id": task_id}

@app.get("/task_status/{task_id}", summary="查询任务状态与结果")
def get_task_status(task_id: str):
    data = r.hgetall(f"task:{task_id}")
    if not data:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {
        "code": 0,
        "data": {
            "task_id": data.get("task_id"),
            "role": data.get("role"),
            "status": data.get("status"),
            "input_data": eval(data.get("input_data")),
            "output_data": eval(data.get("output_data")) if data.get("output_data") else None,
            "error_msg": data.get("error_msg")
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

### 3. 员工节点 `worker_copywriter.py`（部署在文案岗电脑）

```python
import time
from common import get_redis_client, QUEUE_MAP, STATUS_RUNNING, STATUS_SUCCESS, STATUS_FAILED

r = get_redis_client()
ROLE = "copywriter"
QUEUE_NAME = QUEUE_MAP[ROLE]

def do_real_work(input_data: dict) -> dict:
    """替换为真实业务：调用大模型、操作本地 Excel、内网系统等"""
    title = input_data.get("title", "无标题")
    time.sleep(3)
    return {
        "article": f"这是关于【{title}】的AI生成文案",
        "word_count": 120,
        "worker": ROLE
    }

def run_worker():
    print(f"✅ AI员工[{ROLE}]已启动，等待任务中...")
    while True:
        _, task_id = r.brpop(QUEUE_NAME)          # 阻塞拉取，无任务不占CPU
        task_data = r.hgetall(f"task:{task_id}")
        if not task_data:
            continue

        r.hset(f"task:{task_id}", "status", STATUS_RUNNING)
        print(f"📌 收到任务：{task_id}，开始执行...")
        try:
            output = do_real_work(eval(task_data["input_data"]))
            r.hset(f"task:{task_id}", mapping={
                "status": STATUS_SUCCESS,
                "output_data": str(output)
            })
            print(f"✅ 任务完成：{task_id}")
        except Exception as e:
            r.hset(f"task:{task_id}", mapping={
                "status": STATUS_FAILED,
                "error_msg": str(e)
            })
            print(f"❌ 任务失败：{task_id}，{e}")

if __name__ == "__main__":
    run_worker()
```

### 4. 设计岗节点 `worker_designer.py`
只需复制上文件，把 `ROLE = "designer"` 和 `do_real_work()` 内部逻辑换成调本地绘图工具即可。

---

## 八、运行与测试

1. 启动 Redis
2. 主控机启动主管：`python master.py`
3. 文案岗电脑启动：`python worker_copywriter.py`
4. 设计岗电脑启动：`python worker_designer.py`

下发任务：

```http
POST http://主管IP:8000/submit_task?role=copywriter
Content-Type: application/json

{ "title": "双12保温杯营销文案" }
```

查询状态：

```http
GET http://主管IP:8000/task_status/{task_id}
```

状态流转：`pending → running → success`。

---

## 九、生产环境必须补充的能力

1. **任务编排**：串行依赖（文案完成自动派设计）、多岗位并行
2. **超时与重试**：超时中断、失败重试、超阈值告警
3. **节点心跳**：实时监控离线与负载
4. **结果审核**：主管侧大模型校验，不合格自动打回
5. **权限与安全**：Redis 密码、接口 Token 鉴权、敏感数据本地加密
6. **管理后台**：节点状态、任务进度、历史日志可视化
7. **容器化**：员工节点打包 Docker 镜像，批量部署

---

## 十、落地现状与边界

**已经可落地的场景**：客服工单分配、数据处理（报表/单据/票据）、内容生产（文案/设计/剪辑协作）、IT 运维巡检。

**仍需人兜底**：完全无人值守的全自动 AI 部门尚不现实，主流模式是「人提需求 → 主管调度 → 各岗位节点执行 → 人审核确认」。

**性能限制**：
- 复杂任务容易拆解偏差、产出幻觉
- Token 成本随节点数量成倍增长
- 最适合规则明确、重复性高的标准化流程

> （注：部分内容由豆包 AI 生成）