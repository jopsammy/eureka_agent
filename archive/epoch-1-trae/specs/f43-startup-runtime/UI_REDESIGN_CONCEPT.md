# f43 启动 / 预热 UI 重构 · 构思稿（待人类审）

> **状态**：**已实装（2026-12-04）**；本文件转为历史构思（实装证据 = `test_reports/f43/ui4–ui6` + `robustness2–4`）。**本构思稿本身不改任何代码 / 配置 / 进程。**
> **实装证据**：`test_reports/f43/ui4–ui6` + `robustness2–4`；本文件保留为历史构思。
> **任务**：先把「启动演出」与「预热」拆成两个表面、给出文案与设计，人类认可后再做二次调优与实现。
> **分叉来源**：叶 A 文案/信息架构、叶 B 启动动画、叶 C 预热呼吸灯、叶 D 架构可行性；四份原稿索引见文末附录。
> **标注约定**：`[证据]` = 可由日志/源码复算；`[判断]` = 设计取舍，人类可推翻。
> **真实事件基线**：`test_reports/instances/dev-default/runtime/main@*.jsonl`（`run → chatbox_ready → prewarm_started → prewarm_step* → prewarm_done`）。典型：chatbox_ready ≈ 2.1s；预热 ≈ 13.5s（kernel ≈ 7.3s、bridge ≈ 6.1s、api/models/agent ≈ 0ms）。`[证据]`
> **IPC 基线**：`window.api.eurekaRuntime.status()` 返回 `RuntimeHandle{ operationId, state, steps: Record<StepName, StepResult>, error?: {code,message,sack,retryable} }`；`StepResult{ status, durationMs? }`；`state ∈ {idle,prewarming,prewarmed,engaging,ready,degraded,blocked,failed,cancelled}`。`[证据] EurekaRuntimeManager.ts:69-120`；渲染侧已每秒轮询并派生 `data-prewarm`（`useMadokaMode.ts:67-87,147-174`）。

---

## 0. 一句话结论（先给推荐）

**把两件事物理拆开：启动 splash 只覆盖「进程启动 → `chatbox_ready`（≈2.1s）」，只保留极少量真实信号；预热整段移出 splash，落到 chatbox 右下角一枚 10px 呼吸灯，黄呼吸 → 绿 → 淡出消失，hover 才展开真实五阶段。**

- **文案方向推荐：A「极简留白」**（借 B 的 hover 表格严谨度；弃 C 的拟人叙事）。
- **载体推荐：A+ = 保留 Tk splash（做到 `chatbox_ready`）+ 新增 renderer 呼吸灯**；若「高级感」不可妥协，升级为 C（Electron 独立 splash 窗），代价见 §9。
- **一条硬纪律**：主视图不出现任何假进度 / 元信息；只展示已到达的真实事实。

---

## 1. 设计原则：高级感 = 机制准确 + 精简 + 自然

人类原话拆成三条可执行公理，本稿所有方案都必须守：

1. **机制准确**：只显示真实发生、且对人类有意义的事实。不报假百分比；不把 0ms 阶段伪装成 5 段大工程；时长只报落账值。
2. **精简 · 自然**：主视图一句话封顶；灯不带字；呼吸慢、渐隐缓；无弹跳、无感叹号、无卖萌。
3. **不让人猜后台**：后台在做事的「存在感」由灯的安静在场承担；想细看时 hover 一次即可，不需要常驻仪表盘。

> **为什么减法才是高级感**：现状是「用列表 + 百分比填满一屏来证明自己在工作」，但机制上根本没有这些真实子步骤（真实只有 `run` 与 `chatbox_ready` 两个锚点）——所以既假又挤，这正是字重叠、空间不合理、生硬的根源。`[判断]`

---

## 2. 两个表面总览

```
现在（单窗混装）                          目标（物理拆分）
┌──────────────────────────┐             ┌──────────────────────────┐
│ [splash 528x384]         │             │ [splash] 只覆盖 chatbox  │
│  进度条 % · done/total   │             │  安静等待 → chatbox_ready │
│  ✓ kernel 7.5s           │             │  (~2.1s) → 收束关闭       │
│  ✓ bridge 6.1s           │             └────────────┬─────────────┘
│  ✓ api 0.0s …            │                          │ 交棒
│  chatbox+预热混在一窗     │                          ▼
│  ~15.8s 才关             │             ┌──────────────────────────┐
└──────────────────────────┘             │ [chatbox 首屏]            │
                                          │  预热 → 右下角呼吸灯 ●    │
                                          │  黄呼吸→绿→渐隐(消失)     │
                                          └──────────────────────────┘
```

时序（`[证据]` 真实事件）：

```
0ms ─── 进程/窗口启动 ── ~2101ms(chatbox_ready) ── splash 收束关闭（≈900ms）
                          └─ prewarm: kernel 7.3s → bridge 6.1s → api/models/agent 0ms
                           ~13500ms(prewarm_done) → 绿灯 → 800ms 停留 → 420ms 淡出 → 消失
```

> splash 寿命只有 ~2s，**它没有资格承载阶段表 / 进度条 / 秒数**；预热寿命 ~13.5s 且与 chatbox 使用期重叠，**它必须是一个不打断聊天的 peripheral 灯**。`[判断]`

---

## 3. 启动 splash（只到 `chatbox_ready`）

### 3.1 只列真实可观测项

| 真实信号 | 是否上主视图 | 说明 |
|---|---|---|
| `run` 已开始（进程在跑） | 以「呼吸环」隐喻 | 不写 meta |
| `chatbox_ready`（≈2.1s） | **是**：状态词「就绪 / 用时 2.1s」+ 绿勾收束 | splash 唯一真实终点 |
| 真实墙钟秒数 | 是（可选，单行） | 取自事件 `elapsed_ms`，非估值 |
| 12 个 canonical phase（boot/config_seed/…） | **否** | 该路径多数停在 `pending`，展示即假进度 |
| 百分比 / done-total | **否** | 机制上无总工作量，必假 |
| mock 徽标 / pid / port / http / error_code | **否** | 元信息只进日志 |

### 3.2 推荐布局（Tk 可落地；380×200 逻辑 px）

> 设计基准：frameless、Solarized Light、四周 28px 安全边距、单列、每槽独占整行（**这是「不重叠」的结构性保证**：不存在「左标签 + 右耗时」共行争宽）。

| # | 元素 | 字号/字重 | 颜色 token | 行盒高 | 包围盒 x0,y0,x1,y1 | 锚 |
|---|---|---|---|---|---|---|
| E1 | 词标 `eureka` | 12 / 600 | BASE1 `#93a1a1` | 16 | 28,18,96,34 | 左 |
| E2 | 呼吸环（外径 32，脉动半径 16↔22） | — | BLUE `#268bd2`（就绪→GREEN） | — | 158,60,222,108 | 居中 cx=190 |
| E3 | 状态词（单行） | 15 / 600 | BASE01 `#586e75`；就绪 GREEN / 失败 RED / 降级 YELLOW | 20 | 28,114,352,134 | 居中 |
| E4 | 副行：真实秒数 / 提示（单行） | 12 / 400；数字 Consolas 11 | BASE1 `#93a1a1` | 16 | 28,140,352,156 | 居中 |
| E5 | 底部动作行（**仅 hold 态**） | 12 / 500 | 见按钮 | 24 | 28,164,352,188 | 居中 |

**不重叠证明（纵向相邻行盒间隙全部 > 0，可复算）**：E1→E2 = 26px；E2→E3 = 6px（按最大脉动半径 22 封死）；E3→E4 = 6px；E4→E5 = 8px；E5→底 = 12px；顶→E1 = 18px。横向：E1/E3/E4/E5 全部独占整行 + 强制单行 `_clip(…, 324, font)` ⇒ 行盒高恒为单行高。**约束集：单列 + 单行截断 + 固定行高网格 + 呼吸环有界脉动 + 数字等宽。**

**ASCII 线框（主态 / 就绪收束）**：

```
waiting/running（380×200 frameless）           chatbox_ready 收束（≈920ms 生命周期）
┌────────────────────────────────┐            ┌────────────────────────────────┐
│  eureka                        │            │  eureka                        │
│                                │            │                                │
│              ◜◝                │            │               ✓                │ 环120ms收束→绿勾
│              ●                 │            │                                │
│                                │            │              就绪              │ 交叉淡入120ms
│          正在唤醒 chatbox      │            │           用时 2.1s            │ 真实总用时
│              1.4s              │            │                                │
└────────────────────────────────┘            └────────────────────────────────┘
                                               dwell 600ms → 窗口 alpha 1→0（180ms）→ destroy
```

### 3.3 动效（ms + easing，不拖泥带水）

| 阶段 | 元素 | 时长 | 曲线 |
|---|---|---|---|
| 入场 | 窗口 alpha 0→1 / 呼吸环 scale 0.90→1.00 | 180 / 220 | ease-out-quint |
| 等待 | 呼吸环 半径 16→22→16 + 透明度 .40→.70 | **2000 周期** | ease-in-out-sine（不确定态，不谎报进度） |
| 就绪 | 环收束 r→0 / 绿勾描出 / 状态词交叉淡入 | 120 / 140 / 120 | ease-in / ease-out / linear |
| 就绪 dwell | 停留可读 | **600** | — |
| 收尾 | 窗口 alpha 1→0 | **180** | ease-in |

- 就绪到消失总时长 ≈ 120 + 600 + 180 ≈ **900ms**。
- **关闭行为**：`chatbox_ready` 后自动收束；失败 / 降级 / 无法确认**不自动关**，停 hold 供人操作（与现有 `close_permitted` 语义一致 `[证据] engine.py:284-285`）。
- **reduced-motion**：有则取消呼吸/缩放，仅瞬时切换 + 短淡出（Tk 无此查询，见 §3.6 局限）。

### 3.4 排版 / 字体 / DPI（现状踩的坑）

- 字体：中文 **Microsoft YaHei UI**；词标小写 **Segoe UI Semibold**（回退 YaHei UI）；数字 **Consolas 11 tabular**（秒数刷新位宽不抖动）。
- **关键修正**：Tk 字体元组里正整数是**点(pt)**不是像素(px)，96dpi 下 `14`≈18.7px、`9`≈12px。现状字号体系是「点当像素」的近似，视觉偏大且不齐 `[证据] render_tk.py 各 font=(..., N)`。**改用负字号（像素）+ DPI 缩放**：`scale = root.winfo_fpixels('1i')/96; fpx(px) = -round(px*scale)`，布局坐标同乘 `scale`。
- 一屏最多 2 个彩色语义点（环 + 状态词可同色），其余中性灰阶 → 高级感来自「彩点稀缺」。

### 3.5 反例诊断（点名现状 + 修正）

| # | 现状（file:line） | 问题 | 修正 |
|---|---|---|---|
| D1 | 百分比文本 `render_tk.py:363-366` 画在 y=54，进度条 y=60 | 文本底边≈60 与条顶 60 相接、距 header 仅 ~2px → 拥挤 | 删百分比 + 进度条 |
| D2 | mock 徽标 `y=36`（`render_tk.py:327-331`）vs 强制终止 pill `y=10..34`（`:333-336`） | y/x 包围盒真实相交 → 真·压字 | 删 mock 徽标；演示态改到状态词后缀或开发构建隐藏 |
| D3 | 7 行阶段表 `row_h=24, top=88`（`render_tk.py:368-410`） | 真实只有 `run→chatbox_ready`，其余 `○ pending` = 假进度；中部挤、底部三带仅隔 12–14px | 整表移除，改单点呼吸 + 状态词 + 真实秒数 |
| D4 | 阶段标签左对齐无裁剪 + 同行右侧耗时右对齐（`render_tk.py:401-410`） | 结构上只要标签变长就争宽撞字 | 取消共行结构；若保留必须左标签 `_clip` 并留右侧槽 + minGap |
| D5 | 字号点当像素用（14/10/9/8） | 偏大、层级不齐、CJK 行盒偏高 | 统一负字号 + DPI scale（§3.4） |

### 3.6 承载：Tk vs renderer vs Electron（推荐 + 分歧）

> 结论来自叶 D 的机制分析：**到 `chatbox_ready` 的时间主要花在 Electron 窗口 `ready-to-show` 之前，renderer 那时物理不存在** `[证据] WindowService.ts:69-106,190-198；startup_ui 先于 start_dev`。

| 维度 | A+ Tk splash（推荐基线） | B renderer overlay | C Electron 独立 splash 窗 |
|---|---|---|---|
| 覆盖窗口前空窗 | ✅ 独立进程，天然覆盖 | ❌ 覆盖不到 | ✅（Electron 段），仍漏 Python 前置段 |
| 首屏探针 / chatbox_ready 语义 | ✅ 零污染 | ⚠️ 遮挡时 `hasEnabledInput` 只看 `offsetParent` → 名义就绪风险 | ✅ 零污染主 renderer |
| 高级感 / 排版可控 | △ Canvas 手绘，有天花板 | ✅ CSS 最强 | ✅ HTML/CSS 强 |
| 写面 / 授权 | 仅 `startup_ui/**`（自建可写） | cherry 受控面（需授权） | 主进程 + build + 新 HTML（A 组 token，需授权，最大） |
| 打包 | 依赖 Python 运行时 | 随 Electron | 随 Electron |
| 风险 / 回退 | 最低；回退=保持现状 Tk | 高（空窗 + 诚实语义） | 中高（窗口生命周期 + 切换闪烁） |

- **推荐 A+**：机制最准、风险最低、现有 130 测试的投影/engine/headless 全复用；呼吸灯复用现有 `status`，无需新 IPC/契约。
- **唯一让步**：Tk 的「高级感」天花板低于 CSS（无真圆角/真阴影）。**若人类判定「高级感不可妥协」→ 升级 C（Electron 独立 splash 窗）**，但写面/授权/切换风险显著上升，且仍漏 Python 前置段。**B 不推荐**（覆盖不到窗口前 + 诚实语义风险）。
- **回退**：保持当前 Tk + 只加呼吸灯（最小可用）。

---

## 4. 预热呼吸灯（chatbox 内）

> 立场：**预热是后台维护，不是前台仪式。** 主视图只允许存在一个 10px 的点；文字只在 hover/focus 时出现。

### 4.1 状态机（冻结五值 + failed tone）

保留现有 `data-prewarm` 五值：`idle / prewarming / prewarmed / degraded / blocked`。`failed` 不新增第六值，作为 `degraded` 的 tone（`data-prewarm-tone="failed"`）——理由见 §10 裁决 Q5。

| 状态 | 唯一事实源 | 主视图视觉 | 停留 / 转出 |
|---|---|---|---|
| `idle` | 无进行中预热；或挂载前已完成；或已淡出 | 不显示，0×0，DOM 不存在 | 观察到新 `prewarming` |
| `prewarming` | `status().state === 'prewarming'` | 10px 黄点 + 软光晕，慢呼吸 | 直到终态 |
| `prewarmed` | **本次挂载内亲眼看到** `prewarming → prewarmed/ready` | 10px 绿点，无缩放，一次柔和收光 | **800ms 停留 + 420ms 淡出 → 卸载** |
| `degraded` | `state === 'degraded'` | 10px 琥珀点，极慢低幅呼吸 | 持续，直到重试/新操作 |
| `degraded(tone=failed)` | `state === 'failed'` | 10px 橙红点，慢呼吸 | 持续 |
| `blocked` | `state === 'blocked'` 且原因不是「模式不适用」 | 10px 红点，低幅呼吸 | 持续，不自动消失 |

**迁移图（ASCII）**：

```
                   新 operation status=prewarming
      ┌──────────────────────────────────────────────────┐
      ▼                                                  │
 ┌─────────┐                                       ┌────────────┐
 │  idle   │                                       │ prewarming │
 │  0×0    │                                       │   黄呼吸   │
 └─────────┘                                       └─────┬──────┘
      ▲                                                  │
      │ 挂载即终态→idle / 绿淡出完成 / engaging让位        ├─ prewarmed/ready ─▶ 绿点(800ms)→420ms淡出→卸载
      │                                                  ├─ degraded/failed ─▶ 琥珀/橙红（持续）
      │                                                  └─ blocked ─────────▶ 红（持续）
      └──────────────────── retry / 新 operation ─────────────────────────────┘
```

**迁移守卫（必须实现为纯函数，可单测）**：

- **G1 绿只认亲眼过渡**：仅本次挂载内先见 `prewarming` 再见 `prewarmed/ready` 才绿；挂载即 `prewarmed/ready` → 直接 `idle`，**不补闪绿**。
- **G2 operationId 换代会重置**：`status().operationId` 变化 = 新操作，清空本地动画/忽略/stale。
- **G3 engaging 让位**：`madokaPhase !== 'idle'` 或 `state==='engaging'` → 灯 120ms 淡出，landing 演出接管，演出里不出现预热步骤。
- **G4 错误持续**：`degraded/failed/blocked` 不因时间/轮询/重渲染自动消失。
- **G5 stale 不改判**：轮询失败只标「状态未确认」，不把黄改绿、不把黄改红、不新造终态。
- **G6 不适用即隐藏**：`blocked` 原因为 `lazy_runtime_disabled` 或 `EUREKA_PREWARM=0` → 视为 `idle`（该模式没有预热，不是错误）。

### 4.2 位置 / 尺寸 / 安全区（含「右下角」口径分歧）

**先摊开分歧**：人类原话「chatbox 的右下角」；但 chatbox 输入卡横跨底部，**字面窗口右下角被输入卡占用**，放灯会遮挡输入/发送。叶 C 的工程判定：唯一同时满足「右下感知 + 零遮挡 + hover 可达」的位置是**输入卡右上方**（视觉上仍在右下区域）。这是需人类确认的口径（裁决 Q1）。

| 项 | 值 |
|---|---|
| 锚点 | 输入卡容器（`InputbarCore` `position: relative`）右上方 |
| 定位 | `right: 18px`；`bottom: calc(100% + 10px)`（灯底距输入卡顶 10px） |
| 灯直径 | **10px**（不随步骤变化） |
| 光晕 | 4–5px 低透明度外圈 |
| 命中区 | **24×24px** 透明按钮（最小点击目标）；只有这 24px 接收指针 |
| z-index | 灯 30 / popover 31（消息层之上、全局 modal 之下） |
| 响应式 | 视口 < 520×600 或输入卡 > 45vh 时隐藏（宁可不显示，不遮输入） |

**不遮挡判据（实现时 `getBoundingClientRect()` 复核）**：① 24×24 热区与输入卡 / textarea / 发送键矩形**不相交**且间距 ≥ 8px；② 热区落在聊天内容区内、右侧留 ≥12px；③ 若高度不足以同时满足 ①②→**隐藏灯**，不得上移覆盖输入卡；④ 输入卡下方 18px（顶栏 10px）缝隙不放灯（放不下 24px 热区，popover 会压发送键）。

**pointer-events**：外层容器 `pointer-events:none`；灯按钮 `auto`；光晕 `none`；popover 关闭时 `none`。⇒ 热区外所有点击（消息/输入/发送）正常穿透，预热期间**不 disabled 任何输入**。

### 4.3 呼吸 / 变绿 / 淡出参数

| 阶段 | 参数 |
|---|---|
| 黄呼吸 | 周期 **2400ms**；透明度 0.40↔0.85；缩放 0.92↔1.00；光晕 0→5px rgba(琥珀,.16)；`cubic-bezier(.45,0,.55,1)` |
| 变绿 | 颜色 160ms ease-out（→ `#30A46C`）；停留 **800ms**（hover/聚焦时暂停） |
| 淡出 | **420ms**：opacity 1→0 + scale 1→0.78，ease-in；结束后 **DOM 卸载** |
| 琥珀 degraded | 2800ms / .55↔.95；不缩放 |
| 橙红 failed | 2600ms / .55↔.95；不缩放 |
| 红 blocked | 2000ms / .65↔1.00；不缩放 |
| hover 暂停 | 悬停/聚焦暂停淡出；移开 200ms 后继续；从变绿起硬上限 6000ms |
| 低动态 | `prefers-reduced-motion`：去缩放/位移，黄呼吸 3000ms 仅透明度，绿淡出 200ms |

> **为什么 2400ms**：13.5s 预热最多呼吸约 5.6 次，是「背景呼吸」不是「加载动画」。**为什么绿只留 800ms**：这是一次完成的余光，不是让用户盯的成功页。

### 4.4 Hover popover：真实阶段的「演出」

> 「演出」只来自**已存在的事实**：状态、耗时、失败原因。**没有「正在 47%」**——运行时无总工作量权重，百分比只能是假的。

- 几何：灯上方右对齐；宽 272px（`max-width: min(272px, calc(100vw-32px))`）；最大高 320px（内部滚动）；圆角 12px、内边距 12/14px。
- 动效：展开 120ms（opacity + translateY 4→0 + scale .985→1，ease-out）；收起 90ms；打开延迟 120ms、关闭延迟 200ms（允许鼠标移入面板）；灯与面板间 10px 透明可命中桥；行入场 24ms stagger；对勾 SVG 描边 180ms；进行中小点 1.2s 低幅呼吸。
- 行结构（固定顺序，不按耗时排序，位置稳定）：`kernel → bridge → api → models → agent`。
  - 图标：`✓` 完成 / `◐` 进行中 / `·` 未开始 / `⤼` 已跳过 / `!` 已降级 / `×` 失败。
  - 名称：内核 / 桥接 / 接口 / 模型 / 智能体。
  - 耗时：完成取真实 `durationMs`；`0` 显示「瞬间」；**api/models/agent 这类 0ms 步骤不画耗时条、不抢镜**（kernel/bridge 是真实成本）。`[判断]`（整合叶 A 的「0ms 不抢镜」与叶 C 的「五步固定位置」）
  - 失败行第二行给一句人话原因（最多两行截断），不显示内部码。
- 键盘可达：灯是 `<button tabIndex=0>`，`aria-label` 例「eureka 预热状态：正在准备」；Enter/Space 开合、Esc 关、焦点返回；`aria-expanded` 同步；`aria-live=polite` **仅播报终态一次**，不逐步骤播报；触摸设备点按切换。

### 4.5 IPC 数据源：诚实优先

| 源 | 用途 | 原因 |
|---|---|---|
| `status()` | **唯一状态源**：`state`、`steps[step].status`、`durationMs`、`error`、`operationId` | 单飞 operation 的最新快照，不因事件条数截断失真 |
| `events(limit)` | **仅补充/取证**：`steps` 缺 `durationMs` 时读已完成事件 | append-only 可能有上限，**禁止用它重建进度** |

- 轮询节奏：idle 1000ms；存在 running 步骤或 popover 打开 500ms；`document.hidden` 2000ms 或暂停；连续失败保持原色、不加速重试风暴。
- **stale**：连续 3 次失败（≈3s）→ `data-prewarm-stale="1"`；灯保持原色，popover 加一行「状态暂时读不到，预热可能仍在继续」；恢复后清除。
- **挂载即终态**：`prewarmed/ready` → idle（不补绿）；`degraded/failed/blocked` → 直接显示对应灯；`cancelled`/无 operation → idle。
- **防伪造不变量**：① 绿色只来自同 operation 的 `prewarming→prewarmed`；② 不得因「超过预期时长 / steps 全非 pending / events 出现 prewarm_done」补绿（events 可能是旧 operation）；③ 不显示百分比/预计剩余；④ 断流时宁可黄点继续呼吸，也不让绿点出现——**「不知道」比「假完成」诚实**。

### 4.6 失败 / 重试 / 终止

- `degraded`：琥珀常亮，popover 一句话 + 动作「重试 / 查看日志」。
- `failed`：橙红 tone，popover「预热没有完成」+「重试 / 查看日志」。
- `blocked`：红常亮，popover「预热暂时被挡住」+「稍后重试 / 查看日志」。
- **「回 chatbox」不放进本组件**（灯已在 chatbox 内，无动作语义）；它只属于 eureka 侧错误提示。
- **不弹 toast / modal**，不阻断聊天；失败动作最终走既有 `start_dev` / retry 通道（实现时核对，不在本构思锁死）。

### 4.7 与 splash 的交接

```
应用启动 →（若有 splash 显示）
  → chatbox_ready → splash 收束（≈900ms）退出
  → splash 退出 + 120ms → 呼吸灯 armed（只观察，不触发）
  → status=prewarming → 黄呼吸 → status=prewarmed → 绿 → 淡出 → 卸载
  → 之后 idle，直到新 operation
```

- splash 未退出：灯不挂载/不可见；splash 期间预热已完成：**不补闪绿**，直接 idle。
- 用户点击进入 eureka（`engaging`）：灯 120ms 淡出，landing 演出接管，演出里无预热步骤。
- **单一状态面**：chatbox 内只允许这一个预热面；`MadokaSwitch.tsx` 现有 `PrewarmHint`（左上角 degraded/blocked）在 chatbox 侧应退役/隐藏，避免同一错误两处出现。
- **单轮询**：beacon 与 `MadokaSwitch` 不得各自 `setInterval` 调 `status()`——状态提升到共享 hook/store，由一个消费者轮询、多处订阅。

---

## 5. 文案 Deck（中文，逐状态；主视图无元信息）

### 5.1 启动 splash

| 状态 | 主文案 | 副行 | 说明 |
|---|---|---|---|
| waiting | `正在准备` | （无） | 或极简留白，仅呼吸环 |
| running | `正在打开` | `{真实秒数}s`（可选） | 不写阶段名/百分比 |
| ready | `就绪` | `用时 2.1s` | 绿勾收束，~900ms 后关闭 |
| failed（hold） | `启动失败` | 一句人话原因（单行省略） | 按钮：`查看日志` `关闭` |
| degraded（hold） | `聊天已可用` | 一句人话原因 | 按钮：`继续` `查看日志` |
| undecidable（hold） | `状态暂时无法确认` | （无） | 按钮：`查看日志` `关闭` |

### 5.2 预热呼吸灯（主视图零字）

| 状态 | 可见文字 |
|---|---|
| idle / prewarming / prewarmed | **无**（仅点） |
| degraded / failed / blocked | **无**（仅点） |

### 5.3 Hover popover

| 状态 | 标题 | 副标题 | 行内容 | 动作 |
|---|---|---|---|---|
| prewarming | `正在准备 eureka` | `你可以继续聊天，好了它会自己退场。` | 内核 7.3 秒 ✓ / 桥接 6.1 秒 ✓ / 接口 进行中 / 模型 未开始 / 智能体 未开始 | 无 |
| prewarmed | `准备好了` | `需要时点左上角进入 eureka。` | 五步最终状态与耗时（0ms 显「瞬间」） | 无 |
| degraded | `预热完成，但部分能力受限` | `聊天不受影响；eureka 的部分功能可能暂时用不了。` | 五步 + 降级步骤一句话原因 | `重试` `查看日志` |
| failed | `预热没有完成` | `聊天不受影响；可以再试一次。` | 五步 + 失败步骤一句话原因 | `重试` `查看日志` |
| blocked | `预热暂时被挡住了` | `启动条件或资源不满足；聊天不受影响。` | 已到达步骤 + 阻塞原因 | `稍后重试` `查看日志` |

### 5.4 坏例 → 好例（针对现状痛点）

| # | 坏例（现状） | 好例 | 治什么 |
|---|---|---|---|
| 1 | `kernel cold start ready http://127.0.0.1:23336 (pid=26212)` 与右侧 `7.5s` 挤同一行被截断 | hover `内核` 右对齐 `7.3 秒 ✓`；原串只进日志 | 字重叠 + 技术泄漏 |
| 2 | `78% · 4/5` | 黄呼吸点（无百分比）；hover 给真实耗时 | 假进度 |
| 3 | 5 行等权阶段表，`api/models/agent` 各占一行 `0.0s` | 五步固定位置但 0ms 显「瞬间」、不画耗时条 | 0ms 抢镜 |
| 4 | `启动降级：chatbox 可用；可继续或强制终止` | `预热完成，但部分能力受限` / `聊天已可用` | 生硬 + 术语堆砌 |
| 5 | `无法确认状态` / `UNDECIDABLE` / `seq 9` 上界面 | 主视图不出现；日志记；用户面最多 `状态暂时无法确认` | 元状态外泄 |
| 6 | chatbox 才 2.1s，splash 却铺 7 行 + 进度条 + `已用 0.0s` | 单行 `正在打开` + 大留白 | splash 塞爆 |
| 7 | `error E_BRIDGE_SPAWN_FAILED / bridge spawn failed (port 8770)` | `本地桥接服务没有就绪` + `重试` | 错误码泄漏 |
| 8 | `让我为你点亮引擎吧～` | `正在打开` | 刻意拟人 |

**禁用词清单（实现后用 DOM 文本扫描钉住）**：`phase_id / seq / evidence_ref / UNDECIDABLE / honest probe / http / pid / 端口 / 内部码 / 百分比 / % / 预计剩余 / 剩余时间 / 进度条 / 加载中…`（不带真实阶段名的泛化占位）。

---

## 6. 视觉规范（Solarized Light tokens）

| 用途 | token | 值 |
|---|---|---|
| 背景 | BASE3 | `#fdf6e3` |
| 卡片 / 极淡分隔 | BASE2 | `#eee8d5` |
| 次文字 / 秒数 | BASE1 | `#93a1a1` |
| 主文字 | BASE01 | `#586e75` |
| 强调 / 工作中 | BLUE | `#268bd2` |
| 成功 / 就绪 | GREEN | `#859900`（灯用更正的 `#30A46C`） |
| 警告 / 降级 | YELLOW | `#b58900`（灯琥珀 `#E8B04B` / `#F5B301`） |
| 失败 | RED | `#dc322f` / 橙红 tone `#E5484D` |

- **字号层级**：词标 12/600；状态词 15/600；副行 12/400（数字 Consolas 11 tabular）；按钮 12/500。splash 与 popover 一致。
- **字体**：中文 Microsoft YaHei UI；英文词标 Segoe UI Semibold；数字 Consolas。
- **圆角/阴影/留白**：splash Tk = 实心矩形（无真阴影，接受）；renderer/C = 14px 圆角 + `0 12px 32px rgba(0,43,54,.12)`；splash 四周边距 28px，元素间 ≥6px（见 §3.2 不等式）；popover 圆角 12px。
- **动效曲线**：入场 ease-out-quint；呼吸 ease-in-out-sine；淡出 ease-in；禁止回弹/弹跳。一屏最多 2 个彩色语义点。

---

## 7. 信息架构（主视图 / hover / 永不显示）

| 层级 | 主视图 | hover | 永不显示（用户面） |
|---|---|---|---|
| 启动 | 一句话主文案 + 呼吸环（+ 可选真实秒数） | —（splash 期不 hover） | 阶段表、进度条、百分比、按钮（非 hold 态） |
| 预热进行 | 仅琥珀呼吸点，无字 | 标题 + 真实五步（0ms 去权重）+ 真实耗时 | pid/port/http/avail_mb/seq/run_id/evidence_ref/phase_id |
| 预热完成 | 绿点 → 渐隐消失 | 五步终态 + `需要时点左上角进入` | 同上 |
| degraded/failed/blocked | 对应颜色常亮点，无字 | 一句人话 + 一个动作（重试/日志） | 错误码、堆栈、内部枚举 |

> **三值不变量**：主视图 = 人类语言 + 颜色；hover = 人类语言的细节；技术事实永不进用户面（只进日志 / 既有详情折叠）。

---

## 8. 三套方向对比（A / B / C）与推荐

> 三套是**整体设计方向**（文案 + 信息密度 + 表达气质），不是三个独立组件。

| 维度 | **A 极简留白（推荐）** | B 任务控制 | C 呼吸叙事 |
|---|---|---|---|
| splash 主文案 | `正在打开`（单行） | `正在启动 Eureka` + 副句 | `正在把你接进来`（拟人） |
| 预热灯 | 纯点，无环无字 | 点 + 2 段细分环 | 纯点 |
| hover 信息量 | 低（真实耗时 + 折叠 0ms） | 中（分段环 / 已有秒数 / 粗估「约 14s」） | 低（叙事化） |
| 假进度风险 | **最低** | 中（分段环/粗估≈14s） | 低 |
| 生硬 / 刻意风险 | **最低** | 中（像控制台） | **最高（卖萌，正撞人类反感项）** |
| 气质 | 安静自信 | 精确可控 | 温暖拟人 |

**推荐：A「极简留白」，仅在 hover 内借用 B 的结算表格严谨度（固定五行、右对齐真实耗时、0ms 显「瞬间」）。**

理由（对齐「机制准确 + 精简 + 自然」）：A 只留真实成本阶段、0ms 不抢镜、无假百分比 `[判断]`；B 的分段环与「约 14s」虽诚实但重引入「仪表盘」感，易回潮成技术味；C 的拟人正是「生硬刻意」高发区，与人类明确反感项冲突。A 靠「灯的安静在场 + 一次 hover 的确定性」满足「不让人猜」，不靠常驻解释。

**人类可选的取舍**：
- 想要更强「进度感」→ 采 B 的分段环，但要接受仪表盘气质与「约 14s」粗估。
- 想要更温暖 → 采 C，但风险最高，需明确接受拟人。
- 想要更克制 → A 再删掉 splash 的秒数，只留呼吸环。

---

## 9. 实施边界 / 风险（若采纳后才会触碰，本稿不改任何文件）

### 9.1 预计写面（文件级，标注授权属性；**本稿未修改任何代码/配置/进程**）

| 预计写面 | 归属 | 需人类授权？ | 备注 |
|---|---|---|---|
| `modules/模块0_核适配层/startup_ui/render_tk.py` | 自建 §4.1 | 否（走 rules-6 变更档） | splash 视觉升级 |
| `modules/模块0_核适配层/startup_ui/app.py` | 自建 §4.1 | 否 | 关闭条件由 `prewarm_done` 前移到 `chatbox_ready` 交接 |
| `startup_ui/tests/test_runtime_closeout.py`、`test_app_lifecycle.py` | 自建 §4.1 | 否 | 随交接点调整断言（非作废） |
| `cherry-studio-v1.9/src/renderer/src/components/Eureka/<呼吸灯新组件>.tsx`（新增） | **cherry 受控面（未列名）** | **是** | 右下角呼吸灯 |
| `cherry-studio-v1.9/src/renderer/src/App.tsx`（挂载） | **cherry 受控面（未列名）** | **是** | 或改挂 `MadokaSwitch.tsx`（C 组）但布局受限，需核对 |
| `cherry-studio-v1.9/src/renderer/src/i18n/locales/*.json`（文案） | C 组（仅 `eureka.*`） | 否（限 key 追加） | 不得删改他支线 key |

> **明确不触碰**：`public/**`（契约保护）、`opencode/**`（基线零改动）、`packages/shared/IpcChannel.js`（不在授权）。

### 9.2 风险清单

1. **Tk vs renderer 高级感缺口**：A+ 用 Tk 最稳，但难以达到 CSS 质感；若人类不接受，须升级 C（Electron splash，写面/授权最大）。**这是本稿最需要人类拍板的架构取舍。**
2. **首屏探针诚实性**：renderer overlay（B）可能在被遮挡时仍发 `chatbox_ready`（`hasEnabledInput` 只看 `offsetParent`），**故不推荐 B**。
3. **交接点前移的连带**：splash 从「等 `prewarm_done`」改为「`chatbox_ready` 即收」，`_is_terminal` / closeout / lifecycle 测试需同步改断言（约 2 个测试文件，非作废）。
4. **单一状态面 / 单轮询**：必须退役 `MadokaSwitch` 的 `PrewarmHint` 或改为共享订阅，否则同一错误两处出现、1s 轮询翻倍。
5. **打包**：Tk 依赖 Python 运行时；若未来要免 Python 分发，需评估 C。
6. **像素级美术无自动断言**：截图/人眼为证据；renderer 组件可走 `renderer-browser`（§4.8），Tk 无测试可直接断言。
7. **不遮挡判据需实现期 `getBoundingClientRect()` 复核**：不同主题 / 右侧栏 / 窄窗下输入卡尺寸变化，必须回归。

### 9.3 现有 130 测试影响

- `runtime_engine` / `engine` / headless replay 投影**全复用**（事件契约不变）。
- 仅编码「在 `prewarm_done` 关闭」的 closeout / lifecycle 子集需随「改在 `chatbox_ready` 交接」调整；投影测试不改。
- startup_ui 15 个测试文件均为 Python，**无测试 import `render_tk`** `[证据]` ⇒ splash 视觉改动不破坏现测；呼吸灯为 renderer 新增，走 `renderer-browser`。

---

## 10. 待人类裁决的开放问题（≤6，选择题式）

> 以下每个问题都会直接影响实现；建议在进入二次调优前先定。

**Q1｜预热灯位置口径**
- (a) **输入卡右上方 10px、右对齐 18px（推荐）**：零遮挡、hover 向上展开、与发送键无冲突。
- (b) 严格贴在输入卡下方缝隙：更「字面右下角」，但缝隙放不下 24px 热区、popover 会压发送键。
- (c) 窗口右下角 fixed：有右侧栏时不在 chatbox 内，窄窗会撞发送键/侧栏。

**Q2｜启动 splash 载体**
- (a) **A+：保留 Tk splash（到 `chatbox_ready`）+ 呼吸灯（推荐，风险最低）**。
- (b) C：Electron 独立 splash 窗（高级感最好，但写面/授权/切换风险最大，仍漏 Python 前置段）。
- (c) B：renderer overlay（不推荐：覆盖不到窗口前 + `chatbox_ready` 诚实风险）。

**Q3｜设计方向定档**
- (a) **A 极简留白（推荐）**；(b) B 任务控制；(c) C 呼吸叙事；(d) A 主体 + B 的 hover 表格严谨度（主推实现形态）。

**Q4｜hover 阶段粒度**
- (a) **五步固定位置 + 0ms 显「瞬间」、不画耗时条（推荐：稳定且不抢镜）**。
- (b) 只显真实耗时 2 阶段（内核/桥接）+ 折叠其余为「其余 3 项已就绪」。
- (c) 只显总状态一句话，不给阶段。

**Q5｜`failed` 是否独立第六态**
- (a) **不新增 `data-prewarm` 值；`failed` 作为 `degraded` 的橙红 tone（推荐，五值冻结）**。
- (b) 新增第六态 `failed`（独立值/色/测试）。
- (c) 不区分 failed 与 degraded，统一琥珀，仅文案不同。

**Q6｜错误态可忽略策略**
- (a) **仅 `degraded/failed` 允许「先不管」（当前 operation 内隐藏，下次预热再现）；`blocked` 不允许（推荐）**。
- (b) 三种错误都允许忽略。
- (c) 三种都不可忽略，必须重试成功或切换模式。

---

## 附录：叶原稿索引

| 叶 | 文件 | 贡献 |
|---|---|---|
| A 文案 / 信息架构 | `test_reports/f43/ui3/leaves/leaf_A.md` | 三套文案 deck、删除清单、坏例→好例、A 推荐 |
| B 启动动画 / 布局 | `test_reports/f43/ui3/leaves/leaf_B.md` | 380×200 像素规格、不重叠证明、动效、反例诊断、DPI 坑 |
| C 预热呼吸灯 | `test_reports/f43/ui3/leaves/leaf_C.md` | 五态状态机、位置安全区、hover、IPC 诚实对接、机测锚点 |
| D 架构可行性 | `test_reports/f43/ui3/leaves/leaf_D.md` | Tk/B/C 对照、A+ 推荐、写面与授权、130 测试影响 |

> **证据 vs 判断**：本稿 §3.1/§4.1/§4.5 的机制与字段、§9.3 的测试现状均有源码/日志支撑；所有 px / ms / 颜色 / 圆角 / easing 数值均为**设计提案**，非实测最优，等待人类在二次调优中取舍。
