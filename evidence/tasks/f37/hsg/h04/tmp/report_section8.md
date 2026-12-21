## 八、P1 清障轮（asserted_at + legacy 归档口径，2026-10-30，同一 task_id）

### 8.1 依据（已裁，不重开）

- **P1-5 = A**：claim 增加必填 `asserted_at`（date-time，断言时刻）；`basis_key / content_hash / created_at / updated_at / closed_at` 为 notary 派生，**不进声明块**。
- H-01 schema 已更新：claim required = **14 项**，`additionalProperties: false`；`evidence.kind=file`、`valid_until.dependency` 可用。
- H-01 发现：H-04 模板块缺 `asserted_at` → 产出块会被判 `L-01@/claims/0/asserted_at`。

### 8.2 模板改动（仅原写面）

1. anchor 块 claim 增加 `"asserted_at": "<ISO-8601-asserted-at>"`（位于 `asserted_by` 之后）；`authority.decided_at` 占位改为 `<ISO-8601-decided-at>`，并在使用规则 5 与字段表明确「**断言时刻 vs 认证时刻**」。
2. 使用规则新增「必填字段 = 14 项」清单，并声明 `basis_key/content_hash/created_at/updated_at/closed_at` 为 **notary 派生、不进声明块**。
3. 字段说明表新增 `asserted_at` 行；`body_hash` 引用序号随规则重排改为 10；`evidence` 行注明 `kind=file` 用于文件见证。
4. 确认块内**无** `schema_path`；顶层字段仅 `schema / scope / claims`（机械校验：fence 数 1、top keys 3）。
5. 新增 §五「legacy 归档口径（不改注册表、不新增 scope）」：`scope=f37/b7`、`status=archived`、`provenance=structured`、`evidence.kind=file`（`.anchors/...`）、`authority.kind=none`；**仅** `archived+structured` legacy 豁免 L-04/L-08，活跃 claim 不放宽。
6. 正式化清单补 `asserted_at` 与「无 notary 派生字段」两项。

### 8.3 改前/改后 diff

- `test_reports/f37/hsg/h04/tmp/template_diff_p1.txt`（80 行 unified diff）
- 改前快照（R-1′ 终态）：`tmp/template_before_p1.md`；改后快照：`tmp/template_after_p1.md`
- 关键 diff：`+ "asserted_at": "<ISO-8601-asserted-at>",`；`- "decided_at": "<ISO-8601-date-time>"` → `+ <ISO-8601-decided-at>`；新增 14 项必填与 notary 派生说明；新增 §五 legacy 归档口径。

### 8.4 实例验证（PASS）

`tmp/make_instance_and_diff.py` 重新生成 `tmp/anchor_doc_template_instance.md`：全部占位符替换为合法具体值；`asserted_at=2026-10-30T00:00:00Z`、`decided_at=2026-10-30T00:00:05Z`；`evidence.kind=file` 且 hash = `sha256(REPORT.md)` 真实值；`valid_until={"dependency": "sha256:<同 evidence hash>"}`；块内 claim 字段 = **14**、顶层 keys = `claims/schema/scope`、`schema_path_present=False`、剩余占位符 = 0。

```powershell
# 1) 修正 body_hash（H-01 提供）
python test_reports/f37/hsg/h01/tools/check_h01.py --fix-body-hash `
  test_reports/f37/hsg/h04/tmp/anchor_doc_template_instance.md
# -> sha256:401e8f38039f953b956e7a2323b1240034d4c9f24daf2b278dde788ee3211869 (exit 0)

# 2) 校验（使用 H-01 默认注册表路径，验证默认运行可用）
python test_reports/f37/hsg/h01/tools/check_h01.py `
  --files test_reports/f37/hsg/h04/tmp/anchor_doc_template_instance.md `
  --json-out test_reports/f37/hsg/h04/evidence_schema_alignment.json
```

- **PASS**：`violations=0 rules=[]`，exit 0（`evidence_schema_alignment.json`）。

### 8.5 反证（两条，均 FAIL 且 pointer 精确）

```powershell
python test_reports/f37/hsg/h01/tools/check_h01.py --files test_reports/f37/hsg/h04/tmp/instance_red_with_schema_path.md `
  --json-out test_reports/f37/hsg/h04/evidence_schema_alignment_red.json
python test_reports/f37/hsg/h01/tools/check_h01.py --files test_reports/f37/hsg/h04/tmp/instance_red_without_asserted_at.md `
  --json-out test_reports/f37/hsg/h04/evidence_schema_alignment_red_asserted_at.json
```

| 反证 | exit | rule | pointer | message |
|---|---|---|---|---|
| 注回 `schema_path` | 1 | `L-01` | `/schema_path` | Additional properties are not allowed ('schema_path' was unexpected) |
| 删除 `asserted_at` | 1 | `L-01` | `/claims/0/asserted_at` | 'asserted_at' is a required property |

### 8.6 注册表与 H-04 校验器复跑

- `scopes.yaml` **未改动**：`scopes = 14`、`derivation_rules = 37`（未新增 `f37/b7-legacy`）。
- `validate_scopes.py`（显式 `--registry/--positive/--negative`）复跑：positive 28/28、negative 13/13，`RESULT: PASS`，exit 0（`evidence_green.json` 已更新）。
- `red_first.json` 追加 `p1_cleanup_runs`（green + 两条 red + registry 复跑）；旧 runs 保留不改。

### 8.7 状态与未闭合项

- **H-04 任务 = 未闭合，待 G-HSG-W1 复审**（本叶不宣称 W1/F37/C-HSG-5 闭合）。
- 未闭合：H-02 未实现（legacy 豁免分支、L-03/L-06、注册表读取均无机械证据）；模板本身含占位符，按当前口径不参与 L-07（实例化后才声明）。
- 已更正：R-1′ 轮「H-01 DEFAULT_REGISTRY 字面量损坏」为控制台编码误判，实际默认运行可用（见 §7.5-1 更正），以 GL-0 复核为准。
