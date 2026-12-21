# CH-HSG-1 1.1.0 · 回滚方案（契约 + 已迁移数据）

> 场景：1.1.0 落 public 后需回退，或迁移后需恢复旧 id。

---

## 一、契约回滚（schema）

1. `public/schema/governance_event_log/governance_event_log.schema.json` 删除（回到 1.0.0 现状，若 1.0.0 仍在根级则无需恢复）；
2. 撤销 `CHANGELOG.md` 条目；
3. **重建 manifest**（`schema_sha` 回到 1.0.0）→ `generation+1` + `validate_manifest.ok`。

## 二、数据回滚（id）

两种模式（`ch1/migration/tools/rollback_migration.py`）：

| 模式 | 命令 | 代价 |
|---|---|---|
| A 备份还原 | `--backup events.<ts>.jsonl --manifest-backup events.manifest.<ts>.json --execute` | 丢失备份后新增事件；ledger sha 校验 + manifest 还原/校验 |
| B 反向映射 | `--reverse-map --execute` | 保留迁移后新增；`unmapped>0` 拒绝写盘；manifest 重建 `prev+1` |

- 备份位置：`test_reports/f37/hsg/ch1/migration/backup/`（本次迁移：`events.20261103T041828+0800.jsonl` + 对应 manifest）。
- 映射：`migration/MAPPING.applied.json`（928 条 new→old）。

## 三、回滚后必查

| # | 检查 | 期望 |
|---|---|---|
| 1 | `sha256(events.jsonl)` | 模式 A = 备份 sha；模式 B = 旧 id 集合恢复 |
| 2 | `validate_manifest(...).ok` | true |
| 3 | `manifest.schema_sha` | 与当时 public schema 一致 |
| 4 | B7 `_integrity_gate` | `("ok","")` |
| 5 | 严格 uuid 校验 | 模式 A 恢复为 928 非法（预期）；模式 B 全合法（id 已迁走再反解？注意 B 是恢复旧 id → 928 非法，属预期） |

> 注：回滚到旧 id 后，严格 uuid 校验必然再出现 928 非法——这是「契约与历史」的已知差异，属预期而非故障。

## 四、陈旧引用（不随回滚改写）

`test_u1_read_side.py:153`、`leaf-L2.md:109`、两份 `bridge_*.log`：仅登记。
