# R1-4 状态集成 / VM（W1-β / G1 组 · 集成证据）

> 叶范围：`clusterTree.ts`（未改）/ `ClusterTreeTrigger.tsx`（单点接线）/ 新集成测试
> `ClusterTreeStateIntegration.r1.test.tsx`。**不宣称 W1-β / G1 组闭合**（组级收口见
> `test_reports/f27/r1/G1_REPORT.md`）。未启 dev / 核 / 桥，未跑 MDLT/CDP 真机。

## 1. 目标与组级契约

| 组级契约 | R1-4 落点 | 机判 |
|---|---|---|
| 真 registry + `useDelegatedSessions` + `buildClusterTree` + Panel/Trigger 接线 | 集成测试经 **真** `createSubagentCallbacks` → **真** `subagentStateRegistry` → **真** `buildClusterTree` → **真** `ClusterTreePanel`（`ClusterTreeEntry` 默认导出） | A7-01/03/05/CTRL |
| 出生窗口（0.5s）内不得 completed | start 后 5×100ms 采样，逐拍断言 `data-cluster-bucket !== 'completed'` | A7-01 |
| 未知/缺席节点 ⇒ `unknown` 桶而非 completed（且不得伪 requested） | `ClusterTreeTrigger.tsx:238`：`has(id) ? projectSubagentState(id).state : 'unknown'` | A7-02（先红后绿） |
| 不新增第二状态源 | 状态仍只读 `subagentStateRegistry`；`has()` 是纯存在性查询；`clusterTree.ts` 未改 | A7-05 + typecheck |

## 2. 改动

### 2.1 `ClusterTreeTrigger.tsx`（唯一生产改动）

- `:238`（`ClusterTreePanelHost` 的 `buildClusterTree` 输入）：
  - 改前：`stateOf: (id) => projectSubagentState(id).state`
  - 改后：`stateOf: (id) => (subagentStateRegistry.has(id) ? projectSubagentState(id).state : 'unknown')`
  - 理由：`projectSubagentState` 对**缺席**（冷启动 / DB-only 行尚未 ingest、registry 无记录）
    返回默认 `requested` ⇒ 落 `requested` 桶（伪「已请求/活跃」）。组级契约要求缺席 fail-closed
    为 `unknown`；`has()` 是 registry 纯查询，不引入第二状态源。
- 导入补 `subagentStateRegistry`（同模块既有导出）；无其他逻辑改动。

### 2.2 `clusterTree.ts`

- **零改动**（`readState` 已把 `'unknown'`/缺失归一为 `unknown`，桶函数 `bucketOfState` 已把
  `unknown` 映射 `unknown` 桶；无需为 R1-4 增改）。

### 2.3 新增集成测试

`src/renderer/src/pages/agents/components/__tests__/ClusterTreeStateIntegration.r1.test.tsx`
（G1 lead 预登记于 `vitest.config.ts` renderer-browser include）。

| 用例 | 判据 |
|---|---|
| `R1-4-A7-02` | c1/c2 均无 registry 记录 ⇒ 两节点 `data-cluster-bucket="unknown"`（不得 completed） |
| `R1-4-A7-01` | 真 `subagent-start` 后 0.5s（5×100ms）逐拍 bucket ≠ completed；registry 不 succeeded |
| `R1-4-A7-03` | finish 缺省 status ⇒ bucket `unknown`（无证据不得 completed） |
| `R1-4-CTRL-01` | 显式 `status='completed'` ⇒ bucket `completed`（非恒真对照：completed 可观测） |
| `R1-4-A7-04` | `it.fails` 反事实：出生即断言 completed 必失败（区分力） |
| `R1-4-A7-05` | finish 后 Panel 由非 completed 重算 `unknown`（订阅驱动；registry 唯一源） |

器械自检（每案）：面板 `[data-cluster-panel="true"]` 命中；`[data-cluster-node]` ≥ 2；
`registry.has(c1/c2)` 与预期一致；`[data-cluster-node="child-r1-c1"]` 精确命中。

## 3. 先红先证（两跑）

- **RED（改前 `stateOf`）**：`python test_reports/f27/r1/integration/red_absent_prechange.py`
  （临时回填旧一行 → 跑 → finally 恢复）。
  - 日志：`integration/logs/red_a7_absent_prechange.log`
  - exit **1** / `1 failed | 5 passed (6)` / vitest Duration **6.41s**
  - 失败形态：`AssertionError: expected 'requested' to be 'unknown'`（`R1-4-A7-02`）
  - 即：改前缺席落 `requested`，判据有区分力（非恒真）。
- **GREEN（改后）**：`python .../run_vitest.py green_a7_integration_after_typefix renderer-browser <file>`
  - 日志：`integration/logs/green_a7_integration_after_typefix.log`
  - exit **0** / `6 passed (6)` / runner 墙钟 **7.67s** / vitest Duration **5.77s**

## 4. 组件/集成复跑（合并批，均 renderer-browser）

命令：`python test_reports/f27/r1/integration/run_vitest.py final_batch_f27 renderer-browser <7 files>`

| 文件 | 结果 |
|---|---|
| `ClusterTreePanel.f27b1.test.tsx` | ✅ |
| `ClusterTreeTrigger.test.tsx` | ✅ |
| `ClusterTreeActions.f27f.test.tsx` | ✅ |
| `ClusterTreePanelF6.f27f6.test.tsx` | ✅ |
| `ClusterTreeViewport.f27e.test.tsx` | ✅ |
| `ClusterTreeArbitration.f27b6.test.tsx` | ✅ |
| `ClusterTreeStateIntegration.r1.test.tsx` | ✅ |

- exit **0** / **7 files passed** / **48 tests passed** / runner 墙钟 **9.38s** /
  vitest Duration **7.37s** / 日志 `integration/logs/final_batch_f27.log`
- `typecheck:web` exit **0**（`integration/logs/final_typecheck_web.log`）；`typecheck:node` exit **0**
  （`integration/logs/final_typecheck_node.log`）。

## 5. 未闭合 / 当前不可判定

1. **不跑通道 B（MDLT）**：真实 dev 下 0.5s 出生窗、busy/idle 帧序、reload 冷启动未实机取证
   （按 R1 计划归 R5）。
2. **块层 vs registry**：R1-2 的 restored 早退只消费 registry，不回写块层状态；R1-4 集成只断言
   registry→树投影（组级判据），块层一致性仍为残余（不冒充已闭合）。
3. `ClusterTreeIso` 的 V10.3 视觉语法（R4）未涉及；本测试只断言 `data-cluster-bucket` 结构锚。

## 6. 回退点

- 改前快照：`test_reports/f27/r1/snapshots/pre/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx`
- 新增测试/运行器：`integration/**`（删除即回退）。
- 工作区无 commit（V=0），不冒充 git 回退。
