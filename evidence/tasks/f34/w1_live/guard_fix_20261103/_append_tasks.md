
### 14.6 2026-11-03 守卫三项修复后 T2/T3 单窗单目标 live 复验

- 证据全文：`test_reports/f34/w1_live/guard_fix_20261103/SUMMARY.md`；执行叶：GL-S5-W1-INFRA / f34。
- 环境：offset 24（vite 5197 / cdp 9357 / api 23357）；共享核 4096 owner **36228** / 桥 8770 owner **39560** 只 attach。
- T2（同一目标 `ses_e6274c919…`、同一窗口 02:34:48–02:35:51，guard 前置）：
  **未闭合**——T2-1/2/3/6/7 绿；**T2-4 不可求值**（`arbitration.result.terminal` 缺失，main action 回执无 record，
  真实核 record `trm_bf10857b-…` 存在于 target/parent part）；**T2-5 红**（目标 DOM 长期 `running`）。
- T3（同一目标 `ses_e626e7369…`、depth2 + 2 后代、窗口 02:41:40–02:42:49，`--guard-stage after_target`）：
  **未闭合**——T3-0/1/2/3/5/6 绿；**T3-4 归因缺失**（`terminal`/`terminalAttribution` null）。
- 修复① live 成立（父/根 user delta=0）；修复② live 未成立（投影无 frameId 锚点）；
  修复③ 未触发（无 timeout 样本，离线 60 passed）。
- 根因（产品红候选）：守卫→主进程 action 的 id 空间边界（核 `ses_*` vs Cherry `session_*`），
  `terminateClusterNode` 无法解析父会话 ⇒ 不返回 record，且不向渲染层投递目标终态帧。
- 器械：selftest 28 proofs ok；live RED 4/4 + GREEN 8/8 + 红环检测 5/5；8/8 自检两案全 True。
- 资源：spawn 前 13544MB；最低 7796MB；未触发 <6144；单案 64.5s / 85.8s。
- 清理：自有 guard/dev 精确 PID 停止；三口 FREE；共享面 owner 前后不变；核异常未触发。
