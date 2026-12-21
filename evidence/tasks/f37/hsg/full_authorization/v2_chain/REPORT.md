# v2_chain REPORT（v2 双读链接通 · 叶全部返回 + lead 独立复算 + GN-004 观察）

> 【强制召回块】本节点已逐字召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）skill。
>
> 状态：**组级证据齐备，待人类裁决**；本文件不替代人类闭合。
> 组级契约：`GROUP_CONTRACT.md` v0（2026-11-19；§2.B.4 / §7 已补登）｜台账：`LEDGER.md`

## (1) 工程过程

1. lead 冻结组级契约（§0–§4）并并行派发四叶：A declaration / B producer+views / C UI / D fixture+audit。
2. A：extractor v1/v2 双读 + validator v2 校验（`AH-SCHEMA` / `L-10`）；A2：未知/缺失 schema → `/schema`。
3. B：producer v1/v2 双读、`make_leaf` claim 修复、`relations` 块、constellation anchor↔anchor 边；B2 收敛为 A 的单一来源并补 producer 关系闸门（路径 target / 复制 supersedes）。
4. C：`real_model.js` 新增 `relationsOf`/`memberRelations`/`relationSummary`；卷宗/统计“关联”用真实 view 边，demo 永远样例；v2 零关系显式文案；C2：V3.2 组件测试经 F40。
5. D1：3 篇 staging v2 + 5 篇非法 fixture + 迁移前审计基线；D2：E1–E8 端到端矩阵；D3：MATRIX 四值口径分栏。
6. lead 独立复算（不同调用路径：直接 import validator/producer API + `--selfcheck` 子进程），**26/26 PASS**；红先证 `RED_CONFIRMED`。
7. GN-004 独立观察：**CAUTION-PASS**（无 HARD；2 SOFT_BLOCK + 若干 CAUTION），已按 lead 职责收敛/登记（§3.7）。

## (2) 交接状态

| 项 | 状态 |
|---|---|
| V2 双读（extractor/validator/producer/UI 模型） | 已闭合（叶闭合 + lead 复算） |
| relations 投影（快照块 + constellation 边 + UI 模型层） | 已闭合（v2 端到端可见；v1 零影响） |
| UI 四区 DOM 行为 | **未执行**（禁 dev/live；仅模型 + 静态 pin + V3.2 组件测试） |
| v1 44 篇回归 | **条件闭合**（`--hash-scope none` block=0；默认 `all` 仅既有 f31 L-03） |
| v2 非法拒绝 | 已闭合（validator 5/5 + producer 防御闸门） |
| 迁移（44 篇 → v2 / Homura writer / `.anchors`） | **未开始（明确 gate，不在本组）** |

## (3) 最终结果（证据化）

### 3.1 叶与 task_id（逐字）

| 叶 | task_id | 证据根 |
|---|---|---|
| V2-A / A2 | `ses_e0dcb6e82ffeXUFEQQvYl7S0rK` | `evidence/A/**` |
| V2-B / B2 | `ses_e0dcb13b0ffeTEih9r57o72y7x` | `evidence/B/**` |
| V2-C / C2 | `ses_e0dcacccdffe0g1o3kehYe8R13` | `evidence/C/**` |
| V2-D / D2 / D3 | `ses_e0dca7c0affeZHvCgQcmtxU7a7` | `evidence/D/**`、`fixtures/**` |
| GN-004 观察 | `ses_e0dad32e6ffedV2c6XB2d6XMWy` | 本报告 §3.7 |

### 3.2 v1 不变（强证据）

- 44 篇 producer：`schema=hsg-real-snapshot/v1`、无 `relations` 块、root `sha256:874ec35b…d309a8`、counts 44/44、views 几何 46/44、47/46、101/228、46/87、50/95。
- 产品快照 `ui/data/real_snapshot.json` sha256 前后均为 `59872cbc…38fd3b`（未被覆盖）。
- lead 独立复算：新构建的功能载荷（除 `generated_at`/oracle 元数据）与产品快照**功能等价**；`--selfcheck` = oracle match / audit diff 0 / red-first 9/9。
- 变更前后输出逐项 diff = 0（B baseline）。

### 3.3 v2 relations 可见（端到端）

staging 3 篇（`fixtures/staging_v2/`）：

| 文档 | claim | relations |
|---|---|---|
| `v2_rel_a.md` | `fixture.v2.a` | `supports → fixture.v2.b` |
| `v2_rel_b.md` | `fixture.v2.b` | `refines → fixture.v2.a`；`depends_on → fixture.v2.zzz`（unresolved） |
| `v2_norel.md` | `fixture.v2.c` | 无（显式 0） |

- producer 输出：`schema=hsg-real-snapshot/v2`、`relations.state=captured`、`counts={total:3,resolved:2,unresolved:1,by_type:{depends_on:1,refines:1,supports:1}}`。
- `views.constellation` 关系边 3 条：`supports a→b`、`refines b→a`、`depends_on b→zzz`（`dashed=true`、`attributes.unresolved=true`、target `anchor:fixture.v2.zzz@0`）；无派生类型混入；`v2_norel` 无边。
- UI 模型层（真实 v2 快照）：`assertRealSnapshot` 通过；`relationsOf` captured/3；`relationSummary` 3/2/1；`memberRelations` a=1、b=2、c=0；v2 零关系构造快照 → `none`/0（不得 captured）。
- **未执行**：`constellation.js` 的 DOM 行为（`paintDossier`/`objectRelationStats`/`relationSummary` 在真实页面中的渲染/交互）。

### 3.4 非法 v2 拒绝（规则/pointer 稳定）

| 输入 | 规则 | pointer | token |
|---|---|---|---|
| v1 + relations | `AH-SCHEMA` | `/claims/0/relations` | `'relations' was unexpected` |
| 自引用 | `L-10` | `/claims/0/relations/0/target` | `relation_self_reference` |
| target 为路径 | `AH-SCHEMA` | `/claims/0/relations/0/target` | pattern mismatch |
| 9 条 | `AH-SCHEMA` | `/claims/0/relations` | `is too long` |
| item 带 note | `AH-SCHEMA` | `/claims/0/relations/0/note` | `'note' was unexpected` |
| 复制 supersedes | `L-10` | `/claims/0/relations/{j}` | `relation_duplicate_supersedes` |
| 未知/缺失 schema | `AH-SCHEMA` | `/schema` | `schema must be one of [...]` |

producer 防御闸门（`RELATIONS_INVALID`）：`relation_self_reference` / `relation_target_invalid` / `relations_over_max_items` / `relation_duplicate_supersedes`（v1+relations 按 v1 投影忽略，如实区分）。

### 3.5 测试与 F40

| 证据 | 结果 |
|---|---|
| `evidence/A/f40_green_a2` / `f40_red_a2` | 23/23 PASS；red 23/23 反事实 `AssertionError` |
| `evidence/B/f40_green_b2` / `f40_red_b2` | PASS=1（10 tests）；red 9 反事实 + 1 设计 skip |
| `evidence/C/f40_green` / `f40_red` | node tests 66/66；red 4 反事实 |
| `evidence/C/f40_v3/green/f40` | V3.2 组件 2 files / 6 tests（经 F40；`--maxWorkers=1`，RSS 336MB） |
| `evidence/D2/MATRIX.json` | `adapter_counts` 26 PASS + 6 expected-rejection FAIL(exit1)；`judgement_counts` 32/0；两栏分列 |
| `evidence/lead_verify/f40_green_r3` | lead 独立 **26/26 PASS**（含 unknown/missing schema `/schema`） |
| `evidence/lead_verify/f40_red_r3` | `RED_CONFIRMED` |
| `evidence/D2/audit_post_diff.json` | root/counts/state/views 与迁移前全等 |

### 3.6 既有残余（不伪装）

1. **f31 evidence 漂移（源侧，非本轮引入）**：`f31-architecture-audit.md` 声明 `.trae/specs/f31-architecture-audit/note.md` = `4c58…`，实测 `62c3…cb07`（note mtime 2026-11-17 09:23）。44 篇 validator：`none` → block=0；默认 `all` → **block=1（L-03, 仅 f31）**。属只读语料事实，未修、未伪装。
2. **audit_generator v2 真值 = `UNDECIDABLE (v2_semantics_not_implemented)`**：双读管线可读 v2，但 v2 语义真值未实现；未写成 PASS。
3. **UI 实机观感未跑**：本组禁启 dev/live；V3.2 视觉/交互仅由既有组件测试与 v1 路径不变支撑。
4. **迁移前仍缺的 gate**：44 篇 v2 迁移（B0/B1）、Homura writer / 真实 `.anchors`、v2 审计真值。
5. **`make_leaf` claim 修复的语义外溢**：`leaf.claim` 由 `{}` → 完整 14 字段；快照 root 不受影响（raw 文档 hash），但 `core/commitment` 的 canonical claim 摘要改变；`RollbackEngine` 当前未见生产接线（GN-004 观察），生产接线前需 owner 复核（见 `GROUP_CONTRACT §7`）。
6. **`supersedes` 双表达**：claim 的 `supersedes` 仍是代际权威；relations 复制同边被 L-10 / producer 拒绝；未新增派生边。

### 3.7 GN-004 独立观察与 lead 处置

> GN-004 不发放“通过”；以下为观察与处置记录。

| 项 | 等级 | 观察 | lead 处置 |
|---|---|---|---|
| SB-1 MATRIX 计数口径 | SOFT_BLOCK | `ALL PASS` 与同文件 6 个 adapter FAIL(exit1) 冲突 | **已收敛**：D3 改为 `adapter_counts` / `judgement_counts` 分栏 + 每案 `expectation_kind`；自检 green/red 通过 |
| SB-2 V3.2 直跑 vitest | SOFT_BLOCK | 6/6 未经 F40 | **已收敛**：C2 新增 `run_ui_v3_vitest.py` 经 F40；green 2 files/6 tests；red 反事实成立；`v3_status.json` 标注 DOM 未执行 |
| C-1 44 篇 block=0 | CAUTION | 默认 `all` 有既有 f31 L-03 | **已登记条件闭合**：契约 §A.3/§6.1 与报告 §(2) 均改为条件；不伪装 |
| C-2 commitment 外溢 | CAUTION | full claim 改变 commitment 摘要 | **已登记**（§3.6-5 / 契约 §7）；保留修复（relations 前提）；生产 rollback 接线前 owner 复核 |
| C-3 UI 四区措辞 | CAUTION | DOM 未执行 | **已降级**：报告改为“UI 模型层 + 静态 pin + V3.2 组件；DOM 未执行” |
| C-4 台账/契约滞后 | CAUTION | LEDGER/§2.4 引用不一致 | **已修复**：LEDGER 全行回填；契约补 §7、引用改为 §2.B.4 |
| C-5 未知 schema pointer | CAUTION | pointer 误导 | **已修复**：A2 → `AH-SCHEMA` + `/schema`；lead 复算 26/26 |
| I-1..I-8 | INFO | 契约同构、按 schema 选择、无越界、红先证可红、demo 不冒真实 | 采纳；无动作 |

## 四值结论

- 叶 A/B/C/D 范围内：**PASS**（各自证据齐备；SB-1/SB-2 已收敛）。
- lead 独立复算：**PASS（26/26；v1 功能等价；v2 端到端可见；red 可红）**。
- GN-004：**CAUTION-PASS**（无 HARD；SOFT_BLOCK 已收敛；CAUTION 已登记/降级）。
- 组级（双读链接通范围）：**PASS（警示放行口径）**；**不构成迁移闭合**。
- 明确未闭合：44 篇 v2 迁移 / Homura writer / v2 审计真值 / UI DOM 实机 / commitment 生产接线复核。
