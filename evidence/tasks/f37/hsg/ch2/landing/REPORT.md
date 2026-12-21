# CH-HSG-2 落位准备 · REPORT（离线）

> **性质**：落位前离线准备（RUNBOOK + dry-run + 契约等价证明）。**未写 `public/`**、未改已提交内容。
> **判词**：`dry_run.json` = **PASS**（6 文件逐字节等价 / 校验器 24 fixture 12+12 / 适配器契约等价 / 44 篇真实文档通过 / live registry 通过 / 红先证 2/2）。

---

## 一、工程过程

1. 读送审包（`submission/{manifest,validation,red_first}.json`）、`adapters/anchor_v1.py`（`load_contract` 支持路径参数）、H-01/H-02 默认 schema 常量、`scopes.yaml`。
2. 写 `tools/dry_run_landing.py`：staging 副本 → 校验器改指该副本 → 适配器契约等价 → 44 文档 + registry 回放 → 2 组红先证。
3. 写 `RUNBOOK.md`：落位前/落位/落位后/回归/回滚五段，含 `SCHEMA_REL` 一行切换与 H-01/H-02 默认路径切换（否则「0 violations」仍只对 draft 成立）。
4. 记录落位口径（家族子目录 + `.interface.json` 后缀）到 `submission/{CHANGELOG_ENTRY,BOUNDARY}.md` 的 **Addendum**（不改已提交 schema）。

## 二、交接状态

- **落位准备：已闭合**（本 lane 边界内）。
- **契约落位：未发生**（`awaiting_human`）。
- **落位后重判：未发生**（须 real public 路径）。

## 三、最终结果

| 项 | 结果 |
|---|---|
| staged 副本 vs 提交包 | **6/6 逐字节相等** |
| 校验器（指向 staged） | **PASS**：24 fixture（12/12 + 12/12）、真实产物 3/3、红先证 PASS |
| 适配器契约等价 | `required` / `fields` / `enums` **全等**（draft ⇔ public 路径） |
| 44 篇真实文档 | 按 staged anchor schema **44/44 通过** |
| live registry | 按 staged scope schema **PASS**（14 scope） |
| 红先证 | 篡改 staged 文件 → 哈希不等检出；收紧 `scope.maxLength=5` → 44 篇全部违规检出 |

**切换影响面（落位后必做，已入 RUNBOOK §三）**

| 位置 | 现在 | 落位后 |
|---|---|---|
| `adapters/anchor_v1.py:11` `SCHEMA_REL` | `test_reports/f37/hsg/h01/draft/anchor.schema.json` | `public/schema/anchor/anchor.schema.json` |
| `h01/tools/check_h01.py:41` `SCHEMA_PATH` | draft | public（或断言字节等价） |
| `validators/anchor_validate.py` `DEFAULT_SCHEMA` | draft | public |

## 四、未闭合 / 风险

1. **H-01/H-02 默认 schema 切换**属工具侧改动，未做——不做则落位后「0 violations」仍只对 draft 成立。
2. `anchor_evidence` 与 anchor 内联 evidence 的**双源漂移**无双源相等断言（建议落位后补）。
3. 落位后 CP 判词必须换 as-of 并对 public 契约重跑；旧判词不得继续引用。

## 五、产物

```
test_reports/f37/hsg/ch2/landing/
├── RUNBOOK.md
├── dry_run.json
├── dryrun_output/{validation.json,red_first.json}
├── sim_public/schema/anchor/*.json      # staging 副本（非 public）
└── tools/dry_run_landing.py
```
