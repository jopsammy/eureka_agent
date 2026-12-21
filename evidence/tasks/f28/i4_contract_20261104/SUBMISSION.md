# f28 I4 · s0601 送审包（capability_semantics public 契约）

> **性质**：**送审材料**。本包**未写 `public/`**、未签契约；正式落位须 **人类批准 + Geass 写入 + GN-004**（`governance_submit(submission_type="contract")`，schema 硬拒 `skip_human_review`）。
> **授权链**：人类 2026-11-04 裁「**B 改 public 契约 + s0601**」——模块0 不再直接 import 模块3 内部实现，改为只依赖 public 契约。
> **基线**：C2 生产消费证据 `test_reports/f28/w2/c2_c5_20261104/`（`u0_http_bridge.py` 直接 import `capability_semantics`；`GET /api/capability/semantics` 返回 12 项）；`modules/模块3_控制面闸门/capability_semantics.py`（`SEMANTIC_VERSION=1.1.0`）；WP0 契约判定 `test_reports/f28/wp0_design/contract_decision.json`（G-C1-1 条件闸门）。
> **送审 ID 建议**：`f28-i4-capability-semantics-20261104`。
> **机判**：`validation.json` = **PASS**（16/16 fixture、全回路一致、红先证 4/4、器械自检通过）。

---

## 一、变更原因（为什么现在必须改契约）

1. **I4 / f28 红线 5**：模块间不得直接 import 实现，只能依赖 `public/` 契约 / API 形状。C2 为把语义表接成生产消费者，在 `u0_http_bridge.py` 新增了 `from 模块3_控制面闸门 import capability_semantics as _cap_semantics`，与既有 `u0_capability_ledger → capability_keys` 同属残余（G-C1-1 / G-C2-I4-1）。
2. **WP0 已预登记条件闸门 G-C1-1**：若人类选「改 public 契约」而非「人工例外 / 注入式改法」，则走 s0601 新增能力键派生契约；本包即该路径的正式送审。
3. **单一真相源**：模块3 仍是权威源；公共契约只承载**投影形状**，模块0 只消费 public 契约，不再依赖模块3 内部模块路径/符号。
4. **可观测性**：`GET /api/capability/semantics` 已是 C6 / 观测面的事实接口；把它从“内部形状”提升为公共契约，使下游可合法引用、可校验、可版本化。

---

## 二、变更内容

### 2.1 新增公共数据契约（1 文件）

**推荐落位**：`public/schema/capability/capability_semantics.schema.json`（家族子目录，与 `blackbox/`、`ide_panel/`、`subagent/`、`kernel/` 一致）。
**备选落位**：`public/schema/capability_semantics.schema.json`（扁平）。内容相同，仅路径不同（见 `BOUNDARY.md §二`）。
**版本**：`1.0.0`（首发）。
**`$id`**：`urn:eureka:capability-semantics:1.0.0`（备选：`capability_semantics.schema.json`）。

**字段边界**：

| 层级 | 字段 | 类型 / 约束 |
|---|---|---|
| root | `schemaVersion` | string，`const "1.0.0"`（契约结构版本） |
| root | `semanticVersion` | string，semver pattern（模块3 内容版本，当前 `1.1.0`） |
| root | `keySource` | string，minLength 1（幂等键权威指针， opaque） |
| root | `count` | integer，minimum 0；**必须 = capabilities.length**（消费者守卫） |
| root | `capabilities` | array，`minItems=12`、`maxItems=12`、`uniqueItems=true` |
| item | `capability` | string，小写点分 pattern |
| item | `idempotency` | enum：`natural / convergent / replay / creative / terminal / local` |
| item | `requiresTarget` | boolean |
| item | `eurekaSemantic` | string，minLength 1 |

**刻意不写死的**：
- **不枚举 12 个 capability id**（集合等值由契约测试对 `capability_keys.CAPABILITIES` 机判；避免 schema 与模块3 双清单）；
- **不 const `keySource`**（不把模块3 模块路径焊进公共契约；它是 opaque 指针）；
- **不 const `semanticVersion`**（内容版本独立演进）；
- **不 const `count`**（跨字段等值由消费者守卫；draft-07 无跨字段比较）。

### 2.2 CHANGELOG（2 处）

- 根 `public/schema/CHANGELOG.md` 顶部新增条目 → 见 `CHANGELOG_ENTRY.md §一`。
- 家族 `public/schema/capability/CHANGELOG.md` 首发 1.0.0 → 见 `CHANGELOG_ENTRY.md §二`。

### 2.3 不改的契约

- 不改 `ide_panel/**`、`blackbox/**`、`subagent/**`、`kernel/**`、`anchor/**`、`governance_event_log/**`；
- 不改 `public/interface_stub/**`（可选 pyi 见 §六 待裁点 7）；
- 不引入跨文件 `$ref`（契约自包含）。

---

## 三、影响面（s0601 三级分级）

### 3.1 必须立即阻断（顺序依赖）

| 项 | 说明 |
|---|---|
| 模块0 桥替换 import **不得早于** 契约落位 + artifact 生成 | 否则消费者 fail-closed，整桥不可用 |
| 共享桥 8770 的生效 | 需协同重启窗口（影响全支线；本 prep 叶不重启） |
| f28 C2 的“直接 import 消费”证据 | 实施批后由新证据替代；旧证据保留为历史 |

### 3.2 必须同步更新

| 资产 | 改什么 |
|---|---|
| `modules/模块3_控制面闸门/capability_semantics_projection.py`（新） | 生产者：`build/write/check` + CLI |
| `modules/模块3_控制面闸门/data/capability_semantics.projection.json`（新，生成物） | 12 项投影，随仓提交，`--check` 漂移门禁 |
| `modules/模块0_核适配层/u0_capability_semantics_consumer.py`（新） | 消费者：零模块3 import；schema + 跨字段守卫 + mtime 缓存 |
| `modules/模块0_核适配层/u0_http_bridge.py` | 删除 `_cap_semantics` import；`capability_semantics_projection()` 委托消费者；路由/handler 不变 |
| `modules/模块0_核适配层/test_f28_capability_semantics_consumer.py` | 改为 artifact/consumer 路径；新增子进程 I4 断言；`schemaVersion` 断言 |
| `modules/模块3_控制面闸门/test_capability_semantics_projection.py`（新） | 生产者：12/12、顺序、集合、creative/requiresTarget、`--check` 漂移 |
| f28 四锚 / 证据 | 实施批 append C2/I4 状态；本 prep 叶不写 |
| `.trae/documents/` | rules-6 变更档（本叶已写：`20261104_模块0_f28I4契约化.md`） |

### 3.3 可延后复核

| 资产 | 说明 |
|---|---|
| cherry 渲染层 | **不消费**该端点；零改动 |
| C6 / 观测面 | payload 仅新增 `schemaVersion`（additive）；忽略未知字段即可 |
| `public/interface_stub/U3_capability_semantics.pyi`（可选） | TypedDict 投影类型；人类裁是否需要（§六 待裁点 7） |
| `u0_capability_ledger → capability_keys` | 既有 I4 残余；**本契约不覆盖**（需接口/算法契约，另批） |
| `u0_governance_consumer → module3` | 既有跨模块接线；**本契约不覆盖**（另批） |
| README / 工程目录说明 | 契约落位后补索引 |

---

## 四、版本推进与语义

| 对象 | 旧 | 新 | 级别 | 理由 |
|---|---|---|---|---|
| `public/schema/capability/capability_semantics.schema.json` | 不存在 | **1.0.0** | **MINOR**（新增契约，add-only；无既有公共契约被改） | 首发 |
| `GET /api/capability/semantics` 载荷 | 无契约的 ad-hoc 形状 | 契约 1.0.0 形状（新增 `schemaVersion`） | **MINOR**（additive） | 旧消费者忽略未知字段仍兼容 |
| 模块3 `semanticVersion` | 1.1.0 | **1.1.0（不变）** | — | 语义内容未变 |
| 模块3 `SEMANTIC_VERSION` | 1.1.0 | 1.1.0（不变） | — | 同上 |

**两轴版本（必须区分，防误读）**：

- `schemaVersion` = **契约结构**版本（本 schema 的 `const 1.0.0`）；结构变更（字段/约束）走 s0601。
- `semanticVersion` = **模块3 内容**版本（12 项语义/分类/文本）；新增能力、改分类、改语义口径由模块3升版（MINOR/MAJOR 按 rules-3）。
- 二者不联动：内容升版不必改 schema；结构升版不必改语义。

**为什么不是 MAJOR**：公共契约是**新增**，没有旧公共契约被删改；端点载荷只增字段；`capabilities` 项字段与语义不变。按 rules-3 §六，additive = MINOR。

**为什么不是 PATCH**：新增了一个公共契约文件 + 端点的结构版本字段，超出“描述修正/默认值调整”。

---

## 五、契约测试（本包已执行）

复算：

```powershell
python test_reports/f28/i4_contract_20261104/tools/make_fixtures.py
python test_reports/f28/i4_contract_20261104/tools/validate_submission.py
```

| # | 判据 | 结果 | 证据 |
|---|---|---|---|
| T-1 | schema `Draft7Validator.check_schema` | **1/1 PASS** | `validation.json.schema` |
| T-2 | 正例：真实生产者投影 | **PASS** | `fixtures/valid_01_producer_projection.json` |
| T-3 | 正例：合成 12 项（证明不写死 id） | **PASS** | `fixtures/valid_02_synthetic_shape.json` |
| T-4 | 反例：12 条 schema 拒绝，pointer 精确 | **12/12** | `validation.json.fixtures` |
| T-5 | 反例：2 条消费者跨字段守卫拒绝 | **2/2** | `invalid_13` / `invalid_14` |
| T-6 | 生产者写 → schema → 消费者读回 | **一致** | `consumer_roundtrip.json` |
| T-7 | 生产者值 == 模块3 权威（12 项 / 顺序 / 集合 / creative / requiresTarget / semanticVersion / keySource） | **10/10** | `validation.json.producer_consumer_loop.value_checks` |
| T-8 | 快照新鲜（fixture == 当前生产者输出） | **true** | `snapshot_fresh` |
| T-9 | 红先证 4/4 | **detected 4/4** | `red_first.json` |
| T-10 | 器械自检 | schema 4,787B / fixture 16 个 54,436B / producer 12 / consumer 12 | `instrument_self_check` |

**红先证明细**：

| 案 | 反事实 | 结果 |
|---|---|---|
| R-1 | 根 `additionalProperties=true` → 额外字段夹具被接受 | detected |
| R-2 | 删 item `required: eurekaSemantic` → 缺字段夹具被接受 | detected |
| R-3 | `minItems=1` → 11 项夹具被接受 | detected |
| R-4 | 关消费者跨字段守卫 → count 不匹配夹具被接受 | detected |

---

## 六、仍需人类批准的契约要点（5 项）

1. **落位路径 / `$id`**：推荐 `public/schema/capability/capability_semantics.schema.json` + URN；备选扁平 + 文件名 `$id`。二者内容相同。
2. **能力集合是否钉死 12**：本包推荐 `minItems/maxItems=12`（新增/删除能力 = MINOR s0601）；备选“只钉形态（minItems 1）+ 集合等值只在测试”，允许模块3 以 `semanticVersion` MINOR 自行扩缩。**这是本契约最重要的取舍。**
3. **投影 artifact 落位与所有权**：推荐 `modules/模块3_控制面闸门/data/capability_semantics.projection.json`（生成后提交 + `--check` 漂移门禁 + env 覆盖）；备选中性 runtime 目录 / 启动时 launcher 重生成。需明确“谁负责刷新、何时刷新”。
4. **I4 范围**：本契约只闭合 `模块0 → 模块3.capability_semantics` 一条路径。是否同批覆盖 `u0_capability_ledger → capability_keys`（键派生）与 `u0_governance_consumer → module3`（治理接线）？二者需要不同类型契约（接口/算法），本包建议**另批**，避免把 s0601 扩成模块0↔模块3 全量解耦工程。
5. **版本两轴确认**：`schemaVersion=1.0.0`（结构）/ `semanticVersion=1.1.0`（内容）分离；公共契约首发 1.0.0 不改变 `semanticVersion`。

**附加待裁（可并入上列或默认）**：

6. **端点载荷兼容**：新增 `schemaVersion` 为 additive MINOR；确认无外部消费者要求旧精确形状（已知只有 C2 自测/观测面）。
7. **可选 pyi**：是否同时落 `public/interface_stub/U3_capability_semantics.pyi`（TypedDict 投影类型）？本包建议**先不落**，JSON Schema 已足够；若落，作为 1.0.0 同批 companion。
8. **桥启动行为**：artifact 缺失/损坏时 **import-time fail-closed（整桥拒绝启动）** vs. 仅该端点 503。本包推荐前者（与 C2 现状一致、不静默）；需人类确认。

---

## 七、送审指令建议（主线程 / Geass 执行）

```text
governance_submit(
  submission_type="contract",
  submission_id="f28-i4-capability-semantics-20261104",
  initiator="f28-I4-prep",
  target="public/schema/capability/capability_semantics.schema.json",
  what="新增 f28 能力语义投影公共契约 1.0.0（12 项 / semanticVersion / keySource / idempotency / requiresTarget / eurekaSemantic；draft-07，additionalProperties=false）；模块3 生产者 + 模块0 消费者适配设计见送审包",
  why="人类 2026-11-04 裁 B：模块0 不再 import 模块3 内部实现，改为只依赖 public 契约；闭合 f28 I4/G-C2-I4-1 的能力语义路径",
  excluded_alternatives=[
    "保持模块0 直接 import 模块3（违反 I4/红线 5）",
    "依赖注入 composition root 仍 import 模块3",
    "模块0 复制 12 项语义表（第二真相源）",
    "把 12 个 capability id 枚举进 schema（契约-内容双耦合）"
  ],
  evidence_refs=[
    "test_reports/f28/i4_contract_20261104/validation.json",
    "test_reports/f28/i4_contract_20261104/red_first.json",
    "test_reports/f28/i4_contract_20261104/manifest.json",
    "test_reports/f28/i4_contract_20261104/producer_projection.json",
    "test_reports/f28/i4_contract_20261104/consumer_roundtrip.json",
    "test_reports/f28/i4_contract_20261104/BOUNDARY.md",
    "test_reports/f28/i4_contract_20261104/ROLLBACK.md",
    "test_reports/f28/i4_contract_20261104/ACCEPTANCE.md",
    "test_reports/f28/i4_contract_20261104/ADAPTER.md",
    ".trae/documents/20261104_模块0_f28I4契约化.md"
  ]
)
```

> `contract` 型**禁止** `skip_human_review=true`（schema 硬拒）。本包必须人类裁决。

---

## 八、本包**未做**（边界）

1. 未写 `public/`（任何字节）；未签契约；未改 `CHANGELOG.md`。
2. 未改生产代码（`modules/模块3` / `modules/模块0` / cherry / `opencode/`）；`draft/` 只是拟落位文件。
3. 未写 `current-note.md` / s5 四锚 / f28 四锚；未 git。
4. 未起 dev、未碰共享核/桥/Cherry；未重启 8770。
5. 未自宣 I4 闭合；未自报 task_id；f28 整体仍未闭合、不可签收。

---

## 九、三段交接（rules-5 §二）

- **(1) 工程过程**：见 `README.md §五`。
- **(2) 交接状态**：**未闭合**——待人类批准 §六 5 项 → 治理提交 → Geass 落位 → 实施批 → GN-004 复审。实施顺序见 `ADAPTER.md §六`（#1 契约 → #2 生产者/artifact → #3 消费者/桥 → #4 回归 → #5 协同重启）。
- **(3) 最终结果**：本包文件索引见 `README.md §二`；机判 `validation.json` PASS；回滚 `ROLLBACK.md`；验收 `ACCEPTANCE.md`；独立审查 `GN004_PACKAGE.md`。
