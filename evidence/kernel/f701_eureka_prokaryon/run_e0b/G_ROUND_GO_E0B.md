# G-ROUND-GO（E0b）：false —— 但 M2 诊断结论成立

```text
verdict.result   = met                    → 条件① 成立（可认证：timing_gate primary_ok=true）
E0b-SEM          = PARTIAL / BLOCKED      → 条件② 不成立（内容层不可判定）
AEP gate         = MISSING                → 条件③ 不成立（probe_aep 未接入 run_case）

G-ROUND-GO(E0b)  = false
```

## 与 E0 的区别（关键）
- **E0**：verdict `not_met`（M2 1.576 eps vs 门 ≥20.371）→ 当时结论为「M2 未达标」。
- **E0b**：closed-loop 下 verdict `met`（M2 = 17.2 cps vs 门 ≥0.4；baseline 0.3 cps）→ **12.9× 由实验语义（窗口位置 + 事件口径）造成**。
- **E0 verdict 未被修改**（sha256 `D75B79…` 前后一致）。

## 不做的动作（纪律）
- 不因 E0b `met` 就宣称 M2 达标（SEM/AEP 未过；N=100 baseline BLOCKED）。
- 不重判 E0；不改 E0 探针/阈值。
- 不宣称新核可替代旧核（V6 未到）。
