## 2026-10-25 B1 修正（GN-004 终态门后）

- 问题：根卡 `useClusterChildDetail` 取全会话首 user/末 assistant，多回合把上一回合 task 与本回合 report/工具拼卡。
- 修正：`useClusterChildDetail` 新增 `originInputId`；Trigger 对根节点传当前回合 boundary（`turnTimeline` 同源），子会话仍读完整会话。
- 红先证 + 回归：`ClusterTreeDetail` 10/10（含“不传 origin 必混卡”反事实）。
- 其他：R5-21 改为“条件接受，待 CP-V 坐签”；reload 器械自检已补（timeOrigin 变化 + nav_type=reload）；build 日志 = `test_reports/build_post_b1.log` / `module12_build_post_b1.log`。

