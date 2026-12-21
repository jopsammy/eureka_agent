# A5 / G04 · P4 定论（实现者视角 · 待独立复核）

> run：`test_reports/f702/a/a5/run-20261125T171308Z/`
> **判定 owner ≠ 实现者**：本文件只给实现者视角判定；未外置独立复核 → 不得据此宣称 A5 点闭合。

## 1. 三值 / 四值

| 对象 | 结论 |
|---|---|
| A5 点（闭合态） | **未闭合** |
| 通道 A 机制级（四项） | **PASS** |
| 通道 B / live 腿（真核/Cherry S=50 扇出 + 1.49s 断连） | **BLOCKED(kernel_window)**（无隔离实例窗口；他路实例在场，按 §4.15 未起隔离栈） |
| 迭代轮次 | round 1，P2 内有一次实现修正（唤醒纪律），未改判据/阈值 → 无需开新轮 |

## 2. S 档结果表（GREEN / coalesce=1，`p3/green.json`）

| S | 上游速率 calls/s | 最大并发上游（订阅驱动数） | 投递 | 断流 |
|---|---|---|---|---|
| 10 | 333.84 | 1 | 21/21 | 0 |
| 20 | 333.98 | 1 | 21/21 | 0 |
| 50 | 333.62 | 1 | 21/21 | 0 |
| 100 | 333.46 | 1 | 21/21 | 0 |

## 3. 判据逐条

| 判据 | 阈值 | 实测 | 判定 |
|---|---|---|---|
| m1 上游速率对 S 斜率 | `<=0.1` | **−0.0042** | PASS |
| m2 最大并发上游（subscription count） | `<=1` | **1**（全档） | PASS |
| m3 投递率 | `==1.0` | **1.0** | PASS |
| m4 断流数 | `==0` | **0** | PASS |

`all_ok = true`。执行经唯一入口 `test_entry_adapter.py`（`p3/f40b` GREEN，wall 33.68s；`p1/f40` RED，16.27s），code-level watchdog armed（110s）。

## 4. 红先证（两跑制，`p1/red_first.json`，coalesce=0）

| S | 上游速率 calls/s | 最大并发上游 |
|---|---|---|
| 10 | 2239.21 | **9** |
| 50 | 2334.23 | **49** |

RED 断言：m1=2.3755（>0.1 失败）、m2=49（>1 失败）→ **assertions_raised=2/2，RED_CONFIRMED**。改后 GREEN：m1/m2 转正、最大并发恒 1 → 去扇出**承重**（load-bearing）成立。

## 5. 是否 O(1) 达成

**是（机制级）**：最大并发上游驱动数恒定 = 1，跨 S=10/20/50/100 不增长；速率斜率 −0.004（≤0.1）。上游拉取仅由单刷新器驱动，下游按会话独立游标分流。

## 6. 残余与回退开关

- 回退：`EUREKA_ROUTER_GLOBAL_COALESCE=0` → `_fetch_events_multi_direct`（逐字节旧语义）。
- 调参：`EUREKA_ROUTER_GLOBAL_REFRESH_MS`(50) / `_IDLE_MS`(500) / `_BUFFER_MAX`(2048) / `_IDLE_EXIT_MS`(5000)。
- **诚实边界**：本机制探针用 keep-alive 池，RED 的上游**请求速率**被池串行压制（≈2200/s 平台），故扇出以**并发驱动数**（9→49）为承重证据，速率斜率作为辅助；这是装置特性，非结论弱化。
- **1.49s 断连**：本 idle 机制探针 `stream_breaks=0`，未复现；需 live 腿（真核 + Cherry）确认，标 `BLOCKED(kernel_window)`。
- live 腿解除条件 = 隔离实例窗口（独立 offset + 独立 userData/CDP + OFFSET_REGISTRY 登记）。

## 7. 未触碰文件（mtime 证据）

本叶写面仅 `session/router.py`（mtime 2026-11-26T01:17:37，A5）+ `session/http_api.py`（01:05:17，C4b）。`session/execution.py` mtime 01:02:59 **未变**。`u0_http_bridge.py`（01:09:33）/ `config.py`（01:10:56）mtime 变化来自**并行 A3/B1 叶**（非本叶）。`public/schema/prokaryon/event_envelope.schema.json` 未变。
