## 十、P2-7 文档一致性更正（2026-10-30，同一 task_id；仅文档）

> **指针**：以下历史小节保留原文、不回删；其过期表述**以本段为准**：
> - §七 7.2 第 3 条（「无 `asserted_at`」——R-1′ 时点事实）
> - §七 7.4（「claim keys 13 个」——R-1′ 时点事实）
> - §七 7.5 第 1 条（「`DEFAULT_REGISTRY` 字面量损坏」——控制台编码误判）
> - §八 8.1 第 3 条（「H-04 模板块缺 `asserted_at`」——P1 修复前的事实）

### 10.1 当前事实（以此为准）

| 项 | 当前事实 | 证据 |
|---|---|---|
| H-01 schema | **已存在**：`test_reports/f37/hsg/h01/draft/anchor.schema.json`；claim `required` = **14 项**（含 `asserted_at`），顶层 `additionalProperties: false` | schema 文件 + §八/§九 实例校验 |
| 模板 anchor 块 | **无** `schema_path`；顶层仅 `schema / scope / claims` | fence=1、top keys=3（机械核对） |
| claim 字段 | **14 字段且含 `asserted_at`**；notary 派生（`basis_key/content_hash/created_at/updated_at/closed_at`）不进声明块 | `tmp/anchor_doc_template_instance.md`（claim_fields=14） |
| `check_h01.py` 默认运行 | **可用**：不传 `--registry` 时加载默认注册表（**30 个 canonical+alias 名**），`--files` 校验 exit 0 | `[H01] … violations=0`；注册表名数 = 14 scope + 16 alias |
| `DEFAULT_REGISTRY` 损坏说 | **误判已撤回**：源文件路径为正常 UTF-8，乱码仅是本叶控制台显示问题；默认运行实测可用 | §7.5-1 更正 + §9.4 幂等运行 |
| 实例 body_hash | `sha256:401e8f38039f953b956e7a2323b1240034d4c9f24daf2b278dde788ee3211869`（脚本按 H-01 口径自算，幂等） | `tmp/idempotency.json` |

> 注：上表 body_hash 以实例文件实际值为准；如后续模板变更导致重算，以新实例为准。

### 10.2 本轮范围

- 仅改文档（`REPORT.md` / `LEDGER.md`）；**未改模板、未改注册表**（scopes 仍 14 / derivation_rules 37）。
- 不重跑大套件；只重生成实例并跑一次 `check_h01.py --files` 确认 0 violations（见回复）。
- 状态不变：**H-04 未闭合，待 G-HSG-W1 复审**；未提交 git。
