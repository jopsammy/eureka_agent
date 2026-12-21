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

