# H-01 · LEDGER（叶台账）

> 归属：f37/homura-s-gun W1 · 叶 H-01（`general`）· 拉起方 = GL-0
> **不宣称 H-01 / W1 / F37 / C-HSG-2 闭合**；闭合由 GL-0 裁决 + GN-004 独立复核 + 人类（C-HSG-2）。

---

## 一、任务与写面

| 项 | 内容 |
|---|---|
| 任务 | H-01 声明块 schema / 示例（tasks.md §二 H-01；checklist A-C1-01/02/03；spec §5.1–5.3 / §六 / §十一 C-HSG-2） |
| 写面（唯一允许） | `test_reports/f37/hsg/h01/**` |
| 实际写入 | 仅 `test_reports/f37/hsg/h01/**`（见 §三） |
| 明确未写 | `public/**`、`.anchors/**`、`modules/模块13.../core|validators|extractors|adapters|views|signal_api|ui|tests`、四锚正文（spec/topology/tasks/checklist）、H-04 模板、共享核/桥/b7 |
| 明确未做 | live / 真实回合 / 可见窗 / git 提交 / 网络 / LLM 依赖 |

---

## 二、task_id（rules-7）

| 字段 | 值 |
|---|---|
| `subagent_type` | `general` |
| `description` | H-01 声明块 schema / 示例草案 |
| `actual_agent_id`（`task_id`） | `ses_e75dfe293ffe4Erlm0IAhDF9Me`（GL-0 于 2026-10-30 回填；source = task 工具返回） |
| `source` | 拉起方 `task` 工具结果 |
| `status` | `待续接`（GL-0 回填后按需续接） |
| 续接记录 | **P1 清障轮 = 同一 `task_id` 续接**（GL-0 按原 ID 拉起；叶侧不新建、不猜测 ID；叶自身不可见 `task_id`，故仍由 GL-0 逐字回填） |
| 第二落点 | 本文件 + `REPORT.md`（`.trae/specs/f37-homura-s-gun/tasks.md` H-01 行由 GL-0 回填） |

---

## 三、产物清单

| 路径（相对 `test_reports/f37/hsg/h01/`） | 类型 | 说明 |
|---|---|---|
| `draft/anchor.schema.json` | schema 草案 | `anchor/v1`，draft-07；顶层 + claim 均 `additionalProperties:false` |
| `examples/valid_document.md` | 示例 | 正文 + 唯一 `anchor` 块；claims = closure + craft |
| `fixtures/valid_01_closure_and_craft.md` | 合法 fixture | 双通过 #1；红先证 GREEN 源 |
| `fixtures/valid_02_supersede_chain.md` | 合法 fixture | 双通过 #2；alias scope + supersedes + 非闭合 rule_engine |
| `fixtures/valid_03_legacy_archived.md` | 合法 fixture | 双通过 #3；archived legacy 豁免正例 + `legacy_placeholder` 合法词 |
| `fixtures/selfprobe/REPORT.md` | 合法 fixture | 双通过 #4；**同名不同路径不判自指**（P1-1 正例） |
| `fixtures/other/REPORT.md` | 稳定证据 | 同名不同路径正例的目标文件（冻结，`sha256:3253ba06…`） |
| `fixtures/invalid_L08_self_path.md` | 非法 fixture | `L-08@/claims/0/evidence/0/ref`（自身 repo 路径） |
| `fixtures/selfprobe_bare/REPORT.md` | 非法 fixture | `L-08@/claims/0/evidence/0/ref`（裸 basename 自身） |
| `fixtures/evidence_payload_a.json` | 稳定证据 | 冻结 payload（valid_01 两条 claim 的 evidence） |
| `fixtures/evidence_payload_b.json` | 稳定证据 | 冻结 payload（valid_02 两条 claim + closure dependency） |
| `fixtures/invalid_L01_missing_authority.md` | 非法 fixture | `L-01@/claims/0/authority` |
| `fixtures/invalid_L01_bad_enum.md` | 非法 fixture | `L-01@/claims/0/claim_type` |
| `fixtures/invalid_L01_top_missing_claims.md` | 非法 fixture | `L-01@/claims` |
| `fixtures/invalid_L01_top_extra_field.md` | 非法 fixture | `L-01@/schema_path`（P-1 证据） |
| `fixtures/invalid_L02_unknown_scope.md` | 非法 fixture | `L-02@/scope` |
| `fixtures/invalid_L04_closure_rule_engine.md` | 非法 fixture | `L-04@/claims/0/authority/kind` |
| `fixtures/invalid_L05_closure_no_valid_until.md` | 非法 fixture | `L-05@/claims/0/valid_until` |
| `fixtures/invalid_L07_placeholder.md` | 非法 fixture | `L-07@/claims/0/asserted_status` |
| `fixtures/invalid_L08_self_reference.md` | 非法 fixture | `L-08@/claims/0/evidence/0/ref` |
| `fixtures/invalid_doc_no_block.md` | 非法 fixture | `DOC-UNIQUE@/blocks` |
| `fixtures/invalid_doc_two_blocks.md` | 非法 fixture | `DOC-UNIQUE@/blocks/1` |
| `fixtures/invalid_L04_active_authority_none.md` | 非法 fixture | `L-04@/claims/0/authority/kind`（活跃不放宽） |
| `fixtures/invalid_L08_active_anchors_ref.md` | 非法 fixture | `L-08@/claims/0/evidence/0/ref`（活跃不放宽） |
| `fixtures/invalid_archive_exempt_requires_structured.md` | 非法 fixture | `L-04` + `L-08`（`expect_all`；archived 但 provenance=declared） |
| `fixtures/invalid_L07_bare_placeholder.md` | 非法 fixture | `L-07@/claims/0/asserted_status`（裸 token） |
| `fixtures/invalid_L07_todo_underscore.md` | 非法 fixture | `L-07@/claims/0/asserted_status`（`TODO_value`） |
| `fixtures/invalid_L07_foo_placeholder.md` | 非法 fixture | `L-07@/claims/0/asserted_status`（`foo_PLACEHOLDER`） |
| `fixtures/invalid_L07_my_tbd_here.md` | 非法 fixture | `L-07@/claims/0/asserted_status`（`my_TBD_here`） |
| `fixtures/invalid_L07_xxx_placeholder.md` | 非法 fixture | `L-07@/claims/0/asserted_status`（`XXX-PLACEHOLDER`） |
| `fixtures/invalid_archive_exempt_claim_type_gate.md` | 非法 fixture | `L-08@/claims/0/evidence/0/ref`（P2-1：craft 不豁免） |
| `tools/check_h01.py` | 工具 | schema 自检 / 双通过双拒绝 / 唯一块 / body_hash / L-02·04·05·07·08 / 红先证 |
| `tools/fixtures_manifest.json` | 清单 | 期望 verdict + rule + pointer + allow_extra_rules |
| `REPORT.md` | 报告 | 三段交接 / 字段表 / 哈希表 / 分工 / 结果 / 风险 |
| `PROPOSAL.md` | 提案 | P-1~P-5（交 GL-0，未直写四锚） |
| `evidence_check.json` | 证据 | 主检查原始输出（verdict=PASS，mismatches=0） |
| `red_first.json` | 证据 | 红先证两跑 + body_hash 两跑证明（verdict=PASS） |
| `tmp/red_missing_authority.md` | 证据 | RED 反事实副本（删 authority） |
| `tmp/redfirst_green.json`、`tmp/redfirst_red.json` | 证据 | 两跑机判输出 |
| `tmp/det_a.json`、`tmp/det_b.json` | 证据 | 稳定性复跑（除 elapsed 外一致） |
| `tmp/patch_two_blocks_hash.py` | 证据 | 一次性辅助（双块 fixture body_hash 构造） |
| `tmp/migrate_add_asserted_at.py` | 证据 | P1 一次性迁移（补 `asserted_at` + 刷新 body_hash） |
| `tmp/exemption_matrix.json` | 证据 | L-04/L-08 归档豁免 + L-07 合法词表 正反矩阵 + 谓词冒烟 + l07 单元探针 |
| `tmp/p2_3_ref_hashes.json`、`tmp/make_p2_3_ref_hashes.py` | 证据 | valid_03 真实 `.anchors/` ref 的磁盘 sha256 复算（P2-3） |
| `tmp/stable_evidence_hashes.json`、`tmp/make_stable_evidence_hashes.py` | 证据 | valid_01/02 稳定 payload 的磁盘 sha256 复算 |
| `tmp/h02_strict_all.json` | 证据 | H-02 严格 `--hash-scope all`（5 文件 / 93 claims / 0 violations / PASS） |
| `tmp/legacy86_draft_check.json` | 证据 | H-05 `legacy-86.anchor.draft.md` 的 H-01 机判（0 violations） |
| `tmp/abs_self_probe.md`、`tmp/abs_self_probe_result.json`、`tmp/make_abs_self_probe.py` | 证据 | W3 P2 绝对路径自指动态反例（L-08 命中，机器路径动态生成） |
| `tmp/legacy86_probe.md`、`tmp/legacy86_probe_result.json` | 证据 | 86-claim legacy 规模兼容探针（0 violations） |
| `tmp/check_notary_fields.py`、`tmp/notary_fields_matrix.json` | 证据 | notary 派生字段拒收矩阵（5 字段 + 顶层 content_hash） |

---

## 四、机判结果（可复算）

| 项 | 结果 | 证据 |
|---|---|---|
| schema 自检（draft-07） | PASS | `evidence_check.json` |
| 合法 fixture 双通过 | **4/4 PASS** | 同上 |
| 非法 fixture 双拒绝（精确 rule+pointer） | **22/22 as-expected** | 同上 |
| 示例文档（唯一块 + schema + body_hash） | OK | 同上（body_hash `sha256:629dcbf4…a596`） |
| L-04/L-08 豁免正反（含活跃不放宽） | 通过 / L-04 / L-08 / L-04+L-08 | `tmp/exemption_matrix.json` |
| L-07 词边界正反 | `legacy_placeholder` 静默；`<...>` 拒；裸 `PLACEHOLDER` 拒 | `tmp/exemption_matrix.json` |
| H-05 规模兼容（86 claims） | 0 violations，exit 0 | `tmp/legacy86_probe_result.json` |
| notary 派生字段拒收 | 5/5 claim 级 + 顶层 content_hash 全部 L-01 | `tmp/notary_fields_matrix.json` |
| H-02 严格 `--hash-scope all` | **0 violations / verdict=PASS**（valid_01/02/03 + selfprobe + legacy 草案；5 文件 / 93 claims） | `tmp/h02_strict_all.json` |
| `legacy-86.anchor.draft.md`（H-05，只读） | **0 violations** | `tmp/legacy86_draft_check.json` |
| 绝对路径自指（动态探针） | **L-08 命中**（`/claims/0/evidence/0/ref`） | `tmp/abs_self_probe_result.json` |
| 红先证 GREEN / RED | exit 0 / exit 1（`L-01@/claims/0/authority` 命中） | `red_first.json` |
| body_hash 两跑（改正文变 / 改块不变） | 变 / 不变 | `red_first.json.body_hash_proof` |
| mismatches | 0 | `evidence_check.json` |

---

## 五、三值状态

| 项 | 状态 | 说明 |
|---|---|---|
| H-01 交付物 | **已就位（P1+P2+P1-1 后）** | schema（14 项必填）/ 4 合法 + 22 非法 fixture / 工具 / 证据齐 |
| H-01 任务 | **未闭合（待复审）** | 待 GL-0 集成 + GN-004 复核；叶不越级宣称 |
| A-C1-01 | **证据具备，待 W3 复审** | 4/4 合法通过 |
| A-C1-02 | **证据具备，待 W3 复审** | 22/22 精确拒绝 |
| A-C1-03 | **不属本叶** | 归 C-HSG-15 / H-06（L2/L3 永不 SUPPORTED） |
| C-HSG-2 | **未闭合** | 需 GN-004 + 人类；正式 public 落位 = CH-HSG-2（未批） |

> **P1 清障（2026-10-30，同一 `task_id` 续接）**：新增必填 `asserted_at`；notary 派生字段拒收；legacy archived 强并入 `anchor/v1`（`valid_03`）；L-04/L-08 **显式谓词**归档豁免（活跃不放宽，4 条反例）；L-07 词边界 + 合法词表。P-1 已由 H-04 R-1′ 解决，P-2/P-3 由 P1-5=A 解决（见 `PROPOSAL.md` 裁决结果）。

> **W2 P2 清障（2026-10-30，同一 `task_id` 续接）**：① `is_archived_legacy` 增 `claim_type ∈ {closure,evidence}` 门（craft 反例 → L-08）；② L-07 `_` 不作词字符（`TODO_value`/`foo_PLACEHOLDER`/`my_TBD_here` 命中；`legacy_placeholder` 不误报）；③ `valid_03` 改用仓库真实 `.anchors/` ref + 真实 sha256（`tmp/p2_3_ref_hashes.json`）。见 `REPORT.md §十一`。

> **H-02 集成修正（同一 `task_id` 续接）**：valid_01/02 的 evidence 改为**冻结 payload** `fixtures/evidence_payload_a.json` / `_b.json`（真实 sha256，`valid_02` 的 `valid_until.dependency` 同步），避免 `REPORT.md` / `red_first.json` 更新导致 L-03 假红；H-02 严格 `--hash-scope all` → 0 violations（`tmp/h02_strict_all.json`）。见 `REPORT.md §十二`。

> **P2 文档一致性清理（同一 `task_id`，仅文档）**：关闭 **R-12 / P-6**——H-04 模板已含 `asserted_at`（L15/L53/L90/L105，14 字段），模板实例 0 violations；原文保留为历史并加〔更正〕注。计数当时统一为 3 正 / 20 反（§十 的 15/15 标注为 P1 批次口径）；**P1-1 后为 4 正 / 22 反**。见 `REPORT.md §十三`。

> **G-HSG-W2 P1-1 L-08 同名路径修复（同一 `task_id`）**：`self_ref_reason` 删除 `endswith("/" + base)` 后缀匹配——**同名不同路径不再判自指**；self 仅限 `#anchor`/`self`、裸 basename 等于自身 basename、或 ref == 自身 repo 相对路径。新增正例 `fixtures/selfprobe/REPORT.md`（引用 `fixtures/other/REPORT.md`）与两条反例（自身路径 / 裸 basename）。计数更新为 **4 正 / 22 反**；`legacy-86.anchor.draft.md` 0 violations。见 `REPORT.md §十四`。

> **W3 前置 P2 小修（同一 `task_id`）**：`self_ref_reason` 增加**绝对路径归一化**（`doc_abs` 参数）——仓库内绝对路径解析后等于当前文档绝对路径 → 判 self（补 P1-1 后漏报）；裸 basename / repo 相对全等 / 同名不同路径逻辑不变。动态反例 `tmp/abs_self_probe.md` → `L-08@/claims/0/evidence/0/ref`（`tmp/abs_self_probe_result.json`）；默认仍 4/4 + 22/22；legacy 草案 0 violations。见 `REPORT.md §十五`。

未闭合项：`REPORT.md §七` R-1~R-12；**R-1、R-12 均已关闭**（R-1 = H-04 R-1′；**R-12 = H-04 模板已含 `asserted_at`，2026-10-30 更正关闭**，见 `REPORT.md §十三` / `PROPOSAL.md` P-6）；其余见 §七。
