# f27 R5 · UX-gap 分析（组级交付）

> 角色：f27 R5 UX-gap **组级语义层**（只读研究，不落产品代码）。
> 日期：2026-10-24　｜　工作目录：`D:/eureka_agent`
> 约束遵守：未改产品代码 / `public/` / `.anchors/` / `.trae/specs/` / `current-note.md`；未启动或停止 dev/核/桥；未弹出可见窗口；单次动作 ≤5 min。
> 现状环境（仅连接，未重启）：dev vite **5173** / CDP **9333** / api **23333**；kernel **4096**；bridge **8770**。
> 写面（仅本目录）：`ANALYSIS.md`、`measure.json`、`leaf_blackbox.md`、`leaf_sample.md`、`shots/*.png`。

**组内叶任务 ID（`task` 工具返回，主线程捕获）：**

| 叶 | 职责 | `task_id` | 产物 |
|---|---|---|---|
| L-BLACKBOX | 黑盒交互模式提取 + 集群树适配 | `ses_e92ab3e68ffe82doPgUeojk1v3` | `leaf_blackbox.md` |
| L-SAMPLE | 样张精确行为 / 生产实测 / 几何 / 假设检验 | `ses_e92ab0df1ffe8kRrHYD05YAMGE` | `leaf_sample.md`、`measure.json`、`shots/` |

> **范围声明（回应人类第 13 条）**：本文只做**事实、差异、方案**，不做人性化/信息密度评价——那属另一独立线程；本文出现"反人类/零意义"等词均为**转述人类原话**，不是本文判断。

---

## 1. 结论摘要

| 判定 | 数量 | 条目 |
|---|---|---|
| **P0 硬缺陷** | **1**（含 3 个机制） | #11 真实鼠标点击全失效 + 立方体 hover 无卡 + 隐形容器抢命中 |
| **数据/契约阻塞** | 1 | #6 回合跳转 / #7 M1·M2 —— `archiveHistory` 生产从未传入（实测 history=0） |
| **P1 质量缺陷** | 9 | #1 #2 #3 #4（均匀性）#5（人类裁决覆盖样张）#6（UI 部分）#7（M0）#8 #9 |
| **与样张无差异** | 2 | #5（文本本就存在于样张）、#10（门控逐行同源） |
| **当前不可判定** | 1 | #10 运行态粒子（本次会话 0 running，未改会话） |

**一句话结论**：唯一"功能真的坏了"的是 **#11 点击**（`setPointerCapture` 把 pointerup/click 改派给 Stage，节点 `onClick` 永不触发；键盘 Enter 正常，证明 handler 链本身完好）。#1/#3/#6/#7/#8/#9 是**交互模型/实现与样张不一致**；#4 与样张**求解器完全同源**，不均匀来自拓扑而非公式；#5/#10 与样张无差异（#5 需人类授权背离冻结样张）。

**三条与人类投诉相冲突的证据**（详见 §B.3）：
1. #4「求解器是否有差异」→ **否**。同视口同节点数下 1600×980 逐项相等（k=1.70 / slot=84.86 / 轮廓=81.91 / 缝=2.95），962×601 仅差 2.9%（样张多扣 12px 安全边距）。
2. #5「集群树 · V10.3」→ **样张原文就有**（`index.html:579-582`），生产 1:1 复刻且仅一处；不是生产自造。
3. #10「背景动效没看到」→ **门控与样张逐行同源**，实测会话 0 running ⇒ 两边都是 0 粒子；运行态截图 `fix_shots/after_chrome_962x601.png` 可见淡背景微立方。

---

## §A 黑盒（blackbox）交互模式与适配建议

> 证据源：`modules/模块10_黑盒真相感知/src/ui/*`、`cherry-studio-v1.9/src/renderer/src/pages/agents/blackboxHost.ts`（全文静态，带行号；未起实例）。完整 24 条机制清单见 `leaf_blackbox.md §2`。

### A.1 精确交互模式

| 维度 | 黑盒事实 | 锚点 |
|---|---|---|
| 形态 | **自由浮窗**（fixed + 顶栏拖拽 + 视口钳制），720×480；**非 Modal / 非 Drawer / 非默认全屏** | `BlackboxPanel.tsx:5-8`、`panelLayout.ts:16-18` |
| 打开 | 常驻 44px 生命链 → `setOpen(true)`；**打开 ≠ toggle** | `BlackboxChain.tsx:47-48,156`、`blackboxHost.ts:287` |
| 关闭 | 仅两条：顶栏 `✕` / `Esc`；**"点面板外关闭"已被人类指令移除** | `BlackboxPanel.tsx:222-232,332-334` |
| 关闭语义 | 关闭 = 卸载视图 + **复位全屏态**；数据模型不销毁；浮窗位置跨开合记忆（仅内存） | `blackboxHost.ts:113,297-308,315-316` |
| 全屏 | 与 resize 是两件事，只有一个开关 `FULL ⇄ POP`，**标签随态翻转**；全屏禁用拖拽；关闭复位 | `BlackboxPanel.tsx:250-252,257,329-331` |
| 层级 | 面板 `zIndex 1200`，tooltip `1000`，**无 backdrop / 无压暗 / 无指针屏障** | `BlackboxPanel.tsx:239,250-252`；`BlackboxChain.tsx:185` |
| 尺寸 | **无 resize**（固定 720×480，无手柄/无 min-max/无持久化） | `panelLayout.ts:14-43` |
| 信息密度 | 顶栏只放真值读数（品牌、uptime、采于、待裁决 N），**无版本号/无副标题**；去冗余是显式纪律（同义前缀在呈现层剥除） | `BlackboxPanel.tsx:139-149,312-334` |
| hover | 链 hover → **单次取数 + 就地 tooltip**；行级 `title`；`cursor:pointer` 承诺 | `BlackboxChain.tsx:104-110,119,171-187`；`BlackboxPanel.tsx:420-425` |
| 归档/tab | **不存在**（无 tab、无分段、无历史列表）；唯一内容级模式 = FULL⇄POP 同一表面 | `BlackboxPanel.tsx:329-331` |
| 键盘 | 仅 `Esc=关`；**无 Tab 陷阱 / 无 focus 归还 / 触发链键盘不可达**（不要照抄） | `BlackboxPanel.tsx` 全文；`BlackboxChain.tsx:151-156` |
| 打开后不丢事实 | 关闭后由 **44px 零文字链**承担"是否连着"的摘要 | `chainGeometry.ts:13-19`、`BlackboxChain.tsx:4-9` |

### A.2 可迁移 / 不可迁移

**可直接迁移（8 条）**：① 开合分离（开只开、关只关）；② 单一承载面（不在浮层上再叠可收纳浮层）；③ 关闭复位全屏 + 位置记忆；④ 全屏按钮**文案随态翻转**；⑤ 关闭后保留极简真实摘要（不删空画布）；⑥ hover 有明确可见产物（tooltip/光标承诺）；⑦ 一处一事实（呈现层剥冗余，不动数据面）；⑧ 面板崩溃隔离（Guard 墓碑，不连坐入口）。

**不可直接迁移（6 条）**：① 固定 720×480 无 resize（集群树是空间画布，会杀死可用性）；② 贴底无滚动事件流；③ 无焦点管理（集群树有按钮/卡片/归档行，必须做 focus 归还）；④ 零装饰动画（黑盒是观测域，"动=真相"；集群树是空间视图，人明确要氛围动效）——但可迁移其内核"**动必须有真实驱动**"；⑤ `<span onClick>` 触发链（生产入口已是真 `<button aria-expanded>`，保持生产更优）；⑥ 单层 Esc（集群树已有多层语义栈）。

**黑盒无证据的项（不得假装有）**：归档 UI / 回合概念与跳转 / 多级 Esc / resize 与尺寸持久化 / Tab 陷阱 / 画布手势 / 运行期观感。

### A.3 集群树行为规格（建议）

> 原则：**借机制不借形态**。

| # | 交互 | 建议规格 | 理由锚点 |
|---|---|---|---|
| R1 | 归档入口 | 顶栏分段 `当前 \| 归档`，**同区域换内容**；点"当前"即回，`Esc` 亦回；**不再"再点归档才收"** | 黑盒单承载面 `BlackboxPanel.tsx:329-331`；生产双层结构 `ClusterTreePanel.tsx:146-165,278-291` |
| R2 | 归档/治理入口归一 | 全部并入顶栏分段；删除画布内绝对定位 chip 条与"CSS 隐藏其中一个"的绕行 | `ClusterTreeHud.tsx:237-243,284-291` |
| R3 | 打开模型 | 默认 **760px 浮窗**，删除"打开即全屏" | `ClusterTreeTrigger.tsx:374-379` vs `BlackboxPanel.tsx:5-8` |
| R4 | 全屏 | 单按钮，可见文案 `全屏 ⇄ 退出全屏`；全屏禁用窗口拖拽；**关闭面板复位全屏**；`Esc` 无条件先退全屏 | `BlackboxPanel.tsx:257,329-331`；`blackboxHost.ts:305-308` |
| R5 | 关闭 | 顶栏 `✕` + `Esc`；不引入"点外关闭"；关闭后 focus 归还入口按钮（黑盒缺此能力，生产补上） | `BlackboxPanel.tsx:222-232` |
| R6 | 收起/展开 | **删除**；关闭面板即"收起"，入口按钮保留运行摘要（呼吸点 + 运行计数） | 黑盒 44px 链 `chainGeometry.ts:13-19` |
| R7 | 回合跳转 | 归档历史行**整行可点 = 跳到该回合**；不另设控件 | 黑盒无证据；用生产既有行 `ClusterTreeArchive.tsx:275-285` |
| R8 | 标题 | 用户面删除版本号（见 §E-1） | 黑盒顶栏无版本号 `BlackboxPanel.tsx:312-324` |
| R9 | 计数器 | 一个总数只留一处（建议顶栏 ribbon `规模`），底部不再复述 | 去冗余纪律 `BlackboxPanel.tsx:139-149` |
| R10 | hover | 节点 hover 必须出卡（立方体也可触发）+ `cursor:pointer` + 轮廓高亮 | `BlackboxChain.tsx:119,171-187` |
| R11 | 层级 | 统一 z 阶梯：链 1000 < blackbox 1200 < 集群树浮层 1250 < 全屏 2000（现状 1200<1250，两面板同开时黑盒被压） | `ClusterTreeTrigger.tsx:527,577` |
| R12 | 崩溃隔离 | 集群树面板包一层 Guard，面板崩立墓碑可重挂 | `blackboxHost.ts:291-292,326-333` |

---

## §B 样张精确行为 vs 生产实际

> 样张 = `test_reports/f27/redesign/v10.3-frozen/index.html`（冻结只读）；生产 = `cherry-studio-v1.9/src/renderer/src/pages/agents/components/*`；"实测"= CDP 9333 真实指针输入（962×601 基线，19 节点 = 根 + 18 子代理）。

### B.1 逐项：样张行为（带行号）

| # | 样张行为 | 锚点 |
|---|---|---|
| 1 | `归档` 是**场景标签**（`data-scene-btn`），点击 `setScene('archive')` → 整页 `#archiveView`（`position:fixed;top:64;bottom:72`），**无 popup / 无 backdrop**；自带"回到当前回合"出口 | `index.html:584-590,615,210,2120,2185,2079-2088` |
| 2 | 只有 `非集群`/`大宽度` 两个**演示夹具**按钮（无"集群"按钮），属 dev-only | `index.html:587-588` |
| 3 | 全屏**显式进入**，文案 `全屏 ⇄ 退出全屏`；`Esc` / `fullscreenchange` / 点按钮退出；进出保存并恢复相机与选中；全屏不隐藏 chrome（仅收起治理 dock）；归档/非集群场景拒绝全屏 | `index.html:2028,2805,2825-2832,3097,3081-3083,328-329,2796-2803` |
| 5 | 左上角 `Eukaryon` + `集群树 · V10.3 收敛`（**唯一一处**，≤900px 隐藏副标题） | `index.html:579-582,474-475` |
| 6 | **无"收起/展开"**（全文 grep = 0）；右下角是相机仪表 `缩放 100% · 未选中` + `−/+/适配`；回合导航在归档（pinned 当前回合 + 历史行 + 只读回放） | `index.html:672-677,2120,2134-2158,2205-2208` |
| 7 | 缩略图 `renderThumb`：M0 `196×66` / M1 `240×104` / M2 `560×280`；DFS 叶序 + 父=子均值 + `y=-depth`；**每父子一条 `<line>`** + 圆点 + 基线 + 分支字母；M0/M1 点击开 M2 | `index.html:2238-2304,2223-2237,2269-2302` |
| 8 | 总数唯一来源 = 6 个筛选桶之和（**不另印 total**）；`并行分支`/`规模` 在 ribbon 与 footer 各 1 次（样张自身重复 2 处）；**无 `总节点`/`求解器`/`总计`** | `index.html:597-603,1978-1981,661-677,1997-1998` |
| 9 | `resetAll` = 完整演示复位：重建节点、清回执/终止/筛选/全屏、关 overlay、`setScene('current')` → 重算布局 + `fitCamera`，toast "已重置样张" | `index.html:3120-3134` |
| 10 | `#bgFx` 仅 `body[data-bg=live]` 可见；`live = !reduced && scene 非 idle/archive/replay && 有 running`；live 时 3 条线 + 20 微立方；reduced-motion 直接 `display:none` | `index.html:526-528,1393-1443,568-570` |
| 11 | 命中体 = `<g class="node">` 的**已绘制面**（无 2.2L 透明框）；pointerdown 记节点 + `setPointerCapture`，**pointerup 手动回调**（不依赖 click）；点击 = 压相机栈 → 320ms 聚焦 → 开卡；**节点 hover 220ms 出卡**；标签亦可点 | `index.html:104,1566,2891-2928,2487-2515,2465-2475,903-906` |

### B.2 差异表（人类 13 条 → 判定）

| # | 样张期望 | 生产实际（file:line / 实测） | 判定 |
|---|---|---|---|
| 1 | 场景标签、整页切换、自带返回 | 顶栏 tab **代理点击一个 `display:none` 的 toggle**（实测 0×0）；打开的是画布上的 `bottom:80` 内联层（实测 746.7×240 @ y=248.5），无内部关闭；tab `aria-selected` 仍 false（实测） | **P1**（交互模型；人类阻塞级） |
| 2 | 演示按钮 dev-only | 同两按钮**随包发布**，仅 `disabled` + 样张 title | **P1**（应删，不应 ship） |
| 3 | 显式进入、文案翻转、退出恢复相机 | 打开**自动全屏**（`ClusterTreeTrigger.tsx:374-379`）；可见文案恒为 `全屏`（仅 title 变，`ClusterTreeHud.tsx:308-318`）；退出重新 fit、不恢复相机 | **P1** |
| 4 | 同视口同节点数几何一致 | 公式逐项一致；不均匀来自拓扑（1/1.5/2 槽），非求解器 | **P1（均匀性）/ 求解器 no-diff** |
| 5 | `集群树 · V10.3 收敛`（样张也有） | 完全相同、唯一一处（实测 topbar 文本）；`PanelTitle` 已删 | **no-diff**（但人类要求移除 → §E-1） |
| 6 | 无收起/展开；回合导航在归档 | `收起/展开` 卸载整个画布（实测 stage 消失，只剩顶/底栏）；无任何替代承载；回合跳转无入口 | **P1 + 数据/契约阻塞**（见 #7/M1M2） |
| 7 | M0/M1 = 拓扑缩略（边+点+基线+分支字母） | `ArchiveThumb` 是**均匀网格菱形**：`cols=ceil(sqrt(n*2.2))`，**0 条边、0 文本**；单一 `240×104` viewBox 塞进 `196×66`（letterbox）；M1/M2 生产**不可达**（`archiveHistory` 从未传入，实测 history=0） | **P1（M0）+ 数据/契约阻塞（M1/M2）** |
| 8 | 总数只隐含在桶和里；无总节点/求解器/总计 | `18` 出现在：ribbon 规模、`总计 18`、`总节点 18`、`求解器…18 子代理`、footer `18 委派` + 6 桶 = **≥5 处**（实测） | **P1**（冗余） |
| 9 | 重置 = 完整复位（含相机） | 按钮 `disabled`，title 明说"生产不重置真实会话"；真实点击无反应（实测） | **P1**（死控件） |
| 10 | running 才动，idle 静止 | 门控同源；实测 `bg=idle / particles=0 / 未挂载`（0 running）；运行态截图可见 | **no-diff / 运行态不可判定** |
| 11 | 节点 hover 出卡；点击聚焦后开卡 | **真实鼠标点击全失效**：`pointerdown=polygon[node]` → `pointerup=click=DIV[stage]`，`[data-cluster-card]=0`，k 不变；键盘 Enter 正常（k 1.05→1.38）。立方体 hover 无卡，仅**标签** hover 出卡 | **P0** |

### B.3 与人类投诉冲突的证据（必须如实上报）

| # | 人类说法 | 实测/代码事实 | 结论 |
|---|---|---|---|
| 4 | "间距和均匀性与样张巨大差距；考虑求解器是否有差异" | 1600×980/19 节点：生产 k=1.70、slot=84.86、轮廓=81.91、缝=2.95；样张公式对同拓扑 = **完全相同**。962×601：生产 1.05/52.3/50.6/1.70 vs 样张 1.020/50.92/49.15/1.78（**+2.9%**，因样张先扣 12px 边距）。7 节点：72.39 vs 72.38 | **求解器无差异**；均匀性是拓扑问题 |
| 5 | "左上角'集群树 · V10.3'画蛇添足" | 样张原文 `index.html:579-582` 就是 `集群树 · V10.3 收敛`；生产仅一处（R5-VIS-04 只查纯文本 `集群树`，故未覆盖副标题） | **不是生产自造**；移除 = 主动背离冻结样张（需人类裁决） |
| 10 | "背景动效没看到" | 码与样张逐行同源（`ClusterTreeCanvas.tsx:783-791,828`）；实测会话 19 节点全 completed/unknown，`running=0` ⇒ 两边都不动 | **不是没做，是没触发**；运行态不可判定 |
| 8 | "一个信息只留一处" | 样张自身也把 `并行分支`/`规模` 印了 2 处；但生产把总数印到 **5+ 处**（总计/总节点/求解器/委派/ribbon） | 投诉**部分成立**：样张非零冗余，生产显著更差 |
| 11 | "悬停也根本没有" | 立方体 hover 确实无卡；但**标签 hover 有卡**（实测徽标字段齐全） | 投诉**方向成立**、字面不完全（不是"全无"，是"节点上无"） |
| 2 | "样张方便按钮，与生产无关" | `非集群`/`大宽度` 在样张是场景夹具，生产已 `disabled` 但仍渲染 | 投诉**成立**（应删而非禁用） |

### B.4 关键发现：现有测试**反向锁住了缺陷**（假绿来源）

| 测试 | 现在锁住的行为 | 与投诉的关系 |
|---|---|---|
| `R0RedF2ClickV103.r0red.test.tsx:120-142` | 用 `fireEvent.click(node)`（**合成 click，绕过 pointer capture**）断言"点节点开卡"并绿 | 掩盖 #11 P0；这正是"假绿"，真实鼠标路径从未被测 |
| `R4LabelMotion.r4.test.tsx:233-259` | 先 `mouseEnter` 节点，再**必须 mouseEnter 标签**才等 `[data-hover-card]` | 把 #11"卡只能从标签出"写成了规范 |
| `R4ArchiveGovernance.r4.test.tsx:197-230` | 断言缩略图**只允许 `polygon`/`path`**——直接**禁止** `<line>` 边 | 把 #7"无拓扑"反向锁死 |
| `R4Hud.r4.test.tsx:236-255` | 断言 `[data-cluster-footer-total]` 必须存在、`[data-cluster-iso-dismiss]` 必须保留 | 把 #8 冗余、#6 零意义控件写成契约 |
| `R5VisualFidelity.r5.test.tsx:208-238` | 只查"纯文本 `集群树` 重复数 = 0"，不查副标题/版本号 | #5 逃过机判 |
| `R4Hud.r4.test.tsx:248`（`初始全屏态 = false`） | 单测不挂载 `ClusterTreeTrigger` 的自动全屏 effect | #3 自动全屏逃过机判 |

> 结论：修复不能只改产品代码，**必须同步改写上述反向锁测试**，否则"改好即变红"。

---

## §C 几何测量（item 4）

### C.1 方法 + 器械自检

- 生产：CDP 9333 `Runtime.evaluate` 读 DOM rect + `Input.dispatchMouseEvent` 真实指针；1600×980 经 `Emulation.setDeviceMetricsOverride`（测后已清除）；dpr 1.5（962）/ 1.0（1600）。
- 样张：冻结文件常量/公式推算（本叶**未** headless 重渲；作者 `evidence/preflight.json` 为既有 headless 证据）。
- 自检（全部通过才报数）：面板命中 1、`[data-cluster-node]` 19、`[data-label]` 7、立方体中心 `elementFromPoint` 19/19 命中**本节点已绘制面**（非 overlay）、stage/顶栏/底栏各 1。
- 原始数值：`measure.json`（含每个节点坐标与相邻间距序列）。

### C.2 同视口同节点数对照

| 指标 | 样张 954×597 / 7 | 生产 954×597 / 7 | 样张 962×601 / 19 | 生产 962×601 / 19 | 样张 1600×980 / 19 | 生产 1600×980 / 19 |
|---|---|---|---|---|---|---|
| k | 1.45（clamp） | **1.45** | 1.0201 | **1.05** | 1.70（clamp） | **1.70** |
| slot | 72.38 | **72.39** | 50.92 | **52.3** | 84.86 | **84.86** |
| 轮廓宽（depth1） | 69.87 | **69.86** | 49.15 | **50.6** | 81.92 | **81.91** |
| 可见缝 | 2.51 | **2.53** | 1.77 | **1.70** | 2.95 | **2.95** |
| depth1 间距序列 | 均分 | 均分 | 1/1.5/2 槽 | **52.3/78.5/104.7** | 1/1.5/2 槽 | **84.86/127.29/169.72** |
| depth1 stdev / min-max | — | — | — | **22.1 / 0.50** | — | **33.18 / 0.50** |
| depth2 间距 | — | — | 1 槽 | **52.3（stdev 0）** | 1 槽 | **84.86（stdev 0）** |
| 命中框 vs 槽距 | 轮廓=命中框 | 83.55 / 69.86 | — | **64.2 vs 52.3（重叠 11.9px）** | — | **104.04 vs 84.86（重叠 19.1px）** |

compact（面板 758.7 / 窗口 962，非全屏）：生产 k=0.83 / slot=41.34 / 轮廓 39.9 / 缝 1.44；样张 760 规则推算 k=0.947 / slot=40.0 / 轮廓 38.6 / 缝 1.4 ⇒ 差 ≤3.5%（生产按窗口宽取 baseL=26，样张按面板宽取 22，被 k 抵消）。

### C.3 H1（间距/求解器）：同一求解器，不是差异来源 —— **成立**

- 常量与公式逐项同源：`clusterIsoGeometry.ts:17-56,130-202` ↔ `index.html:1151-1177,1189-1199`；fit `ClusterTreeCanvas.tsx:353-375` ↔ `index.html:1257-1272`（`.88 / pad 36|28|48 / maxK 1.70|1.55|1.45 / clamp .6`）。
- 唯一实现差异：样张 safe rect 先扣 12px（`index.html:1212-1216`），生产直接用 `stage.clientWidth/Height` ⇒ 宽度受限时 k 大 ≤3%；1600 与 7 节点两例都 clamp 到同一上限，逐项相等。
- **不均匀根因 = 拓扑 + `parent = mean(children)`**：生产 depth1 有 12 个兄弟，其中 3 个各带 2 个 depth2 子节点，父坐标落到半槽位 ⇒ 间距呈 1/1.5/2 槽；样张 current 的 depth1 只有 3 个分支根，天生 3.5/4 槽，看不到混排。**用样张公式套生产拓扑可逐像素复现实测坐标**。
- 结论：改常量无法解决；要"绝对均匀"必须改槽位分配（属产品取舍，见 §E-3）。

### C.4 H2（点击/悬停）：P0 成立，根因 = pointer capture 重定向

**观测链（真实指针）**：
```
pointerdown → polygon.iso-right  (node …4ytwnr)
pointerup   → DIV[stage]
click       → DIV[stage]
[data-cluster-card]=0 ; selected=[] ; camera k=1.05（未聚焦）
同节点 focus()+Enter → card=1 ; camera k=1.05→1.38（handler 链完好）
```

**机制**：`Stage.handlePointerDown` 调 `event.currentTarget.setPointerCapture(event.pointerId)`（`ClusterTreeCanvas.tsx:663-678`）→ 后续 pointerup/click 被改派给 Stage；`click` 的 target = down/up 的最近公共祖先 = Stage；`handleStageClick`（`:712-724`）判为空白点击；节点 `onClick={handleActivate}`（`:224`）永不触发。
样张同样 `setPointerCapture`（`index.html:2896`），但它在 pointerdown 记下节点、**在 pointerup 手动回调** `handleNodeClick`（`index.html:2891-2928`），所以点击有效——**这是生产与样张唯一的行为级分叉**。

**非主因但加剧"点不准"**：
1. 透明终止按钮：`opacity:0` 但 `pointer-events:auto`（`LabelLayer.tsx:611-615,618-649`），14.5×15.7 @ 节点 +(10,−30)，`elementFromPoint` 在其中心返回 `BUTTON`（覆盖立方体右上）；且点击同样被 capture 吃掉。
2. 邻居命中框重叠：`CubeSvg` 框 = `2.2*worldL`（`CubeNode.tsx:197-198`）> 槽距 `1.92*baseL`；962 下 64.2 vs 52.3 ⇒ 重叠 11.9px；两立方体中心连线中点 `elementFromPoint` 返回**后一个兄弟的空 svg 框**（视觉缝隙归属邻居）。
3. `NodeWrap` 本身 `width:0;height:0`（`ClusterTreeCanvas.tsx:1174-1183`），命中完全依赖子 svg。

**hover**：立方体 hover 只改 `hoverId`（`ClusterTreeCanvas.tsx:226-227,597-610`）→ 只让标签出现；卡只由 **Label 的 `onMouseEnter`** 220ms 后打开（`LabelLayer.tsx:509-517,562-569`）。样张是**节点 hover 220ms 直接出卡**（`index.html:2465-2475`）。

### C.5 H3（缩略图）：不是"k 被 clamp"，是**从未实现拓扑** —— **成立**

- 生产 `ArchiveThumb`（`ClusterTreeArchive.tsx:125-170`）：`cols=ceil(sqrt(count*2.2))` cap 8、row-major 均匀网格、只画 polygon 菱形、**无父子边/无 depth 轴/无布局求解器**、三档共用 `viewBox="0 0 240 104"`。
- 实测 M0：19 `<polygon>` / **0 `<line>`** / 0 `<text>` / 1 baseline path；CSS 196×66 ⇒ 等比 letterbox（scale 0.635，左右各空 ~22px）。
- 样张 `renderThumb`：`layoutMini`（DFS 叶序/父均值/`y=-depth`）+ 每父子一条 `<line>` + 圆点 + 基线 + 分支字母，M0 viewBox = CSS = 196×66。
- M1/M2 生产不可达：`ClusterTreeTrigger.tsx:467-476` 从未传 `archiveHistory`（实测 history=0）；同一 `ArchiveThumb` 代码路径，缺陷同源。

---

## §D 实现计划

> 约束：纯渲染层（cherry renderer），**无契约/schema 变更、无数据迁移、不触 `public/`**。批次顺序 = P0 先行、独立可回滚。

### D.0 批次与顺序

| 批 | 内容 | 依赖 | 回滚单位 |
|---|---|---|---|
| **UX-A** | P0 点击 / hover / 命中框（#11） | 无 | `ClusterTreeCanvas.tsx` + `LabelLayer.tsx` + `CubeNode.tsx` |
| **UX-B** | 交互模型：#1 归档场景、#3 全屏、#5 标题、#6 删除收起、#8 计数、#9 重置、#2 删演示按钮 | 无（与 A 可并行，但建议 A 先合） | `ClusterTreeIso/Panel/Hud/Trigger.tsx` |
| **UX-C** | #7 缩略图重写 | #6 场景切换（同区承载） | `ClusterTreeArchive.tsx` |
| **UX-D** | #6 回合跳转真接（需要 `archiveHistory` 从 Host 传入） | **数据/契约阻塞** | `ClusterTreeTrigger.tsx` + Host 装配 |
| **UX-E** | #4 均匀性（人类裁决后） | §E-3 | `clusterIsoGeometry.ts` |

### D.1 UX-A：P0 点击 / hover / 命中框

**A1. 点击（`ClusterTreeCanvas.tsx`）**
- `panRef` 增 `nodeId: string | null`。
- `handlePointerDown`（:663-678）：在 `setPointerCapture` **之前**记录
  `const el = event.target as Element | null; panRef.current.nodeId = el?.closest?.('[data-cluster-node]')?.getAttribute('data-cluster-node') ?? null`
  （保留 capture，拖拽平移仍需要）。
- `handlePointerUp`（:695-705）：`releasePointerCapture` 后，**若 `!pan.moved && pan.nodeId`** → 解析 `vm.nodes[id]` 与 `points.get(id)` → 调 `handleSelect(node, point)`（已有，:628-660）。
- `handleSelect` 的 250ms 拖拽后抑制（:631）改为**不按时间窗**：调用点已用 `!pan.moved` 精确判定；`handleStageClick`（:716）的 250ms 窗口保留给空白点击。
- 节点 `onClick`（:224）保留（键盘/合成路径兼容），但**不再作为唯一路径**。

**A2. hover 出卡（`LabelLayer.tsx`）**
- 卡片触发从"标签 onMouseEnter"改为**跟随 `effectiveHoverId`**：新增 effect（220ms 迟滞沿用 `openHoverCard`）
  `useEffect(() => { if (effectiveHoverId) openHoverCard(effectiveHoverId); else if (!holdId) closeHoverCard(); return clearHoverTimer }, [effectiveHoverId, holdId])`
  删除/保留标签 `onMouseEnter` 里的 `openHoverCard`（保留 `setHoldId` 以免 pointer 从标签外移时闪断）。
- 卡片定位回退：`cardLabel ?? points[cardId]`（当该节点无标签时仍能出卡，样张语义）。

**A3. 命中框（`CubeNode.tsx` / `LabelLayer.tsx`）**
- `CubeSvg` 命中框从 `2.2*worldL` 收到**可见轮廓**（`1.732*worldL`）或仅让已绘制 polygon 接收指针（样张做法）。
- `ActionButton`（:618-649）默认 `pointer-events:none`，仅在 `[data-cluster-node]:hover` / `:focus-within` / `@media (hover:none)` 时 `pointer-events:auto`。

**A4. 测试锚（先红后绿）**
| 测试 | 动作 |
|---|---|
| `R0RedF2ClickV103.r0red.test.tsx:120-142` | 保留合成 click；**新增**真实指针序列用例：`pointerDown(node)` → `pointerUp(stage)` → 断言 `[data-panel="input"]` 出现 + `data-focused=true`（当前必红） |
| `R4LabelMotion.r4.test.tsx:233-259` | 删除"必须 mouseEnter 标签"步骤；改为**仅 mouseEnter 节点** → 600ms 内出 `[data-hover-card]`（当前必红） |
| 新增命中测试 | `elementFromPoint` 立方体中心 = 本节点面；缝隙中点 ≠ 邻居不可见框；终止按钮未 hover 时 `elementFromPoint` ≠ BUTTON |

### D.2 UX-B：交互模型

**B1. 归档改场景（#1，`ClusterTreeIso.tsx` / `ClusterTreeHud.tsx` / `ClusterTreePanel.tsx`）**
- `ClusterTreeIso` 增 `scene: 'current' | 'archive'` state；`ClusterTreeTopBar` 的 `data-scene-btn="archive"` **直接** `onSceneChange('archive')`（删除 `clickPanelToggle('[data-cluster-archive-toggle]')` 代理，`Hud:284-291`）；`current` 同理。
- 归档态：在顶栏与底栏之间渲染 `ClusterTreeArchiveView`（占满 stage 区，`position:absolute; inset:64px 0 72px`），**不渲染 Canvas**；`Esc` 回 current（放在 Canvas 之外的 keydown，或 Iso 层）。
- 删除 `ClusterTreePanel.tsx:146-165`（ArchiveBar + ArchiveToggle + ArchiveInline）与 `:249-291` 对应样式；删除 `Hud:237-243` 的强制隐藏规则。
- `ClusterTreeIso.tsx:135-145` 的 `ArchiveRegion`（integrated 分支）在生产**恒不渲染**（`archive` prop 从未由 Host 传入）；统一到 scene 后建议删除，避免"双承载面"复活。
- 保留 `archive` VM prop 传递；空历史 = 诚实空态（已有）。

**B2. 全屏（#3）**
- 删 `ClusterTreeTrigger.tsx:374-379` 的 `setClusterFs(true)` effect（默认浮窗 760）。
- `Hud:310-318` 可见文本随态：`{fs ? '退出全屏' : '全屏'}`。
- `Esc` 分层：`ClusterTreeCanvas.tsx:574-594` 中把"退全屏"从"无选中/无相机栈"的前置里解出（全屏为最外层语义，先退全屏；再次 Esc 才关面板）。
- 退出全屏恢复进入前相机：在 `fs` 变化处保存 `cameraRef` + `selectedId`，退出时还原（替代 :353-379 的重新 fit）。

**B3. 标题（#5）**：按 §E-1 裁决执行；最小改动 = 删 `Hud:278` 的 `<BrandSub>`（版本号）。

**B4. 删除收起（#6 UI）**：删 `Hud:547-549` 与 fallback 行 `Hud:584`；删 `ClusterTreeIso.tsx:120,161-163,182-184,201-214,215-221` 的 `dismissed` 状态/按钮/条件渲染。

**B5. 计数去重（#8）**：保留 ribbon `规模`（`Hud:349` / `Hud:524-525` 的 `深 d · 宽 w · N 委派`）为**唯一总数**；删除 `Hud:444-447`（可见 `总计` chip）、`Hud:527-529`（`总节点`）、`Hud:531`（`求解器`）、fallback 行 `Hud:582`。6 个筛选桶保留（分桶计数，不是总数）。
> 保留机器锚：`Hud:418` 的 `data-cluster-stat-total` 与 `Hud:425` 的 `data-status-count-sum` 不动（R4Hud 的守恒断言 `sum === total` 仍可机判）；只删**可见文本**，不删数据属性。

**B6. 重置（#9）**：实现"**重置视图**"（改标签避免暗示重置真实会话）：清筛选/选中/相机栈/异常筛选 → `setScene('current')` → `fitCamera`；不触碰会话。加 `data-cluster-reset-view="true"` 机判锚。

**B7. 演示按钮（#2）**：删除 `Hud:292-307`（`非集群`/`大宽度`）；如需保留夹具，只在 `import.meta.env.DEV` 且显式开关下渲染。

### D.3 UX-C：缩略图重写（#7）

- `ArchiveThumb` 改为**复用等轴测投影**：`layoutClusterIso`/`projectClusterIso`（或样张 `layoutMini` 等价纯函数：DFS 叶序、父=子均值、`y=-depth`），逐父子画 `<line>`，节点画圆/菱形，保留 baseline。
- 分档 viewBox：M0 `196×66` / M1 `240×104` / M2 `560×280`，**与 CSS 尺寸一致**（消 letterbox）。
- 保持"不可交互"约束（`[data-thumb] [data-node] = 0`）；但**允许 `<line>`**。
- 测试改写：`R4ArchiveGovernance.r4.test.tsx:197-230` 由"只允许 polygon/path"改为"必须有 line 且 line 数 = 父子边数 + viewBox 精确 + 节点坐标非网格（由布局推导）"。

### D.4 UX-D：回合跳转（#6 后半）+ M1/M2（数据/契约阻塞）

- 现状：`ClusterTreePanelShell` 本身支持 `archiveHistory`（`ClusterTreeTrigger.tsx:115,138,166`），但宿主调用点 `ClusterTreeTrigger.tsx:467-476` **没有传** → 生产 history=0；`archive`（integrated VM）同样恒为 `undefined`。M1/M2 与"跳回合"因此无数据。
- 需要：在 `ClusterTreePanelHost`（`Trigger.tsx:365+`）按 `originInputId`（R3 已产出的 `TurnArchiveRecord` / `TurnArchiveVM`）装配历史，并补到 `:467-476` 的 props；行点击 → `setScene('current')` + `handleSelect(turnRoot)` / 或只读回放态。
- 在数据未接通前，只做 B4（删零意义控件）+ 空态，不伪造历史。

### D.5 UX-E：均匀性（#4）—— 需裁决后再动

- 现状 = 样张忠实实现（`parent=mean`）。若要"绝对均匀"，两种有代价的方案见 §E-3；**不建议**先改常量（会破坏与样张的数值对齐且不解决问题）。

### D.6 测试与验证

**必改测试（反向锁）**：`R0RedF2ClickV103.r0red`、`R4LabelMotion.r4`、`R4ArchiveGovernance.r4`（thumb + archive toggle）、`R4Hud.r4`（footer total/dismiss/委派文本）、`R4Integration.r4:408,427`、`ClusterTreeTrigger.test.tsx`（archive toggle 1 处）。

**新增机判锚**：`data-scene="current|archive"`、`[data-cluster-archive-view]`、`[data-cluster-fs-label]`（文本随态）、`[data-cluster-reset-view]`、`[data-thumb-edge]`（每条父子边）、`[data-hover-card]`（节点 hover 可达）。

**验证通道**：
- 通道 A：`typecheck:web` / `typecheck:node`（cherry cwd，各自 ≤300s）+ renderer-browser 逐文件 `BATCH=1`（按 §4.10 R-04，15–20 文件/组串行）。
- 通道 B（MDLT）：CDP 9333 真实指针序列 + 截图；判据 = `pointerup` 后 `[data-panel="input"]` 出现且 `data-focused=true`；立方体 hover 220–600ms 内 `[data-hover-card]` 出现；归档 tab 切换后 Canvas 卸载、`aria-selected=true`；全屏按钮文本翻转；`18` 在底栏出现次数 = 0。
- 器械自检：先证观测发生（面板/节点/标签命中数 >0、`elementFromPoint` 命中本节点面），再做红先证（反事实断言必抛），最后报绿。

### D.7 上线 / 回滚

- 上线：UX-A 单独合入并真机复验（P0 独立）；UX-B/C 合入后跑一轮完整 MDLT；UX-D 待 Host 数据接通；UX-E 待裁决。
- 回滚：按批 `git checkout -- <该批文件>`；无 schema/持久化影响；`body[data-fs]`/`data-scene` 为渲染态，无残留迁移。
- 不做的事：不改 `public/`、不改 `.anchors/`、不重启 dev/核/桥（合入后由常规 dev 重载生效；主进程无改动）。

---

## §E 人类待裁（3 问，每问 2–3 选项）

**E-1（#5 标题）** 样张本身就写 `集群树 · V10.3 收敛`；移除属主动背离冻结样张。
- **A（推荐）** 删副标题，只留 `Eukaryon`。
- B 保留 `集群树`、删 `· V10.3 收敛`。
- C 保持样张原样（不改）。

**E-2（#10 背景动效）** 现状与样张同源：只有 running 才动；本次会话 0 running，所以"没看到"。
- **A（推荐，保真）** 维持"running 才动"，向人类说明触发条件（零改动）。
- B 面板打开即常开低强度氛围（背离样张，需新门控）。
- C 仅全屏常开氛围（折中，仍需新门控）。

**E-3（#4 均匀性）** 求解器无差异；不均匀来自"12 个 depth1 兄弟中 3 个带子节点，父=子均值落到半槽"。
- **A（推荐，保真）** 保持样张公式（接受 1/1.5/2 槽；与样张数值完全对齐）。
- B 父坐标量化到槽网格（间距绝对均匀，但父子连线变斜、节点与子中心不对齐）。
- C 按子树分配整数槽带（视觉均匀 + 连线仍居中，但布局与样张分叉，改动最大）。

> 另有两项**无需裁决、按方案执行**的确认：`重置` 改名为"重置视图"（避免暗示重置真实会话）；`非集群/大宽度` 直接删除而非保留 disabled。

---

## §F 证据索引 / 复算入口

| 内容 | 路径 |
|---|---|
| 黑盒机制全表（24 条）+ 适配表 | `test_reports/f27/r5/ux_gap/leaf_blackbox.md` |
| 样张/生产逐项 + 假设检验 + 自检日志 | `test_reports/f27/r5/ux_gap/leaf_sample.md` |
| 原始测量（节点坐标/间距/viewport/方法/时间戳） | `test_reports/f27/r5/ux_gap/measure.json` |
| 实测截图（开面板/点立方体/点标签/归档/收起/全屏/compact/1600） | `test_reports/f27/r5/ux_gap/shots/` |
| 同视口样张截图 | `test_reports/f27/r5/visual_gap/fix_shots/reference_sample_1600x980.png`、`..._1100x760.png` |
| 既有生产探测基线 | `test_reports/f27/r5/live/visual/after_fix_geometry.json`、`.../spawn_geometry.json` |

### F.1 跨线程事实冲突（必须登记，供人类裁决证据权重）

同目录独立线程的 `HUMANIZATION.md` 对 #11 的结论是"点击是通的（是反馈不明显）"，依据为 `compact_card.json clicked:true, card:true` 与 `after_live_focus_962x601.png`。本组复算发现：该 `clicked:true` 来自**合成 `element.click()` / `fireEvent.click`** 路径，绕过 hit-test；真实 CDP 指针序列的实测结果是 `pointerup/click → DIV[stage]`、`[data-cluster-card]=0`。二者为**同一事实的相反读数**，建议裁决时以**真实指针证据**为准，并要求任何"点击已通"的结论附 `pointerdown/pointerup/click` 三事件的 target 链。

```powershell
# 原始数值
Get-Content "D:\eureka_agent\test_reports\f27\r5\ux_gap\measure.json" -Encoding UTF8

# P0 机制
Select-String -Path "D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\ClusterTreeCanvas.tsx" -Pattern "setPointerCapture|handleStageClick|onClick=\{handleActivate\}"
Select-String -Path "D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\LabelLayer.tsx" -Pattern "openHoverCard|pointer-events|opacity: 0"

# 反向锁测试
Select-String -Path "D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\__tests__\*.tsx" -Pattern "data-cluster-footer-total|data-cluster-iso-dismiss|data-thumb|fireEvent.click\(node"
```

---

## 附：本次未做 / 不可判定（如实登记）

1. **#10 运行态粒子**：live 会话 0 running；发 prompt/拉子代理会改会话，超出只读范围 → 判"不可判定"，不下结论。
2. **#7 M1/M2 运行期**：`archiveHistory` 生产未装配；仅由 M0 + 同一代码路径判定。
3. **样张 headless 重渲**：本组未复跑，数字为冻结公式推算（作者已有 `preflight.json`）。
4. **观感级"空/满"**：同视口同节点数数值一致（≤3%）；感知差异无法量化，且按第 13 条不属本组范围。
