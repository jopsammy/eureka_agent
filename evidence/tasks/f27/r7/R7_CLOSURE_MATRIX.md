# f27 R7 收口矩阵（2026-10-25）

> 对象：R6 后人类活测 8 项 + 委派/速度/活测要求。结论：**可进入下一轮人类活测；不宣称 R7 全闭合（无 T3 / 人类坐签）**。

| # | 反馈 | 处理 | 状态 | 证据 / 边界 |
|---:|---|---|---|---|
| 1 | 终止回执太夸张、永久驻留 | 300px 摘要卡（状态+理由+note+时间+actor/scope）；技术字段/证据折叠；drawer 9s 自动消失（悬停/聚焦暂停）；entry 从 drawer 关闭起 15s TTL；notice 仅隐藏 live 区 | 已达成（entry 同页 +15s 未入 JSON） | `ReceiptDrawer.tsx`、`NodeActionPanel.tsx`；`ReceiptAutoDismiss` 1/1；`live_r7_terminate2` +10s drawer=null；同页后续查询 entry=false |
| 2 | 全部子代理终止后琥珀条仍显示运行 | 终止同帧写父 `SUBAGENT` 块；terminal fact 全局单调 + localStorage（App 重启级）/sessionStorage 兼容；`useSubagentRunning` 终态不回写 + 回填 stale；`SubagentBlock` 渲染 fact 优先 | 已达成 | `R7TerminalBlockSync` 2/2；`useSubagentRunning.r7` 2/2；最终 live +1s block.status=cancelled、amber=none、runningIndicators=0 |
| 3 | “汇报”不等于上级收到信息；终止后统显示人类无理由终止 | 终止不再无条件覆盖 block.decision；保留真实 decision；终止时 childReport 优先；stale authority decision 过滤；无真实汇报明确标 `终止摘要（无真实子会话汇报）`；终止理由/note 独立 | 已达成（父消息未逐字同一） | `NodeDetailReportSource` 2/2；`NodeDetailTerminationReport` 1/1；最终 live note 可见；reload drawer 来源=termination |
| 4 | 详情长文本溢出/截断/滚动 | >900 字默认折叠 220px + 渐隐 + 显式「展开全文（N 字）」；展开全文；抽屉 ScrollArea；全屏 inline 42vh 内滚动 | 已达成（属性级测试） | `ReviewDrawerOverflow` 1/1；无 live 几何 |
| 7 | 主线程 UI 无法识别已终止 subagent | `SubagentBlock` 区分 cancelled/failed，fact 优先，显示已终止；`data-subagent-cancelled`；父块收敛 | 已达成 | `SubagentBlockCancelled` 1/1；最终 live block.status=cancelled |
| 8 | 响应/启动/终止速度系统性缺陷 | 独立测量：API 核 p50 28.39ms；provisioning 9ms；首轮 38ms；confirmed→终态 342ms（核段 24ms）；后台截断 p50 10ms；无系统性缺陷；请求→confirmed 不可判定 | 已达成（含不可判定） | `SPEED_REPORT.md`；`speed_baseline.json` |
| 9 | 委派/拓扑/串并行 | 独立 speed 叶；单叶+主线程不满足 ≥2 叶共享组级产物，不建空壳 group lead；台账有 ID/第二落点 | 已执行 | `r7_ledger.md`；`tasks.md` R7 表 |
| 10 | 可进入下一轮活测 | 实现/测试/类型/build/live 已过；GN-004 警示放行 | 可活测 | browser 24 files/205；module12 96；typecheck 0；module12 + electron build 0 |

## 最终 live（`live_r7_terminate2.json` + `live_r7_reload_evidence.json`）

- 目标 `session_1792938512296_lyuv4pwqh`；preset=custom；note=`R7 custom note: direction drift`。
- 终止 +1s：节点 cancelled/terminated，amber=null，block.status=cancelled，runningIndicators=0；+10s receipt=null；同页后续 entry=false。
- reload：`timeOriginChanged=true`、`navTypeAfter=reload`；tip 5 nodes/0 running；amber=null；card/drawer note 可见；drawer 来源=`终止摘要（无真实子会话汇报）`；detail/late block 均为 cancelled。
- 回执摘要：理由/note 可见；技术字段在 `<details>`；无重复视觉 notice。

## GN-004

- 首审/复审：`ses_e8cadae87ffeQx1TpLy6AGmDOb`；结论 **警示放行**。
- 已修 P0：`decisionSource` 消费（`NodeDetailReportSource` 2/2）；decision 写守卫（`R7TerminalBlockSync` 2/2）；entry 15s；localStorage；reload 证据 timeOrigin/nav；note live；stale `已重开委派块/仍在运行` 过滤；tasks/doc 回填。
- 保留：父 assistant 文本逐字同一；entry 同页 +15s 仅终端查询未入 JSON；长文本无 live 几何；reload 后 block 在权威回填窗内可短暂 stale（UI fact 优先）；F4-02/03 为 R2R3 已知遗留；blackbox s0601 awaiting_human。

## 全量口径

- 本矩阵的 `24 files / 205 tests` = f27 相关回归集（含 R7 新增），不是全仓 browser 全量；同批更宽集（含 R0RedF4）有 2 条 **R2R3 已知遗留红**（F4-02/03），不计入 R7 全绿。
- `electron-vite build` 最终 RC=0（`test_reports/build_r7b.log`）；module12 tsc/build RC=0。
