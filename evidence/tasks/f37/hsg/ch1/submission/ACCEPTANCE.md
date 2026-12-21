# CH-HSG-1 1.1.0 · 验收清单

> 契约侧（本包）+ 数据侧（已执行迁移）+ 落位后（Geass）三段。

## 一、契约侧（`validation.json`）

| # | 判据 | 期望 | 实测 |
|---|---|---|---|
| A-1 | schema 自校验（draft-07） | PASS | PASS |
| A-2 | 合法 fixture | 4/4 | 4/4 |
| A-3 | 非法 fixture（精确 pointer） | 7/7 | 7/7 |
| A-4 | 真账本严格校验 | 0 非法 | **10,311/10,311** |
| A-5 | 红先证（删 checkpoint 约束 / 收紧 minLength） | 2/2 | 2/2 |
| A-6 | `ref_kind` 无 default（消费方不得物化） | 无 default | 无 |
| A-7 | `id` 声明为 `format: uuid`（收紧） | 是 | 是 |

## 二、数据侧（`migration/EXECUTION.json` + `POSTCHECK_EXECUTION.json`）

| # | 判据 | 期望 | 实测 |
|---|---|---|---|
| B-1 | 迁移行数 | 928 | **928** |
| B-2 | 未改动行逐字节相同 | 9,383 | **9,383** |
| B-3 | 行数不变 | 10,311 | **10,311** |
| B-4 | 悬空引用 | 0 | **0** |
| B-5 | manifest generation 单调 +1 | 203→204 | **204** |
| B-6 | `validate_manifest.ok` | true | **true** |
| B-7 | manifest.schema_sha == public schema | 是 | **是** |
| B-8 | B7 `_integrity_gate` | ok | **("ok","")** |
| B-9 | post-check 自检（GREEN + 2 RED） | 3/3 | **3/3** |
| B-10 | 真账本执行前后 sha 变化仅 928 行 | 是 | **是** |

## 三、落位后（Geass / 主线程，必做）

| # | 动作 | 说明 |
|---|---|---|
| C-1 | 写入 `public/schema/governance_event_log/governance_event_log.schema.json` | 字节 = 本包 `schema/…` |
| C-2 | `CHANGELOG.md` 粘贴 `CHANGELOG_ENTRY.md` | 替换 `<DATE>` / `<PATH>` |
| C-3 | **重建 manifest** | `schema_sha` 变化 → `build_manifest` + `generation+1` + `validate_manifest` |
| C-4 | 复跑 `submission/tools/build_submission.py` | 确认对 public 1.1.0 仍 PASS |
| C-5 | B7 / U1 strict 复验 | `_integrity_gate=ok`；无 `schema_drift` |
| C-6 | 观测新事件 id | 不得再出现 `evt_*`/32hex |

> **顺序约束**：C-1 → C-2 → C-3 必须在同一窗口完成；C-3 未做则 B7/U1 立即 fail-closed。
