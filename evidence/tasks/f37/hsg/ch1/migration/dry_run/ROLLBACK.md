# CH-HSG-1 迁移 · 回滚方案（v2，含 manifest 侧车）

> 前提：执行前已按 `PLAN.md §六` 冻结 + 备份（ledger 与 manifest 均逐字节）。
> v2 修正：**manifest 与 ledger 必须一起回滚**（GN-004 阻断点）。

---

## 一、回滚目标

| 文件 | 目标状态 |
|---|---|
| `modules/模块1_治理事件日志/data/events.jsonl` | 迁移前逐字节（sha = `EXECUTION.json.pre.sha256`） |
| `modules/模块1_治理事件日志/data/events.manifest.json` | 与账本一致且 `validate_manifest(...).ok = true`（可用备份还原，或从还原后的账本重建并 generation+1） |

---

## 二、两种回滚模式

### A. 备份还原（推荐，最快）

```text
python test_reports/f37/hsg/ch1/migration/tools/rollback_migration.py \
  --backup events.<ts>.jsonl --manifest-backup events.manifest.<ts>.json --execute
```

1. 原子还原 ledger；
2. 校验 `sha256(ledger) == backup.sha256`（不等则 `FAILED_SHA_MISMATCH`，不标 PASS）；
3. 还原 manifest（若给了 `--manifest-backup`）或从还原后的账本重建（`generation+1`）；
4. `validate_manifest` 必须 `ok`。

**代价**：迁移窗口内新增的事件会丢失。执行前必须确认窗口内无新增（冻结 + 行数/sha 断言）。

### B. 反向映射（保留窗口内新增）

```text
python .../rollback_migration.py --reverse-map --execute
```

1. 读 `MAPPING.applied.json` 的 new→old；
2. 逐行把 `new_id` 换回 `old_id`（字节级，仅 id 区间）；
3. **任何映射目标缺失（unmapped>0）→ 拒绝写盘**（`REFUSED_UNMAPPED`）；
4. 从还原后的账本重建 manifest（`generation+1`）并 `validate_manifest`。

---

## 三、回滚后必查

| # | 检查 | 期望 |
|---|---|---|
| 1 | ledger sha（模式 A） | = `EXECUTION.pre.sha256` |
| 2 | 旧 id 集合（模式 B） | = `MAPPING.applied` 的 old_id 全等 |
| 3 | `validate_manifest(...).ok` | **true** |
| 4 | `schema_sha` | 与当前 public schema 一致 |
| 5 | 严格 uuid 校验 | 恢复为 928 非法（契约与历史的已知差异，属预期） |

---

## 四、dry-run 中的回滚演练

- `dry_run/backup/events.original.jsonl` 现为**逐字节副本**（`backup_byte_identical=true`），可用于模式 A 演练；
- 演练判据：还原后 `sha256 == DRY_RUN.json.real_ledger_sha256_before`。
- 注意：真执行后的备份在 `migration/backup/events.<ts>.jsonl`（由 `execute_migration.py` 写入并自校验）。

---

## 五、不可逆点

- 备份 + `MAPPING.applied.json` 同时丢失 → 无法逆推（uuid5 单向）。
- manifest 备份丢失但 `MAPPING.applied` 在 → 仍可从还原后的账本**重建**（不依赖旧 manifest 字节）。

---

## 六、陈旧引用（不随回滚改写）

- `modules/模块1_治理事件日志/test_u1_read_side.py:153`、`.trae/documents/f37-homura-s-gun/leaf-L2.md:109`、两份 `bridge_*.log`：仅登记，不改。
