# D7 · 集群树批量化 / 增量 / 无 256-2s 截断 · 证据与本轮交付

> 角色：**D7 叶（集群树支线）**，面-D（渲染消费与集群树面）下。**不自称面级/全局闭合**；verdict = `待独立复核`。
> run_id：`20261126T092948Z_31432`（adapter）；evidence_dir = 本目录。
> run 标识口径：目录后缀 `_27980` = 启动 PID；`adapter run_id = 20261126T092948Z_31432` = adapter 计数；二者属同一次 run，复算 / lineage 以 adapter run_id 为准。
> 入口：`python test_reports/_harness/test_entry_adapter.py --script test_reports/f702/d/d7/run_d7_vitest.py ... --rss-limit-mb 2048 --mdlt-gate off`
> 装置：renderer-browser（真实 Chromium headless）；2 test files / **44 tests passed** / 0 failed；case wall **5.166s**（≤120s）；child RSS max **954.0MB**（≤1024；2048 例外已按人类 2026-11-16 审批引用记录）；avail min **8532.9MB**（≥6144）。

## 一、改了什么

1. `cherry-studio-v1.9/src/renderer/src/hooks/agents/useChildSessions.ts`
   - 新增 `collectChildSessionsBatched`：单 chunk 契约不变，支持 `concurrency`（同波有限并发）、`targetDepth`（达深度只收集不展开）、返回 `depths`。
   - 新增 `collectChildSessionsToDepth`：命中 256/2s 后按 `nextParents` + `visited` + `startDepths` **自动续采**，直至全量子树 / 目标深度 / 有界安全界（`maxChunks=8`）；最终 `omitted` 按「结束时仍未被收集的已观测有效行」重算，续采补回不再误计。
   - hook：全量刷新走 `collectChildSessionsToDepth`（并发 4）；事件 `SUBAGENT_MANIFESTED` 且 parent 为**已知子树内节点**时走 `pullSubtree` **增量合并**（只拉该 parent 子树，不重扫 root 全树）；root 事件 / 无 parent 提示边沿走有界兜底全量 reload。
   - 回退开关：`globalThis.__eureka_subtree_legacy_bfs === true` ⇒ 旧单 chunk `collectChildSessionsBfs` 路径。
2. `cherry-studio-v1.9/src/renderer/src/hooks/agents/__tests__/useChildSessions.test.tsx`
   - 追加 D7 describe（5 用例）：无 256 截断、无 2s 截断、有限并发批、事件增量不重扫、legacy 回退；每条含 RED 反事实断言 + GREEN 正向断言。
3. `test_reports/f702/d/d7/run_d7_vitest.py`
   - renderer-browser 跑批 runner（Python subprocess 调 node.exe；代码级时间墙；无窗；只清理自身子进程）。

**未改（附理由）**：`api/agent.ts`（无需新增 API 面）、`routes/agents/index.ts`（实际在主进程 `src/main/**`，禁写；D7 无需改路由）、`public/schema/subagent/subagent_tree.schema.json`（只读消费，形状未变 → 无 s0601/闸门）。

## 二、判据逐条结论

| 判据 | 结论 | 证据原文指针 |
|---|---|---|
| D7-1 目标深度不因 256/2s 截断 | **PASS** | `[D7] no256: single=256 continued=260 chunks=2`；`[D7] timebudget: single=1 continued=3 chunks=3` |
| D7-2a 批量子树（有限并发） | **PASS** | `[D7] batching: maxInFlight=4` |
| D7-2b 事件→增量、消除全量重扫 | **PASS** | `[D7] incremental: rootCallsBefore=1 rootCallsAfterEvent=0` |
| D7-3 测试 + 调用计数 + 红先证 | **PASS** | `Test Files 2 passed / Tests 44 passed`；`d7_calls.json`；`red_first.json`；`selfcheck.json` |
| D7-4 回退开关 + 成本 | **PASS** | `[D7] legacy: rootCallsAfterEvent=1`；`d7_calls.json#legacy_rollback` |

## 三、红先证复算命令

```powershell
# 正式（唯一入口；--rss-limit-mb 2048 为 renderer 重载永久例外，人类 2026-11-16）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f702/d/d7/run_d7_vitest.py `
  --script-arg --out --script-arg test_reports/f702/d/d7/_recalc_logs `
  --evidence-dir test_reports/f702/d/d7/_recalc --json-out test_reports/f702/d/d7/_recalc/summary.json `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 `
  --rss-limit-mb 2048 --mdlt-gate off
```

RED/GREEN 复算规则：`useChildSessions.test.tsx` 的 D7 用例内，每次 `expect(() => expect(<反事实>).<matcher>).toThrow()` 即 RED（必须抛），随后正向断言即 GREEN（通过）。任一次 RED 未抛 = 判据恒真 = FAIL。

## 四、残差 / 回退

- 自动续采安全界 = `maxChunks(8) × 256 节点 / 2s`；超界仍显式 `truncated` + `nextParents`（不静默丢弃）。本阶段验收基线最高 160，余量充足。
- 无 parent 提示边沿（`onSessionsListChanged` / `DELEGATION_SUBTREE_REFRESH` / focus）按契约走有界兜底全量 reload（非增量）。
- 上游单父 >1000 子会话枚举上限（5 页/1000）不在 renderer 可见面，属上游残差。
- biome format 存在 D7 前既有格式偏差；未跑全仓 format（避免无关 churn）。eslint（`test:lint` 口径）与 `typecheck:web` 均通过。
- 回退：`__eureka_subtree_legacy_bfs=true` → 旧 256 BFS；成本见 `d7_calls.json#legacy_rollback`。

## 五、闸门包

无。（未触碰 `public/**`、`src/main/**`、`session/**`、桥/适配器、模块12 本体；子树契约未变。）

## 六、三段交接

- **(1) 工程过程**：复核面锚点包 5 件 + `useChildSessions.ts` 现状 → 新增续采/并发/增量原语 → hook 接线 + 回退开关 → renderer-browser 5 用例（含红先证）→ adapter 正式取证 → typecheck:web / eslint。
- **(2) 交接状态**：D7 叶交付 **未闭合（待独立复核）**；process_status=PASS（仅本轮 renderer-browser 过程结论）。
- **(3) 最终结果**：改动文件 + 判据逐条 PASS + 证据目录 + 残差在案；无闸门包。
