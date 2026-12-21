# f27 等轴测真实 UI 验证（2026-10-21）

> 通道 B（MDLT）真实 eureka 会话 + 真实 task 子代理；非静态样张。
> 运行环境：重启后的 dev（新 main 代码）；共享核 4096 / 桥 8770。

## 一、真实树

| 项 | 值 |
|---|---|
| 根（Cherry） | `session_1792591786510_pqje9mx64` |
| 根（核） | `ses_ea13404f3ffewa3FAQWymIwx3U` |
| running 子 | `session_1792591796641_wv3zkbsff` / `ses_ea133e6c9ffe1PJkHG3GNjnJKp`（sleep 120） |
| completed 子 | `session_1792591797041_u1u655srk` / `ses_ea133e553ffe0gtOxachDPnrcI`（print ok） |
| 触发 | 提示词注入（受控 textarea setter + input + Enter）驱动真实委派 |

## 二、通过项

- 提示词驱动的真实委派：**2 个子代理**，1 running / 1 completed；`data-cluster-tree-trigger=active`。
- 打开面板：`data-cluster-node` = 3（根 + 2 子），`data-cluster-label` = 2；根 `data-cluster-solver=true`。
- 等轴测渲染真实数据：根 solver core + 两个 cube + 两条 rail + 两个标签；状态文案/统计与 VM 一致。
- 380px 实机：面板 rect **358×344**（实际可用区域），无横向溢出；截图 `screenshots/live_tree_panel.png`。
- F3 动作入口真实可见：`data-cluster-action="terminate"`；点击 → 确认条（node/subtree + 留言 + 确认/取消）。
- 终止动作真实返回：`data-cluster-action-notice="已确认终态（被终止）"`；终止后截图 `screenshots/live_tree_panel_after_terminate.png`。

## 三、缺陷与 A+C 修复（真实）

**修复前**：终止 running sleep 子后，notice 显示「已确认终态（被终止）」，
但该节点 `data-cluster-bucket` 变为 **completed**，标签显示「已完成」；统计「被终止 0 / 已完成 2」。

根因链：

- 父 task part：`status=error`，`metadata.cancelReason.reason=interrupted`；
- 子 assistant：`MessageAbortedError`，bash part `error`；
- 桥 `_consume_status` 在 idle 时先 `settle_session(child,'succeeded')`，未吸收 cancelReason；
- finish status=completed → f27 读 succeeded。

**A+C 修复**：

- A：桥侧同流记录父 task part 的 `cancelReason`（`u0_task_subagent_synthesizer`），idle 时优先
  `failed`；并加「未见 busy 不收口」防 spawn 伪 idle；
- C：`subagentCallbacks.settleFinishOnBlock` 尊重 finish `status=failed`（FAILED），终态不被后续
  completed 反转；`useClusterTreeActions` 在主进程终止失败收据后经状态机合法路径纠正 registry；
  ClusterTreePanelHost 订阅 registry 触发 VM 重建。

**修复后复验（真实 UI，GN-004 复核前）**：同一动作路径 → `data-cluster-bucket=terminated`、notice「已确认终态（被终止）」、
统计「被终止 1 / 已完成 1」；父模型随后**自动 retry**（新增 running 子，总计 3），
截图 `screenshots/live_tree_panel_after_terminate.png`（terminated 原节点 + completed print + running retry）。
测试：`clusterIso` 3 + Panel 9 + Actions 9 + Hook 10 + Persist 6 = 37 passed；Python synth 14 passed；typecheck web 0。

> **GN-004 2026-10-21 复审 = BLOCKED**：A 未覆盖 cancelReason 后于 idle；C 的 `reconcileTerminalFromAction` 以 remove 绕过终态不可逆，违反 `subagent_state.schema.json`；本结果只能证明最终显示，不能证明 A 修复有效，f27 不闭合。

**未闭合**：WP-E 接入、呼吸动效优化、F34 根起搏真实路径、B6、GN-004 T2/T3。f27 仍未整体闭合。
