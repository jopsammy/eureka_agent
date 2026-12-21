# P1 / P7 归因复核（f24 GB1 · L1-g · 2026-11-18）

> 角色：f24 GB1 · L1-g p2–p5 @2048 执行叶。
> 性质：**只读归因复核，不修测试、不修产品、不重跑 p1/p7**。
> 判据边界：候选分类 = `D-T2`（器械/夹具缺陷）/ `D-T5`（stale 断言/契约漂移）/ `产品红`。
> **默认不判产品红**；本文所有结论均为候选 + 证据，不宣称 GB1 / CP-* / B2 / 136 点闭合。

## 一、p1：`AgentChat.test.tsx` 场景4 `interruptGovernanceChild` expected 1 got 0

### 1.1 事实

- 证据：`evidence/L1-g-p1_l1g/L1-g-p1/`（1536 批，wall 240.6s，child RSS 1405.5MB，20/20 文件已跑）。
- `L1-g-12` = `src/renderer/src/pages/agents/__tests__/AgentChat.test.tsx`，32 tests / **1 failed**（其余 31 绿）。
- 失败断言：`expect(mocks.interruptGovernanceChild).toHaveBeenCalledTimes(1)` →
  `expected 1 got 0`（同断言还要求 `toHaveBeenCalledWith('child-1','session-a')`）。
- stderr：`[f27] agentSessionStream cluster actions unavailable（preload 未加载或版本过旧）`。

### 1.2 证据链（文件:行）

1. 产品停止路径已改走 **M13 集群终止动作**：
   - `cherry-studio-v1.9/src/renderer/src/pages/agents/AgentChat.tsx:966-984`
     —— 子会话视图内 `stop` = `void terminateNode(subagentView.childSessionId, 'subtree')`；
     注释明确 `f39 W7-3 / spec S4：非根 stop 必须产 TerminalRecord(scope=subtree)`。
   - `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTreeActions.ts:190-198`
     —— `ClusterTreeActions` 冻结导出面**只有** `terminateNode`。
   - 同文件 `:213-219` —— `resolveStreamApi()` 要求 `window.api.agentSessionStream.clusterTerminateNode`
     为 function，否则抛 `[f27] agentSessionStream cluster actions unavailable（preload 未加载或版本过旧）`（即 p1 stderr 来源，**非静默降级**）。
   - `cherry-studio-v1.9/src/preload/index.ts:879` —— 真实 preload **确有** `clusterTerminateNode`。
2. 测试仍断言旧路径：
   - `cherry-studio-v1.9/src/renderer/src/pages/agents/__tests__/AgentChat.test.tsx:384-390`
     —— mock 的 `streamApi` 只给 `subscribe/onChunk/getGovernanceChildStatus/interruptGovernanceChild`，
     **缺 `clusterTerminateNode`**。
   - 同文件 `:583-596` —— 场景4 仍断言 `interruptGovernanceChild` 恰 1 次。
3. 旧路径并未消失，只是职责收窄：
   - `cherry-studio-v1.9/src/preload/index.ts:798` —— `interruptGovernanceChild` 仍存在。
   - `cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionInputbar.tsx:423-427`
     —— **停止全停（stop-all）**仍走 `interruptGovernanceChild`；场景4 测的是**视图内停止**，已不走该通道。

### 1.3 候选结论

| 候选 | 判定 | 说明 |
|---|---|---|
| **D-T5（stale 断言）** | **主候选** | 产品按 f39 W7-3 有意把「视图内停止」切到 `terminateNode`（M13 原子终止），测试仍按旧 `interruptGovernanceChild` 断言 → 断言与现产品路径脱节 |
| D-T2（夹具缺口） | 并存、次候选 | 测试 mock 缺 `clusterTerminateNode`，导致新路径在测试宿主直接抛错、无法被观测（`interruptGovernanceChild=0` 是必然结果） |
| 产品红 | **不成立（默认不判）** | 无硬证据。真实 preload 提供 `clusterTerminateNode`；抛错是显式 fail-loud 设计；旧 `interruptGovernanceChild` 仅用于 stop-all |

**owner / 最小下一步**：f39 停止语义批 / D1B 测试同步面——把 AgentChat.test.tsx 场景4 的 mock 补 `clusterTerminateNode`，
断言改为 `clusterTerminateNode('child-1','subtree','session-a', ...)`（或 `terminateNode` 行为断言）；**不在本叶写面**。

---

## 二、p7-1：`Fva2B3UnknownRunningEdge.test.ts`（FV-2a / FV-2b）

### 2.1 事实与证据

- 证据：`evidence/L1-g-p7_l1g/L1-g-p7/`（1536 批，15/15 文件，wall 117.4s）。
- `L1-g-126` = `src/renderer/src/services/subagent/__tests__/Fva2B3UnknownRunningEdge.test.ts`，2 tests / 2 failed：
  - `FV-2a`：`isLegalTransition('unknown','running')` 期望 `true`，实得 `false`
    （`.../Fva2B3UnknownRunningEdge.test.ts:35`）。
  - `FV-2b`：`ingestMadokaStatus(running)` 自 `unknown` 为 `driveTo` 静默 return。
- 既有登记：`test_reports/f24gb/channelA/static/final/known_diffs_final.md:12-15`
  —— 明确记为 **intentional-red**：契约 1.2.0 仍无 `unknown→running` 边，
  `isLegalTransition=false` 是**正确的红证据**；owner = 模块4 / 模块0（s0601 契约变更）。
- `run_static_shards.py:352` 亦登记 `1 intentional red = Fva2B3UnknownRunningEdge.test.ts (FV-2a/FV-2b)`。

### 2.2 候选结论

**已知 intentional red（契约未批准前必须保持红）**，**不是产品新红、也不是 stale 断言**。
owner = 模块4 / 模块0（s0601 契约变更）；本叶不修、不重跑。

---

## 三、p7-2：`R3GovernanceGroup.r3.test.ts` 字段形状 7≠6

### 3.1 事实

- 失败断言：`expect(g1a).toEqual({...6 fields})` 实收多一个 `"entry": "nested"` → `7 fields`。
- 证据：`evidence/L1-g-p7_l1g/L1-g-p7/stdout.log`（失败详单）；
  `cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/R3GovernanceGroup.r3.test.ts:196-205`（期望 6 字段）。

### 3.2 证据链（文件:行）

1. **权威实现已含 `entry`**：
   - `modules/模块12_集群树可视化/src/domain/governanceGroup.ts:65` —— `GovernanceEntry = 'governance'|'task'|'nested'`；
   - 同文件 `:67-78` —— `GovernanceMemberVM` 显式含 `entry` 字段；
   - 同文件 `:144-159` —— 成员构造处派生 `entry`，注释：`entry 只是「为什么它在 dock 里」的说明属性；族判定仍只认 governance_type`。
   - 消费方：`modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:117,124`（`data-gov-entry` + 文本展示）。
2. **变量来源有变更留痕**：
   - `.trae/documents/20261116_模块0_GN004语义切薄与UI族判定_逐条呈裁.md:97-98`
     —— U3 新增 `GovernanceEntry` 与 `entry`；U4 dock 展示 `entry`。
   - 同文档 `:142` —— 记录 module12 `R3GovernanceGroup.r3.test.ts` 在该批 **PASS**，
     证据目录 `test_reports/f40_test_adapter/runs/gn004_cut_m12_entry_r3`（实测 summary：PASS 1/1，exit 0）。
3. **module12 侧同名测试已同步、cherry 侧镜像未同步**：
   - `modules/模块12_集群树可视化/src/__tests__/R3GovernanceGroup.r3.test.ts:196-206`
     —— 期望对象**已含** `entry: 'nested'`。
   - `cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/R3GovernanceGroup.r3.test.ts:196-205`
     —— 期望对象**缺** `entry`（即本次红）。
   - 两文件 md5：`5a1c05d839b8db02026821fef30a17be`（module12，已更新）vs
     `ac4d49a0bca175c64a6f69d01d4c3723`（cherry，stale）。
   - cherry 侧实现只是迁移 shim：`cherry-studio-v1.9/src/renderer/src/services/subagent/governanceGroup.ts:1-9`
     （`export * from modules/模块12.../governanceGroup`）。

### 3.3 候选结论

**D-T5（stale 断言）**：实现与权威测试已同步（module12），cherry 镜像测试未同步 → 期望对象缺 `entry`。
**不是产品红**。owner = module12 R1 迁移 shim / cherry 测试镜像同步面；
最小下一步 = 以 module12 版为准同步 cherry 镜像（补 `entry: 'nested'`），本叶不写。

---

## 四、附：本批 2048 新暴露的红（未定性，明确不判产品红）

> 这些文件在 1536 批未跑到（p2 只到 13/20；p3 0/20），本批首次执行后暴露；**不在本次 p1/p7 归因委托范围内**，
> 仅原样登记，避免被误读为产品红。

| file | 片 | 事实 | 候选（未定性） |
|---|---|---|---|
| `ClusterTreeStateIntegration.r1.test.tsx`（L1-g-39） | p2 | 3 tests 红：`AssertionError: expected null not to be null`（DOM 选择器未命中） | D-T2 选择器/夹具 或 D-T5 stale DOM 断言 |
| `ClusterTreeTrigger.r9intent.test.tsx`（L1-g-41） | p3 | 2 tests 红；日志含 `Failed to initialize notes path on startup: [TypeError: window.api.getAppInfo is not a function]` | D-T2 测试宿主 preload/mock 缺 `getAppInfo` |
| `ClusterTreeTrigger.test.tsx`（L1-g-43） | p3 | 1 test 红；同类 `window.api.getAppInfo is not a function` + `HistoryUnavailableError: ipc-error` | D-T2 宿主 mock 缺口 |
| `ClusterUsageReuse.r9e2e.test.tsx`（L1-g-47） | p3 | 1 test 红；同类 `window.api.getAppInfo is not a function` | D-T2 宿主 mock 缺口 |

**注意**：`window.api.getAppInfo` 缺失属测试宿主 preload 面缺口，与 p1 的 cluster actions 缺失同类（D-T2 族）；
在未逐条复核前，**不得**把这些红写成产品缺陷。

---

## 五、结论边界

1. 本文件只做归因复核；未修改任何测试 / 产品源码（`cherry-studio-v1.9/**`、`modules/**` 全程只读）。
2. p1 = D-T5 主候选（D-T2 并存）；p7-Fva = 已知 intentional red；p7-R3 = D-T5（cherry 镜像 stale）。
3. **未判任何产品红**；上述 D-T 候选的责任在对应支线，修复后需重跑相应片复证。
4. **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 点闭合。
