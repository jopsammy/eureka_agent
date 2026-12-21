# f36 · C-01 SB-B 补登记 / 补红先证 / 重跑（执行叶交付件）

> **授权**：人类裁决 **C-01**（测试纪律红线：有缺陷就修、补登记、补红先证并重跑，不得豁免）。
> **边界**：不改共享核/桥/端口；不跑 live；只改 `verify_evidence.py` 判据与本支线证据。不写 `public/**`、`current-note`、`DECISION_SHEET`。
> **性质**：判据/纪律补正。**不宣称 f36 闭合、不宣称产品绿。**

## 〇、三段交接

| 段 | 内容 |
|---|---|
| (1) 过程 | 定位首跑 FAIL → 事实核验（R2 派生/R6 复原）→ 判据修正（R2 豁免 + R2↔R6 同态）→ 加 `--red-first-proof` → 经 F40 跑红先证 → 经 F40 全链复跑 → 登记 `SBB_REGISTRATION.md` + GN-004 复审包。 |
| (2) 状态 | **本叶动作 = 已完成（叶级）**；f36 未闭合；形式 ack 未具备。 |
| (3) 结果 | 红先证 PASS（4/4 step）+ 复跑 `CONSISTENT`；首跑 FAIL 原样保留。 |

## 一、缺陷与修正（摘要；全文见 `test_reports/f36/w6_r/SBB_REGISTRATION.md`）

- **首跑 FAIL（已登记，不隐藏）**：`f40/verify`，08:51:15，`MISMATCH = ["R2 measured but no successful restore evidence"]`。
- **原问题**：发现 FAIL 后修改 verifier 使之为绿，但**未登记 FAIL/修改、未红先证、未重跑全链**。
- **修正判据**：R2 是 R6 派生观测（`R6.r2_ref`），复原由 R6 finally 覆盖；R2 不再被强制自带 restore，改为 **R2↔R6 leaseId/pid/actualPort 同态校验**（更强）。
- **红先证**（两跑制）：RED-1 破坏 R6 restore、RED-2 破坏 R2↔R6 同态 → 均断言 `AssertionError` 且命中预期原因；GREEN 真实数据无 mismatch。

## 二、F40 证据

| 执行 | F40 run | 结果 |
|---|---|---|
| 红先证 | `20261108T162402Z_11608` | PASS（`f40/verify_redfirst/**` + `verify_redfirst.json`） |
| 全链复跑 | `20261108T162405Z_24092` | PASS（`f40/verify3/**` + `verify_evidence.json` = `CONSISTENT`） |
| 历史首跑/二次跑 | （保留） | `f40/verify/**`、`f40/verify2/**` 原样不删 |

## 三、未完成（不伪造）

1. 形式 ack（`f27 R9` / `f34 T2/T3` / 桥 owner / `f37` 无在飞动作）仍缺；需人类/owner 补齐或书面豁免。
2. GN-004 本体未在本叶执行；复审包 = `test_reports/f36/w6_r/GN004_REVIEW_PACKET_C01.md`。
3. 首跑 verifier 修改前源码无字节级快照（依据首跑原始输出重建差异，不声称有 diff）。
4. 本补正 ≠ f36 收口；C-f36-6/7/8/10 最终闭合仍待 GN-004/人类 final。

## 四、wall

红先证 0.556s / 复跑 0.537s（F40 case wall，均 ≤120s）；无 live/核桥/浏览器。
