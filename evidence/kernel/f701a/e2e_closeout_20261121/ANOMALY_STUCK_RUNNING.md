# 异常候选：DOM 节点 stuck running / “添加会话”禁用（F701-a closeout 期间发现）

> 发现时间：2026-11-21T11:40–11:43（local 19:40–19:43）
> 栈：dev-77（kernel LISTEN 23349 / bridge 8788 / vite 5250 / CDP 9410）
> 性质：**anomaly candidate（探测结果，非结论）**；本支线未改任何产品代码。

## 触发序列

1. `r17add_cluster_hit_area --mode four_step --build-tree` 于 11:40:31 新建会话并注入建树提示词。
2. 注入成功（kernel `message.user` 落账），根会话产生一条 assistant 消息（228 chunks），
   文本 `我将按指示同时发起三个并行的 task 调用。`，**带 tool_calls 字段**。
3. 之后**没有** `tool.call` / `tool.result`，也**没有** `session.terminal`；事件停在 seq 4。
4. 渲染层节点 `session_1795261231476_etlj3mdes` 属性为 `state=running / activity=running /
   canAct=false`；因此侧栏「添加会话」按钮 `disabled=true`（真实指针可命中但点击无效）。
5. 后续所有 case 的 `new_session` 均失败（15s 超时），A/B/C/D 重跑被阻塞。

## 证据

| 层 | 证据 |
|---|---|
| 核 truth（DB） | `aggregate_id=ses_fdaf7ho7jotrqdma2kokgdpi`：seq0 session.created → seq1 message.user → seq2 session.status(busy) → seq3 message.assistant（tool_calls）→ seq4 part.text；**无 tool.call / tool.result / session.terminal** |
| 核 `/state` | `state=idle`、`terminal_reason=null`、`terminal_event_id=null`、`updated_at_ms=1795261234721`、`run_start_seq=0` |
| 桥 interrupt | `POST /api/session/ses_fdaf.../interrupt` → 200 `{success:true, state_at_accept:"idle"}`，**未产生 terminal** |
| 渲染 DOM | `[data-cluster-node="session_1795261231476_etlj3mdes"]`：`data-cluster-state=running`、`data-node-activity=running`、`data-cluster-terminated=false`、`data-cluster-can-act=false` |
| 侧栏按钮 | `添加会话` `disabled=true`（hit 正常，非遮挡） |
| cherry 登记 | `agents.db sessions` 该行 `agent_session_id=""`（空映射，K2C 差分口径需注意） |

## 影响

- 阻塞：该 UI 状态下无法新建会话 → 所有依赖 `new_session` 的 MDLT case 均 `BLOCKED`。
- 观感：节点常驻 running、终止入口 `canAct=false`，用户无法从 UI 自行恢复。
- 与 KPI 的关系：**不是 P5 KPI 结论**；它是端到端收口过程中的 infra/产品候选缺陷。

## 待归因（二选一或多因）

1. **核侧**：模型返回 tool_calls 但内核未派发（无 tool.call），且未写 `session.terminal` →
   运行态“无终态结束”，属 fail-open/静默错误候选。
2. **渲染侧**：`nodeActivity` 事实源只增不清，未消费 kernel idle/terminal（或该会话缺 terminal
   事件）→ 节点状态永远 running，进而禁用新建按钮。

## 建议（需人类裁决，本支线不执行）

- 选项 A：核侧为“tool_calls 未派发即结束”补终态事件（`reason=completed/aborted`），并复测。
- 选项 B：渲染侧在 kernel `state=idle` 且无 active message 时清除 running 事实。
- 选项 C：允许在 `state=idle` 时启用“添加会话”，不依赖前端 running 集合。

## 恢复动作（仅仪器恢复，非产品修复）

- `Page.reload`（F5 级别，不重启 kernel/bridge/vite/Cherry）后复测 DOM 是否回到 idle、
  「添加会话」是否恢复可用；恢复成功后继续 A–E，并在报告中标注该次 reload。
