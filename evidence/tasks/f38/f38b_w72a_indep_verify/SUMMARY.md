# W72-A 独立盲复算（self-implemented from spec · NOT closure）

- 独立性: 未读/未import `scale_model.py`; 自建模拟. seeds/cell=10, duration=13.7s
- O_exp 双解读: RAW=E[loss]（规格字面）; CAPPED=E[min(loss,d)]（诊断 main 的 MC）

## 表（RAW）三目标×六规模×四策略

| N | strategy | O_cov | O_exp | O_cvar |
|---|---|---|---|---|
| 100 | S-stride | 1.0000 | 4.404 | 8.150 |
| 100 | S-DP | 1.0000 | 4.404 | 8.150 |
| 100 | qhat-DP | 1.0000 | 4.404 | 8.150 |
| 100 | oracle | 1.0000 | 4.404 | 8.150 |
| 1000 | S-stride | 1.0000 | 7.222 | 14.186 |
| 1000 | S-DP | 1.0000 | 7.222 | 14.186 |
| 1000 | qhat-DP | 1.0000 | 6.710 | 13.747 |
| 1000 | oracle | 1.0000 | 6.850 | 13.728 |
| 10000 | S-stride | 1.0000 | 9.326 | 18.333 |
| 10000 | S-DP | 1.0000 | 9.326 | 18.333 |
| 10000 | qhat-DP | 0.9967 | 7.469 | 15.480 |
| 10000 | oracle | 0.9730 | 8.201 | 22.530 |
| 100000 | S-stride | 1.0000 | 9.483 | 18.470 |
| 100000 | S-DP | 1.0000 | 9.483 | 18.470 |
| 100000 | qhat-DP | 0.9798 | 7.952 | 19.269 |
| 100000 | oracle | 0.9739 | 8.191 | 22.263 |
| 1e+06 | S-stride | 1.0000 | 9.502 | 18.487 |
| 1e+06 | S-DP | 1.0000 | 9.502 | 18.487 |
| 1e+06 | qhat-DP | 0.9754 | 8.156 | 21.652 |
| 1e+06 | oracle | 0.9742 | 8.238 | 22.289 |
| 1e+07 | S-stride | 1.0000 | 9.500 | 18.497 |
| 1e+07 | S-DP | 1.0000 | 9.500 | 18.497 |
| 1e+07 | qhat-DP | 0.9741 | 8.239 | 22.321 |
| 1e+07 | oracle | 0.9739 | 8.245 | 22.390 |

## 表（CAPPED）三目标×六规模×四策略

| N | strategy | O_cov | O_exp | O_cvar |
|---|---|---|---|---|
| 100 | S-stride | 1.0000 | 4.404 | 8.150 |
| 100 | S-DP | 1.0000 | 4.404 | 8.150 |
| 100 | qhat-DP | 1.0000 | 4.404 | 8.150 |
| 100 | oracle | 1.0000 | 4.404 | 8.150 |
| 1000 | S-stride | 1.0000 | 7.222 | 14.186 |
| 1000 | S-DP | 1.0000 | 7.222 | 14.186 |
| 1000 | qhat-DP | 1.0000 | 6.710 | 13.747 |
| 1000 | oracle | 1.0000 | 6.850 | 13.728 |
| 10000 | S-stride | 1.0000 | 9.326 | 18.333 |
| 10000 | S-DP | 1.0000 | 9.326 | 18.333 |
| 10000 | qhat-DP | 0.9967 | 7.452 | 15.480 |
| 10000 | oracle | 0.9730 | 7.474 | 22.530 |
| 100000 | S-stride | 1.0000 | 9.483 | 18.470 |
| 100000 | S-DP | 1.0000 | 9.483 | 18.470 |
| 100000 | qhat-DP | 0.9798 | 7.558 | 19.269 |
| 100000 | oracle | 0.9739 | 7.491 | 22.263 |
| 1e+06 | S-stride | 1.0000 | 9.502 | 18.487 |
| 1e+06 | S-DP | 1.0000 | 9.502 | 18.487 |
| 1e+06 | qhat-DP | 0.9754 | 7.515 | 21.652 |
| 1e+06 | oracle | 0.9742 | 7.535 | 22.289 |
| 1e+07 | S-stride | 1.0000 | 9.500 | 18.497 |
| 1e+07 | S-DP | 1.0000 | 9.500 | 18.497 |
| 1e+07 | qhat-DP | 0.9741 | 7.533 | 22.321 |
| 1e+07 | oracle | 0.9739 | 7.533 | 22.390 |

## 与 table.json 对照

- RAW: O_exp all within 0.5 = False; sort all match = False; all_consistent=False
- CAPPED: O_exp all within 0.5 = False; sort all match = False; all_consistent=False
- N*: main=2704.3663528261927 raw=735.5290299134022 capped=735.5290299134022 raw_within1.5x=False capped_within1.5x=False

## 三问（RAW / CAPPED）

- [RAW] ① q O_cov 恒不优于struct=True | ② q 末规模≈oracle=True(gap=-0.006) | ③ cvar 稳定翻转=False | Spearman=0.429
- [CAPPED] ① q O_cov 恒不优于struct=True | ② q 末规模≈oracle=True(gap=0.000) | ③ cvar 稳定翻转=False | Spearman=0.943

## 诊断（关键）

- **CAPPED 解读下 main MC 的 O_exp 几乎逐格可复现**：23/24 格 |Δ|≤0.5；唯一例外 L=1000 oracle（我 6.85 vs main 6.02，Δ+0.83）。
- **main 自身 MC 与 analytic 不一致**：oracle 大尺度 main·analytic=8.296（uncapped）却 main·MC=7.537（≡ capped=min(L,d)）；L=1000 oracle main·analytic=7.227 却 main·MC=6.023（离群）。→ main 的 MC 对 O_exp 用了 capped loss，analytic 未 cap。
- **排序**：struct/S-DP 恒最差、oracle&qhat 恒最好 = 一致；qhat↔oracle 为近并列（Δ≤0.02，符号随种子翻），非实质排序冲突。
- **O_cvar**：我 oracle 大尺度比 main 高 ~0.75–0.88（CVaR 估计口径/池化差），qhat@1e4 低 ~1.6；定性（无稳定翻转）一致。
- **N***：我=735 vs main=2704（3.7x，超 1.5x）。根因=我的 qhat 在 L=1000 已有 7.1% 优势（main 仅 2.4%）；main 自身 fine 点(1500=5.2%,2000=3.9%,3000=5.4%)非单调，N* 敏感。
- **单调性**：capped Spearman=0.943（=main 0.943）；raw=0.429（raw 下 oracle 非单调所致）。

_disclaimer: 独立盲复算，非产品结论、非闭合。_
