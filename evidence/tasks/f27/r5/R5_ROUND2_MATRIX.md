# R5 第二轮九项修正矩阵（2026-10-25）

| # | 人类反馈 | 状态 | 证据 |
|---|---|---|---|
| 1 | 人类终止理由仍未传达到父进程 | 短路腿 live；治理/回退 A 层 | 三腿统一携带 abort terminal；U0 bridge 透传；live 父 task 结果出现 `人类备注 LIVE-REASON-9f2c（reasonCode: human_note）`。`live_after_terminate.txt/.png` |
| 2 | 紧凑态点详情后应保留时间、工具、跳转、终止 | 实现 + 归档 live + 单测 | drawer meta/footer；`archive_detail_live.json`；`R4CardJump` 终止按钮；live 归档抽屉 |
| 3 | 环绕弧动效断断续续 | 代码+单测+live | `orbit_live.json`：两次 delay 逐字不变，currentTime 连续推进（+1009ms/1s） |
| 4 | 归档点击节点应显示详情/任务/汇报/耗时/工具 | M0/M1 live + 测试 | `archive_detail_live.json` M0；M1 子节点 live 显示任务/汇报/工具/最后工具；M1/M2 回调测试；历史 state 由 snapshot registry 决定 |
| 5 | 全流程信息体验一致 | 实现 + 真实终止 live | 共用 NodeDetailCard；真实终止后节点 `cancelled`、HUD 终止、工时冻结；`terminal_freeze_real_live_final.json` |
| 6 | 所有详情框“时间”改“耗时” | 闭合 | 卡片/drawer/归档统一；live DOM 验证 |
| 7 | 右上角工时跳动/停机后与耗时相同 | 真实动作 live 闭合 | 运行中 `00:24/01:30`；终止后 `00:14/00:46` 两次采样不变；卡片 `耗时 00:32`；真实 record `endedAt=03:36:12Z`；`terminal_freeze_real_live_final.json` |
| 8 | 左下筛选 hover 仍有“点击筛选” | 闭合 | `archive_detail_live.json` 六 title 无后缀 |
| 9 | 串并行/拓扑/委派 | 已执行；组级警示 | 三工作流并行委派；GN-004 指出共享装置窗口缺 group lead |

## 残余（如实）
- #1 治理首停腿（有上交记录）与回退腿未做完整 live；仅 A 层测试。
- #4 M1/M2 的历史任务/汇报/耗时仍可能取当前子会话数据；历史 state 在无 sessionStorage fact 时可能为 registry 旧值。
- #9 组级语义层缺失，属流程警示。
- 结构 backlog：cherry Trigger 宿主 shell 未完全收敛为 Mount。

## 回归
- module12 96 tests；browser 17 files / 194 tests；main 14；U0 10；typecheck web/node、module12 tsc/build、electron-vite build 全 0。
