# f30 · B6 · D5a-r2 呈裁摘要（新版，≤1 页）

> **一段话整体方案**：做一个 **Madoka 开关**（双图标滑块式：左=💬Chatbox，右=🚀Eureka；两模式下同位「全窗左上角」——左模式在左栏顶、顶栏模式在顶栏最左）。**拨向 Eureka** = 走既有启动链（Git Bash→核→API Server→模型→eureka agent）→ 满血落位 `/agents`；**拨向 Chatbox** = 瞬时落位 `/`、eureka 面整体不可达、后台机制不停。它**既是唯一 eureka 入口**（原左栏图标/顶栏 tab/火箭被它整体接管），**又是二元状态展示器**（滑块位置+图标点亮+色相，一眼可辨）。工作区「智能体」tab 退役，agent 管理面（新建/切换/设置/删除）折叠为会话栏头部 **AgentRow 一行**。全部细节见 [`D5a_r2_plan.md`](./D5a_r2_plan.md)；**设计图**：
> [`toggle_design/01_toggle_states.svg`](./toggle_design/01_toggle_states.svg)（两态+过渡+实尺寸+备选形态）· [`02_left_mode_placement.svg`](./toggle_design/02_left_mode_placement.svg)（左模式线框）· [`03_top_mode_placement.svg`](./toggle_design/03_top_mode_placement.svg)（顶栏线框）· [`04_session_bar.svg`](./toggle_design/04_session_bar.svg)（会话栏改写）· [`05_two_worlds_map.svg`](./toggle_design/05_two_worlds_map.svg)（两世界全图）

## 请整体确认（三选一，不再拆细题）

| 答法 | 含义 |
|---|---|
| **① 批准整体方案** | 按此执行 D5b（α 开关基座 → β 清理面 → γ 会话栏/管理面 → δ 验收） |
| **② 修正后批准** | 方向对但有修正点（请指明方向：如形态/位置/默认态/机制口径） |
| **③ 需重大调整** | 两世界模型或开关定位需要推翻重来（请指明） |

## 顺延推演出的决定（供你扫一眼防「微妙偏差」；每条挂原话依据）

1. **开关 = 一等公民**：双图标滑块（44×24，物理感：按压反馈 + 2-3px 过冲 + 220ms 弹性过渡）；备选形态 = 摇臂式（不拆分裁决，整体确认时可改口）。
2. **两世界模型**：拨向某侧 = 确保该态 + 落位该侧的家；**已在 Eureka 态再拨 Eureka 侧 = 直接回工作区（1 动作）**——无需恢复任何「智能体」图标。
3. **三入口清理保留**：左栏图标/顶栏 tab 移除（r1 U1/U2/U3a 沿用），页内「智能体」tab 改为 AgentRow（顺延呈现，不是简单删）。
4. **火箭退役**：`EurekaQuickStartButton` 的全部逻辑 = 开关 ON 侧过渡（启动链）；其顶栏挂点由开关接管。
5. **agent 管理面**：全部折叠进工作区会话栏 AgentRow（切换/新建/设置/删除）；聊天页顶栏 agent 名设置出口保留。
6. **Q4 核实结果**：① AgentModal 二型选择 → **保留**（code-agent 是在用机制：首启自动建 CherryClaw/Cherry Assistant + 同核链路，非未用残留）；② 任务日志跳会话 → **保留功能、接线开关**；③ NavigateTool `/agents` → **切干净**（显示层 + 主进程白名单，后者为写面扩张登记项）。
7. **关闭态口径**：eureka 面「用户不可达」；**核/桥/DB/调度不因拨动停止**（共享资源纪律；「深关」= 机制层后续，不做）。
8. **f26 对齐**：本开关 = f26「启闭拨动（WP4/WP6）」先行第一刀，按 f26 登记载波（`EurekaToggle`+`useToggleTransition`）实现；档位/演出/四层门控穷尽留 f26 W2（登记项，不另造拨动）。

**两个可翻转点**（如要改，属「②修正后批准」）：默认态 = OFF（chatbox；改 ON 一处）；关闭态机制口径（关≠停机制）。

## 依据指针（file:line 精要）

启动链 `EurekaQuickStartButton.tsx:141-169` · 开关载波/接口 `f26 topology §三 WP4/WP6` · 状态源 `store/index.ts:89-115`（persist/sync）+ `runtime.ts:28` · 守卫 `Router.tsx:58-59` · U6 全局挂载 `App.tsx:43` · 会话栏 `AgentSidePanel.tsx:22-58` · 火箭挂点 `TabContainer.tsx:286` · Q4 证据见 plan §7（`BaseService.ts:22-28`、`main/index.ts:299`、`assistant.ts:16` 等）。

## 未闭合项

① 人类整体确认（本页）；② f26/f29/f25 跨支线登记由主线落（plan §8）；③ 主进程写面扩张项（§7-③②）随批准一并授权或缓；④ i18n 新 key 与 D9/D10 避让登记；
⑤ D5b 执行时迁移动版本号防撞号。

---

*D5a-r2 brief · 2026-10-18 · 全量依据：[D5a_r2_plan.md](./D5a_r2_plan.md)（含 §0 意图对照表 / §10 自我审查表）· 设计图：[toggle_design/](./toggle_design/)*
