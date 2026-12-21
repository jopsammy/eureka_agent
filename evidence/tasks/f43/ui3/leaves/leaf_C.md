# f43 UI 叶 C · 预热呼吸灯（Prewarm Beacon）规格

> 状态：设计稿（未实现）。范围：chatbox 右下角的预热状态表达；不改任何代码 / 配置 / 进程。
> 依据：`EurekaRuntimeManager` 的 `prewarm_started / prewarm_step / prewarm_done|degraded|skipped`、`RuntimeHandle.steps`、`useMadokaMode.derivePrewarmIndicator`、`window.api.eurekaRuntime.status()/events()`、`InputbarCore` 的输入卡布局、`chatbox_ready` 首屏门。
> 一句话立场：**预热是后台维护，不是前台仪式。** 主视图只允许存在一个 10px 的点；文字只在 hover/focus 时出现。

---

## 0. 不可违反的五条

1. **主视图无字**：点本身不承载文字、百分比、阶段名、错误码。
2. **只展示已到达事实**：不按时间推算、不按“看起来快了”补进度、不补绿。
3. **不遮挡、不拦截、不阻塞**：输入框、发送键、消息点击不被这个点挡住；预热期间照常聊天、照常发送。
4. **状态可消失**：预热成功后绿灯短暂停留、整灯淡出并从 DOM 卸载，不留幽灵。
5. **绿色 = 资源就绪，不是“已进入 eureka”**：进入 eureka 仍由左上开关与 landing 演出决定，二者不混。

---

## 1. 状态机（冻结状态 + 视觉 + 文案 + 停留）

保留现有 `data-prewarm` 五值：`idle / prewarming / prewarmed / degraded / blocked`。`failed` 不新增第六个 `data-prewarm` 值，作为 `degraded` 的 **tone**（`data-prewarm-tone="failed"`）表达；原因见 §9 裁决点 3。

| 状态 | 触发（唯一事实源） | 主视图视觉 | 主视图文案 | 停留 | 转出 |
|---|---|---|---|---|---|
| `idle` | 无进行中的预热；或预热已在挂载前完成；或已淡出 | 不显示，0×0，DOM 不存在 | 无 | — | 观察到新的 `prewarming` |
| `prewarming` | `status().state === 'prewarming'` | 10px 黄点 + 5px 软光晕，慢呼吸 | 无 | 直到终态 | `prewarmed/ready` → 绿；`degraded/failed` → 琥珀；`blocked` → 红 |
| `prewarmed` | **本次挂载内亲眼看到** `prewarming → prewarmed/ready` | 10px 绿点，无缩放，一次柔和收光 | 无 | 800ms 停留 + 420ms 淡出 | 淡出后卸载，回到 `idle` |
| `degraded` | `state === 'degraded'` | 10px 琥珀点，2.8s 极慢低幅呼吸，不缩放 | 无 | 持续，直到重试/新操作/（若批准）用户忽略 | `retry`/新预热 → 黄 |
| `degraded (tone=failed)` | `state === 'failed'` | 10px 橙红点（比琥珀更警示），2.6s 慢呼吸 | 无 | 同上 | 同上 |
| `blocked` | `state === 'blocked'`，且原因不是“该模式不适用” | 10px 红点，2.0s 低幅呼吸，不缩放 | 无 | 持续，直到重试/新操作；不自动消失 | `retry`/新预热 → 黄 |

> `blocked` 的红是“没进入预热路径”（资源门/前置门），`failed` 的橙红是“进入了但某步失败”。二者都不自动隐藏；`degraded` 是“完成了但有损”，也不自动隐藏。三者都只有一个小点，不弹 toast、不弹 modal。

### 1.1 状态迁移图

```
                        新 operation 的 status=prewarming
        ┌─────────────────────────────────────────────────────┐
        │                                                     ▼
   ┌─────────┐                                          ┌────────────┐
   │  idle   │                                          │ prewarming │
   │  0×0    │                                          │   黄呼吸   │
   └─────────┘                                          └─────┬──────┘
        ▲                                                     │
        │  terminal-at-mount（挂载时已终态）                   │
        │  dismiss（仅按裁决）                                 ├── prewarmed/ready ──▶ ┌───────────┐
        │  engaging（用户点击进入）                            │                        │ prewarmed │
        │  绿淡出完成                                          │                        │   绿点    │
        │                                                     │                        └─────┬─────┘
        │                                                     │                    800ms hold│420ms fade
        │                                                     │                              ▼
        │                                                     │                           idle/卸载
        │                                                     ├── degraded/failed ──▶ ┌────────────┐
        │                                                     │                        │ degraded   │
        │                                                     │                        │ 琥珀/橙红  │
        │                                                     │                        └─────┬──────┘
        │                                                     │                              │ retry/new op
        │                                                     └── blocked ───────────▶ ┌──────────┐
        │                                                                              │ blocked  │
        │                                                                              │   红点   │
        │                                                                              └────┬─────┘
        └──────────────────────── retry / 新预热 ──────────────────────────────────────────┘
```

**迁移守卫（必须实现为纯函数，可单测）：**

- **G1 绿只认亲眼过渡**：只有本次挂载内先观察到 `prewarming`，随后观察到 `prewarmed|ready`，才允许绿。挂载时第一次就是 `prewarmed/ready` → 直接 `idle`，不补闪绿。
- **G2 operationId 换代会重置**：`status().operationId` 变化视为新操作；重置“已忽略”、stale、上一次绿/错误的本地动画状态。
- **G3 engaging 让位**：`madokaPhase !== 'idle'` 或 `status().state === 'engaging'` 时，灯 120ms 淡出并停止 hover；landing 演出接管，预热状态不再出现在演出里。
- **G4 错误持续**：`degraded/failed/blocked` 不得因时间、轮询次数、页面重新渲染而自动消失。
- **G5 忽略仅限允许的状态**：见裁决点 2；忽略只作用于当前 `operationId`，下一次预热重新出现。
- **G6 stale 不改判**：轮询失败只标记“状态未确认”，不把黄改绿、不把黄改红、不新造终态。
- **G7 不适用即隐藏**：`blocked` 原因为 `lazy_runtime_disabled`（全栈回滚模式）或 `EUREKA_PREWARM=0` 时，不显示红点，视为 `idle`——这不是错误，是这个模式没有预热。

---

## 2. 位置与尺寸

### 2.1 线框（收起 / hover）

```
收起态（主视图无字）：

┌──────────────────────────────────────────────────────────────┐
│  messages …                                                  │
│                                                              │
│                                                    ●         │ ← 10px 呼吸点
│                                                  (24px 热区)  │
│  ┌────────────────────────────────────────────────────────┐  │
│  │ textarea                                               │  │
│  │ [tools]                                        [send]  │  │
│  └────────────────────────────────────────────────────────┘  │
│  输入卡下缘 18px padding                                       │
└──────────────────────────────────────────────────────────────┘

hover 态（信息向上展开，不压输入卡）：

                         ┌───────────────────────────────┐
                         │ 正在准备 eureka                │
                         │ 你可以继续聊天，好了我会退场。 │
                         │ ✓ 内核          7.3 秒        │
                         │ ✓ 桥接          6.1 秒        │
                         │ ◐ 接口          进行中        │
                         │ · 模型          未开始        │
                         │ · 智能体        未开始        │
                         └───────────────────────────────┘
                                              ●
                      ┌──────────────────────────────────────┐
                      │ textarea                       [send] │
                      └──────────────────────────────────────┘
```

### 2.2 参数与安全区

| 项 | 值 | 说明 |
|---|---|---|
| 锚点 | 输入卡容器（`InputbarCore` 的 `position: relative` 容器）右上方 | 不用窗口 fixed；跟随左/右栏、主题与窗口宽度 |
| 右偏移 | `right: 18px` | 与输入卡内边距对齐 |
| 下偏移 | `bottom: calc(100% + 10px)`（相对输入卡容器） | 灯底距输入卡顶 10px；若挂到 `Main`，用 `bottom = inputbarHeight + 28px` 的等价量 |
| 灯直径 | 10px | 视觉核心；不随步骤变化 |
| 光晕 | 4–5px 低透明度外圈 | 呼吸时轻微扩张，不做大光圈 |
| 命中区 | 24×24px 透明按钮 | 满足 24px 最小点击目标；只有这 24px 接收指针 |
| 圆角 / 阴影 | 50% / 极轻 | 不用重投影，避免像通知徽标 |
| z-index | 消息层之上、全局 modal 之下 | 例：30（灯）/ 31（popover） |
| 响应式 | 视口 < 520×600 或输入卡高度 > 45vh 时隐藏 | 宁可没有，不遮输入 |

**不遮挡判据（实现时用 `getBoundingClientRect()` 复核）：**

1. 灯的热区（24×24）与输入卡、`textarea`、发送键的矩形**不相交**，且各自至少留 **8px** 间距。
2. 灯热区始终落在 `Main` 聊天内容区内，右侧留 ≥ 12px；右侧栏展开时随内容区收缩。
3. 若窗口高度不足以同时满足 1+2：**隐藏灯**，不得上移覆盖输入卡，也不得缩成不可点击的小点。
4. 输入卡下缘的 18px（顶栏模式 10px）缝隙**不放灯**：缝隙高度不足以容纳 24px 热区，且 popover 会压住发送键。灯放在输入卡上方 10px，视觉上仍是右下角。

**pointer-events 策略：**

- 外层包裹容器：`pointer-events: none`，不吞点击。
- 灯按钮：`pointer-events: auto`，仅 24×24 命中区；视觉光晕 `pointer-events: none`。
- popover：关闭时 `display: none` + `pointer-events: none`；打开时 `pointer-events: auto`。
- 因此，热区之外的聊天区、输入框、发送键的全部点击都正常穿透；预热期间不 disabled 任何输入。

---

## 3. 呼吸与淡出动效参数

| 阶段 | 参数 | 值 |
|---|---|---|
| 黄呼吸 | 周期 | **2400ms**（1.2s 起 + 1.2s 落） |
| | 透明度 | 0.40 → 0.85 |
| | 缩放 | 0.92 → 1.00 |
| | 光晕 | `0 0 0 0 rgba(245,179,1,0)` → `0 0 0 5px rgba(245,179,1,0.16)` |
| | easing | `cubic-bezier(0.45, 0, 0.55, 1)`（近似 sine，无回弹） |
| 变绿 | 颜色过渡 | 160ms `ease-out`，黄 → 绿 `#30A46C` |
| | 停留 | **800ms**（悬停/聚焦时暂停，见下） |
| 淡出 | 时长 | **420ms** |
| | 效果 | `opacity 1 → 0`，`scale 1 → 0.78`，`ease-in` |
| | DOM | 420ms 后**卸载**（不是留在 0 透明度） |
| 琥珀（degraded） | 周期 / 透明度 | 2800ms / 0.55 ↔ 0.95；不缩放 |
| 橙红（failed） | 周期 / 透明度 | 2600ms / 0.55 ↔ 0.95；不缩放 |
| 红（blocked） | 周期 / 透明度 | 2000ms / 0.65 ↔ 1.00；不缩放 |
| hover 暂停 | 绿停留 | 悬停/聚焦时暂停淡出；移开/失焦 200ms 后继续；从变绿起**硬上限 6000ms**，之后无论是否悬停都淡出 |
| 低动态 | `prefers-reduced-motion` | 去掉缩放/位移；黄呼吸改为 3000ms 仅透明度；绿淡出 200ms |

**为什么是 2400ms：** 13.5s 的预热最多呼吸约 5.6 次，存在感是“背景呼吸”，不是“加载动画”；比 1.2s 的常规 spinner 慢一倍，避免催促感。**为什么绿只留 800ms：** 这是一次“完成”的余光，不是让用户盯着看的成功页。

---

## 4. Hover popover：真实阶段的“演出”

### 4.1 几何与交互

| 项 | 值 |
|---|---|
| 位置 | 灯的上方、右对齐；`bottom: calc(100% + 10px)` |
| 宽度 | 272px；`max-width: min(272px, calc(100vw - 32px))` |
| 最大高度 | 320px（内容超出时内部滚动，不撑破窗口） |
| 圆角 / 内边距 | 12px / 12px 14px |
| 展开 | 120ms：opacity 0→1、translateY 4px→0、scale 0.985→1，`ease-out` |
| 收起 | 90ms，`ease-in` |
| 打开延迟 | 120ms（防扫过误开） |
| 关闭延迟 | 200ms（允许鼠标从灯移入面板） |
| hover 桥 | 灯与面板之间保留 10px 透明可命中桥，不丢 hover |
| 行入场 | 24ms stagger，每行 100ms，translateY 3px→0 |
| 对勾 | SVG 描边 180ms（“完成”的小演出） |
| 进行中 | 行首小点 1.2s 低幅呼吸，**不显示百分比、不显示预计剩余** |

### 4.2 行结构（固定顺序）

`kernel → bridge → api → models → agent`，与运行时 `PREWARM_STEPS` 一致，不按耗时排序（用户需要稳定位置）。

| 行元素 | 内容 |
|---|---|
| 图标 | `✓` 完成 / `◐` 进行中 / `·` 未开始 / `⤼` 已跳过 / `!` 已降级 / `×` 失败 |
| 名称 | 内核 / 桥接 / 接口 / 模型 / 智能体 |
| 状态 | 完成 / 进行中 / 未开始 / 已跳过 / 已降级 / 失败 |
| 耗时 | 完成的真实 `durationMs`；`<1s` 保留一位小数（0.3 秒）；`0` 显示“瞬间”；未完成不编造 |
| 失败原因 | 失败行第二行显示一句人话（最多两行截断），不显示内部码 |

> 行的“演出”只来自**已存在的事实**：状态、耗时、失败原因。没有“正在 47%”这种东西——运行时没有总步数权重，百分比只能是假的。

### 4.3 逐状态文案

| 状态 | 标题 | 副标题 | 行内容 | 动作 |
|---|---|---|---|---|
| `prewarming` | 正在准备 eureka | 你可以继续聊天，好了我会自己退场。 | 真实五步：完成/进行中/未开始 | 无 |
| `prewarmed` | 准备好了 | 需要时点左上角进入 eureka。 | 五步的最终状态与耗时（含跳过） | 无 |
| `degraded` | 预热完成，但部分能力受限 | 聊天不受影响；eureka 的部分功能可能暂时用不了。 | 五步 + 降级步骤的一句话原因 | 重试 / 查看日志 / 先不管（若批准） |
| `failed`（tone） | 预热没有完成 | 聊天不受影响；可以再试一次。 | 五步 + 失败步骤的一句话原因 | 重试 / 查看日志 / 先不管（若批准） |
| `blocked` | 预热暂时被挡住了 | 启动条件或资源不满足；聊天不受影响。 | 已到达的步骤 + 阻塞原因 | 稍后重试 / 查看日志 |
| `idle` | — | — | — | — |

**“回 chatbox”不放进本组件**：灯本来就在 chatbox 里，这句话没有动作语义。只有 eureka 侧（`/agents`）的错误提示才需要“回 chatbox”。

文案示例（`prewarming`）：

```
正在准备 eureka
你可以继续聊天，好了我会自己退场。

✓ 内核        7.3 秒
✓ 桥接        6.1 秒
◐ 接口        进行中
· 模型        未开始
· 智能体      未开始
```

### 4.4 键盘与可访问性

- 灯是 `<button type="button">`，`tabIndex=0`；`aria-label` 例：“eureka 预热状态：正在准备 / 已完成 / 部分受限 / 被阻断”。（属性不是可见文字。）
- `Enter` / `Space` 打开/关闭 popover；`Esc` 关闭；关闭后焦点回到灯。
- 打开后焦点进入面板；面板内动作可 Tab；`focusout` 200ms 后关闭。
- `aria-expanded` 同步；popover `role="dialog" aria-modal="false"`，`aria-label` 用状态标题。
- **只播报终态**：`aria-live="polite"` 仅在 `prewarmed / degraded / blocked / failed` 时播报一次；不逐步骤播报，避免读屏噪音。
- 触摸设备：没有 hover，点按灯切换 popover；点按外部关闭。

---

## 5. 与 IPC 事件源对接：诚实优先

### 5.1 主源 = `status()`，不是 `events()`

| 源 | 用途 | 原因 |
|---|---|---|
| `window.api.eurekaRuntime.status()` | **唯一状态源**：`state`、`steps[step].status`、`durationMs`、`error`、`operationId` | 单飞 operation 的最新快照；`steps` 已带状态与耗时；不会因事件条数截断而失真 |
| `window.api.eurekaRuntime.events(limit)` | 仅作**补充/取证**：当 `steps` 缺 `durationMs` 时读已完成事件的 `duration_ms`；或调试 | append-only 历史可能有上限、可能丢帧；用事件计数推算当前进度是脆弱的 |

**禁止**：用 `events` 重建“当前进度”，或数事件条数当作百分比。`events` 只读已有记录，不推断未来。

### 5.2 轮询节奏与断流

| 场景 | 间隔 |
|---|---|
| 默认 / idle | 1000ms |
| 存在 `running` 步骤或 popover 打开 | 500ms |
| `document.hidden` | 2000ms（或暂停，回到可见立即拉一次） |
| 连续失败 | 保持上次可信视觉，不加速重试风暴 |

- **stale 判定**：连续 3 次失败（≈3s）→ `data-prewarm-stale="1"`；灯保持原状态（黄仍是黄，不补绿、不补红）；popover 增加一行“状态暂时读不到，预热可能仍在继续”。连续失败恢复后清除 stale。
- **API 不存在 / 启动早期返回空**：若从未观察到 `prewarming`，直接 `idle`，不显示；不得用“等了一会儿”推断完成。
- **operationId 变化**：清空本地 dismissal、stale、动画；按新 operation 重新走状态机。
- **挂载时已终态**：
  - `prewarmed/ready` → `idle`（不补闪绿）；
  - `degraded/failed/blocked` → 直接显示对应灯（错误是需要被看见的，但不抢焦点）；
  - `cancelled` / 无 operation → `idle`。

### 5.3 防伪造不变量

1. **绿色只来自**：本次挂载、同一 `operationId`、先 `prewarming` 后 `prewarmed|ready`。
2. **不得**因 `Date.now() - startedAt > 预期`、`steps` 全部非 `pending`、`events` 出现 `prewarm_done` 就补绿（`events` 可能是旧 operation 的）。
3. **不得**显示百分比、预计剩余、动画假进度。
4. `pending` 行显示“未开始”是事实，不是伪造；它不暗示马上开始。
5. 轮询断流时宁可让黄点继续呼吸，也不让绿点出现——**“不知道”比“假完成”诚实**。

### 5.4 错误 message → 人话（可见文案不含内部码）

| 内部 code / 场景（工程侧） | 可见人话 |
|---|---|
| `provider_unavailable` / `local_model_unavailable` | 本地模型服务没有就绪 |
| `kernel_unavailable` | 本地内核没有启动 |
| `bridge_unavailable` | 本地桥接服务没有就绪 |
| `resource_gate` / `insufficient_memory` | 可用内存不足，预热被暂时放缓 |
| `port_conflict` / `port_in_use` | 启动所需的服务位置被占用 |
| `step_threw` / `step_failed` | 有一个启动步骤没有完成 |
| `upstream unavailable` | 前置服务没有就绪 |
| `lazy_runtime_disabled` | **不显示灯**（该模式不使用预热） |
| `EUREKA_PREWARM=0` | **不显示灯**（预热被显式关闭） |
| 未知 code | 预热没有完成；可以重试，聊天不受影响 |

### 5.5 单一状态面与单轮询（接入硬约束）

- **chatbox 内只允许一个预热状态面**：本呼吸灯。`MadokaSwitch.tsx` 现有的 `PrewarmHint`（左上角 degraded/blocked popover）在 chatbox 侧应退役或隐藏，避免同一个错误出现两处；eureka 侧若仍需提示，复用同一份状态与文案。
- **只允许一个轮询者**：beacon 与 `MadokaSwitch` 不得各自 `setInterval` 调 `status()`。把 prewarm 状态提升到共享 hook / context（或 store），由一个消费者轮询、两处订阅；否则 1s 轮询会翻倍，且两处可能短暂不一致。
- **`data-prewarm` 归属**：迁移到 beacon（或共享容器）上；不要保留两个元素同时携带 `data-prewarm`，否则机测会读到两个“当前状态”。

---

## 6. 文案纪律

**主视图：零字。** 不显示“预热中 / 13s / 47% / kernel / pid / port / http / phase_id / seq / evidence_ref / UNDECIDABLE / honest probe”。

**popover 只允许**：状态标题、一句副标题、五个中文阶段名、状态词、真实耗时、一句人话原因、动作词。

**禁用词清单（实现后用 DOM 文本扫描钉住）**：

```
phase_id  seq  evidence_ref  UNDECIDABLE  honest probe  http  pid  端口  内部码
百分比  %  预计剩余  剩余时间  进度条  加载中…（不带真实阶段名的泛化占位）
```

**文案对照（坏 → 好）**：

| 坏 | 好 |
|---|---|
| `prewarm_step kernel running 7300ms` | `内核 · 进行中` / `内核 · 完成 · 7.3 秒` |
| `degraded: provider_unavailable` | `本地模型服务没有就绪` |
| `HTTP 127.0.0.1:4096 connection refused` | `本地内核没有启动` |
| `预热 47%（3/5）` | `✓ 内核 7.3 秒 / ✓ 桥接 6.1 秒 / ◐ 接口 进行中 / · 模型 未开始` |
| `请稍候，正在加载…` | 主视图不出现任何等待句；hover 才说“正在准备 eureka” |

---

## 7. 生命周期与 splash 衔接

### 7.1 时序

```
应用启动
  → renderer 首屏 / 启动 splash（若有）
  → chatbox 诚实首屏门：__EUREKA_FIRST_SCREEN__.ready / chatbox_ready
  → splash 退出（若有）+ 120ms
  → beacon armed：只观察，不主动触发
  → status=prewarming → 黄呼吸
  → status=prewarmed/ready → 绿 800ms → 淡出 420ms → 卸载
  → 之后保持 idle，直到新的 operation
```

- 挂载位置：home `Chat` 页的输入卡容器；不挂 `/agents` 的 `AgentSessionInputbar`，eureka 模式不显示这个灯。
- prewarm 由主进程在 `chatbox_ready` 后触发；**灯不参与触发**，只做只读表达。
- 若 splash 尚未退出：灯不抢跑；splash 退出后 120ms 才允许出现。没有 splash 时，第一个 `prewarming` 观测即可出现。
- 若在 armed 之前预热已完成：**不补闪绿**；直接 idle。预热的“完成”不需要在事后被庆祝。
- 若用户点击进入 eureka（`engaging`）：灯 120ms 淡出，landing 演出接管；演出里不出现预热步骤。
- 若用户回到 chatbox 而后端已 `ready`：不显示灯；已完成的预热不在回程复播。
- 若重试 / 新一轮预热：`operationId` 变化或 `state=prewarming` → 黄灯重新出现。

### 7.2 与“启动 splash 关闭”的判据

| 事件 | 灯的动作 |
|---|---|
| splash 仍在显示 | 灯不挂载 / 不可见 |
| `chatbox_ready` 已发生但 splash 还在退场 | 等 splash 退出 + 120ms |
| splash 已退出、status 尚未 prewarming | idle，不显示 |
| splash 已退出、status=prewarming | 黄灯出现 |
| splash 期间预热已完成 | idle，不补绿 |

---

## 8. 反例：为什么这些做法是错的

### 8.1 为什么“放在演出动画里”是错的

- **性质冲突**：landing 演出表达“模式切换”的仪式；预热是基础设施维护。把维护塞进仪式，会让仪式变成运维面板。
- **时长不匹配**：样例预热约 13.5s，landing 三段约 3.15s。要么演出被拖长（用户被迫看基础设施），要么演出结束而预热还在跑（用户以为好了），要么做假进度（最坏）。
- **注意力错配**：用户点“进入 eureka”是为了进入，不是为了看 kernel/bridge 的耗时。把阶段放进演出，等于把“后台”变成“前台剧情”。
- **违背 Madoka 的环境约束感**：治理与基础设施应在环境里工作，而不是在仪式上表演。灯是 peripheral；演出是 focal。二者不应互相污染。
- **可测试性变差**：演出动画与运行时事实耦合后，每一次时长调整都可能影响预热的视觉验收；分离后，灯只依赖 `status()`，演出只依赖 ready。

### 8.2 为什么“常驻文字进度条”是元污染

- **注意力税**：文字进度条占据阅读路径，用户每次看 chatbox 都被要求读基础设施。
- **虚假的可测量性**：运行时只有步骤状态与耗时，没有“总工作量”。任何百分比、剩余时间都是编的；一旦编，就必须在变慢时不断解释。
- **制造等待焦虑**：常驻“正在预热 47%”会让用户觉得“我必须等它”；而事实是聊天完全可用。
- **违背“干净利落”**：一个点消失得干净；一条进度条会留下“它是不是卡住了”的疑问。
- **信息应该在需要时出现**：hover 是用户主动索取；进度条是系统强行塞给用户。前者是“我一直在工作”，后者是“请你盯着我工作”。

### 8.3 其他反例

| 反例 | 为什么错 |
|---|---|
| 全屏 spinner / toast / modal | 阻断聊天，违反“你可以继续” |
| 预热期间禁用输入 / 发送 | 把后台维护变成前台阻塞 |
| 超时后自动转绿 | 假闭合；断流时必须保持“不知道” |
| 主视图逐个阶段跳动 | 把环境状态变成演出，违反“不在演出动画上” |
| 完成后保留一个灰色幽灵点 | 不干净；用户会猜它是否还能点 |
| 声音 / 抖动 / 大光圈 | 抢焦点，违背 peripheral 定位 |
| 把 `events` 条数当进度 | 事件可截断/丢失，百分比必然漂移 |

---

## 9. 待人类裁决点（≤3，选择题式）

### 裁决 1：位置口径

- **A（推荐）**：输入卡右上方 10px，右对齐 18px。零遮挡、hover 可自然向上展开、与发送键无冲突。
- **B**：严格贴在输入卡下方 18px 缝隙里。更“字面右下角”，但缝隙只有 18px（顶栏模式 10px），24px 热区放不下；popover 会压住发送键，hover 桥接差。
- **C**：窗口右下角 fixed。窗口有右侧栏时不在 chatbox 内；窄窗会与发送键/侧栏冲突。

> 证据：`InputbarCore` 的 `Container` 是 `padding: 0 18px 18px 18px`（顶栏 10px），输入卡是整行宽度；发送键在卡内右下。设计判断：A 是唯一同时满足“右下角感知 + 零遮挡 + hover 可达”的方案。

### 裁决 2：错误态是否允许“先不管”

- **A（推荐）**：仅 `degraded / failed` 允许“先不管”（当前 operation 内隐藏，下一次预热再出现）；`blocked` 不允许，必须保留红点直到处理或重试。
- **B**：三种错误都允许忽略，下一次预热再出现。
- **C**：三种错误都不允许忽略，必须重试成功或切换模式才消失。

### 裁决 3：`failed` 是否独立成第六种灯

- **A（推荐）**：不新增 `data-prewarm` 值；`failed` 作为 `degraded` 的橙红 tone，文案与图标区分。理由：五值已冻结；主视图多一种颜色会增加解释成本，且 failed 与 degraded 的动作都是“重试/查看日志”。
- **B**：新增第六态 `failed`（独立 `data-prewarm` 值、独立橙红灯、独立样式与测试）。
- **C**：不区分 failed 与 degraded，统一琥珀，仅 popover 文案不同。

---

## 10. 证据支撑 vs 设计判断

| 类别 | 内容 |
|---|---|
| **证据支撑（可复核）** | 运行时状态：`idle/prewarming/prewarmed/ready/degraded/failed/blocked/engaging/cancelled`；步骤：`kernel/bridge/api/models/agent`；`StepResult.status` 与 `durationMs`；`RuntimeHandle.error {code,message,retryable}`；渲染侧 1s `status()` 轮询；`data-prewarm` 五值；`chatbox_ready` 后主进程触发 prewarm；`InputbarCore` 的 18px/10px padding；`MIN_WINDOW_WIDTH=960 / MIN_WINDOW_HEIGHT=600`（`SECOND_MIN_WINDOW_WIDTH=520`）；发送键位于输入卡右下 |
| **设计判断（需人类确认）** | 10px 灯 / 24px 热区 / 18px 右偏移 / 输入卡上方 10px；2400ms 呼吸、0.40–0.85 透明度、0.92–1.0 缩放；绿 800ms + 淡出 420ms；琥珀 2800ms / 橙红 2600ms / 红 2000ms；popover 272px、120/200ms；错误忽略策略；failed 的 tone 化；文案与颜色值 |

---

## 11. 最小机测锚点（供父层实现与活测）

建议 DOM / 行为锚点（实现时按此命名，便于 MDLT）：

| 锚点 | 取值 / 判据 |
|---|---|
| `[data-prewarm-beacon]` | `off / prewarming / prewarmed / degraded / blocked` |
| `[data-prewarm-tone]` | `degraded / failed / blocked`（仅错误态） |
| `[data-prewarm-stale]` | `0 / 1` |
| `[data-prewarm-source]` | `status / none`（绝不写 `events` 作为状态源） |
| `[data-prewarm-popover]` | `open / closed` |
| 主视图文本 | 可见 `textContent` 必须为空（`aria-label` 不算可见文字） |
| 安全区 | 24×24 热区与输入卡/发送键矩形不相交，间距 ≥8px |
| 绿的条件 | 测试注入：先 `prewarming`，再 `prewarmed`；仅此路径可见绿 |
| 假绿 | 测试注入：超过 2× 预期时长仍无 `prewarmed`，灯必须仍为黄；不得绿 |
| 断流 | 测试注入：`status()` 连续抛错，灯保持原色；恢复到 `prewarmed` 后按真实过渡变绿 |
| 挂载即终态 | 首次 `status=prewarmed` → `off`（不闪绿） |
| `engaging` | 灯 120ms 内消失，landing 期间无预热文字/步骤 |
| 键盘 | Tab 到灯、Enter 开 popover、Esc 关、焦点返回 |
| 点击穿透 | 灯热区外点击消息/输入框/发送键均正常 |
| 低动态 | `prefers-reduced-motion` 下无缩放/位移，绿淡出 ≤200ms |

**单测建议**：把状态派生做成纯函数（输入：`RuntimeHandle | null`、`prev`、`armed`、`madokaPhase`、`dismissedOperationId`；输出：beacon 状态 + tone + stale），覆盖 §1 的 G1–G7。不要用“时间过去多久”作为输入。

---

## 12. 结论摘要

- 预热从演出里完全剥离：演出只讲模式切换；预热只在 chatbox 右下角做一个 10px 的环境点。
- 五态：idle 0×0 / 黄呼吸 / 绿 800ms + 420ms 淡出卸载 / 琥珀持续 / 红持续；failed 是 degraded 的橙红 tone。
- 信息在 hover：真实五步 + 真实耗时 + 人话原因；主视图零文字、零百分比、零内部码。
- 只认 `status()` 的已到达事实；绿色必须来自本次 `prewarming → prewarmed` 的亲眼过渡；断流不补绿。
- 不遮挡输入/发送、不拦截点击、不阻塞聊天；灯消失后不留 DOM。
- 三个裁决：位置（推荐输入卡右上方）、错误忽略策略（推荐仅 degraded/failed）、failed 是否独立（推荐 tone 化）。
