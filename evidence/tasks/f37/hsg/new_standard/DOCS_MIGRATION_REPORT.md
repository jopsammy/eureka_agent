# DOCS_MIGRATION_REPORT — 每锚点独立文档化（v2）

- 产出时间：2026-11-01
- 范围：`f37/b7` · 86 条 legacy 归档声明（`claim_type=closure`）
- 权威输入：`test_reports/f37/hsg/new_standard/legacy-86.anchor.md`（86 claims，已验证）
- 本报告只描述**本批文档化产出**，不代表 F37 / W6 闭合，也不构成签收。

## 一、总体结论

| 项 | 结果 |
|---|---|
| 独立锚点文档 | **86 / 86 已生成** |
| 每文档 claim 数 | 恰好 1（对应总数组逐条拆分） |
| 每文档 `anchor` 块数 | 恰好 1（`anchor/v1`） |
| H-01 strict（2 批 × 43） | **86/86 文档 0 violations** |
| H-02 `anchor_validate`（2 批 × 43，`--hash-scope all`） | **86/86 文档 0 violations**，hash 复算 86/86 |
| 逐文档 `body_hash` | **86 个互不相同**，逐文档复算一致 |
| evidence sha256 | **86/86** 与真实 `.anchors/<file>` 字节一致 |
| 红先证 | **PASS**（3 类 RED 全部失败，GREEN 通过） |
| 保护面 `.anchors` / U1 账本 | 哈希前后一致（未触碰） |

判定：`verdict = PASS`（详见 `validation/verify_documents_v2.json`）。

## 二、写入面与未触碰面

**本批只写**：

- `test_reports/f37/hsg/new_standard/documents/**`（86 个锚点文档，新增）
- `test_reports/f37/hsg/new_standard/snapshot_v2.json` / `snapshot_v2.js`（新增）
- `test_reports/f37/hsg/new_standard/validation/**`（校验与红先证证据，新增）
- `test_reports/f37/hsg/new_standard/red_first/**`（红先证变异副本）
- `test_reports/f37/hsg/new_standard/tools/**`（构建 / 校验 / 红先证脚本）
- 本报告

**未触碰**：`.anchors/**`、`public/**`、共享核 / 桥、真实 U1 账本；`.trae/documents/archive/anchors/legacy/**` 的 86 份副本已由主线程在生成后字节级复制（见 §九）；未启动 dev / 核 / 桥。

保护面基线（`validation/protection_before_documents.json` → `protection_after_documents.json`）：

- `.anchors`：87 个文件，tree sha256 `sha256:e0d5f8973d4316ea94b88689a52d179c237e14043b5b57cfa95d763790b1c172`（前后一致）
- U1 账本 `modules/模块1_治理事件日志/data/events.jsonl`：`sha256:5ec3fe60fcb31e4b12744afced06a81d5aa8065c4b45df5b82131cc5e40be011`（前后一致）

## 三、文档路径与形态

文档目录：`test_reports/f37/hsg/new_standard/documents/`

命名规则：`<source_stem>.md`，`source_stem` = `.anchors` 源文件名去掉 `.json`（已确认 86 个 stem 无 Windows 非法字符 `<>:"/\|?*`，互不重复）。

每个文件结构：

1. 人类可读标题与摘要：subject、状态、声明类型、锚点族、权威、证据、来源、legacy bucket、批次、document_ref / archive_document_ref；
2. 唯一 fenced ```` ```anchor ```` 块（`anchor/v1`，`claims` 恰好 1 条，字段严格为 14 项原样字段，未新增 claim 级 `bucket` / `note` / `legacy` / `family`）；
3. 正文三节：`声明说明` / `证据与出处` / `迁移注记`；
4. `evidence.ref` 仍指向 `.anchors/<file>`；`source_file` 与 `legacy_bucket` 只出现在人类可读正文（与元信息表）。

86 个文件：

```
E28_r2_webfetch-repro.md
F13_B4_case19-9912697.md
F13_B4_case20-a-8053609.md
F13_B4_case22-3647282-1.md
F13_B4_case22-3647282-2.md
F13_B4_case22-6781157-1.md
F13_B4_case22-6781157-2.md
F13_B4_case22-9904787-1.md
F13_B4_case22-9904787-2.md
F13_B5_case34-r1-7148020-a.md
F13_B5_case34-r2-5105403-a.md
F13_B6_case43-a-2314240.md
F13_B7_case59-A-r1b-9285488.md
F13_B7_case61-4197405-1.md
F13_B7_case61-4197405-2.md
F13_B7_case61-4197405-3.md
F13_B7_case61-8696121-1.md
F13_B7_case61-8696121-2.md
F13_B7_case61-8696121-3.md
F19E6C-R1_步1.md
F19E6C-R2_步1.md
F19E6C-R3_步1.md
F19E6C-R4_步1.md
F19E6C-R5_步1.md
F19E6C-R6_步1.md
F19E6C-S8B_步1.md
F19E6C-S8_步1.md
F24_CG_C1_B03-D08-3835538.md
F24_CG_C1_V04-a-3669199.md
F24_CG_C1_V04-a-6535524.md
Probe_gov-channel-check_anchor-01.md
S2.md
S2_ 步1.md
S2_probe.md
S2_步1.md
S2_步2.md
S2_步3.md
S2_步4.md
S2_步5.md
S2_步6.md
S2_步7.md
S2_步8.md
S2_步9.md
S3a_Case6_步1.md
S3a_Case8_anchor-01.md
S3a_Case8_步1.md
S3a_Case8_步2.md
S3a_Case8_步3.md
S3a_Case8_步4.md
S3a_Case8_步5.md
S3a_Case8_步6.md
S3a_Case8_步7.md
S3a_Debug_submit-entry-01.md
S3b_step4r5_步1.md
S3b_step4r5_步2.md
S3b_step4r6_步1.md
S3b_step4r6_步3.md
S4.5_adhoc_anchor-01.md
S5_test_anchor-01.md
Sandbox_CosmologyDoc_anchor-02.md
T16_4d_probe-homura-boundary-r2-20260905.md
T16_4d_probe-homura-boundary-r2.md
T16_4d_probe-homura-boundary.md
b8_d1_step6.md
d10_final.md
d9_recon.md
d9_recon_r2.md
f13-B2_D-B2-5.md
f13_c62_precheck.md
f13_c63_closeout.md
f13_c63_r1.md
f13_c63_r2.md
f13_casegroupC_final.md
f14sb4b_health.md
h5_kernel_restart_v1.md
health_check.md
health_check2.md
health_r7.md
health_r_t16.md
health_t16_dbg.md
post_fix_health.md
r4_ready.md
restart_r3.md
sandbox_sanguo-demo_anchor-01.md
sandbox_subagent-connectivity_anchor-01.md
test_ready_check.md
```

完整 `stem ↔ claim_id ↔ document_ref` 映射见 `snapshot_v2.json` 的 `claims[].document_ref`。

## 四、家族分类（families）

`claim_type=closure` → `family=state`（状态锚点 / 闭合声明）。空族保留族位，不伪造数据。

| family | label | count | 说明 |
|---|---|---|---|
| `state` | 状态锚点 / 闭合声明 | **86** | 全部 `claim_type=closure` |
| `craft` | 工艺锚点 | 0 | 保留族位，`members=[]` |
| `evidence` | 证据锚点 | 0 | 保留族位，`members=[]` |
| `other` | 其他 | 0 | 保留族位，`members=[]` |

## 五、关系与因果（relations）

对每条 claim（或在 snapshot 顶层汇总）只表达真实关系：

- `part_of` / `cluster_key` = `f37/b7::closure`
- `evidenced_by` = `.anchors/<file>`
- `document_ref` = `test_reports/f37/hsg/new_standard/documents/<stem>.md`
- `supersedes` = `null`
- `generation` = `1`
- `batch_id` = `legacy-import-20261030T094027+0800`
- `causal_edges` = `[]`
- `causal_edges_reason` = `no supersedes; one batch; no causal evidence in current data`

**未编造任何因果边**：当前数据没有 supersedes 链、只有一个批次、也没有因果证据。

## 六、snapshot_v2

- 路径：`test_reports/f37/hsg/new_standard/snapshot_v2.json`（JS 镜像：`snapshot_v2.js`，`window.HSG_NEW_STANDARD_V2`）
- `schema = hsg-new-standard-snapshot/v2`
- `source = archive`；`counts = {active: 0, archived: 86, total: 86}`
- `clusters` 恰好 1 个：`f37/b7::closure`，`family=state`，`members=86`
- cluster 口径：`当前不可判定 74 / 未闭合 8 / 已闭合 4`；`supported=0`；`authority_none=86`；`evidence_present=86`
- 每条 claim 带 `document_ref`、`archive_document_ref`（`.trae/documents/archive/anchors/legacy/<stem>.md`）、`family`、`family_label`、`legacy_bucket`、`relations`
- 旧三桶（`legacy_placeholder` 62 / `legacy_unbacked` 12 / `legacy_open` 12）**只作 provenance**，不进入 cluster / topology

## 七、校验证据（可复算）

| 证据 | 路径 |
|---|---|
| 独立校验总表（27 项全 OK） | `validation/verify_documents_v2.json` |
| 构建期逐文档检查 | `validation/docs_checks.json` |
| H-01 strict 批 1 / 批 2 | `validation/verify_h01_documents_batch1.json`、`..._batch2.json` |
| H-02 validator 批 1 / 批 2 | `validation/verify_h02_documents_batch1.json`、`..._batch2.json` |
| 红先证 | `validation/red_first_documents.json` |
| 保护面前 / 后 | `validation/protection_before_documents.json`、`validation/protection_after_documents.json` |

复算命令（PowerShell，经 python 直调）：

```powershell
python test_reports/f37/hsg/new_standard/tools/verify_documents_v2.py
python test_reports/f37/hsg/new_standard/tools/red_first_documents.py
```

## 八、红先证（≥3 条）

GREEN = 未变异文档 `documents/E28_r2_webfetch-repro.md`（H-01 与 H-02 均 PASS）。
RED = 仅改 anchor 块，正文与 `body_hash` 保持不变，使失败可归因于变异本身。

| 用例 | 变异 | 期望 | 实际 | 结论 |
|---|---|---|---|---|
| `delete_one_claim` | `claims=[]` | H-01 `L-01` | rc=1，`L-01@/claims` | RED 失败 ✅ |
| `status_active` | `status=active`（归档豁免失效） | H-01 `L-04` | rc=1，`L-04@/claims/0/authority/kind`（并见 `L-08`） | RED 失败 ✅ |
| `forged_evidence_hash` | evidence hash 改为全 0 | H-02 `L-03` | rc=1，`L-03@/claims/0/evidence/0/hash`；独立复算 真实哈希 ≠ 伪造哈希 | RED 失败 ✅ |

补充说明：`status_active` 同时触发 `L-08`（证据指向 legacy `.anchors/` 仅对归档声明豁免）属预期联动，不改变 RED 结论。

## 九、未 apply 项（本批明确未做）

1. **归档目录复制**：**已由主线程完成**（2026-11-01）；86 份文档复制到 `.trae/documents/archive/anchors/legacy/<stem>.md`，源/目标逐文件 SHA256 一致，并新增 `legacy/index.md`。归档目录落位不等于封存完成。
2. **`.anchors` 封存**：未删除 / 移动 / 改写 `.anchors/**`，未执行封存动作。
3. **U1 tombstone 单写**：未向真实 U1 账本写入任何 tombstone 事件。
4. **签收**：未经人类 / GN-004 签收，本批不宣称 F37 / W6 闭合。
5. 契约变更、共享核 / 桥、dev 实例均未触碰（本批不涉及）。
