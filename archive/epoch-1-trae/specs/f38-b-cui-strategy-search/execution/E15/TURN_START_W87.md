# TURN_START_W87 — 把「人类发起新回合的起点」做成真实、可验证的固定点

> 角色：W87 中层（`modules/模块0_核适配层` + `modules/模块14_崔判官系统` 写面；共享核/桥只读、不重启）。
> 元纪律逐节点召回：`M4-ringofamphoreus`（翁法罗斯之环）+ `cross-branch-coordination`（TSL/石心十人）+ `G0-zero-mask-meta-discipline-ritual`（lelouch）。
> 证据：`test_reports/f38/f38b_w87_turnstart/20261202T113713Z/`。
> **结论三值**：单元红先证 PASS（10 对）；真实执行面 3 回合 PASS；**bridge/CDP 真机活测 = BLOCKED**（本支线对共享核/桥只读、禁重启、且无已起隔离栈）。**不宣称闭合。**

---

## 一、为什么此前没有转发 / 没有打点（诊断）

### 1.1 三层事实（file:line）

| 层 | 事实 | 锚点 |
|---|---|---|
| 核（prokaryon） | 在 prompt **受理时**先落账 `message.user`，**后**才 `_start_worker` 执行回合 | `session/execution.py:1229`（`type="message.user"`）、`:1259`（`_start_worker`） |
| 核 | **不原生发** opencode 的 `session.idle`；只发 `session.terminal`（回合终点） | `session/execution.py` `_TERMINAL_EVENT="session.terminal"`；`session/http_api.py:108` 仅 compat 面把 terminal→idle |
| 桥 | `GET /api/event` **全局透传**、不按 session 过滤；BP-3 把 terminal 规范为 compat `session.idle` | `u0_http_bridge.py:9518-9534`（`_enqueue(event)`）、`:9520`（BP-3） |
| 生产端 | `normalize_event` **没有 `message.user` 分支** → 归一为 `kind="other"` → `feed()` 丢弃 | `cui/producer.py` `normalize_event`（改前仅 idle/tool/other） |

### 1.2 根因

两个叠加缺口：

1. **信号面缺口**：原核不发 `session.idle`。W83 以 `session.idle` 作为回合起点/边界代理本就不可靠——bridge 只在某些订阅面把它 compat 出来，且 session-gated replay 下 compat 帧可能不带 `durable.seq` 而被生产端 `seqless_ignored` 丢弃。这解释了 W83「`boundaries=0`」与 W84 登记的 `UNDECIDABLE`。
2. **消费面缺口（直接可修）**：即便桥把 `message.user` 原样透传到生产端，`normalize_event` 也不识别它，回合起点被静默丢弃。这是本次修复的落点。

### 1.3 最小复现

- 单元：`tests/test_f38b_w87_turn_start.py`（改前 `normalize_event(message.user).kind=="other"`）。
- 真实：`tests/test_f38b_w87_real_turns.py`（真实 `ExecutionService` 3 回合）。

---

## 二、实现

### 2.1 采用的替代与理由

**采用 `message.user`（prompt 受理，pre-action）** 作为回合起点：

- **语义精确**：就是人类 prompt 进账那一刻；代码顺序 `message.user(1229)` 先于 `_start_worker(1259)`，是**行动前**，不是工具执行后的回填（`post_exec ≠ pre-action`）。
- **可机械断言**：durable 行带 `seq + message_id`，可做幂等去重、可与 `session.terminal` 比先后。
- **规避不可靠代理**：不依赖原核不原生发出的 `session.idle`。

**误报面（已处理）**：`delivery=queue` 也先落 `message.user`（按定义仍是一次人类回合起点）；同 `message_id` 重试、同 `durable.seq` 重复帧分别去重。

**否决的替代**：`tool.call/tool.result`（post-exec，违反 pre-action）；`session.terminal/session.idle`（回合终点，post-exec）；`session.status=busy`（次生生命周期帧，采用会一回合双点）。

### 2.2 代码落点

| 文件 | 变更 |
|---|---|
| `cui/producer.py` | `normalize_event` 增 `message.user → kind="turn_start", pre_exec=True`（:433）；`feed` 增 `kind=="turn_start"` 分支（:1246）；新增 `_observe_turn_start`（:1321，append-only，双去重）；新增 `turn_starts` 属性（:851）与 `snapshot.turn_start_count`（:869/:885） |
| `cui/strategy_arms.py` | 新增 `DECISION_RULE_TURN_START="turn_start"`（:74）并导出 |
| `cui_contract.py` | 新增 `TURN_START_TIMEPOINT="turn_start"`（:48），**不进** `FIVE_TIMEPOINTS` / `MANDATORY_CHECKPOINTS_BASELINE` |
| `track_a/five_tp.py` | `FiveTimepointRegistry` 增并列的 `record_turn_start/turn_start_count/turn_starts`（:73/:105/:108），status 增 `turn_start` 块；强制五时点集不变（I-G7：只追加、不减） |

打点记录标 `decision_rule="turn_start"`，`kind="turn_start"`，`pre_exec=True`，附 `message_id/durable_seq/turn_start_index`，与五时点并列、只追加不减。

---

## 三、验证

### 3.1 真实执行面 3 回合（PASS）

驱动**真实** `ExecutionService`（真实 `prompt → _admit_locked → _start_worker → session.terminal` 路径；本地 fake OpenAI，零费用），3 次人类 prompt 串行：

```
turns=3  turn_starts=3  user_seqs=[1,6,11]  terminal_seqs=[5,10,15]
```

- 每个回合恰一个 `turn_start`；`durable_seq` 与对应 `message.user` 一致；均严格早于该回合 `session.terminal`（pre-action）。
- 代价：0.65s（代码级 120s 时间墙内）。

### 3.2 与 S0 对照（PASS）

- 默认 S0：每回合一个 idle 边界（`skipped`），`turn_start` 与 S0 边界 **1:1**；固定点集合 = `turn_start` + S0 边界，**⊇ S0**（S0 点被保留而非替换）。
- `turn_start` 与策略档位正交：默认 S0 与开启策略均产出同一 `turn_start` 集合。

### 3.3 红先证（10 对，PASS）

见 `redfirst.json`。含任务指定的两条必抛：

- **RED=回合起点缺失必抛**：P5（仅 tool+terminal ⇒ 不得有 turn_start）、P8（缺一点 count==2 必抛）。
- **RED=post_exec 冒充 pre-action 必抛**：P2（terminal 称 turn_start 必抛）、P3（tool.result 称 turn_start 必抛）。

### 3.4 回归（全绿）

`test_cui_producer`（verdict PASS）、`test_f38b_w84_gap_closure`（11）、`test_cui_anti_disaster`（5，含五时点强制集未缩减）、`test_f38b_w85_gn004_fix`（8）。

---

## 四、边界与未闭合（三值）

- **已闭合（程序级、dev-harness 口径，非产品闭合）**：生产端识别并 append-only 记录 `turn_start`；五时点并列追加不缩减；单元红先证 + 真实执行面 3 回合 + S0 对照 + 回归全绿。
- **BLOCKED**：bridge/CDP 真机活测（需可写共享面 / 隔离 dev 栈；本支线共享核/桥只读、禁重启、当前无已起隔离栈）。**未进入被测路径。**
- **未闭合**：真实桥全局流（跨进程 SSE）上的端到端 `turn_start` 取证；该层须在获授权/隔离栈下由 MDLT 正式入口补做。
- **不宣称**：技术全绿 / 阶段闭合。

> 说明：本报告为 dev-harness 自检（L1/L2 执行层），与 W84 同类（非正式适配器证据）。正式 MDLT 见 `rules-MDLT.md` 与 `mdlt-machinery`。
