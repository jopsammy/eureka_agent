# D4（W4-04 · 1200ms 语义澄清 + 1820ms 最坏陈旧上界）· verdict — doc-only

> **判定 owner ≠ 实现者 → 整体 `待独立复核`。**
> run = `20261125T184814Z`；证据目录 = `test_reports/f702/d/d4/run-20261125T184814Z/`。
> 判据来源 = 面 `face-checklist` §二 D4 行（1200ms 语义澄清；不改值；1820ms 最坏陈旧文档化）+ 父 `topology` §八 D4 brief。
> **本项只文档化，不改变任何取值、不新增 sleep、不改代码。**

## 逐条（四值）

| 判据 | 四值 | 证据 |
|---|---|---|
| 1200ms 语义澄清（mirror 有效期并非等待窗） | **PASS（文档级）** | `d4_semantics.md` §二（引用 `EAS:4267-4274` 原文；消费点 `EAS:4582/4721/9660`） |
| 不改值（常量 diff = 0） | **PASS（diff=0）** | `p0/value.json` → `STOP_BUSY_MIRROR_MAX_AGE_MS=1200`、`diff_zero=true`；`p4/integrity.txt` `CONSTANT_DIFF_ZERO=True` |
| 1820ms 最坏陈旧上界文档化（可复算） | **PASS（文档级）** | `d4_semantics.md` §三：`1200(mirror 有效期) + 120(主进程 coalesce TTL) + 500(桥微缓存) = 1820ms`；`p0/value.json` `expected_1820=true` |
| 行为链 / live 腿 | **N/A（doc-only）** | 语义澄清无行为链（`checklist` D4「不适用行为链 → 静态核对」） |

## 常量前后值

- `STOP_BUSY_MIRROR_MAX_AGE_MS`：改前 = **1200**，改后 = **1200**（**diff = 0**；未调大/调小）。
- 载体冻结区段 `mirror_4243_4540` 内容逐字未变（`p4/integrity.txt`，行号漂移感知 MATCH）。

## 1820ms 推导（可复算）

```
worst_case_staleness = STOP_BUSY_MIRROR_MAX_AGE_MS(1200)
                     + STOP_BUSY_COALESCE_MS(120)      // 主进程短 TTL，最坏陈旧 ≤TTL
                     + bridge_micro_cache(500)          // fresh 跳过；非 fresh 命中
                     = 1820ms
```
证据 `p0/value.json`：`{mirror:1200, coalesce_ttl_ms:120, bridge_micro_cache_ms:500, worst_case_staleness_ms:1820, expected_1820:true}`。

## 冻结区说明

`EAS:4267-4274`（1200ms 注释 + 常量）落在 R15 冻结写面 `mirror_4243_4540` 内 ⇒ **D4 不修改该区段**。
「1200ms 语义 + 1820ms 上界」的文档化落本 run 的 `d4_semantics.md` + `p0/value.json`（不改代码注释，避免破坏冻结区逐字不变）。

## 结论

- 三点判据**全部满足**：1200ms 语义澄清（原注释就已写明「有效期非等待」）、常量 diff=0、1820ms 可复算文档化。
- **整体 = `待独立复核`**（doc-only；判定 owner ≠ 实现者）。
