# URSL · 统一撤销语义层 —— 跨断面接力（note.md）

> **性质**：URSL 的**交接锚点**（非四锚，但承担跨断面状态传递与决策登记）。reader = 接续者 / GN-004 / 人类。
> **权威关系**：语义契约 = `spec.md`；结构 = `topology.md`；执行 = `tasks.md`；证据 = `checklist.md`。本文件只登记**决策、状态、开放项、审查记录**，不重复正文。
> **三值状态**：**未闭合**（P0 规划面完成候选；P1–P5 未开工）。

---

## 一、交接三段

### (1) 工程过程

0. **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（本目录，2026-11-04 全文读取并交叉核对）；`note.md` 同批维护。

1. 读推演 `20261104_模块0_F28F38撤销语义专项推演.md`（尤其 §十一 人类裁决回灌）与 `SUMMARY.md`。
2. 只读核对 F28 `spec.md` / `topology.md` / `capability_matrix_frozen.md` / `intent_alignment_frozen.md`；F38 `_contract.md §4/§14` / `spec.md` / `11/12/14/19/20`；`modules/模块14_崔判官系统/cui/core/{rollback,checkpoint,coverage,journal,retention,runtime}.py`。
3. 抽出机制缺口 G1–G10、能力缺口 U1–U6。
4. 按人类 F1–F9 裁决定 U1–U12、八场景、P0–P5 波次、令牌、MIS、委派树。
5. 产出本目录五档 + `.trae/documents/20261104_模块0_URSL撤销语义规划立项.md`。
6. 独立复核（general 叶，已执行）；GN-004 T1（R1–R16=阻断；R17=警示放行（无 HARD），见 §五/§六）。

### (2) 交接状态

- **P0 规划面 = 完成候选**（五档在盘，待 GN-004/人类）。
- **U1 = 候选**（文档齐备 + 术语单点 + F1–F9 登记）；**U2–U12 = 未闭合**。
- **P1–P5 = 未开始**。
- **三值：`未闭合`。**
- **V-URSL-1 = 待呈递**；H-1–H-6 = 待裁。

### (3) 最终结果

- 产物：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md` + 规划变更档。
- 本会话未写：产品代码、`public/`、cherry、F28/F38 既有锚点、S5 四锚。`current-note.md` 中的 URSL 状态块（文件 mtime 2026-11-04 23:52）非本会话写入，归属待主线程确认。
- 未做：起 dev、碰共享核 4096 / 桥 8770、git。
- 未宣称：URSL 闭合、GN-004 通过、人类 [V]、代码已改、public 已改。

---

## 二、人类裁决登记（F1–F9，现行意图权威）

> 来源：推演 §十一（2026-11-04 人类裁决回灌）。**与推演 §七 推荐冲突时，以本节为准**；不做静默改写。

| 分叉 | 人类裁决（逐字口径） | URSL 落点 | 不得再写 |
|---|---|---|---|
| **F1 作用域 / F6 入口** | **全档 + 默认上一回合**：支持上一动作 / 上一回合 / 任意检查点 / 选区；默认上一回合；撤销作为一等用户动作（主入口上下文按钮） | `UndoIntent.scope ∈ {action,turn,checkpoint,selection}`，默认 `turn`；P2c-1 主入口 + 高级入口；U3 | 不得写成仅上一动作或仅上下文按钮 |
| **F2 不可逆副作用 / F7 完成语义** | **不阻断**。真正系统内无法覆盖的事（如外部发包）本身就是过度治理；**原理上百分百无法覆盖的，不应由系统内承诺**；**其余原理上可覆盖的，都应承诺到位** | 覆盖承诺分层 `COVERED / OUT_OF_SCOPE / UNDECIDABLE`；`OUT_OF_SCOPE` 单列；`coverage` 只描述 COVERED；`complete/partial/undecidable` 事务式；U4/U7/U10 | 不得写「事前阻断」「风险分级阻断」；不得把 OUT_OF_SCOPE 写成 partial 或「残留确认」 |
| **F3 认知回滚 / F4 分叉** | **产物 + 决策，混合分叉**：认知回滚到「产物 + 对话决策」；锚点/契约需显式确认，契约永不自动；动作就地，认知/创造分叉 | 认知回滚范围 = 产物 + 决策（`cognitive.decision_refs` + 产物路径）；锚点 `supersede` 需确认；契约只追加更正；`action` 就地，`cognitive`（kind）与 creative（F28 幂等类，映射为 `kind=action`）走 branch/abandoned；U8/U9/U11 | 不得自动撤销锚点/契约；不得全量分叉或全量就地 |
| **F5 保留 / F8 压缩分叉 / F9 跨会话** | **按 F38 承诺意图对齐** | receipt/open branch 不 GC；压缩 = 摘要 + 原文可重展开；分叉 = abandoned；本地自由，跨面 capability + 审批，禁止未授权跨面；U11/U12 | 不得另立保留策略；不得删除式撤销；不得跨面自由改写 |
| **F7 完成语义** | `COVERED` 事务式；`OUT_OF_SCOPE` 不阻断不承诺 | `UndoReceipt.verdict` 三值；`out_of_scope` 单列；U10 | 不得把 OUT_OF_SCOPE 混入 partial 失败 |
| **F9 跨会话权限** | 按 F38 承诺意图对齐 | 本地自由；跨面 capability + 审批；禁止未授权跨面 | 不得单方改写共同历史 |

**逐 ID 索引（U1「逐条落入」的机器对账口径）**：F1→第 1 行；F2→第 2 行；F3→第 3 行；F4→第 3 行；F5→第 4 行；F6→第 1 行；F7→第 2 行 + 第 5 行；F8→第 4 行；F9→第 4 行 + 第 6 行。F1–F9 九个 ID 全覆盖，无合并遗漏。

### 2.1 派生不变量（与 spec §二一致）

1. **覆盖承诺分层**：`COVERED` 必须做到位；`OUT_OF_SCOPE` 不承诺、不阻断、不伪装；`UNDECIDABLE` 只能登记。
2. **不阻断**：不存在「因为可能有外部副作用就禁止撤销」；外部发包这类原理不可覆盖项直接 `OUT_OF_SCOPE`。
3. **可覆盖即承诺**：除原理不可覆盖项外，稀疏投机回滚应覆盖到「上一动作/回合/检查点/选区」全档。
4. **认知回滚有界**：产物 + 对话决策可回；锚点需确认；契约只追加更正。
5. **历史只追加**：撤销不删除历史；旧分支保留，新 checkpoint 发布。
6. **F38 承诺对齐**：保留/GC/抗灾按 F38 的 coverage/retention/anti-disaster 口径，不另立第二套。

---

## 三、技术裁决采纳（T1–T18）

> 来源：推演 §六。以下为 URSL 不变量，不再逐条争论；它们不改变「承诺什么」，只决定「是否可信」。

| # | 裁决 | URSL 落点 |
|---|---|---|
| T1 | 历史 append-only，永不改写 | UM-6 / U9 |
| T2 | 前像存 CAS + OID | F38 底座；U6 |
| T3 | checkpoint DAG（多亲/分支/supersede） | U9；P1a-3 |
| T4 | 重复撤销幂等键 | UM-9；U6 |
| T5 | 删除 = tombstone → grace → sweep | U11；F38 |
| T6 | 补偿优先于删除 | U6/U11 |
| T7 | 逐路径 `expected_post_image` 守卫 | U6 |
| T8 | 三值完成，skipped/conflict/residual 必降级 | UM-8 / U10 |
| T9 | capability 单次、绑定 root+paths+TTL | F38；P1a-2 |
| T10 | 不可逆副作用独立 residue ledger，用户可见 | U7；P1a-4 |
| T11 | `UndoReceipt`（机器 + 人话） | U2/U7；P2a-2 |
| T12 | 创意动作用 branch/tombstone，不删除 | U11 |
| T13 | 契约不自动撤销；走 s0601/Geass + 人类 | UM-12；P4.2 |
| T14 | 锚点不重写；只追加更正投影 | UM-7；U8 |
| T15 | 禁止静默重放被撤销动作 | UM-9 |
| T16 | keep-set 含 receipt/open branch | U11；P1a-5 |
| T17 | 压缩撤销 = 从 journal 重展开；摘要 superseded | U11；P2b-3 |
| T18 | 重做一等、对称 receipt | U11；P2b-2 |

---

## 四、诊断草稿（未闭合判断 / 风险 / 设计取舍）

### 4.1 关键设计判断（为什么这样做）

1. **`OUT_OF_SCOPE` 不是 `Residual` 的兄弟，而是同一 `Residual` 的 `disposition` 投影**：receipt 分 `residuals`（IN_SCOPE_UNRESOLVED）与 `out_of_scope`（OUT_OF_SCOPE）两字段。这样既不丢分类，又不让 OUT_OF_SCOPE 污染 `verdict`。**这是对推演 §3.2.7 `X≠∅ ⇒ partial` 的人类裁决覆盖**。
2. **`verdict` 只描述 COVERED 面**：外部副作用场景可以是 `verdict=complete` + `out_of_scope=[EXT]`，但 UI 必须同时显示两者；否则仍是假 complete。**单独看 `verdict` 不足以宣称整体撤销。**
3. **URSL 编译器落模块3（建议）**：纯语义、无 IO；经 `cui.control/1.1.0` 调 F38。跨模块传输（in-process vs IPC）未裁前不建通道（V-URSL-3/H-2）。编译器单一 owner = P2a-1。
4. **P1 首波保守 6 并发（P1a-2/3/5 + P1a-1 + P2a-1 + P4.1；P1a-4 在 P1a-1 后串行）；按文件切分**：G2/G4/G5 同 `rollback.py` → 合并为一个叶；G1/G7/G8/G10 各不同文件；若 G8 必须改 `journal.py` schema，则 G1/G8 串行（假设 §13.2）。
5. **P2b 串行**：revert/redo/compact/fork 可能落同一 `undo_semantics/` 语义文件；**cherry 只由 P2c 单写**；宁可串行也不制造后写覆盖。
6. **P3.1 i18n 不计 URSL 判据**：canonicalizer 是内容投影规范化，不是撤销语义；避免把「键序绿」冒充「撤销绿」。
7. **P3.2 DR 不计 undo 判据**：`restore(checkpoint_ref)` 是 disaster-recovery 面；其成功判据是系统不变量，不是人类撤销意图。
8. **`disaster` 从 `UndoIntent.kind` 移除**：DR 使用独立 `RestoreIntent`（spec §4.6）；`UndoIntent.kind = action/cognitive/redo/sparse/terminal`。这样「崩溃」不会被误读成用户撤销，也不会借用 undo receipt 判据。

### 4.2 未闭合项（诚实边界）

| # | 未闭合 | 性质 | 下一步 |
|---|---|---|---|
| O1 | F38 G1–G10 未修 | 机制 | P1a/P1b；不得写成已修 |
| O2 | F28 U1–U6 未接 | 能力面 | P2b/P2c；不得写成已闭合 |
| O3 | FC27 RTO/SA/稀疏恢复 `[未实测]` | 证据 | F38 面；URSL 不冒称 |
| O4 | 撤销 UI 延迟目标未定 | 产品 | H-3 |
| O5 | 跨会话/共享面治理路径未定 | 治理 | H-5 + F38/TSL |
| O6 | 压缩后模型上下文丢失归类未定 | 语义 | H-4；暂 `OUT_OF_SCOPE(OBS/COST)` |
| O7 | 撤销是否自动更新锚点未定 | 锚点纪律 | H-6；建议不自动 |
| O8 | `OUT_OF_SCOPE` 首版边界未裁 | 产品承诺 | H-1 / V-URSL-1 |
| O9 | URSL 落位与跨模块传输未裁 | 架构分叉 | H-2 / V-URSL-3 |
| O10 | GN-004 T1 R1–R16=阻断；R17=警示放行（无 HARD）；人类 [V] 未呈递 | 审查 | §五/§六 |
| O11 | terminal（删除恢复）/ 跨会话 / capability 复用 / redo 幂等仅有边界登记，未进八场景 | 语义边界 | 按 U11/U6/U12 的边界场景执行；若需进主场景，追加批 |
| O12 | `current-note.md:29` 仍写「F1–F9 待人类裁」，而 31 行已写「裁决回灌」 | 现状 stale | 主线程 G2 closeout 时更新；URSL 不写 current-note |

### 4.3 新事物驱动的测试扩展评估（2026-09-22 纪律）

| 新事物 | 通道 A 缺口 | 通道 B 缺口 | 结论 |
|---|---|---|---|
| URSL 编译器（intent→plan→receipt） | τ/R/D/verdict 性质测试 | 八场景机测全集 + P5 六场景人类 | **需新增**（已在 tasks §三） |
| `OUT_OF_SCOPE` 单列 | 真值表 + 反例 | B-6 外部副作用 | **需新增** |
| redo 一等动作 | 对称 receipt/旧分支 | B-4 分叉 | **需新增** |
| compact 重展开 | 原文/摘要分离 | B-5 压缩 | **需新增** |
| 收据面板 | 字段覆盖/接线 | 逐环 DOM + 读回 | **需新增** |
| i18n canonicalizer | 自身判据 | 不适用 | 旁路，不计 URSL |
| DR drill | 系统不变量 | B-7 崩溃 | 独立证据，不计 undo |

### 4.4 漂移自检

- 若后续出现「URSL 自己建 journal/CAS/rollback」→ **立即停**，回 UM-1/UM-3。
- 若出现「因为外部副作用而阻断撤销」→ **立即停**，回 F2/F7 裁决。
- 若出现「把 i18n 当撤销验收」或「把 DR 当撤销验收」→ **立即停**，回 UM-11/U12。
- 若出现「URSL 直接写 cherry/module14/module3」→ **立即停**，回 §六令牌。

---

## 五、审查记录（独立审查，只追加）

### 5.1 GN-004 T1（P0 计划审查）

- **状态**：**R1–R16=阻断；R17 = 警示放行（无 HARD，无 SOFT_BLOCK）**。P0 可呈 V-URSL-1；S1–S8 观察项见 §5.1，V-URSL-1 前建议先处理 S1–S5。
- **拉起方式**：主线程 `task(subagent_type="GN-004", ...)`；子代理独立读取五档 + 推演 §十一 + F28/F38 锚点。
- **第一轮结论**：**阻断**。HARD：① `UndoIntent/UndoPlan.mode` 含 `restore`，与 DR 独立 `RestoreIntent` 冲突；② 无安全点 BLOCKED vs undecidable 二义；③ `verdict` 真值表空洞（safe 排除 undecidable、partial 未覆盖 target.partial/verify_fail）；④ 场景 5 用不存在的 `scope=compact`；⑤ P2a-1 首波未挂 H-2/V-URSL-1 落位门。SOFT：依赖边、MIS 推断、P4.1 映射、P5 覆盖、P4.3 表述、DTO 必填性、台账类型、证据落点等。
- **第一轮 task_id**：`ses_e58e95025ffeK6x2Kci2zlwJQn`（逐字）。
- **处理**：HARD ①–⑤ 已修（mode 去 restore、BLOCKED/undecidable 分界、verdict 全真值表、compact 映射 action、P2a-1 挂 H-2 门）；SOFT/NIT 已修或登记。**第二轮完整复审 = 阻断**（`task_id = ses_e58dd6c46ffey6H6uSKw6ekbzL`）：新 HARD = BLOCKED 与 receipt 语义二义；SOFT = U2/U12 机判断言、safe/显式 undecidable、τ tie-break、幂等/noop、RestoreReceipt、F3/F4 可表示性、默认 turn、H-2 证据面、H 逐 WP 门、P1a 条件并行门、P2b 串行边、V-URSL-3 门、写面 owner、cherry 新文件、URSL-FC30 定义、cui.control 版本、target.coverage 枚举、GN-004 stale、U↔WP 声明、B 编号、F4 mode 映射。
- **处置**：已修 BLOCKED 独立 `BlockedOutcome`（receipt 不再有 blocked 状态）+ 上述 SOFT/NIT。
- **第三轮完整复审 = 阻断**（`task_id = ses_e58d01962ffexi1P8dnk73PLwC`）：HARD = ① `verdict` 仍允许 None（blocked 残留）；② `cognitive` 对象/数组类型矛盾；③ UM-9 与 §4.5 幂等键两版本；④ noop 无稳定 `receipt_id`；⑤ complete 未含 `confirmation=pending`；⑥ GN-004 状态跨锚点 stale。已修：receipt 去 blocked、`receipt_id`、UM-9 统一、complete 加 confirmation。
- **第四轮完整复审 = 阻断**（`task_id = ses_e58c1af0cffeRY5gRi3Xd8jZxm`）：HARD = ① complete 未含 `legs.*.status` 与聚合规则；② R3 记录缺失（本行已补）；③ current-note 中的 URSL 状态块（mtime 23:52）与「未改」声明冲突（归属待主线程确认）。**当时声称已修；R5 复核发现 ①/③ 未真闭**（见下）。
- **第五轮完整复审 = 阻断**（`task_id = ses_e58b35159ffemUNS9oS3gwU6HF`）：HARD = ① topology/tasks 仍写「未改 current-note」；② §4.4 complete 公式仍缺 legs；③ §4.8 必填性不完整（expected_post_image/target.reason/scope.ref/policy 默认/legs 标量）；④ 四锚缺主线程 G2 closeout；⑤ topology 矩阵/邻接缺 P2b 串行边与 P2a-1→P2b-1；⑥ 「均已修正」为假闭合声明。**已按 R5 修：legs 公式、§4.8 补全、G2 节点/任务/判据、拓扑边、current-note 措辞、R5 记录**。
- **第六轮完整复审 = 阻断**（`task_id = ses_e589c7d0fffenJpXaHb2T0cj9S`）：HARD = UndoPlan legs.status 错位 / redo scope.ref 两义 / tasks R5 台账 stale。已修。
- **第七轮完整复审 = 阻断**（`task_id = ses_e58955aecffe9AO9tpnE9CIpM0`）：HARD = 幂等键与 F28 键冲突且 τ 漂移 / 首波 7 叶依赖推断 / action.ref 缺省无默认 / R-D-verify 未定义。已修（两级键、默认 6 并发、action.ref 必填、§3.3 定义）。
- **第八轮完整复审 = 阻断**（`task_id = ses_e588ca1daffeHCCTrkiwKw9Aad`）：HARD = verify_all 方向/来源双定义 / topology §10/§11.1 仍写 5/7 / R6/R7 台账缺失 / D(R) 单调性质为假 / request_intent_key 缺 resolved turn 与 policy 维度 / pending→confirmed 无状态机。已修。
- **第九轮完整复审 = 阻断**（`task_id = ses_e5881f8fdffeSxLax8z5lJdPjm`）：HARD = max_latency/confirm reject 与 undecidable 二义 / §4.8 缺 capability_key/capability_id/confirmation_of/original_receipt_id 规则 / note 状态摘要 stale / P1a-5→P2b-2 拓扑缺边。已修。
- **第十轮完整复审 = 阻断**（`task_id = ses_e587b0f3affeYLMH0JWPGuXfTg`）：HARD = §3.2 verify_all 双定义 / note 状态摘要仍 stale / delete 同时映射 action 与 terminal。已修。
- **第十一轮完整复审 = 阻断**（`task_id = ses_e58725e80ffet9Z84n5Ro5wJOD`）：HARD = 12 能力映射仍二义（unrevert/revert/export）/ BlockedOutcome 混入计划门与 MDLT 值 / note §5.1 括号 stale。已修。
- **第十二轮完整复审 = 阻断**（`task_id = ses_e58676471ffeRh3Sh8eKRet24V`）：HARD = note §5.1/§5.2 轮次行 stale / 输入 #4 用 BlockedOutcome 承载计划门 / unrevert action-vs-redo 二解。已修。
- **第十三轮完整复审 = 阻断**（`task_id = ses_e586235e2ffeYGtDmGZWjIxQeS`）：HARD = note §5.1/§5.2 仍 stale / tasks §1.1 收口句仍用 BlockedOutcome。已修。
- **第十四轮完整复审 = 阻断**（`task_id = ses_e5859dc7fffeFDIFzw68IQi73T`）：HARD = note §5.1/§5.2 仍 stale（本轮修正不完整）。
- **第十五轮完整复审 = 阻断**（`task_id = ses_e585263dfffegEb762S0CaxjrD`）：HARD = note §5.1 状态行仍 R1–R13/R14 待。已修。
- **第十六轮完整复审 = 阻断**（`task_id = ses_e58499ae8ffe9W8N14raO5nMJz`）：HARD = note §5.1/§5.2 状态行仍未推进。已修。\n- **第十七轮完整复审 = 警示放行**（`task_id = ses_e5842511bffedQLJN93Ze6f1vO`）：无 HARD、无 SOFT_BLOCK。观察项 S1–S8：三套分名词面未完全单源 / P3.2 写面与 T1 只读冲突 / capability_id 发放时点 / confirm 重复确认 / anchor_refs 派生 / 12 能力执行承载未全覆盖 / resolved_scope_ref 全档 / 推演 §4.6 旧口径未点名。**R17 放行 ≠ P0 闭合**；V-URSL-1 + G2 前不得进 P1。

### 5.2 独立复核叶（general，已执行）

- **状态**：**已完成（2026-11-04）**。
- **范围**：只读五档 + 推演 §十一 + F28/F38 锚点；检查术语单点/判据覆盖/拓扑自洽/F1–F9 一致；不写产品码。
- **结论**：**CAUTION**。HARD：① spec U→WP 表与 checklist 不一致且用错 WP 名；② `complete` 公式三处不一致；③ `disaster` 同时属 `UndoIntent.kind` 又声明不走 undo；④ 场景数六/八矛盾；⑤ 双向覆盖缺项。SOFT：符号未定义、红先证缺 U1/U2/U5、P2b cherry 表述矛盾、缺 `P4.1→P2a-2` 边、FC27 写成「已有」、P3.1/U12 矛盾、编译器无专任 WP、写边界 test_reports 不一致；另有 terminal/capability/redo/跨会话遗漏。
- **处置**：首轮 HARD/SOFT **已修正**（spec §三/§四/§4.6；topology §三/§四/§八/§十/§十一；tasks §三；checklist §一/§四；note §四）。**GN-004 T1 R1 又发现 5 项新 HARD、R2–R17 又发现 BLOCKED/legs/键/宽度/R-D/G2/映射/台账 HARD（见 §5.1），R17=警示放行；当前状态以 §一/§六 为准**；不得把本行读成「GN-004 已通过」。
- **task_id**：`ses_e58f4a9faffeResqPB5qRl9kbc`（逐字）。

### 5.3 审查记录纪律

- 本区**只追加不修改**；旧结论保留，修正以新条目登记。
- 不得代 GN-004 裁决；不得把「自检」写成「独立审查」。

---

## 六、子代理台账（`task_id` 逐字）

> 规则：每级 `task_id` 由**拉起方**从 `task` 工具结果捕获并**逐字**登记；未看到就写「当前不可判定」，不得猜。

| 节点 | subagent_type | 任务 | task_id（逐字） | 来源 | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| P0-复核-1 | `general` | 五档一致性/遗漏只读复核 | `ses_e58f4a9faffeResqPB5qRl9kbc` | `task` 工具返回 | 本文件 §五.2 | 已完成（CAUTION；HARD/SOFT 已修） |
| P0-GN004-T1 | `GN-004` | P0 计划独立审查 | R1 `ses_e58e95025ffeK6x2Kci2zlwJQn` / R2 `ses_e58dd6c46ffey6H6uSKw6ekbzL` / R3 `ses_e58d01962ffexi1P8dnk73PLwC` / R4 `ses_e58c1af0cffeRY5gRi3Xd8jZxm` / R5 `ses_e58b35159ffemUNS9oS3gwU6HF` / R6 `ses_e589c7d0fffenJpXaHb2T0cj9S` / R7 `ses_e58955aecffe9AO9tpnE9CIpM0` / R8 `ses_e588ca1daffeHCCTrkiwKw9Aad` / R9 `ses_e5881f8fdffeSxLax8z5lJdPjm` / R10 `ses_e587b0f3affeYLMH0JWPGuXfTg` / R11 `ses_e58725e80ffet9Z84n5Ro5wJOD` / R12 `ses_e58676471ffeRh3Sh8eKRet24V` / R13 `ses_e586235e2ffeYGtDmGZWjIxQeS` / R14 `ses_e5859dc7fffeFDIFzw68IQi73T` / R15 `ses_e585263dfffegEb762S0CaxjrD` / R16 `ses_e58499ae8ffe9W8N14raO5nMJz` / R17 `ses_e5842511bffedQLJN93Ze6f1vO` | `task` 工具返回 | 本文件 §5.1 | R1–R16=阻断→修正；R17=警示放行（无 HARD，S1–S8 观察项） |
| P1a-1 | `general` | G1 持久化 | 未启动 | — | `test_reports/ursl/p1a-1/` | 未开始 |
| P1a-2 | `general` | G2+G4+G5 | 未启动 | — | `test_reports/ursl/p1a-2/` | 未开始 |
| P1a-3 | `general` | G7 DAG | 未启动 | — | `test_reports/ursl/p1a-3/` | 未开始 |
| P1a-4 | `general` | G8 residue | 未启动 | — | `test_reports/ursl/p1a-4/` | 未开始 |
| P1a-5 | `general` | G10 keep-set | 未启动 | — | `test_reports/ursl/p1a-5/` | 未开始 |
| P1b-1 | `general` | G9 control | 未启动 | — | `test_reports/ursl/p1b-1/` | 未开始 |
| P1b-2 | `general` | URSL-FC30 | 未启动 | — | `test_reports/ursl/p1b-2/` | 未开始 |
| P2a-1 | `general` | 编译器内核 + 能力映射 | 未启动 | — | `test_reports/ursl/p2a-1/` | 未开始 |
| P2a-2 | `general` | receipt 设计 | 未启动 | — | `test_reports/ursl/p2a-2/` | 未开始 |
| P2b-1..4 | `general` | 双腿/redo/compact/fork | 未启动 | — | `test_reports/ursl/p2b-*/` | 未开始 |
| P2c-1..2 | `general` | UI/跨层幂等 | 未启动 | — | `test_reports/ursl/p2c-*/` | 未开始 |
| P3.2 | `general` | DR drill | 未启动 | — | `test_reports/ursl/p3.2/` | 未开始 |
| P4.1 | `general` | 契约模板 | 待上级登记（本叶不自报 task_id） | — | `test_reports/ursl/p4_1_contracts_20261104/` | 已完成（模板+校验；待上级验收） |
| P4.2 | `general`（Geass 经 `governance_submit` 另行登记） | public（条件） | 未启动 | — | `public/schema/**` | 未开始 |
| P4.3 | `general` | 传输（条件） | 未启动 | — | `test_reports/ursl/p4.3/` | 未开始 |
| P5.1 | `general` | 一等体验 | 未启动 | — | `test_reports/ursl/p5.1/` | 未开始 |
| P5.3 | `GN-004` | 终验 | 未启动 | — | 本目录 | 未开始 |

---

## 七、接续入口

1. **重入闸门（rules-5）**：第一个实质动作前**逐份读四锚原文**（spec/topology/tasks/checklist 全文）+ 本文件 §二/§四；只读节选视为「未进入执行」。
2. **P0 未闭合时**：先完成 §五 GN-004 + V-URSL-1；不得启动 P1。
3. **P1 启动前**：确认 F38 写面令牌 + F38 V1 状态；否则 `BLOCKED`。
4. **P2 启动前**：确认 f28 令牌 + F28 I4 状态；否则 `BLOCKED`。
5. **任何不确定**：回 `spec.md` §七 [V]/H 表；不得用默认建议冒充已裁。
6. **不凭记忆复述进度**：以本文件 §一/§六 + 各 WP 证据为准。

---

## 八、终态处理

- **当前**：未吸收完毕；本文与五档同生命周期。
- **P0 闭合后**：保留本文件为决策台账；不删除；后续 P1–P5 以追加批更新 §一/§六。
- **URSL 全闭合后**：本文件转历史基线，保留 F1–F9/T1–T18 登记供审计；不重写。

---

## 九、P4.1 执行记录（append-only，2026-11-05）

> 叶：P4.1「契约模板」（W1-P4a）。本记录只追加；不改既有裁决、三值与审查记录。**本叶不自报 `task_id`**（由上级登记）。

### 9.1 做到哪了

- 在 `.trae/specs/ursl-undo-semantics/contract/` 产出 6 个 JSON Schema draft-07 模板：`undo_intent` / `undo_plan` / `undo_receipt` / `restore_intent` / `restore_receipt` / `residual`。
- 产出 `validate_contracts.py`（schema meta + 正/反样例 + 红先证）与 36 个 `fixtures/**` 样例。
- 产出 `PUBLIC_LANDING_PLAN.md`（V-URSL-2 批准后的 `public/schema/undo/**` 落位计划；**未执行**）。
- 证据落 `test_reports/ursl/p4_1_contracts_20261104/**`。

### 9.2 为什么

- U2 要求 DTO 字段、枚举、必填性、版本号、`OUT_OF_SCOPE`/`residuals` 分列、`BlockedOutcome` 独立、`verdict` 与 `target.coverage` 不混名；P4.1 把这些钉成可机判结构，供 P2a-1/P2a-2/P4.2 消费。
- `additionalProperties:false` + 版本常量（DTO `/1`；schema `1.0.0`）+ 条件约束（complete 真值、noop/confirmed 引用、selection/checkpoint ref 形态、agent 不得接受 partial）把「假 complete / 两字段混列 / DR 与 undo 混同」变成非法载荷。
- 只钉结构、不复制值；public 落位另走 V-URSL-2 + s0601 + Geass。

### 9.3 校验结果

- schema meta **PASS（0 errors）**；正样例 **11/11 passed**；反样例 **25/25 rejected**；红先证 **PASS（counterfactual=25，harness_can_red=True）**；总体 **PASS**（**历史快照**）。
- **当前基线（统一引用 `test_reports/ursl/p2b_20261105/validate_result.json`）**：positive **25/25** / negative **45/45**；上列 11/11、25/25 为历史快照。
- 证据：`test_reports/ursl/p4_1_contracts_20261104/{validate_result.json, red_first.json, SUMMARY.md, commands.txt}`。

### 9.4 未闭合 / 开放项

| # | 项 | 性质 | 下一步 |
|---|---|---|---|
| P4.1-O1 | `BlockedOutcome` schema（`eureka.undo.blocked/1`）未在本批 6 模板内 | 覆盖缺口 | 追加批补齐，或人类明确本批不落 |
| P4.1-O2 | V-URSL-2 public 暴露未触发 | 人类闸门 | `PUBLIC_LANDING_PLAN.md` 为待批输入 |
| P4.1-O3 | V-URSL-3 跨模块传输未裁 | 架构分叉 | 与本批结构模板无冲突；P2b 前裁 |
| P4.1-O4 | 消费者 TS 投影未做 | 接线 | P2a-1/P2b/P2c |

### 9.5 三值

- **P4.1 模板 + 校验 = 已完成（执行态）**（待上级验收）。
- **U2 = 未闭合**（还依赖 P1b-1、P4.3）。
- **public 暴露 = 未触发**；`public/` 逐字节未变。
- **U1–U12 = 未闭合**（本叶不改变 P0 口径）。

### 9.6 边界合规

- 只写：`contract/**`、`test_reports/ursl/p4_1_contracts_20261104/**`、URSL 锚点（checklist/note/tasks）、`.trae/documents/20261105_模块0_URSL契约模板P4.1.md`。
- 未写：`public/**`、模块3/模块14/cherry、F28/F38 既有锚点、`current-note.md`、S5 四锚。
- 未做：起 dev、碰共享核 4096 / 桥 8770、git。

---

## 十、P1 底座加固交接（append-only，2026-11-04）

### 10.1 工程过程

1. 读入：URSL 四锚 + note + 推演 §十一；F38 `_contract` / `11` / `12` / `14`；模块14 `cui/core/{runtime,rollback,checkpoint,retention,journal,residue}.py` + `cui/api.py` + tests。
2. 实施 G1/G2/G4/G5/G7/G8/G9/G10（模块14 同写面串行；组级 lead 内联，无子叶）。
3. 通道 A：新增 23 用例；全量 231 passed / 113 subtests / 57.86s；208 既有零回归。
4. 证据落 `test_reports/f38/ursl_p1_20261104/**`；F38 四锚 §16.8/§十九/§十一/§十二/§十一；rules-6 变更档 `20261104_模块14_F38URSLP1底座加固.md`。

### 10.2 交接状态（三值）

- **G1/G2/G4/G5/G7/G8/G9/G10 = 未闭合**（实现 + 通道 A 证据已落；GN-004 T2 未执行）。
- **URSL-FC30（P1 范围）= 机制闭包候选**（U6/U9/U10/U11；不替代 FC27）。
- **P2a-1**：另一叶已实施（`tasks §十`）；**P2b redo/compact/fork 未开始**；V-URSL-3 未裁（P1 不需要）。

### 10.3 最终结果 / 接续入口

- 产物：模块14 代码 + 22 新测试 + 证据目录 + F38 四锚登记 + 变更档。
- 写面：仅模块14 + F38 四锚 + 本批证据；未改 f28/模块0/模块3/cherry/public；未起 dev/碰共享核/桥/git。
- 接续：GN-004 T2 → F38 `_contract` append `cui.control/1.1.0` → P2b。







































---

## 人类裁决回灌（2026-11-04；V-URSL-1 及 H-1~H-6）

> 人类指令：「批准，授权，允许推进 URSL。逐项攻坚……直至完全闭合，或需要额外裁决活测为止。」

| 项 | 裁决 / 采用 |
|---|---|
| **V-URSL-1** | **已获人类批准**（P0 语义契约冻结；四锚 + note + GN-004 R17 警示放行） |
| **H-1 OUT_OF_SCOPE 首版** | 采用：仅「原理上不可覆盖」项（外部发包/外部 API/支付/代码评审记录/不可逆外部副作用）→ `OUT_OF_SCOPE`；**其余一律 `COVERED` 且必须承诺到位**；不阻断、不伪装成确认。 |
| **H-2 编译器落位** | 采用推荐：`modules/模块3_控制面闸门/undo_semantics/`（纯函数/状态机，无 IO；不 import `cui.core`/`cui.adapters`）；跨模块传输另由 V-URSL-3 决定。 |
| **H-3 UI 延迟目标** | 采用：动作级 <1s；检查点级 <5s；`OUT_OF_SCOPE` 立即显示、不阻塞。 |
| **H-4 压缩上下文丢失** | 采用：`OUT_OF_SCOPE(kind=OBS/COST)`；投影可重展开则 `COVERED`；不伪装可回。 |
| **H-5 跨会话/共享面** | 采用：本地自由；跨会话/共享面 = capability + 审批；禁止未授权自动。 |
| **H-6 撤销是否自动写锚点** | 采用：**不自动**；只追加 receipt 引用；锚点只追加更正。 |
| **V-URSL-3 传输架构** | **延后**：P1（F38 底座）不需要传输；P2b/跨模块前再裁（in-process facade vs IPC/HTTP）。 |
| **G2** | V-URSL-1 已批准 → 主线程 closeout 更新 `current-note` 七字段 + P0 闭合登记。 |

> P1–P5 现可开工；V-URSL-3 未决前不进入 P2b 跨模块实现。

---

## P2a-1 执行记录（append-only，2026-11-05）

- **批次 / 落位**：P2a-1（W1-P2a）/ `modules/模块3_控制面闸门/undo_semantics/`（H-2 已裁）。
- **产物**：`dto.py`（7 DTO + 输入视图）、`mapping.py`（12 能力映射 + fail-closed）、`compiler.py`（τ/R/D(R)/X/legs/plan）、`receipt.py`（verdict/noop/confirm）、`residue.py`（append-only 账本）、`__init__.py`；测试 6 文件。
- **证据**：`test_reports/ursl/p2a_compiler_20261104/`；GREEN 98 passed / 12 skipped；RED 12 failed（按设计）；模块3 回归 477 passed / 16 skipped；6 类 DTO 投影对 P4.1 契约模板全通过。
- **三值**：P2a-1 实现 + 本叶自测 = `已闭合（本叶范围）`；U3/U4/U11 与 P2a-1 整体 = `未闭合`（待独立 GN-004 / 上级复核）。
- **关键决策**：映射幂等类直接取自 f28 `capability_semantics`（不复制第二套）；`capability_id` 使用确定性语义 ID（F38 签发归 P1b-1）；`OUT_OF_SCOPE` 不参与 verdict；`target.coverage=undecidable` 仅由显式检查点进入（自动 τ 不会选 undecidable）。
- **残余**：真实 F38 DAG（P1a-3）/ F38 capability_id（P1b-1）/ `cui.undo/1.0.0` 传输（V-URSL-3）/ 执行期 verify 与守卫（P1/P2b）/ cognitive refs 自动推导（P2b-3/4）。
- **写边界**：未写 F38 `cui/**`、模块0、cherry、`public/`、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git；**未自报 `task_id`**。

---

## Recovery × Undo 并发竞态排查（append-only，2026-11-04）

### 做到哪了

- 已读推演 §五/§九、URSL 四锚 + 本 note、模块14 `cui/**`（api/runtime/journal/checkpoint/rollback/fs storage/residue/ports）、模块3 `undo_semantics/**`（compiler/dto）、F38 `06 §A.8` / `12 §2.7/§8.3` / `04 §1.6`。
- 完成正常运转场景枚举（S0–S11）与可达性/影响判定；结论：**未举出「必须真并发」的合理极端反例** → 采纳默认阻塞 + `cui.undo --priority=preempt`。
- 探针（临时目录、无窗子进程、未起 dev/未碰共享面）：
  - 进程内 barrier：`undo` 与 `restore` 两线程均到达首个共享变更 ⇒ **无互斥**；120/120 `undo=partial`、`restore=complete`（收据矛盾，内容安全因 pre-image guard）。
  - 跨进程（同一 data-dir，3/3）：journal `seq=1,2,3,3,4,4` 分叉；`Journal.recover()` 与新进程 attach 均 **`CUI-E-302: journal seq gap`**。
  - 红先证 3/3 按设计 RED；器械自检 PASS（2 线程 / 120 次 / 3 次 / 6 帧 / 重复 seq）。
- 落盘：`.trae/documents/20261104_模块0_URSL恢复撤销竞态排查.md` + `test_reports/ursl/race_20261104/**`。

### 为什么

- 「阻塞」是语义选择，不是实现现状：当前 `ControlServer.undo/restore`、`WorkspaceRuntime.rollback/issue_capability`、`Journal.append`、`CheckpointPublisher.publish` 均无锁/无 in-flight 状态；`BlockedReason` 无 `recovery_in_progress`。
- 本工程常态是多开/并行 subagent/CLI+sidecar；同一 workspace 共用同一 data-dir（`_default_data_dir` 按 realpath 分目录），所以单写者必须是**跨进程 per-worktree**，`track_a/lock.py` 尚未接入统一底座（`12:829` 仍为 REFACTOR）。
- 真正需要并发的只有**不同 workspace**（天然隔离，S7）；同写面的并发只会产生账本/收据/ journal 冲突。

### 未闭合项

| # | 项 | 性质 |
|---|---|---|
| O1 | 产品级 R×U 并发复现 | 当前不可判定（无 CUI 传输/宿主；`undo/restore` 仅库层） |
| O2 | `cui.recovery` / `compile_recovery` / `RecoveryProfile` | 不存在；Recovery 执行形状未定 |
| O3 | `restore` 支持非 head 的 last-safe ancestor | 当前不支持（`target.root == head.root` 才执行） |
| O4 | `recovery_in_progress` 枚举 + `BlockedOutcome` schema | 未实现 |
| O5 | preempt 精确语义（安全点 fence/超时/回退） | 需人类确认 |
| O6 | S5：即使 R×U 阻塞，`ingest`/SSE 仍会与执行器并发 | 规则需扩为「全部写动作单写串行」 |

### 接续入口

- 建议实现顺序：F38 `cui/core/lock.py`（迁移 `track_a/lock.py`）→ `create_runtime` 接线 → 写入口持锁/队列 → `op.started/finished` + lease → URSL `BlockedReason.recovery_in_progress` → `cui.undo --priority=preempt` 与 `cui.recovery` → 取消 fence → 收据修复（residue 切片 / marker 失败不报 complete）。
- 证据复算：`test_reports/ursl/race_20261104/commands.txt`；结论详见 `.trae/documents/20261104_模块0_URSL恢复撤销竞态排查.md`。

### 四锚读取

- 已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（本目录，2026-11-04 全文）+ 本 note；未只凭摘要执行。

---

## P0 修复 / 单编译器重构记录（append-only，2026-11-05）

### 做到哪了

- P0-4：F38 `cui/api.py` 的 `ControlServer.undo` 改为只执行 P2a 编译的 `UndoPlan`/`RecoveryPlan`；raw `UndoIntent` 返回 `BlockedOutcome(control_version_unsupported)`。
- P0-1/2/3：P2a 编译器空选区不扩大；receipt 校验 `applied ⊇ R ∪ D(R)`；`out_of_scope` 只追加。
- Recovery：新增 `RecoveryIntent/Plan/Receipt` + `compile_recovery` + `DependencyView`/`default_safe`；target=last_safe/checkpoint_ref；quarantine；无风险分级。
- P0-5/6/7 + G1：DAG 同分支祖先判断；restore 非 head；residue 过滤；marker 生产字段 + retention 生产调用；per-checkpoint reverse delta。
- git 式保留分级 + CUI `undo --priority=preempt` / `recovery`。

### 为什么

- 人类 2026-11-04 裁 A：一套底座 + 一个编译器内核 + 两种 profile + 一个执行器。
- 双编译器会造成键不一致、terminal 结论相反、收据不可信（GN-004 T2 P0-4）。
- 旧 checkpoint/restore/残留泄漏/G10 无 producer 是执行层施工 bug，不改变产品语义。

### 未闭合项

| # | 项 | 性质 | 下一步 |
|---|---|---|---|
| P0R-O1 | GN-004 T2 未执行 | 审查 | 主线程再拉 T2 |
| P0R-O2 | V-URSL-3 传输未裁 | 架构 | P2b 前裁 |
| P0R-O3 | FC27 RTO/SA 未实测 | 证据 | P3.2 / F38 |
| P0R-O4 | P2b/P2c/P5 未开始 | 能力/UI | 后续波次 |
| P0R-O5 | 跨进程幂等依赖 `undo_execution` journal；旧 `undo_receipt` 不再作为 F38 幂等索引 | 接线 | P2b / V-URSL-3 时统一 receipt store |
| P0R-O6 | F38 当前把双腿都交给 artifact 执行器；session 腿语义（消息/片段）待 P2b-1 接线 | 能力 | P2b-1 |

### 接续入口

1. 主线程拉起 GN-004 T2（四锚 + F38 四锚 + 本批证据）。
2. T2 通过后，按 tasks §十二 更新三值；不得由本叶自行宣称闭合。
3. 后续 P2b 前的 V-URSL-3 传输裁决。

### 三值

- 本批实现 + 证据 = `已闭合（本批执行态）`；P0/URSL = **未闭合**。

---

## P4.1 契约扩展记录（append-only，2026-11-05）

### 做到哪了

- 读四锚 + note + P0 修复证据 + 模块3 `dto.py`/`compiler.py`/`receipt.py`/`orchestrator.py` + 模块14 `cui/api.py`/`cui/core/retention.py` + 双语义路线 §九/§9.1 原文。
- 新增 4 schema：`blocked_outcome` / `recovery_intent` / `recovery_receipt` / `retention`；修改 `undo_intent` 增 `policy.priority`；`undo_receipt` 按 DTO 事实**不加** `preempted`/`superseded_by_recovery`。
- 扩展 `validate_contracts.py`（10 schema + 新 meta 断言 + 新 fixture 前缀/版本常量）；新增 29 fixtures（正 9 / 反 20）。
- 新增 `alignment_check.py`（只读）：用**实际 DTO** 与 **实际 `classify_git_retention`** 投影验证 schema；并反事实证明 DTO 顶层 priority 被拒绝。
- 更新 `PUBLIC_LANDING_PLAN.md`（10 模板、V-URSL-2 条件、recovery/retention 是否进 public 待裁）。

### 为什么

- P0 修复后 DTO 扩展（RecoveryIntent/RecoveryReceipt/BlockedOutcome）使原 6 schema 覆盖不足；`BlockedOutcome` 必须独立（不能混进 receipt），Recovery 与 Undo 必须类型分离。
- `additionalProperties:false` 把「BlockedOutcome 混 receipt」「Recovery 收据带 out_of_scope」「Undo receipt 带 preempted」变成非法载荷。
- 与 DTO 逐字段对齐优先：不发明 DTO 不存在的字段（`write_locked` / `event_fidelity` / `superseded_by_recovery`），缺口登记为 A-GAP。

### 未闭合项

| # | 项 | 性质 | 下一步 |
|---|---|---|---|
| P4.1E-O1 | A-GAP-1 priority 语义位置 vs 执行位置未接线 | 接线 | P2a / V-URSL-3 前 |
| P4.1E-O2 | A-GAP-2 `event_fidelity` 无 DTO 字段 | 覆盖 | P2a 追加 |
| P4.1E-O3 | A-GAP-3 retention tier 派生 | 投影 | F38/P2a |
| P4.1E-O4 | V-URSL-2 public 暴露未触发 | 人类闸门 | `PUBLIC_LANDING_PLAN.md` 为待批输入 |
| P4.1E-O5 | V-URSL-3 跨模块传输未裁 | 架构分叉 | P2b 前裁 |
| P4.1E-O6 | 上级/GN-004 复核未执行 | 审查 | 主线程安排 |

### 接续入口

1. 上级验收本批：先看 `test_reports/ursl/p4_1_contracts_20261104/alignment_table.md`（字段对齐与缺口），再看 `validate_result.json` / `alignment_check.json`。
2. 若批准 public：走 V-URSL-2 + s0601 + Geass；`recovery_*` / `retention` 是否进 public 需人类裁。
3. 若要消除 A-GAP-1/2：先由 P2a 追加 DTO 字段（本叶不改代码），再以 MINOR 更新 schema。

### 四锚读取

- 已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（本目录，2026-11-05 全文）+ 本 note；未只凭摘要执行。
- 写边界：未写 `public/`、模块3/模块14/cherry、F28/F38 既有锚点、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git；**未自报 `task_id`**。

---

## 单写锁 / 默认阻塞 / 抢占记录（append-only，2026-11-05）

### 做到哪了

- 新增 per-worktree 跨进程写锁：`cui/lock.py`（lease + stale takeover + 后来者只读 + preempt 文件）、`cui/core/lock.py`（core 契约 re-export）。
- `create_runtime` 接线锁与只读存储；`WorkspaceRuntime` 写入口统一 `write_session`（ingest/checkpoint/marker/rollback/residual）。
- op 账本：复合写操作 `op.started` / `op.finished`；attach 补 `op.recovered`。
- `ControlServer.undo/restore/recovery`：默认阻塞 `write_locked` / `recovery_in_progress`；preempt 请求取消 + 有界等安全点；取消结果 partial/`superseded_by_*`。
- `RollbackExecutor` 路径边界 `cancel_check`；`BlockedReason` 增 `write_locked`。
- 新增 `tests/test_cui_ursl_lock.py`（15）；证据 `test_reports/ursl/lock_20261104/**`（inprocess/xproc/red_first/self_check）。

### 为什么

- 排查轮已证无锁真实竞态（进程内 120/120；跨进程 `CUI-E-302`）；人类裁默认阻塞 + `--priority=preempt`。
- 同进程第二 runtime 也必须只读：每实例自带 journal head，文件锁不能替代 append 位置唯一性。
- 取消只能在安全点；硬中断会产生半写/半验证。

### 未闭合项

| # | 项 | 性质 |
|---|---|---|
| L-O1 | 跨进程 preempt 只能请求取消；只读 joiner 需等写者释放后重试/重开 | 传输/命令面 |
| L-O2 | `ingest` 受锁但不落 op 帧（避免事件级账本膨胀） | 设计取舍 |
| L-O3 | V-URSL-3 真实 CUI 传输未接 | 架构 |
| L-O4 | 跨机/集群 lease 未做（当前 per-workspace data-dir） | 范围外 |
| L-O5 | GN-004 独立复核未执行 | 审查 |

### 接续入口

- 复算：`test_reports/ursl/lock_20261104/commands.txt`；结论：`SUMMARY.md`。
- 下一步：主线程拉 GN-004 复核四锚 + 本批证据；不得由本叶宣称 URSL 闭合。

### 四锚读取

- 已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（本目录，2026-11-05 全文）+ 本 note；未只凭摘要执行。

---

## T2 阻断回修记录（append-only，2026-11-05）

### 做到哪了

- 读四锚 + T2 必修清单 + 双语义路线 §九/§9.1 + 模块3/14 现状。
- P0：取消/抢占收据链（`status=partial` 不再 `ReceiptError`，映射 `status=applied + verdict=partial`；收据增 `cancelled/preempted/coverage`）；validator `write_locked` 与 invalid reason 回写；取消字段/restore `skipped` schema 同步。
- P1：residue 窗口 `(target.seq, head.seq]`；restore `skipped` MINOR 纳入；priority 接线；RTO/SA 输出 null；retention OR。
- P2（可放行建议项）：`TrackARuntime.read_only`、`put_settings` 写锁、`cui/core/lock.py` 去静态 re-export、`pid_alive` ACCESS_DENIED、CLI bare plan key lift、`_load_executions` 重放 partial、DTO 嵌套闭合、Recovery 同 seq tie-break。

### 为什么

- 取消是合法终态，不是收据编译错误；假 `complete` 与抛异常都违反三值诚实。
- `write_locked` 已在 DTO（单写锁批次）；validator 停留在旧事实会造成 meta 2 errors / negative 误报。
- residue 记录发生在 target 之后（可能不同 root），精确 root/seq 会漏掉本次窗口。
- priority 静默无效、RTO/SA 假数值、retention AND/OR 反置均属「字段存在但语义撒谎」。

### 未闭合项

| # | 项 | 性质 | 下一步 |
|---|---|---|---|
| T2-O1 | GN-004 T2 未执行 | 审查 | 主线程再拉 |
| T2-O2 | A-GAP-2 `event_fidelity` 无 DTO | 覆盖 | P2a 追加后再 MINOR |
| T2-O3 | retention 只分级不实际删除 | 设计取舍 | 登记；不自动删除 |
| T2-O4 | `TrackARuntime` legacy 与 core lock 懒加载未做专项测试 | 建议项 | 后续回归 |
| T2-O5 | V-URSL-3 传输未裁 | 架构 | P2b 前裁 |

### 四锚读取

- 已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（本目录，2026-11-05 全文）+ 本 note；未只凭摘要执行。
- 写边界：模块3 `undo_semantics/**`、模块14 `cui/**`、URSL `contract/**`、URSL/F38 锚点、本批证据、rules-6 变更档；未写 `public/`、模块0、cherry、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git；**未自报 `task_id`**。

---

## T2-R3 回修批记录（append-only，2026-11-05）

### 做到哪了

- T2-R3 GN-004 三审仅剩 P0：`confirm_receipt` 可把 `cancelled=True` 的 pending 收据 `accept` 翻成 `verdict=complete`（假完成）。本批已修并补测试/红先证/自检。
- P1：`spec.md` §13.4 状态口径改为「已完成（执行态）；未闭合（待 GN-004 T2）」；§4.4/§4.6/§4.8 增加 §13 交叉引用；新增 §13.5 记录本 P0 修复。
- P2：`alignment_table.md:10` / `20261105_模块0_URSLP41契约扩展.md:45` 的 14→15 reason；`alignment_table.md:31` 的「可空 bool」→「bool，默认 false」；新增 `blocked_outcome.valid.write_locked.json`；`t2_repair/commands.txt` 补 42 passed 命令。

### 为什么

- `confirm(accept)` 只应消除「confirmation=pending」这一个 partial 原因；`cancelled` / `preempted` / `coverage=partial` / leg 非 ok 是独立证据，必须继续压低 verdict（fail-closed）。
- `verify_passed=False` 在 pending 收据中原本无持久化字段，confirm 重算会丢失该证据；按 spec §4.3「verify_failed 属 IN_SCOPE_UNRESOLVED」，落 `OBS/verify_all` residual，使证据不可被 confirm 抹除。
- 器械自检同时验证「clean pending → confirm 仍 complete」，防 fail-closed 过宽导致正常确认永不完成。

### 未闭合项

| # | 项 | 性质 | 下一步 |
|---|---|---|---|
| T2R4-O1 | GN-004 T2-R4 未执行 | 闭合 | 主线程拉起 |
| T2R4-O2 | 取消同 `request_intent_key` 的 noop 语义未改 | 语义待裁 | 后续批次 |
| T2R4-O3(superseded by T2-R5) | `preempted` 独立语义（本批按 partial 证据处理） | 语义待裁 | 后续批次 |
| T2R4-O4 | verify 证据是否升 `UndoReceipt` 一等字段/版本推进 | 契约取舍 | 若需要走 MINOR |
| T2R4-O5 | A-GAP-2 / V-URSL-3 / retention 删除策略 | 既有缺口 | 按原计划 |

### 四锚读取

- 已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（本目录，2026-11-05 全文）+ 本 note；未只凭摘要执行。
- 写边界：模块3 `undo_semantics/**` + 测试、URSL `contract/**`、URSL/F38 四锚 + note、本批证据、rules-6 变更档；未写 `public/`、模块0、cherry、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git；**未自报 `task_id`**。

## T2-R5 终修批记录（append-only，2026-11-05）

### 做到哪了

- GN-004 T2-R4 复审轮 = 警示放行（无 SOFT_BLOCK）；本批处理 P1-1（同类假完成）/ P1-2（preempted/coverage 不对称）与文档 P2。
- P1-1：`apply_plan_result` 将 `status=partial`（或 `coverage∈{partial,undecidable}`）规范化为 receipt `coverage="partial"`；`confirm(accept)` 因此保持 `partial`。`status=partial + coverage=complete` 亦降级为 `partial`。
- P1-2：`preempted` 从 `_has_partial_evidence` 移除（审计属性）；成功抢占 + 全部 applied + `accept` → `complete`；`coverage=partial|undecidable` 为 partial 证据，apply/confirm/schema 同源。
- schema：complete 分支约束 `coverage∈{complete,null}` 且不约束 `preempted`；partial 分支 `not` 完整条件纳入 `coverage=complete`；新增 3 fixture；validator meta 断言。
- 文档 P2：checklist 重复 `## 十六` → 十七；spec §13.5 交叉引用 §4.4→§4.3；§13.1 限定「被抢占的 recovery」；统一 T2-R3（回修批）/ T2-R4（复审轮）措辞。

### 为什么

- `confirm(accept)` 只能消除「confirmation=pending」这一个 partial 原因；`status=partial` 若只存在于一次性 ExecutionResult 而未持久化，confirm 重算就会得到假 complete。
- `preempted` 描述「本次执行抢占了他人」，不是「本次执行没做完」；把它当 partial 证据会让成功抢占永远无法确认完成，与 schema 不对称。
- `coverage` 已是 receipt 的持久化字段，用它承载 partial 证据可避免新增字段/版本推进，且与 F38 现有输出一致。

### 未闭合项

| # | 项 | 性质 | 下一步 |
|---|---|---|---|
| T2R5-O1 | 主线程最终 GN-004 确认 + G2 | 闭合 | 主线程 |
| T2R5-O2 | 取消同 `request_intent_key` 的 noop 语义未改 | 语义待裁 | 后续批次 |
| T2R5-O3 | verify 证据是否升 `UndoReceipt` 一等字段/版本推进 | 契约取舍 | 若需要走 MINOR |
| T2R5-O4 | A-GAP-2 / V-URSL-3 / retention 删除策略 | 既有缺口 | 按原计划 |

### 四锚读取

- 已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（本目录，2026-11-05 全文）+ 本 note；未只凭摘要执行。
- 写边界：模块3 `undo_semantics/**` + 测试、URSL `contract/**`、URSL/F38 四锚 + note、本批证据、rules-6 变更档；未写 `public/`、模块0、cherry、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git；**未自报 `task_id`**。



> **T2-R5 取代说明**：T2R4-O3（preempted 独立语义待裁）已由 T2-R5 取代：preempted = 审计属性，不是 partial 证据；成功抢占 + 全部 applied + accept → complete。

---

## P2b + V-URSL-3 记录（append-only，2026-11-05）

### 做到哪了

- **V-URSL-3 人类裁决已回灌**：2026-11-05 裁 **C 混合**（同进程 in-process facade；跨进程/宿主 IPC/HTTP；统一 `ExecutionRequest{plan, request_intent_key, undo_key, receipt_id}` / `ExecutionResult`）。**取代**本文此前「V-URSL-3 = 延后」的旧状态。
- P2b 映射：redo（receipt→redo_ref/branch/收敛）、compact（reexpand + 摘要 superseded + OBS/COST OOS）、fork/branch（abandon）、terminal（tombstone/undecidable）、revert 双腿（单 plan/收据 + 腿归属/applied 不变量）。
- 传输：`undo_semantics/transport.py`（`PlanTransport` + in-process/HTTP/IPC）；只搬运，不编译。
- F38：`cui/session_leg.py` + `ControlServer` 注入；artifact 腿走 rollback，session 腿按注入（未注入诚实 partial）。

### 为什么

- 人类裁 C 要求跨进程/宿主可搬运 Plan/Receipt，同时保持 F38 不 import 模块3、传输层不写语义。
- P2b 能力语义必须与 f28 对齐；fork 不删除、terminal 无 tombstone 不猜、compact 原文可重展开、revert 双腿不得伪报单腿成功。

### 未闭合项

| # | 项 | 性质 | 下一步 |
|---|---|---|---|
| P2B-O1 | session 腿默认未接真实 F28 会话/消息执行器 | 能力接线 | f28 能力面；当前诚实 partial |
| P2B-O2 | 传输未接 UI / 真实跨进程宿主 | 产品接线 | P2c/P5 + 宿主 |
| P2B-O3 | 跨进程统一 receipt store 未做（仍由 F38 `undo_execution` journal） | 架构 | 后续批 |
| P2B-O4 | F5 DTO `copy_with(verdict=...)` ACCEPT-RISK | 数据载体 | contract schema 拒绝；生产路径不用 |
| P2B-O5 | F8 compact 无 `before_image` 的 `original_ref_available=false` | ACCEPT-RISK | 执行器按 ref/journal fail-closed |
| P2B-O6 | Recovery 侧不生成 session_ops | 范围 | 非 P2b；后续按需 |

### 四锚读取

- 已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（本目录，2026-11-05 全文）+ 本 note；未只凭摘要执行。
- 写边界：模块3 `undo_semantics/**` + 测试、模块14 `cui/{api,session_leg}.py` + 测试、URSL/F38 四锚 + note、`test_reports/ursl/p2b_20261105/**`、`.trae/documents/20261105_模块0_URSLP2b映射与混合传输.md`；未写 `public/`、模块0、cherry、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git；**未自报 `task_id`**。
- **三值**：本批执行态完成；P2b/V-URSL-3/URSL 整体 **未闭合**（待主线程 GN-004 + G2）。

---

## T2-R6 回修批记录（append-only，2026-11-05）

### 做到哪了

- GN-004 T2（P2b/传输/i18n/f27）= 警示放行（无 SOFT_BLOCK）；本批处理唯一条件性 P1 + RecoveryPlan 对称 + P2 证据口径。
- P1：`_plan_paths` 不再把未列 legs 的 `reversible`/`dependencies` 回落 artifact；`undo()`/`recovery()` 入口经 `_plan_legs_violation` 校验 `legs == R ∪ D(R)` 且不相交，违规 `blocked`（`plan_legs_invalid`）。
- RecoveryPlan：`__post_init__` 补与 `UndoPlan` 相同的 legs 覆盖/不相交断言；`orchestrator.execute_recovery` 不再绕过。
- 证据：P2b 逐类计数 5/4/2/4/9；V2 commands 13→15；i18n 证据补列 `scripts/tsconfig.cli.json TS5102`（预存在、与 canonical 无关）。

### 为什么

- 「缺失即默认 artifact」的兼容回落是可被 raw plan 利用的旁路：session 对象会被当文件路径交给 rollback。执行入口必须与 DTO/transport 同强度 fail-closed。
- RecoveryPlan 与 UndoPlan 同构执行字段却在 DTO 校验上不对称，属于同类缺陷的另一半；对称校验成本最低且可复用 UndoPlan 的错误语义。

### 未闭合项

| # | 项 | 性质 | 下一步 |
|---|---|---|---|
| T2R6-O1 | 主线程最终确认 + G2 | 闭合 | 主线程 |
| T2R6-O2 | 历史手工 plan（未列 legs）将被拒绝 | 行为收紧 | 如有消费方需按编译产物重建 |
| T2R6-O3 | 统一 `BlockedReason` 无 `invalid_plan` 值（本批复用 `control_version_unsupported` + evidence） | 契约取舍 | 若升一等需 s0601 |

### 四锚读取

- 已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（本目录，2026-11-05）+ 本 note；未只凭摘要执行。
- 写边界：模块3 `undo_semantics/dto.py` + `test_undo_semantics_p2b.py`、模块14 `cui/api.py` + `tests/test_cui_ursl_p2b.py`、URSL/F38 四锚 + note、`test_reports/ursl/t2r6_fix_20261105/**`、`test_reports/ursl/p2b_20261105/{SUMMARY.md,leaf_v2_transport/commands.txt}`、f28 i18n 证据、`.trae/documents/20261105_模块3_URSLT2R6条件P1回修.md`；未写 `public/`、模块0、cherry、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git；**未自报 `task_id`**。
- **三值**：本批执行态完成；URSL 整体 **未闭合**（待主线程最终确认与 G2）。

---

## P2c 一等撤销 UI 记录（append-only，2026-11-05）

### 做到哪了

- 在 f28 H 组写面实现撤销/重做/恢复入口：撤销子菜单覆盖 action/turn/checkpoint/selection（默认 turn）+ `priority=preempt` 变体；重做消费上一 `receipt_id`；恢复走 `RecoveryIntent(target=last_safe)`；动作前经 `Modal.confirm` 显式确认。
- 收据面板呈现 `UndoReceipt`/`RecoveryReceipt` 全字段；`OUT_OF_SCOPE` 非空渲染独立区块（`data-eureka-undo-out-of-scope` + count），`BlockedOutcome` 独立终态面板；不重算 verdict、不自己回滚。
- 传输：`buildUrslUndoIntent`/`buildUrslRecoveryIntent` + `callUrslUndo`/`callUrslRecovery` POST 到桥路径；`toUrslReceiptView` 只做投影。
- 证据：`test_reports/ursl/p2c_ui_20261105/**`（browser 12 passed；红先证 RED 6 failed / GREEN 12 passed；自检 PASS；`public/schema/undo` MD5 清单；P1-4 补齐真实菜单用例后当前计数，原 10/4 = P1-4 前历史快照）。

### 为什么

- P2c 要求 UI 入口与收据诚实呈现；旧 `revert/unrevert/compact/fork` 端口只承载内核能力，不产 URSL 语义收据，不能代替 `undo/recovery`。
- `OUT_OF_SCOPE` 必须显式单列（UM-5/UM-8）；若只在 verdict 上显示会形成假 complete。

### 未闭合项

| # | 项 | 性质 | 下一步 |
|---|---|---|---|
| P2C-O1 | 桥缺 `POST /api/session/:sid/undo\|recovery` | 断链 | G-P2C-1 交 f28 WP2/主线程补端点 |
| P2C-O2 | 新测试未登记 `vitest.config.ts` browser include | 集成叶写面 | G-P2C-2 交 A 组集成叶 |
| P2C-O3 | live MDLT 未执行 | 前置 BLOCKED | 端点就绪后按 MDLT v2 前置门执行 |
| P2C-O4 | 最近 receipt 仅存于当前组件实例（redo 可用性不跨实例/reload） | UI 投影缓存 | 后续 receipt store/会话投影统一 |

### 四锚读取

- 已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（本目录，2026-11-05 全文）+ 本 note；未只凭摘要执行。
- 写边界：cherry f28 H 组（`MessageMenubar.tsx` / `useMessageOperations.ts` / `messageMenubar.*` i18n）、本批 browser 测试、`test_reports/ursl/p2c_ui_20261105/**`、URSL/F28 四锚、`.trae/documents/20261105_模块0_URSLP2c一等撤销UI.md`；未写 `public/`、模块0/3/14、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git；**未自报 `task_id`**。
- **三值**：本批执行态完成；P2c/URSL 整体 **未闭合**（待桥端点 + GN-004 + G2）。

---

## P3.2 DR drill 记录（append-only，2026-11-05）

### 做到哪了

- 读 URSL 四锚 + note、F38 FC27（`14_统一底座_验证与红队.md` §FC27）、`cui/{api,core,adapters}`、`undo_semantics/{dto,compiler,receipt}`、既有 `test_reports/ursl/{p0_repair,lock,p2b}`。
- 建 4 个真实 F38 镜像场景（临时 worktree + data-dir + journal/CAS/ROOT，启用单写锁，不碰共享核/桥）：
  - **A 坏模型破坏模块**（线性；cp2 coverage=undecidable）→ `compile_recovery(last_safe)` 选 cp1 → `restore(cp1)`。
  - **B 崩溃/掉电**（torn journal tail + torn `ROOT` → `ROOT.prev` 回退；cp2 partial）→ 重开 → last_safe=cp1 → restore。
  - **C torn journal + torn `checkpoints.jsonl` tail** → 重开 → cp2 head 存活 → 非 head restore cp1（累计 reverse delta）。
  - **D 分支分叉**（cp2/main 坏 + cp3/rogue 分叉 head）→ 无 quarantine blocked；有 quarantine → target cp1（main 安全点），rogue 分支保留并隔离，marker 记 `quarantine=True`。
- 判据：目标 MD5 / 模块可编译探针 / 邻域与 `public/` 排除面 / `applied==affected` / capability 单次 / tombstone 不复活 / journal-ROOT / coverage 诚实 / quarantine / redo 材料 / RTO-SA null。**4 场景 53/53 PASS**，总墙钟 ~5.4s（单案 <120s）。
- 红先证 10/10（RED=AssertionError + GREEN）；器械自检 16/16 OBSERVED。

### 为什么

- P3.2 是 DR 面，不能用 undo 判据替代；必须用非 head 安全点证明 P0-5 累计 reverse delta。
- 真实 FS 镜像暴露两个 memory-backend 测试未覆盖的 P0：
  - **DR-F1**：`read_preempt()==None` 被 `cancel_requested` 当 wildcard cancel → locked FS 上 restore 恒 `partial/applied=[]`。
  - **DR-F2**：`reverse_delta` 的 `seq` 被 `Journal.append` 覆盖为帧序号 → fresh process 非 head restore `affected=[]`。
- 两处均在模块14 `cui/core/runtime.py` 最小修复（缺失 preempt=未取消；帧内保存 `checkpoint_seq/checkpoint_root`），并加聚焦回归。

### 未闭合项

| # | 项 | 性质 | 下一步 |
|---|---|---|---|
| P32-O1 | FC27 RTO/SA 仍 `[未实测]` | 证据缺口 | F38 WP14 实测；本 drill 输出 `null` |
| P32-O2 | 独立 GN-004 + 主线程 G2 | 闭合 | 主线程拉起 |
| P32-O3 | DR 仅库层 `restore`，未接产品 UI/桥 | 边界 | P5.1/P5.2 与 f28 端点 |
| P32-O4 | `restore` 不 publish 恢复 marker（head 仍指灾前 head） | 语义待裁 | 若需「恢复即新断面」需人类裁决 |
| P32-O5 | 多写者/跨实例 DR 未测 | 范围 | F38 单写锁/多写者批次 |

### 四锚读取

- 已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（本目录，2026-11-05）+ 本 note + F38 FC27 原文；未只凭摘要执行。
- 写边界：模块14 `cui/core/runtime.py`（DR-F1/DR-F2 最小修复）、`test_reports/ursl/p3_2_dr_20261105/**`、URSL/F38 锚点、`.trae/documents/20261105_模块14_DR演练与底座修复.md`；未写 `public/`、模块0、模块3、cherry、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git；**未自报 `task_id`**。
- **三值**：本批实现 + 证据 = 已完成（执行态）；P3.2/URSL 整体/FC27 **未闭合**（待 GN-004 + G2 + FC27 实测）。

### DR-F1/F2 写权追认（append-only，2026-11-05）

- **人类裁决**：2026-11-05 选 A 追认（`.trae/documents/20261105_模块0_S5收尾待裁事项.md` §一）：URSL P3.2 对模块14 `cui/core/runtime.py` 的 DR-F1/F2 修复视为 **F38 owner 授权写面**；代码保留、不撤不改。
- **范围**：仅 DR-F1（缺失 `preempt.json` = 未取消）与 DR-F2（reverse_delta 帧内 `checkpoint_root/checkpoint_seq` 重放优先）两处最小修复 + 聚焦回归；不扩大为模块14 全树写权。
- **同批登记**：`spec.md §17.5` / `checklist.md §22.1` / `topology.md` T1 脚注；F38 `checklist.md` / `note.md`。
- **写边界**：本批不改 `runtime.py`、`public/`、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git。

---

## GN-004 回修批记录（append-only，2026-11-05）

### 做到哪了

- 承接 `test_reports/ursl/gn004_fix_20261105/SUMMARY.md` 与 `.trae/documents/20261105_模块0_URSLGN004回修.md`，完成 GN-004 复审剩余 P1/P2 文本与台账修补（P1-1 计数、P2-A 本记录、P2-B 裁决留痕、P2-C FC27-B caveat、P1-2 权威层漂移残余登记）。
- 四处 P2c browser 计数由 `10 passed / RED 4 failed` 更正为 `12 passed / RED 6 failed`（P1-4 补齐真实菜单用例后当前计数；原值标注为 P1-4 前历史快照）：`tasks.md §十九 P2C-5`、`spec.md §十五`、`checklist.md §二十`、本 note P2c 段。

### 为什么

- GN-004 复审指出台账计数仍停留在 P1-4 前，与 `p2c_ui_20261105/{green_after_move.txt,red_first.json,self_check.json}`（12 passed / RED 6 failed）不一致；现按证据源更正并保留原值溯源。
- 人类裁决（P3.2 A 追认 / P2c A 移出）已执行但裁决文档 §七 缺登记，故补留痕；FC27-B 条件值不得被写成无条件工程样本 PASS，故在 P3.2 SUMMARY 补 caveat。

### 未闭合项

- P2c live MDLT 仍 `BLOCKED(no_bridge_route)`（桥缺 `/undo` `/recovery` 端点）。
- URSL 整体 / P3.2 / FC27 仍 **未闭合**；本批只修文本与台账，不宣称闭合。
- 权威层漂移残余：`public/schema/undo/recovery_receipt.schema.json` 的 `sa` description 仍写「当前执行器取 0.0/1.0」；行为已按 null/未实测，描述需 s0601 PATCH；本批未改 public，避免越界（详见本文件末尾「权威层漂移残余登记」）。

### 接续入口

- 主线程复核 `test_reports/ursl/gn004_fix2_20261105/SUMMARY.md` 后拉 GN-004 复审；放行后再处理 URSL 桥端点与 live MDLT。
- `recovery_receipt.schema.json` 的 `sa` description 由后续 s0601 PATCH 批次处理（不得在本支线直接改 public）。
- `current-note.md` 由主线程 G2 closeout 更新（本叶只读）。

### 四锚读取

- 已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（本目录，2026-11-05 全文）+ 本 note + `test_reports/ursl/gn004_fix_20261105/SUMMARY.md` + `.trae/documents/20261105_模块0_URSLGN004回修.md`；未只凭摘要执行。
- 写边界：仅 `.trae/specs/ursl-undo-semantics/**`、`.trae/documents/20261105_模块0_URSLGN004回修.md`、`.trae/documents/20261105_模块0_S5收尾待裁事项.md`、`test_reports/ursl/**`；未写 `public/`、产品代码、cherry、`current-note.md`、S5 四锚；未 git / 起 dev / 碰共享核桥。

---

### 权威层漂移残余登记（append-only，2026-11-05）

- `public/schema/undo/recovery_receipt.schema.json` 的 description 仍写「当前执行器取 0.0/1.0」；行为已按 null/未实测，描述需 s0601 PATCH；本批未改 public，避免越界。

---

## S-D2 静态准备包记录（append-only，2026-11-07）

### 做到哪了

- 全文读 URSL 四锚 + 本 note（2026-11-07）；交叉读 `s5-finalization/ledger/branch_gap_audit.md` URSL 段、`test_reports/ursl/**` 关键 SUMMARY、f28 `spec.md` 判据面、f38 `_contract.md §4/§14`。
- 产出 `.trae/specs/ursl-undo-semantics/ledger/s_d2_package.md`：U2–U12 逐项（状态/缺口/实现/测试/依赖/owner/回退）、P1–P5 波次拆解（原计划 + 现状折返）、V-URSL-1 冻结呈裁清单（V1–V14 + N1–N9）、F28/F38 硬依赖/可并行/写边界、第一波建议。
- 本叶只写 `ledger/**` + 本 note append；未写 `current-note.md`、`public/**`、产品码、rules、根 `AGENTS.md`、模块3/F38 产品写面。

### 为什么

- 四锚顶部「P1–P5 未开工」与 append-only 台账的「执行态完成」不一致，需要一份独立静态包把「已执行未闭合」与「未执行」分开，避免后续叶重做或误宣称闭合。
- V-URSL-1 / H-3~H-6 / V-URSL-3 存在**状态口径冲突**（note 回灌=已批准/已采用；四锚与 branch_gap_audit=待呈递/待裁），必须先归一才能判定全局闭合。
- F28/F38 依赖中 `cui.control/1.1.0` 未在 F38 `_contract.md` 登记、桥 `/undo` `/recovery` 缺失、session 腿未接真实 F28，是当前最硬的三个断点。

### 未闭合项

- **C-01~C-03 状态冲突**：V-URSL-1 / H-3~H-6 / V-URSL-3 的「已批准/待呈递」口径未归一 → `当前不可判定`。
- **G-U-01**：F38 `_contract.md` 未见 `cui.control/1.1.0` 登记（代码在盘）。
- **G-U-02**：桥缺 `POST /api/session/:sid/undo|recovery` → P2c live `BLOCKED(no_bridge_route)`。
- **G-U-03**：session 腿默认未接真实 F28 会话/消息执行器 → 双腿只能诚实 `partial`。
- **G-U-04**：retention 只分级不删除 → U11「GC 后 redo」缺真实故障样本。
- U2–U12 / V-URSL-1 / URSL 整体 = **未闭合**；本叶不宣称任何闭合。

### 接续入口

1. 主线程/人类先归一 C-01~C-03（V-URSL-1 / H / V-URSL-3）。
2. F38 owner append `cui.control/1.1.0` 到 `_contract.md`；f28 owner 补桥端点 + I4 + C3–C6。
3. 之后按 `ledger/s_d2_package.md` §六 第一波：门 → 桥 → 双腿 live → P5。
4. GN-004 终审 + 主线程 G2 closeout（`current-note.md` 七字段；子代理只读）。

### 四锚读取

- 已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（本目录，2026-11-07 全文）+ 本 note；未只凭摘要执行。
- 写边界：仅 `.trae/specs/ursl-undo-semantics/ledger/s_d2_package.md` + 本 note append；未写 `public/`、产品码、模块3/F38 产品写面、`current-note.md`、S5 四锚；未起 dev / 子代理 / 测试 / live；未碰共享核/桥；未 git。
- **三值**：本包 = 静态准备完成（执行态）；URSL / V-URSL-1 / U2–U12 = **未闭合**。

---

## S-D2b W0-a / W0-b 静态归一记录（append-only，2026-11-07）

> 叶：S-D2b（URSL W0 归一叶）。只做静态归一 / 契约登记检查；不跑 live、不改产品码。详细版 = `ledger/s_d2b_w0_brief.md`。

### 做到哪了

- 全文读 URSL 四锚 + 本 note（2026-11-07）；交叉只读 `branch_gap_audit.md` URSL 行、`test_reports/ursl/**` 关键 SUMMARY、F38 `_contract.md` §4/§11.3/§14、`cui/constants.py` / `cui/api.py`。
- **W0-a 归一**：定位 C-01~C-04 冲突源（四锚顶部 / 审计表 = P0 时点快照 vs 较新 append-only 人类裁决回灌 / 执行注记），按「append-only 较新记录优先、历史不重写」归一到：**V-URSL-1 = 已获人类批准（2026-11-04）**、**H-1~H-6 = 采用**、**V-URSL-3 = 已裁 C 混合（2026-11-05）**；P1/P2a/P2b/P2c/P3.2/P4.1 = **执行态完成、未闭合**；四锚顶部「待呈递 / 待裁 / P1–P5 未开工」保留为 P0 快照（stale），不改写。
- **W0-b 检查**：F38 `_contract.md` 中 `cui.control/1.1.0` / `CONTROL_VERSION_1_1` / `cui.undo/1.0.0` 均 **0 次**，`cui.control/1.0.0` 2 次（§11.3 `:227` / §14.1 `:394`）；代码 `cui/constants.py:10` 已有 1.1.0 常量 → **代码在盘、文档缺登记（G-U-01/D-02）**。应补位置 = §11.3 命名表 + `:230` 签名注 + §14.1 活性列表（或 §20 append）；证据与 owner/残余见 `s_d2b_w0_brief.md §二`。
- 产出 `ledger/s_d2b_w0_brief.md`；本 note 只 append。

### 为什么

- 四锚顶部「P1–P5 未开工」与 append-only 执行台账「执行态完成」并存；若不分开，接续叶会重做已执行态，或把「执行态完成」误当「闭合」。
- V-URSL-1 / H / V-URSL-3 的「已批准/采用/已裁」与「待呈递/待裁」并存；按 `tasks.md:302` 已有先例（§二 台账为 P0 快照，以追加表为准）归一，避免全局状态长期 `当前不可判定`。
- F38 `cui.control/1.1.0` 是 URSL 硬依赖（`spec.md:513`）与 P1b-1 既定交付（`tasks.md:74`），文档缺登记会使 U2 冻结不完整。

### 未闭合项

- **G2 未做**：主线程尚未以 append 方式同步四锚 + `current-note.md`；本叶不写这两处。
- **W0-b 未执行**：F38 `_contract.md` 1.1.0 登记待 F38 owner（T1）；`cui.undo/1.0.0` 是否同批登记、`cui_contract.py:11` legacy 1.0.0 如何处置（R-W0b-1/2/3）待 F38 owner 确认。
- **归一可被推翻**：若主线程 / 人类不认可「append-only 较新记录优先」，C-01~C-03 退回 `当前不可判定` 并重签；本叶不代人类重签。
- **不宣称闭合**：URSL / V-URSL-1（批准 ≠ 闭合）/ U2–U12 / P1–P5 = **未闭合**。

### 接续入口

1. 主线程 / 人类确认 `s_d2b_w0_brief.md §1.2` 归一规则；认可则 G2 时 append 同步四锚 + `current-note`，不认可则回退重签。
2. F38 owner 按 `s_d2b_w0_brief.md §2.2` append `cui.control/1.1.0` 登记。
3. 后续叶读状态以「append-only 执行台账 + `s_d2b_w0_brief.md §1.3` + 本条 append」为准，不得只看四锚顶部。

### 四锚读取

- 已读：`spec.md`（970）/ `topology.md`（726）/ `tasks.md`（555）/ `checklist.md`（675）/ 本 note（836）（本目录，2026-11-07 全文）+ F38 `_contract.md` 只读；未只凭摘要执行。
- 写边界：仅 `ledger/s_d2b_w0_brief.md`（新建）+ 本 note append；未写 `public/`、产品码、模块3/F38 产品写面、`current-note.md`、S5 四锚；未起 dev / 测试 / live / 子代理；未碰共享核/桥；未 git。
- **三值**：W0-a 静态归一记录 / W0-b 检查 = **已完成（执行态）**；URSL / V-URSL-1 / U2–U12 = **未闭合**。

---

## W4-URSL 静态实现组记录（append-only，2026-11-08）

### 做到哪了

- **前置确认（不重开）**：V-URSL-1 = 已批准（2026-11-04）；V-URSL-3 = 已裁 C 混合（2026-11-05）；H-1~H-6 = 采用。
- 新增 `undo_semantics/state.py`：状态机（`OperationState` / 合法转换）+ append-only `ReceiptIndex`（首次 applied 锚点、`undo_key`/`recovery_key` 唯一、`noop_for`、`confirm` 二次确认拒绝）。
- 新增 `undo_semantics/bridge.py`：P2c 桥路由内核（`POST /api/session/<sid>/undo|recovery`）+ 失败隔离（executor 异常 → 两腿 failed → `partial`，绝不 complete）。
- `undo_semantics/__init__.py` 导出 `state` / `bridge`。
- 出 F38 契约缺口 s0601 patch 文本（`.trae/documents/20261108_模块0_URSL_f38契约缺口_s0601_patch.md`）；**未写 public**。
- brief：`.trae/specs/ursl-undo-semantics/ledger/w4_ursl_brief.md`。

### 为什么

- U6/U8/U10 缺显式的幂等/状态/失败隔离承载；U2 缺 F38 1.1.0 契登记；P2c 缺桥路由。补静态内核使 U2–U12 可被独立机测，同时不越模块0/ public 写面。

### 未闭合项

| # | 项 | 前置 |
|---|---|---|
| W4-O1 | F38 `_contract.md` 登记 1.1.0 / `cui.undo/1.0.0` | F38 owner（T1） |
| W4-O2 | public `sa` description PATCH | V-URSL-2 + Geass + 人类 |
| W4-O3 | module0 `u0_http_bridge` 注册 `/undo` `/recovery` | f28 WP2；模块0 不 import 模块3 |
| W4-O4 | session 腿真实 F28 执行器 | f28 C3/C4 |
| W4-O5 | P2c / P5 live MDLT | W4-O3 + W4-O4 |

### 四锚读取

- 已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + 本 note + `ledger/s_d2_package.md` / `s_d2b_w0_brief.md` + f38 `ledger/s_d1_package.md` + `s5-finalization/ledger/branch_gap_audit.md`（2026-11-07/08 全文，非摘要）。
- 写边界：模块3 `undo_semantics/{state,bridge,__init__}.py`；`test_reports/ursl/w4_20261108/**`；`.trae/documents/20261108_..._s0601_patch.md`；URSL 四锚 + 本 note；`ledger/w4_ursl_brief.md`。**未写** `public/`、`current-note.md`、`DECISION_SHEET.md`、模块0、模块14、cherry、S5 四锚。
- **三值**：本批静态实现 + 证据 = **已完成（执行态）**；URSL / U2–U12 / P1–P5 = **未闭合**。


<!-- S5-GLOBAL-20261113 -->
## 人类门材料（append-only，2026-11-13）

- 材料：`test_reports/s5_global_20261113/human_gates/ursl.md`（4 待裁 / 12 选项 / 16 证据）。
- 事实校正：V-URSL-1（2026-11-04 批准）、V-URSL-3（C 混合）、H-1~H-6 已采用，不重开；剩 V-URSL-2、状态归一、P5.3、live。
- 三值：材料完成；裁决未开始；URSL 未闭合。

<!-- S5-PARALLEL-20261113 -->
## 人类门材料 · 独立复核（append-only，2026-11-13）

- 叶 task_id：`ses_e2dd1df57ffes07hE6Lo1WLo1V`（S5-PARALLEL E4）。
- 44 项 / 129 选项独立复算一致；本支线 4 项 / 12 选项；证据存在率 100%。
- stale 校正：V-URSL-1（2026-11-04 批准）、V-URSL-3（C 混合）、H-1~H-6 已采用，不重开；剩 V-URSL-2 / 状态归一 / P5.3 / live。
- V2 五件仍 `awaiting_human`（5/5），`public/schema/prokaryon/` 不存在；治理可达，状态未变。
- 证据：`test_reports/s5_parallel_20261113/human_gates/**` + `v2_state/**`；组账 `LEDGER.md §五`。
- 三值：材料完成；裁决未开始；URSL 未闭合。
