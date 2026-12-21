# E12 · REALSTACK_PERF_W69 — `ℱ₁(q)` 真实栈性能与独立性（W69 中层）

> **任务**：在**真实栈**（自有 offset 实例 dev-41，attach 共享核 23336 + 共享桥 8770，只读不重启）上验证——① 每核步 F1 决策 **O(1) 且无 IO**；② 一个**独立 F1 工作进程**（生产 consumer 的进程族）带/不带**事件驱动学习线程**，是否影响真实**核/桥/UI**（并发网络采样）；忙循环学习线程为反例。
> **写面**：`execution/E12/**`、`test_reports/f38/f38b_w69_realstack/**`、`test_reports/instances/OFFSET_REGISTRY.md`（append 领用/释放）。未改 `public/**`、`.eureka/**`、模块0/模块14 产品码；共享核/桥**未重启**。
> **召回（本回合）**：`G0-zero-mask-meta-discipline-ritual`（已加载，中层 ref，串行直接攻坚）· `M4-ringofamphoreus`（本支线执行面可写；共享核/桥只读不重启）· `cross-branch-coordination`（TSL：共享面只读）。
> **三值口径**：本文件是**真实栈并发短窗自检**，**不宣称闭合**；正式验收须经 `test_reports/_harness/test_entry_adapter.py`（通道 A/B）。claim 上限 `real-stack-concurrent（短窗）`，非产品就绪。

---

## §0 交接摘要（三段）

- **(1) 工程过程**：读 `PERF_F1_W66.md` / `WIRING_F1_W64.md` / `STARTUP.md` / `AGENTS §4.15-4.16` → 前置门 → 领用 offset 41 起**一个**自有实例（attach 共享核/桥）→ 写 `execution/E12/w69_realstack_perf.py`（orchestrator + worker：真实 `load_f1_policy`/`decide_f1` + 事件驱动/忙循环学习线程 + 核/桥/UI 并发采样 + O(1)/无 IO/红先证）→ 跑 5 窗口对照 → 精确停止实例释放 offset → 本报告。
- **(2) 交接状态**：`未闭合`。真实栈短窗证据齐；正式 MDLT 适配器未跑；真实 agent 回合驱动的 F1 决策**未注入**（见 §6）。
- **(3) 最终结果**：每核步 F1 决策（真实产品路径 `decide_f1(F1Arm,…)`）p50≈14µs / **p99 34–42µs ≤100µs**，`io_violations=0`（1.5M+ 步）；O(1) 规模不变（真策略 ratio 0.944 vs 线性扫描 20033×）；事件驱动学习线程吞吐 0.938× / CPU 0.4% / 步 p99 +2µs（同进程无影响）；忙循环吞吐 **0.5×**、p999 尾 **14.6ms**、CPU 47.8%（反例成立）；跨进程核/桥/UI 延迟在 idle/s0/f1_base/f1_ev 间**在噪声内**，仅 f1_busy kernel p50 单窗抬高（p99 未变）→ 因果 `当前不可判定`。

---

## §1 前置门结果（先查后起；任一不满足不硬起）

| 门 | 结果 | 判定 |
|---|---|---|
| 空闲内存 `avail ≥ 6144MB`（软目标 8192） | FreePhysicalMemory = **13856MB** | `PASS` |
| 自有 offset 端口段空闲（vite/cdp/api） | offset 41：vite 5214 / cdp 9374 / api 23374 三源 `BIND_OK`（127.0.0.1） | `PASS` |
| 共享核健康 | `GET :23336/healthz` = **200**（owner pid 46108） | `PASS` |
| 共享桥健康 | `GET :8770/healthz` = **200**（owner pid 39292） | `PASS` |
| 他人实例冲突窗 | 基线实例 5173(28160)/9333·23333(32644) 在用（人类基线，未触碰）；offset 41 三口空闲 | `PASS` |

- 起实例（**仅一个**，串行、无窗、detached）：`EUREKA_SPECTRUM_OFFSET=41 python start_dev.py --json` → `status=ready`，`elapsedMs=36514`，`owner_check=ok(child_tree)`；`kernel={backend:prokaryon, port:23336, reused:true}`、`bridge={port:8770, mode:shared-standalone-attach}`、`provider.status=present`、`hsg=attached`。
- 起栈后事实面 owner（作为释放前后对照基线）：5173=28160 / 9333=32644 / 23333=32644 / 23336=46108 / 8770=39292 / 8779=27472；自有 5214=38164 / 9374=49576 / 23374=49576。

> 注：`start_dev --json` 摘要里的 `bridge.pid=32816` 为内部 worker 记录；**实际监听 owner（事实面）= 39292**，释放前后不变（见 §5）。

---

## §2 对照实验表（F1 vs S0；真实核/桥/UI 并发采样）

采样：orchestrator 进程每 200ms 轮询 `bridge /healthz`、`kernel /healthz`、`UI`（CDP `9374` `Runtime.evaluate("1+1")` RTT）。F1 工作进程由 orchestrator 以**独立子进程**（`creationflags=NO_WINDOW`）拉起以隔离 GIL。窗口顺序：idle → s0 → f1_base → f1_ev → f1_busy。单位 µs（RTT 代理，含每调用连接建立开销，跨窗**同比**有意义、绝对值偏大）。

| 窗口 | arm | learning | 时长 | bridge p50 / p99 | kernel p50 / p99 | ui p50 / p99 | err(b/k/ui) |
|---|---|---|---|---|---|---|---|
| idle | — | — | 8.0s | 5487 / 21540 | 5432 / 32300 | 1240 / 75740 | 0/0/0 |
| s0 | S0 | none | 8.2s | 4878 / 46897 | 5253 / 36296 | 1131 / 66401 | 0/0/0 |
| f1_base | F1 | none | 12.3s | 4980 / 21262 | 5468 / 30237 | 1141 / 82475 | 0/0/0 |
| f1_ev | F1 | **event** | 12.3s | 6223 / 23765 | 5332 / 45709 | 1427 / 90369 | 0/0/0 |
| f1_busy | F1 | **busy** | 8.2s | 5645 / 26516 | **11714** / 39775 | 1315 / 92650 | 0/0/0 |

**F1 工作进程每步决策（真实产品路径 `strategy_arms.decide_f1(F1Arm,…)`）**

| 臂 | 步数 | 吞吐 (步/s) | p50 | p99 | p999 | max | 学习 CPU% | 学习更新 | RSS Δ | io_viol |
|---|---|---|---|---|---|---|---|---|---|---|
| S0/none | 0（无 F1 决策） | — | — | — | — | — | — | 0 | +61KB | 0 |
| f1_base/none | 668313 | 55692.7 | 13.9 | 34.1 | 206.7 | 3636.6 | — | — | +5.69MB | 0 |
| f1_ev/event | 626940 | 52245.0 | 15.2 | 36.1 | 211.3 | 3349.3 | **0.4%** | 388（稀疏） | +5.49MB | 0 |
| f1_busy/busy | 222715 | 27830.7 | 14.4 | 41.6 | **14591.1** | 23281.9 | **47.8%** | 381648 | +3.18MB | 0 |

**判读**
- **每核步 p99 ≤ 100µs：PASS**（真实产品路径 34.1–41.6µs，闩值 2.4–2.9× 余量；含 `F1Arm` 的线程局部无 IO 守卫开销；W66 裸 `policy.p()` p99 15µs → 产品路径多出的 ~20µs 主要是 `_no_io` 上下文开销，仍远低于预算）。
- **同进程学习线程**：事件驱动 吞吐 0.938× baseline、步 p99 +2.0µs、CPU 0.4% → **不影响**；忙循环 吞吐 **0.5×**（−50%，与 W66 −41.7% 同向）、p999 **14.6ms** 尾巴（GIL）、CPU 47.8% → **忙循环有害，学习必须事件驱动**。
- **跨进程核/桥/UI**：idle / s0 / f1_base / f1_ev 四窗 p50/p99 均在噪声内（bridge p50 4.9–6.2ms，kernel 5.2–5.5ms，ui 1.1–1.4ms），全部 `err=0`、健康 200；**f1_busy** 仅 kernel p50 单窗升至 11.7ms 但 p99（39.8ms）未随升 → 单 8s 窗、p99 无变化，是否由忙循环因果所致 **`UNDECIDABLE`**（28 核机单核忙循环不足以稳定拖慢独立进程，符合进程隔离预期）。

---

## §3 学习线程资源（CPU% / RSS / p99）

- **形态澄清（承重）**：`producer.py` **当前尚未拉起活体学习线程**（`observe` 不在热路径，`_maybe_step_emit` 仅 `decide_f1` 的 `p()`+一次 roll）。本测的“学习线程”是**设计形态**（`F1Arm.observe` 于稀疏事件驱动线程 / 忙循环反例），非产品已接线实现（同 W66 §5 #3）。
- 事件驱动（设计形态，稀疏 `observe`，~2ms 间隔）：**CPU 0.4% 核**（0.047s / 12s）、更新 388 次、RSS Δ +5.49MB、线程 join 后已退出（`learner_alive_after_join=false`）、步 p99 36.1µs。
- 忙循环（反例）：**CPU 47.8%**、更新 381648、RSS Δ +3.18MB、线程 join 后退出、p999 14.6ms 尾。
- **事件驱动确认**：`event` 臂 `stop.wait(0.002)` 节流 + observe 稀疏 → 低 CPU、无忙轮询；`busy` 臂无节流 → 高 CPU + 吞吐腰斩，作为“不得忙循环”的实测反证。

---

## §4 O(1) 取证（静态 + 运行期 + 规模不变 + 真实产品路径 0 违例）

**① 静态扫描**（`cui/f1/policy.py`、`cui/f1/beta_bernoulli.py`、`cui/f1/features.py`，逐行查 `open(/socket/sqlite3/os.read/os.write/requests/urllib`，忽略注释）：**三文件零命中，clean=True**（见 `results.json.red_first.pair1` 与静态段同源实现）。

**② 运行期无 IO 探针**（线程局部 IOTripwire 覆盖 open/io.open/os.open/os.read/os.write/socket.create_connection/sqlite3.connect）：
- GREEN：真实 `F1Policy().p()` ×50,000 次 → **0 IO 事件**；RED：`_IOLeakPolicy` 内 `open()` → **抛 `IOAttempt`（证据 builtins.open）**。
- 真实产品路径（`F1Arm.p` 自带线程局部 `_no_io` 守卫）：worker 三步臂合计 **1,517,968** 次 `decide_f1`，`io_violations=0`（任一 `p()` 内 IO 即抛 `F1IOViolation`，worker 会记录/失败——未发生）。

**③ 规模不变性（O(1) 非遍历）**：真策略 `p()` p50 小状态 8.9µs → 32 桶全填充 8.4µs，**ratio 0.944（持平）**；对抗 `_LinearScanPolicy`（`p()` 遍历增长列表）8 元 0.4µs → 200000 元 8013.5µs，**ratio 20033×（随规模线性爆）**。⇒ 真实决策为常数时间查表，**无随规模增长的遍历**。

**④ 产品每核步语义**：`_maybe_step_emit` → `decide_f1` 单次 `p()` + 一次 Bernoulli + 记录 propensity（每决策点），无集合遍历、无 IO、无未来/信号泄漏（features 均 t 可见标量）。运行期 0 IO 违例 + 规模不变 + 静态 clean = **O(1) 且无 IO**：`PASS`。

---

## §5 清理记录（收尾即清；按自身 PID 精确；共享 owner 不变）

- `EUREKA_SPECTRUM_OFFSET=41 python start_dev.py --stop --json` → `status=stopped`、`ports_released=true`、`killed=[["start_dev child",3168],["dev(owned)",38164]]`、`guard_stops=[]`；**未按名、未树杀、未触碰共享核/桥**。
- 释放后事实面：自有 5214 / 9374 / 23374 / 23375 = **FREE**；PID 3168 / 38164 / 49576 = **GONE**；无 `w69_realstack_perf` 孤儿进程。
- 共享 owner **释放前后不变**：5173=28160 / 9333=32644 / 23333=32644 / 23336=46108 / 8770=39292 / 8779=27472；共享 `bridge 8770` / `kernel 23336` / 基线 `5173` 健康均 200。
- offset 41 已在 `test_reports/instances/OFFSET_REGISTRY.md` append `IN USE`→`RELEASED` 两行（未改他人行）。

---

## §6 边界（三值不压扁；不宣称闭合）

1. **学习线程未接线**：`producer.py` 无活体学习线程（`observe` 不在热路径）。“学习线程”为设计形态（`F1Arm.observe` 稀疏线程）。真实接线（消费信号流的线程/队列/背压）属接线层后续 → `未闭合`。
2. **真实传入 = 当前不可判定**：未驱动真实 agent 回合（无模型回合注入 → 无真实可逆写 → F1 不会真发 `step:` 点）。worker 直接压 **真实产品决策函数** `decide_f1(F1Arm,…)`；**全量 `CheckpointProducer.feed` + 真实磁盘写** 未跑。真实回合驱动的 F1 决策：`当前不可判定`。
3. **跨进程学习线程→核/桥/UI**：事件驱动 **PASS（噪声内无影响）**；忙循环**跨进程**影响 **`UNDECIDABLE`**（kernel p50 单窗 11.7ms 但 p99 未变，28 核机上单核忙循环不足以稳定拖慢独立进程；同进程吞吐腰斩才是确定反例）。
4. **延迟度量粒度**：核/桥用 `/healthz` RTT、UI 用 CDP `Runtime.evaluate` RTT；均为**服务/主线程响应代理**，绝对值受每次连接建立与机器负载影响，跨窗**同比**参考，不作绝对 SLA。
5. **窗口短**：单窗 8–12s（严格 ≤5min/次、总时长 <10min）；偶发调度抖动会让单窗 p50 漂移，故对“跨进程因果”保留 `UNDECIDABLE`。
6. **不宣称闭合**：本文件为 `real-stack-concurrent（短窗）` 自检；正式 MDLT（通道 A/B）与人类闭环未做，须经 `test_entry_adapter.py`。
7. **未改产品码**：仅新增 harness；未动 `F1Arm`/`decide_f1`/producer 行为。

---

## §7 证据与 task_id

- **权威 run**：`test_reports/f38/f38b_w69_realstack/20261201T045447Z/`
  - `results.json`（全量：meta / snapshot_load / red_first / windows / worker / ui）
  - `summary.txt`（速览）
  - `w69_f1_snapshot.json`（真实 `F1Policy().snapshot()`，360B，经 `load_f1_policy` 真实加载 ok）
  - `worker_{s0,f1_base,f1_ev,f1_busy}.json` + `worker_*.out/err.log`（四臂）
- **代码**：`execution/E12/w69_realstack_perf.py`（新增；orchestrator + worker 同文件）。
- **红先证（≥3 对，均 PASS）**：
  | # | 判据 | RED | GREEN |
  |---|---|---|---|
  | 1 | `p()` 无 IO | `_IOLeakPolicy` → `IOAttempt`（builtins.open） | 真策略 5×10⁴ 次 0 事件 |
  | 2 | O(1) 规模不变 | 线性遍历 ratio 20033× | 真策略 ratio 0.944 |
  | 3 | 忙循环有害 | busy 吞吐 0.5×(p999 14.6ms) | 事件驱动 0.938× |
  | 4 | p99 ≤100µs | `_SlowPolicy` 2312µs | 真策略 25.6µs |
- **task_id（逐字）**：`当前不可判定` —— 本回合为直接会话执行，未见 `task` 工具返回的 `ses_…`；若由拉起方分发，请由拉起方回填真实 `task_id`。
