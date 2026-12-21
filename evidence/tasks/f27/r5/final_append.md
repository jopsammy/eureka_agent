
## 2026-10-25 R5 第二轮九项活测收口

- 并行委派：终止透传 `ses_e8f991e8affeS0TiqgFdhZ46v9` / 详情归档 `ses_e8f990b48ffeUyGPn9KA0XTN7L` / 动效工时筛选 `ses_e8f98fb63ffeU6Ev1ofN9B1nrE`。
- 1 终止理由：治理首停/短路/恢复三腿统一携带 terminal；U0 bridge 透传；live 父 task 结果出现 `人类备注 LIVE-REASON-9f2c（reasonCode: human_note）`（`test_reports/f27/r5/live_after_terminate.txt` / `.png`）。
- 2 紧凑详情：抽屉新增 meta/footer，耗时/工具/最后工具/跳转/终止保留；live 归档卡抽屉验证。
- 3 环绕弧：orbit delay 只依赖 nodeId，删除 `performance.now()`；live 两次采样 delay 稳定。
- 4 归档详情：M0/M1/M2 节点可点，归档 VM 打开同一 NodeDetailCard；live 显示任务/汇报/耗时/工具/最后工具、无终止、可跳转。
- 5 一致性：live 卡 / 紧凑抽屉 / 全屏 / 归档卡共享字段与按钮。
- 6 “时间”→“耗时”：卡片、抽屉 meta、归档卡统一；live 验证。
- 7 工时：根耗时 + 有效子工时；无子工时省略；运行中 live 00:33/00:51，终止后 01:18/02:20（不再与耗时相同）；同一 1s 基准。
- 8 筛选 hover：BUCKET_TITLE 删除“点击筛选”；live title 验证。
- 9 拓扑：三工作流并行委派，主线程集成、重启 dev/bridge、CDP 活测、全量回归。

回归：module12 96 tests；browser 16 files / 182 tests；main 14 tests；U0 10 tests；typecheck web/node、module12 tsc/build、electron-vite build 全 0。
残余：R5-21 仍为“5 个可见即可”的条件接受；cherry Trigger 宿主 shell 结构 backlog 不阻活测。
