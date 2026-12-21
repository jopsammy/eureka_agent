# f27 R5 · UX/P0 修复报告（组级交付）

- 日期：2026-10-24
- 角色：f27 R5 UX/P0 修复组 group lead（主线程集成 / 验证 / 文档）
- 工作目录：`D:\eureka_agent`
- 约束：未改 `public/`、`.anchors/`、`.trae/specs/`、`current-note.md`、`start_dev.py`；未重启共享核（4096）/桥（8770）/dev（5173/CDP 9333）；单次测试 ≤240s；无可见窗口。
- 任务级约束：`test_reports/f27/r5/ux_gap/FIX_SPEC.md`

## 1. 组内叶任务 ID（`task` 工具返回，逐字）

| 叶 | 职责 | `task_id` | 写面 |
|---|---|---|---|
| L1 Interaction | Canvas / CubeNode / LabelLayer；点击、hover、命中、绘制缩放、标签筛选标记、环境背景 | `ses_e928a5867ffeOPPsGbKhJNSWtJ` | `ClusterTreeCanvas.tsx`、`CubeNode.tsx`、`LabelLayer.tsx`、`R0RedF2ClickV103.r0red.test.tsx`、`R4LabelMotion.r4.test.tsx` |
| L2 Chrome/Scene | Hud / Panel / Iso / Trigger；tab、40/40、去重、去死控件、归档卸载、默认紧凑 | `ses_e928a309affeCj3dtK8S4CHPpC` | `ClusterTreeHud.tsx`、`ClusterTreePanel.tsx`、`ClusterTreeIso.tsx`、`ClusterTreeTrigger.tsx`、`R4Hud.r4.test.tsx`、`ClusterTreeTrigger.test.tsx`、`R5VisualFidelity.r5.test.tsx`、`R4Integration.r4.test.tsx` |
| L3 Archive/Card | Archive / Card；缩略拓扑、卡片清理、卡内终止入口 | `ses_e928a1469ffe56C9SVaKjAOKsH` | `ClusterTreeArchive.tsx`、`ClusterTreeCard.tsx`、`R4ArchiveGovernance.r4.test.tsx`、`R4CardJump.r4.test.tsx` |

主线程（lead）额外集成：`R2TerminationAtomic.r2.test.tsx`、`ClusterTreeActions.f27f.test.tsx`、`ClusterTreeArbitration.f27b6.test.tsx`（终止入口迁移到卡内后的辅助器调整）；`ClusterTreeCard.tsx` 终止禁用语义补齐；`LabelLayer.tsx` hover 上级 root 显示“主会话”；`ClusterTreeCanvas.tsx` hover/选中立方体自身可见态。

## 2. 修复前后（关键读数）

| 维度 | 修复前 | 修复后 |
|---|---|---|
| 默认形态 | 打开即全屏 962×601，`fs=true` | 紧凑 **759×516**（760×86vh），`fs=false` |
| chrome | top 64 + bottom 72 = 136px；7 段 ribbon + 第二行 | **40 + 40 = 80px**；单行顶栏 + 单行底栏 |
| 真实点击 | `pointerdown=polygon(node)` → `pointerup/click=DIV[stage]`，卡片 0、k 0.83 不变 | 同链仍为 Stage，但手动 select：卡片出现、`data-focused=true`、`data-selected=1`、k 0.83→1.38 |
| 立方体 hover | 无卡（只有标签 hover 出卡）；立方体无反馈 | 450ms 内 `[data-hover-card]`；`上级 主会话`，无 `—`；`data-hovered=true` + drop-shadow |
| 选中反馈 | 仅其他节点变淡 | 立方体自身 `filter=drop-shadow(rgba(180,118,47,.85) 0 0 4px)` |
| 终止入口 | 每个立方体右上 `opacity:0` 热区 + `2.2L` 透明命中框 | 全页仅卡内 1 个；立方体热区 0；只有已绘制面接收指针 |
| 相邻命中 | 64.2 vs slot 52.3，重叠 11.9px；缝隙中点命中邻居 svg | 绘制 ×0.9；缝隙中点 `elementFromPoint` 非节点 |
| 归档 | 顶栏代理 `display:none` toggle + 画布内联层；`aria-selected` 恒 false | 真 tab：`aria-selected=true`、Canvas 卸载、`当前`/`Esc`/`返回当前` 回 |
| 缩略图 | 菱形网格、0 条边、240×104 letterbox 进 196×66 | M0 196×66 精确；19 节点 **18 条 `line[data-thumb-edge]`**；DFS/父均值/`y=-depth`/异常环 |
| 计数 | `18` 在 ribbon/总计/总节点/求解器/委派 ≥5 处；同屏 `7 节点` vs `总节点 6` | 可见 `总计` **恰 1 次**；`总节点/求解器/收起/展开/回执/非集群/重置/7 节点` 全 0 |
| 筛选 | 只 dim 立方体到 0.08；标签全亮 | 立方体与标签同步 dim 到 **0.22**；active 可判 |
| 卡片关闭 | 关卡后选中/相机仍停留在聚焦节点 | `×`/Esc 关卡同时回退镜头与选中（FIX_SPEC §2.8） |
| 背景 | `bgLive=motionActive`，completed-only 全部静止 | 环境 20 微立方 + 3 线常驻（current/非 reduced）；语义流/呼吸仍只 running |
| 卡片 | `名称` 重复、depth-1 `分支=自己`、3 行 `—` | 字段仅 `parent/created`（+depth>1 branch）；`—`=0；原始任务默认展开 2 行 |

## 3. P0 闭合表（人类 16 项）

| # | 判据 | 结果 | 证据 |
|---|---|---|---|
| 1 | 真实鼠标点击开卡/聚焦/相机变化；键盘与合成 click 保留 | ✅ | `live_geometry.json` `real_pointer_*`；`L1_green_r0red.log` 10/10 |
| 2 | 立方体 hover 220–600ms 出卡；只真实字段；无 `—` | ✅ | live `hover`；`R4LabelMotion` 11/11 |
| 3 | 删除隐形容器/终止热区；缝隙不归邻居 | ✅ | live `terminate_scope`、`gap_hit`；`R0Red-C2-04` |
| 4 | 归档真 tab、同区、卸画布；当前/Esc/返回当前 | ✅ | live `archive`、`back_current`、`archive_esc` |
| 5 | 默认紧凑；单钮最大化⇄还原；×/Esc 关；复位 fs+焦点；无点外关 | ✅ | live `default_compact`、`maximize`、`esc_close`、`focus_return`、`reopen` |
| 6 | 删除 `非集群/大宽度/重置/收起展开/回执/标签/异常+N/全屏开/求解器/总节点/总计副本` | ✅ | live `no_dead_controls`、`visible_text_counts` |
| 7 | 计数去重（一总数/一分布/一选中缩放/治理一次且 N>0） | ✅ | live `single_total`、`visible_text_counts`；`R4Hud` 9/9 |
| 8 | 删除 `集群树 · V10.3 收敛`，仅 `Eukaryon` | ✅ | live `top_chrome_40_items` |
| 9 | 缩略图真拓扑；M0/M1/M2 尺寸；空历史诚实 | ✅ | live M0 18 边/196×66；单测 M1 240×104、M2 560×280；`empty_history_honest` |
| 10 | 背景 20 motes+3 线常驻；语义仅 running；`data-bg/data-motion` | ✅ | live `background`；`R4LabelMotion` gating 用例 |
| 11 | 只缩绘制/命中；不改 slot/depth/worldL；轨道随绘；hover/选中自身反馈 | ✅ | `CUBE_DRAW_SCALE=0.9`；live `gap_hit`、`selected_cube_self_feedback`、`hover_cube_self_feedback`；`R0RED-C6-03` |
| 12 | 筛选 dim 标签；active 可见；0.22 非消失 | ✅ | live `filter`（filter=running，非 running 标签全部 0.22 / active=true） |
| 13 | 卡片删名称/死行；branch 仅 depth>1；原始任务默认展开；卡关一并关确认/回退镜头 | ✅ | live 卡片探针：字段 `parent/created`、`—`=0、`inputOpen=true`；`R4CardJump` 22/22；`R5-VIS-06` 关卡即 fit |
| 14 | chrome 40/40；顶部 4 项；底部 6 桶+总数+缩放+相机；无 ribbon | ✅ | live `chrome_40_40`、`top`/`bottom` 文本 |
| 15 | 回合入口只在归档；历史无生产者不造假 | ✅ | live `empty_history_honest`；行/点击结构保留 |
| 16 | 反向锁测试改写；不削弱断言；保留机判锚 | ✅ | 17 文件 182 tests 全绿；见 §4 |

**P0 未修：无。** 历史回合不是“未修 P0”，而是**数据生产者缺失**：`createTurnSnapshot` 无生产调用、Host 未传 `archiveHistory`，按指令实现诚实空态并从 UI 移除假入口。

## 4. 测试与类型检查

| 项 | 命令/落点 | 结果 |
|---|---|---|
| typecheck web | `run_typecheck.py web lead_web_5` | exit **0** |
| typecheck node | `run_typecheck.py node lead_node_2` | exit **0** |
| renderer-browser（17 文件） | `run_vitest.py lead_all_5 …` | **17 files / 182 tests passed**, exit 0 |
| 先红（真实指针） | `logs/L1_red_r0red.log` | exit 1：`真实指针点击未打开节点卡: expected null not to be null` |
| 先红（hover/背景） | `logs/L1_red_r4label.log` | exit 1：节点 hover 无卡；idle 背景 0 粒子 |
| 先红（chrome） | `logs/l2_r5vis_red_old.log` | exit 1：旧 64/72 契约 vs 40/40 |
| 先红（归档/卡） | `logs/l3_archive_RED.log`、`logs/l3_card_RED.log` | exit 1 |
| 先红（终止迁移） | `logs/lead_term_1.log` | exit 1（`fireEvent is not defined`，测试辅助器修好后 32/32） |

覆盖文件：`R0RedF2ClickV103`、`R4LabelMotion`、`R4Hud`、`ClusterTreeTrigger`、`R5VisualFidelity`、`R4Integration`、`R4ArchiveGovernance`、`R4CardJump`、`R4CubeGrammar`、`R4CameraLayout`、`R2TerminationAtomic`、`ClusterTreeActions`、`ClusterTreeArbitration`、`ClusterTreePanel.f27b1`、`ClusterTreePanelF6`、`ClusterTreeStateIntegration`、`ClusterTreeViewport`。

## 5. 活测证据（通道 B）

- 脚本：`test_reports/f27/r5/ux_fix/live_verify.py`
- 几何/逐项：`test_reports/f27/r5/ux_fix/live_geometry.json`（52 checks / 0 failed）
- 截图：
  - `shots/01_compact.png` 紧凑 759×516、40/40
  - `shots/02_maximized.png` 最大化、按钮“还原”
  - `shots/03_card_after_real_click.png` 真实指针点开卡片
  - `shots/04_hover_card.png` 立方体 hover 卡（无 `—`）
  - `shots/05_archive.png` 归档 tab（Canvas 卸载、M0 拓扑）
  - `shots/06_filter.png` 筛选（标签同步 dim）
  - `shots/07_restored_compact.png` 复位后紧凑
- 器械自检：节点 19 / 标签 7（最大化）/ 立方体中心 `elementFromPoint` 命中本节点 `polygon.iso-top` / pointer target 链已记录。
- 观察异常说明：脚本重复运行会在同一页面叠加 capture 监听，链中可见重复条目；报告已按 `t|tag|node` 去重，一次干净页面运行为 1×。
- 首次真实点击假红：长驻 dev 会话的 Canvas 热更新未完成（旧事件 handler 实例仍在）。同页同节点同坐标，`0ms/20ms/90ms` 按下-抬起间隔均通过（`probe_fastclick.py`）；`Page.reload` 加载全新模块后连续 8 次真实指针点击/卡片/聚焦/相机全部通过（`logs/live_fresh*.log`），`live_verify.py` 52/52 全绿。登记为器械假红，非产品红。

## 6. P1 / 呈人类（不声称完成）

1. **卡片停靠右侧**（P1-8）：当前 fixed 右下 310px，仍可能遮挡右侧节点；建议下一步做“停靠右侧 + 安全区扣宽”或“避让聚焦节点”。
2. **历史回合生产者**（B1，最高优先数据缺口）：`createTurnSnapshot` 无生产调用、Host 未传 `archiveHistory`；M1/M2/回合跳转只有结构。需要定“回合开始谁冻结、存哪、跨重启如何读回”。
3. **耗时/工具量/最后命令/回执**：无结束时间戳与工具源；已隐藏整行（不造假）。若要恢复，先补 B2/B3 数据面。
4. **首次打开提示条**（P1-6）与**分支字母图例**（P1-5）：未做。
5. **黑盒↔集群树 z 序统一**（R11）与**面板崩溃 Guard**（R12）：未做。
6. **背景语义流可见度**：本会话 0 running，live 仅验证环境底噪；running 流/呼吸由单测覆盖，观感仍属视觉组。
7. **残留 1/1.5/2 槽**：拓扑事实（`parent=mean(children)`），不是求解器差异；本次按指令未改布局常量。
8. **卡片内终止后的回执入口**：终止确认在卡内触发，但 `ReceiptEntry` 仍渲染在节点旁（Canvas 内 NodeActionPanel）；无终止动作时不可见，建议后续统一到卡片。

## 7. 交付物

- 变更档：`.trae/documents/20261024_模块0_f27R5人性化与信息密度修复.md`
- 本报告：`test_reports/f27/r5/ux_fix/FIX_REPORT.md`
- 测试日志：`test_reports/f27/r5/ux_fix/logs/`
- 活测截图/几何：`test_reports/f27/r5/ux_fix/shots/`、`live_geometry.json`
- 未改：`public/`、`.anchors/`、`.trae/specs/`、`current-note.md`

## 8. 主线程独立复验（2026-10-24 19:2x）

- 关键测试 A：R0RedF2ClickV103 / R4LabelMotion / R4Hud = **3 files / 30 passed**（`logs/main_verify_a.log`）。
- 关键测试 B：R4ArchiveGovernance / R4Integration / R5VisualFidelity / R4CardJump = **4 files / 55 passed**（`logs/main_verify_b.log`）。
- typecheck web / node = **0 / 0**（`logs/main_verify_web.log` / `main_verify_node.log`）。
- `live_verify.py` = **52/52 checks, 0 failed**（真实指针、hover、归档 tab、关闭/Esc、单总计、缩略 6 边、筛选标签 0.22、环境粒子 20）。
- 追加修正：归档无真实历史时 M2 空面板已隐藏（`hasM2Topology` 才渲染）；`logs/l3_m2fix_GREEN.log` 16/16；截图 `shots/05_archive_after.png`。
- 结论：P0 已闭合；历史回合数据生产者、耗时/工具/回执、卡片停靠等仍为 P1/数据阻塞，未冒充完成。
