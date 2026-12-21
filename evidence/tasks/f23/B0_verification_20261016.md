# f23 · B0 前置批 · 主线复算验证记录（器械自检 + 红先证两跑 + 通道 A 断言）

> 日期：2026-10-16 ｜ 执行：主线（非 subagent）｜ 验证对象：R-00 / S-00 两工作包产出
> 复算脚本：`test_reports/f23/verify_b0.py`（本目录，可复跑）

## 一、器械自检（观测动作发生性断言）

| 自检项 | 结果 |
|---|---|
| rules 双本文件存在数 | **9/9 对（=18/18 文件）** ✔ 观测对象确实存在 |
| skills 目录枚举数 | **29**（>0）✔ 观测动作确实发生 |
| 抽样 hash 计算非空 | sha256 长度 = 64 ✔ 计算动作确实发生 |

## 二、红先证两跑制（每案先红后绿）

### 2.1 RED 跑（反事实断言 · 期望 `AssertionError`）

```
[RED#1] AssertionError 如期触发 → 判据可红 ✔（RED#1 反事实：rules-2 断言为 DIFF（实际 SAME））
[RED#2] AssertionError 如期触发 → 判据可红 ✔（RED#2 反事实：断言 skills 目录数 = 30（实际 29））
[RED] 判定 = 判据非恒真（两 RED 均如期红）
```

EXIT=0（脚本内部捕获断言，两反事实断言均触发异常）。

### 2.2 GREEN 跑（正向断言 · 期望全绿）

```
[GREEN] rules-0: 01A9ADFCB6EB|3145F7F47868|DIFF  vs ledger ... DIFF -> OK
[GREEN] rules-1: 30F74BB32919|8E5B0109B10D|DIFF  vs ledger ... DIFF -> OK
[GREEN] rules-2: 3D90CD16DBB8|3D90CD16DBB8|SAME  vs ledger ... SAME -> OK
[GREEN] rules-3: 658870F14AD9|658870F14AD9|SAME  vs ledger ... SAME -> OK
[GREEN] rules-4: 718E0B1CA755|718E0B1CA755|SAME  vs ledger ... SAME -> OK
[GREEN] rules-5: 36B78A232D3D|F6A9BA42195A|DIFF  vs ledger ... DIFF -> OK
[GREEN] rules-6: 7D3DC8AA71A5|7D3DC8AA71A5|SAME  vs ledger ... SAME -> OK
[GREEN] rules-7: DAADFBA88BFC|9DD530ADC890|DIFF  vs ledger ... DIFF -> OK
[GREEN] rules-8: EF92DF10E337|EF92DF10E337|SAME  vs ledger ... SAME -> OK
[GREEN] R-00 复算：9/9 与 ledger 登记一致 ✔
[GREEN] S-00 目录计数 = 29（ledger/规划 = 29）-> OK
[GREEN] S-00 分类清单 29 项逐一存在 -> OK
[GREEN] S-00 无多余目录 -> OK
[GREEN] 全部断言通过 ✔
```

EXIT=0。

## 三、通道 A 断言结论

| WP | checklist 闭合信号 | 复算结果 |
|---|---|---|
| R-00 | 差分登记覆盖 18 文件、每条有 DIFF/SAME 判定 | **达成**：9 对级登记（含摘要）+ 18 文件级登记（含全量 sha256）；9/9 与实测一致 |
| S-00 | 29 目录分类齐（18 AC / 11 非 AC），无遗漏/多余 | **达成**：29/29 逐项吻合，无遗漏无多余；退役核查 = 0 例（逐目录核查） |
| 红先证 | 预植入反事实 → 断言须红 | **达成**：两案反事实断言均如期红（§2.1） |
| 器械自检 | 观测动作发生性断言 | **达成**：§一 三项全过 |

## 四、主线观察（供 CP-f23-0 / R-01 / B1 输入）

1. **R-00 发现 1 处语义差异**（rules-0 §四-4 并行上限：opencode 侧已按 2026-10-05 授权移除、trae 侧保留旧态）→ 已在 ledger §3.1-B 登记，**归 R-01 判定处置**。
2. R-00 其余 DIFF 均为平台词表映射（rules-1/5/7），登记在册、无语义漂移。
3. S-00 退役核查 0 例（与 spec §六 D5 期望一致）→ S-00 案无 D5 触发，V-f23-2 不因退役核查触发。
4. 复算命令可复跑：`python test_reports/f23/verify_b0.py red` / `green`。

## 五、红先证记录复算命令

```powershell
python test_reports\f23\verify_b0.py red    # 期望：两 RED 断言触发（EXIT=0，判定=判据非恒真）
python test_reports\f23\verify_b0.py green  # 期望：全部断言通过（EXIT=0）
```
