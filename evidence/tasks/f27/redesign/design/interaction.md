# f27 集群树交互设计 · V4 细节 + 理论对齐

> **V10.3/H3=D 口径（2026-10-23）**：本文件为旧 V4 设计稿，`turnKey` 相关表述已被 **`originInputId` 因果原点** 取代（不存 `turnKey`）；正式计划以 `w1b_topology_reoptimization.md` 与 `20261023…md` 为准。本文保留作历史论证。

> 状态：**设计稿（design-only）**。不写样张、不改生产代码、不改 `public/`、不启动 dev/核/桥。
> 日期：2026-10-22
> 输入：人类第二轮反馈 `20261022_模块0_f27集群树视觉交互重构.md` §七（重点第 5/6/8 条）；V4 `v4-merged/`、V2 `v2-garden/`、V3 `v3-orbit/`；三份审计 `audit/*.md`；生产只读 `useClusterTreeActions.ts`、`ClusterTreeIso.tsx`、`EurekaAgentService.ts`、`f34_*guard.py`；理论 `06_eukaryon.tex`、`10_discrete.tex`、`04_conditions.tex`。
> 机判清单：同目录 `interaction.acceptance.json`（本文件 §8 的机器可读投影）。
> 边界：本文件只定义**交互语义、信息结构、状态机、字段与验收判据**；不声称生产已实现，不声称 f27 已闭合。

---

## 0. 阅读契约

### 0.1 三条基线

| # | 基线 | 含义 |
|---|---|---|
| B1 | **一次用户发送 = 一回合** | `turnKey = ${rootSessionId}#round_<messageId>`；节点归属 = **spawn 回合**，不因后续活动漂移（审计 T4）。 |
| B2 | **当前只演当前** | 当前画布只含 live 回合节点；历史只以归档/回放出现，不与当前混轨。 |
| B3 | **视图是投影，不是数据源** | 集群树、缩略图、治理聚合都是 VM 投影；交互只读 VM，不写回数据层（审计 V5）。 |

### 0.2 十条不变量（后文反复引用）

| # | 不变量 | 违反后果 |
|---|---|---|
| I1 | 终止回执只走 `tool_result`，**禁止** `prompt` / `prompt_async` / `delivery=steer` | 父会话出现 user 消息，`user_messages_added=0` 失效，父回合被语义打断 |
| I2 | `confirmed_at` 缺失 ⇒ 不得显示「已终止」 | 假终止；把未知冒充人类裁决 |
| I3 | 无理由 = `reason_code=null` 且 `reason_text=null` | 用空串/`interrupted`/`human_aborted` 冒充 |
| I4 | 跳转会话只复用 `NAVIGATE_SUBAGENT` + `navChain` | 另造第二套会话切换通路 |
| I5 | 缩略图内不得出现 `[data-node]`、标签、缩放、拖拽 | 每个缩略图退化成小号主树 |
| I6 | 历史只读：终止/跳转/重派/留言入口禁用 | 历史回合被当前操作污染 |
| I7 | 治理节点不进入业务主树布局；计数分列 | 治理抢占主树、业务统计失真 |
| I8 | 自动聚焦可被拖拽/滚轮/多选/操作按钮抑制 | 点选误触发镜头，或镜头与手势打架 |
| I9 | 跳转前保存 `returnAnchor`；返回不重跑聚焦动画 | 回到集群树时丢失原镜头/焦点 |
| I10 | 所有跨回合对象以 `turnKey` 隔离 | 旧节点/旧 overlay/旧回执泄漏进新回合 |

### 0.3 命名映射（避免 camelCase / snake_case 双源）

| 本设计（回执契约） | 现有 TS 投影 | 说明 |
|---|---|---|
| `reason_code` | `reasonCode` | 预设/自定义/无理由的机器码 |
| `reason_text` | `reasonText` | 预设的规范短标签，或自定义原文；无理由为 `null` |
| `confirmed_at` | `confirmedAt` | 缺失即不可显示终态 |
| `affected` | `affectedSessionIds` | `subtree` 时随上游终止的下级 |
| `parent.user_messages_added` | `parent.userMessagesAdded` | 恒 0 |
| `parent.interrupted` | `parent.interrupted` | 恒 false |

> 契约落位遵循 §4.12：f27 独有的回执/回合/治理 VM 先作为 f27 内部契约；涉及 IPC 载荷（reason_code、turnKey 落库）的部分才走 s0601。本文件不替代 s0601。

### 0.4 与 V4 的关系（一句话）

V4 的**形态**基本保留（缩略图、终止弹窗、回执抽屉、治理舱、按日归档）；本设计改的是**点击语义、字段语义、只读边界与镜头行为**，删的是**「聚焦」按钮、成本/重复预设、缩略图里的交互与标签**。

### 0.5 与同目录并行设计文档的优先级

同目录已有 `geometry.md`（几何/材质）与 `motion-labels.md`（动效/标签）。本设计与其关系：

| 维度 | 以谁为准 | 说明 |
|---|---|---|
| 镜头时长/曲线/回退 | **`motion-labels.md` §2.4 + `motion-labels.params.json`** | 聚焦 320ms、回退 280ms、适配 320ms、`cubic-bezier(.2,.7,.2,1)` |
| 聚焦取景比例/锚点 | **`motion-labels.md` §2.4** | 子树 bbox 占安全区 72%；选中节点 (55%, 50%) |
| 全局缩放上下限 | **`geometry.md` §3.6** | 0.6–2.4；聚焦优先 1.35–1.8，子树过大时允许低于 1.35 |
| 立方体几何/状态语法/材质 | **`geometry.md` + `geometry-spec.json`** | 本设计不重复定义 |
| 标签预算/优先级/全屏求解 | **`motion-labels.md` §5–§7** | 本设计只规定「聚焦不强制常显」 |
| 缩略图的尺寸/层级 | **本文件 §1** | 缩略图是交互设计的一部分，三份文档中仅本文件定义 |

> 冲突登记：`geometry.md` §3.6 写「380ms、节点 38% 高、zoom 1.35–1.8」，与 `motion-labels.md` §2.4 的「320ms、节点 50% 高、子树 72%」不一致。本文件采用 **motion-labels** 作为镜头动效权威，保留 geometry 的 0.6–2.4 全局缩放边界；若人类裁决以 geometry 为准，只需替换 §2.2/§2.3 的四个数（320→380、280→380、72%→按 geometry、50%→38%），状态机与验收锚不变。

---

## 1. 缩略扩补图

### 1.1 它回答什么问题

缩略图不是「小号主树」，而是**回合的结构指纹**。它只回答三个问题：

1. 这一回合**长成什么形状**（深/宽/扇出/分支是否均衡）？
2. **异常在哪条支线、哪个深度**（终止/阻塞/请求是否贴着主路径）？
3. 这一回合**是否值得展开**（值不值得载入回放/看详情）？

它**不回答**：节点名、工具数、耗时、回执细节、治理成员、当前正在跑什么。那些属于侧列表、详情抽屉、回执抽屉、主树。

### 1.2 信息结构（五层，按预算裁剪）

| 层 | 画什么 | 不画什么 | 预算 |
|---|---|---|---|
| L1 结构 | 主根、分支根、深度带、父子边 | 时间顺序、派发先后 | 必有 |
| L2 状态 | 节点状态 glyph（形状 + 填充 + 少量颜色） | 状态文字、图例框 | 必有 |
| L3 异常 | 异常节点半径 +0.8px、1px halo、终止斜切/阻塞方块/请求虚线 | 异常节点全名 | 必有；异常永不被采样掉 |
| L4 分支 | 分支根字母 A/B/C/D + 分支色细脊 | 非分支根的名字 | 有空间才画 |
| L5 治理 | **不画进图**；只在图外侧给 `治理 9 · 最深 3` 一行 | 治理节点、治理边、治理图例 | 一行文字 |

> 图例纪律：不做「颜色 → 含义」的图例框。缩略图下方只有**计数文字**（完成/终止/阻塞/请求），计数文字不带色块；形状差异由节点自身承担。人类已明确「所有图例都不好」。

### 1.3 三种缩略形态 + 主树：尺寸、密度、交互

| 形态 | 触发 | 尺寸（CSS px） | 节点半径 | 最大可见节点 | 标签/补注 | 交互 | 动效 |
|---|---|---|---|---|---|---|---|
| **M0 指纹** | 归档页「当前回合」钉住卡 | 196×66（>1280）；158×56（≤1280） | 2.1（根 3.4） | 30 | **0 标签**；图外一行计数 | 整图一个点击目标 → 打开 M2 | 静态，无呼吸 |
| **M1 行内扩补** | 历史回合行展开 | 240×104（主）；190×92（窄） | 1.8（根 3.0） | 60 | 仅分支根字母（≤4） | 整图 → M2；行头负责折叠 | 静态 |
| **M2 大扩补（预览）** | 点 M0/M1，或「扩补」 | 560×280；范围 420×220 ~ 640×320 | 2.4（根 3.8） | 120 | 分支根字母 + **异常编号 1~8**；右侧补注列表 | 点编号 = 只读详情；点空白 = 关闭；无缩放/拖拽 | 180ms 淡入 |
| **主树（无缩略图）** | 全屏 | 视口安全区 | 按主树密度 | 不设上限（LOD） | 按人类反馈 §7.4 标签预算 | 完整主树交互 | 按主树 |

**全屏与缩略图的关系**：全屏**不显示缩略图**，全屏的对象是整棵主树。若在全屏内打开归档抽屉，缩略图回落 M1/M2 尺寸，**不随全屏放大**；退出全屏恢复原归档滚动位置。理由：全屏的价值是沉浸看整棵树，常驻缩略图会制造第二视觉中心；若人类要求全屏也保留缩略图，只允许在归档抽屉内用 M2（上限 640×320），不常驻画布。

**密度阈值（硬约束）**：

- 节点最小间距：M0 ≥ 4.5px、M1 ≥ 5px、M2 ≥ 7px；低于阈值 ⇒ **聚合**，不得缩小节点硬塞。
- 边宽：M0 0.8px、M1 0.9px、M2 1px；无阴影、无渐变、无发光。
- 纵横比固定：按 `viewBox` 等比缩放，禁止只按容器高度拉伸。
- M0/M1 不出现文字标签（分支字母除外）；M2 的异常编号必须与右侧补注一一对应。

### 1.4 LOD 与采样（可复算）

设回合节点数 `N`、可见预算 `B`（M0=30 / M1=60 / M2=120）、深度 `D`。

1. **深度压缩**：`D > 5` 时，保留前 2 层与后 2 层，中间压成一条「⋯ 层」带；异常节点始终按真实深度画，不压。
2. **保留集**：`branchRoots ∪ anomalies ∪ root` 必保留。
3. **完成节点采样**：`k = ceil(completed / max(1, B - |保留集|))`；每 k 个完成节点保留 1 个；被省略的子树在最近保留祖先上画一个「扇形省略刻度」，并在图外标 `+N`。
4. **不伪造**：省略就是省略，不生成假节点、不把省略节点画成完成。
5. **异常优先**：异常节点永不因拥挤被撤；若异常数 > 8（M2），按「终止 > 阻塞 > 请求 > 深度浅 > 最近活动」排序，前 8 个给编号，其余在图外标 `+K 异常`。

### 1.5 点击行为

| 位置 | 单击 | 双击 | 键盘 |
|---|---|---|---|
| M0/M1 图面 | 打开 M2 预览 | 无（不导航、不聚焦） | Enter 打开 M2 |
| M2 异常编号 | 高亮该节点 + 右侧补注定位 + 只读详情 | 无 | ↑/↓ 切换编号；Enter 打开详情 |
| M2 空白 | 关闭预览，回到行展开态 | 无 | Esc 关闭 |
| M2「载入只读回放」 | 进入 replay 主画布 | 无 | Enter |

**禁止**：缩略图内的节点拖拽、滚轮缩放、hover 标签、右键菜单、终止按钮、跳转按钮。缩略图是**索引**，不是操作面。

**缩略状态机**：

```text
COLLAPSED ──行头──► ROW_OPEN ──缩略图/Enter──► PREVIEW ──「载入只读回放」──► REPLAY
    ▲                    │                         │                         │
    └──── 折叠 ◄──────────┘                         └──── Esc/空白 ◄──────────┘
    REPLAY ──「返回归档」──► ROW_OPEN（保留原行展开/滚动）
    any ──turn change──► COLLAPSED（关闭 PREVIEW/REPLAY，禁止串回合）
```

### 1.6 为什么比纯数字 / 纯列表好

| 问题 | 纯数字 | 纯列表 | 缩略扩补图 |
|---|---|---|---|
| 多少节点/多少异常 | ✅ 最快 | ✅ | ✅（计数行） |
| 深/宽/扇出形状 | ❌ | ❌（要读缩进） | ✅ 一眼 |
| 异常贴在哪条支线 | ❌ | ⚠️（要逐行找分支） | ✅ |
| 分支是否均衡 | ❌ | ❌ | ✅ |
| 快速认出上一回合 | ❌ | ⚠️（靠标题） | ✅ 结构记忆 |
| 精确节点名/耗时 | ❌ | ✅ | ❌（交给补注/详情） |
| 误操作风险 | 无 | 无 | 低（只读、单点击目标） |

**理论落点**：一次发送是一个离散检查点断面；缩略图是该断面的**结构指纹**（过程 + 状态 + 结果压缩）。它服务 EC-1（回到已知有效状态）——让人类在回滚/重开前先**认得出**旧状态；也服务 HC-3/三段交接——用形状回答「做了什么、做到哪、还剩什么」。它必须只读：已闭合断面不是活控制面，不能在其上做追溯性修改（离散边界不可逆）。

### 1.7 如何避免每个缩略图都变成小号主树

1. **信息预算封顶**：只允许 L1 结构 + L2 状态 + L3 异常；标签、治理、工具数、耗时一律出图。
2. **单一交互**：整图只有一个点击目标（打开 M2）；M2 内只有异常编号可点。没有 pan/zoom/hover。
3. **固定尺寸 + 聚合**：节点半径固定，拥挤时聚合/采样，不缩小。
4. **视觉降权**：1px 边、无阴影、无呼吸、无渐变；静态图，不与主树的动效竞争。
5. **结构不等于状态**：缩略图不显示「当前正在跑什么」；运行态只用一个静态 ring，不做 pulse。
6. **治理出图**：治理只在图外一行；不画治理节点/边，避免第二棵树。
7. **补注代替标签**：M2 用「编号 + 右侧列表」补异常，不把名字贴到节点上，避免标签碰撞与密度失控。

### 1.8 机判锚（提议，add-only）

- `[data-thumb]` / `[data-thumb-tier="M0|M1|M2"]` / `[data-thumb-nodes] / [data-thumb-anomalies] / [data-thumb-omitted]`
- `[data-thumb] [data-node]` 数量必须为 **0**（I5）
- `[data-thumb-expanded]` 打开后存在；`NAVIGATE_SUBAGENT` 不得由缩略图发出
- `[data-thumb] [data-label]` 数量为 0（M0/M1）；M2 仅 `[data-anomaly-index]` 1~8

---

## 2. 点击 → 自动聚焦

### 2.1 点击语义（先定语义，再谈动画）

| 手势 | 结果 | 说明 |
|---|---|---|
| 单击节点 | **选中 + 自动聚焦 + 打开节点卡** | 人类第 8 条：不要再给「聚焦」按钮再点 |
| 拖拽节点/空白 | 平移，**不聚焦** | 位移 > 4px 即视为拖拽 |
| 滚轮 | 缩放，**不聚焦**；结束后 250ms 内点击只选中不聚焦 | 防手势与镜头打架 |
| Shift/Ctrl/⌘ + 单击 | 多选，**不聚焦** | 多选是选择面，不是镜头面 |
| 单击操作按钮/标签/锚点 | 只执行该动作 | `stopPropagation`，不触发画布聚焦 |
| 双击节点 | **聚焦整棵分支**（不是导航） | 与单击区分：单击 = 聚焦子树 + 节点卡；双击 = 把该分支根及其子树装进视野（对齐 `motion-labels.md` §2.4） |
| 单击空白 | 关闭节点卡；若处于聚焦态 → 回退一级镜头 | 见 §2.5 |
| Esc | 按层级关闭：模态 > 抽屉 > 预览 > 聚焦 > 全屏 | 见 §2.7 |

### 2.2 聚焦范围（节点 + 子树 + 祖先链）

设目标节点 `n`：

- `S = bbox(subtree(n))`：节点及其全部后代。
- `A = bbox(ancestors(n) up to branchRoot)`：祖先链（只保留一条细脊，不展开旁系）。
- `F = S ∪ A ∪ {n}`：聚焦取景框。
- 若 `n` 是叶子：`F = n + 祖先链`（不是单点）。
- 若 `n` 是分支根：`F = 整个分支 + 主根`。
- 若 `n` 是主根：`F = 全图`（等价于适配）。

**取景约束**（与 `motion-labels.md` §2.4 对齐；`geometry.md` §3.6 的 380ms/38% 为早期值，不采用）：

```
safe = {
  left: 16, right: drawerOpen ? drawerWidth + 16 : 16,
  top: 64,            // 顶部 ribbon
  bottom: 72          // 底部状态栏
}
pad = 48（常规）/ 32（全屏）/ 24（≤1100）
目标：子树 bbox 占安全区 72%（motion-labels §2.4）
k_fit = min((safe.w - 2*pad) * 0.72 / F.w, (safe.h - 2*pad) * 0.72 / F.h)
k = clamp(k_fit, 1.35, 1.8)          // 聚焦优先放大；全局缩放 0.6–2.4
若 k_fit < 1.35 且 1.35 会裁掉子树 ⇒ 采用 k_fit（下限 0.6），不裁切
```

- 选中节点落在安全区 `(55%, 50%)`（motion-labels §2.4）；节点卡由锚定层避让，不反向推镜头。
- 若目标已完整可见且 `k ≥ targetK*0.9` ⇒ **保持当前 k**（不为了聚焦而缩小/抖动）。
- 非聚焦节点透明度 0.28，祖先链 0.72，边 0.18；120ms 内完成降权。
- 节点卡不参与取景计算（它是覆盖层）；取景只保证子树不被卡遮住，卡自身翻转/偏移。

### 2.3 镜头动画

| 参数 | 值 | 理由 |
|---|---|---|
| 聚焦时长 | **320ms** | 对齐 `motion-labels.params.json` `cameraFocus` |
| 回退时长 | **280ms** | 对齐 `cameraBack`；回退比进入略快 |
| 适配全图 | **320ms** | 对齐 `motion-labels.md` §2.4 |
| 双击分支 | **320ms** | 同上 |
| 曲线 | `cubic-bezier(.2, .7, .2, 1)`（ease-out，无回弹） | 与 V3 动效思想一致；不晕、不玩具感 |
| 降权 | 180ms ease-out | 与镜头同步但不抢 |
| 可中断 | 新点击从**当前相机**重定向 | 连点不跳帧 |
| 减少动效 | `prefers-reduced-motion: reduce` ⇒ 0.001ms 瞬移、无降权动画 | 无障碍硬约束 |
| 实现 | rAF 插值或 CSS transform transition；**不用弹簧** | 避免 overshoot |

**节点卡时机**：点击时立即出现聚焦环；镜头动画期间卡片**淡出/不跟随**；动画结束后 120ms 淡入并锚定节点屏幕位置。这样可以避免卡片在动画中追着节点跑。若用户在动画中再次点击，取消旧卡、重定向。

### 2.4 何时不自动聚焦（硬抑制清单）

| # | 条件 | 行为 |
|---|---|---|
| S1 | 指针位移 > 4px（拖拽/平移） | 只平移，不聚焦 |
| S2 | 滚轮缩放后 250ms 内 | 只选中，不聚焦 |
| S3 | Shift / Ctrl / ⌘ 多选 | 只改选择集 |
| S4 | 点击目标在 `button/a/[data-action]/[data-jump-session]/[data-terminate]/[data-label]` 内 | 只执行动作 |
| S5 | 终止模态打开 | 背景不可交互 |
| S6 | 节点已完整在安全区且 `k ≥ targetK*0.9` | 只高亮/脉冲，不移动镜头（防抖动） |
| S7 | 历史归档页 / 缩略图 | 无相机（缩略图只开 M2） |
| S8 | 回放中禁止的控制动作 | 聚焦允许；终止/跳转禁用（只读） |
| S9 | 全屏安全区冲突 | 夹取到安全区，必要时最小平移；**不自动退出全屏** |
| S10 | `prefers-reduced-motion` | 瞬移聚焦（仍然聚焦，只是不动画） |

### 2.5 返回全图（相机栈，深度 8）

- 每次聚焦/双击分支时，把当前相机 push 到 `camStack`（深度上限 8，溢出丢最旧）；同时记录 `focusSession`。
- **回退一级**：`Esc`（按层级）/ 面包屑点上级 / 点空白；280ms 回到栈顶。
- **回到全图**：面包屑「本轮」/ 键盘 `0` / 底栏「适配」；320ms fit，清空 `camStack`。
- 返回目标：`camStack.pop()`；若用户在聚焦期间手动 pan/zoom，清空栈，回退/全图都走 fit。
- 若目标节点被移除：优先聚焦其父节点；无父则 fit。
- 场景/回合切换：清空 `camStack` 与 `focusSession`，直接 fit；不跨回合恢复镜头。
- 面包屑：`本轮 #187 / A / A1`；点祖先 chip 聚焦该祖先（push 栈）；点「本轮」回全图。面包屑是聚焦态的**退出入口**，也是方向感来源。

### 2.6 状态机

状态：

| 状态 | 含义 | 进入动作 |
|---|---|---|
| `IDLE` | 无手势、无动画 | 默认 |
| `PRESS` | 指针按下节点，等待判定 | 记录起点、时间 |
| `DRAG` | 平移中 | 位移 > 4px |
| `FOCUS_ANIM` | 镜头动画中 | 合法点击 |
| `FOCUSED` | 聚焦完成，节点卡已开 | 动画结束 |
| `RETURN_ANIM` | 回退一级或回全图动画中 | Esc/空白/面包屑/适配 |
| `FROZEN` | 跳转会话期间冻结相机 | 点「跳转会话」 |
| `SUPPRESSED` | 手势冷却（仅抑制聚焦） | 滚轮/拖拽结束后 250ms |

转移：

```
IDLE ──pointerdown(node)──────────────► PRESS
PRESS ──move > 4px────────────────────► DRAG
PRESS ──up(clean)─────────────────────► FOCUS_ANIM
PRESS ──up(suppressed/multi/action)───► IDLE（只选中）
DRAG  ──up────────────────────────────► SUPPRESSED ──250ms──► IDLE
FOCUS_ANIM ──anim end─────────────────► FOCUSED
FOCUS_ANIM ──pointerdown(node)────────► FOCUS_ANIM（重定向）
FOCUSED ──dblclick(branch)────────────► FOCUS_ANIM（目标=该分支根；push 栈）
IDLE ──dblclick(branch)───────────────► FOCUS_ANIM（目标=该分支根；push 栈）
FOCUSED ──Esc/blank───────────────────► RETURN_ANIM（pop 栈）
FOCUSED ──fit / breadcrumb「本轮」────► RETURN_ANIM（清栈，fit）
FOCUSED ──jump click──────────────────► FROZEN（保存 returnAnchor=栈顶，镜头不动）
FOCUSED ──node removed────────────────► FOCUS_ANIM(parent) 或 RETURN_ANIM
FOCUSED ──scene/turn change───────────► IDLE（fit，清 camStack/focusSession）
RETURN_ANIM ──anim end────────────────► IDLE
FROZEN ──从子会话返回─────────────────► FOCUSED（按栈顶直接恢复，无动画）
```

守卫：

```
clean      = !moved && !multi && !action && !suppressed && !modalOpen
suppressed = now - lastWheelOrDrag < 250ms
action     = target.closest('button,a,[data-action],[data-jump-session],[data-terminate],[data-label]')
alreadyOk  = bbox(node) ⊆ safe && cam.k >= targetK * 0.9
```

### 2.7 与抽屉/全屏/标签的关系

- **抽屉**：打开时 `safe.right` 收窄；聚焦目标在剩余画布居中；不自动关抽屉（用户可对照详情）。
- **全屏**：安全区去掉 ribbon/底栏；聚焦不退出全屏；退出全屏恢复进入前相机（V3 行为保留）。
- **标签**：不强制切到「常显」。聚焦时**总是**显示选中节点标签 + 视野内异常标签（≤6）；其余遵循用户当前标签模式（悬浮/常显/隐藏）。避免「一点就满屏标签」。
- **hover**：hover 只出 tooltip，不改相机；点击才聚焦。hover 卡不提供「跳转会话」，避免与点击后的动作卡竞争。

### 2.8 机判锚

- `[data-cam-world]` 的 `transform`（或 `data-cam-k/tx/ty`）在点击后 320ms（±80ms）内变化；全局 `k` 在 `[0.6, 2.4]`，聚焦目标 `k_fit` 优先落在 `[1.35, 1.8]`。
- 聚焦目标 bbox 在 `safe` 内（容差 2px）；非聚焦节点 opacity ≤0.35；祖先 ≥0.6。
- 拖拽后点击：`k` 变化 ≤0.01（不聚焦）；滚轮后 250ms 内点击：同上。
- 回退：`cam` 与 `camStack` 栈顶差 ≤1px；全图：`cam` 与 fit 差 ≤1px；`camStack` 清空。
- 减少动效：`matchMedia('(prefers-reduced-motion: reduce)')` 下，1 帧内到位，无 transition（0.001ms）。

---

## 3. 点击 → 跳转会话

### 3.1 按钮位置、文案、层级

| 位置 | 文案 | 层级 | 说明 |
|---|---|---|---|
| 点击节点后的**节点卡** | `跳转会话 →` + 副文案「只读查看该 subagent 会话」 | 主按钮 | 人类第 8 条要求「点击后有按钮」 |
| 详情抽屉头部 | 同上 | 主按钮 | 抽屉打开时仍可达 |
| hover 卡 | **不出现** | — | hover 不承担导航，避免误触 |
| 缩略图 | **不出现** | — | 缩略图是索引 |
| 治理节点 | **不出现**（改为「查看治理详情」） | — | 治理不是业务会话 |

- 按钮不放在节点本体上（节点本体是聚焦/选择目标）；放在动作卡里，天然与聚焦解耦。
- **不做二次确认**：跳转是非破坏、可返回的动作；确认框只会增加摩擦。可回退性由 `ReturnAnchor` + 「返回集群树」保证，而不是由确认框保证。
- 动作卡按钮顺序：`跳转会话`（主）→ `详情`（次）→ `终止`（危险，分隔线隔开）。
- 键盘：节点卡内 `Tab` 可达；`Enter` 触发；`Esc` 关闭卡片。

### 3.2 跳到哪个会话

复用现有导航链，不新造通路：

```ts
// 语义与 ClusterTreeTrigger.handleNavigate 一致
emit(EVENT_NAMES.NAVIGATE_SUBAGENT, {
  childSessionId: node.sessionId,          // cherry id（必要时主进程归一为核 ses id）
  ref: node.displayName ?? node.id,
  navChain: [rootId, ..., node.sessionId]  // 根 → … → 目标
})
```

- **目标** = 该业务节点对应的 subagent 会话（不是父会话、不是治理会话）。
- `navChain` 必须完整、无重复、首端 = 当前根、末端 = 目标；**不合法时省略 `navChain`**，由消费侧回落 `tryPushNavPath`（不伪造链）。
- 消费侧 = `AgentChat` 现有 `NAVIGATE_SUBAGENT` 处理（`AgentChat.tsx:735-775`）；子会话视图是**只读**的。
- 若节点无 `sessionId` / 映射未解析 / 是 root / 是治理节点 / 是历史回放 ⇒ 按钮**禁用**，并给出原因 tooltip；不静默失败。

### 3.3 如何保持集群树可回退

生产现状：集群面板只在 `open` 时挂载（`ClusterTreeTrigger.tsx:198`），关闭即丢相机。设计不依赖面板常驻，要求一个**按会话+回合键控的视图存储**：

```ts
ReturnAnchor {
  rootSessionId: string
  turnKey: string
  nodeId: string
  cam: { k: number; tx: number; ty: number }
  fitMode: 'auto' | 'manual' | 'focus'
  selectedId: string | null
  focusNodeId: string | null
  labelMode: 'off' | 'hover' | 'on'
  govOpen: boolean
  createdAt: number
  source: 'cluster-tree'
}
```

规则：

1. 点「跳转会话」时，保存 `ReturnAnchor`（含 `targetCam`，不是动画中间帧）；**冻结相机**，不跑聚焦。
2. 子会话视图头部出现 `← 返回集群树 · C2`（仅当 `navOrigin='cluster-tree'`）；点击后 `navPath` 回到根并重开面板。
3. 返回时**直接恢复**相机/焦点/选择/标签/治理开合，**不重跑聚焦动画**（最多 160ms 淡入）。
4. 若离开期间回合已切换：丢弃 anchor，打开**当前回合**并 fit；显示 toast「回合已更新，已回到当前回合」。**禁止**把旧回合相机套到新回合。
5. 若目标节点在离开期间被终止：仍恢复焦点，但卡片显示终态；不再次跳转。
6. `ReturnAnchor` 只存视图态，不写数据层（V5）；内存优先，可选 sessionStorage；刷新丢失可接受，跨回合串用不可接受。

### 3.4 与「自动聚焦」不冲突

**明确顺序**：点击节点 → 自动聚焦 → 动作卡出现 → 点「跳转会话」。不是 hover 直接跳，也不是双击跳。

```text
单击节点
  → 选中 + 自动聚焦（320ms）
  → 动作卡淡入（120ms，锚定节点）
  → 点「跳转会话」
  → 保存 ReturnAnchor（targetCam）+ 冻结相机
  → emit NAVIGATE_SUBAGENT { childSessionId, ref, navChain }
  → 子会话只读视图（navPath 根→…→目标）
  → 点「← 返回集群树」
  → navPath 回根 + 重开面板 + 恢复 ReturnAnchor（不重跑聚焦动画）
```

```text
live 节点 ──click──► 选中/聚焦 ──card──► [跳转会话] ──emit──► 子会话只读
   ▲                                                        │
   └──────────── [← 返回集群树] ◄── ReturnAnchor 恢复 ◄──────┘
```

**冲突守卫**：

| 冲突点 | 守卫 |
|---|---|
| 按钮点击冒泡到画布 → 又聚焦一次 | 按钮 `stopPropagation`；`action` 守卫；`source='action'` |
| 镜头动画中跳转 | 允许；`returnAnchor.cam` 存**目标相机**，返回时恢复目标，不恢复中间帧 |
| 跳转后面板卸载丢相机 | `ReturnAnchor` + 视图存储；重开恢复 |
| 返回时重跑聚焦 → 镜头又动一次 | 返回路径 `FROZEN → FOCUSED` 直接恢复；不触发 `FOCUS_ANIM` |
| 跳转期间节点被终止/移除 | 返回时若节点不在：聚焦父节点；无父则 fit；不伪造节点 |

### 3.5 只读 / 禁用矩阵

| 场景 | 按钮 | 原因 |
|---|---|---|
| live 回合，业务节点，session 可解析 | **启用** | 正常审查 |
| live 回合，root | 隐藏 | 已在主会话 |
| live 回合，治理节点 | 隐藏（改「治理详情」） | 治理是环境约束 |
| `requested` 但 session 已存在 | 启用（只读查看） | 可看启动过程 |
| `requested` 且 session 缺失 | 禁用 +「尚未建立会话」 | fail-visible |
| archive 列表 / replay | **禁用** | 历史只读（人类明确要求） |
| 终止模态打开 / 提交中 | 禁用 | 防止动作竞争 |
| 全屏 | 启用（同样安全区） | 全屏不是只读 |

### 3.6 与现有 `NAVIGATE_SUBAGENT` 的语义关系

- **同一事件、同一 payload、同一消费侧**；本设计不新增事件、不新增 IPC、不直接 `setNavPath`。
- 语义 = 「进入该 subagent 的只读会话视图」；不是「控制该会话」、不是「恢复执行」、不是「把父会话切走」。
- 治理节点**不**发此事件；缩略图**不**发此事件；历史**不**发此事件。
- 失败模式：链不合法 ⇒ 省略 `navChain`；session 未解析 ⇒ 禁用；消费侧拒绝 ⇒ 保持当前视图（不炸渲染）。

### 3.7 机判锚

- `[data-node-card] [data-jump-session]` 存在且 `disabled=false`（仅限 §3.5 启用矩阵）。
- 点击后 `NAVIGATE_SUBAGENT` 恰 1 次，payload `childSessionId/ref/navChain` 精确匹配。
- `[data-nav-path]` 末端 = 目标；子视图头部出现 `[data-return-cluster]`。
- 返回后 `cam` 与 `ReturnAnchor.cam` 差 ≤1px；`focusNodeId` 一致；**无**第二次 `FOCUS_ANIM`（可由相机变化次数/时长判定）。
- 历史：`[data-jump-session][aria-disabled=true]`；点击不产生 `NAVIGATE_SUBAGENT`。

---

## 4. 终止弹窗

### 4.1 入口与前置条件

- 入口：节点卡「终止」、详情抽屉「终止」。
- 仅 `running | blocked | requested` 可终止；`completed | terminated | unknown` 不可。
- root 不可终止；治理节点不可在此终止（治理有自己的仲裁/停止链）；`arbitrationStatus='arbitrating'` 时禁用（仲裁接管）。
- 历史/回放：入口不存在。
- 点击「终止」不导航、不聚焦（`stopPropagation`）。

### 4.2 范围选择（含下级 / 仅当前）

| 选项 | 文案 | 语义 | 默认 |
|---|---|---|---|
| `subtree` | **含全部下级（推荐）** | 目标 + 所有 `running/requested` 后代 → terminated；`completed` 保留；`blocked` 保留并标注「上游已终止 · 未启动」 | ✅ |
| `node` | **仅当前节点** | 只终止目标；下级继续运行，可能出现孤儿 | — |

**后果预览（取代二次确认）**：

```
将终止 1 个运行中 + 0 个已请求
2 个已完成保留 · 1 个阻塞保留（标记上游已终止）
影响 6 个节点（C, C1, C1a, C1a1, C2, C2a）
```

- **需要范围选择**：默认 `subtree`，因为只终止当前会留下继续运行的孤儿下级（资源浪费 + 状态误导）；但必须提供 `node` 并显示孤儿警告。范围不是可选项的堆料，而是终止语义的一部分。
- 数字从 VM 实时派生；不写死。
- `node` 选项显示警告：「下级会继续运行，可能变成孤儿」；确认按钮文案变为 `仅终止 C`。
- 叶子节点没有下级：隐藏范围选择，`scope='node'`，`affected=[]`。

### 4.3 理由：3 个预设 + 自定义 + 无理由

| 顺序 | 人类可读标签（弹窗） | `reason_code` | `reason_text`（回执规范短标签） | 理论落点 | 何时用 |
|---|---|---|---|---|---|
| 1 | **方向不对了** | `direction_drift` | `方向漂移` | EC-7（路径与契约静默漂移、价值取舍）；SC-1（价值闭合冲突） | 任务路径偏离本轮目标/契约/人类意图，继续会放大返工 |
| 2 | **证据不够，没法确认** | `insufficient_evidence` | `证据不足` | EC-1（回到已知有效状态）+ 三值状态「当前不可判定」 | 产出无法被独立验证、闭合判定缺证据，不能把未知冒充完成 |
| 3 | **我不需要了 / 计划变了** | `human_withdrawal` | `人类撤回` | SC-1（价值闭合）+ H3（人类裁决/制动权） | 需求撤回、优先级变化、方向重排；不是子代理失败 |
| + | **其他原因（自己填）** | `human_note` | 用户原文（trim，1~120 字） | 保留自由文本，避免三选一强迫 | 以上都不准确 |
| 无 | **不提供理由（人类终止）** | `null` | `null` | 事实归因可证：actor=human + confirmed_at + evidence；不是 timeout/error | 人类只想停，不想解释 |

**不纳入预设**：成本超限、重复无效、上游失效。理由：它们可由治理/哨兵自动判定，或已被「方向/证据」覆盖；放进弹窗会让人类从「价值判断」退化为「选分类」，增加认知负担（H3 分析瘫痪）。若后续真实使用高频，再按测量结果加第 4 个预设，不在本轮拍脑袋。

**理论标签不膨胀枚举**：`value_closure_conflict`（SC-1）与 `unverifiable_closure`（EC-1 + 三值）作为回执附注里的 `theory_tags`，不单独占 `reason_code`。`reason_code` 保持 4 值 + null（`direction_drift / insufficient_evidence / human_withdrawal / human_note / null`），避免「同一理由多个近义词」导致机器判据漂移。

**标签纪律**：

- 弹窗只说人话：不出现 `direction_drift` / `EC-7` / `value_closure_conflict` 等术语。
- 回执保留术语：`reason_code` + 规范短标签 + `actor/cause`；原始 JSON 可见。
- 预设的 `reason_text` 是规范短标签（不是用户原话）；自定义才是原文；无理由两个字段都为 `null`。

### 4.4 交互流程

```
节点卡「终止」
  └─ 打开模态（focus trap；默认 scope=subtree；理由未选；确认禁用）
       ├─ 选范围（subtree/node）→ 后果预览更新
       ├─ 选理由（1/2/3/4/0）→ 确认启用（custom 需非空）
       ├─ 取消/Esc/点遮罩 → 关闭；无动作
       └─ 确认 → SUBMITTING（全禁用；按钮「终止中…」；忽略连点）
             ├─ ok + confirmed_at → CONFIRMED：关模态，节点/子树更新，打开回执抽屉，toast
             ├─ ok + confirmed_at=null → UNCONFIRMED：关模态，节点保持原状态 + 「未确证」overlay；不显示「人类终止」
             └─ error → ERROR：模态保持，内联错误；不乐观更新
```

- **无二次确认模态**。第一次模态就是确认；第二次确认只会增加点击与疲劳，与 H3「降低决策认知成本」相反。
- 二次确认的替代：① 理由未选时确认禁用；② 后果预览（影响几个节点）；③ 危险色 + 动态按钮文案；④ 提交中禁用连点。
- 键盘：`1/2/3` 预设、`4` 自定义、`0` 无理由、`Tab` 范围、`Enter` 确认（仅合法）、`Esc` 取消。
- 自定义输入：只有选中「其他原因」才出现；`maxlength=120`；trim 后为空 ⇒ 确认禁用；显示计数。
- 关闭模态后焦点回到「终止」按钮（可访问性）。

### 4.5 与「父线程不被打断」的关系

弹窗底部固定一行（不是理由选项）：

> 终止只产生结构化 `tool-result` 回执：`user_messages_added: 0`、`parent_interrupted: false`。不会写入父会话 user message，也不会打断父回合。

- 这不是让人类选择「是否通知父线程」；回执是**自动**的。
- 生产现存的两条 `prompt` 注入（树内「向上级留言」与 F34 父级兜底）**不得**挂在人类终止路径上（见 §5.7）。弹窗里不再提供「向上级留言」输入框；自定义理由只进 `reason_text`，不进父会话。
- 若未来确实需要人类给父线程留言：另立交互、另走显式 queue/只读注记通道、明确禁止 `steer`；不在本设计内。

### 4.6 状态机

| 状态 | 含义 | 允许的转移 |
|---|---|---|
| `CLOSED` | 无模态 | 打开 → `OPEN_EMPTY` |
| `OPEN_EMPTY` | 已打开，理由未选 | 选理由 → `OPEN_VALID`；取消 → `CLOSED` |
| `OPEN_VALID` | 理由合法（custom 非空） | 改理由 → `OPEN_VALID`；取消 → `CLOSED`；确认 → `SUBMITTING` |
| `SUBMITTING` | 已提交，等待确证 | 成功 → `CONFIRMED`；未确证 → `UNCONFIRMED`；失败 → `ERROR` |
| `CONFIRMED` | 终态已确证 | 关闭 → `CLOSED` |
| `UNCONFIRMED` | 请求已发但无 `confirmed_at` | 重试 → `SUBMITTING`；关闭 → `CLOSED`（节点保持原状态） |
| `ERROR` | 动作失败 | 重试/取消 → 前态 |

守卫：

```
valid = reasonSelected && (reason !== 'custom' || trim(text).length > 0)
canConfirm = valid && scopeSelected && !submitting && !readonly
confirmed = result.ok && result.confirmed_at != null
```

幂等：

- `request_id = hash(target + scope + requested_at + actor)`；重复确认/双击只发 1 次。
- 同一目标已有 `confirmed_at` ⇒ 不再弹窗；按钮显示「已终止」。
- 同一目标并发两次（另一窗口）⇒ 以先确证者为准，后到者显示「已终止（重复操作已忽略）」。

### 4.7 机判锚

- `[data-term-modal]`；`[data-term-reason="direction_drift|insufficient_evidence|human_withdrawal|human_note|none"]`。
- `#termConfirm` 初始 `disabled=true`；选理由后 `false`；custom 空 ⇒ 仍 `true`。
- `[data-term-scope="subtree|node"]`；`[data-term-consequence]` 文本含节点计数。
- 提交后 `[data-receipt-kind="task_terminated"]` 出现；`[data-node][data-state="terminated"]` 仅在 `confirmed_at != null` 时出现。
- 双击确认：`terminate` IPC 调用 1 次；回执 1 条；第二次按钮 `disabled`。
- 未确证 mock：`confirmed_at=null` ⇒ 节点**不**变为 terminated；出现 `[data-term-unconfirmed]`；不出现「人类终止」文案。

---

## 5. 父线程回执

### 5.1 可见 / 不可见边界

| 平面 | 看到什么 | 看不到什么 | 判据 |
|---|---|---|---|
| **父模型输入** | 结构化 tool result（`task_result` / `task_error` + `metadata.cancelReason` + 回执附注） | user 消息、自然语言「继续跑」指令 | 父 message 表 `role=user` 差集 = 0；task part 有 `cancelReason` |
| **父会话聊天流** | 委派块状态（completed/terminated）、回执入口 | 终止理由气泡、user 消息 | DOM `[data-role=user]` 数量差 = 0 |
| **渲染层回执抽屉** | 回执卡片、原始 JSON、事件流 | — | `[data-receipt-kind]`；`delivery=tool_result` |
| **子会话视图** | 头部「已被人类终止」只读提示 | 终止按钮、重派 | `[data-sub-readonly=true]` |
| **治理/事件账本** | `human.terminate` / `parent.receipt.delivered` / `parent.turn.continued` | `user.message` 注入事件 | 事件流无 `user.message` |
| **日志/证据** | action_receipt / idle_confirm / cancel_reason | — | `evidence[]` 可复算 |

固定徽标（回执抽屉抬头）：

```
structured tool-result · user_messages_added: 0 · parent_interrupted: false
```

### 5.2 A/B 完成 + C 终止并存

- 三条独立回执：A `task_result completed`、B `task_result completed`、C `task_terminated`。
- 不聚合、不互相覆盖；C 终止**不会**把 A/B 改成 terminated，也**不会**把整回合标成 terminated。
- 到达顺序 = 真实顺序；UI 可按分支分组，但不得隐藏任何一条。
- 若 C 先终止、A/B 后完成：父回合继续，A/B 的回执后到；抽屉增量更新，不刷新整页。
- 若 A/B 已完成、C 后终止：A/B 保持 completed；C 及其运行/请求后代 terminated；blocked 后代保留并标注。
- 若父回合在终止时已结束：回执仍落账，但 `parent.turn_state='not_active'`；**不得**假称「父回合继续」。

### 5.3 `user_messages_added=0` / `parent_interrupted=false` 怎么测

| 断言 | 方法 | 通过条件 |
|---|---|---|
| 父会话没有新增 user 消息 | 终止前后拉父会话 `GET /session/{parent}/message`，统计 `role=user` | 差集 = **0**（按 message id 集合，不按文本） |
| 父回合未被打断 | 观察终止后的 assistant/tool 事件、turn 状态 | 无 abort；`parent_interrupted=false`；`parent.turn_state ∈ {continued, not_active}` |
| 没有 prompt 注入 | 主进程/Python guard 的 `POST /api/session/*/prompt` 调用计数 | 人类终止路径 = **0**；F34 兜底也不得在此路径触发 |
| 回执只走 tool-result | 回执 `delivery=tool_result`；渲染层 `renderer_visibility=hidden` | 聊天流无 user 气泡；委派块/抽屉可见 |
| 无理由可确证 | `actor/cause/reason_code/reason_text/confirmed_at/evidence` | `actor=human`、`cause=human_terminated`、`reason_code=null`、`reason_text=null`、`confirmed_at!=null`、`evidence≥2` |

> 关键区分：`parent_interrupted=false` 是「父 run 没被 abort」；`user_messages_added=0` 是「没有伪造人类输入」。两者必须同时成立，缺一即红线。

### 5.4 无理由可确证

无理由不是「未知原因」，而是一个**肯定的事实归因**：

```
actor          = human
cause          = human_terminated
reason_code    = null
reason_text    = null
confirmed_at   = <非空>
evidence       = [action_receipt, idle_confirm]  // 至少 2 条
scope          = node | subtree
affected       = [...]
```

UI 文案：`人类终止（无理由） · reason_code=null · reason_text=null · actor=human · cause=human_terminated`；下方固定一句：`已确证 ≠ timeout / ≠ error`。

红线：`confirmed_at` 缺失或 `evidence` 为空 ⇒ **不得**显示「人类终止」，只能显示「终止未确证 / 状态未知」（I2）。`actor!='human'` 的终止（guard/engine/parent）即使 `reason_code=null`，也不得显示「人类终止（无理由）」——必须按 actor 显示「疑似卡死终止 / 父级中断 / 引擎中断」。

### 5.5 最小字段表

| 字段 | 类型 | 必需 | 语义 | 机判 |
|---|---|---|---|---|
| `actor` | `'human' \| 'guard' \| 'parent' \| 'engine' \| 'unknown'` | ✅ | 谁发起 | 人类终止 = `human` |
| `cause` | `'human_terminated' \| 'suspected_hang' \| 'timeout' \| 'parent_interrupt' \| 'cascade' \| 'unknown'` | ✅ | 为什么 | 人类终止 = `human_terminated`；不得从 `failed` 反推 |
| `reason_code` | `'direction_drift' \| 'insufficient_evidence' \| 'human_withdrawal' \| 'human_note' \| null` | ✅ | 人类理由的机器码 | 无理由 = `null`；预设三选一；自定义 = `human_note` |
| `reason_text` | `string \| null` | ✅ | 预设规范短标签 / 自定义原文 / 无理由 null | 无理由 = `null`；custom 非空；预设非 `human_note` |
| `confirmed_at` | `number \| null` | ✅ | 核/主进程确证时间 | `null` ⇒ 不得显示终态 |
| `evidence` | `{kind,id,source,at}[]` | ✅ | 可复算锚 | ≥2；含 action_receipt + idle_confirm/cancel_reason |
| `scope` | `'node' \| 'subtree'` | ✅ | 终止范围 | `node` ⇒ `affected=[]` |
| `affected` | `string[]` | ✅ | 随上游终止的下级 | `⊆ subtree(target)`；不含 completed/blocked |

扩展字段（建议，不替代上表）：

| 字段 | 类型 | 语义 |
|---|---|---|
| `id` | `string` | 回执 id |
| `session_id` | `string` | 被终止子会话（cherry id） |
| `turn_key` | `string` | spawn 回合 |
| `requested_at` | `number` | 请求时间 |
| `delivery` | `'tool_result'` | 只允许工具结果 |
| `parent.user_messages_added` | `0` | 恒 0（断言值，不是输入） |
| `parent.interrupted` | `false` | 恒 false |
| `parent.turn_state` | `'continued' \| 'not_active'` | 父回合是否仍在进行；不得假称 continued |
| `renderer_visibility` | `'hidden' \| 'badge' \| 'drawer'` | 渲染层呈现级别 |

> 与审计 §7.3 的差异：本设计在 `reasonText` 之外显式增加 `reason_code`（人类第二轮要求），并把「无理由」定义为 `reason_code=null`；同时保留 `reason_text=null` 以兼容审计 R3。两者同时成立，无歧义。

### 5.6 事件流（无 user.message）

```
human.terminate.requested   { target, scope, reason_code }
human.terminate.confirmed   { confirmed_at, evidence_ids }
subagent.<target>.cascade   { affected[] }
parent.receipt.delivered    { delivery: 'tool_result', renderer: 'hidden' }
parent.turn.continued       { parent_turn_state: 'continued' | 'not_active' }
```

禁止出现：`user.message`、`prompt.injected`、`parent.steer`、`delivery=steer`。

### 5.7 与生产现存注入路径的关系（必须在 R2 拆除）

| 生产路径 | 现状 | 本设计要求 |
|---|---|---|
| 树内「向上级留言」`ClusterTreeIso.tsx:311-320` → `sendParentMessage` → `POST /api/session/:parent/prompt` (`EurekaAgentService.ts:5035-5087`) | 终止后可注入父会话 user 消息；默认 `delivery=steer` | **从终止流程删除该输入框**；自定义理由只进 `reason_text`；若未来要留言，另立交互、走非 steer 的显式通道 |
| F34 父级兜底 `f34_eureka_guard.py:709-730, 732-827` | 父 task part 无 `cancelReason` 时，用 prompt 注入「已终止，请继续」 | 人类终止路径**不得**触发；兜底本身也应改为结构化事件/只读注记；`user_messages_added=0` 判据覆盖此路径 |
| 根会话起搏 `f34_eureka_guard.py:898-912` | 用 prompt 注入续跑文本 | 与人类终止无关，但同属「机→父不得用 user message」纪律；单独治理 |

> 这是本设计最危险的外部冲突：**只要保留任何一条 prompt 注入，`user_messages_added=0` 就是假绿**。UI 做得再对，语义也会被打穿。

---

## 6. 回合归档

### 6.1 回合定义与键

- **一次用户发送 = 一回合**；`turnKey = ${rootSessionId}#round_<messageId>`。
- 节点归属 = **spawn 回合**（不可因后续活动漂移）；活动只作为独立字段。
- 同一 `turnKey` 全局唯一；同一节点恰好一个 `turnKey`；重复 messageId 去重。
- 归属不明的节点进 `unassigned`，**显式计数**，不静默并入 live、不丢弃。

### 6.2 当前只演当前

- 当前画布只渲染 `turnView='live'` 的当前回合节点。
- 切到归档/回放时：暂停当前画布的 rAF/呼吸/边流动；数据订阅保留（当前回合仍在后台跑），但不把新事件画进归档。
- 归档里“当前回合”钉住卡随 live 更新，但历史行不因 live 变化而改。
- 新回合开始：若用户在归档，显示「新回合 #188 已开始」chip，**不自动切走**；回到当前后 fit。

### 6.3 历史只读

- `readonly=true`：终止、跳转、重派、留言、治理动作全部禁用；节点详情、相机、回执抽屉只读。
- 回放使用**快照 VM**，不订阅 live registry；live 更新不得改变回放画面。
- 历史缩略图静态：无呼吸、无 hover 标签、无节点点击（只开 M2）。
- 回放入口只有「载入只读回放」；退出有「返回归档 / 回到当前」。

### 6.4 缩略图 + 按日收纳

| 区域 | 内容 | 行为 |
|---|---|---|
| 钉住卡 | 当前回合：LIVE 徽标、回合号、标题、提示词摘要、分支完成度、M0 指纹、`回到当前回合` | 始终置顶；不随滚动消失 |
| 日期组 | 今天 / 昨天 / 10-20 / 10-19 … | 今天默认展开，较早默认折叠；组内按 `startedAt` 降序 |
| 历史行 | 时间、回合号、标题、节点数/深度/耗时、状态印章、chevron | 行头点击展开/收起 |
| 行展开 | 摘要、状态桶、分支完成度、治理摘要、M1 指纹、`载入只读回放` | 缩略图点击 → M2；回放入口独立 |
| 载入更早 | 追加更早回合 | 显示 `已载入 / 共 N`；不伪造行 |

- 纵向单列滚动；禁止横向无限堆叠。
- 状态印章：`已完成` / `含终止` / `含阻塞` / `未确证`；**只要有 `requested` 或 `unknown` 就不得标「已完成」**（三值纪律）。
- 空回合（非集群）：只有根 + 「0 委派」说明；缩略图是单点；不伪造分支。

### 6.5 跨回合不泄漏

| # | 规则 |
|---|---|
| L1 | 当前/历史/回放的节点集合按 `turnKey` 过滤；两回合节点 id 交集必须为 0（同名节点加 turn 命名空间）。 |
| L2 | 所有 overlay/抽屉/卡片带 `turnKey`；换回合先关闭旧 overlay。 |
| L3 | 相机/焦点/选择按 `turnKey` 键控；换回合清空，不恢复旧镜头。 |
| L4 | 回执按 `turnKey` 归属；旧回执不得出现在新回合抽屉。 |
| L5 | 治理聚合键 = `gov:${turnKey}`；换回合重建，不把旧治理成员带进来。 |
| L6 | `unassigned` 显式展示；禁止把无 `turnKey` 的节点塞进 live。 |

### 6.6 状态机

```
LIVE ──打开归档──► ARCHIVE
ARCHIVE ──载入回放──► REPLAY（只读，selectedTurnKey）
REPLAY ──返回归档──► ARCHIVE
REPLAY ──回到当前──► LIVE（selectedTurnKey=null）
任意 ──新回合开始──► 同视图；pinned 更新；不自动切走
任意 ──turn 变化──► 清 selection/focus/camera/overlay；按 turnKey 重建
任意 ──全屏切换──► 同一 turnView，mode=fullscreen；退出恢复相机/标签/治理
```

### 6.7 机判锚

- `[data-turn-key]` 在画布根、每个节点、每个归档行上一致。
- 两回合 `[data-node]` id 交集 = 0；`[data-unassigned-count]` 可见（>0 时）。
- 归档 `[data-readonly=true]`；`[data-terminate]` 0 个；`[data-jump-session]` 全部 `aria-disabled=true`。
- 切换回合后 `selectedId=null`、`focusNodeId=null`、相机 = fit；旧抽屉关闭。
- 回放期间 live 事件到达：回放 DOM 不变（快照隔离）。

---

## 7. 治理聚合交互

### 7.1 折叠摘要（≤4 字段）

```
治理 9 · 运行 3 · 阻塞 1 · 最深 3 层
```

- 字段：数量、状态摘要（只显示非零的 running/blocked/terminated）、最大**相对**嵌套深度。
- 第 4 字段可选「最近活动 12s 前」；但折叠态总计不超过 4 个字段（G7）。
- 异常时左侧色条 + `阻/终` 彩字；不自动展开、不弹窗、不改相机。
- 业务统计与治理统计**分列**：`业务 22（深 4）` / `治理 9（最深 3）`；禁止合成一个「总计」。

### 7.2 展开三家族

```
Geass 4 · 运行 2
  Geass · 终止回执 schema      运行 01:12   [详情]
    Geass · 证据核验            阻塞 00:42   [详情]
Homura 2 · 完成 2
  Homura · 状态投影           完成 00:18   [详情]
GN-004 3 · 运行 1
  GN-004 · 终止回执核验        运行 00:06   [详情]
unknown 0（不显示空族）
```

- 族顺序固定 Geass → Homura → GN-004；`unknown` 单独成组，**不得**默认归 Homura。
- 成员按治理内部相对深度缩进（`depthRel * 10px`）；族前有竖向色轨。
- 行内容：名称、状态、时长；hover 补绝对深度/最后命令；点击 = 只读详情。
- 折叠/展开不重排业务树，不触发业务相机。

### 7.3 点击治理节点：跳会话还是只读？

| 动作 | 默认 | 说明 |
|---|---|---|
| 单击成员行 | **只读详情**（抽屉） | 族、角色、父、相对/绝对深度、状态、时长、最后命令、证据 |
| 「定位业务父节点」 | ✅ | 关闭抽屉，聚焦业务父节点（不是治理节点）；这是治理回到主树的唯一入口 |
| 「在只读会话中查看」 | 次按钮，默认不主推 | 仅当治理节点有真实可解析 session 且 live；历史禁用；不改变「治理默认只读」的定位 |
| 「终止」 | ❌ | 治理有自己的仲裁/停止链，不在业务树终止 |

**为什么默认不跳会话**：治理是环境约束，不是业务执行分支。跳进治理会话会把用户从业务上下文拽走，且治理会话的阅读价值主要在裁决/证据，不在对话流。默认只读详情 + 定位业务父节点，既保留可追溯性，又不让治理抢占注意力。

### 7.4 如何避免治理抢占主树

| 手段 | 规则 |
|---|---|
| 物理分离 | 治理固定收在右下 dock / 右侧抽屉；不进入主树布局求解 |
| 计数分离 | 业务统计不含治理；治理单独一行；不合并 |
| 画布零治理节点 | 主树不画治理立方体/治理边；最多在每个有治理子节点的业务父旁放 1 个 10px 盾形锚点（总数 ≤8，其余进 dock） |
| 锚点语义 | 锚点只表示「此处有治理」，点击打开 dock 并过滤到该父节点；锚点不可展开 |
| 默认折叠 | dock 默认折叠；只有异常徽标，不自动展开 |
| 不抢镜头 | 展开/收起/点击成员均不改业务相机；不自动 fit |
| 形状/色相 | 治理用盾形/六边形 + 冷色；业务用立方体 + 暖色；不靠颜色单独区分 |
| 全屏降级 | 全屏隐藏 dock，只留 `治理 N` chip；点开右侧 sheet；不显示治理标签 |

### 7.5 全屏 / 归档

- 全屏：dock 隐藏；`治理 N` chip 在底栏；sheet 只读；不铺治理标签。
- 归档：dock 隐藏；回合行内显示治理摘要；展开为只读 sheet；不参与缩略图。
- 回放：治理只读；禁止治理动作；成员详情可看，不可终止/跳转（历史只读）。

### 7.6 机判锚

- `[data-gov-dock]`；折叠态 `[data-gov-field]` 数量 ≤4；`[data-gov-count] / [data-gov-max-depth]`。
- `[data-gov-family="Geass|Homura|GN-004"]`；`[data-gov-member]` 数量 = 治理成员数。
- 展开前后：业务相机 `transform` 不变；业务节点数不变；业务统计不变。
- 主画布 `[data-gov-node]` 数量 = 0（只允许 `[data-gov-anchor]`，≤8）。
- 点击成员：`[data-gov-detail]` 出现；`NAVIGATE_SUBAGENT` 不因默认点击发出。

---

## 8. 可机判验收

> 本节是设计验收清单；`interaction.acceptance.json` 是机器可读版本。所有 anchor 为**提议的 add-only**，实现时再加；未实现前不得声称绿。

### 8.1 证据模型

| 证据源 | 用途 |
|---|---|
| 渲染层 DOM | 相机 transform、按钮/禁用、缩略图层级、治理字段、只读标记 |
| 核 sqlite / `GET /session/{id}/message` | 父会话 user 消息差集、父 turn 连续性 |
| 主进程/Python guard 计数 | `prompt` 调用数、terminate IPC 次数、幂等 |
| 回执 JSON | actor/cause/reason_code/reason_text/confirmed_at/evidence/scope/affected |
| 事件流 | `human.terminate` / `parent.receipt.delivered` / `parent.turn.continued`；无 `user.message` |
| 动作收据 / idle_confirm | 无理由可确证 |

### 8.2 验收矩阵

| ID | 触发 | 断言（机判） | RED 反事实（必须先红） | 证据源 |
|---|---|---|---|---|
| C1 | 点击 live 节点 | 320ms（±80ms）内 `cam.k/tx/ty` 变化；`k` 在 `[0.6,2.4]`；目标 bbox 在 safe 内（±2px）；非聚焦 opacity ≤0.35 | 断言「cam 不变」应失败 | DOM transform |
| C2 | 拖拽 6px 后松开 | `cam.k` 变化 ≤0.01；不出现节点卡 | 断言「cam 变化 >0.05」应失败 | DOM transform |
| C3 | 滚轮后 200ms 内点击 | 只选中，不聚焦；250ms 后点击才聚焦 | 断言「滚轮后立即聚焦」应失败 | DOM |
| C4 | 聚焦后 Esc / 空白 / 适配 | 回退到 `camStack` 栈顶（差 ≤1px）或 fit；栈按层级弹出 | 断言「返回后仍在焦点相机」应失败 | DOM |
| C5 | 聚焦时打开抽屉 | 目标仍在 safe 内；safe.right 收窄；不自动关抽屉 | 断言「目标被抽屉遮住」应失败 | DOM 几何 |
| C6 | `prefers-reduced-motion` | 1 帧内到位；无 transition | 断言「仍有 320ms 动画」应失败 | `matchMedia` + 采样 |
| J1 | 点击节点后的卡片 | `[data-jump-session]` 存在；启用矩阵符合 §3.5 | 断言「root/治理/历史也启用」应失败 | DOM |
| J2 | 点「跳转会话」 | `NAVIGATE_SUBAGENT` 恰 1 次，payload `{childSessionId,ref,navChain}` 精确；`data-nav-path` 末端 = 目标 | 断言「无 navChain / 链首不是根」应失败 | EventEmitter + DOM |
| J3 | 从子会话返回 | 相机/焦点/选择 = `ReturnAnchor`；无第二次 `FOCUS_ANIM` | 断言「返回后是 fit / 重跑动画」应失败 | DOM + 相机采样 |
| J4 | archive / replay 点跳转 | 按钮 `aria-disabled=true`；点击不产生事件 | 断言「历史可跳转」应失败 | DOM + EventEmitter |
| T1 | 打开终止模态 | 默认 scope=subtree；理由未选；确认 disabled | 断言「默认已选无理由/可确认」应失败 | DOM |
| T2 | 选 custom 但空 | 确认仍 disabled；输入后 enabled | 断言「空 custom 可确认」应失败 | DOM |
| T3 | 确认终止（有理由） | 回执字段齐全；`reason_code` = 预设；`reason_text` = 规范短标签；`scope/affected` 正确 | 断言「reason_code=null / 无 confirmed_at」应失败 | 回执 JSON |
| T4 | 确认终止（无理由） | `reason_code=null`、`reason_text=null`、`actor=human`、`cause=human_terminated`、`confirmed_at!=null`、`evidence≥2` | 断言「无理由 = timeout/error」应失败 | 回执 JSON + 事件 |
| T5 | 双击/连点确认 | terminate IPC = 1；回执 = 1；第二次 disabled | 断言「回执=2 / IPC=2」应失败 | IPC 计数 + 回执 |
| T6 | mock `confirmed_at=null` | 节点不显示 terminated；出现「未确证」；不出现「人类终止」 | 断言「无确证也显示已终止」应失败 | DOM + 回执 |
| R1 | 终止后拉父会话 | `role=user` 差集 = 0；无 `user.message` 事件；`parent.interrupted=false` | 断言「父 user +1」应失败 | 核 message + 事件 |
| R2 | A/B 完成 + C 终止 | 三条回执并存；A/B=completed，C=terminated；互不覆盖 | 断言「C 终止把 A/B 也改 terminated」应失败 | 回执 + 节点状态 |
| R3 | 人类终止路径 | 对 `/api/session/*/prompt` 调用计数 = 0（含 F34 兜底不触发） | 断言「prompt 调用 ≥1」应失败 | 主进程/guard 计数 |
| R4 | 父回合已结束 | `parent.turn_state='not_active'`；仍 `parent.interrupted=false`；不假称 continued | 断言「not_active 仍写 continued」应失败 | 回执 |
| A1 | 缩略图 | `[data-thumb] [data-node]` = 0；M0/M1 标签 = 0；无 pan/zoom/hover | 断言「缩略图里有节点/标签」应失败 | DOM |
| A2 | 点缩略图 | 打开 M2；不发 `NAVIGATE_SUBAGENT`；不聚焦主树 | 断言「缩略图点击导航/聚焦」应失败 | DOM + EventEmitter |
| A3 | 历史归档 | `[data-readonly=true]`；终止/跳转禁用；live 事件不改变回放 DOM | 断言「回放可终止/被 live 改动」应失败 | DOM |
| A4 | 切换回合 | 两回合 node id 交集 = 0；selection/focus/camera 清空；旧 overlay 关闭 | 断言「旧节点进新回合」应失败 | DOM + VM |
| G1 | 治理折叠 | `[data-gov-field]` ≤4；业务/治理计数分列 | 断言「折叠显示 6 个字段/合并计数」应失败 | DOM |
| G2 | 展开治理 | 业务相机 transform 不变；业务节点数不变；行数 = 成员数 | 断言「展开后相机变化/业务节点被抽走」应失败 | DOM |
| G3 | 点击治理成员 | 只读详情；默认不发 `NAVIGATE_SUBAGENT`；`定位业务父节点` 聚焦父节点 | 断言「默认跳到治理会话」应失败 | DOM + EventEmitter |
| V1 | 全屏进出 | 退出恢复相机/标签/治理开合/选中；不恢复已关抽屉（已知取舍） | 断言「退出后相机重置」应失败 | DOM |
| V2 | 器械自检 | reload：`timeOrigin` 变化 + `nav_type=reload`；DOM：锚点命中 >0；注入：核侧可检索；进程：PID/端口 owner 一致 | 任一项不成立 ⇒ 本案例「当前不可判定」 | 探针 |

### 8.3 红先证与器械自检（强制）

- **两跑制**：每个新增/修改判据先跑 RED（故意断言错的期望，必须 `AssertionError`），再跑 GREEN（正向断言通过）；两者同时成立才判「判据非恒真」。
- **器械自检**：观测动作必须先证明发生——reload 类看 `timeOrigin/nav_type`；DOM 类看目标锚点命中数 >0；注入类看核侧可检索；进程类看 PID/端口 owner（IPv4/IPv6 双栈去重，禁 `Select -First 1`）。
- **不可判定**：任一项自检不成立 ⇒ 该案例只能判「当前不可判定」，不得报产品红/绿。
- **负载敏感**：相机/动画时序断言标注「负载敏感」；全量并发红、单案绿时先隔离复跑 ≥2 次，不直接判产品红。
- **离轨注入归因**：父会话 `kernel_message_map` 差集要区分 UI 驱动回合与直连核注入；后者无渲染层映射属设计内，需显式归因，不计 product red。
- **并发兜底归因**：若测试窗口内发生独立的 F34 卡死兜底（`suspected_hang`），其 prompt 投递必须单独归因，不计入人类终止 Case；但**人类终止动作自身**的 `prompt` 计数仍须 0。
- **共享面**：本设计不触碰共享核/桥；若后续 MDLT 需重启共享面，按 §4.15 协同，不得单方执行。

---

## 9. 对 V4 的取舍

### 9.1 保留

| V4 细节 | 保留理由 | 本设计的微调 |
|---|---|---|
| 缩略扩补图（钉住卡 + 历史行 mini） | 人类明确「非常好，必须保留」 | 分 M0/M1/M2 三层；加采样/聚合；去标签/交互 |
| 终止弹窗「范围 + 理由 + 无理由」 | 结构对；人类认可 | 预设换成理论三选一；去二次确认；加后果预览 |
| 回执抽屉（三徽标 + 卡片 + 事件流 + 原始 JSON） | 语义清晰，可机判 | 加 `reason_code` / `parent.turn_state`；无理由文案精确化 |
| A/B 完成 + C 终止并存 | 人类第 7 条核心 | 明确不聚合、不互相覆盖；父回合已结束时 `not_active` |
| 按日归档 + 当前钉住 + 只读回放 | 回合性收纳正确 | 加 `turnKey` 隔离、历史禁用跳转、未确证状态 |
| 治理舱（右下 dock + 三族 + 折叠四字段） | 人类第 8 条；审计 G1~G7 | 点击默认只读；加「定位业务父节点」；全屏 chip |
| 暖砂/暖墨、立方体、hover 卡、镜头 fit/zoom/pan | 视觉方向已认可 | 点击聚焦；hover 不导航；镜头加动画 |
| 双主题同布局、无纯白硬框 | 人类第 2/8 条 | 不变 |

### 9.2 改

| V4 / 现状 | 改为 | 理由 |
|---|---|---|
| 点击节点 = 导航（生产 `ClusterTreePanel`/`onNavigate`） | 点击 = 选中 + 聚焦 + 节点卡；跳转是卡内按钮 | 人类第 8 条：先聚焦，再给跳转按钮 |
| 点击节点 = 直接开详情抽屉 | 点击 = 聚焦 + 轻量节点卡；「详情」是卡内次按钮 | 抽屉会遮住镜头目标；轻量卡保持树可见 |
| 内联终止确认条（`ClusterTreeIso.tsx:291-328`） | 模态：范围 + 3 预设 + 自定义 + 无理由 + 后果预览 | 内联条空间不足，无法承载理由与后果；留言输入必须移除 |
| 底栏/详情「聚焦」按钮 | 删除主入口；保留键盘 `F`/面包屑 | 人类明确「不要给聚焦按钮再点」 |
| 终止预设：方向偏离 / 成本超限 / 重复无效 | 方向不对了 / 证据不够 / 我不需要了 + 自定义 + 无理由 | 对齐 §7.3 理论落点；去掉机器可判/重复项 |
| 回执字段只有 `reasonText` | 增加 `reason_code`；无理由 = code+text 双 null | 机器可判；避免用文本猜语义 |
| 终止后「向上级留言」输入（生产 `ClusterTreeIso.tsx:311-320`） | 从终止流程删除；自定义理由只进 `reason_text` | 防止父会话 user 消息注入（I1） |
| 镜头瞬移（V4 `focusCameraOn` 直接赋值） | 320ms 聚焦 / 280ms 回退 / 320ms 适配；可中断；减少动效瞬移 | 人类第 8 条；V3 动效思想 |
| 缩略图直出全部节点 | LOD + 采样 + 聚合 + `+N` | 95 节点时缩略图会糊成一片 |
| 历史行可操作 | 只读；跳转/终止禁用 | 人类第 4/7 条；回合边界 |
| 治理节点可点进详情（V4 可跳） | 默认只读详情；跳会话为次按钮且历史禁用 | 治理不抢业务上下文 |
| 全屏标签/锚点策略 | 保持 V4 精修方向；本设计只保证聚焦不强制常显 | 人类第 7 条另行迭代 |

### 9.3 删

| 删除项 | 原因 |
|---|---|
| 「聚焦」按钮作为主路径 | 人类第 8 条明确反对 |
| 「成本超限」「重复无效尝试」预设 | 不在理论三选一；机器可判/重复 |
| 缩略图内的标签、hover、缩放、拖拽、节点点击 | 会退化成小号主树（I5） |
| 终止流程里的「向上级留言」输入 | 父会话 user message 注入（I1/P0-B） |
| F34 父级兜底 / 根起搏在人类终止路径上的 prompt 注入 | 同上；必须 R2 拆除或改结构化通道 |
| 治理节点进入业务主树画布 | 治理抢占主树（I7） |
| 「SOLVER FIELD」/「求解器 = …」零信息文案 | 人类已多次否决 |
| 终止乐观更新（先变 terminated 再等确证） | 假终止；违反 I2 |
| 历史回放里的终止/跳转/重派按钮 | 历史只读（I6） |

### 9.4 迁移顺序（只给顺序，不在本轮实施）

1. **R1 状态真相**：先保证 `requested != completed`、终态有证据；否则缩略图/回执都在给错状态换皮。
2. **R2 终止语义**：拆 prompt 注入、补 `reason_code/confirmed_at/evidence`、无理由可确证。
3. **R3 回合/治理 VM**：`turnKey` 归属、归档 VM、治理 group VM、截断/未归属可见。
4. **R4 交互/视觉**：点击聚焦、跳转按钮、缩略图 LOD、终止弹窗、回执抽屉、治理只读。
5. **每步双通道**：通道 A（单测/契约/对抗/静态断言）+ 通道 B（MDLT 提示词注入 + 逐环机判）全绿，才进人类活测。

> 不得先改视觉让画面「看起来对」；状态/终止/回合不明时，视觉越漂亮，假闭合越危险。

---

## 10. 未决与人类裁决点

| # | 未决 | 建议 | 需要谁 |
|---|---|---|---|
| Q1 | 历史回放是否允许「只读跳转会话」？ | 本轮按人类要求**禁用**；若后续需要，另立「历史会话可解析」判据 | 人类 |
| Q2 | 治理节点是否允许「在只读会话中查看」？ | 默认只读详情；次按钮仅 live + 可解析；历史禁用 | 人类 |
| Q3 | 父回合已结束时回执的措辞 | `parent.turn_state='not_active'`；不写「父回合继续」；仍写「父线程未被中断」 | 人类/契约 |
| Q4 | 自定义理由上限 | 120 字；超长截断并提示 | 人类 |
| Q5 | 终止是否允许「撤销」 | **不允许**（离散边界不可逆）；误终止通过新回合/重派处理 | 理论 + 人类 |
| Q6 | 全屏下聚焦是否自动收起底栏 | 不自动；安全区扣除底栏；用户可手动收起 | 人类 |

---

## 11. 交接摘要（与最终消息一致）

**必须保留的 3 个细节**

1. **缩略扩补图**：回合的结构指纹，只读、三层 LOD、采样聚合、无标签/无交互；它是索引，不是小号主树。
2. **终止弹窗**：范围 + 3 个理论预设 + 自定义 + 无理由；后果预览代替二次确认；回执术语精确、无理由可确证。
3. **父线程回执**：只走 `tool_result`；A/B 完成 + C 终止并存；`user_messages_added=0`、`parent_interrupted=false`；无理由 = code/text 双 null + confirmed_at + evidence。

**最危险的 2 个交互冲突**

1. **终止回执 vs 现有父级 prompt 注入**（树内留言 / F34 兜底 / 根起搏）：任何一条 `prompt` 调用都会让 `user_messages_added=0` 变成假绿，并语义打断父回合。必须硬禁 + 机判 `prompt` 调用数 = 0。
2. **自动聚焦 vs 跳转会话/拖拽/多选**：按钮冒泡、拖拽捕获、面板卸载都会导致「又聚焦一次 / 丢相机 / 返回后重置」。必须 `stopPropagation` + 手势抑制 + `ReturnAnchor` + 返回不重跑动画。

> 次危险（登记，不占两席）：缩略图退化成小号主树 / 跨回合泄漏——用 I5 + I10 + `[data-thumb] [data-node]=0` + `turnKey` 交集 = 0 兜住。

---

## 12. 参考锚点（只读）

- 人类反馈：`.trae/documents/20261022_模块0_f27集群树视觉交互重构.md` §七。
- 样张：`test_reports/f27/redesign/v4-merged/`、`v2-garden/`、`v3-orbit/`。
- 同目录并行设计：`geometry.md`（几何/材质/状态语法）、`motion-labels.md`（动效/标签/镜头）、`motion-labels.params.json`、`geometry-spec.json`（§0.5 已登记镜头参数冲突与取舍）。
- 审计：`test_reports/f27/redesign/audit/semantics.md`（§2.3 可见边界、§3.3 回执字段、§7.1 回合 VM、§7.3 回执契约）、`state_projection.md`、`test_coverage.md`、`merged_plan.md`。
- 生产只读：`useClusterTreeActions.ts`（终止/留言薄封装）、`ClusterTreeIso.tsx`（终止确认条 + `onNavigate`）、`EurekaAgentService.ts:5035-5087`（父会话 prompt 留言）、`f34_eureka_guard.py:709-730,732-827`（父级兜底）、`ClusterTreeTrigger.tsx:198,245-263`（面板挂载/导航链）、`AgentChat.tsx:735-775`（NAVIGATE_SUBAGENT 消费）。
- 理论：`06_eukaryon.tex`（EC-1/EC-7/SC-1、价值闭合、三段交接、硬/软回滚）、`10_discrete.tex`（离散检查点/断面）、`04_conditions.tex`（H3 决策制动、三值状态、未闭合标记）。
