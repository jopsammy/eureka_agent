# 真实 `modules/模块0_核适配层/data/b7/shard.lock` 状态与复跑指纹（第 2 次回炉，2026-12-05）

> 只读快照工具：`modules/模块0_核适配层/b7_shared_guard.py::fingerprint()/parse_lock_pid()`。
> **本文件只读记录；不写/不恢复真实共享锁**（现归产品 worker 所有）。

## 当前产品态（只读快照）

| 字段 | 值 |
|---|---|
| pid | `37608`（产品 B7 worker，归属产品桥 38020 / 核 37500） |
| ledger_realpath | `D:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl` |
| start_time | `2026-12-04T17:33:10.697Z` |
| mtime_ns | `1796405590699045000` |
| size | `195` |
| sha256 | `d6f3d179c838f49b27fbf5edf0a695f1b3cfab2e7dbf65d2574f2b0cb266ea28` |

## 复跑前后（4 组，均为 `kind=unchanged`）

| 批次 | 测试 | before pid | after pid | mtime_ns | sha256 | 归因 |
|---|---|---|---|---|---|---|
| 1 | `test_b7_lock_contention.py` | 37608 | 37608 | 1796405590699045000 | d6f3d179…ea28 | unchanged |
| 2 | `test_b7_protocol.py + test_b7_worker.py` | 37608 | 37608 | 同上 | 同上 | unchanged |
| 3 | `test_b7_bridge_integration.py + test_u0_bridge_standalone.py` | 37608 | 37608 | 同上 | 同上 | unchanged |
| 4 | `test_b7_lock_contention + guard_logic + detach + healthz` | 37608 | 37608 | 同上 | 同上 | unchanged |

> 本轮复跑窗口内**无 external 写入**（产品未重启）。若期间产品重启，归因守卫会读取新锁 pid：非测试登记 PID ⇒ `external`（记录不失败）；仅测试 PID ⇒ 失败。

## 写入史（如实登记）

- **00:33 的写 = 本叶上一轮的一次“恢复写”**（把事故锁写回 pid=29936 原文）——因此上一轮「data/b7 写入=0」不成立，已如实更正。
- **01:30 / 01:33 的写 = 用户 Cherry 重启共享栈时产品 worker 的正常写**（pid 24204 → 37608），**非测试**。
- **本轮**：测试已改为**路径确定性守卫**（主判据）+ 归因感知指纹（次级），不再依赖“全局锁未变”，且全程只读、未写共享面。
