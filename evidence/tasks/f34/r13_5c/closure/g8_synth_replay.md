# G8 truth → synth replay（R13.5c closure）

> 证据：`r13_5b/harness/arms_p10/b_new/truth.db`（只读 sqlite，315 events / 45 sessions）。
> 重放器：**同一个** `modules/模块0_核适配层/u0_task_subagent_synthesizer.consume`（桥 SSE tap 的同一实现，无旁路）。
> 脚本：`r13_5c/analysis/g8_synth_replay.py`；结果：`r13_5c/closure/g8_synth_replay.json`。

## 1. 输入（真实 child）

`child = ses_viufi6m3udju5iem3gsd2fbf`（parent `ses_jpktfnblrzgae7lse2l6wokb`；title `… (@general subagent)`）。
truth 事件序列（seq 0–4）：

| seq | type | 备注 |
|---:|---|---|
| 0 | `session.created` | `parentID` + title 签名 → 合成 start |
| 1 | `message.user` | — |
| 2 | `session.status` | `status=busy` → `_seen_busy` |
| 3 | `message.assistant` | tool_calls=task |
| 4 | `session.terminal` | `reason=interrupted`, `terminal_seq=4` |

## 2. 重放结果（红先证 4/4）

| 输入 | start | finish | 判定 |
|---|---:|---:|---|
| **truth-only（5 事件）** | **1** | **0** | **FAIL(truth_only_missing_finish)** |
| truth + synthetic `session.status idle`（live-SSE 等价） | 1 | 1（`status=completed`） | GREEN |
| 去掉 `session.terminal` + idle | 1 | 1 | GREEN（证明 finish 触发是 **idle**，不是 terminal） |

- `RED_truth_only_missing_finish`：truth 只持久化 `session.terminal`，**没有** `session.status idle`；
  合成器的 finish 触发点是 `session.status == idle`（`u0_task_subagent_synthesizer.py:254-324`），
  因此 truth-only 重放**无法重建 finish**。
- `GREEN_finish_trigger_is_idle_not_terminal`：删除 terminal 仍能 finish（加 idle 时）→ 触发源确为 idle。
- `GREEN_finish_status_in_vocab`：`completed ∈ {completed,failed,unknown}`。

## 3. 第二个发现：finish 状态与 truth 终止原因不一致

- truth `session.terminal.reason = interrupted`；
- 但 idle 补帧产生的 finish `status = completed`；
- 合成器的 `_note_terminal_cause` 只识别 `cancelReason`（父 task part），**不读** `session.terminal.reason`。
- ⇒ 即使补上 idle，finish 状态也可能把 `interrupted` 洗成 `completed`。这是**终止语义缺口**。

## 4. 判定与最小下一步

- **G8-synth = CLOSED(mechanism-level)：`FAIL(truth_only_missing_finish)`**；live 路径之所以有 finish，是因为核 SSE 另发 `session.status idle`（truth 未持久化）——**此为推断**（本 closure 未直接观测该 child 的 live SSE idle；机制由 synthesizer 的 idle 触发点 + truth 缺 idle 共同支持）。
- **G8-finish-status = UNDECIDABLE/FAIL(语义)**：terminal.reason 未被 finish 消费。
- 最小补观测/修复（二选一，均需红先证）：
  1. truth 持久化 `session.status idle`（或把 `session.terminal` 投影为 idle），再重放同一序列；
  2. 合成器增 `session.terminal` fallback 分支，使用冻结的 finish 词表（`completed|failed|unknown`）并消费 `reason`（`interrupted → failed`）。
- 红先证：移除 terminal 行 ⇒ fallback 分支下 finish 必须消失（RED）；完整序列 ⇒ finish 存在且 `status=failed`（GREEN）。
