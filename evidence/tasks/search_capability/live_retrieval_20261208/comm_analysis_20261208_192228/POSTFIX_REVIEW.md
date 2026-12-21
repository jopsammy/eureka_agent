# §10.1 post-fix 复核证据（comm_analysis_20261208_192228）

> **性质**：只读复核（读变更档 / 证据 / 实现代码 + 真值库交叉对账）。不改代码、不改 §一–§十 原文，仅追加 §10.1。**不自闭合**。
> **复核对象**：E 线「工具批并行化」——`.trae/documents/20261208_模块i_工具批并行.md`；证据 `../tool_parallel_20261208_192029/`；实现 `modules/模块i_EurekaProkaryon/session/execution.py`。

## 1. 代码核对（implementation.py 事实）

| 项 | 位置 | 事实 |
|---|---|---|
| 安全集合 | `execution.py:284` | `PARALLEL_SAFE_TOOLS = frozenset({"glob","grep","list","read"})` |
| 开关 | `execution.py:289-292` | 默认开；`EUREKA_TOOL_PARALLEL=0/false/no/off` 关闭 |
| 上限 | `execution.py:295-298` | 默认 4，钳制 1..8；`=1` 顺序 |
| 并行门 | `execution.py:2690-2694` | `enabled and workers>=2 and len>1 and all(name in SAFE)` |
| 并行执行 | `execution.py:2747-2808` | ThreadPool `min(workers,len)`；`copy_context().run`；worker 只算 result；原序装配 `results_by_pos`→`executed` |
| 顺序臂 | `execution.py:2701-2723` | 非安全 / 混合批**逐字保留原顺序** |
| 安全边界 | worker `_dispatch_tool_safe:2810-2817` | 不写事件/缓存/append；异常回传主线程兜底 |
| 取消 | `:2788-2797` | 0.1s 周期查 `_turn_cancelled`；运行中工具不可中断、未启动 future 取消 |

## 2. 隔离度量（证据目录 measure_result.json）

| 模式 | tool_span | Σself | max_active | turn_wall | 线程 | RSS |
|---|---|---|---|---|---|---|
| before(`EUREKA_TOOL_PARALLEL=0`) | 1.001s | 1.0009s | 1 | 1.0974s | 主线程(峰值7) | ≤39.5MB |
| after(默认) | 0.6005s | 1.0006s | 2 | 0.6328s | tool-par_0/1(峰值9) | ≤39.6MB |
| 节省 | **0.4005s** | — | — | **0.4646s** | +2 | +0.1MB |

合成 2 慢安全工具（sleep 0.6+0.4s，模拟 I/O 等待）→ after tool_span≈max(0.6s)，省≈Σ−max=0.40s。**纯 I/O 等待可完全重叠**。

## 3. 真值库交叉对账（独立于变更档，本复核亲算）

- 变更档引用真实样本「16199ms + 12410ms → 墙 28630ms；并行后理论 max≈16.2s 省≈12.4s」。
- 本复核用真值库 `comm_analysis_20261208_190952/decomposition.json` 对账：
  - 命中同一个批 `retrieval-q3a ['grep','grep'] selfsum=28609 max=16199` → **该批两工具均 grep（安全集合）→ post-fix 可并行**；save = 28609−16199 = **12410ms ≈ 12.4s**，与变更档一致。
- **范围量化**（6 会话全部多工具批）：`多批 50 个：40 个 all-safe（现可并行）/ 10 个混合（含 bash/skill → 仍串行）`；40 个 all-safe 批 `Σ(selfsum−max) = 31550ms ≈ 31.55s`（= 并行化对这 6 会话工具墙的**理论上界**回收）。
  - 10 个仍串行的混合批：`skill+bash`×4、`bash+skill`×1、`bash+grep`×2、`read+bash`×1（verify）、`glob+bash`×1 —— 均含非安全工具，按设计保持顺序。

## 4. GIL 边界（诚实）

- 度量用 sleep 模拟 → 近乎完美重叠（0.4005≈Σ−max）。真实 glob/grep 是**磁盘/遍历 I/O 为主**，重叠收益大；但解析/匹配段仍有 **GIL 竞争**，真实回收介于 `max`（乐观）与 `Σ`（悲观）之间。
- 真实库 N 慢工具批：理论 `max` 为上界，实际按 I/O 占比落在 `[max, Σ]`。

## 5. 与 P0 / scan_incomplete 的关系

- 并行**不改变 WPD 三态判定与完备性语义**：每个工具各自算 coverage/state/claim，互不感知。
- 结果仍**按 `calls_to_run` 原序回填**（`results_by_pos`→`executed` 原序）→ 消息顺序与 before 一致，coverage 与三态不受影响。
- `scan_incomplete/message`（A 线）逐工具生效、与批内并行正交；并行不吞、不改其回执。
- 唯一变化：工具**墙钟**（Σ→max），不触碰 P0 假 ABSENT、不触碰 ok/state 语义。

## 6. 残余（未闭合）

1. **混合批顺序**：含 bash/write/edit/patch/task/question/skill 的批仍整批顺序（按设计）。
2. **长工具不可中断**：halt 时运行中工具不可强停，等其自带上限（search 20s / 子进程 kill）。
3. **GIL**：纯 CPU 段仍有竞争；收益以 I/O 重叠为主。
4. **模型 turn**：0.7–3.9s provider 延迟不受本改动影响（另由 batching hint 减 turn 次数稀释）。
5. **内容索引未建**：与并行无关，仍不可 20s 内可信 ABSENT。
6. **度量口径**：合成 sleep 非真实模型台架；真实库为理论值（max 上界），未见真实 post-fix 活测断面。

## 7. 复算

```
python probe_comm.py          # 重建 decomposition.json（comm_analysis_20261208_190952/）
python safe_batches.py 的等价逻辑：读 decomposition.json，按 PARALLEL_SAFE_TOOLS 分类 50 多批
```
