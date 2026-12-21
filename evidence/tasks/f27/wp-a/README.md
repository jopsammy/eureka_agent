# f27 WP-A 证据（集群树数据/布局纯函数层 · B1/IS1）

> 工作包：WP-A（`topology.md §三` / `tasks.md §一 B1`）；契约 C1（2026-10-17 主线程冻结，逐字为准）。
> 变更文档：`.trae/documents/20261017_模块0_f27WP-A集群树数据布局纯函数.md`。
> 产物（新增，零既有文件改动）：
> - `cherry-studio-v1.9/src/renderer/src/services/subagent/clusterTree.ts`（C1 类型 + `buildClusterTree` / `clusterActivity` / `layoutClusterTree`）
> - `cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/clusterTree.test.ts`（29 用例）

## 1. 测试命令与结果数字（复算入口；均经 Python subprocess 调 node.exe / tsgo.exe）

| 轮 | 命令（cwd = `D:\eureka_agent/test_reports/f27/wp-a`） | 结果 |
|---|---|---|
| run1 RED（实现前） | `python run_vitest.py run1_red_no_impl.log` | **exit=1**；`Failed to resolve import "../clusterTree"`（模块不存在 → 采集期红 = 先红） |
| run2 GREEN（全量） | `python run_vitest.py run2_green_full.log` | **exit=0**；Test Files 1 passed；Tests **29 passed**（0 failed / 0 skipped） |
| run3 RED 反事实子集 | `python run_vitest.py run3_red_counterfactual.log --testNamePattern RED` | **exit=0**；**6 passed** / 23 skipped（内层 AssertionError 如期抛出） |
| run4 消费面回归 | `python run_vitest.py run4_regression_consumed.log <subagentState|subagentTree|subagentSpec>.test.ts` | **exit=0**；4 files / **95 passed** |
| run5 类型检查 | `python run_typecheck_web.py run5_typecheck_web.log` | **exit=0**；tsgo `-p tsconfig.web.json` 全量（`src/renderer/src/**/*` 含新文件），零输出 = 零错 |

原始输出：`run1_red_no_impl.log` / `run2_green_full.log` / `run3_red_counterfactual.log` / `run4_regression_consumed.log` / `run5_typecheck_web.log`。

## 2. 器械自检（观测动作发生性断言；pure-function 版）

1. **观测对象存在性**：用例「被测模块必需导出齐备」通过（`buildClusterTree` / `clusterActivity` / `layoutClusterTree` / `bucketOfState` 均 function；`ClusterTreeError` 实例化成功）。
2. **观测动作确实发生**：run2 汇总 `Tests 29 passed`（收集数 ≠ 0）；run3 过滤器命中 `Tests 6 passed`（≠ 0，证明 RED 断言被真实求值、内层确实抛 `AssertionError`）。
3. **判据非恒真（红先证）**：见 §3。
4. **无反证**：exit=0；skipped 仅出现于 `-t` 过滤轮（23 = 非 RED 用例，符合过滤语义）。

## 3. 红先证（两跑制）

- **RED = 反事实断言（期望内层 `AssertionError`；run3 6/6 通过）**：
  - RED-stats：反事实期望 `stats.running=2`（实际 3）→ 内层抛；
  - RED-bucket：`failed`/`cancelled` 反事实期望 `completed` → 抛；
  - RED-activity：`running=2` 反事实期望 `active=false` → 抛；
  - RED-layout：反事实期望两行 `y` 相等 → 抛；
  - RED-terminated：`c7` 反事实期望未终止 → 抛；
  - RED-partition：反事实期望 `sum=total+1` → 抛。
- **GREEN = 正向断言**：run2 全量 29 passed。
- **先红（实现前）**：run1 exit=1（采集期红）。
- **附带红→绿实录**（判据区分力的真实证据，非人造）：首轮实现后跑出 **1 红 / 28 绿**——`displayName` 兜底链用例截获真实缺陷（`expected 'main' to be '主会话'`：根条目源数据被登记去重误丢）→ 修复（源捕获与登记去重分离）→ 复跑 29 全绿。

## 4. 口径与复算（stats 与状态机投影同口径）

- **stats = 子会话口径**：`vm.order` 中除 `rootId` 外全部节点（孤儿碎片计入）；6 桶为 9 态全集的全划分——`running{spawning,running,settling}` / `blocked` / `requested` / `completed{succeeded}` / `terminated{failed,cancelled}` / `unknown`；**分区守恒：6 桶和 === total**。
- **独立复算**（用例 `recomputeStats`）：对 `vm.order` 逐节点调 `subagentState.deriveProjections` + 封闭态枚举，与实现输出逐一比对；另以夹具 A（9 态各 1 + 根自身 running）**字面值**钉死：`{total:9, running:3, blocked:1, requested:1, completed:1, terminated:2, unknown:1}`；大 N 字面值：`{total:1110, running:372, blocked:123, requested:123, completed:123, terminated:246, unknown:123}`。
- **闭合信号逐字**：`stats.running === order.filter(非根 && deriveProjections(state).isRunning).length`（用例内断言）。
- **layoutClusterTree 纯函数**：同输入两次调用深等；调用前后 VM JSON 快照不变；输入深度冻结（`Object.freeze`）仍可构建；坐标公式 `x=x0+depth·indent / y=y0+row·rowHeight` 逐点断言。
- **根口径显式**：根入树入节点（`vm.nodes['main']`）但不入 stats（用例：根 failed → `terminated` 节点字段 true，而 stats 不计）。

## 5. 边界证据

- **孤儿**：`o1(parent='ghost')` 保留悬挂父、`rootId=自身`（森林 rootOf 语义）、以碎片根显式出现在 `order` 尾部；`main.children` 不含孤儿（不静默挂根、不静默丢）。
- **环**：`x→y→x` 与自环 `s→s` 均经森林注册 **fail-loud**（`SubagentTreeError`），不产出半成品树。
- **大 N**：1110 子会话 + 根 = 1111 节点，构建 / 复算 / 布局完整（行↔order 全对齐、计数守恒）。
- **退化**：空节点集 → 仅根（stats 全 0）；空 rootId → 全空；重复 id 首次登记优先；畸形条目（无合法 id）跳过。

## 6. 边界声明（诚实记录）

- 本层为**纯函数**（零 I/O）；被消费文件（`subagentTree` / `subagentState` / `subagentSpec`）**零改动**；`vitest.config.ts` 零改动（renderer project 的 include 模式自动覆盖新测试）。
- run3 的 23 skipped 为 `-t RED` 过滤语义（非缺陷）；如要求零跳过可按 run2 全量复看。
- 通道 B（MDLT：注入 2–3 subagent 委派 → 打开树 → DOM 统计 vs 状态机 running 计数）为 **WP-F 汇总承载**（topology §八 WP-A 行通道 B），依赖 WP-B/C 组件落地，不在本证据包内。
