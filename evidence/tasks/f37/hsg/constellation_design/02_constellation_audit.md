# 锚点星座当前 UI 审计（只读）

| 项 | 值 |
|---|---|
| 时间 | 2026-11-18 |
| 角色 | 锚点星座当前 UI 审计叶（lelouch/Zero 支线下） |
| 性质 | 只读代码 + 只读页面探针；**未改 UI/产品代码、未改 public/.eureka/四锚、未启停 dev/live/核/桥** |
| 唯一写面 | 本文件 + `screens/` 截图（任务显式允许） |
| 审计对象 | `modules/模块13_Homura-s-gun锚点契约/ui/{constellation.html,styles.css,src/*,data/real_snapshot.json,react/src/components/HsgEntry.tsx}`；`http://127.0.0.1:8779/`；`http://127.0.0.1:5231/#/agents`（只读） |
| 方法 | 源码走查 + Playwright headless（1440×900 / 1024×768 / 760×900）DOM/计算样式/点击回读 + Python 统计快照（不整份粘贴） |
| 结论摘要 | 页面能忠实展示真实快照且"不伪装闭合"，但**作为全貌仪表盘失败**：44 个对象中 36 个无标签（32 已闭合 + 1 不可判定 + 3 未闭合）、11 个未闭合里 3 个无标签、唯一 unknown 无标签且说明文字与数据点分离；4 个非星座视图是同一套"按 kind 分带"的通用图；存在多处"看不见的按钮"和"点了才知道不是按钮"的交互陷阱。 |

> 证据约定：`file:line` 均指仓库相对路径。页面行为均为 8779 实测（截图见 §9）。快照数据统计于 `ui/data/real_snapshot.json`（`generated_at=2026-11-16T14:57:13Z`，44 members / 5 views / 2 clusters）。

---

## 一、屏幕清单（逐屏：是什么 / 点击发生什么 / 视觉权重 / 语义是否自明）

| # | 屏幕 | 是什么 | 点击/操作会发生什么 | 视觉权重 | 语义自明？ |
|---|---|---|---|---|---|
| 1 | **首屏** | 4 行网格：44px topbar / 32px 族栏 / 30px 视图栏 / 全屏星座（`constellation.html:25`） | 画布空白处（半径 <296 的圆内）点击 → **整张星座收起**（`constellation.js:480-495`）；落在状态带上 → **静默筛选**（`:502-540`） | 星座占 ~95% 面积，是"海报"不是仪表盘 | ✗ 不知道半径/配色/虚线边界意味着什么 |
| 2 | **topbar** | `Atlas` + `REAL · 真实管线` + 一段 ~200 字符技术串 + `收起` + `?`（`constellation.html:287-295`） | 收起=折叠；?=帮助；chip 不可点 | 低（但 chip 是首屏最密文字，与品牌争夺注意力） | ✗ 读取顺序是生成时间/文档根/root hash，不是"健康/该看谁" |
| 3 | **viewbar** | 5 个 pill（星座/任务/证据/时间/责任）+ 右侧 viewMeta + 一句政策文案（`constellation.html:300-309`） | 切视图；**不关闭已打开的卷宗、不清筛选**（`constellation.js:1329-1381`） | 中低；22px 高 pill | ✗ 四个非星座视图名不副实（见 §4）；政策句子被当成 legend |
| 4 | **family 按钮** | 4 个 pill：全部 44 / state 36 / craft 5 / structural 3（`constellation.js:257-283`） | 过滤；**静默清空状态筛选**（`:1075-1076`）、自动展开（`:1079`）、关闭卷宗（`:1078`） | 中（独占一行） | 部分：知道是分类，但 36/44 落一个桶，信息量低 |
| 5 | **filter chip** | 画布顶部居中"筛选 craft 5 ×"（`constellation.html:336`，`constellation.js:784-795`） | × 同时清族+状态筛选；**切到其它视图后仍残留**（实测） | 低；与 `clusters 2` 胶囊**位置重叠** | ✗ 在任务视图显示"筛选 craft 5"但画布是 47 个节点 |
| 6 | **roster** | 成员列表（`constellation.html:350-357`） | **>760px 完全不显示**（`constellation.html:179,258`）；≤760px 才出现 44 行，点击行开卷宗 | 桌面 0；移动端 588px 高 | 桌面端"没有清单"——无法按名字找到 36 个无标签对象 |
| 7 | **帮助** | 560px 模态，12 段文字（`constellation.js:1252-1287`） | `?` 打开 / 关闭按钮 / Esc；**无焦点陷阱**（实测 Tab 走到背景 foldBtn） | 高遮挡；纯文字墙 | ✓ 内容是全页最清楚的解释，但**藏在 ? 后面** |
| 8 | **详情/选中态** | 420px 右侧卷宗（`constellation.html:358-377`；`constellation.js:1113-1209`） | `返回`/Esc 关闭；`打开锚点文档`/`查看证据`新窗；复制 id/路径 | 高（挤压画布到 1020px） | 部分：判断/状态/关系可读；**关系与 provenance 被 nowrap 截断**（`:1134-1137`） |
| 9 | **空态/加载态** | 加载中 = 空壳（无 spinner、无"加载中"，`constellation.html:286` + `constellation.js:89-104`）；错误 = 顶部红条 + 居中错误卡（`:112-122`，`constellation.html:341-346`）；族空 = 居中虚线卡（`:771`） | 加载中控件可点但 `D=null` 静默 return（`:1051,1072`） | 加载态几乎不可见 | 错误态 ✓（含 producer 命令）；加载态 ✗；全局空成员无处理 |
| 10 | **HsgEntry overlay** | 深色 40px 标题条 + iframe 到 `127.0.0.1:8779`（`HsgEntry.tsx:25,92-168`） | × 关闭；新窗口；Esc 只在 **父窗口** 监听（`:63-70`），焦点在 iframe 内时收不到 | 高（全屏） | ✗ 深色 chrome（`theme.ts:5-19`）与米色页面（`constellation.html:9`）割裂；标题/trigger 命名不一致（`HsgButton.tsx:30-31,49-53`） |

**实测补充**：`5231/#/agents` 在无 Electron preload 的浏览器里为空壳（`Cannot read properties of undefined (reading 'ipcRenderer')`，`body.innerText` 为空），因此 HsgEntry overlay 的**运行态只能结构审计，live 判 `UNDECIDABLE`**（未改设置、未启 Electron）。

---

## 二、"按钮怪"根因（按六类；每条含 file:line + 选择器 + 实测/截图）

### A. 外观像按钮 / 行为不同

| ID | 问题 | 证据 |
|---|---|---|
| A1 | **状态注释其实是筛选按钮**：`11 未闭合`、`32 已闭合`、`1 当前不可判定` 看起来是图注（无边框/无背景），点击后才变筛选 | `constellation.html:331-333`；`constellation.js:1051-1070`；截图 `01/03` |
| A2 | **`clusters 2` 胶囊像可点 chip，实际完全惰性**（`pointer-events:none`，无监听） | `constellation.html:63`；`constellation.js:296-299`；截图 `01` 顶部虚线胶囊 |
| A3 | **44 个宝石点看起来是装饰，实际是按钮**（打开卷宗）；32 个已闭合点视觉直径仅 ≈7.3px、无任何文字 | `constellation.js:544-575`（r=2.4/3.2/3.4）；`:561-565`（role=button） |
| A4 | **虚线外圈像进度/边界控件**，实际无意义、无交互 | `constellation.html:97`；`constellation.js:494-495` |
| A5 | **`evidence 44/44` 像状态指标**，实际是"evidence 数组非空"的计数 | `constellation.js:292-293`；数据实测见 §4.4 |
| A6 | **roster 行本身是 `role=button`，行内又嵌一个"文档" `<a>`**——一行两个点击目标（点行开卷宗、点"文档"跳文档） | `constellation.js:961-991`（行 + 内嵌 `<a>`） |

### B. 行为像按钮 / 外观不同（更危险）

| ID | 问题 | 证据 |
|---|---|---|
| B1 | **整张画布是折叠按钮**：`expandedLayer` 内有 r=296、`pointer-events:all` 的透明圆；点圆内空白即收起。实测点 (856,673)（SVG 620,500）→ `foldState=expanded→collapsed` | `constellation.js:480-495`；`constellation.html:101`；截图 `17` |
| B2 | **看不见的状态带会筛选**：`r=232` 圆、`r=168` 弧、`r=92` 圆都是 `stroke-width:30` 的透明命中区。实测点 (900,700)（无任何可见物）→ `状态筛选=当前不可判定 1` | `constellation.js:514,527,540`；`constellation.html:102`；截图 `10` |
| B3 | **grab 光标 + `data-dragging` 拖拽状态，但没有任何平移/缩放实现**（无 wheel、无 scale、无 translate 应用） | `constellation.html:50-51`；`constellation.js:1944-1973`；全文 `wheel=0,scale(=0,viewport=0` |
| B4 | **Tab 会穿过 48 个 SVG"按钮"**：44 claims + 3 状态带 + 1 glyph tap 都是 `tabindex=0`，共 92 个 `tabindex=0` | `constellation.js:562,470-472,486-488,595-596`；实测 `tabstops.total=92, svg=48` |
| B5 | **判定为 button + `aria-pressed`，行为却是"打开卷宗"**（不是 toggle） | `constellation.js:561-564`；`:1189-1193` |
| B6 | **视图节点是"图"不是控件**：无 role/无 tabindex/无 click；但继承了画布的 `cursor:grab`，看起来可操作 | `constellation.js:1487-1515`；`constellation.html:50`；实测点击后 `dossier=false` |
| B7 | **视图列表行有 pointer 光标却无任何监听**：`renderViewRoster` 生成的 `.roster-row` 没有 `data-roster-claim`，点击处理器不匹配 | `constellation.js:1577-1608`；点击处理只在 `:1795-1798`；`constellation.html:188` |

### C. 同一区域多套按钮语言

| ID | 问题 | 证据 |
|---|---|---|
| C1 | **状态筛选有 4 套语言**：SVG 弧/带、浮动注释、roster 筛选 pill（桌面隐藏）、app 级 `data-status-filter`。DOM 中 `[data-status-filter]` 共 13 个元素 | `constellation.js:316-332,460-478,502-540`；`constellation.html:286,331-333` |
| C2 | **折叠有 4 个入口**：topbar `收起`、整张画布（B1）、glyph tap、移动端"展开全部 44 成员"行 | `constellation.html:292`；`constellation.js:480-495,1015-1049,996-1012` |
| C3 | **"文档"有 3 个打开入口 + 1 个复制入口**：卷宗主按钮、roster 行内"文档"、关系图 document 节点；卷宗 provenance 另有一个"复制"（只复制路径）。外观各不相同 | `constellation.html:372-374`；`constellation.js:977-991,877-903` |
| C4 | **"关闭卷宗"有 3 种**：`返回`、Esc、点另一个点隐式替换；但**切视图不关闭** | `constellation.js:1761-1779,1821-1848,1184-1209,1329-1381` |
| C5 | **族摘要重复 4 次**：族栏按钮、族栏右侧 `famSpacer`、左上 cartouche、帮助正文 | `constellation.js:264-283,300-304,1266`；截图 `01` |
| C6 | **同一"筛选"语义两种外观**：族/视图是 pill；状态是图注；清除是 × chip | `constellation.html:36,43,67,76` |

### D. 标签不可读 / 不一致

| ID | 问题 | 证据 |
|---|---|---|
| D1 | **topbar chip 是 raw 技术串且会被省略号截断**：内容是 generated_at/document_root/root sha256，不是结论 | `constellation.html:28`；`constellation.js:240-244`；截图 `01`（1440 已难读） |
| D2 | **任务/证据/责任视图节点标签截到 24 字符且互相压字**（"h14.task.conver…"连成一片） | `constellation.js:1507-1511`；截图 `05/13` |
| D3 | **卷宗的关系/声明状态被 nowrap+ellipsis 截断**（"carrier hea…"、"evidenced_by .trae/specs/f26-mod…"），且无 title/展开 | `constellation.html:154-156,174-176`；`constellation.js:1129-1137` |
| D4 | **同一对象两套命名**：星座里 `f26-mode-switch-system`，视图行里 `h14.task.f26-mode-switch-system` | `constellation.js:612`（subject.id） vs `:1585`（node.label/id） |
| D5 | **折叠态 tooltip 显示 "none / 状态筛选（按 state.S）"**：`tipContent` 先查 `[data-status-filter]`，命中 app 的 `data-status-filter="none"`，fold 分支（`:1658`）永远到不了 | `constellation.js:1654-1663`；`constellation.html:286`；实测 hover 中心上方 → `text="none…"`，截图 `23` |
| D6 | **词汇表四分五裂**：Atlas / 锚点星座 / 宝石星座 / 星座 / 真实管线 | `constellation.html:6,288-289`；`HsgButton.tsx:30-31,49-53`；`HsgEntry.tsx:26` |

### E. 点击目标过小

| ID | 问题 | 证据 |
|---|---|---|
| E1 | 宝石点视觉直径 ≈5.4–7.7px（1440，r=2.4–3.4 SVG）；命中圈固定 r=10（屏幕直径 ≈22.7px），而 11 个 open 点在 56° 弧上间距仅 16.2 SVG（屏幕 ≈18.4px）→ **命中圈互相重叠**，点谁不确定 | `constellation.js:569,583-588,688-696` |
| E2 | 视图 pill 38×22、族 pill 高 24、`收起` 40×28、`?` 28×28 | 实测 bounding box；`constellation.html:31-33,36,43` |
| E3 | 卷宗 mini 按钮高 26；`prov-copy` 27×18；筛选 × 20×20 | `constellation.html:165-178`；实测 |
| E4 | `key-label` 24px 高（桌面唯一可点名字），移动端 **0 个**（`budget=0`） | `constellation.js:726`；截图 `15` |

### F. 无 hover/active/disabled 语义（或语义错位）

| ID | 问题 | 证据 |
|---|---|---|
| F1 | **不可用视图 tab 仍可点**：点了才显示"视图不可用"死路，没有 disabled/preview | `constellation.js:1334-1339,1383-1398` |
| F2 | **加载中控件可点但静默无效**（`if (!D) return`） | `constellation.js:1051-1052,1072-1073` |
| F3 | **"无证据/无文档"只用文字替换，没有 disabled 语义**（链接仍可聚焦/读屏仍是链接） | `constellation.js:1147-1151,1164-1169` |
| F4 | **无 `:active` 反馈**；族/视图/状态只有 hover 与 pressed 边框 | `constellation.html:31-45,67-70` |
| F5 | **帮助是 `aria-modal` 但背景仍可 Tab 到**（实测 Tab 顺序：BODY→foldBtn→helpBtn→fam-btn） | `constellation.html:380`；`constellation.js:1240-1250` |

---

## 三、十秒全貌测试（不了解项目的人打开首屏）

| # | 问题 | 判定 | 证据 |
|---|---|---|---|
| Q1 | 这是什么系统？ | **FAIL** | 首屏词汇：Atlas / REAL 真实管线 / 锚点星座 / 族 / claim / members / cluster / state.S / I·V·C·S / craft——**没有一句"这是什么、为谁服务"**；唯一解释在 `?` 帮助（`constellation.js:1262-1286`）。gen_at/root hash 反而占据最显眼的技术串（`constellation.js:240-244`）。 |
| Q2 | 现在整体健康吗？ | **FAIL** | 只有 `32 已闭合 / 11 未闭合 / 1 当前不可判定` 与 `state I intact · V suspect(1) · C complete · S open(1)`（`constellation.js:286-291`）。没有"健康/风险"判定；`suspect(1)` 与数据里 **12 个 V=suspect** 并置却不解释；`oracle.status=match`、`clusters[1].critical=true`、`state_counts` 全部不显示。 |
| Q3 | 哪些已闭合/未闭合/不可判定？ | **FAIL**（计数子项 PASS） | 计数清楚（32/11/1），但 32 个已闭合、1 个不可判定**没有任何文字身份**；11 个未闭合同样只标 8 个（`applyLabelBudget` 按 id 长度丢弃最长 3 个：`f25`、`f37-b7`、`unfreeze…`；`constellation.js:724-740`，实测）。 |
| Q4 | 风险在哪？ | **FAIL** | 最高风险信号不可见：`clusters[1] = f37/homura-s-gun::evidence, critical:true, critical_reasons:["authority:insufficient"]`；唯一 `authority:none` 的 `f35-ux-soundscape` 与其它点外观完全相同；12 个 suspect 无区分。 |
| Q5 | 下一步该看谁/哪个锚点？ | **FAIL** | 无"下一步/建议/待办"；唯一可点的建议是帮助里的"重跑 producer"（`constellation.js:1271`）。3 个无标签的 open 里含 **f37-b7-reconcile-overhaul（当前支线）**，恰好被标签预算丢弃。 |

> 综合：**五问均 FAIL**（Q3 仅"计数"可读，识别同样失败）。页面能"如实展示数据"，但不能在 10 秒内建立"这是什么—健康吗—风险—下一步"的决策链。它不是信息缺失，而是**信息优先级倒置**：raw hash/生成时间/族分类占据显眼位置，未闭合/唯一 unknown/关键簇/可信度校验被藏起来。

---

## 四、数据 → 视觉映射审计

数据事实（Python 统计，非整份粘贴）：44 members；families `state 36 / craft 5 / structural 3`；authority `human 35 / gn004 8 / none 1`；S `settled 32 / open(1) 11 / unknown 1`；V `valid 32 / suspect(1) 12`；I `intact 43 / unknown 1`；C `complete 44`；evidence 每条 4–5 refs，`evidence_present 44/44`；clusters 2；views 5；generation 3/4。

### 4.1 映射表

| 数据 | 编码成什么 | 评价 |
|---|---|---|
| 44 anchors | 44 个点，半径按状态分层（closed 104 / open 166 / undet 232），角度按索引 | 能看出"三层"，**不能看出谁是谁**；半径语义无 legend |
| status（S） | 点颜色（黑/琥珀/灰）+ 半径 + 三个浮动注释 + 计数；折叠态另有三段弧 | 多通道重复且互不同步（注释与数据点分离，见 4.2） |
| family | **仅作为筛选**，不进入任何视觉通道 | 36/44 一桶；整行 UI 换来的信息量极低 |
| state I/V/C/S | 中心一行聚合文本 + 卷宗四分量 | 聚合计数语义不明；`state_counts` 分布不显示；中心文本**压在点环上** |
| evidence | 顶部 `evidence 44/44` + 卷宗一行 + 关系图伪节点 | 非判别：44 条引用中位置 1–3 大量共享同一批 `inventory.json`/`classification.json`/`MIGRATION_RECORD.json`；**存在 ≠ 已验证**（12 个 V=suspect） |
| time | **无编码**。`views.time` 有 43 条 `at_time` 边，但 `layoutViewNodes` 完全不用 timestamp | "时间"视图与任务视图视觉同构 |
| responsibility | 只把 4 个 owner 放到一条 band，anchor 全部在另一条 band；`owned_by` 51 条边画成扇形 | 没有"按 owner 分组"的语义；owner `anchor_count`/`color` 未用 |
| authority | cartouche 计数 + 卷宗文本 | 个人点上看不出；`none` 不突出 |
| generation | 卷宗一行 "generation 3" | 无比较 |
| document/doc_kind | 仅链接与 pill 文本 | 30 closure / 13 evidence / 1 deferred 无视觉区分 |
| cluster | 只有 `clusters 2` 计数；关键簇 `critical:true` 不可见 | **最大的决策信息丢失** |
| ViewGraph 视觉字段 | `color / impact / brightness / pulse / dashed` 全部**未消费**（`constellation.js` 中 `color=0, impact=0, brightness=0, pulse=0`） | 契约提供了通道，消费者另造了一套编码 |
| oracle / drift / audit_crosscheck | **完全不显示**（全文无 `oracle`） | "数据可信吗"的最强证据被丢弃 |
| provenance | 卷宗一行 `source header` | 链、文档根、分类器等不显示 |

### 4.2 被隐藏 / 重叠 / 误读 / 不可比较

- **隐藏**：32 个已闭合与 1 个 unknown 的名字；3 个 open 的名字；cluster 关键性；oracle 校验；12 个 suspect 的区别；`authority:none`；doc_kind。
- **重叠（实测/截图）**：
  - 中心 `state I intact · V suspect(1) · C complete · S open(1)` 放在 (500,350)，横穿 r=92 封印环与 r=104 点环（`constellation.js:710`，`constellation.html:74`）。截图 `01/11`。
  - 关系图 `cluster f37/homura-s-gun::evidence` 文本压在点环与中心文本上（`constellation.js:837-857`；截图 `11`）。
  - `filter chip` 与 `clusters 2` 胶囊同点重叠（`constellation.html:63,76`；截图 `03`）。
  - 1024 宽度下 open 标签只剩 6 个（`constellation.js:726`），三个最长 id 的名字消失。
- **误读**：
  - "1 当前不可判定" 放在左下 (250,610)，而唯一 unknown 点在**正上方**（`constellation.js:577-581,707`）。截图 `01`：左下是空白，读成"这里没有东西"。
  - `evidence 44/44` 读成"证据齐全/已验证"，与 12 suspect 冲突。
  - `32 已闭合` 的黑点排成内环，视觉上像"核心装饰"，而不是"44 中的 32"。
  - `open(1)` 的 `(1)` 与 11 个 open 并置，无法解释。
- **不可比较**：点大小固定（2.4/3.4/3.2）不承载 impact；没有排序轴；状态只能"看到颜色"，不能"按风险读"。

### 4.3 装饰性信息 vs 决策性信息

**压过决策的装饰**：无意义的虚线外圈（`constellation.html:97`）、展开态被降到 0.14 的三段弧（`:123`，等于不可见）、9 条 ViewGraph legend（`constellation.js:1517-1531`，描述的是本渲染器根本没实现的通道）、`44 members` 大字（折叠态）、root sha256、`clusters 2` 胶囊、重复四次的族摘要。
**被压住的决策**：11 个未闭合的名字、唯一的 unknown（`f24-beta-final-freeze`，`doc_kind=deferred`）、关键簇 `evidence`（authority 不足）、12 个 suspect、`oracle match`。

### 4.4 数据底座侧的两个"看起来有、其实无判别力"

1. **evidence 非判别**：44 条 evidence 元组虽各不相同（位置 0 是各自 spec.md），但位置 1–3 大量重复——36 条共享 `h14/a/inventory.json` + `h14/b/classification.json` + `MIGRATION_RECORD.json`。`evidence_present=44/44` 只能说明"都挂了同一套管线产物"，不能说明"每条锚点有独立验证"。
2. **ViewGraph 的视觉字段与本页断链**：producer 已在节点上给出 `color/impact/brightness/pulse`、在边上给出 `dashed`（例：evidence cluster `color=critical`，owner `human:human` `impact=35/brightness=0.9231`），但本页星座视图完全不读 `views.*`，四个非星座视图也不读这些字段，只按 `kind` 分带。于是"契约承诺的视觉编码"与"实际屏幕"没有对应关系。

---

## 五、交互流程审计（打开 → 默认 → 筛选 → 缩放/平移 → 选中 → 详情 → 证据 → 关闭）

| 步 | 实际发生 | 断点/死路/无反馈 |
|---|---|---|
| 打开 | fetch 快照 → 校验 → `setFold("expanded")` → `setView("constellation")`（`constellation.js:148-150`） | 加载中无指示（§1-9）；默认就是最复杂形态，没有"先看总览" |
| 默认视图 | 星座展开；8 个 open 标签；32 closed + 1 unknown 无标签 | 无法在首屏按名字定位 36/44 |
| 筛选 | 三种入口：族 pill / 注释 / 隐形带；族会清状态、自动展开、关卷宗 | 无"筛选作用于当前视图"的提示；chip 跨视图残留（实测 task 视图仍显示"筛选 craft 5"，47 nodes） |
| 缩放/平移 | **不存在**。无 wheel / 无按钮 / 无 transform；只有 grab 光标和 `data-dragging` | 光标撒谎（B3）；用户会以为坏了 |
| 选中 | 点 5–8px 点或 8 个标签；开 420px 卷宗、画布缩到 1020、标签整体左移、关系图出现 | 32+1 个点只能盲点；11 个点挤在一起容易点错 |
| 详情 | 卷宗显示判断/意义/state 四分量/关系/记录/文档/证据/复制/provenance | 关系与记录被截断（D3）；`复制文档路径` 与 `复制` 重复（`constellation.js:1770-1777`）；evidence 节点不可点（只有 document 是 `<a>`，`:877-903`） |
| 证据 | 点"查看证据（文件）"→ 新窗打开 `member.evidence[0]`；对本批通常是**该锚点自己的 spec.md** | 名字叫"证据"，打开的是 spec；没有证据列表/哈希校验视图；`evidence` 视图 101 节点 228 边且 >90 节点时无标签（`:1507`） |
| 关闭 | `返回`/Esc；焦点回 trigger；但切视图不会关闭卷宗 | 切到证据视图后卷宗仍显示星座选中的 claim（实测 `open=true, view=evidence`，截图 `19`） |
| 视图间 | 无选择联动；节点 id 不同（`h14.task.x` vs `anchor:h14.task.x@3`）；无 URL/hash/history | 无法深链、刷新即丢；Esc 从任何视图**强制回星座**而非返回上一视图（`constellation.js:1843-1845`）；不可逆 |
| 键盘 | Tab 穿过 48 个 SVG 节点；帮助无焦点陷阱；方向键只在展开态 claim 间跳 | 键盘可达性差；`aria-pressed` 语义错（B5） |
| overlay | HsgEntry 内部 Esc 依赖父窗口；iframe 内按键不冒泡到父窗口 | 焦点在 iframe 时 Esc 关不掉 overlay（`HsgEntry.tsx:63-70,161-166`）；硬编码 8779，生产环境需本地静态服务 |

---

## 六、5 个最严重问题（P0/P1）与 5 个高杠杆改进（P1/P2）

### 最严重

**S1（P0）未闭合对象不可识别：11 个 open 只标 8 个，32 个 closed + 1 个 unknown 全无标签，桌面无 roster**
- 症状：首屏只有 8 个名字；`f25`、`f37-b7`（当前支线）、`unfreeze-tune-anchor-purification` 被丢弃；唯一的 unknown `f24-beta-final-freeze` 只有一个灰点，且注释在左下。
- 根因：标签只给 open（`constellation.js:603`），预算按 **id 长度**排序丢弃最长者（`:724-740`）；roster 桌面 `display:none`（`constellation.html:179,258`）。
- 证据：实测 `label budget` 列表：`f37-b7`=34/HIDDEN、`f25`=35/HIDDEN、`unfreeze`=42/HIDDEN；截图 `01/14`。
- 修复：所有 open + unknown 必标（12 个标签在 300px 内放得下）；预算按风险而非长度；桌面恢复 roster/清单。
- 风险：低；标签数增加需做碰撞/leader 优化，否则右侧更乱。

**S2（P0）"五视图"名不副实：4 个非星座视图是同一套 kind-band 通用图，且节点不可交互**
- 症状：任务/证据/时间/责任四视图只是"按 kind 分行 + 全边直连"；时间不用 timestamp，责任不按 owner 分组，证据是 228 边 hairball；节点无 role/tabindex/click，行有 pointer 但无监听。
- 根因：`layoutViewNodes` 只按 `kind` 分带（`constellation.js:1400-1432`）；`renderViewLayer` 只画所有边（`:1454-1474`）；节点不绑定事件（`:1487-1515`）；行无 `data-roster-claim`（`:1577-1608`）。
- 证据：截图 `05/06/13`；实测点击节点 `dossier=false`；`views.time` 有 43 条 `at_time` 但零时间轴。
- 修复：为每视图实现最小语义（state 颜色 / owner 分组 / 时间 x 轴），或先只暴露星座+证据并标"原型未接线"；节点加选择联动。
- 风险：中；若隐藏视图，会与 README/帮助中"五视图"表述冲突，需同步文案。

**S3（P0）隐形交互陷阱：整画布折叠、看不见的状态带筛选、grab 拖拽无效、fold tooltip 显示 "none"**
- 症状：点空白收起重置上下文；点"空气"改筛选；拖拽什么都不发生；悬停折叠按钮提示"状态筛选"。
- 根因：`expTap` r=296 `pointer-events:all`（`constellation.js:493-495`）；状态带 `stroke-width:30` 透明命中（`:514,527,540`）；拖拽只设 `data-dragging`（`:1944-1973`）；`tipContent` 顺序 + app 级 `data-status-filter="none"`（`:1654-1663`，`constellation.html:286`）。
- 证据：实测点击 (856,673) → collapsed；点击 (900,700) → 筛选"当前不可判定 1"；hover → `"none / 状态筛选（按 state.S） / 点击筛选"`；截图 `10/17/23`。
- 修复：删整画布折叠与隐形状态带（或把带做成可见；折叠只留显式按钮）；tooltip 先判 fold；要么实现平移要么去掉 grab。
- 风险：低；删隐形带会少一个快捷方式，但可换来可预测性。

**S4（P1）跨视图上下文泄漏与不可逆导航**
- 症状：切到证据视图后卷宗仍打开、filter chip 仍显示、family pill 仍 pressed，但画布不受筛选影响；Esc 从任何视图回星座，没有"返回上一视图"；选中/视图/筛选都不在 URL。
- 根因：`setView` 不关卷宗、不清筛选、不记录 history（`constellation.js:1329-1381`）；Esc 固定 `setView("constellation")`（`:1843-1845`）；全文无 `location/history/hash`。
- 证据：实测 `after -> evidence: {open:true, selected:h14.task.f26..., view:evidence}`；`task` 视图 `nodes:47` + `chip:"筛选 craft 5"`；截图 `18/19`。
- 修复：视图切换关闭卷宗或做跨视图选中同步；筛选按视图作用域；加 view/selection hash。
- 风险：低-中；跨视图 id 映射需先定（见 §8 接线后）。

**S5（P1）健康/风险/可信度不可见，且两处指标会误导**
- 症状：`oracle.status=match`、`clusters[1].critical=true / authority:insufficient`、`state_counts`、唯一 `authority:none`（f35）全部不出现；同时 `V suspect(1)` 与 12 个 suspect、`evidence 44/44` 与 12 个 suspect 并置，产生"只有 1 个问题/证据齐全"的错觉。
- 根因：UI 只取 `D.state` 聚合（`constellation.js:290-291`）与 `evidence_present`（`:292-293`）；不读 `oracle/clusters/state_counts`（全文 0 命中）。
- 证据：数据统计 + 截图 `01`；`oracle`/`clusters` 字段见 §4.1。
- 修复：顶部健康条显示 32/11/1 + oracle match + 关键簇 + 快照年龄 + "下一步"；把 `suspect(1)` 改成"12 个 V=suspect（1 条 open 条件）"之类可解释文案；evidence 改成"有引用 44/44 · 已独立验证 32/44"。
- 风险：低；需与 producer 确认 `(k)` 语义，不能自行解释。

### 高杠杆改进

| ID | 改进 | 级别 | 为什么高杠杆 |
|---|---|---|---|
| I1 | **桌面常驻"未闭合清单"（11 open + 1 unknown）**，按风险排序，与地图双向高亮；标签预算同步改为"全部 open+unknown" | P1 | 一次改动同时解决 S1 与 Q3/Q5；复用已有 roster 代码与数据，不动契约 |
| I2 | **视图诚实化**：每个视图实现最小语义编码（state 颜色、owner 分组、time 轴），否则只保留已实现的视图并显式标"原型/未接线"；legend 只列实际使用的通道 | P1 | 直接消除"5 视图"的虚假承诺与 9 条无效 legend |
| I3 | **交互去陷阱**：移除整画布折叠与隐形状态带；折叠只留显式控件；tooltip 先判 fold；grab 光标要么配平移要么删 | P1 | 低成本消除最危险的"点空白就变天"体验 |
| I4 | **上下文一致性 + 深链**：切视图关卷宗（或跨视图同步选中）；筛选按视图作用域；URL hash 记录 view/selected/filter | P2 | 解决 S4，刷新/分享不丢现场；后续接线可直接复用 |
| I5 | **顶部健康条 + 原始信息降级**：32/11/1 + oracle + critical cluster + snapshot age + 下一步；root hash/生成时间/文档根收进 details | P2 | 让 Q1/Q2/Q4/Q5 在首屏可答；只需现有字段 |

---

## 七、这是哪一层的问题？（契约/样张/实现）

**判断：主因是样张设计层（视觉语法与信息架构），其次是实现层（新增视图与交互），第三是契约/数据底座层（字段语义与判别力）。**

### 7.1 样张设计问题（最重）

- **证据（同构）**：页面坐标系/预算/文案与冻结样张逐项相同——`test_reports/f37/hsg/h14/e/sample/index.html:659-664`（`place(cap-undet,250,610)`、`place(capCore,500,350)`、`place(evidenceCap,500,662)`）与 `constellation.js:705-719` 一致；预算 `sample:679`（`>=1280?8:>=900?6:0`）与 `:726` 一致；中心文本压环、左下 detached 的 unknown 注释、8/13 标签、惰性 `active 0` 胶囊在样张截图 `30_sample_h14e_1440.png` 中已经存在。
- **反证**：移植时完全可以选择不逐字复制；所以"样张冻结"不是免责，而是说明**这些不是数据或后端口径造成的**，改视觉语法不需要动契约。
- 典型条目：S1 的标签预算、S3 的整画布折叠/隐形带、中心文本压环、unknown 注释错位、`clusters/active` 惰性胶囊、虚线外圈。

### 7.2 实现问题（第二）

- 新增的 viewbar/5 视图通用渲染、桌面隐藏 roster、卷宗截断、tooltip "none"、跨视图残留、48 个 SVG tab stop、无平移却 grab、HsgEntry 的硬编码与 iframe Esc 边界——这些**在样张里没有**（样张 `data-view-tab=0`、`viewbar=0`）。
- **反证**：其中 `viewKindFilter`、`lensGroups`、`renderViewFilters` 是有意设计而非疏忽，说明"通用 bands"是一个实现决策；但它只兑现了"能看节点/边"，没兑现视图名承诺。

### 7.3 契约/数据底座问题（第三，但关键）

- `views.*.color/impact/brightness/pulse/dashed` 有值无消费者；`evidence[]` 非判别（共享管线产物）；`state.V` 聚合 `(1)` 与成员级 12 不一致且无解释；`cluster.critical/critical_reasons` 与 `oracle` 无 UI 出口；`views.constellation` 46 nodes（含 2 cluster）与画布 44 members 的计数口径不同。
- **反证**：数据本身是诚实的（`unknown/open` 未被伪装；`oracle match`；无假闭合），星座页也不依赖 ViewGraph 就能正确分组；因此不是"错数据"，而是**契约没有为"优先级/风险/可信度/下一步"提供可消费字段**，视觉字段又与实际消费脱节。

### 7.4 结论

- 若只改实现（不碰样张语法）：能修 S2/S3(部分)/S4，但 S1 的"点云 + 8 标签"根因仍在。
- 若只改样张（不碰契约）：能修 S1/S3，并显著改善 Q2/Q3，但仍答不了"风险/可信度/下一步"（S5）。
- 真正闭合需要三层各一小步：**样张改信息架构（清单优先）+ 实现补交互与视图语义 + 契约补 priority/risk/trust 出口**。当前不建议只做配色/间距类打磨——问题不是"不好看"，是"读不出决策"。

---

## 八、约束：现在能改 vs 接线生产后才能改

### 8.1 现在就能改（静态 `real_snapshot.json` + 8779 + iframe；不动契约）

1. 标签：全部 open+unknown 必标；按风险排序；碰撞/leader 路由（`constellation.js:724-740`）。
2. 注释位置：把 `1 当前不可判定` 贴到灰点；中心文本移出点环或加纸底（`:698-722`）。
3. 删除整画布折叠与隐形状态带；或把状态带做成可见弧（`:480-540`）。
4. tooltip 顺序修复（`:1654-1663`）；`clusters 2` 改为不可点文本或真按钮（`constellation.html:63`）。
5. 桌面恢复 roster（`constellation.html:179,258`）；44 行可用现有渲染。
6. 切视图时关闭卷宗/清 chip，或做跨视图同步（`:1329-1381`）。
7. 卷宗截断字段加 `title` 或展开（`:1134-1137`）。
8. 健康条：`oracle`、`clusters.critical_reasons`、`state_counts`、`generated_at` 年龄都在当前 JSON 里，无需改 producer。
9. `aria-pressed` → 选择语义；roving tabindex 把 48 个 tab stop 降到 2–3。
10. 帮助加焦点陷阱；加载态加文本/spinner。
11. 清理死代码：`ui/styles.css`（深色 H-10，`styles.css:1-20`，含 `.gem/.view-tab`）与 `src/{main,dom,layout,scene,state}.js` 已不被 `constellation.html` 加载（`index.html:6` 只做跳转）。

### 8.2 接线生产后才能改（或需契约/共享面流程）

1. **live 刷新**：当前只能"重跑 producer + 刷新"（`constellation.js:1271`）；事件流/推送需模块0 通道（共享面）。
2. **跨视图同一对象**：`views.*` 用 `anchor:h14.task.x@3`，星座用 `h14.task.x`；要联动需先定 id 归一/映射（producer 契约）。
3. **深链**：需要 view/selection/filter 路由与宿主（cherry）接收；现在无 `location/history`。
4. **文档/证据内嵌查看**：现在是新窗打开 raw `.md`（`:1139-1170`）；内嵌需渲染器与权限。
5. **HsgEntry 生产化**：硬编码 `http://127.0.0.1:8779/`（`HsgEntry.tsx:25`）需端口发现/打包内页面；iframe→组件化；Esc 跨 iframe 需 postMessage（`:63-70`）。
6. **多 scope / 权限 / 1e6 规模**：当前只 `f37/homura-s-gun` 44 条；大数据需虚拟化与新的布局语法（不是调 CSS）。
7. **priority/risk/next-action 字段**：若作为公共契约新增，走 s0601；不能由前端猜。

---

## 九、附录：探针记录与证据

### 9.1 探针环境

- 页面：`http://127.0.0.1:8779/`（serve.py 302 → `constellation.html`），快照 `ui/data/real_snapshot.json`，`no-store`。
- 浏览器：Playwright Chromium headless；视口 1440×900 / 1024×768 / 760×900；未启 Electron、未改 dev、未改设置。
- 只读性：所有点击都在临时 headless 页面内，刷新即复原；未写 localStorage；未触碰 8779 以外服务（5231 只 GET）。

### 9.2 关键行为回读（原始观察）

| 操作 | 观察 |
|---|---|
| 点 (900,700) 空白 | `statusFilter=当前不可判定`, `chip="筛选 当前不可判定 1"`（命中隐形 r=232 带） |
| 点 (856,673)（SVG 620,500） | `foldState: expanded → collapsed`（命中整画布折叠） |
| 点 (200,800) 画布内、r=296 之外 | 无变化（确认 r=296 之外不折叠） |
| hover 折叠圆圈 | tooltip `none / 状态筛选（按 state.S） / 点击筛选` |
| 族 craft 后切 task | `chipHidden=false, chip="筛选 craft 5"`, `nodes=47`, `famPressed=["craft"]` |
| 星座选 f26 后切 evidence | `dossier open=true`, `view=evidence`, `selected=h14.task.f26-mode-switch-system` |
| Esc（evidence） | 第 1 次关卷宗；第 2 次强制回 constellation（无 history） |
| 帮助 Tab×4 | `helpClose → BODY → foldBtn → helpBtn → fam-btn`（无焦点陷阱） |
| 1024 宽 | 6 个标签；roster `display:none` |
| 760 宽 | roster `flex`（588px 高），map 210px 高，标签 **0** |
| 加载中（人为延迟 4s） | 空壳：只有标题/族栏/视图栏/空图表 + `members`（无数字、无加载提示） |
| 快照 404/abort | 红条 + 卡片"无法加载真实快照" + producer 命令（错误态 ✓） |
| 5231/#/agents（无 preload） | `ipcRenderer` 报错，`body.innerText=""`，0 trigger/0 overlay → live 判 UNDECIDABLE |

### 9.3 截图清单（`test_reports/f37/hsg/constellation_design/screens/`）

`01_first_screen_1440.png`、`02_help.png`、`03_status_filter_open.png`、`04_family_craft.png`、`05_view_task.png`、`06_view_evidence.png`、`10_after_bg_click.png`、`11_dossier_open.png`、`12_dossier_gem.png`、`13_view_responsibility.png`、`14_1024_constellation.png`、`15_760.png`、`17_collapsed.png`、`18_task_with_stale_filter.png`、`19_evidence_with_stale_dossier.png`、`20_dev5231_agents.png`（空白）、`21_loading.png`、`22_error.png`、`23_fold_tooltip.png`、`30_sample_h14e_1440.png`（冻结样张对照）。

### 9.4 未闭合项 / 声明边界

- HsgEntry overlay 的 **live** 行为（iframe 内 Esc、焦点、8779 可达性）未在 Electron 内验证 → `UNDECIDABLE`；本报告只对结构与源码负责。
- 未做像素级/色值对比，不评价"好看"；所有视觉判断均绑定截图中的可复核现象（重叠、截断、缺失标签、空白命中）。
- 未审计 producer 算法与 `core/**`；`state.V` 的 `(k)` 语义未裁决，报告中只指出"不可解释/易误读"，不判定数据错。
- 未审计 `ui/src/{scene,layout,main,dom,state}.js` 的功能正确性（它们不在产品页加载链上）；仅登记为死代码/旧 H-10 入口。
