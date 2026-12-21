# F701-a-IS · IS-P1 产品码写面登记（本轮生效）

> **授权来源**：人类 V4=A（经 PL 转达）+ 「IS-CP1b 可进入 IS-P1 准备；产品码写面先登记」。
> **生效范围**：**仅 domain 层**（`src/domain/*`）+ 测试文件 + `test_reports/f701a/is/**` + 第二落点 append。
> **未生效**：`src/view/*`、`src/index*`、cherry、`public/`、`.anchors`、`current-note.md`、主锚。

## 1. 逐文件登记

| # | 文件 | 动作 | 本轮是否实际使用 | 边界 |
|---|---|---|---|---|
| 1 | `modules/模块12_集群树可视化/src/domain/isObjectModel.ts` | **新建** | ✅ 使用 | 12 键 + 身份/桶/写主表/提交矩阵；纯函数；不改既有导出 |
| 2 | `modules/模块12_集群树可视化/src/domain/isDelta.ts` | **新建** | ✅ 使用 | 归一/分类/脏集合/批处理/预算/R1–R10 断言钩子；不碰视图 |
| 3 | `modules/模块12_集群树可视化/src/domain/structureState.ts` | 仅追加 | ❌ 未使用 | 若需追加版本键/复用辅助，只 append、不改既有导出语义 |
| 4 | `modules/模块12_集群树可视化/src/domain/clusterTree.ts` | 仅 add-only | ❌ 未使用 | 版本字段/构建钩子；不改 C1 冻结四字段语义 |
| 5 | `modules/模块12_集群树可视化/src/__tests__/isObjectModel.test.ts` | 改写（测试） | ✅ 使用 | 产品实现 + 反事实变体两跑制 |
| 6 | `modules/模块12_集群树可视化/src/__tests__/isDelta.test.ts` | 改写（测试） | ✅ 使用 | 归一/分类/批处理/预算 |
| 7 | `modules/模块12_集群树可视化/src/__tests__/isDiff.test.ts` | **新建**（测试） | ✅ 使用 | R1–R10；非终止复跑；缺观测不得静默通过 |
| 8 | `modules/模块12_集群树可视化/src/__tests__/isNodeEdge.test.ts` | 未改 | ❌ | P0 桩保留（视图层未授权） |
| 9 | `modules/模块12_集群树可视化/src/__tests__/isLabelCamera.test.ts` | 未改 | ❌ | 同上 |
| 10 | `modules/模块12_集群树可视化/src/__tests__/isTerminalFirst.test.ts` | 未改 | ❌ | 同上 |
| 11 | `test_reports/f701a/is/**` | 追加 | ✅ 使用 | V4 记录/CP1b/审阅/R1–R10 证据/F40 证据 |
| 12 | `.eureka/specs/F701-a/subs/F701-a-IS/{tasks,checklist}.md` | append | ✅ 使用 | 第二落点；s0401 = ALLOWED（append-only，白名单） |

## 2. 明确未写（自检）

| 路径 | 是否写入 |
|---|---|
| `modules/模块12_集群树可视化/src/view/**` | **否** |
| `modules/模块12_集群树可视化/src/index.ts` / `src/view/index.ts` | **否** |
| `cherry-studio-v1.9/**` | **否** |
| `public/**` | **否**（治理不可达） |
| `.eureka/.anchors/**` | **否** |
| `current-note.md` / 主四锚（`.eureka/.anchors/specs/F701-a/**`） | **否** |

## 3. 回退

- 删除/还原：`isObjectModel.ts`、`isDelta.ts`（新文件）→ 回到 P0 桩状态（桩仍可独立运行）。
- 测试：`isObjectModel.test.ts` / `isDelta.test.ts` 可回到 `runs/20261115_is_p0_stub_r3` 对应的改前版本（保留于 git 工作区历史与本轮记录）。
- 不影响既有导出：`structureState.ts` / `clusterTree.ts` **零改动**。

## 4. 交接（三段）

- **(1) 工程过程**：按 V4=A 与 PL 指示逐文件登记写面；标注实际使用与边界。
- **(2) 交接状态**：本轮写面 = `已登记`；`src/view` 与 cherry = `未授权（零写入）`。
- **(3) 最终结果**：本文件为写面审计基线；越界即回退并上报 PL。

## 5. IS-P1 视图轮次（2026-11-15；PL 已扩写面）

> 本节追加：PL 本轮登记了 `src/view/**` 六个文件 + `structureState/clusterTree` 追加权（见任务书 §二）。以下为**实际使用**清单（越界即停）。

| 文件 | 动作 | 实际使用 | 边界 |
|---|---|---|---|
| `src/domain/structureState.ts` | **append** | ✅ IS 开关 / 探针计数 / 时序标记（追加区；既有导出语义未变） | 不改 `structuralKeyOf`/`stateKeyOf`/`reuseEqualClusterNodes`/`descendantCountsOf` |
| `src/domain/clusterTree.ts` | add-only | ❌ 未使用 | 无需版本字段钩子（最小改动） |
| `src/view/ClusterTreeCanvas.tsx` | 区段修改 | ✅ 门控扩展、探针、IS-5 `terminalFacts` + 标记、rails/节点终态覆盖 | 不改视觉 token / 布局常量 |
| `src/view/ClusterTreeIso.tsx` | 区段修改 | ✅ iso/points 缓存门控 + 计数 + `data-is-incremental` | 不改 fallback 语义 |
| `src/view/LabelLayer.tsx` | 区段修改 | ✅ placement/per-label 门控 + 计数 | 不改预算/leader 契约 |
| `src/view/ClusterTreePanel.tsx` | 区段修改 | ✅ memo 判据入口换为 `isPanelPropsEqual`（含计数） | 不改内部 state 行为 |
| `src/view/r13PanelMemo.ts` | append | ✅ `isPanelPropsEqual` 包装（等价语义 + 计数） | 不放宽任何比较 |
| `src/view/preTerminationOverlay.ts` | 只读消费 | ❌ 未改（测试仅读 `markPreTerminating`） | 语义不变 |
| `src/__tests__/is*.test.ts(x)` | 新增/改写 | ✅ 4 新视图测试 + 域测试 | 仅测试 |

**本轮回滚**：删除 4 个新测试 + 还原 5 个视图文件的区段修改 + 删除 `structureState` 追加区 ⇒ 回到 IS-P0 状态（P0 桩仍独立可跑）。
