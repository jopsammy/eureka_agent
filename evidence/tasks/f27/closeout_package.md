# f27 支线收口准备包（S5 W1 · 2026-11-03）

> **性质**：收口**准备**与三值对账，**不是闭合声明**。本叶只读证据/文档，未起 dev、未碰共享核/桥、未改 public/cherry、未 git 提交。
> **输入**：`.trae/specs/f27-agent-cluster-tree/{spec,topology,tasks,checklist,note}.md`；`test_reports/f27/w1/{live_r8_20261103,reload_fix_20261103,design_gap_close}`；`current-note.md` 最新 f27 段。
> **GN-004 复审**：`ses_e5e5de775ffeUS6PZTbnwJ1Dsk` = **警示放行（CAUTION-PASS）**，无 `[SOFT_BLOCK]`；本版已按最小修正清单 1–12 落地（见 §五）。
> **结论先行**：**CP-V-Design = 条件性可闭合（尚未闭合；材料层已出证，待 Gate D 口径确认 + GN-004 落账 + ①′ 处置）；CP-V-Value = 前置被 f37/B7 外部阻断；f27 支线整体不可闭合，不可呈人类终签。**

---

## 一、证据清单（本次实际读取，可独立复算）

| # | 证据 | 关键值 |
|---|---|---|
| E1 | `test_reports/f27/w1/live_r8_20261103/case_summary_swap.json` | r5：ghost 5 帧 / coexist 0 / hole_frames 0 / hole_ms 8.2 / same-frame / gapFrames 1 / 替换 commit 同批 `added=5 removed=1` / empty_commits 0；**`all_ok=false`（仅辅助项 `gap_ms_present_le_16_7=false`，`gapMs=45.7`）** |
| E2 | 同上 `case_summary_phase.json` | t1/t2：`idle→preparing→working→idle`；panel=chip 0 mismatch（335/343）；`assistantText` 证据；**`all_ok=false`（`no_phase_regression=false`，因 `working→idle` 被计为 regression）** |
| E3 | 同上 `case_summary_reload.json` | r8 旧态：post `working` 11 帧 / 983.6ms；`working_holds_ge_1000ms=false`（r8 判红来源） |
| E4 | 同上 `reload_kernel_alignment.json` | working 窗口起点晚于核 assistant `completed` **+5401.4ms** |
| E5 | 同上 `RED_FIRST.json` | 54 判据两跑：52 产品成立 + **2 产品红（均在 reload）** + 判据缺陷 0 |
| E6 | `test_reports/f27/w1/reload_fix_20261103/case_summary_reload_fix_a.json` | a：12s 557 帧全 idle；`working=0 / fake=0`；loading 14 帧**全落 idle**；核 `sid_busy=false`；`all_ok=true` |
| E7 | 同上 `RED_FIRST_CROSS_VERSION.json` | 修前 11 帧/983.6ms vs 修后 0/0；RED/GREEN 两跑成立 |
| E8 | 同上 `case_summary_swap.json`（r9-fix 回归） | fix1/fix3：`coexist=0 / hole_frames=0 / empty_commits=0 / 同批替换 / same-frame`；**`hole_ms=50.1 / 16.8`**；**`all_ok=false`（`hole_ms_le_16_7=false` + `gap_ms_present_le_16_7=false`，`gapMs=60.9`）** |
| E9 | 同上 `case_summary_phase.json`（r9-fix 回归） | t1/t2 `idle→preparing→working→idle`；panel=chip 0 mismatch（446/531）；`regressions=[] / all_ok=true` |
| E10 | `test_reports/f27/w1/design_gap_close/r8/replay_r8.log` | 生产 planner 回放：`firstGhost=420 / firstReal=427 / holeFrames=0 / coexistFrames=0 / gapMs=8.4 / gapFrames=1` |
| E11 | `test_reports/f27/w1/design_gap_close/r8/GREEN_run.log` | 6 files / 55 tests passed；`R8-carry` / `R8-replacement` 自检成立 |
| E12 | `test_reports/f27/w1/design_gap_close/SUP_R9_DISPOSITION.md` | §十（2026-11-03）：SUP-R9-01/05 推进为**正式生效**；02 作废；03/04/06/07/08 生效 ⇒ 7 生效 / 1 作废 |
| E13 | `test_reports/f27/w1/live/SUMMARY.md` + checklist 2026-11-03 运行态取证 | ① 呼吸 1408/1408；② chip 不呼吸；③ reduced-motion；④ S2-C15 首两帧 opacity 0.6/0.6 —— 四案绿；**case③ 主 run 截图被辅助 outage run 同名覆盖（`checklist.md:652`），结论基于 computed，截图自检不成立** |
| E14 | `public/schema/subagent/subagent_cluster_actions.schema.json` + `CHANGELOG.md` | cluster IPC 契约已落 **1.1.0**（2026-10-23，M13 TerminalRecord；15937B / md5 `59d118f…`） |
| E15 | `test_reports/f27/w1/CPV_SPLIT_MATERIALS.md §四/§五` | F1 标签预算候选（2–4 项，带数值）+ F5 呼吸阈值候选（2–4 项，带数值）+ 代码现值对账 |
| E16 | `test_reports/f27/w1/design_gap_close/MACHINE_JUDGEABLE.md` | 11/11 样例判据形态可机判；运行态由 E1/E2/E6/E9 补 |
| E17 | `test_reports/f27/w1/design_gap_close/DISCRIMINATOR_MAP.md` + `CP_V_SAMPLES_V2.json` | 判别式改写 11/11；未实现依赖 30→0 |
| E18 | `modules/模块12_集群树可视化/src/view/CubeNode.tsx:217,284` | `rootPreparing = root === true && rootPhase === 'preparing'`；锚仅在此条件下输出 ⇒ ①′「仅根」源码强证据 |

> **口径说明（不得静默当作绿）**：E1/E8 的 `all_ok=false` 来自辅助项 `gapMs`（commit 跨度，非空窗）/ `hole_ms`（相邻 rAF 派生，负载敏感）；E2 的 `all_ok=false` 来自 `working→idle` 被计为 regression（回合结束，非回退）。主判据（`coexist=0 / hole_frames=0 / empty_commits=0 / 同批替换 / same-frame`）均绿。**Gate D 未由人类确认前，不将辅助项改绿。**

---

## 二、三值总表

### 2.0 术语对齐

> checklist §四 对 CP1~CP4 使用「未闭合（过渡/未重跑）」；本包使用「**当前不可判定**」= 其**证据子类**（不是两套口径）：已有旧 V4 闭合记录，但 V10.3 重跑/检查点重签缺失，故既不能记「已闭合」，也不宜记「产品红」。

### 2.1 检查点级

| # | 检查点 | 三值 | 依据 / 缺口 |
|---|---|---|---|
| CP0 | 契约冻结门 + 四锚齐备 | **已闭合** | 2026-10-17 四锚落盘；C1/C3 落 WP-A/WP-D，C2 落 topology §6.1 |
| CP1 | B1 收口（IS1：WP-A、WP-D 达判据） | **当前不可判定** | checklist 行停留在 2026-10-17「s0601 上交中」；但 cluster IPC 契约已于 2026-10-20 落 1.0.0、2026-10-23 升 1.1.0（E14）⇒ **设计遗留已实落，缺 GN-004 T2 型检查点审查记录**。不得据「契约已落盘」自宣 CP1 闭合 |
| CP2 | B2 收口（IS2：WP-B/C/E） | **当前不可判定** | 旧 V4 已闭合（2026-10-22）；V10.3 重跑证据散在 R1~R7（`test_reports/f27/r{1,2r3,4,5,7}/`），**检查点表未重签** |
| CP3 | B3 收口（IS3：WP-F 基准 + 双通道） | **当前不可判定** | 旧 V4 F6 C1-strict 绿；V10.3 未在检查点表重签；R7 有 build/bench 证据但未汇总为 CP3 记录；**F6 V10.3 性能重跑未完成** |
| CP4 | GN-004 T1 通过 | **当前不可判定** | 旧 V4 = 警示放行；V10.3 未重跑 T1；R7 GN-004 = 警示放行（`ses_e8cadae87ffeQx1TpLy6AGmDOb`）但非 T1 全量 |
| CP-V-Design | 设计合规门 | **条件性可闭合（未闭合）** | 材料层 + ①②③ + GN-004 复审已齐（见 2.2）；**待 Gate D 口径确认 + GN-004 落账 + ①′ 处置**；G1/G2 不在本门闭合面 |
| CP-V-Value | 价值/体验门 `[V]` | **未闭合（前置未满足）** | B7 稳定门 **0/5**（f37 外部）；V2a/V2b/V3/V4 live 未执行；人类 `[V]` 未取得 |
| CP5 | 人类坐签③（f27+f28） | **未闭合** | 以 CP-V-Value 为门；F1–F6 V10.3 未重签 + 人类未批准 |
| CP6 | 交付前 T3 + 人类终审 | **未闭合** | 前置 CP5 未闭合 |

### 2.2 CP-V-Design 闭合条件（含材料层）

| # | 条件 | 三值 | 证据 |
|---|---|---|---|
| 材料层 | 设计材料可机判 + F1 标签预算 / F5 呼吸阈值各 2–4 个带数值候选并与代码现值对账 | **已出证** | E15（`CPV_SPLIT_MATERIALS.md §四/§五`）+ E16（11/11 可机判） |
| ① | 锚点实现 **或** 判别式改写 | **已闭合** | E17；未实现依赖 30→0；未实现三锚按 SUP-R9-07 收敛版作废 |
| ② | 帧级判据改写 + 红先证 | **已闭合（离线；live 主判据绿，辅助项 hole_ms/gapMs 未达阈值、已登记 Gate D）** | 离线 40/19/21 + 6 files/55；live E1/E2/E6/E9/E10 |
| ③ | SUP-R9-01~08 正式生效或作废 | **已闭合（7 生效 / 1 作废）** | E12 §十 + E13 |
| 附加 | GN-004 终审 | **警示放行（本轮）** | `ses_e5e5de775ffeUS6PZTbnwJ1Dsk`；结论须落账四锚审查记录区（§五） |
| ①′ | 「锚仅挂根」子项 | **已补源码强证据（弱口径保留）** | E18：`root === true` 结构门；非根共存未在 live 行使（不夸大） |

### 2.3 行为/证据项（live 面）

| 项 | 三值 | 证据 | 备注 |
|---|---|---|---|
| 同帧替换（ghost→real） | **已闭合（主判据）** | E1/E8/E10：`coexist=0 / hole_frames=0 / empty_commits=0 / 替换 commit 同批 / same-frame` | 辅助项见 §一注 + Gate D |
| 根相位单调 + 单源 | **已闭合** | E9：`regressions=[] / all_ok=true / 0 mismatch`；E2：panel=chip 0 mismatch | **E2 `all_ok=false` 脚注**：`working→idle` 被计为 regression 的口径 artifact；现行判据见 E9 |
| reload 假 working（R-1/R-2/R-3 现行判据） | **已闭合** | E6/E7：12s `working=0 / fake=0`；loading 帧全落 idle；跨版本红先证 | 判据已于 2026-11-03 人类裁决收窄 |
| reload 中断在飞回合 | **已闭合（预期行为，非红）** | E6：核 `session/status={}`、b 跑尾 assistant `MessageAbortedError` | R-2 |
| 根立方体 preparing 呼吸（SUP-R9-01） | **已闭合** | E13 ①：1408/1408 帧命中；computed 3.2s；`fill-opacity 0.896↔1` | ①′ 见 2.2；case③ 截图脚注见 §一注 |
| chip preparing 不呼吸 | **已闭合** | E13 ②：1408 帧 attr 恒 false；委派回合 591 帧同 false | — |
| reduced-motion 全停 | **已闭合** | E13 ③：animationName none → 复位，带正对照 | case③ 截图脚注见 §一注 |
| S2-C15 真实节点淡入 | **已闭合（前两帧判据）** | E13 ④：首两帧 opacity 0.6/0.6；ramp 至 1.0 | 判据取下界（采样帧） |
| 「锚仅挂根」非根共存 | **弱绿（观察项）** | E18 源码强证据；live 非根共存未行使 | 不阻断；如需可另补场景 |

### 2.4 明确未闭合 / 不可判定项（不得算作已闭合）

| # | 项 | 归属 | 三值 | 去向 |
|---|---|---|---|---|
| 1 | `messageThunk.ts:1979` 历史加载 / 回合 loading 拆分 | **G1（f27 写面外）** | **未闭合** | 闸门包 A |
| 2 | `useClusterRootTurnActive.ts:37-38` 回合语义收紧 | **G2（f27 写面外）** | **未闭合** | 同 G1 |
| 3 | 同一 topic 已有消息时二次快照重拉短 working | **G3（观察项）** | **未闭合** | G1 根治 |
| 4 | B7 桥稳定门五项 | **f37 持有 / CP-V-Value 前置** | **未闭合（0/5）** | 跨支线协同；SI 不可替代 |
| 5 | r9 轮 V2a/V2b/V3/V4 | **CP-V-Value** | **未执行** | B7 恢复 L2-LIVE 后重取 |
| 6 | F1 标签预算 / F5 呼吸阈值 | **CP-V-Value** | **未裁** | 人类 `[V]`（AskUserQuestion） |
| 7 | **R9-1~R9-5（含 R9-4 治理族终止崩溃 P0）** | **f27 R9** | **未闭合** | 见 `checklist.md:192-200` / `tasks.md:470-484` |
| 8 | **F6 V10.3 性能重跑** | **CP3 / WP-F** | **未完成** | 旧 V4 绿不作 V10.3 依据 |
| 9 | **2 个 cherry 测试** `R2C1DetailSafe.r2c1` / `R5LabelHoverAudit.r2d` | **回归面** | **当前不可判定** | 未登记 renderer-browser include（`checklist.md:583`） |
| 10 | **carry 超界（real >1s 未到）** | **CP-V-Design 辅助路径** | **当前不可判定** | 有界 fail-closed，live 未观测（`checklist.md:996`） |
| 11 | ①′ 弱口径（非根共存） | **CP-V-Design 观察项** | **弱绿** | E18 源码强证据；不阻断 |
| 12 | CP1~CP4 检查点重签 | **f27 收口** | **当前不可判定** | 主线程/上级 + GN-004 T2/T3 |
| 13 | CP5 / CP6 | **f27 收口** | **未闭合** | 人类坐签 / 交付前 T3 |

---

## 三、收口判定

| 问题 | 结论 |
|---|---|
| CP-V-Design 是否可闭合？ | **条件性可闭合**（GN-004 警示放行）。严格条件：Gate D 口径确认 + GN-004 结论落账 + ①′ 处置 + 材料层出证（已在本包补齐）。**本叶不自宣闭合。** **G1/G2/G3 不在 CP-V-Design 闭合面内**，只阻断支线整体/交付终签 |
| CP-V-Value 是否可闭合？ | **不可**。三项前置全部由外部持有：B7（f37）、V2a/V2b/V3/V4（依赖 B7）、人类 `[V]` |
| f27 支线是否可收口？ | **不可**。CP-V-Value + CP1~CP4 重签 + CP5/CP6 + R9-1~R9-5 + F6 V10.3 均未闭合 |
| 是否可呈人类终签（f27）？ | **不可**。可呈事项仅限：CP-V-Design 复审结论、闸门包选择题、CP-V-Value 前置状态、明确的「f27 未闭合」结论 |

---

## 四、闸门包（需人类/上级裁决，本叶不代裁）

### A. G1 / G2 / G3 根因层授权

- **现状**：f27 层修复（`deriveGeneratingForPhase` 收紧）已使行为判据转绿；根因 `messageThunk.ts:1979`（历史拉取无条件 `setTopicLoading(true)`）仍混用「历史加载」与「回合在飞」。G2 `useClusterRootTurnActive.ts:37-38` 同源；G3 = 同 topic 二次快照重拉短 working。
- **选项**：
  - **A**：授权最小 cherry 改动（`messageThunk.ts` + `useClusterRootTurnActive.ts`）→ 另批实施 + 红先证 + 全量回归；
  - **B**：维持 f27 层修复，正式接受「根因未拆」为已知残余；
  - **C**：暂缓，保留现状与闸门登记。
- **影响面**：`loadingByTopic` 另有 `canAbort` / `AgentWorkingIndicator` / `BackupService` 等消费方，A 需全量回归。

### B. CP-V-Value 前置（外部阻断）

- **B7 稳定门五项**（`current-note.md:50` 裁决 6）：单趟 <2s / 第二趟 append=0 / 完整 eureka 回合 CPU 峰值 <30% 且 5min 内回落 / 0 客户端 CPU<1% / healthz 200。当前 **0/5**；`f37/spec.md:69` 明示五项不足以证明、SI 私面不可替代共享 8770 单窗口；`f37/checklist.md:179` 记 B7 未闭合。
- **V2a/V2b/V3/V4**：B7 恢复 L2-LIVE 后按 `test_reports/f27/r9/live/` 既有探针重取。
- **人类 `[V]`**：F1 标签预算候选（A/B/C/D）+ F5 呼吸阈值候选（A/B/C/D），须 AskUserQuestion 选择题。
- **需裁决**：是否推进 f37 B7 → f27 R9 L2-LIVE 的跨支线协同窗口（按 §4.15 + TSL）；本叶不单方启共享面。

### C. CP1~CP4 检查点重签

- **事实**：CP1 的 s0601 遗留已由 cluster IPC 1.1.0 落盘解除；CP2/CP3/CP4 的 V10.3 重跑证据散在 R1~R7。
- **需裁决**：由主线程/上级拉 GN-004（T2/T3 型）对 CP1~CP4 做一次检查点重签，或明确「以 R1~R7 矩阵 + GN-004 警示放行为准、不再单列 CP 重签」。
- **本叶不代签**。

### D. 判据口径（同帧 ≤16.7ms / 产品 gapMs / 相位 regression）

- **事实**：
  - 主判据（`hole_frames=0 / coexist=0 / empty_commits=0 / same-batch replacement / same-frame`）r8 与 r9-fix 两轮均绿；
  - r8 `gapMs`（产品属性）= **45.7ms**；r9-fix = **60.9ms**（commit 跨度，非空窗）；
  - r9-fix `hole_ms`（相邻 rAF 派生）= **50.1 / 16.8ms**（16.8 仅 0.1ms 越 16.7）；
  - r8 phase `no_phase_regression=false` 系 `working→idle` 被计为 regression（回合结束，非回退）。
- **现行处理**：按 AGENTS §4.13 R-04 #4 登记为**负载敏感项（非产品红）**；主判据为帧级/commit 级无空窗。
- **需裁决**：确认「主判据 = 无空窗 + 同批替换」为权威口径，`hole_ms`/`gapMs` 为负载敏感辅助项；或要求追加连续隔离复跑直至 `hole_ms≤16.7`。**不得由本叶把 `all_ok=false` 静默改绿。**

### E. CP5 / CP6 排期

- **CP5**：人类坐签③（f27+f28）以 **CP-V-Value** 为门；当前未闭合。
- **CP6**：交付前 T3 + 人类终审；前置 CP5 未闭合。
- **需裁决**：排期（CP-V-Value 后坐签 / 交付前 T3），本轮不作为可呈终签事项。

### F. cherry 列名外写（待追认/授权）

- **事实**：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.r9phase.test.tsx` 的期望同步（reload 判据收窄）属 §4.2.1 B 组**列名外**（B 组只列 `ClusterTreeTrigger.tsx`，不含 `__tests__`）。
- **已登记**：`reload_fix/README.md §6.1` / `FINAL_ANALYSIS.md:74` 自登记为「列名外唯一一处…如需严格授权请主线程裁决」。
- **需裁决**：主线程/人类**追认**该写面，或按缺陷回归正式登记；否则「未改 cherry」的自述易被误读为全链无 cherry 写面。

### G. 共享核 4096 两次失效（信号，需人类定性）

- **事实**：`live/SUMMARY.md:62-68` 00:49:56 失效 → 00:57:06 guardian 自愈；`checklist.md:669` 01:25 再次失效 → 01:25:44 自愈（pid 40016 / gen4）。**非本批动作**。
- **需裁决**：按 N12 / EC-6 送达人类定性；不得静默。桥 8770 owner 全程不变。

### H. R9-1~R9-5 残余处置

- **事实**：`checklist.md:192-200` / `tasks.md:470-484` 明确 R9-1~R9-5 未闭合，含 **R9-4 治理族终止崩溃 P0**；`current-note.md:365` 记 V2a 不可判定、V2b/V3/V4 未完成。
- **需裁决**：R9 残余是否并入 f27 收口、还是转独立支线；R9-4 P0 优先。

---

## 五、GN-004 复审结论（已落账）

- **审查**：`subagent_type='GN-004'`，`task_id = ses_e5e5de775ffeUS6PZTbnwJ1Dsk`。
- **结论**：**警示放行（CAUTION-PASS）**；**无 `[SOFT_BLOCK]`**（不触发 SB-A/B/C）。
- **核心判读**：
  1. 三值表主干与证据基本一致；已按最小修正清单修正 1 项过度声称（③）、材料层漏项、E1/E2/E8 `all_ok=false` 披露、R9 残余漏项、cherry 列名外写、共享核事故、B7 引用错误。
  2. **CP-V-Design 不能无条件闭合**；严格条件 = 材料层出证 + ③ 正式定态 + GN-004 落账 + Gate D 口径确认 + ①′ 处置 + `all_ok=false` 如实标注 + G1/G2 明示出闭合面。本版已补齐 1/3/6/7 与材料层；**Gate D 仍需人类确认**。
  3. **CP-V-Value 有独立判据**；「前置未满足」成立；f27 不可能在 B7 未过前独立判定 Value。
  4. **闸门包 A~H 已补全**（新增 E/F/G/H）。
  5. **f27 不可闭合、不可终签**；可呈人类事项 = CP-V-Design 复审结论 + 闸门包选择题 + CP-V-Value 前置状态 + 未闭合结论。
  6. **本轮收口准备叶未见越界**；前序 r9-fix 叶的 cherry 列名外写已入闸门 F。

---

## 六、三段交接

- **(1) 工程过程**：读 f27 四锚 + current-note 最新段 → 读 `live_r8` / `reload_fix` / `design_gap_close` 全部关键证据 → 逐项对账 CP0~CP6 / CP-V-Design 材料层+①②③ / 行为面 → 组本包 → 拉 GN-004（`ses_e5e5de775ffeUS6PZTbnwJ1Dsk`）→ 按其最小修正清单 1–12 修正本包 + SUP §十 → 落账四锚/current-note。
- **(2) 交接状态**：CP-V-Design = **条件性可闭合（未闭合）**；CP-V-Value = **未闭合（前置未满足）**；CP1~CP4 = **当前不可判定（待重签）**；CP5/CP6 = **未闭合**；R9-1~R9-5 / F6 V10.3 = **未闭合**；f27 = **未闭合、不可终签**。
- **(3) 最终结果**：本包为收口准备与闸门包，**未改产品代码、未起 dev、未碰共享核/桥、未改 public/cherry、未 git**；**未自宣任何闭合**。

---

## 七、复算命令（只读）

```powershell
# reload 修复三跑（a/b + 跨版本）
python test_reports/f27/w1/reload_fix_20261103/tools/redfirst_cross_version.py
# 同帧/相位回归（原始帧）
python test_reports/f27/w1/reload_fix_20261103/tools/probe_regression.py --case swap --tag fix3
python test_reports/f27/w1/reload_fix_20261103/tools/probe_regression.py --case phase
# 离线回放（生产 planner）
node.exe modules/模块12_集群树可视化/node_modules/vitest/vitest.mjs run src/__tests__/r8SameFrameReplay.test.ts
# 原始判据/帧表
Get-Content test_reports/f27/w1/live_r8_20261103/RED_FIRST.json
Get-Content test_reports/f27/w1/live_r8_20261103/FRAME_TABLES.md
```

---

## 八、2026-11-04 B7 五项推进（append-only 状态追加）

> 本节覆盖上文「B7 稳定门 0/5」历史口径；f27 仍未闭合、不可终签。

- **B7 技术面 = 5/5 真实绿样本**（私面隔离窗口：真实核 4096 + 真实模型回合 + 0 SSE 客户端）；证据 = `test_reports/f37/b7/run_20261104/`（`README.md` / `SUMMARY.json` / `items/B7-*.json`）。
- **共享 8770 单窗口 = 3/5 绿 + B7-3/B7-4 当前不可判定**（2 被动 SSE 客户端 + bridge 8s idle 20.3%；按 §4.13 器械自检 / R-04#4 不判产品红）。
- **CP-V-Value 前置 = 未满足（严格「共享 8770 单窗口同时 5/5」口径）**；技术面 5/5 已证；闸门包 = `test_reports/f37/b7/run_20261104/GATE_PACKAGE.json`（A 接受组合证据 / B 协同取 0 客户端共享窗口 / C 保守维持）。
- f27 四锚已 append 本轮状态（`spec.md` / `tasks.md` / `checklist.md` / `note.md`）；CP-V-Design / CP1~CP4 / CP5/CP6 状态不变；f27 仍 **未闭合、不可终签**。
