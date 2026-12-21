# R15 W1-E8 · E5 采集器 terminal 白名单修复（证据索引）

> 叶：`R15 W1-E8`（R15 中层派发）｜产物：`test_reports/r15/_harness/e5/trace_sidecar.py` + 新增单测
> 缺陷类别：**D-T1（判据 / 观测盲区）**，不是产品根因。
> 变更档：`.trae/documents/20261118_模块0_采集器terminal白名单.md`（issue_id `模块0-20261118-09`）

## 1. 一句话结论

**已闭合（通道 A）**：采集器现在会落盘 terminal-bearing `session.idle`（`source_type` / `terminal` 对象 / `terminal_*` 键任一命中），既有白名单与普通 idle 的丢弃行为逐项不变；RED（修复前 5 帧全丢）与 GREEN（5/5 用例通过）齐备。

## 2. 缺陷与修复

| 项 | 内容 |
|---|---|
| 修复前过滤 | `trace_sidecar.py:155-161`（旧行号）：`session.status` 或 `data.status∈busy/idle/retry` 或 `type∈{server.connected,session.created,session.terminal}`，其余丢 |
| 被丢的形态 | 桥 compat 回合终态 = `session.idle` + `source_type="session.terminal"` + additive `terminal`（`u0_http_bridge.py:3581-3612`），**无 `data.status`** |
| 作者意图（非缺陷） | 窄白名单是防落盘膨胀的有意设计（独立第二证据源，非全量转录） |
| 修复 | 新增 `sse_terminal_payload()`（对齐 `_bp3_is_terminal_bearing`：`source_type` / 帧级或 `data.terminal` 非空 / `terminal_reason|terminal_event_id|terminal_seq` 存在）与 `sse_frame_decision()` 的 `"terminal"` 分支 |
| 有界性 | 采集/重连/超时/截止/stall/资源断言未改；terminal 每 run 至多 1 帧，`terminal` 仅回显 5 个定长字段 |

修复后位置：`trace_sidecar.py:41-149`（常量 + `_sse_field` / `sse_terminal_payload` / `sse_frame_decision` / `handle_sse_payload`），`trace_sidecar.py:230-264`（`sse_reader` 调用点与 meta 计数）。

## 3. 红先证（同一 fixture 两跑）

| 跑次 | 命令（F40 唯一入口） | 结果 |
|---|---|---|
| RED | `python test_reports/_harness/test_entry_adapter.py --script test_reports/r15/_harness/e5/test_r15_sidecar_whitelist.py --case-timeout-s 120 --whole-timeout-s 120 --case-id RED-sidecar-whitelist --evidence-dir test_reports/r15/w1/e8/f40/red` | `FAIL`，exit 1，wall 0.551s，`{"ok": false, "tests": 5, "failures": 3}` |
| GREEN | 同上 `--case-id GREEN-sidecar-whitelist --evidence-dir test_reports/r15/w1/e8/f40/green` | `PASS`，exit 0，wall 0.535s，`{"ok": true, "tests": 5, "failures": 0}` |

RED 原文（`red/stderr.log`，3 处 `AssertionError`，均来自目标缺陷）：

```text
AssertionError: 5 != 0 : terminal-bearing session.idle must all be kept; dropped 5
AssertionError: 1 != 0 : only the 1 terminal frame may be kept; got 0
AssertionError: 13 != 8 : kept 8 != expected 13
```

同一 RED 跑中，对照组 `test_existing_whitelist_unchanged` / `test_non_terminal_frames_still_dropped` 为 `ok` —— 证明判据有区分力（非恒真），红来自「terminal 帧被丢」而非测试整体失效。

**消融（变因对照，popper 手法 7）**：RED 是在**最终 fixture** 下、把修复分支临时关掉后跑的；关前/恢复后文件 SHA256 逐字一致（`708C3FDA…52B8`），随后仅改了一行 docstring 并重跑 GREEN（终态 SHA256 `3B0AC66D…DFF6`）。时间线见 `ablation/README.md`。

## 4. 器械自检（观测动作确实发生）

- 过滤函数 `sse_frame_decision` 经 spy 计数：调用数 **18 == fixture 帧数 18（>0）**；`counters["frames"] == 18`。
- RED 中该断言（调用数 / frames / `>0`）**先通过**，失败点在其后的保留数断言 → 说明装置在红跑时确实在观测。
- `handle_sse_payload` 写盘条数 == 期望保留数（GREEN 13 条），`bad_json` 路径仍不计数（自检用例覆盖）。

## 5. 回归

| 项 | 结果 |
|---|---|
| 新增单测 | 5/5 PASS（14 类 fixture 场景） |
| E5 采集口径其它用例 | **无**（`_harness/e5` 下只有 `redfirst_e5.py` 的 A-1~A-4 判据，非采集器用例） |
| 冒烟 | `python -m py_compile trace_sidecar.py test_r15_sidecar_whitelist.py` → ok；`trace_sidecar.py --help` → 正常（未接网络） |
| 消费面 | `run_e5.py` 仅以子进程调用本文件；`analyze_e5.py` 只读 `type/sid/status`，新增字段为 additive，不受影响 |

## 6. 边界 / 残余

- 本叶**不使用**通道 B（禁起 dev / 禁 live）。下次 E5 live 重跑时，`sse.jsonl` 应出现 `type=session.idle` 且带 `terminal_*` 的行——那时才可判「桥是否真的送达 terminal」。
- 产品侧的「TX-MAP 静默降级」（E5b 方案 A/B/C）未在本叶处理，仍归另叶 / 人类裁决。
- `sid` 取值口径未改（只从 `data`）；只在顶层带 `sessionID` 的 terminal 帧会以 `sid=null` 落盘（帧不丢）。

## 7. 目录

```text
e8/
  README.md            本文件
  red/                 RED 摘要 + F40 产物副本（stdout/stderr/result/time_wall）
  green/               GREEN 摘要 + F40 产物副本
  f40/red/             完整 RED 证据（含 3 次历史跑：gbk 消息 / fixture 修正前 / 消融终版）
  f40/green/           完整 GREEN 证据（含 1 次 fixture 缺陷跑）
  ablation/            消融用文件快照 + 时间线
  cleanup.json         进程清理对账
```
