# round7 · STATUS（A0 出真数据！）

## A. DEV_LOG 落点 + F20 条件
- **真实 dev stdout = 	est_reports/instances/dev-64/detached_child.out.log**（本轮 dev：F20 terminal frame emitted=1、F02R9B=83、confirm_poll=3）。
- 根因：un_e14_r5 的 DEV_LOG 原指向 _harness/e14/dev64_e14_stdout.log = **round4 遗留 239MB 陈旧文件**（本轮不增长 → raw_bytes=0）。**修复：DEV_LOG→instances/dev-64/detached_child.out.log**；并每轮用 fresh MY_RUN（round7_run）避免 evidence_dir_not_unique。
- F20 输出条件（已知 file:line）：EurekaAgentService.ts ecordKernelBusyMirrorDelta（≈:4431-4453，logger.info('F20-MIRROR-DIAG evt'…)+02R9b('mirror_event'…)）、probeKernelBusyForStop（≈:4697+，F20-MIRROR-DIAG probe）、终态帧 emitChildTerminalFrame（F20 terminal frame emitted）。受 EUREKA_F02_INSTRUMENT=on / EUREKA_F02R9B_INSTRUMENT=1（launch_dev64 env）控制；本轮这些 env 生效（日志含 F02R9B）。

## B. c01 复跑证据（修复后）
- alid=true, post_idle=38.0ms, branch=fresh-confirm, age=47, polls=2, canonical=2, wall=67.9s, needle=2（aw_bytes>0、	_frame_emit 非空、stages>0）。

## C. A0 数据（n=5，本run c01–c05，权威=逐案 frames.jsonl）
| case | post_idle(ms) | branch | valid |
|---|---:|---|---|
| c01 | 38.0 | fresh-confirm | true |
| c02 | 45.0 | fresh-confirm | true |
| c03 | 60.0 | fresh-confirm | true |
| c04 | 28.0 | fresh-confirm | true |
| c05 | 9.0 | fresh-confirm | true |
- **post_idle p50=38.0 / p95=57.0 / max=60.0**；**starvation(=wait−50) p50=−13 / p95=+7**（fresh-confirm 路径**不再等 50ms 难饿死拍** → starvation 基本消失）。
- **provisional A-3（n=5）：p95 57 <100 → 达标（但未达 n≥21 正式门槛，不作闭合）**。
- 注意：--aggregate 打印 n=22/p95 191 = **E14 遗留 state 污染**（读 DATA_ORIG/state_e14.json 旧 cases），**不采信**；以上为逐案文件复算。
- **A1 未跑**（需 dev 以 EUREKA_F02R9B_INSTRUMENT=0 重启；预算用尽）。

## D. 端口 owner 前后
| 端口 | 前 | 后 |
|---|---|---|
| 5237/9397/23397 dev | 起(27164 tree 13512/19092) | **FREE** |
| 8782 我的桥(28300/guard27732) | 起 | **FREE** |
| 23334 核(预存 16452→gaurdian respawn 26900) | 预存 | BUSY(预存/非本轮 spawn，留残上报) |
| 8772 外来(6184) | BUSY | **BUSY（未动）** |
| 23333/23336/8770/4096 | — | 未动 |

## E. 整改与元纪律
- 白名单本轮 = 13512,19092,27164,27732,28300（我 spawn 的 dev/bridge/guard + 端口 owner）；**只 taskkill 这些**，零正则/零按名。
- ps_before/ps_after 证明：8772/6184 与共享面零触碰；dev/bridge 收尾 FREE。
- **残留 23334 核（26900）**：pre-existing kernel guardian 反复 respawn（16452→26900），**非本轮我 spawn**，按「留残上报、不扩匹配」保留，未 kill（kill 会再被 guardian 拉起）。
- 不伪造（n=5 实数据；aggregate 污染已标）；未写 current-note；未改原 harness（仅在 f702/r15/harness 建副本）。
