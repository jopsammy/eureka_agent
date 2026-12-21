# 工具批内并行化：只读发现工具（glob/grep/list/read）

> 证据目录：`test_reports/search_capability/live_retrieval_20261208/tool_parallel_20261208_192029/`
> 本支线**不自闭合**，独立验证另派（见 §八）。

## 度量（隔离，进程内 127.0.0.1:0，不碰共享栈）

两个慢安全工具（模拟 16199ms / 12410ms，缩放为 sleep 0.6s / 0.4s）：

| 模式 | tool_span（墙） | sum_self | max_active | turn_wall | worker 线程 | peak Py 线程 | RSS |
|---|---|---|---|---|---|---|---|
| before（`EUREKA_TOOL_PARALLEL=0`） | 1.001 s | 1.0009 s | 1 | 1.097 s | 主线程 | 7 | ≤39.5 MB |
| after（默认并行） | 0.6005 s | 1.0006 s | 2 | 0.633 s | tool-par_0/1 | 9 | ≤39.6 MB |
| 节省 | **0.4005 s** | — | — | 0.4646 s | — | +2 | +0.1 MB |

结论：before 工具墙 ≈ Σ self_elapsed；after 工具墙 ≈ max self_elapsed。真实库样本
16199ms+12410ms→墙 28630ms，并行后理论墙 ≈ max ≈16.2s（省≈12.4s）。RSS 基本持平，仅 +2 线程。

红先证：
- GREEN：`python -m pytest modules/模块i_EurekaProkaryon/session/test_tool_parallel.py -q` → 8 passed。
- RED 臂：`EUREKA_TOOL_PARALLEL=0` 下跑 `test_parallel_safe_tools_overlap` → 并行断言 RED
  （max_active<2，即改动前行为），证明判据非恒真。

回归：`test_a1_model.py` 45 passed；`test_execution.py` 21 passed；
`test_cancel.py + test_task_bash.py` 34 passed。
