# RED — 修复前：terminal-bearing `session.idle` 被丢弃

- 用例：`test_reports/_harness/e5/test_r15_sidecar_whitelist.py`
- 状态：`FAIL`（exit 1），adapter wall 0.551s / limit 120s，`wall_violation=false`
- run_id（本次 RED 终版）：`20261118T042405Z_508`（`f40/red/summary.json`）
- 代码状态：`trace_sidecar.py` 的 `"terminal"` 分支被临时关闭（消融），fixture = **最终版**（与 GREEN 完全同一份）

## 用例结果（stderr.log 原文）

```text
test_device_self_check_and_red_anchor (...) ... FAIL
test_existing_whitelist_unchanged (...) ... ok
test_no_blanket_expansion (...) ... FAIL
test_non_terminal_frames_still_dropped (...) ... ok
test_terminal_bearing_idle_is_kept (...) ... FAIL
```

## 失败原文（3 处 AssertionError）

```text
AssertionError: 5 != 0 : terminal-bearing session.idle must all be kept; dropped 5
AssertionError: 1 != 0 : only the 1 terminal frame may be kept; got 0
AssertionError: 13 != 8 : kept 8 != expected 13
```

## 红归因锚（三件套）

| 件 | 内容 |
|---|---|
| 缺陷栈 | 三个 `AssertionError` 均指向 fixture → `handle_sse_payload` → `sse_frame_decision` 的**保留判定**（`test_r15_sidecar_whitelist.py:173 / 203 / 231`），非测试基建异常（`errors: 0`） |
| 日志行 | `test_existing_whitelist_unchanged ... ok` + `test_non_terminal_frames_still_dropped ... ok` → 同一装置、同一批次内对照组通过，排除「整体失效」 |
| 状态快照 | 输入 5 条 terminal-bearing 帧（`source_type` / `data.terminal` / `terminal_*` keys / 帧级 `terminal` / full compat）→ 输出 `rows == 0`；同 fixture 中 8 条既有白名单帧 → `rows == 8`（`kept 8 != expected 13`） |

**归因论证**：丢的恰是 `data.status` 缺失的 5 条 `session.idle`，保留的恰是旧白名单 8 条 —— 与修复前过滤逻辑（`session.status` / `status∈busy,idle,retry` / 3 个 type）逐项吻合，故红来自目标缺陷（D-T1 观测盲区），非注入或测试自身写坏。

## 文件

`stdout.log` / `stderr.log` / `result.json` / `time_wall.json`（完整 F40 证据见 `../f40/red/RED-sidecar-whitelist/`）。
