# VERDICT_AFTER_FIX · D1/D2/D3 验证回修 · 独立复核（续接）

> 角色：独立验证叶（read-only + 独立复跑）。已再次显式召回 `G0-zero-mask-meta-discipline-ritual`（leaf 参考）并复核拓扑：6 项仍由本叶单一闭包完成（结论涉及组件生命周期与主进程 refcount 的跨层咬合，拆分将割裂证据链）。
> 纪律：未采信实现叶自述与日志；全部独立复跑 + 独立读源码。当前权威文件指纹：`AgentSessionMessages.tsx` mtime=2026-12-10T01:58:28、1520 行（`[System.IO.File]::ReadAllLines` 计数，Git 行号口径与 Read/Select-String 一致）。
> 原始证据：`verify/raw/AF_*`。

---

## 一句话裁决

**D2、D3 正确；B 语义（不 REPLACE / 不 clobber 在飞块 / 幂等）在 D3 后仍成立；但 D1 回修未落地——卸载仍是无条件单次 `unsubscribe`（未按账本 `drain()` 逐次退订），且 `compensateSubscriptionIfCancelled` 双重 `drain()` 恒得 0（空转补偿），变更档第五章却声称已改 ⇒ D1 缺陷原样存在（reattach 后 refcount 泄漏 + 永久抑制 `no-subscriber→markDirty`）。不得进入构建/重启，须先修 D1。**

---

## 逐项判定

| 项 | 判定 | 证据（file:line / 日志） |
|---|---|---|
| **1. D1 订阅配平（ledger + 接线）** | **FAIL** | 新增 `sessionSubscriptionLedger.ts`（`record/drain/size`）纯模块正确；但**集成未生效**：① 卸载路径 `AgentSessionMessages.tsx:860` 仍是 `void window.api.agentSessionStream.unsubscribe(sessionId)` 单次调用，diff `AF_V6_diff_AgentSessionMessages.diff` 显示该行**未改**、且全文件仅 `wsunsubscribe` 两处（`:516` 补偿、`:860` 卸载），卸载从不 `drain()`；② `compensateSubscriptionIfCancelled`（`:509-519`）先 `const pending = drain()`（:511 已清零）再在循环内 `const pendingUnsubscribes = drain()`（:514 恒 0）→ 内层 `for` 0 次 → **从不退订**；③ ledger `record()`（`:569` reattach / `:812` mount）只增不减。⇒ mount+每次 reattach 成功 subscribe 均 +1，卸载仅 -1，计数单调增长、bus listener 泄漏、`listenerCount>0` 永真抑制 `no-subscriber→markDirty`。**StrictMode 单挂载/无 reattach 时 1:1 平衡（不暴露）**，缺陷恰在 reattach 场景（= 本 incident 自愈会触发）。 |
| **2. reattach 幂等语义 / 组件级 vs 模块级 / 跨会话串扰** | **PASS（结构）** | ledger 由 `createSessionSubscriptionLedger()` 在 effect 内创建（`:507`）⇒ **组件实例级**、随 effect 重建；不跨会话共享（无模块单例）；`reattach`（`:565`）本身行为未改（仍 R0/R0'/R0''），失败不计数（`:571-573` catch）。**但**「卸载后无残留 listener」因 D1 主缺陷**不成立**（见上）。 |
| **3. D2 类型 import** | **PASS** | `:90` 已含 `type MessageBlock`；独立复跑 tsgo（`AF_V7_tsgo_web.log`）——`AgentSessionMessages` 无 TS2552，仅余 4 条**无关基线**错（`SemGuiSidebar.f702.test.tsx:90`、`SemGuiInputbarTools.f702.test.tsx:52`、`remarkClickableFilePaths.test.ts:57/114`），均非本改动文件。 |
| **4. D3 toolCallIdentity 去重守卫** | **PASS（含低残差）** | `toolCallIdentity`（`liveTurnStallMerge.ts:112-119`：`toolId` → 回退 `metadata.rawMcpToolResponse.toolCallId/id`）；仅 TOOL 类型返回身份、非 tool 返回 null（`:113`）；`liveToolIdentities` 收集（`:158-163`）；append 分支对 tool 块同身份 `continue`（`:207-210`），非 tool 不受影响。**误跳过分析**：仅在「append 分支（快照 id 不在 live）∧ 同 callID 已在 live」触发——正常路径同 callID 即同派生 id（走 update/已存在分支，不入 append）；触发面正是「live 落 uuid、快照派生 id」的重复态，跳过正确。**低残差**：若内核为「新 part 复用旧 callID」（callID 非唯一）或快照 tool 块既无 `toolId` 又无 `metadata` 身份 → 分别可能误跳过 / 退回按 id 追加（后者无法判等，已登记 `当前不可判定`）。callID 唯一性为前提，实测路径成立。 |
| **5. 独立复跑（绿）+ 红抽检** | **PASS（绿）但覆盖不足** | 独立复跑：renderer 33（ledger 4 + planner 10 + reconcile 14 + guard 5，`AF_V1_renderer.log`）、main 26（`AF_V1_main.log`）、browser 10（`AF_V1_browser.log`）全绿。红抽检：D3 ⑨（`liveTurnStallMerge.test.ts:194-208`）在无守卫时必追加 1→断言 0 失败（反事实真红）；D2 红 `d1d2d3_red_tsgo_web.log` 为 TS2552（独立 tsgo 复现同错、修后消失）。**但** ledger 测试 `sessionSubscriptionLedger.test.ts` 的 `simulateLifecycle` 自行 `drain()` 后按次数退订——模拟的是**理想意图**，而组件真实卸载 `:860` 未 drain ⇒ 该测试绿**不能**证明 D1 集成正确（r15f/浏览器只覆盖 mount，不覆盖 reattach+unmount 配平）。 |
| **6. 变更面 / write-surface / 变更档合规** | **FAIL（准确度）** | diff 仅命中声明区（D1 块 + D2 import + D3 于新模块；cleanup 行未改=缺陷本体）；`cherry-write-surface.md` **AR 行已逐文件追加** `sessionSubscriptionLedger.ts` + 其测试 + D3 改动（覆盖完整，PASS）。**但变更档第五章 `:115` 声称「卸载（`:839` 原单次 unsubscribe）改为 drain() 取次数→逐次 unsubscribe→归零」——与代码不符（`:860` 仍单次、从不 drain）**；同章 `:135` 声称「正常路径由 drain() 配平」亦不成立。属 rules-6「结果须如实填写」不符 + 假闭合嫌疑。 |
| **7. B 语义（不 REPLACE / 不 clobber 在飞 / 幂等）在 D3 后** | **PASS** | D3 只在 append 分支加身份跳过 + `liveToolIdentities`，未新增 `loadAgentSessionMessagesThunk`/`messagesReceived`/`removeOneBlock`；`runStallMerge` 仍以 `plan.actions.length===0` no-op；在飞块跳过（`:195`）与只更长才更新（`:196-197`）未变；`targetMessageId` 保留（`:219-222`）仅影响纯函数诊断，不改 thunk 行为。no-clobber/幂等/有界维持。 |

---

## 缺陷清单

### D1-b（阻断）· 卸载未按账本 drain + 补偿双重 drain 空转 ⇒ D1 未修
- 位置：`AgentSessionMessages.tsx:860`（单次 unsubscribe，未 drain）；`:509-519`（compensate：`:511 drain` 后 `:514` 再 drain=0，内层循环 0 次）。
- 正确形态（建议最小改）：卸载处改为 `const n = subscriptionLedger.drain(); for (let i=0;i<n;i++) void window.api.agentSessionStream.unsubscribe(sessionId)`；`compensateSubscriptionIfCancelled` 改为**只 drain 一次**再循环退订（删除重复的 `const pending/ pendingUnsubscribes` 双 drain 结构）。
- 补测（防再假绿）：新增组件级用例「mount subscribe + reattach×N 成功 + 卸载 ⇒ 主进程 unsubscribe 被调用 N+1 次」（mock `window.api.agentSessionStream`），断言卸载后 refcount 归零；当前 r15f 只 mount 不覆盖。

### D1-c（文档）· 变更档第五章 D1 描述与实现不符
- 位置：变更档 `.trae/documents/20261210_模块8_GN004后冻结与订阅计数修复.md:115、:135`。
- 修：随代码修正后据实改写第五章（或标注 D1 未真正落地为未闭合）。

### D3-b（低残差，不阻断）· callID 唯一性前提 / 快照 tool 缺身份
- 位置：`liveTurnStallMerge.ts:112-119,207-210`。若内核复用 callID 或快照 tool 块无 `toolId`/`metadata` 身份，可能误跳过或退回按 id 追加。已登记 `当前不可判定`，实测路径（callID 唯一 + partID/身份透传）不触发。

---

## 是否可进入构建 / 重启

**否。** D1（本轮目标缺陷 A 的集成修复）**未生效且文档误报已修**——若此刻构建重启，`reattach` 会话仍会泄漏监听器并永久关闭 `no-subscriber→markDirty`，与修复意图相反。D1-b 为两处小改（卸载 drain + compensate 去双重 drain）且需补一条组件级配平用例；D1-c 随改据实修文档。**D2、D3、B 三项就绪**，D1 修正后可进入构建/重启。D3-b 不阻断，建议真实旧核样本复测。

---

## 原始证据索引（`verify/raw/`）

- `AF_V1_renderer.log`（33 passed）、`AF_V1_main.log`（26 passed）、`AF_V1_browser.log`（10 passed）。
- `AF_V6_diff_AgentSessionMessages.diff`（vs pre-edit；含 D1 块、D2 import、D3；**证明 cleanup unsubscribe 行未改**）。
- `AF_V7_tsgo_web.log`（`AgentSessionMessages` TS2552 已消失；余 4 条无关基线错）。
- 复核依据（磁盘现状，mtime `2026-12-10T01:58:28`）：`AgentSessionMessages.tsx:507/509-519/569/812/860`；`sessionSubscriptionLedger.ts`；`liveTurnStallMerge.ts:112-119/158-163/195-210/219-222`。
