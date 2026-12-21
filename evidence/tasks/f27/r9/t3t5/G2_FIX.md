---
timestamp: "2026-10-28 18:40:00"
issue_id: "模块0-20261028-R9-G2FIX"
status: "已完成（代码/测试/门禁/冻结 + r7 处置）；G-T2b r8 见 §九；不宣称 R9/W1-β 闭合"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterUsageInstances.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/hooks/agents/useChildSessions.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterUsageInstances.r9.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterUsageReuse.r9e2e.test.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/hooks/agents/__tests__/useChildSessions.test.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/vitest.config.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/usageInstances.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/usageView.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/archiveGrouping.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/index.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/__tests__/usageInstances.r9.test.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/__tests__/usageCanvas.r9.test.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/__tests__/archiveGrouping.r9.test.ts"
affected_modules: ["模块0", "模块12"]
---

# R9 / G2-FIX（W1-β R9 · 组级 lead）——V3 usage 缺口修复 + f34_t3 诊断 + G-T2b r7/r8

> **一句话**：V3 的 `usage_total=0` 根因 = 宿主只读 `ToolMessageBlock.arguments`（真实参数只在 `metadata.rawMcpToolResponse.arguments`）＋复用实例进当前树后归档会撞组；已修。f34_t3 的深链缺失**不是层级上限**：主因是**投递层**——嵌套 `subagent-start/intent` 只 publish 到父（子会话）频道，root 视图只订阅 root 频道，总线在 `listenerCount=0` 时丢帧（r7 日志 + DB join 三证）。已在 f27 侧新增**核镜像登记边沿**（`onSessionsListChanged`）驱动 root 子树 reload；f34 探针窗口/前置仍属器械侧（未改）。
> **未写** `public/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`modules/模块12/**/src/domain/**`、f34 探针/核；**未 build module12**；**未启停 dev/live/baseline/共享核/桥**。

---

## 一、V3 根因（源码 + 核 DB 双证据）

### 1.1 直接根因：宿主读错参数载体

- `services/messageStreaming/callbacks/toolCallbacks.ts`：真实 tool 调用只在 `createToolBlock(...)` 传 `toolName / status / metadata`，**从不传 `arguments`**；参数写入 `block.metadata.rawMcpToolResponse.arguments`（L42/51/74/84/96/147）。
- 修复前 `useClusterUsageInstances.ts` 只读 `block.arguments ?? block.input` ⇒ **恒 null** ⇒ `collectTaskUsages` 0 行 ⇒ `usage_total=0`、无 usage 锚点、复用 child 不进当前树。
- 核 DB 只读查询（copy）：root `ses_e82e24b96ffeKCrCeSWIvOecIL` 的 `task` part 在 resume 时 `state.input.task_id` 存在（V3 两轮 `msg_17e859fd9001…` / `msg_17e86b34f001…`）。

### 1.2 次生根因：归档跨 origin 撞组

- 复用 child 注入当前树后，节点 origin = 当前回合（子节点继承父 origin）；`buildTurnArchive` 按 node id 做跨 origin 交集 ⇒ 旧回合 history 同 child ⇒ 抛 `TurnArchiveError`。
- CP-V S6：node id 交集 = 1 合法；**groupKey（instanceId）交集 = 0**；不得抛。

### 1.3 反应式（late fill）

- 块先以空 `arguments` 落块，随后被 store 更新补齐 `task_id`；`useSyncExternalStore` 双 slice + memo ⇒ 重算。已用真实 store→hooks→DOM 证明 0→1。

---

## 二、产品改动

| 文件 | 改动 | 定性 |
|---|---|---|
| `cherry/.../hooks/useClusterUsageInstances.ts` | **逐源解析** `task_id`（顶层 `arguments` → `input` → `metadata.rawMcpToolResponse.arguments`；空对象/空串/非法串不遮蔽后续源，r7 P2-1）；`isTaskToolBlock` 增 metadata `tool.name`；host 传 `originFallback:'unassigned'`；`unassignedUsageChildIds`（有 usage 但创建 origin 不可解析） | 产品修复 |
| `modules/模块12/src/view/usageInstances.ts` | add-only `originFallback?: 'earliest-observed' \| 'unassigned'`（默认旧行为）；**`'unassigned'` 解耦**（r7 P1-2）：创建 origin 不可解析 ⇒ **不产 origin 实例/不产边**，但 **reuse 实例仍按本次使用回合生成**（不得吞掉复用） | 产品修复（add-only） |
| `modules/模块12/src/view/usageView.ts` | 注记语义不变（G2-U 仅导出/类型对齐） | 契约保持 |
| `modules/模块12/src/view/ClusterTreeCanvas.tsx` | add-only DOM：`data-r9-usage-instance` / `-origin` / `-reuse` / `-badge`；徽标 `×count` 绝对定位（不改 NodeWrap 尺寸/兄弟位置） | 呈现层 |
| `modules/模块12/src/view/ClusterTreePanel.tsx` | add-only `usageUnassignedCount` prop + 根锚点 `data-r9-usage-unassigned`（r7 P1-3：显式 unassigned 可观测） | 呈现层 |
| `modules/模块12/src/view/ClusterTreeIso.tsx` | 向归档视图透传 `usageByNodeId`（1 行） | 呈现层 |
| `modules/模块12/src/view/ClusterTreeArchive.tsx` | 当前回合分组用 `projectUsageInstanceIds(vm, usageByNodeId)` 投影 VM；M0 缩略图反向映射真实节点；不 try/catch 吞异常 | 呈现层（不触 domain） |
| `modules/模块12/src/view/archiveGrouping.ts`（新增） | 纯函数：annotated 节点 id → instanceId 投影（nodes 键/id/parentId/children/order/rootId 同步）；`instanceToNodeId` 反查；不改输入；**投影 id 撞既有真实节点键 ⇒ 跳过**（r7 P2-2） | 新增 view 纯函数 |
| `modules/模块12/src/view/index.ts` | add-only 导出 `UsageOriginFallback` | barrel（add-only） |
| `cherry/.../hooks/agents/useChildSessions.ts` | ① `SUBAGENT_MANIFESTED` 命中面：root 或已知子树节点（f27 单点）；② **`onSessionsListChanged` 核镜像登记边沿**（60ms 去抖）驱动 reload（r7 P1-1：root 视图可达的孙辈登记边沿）；③ reload 单调序号防旧结果覆盖 + `applyEmpty` 使在途 reload 失效（r7 P2-3 / r8 P2-a） | 产品修复（f27 单点） |
| `cherry/src/main/.../EurekaAgentService.ts` | **K3-b 出生/补锚登记边沿**（r8 P1-1 收尾）：`handleKernelMirrorBirthEvent` 实际登记成功后 `emitKernelMirrorBirthRegistered`（`source:'birth'`）→ 既有 `onKernelMirrorRegistryUpdated` 订阅 → `broadcastSessionsListChanged` → renderer 子树 reload。旧 K3 只在冷启 reconcile / 600s heal 发射，**实时孙辈登记不覆盖** | 产品修复（主进程边沿） |
| `cherry/.../components/ClusterTreeTrigger.tsx` | 透传 `usageUnassignedCount`（add-only prop） | 宿主接线 |

**未改**：`AgentSessionMessages.tsx`（30F4C0…B437）、`useClusterIntentBridge.ts`（FFD6EA…CA2C）、`useRootTurnMeta.ts`（DC2884…8EB3）、`modules/模块12/**/src/domain/**`（`turnArchive.ts` 074C41…F785）。
**注意**：本轮 `ClusterTreeTrigger.tsx`（add-only prop 透传）、`EurekaAgentService.ts`（K3-b 边沿）**已变更**，哈希见 §五；`EurekaAgentService` 不再是 r6 的 4FF6D3。

---

## 三、测试（红先证两跑制）

| 测试 | 覆盖 | RED | GREEN |
|---|---|---|---|
| `ClusterUsageInstances.r9.test.ts`（**16 例**） | metadata 形态 / late fill 0→1 / object+JSON 双形态 / 同回合合并 usageCount=2 / 旧 created_at 复用（origin=u1；工时非 created_at 跨度）/ **origin 不可解析 ⇒ 无 origin 实例但 reuse 仍生成**（r7 P1-2）/ **顶层空 `{}`/`''` 不得遮蔽 metadata**（r7 P2-1）/ 反事实恒真排除 | 首轮 `7 failed / 8 passed`（新用例） | **16 passed** |
| `ClusterUsageReuse.r9e2e.test.tsx`（3 例，真实 store→hooks→Panel/Canvas→DOM） | ① 空 metadata ⇒ total=0 且 child 不在树；补齐 ⇒ 反应式 1 + 全部锚点；② 同回合 2 次 ⇒ 1 实例 count=2；③ 归档 tab 真实 `buildTurnArchive` 不抛 + **history 含同 child（count=1）仍不撞组** + 无 alert + 返回当前仍见节点 | 变异（去掉 metadata 分支）⇒ `Expected "1" Received "0"`（复现 L-LIVE 症状） | **3 passed**；恢复后哈希回到冻结值 |
| `usageCanvas.r9.test.tsx`（module12，5 例） | 新锚点 / badge / 无 usage 节点无 badge / total 缺省 0 / **unassigned 锚点**（r7 P1-3） | import/锚点缺失 ⇒ 红 | 5 passed（并入全量） |
| `archiveGrouping.r9.test.ts`（module12，5 例） | 不投影 ⇒ `buildTurnArchive` 抛（反例）；投影 ⇒ 不抛、currentTurn 键=instanceId、groupKey 交集 0、history 仍 child、node∩instance=0；纯函数不改输入 | 文件未建 ⇒ import 失败 | 5 passed |
| `usageInstances.r9.test.ts`（module12，**10 例**） | 既有 8 例 + **originFallback 默认旧行为** + **`'unassigned'` 解耦**（无 origin 实例/无边、reuse 仍生成） | —（add-only 行为新增） | 10 passed |
| `useChildSessions.test.tsx`（**12 例**） | 孙辈 manifest（子树内 parent）触发 reload / BFS 收孙辈 / 未知外部 parent 不 reload（旧例保留）/ **核镜像登记边沿（onSessionsListChanged，agentId=null）驱动 reload 并收孙辈** / **定向 agentId 不匹配不 reload** | 首轮 `2 failed / 8 passed`（manifest 孙辈 / childSessions 仍 1） | **12 passed** |
| `EurekaAgentService.kernelMirrorR17.test.ts`（**16 例**，新增 K3-c） | **nested `session.created` 实时登记 ⇒ `source:'birth'` 边沿**（producer 侧可达性；修复前 K3 只在 reconcile/heal 发射） | 变异（去掉 `emitKernelMirrorBirthRegistered` 调用）⇒ `expected false to be true` + `1 failed / 15 passed` | **16 passed**（并入 main 32） |

> **红先证口径说明（r8 P2-d）**：r7 新增用例（metadata/late-fill/归档锚点）均执行了两跑制并留存 RED（上表）；r8 追加的新用例（origin 解耦 / 逐源解析 / unassigned 锚点 / 镜像边沿 / K3-c）为**新增行为或新增边沿**，其中 K3-c 已做变异 RED（`g2_k3c_red.log`），其余「实现前功能不存在」的红即为其定义性缺失，未单独留档（已在报告如实标注，不冒充两跑）。

日志：`C:\Users\jopsa\AppData\Local\Temp\opencode\g2u_red.log` / `g2u_green.log` / `g2t_red.log` / `g2t_green.log` / `g2f_red.log` / `g2f_green.log` / `g2_e2e_mutation_red.log` / `g2_e2e_green_after_restore.log`。

---

## 四、门禁（2026-10-28，r7 处置后复跑）

| 门 | 命令 | 结果 |
|---|---|---|
| module12 全量 | `python run_pnpm.py --dir "modules/模块12_集群树可视化" exec vitest run --silent=true` | **13 files / 208 passed**（既有 200 + 新增 8） |
| module12 tsc | 同上 `exec tsc --noEmit` | **rc=0** |
| cherry browser 组 1（6 文件） | ClusterTreeTrigger.test / ClusterRootTurnActive.r9 / r9phase / r9intent / r9e2e / Panel.f27b1 | **58 passed** |
| cherry browser 组 2（3 文件） | ClusterUsageInstances.r9 / useChildSessions / ClusterUsageReuse.r9e2e | **31 passed**（16 / 12 / 3） |
| cherry browser 组 3（7 文件） | f19e5 / PanelF6.f27f6 / R4Integration / R4ArchiveGovernance / R5VisualFidelity / Detail.r5b / Reuse.r5b | **63 passed** |
| cherry main | 4 文件：kernelMirrorR17 / sessionStreamIpc.r17d5 / R9Intent / R9BusContract | **32 passed**（16 / 2 / 13 / 1） |
| typecheck:web | `python run_pnpm.py run typecheck:web` | **仅 2 条 2026-10-25 基线错误**（`R2C1DetailSafe.r2c1.test.tsx` 的 `ISO_DEPTH_FACTOR`/`ISO_SLOT_FACTOR`）；HD10 不称全绿 |

---

## 五、代码冻结（r8 审查对象）

| 文件 | SHA256 |
|---|---|
| `cherry/.../hooks/useClusterUsageInstances.ts` | `6B365303BD4E270DAB8AC34B6B63392F3ECE238C4AB55C5162330858FD8161A7` |
| `cherry/.../hooks/agents/useChildSessions.ts` | `E99C81B2B9A66E9AB6E9DC6EF5D9156DC2C1884E7F10D4FD69323D058448440F` |
| `cherry/.../components/ClusterTreeTrigger.tsx` | `137A6DFBF22B4DA4E8CD562353EEE3EFBF90B5ACCE9504E948647B100D77EE75` |
| `cherry/.../components/AgentSessionMessages.tsx` | `30F4C0B38E0E10743EE129D993B43D7EEE1A03001E94BF3C3D3C04D02315B437`（不变） |
| `cherry/src/main/.../EurekaAgentService.ts` | `3E14F7144685A1A01BCE6562D510EB46AAEBE1B3BC7CC7039104A2E4E32F3431`（r9 后仅注释 P2-n2） |
| `cherry/.../hooks/useClusterIntentBridge.ts` | `FFD6EAA30264B33C3CD01847A42616BB8F2D48D74D0DC13954C68DEF14C0CA2C`（不变） |
| `cherry/.../hooks/useRootTurnMeta.ts` | `DC2884DCD85ECE06D2E576DE01566C4534BBE8D24F402AEBDE0FD1DEA2398EB3`（不变） |
| `modules/模块12/src/view/usageInstances.ts` | `6FFE4736B13CCC4C854762098370AAEDA5F67626362CB7D62E948E80511BE482` |
| `modules/模块12/src/view/usageView.ts` | `603C3D859835171E683D98517DCFE4D1758F9D05E8C0584C2D273A9B4A2BAD06`（不变） |
| `modules/模块12/src/view/archiveGrouping.ts` | `EBEEF2F94534BEC54C9AFDE0C6F5A49DB78C51509ACEB53205CC634190926190` |
| `modules/模块12/src/view/ClusterTreeCanvas.tsx` | `A06182C82F94CC452AF35C58CBAADE08F6E22A4FBB6BB71589F6D156CA8185A0` |
| `modules/模块12/src/view/ClusterTreePanel.tsx` | `5009CEEE195FAA6D107907D3C4D1FFFE52D4646A06F11FED5228C99EC8F4FA75` |
| `modules/模块12/src/view/ClusterTreeIso.tsx` | `D0978A2FDF4AC013AC15AD074823517112C268D93B14501522C7669EA48A5656` |
| `modules/模块12/src/view/ClusterTreeArchive.tsx` | `BBE8388CAFD867895AC3B0DC0D134C0F42900EF0C806F65B10EBF17ADA9D867B` |
| `modules/模块12/src/view/index.ts` | `310A7190658EC28812671127629B6898E398F432E212276E6ACA203B95F2563F` |
| `modules/模块12/src/domain/turnArchive.ts` | `074C412D54016168582357ADE207E0235192535812BA9299C1A6E58440F9F785`（**未改**） |

测试/配置：
- `ClusterUsageInstances.r9.test.ts` `9C8CECC8…8ADB`；`ClusterUsageReuse.r9e2e.test.tsx` `0C3D0CB7…A574`；`useChildSessions.test.tsx` `7BA892F4…FB39`；`vitest.config.ts` `FF6222E4…E816`；`usageInstances.r9.test.ts` `6080A658…60D4`；`usageCanvas.r9.test.tsx` `F4DFCD01…947E`；`archiveGrouping.r9.test.ts` `FB1F55DB…7D87`；`EurekaAgentService.kernelMirrorR17.test.ts` `8D701B6C…C5C0`。

---

## 六、f34_t3 定性（G2-F，r7 更正后）

- **不是深度上限**：`useChildSessions` 全子树 BFS（≤64）、`forest/clusterTree` 无深度限制；attempt 1 的 DOM 已渲染 root(0)+A(1)+2×depth 2（三层）。
- **主因 = 投递层（r7 P1-1 更正）**：嵌套 `subagent-start` / `subagent-intent` 只 `publish` 到**父（子会话）频道**（`EurekaAgentService` relay `parentOf` 返回父 cherry id）；root 视图只订阅 root 频道（`AgentSessionMessages` 按当前 `sessionId` 订阅）；`SessionStreamBus` 在 `listenerCount=0` 时**丢帧**。r7 日志 `app.2026-10-28.1.log` 与 DB join 三证：03:22:10 A / 03:22:12 B / 03:22:27 C 三个子频道**零订阅者**（首帧即 drop）⇒ 孙辈 `SUBAGENT_MANIFESTED` 从未到达 root。
- **修复（f27 单点，不改 f34 语义；r8 收尾 + r9 定性）**：① 主进程在**登记成功/补偿命中**处发 K3-b `source:'birth'` 边沿（`emitKernelMirrorBirthRegistered`）→ `onKernelMirrorRegistryUpdated` → `broadcastSessionsListChanged`；② renderer `useChildSessions` 订阅 `onSessionsListChanged`（60ms 去抖）→ root 子树 reload；③ `SUBAGENT_MANIFESTED` 放宽保留为次级路径。
  - **触发时刻（r9 实测口径，勿误读）**：live 中镜像"插入"因**既有**唯一冲突识别缺陷（`isUniqueConstraintError` 不看 Drizzle `cause` 链）而失败（dev-14 日志 43/43）；实际边沿由**首次 `session.updated` 补偿命中已有行**（`created:false`）触发，延迟约 1–2s（子会话首个 prompt touch），仍远小于 f34 窗口。**因此不得把"出生时刻应有边沿"写进证据判据。**
  - **r7 只做了②（producer 未接实时登记，窗口内不触发）；r8 补①；r9 确认闭环成立**（publisher/consumer/补偿路径三证）。
- **仍属器械侧（未改，交 C-CLOSE）**：`nested3` 链需 ~100s+，`DEFAULT_WINDOW=45s`；前置要求 depth≥2 running 父 + DOM depth≥3 后代（四层）。attempt 3 窗口 81.6s 结束时 A/B/C 尚未全部建链。
- **重取必须加器械判据**：root 视图下 `SUBAGENT_MANIFESTED(parent≠root)` 计数 + 子频道 `stream chunk dropped: no subscriber` 计数；不得把本条修复当作"应转绿"前提。
- **不改 f34 核/探针；不宣称 f34_t3 闭合。**

---

## 七、受影响 live 清单（L2-LIVE 重跑口径）

| 案 | 重取？ | 理由 |
|---|---|---|
| **V3** | **必须重取** | 修复直接命中 usage/树/归档；旧 `origin_kept` 判据与 CP-V S6 冲突（§八），须先校正探针 |
| **V4 f34_t3** | **必须重取（含探针调整 + 新器械判据）** | 投递层缺口已由镜像边沿补齐；窗口/前置为器械侧问题 |
| **V4 e2 / e4 / f34_t2 / gov_terminate_p0** | **重取** | 均消费子树/树装配；`useChildSessions` 变更改变孙辈出现时机；旧证据非 r7/r8 冻结代码 |
| **V1 G1–G8** | **重取** | 治理成员经树/面板投影；子树刷新面已变 |
| **V2a / V2b（5 例 observed）** | **建议重取（回归）** | 相位/ghost 路径未改（bridge 哈希不变），但 Trigger/usage/子树已变；须记录 `connectionRecovery != off` |
| **V2b restored** | 仍 undecidable | 无真实 `restored=true` start 路径 |
| prelive gate | **必须重取（身份）** | 冻结哈希已变；建议改用源码/服务端哈希身份 |

---

## 八、设计分叉 / 口径登记

1. **V3 探针 `origin_kept` 与 CP-V S6 冲突（未改产品）**：探针要求两次 resume 的 reuse `instanceId` 前缀**相同且非当前回合**；CP-V S6 冻结口径 = `instanceId = reuse:<本次使用回合 origin>:<child>`（两次 resume 必然不同；创建 origin 由 origin 实例的 `usageOriginInputId` 承担）。
   - 本批按 CP-V 执行；`data-r9-usage-origin` = 本次使用 origin；创建 origin 在 origin 实例/旧回合节点上。
   - C-CLOSE 需二选一：①按 CP-V 校正判据；②若人类要"origin 恒为创建回合"⇒ 改 H3/HD3 与 CP-V S6（架构级，§4.11 呈裁）。
2. **origin 不可解析口径（r7 P1-2 已处置）**：产物选择 = **解耦**——不产 origin 实例/边，但 reuse 实例照常生成并注入当前树；`unassignedUsageChildIds` + `data-r9-usage-unassigned` 显式可见（r7 P1-3）。该口径不改 CP-V S6（S6 未规定 origin-unknown 分支），属任务口径"不得因 created_at 旧丢实例"的落实。

---

## 九、G-T2b r7 / r8

- **r7**（全新独立 GN-004 会话 `ses_e7e2092cbffeu5KLjuUkTynsV8`）= **CAUTION-PASS**：无 P0；P1-1 投递层（f27 修复覆盖不到 root）/ P1-2 origin 缺失吞掉复用 / P1-3 unassigned 不可观测；P2-1..P2-7。
- **r7 处置**：P1-1（镜像登记边沿 + 结论更正）、P1-2（解耦）、P1-3（根锚点）、P2-1（逐源解析）、P2-2（投影撞键防御）、P2-3（reload 序号 + 去抖）已修；P2-4/5/6/7 登记残余/文档（P2-6 已用 history count=1 强化 e2e）。
- **r8**（续接同一 r7 会话 `ses_e7e2092cbffeu5KLjuUkTynsV8`）= **CAUTION-PASS**：P1-2/P1-3/P2-1/P2-2/P2-3/P2-6 已消除；**P1-1 部分消除**（消费侧正确、producer 未覆盖实时登记）；新 P2-a/b/c/d。
- **r8 处置**：P1-1 producer 已补（K3-b 边沿 + 红先证 K3-c）；P2-a（`applyEmpty` 使在途 reload 失效）；P2-d（文档更正：`G2_F34_DIAG.md`/`leaf_G2F.md` 已加"被 G2_FIX §六 取代"指针；§三/§四 计数口径与文件清单已补）。P2-b（origin 未知的新建 child 被标 reuse 徽标，纯标签）、P2-c（`registerChildSession` 补锚另一路径）**登记残余**（P2-c 与 K3-b 同族，birth tap 补锚已覆盖主路径）。
- **r9**（续接同一会话）= **CAUTION-PASS**：P1-1 **已消除**（闭环 = producer tap 覆盖嵌套 + birth/补偿边沿 + consumer 去抖 reload，三证）；P2-a/P2-d 已消除；P2-b/P2-c 残余可接受。
  - r9 新增 P2：n1 既有唯一冲突识别缺陷（`isUniqueConstraintError` 不看 `cause` 链；导致出生插入失败、边沿退到 `session.updated` 补偿，6 行可修，**登记残余**）、n2 K3 契约注释（已修，注释-only）、n3 K3-c 未覆盖"唯一冲突→重试→created:false"分支（登记）、n4 文档乱码（已修）、n5 触发时刻口径（已写入 §六）、n6 relay 补锚广播（可选残余）。
- **r9 后的代码 delta**：`EurekaAgentService.ts` 仅新增注释（P2-n2），无可执行语义变化；其余文件未动。
- **未复用** r5/r6 会话 `ses_e8350b1b0ffeN233wTTf5OmSwE`。

## 十、明确不宣称

- 不宣称 R9-1~R9-5 / W1-β / V3 / f34_t3 闭合；不宣称人类活测就绪。
- `observed` 仍仅为器械级；`product_verdict` 恒 `not_evaluated`。
