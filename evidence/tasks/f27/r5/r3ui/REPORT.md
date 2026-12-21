# f27 R5 第 3/7/8 条执行报告（环绕弧 / 工时 / 筛选悬停文案）

- 日期：2026-10-25
- 范围：只改 `CubeNode.tsx`（环绕弧相位）、`ClusterTreeHudMeta.ts`（BUCKET_TITLE）、`workTime.ts` + `ClusterTreeTrigger.tsx`（工时推导）及对应测试/变更档。
- 未触碰：NodeDetailCard / Archive / Panel / ReviewDrawer / EurekaAgentService / U0 bridge；未启动 dev；未改 `public/`。

## 一、改动与判据

| 项 | 改动 | 判据 |
|---|---|---|
| 第 3 条 环绕弧「断断续续」 | `orbitDelayOf` 删除 `performance.now()` 项，改为 nodeId 32 位哈希取模 6.2s 的稳定相位（并导出） | 同一 nodeId 两次调用逐字相同；`performance.now` 不被调用；不同 nodeId 仍错落 |
| 第 7 条 工时跳动/重复 | 新增 `computeWorkBreakdown` / `computeTurnWorkTimeMs`；Trigger 的 now 改由 `rootTurn.startedAt + turnMs` 推导（与耗时同一 1s tick），无有效子工时（无子 / 子合计 0）返回 null | 无子 / 子 0 工时 ⇒ null；有子 ⇒ 根+子，固定 now 可复算；`computeWorkTimeMs` 既有行为不变 |
| 第 8 条 悬停「点击筛选」 | `BUCKET_TITLE` 六项删除「；点击筛选」后缀，仅保留状态解释 | 六项均不含「点击筛选」；`BUCKET_ZH` 不变 |

## 二、测试执行（Python subprocess → node.exe；creationflags=0x08000000；≤5min/轮）

| # | 轮次 | 命令口径 | rc | 结果 | 日志 |
|---|---|---|---|---|---|
| 1 | module12 聚焦 | `python run_module12_focus.py module12_focus src/__tests__/workTime.test.ts src/__tests__/cubeOrbit.r5c.test.ts src/__tests__/hudMeta.r5c.test.ts` | 0 | **3 files / 15 tests passed**（workTime 10、cubeOrbit 3、hudMeta 2） | `logs/module12_focus.log` |
| 2 | cherry 触及面回归（renderer-browser） | `python run_cherry_browser.py cherry_browser_touched <R4Hud.r4 / R4CubeGrammar.r4 / ClusterTreeTrigger>` | 0 | **3 files / 44 tests passed**（R4Hud 11、R4CubeGrammar 19、Trigger 14） | `logs/cherry_browser_touched.log` |
| 3 | module12 typecheck | `python run_module12_typecheck.py module12_typecheck` | 0 | tsc `--noEmit` 通过 | `logs/module12_typecheck.log` |
| 4 | cherry typecheck:web | `python run_cherry_typecheck.py web cherry_typecheck_web` | 0 | tsgo `--noEmit` 通过 | `logs/cherry_typecheck_web.log` |
| 5 | module12 全量回归 | `python run_module12_focus.py module12_full <9 files>` | 0 | **9 files / 96 tests passed** | `logs/module12_full.log` |
| 6（残留） | ClusterTreeTurnMeta.r5b 一并复跑 | `python run_cherry_browser.py cherry_browser_focus <4 files>` | 1 | 3 files passed；`ClusterTreeTurnMeta.r5b` **1 条既有失败**：`formatDuration(0)` 期望 `00:00`，实现（`domain/time.ts`，mtime 04:59，本次未触碰）按 R5-16 约定返回 null | `logs/cherry_browser_focus.log` |

## 三、残余

- `ClusterTreeTurnMeta.r5b.test.tsx:246` 与 `modules/.../src/domain/time.ts` 的 `ms < 1000 ⇒ null` 属**本次任务之外的既有口径冲突**（`time.ts` 修改时间早于本轮），未在本次范围内改动；建议由对应 owner 统一测试期望或实现口径。
- 本轮未做 CDP 机械活测（任务要求聚焦代码 + 聚焦测试 + 证据）；动画观感与工时/悬停的实机表现留待后续活测。

## 四、复算入口

```
python test_reports/f27/r5/r3ui/run_module12_focus.py module12_focus src/__tests__/workTime.test.ts src/__tests__/cubeOrbit.r5c.test.ts src/__tests__/hudMeta.r5c.test.ts
python test_reports/f27/r5/r3ui/run_cherry_browser.py cherry_browser_touched src/renderer/src/pages/agents/components/__tests__/R4Hud.r4.test.tsx src/renderer/src/pages/agents/components/__tests__/R4CubeGrammar.r4.test.tsx src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.test.tsx
```
