# f34 守卫三项修复 · 红先证（RED_FIRST）

- 叶：GL-S5-W1-INFRA / f34「守卫三项产品红修复」
- 时间：2026-11-03
- 方式：离线（无 dev / 无 CDP / 无共享核 4096 / 无桥 8770）
- 脚本：`red_first.py`（改前证据）；`green_check.py`（改后同断言）

## 一、三案与改前结果

| # | 断言 | 改前实测 | 结果 |
|---|---|---|---|
| ① | 守卫终止后父/根 user message 增量 == 0 | 1（`bridge.send_prompt` 注入 `[F34-E 卡死仲裁]…`） | **AssertionError** |
| ② | 守卫 terminal 归因 == `guard/failed/arbitrated` | `human/cancelled/human_terminated` | **AssertionError** |
| ③ | record 已存在 + 响应 timeout ⇒ fallback 调用 == 0 | 1（回落核直连 + 父消息） | **AssertionError** |

改前命令：

```powershell
cd D:\eureka_agent\test_reports\f34\w1\fix_r1
python -X utf8 red_first.py
```

改前退出码 `1`，`RED_run.log` 记录 3/3 真 `AssertionError`。关键异常原文：

```text
AssertionError: 父/根 user message 增量应为 0，实测 1（[{'sessionId': 'ses_parent', 'text': '[F34-E 卡死仲裁] 子会话已被终止（疑似卡死）。…', 'agent': None}]）

AssertionError: 守卫 terminal 归因应为 ('guard','failed','arbitrated')，实测 ('human', 'cancelled', 'human_terminated')（cancelReason={… 'terminal': {'frameId': 'trm_67f1cbc4_rec', … 'actor': 'human', 'state': 'cancelled', 'cause': 'human_terminated', …}}）

AssertionError: record 已存在 + 响应 timeout 时不得回落补发父消息；实测 fallback 调用 1 次（terminate_calls=1, result={'attempted': True, 'confirmed': True, …, 'terminatedBy': 'f34d_hang_guard', 'terminationPath': 'kernel_direct'}）
```

完整 traceback → `RED_run.log`（35 行，含三条 `AssertionError`）。

## 二、改后 GREEN（同脚本同断言）

```powershell
cd D:\eureka_agent\test_reports\f34\w1\fix_r1
python -X utf8 green_check.py
```

结果（`GREEN_run.log`）：

```text
GREEN ① 父/根 user message 增量 == 0
GREEN ② 守卫 terminal 归因 == guard/failed/arbitrated
GREEN ③ record 已存在 + 响应 timeout => fallback == 0

3/3 green
```

## 三、判据非恒真证据

- 同一脚本、同一断言，改前 3/3 `AssertionError`，改后 3/3 通过 ⇒ 断言具备区分力，非恒真。
- ① 的观测动作：`StubBridge.send_prompt` 实际被调用 1 次（RED）→ 0 次（GREEN）；
- ② 的观测动作：`_construct_cancel_reason` 实际返回 terminal 对象（RED actor=human → GREEN actor=guard）；
- ③ 的观测动作：`StubMainAction.send_parent_message` 实际被调用 1 次（RED）→ 0 次（GREEN），且首次 terminate 超时后新增同 key 重取。
