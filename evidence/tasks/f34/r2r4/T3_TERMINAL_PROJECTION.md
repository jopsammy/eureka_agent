# R2-4 · T3 原子终止帧父投影（代码 + 单测证据）

> 叶：W1-β / G2 / R2-4「f34 final（部分）」；组 lead = G2 主会话。日期：2026-10-24。
> 契约依据：M13 `test_reports/f27/v10_3_contract/m13/contract.md` §2.3.2（V-M2 / V-M9 投影子集）、
> §3.2（M2/M3/M4/M9）、§8 G-M13-06/07/17。组级契约：`test_reports/f27/r2r3/g2/GROUP_CONTRACT.md` §1/§2。
> **性质**：本文档登记代码改动与通道 A（单测）证据；**真机 / 内核 M2/M3 / 渲染层窗口 = 当前不可判定**。

## 1. 改动映射（file:line）

| 能力 | 落点 | 说明 |
|---|---|---|
| record → 投影子集 | `modules/模块0_核适配层/f34_eureka_guard.py:718` `_terminal_projection` | 必填 7 字段（`frameId/targetSessionId/parentSessionId/actor/state/cause/confirmedAt`）+ 可选 3 字段（`note/tags/reasonCode`）；无 `frameId` 返回 None（不伪造） |
| cancelReason 携带 terminal | `f34_eureka_guard.py:732` `_construct_cancel_reason(..., terminal=)` | 有 record 才加 `terminal` 键；无 record 不加 |
| 主进程 record → receipt | `f34_eureka_guard.py:1116` `terminate_session` | 收到 `main_result.record` 时，receipt.cancelReason 携带 terminal（M2 父投影） |
| 终止结果/事件携带 terminal | 同上 `terminate_session`（`record_field["terminal"]` / `result["terminal"]`） | add-only；无 record 不添键 |
| 事件观察面补 terminal | `f34_eureka_guard.py:613-631` `emit()` arbitration/terminated 分支 | `cancelReason.terminal` → `result.terminal`（同 frameId） |
| **父 prompt fallback 退役（有 record）** | `f34_eureka_guard.py:1070` `_post_terminate` + `:1041` `_emit_parent_fallback_skipped` | 有 record ⇒ **不调用** `_notify_parent_fallback`，落 `parent_notification_skipped`（`fallbackRetiredCondition='M2/M3_landed'`） |
| fallback 无 record 如实标 unknown | `f34_eureka_guard.py:778` `_notify_parent_fallback`（事件字段 `:868` 起） | `recordAbsent=true` / `parentState='unknown'` / `terminal` 键缺省；**不得**把 unknown 写成已终止 |
| root continuation 标记 | `f34_eureka_guard.py:898` `_root_repacing_event` | `root_repacing_attempt/result` 增 `syntheticContinuation=true` / `newTurn=false` / `originSource='synthetic_inherited'`；child 路径不产生该标记 |
| CANCEL_SOURCES | `modules/模块0_核适配层/f34_hang_guard.py:94` | R2-1 已含 `human`；本叶只补幂等断言（不改语义） |
| HTTP 契约可选字段 | `cherry-studio-v1.9/src/main/services/agents/services/F34EMainActionServer.ts:33/166-258/347` | `idempotencyKey/note(≤120)/tags(string[],去重)/reasonCode(4 字面量+null)`；非法值 400 |
| 第 4 实参透传 | 同上 `:347` `defaultHandlers.terminate` | `terminateClusterNode(sessionId, scope, actorSessionId, options)`（无选项传 `{}`，M13 探针口径） |
| record 原样回传 | 同上 `/terminate` handler | `sendJson(200, {ok:true, result})`，`result.record` 由主进程给出；**不伪造** |

## 2. 语义要点（与 M13 对齐）

1. **单一 fact source**：所有投影（cancelReason.terminal / terminate result.terminal / main_action_ok.terminal）
   的 `frameId` 与主进程 `record.frameId` 同值；本叶不生成第二 record / 第二 frameId。
2. **有 record ⇒ 结构化投影已具备 ⇒ 父 prompt fallback 不用**（不再给父会话发 user message）。
3. **无 record ⇒ fallback 保留**（内核 M2/M3 未落地，旧安全网仍在），但事件必须显式
   `recordAbsent=true` / `parentState='unknown'`，禁止伪造 `cancelled`。
4. **fallback 退役条件** = `M2/M3_landed`（`FALLBACK_RETIRED_CONDITION`，`f34_eureka_guard.py:96`）。
   当前内核 `CancelReason` 仍无 `terminal` / `source=human`（G-M13-08），`task.ts` 后台注入仍无
   `cancelled/taskResult/frameId`（G-M13-09）⇒ **fallback 代码保留**，仅在 record 存在时跳过。
5. **H4=A 窄例外**：root 自身 continuation 标 `syntheticContinuation=true` +
   `originSource='synthetic_inherited'` + `newTurn=false`；`originInputId` 属渲染层 VM，f34 侧
   **不写、不伪造**。child→parent 不存在 synthetic 标记（测试断言 child 事件零命中）。
6. **旧 3 字段请求仍合法**：无选项时解析结果只有 `sessionId/scope/actorSessionId`；HTTP 400 仅对
   非法可选值（`reasonCode` 闭集外、`note>120`、`tags` 非数组/含空项/重复、`idempotencyKey` 空串）。

## 3. 通道 A（单测）证据

### 3.1 主进程 action server（vitest main）

命令（无窗，Python subprocess → node.exe，deadline ≤300s）：

```powershell
node.exe node_modules/vitest/vitest.mjs run --project main --reporter=verbose --no-color `
  src/main/services/agents/services/__tests__/F34EMainActionServer.test.ts
```

结果：**RC=0，Test Files 1 passed，Tests 18 passed / 18**（日志：
`test_reports/f27/r2r3/g2/wp-4/logs/main_F34EMainActionServer.log`）。

新增/强化用例：
- 旧 3 字段载荷向后兼容（不注入可选键）；
- 可选字段解析并以第 4 实参透传（spy 断言）；
- 无选项时仍传 `{}` 作为第 4 实参；
- 非法 `reasonCode` / 超长 `note` / 非数组或重复 `tags` / 空 `idempotencyKey` → 400 且 handler 零调用；
- `/terminate` 响应原样回传 15 字段 `record`；
- 无 record 时响应不出现 `record` 键。

### 3.2 f34 guard（pytest，fake 核/桥/主进程动作 server）

```powershell
python -m pytest test_f34_eureka_guard.py -q
# 23 passed（36.05s）
python -m pytest test_f34_hang_guard_logic.py test_f34_hang_guard_integration.py -q
# 37 passed（8.99s）
```

新增用例（均含 `red_green` 两跑制：先反事实 AssertionError → 再正向通过；落
`test_reports/f34/f34e/main_action/red_green.jsonl`）：

| 用例 | 断言 |
|---|---|
| `test_terminal_projection_retires_parent_prompt_fallback` | record ⇒ `main_action_ok.terminal` / `arbitration.result.terminal` / `cancelReason.terminal` / `terminate_session` 结果 `terminal` 同 frameId；`parent_notification_skipped` 落账；main action 父留言 0 次、桥 prompt 0 次；child 事件无 `syntheticContinuation` |
| `test_record_absent_fallback_marks_parent_state_unknown` | 无 record ⇒ fallback 仍投递；事件 `recordAbsent=true` / `parentState='unknown'`；无 `terminal` 键；无 skip 事件 |
| `test_root_repacing_marks_synthetic_continuation` | root attempt/result：`syntheticContinuation=true` / `newTurn=false` / `originSource='synthetic_inherited'`；起搏投递成功 |
| `test_cancel_sources_include_human_idempotent` | `human` ∈ CANCEL_SOURCES；旧三源仍保留 |

RED 优先证明由 `red_green()` 在每次运行内生成（`mode=RED` 期望 `AssertionError`，随后 `mode=GREEN`）。

### 3.3 typecheck（记录，不归因本叶）

`tsgo --noEmit -p tsconfig.node.json --composite false` → RC=2，唯一错误在
`src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts(291,9)`（TS6133），
**非本叶写面文件**；本叶改动的 `F34EMainActionServer.ts` 无 type 错误。日志：
`test_reports/f27/r2r3/g2/wp-4/logs/typecheck_node.log`。

## 4. 当前不可判定清单（T3）

1. **内核 M2**：`CancelReason.terminal` + `source=human` 未落地（`opencode/packages/schema/src/cancel-reason.ts`），
   父 LLM 实际收到的 task error/tool_result **是否带 terminal** = 当前不可判定。
2. **内核 M3**：后台 `task.ts` 注入仍无 `cancelled/taskResult/frameId`，后台终止向父 LLM 的结构化
   task-result continuation = 当前不可判定。
3. **真机窗口**：本轮未跑 MDLT/CDP、未启 dev、未重启共享核/桥；主进程 `/terminate` 真实
   `record` 与 f34 投影的真实链路 = 当前不可判定（见 `T2_STREAM_EVIDENCE.md` §5）。
4. **渲染层 VM**：`originInputId` 继承 / `newTurn` 派生属渲染层（H3=D），f34 只落事件标记，
   前端呈现 = 当前不可判定。

> fallback 退役判据：仅当内核 M2/M3 落地并通过真机双通道（A+B）后，方可删除
> `parent_notification_fallback` 路径。**本轮不得声称 T3 已闭合**。
