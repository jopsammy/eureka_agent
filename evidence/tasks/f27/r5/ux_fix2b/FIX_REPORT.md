# f27 R5 · 第三批（2B）回合回放 / 浮窗拖拽 / z 序 / 崩溃 Guard 报告

- 日期：2026-10-24
- 角色：f27 R5 批次 2B group lead（主线程集成 / 验证 / 文档）
- 工作目录：`D:\eureka_agent`
- 权威规格：`test_reports/f27/r5/ux_fix/FIX_SPEC2.md` §A-1 / §E（2B 项）+ 本批人类指令
- 前序状态：`test_reports/f27/r5/ux_fix2/FIX_REPORT.md`（2A）
- 变更档：`.trae/documents/20261024_模块0_f27R5第三批回合回放与浮窗纪律.md`
- 约束遵守：纯渲染层；未改 `public/` / `.anchors/` / `.trae/specs/` / `current-note.md` / `start_dev.py`；未重启共享核（4096）/ 桥（8770）/ dev（5173 / CDP 9333）；无可见窗口；单次测试 ≤240s（runner 内建 deadline）；node 一律 Python subprocess 调用。

## 1. 叶任务 ID（`task` 工具返回，逐字）

| 叶 | 职责 | `task_id` | 写面 |
|---|---|---|---|
| LEAF-1 历史 / 回放 | `useClusterTurnHistory` 生产者、`summary`、归档行入口、Iso 回放分支、Panel 回放状态、回放测试 | `ses_e91cf38ecffen7oe72t278tw5r` | `hooks/useClusterTurnHistory.ts`（新）、`hooks/useRootTurnMeta.ts`、`ClusterTreeArchive.tsx`、`ClusterTreeIso.tsx`、`ClusterTreePanel.tsx`、`ClusterTreeReplay.r5b2.test.tsx`（新）、`ClusterTreeTurnMeta.r5b.test.tsx` |
| LEAF-2 拖拽 / Guard / z | PanelFrame 拖拽、拖拽记忆、Guard 墓碑、z 常量与断言、拖拽/G/z 测试 | `ses_e91cf10a1ffeHawWisGePkfcZ3` | `ClusterTreeTrigger.tsx`、`ClusterTreeHud.tsx`、`ClusterTreeDragGuard.r5b2.test.tsx`（新） |

Lead 集成写面：`ClusterTreeTrigger.tsx`（Host 接生产者 + 传 `archiveHistory`）、`services/subagent/turnArchive.ts`（根 id 交集修正）、`services/subagent/__tests__/R3TurnOrigin.r3.test.ts`（同根真实形态回归）、`vitest.config.ts`（2 文件单点登记）、活测脚本与截图。

## 2. 人类要求逐项

| # | 要求 | 结果 | 证据 |
|---|---|---|---|
| 1 | 回合切换必须在同一集群树面板内；归档行可进入只读回合树；返回归档不关面板；不新开面板 / 路由 | ✅ 同 `ClusterTreePanel` / 同 `ClusterTreeIso` stage：归档行 `查看该回合` → 快照 VM 在**同一 stage** 渲染只读 Canvas；顶栏归档 tab 保持 active；底栏 `返回归档`；`当前` 回 live；Esc 退回归档；`×` 仍关面板。无新面板 / 路由 / 新窗口 | `ClusterTreeReplay.r5b2` 3 个 UI 用例（9 passed）；锚 `[data-cluster-replay]` `[data-replay]` `[data-cluster-replay-nodes]` `[data-cluster-replay-enter]` `[data-cluster-replay-back]` |
| 2 | 紧凑无标签；全屏标签不回归 | ✅ compact live 0；fullscreen live 7（预算 ≤8） | live `compact_labels_zero_no_regress=0`、`fullscreen_labels_capped_8_no_regress=7` |
| 3 | 浮窗拖拽（顶栏空白区、clamp、按钮可用、内存记忆、最大化不拖） | ✅ 真实鼠标：默认 (178,52) → 拖到 (32,52) → clamp (32,32)；按钮按下+移动+他处释放不位移、点击仍生效；全屏 (0,0) 拖拽无效；退出回 (32,32)；重启面板回到记忆位置（模块内存） | live `drag_moves_panel` / `drag_clamp_top_left_32` / `button_pointer_does_not_drag` / `fullscreen_no_drag` / `position_restored_after_fullscreen`；单测 `ClusterTreeDragGuard.r5b2` 6 passed |
| 4 | z 序：集群树在 blackbox 上（panel 1250 / full 2000；卡 / 审阅 / 终止在卡之上） | ✅ 计算值 live：compact 1250、full 2000；单元用 1200 blackbox stub 证明 1250 > 1200、2000 > 1200；既有卡 1260 / 审阅 1300 / 终止 3000 链在代码注释固化 | live `z_compact_1250_above_blackbox` / `z_fullscreen_2000`；`ClusterTreeDragGuard.r5b2` z 用例 |
| 5 | 面板崩溃 Guard：紧凑墓碑 + 重试 / 关闭；不白屏 | ✅ error boundary 包住 Host；`[data-cluster-guard=tombstone]` 紧凑固定卡（非全屏遮罩），`重试` 重挂子树、`关闭` 走宿主关闭；无白屏 / 空覆盖层 | `ClusterTreeDragGuard.r5b2` Guard 用例（注入抛错 → 墓碑 → 翻转后重试恢复 → 关闭回调） |

## 3. 历史（真实，不伪造）

- 生产者：`useClusterTurnHistory`（模块级 `Map<sessionId, TurnArchiveRecord[]>`，**仅进程内存**，无 localStorage / 网络 / 落盘）。
- 追踪 `{rootInputId, vm, startedAt, summary}`（`summary` 新增于 `useRootTurnMeta`：最后一条 user 的 MAIN_TEXT 拼接）。
- 仅在**同会话、同根、rootInputId 真实变化**时，为**上一回合**调 `createTurnSnapshot({vm: prevVm, originInputId: prevOrigin, rootInputSummary: prevSummary, createdAt: prevStartedAt})`；前插、按 origin 去重、上限 20。
- **首挂载不合成**；rootInputId 变 null 视为诚实缺口（回来不补拍）；换会话清 prev（绝不跨会话快照）；`createdAt` 从不取 `Date.now()`。
- 宿主接线：`ClusterTreePanelHost` → `ClusterTreePanelShell archiveHistory={turnHistory}`（此前未传，已补）。
- UI 标注：归档头 `本会话内`（`data-archive-memory-scope`）；空态沿用锁定文案「历史回合尚未接入（当前仅显示本轮）」。

**真实缺陷（本批发现并修正）**：同一会话连续回合共享 `vm.rootId`（`buildClusterTree` 令根 `originInputId = rootInputId`），而 `buildTurnArchive` 的跨回合 fail-loud 交集把**根 id** 也算进去 ⇒ 第一笔真实历史就会抛 `TurnArchiveError`、面板崩溃。修正为 `intersectTurnIds` 排除会话根（业务子节点仍严格 0 交集），并新增 R3-1-06b（同根通过 + 业务子节点重叠仍抛）+ 回放同根端到端用例。**这是"实机历史"与"夹具历史"的关键差异，不做此修则 2B 一上线即崩。**

## 4. 回放（同面板只读）

- 归档行常驻 `查看该回合`（`data-cluster-replay-enter`），不依赖展开 / hover。
- 进入回放：`setReplay(record)` + `scene='archive'` + 清选中 / 确认；Iso 用 `scopeVm(record.snapshot, excludeIds)` + 重算 iso / layout，在同一 `PanelRoot` stage 渲染 `ClusterTreeCanvas`。
- 只读约束：`actions=undefined`（无终止 / 上级留言）、`onActivate` noop（不开实时卡片）、`confirmId=null`；Panel 在 `replay !== null` 时**不挂** `NodeDetailCard`；底栏换成 `回放 · 只读` + `返回归档`（不渲染实时统计 / 缩放 / 筛选）。
- 焦点 / 缩放 / 平移仍由 Canvas 内部提供；标签随快照 VM。
- 退出：`返回归档` → 列表；Esc → 列表（面板不关）；`当前` → live 并清回放；`×` 仍关面板。
- 无快照记录 ⇒ 不出现回放入口、不渲染回放 stage（不伪造回合）。

## 5. 拖拽 / z / Guard 实现要点

- **拖拽**：仅 `[data-cluster-drag-handle]`（Hud 顶栏）内、且不在 `button/a/input/textarea/select/[role=tab]/[role=button]/[data-no-drag]` 内、左键；`setPointerCapture`；按 `pointerId` 匹配 move/up；32px 视口 clamp（视口不足时上下界塌到 32）；模块级内存记忆 + resize 重新夹取；全屏（`body[data-fs]`）不下发内联几何、拖拽直接返回；退出全屏从记忆恢复。
- 锚：`data-cluster-drag-handle`、`data-cluster-drag-state`、`data-cluster-panel-pos`、`data-cluster-z`、`data-cluster-z-full`。
- **z 链**（代码常量单源）：blackbox 1200 < cluster panel 1250 < card 1260 < review drawer 1300 < termination 3000；全屏 2000（仍 > blackbox、< termination）。
- **Guard**：`ClusterPanelErrorBoundary` 包住 `ClusterTreePanelHost`；`getDerivedStateFromError` → 墓碑；`重试` = 清错误 + `retryKey+1` 强制重挂；`关闭` = 宿主关闭。锚：`data-cluster-guard` / `-retry` / `-close`。

## 6. 测试（通道 A）

| 项 | 日志 | 结果 |
|---|---|---|
| typecheck web (`tsgo`) | 本轮实测 stdout（exit 0, 4.2s） | **exit 0** |
| typecheck node (`tsgo`) | 本轮实测 stdout（exit 0, 1.7s） | **exit 0** |
| `ClusterTreeReplay.r5b2` | `logs/lead_b2b_replay2.log` | **1 file / 9 passed** |
| `ClusterTreeDragGuard.r5b2` | `logs/lead_b2b_drag.log`、`logs/leaf2_green_cluster_drag_guard.log` | **1 file / 6 passed**（RED：`logs/leaf2_red_cluster_drag_guard.log`，4 failed / 2 passed） |
| `R3TurnOrigin`（+R3-1-06b） | `logs/lead_b2b_r3.log` | **25 passed** |
| 回归 A（Trigger + R5VisualFidelity + R4Integration） | `logs/lead_b2b_reg1.log` | **31 passed** |
| 回归 B（R4ArchiveGovernance + Panel.f27b1 + R4CardJump） | `logs/lead_b2b_reg2.log` | **57 passed** |
| 回归 C（TurnMeta + R4Hud + R4LabelMotion） | `logs/lead_b2b_reg3.log` | **30 passed** |
| 叶侧 RED / 绿色日志 | `logs/leaf1_red_*`、`logs/leaf1_green_*`、`logs/leaf2_*` | 保留 |

先红后绿：叶 1 的 RED 为「模块/字段缺席（collect 期/断言失败）」；叶 2 的 RED 为「行为暂时禁用 ⇒ 4 failed」；本轮新增同根端到端用例的反事实断言 = 若把根计入交集，`buildTurnArchive` 必抛、面板锚点消失（`expect(() => expect(root).toBeNull()).toThrow()`）。

## 7. 活测（通道 B，CDP 9333 真实鼠标）

- 脚本：`test_reports/f27/r5/ux_fix2b/live_verify2b.py`；几何：`live_geometry2b.json` → **45 checks / 0 failed**。
- 截图：`shots/01_drag_moved.png`、`02_drag_clamp.png`、`03_fullscreen.png`、`04_compact_restored.png`、`05_archive.png`。
- 器械自检：面板锚点命中；顶栏拖拽热区命中 1 个（`data-cluster-drag-handle` 计数 = 1）；拖拽起点 `elementFromPoint` 确为空白（无 button 祖先）；会话选择用**内层 SessionItem 的真实 onClick**（外层 `.draggable-content` 是 drag handle，点它不会切会话——本轮实测发现的活测陷阱）；真实树 total 20、`origin=root_input`、`开始 19:47:37` 后才采样归档。
- 真实读数：compact 面板 `(178,52,760×513,z=1250)`、标签 0；拖动 `(-150,+0 clamp)` → `(32,52)`；clamp → `(32,32)`；按钮按下+移动+他处释放 ⇒ 不位移、不误触（fs 仍 false）；全屏 `(0,0,954×597,z=2000)`、标签 7、拖拽无效；退出 → `(32,32,z=1250)`；归档 tab active、`本会话内`、M0 `20 节点 / 20 点`、历史数 **0**（诚实空态）、无回放 stage、无伪造行；`返回当前` 与 `×` 正常。
- **未做实时回放**：本会话在面板存活期间未发生真实回合切换（未注入新提示词），归档历史为 0；因此不谎称"真实历史已 live 回放"。回放由单测覆盖：① 生产者真实切换 → 1 条真实快照（上一 VM / 上一 startedAt / 上一 summary）→ 归档行 → 同面板只读 stage；② 同会话共享 rootId 的真实形态端到端（无崩溃）。

## 8. 残余 / 未做 / 呈上级

1. **实时回放未做**：需要真实回合切换（发提示词 + LLM 运行）。本批按人类口径「synthetic history via test for replay」以单测覆盖；live 只验证了诚实空态与真实 M0。
2. **blackbox 面板当前未打开**：live 无法读其计算 z（记录 `null`）；1200 的上下关系由单测 stub 断言。若需强证据，可在开启 blackbox 后复跑本脚本（脚本已按存在即比较实现）。
3. **历史作用域**：面板存活期间观察到的切换；进程重启 / 从未开面板 ⇒ 空（UI 标注 `本会话内`，无持久化，符合要求）。
4. **Guard live 注入**：真实抛错会破坏 dev 会话，仅单测注入；墓碑与重试语义已机测。
5. **默认几何 vs clamp 的 16px 差**：默认 CSS `right:16`，而 clamp 边距 32 ⇒ 首次拖拽后右边界会收到 32。属规格（32px 边距）与默认 CSS 的既有差异，未改默认视觉；如需统一，可另批把默认 `right` 调为 32。
6. **会话选择陷阱（活测工艺）**：侧栏外层 `.draggable-content` 是 dnd drag handle，真实点击不会切会话；须点内层 `SessionItem` 行（本轮脚本已按此实现并在报告中留痕）。

## 9. 交付物

- 本报告：`test_reports/f27/r5/ux_fix2b/FIX_REPORT.md`
- 活测：`test_reports/f27/r5/ux_fix2b/{live_verify2b.py,live_geometry2b.json,shots/}`
- 测试证据：`test_reports/f27/r5/ux_fix2b/logs/`（lead_* + leaf1_* + leaf2_*）；临时 config/runner：`vitest.r5b2.config.ts`、`run_vitest2b.py`（仅证据侧，不改仓内配置之外的登记点）
- 变更档：`.trae/documents/20261024_模块0_f27R5第三批回合回放与浮窗纪律.md`（已回填结果）
- 未改：`public/`、`.anchors/`、`.trae/specs/`、`current-note.md`、`start_dev.py`；未重启核 / 桥 / dev。

## 10. 主线程独立复验（2026-10-24 22:4x）

- 5 files / **66 passed**（Detail / Replay / DragGuard / R4Hud / R4CardJump），`test_reports/f27/r5/ux_fix/logs/main2_verify_a.log`。
- Archive + Replay 2 files / **25 passed**（`main2_verify_archive.log`）。
- typecheck web / node **0 / 0**（`main3_verify_web.log` / `main3_verify_node.log`）。
- 2B live 复跑 **45 checks / 0 failed**：拖拽 (178,52)→(32,52)、clamp (32,32)、全屏 2000/禁拖、标签 7、归档空态、当前/关闭。
- 归档空态文案已改为「本会话内暂无历史回合（新回合开始后自动归档）」，避免把已实现的会话内存 producer 说成“未接入”；测试与 live 已同步。
- 2A 独立复跑曾选到 1 节点空会话（top meta 空、click_target null），登记为**探针样本不成立/当前不可判定**，非产品红；2A 组 20 节点 live 43/43 仍有效。
