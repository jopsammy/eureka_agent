# debug-blackbox-bringup-flash

## 会话信息
- sessionId: blackbox-bringup-flash
- 症状（人类 2026-09-20 反馈 + 对上一轮静态归因的否决）：
  - S1 启动演出卡死不退——上轮静态归因 = WCH 惰性→UNKNOWN→alive 永假。**人类存疑，要求运行时确证**；并指示「启动演出不应该有 watcher」。
  - S2 会话框打个字 → blackbox 瞬间一闪而过弹出大量东西 → 瞬间回静默，无持续瀑布。**上轮归因（面板点击外关闭）被人类明确否决**，须重归因。
- 环境：dev（Electron + Vite 5173 + 核 4096 + 桥接 8770 + CDP 9333）。
- 状态: [OPEN]（待人类复验后关闭）

## 假设清单（可证伪）
| # | 假设 | 结论 |
|---|------|------|
| H1 | 演出卡死 = WCH 探针未启用 → 链面 UNKNOWN → alive 恒假 | **证实**（自然实验，见 §证据 E4） |
| H2 | 卡死/闪烁主因 = KRL 惰性（核空闲拒连 FAILED） | 证伪（观察窗内 KRL 恒 ACTIVE，E1/E4） |
| H3 | DEV 快照拉取失败 → 永远 PENDING | 证伪（DEV=ACTIVE 2ms，E1） |
| H4 | 打字触发全局快捷键误判 → 布局翻转 → 重挂 | 证伪（打字 4s 观察窗零黑盒 DOM 事件，E2；useShortcut 为组合键配置） |
| H5 | AgentPage 早退分支闪断 → 无 Navbar 树 | 证伪（navbar 身份 4s 稳定，E2） |
| H6 | （对照）DOM 未重挂仅态翻转 | 部分证实（打字路径成立；但闪现另有触发，见 H8） |
| H7 | 双 .agent-navbar = 页面双挂载 | 证伪（nav-1 = AgentChat 内部既有的 chat navbar，父链在内容区，非重复挂载，E2） |
| H8 | 模块10 dist 变动 → vite HMR 热替换 BlackboxCorner → 演出重弹 | **证实**（受控实验红侧，E3；与用户打字时 agent 会话并行 rebuild dist 的时段吻合） |

## 证据记录
- **E1（Phase 1 快照）**：processBus 全绿（APP ACTIVE/KRL ACTIVE 8ms/BRG IDLE/RND ACTIVE/WCH ACTIVE RUNNING/DEV ACTIVE 2ms）；dist md5 = 修复批 `030e6216…`；bringup 已收束。⇒ H2/H3 证伪；WCH 当下 ACTIVE（本会话 watcher 已建）。
- **E2（Phase 2 打字复现，新构建）**：真实按键序列（keydown+input+keyup）写入会话框 'x' → 4s 内 MutationObserver 零事件、navbar 身份标记稳定、bbAll 恒 1、无 bringup。⇒ **打字本身与黑盒 DOM 零交互**，H4/H5 证伪；nav-1 定性为 AgentChat 内部 navbar（H7 证伪）。
- **E3（Phase 3 受控实验，红侧）**：字节级重写 dist/index.js（内容不变仅触发 watcher）→ **页面未整页 reload（marker 存活）但 BlackboxCorner 被 HMR 热替换重挂 → 演出重现**（t+1s bringup=true，t+3s 收束消失）。⇒ H8 证实：**「一闪而过弹出大量东西然后回静默」的完整复现，触发条件 = 模块10 dist 任何写入**。日志侧印证：app.log 中 module-top 簇（19:08/19:09/19:10/19:14/20:00/20:07/20:08/20:33×2/20:35/20:43/20:45/20:47）= agent 会话（sessionRing 批 + 启动演出修复批 + GN-004 复跑）反复 rebuild dist 的时段，与用户在会话框打字的时段重合——**打字是相关不是因果**。
- **E4（卡死自然实验）**：watcher 构建时刻（app.log「ide-panel root watcher started」）与各轮演出收束对照——18:13:06 轮（watcher 18:26:26 才建）：**bbNodes=2 在 t+5s 仍持位（卡死实证）**；19:08+ 各轮（watcher 18:37:49 已建，WCH=ACTIVE）：bbNodes 2→1（1.5-5s 内自收束）。同旧构建、唯一变量 = watcher 是否已建。⇒ H1 证实。
- **E5（Phase 4 绿侧，修复后）**：同 E3 法重写 dist → 守卫键 `eureka.blackbox.bringup.done.v1=1` 在位 → **8s 全程 bringup=false（未重弹）**；marker 存活（同页 HMR）。⇒ 修复生效，红绿对照闭合。
- **E6（回归）**：模块10 139/139 + tsc 0 + build；dist md5 终态 `42BC467C52BFE2FDC46A6B3FA3F5FC9C`。
- 现场清理：观察器已拆 / navbar 标记已除 / 输入框残留 'x' 已清（bb_debug_cleanup.py 实证）。

## 结论
- **S1（卡死）根因 = H1**：冷启动 watcher 未建 → WCH 链面 UNKNOWN → 旧 alive 判定永假且收束监听无 UNKNOWN 出路 → 演出永不自退。人类存疑合理——上一轮只有静态推演；本轮以自然实验（E4）钉死。**修复按人类指令执行：演出成员集移除 WCH**（BRINGUP_ORDER = 链序去 WCH + DEV；链面/面板面不动）。
- **S2（一闪而过）根因 = H8**：模块10 dist 被并行 agent 会话反复 rebuild → vite HMR 热替换 → 演出重弹。与打字无关（E2/E3 双向证明）。**上轮「点击外关闭」归因错误**（点击外关闭确是旧面板行为，但非本症状成因——用户否决正确）。**修复 = 渲染会话单次守卫**（sessionStorage 键，app 重启自然清零、冷启动演出不受影响；HMR/刷新/optimizer reload 不再重弹）。
- S2 附带说明：「无持续瀑布」在空闲期是 I2（空闲即静止）的正确行为；瀑布存在于面板 EVENT FLOW 区且仅在真实事件流动时刷（面板现已可拖动保持可见）。
- 开发期特性提示：dist rebuild 的 HMR 重挂仍会重置面板开合状态（open state 在组件内）——生产无 HMR 不受影响；如需 dev 期面板跨 rebuild 保持，属后续增强（未实施）。

## 修复落点
- `shared/spatialOrder.ts`：BRINGUP_ORDER 去除 WCH（人类指令）。
- `ui/bringupModel.ts`：chainReady 分母改从 BRINGUP_ORDER_EXCLUDING_DEV 派生（4）。
- `ui/BlackboxCorner.tsx`：渲染会话单次守卫（sessionStorage）+ 收束路径标记；顺手闭合 GN-004 OB-3 遗留注释。
- 测试：spatialOrder.test / bringupModel.test 适配 + 慢情形改 KRL 承担 + 新增「WCH 帧被忽略」断言。

## 流程教训（第四次复刻，升级登记）
同消息对同一文件的两个 SearchReplace 并行提交：两个均报成功、其一未落盘（本轮三次命中：bringupModel.test ×1、spatialOrder.test ×1、bringupModel.ts ×1）。**对同一文件的多处修改必须逐消息串行 + 每次落盘后立即 grep 实证**——本轮全部以 grep 抓回重放后全绿。
