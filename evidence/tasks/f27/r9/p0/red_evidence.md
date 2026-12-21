# R9 P0 红先证证据（通道 A，修前实跑）

- 日期：2026-10-27（本地 UTC+8）
- 阶段：先写测试、**未改源码**时执行（真实 RED）
- 命令：
  ```powershell
  python D:\eureka_agent\run_pnpm.py vitest run --project renderer `
    src/renderer/src/services/subagent/__tests__/subagentState.test.ts `
    src/renderer/src/services/subagent/__tests__/subagentTerminal.test.ts `
    src/renderer/src/services/subagent/__tests__/subagentTerminal.serialization.test.ts `
    src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentCallbacks.p0cancelled.r9.test.ts
  ```
- 结果：`EXIT_CODE = 1`；**3 failed / 1 passed（4 files）**；**9 failed / 62 passed（71 tests）**；vitest Duration 3.19s；墙钟 5.6s。
- 原始日志（含完整堆栈）：`test_reports/f27/r9/p0/red_run.txt`
- 修后同命令：`test_reports/f27/r9/p0/green_run.txt`（4 passed / 71 passed）。

## 一、9 条红侧判据（修前实际失败）

| # | 文件 :: 用例 | 期望 | 实际（修前） | 证明的判据 |
|---|---|---|---|---|
| 1 | `subagentState.test.ts > 块状态 → 状态` | `stateFromBlockStatus('cancelled') === 'cancelled'` | `'unknown'` | block→state 缺取消分支（落 default） |
| 2 | `subagentState.test.ts > blockStatusOfState 互逆` | `blockStatusOfState('cancelled') === 'cancelled'` | `'failed'` | 取消被投影成失败 |
| 3 | `subagentState.test.ts > ingestBlockStatus(cancelled)` | registry `cancelled` | registry 仍 `running` | `'cancelled'` 被 unknown 守卫跳过 |
| 4 | `subagentTerminal.test.ts > cancelled 帧` | block `CANCELLED` 且无 `failureReason` | 落 `failed` | terminal frame 取消→FAILED |
| 5 | `subagentTerminal.test.ts > 已 CANCELLED 收 failed` | `written=0, skipped=1` | `written=1, skipped=0` | 保护集缺 CANCELLED，终态被降级 |
| 6 | `subagentTerminal.test.ts > KA-4a` | cancelled 期望 `CANCELLED` | `FAILED` | 枚举/投影未统一 |
| 7 | `SubagentCallbacks.p0cancelled.r9.test.ts > finish cancelled` | block `CANCELLED` | `failed` | finish 把 cancelled 并入 eventFailed |
| 8 | `SubagentCallbacks.p0cancelled.r9.test.ts > prior CANCELLED 收 failed` | 保持 `CANCELLED` | 被写成 `failed` | prior 终态集缺 CANCELLED |
| 9 | `SubagentCallbacks.p0cancelled.r9.test.ts > ingest 防御` | `onRawData` 不抛 | 抛 `SubagentStateError: 终态重置缺少证据：cancelled → failed` | 无 try/catch 的直接爆点复刻 |

> 第 9 条即 2026-10-27 真机事故的错误文本与路径（`survey_governance_crash.md` §三 3.1-5）；
> 本用例复刻的是 **renderer 层同一因果**，不是 live 复现。

## 二、测试内联反事实锚（绿侧持续证明判据非恒真）

每个新增/改判据均带「故意断言错的期望 ⇒ 期望 AssertionError」的反事实锚：

- `stateFromBlockStatus('cancelled')` 不得为 `unknown` / `failed`；
- `blockStatusOfState('cancelled')` 不得为 `failed`；
- registry 不得停留 `running`；
- terminal cancelled 不得落 `FAILED`；已 CANCELLED 块不得 `written=1`；
- finish cancelled 不得落 `FAILED`；prior CANCELLED 不得被 failed 覆写；
- safe ingest 后 registry 不得变成 `failed`。

## 三、边界声明

- 本轮只证明**通道 A**判据能红、修后能绿；**不证明 live G1–G8**（留给 T2 V1）。
- 红侧证据不包含“页面崩溃/整页 reload”本身；那是 live 证据（`governance_crash/attempt_2/3`），本轮未重跑 live。
