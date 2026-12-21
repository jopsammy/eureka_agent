# D_DOM 二次 commit — 插桩现状、缺口与最小观测（R13.5c closure）

> 纪律：无法逐事件定位 ⇒ `UNDECIDABLE` + 缺口；**不写 0 / 绿**。
> 本轮 closure **未跑 live**；以下是可直接执行的补观测设计。

## 1. 已有直接证据（R13.5b 21 样本）

| 量 | p50 | p95 | max | 说明 |
|---|---:|---:|---:|---|
| D_DOM（commit→t_ui） | 36.0 | 69.3 | 95.2 | 直接时间戳差 |
| commit→paint | 52.8 | 289.1 | 308.5 | 附加观测（B_render 之后） |
| t_ui→paint | 12.0 | 254.9 | 256.6 | paint 调度（见 `commit_to_paint.md`） |

⇒ D_DOM 本批**没有** R13 的 >200 ms 慢簇；但「是否发生过第二次 commit」仍无法从 first-write-wins 的 `commit` mark 读出。

## 2. 已有但未启用的插桩（关键）

| 项 | 位置 | 状态 |
|---|---|---|
| `f02Seq(stage,id)` | `cherry-studio-v1.9/src/renderer/src/services/subagent/f02Probe.ts:55-67` | **已实现**；仅当 `EUREKA_F02R9B_SEQ=on` 且 `EUREKA_F02_INSTRUMENT=on` 时写入 `__f02seq` |
| `f02Seq('commit', tid)` | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx:1608` | **已接线**（commit layout effect） |
| `f02ReadSeq()` | `f02Probe.ts:69-76` | **已实现** |
| probe 读取 `seq` | `r13_5b/harness/probe_r13_5b.py:984` `READ_MULTI` → `seq:(window.__f02seq||null)` | **已接线** |

**R13.5b 为什么 `seq=null`**：运行 env 未设 `EUREKA_F02R9B_SEQ=on`（`launch_dev51_r13_5b.py` 只设了 `EUREKA_F02_INSTRUMENT=on`）。
⇒ **commit 序号只需开启该 env + 重跑 1 片即可获得**，无需改产品代码。

## 3. 仍缺的观测面

| 缺失 | 最小插桩点 | 用途 |
|---|---|---|
| long task | `f02Probe.ts` 增幂等 `PerformanceObserver({entryTypes:['longtask']})` → `__f02lt`（>50 ms 任务的时间/时长） | 解释 t_ui→paint 254.9 ms 的主线程占用 |
| post-commit update | `ClusterTreeTrigger` commit layout effect 之后增 `f02Seq('post_commit', tid)`（useEffect） | 区分「首次 commit」与「post-commit 再更新」 |
| chrome trace | probe 增 `Tracing.start`（`devtools.timeline,blink.user_timing`），落 `trace_path` | 逐事件定位（commit/layout/paint） |
| seq 落盘 | probe 已读 `seq`；分析器把 `len(seq)`、seq 时间序列写入 per-sample ledger | 逐样本判「是否有第二次 commit」 |

## 4. 最小可执行观测（下一轮；墙内）

1. 独立实例（offset 51：vite 5224 / cdp 9384 / api 23384；prokaryon 23336 / bridge 8771），**≤3 case/片、整片≤300 s、单案≤120 s、stall 30 s**。
2. env：`EUREKA_F02_INSTRUMENT=on` + `EUREKA_F02R9B_SEQ=on`（+ 可选 longtask observer）。
3. 每样本读 `__f02seq`，判据：
   - `len(commit_seq) >= 2` 且第二次 commit 在 `t_ui` 前 ⇒ **二次 commit 成立**；
   - `len(commit_seq) == 1` ⇒ **无二次 commit**；`commit→paint` 尾归 post-commit 主线程占用；
   - `seq == null` / `len == 0` ⇒ **器械未生效 → UNDECIDABLE**（不得写 0）。
4. **红先证（两跑制）**：在测试 flag 下 commit 后 `setTimeout(()=>setState(x+1),0)` ⇒ 断言 `len(seq)==2`（RED 必须先证单次 commit 为 1）；单次 ⇒ `len==1`（GREEN）。
5. 若 `len>=2`，再读第二次 commit 与 `t_ui` 的间隔，占比 = `(t_ui - second_commit)/D_DOM`。

## 5. 本轮判定

**`UNDECIDABLE(D_DOM_second_commit_exact_trigger)`** —— 原因 = 本 closure 未跑 live；`seq` 插桩已就绪但 env 未开；longtask/trace/post-commit 观察未实现。
**置信**：缺口真实（高）；一旦按 §4 跑 1 片，即可给出「逐样本是否有第二次 commit」与占比。
