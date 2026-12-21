# GN-004 T1-R2 阻断修正记录（f24-golden-baseline v3）

> **状态**：**v3 修正完成，待 T1-R3 复审**｜2026-11-06。**不宣称通过/闭合**。
> **输入**：`ledger/gn004_t1_r2.md`（T1-R2 阻断：HARD-1/2/3 + SOFT 0 + 观察 12）；`test_reports/f24/channelB/selfcheck_audit.md`；`test_reports/f39/w7/live_20261105/SUMMARY.md`；`AGENTS.md §4.13 v46`。
> **写面**：本文件 + 本支线四锚 + note。**未改** f24/f24-β/current-note/AGENTS/product。

---

## 一、HARD-1（28/136 分解不可复算）

### 处置

**权威分解（源文 `selfcheck_audit.md:22/148/151-164`）**：

```
28 = 15 execution_covered（≥1 executed 路径；其中 6 个仍有未执行子路径）
   + 13 execution_covered_partial
```

| 口径 | v2 错误 | v3 修正 |
|---|---|---|
| 28 构成 | 「1 路径 executed + 15 全量 + 13 分项」（1+15+13=29） | **15 execution_covered + 13 partial** |
| 15 含义 | 「15 全量」 | 有 ≥1 executed 路径的 **id 数**；6 个仍有未执行子路径 |
| 13 含义 | 与「13 案/轮」混用 | **13 个 partial id**；「13 案/轮 = 12 pass + 1 partial（G2 UI）」**单列** |
| 6 点 | 「映射到未执行路径 / 不得计入」→ 28 会变 22 | 属 **15 内**；**补跑未执行子路径，或标 partial + 未闭合子项**；剔除仅经 V-GB-2/人类书面范围裁定 |
| 65 路径 | 7 有证据（3 全 + 1 有效 + 3 部分） | 同；明确源文 `executed 3 + equivalent 1 + partial 3 + unexecuted 54 + restricted 2 + new_missing 2` |
| 108 | 102 + 5 + 1 | 同（无变化） |

### 落点

- `spec.md §三 C-GB-2`、`§四 输入 1`、`§5.2`、`§六 R1`
- `topology.md §三 GB-B2`
- `tasks.md §3.2`、`§五 R1`
- `checklist.md §一 C-GB-2`、`§二 GB-B2`、`§六 R1`
- `note.md §三 D-13`
- 旧 `ledger/gn004_t1_fix.md` P0-1 状态改「部分修（T1-R2 HARD-1）」

### 证据

- 权威源文：`test_reports/f24/channelB/selfcheck_audit.md:22` / `:148` / `:151-164` / `:240-377`
- 复算：15 + 13 = 28；1+15+13 = 29（已删除该写法）
- 6 点：`OB-18 / D-T9C-1 / OB-29 / OB-34 / OB-35 / T17-1` 在 15 内

---

## 二、HARD-2（prep 语义与 MIS 不可复算）

### 处置：选方案 (a)

**固定语义**：

- **prep** = 窗口领用/前置门准备，**不依赖静态产物**，可与静态面同时进行；**不是独立 WP、不计入 MIS 顶点**。
- **inject** = 调度门，**prep + A1/B1/RT1 完成后放行**；A2/B2/RT2 依赖 inject。
- **MIS** 只在严格依赖 DAG（GE1–GE9 + GE16，不含调度门）上计算：L0 = `{M1,A1,B1,RT1}` = 4；L1 = `{M2,A2,B2,RT2}` = 4；**|α| = 4**（两个等值最大反链，**非唯一**）。
- 删除「prep 依赖 A1/B1/RT1」；删除「唯一最大反链」。

### 落点

- `topology.md` 修订 v3、§三 GB-LIVE、§五 MIS、§6.2、mermaid
- `tasks.md` 修订 v3、§二、§1.2 GB-LIVE
- `note.md` D-07

### 证据

- 复算：L0/L1 各 4；prep/inject 不计顶点 → 不再产生「L0=5」反例。
- 边集：M1→M2、RT1→M2、A1→A2、B1→B2、RT1→RT2、{A2,B2,RT2,M1,M2}→F1、F1→F2、{F2,M2}→GB4。

---

## 三、HARD-3（逐条残余证据结构 + 6 点 + 136↔65 映射）

### 3.1 残余证据结构

- `checklist.md §六` 表新增列：**前置门证据**、**消除尝试及失败证据**；列集合 = `# | 残余 | 执行值 | 执行态 | 原因 | 前置门证据 | 消除尝试及失败证据 | owner | 失效条件`。
- 每条 `BLOCKED/UNDECIDABLE` 缺任一 → 不得作为残余接受，判 `BLOCKED（未定义）`。
- V-GB-2 仍要求逐条裁决（`spec.md §2.1`、`checklist.md §九`）。

### 3.2 删除「6 点剔除」无准则路径

- 改为：**补跑未执行子路径，或标 partial + 未闭合子项**；**剔除仅经 V-GB-2/人类书面范围裁定**。
- 落点：`spec.md §5.2` / `C-GB-2`、`tasks.md §3.2`、`topology.md §三 GB-B2`、`checklist.md §一/§二/§六`。
- **不得**以剔除缩小 136 分母。

### 3.3 136↔65 映射来源

- 显式记录源文：B-00 **无 id 级映射**（仅组级）；审计映射为**审计侧构造**，须 R-05/GN-004 复核（`selfcheck_audit.md:130-136/392/443`）。
- GB-B1 输入补：`f24 semantic_map.md` 的 **136 id 表** + `selfcheck_audit.md §4.2/§4.5` **映射规则**。
- GB-B1 产出：`mapping_source = f24-audit-constructed`、`mapping_verified = <R-05/GN-004 状态>`。
- 假设清单补「136↔65 映射为审计侧构造」（`topology.md §十一`）。
- `audit_points.py` 断言增：**65 路径全用**（每条 ≥1 覆盖点）、**136↔65 双向**（每点 path_id ∈ 65；无孤立路径）、`mapping_source/verified` 在案。
- 落点：`spec.md §四 输入 14/15`、`§5.2`；`topology.md §三 GB-B1`、`§八`、`§十一`；`tasks.md §1.2/§1.3 GB-B1`；`checklist.md §二/§五/§八`；`note.md D-17`。

---

## 四、P1 / 观察项处置

| # | 问题 | 处置 | 落点 |
|---|---|---|---|
| P1-G2a | spec §8.1 写 GB4 | 改 **GB3** | `spec.md §8.1` |
| P1-G2b | §7.1「禁改 current-note」与 G2 主线程写冲突 | 改「子代理只读禁改；主线程 G2 closeout 除外」 | `spec.md §7.1` |
| P1-ledger | 旧 ledger「已处置」不实 | 旧 ledger 加历史声明；P0-1/P0-4/P0-5 改「部分修（T1-R2 HARD-x）」；P0-2/P0-3 改计划层/部分修 | `ledger/gn004_t1_fix.md` |
| P1-time_wall | 多行缺 stall/资源/证据落点 | 每条路级/WP 级 `time_wall` 补 `step/case/whole/stall/resource/cleanup/evidence` | `tasks.md §1.2/§1.3` | **部分修（v3 缺 `case`/`overrun`/`approved_exception`；v4 已补）** |
| P1-AGENTS | note 记「按人类转述」 | 改「`D:\eureka_agent\AGENTS.md §4.13 v46` 原文（406–460 行）已读，23:40」 | `note.md §五` |
| P1-CP | tasks vs checklist CP 命名不一致 | 统一 `CP-GB-0 / CP-GB-A / CP-GB-B / CP-GB-RT / CP-GB-WALL / CP-GB-F / CP-GB-final` | `tasks.md §〇`、`checklist.md §三` |
| P1-三值 | tasks「交接三值」列 5 标签 | 改为「进度五态」+「交接三值映射」 | `tasks.md` 头部 |
| P1-f39 | PASS 清单漏 T9 record / S3-S5 kernel | 补入 PASS 清单；T9 frame/S3-S5 record（UI）保持 UNDECIDABLE | `spec.md §5.2`、`tasks.md §3.3` |
| P1-M1 | GB-M1 brief「f24 schema」 | 改「f24 `semantic_map.md`（只读）+ schema + S5 证据」 | `tasks.md §1.3 GB-M1` |
| P1-残余值 | 值列「待定/记录/并入」 | 严格四值；未执行 `—` + 执行态「待执行（不计 verdict）」 | `checklist.md §六`、`tasks.md §五` |
| SOFT-8 | T1/T1-R2 task_id 未捕获 | 记「缺失（原因：主线程未提供）」；T1-R3 起严格捕获 | `tasks.md §1.4`、`note.md §六` |
| SOFT-10 | `reuse_gate` 无 schema | 冻结 `reuse_gate.json` 字段 + per-evidence manifest | `spec.md §5.2`、`checklist.md §五/§八` |
| SOFT-12 | 点级矩阵「六列」vs 7 列 | 标题改「七列（六列必填 + 上下文）」 | `topology.md §三` |

---

## 五、证据索引

- 四锚 v3：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`
- note v3：`note.md`
- 权威源文：`test_reports/f24/channelB/selfcheck_audit.md`
- T1-R2 记录：`ledger/gn004_t1_r2.md`
- f39 W7：`test_reports/f39/w7/live_20261105/SUMMARY.md`
- AGENTS：`D:\eureka_agent\AGENTS.md §4.13 v46`（406–460 行）
- 历史 T1 记录：`ledger/gn004_t1_fix.md`（状态已按 T1-R2 校正）

---

## 六、剩余项（不在本批宣布解决）

- **T1-R3 未执行**；复审可能提出新问题。
- HARD 的「已修」= 文档/计划层修正，**非执行验证**；执行期仍须真实证据。
- f39 W7 FAIL/UNDECIDABLE、f28 menubar UI、P5 R3/R5/R9、typecheck 基线、R0*/Fva* 等仍为残余（checklist §六 R1–R18）。
- 所有 actual id 待回填/缺失。
