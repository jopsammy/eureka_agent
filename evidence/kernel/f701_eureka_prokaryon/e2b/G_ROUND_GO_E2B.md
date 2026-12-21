# G-ROUND-GO（E2b）：**true**

```text
E2b-VERDICT (M1–M4, W1/W2 分列) = met   （六格全 PASS；timing gate：prereg < baseline < manifest < fixed）
E2b-SEM                          = pass  （3/3；honesty 两臂 true；3 类登记偏离）
AEP (secondary_aep)              = pass  （9/9 fixed + 9/9 adaptive，含 aep_scale_events）

G-ROUND-GO(E2b) = true
```

## AR1 修复的效果（本轮核心）
| 指标（W2 real flash） | E2（修复前） | E2b（修复后） |
|---|---|---|
| M1 p50 | 2032.5 ms（4.19× 劣化） | **223.0 ms**（1.75× 优于 baseline 390.5；较 E2 改善 **9.1×**） |
| M2 cps | 25.5 | **23.2**（同量级；12.9× vs baseline） |
| turns_failed（loop） | 158–170 | **0**（125/117/118/113 完成） |

## N=50 / N=100
- **未跑**：`BLOCKED(resource)`——执行时系统 avail 5280MB < §4.16 硬门 6144MB（多次测量中 avail 在 7609–8602MB 波动）；**不是门未过，是环境资源门**。
- 解锁条件（N=20 全门）**已满足**；一旦资源恢复，可按 `approval_ref=E2b-human-preauthorized-20261111` 执行（N=50 ≤480s/轮、N=100 ≤900s/轮）。
- **不得由 N=20 外推**；报告中 N=50/100 一律 `NOT_RUN`。

## 不做的动作
- 不宣称世界级 / 可替代旧核 / FULL 就绪 / 跨 workload 合成倍数。
- V5 由人类裁决；GN-004 复审独立进行；未进 FULL。
