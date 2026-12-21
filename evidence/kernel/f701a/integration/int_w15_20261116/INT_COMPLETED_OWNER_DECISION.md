# INT-W15 · completed fact owner 决策记录（不擅自改 UI 语义）

- 叶：`INT-V2-GATE`（W15；**决策请求记录，不实施、不裁决**）
- 日期：2026-11-16
- 关联：`INT_V2_RUN_GATE_DESIGN.md`（run 门设计）、W14 矩阵 `completed_fact` 行
- **未自闭合声明**：本文只记录"需要谁定、选项与影响面、证据需求"；不替 owner 决策、不改 UI 语义、不宣称 INT/F701-a 闭合。

---

## 一、问题

V2 `TerminalView.reason = 'completed'`（正常完成）当前**不产出** f39 终止事实：

- 模块12 映射层显式 fail-closed：`completed` / `null` / 其他 → `fact=null`，`reason='fact_withheld:reason:completed'`
  （`modules/模块12_集群树可视化/src/domain/terminalViewFact.ts:14-17`、`:117-124`）
- 设计注明："`completed` 是正常完成，不是 cancelled/failed；本层不把正常完成伪装成终止事实——映射归属由 owner 决策，登记为残余"（同上 `:14-17`）
- 测试已钉 fail-closed：`terminalViewFact.test.ts` G7（completed/null refuse）
- W14 矩阵登记：`completed_fact.status = UNCLOSED(owner_decision)`，detail = "mapping to UI completion is owner decision"
  （`test_reports/f701a/integration/int_w14_20261116/int_matrix_w14.json:67-74`）

**为什么不能由实现叶顺手改**：f39 事实值域只有 `cancelled | failed`（`terminalFacts.ts:17`），事实文案只有"人类终止 / 执行失败"两分支（`terminalFacts.ts:356-362`）；把 `completed` 塞进去会改变 UI 语义面（树图例/详情/活动/归档/导出），并可能与既有「完成」来源冲突（见 §三-1）。这是产品语义 + UI 归属问题，不是集成叶可自决的补丁。

---

## 二、谁需要定

| 角色 | 需要定什么 | 依据/边界 |
|---|---|---|
| **INT owner（集成统筹，W12 语境中的 M2 线）** | ①本波次是否把 completed 映射纳入范围；②是否允许以"残余登记"方式继续闭合其他项 | W12 收口输入 `INT_W12_CLOSEOUT_INPUTS.md` §三（"范围裁决"行）；INT 不拥有 UI 语义 |
| **产品 owner（终止/完成语义）** | 「completed」在产品语义上是否等价 UI「完成」；与既有 run 状态 `succeeded → completed` 的关系 | f39 spec §2.0.3（`deriveNodeActivity`：`runState='succeeded' ⇒ completed`，`modules/模块12_集群树可视化/src/domain/state.ts`）；产品语义不得由集成叶改写 |
| **UI owner（模块12 host owner + cherry host owner，W12 已如此分派）** | 若映射：值域扩展、图例/详情/活动/归档的渲染、props/类型、测试与 A/B | W12 §三 "Terminal → UI 接线" 行把模块12 host + cherry host 列为 owner；`ClusterTreeTrigger.tsx:845/1174` 等消费面 |
| **人类 `[V]`** | 若映射改变用户可见语义 → 需显式裁决 | rules-0 §四-5 `[V]`；AGENTS §4.11 奠基性取舍 |

> 结论：**没有任何单一 owner 能单独改**；最小决策链 = INT owner 定范围 → 产品 owner 定语义 → UI owner 定实现 → 人类 `[V]`（若可见语义变化）。本叶只发起决策请求。

---

## 三、选项与影响面

### 选项 A：映射 `completed` → UI「完成」

**做法**（若批准）：`reason=completed` 产出可消费的完成事实（或专用 completion 通道），UI 在对应节点/详情显示「完成」而非"仍在运行/无终态"。

**需要动的东西（影响面）**：

1. **值域**：`TerminalFactState = 'cancelled' | 'failed'`（`terminalFacts.ts:17`）需扩展 `'completed'`（或新增独立字段/通道）→ 影响 `TerminalFact`、`ClusterTerminalFact`（`clusterTerminalFactsStore.ts:35`）、模块12 `TerminalFactLike.state`（`terminalViewFact.ts:45-52`）。
2. **文案**：`terminalFactText` 仅两分支（`terminalFacts.ts:356-362`），需第三分支；否则 completed 会显示成"执行失败"。
3. **UI 消费面（至少）**：
   - 树图例/节点状态：`ClusterTreeTrigger.tsx:845`、`:1174`（`useClusterTerminalFacts`）、`:1408-1426`（`stateOfChild` / `terminalRunId` 投影）
   - 活动判定：`useClusterActivity`（`ClusterTreeTrigger.tsx:846`）
   - 详情卡：`childDetailWithTerminal`（`ClusterTreeTrigger.tsx:1394-1414`）
   - 无活动判定：`:996-999`、`:1201-1204`
   - 导出/快照：`sessionRing`/导出消费 f39 facts 形态（W14 矩阵 `export` 证据）
4. **单调/覆盖语义**：`isTerminalFactActiveForRun` 的 `supersededAt` 语义是"终止事实"，completed 是成功终态；若并入同一 Map，需定义 completed 是否参与 supersede、是否可被新 run 覆盖、是否与 cancelled/failed 同优先级。
5. **双源冲突（最重要风险）**：现有「完成」已由 run 状态派生——`deriveNodeActivity`：`runState='succeeded' ⇒ 'completed'`（f39 spec §2.0.3；`state.ts` canonical）。把 completed 再映射成 terminal fact 会造成**两个源表达同一语义**（run 状态 vs fact），违反单一真相源；还可能出现"run 状态说 succeeded、fact 说 completed、block 状态说 WRITING"三源不一致 → UI 闪烁/仲裁复杂度。
6. **契约/版本**：`TerminalFact` 是 renderer 内部类型（非 `public/schema`），但 `ClusterTerminalFact` 形状跨模块12/cherry 消费；扩展值域需类型/导出面同步 + 契约投影测试（rules-3 单一真相源纪律）。
7. **风险登记**：误把 completed 当成 f39 终止事实 → 终止按钮/停止文案/活动判定被污染（f39 事实语义是"人类终止/执行失败"）；`data-terminate` 与 `completed` 混用可能导致"已完成"节点仍显示可终止或反之。

**证据需求（批准前必须齐）**：

- 产品语义裁定：`completed` 与 `runState=succeeded` 的唯一关系（是否等同；是否允许双源）。
- 消费者清单与行为矩阵：上述 6 处消费面在 `completed` 下的期望表现（含导出/归档）。
- A/B 或对照证据：不映射 vs 映射在真实 dev 的可见差异（通道 B；本叶不跑）。
- 回滚方案：值域扩展向后兼容（旧持久化 fact 无 completed 时行为不变）。
- GN-004 独立观察输入（非闸门）+ 人类 `[V]`。

**结论**：A = **高影响、语义增值有限**（因为「完成」已有 run 状态来源），且引入双源风险；实施成本与回归面显著大于收益。

---

### 选项 B：继续 withheld（当前默认）

**做法**：保持 `reason=completed → fact_withheld:reason:completed`；不产出 f39 fact；UI「完成」继续由既有 run 状态/block 状态派生。

**影响面**：

- 无需改代码；现有 fail-closed 行为与测试（G7）保持。
- 语义清晰：f39 fact 值域 = 终止（cancelled/failed），completed 不属于该域；不制造第二真相源。
- **残余**：若某会话的 run 状态/block 状态不可得（reload/stale/归档缺源），UI 可能缺少「完成」显示；但这是既有行为，不由本决策引入。
- V2 confirmed+verified+kernel 的 completed **仍被隐藏**（有意为之，不伪造）——与"V2 作为第二证据源"的目标存在张力：V2 已确认完成，但 UI 不消费。

**证据需求**：

- 明确 UI「完成」的现行来源与覆盖范围（run 状态派生是否在所有需要的场景可得）。
- 若存在"run 状态不可得但 V2 completed 可得"的实际场景 → 该场景才构成 B 的缺口证据（目前未观测，需通道 B/静态消费者审计）。

**结论**：B = **零风险、语义单一**；主要代价是放弃一个已确认的 V2 信号。

---

## 四、建议（非裁决）

**建议 B（继续 withheld）作为默认**，理由按强度排序：

1. 单一真相源：`completed` 已由 `deriveNodeActivity` 的 `runState='succeeded'` 表达（f39 spec §2.0.3）；再映射为 fact = 第二真相源。
2. f39 fact 的语义是"终止/失败"（`terminalFacts.ts:356-362`），不是"成功完成"；混入会污染终止 UI 与活动判定。
3. 影响面覆盖树/详情/活动/归档/导出 + 跨模块类型，收益（一个可能冗余的显示来源）不成比例。
4. 当前无证据表明"V2 completed 可得而既有完成来源不可得"；缺证据时不应扩语义（popper-sword Guardrail：无证据不立项）。

**触发复评的条件**（任一成立则重开 A）：
- 通道 B / 静态审计证明存在"UI 需要完成态、但 run 状态/block 状态不可得、而 V2 completed 可得"的真实场景；
- 产品 owner 明确要求「完成」以 V2 为权威源（并接受迁移既有派生源）。
- 若复评，优先考虑**独立 completion 通道**（不扩展 f39 终止事实值域），避免污染终止语义。

**无论选 A 还是 B，本叶都不实施**；A 的实施必须由 UI owner 按其四锚流程落地并重跑双通道。

---

## 五、决策请求（给 owner 的最小选择题）

> 请 INT owner 路由；产品/UI owner 与人类 `[V]` 按 §二 链裁决。

1. **范围**：本波次是否处理 completed 映射？
   - [ ] B：继续 withheld（默认，登记残余，不阻塞其它闭合）
   - [ ] A：纳入本波次，由 UI owner 实施（需先给 §三-A 证据包）
   - [ ] 推迟到下一波次（登记为已知残余 + 复评触发条件）
2. **若选 A，语义归属**：completed 事实是否为「完成」的**唯一权威源**，还是与 run 状态并存的**第二证据源**？（前者需迁移既有派生；后者需定义优先级与冲突仲裁）
3. **若选 A，通道**：扩展 `TerminalFactState` 值域，还是新增独立 completion 通道？（推荐后者，避免污染终止事实）
4. **是否需人类 `[V]`**：若改变用户可见语义 → 是（本叶判断：是）。

**回复落点建议**：本目录新增 `OWNER_DECISION_COMPLETED.md`（由 owner/主线程写；本叶不代写）或上层 INT 台账；本文件保持为"决策请求记录"。

---

## 六、未闭合与证据边界

1. 本文**不裁决**、不实施、不改 UI 语义；`completed_fact` 维持 `UNCLOSED(owner_decision)`。
2. 未观测"既有完成来源不可得"的真实场景 → A 的收益证据 **UNDECIDABLE**（未跑通道 B；不伪造）。
3. 消费者清单为静态枚举（file:line），未做行为矩阵/回归；A 的影响面为**下限估计**。
4. 未跑 live / 红先证 / GN-004；不得把本文当闭合证据。
5. 本叶 `task_id` 未见 → `当前不可判定`，由拉起方捕获。

---

## 七、复算（只读）

```powershell
# 1) completed 被 withheld 的现行策略
Select-String -Path modules\模块12_集群树可视化\src\domain\terminalViewFact.ts -Pattern 'completed|fact_withheld:reason'

# 2) f39 事实值域与文案只覆盖 cancelled/failed
Select-String -Path cherry-studio-v1.9\src\renderer\src\services\subagent\terminalFacts.ts -Pattern "TerminalFactState|terminalFactText"

# 3) 「完成」已有 run 状态派生源（f39 spec §2.0.3）
Select-String -Path .trae\specs\f39-unified-termination\spec.md -Pattern "deriveNodeActivity|runState='succeeded'|completed"

# 4) W14 矩阵登记
python -c "import json;d=json.load(open(r'test_reports/f701a/integration/int_w14_20261116/int_matrix_w14.json',encoding='utf-8'));print(d['rows_updated']['completed_fact'])"
```
