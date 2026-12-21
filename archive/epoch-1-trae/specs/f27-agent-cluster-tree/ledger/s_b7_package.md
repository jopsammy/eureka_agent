# f27 · S-B7 锚点与 CP 重签叶（contract 2.0.0 对齐包）

> **角色**：S-B7（f27 锚点与 CP 重签叶）。**只做静态 / 证据映射**：不跑 live、不启 dev、不启停共享核/桥、不改产品码、不写 `public/**` / `current-note.md` / rules / 根 AGENTS。
> **写面**：`.trae/specs/f27-agent-cluster-tree/ledger/**` + `note.md` / `checklist.md`（最小 append，仅更正行）。
> **日期**：2026-11-07。
> **闭合声明**：**本包不宣称 C9 / f27 / CP1–CP4 / CP5 / CP6 闭合**，不代签 `[V]`，不以旧证据冒充 2.0.0 新证据。

## 四锚已读（强制记录）

| 锚 | 路径 | 读取 |
|---|---|---|
| spec.md | `.trae/specs/f27-agent-cluster-tree/spec.md` | 继承 S-B5（2026-11-07）全文读取记录；本叶**定向复核**漂移相关段（L3/60-134/335-473） |
| topology.md | `.trae/specs/f27-agent-cluster-tree/topology.md` | 继承同上；本叶定向复核（L5/24-62/94-156/258/712） |
| tasks.md | `.trae/specs/f27-agent-cluster-tree/tasks.md` | 继承同上；本叶定向复核（L5/19-64/200-289/1026-1128） |
| checklist.md | `.trae/specs/f27-agent-cluster-tree/checklist.md` | 继承同上；本叶定向复核（L3-5/50-139/1040-1218） |
| note.md（非第五锚） | `.trae/specs/f27-agent-cluster-tree/note.md` | 定向复核（L1-75/639-782） |

读取时间：2026-11-07。另读：`ledger/s_b5_package.md`；`public/schema/subagent/{subagent_cluster_actions.schema.json,CHANGELOG.md}`（只读）；`test_reports/f37/b7/run_20261104/{GATE_PACKAGE.json,f27_cp_v_value_prereq.json}`；`test_reports/f27/**` 目录清单与 `closeout_package.md`；f39 `ledger/{s_d3b_w1_brief.md,s_d3_package.md,authorization.md,G-RUN.md,G-TURN.md}`。

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| 2.0.0 真相源 | `subagent_cluster_actions` **2.0.0**（f39 V1，2026-11-06；人类 2026-11-05 批准）；`root_terminal_record` **2.0.0**；`subagent_state` **1.2.0**；`subagent_tree` **1.0.0（不变）** |
| f27 四锚最后登记 | **1.2.0（2026-11-05）**；无 2.0.0 / run-turn ERRATA 登记 |
| **漂移条数** | **16 条行级**（去重语义类 6：版本跨代 7 行 / scope→subtree 3 / 单按钮 3 / affected 含 target 1 / run-turn 2 / legacy 留言 4，行级有交叠） |
| **CP 重签映射** | **4 个**（CP1–CP4）；**无 1 个可纯静态重签闭合**——CP1/CP2 仅通道 A 可静态重跑，CP1/CP2/CP3 需 live，CP1–CP4 全需 GN-004 |
| **B7 选项** | **3 个**（A 等效组合 / B 严格共享窗 / C 维持未闭） |
| 待人类 | B7 A/B/C（**必须**）；CP4 等效性（若走等效）；f34 / f24 相关另案 |
| 待 GN-004 | CP1–CP4 重签（CP1–CP3 T2 型，CP4 T1） |
| wall | 静态读取/写作；**未跑任何测试 / live**；命令级 wall 均 ≤120s，未触发超墙；总时长在静态预算内 |

---

## 一、漂移清单（f27 四锚 vs 产品 2.0.0）

### 1.1 2.0.0 现行口径（判据锚点）

- **终止域**：产品 UI/路径**恒 `subtree`**；单入口（「终止该节点及仍在运行的下级」）。`scope=node` 产品退役，仅 legacy 请求兼容（迁移窗 coerce→subtree + `scope_coerced`，稳定后 reject）。
- **记录**：一次调用一条聚合 `TerminalRecord`；必填增 `targetTurnId / targetTurnSource / affectedRuns[] / kernelOnlySessionIds[]`；可选 `targetRunId? / cascade[]`。
- **affected 语义**：`affected = unique(affectedRuns[].sessionId)`；**target 仅在自身有运行 run 时进入**；全 kernel-only 允许 `[]`，由 `kernelOnlySessionIds[]` 承载；后代由 `cascade[]` 覆盖（固定 `cancelled/cascade`）。
- **共享 `TerminalCause`**：不增 `cascade` / `hung`；`cascade` 只在 `cascade[]` / `RunAffectCause`，`hung` 只在 `RootTerminalCause` / `RunAffectCause`。
- **记录身份分形**：`scope=node|subtree` + 非空 parent ⇒ `TerminalRecord`；`scope=root` / `parentSessionId=null` ⇒ `RootTerminalRecord`（2.0.0：`actor=guard|human`、`state=cancelled|failed`、独立 `RootTerminalCause`）。
- **run/turn**：`runId` 同 run 稳定、跨 run 唯一、`(sessionId,runId)` 唯一；`turnId` = `originInputId` 优先 / boundary / `derived|unassigned`；`terminalFacts` = sessionId 键 + `runId`/`runStartedAt` 有效门；跨回合 `usageInstances`（`reuse:<origin>:<child>`，保留旧 turn）；`turnArchive` 跨原点业务 id 交集=0；`nodeActivity`（`waiting_children` 是**节点活动投影，不是 run 态**）；终态不可逆**仅对该 run**，新 run = 新 incarnation，无 terminal→running 边。
- **legacy**：`cluster-send-parent-message` 2.0.0 **保留**（未删除），产品路径零调用；删除需未来 s0601。

### 1.2 逐锚漂移表（D-01 ~ D-16）

> 「最小 append 更正」= 只追加 ERRATA 指针，**不重写被更正原文**（原文保留为历史）。ERRATA 编号见 §1.3。

| # | 锚 / 行 | 现文（摘要，保留为历史） | 2.0.0 真相 | 漂移类 | 最小 append 更正 |
|---|---|---|---|---|---|
| D-01 | spec.md:67（F3） | 「树上任一节点可终止（node / subtree 域）；3 预设 + 自定义 + 无理由」 | 产品单入口、恒 subtree；node 仅 legacy | S / B | E-01 |
| D-02 | spec.md:67（F3） | 回执含 `actor/cause/confirmedAt/evidence`（M13 字段集） | 另必填 run 级字段；affected 为 session 投影 | R / A | E-02 |
| D-03 | spec.md:390 | 「CP1 的 s0601 已由 cluster IPC 1.1.0 实落」 | 已 MAJOR 2.0.0 | V | E-03 |
| D-04 | spec.md:408-436 | 「f34 契约 1.2.0 渲染层 record 投影适配」 | 1.2.0 仅历史；2.0.0 record/root 字段与身份分形 | V | E-04 |
| D-05 | topology.md:712 | 同上（f34 1.2.0 结构面 append） | 同上 | V | E-04 |
| D-06 | topology.md:24/34/46/62/94/113/258 | 「终止+上级留言」为六能力之一；WP-D 终止+留言 | 无独立留言/第二步；产品终止单入口恒 subtree | L / S / B | E-08 |
| D-07 | tasks.md:24（修订 v10） | 「node/subtree + 可选上级留言确认条」；契约测试 public 1.0.0 | 单入口恒 subtree；legacy 留言零调用；契约 2.0.0 | S / B / L / V | E-08 + E-03 |
| D-08 | tasks.md:245 | 「`subtree` 空 affected 口径 A6 = 实际后代」 | affected 含 target（条件化）；全 kernel-only 允许 `[]`；后代走 cascade | A | E-06 |
| D-09 | tasks.md:1026-1128 | 「f34 契约 1.2.0 …」多段 append | 1.2.0 仅历史；2.0.0 为准 | V | E-04 |
| D-10 | checklist.md:5 | M13 `TerminalRecord` 15 字段列表 | 2.0.0 增 run 级字段 | V / R | E-05 |
| D-11 | checklist.md:80（CP1） | 「WP-D cluster IPC 契约化链〔s0601 上交中〕」 | 已 2.0.0 落位；CP1 待按 2.0.0 重签 | V | E-03 |
| D-12 | checklist.md:1091 | 「CP1 的 s0601 已由 cluster IPC 1.1.0 实落」 | 已 2.0.0 | V | E-03 |
| D-13 | checklist.md:1139 | 「f34 契约 1.2.0 record 投影适配」 | 1.2.0 仅历史 | V | E-04 |
| D-14 | note.md:5 | M13 15 字段列表 | 2.0.0 增 run 级字段 | V / R | E-05 |
| D-15 | note.md:60 | 「legacy parent-message 1.1.0 保留、R2 收口后 2.0.0 删除」 | 2.0.0 **未删除** legacy；零产品调用 | L / V | E-07 |
| D-16 | note.md:67 | 「现状 = 行内确认条（作用域 + 可选留言）」 | 单入口恒 subtree；留言 legacy | S / B / L | E-08 |

> 补充：`topology.md:154` C3 hook 签名仍含 `terminateNode(id, scope, …)`——2.0.0 请求侧 `scope` 字段合法（产品恒 subtree），**不构成契约漂移**；但「作用域选择」的产品语义由 E-01/E-08 更正。`spec.md:417`「请求侧 scope 不扩」仍成立，保留。

### 1.3 最小 append 更正清单（ERRATA-E01 ~ E09，不重写历史）

```text
E-01  spec.md:67 F3「node / subtree 域；3 预设…」→ 产品单入口、恒 subtree；node 仅 legacy
E-02  spec.md:67 F3 回执字段 → 2.0.0 run 级字段 + affected session 投影
E-03  spec.md:390 / checklist.md:80 / checklist.md:1091「1.1.0」→ 契约已 2.0.0；CP 按 2.0.0 重签
E-04  spec.md:408-436 / topology.md:712 / tasks.md:1026-1128 / checklist.md:1139 / note.md:639-693
      （f34 1.2.0 append）→ 保留为 1.2.0 历史；2.0.0 root/TerminalRecord 口径以本包 §1.1 为准
E-05  checklist.md:5 / note.md:5（M13 15 字段）→ 保留为 M13 历史；2.0.0 字段集见 E-02
E-06  tasks.md:245「A6 = 实际后代」→ affected 含 target（条件化）/ kernel-only []/ cascade
E-07  note.md:60「2.0.0 删除 legacy parent-message」→ 2.0.0 未删除；产品零调用
E-08  topology.md:24/34/46/62/94/113/258、tasks.md:24/64、note.md:67「终止+上级留言 / 作用域选择」
      → 产品终止单入口恒 subtree；无独立留言/第二步
E-09  全锚 run/turn 口径（未 run-aware）→ terminalFacts 7 点 / usageInstances / turnArchive 0 交集 /
      nodeActivity / 新 run incarnation / 终态不可逆仅对该 run
```

**执行方式**：上列 ERRATA 已由本叶以**最小 append** 落 `checklist.md`（2026-11-07 S-B7 段）；`spec.md` / `topology.md` / `tasks.md` / `note.md` 的原文**不在本叶写面**，由 f27 owner 按同编号追加（不得重写原文）。本包只给指路，不代替 owner 落笔。

### 1.4 漂移统计

- **行级 16 条**（D-01~D-16），其中 D-04/D-05/D-09/D-13 为同一「f34 1.2.0 append」跨锚分布。
- **语义类**：版本跨代（V）7 行；scope→subtree（S）3 行；单按钮（B）3 行；affected 含 target（A）1 行；run/turn（R）2 行 + 台账字段面；legacy 留言（L）4 行（与 S/B/V 交叠）。
- **高风险**：D-01/D-07/D-16（产品语义与锚点直接冲突）、D-08（affected 口径）、D-15（把「保留」写成「删除」）。

---

## 二、CP1–CP4 重签映射（按 2.0.0 重写判据 → 证据）

> **总纪律**：CP1–CP4 仍是「**证据重签**」问题，不是重新实现；但 2.0.0 下**旧 1.x 证据不得直接充当新证据**。下表一律区分「历史证据（仅参考）」与「2.0.0 需重取证据」。

### 2.1 总表

| CP | 2.0.0 判据（重写） | 可作 2.0.0 证据的候选 | 纯静态可重签？ | 需 live？ | 需 GN-004？ | 不得冒充 |
|---|---|---|---|---|---|---|
| **CP1 B1 收口（IS1）** | WP-A 纯函数不变（stats/layout 同源）；WP-D hook/主进程产**单条 2.0.0 TerminalRecord**：产品路径 subtree、`affectedRuns[]` 权威、`affected` session 投影（target 条件化）、`cascade[]` 覆盖后代、`kernelOnlySessionIds[]` 审计、`targetTurnId/TargetTurnSource` 齐备、evidence ≥2、父 user 增量=0 / prompt=0、human=cancelled/human_terminated、终态**对该 run**不可逆 | WP-A 纯函数重跑（F40）；2.0.0 契约/类型投影测试重跑；WP-D 通道 A 重跑；**WP-D 真实终止 MDLT（新）** | **部分**（仅 WP-A 纯函数 + 契约/类型 + 通道 A） | **是**（WP-D 真实终止） | **是**（T2） | 2026-10-17 的 `wp-a/**`、`wp-d/**`（1.0.0 证据）不得直接签 2.0.0 |
| **CP2 B2 收口（IS2）** | WP-B/C/E 按 V10.3：渲染 N 节点、点击=聚焦+开卡、真实 `session_id` 跳转、呼吸阈值、窗化计数；**V10.3 重跑**（旧 V4 不作数） | `r4/**`（20/228、冻结 32/32）+ `r5` 视觉批的**通道 A 重跑**；通道 B 逐项 MDLT（新） | **部分**（仅组件/浏览器通道 A） | **是**（开树/点进/入口呼吸） | **是**（T2） | 旧 V4 CP2「已闭合」、旧 F4 留言命中均不得作 2.0.0 证据 |
| **CP3 B3 收口（IS3）** | WP-F 基准 + 双通道全绿：V10.3 大 N（≥200）标签/动效/全屏/跟手 ≤2px；器械自检；红先证两跑 | 无现成 2.0.0 证据；旧 C1-strict 数值（N=2000 11.489ms / N=5000 28.184ms）**仅历史**；须 V10.3 重跑 | **否** | **是**（基准 + 全链 MDLT） | **是** | 旧 V4 C1-strict 数值、旧基准不得充当 V10.3 重跑 |
| **CP4 GN-004 T1 通过** | 以**当前 2.0.0 四锚 + 执行面证据**拉起 GN-004，scope=CP4，无 HARD/SOFT_BLOCK | 2026-11-03 `ses_e5e5de775ffeUS6PZTbnwJ1Dsk` = **收口包审查**，**不等价 CP4**；旧 V4 T1 仅历史 | **否**（独立审查不可自签） | 否 | **是**（T1） | 不得把 `ses_e5e5…` 或旧 V4 T1 直接写成 CP4 通过；等效须书面登记 |

### 2.2 逐 CP 说明

**CP1**
- 判据重写要点：2.0.0 的终止是 **run 级聚合**，不是「node/subtree 二选一」。WP-A（stats/layout 纯函数）与记录 schema 解耦，可静态重跑；WP-D 必须验证 `affectedRuns[]`（含 target 条件化）、`cascade[]`、`kernelOnlySessionIds[]`、`targetTurnId` 与零父 prompt 同时成立。
- 证据分层：
  - 历史：`test_reports/f27/wp-a/**`、`wp-d/**`（2026-10-17，1.0.0 口径）；`test_reports/f27/r1/**`（状态真相，静态/单测）。
  - 2.0.0 候选：`test_reports/f39/w3/finish_20261105/SUMMARY.md`（单按钮 / activity 门 / affected 含 target，**组件面支持证据，非 f27 CP1 签收**）；`test_reports/f39/w7/fix_20261106/runstate_20261107/FIX_RUNSTATE_SUMMARY.md`（root/run-state，经 F40）。
  - 需新取：WP-D 真实终止 MDLT（offset 实例，B7 稳定后）；2.0.0 契约测试重跑。
- 需 GN-004：T2 型检查点审查。

**CP2**
- 判据重写要点：2.0.0 的 record schema 对树可视/点进/呼吸/窗化基本无侵入；但 **V10.3 已重开**，旧 V4 的 CP2 闭合不算。
- 证据分层：
  - 历史：旧 V4 CP2「已闭合（2026-10-22）」；旧 F4 留言命中（V10.3 失效，违规证据）。
  - 候选：`test_reports/f27/r4/**`（20/228、冻结 32/32）；R5 视觉还原/UX 批的通道 A。
  - 需新取：通道 B 逐项 MDLT（注入委派 → 开树 → 点击聚焦/开卡 → 入口呼吸）。
- 需 GN-004：T2。

**CP3**
- 判据重写要点：纯静态无法闭合；须 V10.3 基准 + 全链 MDLT + 器械自检 + 红先证两跑。
- 证据分层：
  - 历史（不得作 V10.3 证据）：旧 V4 C1-strict（N=2000 11.489ms / N=5000 28.184ms；Panel N=1001 16.10/16.40ms）；`F6_DECISION.md` 旧口径。
  - 需新取：V10.3 基准（大 N、标签、Panel 全路径）；全链 MDLT；器械自检 + 红先证。
- 需 GN-004：是（阈值默认不再由人类裁，除非改阈值）。

**CP4**
- 判据重写要点：CP4 的本质是**独立审查**，不能静态重签。必须以 2.0.0 四锚 + 执行面重新拉起 GN-004，并在 prompt 中明确 `scope=CP4`。
- 证据分层：
  - 历史：旧 V4 T1（警示放行）；2026-11-03 `ses_e5e5de775ffeUS6PZTbnwJ1Dsk`（收口包审查，非 CP4）。
  - 若人类/上级认可等效：**须书面登记等效性**，执行者不得自判。
- 需 GN-004：T1（强制）。

### 2.3 重签顺序与前置

```text
2.0.0 锚点 ERRATA 落笔（owner）
  → CP1/CP2 通道 A 静态重跑（F40）
  → CP1 WP-D / CP2 通道 B live（B7 稳定后；offset 实例）
  → CP3 V10.3 基准 + 全链 MDLT
  → CP4 GN-004（T1，scope=CP4）
  → 四者全重签后，CP5 才可启动坐签
```

- **不得**：先跑 CP3/CP4 跳过 CP1/CP2；用旧证据填新签；把 CP4 等效审查写成已通过而未登记。

### 2.4 映射统计

- CP 重签映射 = **4 个**。
- 纯静态可重签闭合 = **0**；纯静态可重跑「候选证据」= **2 个**（CP1 的 WP-A/契约/通道 A；CP2 的组件/通道 A）。
- 需 live = **3 个**（CP1/CP2/CP3）。
- 需 GN-004 = **4 个**（CP1–CP4）。
- 需人类书面裁决 = **1 个条件项**（CP4 等效性，仅当不走新 GN-004）。

---

## 三、B7 桥 A/B/C 人类决策包

### 3.1 判据与现状（只读引用，不代签）

- 判据（`f37-b7-reconcile-overhaul/spec.md:169`）：① 单趟 <2s；② 第二趟 append=0；③ 一次受控 eureka 回合 CPU 峰值 <30% 且 5 分钟内回落；④ 0 客户端 CPU <1%；⑤ healthz 200。**五项同时满足**才允许 R9 恢复 L2-LIVE；**SI 私面不能替代共享 8770 单窗口验收**。
- 现状（`test_reports/f37/b7/run_20261104/**`）：
  - 共享 8770：B7-1/2/5 绿；B7-3/B7-4 当前不可判定（2 被动 SSE 客户端 + bridge idle 20.3%）。
  - 私面隔离：5/5 全绿（真实核 4096 + 真实模型回合 + 0 客户端）。
  - f27 CP-V-Value 前置（严格口径）：**未满足**。
- 运行态 caveat：共享桥 PID 启动早于 `u0_http_bridge.py` 运行期修改，**不是当前源码 head**；严格按当前源码验收需共享面重启（TK-6：协同 + 人类）。
- 证据包：`test_reports/f37/b7/run_20261104/GATE_PACKAGE.json`（A/B/C）；`f27_cp_v_value_prereq.json`（verdict = 未满足）。

### 3.2 三选项（影响 / 风险 / 回退）

| 选项 | 内容 | 影响 | 风险 | 回退 | 前置 / 成本 |
|---|---|---|---|---|---|
| **A 接受组合** | 人类书面接受「shared B7-1/2/5 + private B7-3/4」为 CP-V-Value 前置满足 | 立即解除 CP-V-Value 前置；可恢复 r9 live V2a/V2b/V3/V4 + `[V]`；成本最低 | 严格「共享单窗口 5/5」被等效豁免；共享桥源码漂移 caveat 仍在；后续若要求严格仍需 B | 撤销等效登记；转 B 复跑 | 无新增 live；**人类价值/验收裁决，执行者不得自判**；必须留痕 |
| **B 严格共享窗** | 按 §4.15 跨支线协同：与 offset-30 dev / 代理 passive SSE owner 取得 **0 客户端共享 8770 窗口**，冻结共享面后经 F40 复跑 shared probe 取 5/5 | 取得严格机器证据，无豁免；CP-V-Value 前置按原判据满足 | 协同窗口成本；共享桥源码漂移（若须重启 = TK-6，另需人类）；触碰共享面风险 | 窗口不可得 → 回落 A（人类接受）或 C；不得私自 kill 他路 | 1 个协同窗口；单 run 17–73s；whole ≤300s；共享面**只读 attach，不重启/不替换** |
| **C 维持未闭** | 仅登记技术面 5/5；f27 继续只读窗口，前置保持未满足 | 不新增 live、不豁免；最保守 | CP-V-Value / CP5 / CP6 被无谓阻塞；进度损失 | 随时可转 A/B | 0 成本；不推荐，除非人类主动要求冻结 |

### 3.3 建议与纪律

- **建议**：若人类接受等效 → **A**（成本最低）；若要求严格机器证据 → **B**（一个协同窗口，≤5min 测试 + 协调）。**C 仅在人类要主动冻结时选**。
- **硬纪律**：
  1. **不得把私面 5/5 写成共享 5/5**；
  2. 共享面（4096/8770）**只读 attach，不重启/不替换/不停止**；清场须 `cross-branch-coordination`，**不得按进程名/端口模糊杀**；
  3. 任何复跑经 **F40 唯一入口**；单案 ≤120s、whole ≤300s、step/stall ≤30s；资源门 avail ≥6144MB、本进程 RSS <1GB；
  4. 选项 A 是**人类裁决**，不是执行者可代签项；选项 B 若需重启共享桥 = **TK-6 + 人类**，不在本包默认范围。

---

## 四、待人类 / 待 GN-004 / 待各 owner

### 4.1 待人类

1. **B7 A/B/C**（本包 §三；**必须**）。若选 A，须书面登记等效。
2. **CP4 等效性**（仅当不走新 GN-004）：须书面认可 `ses_e5e5…` 为 CP4 等效审查，否则按新 GN-004 重签。
3. f34 / f24 等跨支线裁决（沿用 `s_b5_package.md` §六.1，本叶不重复裁）。

### 4.2 待 GN-004

- CP1 / CP2 / CP3（T2 型）与 CP4（T1）重签；CP4 明确 `scope=CP4`。
- 不得以旧 `ses_e5e5…` 直接充当 CP4。

### 4.3 待各 owner

- **f27 owner**：按 §1.3 E-01~E-09 对 `spec.md` / `topology.md` / `tasks.md` / `note.md` 追加最小 ERRATA（不重写原文）；旧测试期望更新（`scope=node` / 旧 record fixture / affected 口径）。
- **f39 owner**：W1–W7 状态与 f27/f34 ERRATA 回改（`G-RUN.md` / `G-TURN.md` 的「f27 四锚 ERRATA 未 append」仍成立）。
- **B7 owner**：共享桥源码漂移说明；选项 B 的协同窗口。
- **主线程**：G2 closeout / `current-note.md` 七字段（本叶不写）。

---

## 五、写面 / wall / 资源 / 回退 / 闭合声明

| 项 | 值 |
|---|---|
| 叶类型 | 静态读取 / 证据映射 / 写锚点；**未跑 live、未启 dev、未启停共享核/桥、未改产品码、未写 `public/**` / `current-note.md` / rules / 根 AGENTS** |
| 唯一入口 | 本包未执行测试；未来任何测试必须经 `test_reports/_harness/test_entry_adapter.py` |
| wall | 静态读取/写作；命令级 wall 均 ≤120s，未触发超墙；无测试执行 |
| 资源 | 只读/文本写入，未新增重进程；未触碰共享面 |
| 写面 | 仅 `.trae/specs/f27-agent-cluster-tree/ledger/s_b7_package.md` + `note.md` append + `checklist.md` append（仅更正行） |
| 回退 | 删除本文件 / 还原 note、checklist 的 2026-11-07 S-B7 append 段；无产品 / 契约 / 共享面副作用 |
| 闭合声明 | **无**；f27 仍**未闭合、不可终签**；C9 / CP1–CP4 / CP5 / CP6 **均未闭合** |

---

## 三段交接（rules-5）

### (1) 工程过程

1. 定向复核 f27 四锚 + note（继承 S-B5 全文读取；本叶复核漂移相关段）。
2. 只读核对 public 2.0.0 schema / CHANGELOG；f39 `s_d3b_w1_brief` / `s_d3_package` / `authorization` / `G-RUN` / `G-TURN`；B7 证据包。
3. 列 16 条行级漂移（D-01~D-16）+ 9 条最小 append ERRATA（E-01~E-09）。
4. 按 2.0.0 重写 CP1–CP4 判据→证据映射（4 个），标注 live/GN-004/静态。
5. 写 B7 A/B/C 人类决策包（影响/风险/回退）。
6. 产出本包 + 最小 append `note.md` / `checklist.md`；不宣称任何闭合。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| 本包（静态映射） | **已完成（本叶）** |
| 漂移清单 | **已完成（16 行 / 9 ERRATA）** |
| CP1–CP4 映射 | **已完成映射；重签未执行 → 未闭合** |
| B7 决策包 | **已完成；待人类裁决** |
| f27 / C9 / CP5 / CP6 | **未闭合、不可终签** |

### (3) 最终结果 / 接续入口

- **关键结论**：f27 四锚停在 1.2.0，与产品 2.0.0 存在 16 条行级漂移，核心为 scope→subtree / 单按钮 / affected 含 target / run-turn ERRATA / legacy 留言保留；CP1–CP4 无纯静态闭合路径，须按 2.0.0 重取证据并过 GN-004；B7 三选项待人类裁决。
- **接续入口（按序）**：
  1. 人类裁 B7 A/B/C（及 CP4 等效性，若选）。
  2. f27 owner 按 E-01~E-09 追加 ERRATA（不重写原文）。
  3. CP1/CP2 通道 A 静态重跑（F40）→ CP1/CP2 通道 B live → CP3 V10.3 基准 + MDLT。
  4. GN-004 重签 CP1–CP4（CP4 scope=CP4）。
  5. 四者全重签后，CP5 才可启动。
- **不得**：以本包宣称 f27 / C9 / CP1–CP4 / CP5 / CP6 闭合；不得把私面 B7 5/5 写成共享 5/5；不得把 1.x 旧证据冒充 2.0.0 新证据。

---

*S-B7（f27 锚点与 CP 重签叶）| 2026-11-07 | 未跑 live / 未启 dev / 未改产品码 / 未碰共享面 / 未写 public*
