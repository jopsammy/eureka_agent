# 最终回复漏吐 · 触发点/订阅生命周期 · 追证（2026-12-09 续）

> 叶=证据/根因叶（read-only）。续前包 `EVIDENCE_ROOTCAUSE.md`（机制层=bus 无订阅者丢帧+markDirty 已成立）。本包只收口「发布/订阅键、订阅归零、episode 形态、回补触发、修复方向」五个硬未知。

## Q1 发布键 vs 订阅键 —— 坐实：三者恒等（同一 cherry id），排除 id 不一致

| 侧 | 键 | 值来源 | file:line |
|---|---|---|---|
| turn 发布 | `session.id`（cherry，`session_…`） | EurekaAgentService.ts:1483 | `sessionStreamBus.publish(session.id, …)` |
| relay 发布 | `relay.cherryId` = `session.id` | registerSessionRelay(kernel, session.id, …) :1562；child :2559 | :3902/:3917/:4129/:4219 |
| 渲染订阅 | `sessionId`（组件 prop）→ `sessionStreamBus.subscribe(sessionId)` | sessionStreamIpc.ts:512；topic=buildAgentSessionTopicId :240 | — |

证据：`map_session.py` 读 agents.db —— cherry `session_1796816281126_dvdykrh86` → kernel `ses_7twusixqewqnzjnddhofu2vg`。丢帧 warn 的 id、`ipc subscribe` 的 id 均为 `session_1796816281126_dvdykrh86`（cherry 侧）。⇒ **publish/subscribe/relay 均用 cherry id，恒等**。**Q1 坐实同一；排除 (e)「id 口径不一致导致恒无订阅」。**

## Q2 订阅为何归零 —— (a)视图卸载/钻取/路由切换 + (d)后台未查看（+ 重挂载churn）；排除 (b)(e)

- 关键事实：**键已恒等（Q1）却仍丢帧** ⇒ 丢因 = 订阅者此刻不存在，而非键不匹配。
- 订阅 effect：deps `[readOnly, sessionId, sessionTopicId, agentId, dispatch]`（AgentSessionMessages.tsx:799）。这些在一次回合内稳定 ⇒ **不是 (b) sessionId 瞬时变 null**（不会因 count/渲染重跑）。
- 卸载路径：cleanup **无条件** `unsubscribe(sessionId)`（:795）；卸载来自父级路由/`key=sessionId` 重挂载/进入子会话只读视图（:776-790 `isViewSwitchAway`）。⇒ **(a) 视图卸载/切会话/钻取**。
- 重挂载 churn 实证：同一会话多次 `ipc subscribe`（如 `session_1796810075061_wpf83binm` 17:54–17:58 连续 8 次；`session_1796798259687_przv8bc2v` 8+ 次）。订阅↔退订频繁 ⇒ 发布常落在无订阅窗口。
- 目标会话 `session_1796816281126_dvdykrh86`：整轮 **delivered=0**（seq1..800 全丢），仅一条 `ipc_subscribe@19:42:53` 且其后 19:45:15 仍丢 ⇒ 该订阅**未形成持久监听**（瞬时/另一 hook），视图整轮未持久挂在该会话 ⇒ **(d) 后台运行/未查看**为主。
- ⇒ **Q2 = (a)+(d)（含重挂载churn）；排除 (b)、(e)。**

## Q3 episode 形态 —— **两种都存在**：「整轮全丢」55 例 + **「部分送达+尾段丢」8 例**（含 seq 分界）

`classify_drops.py` → `drop_classify.txt`（判据：每次 warn 的 `delivered = seq - dropped`，>0 即先前有送达）：

**部分送达+尾段丢（subscriber 中途归零，匹配「最后一段丢」）—— 8 例：**
- `session_1796811331832_rntefc1to`：seq1..62 送达（delivered=62），此后 seq 200→1200 **全部丢弃**（18:16 起，仅 18:15:37 一次 subscribe，未回）→ **尾段永久丢**。
- `session_1796813258575_w5tvggxzw`：delivered 110 后 seq 600→2000 全丢（subscribe 18:49:11/18:54:09 仍断续）。
- `session_1796810609863_khwnp6acf`：delivered 30 后 seq 400/600 全丢。
- `session_1796799934238_nl13bev2h`：delivered 0→12→51（15:09 重订阅后短暂回站，后又丢）。
- `session_1796810075061_wpf83binm`：delivered 0→108→190（churn 反复）。
- 另 `_ap4sbrkva`/`_dg…`等小幅。
→ **结论：存在「先送达、后从某 seq 起开始丢」的实例**（seq 分界如上）。用户「最后一段汇报式回复不显示」正是此类 tail-drop（订阅在尾段归零）**，不需另立 relay/末帧路径**。

**整轮全丢（无持久订阅者/后台运行）—— 55 例：** 如 `session_1796811796478_idop4cd1m`（1400 帧全丢，全程零 subscribe）、`session_1796812375180_wmnpnqz`（1000 全丢）。

## Q4 为何「下次输入」才回补 —— count 依赖被冻结 → dirty 无人消费；缺「主动推」触发点

精确链（file:line）：
1. 丢帧时主进程 `onDrop → sessionRelay.markDirty(id)`（EurekaAgentService.ts:4527-4529）——**仅置内存 dirty，无 IPC 推渲染层**（渲染侧获取只有查询口 `IsSessionDirty` sessionStreamIpc.ts:649）。
2. 同时无消息落 store ⇒ `sessionMessageCount` 不变（选择器 :279）。
3. `syncFromKernel` 的 effect deps 含 `sessionMessageCount`（:402）⇒ **deps 未变 ⇒ effect 不重跑** ⇒ `isSessionDirty`（:334）不再查询 ⇒ dirty 一直没人消费。**这就是「卡住不回补」的直接原因。**
4. **下一次输入**：用户消息落 store → `sessionMessageCount` 变化 → effect 重跑 → `isSessionDirty=true`（dirty 早已置位）→ `clearSessionDirty`(:382) + `loadAgentSessionMessagesThunk`(:383) 拉核快照 → 上一段最终回复被回填 → **「瞬间弹出」**。
5. 另一条回补路径（若用户离页再回）：mount 时 syncFromKernel 必跑一次（`didInitialSyncRef` :289/:343），`dirty || !hasCache || !hasSynced || frameGapSuspect`（:347）命中即快照；卸载活动流会 `markFrameGapSuspect`（:793，定义 sessionFlowIdempotency.ts:203/207）⇒ 重挂载对账。**故导航回来自愈；但「同视图停留且订阅缺失」或「依赖 count 的等待」不会被主动激活。**

**指认缺失的主动触发点**：主进程在「bus drop 发生」或「turn 终态 + dirty」时，应经 IPC **主动**向已挂载渲染层发「需对账」信号；渲染层收到即 `syncFromKernel`（不等 count 变化 / 不等下一次输入）。现状只有"被动查询"（dirty 需 effect 重跑才被读），这是本残差的结构缺口。

## Q5 修复方向（候选 + 边界，不写实现）

| 方案 | 覆盖「尾段丢」 | 覆盖「整轮丢」 | 边界/风险 |
|---|---|---|---|
| ① bus 有界环形缓冲 + 订阅即回放（复用 `lastSeq`/`takeDropRecord`） | ✅ 重订阅即补尾（平滑，无需整表快照） | ⚠️ 需缓冲足够大且会话未 cleanup；长跑/大流量需 cap+淘汰 | 每活跃会话内存；回放重复帧需按 seq 去重；unmount 后仍丢（无人收缓冲）；cleanup 时机会丢缓冲 |
| ② drop/终态主动 IPC 通知「已挂载」会话立即对账 | ✅（已挂载视图立即拉核快照） | ⚠️ 未挂载时无接收方（仍靠 mount 初始 sync 兜底） | 需新增内部 IPC（非 public 契约）；重复拉取需单飞(`runInitialSnapshotSyncOnce` 已具备)/节流 |
| ③ 修订阅生命周期（跨钻取/切换持久订阅，drilldown 不 unsubscribe） | ✅ 避免切换即丢 | ✅ 运行期始终有订阅者 | 改动大（后台订阅桥/多视图重复渲染/跨路由状态）；id 已无需改（Q1） |

**推荐组合（同时覆盖整轮丢与尾段丢、且不依赖下一次输入）= ② 为主 + ① 为辅**：
- **②**（主）：主进程在 `onDrop` 或「turn 终态且 `isDirty`」时，向已挂载渲染层 push `needs-reconcile{sessionId}`；渲染层监听→立即 `syncFromKernel`（复用既有 dirty→`loadAgentSessionMessagesThunk` 链）。**直接激活「dirty 已置位但 effect 不重跑」的死角，不等 next input。** 已挂载的尾段丢/整轮丢被即时补；未挂载由既有 mount initial-sync(`dirty`/`frameGapSuspect`) 兜底，且其重挂载后 ② 亦会校验。
- **①**（辅）：有界环形缓冲 + 订阅回放（复用 `SessionStreamBus.lastSeq/dropRecord`），对「短暂切换后重订阅」平滑补尾、减少整表快照频率。
- ③ 仅在需要「运行期恒有订阅者」的根治时采用（改动最大，先不做）。
- 单条最小稳妥 = **②**（改动面小、直接命中结构缺口、不依赖 next input）。

## 仍不可判定
- 各 episode 的**精确卸载原因**（纯后台未查看 / 钻取卸载 / 路由切换）——本批仅 main `ipc subscribe` 日志，缺 renderer `unmount/unsubscribe` 带路由/stack 的探针。标 `当前不可判定`；需一次渲染侧运行探针或新增 unsubscribe 日志。
- 8 个 tail-drop 会话是否即用户实际抱怨的那次——时间/形态吻合，但无用户侧确认；`当前不可判定`（不影响机制与覆盖面结论）。

## 附录（本包新增产物）
- `classify_drops.py` → `drop_classify.txt`（63 会话丢帧形态分类：8 partial / 55 full；含每会话 delivered=seq-dropped 与 subscribe 事件对齐）
