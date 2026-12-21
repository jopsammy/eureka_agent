# 集群树动效语法与全屏标签实时求解（设计研究稿）

> 日期：2026-10-22
> 性质：**设计研究，不写样张、不改生产代码**。本文只描述可落地的语法、参数与判据；生产实现待人类裁决后另行开单。
> 输入：人类第二轮反馈 §七（重点 3/7/8）、V1/V2/V3/V4 样张与 NOTES、V4 `final_1600_fullscreen.png`、生产只读代码 `ClusterTreeIso.tsx` / `clusterIso.ts` / `clusterTree.ts` / `ClusterTreeTrigger.tsx`。
> 输出目录：`test_reports/f27/redesign/design/`（本文 + 同目录参数小文件）。

---

## 0. 结论先行

1. **动效只做三件事**：节点说“我在什么状态”、连线说“谁在向谁流动”、镜头说“我正在看哪里”。除此之外一律不动。
2. **默认方案 = D2**：running 呼吸 + running 边线流动；blocked 用“双拍”而非平滑呼吸；completed / terminated 一律静止；空闲零动画、零 rAF。
3. **状态不能只靠颜色**：每个状态 = 颜色 + 立方体填充/缺口 + 顶面符号 + 环形态 + 动效节奏，五通道至少三通道可读。
4. **全屏标签不是“全显示”**：按舞台面积、可见节点数、缩放和碰撞算预算；按“集群驾驶员”优先级排序；用迟滞稳定成员；异常/焦点/hover 强制保留。
5. **标签不是卡片**：主推“贴地墨字 + 短引线”；立方体侧面铭牌只给分支根；治理聚合只在 HUD/dock 显示一行，其余 hover 才展开。

---

## 1. 证据、现状与边界

### 1.1 已读证据

| 证据 | 关键事实 |
|---|---|
| 人类反馈 §7.1-3 | V3 动效“颜色 + 节点动效直接传达状态；关系线流动表达关系与流动”，但要吸收思想，不照搬；保持朴素、配色克制、极简几何 |
| 人类反馈 §7.1-7 | 全屏常驻标签“形式/标签框常驻难看，密度失控”；应实时求解，按镜头与视野决定常驻谁；到上限后按“集群驾驶员更关心什么”排序；V3 的“呼吸 + 颜色 + 恰当文字 + 图例变化”最接近意图 |
| 人类反馈 §7.1-8 | 点击后镜头自动聚焦；点击后提供“跳转会话”，直接进入 subagent 会话做动态审查 |
| V3 NOTES | 放射轨道；running 呼吸（约 2.86s 周期）+ 旋转弧；running 边上粒子流动（`drawParticles`）；blocked 虚线 + 脉冲；terminated 断环；idle 完全静止；全屏标签碰撞稀疏（live 18/18、large 75/90） |
| V4 NOTES / 截图 | 默认 0 标签；全屏 23/23；large 77/96；标签为文字 + 3px 浅色 halo（在沙色底上近似白框）；hover 卡为白底圆角卡片；1600 全屏常驻 23 个已显拥挤 |
| V2 NOTES | breathe 3.1s；running 边线 `edgeFlow 2.4s`；静态时 `animation:none`；整体是“暖纸/建筑图板”而非卡片堆叠 |
| D1 参考图（外部备份路径，1440×900） | 近黑底、等轴测白色立方体、细轨/薄片；标签是**深色小卡 + 白字**，只挂在关键节点上，不是全节点；选中标签有强调；整体留白很大 |
| D4 参考图（外部备份路径，1440×900） | 近黑底、水平生长主干 + 细枝 + 芽点/叶片；标签是**裸白字 + 次级日期行，无卡片**，只标里程碑；静态时完全安静；信息靠“生长位置”而非文字堆叠 |
| 生产 `ClusterTreeIso.tsx:34-41` | `running` 与 `completed` 同为 `#e8e4dc`（**同色，违反人类意图**） |
| 生产 `ClusterTreeIso.tsx:248-289` | 每个非根节点无条件渲染标签；固定宽度 164/130；无全屏/预算/视口裁剪 |
| 生产 `clusterIso.ts:123-163` | 标签候选位 6 个 + 24 次兜底下移；以碰撞为主，无优先级、无预算、无迟滞 |
| 生产 `ClusterTreeTrigger.tsx:69-84` | 入口只有呼吸点；无全屏、无镜头、无标签求解 |
| 生产 `clusterTree.ts:120-130` | 6 桶口径清楚：running{spawning,running,settling} / blocked / requested / completed{succeeded} / terminated{failed,cancelled} / unknown |

### 1.2 证据边界（必须如实登记）

- 用户提到的“参考 D1/D4 图”已按 `20261022_模块0_f27集群树视觉交互重构.md` §二给出的外部备份路径读取：`D:\2024备份和迁移\2024备份和迁移\f复旭文件\h彗星计划相关\其他资料\Eukaryon_Project\progress-tree-mockup\_shots\d1-2026-09-18T11-36-21-809Z.png` 与同目录 `d4-2026-09-18T11-39-49-104Z.png`；本文只引用其风格事实，不把图片复制进仓库。
- **D1/D4 对本设计的两条直接约束**：① 标签是“关键节点才有的裸字/小卡”，不是全节点常驻；② D4 的裸字（无底板）比 D1 的深色小卡更接近“朴素、克制”，因此 L1 以 D4 为参照，D1 的卡片形式不照搬；立方体几何与等轴测空间以 D1 为参照。
- 本文所有时间、尺寸、数量都是**建议初始参数**，不是生产契约；实现时应放入单一配置点，并以机测数据校准。

---

## 2. 动效语法三分法

### 2.1 三类动效的所有权

| 类别 | 所有权 | 回答的问题 | 允许的持续 | 禁止 |
|---|---|---|---|---|
| **状态动效** | 节点 | 这个节点现在是什么状态？ | 只有 running 允许持续呼吸；blocked 允许低频双拍；其余一律一次性 | completed/terminated/unknown 持续动画；全屏所有节点一起呼吸 |
| **关系动效** | 父子线 | 谁在向谁流动？还活着吗？ | 只有 running 边允许持续流动；settling 允许 600ms 内减速 | 全图边线一起流；completed 边流动；用边线颜色表达状态而丢掉分支色 |
| **镜头动效** | 视口 | 我正在看哪里？ | 只在显式动作时 240–420ms 过渡 | 空闲漂移、自动旋转、常态视差、每帧微动 |

> 第 4 类“环境动效”（星点、星云、扫描线、背景呼吸）在本设计中**不设常驻**。全屏进入时允许一次 320ms 的淡入，之后必须静止。V3 的星点/轨道刻度可以保留为静态景深，但不参与循环。

### 2.2 状态动效：9 态逐条

下表是 D2 的完整语法；D1 只取“静态列”，D3 只在 D2 上叠加一次性生长/粒子，不改变状态语义。

| 状态 | 桶 | 立方体 | 顶面符号 | 环 | 动效 | 时长/周期 | 持续？ |
|---|---|---|---|---|---|---|---|
| `spawning` | running | 体 75% + 上升 core | 上升点 | 完整细环 | 环向外扩张一次 → 进入呼吸 | 700ms 一次性 | 否 |
| `running` | running | 实心体 + 琥珀核心 | 实心点 | 完整环，随呼吸变亮 | 呼吸：透明度 0.55→1，缩放 1→1.035 | 3.2s（3.0–3.4s，按 id 相位错开） | **是** |
| `settling` | running | 实心 + core 收束 | 收束点 | 完整环，渐隐 | core 收束 420ms → 静止 | 一次性 | 否 |
| `blocked` | blocked | 紫实心（三面 78/50/32%） | 双竖条 `‖` | 缺口环（2×18°） | 双拍：两次 120ms 亮起，其余时间静止 | 2.4s | **是（低频）** |
| `requested` | requested | 虚线空心 | 空心菱形 | 无 | 淡入 160ms → 静止 | 一次性 | 否 |
| `succeeded` | completed | 骨白实心（无强调色） | 无（或短横） | 无 | 沉降：缩放 1.06→1，填充 0→1 | 240ms 一次性 | 否 |
| `failed` | terminated | 锈红实心，侧面更深 | 裂纹 | 断环 22° | 闪一次（1→0.7→1）→ 静止 | 240ms 一次性 | 否 |
| `cancelled` | terminated | 暗锈红实心 0.86 | 竖切 | 断环 36° | 塌缩 1→0.96→1 → 静止 | 200ms 一次性 | 否 |
| `unknown` | unknown | 点线空心，12% 淡填 | 无 | 无 | 无 | — | 否 |

补充规则：

- **`settling` 不是 completed**：它仍在 running 桶，但必须“停止呼吸、停止边流”，用 600ms 的静止告诉人“正在收口，不再有新动作”。
- **`blocked` 的双拍不是平滑呼吸**：平滑 = 活着；双拍 = 卡住。两者必须在节奏上可区分，而不只是颜色。
- **`failed` 与 `cancelled` 共用 terminated 桶，但形状必须分开**：裂纹 vs 竖切；文案分别“失败/异常终止”与“人类终止/随上游终止”。不允许只换文字。
- **状态变化的一次性动效不得排队**：同一节点在 200ms 内多次变状态，只播放最后一次；避免“动画追赶”。
- **与 `geometry-spec` 的边界**：`geometry-spec` 把 blocked 的 core 动画标为 `none`；D2 的 blocked 双拍是**外环/光晕的低频叠加**，不改变 cube 本体。若 geometry 严格禁止 blocked 任何动画，则以 geometry 为准，D2 退化为静态双竖条（D1 本来就静态）。completed 的 240ms 沉降只发生在“进入完成”的一次性过渡，之后 `animationName === 'none'`。

### 2.3 关系动效：方向、速度、停走

| 边状态 | 线型 | 动效 | 速度/周期 | 颜色 |
|---|---|---|---|---|
| running | 实线 1.0–1.6px | 虚线流动，方向 **父→子** | 2.0s 走 12px（约 6px/s） | 分支色 |
| settling | 实线 | 600ms 内从流动降到静止 | 末速 0 | 分支色，透明度降到 0.35 |
| blocked | 虚线 2/4 | **不流动**；保留虚线“断点” | — | 分支色 + 琥珀端点 |
| terminated | 断线 3/5 | 不流动；一次性“断口”出现 | — | 分支色降到 0.3，断口处 2px 红点 |
| completed | 细实线 0.9 | 不流动 | — | 分支色 0.18 |
| requested | 点线 1/3 | 不流动 | — | 分支色 0.25 |

关键纪律：

- **边线颜色 = 分支身份；边线节奏 = 状态**。不要把 running 边改成状态色，否则 A/B/C 分支一忙就全变成同一种颜色。
- **流动只从父到子**。如果视觉上出现“子→父”，会被读成“结果回传”，与“委派下行”语义冲突。
- **流动速度按屏幕像素恒定**，不随 zoom 变化；缩小时宁可少画几条，也不要让线变成高速蚂蚁。
- **同时流动的边上限**：D2 为 32 条（1600 宽），优先给“可见 + running + 靠近焦点”的边；其余 running 边保持静态实线，仅靠节点呼吸表达活着。
- **静止的边不参与动画预算**：CSS/SVG 动画只挂在 running 边上，数量受控。

### 2.4 镜头动效：只在动作时存在

| 动作 | 触发 | 过渡 | 参数 |
|---|---|---|---|
| 适配全图 | 首次进入 / `0` / 适配按钮 | 320ms `cubic-bezier(.2,.7,.2,1)` | 目标 bbox 占舞台 85%，最小缩放 0.45 |
| 聚焦子树 | **单击节点即聚焦**（人类 §7.1-8） | 320ms 同曲线 | 目标子树 bbox 占舞台 72%；选中节点落在舞台 55% 宽、50% 高处 |
| 回到上级镜头 | `Esc` / 面包屑 | 280ms | 镜头栈深度 8 |
| 全屏进入 | 全屏按钮 | 320ms | 先 fit 到 85%，标签在 fit 结束后出现 |
| 滚轮缩放 | 滚轮 | **无 tween，即时** | 以指针为锚；缩放中标签透明度 0.35、成员冻结；停止 140ms 后重解 |
| 拖拽平移 | 指针拖拽 | 即时 | 拖拽中标签跟随/降透明；停止 140ms 后重解 |
| 双击节点 | 双击 | 320ms | 聚焦整棵分支；与单击区分：单击=聚焦子树+详情 |
| 跳转会话 | 详情面板“跳转会话” | **不做镜头动画** | 直接路由到该 subagent 会话（人类 §7.1-8）；返回时按镜头栈恢复 |

禁止：

- 空闲漂移、自动旋转、随鼠标的常态视差（V3 的星点视差只作为一次性入场，不常驻）。
- 每帧对镜头做 spring；镜头不是“物理玩具”。
- 点击后还给一个“聚焦”按钮再点一次——这是人类明确否掉的交互。

### 2.5 节奏与预算（D2）

| 项 | 参数 | 理由 |
|---|---|---|
| running 呼吸周期 | 3.2s（3.0–3.4s 按 id 相位错开） | 对齐 `geometry-spec` 的 loop 3000–3400ms，也接近 V3（约 2.86s）与 V2（3.1s）；低于 2.0s 会焦虑 |
| 呼吸幅度 | 透明度 0.55→1；缩放 1→1.035 | 只做“微亮”，不做“放大缩小” |
| blocked 双拍 | 2.4s 周期，两次 120ms 亮起 | 低频、非平滑，读作“卡住” |
| 边流 | 2.0s / 12px | 可感知但不抢戏 |
| 状态一次性动效 | 160 / 200 / 240 / 420 / 700ms | 统一五档，禁止自定义散值；与 `geometry-spec` 的 700/420/240 对齐 |
| 同时呼吸节点 | ≤24 | 超过则按标签优先级取前 24，其余静态 |
| 同时流动边 | ≤32 | 超过则只保留前 32，其余静态 |
| D3 粒子 | ≤12，30fps，页面隐藏即停 | 防 CPU 与视觉噪声 |
| 最小周期 | 2.0s | 低于此值一律视为“闪烁” |

### 2.6 空闲与 reduced-motion

**空闲定义（必须可机判）**：

- `getAnimations()` 中 `iterations === Infinity` 的数量 = 0；
- 500ms 内通过 `requestAnimationFrame` 调度的回调数 = 0（用探针包裹计数）；
- 标签求解次数 = 0（除 resize/数据变化）；
- 画面像素在 500ms 内无变化（截图哈希相同；**排除 HUD 计时/时钟文本**，否则会把“计时器在走”误判为动效未停）。

**reduced-motion**：

- 强制切到 D1：无持续动画；一次性动效时长压到 0.001ms；
- 方向仍可读：边线中点每 48px 放一个静态小箭头（不流动）；
- 状态仍可读：颜色 + 填充 + 符号 + 断环全部保留；
- hover / 聚焦不做过渡，直接到位；
- D3 粒子、发光、生长动画全部禁用。

---

## 3. 三种动效强度 / 风格分歧

三档不是“换色”，而是**同一个静态骨架上的三种运动价值取舍**。切换 D1/D2/D3 不得改变布局、标签算法、状态语义。

> 命名提醒：本节 D1/D2/D3 = **动效档位**；与 §1.2 提到的参考图 D1/D4 不是同一命名空间，落地时不要混用。

### 3.1 D1 极简静态偏色（Static Tint）

- **状态如何一眼可读**：running = 实心体 + 琥珀核心 + 静态完整环；completed = 骨白实心 + 无 core + 无环；blocked = 紫色实心 + 双竖条；terminated = 锈红实心 + 断环；requested = 虚线空心。靠“填充/缺口/符号”读，不靠运动。
- **动效**：只在状态变化时 180ms 交叉淡入；其余时间完全静止。
- **噪声风险**：最低。风险是“看不出谁还活着”，尤其在大集群里所有节点都像静态图；需要用顶栏/底栏的 running 计数与“最近事件”一行补足。
- **CPU / 视觉疲劳**：几乎为零；长时间阅读最舒适；截图稳定，适合回归对比。
- **适合人群**：长时监控、工程审阅、弱动效偏好、低电量/远程桌面、`prefers-reduced-motion` 用户。
- **不适合**：需要“一眼看到工作正在发生”的演示场景。

### 3.2 D2 状态呼吸 + 线流（默认主推）

- **状态如何一眼可读**：running 呼吸 = 活着；blocked 双拍 = 卡住；completed 实心静止 = 完成；terminated 断环静止 = 终止；running 边流动 = 关系仍在传。看“哪里有微光、哪里有断点”即可，不必读文字。
- **动效**：running 呼吸 3.2s；running 边流 2.0s/12px；blocked 双拍 2.4s；其余一次性或静止。
- **噪声风险**：中等。控制在 ≤24 呼吸 + ≤32 流动；全屏大集群中，外围节点不呼吸（按优先级取前 24），避免“满屏呼吸”。
- **CPU / 视觉疲劳**：低。只用 transform/opacity + 受限的 `stroke-dashoffset`；空闲零 rAF；无粒子、无模糊大光晕。连续看 30 分钟不应疲劳。
- **适合人群**：默认日常监督、全屏驾驶舱、绝大多数用户。
- **边界**：如果实测 32 条 SVG 边流在 60fps 下有掉帧，降到 16 条或改用单 canvas 线层；不得牺牲状态语义。

### 3.3 D3 更强生长 / 粒子（Opt-in）

- **状态如何一眼可读**：在 D2 基础上，新增“出生生长”（从父节点方向 scale-in + 一次性径向环 + 末端芽点，参照 D4 的生长语汇）与“running 边上的少量粒子”（≤12，1 条边最多 1 粒）。状态仍由 D2 的五通道承担；粒子只做“流动感”的加法，不替代状态。
- **噪声风险**：高。粒子与标签争注意力；发光过强会让 terminated 的红色也“发光”，削弱异常感；生长动画在批量派发时会变成“烟花”。
- **CPU / 视觉疲劳**：中等。单 canvas 层、12 粒、30fps；页面隐藏暂停；大集群（>60）自动关闭粒子；`prefers-reduced-motion` 强制关闭。
- **适合人群**：演示、首次使用/引导、短时全屏观察、需要“沉浸感”的展示；**不作为默认**。
- **硬约束**：粒子不得覆盖标签；不得使用 `filter: blur()` 做发光（用径向渐变）；不得在 terminated/failed 节点上出现粒子；不得让生长动画延迟状态可读。

### 3.4 对比表

| 维度 | D1 | D2（默认） | D3 |
|---|---|---|---|
| 持续动画 | 0 | ≤24 呼吸 + ≤32 边流 | D2 + ≤12 粒 |
| 状态可读性 | 中（靠形状） | 高（形状+节奏） | 高，但可能被装饰干扰 |
| 噪声 | 极低 | 中 | 高 |
| CPU | ~0 | 低 | 中 |
| 视觉疲劳 | 最低 | 低 | 中高 |
| 适合 | 长时/审阅/弱动效 | 日常/驾驶舱 | 演示/引导 |
| 建议 | reduced 回退 | **默认** | 手动开启 |

> 选择建议：**D2 为默认，D1 为 reduced/低功耗回退，D3 为显式 opt-in**。三档共用同一套静态骨架与标签求解，切换不改变任何状态语义。

---

## 4. 颜色 + 形状 + 动效组合编码

### 4.1 调色原则

- 基底保持暖砂/暖墨（V2/V4 方向），不回到 V3 的深青太空。
- 状态色只用于“状态通道”；分支色只用于“边线 2px + 节点角上 3px 点”，**分支色不得填充立方体**。
- 同一主题（sand / ink）用同一组 token，只换明度，不换语义。

建议 token（sand 主题；ink 主题取对应提亮值）：

| token | 值 | 用途 |
|---|---|---|
| `--state-running` | `#B4762F` | running 琥珀（与 `geometry-spec` 的 `accent_running` 一致） |
| `--state-spawning` | `#C99A5A` | spawning 浅琥珀 |
| `--state-settling` | `#8E5A22` | settling 深琥珀 |
| `--state-blocked` | `#7E5C86` | blocked 紫（`accent_blocked`） |
| `--state-requested` | `#7A6F5E` | requested 暖灰（`accent_requested`） |
| `--state-completed` | `#6B6255` | completed 的**文字/点**用中性暖灰；节点本体是骨白实心、无强调色 |
| `--state-failed` | `#A5543E` | failed 锈红（`accent_terminated`） |
| `--state-cancelled` | `#8A4A3A` | cancelled 暗锈红（同族，靠竖切区分） |
| `--state-unknown` | `#6B6255` | unknown 中性灰（点线、45%） |
| `--branch-a` | `#5F7F99` | A 钢蓝 |
| `--branch-b` | `#7E8A5E` | B 橄榄（**不再用紫，避开 blocked**） |
| `--branch-c` | `#9C7B66` | C 陶土（只做 2px 边/3px 点，不填充） |
| `--branch-d` | `#5F8A7A` | D 鼠尾草 |

> ink 主题对应提亮：`running #D9A45B` / `blocked #A887B0` / `terminated #C97A63` / `completed #B8B0A1`；分支色同步提亮 12–18%。

### 4.2 9 态 × 6 桶编码表

| 状态 | 桶 | 主色 | 填充 | 顶面符号 | 环 | D2 动效 | 一眼读法 |
|---|---|---|---|---|---|---|---|
| spawning | running | 浅琥珀 | 体 75% + core | 上升点 | 完整 | 扩张一次 | 刚派出 |
| running | running | 琥珀 | 实心体 + 琥珀 core | 实心点 | 完整呼吸 | 呼吸 3.2s | 正在做 |
| settling | running | 深琥珀 | 实心 + core 收束 | 收束点 | 完整渐隐 | 收束一次→静止 | 正在收口 |
| blocked | blocked | 紫 | 实心 | 双竖条 | 缺口 | 双拍 2.4s | 卡住，要人 |
| requested | requested | 暖灰 | 虚线空心 | 空心菱形 | 无 | 淡入一次 | 待派发 |
| succeeded | completed | 骨白/无强调 | 实心 | 无/短横 | 无 | 沉降一次 | 已完成 |
| failed | terminated | 锈红 | 实心 | 裂纹 | 断环 22° | 闪一次 | 失败 |
| cancelled | terminated | 暗锈红 | 实心 0.86 | 竖切 | 断环 36° | 塌缩一次 | 人类/上游终止 |
| unknown | unknown | 中性灰 | 点线空心 | 无 | 无 | 无 | 状态未知 |

6 桶归并后的“第一眼”：

| 桶 | 第一眼特征 | 允许的运动 |
|---|---|---|
| running | 琥珀核心、实心体、完整环、点 | 呼吸 + 边流 |
| blocked | 紫、实心、双竖条、缺口 | 双拍（非平滑） |
| requested | 暖灰、虚线空心、菱形 | 一次性淡入 |
| completed | 骨白实心、无环 | 无 |
| terminated | 锈红/暗锈红、实心、裂纹/竖切、断环 | 无（一次性） |
| unknown | 灰、点线、无符号 | 无 |

### 4.3 反混淆规则（必须逐条过）

1. **running ≠ completed**：生产现状 `STATE_COLOR.running === STATE_COLOR.completed === '#e8e4dc'` 是 P0 视觉缺陷。新规则：running 是**琥珀核心 + 实心体 + 呼吸环**；completed 是**骨白实心 + 无 core + 无环 + 静止**。三通道同时不同。
2. **blocked ≠ 分支 B**：blocked 用**紫色填充 + 双竖条 + 双拍**；分支 B 只用**橄榄色 2px 边 + 3px 角点**，永不填充立方体。即使把图转灰度，双竖条与实心填充仍然可辨。
3. **failed ≠ cancelled**：同属锈红族，但 failed 更亮 + 裂纹；cancelled 更暗 + 竖切；文案不同。不得只靠深浅。
4. **requested ≠ completed**：requested 是虚线空心 + 菱形 + 斜体标签；completed 是实心 + 无环。
5. **unknown ≠ requested**：unknown 是点线 + 无符号；requested 是虚线 + 菱形。
6. **terminated ≠ completed**：terminated 必有断环 + 锈红；completed 无环 + 骨白。断环不是装饰，是“不可逆”的形状。
7. **branch-c（陶土）≠ running（琥珀）**：branch-c 只做 2px 边/3px 点，永不填充；running 用填充/环/呼吸。两者即使色相接近，形状与运动仍可区分。
8. **CSS 选择器必须用 `data-cluster-state`（9 态）**，`data-cluster-bucket` 只用于统计/筛选；禁止只写 `.terminated` / `.completed` 类名（生产已踩过“类名永不命中”的坑）。

### 4.4 可访问性

- 不以色相为唯一通道；9 态中每一对“易混状态”至少在**填充、符号、环、动效节奏**中有两项不同。
- 文本对比度 ≥ 4.5:1（标签/详情），节点符号对比度 ≥ 3:1。
- 红绿色盲检查：running（琥珀）与 completed（骨白实心）明度差 ≥ 15%；blocked（紫）与 branch-b（橄榄）靠“填充 vs 细线”区分；branch-c（陶土）与 running（琥珀）靠“细线 vs 填充/环”区分。
- 焦点环 2px，不依赖颜色；键盘可达的节点必须有 `:focus-visible`。
- `prefers-reduced-motion` 下所有“节奏差异”退化为“形状差异”，状态仍可读。

---

## 5. 全屏标签实时求解算法（重点）

### 5.1 问题定义

全屏标签不是“把每个节点名字画出来”，而是：

> 在给定舞台、镜头、节点屏幕坐标、节点优先级和标签尺寸估计下，选出一个**可复算、稳定、无碰撞、有上限**的常驻标签集合；异常/焦点/hover 强制保留；其余按“集群驾驶员”关心的顺序填充。

### 5.2 输入与输出

```ts
type Bucket = 'running' | 'blocked' | 'requested' | 'completed' | 'terminated' | 'unknown'
type Anchor = 'R' | 'L' | 'T' | 'B' | 'RT' | 'RB' | 'LT' | 'LB'

interface LabelNode {
  id: string
  parentId: string | null
  depth: number
  x: number; y: number; r: number       // world 坐标与半径
  bucket: Bucket
  state: string                          // 9 态原名（spawning/running/...）
  startedAt: number                      // 运行起点（ms）
  children: number                       // 直接子节点数
  text: string                           // 全名（≤14 字）
  shortText: string                      // ≤6 字
  isBranchRoot: boolean                  // 父 = 根，或 depth = 1
  isGovAggregate: boolean                // 治理聚合（HUD/dock 合成项，不上画布）
  isHover: boolean
  isSelected: boolean
  isFocus: boolean
}

interface SolveInput {
  mode: 'fullscreen' | 'panel'
  stage: { w: number; h: number; topInset: number; bottomInset: number; pad: number }
  dpr: number
  cam: { k: number; tx: number; ty: number }
  nodes: LabelNode[]
  now: number
  hoverId?: string
  selectedId?: string
  focusId?: string
  measure: (text: string, tier: 'A' | 'B' | 'C') => number   // CSS px，缓存、确定性
  prev: {
    ids: Set<string>
    anchor: Map<string, Anchor>
    revision: number
    lastSolveAt: number
    lastCamAt: number
  }
  overlayRects: Rect[]                  // 顶栏/底栏/治理舱/hover 卡
  caps: { maxFull: number; maxAnomaly: number; maxPanel: number }
}

interface LabelOut {
  id: string
  text: string
  tier: 'A' | 'B' | 'C'
  anchor: Anchor
  rect: Rect
  leader: { x1: number; y1: number; x2: number; y2: number } | null
  pinned?: boolean                     // 强制项无法落位时钉到 HUD 条带
}

interface SolveResult {
  labels: LabelOut[]
  budget: number
  forced: number
  anomalyOverflow: number               // 超出强制配额的异常数（显示在 HUD）
  dropped: number                       // 非强制因碰撞被剔除的数量
  revision: number
  solveMs: number
}
```

输入纪律：

- **`dpr` 不参与 CSS 布局**：求解全部用 CSS px；只有 canvas 绘制时 `ctx.setTransform(dpr,0,0,dpr,0,0)`，位置按 `1/dpr` 取整。
- **`measure` 必须是纯函数**：缓存 key = `(text, tier, fontVersion)`；没有 canvas 时用显式估算（见 5.3），禁止读 DOM 布局。**字体未就绪不求解**：用系统字体栈，或在 `document.fonts.ready` 后触发第一次求解，避免字体加载导致宽度跳变。
- **时间只从 `now` 进入**：求解函数内部不调用 `Date.now()`，保证同输入同输出。

### 5.3 标签尺寸估计

- 字体：A 层 11.5px/18，B 层 11px/16，C 层 10.5px/16。
- 宽度：`w = ceil(textWidth) + 8`，上限 190px；超过按 14 字截断并加 `…`。
- 无 canvas 的确定性估算：

```ts
const wide = (ch: string) => /[\u3000-\u9fff\uff00-\uffef]/.test(ch)
const textWidth = (s: string, fs: number) =>
  Array.from(s).reduce((a, ch) => a + (wide(ch) ? fs : fs * 0.56), 0)
```

- 74px 是“6 个中文字 + 8px padding”的典型值；预算计算用 74 作为平均宽，实际放置用逐条测量。

### 5.4 优先级评分（“集群驾驶员”视角）

排序目标不是“结构完整”，而是“一个正在驾驶集群的人先要知道什么”。

| 顺序 | 关注点 | 判据 | 基础分 |
|---|---|---|---|
| 1 | 异常 / 失败 / 终止 | blocked / failed / cancelled | 80000 / 78000 / 76000 |
| 2 | 运行最久 | running 中 `startedAt` 最早的前 4 个 | 70000 |
| 3 | 当前焦点祖先链 | focus 的祖先（含自身） | **强制** 92000 |
| 4 | 分支根 / 治理聚合 | `isBranchRoot` / `isGovAggregate`（治理聚合只在 HUD/dock，不占画布预算） | 64000 / 63000 |
| 5 | 浅层关键节点 | depth ≤2 且（children ≥3 或 branch root） | 58000 |
| 6 | 其他运行 | 其余 running | 48000 |
| 7 | 完成 | completed；默认不常驻 | 10000（非分支根）；分支根按第 4 行 |
| 补 | 待派发 / 未知 | requested / unknown | 44000 / 5000 |

> **与人类原顺序的唯一偏差**：人类把“焦点祖先链”列在第 3，但在标签算法里焦点链是**用户当前意图**，必须无条件保留，因此提升为“强制”，不再参与普通排序。其余顺序严格按人类口径。
>
> **完成的分支根例外**：它仍按“分支根”进入排序，不是因为“完成优先”，而是因为分支根是“这条分支属于谁”的结构锚；非分支根的完成节点一律不进候选池。

评分实现：

```ts
const T = {
  hover: 100000, selected: 97000, focus: 95000,
  focusAncestor: 92000,               // 仅用于强制集合，不进 scoreOf
  blocked: 80000, failed: 78000, cancelled: 76000,
  runFeatured: 70000, branchRoot: 64000, gov: 63000, shallow: 58000,
  runOther: 48000, requested: 44000, completed: 10000, unknown: 5000
} as const

function scoreOf(n: LabelNode, now: number, featured: Set<string>): number {
  let base: number
  if (n.isHover) base = T.hover
  else if (n.isSelected) base = T.selected
  else if (n.isFocus) base = T.focus
  else if (n.bucket === 'blocked') base = T.blocked
  else if (n.bucket === 'terminated') base = n.state === 'failed' ? T.failed : T.cancelled
  else if (featured.has(n.id)) base = T.runFeatured
  else if (n.isBranchRoot) base = T.branchRoot
  else if (n.isGovAggregate) base = T.gov
  else if (n.depth <= 2 && n.children >= 3) base = T.shallow
  else if (n.bucket === 'running') base = T.runOther
  else if (n.bucket === 'requested') base = T.requested
  else if (n.bucket === 'completed') base = T.completed
  else base = T.unknown

  const minutes = Math.min(49, Math.floor(Math.max(0, now - n.startedAt) / 60000))
  const sub = minutes * 10 + Math.max(0, 6 - n.depth) * 3 + Math.min(9, n.children)
  return base + sub   // sub ≤ 517 < 1000，不跨层
}
```

- `featured` = 全部 running 按 `startedAt` 升序取前 `min(4, runningCount)`；同刻按 id 字典序。这样“运行最久”是确定的，不依赖数组顺序。
- **迟滞加分 800**：只加给上一轮已在集合中的节点；800 < 1000 的层间隔，不会让 lower tier 反超 upper tier，但能压住同层抖动。
- 平局规则：分数降序 → 层号升序 → depth 升序 → id 字典序。禁止使用 `Array.prototype.sort` 的不稳定实现带来的随机性（显式比较 id）。

### 5.5 预算估算

预算不是固定 24，而是三个约束取最小：

```ts
function computeBudget(totalVisible: number, inp: SolveInput): number {
  if (inp.mode !== 'fullscreen') {
    // 面板默认 0；只有用户显式进入“聚焦链”时才允许极少量标签
    return inp.focusId ? inp.caps.maxPanel : 0
  }
  const usableH = Math.max(120, inp.stage.h - inp.stage.topInset - inp.stage.bottomInset)
  const area = inp.stage.w * usableH

  // 1) 面积上限：标签单元最多占舞台 8.5%
  const cell = (74 + 6) * (16 + 5)                 // 平均宽 74 + 横隙 6；高 16 + 纵隙 5
  const areaBudget = Math.floor(area * 0.085 / cell)

  // 2) 节点占用上限：小集群允许全标；大集群最多标一半
  const occBudget = totalVisible <= 32 ? totalVisible : Math.ceil(totalVisible * 0.5)

  // 3) 屏幕尺寸上限：以 1600×900 = 48 为基准，按面积平方根缩放
  const cap = clamp(24, Math.round(inp.caps.maxFull * Math.sqrt(area / (1600 * 820))), 72)

  // 4) 缩放 LOD
  let k = inp.cam.k
  let b = Math.min(cap, occBudget, areaBudget)
  if (k < 0.55) b = Math.min(b, 12)
  if (k > 1.6) b = Math.min(cap, b + 4)

  return Math.max(4, b)
}
```

初始参数：`maxFull = 48`、`maxAnomaly = 12`、`maxPanel = 4`（仅聚焦链显式开启；默认面板仍为 0）。

算例（标签单元 1680px²，8.5% 面积）：

| 舞台 | 可见节点 | 面积预算 | 占用预算 | 尺寸上限 | 预算 B |
|---|---|---|---|---|---|
| 1600×900（可用 820） | 23 | 66 | 23 | 48 | **23** |
| 1600×900 | 96 | 66 | 48 | 48 | **48** |
| 1100×760（可用 680） | 96 | 37 | 48 | 36 | **36** |
| 800×600（可用 520） | 40 | 21 | 20 | 27 | **20** |
| 380×720（面板） | 90 | — | — | — | **0（默认）/ 4（聚焦链）** |
| 3840×2160（可用 2080） | 200 | 404 | 100 | 72 | **72** |

> 结论：1600 全屏 96 节点最多 48 个标签；V4 的 77/96 会红。23 节点的小集群预算 = 23，但完成节点默认不进池，实际常驻通常更少；仍须无碰撞、无卡片化、A/B/C 分层。如果仍嫌挤，优先降级 C 层而不是砍异常。

> **与同目录并行设计稿的对齐注记（2026-10-22）**：
> - `geometry.md` P-5 / `geometry-spec.json` 的 `label_budget_divisor: 4.2` 与本节 `min(area, occ, cap)` 会给出不同上限。本文 §5.5 是本轮标签预算的设计稿；落地前请人类裁决，且只保留一套公式（建议 P-5 改为断言 `visibleLabels ≤ data-label-budget`，不要在渲染与测试两处各算一套）。
> - `geometry.md` P-6 的“depth ≤2 异常全保留”已纳入 §5.8；`interaction.md` 的“治理不上画布、只留 HUD/dock”已纳入 §5.10。
> - `geometry.md` 的标签视觉参数（3px 同底色 halo / 0.75px 引线 / 1.5px 端点）已对齐 §6.1。

### 5.6 碰撞剔除与锚点

- **障碍集合** = 所有可见节点矩形（inflate 2px）+ 舞台安全区（topInset/bottomInset/pad 10）+ 顶/底栏 + 治理舱 + hover 卡 + 已放置标签（pad 3）。
- **候选锚点**（按优先级）：上一轮锚点（迟滞）→ 右 → 左 → 上 → 下 → 右上 → 右下 → 左上 → 左下。
- 基准间距：节点边缘到标签 ≥ 6px；标签之间横 ≥ 6px、纵 ≥ 5px；引线长度 6–26px。
- 每个候选矩形必须：完全在舞台安全区内、不压任何节点、不压 overlay、不与已放置标签相交。
- **引线只在需要时画**：标签紧贴节点（gap ≤ 10px）时只画 4px 短线；否则画 0.75px、25% 透明度的折线/直线，端点 1.5px 圆点。
- **标签不得压住自己的节点**；这一条单独断言，因为“标签贴脸”是最常见的视觉噪声。
- 碰撞检测用 64px 空间哈希；每个候选只查 3×3 邻格，避免 O(n²)。

### 5.7 迟滞与稳定性

标签必须“像贴在世界上”，不能每帧换人。规则：

1. **成员冻结窗口**：镜头移动/缩放中（`now - lastCamAt < 140ms`）不新增、不删除标签；只重算已有标签的位置/引线。悬停/选中变化立即强制重解。
2. **迟滞加分**：上一轮已在集合中的节点 +800 分（<1000 层间隔）。
3. **同层不互换**：如果新进入者与将出局者的分差 < 800，保留旧成员；等下一次状态变化或镜头停稳再换。
4. **锚点记忆**：优先使用上一轮锚点；若该锚点仍无碰撞则不动；仅当失效才换下一个候选。
5. **重解时机**（只在以下时刻）：
   - 首次进入全屏 / 退出全屏；
   - 数据变化（节点增删、状态桶变化）——节流 80ms；
   - hover/selected/focus 变化——立即；
   - 缩放/平移停止 140ms；
   - 舞台 resize——防抖 120ms；
   - 聚焦 tween 结束（320ms 后）一次。
6. **不做心跳重解**：没有“每 500ms 重算一次”的定时器；空闲时求解次数为 0。

### 5.8 达到上限后显示哪些（确定性逻辑）

顺序固定为：

1. **绝对强留**：hover、selected、focus、focus 祖先链。
2. **异常强留**：**depth ≤2 的 blocked/failed/cancelled 全部强留**（不受配额限制，对齐“异常永不被采样掉”）；depth >2 的异常按 blocked → failed → cancelled 取前 `maxAnomaly = 12`，同层按 `startedAt` 升序（越久越靠前）、depth 升序、id 字典序。
3. **排序填充**：剩余候选按 `score` 降序（含迟滞加分），依次填入，直到 `budget = max(B, |forced|)`。
4. **停止**：达到 budget 即停止；不再考虑后面的候选。
5. **异常溢出**：depth ≤2 的异常不设配额（全部强留）；depth >2 的异常超过 12 个时，前 12 强留，其余不画标签，但在顶栏/底栏显示 `异常 +N`（可点击筛选），**不静默丢失**。
6. **完成节点**：默认**不进候选池**（非分支根、非焦点/选中）；完成的分支根仍按“分支根”进入排序；焦点/选中强制保留。这样 23 节点里若有 8 个 completed，实际常驻不会机械地变成 23。
7. **强制放不下时**：先降级文本（C 层短名 4 字、10px），再贴舞台最近边缘 + 引线；仍放不下则进入“异常条带/HUD 钉住”，并记 `pinned` 指标。绝不静默丢弃强制项。

一句话：**先强留，再按分填满，超过上限的异常用 HUD 聚合；完成节点是第一批被牺牲的，异常和焦点不是。**

> 预算 `B` 是“普通标签”的上限；`forced` 是“不可撤”的集合。因此极端情况下允许 `budget = max(B, |forced|)` 临时突破 B（例如缩小到 0.55 时仍有 12 个异常）。这不是失控，而是“异常优先于密度”的显式取值；突破时必须由 `data-label-forced` / `data-label-overflow` 记录，供机审判读。

### 5.9 伪代码

```ts
const HYST = 800
const R = (v: number) => Math.round(v)   // CSS px 取整，保证可复算

function solveLabels(inp: SolveInput): SolveResult {
  const t0 = performance.now()
  const byId = new Map(inp.nodes.map(n => [n.id, n]))
  const screen = inp.nodes.map(n => {
    const sx = n.x * inp.cam.k + inp.cam.tx
    const sy = n.y * inp.cam.k + inp.cam.ty
    const sr = Math.max(3, n.r * inp.cam.k)
    return { n, sx, sy, sr }
  })
  const visible = screen.filter(o =>
    o.sx > -24 && o.sx < inp.stage.w + 24 &&
    o.sy > -24 && o.sy < inp.stage.h + 24
  )

  const B = computeBudget(visible.length, inp)

  // 0) 运行最久（后续评分依赖，必须先算）
  const running = visible.map(o => o.n).filter(n => n.bucket === 'running')
  const featured = new Set(
    running.slice().sort((a, b) => a.startedAt - b.startedAt || (a.id < b.id ? -1 : 1))
      .slice(0, Math.min(4, running.length)).map(n => n.id)
  )

  // 1) 强制集合
  const forced: LabelNode[] = []
  const push = (n?: LabelNode) => {
    if (n && !forced.some(x => x.id === n.id)) forced.push(n)
  }
  push(inp.hoverId ? byId.get(inp.hoverId) : undefined)
  push(inp.selectedId ? byId.get(inp.selectedId) : undefined)
  push(inp.focusId ? byId.get(inp.focusId) : undefined)
  const focusChain = ancestorsOf(inp.focusId, byId)
  const keptChain = inp.mode === 'panel' ? focusChain.slice(0, 3) : focusChain
  for (const a of keptChain) push(a)

  const anomalies = visible
    .map(o => o.n)
    .filter(n => n.bucket === 'blocked' || n.bucket === 'terminated')
    .sort((a, b) =>
      scoreOf(b, inp.now, featured) - scoreOf(a, inp.now, featured) ||
      a.depth - b.depth || (a.id < b.id ? -1 : 1)
    )
  const shallowAnomalies = anomalies.filter(n => n.depth <= 2)      // 全部强留
  const deepAnomalies = anomalies.filter(n => n.depth > 2)           // 配额 12
  const anomalyOverflow = Math.max(0, deepAnomalies.length - inp.caps.maxAnomaly)
  shallowAnomalies.forEach(push)
  deepAnomalies.slice(0, inp.caps.maxAnomaly).forEach(push)

  // 2) 排序填充
  const forcedIds = new Set(forced.map(n => n.id))
  const pool = visible
    .map(o => o.n)
    .filter(n => !forcedIds.has(n.id))
    .filter(n => n.bucket !== 'completed' || n.isBranchRoot)   // 完成节点默认不进候选池
    .map(n => ({
      n,
      score: scoreOf(n, inp.now, featured) + (inp.prev.ids.has(n.id) ? HYST : 0)
    }))
    .sort((a, b) => b.score - a.score || a.n.depth - b.n.depth || (a.n.id < b.n.id ? -1 : 1))

  const budget = Math.max(B, forced.length)
  const chosen = forced.slice()
  for (const c of pool) {
    if (chosen.length >= budget) break
    chosen.push(c.n)
  }

  // 4) 放置（强制先放，保证他们的锚点优先级）
  const nodeRects = visible.map(o => ({
    x: o.sx - o.sr - 2, y: o.sy - o.sr - 2,
    w: o.sr * 2 + 4, h: o.sr * 2 + 4, id: o.n.id
  }))
  const placed: Rect[] = []
  const out: LabelOut[] = []
  for (const n of chosen) {
    const hit = placeOne(n, inp, screen, nodeRects, placed)
    if (hit) {
      placed.push(hit.rect)
      out.push(hit.label)
      continue
    }
    if (forcedIds.has(n.id)) {
      const fb = placeForcedFallback(n, inp, screen, nodeRects, placed)
      if (fb) {
        placed.push(fb.rect)
        out.push(fb.label)
      } else {
        out.push(pinToRail(n))   // HUD 钉住，不静默丢
      }
    }
  }

  const sameSet = out.length === inp.prev.ids.size && out.every(l => inp.prev.ids.has(l.id))
  return {
    labels: out,
    budget,
    forced: forced.length,
    anomalyOverflow,
    dropped: chosen.length - out.length,
    revision: sameSet ? inp.prev.revision : inp.prev.revision + 1,
    solveMs: performance.now() - t0
  }
}

function placeOne(n, inp, screen, nodeRects, placed): { rect: Rect; label: LabelOut } | null {
  const o = screen.find(s => s.n.id === n.id)!
  const tier = tierOf(n)
  const text = truncate(n.text, tier === 'A' ? 14 : 10)
  const w = Math.min(190, Math.ceil(inp.measure(text, tier)) + 8)
  const h = tier === 'A' ? 18 : 16
  const anchors = [inp.prev.anchor.get(n.id), 'R', 'L', 'T', 'B', 'RT', 'RB', 'LT', 'LB']
    .filter(Boolean) as Anchor[]

  for (const a of anchors) {
    const c = anchorRect(o, a, w, h)
    const rect = { x: R(c.x), y: R(c.y), w, h }
    if (!inside(rect, inp.stage, 10)) continue
    if (nodeRects.some(r => r.id !== n.id && overlap(rect, r, 4))) continue
    if (inp.overlayRects.some(r => overlap(rect, r, 0))) continue
    if (placed.some(p => overlap(rect, p, 3))) continue
    return {
      rect,
      label: {
        id: n.id, text, tier, anchor: a, rect,
        leader: leaderFor(o, rect, a)   // gap > 10 才画引线
      }
    }
  }
  return null
}

function anchorRect(o, a: Anchor, w: number, h: number) {
  const g = 6
  switch (a) {
    case 'R':  return { x: o.sx + o.sr + g, y: o.sy - h / 2, w, h }
    case 'L':  return { x: o.sx - o.sr - g - w, y: o.sy - h / 2, w, h }
    case 'T':  return { x: o.sx - w / 2, y: o.sy - o.sr - g - h, w, h }
    case 'B':  return { x: o.sx - w / 2, y: o.sy + o.sr + g, w, h }
    case 'RT': return { x: o.sx + o.sr + g, y: o.sy - o.sr - g - h, w, h }
    case 'RB': return { x: o.sx + o.sr + g, y: o.sy + o.sr + g, w, h }
    case 'LT': return { x: o.sx - o.sr - g - w, y: o.sy - o.sr - g - h, w, h }
    case 'LB': return { x: o.sx - o.sr - g - w, y: o.sy + o.sr + g, w, h }
  }
}
```

> 伪代码中的 `featured` 在评分前已定义；`ancestorsOf` / `tierOf` / `truncate` / `pinToRail` / `overlap` / `inside` 为同文件纯工具函数。`revision` 只在成员集合变化时 +1，因此同输入重复求解的 `labels`/`budget` 字节一致（R6 比较这两个字段，不把自增的 `revision` 计入）。

### 5.10 复杂度、更新时机与边界

- **复杂度**：O(n log n) 排序 + O(n·9·k) 候选检测（k 为空间哈希邻格内标签数，通常 <8）。100 节点目标 ≤2ms，200 节点 ≤4ms，最坏 ≤8ms。
- **更新时机**：见 5.7 第 5 条；空闲不求解。
- **DPR**：求解用 CSS px；DOM 标签不需要 dpr；若用 canvas，`setTransform(dpr,0,0,dpr,0,0)`，位置 `R(x*dpr)/dpr`。
- **380px 面板**：`mode='panel'` → 默认 `B=0`；只有 hover/selected/focus 强制标签；聚焦链只保留 focus + 最近 3 个祖先（共 ≤4，符合 `maxPanel`），全屏则保留完整祖先链。强制标签也必须 inside stage。
- **异常**：depth ≤2 的异常全部强留（不设配额）；depth >2 的前 12 强留，剩余进入 HUD `异常 +N`；点击 N 进入筛选（只显示异常节点），不改变画布标签。
- **缩放 < 0.55**：预算压到 12，只保留 A 层（异常/焦点/分支根）；B/C 层隐藏。
- **缩放 > 1.6**：预算 +4，但上限仍是 cap；允许 C 层出现。
- **全屏退出**：恢复进入前的 camera 与标签模式；标签数在 200ms 内回到 0（非全屏默认无标签）；不得把“全屏标签”泄漏到面板。
- **治理节点**：治理聚合**不进入画布标签竞争**；只在 HUD/dock 显示 1 条 `治理 N · 运x · 止y`；全屏只留 `治理 N` chip，点开右侧 sheet；治理子节点只在 dock/sheet 内出现。

---

## 6. 全屏标签视觉

### 6.1 方案 L1：贴地墨字 + 短引线（主推）

- **形态**：文字直接落在背景上，无边框、无圆角矩形、无卡片阴影；文字颜色 = 主题 ink（sand 主题 `#3B352B`，ink 主题 `#E7DFD2`）。
- **可读性**：不用白色描边（白描边在沙色底上就是“白框”）；用 **3px 同底色 halo（85% 不透明）**（`paint-order: stroke` 或等效 text-shadow），只做“把字从地面托起来”，不做底板。
- **引线**：**0.75px、25% 透明度**；标签离节点 >10px 才画；端点 1.5px 圆点；长度 ≤26px。
- **状态前缀**：文字左侧 4px 状态符号（点/双竖条/裂纹/竖切），不重复写“运行中”。
- **层级**：A 层 11.5px/600；B 层 11px/500；C 层 10.5px/450、70% 透明度。
- **优点**：最接近 D4 的“裸字里程碑”与 V2/V4 的纸感，密度低时几乎无侵入；文字本身承担“谁”，空间承担“在哪”。
- **风险**：在复杂地面纹理上对比度不足；用 halo 与局部淡化背景解决，不加框。

### 6.2 方案 L2：立方体侧面铭牌（只给分支根）

- **形态**：2–4 字短码（如 `C2`、`GOV`）刻在立方体右侧面，随立方体透视，字号 8.5–9px，颜色比面高 15% 对比度。
- **优点**：完全不占画布空白；强化“立方体是实体”的几何感；适合分支根这种“位置固定、数量少”的节点。
- **风险**：小尺寸不可读；只在立方体屏幕尺寸 ≥18px 时启用；全名仍靠 hover 的 L1 展开。
- **约束**：不用于叶节点；不用于异常节点（异常必须用 L1 全名，避免短码掩盖“失败/终止”）；治理聚合不上画布，不适用 L2。

### 6.3 方案 L3：只在 hover 展开的极简条

- **形态**：默认无标签；hover/focus 时在节点下方出现一行 12px 文本（无底板），或直接复用 L1 的临时标签。
- **优点**：面板模式/高密度模式最干净；完全符合“非全屏默认无标签”。
- **风险**：无法“扫视全局”；只适合面板或用户已经聚焦的场景。
- **约束**：面板模式默认用 L3；全屏只在 C 层/低预算时用 L3。

### 6.4 混合建议（推荐）

| 场景 | 方案 |
|---|---|
| 全屏 A 层（异常/焦点/分支根） | L1 贴地墨字 + 短引线（完整名） |
| 全屏 B 层（运行最久/浅层关键） | L1，短名（≤10 字） |
| 全屏 C 层（其他运行） | L3 短名（≤6 字），仅 k>1.2 出现 |
| 分支根 | L2 短码 + hover 展开 L1 |
| 治理聚合 | HUD/dock 一行 `治理 N · 运x · 止y`；不上画布 |
| 面板（非全屏） | 默认 0；hover/selected 用 L3；聚焦链最多 4 条 L1 |
| 完成节点 | D 层：不常驻；仅分支根/焦点例外 |

密度上限与层级：

- A 层 = 异常（≤12）+ 焦点链（≤深度+1）+ 分支根（≤分支数）；通常为 12 + 4 + 分支数 的上界；
- B 层填满剩余预算；
- C 层只在预算有富余且 k>1.2 时出现；
- D 层不占预算；
- 标签墨迹总面积 ≤舞台 6%（预算已按 8.5% 单元面积约束，实际墨迹约 4–5%）。
- **标签层 `pointer-events: none`**：hover/点击由节点承担，标签不抢指针；这也避免“标签压住节点后点不到节点”的交互缺陷。

---

## 7. 可机判指标与 RED 先例

### 7.1 指标与阈值

| 指标 | 采集方式 | 阈值（D2，1600×900） | 失败判读 |
|---|---|---|---|
| 常驻标签数 | `[data-label]` 计数 / `data-label-count` | ≤ `data-label-budget`；23 节点小集群预算 = 23（实际常驻通常更少，完成节点不进池） | 超预算 = 密度失控 |
| 标签墨迹面积 | 所有标签 rect 面积和 / 舞台可用面积 | ≤ 6%（`data-label-ink-ratio`） | 超 = 密度失控 |
| 标签-标签重叠 | 两两矩形相交（pad 0） | **0 对** | 任何重叠 = 红 |
| 标签-节点重叠 | 标签矩形 vs 节点屏幕矩形（pad 0） | **0 对** | 标签压节点 = 红 |
| 出界标签 | 矩形超出舞台安全区 | **0** | 出界 = 红 |
| 强制保留 | hover/focus/selected + depth≤2 全部异常 + 深层前 12 异常**有落点**（画布或 pinned 条带） | **100%** | 缺一/静默 = 红 |
| 异常溢出 | `data-label-overflow` | >0 时 HUD 必须显示 `异常 +N` | 静默丢 = 红 |
| 迟滞稳定 | 输入不变连续 10 次求解的集合对称差 | **0**；镜头停稳后 ≤1 | 每帧跳 = 红 |
| 求解耗时 | `performance.now()` 包住纯函数 | 100 节点 ≤2ms；200 节点 ≤4ms；最坏 8ms | 超时 = 红 |
| hover 增量 | `[data-hover-field]` 计数 | **恰好 3**：运行时长 / 工具量 / 最后命令 | 多/少 = 红 |
| hover 卡高度 | `getBoundingClientRect().height` | ≤96px；每字段 ≤1 行 | 超 = 红 |
| 全屏进入 | `data-fs=true` 后 400ms | 有子节点时标签数 0→>0；镜头 fit 到 85% | 无标签 = 红 |
| 全屏退出 | `data-fs=false` 后 200ms | 标签数 →0；镜头回到进入前（±1px） | 泄漏 = 红 |
| 帧率 | 2s 聚焦 tween 内 rAF 采样 | p95 帧 ≤20ms（50fps） | 掉帧 = 红 |
| 长任务 | PerformanceObserver `longtask` | 3s 窗口内 **0** 个 >50ms | 有 = 红 |
| 空闲静止 | 500ms 内 rAF 回调数；`getAnimations()` 无限动画数 | **0 / 0**；`data-motion-active=0` | 有循环 = 红 |
| reduced-motion | CDP `Emulation.setEmulatedMedia` | 无限动画 **0**；一次性 ≤1ms；状态仍可辨 | 仍有循环 = 红 |
| D2 运动预算 | `data-motion-breathing` / `data-motion-flow` | ≤24 / ≤32 | 超 = 红 |
| D3 粒子 | `data-motion-particles` | ≤12；页面隐藏时 0 | 超 = 红 |
| 可复算 | 同输入两次求解 JSON | id 列表 + rect 完全一致 | 有随机/时间依赖 = 红 |

### 7.2 RED 先例（实现前必须能红）

以下不是“建议测试”，而是**先红后绿**的必跑项。每条先写“期望失败”的断言，拿到 `AssertionError`，再实现。

| # | 用例 | 当前/反事实预期 | 为什么会红 |
|---|---|---|---|
| R1 | `running-completed-signature` | 断言 running 的签名（body fill + core 颜色 + ring + `animationName`）≠ completed；且 running core = `--state-running` | 生产两者 `STATE_COLOR` 都是 `#e8e4dc` 且都没有 amber core → 当前直接红 |
| R2 | `fullscreen-density-96` | 1600×900、96 节点：标签 ≤48 且墨迹 ≤6% | V4 实测 77/96 → 若沿用旧算法必红 |
| R3 | `panel-380-no-overflow` | 380px 面板、90 节点：出界 0、重叠 0 | `clusterIso.ts` 给每个非根节点固定 164px 标签，无预算/视口 → 必红 |
| R4 | `terminated-bucket-style` | failed/cancelled 的计算样式 ≠ completed | 生产 CSS 混用桶名/状态名，`terminated`/`completed` 永不命中（审计 §6.3）→ 必红 |
| R5 | `hover-forced-retention` | 预算已满时 hover 一个深层 completed 节点，其标签必须出现并挤掉最低分 | 当前贪心碰撞按固定顺序、无强制集合 → 必红 |
| R6 | `solver-determinism` | 同输入求解两次，`labels` + `budget` 序列化一致（排除 `solveMs`/`revision`） | 若用 `Math.random`/`Date.now()` 做抖动/相位 → 必红 |
| R7 | `idle-static` | idle 500ms：rAF 回调 0、无限动画 0 | 任何保留 canvas/rAF 主循环的实现都会红（V3 靠 `motion=false` 才绿） |
| R8 | `reduced-motion` | 模拟 reduced：无限动画 0、D3 粒子 0 | 只写 CSS media query 但仍在 JS 里跑粒子 → 必红 |
| R9 | `hover-delta-fields` | hover 恰好 3 个增量字段 | V4 hover 卡字段更多/更杂 → 若照搬必红 |
| R10 | `label-instrument-selfcheck` | 先断言 `[data-label]` 计数 >0 且等于 `data-label-count` | 选择器写错/层未挂载时，重叠断言会“恒真” → 必须红在自检，不得报产品绿 |

### 7.3 器械自检（观测动作确实发生）

每案报结论前先提交自检证据；任一项不成立 → **当前不可判定**，不得报产品红/绿：

1. **DOM 类**：`stage.clientWidth > 0`；`[data-label]` 命中数 >0 且等于 `data-label-count`；节点锚点命中数 >0。
2. **注入类**：hover 用原生 pointer 事件注入后，`data-hover-id` 确实等于目标 id；否则 hover 增量断言无效。
3. **全屏类**：`document.fullscreenElement !== null` 或 `data-fs=true`；退出后确实为 null/false。
4. **空闲类**：rAF 探针已安装（包裹 `requestAnimationFrame` 并计数）；未安装则不能断言“0 回调”。
5. **运动类**：`document.getAnimations()` 可枚举；若浏览器不支持，改用 computed style/截图哈希，并显式标注替代口径。

历史先例（本项目）：

- **D-B5-1**：selector 永不匹配，导致“面板未挂载”被误判为“数据断链” → 假红。本设计的“锚点命中数 >0”自检即为此而设。
- **D-3a'**：`localhost:517` ≠ `127.0.0.1:5173`，reload 被静默吞掉，观测动作从未发生 → 所有“reload 后标签恢复”类判据必须先证 URL/端口与 `timeOrigin`。
- **V4 全屏 23/23**：碰撞为 0 不等于密度合格；只测碰撞会得到“假绿” → 必须同时测预算/墨迹面积。
- **生产状态样式**：只断言“有 class”会假绿；必须断言**计算样式**（fill/stroke/opacity）与**形状**（断环/裂纹的 DOM 结构或截图差异）。

---

## 8. 对 V3 的取舍

### 8.1 吸收（思想，不照搬形式）

| V3 思想 | 吸收方式 | 生产转译 |
|---|---|---|
| 颜色 + 节点动效直接传达状态 | 状态动效只挂在节点上；running 呼吸、blocked 双拍、终态静止 | `data-cluster-state` 驱动 CSS/属性；9 态表 |
| 呼吸表达“活着” | 3.2s、幅度 0.55→1、缩放 1→1.035 | 只给 running，≤24 个；idle 全停 |
| 关系线流动表达关系与流动 | 父→子单向、2.0s/12px、只给 running | 边色=分支，边节奏=状态；≤32 条 |
| 形状 + 断环不只靠颜色 | 空心/实心、双竖条、裂纹/竖切、断环 | 9 态五通道编码 |
| 空闲完全静止 | idle 零 rAF、零无限动画 | `data-idle-static` + 机判 |
| hover 只加少量字段 | 运行时长 / 工具量 / 最后命令 | 恰好 3 字段、≤96px 高 |
| 信息密度放在 ribbon/底栏 | 状态计数、分支摘要、治理聚合在 HUD | 标签只补“谁”，不承担统计 |
| 碰撞候选位 + 优先级 | 保留候选位思想，换成“预算 + 评分 + 迟滞” | 本文 §5 |

### 8.2 不照搬（明确否决）

| V3 做法 | 为什么不照搬 | 替代 |
|---|---|---|
| 放射轨道 / 椭圆深度环 | 丢失派发先后顺序；深树在 380px 面板不可读；与生产等轴测/先序布局冲突 | 保留等轴测立方体 + 左→右层级 + 上→下先序 |
| 星点、星云、扫描线、外环虚线 | 装饰性运动，CPU 与视觉疲劳；空闲不静止 | 静态景深或直接去掉 |
| 粒子沿 running 边（最多 28） | 与标签争注意力；大集群变“萤火虫” | 仅 D3 opt-in，≤12，粒 30fps，隐藏即停 |
| 强发光/大半径 aura | 发光过强会削弱 terminated 的异常感；增加绘制成本 | 只用小半径径向渐变；亮度差 ≤0.25 |
| 全屏“全节点标签 + 碰撞稀疏” | V3 自己 large 75/90 仍过密；碰撞≠密度合格 | 预算 + 优先级 + 迟滞 + 分层（本文 §5） |
| 深青/太空配色 | 人类要暖砂/暖墨、朴素克制；与 V2/V4 基底不一致 | sand/ink 双主题，低饱和状态色 |
| canvas rAF 主循环 | 空闲仍可能每帧重绘；React/SVG 维护性差；文字选择/无障碍弱 | DOM/SVG + CSS 动画；求解只在事件点 |
| 深色圆角标签底 | 仍接近“卡片”，只是换成深色 | 贴地墨字 + 短引线；无底板 |
| 独立“图例”框 | 人类明确说四版图例都不合格 | 图例下沉到节点几何 + 底栏计数；不设独立图例面板 |

### 8.3 “图例变化”的正确理解

人类说 V3 的“呼吸 + 颜色 + 恰当文字 + 图例变化”最接近意图，但同一轮又说“所有图例都不好”。二者不矛盾：

- **不要**一个独立图例框/色卡（那是“图例”）；
- **要**“图例变化”发生在节点本身：running 的环在呼吸、blocked 的双竖条在闪、terminated 的环断开——**图例即节点，节点即图例**；
- 底栏只保留“计数 + 分支摘要”，不做色卡。

### 8.4 D1/D4 参考图的取舍

| 参考 | 吸收 | 不照搬 |
|---|---|---|
| D1 等轴测 | 实心立方体（三面明暗）、等轴测地面、细轨、接触影、大片留白；标签只挂关键节点 | 深色小卡标签（人类已否掉“标签框”）；近黑单主题作为唯一默认（保留为 ink 主题） |
| D4 有机生长 | **裸字 + 次级日期/状态行**、无底板；只标里程碑；生长方向从根出发；空闲完全安静 | 单主干水平布局（不能表达并行分支）；叶片/芽点作为常驻状态装饰（只允许 D3 一次性生长用）；极暗底色 |

> 结论：**立方体几何取 D1，标签形态取 D4，颜色与温度取 V2/V4**。这三者不冲突：D1 的“实体感”由几何承担，D4 的“裸字”由 L1 承担，V2/V4 的暖砂/暖墨由主题承担。

---

## 9. 落地顺序（本轮不执行，仅研究结论）

1. **先冻结静态骨架**：9 态 × 颜色/填充/符号/环；D1 先跑通（零动画），确保“没有动效也能读”。
2. **再做标签求解**：纯函数 + 输入/输出契约 + 5 个固定夹具（23 / 96 / 1100 / 800 / 380）；先红后绿。
3. **再接 D2 动效**：running 呼吸、blocked 双拍、running 边流；全部加预算上限与 reduced-motion。
4. **再接全屏**：fit → 求解 → 退出恢复；hover/focus 强制保留；点击自动聚焦 + 跳转会话。
5. **最后做 D3**：opt-in、粒子 ≤12、隐藏即停；不进入默认。
6. **每一步都跑 §7 指标与 §7.2 RED 先例**；没有器械自检不得报绿。

---

## 10. 未决项（需人类裁决）

| # | 问题 | 建议 | 影响 |
|---|---|---|---|
| 1 | 默认动效选 D1 还是 D2？ | **D2** | 决定日常观感与 CPU |
| 2 | 全屏 1600 标签上限 48 是否合适？ | 48（96 节点时） | 决定密度与“看全”的平衡 |
| 3 | 异常强制配额 12 是否够？ | 12 + HUD 聚合 | 32 个 blocked 时是否可接受 |
| 4 | 分支根用 L2 短码还是 L1 全名？ | 分支根 L2 + hover 展开 | 影响“一眼认出分支” |
| 5 | completed 是否完全不常驻？ | 是（仅分支根/焦点例外） | 影响“完成态是否可见” |
| 6 | 380px 面板是否允许 4 条聚焦链标签？ | 允许，仅 focus 时 | 影响小窗可用性 |

---

## 11. 一句话总结

**动效：D2 为默认——running 呼吸、blocked 双拍、running 边单向流动，终态与空闲一律静止；标签：按舞台预算 + 集群驾驶员优先级 + 迟滞稳定的实时求解，异常/焦点/hover 强留，超出上限的异常用 HUD 聚合，常驻标签用贴地墨字而不是卡片。**

