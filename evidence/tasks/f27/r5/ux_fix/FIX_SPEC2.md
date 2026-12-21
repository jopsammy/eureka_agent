# f27 R5 · 第二批（P1 + 人类 16 条）修复规格

> 人类 2026-10-24 第二批指令。P0 已闭合（`FIX_SPEC.md` / `FIX_REPORT.md`）；本批为 P1 与新增体验项。
> 约束不变：纯渲染层；不改 `public/`/schema/核/桥；不重启共享核/桥；无可见窗；单次测试 ≤5min；真实数据不可得时如实缺失，不写 `—`/不伪造。

## A. 第二批范围

| # | 要求 | 归属 |
|---|---|---|
| 1 | 回合切换永远在同一个集群树面板内（同一 stage，不新开面板/路由） | 2B |
| 2 | 紧凑态不常驻标签（保持） | 2A 验证 |
| 3 | 尺寸按钮文案 `全屏` / `紧凑`（默认紧凑） | 2A |
| 4 | 全屏态常驻标签过多 → 只保留分支根/异常/选中/hover，目标 ≤8（6 子会话约 4 个分支根） | 2A |
| 5 | 卡片：`时间`（运行时间）/`工具`（工具调用数）；`任务`=子会话第一条 user prompt；`汇报`=子→父投递信息；`上级`与`分支`去重 | 2A |
| 6 | 治理族收纳：治理 dock 分 Geass/Homura/GN-004 三族；0 也可见入口/空态，不伪造成员 | 2A |
| 7 | 左上品牌 `Eukaryon Control` | 2A |
| 8 | 顶部新增：开始时间、回合时间、回合工具数（真实源；运行中时间可走时） | 2A |
| 9 | 原 UI 悬停反馈：按钮/计数/立方体/标签有明确 hover 产物（参考 blackbox tooltip 思路） | 2A |
| 10 | 卡片文案：`原始任务`→`任务`；`给父级的汇报`→`汇报` | 2A |
| 11 | 长任务/汇报：预览截断+省略号；按钮`审阅详情`→右侧可滚动列，Markdown 渲染；不遮挡/不裁剪 | 2A |
| 12 | 终止界面：移出 Canvas World，fixed/portal 居中，最大高 80vh 可滚，不被 compact/fullscreen 裁剪；Esc/取消/确认可用 | 2A |
| 13 | 背景：环境底噪常驻（stopped 仍可见极淡渐变/粒子）；running 时增强；平滑过渡，reduced 关 | 2A |
| 14 | 点`跳转会话`后直接收起集群树面板 | 2A |
| 15 | 子会话复用：同 childSessionId 复用不得新增立方体，只改该节点运行态；不同 childSessionId 才是新节点（单测+说明） | 2A |
| 16 | 筛选标签统一 2 字：运行/阻塞/完成/终止/请求/未知；hover 解释“怎么才算该状态” | 2A |

## B. 数据源（真实优先）

- 根回合：`useRootTurnMeta(sessionId)` 从 messages store 取最后一条 user 消息：
  - `startedAt` = 该 user 消息 `createdAt`；
  - `endedAt` = 其后最后一条 assistant 消息 `updatedAt ?? createdAt`；
  - `turnMs` = running ? now - start : end - start（running 用 1s tick，卸载清）；
  - `toolCount` = 该 user 之后所有 `MessageBlockType.TOOL` 计数。
- 子节点：`useClusterChildDetail(childSessionId)`（仅选中时）经 `dbService.fetchMessages(buildAgentSessionTopicId(id), true)`：
  - `task` = 第一条 `role='user'` 消息的 `MAIN_TEXT` blocks 拼接（原始第一条提示词）；
  - `report` = 优先 `SubagentMessageBlock.decision`（子→父投递），否则最后一条 assistant `MAIN_TEXT`；
  - `tools` = 全部 `TOOL` blocks 计数；
  - `elapsedMs` = 第一条 user `createdAt` → 最后 assistant `updatedAt ?? createdAt`；running 则 now（1s tick）。
  - 读取失败/无数据：显式“未接入/读取失败”，不显示 `—` 行。
- 根/子工具计数、时间、任务/汇报均不得从 displayName/正则猜测；无法读取时缺失。
- `上级`：parent displayName；`分支`：仅 depth>1 且分支根名 ≠ 上级时显示；depth=1 不显示（与上级同义）。

## C. 交互/视觉

### C.1 顶部（40px）
- 左：`Eukaryon Control`。
- 中：`当前 / 归档` tab。
- 右：`开始 HH:MM:SS`、`回合 mm:ss`、`工具 N`、`全屏/紧凑`、`×`。
- 顶部信息随 running tick；无数据省略该项，不写 `—`。
- 悬停：每个控件 `title` 说明效果；按钮 hover 背景/描边；不新增装饰动画。

### C.2 全屏标签
- 紧凑：0 常驻（保持）。
- 全屏：只强制 **分支根**（root 的 depth1 子中每个 A/B/C/D 首个子）+ 异常 + 选中/hover；其余预算最多补至 **8**；不允许 20+ 标签铺满。
- 标签 hover 仍出卡；标签本身不拦截立方体点击。

### C.3 卡片
- 位置：优先**停靠右侧**（宽 340），不覆盖聚焦节点；紧凑态若宽度不足，浮动卡片避让聚焦节点（至少不盖住被选节点）。
- 字段顺序：`状态`、`上级`、`分支`（仅必要时）、`创建`、`时间`、`工具`；无源不渲染。
- `任务` 默认展开 2 行，末尾 `…`；`汇报` 折叠预览 1 行；均加 `审阅详情`。
- `审阅详情` 打开右侧列（宽 min(520, 46vw)，高 100%，可滚），Markdown 渲染真实 task/report；关闭回卡片；Esc 先关审阅再关卡。
- 卡片标题/状态与立方体选中态一致；不要重复 name 行。

### C.4 终止
- `TerminationModal` 用 `createPortal` 到 panel/body 顶层，`position:fixed`，居中，`max-height:80vh; overflow:auto`；z 高于卡片/审阅；backdrop 可选但必须可点取消。
- 从卡片进入；立方体无终止热区（已删）；compact/fullscreen 均不被 stage 裁剪。
- Esc/取消/确认后恢复卡片/焦点；关闭卡片时同时关确认（已要求）。

### C.5 治理
- 底栏 `治理 N` 始终显示（N=0 也显示，muted），点击打开 dock；dock 三族 Geass/Homura/GN-004 + unknown，各族计数/成员；0 显示“无成员”，不补假。
- dock 不遮挡顶部/底部；可滚动；Esc 关闭 dock 先于面板。

### C.6 背景/悬停/跳转
- 背景：`BackgroundFx` 在 current 始终挂载；CSS 变量 `--alive` 0..1，running>0 = 1，停止 = 0.25；粒子/线 opacity 随 `--alive` 平滑过渡；reduced 仍关。
- hover：立方体 lift/drop-shadow（已有）+ 标签/按钮 cursor/title；原 UI 按钮 hover 背景；无悬停产物 = 缺陷。
- `跳转会话`：`onNavigate` 成功后调用 `onClose` 收起面板；不关闭会话/不丢状态。

### C.7 复用检查
- 单测：同一 `childSessionId` 在 `delegatedSessions` 中状态 running→succeeded，`buildHostClusterTree` 节点数不变、同节点 state 变；不同 `childSessionId` 才新增节点。
- 说明真实调度语义：同 child id = 同一立方体状态变化；新 child id = 新立方体；不得用 ref/displayName 合并不同 id。

## D. 测试

- 先红后绿：卡片时间/工具、任务/汇报、审阅详情、终止 portal、治理 0、顶部三项、标签上限、背景 alive、跳转收起、复用单测。
- 更新受影响测试：R4Hud/R4CardJump/R4Integration/R5VisualFidelity/R4LabelMotion/ClusterTreeTrigger/R4ArchiveGovernance；新增 `ClusterTreeDetail`/`ClusterTreeTurnMeta` 测试。
- 通道 A：typecheck web/node 0；renderer 相关逐文件。
- 通道 B：CDP 9333 真实点击卡片→读时间/工具/任务/汇报→点审阅详情→右侧列可见+滚动+Markdown 元素；终止→fixed 居中+不裁剪；治理 chip 0 可见→dock 三族；全屏标签数 ≤8；背景 `data-alive`/opacity；跳转后面板消失。
- 器械自检：卡片/审阅/终止节点命中数、elementFromPoint、pointer target；不成立判不可判定。

## E. 不做
- 历史回合生产/回放（2B；本批不写）；浮窗拖拽/z 序/Guard（2B）。
- 不伪造治理成员、工具数、耗时、报告、任务。
