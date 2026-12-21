# commit→paint 分解（R13.5c closure）

> 证据：`r13_5c/analysis/segments_direct.json`（R13.5b 21 样本 marks）。纯离线再读，无新 live。
> 说明：commit→paint 是 **B_render 之后**的观测量；SSE/coalesced 发生在 commit 之前，不属于本段，不在此归因。

## 1. 统计（n=21）

| 段 | p50 | p95 | min | max | mean |
|---|---:|---:|---:|---:|---:|
| commit→paint | 52.8 | **289.1** | 35.2 | **308.5** | 98.2 |
| commit→t_ui（observer flip，D_DOM） | 36.0 | 69.3 | 27.2 | 95.2 | 42.3 |
| t_ui→paint（paint scheduling） | 12.0 | **254.9** | 8.0 | **256.6** | 55.9 |

## 2. 最大样本 #11（commit→paint = 308.5 ms）

| 段 | ms | 占比 |
|---|---:|---:|
| commit→observer flip | 53.6 | 17.4% |
| observer flip→paint | **254.9** | **82.6%** |

## 3. 结论

- `commit→paint` **不是单一观察者延迟**：p50 时 observer 36.0 / paint 12.0；尾部时 paint 调度占 82.6%。
- 因此 D_DOM（commit→flip）的 36 ms 是**少数项**；post-commit 的主要尾部是 **t_ui→paint（主线程可用性 / rAF 调度）**。
- **精确触发 254.9 ms 的主线程占用 = UNDECIDABLE**：需要 longtask/trace（与 D_DOM 同一套插桩缺口，见 `ddom_second_commit.md`）。
- 归属：**renderer**；不是 SSE（SSE 在 commit 前），不是核。
- 这不改变 B_render 的语义（B_render 以 `t_ui` 收口）；commit→paint 作为**附加观测面**单列。
