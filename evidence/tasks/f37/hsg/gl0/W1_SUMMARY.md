# f37 Homura-s-gun · W1 汇总（GL-0）

> 日期：2026-10-30
> 范围：仅 W1（H-00 / H-01 / H-04 / H-05）+ G-HSG-W1 聚焦审查。
> 结论：**W1 已闭合（CAUTION-PASS 级；P0=0、P1=0）**；G-HSG-W1 同会话复审确认；W2/W3 未启动；**F37 未闭合**。

---

## 一、三段交接

### (1) 工程过程

1. 人类批准 H1，W1 启动（H-00 → H-01；H-04 / H-05 并行）。
2. GL-0 并行派发 H-00 / H-04 / H-05；捕获 `task_id`；H-00 完成后派发 H-01。
3. GL-0 回填 `tasks.md` §一 与各叶 `LEDGER.md`；核对写面互斥。
4. GL-0 复跑四叶检查，处置两项集成缺口（R-1 写面登记、R-1′ 模板-schema 对齐）。
5. G-HSG-W1 独立审查（GN-004）= CAUTION-PASS（P0=0；P1-1~P1-5、P2-1~P2-9）。
6. GL-0 按审查登记未闭合项与更正；更新 tasks/checklist 的 W1 状态。

### (2) 交接状态

- **W1 = 未闭合**（叶级完成 + 警示放行；P1 未处置）。
- **W2 / W3 = 未启动**。
- **F37 = 未闭合**。
- `.anchors` / 账本 / `public` / 共享核桥：均未写入。

### (3) 最终结果

- 四叶产物 + 红先证 + 完整性证据在案。
- GN-004 结论 = CAUTION-PASS（P0=0）；可进入 GL-0 汇总。
- 下一步：由人类裁决 P1-5 与是否启动 W2；本汇总不自动解锁 W2。

---

## 二、`task_id`（逐字）

| 角色 | `task_id` | 状态 |
|---|---|---|
| H-00 | `ses_e75f3ebd1ffeKJ5iivQJFw1S6S` | 叶级完成 |
| H-01 | `ses_e75dfe293ffe4Erlm0IAhDF9Me` | 叶级完成 |
| H-04 | `ses_e75f3d01fffe61KBfHRm95Z6kN`（含 R-1′ 同 ID 续接） | 叶级完成 |
| H-05 | `ses_e75f3b07affeUXC9vd176Tw0Zb` | 叶级完成 |
| GL-0 | 当前不可判定（人类直接拉起；未观察到 `task` 工具返回的 `task_id`） | 集成完成，待汇总 |
| G-HSG-W1 | `ses_e75cc75d8ffeSn6oazaLmQ1y1p` | CAUTION-PASS（P0=0） |

第二落点：`test_reports/f37/hsg/hXX/LEDGER.md`。

---

## 三、产物

| 叶 | 主要产物 |
|---|---|
| H-00 | `.trae/specs/工程目录拓扑.md`（模块13 登记；总数 13→15；模块12 以 §八 为权威补充）；`test_reports/f37/hsg/h00/**`（diff、基线、check、red_first、REPORT、LEDGER） |
| H-01 | `test_reports/f37/hsg/h01/draft/anchor.schema.json`；`examples/valid_document.md`；2 正 / 11 反 fixture；`tools/check_h01.py`；`PROPOSAL.md`；证据与 LEDGER |
| H-04 | `modules/模块13_Homura-s-gun锚点契约/core/scopes.yaml`（14 scope / 37 派生规则）；`templates/anchor_doc_template.md`；`test_reports/f37/hsg/h04/**` |
| H-05 | `test_reports/f37/hsg/h05/**`（分类表、legacy 文档级块草案、归档方案、封存脚本未执行、完整性前后哈希、红先证） |

---

## 四、GL-0 独立复跑

| 命令 | 结果 |
|---|---|
| `python test_reports/f37/hsg/h00/check_topology.py` | GREEN，exit 0；总数 15；实存 15；未登记 0 |
| `python test_reports/f37/hsg/h01/tools/check_h01.py` | valid 3/3；invalid 15/15；mismatches=0；body_hash 两跑成立；exit 0 |
| `python test_reports/f37/hsg/h04/validate_scopes.py --registry ... --positive ... --negative ...` | positive 28/28；negative 13/13；RESULT PASS；exit 0 |
| `python test_reports/f37/hsg/h05/tools/classify_legacy.py` | 62 + 12 + 12 = 86；status 74/8/4；cross 66/20/74；integrity_unchanged=true；exit 0 |

---

## 五、H-00 拓扑 diff 摘要

- `修订记录 v7`：模块13 登记；§八 为模块12 权威补充。
- §一：`13 个模块目录` → `15 个`；枚举补模块12/13；树新增 `模块13_Homura-s-gun锚点契约/`。
- §二：表头行数 13→14（模块12 见 §八）；新增模块13 六列行；**GL-0 修复 §二 表格断行**（模块11/模块13 行归入表格）。
- §三：新增注记 v7（只读依赖模块0/1/2/3；无反向依赖；不写 `.anchors`/共享面）。
- §四：新增 `S5 / f37 W1` 分阶段启用行。
- §五：新增模块13 级 AGENTS 生成时机。
- 独立 difflib：21 insertions / 2 deletions / 9 hunks（H-00 原 diff 口径一致）。

---

## 六、H-05 三桶与差异

| 桶 | 数量 | 取数源 |
|---|---|---|
| `legacy_placeholder` | 62 | 嵌套 `handover_sections.final_result.content_fingerprint == 69fcde9f…` |
| `legacy_unbacked` | 12 | 其余零事件 |
| `legacy_open` | 12（8 未闭合 + 4 已闭合） | `anchor.id ∩ ledger.checkpoint_ref ≠ ∅` 且非占位 |
| **合计** | **86** | 互斥并集 |

- status：74 当前不可判定 / 8 未闭合 / 4 已闭合（相容）。
- 交叉属性（不可相加）：66 零事件 = 54 + 12；20 有事件 = 8 + 12；74 noClaim = 54 + 8 + 12。
- 只读归因：账本 10,158 行；distinct refs 960 = 940 非锚点 + 20 锚点；940 = 205/394/1/340；空 ref 1,032 = 995 `状态_标注` + 37 `审查_结论`。
- legacy 注记：**6,498 = 6,486 “永久不一致” + 12 B7 行**；spec “约 6,480” 差 **+6**（append-only），如实登记、未凑数。
- 完整性：`.anchors` 87 文件 + 账本 SHA256 `225a7d74…e6e46f`，分类前后全等。
- **940/995 未治愈**；写侧 CH-HSG-1 未批，仅只读归因。

---

## 七、H-01 正/反 fixture 与 body_hash

- 合法：3/3 PASS（canonical scope；alias + supersede 链；legacy archived 豁免）。
- 非法：15/15 精确拒绝，pointer 示例：`L-01@/claims/0/authority`、`L-01@/claims/0/asserted_at`、`L-02@/scope`、`L-04@/claims/0/authority/kind`、`L-05@/claims/0/valid_until`、`L-07@/claims/0/asserted_status`、`L-08@/claims/0/evidence/0/ref`、`DOC-UNIQUE@/blocks[1]`。
- `body_hash` 两跑：改正文 → hash 变；改 anchor 块 → hash 不变（`629dcbf4…a596`）。
- schema 草案未写 `public/`；文档级唯一块由工具强制。

---

## 八、G-HSG-W1 首轮结论与当时未闭合项（历史；P1 已清障，见 §十一/§十二）

**CAUTION-PASS（P0=0，无 `[SOFT_BLOCK]`）**。以下 P1 为**首轮**发现，均已处置（见 §十一）；保留原文供追溯。

### P1（须在 H-02 / H-12 前处置）

1. **P1-1**：H-05 legacy 草案 scope `f37/b7-legacy` 未在 H-04 注册表 → 归一到 `f37/b7` 或补登记。
2. **P1-2**：H-05 草案与 `anchor/v1` 不兼容（缺 `status`、claim 级 `scope`/`legacy`/`note`、`evidence.kind=legacy_ref`、`authority.actor=null`、`pending` 哈希）；`validate_draft.py` 必填表漏 `status`。
3. **P1-3**：L-08 将 `.anchors/` legacy 证据一律判自指，与 legacy 归档冲突；需 legacy 例外或 claim 口径。
4. **P1-4**：L-07 `PLACEHOLDER` 子串误报合法值 `legacy_placeholder`；需词边界/合法词表。
5. **P1-5**：spec 与 schema 字段集分歧未裁（§5.2 漏 `status/supersedes/body_hash`；§4.1 含 `asserted_at/basis_key`）；**裁前 schema 不得称契约基线冻结**。

### P2（登记/已修）

- P2-1 / P2-2：H-04 关于 `DEFAULT_REGISTRY` 损坏的断言为**误判**（控制台编码误读；默认运行实际 exit 0、registry 30 名）；H-04 报告残留 “H-01 未落盘 / 模板含 schema_path” 过期表述。**以本汇总为准**。
- P2-3：checklist W1 行与 §五 状态已更新（证据具备 / W1 叶级完成，未闭合）。
- P2-4：tasks 头部已更新；**spec.md 正文按令未改**，仍为 “实施未启动”——留待人类/GN-004 后续裁定。
- P2-5：H-00 报告 “8 处编辑” 与独立 diff（9 hunks/21+/2−）不一致；以独立 diff 为准。
- P2-6：§二 表格断行已由 GL-0 修复。
- P2-7：H-05 `integrity_unchanged` 含 `taken_at`，沙箱 RED 可现假红；原件 before/after 逐字节相同。
- P2-8：GL-0 台账状态已统一。
- P2-9：H-05 “已闭合（本叶证据级）” 措辞已由三值口径覆盖；任务级仍为未闭合。

---

## 九、下一步（建议，非裁决）

- **W1 已闭合（CAUTION-PASS 级；P0=0、P1=0）**；但**不得**宣称 C-HSG-2/5/6/17/18 闭合（仅证据具备，待人类/GN-004 最终签收）。
- **W2 不是自动解锁**，需人类裁决。GN-004 建议：
  - H-06 可在人类裁决后启动（依赖 H-01/H-04）。
  - H-02 建议在 P1-3/P1-4/P1-5 处置后再编码，避免把 legacy 冲突、L-07 误报、必填集分歧固化。
  - P1-1/P1-2 须在 H-12 迁移演练前闭环。
- P1-5 需人类裁决（spec/schema 字段集归一）；裁前不冻结 schema 基线。

---

## 十、边界声明

- 未写 `public/`、`.anchors/`、共享核/桥（4096/8770）、共享 b7；未跑 live；未弹可见窗；未提交 git。
- H-05 封存脚本仅 dry-run / 无 token 拒绝执行；恢复方案未演练（H-12）。
- 本汇总不替代 GN-004 独立审查与人类裁决。

---

## 十一、P1 清障执行（2026-10-30，人类已裁）

| P1 | 处置 | 证据 |
|---|---|---|
| P1-1 | legacy scope 归一到 `f37/b7`；H-04 未新增 scope（仍 14/37） | `h05/legacy-86.anchor.draft.md` scope=`f37/b7`；`h04` validate PASS |
| P1-2 | legacy 86 草案改为合法 `anchor/v1`（86 claims、14 字段、无 claim 级 scope/legacy/note、真实 sha256、无 pending） | `check_h01 --files legacy-86.anchor.draft.md` = 0 violations；`validate_draft.py` = PASS |
| P1-3 | spec §6.2 增加 L-04/L-08 archived legacy 豁免（显式谓词；活跃 claim 不放宽） | H-01 `is_archived_legacy`；活跃 none/`.anchors/` 反 fixture 仍拒 |
| P1-4 | L-07 词边界 + 合法词表；`legacy_placeholder` 不误报；裸 `PLACEHOLDER`/`<...>` 仍拒 | H-01 valid_03 PASS；invalid_L07_bare_placeholder FAIL-as-expected |
| P1-5 | spec §4.1/§5.2/§13.2 落 A：`asserted_at` 进声明块；notary 派生字段不进块；必填集补齐 | spec v2；H-01 schema required 14；H-04 模板 14 字段 |

- 追加验证：H-01 valid 3/3、invalid 15/15；H-04 实例 `violations=0`（反证 `L-01@/schema_path`、`L-01@/claims/0/asserted_at`）；H-05 三桶 62/12/12、status 74/8/4、完整性不变。
- **W1 复审结果**：同会话复审确认 P0=0、P1=0 → **W1 可判闭合（CAUTION-PASS 级）**；仍不得判 F37 闭合。详见 §十二。

---

## 十二、W1 闭合登记（2026-10-30，G-HSG-W1 同会话复审）

- **复审 `task_id`**：`ses_e75cc75d8ffeSn6oazaLmQ1y1p`（同会话续接，未新建）。
- **复审首轮**：P1-1~P1-4 清零；P1-5 残留 2 处 spec 旧字段载体（§5.1 示例缺 `asserted_at`；§6.4 规则 1 旧字段集）。
- **残留修复**：§5.1 示例补 `asserted_at`；§6.4 规则 1 改为「文档级 scope + claim 必填 14 项」并注明 notary 字段不写。
- **最终确认**：P0 = 0、P1 = 0；未引入新 P0/P1；复跑 `check_h01.py` = valid 3/3、invalid 15/15、exit 0；legacy 草案 = 0 violations。
- **闭合结论（原文）**：**W1 可判闭合（CAUTION-PASS 级；P0=0、P1=0）**；仅指 W1 波次闭合，**不等于 F37 闭合**；C-HSG-2/5/6/17/18 当前仅为证据具备，C-HSG-1~19 最终闭合仍须 GN-004 与人类后续签收。
- **P2 遗留（不阻断 W1）**：P2-1 `claim_type` 门待明确；P2-2 L-07 `_` 连接 token 口径；P2-3 `valid_03` 合成 ref 待改真实；P2-4/P2-5/P2-6 文档历史数字；P2-7/P2-8/P2-9 叶报告措辞/计数；P2-10 spec 状态已更新。
- **W2 建议**：不自动解锁；H-06 可在人类裁决后启动；H-02 须先处置 P2-1/P2-2/P2-3；未获指示不启动 W2/W3。
- **边界**：未写 `public/`、`.anchors/`、共享核/桥/共享 b7；未跑 live；未弹可见窗；未提交 git。
