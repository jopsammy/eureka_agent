
---

## 十、A-07 补口追加（2026-10-20 · f24 收口批）

> **性质**：append-only；不改写 §一~§九 既有原文。A-07 的 `coverage_audit.md` 保持原样（原审计 63/66），本节与 `b4/closure/a07_gap_closure.md` 为其**补口 addendum**。

| 项 | 结论 | 证据 |
|---|---|---|
| **OB-22 / OB-24** | 新增 **L0-e typecheck**（web/node 两腿），均 rc=0 零错 → A 侧承载补齐 | `b4/closure/l0e/logs/L0-e-web.txt` / `L0-e-node.txt`；runbook §十一 |
| **OB-15** | 新增只读「日志帧噪声计数」小套件：基线 29023 行 / 4 帧 / ratio 0.000138 ≤ 1%；RED 2/2（空日志、5000 行噪声风暴均如期 AssertionError） → A 侧承载补齐 | `b4/closure/ob15/ob15_result.json` |
| **A 覆盖计数** | 原 A-07 = 63/66（未覆盖 OB-15/22/24）；本批补口后 **66/66**（原文件不改，addendum 生效） | `b4/closure/a07_gap_closure.md` |
| **F-01 源表声明漂移** | f24 侧一律使用**实算值**：21×9=189；✅49 / ⛔42 / ➖97 / ➠1；源表声明 68/32/89 不可引用。源表维护归 f13 侧，**f13 原表不改** | A-07 §2.3；本批 `a07_gap_closure.md` |
| **F-02 `19-c × K5`** | 按 X-6 case63 已绿归 **✅**（桥活基线导出→杀桥→死窗 null/reason→复起），f24 侧追加证据/同步说明；**不改 f13 原表**（如需同步由 f13 表维护批执行） | `b4/closure/a07_gap_closure.md`；semantic_map case63 |

**现行口径**：未覆盖 = **0**（原 3 条已补口）；F-01/F-02 为**源表维护项**，不阻塞 f24 侧复算。源表若后续同步，以 f13 维护批为准。
