# 独立审计生成器 v0（producer 解耦）· 叶报告

- **角色**：`lelouch/Zero` 全面授权支线下的独立审计生成器实现叶（末级执行节点；G0 召回块已逐字加载并向下不适用——本叶未再委派）
- **日期**：2026-11-19
- **写面**：仅 `test_reports/f37/hsg/full_authorization/audit_generator/**`（工具 + 已知残余声明 + 运行产物 + 本报告 + F40 证据目录）
- **未触及**：44 篇 `h14/documents/*.md`、`public/**`、`.eureka/.anchors/**`、`.trae/specs/**` 与 `current-note.md`、模块13 producer/core/extractors、Homura prompt、UI、Cherry；未启 dev/live/核/桥；未跑迁移；未调用 Homura
- **结论性质**：`[事实]` = 本工具当前实际输出（可复算）；`[推断]` = 解释；`[建议]` = 未实现设计。本报告不宣称任何迁移闭合。

---

## 0. 交接

### (1) 工程过程

1. 逐字加载 G0 召回块，按叶角色读 `references/leaf.md`。
2. 读取 `01_homura_contract_audit.md`、`03_anchor_migration_inventory.md`、`04_full_authorization_plan.md`（§八 独立审计生成器规范、§K4/K5/K6、§9.3 墙）、44 篇文档、`state44.json` + `REPORT.md`、`real_snapshot.json`、`oracle_frozen.json`、`h14/a/inventory.json`、`h14/b/classification.json`、`anchor_header.schema.json`。
3. 只读核对 producer/extractor/core 的**规则文本**（`header_declared` 的 block/body_hash/AH-POS、`state_vector` 的 I/V/C/S 词表、`merkle` 的 RFC6962 与叶载荷），**不 import**，按契约文本独立重写。
4. 落地 `audit_generator.py`（stdlib-only）→ `audit` / `red-first` 两模式；经 F40 唯一入口正式执行两 case。
5. 产出 `state44_independent.json` / `diff.json` / `redfirst.json` / `run_log.json` / `adapter_run/**`。

### (2) 交接状态

**未闭合（本叶范围完成，但不构成迁移闭合）**。工具 v0 已可独立产出并双向对照；v2 真值未实现（`UNDECIDABLE`）；1 条 evidence hash 漂移为**源侧阻塞项**；44/44 `asserted_status` 与 2 条生命周期差异仍需人类映射裁定。

### (3) 最终结果

- 独立 44/44 行、计数、Merkle root 与 `state44.json` / producer snapshot / pinned oracle **全部一致**（`verdict=PASS`，双向 0 差异）。
- 重算 root = `sha256:874ec35b…d309a8`，与 producer/oracle 逐字一致。
- 红先证 7/7 通过（1 GREEN + 5 RED + 1 v2 双读探针），原 44 篇 hash 前后不变、临时目录已清理。
- 三条特别核对项**均被独立发现**（44/44、2、1）。

---

## 1. 交付物

| 产物 | 路径 | 字节 | SHA-256 |
|---|---|---:|---|
| 工具 | `audit_generator/audit_generator.py` | 84,709 | `bb15727a91c03d03457762809cab9ee4c28bc21885670f037944f292e5196e7e` |
| 已知残余声明 | `audit_generator/known_residuals.json` | 1,178 | `b1aa59700a9b49c0fefbf36d2b88a7175f48940f6e04eb967993a363e70d0d3a` |
| 独立审计 | `audit_generator/state44_independent.json` | 79,175 | `fc7d20bf15b5dcd40ab0d785a0b53ef8de8072a814b339d5ce8706653b2de5e4` |
| 双向差异 | `audit_generator/diff.json` | 19,255 | `26ad0db8357ca0347e26e7566eed8dc1715db60ccf308ad0cb5c3b81e647c321` |
| 红先证 | `audit_generator/redfirst.json` | 55,926 | `6712d3993a396a3e671197b9cf9bc165db3c1e1a282491919f251a6430055483` |
| 运行日志 | `audit_generator/run_log.json` | 1,320 | `2450adae2ca033b96bb4290ba640b70e31f4d15ed968feaafd95ad4407c0eca0` |
| F40 证据 | `audit_generator/adapter_run/**` | — | `summary.json` = `ad1b3a1d…e40d96de` |

（哈希为本次运行后实测；`generated_at` 每次运行会变，哈希随之变化，不得当永久契约值。）

### 1.1 用法

```text
python test_reports/f37/hsg/full_authorization/audit_generator/audit_generator.py audit
python .../audit_generator.py red-first
python .../audit_generator.py both --schema auto
```

默认输入：`h14/documents`、`h14/b/classification.json`、`h14/a/inventory.json`、`state44.json`、`real_snapshot.json`、`oracle_frozen.json`。
默认输出：工具同目录（**显式拒绝**覆盖 reference `state44.json` / snapshot / oracle）。
退出码：`0 PASS / 1 FAIL / 2 BLOCKED(墙或资源) / 3 UNDECIDABLE`。

---

## 2. 独立性设计（硬约束落实）

| 要求 | 落实 |
|---|---|
| 不 import producer | 单文件 stdlib-only；无 `import real_snapshot` / `build_snapshot` / 任何 `modules/**` |
| 不 import core/extractors | I/V/C/S 词表、Merkle（RFC6962 + 叶载荷）、AH-POS、body_hash 规则均按契约文本**独立重写** |
| 独立解析 header | 自实现 fence 扫描（` ```anchor-header ` / ` ```anchor `）、JSON 解析、整块剔除（含 fence 行） |
| 独立 body_hash | LF 归一 → 删除**全部**声明块 → UTF-8 sha256；44/44 与声明值一致 |
| 独立 root | 按 `(anchor_id, generation)` 排序，叶载荷 `(content_hash, generation, scope, status)`（`content_hash` = 文档字节 sha256）→ RFC6962 |
| 独立 evidence 校验 | 逐条 `ref` 解析到仓库根并重算文件 sha256（184 条全检） |
| 独立关系解析 | v2 `relations[]` 用**自身** claim-id 索引解析 target；不依赖 producer 投影图 |
| 不把 state44 当唯一真值 | 先独立产出行/计数/root，再做**双向** diff（两侧多一条/少一条都报） |
| 不自动覆盖 | 输出路径与 reference 同路径时直接拒绝；oracle 不 re-pin |

### 2.1 已知残余声明（必须显式）

`known_residuals.json` 登记 **1 条**源侧漂移：`f31-architecture-audit.md → .trae/specs/f31-architecture-audit/note.md`（声明 `4c58…`，当前 `62c3…`），来源 = 03 报告 K6 / 04 §K6。

语义边界（防止被误读成「洗绿」）：

- 该条目**只用于区分「已登记的源侧漂移」与「新出现的篡改」**；`diff.json` 同时输出 `evidence_stale_allowlisted` 与 `evidence_stale_not_allowlisted`，并在报告中把它列为**迁移阻塞项**，不是验收。
- 任何**新增** stale（红先证 case `red-evidence-hash`）都不在 allowlist → 直接 `FAIL`，已实证（§5）。

---

## 3. 独立结果（`verdict=PASS`）

`[事实]` 44 文档 / 44 claims / 44 `anchor-header/v1` / 每文档 1 claim / `relations` 0 / `supersedes=self` 44。

| 指标 | 独立值 | `state44.json` | producer snapshot | pinned oracle |
|---|---|---|---|---|
| documents / claims | 44 / 44 | 44 / 44 | 44 / 44 | 44 / 44 |
| position_ok | 44 | 44 | 44 | 44 |
| claim_type | closure 30 / evidence 14 | 同 | 同 | 同 |
| status | closed 32 / declared 11 / unverified 1 | 同 | 同 | 同 |
| asserted_status | 已闭合 32 / pending 11 / unverified 1 | 同 | — | — |
| family | state 36 / craft 5 / structural 3 | — | 同 | 同 |
| authority | human 35 / gn004 8 / none 1 | — | 同 | 同 |
| state_counts | I 43/1；V valid 32 / suspect 12；C complete 44；S settled 32 / open 11 / unknown 1 | 同 | 同 | 同 |
| folder_state | `I=intact, V=suspect(1), C=complete, S=open(1)` | 同 | 同 | 同 |
| evidence | 184 检查 / 183 通过 / **1 stale** | — | — | — |
| Merkle root | `sha256:874ec35b…d309a8` | — | **逐字一致** | **逐字一致** |

逐文档行字段（每个 44 行均具备）：`document_bytes_sha256 / body_hash（recomputed）/ declared_body_hash / generation / status / asserted_status / authority(kind,actor) / authority_kind / claim_type / family / relations[] / relation_count / evidence_count / evidence_hashes_valid / evidence_checked / evidence_ok / evidence_stale[] / state_vector / position_ok / carrier / violations`。

`[事实]` `all_body_hash_stable = 44/44`；`i6_violations = []`（无重复 `(scope,subject,claim_type)`）。

---

## 4. 双向对照（`diff.json`）

| 检查 | 结果 |
|---|---|
| 行集合：independent 有 / reference 无 | **0** |
| 行集合：reference 有 / independent 无 | **0** |
| 逐字段不一致（14 字段 + 4 分量） | **0** |
| 计数不一致（files/status/asserted/state_counts/folder_state） | **0** |
| 状态分量 `(n)` 注记差异 | **0**（本叶逐叶渲染与 `state44` 完全同形） |
| producer snapshot 交叉（counts/state/state_counts/**root**） | `match=true` |
| pinned oracle 交叉（root + 关键计数） | `match=true` |
| 结构性违规（v1 出现 relations、多 claim、非 header carrier、位置错、schema 不支持） | **0** |
| `verdict` | **PASS**；`fatal_reasons=[]`；`undecidable_reasons=[]`；`warnings=[]` |

对照对象性质已分栏标注：`state44` = 独立审计产物（本次的被对照面）；`real_snapshot` = **producer 快照（非独立 oracle，仅交叉）**；`oracle_frozen` = **由 state44 派生的 pin（非独立）**。root 三方同值才是强证据。

---

## 5. 红先证（`redfirst.json`，两跑制）

| case | 注入 | 期望 | 实测 verdict | 关键判据（实测） | 结论 |
|---|---|---|---|---|---|
| `green-baseline` | 无 | PASS | PASS | body_hash 44/44 稳定；stale=1 且 not-allowlisted=0；44/44 asserted 差、2 canonical 差；root==producer | ✅ |
| `red-body-hash-declared` | 篡改声明 `body_hash` | FAIL | FAIL | `body_hash_mismatch_files=[converge-s3a-runtime.md]`、违规码 `body_hash_mismatch` | ✅ |
| `red-body-byte-tamper` | 正文追加一行（改一字节） | FAIL | FAIL | 该行 `body_hash_stable / document_bytes_sha256 / recomputed_body_hash` 三项不一致 | ✅ |
| `red-evidence-hash` | 篡改 1 条 evidence hash | FAIL | FAIL | stale 总数 1→2，not-allowlisted 0→1 | ✅ |
| `red-status` | `closed → declared` | FAIL | FAIL | 该行 `status / state_vector.S / document_bytes_sha256` + H-14a canonical 差异 2→3 | ✅ |
| `red-relations-on-v1` | 向 v1 claim 注入 `relations[]` | FAIL | FAIL | 违规码 `relations_on_v1`，定位到 `f12-anchor-system.md` | ✅ |
| `v2-dualread-not-truth` | 改 `anchor-header/v2` + 1 条 relation（`--schema auto`） | UNDECIDABLE | UNDECIDABLE | relation_count=1（双读成功）+ `v2_semantics_not_implemented` | ✅ |

两跑制结论：`red_all_failed_as_expected=true`、`green_passed=true` → 判据**非恒真**。

安全与清理：`originals_unchanged=true`（44 篇 manifest 前后一致）；所有注入只落在 `%TEMP%` 副本；`cleanup.removed=true`（finally rmtree）。

---

## 6. 特别核对：独立审计能否发现这三项？

| # | 目标事实 | 独立审计结果 | 能否发现 | 机制 |
|---|---|---|---|---|
| 1 | 44/44 `asserted_status` 与 H-14a raw source 不一致 | `asserted_status_mismatch_count = 44` | **能** | header `asserted_status` vs `h14a/inventory.json.status_raw.value` |
| 2 | 2 个 lifecycle 差异 | `lifecycle_canonical_mismatch_count = 2`（`f37-homura-s-gun`: bucket `open` vs header `closed`；`popper-sword`: `partial` vs `closed`） | **能** | 源码 bucket → 规范化映射后比对；映射表随 `diff.json` 全量输出，未登记的 bucket 记 `unknown_buckets` 而非猜测 |
| 3 | 1 个 stale evidence hash | `evidence_total=184 / ok=183 / stale=1`（`f31-architecture-audit.md → .trae/specs/f31-architecture-audit/note.md`，声明 `4c58…`，实测 `62c3…`） | **能** | 逐条 `ref` 读文件重算 sha256 |

必须同时说清的两点（防误读）：

1. **第 1 / 2 项不是纯 header 内可判定事实**：它们需要 H-14a `inventory.json` 作为**第二输入**。本工具默认读取它并在 `diff.json.h14a_crosscheck` 全量落名单；缺该输入时该块为 `null` 并进 `warnings`（**不写成 PASS**）。因此这两项是「独立审计 + 独立源对照」的联合结论，不是「单看 header 就能知道」。
2. **第 2 项的「2」是规范化后的差异**：原始 bucket 直接比对是 **17 条**（`open` 10 / `partial` 2 / `terminal-dispatch` 3 / `not-started` 1 等可由映射解释）。其中只有 2 条无法用 `bucket→lifecycle` 映射解释。映射是**显式表**，不是静默归一；是否接受该映射仍属人类裁定（04 §K4/M5）。

同样不得误读：**发现这 3 项 ≠ 迁移完成**。三项中第 1、2 项仍是 B0/B1 的关闭前阻塞，第 3 项是源侧漂移，均需 owner / 人类裁定后才能进入迁移。

---

## 7. 墙 / 资源 / 清理（代码级）

工具自身（无子进程、无可见窗）：

- 整轮 `≤120s`（`Wall.progress` 每步校验）、单步 `≤30s`（`close_step`）、stall `30s`（心跳间隔）；
- 进程 RSS `≤1024MB`（psapi `GetProcessMemoryInfo`）、系统 avail `≥6144MB`（`GlobalMemoryStatusEx`），命中即 `BLOCKED`（exit 2），不写空/False；
- 心跳写 `TEST_WALL_PROGRESS_FILE`（`PROGRESS {...}`）；
- `finally` 清理 red-first 临时目录并记录 `cleanup`。

本次实测：

| case | 状态 | wall | exit | child RSS max | avail min | orphans |
|---|---|---:|---:|---:|---:|---|
| `audit` | PASS | 0.531s | 0 | 12.1MB | 12,190MB | 0 |
| `red-first` | PASS | 1.551s | 0 | 38.2MB | 12,167MB | 0 |

正式执行入口：`test_reports/_harness/test_entry_adapter.py`（唯一入口），`run_id=20261119T021712Z_22040`，`counts={PASS:2}`，整轮 2.095s，`whole_timeout=120s`（不触发审批门）。证据：`adapter_run/{audit,red-first}/` 九件套 + `adapter_run/summary.json` + `adapter_run/adapter.log`。

---

## 8. 本叶不做什么 / 残余与限制

1. **不实现 v2 真值**：`--schema auto` 只做双读；出现 v2 文档时整体判 `UNDECIDABLE(v2_semantics_not_implemented)`，不伪造关系/根/状态。
2. **不改 44 篇、不迁移、不写 public/.anchors/oracle**；oracle 不自动 re-pin。
3. **不判语义真假**：`asserted_status` 只是自我声明；本工具只做结构与一致性审计，不做「声明是否成立」的语义裁决。
4. **不替代人类映射裁定**：K4（44/44 vs raw）与 K5（2 条 lifecycle）的最终口径仍需人类 [V]；映射表当前仅为可复算的显式假设。
5. **root 复算依赖当前 producer 口径**（`content_hash = 文档字节 sha256`，`claim={}`）——若 producer 未来改口径，本工具需同步，且此改动属契约级变更。
6. **H-14a cross-check 依赖 inventory 快照**；inventory 与当前 `.trae/specs` 的 48/59 目录差（03 §B2b）不在本叶范围。
7. **`supersedes=self` 无 op 性未判**（44/44 自指）：本工具原样记录，不把它写成关系。
8. **未做视角/UI 投影**：本工具不做 views/clusters/push，不声称覆盖 UI 观测面。

---

## 9. 结论：能否作为迁移前的第二证据源？

**能，但有明确边界。**

- 可作第二证据源的部分（已实证）：v1 文档字节、`body_hash`、`generation/status/asserted_status/claim_type/authority/family`、逐叶 `I/V/C/S`、计数、Merkle root、184 条 evidence hash、结构位置、v1 关系禁令、H-14a 交叉（44/2/1 三项均被发现）。
- 不能单独作数的部分：v2 关系真值（`UNDECIDABLE`）、`asserted_status` 与 lifecycle 的**语义映射裁定**（需人类 [V]）、stale evidence 的源侧修复（需 owner）。
- 迁移前最低门槛建议：`audit` PASS + `red-first` 7/7 + 1 条 stale 由 owner 解决或人类显式接受 + K4/K5 映射经人类 [V] + 由 Homura 正式化写入；之后用本工具在 **before/** 与 **after/** 各跑一次并逐条对齐（04 §8.5）。在这些条件未满足前，**不得**把本报告当作迁移完成或闭合证据。
