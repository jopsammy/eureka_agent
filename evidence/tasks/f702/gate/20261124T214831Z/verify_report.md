# F702 面-A · 0-02 形式完整性核对（F701-a 冻结锚点）

- run_id: `20261124T214831Z`
- ts_local: `2026-11-24T21:48:31+08:00`
- 作用域: `.eureka/.anchors/specs/F701-a/`（FIXED.json `target`）
- 性质: 纯只读核对；未写任何产品码 / 未改 `.anchors/**` / 未改 F701-a 与 R15 四锚

## 一、四锚 + note 是否齐

| 面 | 文件 | 存在 | 备注 |
|---|---|---|---|
| 定形面 | `spec.md` | ✅ | size 35170 |
| 结构面 | `topology.md` | ✅ | size 21788 |
| 执行面 | `tasks.md` | ✅ | size 52496 |
| 证据面 | `checklist.md` | ✅ | size 36177 |
| 三段交接 | `note.md` | ✅ | size 79453 |
| 子支线 | `subs/F701-a-{MB,TX,BP,IS}/{spec,tasks,checklist}.md` | ✅ ×12 | 每子支线 3 件 |

结论：四锚齐 + note 齐 + 四子支线三件齐 = 17 md，与 `FIXED.file_count=17` 一致。

## 二、三段交接（过程 / 状态 / 结果）是否在案

| 文件 | (1) 工程过程 | (2) 交接状态 | (3) 最终结果 | 行号 |
|---|---|---|---|---|
| `spec.md` | ✅ | ✅ | ✅ | 132–136（§十 交接状态（三段，强制）） |
| `topology.md` | ✅ | ✅ | ✅ | 390–392 |
| `tasks.md` | ✅ | ✅ | ✅ | 165–167 |
| `checklist.md` | ✅ | ✅ | ✅ | 444–446 |
| `note.md` | ✅ | ✅ | ✅ | 4（性质声明）+ §一 工程过程 / §二 交接状态 / §三 最终结果 |

四个子支线（MB/TX/BP/IS）各 3 件亦均含三段交接（grep 52 命中，覆盖全部 17 md）；无缺失。

结论：三段交接**在案且结构完整**。

## 三、"无未记录改动"扫描（口径 + 结果）

**口径**：以 `FIXED.json`（gen9）为唯一冻结基线，对其 `target` 目录做「磁盘 vs manifest」双向差分：
1. manifest 记录的 17 个相对路径 → 逐文件 sha256 复算（见 `./inv_gate_2.json`）。
2. 磁盘上所有 `*.md` → 与 manifest 键集合求差（磁盘有但未记录 / manifest 有但磁盘缺）。
3. 非 md 文件单独列出（manifest 仅声明 md，结构口径 = "17 md"）。

**结果**：
- sha256：**17/17 一致**（mismatch 0）。
- 磁盘有但 FIXED 未记录（md）：**无**（`disk_minus_manifest = []`）。
- FIXED 有但磁盘缺（md）：**无**（`manifest_minus_disk = []`）。
- 实际目录清单（18 个文件 = 17 md + 1 manifest）：`checklist.md`、`FIXED.json`、`note.md`、`spec.md`、`tasks.md`、`topology.md`、`subs/F701-a-BP/{checklist,spec,tasks}.md`、`subs/F701-a-IS/{checklist,spec,tasks}.md`、`subs/F701-a-MB/{checklist,spec,tasks}.md`、`subs/F701-a-TX/{checklist,spec,tasks}.md`。
- 非 md：仅 `FIXED.json`（manifest 自身，按设计不自列）。

结论：**冻结目录无未记录改动、无缺件、无多余 md**。

## 四、观察项（不改变 INV-GATE-2 结论，供 leader 登记）

1. **CP0b 文本滞后（manifest 已自述，非未记录改动）**：`FIXED.residuals[1]` 明示；five main anchors 的 `(2) 交接状态` 仍是 gen1 快照 `未闭合（[V] 已过；待 Homura）… W1 未启动`。gen9 program-level 闭合的权威语句在 `note.md §十七`（715–756）与 `tasks.md §十五`（440+）/ `FIXED.status`。属 append-only 保留旧文本的设计后果，形式上三段齐备，状态以 §十七/§十五 为准。
2. **draft 源 vs 冻结副本存在篇幅差**（范围外，仅记录）：`.eureka/specs/F701-a/`（planning draft）多份文件显著大于冻结副本（如 note 234532 vs 79453、checklist 112689 vs 36177、tasks 78028 vs 52496）；`spec.md`/`topology.md` 与各 `subs/*/spec.md` 尺寸一致。`note §十七` 写面声明「仅 `.eureka/.anchors/specs/F701-a/**`」，gen3–gen9 未回写 draft。故 draft 非本轮 FIXED 判据对象；本项不影响「冻结目录无未记录改动」，但提示 draft 与冻结副本**不可互相替代引用**。
3. **manifest 自身哈希不可自证**：`FIXED.json` 不列入 17（自引用不可），其 gen9 写后哈希由 `test_reports/homura_closure_20261124/` 证据承担（本叶未复算，不宣称）。

## 五、未闭合项 / 回退点

- 本核对无 `BLOCKED` / `UNDECIDABLE`：目录可读、manifest 结构明确、复算全部成功。
- 未闭合项：无（仅上述观察项，均已在 manifest 或归入范围外）。
- 回退点：若后续 FIXED gen 更新，需以新 manifest 重跑本核对命令；本报告对应 gen9 / run `20261124T214831Z`。
