# H-04 · scope 注册表 + 文档模板 · LEDGER

> 叶身份：f37/homura-s-gun W1 · H-04（`general`）
> 台账性质：叶级执行台账（非组级台账；GL-0 负责回填组级 `tasks.md`）
> **不宣称 W1 / F37 / C-HSG-5 闭合；未提交 git。**

## 一、任务

| 项 | 内容 |
|---|---|
| 任务 | H-04 scope 注册表 + 文档模板 |
| spec 依据 | §4.1（Scope 实体）/§5.1–5.2（声明契约）/§六 L-02/§7.1（cluster_key） |
| topology 写面 | `modules/模块13_Homura-s-gun锚点契约/core/scopes.yaml`（唯一 owner） |
| checklist | A-C4-01 / A-C4-02 / C-HSG-5 |
| task_id | `ses_e75f3d01fffe61KBfHRm95Z6kN`（GL-0 于 2026-10-30 回填；source = task 工具返回） |
| subagent_type | `general` |
| 状态（三值） | **未闭合**（交付物已完成；任务闭合待 GL-0 集成 + GN-004 独立复核） |

## 二、写面（实际写入）

| 路径 | 角色 |
|---|---|
| `modules/模块13_Homura-s-gun锚点契约/core/scopes.yaml` | 唯一 owner：scope 注册表（L-02 真相源 + 派生 + 跨 scope 规则 + cluster_key） |
| `modules/模块13_Homura-s-gun锚点契约/templates/anchor_doc_template.md` | 文档级唯一 `anchor` 块模板（引用 H-01 草案 schema） |
| `test_reports/f37/hsg/h04/**` | 本叶证据域 |

未触碰：模块13 其他文件（core 实现 / validators / extractors / adapters / views / ui / tests）、`public/`、`.anchors/`、共享核/桥/b7、`.trae/specs/**`；未跑 live；未弹可见窗；未提交 git。

## 三、产物与证据路径

| 产物 | 路径 |
|---|---|
| scope 注册表 | `modules/模块13_Homura-s-gun锚点契约/core/scopes.yaml`（14 scope / 37 派生规则） |
| 文档模板 | `modules/模块13_Homura-s-gun锚点契约/templates/anchor_doc_template.md` |
| 本地校验器 | `test_reports/f37/hsg/h04/validate_scopes.py` |
| 正 fixture | `test_reports/f37/hsg/h04/fixtures/positive.json`（28 用例） |
| 反 fixture | `test_reports/f37/hsg/h04/fixtures/negative.json`（13 用例） |
| RED 改坏 fixture | `test_reports/f37/hsg/h04/fixtures/positive_red_broken.json` |
| RED 改坏注册表 | `test_reports/f37/hsg/h04/fixtures/registry_broken.yaml` |
| 红先证汇总 | `test_reports/f37/hsg/h04/red_first.json` |
| GREEN 证据 | `test_reports/f37/hsg/h04/evidence_green.json`（exit 0） |
| RED 验收断言证据 | `test_reports/f37/hsg/h04/evidence_red_accept_assertion.json`（exit 1） |
| RED 检测判定证据 | `test_reports/f37/hsg/h04/evidence_red_detect.json`（exit 0，missing=[]） |
| RED 器械自检证据 | `test_reports/f37/hsg/h04/evidence_red_registry.json`（exit 2） |
| 报告 | `test_reports/f37/hsg/h04/REPORT.md` |
| 台账 | `test_reports/f37/hsg/h04/LEDGER.md`（本文件） |
| R-1′ schema 对齐证据（PASS） | `test_reports/f37/hsg/h04/evidence_schema_alignment.json`（H-01 check，violations=0，exit 0） |
| R-1′ 反证（重新注入 schema_path） | `test_reports/f37/hsg/h04/evidence_schema_alignment_red.json`（L-01 `/schema_path`，exit 1） |
| R-1′ 模板实例 / diff / 快照 | `test_reports/f37/hsg/h04/tmp/{anchor_doc_template_instance.md,template_diff.txt,template_before.md,template_after.md,instance_red_with_schema_path.md}` |
| P1 实例证据（14 字段 PASS） | `test_reports/f37/hsg/h04/evidence_schema_alignment.json`（violations=0，exit 0） |
| P1 反证（schema_path） | `test_reports/f37/hsg/h04/evidence_schema_alignment_red.json`（L-01 `/schema_path`，exit 1） |
| P1 反证（缺 asserted_at） | `test_reports/f37/hsg/h04/evidence_schema_alignment_red_asserted_at.json`（L-01 `/claims/0/asserted_at`，exit 1） |
| P1 模板 diff / 快照 / 实例 | `test_reports/f37/hsg/h04/tmp/{template_diff_p1.txt,template_before_p1.md,template_after_p1.md,anchor_doc_template_instance.md,instance_red_without_asserted_at.md}` |
| GL-0 复核修复证据（body_hash 幂等） | `test_reports/f37/hsg/h04/tmp/idempotency.json`（两次运行同 digest + 两次 check PASS） |

## 四、判据状态

| 判据 | 证据 | 三值状态 |
|---|---|---|
| A-C4-01 注册表（合法通过 / 未知拒绝） | `positive.json` P-01…P-28、`negative.json` N-01/N-02/N-07；`evidence_green.json` | **证据具备，待独立复核**（本叶不作闭合裁定） |
| A-C4-02 跨 scope claim（继承合法 / 非法覆盖拒绝） | P-25…P-28、N-08…N-12；`evidence_green.json` | **证据具备，待独立复核** |
| C-HSG-5 scope 注册表 + 跨 scope 覆盖规则 | 上述全部 + `red_first.json` | **未闭合**（需 GN-004/人类验收） |
| 红先证（判据非恒真） | `red_first.json` + 4 份 evidence | **已完成** |

## 五、未闭合项 / 风险

1. H-01 schema 已落盘；模板 `schema_path` 硬冲突已由 R-1′ 修正并通过 H-01 check（见 §七）。遗留：`check_h01.py` 的 `DEFAULT_REGISTRY` 字面量损坏，默认调用不可用，须显式 `--registry`（H-01 写面）。
   **更正（P1 轮）**：该「字面量损坏」为控制台编码显示误判；P1 轮以默认注册表路径运行 `check_h01.py --files` 实测 PASS（violations=0，exit 0），默认运行可用，以 GL-0 复核为准。
2. H-02 未实现；「校验器读取注册表而非写死」当前只有规则声明，无机械证据（待 H-02 自证）。
3. legacy 状态依据 current-note 收官记录；若支线重启需 GL-0 改 status 并登记变更。
4. 注册表未覆盖 f35/f36/f32 等支线及共享证据域；按「未知 → null → 拒绝」保守处理，后续按需增补（避免碎片化）。
5. `conflicts_with` 的消解载体（新 generation + authority）待 H-02/H-07 细化。

## 六、接续入口

- GL-0：回填本行 `task_id` 与组级台账；决定是否将本叶证据并入 W1 收口包。
- GN-004：独立读取 `scopes.yaml` + `anchor_doc_template.md` + `REPORT.md` + `red_first.json` + 4 份 evidence 复核。
- 下游：H-02 读取注册表实现 L-02；H-06 用派生规则做 scope 归属提示；H-08 读取 `cluster_key`。

## 七、修订记录（append-only）

- **R-1′（2026-10-30，同一 task_id 续接）**：模板-schema 硬冲突修正。删除 anchor 块顶层 `schema_path`（改说明区引用）；字段表收敛；claim 字段集合与 H-01 schema 13 必填项核对一致（无 asserted_at/basis_key）；枚举对齐（asserted_by +system、evidence.kind +other、authority.kind 全 5 值、decided_at date-time、status 9 值）。验证：`evidence_schema_alignment.json` = PASS（violations=0，exit 0）；反证 `evidence_schema_alignment_red.json` = L-01 `/schema_path`（exit 1）。diff/实例见 `tmp/`。
  **状态：仍为「未闭合」**（未宣称 F37/C-HSG-5 闭合；未提交 git）。
- **P1 清障轮（2026-10-30，同一 task_id 续接；P1-5=A）**：模板 claim 增必填 `asserted_at`（date-time，区分 `authority.decided_at`）；必填清单 = 14 项；明确 `basis_key/content_hash/created_at/updated_at/closed_at` 为 notary 派生、不进声明块；新增 §五 legacy 归档口径（`scope=f37/b7`、`status=archived`、`provenance=structured`、`evidence.kind=file`、`authority.kind=none`，仅该组合豁免 L-04/L-08）。注册表未改（scopes=14 / rules=37）。
  验证：实例 PASS（`evidence_schema_alignment.json`，violations=0，exit 0，默认注册表路径）；反证 FAIL：`L-01 @ /schema_path`（exit 1）、`L-01 @ /claims/0/asserted_at`（exit 1）；`validate_scopes.py` PASS（exit 0）。
  **状态：W1 已闭合（CAUTION-PASS）；H-04 叶任务证据具备，待 W2 复审/最终签收**（未宣称 F37/C-HSG-5 闭合；未提交 git）。
- **GL-0 复核修复（2026-10-30，同一 task_id）**：`tmp/make_instance_and_diff.py` 原先把 `body_hash` 写成全 0、依赖外部 `--fix-body-hash`，重跑即复位并触发 `H01-BODYHASH@/claims/0/body_hash`。已改为内嵌 H-01 口径（复用 `check_h01.py` 的 `extract_blocks` + `body_hash`）在写盘前计算回填；evidence.hash = `sha256(REPORT.md)` 真实值，`valid_until.dependency` 同值；写盘后复算自检。连续两次运行 digest 一致（`sha256:401e8f38…11869`）且 check 均 PASS（见 `tmp/idempotency.json`）；两条反证仍精确命中 `/schema_path` 与 `/claims/0/asserted_at`。
  **状态：W1 已闭合（CAUTION-PASS）；H-04 叶任务证据具备，待 W2 复审/最终签收**（未提交 git）。
- **P2-7 文档一致性更正（2026-10-30，同一 task_id；仅文档）**：历史小节（REPORT §7.2/§7.4/§7.5/§8.1）保留原文不回删，统一加「以下为历史、以 §十 为准」指针。当前事实：H-01 schema **已存在**（claim required 14 含 `asserted_at`）；模板块**无** `schema_path`（顶层仅 schema/scope/claims）；claim **14 字段**；`check_h01.py` 默认运行**可用**（默认注册表 30 个 canonical+alias 名，`--files` exit 0）；「DEFAULT_REGISTRY 损坏」为**控制台编码误判**，已撤回。未改模板/注册表。
  **状态：W1 已闭合（CAUTION-PASS）；H-04 叶任务证据具备，待 W2 复审/最终签收**（未提交 git）。
