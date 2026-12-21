# CH-HSG-1 草案 · REPORT（三段交接）

> **性质**：次波**草案包 + 迁移 dry-run**（未送审、未写 `public/`、未改真账本）。
> **裁决**：人类 2026-11-03「**严格 uuid + 迁移**」。
> **判词**：`submission_draft/validation.json` = **PASS**；`migration/dry_run/DRY_RUN.json` = **PASS**。

---

## 一、工程过程

1. 读 1.0.0 契约、tasks §二 CH-HSG-1、spec §十、H-05 归类、`events.jsonl`（只读）。
2. 按人类裁决把 schema 的 `id` 从「anyOf 三形态」回退为**严格 `format: uuid`**；`ref_kind` 收敛保留。
3. 写迁移 dry-run：全量盘点 → 引用图 → uuid5 确定性映射 → 只改 928 行 `id` 字面量 → 深比较 → 备份 → 迁移后全量校验 → 3 组红先证。
4. 更新验收：fixture 4 合法 / 7 非法（hex32、evt_* 均拒）；pre 928 expected-fail、post 0 fail。

## 二、交接状态

- **CH-HSG-1 草案：已闭合**（本 lane 边界内）。
- **迁移方案：dry-run 通过，待人类/GN-004 复核后执行**。
- **真账本：未改**（sha256 前后一致）。
- 三值：草案 = 已闭合；契约与迁移 = 未闭合（待批/待执行）。

## 三、最终结果

| 项 | 结果 |
|---|---|
| schema 1.1.0-draft | 自校验 PASS；`ref_kind` + 三条条件；`id` 严格 uuid |
| fixture | 合法 **4/4**；非法 **7/7 精确 pointer**（含 hex32 / evt_* id） |
| 迁移前真账本 | **10,258 行 / 928 非法（全部 `/id`）**（as-of 03:00；执行时重新盘点） |
| 迁移后副本 | **10,258 / 10,258 通过** |
| 改写面 | **928 改 / 9,330 逐字节不变 / 928 行仅 id 变化**（字节级，CRLF 7→7） |
| 引用完整性 | 928 个坏 id 被其它事件字段引用 **0 次**；迁移后悬空 **0** |
| 映射 | `uuid5(NAMESPACE_URL, "eureka/event/"+old)`，sidecar `MAPPING.json`（928 条，含 new→old） |
| manifest 侧车 | `build_manifest` 全量重扫 + `generation+1` + `validate_manifest`（dry-run probe `ok`） |
| 红先证 | draft 2/2；迁移 3/3；post-check 自检 2/2（GREEN 通过 / 非 id 字节损坏检出） |
| 真账本 | **零改动**（sha256 前后相同） |

## 四、未闭合 / 风险

1. **账本仍在增长**（00:43 的 10,218 → 03:00 的 10,258）→ 真实迁移必须**冻结窗口 + 重新快照**（`--expect-sha` 强制），否则行号/映射漂移。
2. **U1 写入器**若继续产生 `evt_*`，迁移后会复发；迁移前应先修写入侧。
3. `id` 是回放主键：仓外消费者若缓存旧 id，需要 `MAPPING.json` 过渡；已提供 new→old。
4. 6,486 行只读折算口径仍需人类确认（与 id 迁移正交）。

## 五、产物

```
test_reports/f37/hsg/ch1/
├── submission_draft/                 # 契约草案（schema/fixtures/validation/四件套）
└── migration/
    ├── tools/
    │   ├── plan_migration.py         # 只读真账本，写副本（字节级）
    │   ├── execute_migration.py      # 冻结窗口执行（v2：字节保真 + manifest 重建 + 失败双还原）
    │   └── rollback_migration.py     # 备份还原 / 反向映射（均含 manifest 重建）
    └── dry_run/
        ├── PLAN.md                   # 盘点 / 引用图 / 映射 / 改写 / 执行 9 步 / 风险
        ├── ROLLBACK.md               # 备份还原 / 反向映射（manifest 同步）
        ├── MAPPING.json              # 928 条 old→new（+ 行号/形态/引用）
        ├── DRY_RUN.json              # 计数 / 字节级 diff 证明 / 前后校验 / 哈希
        ├── RED_FIRST.json            # 3 组反事实
        ├── events.migrated.jsonl     # 字节级迁移副本（CRLF 7→7）
        └── backup/events.original.jsonl
```
