# 通讯 / 往返税 独立复核证据包（comm_analysis_20261208_190952）

> **性质**：只读复核（不改代码、不改原报告已有段落）。对 `RETRIEVAL_BENCH_20261208.md` 的 P5/P6「通讯/往返税」做独立复核，结论追加于报告 §十。
> **数据源**：真值库 `modules/模块i_EurekaProkaryon/data/truth_eureka.db`（`mode=ro` 只读）。
> **会话**：2026-12-08 18:50–19:05 的 4 检索叶 + 2 独立核验叶（共 6 会话，全部 `state=terminal`）。
> **执行者**：报告分析叶（只读）。

## 文件清单

| 文件 | 内容 |
|---|---|
| `comm_analysis.json` | 逐 leaf：每次 tool.call→tool.result 墙钟、self_elapsed、result bytes、每次 result→下一 assistant gap、batch 分组 |
| `decomposition.json` | 逐 leaf：Σmodel_latency / Σtool_exec / Σtool_self / Σlanding_overhead、每 turn latency/ttft、多 call batch 的 SUM-vs-MAX 判定 |
| `derived_tables.txt` | P5 35KB 精确打点、payload(bytes)→下一turn 全量对照、代表性时间线（q3a solo/batch） |
| `probe_comm.py` | 可复算探针（只读 DB，产出本目录三份产物） |

## 核心结论（数字口径）

1. **事件模型**：`message.assistant` 在**该 turn 生成结束时**落账，其 `latency_ms`=该 turn 模型耗时（TTFT+decode）；`appended_at ≈ 上一条 tool.result + latency_ms`。
2. **墙钟完全可对账**：`session_wall ≈ Σmodel_latency + Σtool_exec + ~230ms 事件开销`（4 检索叶逐 leaf 残差 230–261ms），**无隐藏通讯税**。
3. **结果落账是毫秒级**：`landing_overhead = batch_wall − Σself_elapsed`，4 叶 103 次调用合计仅 **1121ms（≈11ms/次）**。
4. **批内多 tool 是串行语义**：batch 墙钟 ≈ **Σ 各工具 self_elapsed**（非 max），结果在批末同时落账（res_spread 3–17ms）。→ 不是真并行，串行执行、结果成批落账。
5. **payload 不是主因**：83 个 glob/grep 结果 `pearson_r(bytes, 下一turn_latency) = −0.056`（≈0 相关）；分桶中位平（<2KB 2990ms / 2–10KB 2676ms / 10–25KB 3290ms / ≥25KB 3506ms）。

## 逐 leaf 时间预算

| leaf | wall(ms) | tools | turns | Σmodel(ms) | Σtool_exec(ms) | landing(ms) | model% | tool% |
|---|---|---|---|---|---|---|---|---|
| retrieval-zmm | 83682 | 20 | 11 | 47062 | 36377 | 206 | 56.2% | 43.5% |
| retrieval-txp | 72596 | 25 | 13 | 47324 | 25011 | 285 | 65.2% | 34.5% |
| retrieval-uab | 121837 | 26 | 16 | 79898 | 41702 | 320 | 65.6% | 34.2% |
| retrieval-q3a | 151520 | 32 | 17 | 75760 | 75530 | 310 | 50.0% | 49.8% |
| **4 检索叶合计** | — | **103** | **57** | **250044** | **178620** | **1121** | — | — |
| verify-fact | 79944 | 9 | 7 | 38588 | 41248 | 0 | 48.3% | 51.6% |
| verify-perf | 193324 | 42 | 42 | 88932 | 103975 | 171 | 46.0% | 53.8% |

> verify 两叶的 Σtool_exec 含刻意重负载（bash os.walk 76.9s、grep 20s 墙），非通讯成本。

## P5 精确打点（verify-perf，35KB glob）

```
CALL 18:56:02.487 → RES 18:56:02.820   call→res = 333ms   self_el=326ms   bytes=35882
RES  → 下一 ASST 18:56:06.768          gap = 3948ms      next_latency=3936ms  next_prompt_tokens=131620
=> 333（工具含 35KB 回传） + 3948（模型下一 turn） = 4281ms ；leaf 外测 ~5.32s → ~1.0s 自计时余量
   payload 使 prompt_tokens 119086→131620（+12534 tok），但下一 turn latency 仅与同类小结果同量级 → payload 非主因
```

## 复算

```
python probe_comm.py   # cwd = 工程根；只读 mode=ro；产出 comm_analysis.json / decomposition.json / derived_tables.txt
```
