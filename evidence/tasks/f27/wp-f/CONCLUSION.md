# f27 WP-F · 跟手基准结论（bench.json 摘要）

> 运行：`python test_reports/f27/wp-f/run_bench.py`（`node --expose-gc --import tsx`，240s runner deadline / 120s 脚本 deadline）
> 数据：`bench.json`（本目录）；完整报告：`test_reports/f27/final_tech/REPORT.md`
> 范围：`buildClusterTree`（含状态桶派生）+ `layoutClusterTree` 纯函数；**不含 DOM 渲染/滚动整帧**。
> 状态：**F6 阈值未裁定 → 当前不可判定**（不自行判通过）。

## 实测（AMD Ryzen 7 7840HS / Node v24.18.0）

| N | build p50/p95 (ms) | layout p50/p95 (ms) | combined p95 (ms) | combined p95 / 60fps | heap/vm |
|---|---|---|---|---|---|
| 500 | 2.531 / 3.304 | 0.071 / 0.113 | 3.389 | 0.20× | ~0.13 MiB |
| 2000 | 9.077 / 11.144 | 0.353 / 0.420 | 11.489 | 0.69× | ~0.53 MiB |
| 5000 | 23.080 / 27.123 | 1.094 / 1.375 | 28.184 | 1.69× | ~1.27 MiB |

- 构建是主导项（约占组合 96%+）；布局纯函数在 N=5000 仍仅 ~0.08× 60fps 帧预算。
- 器械自检：样本 120/72/48 全 >0；N=5000 p50 24.404ms > N=500 p50 2.615ms；反事实断言（「大 N 更快」）抛 `AssertionError`。
- `run3b` 合并批 WP-E N=1001：`mountMs=5.40 / scrollUpdateMs=5.70`（单样本；`run3` 6.50/21.10、历史 4.90/10.30，波动大，仅参考）。

## 阈值候选（待人类/产品裁决，未生效）

| ID | 规则 | 理由 |
|---|---|---|
| C1-strict | N=2000 combined p95 ≤ 16.7ms；N=5000 ≤ 33.3ms；N=2000 heap ≤ 32MiB | 60fps 整帧内完成构建+布局，给渲染留余量 |
| C2-standard | N=2000 combined p95 ≤ 33.3ms；N=5000 ≤ 66.7ms；N=2000 heap ≤ 48MiB | 30fps 交互容忍线（面板打开/展开一次） |
| C3-layout-only | N=2000 layout p95 ≤ 8.3ms；N=5000 ≤ 16.7ms | 只约束布局纯函数（半帧/整帧） |

> 实测值虽落在 C1 候选范围内，但**阈值未裁定即不得判通过**；整帧/交互延迟仍须 MDLT + 人类裁决。
