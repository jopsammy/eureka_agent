# R8 P 真实数据源取证（只读）

> 未发新会话、未打断当前活测；仅读 `agents.db` / kernel sqlite / CDP page websocket。

## 1. 会话映射（agents.db）

`C:\Users\jopsa\AppData\Roaming\EurekaAgentDev\Data\agents.db`
R8 现场 21 个 store child 全部有 `sessions.agent_session_id`（kernel `ses_...`），无缺失映射。

## 2. IPC 历史（CDP 只读）

`window.electron.ipcRenderer.invoke('agent-message:get-history', { sessionId })`：

- 21/21 `status=ok`（非 `unavailable` / `confirmed-empty`）。
- 真实汇报样本：
  - `session_1792942013736_op6rg720u` → assistant main_text = `general`（7 字）
  - `session_1792942043924_08hesyz0b` → assistant main_text = `我是 opencode CLI agent，模型标识为 Cherry-deepseek/deepseek-flash。`（59 字）
  - `session_1792942046404_o5d7m0peb` → assistant main_text = 2567 字
  - `session_1792942103916_ral13r9q9` → 4 条消息（两回合），末条 assistant = 2300 字
- 真无汇报样本：
  - `session_1792942044192_lvejxna1p` / `session_1792942095624_hlaj7eb5w` → assistant `main_text` 为空（不是取不到）。

## 3. 当前 live Dexie subagent blocks

根 topic `agent-session:session_1792941968740_hp8tr6bkf` 的 blocks：
- decision 均为 `核态对账：…` / `状态对账：…` / 空；
- 无「真实子→父投递」decision。

⇒ E3「通用对账不冒充汇报」成立；剩余风险在**终止/状态文案形态**与**多 assistant 解析**。

## 4. 终止/状态文案生产常量

- `delegationAbort.ts:105` → `人类终止（已取消）`
- `useClusterTreeActions.ts:165-166` → `人类终止 · <reason/note>` / `执行失败 · <reason/note>`
- `subagentCallbacks.ts:498` → `run 重激活：同一子会话再次委派，运行中`
- `terminalFacts.ts:290-296` → `人类终止 · …` / `执行失败 · …`

以上均已加入 `reportSourceModel` 的终止/权威状态判定与测试。

## 5. 父消息证据（残余）

kernel `part.state.output` 存在：
`<task id="ses_..." state="completed"> <task_result> general </task_result> </task>`
但主进程 `kernelMessagesToPersisted` 只取 `state.content`，未把 `state.output` 写入 `ToolMessageBlock`。渲染层因此无法在 P 叶内定位「父消息已收到」的原文；需主进程改动 + 重启 dev，本叶按约束不执行。
