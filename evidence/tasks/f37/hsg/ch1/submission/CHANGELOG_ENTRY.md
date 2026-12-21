# CHANGELOG 条目（CH-HSG-1 / 1.1.0）

> 由送审包提供；落位时由 Geass 写入 `public/schema/CHANGELOG.md`（替换 `<DATE>` / `<PATH>`）。
> **注意**：落位使 `schema_sha` 变化 → **必须在同一窗口重建 `events.manifest.json`**（generation+1），否则 B7/U1 fail-closed。

```markdown
## <DATE> —— f37 CH-HSG-1 checkpoint_ref/per_* 写入收敛 + id 严格化（MINOR + 同批迁移，经 s0601，人类批准 + GN-004）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `<PATH>/governance_event_log.schema.json` | 1.0.0 -> **1.1.0** | ① 新增可选 `ref_kind ∈ {checkpoint, annotation, none}`（**不声明 default**；缺省 = 1.0.0 字面语义）+ 三条条件约束；② **`id` 新增 `format: uuid`（收紧）**；③ `$id` 改 URN `urn:eureka:governance-event-log:1.1.0`。**不改** event_type/source/closure_status 枚举与必填集 | ① U3 把 `per_*` 当 checkpoint_ref（205/940）；② 空 ref 语义不明（1,032 = 995 + 37）；③ 生产 id 存在 32hex（915）/`evt_*`（13），人类裁「严格 uuid + 迁移」 | **MINOR（新增可选字段）+ 同批数据迁移**：928 行 id 迁移（uuid5，sidecar 映射）；**manifest 同窗口重建**；U1/U3/U2 写侧/投影适配；旧行在 `ref_kind` 维度保持合法 |

**数据迁移（同批，已完成）**：`events.jsonl` 10,311 行；928 行 id 改写（32hex 915 + `evt_*` 13）；其余 9,383 行逐字节不变；迁移后严格 uuid 校验 10,311/10,311 通过；`events.manifest.json` generation 203→**204**，`validate_manifest.ok=true`，B7 `_integrity_gate=ok`。证据 = `test_reports/f37/hsg/ch1/{migration/EXECUTION.json,migration/POSTCHECK_EXECUTION.json}`。

**契约测试**：schema 自校验；fixture 4 合法 + 7 非法（精确 pointer）；真账本 10,311/10,311；红先证 2/2（契约）+ 3/3（迁移）+ 2/2（post-check 自检）。证据 = `test_reports/f37/hsg/ch1/submission/{validation.json,red_first.json}`。

**回滚**：schema 回 1.0.0；账本按备份还原或反向映射；**manifest 同步还原/重建**；映射表归档。
```
