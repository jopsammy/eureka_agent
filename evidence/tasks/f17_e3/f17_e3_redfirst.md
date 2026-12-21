# F17-E3 红先证记录（I8 两跑制）—— SubTask 3.1/3.3/4

> 判据非恒真证明（AGENTS.md §4.13「红先证全案强制」）：任何用于判绿的判据，必须先证明其能红。
> 脚本：`test_reports/f17_e3/f17_e3_recompute.py`（`--mode red` / `--mode green` 内置两跑）。

## 复算命令（可独立复跑）

```powershell
cd D:\eureka_agent\test_reports\f17_e3
python f17_e3_recompute.py --mode red     # RED 跑：期望 AssertionError，exit=1
python f17_e3_recompute.py --mode green   # GREEN 跑：期望 pass，exit=0
```

## RED 跑（反事实断言，期望 AssertionError）—— 实测 ✅ 红

| # | 反事实断言（故意错误期望） | 实测结果 |
|---|---|---|
| R1 | `max(样本合计) < 60000`（断言「长尾样本不存在/全部<60s」） | **AssertionError 触发**（实测 max=303305ms ≈ 303s，远超 60s）——实测于 2026-10-05，exit=1 |
| R2 | `所有样本 段B/合计 < 0.01`（断言「段B 占比<1%」） | R1 先触发故未到达；数据面同样为假（cand_max 段B 占其合计 80.0%）——断言同样必红（可交换顺序独立验证） |

红归因：R1/R2 的红来自**被测数据本身的量级**（长尾样本真实存在且段B 在长尾样本中占比重大），非脚本器械错误——GREEN 跑同一路径同一解析全过，解析路径已排除。

## GREEN 跑（正向断言，期望 pass）—— 实测 ✅ 绿（exit=0）

| # | 正向断言 | 实测 |
|---|---|---|
| G1 | 结构配对数 == 7 == stored samples | ✅ n=7 |
| G2 | 每根 段A+段B == 合计 | ✅ |
| G3 | 段A/段B >= 0 | ✅ |
| G4 | stored p95==max（percentileOf n=7 口径必然） | ✅ 241749==241749 |
| G5 | 长尾样本(>=60s) 存在 | ✅ 两根（215516/303305） |
| G6 | 占比合成 100%（±0.2 容差） | ✅ 52.4+47.6 |
| G7 | 旁证窗不相交（WCH 迟滞窗 vs 两长尾候选窗） | ✅ 均不相交 |
| G8 | 主会话归属双源一致（sqlite parent_id vs anomalies 声称 parent，16/16） | ✅ 零 mismatch |

## 判据区分力结论

- 「长尾存在性」判据：RED（R1 假设不存在→红）/ GREEN（G5 断言存在→绿）双向成立 ⇒ **非恒真**。
- 「段占比」判据：常规样本段B≈3% vs 长尾样本段B≈80% ⇒ 占比判据在两类样本间有清晰分离带 ⇒ **有区分力**。
- 「stored==recalc」判据：n 结构（G1）与 p95≡max 口径（G4）复算成立；p50/p95 **数值**精确复算不成立（具名缺口 G-A/G-B/G-C/G-D，见 `_out.json.gaps`）——诚实登记，不硬凑。
