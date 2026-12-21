# F21 R10 M4-A 批证据包（diff 区全屏最大化——三轴最大化第三轴）

> 变更档：`.trae/documents/20261008_模块8_diff区全屏最大化.md`（模块8-20261008-07）。
> 本目录 = M4-A 执行面证据（presnap / 红绿两跑 / 回归 / 复算命令）。
> 所有装置零常驻进程、零可见窗（subprocess `creationflags=0x08000000`）、
> 未重启任何实例、未重建 dist（收口批统一——含通道 B 活验，见下「四」）。

## 一、文件快照与指纹（红先证完整性锚）

| 物件 | 路径 | SHA256 |
|---|---|---|
| 改前实现 presnap | `presnap/IdePanel.tsx.presnap` | `E963EE6C07D57F9792A2C641422869BEE3AEC349C23B3FF71316B15B20DAC139` |
| 改后实现 after | `after/IdePanel.tsx.after` | `644077F13D0DAD5356293E678F61A0FBB2DDA4440BA2D13AEFB66AF50DC4FB24` |
| 测试文件（v2 最终：11 用例，含 R7 防御分支） | `after/m4aDiffMaximize.test.tsx.after` | `A24F68F174E8F3E950D063E9C35E94E46C966CC0B2401500055401F00D61CF1C` |

- 时序：presnap（改前）→ 变更档立案 → 测试 v1 落盘 → **RED v1（改前实现）** → 实施 → GREEN v1 →
  追加 R7 防御用例（测试 v2）→ **受控回摆重证**（`scripts/swing_red_green_final.py`：
  写回 presnap → RED v2 → 恢复 after → GREEN v2；try/finally 保证工作区终态 = after 指纹）→
  全量回归 + typecheck（最终版）。
- 最终版 RED/GREEN 判据同一版（v2）；v1 证据保留为过程留档。

## 二、红绿两跑（通道 A；证据原文见 red/ 与 green/）

| 阶段 | 文件 | 结果 |
|---|---|---|
| **RED v1**（新测试 v1 vs 改前实现） | `red/red_m4a_diff_max.txt` | **9 failed / 1 passed**（1 passed = 「无数据 → 无按钮」反向锚，非判别格；失败全部为断言失败、非 collect 炸——可归因） |
| **GREEN v1**（新测试 v1 vs 改后实现） | `green/green_m4a_single.txt` | **1 file / 10 tests 全通过** |
| **RED v2**（最终版测试 vs 改前实现；受控回摆） | `red/red_m4a_diff_max_final.txt` | **10 failed / 1 passed**（11 tests；新增 R7 防御用例同样机制缺位红） |
| **GREEN v2**（最终版测试 vs 改后实现） | `green/green_m4a_single_final.txt` | **1 file / 11 tests 全通过** |
| GREEN（module8 全量回归·最终版） | `green/green_m4a_full_suite_final.txt` | **34 files / 262 tests 全通过**（改前基线 33/251；+1 文件/+11 用例 = 本批新测试） |
| GREEN（module8 全量回归·v1 版本） | `green/green_m4a_full_suite.txt` | 34 files / 261 tests 全通过（过程留档） |
| typecheck（最终版） | `green/green_m4a_typecheck_final.txt` | `tsc --noEmit` exit 0 |
| typecheck（v1 版本） | `green/green_m4a_typecheck.txt` | exit 0（过程留档） |

RED 失败样例（归因可辨，节选）：`改前红：无最大化按钮（机制缺位）: expected null not to be null`、
`改前红：BodySplit 无 data-diff-maximized 属性`。

## 三、复算命令（全部可独立复跑）

```
# 受控回摆红绿重证（推荐；自带指纹校验 + try/finally 恢复，风险最低）：
python test_reports/f21/r10/m4_a_diff_max/scripts/swing_red_green_final.py

# 手工 RED（需先以 presnap 覆盖回改前实现）：
copy test_reports\f21\r10\m4_a_diff_max\presnap\IdePanel.tsx.presnap modules\模块8_IDE协同面\src\IdePanel.tsx
python test_reports/f21/r10/m4_a_diff_max/scripts/run_vitest_capture.py test_reports/f21/r10/m4_a_diff_max/red/red_m4a_diff_max_final.txt src/__tests__/m4aDiffMaximize.test.tsx
# 恢复改后实现：
copy test_reports\f21\r10\m4_a_diff_max\after\IdePanel.tsx.after modules\模块8_IDE协同面\src\IdePanel.tsx

# GREEN（单文件）：
python test_reports/f21/r10/m4_a_diff_max/scripts/run_vitest_capture.py test_reports/f21/r10/m4_a_diff_max/green/green_m4a_single_final.txt src/__tests__/m4aDiffMaximize.test.tsx

# GREEN（module8 全量）：
python test_reports/f21/r10/m4_a_diff_max/scripts/run_vitest_capture.py test_reports/f21/r10/m4_a_diff_max/green/green_m4a_full_suite_final.txt

# typecheck：
python test_reports/f21/r10/m4_a_diff_max/scripts/run_typecheck_capture.py test_reports/f21/r10/m4_a_diff_max/green/green_m4a_typecheck_final.txt

# 指纹核验（应等于 after = 644077F1...）：
Get-FileHash modules\模块8_IDE协同面\src\IdePanel.tsx -Algorithm SHA256
```

## 四、覆盖与边界说明

- **本批通道 A**（11 用例）：器械自检（无数据反向锚 / 有数据正向锚）；按钮在场与属性默认；
  点击最大化（编辑器保挂载隐藏 / 树卸载 / 终端保挂载隐藏〔头行 data-hidden + 折叠体 data-folded〕/
  diff 独占在场）；还原幂等往返；三区互斥矩阵（diff↔terminal↔editor 防御性清零）；
  折叠联动（maximized 优先、折叠记忆位保持、还原恢复）；纯本地态非持久（remount 复位 +
  store 无 `diffMaximized` 字段）；R7 防御分支（最大化态数据面瞬时消失 → 还原入口保持可达）。
- **通道 B（机械活测）**：按批任务书「不重建 dist、不重启实例（收口批统一）」——
  活验随 M4-C 收口批统一执行（本批不冒充覆盖）。
- **器械自检**：M4A-I0 两格；互斥矩阵以「隐藏元素 `.click()` 仍可点」验证防御性清零路径
  （jsdom 无布局——受控属性迁移为可靠波形，R1-A 先例）。
- **零触碰面**：`IdeDiffView`（M3 统计/导航/自动定位）、`IdeDiffPanel`、`idePanelStore`
  （diffCollapsed 折叠记忆原样）；f17/f20_live/cross_branch/snapshot_rollup/public/
  `.trae/rules/`/AGENTS.md/current-note.md/note/tasks/checklist 均未触碰。
