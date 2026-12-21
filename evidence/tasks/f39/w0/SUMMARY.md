# f39 W0 报告 · 契约草案 + 核设计 + 投影设计

> **结论**：W0 要求的 5 项产物**已落盘并通过本地验证**；**未实现产品代码；未写 `public/`/cherry/opencode/current-note/S5；未启 dev；未碰共享核/桥；未执行 git。**
> **状态**：**W0 交付完成 ≠ W0 通过 ≠ T1 通过；W1 未开始。**
> **GN-004 W0 审查**：**警示放行（P0=0 / P1=6 / P2=12）**；v15 回修已落纸（P1-1..P1-6 + P2-1..P2-12 尽量）。
> **W0 设计叶 actual id**：`ses_e5047a37cffeAEhVxIOunklRFw`（由拉起方捕获）。
> 日期：2026-11-06（设计叶执行）

---

## 〇、四锚与前置已读（路径 + 时间）

- `.trae/specs/f39-unified-termination/spec.md`（2026-11-06，全文）
- `.trae/specs/f39-unified-termination/topology.md`（2026-11-06，全文）
- `.trae/specs/f39-unified-termination/tasks.md`（2026-11-06，全文）
- `.trae/specs/f39-unified-termination/checklist.md`（2026-11-06，全文）
- `.trae/specs/f39-unified-termination/note.md`（2026-11-06，全文）
- `.trae/documents/20261105_模块0_run级生命周期与回合存在性.md`（全文）
- `.trae/documents/20261105_模块0_父会话idle与后代运行态调查.md`（全文）
- `.trae/documents/20261105_模块0_全局终止语义分析.md` §11/§12
- `public/schema/subagent/{subagent_cluster_actions,subagent_state,subagent_tree,root_terminal_record}.schema.json` + `CHANGELOG.md`
- `test_reports/f39/graph/**` + `.trae/specs/f39-unified-termination/ledger/authorization.md`

---

## 一、逐项完成情况

| # | W0 要求 | 状态 | 产物 |
|---|---|---|---|
| 1 | 契约草案（cluster_actions / root / state / tree + CHANGELOG 草案） | **已完成** | `.trae/specs/f39-unified-termination/w0/{subagent_cluster_actions,root_terminal_record,subagent_state,subagent_tree}.draft.schema.json` + `CONTRACT_DRAFT.md` + `CHANGELOG.draft.md` |
| 2 | 核设计（W0-K1） | **已完成** | `.trae/specs/f39-unified-termination/w0/W0-K1_kernel_design.md` |
| 3 | 投影设计（W0-C3） | **已完成** | `.trae/specs/f39-unified-termination/w0/W0-C3_projection_design.md` |
| 4 | 验证（meta + fixtures + 红先证 + root 38/38 + invariants + diff） | **已完成** | `test_reports/f39/w0/{validate_schemas.py,root2/**,check_invariants.py,diff_vs_public.py,fixtures/**,red_first/**}` |
| 5 | W0 报告 | **已完成** | 本文件 |

**未完成 / 阻塞（非 W0 可闭合）**：V1/V2/V3/V5 均未取得；s0601/Geass 未执行；无产品实现；W1 未开始。**无 W0 自身阻塞项。**

### 1.1 GN-004 W0 审查（P0=0 / P1=6 / P2=12）逐项回修

| 项 | 回修 | 证据 |
|---|---|---|
| **P1-1** target run 收录 | W0-K1 §2.2/§3.2：`SessionRunState.cancel` 的 `existing?.busy` 分支把 `sessionID` 合入 `cancelledSessionIds`；handler preBusy 兜底；新增 target running + abort 样本；`R-TARGET-MISSING` 红 | `W0-K1` §2.2/§3.2；`valid_human_with_target_and_cascade` / `valid_target_only_running`；semantic checker target membership |
| **P1-2** subtreeActivity id 空间 | W0-C3 §1：入参 cherry → `resolveGovernanceChildId` → 核 BFS → `M` 回转 cherry；unmapped 记 `R-SUBTREE-KERNEL-ONLY`；RunRef `idSpace='cherry'` + `kernelSessionId?` | `W0-C3` §1.1/§1.2 |
| **P1-3** blocked 补入 | W0-C3 §1.2 伪代码 merge `cherryRegistry.runs`（含 blocked/requested/settling）；no-op 前必须 merge；新增 blocked-only 样本判据 | `W0-C3` §1.2；T4/S10 红先证 |
| **P1-4** terminalFacts.ts 写面 | W0-C3 §4.2/§5 + `ledger/authorization.md` + `tasks.md §五` + `spec.md §5.6` 补列 `services/subagent/terminalFacts.ts`；消费者 = `useClusterTerminalFacts`/`useRunningDelegatedSessions`/`useSubagentRunning`/`SubagentBlock`/`subagentCallbacks` | `CONSUMER_PROJECTION_MATRIX.md`；authorization |
| **P1-5** interruptById truthiness | W0-K1 §4.1：`5314/5317/5347/6334/6378` 五点迁移 `(await ...).accepted`；`WithRetry` 同步；新增 `accepted=false` 红先证 | `W0-K1` §4.1；`check_abort_truthiness.py`（3/3） |
| **P1-6** 台账同步 | `tasks.md` W0 行 + W0-C1/C2/K1/C3（actual id `ses_e5047a37cffeAEhVxIOunklRFw`）；`checklist.md` CP0/CP1；`note.md` v15 + §①/②/③；`spec.md §十二` W0 审查记录 | 四锚台账 |
| **P2-1** requested/blocked + coerceNodeActivity | W0-C3 §2.2 映射表 + `coerceNodeActivity` 词表 | `W0-C3` §2.2 |
| **P2-2** guard cause 口径 | CONTRACT_DRAFT §2.6 cause 矩阵（顶层无 hung/cascade；AffectedRun/root 允许 hung；cascade 只后代） | `CONTRACT_DRAFT` §2.6 |
| **P2-3** target cause≠cascade | `check_semantic_invariants.py` 单规则校验 + 红先证 | `semantic_invariants.log` |
| **P2-4** root fixture id 空间 | root fixtures/root2/oneof 的 targetSessionId/targetRunId 改 cherry id；kernelOnly 仍 `ses_*` | `fixtures/root/**`、`root2/**` |
| **P2-5** waiting 文案 | `ledger/authorization.md`、note/spec 历史行加 v13/v14 校正：waiting_children = nodeActivity 值，不是 run 态 | authorization/note/spec |
| **P2-6** terminalFacts 7 点 | W0-C3 §4.2 改语义角色表（非行号依赖）+ 消费者补全 | `W0-C3` §4.2 |
| **P2-7** 单规则红先证 | `validate_schemas.py` 3a/3b/3d 改单值/单枚举变异；3c 标注 compound guard（enum + actor allOf） | `red_first/RED_expected.log` |
| **P2-8** 消费方投影测试 | 新增 `CONSUMER_PROJECTION_MATRIX.md`（TS/ajv/zod；W0 不执行，落位后 AUTH-TEST） | `CONSUMER_PROJECTION_MATRIX.md` |
| **P2-9** run id 冻结 | W0-K1 §6.1 表：`runIdSource=cherry_fallback`、`kernelRunIdField=null`、回退串、startedAt/seq 源 | `W0-K1` §6.1 |
| **P2-10** unknown/grace + K=∅ | CONTRACT_DRAFT §2.3.2 + W0-C3 §1.2：不产 record/frame、不伪造 already_terminal、`R-ACTIVITY-UNKNOWN-NO-K` | `CONTRACT_DRAFT` §2.3.2 |
| **P2-11** runSeq 源 | W0-K1 §6.1：`EurekaAgentService.ts` per-session `runSeqBySession`；seed/store；`R-SEQ-RESTART` 残余 | `W0-K1` §6.1 |
| **P2-12** abortK/BFS/source | W0-K1 §4.2（normal/stopping/unknown/早退/多次尝试合并）+ W0-C3 §1.2（BFS deadline/source 分支） | `W0-K1` §4.2；`W0-C3` §1.2 |

---

## 二、验证命令与结果

### 2.1 Schema 草案验证（34 checks，含 4 个红先证）

```powershell
python test_reports/f39/w0/validate_schemas.py
```

结果（`validate_schemas.json`）：

```text
TOTAL 34 | FAILED 0 | ALL_OK=True
```

覆盖：
- 4 个 Draft-07 meta 自校验；
- 26 个 fixture：cluster 10（4 合法 / 6 非法）、root 10（3 合法 / 7 非法）、state 4（1 合法 / 3 非法）、tree 2（1 合法 / 1 非法）；
- 4 个红先证变异（反事实：移除/放宽规则后，原非法 fixture 必须翻为合法）：
  - RED cascade⇒cancelled 规则移除 → `invalid_run_cascade_failed` becomes valid（flipped=true）；
  - RED non-empty-affected 规则移除 → `invalid_all_empty` becomes valid（flipped=true）；
  - RED root cause enum 加 cascade → `invalid_cause_cascade` becomes valid（flipped=true；**该语义规则由 RootTerminalCause enum + actor=guard cause enum 两道 guard 共同防守，红先证同时禁用两道，标注 compound guard**）；
  - RED waiting_children 进入 run states → `invalid_waiting_in_states` becomes valid（flipped=true）。

> P2-7：3a（单 const）、3b（单 minItems）、3d（单 enum）为单规则最小变异；3c 为同一语义规则的双 schema guard，已显式标注。

> 红先证两跑记录：`red_first/GREEN.log`（正向全绿）与 `red_first/RED_expected.log`（反事实翻转）。**判据非恒真。**

### 2.2 root 2.0.0 契约复验（38/38）

```powershell
python test_reports/f39/w0/root2/reverify_root2_draft.py
```

结果（`root2/contract_reverify.json` / `root2/contract_reverify.log`）：

```text
TOTAL 38 | FAILED 0 | ALL_OK=True
```

覆盖 38 项：JSON parse×2 + meta×2 + 版本×2 = 6；root 基础形状（actor/state/cause/parent/scope）×5；root run 字段（targetRunId/targetTurnId/targetTurnSource/affectedRuns/kernelOnly/cascade）×6；RunAffect/AffectedRun + evidence×4；cluster run 扩展×9；正载荷×3；负载荷×5。

补充 oneOf 判别（`root2/check_oneof.py`，4/4 PASS）：`ClusterTerminateResult.record` = root record valid / child record valid / omitted valid / `{}` invalid。

> **口径**：这是 **root 2.0.0-draft** 的自检 38/38，**不是** Geass 落位后的 root 2.0.0 官方 38/38；后者仍需 V1 + s0601 + AUTH-TEST 同窗口。

### 2.3 不漂移不变量（4/4）

```powershell
python test_reports/f39/w0/check_invariants.py
```

结果（`invariants.json`）：

```text
TOTAL 4 | FAILED 0 | ALL_OK=True
```

覆盖：state 转移 `from/to/failureKind/evidence` 与 public 逐条一致（12/12）；`states/baseStates/terminalStates/failureKinds` 一致；`derivedProjections` expr/states 一致（`isRunning` 不含 waiting_children）；`subagent_tree` 去文档键后结构完全一致（无 occurrence / id-key 变化）。

### 2.4 Activity 设计 oracle（11/11）

```powershell
python test_reports/f39/w0/check_activity_oracle.py
```

结果（`activity_oracle.json`）：

```text
TOTAL 11 | FAILED 0 | ALL_OK=True
```

覆盖：blocked-only ⇒ active（source mixed/cherry）；all-silent ⇒ inactive/no record；status failure/deadline ⇒ activityUnknown；spawn grace ⇒ active；unmapped kernel child ⇒ `kernelOnlyAudit` 且不计入 cherry 数组但计入 active；kernel busy + cherry blocked ⇒ mixed；`activityUnknown`/grace + K=∅ ⇒ 无 record；红先证（禁用 blocked merge ⇒ blocked-only inactive）。

### 2.5 P1-5 truthiness oracle（3/3）

```powershell
python test_reports/f39/w0/check_abort_truthiness.py
```

结果（`abort_truthiness.json`）：

```text
TOTAL 3 | FAILED 0 | ALL_OK=True
```

覆盖：旧 `if (await ...)` 在 `accepted=false` 时仍为真（RED，bug 复现）；`.accepted` 正确拒绝 `accepted=false`、接受 `accepted=true`（GREEN）。

### 2.6 运行期语义不变量（20/20，含单规则红先证）

```powershell
python test_reports/f39/w0/check_semantic_invariants.py
```

结果（`semantic_invariants.json`）：

```text
TOTAL 20 | FAILED 0 | ALL_OK=True
```

覆盖：targetRunId ∈ affectedRuns；target cause≠cascade；affected 投影；cascade 覆盖；root affected 排除 target、root targetRunId 不入 affectedRuns；6 条单规则红先证（禁用单条规则后非法 fixture 翻为通过）。

### 2.7 草案 vs public diff

```powershell
python test_reports/f39/w0/diff_vs_public.py
```

结果（`diff_vs_public.json`）：

| 契约 | 总结构变化 | doc-only | semantic |
|---|---|---|---|
| `subagent_cluster_actions` | 46 | 31 | **15** |
| `root_terminal_record` | 31 | 10 | **21** |
| `subagent_state` | 34 | 29 | **5** |
| `subagent_tree` | 14 | 14 | **0** |

> `subagent_tree` semantic = 0：结构零改动，符合“保持 1.0.0、不引 occurrence 节点”。

### 2.8 graph 独立集复核（W0 批次 P0）

```powershell
python test_reports/f39/graph/check_independent_set.py --set WP1,WP2
```

结果（`graph_P0_recheck.log`）：

```text
BATCH custom: ['WP1', 'WP2']
CONFLICT_EDGES: 0
RESULT: PASS
```

---

## 三、关键设计结论（W0 冻结）

### 3.1 契约

- **cluster_actions 2.0.0-draft（主推 MAJOR，备选 1.3.0）**：
  - `TerminalRecord` 增 `targetRunId?` / `targetTurnId` / `targetTurnSource` / `affectedRuns[]` / `kernelOnlySessionIds[]` / `cascade[]`；
  - `RunAffectState={cancelled,failed}`、`RunAffectCause={human_terminated,arbitrated,hung,timeout,cascade}`；
  - `AffectedRun allOf`：cascade⇒cancelled；human_terminated⇒cancelled；arbitrated/hung/timeout⇒failed；
  - `affected[]` = session 投影，target 仅在自身有 run 时进入；`affectedRuns[]` 为 run 级权威；
  - `affectedRuns minItems` = 至少 1，除非全 kernel-only（`affectedRuns=[]` + `kernelOnlySessionIds` 非空）；
  - `scope=node` 仅 legacy 兼容，产品退役；
  - 共享 `TerminalCause` 不增 cascade/hung；`KernelAbortResponse` 冻结 `affectedSessionIds`。
- **root 2.0.0-draft（主推 MAJOR，备选 1.1.0）**：`actor=guard|human`、`state=cancelled|failed`、`RootTerminalCause` 含 `human_terminated`/`hung` 不含 `cascade`；allOf actor→state/cause；root 例外（affectedRuns 不含根 run，根 run 由 targetRunId 承载）。
- **state 1.2.0-draft（MINOR）**：run incarnation + 可选 `nodeActivity` 只读投影；`states` 仍 9；waiting_children 不进 run 状态机；`isRunning` 不变；`coerceLegacyState` 不变 + 独立 `coerceNodeActivity`。
- **tree 1.0.0（不变）**：节点 id = session；usageInstances reuse；无 occurrence 节点。

### 3.2 核（W0-K1）

- `abort` 返回 `{success, affectedSessionIds, accepted?, targetSessionId?, confirmedAt?}`；产品链只用 abort/interrupt，terminate 仅探针。**target 有运行 run 且被取消 ⇒ 必在 affectedSessionIds**（`existing?.busy` 分支 + preBusy 兜底）。
- `cancelBackgroundJobs` 注入 `listChildSessionIds(sessionID)`；**session parent 树闭包**递归（不是 job metadata 图）；中间 job completed 仍能找到孙；返回 `CancelBackgroundJobsResult{cancelledJobIds,cancelledSessionIds,unresolvedSessionIds}`；只保留 `ses_*`。
- `interruptKernelSessionById` 返回对象后，五点 truthiness（5314/5317/5347/6334/6378）全部迁移 `.accepted`；`WithRetry` 同步。
- 传输链：核→U0 adapter（返回对象，非 None）→bridge 透传 JSON（`data` unwrap）→cherry `interruptKernelSession`/`ById` 返回对象→`terminateClusterNode` 用 `abortK`；`stopGovernanceChild` 返回 `ChildLifecycleStatus & { abortK?: KTarget }`；governance-child 腿 `_handle_child_interrupt` 合并 K。
- runId 冻结：核 id 优先；回退 `run:<sessionId>:<startedAtMs>:<seq>`；seq = cherry per-session 单调计数器；不可得记 `R-RUN-UNMAPPED`。

### 3.3 投影（W0-C3）

- `subtreeActivity` = cherry 聚合（`/status` + `/children` BFS）；入参/输出 cherry id；起始 `resolveGovernanceChildId`，BFS 核 id，`M` 回转 cherry；unmapped 记 `R-SUBTREE-KERNEL-ONLY`；API `{sessionId,active,runningRuns,runningSessionIds,activityUnknown,source,observedAt,spawnGraceUntil?,kernelRootSessionId?}`；unknown fail-closed；spawn 宽限 180s；BFS deadline 5s。
- **blocked/requested/settling 由 cherry registry merge**；no-op 前必须 merge；blocked-only ⇒ active。
- `deriveNodeActivity(runState,subtree)`：requested/spawning/running/settling/blocked ⇒ running；run 终态 + 子树活跃/unknown ⇒ waiting_children；否则 completed/terminal/idle/unknown。`coerceNodeActivity` 只出 NodeActivity 6 值。
- `data-state` 保留 run 9 态；新增 `data-node-activity`。`isRunning` 不含 waiting。
- `activityUnknown`/grace 且 `K=∅` ⇒ 无 record/frame，`R-ACTIVITY-UNKNOWN-NO-K`（不伪造 already_terminal）。
- usageInstances reuse 跨回合；terminalFacts = sessionId 键 + runId/runStartedAt 门；7 点消费审计；run 级 record store（(sessionId,runId) 主键，append-only，256 retention）。

---

## 四、残留 / 待其他门

| 门 | 内容 | W0 状态 |
|---|---|---|
| **V1 契约冻结** | cluster/root 条件式版本 + state/tree + 消费者审计；s0601 + Geass + 人类 | 未取得；草案已备 |
| **V2 核授权** | `opencode/**` abort K + parent-tree 递归 + SDK generate | 未取得；设计已冻结 |
| **V3 guard 落地** | f34 owner ack + JOINT-F34 + T3-5/C-f34-3 四覆盖重算 + root guard/human | 未取得 |
| **V5 UI 冻结面** | f27 F3/V10.3 + run/turn + nodeActivity + usage 实例 + 无 occurrence | 未取得 |
| AUTH-CH/AUTH-UI/AUTH-TEST | cherry/module12/测试区段令牌 | 未取得 |
| §4.2.1 补列 | 主线程逐条列名 | 未做（主线程 M1） |
| f27/f34 四锚 ERRATA | f27 F3/V10.3/run-turn；f34 N7/N6/N13/C-f34-3/JOINT | 未做（owner） |
| f14/F19 owner ack | deriveNodeActivity/coerceNodeActivity 不改既有状态机 | 未取得 |
| G2 closeout | current-note 七字段 | 未做（主线程） |

---

> **门状态口径**：V1/V2 可提交评审，但**暂不能冻结/开工**；**W1 不可开始**。W0 设计叶只交证据，不代 GN-004/人类签收。

## 五、已知边界（诚实声明）

- JSON Schema 不能表达全部运行期不变量：`targetRunId ∈ affectedRuns[]`（非 root）、`target cause≠cascade`、`affected = unique(affectedRuns.sessionId)`、`cascade` 恰好覆盖 `affectedRuns \ {targetRun}`、`evidence` 至少 2 个不同 source、`kernelOnly` 与 `affected` 的 id 空间分离。W0 已用 `check_semantic_invariants.py`（20/20，含单规则红先证）覆盖前四项；其余仍留给 T4 契约测试与运行期断言。
- 本 W0 的 **root 38/38** 是草案自检，不等于 Geass 落位后的官方 38/38；后者仍需 V1 + s0601 + AUTH-TEST 同窗口。
- `subagent_state` 的 `coerceLegacyState` / `coerceNodeActivity` / `deriveNodeActivity` 是**实现行为**，W0 只冻结形状与文档口径；未写代码、未跑实现测试。

## 六、边界合规声明

- **只写**：`.trae/specs/f39-unified-termination/w0/**`、`test_reports/f39/w0/**`、`.trae/documents/20261106_模块0_f39W0契约核设计草案.md`。
- **未改**：四锚正文、`public/**`、`cherry-studio-v1.9/**`、`opencode/**`、`current-note.md`、S5；未 git；未启 dev；未碰共享核/桥。
- **不自宣**：T1/W0 通过、W1 开始、任何 [V] 已取得、任何 T 判据绿。

---

## 七、下一步建议（不执行）

1. 将本目录 + 证据提交 **GN-004 T1 复审**（W0 产物作为审查输入），并呈 **V1** 契约评审。
2. 主线程处理 **§4.2.1 补列**、f27/f34 四锚 ERRATA、f14/F19 owner ack、G2（W7 前）。
3. V1 通过后再交 **Geass/s0601** 落位；V2 通过后再进 **W1 核实现**。
4. **W1 不得在本 W0 报告中自行开启**；须由主线程按 topology 批次派发。
