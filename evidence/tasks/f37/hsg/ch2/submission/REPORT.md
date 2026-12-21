# CH-HSG-2 送审包 · REPORT（三段交接）

> **性质**：s0601 送审材料。**未写 `public/`**、未签契约、未改 CHANGELOG。判词只对本送审包内容负责，不等于契约已生效。
> **写面**：`test_reports/f37/hsg/ch2/submission/**` + `.trae/documents/20261102_模块0_F37_CHHSG2送审包.md`。`public/**` 只读。

---

## 一、工程过程

1. 读 `h14/b/ch_hsg2_draft.json`（6 文件字段清单）、f37 `tasks.md §二 CH-HSG-2`、`spec.md §四~§九`、`h01/draft/anchor.schema.json`、`h09` push/pull 样本、`signal_api/{push,pull,service}.py`、`adapters/anchor_v1.py`、`core/scopes.yaml`、`public/schema/**`（只读）。
2. 写生成器 `tools/build_submission.py` → 6 schema + 24 fixture + `manifest.json`（逐文件 sha256/字节/`$id`/期望 pointer）。
3. 写校验器 `tools/validate_submission.py` → schema 自校验 / fixture 双跑 / 真实产物回放 / H-01 等价 / 红先证。
4. 写送审文档：`SUBMISSION.md` / `BOUNDARY.md` / `CHANGELOG_ENTRY.md` / `ROLLBACK.md` / `ACCEPTANCE.md` / 本报告。

## 二、交接状态

- **送审包：已闭合**（本 task 产出边界内；判词 PASS）。
- **CH-HSG-2 契约：未落位**（须 s0601 + Geass + GN-004 + 人类）；**F37 未闭合**。
- 三值：材料完整 = 已闭合；契约生效 = 未闭合；人类裁决 = 未发生。

## 三、最终结果

| 项 | 结果 |
|---|---|
| 6 schema | `anchor` / `anchor_evidence` / `anchor_scope` / `inconsistency` / `signal` / `anchor_adapter`，均 1.0.0，`Draft7Validator.check_schema` 6/6 PASS |
| fixture | 24（12 合法 / 12 非法）；合法 12/12 通过；非法 12/12 **精确 pointer** 拒绝 |
| 真实产物回放 | h09 push card / h09 pull view graph / live `scopes.yaml`（14 scope）**3/3 PASS** |
| H-01 草案等价 | **等价**（仅 `$id/title/$comment` 不同） |
| 红先证 | 3/3（放宽 schema 可检测 / 合法夹具删 authority 精确拒 / live registry 篡改 status 精确拒） |
| 边界 | 新增 6 文件、零覆盖；`signal` 与 `subagent_signal` 同名不同义 → 推荐家族子目录消歧 |
| 路径冲突 | `tasks.md §二` 扁平 vs 推荐子目录 → **呈请裁定**（内容相同） |

## 四、未闭合 / 风险

1. **路径与 `.interface.json` 后缀**待人类/Geass 裁定（`BOUNDARY §二`）。
2. `anchor` 内联 evidence 定义与 `anchor_evidence` 存在**双份文本**（刻意不 `$ref`）；已由 fixture 间接覆盖，建议落位后补显式深比较断言（`ACCEPTANCE B-5`）。
3. `signal/v1` 的 `graph` 只钉计数，节点/边结构由投影实现决定（有意留白）。
4. 落位后须重跑 H-14 控制面回归与 CHANGELOG 对表。

## 五、产物

```
test_reports/f37/hsg/ch2/submission/
├── SUBMISSION.md / BOUNDARY.md / CHANGELOG_ENTRY.md / ROLLBACK.md / ACCEPTANCE.md / REPORT.md
├── manifest.json
├── validation.json / red_first.json
├── schema/*.json (6)
├── fixtures/<group>/{valid,invalid}_*.json (24)
└── tools/{build_submission.py,validate_submission.py}
```
