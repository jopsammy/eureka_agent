# R15.5 · 4 个尾样本的代码级根因（证据 → file:line）

> 性质：**只读取证 + 已有证据复算**（未新增 live 跑）。T1/T2 给到代码路径；T3 给到代码位置 + **候选机制**，明确标 `UNDECIDABLE(待 1 轮消融)`——不把探测候选写成结论。
> 证据根：`test_reports/r15/w1/e14`（n=21 valid）、`components_n21.json`（本次复算）。

---

## 0. 判据口径（先钉住，防口径漂移）

```text
post_idle = t_frame_emit − first confirm_poll_end.t        (run_e14.py:735-737)
A_main    = t_frame_emit − t_decide                         (probe_r15_e14.py:14)
D_total   = t_ui − t_decide ; D_commit = t_commit − t_store_post ; D_DOM = t_ui − t_commit
D_abort   = t_kernel − t_decide ; B_render = renderer 侧标记跨度
```

确认（结构性，非统计）：E14 每案 `frames.jsonl` 里 `frame_emit.atMs` **逐毫秒等于**第二拍 `confirm_poll.t`。故

```text
post_idle ≡ (poll2.t − poll1.t)  =  wake tick + poll2 duration
```

21 案全部成立（`components_n21.json`）。这就是「尾 = wake 等待 + 第二拍 fresh RTT」的物理来源。

---

## 1. 五类样本（同构分层，1 fast + 4 tails + 1 对照）

| 类 | case | post_idle | wake_d | poll2_d | 归因类 | 结论 |
|---|---|---:|---:|---:|---|---|
| **F 快路径** | c01 | 63 | 55 | 8 | 正常：首拍 busy → 50ms 拍 → fresh false | 设计内 |
| **T1 首拍陈旧** | c03 | 100 | 65 | 36 | 首拍只回显 mirror busy（无 fresh） | **代码级** |
| **T2 fresh RTT** | c07 | 109 | 64 | 46 | 拍间隔 50ms + fresh 核快照 46ms | **代码级** |
| **T3 等待窗饥饿** | c16 / c18 | 196 / 234 | 189 / 204 | 8 / 30 | 等待拍被拉长 139–154ms | **候选（待消融）** |
| **C 对照/离群** | c28 | 0 | — | — | 首拍即 false（fast 结算） | 对照 |

> c28 说明 `post_idle=0` 是真实可达的（首拍就拿到 idle）；它不是器械异常。

---

## 2. T1（c03 = 100ms）：首拍对 mirror busy 无第二证据源

**数字（c03）**

```text
kernel_clear_abs = t_decide + 62.2ms          (trace/c03/kernel_status.jsonl 直连核 /session/status)
poll1  end       = t_decide + 64.2ms   result = true (busy)
wake tick        =  65ms
poll2 end        = +166ms              result = false (fresh)   dur = 36ms
frame_emit       = 同一毫秒
```

**判定**：核真相在 poll1 结束**前 2ms** 已清 busy；但 poll1 仍返回 `true`——因为首拍的 `true` **不是**核观测，而是 mirror 快照回显，且首拍**被禁止**取 fresh。

**代码路径（file:line）**

| 位置 | 内容 |
|---|---|
| `EurekaAgentService.ts:4690-4698` | `mirrorBusy` 判定（mirror.ready ∧ age≤1200 ∧ busy.has(sid)） |
| `EurekaAgentService.ts:4699` | `state.busyPolls += 1` |
| `EurekaAgentService.ts:4700-4705` | `mayRecheck` 要求 `busyPolls >= STOP_FRESH_RECHECK_AFTER_BUSY_POLLS` |
| `EurekaAgentService.ts:234-237` | `STOP_FRESH_RECHECK_AFTER_BUSY_POLLS = 2`（默认） |
| `EurekaAgentService.ts:4706-4708` | 不满足 ⇒ `Promise.resolve(true)`（**首拍必 busy、零 fresh**） |

**触发条件**：停止点击时核仍 busy，但在 poll1 往返窗口内（≈60ms）清 busy。=> 首拍错判 busy，必付一整拍。

**可复现证据**：`cases/c03/{timeline,case,frames}.json*`、`trace/c03/kernel_status.jsonl`。

**红先证设计（修复前必须能红）**：断言 `busyPolls==1 且 mirrorBusy ⇒ 不得在无 fresh 证据时返回 true`（当前实现应 `AssertionError`）。

---

## 3. T2（c07 = 109ms）：拍间隔 50ms + fresh 核快照 RTT 46ms

**数字（c07）**

```text
kernel_clear_abs = +444.5ms   (poll1 在 +402.5ms 结束 ⇒ 首拍 busy 是**正确**的)
wake tick        =  64ms  (设计值 50ms，实测 51–66ms 常态带)
poll2 (fresh)    =  46ms  结果 false
frame_emit       =  poll2 同毫秒
```

**判定**：这一例不是错判，是**设计下限**：`post_idle ≥ 拍间隔(50) + fresh RTT`。要进 100ms，两条腿都得压：拍间隔（事件唤醒）或 fresh RTT。

**代码路径**

| 位置 | 内容 |
|---|---|
| `EurekaAgentService.ts:164` | `STOP_CONFIRM_INTERVAL_MS = 50`（固定 sleep 兜底） |
| `EurekaAgentService.ts:4301-4329` | `waitForKernelBusyChange`：仅在**目标 sid** 的 mirror 事件到达时提前唤醒，否则吃满 50ms |
| `EurekaAgentService.ts:4436-4443` | 只有 `session.status` / terminal 会更新 mirror 并 `notifyKernelBusyMirrorWaiters(sid)` |
| `EurekaAgentService.ts:4500` | `if (event.type !== 'session.status') return` ⇒ **`session.idle` 不触发唤醒** |
| `EurekaAgentService.ts:4649-4669` | `readKernelBusyFreshBounded`：`?fresh=1` 核快照（bypass 120ms/500ms 缓存），超时 500ms |
| `ChildSessionCoordinator.ts:374-395` | `Promise.race([sleep(interval), waitForChange])` |

**结构性事实（核真相 vs SSE 送达）**

`sse_idle_delay_ms` = 目标 sid 的 `session.status(idle)` SSE 到达 − `t_decide`：

| case | kernel_clear_ms | sse_idle_delay_ms | 滞后 |
|---|---:|---:|---:|
| c01 | 74.6 | 117.6 | 43ms |
| c03 | 62.2 | 373.2 | 311ms |
| c07 | 444.5 | 2089.5 | 1645ms |
| c18 | 135.5 | 919.5 | 784ms |
| c16 | 125.1 | 7372.1 | **7247ms** |

⇒ 核 `/session/status` 的 busy 集**早已清**，而镜像拿到的 busy 清除事件晚 0.04–7.2s。**「事件唤醒」在 busy-clear 这条路上结构性地无法生效**（它只对 terminal 早期有效）。所以每一停都必吃满一拍。

**触发条件**：任意正常停止；尾值取决于 SSE 送达滞后与 fresh RTT。

**可复现证据**：`cases/c07/*`、`trace/c07/{sse,kernel_status}.jsonl`。

---

## 4. T3（c16=196 / c18=234）：等待拍被拉长到 189/204ms —— 候选机制，未定论

**数字**

```text
c16: wake_d=189  poll2_d=8   (设计 50)
c18: wake_d=204  poll2_d=30  (设计 50)
```

**判定依据（强结构分离，非统计巧合）**

| 分组 | n | wake_d 带 | 等待窗内 `F02R9B mirror_event` 行数 |
|---|---:|---|---:|
| 其余 19 案 | 19 | 51–66 | **0** |
| c16 / c18 | 2 | 189 / 204 | **24 / 27** |

`wake_d` 与等待窗内镜像事件行数相关系数 **0.995**（双峰；`components_n21.json.wake_vs_storm_correlation`）。
等待窗内**没有目标 sid 的事件**（c16 目标 `ses_uciywav2…` 不在 4256–4423 的 24 条里）⇒ 不是提前唤醒，而是**两个 50ms 定时器都被推迟**。

**候选机制（三选一，必须消融区分，不得写成结论）**

| # | 候选 | 若成立的特征 | 消融 |
|---|---|---|---|
| a | 主进程同步写 stdout 阻塞（每事件 2 条日志：`F20-MIRROR-DIAG evt` + `F02R9B mirror_event`），事件批 → 管道满 → 阻塞 ~50ms 循环 | 等待窗内每批 3–9 条日志后出现 45–55ms 完全静默 | 关 `EUREKA_F02R9B_INSTRUMENT`（少一半写）/ 去掉 per-event `F20-MIRROR-DIAG evt` |
| b | 进程被 OS 调度剥夺（CPU 争用） | 同期 `process.cpuUsage()` 增量 ≈ 0 而 wall 增 ~190ms | 主进程 10ms `setInterval` 滞后探针 + `cpuUsage` 差 |
| c | SSE 读端按 ~50ms 分块交付，定时器因 libuv 定时器合并被顺延 | 关日志后仍复现同形态 | 同上（关日志对照） |

**已排除**：不是 `pollBusy` 慢（poll2_d 8/30ms）；不是 renderer long task（`t_frame_emit` 取自**主进程** dev stdout）；不是 mirror 提前唤醒（无目标 sid 事件）。

**代码位置（候选涉及的唯一热点）**：`EurekaAgentService.ts:4419-4443`（`recordKernelBusyMirrorDelta`：**每事件两条同步日志**）。

**为什么标 UNDECIDABLE**：三候选都能解释同一波形；`a/b/c` 的区分必须靠**一次带内核探针的对照跑**（见 `probe_design.md`）。按波普尔纪律，未消融前不做结论。

---

## 5. 与 A-2 / A-3 判据的关系

- **A-3**：`p95 = 196 > 100` ⇒ FAIL 成立。但构成成分已经拆净：
  - 结构性下限（T2）= 拍间隔 + fresh RTT ≈ 56–96ms；
  - T1 = 首拍无可用的第二证据 ⇒ 必多付一拍；
  - T3 = 等待拍被拉长（环境/装置敏感）。
- **A-2**：`branch=fast` 0/21 的根因与 T1/T2 同源（canonical 已 emit、镜像也清 busy，但结算从不走 fast）——口径冲突仍按 `tasks.md E14-U1` 待裁，本文件不重开。

---

## 6. 结论分级（严格三值）

| 项 | 级别 |
|---|---|
| T1（c03）根因 | **已定位（代码级）** |
| T2（c07）+ 全案 50ms 下限 | **已定位（代码级 + 结构性事实）** |
| T3（c16/c18） | **UNDECIDABLE（代码位置已锁定，机制待 1 轮消融）** |
