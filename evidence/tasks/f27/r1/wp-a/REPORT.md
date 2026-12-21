# R1-1 桥出生 latch（W1-β / G1 状态真相组 · 叶 WP-A）交付报告

> 叶范围：仅 `u0_task_subagent_synthesizer.py` 出生 latch + 对应测试；**不宣称 W1-β / G1 组闭合**。
> 本叶未启 dev / 核 / 桥，未连 4096 / 8770 / CDP，未跑 MDLT；仅 Python 直调测试（无窗）。

## 1. 组级契约对应关系

| 组级契约 | 本叶落点 | 机判证据 |
|---|---|---|
| 出生（`session.created` / 首次登记）不得产生 `completed/succeeded` 证据 | 删除出生时向状态机注入 `busy` | `F-C1-BIRTH-NO-COMPLETE-01`、`F-C1-BIRTH-COMPLETE-NEG-01` |
| `busy` 只能来自真实 `session.status=busy` 观测 | `_seen_busy.add` 全文件唯一写点在 `_consume_status` 的 `if data.get("status") == "busy"`（现 `:259-260`） | 两测试断言出生/updated 后 `child not in _seen_busy` |
| `completed/succeeded` 仅在先有 running/busy 证据时成立 | `_seen_busy` 命中分支保留（真实 busy 后的 idle → succeeded）；无 busy 首帧 idle 不再 settle succeeded | `F-C1-BIRTH-NO-COMPLETE-01`（`unknown`）+ 既有 `test_g6_idle_finish_once` / `test_a_idle_without_cause_stays_completed` 仍绿 |
| `undefined` / `running` / 词表外 token / 无证据 idle ⇒ `unknown`（fail-closed） | 首帧 idle 无 busy 的兜底 `settle_session(child_id, "unknown")` | `F-C1-BIRTH-NO-COMPLETE-01` |
| 无证据不可用「超窗 / 缺席 / 不在 busy」洗成 `succeeded` | 删除 `elif proj_state in ("running","spawning","settling")` 的 succeeded 分支 | RED 两跑证明旧实现会 `completed`，GREEN 转 `unknown` |
| 晚到 cause correction 路径保留 | `_note_terminal_cause` 未改 | 既有 `test_a_late_cancel_reason_corrects_already_completed` 等全绿 |
| 不新增 `cause` / 不改 schema / 不伪造证据 | `u0_subagent_state.py` **零改动**（MD5 与改前快照一致） | 见 §6 |

## 2. 改前 / 改后 `file:line`

### 2.1 `modules/模块0_核适配层/u0_task_subagent_synthesizer.py`

| 位置 | 改前 | 改后 |
|---|---|---|
| `:239-242`（改前 `:239-241`） | `_state.feed_kernel_event(child_id, {"type":"session.status","status":"busy"})`——出生即喂 busy | 删除该注入；改为注释说明「出生只是登记事件，busy 只能来自真实 `session.status=busy`」 |
| `:243-252` | `return [subagent-start ...]` | 不变（仅行号因删除上移） |
| `:259-260` | `if data.get("status") == "busy": self._seen_busy.add(child_id)` | 不变（唯一 busy 写点；`session.updated` / 出生均无旁路写点） |
| `:274-286`（改前 `:273-285`） | 三分支：预结算终态派生 → `failure_kind` failed → **`proj_state in ("running","spawning","settling")` ⇒ `settle_session(..., "succeeded")`（改前 `:280-282`）** → else unknown | 两分支 + fail-closed else：预结算终态派生 → `failure_kind` failed → **else ⇒ `settle_session(..., "unknown")`（`:281-286`）**（删除 succeeded 分支） |
| `:296-297` | 有 busy 的 idle：出表并 `_seen_busy.discard` | 不变 |

> `u0_subagent_state.py`：**未改动**（转移表/`drive_to` 语义无需变更；`settling → unknown` 已是合法边）。

### 2.2 测试文件

- `test_u0_task_subagent_synthesizer.py:282-306` 新增两条判据（ID 逐字见 §3）。
- `test_u0_task_subagent_synthesizer.py:308-323` 反向锁处理（旧期望引文保留 + 改 unknown）。
- `test_u0_subagent_state.py:402-411` 反向锁处理（旧 `assertTrue(isRunning)` 引文保留 + 改为出生不 running，真实 busy 后 running）。

## 3. 先红先证（两跑）

### RED（先改测试，不改产品）

- 日志：`test_reports/f27/r1/wp-a/red_f-c1-birth.log`
- 命令：`python -m pytest "modules/模块0_核适配层/test_u0_task_subagent_synthesizer.py" -q -k "f_c1_birth"`
- exit **1** / 计数 **2 failed, 21 deselected**（pytest 内部 0.95s）/ 墙钟 **2.96s**
- `AssertionError` 原文摘要：
  - `F-C1-BIRTH-NO-COMPLETE-01`（`test_f_c1_birth_no_complete_01`，`:289`）：
    `AssertionError: 'completed' != 'unknown'` → `- completed` / `+ unknown`（出生无 busy 证据时 finish 不得为 completed）
  - `F-C1-BIRTH-COMPLETE-NEG-01`（`test_f_c1_birth_complete_neg_01`，`:301`）：
    `AssertionError: 'completed' == 'completed' : 反事实断言：无 running/busy 证据时 completed 必须失败`

### GREEN（改产品后同一命令复跑）

- 日志：`test_reports/f27/r1/wp-a/green_f-c1-birth.log`
- 同一命令 / exit **0** / 计数 **2 passed, 21 deselected**（pytest 内部 0.51s）/ 墙钟 **2.54s**

> 判据非恒真：RED 期望失败且实际失败，GREEN 期望通过且实际通过（两跑制成立）。

## 4. 既有测试复跑 + 反向锁处理

- 日志：`test_reports/f27/r1/wp-a/green_existing_py.log`
- 命令：`python -m pytest "modules/模块0_核适配层/test_u0_task_subagent_synthesizer.py" "modules/模块0_核适配层/test_u0_subagent_state.py" -q`
- exit **0** / 计数 **50 passed**（pytest 内部 0.66s）/ 墙钟 **2.45s**
- 逐项：synthesizer 23 项 + state 27 项，全部 PASS（0 failed / 0 skipped）。

### 反向锁 1：`test_a_idle_without_busy_finishes_completed_for_real_short_task`（synthesizer）

旧期望原文（逐字保留在注释中）：

```python
self.assertEqual(out[0]["status"], "completed")
self.assertEqual(self.synth._state.project_session(child)["state"], "succeeded")
```

旧口径：出生已 feed busy；R1-1 反转为 unknown（fail-closed）。现期望 = `unknown` / 投影 `unknown`（`:318-323`）。

### 反向锁 2：`test_w3_synthesizer_feeds_registry_and_reads_projection`（state）

首跑既有复跑时该测试红：`AssertionError: False is not true`（出生后 `isRunning` 为 False）。判定 = **旧期望反向锁**（其语义正是「出生已 feed busy」），非产品回归。

旧期望原文（逐字保留在注释中）：

```python
# 生产写面已 ingest：桥侧读投影可见运行中
self.assertTrue(m.project_session("child-z")["isRunning"])
```

处理：出生后改断言 `isRunning == False` + `state == "requested"`；随后注入**真实** `session.status=busy`，再断言 `isRunning == True`（保留原测试「生产写面 ingest + 读投影」的用途），idle 仍为 `completed`（有真实 busy 证据）。

## 5. 残留 / 当前不可判定

1. **未做 live 验证**：本批按 R1 计划不跑 MDLT（通道 B 归 R5）；桥侧真实 SSE 时序下「出生 → busy → idle」与「出生 → idle（短任务）」的实际帧序未在真实核上取证，属当前不可判定。
2. **`_seen_busy` 生命周期**：仍只在「有 busy 的 idle」分支 `discard`；仅 busy 从未 idle 的会话会保留条目（与本改动前一致，未扩大）。非本叶范围。
3. **独立证据路径**（父侧 task part `completed` / 协调器终态 / 持久块 DONE）在本文件尚无消费点；R1-1 只保证「无 busy 不成功」，不新增正向独立证据来源。
4. `u0_subagent_state.py` 的 `map_kernel_event("session.idle") → succeeded` 等其它映射未受本叶影响；若后续有旁路直接调用该映射，仍可能产生 succeeded——需 R1-2/R1-4 在各自写面覆盖。

## 6. 回退点

- 改前快照（只读）：`test_reports/f27/r1/snapshots/pre/modules/模块0_核适配层/u0_task_subagent_synthesizer.py`（MD5 `EEAE58B3A8FB562272682697F7A951D4`）
- 改后 MD5 `BFFF4228FEDD29E73A6D635AFA29BCA2`；`u0_subagent_state.py` 改前/改后 MD5 均为 `37E425EB18D97D428748BD26BC7E3060`（零改动）。
- 工作区无 commit（V=0），不冒充 git 回退。

## 7. 三段交接

- **(1) 工程过程**：读批文档/契约/merged_plan → 先写两条 `F-C1-BIRTH-*` 判据 → RED（2 failed，均 AssertionError）→ 删除出生 busy 注入 + 删除无证据 succeeded 分支 → GREEN（2 passed）→ 复跑既有测试发现 1 条旧期望反向锁（state W3）→ 按引文保留方式修正 → 50 passed。
- **(2) 交接状态**：本叶 **可判闭合（待 G1 lead 汇总/上级审查）**；未宣称 W1-β / G1 组闭合。
- **(3) 最终结果**：出生不再制造 busy 证据；无真实 busy 的首帧 idle 一律 finish `unknown`；晚到 cause correction 保留；`_seen_busy` 唯一写点 = 真实 `session.status=busy`；两文件 50 测试全绿。
