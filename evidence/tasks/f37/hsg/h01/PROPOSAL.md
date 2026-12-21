# H-01 · 提案（交 GL-0；本叶不直写四锚 / 他叶写面）

> 依据：H-01 明确要求“若认为四锚需要改动（如 spec §5.1 示例字段不一致）→ 不直写，在 `PROPOSAL.md` 列出提案交 GL-0”。
> 本文件只提提案；**未修改** `spec.md` / `topology.md` / `tasks.md` / `checklist.md` / H-04 的 `templates/anchor_doc_template.md`。

---

## P-1（**建议必裁**）H-04 模板顶层 `schema_path` 与 `anchor/v1` 顶层 `additionalProperties:false` 冲突

| 项 | 内容 |
|---|---|
| 位置 | `modules/模块13_Homura-s-gun锚点契约/templates/anchor_doc_template.md` **L35**（块内 `"schema_path": "test_reports/f37/hsg/h01/draft/anchor.schema.json",`）；相关表述 L4（“**只引用**该路径”） |
| 现象 | H-01 任务与 spec §5.1 示例顶层只有 `schema` / `scope` / `claims`；本叶 schema 对顶层 `additionalProperties:false`。以模板块直接校验 → `L-01 @ /schema_path`（已由 `fixtures/invalid_L01_top_extra_field.md` 固化）。 |
| 建议 | **从 anchor 块内删除 `schema_path`**；schema 路径留在**正文**（模板 L4 已写“schema 依据：…”，足够）。理由：① 块是机器接口，`schema` 判别符已唯一确定契约；② 避免 schema 路径随环境/分支漂移进数据；③ spec §5.1 示例本来就没有该字段。 |
| 备选 | 若坚持块内携带 schema 路径 → 须把 `schema_path` 加进 `anchor/v1`（可选字段）并同步 spec §5.1/§5.2 + CH-HSG-2 草案；但这会让契约自我引用，**不推荐**。 |
| owner | H-04（模板写面属 H-04）；本叶无权改。GL-0 裁决/转达。 |
| 影响 | 不改则 H-04 模板产出的块**必然**被 schema / H-02 validator 判 L-01，形成“模板合法但校验必红”的结构性错配。 |

---

## P-2（建议）spec §5.2「必填」清单漏列 `supersedes / status / body_hash`

| 项 | 内容 |
|---|---|
| 位置 | `.trae/specs/f37-homura-s-gun/spec.md` **L226**：`- 必填：id / scope / subject / claim_type / asserted_status / asserted_by / generation / evidence / authority / valid_until / provenance。` |
| 现象 | 同文件 §5.1 示例（L202–L222）**含** `supersedes` / `status` / `body_hash`；§六 11 条硬规则第 1 条（L295）也列了 `supersedes`。清单与示例/规则不一致，且缺 `body_hash` 与 `status`，而 I7 依赖 `body_hash`、生命周期依赖 `status`。 |
| 建议 | 把 L226 改为：`id / scope / subject / claim_type / asserted_status / asserted_by / generation / supersedes / status / body_hash / evidence / authority / valid_until / provenance`（与 schema 13 项 required 逐字一致）。 |
| 理由 | 单一真相源：schema required ↔ spec 必填 ↔ 11 条硬规则必须同集；否则 H-02/H-03a 会按不同清单实现。 |
| owner | GL-0（四锚正文）。 |

---

## P-3（建议）spec §4.1 claim 结构含 `asserted_at / basis_key`，但 §5.2 必填与 schema 均无

| 项 | 内容 |
|---|---|
| 位置 | `spec.md` **L129**：`claim{asserted_status, asserted_by, asserted_at, basis_key}` |
| 现象 | §5.2 必填清单、§5.1 示例、11 条硬规则、H-01 任务字段表均不含 `asserted_at` / `basis_key`；schema `additionalProperties:false` 会拒绝这两个字段。`asserted_at` 与 `authority.decided_at` 的职责边界也未说明。 |
| 建议（择一，交 GL-0 裁） | **(a) 收敛口径（推荐）**：在 §4.1 注明“MVP 的 claim 不落 `asserted_at`/`basis_key`；断言时刻取 `authority.decided_at`（或 L0 事件时间），basis 由 evidence 集合表达”。不改 schema。**(b) 扩字段**：schema 增**可选** `asserted_at`（date-time）/`basis_key`（string），同步 §5.2 与 CH-HSG-2 草案。 |
| 理由 | (a) 最小改动、避免与 `authority.decided_at` 双时间源；(b) 若确需区分“断言时刻 vs 认证时刻”则必须显式建模，不能只写在实体图里。 |
| owner | GL-0（spec + 决策）；若选 (b)，H-01 续接同 `task_id` 改 schema。 |

---

## P-4（低优先）`authority.kind = none` 的 actor / decided_at 约定未在 spec 写明

| 项 | 内容 |
|---|---|
| 位置 | `spec.md` §5.2（L227–L228）只写“`authority` 是认证者（human/gn004/rule_engine）”，未给 `none`（未认证）形态 |
| 现象 | 未认证 claim（如 `status=unverified`、未闭合草案）需要一个显式“无权威”表达；schema 允许 `none`，但 `actor` / `decided_at` 仍必填。 |
| 建议 | 在 spec §5.2 补一句：`authority.kind=none` 时 `actor="none"`、`decided_at` 记录**声明时刻**（非认证时刻）；或明确由 H-02 错误码文档固化。 |
| 理由 | 避免各写入方对 `none` 各写一套（空串/null/省略），也避免 `actor` 用 `pending` 之类自由文本。 |
| owner | GL-0（spec）或 H-02（校验器文档）。 |

---

## P-5（低优先）spec §6.2 L-05 与 schema `required` 的重叠措辞

| 项 | 内容 |
|---|---|
| 位置 | `spec.md` **L276**：`| L-05 | 闭合无 valid_until |` |
| 现象 | schema 把 `valid_until` 设为 required，因此“缺失”在结构层已是 L-01；L-05 的独立价值在于**语义标签**（闭合不得永久有效）与 fix 指引。措辞未说明优先级，易导致 H-02 两处重复/不一致。 |
| 建议 | 在 §6.2 表后加注：`L-05 与 L-01 在“字段缺失”上重叠；实现约定 = 闭合类缺时效优先报 L-05（语义标签），结构缺失仍由 L-01 兜底；不得因此放宽 schema。` 与本叶 `REPORT.md §三 R-2` 同口径。 |
| owner | GL-0（四锚正文）。 |

---

## 无其它提案

- `scope` 字符串格式与 `scopes.yaml` 的 `scope_string_form` 一致（含 `@environment` 与扁平短形/别名），**无需**在 spec 增改。
- 文档级唯一块、`additionalProperties:false`、`body_hash` 剔除整块口径与 spec §5.1/§5.2/I7 一致，**无需**改动。

---

## 人类裁决结果（2026-10-30 W1 P1 清障；不重开）

| 提案 | 裁决 | 落地 |
|---|---|---|
| **P-1**（H-04 模板顶层 `schema_path` 冲突） | **已解决**——由 H-04 R-1′ 处理（模板去掉块内 `schema_path`） | 本 schema 顶层保持 `additionalProperties:false`；`fixtures/invalid_L01_top_extra_field.md` 保留为拒绝证据。H-04 写面不由本叶改。 |
| **P-2**（spec §5.2 必填漏 `supersedes/status/body_hash`） | **已解决**——P1-5=A 顺带补齐 §5.2 必填集（`status / supersedes / body_hash / asserted_at`） | spec L228 已为 14 项；schema `required` 同步为 14 项。 |
| **P-3**（claim 含 `asserted_at/basis_key`，schema 无） | **已按 P1-5=A 解决**——`asserted_at` **进声明块且必填**；`basis_key / content_hash / created_at / updated_at / closed_at` 为 **notary 派生，不进块**（写入即 L-01） | schema 增加 `asserted_at`（date-time）；不添加 `basis_key`，由 `additionalProperties:false` 拒绝。 |
| **P-4**（`authority.kind=none` 的 actor / decided_at 约定） | **未单独裁**，但 legacy=B 已给出归档形态 `{kind:none, actor:"none", decided_at:<asserted_at>}` | 本叶按此约定实现/示例（`valid_03_legacy_archived.md`）；活跃 claim 的 `none` 仍由 L-04 拒绝。 |
| **P-5**（L-05 与 schema required 重叠的措辞） | **未单独裁**；实现口径不变（闭合类缺时效报 L-05，L-01 兜底并存） | `REPORT.md §三 R-2` + manifest `allow_extra_rules=["L-01"]` |

> 结论：**无新增提案**；本轮只按裁决更新 schema / fixture / checker，四锚正文未由本叶改动。

---

## P-6（新发现 · 交 GL-0 → H-04）H-04 模板块缺 P1-5=A 新增的必填 `asserted_at`

> **状态：已关闭（2026-10-30 更正）**——H-04 模板已补 `asserted_at`（L15 声明字段 14 项与 schema `required` 一致；L53 块内字段；L90 字段说明；L105 正式化清单），模板实例校验 **0 violations**。以下为提出时的原文（历史保留，不改写事实）。

| 项 | 内容 |
|---|---|
| 位置 | `modules/模块13_Homura-s-gun锚点契约/templates/anchor_doc_template.md` **L48–L51**（提出时块内只有 `asserted_by {kind, actor}`，无 `asserted_at`）；字段说明表 L87 起亦无该行 |
| 现象 | P1-5=A 已把 `asserted_at` 定为声明块**必填**（spec L228/L230；schema `required` 14 项）。以模板块（替换占位符后）校验 → `L-01 @ /claims/0/asserted_at`。 |
| 建议 | 模板块在 `asserted_by` 后加 `"asserted_at": "<ISO-8601-date-time>"`，字段说明表补一行；并注明与 `authority.decided_at` 分离。示例可参考本叶 `examples/valid_document.md`。 |
| 理由 | 否则 H-04 模板与 H-01 schema/H-02 validator 结构性错配（同 P-1 类型），首份正式锚点即被拒。 |
| owner | H-04（模板写面）；GL-0 转达。 |
| **关闭证据** | H-04 模板 L15 / L53 / L90 / L105 均含 `asserted_at`；模板实例校验 0 violations（见 `REPORT.md §十三`）。 |
