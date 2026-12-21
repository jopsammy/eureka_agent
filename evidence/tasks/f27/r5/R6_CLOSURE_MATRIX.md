# R6 八项收口矩阵（2026-10-25）

| # | 人类反馈 | 状态 | 证据 / 残余 |
|---|---|---|---|
| 1 | 治理族终止或留言导致 UI 崩溃/整页重载 | 真实 live 通过；根因未取得完整堆栈 | 治理 GN-004 sleep300 终止 + 自定义 note：6×1s 采样 panel 保持、modal 关闭、卡片已取消、无重载。`governance_terminate_live_r6.json`。防御：ReceiptDrawer 缺字段 Runtime guard。 |
| 2 | 树已终止但主/子/自身仍显示运行；幂等缺陷 | 真实 live 通过 | 子会话跳转后无「运行中/停止核验」；树 HUD/卡片 cancelled；入口 idle。主进程 `invalidateKernelSessionRunningState` + session terminal 同帧事件 + 广播。`governance_terminate_live_r6.json`。 |
| 3 | 右上角按钮悬停无信息 | 闭合 | `tip` 写入 title/aria-label + 可见 `data-cluster-tree-tip`；live title=「集群树 · 当前会话 2 个委派节点 · 0 运行」。 |
| 4 | 右上角按钮永远呼吸 | 闭合 | 入口只数当前 root 委派；其他会话 running 不点亮。真实 live 终止后 idle；新增 browser 反事实用例。 |
| 5 | blackbox 能否识别集群树；导出盲点 | 采集/导出已落；契约待裁决 | `rendererProbe.clusterTree` 已进 snapshot/README；`blackbox_export/blackbox_20261025_180313/`。s0601 contract `f27-r6-blackbox-cluster-tree-20261025` awaiting_human。 |
| 6 | eureka 开关两次后会话映射缺失/历史无法加载 | 最终可加载；短暂 banner 残余 | initializer 校验悬空 id；live 两次开关后 history status=ok/persistedCount=4，banner 最终=false。`eureka_toggle_mapping_live.json`。 |
| 7 | 串并行与拓扑/委派 | 已执行；组级警示 | blackbox 独立子代理 `ses_e8da12cf9ffewf061111f0eKu1` 并行；主线程处理跨面 shared surface。共享装置窗口的 group lead 仍缺。 |
| 8 | 继续至人类可活测 | 主路径可活测；不等同全闭合 | 终止/状态/入口/映射/blackbox 主路径已 live；contract 与 group-lead 残余显式。 |

## 回归
- module12 96；browser 目标组 81（含 Trigger 15）；main cluster 44；blackbox main 123；模块10 423。
- typecheck web/node 0；module12 tsc/build 0；electron-vite build 0。

## 不冒充闭合
- blackbox schema s0601 未批准前，`clusterTree` 属契约外字段。
- 治理终止崩溃唯一根因未取得堆栈；只证明当前真实路径不再重载。
- 历史 banner 短暂出现未根除。

## GN-004 ?????2026-10-25?

- ???**?????CAUTION-PASS?**???????????????????? R6 ??????
- SOFT_BLOCK?`blackbox_cluster_tree_live.json` ????????????+???????????????
- ?????`rendererProbe.clusterTree` ? schema `additionalProperties:false` ??s0601 contract `f27-r6-blackbox-cluster-tree-20261025` awaiting_human?
- ????????????`hydratedAtMs=17:51:30` ??? 18:03 ? 17:54 ????????`ClusterTreeTrigger` 15/15 ?????
- ?????????/???? live?live ??? clusterTree ????????????????mapping-missing/birth ?????ReceiptDrawer/initializer ????ReceiptDrawer ? session-terminal ??????turnTrace aborted ????
- ??????????????
