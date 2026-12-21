# f27 · S-B5 收口准备包（静态证据 + 可执行方案）

> **角色**：S-B5（f27 集群树收口准备叶）。**只做静态设计 / 证据整理**；不跑 live、不启 dev、不启停共享核/桥、不改产品码、不写 `public/**` / `current-note.md` / rules / 根 AGENTS。
> **写面**：`.trae/specs/f27-agent-cluster-tree/ledger/**` + `note.md`（append）。
> **日期**：2026-11-07。**本包不宣称 f27 闭合、不宣称 C9 / CP5 / CP6 通过、不代签 `[V]`。**

## 四锚已读（强制记录）

| 锚 | 路径 | 读取 |
|---|---|---|
| spec.md | `.trae/specs/f27-agent-cluster-tree/spec.md` | **全文已读**（473 行） |
| topology.md | `.trae/specs/f27-agent-cluster-tree/topology.md` | **全文已读**（731 行） |
| tasks.md | `.trae/specs/f27-agent-cluster-tree/tasks.md` | **全文已读**（1128 行） |
| checklist.md | `.trae/specs/f27-agent-cluster-tree/checklist.md` | **全文已读**（1218 行） |
| note.md（非第五锚） | `.trae/specs/f27-agent-cluster-tree/note.md` | **全文已读**（748 行） |

读取时间：2026-11-07（本轮执行前）。另读：`s5-finalization/ledger/branch_gap_audit.md` f27 段 + §3.2；f27 `ledger/{contract_migration_s0601.md,r9_survey.md,draft_subagent_cluster_actions.schema.json}`；`test_reports/f27/**` 关键证据目录；`f34/ledger/s_b2_package.md`；`public/schema/subagent/{CHANGELOG.md,subagent_cluster_actions.schema.json,root_terminal_record.schema.json}`（只读）；`f37-b7-reconcile-overhaul/spec.md:169`；`test_reports/f37/b7/run_20261104/{README.md,GATE_PACKAGE.json}`；`f39-unified-termination` 相关只读证据；`AGENTS.md §4.15`（B7 桥 / TK-6）。

---

## 〇、静态对账结论（先消歧）

1. **`branch_gap_audit.md §3.2` 与执行面不一致**：该段仍写「R1~R5 未启动」；但 `tasks.md` 已有 2026-10-23~11-03 的 R1/R2∥R3/R4/R5 执行台账与证据。**本包采信四锚执行面（tasks/note/checklist）与 `test_reports/f27/**` 实存证据**；`branch_gap_audit` 该行属**调度摘要滞后**，应回改（不属本叶写面）。
2. **R1–R5 已完成的是「执行/交付」，不是「支线闭合」**：R1 叶级可判、R2/R3 代码 + 通道 A、R4 视觉系统交付、R5 多轮 live；但 CP1–CP4 未重签、CP-V 两门未闭合、CP5/CP6 未闭合，故 **f27 仍不可终签**。
3. **契约版本跨代未登记到 f27 四锚**：`public/schema/subagent/subagent_cluster_actions.schema.json` 已由 f39 V1 升 **2.0.0（MAJOR，2026-11-06）**；f27 四锚最后只登记到 **1.2.0（2026-11-05）**。f27 产品投影代码已出现 2.0.0 字段/单按钮/activity-scoped 形态（静态只读观察），但**f27 锚点尚无 2.0.0 / run-turn ERRATA 登记**。这是本包最主要的「契约投影」缺口，详见 §四。
4. **本包不把 f39 证据改写成 f27 闭合证据**：f39 有 W1/W2/W3/W7 实存证据，但 f39 四锚仍大面积标「W1 未开始」；跨支线锚点漂移应由 f39 owner 回改，f27 只消费其已落契约与可核证据。

---

## 一、R1–R5 可执行包（目标 / 前置 / 证据 / 缺口 / 验收 / owner / 时间墙 / 回退）

> **时间墙口径**（全部适用）：静态/单测/浏览器批一律经 **F40 唯一入口** `test_reports/_harness/test_entry_adapter.py`；case **≤120s**、whole **≤300s**（>120s ≤300s 需 `--approved-overrun --approval-ref`；>300s 需 `--human-approved`；>5min 另需人类对该轮显式授权）；step **≤30s**、stall **30s**；资源门 `avail ≥6144MB`、本进程 RSS **<1GB**；finally 精确 PID 树清理，不按名/端口模糊杀，不碰 dev / 共享核 4096 / 桥 8770 / 人类 Cherry。live 单案 **≤120s**；多案按片拆分，每片 ≤5min。

| 波次 | 目标 | 前置（含 B7/f34/f24） | 现有证据 | 缺口 | 验收判据 | owner | 回退 |
|---|---|---|---|---|---|---|---|
| **R1 状态真相** | 桥出生 latch / finish 证据门 / 主进程缺席 / 集成统一状态真相 | R0-M13 已闭合（警示放行级）；**不依赖 B7/f34/f24** | `tasks.md:209-224`；`test_reports/f27/r1/**`；Python 50、renderer-browser 36+48+17、renderer 95+1、main 60、typecheck 0/0；3 files/16 独立复跑 | ① 通道 B MDLT 未在 R1 收口（留给 R5）；② restored 早退只消费 registry、不回写块层 DONE→WRITING；③ 11 个 service 测试用 `renderer` project 替代 browser 白名单；④ **CP1 检查点未重签**（2.0.0 口径下需重映射） | A1~A7 / B1 / B4；缺席/超窗 ⇒ `unknown`，不得默认 succeeded；集成测试与状态机投影同口径 | R1-G1 `ses_e96a2c3e5ffe5LLDCgiBxuKqt8`（组 lead）；主线程复核 | 回退 R1 证据；状态源还原到 R0 基线 |
| **R2 终止语义** | 单条 `TerminalRecord` / 零父 prompt / 终止 UI / f34 final | R1；**f34 协同窗口**（R2-4 final）；**B7 稳定门**（仅 live/L2-LIVE 需要，代码与单测不依赖） | `tasks.md:228-245`；`test_reports/f27/r2r3/**`；F3/F4 代码 + 通道 A；R2-1~R2-4 台账 | ① 内核 M2/M3 与 f34 真机 = 当前不可判定；② R2-4 f34 final 未闭环；③ subtree 空 affected 口径（A6）已登记；④ e19 browser 白名单缺口；⑤ **2.0.0 后需重做投影/契约测试映射** | F3/F4：单条 record；`actor/cause/confirmedAt/evidence` 齐备；父 user 增量=0；`parent_interrupted=false`；prompt 调用=0；终态不可逆 | R2-G2 `ses_e966d7e45ffe1sFXqmgGZFo9gR`；R2-4 需 f34 owner + f34 窗口 | 回退 F20 现状（终止已有；留言作废）；撤销新 record 路径 |
| **R3 回合/治理** | `originInputId` 因果原点 / 归档 / 治理聚合 / 截断孤儿 | R1；数据层不依赖 B7；治理终端真机需 **f34 窗口**；live 需 **B7** | `tasks.md:228-245`；`test_reports/f27/r2r3/**`；R3-1/2/3 数据层闭合；生产接线 round-2 已补 | ① R4-5 归档/治理 UI 仍标未闭合；② 全局停止 H1 未统一（另立项）；③ `subtree` 空 affected 口径需随 f39 2.0.0 重述；④ live 未签收 | A10/A11 / B5/B6；同原点归组、跨原点 id 交集=0、`unassigned` 显式、root synthetic continuation 不新建回合；归档旧 turn 保留 | R3-G3 `ses_e966d5bd8ffe3Z9u7ocLyCRH9N`；f27/f34 协同 | 回退数据层；委派区回 F18/F19 现状 |
| **R4 视觉系统** | 整树可视 / 点进 / 入口呼吸 / 标签 / 性能路径 | R2∥R3 的数据/交互输入；离线不依赖 B7/f34；真机/MDLT 需 **B7** | `tasks.md:249-267`；`test_reports/f27/r4/**`；20 files/228、冻结 32/32、R4-8 残余收口；R5 视觉还原/UX 多批 | ① 真机/CDP/MDLT 归 R5；② 卡片 `tools/lastCommand`/终态耗时无承载字段 ⇒ `—`（不编造）；③ 生产 `archiveHistory` 仍缺；④ 18/44 大样本真机未重跑；⑤ `body[data-readonly]` 为归档挂载期全局标记 | F1/F2/F5/F6 的视觉面；V10.3 冻结 32/32 对照；browser DOM 锚点；点击=聚焦+开卡，跳转走真实 `session_id` | R4-G4 `ses_e9626585fffe9aX109LW8dicES`；f27 视觉叶 | 回退 F18 委派列表现状；V10.3 冻结件作唯一对照 |
| **R5 双通道/人类门** | 通道 A + 通道 B（MDLT）+ 对账 + 人类门包 | R4；**B7 稳定门 5/5（严格共享 8770 单窗口）**；**f34 协同窗口**（终止/guard 真机）；**f24 基线**（全局人类活测入口；f27 机器测试可借用既有探针，非硬前置） | `test_reports/f27/w1/{live_r8_20261103,reload_fix_20261103,design_gap_close}/**`；`test_reports/f27/closeout_package.md`；B7 私面 5/5 + 共享 3/5；r9 取证 | ① B7 共享严格 5/5 未满足；② V2a/V2b/V3/V4 未重取；③ 人类 `[V]` 未取；④ CP1–CP4 未重签；⑤ CP5/CP6 未闭合；⑥ F6 V10.3 未重跑；⑦ carry 超界 live 未观测；⑧ R9-1~R9-5（含 R9-4 P0）未闭合；⑨ G1/G2/G3 根因层未闭合 | F1–F6 全满足（V10.3）；通道 A + B 全绿；器械自检 + 红先证两跑；GN-004；C9 证据；人类坐签③ | GL-S5-W1-INFRA / 主线程调度；GN-004；人类 `[V]` | 回退 `r9-fix` 证据；按 `L2_LIVE.md` 现行判据重取；不得回退到第一轮 `observed` |

### 1.1 R1–R5 缺口汇总（本包报告口径）

- **R1**：检查点重签 + 2.0.0 映射；不影响代码正确性，但阻断 CP1。
- **R2**：内核 M2/M3 + f34 真机是唯一硬残余；2.0.0 后契约测试需重跑。
- **R3**：生产接线已补但 live 未签收；归档/治理 UI 与全局停止仍是残余。
- **R4**：视觉已交付；真机/MDLT 与大样本未重跑；数据缺源处坚持诚实空值。
- **R5**：并非「未启动」，而是「已多轮执行、未全绿」；B7/CP-V/CP1–CP4/CP5/CP6 是主阻断。

---

## 二、CP1–CP4「当前不可判定」逐项缺口与补齐路径

> 现行三值来源：`checklist.md:1086-1095` / `spec.md:383-395` / `tasks.md:1001-1012`。**CP1–CP4 = 当前不可判定（= checklist「未闭合」的证据子类）**。CP0 = 已闭合。

| 检查点 | 判据 | 现有证据 | 缺什么 | 怎么补 | 需 live？ | 需人类？ | 需 GN-004？ | owner / 回退 |
|---|---|---|---|---|---|---|---|---|
| **CP1 B1 收口（IS1）** | WP-A、WP-D 达判据 | `test_reports/f27/wp-a/**`、`wp-d/**`（2026-10-17）；R1 状态真相；cluster IPC 1.1.0 已落 | ① 2.0.0 契约下未重签；② WP-D 通道 B（真实终止）未在 CP1 范围内取证；③ GN-004 T2 型检查点审查未调度 | 重跑 WP-A 纯函数 + WP-D hook/main 通道 A（F40）；补一次真实终止 MDLT（offset 实例，B7 稳定后）；GN-004 T2 重签 | **是**（WP-D MDLT） | 否 | **是**（T2） | f27 / GL-S5-W1-INFRA；回退 WP-A/D 证据 |
| **CP2 B2 收口（IS2）** | WP-B、WP-C、WP-E 达判据 | 旧 V4 已闭合（2026-10-22）；V10.3 重开；R4 视觉系统 20/228 + 冻结 32/32；R5 真机视觉 | ① V10.3 三叶 browser 合并重跑未签；② 三叶通道 B（开树/点进/入口呼吸）未逐项机判；③ GN-004 T2 未重签 | F40 跑 `renderer-browser` V-B 合并批（B/C/E）；MDLT：注入委派 → 开树 → 点击聚焦/开卡 → 入口呼吸；GN-004 T2 | **是**（通道 B） | 否 | **是**（T2） | f27 / R4/R5；回退 F18 委派列表 |
| **CP3 B3 收口（IS3）** | WP-F 基准 + 双通道全绿 | 旧 V4 C1-strict 通过（N=2000 11.489ms / N=5000 28.184ms；Panel N=1001 16.10/16.40ms）；V10.3 未重跑 | ① V10.3 标签/动效/全屏/大 N 基准未重跑；② 全链 MDLT 未重跑；③ 器械自检 + 红先证两跑未随 V10.3 重出 | F40 跑 V10.3 基准（大 N、标签、Panel 全路径）；MDLT 全链（多委派 → 开树 → 聚焦/开卡 → 真实跳转 → 终止回执）；GN-004 | **是**（基准 + MDLT） | 仅当改阈值时（C1-strict 已由人类裁，默认不再裁） | **是** | f27 / WP-F；回退 `F6_DECISION.md` 旧口径并重开基准 |
| **CP4 GN-004 T1 通过** | 无 HARD / SOFT_BLOCK（主线程拉起） | 旧 V4 T1 = 警示放行；2026-11-03 收口 GN-004 `ses_e5e5de775ffeUS6PZTbnwJ1Dsk` = 警示放行（但审查对象是收口包，**不等价于 CP4 重签**） | V10.3 四锚/执行面的 CP4 检查点重签未做 | 以当前四锚 + closeout 证据重新拉起 GN-004，明确 scope = CP4；若人类/上级明确认可 `ses_e5e5…` 作为 CP4 等效审查，需书面登记等效性 | 否 | 否（除非等效性需人类裁） | **是** | 主线程 / f27；回退旧 T1 记录 |

**结论**：CP1–CP4 不是「重新实现」，而是**证据重签**问题；其中 CP1/CP2/CP3 各含至少一项通道 B（live），CP4 只需独立审查。**四者全部重签前，CP5 不得启动坐签。**

---

## 三、CP5 / CP6 收口顺序、依赖、与 C9 / CP6b 的关系

### 3.1 推荐收口顺序

```text
R1–R5 执行证据
  → CP1–CP4 检查点重签（CP4 = GN-004）
  → CP-V-Design（离线；GN-004）
  → B7 稳定门（严格共享 8770 单窗口 5/5；或人类选项 A 等效接受）
  → r9 轮 live 重取 V2a/V2b/V3/V4
  → CP-V-Value（GN-004 按需 + 人类 [V]）
  → C9 证据成形（f27 集群树 + 跟手 + 终止）
  → CP5 人类坐签③（f27 + f28）
  → CP6 交付前 T3 + 人类终审（S5 全局）
  → CP6b 处置登记 / 人类豁免（F37-SYS 软门）
```

### 3.2 依赖与边界

| 边 | 类型 | 依据 |
|---|---|---|
| CP1–CP4 → CP5 | **证据前置（非严格代码依赖）** | 坐签③要求 F1–F6（V10.3）与检查点证据齐备；CP1–CP4 未重签时不得坐签 |
| CP-V-Design → CP5 | **信息供给**（不构成严格依赖） | Design 产出 F1/F5 候选与设计材料；Value 的前置是 B7 + live，不是 Design 闭合 |
| B7 → CP-V-Value | **严格依赖（门禁）** | `f37 spec.md:169` 五项同时通过才允许恢复 L2-LIVE；SI 私面不替代共享单窗口验收 |
| CP-V-Value → CP5 | **严格依赖** | 坐签③ = 体验终审，须人类 `[V]` + 真实 live |
| CP5 → CP6 | **严格依赖** | CP6 需 C9 证据与人类终审前置 |
| CP6 ↔ CP6b | **登记关系，非 f27 子门** | CP6b = F37-SYS 软门（W3 第一项，f24-β/T3 前）；CP6 要求其**处置已登记**或人类显式豁免；CP6b 红/不可判 ⇒ C7/C8 登记残余，不压 V6 |
| C9 ↔ f27 | **criterion ↔ evidence** | C9 = S5「集群树整树/点进/终止/跟手」判据；f27 的活测 + 性能证据是 C9 的承载；CP5 把 C9 推入人类体验签收 |

### 3.3 CP5 / CP6 的「不宣称」纪律

- **CP5 不是 CP-V-Value 的同义词**：CP-V-Value 是价值/体验门；CP5 是 f27+f28 的人类坐签③。CP-V-Value 未过时，CP5 不得启动。
- **CP6 不是 f27 支线 CP6**：f27 只提供 C9 证据；CP6 是 S5 全局交付门（C1–C12 + C2b + C8 + CP6b 处置 + f34/f36 三值）。
- **CP6b 不是 f27 的交付门**：它是 F37-SYS 软门；f27 只需在 CP6 材料中引用其处置状态。

---

## 四、契约投影 / CHANGELOG / 节点动作（只读静态盘点，不写 `public/`）

### 4.1 公共契约现状（真相源 = `public/schema/subagent/`）

| 文件 | 当前版本 | 关键变化 / 影响 | 状态 |
|---|---|---|---|
| `subagent_cluster_actions.schema.json` | **2.0.0（MAJOR，2026-11-06）** | f39 V1：`TerminalRecord` 增 run 级字段（`targetRunId? / targetTurnId / targetTurnSource / affectedRuns[] / kernelOnlySessionIds[] / cascade[]`）；`TerminalCause` 不增 cascade/hung；`scope=node` 产品退役（legacy 兼容）；`ClusterTerminateResult.record` oneOf `TerminalRecord | RootTerminalRecord` | **已落**（s0601 `f39-v1-cluster-actions-2.0.0-20261105`；人类 2026-11-05 批准） |
| `root_terminal_record.schema.json` | **2.0.0（MAJOR，2026-11-06）** | root 记录 `actor=guard|human`、`state=cancelled|failed`、独立 `RootTerminalCause`；增 run 级字段 | **已落** |
| `subagent_state.schema.json` | **1.2.0（MINOR）** | run incarnation + 可选只读 `nodeActivity` / `runIncarnation`；9 态 / 12 转移 / `isRunning` 不变 | **已落** |
| `subagent_tree.schema.json` | **1.0.0** | 结构零改动；仅文档/投影口径补注 | **不变** |
| `CHANGELOG.md` | 2026-11-06 条目 | 版本四要素、兼容性、回滚证据齐备（`test_reports/f39/geass_landing_20261105/**`） | **已登记** |

> **纪律**：f27 **不写** `public/schema/**` 与 CHANGELOG；后续任何契约变更必须走 s0601。f27 只做**消费侧投影登记**。

### 4.2 f27 侧投影现状（静态只读观察，不作为闭合声明）

| 文件 | 观察到的 2.0.0 投影 | 风险 |
|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTreeActions.ts` | `TerminalRecordLike` / run 级字段；`scope=node → subtree` 归一；`affectedRuns` 优先、`affected` session 投影兼容；`targetRunId` options | 注释仍多写 1.2.0；f27 锚点未登记 2.0.0 |
| `modules/模块12_集群树可视化/src/view/types.ts` | `TerminalRecordLike` / `runAffect*` / `TerminalRecordRunFields`；`ClusterTerminateResult.record` 放宽 | 注释仍写 1.2.0；结构副本需持续与 public 对齐 |
| `modules/模块12_集群树可视化/src/view/NodeActionPanel.tsx` | 单按钮；产品路径恒 `subtree`；`targetRunId` 来自 `subtreeActivity`；`scope=node` 不再作为产品选项 | 旧测试仍断言 `scope=node`（f39 W3 §四残余） |
| `modules/模块12_集群树可视化/src/view/TerminationModal.tsx` | 单弹层 `[data-terminate-entry]`；`subtreeActive` 门；全静默禁用；「及其下级」文案 | 与 f27 spec F3 旧「3 预设 + node/subtree」措辞冲突 |
| `modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx` | affected 含 target 语义；`affectedRuns` 按 `(sessionId,runId)` 去重；`data-receipt-affected-*` 锚点 | 需 CP1–CP4 重签时同步消费侧断言 |
| `modules/模块12_集群树可视化/src/view/ClusterTreeTrigger.tsx` | `clusterSubtreeActivity` / usage 实例 / run-state 投影 | f39 W6 WP9-F27 的锚点/ERRATA 仍待 f27 owner 登记 |

**已存在的支持证据（只引用，不代签）**：`test_reports/f39/w3/finish_20261105/SUMMARY.md`（单按钮 / activity 门 / affected 含 target；组件面绿）；`test_reports/f39/w7/live_20261105/SUMMARY.md`（T2/T4/T5/T6/T13 等）；`test_reports/f39/w7/fix_20261106/runstate_20261107/FIX_RUNSTATE_SUMMARY.md`（T10/T11/T13 root 修复；经 F40）；`current-note.md` 2026-11-07 块（T10/T11/T13(B/root)/LIVE-1/2/3 经适配器 PASS）。

### 4.3 待办 / 风险（本叶不越界）

| # | 待办 | owner / 授权 | 说明 |
|---|---|---|---|
| K1 | f27 四锚 append **F3/V10.3 ERRATA** + **run/turn ERRATA**（terminalFacts = sessionId 键 + runId 门；usage 实例；旧 turn 保留；nodeActivity） | f27 owner / 主线程（f39 M2/M6） | 未登记前，f27 spec F3 与 2.0.0 单按钮/subtree 形态不一致 |
| K2 | 旧测试期望更新（`useClusterTreeActions.test.tsx` 的 `scope=node`；`R2TerminateAction.r2.test.tsx` 旧 record fixture / affected 口径） | f27 owner + 主线程授权 | f39 W3 §四已列为残留；未更新前 cherry 定向测试会红 |
| K3 | `typecheck:web/node` 重跑（含 1536MB 例外审批） | 主线程 / f27 | f39 runstate 记录：cherry renderer-browser / tsgo 曾 `BLOCKED(resource)`；1536 已获批但未复跑 |
| K4 | CP1–CP4 证据映射表按 2.0.0 重写 | f27 / GN-004 | 旧 F3 字段与新 record 字段不可混用 |
| K5 | 节点动作语义单一化：产品只保留「终止该节点及仍在运行的下级」，`node` 仅 legacy | f27 owner | 不得在 UI 恢复 node/subtree 选择 |
| K6 | legacy `cluster-send-parent-message` 仍保留在 schema（2.0.0 未删除）；确认产品路径零调用 | f27 / 主线程 | 与 I6「零父 user message」一致；删除需未来 s0601 |

---

## 五、B7 桥稳定门（当前证据 / 最短通过路径 / 协同窗口 / TK-6）

### 5.1 判据（`f37-b7-reconcile-overhaul/spec.md:169`）

B7 五项同时满足才允许 R9 恢复 L2-LIVE：① 单趟 <2s；② 第二趟 append=0；③ 一次受控 eureka 回合 CPU 峰值 <30% 且 5 分钟内回落；④ 0 客户端 CPU <1%；⑤ healthz 200。**SI 私面证据不能替代共享 8770 单窗口验收。**

### 5.2 当前证据（2026-11-04，`test_reports/f37/b7/run_20261104/**`）

| 项 | 共享 8770 单窗口 | 私面隔离窗口 | 组合 |
|---|---|---|---|
| B7-1 单趟 <2000ms | **已闭合**（89/44/72/48ms） | **已闭合**（45/35ms 暖；冷启 471ms） | **已闭合** |
| B7-2 append=0 | **已闭合**（44ms, emitted=0, ledgerDelta=0） | **已闭合**（42/35ms, emitted=0） | **已闭合** |
| B7-3 CPU 峰值 <30% 且回落 | **当前不可判定**（bridge 1s 31.2%，比 20.3% idle 高 10.9pp；归属 2 被动客户端） | **已闭合**（1s 3.12/6.24%；instant 7.8/15.6%；quiet 0.6/0.7） | **已闭合（私面）** |
| B7-4 0 客户端 CPU <1% | **当前不可判定**（`sseClientBusy=2`；bridge idle 20.3%） | **已闭合**（0 客户端；15s 0.5%/0.3%） | **已闭合（私面）** |
| B7-5 healthz 200 | **已闭合**（8/8，p99 24.841ms） | **已闭合**（8/8，p99 18.191ms） | **已闭合** |

**当前结论**：技术面 **5/5 有真实绿样本**；**共享 8770 严格单窗口 = 3/5 + B7-3/B7-4 当前不可判定**；f27 CP-V-Value 前置按严格口径 **未满足**。闸门包 = `test_reports/f37/b7/run_20261104/GATE_PACKAGE.json`（A/B/C）。

**证据时效 / caveat**：
- 共享窗口存在 **2 个被动 SSE 客户端**（offset-30 dev + 代理），bridge idle 20.3% → B7-3/B7-4 前置不成立，**判当前不可判定，不判产品红**。
- `README.md §四` 明示：共享桥 8770 的 PID 启动早于 `u0_http_bridge.py` 运行期修改，**不是当前源码 head**；共享结果按运行态与 build caveat 解读。若严格按当前源码验收，需共享面重启（TK-6，另需协同 + 人类），**不是本包可执行项**。
- f37-b7 已于 2026-10-30 冻结为 predecessor；该证据是最近一次有效 B7 五项样本，**此后未复跑**。

### 5.3 最短通过路径

**路径 B（严格口径，推荐给「不接受等效」的场景）**：
1. 按 `cross-branch-coordination` 发协同通告，对象 = offset-30 dev / 代理被动 SSE 客户端 owner；取得 **0 客户端共享 8770 窗口**的 ack 与避让时间。
2. 冻结共享面（4096/8770 只读 attach，不重启/不替换）；登记窗口 owner。
3. 经 **F40** 跑 `probe_b7_five.py` 共享单窗口（单 run 17–73s；whole ≤300s），取得 5/5；保留 `runs/`、`selftest/redgreen.json`、器械自检。
4. 回填 `f27_cp_v_value_prereq.json` / checklist；B7 前置判满足后才能启动 V2a/V2b/V3/V4。
- 关键风险：共享桥源码漂移（见上）；若必须重启共享桥，需 **TK-6 协同 + 人类**，不在本路径默认范围。

**路径 A（人类等效接受，最快）**：
- 人类书面接受「共享 B7-1/2/5 + 私面 B7-3/4」组合证据为 CP-V-Value 前置满足（`GATE_PACKAGE.json` 选项 A）。
- 无新增 live；但这是**人类价值/验收裁决**，必须留痕，不能由执行者自判。
- 风险：严格「共享单窗口 5/5」判据被等效豁免；若后续要求重跑，仍需路径 B。

**路径 C（保守）**：维持前置未满足，f27 只做只读窗口；不推荐，会无谓阻塞 CP-V-Value。

**建议**：若人类接受等效 → 选 A（成本最低）；若要求严格机器证据 → 选 B（一个协同窗口，≤5min 测试 + 协调）。**不得把私面 5/5 直接写成共享 5/5。**

### 5.4 TK-6 边界（`AGENTS.md §4.15` / s5 topology）

- **TK-6 = 共享核 4096 / 桥 8770：只读 attach，不重启/不替换/不停止。**
- 需要清场/暂停被动客户端时，必须走 `cross-branch-coordination`：落协同锚点 → 逐级请示 → 涉争面冻结 → 取各支线 ack + 避让窗口；**不得按进程名/端口模糊杀**。
- 清理只按**自己启动的 PID 树**；不触碰他路 dev、共享核/桥、人类 Cherry 23333。
- 共享面重启/替换 = 影响全部支线，必须协同 + 人类；本叶**未执行任何共享面动作**。

---

## 六、待人类 / 待 GN-004 / 待各 owner

### 6.1 待人类

1. **B7 前置口径**：选 A（等效接受组合证据）/ B（协同 0 客户端窗口后复跑 shared）/ C（维持未满足）。
2. **f34**：N6 / N7 / N13 一并裁决（建议 N6=1a、N7 转 f27、N13 以终止记录为准）+ T3-5 node-scope 归属 + root-auto 真实 provider 或接受受控边界 + final `[V]`（`f34/ledger/s_b2_package.md`）。
3. **f24 基线**：`f24-golden-baseline` v4 GN-004 T1-R4 = 阻断（HARD-5），GB1 未开启；需处置或人类接受残余（全局人类活测入口前置）。
4. **CP-V-Value**：F1 标签预算 / F5 呼吸阈值候选选择（人类 `[V]`，不可代签）。
5. **CP5 坐签③**：CP-V-Value 通过后，f27+f28 体验终审。
6. **CP6**：S5 全局交付前 T3 + 人类终审；CP6b 处置/豁免。
7. **f39 / f27 锚点漂移**：f27 四锚 2.0.0 / run-turn ERRATA 的 owner 授权；f39 W1–W7 状态回改授权。

### 6.2 待 GN-004

- CP1 / CP2 / CP3 / CP4 检查点重签（CP4 = T1；CP1/2/3 = T2 型）。
- CP-V-Design 复审（`ses_e68d29ee2ffeYjgQ09LCcxAcMD` 阻断在案；后续 r3/r3b/r4/r4b/r6/r7/r8 多轮结论需在 CP-V-Design 新证据下重审）。
- CP6 交付前 T3（S5 全局）。

### 6.3 待各 owner

- **f27 owner**：K1（F3/V10.3 + run/turn ERRATA）、K2（旧测试）、K4（CP1–CP4 映射）、K5（单按钮语义）。
- **f34 owner**：CP-f34-2 的 T1/T8 同版本重跑、root-auto 真实 provider、N6/N7/N13。
- **f37 / B7 owner**：B7 共享单窗口复跑或等效证据处置；共享桥源码漂移说明。
- **f24 owner**：GB1 / v4 T1-R4 处置。
- **f39 owner**：W1–W7 四锚状态与 f27/f34 ERRATA 回改；V5 令牌。

---

## 七、时间墙与资源门（本包执行事实）

| 项 | 值 |
|---|---|
| 叶类型 | 静态读取 / 证据整理 / 写锚点；**未跑 live、未启 dev、未启停共享核/桥、未改产品码、未写 `public/**` / `current-note.md` / rules / 根 AGENTS** |
| 唯一入口 | 本包未执行测试；未来任何测试必须经 `test_reports/_harness/test_entry_adapter.py` |
| 单命令 | 只读读取；一次全仓 TK-6 文本检索触及工具 120s 超时（**无副作用、未 spawn、未碰共享面**），改为定向检索完成 |
| 资源 | 本叶结束采样 `FreePhysicalMemory ≈ 10856MB`（≥6144MB）；未新增重进程 |
| 写面 | 仅 `.trae/specs/f27-agent-cluster-tree/ledger/s_b5_package.md` + `note.md` append |
| 回退 | 删除本文件 / 还原 note append 段；无产品 / 契约 / 共享面副作用 |
| 闭合声明 | **无**；f27 仍**未闭合、不可终签** |

---

## 三段交接（rules-5）

### (1) 工程过程

1. 逐份读 f27 四锚全文（spec 473 / topology 731 / tasks 1128 / checklist 1218）+ note 全文（748）。
2. 读 `branch_gap_audit.md` f27 段 + §3.2、f27 `ledger/**`、`test_reports/f27/**` 关键证据、f34 `s_b2_package.md`、`AGENTS §4.15`。
3. 只读核对 public 契约 2.0.0 / CHANGELOG / f27 投影代码 / f39 可核证据 / B7 证据包 / TK-6。
4. 整理 R1–R5、CP1–CP4、CP5/CP6、契约投影、B7 最短路径与待裁项。
5. 产出本包 + append note；不宣称 C9 / f27 闭合。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| 本包（静态证据 / 方案） | **已完成（本叶）** |
| R1 | **执行交付；CP1 未重签 → 未闭合** |
| R2 | **代码 + 通道 A 交付；内核/f34 真机残余 → 当前不可判定** |
| R3 | **数据层闭合；生产 live 未签收 → 未闭合** |
| R4 | **视觉系统交付；真机/大样本残余 → 未闭合** |
| R5 | **多轮 live 执行；双通道未全绿 / 人类门未过 → 未闭合** |
| CP1 / CP2 / CP3 / CP4 | **当前不可判定（证据重签问题）** |
| CP-V-Design | **未闭合**（以 checklist 现行口径为准；本包不代裁） |
| CP-V-Value | **未闭合（B7 前置未满足）** |
| CP5 / CP6 | **未闭合** |
| B7 共享严格 5/5 | **未满足**（私面 5/5 已证） |
| 契约投影 2.0.0 | **public 已落；f27 锚点未登记 → 锚点漂移风险** |
| C9 / f27 | **未闭合、不可终签** |

### (3) 最终结果 / 接续入口

- **关键结论**：f27 不是「R1–R5 未启动」，而是「R1–R5 已多轮执行、收口证据未重签 + B7/CP-V/CP5/CP6 未过」；最短收口链 = **CP1–CP4 重签 → CP-V-Design → B7 → CP-V-Value（live + 人类）→ C9 → CP5 → CP6**。
- **最短 B7 路径**：人类选 A（等效组合证据）最快；严格口径选 B（协同 0 客户端共享窗口，F40 复跑 shared 5/5）。
- **接续入口（按序）**：
  1. 人类裁 B7 A/B/C + f34 N6/N7/N13/T3-5/root-auto + f24 v4 T1-R4 处置。
  2. f27 owner 回填 F3/V10.3 + run/turn ERRATA + 2.0.0 投影登记（K1），更新旧测试（K2）。
  3. GN-004 重签 CP1–CP4；CP-V-Design 复审。
  4. B7 通过后跑 r9 V2a/V2b/V3/V4；再走 CP-V-Value / CP5 / CP6。
- **不得**：以本包宣称 f27 闭合、C9 通过、CP5/CP6 通过；不得把私面 B7 5/5 写成共享 5/5；不得在未登记 2.0.0 ERRATA 前宣称 F3 口径已闭合。

---

*S-B5（f27 收口准备叶）| 2026-11-07 | 不自报 task_id（由拉起方捕获登记）| 未跑 live / 未改产品码 / 未碰共享面*
