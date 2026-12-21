# CH-HSG-2 · 回滚方案

> 6 文件全为**新增**，无存量消费者、无数据迁移、无账本影响 → 回滚 = 删除 + 撤销 CHANGELOG 条目。

---

## 一、回滚触发条件

任一条成立即回滚（并由 Geass 执行、留痕）：

1. GN-004 / 人类否决；
2. 落位后 H-01/H-02 对 44 篇真实文档出现**新增** violations（回归）；
3. 下游（模块13 适配器/信号、模块6、UI）出现契约不兼容且无法在 MINOR 内修复；
4. 发现 path 裁决（`BOUNDARY §二`）与已批准路径冲突且无法就地纠正。

---

## 二、回滚步骤（有序）

| # | 动作 | 说明 |
|---:|---|---|
| 1 | 记录现状 | 6 文件 sha256（=`manifest.json` 的 schema 条目）+ `public/schema/CHANGELOG.md` 当前 sha256 |
| 2 | 删除 6 文件 | 仅删本次新增的 6 个；**不删** `CHANGELOG.md`、**不动** `host_protocol` |
| 3 | 撤销 CHANGELOG 条目 | 删除 `CHANGELOG_ENTRY.md` 对应段落（保留历史其它条目） |
| 4 | 下游回切 | 模块13 `adapters/anchor_v1.py:SCHEMA_REL` 指回 `test_reports/f37/hsg/h01/draft/anchor.schema.json`（若已切） |
| 5 | 复验 | 重跑 `h14/d/tools/recheck_after_ruling.py`（44 篇仍 0 violations）+ `ch2/submission/tools/validate_submission.py`（草案侧仍 PASS） |
| 6 | 留痕 | 回滚档写入 `.trae/documents/`，并在 f37 `checklist.md` 追加回滚记录 |

---

## 三、不可逆点与预防

- **不可逆点**：无（纯新增文件）。
- **预防**：
  - 落位前后各一份 `public/schema/**` 的 sha256 快照（Geass 侧，按 `20261101_模块0_…` 同类做法）；
  - `anchor.schema.json` 与 H-01 draft 的等价性在落位后**再跑一次**（`validate_submission.py` 的 `h01_equivalence`）；
  - 任何路径/命名调整只改落位，不改内容（内容哈希不变，可校验）。

---

## 四、回滚后状态

- 回到「契约仅存在于 test_reports draft 区」的现状；
- H-14 控制面（44 文档 / CP-F37-SYS）不受影响（其 0 violations 本就只声称对 draft 成立）；
- 无残留引用（因无存量消费者）。
