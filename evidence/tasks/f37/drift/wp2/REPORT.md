# f37 漂移修复 · WP2 捕获 + 校验 · 交付与证据（REPORT）

> **角色**：叶 P2（WP2，捕获 + 校验）。`[V]-1` 已批（V-DRIFT-1..6 全 A）。
> **性质**：只做本 WP；未迁移语料、未跑 dev/live、未写 `public/**`、`.eureka/**`、`.anchors/**`、`.trae/**`、`modules/模块0|模块2/**`、`templates/**`、`core/**`。
> **状态**：交付物已落；通道 A 三案经 F40 适配器 **3/3 PASS**（`run_id=20261111T122349Z_34836`）。**本叶不宣称 WP2 / G-DRIFT-W1 / f37 全局闭合。**

---

## 〇、三段交接

### (1) 工程过程

1. 逐份读四锚原文（`spec.md` 425 行 / `topology.md` 221 / `tasks.md` 215 / `checklist.md` 282），重点 §2.1 AH-POS、§2.2 字段集、§2.4 退役/豁免、§2.5 AH 码与策略、§5.1/§5.2 语料；checklist A-D2/A-D3/A-D4/A-D5。
2. 读实现面：`extractors/l0_declared.py`、`l1_structured.py`、`validators/anchor_validate.py`；只读依赖 WP1 `core/header_policy.py` / `core/ah_codes.py`、WP2b `core/retired_carriers.py`、WP3 模板、WP1 schema 草案。
3. 新建捕获层 `extractors/header_declared.py`（双载体 + AH-POS 五条 + `DeclaredDoc` + `body_hash`）；旧 `l0_declared.py` API **零改动**。
4. 扩展 `validators/anchor_validate.py`：AH 七码 + 2 信息级、`--carrier` / `--print-carrier-policy`、`--header-schema`、`is_archived_legacy_doc`、AH 感知路径；`off` 与 `--carrier legacy` 走**原 legacy 函数**（代码级回退）。
5. 建 16 份 fixture（A-D2-01..11 + A-D1-02 + A-D4-01..04）+ 幂等 builder；写 probe（位置/哈希/豁免/9 格/自检）、corpus（真实语料 + off 对拍）、red-first（10 对两跑）。
6. 经 `test_reports/_harness/test_entry_adapter.py` 正式执行：**3 case PASS / exit 0 / 6.825s**。

### (2) 交接状态

| 项 | 三值 | 说明 |
|---|---|---|
| 捕获层 `DeclaredDoc` + 双载体 + AH-POS | **已落** | `extractors/header_declared.py` |
| AH 七码 + `legacy_carrier` / `AH-RETIRED-MANIFEST` | **已落** | 唯一主码按 `ah_codes.PRIMARY_PRIORITY` |
| archive 文档级豁免（复用 `is_archived_legacy`） | **已落** | 路径护栏 + 全部 claim 满足；活跃/craft 必拒 |
| `--carrier` / `--print-carrier-policy` | **已落** | 策略仍只经 `core/header_policy.policy()` |
| 位置矩阵（16 fixture，含 9 核心） | **PASS** | `position_matrix.json` 16/16 |
| `body_hash` P1/P2/P3 | **PASS** | P3 = 130/130 真实文件（ns 86 + h14 44） |
| 策略 9 格 | **PASS** | `policy_matrix.json` 9/9 |
| `off` 回退 | **PASS** | 8 组语料与修复前逐项等价（diff=0） |
| 红先证 | **PASS** | 10/10 对（RED 均 `AssertionError`，GREEN 通过） |
| 器械自检 | **PASS** | 16/16 文件实读、块命中；capture 44 次 / validator 48 次 |
| 真实语料 warn/enforce | **PASS** | legacy 86 / ns 86 / h14 44 / h05 / F701 全部符合期望，无异常 |
| F40 适配器 | **PASS** | `adapter_final_v4/summary.json` 3/3 |
| `public/` schema 落位 | **未启动** | WP6（Geass + s0601 + 人类） |
| @v3 body_hash 基线 | **N/A（WP4）** | `@v3` 未创建；P3 用 130 份真实迁移目标模拟 |
| WP2 / G-DRIFT-W1 / f37 闭合 | **未闭合** | 待 GN-004 复审 + 人类门；本叶不越级 |

### (3) 最终结果

- 位置矩阵 **16/16**；`body_hash` 三性质 **3/3**；archive 谓词 **正反均成立**；9 格 **9/9**；`off` **8/8 组逐项等价**；红先证 **10/10**；F40 **3/3 PASS**。
- **发现并登记**：既有 L-03 残留实测 **37**（131+87 等价集：legacy 8 + ns 8 + h14 13 + h05 8），spec 的 24 是 h14 未实跑时的外推；F701@v2 另计 **10 条 L-03 = 5 个唯一证据源 × 2 claims**。按 spec §5.2/I-MIG-4 停止条件，WP4 T-MIG-0 必须用本实测重列，不得沿用 24。**off 对拍证明这 37 条不是本 WP 引入**（与修复前完全一致）。

---

## 一、交付物（路径 + 作用）

| # | 路径 | 作用 |
|---|---|---|
| 1 | `modules/模块13_Homura-s-gun锚点契约/extractors/header_declared.py` | **捕获层**：`DeclaredDoc{path, carrier, scope, claims, body_hash, position_ok, policy, …}`；双载体 `header / anchor / dual / none`；AH-POS 五条（§2.1 算法逐字）；`body_hash` = 剔除**全部**声明块后 LF 归一化正文；只读，不写 `.anchors`，不重算语义 |
| 2 | `modules/…/extractors/__init__.py` | 追加导出（旧 `extract_l0` 等 API 不变） |
| 3 | `modules/…/validators/anchor_validate.py` | AH 七码 + 2 信息级；唯一主码；AH 感知校验；archive 文档级豁免；`RETIRED_CARRIERS` info；`--carrier` / `--print-carrier-policy` / `--header-schema`；`off` / `legacy` 走原路径 |
| 4 | `modules/…/validators/__init__.py` | 导出 `is_archived_legacy_doc` / `is_archive_path` |
| 5 | `modules/…/validators/README.md` | AH 码表、策略、豁免、`--carrier` 说明 |
| 6 | `test_reports/f37/drift/wp2/build_fixtures.py` | 16 fixture 幂等生成（第二次 `changed_files=0`） |
| 7 | `test_reports/f37/drift/wp2/fixtures/**` | 16 份位置/豁免 fixture + 稳定 evidence payload + 真实 legacy 副本 |
| 8 | `test_reports/f37/drift/wp2/fixtures_manifest.json` | 每件期望主码/pointer/carrier/body_hash/sha256 |
| 9 | `test_reports/f37/drift/wp2/wp2_probe.py` | 位置矩阵 / 哈希三性质 / 豁免 / 9 格 / `--carrier` 选择 / 自检 |
| 10 | `test_reports/f37/drift/wp2/wp2_corpus.py` | 真实语料 warn/enforce、off 对拍、`--print-carrier-policy` CLI |
| 11 | `test_reports/f37/drift/wp2/wp2_red_first.py` | 红先证 10 对两跑 |
| 12 | `test_reports/f37/drift/wp2/{position_matrix,bodyhash_triple,exemption_predicate,policy_matrix,selfcheck,wp2_result}.json` | probe 证据 |
| 13 | `test_reports/f37/drift/wp2/{corpus_result,rollback_off,cli_carrier_policy,corpus_summary}.json` | 语料/回退/CLI 证据 |
| 14 | `test_reports/f37/drift/wp2/red_first_result.json` | 红先证证据 |
| 15 | `test_reports/f37/drift/wp2/diff/anchor_validate.diff` | 与修复前备份（`f80df470…`）的 diff |
| 16 | `test_reports/f37/drift/wp2/adapter_final_v4/**` | **F40 正式执行证据**（3/3 PASS，exit 0） |
| 17 | `test_reports/f37/drift/wp2/{REPORT.md,commands.md}` | 本报告 + 命令与原始输出 |

**未写**：`public/**`、`.eureka/**`、`.anchors/**`、`.trae/**`、cherry、`modules/模块0|模块2/**`、`templates/**`、`core/**`（只读引用）。未改 11 条 prompt；未跑 dev/live。

---

## 二、位置矩阵（A-D2 / A-D1 / A-D4；16/16）

> 每件单文件运行，避免跨文档 L-06 互相污染；`warn` 下精确断言 `rule+pointer+severity`，`enforce` 下断言主码。

| fixture | carrier | warn 主码 | pointer | warn severity / verdict | enforce 主码 | 结果 |
|---|---|---|---|---|---|---|
| A-D2-01 无前缀、块在第 1 行 | header | —（PASS） | — | — / PASS | —（PASS） | ✅ |
| A-D2-02 front matter + H1 + 空行 | header | —（PASS） | — | — / PASS | —（PASS） | ✅ |
| A-D2-03 H1 + 块（无空行） | header | —（PASS） | — | — / PASS | —（PASS） | ✅ |
| A-D2-04 首个 `## ` 之后 | header | `AH-POSITION` | `/blocks/0` | block / FAIL | `AH-POSITION` | ✅ |
| A-D2-05 文末 | header | `AH-POSITION` | `/blocks/0` | block / FAIL | `AH-POSITION` | ✅ |
| A-D2-06 两个 header | header | `AH-MULTI` | `/blocks/1` | block / FAIL | `AH-MULTI` | ✅ |
| A-D2-07 header + 旧 anchor | dual | `AH-DUAL` | `/blocks` | warn / PASS | `AH-DUAL` block | ✅ |
| A-D2-08 仅旧 anchor（活跃） | anchor | `AH-RETIRED` | `/blocks` | warn / PASS；`also=[AH-MISSING]` | `AH-RETIRED` block | ✅ |
| A-D2-09 普通正文段之后 | header | `AH-POSITION` | `/blocks/0` | block / FAIL | `AH-POSITION` | ✅ |
| A-D2-10 无 header 无 anchor | none | `AH-MISSING` | `/blocks` | warn / PASS | `AH-MISSING` block | ✅ |
| A-D2-11 body_hash 不符 | header | `AH-BODYHASH` | `/claims/0/body_hash` | block / FAIL | `AH-BODYHASH` | ✅ |
| A-D1-02 schema 值错 | header | `AH-SCHEMA` | `/schema` | block / FAIL | `AH-SCHEMA` | ✅ |
| A-D4-01 archived closure（非归档路径） | anchor | `AH-RETIRED` | `/blocks` | warn / PASS | `AH-RETIRED` block | ✅ |
| A-D4-02 active（非归档路径） | anchor | `AH-RETIRED` | `/blocks` | warn / PASS | `AH-RETIRED` block | ✅ |
| A-D4-03 archived + craft | anchor | `AH-RETIRED` | `/blocks` | warn / PASS | `AH-RETIRED` block | ✅ |
| A-D4-04 真实 legacy 字节复制到非归档路径 | anchor | `AH-RETIRED` | `/blocks` | warn / PASS | `AH-RETIRED` block | ✅ |

证据：`position_matrix.json`（逐件 `read_ok` / `header_blocks` / `anchor_blocks` / `ah.also` / `all_rules`）。

---

## 三、`body_hash` 三性质（A-D3）

| 性质 | 判据 | 实测 | 结果 |
|---|---|---|---|
| **P1 位置无关** | 同一文档头/中/尾三位置哈希相等 | `sha256:dee1c886…` × 3，distinct=1 | ✅ |
| **P2 正文敏感** | 块外改 1 字符 → 哈希变化 | `dee1c886…` → `dd9c5bf9…` | ✅ |
| **P3 迁移不变** | 130 份真实文件：删原块、原样插到 H1 后、仅改 fence 标识 | **130/130 前后逐字节相等**；0 位置失败；0 行数变化 | ✅ |

- P3 语料 = `new_standard/documents/*.md` 86 + `h14/documents/*.md` 44；迁移后 `position_ok` **130/130 true**（含 h14 前序 `text` 围栏：块上移后成为首个围栏）。
- P3 为**内存内重定位模拟**，未写语料；`@v3` 基线属 WP4（未创建），不混入 130。
- P3 迁移 oracle 与 spec I-MIG-1/P3 一致：不改任何非块行；仅 fence 标识 `anchor → anchor-header`。

证据：`bodyhash_triple.json`（含 5 个样本路径与哈希、mismatches/position_failures/line_mismatches 均为空）。

---

## 四、archive 豁免谓词（A-D4）

> 文档级 = **路径护栏**（`.trae/documents/archive/anchors/legacy/**` 或精确 `test_reports/f37/hsg/h05/legacy-86.anchor.draft.md`）**且**全部 claim 满足既有 `is_archived_legacy`（`claim_type ∈ {closure,evidence}` + `status=archived` + `provenance=structured` + `authority.kind=none` + evidence 全为 `kind=file` 且 `ref ∈ .anchors/`）。

| 对象 | archive 路径 | 非归档路径 | 结论 |
|---|---|---|---|
| A-D4-01 archived closure | **True** | **False**（路径护栏） | 合规 archived 才放行 |
| A-D4-02 active | **False**（status） | False | 活跃必拒 |
| A-D4-03 archived + craft | **False**（claim_type） | False | craft 必拒（沿用 P2-1 门） |
| A-D4-04 真实 legacy 副本 | **True** | **False**（路径护栏） | 同字节、不同路径 → 不豁免 |
| 真实 legacy 86 | **86/86 True** | **86/86 False** | 归档豁免成立 |
| 真实 new_standard 86 | — | **86/86 False** | 迁移目标不得豁免 |
| h05 draft | **True**（精确路径） | **False** | 精确路径才放行 |

- 实现**只调用** `is_archived_legacy`，未复制/放宽条件；`is_archived_legacy` docstring 已同步新增 AH 豁免消费者（N-11），条件本身未改。
- 活跃 claim 反例（A-D4-02）在 `warn` 下主码 `AH-RETIRED`（不是“放行”）；`enforce` 下 block。

证据：`exemption_predicate.json`。

---

## 五、策略 9 格（A-D5 / A-D11a）

| `EUREKA_HSG_HEADER` | ① 仅旧 anchor（活跃） | ② header 正确 | ③ header 错位 |
|---|---|---|---|
| `off` | **PASS**（旧路径解析） | **FAIL：`DOC-UNIQUE`**（旧路径无载体；无 AH 码） | **FAIL：`DOC-UNIQUE`**（同上） |
| `warn` | **`AH-RETIRED` warn**（verdict PASS；`legacy_carrier` info） | **PASS** | **`AH-POSITION` block** |
| `enforce` | **`AH-RETIRED` block** | **PASS** | **`AH-POSITION` block** |

- 策略值只经 `core/header_policy.policy()`；`off` 不产生任何 `AH-*`；`--carrier header` 使“仅旧 anchor”文档变 `AH-MISSING`；`--carrier legacy` 使 header-only 文档回到 `DOC-UNIQUE`（选择/打印口径已实测）。
- `--print-carrier-policy` 在 off/warn/enforce 三档 CLI 实读生效值，均 rc=0。

证据：`policy_matrix.json`（9/9）、`cli_carrier_policy.json`。

---

## 六、真实语料（warn / enforce）与 off 回退

### 6.1 真实语料

| 语料 | 文件/claims | warn AH 主码 | warn AH block | 既有 L-03 | 结果 |
|---|---|---|---|---|---|
| legacy 86（归档） | 86 / 86 | {}；`legacy_carrier=86` | 否 | 8 | ✅ 归档豁免生效 |
| legacy 86（`--hash-scope none`，仅存在性） | 86 / 86 | {}；`legacy_carrier=86` | 否 | 0 | ✅ **PASS，0 violations**（与“legacy 86 0 violations”口径对齐） |
| new_standard 86 | 86 / 86 | `AH-RETIRED=86`；`legacy_carrier=86` | 否 | 8 | ✅ 迁移期不炸 |
| h14 44 | 44 / 44 | `AH-RETIRED=44`；`legacy_carrier=44` | 否 | **13** | ✅ 迁移期不炸 |
| h05 draft | 1 / 86 | {}；`legacy_carrier=1` | 否 | 8 | ✅ 精确路径豁免 |
| F701@v2 | 1 / 2 | {}；`AH-RETIRED-MANIFEST=1` | 否 | **10（5 唯一证据 × 2 claims）** | ✅ manifest info，不 block |
| **131+87 等价集单次调用** | **217 / 302** | `AH-RETIRED=130`；`legacy_carrier=217` | 否 | **37** | ✅ 无异常；**24 需 WP4 重列** |

- `enforce` 下：legacy 86 / h05 / F701 仍 0 AH block（归档/清单）；new_standard 86 的 `AH-RETIRED` 变 block（迁移前预期）；h14 在 warn 下为 warn、未单独跑 enforce（其属 M2 迁移目标，迁移前 enforce 必 block 是预期）。
- 真实语料没有“崩溃/异常”；L-03 为**既有证据漂移**，不是 AH 引入。

### 6.2 `off` 代码级回退（A-D11a）

与修复前 validator 备份（`test_reports/f37/drift/backup/f80df470…md`，sha256 与当前修复前文件一致）逐项对拍：

| 语料 | 文件数 | 新/旧 verdict | 逐项等价 |
|---|---|---|---|
| legacy 86 | 86 | FAIL / FAIL | ✅ |
| new_standard 86 | 86 | FAIL / FAIL | ✅ |
| h14 44 | 44 | FAIL / FAIL | ✅ |
| h05 draft | 1 | FAIL / FAIL | ✅ |
| F701@v2 | 1 | FAIL / FAIL | ✅ |
| H-01 fixtures | 27 | FAIL / FAIL | ✅ |
| H-02 fixtures | 21 | FAIL / FAIL | ✅ |
| WP2 fixtures | 16 | FAIL / FAIL | ✅ |

- 投影比较包含 `verdict`、`summary`（files/claims/violations/block/warn/by_rule/by_severity）、每文档 `path / absolute_path / anchor_block_line / claims / violations（含 line/pointer/rule/severity/message/fix）/ notes`；**problems 全空**。
- `off` 语义边界：只回退代码行为；header-only 文档在 `off` 下被旧路径拒绝（`DOC-UNIQUE`），已在 9 格与 fixtures 中实测。

---

## 七、红先证（10/10，两跑制）

| # | RED（故意错期望 → 必 `AssertionError`） | GREEN（正确期望 → 通过） |
|---|---|---|
| R1 | 文末块期望 `primary is None` | `AH-POSITION` |
| R2 | `## ` 后块期望 `primary is None` | `AH-POSITION` |
| R3 | 正文段后块期望 `primary is None` | `AH-POSITION` |
| R4 | 双载体期望 `AH-MISSING` | `AH-DUAL` |
| R5 | 无 header 期望 `primary is None` | `AH-MISSING` |
| R6 | active claim 期望 archive 豁免 True | False（必拒） |
| R6b | 合规 archived claim 期望豁免 False | True（放行） |
| R7 | 头/尾 body_hash 期望不相等 | 相等（位置无关） |
| R8 | 正文改 1 字符期望哈希不变 | 哈希变化 |
| R9 | warn 下 `AH-RETIRED` 期望 severity=block | severity=warn |

每条含 `red_raised_assertion` / `red_error`（断言原文）/ `green_ok` / `green_detail`；证据 `red_first_result.json`。

---

## 八、器械自检（观测动作发生性）

| 观测类型 | 自检项 | 实测 |
|---|---|---|
| 文件类 | 16 份 fixture 实际存在且字节 > 0 | 16/16；逐件字节见 `selfcheck.json` |
| 块命中 | 每件 header/anchor 块数与期望一致 | 16/16（A-D2-06=2 header；A-D2-07=1+1；A-D2-10=0；A-D4-* =0+1；其余 1+0） |
| 解析类 | 捕获函数实际被调用 | `capture_calls=44` |
| 校验类 | 文档校验函数实际被调用 | `validator_document_calls=48` |
| 位置矩阵 | 实际产出行数 | 16/16 |
| 自检结论 | 任一项不成立 → `UNDECIDABLE` | **全部成立 → PASS** |

证据：`selfcheck.json`、`wp2_result.json`。

---

## 九、代码变更摘要

| 文件 | 变更 | 体量/哈希 |
|---|---|---|
| `extractors/header_declared.py` | 新增捕获层（双载体 + AH-POS + `DeclaredDoc` + body_hash） | 12,904 B；`sha256:0f1733ec…28f2` |
| `extractors/__init__.py` | 追加导出（旧 API 保留） | 2,704 B；`sha256:c9be6b6f…eb4c` |
| `validators/anchor_validate.py` | 新增 AH 层；原 legacy 函数改名保留；CLI/Context/输出扩展 | 87,175 B；`sha256:d2884009…1236`；diff 786 增 / 17 删 |
| `validators/__init__.py` | 导出豁免谓词 | 641 B；`sha256:1ba4bb1a…28f5` |
| `validators/README.md` | AH 码表 / 策略 / `--carrier` 说明 | 5,725 B；`sha256:a8193811…ff8f` |

- `off` 路径 = 原 `_validate_legacy_document`（由旧 `validate_document` 函数体原样迁移，未改逻辑）；`--carrier legacy` 同路径。
- 主码唯一由 `core/ah_codes.PRIMARY_PRIORITY` 执行，本 WP **未新增第 8 个 AH 主码**。
- `AH-SCHEMA` 承载 header 载体全部结构失败（缺字段/额外字段/notary 字段/discriminator）；header 载体**不再重复发 L-01**；body 不符为 `AH-BODYHASH`，旧载体仍 `L-03`（不双报，N-03）。

---

## 十、未闭合项 / 上报

1. **L-03 基线 24 与实测 37 不一致（需 WP4 T-MIG-0 重列）**：131+87 等价集单次调用实测 `L-03=37`（legacy 8 + ns 8 + h14 13 + h05 8）；spec 的 24 是 h14 未实跑时的外推。`off` 对拍证明这 37 条**不是本 WP 引入**。按 spec §5.2 / I-MIG-4 停止条件，WP4 必须用实测替换 24，不得沿用。
2. **F701@v2 L-03 单列**：**10 条 violation = 5 个唯一证据源 × 2 claims**（与 spec“5/6 陈旧”按唯一源口径一致）；已作为 `AH-RETIRED-MANIFEST` info 单独登记，不计入 37。
3. **`@v3` body_hash 基线**：`@v3` 未创建（WP4/Homura + 人类逐路径授权），P3 不混入；WP4 建成后须单独断言。
4. **`public/` header schema 未落位**：校验器按 `--header-schema` → `public/.../anchor_header.schema.json` → WP1 草案 → 从 `anchor/v1` 派生（仅换 discriminator）四级解析；当前实测 source = `drift_draft`。WP6 落位后应复核 source/public 路径。
5. **`--carrier` 语义**：本 WP 实现为 `auto / header / legacy`（选择）+ `--print-carrier-policy`（打印），已在 9 格与 corpus 实测；spec 只写“选择/打印载体策略”，若下游期望不同枚举，需在 G-DRIFT-W1 复核。
6. **`off` 只回退代码、不回退数据**：header-only 文档在 `off` 下必被旧路径拒绝（`DOC-UNIQUE`），与 spec P1-8 一致；数据级回退属 WP4 A-D11b。
7. **本叶不宣称闭合**：WP2 产物与通道 A 证据已具备，但 G-DRIFT-W1（GN-004）与人类门未发生；f37 本体状态不因本报告改变。

---

## 十一、实际写过的路径（自证）

- `modules/模块13_Homura-s-gun锚点契约/extractors/header_declared.py`
- `modules/模块13_Homura-s-gun锚点契约/extractors/__init__.py`
- `modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py`
- `modules/模块13_Homura-s-gun锚点契约/validators/__init__.py`
- `modules/模块13_Homura-s-gun锚点契约/validators/README.md`
- `test_reports/f37/drift/wp2/**`（含 `fixtures/**`、`tmp/**`、`diff/**`、`adapter_final/**`、`adapter_final_v4/**`）

**未写**：`public/**`、`.eureka/**`、`.anchors/**`、`.trae/**`、`cherry-studio-v1.9/**`、`opencode/**`、`vscode/**`、`modules/模块0_*`、`modules/模块2_*`、`modules/模块13.../core/**`、`modules/模块13.../templates/**`。
