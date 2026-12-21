# v2_chain 组级契约（GL-V2 · anchor-header/v2 双读链）

> 【强制召回块】本节点已逐字召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）skill；本文件继续向下传递该召回块，未召回者不得执行。

- 版本：v0（2026-11-19）｜owner：GL-V2（v2_chain 组级 lead）
- 性质：**组级接口冻结**（叶必须按此实现；变更须 lead 同意并回写本文件）。**不是完成声明**。
- 前提事实（已核对，不再重开）：
  - 契约已由 Geass 落 `public/schema/anchor/anchor_header_v2.schema.json`、`anchor_relations.schema.json`、`change_record.schema.json` 1.1.0（证据 `full_authorization/geass_landing/**`）。
  - v1 契约（`anchor_header.schema.json`）字节冻结，不改。
  - 44 篇 `test_reports/f37/hsg/h14/documents/*.md` **禁止修改**；本组只读。
  - `audit_generator` 已内建 v2 双读（`SCHEMA_TAGS` / `relations` 解析 / v2 gate），但其 v2 结论目前为 `UNDECIDABLE`（语料仍是 v1）——如实登记，不得伪装为 v2 已审计。

---

## 0. 冻结基线（不得偏离）

| 项 | 事实 |
|---|---|
| v1 载体 | `anchor-header/v1`（14 必填 claim 字段，`additionalProperties:false`，**无 relations**） |
| v2 载体 | `anchor-header/v2`（claim 与 v1 **同构**，唯一新增可选 `relations[]`，`maxItems=8`） |
| relation item | `{type ∈ supersedes|refines|depends_on|supports|contradicts|implements, target=claim id, target_generation?, unresolved?}`，`additionalProperties:false` |
| 方向 | source（当前 claim）→ target（claim id）；**不是** document path / subject / scope |
| `supersedes` 字段 | 仍是代际修正权威字段；relations **不得复制**同一条 supersedes 边 |
| v1 投影 | v1 文档的 relations **必须**为 `[]`（不得出现在输出） |
| 现有快照 | `hsg-real-snapshot/v1`；44 篇 v1 语料；oracle pin `h14/g/oracle_frozen.json`；audit `anchor_audit/full44/state44.json` |
| Merkle root | leaf payload = `(content_hash, generation, scope, status)`；**不含 claim**（因此补 claim 不改 root） |
| fold 语义 | `core/fold.py` **不改**（relations 只进 views 边，不参与 fold/state/critical） |

---

## 1. 叶 A · declaration 层（extractor + validator）

写面：`extractors/header_declared.py`、`validators/anchor_validate.py`、`v2_chain/tests/**`（本叶测试文件）。

### A.1 extractor（`header_declared.py`）

只做**捕获层**扩展，不新增判官逻辑：

- 新增常量 `HEADER_SCHEMA_V2 = "anchor-header/v2"`，`HEADER_SCHEMAS = (HEADER_SCHEMA, HEADER_SCHEMA_V2)`。
- `DeclaredDoc` 新增只读属性 `is_v2 -> bool`（`schema_value == HEADER_SCHEMA_V2`）。
- 新增模块函数 `claim_relations(claim, schema_value) -> tuple[dict, ...]`：
  - `schema_value != HEADER_SCHEMA_V2` → 返回 `()`（v1 投影 `[]`，**不猜、不补**）；
  - `claim["relations"]` 非 list → 返回 `()`；list 内仅保留 dict 项，**原样保留**（不复制字段、不规范化、不截断）。
- `scan_blocks` / `compute_body_hash` / AH-POS 判定 / `MAX_*` 全**不改**（v1 字节兼容）。
- `to_dict()` **不改**（避免下游 exact-dict 断言漂移）。
- 捕获层**不拒绝** v2：schema 判定归 validator。

### A.2 validator（`anchor_validate.py`）

**按 header `schema` 选校验器**：

- `schema == "anchor-header/v2"` → 用 `public/schema/anchor/anchor_header_v2.schema.json`；
- `schema == "anchor-header/v1"` → 用现有 `anchor_header.schema.json`（行为不变）；
- 缺失/未知 → 沿用现有 v1 路径（const 不匹配 → `AH-SCHEMA`）。

v2 额外校验（全部纳入 **`AH-SCHEMA` 主码**，不新造结构码）：

1. v2 header 14 字段 + relations 子结构：用 public v2 schema 校验；
2. **反漂移双校验**：每个 `relations[j]` 再用 public `anchor_relations.schema.json` 校验一次；两处任一失败均记 `AH-SCHEMA`（pointer 精确到 `/claims/{i}/relations/{j}/...`）；
3. `maxItems=8` 由 schema 覆盖；
4. v1 header 携带 `relations` → **`AH-SCHEMA`**（v1 schema `additionalProperties:false` 自然命中；不得放行）。

v2 **语义**校验（新码，冻结）：

| 码 | 条件 | pointer |
|---|---|---|
| `L-10` | `target == 当前 claim.id`（自引用） | `/claims/{i}/relations/{j}/target` |
| `L-10` | `type=="supersedes"` 且 `target == claim.supersedes`（复制权威 supersedes 边） | `/claims/{i}/relations/{j}` |

- `L-10` 仅对 **v2** header 生效；v1 + relations 一律 `AH-SCHEMA`。
- message 必须含稳定 token：`relation_self_reference` / `relation_duplicate_supersedes`。
- `FIX_TEXT["L-10"]` 必须登记。
- 规则号 / pointer 稳定：不得把上述归并为无 pointer 的泛化错误；不得改动既有 L-01..L-08 / AH-* 的 pointer 形状。

**schema 装载**（add-only 观测）：

- `Context` 新增 `header_v2_validator`、`relations_validator`、`header_v2_schema_path`、`header_v2_schema_sha256`、`relations_schema_path`、`relations_schema_sha256`（缺失 → `UsageError` fail-closed，不静默降级）。
- 输出 payload 新增 add-only：`header_schema_v2: {path, sha256, source}`、`relations_schema: {path, sha256}`。既有字段**不改**。
- archive v1 兼容：`is_archive_path` / `is_archived_legacy_doc` 语义不变；v2 文档走同一路径守卫。

### A.3 验收

- `anchor_validate`：v1 合法 PASS；v2 合法 PASS；v2 结构非法 FAIL（AH-SCHEMA）；v1+relations FAIL（AH-SCHEMA）；自引用 FAIL（L-10 + token）；复制 supersedes FAIL（L-10 + token）；44 篇 v1：`--hash-scope none` 下 `files=44/claims=44/block=0`，默认 `all` 下仅 1 条**既有** `L-03`（f31 evidence 源侧漂移，非本组引入）——**条件闭合**，不得写成无条件 block=0。
- 未知/缺失 `schema`：`AH-SCHEMA` + pointer `/schema`（A2 修正；不落到 claim 字段误导）。
- 红先证：上述每个 FAIL 判据先证明“能红”（反事实断言 `AssertionError`），再绿。

---

## 2. 叶 B · producer + views（`ui/real_snapshot.py` + `views/**`）

写面：`ui/real_snapshot.py`、`views/common.py`、`views/constellation.py`（**仅**关系边必要区段）、`v2_chain/tests/**`（本叶测试文件）。

### B.1 双读与 claim 修复

- `HEADER_SCHEMAS` 双接受：`_refuse_if_invalid` 接受 v1/v2；其他 schema 仍 `HEADER_SCHEMA_INVALID`（detail 带 schema）。
- `make_leaf` 修复：`claim=dict(claim)`（**完整 claim**，不再 `{}`）。
  - 必须验证：44 篇 v1 的 `snapshot.state`/`clusters`/`views` 几何/`root`/`counts` **全部不变**（`claim` 中不含 `origin` 与 `CRITICAL_CLAIM_FLAGS`，故 fold/state/merkle 不受影响；若实测有漂移 = 违约，停手回报 lead）。
- `provenance.leaf_claim_payload`：v1 仍写 `"empty"`（保持 v1 输出不变）；v2 写 `"full"`。

### B.2 快照版本策略（冻结，add-only）

| 语料 | `schema` | 新增字段 |
|---|---|---|
| 全 v1 | `hsg-real-snapshot/v1` | **无**（输出与现状等价，仅 `generated_at` 变） |
| 任一 v2 | `hsg-real-snapshot/v2` | 下列全部 |

v2 新增（顶层，add-only）：

```json
"relations": {
  "schema": "anchor-relation/v2",
  "state": "captured" | "none",
  "items": [
    {"anchor_id": "<claim id>", "claim_id": "<claim id>",
     "relations": [{"type": "...", "target": "...", "target_generation": 1, "unresolved": false}]}
  ],
  "counts": {"total": 0, "resolved": 0, "unresolved": 0, "by_type": {}}
}
```

- `state="none"` = 确有 v2 文档但全部无 relations（**显式 0**，不得写成“确认无关系”的别义）；`state="captured"` = 至少 1 条。
- `items` 只含**真实声明的关系**；不复制 demo、不推导派生边。
- `counts.total` 必须等于所有 `items[].relations` 长度之和。

### B.3 relations → views 边（冻结）

- 在 `views/constellation.py` 内从 `leaf.claim["relations"]` 派生 anchor↔anchor 边（v1 leaf 无 relations → 0 边，44 篇几何不变）。
- 边形状：`GraphEdge(source="anchor:<src>@<gen>", target="anchor:<target>@<target_generation or resolved gen or 0>", kind=<relation.type>, dashed=<unresolved 或 target 未在当前集>, attributes={"relation": true, "unresolved": bool})`。
- 排除：`part_of/at_time/owned_by/evidences/shares_source` 等派生边**不得**由 relations 生成。
- 自引用边不得生成（validator 已拒；producer 侧防御性跳过并计入 invalid → 整轮拒绝，见 B.4）。
- **不得**为 44 篇 v1 增加任何边（v1 视图几何 46/44、47/46、101/228、46/87、50/95 必须不变）。

### B.4 拒绝码（add-only）

- `RELATIONS_INVALID`：v2 claim 的 relations 结构非法（非 list / item 非 dict / type 越界 / target 非字符串或空 / `target` 不匹配 claim-id pattern（拒绝路径形态）/ `target_generation` 非正整数 / `unresolved` 非 bool / len>8 / 自引用 / 复制权威 supersedes 边）。**整轮拒绝**，detail 带 `anchor_id`、`index`、`reason`。
  - reason 枚举（稳定）：`relations_not_list` / `relations_over_max_items` / `relation_not_object` / `relation_type_invalid` / `relation_target_invalid` / `relation_self_reference` / `relation_target_generation_invalid` / `relation_unresolved_invalid` / `relation_duplicate_supersedes`。
  - 与 validator `L-10` 对齐：producer 是 fail-closed 防御闸门，validator 仍是合法性判官；两者对同一非法输入都必须拒绝（不得一边放行）。
- 既有拒绝码语义不变。

### B.5 check_snapshot / oracle

- `check_snapshot` 版本感知：v1 用例断言 `schema == hsg-real-snapshot/v1`；v2 用例断言 v2 且校验 `relations.counts` 自洽、`views.constellation` 含对应边。
- `members` 字段集**不变**（`_EXPECTED_MEMBER_KEYS` 不动）——relations 不进 member，避免 UI/断言漂移。
- 44 篇 `--selfcheck` 必须 `oracle_drift=0`、`audit diff=0`、red-first 全过。
- 不得重钉 `oracle_frozen.json`（除非人类另行授权）；不得改 44 篇。

---

## 3. 叶 C · UI model + 页面（`ui/src/real_model.js`、`ui/src/constellation.js`、`ui/README.md`）

写面：`ui/src/real_model.js`、`ui/src/constellation.js`（**仅**关系/IRPSG 投影必要区段）、`ui/README.md`、`ui/tests/**`（本叶 node 测试）。

### C.1 real_model.js（纯函数，无 DOM/fetch/timer）

- `assertRealSnapshot` 继续接受 `v1|v2`；v2 若带 `relations` 块则校验：`schema=="anchor-relation/v2"`、`state ∈ {captured,none}`、`items` 为数组、`counts.total` 为整数；缺块 → 视为 `state:"none"`（宽容读，不伪造）。
- 新增导出：
  - `relationsOf(snapshot) -> {state, items, counts}`（v1/缺失 → `{state:"none", items:[], counts:{...0}}`）；
  - `memberRelations(member, snapshot) -> [{type,target,target_generation?,unresolved?}]`；
  - `relationSummary(snapshot) -> {total, resolved, unresolved, byType}`（从 relations 块计数，不再从 demo 推）。
- 既有导出一律不删、不改语义（`sourcesOf` 的 v1/v2 双读保留）。
- 不得引入新依赖。

### C.2 constellation.js（最小改动）

- 卷宗 **IRPSG 四区**全部来自真实数据：
  - 身份 = `subject.id` + 所属视图；进展 = `state.S` 分组 pill；依据 = `sourcesOf` + 文档路径（现状保持）；
  - **关联** = 真实 anchor↔anchor 关系数（view 边，排除派生边）+ 可选 demo 关系（**必须**标注“样例”）。
- `objectRelationStats` 保留（排除集与去重语义不变）；真实边经 producer 的 relations 边自然进入。
- v2 无关系：卷宗与统计显示 **`0 条对象关系（v2 未声明关系）`**；不得显示 demo 为真实。
- V3.2 既有交互/视觉/键盘/窄屏不回归；`data-*` 锚点保留。
- 不改 `ui/dist/**`、不重建 React 包（本批只动 plain ESM 页面）。

### C.3 README

- 更新数据契约段落：快照 v1/v2 双读、relations 块、IRPSG 四区来源、demo 与真实的区分。

### C.4 验收

- node 纯函数测试（`node --test`）：v1 快照仍过；v2 快照过；v2 relations 计数/成员关系正确；v2 无关系 → 0；坏 relations 块被拒。
- 现有 `ui/tests/real_model.test.mjs` 与 V3.2 测试**必须仍全绿**（不得修改既有断言以“迁就”新行为）。

---

## 4. 叶 D · evidence / fixture / F40 / 审计

写面：`v2_chain/fixtures/**`、`v2_chain/evidence/**`、`v2_chain/tests/**`（证据脚本）、`v2_chain/REPORT.md` 的“证据”小节（由 lead 汇总，叶只写原始证据文件）。

- **独立 v2 fixture**：`fixtures/staging_v2/` 3 篇构造文档 + `classification.json`：
  - `v2_rel_a`：claim `fixture.v2.a`，`relations:[{type:"supports", target:"fixture.v2.b"}]`；
  - `v2_rel_b`：claim `fixture.v2.b`，`relations:[{type:"refines", target:"fixture.v2.a"}, {type:"depends_on", target:"fixture.v2.zzz", unresolved:true}]`；
  - `v2_norel`：claim `fixture.v2.c`，**无 relations**（显式 0）。
  - 必须真实可验证：`body_hash` 正确（去掉声明块后 body 的 sha256）、evidence 指向真实存在文件且 hash 正确、scope 已注册（`f37/homura-s-gun`）。
  - 生成器 `fixtures/_gen_fixtures.py` 落盘（可复跑）。
- **非法 fixture**（可复用 contract_v2 的形状，但必须是本目录独立文件）：v1+relations、自引用、target 含路径、9 条、relation item 带 `note`。
- **证据矩阵**（全部经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`）：
  1. `anchor_validate` 3 篇 v2 合法 → PASS（block=0）；
  2. 每个非法 fixture → FAIL 且规则/pointer 命中预期；
  3. 44 篇 v1 → PASS 且 `files=44/claims=44`；
  4. producer v2 fixture → `schema=hsg-real-snapshot/v2`、`relations.counts.total>=2`、`views.constellation` 有对应边、未解析目标体现为 unresolved；
  5. producer 44 篇 v1 → `schema=v1`、`oracle_drift=0`、`audit diff=0`、counts 44、views 几何不变；
  6. `audit_generator audit` + `red-first`（v1 PASS；其 v2 结论按实登记 `UNDECIDABLE`）。
- **迁移前基线**：本轮开始前先跑一次 audit_generator（v1 基线）+ 记录 `ui/data/real_snapshot.json` 的 sha256 与 root；迁移后（本轮代码落地后）再跑一次，逐项 diff 如实写。
- **红先证**：每个新判据两跑制（RED=反事实断言必 `AssertionError`；GREEN=通过）；证据落 `evidence/<case>/`。
- **代码级墙**：单案 ≤120s、整轮 ≤300s、stall 30s、资源阈值、finally 清理；不得启 dev/live/核/桥/模型。

---

## 5. 组级禁止面

不写 `public/**`、`.eureka/**`、`.anchors/**`、`.trae/rules/**`、根 `current-note.md`、44 篇、prompt、Cherry；不迁移、不写锚点、不启共享核/桥/dev、不跑 live/model；不改 `core/fold*`、`core/state_vector.py`、`core/merkle.py`、`core/api.py`。越界 → 停手回报 lead（闸门包）。

---

## 6. 组级验收（lead 收口）

1. v1：44 篇 `anchor_validate` **条件 PASS**（`--hash-scope none` block=0；默认 `all` 仅既有 f31 L-03）+ producer `--selfcheck` drift 0 + 快照输出等价（除 `generated_at`）。
2. v2：合法 fixture PASS + 非法 fixture 全 FAIL（规则/pointer 稳定）+ producer v2 快照 relations 可见 + views 边存在。
3. UI：v1/v2 快照均过 `assertRealSnapshot`；v2 关系在卷宗/统计可见；v2 无关系显式 0；demo 不被当真实；V3.2 测试全绿。
4. F40：全部证据经唯一入口；红先证两跑制；四值结论（PASS/FAIL/BLOCKED/UNDECIDABLE）。
5. **迁移前仍需 gate**（登记，不在本组完成）：Homura writer / 真实 `.anchors` 落位、v2 语料迁移（B0/B1）、v2 审计真值（当前 audit v2 = UNDECIDABLE）。
---

## 7. 已知副作用与裁定项（2026-11-19 GN-004 观察后登记）

1. **`make_leaf` claim 修复的语义外溢（需 owner 裁定）**：`leaf.claim` 由 `{}` 改为完整 14 字段后，快照路径不受影响（root 用 raw 文档 hash），但 `core/commitment.canonical_claim_fields` 对同一 leaf 的 commitment 值改变（`{}` → full claim 不同摘要）；`core/rollback` 若将来消费 commitment 需兼容评估。**当前 RollbackEngine 未见生产接线**（GN-004 观察）；本组未测该路径。该修复是“relations 进 views / 不丢 claim”的前提，保留；生产 rollback 接线前须 owner 复核。
2. **UI 证据范围**：`real_model.js` 纯函数 + 静态 pin + V3.2 组件测试（经 F40）已过；`constellation.js` 的 DOM 行为（`paintDossier`/`objectRelationStats`/`relationSummary`）**未执行**（禁 dev/live）。不得声称“UI 四区 DOM 已闭合”。
3. **MATRIX 四值口径**：`adapter_counts`（原始进程四值，含按设计 exit 1 的 6 个期望拒绝案）与 `judgement_counts`（期望满足判定 32/0）**分栏**；不得只引一个数字而不注明口径。
4. **V3.2 测试资源口径**：`run_ui_v3_vitest.py` 采用 `--maxWorkers=1` 以过 1024MB 进程树 RSS 门（只影响并发，不改变 2 files / 6 tests）。
5. **迁移前 gate（仍未完成）**：44 篇 → v2 迁移（B0/B1）、Homura writer / 真实 `.anchors`、v2 审计真值（当前 `UNDECIDABLE`）。
