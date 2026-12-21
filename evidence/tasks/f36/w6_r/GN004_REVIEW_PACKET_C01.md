# f36 · C-01 GN-004 复审包（独立审查输入）

> 用途：供 GN-004（无知之幕独立审查）复核 C-01/SB-B 补正。**本包不自称审查通过**。
> 起草：EXEC-A（执行叶，2026-11-09）。审查对象 = 判据/纪律补正，不是产品功能。

## 1. 待审对象与范围

- 对象：`test_reports/f36/w6_r/verify_evidence.py`（判据修正）+ 首跑/复跑证据 + `SBB_REGISTRATION.md`。
- 范围：**只审「判据是否成立、红先证是否有效、重跑是否真实」**；不审 f36 产品面 C-f36-6/7/8/10 的最终闭合。

## 2. 必读输入

| 类型 | 路径 |
|---|---|
| 缺陷登记 | `test_reports/f36/w6_r/SBB_REGISTRATION.md` |
| 当前判据 | `test_reports/f36/w6_r/verify_evidence.py` |
| 首跑 FAIL 原始输出 | `test_reports/f36/w6_r/f40/verify/verify/stdout.log` |
| 二次跑原始输出 | `test_reports/f36/w6_r/f40/verify2/verify/stdout.log` |
| 红先证输出 | `test_reports/f36/w6_r/verify_redfirst.json` + `f40/verify_redfirst/**` |
| 复跑输出 | `test_reports/f36/w6_r/verify_evidence.json` + `f40/verify3/**` |
| 原始轮次数据 | `test_reports/f36/w6_r/R*.json` |
| 四条锚（f36） | `.trae/specs/f36-kernel-independence/{spec,topology,tasks,checklist}.md` |

## 3. 请独立复核的判据问题（选择题）

1. **R2 是否应被豁免「自带 restore」？**
   - 事实：R2 为 R6 派生（`R6.r2_ref`→R2；leaseId/pid/actualPort 与 R6 fallback 全等；R6.restore.restored=true）。
   - 待判：接受「豁免 + R2↔R6 同态校验」；还是要求 R2 增加独立 restore 证据（需重跑 R2）。
2. **红先证是否有效（非恒真）？**
   - RED-1/RED-2 均以「断言无 mismatch」对变质数据求 AssertionError，并校验命中原因。
3. **首跑 FAIL 是否已诚实登记？**（对照 `SBB_REGISTRATION.md §一`）
4. **本补正是否足以作为 f36 收口的测试纪律依据？**（若不足，请指出缺口，不要放行为绿）

## 4. 已知未完成（请勿视为已闭合）

- 形式 ack（f27 R9 / f34 T2/T3 / 桥 owner / f37 无在飞动作）未具备。
- 首跑 verifier 修改前源码无字节级快照（仅有首跑输出）。
- 本叶未跑 GN-004 本体；f36 最终闭合与人类 final 未做。

## 5. 复审结论填写位（由 GN-004/人类填）

```
C-01/SB-B 复审 = ______（通过 / 警示放行 / 阻断）
理由：______
仍需补齐：______
```
