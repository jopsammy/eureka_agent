# f24 · A-07 三缺口补口 + F-01/F-02 处置（收口批）

> **日期**：2026-10-20/21（+08:00）｜**性质**：A-07 `coverage_audit.md` 的 **append-only addendum**；原审计文件不改。
> **原始结论**：A-07 = 189 格 0 空格；A 侧覆盖 **63/66**；未覆盖 OB-15 / OB-22 / OB-24；F-01 源表声明漂移；F-02 `➠` 第 4 态。
> **本批目标**：补口 3 条 A 侧缺口 + 给出 F-01/F-02 f24 侧口径；不改 f13 原表。

## 一、OB-22 / OB-24：L0-e typecheck（web/node）

| 腿 | 命令（cwd=`cherry-studio-v1.9`） | rc | 墙钟 | 证据 |
|---|---|---:|---:|---|
| web | `cmd.exe /c pnpm.cmd run typecheck:web` | 0 | 15.38s | `b4/closure/l0e/logs/L0-e-web.txt` |
| node | `cmd.exe /c pnpm.cmd run typecheck:node` | 0 | 2.67s | `b4/closure/l0e/logs/L0-e-node.txt` |

- 结果：`tsgo --noEmit -p tsconfig.web.json` / `tsconfig.node.json` 均零错。
- 落点：`channelA/runbook.md §十一`（追加节）；L0 命名片 4→5，层计数仍 6。
- 映射：OB-22（typecheck:web）→ L0-e-web；OB-24（typecheck:node）→ L0-e-node。

## 二、OB-15：日志帧噪声计数（只读）

- 套件：`b4/closure/ob15/ob15_log_noise.py`；输入 = SI 历史 app 日志（只读）。
- 基线：`app.2026-10-10.log` **29023 行 / 4 帧 / ratio 0.000138**（≤1%）。
- 绿：lines>0、frames≥1、ratio≤1% 三项全过。
- 红先证（2/2）：空日志帧数断言 → `AssertionError`；5000 行合成噪声风暴 ratio=1.0 → 断言 `AssertionError`。
- 结论：**OB-15 由「无 A 承载」转为「有静态日志噪声计数承载」**；当前 SI 会话未开 IDE 面板时 0 帧属预期，以历史基线样本为准，不冒充实时覆盖。
- 证据：`b4/closure/ob15/ob15_result.json`。

## 三、F-01 源表声明计数漂移

- **源表原文**（f13 B1 §一末行）：`✅68 / ⛔32 / ➖89`，未含 `➠`。
- **本体实算**（A-07）：`21×9=189`；`✅49 / ⛔42 / ➖97 / ➠1`。
- **f24 侧结论**：一律使用**实算值**；声明值不可引用。
- **源表维护**：归 f13 B1 表维护批；**本批不改 f13 原表**。若后续同步，以 f13 维护批为准。

## 四、F-02 `19-c × K5` 第 4 态

- 原值 `➠¹⁶`（三态契约外）；X-6 待定条件已满足：f13 B7 `case63`（桥活基线导出 → 杀桥 → 死窗导出 null/reason → 复起）在案；`semantic_map` case63 行 `未归因=无`。
- **f24 侧结论**：按已绿证据归 **✅**；本批只在 f24 侧追加说明与证据，**不改 f13 原表**。
- 影响：A-07 三态统计中该格不再计 `➠`；三态实算改为 `✅50 / ⛔42 / ➖97`（合计 189，`➠` 0）。**注**：这是 f24 addendum 口径，A-07 原文件仍保留 `➠1` 与 63/66 原值。

## 五、补口后 A 侧覆盖

| 口径 | 原值 | 补口后 |
|---|---:|---:|
| A 侧目标（A + A+B） | 66 | 66 |
| 已覆盖 | 63 | **66** |
| 未覆盖 | 3（OB-15/22/24） | **0** |
| 说明 | A-07 原审计 | 本 addendum；OB-15→日志噪声套件；OB-22/24→L0-e |

> **诚实边界**：A-07 原 `coverage_audit.md` 不改写，仍显示 63/66；本文件是其补口 addendum。R-05 终检采用**补口后 66/66**，并在 final_check 中同时列原值与补口值。

## 六、证据索引

- `b4/closure/l0e/l0e_results.json` + `logs/`
- `b4/closure/ob15/ob15_result.json`
- `channelA/runbook.md §十一`
- `channelA/known_diffs.md §十`
- A-07 原文：`channelA/coverage_audit.md` §3.2/§6.1
