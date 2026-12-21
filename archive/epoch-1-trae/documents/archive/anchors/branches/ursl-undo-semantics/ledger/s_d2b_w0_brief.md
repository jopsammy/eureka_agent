# URSL · S-D2b W0-a / W0-b 静态归一与契约登记 brief

> **身份**：S-D2b（URSL W0 归一叶）。**只做静态状态归一 / 契约登记检查，不跑 live、不改产品码。**
> **性质**：承接 `ledger/s_d2_package.md` §3.3 W0-a / W0-b 的**可静态部分**；本文件是归一记录与登记计划，**不是**执行令、**不代人类重签**。
> **三值**：W0-a 静态归一记录 = **已完成（执行态）**；W0-b 检查 = **已完成（执行态，结论=缺登记）**；**URSL / V-URSL-1 / U2–U12 = 未闭合**。
> **写面**：仅 `.trae/specs/ursl-undo-semantics/ledger/**` + `note.md`（append）。**未写** `current-note.md`、`public/**`、产品码、rules、根 `AGENTS.md`、F38/模块3 产品写面。
> **时间墙 / 资源**：纯静态阅读 + 静态写盘；**未起任何测试 / live / dev / 子进程**；无资源门触发；未碰共享核 4096 / 桥 8770；未 git。
> **证据口径**：行号 + 原文引用；一手证据以四锚原文、`note.md`、`test_reports/ursl/**`、F38 `_contract.md` 与代码常量为准。

---

## 〇、四锚已读（重入闸门记录）

- **逐份全文读取**（2026-11-07，本会话；非摘要）：
  - `spec.md`（970 行）
  - `topology.md`（726 行）
  - `tasks.md`（555 行）
  - `checklist.md`（675 行）
  - 同族 `note.md`（836 行）
- **交叉只读**：`s5-finalization/ledger/branch_gap_audit.md`（URSL 行 71 / 第 204 行）、`test_reports/ursl/**` 关键 SUMMARY、F38 `_contract.md` §4 / §11.3 / §14。
- **读后结论**：四锚正文覆盖 P0–P5；**顶部状态与 append-only 执行态存在多处分歧**（见 §一）。不得用顶部「P1–P5 未开工 / V-URSL-1 待呈递」否定已发生执行态，也不得用 append-only 执行态冒称闭合。

---

## 一、W0-a：C-01~C-03 状态冲突归一（附 C-04）

### 1.1 冲突源（逐条带行号）

> A 侧 = **较新 APPEND（人类裁决回灌 / 执行注记）**；B 侧 = **四锚顶部 / 审计表（P0 时点快照）**。

| # | 冲突项 | A 侧（较新 APPEND，权威候选） | B 侧（P0 快照 / 审计表，stale） | 判读 |
|---|---|---|---|---|
| **C-01** | **V-URSL-1** | `note.md` 338–354「人类裁决回灌（2026-11-04）」：行 340 人类原话「批准，授权，允许推进 URSL」；行 344「V-URSL-1 = **已获人类批准**」 | `spec.md:541`（[V] 定义）、`spec.md:613`（交接状态）；`checklist.md:182`「V-URSL-1 = 待呈递」、`checklist.md:257`；`tasks.md:26`、`tasks.md:262`（P0-10 待启动）、`tasks.md:279`；`topology.md:5`、`topology.md:591`；`branch_gap_audit.md:71`「V-URSL-1 待呈递」、`branch_gap_audit.md:204` | A 为较新 APPEND，B 为 P0 时点快照 → **归一到 A**；四锚顶部保留为历史，不重写 |
| **C-02** | **H-1~H-6**（任务口径 C-02 = H-3~H-6；H-1/H-2 随 V-URSL-1） | `note.md:345–350`：H-1/H-2/H-3/H-4/H-5/H-6 全部「**采用**」 | `checklist.md:191–196` 全部「待裁」；`spec.md:550–555` 默认建议；`tasks.md:49–54` H 门「必须裁的时点」 | A 为 2026-11-04 人类裁决回灌 → **归一到 A（采用）**；B 的「待裁」是裁决前快照 |
| **C-03** | **V-URSL-3 传输** | `note.md:625–629`「V-URSL-3 人类裁决已回灌：2026-11-05 裁 **C 混合**」，行 629 明言**取代**此前「延后」；`spec.md:900–903` 同批 append；`checklist.md:557` §十九同批记录 | `spec.md:543`（待条件触发）；`checklist.md:184`（待条件触发）；`note.md:351` 旧「延后」（已被 2026-11-05 记录取代）；`branch_gap_audit.md:71`（只列 V-URSL-1） | 最新 A = **C 混合（2026-11-05）** → **归一到 A**；「延后 / 待裁」保留为历史，不重写 |
| **C-04** | **P1–P5 是否「未开工」** | `tasks.md:302` 明言「§二 台账中 P1a-1..P1b-2 的『未开始』为 P0 时点快照，现以本表为准」；append-only 执行台账：P1（`tasks.md:300–316`）、P2a（`tasks.md:284–296`）、P2b（`tasks.md:473–491`）、P2c（`tasks.md:495–508`）、P3.2（`tasks.md:528–554`）、P4.1（`tasks.md:383–400`）**执行态完成**；证据见 `test_reports/ursl/**` | `spec.md:8/613`、`topology.md:5/591`、`tasks.md:6/279`、`checklist.md:257`「P1–P5 未开工」 | B 是 P0 时点快照；A 是执行态 → **归一到 A 的「执行态完成」**，但**全部仍「未闭合」**；P5 仍未开工 |

### 1.2 归一规则（本叶采用，不新造裁决）

1. **append-only 优先**：同一事项有多条记录时，**较新的显式人类裁决回灌 / 执行注记**优先于**旧时点顶部快照**（四锚自身已有先例：`tasks.md:302`）。
2. **历史不重写**：B 侧（四锚顶部 / 审计表）**保留原文**，仅在本 brief 与 `note.md` append 中标为「P0 时点快照（stale）」；不改四锚正文、不改 `current-note.md`、不改 `branch_gap_audit.md`。
3. **批准 ≠ 闭合**：V-URSL-1 的「人类批准」是 [V] 节点状态；**URSL / U2–U12 / G2 仍未闭合**。
4. **不代人类重签**：若主线程 / 人类不认可上述优先顺序，可显式改判为 `当前不可判定` 并重签；本叶只做静态登记，不做新裁决。

### 1.3 归一结论（三值）

| 项 | 归一后状态 | 三值 | 备注 |
|---|---|---|---|
| **V-URSL-1** | **已获人类批准**（2026-11-04 回灌） | **已批准**（非「闭合」） | 四锚顶部「待呈递」= P0 快照；G2 未做 |
| **H-1 / H-2** | **采用**（随 V-URSL-1） | **已裁** | H-2 落位 = 模块3 `undo_semantics/`（代码在盘） |
| **H-3** | 采用：动作 <1s / 检查点 <5s | **已裁** | 不与 FC27 RTO 混用 |
| **H-4** | 采用：`OUT_OF_SCOPE(kind=OBS/COST)` | **已裁** | — |
| **H-5** | 采用：本地自由；跨面 capability + 审批 | **已裁** | — |
| **H-6** | 采用：**不自动**写锚点；只追加 receipt 引用 | **已裁** | — |
| **V-URSL-3** | **已裁 C 混合**（2026-11-05；in-process facade + 跨进程 IPC/HTTP） | **已裁**（传输架构） | 传输实现执行态在盘；未接 UI/真实宿主 → 未闭合 |
| **P1 / P2a / P2b / P2c / P3.2 / P4.1** | **执行态完成** | **未闭合** | 不重做；待独立证据 / 契约登记 / GN-004 / G2 / live |
| **P5 / U2–U12 / URSL 整体 / G2** | **未开工 / 未闭合 / 未同步** | **未闭合** | 本叶不宣称任何闭合 |

> **一句话归一**：**V-URSL-1 = 已批准（2026-11-04）、H-1~H-6 = 采用、V-URSL-3 = 已裁 C 混合（2026-11-05）**；四锚顶部与 `branch_gap_audit` 的「待呈递 / 待裁 / P1–P5 未开工」是 **P0 时点快照**，保留不重写。**URSL 整体仍 `未闭合`**，G2 closeout 未做。

### 1.4 本叶动作 = 最小 append 更正

- **只做**：本 brief + `note.md` append 一条 S-D2b 记录（含本 §1.3 表）。
- **未做**：不改 `spec.md` / `topology.md` / `tasks.md` / `checklist.md` 顶部；不改 `branch_gap_audit.md`；不改 `current-note.md`；不代人类重签。
- **建议主线程 G2 时**（不在本叶写面）：在四锚与 `current-note.md` 以 **append（不改历史正文）** 方式补一行「状态归一：以 2026-11-04/2026-11-05 人类裁决回灌为准；顶部为 P0 快照」。

### 1.5 残余与升级条件

- **残余**：G2 未做 → 全局状态未同步；四锚顶部仍显示 stale，任何后续叶若只读顶部会再次误判。
- **升级条件**：若主线程 / 人类判定「2026-11-04 回灌」不构成有效批准（例如要求重签），则 C-01~C-03 退回 **`当前不可判定`**，按 `s_d2_package.md` §4.3 重新呈裁；本叶不自行坚持任一解释。

---

## 二、W0-b：F38 `_contract.md` `cui.control/1.1.0` 登记检查

### 2.1 检查结论：**未登记（缺）**

- **文档事实**：`D:\eureka_agent\.trae\specs\f38-cui-panguan-system\_contract.md` 中：
  - `cui.control/1.1.0` 出现 **0 次**；
  - `CONTROL_VERSION_1_1` 出现 **0 次**；
  - `cui.undo/1.0.0` 出现 **0 次**；
  - `cui.control/1.0.0` 出现 **2 次**（§11.3 规范命名表 `_contract.md:227`；§14.1 活性命名 `_contract.md:394`）。
- **代码事实**：`modules/模块14_崔判官系统/cui/constants.py:10` 已有 `CONTROL_VERSION_1_1 = "cui.control/1.1.0"`；`cui/api.py:611–613` 注释明写「six `cui.control/1.0.0` methods plus `cui.control/1.1.0` undo/restore/recovery executors」；`cui/api.py:662–663` `control_version()` 返回 `CONTROL_VERSION_1_1`。
- **结论**：**代码在盘、F38 `_contract.md` 契约文档未登记** → 即 `s_d2_package.md` 的 **G-U-01 / D-02**；U2「语义契约冻结」因此不完整（本叶不宣称 U2 闭合）。

### 2.2 应补条款 / 位置（计划；本叶不写 F38）

> **owner = F38 owner（T1 模块14 写面）**；本叶只给 append 计划，**不改 F38 产品文档**。

| 序 | 落点 | 应补内容（append-only） | 理由 |
|---|---|---|---|
| **1** | `_contract.md` **§11.3 跨轨规范命名表**（现 `:227` 的 `cui.control/1.0.0` 行之后） | 新增一行：`cui.control/1.1.0`｜跨轨统一控制面（**MINOR：G9 undo/restore/recovery**）｜`undo(plan, priority?)` / `restore(intent)` / `recovery(plan)`；**1.0.0 六方法不变**｜`1.1.0` | §11.3 是「规范接口名/命名空间」单点；1.1.0 的方法必须与 1.0.0 同处登记 |
| **2** | `_contract.md` **§11.3 签名/口径注**（`:230` 的「cui.control 方法签名（单点）」之后） | 追加一句：`cui.control/1.1.0` 在 1.0.0 六方法之上新增 `undo(plan)` / `restore(intent)` / `recovery(plan)`；**F38 只执行 P2a 编译产物**，raw `UndoIntent` 返回 `BlockedOutcome(control_version_unsupported)`；`cui.undo/1.0.0` 为 URSL 信封，**不替代** control 版本 | 防「1.1.0 是第二套语义」误读；与 URSL `spec.md:513` / `spec.md:440–441` 对齐 |
| **3** | `_contract.md` **§14.1 活性协议列表**（现 `:394`） | 在 `cui.control/1.0.0` 后追加 `cui.control/1.1.0`（**保留 1.0.0，不替换**）；如需版本协商，补一句「客户端请求 1.1.0 遇到 1.0.0 服务端 → `control_version_unsupported`」 | §14.1 是活性命名单点；不追加会让 §14 与 §11.3 漂移 |
| **4**（可选） | 新 **§20 append-only** 小节 | 标题：`## §20 cui.control/1.1.0 登记（append-only，2026-11-07）`；登记 MINOR 语义、向后兼容、证据路径 | 若 F38 owner 希望把「登记」与「命名表」分开，用 append 小节最干净；**不得重写既有 §14** |

> **边界**：`_contract.md` §4 是术语冻结单点（`:57`），**1.1.0 版本号不属于术语定义**，不建议写入 §4；登记落 §11.3 + §14.1（或 §20 append）。

### 2.3 证据（应随登记引用）

| 证据 | 位置 | 证明什么 |
|---|---|---|
| 版本常量 | `modules/模块14_崔判官系统/cui/constants.py:10` | `CONTROL_VERSION_1_1 = "cui.control/1.1.0"` 在盘 |
| 控制面自述 | `modules/模块14_崔判官系统/cui/api.py:611–613` | 1.0.0 六方法 + 1.1.0 undo/restore/recovery |
| 版本暴露 | `modules/模块14_崔判官系统/cui/api.py:662–663` | `control_version()` 返回 1.1.0 |
| 执行入口 | `modules/模块14_崔判官系统/cui/api.py:690+`（`undo` / `restore` / `recovery`） | 1.1.0 方法真实存在 |
| 双腿注入 | `modules/模块14_崔判官系统/cui/session_leg.py` | session 腿注入点（G9 组合根） |
| 执行态证据 | `test_reports/ursl/p0_repair_20261104/SUMMARY.md:9`；`test_reports/ursl/lock_20261104/SUMMARY.md:10`；`test_reports/ursl/t2r6_fix_20261105/**`；`test_reports/f38/ursl_p1_20261104/**` | 单一编译器 / 写锁覆盖 / legs 校验 / P1 底座 |
| URSL 依赖口径 | `spec.md:513`（只经 `cui.control/1.1.0`）、`spec.md:440–441`（`cui.undo/1.0.0` 信封） | URSL → F38 的版本关系 |
| 预期交付 | `tasks.md:74`（P1b-1「向 F38 `_contract` append `cui.control/1.1.0`」）、`tasks.md:311` | 本登记是既定交付项，非新增需求 |

### 2.4 owner / 边界 / 残余

- **owner**：F38 owner（T1）；本叶 **未写** F38 `_contract.md`。
- **残余 R-W0b-1**：`cui.undo/1.0.0`（URSL 信封）在 F38 `_contract.md` 也 **0 次**；是否与 1.1.0 同批登记（建议：作为 URSL 侧信封登记，不写入 `cui.control` 方法表）需 F38 owner 与 URSL lead 确认。
- **残余 R-W0b-2**：模块根 `cui_contract.py:11` 仍写 `CONTROL_VERSION = "cui.control/1.0.0"`（与 `cui/constants.py:9` 一致，但**不含** 1.1.0）；需 F38 owner 确认这是 legacy/Track A 面还是需同步，避免「代码两版本、文档一版本」。
- **残余 R-W0b-3**：§14.1 若只追加版本号而不写「1.0.0 六方法不变 + 1.1.0 MINOR」语义，仍可能被判为登记不完整；建议 §11.3 与 §14.1 同批 append。

---

## 三、三值汇总

| 项 | 三值 | 说明 |
|---|---|---|
| W0-a 静态归一记录 | **已完成（执行态）** | C-01~C-04 冲突源 + 归一结论已落本文件 + note append |
| W0-b 登记检查 | **已完成（执行态）** | 结论 = **未登记**；应补位置/条款/证据已给计划 |
| V-URSL-1 | **已批准**（非闭合） | 2026-11-04 人类回灌；G2 未做 |
| H-1~H-6 | **已裁（采用）** | 同上 |
| V-URSL-3 | **已裁 C 混合**（非闭合） | 2026-11-05；传输实现执行态在盘，未接 UI/宿主 |
| F38 `cui.control/1.1.0` 登记 | **未闭合（缺登记）** | 代码在盘、文档 0 次 |
| P1 / P2a / P2b / P2c / P3.2 / P4.1 | **未闭合（执行态完成）** | 不重做 |
| P5 / U2–U12 / URSL 整体 / G2 | **未闭合 / 未开工 / 未同步** | 本叶不宣称闭合 |

---

## 四、残余与接续

1. **主线程 / 人类**：确认本 §1.2 归一规则；若认可，G2 closeout 时以 append 方式在四锚 + `current-note.md` 补「顶部为 P0 快照」；若不认可，回退 `当前不可判定` 并重签。
2. **F38 owner**：按 §2.2 在 `_contract.md` §11.3 + §14.1（或 §20 append）登记 `cui.control/1.1.0`；同时处理 R-W0b-1/2/3。
3. **后续叶**：读 URSL 状态时**不得只看四锚顶部**；以「append-only 执行台账 + 本 brief §1.3 + note append」为准。
4. **本叶未做**：未写 `public/**`、模块3、F38、cherry、`current-note.md`、S5 四锚；未起 dev / 测试 / live / 子代理；未 git。

---

## 五、边界合规与 wall

| 项 | 值 |
|---|---|
| 执行形态 | 静态阅读 + 静态写盘（2 个 URSL 文件）；**无测试 / live / dev / 子进程** |
| 时间墙 | 本任务属静态准备；未触 §4.16 单次 ≤5min 的测试执行上限（无装置运行）；实际 wall ≈ 数分钟（读 5 档 + F38 只读 + 2 次写盘），**<5min** |
| 资源门 | 未起实例，无 RSS/avail 采样需求；未触共享核/桥 |
| 写面 | `.trae/specs/ursl-undo-semantics/ledger/s_d2b_w0_brief.md`（新建）+ `note.md`（append） |
| 未写 | `current-note.md`、`public/**`、产品码、rules、根 `AGENTS.md`、F38/模块3 产品写面 |
