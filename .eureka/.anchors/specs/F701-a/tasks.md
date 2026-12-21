# F701-a · 执行面（tasks.md）

> **锚位**：四锚点之「执行面」（定形 = `spec.md` / 结构 = `topology.md` / 执行 = 本文件 / 证据 = `checklist.md`）。
> **定位**：F701-a 程序伞的**批次 / [P] 组 / 三值状态 / 逐次委派台账 / 双通道测试计划 / 依赖 / 追加批**。读者 = 执行者、主线程。
> **计量纪律**：用**工程点**，不用人类天数。子支线详细任务在 `subs/F701-a-MB|TX|BP|IS/tasks.md`；本文件只做程序级编排。

## 〇、状态标记约定

- 三值：`已闭合` / `未闭合` / `当前不可判定`；批次级另用 `未开始` / `进行中` / `阻塞` / `已完成`。
- 禁止把「未开始」写成「已完成」，把「不可判定」写成「未闭合」。

## 一、任务总览（波次 / 批次）

| 波次 | [P]组 | 成员 | 装置 / 约束 |
|---|---|---|---|
| **W0 规划** | `P0` | 主四锚 + 四子锚 + GN-004 + `[V]` + Homura | 只写 `.eureka/specs/F701-a/**` |
| **W1 并行起步** | `F701a-P-MB-TX-IS` | `MB` / `TX` / `IS-P0`（场景模型 + 旧 facts，不接原生事件） | MB 只读；TX 核契约；IS renderer 测试；资源门 |
| **W2 投影与实现** | `F701a-P-TX-2` / `F701a-P-BP-IS` | `TX` 实现；`BP`（TX 契约后）+ `IS-P1`（label/camera/最小终态） | 核/桥 dev；共享核/桥不重启；协同门 |
| **W3 增量落地** | `F701a-P-BP-2` / `F701a-P-IS-P1` | `BP` 兼容/对账；`IS-P1` 原生 terminal + N SLO + 回归 | renderer-browser / dev；F40 |
| **W4 合流** | `F701a-P-INT` | `INT` | dev + 桥 + 核；对账 |
| **W5 后置** | `F701a-P-TAIL` | `TAIL`（F34 R14 二次验收） | F34 支线；主线程提醒 |
| **RPT 验收与汇报**（INT 产出约束；**非新增程序点/波次**，按 `spec.md §19` S-1） | `F701a-P-VERIFY` / `F701a-P-REPORT` | `VERIFY`（矩阵/对账/自证审计）、`REPORT`（manifest/报告/裁决材料） | 只读证据 + `test_reports/f701a/final/**`；F40；不新增子支线；不新增第八点 |

**分配核对**：程序级 7 点（P0/MB/TX/BP/IS/INT/TAIL）与 `topology.md §三` 一致；`VERIFY/REPORT` 是 **INT 的产出约束（RPT，`spec.md §19` S-1）**，**不进入点级矩阵**、不新增第八点。子支线内部点见各自 `tasks.md`。
**叶点计数断言（不得漂移）**：MB 5 + TX 7 + BP 8 + IS 7 = **27**；`MB-CP0` 是前置检查点，不是叶点；VERIFY/REPORT 为程序级任务，**不计入 27 叶**、不新增子支线。


## 二、工作包任务清单（逐点勾选）

### W0 规划

- [ ] **`P0-1`**：主四锚落盘（`spec/topology/tasks/checklist/note`）　判据 `FC0`　回退：保留 F701 核 spec 与 F34 现状
- [ ] **`P0-2`**：四子支线 `spec/checklist/tasks` 落盘（`MB/TX/BP/IS`）　判据 `FC0`
- [ ] **`P0-3`**：Kongming 自检 A–F + 提交 GN-004　判据 `FC0`；无 HARD 后交人类
- [ ] **`P0-4`**：人类 `[V]` + Homura 固定　判据 `FC0`；固定完成前不得进入执行

### W1 并行起步

- [ ] **`MB`**：N 扫描 + Profiler + 桥探针 + SLO 基线　依赖 `P0`　判据 `FC1`　回退：只读现状
- [ ] **`TX`**：终止事务 schema/状态机契约　依赖 `P0`　判据 `FC2`　回退：TX 契约冻结前接口草案
- [ ] **`IS-P0`**：场景对象模型 + 旧 terminal facts 基线（IS-1/2/3；**设计/测试桩，不含产品码**）　依赖 `P0`；`MB` 基线为**非阻断输入**　判据 `FC4`　回退：IS 场景模型 P0

### W2 投影与实现

- [ ] **`TX`**：durable terminal / confirmedAt / scope/cascade / replay / fencing 实现　依赖 `TX` 契约　判据 `FC2`
- [ ] **`BP`**：`/state` + terminal 字段 + SSE replay + message after_seq + active set + 兼容测试　依赖 `TX` 契约　判据 `FC3`
- [ ] **`IS-P1`**：label/camera + 最小终态 overlay（IS-4/5）　依赖 `TX`/`BP` 接口；`MB` 为非阻断输入　判据 `FC4`　回退：IS 场景模型 P0

### W3 增量落地

- [ ] **`IS-P1`**：原生 terminal 接入 + N 档位 SLO + 无回归（IS-6/7）　依赖 `BP` 原生投影　判据 `FC4`
- [ ] **`BP`**：兼容/原生双视图对账 + 侧门/AEP 契约裁决落账　依赖 `TX` + `[V]`　判据 `FC3`

### W4 合流

- [ ] **`INT`**：terminal event 核→桥→UI 贯通 + 兼容不破 + 无第二真相 + 对账　依赖 MB/TX/BP/IS　判据 `FC5`
- [ ] **`G2`**：主线程 closeout，更新 `current-note.md` 七字段（F701-a 不是当前全局唯一支线时写 G2=N/A + 理由）　判据 `FC5`

### W5 后置

- [ ] **`TAIL`**：F701-a 语义闭合后，显式提醒主线程“下一步是 F34 R14”；归档 R14 四锚版本/A-B-C-D 归属表 + 跨支线协同记录 + 二次验收　依赖 `INT` + F34 R14　判据 `FC6`

### RPT 验收与汇报（程序级任务；INT 产出约束；不新增子支线/程序点）

> 定位：按 `spec.md §19` S-1，报告/验收节点是 **INT 的产出约束（RPT）**，不新增第八程序点、不改 W0–W5 与 MIS；若人类要求独立节点，须 `[V]`。

- [ ] **`VERIFY-1`**：按主 `checklist.md §十` 逐行取证与复算，产出 `test_reports/f701a/final/verification_matrix.json` + `test_reports/f701a/final/verification/recompute_all.py`（复算入口 owner）　依赖 FC0–FC4 证据 + **CP4 + U-02 登记**（R14 可未跑；CP5b PASS 才要求 CP5）　判据 `CP5b`
- [ ] **`VERIFY-2`**：跨子支线对账——接口三表 diff、意图差异登记、局部最优红旗、未归因差异（`unattributed.json`）　依赖 TX/BP/IS 证据　判据 `CP5b`
- [ ] **`VERIFY-3`**：自证协议审计——producer≠verifier 表逐行核、红先证/器械自检抽查、GN-004 输入完整性　依赖 `VERIFY-1/2`　判据 `CP5b`
- [ ] **`VERIFY-4`**：未证明项登记（`unresolved_register.md`）+ 冲突升级清单（`decision_register.md` 条目）　依赖 `VERIFY-1/2/3`　判据 `CP5b`
- [ ] **`REPORT-1`**：生成 `evidence_manifest.json`（sha256 + 复算命令 + 状态 + 非生产者证据），跑 `verify_manifest.py` 至 `mismatch=0`　依赖 `VERIFY-1..4`　判据 `CP5b`
- [ ] **`REPORT-2`**：生成 `F701-a_FINAL_REPORT.md`（13 章骨架；主张表只引用 manifest key）　依赖 `REPORT-1`　判据 `CP5b`
- [ ] **`REPORT-3`**：生成 `F701-a_FINAL_REPORT.html`（同源数据；图表可复算；不新增数字）　依赖 `REPORT-2`　判据 `CP5b`
- [ ] **`REPORT-4`**：`decision_register.md` + Q1–Q10 答案 + 「不能说什么」自检 + `reproduce/` 10 分钟复算包　依赖 `REPORT-2`　判据 `CP5b`
- [ ] **`REPORT-5`**：提交人类 `[V]` 材料（**不宣称闭合**）；人类裁决后按 `CP6` 判定全局状态　依赖 `REPORT-1..4` + GN-004　判据 `CP6`


> 勾选至多表示**动作完成**；**闭合须证据**（见 `checklist.md`）。

## 三、[P] 并行合法性依据（可复算）

> **组名命名空间**：主程序组统一 `F701a-P-*`；子支线内部组仍为 `P-<sub>-*`。主↔子组不共享裸名，避免 `P-BP-2`/`P-TX-2` 派错包。

| 组 | 依据 |
|---|---|
| `F701a-P-MB-TX-IS` | MB 只读写面不交；TX 写核契约；IS-P0 写 UI/场景模型；三者文件级隔离；MB 虚线基线不阻断；装置可调度 → 逐对复算通过 |
| `F701a-P-TX-2` | TX 实现与 BP/IS 文件级隔离；依赖 TX-1 契约已完成 → 可并行 |
| `F701a-P-BP-IS` | TX 契约冻结后，BP 写桥/U0；IS-P1 写 UI；文件级隔离；共享 terminal 接口已入表 → 调度边 |
| `F701a-P-BP-2` | BP 兼容/对账与 IS-P1 原生终端文件级隔离；共享接口 → 调度边 |
| `F701a-P-IS-P1` | IS-P1 与 BP 文件级隔离；共享原生事件接口；不共享同一文件 → 调度边 |
| `F701a-P-INT` | 四子支线内部闭合后合流；串行门 |
| `F701a-P-VERIFY` | `VERIFY-1/2` 可并行（矩阵取证 vs 跨线对账，均为只读）；`VERIFY-3/4` 依赖前两者 |
| `F701a-P-REPORT` | `REPORT-1` 完成前不启 `REPORT-2/3/4`；`REPORT-2` 后 `REPORT-3/4` 可并行；`REPORT-5` 串行末位 |


## 四、逐次委派台账（逐次委派一行，字段不可删减）

> `actual agent id` 未启动时保持「待回填（启动后填入真实拉起 ID）」；禁止填状态描述。主线程内联执行注明「主线程（非 subagent）」。禁止编造 ID。
> **叶级 brief 门**：四个子支线共 27 个叶点；W1 派发前须按 rules-7-a §八 补齐七项 brief（角色/边界、交付物、消费者、验收、回退、拓扑依赖、成本窗口）；未补齐不得 dispatch。
> **门的具体判据（缺一即派发无效）**：① 七项齐；② 写面白名单 + 禁止面；③ `time_wall`（case/片/stall/资源阈值/清理/证据落点）；④ FC 判据可机判；⑤ 第二落点；⑥ 回退锚点；⑦ 消费者字段清单。
> **27 叶分配**：`MB` 5（MB-1..5）/ `TX` 7（TX-1..7）/ `BP` 8（BP-1..8）/ `IS` 7（IS-1..7）。**brief 现状**：MB 已具七项 brief（`subs/F701-a-MB/spec.md §3.6`）；TX/BP/IS 现有 `tasks.md` 只有工作包/判据/写面，**七项 brief 须在 W1 派发前由各子支线 lead 按 MB §3.6 同一模板补齐**（含 `time_wall`），缺一不得 dispatch。


| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| `P0` | `P0` | 主线程（非 subagent） | 四锚/子锚/GN-004/[V]/Homura | `topology §八` | `.eureka/specs/F701-a/**` | `note.md` | 保留 F701/F34 现状 | 主线程（非 subagent） | 未开始 |
| `PL` | `P0` | general | 程序中层：契约/调度/残差/合流 | `topology §七` | `note.md` / 集成记录 | `checklist.md` | 回退到主线程直管 | 待回填 | 未开始 |
| `MB` | `F701a-P-MB-TX-IS` | general | 薄测量基线 | `topology §八 MB` | `test_reports/f701a/mb/**` | `subs/F701-a-MB/tasks.md` + `subs/F701-a-MB/checklist.md` | 只读现状 | 待回填 | 未开始 |
| `TX` | `F701a-P-MB-TX-IS` / `F701a-P-TX-2` | general | 终止事务契约/实现 | `topology §八 TX` | `test_reports/f701a/tx/**` | `subs/F701-a-TX/tasks.md` + `subs/F701-a-TX/checklist.md` | TX 契约前草案 | 待回填 | 未开始 |
| `BP` | `F701a-P-BP-IS` / `F701a-P-BP-2` | general | 桥语义投影 | `topology §八 BP` | `test_reports/f701a/bp/**` | `subs/F701-a-BP/tasks.md` + `subs/F701-a-BP/checklist.md` | 兼容模式 | 待回填 | 未开始 |
| `IS` | `F701a-P-MB-TX-IS` / `F701a-P-BP-IS` / `F701a-P-IS-P1` | general | 增量场景 | `topology §八 IS` | `test_reports/f701a/is/**` | `subs/F701-a-IS/tasks.md` + `subs/F701-a-IS/checklist.md` | IS 场景 P0 | 待回填 | 未开始 |
| `INT` | `F701a-P-INT` | general / 主线程 | 合流验收 | `topology §八 INT` | `test_reports/f701a/integration/**` | `checklist.md` | 四子支线最后闭合态 | 待回填 | 未开始 |
| `TAIL` | `F701a-P-TAIL` | 主线程 + F34 | R14 二次验收 | `topology §八 TAIL` | `test_reports/f34/r14/**` | `note.md` | 全局 `当前不可判定` | 主线程（非 subagent） | 未开始 |
| `VERIFY` | `F701a-P-VERIFY` | general（独立核验叶）/ PL | 最终验收矩阵 + 跨线对账 + 自证审计 + 未证明项 | 主 `checklist.md §十–§十五` | `test_reports/f701a/final/verification_matrix.json`、`unattributed.json`、`unresolved_register.md` | `checklist.md` | 回退到 CP4 最后已知闭合态；不改判据 | 待回填 | 未开始 |
| `REPORT` | `F701a-P-REPORT` | 主线程 + PL（`general` 可代笔但不得自审） | manifest + 最终报告 + 裁决材料 | 主 `checklist.md §十一–§十二` | `test_reports/f701a/final/**` | `checklist.md` / `note.md` | 重生成新 `run_id`，旧版保留 | 主线程（非 subagent） | 未开始 |


## 五、任务依赖

- **外部**：F701 核 spec；F34 R13.5c/R10 数据；F34 R14（后置）。
- **内部严格链**：`P0 → MB/TX/IS-P0`；`TX 契约 → BP`；`TX/BP 接口 → IS-P1 原生终态`；`四子支线 → INT → TAIL`。
- **验收链（新增，不改上链）**：`CP4 → VERIFY-1/2 → VERIFY-3 → VERIFY-4 → REPORT-1 → REPORT-2 → REPORT-3/4 → REPORT-5 → CP5b`；`CP5（R14）→ CP5b`；`CP5b + 人类 [V] → CP6`。
- **门**：`V1–V5`；桥事件契约/侧门/AEP 暴露按 `[V]`；R14 尾巴按 `TAIL`；阈值按 `V4`；最终签收按 `CP6`。
- **三段交接**：由 `spec.md §十` + `note.md` 承载。


## 六、双通道测试计划（缺通道 B = 计划不完整，不得执行）

| 工作包 / 波次 | 通道 A（过饱和机械化） | 通道 B（提示词注入 → 端到端行为链 → 逐环机判） | 证据落点 |
|---|---|---|---|
| `MB` | N 扫描脚本；Profiler；桥只读探针；SLO 统计；红先证 | 终止提示词注入 → terminal frame → UI；抓 trace/长任务；逐环机判 | `test_reports/f701a/mb/**` |
| `TX` | 契约测试；exactly-once；无 post-terminal；replay/fencing；红先证 | 长任务中终止 → durable terminal → confirmedAt；核/桥/DB 对账 | `test_reports/f701a/tx/**` |
| `BP` | 兼容契约测试；`/state`/terminal/replay/after_seq；字段不丢；红先证 | 旧/新核 A/B；终止 + 断流重连；compat/native 对账 | `test_reports/f701a/bp/**` |
| `IS` | renderer-browser；对象模型单测；N 扫描；状态-only 差分；红先证 | 终止提示词注入 → 最小终态 → 场景增量；FPS/long task/commit；逐环机判 | `test_reports/f701a/is/**` |
| `INT` | 集成契约；无第二真相对账；兼容回归 | 终止端到端 → 核/桥/UI 对账；旧消费者不破 | `test_reports/f701a/integration/**` |
| `TAIL` | R14 结果解析；对照表 | R14 原流程；F701-a 二次验收 | `test_reports/f34/r14/**` |
| `VERIFY` | 矩阵复算脚本；manifest 自校验；接口三表 diff；producer≠verifier 抽查 | 端到端重放抽检（TX exactly-once + IS N SLO）；三方对账逐环机判 | `test_reports/f701a/final/verification/**` |
| `REPORT` | 报告生成脚本（数字只从 manifest 取）；「不能说什么」静态检查 | 人类按 10 分钟路径实跑复算包 | `test_reports/f701a/final/**`、`final/reproduce/**` |


**红线**：器械自检；红先证两跑制；行为系统必须走提示词注入范式；无装置窗口如实 `当前不可判定`。

## 七、追加批（append-only）

| 批次 | 内容 | 前置门 | 产物 / 证据 |
|---|---|---|---|
| `ADD-R14` | F701-a 语义完成后，F34 R14 二次验收尾巴 | FC5 + F34 R14 | `test_reports/f34/r14/**` + 二次验收记录 |
| `ADD-VERIFY` | 最终验收矩阵取证、跨线对账、自证审计、未证明项登记 | CP4 全过（R14 可未跑，但需标 `U-02`） | `test_reports/f701a/final/verification/**` |
| `ADD-REPORT` | manifest + 最终报告 + 裁决材料 + 10 分钟复算包 | `ADD-VERIFY` + CP5 | `test_reports/f701a/final/**` |

## 八、报告与验收契约（owner / 消费者 / 回退 / 证据落点）

| 项 | 规定 |
|---|---|
| **owner** | `VERIFY` = PL 或独立核验叶（**不得由被测子支线自审**）；`REPORT` = 主线程（可请 `general` 代笔，但代笔者不得作为独立核验者） |
| **消费者** | 人类（Q1–Q10 答案 + `decision_register`）、GN-004（报告 + manifest + 未证明项）、后续支线（接口 diff + 残余风险） |
| **回退** | 报告/manifest 出错 → 生成新 `run_id` 重产，旧版**保留不删**；矩阵取证失败 → 回退到 CP4 最后已知闭合态，**不得改判据凑绿** |
| **证据落点** | 主：`test_reports/f701a/final/{F701-a_FINAL_REPORT.md,html, evidence_manifest.json, decision_register.md, verification_matrix.json, unresolved_register.md, reproduce/}`；第二：`checklist.md` §十一–§十五 |
| **生成顺序** | `VERIFY-1/2 → 3 → 4 → REPORT-1 → 2 → 3/4 → 5`；顺序颠倒 = 报告无效 |
| **硬约束** | 报告数字只能引用 manifest key；`status=PASS` 必须有非生产者证据；`unresolved_register` 非空时报告 0 章必须给数量 |
| **禁止** | ① 用子支线自测结论直接写 FC PASS；② 把 `UNDECIDABLE` 写「基本可用」；③ 无 R14 写「全局闭合」；④ 手改 manifest；⑤ 删除旧证据/旧报告 |

## 九、交接（三段，强制）

- **(1) 工程过程**：已建立 F701-a 主四锚 + 四子锚；已定 W0–W5 波次与 F701a-P-MB-TX-IS/F701a-P-TX-2/F701a-P-BP-IS/F701a-P-BP-2/F701a-P-IS-P1/F701a-P-INT/F701a-P-TAIL 组；已补 RPT（VERIFY/REPORT，INT 产出约束）、F701a-P-VERIFY/F701a-P-REPORT、27 叶计数断言、报告与验收契约。
- **(2) 交接状态**：F701-a T5 警示放行（HARD 0）；CP0 `已闭合`；人类 `[V]` 已过；待 Homura 固定（CP0b）· 三值 = `未闭合（[V] 已过；待 Homura）`；W1 未启动；RPT 未开始。
- **(3) 最终结果**：任务编排成立（v1.1）；未闭合项 = `[V]`/Homura、W1 叶级 brief、子支线闭合、契约裁决、最终报告包、R14 尾巴。

## 十、变更区（append-only）

> v1.3（2026-11-15）：五路增强整合；主程序组加 `F701a-` 命名空间；RPT/VERIFY/REPORT 程序级任务；VERIFY 门=CP4+U-02，CP5b PASS 门=CP5；MB-CP0 不计 27 叶；CP0 重新打开待 T3。
> v1.4（2026-11-21）：追加 §十一「R17 现状对齐追加批」——`ADD-R17-01..07` 刺探计划（**只规划不执行**）+ `H-UI-1..4` 人类裁决项；不改 W0–W5 / MIS / 27 叶 / R14 尾巴 / FC0–FC6 / 三值。
> v1.5（2026-11-21）：追加 §十二「人类裁决落账与现场还原计划（P0–P6）」——`H-UI-1..4` 裁决落账（B/D/C/A）+ W1 只读事实核查（已启动/部分执行/未闭合）+ P0–P6 只规划不执行 + 修复顺序/红线 + `H-UI-5..7` 待裁；不改 W0–W5 / MIS / 27 叶 / R14 尾巴 / FC0–FC6 / 三值。
> v1.6（2026-11-21）：追加 §12.6「H-UI-5/6/7 裁决落账与 P0/P5/W1 任务化」——`H-UI-5`=接受 W1 事实核查结论（已启动/部分执行/未闭合）；`H-UI-6`=P0 同 run 双路径 `real_pointer`/`dom_click` 独立字段分标签、报告分列、PASS 必注路径、不混算；`H-UI-7`=P5 child-stop 直接以 `D_total<300ms` 为门（n≥21；不得用 root-stop；不得降门，与 H-UI-4 分层不互替）；append-only，不改 §12.1–§12.5 旧行与 W0–W5 / MIS / 27 叶 / R14 尾巴 / FC0–FC6 / 三值。
> v1.7（2026-11-21）：追加 §12.7「最终确认（编号与分层）」——**编号保留 §12.6、不重排**；**P5 门槛 = `D_total<300ms`（n≥21，child-stop 历史流程）生效**；**P6 产品性能暂缓（H-UI-4）**；**root-stop 不入 P5**；不改 H-UI-5/6/7 原语义；append-only，不改 §12.1–§12.6 旧行与 W0–W5 / MIS / 27 叶 / R14 尾巴 / FC0–FC6 / 三值。
> v1.8（2026-11-22）：追加 §十三「最终 E2E / MDLT / P5 结果落账」——P5 KPI 门 PASS（n=21、D p50 207.3 / p95 258.6、identity 21/21、root-stop=0）；A–F/F6 7/7 PASS（A 四步/P0、B 面板开 +12.6ms、C ownRect 非 0、D 核/桥 200、E adopt 200、F 3/3、F6 6/6）；`ADD-R17-01..06` 结果落账、`ADD-R17-07`（P6）仍暂缓；工具调度（`tool.call` 先写 / 无固定上限 / 6·8 并行全落账）；renderer 开关与术语区分（frame inline vs defer-block）；GN-004 `PASS_WITH_CAUTION`（SOFT-A/B）；append-only，不改 §一–§十二 旧行与 W0–W5 / MIS / 27 叶 / R14 尾巴 / FC0–FC6 / 三值；**不关闭 F701-a**。
> v1.9（2026-11-23）：追加 §十四「R17-RERUN-V4 V16 结果与 P5 对照落账」——**R17 root-stop V16 = PASS**（valid_n 21/23、D p50 1179.6 / p95 1357.7、identity 21/21=0.0ms〔instrument_consistency〕、max_node 全 10、真实指针 23/23、KPI DOM click=0、valid 全 `interrupted`、kernel dropout=0、10048/SHARD_DOWN 本 run 0 新增、wall 1482.9s/3600）；失败 `dom_flip_missing`×2 + `natural_completion=0`；**P5 canonical 不变**（child-stop p50 207.3 / p95 258.6），root/child 5.69×/5.25× 属 scope 差、**不判 P5 回归**，C2 `cannot_compare`（same-stack n=0）、C3 `no_data`；运行时 `event_port._get`→keepalive（WinError 10048 + 246 孤儿 shard）；CMP8 21/21 一致、case_id 交集 0；环境已清场；append-only，不改 §一–§十三 旧行与 W0–W5 / MIS / 27 叶 / R14 尾巴 / FC0–FC6 / 三值；**不关闭 F701-a**。
> v2.0（2026-11-24）：追加 §十五「program-level 闭合」——状态`已闭合（program-level, human directive 2026-11-24）`；accepted residual A1–A8（W1 / TX / BP / IS / R14 尾巴 / ledger 52·25 / child p95 尾部 / P6）；append-only，不改 §一–§十四 旧行与 W0–W5 / MIS / 27 叶 / R14 尾巴 / FC0–FC6；**不宣称技术全绿**。

## 十一、R17 现状对齐追加批（append-only；2026-11-21；只规划不执行）

> **定位**：按人类 2026-11-21 指令追加的 `ADD-R17-01..07` 刺探计划与 `H-UI-1..4` 裁决项。本批**未执行**（无 `actual agent id`，全部 `未开始`）；不新增波次、不改 W0–W5 / MIS / 27 叶 / R14 尾巴 / FC0–FC6 / 三值。
> **只读来源**：`test_reports/r17_ui_falsify/{REPORT.md,MATRIX.json}`、`test_reports/r17_historical/REPORT.md`、`test_reports/r17_clean2/REPORT.md`、`test_reports/r17_notify/REPORT.md`、`current-note.md`、`.trae/specs/r16_6-dtotal-ddom-causal/spec.md`。

### 11.1 口径前提（执行前必读；缺一即不得开工）

1. **F701-a 仍 `未闭合`**；本批只做**刺探 / 修前取证**，任何结果不得写成 F701-a 闭合或产品端到端有效。
2. **root-stop ≠ child-stop**：root-stop 的 `D_total` 1002 / 1016 **不可**用于历史 child-stop 验收；历史 child-stop 口径 = 集群树四步（节点→terminate→modal→confirm），`t_decide = confirm`。
3. **`D_total` 不能当产品结论**：R17 本轮为诊断级（`recipe_unknown` / `gate=warn`）；clean2 `n=9`、notify `n=1`，均 `<21`；`<300ms` 均未达。
4. **MDLT 手法**：真实指针 `Input.dispatchMouseEvent` 为主路径；DOM `.click()` 仅对照（可点 0×0 锚点、绕过命中检验；`SVGElement.click()` 不存在）。
5. **口径校正**：`36.0ms` = `D_DOM`（R13.5c），**不是** `D_total`；R13.5c `D_total = 352.1`（`r16_6-dtotal-ddom-causal/spec.md:25`）。
6. **busy 窗**：终止目标必须在点击时为 busy（`busy_at_click=true`），否则 `UNDECIDABLE`（不是 PASS/FAIL）。

### 11.2 ADD-R17 计划（只规划，不执行）

| ID | 目标 | 手法 / 判据 | 样本 | 证据落点（拟） | 前置门 / 回退 |
|---|---|---|---|---|---|
| `ADD-R17-01` | **MDLT 手法冻结** | 真实指针 `Input.dispatchMouseEvent` 主路径；busy child 必须存在；四步逐项可见（节点→terminate→modal→confirm）；`t_decide=confirm`；DOM click 仅对照；**至少 3 案红先证**（先证「DOM click 成功而真实指针失败」可被捕获 = 判据能红） | ≥3 案 + 3 反事实 RED | `test_reports/r17_add_r17_01/**` | 前置=§11.1 全过；回退=保留现有 DOM click 记录为对照，不采信为 PASS。**禁止 root-stop 作为历史 KPI** |
| `ADD-R17-02` | **普通 UI 停止控** | 3 案真实指针 + DOM 对照；判定失败归属：命中 / 坐标 / 按钮 / 产品；记录 click→terminal Δ、`pointer_trusted_n`、`abort_evidence.real_pointer_abort` | ≥3 valid | `test_reports/r17_add_r17_02/**` | 前置=栈 ready + provider 绑定；回退=`BLOCKED(infra)`，不得降门 |
| `ADD-R17-03` | **集群树 hit-area / 详情** | 修 `[data-cluster-node]` 0×0 anchor；验证真实指针命中 anchor 本身、modal 打开、confirm 生效；四步全 true；confirm→kernel `interrupted` | ≥3 案 | `test_reports/r17_add_r17_03/**` | 前置=ADD-R17-01 手法冻结；回退=恢复旧 hit-area，登记为 `current_undecidable` |
| `ADD-R17-04` | **root 读取失败** | 复现「核会话生命周期 / 核重启 → 主进程 GetHistory 502」；**四层记录**：kernel / bridge / agents.db / UI；区分「映射指针空（投影滞后）」与「UI 空态」 | ≥3 案（含核存活 / 核重启各侧） | `test_reports/r17_add_r17_04/**` | 前置=隔离核可受控重启（人类授权）；回退=只读复现，不改产品 |
| `ADD-R17-05` | **桥 state 适配** | 同 child：核 `/session/:id/state` 200 与桥 `/api/session/:id/state` 503；核重启后核 / 桥 404；判定桥路由 / 语义投影 / 生命周期 | ≥3 案 | `test_reports/r17_add_r17_05/**` | 前置=同 ADD-R17-04；回退=保留 503 证据，不改桥 |
| `ADD-R17-06` | **历史 child-stop n≥21** | 同栈同树**串行**；四步后 `confirm` → 目标终态 DOM；`D_total`；**不混 root-stop**；正式案须先注册 recipe（`r17_dtotal_child_stop`）否则标诊断级 | n≥21 valid | `test_reports/r17_add_r17_06/**` | 前置=隔离核 `EUREKA_LEASE_TTL_MS=180000` + busy 窗稳定；回退=`BLOCKED(n<21)`，不得外推 |
| `ADD-R17-07` | **R17 性能优化恢复** | **仅在全链稳定后**启动：桥/核 200、root 读取 ok、真实指针停止可靠、child-stop n≥21；先指标可信，再谈 `<300ms` | 按 n≥21 基线 | `test_reports/r17_add_r17_07/**` | 前置=ADD-R17-01..06 的全链稳定证据；回退=继续诊断级，不重定 KPI |

### 11.3 `H-UI` 人类裁决项（选择题，不填空）

| ID | 问题 | 选项（单选） | 影响 |
|---|---|---|---|
| `H-UI-1` | 真实指针是否为唯一主路径？ | A 唯一主路径（DOM click 仅对照）/ B 双路径均可 / C 其他（说明） | 决定 ADD-R17-01 判据是否把 DOM click 排除出 PASS |
| `H-UI-2` | 集群树 root 读取失败是否归核 / 桥？ | A 归核会话生命周期 + 主进程 GetHistory / B 归桥 / C 归 UI / D 当前不可判定 | 决定 ADD-R17-04 的修复责任面 |
| `H-UI-3` | child-stop 与 session-stop 哪个是验收语义？ | A child-stop / B session-stop（root-stop）/ C 两者分列不同 KPI / D 其他（说明） | 决定 ADD-R17-06 的验收口径与历史数据能否复用 |
| `H-UI-4` | 是否暂缓 R17 性能直到端到端恢复？ | A 暂缓 / B 并行但标注诊断级 / C 继续 | 决定 ADD-R17-07 的启动时机 |

### 11.4 执行状态与三值

- 全部 `ADD-R17-01..07` = **`未开始`**；`actual agent id` = **待回填（启动后填入真实拉起 ID）**；`H-UI-1..4` = **待人类裁决**。
- F701-a 三值 = **`未闭合`**（不变）；本批不进入 W0–W5 波次表、不计入 27 叶、不改 R14 尾巴。
- 红线：不得以降低 gate、伪造样本、改历史数据、把 root-stop 当 child-stop 为代价换取 PASS。

### 11.5 写面与回滚

- 本次仅追加 `tasks.md §十一` + §十 一行变更记录；同批 `note.md §十三` 与 `FIXED.json` gen3 同步。
- **未改**：`spec.md` / `topology.md` / `checklist.md` / 四个子支线文件 / `public/**` / `modules/**` / 产品代码 / `current-note.md`。
- 回滚：`test_reports/f701a/review/r17_status_align_20261121/before/{note.md,tasks.md,FIXED.json}`。

## 十二、人类裁决落账与现场还原计划（append-only；2026-11-21；只规划不执行）

> **定位**：按人类 2026-11-21 最终裁决追加的可执行计划。与 `note.md §十四` **同批**：note 承载证据与原文语义，本节承载可执行行 / 判据 / 证据落点。本节**未执行**（全部 `未开始`，无 `actual agent id`）；不新增波次、不改 W0–W5 / MIS / 27 叶 / R14 尾巴 / FC0–FC6 / 三值；**不将 F701-a 标为闭合**。
> **纪律**：先布探针后判定；红归因锚三件套（缺陷栈 / 日志行 / 状态快照）；**不得把探测候选写成结论**。

### 12.1 A. 裁决落账（任务化口径）

| ID | 决策 | 口径（执行时照此） | 对本批任务的影响 |
|---|---|---|---|
| `H-UI-1` | **B 双路径**（真实指针 + DOM） | 两条都跑；**分列 / 分标签，不混合**；真实指针 = 用户路径，DOM click = 程序化对照 / 补充；**任何 PASS 必须注明路径** | `ADD-R17-01` / `ADD-R17-02` / `ADD-R17-03` 输出双路径分列；DOM click 不得单独构成 PASS；不得用 0×0 锚点绕过命中检验 |
| `H-UI-2` | **D 暂不归因**（evidence-first） | root 读取失败归因 = `当前不可判定`；由 `ADD-R17-04` 刺探后定；**不得**写核 / 桥 / UI 任一已定 | `ADD-R17-04` 只取证后归因；`ADD-R17-05` 只记录 200/503/404 事实，不作跨层责任裁决 |
| `H-UI-3` | **C child-stop 为 KPI** | child-stop = 节点→terminate→modal→confirm（`t_decide=confirm`）；session-stop 另列，不混 | `ADD-R17-06` 以 child-stop 为验收；`ADD-R17-07` 不得挪用 root-stop 数据 |
| `H-UI-4` | **A 暂缓性能** | 先修端到端链；全链稳定后才恢复；`<300ms` 仅在全链可信后谈 | `ADD-R17-07` 前置 = P0–P5 全链稳定证据；链未恢复前不得以 root-stop 1002/1016 判产品 |
| `W1 核查` | **已启动 / 部分执行 / 未闭合** | 固定副本“W1 未启动” = 冻结期（gen2）快照滞后，不是事实；旧句保留，不按偏好重写历史 | 本批不得声称 W1 完成；F701-a closeout input = `STILL_NOT_ELIGIBLE`（ledger 52 项 / blocking 25 / R14 无合规成功 campaign） |

> **W1 只读证据**（详见 note §14.1.5）：`current-note.md` 2026-11-15（`F701-a-PL=ses_e21f131a1ffekz9xVa5z8pNjWm`，MB/TX-1/IS-P0 起步）+ 2026-11-17（TX-3/4A/5/6/7、BP-2/3/7/8 完成未闭合）；`test_reports/f701a/**` 11-16~11-17 产物（8080 文件）；`F701A_RESIDUAL_LEDGER.json`（total 52 / blocking 25 / `STILL_NOT_ELIGIBLE`）；源 `tasks.md` §11.32–§11.35 波次台账。
> **口径优先（H-UI-2）**：§11.2 `ADD-R17-04` 行中「复现『核会话生命周期 / 核重启 → 主进程 GetHistory 502』」为**裁决前的假设表述**；按 H-UI-2 以本节为准——**只取证、不预设归因**（旧行保留不改写）。

### 12.2 B. P0–P6 执行计划（只规划，不执行）

| 阶段 | 目标 | 路径要求 | 判据 | 样本 | 前置门 / 回退 | 证据落点（拟） | 状态 |
|---|---|---|---|---|---|---|---|
| **P0** | 手法冻结 + 基线现场 | 真实指针 + DOM **分列** | busy child（`busy_at_click=true`）；四步 UI 证据逐项可见；`t_decide=confirm`；**双路径各 3 案红先证** | 各 ≥3 + 3 RED | 栈 ready + provider 绑定；回退=`BLOCKED(infra)` | `test_reports/r17_add_r17_01/**` | `未开始` |
| **P1** | root 读取失败（只取证） | 只读探针 | **四层**：核会话生命周期 / 核重启 / 主进程 GetHistory / 桥 state；区分映射指针空与 UI 空态；先证后归因 | 各侧 ≥3 | 隔离核可受控重启（人类授权）；回退=只读复现，不改产品；不预设结论 | `test_reports/r17_add_r17_04/**` | `未开始` |
| **P2** | 桥 state 适配 | 只读 + 对照 | 三案：核 `/state`=200 / 桥 `/api/session/:id/state`=503 / 核重启后核·桥=404 | ≥3 | 同 P1；回退=保留证据不改桥 | `test_reports/r17_add_r17_05/**` | `未开始` |
| **P3** | 集群树 | 真实指针 + DOM 对照 | 修 `[data-cluster-node]` ownRect `0×0`；详情 / terminate / modal / confirm；四步全 true；confirm→kernel `interrupted` | ≥3 | P0 手法冻结；回退=恢复旧 hit-area → `current_undecidable` | `test_reports/r17_add_r17_03/**` | `未开始` |
| **P4** | 普通 UI 停止 | 真实指针 + DOM 对照 | 3 案真实指针停止；click→terminal Δ / `pointer_trusted_n` / `abort_evidence.real_pointer_abort` | 3 | P0；回退=`BLOCKED(infra)` | `test_reports/r17_add_r17_02/**` | `未开始` |
| **P5** | 历史 child-stop | 真实指针（主）+ DOM（对照） | 同栈同树**串行**；confirm → 目标终态 DOM；`D_total`；**child-stop 为 KPI**；不混 root-stop | **n≥21 valid** | P0/P3 通过 + `EUREKA_LEASE_TTL_MS=180000` + busy 窗稳定；回退=`BLOCKED(n<21)` | `test_reports/r17_add_r17_06/**` | `未开始` |
| **P6** | R17 性能恢复 | 按 P5 基线 | 全链稳定后启动；先指标可信，再谈 `<300ms` | 按 n≥21 基线 | P0–P5 全链稳定证据；回退=继续诊断级 | `test_reports/r17_add_r17_07/**` | `未开始` |

### 12.3 C. 修复顺序与红线

- **顺序**：桥 / 核 / root（先证后修）→ 集群树 hit-area → 普通 UI → MDLT 双路径 → child-stop n≥21 → 性能。
- **红线（任一即不得合流 / 不得采信）**：① 不降 gate；② 不伪造样本；③ 不改历史数据；④ 不把 root-stop 当 child-stop；⑤ 不混合真实指针 / DOM 路径；⑥ 不预判 root 归因。

### 12.4 D. 人类待裁（新增 3 项；无必要不扩项）

| ID | 问题 | 选项（单选） | 影响 |
|---|---|---|---|
| `H-UI-5` | W1 只读事实核查结论是否接受？ | A 接受（已启动/部分执行/未闭合；旧“未启动”=滞后）/ B 不接受（说明需补证项）/ C 暂缓（`当前不可判定`） | 固定副本状态口径 |
| `H-UI-6` | P0 双路径是否允许同一 run 并列出报告？ | A 允许同 run 并列、分标签 / B 分两次独立 run / C 其他（说明） | P0 证据目录与判据组织 |
| `H-UI-7` | P5 child-stop 验收门槛如何定？ | A 直接以 `D_total<300ms` 为门 / B 先建 n≥21 基线再请示定门 | P5 是否在基线前有硬门 |

### 12.5 E. 写面与回滚

- 本次仅追加 `tasks.md §十二` + §十 一行变更记录；同批 `note.md §十四` 与 `FIXED.json` gen4 同步。
- **未改**：`spec.md` / `topology.md` / `checklist.md` / 四个子支线文件 / `public/**` / `modules/**` / 产品代码 / `current-note.md`。
- 回滚：`test_reports/f701a/review/r17_human_ruling_20261121/before/{note.md,tasks.md,FIXED.json}`。
- **校验**：`anchor_validate`（模块13）写入后运行；`block` 级即回滚 / 隔离；`warn` 级显式标注；输出 `test_reports/f701a/review/r17_human_ruling_20261121/anchor_validate.json`。

### 12.6 H-UI-5/6/7 裁决落账与 P0/P5/W1 任务化（人类指令编号 §12.2；append-only；2026-11-21；不闭合）

> **编号登记**：人类 2026-11-21 指令将本块标为「§12.2」。因 §12.2 已被「B. P0–P6 执行计划」占用，为守 append-only 与既有编号不被改写，本块落为 **§12.6**，语义即指令所指的「H-UI-5/6/7 任务化」。
> **性质**：只落账 H-UI-5/6/7 裁决并任务化到现计划；全部 `未开始`、无 `actual agent id`；不新增波次、不改 §12.1–§12.5 旧行、不改三值、**不将 F701-a 标为闭合**。

#### 12.6.1 裁决落账（任务化口径，续 §12.1）

| ID | 决策 | 口径（执行时照此） | 对本批任务的影响 |
|---|---|---|---|
| `H-UI-5` | **A 接受**（W1 事实核查结论） | W1 = 已启动 / 部分执行 / 未闭合；固定副本旧句「W1 未启动」= gen2 快照滞后，**旧句保留不改写**；不改 historical conclusion | 本批及后续**不得**声称 W1 完成；F701-a closeout input 仍 `STILL_NOT_ELIGIBLE`（ledger 52 / blocking 25 / R14 无合规成功 campaign） |
| `H-UI-6` | **A 同 run、分标签** | P0 同栈/同树/同输入下，`real_pointer` 与 `dom_click` 可**同 run 并列**，但各**独立字段/标签**、报告**分列**、**不混算**；**PASS 必注路径** | `ADD-R17-01` / `ADD-R17-02` / `ADD-R17-03`：证据目录可按单 run 组织，但结果表须 `real_pointer` / `dom_click` 分列；有效样本数 / KPI 不得合并 |
| `H-UI-7` | **A 直接以 `D_total<300ms` 为门** | P5 = child-stop 历史流程（四步，`t_decide=confirm`）；**n≥21**；`D_total<300ms`=PASS / `≥300ms`=FAIL；**不得用 root-stop**；**不得降门** | `ADD-R17-06` 验收硬门 = `D_total<300ms`（n≥21）；root-stop 1002/1016 永不入此门；`ADD-R17-07`（R17 性能 P6）仍按 H-UI-4 暂缓，两门分层 |

> **H-UI-7 与 H-UI-4 分层（不互替）**：H-UI-7 的 `<300ms` = **P5 历史 child-stop 验收门**；H-UI-4 暂缓的是 **R17 产品性能（P6）**。收口时不得以 P5 通过替代 P6 结论，也不得以 P6 暂缓否定 P5 验收。

#### 12.6.2 P0 同 run 双路径（H-UI-6 落到 §12.2 P0 行，语义补充不改原行）

- **允许**：同一 run（同一栈/树/输入）并列采集 `real_pointer` 与 `dom_click`。
- **要求**：两条路径**独立字段/标签**；证据文件与报告**分列**；任何 `PASS` **注明路径**；**不得混算**有效样本数或 KPI；DOM `click()` 不得用 0×0 锚点绕过命中检验。
- **与 §12.2 P0 行的关系**：§12.2 P0 行「真实指针 + DOM **分列**…双路径各 3 案红先证」原样保留；本节补充「**同 run 允许**（此前未明确），但仍分标签、不混算」。

#### 12.6.3 P5 验收判据（H-UI-7 落到 §12.2 P5 行，语义补充不改原行）

- **对象**：child-stop 历史流程（节点 → terminate → modal → confirm，`t_decide=confirm`）。
- **样本**：**n≥21 valid**；不足 = `BLOCKED(n<21)`，不得外推。
- **判定**：`D_total<300ms` = **PASS**；`D_total≥300ms` = **FAIL**。
- **禁止**：用 root-stop（1002/1016）作 child-stop 验收；降低门槛 / 改判据。
- **与 §12.2 P5 行的关系**：§12.2 P5 行「`D_total`…child-stop 为 KPI」原样保留；本节**落实为** `D_total<300ms` 硬判据。

#### 12.6.4 W1 事实状态引用（H-UI-5 落到 §12.1 W1 行）

- W1 = **已启动 / 部分执行 / 未闭合**（人裁接受 `note §14.1.5` 只读核查）。
- 固定副本旧句「W1 未启动」= gen2 快照滞后，**保留原样**；本批不得据此改写历史或宣称 W1 完成。
- 引用 §12.1「W1 核查」行与 `note §14.1.5`；本条只做状态引用，不重开核查。

#### 12.6.5 人类待裁状态刷新（覆盖 §12.4 待裁，不删原行）

- §12.4 D 表所列 `H-UI-5/6/7` = **新增待裁**；经本轮人类裁决，三者状态**刷新为已裁**（`H-UI-5`=A / `H-UI-6`=A / `H-UI-7`=A），**覆盖**其“待裁”状态；§12.4 原表**保留不改写**，仅在此登记终态。同口径对应 `note §14.4`。

#### 12.6.6 写面与回滚（gen5）

- 本次仅追加 `tasks.md §12.6` + §十 v1.6 一行变更记录；同批 `note.md §14.6` 与 `FIXED.json` gen5 同步。
- **未改**：`spec.md` / `topology.md` / `checklist.md` / 四个子支线文件 / `public/**` / `modules/**`（产品代码）/ `current-note.md`；**未执行任何样本**。
- 回滚：改前快照 = `test_reports/f701a/review/r17_hui567_ruling_20261121/before/{note.md,tasks.md,FIXED.json}`（sha256 与 gen4 manifest 一致）；回滚 = 还原三文件并将 `FIXED.json` 回 gen4。
- **校验**：写入后运行 `anchor_validate`（模块13）；`block` 级即回滚 / 隔离；`warn` 级显式标注；输出 `test_reports/f701a/review/r17_hui567_ruling_20261121/anchor_validate.json`。
- **三值**：本节不改变 F701-a `未闭合`；不涉及 FC0–FC6、MIS、W0–W5、27 叶、R14 尾巴；**未执行任何样本**。

---

### 12.7 最终确认（编号与分层；人类 2026-11-21；append-only；不闭合）

> **性质**：本节为人类对 §12.6「H-UI-5/6/7 裁决落账与 P0/P5/W1 任务化」块的**最终确认**。**只确认、不改判据**：确认编号处置与 H-UI-7/H-UI-4 分层生效；原 §12.6 全文（含 H-UI-5/6/7 语义）逐字保留、不改写；全部任务仍 `未开始`、无 `actual agent id`、不新增波次；**不将 F701-a 标为闭合**。

#### 12.7.1 编号保留（§12.6，不重排）

- 人类裁决「自主处理，没有歧义即可」⇒ **保留 tasks §12.6**，不重排既有编号；对应 `note §14.6` 同口径（见 `note §14.7.1`）。

#### 12.7.2 分层生效确认（H-UI-7 / H-UI-4）

| 项 | 门域 | 状态 | 判据（原样，不降门） | 落到任务 |
|---|---|---|---|---|
| `H-UI-7` | **P5 历史 child-stop 验收门** | **生效** | child-stop 四步（`t_decide=confirm`）；n≥21；`D_total<300ms`=PASS / `≥300ms`=FAIL；**不得用 root-stop** | `ADD-R17-06` 验收硬门 |
| `H-UI-4` | **P6 R17 产品性能** | **暂缓（仍暂缓）** | 全链可信后再谈产品性能；本轮不改、不恢复 | `ADD-R17-07`（P6）暂缓 |

- **P5 门槛口径**：`D_total<300ms`，n≥21，child-stop 历史流程；`<300`=PASS / `≥300`=FAIL；**不降门**。
- **root-stop 不入 P5**：root-stop（历史 clean2 p50 1002.5 / notify 1016.9 等）**不进入** P5 门；`ADD-R17-06` 不含 root-stop 验收。
- **P6 性能暂缓**：`ADD-R17-07`（R17 产品性能）按 H-UI-4 暂缓；不以 P5 通过替代 P6 结论，也不以 P6 暂缓否定 P5 验收。
- **不改原语义**：§12.6.1–§12.6.5 与 `note §14.6` 逐字保留；本节只确认分层与编号。

#### 12.7.3 本次写面 / 哈希 / 回滚（gen6）

- 本次仅追加 `tasks.md §12.7` + §十 v1.7 一行变更记录；同批 `note.md §14.7` 与 `FIXED.json` gen6 同步。
- **未改**：`spec.md` / `topology.md` / `checklist.md` / 四个子支线文件 / `public/**` / `modules/**`（产品代码）/ `current-note.md`；**未执行任何样本**。
- 回滚：改前快照 = `test_reports/f701a/review/r17_hui_final_20261121/before/{note.md,tasks.md,FIXED.json}`（sha256 与 gen5 manifest 一致）；回滚 = 还原三文件并将 `FIXED.json` 回 gen5。
- **校验**：写入后运行 `anchor_validate`（模块13）；`block` 级即回滚 / 隔离；`warn` 级显式标注；输出 `test_reports/f701a/review/r17_hui_final_20261121/anchor_validate.json`。
- **三值**：本节不改变 F701-a `未闭合`；不涉及 FC0–FC6、MIS、W0–W5、27 叶、R14 尾巴；**未执行任何样本**。

---

## 十三、最终 E2E / MDLT / P5 结果落账（append-only；2026-11-22；不闭合）

> **定位**：按人类 2026-11-22 指令，把 F701-a 最终 E2E / MDLT / P5 已发生结果落账到任务面。与 `note.md §十五` **同批**：note 承载证据、SOFT-A/B、术语区分；本节承载任务状态刷新与后续门。**不改** §一–§十二 旧行、W0–W5 / MIS / 27 叶 / R14 尾巴 / FC0–FC6 / 三值；**不将 F701-a 标为闭合**。

### 13.1 结果落账（对应 §11.2 / §12.2）

| 计划项 | 本次结果 | 判定 | 证据 |
|---|---|---|---|
| `ADD-R17-01`（MDLT 手法冻结 / P0） | A `r17add_p0_four_step_dual` real（DOM 分列对照） | **PASS** | `e2e_final_20261122/runs/A-20261121T195939/r17add-p0-real` |
| `ADD-R17-02`（普通 UI 停止） | B `r17add_ui_normal_stop` real + 面板开 | **PASS**（+12.6ms interrupted） | `runs/B-20261121T195954/r17add-normal-stop` |
| `ADD-R17-03`（集群树 hit-area） | C `four_step` v1.1.0 | **PASS**（ownRect 非 0） | `runs/C-20261121T200006/r17add-hit-area-fourstep` |
| `ADD-R17-04`（root 读取失败） | E `ui_adopt`（durable-only root） | **PASS**（adopt `/message` 200 n=2） | `runs/E2-20261121T200911/r17add-root-read` |
| `ADD-R17-05`（桥 state 适配） | D `core`（核 / 桥 200；unknown 404） | **PASS** | `runs/D5-20261121T200619/term-first` + `runs/D6-20261121T200709/state-core` |
| `ADD-R17-06`（历史 child-stop n≥21） | P5 终局 n=21 | **PASS**（D p50 207.3 / p95 258.6） | `p5_20261121_final/{REPORT.md,samples.jsonl,runs/finalize-035511/p5-final}` |
| `ADD-R17-07`（R17 性能恢复 / P6） | 未启动 | **仍暂缓**（H-UI-4） | §12.7.2；`note §15.1` |

补充（非 ADD-R17 行）：

- **F / F6 多任务并行**：3 task 3/3、6 task 6/6 → terminal `completed`；DOM 全 `succeeded`；add enabled ⇒ 支撑「无固定并行上限 + `tool.call` 全落账」。证据 `runs/F-20261121T200923/r17add-multi-task`、`runs/F6b-20261121T201259/r17add-multi-task6`。
- **工具调度修复**：`tool.call` 先写、轮次 / 模型 / 深度无固定上限；根因 = shard stderr PIPE 未排空 + dispatch 阻塞 / lease 过期 + SSE `: hb` 被丢弃；修复后 38.95s 长等待 `kernel_frame_stall=0`。证据 `e2e_backend_20261121/{TOOL_PROBE_6_REPORT.md,TOOL_SCHED_REPORT.md,A_MAIN_STALL_REPORT.md}`。
- **renderer**：`store-before-VM` + per-node facts store + narrow chat/canvas + detail defer；默认开关 unset=ON、`false` 回滚；`store-first` ON 时帧块实际 `defer-block`（术语区分见 `note §15.5`）。

### 13.2 三值与后续门

- **F701-a 整体 = `未闭合`**（W1 / TX / BP / IS / R14 尾巴 / closeout ledger 未变）；「E2E + MDLT + P5 KPI 门」= **通过（限缩）**。
- **可再次重跑 R17**（P5 PASS 为重跑前提）；**P6 产品性能仍暂缓**（H-UI-4）；不得以 P5 通过替代 P6 结论。
- 任何 PASS **限定于对应门**：不得据此写 F701-a 闭合 / 全局闭合 / 端到端有效；不得把 P5 的 `n=21` 外推到其他流程。

### 13.3 GN-004 复核与引用纪律（SOFT-A / SOFT-B）

- 回执：`ses_e003d6ceaffefQgll3Wb7CSE0J` = **`PASS_WITH_CAUTION`**；无 HARD / 假闭合（发起方转述；本轮反查不可达，见 `note §15.6`）。
- `SOFT-A`：n=21 恰卡下限 ⇒ 重跑不得减少样本或改变排除口径。
- `SOFT-B`：终局必须引 `p5_20261121_final`；**不得引 `p5_20261122_renderer §6`**（n=23 轮次结论，非终局）。

### 13.4 写面与回滚（gen7）

- 本次仅追加 `tasks.md §十三` + §十 v1.8 一行变更记录；同批 `note.md §十五` 与 `FIXED.json` gen7 同步。
- **未改**：`spec.md` / `topology.md` / `checklist.md` / 四个子支线文件 / `public/**` / `modules/**`（产品代码）/ `current-note.md`；**未执行任何样本**；**不关闭 F701-a**。
- 回滚：改前快照 = `test_reports/f701a/review/r17_e2e_p5_final_20261122/before/{note.md,tasks.md,FIXED.json}`（sha256 与 gen6 manifest 一致）；回滚 = 还原三文件并将 `FIXED.json` 回 gen6。
- **校验**：写入后运行 `anchor_validate`（模块13）；`block` 级即回滚 / 隔离；`warn` 级显式标注；输出 `test_reports/f701a/review/r17_e2e_p5_final_20261122/anchor_validate.json`。
- **三值**：本节不改变 F701-a `未闭合`；不涉及 FC0–FC6、MIS、W0–W5、27 叶、R14 尾巴。

---

## 十四、R17-RERUN-V4 V16 结果与 P5 对照落账（append-only；2026-11-23；不闭合）

> **定位**：按人类批准的重跑指令，把 `R17_ROOT_N21V16` 结果与 P5 canonical 对照落账到任务面。与 `note.md §十六` **同批**：note 承载证据、口径、运行时根因、CMP8、清场；本节承载任务状态刷新与后续门。**不改** §一–§十三 旧行、W0–W5 / MIS / 27 叶 / R14 尾巴 / FC0–FC6 / 三值；**不将 F701-a 标为闭合**。

### 14.1 结果落账（对应 §11.2 / §12.2 / §13.1）

| 计划项 | 本次结果 | 判定 | 证据 |
|---|---|---|---|
| `ADD-R17-06`（历史 child-stop n≥21；P5 KPI） | **未重跑**（P5 canonical 不变） | **保持 PASS**（p50 207.3 / p95 258.6） | `p5_20261121_final/**`（§15.2） |
| `ADD-R17-07`（R17 性能恢复 / P6） | **未启动** | **仍暂缓**（H-UI-4） | §12.7.2 / §13.2；`note §16.1` |
| （新增）**R17 root-stop KPI 重跑**（V16） | `R17_ROOT_N21V16` valid_n 21/23 | **PASS**（D p50 1179.6 / p95 1357.7） | `runs/R17_ROOT_N21V16/{SUMMARY.json,samples.jsonl,segments.jsonl}`；`_cmp8_recompute_v16.out.json` |
| （新增）P5 回归判定 | root/child 5.69× / 5.25× | **不判回归**（scope 差 >2×） | `COMPARISON_REPORT_V4.md §V16.7`；`note §16.4` |
| （新增）C2 / C3 | C2 same-stack n=0；C3 无分解字段 | **`cannot_compare` / `no_data`** | 同上 |

补充（非 ADD-R17 行）：

- **V16 失败项**：`invalid(dom_flip_missing)`×2（DOM `succeeded` 不计 stop）+ `natural_completion=0`（单列）⇒ **未回写成绿**（`note §16.3`）。
- **运行时修复**：`event_port._get`→keepalive 池（不再每 SSE 新建 TCP）；根因 WinError 10048 临时端口耗尽 + 246 孤儿 shard；`R17_TREE_CHILDREN=3` ⇒ 节点 1+3+6=10；readiness 增 shard owner。证据 `test_reports/r17_rerun_v4_20261122/**`、变更档 `.trae/documents/20261123_模块0_kernel_10048_稳定化.md`（`note §16.5`）。
- **独立复核**：CMP8 21/21 逐样本一致；V16 与旧 `V4/V6/V7/V8/V12/V13/V14/V15` case_id 交集 0（未拼旧样本）（`note §16.6`）。

### 14.2 三值与后续门

- **F701-a 整体 = `未闭合`**（W1 / TX / BP / IS / R14 尾巴 / closeout ledger 未变）；V16 PASS **仅限「R17 root-stop KPI 重跑」**。
- **P5 canonical 不变**（child-stop p50 207.3 / p95 258.6，仍 `p5_20261121_final`）；**P5 不判回归**（root/child 非同流程）；**C2 `cannot_compare` / C3 `no_data`**。
- **P6 产品性能仍暂缓**（H-UI-4）；不得以 V16 root 分布替代 P6。
- 任何 PASS **限定于对应门**：不得据此写 F701-a 闭合 / 全局闭合 / 端到端有效；不得把 root `n=21` 外推到 P5 或把 5.69×/5.25× 当回归证据。

### 14.3 环境清场（现场复核）

- R17 六口全空（5243 / 9403 / 23403 / 8781 / 23342 / 23404）；`shard_worker` 进程 0；Cherry 23333 = pid 28632 未动；共享核 / 桥未起（4096 / 4097 / 8780 空）。

### 14.4 写面与回滚（gen8）

- 本次仅追加 `tasks.md §十四` + §十 v1.9 一行变更记录；同批 `note.md §十六` 与 `FIXED.json` gen8 同步。
- **未改**：`spec.md` / `topology.md` / `checklist.md` / 四个子支线文件 / `public/**` / `modules/**`（产品代码）/ `current-note.md`；**未执行任何样本**；**不关闭 F701-a**。
- 回滚：改前快照 = `test_reports/f701a/review/r17_rerun_v4_v16_20261123/before/{note.md,tasks.md,FIXED.json}`（sha256 与 gen7 manifest 一致）；回滚 = 还原三文件并将 `FIXED.json` 回 gen7。
- **校验**：写入后运行 `anchor_validate`（模块13）；`block` 级即回滚 / 隔离；`warn` 级显式标注；输出 `test_reports/f701a/review/r17_rerun_v4_v16_20261123/anchor_validate.json`。
- **三值**：本节不改变 F701-a `未闭合`；不涉及 FC0–FC6、MIS、W0–W5、27 叶、R14 尾巴。


## 十五、program-level 闭合（append-only；2026-11-24；人类指令）

> **性质**：人类 2026-11-24 指令「F701 与 F701-a 闭合」的任务面落账。**只追加**：不改 §一–§十四 旧行（含「F701-a 整体 = `未闭合`」原句），不改 W0–W5 / MIS / 27 叶 / R14 尾巴 / FC0–FC6 的既有登记，不改 `spec.md` / `topology.md` / `checklist.md` 正文与四个子支线文件。
> **状态**：`已闭合（program-level, human directive 2026-11-24）`；技术残余转 **accepted residual**（接受 ≠ 已修复，见 `note §17.3`）。

### 15.1 闭合判据（program-level）

| # | 判据 | 结果 | 证据 |
|---|---|---|---|
| C1 | 人类闭合指令存在（program-level 授权） | 满足 | 2026-11-24 人类指令（本段） |
| C2 | 主证据为有效最终报告（13n 旧臂已排除） | 满足 | `test_reports/r18/R18_FINAL_REPORT.md` |
| C3 | root-stop 方向性改善 + CI 支持 | 满足 | 993.5/1144.8 → 811.4/976.0；CI 上界 −98.2 < 0 |
| C4 | child-stop 中枢稳定、尾部如实 | 满足（**FAIL(p95) 如实**，不判绿） | `R18_FIX_CHILD_RESULT.json` |
| C5 | 技术残余显式登记且不被改写为已修 | 满足 | `note §17.3` A1–A8 |

### 15.2 accepted residual 台账（不执行、不宣称已修）

| # | 残余 | 处置 |
|---|---|---|
| A1 | W1（已启动 / 部分执行） | accepted（未闭合；H-UI-5 结论不改） |
| A2 | F701-a-TX | accepted（子支线未闭合） |
| A3 | F701-a-BP | accepted（口径已同步，支线未闭合） |
| A4 | F701-a-IS | accepted（子支线未闭合） |
| A5 | R14 尾巴 | accepted（未执行；无合规成功 campaign） |
| A6 | closeout ledger total 52 / blocking 25 | accepted（`STILL_NOT_ELIGIBLE` 原值保留） |
| A7 | child p95 尾部 3/21 | accepted（不判产品逻辑缺陷） |
| A8 | P6 产品性能 | accepted（仍暂缓，H-UI-4） |

### 15.3 写面 / 回滚 / 校验（gen 9）

- 本次仅追加本节 + `note.md §十七` + §十 v2.0 一行；同批 `FIXED.json` gen8→9。
- 回滚：`test_reports/homura_closure_20261124/before/**`（gen8 原字节）；还原 + `FIXED.json` 回 gen8。
- 校验：`anchor_validate`（模块13），**`block=0`**；本目录为 legacy carrier（`AH-MISSING` warn，与 gen2–gen8 同口径）。
