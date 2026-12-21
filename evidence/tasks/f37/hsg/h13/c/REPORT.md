# f37 · Homura-s-gun · H-13c 真实快照生产者（含 archive additive，叶级证据）

> **叶**：H-13c（W6 / ui-data/1）；本轮为同 `task_id` 续接的 **P0 archive 扩展**。**性质**：叶级证据，不宣称 W6 / F37 闭合；未启动 dev、未触碰共享核/桥/b7/public、未写 `.anchors`、未提交 git；GN-004 与人类复核未发生。
> **状态**：叶级自测 **PASS**（`selfcheck.ok=true`、`validate_result.ok=true`（96 项）、`red_first.verdict=RED_CONFIRMED`（13/13））；task_id 当前不可判定（由 GL-0 捕获/沿用原 H-13c ID 回填）。

## 一、实现与产物

| 产物 | 路径 |
|---|---|
| 生产者（含 archive 投影） | `modules/模块13_Homura-s-gun锚点契约/ui/live_snapshot.py` |
| 真实快照（H-13a 消费） | `modules/模块13_Homura-s-gun锚点契约/ui/snapshots/live_snapshot.json` |
| 证据副本（字节一致） | `test_reports/f37/hsg/h13/c/live_snapshot.json` |
| 只读哈希（前/后/校验） | `h13/c/integrity_before.json` / `integrity_after.json` / `integrity_check.json` |
| 红先证 | `h13/c/red_first.json` |
| 器械自检 | `h13/c/selfcheck.json` |
| 独立复算 | `h13/c/validate_snapshot.py` → `validate_result.json` |

```text
python modules/模块13_Homura-s-gun锚点契约/ui/live_snapshot.py
python modules/模块13_Homura-s-gun锚点契约/ui/live_snapshot.py --red
python test_reports/f37/hsg/h13/c/validate_snapshot.py
```

## 二、真实数据与计数

| 输入（全部只读） | 事实 |
|---|---|
| `.anchors/*.json` | **86** legacy 锚点；目录 **87** 文件（+ `.gitkeep`） |
| `events.jsonl` | **10161** 有效 JSON 行（构建时水位；H-05 基线 10158） |
| H-05 `legacy_classification.json` | 86 行，桶 **62 / 12 / 12**；状态 **74 / 8 / 4** |
| H-05 `legacy-86.anchor.draft.md` | 1 块、**86** claims，全 `archived` / `authority=none`；证据 SHA256 与文件逐一相符 |
| H-05 `integrity_before.json` | 87 文件 SHA256 基线；本轮前后与基线**完全一致** |

- `counts = {active:0, archived:86, total:86}`；`status_note="无活跃锚点 / 归档 86"`。
- legacy **未**冒充 active：遇到 `anchor/v1` 活跃 claim 时生产者直接 `ACTIVE_CLAIM_UNSUPPORTED` 拒绝（红用例已证）。

## 三、archive additive 结构（`archive.mode=archive`）

| 字段 | 值 |
|---|---|
| `archive.total` | **86** |
| `archive.buckets` | `legacy_placeholder=62 / legacy_open=12 / legacy_unbacked=12` |
| `archive.status_counts` | `当前不可判定=74 / 未闭合=8 / 已闭合=4` |
| `archive.clusters` | **1 簇**：`f37/b7::closure`，members **86**（未造 scope）；簇内 `status_counts` 74/8/4、`bucket_counts` 62/12/12 |
| `archive.claims` | **86** 条：`id / anchor_id / generation / scope / claim_type / status=archived / content_hash / asserted_status / bucket / source_file / evidence_ref / evidence_hash` |
| `archive.root` | `sha256:2f0ed1154a0009326f2eafa21281de30c0c45ca8f3fe28ac9e7c2185d6ea699c` |

- **archive root ≠ active root**：active（0 活跃）仍为 H-07a 空集根 `sha256:e3b0c442…b855`。
- `archive.root` = H-07a `MerkleDAG`（按 `anchor_id,generation`）对 86 archived leaves 计算，并与 `merkle_root` 互验；leaf payload = `(content_hash, generation, scope, status)`。
- `content_hash` 取源 `.anchors/<file>` 的真实字节 SHA256（= H-05 evidence_hash，运行时逐一复核）；不另造哈希、不改 H-07/H-08 算法。
- 归档叶子固定 `status=archived`、`authority.kind=none`、`provenance=structured`；簇状态由 H-07a `StateVectorFolder` 求得（archived 不进入活跃支持集 ⇒ `(I,V,C,S)=unknown`），**不产生 SUPPORTED**。

## 四、五视图覆盖（archive.views，root 均为 archive.root）

| view | nodes | edges | anchor 节点 | 其它节点 | omitted |
|---|---:|---:|---:|---|---:|
| constellation | 87 | 86 | 86 | cluster 1 | 0 |
| task | 88 | 87 | 86 | scope 1 + cluster 1 | 0 |
| evidence | 173 | 172 | 86 | cluster 1 + evidence 86 | 0 |
| time | 87 | 171 | 86 | cluster 1（+85 条 at_time 边） | 0 |
| responsibility | 88 | 173 | 86 | owner 1 + cluster 1 | 0 |

- 五视图均非空壳，各含 **86** 个 anchor 节点；anchor/cluster 标签为 `closure / legacy / none`，**无 `active`**。
- 生成方式：H-08 `group_leaves` 真实分组 + H-07a `StateVectorFolder`/`MerkleDAG` + H-09 `views.registry.build_view(...).to_dict()` 原样输出；`budget=128` 确保 86 全部展开（omitted=0）。
- active `views` 保持诚实空态（0 活跃 ⇒ `nodes=[]`），`push` 为 H-09 单行 `OK | status=nominal`；H-13a 在 `source=archive` 时消费 `archive.views`。

## 五、只读证据（本轮前后不变）

| 证据 | 值 |
|---|---|
| `.anchors` 文件数 | 87（前后一致） |
| `.anchors` 树摘要 | `2e727afb88d827248260783cceb2f614bcff24d59cdf2329c04549178c82a4b4` |
| `.anchors` vs H-05 基线 | **完全一致**（`h05_anchor_baseline_match=true`） |
| 账本 SHA256（本轮构建时） | `5ec3fe60fcb31e4b12744afced06a81d5aa8065c4b45df5b82131cc5e40be011`（5064077 B / 10161 行）；前后不变 |
| 写 `.anchors` | **0 次** |

## 六、红先证（13/13 拒绝且码匹配；GREEN 两跑除 generated_at 等价）

| case | 预期拒绝码 | 实测 |
|---|---|---|
| missing_anchor_file | `ANCHOR_COUNT_MISMATCH` | 命中 |
| mutated_anchor_file | `ANCHOR_HASH_DRIFT` | 命中 |
| active_claim_injected | `ACTIVE_CLAIM_UNSUPPORTED` | 命中 |
| classification_count_mismatch | `CLASSIFICATION_COUNT_MISMATCH` | 命中 |
| classification_bucket_mismatch | `ARCHIVE_BUCKET_MISMATCH` | 命中 |
| classification_status_mismatch | `ARCHIVE_STATUS_MISMATCH` | 命中 |
| draft_claim_missing | `DRAFT_CLAIM_COUNT_MISMATCH` | 命中 |
| draft_claim_active | `DRAFT_NOT_ARCHIVED` | 命中 |
| draft_scope_missing | `ARCHIVE_SCOPE_MISSING` | 命中 |
| draft_claim_type_invalid | `ARCHIVE_CLAIM_TYPE_INVALID` | 命中 |
| draft_evidence_hash_mutated | `DRAFT_EVIDENCE_HASH_MISMATCH` | 命中 |
| ledger_missing | `LEDGER_UNREADABLE` | 命中 |
| ledger_bad_json | `LEDGER_INVALID_JSON` | 命中 |

红用例只操作 `h13/c/red_tmp/` 下真实数据副本，跑完即删。

## 七、器械自检与独立复算

- `selfcheck.ok=true`：87 文件 / 86 JSON / 86 唯一 id；账本 10161 行；分类 86 行且桶/状态精确；草案 1 块 86 claims；archive total 86 / claims 86 / 1 簇覆盖 86；五视图非空且各 86 anchors；archive root ≠ 空集根；无 `active` 标签；无 `SUPPORTED`；前后哈希不变。
- `validate_snapshot.py`：**96** 项独立复算全绿（schema/counts/seq/source/active 空视图/push/archive 字段/86 claims/桶与状态/证据哈希/真实分组/archive root 用 MerkleDAG 复算/archive root ≠ active root/五视图覆盖/无 active 标签/无 SUPPORTED/红先证/哈希）。
- `seq` 可复算：`provenance.ledger` 记录构建时的 `bytes/sha256/rows`；校验器按该前缀字节复算 SHA256 与行数，并确认账本 append-only 未缩短。

## 八、未闭合 / 风险

1. **叶级 PASS ≠ W6/F37 闭合**：GN-004 / 人类签收 / H-13d 验证未发生。
2. **archive 是只读投影，不是活跃状态**：UI 必须显示「归档（非活跃）· 86」；不得把 archive 当成 live。
3. **archived 状态向量为 unknown**：H-07a 依据 I5/inactive 语义不把 archived 计入支持集；archive 簇/节点状态如实为 `unknown`，不代表当前有效。
4. **content_hash 口径**：archive leaf 的 `content_hash` = 源文件字节 SHA256（真实、可复核），不是重新计算的 claim 正文哈希；已在 `provenance.archive_leaf_mapping` 明示。
5. **seq 随账本增长**：本轮 10161（H-05 基线 +3）；快照记录构建时前缀哈希，账本后续 append 不影响复算。
6. **legacy 正式化未发生**：仍为 `archived / authority=none`；进入活跃集须人类批准 + Homura + `anchor_validate`。
7. **task_id 当前不可判定**：本叶未从 `task` 工具返回捕获自身 ID；应按 **同 ID 续接（勿新建叶）** 由 GL-0 沿用原 H-13c task_id 回填。
