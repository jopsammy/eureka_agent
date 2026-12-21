# 修复前快照（mtime + sha256 前 16 位）

> 修复组：subagent 运行态幂等（A 主修：A1+A2+A3）
> 采集时刻：2026-12-10 14:13:29（开工时刻 ≈ 2026-12-10 13:59，全部 mtime < 开工 ⇒ 无他线并发重启；与调查报告 12:57:54 快照一致）

## 将修改文件（A1+A2，文件级授权：EurekaAgentService.ts 在册）

| 文件 | mtime | sha256(前16) | 计划改动 |
|---|---|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | 2026-12-10 12:57:54 | F1AE9B98D16791CF | A1：`registerChildRelay` 回调补自然终态观测（natural-settle）；A2：`emitChildTerminalFrame` 幂等键加 run 维度 |
| `cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.terminalFrame.test.ts` | 2026-10-12 01:55:11 | A574EF2A8E795F42 | 新增 A1/A2 红先证 + 绿用例 |

## A3 相关文件（**已停手，未改** —— 主进程镜像不在授权清单）

| 文件 | mtime | sha256(前16) | 状态 |
|---|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts` | 2026-11-26 17:36:24 | 3404CFA7CFDA2BDB | 渲染侧镜像（**在册**：K/S/V）；因双镜像一致性约束未单独改 |
| `cherry-studio-v1.9/src/main/services/agents/services/channels/subagentState.ts` | 2026-10-24 02:36:29 | 96C092C9BDED3667 | 主进程镜像（**不在 cherry-write-surface 授权清单**）→ 闸门 |

> 基线测试前证据：`fix/_runs/baseline_terminalFrame.txt`（改前 11 案：10 passed / 1 failed=KB-2b，**为改前既有残差**，与本次改动无关，`stopSessionCascade` children 枚举在 mock 下为空）。
