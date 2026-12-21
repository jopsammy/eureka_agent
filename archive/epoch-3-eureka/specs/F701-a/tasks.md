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
| `PL` | `P0` | general | 程序中层：契约/调度/残差/合流 | `topology §七` | `note.md` / 集成记录 | `checklist.md` | 回退到主线程直管 | 当前不可判定（PL 自身 task_id 由主线程捕获；本会话未见 task 工具返回自身 ID） | 进行中（W1 已启动） |
| `MB` | `F701a-P-MB-TX-IS` | general | 薄测量基线 | `topology §八 MB` | `test_reports/f701a/mb/**` | `subs/F701-a-MB/tasks.md` + `subs/F701-a-MB/checklist.md` | 只读现状 | `ses_e21ee5a67ffel8mp8UNJ16ZINT` | W1 已启动；MB 未闭合 |
| `TX` | `F701a-P-MB-TX-IS` / `F701a-P-TX-2` | general | 终止事务契约/实现 | `topology §八 TX` | `test_reports/f701a/tx/**` | `subs/F701-a-TX/tasks.md` + `subs/F701-a-TX/checklist.md` | TX 契约前草案 | `ses_e21ee1a23ffekymvIit4XKEL00` | W1 已启动；TX-1 `BLOCKED(V2)` |
| `BP` | `F701a-P-BP-IS` / `F701a-P-BP-2` | general | 桥语义投影 | `topology §八 BP` | `test_reports/f701a/bp/**` | `subs/F701-a-BP/tasks.md` + `subs/F701-a-BP/checklist.md` | 兼容模式 | `ses_e21a90177ffe3YwmFhL9qJB5Uk`（prep 叶） | prep `PASS`（只读）；BP 未实现、未闭合 |
| `IS` | `F701a-P-MB-TX-IS` / `F701a-P-BP-IS` / `F701a-P-IS-P1` | general | 增量场景 | `topology §八 IS` | `test_reports/f701a/is/**` | `subs/F701-a-IS/tasks.md` + `subs/F701-a-IS/checklist.md` | IS 场景 P0 | `ses_e21edccbcffe3CfLrvnFlBWMwC` | W1 已启动；IS-P0 `PASS`，IS 未闭合 |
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
> v1.4（2026-11-15）：W1 启动（MIS-1 = {MB, TX, IS-P0}）台账回填；见 §十一。

## 十一、W1 执行台账（2026-11-15，append-only）

> `actual agent id` 一律为 task 工具返回值的**逐字** `task_id`；嵌套叶的 ID 由其拉起方捕获并经 lead 转交，本表标注来源（直接拉起 / 叶自报）。未见返回值的写「当前不可判定」，禁猜。

### 11.1 子支线 lead（PL 直接拉起）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态（三值） |
|---|---|---|---|---|---|
| `PL`（本节执笔） | `P0` | general | 当前不可判定（本会话未见自身 task_id） | — | 进行中 |
| `MB` lead | `F701a-P-MB-TX-IS` | general | `ses_e21ee5a67ffel8mp8UNJ16ZINT` | PL 直接拉起 | MB-CP0 `已闭合`；MB-1..5 `未闭合`；MB 子支线 `未闭合` |
| `TX` lead | `F701a-P-MB-TX-IS` | general | `ses_e21ee1a23ffekymvIit4XKEL00` | PL 直接拉起 | TX-1 `BLOCKED(V2)`；TX 子支线 `未闭合` |
| `IS` lead | `F701a-P-MB-TX-IS` | general | `ses_e21edccbcffe3CfLrvnFlBWMwC` | PL 直接拉起 | IS-P0 `PASS`；IS 子支线 `未闭合` |
| `BP` prep 叶（只读） | `F701a-P-BP-IS`（预） | general | `ses_e21a90177ffe3YwmFhL9qJB5Uk` | PL 直接拉起 | prep `PASS`（只读交付物齐 + 独立复核）；BP 未实现、未闭合 |

### 11.2 嵌套叶（由 lead 拉起；ID 经 lead 转交）

| 子支线 | 叶 | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|
| MB | MB-1 N 扫描 | `ses_e21e95cdfffeW4leBvDzDemiFh` | lead 直接拉起 | `未闭合`（live `BLOCKED(no_dev_instance)`；fixture `PASS`） |
| MB | MB-2 Profiler | `ses_e21e92376ffesS98h5M1aVXC6X` | lead 直接拉起 | `未闭合`（live 3/3 `BLOCKED`；fixture `PASS`） |
| MB | MB-3 桥探针 | `ses_e21d7d24fffe4hju0iYjMFnJlY` | lead 直接拉起 | `未闭合`（`BLOCKED(bridge_unreachable)`） |
| MB | MB-4 SLO | `ses_e21cb1262ffeLPCzUggSFAWOgX` | lead 直接拉起 | `未闭合`（live `UNDECIDABLE(insufficient_samples)`；fixture 自检 `PASS`） |
| MB | MB-5 红先证 | `ses_e21cae05cffez1orpnvfPeK4AN` | lead 直接拉起 | `未闭合`（产物面 `PASS`；欠 GN-004 + live 器械自检） |
| MB | MB-3 盲复算（嵌套） | `ses_e21cd9fe6ffeWY2UHrhTju5I07` | 叶自报（launcher-captured） | 已完成（仅记录不续接） |
| MB | MB-4 独立复算（嵌套） | `ses_e21c2aacfffebtqMXG2dSVh8lR` | 叶自报（launcher-captured） | 已完成（仅记录不续接） |
| TX | TX-1-VERIFY-A（外置盲复算） | `ses_e21e53be5ffeh9j3fFfY6JkP4k` | lead 直接拉起 | 已完成（MATCH 差异 0） |
| TX | TX-1-AUDIT-B（对抗审计） | `ses_e21e538adffeAdwvsDep5BXFBO` | lead 直接拉起 | 终态 PASS（15 根因 HARD 全关；4 SOFT 残余） |
| TX | B 下嵌套盲复核 ×5 | `ses_e21dcf0abffewkvDKxHDp36my6`、`ses_e21d1d98effeDIN0X8VChkHPph`、`ses_e21c85676ffeMR2fIPGuMfrRYp`、`ses_e21bb117cffeg6QkwS4czJ1ydH`、`ses_e21b037dbffeUzCldrccJnzKZO` | B 叶自报 | 仅记录不续接 |
| IS | IS-1 独立审阅 V1 | `ses_e21daa43dffeWN0ZPVy5P30qrh` | lead 直接拉起 | 有阻断 → H 已处置 |
| IS | IS-2 独立审阅 V2 | `ses_e21da8998ffe7A4SohYaFnIxmY` | lead 直接拉起 | 有阻断 → H 已处置 |
| BP | BP-prep-RECHECK（独立复核，两轮续接） | `ses_e219c3044ffe3umMFSuM67CbZk` | prep 叶直接拉起 | C1–C22 21/22 SUPPORTED、N1–N2 2/2 SUPPORTED；1 条措辞修正 |

> 说明：MB/TX/IS 三 lead 的 `parent_task_id` 由 PL 捕获；PL 自身 `task_id` 由主线程捕获（本表写「当前不可判定」，不编造）。
> 三值纪律：本表只记录状态，不构成闭合声明；`MB/TX/IS` 均 `未闭合`，`F701-a` 全局 `未闭合`，R14 未跑。

### 11.3 W1 续推第二轮台账（2026-11-15 晚，append-only；A 裁决后）

> `actual agent id` 逐字；未见返回值写「当前不可判定」。本轮 = V2=A/V3=A/V4=A/E-1=A/共享栈=A 之后的执行批。

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| ops 恢复（共享栈=A） | — | general（中断批） | 当前不可判定（中断批未捕获；证据 `ops/restore_20261115/**`） | 中断批 | PASS（限定）；未过 F40 |
| ops 独立核验 | — | general | `ses_e20e8aaa8ffeEIlhAzOTISzyKg` | PL 直接拉起 | PASS（限定）：三源一致、23333 未动；缺 `orphans.json`、无 sha 基线 |
| TX-2 / 2.3 收紧 | `P-TX-2` | general | `ses_e21ee1a23ffekymvIit4XKEL00`（lead 续接） | PL | TX-2 `已证明（限定）`；2.3 `已证明（限定）` |
| TX-REVIEW-D / E / F / G | — | general | `ses_e215ab7cbffemLJAFrTIlmCZjM` / `ses_e2120a2e3ffeZ9p2fZtrKLj42M` / `ses_e21148083ffe1xDdGA6F46mBAu` / `ses_e20f73622ffeOVKIZfvA8kb6C` | lead 拉起 | 复核结论已采纳（R-E1/R7/O-1/R-3 已修） |
| TX-4 纯函数 | `P-TX-3` | general | 同上 lead + `ses_e20f73622ffeOVKIZfvA8kb6C` 复核 | PL/lead | `未闭合`（纯函数部分已证明） |
| BP PATCH + 重跑 | `P-BP-1` | general | `ses_e21a90177ffe3YwmFhL9qJB5Uk`（lead 续接） | PL | GOLDEN-R3 20/20、REDFIRST-R3 13/13 |
| BP-1 独立复核 轮 1 | — | general | `ses_e21603098ffeH8JAbw4WIHlqLL` | PL | `FAIL（形状层）`（查出 3 处可空性 + K4 + 器械假红） |
| BP-1 独立复核 轮 2 | — | general | `ses_e211694fdffeDaCFiKUjcGroKf` | PL | `PASS（形状层，限定）`；`non_tautological=true` |
| BP-2 harness + AD-3 审计 | `P-BP-2` | general | 同上 lead | PL | harness PASS；hard=0 / soft 75 白名单 |
| BP-2 harness 独立复核 | — | general | `ses_e20f6f48fffeWZgn75kY422upB` | lead 拉起 | H1–H10 全 SUPPORTED |
| MB live 三臂 | `P-MB-1/2/3` | general | `ses_e21ee5a67ffel8mp8UNJ16ZINT`（lead 续接） | PL | MB-1..5 `未闭合`；6×7 样本齐；N≥100 截断 |
| MB-1 live / probe | `P-MB-1` | general | `ses_e215832ccffeiFqTxjHeYRKG2f` / `ses_e21105609ffe256NRqyVzM7Vov` | lead 拉起 | 已交付；probe 计数齐（A-6 口径） |
| MB-2/3/4/5 live | — | general | `ses_e213d7fa5ffexWSWuztqPyy2v6` / `ses_e215d214affeDm3s22uQOTrdxv` / `ses_e212bb8c0ffeUjSkRcSyDsZB8R` / `ses_e212ba1e3ffeg86aVL81fvn4ED` | lead 拉起 | 未闭合；MB-2 仅 noop；MB-4 met=0 |
| IS-3/4/5/7 view | `P-IS-2/3` | general | `ses_e21edccbcffe3CfLrvnFlBWMwC`（lead 续接） | PL | 实现落盘；GN-004 HARD 0；`未闭合` |
| IS GN-004（view） | — | GN-004 | `ses_e21552e00ffeNF5rwxHEV0D6G3` | lead 拉起 | 警示放行 HARD 0 / SOFT 8 |
| IS-6 合规轮 1/2 | `P-IS-4` | general | 同上 lead | PL | 轮 1 `undecidable(device_rejected_cross_instance_write)`；轮 2 `BLOCKED(instance_frozen_high_cpu)` |
| IS GN-004（R8/IS-6） | — | GN-004 | `ses_e211d8ef3ffeX1ezrxJROmVS8s` | lead 拉起 | 警示放行 HARD 0 / SOFT 3 |

### 11.4 P0 分诊批台账（2026-11-15 深夜，append-only；只读）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `P0-DIAG` 只读分诊 | — | general | `ses_e20e30ed8ffeJmUvUlfedxYcKD` | PL 直接拉起 | `部分可确认`（无自激已证实；CPU 根因 `UNDECIDABLE`） |
| `P0-VERIFY` 独立复核 | — | general | `ses_e20de1ce9ffeGP0guz6SGT687g` | PL 直接拉起 | `部分采信`；更正 3 处事实（7,238 / 假就绪时间线 / DB 行数） |
| └ 盲复算（复核叶自拉） | — | general | `ses_e20d9149fffeuAb3mvOXRm8Esy` | 复核叶自报 | 计数一致（7,238） |
| `E9-CHECK` 契约事实核验 | — | general | `ses_e20e2f688ffe7jxuoJ44e5vLU7` | PL 直接拉起 | `事实成立（冲突）`；34 checks / 0 failed；未改 payload/public |

> P0 未排除 → MB/IS live 一律 `BLOCKED(p0_unresolved)`；**本轮未起任何 dev 实例**。
> E-9/E-10/E-11 仅为材料与建议（note §16），不构成裁决；V2 仍 `awaiting_human`。

### 11.5 E4 / E-9 批台账（2026-11-15 深夜，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `E4` H2 live 实验 | — | general | `ses_e20d604e8ffeiX6amKZRE31016` | PL 直接拉起 | 两臂 `NOT_FROZEN`；`H2_EXCLUDED_FOR_THIS_HARNESS`（限定）；P0 未排除 |
| └ E4 探针独立复核 | — | general | `ses_e20d14b0affe4bDF6if7oU9zzy` | E4 叶拉起 | 首轮 5 HARD → 修复 → `CAN_GO_LIVE`；13/13 自检 |
| `E9-CORRECTION` 修正包 | `P-TX-1` | general | `ses_e21ee1a23ffekymvIit4XKEL00`（lead 续接） | PL | `就绪（待人类裁/待提交）`；RED 17/17 + GREEN 22/22 |
| └ TX-REVIEW-H 复核 | — | general | `ses_e20d4abdeffe39t3zyMAhQ1GiG` | lead 拉起 | 字节级证明 1/7 改动；D5/D6/D1/D3 未破坏 |
| └ H 盲复算 | — | general | `ses_e20ccc60dffeOxCUaJXwPIBF5j` | H 自报 | 独立重算 landing 25/0 |

> E4 的 CPU/镜像/墙值/三源见 `note §17.1`；证据 `test_reports/f701a/p0/e4_20261115/**`。
> E-9 包路径：`test_reports/f701a/tx/contract/{V2_CORRECTION_PACKAGE.md,V2_SUBMIT_PAYLOAD_DRAFT_02.json}`（**未提交**）。
> 本轮只授权 E4 一个 live；已执行完毕并清理；**未起第二实例**。

### 11.6 E4b 批台账（2026-11-15 深夜，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `E4b` like-for-like H2 live | — | general | `ses_e20bb839bffe1A1fQQx8X5wu3a` | PL 直接拉起 | OFF `UNDECIDABLE(confirmation_window_insufficient)`；ON `NOT_FROZEN`；H2 `NOT_SUPPORTED`（限定）；**流程偏差 P-1..P-5** |
| └ E4b 探针独立复核 | — | general | `ses_e20b6769affeQjQrFpD2P45Rc3` | E4b 叶拉起 | 首轮 HARD H1/H2、S1/S2 → 已修；`selftest/f40e` 17/17 |

> E4b 结果受流程偏差影响（16 次 boot、STALL 未停、单案 120.49s）→ **只作分诊线索，不作闭合证据**（`note §18.6`）。
> 新线索 H8（`/agents`/panel 后 renderer 停摆，8/16 boot）`[推断（强）]`，待 E3′ profile。
> 现场：5230/9390/23390 已释放；共享 4096(13844)/8770(13364)/23333(27940) 未变。

### 11.7 N 口径裁决批台账（2026-11-15，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `N-FIX` 裁决落账 + 实现 + V4 重写 | `P-IS-2` | general | `ses_e21edccbcffe3CfLrvnFlBWMwC`（IS lead 续接） | PL | N 修正 `未闭合`（静态 Node 证据 PASS；浏览器 `BLOCKED(resource)`） |
| └ N 修正独立复核 轮 1 | — | general | `ses_e203d92a7ffeO6UHKOWFPARJ72` | PL 直接拉起 | `部分采信`（A 阻断 / B / C / D） |
| └ 复审 轮 2（续接） | — | general | 同上（resume） | PL | `部分关闭`（生成器 r1 逻辑、C 丢 limit+1 父、D 残留） |
| └ 终检 轮 3（续接） | — | general | 同上（resume） | PL | **`全部关闭`**；RED 6/6；幂等 sha `f0293452…` |

> 裁决原文与落点见 `note §19.1–§19.2`；实现见 §19.3；CP1 写面补充登记见 §19.5。
> N 档 = 10/20/50/100/160 × 21；**N=200 `out_of_scope`**；160 = baseline 阈值（非产品上限）。
> 浏览器全量 `BLOCKED(resource_rss_high)`（未重试未降墙）→ `U-23`。
> V2 `-01` `awaiting_human`；`-02` draft 未提交；public 零写入。

### 11.8 E3′ / N 浏览器批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `E3P` 单次 live profile | — | general | `ses_e200b673effemMWgD0IrYokTFV` | PL 直接拉起 | `UNDECIDABLE(no_profiler)`；**boot_count=1、无重试**；整轮 70.717s |
| `N-BROWSER` 全量验证 | `P-IS-2` | general | `ses_e2002a685ffe68EB9AM6ww5a14` | PL 直接拉起 | `BLOCKED(resource_rss_high)`（1673.59MB>1536）；`U-23` 仍 BLOCKED；静态 5/5 + 红先证 3/3 PASS |

> **V2 更新（append 更正 §11.7 的「draft 未提交」）**：`-02` 已于 2026-11-16T00:04:39+08:00 提交，`awaiting_human`，`content_hash 75469517…`；`-01` 仍 `awaiting_human`；**public 零写入**。
> E3′ 证据 `test_reports/f701a/p0/e3p_20261115/**`（profile/trace 空；器械就绪缺陷 `U-26`）。
> 浏览器证据 `test_reports/f701a/is/n_fix/browser_20261115/**`（未进入用例；资源门先拦）。
> 两者均未改产品/契约/public/共享面；共享 4096(13844)/8770(13364)/23333(27940) 未变。

### 11.9 E3″ / N 分片批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `E3PP` 器械修复后单次 live | — | general | `ses_e1ffc4fa3ffe4am7YvWw07Jr6r` | PL 直接拉起 | `BLOCKED(instrument_stall)`；**boot=1、retries=0**；整轮 57.416s |
| `N-SHARD` 浏览器分片 | `P-IS-2` | general | `ses_e1ff4fe7effeYL7yCbJJ3Hb0Il` | PL 直接拉起 | **10/10 BLOCKED**（最小 1537.484MB>1536）；覆盖 0/10；`U-23` 仍 BLOCKED |

> E3″：器械前移**生效**（profiler 早于 panel），失败点 = panel 等待缺心跳 → stall 看门狗杀（新缺陷 `U-28`；`note §21.1`）。
> N 分片：瓶颈 = Chromium 启动底座，按用例切分无法降到 1536 以下（`note §21.2`）。
> V2：`-01`/`-02` 均 `awaiting_human`；public 零写入；TX-3/BP-2 门内。
> 两者均未改产品/契约/public/共享面；共享 owner 未变；无 dev 残留。

### 11.10 E3‴ / N-1600 / V2 预检批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `E3PPP`（未派发） | — | — | — | PL 预检 | **未运行**：`BLOCKED(shared_face_down)`（4096 DOWN、lease degraded、kernelPid 死） |
| `N-1600` 浏览器分片 | `P-IS-2` | general | `ses_e1e527ef9ffetRDw2CxEkBv65E` | PL 直接拉起 | 10/10 `BLOCKED`；最小合计 **1605.488MB** > 1600；覆盖 0/10；`U-23` 仍 BLOCKED |
| `V2-PRECHECK` 落盘前校验 | `P-TX-1` | general | `ses_e1e524562ffezkFq99N8QSn7wR` | PL 直接拉起 | 67/67 哈希一致；G-5 **未过**（`U-30`）；public 零写入；未提交 Geass |

> 共享核异常（`U-29`）：4096 无 LISTEN、lease `state=degraded`/`kernelPid=22032` 死、`generation=2`（07:54 外部重启）；本支线未重启/停止共享面。
> E3‴ 器械修复方案仍在 `note §21.1`；**恢复共享核并取得新授权后**再单次 boot。
> V2 `-02` 仍 `awaiting_human`；落盘前须 TX 修包（validate_contract 路径 / S0601 / 族 CHANGELOG / pyi §一）。

### 11.11 共享恢复 / V2 G-5 / N-1800 批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `SHARED-RECOVER` 受控恢复 | — | general | `ses_e1e3fab02ffeJ1IfzHULSKKKj2` | PL 直接拉起 | **`BLOCKED(shared_recovery_failed)`**（未重启；guard `health_timeout` 误杀已就绪核；retry 11/42） |
| `V2-G5-FIX` 包修复 | `P-TX-1` | general | `ses_e21ee1a23ffekymvIit4XKEL00`（TX lead 续接） | PL | **G-5 = PASS**；`V2_LANDING_PACKAGE` 21 文件；`-02` 可用；public 零写入 |
| └ TX-REVIEW-I 复核 | — | general | `ses_e1e3a70bffferEisTXqmO643SB` | lead 拉起 | 独立重算经闭合（残余已清） |
| `N-1800` 浏览器分片 | `P-IS-2` | general | `ses_e1e3f8a39ffebFtKkyKIdyq2lV` | PL 直接拉起 | **10/10 BLOCKED**；峰值 total 1820.1–2431.4MB；覆盖 0/10；`U-23` 仍 BLOCKED |
| `E3‴`（仍未派发） | — | — | — | PL 预检 | `BLOCKED(shared_face_lease_mismatch)`（4096 pid 32320 健康但 lease 仍 degraded/22032） |

> 共享恢复：**未启动/停止任何进程**；23333 27940 / 8770 13364 未动；起 dev=0（`note §23.1`）。
> V2：G-5 离线 PASS；等人类裁 `-01→-02` + Geass 落盘；**不写 public**（`note §23.2`）。
> N：1800 仍不足；底座真实峰值 1820–2431MB ⇒ 需换 runner/环境策略（`note §23.3`、`U-32`）。
> 事后更新（08:5x）：共享核 **再次 DOWN**（4096 无 LISTEN；lease 仍 degraded/22032）⇒ E3‴ 以 `BLOCKED(shared_face_down)` 为准。

### 11.12 U-31 / 恢复 / E3‴ / N-runner / V2-ready 批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `U31-GUARD-FIX` | — | general | `ses_e1e23f48effeC37quk9WtA55I4` | PL 直接拉起 | **U-31 已修复**（4/4 红先证；51 passed）；待重启验证 |
| `SHARED-RESTART` 受控重启 | — | general | `ses_e1e0cdd65ffec5vFCjfEHnWUYC` | PL 直接拉起 | **PASS**：guard 30380 / kernel 26108 / lease ready / 三源一致 |
| `E3PPP` 单次 live | — | general | `ses_e1e03d8cfffeEa63Yy1hP9n3BN` | PL 直接拉起 | `BLOCKED(panel_not_opened)` + profile-only `NO_OVERLAP`；boot=1、retry=0 |
| `N-RUNNER` 策略调查 | `P-IS-2` | general | `ses_e1e23e15effeBAELHmrxHixYEs` | PL 直接拉起 | `BLOCKED(runner_capacity)`；Rolldown off-heap；1 片未过、未扩 10 片 |
| `V2-READY` 就绪包 | `P-TX-1` | general | `ses_e1e23d1acffeuakxlGgJFCUV7u` | PL 直接拉起 | 就绪（待人类/Geass）；F-1..F-12 已核 |
| `V2-READY-FIX` 包修订 | `P-TX-1` | general | `ses_e1e0ccf95ffee3wAnJwOjDy5AY` | PL 直接拉起 | F-1..F-12：已修 8 / 不适用 4 / 受限 1；哈希 mismatch=0 |

> 共享核现役：**4096=26108 / guard 30380 / lease ready / health 200**；8770=13364、23333=27940 未变（`note §24.2`）。
> E3‴ 主因 = UI 未挂载（假就绪）+ trace 丢失（`U-33/U-34`）；profile 已取到但 ratio 0.14 → NO_OVERLAP（`note §24.3`）。
> N：1800 仍不足，瓶颈 Rolldown off-heap（非 Chromium）；下一策略待人类裁（`note §24.4`）。
> V2 `-02` 仍 `awaiting_human`；public 零写入；未调 Geass（`note §24.5`）。

### 11.13 E3⁗ / N-runner-offheap 批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `E3PPPP` 单次 live | — | general | `ses_e1df70c31ffeBAaABfgnRJ1LeH` | PL 直接拉起 | `BLOCKED(panel_not_opened)`；profile-only `NO_OVERLAP`；**boot=1、retry=0** |
| `N-RUNNER-R2` off-heap 修复 | `P-IS-2` | general | `ses_e1de8611effeWHZ7tSaAi3a2FM` | PL 直接拉起 | `BLOCKED(runner_capacity)`；冷循环根因坐实；build 步 2443.9MB；1 片 1818.3MB |

> E3⁗：UI-mount 谓词生效（+7.49s ready），但 panel 前连续 3 次 5s evaluate 超时 → rect 未读、click 未派发、panel 未开（`note §25.1`）。
> N：根因 = configHash rm + kill 前未 commit 的**自我强化冷循环**；需人类批 **build-only 上限 ≥4096 + cacheDir 隔离**（`note §25.2`）。
> V2：`-02` 仍 `awaiting_human`（09:5x 轮询）；public 零写入。
> MB/IS live：未定位 P0 → 保持 blocked（`note §25.4`）。

### 11.14 E3⁵ 对照 / N prewarm 批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `E3QUINT-CONTROL` 无 instrument | — | general | `ses_e1ddb573effeDDnqEQwpxdiiTw` | PL 直接拉起 | **`panel_controls=profiler`**；panel 开（694→886）；boot=1 |
| `E3QUINT-INSTR` panel 先开再 instrument | — | general | `ses_e1dcf4f05ffePxGi9XG7WJ969M` | PL 直接拉起 | `PROFILE_NO_OVERLAP`；profile 覆盖 panel 段；P0 未复现；34/34 自检 |
| `N-PREWARM-4096` build-only + 隔离 cache | `P-IS-2` | general | `ses_e1dc14386ffeZS3xtM7W3mfpjh` | PL 直接拉起 | **10/10 PASS（88/88）**；峰值 ≤919.8MB；**U-23/U-32 已闭合** |

> E3⁵ control：无 instrument 时 panel 正常打开（evaluate <15ms）⇒ E3⁗ panel 失败**很可能是 instrument-before-panel 器械假象**（`note §26.1`）。
> E3⁵ instrument：panel 先开、instrument 后置 ⇒ profile 覆盖 panel 窗口但 busy 4%/ratio 0.31%，**P0 未复现**（`note §26.2`）。
> N：build-only 4096（total 2537.8MB）+ 隔离 cacheDir ⇒ s10 915MB、10 片全 PASS（`note §26.3`）。
> V2：`-02` 仍 `awaiting_human`；public 零写入。

### 11.15 崩溃检讨 / E4b 安全补丁 / 恢复批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `P0-REPRO-2`（被中断） | — | general | 当前不可判定（工具执行被中断，无返回） | PL 直接拉起 | 未完成（无证据）；随后发生系统重启 |
| `E4B-SAFE-PATCH` 安全补丁 | — | general | `ses_e1d85964cffeDHXVr0FbOSfo0J` | PL 直接拉起 | 就绪（P0-1..4 落点；9/9 初版） |
| `E4B-SAFE-VERIFY` 复核 1 | — | general | `ses_e1d6fbe0bffe5l11bH2y32tiCy` | PL 直接拉起 | `部分采信`（D1 stall / case-1 绿 / 9500-8192） |
| `E4B-SAFE-FIX` 修订 | — | general | `ses_e1d67c74effeBAbXcu6T6Wdr5x` | PL 直接拉起 | 修订落盘（12/12 + 13/13） |
| `E4B-SAFE-VERIFY2` 复核 2 | — | general | `ses_e1d6fbe0bffe5l11bH2y32tiCy`（resume） | PL | `仍非全部关闭`（obs 签名含 `len(http_samples)`） |
| `E4B-SAFE-R2` R2-1/R2-2 收口 | — | general | `ses_e1d5137a9ffeWBsu8rSx76TKdn` | PL 直接拉起 | R2-1（状态签名）/R2-2（rp owner）落盘；16/16 |
| `E4B-SAFE-VERIFY3` 终检 | — | general | `ses_e1d6fbe0bffe5l11bH2y32tiCy`（resume） | PL | **R2-1/R2-2 关闭；补丁整体「可采信（静态层）」** |
| `SHARED-RECOVER-R3` 重启后恢复 | — | general | `ses_e1d6fac7bffemdCnRNl1PsvO4V` | PL 直接拉起 | **PASS**：guard 19112 / kernel 15880 / lease ready；8770 DOWN（未启动） |

> 崩溃检讨：`ops/crash_20261116/CRASH_REVIEW.md` = **不可归因/当前不可判定**；事实级装置问题（detach/cleanup/资源门盲区/HTTP 形态）已在补丁修复（`note §27.1–27.2`）。
> E4b live **仍冻结**；桥 8770 **DOWN**；V2 治理本轮**不可达**（最后已知 `awaiting_human`）；public 零写入。

### 11.16 M2 桥闭环 / E4b hardened 单次尝试 / V2 轮询批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `F701A-M2` 新中层（替换旧 PL 僵死叶链） | — | general（主线程拉起） | 待主线程回填（本会话不可自证 task_id） | 主线程 task 工具拉起 | 进行中（本批已收口） |
| `BRIDGE-CLOSE` 有界检查 | — | 主线程（非 subagent） | 主线程（非 subagent） | 本叶只读 | **PASS**：8770 healthz 200 / 4096 health 200 / session/status 200；channel=up |
| `E4B-LIVE-1` hardened 单次 | — | 主线程（非 subagent，F40 入口） | 主线程（非 subagent） | 本叶执行 | **FAIL（器械 D-T2，0 boot，不重试）**：F40 run `20261116T063248Z_24224` |
| `V2-POLL` 治理查询 | — | 主线程（非 subagent） | 主线程（非 subagent） | 本叶只读 | `-02` = `awaiting_human`；治理可达；public 零写入 |

> 桥：8770 **up**（`kernelChannel=up`、`kernel_backend.health=true`、b7 running `persistentInconsistencies=0`）；23333/5173/5230/9390/23390 FREE；旧叶 detach 实例**无残留**（`note §28.2`）。
> E4b：hardened runner `--phase run` 在 preflight 即崩——`read_json` 缺 `dev_lock.json`（`e4b_safe_runner.py:677`）+ `finally` 缺 `sentinel_dev.json`/`cleanup.json`（`:2023`/`:2185`）；**未 spawn dev、0 boot、无 STALL**；**不重试**（`note §28.3`、`checklist §18.18`）。
> V2：`-02` `awaiting_human`（content_hash `75469517…`）；治理查询可达；public 零写入；未调 Geass。
> 新残余 `U-39`（runner 缺文件不容错）；`U-37` 关闭（桥 up）；`U-36` 仍开（live 无有效观测）。

### 11.17 U-39 修复 / 独立复核 / E4b live r2 批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `U39-FIX` runner 缺文件容错 | — | 主线程（非 subagent） | 主线程（非 subagent） | 本叶执行 | **已完成**：`read_json`/`read_first_json_dict`/`ensure_cleanup_json`/`finally` 安全网；变化档 `20261116_模块0_U39_runner缺文件容错修复.md` |
| `U39-SELFTEST` 静态红先证 | — | 主线程（非 subagent，F40 入口） | 主线程（非 subagent） | 本叶执行 | **14/14 PASS**（`rev_u39_2/f40_selftest`，wall 14.966s；两新案 RED/GREEN/self 全 true、sha_pinned） |
| `U39-REVIEW` 独立只读复核 | — | general（独立叶） | `ses_e1cebe3e5ffeqM3GOicjznYMJa` | 主线程 task 拉起（两轮 resume） | 首轮 `BLOCK`（HARD-1/2/3+SOFT-1）→ 修复 → **`PASS_WITH_RESIDUALS`**（HARD 全关、无新回归） |
| `E4B-LIVE-2` hardened 单次（复核后） | — | 主线程（非 subagent，F40 入口） | 主线程（非 subagent） | 本叶执行 | **UNDECIDABLE(seed) / F40 FAIL**：run `20261116T064858Z_12216`；preflight PASS、seed 夹具 hot journal、0 boot、cleanup_ok=true、**无 STALL、不重试** |
| `V2-POLL` 治理查询 | — | 主线程（非 subagent） | 主线程（非 subagent） | 本叶只读 | `-02` = `awaiting_human`；治理可达；public 零写入 |

> U-39：静态 14/14 + 独立复核 `PASS_WITH_RESIDUALS`；`U-39` **已关闭**（`note §29.1`）。
> E4b r2：seed `OperationalError: attempt to write a readonly database` = 夹具 D-T3（11:29 崩溃残留 hot journal）；**未 boot、未开 panel、无 STALL、不重试**（`note §29.2`、`checklist §18.19`）。
> 副作用：只读诊断探针 `mode=rw quick_check` 回滚并删除 `agents.db-journal`（db mtime 14:49:53）——如实登记；未据此重跑。
> 新残余 `U-40`（preflight 缺 DB 可写性/热日志检查）；`U-41`（`cleanup.boot_count` 未 boot 默认报 1，器械 D-T2）；`U-36` 仍开；`U-37` 关闭；V2 `-02` awaiting；public 零写入。

### 11.18 U-40/U-41 修复 / dry-run / E4b live r3 批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `U40-U41-FIX` 种子库门 + boot_count | — | 主线程（非 subagent） | 主线程（非 subagent） | 本叶执行 | **已完成**：`seed_db_ready` / `resolve_boot_count` / preflight 接入 / cleanup 修正；变化档 `20261116_模块0_U40种子库就绪门与U41_boot_count.md` |
| `U40-U41-SELFTEST` | — | 主线程（F40 入口） | 主线程（非 subagent） | 本叶执行 | **16/16 PASS**（`rev_u40u41_1/f40_selftest`，wall 16.043s；两新案 red/green/self 全 true） |
| `E4B-DRYRUN` preflight/seed | — | 主线程（F40 入口） | 主线程（非 subagent） | 本叶执行 | **PASS 3/3**（run `20261116T065541Z_17836`；preflight seed_db ok；seed 20 行；cleanup boot_count=0） |
| `E4B-LIVE-3` hardened 单次 | — | 主线程（F40 入口） | 主线程（非 subagent） | 本叶执行 | **BLOCKED(resource_rss_high)**：run `20261116T065606Z_9888`；child RSS 1132.473 > 1024；未到 panel/observation；**无 STALL、不重试** |
| `E4B-R3-CLEANUP` 收尾 | — | 主线程（F40 入口） | 主线程（非 subagent） | 本叶执行 | **PASS**（run `20261116T065701Z_27728`；cleanup_ok=true；boot_count=1/source=repro_state；residual=[]）；手动移除 dead-owner dev_lock |
| `V2-POLL` 治理查询 | — | 主线程（非 subagent） | 主线程（非 subagent） | 本叶只读 | `-02` = `awaiting_human`；public 零写入 |

> U-40/U-41：静态 16/16 + dry-run 3/3；**两项关闭**（`note §30.1–30.2`）。
> E4b live r3：F40 外层 1024MB RSS 门阻断（dev 树 1132.5MB），装置门非产品红/绿；**无 STALL、不重试**（`note §30.3`、`checklist §18.20`）。
> 新残余 `U-42`（F40 1024 与重载 dev 树冲突；需人类批准 1536 重载例外）；`U-36` 仍开；V2 awaiting；public 零写入。

### 11.19 E4b live r4（1536 专属授权）批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `E4B-R4A` 前置状态阻断 | — | 主线程（F40 入口） | 主线程（非 subagent） | 本叶执行 | **BLOCKED(boot_already_attempted_single_boot_policy)**：preflight/seed PASS，0 boot；r3 `repro_state.boot_attempted=true` 陈旧；状态已保留至 `live_20261116_r4/repro_state_stale_r3.json` 并复位（前置修复，非 boot 重试） |
| `E4B-R4B` 首次 boot（1536） | — | 主线程（F40 入口） | 主线程（非 subagent） | 本叶执行 | **BLOCKED(resource_rss_high)**：run `20261116T072005Z_28300`；child RSS **1724.332** > 1536；wall 6.158s；未到 panel/observation；**无 STALL、不重试** |
| `E4B-R4B-CLEANUP` 收尾 | — | 主线程（F40 入口） | 主线程（非 subagent） | 本叶执行 | **PASS**：run `20261116T072057Z_9932`；`cleanup_ok=true`；`boot_count=1`/`repro_state`；`residual_alive=[]`；移除 dead-owner dev_lock（27084 dead） |
| `V2-POLL` 治理查询 | — | 主线程（非 subagent） | 主线程（非 subagent） | 本叶只读 | `-02` = `awaiting_human`；public 零写入 |

> r4a：前置状态阻断（U-43），未 boot；r4b：**人类授权 1536 下的首次 boot**，被 F40 RSS 门阻断；真实峰值 1724.332MB（`note §31.1–31.2`、`checklist §18.21`）。
> panel/HTTP/120s 静默未触及；不得写 REPRODUCED/NOT_REPRODUCED/PASS。
> 新残余 `U-43`（cleanup 不复位 aborted run 的 `boot_attempted`）；`U-42` 更新（峰值 1724.332 >1536；需专项授权或 F40 dev-tree 采样口径修正）；`U-36` 仍开；V2 awaiting；public 零写入。

### 11.20 U-43 修复 / U-42 选项包（静态批）台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `U43-FIX` cleanup 复位 | — | 主线程（非 subagent） | 主线程（非 subagent） | 本叶执行 | **已完成**：`should_reset_boot_attempt` + cleanup 复位/报告字段；变化档 `20261116_模块0_U43_cleanup复位boot_attempted.md` |
| `U43-SELFTEST` | — | 主线程（F40 入口） | 主线程（非 subagent） | 本叶执行 | **17/17 PASS**（`rev_u43_2/f40_selftest`，wall 14.046s；`u43_boot_attempt_reset` red/green/self 全 true） |
| `U43-RESET-VERIFY` 端到端 | — | 主线程（F40 入口） | 主线程（非 subagent） | 本叶执行 | **PASS**（run `20261116T072605Z_21960`；`boot_attempt_reset=true`、`before_reset=1`、`boot_count=0`、`reset_after_aborted_run`；state 已复位） |
| `U42-OPTIONS` 选项包 | — | 主线程（非 subagent） | 主线程（非 subagent） | 本叶只读整理 | **报告已出**：`.trae/documents/20261116_模块0_U42_F40_RSS与dev树选项包.md`；①专项上限 / ②F40 采样口径；**未实施、未跑 live、未改 AGENTS** |
| `V2-POLL` 治理查询 | — | 主线程（非 subagent） | 主线程（非 subagent） | 本叶只读 | `-02` = `awaiting_human`；public 零写入 |

> U-43：静态 17/17 + cleanup 复位端到端 PASS；**已关闭**（`note §32.1`）。
> U-42：选项包已出但**仍开**；本批不实施、不提上限、不跑 live（`note §32.2`）。
> `U-36` 仍开；`U-39/U-40/U-41` 关闭；`U-37` 关闭；V2 awaiting；public 零写入。

### 11.21 E4b live r5（2048 专项授权）批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `E4B-R5` hardened 单次（2048） | — | 主线程（F40 入口） | 主线程（非 subagent） | 本叶执行 | **BLOCKED(resource_rss_high)**：run `20261116T073414Z_14584`；child RSS **2224.137** > 2048；wall 13.006s；vite/cdp 已起、api false；未到 panel/observation；**无 STALL、不重试、不再提上限** |
| `E4B-R5-CLEANUP` 收尾 | — | 主线程（F40 入口） | 主线程（非 subagent） | 本叶执行 | **PASS**：run `20261116T073515Z_15236`（3.184s）；`boot_attempt_reset=true`、`boot_count=0`/`before_reset=1`/`reset_after_aborted_run`、`residual_alive=[]`；移除 dead-owner dev_lock（15936 dead） |
| `V2-OBSERVE` 只读 | — | 主线程（非 subagent） | 主线程（非 subagent） | 本叶只读 | `-02` = `awaiting_human`；`public/schema/terminal/` **不存在**；`U0_kernel_adapter.pyi` @2.0.0 存在但未含 V2 `fetch_terminal`；public 零写入 |

> r5：preflight/seed PASS；真实峰值 **2224.137MB**（>2048）；`U-42` 更新（不再提上限，长期解 = 选项 ②）（`note §33.1`、`checklist §18.23`）。
> panel/HTTP/120s 静默未触及；不得写 REPRODUCED/NOT_REPRODUCED/PASS。
> U-43 复位端到端生效；`U-36` 仍开；V2 awaiting；public 零写入。

### 11.22 W8 组级语义层（V2 复核 / TX-3 / BP-2）台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `V2-REVIEW` 落盘只读复核 | — | general | `ses_e1caf9c3cffeDNZgJt2hxJNoTt` | M2 task 拉起 | **PASS_WITH_RESIDUALS**：10 文件哈希 MATCH / pyi 2.1.0 / E-9 全过；族 CHANGELOG 头部“草案”矛盾 + G-5 后置不可复现 + public pycache；未写 public |
| `TX-3` adapter 终止 submit/query | `F701a-P-TX-3` | general | `ses_e1caf85e5ffe0O6B50YAX117i5` | M2 task 拉起 | **完成（未自闭合）**：四函数 + `_tx_*`；H1/H2/H3 修复；F40 `20261116T085740Z_32664` PASS 2/2；RED 28/28 + GREEN 31/31；`test_u0.py` 77 OK |
| `TX-3-REVIEW` 独立复核 | — | general | `ses_e1c8bf096ffe6Gxk3JeYMY3pIa` | TX-3 拉起方捕获 | **PASS_WITH_RESIDUALS**：H1/H2/H3 关闭；S1-S8 基本成立；残余 = 真实 `request_termination` 仍 `TX_UNAVAILABLE`（模块i 无 durable V2 路由） |
| `BP-2` bridge V3 路由/透传/501 | `F701a-P-BP-2` | general | `ses_e1c5bb5f0ffeoQH6uHVnyJfhXP` | M2 task 拉起（TX-3 复核后） | **完成（未自闭合）**：`_BP2_NATIVE_ROUTES` state/active + message after_seq + SSE + 501；H1/S1/S2/S5 修复；F40 `20261116T102714Z_30508` PASS 2/2；31 tests + 79 回归 |
| `BP-2-REVIEW` 独立复核 | — | general | `ses_e1c2e195fffeJQAmodckbnPy4o` | BP-2 拉起方捕获 | **PASS_WITH_RESIDUALS**：H1/S1/S2/S5 关闭；残余 = S1 legacy 第二源测试未真覆盖 / S5 非逐条 RED / S3/S4 UNDECIDABLE / 无 live |
| `W8-GROUP` 组级契约 | — | 主线程（非 subagent） | 主线程（非 subagent） | M2 编排 | 组级接口/写面清单已落；TX 先写、BP 后写；共享 `u0_kernel_adapter.py` 仅 TX 写 |

> V2：10 文件哈希 MATCH、pyi 2.1.0、E-9 全过；**族 CHANGELOG 头部“草案/未落盘”矛盾** + G-5 后置不可复现 + public pycache 事实（需 Geass/人类处理；M2 不写 public）（`note §34.1`）。
> TX-3：F40 `20261116T085740Z_32664` PASS 2/2；真实 `request_termination` 仍 `TX_UNAVAILABLE`（模块i 无 durable V2 终止路由）；TX-3 未闭合（`note §34.2`、`checklist §18.24`）。
> BP-2：F40 `20261116T102714Z_30508` PASS 2/2；S3/S4 `UNDECIDABLE` 交 INT/通道 B；BP-2 未闭合（`note §34.3`）。
> F701-a / TX / BP 均未闭合；R14 未跑；未写 current-note。

### 11.23 W9（V2 残留 / TX-4A / BP-3）批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `V2-RESIDUAL` CHANGELOG/pycache | — | Geass | `ses_e1c0ca261ffehM1oBOE17g1uYz` | M2 task 拉起 | **完成**：CHANGELOG doc-only（old `6bd73287…` → new `3909a296…`）；pycache 删除；landed 11/12 预期；validate_contract PASS；POST_LANDING_CORRECTION |
| `G5-POST-LANDING` 口径 | — | 主线程（非 subagent） | 主线程（非 subagent） | 本叶执行 | `v2_landing_check.py` 落盘后 `post_landing_skip=true`；`VALIDATION_COMMANDS §6/§7` 标注仅落盘前；F40 `20261116T112529Z_13280` PASS |
| `TX-4A` durable `/terminate` | `F701a-P-TX-4` | general | `ses_e1c0c8750ffeRW40xSowRrNLVF` | M2 task 拉起 | **完成（未自闭合）**：模块i durable 控制面 + `POST /session/{id}/terminate` + adapter；F40 `20261116T110011Z_12068` PASS 4/4；模块i 345 passed；TX-4 scope/cascade 部分 |
| `TX-4A-REVIEW` | — | general | `ses_e1bfabcd5fferFg8BZbEvMK0qg` | TX-4A 拉起方捕获 | **PASS_WITH_RESIDUALS**（HARD 0；SOFT 4：/state HTTP 断言、5000 探测、TX_NOT_FOUND、expected_state_seq） |
| `BP-3` terminal 投影 | `F701a-P-BP-3` | general | `ses_e1c0c7398ffeQp3V68JWnr2qME` | M2 task 拉起 | **完成（未自闭合）**：`session.terminal` → compat `session.idle` + additive terminal；F40 `20261116T105821Z_17496` PASS 3/3；post-TX-4A 复跑 `20261116T112233Z_25260` PASS 3/3 |
| `BP-3-REVIEW` | — | general | `ses_e1bfaa842ffe1U1DKpvo5Mumx8` | BP-3 拉起方捕获 | **PASS_WITH_RESIDUALS**（HARD 0；SOFT 7；FC-BP-3 3e 待 adapter `_map_v1_event` 映射） |

> V2：CHANGELOG doc-only 11/12 为预期偏差；pycache 已清；G-5 落盘后 skip 已标；M2 只读复核通过（`note §35.1`）。
> TX-4A：durable `/terminate` + adapter；TX-4 scope/cascade = 部分；**TX-4A 未闭合**（`note §35.2`）。
> BP-3：桥侧 terminal 投影完成；post-TX-4A 复跑 PASS；**BP-3 未闭合**（FC-BP-3 3e adapter 映射待 TX 串行）（`note §35.3`）。
> 写面：adapter 归 TX，bridge 归 BP，文件不相交；各自独立复核。F701-a/TX/BP 未闭合；R14 未跑；未写 current-note。

### 11.24 W10（adapter 映射 / BP-3 3e / TX-5·6·7 / BP-7·8）批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `TX-MAP` adapter `session.terminal` 映射 | `F701a-P-TX-MAP` | general | `ses_e1be36f15ffeZKaFX4NrR88KS0` | M2 task 拉起 | **完成（未自闭合）**：terminal→compat idle+terminal；adapter `6157904b…`；F40 `20261116T114354Z_22428` PASS 5/5 |
| `TX-MAP-REVIEW` | — | general | `ses_e1bc94027ffewDVRCV8rVeYf02` | 拉起方捕获 | **PASS_WITH_RESIDUALS**（HARD 0；标签夸大/跨项 gate 已登记） |
| `BP-3-3E` compat 适配（resume） | `F701a-P-BP-3` | general | `ses_e1c0c7398ffeQp3V68JWnr2qME` | M2 task 拉起 | **完成（未自闭合）**：识别 compat idle+原始 terminal，不双发；FC-BP-3 3e PASS；F40 `20261116T115320Z_33648` PASS 3/3 |
| `BP-3-3E-REVIEW` | — | general | `ses_e1bc93272ffeSRvmTk59q1J93z` | 拉起方捕获 | **PASS_WITH_RESIDUALS**（HARD 0；文档/深度/私有依赖 SOFT） |
| `TX-5/6/7` replay/fencing/consumer | `F701a-P-TX-5-7` | general | `ses_e1bc19dbcffesl11BeHnw3hucr` | M2 task 拉起 | **完成（未自闭合）**：F40 `20261116T123158Z_32780` PASS 5/5；模块i 348；跨批 `20261116T123317Z_28140` PASS 3/3 |
| `TX-567-REVIEW` | — | general | `ses_e1ba4dba7ffeDi1pfg7UdPnhOp` | 拉起方捕获 | **PASS_WITH_RESIDUALS**（HARD 0；TX-6 自检计数/FC-TX-7.2/TX-5 首窗等 SOFT） |
| `BP-7/8` compat/reconcile | `F701a-P-BP-7-8` | general | `ses_e1bc18eb0ffevjSLbccIOJqTRv` | M2 task 拉起 | **完成（未自闭合）**：F40 `20261116T121525Z_24176` PASS 4/4；bridge `5a30ce85…`；BP2 31/BP3 24/bridge 79 |
| `BP-78-REVIEW` | — | general | `ses_e1ba4c83affe4yarSPz6pwHr8a` | 拉起方捕获 | **PASS_WITH_RESIDUALS**（HARD 0；BP-8 越锚定写面/8c/8d/7b/7d SOFT；S3/S4 UNDECIDABLE） |

> TX-MAP：adapter `6157904b…`；F40 PASS 5/5；BP-3 旧 tracker 冲突由选项 A（BP 适配）解决（`note §36.1–36.2`）。
> BP-3 3e：FC-BP-3 3e PASS；bridge `b132b175…`；F40 PASS 3/3；BP-78 回归在最终 bridge `5a30ce85…` 覆盖 BP3 24 tests（`note §36.2`）。
> TX-5/6/7：F40 PASS 5/5；模块i 348；SOFT（TX-6 自检计数、FC-TX-7.2、TX-5 首窗/LEI/stub、无代码级 watchdog）（`note §36.3`）。
> BP-7/8：F40 PASS 4/4；S3/S4 UNDECIDABLE；BP-8 写面待 PL 追认/回滚（`note §36.4`）。
> 写面：adapter 归 TX，bridge 归 BP，文件不相交；各自独立复核；F701-a/TX/BP 未闭合；R14 未跑；未写 current-note。

### 11.25 W11（BP-8 写面裁定 / TX 证据 / INT 矩阵 / 收口输入）批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `BP8-ADJUDICATION` 写面裁定 | — | 主线程（非 subagent） | 主线程（非 subagent） | M2 组级裁定 | **追认**：BP-8 桥侧 additive 写面（`_bp8_*` + tracker conflict 分支；`_ROUTES` 冻结表不动；不改核/public）；依据 FC-BP-8 8d 强制 `BRIDGE_COMPAT_NATIVE_CONFLICT`/current_undecidable；draft BP tasks 已更新；fixed `.anchors` 待 Homura/PL 同步；回滚锚 `b132b175…` |
| `TX-567-EVIDENCE` | — | general | `ses_e1b951bfbffeN7aZVjRW4VlqdB` | M2 task 拉起 | **完成**：TX-6 计数 16；FC-TX-7.2 UNDECIDABLE；TX-5 首窗/LEI/Stub 登记；watchdog 110s；F40 `20261116T130439Z_18680` PASS 5/5；回归 348 |
| `INT-W11` S3/S4 矩阵 | — | general | `ses_e1b950a32ffeXGcVL2qDsqMfvZ` | M2 task 拉起 | **完成（未自闭合）**：`int_w11_20261116/**` 25 行 14 PASS/3 BLOCKED/8 UNDECIDABLE；S3/S4 UNDECIDABLE；INT 不可收口 |

> BP-8：追认桥侧 additive 写面（FC-BP-8 8d 运行时判据所需）；旧 `tasks.md`“不改桥”作废；固定 `.anchors` 仍待 Homura/PL 同步（M2 未改 `.anchors`）（`note §37.1`、组级契约 §11.1）。
> TX-567-EVIDENCE：F40 `20261116T130439Z_18680` PASS 5/5；FC-TX-7.2 = UNDECIDABLE（IS 不在 TX 写面）；TX-5 首窗/LEI/Stub；watchdog 已加（`note §37.2`）。
> INT-W11：矩阵 `test_reports/f701a/integration/int_w11_20261116/**`；S3/S4 UNDECIDABLE；TerminalView//state//active 无产品调用点 = BLOCKED；INT 不可收口（`note §37.3`）。
> 收口判定：F701-a **不可进入已闭合收口**，只能收口输入准备；FC0–FC5/INT/R14/E4b/P0 未满足（`note §37.4`）。R14 未跑；未写 current-note。

### 11.26 W12（INT demand-first / BP-8 固定锚点 / V2 收口输入 / 残余分类）批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `BP8-ANCHOR-SYNC` 固定锚点 | — | Homura | `ses_e1b84523bffeipeJQgUBKHuNap` | M2 task 拉起 | **已同步**：fixed BP tasks:143 边界行 = W11 裁定；sha `47af…`→`e1d6…`；FIXED gen2；17/17 一致；证据 `review/bp8_anchor_sync_20261116/**` |
| `INT-W12-DEMAND` 消费者审计 | — | general | `ses_e1b84444cffepNbRNDsBOPtIx1` | M2 task 拉起 | **完成（未自闭合）**：TerminalView/applyTerminalView、`/state`、`/active` 均无产品消费者；f39 terminalFacts 不等价 V2；demand-first UNCLOSED；矩阵 `int_w12_20261116/**` |

> BP-8：固定 `.anchors` 已由 Homura 同步（非 M2 直写）；回滚 = `review/bp8_anchor_sync_20261116/before/**`（tasks `47af…` / FIXED gen1 `4a46…`）；未改 public/产品（`note §38.2`）。
> INT：三链 demand-first UNCLOSED；建议集成点（模块12 `ClusterTreeCanvas.terminalFacts` / cherry host）未实施；不得伪造消费者（`note §38.1`）。
> V2 收口输入：人类接受 11/12 doc-only + G-5 后置 skip；回滚 `6bd73287…`（3232B）；M2 未写 public（`note §38.3`）。
> 残余分类：TX-4/TX-6/BP-8 8c/8d/7b/7d 静态可补；TX-5 部分/通道 B；TX-7.2/S3/S4/E4b/P0/R14 需人类/通道 B；INT 三链 BLOCKED(demand-first)（`note §38.4`）。
> 收口判定：F701-a 不可进入已闭合收口，只能收口输入准备；R14 未跑；未写 current-note。

### 11.27 W13（V2 12/12 / INT host 三链 / S3·S4 解释）批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `V2-12/12` test artifact | — | 主线程（非 subagent） | 主线程（非 subagent） | M2 直接 | **完成**：MANIFEST/package copy 同步；`--landed` 12/12、package 14/14、G-5 post skip、contract 17/22；public 未改 |
| `INT-EXPORT` 模块12 | — | general | `ses_e1b7659d7ffetaZaRAraGnO2dX` | M2 task 拉起 | **完成（未自闭合）**：barrel 导出 + `applyTerminalViewToFact`；11/11 + 262 domain + tsc PASS |
| `INT-HOST` cherry host | — | general | `ses_e1b67835dffeYr0KrnoxGQhpuI` | M2 task 拉起 | **完成（未自闭合）**：`/state`/`/active` main + IPC/preload + hook V2 facts；红 15/15 failed → 绿 15/15；hook 14/14；id 空间错配 UNDECIDABLE |

> V2：`--landed` 12/12 已修（`test_reports/f701a/tx/v2_fix_12of12_20261116/**`）；public 第 46 行历史说明保留；`POST_LANDING_CORRECTION` 已记录 MANIFEST 更新（`note §39.1`）。
> INT：三链已从 0 消费者变为 host 调用（`EurekaAgentService.ts:4467/4479`、`useClusterTerminalFacts.ts:208-289`、`applyTerminalViewToFact`）；但 id 映射 UNDECIDABLE，未闭环（`note §39.3`）。
> S3/S4：`INT_W12_CLOSEOUT_INPUTS.md §四·补` 已加人话解释；维持 UNDECIDABLE，不要求本轮人类裁决（`note §39.4`）。
> F701-a 仍不可闭合；R14 未跑；未写 current-note。

### 11.28 W14（INT id 映射 / completed / TX·BP 静态残余 / INT 矩阵）批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `INT-ID-MAP`（resume INT-HOST） | — | general | `ses_e1b67835dffeYr0KrnoxGQhpuI` | M2 task 续接 | **完成（未自闭合）**：`EurekaAgentService.ts:3328 resolveParentRelay`（sessions∪childRelays∪kernelToCherry）+ `:4483 cherry_session_id`；hook `pickV2FactKey :98/:299/:313`；SOFT-1 `mergeV2Facts :139/:333` 持久合并；main 6/6、回归 15/15/6/6、hook 14/14、tsgo PASS；F40 hook key BLOCKED(resource) |
| `TX-STATIC-W14` | — | general | `ses_e1b577389ffeBZpLG2GI9j2UzO` | M2 task 拉起 | **完成（未自闭合）**：TX-4 纯函数 RED 10/GREEN 7；`router.py:528-541` `TX_INVALID_SCOPE` → `UNCLOSED(static_wiring)`；TX-6 旧 token `TX_FENCED`；F40 `20261116T141341Z_29108` PASS 3/3；模块i 350 |
| `BP-STATIC-W14` | — | general | `ses_e1b576839ffegZzKKf7rVqouTK` | M2 task 拉起 | **完成（未自闭合）**：8c cached_at / 8d raw+winner / 7b·7d tests；F40 `20261116T141004Z_34644` PASS 4/4；bridge `ddea35e4…`；adapter 未改 |
| `W14-REVIEW` | — | general | `ses_e1b4753f3ffeDuznuSjwna0C32` | M2 task 拉起 | **PASS_WITH_RESIDUALS**：SOFT-1 关闭；SOFT-R1（红先证类型）；INFO（v2Facts 无上限、tsgo 无持久日志等）；未改文件 |

> INT：id 映射从“UNDECIDABLE”变为**静态已接**（真实 `resolveParentRelay` + cherry key + SOFT-1 持久合并）；仍非闭环（未映射、run 维度、`/active` 时序、live）（`note §40.1`）。
> completed：保持 fail-closed `fact_withheld:reason:completed`；UI 完成映射属 owner 决策（`note §40.2`）。
> TX：TX-4 纯函数静态 PASS、路由 `TX_INVALID_SCOPE` 不窄化；TX-6 commit `TX_FENCED`；并发 commit race 残余（`note §40.3`）。
> BP：8c/8d PASS、7b/7d 部分 UNDECIDABLE；bridge `ddea35e4…`；adapter 未改（`note §40.3`）。
> INT 矩阵 `int_w14_20261116/int_matrix_w14.json`：INT 不可收口；F701-a 不可闭合；R14 未跑；未写 current-note。

### 11.29 W15（TX-4 受理面接线 / INT run gate 设计 / completed owner / TX·BP 残余）批台账（2026-11-16，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `TX4-WIRE` scope/cascade 受理面 | — | general | `ses_e1b2f6bccffeqec07zEnYEkBT3` | M2 task 拉起 | **完成（未自闭合）**：router/store/adapter 接线；S1/S2/S3/F1/F2/F4 关闭；wire 15/15、module i 351、adapter 30/33、u0 77+14、terminal 14；实际终止执行未接线 |
| `INT-V2-GATE` run 维度/owner | — | general | `ses_e1b2f5d0bffePRkRicaukEyWzR` | M2 task 拉起 | **设计 only（未自闭合）**：D1 fact 无 run / D2 裸合并绕过 f39 门；推荐两阶段门 + 极性 A；completion owner A/B（默认 B） |
| `TX6-RESIDUAL` | — | general | `ses_e1b577389ffeBZpLG2GI9j2UzO` | M2 task 续接 | **A PASS_STATIC / B PARTIAL_UNDECIDABLE**：old-token failed state 可静态闭合；并发 commit 需产品互斥；F40 `20261116T144630Z_34912` 1/1 |
| `BP78-RESIDUAL` | — | general | `ses_e1b576839ffegZzKKf7rVqouTK` | M2 task 续接 | **7b PARTIAL / 7d STATIC_CLOSABLE_NOT_APPLIED**：7d native model 有源（readmodel/projector），bridge 未补 model；无产品写 |
| `TX4-REVIEW` | — | general | `ses_e1b1ac481ffeVoGKopE1jipdua` | M2 task 拉起 | **PASS_WITH_RESIDUALS**：S1/S2/S3/F1/F2/F4 关闭；N1 发现总预算下批；N2–N9 INFO |

> TX-4：受理面已接（`scope.kind=node|subtree|set` 解析 + durable `resolved_targets_json/scope_digest/tree_version`；`find_existing` 先回放后发现；strict 有界翻页）；**实际子会话终止执行/`children_first` 运行时/迟到子/`expected_*` 未接线**（`note §41.1`）。
> INT：run gate 设计 only；D1+D2 必须同修；V2 run 字段缺失 `UNDECIDABLE`（需 s0601）；completed 默认 B withheld（`note §41.2/41.3`）。
> TX-6：A 旧 token failed state PASS_STATIC；B 并发 commit `PARTIAL_UNDECIDABLE`（非门禁）；BP 7b `PARTIAL`、7d 静态补源建议未落盘（`note §41.4`）。
> 矩阵 `int_w15_20261116/int_matrix_w15.json`：INT 不可收口；F701-a 不可闭合；R14 未跑；未写 current-note。

### 11.30 W16（TX-4 实际终止执行 / BP-8 7d / INT 输入）批台账（2026-11-17，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `TX4-EXEC` 实际终止执行 | — | general | `ses_e1af42c3effeYwJR55Yx60pjbd` | M2 task 拉起 | **完成（未自闭合）**：node/subtree/set 实际 interrupt + terminal 验证；children_first/父失败/迟到/expected/actor/recover/replay state；HARD-1/2/3 + SOFT + R3-1 修复；17/17、16/16、module i 355；复核 PASS_WITH_RESIDUALS |
| `BP7D-MODEL` bridge model | — | general | `ses_e1af42108ffeceE3zrh8Bb96hM` | M2 task 拉起 | **完成（未自闭合）**：bridge BP-2 compat 补 `model`；红/绿/5/5；bridge `5EDF4381…`；routes 42/2 未变 |
| `INT-W16-INPUT` 人类批准输入 | — | general | `ses_e1af4151affeDDAsjY6mkPhmR2` | M2 task 拉起 | **设计 only（未自闭合）**：6 项 awaiting_human；I-1 1C/1D、I-2 D2、I-3 B；无 s0601/契约 |
| `TX4-EXEC-REVIEW` | — | general | `ses_e1adfbae9ffedcLf5i1adMLB3F` | M2 task 拉起 | **PASS_WITH_RESIDUALS**：HARD-1/2(external)/3 + SOFT-1/2/3 + R3-1 关闭；残余内部错误码/IPC 鉴权/单所有者/live |
| `BP7D-REVIEW` | — | general | `ses_e1adfb02affet3WvpahLxqgWU0` | M2 task 拉起 | **PASS_WITH_RESIDUALS**：离线切片可整合；live/Cherry 端到端残余 |

> TX-4：execution slice 1 已接；`session.terminal` 仍唯一由 executor 写；父失败不写 completed；expected/actor 已接；`recover_open` 消除 pending 悬挂（单所有者）；回放 state truthful。**未闭合**：HARD-2 内部 `model_*`/`TOOL_ROUND_LIMIT` 命名空间、HARD-1 无 shard IPC 鉴权、HARD-3/R3-2 单所有者、父 terminal 后迟到子仅报告、N1、无 live（`note §42.1`）。
> BP-8 7d：bridge-local `raw["data"]["model"]` 补源离线 PASS；真实核/Cherry 端到端 = INT/通道 B（`note §42.2`）。
> INT：6 项 awaiting_human；I-1 run 字段推荐 1C `run_start_seq`（不批 1D）；I-2 D2 覆盖点需 owner；I-3 默认 B；无 s0601 仅 P3/P5/P6/P8/P12（`note §42.3`）。
> 矩阵 `int_w16_20261116/int_matrix_w16.json`：TX4 WIRED(execution_slice_1)；BP7D PASS_OFFLINE；INT AWAITING_HUMAN；INT/F701-a 不可收口；R14 未跑；未写 current-note。

### 11.31 W17（s0601 1C / INT A′ 门 / BP-RUNSEQ / I-3 B）批台账（2026-11-17，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `S0601-GEASS` 1C 契约 | — | Geass | `ses_e195a38d5ffe0aWOb15EtIcPxI` | M2 task 拉起 | **PASS（public 1.1.0）**：两份 schema + 两份 CHANGELOG；pre RED/post GREEN 10/10+boundary 18/18；sha terminal `c5814e07…`/state `6d8fec74…`；`__pycache__` 越界待人类 |
| `INT-GATE-A′` 1C/A′ | — | general | `ses_e195a25a6ffeh0ttulqcpDVtIX` | M2 task 拉起 | **完成（未自闭合）**：runGate/A′/completed B；domain 17/17、host 13/13、module12/v2key/f39 全绿；tsc/tsgo PASS；复核 PASS_WITH_RESIDUALS |
| `BP-RUNSEQ` 生产填充 | — | general | `ses_e19457138ffe05WnE2VKHx5Obn` | M2 task 拉起 | **完成（未自闭合）**：桥侧 run_start_seq 捕获/输出；绿 1/1；bridge `26b22bff…`；routes 42/2；复核 PASS_WITH_RESIDUALS |
| `S0601-REVIEW` | — | general | `ses_e1945568dffeap7YZlUh8z3Z3X` | M2 task 拉起 | **PASS_WITH_RESIDUALS**：契约/sha/CHANGELOG 核过；`__pycache__`/header 残余 |
| `INT-GATE-REVIEW` | — | general | `ses_e19456418ffeOgUS4m0HBScAmf` | M2 task 拉起 | **PASS_WITH_RESIDUALS**：SOFT-1/2/3/4/5 关闭 |
| `BP-RUNSEQ-REVIEW` | — | general | `ses_e1935b9c7ffeieMxCDdZ1s0Xsg` | M2 task 拉起 | **PASS_WITH_RESIDUALS**：捕获/null/有界/测试核过；SOFT-1/2 待处置 |

> s0601：契约 1.1.0 已由 Geass 落盘；public 仅这 4 文件（+ 自生 `__pycache__` 待人类）；生产端填充 = BP-RUNSEQ（桥侧）。
> INT：1C seq 门 + A′ + completed B 已实现；domain/host/module12/v2key/f39 绿；生产 P3 仍需真实 `/state`/live；A′ 重叠 run/迟到旧 fact/shared 订阅/`v2Facts` 无上限残余（`note §43.2`）。
> BP-RUNSEQ：桥侧 prompt 前捕获/`/state` additive；无历史/重启 null；直连模块i `/state` 未填充；compat 0/unknown 歧义；无 live（`note §43.3`）。
> 矩阵 `int_w17_20261116/int_matrix_w17.json`：s0601=Landed；INT=IMPLEMENTED_STATIC；BP-RUNSEQ=BRIDGE_ONLY；INT/F701-a 不闭合；R14 未跑；未写 current-note。

### 11.32 W18（SOFT-1 接受 / public 收尾复核 / F701-a 残余台账）批台账（2026-11-17，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `S0601-CLEANUP`（Geass） | — | Geass | `ses_e1920fea0ffetovD4sXoMbo02H` | M2 task 拉起 | **自述 PASS；实际未执行 public 写入**：pycache 已不存在/header 1.1.0 由并发写者 08:20:05 完成；Geass pre_state 采集于改后；验证/留痕完成 |
| `F701A-RESIDUAL-LEDGER` | — | general | `ses_e1920e976ffemu96Yj1ZzlZM94` | M2 task 拉起 | **完成（只读）**：50 项；静态 8/通道 B 11/人类 14/残余 14/不可判定 3；24 阻断；仍不可进入 closeout 输入 |
| `S0601-CLEANUP-REVIEW` | — | general | `ses_e19189000ffe6FQbxi8x2bVdp0` | M2 task 拉起 | **PASS_WITH_RESIDUALS**：现状验证成立；provenance/授权未归因；C6 open |

> SOFT-1：人类 W18 已接受（prompt 失败保留旧起点，无新 run）；已同步矩阵/note/checklist/BP README/变更档。
> public 收尾：pycache 不存在、header 1.1.0、validate 5/5 expected、`--landed` 3 drift（2 schema + CHANGELOG）；**不得写 Geass 删除/改写**；C6 open；`interface_stub/__pycache__` 保留。
> F701-a 残余：`closeout/w18_residual_ledger/F701A_RESIDUAL_LEDGER.json`；仍不可进入 closeout 输入；最大阻断 R14；次 E4b/U-42/P0/IS/S3S4/INT live。
> 未写 current-note；R14 未跑；E4b/MB/IS live 冻结。

### 11.33 W19（V2 MANIFEST 1.1.0 / V2 收口 / F701-a 残余）批台账（2026-11-17，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `V2-MANIFEST-1.1.0` | — | M2 直接（非 subagent） | M2 直接（非 subagent） | M2 直接（测试产物） | **完成**：MANIFEST 三条目 1.1.0；`history_1_0_0` + `previous_*`；`POST_LANDING_CORRECTION` 1.1.0 supersede；`--landed` 12/12、package 14/14、G5 25/25、contract 17/22；public 未改 |

> V2：MANIFEST 1.1.0 修正完成；public 1.1.0 未改；1.0.0 历史归档；`interface_stub/__pycache__` 9 pyc 保留；证据 `tx/v2_fix_12of12_20261116/w19_manifest_1_1_0/**`（`note §45.1`）。
> V2 复核：`ses_e19078eeeffegeGWdaqgFhN8rl` = PASS_WITH_RESIDUALS；CHANGELOG `previous_*` 已修正为 `3909a296…`/4516；original 1.0.0 `6bd73287…`/3232 仅记录不保留。
> W18 provenance：人类确认 08:20:05 写者 = 隔壁线程/本人；C6 closed_w19（`note §45.2`）。
> F701-a 残余：ledger 更新 V2-02/V2-04/V2-05；仍 50 项、24 阻断、**仍不可进入 closeout 输入**；最大 R14（`note §45.3`）。
> 未写 current-note；R14 未跑；E4b/MB/IS live 冻结。

### 11.34 W20（R14 报告设计 / R14 运行 / IS 静态）批台账（2026-11-17，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `R14-REPORT-DESIGN` | — | general | `ses_e18f6b05effe8tjmrRqBx4WFMO` | M2 task 拉起 | **完成（只读设计）**：`r14/report_design/R14_REPORT_SPEC.md`；M1–M7/S1–S8/反模式/R14-A/B/C/D 增量 |
| `R14-RUN` | — | general | `ses_e18e16724ffevKQw8hhQXKZJiY` | M2 task 拉起 | **BLOCKED(resource_avail_low 6067.3<6144)**：0/21；offset 60 READY→released；HTML/REPORT 已出；未重试 |
| `F701A-IS-STATIC` | — | general | `ses_e18f6a2e9ffeRSpT0VlhZEffqm` | M2 task 拉起 | **完成（只读）**：51 项；28 已闭合/14 可闭合/4 通道B/3 人类/0 UNDECIDABLE/2 BLOCKED；IS-6 BLOCKED |
| `W20-REVIEW` | — | general | `ses_e18c51393ffeZgpo7AQ0a405t9` | M2 task 拉起 | **PASS_WITH_RESIDUALS**：R14 设计/运行/IS 核过；SOFT-1 ledger（已修）、SOFT-2 CDP（已补）、SOFT-5 写面待确认 |

> R14：spec/设计已完成；运行在注入前被资源门 BLOCKED；`R14_REPORT.html`/`REPORT.md` 为 BLOCKED 记录，不含伪造数据；A/B BLOCKED、C/D UNDECIDABLE；通道 B 未跑；offset 60 已释放（`note §46.2`）。
> IS：静态矩阵 51 项；IS-02 被取代/移除；IS-6 零样本、IS-5 producer、IS-7 未全覆仍阻断；不能整体移除 IS 阻断（`note §46.3`）。
> 残余：R14 需释放 ≥1GB/宿主空闲窗口重跑；C 补 layout_hash/label_count；D 冻结 G8 词表 + commit_seq/longtask；B 尾条件；IS-6/5/7。
> F701-a 仍不可进入 closeout 输入；R14 未成功；未写 current-note。

### 11.35 W21（R14 重跑 / C·D / HTML）批台账（2026-11-17，append-only）

| 阶段标签 | [P]组 | subagent_type | actual agent id（逐字） | 来源 | 状态 |
|---|---|---|---|---|---|
| `R14-RUN-W21` | — | general | `ses_e18b5d778ffegkRV28QJpX9KOI` | M2 task 拉起 | **20 observed/21；spec-valid 4（batch）/6（case）**：no_retry_violated；D_total FAIL、A UNDECIDABLE、B/C FAIL、D UNDECIDABLE；HTML/REPORT 已出 |
| `R14-W21-REVIEW` | — | general | `ses_e187030a1ffeCR4RwiS1ngcFyO` | M2 task 拉起 | **PASS_WITH_RESIDUALS**；S-1/S-2/S-3 已修；S-4..S-7 残余 |

> R14 W21：前置门通过（avail 10427≥8192、CDP/store/kernel ready）；21 attempted、20 observed；case13 TIMEOUT；**最早 batch3 BLOCKED → valid_before=4（case级 6）**；20 标 `OBSERVED_WITH_RETRIES`，campaign spec verdict **UNDECIDABLE(spec_violation_no_retry)**（`note §47.2`）。
> observed：D_total p50 1439.8 FAIL；A 6.0ms UNDECIDABLE；B post_idle p95 1686.3 FAIL；C D_commit 105.2 FAIL（layout_hash 无基线）；D UNDECIDABLE（G5 20/20；G8 词表未冻结；commit_seq 不可采；longtask OBSERVED）。仅 single n=20（`note §47.3`）。
> 清理：offset 60 RELEASED；自起 PID 树 11 pid；共享 8770/23336 被外部重启（owner 30180→6740→29648→4660 / 29576→13040→27004→24320）；未跑 channel B；未写 current-note。
> F701-a 仍不可进入 closeout；R14 不达标且 spec 不成立；未写 current-note。



