# H-01 · 声明块 schema / 示例草案 · REPORT

> 叶：f37/homura-s-gun W1 · H-01（`general`）· 拉起方 GL-0
> 单写面：`test_reports/f37/hsg/h01/**`（草案 + 示例 + fixture + 工具 + 证据）
> **未宣称 H-01 / W1 / F37 闭合**；未提交 git；未跑 live；未写 `public/**`、`.anchors/**`、模块13 产品代码、四锚正文。
> **scope 唯一真相源** = `modules/模块13_Homura-s-gun锚点契约/core/scopes.yaml`（H-04）；本叶只读。

---

## 〇、三段交接

### (1) 工程过程

1. 独立读取 spec §4.1 / §5.1–5.3 / §六（L-01~L-08）/ §十一 C-HSG-2、topology §三、tasks H-01、checklist A-C1-01/02/03。
2. 读 H-04 产出（`core/scopes.yaml` + `templates/anchor_doc_template.md` + `h04/REPORT.md`）与 H-00 `REPORT.md`（模块13 登记）。
3. 写 `draft/anchor.schema.json`（draft-07，`anchor/v1`，顶层与 claim 均 `additionalProperties:false`）。
4. 写示例 `examples/valid_document.md`（正文 + 唯一 `anchor` 块，2 claims：closure + craft）。
5. 写 4 份合法 + 22 份非法 fixture，非法项逐条钉 `rule + JSON Pointer`（P1/P2/复审后口径）。
6. 写 `tools/check_h01.py`（schema 自检 / fixture 双通过双拒绝 / 文档唯一块 / body_hash 复算 / L-02/L-04/L-05/L-07/L-08 / 红先证 / 两跑证明），90s deadline、纯本地、无网络/无 LLM。
7. 跑 GREEN（4/4 合法通过 + 22/22 非法按预期拒绝）+ 红先证（GREEN exit 0 / RED exit 1）+ body_hash 两跑证明 + 稳定性复跑。

### (2) 交接状态

| 项 | 三值 | 说明 |
|---|---|---|
| H-01 交付物 | **已就位** | schema / 示例 / fixture / 工具 / 证据齐 |
| H-01 任务闭合 | **未闭合** | 叶不越级宣称闭合；待 GL-0 集成 + GN-004 独立复核 + C-HSG-2 验收 |
| A-C1-01（合法双通过） | **证据具备，待 W3 复审** | 4/4 PASS |
| A-C1-02（非法双拒绝） | **证据具备，待 W3 复审** | 22/22 命中预期 rule+pointer |
| A-C1-03（L2/L3 永不 SUPPORTED） | **不在本叶** | checklist 归 C-HSG-15 / H-06；本 schema 仅 `provenance` 枚举，不做 SUPPORTED 语义 |
| C-HSG-2 | **未闭合** | 需 GN-004/人类；正式落 public 由 CH-HSG-2（未批） |

- 未闭合项：见 §七（R-1~R-12），其中 **R-1（H-04 模板 `schema_path`）已由人类裁决 + H-04 R-1′ 解决**（`PROPOSAL.md` 裁决结果）；**R-12（模板缺 `asserted_at`）已于 2026-10-30 关闭**——H-04 模板现含 `asserted_at`（L15/L53/L90/L105，14 字段），实例 0 violations（更正见 §十三）；本轮 P1 清障已落地（§十）。
- 下一接续：GL-0 收口 → GN-004 复核本目录 → H-02 以本 schema + `scopes.yaml` 为基线实现 L-01~L-08 全量 + 批量/性能/必终止。

### (3) 最终结果

- 机判（`evidence_check.json`）：schema 自检 PASS；registry 载入 30 个 canonical+alias 名；**valid 4/4 PASS，invalid 22/22 FAIL-as-expected，mismatches=0**；elapsed ≈0.2s（deadline 90s）。
- 红先证（`red_first.json`）：GREEN exit 0；RED（删 `claims[0].authority`）exit 1 且命中 `L-01@/claims/0/authority` → `red_nonvacuous=true`。
- body_hash 两跑（`red_first.json.body_hash_proof`）：baseline `sha256:629dcbf4…`；改正文 → `sha256:e303df81…`（变）；改块内文本 → `sha256:629dcbf4…`（不变）。
- 稳定性：两次 JSON 输出除 `elapsed_s` 外逐字节一致。
- 无产品代码、无 live、无 `public/` / `.anchors/` / 四锚写入、无 git 操作。

---

## 一、schema 结构（`draft/anchor.schema.json`，anchor/v1）

### 1.1 顶层

| 字段 | 类型/约束 | 说明 |
|---|---|---|
| `schema` | `const "anchor/v1"` | 固定判别符 |
| `scope` | string，`minLength 1`、`maxLength 256`、grammar pattern | **只做格式约束**；枚举不复制（见 §三 L-02） |
| `claims` | array，`minItems 1`、`maxItems 1024`（终止护栏） | 文档级唯一块内承载全部 claim |
| 顶层其它字段 | **拒绝**（`additionalProperties:false`） | 见 `invalid_L01_top_extra_field.md` |

`scope` 的 pattern：`^[A-Za-z0-9][A-Za-z0-9._-]*(/[A-Za-z0-9][A-Za-z0-9._-]*)*(@[A-Za-z0-9][A-Za-z0-9._-]*)?$`。
覆盖 `scopes.yaml` 的 `scope_string_form`（`<project>/<line>[/<phase>][@<environment>]`）与既有短形/别名（`f34`、`s4-5`、`s4.5`、`eureka/f34`）。

### 1.2 claim 必填字段（14 项，全部 required）

| 字段 | 类型/枚举 | 备注 |
|---|---|---|
| `id` | string，pattern `^[A-Za-z0-9][A-Za-z0-9._:/-]*$` | 稳定身份，跨世代不变 |
| `subject` | object `{kind,id}`，`kind ∈ checkpoint/task/document/artifact/other` | 被断言对象 |
| `claim_type` | `closure/evidence/coverage/counter/craft/custom` | `closure` 是 L-04/L-05 的触发类 |
| `asserted_status` | string（自由文本） | schema 不判语义真假 |
| `asserted_by` | object `{kind,actor}`，`kind ∈ agent/human/subagent/system` | **谁说的**，不决定权威 |
| `asserted_at` | string，`format: date-time` | **何时说的**（断言时刻），与 `authority.decided_at`（认证时刻）分离；P1-5=A 起必填 |
| `generation` | integer ≥ 1 | 单调性 = L-06（跨文档，不在此） |
| `supersedes` | `null` 或 string | 第 1 代为 null；目标校验 = L-06 |
| `status` | `declared/active/closed/reopened/superseded/retracted/archived/quarantined/unverified` | 词汇来自 spec §4.6 + I8 |
| `body_hash` | `^sha256:[0-9a-f]{64}$` | 剔除整块后正文哈希（§二） |
| `evidence` | array（可空） | 空数组 ⇒ 只能 `unbacked`（I8 / L-03 域） |
| `authority` | object `{kind,actor,decided_at}`，`kind ∈ human/gn004/rule_engine/system_auto/none` | **schema 允许 none/rule_engine**；L-04 拒绝闭合类用它们 |
| `valid_until` | object，`seq`/`time`/`dependency` 至少一个（`anyOf`） | 闭合类不得永久有效（L-05） |
| `provenance` | `declared/structured/heuristic/llm` | 后两者只提案（H-06 保证不产生 SUPPORTED） |

`evidence[]` 项 = `{kind ∈ report/event/test/decision/file/other, ref, hash}`；`authority.kind=none` 约定 `actor="none"` + `decided_at` 记录声明时刻（见 PROPOSAL P-4）。

### 1.3 刻意**不**放进 schema 的东西

- **不做** sidecar / 逐锚点文件形态：一份文档只有一个 fenced `anchor` 块（`DOC-UNIQUE`，由工具强制，JSON Schema 无法表达）。
- **不做** 跨文档 `generation` 单调性 / `supersedes` 目标存在性（L-06）。
- **不做** scope 枚举（L-02）、证据存在/哈希匹配（L-03）、SUPPORTED 语义、自指语义判定。
- `$comment` 用于注释性说明（schema 内允许，不属于数据字段）。

---

## 二、哈希语义表（防五个同族哈希混用）

| 名称 | 算在什么对象上 | 剔除什么 | 何时重算 | 用途 | H-01 关系 |
|---|---|---|---|---|---|
| `content_hash` | 规范化 claim 字段 | 不含正文、不含时间戳 | claim 变化 | 身份/幂等/世代 | **不落声明块**（P1-5=A：notary 派生；写进块即 L-01） |
| `body_hash` | 文档正文 | **剔除整个 `anchor` 块（含围栏行）** | 正文变化 | 正文证据 / 避免误判过期 | **本叶定义 + 可复算**（工具 `body_hash()`） |
| `evidence.hash` | 被引用证据文件/事件 | 无 | 证据变化 | 绑定 witness | schema 只做格式（pattern），**匹配判定 = L-03 / H-02** |
| `witness` | `(evidence, authority, target, time)` 派生验证结果 | — | 求值时 | 不落盘 | 不在本叶（H-02/H-07） |
| `anchor root` | 叶子 `(content_hash, generation, scope, status)` 的 Merkle 根 | — | 变更路径 | 全局完整性/证明 | 不在本叶（H-07） |

**body_hash 归一化口径（本叶实现，供 H-02 对齐）**：

```
1) 文本 UTF-8 读取；CRLF / CR → LF（统一 LF）。
2) 定位唯一的 fenced ```anchor 块：开围栏行 `^\s{0,3}`{3,}\s*anchor\s*$`，
   闭围栏行 `^\s{0,3}`{3,}\s*$`（围栏行本身也剔除）。
3) 其余行原样拼接（不做额外 trim、不做行尾空白归一）。
4) sha256(UTF-8 bytes) → "sha256:" + 64 hex（小写）。
```

两跑证明（`red_first.json.body_hash_proof`，示例文档）：

| 跑 | 动作 | body_hash | 结论 |
|---|---|---|---|
| 基线 | 无 | `sha256:629dcbf4…a596` | — |
| 改正文 | 末尾追加一行正文 | `sha256:e303df81…5c38` | **变**（符合 I7） |
| 改块 | `asserted_status` 块内加字 | `sha256:629dcbf4…a596` | **不变**（块被剔除） |

---

## 三、L-01~L-08 与 schema / H-01 工具 / H-02 的分工

| rule | schema（`anchor.schema.json`） | H-01 工具（本叶） | 留给 H-02 / 其他 |
|---|---|---|---|
| **L-01** schema/必填/枚举 | **唯一来源**：required / enum / pattern / type / `additionalProperties:false` | 把 schema 违规**打上 `L-01` 标签**并给 JSON Pointer | H-02 复用同一 schema（不另立第二套枚举） |
| **L-02** scope 缺失/未注册 | 仅**格式**（pattern） | **读 `scopes.yaml` 的 `scope` + `aliases`** 判定；未知 → `L-02@/scope` | H-02 同样读注册表（禁写死枚举） |
| **L-03** 证据不存在/哈希不匹配 | 仅 `hash` 格式 | **不做** | H-02（需文件系统/事件流读取） |
| **L-04** 闭合类权威不足 | 结构上允许 5 种 kind | `claim_type=closure` 且 `authority.kind ∉ {human,gn004}` → `L-04@/claims/N/authority/kind`；**归档豁免**：`is_archived_legacy(claim)` 为真时不触发（该谓词含 P2-1 的 `claim_type ∈ {closure,evidence}` 门） | H-02 沿用 + 输出 fix 指引 |
| **L-05** 闭合无 `valid_until` | 结构上要求 `valid_until`（required + anyOf） | 闭合类缺 `valid_until` 或无 seq/time/dependency → **`L-05@/claims/N/valid_until`**（与 L-01 同 pointer 时以 L-05 为语义标签） | H-02 沿用 |
| **L-06** generation 非单调 / supersedes 无效 | 仅 `generation ≥ 1`、`supersedes` 类型 | **不做**（需跨文档/世代链上下文） | H-02（单文档内链）+ H-07（跨文档 / notary） |
| **L-07** 占位/模板文本 | 仅 `minLength` | 单文档内：claim 字符串字段的 `<...>` 模板占位 / **词边界 token**（`TODO|TBD|FIXME|PLACEHOLDER`，边界 `(?<![A-Za-z0-9])…(?![A-Za-z0-9])`——**`_` 不作词字符**，故 `TODO_value`/`foo_PLACEHOLDER`/`my_TBD_here` 命中）→ `L-07`；**合法词表精确值**（`legacy_placeholder` 等 7 词，用 `_` 也算词字符的严格边界先剥离）不误报（P1-4 + P2-2） | H-02：**跨文档同指纹**（62/86 同指纹需批上下文） |
| **L-08** 自指 | 仅 `ref` 字符串 | 单文档内：`ref` 指向自身文档 / `.anchors/` / `origin=b7` / `状态_标注` / `b7_note` → `L-08@…/evidence/N/ref`；**归档豁免**：`is_archived_legacy`（含 P2-1 claim_type 门）且 reason = `.anchors/` 时跳过（self/b7 仍拒） | H-02：证据来源 `origin=b7` 的语义排除（I5）、支持集计算 |
| **ARCHIVE-EXEMPT**（spec §6.2，非 L 编号） | 不可表达（需跨字段谓词） | `is_archived_legacy(claim)` = `claim_type ∈ {closure, evidence}`（**P2-1 门**；craft/coverage/counter/custom **永不豁免**） ∧ `status=archived` ∧ `provenance=structured` ∧ `authority.kind=none` ∧ evidence 非空且**全部** `kind=file` + `ref` 以 `.anchors/` 开头。**仅** L-04/L-08 引用该谓词；活跃 claim 永远为假 | H-02 必须同口径实现同一显式谓词（禁全局关闭） |
| **DOC-UNIQUE**（spec §5.1，非 L 编号） | 不可表达 | 0 个或 ≥2 个 fenced `anchor` 块 → 拒绝（`/blocks` 或 `/blocks/N`） | H-02 在批量入口同口径 |
| **H01-BODYHASH**（I7） | 不可表达 | 重算并与每个 claim 的 `body_hash` 比对 | H-02 复用同一算法 |

> **R-2（重叠口径）**：`valid_until` 同时是 schema 必填，所以“闭合无 valid_until”在结构层也会判 L-01。本叶约定：**语义标签优先**——闭合类缺时效一律报 `L-05`（并在 manifest 把 `L-01` 列为 `allow_extra_rules`），使 fix 指引精确。此约定不新增第二套枚举/规则，只是标签优先级。

---

## 四、正/反 fixture 结果（`evidence_check.json`）

### 4.1 合法（双通过 4/4）

| fixture | scope | 覆盖点 | 结果 |
|---|---|---|---|
| `valid_01_closure_and_craft.md` | `f37/homura-s-gun` | closure(human, seq) + craft(gn004, time)；generation 1 / supersedes null | **PASS** |
| `valid_02_supersede_chain.md` | `eureka/f34`（**alias**） | closure generation 3 + supersedes 字符串 + dependency；coverage 用 `rule_engine`（非闭合类不触发 L-04） | **PASS** |
| `valid_03_legacy_archived.md` | `f37/b7`（legacy） | archived+structured+file+.anchors+authority none；**真实 `.anchors/` ref + 真实 sha256**；含 `legacy_placeholder` 合法词（L-07 不误报）；closure 与 evidence 各一 | **PASS** |
| `selfprobe/REPORT.md` | `f37/homura-s-gun` | basename = `REPORT.md`，evidence 指向**另一目录**同名真实文件 `fixtures/other/REPORT.md`（真实 sha256）→ **同名不同路径不判自指**（P1-1） | **PASS** |

### 4.2 非法（双拒绝 22/22，精确 rule + pointer）

| fixture | 构造 | 期望 rule @ pointer | 观测 |
|---|---|---|---|
| `invalid_L01_missing_authority.md` | 删 `claims[0].authority` | `L-01` @ `/claims/0/authority` | ✅（同根因 `L-04` 并存，已登记 allow） |
| `invalid_L01_bad_enum.md` | `claim_type="done"` | `L-01` @ `/claims/0/claim_type` | ✅ |
| `invalid_L01_top_missing_claims.md` | 顶层无 `claims` | `L-01` @ `/claims` | ✅ |
| `invalid_L01_top_extra_field.md` | 顶层 `schema_path`（复刻 H-04 模板） | `L-01` @ `/schema_path` | ✅ |
| `invalid_L02_unknown_scope.md` | `scope="f99/unknown-line"`（格式合法、注册表未命中） | `L-02` @ `/scope` | ✅ |
| `invalid_L04_closure_rule_engine.md` | closure + `authority.kind=rule_engine` | `L-04` @ `/claims/0/authority/kind` | ✅ |
| `invalid_L05_closure_no_valid_until.md` | 删 `claims[0].valid_until` | `L-05` @ `/claims/0/valid_until` | ✅（`L-01` 同 pointer 并存，已登记 allow） |
| `invalid_L07_placeholder.md` | `asserted_status="<asserted-status-text>"` | `L-07` @ `/claims/0/asserted_status` | ✅ |
| `invalid_L08_self_reference.md` | `evidence[0].ref="invalid_L08_self_reference.md"`（自身） | `L-08` @ `/claims/0/evidence/0/ref` | ✅ |
| `invalid_doc_no_block.md` | 全文无 `anchor` 块 | `DOC-UNIQUE` @ `/blocks` | ✅ |
| `invalid_doc_two_blocks.md` | 两个 `anchor` 块 | `DOC-UNIQUE` @ `/blocks/1` | ✅ |
| `invalid_L04_active_authority_none.md` | **活跃** closure + `authority.kind=none` | `L-04` @ `/claims/0/authority/kind` | ✅（活跃不放宽） |
| `invalid_L08_active_anchors_ref.md` | **活跃** claim 的 evidence 指向 `.anchors/` | `L-08` @ `/claims/0/evidence/0/ref` | ✅（活跃不放宽） |
| `invalid_archive_exempt_requires_structured.md` | archived + authority none + `.anchors/`，但 `provenance=declared` | `L-04` @ `/claims/0/authority/kind` **且** `L-08` @ `/claims/0/evidence/0/ref`（`expect_all`） | ✅（豁免五项须同时成立） |
| `invalid_L07_bare_placeholder.md` | `asserted_status="PLACEHOLDER"`（裸 token） | `L-07` @ `/claims/0/asserted_status` | ✅（词边界正例） |
| `invalid_L07_todo_underscore.md` | `asserted_status="TODO_value"` | `L-07` @ `/claims/0/asserted_status` | ✅（`_` 不作词字符） |
| `invalid_L07_foo_placeholder.md` | `asserted_status="foo_PLACEHOLDER"` | `L-07` @ `/claims/0/asserted_status` | ✅ |
| `invalid_L07_my_tbd_here.md` | `asserted_status="my_TBD_here"` | `L-07` @ `/claims/0/asserted_status` | ✅ |
| `invalid_L07_xxx_placeholder.md` | `asserted_status="XXX-PLACEHOLDER"` | `L-07` @ `/claims/0/asserted_status` | ✅（既有 token 回归） |
| `invalid_archive_exempt_claim_type_gate.md` | archived + structured + none + `.anchors/`（全部归档外形），但 `claim_type=craft` | `L-08` @ `/claims/0/evidence/0/ref` | ✅（P2-1 门：craft 不豁免；L-04 只查 closure，故不可能报 L-04） |
| `invalid_L08_self_path.md` | evidence `ref` == 文档自身 repo 相对路径 | `L-08` @ `/claims/0/evidence/0/ref` | ✅（P1-1：同路径自身引用仍拒） |
| `selfprobe_bare/REPORT.md` | 裸 basename `REPORT.md` == 文档自身 basename | `L-08` @ `/claims/0/evidence/0/ref` | ✅（P1-1：裸 basename 自身引用仍拒） |

判据强度：`expect=fail` 要求 **(rule,pointer) 命中** 且 **观测规则集 ⊆ {期望 rule} ∪ `allow_extra_rules`**（防“随便报个错就算拒绝”的假绿）。

---

## 五、红先证（`red_first.json`，两跑制）

| 跑 | 命令 | exit | 输出 | 判定 |
|---|---|---|---|---|
| **GREEN** | `check_h01.py --files fixtures/valid_01_closure_and_craft.md` | **0** | `violations=0 rules=[]` | 正向断言成立 |
| **RED** | 同命令，指向 `tmp/red_missing_authority.md`（删 `authority` 的合法副本） | **1** | `violations=2 rules=['L-01','L-04']`，含 `L-01@/claims/0/authority` | 反事实断言失败 → 判据**非恒真** |

- RED 由 CLI 子进程实跑（`CREATE_NO_WINDOW`、60s 超时、无可见窗），命令/退出码/输出尾部已逐条记入 `red_first.json`。
- 器械自检（§4.13）：① **注册表确实被读**——坏/未知 scope fixture 报 L-02 且 registry 载入 30 名；② **fixture 确实被执行**——26 份逐条列出，含 body_hash 值；③ **判据非恒真**——RED 与 GREEN 同命令同路径仅差一个字段，结果翻转。

---

## 六、与 H-04 / H-02 的联动

| 对象 | 口径 |
|---|---|
| **H-04 `scopes.yaml`（L-02 唯一真相源）** | 本 schema 的 `scope` **只做字符串格式**；工具通过 PyYAML 读取 `scopes[].scope` + `aliases` 建集合（当前 30 个名），**未在 schema 或脚本里写死任何 scope 清单**。`valid_02` 用 alias `eureka/f34` 通过，即为“读注册表而非猜前缀”的机判证据。 |
| **H-04 模板 `anchor_doc_template.md`** | **P-1 已解决**（模板 L33 起声明顶层仅 `schema/scope/claims`，块内已去 `schema_path`，冲突证据保留为 `invalid_L01_top_extra_field.md`）。~~**但 P1-5=A 后模板块仍缺 `asserted_at`（L48–L51 只有 `asserted_by`）→ 新提案 `PROPOSAL.md` P-6 交 GL-0/H-04**~~〔**2026-10-30 更正：模板已含 `asserted_at`（14 字段），P-6/R-12 关闭，详见 §十三**〕；本叶不改 H-04 写面。 |
| **H-02 预留边界** | H-02 必须：复用本 schema（禁复制枚举）；读 `scopes.yaml`（禁写死）；实现 L-03/L-06 + 跨文档 L-07 指纹 + 证据 `origin=b7` 语义；复用本叶 body_hash 算法与 DOC-UNIQUE 口径；输出 `path/pointer/rule/severity/message/fix`。本叶的 `L-01/L-04/L-05/L-07/L-08` 实现可作为其单文档子集基准（不得放宽断言）。 |
| **H-06** | `provenance=heuristic/llm` 的结构合法性与“只提案”语义由其实现，本 schema 只给枚举。 |

---

## 七、未闭合项 / 风险

| # | 项 | 三值 | 说明 / 建议 |
|---|---|---|---|
| R-1 | H-04 模板 `schema_path` 与 `additionalProperties:false` 冲突 | **已解决（人类裁决 + H-04 R-1′）** | 模板已按裁决去掉块内 `schema_path`；本 schema 顶层仍 `additionalProperties:false`（`invalid_L01_top_extra_field.md` 保留为拒绝证据）。 |
| R-2 | L-05 与 schema `required` 重叠 | 已知悉（口径已定） | 语义标签优先报 L-05；manifest 以 `allow_extra_rules=["L-01"]` 固化，不动 schema。 |
| R-3 | L-02 依赖注册表文件可用 | 已知悉 | 注册表缺失/结构坏 → 工具 exit 2（硬失败，不静默放行）；H-04 变更 scope 时本 fixture 需回读（尤其 alias `eureka/f34`）。 |
| R-4 | `evidence.hash` 仅格式校验（H-01 工具） | **已由 H-02 覆盖（本叶修正）** | L-03 由 H-02 实现；valid_01/02 改用 **稳定 evidence payload**（`fixtures/evidence_payload_a/b.json`），valid_03 用真实 `.anchors/*.json` → H-02 严格 `--hash-scope all` 0 violations（§十二）。非法 fixture 的哈希仍为合成值（它们本就期望被拒）。 |
| R-5 | schema 未冻结 / 未落 public | **未闭合** | 草案；正式落位 = CH-HSG-2（s0601 + Geass + 人类），本叶不得写 `public/`。 |
| R-6 | 单文档规则的边界 | 已知悉 | L-06 / 跨文档 L-07 指纹 / notary 唯一性不在本叶；避免把“本叶绿”误读为“校验器全绿”。 |
| R-7 | 性能/批量非本叶 | 已知悉 | 24 份文档 elapsed ≈0.2s，但**不构成 <100ms/批 的 C-HSG-3 证据**（H-02 负责，含批上限与硬超时）。 |
| R-8 | 红先证只覆盖“删 authority” | 已知悉 | 其余非法项以 manifest 双拒绝覆盖；未逐条做 RED/GREEN 翻转（H-11 可扩为全量红先证矩阵）。 |
| R-9 | 归档豁免可能被误用为“放宽通道” | **已用反例钉死** | 五条反例 + 谓词冒烟（`tmp/exemption_matrix.json`）：活跃 closure+none → L-04；活跃 `.anchors/` → L-08；archived 但 `provenance=declared` → L-04+L-08；**archived craft（P2-1 门）→ L-08**；谓词仅在六项同时成立时为真。H-02 必须复用同一谓词语义。 |
| R-10 | H-05 legacy 86 实数据未接入 | **当前不可判定（非本叶）** | 已用 86-claim 合成探针 `tmp/legacy86_probe.md` 证明规模兼容（0 violations，exit 0；claim_type 用 `closure|evidence` 以符合 P2-1 门）；真实 86 条的 `taken_at`/真实 sha256 由 H-05 落。 |
| R-11 | `asserted_at` 与 `authority.decided_at` 的先后未机判 | 已知悉 | schema 只校验 date-time；归档口径要求二者相等（H-05 生成时保证），本叶不做时序断言（无 spec 规则）。 |
| R-12 | H-04 模板块缺 `asserted_at` | **已关闭（2026-10-30 更正）** | 原文（历史）：P1-5=A 后必填 14 项，模板 L48–L51 未含 `asserted_at` → 模板产出会被本 schema 判 `L-01@/claims/0/asserted_at`。**更正**：H-04 模板已补 `asserted_at`（L15/L53/L90/L105），实例校验 0 violations；`PROPOSAL.md` P-6 随之关闭。见 §十三。 |

---

## 八、复算命令

```powershell
cd D:\eureka_agent

# 1) 主检查（schema 自检 + 26 份 fixture 双通过/双拒绝 + 示例 + body_hash 复算）
python test_reports\f37\hsg\h01\tools\check_h01.py `
  --json-out test_reports\f37\hsg\h01\evidence_check.json

# 2) 红先证 + body_hash 两跑证明（写 red_first.json）
python test_reports\f37\hsg\h01\tools\check_h01.py --red-first

# 3) 单文档检查（调试用）
python test_reports\f37\hsg\h01\tools\check_h01.py --files test_reports\f37\hsg\h01\fixtures\valid_01_closure_and_craft.md

# 4) body_hash 子命令（等价于 compute_body_hash.py）
python test_reports\f37\hsg\h01\tools\check_h01.py --body-hash test_reports\f37\hsg\h01\examples\valid_document.md

# 5) 回填 body_hash（构造 fixture 时用）
python test_reports\f37\hsg\h01\tools\check_h01.py --fix-body-hash <file1.md> <file2.md>
```

> 退出码：0 = 全绿；1 = 断言不符/存在违规；2 = schema 自身或环境错误；3 = 内部 deadline（90s）超限。
> 纯 Python，无子进程（除红先证的可选两次 CLI 实跑）、无网络、无 LLM、无可见窗、无无界循环。

---

## 九、证据索引

| 文件 | 内容 |
|---|---|
| `draft/anchor.schema.json` | `anchor/v1` 草案 schema（draft-07） |
| `examples/valid_document.md` | 文档级唯一块示例（closure + craft，含 body_hash / authority / valid_until / generation·supersedes） |
| `fixtures/valid_*.md`（4） | 合法双通过（valid_03 legacy 豁免正例 + `selfprobe/REPORT.md` 同名不同路径正例） |
| `fixtures/evidence_payload_a.json` / `_b.json` | **稳定 evidence payload**（冻结；供 valid_01 / valid_02，避免报告更新导致 L-03 假红） |
| `fixtures/other/REPORT.md` | **稳定证据**（同名不同路径正例的目标文件；冻结，真实 sha256 `3253ba06…`） |
| `fixtures/invalid_*.md`（22，含 `selfprobe_bare/REPORT.md`） | 非法双拒绝（L-01×4 / L-02 / L-04×2 / L-05 / L-07×6 / L-08×5 / ARCHIVE-EXEMPT×2 / DOC-UNIQUE×2） |
| `tools/check_h01.py` | 本地检查器（含 `--fix-body-hash` / `--red-first` / `--proof-body-hash`） |
| `tools/fixtures_manifest.json` | 期望 verdict + rule + pointer + allow_extra_rules |
| `evidence_check.json` | 主检查机判原始结果（verdict=PASS，mismatches=0） |
| `red_first.json` | 红先证两跑 + body_hash 两跑证明（verdict=PASS） |
| `tmp/red_missing_authority.md` | RED 反事实副本（删 authority） |
| `tmp/redfirst_green.json` / `tmp/redfirst_red.json` | 两跑各自的机判输出 |
| `tmp/det_a.json` / `tmp/det_b.json` | 稳定性复跑（除 `elapsed_s` 外逐字节一致） |
| `tmp/patch_two_blocks_hash.py` | 一次性辅助：为双块 fixture 计算 block0 的 body_hash（双块下 body 语义仅用于该 fixture 构造） |
| `tmp/migrate_add_asserted_at.py` | P1 一次性迁移：为全部 fixture claim 补 `asserted_at` 并刷新 body_hash |
| `tmp/exemption_matrix.json` | L-04/L-08 归档豁免 + L-07 合法词表 的正反矩阵（含谓词冒烟） |
| `tmp/legacy86_probe.md`、`tmp/legacy86_probe_result.json` | 86-claim legacy 规模兼容探针（0 violations，exit 0） |
| `tmp/notary_fields_matrix.json` | notary 派生字段拒收矩阵（5 字段 + 顶层 `content_hash`） |
| `tmp/p2_3_ref_hashes.json`、`tmp/make_p2_3_ref_hashes.py` | valid_03 真实 `.anchors/` ref 的磁盘 sha256 复算证据（P2-3） |
| `tmp/stable_evidence_hashes.json`、`tmp/make_stable_evidence_hashes.py` | valid_01/02 稳定 payload 的磁盘 sha256 复算证据（H-02 集成修正） |
| `tmp/h02_strict_all.json` | H-02 严格 `--hash-scope all` 机判结果（4 文件 / 92 claims / 0 violations） |
| `PROPOSAL.md` | 四锚 / H-04 模板提案（P-1~P-5）+ 人类裁决结果 |
| `LEDGER.md` | 任务、写面、产物、证据、`task_id` 回填位、三值 |

---

## 十、P1 清障记录（2026-10-30 人类裁决，同一 task_id 续接）

> 裁决不重开：P1-5=A / legacy=B / L-04·L-08 归档豁免 / P1-4。本叶只改 `test_reports/f37/hsg/h01/**`；未写 `public/`、`.anchors/`、H-04/H-05 写面，未改 spec。

### 10.1 schema 变更

| 变更 | 内容 |
|---|---|
| claim `required` +1 | 新增必填 `asserted_at`（`type:string, format:date-time`，断言时刻；与 `authority.decided_at` 认证时刻分离）→ required 由 13 项变 **14 项** |
| notary 派生字段拒绝 | `basis_key / content_hash / created_at / updated_at / closed_at` 不在 properties 内 → `additionalProperties:false` 直接判 **L-01**（顶层与 claim 同）；5 字段逐个实机验证见 `tmp/notary_fields_matrix.json`（claim 级 `/claims/0/<field>` + 顶层 `/content_hash` 全部被拒） |
| 未复制的枚举 | `scope` 仍只做格式；L-02 唯一真相源仍是 `scopes.yaml`（脚本读取，30 名） |
| 既有能力确认 | `valid_until.dependency` 可用（legacy 归档用它）；`evidence.kind=file` 已在枚举内 |

### 10.2 checker 变更

| 变更 | 内容 |
|---|---|
| `is_archived_legacy(claim)` | 显式谓词：`status=archived` ∧ `provenance=structured` ∧ `authority.kind=none` ∧ evidence 非空且**全部** `kind=file` + `ref` 以 `.anchors/` 开头。**只**被 L-04/L-08 引用，无全局开关 |
| L-04 | `closure` 且 kind ∉ {human,gn004} → 若谓词为真则**不报**；活跃 claim 必报（消息附加 “archive exemption not applicable” 当 status=archived 但谓词为假） |
| L-08 | reason 分为 `self / anchors / b7`；仅 `anchors` 且谓词为真时跳过；`self`/`b7` 在归档 claim 上仍拒 |
| L-07 | 词边界正则 `(?<![A-Za-z0-9_])TOKEN(?![A-Za-z0-9_])` + 合法词表（`legacy_placeholder` 等 7 个复合词），`<...>` 占位仍拒 |
| manifest | 新增 `expect_all`（一条 fixture 断言多组 rule+pointer），用于“豁免不生效须同时 L-04+L-08” |

### 10.3 结果

| 项 | 结果 |
|---|---|
| 合法 | **3/3 PASS**（新增 `valid_03_legacy_archived`）〔P1 时点批次口径；当前全量 = 4/4，见 §十四〕 |
| 非法 | **15/15 精确拒绝**（P1 新增 4 条：活跃 none / 活跃 `.anchors/` / archived+declared / 裸 PLACEHOLDER）〔批次口径：P1 时点；当前全量 = 22/22，见 §四/§十一/§十四〕 |
| L-07 正反 | 合法词 `legacy_placeholder` **静默**；`<asserted-status-text>` **拒**；裸 `PLACEHOLDER` **拒**（`tmp/exemption_matrix.json`） |
| L-04/L-08 正反 | archived legacy（五项齐）**通过**；活跃 none **L-04**；活跃 `.anchors/` **L-08**；archived+declared **L-04+L-08**；谓词冒烟 = true/false/false |
| H-05 规模兼容 | 86-claim 合成探针 0 violations、exit 0（`tmp/legacy86_probe.md`） |
| notary 字段拒收 | 5 个派生字段 claim 级 + 顶层 `content_hash` 全部被 schema 拒绝（`tmp/notary_fields_matrix.json` verdict=PASS） |
| 红先证 | GREEN exit 0 / RED exit 1（`L-01@/claims/0/authority`）→ 非恒真 |
| body_hash 两跑 | baseline `629dcbf4…` → 改正文 `e303df81…`（变）→ 改块 `629dcbf4…`（不变） |

### 10.4 三值

**H-01 = 未闭合（待复审）**：产物与证据已按 P1 裁决更新；仍待 GL-0 集成 + GN-004 独立复核 + C-HSG-2 验收。未宣称 W1/F37 闭合。

---

## 十一、W2 P2 清障记录（2026-10-30 人类授权 W2；同一 `task_id` 续接）

> 只改 `test_reports/f37/hsg/h01/**`；未写 `public/`、`.anchors/`（valid_03 仅**只读引用**真实文件）、产品代码；未改 spec；未提交 git。

### 11.1 P2-1 claim_type 豁免门

| 项 | 内容 |
|---|---|
| 变更 | `is_archived_legacy(claim)` 增加 **`claim_type ∈ {"closure","evidence"}`** 前置条件（`ARCHIVE_EXEMPT_CLAIM_TYPES`）；`craft/coverage/counter/custom` 即使其余四项全齐也**不豁免** |
| 反例 | `fixtures/invalid_archive_exempt_claim_type_gate.md`：archived + structured + `authority=none` + `.anchors/` file ref + **craft** → 谓词为假 → **`L-08@/claims/0/evidence/0/ref`** |
| L-04 说明 | L-04 只对 `claim_type=closure` 求值，因此 craft 形态不可能产生 L-04；本反例的精确断言是 L-08（任务允许“及/或 L-08”）。closure 的活跃 none 反例仍为 `invalid_L04_active_authority_none.md` |
| 活跃边界 | 未放宽：活跃 closure+none → L-04；活跃 `.anchors/` → L-08（两条旧反例继续通过） |
| 冒烟 | `predicate_smoke.craft_claim_type_gate_predicate_false = false`（`tmp/exemption_matrix.json`） |

### 11.2 P2-2 L-07 `_` 分隔符

| 项 | 内容 |
|---|---|
| 变更 | token 边界改为 `(?<![A-Za-z0-9])TOKEN(?![A-Za-z0-9])`（**`_` 不再算词字符**）；合法词表改为**精确值**（`(?<![A-Za-z0-9_])legacy_placeholder(?![A-Za-z0-9_])` 先剥离，其余 6 词同法） |
| 结果 | `legacy_placeholder` → **不报**（`valid_03` PASS）；`TODO_value` / `foo_PLACEHOLDER` / `my_TBD_here` / `XXX-PLACEHOLDER` / `PLACEHOLDER` / `<asserted-status-text>` → **全部 L-07** |
| 单元探针 | `tmp/exemption_matrix.json → l07_unit_probe`：`{legacy_placeholder:false, TODO_value:true, foo_PLACEHOLDER:true, my_TBD_here:true, XXX-PLACEHOLDER:true, "<...>":true, PLACEHOLDER:true, foo_legacy_placeholder:true}` |
| 反例 fixture | `invalid_L07_todo_underscore.md` / `invalid_L07_foo_placeholder.md` / `invalid_L07_my_tbd_here.md` / `invalid_L07_xxx_placeholder.md`（+ 既有 `invalid_L07_bare_placeholder.md` / `invalid_L07_placeholder.md`） |

### 11.3 P2-3 valid_03 真实 ref

| claim | ref（仓库内真实文件） | 大小 | 真实 sha256（evidence.hash = valid_until.dependency） |
|---|---|---|---|
| `f37.b7.legacy.p62-01` | `.anchors/E28_r2_webfetch-repro.json` | 1476 B | `sha256:d333eb90acd9dab077a394f6a5387c7af6bb55f1feaaacb53e64d760de6cb2b8` |
| `f37.b7.legacy.unbacked-01` | `.anchors/b8_d1_step6.json` | 1377 B | `sha256:85c0a7994e1bca5f9754e1f244bb4d3eb998442f4efe260bdccfdae5698482c1` |

- 复算证据：`tmp/p2_3_ref_hashes.json`（逐条 `exists` / 磁盘 `computed_hash` / declared 对比，`verdict=PASS`），供 H-02 的 L-03 复算。
- `body_hash`：正文未变 → 仍为 `sha256:be78c54b…daf57`（脚本报 `body_hash_matches=true`）。
- `.anchors/` 仅只读：未写、未移动任何文件。

### 11.4 复跑结果

| 项 | 结果 |
|---|---|
| 默认 `check_h01.py` | **valid 3/3 PASS / invalid 20/20 as-expected / mismatches=0 / exit 0**（0.22s）〔该批时点；当前 4/4 / 22/22，见 §十四〕 |
| 红先证 | GREEN exit 0；RED（删 authority）exit 1，命中 `L-01@/claims/0/authority` → 非恒真 |
| body_hash 两跑 | baseline `629dcbf4…` → 改正文 `e303df81…`（变）→ 改块 `629dcbf4…`（不变），verdict=PASS |
| 86-claim legacy 探针 | **0 violations / exit 0**（探针 claim_type 已改为 `closure|evidence`，与 P2-1 门一致） |
| notary 字段拒收 | 5 字段 + 顶层 `content_hash` 仍全部 L-01（P1 证据继续有效） |

### 11.5 三值

**H-01 = 未闭合；本批证据 = 「证据具备，待 W2 复审」**（GL-0 集成 + GN-004 复核 + C-HSG-2 验收未做）。未宣称 W2/F37 闭合。

---

## 十二、H-02 集成修正：稳定 evidence payload（2026-10-30，同一 `task_id` 续接）

### 12.1 问题

H-02 严格 `--hash-scope all` 对 evidence ref 做**文件存在 + sha256 复算**（L-03）。原 `valid_01` / `valid_02` 的 ref 指向 `h01/REPORT.md` 与 `h01/red_first.json`——这两份文件随每轮报告更新而变，其声明 hash 必然 stale → **合法 fixture 在 L-03 下被误报红**（`h02/h01_strict_stale.json` 已记录）。

### 12.2 修正（本叶写面内）

| 新增文件（**冻结**，不被报告更新影响） | sha256 | 服务 |
|---|---|---|
| `fixtures/evidence_payload_a.json`（735 B） | `sha256:de9ba61de7d33f96689fd2ae5d4e3b938f9671c4e6416129bbda1423ee7e083f` | `valid_01` 两条 claim |
| `fixtures/evidence_payload_b.json`（759 B） | `sha256:2e2d6dfa295453b91f32dbf6ce7dddfb2f9ec48d5e5814d742555dd615bd0b43` | `valid_02` 两条 claim（含 closure 的 `valid_until.dependency`） |

- `valid_01`：2 条 evidence `kind=file`、`ref=test_reports/f37/hsg/h01/fixtures/evidence_payload_a.json`、`hash=de9ba61d…`。
- `valid_02`：2 条 evidence 指向 `evidence_payload_b.json`（`hash=2e2d6dfa…`）；closure 的 `valid_until.dependency` 同步为同一哈希。
- **未**使用 `.anchors/` 作为活跃 claim 证据（避免 L-08）；payload 位于 `h01/fixtures/`。
- `valid_03` 保持真实 `.anchors/` ref（legacy 归档，L-08 豁免范围），哈希见 §11.3。
- 正文未变 → `body_hash` 不变（`valid_01` `3827151994…`、`valid_02` `118ae0dc…`；脚本复算一致）。
- 复算证据：`tmp/stable_evidence_hashes.json`（逐条 exists / 磁盘 hash / declared 对比，`verdict=PASS`）。

### 12.3 H-02 严格模式结果

```powershell
python modules\模块13_Homura-s-gun锚点契约\validators\anchor_validate.py `
  test_reports\f37\hsg\h01\fixtures\valid_01_closure_and_craft.md `
  test_reports\f37\hsg\h01\fixtures\valid_02_supersede_chain.md `
  test_reports\f37\hsg\h01\fixtures\valid_03_legacy_archived.md `
  test_reports\f37\hsg\h01\tmp\legacy86_probe.md `
  --hash-scope all --json-out test_reports\f37\hsg\h01\tmp\h02_strict_all.json
```

结果（原样）：`files=4 claims=92 violations=0 block=0 hash_recomputations=92 schema=sha256:47f7e34118e6 registry=30 verdict=PASS`，exit 0，wall ≈103ms（**负载敏感**，非批次性能判据）。

- 三条 valid fixture **均无 L-03**；86-claim legacy 草案探针（evidence 指向真实 `.anchors/*.json`，hash 磁盘复算）同样 0 violations。
- H-02 validator 未发现缺陷，本叶未改 H-02。

### 12.4 回归

| 项 | 结果 |
|---|---|
| H-01 默认检查 | valid 3/3 PASS / invalid 20/20 as-expected / mismatches=0（0.22s）〔该批时点；当前 4/4 / 22/22，见 §十四〕 |
| 红先证 | GREEN exit 0 / RED exit 1（`L-01@/claims/0/authority`） |
| body_hash 两跑 | 变 / 不变，verdict=PASS |
| H-02 严格 all | `violations=0`，verdict=PASS（§12.3） |

### 12.5 三值

**H-01 = 未闭合；本轮证据 = 「证据具备，待 W2 复审」**（GN-004/C-HSG-2 未做）。未宣称 W2/F37 闭合。

> 说明：稳定 payload 的作用 = **让合法 fixture 的 evidence 指纹与报告文本解耦**，报告再更新也不会把合法 fixture 变成 L-03 假红；代价是 payload 一经冻结不得编辑（编辑即需重算所有依赖声明）。

---

## 十三、P2 文档一致性清理（2026-10-30，仅文档；同一 `task_id` 续接）

> 只改 `REPORT.md` / `PROPOSAL.md` / `LEDGER.md` 表述；**未改 schema / checker / fixture / manifest**；未重跑大套件（仅跑一次默认 `check_h01.py` 复核）。

### 13.1 更正：R-12 / P-6 关闭（原文保留为历史）

| 项 | 内容 |
|---|---|
| 原表述（历史） | §七 R-12 / §六 H-04 行 / `PROPOSAL.md` P-6：“H-04 模板块缺 `asserted_at`，待 H-04” |
| 事实（核对后） | H-04 `templates/anchor_doc_template.md` **已含 `asserted_at`**：L15（声明字段 = 14 项，与 H-01 schema `required` 一致）、L53（块内 `"asserted_at": "<ISO-8601-asserted-at>"`）、L90（字段说明）、L105（正式化清单）；模板实例校验 **0 violations** |
| 处置 | R-12 状态 → **已关闭（2026-10-30 更正）**；`PROPOSAL.md` P-6 → **已关闭**；上文原句保留并加删除线/〔更正〕注，**不删改历史事实** |

### 13.2 计数一致性（全文 3 正 / 20 反）

| 位置 | 口径 |
|---|---|
| §〇(1)5 / §〇(3) / §四 / §十一 / §十二 / §十四 / 本 § | **valid 4 / invalid 22**（总 26 份 fixture + 1 示例） |
| §十 / §十一（批次记录） | 保留当时的批次数字并标注为**批次时点口径**，非当前全量 |
| `LEDGER.md` | 4 合法 + 22 非法；结果表 22/22 |

### 13.3 evidence 引用核对

| fixture | 当前 evidence ref（仓库相对路径） | hash 来源 |
|---|---|---|
| `valid_01_closure_and_craft.md` | `test_reports/f37/hsg/h01/fixtures/evidence_payload_a.json` | 冻结文件真实 sha256（`de9ba61d…`） |
| `valid_02_supersede_chain.md` | `test_reports/f37/hsg/h01/fixtures/evidence_payload_b.json` | 冻结文件真实 sha256（`2e2d6dfa…`；closure 的 `valid_until.dependency` 同值） |
| `valid_03_legacy_archived.md` | `.anchors/E28_r2_webfetch-repro.json`、`.anchors/b8_d1_step6.json` | 真实文件 sha256（`d333eb90…` / `85c0a799…`） |

- **不再**把 `h01/REPORT.md` 或 `h01/red_first.json` 作为任何合法 fixture 的 evidence（§十二 的 §12.1 仅作为**问题历史**保留）。
- 校验：H-02 严格 `--hash-scope all` = 0 violations（`tmp/h02_strict_all.json`）。

### 13.4 复核

`python test_reports\f37\hsg\h01\tools\check_h01.py` → **valid 4/4 PASS; invalid 22/22 FAIL-as-expected; mismatches=0**，exit 0（最新一轮见 §十四）。

### 13.5 三值

**H-01 = 未闭合；证据 = 「证据具备，待 W2 复审」**。R-12 关闭后，§七 剩余未闭合项 = R-3（注册表依赖）/R-5（public 未落位）/R-6（单文档边界）/R-10（真实 legacy 数据待 H-05）/R-11（时序未机判）；R-2/R-7/R-8/R-9 为已知悉口径。

---

## 十四、G-HSG-W2 P1-1 修复：L-08 同名路径误判（2026-10-30，同一 `task_id` 续接）

### 14.1 缺陷

`self_ref_reason` 的旧判定含 **`low.endswith("/" + base)`**：任何“路径结尾与文档 basename 相同”的 ref 都被当自指。于是 `fixtures/selfprobe/REPORT.md` 引用 `fixtures/other/REPORT.md`（同名不同目录、完全合法的真实文件）被误报 **L-08**。

### 14.2 修复（`tools/check_h01.py`，仅改判定，不改规则语义）

```python
# 旧：if low in (base, rel, "#anchor", "self") or low.endswith("/" + base): return "self"
if low in ("#anchor", "self"):
    return "self"
if "/" not in low and low == base:      # 裸 basename 且等于自身 basename
    return "self"
if low == rel:                          # 规范化后 == 文档自身 repo 相对路径
    return "self"
```

- 删除后缀匹配；**同名不同目录 → 不判 self**。
- `#anchor` / `self` / 裸 basename 自身 / 自身 repo 相对路径 → 仍判 self（L-08 不放宽）。
- `.anchors/`（anchors）与 `origin=b7`（b7）两个 reason 分支不变；归档豁免逻辑不变。

### 14.3 新增 fixture（稳定文件）

| fixture | 场景 | 期望 | 结果 |
|---|---|---|---|
| `fixtures/selfprobe/REPORT.md` | basename `REPORT.md`，引用 `test_reports/f37/hsg/h01/fixtures/other/REPORT.md`（同名不同路径，真实 sha256 `3253ba06…`） | PASS | ✅ **PASS**（旧逻辑会误报 L-08） |
| `fixtures/invalid_L08_self_path.md` | evidence `ref` == 自身 repo 相对路径 | `L-08@/claims/0/evidence/0/ref` | ✅ |
| `fixtures/selfprobe_bare/REPORT.md` | 裸 `REPORT.md` == 自身 basename | `L-08@/claims/0/evidence/0/ref` | ✅ |

- 证据文件 `fixtures/other/REPORT.md`：423 B 稳定文件，`sha256:3253ba064daeafc08a0e103576947d32245f5959e18f493168960b50e2025640`。

### 14.4 复跑

| 项 | 结果 |
|---|---|
| 默认 `check_h01.py` | **valid 4/4 PASS / invalid 22/22 as-expected / mismatches=0**，exit 0（≈0.22s） |
| `legacy-86.anchor.draft.md`（H-05 草案，只读） | **0 violations**（`tmp/legacy86_draft_check.json`） |
| H-02 严格 `--hash-scope all`（valid_01/02/03 + selfprobe + legacy 草案） | `files=5 claims=93 violations=0 verdict=PASS`（`tmp/h02_strict_all.json`） |
| 红先证 | GREEN exit 0 / RED exit 1（`L-01@/claims/0/authority`） |
| body_hash 两跑 | 变 / 不变，verdict=PASS |

### 14.5 三值

**H-01 = 未闭合；证据 = 「证据具备，待 W3 复审」**（GN-004 / C-HSG-2 未做）。未宣称闭合。

---

## 十五、W3 前置 P2 小修：L-08 绝对路径自指漏报（2026-10-30，同一 `task_id` 续接）

### 15.1 缺陷

P1-1 删掉 `endswith("/" + base)` 后，**绝对路径形式的自身引用**不再命中任何 self 分支：`D:/eureka_agent/.../abs_self_probe.md` 既不是裸 basename，也不等于 repo 相对路径 → **L-08 漏报**（机器相关，静态 fixture 不便硬编码）。

### 15.2 修复（`tools/check_h01.py`）

```python
def _is_absolute_ref(ref): ...            # 盘符 / UNC / POSIX 绝对路径
def _norm_abs(value):                      # resolve() -> 正斜杠 -> lower
    ...

def self_ref_reason(ref, doc_name, doc_rel, doc_abs=None):
    ...
    if doc_abs is not None and _is_absolute_ref(ref) and _norm_abs(ref) == _norm_abs(str(doc_abs)):
        return "self"
```

- 调用处改为 `self_ref_reason(item["ref"], path.name, rel, path)`（传入文档绝对路径）。
- 保留：`#anchor`/`self`、裸 basename 等于自身 basename、ref == 自身 repo 相对路径。
- **同名不同目录仍不判 self**（`fixtures/selfprobe/REPORT.md` → `fixtures/other/REPORT.md` 继续 PASS）。

### 15.3 动态反例（`tmp/`，不硬编码机器路径）

| 项 | 内容 |
|---|---|
| 生成器 | `tmp/make_abs_self_probe.py`（每次按当前仓库根计算绝对路径） |
| 产物 | `tmp/abs_self_probe.md`（evidence.ref = 该文件自身绝对路径 `…/h01/tmp/abs_self_probe.md`） |
| 结果 | **`L-08@/claims/0/evidence/0/ref`** 命中 → verdict=PASS（`tmp/abs_self_probe_result.json`） |
| 不计数说明 | 该探针含机器相关绝对路径，**不进入 fixtures/ 与 manifest**，故默认计数不变 |

### 15.4 复跑

| 项 | 结果 |
|---|---|
| 默认 `check_h01.py` | **valid 4/4 PASS / invalid 22/22 as-expected / mismatches=0**，exit 0（≈0.26s） |
| 同名不同路径正例 | `selfprobe/REPORT.md` 仍 **PASS** |
| 绝对路径自指反例 | **L-08** 命中（动态探针） |
| `legacy-86.anchor.draft.md`（只读） | **0 violations**（`tmp/legacy86_draft_check.json`） |
| 红先证 | GREEN exit 0 / RED exit 1（`L-01@/claims/0/authority`） |
| body_hash 两跑 | 变 / 不变，verdict=PASS |

### 15.5 三值

**H-01 = 未闭合；证据 = 「证据具备，待 W3 复审」**（GN-004 / C-HSG-2 未做）。未宣称闭合。
（§十一~§十四 中的“待 W2 复审”为该批次时点标签，不改写历史。）
