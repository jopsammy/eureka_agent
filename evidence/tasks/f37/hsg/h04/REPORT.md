# H-04 · scope 注册表 + 文档模板 · REPORT

> 叶：f37/homura-s-gun W1 · H-04（`general`）
> 单写面：`modules/模块13_Homura-s-gun锚点契约/core/scopes.yaml`、`.../templates/anchor_doc_template.md`、`test_reports/f37/hsg/h04/**`
> 未宣称 W1 / F37 / C-HSG 闭合；未提交 git；未跑 live；未写 `public/`、`.anchors/`、core 实现、validators、extractors。

---

## 〇、三段交接

### (1) 工程过程

1. 读 spec §4.1（Scope 实体）/§5.1–5.2（声明契约）/§六 L-02/§7.1（cluster_key）、topology §三（`core/scopes.yaml` 归 H-04）、tasks H-04、checklist A-C4-01/02 + C-HSG-5。
2. 设计 scope 字符串与 `{project,line,phase,environment,owner}` 结构，覆盖 f37 活跃/legacy、S5 支线族、S4.5 合并、S5 主线与通用 `project/line` 形态。
3. 写 `scopes.yaml`：14 scope / 37 派生规则 / 未知策略 / 跨 scope 规则 / cluster_key。
4. 写文档模板 `anchor_doc_template.md`（文档级唯一 `anchor` 块；引用 H-01 草案 schema；不复制定义）。
5. 写本地校验器 `validate_scopes.py`（PyYAML；无网络；deadline；正/反 fixture；退出码可机判）。
6. 跑 GREEN + 三种 RED（伪造 scope/伪造覆盖、改坏注册表），落 `red_first.json` 与 4 份 JSON 证据。

### (2) 交接状态

- **H-04 交付物 = 已完成**（注册表 / 模板 / 校验器 / fixture / 红先证 / 证据）。**任务闭合 = 未最终签收**（叶不越级宣称闭合；待 W2 复审/最终签收）。
- `A-C4-01`（注册表：合法项通过、未知 scope 拒绝）= **证据已具备，待独立复核**。
- `A-C4-02`（跨 scope claim：覆盖合法、非法覆盖拒绝）= **证据已具备，待独立复核**。
- `C-HSG-5` = **未闭合**（需 GN-004/人类验收，非本叶权限）。
- 未闭合项：H-01 草案 schema（`test_reports/f37/hsg/h01/draft/anchor.schema.json`）当前不存在（H-01 并行未落盘），模板仅按 spec 约定引用路径，未做交叉校验；H-02 尚未实现，无法验证其确实读取本注册表。〔更正 2026-10-30：H-01 schema 已存在（14 字段）；H-02 已交付；以 §十 为准〕
- 下一接续：GL-0 收口 → GN-004 复核 `scopes.yaml` + 模板 + 证据 → H-02/H-06/H-08 以本注册表为唯一真相源接入。

### (3) 最终结果

- 产物：`core/scopes.yaml`、`templates/anchor_doc_template.md`、`test_reports/f37/hsg/h04/{validate_scopes.py, red_first.json, REPORT.md, LEDGER.md, evidence_*.json, fixtures/*}`。
- 机判：GREEN exit 0（positive 28/28 + negative 13/13）；RED accept 断言 exit 1（两条规则精确命中）；RED detect exit 0（missing=[]）；坏注册表 exit 2。
- 无产品代码、无 live、无 `public/` / `.anchors/` 写入。

---

## 一、scope 模型与设计决策

### 1.1 结构

`Scope = {project, line, phase, environment, owner}`（spec §4.1），注册表额外携带 `parent / status / description / allowed_path_prefixes / aliases / supersedes`。

- **canonical 形态**：`<project>/<line>[/<phase>][@<environment>]`；扁平分支线沿用既有语料短形（`f34`、`s4-5`、`s5`），长形 `eureka/f34` 仅作 alias。
- **父链**：`scopes[].parent` 单亲链决定跨 scope 继承；`f37` 为聚合根（无路径、不作新 claim 落点）。
- **状态三值**：`active`（f37、f37/homura-s-gun、s5）/ `legacy`（f37/b7 与已闭合支线、s4-5）/ `deprecated`（当前无；保留 `S-SCOPE-DEPRECATED` 拒绝路径）。

### 1.2 备选方案与否决理由

| 方案 | 否决理由 |
|---|---|
| 一律 `eureka/<line>` 长形作 canonical | 与既有 86 锚点 / spec / 证据目录语料不一致，迫使全量重名；改用短形 + alias。 |
| 每个 `converge-s45-*` 独立 scope | 碎片化（spec §十二风险）；合并入 `s4-5` 并保留 alias。 |
| scope 用自由字符串 + 正则 | 无法满足 L-02「不在注册表即拒绝」，也无法稳定 cluster_key。 |
| 路径派生用裸字符串前缀 | `test_reports/f37/w` 会误命中 `wombat/`；改为段边界匹配（`p == pre` 或 `p.startswith(pre + '/')`）。 |
| 未知 scope「先告警后接受」 | 违反 I8「无效/无证据只能进 UNVERIFIED/QUARANTINED，不得静默当 OK」；采用 `reject + quarantine_only`。 |
| 继承靠项目名推断 | 无法表达 f37 根与 legacy b7 的关系；显式 `parent` 链更可验证。 |

### 1.3 scope 清单（14）

| scope | project / line | parent | status | 覆盖 |
|---|---|---|---|---|
| `f37` | f37 / — | — | active | programme 聚合根（无路径，仅继承） |
| `f37/homura-s-gun` | f37 / homura-s-gun | f37 | active | spec 四锚、模块13、`test_reports/f37/hsg/` |
| `f37/b7` | f37 / b7 | f37 | legacy | 旧 f37 spec、`test_reports/f37/w1..w7`、`CONTRACT.md`、`.anchors/` |
| `f34` | eureka / f34 | — | legacy | `f34-subagent-hang-guard` + `test_reports/f34` |
| `f27` | eureka / f27 | — | legacy | `f27-agent-cluster-tree` + `test_reports/f27` |
| `f30` | eureka / f30 | — | legacy | `f30-brand-presentation` + `test_reports/f30` |
| `f31` | eureka / f31 | — | legacy | `f31-architecture-audit` + `test_reports/f31` |
| `f33` | eureka / f33 | — | legacy | `f33-cherry-skill-harvest` + `test_reports/f33` |
| `f24` | eureka / f24 | — | legacy | 3 个 f24 spec + `test_reports/f24` |
| `f23` | eureka / f23 | — | legacy | 2 个 f23 spec + `test_reports/f23` |
| `f13` | eureka / f13 | — | legacy | `f13-infra-sweep` spec + documents |
| `f14` | eureka / f14 | — | legacy | `f14-session-abstraction` |
| `s4-5` | eureka / s4-5 | — | legacy | `converge-s45-unified`、`converge-s45-render-alignment`、`test_reports/s45_t18`（合并） |
| `s5` | eureka / s5 | — | active | `s5-finalization` |

alias 摘要：`b7 → f37/b7`；`eureka/<flat> → <flat>`；`s4.5 / s45 / converge-s45-unified / converge-s45-render-alignment → s4-5`（大小写不敏感）。

### 1.4 派生规则（37 条）

- 规则来源 = `scopes[].allowed_path_prefixes`，在 `derivation_rules[]` 显式镜像；校验器强制两者一致（`S-REG-DRIFT`），杜绝双份漂移。
- **最长前缀优先**；等长按 `rule_id` 升序；**无命中 → null + `S-DERIVE-NOMATCH`**；同长多 scope → `S-DERIVE-AMBIGUOUS`。
- 路径归一：正斜杠、去 `D:/eureka_agent` / `./`、去尾斜杠；匹配大小写不敏感（Windows 语义），canonical 字符串保持原样。
- 例：`test_reports/f37/w7/... → f37/b7`；`test_reports/f37/hsg/... → f37/homura-s-gun`；`.anchors/... → f37/b7`（legacy 归档）；`test_reports/f37/unknown_dir/... → null`。

### 1.5 未知 scope 策略

`unknown_scope_policy.action = reject`、`active_set = false`、`quarantine_only = true`、`quarantine_bucket = legacy/quarantine`、`rule_id = S-UNKNOWN-SCOPE`。拒绝必须带原因（scope 字符串 + 规则），声明块只能进隔离区，不得静默接受/丢弃。

### 1.6 跨 scope 规则

1. **继承**：查询 scope 的生效 claim = 自身 + `parent` 链；祖先 claim 标 `inherited_from`。
2. **唯一性**：同 `(scope, subject, claim_type)` 至多一个活跃 claim（`superseded/retracted/archived` 除外）→ `S-CROSS-UNIQUE`。
3. **窄覆盖宽**：后代覆盖祖先同键 claim 必须 `supersedes` 指向该 claim 且 `generation == target.generation + 1`；否则 `S-CROSS-OVERRIDE`（隐式覆盖 = 拒绝）。
4. **supersedes 目标**：必须同 subject/claim_type 且存在；同 scope 替换世代递增 → 违规 `S-CROSS-SUPERSEDES`。
5. **冲突不选边**：显式 `conflicts_with` 未消解或继承链同键多活跃 → `S-CROSS-CONFLICT`，裁决归 Homura/GN-004/人类。
6. **deprecated scope** 拒绝新 claim（`S-SCOPE-DEPRECATED`）。

### 1.7 cluster_key（与 H-08 同口径）

`{scope}::{claim_type}`，分隔符 `::`（例 `f37/homura-s-gun::closure`），纯字符串派生、无时间/顺序/随机成分；**H-08 必须读取本块，不得写死分隔符**。

---

## 二、文档模板要点

- 全文**唯一** fenced ` ```anchor ` 块（机械校验：fence 数 = 1；块内 JSON 可解析）；其余为正文/规则说明。
- 块内：`schema: anchor/v1`、`schema_path`（只引用 H-01 草案路径）、`scope`、`claims[]`（id/subject/claim_type/asserted_status/asserted_by/generation/supersedes/status/body_hash/evidence/authority/valid_until/provenance）。
- `body_hash` 明确定义为**剔除 anchor 块后**正文的 sha256；正文编辑不无故过期。
- 明确责任边界：**执行者（agent/subagent）不写锚点**；Homura 维护/正式化，GN-004 独立审查，写后必须 `anchor_validate`，block 级错误回滚/隔离。
- 含 Homura 正式化清单（L-02/L-04/L-05/L-06/L-07/L-08 + 跨 scope 覆盖）。

---

## 三、与 H-01 / H-02 / H-08 的口径联动

| 对象 | 口径 |
|---|---|
| **L-02 唯一真相源** | `scopes.yaml` 是 scope 合法性的唯一真相源；任何校验器/提取器/折叠器不得另立枚举。 |
| **H-01 schema** | `scope` 字段只做**字符串约束**（如 `type: string`, `minLength: 1`），**不复制枚举**；枚举判定归 L-02 + 本注册表。 |
| **H-02 anchor_validate** | 必须**读取**本注册表（`scopes[].scope` + `aliases` + `status`），不得写死；L-02 违规输出 `S-UNKNOWN-SCOPE` 语义；跨 scope 覆盖按本文件 `cross_scope_rules`。 |
| **H-08 星座折叠** | 读取 `cluster_key` 块；键 = `{scope}::{claim_type}`。 |
| **H-05 legacy** | `.anchors/` 派生到 `f37/b7`（legacy），只读归档，不重新声明为新状态。 |

> 风险：H-01 草案尚未落盘，`schema_path` 目前是「约定路径」而非已存在文件；H-01 落盘后需回读确认字段名与本模板一致（尤其 `schema_path` 是否属于 schema 允许字段——若不允许应由 H-01 裁决，本模板届时同步）。此风险已登记，不在本叶自行扩权解决。

---

## 四、证据与红先证

| 项 | 结果 | 文件 |
|---|---|---|
| GREEN（正向） | exit 0；positive 28/28、negative 13/13 | `evidence_green.json` |
| RED（改坏合法 fixture → 验收断言失败） | exit 1；`S-UNKNOWN-SCOPE` + `S-CROSS-OVERRIDE` | `evidence_red_accept_assertion.json` |
| RED（检测判定） | exit 0；`detected=[S-CROSS-OVERRIDE, S-UNKNOWN-SCOPE]`、`missing=[]` | `evidence_red_detect.json` |
| RED（器械自检：坏注册表） | exit 2；`S-REG-STRUCTURE` ×2 | `evidence_red_registry.json` |
| 汇总 | 见 `red_first.json` | — |

器械自检（§4.13）：① 注册表确实被读取 —— 坏注册表 exit 2 且报 version/scopes；② fixture 确实被执行 —— 28+13 用例逐条列出；③ 判据非恒真 —— 改坏后同一断言 exit 1。

未做（明确边界）：未做 120s 级长压测（本批为纯本地毫秒级校验，elapsed 21–110 ms）；未做 H-02 八规则；未做 UI/live。

---

## 五、未闭合项与风险

1. **H-01 草案对接（R-1′ 已处理模板侧）**：H-01 schema 已落盘；模板原 `schema_path` 顶层字段与其 `additionalProperties:false` 冲突，已按 R-1′ 删除并完成 schema 实例验证（见 §七）。遗留：H-01 `check_h01.py` 的 `DEFAULT_REGISTRY` 路径字面量损坏，默认运行不可用，须显式 `--registry`。
2. **H-02 未实现**：无法机械证明其读取本注册表；本叶只提供 registry 与规则语义。
3. **legacy 状态判定**：f34/f27/f30/f31/f33/f24/f23/f13/f14 标 `legacy` 依据 current-note 的收官记录；若某线重启，需 GL-0 改 status 并留痕（注册表变更须登记）。
4. **scope 覆盖不完全**：未登记 f35/f36/f32 等支线与 `test_reports/instances` 等共享证据域；按「未知 → null → 拒绝」保守处理，后续按需增补（避免一次性铺全导致碎片化与维护负担）。
5. **`conflicts_with` 语义**：当前按「未消解即 `S-CROSS-CONFLICT`」处理；其消解载体（新 generation + authority）由 H-07/H-02 细化。
6. **三值状态**：H-04 任务 = 未闭合；A-C4-01/A-C4-02 = 证据具备待独立复核；C-HSG-5 = 未闭合。

---

## 六、复算命令

```powershell
python test_reports/f37/hsg/h04/validate_scopes.py `
  --registry "modules/模块13_Homura-s-gun锚点契约/core/scopes.yaml" `
  --positive test_reports/f37/hsg/h04/fixtures/positive.json `
  --negative test_reports/f37/hsg/h04/fixtures/negative.json `
  --json-out test_reports/f37/hsg/h04/evidence_green.json
```

> 本机直调 `node.exe` 受安全层限制的问题不涉及本批（纯 Python，无子进程、无网络、无窗口）。

---

## 七、R-1′ 模板-schema 对齐修正（2026-10-30 续接，同一 task_id）

### 7.1 触发事实

- `test_reports/f37/hsg/h01/draft/anchor.schema.json` 顶层 `additionalProperties: false`，顶层仅 `schema / scope / claims`。
- H-04 模板 anchor 块原含顶层 `schema_path` → 按 H-01 schema 必被 `L-01` 拒绝（H-01 fixture `invalid_L01_top_extra_field.md` 固化）。
- 字段说明表原把 `schema_path` 列为固定字段。

### 7.2 修正内容（仅原写面）

1. **删除**模板 anchor 块顶层 `"schema_path"`；schema 依据改为在 §三说明区与文首引用路径（不进机器块），并注明「顶层额外字段会被 L-01 拒绝」。
2. **字段表**：`schema` / `schema_path` 行合并为 `schema` 单行；明确 schema 路径只作说明区引用，不是机器块字段。
3. **claim 字段集合核对**（对 H-01 schema）：块内 13 个 claim 字段与 schema `required` 完全一致，未包含 `additionalProperties:false` 之外的字段；**无** `asserted_at` / `basis_key`（二者只出现在 spec §4.1 实体草图，不在声明块）。
4. **枚举/格式收敛**（同批发现的不一致）：
   - `asserted_by.kind`：`agent|human|subagent` → 补 `system`；
   - `evidence.kind`：补 `other`；
   - `authority.kind`：由 `human|gn004` 扩为 schema 全枚举 `human|gn004|rule_engine|system_auto|none`（并保留「闭合类必须 human/gn004」的 L-04 说明）；
   - `decided_at` 占位改为 `ISO-8601-date-time`；
   - `status` 说明列全 9 值枚举；`valid_until` 说明改为「seq/time/dependency 至少一项」。

### 7.3 改前/改后 diff 摘要

- 全文 diff：`test_reports/f37/hsg/h04/tmp/template_diff.txt`（70 行 unified diff）
- 改前快照：`tmp/template_before.md`；改后快照：`tmp/template_after.md`
- 关键 diff：
  - `- "schema_path": "test_reports/f37/hsg/h01/draft/anchor.schema.json",`（删除）
  - `+ > **schema 依据（说明区引用，不进机器块）** … additionalProperties:false … L-01 拒绝 …`
  - `- | \`schema\` / \`schema_path\` | …` → `+ | \`schema\` | 固定 anchor/v1（discriminator）… 不是机器块字段。`
  - 枚举三处（asserted_by / evidence.kind / authority.kind）与 `decided_at` 占位。

### 7.4 schema 实例验证（PASS）

> **注（P1 轮）**：本节 13 字段实例已被 §八 的 14 字段实例（含 `asserted_at`）取代；当前有效证据以 §八 为准，本节保留为 R-1′ 历史留痕。

用 `tmp/make_instance_and_diff.py` 将模板中全部 `<...>` 替换为合法具体值，生成 `tmp/anchor_doc_template_instance.md`（顶层 keys = `claims/schema/scope`，claim keys 13 个，`schema_path_present=False`，块内剩余占位符 = 0），再用 H-01 工具验证：

```powershell
# 1) 修正 body_hash（H-01 提供）
python test_reports/f37/hsg/h01/tools/check_h01.py --fix-body-hash `
  test_reports/f37/hsg/h04/tmp/anchor_doc_template_instance.md
# -> sha256:31f728fb475f98a440231752ca803d496f5cb6b2e7a37f7e27eed8dd1a3d35f5 (exit 0)

# 2) schema + 文档级唯一块 + L-02/L-04/L-05/L-07/L-08 + body_hash
python test_reports/f37/hsg/h01/tools/check_h01.py `
  --registry "modules/模块13_Homura-s-gun锚点契约/core/scopes.yaml" `
  --files test_reports/f37/hsg/h04/tmp/anchor_doc_template_instance.md `
  --json-out test_reports/f37/hsg/h04/evidence_schema_alignment.json
```

- **PASS**：`violations=0 rules=[]`，`verdict=PASS`，exit 0（`evidence_schema_alignment.json`）。

**RED（证明该修正点确有区分力）**：把 `schema_path` 重新注入实例 → `tmp/instance_red_with_schema_path.md`：

```powershell
python test_reports/f37/hsg/h01/tools/check_h01.py `
  --registry "modules/模块13_Homura-s-gun锚点契约/core/scopes.yaml" `
  --files test_reports/f37/hsg/h04/tmp/instance_red_with_schema_path.md `
  --json-out test_reports/f37/hsg/h04/evidence_schema_alignment_red.json
```

- **FAIL（预期）**：`rule=L-01`，`pointer=/schema_path`，`message=Additional properties are not allowed ('schema_path' was unexpected)`，exit 1（`evidence_schema_alignment_red.json`）。与 H-01 `invalid_L01_top_extra_field.md` 口径一致。

### 7.5 与 H-01/H-02 的未决口径

1. **H-01 `DEFAULT_REGISTRY` 字面量损坏**：`check_h01.py` 第 44 行路径被写成乱码（`ģ��13_Homura-s-gunê����Լ`），默认调用无法加载注册表；本叶验证全部显式 `--registry`。需 H-01 修正或由 GL-0 归一，不属 H-04 写面。
   **更正（P1 轮）**：该判断为**本叶控制台编码显示造成的误判**。P1 轮以默认 `--registry` 运行 `check_h01.py --files`（不传 `--registry`）实测 `violations=0`、exit 0，说明默认注册表路径实际可用；此前「字面量损坏」结论撤回，以 GL-0 复核为准。
2. **H-01 schema 的 `subject.kind` 注释称「from the H-04 document template」**：现模板枚举与 schema 一致；若 H-04 未来扩 kind，须同步 schema（H-01）——扩枚举属契约变更，不由 H-04 单方决定。
3. **H-02 仍未实现**：`scope` 读取注册表、L-03/L-06 等 Mechanical 校验无证据；本叶不代偿。
4. **模板占位符 vs L-07**：模板本身含 `<...>`，不能直接作为已声明文档通过 check_h01；这是模板属性（实例化后才声明），已在正式化清单要求全部替换。若未来需要「模板也必须可校验」，需要 H-01 提供模板豁免通道——当前口径为**模板不参与 L-07**。
5. 三值状态不变：**H-04 任务未闭合**；A-C4-01/02 证据具备待独立复核；C-HSG-5 未闭合。

---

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

`tmp/make_instance_and_diff.py` 重新生成 `tmp/anchor_doc_template_instance.md`：全部占位符替换为合法具体值；`asserted_at=2026-10-30T00:00:00Z`、`decided_at=2026-10-30T00:00:05Z`；`evidence.kind=file` 且 hash = `sha256(REPORT.md)` 真实值；`valid_until={"dependency": "sha256:<同 evidence hash>"}`；块内 claim 字段 = **14**、顶层 keys = `claims/schema/scope`、`schema_path_present=False`、剩余占位符 = 0。**脚本现自行按 H-01 口径计算并回填 `body_hash`**（GL-0 复核修复，见 §九），不再依赖 `--fix-body-hash`；下方第 1 步仅作交叉复核。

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

- **W1 已闭合（CAUTION-PASS）；H-04 叶任务证据具备，待 W2 复审/最终签收**（本叶不宣称 F37/C-HSG-5 闭合）。
- 未闭合：H-02 未实现（legacy 豁免分支、L-03/L-06、注册表读取均无机械证据）；模板本身含占位符，按当前口径不参与 L-07（实例化后才声明）。
- 已更正：R-1′ 轮「H-01 DEFAULT_REGISTRY 字面量损坏」为控制台编码误判，实际默认运行可用（见 §7.5-1 更正），以 GL-0 复核为准。

## 九、GL-0 复核修复：make_instance body_hash（2026-10-30，同一 task_id）

### 9.1 问题

GL-0 复核时直接运行 `tmp/make_instance_and_diff.py`，脚本把 `body_hash` 写为全 0 占位，依赖外部 `--fix-body-hash` 补救；重跑即复位，`check_h01.py` 报 `H01-BODYHASH@/claims/0/body_hash`（exit 1）。该脚本不满足「可复现」。

### 9.2 修复（仅原写面）

`tmp/make_instance_and_diff.py`：

1. **内嵌 H-01 口径的 body_hash 计算**：动态加载 `test_reports/f37/hsg/h01/tools/check_h01.py`，复用其 `extract_blocks` + `body_hash`（剔除整个 fenced `anchor` 块含 fence 行、UTF-8、LF 源），**写盘前计算并回填**，不再留下全 0。
2. **evidence.hash = 当前被引文件真实 sha256**（`test_reports/f37/hsg/h04/REPORT.md`）；`valid_until.dependency` 与 evidence.hash 同值。
3. **写盘后自检**：重新从磁盘读取并复算 body_hash，断言与块内声明一致、无零哈希残留、无占位符残留。

不涉及注册表、模板结构、`public/`、`.anchors/`。

### 9.3 结果

| 项 | 值 |
|---|---|
| `body_hash` | `sha256:401e8f38039f953b956e7a2323b1240034d4c9f24daf2b278dde788ee3211869` |
| claim 字段数 | 14（required 14） |
| 顶层 keys | `claims / schema / scope`（无 `schema_path`） |
| evidence | `kind=file`，hash = `sha256(REPORT.md)`，`dependency` 与之一致 |
| `check_h01.py --files tmp/anchor_doc_template_instance.md` | `violations=0`，exit 0（`evidence_schema_alignment.json`） |

### 9.4 幂等性（重复运行仍 PASS）

连续两次运行同一脚本并各自校验，结果一致：

- run #1：`body_hash = sha256:401e8f38…11869` → check exit 0；
- run #2：同一 `body_hash` → check exit 0（实例逐字节相同）。
- 证据：`tmp/idempotency.json`（两次 digest + 两次 check 结果）。

### 9.5 反证（仍精确命中）

| 反证 | exit | rule | pointer |
|---|---|---|---|
| 注回 `schema_path` | 1 | `L-01` | `/schema_path` |
| 删除 `asserted_at` | 1 | `L-01` | `/claims/0/asserted_at` |

证据：`evidence_schema_alignment_red.json`、`evidence_schema_alignment_red_asserted_at.json`（由修复后的实例重新生成，避免旧实例污染）。

### 9.6 状态

**W1 已闭合（CAUTION-PASS）；H-04 叶任务证据具备，待 W2 复审/最终签收**；本次仅修复证据可复现性，不宣称 F37/C-HSG-5 闭合，未提交 git。

## 十、P2-7 文档一致性更正（2026-10-30，同一 task_id；仅文档）

> **指针**：以下历史小节保留原文、不回删；其过期表述**以本段为准**：
> - §〇(2) 第 26 行（「H-01 schema 当前不存在 / H-02 未实现」——R-1′ 时点事实，已就地加更正）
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
- 状态：**W1 已闭合（CAUTION-PASS）；H-04 叶任务证据具备，待 W2 复审/最终签收**；未提交 git。
