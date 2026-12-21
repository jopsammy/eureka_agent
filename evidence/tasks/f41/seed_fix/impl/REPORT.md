# f41 seed_fix · U1 回填实现回报（叶）

- 日期：2026-11-21
- 代码：`cherry-studio-v1.9/src/main/services/agents/services/AgentService.ts`
  - 模块级常量/状态：`:37-39`
  - `initEurekaAgent` 既有行分支调度：`:416-420`；新建空 model 分支调度：`:441-443`
  - 新增方法：`scheduleEurekaModelBackfill` `:481`、`armEurekaModelBackfill` `:488`、`tryBackfillEurekaModel` `:507`
  - 成功日志：`:518` `Backfilled built-in eureka agent model`（无 key）
- 文档：`.trae/documents/20261121_模块0_dev实例seed与历史加载.md` §2.2（方案）+ §九（结果）

## 验证证据

| 项 | 结果 | 原始输出 |
|---|---|---|
| 相关单测（3 文件 15 例） | 15 passed / 15（3 files, 1.7s） | `vitest.out.txt` |
| typecheck（tsgo node project） | RC=0 PASS（2.7s） | `tsgo.final.txt` |
| typecheck 红先证 | 注入类型错误 RC=2（TS2322/TS2769），还原后 RC=0 | `tsgo.final.txt` 与本节记录 |
| 仓库 diff 摘录 | 含本任务 delta；HEAD 早于先前未提交改动，非全部为本叶 | `AgentService.git.diff.txt` |

## 语义核对

- 仅 `model === ''` 触发（`undefined`/`null` 桩行不触发 → 既有 w9 用例 `mockGetModels` 未被调用保持绿）。
- 条件 UPDATE `id AND model=''` + `returning({id})`，0 行静默（不覆盖用户已选/他人回填）。
- 后台链全捕获，无 unhandled rejection；有界 4 档后放弃；`setTimeout(...).unref?.()`。
- 未改对外契约（IPC/DB schema/方法签名/`BuiltinAgentBootstrap.ts`）。
- 残差：`useAgents()` SWR（`dedupingInterval: 60_000`，无 refreshInterval）→ 回填成功后 UI 横幅可能不即时刷新；活测以 `agents.db` 行 + 回填日志为准。
