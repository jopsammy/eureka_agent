# f42 W4 shell — sh4.error_toast_expires 加强后独立复核（只读叶）

- run 目录：`test_reports/f42/mdlt/runs/indep_w4_expiry_20261127_003035/`
- 复跑：`runner.py --cases recipes/shell_w4_b.yaml --case-id sh4.error_toast_expires --out <本目录> --deadline-s 90`
- 用时：11.08s（单案 <120s）；未动源码/recipes/WAVES；未 git；未重启桥/核；未按名清场。

## 1. 单案复跑

| verdict | passed/total | 原证据 (002734) |
|---|---|---|
| PASS | 5/5 | PASS 5/5 |

两跑 verdict/passed/total 全等，断言文本与命中坐标逐字一致。

## 2. 断言结果（err → still → expired）

| # | 断言 | 结果 |
|---|---|---|
| 1 | `contains_at 提示 @err` | ✅ `提示@(0,99)` |
| 2 | `contains_at 提示 @still` | ✅ `提示@(0,99)`（~2.5s 仍在） |
| 3 | `not_contains 提示 @expired` | ✅ absent（~5.7s 已消失） |
| 4 | `contains_at 会话错误: ERRTOAST42 @expired` | ✅ `@(2,3)`（转写错误行保留） |
| 5 | `line_regex idle @expired` | ✅ row 29 idle |

判读：新增 `still` 把 TTL 下界钉到 ~2.7s（<2.7s 的 TTL 会被 #2 抓红），上界 ~5.9s（>5.9s 的 TTL 会被 #3 抓红）；与源码 TTL 5s（`app.rs:68-72`、`layout.rs:229-233`）一致。残余：区间 (≈2.7s, ≈5.9s) 仍不能区分 5s 与 3/4s，符合"下界 2.5 / 上界 5.7"的既定加强意图。

## 3. WAVES ↔ 新 summary 机械比对

- `W4_shell_cases.json.run_dir` 指向 `w4_shell_leaf_20261127_002734`；29 个 `evidence_dir` 全部在该目录下（无遗漏）。
- 29 case 的 `verdict/passed/total` 与 `002734/summary.json` 逐项一致；`summary.verdicts` = PASS 29 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0。
- **不一致项：0**。

## 4. 结论

加强后的 `sh4.error_toast_expires` 可信：PASS 5/5，`still` 真有"提示"、`expired` 无"提示"且保留"会话错误: ERRTOAST42"+idle；与原证据一致；WAVES 与新 summary 29 项一致。
