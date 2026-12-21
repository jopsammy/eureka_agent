# f37 漂移修复 · WP4a（M1/M2 迁移）· 迁移与守恒报告

> **状态**：WP4a 叶内任务完成（M1 86 + M2 44 = 130 份已迁移；M3 / F701@v3 **不在本叶**）。
> **裁决**：`[V]-1` = V-DRIFT-1..6 全 A；本叶执行 V-DRIFT-5=A（最小正文改写 + 新 generation/supersedes）。
> **判定**：迁移自证 `PASS`（`verify_result.json`）；全量 enforce 校验 `PASS`（`validate/validate_result.json`，经 F40 适配器）；生成器对齐 `PASS`（`../wp4g/regen.json`）。
> **未宣称**：f37 全局闭合、GN-004 复审、B 通道（MDLT）、`enforce` 正式切换、M3。

## 一、迁移计数与守恒

| 项 | 值 | 证据 |
|---|---:|---|
| M1 迁移（new_standard/documents） | 86 | `migration_manifest.json` / `apply_run1.json` |
| M2 迁移（h14/documents） | 44 | 同上 |
| 本叶 header 合计 | **130** | `verify_result.json` selfcheck |
| M3（F701@v3，本叶不写） | 1（pending） | `conservation.json` |
| header 目标（含 @v3） | **131** | 130 + 1 pending |
| archive 豁免载体 | **87** | legacy 86 + h05 1（字节零改动） |
| retired 清单（F701@v2） | **1** | `AH-RETIRED-MANIFEST` info |
| 目标态 | **219 = 131 + 87 + 1** | `conservation.identity_holds=true` |
| 迁移前载体 | **218** | 218 + 新增 @v3 1 = 219 |
| archive 88 文件 sha256 | 前后全等 | `archive_integrity.json`（`archive_bytes_unchanged=true`） |

- 本叶完成后 on-disk 载体 = **218**（130 header + 86 legacy + 1 h05 + 1 v2）；**@v3 由 M3 补足 219**，守恒按「130 + 1 pending = 131」成立。
- `archive/anchors/legacy/index.md` 不计载体（P2-12）。

## 二、逐文件 body_hash / 行数 / sha256

- **全量逐文件对照**：`bodyhash_compare.json`（130 行；含 `sha256_before/after`、`body_hash_before/after`、`line_count_before/after`、`prose_changes`、逐项检查）。
- **结论**：`prose_exception_docs = 130`，`pure_relocation_docs = 0`。原因：V-DRIFT-5=A 下 130 份正文均含定位词（M1 86 = `下方唯一`；M2 44 = `文末唯一` + 标题 `置于文档末尾`），全部属于「正文编辑 + 新 generation」例外，`body_hash` **必须变化**（I-MIG-1 改走 §5.4 增量例外）。
- **强 oracle（逐文件）**：`backup body + 记录的最小改写 == 迁移后 body`（`body_after_equals_expected_rewrite=true` 130/130）。除定位词外**没有任何其它正文改动**。
- **行数**：非块行数 130/130 不变；总行数因块内 `generation/supersedes/body_hash` 位宽变化（以及 M2 追加 evidence）产生差异，逐文件记录于 `bodyhash_compare.json`。
- **块内 delta（I-MIG-6 例外模式）**：只允许 `schema discriminator / generation +1 / supersedes=own id / body_hash 刷新`（M2 另 +1 条迁移记录 evidence）；残余 JSON 深度相等 130/130。任一处非白名单字节变化 → 红（见 §五）。
- **prose 例外清单**：`prose_consistency.json`（130 行，含 before/after 原文与新 generation/supersedes）。

## 三、M1 evidence 例外（偏离登记 D-1，需 GN-004/人类裁决）

> V-DRIFT-5=A 原文要求「`evidence` 增列迁移记录」。实测该要求与既有 `is_archived_legacy` 谓词冲突：
> 谓词要求**每一项** evidence 都是 `kind=file` 且 `ref ∈ .anchors/`；追加 `kind=report`
> 会使 M1 的 86 条 archived claim 立即触发 **L-04（86）+ L-08（86）** block。

处置（本叶选择，已实测无回归）：

- **M1 86**：claim `evidence` **保持逐字节不变**（`I-MIG-2` 对 evidence 成立）；迁移记录存放于外部 `MIGRATION_RECORD.json`，并在 `prose_consistency.json` / 本报告逐文件登记。→ 复核后 **L-04/L-08 均为 0**。
- **M2 44**：claim `evidence` **追加** `{kind:report, ref:test_reports/f37/drift/migration/MIGRATION_RECORD.json, hash:sha256:f65517…}`（`claim_evidence_added_count=44`）。h14 非 archived-legacy，不触发 L-04/L-08。
- **未选的替代**：给 M1 追加非 `.anchors/` evidence（引入 172 条新 block 回归）；改 `is_archived_legacy`（`validators/**` 禁写）；把记录写进 `.anchors/`（禁写）。**请 GN-004 裁定是否接受 D-1**；若要求 130/130 均带 claim evidence，则需先授权改谓词或 `.anchors/` 写面。

## 四、全量校验（enforce，F40 唯一入口）

证据：`validate/validate_result.json` + `adapter_full_validate/summary.json`（`PASS 1/1`，run_id `20261111T125621Z_35972`）。

| 集合 | 文件 | AH-* block | L-03 | L-06 | info |
|---|---:|---:|---:|---:|---|
| 131+87 等价集（130 header + 86 legacy + h05） | 217 | **0** | **37** | 86 | `legacy_carrier=87` |
| 全量（+ F701@v2） | 218 | **0** | 47 | 86 | `AH-RETIRED-MANIFEST=1` |
| retired F701@v2 单列 | 1 | 0 | **10** | — | `AH-RETIRED-MANIFEST=1` |

- **AH-* 域 0 block / 0 dual / 0 双载体**：130/130 header 唯一；archive 86 + h05 1 仅旧 carrier（豁免）；F701@v2 = retired info。
- **L-03 = 37**（legacy 8 + ns 8 + h14 13 + h05 8）——与 L-03 校正一致；retired @v2 单列 10（5 个唯一陈旧证据源 × 2 claims），**不计入 37**。
- **L-06 基线轴变**：V-DRIFT-5=A 给 130 份升 generation 后，原「86 个 `(id,gen=1)` 各 3 次 / 重复 172」变为「gen=1 各 2 次（legacy+h05）/ 重复 **86** + gen=2 各 1 次」；**新增 `(id,generation)` 冲突 = 0**。spec §5.2 I-MIG-7 / §八停止条件里的「172」是迁移前口径，迁移后按 **86** 复核（**轴变，非新增冲突**）。需同步到 GN-004/四锚。
- **L-04/L-08 = 0**（M1 evidence 不变，见 §三）。

## 五、红先证 / 器械自检 / 幂等（原始输出）

- **dry-run 先行**：`dry_run.json`（由 T-MIG-0 备份逐文件重建的迁移前计划；130 行、record hash `sha256:f65517…`）。apply 在 `[V]-1`（V-DRIFT-5=A）授权窗口内执行；本叶不代人类批准该窗口之外的任何动作。
- **红先证**：`red_first.json`（迁移前）+ `red_first_verify.json`（迁移后从 backup 复跑）
  - `red_block_mutation`：块内 `asserted_status` 改 1 字符 → `ValueError: residual claim payload differs beyond the allowed delta set`（**期望失败，PASS**）。
  - `red_body_sensitivity`：正文加 1 字符 → body_hash 改变（`a221f06c…` → `eda2c18a…`，PASS）。
  - `green_verify`：未变异样本 → PASS。
- **器械自检**：`verify_result.json selfcheck` = `files_read=130`、`header_hits=130`、`sha256_computable=130`、`archive_files_checked=88`；观测动作确实发生。
- **幂等**：`apply_run1.json` = `changed=130`；`apply_run2.json` = `changed=0, unchanged=130`；`idempotency.json` 记录 130 份语料 sha256。
- **时间墙**：迁移脚本/校验脚本均内置 code-level deadline（110s），实际 0.2~3.1s；无外部长阻塞。

## 六、生成器对齐（WP4-G）

- `../wp4g/regen.json`：`verdict=PASS`；沙箱重生成 ns 86 / h14 44 / combined 1；**AH-* 域 0 block**；`red_first.green_top=true` + `red_position_hits=1`（块移回文末 → AH-POSITION 必红）；二次重生成 `changed_files=[]`。
- 三份生成器 diff（相对 T-MIG-0 备份）：`../wp4g/generator_diff.txt`。
- 摘要：
  - `build_documents_v2.py`：块改为 H1 后顶部 `anchor-header`；散文「下方唯一 `anchor`」→「顶部唯一 `anchor-header`」；header-aware 本地 body_hash 修复；结构校验替代 H-01；H-02 以 `EUREKA_HSG_HEADER=enforce` 运行；新增 `--out-dir/--validation-dir` 沙箱口。
  - `build_new_standard.py`：合并文档块改为顶部（H1 后）；散文本地化；`--render-only/--out-doc` 沙箱口；本地 body_hash（去掉 H-01 依赖）。
  - `h14/c/tools/gen_documents.py`：块改为 H1 后顶部；散文与 §六 标题定位词改「顶部/`anchor-header`」；schema `anchor-header/v1`。
- 生成器验收（沙箱单独校验）：ns 86 → AH 0（L-03 8 既有残留），h14 44 → AH 0/L-03 0，combined → AH 0（L-03 8）。

## 七、L-03 基线校正（append-only）

- `spec.md §5.2 I-MIG-4` 与 `checklist.md A-D9-09` 后追加校正段：**实测 L-03 = 37**（legacy 8 + ns 8 + h14 13 + h05 8），原文 24 保留并标注「外推值，已被实测替换」。
- 依据：`test_reports/f37/drift/wp2/REPORT.md:43`、`wp2/corpus_result.json`；本叶复算 `validate/validate_result.json`（131+87 等价集 217 份 = 37；retired @v2 = 10 单列）。

## 八、未闭合项

1. **M3 / F701@v3**：本叶不写；131 目标的 `+1` 待 M3（Homura + 人类授权）。当前守恒按 130 + 1 pending 记录。
2. **D-1（M1 evidence 例外）**：见 §三；需 GN-004/人类裁定。
3. **L-06 基线轴变**：172 → 86（generation 升代导致；新增冲突 0）。spec §5.2/§八/`A-D9-08` 的 172 口径需在复审时同步。
4. **正文元信息行未改**：M1 元表「generation/supersedes | 1 / null」、M1 迁移注记「generation=1」、h14 §五「generation=1」仍写 1/null，而 claim 已是 generation=2 / supersedes=own id。为遵守「不得改其它正文」保留原文；**登记为已知文档内漂移**，待人类决定是否追加最小改写（会再次改变 body_hash/升代）。
5. **`enforce` 正式切换**：未做（独立变更 + 留痕；本叶仅以 env enforce 验证）。
6. **B 通道（MDLT）**：未跑；需 dev 实例 + offset + MDLT v2 前置门。
7. **`[V]-1` 已批 / GN-004**：本叶未发起新的 GN-004；D-1、L-06 轴变需复审。
8. **BOM**：`apply_run1.json` / `apply_run2.json` 由 PowerShell `Out-File -Encoding utf8` 写出，含 UTF-8 BOM；不影响内容解析。

## 九、本叶实际写过的路径

- 语料（130）：`test_reports/f37/hsg/new_standard/documents/*.md`（86）、`test_reports/f37/hsg/h14/documents/*.md`（44）
- 生成器（3）：`test_reports/f37/hsg/new_standard/tools/build_documents_v2.py`、`build_new_standard.py`、`test_reports/f37/hsg/h14/c/tools/gen_documents.py`
- 迁移证据：`test_reports/f37/drift/migration/**`（脚本、dry-run、manifest、bodyhash、red-first、verify、validate、adapter）
- 生成器证据：`test_reports/f37/drift/wp4g/**`（runner、sandbox、validate、regen、diff）
- 四锚追加：`.trae/specs/f37-drift-repair/spec.md`（§5.2 append-only 校正）、`checklist.md`（A-D9 校正段）
- **未写**：`public/**`、`.eureka/**`、`.anchors/**`、cherry、`modules/**`、`extractors/**`、`validators/**`、`templates/**`、`core/**`、M3、`@v2`、dev/live。
