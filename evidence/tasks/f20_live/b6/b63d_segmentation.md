# F20 B6-3d 段账分解 —— front / tail 重建与压缩目标（B8 收敛压缩批输入）

> **任务**：b63d 三轮（2026-10-08 15:42:55 起，全干净）G1 汇总判红（t_conv = 2.823 / 2.976 / ≈4.2s；R3 >3s，无 ≤2s 轮）后，按 `b6_3c_defect_and_latency_analysis.md` §B.2 口径重建 front/tail，定位主导段。
> **口径（沿 §B.2）**：`t_conv = front + tail`；**front = click → 最慢子会话 kernel cancel**（核日志 `message=cancel`）；**tail = 最慢 kernel cancel → DOM/生命周期收敛观测**。
> **时钟口径**：探针 click wall（epoch 秒）＞ dev stdout（主进程日志 ms）＞ 核日志（UTC，+8h=本地）。主日志 JSONL 仅秒级——本报告一律用 dev stdout ms / 核日志 ms / 探针 `c1_3.kernel_cancel_rel_s`，不用秒级 JSONL 字段。
> **纪律（器械自检）**：全程只读；未改产品/探针、未做任何进程操作。所有引用行均在只读轨逐一实测存在（见 §4）。

---

## 1. 段账表（b63d 三轮）

**证据源**：探针 `test_reports/f20_live/wave/b63d_r{1,2,3}_20261008_154255.json`（`c1_3.kernel_cancel_rel_s` / `mb2.t_conv` / `lifecycle_poll`）；dev stdout `test_reports/f20_live/env/start_dev_f20_base.log`（行 7449-7780=R1；9347-9640=R2；12588-12930=R3）；核日志 `~/.local/share/opencode/log/opencode.log`（07:43:49 / 07:44:45 / 07:46:31 段）；桥 `modules/模块0_核适配层/data/logs/bridge.log`。

| 段 | 定义 | R1 | R2 | R3 |
|----|------|----|----|----|
| click（探针 wall） | 停止点击 | 15:43:49.037 | 15:44:45.006 | 15:46:30.497 |
| **front** | click → 最慢子 kernel cancel | **0.911s** | **0.850s** | **1.251s** |
| kernel cancel（各子） | 核 cancel rel | .802/.829/.911 | .650/.849/.850 | .923/1.088/1.251 |
| t_conv | mb2 双计数器 DOM 收敛 | 2.823s | 2.976s | **未收敛** |
| **tail** | t_conv − front | **1.912s** | **2.126s** | （lifecycle 3.045 → 1.794s；DOM 无终点） |
| tail 占比 | tail / t_conv | 67.7% | 71.4% | ≈（≥59%） |
| MB-1 | 半终止上屏 dt | 44.1ms | 161.4ms | 45.6ms |
| stall | 停留 | 2.427s | 1.113s | 1.839s |
| 短路线（short-circuit） | `shouldShortCircuitTaskStop` 成立数 | 4 | 2 | 4 |
| P1 轮询次数 / P2 派发 | `p1_req_n` / `p2_invoked_n` | 2 / 6 | 3 / 6 | 3 / 7 |

**判读**：**主导段 = tail**（1.79 ~ 2.13s；占 t_conv 的 ~60~71%）。三轮一致。front 为次段（0.85 ~ 1.25s）。

---

## 2. 主进程 ms 级事件时间线（相对 click）

> dev stdout 各轮关键行（P1 IPC / 快照短路 / P3 桥应答 / 终态帧 / cascade）。**终态帧发射时刻 = 停链确证时刻（stop-confirmed）**（C2-1 单点发射）。

### R1（click 15:43:49.037；t_conv 2.823）
| rel | 事件 | dev 行 |
|----|------|--------|
| +0.025 | P1 governance child interrupt IPC requested ×3 | 7449/7459 |
| +0.451 / +0.501 | 短路成立（task1 / task2，P1 轮） | 7539/7543 |
| +0.668 / +0.825 | 短路成立（级联轮重复预检） | 7560/7577 |
| +0.802 / +0.829 / +0.911 | **核 cancel task1 / task2 / gov**（front 终点 .911） | 核 49.839/.866/.948Z |
| +1.330 / +2.238 | P3 interruptGovernanceChildConfirmed bridge response ×2 | 7619/7686 |
| +2.261 / +2.531 / +2.575 / +2.684 | terminal frame emitted ×4（**stop-confirmed**） | 7696/7718/7736/7754 |
| +2.684 | cascade stop 落账 | 7763 |
| **+2.823** | **t_conv（DOM/生命周期收敛）** | 探针 |

### R2（click 15:44:45.006；t_conv 2.976）
| rel | 事件 |
|----|------|
| +0.024 | P1 IPC ×3 |
| +0.591 / +0.822 | 短路成立 ×2 |
| +0.650 / +0.849 / +0.850 | 核 cancel（front 终点 .850） |
| +1.598 | P3 gov bridge response |
| +1.677 / +2.279 / +2.691 / +2.692 | terminal frame ×4（stop-confirmed） |
| **+2.976** | **t_conv** |

### R3（click 15:46:30.497；DOM 未收敛）
| rel | 事件 |
|----|------|
| +0.025 | P1 IPC ×3 |
| +0.699 / +0.934 / +1.075 / +1.847 | 短路成立 ×4 |
| +0.923 / +1.088 / +1.251 | 核 cancel（front 终点 1.251） |
| +1.896 / +2.313 | P3 gov bridge response ×2 |
| +1.971 / +2.980 / +3.633 / +3.945 | terminal frame ×4 |
| — | mb2 DOM 未收敛；lifecycle first_failed 3.045/3.045/2.083 |

---

## 3. tail 组成与压缩目标

tail（dominant）实测构成（结合桥 access log `GET /api/session/status` = busy 轮询 / 预检腿③）：

1. **停链轮 RTT（front 内为主）**：短路成立（+0.45~+1.08）→ 核 cancel（+0.80~+1.25）之间的会话流 POST→核 abort 往返（含桥 accept 排队 + 桥→核响应滞后）。
2. **confirm 尾（tail 主体）**：核 cancel 后协调器 `stop()` 的 probe-then-sleep 循环（`pollBusy` → 桥 `GET /api/session/status`；`confirmIntervalMs=50`）。R1 桥侧可见该子窗 confirm busy GET 仅 3 发且簇集（51.559/51.603/51.707，间隔 44/104ms）⇒ **多子并发轮询各自独立发 GET**（未合并）。
3. **终态帧 → DOM 传播**：帧发射（stop-confirmed）→ 渲染层翻转 ≈0.1~0.3s（R1 帧 +2.53 尾帧 +2.68 vs t_conv +2.82）——**小头**。

**预检腿（front 副段，且制造全局请求风暴）**：`shouldShortCircuitTaskStop` 三腿（腿①本地 DB / 腿②桥 gov-status / 腿③核 busy 对账）。R1 桥侧预检窗（+0.26~+0.81）内 `GET .../status` 5 发 + `GET /api/session/status` 5 发，且 **P1 轮与级联轮各跑一遍同子预检**（短路成立 4 次 = 2 子 × 2 轮）——冗余请求直接抬升全链路 RTT。

### 压缩目标（本批 = B8 收敛压缩；语义保持）

| 目标 | 落点 | 机制 | 命中 tail/front |
|------|------|------|----------------|
| **C1 busy 轮询 coalescing（单飞 + 短 TTL）** | `getKernelBusySessionIds` 停止链**确证轮询面**（confirm `pollBusy` ×2 + `pollKernelSessionIdle` + cascade 快照）；**腿③（`settleTaskChildFromKernelTruth`）保持全新鲜**（f19e2 反激护栏 / 渲染层真值约束） | 同窗多子 / 多轮询共享一次桥 GET 快照（单飞合并在途；短 TTL 合并近同时） | **tail 主体**（confirm 尾） |
| **C2 预检去重** | `shouldShortCircuitTaskStop` 结果按 child+停止周期复用（单飞 + 短 TTL） | 消除 P1 轮与级联轮对同子的重复三腿（含腿③ busy 往返） | front 副段 + 全局风暴 |

预期收益（组合估）：见 §5 与变更档。**单点小改难达 ≤2s**（与 b6_3c §B.4 结论一致）；本批为语义保持项，根因级杠杆（桥 accept 容量硬化 F2/C3）为独立批。

---

## 4. 器械自检（观测动作发生性）

- 已实测存在（>0）：探针 `c1_3.kernel_cancel_rel_s` 三轮（各 3 子）、`mb2.t_conv`、`lifecycle_poll.first_failed_dt`；dev stdout 行 7449/7539/7619/7696/7763（R1）/ 9347/9457/9527/9549/9633（R2）/ 12588/12701/12792/12814/12916（R3）；核日志 R1 cancel 三行（49.839/.866/.948Z）；桥 access R1 窗 `/api/session/status` 与 `/interrupt` 行。
- 未发生动作：零进程操作、零产品/探针写、未跑任何测试。

## 5. 剩余不可达风险（登记）

- **C1/C2 为语义保持项**：其收益来自「减少桥请求数 → 降低风暴窗 RTT」，在 b63d 轻风暴窗（storm_window.total_lines=99 / f21_lines=1）收益偏小；重风暴窗收益更大。
- **tail 的停链往返 RTT**（桥→核 abort 响应 + accept 排队）**不受 C1/C2 直接作用** ⇒ 若 b63e 仍不达 ≤2s，剩余杠杆 = **F2/C3 桥 accept 容量硬化**（backlog 5→大、worker 评估、饱和计数器），或 F21 W10-2 桥容量域。
- **探针 confirm 拍 RTT 与桥 worker/核事件循环占比未分离**（b6_3c §四-1-4 同族，登记）。
