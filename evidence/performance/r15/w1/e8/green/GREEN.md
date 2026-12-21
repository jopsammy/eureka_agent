# GREEN — 修复后：terminal-bearing `session.idle` 保留，其它行为不变

- 用例：`test_reports/_harness/e5/test_r15_sidecar_whitelist.py`
- 状态：`PASS`（exit 0），adapter wall 0.544s / limit 120s，`wall_violation=false`
- run_id（终版）：`20261118T042543Z_28628`（`f40/green/summary.json`）
- 被测文件 SHA256：`trace_sidecar.py` = `3B0AC66D82AD3FDD37CFA0C2DE26E938AA0403CA585DD09047493DFB90DCDFF6`
- 测试文件 SHA256：`test_r15_sidecar_whitelist.py` = `1D2C4A36C6ABAD7A50E22660253CBC962A667AAE76E6A2314320EDA5669CDD76`

## 用例结果（stderr.log 原文）

```text
test_device_self_check_and_red_anchor (...) ... ok
test_existing_whitelist_unchanged (...) ... ok
test_no_blanket_expansion (...) ... ok
test_non_terminal_frames_still_dropped (...) ... ok
test_terminal_bearing_idle_is_kept (...) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.005s

OK
```

## 覆盖判据

| 验收项 | 断言 |
|---|---|
| A 保留 terminal-bearing idle | 5 种载体（`source_type` / 帧级 `terminal` / `data.terminal` / `terminal_*` keys / full compat）全部落盘；`terminal_reason` / `terminal_event_id` / `terminal_seq` / `terminal` 回显正确 |
| B 不改变既有白名单 | `session.status`×4、`server.connected`、`session.created`、`session.terminal`、其他 type + `data.status=idle` 逐项照旧；`status_frames=5` 口径不变；`server.connected` 的 `sid` 仍为 `null` |
| B 不悄悄扩张 | 普通 idle / `terminal={}` / `terminal_reason=null` / `message.part.updated` / `permission.asked` 全部丢弃；200 条 `message.part.updated` + 1 条 terminal → 只留 1 条 |
| C 有界 | `sse_reader` 的 duration/timeout/stall/资源断言未改；terminal 每 run ≤1 帧；`terminal` 仅回显 5 个字段 |
| D 红先证 | 同 fixture 的 RED 见 `../red/RED.md` |
| 器械自检 | `sse_frame_decision` 调用数 18 == fixture 帧数（>0）；`counters["frames"]=18`；保留 13 条；`bad_json` 不计数 |

## 文件

`stdout.log` / `stderr.log` / `result.json` / `time_wall.json`（完整 F40 证据见 `../f40/green/GREEN-sidecar-whitelist/`）。
