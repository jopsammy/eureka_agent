# R17-A · W3 baseline (C0 基线) — `当前不可判定`（无 valid 样本）

> 契约：C0 = C2 OFF override（`globalThis.__eureka_c2='off'`，pre-boot）。同栈、observer OFF 语义、代表树。
> 结论：**C0 基线未取得（n=0 valid）**。不得以任何 micro/fixture/派生值冒充基线。

## 1. 尝试（全部为 root-stop 主臂）

| case | order | node | label | root_busy | 判定 | 原因 |
|---|---|---|---|---|---|---|
| w3-p01-c0 | 1 | 2 | 0 | false | UNDECIDABLE | `invalid(root_idle_before_gate)` / `lease_expired` |
| w3-p03-c0 | 3 | 9 | 0 | false | UNDECIDABLE | 同上（差 1 节点） |
| w3-p04-c0 | 4 | 1 | 0 | false | UNDECIDABLE | 模型未委派 |
| w3-p05-c0 | 5 | 9 | 0 | false | UNDECIDABLE | 差 1 节点 |

- attempted 4 / valid 0 / invalid 4（全部 `root_idle_before_gate`）。
- 已在 6 次主臂预算内停手（C2 1 命中但非 valid；C0 0 命中）。

## 2. 为什么没继续

按委派契约：主臂 6 次尝试内若无法建立「C0 1 valid + C2 1 valid」的 1 对链路 → 停止主臂，不烧预算；
转辅助臂取证（仅作对照，非 KPI），并在报告中给出下一最小可行改动。

## 3. 证据

- 每个 case：`test_reports/r17/paired/w3-p0*-c0/{paired_stop.json}` + `f40_w3-p0*-c0/**`（九件套）。
- 汇总：`test_reports/r17/paired/cases.json`、`W3_REPORT.md` §2。
