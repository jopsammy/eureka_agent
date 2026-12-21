# VERDICT_FINAL · D1 v2 终审（独立复核）

> 角色：独立验证叶（read-only + 独立复跑）。已再次显式召回 `G0-zero-mask-meta-discipline-ritual`（leaf 参考）并复核拓扑：本轮为单一闭合终审，跨层咬合（组件 effect ↔ 控制器 ↔ 主进程 refcount）须由本叶一气贯穿，不外置。
> 纪律：未采信实现叶自述与日志；全部独立复跑 + 独立读源码。权威文件指纹：`AgentSessionMessages.tsx` mtime=2026-12-10T02:14:57、`sessionSubscriptionLedger.ts` 已改为注入式控制器 v2。
> 原始证据：`verify/raw/FINAL_*`。

---

## 一句话裁决

**可进入构建/重启（须重建 out/ 使生效）。** D1 v2 真正落地：卸载走 `subscriptionController.release()`（单次 drain + 按计数逐次退订）、`releaseIfCancelled` 无双 drain、mount/reattach/抛错/await 卸载四路径按构造配平、控制器为组件级单实例且 `release` 幂等；D2/D3 未回退、B 的 no-REPLACE/no-clobber/幂等仍成立；变更档第五章已据实修正、write-surface AR 覆盖新增文件与测试。无必须修项；仅两项非阻断残余（组件级 reattach×N 未直接测试；D3 callID 前提）。

---

## 逐项判定

| 项 | 判定 | 证据（file:line / 日志） |
|---|---|---|
| **1a. 卸载走 release 而非旧单次 unsubscribe** | **PASS** | cleanup `AgentSessionMessages.tsx:824-855` 末尾 `:852 subscriptionController.release()`；全文件不再有裸 `unsubscribe`（唯一 `window.api...unsubscribe` 在控制器注入 `:508-512`）。旧「无条件单次 `void unsubscribe`」已移除（diff 见 `FINAL_*`/前轮 `AF_V6_diff`）。 |
| **1b. `releaseIfCancelled` 无双 drain** | **PASS** | `sessionSubscriptionLedger.ts:71-73` `releaseIfCancelled = isCancelled ? release() : 0`；`release`（`:54-65`）**只 drain 一次**（`pendingCount=count; count=0;` 后按 pendingCount 逐次退订，单条 try/catch fail-soft）。组件 `:514-516 compensateSubscriptionIfCancelled → releaseIfCancelled(()=>cancelled)`；控制器单测④（`sessionSubscriptionLedger.test.ts:67-85`）钉死「已取消只补偿一次、再取消 0 次」。前轮双 drain 空转已消除。 |
| **1c. 四路径计数配平** | **PASS** | mount `:803 await subscribeMount()`；reattach `:564 await subscribeReattach()`；抛错：控制器 `:43-52 subscribeOnce` 的 catch 不计数（返回 false）；await 卸载：mount/reattach 成功后紧接 `compensateSubscriptionIfCancelled()`（`:804`/`:565`）——若订阅 await 期间已 `cancelled`，`releaseIfCancelled` 对**新增的 +1** drain 一次退订；正常路径由卸载 `:852 release()` 一次性 drain 全部剩余计数。控制器单测①（mount1+reattach2→release=3 退订、pending 归零，`:21-35`）、②（抛错不计数→release=1，`:37-52`）覆盖。逐路径推演均 N subscribe : N unsubscribe。 |
| **1d. controller 单实例 / 无跨会话或 StrictMode 串扰 / release 幂等** | **PASS** | 控制器在 effect 内 `:507 createSessionSubscriptionController(...)` 创建 ⇒ **组件实例级**、随 effect（deps=[readOnly,sessionId,...]）重建，无模块单例、无跨会话共享；StrictMode mount→cleanup→mount 每次新建控制器并对自身计数 release，互不串扰。`release` 幂等（`:55-64` drain 后 count=0；单测③ `:54-65` 二次 release=0、退订次数不再增）。退订注入用 `void` fire-and-forget（`:509-511`），release 内 try/catch 逐条 fail-soft（单测⑤ `:87-100`）。 |
| **2. 独立复跑（绿）** | **PASS** | 独立复跑：renderer 34（controller 5 + planner 10 + reconcile 14 + guard 5，`FINAL_V1_renderer.log`）、main 26（`FINAL_V1_main.log`）、browser 12（r15f 6 + snapshotLoop 6，`FINAL_V1_browser.log`）全绿。 |
| **2'. 红抽检为反事实真红** | **PASS** | `d1fix_red_controller.log`：把 `release()` 退化为无条件单次 unsubscribe ⇒ 用例①②④「expected 1 to be 2 / 2」失败（应为 N 次只退 1 次）——与被测缺陷同义、非恒真。 |
| **2''. 组件级用例是否真挂载+真实 cleanup** | **PASS（含覆盖残差）** | `AgentSessionMessages.r15f.test.tsx` D1-a（`:364-374`）：`render(<AgentSessionMessages .../>)` **真实挂载**，mock `window.api.agentSessionStream.subscribe/unsubscribe` 计数（`:198-205`），断言 mount 后 subscribe=1、卸载前 unsubscribe=0、`view.unmount()` 后 unsubscribe=1 且 `unsubscribeCalls===subscribeCalls`；D1-b（`:377-390`）：subscribe 抛错 ⇒ 卸载 0 退订。**真实 cleanup**、非模拟器。残差：组件级未直接驱动「reattach×N → 卸载 N+1」场景（该机制由控制器单测① + 组件 `:564` 接线可见覆盖），非假绿、非缺陷。 |
| **3. D2 未回退** | **PASS** | `:90` 仍含 `type MessageBlock`；独立 tsgo（`FINAL_V7_tsgo_web.log`）后 `AgentSessionMessages`/`sessionSubscriptionLedger`/`liveTurnStallMerge` 均**无报错**，仅余 4 条无关基线（`SemGuiSidebar.f702:90`、`SemGuiInputbarTools.f702:52`、`remarkClickableFilePaths:57/114`）。 |
| **3'. D3 未回退** | **PASS** | `liveTurnStallMerge.ts:112-119 toolCallIdentity`（仅 TOOL 返回身份、回退 `metadata.rawMcpToolResponse.toolCallId/id`）、`:158-163 liveToolIdentities`、`:207-210` append 分支同身份跳过（非 tool 不受影响）原样；planner 10 passed（含 ⑨ 同 callId 不追加、⑩ 不同 callId 正常追加）。 |
| **3''. B no-REPLACE / no-clobber / 幂等仍成立** | **PASS** | D1 v2 仅改组件订阅 effect + `sessionSubscriptionLedger.ts`；`liveTurnStallMerge.ts` 除 D3 守卫外未动；仍不调用 `loadAgentSessionMessagesThunk`/`messagesReceived`/`removeOneBlock`；在飞块跳过（`:195`）、只更长才 update（`:196-197`）、`runStallMerge` 以 `actions.length===0` no-op；reconcile/guard 14+5 绿。 |
| **4. 变更档第五章据实修正** | **PASS** | `.trae/documents/20261210_模块8_GN004后冻结与订阅计数修复.md:113` 明确记录「**首次 D1 修复未落地**：卸载仍无条件单次 unsubscribe、未 drain；compensate 双重 drain 恒 0」；`:115-119` 据实描述控制器 v2（subscribeMount/subscribeReattach/release/releaseIfCancelled + `:852 release()`）；无「已改为 drain」式误报。 |
| **4'. write-surface AR 覆盖新增文件与测试** | **PASS** | `cherry-write-surface.md:90` AR 行 D1 v2 追加段逐文件列名：`sessionSubscriptionLedger.ts`（新，`createSessionSubscriptionController`…）、`sessionSubscriptionLedger.test.ts`（新）、`AgentSessionMessages.r15f.test.tsx`（追加 D1-a/D1-b）、`liveTurnStallMerge.ts`（toolCallIdentity）、`liveTurnStallMerge.test.ts`（D3 两用例）、`AgentSessionMessages.tsx`（配平 + `MessageBlock` import）。 |

---

## 缺陷 / 残余

- **无必须修项（blocking）**。
- 残余 R1（覆盖，非缺陷）：组件级未直接断言「reattach×N 成功 → 卸载触发 N+1 次 unsubscribe」。机制由控制器单测①与 `:564` 接线覆盖；建议后续补一条组件级 mock 驱动 reattach 的配平用例（防回归，不阻断）。
- 残余 R2（D3-b，前轮已登记）：内核若「新 part 复用旧 callID」或快照 tool 块既无 `toolId` 又无 `metadata` 身份，去重守卫可能误跳过 / 退回按 id 追加；callID 唯一性前提下实测路径不触发，`当前不可判定`。
- 残余 R3（部署）：源码修复已成立，但运行实例若为 `preview --skipBuild` 旧构建，须**重建 out/ + 重启**方生效（本叶未构建/未重启，遵纪律）。

---

## 是否可进入构建 / 重启

**可。** D1 v2 代码级与测试级均成立，D2/D3/B 无回退，文档与写面合规。唯一前置是工程侧「重建 `out/` 并重启」以使改动生效；残余 R1/R2 建议后续加固但不阻断。

---

## 原始证据索引（`verify/raw/`）

- `FINAL_V1_renderer.log`（34 passed）、`FINAL_V1_main.log`（26 passed）、`FINAL_V1_browser.log`（12 passed）。
- `FINAL_V7_tsgo_web.log`（改动三文件 0 错；余 4 条无关基线）。
- 实现叶红证（独立核验为反事实真红）：`../impl/d1fix_red_controller.log`（release 退化→expected 1 to be 2）。
- 复核依据（磁盘现状）：`AgentSessionMessages.tsx:56/507-512/514-516/564/803/824-855`；`sessionSubscriptionLedger.ts:38-75`；`__tests__/sessionSubscriptionLedger.test.ts`（5 例）；`AgentSessionMessages.r15f.test.tsx:364-390`（D1-a/D1-b）。
