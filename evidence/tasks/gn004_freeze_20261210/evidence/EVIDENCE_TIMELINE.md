# EVIDENCE_TIMELINE · GN-004 返回后 GUI 冻结（2026-12-10 凌晨）

> 角色：只读证据叶（read-only）。不改产品代码、不重启/终止实例。本文件只给证据与三值判定，不自闭合、不越级宣称闭合。
> 取证时刻窗口：2026-12-10 00:45 — 01:07（本叶自有 ring）；用户事件窗口由核真值 + agents.db + launcher/构建 mtime 重建。
> 证据根：`test_reports/gn004_freeze_20261210/evidence/raw/`（脚本与原始输出）。

---

## 一句话结论

核侧在「GN-004 返回（根会话 `task` 工具结果 00:34:08.428）」之后**持续产出内容**（00:34:10→01:03 共 113 条 message / 342 个 part），而人类在 **00:36:31.069 主动终止（session.terminal reason=interrupted）后内容立刻闪出**——症状与「GN-004 返回时刻」精确吻合。**但「渲染层 messageCount 冻结=渲染层冻结」这条主线程判据不成立**：`messageCount` 是 store 内**合并后 message id 数**（一个回合 ≈ 一条 assistant），单回合持续期间本就恒定；当前运行实例的 IndexedDB 在根会话出流时仍在写（01:03:26），表明当前回合投递可能仍活着。本次事件最可能机制 = **根会话渲染订阅在 GN-004 返回附近瞬时丢失（单句柄订阅引用计数缺陷）→ sessionStreamBus 无订阅者丢帧 → dirty 被置但在“回合持续 busy”期间无法对账（reconciler 每拍 defer）→ 直到终止回合收口才快照补齐“闪出”**。运行实例**确实是 22:56 旧构建**（`preview --skipBuild`），12-09 23:53 的反式对账守卫与 12-10 00:19 的主进程终态对账**均未加载**。

---

## 时间线（事件 / 渲染可观测 / 判定）

| 时间(本机) | 核真值事件（truth_eureka.db） | 渲染层可观测（blackbox ring） | 判定 |
|---|---|---|---|
| 22:56:25 | — | 进程启动 `electron-vite preview --skipBuild`；`out/renderer/index.html` 旧 mtime=22:56:24 | 运行实例=**22:56 构建快照** |
| 22:56:41.570 | — | rendererProbe.hydratedAtMs=1796828201570（此后所有 ring 恒定） | 渲染层**从未重载**（已证实） |
| 00:31:33.265 | user「继续」 msg_bqqjamvtl2hhq5x6r67damhl | — | 上一回合起 |
| 00:34:08.428 | **`tool.result {name:task}`（GN-004 二拉 `ses_cpqj4sr...` 返回）**，seq1797 | —（无 ring 覆盖） | **gn004_return 落点（已证实）** |
| 00:34:10 → 00:36:30 | 连续 reasoning/text/tool/assistant（seq1798–2101，≈30+ message） | —（无 ring 覆盖；人类口述未显示） | **核有内容（已证实）/ 渲染缺内容（人类口述，权威）** |
| 00:36:31.069 | `session.terminal {reason:interrupted}` seq2102（interrupt_id `int_thsopeigsatd2ugitefy4ses`） | — | **终止发生 → “闪出”（已证实终止；闪出=人类口述）** |
| 00:38:34.935 | user「继续」promptSubmit（`submitCount=7`），msg seq2103 00:38:38.088 | ring promptSubmit.atMs 常量 | 新回合起（**当前 freeze 判定对象**） |
| 00:39:42.319 | GN-004 `ses_v6vg2x...`(#21) turn 结束；subagent-finish 00:39:45.629 | — | 另一 GN-004 返回 |
| 00:39:42 → 01:03:18 | 持续 message.assistant/part（45→82→113 message；parts 166→342） | msgCount=24 恒定（00:45:02→01:05:31，均 24） | 核持续有内容（已证实）；msgCount 恒定**不足以证明冻结** |
| 01:03:18.409 | 根 part.text.delta（seq2793） | IndexedDB `000004.log` 于 01:03:26 增长 331940→333608 | 渲染层**在处理流并落 Dexie**（推断，medium） |
| 01:03:25.819 | 根最后事件 tool.call(seq2797)，随后等待子代理 | 根 status=running；子 `ses_sqt7ij...` running | 当前回合未收口（等待子代理） |
| 截至 01:06 | 无 session.terminal（>2102） | msgCount 仍 24，hydratedAt 仍 22:56:41 | **当前回合尚未终止**（已证实） |

---

## 逐 Q 回答（已证实 / 推断 / 当前不可判定）

### Q1 会话映射与规模 —— 已证实
- 映射（`agents.db` `sessions` 行，只读副本 `raw/agents_ro.db`）：cherry `session_1796817130969_oyqwwnd7m` ↔ kernel `ses_etnv4wmvnarga5hxx5os3lcf`；`name="GN004重审修正"`，`model=minimax:MiniMax-M4`，`source=user`。ring `tree` 根节点 id 与 `activeSessionId` 一致。
- 根会话核真值规模（`rm_message`/`rm_part`，`raw/truth_root_dump.txt`、`raw/truth_gn004_window.txt`）：
  - 累计 message：≤00:36:31 = 37；≤00:39:42 = 45；≤00:41:02 = 55；≤00:46 = 82；≤01:03:18 = 112；**当前 113**。part：≤00:39:42=166，≤00:46=253，≤01:03:18=340，当前 342。
  - GN-004 返回（00:34:08）之后新增 message：**≥49 条**（`created_at_ms>=00:39:42` 即 49 条；含 00:34:10–00:36:30 段另有约 30+ 条）。类型：assistant 文本/工具步（`text` 21 / `reasoning` 20 / `tool_call` 68 / `tool_result` 67，仅统计 00:39:42 之后 part）。各条 id/时间/文本长度见 `raw/truth_gn004_window.txt`。

### Q2 渲染层到底缺了什么 —— 当前不可判定（关键更正）
- `rendererProbe.messageCount` 的统计口径（源码 `blackboxHost.ts:226-233`）：
  `st.messages.messageIdsByTopic[buildAgentSessionTopicId(activeSessionId)].length` —— **Redux store 的消息 id 数，不是 DOM**。
- 但 `messageIdsByTopic` 的历史回填是**按回合合并后**的消息（`AgentMessageDataSource.fetchMessages`；注释「合并回合后：一个回合一条消息」）；实时流 `setupChannelStream` 每流复用/新建**一条** assistant。⇒ 单个持续回合内**message 条数恒定是正常现象**，不能据 `messageCount=24` 判「store 缺内容」。
- 因此：**「核有但 store 无」vs「store 有但 DOM 无」当前不可判定**。缺的证据 = 渲染层某 assistant 消息的**块/文本长度**（或 DOM 末条消息文本）；补法 = 启用 CDP（当前 `DevToolsActivePort` 为 12/04 残留，9333 无监听）后 `Runtime.evaluate` 读 store/块，或加一次 renderer 探针。**不得**用 messageCount 当作缺失量（earlier「24 vs 83/94」不可作差）。

### Q3 投递链断在哪一环 —— 部分不可判定
- **(a) 订阅者/丢帧**：`当前不可判定`。原因：① 主进程 `userData/logs/app.2026-12-10.log` = 0 字节、`app.2026-12-09.4.log` 止于 23:59:59（**日志午夜断流，已证实**）；② 当前为 `preview`（非 `[dev]`），主进程 console 未进 launcher 日志（`start_dev_latest.log`/`detached_child.out.log` 只含 watcher host-hb，无 `SessionStreamBus` 行）；③ CDP 未启用。
  - 注意：`eventTail.droppedCount`（ring）是 **blackbox 自身的全局事件尾环**丢计数（00:45≈0 → 01:05≈483，随事件洪峰增长），**不是** `SessionStreamBus` 的 `no subscriber` 计数，勿混。
  - 结构性前提（已证实存在于运行构建）：`sessionStreamIpc.ts:510` 单句柄订阅 `if (activeSubscriptions.has(sessionId)) return` + `:539-543` 无条件 `unsubscribe().delete` ⇒ 同 id 多组件订阅下任一卸载会误杀仍挂载视图的订阅（引用计数缺陷）。该源文件 mtime 2026-12-08 15:34:45 < 启动 22:56 ⇒ **在跑**。
  - 历史同机制（非本次，仅证系统面）：`test_reports/instances/dev-default/detached_child.out.log.2/.3/.4` 中多次 `[SessionStreamBus] stream chunk dropped: no subscriber`（12-05/12-08/12-09 旧跑）。**不可**当作本次 00:34 的证据。
- **(b) 收到 chunk 但未落 store/DOM**：`当前不可判定`（同上缺运行观测）。反证线索：IndexedDB 01:03:26 写出与根 text.delta（01:03:18）相关 ⇒ **当前回合很可能在正常落库**，即当前不是“永久投递全断”。
- **(c) finalReplyReconcile 是否运行/触发**：`当前不可判定`（无 tick/dirty 日志；CDP 不可用）。机制分析（源码 `finalReplyReconcile.ts`）：其 `runAttempt` 在 `isStreaming()` 时经 `shouldDeferWhileStreaming` 判定 `probeKernelRunning(sessionId).running===true` 即**延迟**；根回合全程 `session.status=busy`（整段无 `session.terminal`、无 `session.idle`）⇒ **即使命中 dirty 也会每拍 defer，直到回合终止**。⇒ **「持续 busy 就永远不补」正是本事件的机制性解释（推断，medium-high）**；这与 00:36:31 终止后“闪出”完全吻合。

### Q4 运行实例是否含已落地修复 —— 已证实（陈旧）
- 进程（`Win32_Process`）：PID 14760 = `electron-vite.js preview --skipBuild`，创建 **2026-12-09 22:56:25**；其父 PID 21968 = `start_dev.py --target chatbox --renderer prebuilt --foreground`（22:56:09）。
- 产物/源码 mtime（`raw/stat_build.txt`）：
  - `out/main/index.js` = **23:53:07**（md5 daed3a9a…）；`out/renderer/*` 最新 = **23:53:27**（旧 `index.html` mtime 22:56:24 —— 见 `20261209_模块8_旧内容闪入新对话修复.md` §5.2）。
  - `finalReplyReconcile.ts` = **23:52:36**；`AgentSessionMessages.tsx` = **23:23:59**；`EurekaAgentService.ts` = **2026-12-10 00:19:01**。
- `hydratedAtMs` 全程 22:56:41.570 恒定 ⇒ 渲染层**未重载**。
- 结论：`preview --skipBuild` 在 22:56 读入当时的 `out/`（≈22:56:24 快照）。**12-09 23:53 重建（AL 守卫）与 12-10 00:19 主进程终态对账都不在运行实例内（已证实）**。P 方案 reconciler（文档 20:38，源文件后经 23:52 改动）**很可能已被 22:56 构建包含（推断；out 已被 23:53 覆盖，无法字节核验）**。
- `meta.distMd5.blackbox=8066c0fd…` 与 `modules/模块10_黑盒真相感知/dist/index.js`（mtime 12-04）一致；`idePanel=b4efe9fa…` 与 `modules/模块8_IDE协同面/dist/index.js` 一致 —— 但这是**快照时读盘**，非“已加载代码”证明，不能据此判构建新旧。

### Q5 “终止后闪出”触发链 —— 部分已证实
- **终止点已证实**：`session.terminal {reason:interrupted}` @ **00:36:31.069**（seq2102），`rm_terminal` 行 `interrupt_id=int_thsopeigsatd2ugitefy4ses`、`final_message_id=msg_bqqjamvtl2hhq5x6r67damhl`（00:31:33 的 user）。该终止发生在 **GN-004 返回(00:34:08) 之后**，与“终止后剩余内容闪出”对应（“闪出”=人类口述，权威）。
- 渲染层“终止→重载/快照”具体调用（`loadAgentSessionMessagesThunk`/`syncFromKernel`/remount）无运行日志，`当前不可判定`；代码面存在：终止帧 `complete`/`markComplete`（`AgentSessionMessages.tsx:762-770`）与 mount sync（`:645-788`）会触发核快照。
- **当前回合（00:38:38 起的“继续”）尚未终止**（>seq2102 无 terminal；根 01:03:25 后等待子代理）⇒ 若它确有显示问题，则**冻结仍在持续、终止尚未发生（截至 01:06）**。

### Q6 时间线重建 —— 见上表
- 第一个“核有新增而渲染计数不动”的**可独立核实**样本：本叶自有 ring 从 00:45:02 起 msgCount 恒 24，而核 00:39:42→00:46 增 37 message（**已证实数值**，但**归因存疑**：msgCount 为合并后条数，单回合恒定属正常）。
- 主线程所述「00:41:02 起 24」涉及更早 ring，已随 ring 轮转（仅保留最近 10 份）不在本叶快照内，**当前不可判定**其原文。

---

## 验证 / 证伪了哪些假设

- 证伪①「messageCount 冻结=渲染层内容冻结」：口径是合并后 message id 数（`blackboxHost.ts:232` + `AgentMessageDataSource` 「一回合一条」），单回合恒定正常；当前回合 IndexedDB 01:03:26 仍在写。⇒ 主线程据 messageCount 推断“正在冻结”**证据不足**。
- 证伪②「当前就是整轮无订阅者丢帧」：当前回合（00:38:38 起）核持续出流，渲染层 Dexie 在出流后写出（01:03:26），提示当前投递可能仍活；无 no-subscriber 日志可反证/证成（日志断流）。
- 证成③「运行实例是 22:56 旧构建、12-09 晚修复未加载」：启动时间 vs 构建 mtime + hydratedAt 恒定（已证实）。
- 证成④「GN-004 返回→后续内容→终止→闪出」的时间吻合：task tool.result 00:34:08 → 后续 00:34:10–00:36:30 → 终止 00:36:31（已证实时间点）。
- 推断⑤「持续 busy 使 reconciler 永不补」：源码 defer 分支 + 全程 busy（无 terminal/idle）（medium-high；无 tick 观测）。

---

## 修复叶需要的精确输入（断点与缺失清单）

1. **精确断点假设（需运行期证实）**：根会话 `ses_etnv4wnmnarga5hxx5os3lcf` 在 **00:34:08 附近**丢失渲染订阅 → `sessionStreamBus.listenerCount(sessionId)==0` → 后续根帧被丢并 `markDirty`。需一次带 `sessionId` 的 `subscribe/unsubscribe` + `publish listenerCount` 运行期探针（或开 CDP/主进程 tee）确认。
2. **确认“在跑构建占位”**：需在**新构建 + 重启**后复测；当前 `preview --skipBuild` 不加载 23:53/00:19 修复。特别地，**AL 守卫只增加“回合进行中延迟”**，并不解决“回合持续 busy 时本地无帧无法补”的根问题；P reconciler 的 `defer while running` 即该根。
3. **结构性修复方向（供决策，不实现）**：① 修 `sessionStreamIpc` 单句柄 → 引用计数/多监听；② reconciler 在“本地长时间无帧但主进程 dirty>0 且本地末条 assistant 落后核”时，允许**内容级增量拉取**（而非整轮 defer），或对持续 busy 设“无帧 N 秒 ⇒ 强拉快照（只补不 clobber 已收口块）”。
4. **缺证据补法**：主进程日志恢复（午夜轮转写 0 字节 bug）或对 `SessionStreamBus.publish`/`sessionStreamIpc.subscribe` 增加 ring 字段（listenerCount / drops），使 Q3(a) 可从 ring 直接判。

---

## 原始证据索引（`evidence/raw/`）

- `ring_timeline.txt`、`final_probe.txt` —— ring 逐份 rendererProbe/eventTail（msgCount=24、hydratedAt 恒定、tailDrop 增长、promptSubmit=7）。
- `truth_root_dump.txt` —— 根会话 rm_session/rm_message/rm_part/event 全量摘要。
- `truth_gn004_window.txt`、`truth_gn004_window_console.txt` —— 00:33–00:42 逐事件（含 00:34:08 task tool.result、00:36:31 terminal）。
- `stat_build.txt` —— 构建/源码 mtime + md5 + idePanel 命中。
- 脚本：`dump_ring.py` / `query_truth_root.py` / `query_gn004_window.py` / `stat_build.py` / `final_probe.py`（全部 sqlite `mode=ro`，无写库）。
- `agents_ro.db` / `agents_ro2.db` —— agents.db 只读副本（映射核验）。
