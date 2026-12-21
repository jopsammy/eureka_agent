# CH-HSG-2 · 落位待命状态（只读记录）

> 本文件只记录**治理快照状态**与待命口径；**不写 `public/`**、不触发落位。

---

## 一、当前快照状态（`governance_query` 只读查询）

| 字段 | 值 |
|---|---|
| `submission_id` | `ch-hsg2-anchor-v1-20261102` |
| `status` | **`awaiting_human`**（等待人类裁决） |
| `version` | 2 |
| `content_hash` | `0217612e0d1a6a00ea31eac70102ae43c3e68f6a6aadb2d872d37def1903ae84` |
| `updated_at` | `2026-11-03T00:02:12.722950+08:00` |
| `session_id` | `ses_e699e1c25ffeROPBvHY5NbcPAs` |
| `target` | `public/schema/anchor/anchor.schema.json`（落位 = `public/schema/anchor/` 家族子目录，保留 `.interface.json`） |

**判读**：快照仍为 `awaiting_human` → **不做任何落位动作**；本轮不写 `public/`。

---

## 二、待命口径

| 事件 | 本 lane 动作 |
|---|---|
| 快照变 `approved` / `accepted` | **只做 dry-run 复核**：`python test_reports/f37/hsg/ch2/landing/tools/dry_run_landing.py`；把结果与快照 `version/content_hash` 一并记录；**不写 public**（Geass 才写） |
| 快照变 `rejected` / 要求修正 | 按反馈修正送审包（`submission/schema/**`），重跑 `validate_submission.py`，重新提交（不改已批准内容） |
| 快照持续 `awaiting_human` | 保持 RUNBOOK 可执行；不做多余动作；只记录状态变化 |

> **复核不通过**（例如 sim 副本与提交包不一致 / 校验器 FAIL）→ 记「落位前复核失败」，**不得**推进到 Geass 写入。

---

## 三、落位后动作（提醒，不执行）

见 `RUNBOOK.md` §三/§四：`SCHEMA_REL` 一行切换 + H-01/H-02 默认 schema 切换 + 回归（`recheck_after_ruling.py` / `validate_submission.py`）+ 新 as-of 判词。

---

## 四、本轮复核记录

| 项 | 结果 |
|---|---|
| 快照查询 | `awaiting_human`（version 2，content_hash `0217612e…`） |
| dry-run 复跑 | **PASS**（6/6 字节相等、24 fixture 12+12、契约等价、44 文档、registry 14 scope、红先证 2/2） |
| `public/` 写入 | **无** |
---

## 五、查询记录（append-only）

| 查询时刻 | status | version | content_hash | 动作 |
|---|---|---|---|---|
| 2026-11-03（首查） | `awaiting_human` | 2 | `0217612e…3ae84` | dry-run 复核 PASS；未写 public |
| 2026-11-03 02:0x | `awaiting_human` | 2 | `0217612e…3ae84`（**未变**） | 仅记录；未重复改动 |
