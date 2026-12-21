# R5-01..R5-26 收口矩阵（2026-10-25）

> 结论：**26 条均有实现与至少一层证据**；通道 B 已覆盖历史/多回合/reload/悬停/卡片/空态；终止类有通道 A（主进程/动作/portal/回执）与真实短路腿 live。
> 设计分叉残留：`R5-22` 的聊天 `[治理回传]` 仍是真实 user 消息、按插入时序显示；集群树已按同回合分类。人类已选择保持当前，不新增 submission↔message 契约。

| ID | 状态 | 实现/证据 |
|---|---|---|
| R5-01 | 闭合 | 历史从消息边界 + `sessions.created_at` 重算；reload 后 archive 仍 2 行（origin 一致）；模块12 `turnTimeline` 测试 |
| R5-02 | 闭合 | 真实两回合（7/11 节点历史）+ reload 后保持；`reload_check.py` 证据 |
| R5-03 | 闭合 | full+card safeRight=360；1280×900 节点中心 459.8 vs 安全区中心 460；`R2C1DetailSafe` |
| R5-04 | 闭合 | TerminationModal 沙色/纸色；确认按钮红；`R2TerminationAtomic` |
| R5-05 | 闭合 | 默认 scope=node；含下级为次选；`NodeActionPanel` 逻辑 |
| R5-06 | 闭合 | 四理由（方向/计划/其他/无）；`TerminationModal`/`R2TerminationAtomic` |
| R5-07 | 闭合 | 非 running/spawning/settling/blocked 禁止终止；Card 逻辑 |
| R5-08 | 闭合 | compact 288px 小卡 / full 360px 右列；R4CardJump/C1 |
| R5-09 | 闭合 | 单一「详情」入口；任务/汇报全文；R4CardJump |
| R5-10 | 闭合 | 最后工具单行 ellipsis；root card live 显示；R4CardJump |
| R5-11 | 闭合（理由/暗号） | note/reasonCode 进父 task 结果；父 user 增量 0；`lastTool` 不进父块（未动 public） |
| R5-12 | 闭合 | portal 回执：沙色、X/Esc/按钮关闭；ReceiptDrawer + 测试 |
| R5-13 | 闭合（通道A） | 治理成员仓储「详情/跳转/终止」；`R5GovernanceActions` 1/1 |
| R5-14 | 闭合（代码） | scene=archive 时 `setGovOpen(false)`；Panel 逻辑 |
| R5-15 | 闭合 | 筛选 title 无「点击筛选」；HudMeta |
| R5-16 | 闭合 | 空回合/不足 1s 不显示 00:00；live 验证 |
| R5-17 | 闭合 | 工时 = root + child spans；`updated_at` 投影；workTime |
| R5-18 | 闭合 | hover 卡移除节点原生 title；live hoverCard=true/card=false/labelTitle=0 |
| R5-19 | 闭合 | hover 150ms 淡入/淡出 + 退出延迟；R2-D |
| R5-20 | 闭合 | 卡片 180ms 进场；R4CardJump |
| R5-21 | 闭合（条件满足） | 962×601 真实 DOM 5/7（members=7, DOM=5, 可见=5，碰撞非遮挡）；用户“5 个也可”= 条件接受；不硬凑 7 |
| R5-22 | 闭合（人类裁决） | 树历史排除 `[治理回传]`/治理族同回合；reload 验证；聊天 notice 保持同回合通知、按真实插入位置显示；不新增 submission↔message 契约 |
| R5-23 | 闭合 | 新节点 700ms growth/fresh + rail；Canvas 逻辑 |
| R5-24 | 闭合 | running/spawning 空态「正在链接拟态神经网络集群…」；Card 逻辑 |
| R5-25 | 闭合 | compact 9.5/full 10.5；full 内容高度收口（bottom auto + max-height）；R4CardJump |
| R5-26 | 闭合 | 真实 sliced-E mono/currentColor SVG；R4Hud |

## 验证总账（第一轮 26 条）
- module12：tsc 0 / build 0 / vitest 7 files 86 tests
- cherry：typecheck web/node 0；electron-vite build 0
- browser：14 files / 149 tests
- live：archive 2 行、reload 保持、full/compact 卡片、hover 单卡、lastTool、00:00 消失、真实 logo

## 2026-10-25 B1 修正
- 问题：根卡 `useClusterChildDetail` 取全会话首 user/末 assistant，多回合混卡。
- 修正：`originInputId` + Trigger 当前回合 boundary；`ClusterTreeDetail` 10/10（含反事实）。

## 2026-10-25 R5 第二轮九项
- 详见 `R5_ROUND2_MATRIX.md`。
- 1 终止理由：短路腿 live 父 task 结果含 `LIVE-REASON-9f2c`；治理/回退腿 A 层测试。
- 2 紧凑详情：drawer meta/footer；live archive 卡抽屉验证。
- 3 环绕弧：orbit delay 稳定；单测；live 采样见证据说明。
- 4 归档详情：M0 live / M1/M2 测试。
- 5 一致性：共享 NodeDetailCard；终止事实事件修复 running 残留。
- 6 耗时：live 验证。
- 7 工时：运行中 00:33/00:51；终止事实事件 confirmedAt 冻结；复验中。
- 8 筛选：live title 验证。
- 9 拓扑：三工作流并行；GN-004 组级警示。

回归：module12 96；browser 16 files / 182；main 14；U0 10；typecheck web/node、module12 tsc/build、electron-vite build 全 0。
残余：R5-21 条件接受；cherry Trigger 宿主 shell 结构 backlog 不阻活测。


## 2026-10-25 GN-004 复审后的更正（以本段为准）

- GN-004 结论：阻断（SB-B 假闭合证据），主因是本轮 #5/#7 的终止后状态/工时 live 证据反证 + 矩阵损坏 + 过度声称 live。
- 已修：终止成功后由 `useClusterTreeActions` 发 `eureka:cluster-terminal` 宿主事实事件；Trigger 以 `terminalFacts` 覆盖 VM 状态、childActive、work span endedAt，并写入 `sessionStorage` 防 reload 丢失。
- 已验：hook `R2-09` 12/12；终端事件消费后节点 cancelled、HUD terminated、工时冻结（手工事件用正确 UTC 复算）；typecheck web/node 0。
- 未完成/不可判定：真实治理首停腿 live、orbit live 采样、M1/M2 归档卡内容 live；不冒充已证。
- 证据修正：`R5_ROUND2_MATRIX.md` 已重写 UTF-8；`R5_CLOSURE_MATRIX.md` 已重写；`ClusterTreeTurnMeta.r5b.test.tsx` 的 formatDuration(0)=null 已登记。
- 当前人类活测：可做观感/终止/归档/工时，但 #7 终止冻结需现场确认（本次修复后尚未再做一次完整真实动作）。
