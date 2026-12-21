---
title: "GUI/TUI subagent 运行态非幂等 —— 运行时证据（Leaf B）"
timestamp: "2026-12-10 13:02:00"
investigation: "subagent_state_idempotence_20261210"
leaf: "Leaf B (运行时证据叶, 只读)"
scope: "只读取证；不修改任何产品代码/测试/配置；不重启/不杀进程/不注入运行实例"
method: "popper-sword + popper-sword-coding（六步骨架的 ②③⑤：布探针→证据勘察→先红归因锚）"
verdict: "具体发生=已找到（终态权威存在但直播/投影未收敛，含 4 路状态分叉）；人类原话『UI 卡 running 后刷新才正确』的单次截图=当前不可判定（观测窗未捕获该瞬时）"
---

# Leaf B 运行时证据

> 对端性质 = 确定性机制（coding 域）：GUI 主进程 / 渲染层 / Prokaryon 核 / 登记簿是确定性求值方；其「已收敛到终态」的自我声明不可直接采信，必须以第二证据源（核 HTTP 真值 / agents.db / 黑匣子事件流）对账。

## 0. 一句话结论（供 group lead 直接消费）

1. **终态帧机制只在 `cause=stop-confirmed` 时发射**（全部 18 条 `F20 terminal frame emitted` 的 cause 均为 stop-confirmed，无一例自然完成）。**自然完成的 subagent 永远没有终态帧**——当前实例（12:39 起）内 **0 条终态帧**，而同期自然完成的子会话（如 `ses_437r2eoe…` 12:52:11）核侧已达 `terminal/completed`。直播终态只能靠事件流（`session.idle`/coordinator.diff）/ 反查，无帧兜底。
2. **找到 1 次具体 4 路状态分叉**（同一 child 同时有 4 种终态语义）：`ses_rtn5hrzoz5gtcb4y3blutq3d`（lelouch-a）——发射帧 `{failed, cancelled}`、治理 IPC `state=failed`、核 HTTP 真值 `state=terminal / reason=interrupted`、直播 delegation 投影 `status=idle`。这正是"GUI/TUI 运行态非幂等"的实证。
3. **刷新路径确实用了不同状态源**：`GetHistory`×89、`GET /api/session/status?fresh=1`×58、`kernel mirror reconcile`×11（每次全表重列 1394→1401 全 skip）、`Kernel mirror session registered`×24 —— 刷新走核 HTTP `fresh=1` + 历史重放 + 登记簿，与直播的终态帧/事件流是两套源。这解释了"刷新后正确"。
4. **直播链路存在劣化证据**：核 `/children` 端点 HTTP 404 → 全表扫描兜底（×55）；SSE 重连被核以 `Last-Event-ID` HTTP 400 拒绝（11:47:24 / 11:56:08 / 12:36:18，每次紧邻实例启停边界），伴随 `KernelConnectionError`/`ReadError`（共 108 条）。→ 直播事件在重连窗口可能断档。
5. **人类原话的单次"卡 running 后刷新正确"瞬时截图：当前不可判定**——10 个黑匣子环形快照（12:51–13:02）内所有 delegation 子会话终值为 `succeeded/idle`，无 `running`；且渲染层 `F20 terminal frame consumed/rejected/settle failed` 日志在主进程日志中计数=0（渲染层消费侧观测面未持久化）。缺失项与下次捕获方案见 §6。

---

## 1. 证据源清单与新鲜度（步骤②：观测面/基线）

> 关键纠偏：`C:\Users\jopsa\.local\share\opencode\opencode.db`（56GB）**不是**被测 GUI 的核库——其最近会话全部是本次调查的 agent 编队（`ses_da1…` = Lelouch / general / GN-004：`subagent运行态幂等调查`、`Leaf A code audit`、`Leaf B runtime evidence` = 本叶自身）。被测 GUI 的子会话 `ses_437…`/`ses_bxwchy…`/`ses_rtn5…` 在该库**查无此 id**（逐 id 核验 NOT FOUND）。故本叶不使用 opencode.db 作为 GUI 真值，改用下述 4 源。

| 源 | 路径 | mtime / 时间跨度 | 新鲜度判定 | 用途 |
|---|---|---|---|---|
| 主进程日志（活跃实例） | `…\EurekaAgent\logs\app.2026-12-10.6.log` | 3,162,260B / mtime 12:59:30 / 覆盖 11:44:13→12:57:50 | ✅ 当前实例（12:39 重启后）连续写入 | 终态帧发射、刷新反查、SSE 错误、注册 |
| 主进程错误日志 | `…\EurekaAgent\logs\app-error.2026-12-10.5.log` | mtime 12:38:51；覆盖到 11:56 段 | ⚠️ 界于重启点，仅佐证重启前 | 佐证 SSE/连接错误 |
| 黑匣子环形快照（渲染层直播镜像） | `…\EurekaAgent\blackbox_ring\ring_*.json` | 10 个，12:51:43→13:02:13；`channelAlive=true`、`droppedCount=0` | ✅ 活跃，每 30s 一个 | 直播侧 delegation/tree/事件流真值快照 |
| cherry 登记簿 | `…\EurekaAgent\Data\agents.db` | 774KB / mtime 12:54:50 | ✅ 活跃；`sessions` 表 1415 行 | cherry↔kernel 双向 id、刷新源 |
| GUI 核 HTTP 真值 | `GET http://127.0.0.1:23336/session/{id}` | 单次只读 GET | ✅ 核进程在跑（executor_pid 存在） | 子会话权威终态（terminal_reason） |
| 运行期端口 | `test_reports\runtime_ports.json`=`{api:23333}`；`instances\dev-default\start_dev_state.json`=`kernelBackend=prokaryon,pid=40180,startedAt 12:39:07` | 12:57:59 | ✅ | 实例归属 |
| （排除）核 sqlite | `C:\Users\jopsa\.local\share\opencode\opencode.db` | 56GB | ❌ 为调查编队自身运行时，非被测 GUI | 不采用 |

**当前活跃实例**：`dev-default`，pid=40180，`backend=prokaryon`，端口 cdp=9333/api=23333/核=23336，12:39:07 启动。上文 12:39–13:02 日志与快照均属该实例。11:xx 段为重启前实例，仅作机制佐证，不冒充本次现场。

---

## 2. 具体发生（终态权威存在，但直播/投影未收敛）——步骤⑤ 红归因锚

### 发生 A（最强·4 路分叉）：`ses_rtn5hrzoz5gtcb4y3blutq3d`（lelouch-a / cherry `session_1796875786143_razl10yvg`）

| 通道 | 证据 | 值 |
|---|---|---|
| ① 缺陷证据（发射） | `app.2026-12-10.6.log` **L7981** ts=12:09:47 `F20 terminal frame emitted` `terminal=failed` `reason=human_aborted` `atMs=1796875787938` `childKernelSessionId=ses_rtn5hrzoz5gtcb4y3blutq3d` `childSessionId=session_1796875786143_razl10yvg` `channelId=session_1796874546412_dgper4vv0` | failed |
| ① 缺陷证据（同帧重复发射） | 同文件 **L7982** 同 atMs=1796875787938 `terminal=cancelled`（同一 child） | cancelled |
| ② 日志行（治理 IPC） | **L7983** `P1 governance child interrupt IPC completed` `state=failed` `sessionId=session_1796875786143_razl10yvg` | failed |
| ③ 状态快照（核 HTTP 真值） | `GET /session/ses_rtn5hrzoz5gtcb4y3blutq3d` → `state:"terminal"`, `terminal_reason:"interrupted"`, `updated_at_ms:1796875786957`(12:09:46.957), `parentID:ses_4md75wi2bp3tfrlx3lwn6zsw` | terminal/interrupted |
| ④ 状态快照（直播投影） | 黑匣子 `ring_1796878843926.json`（13:00:43）`delegation.children` 中该 kernel → `status:"idle"`；`tree.nodes` 同 → `status:"idle"`；`stateTimeline` 无 coordinator 终态转移 | idle |

**归因论证**：同一 child 的终态在四通道互不相同 `{failed, cancelled, interrupted, idle}`。发射侧对同一 `atMs` 连发两条互斥终态帧（failed→cancelled），说明终态帧发射非幂等；而直播投影最终停在 `idle`（既非 failed/cancelled 也非 interrupted），说明发射帧未被投影确定性消费/结算。**反驳"测试自身写坏"**：四值均来自产品侧真实日志/核 HTTP/黑匣子，无本叶注入。
**归因二次验证**：同日多实例复现同一 double-emit 模式（见 §4），非单次采样噪声。

### 发生 B（同型·schneizel-b）：`ses_p3dtj3uayp45mfsdu72orvjg`（cherry `session_1796875786165_4f9e81z5i`）

- **L7986** `terminal=failed` reason=human_aborted atMs=1796875787992；**L7987** 同 child `terminal=cancelled` atMs=1796875787993；**L7988** IPC `state=failed`。
- 直播 `delegation.children` 该 kernel → `status:"idle"`（ring 13:00:43）；`tree.nodes` → `idle`。
- 即：发射 `{failed,cancelled}` + IPC `failed`，直播投影 `idle`——同型分叉。

### 发生 C（结构缺口·自然完成无帧）：`ses_437r2eoe53trz6fatxlerzuu`（cherry `session_1796878328808_ek9g5gugb`，title「汇报你的名字 (@general subagent)」）

| 通道 | 证据 | 值 |
|---|---|---|
| 注册 | `app.6.log` **L14830** ts=12:52:08 `Governance child session registered` childKern=`ses_437r2eoe…` childSess=`session_1796878328808_ek9g5gugb` parent=`session_1796878323114_i12esv2ek` | 已注册 |
| 核 HTTP 真值 | `GET /session/ses_437r2eoe53trz6fatxlerzuu` → `state:"terminal"`, `terminal_reason:"completed"`, `updated_at_ms:1796878331117`(12:52:11.117) | terminal/completed |
| 终态帧 | 全日志 grep：该 child 的 `F20 terminal frame emitted` 计数=**0** | 无帧 |
| 直播投影 | `delegation.children`/`tree.nodes` → `status:"succeeded"` | succeeded |

**归因论证**：核侧 12:52:11 已 `terminal/completed`，但终态帧机制**从未**为该自然完成 child 发射任何帧（对比同批 `stop-confirmed` 的 12:09 children 有帧）。其直播终态 (`succeeded`) 只能来自事件流/反查，无帧兜底。→ 自然完成的终态传播**完全依赖**直播事件流；一旦事件流断档即可能停在旧态（running），直到刷新。

### 发生 D（历史佐证·double-emit 跨实例复现）

同日多实例同模式（同一 child `failed` 后紧接 `cancelled` 帧）：
- `app.2026-12-10.1.log` 02:08:45 `failed`(ses_uncdtpoc…, ses_3uuml7mb…) → 02:08:50 `cancelled`（同 2 child）；02:16:51 `failed`(ses_wfjombp5…) → 02:16:52 `cancelled`。
- `app.2026-12-10.5.log` 11:12:53 `failed`(ses_jfrloki…, ses_jnhyrcpj…) → 同秒 `cancelled`（同 2 child）。
- `app.2026-12-10.6.log` 12:09:47（发生 A/B）。
→ 非偶发；是 stop-confirmed 终态发射路径的稳定非幂等形态。

---

## 3. 刷新路径用了不同状态源（步骤③：反查终态为何刷新后出现）

| 刷新源动作 | 证据（app.6.log） | 说明 |
|---|---|---|
| `GetHistory called` | ×89（如 L7992 12:09:48、12:52:36、12:52:37、12:52:03） | 重载历史消息（历史重放） |
| `GET /api/session/status?fresh=1` | ×58（如 L7985 12:09:47 等） | 强制刷新核 `/session/status`（绕过直播缓存） |
| `kernel mirror reconcile done` | ×11（如 L13545 listed=1394 skipped=1394、L14827 listed=1401 skipped=1401） | 全表重列核会话，与本地登记对账 |
| `Kernel mirror session registered` | ×24（如 L14785 12:52:05） | 登记簿镜像行写入 |
| `Eureka stream finished` | L10230 / L14460(12:44:58 c2n6…/mhhmpgixa) / L15027(12:52:36 bxwchy…/i12esv2ek) | 直播流结束点（仅少数主会话记录） |

**结论**：刷新 = 核 HTTP `fresh=1` 真值 + `GetHistory` 历史重放 + `agents.db` 镜像对账；与直播的终态帧(`F20`)/事件流(`session.idle`、coordinator.diff)**不同的源**。故"直播陈旧、刷新正确"在架构上完全可发生——直播收敛只走事件流/帧，刷新走核真值+历史，二者未强制同源幂等。

---

## 4. 统计性观察（时间窗内 终态帧数 vs 已终态 child 数）

**终态帧发射（全 `F20 terminal frame emitted`，跨全部 app 日志，共 18 条）**：
- `app.1.log`×6（02:08:45 failed×2 / 02:08:50 cancelled×2 / 02:16:51 failed / 02:16:52 cancelled）
- `app.5.log`×4（11:12:53 failed×2 / cancelled×2）
- `app.6.log`×7（11:47:54 succeeded×3；12:09:47 failed×2 + cancelled×2）
- `app.log`×1（00:31:03 cancelled）
- **全部 `cause=stop-confirmed`；无一条自然完成帧。**

**当前实例（12:39:07 起）内终态帧 = 0 条**；同期"已注册的治理 child"=9 个（`Governance child session registered`：L7671/7672/7841/7844/13997/13998/14207/14214/14830）。其中仅 `ses_rtn5…`/`ses_p3dtj…` 2 个有帧（各 double-emit），其余 7 个（含 `ses_437r2eoe…` 与 12:43 批次 `ses_jmfh…`/`ses_uvqg…`/`ses_zjpn…`/`ses_gvuyl…`）**0 帧**。

**差集（有终态无帧的自然完成 child，抽样）**：
- `ses_437r2eoe53trz6fatxlerzuu` → 核 terminal/completed 12:52:11，帧=0（发生 C）
- `ses_jmfhffhtn6giu2rupoxauxrn` / `ses_uvqgok77tj7rcpxzoybt3aq7` / `ses_zjpn66jmm2y3w6sub7ksffbi` / `ses_gvuylbtfmpugcl7bby4cl57a` → 核 idle（ring coordinator succeeded 12:43:13/12:44:43），帧=0

> 替代观测面说明：渲染层消费侧关键字 `F20 terminal frame consumed/rejected/registry settle failed/block persist failed` 在主进程日志中**计数=0**（逐文件核验）。主进程实际字符串为 `F20 terminal frame emitted`（非 `emitChildTerminalFrame`）。故渲染层"是否消费/结算"无法从持久化日志直接判定（见 §6 缺口）。可用的替代观测面 = 核 HTTP `/session/{id}`（真值）+ 黑匣子 delegation/tree status（投影）+ agents.db（登记）。

---

## 5. 假设验证（运行时侧；步骤③ 逐条证实/证伪/不可判定）

| # | 假设 | 判定 | 证据 |
|---|---|---|---|
| H1 | 终态帧在自然完成时丢失 | **证实（结构性）** | 18 帧全 stop-confirmed；`ses_437…` 自然完成 terminal/completed 但帧=0；当前实例 0 帧 |
| H2 | 同一 child 终态帧重复/互斥发射（非幂等） | **证实** | `ses_rtn5…`/`ses_p3dtj…` 各 failed+cancelled（L7981/7982、L7986/7987）；同日 ×4 处复现 |
| H3 | 直播投影未收敛到帧终态（分叉） | **证实** | 发射 {failed,cancelled}+IPC failed → 直播 delegation/tree = `idle` |
| H4 | SSE 停顿/重连导致直播事件断档 | **部分证实** | `Last-Event-ID` HTTP 400 @11:47:24/11:56:08/12:36:18；`KernelConnectionError`/`ReadError`×108；但 12:51–13:02 环快照 `channelAlive=true,dropped=0`（该窗健康），故仅在启停边界断档 |
| H5 | 直播 child 发现缺失（`/children` 不可用） | **证实（劣化路径）** | `F20-E1 kernel tree /children unavailable, fallback to full-table scan` ×55（error=`kernel children HTTP 404`，L1189…L7937） |
| H6 | 刷新用了不同状态源 | **证实** | `fresh=1`×58 / `GetHistory`×89 / `mirror reconcile`×11 / 登记 ×24（§3） |
| H7 | token 词表/映射不覆盖 `interrupted` | **当前不可判定（疑点）** | 核真值 `interrupted` → 直播投影 `idle`（非 failed/cancelled/terminated）；是否词表映射缺陷需 Leaf A 静态侧核对 `handleSubagentTerminal`/状态映射表 |
| H8 | 渲染层消费失败（consumed/rejected/settle） | **当前不可判定** | 渲染层消费日志未持久化到主进程日志（计数=0），缺观测面 |

---

## 6. 当前不可判定项 + 缺什么 + 下次捕获最小方案

**不可判定 1：人类原话「UI 卡 running、刷新后 done」的单次瞬时截图。**
- 缺什么：可变现的"渲染层直播 store 在某刻把已完成 child 仍标 running"的快照。现有 10 个黑匣子环（12:51–13:02）内所有 delegation 子会话终值均为 `succeeded/idle`，无 `running`；渲层消费侧日志未持久化。
- 下次捕获最小观测点/命令：
  1. **渲染层日志落盘**：确认/打开 renderer `logger.info('F20 terminal frame consumed', {childSessionId,terminal,reason,matched,written,skipped})` 的持久化通道（若仅 DevTools console → 需临时开 renderer 文件日志），届时以 `matched=0`/`written=false`/`skipped` 直接定位丢失点。
  2. **黑匣子环高密度采样**：对同一 `delegation.children[*].status` 做 1–5s 级连续采样（现为 30s，易漏瞬时），捕捉 `status=running` 而核 `GET /session/{id}` 已 `state=terminal` 的那一拍。
  3. **对账探针**（只读）：脚本对 `agents.db.sessions`（source=delegation, agent_session_id 非空）逐条 `GET http://127.0.0.1:23336/session/{agent_session_id}`，输出 `{delegation_projection_status vs kernel.state/terminal_reason}` 差集——running/非终态 vs terminal 即成 red。
  4. **DB 表/列**：`EurekaAgent\Data\agents.db` → `sessions(id, agent_session_id, updated_at, source, parent_session_id)` + 核 HTTP `/session/{id}` 的 `state/terminal_reason/updated_at_ms`。

**不可判定 2：GUI 核侧 sqlite 真值文件。**
- 缺什么：未在 `EurekaAgent` / `instances\dev-default\` 定位到承载 `ses_437…` 的 sqlite（Prokaryon 核疑为内存+事件日志，或存储路径未在这些目录）。当前以核 HTTP `/session/{id}` 作为真值替代，已足够定性。
- 下次：`start_dev_state.json`/核启动参数中确认 `EUREKA_PROKARYON_*DATA*` 存储根，或直接依赖核 HTTP 真值（推荐）。

**不可判定 3：渲染层 consume/settle 是否执行（H8）**：同不可判定 1 的渲层日志缺口。

---

## 7. 边界与未做（只读纪律自证）

- 未修改任何产品代码/测试/配置；未重启/未杀进程/未向运行实例注入任何动作；仅 2 次只读 `GET /session/{id}`。
- 唯一写入 = 本证据文件。
- 交叉分工：静态侧（`handleSubagentTerminal` 是否映射 `interrupted`、发射路径为何 failed+cancelled 双发、渲染层 consume 条件）归 Leaf A；本叶只交运行时取证。
- 既非"确认修复"，也非"确认通过"；状态 = **未闭合（运行时侧）**：已定位 4 路分叉具体发生 + 自然完成无帧结构缺口 + 刷新异源 + SSE/`/children` 劣化；人类原话单次瞬时=当前不可判定，附捕获方案。
