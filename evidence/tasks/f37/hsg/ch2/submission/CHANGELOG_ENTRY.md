# CHANGELOG 条目草稿（可直接粘贴到 `public/schema/CHANGELOG.md` 顶部）

> 由 CH-HSG-2 送审包提供；**本 lane 未写 `public/`**。落位时由 Geass 按实际路径替换 `<PATH>`。

```markdown
## 2026-11-02 —— f37 CH-HSG-2 anchor/v1 + signal + adapter 首发（MINOR，经 s0601，**人类批准 + GN-004**）

> 授权链：人类 2026-11-02 批（CH-HSG-2 落位批准）+ GN-004 审查结论；送审包 = `test_reports/f37/hsg/ch2/submission/**`（manifest / validation / red_first / BOUNDARY / ROLLBACK / ACCEPTANCE）。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `<PATH>/anchor.schema.json` | **1.0.0（新增）** | 文档级 `anchor` 块契约：顶层 `schema/scope/claims`；claim 14 必填字段；6 类 claim_type、9 种生命周期、4 种 provenance、5 种 authority.kind、5 种 subject.kind；`additionalProperties:false`；显式拒绝 notary 派生字段（`basis_key/content_hash/created_at/updated_at/closed_at/anchor_root`）。**结构上与 H-01 draft 等价**（仅 `$id/title/$comment` 不同） | L1 声明层缺公共契约；H-01 只在 `test_reports/**` 草案区，下游无法合法引用（§4.12 单一真相源） | **新增（无存量消费者）**：模块13 `adapters/anchor_v1.py:SCHEMA_REL` 切公共路径（一行）；H-01/H-02 行为不变；H-14 44 篇文档零改动 |
| `<PATH>/anchor_evidence.schema.json` | **1.0.0（新增）** | 单条证据引用 `{kind, ref, hash}`：6 类 kind、ref ≤1000、hash `^sha256:[0-9a-f]{64}$`；`witness` 为求值期派生、不入盘；空证据只能 unbacked | 证据引用需独立可复用契约（提取器/UI/notary 输入） | 新增；无存量消费者 |
| `<PATH>/anchor_scope.schema.json` | **1.0.0（新增）** | scope 注册表结构：`scope_string_form`（grammar/canonical_forms/rules/normalization/match_semantics）+ `scopes[]` 12 字段 + H-04 元数据块核心键；**不枚举 scope**（L-02 读注册表，数据仍在 `modules/模块13/core/scopes.yaml`） | L-02 真相源需结构契约；契约层不得复制 14 个 scope 枚举 | 新增；`scopes.yaml` 回放通过（14 scope / 30 可接受名）；H-02/H-08 读 YAML 不变 |
| `<PATH>/inconsistency.schema.json` | **1.0.0（新增）** | 冲突记录：`claims[] ≥2`、kind 4 值、severity 3 值、status 3 值、resolution 4 值；`resolved ⇒ resolution` 必填、`open/muted ⇒ resolution` 禁止 | 「冲突是一等状态、不静默选边」（spec §4.5）此前无可持久化契约 | 新增；无存量消费者 |
| `<PATH>/signal.schema.json` | **1.0.0（新增）** | push/pull 双模信封：push 必填 `boundary/at/ok/status/cards/remaining/root`；pull 必填 `view/depth/graph`；**每张 card 无条件必填 `meaning+action`**（I9）；`root` 强制 sha256；`graph` 计数钉死、节点/边允许附加 | H-09 push/pull 已成事实接口，但只有样本 JSON 无契约 | 新增；h09 push/pull 样本回放通过；模块6/UI 可直引 |
| `<PATH>/anchor_adapter.interface.json` | **1.0.0（新增）** | 适配器声明：`layer ∈ L0..L3`、`determinism`、`claim_type_allowed[]`、`can_affect_closure`、`predicate_checks[]`；**L2/L3 & heuristic/llm ⇒ can_affect_closure=false** | spec §5.3「L2/L3 只提案」此前仅文档/代码分支，无契约约束 | 新增；无存量消费者 |

**契约测试**：6 schema 自校验 6/6；fixture 合法 12/12 通过、非法 12/12 精确 pointer 拒绝；真实产物回放 3/3（h09 push、h09 pull、live scopes.yaml）；H-01 草案结构等价；反事实红先证 3/3。证据 = `test_reports/f37/hsg/ch2/submission/{validation.json,red_first.json,manifest.json}`。

**未做**：未改 `host_protocol` / `ide_panel/**` / `subagent/**`；未提升 `hsg-ui-snapshot/v1`；未引入跨文件 `$ref`。

**回滚**：删除 6 文件并撤销本条即可（全新增、零消费者）；详见送审包 `ROLLBACK.md`。
```

---

## 附：落位决定（2026-11-02，治理提交后登记，不改已提交内容）

- 治理提交：`ch-hsg2-anchor-v1-20261102`（`awaiting_human`）。
- 落位路径：**`public/schema/anchor/` 家族子目录**（与 `subagent/`、`ide_panel/`、`blackbox/`、`kernel/` 一致；消 `signal` 与 `subagent_signal` 的歧义）。
- 文件后缀：**保留 `anchor_adapter.interface.json`**（`.interface.json` 为「适配器声明接口」的新约定；现有 `public/schema/**` 无 `.interface.*` 先例，故在此显式登记为约定，而非沿用既有惯例）。
- 已提交的 6 个 schema 文件**内容不变**（本附注只登记落位口径；CHANGELOG 条目中的 `<PATH>` 落位时替换为 `schema/anchor`）。
