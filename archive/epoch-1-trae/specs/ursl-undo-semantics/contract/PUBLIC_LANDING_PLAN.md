# URSL P4.1 · public 落位计划（PUBLIC_LANDING_PLAN）

> **状态**：**计划态，未执行**。本文件只描述「若未来 V-URSL-2 批准，public 如何落位」，不写 `public/`、不调用 Geass、不启动 s0601。
> **权威**：`spec.md §4.9/§7.1/§八`、`topology.md §六 T5`、`AGENTS.md §4.5/§4.12`、`rules-3`（可验证性/版本化）、`rules-6`（变更档）。
> **当前事实**：`public/schema/**` 逐字节未变；URSL 契约模板仅存在于 `.trae/specs/ursl-undo-semantics/contract/`。
> **触发条件**：**V-URSL-2（契约边界 / public 暴露）** 经人类批准 + s0601 正式流程 + Geass 写入 + 独立审查。缺一不得落位。

---

## 一、落位目标

若 V-URSL-2 批准，URSL 语义契约的**结构权威**落位到：

```
public/schema/undo/
├── undo_intent.schema.json
├── undo_plan.schema.json
├── undo_receipt.schema.json
├── blocked_outcome.schema.json        # 2026-11-05 P4.1 扩展
├── restore_intent.schema.json
├── restore_receipt.schema.json
├── recovery_intent.schema.json        # 2026-11-05 P4.1 扩展（条件：人类裁是否进 public）
├── recovery_receipt.schema.json       # 2026-11-05 P4.1 扩展（同上）
├── residual.schema.json
├── retention.schema.json              # 2026-11-05 P4.1 扩展（策略投影；建议不首版进 public）
└── CHANGELOG.md
```

> **2026-11-05 扩展**：模板从 6 个增至 10 个。`blocked_outcome` 属 URSL 语义信封，建议进 public；`recovery_*` 与 `retention` 是否进 public 取决于 V-URSL-2 的契约边界裁决（Recovery 是系统面收据，retention 是机制策略投影）。

> `public/schema/undo/` 是**新增目录**，不覆盖既有 `public/schema/**` 任何文件。若人类裁决选择其他目录名（如 `public/schema/ursl/`），以人类裁决为准；本计划默认 `undo/`。

### 1.1 文件映射

| 模板（当前） | public 落位（批准后） | 版本 |
|---|---|---|
| `contract/undo_intent.schema.json` | `public/schema/undo/undo_intent.schema.json` | `eureka.undo.intent/1`；schema `1.0.0` |
| `contract/undo_plan.schema.json` | `public/schema/undo/undo_plan.schema.json` | `eureka.undo.plan/1`；schema `1.0.0` |
| `contract/undo_receipt.schema.json` | `public/schema/undo/undo_receipt.schema.json` | `eureka.undo.receipt/1`；schema `1.0.0` |
| `contract/blocked_outcome.schema.json` | `public/schema/undo/blocked_outcome.schema.json` | `eureka.undo.blocked/1`；schema `1.0.0` |
| `contract/restore_intent.schema.json` | `public/schema/undo/restore_intent.schema.json` | `eureka.restore.intent/1`；schema `1.0.0` |
| `contract/restore_receipt.schema.json` | `public/schema/undo/restore_receipt.schema.json` | `eureka.restore.receipt/1`；schema `1.0.0` |
| `contract/recovery_intent.schema.json` | `public/schema/undo/recovery_intent.schema.json`（条件） | `eureka.recovery.intent/1`；schema `1.0.0` |
| `contract/recovery_receipt.schema.json` | `public/schema/undo/recovery_receipt.schema.json`（条件） | `eureka.recovery.receipt/1`；schema `1.0.0` |
| `contract/residual.schema.json` | `public/schema/undo/residual.schema.json` | schema `1.0.0`（无 DTO `v`） |
| `contract/retention.schema.json` | `public/schema/undo/retention.schema.json`（条件/建议暂缓） | schema `1.0.0`（无 DTO `v`；策略投影） |
| `contract/validate_contracts.py` | **不落 public**（工具留在 spec/证据域） | — |
| `contract/fixtures/**` | **不落 public**（样例留在 spec/证据域） | — |

### 1.2 三层投影边界

| 层 | 内容 | 落点 |
|---|---|---|
| **值权威** | 枚举值、字段语义、不变量（spec §二/§四） | `spec.md`（本支线） |
| **结构权威** | JSON Schema 结构（本批 6 模板） | 批准前 `contract/`；批准后 `public/schema/undo/` |
| **派生投影** | TS 类型 / 编译器 DTO / UI 类型 | 各消费方（模块3/模块14/cherry），须以契约测试锁定一致 |

**纪律**：public 落位只搬**结构**，不复制 spec 的语义正文；投影层不得成为第二真相源。

---

## 二、s0601 要点（批准后执行）

1. **变更登记**：新增 6–10 个契约文件（按 V-URSL-2 裁决范围；MINOR，首版 `1.0.0`；若人类要求与 `cui.undo/1.0.0` 对齐，可标 `1.0.0` 初始冻结）。2026-11-05 扩展后模板共 10 个：core 6 + `blocked_outcome` + `recovery_intent` + `recovery_receipt` + `retention`。
2. **影响面识别**：
   - 直接消费者：URSL 编译器（P2a-1）、F38 `cui.control`（P1b-1）、F28 能力面（P2b）、UI 收据（P2c/P5.1）、GN-004。
   - 间接消费者：契约测试、模块级 AGENTS.md、`public/schema/CHANGELOG.md`。
   - 不改变：F38 `cui.control/1.1.0`、F28 能力键、现有 `public/schema/**` 文件。
3. **版本化**：
   - 新增文件 = MINOR；首版写 `$comment @version 1.0.0` + `v` 常量 `/1`。
   - 删除字段/改类型 = MAJOR；新增可选字段/枚举值 = MINOR；描述修正 = PATCH。
   - `public/schema/undo/CHANGELOG.md` 记录 `1.0.0` 首版来源（P4.1 + V-URSL-2 批准号）。
4. **Geass 写入**：经 `governance_submit(submission_type=contract)`，由 Geass 唯一写 `public/`；URSL 不直接编辑。
5. **可验证性**：
   - 落位后把 `validate_contracts.py` 的 fixtures 作为契约测试基线（正/反/红先证）；
   - 消费者 schema 投影测试：TS 类型与 JSON Schema 双通过（合法载荷双通过、非法载荷双拒绝）；
   - `public/` 指纹前后核对，确认只新增 `public/schema/undo/**`。
6. **人类闸门**：V-URSL-2 裁决 + s0601 批准 + Geass 执行记录，三者齐备才可宣称 public 落位完成。
7. **不执行项**：本计划不建跨模块传输通道（V-URSL-3）；不写 F38/F28 实现；不启 dev。

---

## 三、影响面

| 面 | 影响 | 处置 |
|---|---|---|
| `public/schema/undo/**` | 新增 6–10 文件 + CHANGELOG（按 V-URSL-2 裁决） | 只经 Geass 写入；不覆盖既有文件 |
| URSL 编译器（模块3，H-2 已裁） | 从 `contract/` 切到 `public/schema/undo/` 读取结构 | P2a-1 接线时以 public 为结构权威；不复制值 |
| F38 `cui.control`（模块14） | `UndoPlan/Receipt` 结构对齐；`cui.undo/1.0.0` 信封 | P1b-1 消费；不改 F38 既有六方法 |
| F28 能力面（模块0/3/cherry） | 能力映射/双腿/redo/compact/fork 的 DTO 对齐 | P2b/P2c 消费；不夺 F28 写面 |
| UI 收据面板 | 字段呈现（含 `out_of_scope` 单列） | P2c/P5.1；只交片段 |
| 契约测试 | 新增 `public/schema/undo/**` 校验 | 复用 P4.1 fixtures；纳入 L0 契约层 |
| 既有 public 文件 | **零改动** | 指纹核对；未批准逐字节不变 |

---

## 四、回滚方案

1. **批准前**：`public/` 零改动；回滚 = 不执行，删除本计划不构成变更。
2. **批准后、落位失败**：
   - 由 Geass 按 s0601 回滚记录撤销**本次新增**的 `public/schema/undo/**`；
   - 既有 `public/schema/**` 不动；
   - `contract/` 模板与 fixtures 保留，作为下一次尝试的输入；
   - 记录失败原因与指纹，不静默重试。
3. **落位后发现问题**：
   - 不得直接编辑 public 回退；走 s0601 PATCH/MINOR/MAJOR 修正；
   - 消费者回退到上一契约版本需同步 CHANGELOG 与投影测试。
4. **禁止**：删除/覆盖既有 public 契约来「回滚」；未走 s0601 的「顺手修正」。

---

## 五、落位前检查清单（全部满足才可提交 V-URSL-2）

- [ ] V-URSL-2 已由人类批准（契约边界 / public 暴露）。
- [ ] 6 模板通过 `validate_contracts.py`（meta + 正/反 + 红先证 ≥4）。
- [ ] `additionalProperties:false`、版本常量 `/1` 与 `1.0.0`、`OUT_OF_SCOPE` / `IN_SCOPE_UNRESOLVED` 分列、`verdict` 三值均已在模板中钉死。
- [x] `BlockedOutcome` 模板已补齐（2026-11-05 P4.1 扩展：`contract/blocked_outcome.schema.json`，validate PASS）。
- [ ] `RecoveryIntent` / `RecoveryReceipt` / `retention` 是否进 public 已由人类裁决（建议：`recovery_*` 条件纳入；`retention` 暂不进 public）。
- [ ] 影响面清单与消费者确认（F38/F28/UI/GN-004）。
- [ ] `public/schema/undo/CHANGELOG.md` 草稿就绪。
- [ ] s0601 变更档与 Geass 提交包就绪。
- [ ] 回滚方案与指纹核对方案就绪。
- [ ] 独立审查（GN-004）与人类 [V] 完成。

---

## 六、明确不做（本计划边界）

1. 不写 `public/`；不调用 Geass；不执行 s0601。
2. 不建跨模块传输通道（V-URSL-3）。
3. 不改 F38/F28/cherry 实现。
4. 不把 `contract/validate_contracts.py` 或 fixtures 放进 public。
5. 不宣称 U2 已闭合（U2 仍依赖 P1b-1/P4.3 与 public 裁决）。
6. 不 git、不起 dev、不碰共享核/桥。

---

## 七、未决与后续

| 项 | 状态 | 归属 |
|---|---|---|
| **V-URSL-2** public 暴露 | 未触发；本计划为其输入 | 人类 + Geass + s0601 |
| **BlockedOutcome schema** | 已补齐（2026-11-05 P4.1 扩展）；是否进 public 待 V-URSL-2 | 人类 + Geass |
| **RecoveryIntent / RecoveryReceipt schema** | 已补齐（2026-11-05 P4.1 扩展，结构真相源 = DTO）；建议条件纳入 public | 人类 + Geass |
| **retention schema** | 已补齐（策略投影；无 DTO `v`）；建议不首版进 public | 人类 + Geass |
| **V-URSL-3** 跨模块传输 | 未裁；不影响 public 结构落位 | 人类（架构分叉） |
| 消费者投影（TS 类型） | 未做；落位后由各 owner 接线 | P2a-1/P2b/P2c |
| `public/` 指纹基线 | 落位时由 Geass 取证 | s0601 |

> **一句话**：本计划是 V-URSL-2 的**待批输入**，不是执行记录；public 落位必须由 Geass 在人类批准后完成。
