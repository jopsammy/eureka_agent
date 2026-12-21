# F702 面-A · 门状态登记（INV-GATE-1 / 2 / 3）

- run_id: `20261124T214831Z`
- ts_local: `2026-11-24T21:48:31+08:00`
- actor: F702 face-A leaf（只读核验 + 证据产出）
- 判据源: `face-checklist.md §一` / `face-spec.md §三`
- 判定值域: `已闭合` / `未闭合` / `当前不可判定`（外加 `BLOCKED(<reason>)` 仅用于前置不可达）

## 判据逐条三值

| 判据 | 面定义 | 三值 | 证据路径（可复跑） | 一句话结论 |
|---|---|---|---|---|
| **INV-GATE-1** | R15 收口记录存在（明确闭合语句 + 证据指针） | **`未闭合`** | `.trae/specs/r15-stop-scope-identity/{spec,topology,tasks,checklist,note}.md`；`test_reports/r15/report/R15_REPORT.md`；`test_reports/r15/**` | 无 R15 整体收口/闭合声明；最深只到子波次 R15.5g「收口」，且显式写「不自闭合；R16 未启动」；R15_REPORT 判 W1 未闭合（A-1 BLOCKED / A-2 FAIL / A-3 FAIL）、W3 未启动。 |
| **INV-GATE-2** | F701-a FIXED 17/17 + 形式校验 | **`已闭合`** | `.eureka/.anchors/specs/F701-a/FIXED.json`（gen9）；`./inv_gate_2.json`；`./verify_report.md` | 17/17 sha256 与 manifest 逐字一致；17 md 齐（main 5 + subs 4×3），无缺失、无多余；四锚齐 + 三段交接在案。 |
| **INV-GATE-3 / FC3-C4a** | C4a 四优先级 + 饱和测试证据 | **`未闭合`** | `test_reports/f702/c/c4a/**`（本波开始时事实路径） | 路径不存在（`test_reports/f702` 整树在本 run 时刻尚未建立）；事实为零，未伪造目录。 |

## 判定说明

### INV-GATE-1（只做状态登记）
检索口径：
1. `grep '收口|闭合|完成|CLOSE|DONE|PASS'` 于 `.trae/specs/r15-stop-scope-identity/*.md`。
2. 全文读 `checklist.md` 尾部（§十六）与 `note.md` 尾部（§八）。
3. 全文读 `test_reports/r15/report/R15_REPORT.md`。
4. 列 `test_reports/r15/{report,w0,w1,w2,_harness}` 找 closeout/summary 类产物。

命中位置与判定：
- `checklist.md:219` 标题「R15.5g 收口 + R16」，但 `:220` 明写「**不自闭合**；`current-note.md` 未写」；`:238`「R16 … **未启动（门槛）**」。
- `note.md §8.3` 未闭合项 7 条（D_DOM/D_total 未达、A_main 离群、R16 未启动、GN-004 未拉起）。
- `R15_REPORT.md` S0/S7：W1 `未闭合`（A-1 BLOCKED / A-2 FAIL / A-3 FAIL / A-4 PASS 契约层），W3 `未启动`；页脚「BLOCKED/UNDECIDABLE 不得读成产品绿」。
- 存在「收口」字样的均系子波次（R15.5c / R15.5g）停手汇报，不构成 R15 整体收口；按判据「仅有 W1/W2 子任务完成不算」→ `未闭合`。

### INV-GATE-2（复算）
- manifest 口径：`target = .eureka/.anchors/specs/F701-a/`；清单为**相对路径**；hash = **sha256**（小写 hex，manifest 值带 `sha256:` 前缀）。
- 复算：17/17 逐文件一致；`mismatch=0`；`missing=0`；`extra_md=0`。
- split：main 5（checklist/note/spec/tasks/topology）+ subs `{MB,TX,BP,IS}` ×3 = **17**，与 `file_count:17` 相等；无不足/超出。
- 形式：四锚（spec/topology/tasks/checklist）+ note 齐；每份均含三段交接 `(1)工程过程/(2)交接状态/(3)最终结果`。
- 遗留（manifest 已登记，非形式失败）：`FIXED.residuals[1]` 说明冻结副本 CP0b 文本仍为 gen1「未闭合（[V] 已过；待 Homura）」；program-level 闭合语句承载于 `note §十七` / `tasks §十五` / `FIXED.status`（gen9），spec/topology/checklist 正文按 append-only 未改。详见 `./verify_report.md`。

### INV-GATE-3
- `Test-Path test_reports/f702` = `False`；`…\c` = `False`；`…\c\c4a` = `False`。
- 结论 `未闭合`；本叶未创建任何 `c/c4a` 目录或文件。

## 门当前还差什么（一段式）
门（INV-GATE-1/2/3 同时成立）当前**未过**：INV-GATE-2（F701-a 冻结物形式与哈希）已成立；但 INV-GATE-1 缺 R15 整体收口/闭合记录（现仅子波次停手汇报，且 R16 未启动，W1 未闭合），INV-GATE-3 缺 `test_reports/f702/c/c4a/**`（C4a 四优先级 + 饱和测试证据，事实路径不存在）。二者未闭合，故 面-B/C/D 的执行门仍处 `BLOCKED(execution_gate)` 状态，直到 R15 收口记录与 C4a 证据各自就位。
