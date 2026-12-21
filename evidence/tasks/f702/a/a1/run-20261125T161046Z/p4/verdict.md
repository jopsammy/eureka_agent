# A1 / G01 · P4 定论（实现者视角 · 待独立复核）

> run：`test_reports/f702/a/a1/run-20261125T161046Z/`
> **判定 owner ≠ 实现者**：本文件只给实现者视角判定；未外置独立复核 → 不得据此宣称 A1 点闭合。

## 1. 三值 / 四值

| 对象 | 结论 |
|---|---|
| A1 点（闭合态） | **未闭合** |
| 通道 A 机制级（四项判据） | **PASS**（见 §2） |
| 通道 B / live 腿（真核 21/21 + 单流 30s） | **BLOCKED(kernel_window)** |
| 迭代轮次 | round 1，P2 未 FAIL（P1 RED 为预期反事实失败），无需开新轮 |

## 2. 四项判据逐条（机制级证据原文）

| 判据 | 阈值 | 实测（green） | 反事实（red） | 判定 |
|---|---|---|---|---|
| 单流新建连接速率 ≈0 | `<=0.1 /s` | **0.0 /s**（`gateway_connects_during_window=0`，`window_s=30.002`） | 53.8473 /s（legacy urlopen 每请求新建连接，3 会话 × 3s） | **PASS**（机制级） |
| 无 10048 | `unhandled == 0` | **0**（`injected_10048=1` 故障注入被吸收） | 1（`stream_closed_by_server=true`） | **PASS**（机制级） |
| 21/21 terminal 投递 | `==21` | **21** | 0 | **PASS**（机制级） |
| `ledger_but_not_live=0` | `==0` | **0** | 21 | **PASS**（机制级） |

> 证据：`p3/green.json`、`p1/red_first.json`、`p3/ablate.json`；执行均经唯一入口 `test_reports/_harness/test_entry_adapter.py`（`p1/f40b`、`p3/f40b`、`p3/f40c`），`p0/forensics.json` 为 P0 机制取证。

## 3. 红先证（两跑制）

- **RED**：`p1/red_first.json` → `assertions_raised=4/4`，`RED_CONFIRMED`（改前真实代码 + legacy 连接路径 + 注入）。
- **GREEN**：`p3/green.json` → 4/4 `ok`，`all_ok=true`。
- **消融（修复承重）**：`p3/ablate.json` → `EUREKA_SSE_A1_FIX=0` 下 m2/m3/m4 复现失败（`assertions_raised=3/4`，`load_bearing=true`）；m1 由前序 R15 keep-alive 修复保持 0.0/s。

### 3.1 游标「先推进后 flush」修复的直接对照

- 改前 `p0/forensics.json`：`flush_fail_cursor.fix_on.advanced_after_failed_flush = true`（flush 失败仍推进）。
- 改后 `p3/forensics_post/forensics.json`：`fix_on.advanced_after_failed_flush = false`；`fix_off = true`（开关对照承重）。
- 同次改后取证：注入 10048 + 21 会话 → `m2=0 / m3=21 / m4=0 / stream_closed_by_server=false`（与 `p1` 的 0/21/21 对照）。


## 4. 根因判定

`(c) 写帧丢失（读面瞬态错误含 10048 → SSE 循环退出 → terminal 帧未写出）为主 + (a) 游标在 flush 前推进为放大器；b 订阅时序竞态不成立（连接后 8.2ms 即投递）`；G01 原始「每 50ms 轮询每请求新建 TCP」机制已由 keep-alive 池消除（44.5/s → 0.0/s）。**待独立复核**。

## 5. 残余与回退开关

- 回退：`EUREKA_SSE_A1_FIX=0` 恢复旧语义；`EUREKA_SSE_IDLE_POLL_MS=50` 关闭空闲回收。
- **50ms 轮询保留**：活动期 50ms / 空闲 500ms（默认非关闭）；控制面活动（prompt/interrupt/terminate/adopt/终态观测）可即时唤醒。
- `E10-a` 跨消费者 tail 跳过：语义边界（P0 F-6 复核成立），本叶不改 E9 语义。
- live 腿 `BLOCKED(kernel_window)`：当前窗口他路 F38 exec（PID 34916 / 24814）在场；按 §4.15 未触碰、未起隔离栈。解除条件 = 隔离实例窗口（独立 offset + 独立 userData/CDP + OFFSET_REGISTRY 登记）。
- 迭代内过程态（非产品红）：`p1/f40` = 首次调用因 `whole_timeout_s=290>120` 缺 `--approved-overrun` 被 preflight BLOCKED（未 spawn）；`p3/f40` = 首次 green 尝试因探针心跳缺失触发适配器 `STALL(30s)`（fixture 缺陷，已补心跳后 `p3/f40b` PASS）；两者均保留不编辑。


## 6. 未触碰文件（mtime 证据）

`event_port.py` 2026-11-23 13:59:22 / `execution.py` 2026-11-24 01:32:01 / `u0_http_bridge.py` 2026-11-22 00:00:37 / `u0_kernel_adapter.py` 2026-11-21 23:58:10 / `public/schema/prokaryon/event_envelope.schema.json` 2026-11-25 23:34:33；`session/builtin_tools.py`、cherry 任何文件、`current-note.md` 均未写。本叶写面仅 `session/http_api.py`（mtime 2026-11-26 00:18:32）与 `session/router.py`（00:19:10）。

## 7. 预注册门

`prereg.json` mtime = **2026-11-25T16:11:59.965Z**；P1 首次采样 start = **2026-11-25T16:16:52Z**（adapter run_id 20261125T161652Z）：`prereg.mtime < P1.start` 成立。阈值由 spec 直接给定（`checklist §二 A1`；m1 数值界沿 A5 `<=0.1`），`thresholds.UNMEASURED=false` → 无需 `threshold_manifest.json`。
