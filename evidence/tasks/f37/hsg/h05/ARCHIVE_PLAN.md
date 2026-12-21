# H-05 · `.anchors` 归档与封存方案（ARCHIVE_PLAN.md）

> **性质：方案 + 未执行的封存脚本说明。本任务只做只读分类；不写 `.anchors`、不写账本、不删历史。**
> 三桶分类结论见 `legacy_classification.json` / 本目录 `REPORT.md`；文档级归档草案见 `legacy-86.anchor.draft.md`。

## 1. 目标与不变量

| 项 | 约定 |
|---|---|
| 目标 | 将 86 个 legacy 锚点收敛为一份文档级 `anchor` 块（`legacy-86.anchor.draft.md`），并把 `.anchors/` 降为**只读封存归档** |
| 不变量 | I11：不重写账本、不删历史；legacy 只做一次性分类/隔离，不重新声明成新状态（spec §6.4 硬规则 9） |
| 写权限 | `.anchors/**` 的归档写 = **人类授权窗口内的单次写**；本任务脚本默认 dry-run 且拒绝写 |
| 不删除 | 不 `rm`、不移动、不覆盖 `.anchors` 下任何文件；封存通过 tombstone 事件表达 |

## 2. 封存（archive）流程

1. **只读分类（已完成）**：`tools/classify_legacy.py` 产出 `legacy_classification.json`（62/12/12=86）。
2. **人类复核**：人类批准分类表与 `legacy-86.anchor.draft.md`（A-C5-01 / C-HSG-6）。
3. **完整性快照**：封存前对 `.anchors/**` 全部文件 + `events.jsonl` 取 SHA256（`integrity_before.json` 同口径）。
4. **人类授权窗口（单次写）**：
   - 由人类提供 token（`HW-YYYYMMDD-XXXXXX`）；
   - 运行 `tools/seal_anchors.py --human-window <token> --apply --allow-write`；
   - 脚本**只生成** `anchor.archived` tombstone 事件 JSONL 到 h05 输出目录，供 U1 在窗口内单写；
   - `seal_anchors.py` 自身**永不删除/修改** `.anchors/**`，**永不写账本**。
5. **目录只读化**：由人类窗口对 `.anchors/` 施加只读 ACL/属性；本任务不执行。
6. **封存后快照**：再取一次 SHA256；若只读化不改变文件内容，则哈希应与封存前一致。

### tombstone 事件

```json
{
  "event_type": "anchor.archived",
  "anchor_id": "<anchor id>",
  "source_file": ".anchors/<file>.json",
  "file_sha256": "<sha256>",
  "tombstone": true
}
```

- `anchor.archived` 是**状态迁移声明**，不是删除；文件中数据仍可读。
- 事件由 U1 单写者追加（append-only），不重写历史行。

## 3. 恢复（reopen）流程（可恢复性证明）

```text
archived --(anchor.reopened + 新 generation + 回放事件)--> active
```

1. **重新读取归档**：从 `.trae/documents/archive/anchors/legacy-86.anchor.md`（或本目录 draft 经正式化后的版本）读取声明块与 `.anchors/*.json` 原文。
2. **追加 `anchor.reopened` 事件**：指明 `anchor_id`、`generation`、恢复原因、授权人。
3. **新 generation**：`generation + 1`，`supersedes` 指向被 archived 的 generation；禁止覆盖旧世代。
4. **回放事件**：把封存期间冻结的相关账本事件按顺序回放，重建状态向量。
5. **重新校验**：`anchor_validate` 通过（L-01~L-08）后才允许重新进入活跃集；`authority ∈ {human, gn004}`。
6. **目录解封**：人类窗口移除只读属性（如有）。

恢复不依赖隐藏状态：归档块 + 账本事件 + tombstone/reopened 三方可独立复算。

## 4. 回退

| 阶段 | 回退 |
|---|---|
| 分类 | 只读，无产品改动；删 h05 产物即可 |
| 人类未批准 | 不进入封存窗口；`.anchors` 原样 |
| 窗口写失败 | tombstone 事件未落账；`.anchors` 未改；重试或放弃 |
| 恢复失败 | 归档块与原文均在；`anchor.reopened` 可不写，保持 archived |

## 5. 禁止事项

- 禁止把 `legacy-86.anchor.draft.md` 当作已生效声明：它是 `status=archived` 的只读归档草案，`authority.kind=none`（不产生 SUPPORTED），仅在 H-01 archived-legacy 豁免下通过 L-04/L-08；须人类批准分类表 + Homura 正式化后才可进入活跃集。
- 禁止宣称 940/995 已治愈：写侧 `CH-HSG-1` 未批，本次仅只读归因。
- 禁止在无人类 token 时运行 apply；`seal_anchors.py` 缺失 token 直接退出码 2。
- 禁止删除 `.anchors` 历史文件或重写账本行。
