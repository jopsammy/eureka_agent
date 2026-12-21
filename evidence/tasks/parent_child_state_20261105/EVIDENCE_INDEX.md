# 父会话 idle / 后代运行态 —— 证据索引（2026-11-05）

> 配套报告：`.trae/documents/20261105_模块0_父会话idle与后代运行态调查.md`
> 性质：只读调查的证据索引；本目录不含新增运行证据，只索引既有文件/代码位置。
> 未启 dev；未碰共享核 4096 / 桥 8770；未修改产品代码 / public / 四锚 / current-note。

## 一、实测证据

| # | 文件 / 位置 | 支撑结论 | 证据类型 |
|---|---|---|---|
| E1 | `.trae/documents/f13-infra-sweep/evidence/T75/d9_fix/live_green_r1.json` | `parent_done=true`（1790347201645）后 busy 采样仅剩两个子会话；子 final 最晚 1790347214632 ⇒ 父已完成、子仍在跑 | live JSON |
| E2 | `.trae/documents/20260925_模块0_真并行子代理旗标落地.md:10-13, 57-58, 118-133` | 人类 D9 裁决开启 background；「父回合不被阻塞（background 语义）」是预期；父先结束、子后完成 | 变更档 |
| E3 | `cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.e1e2.test.ts:311-336` | 「主 idle + 后台子 running」是既有测试场景；`stopSessionCascade` 不依赖主回合在场 | 主进程测试 |
| E4 | `.trae/documents/20261012_模块0_F20子会话委派态同构缺陷刺探.md:74, 88` | kernel 假 idle 窗（孙辈 spawn→runner-busy）实测约 85s；busy 表不含 ⇒ 误判 succeeded | 刺探档 |
| E5 | `.trae/documents/20261007_模块8_F20B63d渲染回调修复.md:31` | 「15s 静默 + 父 idle」是收敛哨兵误收敛的触发族之一 | 变更档 |
| E6 | `test_reports/f34/w1/T3-5_ROOT_CAUSE.md:12-20` | 终止后后代执行已停但投影缺失；证明「父/目标终态 + 后代 running」可持续 | 只读调查 |
| E7 | `test_reports/f34/w1_live/99_closeout/SUMMARY.md:19, 32, 61-64` | 目标被终止后 C1/C2 仍 running（投影/终止链缺口） | live 摘要 |
| E8 | `current-note.md:4, 314, 316, 142-144` | background M3 纳入；subtree live middle+grand kernel idle；同 child 新任务 live 未做；F20 闭合登记 | 全局现状锚点 |

## 二、静态代码位置（只读）

| # | 文件 / 位置 | 支撑结论 |
|---|---|---|
| S1 | `opencode/packages/opencode/src/tool/task.ts:144-149, 254-268, 270-327, 347-392, 405-434` | background 立即返回；前台只等子 job；子完成注入 synthetic continuation |
| S2 | `opencode/packages/core/src/background-job.ts:202-254, 292-301, 337-359` | 子 job 在进程级 scope 中运行；wait 只等指定 job |
| S3 | `opencode/packages/opencode/src/session/run-state.ts:78-84, 97-121` | runner 自己的 idle/busy；cancel 递归依赖 background job 集 |
| S4 | `opencode/packages/opencode/src/session/status.ts:30-33, 39-47` | 未登记 = idle；idle 从 Map 删除 |
| S5 | `opencode/packages/opencode/src/session/prompt.ts:1097-1099, 1304-1343, 1355` | runLoop 每步 busy；assistant finish 非 tool-calls 时结束；回合结束 = 本会话 loop 结束 |
| S6 | `opencode/packages/opencode/src/session/session.ts:946-992` | `cancelBackgroundJobs` 只把 running job 加入 pending；中间 job completed 时链可能断 |
| S7 | `opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/session.ts:272-296, 312-337` | abort/terminate 走 `promptSvc.cancel`；返回 acceptance/boolean，不返回子树状态 |
| S8 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:1290-1298, 1313-1324` | 主 invoke 在回合结束即 complete；abort 后 fire-and-forget 级联 |
| S9 | `EurekaAgentService.ts:2285-2310` | 主回合完成 = `step.ended finish != tool-calls` / `session.status idle` |
| S10 | `EurekaAgentService.ts:2981-2993, 3030-3042` | 子回合完成判定与协调器接线 |
| S11 | `cherry-studio-v1.9/src/main/services/agents/services/channels/ChildSessionCoordinator.ts:321-335` | 子回合结束即 `succeeded`；不检查后代 |
| S12 | `cherry-studio-v1.9/src/main/services/agents/services/channels/sessionStreamIpc.ts:185-197` | 主 idle 时 Abort IPC 仍无条件级联 |
| S13 | `EurekaAgentService.ts:4178-4196, 4247-4295, 4352-4375` | 出生宽限窗 + 父 task part 权威守卫（假 idle 缓解） |
| S14 | `EurekaAgentService.ts:6104-6135` | cherry 核 `/children` 全树后代派生（级联树腿） |
| S15 | `cherry-studio-v1.9/src/renderer/src/hooks/agents/useChildSessions.ts:11-15, 55-103` | 委派数据源是 BFS 全子树（不是仅直接子） |
| S16 | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx:887-912` | 根相位只看「本回合 + registry running」的已登记节点 |
| S17 | `modules/模块12_集群树可视化/src/view/rootPhase.ts:95-113` | 根生成态 = running children / pending intent / 有回合上下文的 rootTurnActive |
| S18 | `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts:117-121, 183-190` | `isRunning` 只看本节点状态，不含后代 |
| S19 | `cherry-studio-v1.9/src/renderer/src/services/subagent/terminalFacts.ts:1-16, 88-100` | terminal fact 是 sessionId 键 + run 有效性门 |

## 三、规范 / 设计档

| # | 文件 / 位置 | 支撑结论 |
|---|---|---|
| D1 | `.trae/specs/f39-unified-termination/spec.md:35-51, 70-81, 124-135, 198-206` | run/session/turn 拆分；§2.0.2 第 4 条「target 空闲但有运行后代 = no-op」（本次争议点） |
| D2 | `.trae/specs/f34-subagent-hang-guard/ledger/B0_design.md:15, 26, 41, 47, 92` | `busy = status != idle`；树级豁免；`session.status/idle` 不算活动 |
| D3 | `modules/模块0_核适配层/f34_hang_guard.py:1482-1493, 1495-1508, 1545-1577, 1638-1712` | 树活动豁免；目标必须自身 busy；idle 父不进入仲裁 |
| D4 | `.trae/specs/f27-agent-cluster-tree/spec.md:49, 52, 57` | I2 状态唯一口径；I5 终止；I10 回合投影 |

## 四、生产开关证据

| # | 文件 / 位置 | 支撑结论 |
|---|---|---|
| K1 | `modules/模块0_核适配层/kernel_guardian.py:832` | guardian 强制注入 `OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS=true` |
| K2 | `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts:766-770` | cherry spawn 核时注入同一旗标 |

## 五、未验证项

- 未对「前台 task + 子会话再拉后台孙」构造真实三层 live 样本。
- 未对「中间 job completed 导致父 abort 递归漏孙」做真实核注入。
- 未在真实 UI/记录中抓取「子 succeeded、孙 running」组合。
- 未验证模型在正常回合中使用 `background=true` 的频率。
- f39 `already_terminal` no-op 尚未实现，无运行期表现。
