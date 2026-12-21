# R13.5c · D_DOM 二次 commit 精确触发 — 直接观测面与缺口

> 纪律：无法逐事件定位 ⇒ 明确 `UNDECIDABLE` + 缺口；**不得写 0 / 绿**。

## 1. 已直接观测到什么（R13.5b 21 样本）

| 量 | 直接来源 | p50 | p95 | min | max | n |
|---|---|---:|---:|---:|---:|---:|
| D_DOM = commit→`t_ui` | `marks.commit` → probe MutationObserver flip | 36.0 | 69.3 | 27.2 | 95.2 | 21 |
| commit→paint | `marks.commit` → `marks.paint` (next rAF) | 52.8 | 289.1 | 35.2 | 308.5 | 21 |
| `t_ui` vs paint | — | `t_ui` 早于 paint（21/21 方向一致） | | | | |

结论：R13.5b **没有** R13 的 D_DOM 慢簇（R13 ON 9/21 >200 ms）；本批 D_DOM 最大 95.2 ms。
但 **commit→paint 尾部可达 308.5 ms**，说明 commit 之后仍有主进程/渲染主线程占用来不及绘制。

## 2. 为什么「二次 commit 精确触发」仍不可判定

| 需要的观测 | 现状 | 证据 |
|---|---|---|
| commit 序号 / 次数 | `seq = null`（`EUREKA_F02R9B_SEQ` 未开启） | `out/*/timeline.json` → `samples[0].seq = null`；`f02Probe.ts:55 f02Seq`、`ClusterTreeTrigger.tsx` commit effect 已具备，但 env 未开 |
| Chrome trace | `trace_path` **未采集**（probe 无 chrome trace instrumentation；不是“采到 null”） | `raw/b_new_r135b/*.jsonl`；`trace_reason` 字段亦不存在 |
| long task | `long_tasks_ms` **未采集**（无 PerformanceObserver） | 同上 |
| post-commit update 观察 | 无 observer；`settle` 仅 4/21 有值 | `out/*/timeline.json` `marks.settle` |

⇒ 无法区分「首次 commit → DOM」与「二次 commit / post-commit 更新 → DOM」；
36 ms 这个量本身是直接测得的（不是推断），但**它的组成不可判定**。

## 3. 最小补观测（可执行，设计就绪；本轮未跑 → UNDECIDABLE）

1. 运行 env 加 `EUREKA_F02R9B_SEQ=on`（`f02Probe.ts:55` 已实现；`ClusterTreeTrigger` commit layout effect 已调用 `f02Seq('commit', tid)`）；
   `timeline.json` 的 `seq` 会给出**按时间排序的 commit 序列**。
2. renderer 增 `PerformanceObserver({ entryTypes: ['longtask'] })`，把 >50 ms 任务写入 `__f02lt`，随 marks 读回。
3. probe 增 Chrome trace（`Tracing.start` categories `devtools.timeline,blink.user_timing`），记录 `trace_path`。
4. **红先证（两跑制）**：注入一个确定性二次 commit（commit 后 `queueMicrotask`/`setTimeout(0)` 再 setState）⇒ 断言 `commit seq length == 2`（RED 必须抛）；单次 commit ⇒ `== 1`（GREEN）。缺失 seq ⇒ 必须 `null`，不得 0。
5. **判据**：`len(seq) >= 2` 且第二次 commit 与 `t_ui` 的间隔 ≤ 观测窗口 ⇒ 二次 commit 触发成立；`len(seq) == 1` 且 `commit→paint` 仍 >50 ms ⇒ 归因 post-commit 主线程占用（非二次 commit）；无 seq / 无 trace ⇒ `UNDECIDABLE`。

## 4. 本轮判定

**`UNDECIDABLE(D_DOM_second_commit_exact_trigger)`** — 缺口 = commit 序号、long task、trace、post-commit observer 四者在本批均未启用/未实现。R13.5b 的 D_DOM 数值可直接引用（它是直接时间戳差），但其「二次 commit」语义不成立为结论。
