# f27 B6（F34 仲裁联动）实现叶报告

> 支线：W1-β f27 · B6 实现叶
> 范围：**只做代码与单测**；未启动 dev / 核 / 桥；未改 `public/**`；未改 F34 Python；未做 GN-004 / 人类 [V]。
> 状态：**实现与单测完成；真实 dev 事件链未跑 → 不宣称 B6 整体闭合。**

---

## 一、改动清单（产品 + 测试）

### 产品代码

| 文件 | 改动 |
|---|---|
| `cherry-studio-v1.9/packages/shared/IpcChannel.ts` | add-only：`AgentSessionStream_Arbitration = 'agent-session-stream:arbitration'` |
| `cherry-studio-v1.9/src/main/services/agents/services/F34EMainActionServer.ts` | 新增 `POST /arbitration`（同 token / 同 body 上限 / 同错误 envelope）；最小字段校验 `sessionId`/`rootSessionId`/`status` 闭集/`revision`/`atMs`；新增 `arbitrate` handler（缺省经 `broadcastArbitrationEvent`），不影响既有 `/terminate`、`/parent-message` |
| `cherry-studio-v1.9/src/main/services/agents/services/channels/sessionStreamIpc.ts` | 新增 `mapArbitrationEvent`（纯函数，kernel→cherry ×3，失败 fail-visible 保留 kernel id）与 `broadcastArbitrationEvent`（`webContents.send(AgentSessionStream_Arbitration, mapped)`）；原始 `kernelSessionId`/`kernelRootSessionId`/`kernelParentSessionId` add-only |
| `cherry-studio-v1.9/src/preload/index.ts` | `agentSessionStream.onArbitration(callback)` → 返回 unsubscribe |
| `cherry-studio-v1.9/src/renderer/src/services/subagent/arbitrationState.ts` | **新增** 内存 registry：`ArbitrationOverlay` / `ingestArbitrationEvent` / `arbitrationOf` / `arbitrationSnapshot` / `subscribeArbitration` / `resetArbitration` / `subscribeWindowArbitration`；`(revision, atMs)` 单调键、`terminated` 保留、`cleared` 删除 + tombstone |
| `cherry-studio-v1.9/src/renderer/src/services/subagent/clusterTree.ts` | `BuildClusterTreeInput.arbitrationOf?`、`ClusterTreeNodeVM.arbitration?`（add-only；无 overlay 不写键，C1 九字段形状保持）；`state` / `ClusterStats` / 6 桶零改动 |
| `.../components/ClusterTreeIso.tsx` | 根 / 非根 `data-cluster-arbitration` + `data-cluster-arbitration-silence` + 徽标；`arbitrating`/`terminated` 禁用终止并显示对应文案；`state` 渲染不变；根节点无终止入口不变 |
| `.../components/ClusterTreeNode.tsx` | 大 N 行回退视图同样附加叠加徽标与终止禁用（add-only） |
| `.../components/ClusterTreeTrigger.tsx` | `ClusterTreeEntry` / `ClusterTreePanelHost` 挂载时订阅 `window.api.agentSessionStream.onArbitration`（引用计数单监听）并在卸载退订；`PanelHost` 订阅 registry 触发 VM 重建，`buildClusterTree` 传入 `arbitrationOf` |
| `cherry-studio-v1.9/vitest.config.ts` | renderer-browser include 追加 B6 browser 测试 |

### 测试

| 文件 | 新增 / 修改 |
|---|---|
| `src/renderer/src/services/subagent/__tests__/arbitrationState.test.ts` | **新增 11 案**：转移、termination 映射、cherry 优先、非法忽略、旧 revision/atMs、terminated 保留、cleared/tombstone、订阅/退订/reset、红先证 ×2 |
| `src/renderer/src/services/subagent/__tests__/clusterTree.test.ts` | **新增 3 案**：overlay 附加 + state/stats/terminated 不变；无 overlay 不新增键；红先证 |
| `src/renderer/src/pages/agents/components/__tests__/ClusterTreeArbitration.f27b6.test.tsx` | **新增 5 案**：三种状态徽标 + silence；arbitrating 禁用并显示「仲裁中」；terminated 提示；state/6 桶不变；红先证 ×2 |
| `src/main/services/agents/services/__tests__/F34EMainActionServer.test.ts` | **新增 4 案**：`/arbitration` 成功 + 既有路由不受影响；401；400（缺 sessionId/rootSessionId、status 闭集、revision/atMs 类型）；未注入 `arbitrate` 时默认 handler 直连主进程广播（loopback → broadcast 组合证明） |
| `src/main/services/agents/services/channels/__tests__/sessionStreamIpc.arbitration.test.ts` | **新增 5 案**：三 id 映射 + kernel 字段；映射失败 fail-visible；resolver 抛错 fail-visible；红先证；广播通道发送 |
| `src/main/services/agents/services/__tests__/preloadActorForward.test.ts` | **新增 1 案**：`onArbitration` 通道订阅 / 透传 / 退订 |

**新增测试合计 = 29 案**（11 + 3 + 5 + 4 + 5 + 1）。

---

## 二、RED 证据（实现前 / 反事实）

| 日志 | 结果 |
|---|---|
| `red_arbitration_registry.log` | **exit=1**，collect 失败：`Failed to resolve import "../arbitrationState"`（模块缺席 = RED） |
| `red_cluster_tree.log` | **exit=1**，`1 failed | 31 passed (32)`：`vm.nodes['main'].arbitration` 为 `undefined` |
| `red_browser.log` | **exit=1**，`1 file failed`：`data-cluster-arbitration` 为 `null`（run 在 2/5 失败后中止） |
| `red_main.log` | **exit=1**，`3 files failed / 8 failed | 15 passed (23)`：`/arbitration` 返回 404；`mapArbitrationEvent`/`broadcastArbitrationEvent` 不存在；`onArbitration` 不存在（注：该 RED 为前 3 案版本；第 4 案「默认 handler 广播组合」为实现后新增，由 GREEN 覆盖） |

反事实（实现后独立成跑，内部期望 `AssertionError`）：

| 日志 | 结果 |
|---|---|
| `red_counterfactual_renderer.log` | **exit=0**，`9 passed | 34 skipped`（registry + clusterTree 红先证） |
| `red_counterfactual_main.log` | **exit=0**，`1 passed | 4 skipped`（映射失败反事实） |
| `red_counterfactual_browser.log` | **exit=0**，`2 passed | 3 skipped`（叠加态不改 state / 不计入 6 桶） |

---

## 三、GREEN 证据

| 日志 | 命令（Python subprocess → node.exe） | 结果 |
|---|---|---|
| `green_arbitration_registry.log` | `run_vitest.py green_arbitration_registry renderer <arbitrationState.test.ts> <clusterTree.test.ts>` | **2 files / 43 passed** |
| `green_main.log` | `run_vitest.py green_main main <F34EMainActionServer.test.ts> <sessionStreamIpc.arbitration.test.ts> <preloadActorForward.test.ts>` | **3 files / 24 passed** |
| `green_browser.log` | `run_vitest.py green_browser browser <ClusterTreeArbitration.f27b6.test.tsx>` | **1 file / 5 passed** |
| `green_browser_merged.log` | 5 个 f27 browser 文件合并（Panel / Trigger / Viewport / Actions / Arbitration） | **5 files / 41 passed**（既有 36 + 新增 5） |
| `green_main_regression.log` | F34E + preload + B6 channel + f27 channel + r17d5 | **5 files / 31 passed** |
| `typecheck_web.log` | `run_typecheck.py web` | **exit=0** |
| `typecheck_node.log` | `run_typecheck.py node` | **exit=0** |
| scoped oxlint（9 个改动文件，未存日志） | `node.exe node_modules/oxlint/bin/oxlint <files>` | **0 warnings / 0 errors** |

---

## 四、真实链路边界（重要残余）

1. **真实 dev 事件链未跑**：未启动 dev / 核 / 桥，未用提示词注入驱动 F34 guard → `/arbitration` → IPC → 渲染层 registry。当前证据为「loopback 端点 + 映射/广播 + preload + registry + UI」的单元/组件级链。
2. **生产者未接线（越界未改）**：F34 Python guard（`f34_hang_guard.py` / `f34_eureka_guard.py`）当前**没有** `POST /arbitration` 调用；本叶按指令未改 F34 Python。因此「真实事件链」在生产侧尚缺发送端，需 F34 侧（或后续协同批）接线后才能做 MDLT。
3. **`cleared` 口径**：渲染层 registry 防御性支持 `status='cleared'`（删除 + tombstone），但 `/arbitration` 端点按给定 schema 只接受 `suspected|arbitrating|terminated`。若 F34 后续新增 `cleared`，需显式契约决策（s0601/接口冻结），不得静默放行。
4. **主窗口缺失时事件丢弃**：`broadcastArbitrationEvent` 与既有广播一致——主窗口不存在/destroyed 时仅返回映射载荷，不排队重放；启动窗口前的事件不可回放（registry 内存态）。
5. **终止原因**：按 D2=A，f27 公共终止载荷未加 `cause`；叠加态 `termination` 取事件 `termination ?? result`。F34 的 `hang-suspected` 原因仍在 F34 自身调用层。
6. **大 N 行回退视图**：`ClusterTreeNode` 已加叠加徽标/禁用，但本批新增 browser 测试只覆盖等轴测视图；行回退视图由既有 Viewport 测试保证零回归，未新增 overlay 专案。

---

## 五、B6 闭合判断（不自称闭合）

- **代码与单测层：可判「实现完成、通道 A 绿」**（29 新案 + 既有 f27 browser 36 案零回归 + web/node typecheck 0）。
- **B6 整体：当前不宜判闭合**。原因：任务要求的「真实事件链」尚缺生产侧 F34 guard 的 `/arbitration` 发送端，且未跑 dev MDLT；真实主窗口 IPC 送达也未活测。建议状态 = `实现完成 / 通道 A 绿 / 通道 B 未跑 / 待 F34 生产者接线`。
- 未做 GN-004，未做人类 [V]；不宣称支线闭合。

---

## 2026-10-22 增补：F34 发送端与真机链

- 34_eureka_guard.py 已补 MainActionClient.publish_arbitration + emit() 投递（合法 arbitration 事件，失败只记账）。
- 真机：child ses_ea089112... window 8000ms → main_action_ok（	erminatedBy=cherry_main_action）→ f27 DOM data-cluster-arbitration=terminated；guard rbitration_publish_ok=2。证据 = 	est_reports/f34/f34e/b6_live/REPORT.md。
- 因此状态更新为：**实现 + 通道 A + 真机通过**；B6 不再以「缺 F34 发送端」为残余。
