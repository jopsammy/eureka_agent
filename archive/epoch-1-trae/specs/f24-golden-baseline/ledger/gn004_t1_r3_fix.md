# GN-004 T1-R3 阻断修正记录（f24-golden-baseline v4）

> **状态**：**v4 修正完成，待 T1-R4 复审**｜2026-11-07。**不宣称通过/闭合**。
> **输入**：`ledger/gn004_t1_r3.md`（T1-R3 阻断：HARD-4 新发现；HARD-1/2/3 已修净；SOFT=0；P1 8 项）；`AGENTS.md §4.13` 445–454（F40）；手册 §B-增补16/17（B-90~B-99）。
> **写面**：本文件 + 本支线四锚 + note。**未改** f24/f24-β/current-note/AGENTS/product。

---

## 一、HARD-4（F40 唯一测试入口未纳入）

### 1.1 处置

**全锚纳入 F40**：

| 落点 | 变更 |
|---|---|
| `spec.md` | 新增 **GB-I13**（F40 唯一入口）；`GB-I8` 升级为**六值**；输出契约第 7 项改适配器证据包；C-GB-7 改「F40 + 时间墙/缺陷」；§5.2 增 F40 入口段；§5.4 证据契约 10 件；§7.1/§7.3 红线/停手；输入 10 增 F40 |
| `topology.md` | §三 GB-RUN/GB-WALL/GB-LIVE 登记适配器；§六 调度增「F40 适配器」共享入口；§八 brief 同步；§九 接口表增适配器共享面 |
| `tasks.md` | 1.2/1.3 每条 A/B/RT 委派与 GB-WALL brief 写「经 `test_entry_adapter.py`」；§3.1-3.4 正式执行改适配器调用；§六 停手增 F40 |
| `checklist.md` | C-GB-7、§二、CP-GB-WALL、§五、§7.2、§7.4、§八、§九 同步；新增 F40 assert |
| `note.md` | 状态/修订 v4；读取记录补 AGENTS F40 原文；U-19；审查记录补 T1-R3 |

### 1.2 证据契约（10 件）

每案：`summary.json` + `result.json` + `time_wall.json` + `preflight.json` + `cmd.json` + `stdout.log` + `stderr.log` + `progress.txt` + `resources.json` + `orphans.json`；另保留 `selfcheck.json` / `red_first.json` / `defects.json`。缺一不得 PASS。

`time_wall.json` 增：`overrun` / `approved_exception` / `wall_violation`；`case` 字段显式（非 MDLT 写 `case=—`）。

### 1.3 六值

`GB-I8` / `checklist §7.4`：`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`；`STALL`/`TIMEOUT` **不得写成空/False/空数组**；六值→三值映射显式（PASS→已闭合；FAIL→未闭合；其余→当前不可判定）。

### 1.4 审批门

`GB-RUN` / `GB-WALL`：`>120s ≤300s` → `--approved-overrun --approval-ref`；`>300s` → `--human-approved --approval-ref`；**>5min 仍须跑前人类显式授权该轮**；适配器参数不替代该授权。

### 1.5 入口改写

- `tasks.md §3.1-3.4`：正式执行命令改为 `python test_reports/_harness/test_entry_adapter.py --script ...`；
- `checklist.md §八`：正式执行/闭合证据命令改为适配器；`reuse_gate.py`/`compare.py`/`audit_*.py` 明确为**非测试静态证据**或适配器 `--script`，不产生 PASS 证据；
- 直跑 `run_l*.py`/`b0*.py`/`vitest`/playwright/`probe.py` 仅可作适配器内 `--script`。

---

## 二、P1 处置

| # | 问题 | 处置 | 落点 |
|---|---|---|---|
| P1-a | 13 案/轮 partial 归因错 | 改为 **12 pass + 1 partial = B-05/E2 的 M3 腿（观测未发生）**；**B-01/G2 UI 环另计待核** | spec §5.2、tasks §3.2、note D-13 |
| P1-b | R16 值不一致 | 统一为 **未执行 → 待执行（不计 verdict）**；不得写成 UNDECIDABLE（无消除尝试） | spec §六 R16、checklist §六 R16、tasks §五 R16 |
| P1-c | R12/R13 `FAIL/风险` | 改为 **风险登记（不计 verdict）**；**T13 本身 = PASS（caveat）**；RT 变体单独判定 | spec §六 R12/R13、checklist §六、tasks §五 |
| P1-d | time_wall 全字段 | 每条补 `case`；`time_wall.json` 补 `overrun/approved_exception/wall_violation` | tasks §1.2/§1.3、checklist §7.2 |
| P1-e | ledger 状态过报 | 旧 ledger：P0-3/P1-14/P2-1/P2-2 改「部分修/已修（v4）」；r2_fix P1-time_wall 改「部分修（v4 已补）」 | `ledger/gn004_t1_fix.md`、`ledger/gn004_t1_r2_fix.md` |
| P1-f | note 读取记录未更新 | §五 时间范围改 2026-11-06 22:44 ~ 2026-11-07 02:06；5.1 改 v1→v4；补 r2/r3 ledger 与 AGENTS F40 原文记录 | note §五 |
| P1-g | 65 路径全用 vs 14 孤立 | GB-B1 必须「扩展映射」或登记 `isolated_paths.json` 豁免（R-05/GN-004）；14 条列名在案 | spec §5.2、topology §三/§十一、tasks GB-B1、checklist §二/§八 |
| P1-h | RT-S5 计数口径 | 统一「**16 案覆盖 13 类**」（spec/tasks/checklist 一致） | spec §5.3、tasks §3.3/§四、checklist §4.2 |

---

## 三、证据索引

- 四锚 v4：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`
- note v4：`note.md`
- T1-R3 记录：`ledger/gn004_t1_r3.md`
- F40 原文：`AGENTS.md §4.13` 445–454；手册 §B-增补17（B-95~B-99）
- 适配器：`test_reports/_harness/test_entry_adapter.py` + `README.md`（存在性已核；未执行）
- 旧修正记录状态：`ledger/gn004_t1_fix.md`、`ledger/gn004_t1_r2_fix.md`（已按实况校正）

---

## 四、剩余项（不在本批宣布解决）

- **T1-R4 未执行**；复审可能提出新问题。
- HARD 的「已修」= 文档/计划层修正，**非执行验证**；适配器 `--self-test` / trial 未复核。
- 残余 18 项仍待执行（checklist §六 R1–R18）。
- 14 条孤立路径的「扩展映射 / 豁免」须 GB-B1 决定并留痕。
- 所有 actual id 待回填/缺失。
