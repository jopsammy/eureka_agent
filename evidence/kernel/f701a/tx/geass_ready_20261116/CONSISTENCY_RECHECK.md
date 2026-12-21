# 一致性复核（MANIFEST / 草案 / 清单 / 验证命令）

- 角色：V2 Geass 落盘就绪包叶（只读）；日期 2026-11-16
- 证据域写面：仅 `test_reports/f701a/tx/geass_ready_20261116/**`
- 口径：所有「通过」均附**方法 + 可复算入口**；器械限制单独登记，**不写成产品红/绿**。
- **public 零写入；未调用 `governance_submit`；未拉起 Geass。**

---

## 一、MANIFEST ↔ 包内文件（逐项：路径 / sha256 / size）

方法：`selfcheck_hash.py`（本目录）读 `MANIFEST.json` → 对每个 `package_path` 重算 sha256 + stat size → 逐项比对；**两跑**并比较 JSON（`hash_recheck_run1.json` / `hash_recheck_run2.json` / `selfcheck_summary.json`）。

| 项 | 结果 |
|---|---|
| `submission_id` | `f701a-v2-terminal-20261115-02` |
| `content_hash`（MANIFEST） | `7546951777ca0a18d5c2992a5ced869f1673bdff34917a3897a563330e406c26`（= 治理侧，见 `GOVERNANCE_STATUS.json`） |
| `file_count_new` / 实际 `files[]` | `10` / `10` ✅ |
| `append_count` / 实际 `append[]` | `2` / `2` ✅ |
| 逐文件 sha256 | **10/10 一致** |
| 逐文件 size | **10/10 一致**（9439 / 16773 / 7008 / 17341 / 8874 / 6469 / 1869 / 4535 / 11163 / 3232） |
| 目标路径 | 10/10 均为 `public/schema/terminal/<file>`（扁平布局；`layout: "flat: public/schema/terminal/<file>"` 一致） |
| 旧名残留 `terminal/error_codes.json` | **无**（`verify_package.py` `no_legacy_error_codes_name` = true） |
| append 源文档存在 | `contract/pyi_diff_proposal.md`（§一/§二/§五）、`V2_LANDING_PACKAGE/append/PYI_APPENDIX.md`、`V2_LANDING_PACKAGE/root_changelog_entry.md` ✅ |
| **mismatch 合计** | **0** |
| 两跑一致性 | `two_run_identical = true`；`mismatch_run1 = 0`、`mismatch_run2 = 0` |

### 1.1 附加交叉核对：包内文件 ↔ `source_draft`

| 项 | 结果 |
|---|---|
| 10 个 `new_file` 的 `source_draft` 逐字节比对 | **10/10 SAME（drift = 0）** |
| 第 8 项改名 | 包内 `terminal/terminal_error_codes.json` ≡ 草案 `contract/error_codes.json`（同 sha `07fc639b…`） |
| 第 10 项自指 | 包内 `terminal/CHANGELOG.md` 的 `source_draft` 指向包内自身（同 sha `6bd73287…`） |

### 1.2 包自检脚本（原样复跑）

| 命令 | 结果 |
|---|---|
| `python test_reports\f701a\tx\V2_LANDING_PACKAGE\verify_package.py` ×2 | 两次均 `{"mode":"package","total":14,"failed":0,"verdict":"PASS"}`（**逐字一致**） |
| `python test_reports\f701a\tx\V2_LANDING_PACKAGE\v2_landing_check.py` | `{"verdict":"PASS","total":25,"failed":0,"contract_baseline":{"total":25,"failed":0,"verdict":"PASS"}}` |
| `G5_RECHECK.json` | `total=25, failed=0, verdict=PASS`（与本轮复跑一致） |

---

## 二、`S0601_CHECKLIST.md` ↔ `-02` payload（逐字段）

基线：治理只读查询返回的 `-02` payload（`submission_id` / `target` / `what` / `why` / `excluded_alternatives` / `contract`）；清单 = `V2_LANDING_PACKAGE/S0601_CHECKLIST.md`。

| 对齐项 | `-02` payload（治理记录） | `S0601_CHECKLIST.md` | 判定 |
|---|---|---|---|
| submission_id | `f701a-v2-terminal-20261115-02` | A 段授权引用 `-02` | ✅ |
| content_hash | `7546951777…06c26` | A 段写 `7546951777…06c26` + 「与 MANIFEST 一致」 | ✅ |
| 授权前置 | 需人类裁决（payload 自述「替换候选」） | A 段：`-02` 须人类批准；须先裁 `-01`/`-02` 关系 | ✅（一致地**未批准**） |
| schema semver | `contract.semver = "1.0.0"` | 7 schema 1.0.0；`-02` 为未发布草案内修正 | ✅ |
| pyi semver | payload **未写** pyi 版本 | 清单/包：`2.0.0 → 2.1.0（MINOR）` | ⚠ **payload 缺字段**（`F-7`），落地以清单/MANIFEST 为准 |
| E-9 语义 | `causation_id`/`correlation_id` → `["string","null"]`；`required` 保留；空串拒 | C 段逐条同义（`type` / `required` / `minLength:1`） | ✅ |
| `on_missing` | payload 未提（属 D2，前件已裁） | C 段：仅 `fail_closed`（schema + pyi §五），无 `best_effort` | ✅（清单覆盖 payload 未含项） |
| 文件范围 | `target` = `terminal_event.schema.json` (+ pyi proposal)；正文「1/7 schema」 | B 段：**10 新 + 2 append** | ⚠ **范围来自 `-01`**（`F-6`）：`-02` 只承载 E-9，整体 10+2 须由「`-02` 替换 `-01`」承接 |
| 回滚 | payload **无 `rollback` 字段** | E 段：删 10 + pyi 还原 + 撤销根 CHANGELOG，数量与 A 段一致 | ⚠ 文档承载回滚（`F-6`），须与 MANIFEST `rollback.delete`（10 项）一致 |
| 验证计数 | payload 未写 | D 段：RED 17/17 + GREEN 22/22、11 合法、33 非法 | ✅（本轮 V1 实测一致） |
| 落盘唯一写者 | 「需 Geass 走 s0601 落盘」 | F 段：只由 Geass 执行 | ✅ |

> **结论**：清单与 `-02` 在 **E-9 语义 / 授权引用 / 计数**上对齐；**范围与 pyi 版本**两项依赖 `-01` 前件与 MANIFEST，清单未显式写出继承关系 —— 属可执行性风险（`F-6`/`F-7`），**不构成 payload 字节分歧**。

### 2.1 `-01` / `-02` 并存事实（治理只读）

| 项 | `-01` | `-02` |
|---|---|---|
| status | `awaiting_human` | `awaiting_human` |
| version | 2 | 2 |
| content_hash | `8692cd97…e2dbd`（全量 `8692cd9738903cda61fd2530d19d3ae1663863b460c5f086c4bca21e6fde2dbd`） | `7546951777…06c26` |
| updated_at | `2026-11-15T17:51:21.443417+08:00` | `2026-11-16T00:04:39.217938+08:00` |
| 范围自述 | `public/schema/terminal/` **7 schema** + pyi 2.0.0→2.1.0 + CHANGELOG + `validate_contract.py` | E-9：`terminal_event` 1/7 + pyi 提案；**「旧 -01 保持不动，本 -02 为替换候选」** |
| 回滚自述 | 「remove **7 files** + revert pyi + revert CHANGELOG entry」 | 无 |

> **双批准即双落盘风险的直接证据**：两条同族 contract 均 `awaiting_human`；`-01` 回滚仅 7 文件，而 MANIFEST 回滚 10 项（另含 `terminal_error_codes.json` / `validate_contract.py` / `terminal/CHANGELOG.md`）。**必须先由人类显式裁定替换/叠加**。

---

## 三、`VALIDATION_COMMANDS.md` 逐条可复制性（与包布局一致性）

方法：核对每个被引用路径是否存在（`pathlib.Path.is_file/is_dir`，证据域内可跑）+ 核对适配器 `argparse` 参数名（`test_entry_adapter.py` L883–L905）+ 用**同参数、输出目录改到本包**实跑 V1（避免写 `contract/evidence/**`，遵守本叶写面）。

| 段 | 命令可复制 | 参数/路径一致性 | 期望值准确性 |
|---|---|---|---|
| §1 契约套件 | ✅ | 2 组 `--script-arg` 交错正确（`--script-arg --out` + `--script-arg <path>`）；`--case-id/--evidence-dir/--case-timeout-s/--whole-timeout-s/--step-timeout-s/--stall-s` 均存在；脚本 `contract/tests/tx1_contract_redgreen.py` 存在；`evidence/TX1-E9-FINAL` 当前不存在但**会被创建**（适配器 `ensure_dir` L1041；脚本 `out.mkdir(parents=True)` L210） | ✅ **实测**：`status=PASS`；`red_green.json` red 17/17 + green 22/22；SC-3 detail `{schemas:7, examples:11, invalid:33, c1:3, v2:4, oracle_pairs:25}`（证据 `runs/TX1-E9-FINAL/**`） |
| §2 落盘后哈希 | ✅（仅落盘后可用） | `verify_package.py --landed --out ...` 参数存在；10 目标路径与 MANIFEST 一致 | ❌ **`total` 期望写 13，实际 12**（`F-1`） |
| §3.1 扁平 null 合法 | ✅（落盘后 `public` 路径才存在） | `--kind event` 属 `SCHEMA_FILES`（`terminal/validate_contract.py` L36–44）；扁平解析 `HERE/terminal_event.schema.json` → `HERE`（L34/L63–64） | ✅（草案目录实测：`ok=true`，`schema_dir=...\\terminal`，rc=0） |
| §3.2 空串必须拒 | ✅ | 同上；fixture 存在 | ⚠ 消息文本不符（`F-2`）：实际 `causation_id: '' should be non-empty`（rc=1），**不含字面 "minLength"** |
| §3.3 显式 `--schema-dir` | ✅ | `--schema-dir` 存在（L247–248）；example 存在 | ✅（实测 `ok=true`, rc=0） |
| §3.4 环境变量 | ✅ | `EUREKA_TERMINAL_SCHEMA_DIR` 与 L33/L60–62 一致 | ✅（实测 `ok=true`, rc=0）；⚠ 环境变量会留在会话（`F-3`） |
| §4 schema meta | ✅（落盘后） | `glob public/schema/terminal/*.schema.json` → 7 个 | ✅ 方法等价实测（草案目录）`meta ok: 7/7` |
| §5 pyi 断言 | ✅ | 文件路径正确 | ⚠ 计数正则偏松（`F-9`）；`@version` 子串判定偏弱（`F-10`） |
| §6 G-5 门 | ✅ | `v2_landing_check.py` 存在 | ✅ 实测 `total=25, failed=0, PASS` |
| §7 顺序建议 | ✅ | 无路径依赖冲突 | — |

> 另：`VALIDATION_COMMANDS §3` 标题写「三种调用方式」，正文列 **4** 段（3.1–3.4）（`F-3`）。

---

## 四、器械自检（观测动作确实发生）

| # | 观测动作 | 自检证据 | 判定 |
|---|---|---|---|
| SC-1 | 哈希重算确实执行 | `hash_recheck_run1.json` 每行含 `manifest_sha256` 与 `recomputed_sha256`；10 行均有值（非空/非 null） | 成立 |
| SC-2 | 两跑一致 | `selfcheck_summary.two_run_identical = true`；`verify_package.py` 两次 stdout 逐字相同 | 成立 |
| SC-3 | grep 扫描确实发生 | `public/schema/CHANGELOG.md` 的 `terminal` 扫描命中 **37** 行（>0）且目标两模式 0 命中 → **「有」判据有效，目标「无」判定可采信** | 成立 |
| SC-4 | public 目录存在性探针 | `read` 返回 `File not found`（明确不存在，不是工具失败） | 成立 |
| SC-5 | pyi 符号缺失判定有效 | 同次 `grep` 在 `public/interface_stub/*.pyi` 命中 7 个 `# @version`（>0）→ 扫描有效；新符号 0 命中 | 成立 |
| SC-6 | V1 适配器确实运行 | `runs/TX1-E9-FINAL/summary.json` + 9 件套（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`）+ `adapter.log`；`run_id=20261116T010206Z_29884` | 成立 |
| **限制** | public 字节哈希 | `bash public/**` DENY → 本叶**不产出** public sha256；由 Geass 侧 `snapshot.py` + `Get-FileHash` 采集（`PUBLIC_SNAPSHOT.md §三`） | `观测受限`（D-T2），不判产品红/绿 |

---

## 五、复核发现（供 PL / Geass；不代裁）

| # | 级别 | 发现 | 证据（file:line / 实测） | 建议 |
|---|---|---|---|---|
| **F-1** | 阻断落盘后判绿 | `VALIDATION_COMMANDS.md §2` 期望 `--landed total=13`，**实际 12**（10 文件 + pyi 版本 + 根 CHANGELOG） | `V2_LANDING_PACKAGE/verify_package.py:59-72`；`VALIDATION_COMMANDS.md:26` | 以 **12** 判绿；或改文档（不改脚本） |
| **F-2** | 会误报 FAIL | §3.2 期望「errors 含 `causation_id` 的 `minLength`」，实际 `causation_id: '' should be non-empty` | 实测（本文件 §三）；`VALIDATION_COMMANDS.md:38-41` | 期望改实际文本；判据仍为 `ok=false` + 含 `causation_id` + rc=1 |
| **F-3** | 低 | §3 标题「三种」实为 4 段；§3.4 设置 `$env:EUREKA_TERMINAL_SCHEMA_DIR` 会**留存会话** | `VALIDATION_COMMANDS.md:30-53` | 段末 `Remove-Item Env:\EUREKA_TERMINAL_SCHEMA_DIR` |
| **F-4** | **回滚缺陷** | `snapshot.py` 只记 sha256/size/lines，**不存字节**；`LANDING_STEPS §6.2` 却称「按 pre_snapshot 还原到 2.0.0 内容」 | `snapshot.py:25-37`；`LANDING_STEPS.md:74-77` | **落盘前必做字节备份**（本包 §5 步骤 0 已给出）；回滚只认字节备份 |
| **F-5** | 会破坏文档头 | `LANDING_STEPS §4` 说插到「顶部」，但目标文件第 1 行是标题、第 3 行是说明块，首个条目在第 5 行 | `LANDING_STEPS.md:46`；`public/schema/CHANGELOG.md:1-5`（只读观测） | 插到**首个 `## ` 之前**（标题与说明块之后） |
| **F-6** | **授权范围歧义** | `-02` 只载 E-9（1/7 schema + pyi 提案）且称「旧 -01 保持不动」；10+2 范围来自 `-01`；`-01` 回滚自述「7 files」与 MANIFEST 回滚 10 项不符 | `GOVERNANCE_STATUS.json`（两条 payload）；`MANIFEST.json:116-135` | 人类须显式裁「`-02` 替换 `-01`」并明确 10+2 范围；回滚数量以 MANIFEST 为准 |
| **F-7** | 低 | `-02` payload `contract.semver="1.0.0"` **未含 pyi 2.1.0**；`-01` payload 的 `contract.semver="2.0.0->2.1.0"` 口径不同 | 两条 payload 原文 | 落盘以清单/MANIFEST 的 pyi 2.1.0 为准；报告显式登记 |
| **F-8** | 状态（非缺陷） | 清单 A/B/E 仍有未勾选项（`-02` 未批准、目标目录未复验、pre_snapshot 未采） | `S0601_CHECKLIST.md:8-19,37-39` | 落盘前由 Geass 逐项勾选并附图 |
| **F-9** | 判据偏松 | §5 用裸 `def (a|b|c|d)` 计数；若 docstring 在行首提及函数名可能多计 | `VALIDATION_COMMANDS.md:69` | 用 `^async def (...)` 锚定（本包 §6 V5 已改） |
| **F-10** | 判据偏弱 | `verify_package.py --landed` 用 `"# @version 2.1.0" in text`（子串）；若旧行残留仍可能通过 | `verify_package.py:66-68` | 与 §5「仅出现一次」联合判定（已在本包 §6 V5 固化） |
| **F-11** | **pyi 组装陷阱** | `PYI_APPENDIX.md §一` 称「差异仅两处」，实际 `§五` 另含：`fetch_terminal -> Optional[TerminalView]`（覆盖 §二 `Optional[dict]`）+ 4 个 §五独有类型（`ScopeTarget`/`ScopeSummary`/`CascadeSummary`/`TerminalView`）；`LANDING_STEPS §3` 亦**漏列** `interrupt_session` docstring 补句 | `pyi_diff_proposal.md:179,274-278,204`；`PYI_APPENDIX.md:11-13`；`LANDING_STEPS.md:38-42` | 按本包 `GEASS_READY.md §5 步骤 3` 的**组装表**执行；落盘报告逐项勾 |
| **F-12** | 对照陷阱 | 旧 `v2_landing_precheck_20261116/REPORT.md §一` 记录 `validate_contract.py` = `95db8a9c…`（9072 B），**已过期**（G-5 修复后 `bc074033…` / 11163 B） | `v2_landing_precheck_20261116/REPORT.md:25`；`MANIFEST.json:83-90` | **唯一权威 = MANIFEST**；勿按旧表判 MISMATCH |

---

## 六、未闭合项（本叶不闭合）

1. `-02` 人类批准与 `-01` 关系裁定（P1/P2）——**未发生**。
2. public 字节级快照（sha256/size）——**观测受限**，待 Geass 采。
3. `-02` 落盘与落盘后 V1–V6 全绿——**未发生**（本叶只验证了命令可执行性）。
4. `R14`——**未跑**（本叶不做任何外部 R14 判定）。
5. F-1/F-2/F-4/F-5/F-11 的文档修正：本叶按边界**未改** `V2_LANDING_PACKAGE/*`（属他叶产物），仅在就绪包内以「以本包为准」覆盖并登记。

> **修订轮更新（2026-11-16，V2-R）**：第 5 项状态已由修订叶处理——`V2_LANDING_PACKAGE` 的**期望值/步骤文本**已按 F-1/F-2/F-3/F-4/F-5/F-9/F-11 修正（**未改 schema/payload/脚本语义**）；逐条处置见 §七 与 `FIX_REPORT_20261116.md`。

---

## 七、修订轮 V2-R（2026-11-16）：F-1…F-12 处置与复跑

- 角色：**V2 Geass 就绪包修订叶**（只读 + 包内文档），向 F701-a-PL 汇报。
- 边界：写面 = `geass_ready_20261116/**` + `V2_LANDING_PACKAGE` 的**期望值/步骤文档**；**public 零写入、payload 零改动、草案 schema 语义零改动、未调 Geass、未起 dev、R14 未跑**。
- 复跑实测原文：`verification_rerun_20261116/rerun_commands.out.txt`；判据红先证：`verification_rerun_20261116/regex_selftest.{py,out.txt}`；V1 复跑证据：`runs/TX1-E9-FINAL-R2/**`。

| # | 处置 | 落点 / 证据 |
|---|---|---|
| F-1 | **已修**：`total=13` → **12** | `VALIDATION_COMMANDS.md §2`、`LANDING_STEPS.md §5`、`GEASS_READY.md §5 步骤5`；实测 `--landed` 输出 `{"mode":"landed","total":12,...}`（`rerun_commands.out.txt` C2） |
| F-2 | **已修**：期望文本改为 `causation_id: '' should be non-empty` + rc=1（不含 `minLength`） | `VALIDATION_COMMANDS.md §3.2`、`GEASS_READY.md §6 V3 3.2`；实测 C3.2 |
| F-3 | **已修**：§3 标题「三种」→「**四种**」；§3.4 增加 `Remove-Item Env:\EUREKA_TERMINAL_SCHEMA_DIR` + 复原断言 | `VALIDATION_COMMANDS.md §3/§3.4`；实测 C3.4 `env_cleared=True` |
| F-4 | **已修**：`LANDING_STEPS §1` 增字节备份（`Copy-Item` ×2 + `Get-FileHash`）；`§6.2/6.3` 改为按字节备份还原 + 降级路径说明；`§7` 表述同步 | `LANDING_STEPS.md §1/§6/§7`、`GEASS_READY.md §5 步骤0 + §7`（原有）；`snapshot.py` 未改 |
| F-5 | **已修**：`LANDING_STEPS §4`「顶部」→「头部区块之后、**首个 `## ` 之前**」+ 破坏文档头说明 | `LANDING_STEPS.md §4`（与 `GEASS_READY.md §5 步骤4` 一致） |
| F-6 | **不适用（需人类裁决）**：`-02` 仅载 E-9、10+2 范围来自 `-01` 的授权关系不得由文档私裁；已在 `LANDING_STEPS` 前提段显式标注「须人类裁定 `-02` 替换 `-01`」+ 回滚以 MANIFEST 10 项为准 | `LANDING_STEPS.md` 前提段、`GEASS_READY.md §①/§④ P1/P2`；治理只读复核两条均 `awaiting_human` |
| F-7 | **不适用（payload 不可改）**：`-02` payload 未含 pyi semver；落盘以清单/MANIFEST 的 `2.1.0` 为准并已登记 | `CONSISTENCY_RECHECK §二`（原文保留）、`GEASS_READY.md §② 2.2 A1` |
| F-8 | **不适用（状态项，非缺陷）**：清单未勾选项须由 Geass 落盘时逐项勾选并附图 | `S0601_CHECKLIST.md`、`GEASS_READY.md §④` |
| F-9 | **已修**：§5 计数正则收紧为 `^async def (…)\(` 并要求 `Count = 1` 的 `@version` 联合判定；器械自检 + 红先证留证 | `VALIDATION_COMMANDS.md §5`、`append/PYI_APPENDIX.md §四`、`GEASS_READY.md §6 V5`；`regex_selftest`：GREEN=4、RED 新 3 vs 旧 4、真实 pyi 落盘前 0 |
| F-10 | **已修（判据层，未改脚本）**：`verify_package.py` 子串判定为弱判据 → 文档强制与 §5 `Count=1` 联合判定；脚本不在本叶写面 | `VALIDATION_COMMANDS.md §5`（F-10 约束段）、`GEASS_READY.md §6 V5` |
| F-11 | **已修**：`LANDING_STEPS §3` 补组装表（3.1–3.7，含 `interrupt_session` docstring、`fetch_terminal` 返回类型覆盖、4 个 §五独有类型）；`PYI_APPENDIX §一`「差异仅两处」→**三处** + 四类型提示；`§四` 断言补类型计数 | `LANDING_STEPS.md §3`、`append/PYI_APPENDIX.md §一/§四`、`GEASS_READY.md §5 步骤3` |
| F-12 | **不适用（写面外）**：旧 `v2_landing_precheck_20261116/REPORT.md` 的过期哈希不属本叶写面；「唯一权威 = `MANIFEST.json`」已在 `GEASS_READY.md §3` 与本节 F-12 行登记 | `CONSISTENCY_RECHECK §五 F-12`（原文保留） |

**复跑结论（与期望一致）**：V1 `status=PASS`（red 17/17 + green 22/22，`non_tautological=true`）；V2 `--landed total=12`（未落盘故 `failed=12`，预期）；V3 3.1/3.3/3.4 `ok=true` rc=0、3.2 `ok=false` + `causation_id: '' should be non-empty` rc=1；V4 `meta ok: 7/7`；V6 `total=25, failed=0, PASS`；哈希重算 `two_run_identical=true, mismatch=0`。
