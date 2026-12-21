---
timestamp: "2026-10-24 00:55:00"
issue_id: "模块0-20261024-R2R3-G3"
status: "已完成（G3 数据层 + round-2 生产接线收口；R3 组结论见 §7/§10；不宣称 W1-β 闭合）"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/clusterTree.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/turnArchive.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/governanceGroup.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/subagentSpec.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/hooks/agents/useChildSessions.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/R3TurnOrigin.r3.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/R3GovernanceGroup.r3.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/R3TruncationOrphan.r3.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/clusterTree.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/SessionService.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/hooks/agents/useRootInputId.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/rootInput.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/types/agent.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/api/agent.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/api/__tests__/agent.test.ts"
affected_modules: ["模块0", "模块8"]
---

# G3「回合/治理」组级交付报告（W1-β / R2∥R3）

> **性质**：G3 group lead（子代理承载）交付物。三个叶已并行完成；`clusterTree.ts` 由 lead **单点**写入。**本文件不宣称 W1-β / R3 组完全闭合**——数据层判据已绿，生产接线与 UI 消费仍有显式残余（§6）。
> **结论级别**：R3-1/R3-2/R3-3 数据层 = **已闭合（组内口径）**；生产 Trigger 注入 / R4-5 UI = **未闭合**；`typecheck:web` 整仓红 = **G2 并行在飞（非 G3）**（§5.3）。

---

## 1. 组级契约（本组实现口径）

### 1.1 H3=D 因果原点（R3-1）

- **不存** `turnKey` / `turn_key` / `round_*`（全文件扫描 0 命中；负例断言在 R3 测试内）。
- `originInputId` = 根用户输入消息 id；后代 spawn **只继承**；缺失显式 `null` + `originSource='unassigned'`（**禁止伪造**）。
- `originSource ∈ {root_input, spawn_inherited, synthetic_inherited, derived, unassigned}`；`derived` **必须带可复算 evidence id**，否则 fail-closed 为 `unassigned`。
- root synthetic continuation：继承原点、`syntheticContinuation=true`、`newTurn=false`；**只有 root 可为 true**，子节点一律 false。
- `newTurn` 为纯派生视图（原点相对父发生变化才 true），**不存储**。
- 归档：按 `originInputId` 分组；`created_at` **只作 history 排序辅助**；跨原点 id 交集必须 0（fail-loud）；快照深拷贝 + 递归冻结，live 变更不回写历史。
- M0/M1/M2 **数据面映射**（UI 归 R4-5）：M0（当前回合缩略拓扑）= `currentTurn` + `createTurnSnapshot(vm)`；M1（历史行缩略拓扑）= `history[].snapshot`；M2（回合拓扑图）= `replay`。缩略图「无节点/无标签」是 UI 约束，本批只保证数据面只读快照可用。

### 1.2 C4 治理聚合（R3-2）

- 三族 `Geass / Homura / GN-004` + **`unknown` 单列**；`unknown` **绝不归 Homura**。
- 族判定优先级：显式 `governance_type/governanceType` > `source==='governance'` > 治理 role（**role 只判成员、不推断族**）。
- `absDepth` = 树绝对深度；`relDepth = absDepth − 该族最小 absDepth`（≥0）。
- 业务/治理分列：`main` 由 `partitionClusterTree` 派生（治理节点及其后代剔除、stats 重算、root 永不剔除）→ **主树零治理节点**。

### 1.3 C3 截断/孤儿（R3-3）

- BFS 上限 64（`MAX_SUBTREE_NODES`）**显式**：`omitted`（因上限丢弃的已观测行）+ `truncated`。
- 空串/空白/null/错父行 → `orphans`（fail-loud 可见），**不进入 childSessions、不入队、不静默挂根**。
- 计数守恒：`seen === childSessions.length + omitted + orphans.length`（重复 id 去重后不重复计 seen）。
- `clusterTree` 侧：空串 parent 不再被当作 `null` 根，保留悬挂父 + `clusterTreeDiagnostics().orphans` 可见。

---

## 2. 子代理 task_id（逐字，来自 task 工具返回）

| 叶 | subagent_type | actual_agent_id | 第二落点 | 状态 |
|---|---|---|---|---|
| R3-1 | `general` | `ses_e9666cd37ffeANmJ7YE5vHO3XZ` | `test_reports/f27/r2r3/g3/r3_1/` | 已完成（lead 复查 + 合并批通过） |
| R3-2 | `general` | `ses_e9666a663ffeV3s1caJuxKp8Te` | `test_reports/f27/r2r3/g3/r3_2/` | 已完成（lead 复查 + 合并批通过） |
| R3-3 | `general` | `ses_e966684bcffe7jR2dXgEnzzP6y` | `test_reports/f27/r2r3/g3/r3_3/` | 已完成（lead 复查 + 合并批通过） |

> 逐字登记另存：`test_reports/f27/r2r3/g3/TASK_IDS.md`。主线程 `.trae/documents/20261024…md` §六台账由主线程回填（G3 写面不含 `.trae/documents/`）。

---

## 3. 改动清单（file:line）

### 3.1 Lead 单点 merge（`clusterTree.ts`，唯一写者）

| 位置 | 内容 |
|---|---|
| `clusterTree.ts:74` | `ClusterOriginSource`（5 值封闭枚举） |
| `clusterTree.ts:82` | `ClusterNodeOrigin`（内部派生结果） |
| `clusterTree.ts:90` | `ClusterTreeNodeVM` 增 `originInputId / originSource / syntheticContinuation / newTurn` |
| `clusterTree.ts:149` | `ClusterOriginEvidence`（derived 证据 id 面） |
| `clusterTree.ts:156` | `BuildClusterTreeInput` 增 `rootInputId / originOf / rootSyntheticContinuation` |
| `clusterTree.ts:281` | `resolveOrigin`：root_input / spawn_inherited / synthetic_inherited / derived（带 evidenceId）/ unassigned；newTurn 派生 |
| `clusterTree.ts:371` | 节点构造写入 origin 四字段（additive） |
| `clusterTree.ts:419` | `partitionClusterTree`（业务/治理分列；root 保留；stats 重算） |
| `clusterTree.ts:460` | `clusterTreeDiagnostics`（unassigned / orphans / total；不新增 VM 顶层字段） |
| 空 parent 处理（`buildClusterTree` 登记段） | 空串/空白 parent 保留为悬挂父 `''`（不 `null` 挂根）→ C3 fail-loud |

### 3.2 R3-1（叶 A）

| 位置 | 内容 |
|---|---|
| `turnArchive.ts:23` | `TurnArchiveError` |
| `turnArchive.ts:31-74` | `TurnArchiveRecord / TurnGroupVM / TurnArchiveVM / BuildTurnArchiveInput` |
| `turnArchive.ts:95` | `deepFreezeTree`（深拷贝 + 递归冻结） |
| `turnArchive.ts:128` | `createTurnSnapshot`（origin 分组 + 只读快照） |
| `turnArchive.ts:182` | `buildTurnArchive`（当前回合/历史/回放/unassigned；跨原点交集 fail-loud；createdAt 仅排序） |
| `SessionService.ts:539/563` | `listChildSessions` 返回 `created_at`（排序辅助；origin 不依赖） |
| `SessionService.test.ts:528-550` | 期望补 `created_at`；**旧期望原文注释保留**，其他断言未削弱 |
| `R3TurnOrigin.r3.test.ts` | 19 用例（含 6 条反事实 RED） |

### 3.3 R3-2（叶 B）

| 位置 | 内容 |
|---|---|
| `governanceGroup.ts:24` | `GOVERNANCE_FAMILIES`（固定四族顺序） |
| `governanceGroup.ts:27` | `normalizeGovernanceType`（geass/homura/gn004/unknown） |
| `governanceGroup.ts:55` | `governanceFamilyOf`（unknown 不归 Homura；role 不推断族） |
| `governanceGroup.ts:65-102` | `GovernanceMemberVM / GovernanceGroupVM / GovernanceGroupVMResult` |
| `governanceGroup.ts:121` | `buildGovernanceGroupVM`（rel/abs 深度、四族分组、main 经 partition、unknownFamilyIds） |
| `subagentSpec.ts:172` | `normalizeAgentKey` 加性导出（行为零变化） |
| `R3GovernanceGroup.r3.test.ts` | 23 用例（含 4 条反事实 RED + 器械自检） |

### 3.4 R3-3（叶 C）

| 位置 | 内容 |
|---|---|
| `useChildSessions.ts:25` | `MAX_SUBTREE_NODES` 导出 |
| `useChildSessions.ts:28-43` | `ListChildSessionsFn / ChildSessionBfsResult` |
| `useChildSessions.ts:50` | `collectChildSessionsBfs`（visited / fail-soft / orphan 判定先于收集 / omitted / truncated / seen） |
| `useChildSessions.ts:100-202` | hook 加性返回 `{omitted, truncated, orphans}`；F5 / F20 / E19 三条订阅路径逐字未改 |
| `R3TruncationOrphan.r3.test.ts` | 20 用例（含 4 条反事实 RED） |

---

## 4. 红先证（RED → GREEN，非恒真）

| 对象 | RED 证据 | GREEN 证据 |
|---|---|---|
| R3-1 turnArchive | 模块不存在 → 收集期 `Failed to resolve import`；`r3_1/red_renderer_browser.log` | 19/19；`r3_1/green_renderer_browser.log` |
| R3-1 SessionService.created_at | 旧 `toEqual` 不含 `created_at`（测试更新前红；旧期望注释保留） | main 38/38；`r3_1/green_main.log` |
| R3-2 governanceGroup | 模块不存在 → 收集期失败；`r3_2/red_no_impl.log` | 23/23；`r3_2/green_full.log` |
| R3-2 subagentSpec 回归 | — | 21/21；`r3_2/green_subagentSpec_regression.log` |
| R3-3 useChildSessions | `collectChildSessionsBfs` 不存在 / `omitted/truncated` undefined → 20/20 红；`r3_3/red_truncation_orphan.log` | 新文件 + 既有 hook 回归 28/28；`r3_3/green_final_instructed_cmd.log` |
| Lead clusterTree origin | R0-2 旧基线 24 failed（含 R0RED-CORE-C1-01..04 红）；`test_reports/f27/red/logs/red_batch_all_after_yfix.log` | R0RED H3 8/8 绿（本批 `merge/final_browser_merged.log`） |
| Lead clusterTree partition/diagnostics | 新用例内置反事实断言（`expect(() => expect(wrong).toBe(...)).toThrow()`） | clusterTree 35/35（32 旧 + 3 新）；`merge/renderer_clustertree_after_lead_tests.log` |
| R3-3 typecheck 器械自检 | 临时注入类型错误 → rc=2（`r3_3/typecheck_web_red_probe.log`），已 md5 还原并复绿 | `r3_3/typecheck_web_after_probe.log` |

> 每个 R3 测试文件内均保留反事实 RED 用例（判据非恒真），不是只靠「模块不存在」的收集期红。

### 4.1 验收映射（merged_plan A10/A11 / B5/B6）

| 验收 | 本批覆盖 | 说明 |
|---|---|---|
| **A10** `clusterTree.turns`（纯函数） | R3TurnOrigin 19/19 + lead clusterTree merge 3/3 + R3TruncationOrphan 20/20 | origin 分组 / 归属 spawn 原点 / unassigned 显式 / 65+ 行 / 不存 turnKey |
| **A11** `clusterTree.governance`（纯函数） | R3GovernanceGroup 23/23 | 三族均出现 / 主树零治理 / rel·abs 深度 / 业务 stats 不含治理 / unknown 不归 Homura |
| **B5 / B6**（MDLT 真实 dev） | **本批不跑** | 通道 B 归 R5；本批只交付其数据层判据（B6 的「治理节点不在主树/计数/深度」已在纯函数层覆盖），**不得当 MDLT 通过** |

---

## 5. 合并批复跑（G3 lead 亲跑）

### 5.1 最终合并批（单一证据集）

| 批 | 命令（`node.exe node_modules/vitest/vitest.mjs run …`） | rc | Test Files / Tests | 墙钟 | 日志 |
|---|---|---|---|---|---|
| browser | `--project renderer-browser`：R0RedH3Origin + R3TurnOrigin + R3GovernanceGroup + R3TruncationOrphan + useChildSessions.test + ClusterTreeStateIntegration.r1 | **0** | **6 / 84 passed** | 10.8s | `merge/final_browser_merged.log` |
| renderer | `--project renderer`：clusterTree.test + subagentSpec.test + useChildSessions.e19.test | **0** | **3 / 59 passed** | 5.3s | `merge/final_renderer_merged.log` |
| main | `--project main`：SessionService.test | **0** | **1 / 38 passed** | 4.9s | `merge/final_main_sessionservice.log` |
| 附加回归 | `--project renderer-browser`：clusterIso + ClusterTreeViewport + ClusterTreeTrigger + ClusterTreePanel.f27b1 + ClusterTreeArbitration + ClusterTreePanelF6 | **0** | **6 / 36 passed** | 7.1s | `merge/browser_clustertree_regression.log` |

合计：**16 文件 / 217 用例通过**（去重口径见上表；各批独立，禁止当全量重复计数）。

### 5.2 typecheck（G3 合并批时点 + 最终时点，显式记录并发漂移）

| 时点 | 腿 | 命令 | rc | 结果 | 日志 |
|---|---|---|---|---|---|
| G3 合并批（~00:54） | `typecheck:node` | `tsgo --noEmit -p tsconfig.node.json --composite false` | **0** | 0 error | `merge/typecheck_node.log` |
| G3 合并批（~00:54） | `typecheck:web` | `tsgo --noEmit -p tsconfig.web.json --composite false` | **2** | 13 error，全部非 G3 | `merge/typecheck_web.log` |
| 最终（~01:02，G2 继续落码后） | `typecheck:node` | 同上 | **2** | 2 error（`EurekaAgentService.f27ClusterActions.test.ts`，G2） | `merge/final_typecheck_node.log` |
| 最终（~01:02） | `typecheck:web` | 同上 | **2** | 12 error，全部非 G3（数量随 G2 编辑漂移） | `merge/final_typecheck_web.log` |

> **G3 自身判据（两次时点一致）**：`turnArchive / governanceGroup / useChildSessions / clusterTree / subagentSpec / R3* / SessionService` 的 **G3 type error = 0**。`typecheck:node` 在 G3 合并批时点 **rc=0**；最终 rc=2 由 G2 并行新增的 `EurekaAgentService.f27ClusterActions.test.ts` 引入（`TerminalRecord` 转换），**非 G3 回归**。

### 5.3 typecheck 红的归因（G2 并行在飞，非 G3 回归）

最终错误全部落在 **G2 写面 / G2 变更的消费面**，**0 个**落在 G3 文件：

| 文件 | 错误 | 归属 |
|---|---|---|
| `ClusterTreeCanvas.tsx:108` / `ClusterTreeNode.tsx:139` | `sendParentMessage` 已从 `ClusterTreeActions` 移除（G2 R2-1） | G2 需同步旧消费面 |
| `R0RedF2ClickV103.r0red.test.tsx:60` | 同上（R0 旧测试夹具仍写 `sendParentMessage`） | G2 / R0 旧测试同步 |
| `R0RedH2Terminate.r0red.test.tsx`（5 处） | `reasonCode: string` / `ClusterTerminateResult → Record` 转换 | G2 类型收紧的旧测试同步 |
| `R2TerminateAction.r2.test.tsx:119/149/221` | `reasonCode: string` 不匹配 `TerminalReasonCode` | G2 自身新测试 |
| `useClusterTreeActions.test.tsx:74` | 同上 | G2 |
| `EurekaAgentService.f27ClusterActions.test.ts:127/158`（node） | `TerminalRecord → Record<string, unknown>` 转换 | G2 自身新测试 |

- **判据**：`Select-String final_typecheck_*.log -Pattern "turnArchive|governanceGroup|useChildSessions|clusterTree|subagentSpec|R3…|SessionService"` → **0 命中**。
- **处置**：G3 不改 G2 文件（写面隔离）；G2 收口后由主线程复跑两腿。**不得**把此红计为 G3 回归，也不得因此宣称 G3 全绿。

### 5.4 写面审计（G3 窗口 2026-10-24 00:25 起）

| 路径 | 结论 |
|---|---|
| `public/**`、`.trae/specs/**` | 00:25 后 **0 文件改动**（更早的 22:11–22:28 改动属 R0/G0 s0601 与主线程预登记，非 G3） |
| `AGENTS.md` | mtime 2026-10-21，未改 |
| `current-note.md` | mtime 2026-10-24 00:09，早于 G3 写窗（主线程预登记） |
| `vitest.config.ts` | mtime 2026-10-24 00:22，早于 G3 写窗（主线程预登记） |
| `opencode/**` | 未改（递归审计 clean） |
| G3 生产/测试文件 | mtime 00:28–01:02，与 §3 清单一致 |

---

## 6. 残余 / 当前不可判定（显式）

1. **【round-2 已收口】** 生产 Trigger 未注入真实根输入 id：`ClusterTreeTrigger.tsx` 现已经 `useRootInputId` 注入当前会话最后一条 user 消息的 `Message.id`（真实来源；取不到 ⇒ `unassigned`，不伪造）。见 §10。
2. **【round-2 已收口】** `created_at` 渲染层投影缺口：`ChildSessionEntitySchema` 已收录可选 `created_at`，`api/agent.ts` safeParse 不再剥离（契约投影测试在案）。origin 分组仍**不依赖** created_at，仅作 history 排序辅助。见 §10。
3. **`turnArchive` / `governanceGroup` 尚无生产 UI 消费者**：本批只交付 VM/数据面；M0/M1/M2 归档卡、治理 dock、`[data-gov-node]=0` DOM 判据归 R4-5（UI），本批**不冒充实测**。
4. **治理子树剔除假设**：`partitionClusterTree` 剔除治理节点及其后代。若出现「治理节点下挂业务子节点」，该业务子节点会随子树剔除且不进入 groups（现实形态中治理节点为叶）；本批未构造该畸形夹具，登记为边界未覆盖。
5. **`useChildSessions.e19.test.tsx` 不在 `renderer-browser` 白名单**（预登记既有缺口，G3 禁改 `vitest.config.ts`）：指定 browser 命令下被静默排除（`No test files found` 已取证）；已以 `--project renderer`（jsdom）替代跑通 3/3（`r3_3/e19_renderer_jsdom_probe.log`），**替代覆盖 ≠ 共享面执行**。若需 browser 正式覆盖，主线程需把该文件加入 include。
6. **`truncated` 语义**：当前实现队列必抽干，`truncated` 实际由 `omitted>0` 驱动；若未来改为「达上限即停止展开」，代码已保留 `queue.length>0` 判据。
7. **未跑**：MDLT / CDP / 真机 / 共享核·桥·dev 重启（本批禁）；无 UI/视觉证据。W1-β 其余组（G2/G4/G5）与 f34/f36 未在本报告内。

---

## 7. R3 组结论（交主线程）

| 工作包 | 数据层 | 证据 | 结论 |
|---|---|---|---|
| **R3-1 origin/归档 VM** | 绿 | R0RED H3 8/8 + R3TurnOrigin 24/24（round-2 含接线 + hook）+ SessionService 38/38 | **组内闭合**；生产 Trigger 注入 = **已收口**（§10.1） |
| **R3-2 治理聚合** | 绿 | R3GovernanceGroup 23/23 + subagentSpec 21/21 | **组内闭合**；UI dock = 未闭合（§6-3） |
| **R3-3 截断/孤儿** | 绿 | R3TruncationOrphan 20/20 + 既有 useChildSessions 含 e19 回归 | **组内闭合**；browser 白名单缺口（§6-5） |
| **Lead clusterTree merge** | 绿 | clusterTree 35/35（旧 32 + 新 3）+ 6 文件 36/36 consumer 回归 | **additive merge 完成**；无终止/状态语义改动 |
| **typecheck** | round-2 最终 node/web 均 **0 error** | §10.3 | **两腿全绿**（round-1 的 G2 并发红已随 G2 收口消失） |

**不得宣称 W1-β 闭合**：本报告只覆盖 G3 数据层；R4 UI、R5 双通道、G2 终止、f34/f36 均未由本组闭合。

---

## 8. 回退方案

- **改前快照（权威）**：`test_reports/f27/r2r3/snapshots/pre/g3/manifest.json` + `SNAPSHOT.md`（相对路径 + SHA256 + absent 标记）。
- **改后快照**：`test_reports/f27/r2r3/snapshots/post/g3/manifest.json` + `SNAPSHOT.md`（用于核对与增量回退）。
- **回退动作**：按 pre manifest 逐文件还原；新建文件（turnArchive/governanceGroup/3 个 R3 测试）删除即可；`clusterTree.ts` / `subagentSpec.ts` / `SessionService.ts` / `useChildSessions.ts` / 两个旧测试按 pre SHA256 还原。
- **禁止**用 git 回退（本仓无有效 commit 跟踪）。

---

## 9. 三段交接

- **(1) 工程过程**：读取 R2R3 批档 / M13 契约 §2.1/§4/§5 / R0_RED / w1b §2.2 / V10.3 NOTES+addendum / 生产现状 → lead 先落 `clusterTree.ts` 共享契约面（origin + partition + diagnostics）并跑 R0RED H3 8/8 绿 → 并行三叶（turnArchive / governanceGroup / useChildSessions）→ 逐叶复查 → lead 加 3 条 merge 用例 → 合并批（browser 84 / renderer 59 / main 38 / consumer 36）→ typecheck（G3 error=0；node 合并批时点绿、最终因 G2 新增红；web 红归 G2）→ 快照 + 本报告。
- **(2) 交接状态**：R3-1/R3-2/R3-3 **数据层已闭合（组内口径）**；**round-2 已收口**生产 Trigger 注入与 `created_at` 渲染层投影（§10）；R4 UI dock/归档卡 = **未闭合**；round-2 最终 `typecheck:web` / `typecheck:node` 均 **0 error**。**G3 不宣称 W1-β 闭合。**
- **(3) 最终结果**：新增 `turnArchive.ts` / `governanceGroup.ts` / `rootInput.ts` / `useRootInputId.ts` / 3 个 R3 测试；修改 `clusterTree.ts`（additive）、`subagentSpec.ts`（加性导出）、`useChildSessions.ts`（加性返回面 + 显式截断/孤儿）、`SessionService.ts`（created_at）、`ClusterTreeTrigger.tsx`（根输入注入 + 诊断锚）、`types/agent.ts`（created_at schema）、`api/agent.ts`（消费点注释）；旧测试仅 `clusterTree.test.ts`（形状扩展 + 3 条 R3 merge 用例）、`SessionService.test.ts`（created_at，旧期望注释保留）、`ClusterTreeTrigger.test.tsx` / `ClusterTreeStateIntegration.r1.test.tsx`（加性 hook mock）按契约扩展，**无静默削弱**。子 task_id 逐字见 §2 / `TASK_IDS.md`。

---

## 10. G3 round-2：生产接线收口（2026-10-24 续批）

> 同一 G3 group lead、同一 task_id 续接。仅收口 round-1 登记的两个生产接线缺口；**仍不宣称 W1-β 闭合**。

### 10.1 目标 1：Trigger 注入真实根输入 id（R3-1）

**真实来源证据（先读代码确认，未伪造）**：

| 证据 | 位置 | 事实 |
|---|---|---|
| 消息选择器 | `src/renderer/src/store/newMessage.ts:389-401` | `selectMessagesForTopic` = `state.messages.entities` + `state.messages.messageIdsByTopic[topicId]`（有序） |
| 消息 id / role | `src/renderer/src/types/newMessage.ts:236-237` | `Message.id` / `Message.role`（`'user' \| 'assistant' \| 'system'`） |
| 块 id 等价 | `src/renderer/src/types/newMessage.ts:61` | `BaseMessageBlock.messageId` = 所属 `Message.id`（等价真实字段） |
| topic 构造 | `src/renderer/src/utils/agentSession.ts:5` | `buildAgentSessionTopicId(sessionId)` |

**实现（file:line）**：

| 文件 | 位置 | 内容 |
|---|---|---|
| 新 `rootInput.ts` | `:33` / `:51` | `resolveRootInputIdFromMessages`（最后一条 user 的 `Message.id`；畸形/缺失 → `null`，**不回溯旧回合**）；`selectRootInputIdFromState`（纯函数，读 `messageIdsByTopic` + `entities`） |
| 新 `useRootInputId.ts` | `:13` | `useAppSelector(state => selectRootInputIdFromState(state.messages, topicId))`；只读派生，不新增状态源 |
| `ClusterTreeTrigger.tsx` | `:23` / `:215` / `:232` / `:250` | 引入 hook；`rootInputId` 传给 `buildClusterTree`；`rootInputId` 入 deps |
| `ClusterTreeTrigger.tsx` | `:125` | add-only 诊断锚 `data-cluster-tree-origin-source`（`root_input` / `unassigned`；不泄漏消息 id） |

**判据（反事实两跑，日志在 `merge/`）**：

| 用例 | RED（改前/移除注入） | GREEN（恢复） |
|---|---|---|
| `R3TurnOrigin.r3.test.ts`：`resolveRootInputIdFromMessages` 取最后 user / 缺失 null / 不回溯 | 纯函数新增分支由文件内反事实断言把守 | `R3TurnOrigin` 24/24（含 `useRootInputId` hook 接线） |
| `R3TurnOrigin.r3.test.ts`：`注入 → root_input / spawn_inherited；未注入 → unassigned` | 未注入分支为既有行为（unassigned） | 同一构建面双态可判别；反事实 `expect(...wrong).toThrow()` |
| `ClusterTreeTrigger.test.tsx`：`R3-1 接线` | 临时移除 `rootInputId` → `expected 'unassigned' to be 'root_input'`（`g3r2_red_trigger.log`，rc=1） | 恢复后 1 passed（`g3r2_green_trigger_after_restore.log`，rc=0；SHA256 还原校验 True） |

> 既有 Trigger 测试（Trigger + `ClusterTreeStateIntegration.r1`）新增 `vi.mock('@renderer/hooks/agents/useRootInputId')`（加性 mock，pin 住本接线点；其余断言/语义未改）。

### 10.2 目标 2：`created_at` 渲染层 schema 投影

| 文件 | 位置 | 内容 |
|---|---|---|
| `types/agent.ts` | `:431` | `ChildSessionEntitySchema` 增 `created_at: z.string().nullable().optional()`（可选/可空，向后兼容） |
| `api/agent.ts` | `:268` | 消费点注释：schema 已收录，`safeParse` 不再剥离；origin 只依赖 `originInputId` |
| `api/__tests__/agent.test.ts` | `:157` | 契约投影测试：含/缺 `created_at` 两种合法载荷 **schema + API 双通过**；`created_at: 123` **schema 拒绝 + API 行级隔离剔除 + warn**（双拒绝）；并断言值不被剥离 |

**RED/GREEN**：临时移除 schema 行 → `expected true to be false`（`g3r2_red_schema.log`，rc=1；非法值被 strip 后误判合法）；恢复后 1 passed（`g3r2_green_schema_after_restore.log`，rc=0；SHA256 还原校验 True）。

### 10.3 合并批复跑（round-2 最终）

| 批 | 命令 | rc | Test Files / Tests | 墙钟 | 日志 |
|---|---|---|---|---|---|
| browser | R0RedH3Origin + R3TurnOrigin + R3GovernanceGroup + R3TruncationOrphan + useChildSessions.test + ClusterTreeTrigger.test + ClusterTreeStateIntegration.r1 | **0** | **7 / 100 passed** | 5.6s | `merge/g3r2_final_browser.log` |
| renderer | clusterTree.test + subagentSpec.test + useChildSessions.e19.test + api/agent.test | **0** | **4 / 75 passed** | 3.0s | `merge/g3r2_final_renderer.log` |
| main | SessionService.test | **0** | **1 / 38 passed** | 2.5s | `merge/g3r2_final_main.log` |
| `typecheck:web` | `tsgo --noEmit -p tsconfig.web.json --composite false` | **0** | **0 error** | 1.2s | `merge/g3r2_final_typecheck_web.log` |
| `typecheck:node` | `tsgo --noEmit -p tsconfig.node.json --composite false` | **0** | **0 error** | 1.0s | `merge/g3r2_final_typecheck_node.log` |

> round-1 的 G2 并行 typecheck 红已消失（G2 已收口）；本批两腿均 **0 error**。合计 **12 文件 / 213 用例通过**（各批独立，禁止当全量重复计数）。

### 10.4 round-2 残余 / 不可判定

1. **`useRootInputId` 依赖消息 store 已加载**：冷启动/历史尚未回填时，`messageIdsByTopic[topic]` 可能为空 ⇒ `unassigned`（诚实缺失，不回退伪造）。历史回填后由 selector 自然恢复；未做额外等待/轮询。
2. **“当前回合”定义 = 最后一条 user 消息**：若未来出现非用户输入触发的 root continuation（H4=A 窄例外），`syntheticContinuation` 标记需由桥/核侧提供；本批只覆盖真实 user 输入 id，未伪造 synthetic。
3. **`created_at` 仍只作排序辅助**：origin 分组只依赖 `originInputId`；未把 created_at 写入 origin/VM 必填字段。
4. **UI 消费**：`data-cluster-tree-origin-source` 是诊断锚；M0/M1/M2 归档卡、治理 dock、`[data-gov-node]=0` 仍归 R4-5，本批不冒充实测。
5. **未跑**：MDLT / CDP / 真机 / 共享核·桥·dev 重启（本批禁）；无 UI/视觉证据。
6. **不宣称 W1-β 闭合**：本批只收口 G3 的生产 Trigger 注入与 created_at 投影；G2/G4/G5、f34/f36 未由本组闭合。

### 10.5 round-2 快照

- 改前（追加）：`test_reports/f27/r2r3/snapshots/pre/g3/manifest_g3r2.json` + `SNAPSHOT_g3r2.md`
- 改后（追加）：`test_reports/f27/r2r3/snapshots/post/g3/manifest_g3r2.json` + `SNAPSHOT_g3r2.md`
- 回退：按 pre manifest 逐文件还原；新建 `rootInput.ts` / `useRootInputId.ts` 删除即可。红探针两次临时改动均已 SHA256 校验还原 = True。
