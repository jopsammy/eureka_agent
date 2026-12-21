# f27 R5 · UX/P0 修复规格（人类 2026-10-24 13 条）

> 权威输入：`test_reports/f27/r5/ux_gap/ANALYSIS.md`（事实/几何/差异）、`HUMANIZATION.md`（人因/信息预算）。
> 本文是修复组的**任务级约束**；与冻结样张冲突处，以人类 2026-10-24 指令为准（样张只作基本感觉）。
> 纯渲染层；不改 `public/`、schema、核、桥；不重启共享核/桥；不弹可见窗；单次测试 ≤5min。

## 0. 人类 13 条 → 必做判定

| # | 人类要求 | 判定 | 目标 |
|---|---|---|---|
| 1 | 归档应是标签，不是弹层；不能只能再点“归档”才收 | **必修** | 顶栏真 tab `当前｜归档`；同区域换内容；点“当前”/`Esc`/“返回当前”即回 |
| 2 | “集群/大宽度”是样张按钮，与生产无关 | **必修** | 删除 `非集群`/`大宽度`（不是 disabled） |
| 3 | 全屏/取消全屏反人类；看 blackbox | **必修** | 默认 760 浮窗，不再自动全屏；单钮 `最大化⇄还原`；`×`+`Esc` 关面板；无 backdrop/点外不关 |
| 4 | 立方体间距/均匀性 vs 样张差距；求解器可能不同 | **必修（视觉杠杆）** | 求解器常量与样张同源（已实证）；只缩**绘制宽/命中框**制造可见净空；不改 slot/depth 公式 |
| 5 | 左上“集群树 · V10.3”画蛇添足 | **必修** | 删副标题/版本号，只留 `Eukaryon` |
| 6 | 右下收起/展开零意义；换回合直接跳到对应回合 | **必修（UI）+ 数据阻塞** | 删 `收起/展开`；回合入口只在归档；当前回合可切；历史无生产者→诚实空态，不造假 |
| 7 | 归档缩略图有问题 | **必修** | 真 mini-tree（DFS 叶序 + 父子 `<line>` + 深度 + 异常点）；M0 196×66 / M1 240×104 / M2 560×280；禁止菱形网格 |
| 8 | 底部“求解器/总节点/委派/总计”重复 | **必修** | 一个事实只留一处；删除 `总节点`/`求解器`/`总计`/`全屏开`/重复 `委派`；总数只留一处 |
| 9 | 重置按钮不好使 | **必修** | 删除；相机复位只走 `适配` |
| 10 | 背景动效没看到 | **必修** | 环境底噪（20 微立方/3 线）常驻极淡（archive/reduced 除外）；语义流/呼吸仍只 running |
| 11 | 点击不好使、详情看不到、无 hover | **P0 必修** | 真实指针点击开卡；立方体 hover 220ms 出卡；取消 pointer-capture 吞点击；去掉隐形容器抢命中 |
| 12 | 分别调研 blackbox / 样张 | **已完成** | 见 ANALYSIS §A/§B |
| 13 | 独立人性化/信息密度评估 | **已完成** | 见 HUMANIZATION.md；P0 直接修，P1 呈人类 |

## 1. 不可偏离的语义

- 状态真相仍只经 `bucketOfState` / registry；不把 `unknown` 画成 running/completed。
- 治理只经 `identityOf`；治理 0 是真实 0，不补假。
- 不伪造历史回合、耗时、工具量、最后命令、回执；无源字段整行隐藏，不显示 `—`。
- 不引入 `public/` 契约变更；不改 `start_dev` / 核 / 桥。
- 真实鼠标路径必须可点：`pointerdown` 在节点，`pointerup` 后仍能开卡；键盘 Enter 保留。

## 2. 目标形态（P0）

### 2.1 Chrome（信息预算）
- 顶部 **40px**：`Eukaryon`（无副标题）｜`当前 / 归档` 真 tab｜`最大化/还原`｜`×`。
- 底部 **40px**：6 个状态计数（筛选）+ 一个总数（只一处）+ `缩放 N% · 选中/未选中` + `− / + / 适配`；`治理 N`/`异常 N` 仅 N>0 显示；删除 `回执`、`标签 N/M`、`异常 +N`、`收起/展开`、`全屏开`、`求解器`、`总节点`、`总计`。
- 删除整条 7 段 ribbon 与底栏第二行；`本轮 7 节点（含根）` 与 `总节点 6` 不再同屏。
- 6 桶计数是唯一状态分布；不另设“总节点”文本。总数字段可保留 `data-*` 机判锚，但不显示重复文本。
- 深/宽/分支健康不上 chrome（图本身表达）；需要时放标题 tooltip。

### 2.2 面板开合
- 打开：默认紧凑 760×min(86vh,900px)，**不自动全屏**；不写 localStorage。
- 关闭：`×` 或 `Esc`；`Esc` 阶梯 = 终止确认 → 卡片 → 归档 → 面板；最大化不占 Esc 阶梯（尺寸不是层）。
- 关闭复位 `data-fs=false`，焦点回入口按钮；点面板外不关。
- `最大化` 只改尺寸；`归档` 态禁止最大化或保持尺寸但不改内容。

### 2.3 归档
- `当前/归档` 真 tab，active 可见；归档挂载时 **Canvas 卸载**（不是覆盖层）。
- 归档 head 有 `返回当前`；`Esc` 也从归档回当前。
- M0 当前回合卡；历史空时一行真实说明（`历史回合尚未接入`），不画假缩略图/假时间。
- 回合行整行可点；有真实历史时跳转只读回合；当前无生产者，不造假。
- 删除 `ArchiveBar`/`ArchiveToggle`/`ArchiveInline` 与 CSS 隐藏代理。

### 2.4 点击 / hover / 命中
- `handlePointerDown` 记录起始节点；`handlePointerUp` 若 `!moved && nodeId` 手动 `handleSelect`；不要依赖 click 被 capture 后的 target。
- `NodeWrap` 的 `onClick` 保留（键盘/合成路径），真实指针以 pointerup 路径为准。
- 立方体 SVG 的透明 2.2L 框不得抢命中：只让已绘制面接收指针；`g3-slot/soil/roothair` 全部 `pointer-events:none`。
- 删除立方体上的透明终止热区；终止只从卡片进入。
- 立方体 hover 220ms 出卡（节点自身触发；标签 hover 等价，仅用于不闪断）；卡片只显示真实字段。
- 选中/悬停要有立方体自身可见态（ring/lift/描边任一，存在性必须可机判）。
- 筛选必须同时 dim 标签（不能只 dim 立方体）。

### 2.5 几何 / 间距
- 保持 `ISO_SLOT_FACTOR=1.92` / `ISO_DEPTH_FACTOR=3.25` / `worldL` / `beta=1` / fit 公式。
- 只对**绘制尺寸**加缩放（建议 `.90`，可调），使相邻可见面出现明确净空；命中框随之收缩，不得重叠。
- 轨道端点随绘制尺寸调整，避免悬空；根/子比例保持。
- 若 18 节点仍因拓扑出现 1/1.5/2 槽，属 `parent=mean(children)` 的真实拓扑，不擅自改布局；在报告说明。

### 2.6 背景
- `bgLive = !reduced && scene==='current'`（archive/replay 停）；环境微立方/线常驻极淡。
- 边粒子/呼吸/扫光仍只在 running 出现；不要用假活动冒充运行。
- 记录 `data-bg=live|idle`、`data-motion-*` 供机判。

### 2.7 缩略图
- 复用/实现 mini 布局：DFS 叶序、x slot、y=-depth、父=子均值；每父子 `<line data-thumb-edge>`。
- 节点用圆/菱形；异常节点加环；根/分支可加字母；空历史不画。
- 三档 viewBox 与 CSS 尺寸一致：M0 196×66 / M1 240×104 / M2 560×280。
- 允许 `<line>`；更新禁止 line 的反向锁测试。

### 2.8 卡片
- 删 `名称` 行（title 已给）；`分支` 仅 depth>1；无源 `耗时/工具量/最后命令` 整行隐藏；`原始任务` 默认展开前 2 行；`创建时间/上级` 用真实字段。
- 卡片不盖住被聚焦节点（若成本高，至少 fixed 右下且可关闭；P1 停靠留待人类）。
- 卡片 `×`/`Esc` 关卡并回退镜头；终止确认不能悬空（关闭卡片时一并关闭）。

## 3. 测试与证据

- 先红后绿：真实指针序列（pointerdown 节点 → pointerup → 卡片）；当前必红。
- 必改反向锁：`R0RedF2ClickV103.r0red`（synthetic click 保留 + 新增 pointer 路径）、`R4LabelMotion.r4`（去掉“必须 hover 标签”）、`R4ArchiveGovernance.r4`（允许/要求 line；归档 tab）、`R4Hud.r4`（footer total/dismiss/委派文本）、`R4Integration.r4`（archive 场景）、`ClusterTreeTrigger.test.tsx`（不再自动全屏/归档代理）。
- 新增机判锚：`data-scene=current|archive`、`data-cluster-archive-view`、`data-cluster-fs-label`、`data-cluster-reset-view`（若保留）、`data-thumb-edge`、`[data-hover-card]` 节点可达、`[data-selected]` 可见态、标签 filter opacity。
- 通道 A：typecheck web/node 0；renderer-browser 相关文件逐文件跑。
- 通道 B：CDP 9333 真实 `Input.dispatchMouseEvent`（按下/抬起）→ 卡片；hover 220–600ms 卡片；归档 tab 切换后 stage 不在 DOM；关闭/最大化；截图。
- 报告必须含器械自检（节点/标签命中数、elementFromPoint 命中本节点面、pointer 事件 target 链）。

## 4. 明确不做 / 呈人类
- 不实现历史回合生产者、耗时结束时间戳、工具量/最后命令、回执底栏真数据（数据/契约阻塞）。
- 不做卡片停靠右侧、首次提示、分支字母图例、拖拽浮窗、M2 弹窗（P1，呈人类）。
- 不改 `public/`、`.anchors/`、核/桥/dev 启动方式。
