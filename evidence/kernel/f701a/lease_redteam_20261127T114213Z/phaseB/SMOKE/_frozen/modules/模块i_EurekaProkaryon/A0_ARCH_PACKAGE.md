# A0_ARCH_PACKAGE · F701 eureka prokaryon · A0 架构修订包 v0

> **包身份**：`[P-A0-1] A0-ARCH`（G-A 架构与契约组）。**只做架构/契约，不做实现**。
> **判据映射**：FC-05（权威层级 + 四本账归因）/ FC-06（账单 + 禁区 14）/ FC-07（修订包四要素 + 回滚点 + 可实验性）。
> **状态**：`draft-for-downstream`，**未冻结**。冻结路径 = 人类 `[V]` + 契约变更走 **V2 / s0601 / Geas**；本支线不直写 `public/`。
> **证据标注**：本包为文档/契约包，**无 live 运行**；所有运行期量值 = `[UNMEASURED]`，推断 = `[推断]`。

## 一、交付物索引

| # | 文件 | 承载 |
|---|---|---|
| 1 | `contracts/architecture_contract@0.json` / `.md` | 四平面最小切片、AEP 增量、契约增量、回滚点、可实验性声明 |
| 2 | `contracts/execution_contract@0.json` / `.md` | HTTP 最小面（逐端点）、单一执行契约、interrupt、lease/fencing、drain/handoff |
| 3 | `contracts/truth_hot_contract@0.json` / `.md` | 事件信封、append-only、去重、终态恰好一次、SQLite DDL、写入通道 |
| 4 | `contracts/readmodel_contract@0.md` | 只读投影、重建协议、无权威写回 |
| 5 | `contracts/metrics_contract@0.json` / `.md` | M1–M4 + AEP 子项外部观测面、触发、复算、器械自检、`n_min_design` |
| 6 | `contracts/compat_proposal@0.md` | 10 面改名映射 + 变更提案（s0601 / Geas / V2 材料） |
| 7 | `contracts/authority_layers.md` | 权威层级四行 + 四本账差异归因口径（FC-05） |
| 8 | `contracts/permanent_bill.md` | 永久账单 13 项（FC-06） |
| 9 | `contracts/redlines.md` | 禁区 14 项（FC-06 / FC-25；`process-per-agent` 不在内） |
| 10 | `README.md` / `__init__.py` | 模块入口说明 / 空包标记 |

## 二、四平面最小切片（逐面一句话）

| 面 | 一句话 | A0 | 指标 |
|---|---|---|---|
| **执行面（AEP）** | N 个 Python 执行分片承载全部 session；每个 session 同时只有一个 active executor（lease + fencing）；只发事实、不写裁决/终态/闭合。 | 是 | M1 / M2 / M4 |
| **真相热面** | 单写者 SQLite append-only 账本：per-aggregate `seq`、`event_id` 去重、显式 `fencing_token`、`session.terminal` 恰好一次、无硬删 API。 | 是 | M1 / M2 / M3 |
| **真相冷面** | 首轮 `N/A`：只定义异步消费界面（只读、可并行、可重放、不阻塞），不实现对账/闭合。 | **否（N/A）** | — |
| **读模型** | 从账本按 `seq` 派生的只读投影（session/message/part/terminal + 水位），可整表删除后重建，非权威、无写回。 | 是 | M1 |

**为什么够测 M1–M4**：M1 需 interrupt + 状态帧 + durable 终态；M2 需吞吐/队列计数 + 扩缩记录；M3 需每分片 pid + 进程树 RSS；M4 需外部 kill 对象 + 受影响枚举 + 账本重建。冷面不贡献任何外部观测。

## 三、AEP 增量（摘要）

- **控制器**：输入 avail/RSS/session/agent/事件率/队列/CPU/p95 → 输出 `n_target`/每分片上限/预热/drain/迁移；模式 `adaptive|manual|fixed`；防抖 = deadband + 滞回 + cooldown + 预测扩容 + 空闲缩容；护栏 = min/max/cap/水位/资源门/回退 `fixed`。
- **放置**：`session-affine rendezvous hash`，确定性；写权仍由 `fencing_token` 决定。
- **扩缩**：先 drain 后缩；被移除 shard `active_sessions == 0` 才退进程。
- **drain / handoff**：token 单调 +1；边界 `seq N → N+1` 无空洞；旧 token 写入 409。
- **五不变量**：AEP-1 一 session 一 active executor / AEP-2 缩容不丢 / AEP-3 无 split-brain（冲突显式失败）/ AEP-4 OOM 护栏 / AEP-5 迁移幂等。
- **隔离层**：`process-per-agent` = 非默认、非红线、A0 `disabled`、启用须 V4。

## 四、契约增量（摘要）

`id → event_id` + 新增 `durable/causation_id/correlation_id/fencing_token/schema_version/appended_at_ms`；新增 durable `session.terminal`（partial unique index 恰好一次）；新增 `aep_lease` / `aep_fencing_counter`；新增 `GET /session/{id}/state` / `POST /session/{id}/interrupt` / `/healthz` 扩展；**不提供** remove/delete/update 已发生事实的 API。详见 `architecture_contract@0 §三`。

## 五、回滚点

| ID | 触发 | 回退目标 |
|---|---|---|
| R-ARCH | 契约被否决 / 与上位锚点冲突 | A0 前状态（只读蓝本） |
| R-EXEC | AEP 异常 / FC-26 破 | 强制 `mode=fixed`（min=max=target=1），保留执行契约与热面 |
| R-HOT | 热面断言失败 | `truth_hot_contract@0` 冻结基线副本 |
| R-READ | 读模型不一致 / 权威写回 | 删 `rm_*` 全量重建 |
| R-COMPAT | 改名被 V2 否决 / 兼容回归失败 | 上一版映射表，内核零改动 |

> **禁止**回滚到 opencode 原始事件实现（带 `remove()` 硬删，破坏 J2）。

## 六、可实验性声明（A0 必须提供什么）

| 指标 | A0 必须提供 | 探针读法 |
|---|---|---|
| M1 | interrupt `accepted_at_ms`；`idle/busy/terminal` + 单调 `version`；终态恰好一次；无 post-terminal；SSE 含 `seq/event_id/fencing_token/schema_version` | interrupt + state + SSE + `event.appended_at_ms` |
| M2 | `events_appended_total` 单调；`queue_depth` 与 `queue_depth_max` 双面；`pool.n_current/n_target/mode`；每 shard session 计数；`N_sweep` 可配 | `/healthz` + DB 行增长 + `/aep/scale-events` |
| M3 | 每 shard `pid`；实例归属；各 N 可起停 | `/healthz.pool.shards[].pid` + OS 进程树 RSS |
| M4 | shard `pid`/`active_sessions`；受影响枚举；fail-closed 409/503 + 错误码；账本重建；恢复事件 | `/healthz` + `/session` + `/session/{id}/state` + 错误码 + 重建 |

**不得计入**：渲染层指标、端到端 UI 口径、8GB/100 concurrent、process-per-agent 内存推断值。

## 七、模块目录布局（写面分工）

```
modules/模块i_EurekaProkaryon/
├── __init__.py                  # 空包标记（本包）
├── README.md                    # 一页说明（本包）
├── A0_ARCH_PACKAGE.md           # 本文件（本包）
├── contracts/                   # 本包唯一写面（A0-ARCH）
│   ├── architecture_contract@0.{json,md}
│   ├── execution_contract@0.{json,md}
│   ├── truth_hot_contract@0.{json,md}
│   ├── readmodel_contract@0.md
│   ├── metrics_contract@0.{json,md}
│   ├── compat_proposal@0.md
│   ├── authority_layers.md
│   ├── permanent_bill.md
│   └── redlines.md
├── session/                     # A0-EXEC：HTTP 面、session 生命周期、interrupt、单一执行契约
├── aep/                         # A0-EXEC：控制器、放置、lease/fencing、drain/handoff
├── event/                       # A0-HOT：信封校验、SQLite append、去重、fencing 门、terminal 写入器
├── reconcile/                   # A0-COLD：N/A 声明（或 A1 起的最小异步消费）
├── readmodel/                   # A0-READ：rm_* 投影 + 重建工具
├── compat/                      # A0-COMPAT：兼容套件 + 映射表 + s0601 材料
└── (metrics 不在此目录)          # A0-METER：test_reports/f701_eureka_prokaryon/metrics/
```

**归属规则**：一个目录一个 owner；跨目录只经契约（本目录 `contracts/`）通信；**不得**在模块内新建平行契约。

## 八、A0 明确不做的事

1. 不做真相冷面实现（`N/A` 声明，F0 复核）。
2. 不做设置页 UI（只做配置级 env/JSON）。
3. 不做接线（U0 桥 / renderer / 治理接口）；桥不改。
4. 不落盘任何 `public/` 改名（只出提案）。
5. 不启用 `process-per-agent` 隔离层。
6. 不实现多轮会话编排（A0 session = 单次 run）。
7. 不做其他 S5 支线功能（f28/f29/f39/URSL 核侧面只等本契约冻结）。
8. 不跑 live 测试、不启实例、不采集任何基线数字（全部 `[UNMEASURED]`）。

## 九、给下游包的接口交接清单

> **通用纪律**：每个包只读自己列出的契约；**不得**读别的包的实现代码并逆向依赖；**不得**写列出的禁止面。

### 9.1 `A0-EXEC`（G-E 执行面，含 AEP）

| 项 | 内容 |
|---|---|
| 必读 | `execution_contract@0` **全文**（§一 单一执行契约 / §二 HTTP / §三 interrupt / §四 lease-fencing / §五 控制器 / §六 禁止事项）；`truth_hot_contract@0 §六`（写入通道）；`architecture_contract@0 §二 §四`；`metrics_contract@0 §二` 的 M1/M2/M4 小节 |
| 交付物 | `session/**`（HTTP + 生命周期 + interrupt）、`aep/**`（控制器 + 放置 + lease + drain）；设置页配置级字段 |
| 可写面 | `modules/模块i_EurekaProkaryon/session/**`、`modules/模块i_EurekaProkaryon/aep/**` |
| 禁止写 | `event/**`、`readmodel/**`、`reconcile/**`、`compat/**`、`contracts/**`、`test_reports/**`、`public/**`、`opencode/**`、`.eureka/**` |
| 不得越界 | 不写裁决/终态/闭合（R-09）；不写 `session.terminal`；不持有 DB 写句柄；不做硬删；fencing 冲突不得静默 |

### 9.2 `A0-HOT`（G-T 真相热面）

| 项 | 内容 |
|---|---|
| 必读 | `truth_hot_contract@0` **全文**（§二 信封 / §三 DDL / §四 append 协议 / §五 去重 / §六 写通道 / §七 终态 / §八 无硬删 / §十 测试）；`execution_contract@0 §2.5`（SSE 帧）与 `§四`（写门）；`architecture_contract@0 §三` |
| 交付物 | `event/**`（信封校验、append、去重、fencing 门、`terminal.py`、SSE 源） |
| 可写面 | `modules/模块i_EurekaProkaryon/event/**` |
| 禁止写 | `session/**`、`aep/**`、`readmodel/**`、`reconcile/**`、`compat/**`、`contracts/**`、`public/**`、`opencode/**` |
| 不得越界 | 不提供删除 API；不 UPDATE 已发生事实；fencing 冲突不静默；终态只经 `terminal.py` |

### 9.3 `A0-METER`（G-M 度量，只定义探针）

| 项 | 内容 |
|---|---|
| 必读 | `metrics_contract@0` **全文**（§二 指标 / §三 `n_min_design` / §四 触发 / §五 复算 / §六 自检 / §七 红先证）；`execution_contract@0 §二`（端点）与 `§2.8 healthz`；`truth_hot_contract@0 §二`（DB 查询字段）；`checklist.md §五 / §六` |
| 交付物 | 探针定义 + 复算命令 + 器械自检项 + `n_min_design`（= **40**）；落 `test_reports/f701_eureka_prokaryon/metrics/**` |
| 可写面 | `test_reports/f701_eureka_prokaryon/metrics/**`（本包**不写**该路径，由 A0-METER 执行） |
| 禁止写 | `modules/模块i_EurekaProkaryon/**` 任何实现；`public/**`；`opencode/**` |
| 不得越界 | 不实现核内埋点（外部探针原则）；不给阈值数字；不把渲染层指标混入 |

### 9.4 `A0-COMPAT`（G-A 兼容 / 改名）

| 项 | 内容 |
|---|---|
| 必读 | `compat_proposal@0` **全文**（10 面逐项）；`architecture_contract@0 §三`（契约增量）；`execution_contract@0 §二`（端点现名）；`truth_hot_contract@0 §二`（信封字段） |
| 交付物 | 兼容测试套件 + 映射表 + s0601 材料（提案已有，A0-COMPAT 补套件与证据） |
| 可写面 | `modules/模块i_EurekaProkaryon/compat/**` |
| 禁止写 | `public/**`（**唯一路径** = `governance_submit(contract)` → Geass）；`session/**`、`event/**`、`readmodel/**`、`contracts/**` |
| 不得越界 | 不得把提案当已生效契约；不得自行批准；产品面扫描必须 0 命中 |

### 9.5 `A0-READ`（G-R 读模型）

| 项 | 内容 |
|---|---|
| 必读 | `readmodel_contract@0` **全文**（§二 表 / §三 投影规则 / §四 重建 / §六 禁止）；`truth_hot_contract@0 §二 §三`；`execution_contract@0 §2.4 §2.6 §2.7`；`authority_layers.md §三 §四` |
| 交付物 | `readmodel/**`（`rm_*` 投影 + 重建工具 + 读侧查询）+ 重建记录 |
| 可写面 | `modules/模块i_EurekaProkaryon/readmodel/**` |
| 禁止写 | `event/**`、`session/**`、`aep/**`、`reconcile/**`、`compat/**`、`contracts/**` |
| 不得越界 | 不得写回账本；不得暴露写路由；不得把读模型当权威（R-10） |

### 9.6 `A0-COLD`（G-T 真相冷面；首轮 `N/A`）

| 项 | 内容 |
|---|---|
| 必读 | `architecture_contract@0 §二` 的 `truth_cold` 行；`tasks.md §3.3`；`topology.md §三` A0-COLD 行；`checklist.md FC-11` |
| 交付物 | `N/A` 声明（写明「为何不影响 M1–M4」，**F0 必须复核**） |
| 可写面 | `modules/模块i_EurekaProkaryon/reconcile/**`（仅声明文件） |
| 不得越界 | 不得阻塞执行路径；不得把冷面结论当指标证据 |

## 十、A0 关键假设（显式登记，供 E0/F0 复核）

| ID | 假设 | 依据 | 被推翻后的动作 |
|---|---|---|---|
| A0-ASSUME-1 | A0 session = 单次 run（terminal 后需新 session） | `[推断]` 单 run 足以测 M1–M4 | 引入多轮语义（A1）+ 契约 MINOR |
| A0-ASSUME-2 | gateway 独占 DB 写连接，分片经内部通道写 | 单写者 + WAL | 若写通道成瓶颈（M2 实测），改分区/换存储（重写项） |
| A0-ASSUME-3 | `n_min_design` 公式中 CV=0.30 | `[推断]` 待噪声底校准 | manifest 用实测 σ 上调 `samples_n_min` |
| A0-ASSUME-4 | 冷面 `N/A` 不影响 M1–M4 | `[推断]`（S-13） | A1 提前纳入冷面 |
| A0-ASSUME-5 | 工具名不改（`task`/`bash`/...） | 无需求驱动；改名改变模型行为 | 若产品面审计要求，走 V2 |
| A0-ASSUME-6 | `affected_ratio` 以 session 为观测单位，`n_min` 以会话数计 | 与 M4 定义一致 | 若 E 轮口径调整，重定 `n_min_design` |

## 十一、闸门项（需人类 / 跨支线裁决；本包不自裁）

| # | 事项 | 类型 | 说明 |
|---|---|---|---|
| G-1 | **`compat_proposal@0` 的 10 面改名** | **V2 + s0601 + Geas + 人类** | 未批准前下游不得按新名编码；`public/` 零直写 |
| G-2 | **落点登记（FC-04）** | 工程目录拓扑 owner | `modules/模块i_EurekaProkaryon/` 须由 owner 写入 `.trae/specs/工程目录拓扑.md`；本支线只登记 + 上报 |
| G-3 | **A0 session 单轮语义 vs f39 run-state** | 跨支线协同 | `topology.md §16.2`：f39 核侧 run-state 面等 `A0-EXEC` 冻结；本包语义与其可能冲突，须协商确认（非人类价值裁决，但需 ack） |
| G-4 | **f28 核侧面 / URSL 接口面** | 跨支线协同 | 同 `topology.md §16.2`：等 `A0-EXEC` / `A0-HOT` 冻结；本包只给契约 |
| G-5 | 若 E0 实测推翻 AEP 形态假设 | **V4** | 架构分叉须人类裁决；本包不预判 |

## 十二、自检（交付前）

| 项 | 结果 |
|---|---|
| 全部 JSON `json.load` 可解析 | 见交付返回 §5 |
| `execution_contract` HTTP 面 ⊇ `metrics_contract` 观测面 | 逐端点核对通过（§六 / §9.3） |
| `truth_hot_contract` 字段 ⊇ A0-HOT 需要 | 信封 11 字段 + 4 个 lease 端点 + DDL 齐 |
| `readmodel_contract` 无权威写回 | §六 禁止清单 + 运行期 `query_only` |
| 控制字符（tabs / badctrl / loneCR） | 0 |
| 未实测项标注 | 全部 `[UNMEASURED]` / `[推断]` 显式 |

## 十三、时间墙

本包 = 文档 + 契约（非测试装置）：单步 ≤30s；整包目标 ≤900s；无长循环、无实例启动。实际用时见交付返回 §7。

## A1 增量（2026-11-10，A0→A1；不覆盖上文）

> 正本 = `contracts/architecture_contract@1.{json,md}`。本节只记「A1 改了什么、为什么、边界在哪」；A0 四平面 / AEP / 五不变量 / 回滚点不变。

### A1-1 durable `session.created`

诊断轮 E0 实证缺口：A0 账本只有 `message.user` / `part.text.delta` / `session.terminal`，**出生未入账**。

- 写点：`session/execution.py::ExecutionService.create_session` 成功路径（lease 获得后），**恰一次**。
- 字段：`aggregate_id=session_id` / `type="session.created"` / `durable=true` / `fencing_token=lease.fencing_token` / `seq` 账本分配（新会话 0）/ `data={session_id, agent, model_provider, model_id, created_at_ms}`。
- 幂等：本地重复 create → 200 复用既有帧；账本已有 `session.created`（重启/接手）→ 跳过 append；并发同 id 由服务写锁 + lease/fencing 串行化。**任何路径不得产生第二条**。
- fail-closed：append 失败 → 尽力释放 lease 并抛错；会话不进入可用态。

### A1-2 模型执行面（新核自己调用 provider，不经 opencode）

- 新模块：`session/model_runner.py`（OpenAI 兼容非流式调用）+ `session/builtin_tools.py`（白名单 `f701_echo`）。
- 接线：`aep/shard_worker.py`（`EUREKA_MODEL_RUNNER=active` 默认；`legacy` 仅供生命周期测试）。
- provider：base `https://api.deepseek.com`（`F701_MODEL_BASE`），模型 `deepseek-v4-pro`（`F701_MODEL`），超时 60s（`F701_MODEL_TIMEOUT_S`）。
- 凭据：**仅** env `DEEPSEEK_API_KEY`；不读写/复制 `auth.json`、不落盘、不进事件/日志/healthz。缺失 → `BLOCKED(model_credential_missing)`，不发起调用、不写假事件。
- 流程：`message.user` 入账 → 调模型 → `message.assistant` + `part.text`（**最终态各一条，不逐 token**）→ 若有 `tool_calls`：仅 `f701_echo` → `tool.call` / `tool.result` → 再调一次模型 → 终态。
- 观测：每次调用把 `usage`（prompt/completion/total tokens）、`latency_ms`、`http_status`、`model` 写入 `message.assistant.data`。
- 失败：`session.terminal(reason=failed, data.error_code=model_http_<n>|model_timeout|model_network_error|model_bad_response|model_internal_error)`，不得假装成功。

### A1-3 事件类型与「不 churn」

最终集：`session.created` / `message.user` / `message.assistant` / `part.text` / `tool.call` / `tool.result` / `session.terminal`。

- 状态帧类事件**不入账**（状态仍走 `GET /session/{id}/state`）。
- `part.text.delta` 仅保留在 `runner=None` 的生命周期测试合成路径，**不属生产事件集**。

### A1-4 契约面增量

- `session.terminal.data` 新增可选 `error_code` / `error_details`（MINOR）。
- `/healthz` 新增 `model` 块与 4 个 model 计数（`model_calls_total` / `model_tokens_prompt` / `model_tokens_completion` / `model_failures_total`）。
- API 形状不变；`/prompt` 从「只发事实」变为「发事实 + 执行模型」，**响应码仍 202**。
- `POST /session` 首次帧 `seq = 0`（`session.created`）。

### A1-5 非退化与证据

- M1（interrupt→静止 + terminal 恰一次）/ M3（真分片 PID）/ M4（kill 隔离）/ AEP-1..5 **回归仍绿**。
- 单测：`session/test_a1_model.py`（11 例，本地 fake OpenAI，零费用）；fake provider = `arms/fake_openai_server.py`；真机 smoke = `arms/smoke_a1.py`（无密钥 → `BLOCKED`, 0 calls）。
- 回滚：R-A1 = 移除 `model_runner` 注入（runner=None），不写 A1 之外事件类型；账本信封与 M1/M3/M4 不变。
