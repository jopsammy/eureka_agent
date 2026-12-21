# f39 · 统一终止语义 · 长程接力锚点（note.md）

> **锚位**：f39 支线交接锚点（rules-5 §二 三段交接 / §三 note 元原则）。
> **定位**：跨断面接力——后续 agent 只读本文件即知「做到哪 / 为什么 / 未闭合 / 从哪接」。
> **性质**：**规划面**。**未实现、未闭合**。
> **修订记录 v1（2026-11-06）**：初版——四锚 + 变更档落盘；记录必读原文与四锚已读。
> **修订记录 v2（2026-11-06）**：GN-004 T1 = 阻断（P0=3 / P1=14）→ 规划面逐项回修（id 空间/kernelOnly、A1 已定删除 A2、G1 已定 G2 否决、module12 归 f27、全局停止/F20、组级台账、独立集复算、授权记录）。**未实现、未闭合**。
> **修订记录 v3（2026-11-06）**：T1 聚焦复审 = 阻断（P0=4 / P1=10）+ 人类三项补裁 → root 统一记录/human global stop、AUTH-TEST/ReceiptDrawer、JOINT-F34、K 单一地址/分区、F20 定案、可运行独立集 checker。**未实现、未闭合**。
> **修订记录 v4（2026-11-06）**：T1 第三轮 = 阻断（P0=1 / P1=5）→ P0-1 红线 JOINT 矛盾清零；P1-1 C-f34-3 双态；P1-2 F20 定案；P1-3 root 2.0.0 消费者审计；P1-4 全局停止 root record 设计；P1-5 WP3 scope 运行期闸门；P2 项同轮。**未实现、未闭合**。
> **修订记录 v5（2026-11-06）**：T1 第四轮 = P0=0 / P1=1（K 传输链）→ 补 K 传输链（核→U0 adapter/bridge→cherry→terminateClusterNode）、K∪cherry-leg 并集、T3/T4 传输链机判；P2-1~10 同轮。**未实现、未闭合**。
> **修订记录 v6（2026-11-06）**：T1 第五轮 = P1-NEW（K 传输链仍阻断）→ 设计 A 收敛：`K := K_target`（只取目标 abort）、不扩 ChildSessionCoordinator、产品链 abort/interrupt、terminate 仅探针、多 abort 不汇总；P2-1~9 同轮。**未实现、未闭合**。
> **修订记录 v7（2026-11-06）**：T1 第六轮 = P1-NEW 仍阻断 → 语义收敛「所有下级 = 仍在运行；空闲/已完成保持原终态」；`stopGovernanceChild` 返回 `{final, abortK?}` 唯一 K 载体；目标 abort K_target 权威；outcomes 映射后子集校验；P2 同步。**未实现、未闭合**。
> **修订记录 v8（2026-11-06）**：T1 第七轮 = P1-1 governance-child K 腿 → `_handle_child_interrupt` 合并 K、`interruptGovernanceChildConfirmed` 返回 `{...settle, abortK}`、`stopGovernanceChild` 捕获；P2 同步。**未实现、未闭合**。
> **修订记录 v9（2026-11-06）**：人类裁「一次性全做」→ session/run/turn 拆分；终止=当前 run+运行中下级 run；续接/回合存在性；I9–I11、T10/T11、WP8/WP9、S1–S8、f27/f34 ERRATA。**未实现、未闭合、待 T1**。
> **修订记录 v10（2026-11-06）**：GN-004 T1 第九轮 = P0=1 / P1=8 / P2=6 → 逐项回修：**P0-1 复用 `usageInstances`（删 occurrence 节点写法）**；P1-1 runId/turnId 不变式 + 受理快照；P1-2 terminalFacts 已 run-aware（7 点）；P1-3 run 级 record store；P1-4 root 公式 + kernel-only run 豁免；P1-5 `subagent_state` 1.2.0 / f27 I2 / f34 ERRATA；P1-6 T10/T11 选择器/API/命令 + S4；P1-7 module12 `src/domain/**` REC 独占；P1-8 WP8-C/R + WP9-F27/M12 + w5/w6/w7 + G-RUN/G-TURN；P2。**未实现、未闭合、待 T1 复审**。
> **修订记录 v11（2026-11-06）**：GN-004 T1 第十轮 = P0=0 / P1=3 / P2=8 → P1-1 空闲/终态 target = `already_terminal` no-op（`targetRunId` 仅 record 内 required）；P1-2 `RunAffectState`/`RunAffectCause`；P1-3 `stopGovernanceChild` 向后兼容 `ChildLifecycleStatus & { abortK?: KTarget }`；P2-1 cascade `(sessionId,runId)`；P2-2 T11 实际锚点 + 两实例 `visibleInTurns` 并集；P2-3 `data-run-id` 新增；P2-4 f34 `spec.md:203`；P2-5 record store 256；P2-6 run 设计 superseded；P2-7 terminalFacts 持久化/history/runId 门；P2-8 I3 frame/record 边界；P2-9 T12。**未实现、未闭合、待 T1 复审**。
> **修订记录 v12（2026-11-06，人类终裁）**：**activity-scoped 终止**（`runningRuns(subtree)`；targetRunId 可选；affectedRuns 权威；仅全静默 no-op）；**`waiting_children` + `subtreeActivity`（T13/S9/S10）**；核 `cancelBackgroundJobs` 沿 session parent 树递归（中间 job completed 仍找孙）+ cherry `/children` 兜底；f27/f34/M13 ERRATA；WP1/WP3/WP5/WP7/WP8/WP9 + A3e + 3 层递归证据。**未实现、未闭合、待 T1 复审**。
> **修订记录 v13（2026-11-06）**：**`waiting_children` 改为 nodeActivity 投影覆盖层（非 run 状态）**；删除 run 转移/isRunning 混入；写面补 cherry `subagentState.ts` / module12 `state.ts`；`treeLegConfirmed`；kernel-only `affectedRuns=[]` 例外；顶层归因=终止事务；`cancelBackgroundJobs` resolver/返回值；f34 边界；subtreeActivity API shape/spawn 宽限。**未实现、未闭合、待 T1 复审**。
> **修订记录 v14（2026-11-06）**：nodeActivity 载体定案 = renderer `deriveNodeActivity(runState,subtreeActivity)`；不改 run 状态机/`deriveProjections` 签名/`subagent_tree` 1.0.0；`coerceLegacyState` 不变 + `coerceNodeActivity`；`data-state` 9 态 + `data-node-activity`；tree-leg kernel-only；API shape；写面/authorization；**T1 第十三轮警示放行记录**。**未实现、未闭合**。
> **修订记录 v15（2026-11-06，W0 审查回修）**：GN-004 W0 审查 = **警示放行（P0=0 / P1=6 / P2=12）**；W0 产物已交付（`w0/**` + `test_reports/f39/w0/**`）；回修 P1-1 target run 收录 / P1-2 subtreeActivity id 空间 / P1-3 blocked merge / P1-4 terminalFacts.ts 写面 / P1-5 interruptById truthiness 5 点 / P1-6 台账同步；P2-1..P2-12 尽量；**actual id = `ses_e5047a37cffeAEhVxIOunklRFw`**；**未实现、未闭合；V1/V2 可提交但不可冻结/开工；W1 不开始**。

---

## 〇、四锚已读记录（路径 + 时间）

> **再入闸门（rules-5 §一.3 / rules-1 §4.2）**：本支线为新建；首次读入与产出时间 = **2026-11-06**。

| 项 | 路径 | 状态 / 时间 |
|---|---|---|
| **f39 spec.md** | `.trae/specs/f39-unified-termination/spec.md` | **已产出（2026-11-06）** |
| **f39 topology.md** | `.trae/specs/f39-unified-termination/topology.md` | **已产出（2026-11-06）** |
| **f39 tasks.md** | `.trae/specs/f39-unified-termination/tasks.md` | **已产出（2026-11-06）** |
| **f39 checklist.md** | `.trae/specs/f39-unified-termination/checklist.md` | **已产出（2026-11-06）** |
| 分析（裁决正本） | `.trae/documents/20261105_模块0_全局终止语义分析.md` | **已读全文（2026-11-06）**；§3/§5/§6/§8/§11 |
| f27 四锚 + note | `.trae/specs/f27-agent-cluster-tree/{spec,topology,tasks,checklist,note}.md` | **已读（2026-11-06）** |
| f34 四锚 + ledger | `.trae/specs/f34-subagent-hang-guard/**` + `ledger/v3/{eng_terminate,f27_iface}.md` | **已读（2026-11-06）** |
| public schema | `public/schema/subagent/{subagent_cluster_actions,root_terminal_record,subagent_state}.schema.json` + `CHANGELOG.md` | **已读（2026-11-06）** |
| 现役代码 | `EurekaAgentService.ts`、`useClusterTreeActions.ts`、module12 `{TerminationModal,NodeActionPanel}.tsx`、opencode `session.ts`/`run-state.ts`/httpapi | **已读（2026-11-06，只读）** |
| **v2 回修必读** | GN-004 T1 结论（P0=3 / P1=14）；分析 §2.1/§11；f27 `spec.md` F3 + V10.3；f34 `checklist.md` C-f34-3；`R2TerminationAtomic.r2.test.tsx` | **已读（2026-11-06）** |
| **v3 补裁必读** | 人类三项补裁（root/global stop 统一根记录；AUTH-TEST/ReceiptDrawer；JOINT-F34 联合令牌）；`root_terminal_record.schema.json` 1.0.0 旧 const；`buildHumanTerminalRecord:5614-5657 / buildRootTerminalRecord:5665-5707` / `stopGovernanceChild:5296-5303 + 5360-5368` | **已读（2026-11-06）** |
| **v9 run/turn 必读** | `.trae/documents/20261105_模块0_run级生命周期与回合存在性.md` 全文（§一/§二/§三/§五） | **已读全文（2026-11-06）** |
| **v10 回修必读** | f39 四锚原文 + `ledger/authorization.md`；run 设计全文；分析 §11/§12；f39 立项档；graph `{edges.json,check_independent_set.py,*.log}`；`public/schema/subagent/{subagent_cluster_actions,subagent_state,subagent_tree,root_terminal_record}.schema.json`；f27 `spec.md` F3/V10.3/I1/I2/I5/I10；f34 `checklist.md §23`/`tasks.md:585,670`/`spec.md:203`；module12 `{turnArchive,clusterTree,usageInstances,usageView,archiveGrouping}`；`terminalFacts.ts`/`useClusterTerminalFacts.ts`/`ClusterTreeTrigger.tsx`；`EurekaAgentService.ts` 关键区段；`AGENTS.md §4.2.1` | **已读（2026-11-06，只读）** |
| **v12 回修必读** | `.trae/documents/20261105_模块0_父会话idle与后代运行态调查.md` 全文（§6/§7）；run 设计全文；分析 §11/§12；f39 五档 + ledger；opencode `tool/task.ts`/`session/run-state.ts`/`session/session.ts`/`background-job.ts`；cherry `EurekaAgentService.ts`/`ChildSessionCoordinator.ts`/`sessionStreamIpc.ts`；module12 `rootPhase.ts`/`ClusterTreeTrigger.tsx`/`terminalFacts.ts`/`usageInstances.ts` | **已读（2026-11-06，只读）** |

> **当前状态**：f39 四锚**既定且已读**；**v14（T1 第十三轮 P2 回修）已落纸、未实现、未闭合；T1 已警示放行（P0=0/P1=0/P2=9）**。后续再入若只看到摘要/任务表，须按再入闸门**重读四锚原文**再开工。

---

## ① 工程过程（已完成，按顺序）

1. 读分析全文（四层分裂、15 入口、10 冲突、模型 A–D、Q1–Q6、**§11 裁决回灌**）。
2. 读 f27/f34 四锚 + f34 `eng_terminate.md`/`f27_iface.md`，确认：核 abort 必然递归、node 语义与执行不符、guard 逐层 N 条 record、T3-5 根因。
3. 读 `public/schema/subagent/**` + CHANGELOG，确认当前 `TerminalRecord` 15 字段、`affected` 无 minItems、`TerminalCause` 4 值、`SubagentState` 9 态、`subagent_state` 不加 cause。
4. 读现役代码（terminateClusterNode / stopSessionCascade / affectedFromOutcomes / useClusterTreeActions / module12 UI / 核 httpapi），确认现状与契约差距。
5. 冻结裁决语义 → 写 spec（I1–I11 / T1–T13 / 接口 / 红线 / [V]）→ 写 topology（WP1–WP9 / 冲突 / 令牌 / 回退 / 假设）→ 写 tasks（W0–W7 / 台账 / 双通道 / S1–S10）→ 写 checklist（证据 / CP / 红先证 / 自检）→ 写变更档。
6. GN-004 T1 审 = **阻断（P0=3 / P1=14）**；逐项核对 P0/P1 与五档现状。
7. v2 回修：spec §2.1 id 空间/reconciliation、§5.1 abort、§5.3 消费者审计、§5.5 G1/f34、§5.6 写面、§七 V3/V5、§十三 授权；topology 独立集/组级产物/精确 WP；tasks 台账/双通道/停手；checklist 覆盖表/停手；变更档同步。**仅规划面，无产品代码。**
8. GN-004 T1 聚焦复审 = **阻断（P0=4 / P1=10）**；人类三项补裁 → v3：spec root 统一/global stop/K 分区/F20 定案/授权层级/JOINT-F34；topology WP1→WP6 接口依赖 + checker；tasks/checklist 同步；checker 落盘并跑 P0–P5 + RED。**仅规划面，无产品代码。**
9. v4–v9 逐轮回修（根统一/human global stop/K 传输链/governance-child/run-turn）。
10. **v10（T1 第九轮 P0=1/P1=8/P2=6）**：读四锚 + 授权 + run 设计 + graph + schema + f27/f34 指定行 + module12/terminalFacts/EurekaAgentService 代码；逐项回修 P0-1/P1-1..8/P2；更新 topology/tasks/checklist/note/立项档/authorization；graph 子包元数据 + checker 复算。**仅规划面，无产品代码/public/cherry/opencode/current-note 写入。**
11. **v11（T1 第十轮 P0=0/P1=3/P2=8）**：补 idle/终态 target no-op、RunAffect 值域、stopGovernanceChild 兼容返回；修 cascade 去重/实际锚点/f34 行号/record store 256/run 设计 superseded/terminalFacts 措辞/I3 frame 边界/T12；**规划面 only**。
12. **v12（人类 activity-scoped 终裁）**：读父会话 idle 调查全文 + 核/cherry/module12 相关代码；删除 v11 idle-target no-op；写 activity-scoped 终止、`waiting_children`/`subtreeActivity`（T13/S9/S10）、核 `cancelBackgroundJobs` 3 层递归 + `/children` 兜底、WP1/WP3/WP5/WP7/WP8/WP9/A3e、f27/f34/M13 ERRATA、run 设计档 §四.5；**规划面 only**。
13. **v15（W0 审查回修，2026-11-06）**：GN-004 W0 审查 = **警示放行（P0=0 / P1=6 / P2=12）**；W0 设计叶实际拉起 id = **`ses_e5047a37cffeAEhVxIOunklRFw`**；交付 `w0/{4 drafts, CONTRACT_DRAFT, CHANGELOG.draft, W0-K1, W0-C3, CONSUMER_PROJECTION_MATRIX, README}` + `test_reports/f39/w0/{validate_schemas,root2,check_oneof,check_invariants,check_semantic_invariants,diff_vs_public,fixtures,red_first,SUMMARY}`；回修 P1-1..P1-6 + P2-1..P2-12；**仅 W0 设计/证据 + 四锚台账；无 public/cherry/opencode/current-note/S5 写入；W1 未开始**。

## ② 交接状态（三值 + 进度）

- **四锚 + note + 变更档 = 已落盘**（2026-11-06）。
- **W0 产物 = 已交付**（2026-11-06，actual id `ses_e5047a37cffeAEhVxIOunklRFw`）：4 drafts + 核设计 + 投影设计 + 验证证据 + W0 报告；**GN-004 W0 审查 = 警示放行（P0=0/P1=6/P2=12）**；v15 回修已落纸。
- **实现 = 未开始；支线 = 未闭合；所有 [V] = 未取得；V1/V2 可提交但不可冻结/开工；W1 不开始。**

## ③ 做到哪了

- 语义词条、判据（T1–T13）、契约/接口提案、写面边界、WP1–WP9 拓扑、W0–W7 批次与台账、双通道/S1–S10 测试计划、checklist 取证面**均已成形**。
- **v2 已修**：id 空间 + `kernelOnlySessionIds` + 对账；A1 已定/A2 删除；G1 已定/G2 否决；module12 归 f27 + 令牌/V5；全局停止/F20 纳入；组级台账 3 行；独立集复算；授权记录 §十三。
- **v3 已修**：root 统一记录（guard/human）+ human global stop；AUTH-TEST/ReceiptDrawer；JOINT-F34；K 单一地址 + 分区；F20 定案；T2 作用域；cascade 只对有 cherry id；可运行 checker（P0–P5 PASS + RED FAIL）。
- **v4 已修**：红线 JOINT 矛盾清零；C-f34-3 双态；F20 定案；root 2.0.0 消费者审计；global stop root record 设计；WP3 scope 运行期闸门；P2 项。
- **v10 已修**：P0-1 `usageInstances`（T11/E2/I10）；P1-1 runId 不变式/快照；P1-2 terminalFacts 7 点；P1-3 record store；P1-4 root/kernel-only；P1-5 state/f34 ERRATA + 重开点；P1-6 选择器/API/命令 + S4；P1-7 module12 `src/domain/**` REC；P1-8 WP8-C/R、WP9-F27/M12、w5/w6/w7、G-RUN/G-TURN；P2（cascade 去重/requiredness/hung/blocked/P0..P7）。
- **v15 W0 已交付**：契约草案（cluster 2.0.0-draft / root 2.0.0-draft / state 1.2.0-draft / tree 1.0.0）+ CHANGELOG 草案 + W0-K1（target run 收录、parent-tree resolver、interruptById truthiness 5 点、runSeq 源、abortK 合并）+ W0-C3（cherry/核 id 空间、blocked merge、BFS deadline、requested/blocked 映射、coerceNodeActivity、terminalFacts 中央服务/消费者、P2-10 无 record 路径）+ 验证（34/34、root 38/38、oneOf 4/4、invariants 4/4、semantic 20/20、diff）。
- **未做**：任何产品代码、任何 `public/`/cherry/opencode/current-note 写入、任何 GN-004/人类签收、任何 live。

## ④ 为什么（关键判断）

- **为什么「affected 含目标」已定**：分析 §11.3 字面「包含目标 + 所有实际被取消的运行中后代」；Q3=B + Q4=A 已推导为 **A1**（含 target），**A2 删除**。现行 `affectedFromOutcomes` 排除 target、RootTerminalRecord 排除根——分别按 §2.1 与 root 例外对齐；不消歧会直接导致 T4 对账失败。
- **为什么必须分 id 空间**：核返回 `ses_*`，cherry/UI 用 `session_*`；只用 `affected[]` 会把 kernel-only 漏掉或把核 id 混进 cherry 面。故 `affected[]` 保持 cherry 面，`kernelOnlySessionIds[]` 承载核返回但无法映射的 id，`cascade[].kernelSessionId` 供对账。
- **为什么 `cascade` 不进 `subagent_state`**：f27 M13 已裁「subagent_state 不加 cause」，唯一状态机不得被污染（f27 I2）。推荐 `cascade[]` 作 record/帧注记，满足可辨语义且最小变更；若人类要求进状态机则重开 WP2（在 run incarnation 1.2.0 基础上 1.2.0→1.3.0 MINOR）。
- **为什么 G1 已定、G2 否决**：Q4=A 要一条聚合 record；G1（归并）是 Q4=A 下的设计选择，G2（N 条 + groupId）与 Q4=A 字面张力且审计需二次分组。V3 只做 f34 ack + JOINT-F34 + T3-5 四覆盖重算 + root guard/human 统一，不再问 G1/G2；C-f34-3 记「未达成」，N6/N13 维持待裁。
- **为什么核改动必须叫「核契约变更」**：Q3=B 只是方向授权；`opencode/**` 是基线零改（§4.2），实际改文件需 **V2 显式授权 + rules-6 + ledger**，且 `abort` 返回 Boolean 不能只加字段（需响应变体或新端点，V2-1 裁形状）。
- **为什么 UI 写面要分档**：module12 是 **f27 实现归属**（不是 f39 自建），WP4 需 AUTH-UI（含 `ReceiptDrawer.tsx`）+ AUTH-TEST（R2 测试）+ V5；`EurekaAgentService.ts` 的 f39-only 区段走 AUTH-CH，`buildHumanTerminalRecord`/`stopGovernanceChild` 走 JOINT-F34；`opencode/**` 是 V2；`public/**` 是 Geass+s0601。混写 = 越界。
- **为什么 root 要统一**：人类补裁 A = root 记录扩展为 `actor=guard|human`、`state=cancelled|failed`；guard root 仍是 failed/arbitrated，human root/global stop 是 cancelled/human_terminated。旧 root 1.0.0 的 `actor=guard`/`state=failed`/human FORBIDDEN 被推翻 → 主推 MAJOR 2.0.0。
- **为什么 F20 定案**：F20 纳入 cascade 语义（后代投影 `cancelled/cascade`），但**始终无 record**，登记 `R-F20-1`，不得作为 affected 对账对象；**迁移前允许 `failed(human_aborted)` 作为已登记残余，迁移后=cascade**；不得写「一律」。
- **为什么 K 单一地址**：`K_target := 目标 abort 响应 affectedSessionIds`，删 `actualCancelled` 双址；`K_target` 按 `M` 分为 `K_in/K_kernel_only/K_unmapped/K_out_of_subtree/K_root_self`，kernelOnly 只放无 cherry 映射；逐子 abort K 不汇总。
- **为什么 K 传输链是 P1（第五/六轮阻断项）**：核即使返回 K，U0 `interrupt_session -> None`、bridge 空 body、cherry 旧返回会逐层丢弃；不补传输链，T3/T4 在 human 路径不可成立。v7 收敛为只取目标 abort 的 `K_target`，`stopGovernanceChild` 返回 `{final, abortK?}`；不扩 `ChildSessionCoordinator`；`terminate` 仅可选探针。
- **为什么 JOINT-F34**：`buildHumanTerminalRecord:5614-5657 / buildRootTerminalRecord:5665-5707` / `stopGovernanceChild:5296-5303 + 5360-5368` 是 f34 交错段，不能按只读；须 f34 owner + 人类联合令牌，并接受 T3-5/C-f34-3 重算；N6/N13 仍待裁，C-f34-3 记「未达成」。

## ⑤ 未闭合项（显式，非沉默）

| # | 未闭合项 | 性质 | 处置入口 |
|---|---|---|---|
| U1 | 核 `K_target` 实现（V2 + SDK 再生成；目标 abort；terminate 仅探针） | **未实现** | WP1 / V2 |
| U2 | 契约条件式版本（cluster_actions + root；`cause=cascade` / `cascade[]` / `kernelOnlySessionIds[]` / affected / abort / root guard\|human） | **未 s0601** | WP2 / V1 |
| U3 | ~~A-AFFECTED（含/不含目标）~~ | **已定 A1；A2 删除** | — |
| U4 | guard G1 落地 + f34 ack + JOINT-F34 + T3-5 四覆盖重算 + root guard/human | **待 f34 ack/JOINT** | V3 |
| U5 | cherry 聚合 record + 同帧帧 + root human/global stop + F20 定案 | **未实现** | WP3 |
| U6 | module12 单按钮 / 去 node-subtree / ReceiptDrawer 按 affected 含 target 语义计数（AUTH-UI/AUTH-TEST/V5） | **未实现** | WP4 / V5 |
| U7 | f34 N7 可退役、N6/N13 维持待裁、C-f34-3 双态（f34 §23.2 授权闭合 / f39 重算未达成） | **待 f34/人类 ERRATA** | WP5 / V3 |
| U8 | §4.2.1 补列 f39 写面（含 R2/ReceiptDrawer，逐条见 tasks §七 M1） | **授权已给、补列未做** | 主线程 M1 |
| U9 | 双通道全绿（通道 A + B；含 root/global stop/F20 定案） | **未执行** | WP7 / CP5 |
| U10 | GN-004 T1 复审（v9）/ T2 / T3；人类 [V] | **v9 已落纸、待 T1；其余未取得** | CP0/CP6 |
| U11 | f27 F3 / V10.3 冻结 UI 四锚 append/ERRATA | **待 f27 owner** | V5 / M2 |
| U12 | f34 四锚 append（N6/N13/C-f34-3/JOINT/eng_terminate superseded） | **待 f34 owner** | V3 / M3 |
| U13 | 核/cherry id 映射 `M` 冻结 + `K` 分区对账 | **未实现** | WP2/WP3 / T4 |
| U14 | root 统一记录版本（MAJOR 主推）s0601 | **未 s0601** | WP2 / V1 |
| U15 | F20 纳入 cascade、始终无 record；`R-F20-1` 残余；迁移前 human_aborted 例外 | **待 WP7 证据/迁移** | WP7 |
| U16 | root 2.0.0 契约复验 38/38 | **未执行** | W0-C2 / V1 |
| U17 | K 传输链（U0 adapter/bridge → cherry → terminateClusterNode） | **未实现** | WP6/WP3 / P1-NEW |
| U18 | run 级 record store（`terminalRecordStore` + `get/list/getByFrameId` + retention） | **未实现** | WP8-R / P1-3 |
| U19 | `subagent_state` 1.2.0 run incarnation + f27 I2 / f34 M13 ERRATA（重开 f34 `tasks.md:585/:670`、`spec.md:203`） | **待 V1/f27/f34** | WP8-C / M3 / P1-5 |
| U20 | WP8-C/R、WP9-F27/M12 拆分闭合 + w5/w6/m12/f27 证据 + G-RUN/G-TURN | **未执行** | W5/W6 / P1-8 |
| U21 | module12 `src/domain/**` REC 独占授权 + usageInstances/turnArchive 改造 | **待 f27 owner** | WP9-M12 / V5 / P1-7 |
| U22 | activity-scoped 终止 + `subtreeActivity` 聚合 + `nodeActivity`（waiting_children 投影；T13/S9/S10） | **未实现** | WP3/WP9 / v14 |
| U23 | 核 `cancelBackgroundJobs` session parent 递归 + resolver/取消集合/返回值（3 层样本） | **未实现 + 待 V2** | WP1 / v14 |
| U24 | f27 `nodeActivity` / f34 边界（不消费 waiting，cherry gate 负责）+ M13 1.2.0 ERRATA | **待 f27/f34 owner** | M2/M3 / v14 |

### ⑤.1 T1 聚焦复审逐项处置（v3）

| 项 | 处置 | 落点 |
|---|---|---|
| P0-A root 承载 | 已修：root 统一 guard/human、cascade/kernelOnly、affected 不含根 | spec §2.1/§5.3/T5；topology WP3 |
| P0-B 全局停止 | 已修：root human 变体/非 root subtree；F20 定案 | spec §5.2/T4/T5/T9；tasks 3.1/3.2 |
| P0-C 授权 | 已修：AUTH-UI 加 ReceiptDrawer、AUTH-TEST 加 R2；tasks WP4/§七 M1 | spec §5.6/§十三；tasks §五/§七 |
| P0-D f34 | 已修：JOINT-F34、C-f34-3 双态（f34 §23.2 授权闭合 / f39 重算未达成）、N6/N13 待裁、N7 可退役 | spec §5.5/§5.6；tasks M3 |
| P1-a K 单一地址 | 已修：删 actualCancelled/unconfirmed | spec §2.1/§5.1 |
| P1-b 交集/反演 | 已修：K 分区、kernelOnly 仅无映射、out-of-subtree 证据原因 | spec §2.1 |
| P1-c F20 定案 | 已修：有 record 对账/无 record 残余 | spec §5.2/T4/T5/T9 |
| P1-d N6/N13 | 已修：维持待裁；C-f34-3 未达成；G1 只重算 guard 聚合 | spec §5.5；tasks/checklist |
| P1-e G1 单一真相 | 已修：G1 设计选择 + f34 ack；V3 不问 G1/G2 | spec §5.5/V3 |
| P1-f 授权层级 | 已修：AUTH-CH/UI/TEST/JOINT + 签发人 | spec §5.6/§十三 |
| P1-g ReceiptDrawer | 已修：WP4 文件清单 + 按 affected 含 target 语义计数 | topology WP4；tasks WP4 |
| P1-h 独立集 | 已修：WP1→WP6 接口依赖；checker + P0–P5/RED 日志 | topology §4.3；test_reports/f39/graph/** |
| P1-i T2 作用域 | 已修：单弹层 entry=1 / scope=0，不用全屏计数 | spec T2；checklist T2 |
| P1-j cascade | 已修：只对有 cherry id；kernel-only 无 cascade | spec §2.1/T5/§5.4 |
| P2 | 已修：条件式版本、minItems、T1 模板、T9 同帧、WP2 组级判断、新 spawn、M 列名、CL2 单值 | 各节 |

### ⑤.2 T1 第三轮逐项处置（v4）

| 项 | 处置 | 落点 |
|---|---|---|
| P0-1 红线 JOINT 矛盾 | 已修：红线 #4 改 JOINT-F34；旧「f34 只读」类措辞已清零 | spec §六 #4 / §5.6 |
| P1-1 C-f34-3 双态 | 已修：f34 §23.2 授权闭合 / f39 重算未达成；ERRATA 前不得引用；M3 加重开 `tasks.md:670` + root 契约 38/38 | spec §5.5；tasks M3；checklist CP4 |
| P1-2 F20 定案 | 已修：纳入 cascade 但无 record，`R-F20-1`；迁移前 human_aborted 残余，迁移后 cascade | spec I3/§5.2/T4/T5/T9；topology H6；tasks/checklist |
| P1-3 root 2.0.0 消费者审计 | 已修：8 个消费点逐项 owner/同窗口/类型不兼容 | spec §5.3 |
| P1-4 全局停止 root record 设计 | 已修：frameId/idempotencyKey/发射/不延迟取消/超窗残余；W2 实施 | spec §5.2.1 |
| P1-5 WP3 scope 闸门 | 已修：node reject(FORBIDDEN)/coerce→subtree；affected 与 scope 解耦 | spec §5.2.2；tasks/checklist |
| P2 | 已修：requiredness/M 接口/root allOf/root 38-38 任务/types.ts 修正/module12 移出 §4.2.1/状态行/authorization.md/T1 处置表/三值口径/JOINT 5707/ReceiptDrawer 语义/§2 引文注/WP3 子叶 | 各节 |

### ⑤.3 T1 第四轮逐项处置（v5）

| 项 | 处置 | 落点 |
|---|---|---|
| P1-NEW K 传输链 | v6 设计 A：只取目标 abort 的 `K_target`；U0 adapter 返回对象→bridge 透传→cherry 返回对象→`terminateClusterNode` 用 K_target；不扩 ChildSessionCoordinator；terminate 仅探针 | spec §2.1/§5.1；topology WP6；tasks W1-B2/3.1；checklist T3/T4 |
| P1-3 K∪cherry-leg 并集 | 已定义 `affected = target ∪ M(K_target_in) ∪ cherryLegConfirmed`；kernelOnly 仅无映射；unconfirmed = `R-UNCONFIRMED` 残余；outcomes 不作第二权威 | spec §2.1 |
| P2-1 C-f34-3 双态 | 全文统一为「f34 §23.2 授权闭合 / f39 重算未达成」 | 各档 |
| P2-2 JOINT 行号 | 拆为 `buildHumanTerminalRecord:5614-5657` + `buildRootTerminalRecord:5665-5707`；`stopGovernanceChild:5296-5303 + 5360-5368`；重叠双令牌 | spec §5.5/§5.6；ledger |
| P2-3 类型投影/生产者 | 已补 `TerminalCause:5003` / `TerminalRecord:5043+` / `TerminalAttribution/resolveTerminalAttribution:5007-5028` / `interruptKernelSession:1567` / `ById:4732` | spec §5.6 |
| P2-4 全局停止 id/affected | `affected` 由 K 计算；`idempotencyKey=global-stop:${session.id}:${requestedAt}`（现有字段） | spec §5.2.1 |
| P2-5 MISSING_CANCEL | `preBusyKernelIds` 仍 running ⇒ RED(MISSING_CANCEL) | spec §2.1/T4；checklist/tasks |
| P2-6 node 闸门 | 迁移窗口默认 `coerce→subtree + scope_coerced`；稳定后 reject | spec §5.2.2 |
| P2-7 checker | 增 `--check-order` + nodes 覆盖 + 红先证（ORDER/RED_order） | topology §4.3；test_reports/f39/graph |
| P2-8 非 root 全局停止 | `sessionRelay.parentOf(session.id)` 分支产 `TerminalRecord(scope=subtree)` | spec §5.2.1 |
| P2-9 后代同帧 | `record.frameId` 组 terminalContext 传入 `stopSessionCascade` | spec §5.2.1 |
| P2-10 K∪cherry-leg | 同 P1-3 | spec §2.1 |

### ⑤.4 T1 第五轮逐项处置（v6）

| 项 | 处置 | 落点 |
|---|---|---|
| P1-NEW K 传输链 | 设计 A：`K := K_target`（只取目标 abort）；不扩 ChildSessionCoordinator；`stopGovernanceChild` 不负责 affected；产品链 abort/interrupt，terminate 仅探针；多 abort 不汇总 | spec §2.1/§5.1/T3/T4；topology WP6；tasks W1-B2/3.1；checklist T3/T4 |
| P2-1 Promise/行号 | `interruptKernelSession:1567` = `Promise<void>`；`ById:4732` = `Promise<boolean>`；adapter 988-1008；stopGovernanceChild 5296-5303 + 5360-5368，不负责 affected | spec §5.1/§5.6 |
| P2-2 全局停止 record | `const requestedAt`；非 root 初始 `affected=[target]`/草稿；evidence 后回填不伪造 | spec §5.2.1 |
| P2-3 preBusy | 限定 `busy ∩ (K_target_in ∪ 目标子树核 id)`（全核 id）；abort 前采集、abort 后过滤；全局停止补采集或 N/A | spec §2.1 |
| P2-4 cherryLegConfirmed | 排除 succeeded，除非 preBusy 证明被打断 | spec §2.1 |
| P2-5 outcomes | 子集校验 + 矛盾红，不要求严格相等 | spec §2.1/T4 |
| P2-6 测试授权 | rootTerminal/clusterActions 纳入 AUTH-TEST/M1；ledger 补生产者区段 | spec §十三；tasks M1；ledger |
| P2-7 envelope | `{"data":...}` unwrap；terminate 探针 | spec §2.1/§5.1 |
| P2-8 红线 #5 | 迁移窗口 coerce 豁免（不按 node 执行） | spec §六 #5 |
| P2-9 变更区/轮次 | topology §八补 v4/v5/v6；tasks/note 改第五轮；note P0→P1 | topology §八；tasks/note |

### ⑤.5 T1 第六轮逐项处置（v7）

| 项 | 处置 | 落点 |
|---|---|---|
| 语义收敛 | 「所有下级」= 仍在运行的下级；空闲/已完成保持原终态 | spec §一/§二/I1/affected |
| K_target 权威 | K_target 与核实际取消一致；不要求覆盖整棵树；未运行/已完成正确排除 | spec §2.1/T3/T4 |
| K 载体 | `stopGovernanceChild` 返回 `{final, abortK?}`；`terminateClusterNode` 用 abortK | spec §2.1/§5.1/§5.6；topology/tasks/ledger |
| interrupt 返回 | `interruptKernelSession:1567` Promise<void> 现状、`ById:4732` Promise<boolean> 现状 → 返回对象；旧调用用 `result.accepted` | spec §5.1 |
| outcomes | kernelSessionId 先经 M 映射，再子集/矛盾校验 | spec T4；tasks/checklist |
| P2 | preBusy 前采后滤、cherryLeg 排除 M(K_target_in)、TerminalCause 不增 cascade、record 回填后发、轮次统一 | 各节 |

### ⑤.6 T1 第七轮逐项处置（v8）

| 项 | 处置 | 落点 |
|---|---|---|
| P1-1 governance-child K 腿 | `_handle_child_interrupt:3949-3969` 合并 K；`settle_submission_human_aborted` 由 handler 追加 K；`interruptGovernanceChildConfirmed` 返回 `{...settle, abortK}`；`stopGovernanceChild` 捕获 | spec §5.1/§2.1；topology WP6；tasks W1-B2/3.1；checklist T3/T4；ledger |
| P2-1 消费者审计 | `terminateClusterNode:5865` / `stopSessionCascade:6325/6333` / 早退 `:5269` / c13/b6_6/e1e2/actorGate 测试；早退同形 `{final, abortK?}`；AUTH-TEST 补充 | spec §5.3/§十三；tasks M1；ledger |
| P2-2/3 outcomes | 仅 cancelled/failed 矛盾红；succeeded/unknown/refused/error 残余；kernel-only 对 kernelOnlySessionIds | spec §2.1/T4；tasks/checklist |
| P2-4 preBusy | 全核 id `busy ∩ (K_target_in ∪ 目标子树核 id)` | spec §2.1/§5.2.1 |
| P2-5 final 措辞 | `final.state==='cancelled'` | spec §2.1 |
| P2-6 affected 公式/顺序 | 补 cherryLegConfirmed；target→M(K)→cherryLeg | spec §5.2.2 |
| P2-7 T1 | 无 node 执行分支；coerce/reject 兼容不计 | spec T1；checklist T1 |
| P2-8 WP1 过滤 | 只保留 session id，过滤非 session job id | spec §2.1；topology/tasks |
| P2-9 M 反向 | DB 反查或 sessionRelay；WP3 不漂移 | spec §2.1 |
| P2-10 I1 引文 | 补 §11.3 | spec I1 |

### ⑤.7 v9 run/turn 重写处置（一次性全做）

| 项 | 处置 | 落点 |
|---|---|---|
| session/run/turn | 定义标识；终止=当前 run+运行中下级 run；会话可续接 | spec §2.0/§二-1 |
| 续接 | 同 session 新 run；同 task_id；terminal→running；旧 record 保留 | spec §2.0/I9/T10 |
| 回合存在性（**v10 更正**） | 节点身份=session（id 唯一）；跨回合用 `usageInstances` reuse instance；归档保留旧 turn；**不引 occurrence 节点** | spec §2.0/I10/T11；⑤.8 |
| 契约/投影（**v10 更正**） | cluster_actions runId/turnId/affectedRuns；state run incarnation；tree 保持 session 唯一 id；f27/模块12 terminalFacts = sessionId 键 + runId 门 + 7 点；usageInstances | spec §5.3/§5.7；⑤.8 |
| WP/测试 | WP8/WP9、G-RUN/G-TURN、W5/W6/W7、S1–S10 | topology/tasks/checklist |
| ERRATA | f27/f34 终态不可逆改 run 级；不静默 | spec §5.7；tasks/note |

### ⑤.8 T1 第九轮逐项处置（v10）

| 项 | 处置 | 落点 |
|---|---|---|
| P0-1 occurrence 节点写法 | 删除「节点 key=(session,turn)/occurrence」；跨回合复用 `usageInstances` reuse instance（`reuse:<origin>:<child>`）；T11/E2/I10 同步；`subagent_tree`/`turnArchive` 不变量保留 | spec §2.0/§三/T11/§5.7；topology WP9；tasks W6；checklist T11 |
| P1-1 runId 不变式 | 同 run 稳定/跨 run 唯一/`(sessionId,runId)` 唯一；来源优先级核 id > `sessionId+startedAt+seq`；W0 冻结；受理快照；`R-RUN-UNMAPPED`；turnId 来源/缺失标签；requiredness | spec §2.0.1/§2.1 |
| P1-2 E1 改写 | terminalFacts 已 run-aware（R8 E4）；保持 sessionId 键 + 有效性门；补 runId 填充/迁移；7 点消费审计 | spec §5.2/§5.2.3/§5.7 E1 |
| P1-3 record store | `terminalRecordStore` `(sessionId,runId)` 主键 + `get/list/getByFrameId` + retention（本轮沿用 256 幂等表 + history 8 + 归档；长期另轴 `R-RETENTION-1`）；T6/T10/S7 断言该载体 | spec §5.2/§5.3；tasks W5-R8；checklist T6/T10 |
| P1-4 root/kernel-only | root `affected = unique(affectedRuns.sessionId) \ {target}`；root affectedRuns 不收根；kernel-only run 显式豁免 `R-KERNEL-RUN-1`（session 级审计）；I8/T4 同步 | spec §2.1/§三 |
| P1-5 state/f34 ERRATA | `subagent_state` 1.2.0 MINOR（run incarnation，不加 terminal→running 边）；f27 I2 ERRATA；f34/M13 run 级；重开 f34 `tasks.md:585/:670`、`spec.md:203` | spec §5.3/§5.3.1/§5.7；tasks M3 |
| P1-6 选择器/API/命令 | T10/T11 明确 DOM 选择器/API/live 命令；S4 映射 `isAborted` 非 root 分支 | spec §四/S4；tasks 3.1/3.2；checklist T10/T11 |
| P1-7 WP9 授权 | module12 `src/domain/**` REC 独占；列 `turnArchive.ts/clusterTree.ts/usageInstances.ts/usageView.ts/archiveGrouping.ts`；§4.2.1 ①–⑦ 与 tasks M1/ledger 一致 | spec §5.6；tasks §五/§七；ledger/authorization |
| P1-8 拆分 | WP8-C/WP8-R、WP9-F27/WP9-M12；各自闭合判据/证据目录；w5/w6/w7 统一；checklist P0..P7；ledger G-RUN/G-TURN | topology §一/§二/§五；tasks §○/§一/§二；checklist §七 |
| P2 | cascade 去重 `(sessionId,runId)` vs affected sessionId；requiredness；root cause `hung`；f34 :585/:202；terminalFacts 7 点；blocked 入终止范围；S4 映射 | spec §2.1/§5.3；checklist |

### ⑤.9 T1 第十轮逐项处置（v11）

| 项 | 处置 | 落点 |
|---|---|---|
| P1-1 idle/终态 target | 入口禁用 + `already_terminal` no-op（`record=null`/无 K/frame）；`targetRunId` 仅 record 内 required；`affectedRuns minItems` 仅 record；同步 §2.1/§5.2.1/T4/S6/T10 | spec §2.0.2/§2.1/§四/§4.1/§5.2.1；checklist T4/T10 |
| P1-2 RunAffect | `RunAffectState={cancelled,failed}`；`RunAffectCause={human_terminated,arbitrated,hung,timeout,cascade}`；target 原始终态/cause，后代 cascade；共享 TerminalCause 不增 cascade | spec §2.1/§5.3；schema 草案/CHANGELOG 草案 |
| P1-3 兼容返回 | `stopGovernanceChild` 返回 `ChildLifecycleStatus & { abortK?: KTarget }`；`sessionStreamIpc:229-234`/`stopSessionCascade:6325-6361` 不改形状；`terminateClusterNode:5865` 读 `.abortK`；早退 `:5269` 不变；补 6 测试 + sessionStreamIpc 段 AUTH-CH/§4.2.1 | spec §2.1/§5.3/§5.6/§十三；topology/ledger/tasks/checklist |
| P2-1 | §5.4 cascade 去重改 `(sessionId,runId)` | spec §5.4 |
| P2-2 | T11 选择器 `data-r9-instance-id`/`data-r9-usage-instance`；断言两实例 `visibleInTurns` 并集覆盖两回合 | spec/checklist/tasks |
| P2-3 | T10 `[data-run-id]` 标新增锚点 | spec/checklist/tasks |
| P2-4 | f34 `spec.md:203`（C-f34-3）；tasks.md:585/670 保留 | spec/tasks/note/立项档 |
| P2-5 | record store 上限 256（沿用幂等表规模） | spec §5.2；note |
| P2-6 | run 设计 §2.2-5/§四.5 加 superseded by f39 v10 P0-1 | run 设计档 |
| P2-7 | terminalFacts：history 内存 max 8；localStorage 仅当前 fact；runId 优先、runStartedAt 回退；legacy 安全门 | spec §5.2/E1；topology H10 |
| P2-8 | I3 cascade 约束 record（cascade[]），frame 可沿用 human_terminated；写清差异与理由 | spec I3/T5 |
| P2-9 | 新增 T12（WP8-C 专属：runId/turnId/incarnation/tree 1.0.0/消费者审计） | spec §四；checklist T12 |

### ⑤.10 v12 人类终裁处置（activity-scoped + waiting_children）

| 项 | 处置 | 落点 |
|---|---|---|
| activity-scoped 终止 | `runningRuns(subtree)`；targetRunId 可选；affectedRuns 权威；仅全静默 `already_terminal`；UI 按子树活动启用 | spec §2.0.2/§2.1/T4/S6/S9/S10；checklist；tasks |
| waiting_children | `subagent_state` 1.2.0 增 `waiting_children`（**v13/v14 校正：waiting_children = nodeActivity 投影，不是 run 态；`states` 仍 9、`isRunning` 不含之**）；父在子孙运行中 = waiting_children，不 completed；`subtreeActivity` cherry 聚合（/status+/children BFS，unknown/fail-closed）；renderer 只投影；T13 | spec §2.0.3/§5.3/T13；checklist T13；tasks W2-A3e/W5/W6 |
| 核递归修复 | `cancelBackgroundJobs` 沿 session parent 树递归（中间 job completed 仍找孙）；3 层样本；`/children` 树腿兜底 `R-KERNEL-RECURSE-GAP` | spec §5.1/T3/T4；topology WP1；tasks W1-K2；ledger |
| WP/组级 | WP1/WP3/WP5/WP7/WP8/WP9 更新；G-CHERRY 加 A3e；G-KERNEL 3 层；G-TEST T13；G-RUN/G-TURN waiting | topology/tasks/ledger |
| f27/f34 ERRATA | f27 节点/rootPhase 消费 waiting_children；f34 树级豁免；M13 1.2.0 ERRATA；重开 f34 :585/:670/:203 | spec §5.7；tasks M2/M3 |
| run 设计档 | 加 waiting_children / activity-scoped 段 | run 设计档 |
| P2 | v11 遗留 8 项 + waiting_children requiredness/枚举/消费者审计 | spec §5.3/§5.3.1；checklist |

### ⑤.11 T1 第十二轮逐项处置（v13）

| 项 | 处置 | 落点 |
|---|---|---|
| P1-1 waiting 承载 | `waiting_children` = nodeActivity 投影覆盖层（非 run 态）；run 仍 succeeded；删除 run 转移/isRunning 混入；T12/T13/f27/f34 ERRATA | spec §2.0.3/§5.3/§5.3.1/T12/T13/§5.7；checklist；tasks |
| P1-2 写面 | 加 cherry `subagentState.ts`（WP8-C）、module12 `src/domain/state.ts`（WP9-M12）；§4.2.1 ⑧/⑨；coerce/derive 不降 unknown | spec §4.2.1/§5.3.1/§5.6；tasks；ledger |
| P1-3 treeLegConfirmed | 定义来源/启用条件/排除/去重/顺序；统一 affected 公式各处 | spec §2.1/§5.2.1/§5.2.2/T4；checklist |
| P2-1 | 交接/状态行统一 v13 | spec/tasks/checklist/topology/note |
| P2-2 | subtreeActivity spawn→runner-busy 出生宽限/unknown | spec §2.0.3/§5.2；tasks/checklist |
| P2-3 | subtreeActivity API 形状/source/IPC/preload | spec §5.2/§5.6 |
| P2-4 | kernel-only `affectedRuns=[]` + kernelOnly 非空例外 | spec §2.1/§5.3/T4；checklist |
| P2-5 | 顶层归因=终止事务；target run 归因在 affectedRuns | spec §2.1/§5.3 |
| P2-6 | `cancelBackgroundJobs` 注入 resolver/取消集合/返回值 | spec §5.1.1 |
| P2-7 | isRunning 与 nodeActivity 分离 | spec §2.0.3/§5.3/T12 |
| P2-8 | f34 边界（不消费 waiting；cherry gate 负责） | spec §5.3.1/§5.7；topology WP5；tasks M3/checklist CP4 |

### ⑤.12 T1 第十三轮（v14 P2 回修；警示放行）

| 项 | 处置 | 落点 |
|---|---|---|
| P2-1 nodeActivity 载体 | 删除二义；定案 renderer `deriveNodeActivity(runState,subtreeActivity)`；不改 run 状态机/`deriveProjections` 签名/`subagent_tree` 1.0.0；optional schema `nodeActivity` 仅派生投影 | spec §2.0.3/§5.3/§5.3.1/T12/T13 |
| P2-2 coerceLegacyState | 返回类型/9 态行为不变；`waiting_children` 仍 unknown；新增独立 `coerceNodeActivity`；调用点全部不改 | spec §5.3.1/§5.6；checklist T12 |
| P2-9 data-state | `data-state` 保留 run 9 态；新增 `data-node-activity`；T13 断言 `data-node-activity` | spec §2.0.3/T13；checklist/tasks |
| P2-3/4/5 | affected minItems 全 kernel-only 例外；nodeActivity 映射顺序；tree-leg kernel-only → `kernelOnlySessionIds` + `R-TREELEG-KERNEL-ONLY` | spec §2.1/§5.3/T4 |
| P2-6/7/8 | subtreeActivity API 统一；AUTH-UI/§4.2.1 ⑧/f14-F19 ack；checklist §五 调查档 | spec §5.2/§5.6/§十三；ledger；checklist |
| T1 结果 | **第十三轮 = 警示放行（P0=0/P1=0/P2=9）**；W0 可进，**冻结前清 P2-1/P2-2/P2-9**（本轮已清） | 本 note；spec §十二 |

## ⑥ 接续入口（可操作起点）

- **先读**：`spec.md §二`（裁决语义）/`§2.0`（run/turn）/`§2.0.1`（runId 不变式/受理快照）/`§2.0.2`（activity-scoped）/`§2.0.3`（waiting_children/subtreeActivity）/`§2.1`（root/K 分区/对账）/`§四`（T1–T13、T10/T11 选择器/API/命令、T13 waiting_children）/`§五`（接口/版本/root/run/record store）→ `§5.2.3`（terminalFacts 7 点）/`§5.3.1`（subagent_state 消费者）/`§5.7`（ERRATA）/`§十三`（授权）→ `topology.md §三/§四/§五`（冲突/令牌/组级层/独立集/证据目录）→ `tasks.md §二/§七`（台账/主线程项）→ `checklist.md §一/§六`（证据/停手）。
- **第一个实质动作**：**CP0**——四锚齐备后拉起 GN-004 T1 **复审**（对照物见 checklist §五，含 run 设计全文）；同时向人类/owner 呈报 **V2 核授权 / V1 契约（root+run/turn 条件式版本）/ V3 f34 ack+JOINT+重算 / V5 f27 F3-V10.3**。
- **未获授权/补列前不得**：改 `opencode/**`、改 `public/**`、写 `EurekaAgentService.ts` 的 f39-only 或 JOINT-F34 段、改 f34 guard、直写 module12（需 AUTH-UI/AUTH-TEST）。
- **回退**：删除 `.trae/specs/f39-unified-termination/**` + 变更档；产品零改动。

## ⑦ 终态处理

- 当前：**未终结、不可归档**。终态条件 = T1–T13 全满足 + S1–S10 + 双通道全绿 + GN-004 通过 + 人类 [V] + **主线程 G2 current-note 同步** → 标注「吸收完毕」，可归档。


---

## 2026-11-07 05:xx 现状对齐（run-state 通过；runId parity 任务卡死）

> 本节为 f39 当前断面，优先于上方历史段落；不宣称 f39 闭合。

### 1. 做到哪里

- **G-FIX-VERIFY（run-state）已交付**：T10 run-state、T11、T13 B 级、T13 root 级、LIVE-1/2/3 经 F40 适配器 PASS；module12 308 tests、cherry main 127 tests 经适配器 PASS。
  - 证据：`test_reports/f39/w7/fix_20261106/runstate_20261107/FIX_RUNSTATE_SUMMARY.md`
  - 关键值：T10 `data-run-id=run:session_1793978118441_d9mfzv4eu:1793988070116:1`（renderer 回合作用域）；T13 root waiting→completed，panel_reopened=false。
- **T10 main runId 逐字一致 = 未完成**：人类 2026-11-07 裁「要求主进程 runId 逐字一致」。runId parity 任务已开始：
  - `cherry_main_f39_runid` 经适配器 PASS（3.145s，39 tests，`orphans=[]`）。
  - 随后 `live/probe_t10_t11_t13_parity.py` / `probe_t13_root.py` **未落适配器证据**，任务被 **Task cancelled**，父会话长时间无反馈。无 `results.json`/`time_wall.json`/`summary.json`；T10 main runId parity 当前 **当前不可判定**。
  - dev-45 仍存活（vite 5218 / CDP 9378 / API 23378）；共享核 4096 / 桥 8770 / 人类 Cherry 23333 未变；未发现残留 probe 进程。
- **资源门**：`cherry_rb_t10t13`（≈1037MB）与 `cherry_typecheck_web`（≈1243MB）被默认 1024MB 判 `BLOCKED(resource)`；人类 2026-11-07 已批准本轮 `--rss-limit-mb 1536 --approval-ref USER-20261107-RSS-1536`，两项 **尚未复跑**。
- **代码现状**（相对 presnap）：`useClusterUsageInstances.ts` 15135B、`ClusterTreeTrigger.tsx` 73424B、`modules/模块12_集群树可视化/src/domain/state.ts` 9894B、`EurekaAgentService.ts` 418144B、`usageInstances.ts` 20090B；`ClusterTreeTrigger.tsx` / `EurekaAgentService.ts` 在 02:23 仍有写入，runId parity 代码可能为部分改动，未验证。

### 2. 为什么

- run-state 修复解决了「复用 child 无 running/runId 投影」；但 `data-run-id` 仍是 renderer 合成值，人类要求与主进程 `runIncarnations` 逐字一致。
- runId parity 探针绕过 F40 适配器直跑，且探针内同步调用（`kernel_map_status` / sqlite / `subtree_activity_of` / `cdp.eval`）没有逐调用超时；事件循环被阻塞时 `asyncio.wait_for` 无法触发，导致无限等待。
- 该事故为 **D-T2 器械/连接缺陷 + D-T4 时序敏感**，不是产品红/绿；不得写成 T10 FAIL。

### 3. 未闭合 / 残余

- f39 T10 main runId 逐字一致（需适配器重跑）。
- f39 cherry renderer-browser / web typecheck 1536 复跑。
- f39 最终闭合 / G2 current-note（主线程）。
- runId parity 探针 native progress + 逐调用超时改造。
- T13 root 证据已有；若 runId parity 改动影响 T13，需回跑确认。

### 4. 接续入口

1. 先完成锚点净化（本轮）。
2. 用 `test_reports/_harness/test_entry_adapter.py` 重跑 runId parity / T13 root；探针加 `PROGRESS` 与逐调用超时。
3. 用 1536 + approval-ref 复跑两项 heavy。
4. 回填本 note / checklist；再交 f39 收口与 G2。

### 5. 事故登记

- 事故档：`.trae/documents/20261107_模块0_f39runId探针卡死事故.md`
- 证据缺失目录：`test_reports/f39/w7/fix_20261106/runid_parity_20261107/live/`
- 已通过证据：`.../cherry_main_f39_runid/`、`.../runstate_20261107/**`

---

## 2026-11-07 06:xx T10 main runId parity 重跑（F40）

> 本节为最新断面；不覆盖上方历史，不宣称 f39 全局闭合。

### 1. 结果

- **T10 main runId 逐字一致 = PASS**（本次适配器 case `t10_t11_live3_parity_r1`，29.379s，exit 0，orphans=[]）。
  - 4 个样本 `dom_run_id == main_run_id`，值 = `run:session_1793978118441_d9mfzv4eu:1794000867528:2`；`mismatches=[]`。
  - 来源 = 主进程 `runIncarnations` 经 `clusterSubtreeActivity` IPC 投影；DOM `data-run-id` 逐字消费，未再合成。
  - 红先证：`T10_runid_parity_dom_vs_main` RED=`AssertionError: no sample where DOM runId == main runId`，GREEN=PASS，`non_tautological=true`。
- **T10 其余**：kernel B reactivated / same session / UI B present / reuse anchor+prefix / b_reuse / running state / no duplicate ids = 全 PASS。
- **T13 / LIVE2 / LIVE3 = PASS**：B waiting_children→completed 自动刷新，panel_reopened=false；idle subtree active=false；root 无永久 waiting（本次样本 `seen_root_waiting=false`）。
- **T11 本次子检查 = UNDECIDABLE（测试前置缺陷，不是产品红）**：预注入当前 scene 仅 root（`node_count_pre=1`），但 archive `history_count=11`、`current_turn_multinode=true`、origins isolated。`T11_turn1_origin_nodes` 误把「turn1 必须在当前 scene」当硬前置，属 D-T3 fixture/state pollution（前序 run 已把 turn1 归档）；**前次 T11 PASS（2 nodes）仍为有效历史证据，本次不据此判 T11 产品 FAIL**。
- **适配器状态与脚本 oracle 不一致（D-T1）**：脚本最终 `value=FAIL` 但进程 exit 0，适配器记 PASS；该 case 不能直接作为 T11/整体 PASS 证据。T10 parity 子项独立成立；脚本退出码与 T11 前置判定须修（本次不静默改绿）。

### 2. Heavy 复跑（1536 人类批准）

- renderer-browser split（4 文件分别经适配器，`--rss-limit-mb 1536 --approval-ref USER-20261107-RSS-1536`）：
  - `ClusterTreeTrigger` PASS（9.367s）
  - `ClusterTreeReuse.r5b` PASS（11.504s）
  - `terminalFacts.r8e4` PASS（4.768s）
  - `R4Integration.r4` **BLOCKED(resource)**（单独重试仍触发；actual child RSS ≈1529MB，未过 1536 门）
- `cherry_typecheck_web` **BLOCKED(resource)**：4 次尝试（含 `--singleThreaded` / `--composite false` / 去 composite）均在 1536 前触发；actual child RSS ≈1631MB；**不得升 1536，不得把 BLOCKED 改写 PASS**。typecheck web 既有 `TS2305@17` 基线红仍另列 R8。
- 结论：T10 parity 关闭；T11 前置/退出码为测试缺陷；R4Integration 与 typecheck web 为 1536 资源残余，不判产品红/绿。

### 3. 证据

- `test_reports/f39/w7/fix_20261106/runid_parity_20261107/adapter_t10_parity_r1/**`
- `.../rb_1536_split/ClusterTreeTrigger|ClusterTreeReuse|terminalFacts|R4Integration_retry/**`
- `.../typecheck_web_1536/**`、`.../typecheck_web_1536_r2/**`、`.../typecheck_web_1536_single/**`、`.../typecheck_web_1536_inc/**`

### 4. 接续

1. 修 `probe_t10_t11_t13_parity.py` 的 oracle→exit code 映射（PASS 0 / FAIL 1 / UNDECIDABLE 3）与 T11 前置判定（archive 可满足，不强制当前 scene）。
2. 对 T11 用专用 turn1→turn2 脚本或归档视图重跑；不得用本次 `T11_turn1_origin_nodes=false` 判产品红。
3. R4Integration / typecheck web 1536 残余登记；除非人类另行批准更高上限或改用分段类型检查，否则保持 BLOCKED。
4. f39 最终闭合仍待 T11 专用重跑、heavy 残余处置、G2。

---

## 2026-11-07 09:2x L-4（f39 窗口叶）T11 专用重跑 / D-T1 修复 / heavy 1536

> 本节为最新断面（append，不覆盖上方历史）；**不宣称 f39 闭合、不宣称 S5 闭合**。

### 0. 四锚已读（本叶）

- `spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + 本 `note.md`：**已读（2026-11-07 09:2x，dev-45 窗口）**。
- 另读：`test_reports/f39/w7/fix_20261106/runid_parity_20261107/**`、`test_reports/_harness/README.md`、`test_reports/f24gb/live_window/{README.md,live_ports.py,preflight_offset.py}`、`AGENTS §4.13/§4.16`。

### 1. preflight 45 = PASS

- 入口：F40 适配器（唯一测试入口），`preflight_offset.py --offset 45`，case/whole=120s，**4.396s**，PASS。
- 关键值：`instanceTag=dev-45` / `spectrumOffset=45` / pid `13256`；vite 5218 / cdp 9378 / api 23378 / kernel 4096 / bridge 8770；ports_owned_live / owner_matches_instance / human_cherry_untouched(23333=16492) / kernel_api / agent_api / route_agents / textarea_ready / madoka_eureka / provider_model_key = true；avail 15852MB / probe RSS 43.1MB / instance RSS 144.2MB。
- 证据：`test_reports/f24gb/live_window/preflight_45.json`；`test_reports/f39/w7/fix_20261106/runid_parity_20261107/preflight45_20261107/**`。

### 2. D-T1 修复（oracle→exit code 映射）+ 红先证

- 根因：`probe_t10_t11_t13_parity.py` 在 `value=FAIL`/`BLOCKED`/`UNDECIDABLE` 分支仍 `return 0`，适配器按 exit 0 记 PASS（false green）。
- 修复：新增 `live/oracle_exit_mapping.py`（**PASS=0 / FAIL=1 / UNDECIDABLE=3 / BLOCKED=3**；未知值保守 3）；parity / T11 两个探针均改为 `return exit_code_for(status)`；并在未过红先证/自检时把 PASS/FAIL 降为 **UNDECIDABLE**，不得把不可判定写成产品红/绿。两个探针的中间证据改为**每次运行的子目录**，避免覆盖历史。
- 红先证（F40 适配器）：`dt1_redgreen_20261107` **PASS 0.583s**；RED=`AssertionError: D-T1 counterfactual: FAIL->0 must be false`，GREEN=PASS，WIRING（两探针均 import+return `exit_code_for`）=PASS，`non_tautological=true`。证据：`.../dt1_redgreen_20261107/**`、`live/red_first_exit_mapping.json`。
- 反向验证（非伪绿）：`parity_rerun_20261107` 的 `value=UNDECIDABLE` 现在 **exit 3 → 适配器 FAIL**（`nonzero_exit:3`），不再被记 PASS。该次为 **D-T4 采样缺陷**（B run 仅约 1.5s，仅 1 个 parity sample，`main_run_id=null`，T10 runid 子项 green 断言失败 → 器械门判 UNDECIDABLE），**不是产品红**；T10 parity 的历史 PASS（4 samples exact）仍有效，待后续稳定采样重跑。

### 3. T11 专用 turn1→turn2 = PASS（真实 dev-45 会话）

- **D-T3 口径（本轮明确）**：新回合会把上一回合归档，因此 turn1 origin **以归档历史为准**（`origin != currentOrigin` 且该历史回合真实节点集含 child）；当前 scene 只有 root/或 root+reuse 都不再作为 T11 失败依据。`T11_turn1_origin_nodes` 由「current scene 节点数≥2」改为「归档 turn1 记录存在且含 child」。
- **r1 = UNDECIDABLE（测试缺陷，不是产品红）**：新 T11 helper 误在 dump 顶层读 `history`（实际在 `archive.history`），红先证 green 失败 → 器械门判 UNDECIDABLE（exit 3）。已修复 helper。
- **r2 = PASS**（F40 适配器，`t11_dedicated_20261107_r2`，**18.772s**，exit 0，12/12 checks）：
  - turn1 origin 记录 = `msg_1b16da149001YfWmZ1qWo4t1fi`，points = `[root, session_1793978118441_d9mfzv4eu, session_1793978119060_8c5n22ulk]`（turn1 origin nodes=true，turn2 后仍保留）；
  - turn2 reuse 实例 = `reuse:msg_1b3a085e4001eDeKmCEb5K3CyD:session_1793978118441_d9mfzv4eu`，`data-r9-usage-reuse=true`，`usageOrigin == archive.currentOrigin`（turn2 原点保留）；
  - current scene 无重复节点 id（child 仅 1 个渲染）；archive history=13、origins isolated、无 renderer exception；
  - 器械自检 PASS（DOM 锚点 / timeOrigin / 注入可在核检索到 / owner 一致）；红先证 non-tautological（RED=AssertionError，GREEN=PASS）。
- **旁证**：`parity_rerun_20261107` 的 T11 子检查 11/11 = true（同一 turn1 origin + turn2 reuse），但整案因 T10 D-T4 采样判 UNDECIDABLE，不据此改判。
- 证据：`.../t11_dedicated_20261107_r2/**`、`live/t11_dedicated/run_20261107T013018Z_r2/**`、`live/t11_dedicated/{results,summary,red_first,selfcheck}.json`。

### 4. Heavy（1536 人类批准范围内）

- renderer-browser 3 项复跑（F40，`--rss-limit-mb 1536 --approval-ref USER-20261107-RSS-1536`）：**ClusterTreeTrigger PASS 18.575s / ClusterTreeReuse.r5b PASS 15.412s / terminalFacts.r8e4 PASS 4.824s**，整轮 38.863s，exit 0。
- `R4Integration.r4` 复跑：**BLOCKED(resource)**（child RSS max **1517.672MB** + adapter 27.492MB > 1536；wall 19.3s；orphans=[]）；**不升 1536、不改写 PASS**。
- `typecheck web`：本轮未复跑；历史 4 次均为 **BLOCKED(resource)**（≈1631MB），**无 2G 审批** ⇒ 保持 **BLOCKED**，不写 PASS。
- 证据：`.../rb_1536_rerun_20261107/**`、`.../rb_R4_1536_rerun_20261107/**`、`.../typecheck_web_1536*/**`。

### 5. 残余 / 未闭合

- T10 main runId parity：历史 PASS 有效；本轮 parity 重跑因 D-T4 采样不足判 UNDECIDABLE，**建议后续增大采样窗口或延长 B run** 再复跑。
- R4Integration / typecheck web：1536 资源残余；除非人类批准更高上限或分段类型检查，保持 BLOCKED。
- f39 仍未闭合；G2 current-note 归主线程（本叶只读、未写）。
- **写面**：仅 `test_reports/f39/**`、`.trae/specs/f39-unified-termination/**`；未写 `current-note.md` / `public/**` / 产品码 / rules / 根 AGENTS / offset47/48；未新起 dev-45、未碰共享核 4096 / 桥 8770 / 人类 Cherry 23333。
- **资源/墙**：全部正式执行经 F40；case≤120s、whole≤120s、step/stall 30s；avail≥6144（最低约 10758MB）；未触发 >120s 未审批；RSS 超限仅发生在适配器自己的子进程树并被其清理（orphans=[]）。

---

## 2026-11-07 10:5x S-D3（W1 实现准备叶）静态收口包

> 本节 append，不覆盖历史；**不宣称 f39 / W1 / S5 闭合**。

### 0. 四锚已读（本叶）

- `spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + 本 `note.md`：**已读（2026-11-07 10:44–10:52，dev-45 窗口，只读）**。
- 另读：`s5-finalization/ledger/branch_gap_audit.md` f39 段 + §3.6；`test_reports/f39/**`（W0/W1/W2/W3/W7）；`test_reports/_harness/README.md`；W1 代码只读静态核对。

### 1. 关键发现（锚点 vs 地面事实）

- **W1 不是“未开始”**：WP1 核（`CancelBackgroundJobsResult` / session-parent 闭包 / `AbortResult.affectedSessionIds`）+ WP6 桥（U0 adapter/bridge 透传、child K 合并）**代码已落盘**；单测/HTTP/桥测试绿；dist 已重建（2026-11-06 21:58）。
- **V1 已落 public**：cluster_actions 2.0.0 / root 2.0.0 / state 1.2.0 / tree 1.0.0；Geass 落位校验 75/75。**V2 已登记**（advisory，账本仍 `awaiting_human`）且已实现。
- **T3/T4 有 direct-run live PASS**（`w7/live_20261105/case_t3_kernel_k.json` 3 层；`case_product_ui.json` T4），但**未经 F40 适配器** ⇒ 当前纪律下只能作行为证据，需适配器复跑。
- **T10**：main runId parity 4 samples exact PASS（`adapter_t10_parity_r1`）；run-state 重激活 PASS；**旧 record 查询仍缺**（`terminalRecordStore` 未落，属 W5-R）。**T11**：专用 `t11_dedicated_20261107_r2` 12/12 PASS。
- **heavy**：R4 child 1517.672MB + adapter 27.492 >1536 ⇒ BLOCKED；typecheck web 5 组证据均 BLOCKED（child 1513.125–1744.309MB）⇒ 不得写 PASS。
- **账本/文档缺口**：f39 `ledger/` 仅 `authorization/G-RUN/G-TURN`（G-KERNEL/G-CHERRY/G-TEST/closure 缺）；W1/W2/W3 产品码的 rules-6 变更档未见；§4.2.1 补列 / f27/f34 ERRATA 未做。

### 2. 产出

- 包：`.trae/specs/f39-unified-termination/ledger/s_d3_package.md`
  - W1 逐项模块/文件/接口/依赖/串并行/验收/回退 + “可先做 vs 需 V1/V2”；
  - T10/T11 证据归位（含 `checklist.md` 建议 append 文本）+ 仍缺复跑；
  - heavy 选项（接受 / 分段 / 1536 内复跑 / 提高上限禁止）；
  - G2 七字段前置表 + 可执行顺序。

### 3. 未闭合 / 接续

- W1 闭合：需 T3/T4 **适配器化**复跑（现只有 direct-run 行为证据）；V2-1/V2-2 与治理账本终态；rules-6 变更档。
- T10 整条：需 W5-R `terminalRecordStore` + 稳定采样（≥4 samples）。
- G2：主线程 closeout（本叶只读、未写 `current-note.md`）。
- **写面**：仅本 `note.md`（append）+ `ledger/s_d3_package.md`；未写 `current-note.md` / `public/**` / 产品码 / rules / 根 AGENTS / `checklist.md`；未启 dev、未碰共享核 4096 / 桥 8770 / 人类 Cherry 23333。
- **wall**：静态只读核查 + 写入 ≈8min（10:44–10:52）；单命令秒级；无 live / 无资源门触发 / 无 spawned 进程。

---

## 2026-11-07 11:0x S-D3b（W1 机器收口叶）适配器复跑 / V2 记录 / closure ledger

> 本节 append，不覆盖历史；**不宣称 f39 / W1 / S5 闭合**。

### 1. T3/T4 适配器化复跑（F40 唯一入口）

- **门**：`case=120s / whole=300s / step/stall=30s`；whole 300s 走 `--approved-overrun --approval-ref F39-SD3B-20261107`；未 >5min。
- **preflight**：`preflight_r2` PASS（5.826s）；dev-45 owner 当前 vite 692 / app(cdp+api) 13256 / kernel 9892 / bridge 11180；kernel owner 已由 3300 epoch 变更（他线重启），本叶只读 attach，未重启共享面；free 11622MB。
- **T3 最终证据**：`test_reports/f39/w1/adapter_20261107/t3_r2/**` = **PASS 17.451s（整轮 17.481s）**；`K_target=[ses_e4c0bc509ffeR1BBJ51W8TTgMO]`；`leaf_in_K=true`、`leaf_stopped=true`（3ms）、`target_in_K=false`。
- **T4 最终证据**：`test_reports/f39/w1/adapter_20261107/t4_r6/**` = **PASS 26.894s（整轮 26.921s）**；checks 12/12；`affected=leaf only`、`cascade=1`、`targetRunId=null`、`running_residue=0`。
- **测试缺陷归因（非产品红）**：T4 r1 STALL（probe 静默、无 heartbeat，D-T2）；r2/r3 FAIL（UI 投影未收敛就动作，fixture/D-T4）；r4 UNDECIDABLE（root 渲染滞后）；r5 UNDECIDABLE（panel 未开）。修正为 root 渲染等待 + 投影读回门 + tree-scoped residue + heartbeat 后 r6 PASS。r4 stray nonce 树（`F39U1794020279`）已 abort 清理。
- **T10/T11 归位**：T10 仅「main runId 逐字一致」子项 PASS（`adapter_t10_parity_r1` 29.379s，值 `run:session_1793978118441_d9mfzv4eu:1794000867528:2`）；probe 整案因 `T11_turn1_origin_nodes=false`（D-T3 fixture）product=FAIL，**不写 T10 整条 PASS/FAIL**。T11 `t11_dedicated_20261107_r2` = PASS（18.747s，12/12）。

### 2. V2-1 / V2-2

- `governance_query` 复核：`f39-v2-kernel-affected-ids-20261105` 仍 **`awaiting_human`**；未改账本、未伪造签发。
- V2-1 = 响应变体 `AbortResult {success, affectedSessionIds[], accepted?, targetSessionId?, confirmedAt?}`；`groups/session.ts:100-106,276-289`、`handlers/session.ts:272-305`；T3 真实返回该对象。
- V2-2 = resolver `sessions.children(parentID) → child.id`，沿 session parent 树 BFS 闭包；`run-state.ts:113-114`、`session.ts:945-953,990-1068`；T3 三层样本 K 含孙、孙停止。
- 记录落点：`ledger/authorization.md` V2 段（append-only）。

### 3. 文档 / ledger / heavy

- rules-6 档：`.trae/documents/20261107_模块0_f39W1收口.md`（`status=修复中`，未进入终态；四章 + 结果 + 三段交接）。
- closure ledger：`ledger/w1_closure_ledger.md`（W1-01~W1-25，逐项三值；**W1 未闭合**）。
- brief：`ledger/s_d3b_w1_brief.md`。
- heavy（1536，F40，未申 2G）：R4-7 **BLOCKED(resource)**（child 1526.918 + adapter 27.539 >1536；单条最大用例拆分不降峰）；R4-8 PASS 17.492s；R5 UX PASS 19.640s；R5 F1 PASS 17.530s；typecheck web **未复跑、保持 BLOCKED**（无 1536/≤300s 分段证据）。
- 证据：`test_reports/f39/w1/adapter_20261107/**`；全部 `orphans=[]`；最终 kernel busy=0。

### 4. 未闭合 / 接续

- W1 未闭合：V1/V2 治理终态仍 `awaiting_human`；T10 旧 record（W5-R）/稳定采样；T9 同帧；S3/S5/S4；heavy R4-7/typecheck；§4.2.1 补列 / f27/f34 ERRATA / JOINT-F34 / G-KERNEL/G-CHERRY/G-TEST ledger；GN-004 + 人类 [V]。
- **写面**：f39 `ledger/**` + `note.md`（append）+ `.trae/documents/20261107_模块0_f39W1收口.md` + `test_reports/f39/**`；未写 `current-note.md` / `public/**` / 产品码 / rules / 根 AGENTS；未重启共享核 4096 / 桥 8770；未启 dev。
- **wall**：2026-11-07 10:44–11:05（≈21min，含 live T3/T4 + heavy）；单案 ≤120s、whole ≤300s；资源门均过。

---

## 2026-11-07 11:1x S-D3c（W1 机器残余叶）T9/S3/S5/S4/T10 旧 record 静态收口

> 本节 append，不覆盖历史；**不宣称 f39 / W1 / S5 闭合**。

### 1. 范围 / 方法

- 只做静态 / 适配器 / 证据整理；**不跑 live、不改产品码**。四锚 + 本 note 相关原文已读（只读）。
- 写面：f39 `ledger/**` + `note.md` + `test_reports/f39/**`；未写 `current-note.md` / `public/**` / 产品码 / rules / 根 AGENTS；未碰共享核 4096 / 桥 8770。
- 证据落点：`test_reports/f39/w1/s_d3c_static_20261107/observability_and_gaps.md`；brief：`ledger/s_d3c_brief.md`；ledger 补记：`ledger/w1_closure_ledger.md` 末节（append-only）。

### 2. 逐项三值（本轮）

- **T9 同帧 = 当前不可判定**：历史 `case_t9_timing.json` = UNDECIDABLE(`modal_not_open`)；`results.json` T9-frame = UNDECIDABLE（O1）。静态：`ClusterTreeNode.tsx:145-151` 无 frameId；`ReceiptDrawer.tsx:196-199` 有 `data-frame-id`；`terminalFacts.ts` 有 frameId（服务层）。现有 probe 只判 receipt frameId + Δ≤200ms，未判 frameId 相等 / root 帧 / 对账。main 侧同帧按构造同源（`terminalContext.frameId` → `terminalProjection.frameId` → record）。缺口 = 增强 probe + live 前置（offset dev / 稳定 panel·root 绑定 / modal 可达 / receipt 自动消失前读取）。
- **S3/S5 = 核停止已证 / root record 投递未闭合**：历史 `case_s3_s5.json` 核 A/C 停止、会话保留；`root_record_delivered=false`。静态确认 root record 在 main 侧 `finalizeHumanGlobalStop` 已生产（`:6675-6693`、`rootTerminalRecords`），但全 src 无 preload/IPC 投递给 renderer（`getRootTerminalRecord` 仅测试导出；abort IPC `sessionStreamIpc.ts:380-401` 只回 `{success:aborted}`）。归 W2/W3（AUTH-CH）；本叶不改。
- **S4 = 当前不可判定**：stop 按钮 → `agentSessionStream.abort`（`AgentSessionInputbar.tsx:408`、`AgentSessionMessages.tsx:416,537`）→ `finalizeHumanGlobalStop`；非根 `EurekaAgentService.ts:6655` 直接 `return null`（cascade 已做、不产 subtree record）；`terminateClusterNode` 可产非根 record 但该按钮不调用它 → 静态不一致嫌疑。live 未执行，不判红/绿。
- **T10 旧 record = 未闭合 / 当前不可判定**：`terminalRecordStore` 在 `cherry-studio-v1.9/src` 与 `modules/` 均 0；`getByFrameId`/`recordHistory` 无实现；现存仅 `clusterTerminateResults`（256 幂等表）与 `rootTerminalRecords`（根停止 Map）。外部依赖 WP8-R / W5-R（AUTH-CH + G-RUN + JOINT-F34 + 人类）；不伪造。
- **heavy 保持**：R4-7 BLOCKED(resource)（child 1526.918 + adapter 27.539 >1536；wall 24.047s；avail min 9540.8MB）；typecheck web BLOCKED（未复跑；历史 child 1513.1–1744.3MB）；未申 2G、未改 1536 口径、未把 BLOCKED 写 PASS。

### 3. 未闭合 / 接续

- T9：增强 probe（读渲染层 fact / IPC 帧 frameId）→ F40 复跑；不得以 DOM 不可观测判红。
- S3/S5：renderer root record 投递通道（W2/W3，AUTH-CH）落地后再 live。
- S4：live 子会话视图停止；先确认 record 子项与 spec 映射（可能需产品修改）。
- T10：等 WP8-R / W5-R `terminalRecordStore`。
- 治理：V1/V2 治理终态、GN-004、人类 [V]、G2 仍归主线程 / 人类。
- **wall**：2026-11-07 约 11:08–11:15（静态只读 + 文档，≈7min）；无 live、无 spawn、无资源门触发；起始 avail ≈10788.6MB（≥6144MB）。


---

## 2026-11-08 06:40 W7-3（f39 投递 / recordStore / S4 修复 + live）

> 本节 append，不覆盖历史；**不宣称 f39 / W1 / S5 闭合**。四锚 + w7_2/w1/s_d3c brief + note 已读。

### 1. 工程过程

- 修复：main→renderer `agent-session-stream:terminal-record` 推送（`emitTerminalRecord` / preload `onTerminalRecord` / renderer bridge）；`finalizeHumanGlobalStop` 在途去重 + abort 前 busy 快照 + target kernel id 解析；`terminalRecordStore`（get/list/getByFrameId、retention 256、no-overwrite、target fallback 索引）；子会话视图 stop 改 `terminateNode(child,'subtree')` + `clusterSubtreeActivity` 门 + `[data-stop-child]`；W7-2 S4 fixture 改走详情卡 `[data-jump-session]`。
- live（offset 45；F40 case≤120/whole≤300/stall 30；`--approval-ref W73-20261108`）：preflight PASS 2.67s；S3/S5 PASS 18.959s；S4 PASS 18.699s；T10 store 子项 PASS 23.073s。
- 静态：`typecheck:node` / `typecheck:web` = EXIT 0；通道 A vitest 子集（main/renderer）均 BLOCKED(resource)（child 1248.4MB / >1024；未申 1536）。

### 2. 交接状态

- **S3/S5 = PASS**（root record 可经 preload store 查询；root+C fact 同 frameId；running residue=0）。
- **S4 = PASS**（真实卡片跳转进入子会话视图；B/C 停止；`TerminalRecord(scope=subtree)`；C fact；DOM residue=N/A 因集群面板随子视图关闭）。
- **T10 = store 子项 PASS**（get/list/getByFrameId 同 record；二次 no-op 不覆盖旧 record；renderer facts 保留）；**T10 整条（新 run 重激活）未执行**。
- 残余：root/子树 record 的 `targetRunId` 本批为 null（target idle / mapping 未解析，spec 可选）；vitest 子集 BLOCKED；V1/V2 / GN-004 / 人类 [V] / G2 归主线程。
- 证据：`test_reports/f39/w7_3/{preflight.json,case_s3_s5.json,case_s4.json,case_t10_store.json,cleanup.json,evidence/**}`；brief = `ledger/w7_3_live_brief.md`；变更档 = `.trae/documents/20261108_模块0_f39W73投递与recordstore修复.md`。

### 3. 最终结果 / 清理

- 清理：`cleanup_sessions.py`（F39% 测试会话，busy_after=[]）；`cleanup_dev45.py`（launcher 39348 PID /T /F + 实例端口 owner）；5218/9378/23378 FREE；共享 4096(9892)/8770(24132)/23333(16492) W7-3 前后一致；offset 45 已释放。
- wall：06:31–06:40（启动+preflight+4 案+清理）；单案均 ≤23.1s；renderer crash 0。

---

## 2026-11-08 PL-REC（落账叶）· D-PL-2：f39 V1/V2 人类确认终态

> **性质**：落账 append（不改产品码 / `public/**` / `current-note.md` / 用户 `DECISION_SHEET.md` / rules）；**不宣称 f39 / W1 / S5 闭合**。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + 本 `note.md` + `ledger/{w1_closure_ledger,authorization,w7_4_live_brief}.md`（2026-11-08）。

### (1) 裁决

- **D-PL-2（人类 2026-11-08）**：**f39 V1/V2 = 确认终态**。
- 覆盖面（对齐 spec §七 [V] 节点）：
  - **V1 = 契约冻结 [V]**：`f39-v1-cluster-actions-2.0.0-20261105`（`subagent_cluster_actions` 2.0.0 / `root_terminal_record` 2.0.0 / `subagent_state` 1.2.0 / `subagent_tree` 1.0.0；public 落位 75/75）。
  - **V2 = 核授权 [V]**：`f39-v2-kernel-affected-ids-20261105`（V2-1 `AbortResult{affectedSessionIds[]}` / V2-2 `cancelBackgroundJobs` session parent 树闭包；实现 + T3 适配器 PASS）。
- **确认终态 = 治理账本原 `awaiting_human` → 人类确认终态**；确认动作归人类，本叶只落账、不伪造签发。

### (2) 交接状态（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| V1 契约治理终态（W1-22） | **人类确认终态（D-PL-2）** | `authorization.md` V2-1/V2-2 段；`w1_closure_ledger.md` W1-22（测量时点 `awaiting_human` 原文保留） |
| V2 核授权治理终态（W1-01b） | **人类确认终态（D-PL-2）** | `authorization.md` V2-1/V2-2 段；`w1_closure_ledger.md` W1-01b |
| f39 / W1 整体（W1-25） | **未闭合** | 见 §(3) 残余；V1/V2 确认 ≠ 支线闭合 |
| GN-004 / 人类 [V]（f39 整体）/ G2 | **未取得 / 归主线程** | 本叶不代签 |

### (3) 未闭合 / 残余（显式）

- **不因 D-PL-2 改变**：W1-12 T10 旧 record / W1-13 稳定采样 / W1-16 T9 同帧 / W1-17 S3-S5 / W1-18 S4 / W1-19 R4-7 / W1-20 typecheck web / W1-23 §4.2.1+ERRATA / W1-24 GN-004+人类 [V] / W1-25 整体。
- **`w1_closure_ledger.md` 的 W1-01b / W1-22 原文保留为测量时点记录（本叶未改该文件）**；终态确认以本次人类裁决 + 本 note 为准。
- W7-4 T10 整条 PASS（`ledger/w7_4_live_brief.md`）只作该案证据，不含 f39 全绿含义。

### (4) 最终结果

- 落账点：本节 + `tasks.md`（append）+ `checklist.md`（append）+ `decision_reconciliation/{DECISION_ALIGNMENT.md,pl_record.md}`。
- **未写**：产品码 / `public/**` / `current-note.md` / 用户 `DECISION_SHEET.md` / rules。


<!-- S5-GLOBAL-20261113 -->
## 人类门材料（append-only，2026-11-13）

- 材料：`test_reports/s5_global_20261113/human_gates/f39.md`（5 待裁 / 15 选项 / 16 证据）。
- 事实校正：V1/V2 已由 D-PL-2（2026-11-08）确认终态，不再待裁；剩 V3/V5/V4 + JOINT-F34 + f34 N6/N13。
- 三值：材料完成；裁决未开始；f39 未闭合。

<!-- S5-PARALLEL-20261113 -->
## 人类门材料 · 独立复核（append-only，2026-11-13）

- 叶 task_id：`ses_e2dd1df57ffes07hE6Lo1WLo1V`（S5-PARALLEL E4）。
- 44 项 / 129 选项独立复算一致；本支线 5 项 / 15 选项；证据存在率 100%。
- stale 校正：V1/V2 已由 D-PL-2（2026-11-08）确认终态，不重开；WP3/4/5 写 cherry 与 f34 交错段仍禁止开启。
- V2 五件仍 `awaiting_human`（5/5），`public/schema/prokaryon/` 不存在；治理可达，状态未变。
- 证据：`test_reports/s5_parallel_20261113/human_gates/**` + `v2_state/**`；组账 `LEDGER.md §五`。
- 三值：材料完成；裁决未开始；f39 未闭合。
