# anchor-alignment 组级总报告

> 组级包：anchor-alignment ｜ 范围 135 = A5 + B86 + C44
> 性质：**组级对齐包，非全局闭合**。
> 强制召回：执行节点已显式加载 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）；派发子节点时委派 prompt 逐字包含召回块并要求继续向下传递。

---

## 一、执行摘要

本次组级对齐在「唯一写面 = anchor-header JSON」的组级契约下完成三批：

- **A（F701，5 篇）**：修正 2 处 `evidence[1].hash`（note.md / tasks.md），其余 3 篇零改动。基线 block=2 → 改后 block=0。
- **B（legacy 86 篇）**：修正 8 篇 S2_步1..8 的 `evidence[0].hash`，78 篇零改动，全部保持 `status=archived`。基线 block=8 → 改后 block=0。
- **C（H-14 44 篇）**：只做语义核查，**零改动**。aligned 39 / drift_candidate 5 / undecidable 0；基线 block=0 → 改后 block=0。

**135 总验收：`files=135 claims=135 violations=0 block=0 warn=0 hash_recomputations=280 verdict=PASS`。** 分组 + 总数 validator block 全部归零，验收口径达成。

---

## 二、三组结果

| 组 | 文件 | claims | 改动 | 基线 block | 改后 block | verdict |
|---|---:|---:|---|---:|---:|---|
| A | 5 | 5 | 2 字段（note / tasks） | 2 | 0 | PASS |
| B | 86 | 86 | 8 字段（S2_步1..8） | 8 | 0 | PASS |
| C | 44 | 44 | 0（零改动） | 0 | 0 | PASS |
| **ALL** | **135** | **135** | **10 字段** | **10（合成）** | **0** | **PASS** |

- A notes=5、B notes=86（L-06「supersedes 目标不在本批 → not judged」），**非 warn、不阻断**；C notes=0。
- ALL 改前未单跑，block 由分组基线合成（2+8+0=10）。

---

## 三、135 总验收

| 指标 | 值 |
|---|---|
| files | 135 |
| claims | 135 |
| violations | 0 |
| block | 0 |
| warn | 0 |
| hash_recomputations | 280 |
| schema | `sha256:dbc573f8b6d7` |
| registry | 30 |
| verdict | **PASS** |

分组复跑：A `5/5 block 0 PASS`、B `86/86 block 0 PASS`、C `44/44 block 0 PASS`。

---

## 四、逐项验收清单

- [x] A 组：`note.md` / `tasks.md` 的 `claims[0].evidence[1].hash` 已对齐真实文件；spec / topology / checklist 零改动；body_hash 5/5 未变。
- [x] B 组：S2_步1..8 的 `claims[0].evidence[0].hash` 已对齐真实 `.anchors/S2_步N.json`；78 篇零改动；body_hash 8/8 未变；status 全保持 archived。
- [x] C 组：44/44 语义核查完成；aligned 39 / drift_candidate 5 / undecidable 0；3 条 relations 核查通过；零改动。
- [x] A validator（`A_post`）= PASS，block=0。
- [x] B validator（`B_post`）= PASS，block=0。
- [x] C validator（`C_post`）= PASS，block=0。
- [x] ALL validator（`ALL_post`）= PASS，files=135 claims=135 block=0。
- [x] INVENTORY_135.json 由脚本生成：total=135，A5+B86+C44，status closed30/declared18/archived86/unverified1。
- [x] 三个 Homura 子会话 task_id 逐字登记：
  - Batch A：`ses_e081628feffewgyLJTdpOmJ2cJ`
  - Batch B：`ses_e0811648affe3sukrL5P0QEMyP`
  - Batch C：`ses_e080540feffe4XP7z6t7pCI1kX`
- [x] 方法注记：86 / 135 批复跑均显式 `--max-files 400 --max-claims 400`。
- [x] 残余 8 条已单列（§七），未就地改。
- [ ] **全局闭合：否**（本包为组级对齐包，见 §九）。

---

## 五、根因

- **A（as-of 陈旧）**：两处 evidence.ref（`.eureka/specs/F701_eureka-prokaryon/{note,tasks}.md`）**均存在**；note.md mtime 2026-11-13T00:17:20、tasks.md mtime 2026-11-12T09:54:47，均在锚点 `asserted_at=2026-11-12T08:08:53+08:00` 之后被编辑 → 锚点钉的是旧字节，**非文件缺失**。
- **B（as-of 陈旧）**：8 个 ref（根 `.anchors/S2_步N.json`）**均存在**；其 mtime 为 S2_步1..5 = 2026-11-19T06:02（重写）、S2_步6..8 = 2026-11-03，均晚于文档 `asserted_at=2026-10-30T09:40:27+08:00` → 锚点钉的是旧字节；对照 `S2_步9.json` mtime 2026-10-15 与声明仍一致（未漂移）。
- **C（无语义漂移阻断）**：0 block；5 个 drift_candidate 属语义/进度滞后与证据链断点，不影响机械头合法性。

---

## 六、方法注记

- validator 默认 `--max-files` 上限 64；86 / 135 批必须加 `--max-files 400`（并 `--max-claims 400`）。
- 所有正式复跑经 `val_group.py <A|B|C|ALL> post`，底层为 `anchor_validate.py ... --json-out ... --max-files 400 --max-claims 400 --timeout 120`。
- 原始基线快照已归入 `_raw/`（移动，不删除）。

---

## 七、残余（8 条，必须单列）

1. **B 正文与 header 已不一致（重要）**：8 篇正文各有 3 处旧 hash 残留（约 L60 元信息、L80 证据来源、L82 valid_until 引用）。本次只改 header，正文未动以免改 body_hash → 需另开「正文同步 + body_hash 重算」变更。
2. **B `valid_until.dependency` 故意保留旧值 ×8**：按「只改 evidence.hash」纪律未动；validator 不校验其一致性（仅 L-05 存在性），属语义残余，建议随 H-14f 类刷新一并处理。
3. **B legacy 既有形态**：8 篇（及 S2_步9）`supersedes` = 自身 claim id（规范禁止形态，legacy 导入遗留）；正文 L64 写 generation `1`/null，header 实为 `2`/`legacy.S2:-N`。未改。
4. **A L-06 notes ×5**：`supersedes` 目标不在本批 → validator「not judged」，非阻断。
5. **C 5 个 drift_candidate**：属「需重跑 H-14a 状态抽取 / H-14f 刷新包」，不宜就地改写（就地改会破坏 `provenance=declared` 映射链与 2026-11-20 H-14f 包 SHA 口径），故零改动上报。
6. **C 行号漂移观察（非 header）**：f26 `216→236`、f27 `145→153`、f28 `187`、f29 `209→214`、f35 `5→:63`、s5-finalization `157→182`（append-only 修订所致）。
7. **无 git 跟踪**：`test_reports/f37/hsg/new_standard/documents` 与 `h14/documents` 不在 git 跟踪内（`git status --porcelain` 空），证据链 = 本包 + `_raw/` 快照。
8. **不宣称 135 全局闭合**：本包只证明「135 篇机械头合法（block=0）+ A/B 证据 hash 与真实文件对齐 + C 语义核查零改动完成」；不等于任务闭合、不等于 H-14f / F37 人类签收。

---

## 七-补、写入审计（Write Audit）

> 复核源：`_raw/WRITE_AUDIT.txt`（本包自包含证据）。

**本次执行写面 = 恰好 10 篇锚点文档 + `alignment/`：**

| 组 | 写入文件 | mtime | 数量 |
|---|---|---|---:|
| A | `.eureka/.anchors/specs/F701_eureka-prokaryon/note.md`、`tasks.md` | 2026-11-20T15:44 | 2 |
| B | `test_reports/f37/hsg/new_standard/documents/S2_步1..8.md` | 2026-11-20T15:57–15:58 | 8 |
| C | 无（零改动） | — | 0 |
| — | `alignment/` 下报告与 JSON | 本次 | — |

合计锚点文档写入 **10 篇**（A 2 + B 8 + C 0）。

**同日（2026-11-20）范围外被修改的其它文件均属并发工作线，且 mtime 均早于本次执行起点（约 15:39），不构成本包写入：**

| 路径 | mtime | 归属 |
|---|---|---|
| `test_reports/f37/hsg/h14/f/*` | 14:11–14:17 | H-14f 审阅包（对应 current-note 记录的 `ses_e0870fb33…`） |
| `.trae/specs/f37-homura-s-gun/note.md` | 14:17:08 | 并发工作线 |
| `.trae/specs/f41-mdlt-acceleration/tasks.md` | 11:23:30 | 并发工作线 |
| `.trae/specs/r17-dtotal-under-300/tasks.md` | 15:34:04 | 并发工作线 |
| `.trae/specs/f38-undo-turn-projection/tasks.md` | 13:10:07 | 并发工作线 |
| `modules/模块0_核适配层/u0_cui_producer.py` | 12:24:07 | 并发工作线 |
| `.eureka/sessions.index.db` | 14:28:29 | 运行态会话索引 |

> 其他同日并发线改动（如 f38-rc-turn-axis / f41 其余四件套 / r17 其余件 / sessions.index.db-wal）见 `_raw/WRITE_AUDIT.txt`；其 mtime 同样早于本次执行起点。

**结论：范围内无越界写入；范围外同日改动与本次包无写入关系。**

---

## 八、闸门包

**本次无闸门包**。三组均在授权写面内完成，无越级闭合、无人类裁决点、无冻结面变更。

---

## 九、边界声明

- 本包为**组级对齐包（group-level alignment package），非全局闭合**。
- 只覆盖 A/B/C 三组 anchor-header 的 `evidence.hash` 对齐（A/B）与语义核查（C）；**不覆盖**正文同步、body_hash 重算、valid_until 刷新、legacy 形态治理、5 个 drift_candidate 的源内修正。
- 未运行 dev / live / 核 / 桥 / UI；未执行通道 B（MDLT）；不构成任何产品红绿结论。
- C 组未修改任何字节（零改动）。

---

## 十、三段交接

- **(1) 工程过程**：读只读输入（validation/hash/mtime/diff/rel）→ 脚本生成 INVENTORY_135.json → 归置 `_raw/` 基线快照 → 写 A/B/C 分组报告与 CHANGES/DRIFT JSON → 聚合 VALIDATION_AFTER.json → 写本总报告。
- **(2) 交接状态**：**已闭合**（组级包范围内）。所有交付物已落盘于 `alignment/`。
- **(3) 最终结果**：A/B/C/ALL validator 全 PASS、block 全 0（A 2→0 / B 8→0 / C 0→0 / ALL 10→0）；A 改 2 字段、B 改 8 字段、C 零改动；残余 8 条已列。**全局闭合：否**。
