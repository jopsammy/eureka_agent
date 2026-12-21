# R15 W2-E1 证据：节点身份 = childSessionId，usageInstances 降为历史/可见回合元数据

> 结论：**已闭合（本叶 A/B/C/D/E）**；附 1 类**前置基线遗留项**（非本叶）上报中层。
> 写面：模块12 3 个源文件 + 2 个既有测试 + 1 个新测试；未改 cherry / 模块0 / `public/**` / `.trae/specs` / current-note。
> 测试入口：`test_reports/_harness/test_entry_adapter.py`（F40）→ `test_reports/r15/_harness/run_vitest_r15.py`。

## 1. 改动（file:line + 语义）

| 文件 | 行段 | 语义 |
|---|---|---|
| `modules/模块12_集群树可视化/src/domain/clusterTree.ts` | 210-227 | 私有 `USAGE_INSTANCE_ID_PREFIX` / `isUsageInstanceId`（**不导出**：domain 导出面受 `domainParity` 冻结 dist 仲裁；新增导出=local-only extra） |
| 同上 | 306-311 | 身份边界：`rootId` 为 usage 实例 id ⇒ 视为空根 |
| 同上 | 324-326 | 源节点循环：`reuse:` usage 历史行**不登记为节点**（F-4） |
| `src/view/usageInstances.ts` | 10-13 | 头注：实例 = 历史/可见回合元数据；origin = **节点身份行** |
| 同上 | 178-190 | `orderedVisibleTurns` 稳定排序（回合起点 → id） |
| 同上 | 353-365,372 | origin 身份行 `visibleInTurns` = 该 child **全部使用回合并集** |
| `src/view/usageView.ts` | 11-12, 22 | 注释 + `UsageNodeAnnotation.visibleInTurns?`（**可选**：旧构造方无需改；runtime 恒填） |
| 同上 | 52-68, 90 | 按 `childSessionId` 汇总可见回合并集（不生成节点；冲突规则不变） |

**语义**：节点键恒为 `childSessionId`；usage 实例 id 永不成为节点（节点集合不随实例数量变化）；
origin 行承载跨回合 `visibleInTurns` 并集；reuse 行逐回合且不得冒充节点；旧回合快照不删（`turnArchive` 未改）。
四态（completed/terminated/...）未被本叶提升为主状态，`unknown` 未映射为 stopped（W2-E2 范围）。

**既有断言连带（Guardrail ⑥，必然连带非放宽）**：
- `src/__tests__/usageInstances.r9.test.ts`：原「跨回合真实 id 交集 = 0」用例与新语义互斥 → 改为「身份行并集 + reuse 行逐回合」。
- `src/__tests__/f39CrossTurn.test.ts`：原「并集由测试拼接」→ 改为直接断言身份行并集。
- `usageView.r9.test.ts` / `archiveGrouping.r9.test.ts` **未改**（冲突规则 / 归档投影语义保持；`visibleInTurns` 可选从而 `usageCanvas.r9.test.tsx` 等旧构造方无需改）。

## 2. 红先证（同断言 pre-fix vs post-fix）

pre-fix 复算（模块12 未入 git ⇒ 逐块回退，备份 `red/fixed_backup/`）：
```powershell
python D:\eureka_agent\test_reports\r15\w2\e1\red\red_toggle.py revert    # fixed -> pre-fix
#   跑 RED（见 §5 命令，case-id r15_red）
python D:\eureka_agent\test_reports\r15\w2\e1\red\red_toggle.py restore   # 字节级恢复（sha256 见输出）
```

- **RED**（`f40/red/r15_red/`；status=FAIL 即预期红）：1 file / 5 tests → **4 failed / 1 passed**，2.65s，RSS 958MB。
  - `:73` `AssertionError: expected [ 'session_child_1', …(1) ] to deeply equal [ 'session_child_1' ]`（节点数 2）
  - `:105` `AssertionError`（节点集合随 usage 实例数量变化）
  - `:125` `AssertionError: expected [ 'turn_1' ] to deeply equal [ 'turn_1', 'turn_2' ]`（身份行并集缺失）
  - `:143` `AssertionError: expected [] to deeply equal [ 'turn_1', 'turn_2' ]`（注记并集缺失）
- **GREEN**（`f40/green/r15_green/`；status=PASS）：7 files / **80 tests 全绿**，1.78s（adapter 3.742s），RSS 1035MB（≤1536 例外上限）。

## 3. 回归数字

| 套件 | 结果 |
|---|---|
| `r15NodeIdentity.test.ts`（新） | 5/5 PASS |
| `clusterTree.test.ts` | PASS |
| `usageInstances.r9.test.ts` | PASS |
| `stableNodes.r10.test.ts` | PASS |
| `f39CrossTurn.test.ts` | PASS |
| `usageView.r9.test.ts`（未改） | PASS |
| `archiveGrouping.r9.test.ts`（未改） | PASS |
| **合计** | **7 files / 80 tests / 0 failed**（`--environment node`） |

`tsc --noEmit`（`f40/typecheck/`）：**PASS**，6.2s，RSS 522MB，0 error。

全量套件（`f40/full/r15_full/`，jsdom + `--no-file-parallelism`，58.77s）：
**50 files / 504 tests → 500 passed / 4 failed**；4 个失败均**非本叶**：
1. `cpvRootBreathing.r4.test.tsx` ×2：`ENOENT ... cherry-studio-v1.9\src\view\CubeNode.tsx`——
   套件读 `process.cwd()`，而 R15 runner 固定 cwd=cherry。环境/器械；未改该套件，也未改其被测文件。
2. `terminalViewFact.test.ts` ×1：`TypeError: The URL must be of scheme file`（`new URL(..., import.meta.url)`）。
   已用原生 cwd 复跑（`f40/diag_terminalview/`）：**10 passed / 1 failed**，同一失败 ⇒ 既有环境/版本不兼容。
3. `domainParity.r9.test.ts` ×1：`expected [ 'decideV2FactRunGate' ] to deeply equal []`——**pre-existing 基线债**
   （local-only 导出、dist 未重建）；本叶新增标识符一律不导出，未加剧（`probe_exports2.py` 佐证）。

> `cpvRootBreathing` 原生 cwd 复跑被 `BLOCKED(resource)`（RSS 1564MB > 1500MB 墙）；其红归因依据 = ENOENT 路径。

## 4. 器械自检（观测动作确实发生）

- 节点构建：`vm.nodes[ROOT]` / `vm.nodes[CHILD]` `toBeDefined`（构建执行；非空断言）。
- usage 规划：`plan.instances.length === 2`；origin / reuse 均 `toBeDefined`。
- usage 视图：`Object.keys(annotations) === [CHILD]`（键 = 真实 child，非 instanceId）。
- 快照：`snapshot.nodeIds.length > 0` 且 `Object.isFrozen(snapshot)`。
- 反事实：每用例均含「错误期望必须 AssertionError」断言。
- F40：每 case 九件证据齐；`orphans.json` = []；无按名杀进程。

## 5. 复算命令

GREEN / 90 秒内回归（7 文件；RED 同命令把 case-id 换 `r15_red` 且先 `red_toggle.py revert`）：
```powershell
python D:\eureka_agent\test_reports\_harness\test_entry_adapter.py ^
  --script D:\eureka_agent\test_reports\r15\_harness\run_vitest_r15.py ^
  --script-arg --log-dir --script-arg D:\eureka_agent\test_reports\r15\w2\e1\green\logs ^
  --script-arg --timeout-s --script-arg 110 --script-arg --rss-limit-mb --script-arg 1536 ^
  --script-arg -- --script-arg run ^
  --script-arg --root --script-arg "D:/eureka_agent/modules/模块12_集群树可视化" ^
  --script-arg --environment --script-arg node ^
  --script-arg src/__tests__/r15NodeIdentity.test.ts --script-arg src/__tests__/clusterTree.test.ts ^
  --script-arg src/__tests__/usageInstances.r9.test.ts --script-arg src/__tests__/stableNodes.r10.test.ts ^
  --script-arg src/__tests__/f39CrossTurn.test.ts --script-arg src/__tests__/usageView.r9.test.ts ^
  --script-arg src/__tests__/archiveGrouping.r9.test.ts ^
  --case-id r15_green --case-timeout-s 120 --whole-timeout-s 120 ^
  --rss-limit-mb 1536 --approval-ref "R15-W2-E1-heavy-vitest"
```
`--rss-limit-mb 1536 --approval-ref` = AGENTS §4.13「重载测试运行器例外」；未越 1536、avail ≫ 6144（样本见各 `resources.json`）。

## 6. 未闭合项 / 需中层裁决

1. **全量基线遗留**（pre-existing，非本叶）：`domainParity`（dist 未重建 → `decideV2FactRunGate`）、
   `terminalViewFact`（`import.meta.url` 非 file scheme）、`cpvRootBreathing`（依赖 cwd）。
   是否在 R15 内立债/修复、或要求 W3 前重建 dist → **中层裁决**。
2. 归档分组仍按 usage 实例 id 投影（`archiveGrouping.ts` 不在本叶写面）；本叶保证**真实树** 1 child = 1 节点。
   若 B-4 要求归档键也为 `childSessionId` → 需扩写面（另立叶）。
3. 本叶不启 dev、不做 live（归 W2 机测）；四态 / ghost 归 W2-E2。

## 7. 目录

- `red/`：`red_toggle.py`、`fixed_backup/`、pre-fix RED 日志 `logs/`
- `green/`：GREEN + 7 文件回归日志 `logs/`
- `regress/`：全量日志 `full_logs/`、`typecheck*`、`diag_native_cwd*`
- `f40/`：`red/` `green/` `full/` `typecheck/` `diag_terminalview/` `diag_cpv/`（每 case 九件）
- `probe_exports2.py`：domain 导出面「新增标识符不导出」佐证
- `cleanup.json`：清理与资源记录
