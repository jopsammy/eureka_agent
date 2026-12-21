# W13-A 报告 · 窗口状态机形式化 + 属性测试锁死 + 修复（续接 W12-A）

> 执行叶：f38-b W13-A（叶；G0 点名锚定 #1 上级指定角色）。真实 UTC run 根：`test_reports/f38/f38b_w13_semantics_20261125T082732Z/`。
> 生产端：`modules/模块14_崔判官系统/cui/producer.py`（**未动 prokaryon / opencode / 采集侧**）。

## 1. 一句话状态

状态机规格齐（`WINDOW_SEMANTICS.md` I1–I6 + 去重键）；属性测试 **RED→GREEN 成立**；**跳号被属性测试以合成最小序列复现为 double-advance 并被修复**；真实保存的 106 帧本身不跳号（W12-B 的跳号帧未落盘，已如实登记）。

## 2. I1–I6 与边界去重键（规格原文摘要）

- **I1** window_index 单调不减｜**I2** 每 boundary 恰推进 1（有 activity 的 turn）｜**I3** step_publish 永不推进｜**I4** 读-only turn 也推进且该窗 checkpoints=0｜**I5** 重复边界只推进一次｜**I6** 灾点落无检查点窗 A=0（不借邻窗）。
- **去重键（真实帧证据）**：`durable.seq`——106 帧回放三回合 `session.terminal` seq=**19/54/105**（递增）；边界帧 `data` 无 `message_id`/`turn`。**跨类型同一 turn（status-idle 与 terminal，seq 不同）无共享稳定 turn 键 → 当前不可判定**；替代方案 = **活动边沿武装**（仅"新 tool_call：pending 或未见 `tool_call_id`"武装；`tool.result` completed/error 且已见 call_id 不武装）。tool 身份键 = `tool_call_id`（call↔result 共享，实测均为 `call_00_WBvrYWb0mh2F5SR8FSDA3451`）。

## 3. 属性测试（RED 最小反例 / GREEN）

- 文件：`modules/模块14_崔判官系统/tests/test_f38b_window_semantics.py`（200 序列 + 最小 + 真实 106 帧）。
- **RED（W12 快照 `gate/producer_before.py`，sha8 `12c264b8…`）**：200 序列中 **162 违例**；最小序列 **推进 2 次**（期望 1）。
- **最小反例帧序列**：`busy → tool.call(write,c1) → tool.result(c1) → session.terminal@10 → tool.result(c1)【游离/已见】→ session.status{idle}@11` ⇒ W12：2 次推进；W13：1 次。
- **GREEN（修复后）**：200 序列 **0 违例**；最小序列 **1 次**；真实 106 帧内部 turn 计数 = **3**（3 terminal，S0 与 S2 一致）。
- 证据：`evidence/red_green_w13.json`（`RED_true=true` / `GREEN_true=true`）。

## 4. A3 改动 file:line + 回归

- `cui/producer.py`：`_SessionBuffer.seen_call_ids`(:331)、`last_boundary_seq`(:334)；`feed` idle 去重(:521–532)；`_observe_tool` 仅新 call 武装(:583–598)；`_finalize` 单点 +1 不变(:866–868)。
- 生产 SHA256=`6b61d41101dcff4ff86f26c9a44b926c57d10a6f5c170cc23792f7b7208ab7df`。
- 回归：`test_f38b_window_semantics.py` + `test_f38b_wiring_s0_regression.py` + `test_f38b_wiring_strategy.py` = **19 passed**；真实 106 帧 S2/S0 内部窗计数=3（无跳号）。
- **S0 无漂移**：S0 仍每 turn 恰 1 推进（真实 106 帧 counter=3），产品默认 off/S0 未改。`test_cui_producer.py` 为脚本式 harness（无 pytest 用例，本轮未跑，存证）。
- 变更档已追加：`.trae/documents/20261124_模块14_f38b多窗turn核算修复.md`（W13 段）。

## 5. 诚实登记（未强行归因）

- 真实保存的 106 帧在**当前 W12 快照与修复版**下都给出 S2 `{1,2,3}` / S0 `turn:1,2,3`（**不跳号**）；因此 `{1,3,5}` **无法用已保存真实帧复现**。
- W12-B 的真实多回合帧**未被驱动落盘**（driver 只写 step_trace），故无法直接取证其确切 frame 形态。
- 因此本报告**不以合成序列冒充"W12-B 真实原因已证"**：只证明 double-advance 机制存在（合成最小序列 + 真实 `durable.seq`/`tool_call_id` 字段佐证），并在生产端结构性消除（游离 result 不武装 + seq 去重）。若主线程需坐实 W12-B 具体帧源，应让后续采集**落盘原始 replay** 再判（另源可能性：采集/驱动侧 turn 合并）。

## 6. 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7（人类免协同）｜lelouch#role=叶（上级指定 #1）。
- 规格+RED：M4=叶交付不裁定｜TSL#I-7 只写 W13 面｜lelouch#code-level、失败即落盘反例。
- 修复+回归：M4=叶交付｜TSL#I-7｜lelouch#自建结论交 group lead 独立复核（不自闭合）。
- 收尾/报告：M4=叶产物=本报告+证据｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包。

## 7. 证据索引

- `test_reports/f38/f38b_w13_semantics_20261125T082732Z/`：`gate/producer_before.py`（W12 快照 sha8 12c264b8…）、`driver/w13_redgreen.py`、`evidence/red_green_w13.json`、`_RUN_ROOT.txt`。
- 规格 `execution/E3/WINDOW_SEMANTICS.md`；测试 `modules/模块14_崔判官系统/tests/test_f38b_window_semantics.py`。
