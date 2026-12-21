# CHANGELOG 条目草稿（CH-HSG-1 / 1.1.0-draft）

> 未送审。正式落位由 Geass 写入 `public/schema/CHANGELOG.md`。
> **方向：严格 uuid + 迁移**（人类 2026-11-03 裁决）；**不采用** anyOf 放宽。

```markdown
## 2026-11-XX —— f37 CH-HSG-1 checkpoint_ref / per_* 写入收敛 + id 严格化迁移（MINOR + 数据迁移，经 s0601，人类批准 + GN-004）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/governance_event_log.schema.json` | 1.0.0 -> **1.1.0** | ① 新增可选 `ref_kind ∈ {checkpoint, annotation, none}`（**不声明 default**；缺省不写 = 1.0.0 字面语义）；② 三条条件约束（checkpoint ⇒ 非空且非 `per_*`；none ⇒ 必须空；annotation ⇒ 允许 `per_*`/空）；③ **`id` 新增 `format: uuid`（相对 1.0.0 的收紧）**；④ `$id` 由文件名 `governance_event_log.schema.json` 改为 URN `urn:eureka:governance-event-log:1.1.0`。不改 event_type/source/closure_status 枚举与必填集 | ① U3 把 `per_*` 当 `checkpoint_ref`（940 非锚点 ref 中 205 条）；② 空 ref 语义不明（1,032 = 995 + 37）；③ 生产 `id` 长期存在 32hex / `evt_*` 形态（928 条），严格校验下非法 | **MINOR（新增可选字段）+ 数据迁移**：旧行结构零改动；同步 U1（新事件写 `ref_kind` + 合法 uuid）、U3（停止 `per_*` 写入 `checkpoint_ref`）、U2（按 `ref_kind` 分流）；**928 行 id 迁移**（uuid5 确定性映射，sidecar MAPPING 归档）；**同一窗口重建 `events.manifest.json`**（generation+1，schema_sha 随契约更新） |

**契约测试**：schema 自校验；fixture 4 合法 + 7 非法（精确 pointer，含 hex32 / evt_* id）；迁移前真账本恰 928 非法（全 `/id`）；迁移后 0 非法；红先证 2/2（契约）+ 3/3（迁移）。证据 = `test_reports/f37/hsg/ch1/{submission_draft,migration}/**`。

**回滚**：schema 回 1.0.0；账本按备份还原（或反向映射）+ manifest 重建/还原；映射表 `MAPPING.applied.json` 归档。
```
