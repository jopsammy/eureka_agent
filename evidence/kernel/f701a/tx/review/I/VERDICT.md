# F701-a TX · 独立复核叶 I · VERDICT（G-5 修复复核 + `-02` 可用性）

- 角色：独立复核叶 I（fresh；只读对方材料 / 产品 / `public/`），拉起方：F701-a TX 主线
- 日期：2026-11-16
- 纪律：G0-zero-mask-meta-discipline-ritual（leaf，逐节点召回）+ popper-sword 骨架 + popper-sword-coding（消融 / 失败关闭 / 红先证 / 器械自检）
- 写面：仅 `test_reports/f701a/tx/review/I/**`；**未改**草案 / 包 / `public/` / 产品 / `.anchors` / `current-note`
- 治理：**未 `governance_submit`**；仅用 `governance_query` 只读反查（`-02` / `-01`）
- 边界声明：**未宣称** V2 已批准 / 契约冻结 / TX 或 F701-a 闭合；**未起** dev / 核 / 桥
- 入口：一切闭合证据经 `test_reports/_harness/test_entry_adapter.py` 运行（直跑命令仅作开发迭代，不采信）

## 结论（先行）

| 段 | 结论 | 三值 |
|---|---|---|
| I1 复跑 | 契约套件 **RED 17/17 + GREEN 22/22**（SC-3: schemas=7 / examples=11 / invalid=33 / oracle_pairs=25）；G-5 recheck **25/25 PASS**（contract_baseline 25/25 PASS）；`verify_package` **14/14** | 已闭合 |
| I2 布局/承重 | 四布局全通（扁平 / 子目录 / 显式 / env），优先级与文档一致（显式 > env > 同目录 > `./schema`）；**两消融均失败关闭**；**R-4 修复经消融证明承重** | 已闭合 |
| I3 包一致性 | 10/10 sha256+size **MATCH**（自算）；10+2 与 append 目标正确；族 CHANGELOG 含 E-9；root entry 含 `-02`/17/22/11/33/回滚；validator 双份**同字节**（`bc074033…30a9`）；pyi 三判据成立 | 已闭合 |
| I4 文档漂移 | 19 处 token 命中，**17 处合法**（负向 needle / 历史 / 比较句）；**3 处真残留**（1 处现行文档陈旧计数、1 处陈旧生成物、1 处脚本仍以 `-01` 作 submission 断言）。**非语义、非阻断落盘** | 未闭合（残余 3） |
| I5 边界 | `public/schema/terminal` 不存在；pyi `@version 2.0.0`；本批**未见提交**；`-02 content_hash` 与给定值**一致**（治理侧同值）；`-01` 未改写（治理侧哈希/版本/时间与声明一致）；**`-02` 可用性结论成立**（payload 语义字段未被 G-5 触及） | 已闭合 |

**未达成任何闭合声明**：本文件只复核 G-5 修复与 `-02` 可用性，不构成 V2 批准、契约冻结或 TX/F701-a 闭合。

---

## 0. 口径与器械自检

- 器械自检（观测动作发生性）在每个自建探针内显式断言并记录：
  - 探针 I2 `SC-1` 三份夹具在位、`SC-2` 扁平副本 = 包内 `terminal/*`（10/10，validator 同字节）、`SC-3` 同目录下 null 接受 ≠ 空串拒绝（拒绝路径非空转）。
  - 探针 I3/I4 全部为**自算** sha256 / 集合比对，不复用 `verify_package.py` 的判定。
- 红先证（判据非恒真）：
  - `A1`（null 接受）与 `A2`（空串拒绝）结论相异 ⇒ 接受判据非恒真；
  - `E1`（env 指向 sabotage 目录 → **必须拒**）与 `E2`（显式 good + env sabotage → **必须接受**）同时成立 ⇒ 优先级判据有区分力；
  - `F1`（删 marker → 非零退出 + `schema not found`）对照 `A1`（同目录有 marker → rc=0）⇒ 失败关闭判据有区分力；
  - `H1`（旧语义 validator + 扁平 → 失败）对照 `A1`（新 validator + 同一扁平目录 → 通过）⇒ 「修复承重」判据有区分力。
- **探针自身缺陷记录（D-T1/D-T2，已修正并重跑）**：`TX1-REVIEW-I-04` 首跑 F1 判红，经查为探针取 `stderr[:600]` 截断导致 `schema not found` 落在截断之外（**器械假红**，非产品缺陷）；修正为读取完整 stderr 后 `TX1-REVIEW-I-04R2` 全绿（20/20）。两次证据均保留，未删除。
- **preflight BLOCKED 记录（未 spawn）**：首跑 `TX1-REVIEW-I-01` 使用 `whole=300s` 未带审批 → 适配器 `BLOCKED(approval_required)`、exit 2、`wall_actual=0`；改用 `120/120` 后 `TX1-REVIEW-I-01R` PASS。证据保留。
- 资源：全程 `avail ≥ 6144MB`（起始 13.6GB）；单案墙 120s（实测 ≤4.7s）；探针内代码级墙 = 单步 30s + 整案 110s；`finally` 清理 temp。

---

## 1. I1 复跑（F40 唯一入口）

| 项 | 命令（经适配器） | 实测 |
|---|---|---|
| 契约套件 `TX1-REVIEW-I-01R` | `--script contract/tests/tx1_contract_redgreen.py` | **PASS**；RED 17/17、GREEN 22/22、`non_tautological=true`；SC-1/2/3 全 true；SC-3 = `schemas 7 / examples 11 / invalid 33 / invalid_expected 33 / c1 3 / v2 4 / oracle_pairs 25` |
| G-5 recheck `TX1-REVIEW-I-02R` | `--script V2_LANDING_PACKAGE/v2_landing_check.py --json-out <review/I>` | **PASS**；total 25 / failed 0；`contract_baseline = {total 25, failed 0, PASS}` |
| 包自检 `TX1-REVIEW-I-03R` | `--script V2_LANDING_PACKAGE/verify_package.py --out <review/I>` | **PASS**；mode=package，total 14 / failed 0 |

**独立复现证据一致性**：我方 `assertions.json` sha256 = `16070416a04723ff…`，与对方 `TX1-E9-01` / `TX1-E9-02` 的 `assertions.json` **完全相同**（三方同值）⇒ 对方 17/22 证据可逐字节复现。
证据：`review/I/evidence/TX1-REVIEW-I-01R/**`、`review/I/evidence/G5PKG2/**`、`review/I/evidence/I02/G5_RECHECK_reviewI.json`、`I03/verify_package_reviewI.json`。

---

## 2. I2 布局与承重（自建探针 `review/I/probe_i.py`，case `TX1-REVIEW-I-04R2`，20/20 PASS）

| 布局 | 观测 | 结果 |
|---|---|---|
| 扁平（`terminal/*` 复制到 temp，schema+validator 同目录） | null → `rc=0 ok=true`；空串 → `rc=1 ok=false`；`schema_dir` = temp 扁平目录 | ✅ |
| 子目录（`contract/` + `contract/schema/`） | null → `rc=0`；空串 → `rc=1`；`schema_dir` = `contract/schema` | ✅ |
| 显式 `--schema-dir` | `rc=0 ok=true`，`schema_dir` = 显式目录 | ✅ |
| env `EUREKA_TERMINAL_SCHEMA_DIR` | `rc=0 ok=true`，`schema_dir` = env 目录 | ✅ |
| 扁平 vs 子目录一致性 | 同一 payload 同结论（null 同接受、空串同拒绝） | ✅ |

**优先级（行为区分，非只看回显）**：文档声明 `显式 > env > 同目录 > ./schema` —— **实测一致**。
- `E1` env 指向 sabotage 目录 → **拒绝**（证明 env 生效）；`E2` 显式 good + env sabotage → **接受**（证明显式优先）。
- `E3` 扁平 good + `./schema` sabotage → **接受**（证明扁平优先于 `./schema`）。
- `E4` 扁平删 marker + `./schema` good → **回落 `./schema` 并接受**。

**消融 a（必红）**：temp 扁平目录删 `terminal_event.schema.json` → `rc=1`、无 stdout、`FileNotFoundError: schema not found: …\terminal_event.schema.json (schema_dir=…)` ⇒ **显式失败关闭，无静默放过**（probe_i.py: `F1/F2`）。

**消融 b（重复 `$id`）**：把 `terminal_view.schema.json` 的 `$id` 改为 `terminal-event` 的 `$id`：
- 加载期**未显式报错**（`with_resource` 静默覆盖），`--kind event` 仍 `rc=0`；
- 但消费 `$ref` 的 `--kind state` **显式失败**：`referencing.exceptions.Unresolvable: urn:eureka:terminal:terminal-view:1.0.0`。
- 判定：**不是静默误解析**（最坏分支为显式失败），但「重复 `$id` 在加载期不可见」是残余（§6 R-3）。

**承重（修复真修）消融**：把 validator 的 `resolve_schema_dir` 换回 pre-G-5 语义（`return HERE/'schema'`，依据 precheck `D-T5-1` 记录的旧行为重建替身）：
- 同一扁平目录：新 validator `rc=0` / 旧语义 `rc=1`（`schema not found: …\schema\termination_request.schema.json`）⇒ **R-4 修复承重**；
- 旧语义 + `./schema` 子目录：`rc=0` ⇒ 旧版只支持子目录，正是 R-4 缺口。
（替身为重建件，非原件；原件不可得 —— 该点已在 note 标注，不冒充字节级还原。）

---

## 3. I3 包一致性（自建重算 `review/I/i3_i4_check.py`，case `TX1-REVIEW-I-05`）

1. **10 文件 sha256 + size 逐条 MATCH**（自算，10/10；无多想/少想文件）。`file_count_new=10`、`append_count=2`。
2. **append 两条目标正确**：`public/interface_stub/U0_kernel_adapter.pyi`（2.0.0→2.1.0 MINOR）+ `public/schema/CHANGELOG.md`；三源文件（pyi 提案 / 附录 / root entry）均存在。
3. **族 CHANGELOG 草案**存在且含 `E-9`（3 处）；**root entry** 含 `-02`、`17/22`、`11/11`、`33/33`、回滚（删 10 文件 + 还原 pyi + 撤销本条）。
4. **validator 双份同字节**：包内 `terminal/validate_contract.py` == `contract/validate_contract.py` = `bc074033a320a065…30a9`（11163 B）⇒ 无「改了草案没同步包」的漂移。7 份 schema 与 `contract/schema/*` 亦逐字节相同；`terminal_error_codes.json` == `contract/error_codes.json`。
5. **pyi**：`§一` 无 `Literal["fail_closed","best_effort"]`（仅 `Literal["fail_closed"]`）；两因果字段均 `Required[Optional[str]]`；`append/PYI_APPENDIX.md` 明写「§五 优先于 §一/§二」+「仅在文件末尾追加 / 零删除零改写」，并把 `# @version` 单行改动**显式披露为「唯一非追加改动」**（不隐瞒）。
6. **与 precheck 基线对照（独立第三源）**：`v2_landing_precheck_20261116/sha256_manifest.json` 记录 pre-G-5 状态 —— 7 schema / `error_codes.json` 当前哈希与其**逐条一致**，仅 `validate_contract.py` 由 `95db8a9c…`(9072 B) 变为 `bc074033…`(11163 B) ⇒ G-5 只改脚本，未改 schema。

---

## 4. I4 文档漂移扫描（`contract/**` + `V2_LANDING_PACKAGE/**`）

token 命中 19 处；按「是否作为现行口径使用」分类：

**合法（17 处，不阻断）**
- `V2_LANDING_PACKAGE/v2_landing_check.py:120` 与 `V2_LANDING_PACKAGE/G5_RECHECK.json:123` —— 同一项 `README not stale (14/21 absent)`：`RED 14`/`14/21` 是**负向 needle**（检查 README 不含旧值），非陈旧声明。
- `contract/CHANGELOG_entry_proposal.md:10` —— 显式标注 **SUPERSEDED**（`-01` 时代旧稿，含 10 示例/32 非法/RED 11/GREEN 21，供追溯），并指定现行正本 = `V2_LANDING_PACKAGE/root_changelog_entry.md`。
- `contract/V2_CORRECTION_PACKAGE.md:48`（描述「撤销 E-9 即回落到 14/21」）、`:64`（「原 14/21 + 新增 R15/R16/R17 + G22 = 17/22」）—— 比较句/历史差分，非现行口径。
- `contract/review/B/**`（`VERDICT.md`、`schema_holes.md`、`holes_check.py`、`evidence/*_summary.json`，共 9 处「10 示例」）—— 特定时点的历史审计记录，事后不改写。
- `-01` 出现处（`S0601_PACKAGE.md:4` 前序、`V2_CORRECTION_PACKAGE.md:3/34` 关系、`V2_SUBMIT_PAYLOAD_DRAFT_02.json:27` `previous_submission_id`、`GOVERNANCE_SUBMIT_ATTEMPT.md:10-11` 历史尝试）—— 均为关系/历史说明。

**真残留（3 条，逐条 file:line）**
1. `contract/V2_PACKAGE.md:105` —— 现行概览表写 **「32 非法 fixture 全拒绝」**，当前为 **33**（套件 SC-3 实测 `invalid=33/33`；precheck REPORT 亦记 33）。**文档陈旧计数**（该表早于 E-9 追加的第 33 个反例）。
2. `contract/V2_LANDING_CHECK.json`（UTF-16 BOM，mtime `2026-11-15 17:58`，早于 G-5 修复 `08:29–08:32`）—— 存留的**陈旧生成物**：其 `check` 名为 `contract two-run evidence (14 RED / 21 GREEN)`、detail 为 14/14 + 21/21；与现行 `contract/v2_landing_check.py:54-56` 的 `TX1-E9-01 → 17/22` 断言**不一致**。（该文件被 `-02` 本地草稿 `evidence_refs` 引用；治理侧提交 payload **不含** `evidence_refs`，故不影响已提交内容。）
3. `contract/v2_landing_check.py:48` —— `add('S0601 package exists with submission_id', 'f701a-v2-terminal-20261115-01' in …)`：基线检查项**仍以 `-01` 作 submission 断言**（靠 `S0601_PACKAGE.md:4` 的「前序」提及而恒真）。**该项不能检出 S0601 回退到 `-01`**；`-02` 在位性目前只由包内 `v2_landing_check.py` 的 `S0601 uses -02` 项覆盖（后者实测 PASS）。

**S0601 ↔ MANIFEST 逐项对齐（I4.2）**：`§一` 10 行名字集合 == MANIFEST 10 targets（双向差集空）；版本全 `1.0.0`（10 行）；`§一B` 两条 append 与 `10 + 2` 声明在位；`§四` 回滚 = 删 10（与 files 同集）+ 还原 pyi + 撤销根条目 —— **逐项对齐**。

**判定**：3 条残留均为**文档/证据卫生**问题，**不改 payload 语义、不改落盘文件字节**⇒ **不阻断落盘**；但第 2 条应与 `-02` 证据链解耦或刷新后再生效（见 §6 R-1）。

---

## 5. I5 边界

| 项 | 实测 | 判定 |
|---|---|---|
| `public/schema/terminal` | glob `public/schema/terminal/**` → **0 命中** | ✅ 零写入 |
| `public/interface_stub/U0_kernel_adapter.pyi` | `# @version 2.0.0`（read/grep，public 写面 bash 被 deny，未绕过） | ✅ 未改 |
| 本批是否提交治理 | payload 草稿 `status="draft"` / `submitted=false`；`GOVERNANCE_SUBMIT_ATTEMPT.md` 仅记录 `-01` 的**只读探针** `BLOCKED(governance_unreachable)`；治理侧 `-02` `updated_at=2026-11-16T00:04:39+08:00`、`version=2`，**早于** G-5 修复物 mtime（08:29–08:32）⇒ 修复批**未重提** | ✅ 未提交 |
| `-02 content_hash` | 治理侧 = MANIFEST = S0601 = root entry = 族 CHANGELOG = 给定值 `7546951777ca0a18d5c2992a5ced869f1673bdff34917a3897a563330e406c26`（docs 内为同前缀截断 `75469517…`），**无冲突哈希** | ✅ 一致 |
| `-01` 未改写 | 治理侧 `-01` = `8692cd9738903cda61fd2530d19d3ae1663863b460c5f086c4bca21e6fde2dbd`、`version=2`、`updated_at=2026-11-15T17:51:21+08:00`、`awaiting_human`；与 `S0601_PACKAGE.md:4`（`8692cd97…2dbd`，未改动未重提）、`V2_CORRECTION_PACKAGE.md:3`、precheck `previous_submission.content_hash_full` **三处声明一致** ⇒ 与叶 H 的「`-01` 全量哈希不可判定」相比，本叶经 `governance_query` **已可判定** | ✅ 未改 |

### 5.3 `-02` 可用性结论复核（是否真不需要 `-03`）

对照 `V2_SUBMIT_PAYLOAD_DRAFT_02.json` 的 `what`/`why`/`contract` 与 G-5 实际修复面：

| payload 字段 | 内容要点 | G-5 是否触及 | 判断 |
|---|---|---|---|
| `what` | 「E-9 修正（**1/7 schema**）：`terminal_event.causation_id/correlation_id` → `["string","null"]`，保留 `minLength:1` 与 `required`；pyi 同步 `Required[Optional[str]]`；不改其他字段语义」 | **否**：schema 7 份逐字节未变（I3.6 与 precheck 对照）；E-9 语义未动 | 一致 |
| `why` | 因果可空理由（不编造 id / 对齐核 J3 / 不动 D5） | 否 | 一致 |
| `contract.semver` | `1.0.0`（未发布草案内修正） | 否 | 一致 |
| `contract.impact` | 下游（TX-2/3、BP 透传、INT 对账、`-01` 不受影响） | 否 | 一致 |
| `contract.changelog` | 仅 E-9 项 | 否 | 一致 |
| 其它 | **payload 不含 validator 哈希、不含文件数/目录范围声明** | G-5 的 `validate_contract.py` 哈希变化（`95db8a9c→bc074033`）**只记在 MANIFEST / `g5_assessment`，不被 payload 引用** | 一致 |

**判定：`-02` 可用、不出 `-03` 成立**（在 payload 语义字段层面）。G-5 修复 = 脚本能力（布局解析）+ 落盘材料文档 + 族 CHANGELOG 补齐 + pyi 提案对齐 D2，**均不改变 `-02` 的 `what/why/contract` 语义与范围**。
**附带条件**（不推翻结论）：
- 本地草稿 ≠ 治理侧提交字节（本地多出 `evidence_refs`/`notes`/`g5_assessment` 等键、`target` 文案不同）；`S0601_PACKAGE.md §六` 已披露「本地 payload 草稿不是提交内容字节副本，6 字段差异」⇒ **授权以治理侧 `content_hash` 为准**，做法正确。
- 本地草稿 `evidence_refs` 引用的 `contract/V2_LANDING_CHECK.json` 为陈旧物（§4-2）⇒ 建议刷新或移除该引用（R-1），但**不影响** `-02` 语义与授权标识。

---

## 6. 残余（逐条，含归类）

| # | 残余 | 证据 | 类别 | 影响 |
|---|---|---|---|---|
| R-1 | `-02` 本地草稿 `evidence_refs` 指向**陈旧生成物** `contract/V2_LANDING_CHECK.json`（14/21，pre-E-9/pre-G-5；UTF-16） | `V2_SUBMIT_PAYLOAD_DRAFT_02.json:23`；该文件 mtime `11-15 17:58`、check 名 `14 RED / 21 GREEN` vs `contract/v2_landing_check.py:54-56` 现行 17/22 | D-T5（stale/契约漂移） | 证据链自相矛盾，**不影响**治理侧 payload（其无 `evidence_refs`） |
| R-2 | `contract/V2_PACKAGE.md:105` 现行概览仍写「32 非法」 | 实测 33（`INVALID` 33 / precheck 32→33） | 文档陈旧计数 | 低；易误导复核者 |
| R-3 | 重复 `$id` 在**加载期静默覆盖**，仅在消费 `$ref` 时显式失败 | `probe_i.py` `G1/G2`：event `rc=0` / state `rc=1 Unresolvable` | 设计缺口（非本批修复面） | 低；建议 `_load` 加 `$id` 唯一性断言（不属 G-5 范围） |
| R-4 | `contract/v2_landing_check.py:48` 仍以 `-01` 作「S0601 submission_id」断言（靠前序提及恒真） | 该行原文；`I4.1` 检查 BAD | D-T1/D-T5（判据区分力不足） | 低；`-02` 在位性由包内检查覆盖（PASS） |
| R-5 | env `EUREKA_TERMINAL_SCHEMA_DIR` 优先于同目录；陈旧 env 会**静默换用旧 schema** | `E1`（env sabotage → 拒） | 设计事实（文档已声明优先级） | 中低；缓解 = 输出回显 `schema_dir`（已在 stdout），建议 CI 断言 `schema_dir` |

**不阻断落盘的判定**：R-1/R-2/R-4 皆不改变 `public/` 落盘字节与 `-02` 语义；R-3/R-5 为既存设计事实，非 G-5 引入。**建议落盘前**刷新 R-1/R-2、修 R-4（改断言 `-02`）。

---

## 7. 三值总表与最高风险

- I1 已闭合 · I2 已闭合 · I3 已闭合 · **I4 未闭合（残余 3，非阻断）** · I5 已闭合
- G-5 四项修复：R-4 扁平布局 **已修且承重（消融证）**；S0601 陈旧 **已修且与 MANIFEST 逐项对齐**；族 CHANGELOG **已补且含 E-9**；pyi `best_effort` 冲突 **已消（§一 单值，附录声明 §五 覆盖）**；未发现「改一处坏一处」（schema 字节未变、validator 双份同字节、套件 17/22 三方同 sha）。
- **最高风险一条**：`-02` 的本地证据链含**陈旧生成物** `contract/V2_LANDING_CHECK.json`（14/21，pre-E-9）且被草稿 `evidence_refs` 引用 —— 复核者若顺引用取证会读到与现行 17/22、33 非法相矛盾的数字；虽不影响治理侧 payload 语义，但会削弱「G-5 修复后证据齐备」的可信度。**建议落盘前刷新或删除该引用**。

## 8. 复算命令（均可直接复制）

```text
# I1 契约套件（F40）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/tx/contract/tests/tx1_contract_redgreen.py --script-arg --out --script-arg test_reports/f701a/tx/review/I/evidence/TX1-REVIEW-I-01R/TX1-REVIEW-I-01R --case-id TX1-REVIEW-I-01R --evidence-dir test_reports/f701a/tx/review/I/evidence/TX1-REVIEW-I-01R --case-timeout-s 120 --whole-timeout-s 120

# I1 G-5 recheck + 包自检（F40，并行 2）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/tx/V2_LANDING_PACKAGE/v2_landing_check.py --script-arg --json-out --script-arg test_reports/f701a/tx/review/I/evidence/I02/G5_RECHECK_reviewI.json --script test_reports/f701a/tx/V2_LANDING_PACKAGE/verify_package.py --script-arg --out --script-arg test_reports/f701a/tx/review/I/evidence/I03/verify_package_reviewI.json --case-id TX1-REVIEW-I-02R --case-id TX1-REVIEW-I-03R --evidence-dir test_reports/f701a/tx/review/I/evidence/G5PKG2 --case-timeout-s 120 --whole-timeout-s 120 --parallel 2

# I2 布局/承重/失败关闭
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/tx/review/I/probe_i.py --script-arg --out --script-arg test_reports/f701a/tx/review/I/evidence/I04R2 --case-id TX1-REVIEW-I-04R2 --evidence-dir test_reports/f701a/tx/review/I/evidence/I04RUN3 --case-timeout-s 120 --whole-timeout-s 120

# I3/I4 独立重算
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/tx/review/I/i3_i4_check.py --script-arg --out --script-arg test_reports/f701a/tx/review/I/evidence/I05 --case-id TX1-REVIEW-I-05 --evidence-dir test_reports/f701a/tx/review/I/evidence/I05RUN --case-timeout-s 120 --whole-timeout-s 120
```

## 9. 证据索引

- 契约套件：`review/I/evidence/TX1-REVIEW-I-01R/**`（`red_green.json` / `assertions.json` / 九件套）
- G-5 / 包自检：`review/I/evidence/G5PKG2/**`、`review/I/evidence/I02/G5_RECHECK_reviewI.json`、`review/I/evidence/I03/verify_package_reviewI.json`
- 布局与承重探针：`review/I/probe_i.py`、`review/I/evidence/I04R2/probe_i.json`（20/20）、`review/I/evidence/I04RUN3/**`；首跑（器械假红）留证：`review/I/evidence/I04/probe_i.json`、`I04RUN/**`、`I04R/probe_i.json`
- I3/I4 重算：`review/I/i3_i4_check.py`、`review/I/evidence/I05/i3_i4.json`（17 项：16 绿 + **1 红 = R-4**；该 case 在适配器侧如实落 **FAIL** —— 红来自残留 R-4 的检出，**不是产品红**，亦不掩盖）、`I05RUN/**`
- 治理只读反查：`governance_query(-02)` → `content_hash=75469517…06c26`、`awaiting_human`、`version=2`、`updated_at=2026-11-16T00:04:39+08:00`；`governance_query(-01)` → `8692cd97…2dbd`、`version=2`、`updated_at=2026-11-15T17:51:21+08:00`
