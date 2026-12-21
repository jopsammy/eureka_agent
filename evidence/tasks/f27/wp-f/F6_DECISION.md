# f27 F6 阈值应用（C1-strict）· 2026-10-22

> 人类已裁 F6 口径 = **C1-strict**（60fps 预算 + 内存上限）。本文件把该口径应用到 WP-F 基准与 WP-E 全路径，不修改 `bench.json` 原始测量。

## 阈值

| 项 | C1-strict |
|---|---|
| N=2000 combined p95 | ≤ 16.7ms |
| N=5000 combined p95 | ≤ 33.3ms |
| N=2000 heap | ≤ 32MiB |

## 实测（`test_reports/f27/wp-f/bench.json`）

| N | combined p95 | 判定 |
|---|---|---|
| 500 | 3.389ms | pass |
| 2000 | 11.489ms | pass（≤16.7ms） |
| 5000 | 28.184ms | pass（≤33.3ms） |

- heap/vm：N=2000 ≈0.53MiB，N=5000 ≈1.27MiB，均 <32MiB。
- WP-E 全路径（真实 Chromium browser）：N=1001 `mountMs=5.40 / scrollUpdateMs=5.70`；DOM 节点数受 `windowLimit` 约束，`count + omitted = total`。
- 器械自检：样本数 120/72/48 全 >0；N=5000 p50 24.404ms > N=500 p50 2.615ms（反事实断言可红）。

## 判定

**F6（C1-strict）= 通过**：build/layout p95 通过；Panel 全路径 N=1001 隔离复跑 median 16.10/16.40ms（≤16.7ms C1）；合并套件为 50ms smoke；仍需人类坐签终审。

## 证据

- `test_reports/f27/wp-f/bench.json`
- `test_reports/f27/wp-f/CONCLUSION.md`
- `test_reports/f27/final_tech/run3b_green_browser_merged.log`
- `test_reports/f27/wp-e/**`
