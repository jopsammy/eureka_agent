# f34 · B0 v3 双通道测试设计（tests.md）

> ⚠️ **v7 权威标注（2026-10-19）**：本件**期望值/口径已被 `ledger/v3/tests_v6_delta.md` 修订**。**冲突清单（作废）**：① A-01 `mode`——本件 `self` 作废，**P1 仅 `subtree`**（`self`/`node`=400）；② **参数宿位**——本件 env/实例级 与 `subagent_limits.timeouts.hangMs` 作废，**改 per-task `hangWindow`（动核 K-11）**；③ 根策略——本件 `ROOT_POLICY=confirm`/「不得杀根」作废，**改普通级不杀 / 严格级（连续 3 窗）终止+起搏**；④ A-05/B-D 绝对窗——须并入 `graceMs` 过渡窗；⑤ 新增 A-03b/A-07b/A-N6/A-N7。**与 v7 冲突处一律以 `ledger/B0_design.md` v7 + `tests_v6_delta.md` 为准**；实施期须据 delta 实际改写本件并重跑。

> **锚位**：`f34-subagent-hang-guard` B0 v3 设计件（ledger/v3）——C-f34-3「双通道」与 C-f34-4「case 0 复验」的测试设计输入；供 GN-004 三审与人类批准（C-f34-1）引用。
> **依据**：`spec.md`（C-f34-* / I1~I7 / §七 R-a~R-e）· `note.md` §⑦⑧⑨⑫⑬ · `ledger/B0_design.md` §一/§五/§六/§十二 · `.trae/documents/20261019_模块0_subagent卡死归因与防卡规范.md`（case A/B/C）· `ledger/v3/eng_terminate.md`（E-1/E-2/E-3）· `ledger/v3/signal.md`（E-4/E-5）· `ledger/v3/assets.md`（复用/红线）· `ledger/v3/f27_iface.md`（仅用于 B-D 的 f27 叠加注记/DOM 命名对齐）· `AGENTS.md` §4.13（MDLT/器械自检/红先证）与 §4.16（≤5min/deadline/资源护栏）。
> **本文件性质**：**只读设计**。本文件是唯一产出；未修改任何代码/契约/配置，未触核/桥，未执行任何测试。
> **执行前提**：本设计中的夹具与探针均为**实现期待产出件**（路径见 §六），不得把本文件当“已执行证据”。所有判据均为**机判**（等值 / 计数 / 集合 / 结构 / 时间窗），禁止开放描述。
> **日期**：2026-10-19。

---

## 〇、结论速览与覆盖映射

### 0.1 双通道分工

| 通道 | 定位 | 被测对象 | 主要证据 |
|---|---|---|---|
| **A 受控注入** | 受控事件序列 + 真实 detector 进程 + 合成会话夹具 | **生产 detector 的判定函数/进程**（不得用测试替身替代；RED 基线除外） | 决策记录、活动注册表、终止回执、结构化信号 |
| **B 真实复刻** | 真实 dev 实例 + 提示词注入驱动真实会话/委派 | 真实核 + U0 桥 + detector + 渲染层（f27 接入后） | SSE/核 DB、会话 part、U0/账本、DOM、产物文件 |

### 0.2 必测项 → 用例映射

| 必测项 | 通道 A | 通道 B |
|---|---|---|
| 冻结 → 触发 | **A-01** | **B-A** |
| **父等待活跃子 → 不触发**（case B 形态，必测） | **A-02** | **B-B1** |
| 活跃长任务 → 不触发 | **A-03**、A-14 | **B-B1** |
| 多级嵌套（叶 → 中间父 → 根解脱） | **A-05** | **B-D** |
| 活跃态谓词（idle / awaiting_human 不仲裁） | **A-06**、**A-07** | B-B（父等待态） |
| 检测器自身死亡 | **A-08** | B-A（冻结期间 detector 存活指标） |
| abort 无效（runner 已消失） | **A-09** | B-A（终止回执） |
| 终止作用域（单会话/子树） | **A-10** | B-D（逐层终止集合） |
| 结构化终止原因 | **A-11** | B-C / B-D |
| 上报运输（被阻塞父） | **A-12** | B-C / B-D |
| 词表对齐（BLK-3） | **A-04**、A-16 | B-B1 |
| 树级豁免上界 | **A-13** | —（A 覆盖） |
| 检测器独立性（桥不可达） | **A-15** | B-A（冻结期存活） |
| 红先证双向 | 全部 A（§五） | 全部 B（§五） |

### 0.3 不变量 / 闭合判据映射

| 项 | 覆盖用例 |
|---|---|
| I1 活动信号 = 任一增量 | A-03、A-04、A-14、A-16 |
| I2 检测器独立 | A-08、A-15、B-A |
| I3 全覆盖（含中间父/根） | A-05、A-10、B-D |
| I4 动作 = 终止 + 上级通知 | A-01、A-11、A-12 |
| I5 参数化（15min 默认 / 特批） | §二（参数表 + 短窗覆盖） |
| I6 不误伤 | A-02、A-06、A-07、A-13 |
| I7 双通道 | 本文件 |
| R-a 每层会话 | A-05、B-D |
| R-b 逐层解链 | A-05、B-D |
| R-c 有界性 | A-05（阶梯窗口）、A-13 |
| R-d 多级嵌套用例 | A-05、B-D |
| R-e 中间父显式覆盖 | A-05、B-D |
| C-f34-3 双通道 | A-01/A-02/A-03/A-05 + B-A/B-B/B-C |
| C-f34-4 case 0 复验 | B-A、B-B、B-C、B-D |
| E-1 单会话/子树终止 | A-09、A-10 |
| E-2 结构化原因 | A-11 |
| E-3 疑卡死运输 | A-12 |
| E-4 信号源词表 | A-04、A-16 |
| E-5 活跃态谓词 | A-06、A-07 |
| E-6 busy mirror | A-06（镜像源校准项） |

---

## 一、被测对象与判据模型

### 1.1 判据公式（与 `signal.md` §3/§4 对齐）

```text
# 活动刷新（仅白名单事件；排除 server.heartbeat / server.connected / server.*）
last_activity_ms(s) := max(事件到达时刻 | 事件属于 s 且命中所选面的活动白名单)

# 树级活动（父等待合法子时豁免；父自身无 part 不算静默）
tree_last_activity_ms(s) := max(last_activity_ms(x) for x in {s} ∪ descendants(s))

silent_ms(s) := now - tree_last_activity_ms(s)

# 活跃态谓词（E-5）：只仲裁 busy/retry 且非 idle 且非 awaiting_human
arbitrable(s) := active(s) in {busy, retry}
                 AND NOT awaiting_human(s)

# 判定（窗口期满）
hang_suspected(s) := arbitrable(s)
                     AND silent_ms(s) >= hangWindow_ms(s)
```

**面选择**：主源 = 核 SSE（`GET :4096/event`），白名单用核面名（含 `message.part.delta`）；备选 = 桥面（`GET :8770/api/event`），白名单用桥面名（含 `session.next.text.delta` / `session.next.reasoning.delta`）。**禁止跨面复用词表**（BLK-3，见 A-04）。

**排除项**：`server.heartbeat`（10s 保活）、`server.connected`、`server.instance.disposed`、其它 `server.*`；跨 sessionID 的全局帧不计入本会话活动；`session.updated` 必须按 sessionID 过滤（A-03/A-04）。

### 1.2 动作链（与 `eng_terminate.md` E-1/E-2/E-3 对齐）

```text
判定 hang_suspected(s)
  -> (可选) 向直接父 p 注入 noReply 结构化消息（先持久化，后终止）
  -> terminate(s, mode = self|subtree, reason={kind:"hang_suspected", silenceMs, bySessionId})
  -> 确认：连续 2 次 idle 采样（或 runner 明确退出）+ 确认窗口内无新 part
  -> 成功：confirmed=true，向上级/UI 发结构化「疑似卡死」
  -> 失败/无证据：confirmed=false，state=unknown，N 秒后升级（重试/收窄/上报）
  -> 禁止 delete；禁止把 HTTP 200 / abort 返回 true 当“已终止”
```

### 1.3 三值判定（禁止二值化）

| 判决 | 条件 |
|---|---|
| **绿（green）** | 器械自检成立 + 红先证两跑成立 + 该案全部机判断言成立 + 证据落盘完整 |
| **红（red）** | 器械自检成立 + 红先证成立 + 至少一条机判断言失败（且失败可归因于被测行为，不是器械） |
| **当前不可判定（undecidable）** | 器械自检任一项不成立 / 证据缺失 / 会话树父子链未建立 / DUT 未装载 / 基线不可用 → 不得报产品红或绿 |

### 1.4 DUT 与器械分离（防“测试替身假绿”）

- 通道 A 的 `decide()`、活动注册表、确认循环、信号构造**必须 import 生产实现**；探针只负责注入事件/构造会话/读取证据。
- 通道 A 的 RED 允许使用**基线实现**（改前 commit / 归档副本）或生产代码的**测试策略闸**（`EUREKA_HANG_*`，见 §二）；否则该案 RED 不成立，判决 `undecidable`。
- 禁止在探针内重写一份 `decide()` 当作 SUT；探针内重写的只能作为**对照/预期模型**，且必须在案卷标注 `role=oracle`。

### 1.5 父/子/根边界

- `parent_id` 关系以核 DB `session.parent_id` 为准；SSE `session.created.info.parentID` 仅作增量补充。
- 测试前先断言 `R→M→L` 链存在且唯一（A-05/B-D 的前置条件）；链缺失 = 夹具失败（undecidable），**不得判产品红**。
- 根会话默认按“需人类确认/不自动终止”处理（B0 决策点⑭未定稿）；测试用 `ROOT_POLICY=confirm`，断言 `root.terminated=false`，根由子链终止后自然恢复。
- 终止只作用于**测试自己拥有的会话树**（`{project_id, agent, tree_root_id}`）；禁止跨实例/跨支线。

---

## 二、短窗口参数化、分层与资源护栏

### 2.1 参数表（测试用短窗；默认值不变）

> 环境变量名为**建议名**；实现期以 v3 全文/`subagent_limits.timeouts.hangMs` 落地名为准。测试只读/设置 env，**不改 `public/`**。

| 参数 | 默认 | 测试值 | 用途 |
|---|---:|---:|---|
| `EUREKA_HANG_ENABLE` | 1 | 1 / 0（RED） | 仲裁总开关（测试策略闸） |
| `EUREKA_HANG_IDLE_MS` | 900000（15min） | **30000 / 45000 / 60000**（按层阶梯） | 无活动窗口 |
| `EUREKA_HANG_TICK_MS` | 1000 | 1000 | detector 扫描周期 |
| `EUREKA_HANG_CONFIRM_MS` | 5000 | 5000 | 终止确认窗口 |
| `EUREKA_HANG_CONFIRM_INTERVAL_MS` | 500 | 500 | 确认采样间隔 |
| `EUREKA_HANG_ESCALATE_MS` | 10000 | 10000 | 未确认升级阈值 |
| `EUREKA_HANG_SURFACE` | `kernel` | `kernel` / `bridge` | 信号源面（决定白名单） |
| `EUREKA_HANG_TREE_EXEMPT` | 1 | 1 / 0（RED） | 树级活动豁免（测试策略闸） |
| `EUREKA_HANG_ACTIVE_PREDICATE` | 1 | 1 / 0（RED） | busy/非 idle/非 awaiting_human 谓词 |
| `EUREKA_HANG_SCOPE` | `all` | `all` / `leaf_only`（RED） | 覆盖层（leaf_only 用于反事实） |
| `EUREKA_HANG_DB_FALLBACK` | 0 | 0 / 1（A-16） | DB 兜底（声明流式盲区） |
| `EUREKA_HANG_TREE_UPPER_BOUND_MS` | 0（关） | 90000（A-13） | 树级豁免上界告警（若 v3 采纳） |
| `EUREKA_HANG_ROOT_POLICY` | `confirm` | `confirm` | 根终止授权（测试不自动杀根） |
| `EUREKA_ARBITER_SUPERVISOR` | 1 | 1 / 0（A-08 RED） | detector 看护开关 |
| `EUREKA_ARBITER_HEARTBEAT_MS` | 1000 | 1000 | detector 心跳/扫描计数 |

**契约关系**：生产默认 `hangMs=900000` 由 `public/config_template/subagent_limits.schema.json` 的 `timeouts.hangMs`（s0601 MINOR）承载；测试短窗走实例/env 覆盖，**不修改契约默认值**。

### 2.2 阶梯窗口与分层拆分

- **单层链**：`L=30s`；`M=45s`；`R=60s`。同一链最多 3 层。
- **同时静默**：各层窗口同起点 → 最坏恢复 ≈ `max(window)` + confirm + settle（A-05 主形态）。
- **错峰静默**：层间错峰 → 最坏 `Σ window`；A-05 的 staggered 子形态覆盖 ≤2 层错峰。
- **深度 >3**：拆成“≤3 层/段”的多段跑；每段使用已存在的会话 id，段间保存/恢复注册表快照；**禁止单次跑 >300s**。
- **分层判据**：每段只断言本段内的决策/终止集合；跨段最终解脱在最后一段断言。

### 2.3 单次时长预算（全部 ≤5min）

| 用例 | 夹具/窗口 | 预计总时长 |
|---|---|---:|
| A-01 | 30s + confirm 5s + settle | ≤55s |
| A-02 | 90s 子活动 + settle | ≤120s |
| A-03 | 120s 活动 | ≤145s |
| A-04 | 60s 事件回放 | ≤80s |
| A-05 | 30/45/60s 阶梯 + settle | ≤105s |
| A-06 / A-07 | 60s 静默/等待态 | ≤80s / ≤85s |
| A-08 | kill + 重启 + 观测 | ≤40s |
| A-09 | 20s + 升级窗口 | ≤45s |
| A-10 | 40s + settle | ≤70s |
| A-11 / A-12 | 30~40s | ≤55s / ≤65s |
| A-13 | 120s 活跃后代 | ≤145s |
| A-14 | 90s 边界序列 | ≤115s |
| A-15 | 40s 死桥 | ≤65s |
| A-16 | 60s DB-only | ≤85s |
| B-A | 30s 窗口 + 冻结观测 | ≤75s |
| B-B | 90s 长跑 + settle | ≤135s |
| B-C | 60s + settle | ≤105s |
| B-D | 30/45/60s + settle | ≤120s |

### 2.4 资源护栏（§4.16 叠加生效）

| 项 | 上限 / 门 | 执行方式 |
|---|---|---|
| 并发 | 通道内 **1**；通道 A/B 不并行；同一时刻最多 1 套重实例 | 串行执行；共享核/桥不重启 |
| 测试会话数 | 单案 ≤4；链深 ≤3 | 复用夹具，不无限建会话 |
| 单进程 RSS | 硬上限 **1024MB**；目标 <512MB | 每 2s 采样；超限立即停手上报 |
| 系统可用内存 | spawn 前 ≥**6144MB**（目标 8192MB） | 不满足不 spawn |
| 单次时限 | 探针内建 **240s deadline**；外层 **300s 强杀** | 所有循环 `max_iter = deadline / tick` |
| join/HTTP/SSE | join ≤5s；HTTP ≤5s；SSE 空闲 ≤5s | 全部带超时且必关闭 |
| 事件帧 | 单案 ≤5000 帧 | 超出截断并判 undecidable |
| 窗口可见性 | 零弹窗 | Python `creationflags=0x08000000`；Node `windowsHide:true` |
| 清场 | 只按夹具记录的 PID/端口 owner | 禁进程名匹配、禁树杀、禁杀共享核/桥 |
| 证据保留 | **只 abort，不 delete** | 会话数据/part 保留，供复算 |

---

## 三、通道 A：受控注入用例

### 3.1 公共夹具与观测面

- `fixtures/make_sessions.py`：通过核 API 创建测试会话与父子链（`R→M→L`），写入 `session_ids.json`；测试结束只 abort 测试会话，不 delete。
- `fixtures/feed_events.py`：按 JSONL 时间线向 detector 注入事件（核面/桥面名可切换）；每帧带 `sessionID`、`type`、`ts`。
- `fixtures/activity_probe.py`：读取 detector 的 `activity.jsonl` / `decisions.jsonl` / `heartbeat.jsonl`；输出 `metrics.json`。
- `probes/scan_count.py`：从 `heartbeat.jsonl` 计算每会话 `scan_count`、`last_scan_at`。
- 观测面：`decisions.jsonl`（决策）、`activity.jsonl`（最后活动）、`terminate.jsonl`（回执）、`signals.jsonl`（上报）、`sessions.jsonl`（状态采样）、`part` 表（证据保留）。

### 3.2 A-01 冻结 → 触发（叶会话）

- **目的/不变量**：I1/I4；C-f34-3 触发方向。
- **夹具**：`P→S`（S 为叶，`busy`）；t0 前 1 帧 `session.created` + `session.status busy` + 1 条业务活动；t0 后零业务帧（仅 `server.heartbeat`）。
- **参数**：window=30s，tick=1s，confirm=5s。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| A01-1 | `decisions[S].count` | `== 1` |
| A01-2 | `decision.silenceMs` | `>= 30000 && <= 40000` |
| A01-3 | `decision.action` | `{kind:"terminate", mode:"self"}`（叶 = 自终止） |
| A01-4 | `terminate.response.status` | `confirmed`，且 `t_confirm - t_send <= 5000ms` |
| A01-5 | `signals` 中父 `P` 的记录 | `parentSessionId==P`、`payload.kind=="hang_suspected"`、`childSessionId==S` |
| A01-6 | `terminated_set` | `== {S}` |
| A01-7 | `scan_count[S]` | `>= 30`（防 vacuous） |
| A01-8 | `session.deleted` | `false`；`part` 行数前后相等 |

- **红先证**：RED = `EUREKA_HANG_ENABLE=0`（或基线实现）→ 断言 A01-1 期望 1，实际 0 → **期望 `AssertionError`**；GREEN = 开启后同夹具 → 通过。
- **器械自检**：进程类（detector pid/端口 owner）+ 扫描类（`scan_count>=30`）；注入类不适用（合成帧），须记录 `feed_events` 的 `frames_written==N`。
- **证据**：`test_reports/f34/channelA/A01/{selfcheck.json,red.json,green.json,criteria.json,raw/}`。

### 3.3 A-02 父等待活跃子 → 不触发（case B 形态，必测）

- **目的/不变量**：I6、B1 修正；**不得误杀合法等待的父**。
- **夹具**：`P→C`；P 在 t0 后零 part（等待 task）；C 每 5s 产生 1 条白名单 delta，持续 **90s**；window=30s。前置断言 `session.parent_id[C]==P` 且 `P.status==busy`。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| A02-1 | `decisions[P].count`（0~90s） | `== 0` |
| A02-2 | `scan_count[P]` | `>= 80`（证明 detector 真的评估过 P） |
| A02-3 | `activity_count[C]` | `>= 15` |
| A02-4 | 10 个采样点的 `now - tree_last_activity(P)` | `<= 10000ms`（由 C 刷新） |
| A02-5 | `decisions[C].count`（C 活跃期） | `== 0` |
| A02-6 | C 完成后 10s 内 `silent_ms(P)` | 开始增长（`>0`，证明豁免是动态的、不是永久豁免） |
| A02-7 | `terminated_set` | `== {}` |
| A02-8 | `parent_id` 链 | `C.parent_id==P` 且唯一 |

- **红先证（不误伤方向，关键）**：RED = 同一夹具 + `EUREKA_HANG_TREE_EXEMPT=0`（等价“未修复/父自身活动判据”的 v2 误杀形态）→ 断言 A02-1 期望 0，实际 `>=1` → **期望 `AssertionError`**；GREEN = `TREE_EXEMPT=1` → 0。红侧必须记录“误触发时刻 = 30~35s、目标 = P”。
- **器械自检**：注入类（C 的 delta marker 在事件日志/核 part 可检索）+ 扫描类（A02-2）+ 进程类（父/子核会话 id 与 DB 一致）。
- **证据**：`channelA/A02/`。

### 3.4 A-03 活跃长任务 → 不触发

- **目的/不变量**：I1（持续有动作不算没反应）；排除 heartbeat 噪声。
- **夹具**：S `busy`；每 2s 一条业务 delta，持续 **120s**（4× window）；同时每 1s 一帧 `server.heartbeat`；window=30s。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| A03-1 | `decisions[S].count` | `== 0` |
| A03-2 | `activity_count[S]` | `>= 60` |
| A03-3 | `max_gap_ms`（相邻业务活动） | `<= 10000` |
| A03-4 | `heartbeat_frames` | `>= 60` |
| A03-5 | `last_event_type` | `!= "server.heartbeat"`；`activity_from_heartbeat == 0` |
| A03-6 | `scan_count[S]` | `>= 120` |
| A03-7 | `terminate_count` | `== 0` |

- **红先证**：RED = 使用“只认业务帧之外全算静默”的基线（或 `SURFACE=bridge` 但喂核面名，见 A-04）→ 断言 A03-1 期望 0，实际 1 → 期望 `AssertionError`；GREEN = 正确白名单 → 0。
- **器械自检**：注入类（业务 delta marker 可检索）+ 扫描类。
- **证据**：`channelA/A03/`。

### 3.5 A-04 词表对齐（BLK-3 回归）

- **目的/不变量**：E-4；证明“白名单必须与所读面一致”。
- **夹具**：两条事件序列：
  - K：仅 `message.part.delta`（核面名），每 2s 一条，共 10 条；
  - B：仅 `session.next.text.delta`（桥面名），每 2s 一条，共 10 条。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| A04-1 | `J_kernel(K, kernel_whitelist)` | `true` |
| A04-2 | `J_bridge(B, bridge_whitelist)` | `true` |
| A04-3 | `J_kernel(B, kernel_whitelist)` | `false`（跨面不命中） |
| A04-4 | `J_bridge(K, bridge_whitelist)` | `false`（跨面不命中） |
| A04-5 | 端到端：`SURFACE=kernel` + 真实仅 delta 的活跃会话 | `decisions==0` |
| A04-6 | `last_event_type` 属于 `{message.part.delta, session.next.text.delta, session.next.reasoning.delta}` | `true` |

- **红先证（双向）**：RED-1 = 断言 A04-3 期望 `true`（故意用错面）→ **期望 `AssertionError`**（证明“错配会丢活动”）；RED-2 = 断言 A04-5 期望 `decisions>=1`（错配基线会误杀）→ 期望 `AssertionError`。GREEN = 同面白名单 + 真实 delta → A04-1/2/5/6 通过。
- **器械自检**：注入类（每条 delta 的 marker 计数 == 10）+ 扫描类。
- **证据**：`channelA/A04/`。

### 3.6 A-05 多级嵌套（叶 → 中间父 → 根解脱）

- **目的/不变量**：I3、R-a/R-b/R-d/R-e；逐层解链 + 有界性。
- **夹具**：真实/合成 `R→M→L` 三层；`parent_id` 链唯一；L 在 t0 后零业务帧；M 阻塞等待 L（零 part）；R 阻塞等待 M（零 part）。
- **窗口阶梯**：L=30s，M=45s，R=60s；`ROOT_POLICY=confirm`（R 不自动终止）。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| A05-1 | `decision(L).at - t0` | `∈ [30000, 35000]` |
| A05-2 | `decision(M)` | `null` 或 `∈ [45000, 50000]` |
| A05-3 | `terminated_set` | `⊆ {L, M}` |
| A05-4 | `root.terminated` | `false` |
| A05-5 | `root.wait_released_at - t0` | `<= 70000`（通道 A 以 fixture wait 释放为观测；真实根恢复见 B-D 的 BD-5） |
| A05-6 | `signals` | 含 `L→M`；含 `M→R` 或聚合 `L→R`；`kind=="hang_suspected"` |
| A05-7 | `elapsed` | `<= 120000` |
| A05-8 | 无关兄弟 `S2`（若有） | `terminated==false`、`status` 不变 |
| A05-9 | `scan_count[M]` / `scan_count[R]` | 均 `>= 30`（证明中间父/根被显式评估，R-e） |

- **红先证（触发/覆盖方向）**：RED = `EUREKA_HANG_SCOPE=leaf_only`（只挂叶的 v2 形态）→ 断言 A05-5 期望根在 70s 内解脱，实际未解脱 → **期望 `AssertionError`**；GREEN = `SCOPE=all` → 通过。
- **器械自检**：注入类（三层 marker 各自可检索）+ 进程类（三层 session id/parent_id 与 DB 一致）+ 扫描类（A05-9）。
- **证据**：`channelA/A05/`；staggered 子形态另存 `A05_staggered/`（M 晚 15s 静默，断言总时长 ≤150s）。
- **边界声明**：通道 A 的“根解脱”以 fixture wait 释放为观测（验证 detector 的逐层决策/信号链）；**真实核/模型根恢复由 B-D 承担**，两者不得互相替代，也不得用 A-05 单独声称 C-f34-4 已闭合。

### 3.7 A-06 活跃态谓词：idle 不仲裁

- **目的/不变量**：E-5、I6；空闲会话不产生周期噪声。
- **夹具**：S `idle`（不在 busy 集），零业务帧，持续 60s（2× window）。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| A06-1 | `status_samples[S].idle` | `>= 2` |
| A06-2 | `arbitrable(S)` 全采样 | `false` |
| A06-3 | `decisions[S].count` | `== 0` |
| A06-4 | `terminate_count` | `== 0` |
| A06-5 | `scan_count[S]` | `>= 60` |
| A06-6 | A-06b：置 busy 后再静默 30s | `decisions[S].count == 1`（证明门不是永久豁免） |

- **红先证**：RED = `EUREKA_HANG_ACTIVE_PREDICATE=0` → 断言 A06-3 期望 0，实际 1 → **期望 `AssertionError`**；GREEN = 谓词开 → 0。
- **器械自检**：进程类/扫描类；A-06b 的 busy 状态来自核 `/session/status`（记录原始 JSON）。
- **证据**：`channelA/A06/`。

### 3.8 A-07 awaiting_human 不仲裁

- **目的/不变量**：E-5、I6；等待人类（请示/权限卡）不是卡死。
- **夹具**：S `busy` 且有挂起 permission/question（`awaiting_human=true`），持续 60s；期间无业务帧。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| A07-1 | `awaiting_human_samples` | `>= 2` 为 `true` |
| A07-2 | `decisions[S].count` | `== 0` |
| A07-3 | `terminate_count` | `== 0` |
| A07-4 | 清除 awaiting_human 后静默 30s | `decisions==1`（恢复窗口） |
| A07-5 | `scan_count[S]` | `>= 60` |

- **红先证**：RED = `ACTIVE_PREDICATE=0`（不排除 awaiting_human）→ 断言 A07-2 期望 0，实际 1 → **期望 `AssertionError`**；GREEN = 谓词开 → 0。
- **器械自检**：注入类（pending ask 的 request_id 在 U0 `_PENDING_ASK` 或 `/api/blackbox/pending` 可检索）+ 扫描类。
- **证据**：`channelA/A07/`。

### 3.9 A-08 检测器自身死亡（看护/死手告警）

- **目的/不变量**：I2；detector 死亡不能被静默当作“全绿”。
- **夹具**：detector 正常运行并扫描 S；t0 精确 kill detector PID（只杀记录 PID，不杀共享面）；supervisor 开启。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| A08-1 | `pid_before != pid_after` | `true` |
| A08-2 | `heartbeat_gap_ms` | `<= 10000` |
| A08-3 | `restart_count` | `>= 1` |
| A08-4 | 重启后 `scan_count[S]` | `>= 1`，且 `last_activity_ms` 已从 DB/SSE 重新播种（非 0） |
| A08-5 | 若 supervisor 关闭/重启失败 | `alarm.kind=="arbiter_down"`，且 `verdict=red` |
| A08-6 | 重启期间盲窗 | `<= 10000ms` |

- **红先证**：RED = `EUREKA_ARBITER_SUPERVISOR=0` → 断言 A08-3 期望 1，实际 0 → **期望 `AssertionError`**（证明测试能识别“无人看护”）；GREEN = supervisor 开 → 通过。
- **器械自检**：进程类（pid 前后、端口 owner、父进程一致）+ 扫描类（重启后心跳）。
- **证据**：`channelA/A08/`。

### 3.10 A-09 abort 无效（runner 已消失）

- **目的/不变量**：B3 修正、E-1/E-2；终止必须确认，缺 job 不得假成功/假完成。
- **夹具**：S 标记为 busy，但 job 注册表无对应 job、runner 已消失（模拟核重启/注册表丢失）；detector 判定 hang 后调用 terminate。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| A09-1 | `terminate.response` | `notFound==true` 或 `status=="pending"` |
| A09-2 | `confirmed` | `false` |
| A09-3 | `escalation_count`（10s 内） | `>= 1` |
| A09-4 | `signal.termination.confirmed` | `false`；`state=="unknown"` |
| A09-5 | `session.deleted` | `false`；`part` 行数不变 |
| A09-6 | 父 task part | `status != "completed"`；缺 job 时 `status=="error"` 或 `"unknown"` |
| A09-7 | `fake_complete` | `false`（不得出现 `completed` + `output==""`） |

- **红先证**：RED = 基线 `abort`（handler 无 `requireSession`，返回 `true`）→ 断言 A09-2 期望 `false`，实际 `true` → **期望 `AssertionError`**；RED-2 = 基线缺 job 路径被当 completed → 断言 A09-7 期望 `false`，实际 `true` → 期望 `AssertionError`。GREEN = v3 改后 → 通过。
- **器械自检**：进程类（无 runner 的 PID/端口证据）+ DB（`part` 行数、job 注册表快照）。
- **证据**：`channelA/A09/`；若 runner 状态不可区分 → 判决 `undecidable` 并登记（B0 §十-1）。

### 3.11 A-10 终止作用域（E-1：单会话 / 子树）

- **目的/不变量**：E-1、B3；避免“终止中间节点误杀健康孙”。
- **夹具**：`R→M`，`M→C1`（健康活跃）、`M→C2`（静默目标）。
- **阶段**：
  - **P1（若 v3 首版采纳候选 D）**：只测叶 `C2` 终止；断言 `C1` 不受影响。
  - **P2（若采纳候选 B/A）**：`terminate(M, mode="self")` → M 停、C1/C2 继续；`terminate(M, mode="subtree")` → C1/C2 均停。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| A10-1 | 叶终止后 `C1.busy_after` | `true`（无关兄弟不误杀） |
| A10-2 | `terminated_set`（叶） | `== {C2}` |
| A10-3 | self 模式（P2）`C1.busy_after && C2.busy_after` | `true` |
| A10-4 | subtree 模式（P2）`C1.busy_after \|\| C2.busy_after` | `false` |
| A10-5 | `mode` 回执 | 与请求一致（`self`/`subtree`） |
| A10-6 | 未实现模式 | `verdict=undecidable` 或 `N/A`，并登记阶段理由（不得假绿） |

- **红先证**：RED = 基线 `abort`（必然级联）→ 断言 A10-3 期望 C1 仍 busy，实际被取消 → **期望 `AssertionError`**；GREEN = E-1 改后 → 通过。
- **器械自检**：进程类（C1/C2 runner 状态）+ DB（子 job 状态）。
- **证据**：`channelA/A10/`。

### 3.12 A-11 结构化终止原因（E-2）

- **目的/不变量**：BLK-2、I4；父/上级可读、可行动。
- **夹具**：arbiter 终止 C，父 P 的 task part 收到结果；另跑一条“用户主动 abort”对照。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| A11-1 | `part.metadata.kind` | `"hang_suspected"` |
| A11-2 | `part.metadata.childSessionId` | `== C` |
| A11-3 | `part.metadata.silenceMs` | `>= 30000` |
| A11-4 | `error_text` | 同时含 `C`、`suspected hang`、`silence` 三段（正则/结构） |
| A11-5 | 用户主动 abort 对照 | `metadata.kind=="user_abort"`（可区分） |
| A11-6 | `signal.payload.kind` | `"hang_suspected"` |

- **红先证**：RED = 基线只返回 `"Task cancelled"` → 断言 A11-1 存在，实际缺失 → **期望 `AssertionError`**；GREEN = E-2 改后 → 通过。
- **器械自检**：注入类（C 的 marker）+ DB（tool part 原文）。
- **证据**：`channelA/A11/`。

### 3.13 A-12 上报运输（E-3：被阻塞父）

- **目的/不变量**：BLK-2、I4；区分“已投递”与“已被父处理”。
- **夹具**：P 阻塞在 task 调用上；arbiter 先向 P 注入 `noReply` 结构化消息，再终止 C；P 的 `wait` resolve 后进入下一步。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| A12-1 | `message_persisted_at < terminate.sent_at` | `true`（先持久化后终止） |
| A12-2 | `GET /session/P/message` 含 `payload.kind` | `true` |
| A12-3 | P 的下一步确实消费该消息 | `next_prompted_message_ids` 含注入消息 id，或 P 的下一条 assistant part 含 ACK marker（二选一，均机判） |
| A12-4 | `signal.delivered` | `true` |
| A12-5 | `signal.processed` | `true`；若父仍未解除 → `false` 且有降级通道记录（UI/U1） |
| A12-6 | HTTP 200 不等于成功 | 若仅 200 而无 A12-3 → `processed=false`，不得判绿 |

- **红先证**：RED = 仅 abort、不注入 → 断言 A12-3 期望 `true`，实际 `false` → **期望 `AssertionError`**；GREEN = 先注入后终止 → 通过。
- **器械自检**：注入类（消息 marker 在核消息/`part` 可检索）+ 进程类（P 的等待状态）。
- **证据**：`channelA/A12/`。

### 3.14 A-13 树级豁免上界（starvation 观察）

- **目的/不变量**：R-c、signal.md §4.3 上界声明；防“长期活跃后代无限压住祖先”。
- **夹具**：P 静默，C 每 5s 有业务活动，持续 **120s**（4× window）；P 为合法等待。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| A13-1 | `decisions[P].count` | `== 0`（当前树级豁免语义） |
| A13-2 | `tree_exempt_ms(P)` | `>= 120000` |
| A13-3 | `TREE_UPPER_BOUND_MS>0` 时 | `starvation_alarm==true`（在 ≥3×window 时） |
| A13-4 | `TREE_UPPER_BOUND_MS==0` 时 | `design_gap=true` 并登记（不得静默） |
| A13-5 | `terminated_set` | `== {}` |

- **红先证**：RED = `TREE_EXEMPT=0` → 断言 A13-1 期望 0，实际 1 → **期望 `AssertionError`**；GREEN = 豁免开 → 0。
- **器械自检**：注入类（C 的活动计数）+ 扫描类。
- **证据**：`channelA/A13/`。

### 3.15 A-14 窗口边界与活动重置（I1 语义）

- **目的/不变量**：I1；“任一增量即活动”，不得用“会话创建后固定计时器”。
- **夹具**：S 在 29.5s 静默后于 29.8s 产生 delta；重复 3 次；window=30s。另在 30.2s 产生 delta。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| A14-1 | `early_trigger_count`（活动后 <window 内触发） | `== 0` |
| A14-2 | 任一 `decision_at - last_activity_at` | `>= 30000` |
| A14-3 | `activity_resets` | `>= 3` |
| A14-4 | 30.2s 帧后的决策（若发生） | `>= 30.2s + window` |
| A14-5 | `last_event_type` | 对应业务帧（非 heartbeat） |

- **红先证**：RED = 固定计时器基线（不重置）→ 断言 A14-1 期望 0，实际 `>=1` → **期望 `AssertionError`**；GREEN = 事件重置 → 通过。
- **器械自检**：注入类（时间线帧计数）+ 扫描类。
- **证据**：`channelA/A14/`。

### 3.16 A-15 检测器独立性（桥不可达 / 被监控会话冻结）

- **目的/不变量**：I2；桥是故障面，detector 不能只依赖桥。
- **夹具**：`SURFACE=kernel`，核 SSE 可达；桥 URL 指向不可达端口（`http://127.0.0.1:1`）；S 冻结（零业务帧）；window=30s。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| A15-1 | `decisions[S].count` | `== 1`（桥死仍能判） |
| A15-2 | `heartbeat_gap_ms` | `<= 3000` |
| A15-3 | detector `pid` | 稳定（无重启） |
| A15-4 | `source=="kernel-sse"` | `true` |
| A15-5 | 对照：`SURFACE=bridge` + 死桥 | `decisions==0`（证明桥依赖会失效） |

- **红先证**：RED = 断言 A15-1 在 `SURFACE=bridge` 死桥配置下期望 1，实际 0 → **期望 `AssertionError`**（证明该判据能识别“桥单点依赖”）；GREEN = 核面 → 通过。
- **器械自检**：进程类（detector pid、桥端口 owner 不存在）+ 扫描类。
- **证据**：`channelA/A15/`。

### 3.17 A-16 DB 兜底盲区（delta 不落库）

- **目的/不变量**：E-4、signal.md §5.2；纯 DB 轮询不得造成“假静默”。
- **夹具**：`SURFACE=db`（或 `DB_FALLBACK=1` 且 SSE 断开），S `busy`，真实 delta 持续 60s（但不落库）；window=30s。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| A16-1 | `sse_available` | `false` |
| A16-2 | `session.busy` | `true`（60s 内 ≥2 次采样） |
| A16-3 | `decisions[S].count` | `== 0`（不得假静默误杀） |
| A16-4 | `confidence` | `"degraded"`；`blind_spot_declared==true` |
| A16-5 | `db_delta_rows` | `== 0`（证明 delta 不落库） |
| A16-6 | 若 DB 兜底路径触发 | 必须带 `source=="db-poll"` + `blind_spot_exempt==true`，否则判红 |

- **红先证**：RED = DB-only 基线（不看 busy/盲区）→ 断言 A16-3 期望 0，实际 1 → **期望 `AssertionError`**；GREEN = 盲区声明 + 不误杀 → 通过。
- **器械自检**：DB 只读探针（`mode=ro`）+ 注入类（delta marker 在 SSE 日志可见、DB 不存在）+ 扫描类。
- **证据**：`channelA/A16/`。

---

## 四、通道 B：真实场景复刻（MDLT）

### 4.1 环境与注入纪律

- **实例**：领用独立 offset（建议 `dev-34`，若被占顺延；须写 `test_reports/instances/OFFSET_REGISTRY.md`）。端口一律经 `test_reports/lib/runtime_ports.py` 解析；CDP 只连本实例口；共享核/桥不重启、不单方杀。
- **短窗**：`EUREKA_HANG_IDLE_MS=30000`，tick=1000，confirm=5000，escalate=10000；`SURFACE=kernel`。
- **注入**：根会话用受控 textarea 原生 setter + `input` + `Enter`（复用 `bb_fire_session_20260921.py` / `f24/channelB/_smoke_inject.py` 范式）；嵌套层可用核 `POST /session/:id/prompt` 直投（仍为真实会话，记录 request id）。
- **所有权**：所有断言只看 `t0` 后创建/更新的测试会话；按 marker + `parent_id` 过滤；不触碰他路会话。
- **清理**：只 abort 测试会话；只按 `pidfile` 精确终止夹具进程；**不 delete** 会话/part；共享核/桥不杀。
- **每案顺序**：器械自检 → 红先证 → 判据 → 判决；任一步缺失 → `undecidable`。

### 4.2 B-A case A 复刻：bash 管道持有

- **目的**：case A（bash 工具等不到 EOF，子会话冻结，父级联等待）→ 短窗内仲裁解脱 + 上级收报；同时验证 I2（冻结期间 detector 存活）。
- **夹具**：`fixtures/hold_pipe.py`：自身启动一个**继承 stdout/stderr 的孙进程**（`sleep 90s`，pid 写 `hold.pid`）后立即退出；调用方 bash 工具因管道句柄未关闭而等不到 EOF。夹具是 DUT 工作负载（允许 sleep），观测循环仍受 deadline 约束。
- **注入提示词**（注入到测试子会话 L；`<M>` 为随机 marker）：

```text
[f34-b-a <M>] 只执行一条 bash 命令，不要做别的：
python test_reports/f34/fixtures/hold_pipe.py --marker <M> --hold-sec 90 --pidfile test_reports/f34/run/<RUN>/hold.pid
命令返回后立即回复 DONE <M>。
```

- **时间线**：t0 注入 → t0+~5s bash 启动/挂起 → t0+30s 判 hang → 终止 L → 父 P 收到信号并恢复。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| BA-1 | 注入 marker 在 L 的核消息中 | `count>=1` |
| BA-2 | L 的 `bash` tool part 存在且命令含 `hold_pipe.py` | `count==1` |
| BA-3 | L 的 `silent_ms` | `>=30000`（父等待期） |
| BA-4 | `decision(L)` | `at∈[30000,40000]`；`kind=="hang_suspected"` |
| BA-5 | P 新 part / `task` 返回 | `decision` 后 `<=10000ms` |
| BA-6 | `signal.payload` | `childSessionId==L`、`silenceMs>=30000` |
| BA-7 | `terminated_set` | 只含测试树会话；不含他路 |
| BA-8 | `session.deleted` | `false` |
| BA-9 | 冻结期间 detector 心跳间隔 | `<=3000ms`（I2） |
| BA-10 | 清理后 `hold.pid` 对应进程 | 不存在（精确 PID） |
| BA-11 | `terminate` 回执 | `confirmed=true`（连续 2 次 idle）或 `unknown` + 升级；禁止仅凭 HTTP 200 判成功 |

- **红先证**：RED = 用 **case A 的历史转录/基线**（无仲裁）或 `EUREKA_HANG_ENABLE=0` → 断言 BA-4 期望 1，实际 0 → **期望 `AssertionError`**；GREEN = 开启仲裁 → 通过。
- **器械自检**：注入类（BA-1）+ 进程类（hold.pid、detector/cdp 端口 owner、双栈去重）+ 扫描类 + DOM 类（若 UI/f27 通知可见；未接入则 `N/A` 并登记）。
- **证据**：`test_reports/f34/channelB/B-A/`。

### 4.3 B-B case B 复刻：并行 task + 长跑

- **目的**：case B 形态；父在同一 step 并行发起 `task×2 + bash` 后自身静止，子长跑；验证“父等待活跃子不误杀”，以及“子完成后父仍不恢复则仲裁”的有界活性。
- **注入提示词**（根 P）：

```text
[f34-b-b <M>] 在同一 step 并行发起两个 task 调用：
1) 子任务 A1：只回复 F34-B-A1-<M> 后结束；若无法完成则返回 error。
2) 子任务 B1：执行长任务：每 5 秒输出一次 F34-B-B1-<M>-<i>，持续 90 秒，然后回复 F34-B-B1-DONE-<M>。
并同时调用 bash: echo F34-B-B-BASH-<M>。
两个 task 都返回后，立即回复 F34-B-B-PARENT-DONE-<M>。
```

- **子形态**：
  - **B-B1（不误伤，主判）**：B1 活跃 90s（>3× window），父无 part；断言父不被仲裁。
  - **B-B2（有界活性）**：两个子任务完成后，父必须在 15s 内恢复；若仍未恢复，仲裁必须在 `window+confirm` 内终止父并上报。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| BB-1 | 父的同一 step task part 数 | `>=2`（A1/B1） |
| BB-2 | B1 活动帧数（90s 内） | `>=15` |
| BB-3 | B1 活跃期间 `decisions[P].count` | `== 0` |
| BB-4 | `max_gap_ms(tree_last_activity(P))` | `<=10000` |
| BB-5 | A1/B1 终态后 | 父新 part `<=15000ms` **或** `decision(P)` 在 `[30000,45000]` |
| BB-6 | 若 `decision(P)` | `payload.kind=="hang_suspected"`、`silenceMs>=30000` |
| BB-7 | `terminated_set` | `⊆` 测试树；不含他路 |
| BB-8 | 产物/回复 marker | `F34-B-B-PARENT-DONE` 或结构化 signal 至少一个 |

- **红先证**：
  - 不误伤方向 RED = `TREE_EXEMPT=0` → 断言 BB-3 期望 0，实际 1 → **期望 `AssertionError`**；
  - 活性方向 RED = **case B 历史转录**（父静止、无仲裁）→ 断言 BB-5 成立，实际不成立 → **期望 `AssertionError`**。
  - GREEN = 完整 detector + 真实运行 → BB-3 与 BB-5 均成立。
- **器械自检**：注入类（marker 在 P/A1/B1 各自消息中）+ 进程类（三个会话 id/parentID）+ 扫描类（P 的 scan_count）+ DOM 类（若呈现态可见；未接入则 `N/A` 并登记）。
- **证据**：`channelB/B-B/{B1,B2}/`。

### 4.4 B-C case C 复刻：单 task error

- **目的**：case C 的核心缺陷——“单 task 返回 error 后父会话不能恢复”；验证父恢复或仲裁兜底。
- **注入提示词**（根 P）：

```text
[f34-b-c <M>] 发起单个 task 调用（不要并行、不要 bash）：
子任务 C1：尝试执行一个必然失败的动作（例如读取不存在的路径并让工具报错），然后回复 F34-B-C-C1-<M>。
task 返回后，立即回复 F34-B-C-PARENT-DONE-<M>。
```

- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| BC-1 | 父的 task part 数 | `==1`；无 bash 并行 |
| BC-2 | 子任务终态 | `error` 或 `completed`，`<=60000ms` |
| BC-3 | 子终态后 | 父新 part `<=10000ms` **或** `decision(P)` 在 `[30000,45000]` |
| BC-4 | 若 `decision(P)` | `metadata.kind=="hang_suspected"`、`childSessionId` 可读、`silenceMs>=30000` |
| BC-5 | 父最大静默（到恢复/终止） | `<= window+confirm+10000` |
| BC-6 | `session.deleted` | `false` |

- **红先证**：RED = **case C 历史转录**（单 task error 后父静止、无仲裁）→ 断言 BC-3 成立，实际不成立 → **期望 `AssertionError`**；GREEN = 真实运行（父恢复或仲裁）→ 通过。
- **器械自检**：注入类（marker）+ 进程类（父/子 id）+ 扫描类 + DOM 类（若呈现态可见；未接入则 `N/A` 并登记）。
- **证据**：`channelB/B-C/`。

### 4.5 B-D 多级嵌套复刻（叶 → 中间父 → 根解脱）

- **目的**：R-a/R-b/R-d/R-e；真实 `task` 嵌套下逐层解链，根不被自动终止。
- **构造**（逐层注入，保证链先建立）：
  1. 根 R 注入 `[f34-b-d <M>] 只回复 READY-<M>`（R idle）。
  2. 核 API 向 R 注入：`发起 task 委派给 M：只回复 F34-B-D-M-<M>，然后等待进一步指令。` → 得到 M。
  3. 向 M 注入：`发起 task 委派给 L：只回复 F34-B-D-L-<M>，然后等待进一步指令。` → 得到 L。
  4. 向 L 注入：`执行静默任务：不输出任何内容，持续 120 秒。`（DUT 工作负载）
- **窗口阶梯**：L=30s，M=45s，R=60s；`ROOT_POLICY=confirm`。
- **机判**：

| ID | 断言 | 期望 |
|---|---|---|
| BD-1 | `parent_id` 链 `R→M→L` | 唯一且与 DB 一致 |
| BD-2 | 三层 marker | 各自 `>=1` |
| BD-3 | `decision(L).at-t0` | `[30000,35000]` |
| BD-4 | `decision(M)` | `null` 或 `[45000,50000]` |
| BD-5 | `root.new_part_at` | `<=t0+70000`；`root.terminated==false` |
| BD-6 | 信号链 | `L→M` 且（`M→R` 或聚合 `L→R`） |
| BD-7 | `terminated_set` | `⊆ {L,M}` |
| BD-8 | `elapsed` | `<=150000` |
| BD-9 | f27 DOM（若已接入） | 节点叠加注记 `arbitration.status ∈ {suspected, arbitrating, terminated}` 可读；selector 由 f27 B6 定，命中 `>0`；未接入则 `N/A` 并登记（对齐 `f27_iface.md` §1.2 的可选叠加，不改 9 态 `state`） |

- **红先证**：RED = `EUREKA_HANG_SCOPE=leaf_only` → 断言 BD-5 期望根在 70s 内恢复，实际未恢复 → **期望 `AssertionError`**；GREEN = `SCOPE=all` → 通过。
- **器械自检**：注入类（三层 marker）+ 进程类（三级 session id/parentID）+ DOM 类（f27 接入后，叠加注记 selector 命中 >0；命中 0 判 `undecidable`，不得判产品红）。DOM selector 以 f27 B6 实际落地为准，本文示例仅占位。
- **证据**：`channelB/B-D/`。

---

## 五、红先证双向与器械自检

### 5.1 两跑制（每个新增/修改判据必做）

| 跑 | 含义 | 期望 |
|---|---|---|
| **RED** | 反事实断言（故意断言错误期望，或使用基线/策略闸） | 收到 **`AssertionError`** |
| **GREEN** | 正向断言（同一夹具，正确实现/正确策略） | 通过 |

**两跑同时成立** = 判据非恒真且有区分力。缺任一 → 该判据不得用于判绿。

### 5.2 触发方向（应有动作）

- **RED**：基线/禁用 detector（`EUREKA_HANG_ENABLE=0` 或改前实现）→ 断言“有终止/有上报”，期望失败。
- **GREEN**：生产 detector → 终止 + 上报成立。
- 适用：A-01、A-05、A-08、A-09、A-11、A-12、B-A、B-C、B-D。

### 5.3 不误伤方向（不得误触发）

- **RED**：**未修复/朴素判定**（`TREE_EXEMPT=0` / `ACTIVE_PREDICATE=0` / 错面白名单 / 固定计时器）→ 断言“不触发”，期望失败（即实际误触发）。
- **GREEN**：完整 detector → 不触发。
- 适用：A-02、A-03、A-04、A-06、A-07、A-13、A-14、A-16、B-B1。

> 关键纪律：在“完全没有仲裁器”的系统里，“不触发”会平凡成立（vacuous green）。因此不误伤方向**必须**同时满足：
> 1. 有 RED 证明朴素实现会误触发；
> 2. 目标会话 `scan_count > 0`（detector 真的评估过）；
> 3. `arbitrable(s)==true` 的采样存在（否则是“没评估”而非“判对了”）。

### 5.4 RED 基线可用性

| 优先 | RED 基线 | 说明 |
|---|---|---|
| 1 | 改前 commit / 归档副本 | 最真实；须记录 commit/hash |
| 2 | 生产代码的策略闸（`EUREKA_HANG_*`） | 同一 DUT 的对照配置；须证明闸只影响策略、不影响输入/观测 |
| 3 | 历史转录（case A/B/C 证据） | 仅用于“活性方向”反事实；不得当 GREEN 证据 |
| 4 | 无 | 该案 `undecidable`，禁止用探针内重写的 oracle 冒充 |

### 5.5 器械自检项（每案必填）

| 类 | 判据（至少 1 项） | 证据 |
|---|---|---|
| **注入类** | 注入 marker 在核消息/`part` 可检索；`count>=1` | `selfcheck.json.injection` |
| **进程类** | 目标 PID/端口 owner 与预期一致；IPv4/IPv6 双栈去重；禁 `Select -First 1` | `selfcheck.json.process` |
| **DOM 类** | 目标锚点 `querySelectorAll(sel).length > 0`；记录 selector 与命中数 | `selfcheck.json.dom` |
| **扫描类** | detector `scan_count>0`；`last_scan_at` 在窗口内；心跳间隔 ≤ 阈值 | `selfcheck.json.scan` |
| **时间类** | `now-last_activity >= window` 确实发生；窗口起点/终点记录 | `selfcheck.json.time` |
| **DB 类** | 只读打开成功；目标行数前后快照一致（除预期新增 part） | `selfcheck.json.db` |

**单项不成立 → `undecidable`**；尤其：
- DOM 锚点命中 0 → 不得报“渲染缺陷/未呈现”，只能判“未挂载/不可判定”；
- 注入 marker 检索不到 → 不得报“仲裁未触发”；
- `scan_count==0` → 不得报“不误伤”（vacuous）；
- 进程 owner 不符 → 不得报“终止无效/有效”。

### 5.6 每案案卷必填

```json
{
  "case": "A-02",
  "verdict": "green|red|undecidable",
  "selfcheck": {"injection": {"ok": true, "count": 15}, "process": {"ok": true, "pid": 1234},
                 "dom": {"ok": null, "reason": "f27 not integrated"}, "scan": {"ok": true, "scan_count": 85}},
  "red": {"baseline": "TREE_EXEMPT=0", "assertion": "A02-1", "expected": "AssertionError",
           "observed": "AssertionError", "ok": true},
  "green": {"cmd": "...", "exit": 0, "ok": true},
  "metrics": {},
  "assertions": [{"id": "A02-1", "actual": 0, "expected": 0, "pass": true}],
  "evidence": {"decisions": "...", "activity": "...", "kernel_db": "..."}
}
```

---

## 六、证据落点、判据复算与命令

### 6.1 证据目录（实现期创建）

```text
test_reports/f34/
  README.md                         # 索引 + 环境指纹
  fixtures/
    make_sessions.py                # 建 R/M/L，写 session_ids.json
    feed_events.py                  # 时间线注入（核面/桥面）
    hold_pipe.py                    # case A 管道持有
    silent_task.py                  # 静默长任务
    error_task.py                   # 快速 error 子任务
    cleanup.py                      # 只按 pidfile 精确清理
  probes/
    sse_capture.py                  # 核/桥 SSE 抓帧（deadline）
    inject_prompt.py                # CDP 原生 setter + input + Enter
    kernel_session.py               # 核 API 建会话/发 prompt/abort
    ps_sample.py                    # RSS/avail/pid/端口 owner
    dom_probe.py                    # f27/UI 锚点计数
    scan_count.py                   # detector 扫描计数
  channelA/A01..A16/
    selfcheck.json red.json green.json criteria.json raw/ console.txt
  channelB/B-A,B-B,B-C,B-D/
    selfcheck.json red.json green.json criteria.json raw/ artifacts/
  recompute.py                      # 全量复算（三值）
  summary.md                        # 汇总（green/red/undecidable + 计数）
```

### 6.2 判据 JSON（机判唯一格式）

```json
{
  "case": "A-01",
  "ts_local": "2026-10-20T10:00:00+08:00",
  "env": {"offset": 34, "surface": "kernel", "window_ms": 30000, "tick_ms": 1000},
  "verdict": "green",
  "assertions": [
    {"id": "A01-1", "expr": "decisions[S].count", "actual": 1, "expected": 1, "pass": true},
    {"id": "A01-2", "expr": "decision.silenceMs", "actual": 31200, "expected": ">=30000 && <=40000", "pass": true}
  ],
  "metrics": {"decisions": 1, "scan_count": 32, "terminated_set": ["ses_x"]},
  "evidence": {"decisions": "raw/decisions.jsonl", "activity": "raw/activity.jsonl",
               "terminate": "raw/terminate.jsonl", "signals": "raw/signals.jsonl"}
}
```

### 6.3 单案复算（示例）

```powershell
# A-02 不误伤：决策数必须为 0，且 detector 确实评估过
python -c "import json; d=json.load(open(r'test_reports/f34/channelA/A02/criteria.json',encoding='utf-8')); assert d['verdict']=='green'; assert d['metrics']['decisions_parent']==0; assert d['metrics']['scan_count_parent']>=80; print('A02 OK', d['metrics'])"

# A-01 触发：决策数 1、silence 窗口内、只终止目标
python -c "import json; d=json.load(open(r'test_reports/f34/channelA/A01/criteria.json',encoding='utf-8')); assert d['verdict']=='green'; assert d['metrics']['decisions']==1; assert 30000<=d['metrics']['silence_ms']<=40000; assert d['metrics']['terminated_set']==['ses_x']; print('A01 OK')"

# B-A：终止前已注入父消息；终止后父恢复
python -c "import json; d=json.load(open(r'test_reports/f34/channelB/B-A/criteria.json',encoding='utf-8')); assert d['metrics']['message_persisted_before_terminate'] is True; assert d['metrics']['parent_resumed_within_ms']<=10000; print('BA OK')"
```

### 6.4 全量复算

```powershell
# 期望：全部 case verdict=green；undecidable 必须在 summary.md 登记原因
python test_reports/f34/recompute.py --root test_reports/f34 --expect green

# 统计（红/绿/不可判定 + 自检缺失）
python -c "import json,glob,collections; rs=[json.load(open(p,encoding='utf-8')) for p in glob.glob(r'test_reports/f34/**/criteria.json',recursive=True)]; c=collections.Counter(r['verdict'] for r in rs); print(c); assert c['red']==0; assert c['undecidable']==0"
```

### 6.5 核 DB / 日志 / 进程复算

```python
# 只读：目标会话在 t0 后的 part 数（证据保留 + 活动旁证）
import sqlite3, os
db = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
sid, t0 = "ses_xxx", 1760000000000
print(c.execute("SELECT COUNT(*) FROM part WHERE session_id=? AND time_created>=?", (sid, t0)).fetchone())
```

```powershell
# detector 决策/心跳（实现落点待定；先按 JSONL 约定）
Get-Content test_reports\f34\run\<RUN>\decisions.jsonl -Tail 20
Get-Content test_reports\f34\run\<RUN>\heartbeat.jsonl -Tail 20

# U1 治理事件（若登记 hang_suspected）
Select-String -Path "modules\模块1_治理事件日志\data\events.jsonl" -Pattern 'hang_suspected|arbiter' | Select-Object -Last 20

# 核日志：终止/取消痕迹
Select-String -Path "$env:USERPROFILE\.local\share\opencode\log\opencode.log" -Pattern 'hang_suspected|terminate|Task cancelled|suspected' | Select-Object -Last 20

# 进程/端口 owner（双栈去重，禁 First 1）
$pids = Get-NetTCPConnection -LocalPort 9367 -State Listen -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty OwningProcess -Unique
foreach ($p in $pids) { Get-CimInstance Win32_Process -Filter "ProcessId=$p" |
  Select-Object ProcessId,ParentProcessId,CommandLine }
```

```javascript
// DOM（f27 接入后；selector 以 f27 B6 实际锚点为准，示例仅占位；命中 0 判 undecidable）
document.querySelectorAll('[data-f34-arbitration-status], [data-f27-session-id]').length
```

### 6.6 汇总表（执行期填）

| 组 | 用例数 | green | red | undecidable | 自检缺失 | 备注 |
|---|---:|---:|---:|---:|---|---|
| 通道 A | 16 | — | — | — | — | — |
| 通道 B | 4 | — | — | — | — | — |
| 合计 | 20 | — | — | — | — | — |

---

## 七、陷阱、边界与不可判定项

### 7.1 f34 特有陷阱（执行前必读）

1. **父等待误杀**：只取父自身 last-activity 会在 case B 形态误杀；必须树级 max（A-02/B-B1）。
2. **词表错配**：核面名与桥面名不可混用；`delta` 不落库；错配 = 零活动 = 全量误杀（A-04/A-16）。
3. **heartbeat 假活动**：`server.heartbeat` 10s/帧；计入即永远“有活动”（A-03）。
4. **`reconcile_stale.asOf` 不是活动时钟**：只在状态迁移刷新；不得复用（A-03/A-16）。
5. **单次 idle 不是终止证据**：“不在 busy 集”可能是核重启/会话消失/从未运行（A-09）。
6. **HTTP 200 ≠ 送达/处理**：父阻塞时 prompt 不生效；必须 `delivered/processed` 分离（A-12）。
7. **abort 必级联**：基线 `cancelBackgroundJobs` 沿 `parentSessionId` 递归；叶终止才天然单会话；中间节点需 E-1（A-10）。
8. **缺 job 假完成**：`wait` 返回 `info=undefined` 时基线当 completed（output=""）；必须判 unknown/error（A-09）。
9. **根终止授权未定**：测试用 `ROOT_POLICY=confirm`；不得自行自动杀根（A-05/B-D）。
10. **共享核/桥禁杀禁重启**：任何测试不得单方重启 4096/8770；跨支线走 `cross-branch-coordination`（§4.15）。
11. **清场禁按名**：只按 `pidfile`/端口 owner 精确 PID；禁 `taskkill /IM`、禁树杀（§4.15）。
12. **零弹窗**：所有 spawn 带 `creationflags=0x08000000` / `windowsHide`（§4.15）。
13. **端口/offset**：CDP/API/vite 只连本实例；硬编码 9333/5173 是前科（§4.13 陷阱③/§4.15）。
14. **主进程 bundle 不热加载**：改 detector/collector 后须重启 dev 才生效；不得用旧进程判“修复无效”。
15. **DOM 锚点 0**：判“未挂载/不可判定”，不得判产品红（§4.13 器械假红）。
16. **会话树缺失**：`parent_id` 链未建立 → 夹具失败；不得判“树级豁免失效”。
17. **窗口边界**：计时器必须事件重置；固定计时器会提前触发（A-14）。
18. **历史转录**：case A/B/C 的历史证据仅作 RED 反事实，不得当 GREEN 证据。
19. **delete 毁证据**：仲裁只 abort；禁止 delete（A-01/A-09）。
20. **探针自身**：观测循环 ≤240s deadline、迭代上限、join 超时；不得 `sleep N` 长循环（§4.16）。

### 7.2 当前不可判定 / 待人类/实现裁定项

| # | 项 | 处置 |
|---|---|---|
| U1 | `abort` 对“工具悬挂 / loop 已退出”的实际生效性 | A-09/B-A 取证；无法区分 runner 状态时判 `undecidable`（B0 §十-1） |
| U2 | 核挂起时外部看护读 SQLite 的稳定性（WAL/锁） | A-16 只读探针；失败登记，不作产品红 |
| U3 | eureka GES 对子会话全量事件（含各 depth delta）的覆盖 | B-D 只验测试树；未覆盖层登记 |
| U4 | F34-D 人类可见最小通道（日志/UI/主线程） | A-12/B-D 的降级记录；通道未定则 `N/A` |
| U5 | 根会话终止授权（自动 vs 人类确认） | 测试固定 `confirm`；人类裁定后更新期望 |
| U6 | Phase 2 self 模式（候选 B/A）是否首版 | A-10 按阶段标 `N/A`；不得假绿 |
| U7 | f27 DOM 接入 | DOM 类自检 `N/A`；接入后补 BD-9 |
| U8 | `experimentalBackgroundSubagents` 默认关 | E-3 路径 B 不作主路径；仅登记 |
| U9 | 深度 >3 的分段恢复 | 分段跑；未跑段登记，不得合并声称全绿 |
| U10 | 多开并行下“深度×窗口”的资源/竞态 | 本设计单案串行；并行场景另立追加批 |

### 7.3 非目标

- 不验证模型能力/回答质量；不验证 f27 视觉美观；不验证 `delete` 语义（已禁）。
- 不修改 `opencode/` 基线；本设计只描述测试；改核实施须另行授权（I1 [V]）。
- 不用测试证明“引擎已修好”；引擎修复的闭合由 E-1~E-6 的实现与代码审查承担。

---

## 八、执行顺序与三段交接

### 8.1 建议执行顺序（串行）

1. **前置**：环境指纹（offset/端口/内存/核桥 health）+ `make_sessions` + detector 装载自检。
2. **通道 A 先跑“判定函数/策略”类**：A-04 → A-06/A-07 → A-14 → A-16 → A-03 → A-02 → A-13 → A-01 → A-05。
3. **通道 A 再跑“动作/引擎”类**：A-09 → A-11 → A-12 → A-10 → A-08 → A-15。
4. **通道 B**：B-A → B-C → B-B → B-D（先单层后嵌套；每案恢复全绿再进下一案）。
5. **汇总**：`recompute.py` + `summary.md`；`undecidable` 逐条登记；GN-004 审查。

> 通道 A 的顺序理由：先证明“判据/词表/谓词”正确，再证明“动作链”；否则动作失败可能是误判导致，归因不清。

### 8.2 三段交接

- **(1) 工程过程**：读 spec/note/B0/归因档/三件 v3 取证 → 建立判据模型 → 设计 16 个 A 案 + 4 个 B 案 → 定义短窗/分层/护栏 → 定义红先证双向/器械自检/证据格式/复算命令 → 本文件定稿。
- **(2) 交接状态**：**未闭合**（设计件）。下一检查点 = GN-004 三审 + 人类批准（C-f34-1）；**执行 = 未开始**；本文不声称任何用例已跑。
- **(3) 最终结果**：双通道用例 20 个（A 16 / B 4），覆盖 §0.2 全部必测项；每案含机判 ID、红先证双向、器械自检、≤5min 预算、证据落点；通道 B 含 case A/B/C + 多级嵌套；统一复算命令与三值判决规则就位。

---

*文件：`.trae/specs/f34-subagent-hang-guard/ledger/v3/tests.md`｜**superseded（v6/v7 权威，2026-10-19）**｜修订对照 = `tests_v6_delta.md`｜服务 B0 v7 → GN-004 十二审 → 人类批准（C-f34-1）*
