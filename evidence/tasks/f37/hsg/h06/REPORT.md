# f37 · Homura-s-gun · H-06 提取适配器 L0–L3 证据报告

> **叶**：H-06（W2）· **性质**：叶级单写面证据，**不宣称 W2 / F37 闭合**，未接入产品运行时，未提交 git。
> **状态**：叶级自测 **PASS**（`evidence.json.status=PASS`，failures=0）；GN-004 / 人类复核未发生；C-HSG-7 / C-HSG-15 仍待 W2 收口。
> **运行**：`python test_reports/f37/hsg/h06/tools/run_h06.py`（本地、无网络、无真实 LLM、无子进程、无可见窗；内部 deadline 180s，实际 ≈0.17s）。
> **schema 引用**：`test_reports/f37/hsg/h01/draft/anchor.schema.json`（H-01 草案，只读；枚举由适配器运行时从该文件加载，**代码不复制枚举**）。

---

## 一、实现文件与入口

### extractors（L0–L3）

| 文件 | 职责 | 入口 |
|---|---|---|
| `modules/模块13_Homura-s-gun锚点契约/extractors/claim_record.py` | 统一 `ClaimRecord` 与层/来源/提案不变量 | `ClaimRecord` / `assert_no_supported` / `scan_supported_violations` / `assert_spans` |
| `.../extractors/l0_declared.py` | 文档级唯一 fenced `anchor` 块 | `extract_l0(path)` / `extract_l0_text` / `extract_blocks` / `count_anchor_blocks` |
| `.../extractors/l1_structured.py` | Markdown 表格 / JSON list-object / checklist | `extract_table` / `extract_json` / `extract_checklist` / `extract_structured` |
| `.../extractors/l2_pattern.py` | 正则 + 状态词候选（低置信） | `extract_l2_file` / `scan_text` |
| `.../extractors/l3_llm_proposal.py` | 注入候选 / 确定性 stub（无 LLM） | `extract_llm_proposals_file` / `extract_llm_stub` |
| `.../extractors/scope_hint.py` | 只读 `scopes.yaml` 的 scope 解析/路径派生提示 | `load_registry` / `resolve_scope` / `derive_scope` / `apply_scope_hints` |
| `.../extractors/__init__.py` | 统一导出 | — |

### adapters（anchor/v1 映射）

| 文件 | 职责 | 入口 |
|---|---|---|
| `.../adapters/anchor_v1.py` | 从 H-01 草案 schema 读取必填字段/枚举；映射 ClaimRecord；标记缺失/未知/notary 字段 | `load_contract` / `map_record` / `map_records` |
| `.../adapters/claim_types.py` | 从 schema 读取已知 claim_type；未知类型提示需扩展 | `known_claim_types` / `describe_claim_type` |
| `.../adapters/__init__.py` | 统一导出 | — |

### 证据与夹具

- `test_reports/f37/hsg/h06/tools/run_h06.py`：通道 A 机测 harness（正/反 fixture、红先证、器械自检、性能）。
- `test_reports/f37/hsg/h06/fixtures/**`：L0 4 件、L1 5 件、L2 3 件、L3 3 件（manifest 计数 4/5/3/3）。
- `evidence.json` / `red_first.json` / `selfcheck.json` / `perf.json`。

---

## 二、统一 ClaimRecord

字段：`source_layer(L0|L1|L2|L3) / provenance / path / line_or_span / scope / claim_fields / confidence / proposal_only / reasons[]`，附加只读派生：

- `supported`（恒 false；L0/L1 也不在提取阶段宣称闭合）
- `verdict`：L0=`DECLARED`、L1=`STRUCTURED`、L2/L3=`PROPOSAL`
- `closure_effect`：L0/L1=`eligible_pending_validation`；L2/L3=`none_proposal_only`

不变量（构造期强制）：

1. `L0→declared`、`L1→structured`、`L2→heuristic`、`L3→llm`；错配即 `ClaimRecordError`。
2. L2/L3 必须 `proposal_only=true` 且 `supported=false`；否则 `ProposalInvariantError`。
3. L0/L1 必须 `proposal_only=false` 且 `supported=false`（提取不等于闭合）。
4. `confidence ∈ [0,1]`；`line_or_span` 非空；`reasons` 为字符串元组。

映射：`adapters/anchor_v1.py` 只保留 schema `definitions.claim.properties` 中的字段；必填缺失逐项返回；notary 字段（`content_hash` 等）显式拒绝；枚举违规用 schema 运行时加载的枚举判定。**提取层不计算 SUPPORTED，也不做 L-02/L-03 语义裁判。**

---

## 三、各层能力与限制

### L0（`declared`，不提案）

- 复用 H-01 `DOC-UNIQUE` 口径：` ```anchor ` 围栏识别、0 块报错、>1 块报错（pointer `/blocks/1`）、未闭合围栏报错。
- 校验块内 `schema=anchor/v1`、`claims` 非空数组（≤2048）、每条 claim 为对象。
- 输出 `record.provenance=declared`（来源层）、`proposal_only=false`、`supported=false`、`confidence=1.0`，span 为块围栏行范围。
- **限制**：不做完整 schema 校验、不做 authority/evidence/scope 校验；这些属 H-01/H-02。
- **legacy 双口径（已裁，不合并）**：`source_layer=L0` + `record_provenance=declared` 表示“文档级 `anchor` 块被显式发现”这一**来源层**；`claim_fields["provenance"]=structured`（以及 `claim_type` 等 claim 字段）是 H-05 legacy 草案的**声明生产层**，原样保留。两者是**两个维度，不是冲突**；映射时保留 claim 级 `structured` 并记录 `claim_provenance_preserved:structured`，避免破坏 H-05 归档语义与 H-01/H-02 的归档豁免边界。

### L1（`structured`，非提案）

- **Markdown 表格**：表头（中/英别名）映射到 claim 字段；`scope` 列作为文档级提示；复杂字段（subject/asserted_by/evidence/authority/valid_until）按 JSON 解析；缺失字段写入 `missing_claim_fields`；不产生闭合影响。
- **JSON list/object**：支持单 claim 对象、`{scope, claims[]}`、`list[claim]`；行 span 尽量定位到 `"id"` 行，失败回退整文档。
- **checklist**：`- [x]`→`asserted_status=已闭合`，`- [ ]`→`未闭合`；id 优先取行首稳定 token（如 `C-HSG-15`），否则确定性派生；其余字段缺失标记。
- 输出 `provenance=structured`、`proposal_only=false`、`supported=false`，**仍须经 H-02 L-01/L-02/L-03/L-04/L-05 校验**。
- **限制**：表格/checklist 是结构适配器，不是 schema 校验器；表格单元格非 JSON 对象时保留字符串并标记；`rule_engine`/`system_auto` 等权威不足不会在提取层被提升为闭合。

### L2（`heuristic`，只提案）

- 同一行同时命中「ID 形态」（`C-HSG-15`、`T12`、`f37`、`s4-5` 等）与「状态词」（`已闭合`/`未闭合`/`当前不可判定`/`SUPPORTED` 等）时产生候选。
- 跳过所有 fenced 代码块；输出候选 `id/subject/claim_type=closure(推断)/asserted_status/provenance=heuristic`、低置信 `0.3`、`line_or_span` 含行列与截断 excerpt。
- 输出 `proposal_only=true`、`supported=false`、`verdict=PROPOSAL`；reason 明示 `proposal_only_never_supported`、`requires_homura_confirmation`。
- **限制**：低召回/低精度；不判语义是否成立；不解析跨行/表格复杂语义；候选必须 Homura/GN-004 确认。

### L3（`llm`，只提案）

- 只接受**注入的候选 JSON**（`{candidates:[]}` 或 list）或**确定性 stub**（`[[claim:id|status]]` 标记）；**不调用真实 LLM/网络**。
- 候选中的 `supported/verdict/confidence/span/note` 等控制键不会进入 claim；若候选声明 `supported=true` 或 `verdict=SUPPORTED`，强制丢弃并记录 `candidate_supported_rejected`。
- 输出 `provenance=llm`、`proposal_only=true`、`supported=false`、`verdict=PROPOSAL`；reason 明示必须 Homura + GN-004 确认。
- **限制**：候选与其 span 来自外部注入，提取器不验证其真实性；无候选时输出空集。

### scope 处理

- 只读 `modules/模块13_Homura-s-gun锚点契约/core/scopes.yaml`（H-04 owner）；不写注册表、不复制枚举。
- 已知 scope → `scope_registered`；alias（`b7`→`f37/b7`）→ `scope_registered`；未知 → `S-UNKNOWN-SCOPE:<scope>` + `unknown_scope_rejected_from_active_set`；路径命中派生规则 → `scope_derived:<scope>:<rule>`；无命中 → `S-DERIVE-NOMATCH`。
- 所有 scope 提示**不改变** `supported/proposal_only/verdict/closure_effect`；注册表指纹运行前后一致。

---

## 四、正/反 fixture 结果

| 层 | fixture | 期望 | 实测 |
|---|---|---|---|
| L0 | `single_block.md` | 1 块 / 2 claims / declared | 1 / 2 / `declared` |
| L0 | `two_blocks.md` | `DOC-UNIQUE` @ `/blocks/1` | 命中 |
| L0 | `no_block.md` | `DOC-UNIQUE` @ `/blocks` | 命中 |
| L0 | `unterminated.md` | `DOC-UNIQUE`（unterminated） | 命中 |
| L1 | `table_valid.md` | 2 条 / 14 字段齐 / structured | 2 / 无 missing |
| L1 | `table_missing.md` | 1 条 / 缺字段标记 | 1 / missing 含 authority+evidence |
| L1 | `structured_object.json` | 2 条 / json | 2 |
| L1 | `structured_list.json` | 1 条 / json | 1 |
| L1 | `checklist.md` | 2 条 / `已闭合`+`未闭合` | 2 / 状态一致 |
| L2 | `hit.md` | 3 候选 / span 非空 | 3 |
| L2 | `miss.md` | 0 | 0 |
| L2 | `false_positive.md` | 0（状态词无 id、id 无状态词、围栏内跳过） | 0 |
| L3 | `proposal.json` | 1 候选 / llm / PROPOSAL | 1 |
| L3 | `forbidden_supported.json` | 1 候选 / 强制非 SUPPORTED / `candidate_supported_rejected` | 1 |
| L3 | `stub_marked.md` | 1 候选 / 确定性 stub / 无 LLM | 1 |

### L0 提取计数（冻结输入）

| 文档 | 块数 | claims |
|---|---|---|
| `h01/examples/valid_document.md` | 1 | **2** |
| `h05/legacy-86.anchor.draft.md` | 1 | **86** |

### L2/L3 `SUPPORTED` 机判

- `scan_supported_violations(L2)=[]`、`scan_supported_violations(L3)=[]`。
- 序列化输出扫描：无 `"supported": true`、无 `"verdict": "SUPPORTED"`。
- 所有 L2/L3 记录：`proposal_only=true`、`supported=false`、`verdict=PROPOSAL`、`closure_effect=none_proposal_only`。

---

## 五、红先证（GREEN / RED 两跑）

来源：`red_first.json`（`verdict=PASS`）。

**GREEN（预期结果）**

- L0 单块 → 2 claims。
- `assert_no_supported(L2)` / `assert_no_supported(L3)` → 通过。
- L0 双块 → `DocUniqueError`（correct failure）。

**RED（故意错误断言/变异，必须失败）**

| case | 期望失败 | 实测 |
|---|---|---|
| `l0_two_blocks_wrong_expectation`（断言块数=1） | `AssertionError` | `AssertionError` |
| `l2_mutated_to_supported`（`replace(supported=True)`） | `ProposalInvariantError` | `ProposalInvariantError` |
| `l3_mutated_to_supported` | `ProposalInvariantError` | `ProposalInvariantError` |
| `l2_judge_detects_supported`（伪 SUPPORTED 记录 -> 断言 violations==[]） | `AssertionError` | `AssertionError`（violations 非空） |
| `l0_no_block_wrong_expectation`（断言块数=1） | `AssertionError` | `AssertionError` |

结论：L2/L3 的「永不 SUPPORTED」不是纸面声明，构造期不变量与机判均可红；L0 双块/无块错误路径可红。

---

## 六、器械自检

来源：`selfcheck.json`。

| 自检项 | 结果 |
|---|---|
| fixture 计数 | L0 4/4、L1 5/5、L2 3/3、L3 3/3，无缺失/多余 |
| 实际解析发生 | L0 example=2、legacy=86、L1 table=2、L2=3、L3=1 |
| span 非空 | L2/L3 全部 `start_line>=1`、`end_line>=start_line` |
| 层/来源一致 | L0:declared=88、L1:structured=2、L2:heuristic=3、L3:llm=1 |
| SUPPORTED 机判 | L2/L3 均 0 违规 |
| scope 注册表 | 运行前后 sha256 一致（未写） |

L0 块 span：example `34–114`，legacy `12–2943`（行号）。

---

## 七、性能（负载敏感）

来源：`perf.json`。**标注：本机墙钟，受并发负载影响；非恒真判据。**

| case | n | p50 | p95 | max |
|---|---:|---:|---:|---:|
| L0 example | 100 | 0.075 ms | 0.134 ms | 0.177 ms |
| L0 legacy（86 claims） | 30 | 2.285 ms | 2.687 ms | 3.266 ms |
| L1 table | 200 | 0.095 ms | 0.111 ms | 0.178 ms |
| L2 hit | 200 | 0.049 ms | 0.059 ms | 0.121 ms |
| L3 proposal | 200 | 0.009 ms | 0.010 ms | 0.027 ms |

单文档 p50 均远低于 100 ms 量级目标；harness 断言 `p50 <= 100ms`。

---

## 八、映射到 anchor/v1（不复制枚举）

- 契约来源：`test_reports/f37/hsg/h01/draft/anchor.schema.json`；`required` 14 项、`claim_type` 枚举均运行时读取。
- L0 example：missing=0、claim provenance=`declared`；`source_layer=L0` + `record_provenance=declared`，与 claim 级一致。
- L0 legacy：missing=0、claim provenance=`structured`；`source_layer=L0` + `record_provenance=declared`（来源层），claim 级 `provenance=structured` 原样保留（声明生产层）。
- **`map_record` 为何保留 claim provenance**：anchor/v1 的 `claim.provenance` 描述 claim 的**生产来源**（declared/structured/heuristic/llm），不是“这次从哪个提取层读到它”。L0 读取 legacy 文档只说明“来源层是显式块”，不改变 legacy claim 原本由 structured 归档生产的事实。若用 `record.provenance=declared` 覆盖 claim 级 `structured`，会把 legacy 归档 claim 误变成普通显式声明，破坏 `status=archived + provenance=structured` 的归档豁免判定边界（L-04/L-08）。因此 `map_record` 在 claim 自带 provenance 时**保留原值**，仅在其缺失时回退到 `record.provenance`；并在 `notes` 同时记录 `extraction_provenance:<layer provenance>` 与 `claim_provenance_preserved:<claim provenance>`。
- L1 缺字段表：missing 非空，含 `authority`/`evidence`。
- L2：provenance=`heuristic`，notes 含 `proposal_only:never_supported`。
- L3：provenance=`llm`，claim 内无 `supported`/`verdict`。
- notary 字段（如 `content_hash`）被显式拒绝，不进入 claim；非法 `claim_type` 由 schema 加载枚举检出。

---

## 九、给 H-07 的接口说明（来源层 vs claim 生产 provenance）

H-07（notary/core）消费 `ClaimRecord` / `MappingResult` 时，**必须把两个维度分开处理**：

| 维度 | 字段 | 语义 | H-07 用法 |
|---|---|---|---|
| 来源层 | `source_layer` + `record.provenance` | 这条 claim 从哪条提取路径被读到（L0 显式块 / L1 结构适配 / L2 正则 / L3 注入候选） | 审计、来源追溯、提取统计；**不得**用它覆盖 claim 的生产 provenance |
| 声明生产层 | `claim_fields["provenance"]`（映射后 `claim.provenance`） | claim 自身如何生产（declared/structured/heuristic/llm） | 校验/归档/豁免判定（如 L-04/L-08 的 `provenance=structured` 条件）、身份与历史追溯 |

硬性约束：

1. **不得把 L0 来源覆盖成 claim provenance**：不得因为 `source_layer=L0` 就强制把 `claim.provenance` 改成 `declared`；legacy 归档 claim 的 `structured` 必须原样保留。
2. **不得因双口径判冲突/无效**：`record.provenance != claim.provenance` 不是 schema 违规、不是冲突、不是无效；这是“来源层 vs 声明生产层”的正常分离。H-07 不得自动归一、不得静默选边、不得据此拒绝 claim。
3. **分别落盘/索引**：建议 notary/投影同时保留 `extraction_source_layer`、`extraction_provenance`（record 级）与 `claim.provenance`（claim 级）；判定归档豁免/校验语义只看 claim 级，来源审计看 record 级。
4. **差异留痕**：当两层不一致时，保留原值并记录 `extraction_provenance:<v>` 与 `claim_provenance_preserved:<v>`；若需改变 claim 生产 provenance，只能走新世代 + `supersedes` / Homura/GN-004 裁决，不得在映射层静默改写。
5. **非 legacy 边界**：普通 L0 显式声明通常 claim 级也是 `declared`；若出现不一致，按上述“保留两者 + 记录差异”处理，交 Homura/GN-004 判断，不得自动归一。

---

## 十、未闭合项 / 风险

1. **叶级 PASS ≠ W2/F37 闭合**：未做 GN-004 独立审查、未获人类签收；C-HSG-7/C-HSG-15 待 W2 收口。
2. **未接入产品运行时**：H-06 只提供提取器/适配器与证据；尚未与 H-02 validator、H-07 notary、signal/UI 接线。
3. **L0 legacy provenance 双口径：已裁（不合并，两个维度）**：`source_layer=L0` + `record_provenance=declared`（来源层）与 claim 级 `provenance=structured`（声明生产层）并存；映射保留 claim 级值。这不是待裁决项，H-07 不得据此判冲突/无效。
4. **L1 不是校验器**：表格/checklist 只做结构映射与缺失标记；字段合法性、scope 成员、证据存在性仍由 H-02 判定。
5. **L2 精度/召回有限**：同行 ID+状态词启发式，可能漏跨行声明、可能命中叙述性文本；已跳过围栏块，但不做语义裁判。
6. **L3 无真实模型**：只接受注入候选/确定性 stub；候选 span 真实性未验证；必须 Homura + GN-004 确认。
7. **性能为负载敏感**：本机测量；并发/低内存下可能上升，不是恒真判据。
8. **schema 仍是 H-01 草案**：正式 `public/schema` 落位须 CH-HSG-2（s0601 + Geass + 人类）；schema 变更时适配器会自动重载字段/枚举，但表头别名可能需要同步。
