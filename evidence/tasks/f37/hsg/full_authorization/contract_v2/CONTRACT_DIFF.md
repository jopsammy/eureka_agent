# CONTRACT_DIFF — anchor-header v1 → v2 + relation sub-schema + ChangeRecord source

> 状态：**DRAFT / NOT LANDED**。本目录只准备可直接走 s0601 的契约包；**未写 `public/**`**，不改 44 篇、不启动迁移。任何 PASS 不代表契约已冻结。
> 依据：`01_homura_contract_audit.md` §4/§7、`02_prokaryon_hsg_wiring_audit.md` §0/1/5/6、`03_anchor_migration_inventory.md` §4、`04_full_authorization_plan.md` §五。

---

## 1. 交付物与版本口径

| 交付文件 | 候选落位（Geass 执行） | `$id` | 版本口径 | 是否新建 |
|---|---|---|---|---|
| `anchor_header_v2.schema.json` | `public/schema/anchor/anchor_header_v2.schema.json` | `urn:eureka:anchor-header:v2`（新） | **载体新格式（v2）**；不是 v1 的 MINOR 加宽 | 新建 |
| `anchor_relations.schema.json` | `public/schema/anchor/anchor_relations.schema.json` | `urn:eureka:anchor-relation:v2`（新） | 新子 schema（relation item） | 新建 |
| `change_record_v2.schema.json` | **原地替换** `public/schema/anchor/change_record.schema.json` | `urn:eureka:anchor-change-record:v1`（不变） | `1.0.0 → 1.1.0`（**MINOR**，新增枚举值） | 原地改 |

- **v1 文件冻结**：`anchor_header.schema.json` 与其 `$id`、`required`、枚举、`additionalProperties:false` **零改动**。
- **为何不是 v1 MINOR**：v1 顶层 `additionalProperties:false` 且 claim 也 `additionalProperties:false`；若在 v1 内直接放行 `relations`，等于改 v1 语义并需要改 v1 文件字节（违背"v1 冻结"）。故采用**并行 v2 文件 + 新 `$id`**；族 CHANGELOG 记为"新增并行格式 + 双读"，**不得**表述为"v1 的 MINOR 加宽"。
- **change_record 例外**：`source` 是 `$id` 内既有字段的**新增枚举值**，向后兼容，`$id` 稳定，按 MINOR 原地升级，无需新格式。若人类要求"任何变更都新建文件"，则改为新 `$id` + MAJOR，代价是所有既有消费者改读新 id（当前消费者极少，见 §5）。

---

## 2. 字段差异

### 2.1 顶层（header carrier）

| 字段 | v1 | v2 | 兼容性 |
|---|---|---|---|
| `schema` | const `"anchor-header/v1"` | const `"anchor-header/v2"` | **不兼容**：v1 读 v2 文档、v2 读 v1 文档都要靠**双读分派**，不是同一 const |
| `scope` | 同格式 | **完全一致** | 兼容 |
| `claims[]` | 14 必填 claim | 同 14 必填 claim（逐字段同构）+ 可选 `relations` | 兼容（v1 claim ⊆ v2 claim） |
| `additionalProperties`（顶层/claim） | false | false | 一致 |

### 2.2 claim 级唯一新增：`relations[]`（v2-only，可选）

- 位置：claim 级可选；**省略 == `[]`**。
- `maxItems = 8`；每个 item `additionalProperties:false`。
- `type ∈ {supersedes, refines, depends_on, supports, contradicts, implements}`（六值冻结）。
- `target`：**稳定 claim id**（如 `h14.task.<slug>`）；**结构性拒绝路径分隔符** `^[A-Za-z0-9][A-Za-z0-9._:-]*$`（意图上比 v1 `claim.id` 更严：v1 允许 `/`，但 target **不得**是路径/scope/subject id）。
- `target_generation`：可选，`integer ≥ 1`；省略 = 读当前活跃代次。
- `unresolved`：可选布尔；true = 目标暂不在当前索引/读集，**不得替换或猜测 target**。
- **方向固定**：当前 claim（source）→ `target`；不接受反向字段。
- **明确不允许**（`additionalProperties:false` 结构性拒绝）：
  - 派生边：`part_of` / `at_time` / cluster membership / `shares_source` / `owned_by`；
  - 备注：`note` / 自由叙事；
  - 来源：`source` / `evidence` / `sources` 列表。
  - （注：`03` 的旧建议含可选 `note ≤200`；本包按本轮叶任务口径**明确排除** `note`，如人类要保留 note，需改 relation schema 并重跑红先验。）
- **语义职责（schema 不能表达）**：
  - **self-reference**：`target == 本 claim.id` → 非法（validator 职责，等同 v1 L-08 self-reference）；
  - **duplicate supersedes**：`claim.supersedes` 已权威承载一条 `supersedes` 边时，`relations[]` **不得重复**同一条边；
  - 上述两条由契约测试的语义检查钉住（见 §6）。

### 2.3 机械名保留决定

- **`evidence` 保留**（不改为 `sources`）；**`claim_type=evidence` 保留**（不改为 `support`）。UI 仅做人类文案映射：`sourcesOf(m) = m.sources ?? m.evidence ?? []`，显示"来源/支撑"。
- 依据 `01` §4.3 最新建议与 `04` §5.3：全量改名会冲击 44 篇字节、`content_hash`、Merkle root、oracle、`state44`、validator、adapter、fold、views、producer、U0，收益低于成本；改名属 v3/独立 MAJOR，另立批次。
- 本包 v2 schema 断言：不含 `sources` 属性、`claim_type` 枚举不含 `support`。

### 2.4 `ChangeRecord.source` 扩枚举

- v1：`a1 | rdcw | usn | git | reconcile`。
- candidate 1.1.0：**新增 `prokaryon_tool`**（DRAFT 采用）。旧五值不变，旧载荷仍合法（MINOR）。
- 详细取舍与代价见 `SOURCE_DECISION.md`。

---

## 3. 兼容面 / 不兼容面

**兼容（v1 文档与既有消费者不破）**
- v1 文件、44 篇 v1 文档、v1 解析/校验路径结构不变；v1 文档投影 `relations=[]`。
- `change_record` 旧五源载荷仍合法。
- `signal.schema.json`、`pending_candidate`、`anchor_record` **本包不改**（v2 最小路线只在 header 读取 relations，不落索引）。

**不兼容（需双读 / 需适配）**
- 单一 schema 无法同时接受 v1 与 v2 文档：`schema` const 不同。必须 **extractor / validator / producer / UI 双读**（按 `schema` 分派）。
- v2 文档不能被 v1 schema 接受；v1 文档不能被 v2 schema 接受。契约测试以双向拒绝钉住。
- 若 `pending_candidate` / `anchor_record` 未来**落盘** relations，则需另外登记（新增可选字段），不在本包。

---

## 4. 哈希 / Merkle / oracle / state44 影响

| 对象 | 仅加 `relations[]`（只在声明块内）时 | 说明 / 规则 |
|---|---|---|
| `body_hash` | **不变** | `body_hash` 定义 = 去掉整个声明块（含围栏）后正文的 sha256；relations 在声明块内，故 body_hash 不变。若同时改正文（含 generation/supersedes 散文）才变。 |
| `evidence[].hash` | **不变**（不重命名、不改来源） | 只有改来源引用才需重算。当前 184 refs 含 1 条 stale（`03` §4.2），迁移前需先解决。 |
| `content_hash` / 全文件 SHA-256 | **变** | producer 目前按**整篇字节**算 `AnchorLeaf.content_hash`；改声明块即改全文件 SHA。不得把 body_hash 与 content_hash 混为一谈。 |
| Merkle / root | **预期变** | 当前 root `sha256:874ec35b…2d309a8`；leaf content/generation/status/关系边改变都会改 root。必须重建 + 独立复核，**不得保留旧 root 冒充未变**。 |
| `oracle_frozen.json` | **旧 pin 变 stale** | 旧 pin 不可变；需生成"改前/改后"提案，独立验证 + 人类批准后才可重 pin，**禁止自动 pin**。 |
| `state44.json` | **全文件行哈希变** | 须由**独立实现**（非被测 producer）重建，44 行齐全，只对"已批准的新基线"报 `diff=[]`。 |
| V3 demo `relations_demo.json` | **无关** | 44 篇 without real relations；demo 边禁止拷进生产 claim。真实关系为 0 时 UI 必须如实显示。 |

> 结论：**本包默认不迁移 44 篇**，因此上述宽面漂移在 v2 契约落位 + 双读阶段**不触发**；只有进入 B0/B1 迁移才会触发，且必须走独立审计与整批回滚（见 `03` §4.2/§5）。

---

## 5. 下游消费者清单（本变更涉及面）

| 消费者 | 现状 | 本变更需要的适配 |
|---|---|---|
| 模块13 extractors / `validators/anchor_validate.py`（AH-*） | 只读 v1 header | 增加 v2 分派；relation 语义检查（self / duplicate supersedes / max 8） |
| 模块13 `ui/real_snapshot.py`（producer `make_leaf`） | **把 claim 置为空映射**（relations 会被读入后丢弃，属实现缺口） | 关系可见前必须先修投影链，再谈 UI |
| 模块13 fold / views / pull | 派生 `part_of/evidences/at_time/owned_by` | v2 relations 仅作**真实对象边**补充焦点态；不得与派生边混淆；不改 `I/V/C/S` 代数 |
| 模块13 push / `u0_hsg_signal` | 只消费 fold card | relations **不进入 push**；不改 `signal.schema.json` |
| 模块0 `u0_hsg_signal.py` header_context | D2 rows 的文字投影 | 若消费 v2，需双读；不得把 IRPSG 长叙事注入每轮 |
| 模块0 `u0_anchor_d2.py`（ChangeRecord 消费者） | 当前 `change_from_kernel_event` **不填 `source/version/ts`**（`_change_from_tool` 只产 op/path/seq） | W1 必须补 `source`（新 `prokaryon_tool`）与 `version/ts`，否则 ChangeRecord 不能通过 1.1.0 schema |
| 模块0 `u0_anchor_index.py` / `u0_injection_formatter.py` | 未接生产消费 | 若落 relations 需另行登记；本包不改 |
| 模块2 Homura prompt / 状态投影 | 待 W4 改写 | 需写入 v2 双读、relation 六类/方向/max8/unresolved、机械名保留 |
| 模块14 CUI closure gate | `closure_pending_provider` 无生产注册 | 与本契约无直接字段耦合；不因本包自动接线 |
| Cherry / HsgEntry / constellation.js | 读 8779 静态 snapshot；V3.2 demo relations | 真实关系为 0 时如实 0；门禁 demo/real 分列；不把 demo 当真实 |
| TS 类型投影（如 `packages/shared`） | 待核 | 若存在，需以契约测试锁定与 JSON Schema 一致（§4.12） |
| `ChangeRecord` 其他消费者（模块13/14 计划） | 计划中 | 读 1.1.0 双源；对 `source` 做 exhaustive 枚举者需加新值 |

---

## 6. 契约测试（本包已执行）

- 脚本：`contract_v2_test.py`（draft 契约 oracle：JSON Schema + 语义检查）。
- 入口：经 **F40 唯一入口** `test_reports/_harness/test_entry_adapter.py` 执行 2 个 case（green / red）。
- 结果：**green 40/40 PASS；red-first 40/40 全部 `AssertionError`（判据非恒真）**；adapter `counts={PASS:2}`，`exit_code=0`，`total_wall≈1.07s`。
- 证据：`evidence/contract_v2_green.json`、`evidence/contract_v2_red_first.json`、`evidence/adapter_run/**`。
- 覆盖：
  - 合法：v2 无关系 / 有关联 / `unresolved=true` / 独立 relation item / v1 header（双读）/ ChangeRecord 新源 / 旧源。
  - 非法：非法 type、target path、超 8、self（语义）、note、source 字段、unresolved 类型错、缺 target、v1 带 relations、重复 supersedes 边、ChangeRecord 非法 source。
  - 双读：v1 文档→v1 schema 接受；v2 文档→v1 schema 拒绝；v2 文档→v2 schema 接受。
  - 反漂移：header 内联 relation 定义与 `anchor_relations.schema.json` 结构相等。
  - 存量不破：v1 `change_record` 拒绝 `prokaryon_tool`（证明新增枚举确为必要 MINOR）。
- **边界**：本测试只证明 **draft 契约的结构/语义判据可区分**；不证明生产链已消费、不证明 44 篇已迁移、不证明契约已冻结。

---

## 7. 回滚

- 未落 `public/`：直接弃用本目录，无产品影响。
- 若已落位后需回滚：
  - 删除新增 `anchor_header_v2.schema.json` + `anchor_relations.schema.json`；
  - `change_record.schema.json` 按落位前快照（sha256）恢复 1.0.0；
  - 撤销族 `CHANGELOG.md` 本条与全局索引条目；
  - **不删除历史 CHANGELOG 条目**；**不回滚** v1 文件（本包未改其结构）。
- 迁移（B0/B1）回滚另见 `03` §5：整批 preimage 还原，staging 失败件保留隔离，不半批发布。

---

## 8. 最大风险

1. **双读未落地时的静默丢失**：若只落 schema 而 producer `make_leaf` 仍丢弃 claim，relations 会"被读入后丢失"——schema 正确 ≠ 关系可见。这是当前最大实现缺口。
2. **ChangeRecord.source 未填**：当前 D2 映射器不产 `source/version/ts`；不补则 1.1.0 契约形同虚设，W1 被阻断。
3. **root/oracle/state44 漂移**：任何 44 篇 v2 迁移都会改全文件 SHA、root、oracle pin 与 state44；无独立审计生成器前不得把这些写成闭合证据。
4. **target 语法收紧的残余风险**：为拒绝"路径式 target"，target 禁止 `/`；若存在合法 claim id 含 `/`，会被拒（当前 H-14 为点分命名，风险低，但需人类确认）。
