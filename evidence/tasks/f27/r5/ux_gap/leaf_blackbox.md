# L-BLACKBOX · 黑盒交互模式提取 → 集群树适配建议

- 角色：f27 R5 UX-gap 组下 READ-ONLY 研究叶；未启动 dev/核/桥/浏览器，未改任何产品代码。
- 证据级别：**全部为静态源码阅读**（文件+行号）。凡"运行期观感"类结论一律标 `未证实`。
- 只读文件：`modules/模块10_黑盒真相感知/src/ui/*`、`cherry-studio-v1.9/.../agents/blackboxHost.ts`、`.../components/ClusterTree*.tsx`、`cherry-studio-v1.9/src/renderer/src/services/subagent/clusterTree.ts`。
- 生产侧（集群树）引用仅用于对照，不构成对 R5 现有实现的判定。

---

## 1. Blackbox interaction pattern (exact, anchored)

### a) 开 / 关模型 = 自由浮窗（非 Modal / 非 Drawer / 非全屏），开合不同源

| 项 | 事实 | 锚点 |
|---|---|---|
| 形态 | `**自由浮窗**（fixed 定位 + 顶栏拖拽 + 视口钳制，跨开合位置由宿主持有），非 Drawer / 非 Modal；720×480，FULL 可切全窗；收起 = ✕ / Esc（「点击面板外关闭」已按人类指令移除——面板须可在运行会话的同时保持可见）` | `BlackboxPanel.tsx:5-8` |
| 打开触发 | 点击常驻生命链（44px 链）→ `onOpenPanel` | `BlackboxChain.tsx:47-48, 156`；`BlackboxCorner.tsx:41-42`（`点击链 → 打开面板`） |
| 打开不是 toggle | `onOpenPanel: () => setOpen(true)` —— 点击只置真，**不承担关闭** | `blackboxHost.ts:287` |
| 关闭路径 ① | 顶栏 `✕` 按钮 | `BlackboxPanel.tsx:332-334` |
| 关闭路径 ② | `Escape`（document 级 keydown，无条件） | `BlackboxPanel.tsx:222-232` |
| 关闭路径 ③ | **故意不存在**：点击面板外 / 点击遮罩 | `BlackboxPanel.tsx:222-223`（`「点击面板外关闭」已按人类指令移除`）；变更档 `.trae/documents/20260920_模块10_启动演出与面板交互修复.md:85`（`移除「点击面板外关闭」`） |
| 关闭语义 | 关闭 = 卸载（`open=false` 不渲染）；同时 `setFull(false)` 复位全屏 | `blackboxHost.ts:290-319`、`297-308` |
| 崩溃隔离 | 关闭态 = 卸载 → 重开 = 全新实例；面板崩只立面板位 `OFFLINE` 墓碑，链不连坐 | `blackboxHost.ts:291-292`；`BlackboxGuard.tsx:19, 69-78, 101-104` |

### b) 层级 / 遮罩 / pointer-events

- 面板根：`zIndex: 1200`（`BlackboxPanel.tsx:239`）。
- **无 backdrop、无 body 压暗、无 pointer-events 屏蔽层**：`rootStyle` 只有面板自身（`BlackboxPanel.tsx:250-252`），整个文件不存在遮罩节点（无 `position:'fixed', inset:0` 的兄弟层，除 FULL 时面板自身 `inset:0`）。
- 悬浮详情层低于面板：链 tooltip `zIndex: 1000`（`BlackboxChain.tsx:185`）。
- 拖拽区逃逸：面板根与链都显式 `WebkitAppRegion: 'no-drag'`（`BlackboxPanel.tsx:247`、`BlackboxChain.tsx:120-121`）——宿主顶栏是窗口拖拽区，子元素必须声明脱离。
- **与集群树的层级冲突（实测静态值）**：黑盒面板 `1200` < 集群树浮层 `1250`（`ClusterTreeTrigger.tsx:527`）< 集群树全屏 `2000`（`ClusterTreeTrigger.tsx:577`）。两者同开时黑盒被压在其下。

### c) 拖拽

- 仅顶栏可拖，按钮区域排除：`if (e.target instanceof Element && e.target.closest('button')) return`（`BlackboxPanel.tsx:258`）。
- FULL 态禁用拖拽：`if (props.full || !props.onMove) return`（`BlackboxPanel.tsx:257`）；光标随之 `cursor: props.full ? 'default' : 'move'`（`BlackboxPanel.tsx:309`）。
- 事件驱动、零定时器：`mousedown → document mousemove/mouseup`，抬起即拆（`BlackboxPanel.tsx:263-279`）。
- 钳制：`FLOAT_MARGIN_PX = 8`、`FLOAT_TITLEBAR_SAFE_PX = 80`（`:80-81`）；`maxX = innerWidth - width - 8`、`maxY = innerHeight - 80`（`:264-267`），`clampFloat` 双向夹紧（`:88-90, 268-271`）。**注意**：`maxY` 只保证"顶栏留得住"，720×480 面板底部可越出视口下沿（设计如此，锚点即 264-267）。
- 位置持久性：**仅内存**（宿主 `useState`），无 `localStorage`/`sessionStorage`（全 `src/ui` 仅 `BlackboxCorner.tsx:58-70` 用 sessionStorage，且用途是"演出只演一次"守卫，非几何）。冷启动回默认位：`defaultFloatPos` = 右上角内缩 24px（`BlackboxPanel.tsx:83-86`）。

### d) 尺寸 / resize

- **固定 720×480**（`panelLayout.ts:16-18`）；无 resize 手柄、无 min/max、无尺寸持久化（全 `src/ui` 无 `resize` 相关实现）。
- 唯一的"尺寸模式"= FULL 切换：`position:'fixed', inset: 0`（`BlackboxPanel.tsx:250-252`）；FULL 下右侧栏固定 300px、左主列吃满（`panelLayout.ts:34`、`BlackboxPanel.tsx:345-347, 410`）。
- **fullscreen 与 resize 是两件事且只有一个开关**：`[FULL]/[POP]` 单按钮，标签随态翻转（`BlackboxPanel.tsx:329-331`）。
- 关闭时 `setFull(false)`（`blackboxHost.ts:305-308`）——全屏不跨开合记忆。

### e) 跨开合状态保留

| 状态 | 是否保留 | 锚点 |
|---|---|---|
| 浮窗位置 | ✅ 保留（宿主 state，跨开合记忆） | `blackboxHost.ts:113`、`112`（`浮窗位置…宿主持有 → 跨开合记忆`）、`:315-316` |
| 全屏态 | ❌ 关闭即复位 | `blackboxHost.ts:305-308` |
| 数据缓存 / 快照 | ✅ 保留（`PanelModel` 在宿主 `useMemo` 建一次，`open=false` 只卸载视图不销毁模型） | `blackboxHost.ts:114`、`:121-139`（订阅随开合存废，模型不重建） |
| 滚动位置 | 不适用（面板无滚动容器：C 区 `overflow:hidden` 且贴底，右栏各区 `overflow:hidden`） | `BlackboxPanel.tsx:372-385, 414, 461, 486` |
| 选中 tab / 筛选 | 不适用（**面板无 tab、无筛选控件**） | 全文无 tab/segmented 实现 |
| 相机 / zoom | 不适用（无画布） | — |

### f) 信息密度 / 一处一事实

- 顶栏只有真值读数：`BLACK BOX` + 实例标识（暗色小字，缺省不渲染）+ `已活 UPTIME` + `采于 hh:mm:ss` + （仅 >0 才出现）`待裁决 N` + `[FULL] [✕]`（`BlackboxPanel.tsx:312-334`；实例标识 `:313-320`；uptime `:321`；采于 `:322-324`；pending 条件渲染 `:326-328`；右侧用 `<span style={{flex:1}} />` 撑开 `:325`）。
- **无版本号、无副标题**：顶栏品牌仅 `BLACK BOX` 一词；版本类信息最多以 `instanceTag` 暗色小字出现（`:313-320`）。
- 每区标题右侧挂 `采于 HH:MM:SS`（as-of 自证），不另设全局时间条（`BlackboxPanel.tsx:209-211` + 各区传值 `:363, 398, 415, 465, 490`）。
- 去冗余是显式纪律：`① 去生产点冗余——治源 summary = ${type} ${decision}（orchestrator appendEvent），与行首 type 重复展示，呈现层剥掉前缀（数据面不动）`，实现为 `if (type !== '' && sum.startsWith(`${type} `)) sum = sum.slice(type.length + 1)`（`BlackboxPanel.tsx:139-149`）。
- 底带只放时间轴 + 出口：`TIMELINE` 全宽 + `[EXPORT]`（`BlackboxPanel.tsx:512-555`）。
- **黑盒自身仍有一处重复（诚实登记）**：`pendingCount` 同时出现在顶栏 `待裁决 N`（`:326-328`）与 E 区标题 `待你裁决 PENDING：N 件`（`:399`，判词源 `verdictCopy.ts:243-250`）。黑盒不是"零重复"的完美国度，只是重复量远小于当前集群树。
- 版式纪律：三级标题亮度严格递减（`panelLayout.ts:7-10, 45-53`）——层级靠亮度/面积，不靠字号堆砌。

### g) 键盘 / 焦点

- `Esc` = 关闭（document 级，`BlackboxPanel.tsx:224-232`）。
- **无 Tab 焦点陷阱、无 focus 归还、无打开时自动聚焦**：全文件无 `tabIndex`/`autoFocus`/`focus()` 调用（`BlackboxPanel.tsx` 560 行内）。
- 触发器本身**键盘不可达**：常驻链是 `<span ... onClick={props.onOpenPanel}>`，无 `role`/`tabIndex`/`onKeyDown`（`BlackboxChain.tsx:151-156`）——这是黑盒方案**弱于**生产（生产入口是真 `<button>`，`ClusterTreeTrigger.tsx:82-91`）的地方，不应照抄。

### h) 常驻角（BlackboxCorner）= 关闭后信息不消失

- 关闭面板后常驻的不是"按钮"而是一条**极简生命链**：5 个 4×4px 方块 + 6px 间距 + 1px 链线 = **总宽 44px**，热区再加 6px padding（`chainGeometry.ts:13-19`、`BlackboxChain.tsx:4-8`）。
- **链面零文字零数字**，全部释文进 hover tooltip（`BlackboxChain.tsx:9`）——因此不占顶栏空间、不喧哗，但"是否连着"这一事实始终可见。
- 可点性有承诺：`cursor: props.onOpenPanel ? 'pointer' : 'default'`（`BlackboxChain.tsx:119`）。
- 详情就地、不起浮层：hover 进入时**按需拉一次**快照组装 tooltip（`BlackboxChain.tsx:104-110`），tooltip 绝对定位在链下方（`:171-187`）。
- 演出面（`BlackboxBringup`）只在启动期活跃，且**收束后自动退场**、按 sessionStorage 守卫不重演（`BlackboxCorner.tsx:52-74, 125-149`）——即"炫技层"有生命周期，不常驻。
- 可见性驱动采样（不是采样驱动可见性）：tier③ 闸门用租约 OR（`visibilityGate.ts:18-27`；`blackboxHost.ts:87-95, 121-139`）。

### i) 归档 / tab / 分段控件

- **黑盒没有归档、没有 tab、没有分段控件**（`BlackboxPanel.tsx` 全文 5 个固定区 A–E + 底带，无 `activeTab`/`role="tab"`/分段索引）。
- 黑盒唯一的内容级"模式"是 **FULL ⇄ POP**：同一个面板表面在两种尺寸模式间切换，**不在其上再叠一层浮层**（`BlackboxPanel.tsx:329-331`、`:250-252`）。
- 结论（对投诉 1）：黑盒**没有可直接搬用的归档 UI**；但它有一条原则性证据——**同一时刻只有一个承载面**，不存在"浮层上再弹一个可收纳浮层"的双层结构。

---

## 2. Mechanism inventory table

| # | 机制 | file:line | 逐字证据 | 备注 |
|---|---|---|---|---|
| M1 | 自由浮窗（非 Modal/Drawer） | `BlackboxPanel.tsx:5-8` | `**自由浮窗**（fixed 定位 + 顶栏拖拽 + 视口钳制，跨开合位置由宿主持有），非 Drawer / 非 Modal` | 形态权威 = 融合稿 §6.1 + 2026-09-20 人类指令 |
| M2 | 固定层级、无遮罩 | `BlackboxPanel.tsx:239`、`:250-252` | `zIndex: 1200` / `position: 'fixed', left: floatPos.x, top: floatPos.y, width: L.widthPx, height: L.heightPx` | 无 backdrop、无压暗、无 pointer-events 屏障 |
| M3 | 顶栏拖拽、按钮排除 | `BlackboxPanel.tsx:256-280` | `if (e.target instanceof Element && e.target.closest('button')) return` | 事件驱动零定时器 |
| M4 | 视口钳制 | `BlackboxPanel.tsx:80-81, 264-271` | `FLOAT_MARGIN_PX = 8` / `maxY = ... window.innerHeight - FLOAT_TITLEBAR_SAFE_PX` | 只保顶栏可见 |
| M5 | 位置跨开合记忆（内存） | `blackboxHost.ts:112-113, 315-316` | `const [panelPos, setPanelPos] = useState<{ x: number; y: number } | null>(null)` | 无磁盘持久化 |
| M6 | FULL/POP 单按钮、标签随态 | `BlackboxPanel.tsx:329-331` | `{props.full ? 'POP' : 'FULL'}` | 全屏即尺寸模式 |
| M7 | 关闭 = ✕ / Esc，**无点击外** | `BlackboxPanel.tsx:222-232, 332-334` | `// 收起路径（2026-09-20 修订）：Esc（✕ 按钮在顶栏）。「点击面板外关闭」已按人类指令移除` | 面板须与运行会话并存 |
| M8 | 打开 ≠ toggle | `blackboxHost.ts:287` | `onOpenPanel: () => setOpen(true)` | 触发器只开不关 |
| M9 | 关闭 = 卸载视图、复位全屏 | `blackboxHost.ts:297-308` | `setOpen(false)` / `setFull(false)` | 数据模型不销毁（`:114`） |
| M10 | 崩溃隔离（Guard 墓碑） | `blackboxHost.ts:291-292`；`BlackboxGuard.tsx:101-104` | `面板崩 → 仅面板位立 OFFLINE 墓碑（链不受连坐）` | 爆炸半径锁在面板 |
| M11 | 常驻角 = 44px 零文字链 | `chainGeometry.ts:13-19`；`BlackboxChain.tsx:4-9` | `NODE_SIZE_PX = 4` / `链总宽 = 5×4 + 4×6 = 44px` / `链面零文字零数字` | 关闭后事实仍可见 |
| M12 | hover 一次性取数 + 就地 tooltip | `BlackboxChain.tsx:104-110, 171-187` | `props.loadTooltip().then(setTip).catch(() => setTip(null))` | 非周期、失败静默 |
| M13 | 可点性光标承诺 | `BlackboxChain.tsx:119` | `cursor: props.onOpenPanel ? 'pointer' : 'default'` | 是否能点一眼可见 |
| M14 | 行级 `title` 就地详情 | `BlackboxPanel.tsx:420-425, 474, 498` | `title={... \n enabledWhen: ... \n 探于 hh:mm:ss}` | 详情不另起浮层 |
| M15 | 同义前缀剥除（去冗余） | `BlackboxPanel.tsx:139-149` | `与行首 type 重复展示，呈现层剥掉前缀（数据面不动）` | 一条事实只渲染一次 |
| M16 | 每区独立 as-of | `BlackboxPanel.tsx:209-211` | `{`${TIMESTAMP_LABEL.capturedAt} ${fmtClock(props.asOfMs)}`}` | 不用全局时间条 |
| M17 | 诚实空态 | `BlackboxPanel.tsx:337-341` | `尚无快照（blackbox 数据面未就绪；本面板零填充假数据）` | 不补假数据 |
| M18 | 贴底不裁剪的事件流 | `BlackboxPanel.tsx:348-356, 372-385` | `flex: '0 0 auto'` + `justifyContent: 'flex-end'` | 长列表不用滚动条 |
| M19 | 租约式可见性闸门（OR） | `visibilityGate.ts:18-27, 29-70` | `闸门真值 = 各租约的 OR；IPC 仅在 OR 翻转时发出` | 开合驱动采样 |
| M20 | 零周期动画（静止即证据） | `BlackboxPanel.tsx:19`；`ui/index.ts:13-16` | `周期动画/装饰性元素零引入（§7.2）` | 与"背景动效"立场相反 |
| M21 | 三级亮度而非字号堆层级 | `panelLayout.ts:7-10, 45-53` | `左主列（#E8E4D0，α=1.0）> 右侧栏（α=.55）> 底横带（α=.40）` | 机械断言对象 |
| M22 | 无 resize（缺席） | `BlackboxPanel.tsx:250-252`；`panelLayout.ts:14-43` | 固定 `widthPx: 720` / `heightPx: 480` | **无 min/max、无手柄、无持久化** |
| M23 | 无焦点管理（缺席） | `BlackboxPanel.tsx` 全文 | 无 `tabIndex`/`autoFocus`/`focus()` | Tab 陷阱、focus 归还均无 |
| M24 | 触发器键盘不可达（缺陷） | `BlackboxChain.tsx:151-156` | `<span ... onClick={props.onOpenPanel}>`（无 role/tabIndex/onKeyDown） | 该点**不要**照抄 |

---

## 3. Transfer / non-transfer analysis

### 3.1 可直接迁移（有明确理由）

1. **M7 + M2：明确关闭路径 + 无遮罩**。黑盒的关闭语义是"我不想看了"，而"点空白处"会误关——这与集群树的诉求一致（人要在看树的同时读会话）。迁移：集群树面板保留 `✕` + `Esc`，**移除任何"点外面就关"的隐式路径**（当前生产代码中未发现点外关闭，属"保持不引入"）。
2. **M8/M9：开合分离 + 关闭即复位模式**。"打开"与"关闭"由不同控件承担，关闭时把全屏态复位——直接解决投诉 3 的"取消全屏反人类"（状态残留问题）。
3. **M11 + M13：关闭后仍有常驻摘要，且摘要可点有光标承诺**。这直接对冲投诉 6——"收起/展开"之所以零意义，是因为它把画布变空却什么都没换来；黑盒的做法是"关掉大面，留一条 44px 的真实摘要"。
4. **M14 + M12：hover 就地出详情、一次取数**。投诉 11 的"悬停根本没有"需要一个**看得见**的悬停结果；黑盒 hover 有 tooltip（本地组装、单次拉取、失败静默），不依赖常驻浮层。
5. **M15 + M16：一处一事实**。可直接用于投诉 8（总节点/委派/求解器三处同数）——黑盒的纪律是"渲染层剥冗余，数据面不动"。
6. **M17：诚实空态**（数据未就绪就说未就绪）。可迁移到归档空态/历史空态（生产已有类似文案，`ClusterTreeArchive.tsx:263, 316`）。
7. **M10：面板崩不连坐触发面**。集群树面板是全屏大组件，崩溃概率不低；黑盒的两级 Guard（链 / 面板）是可迁移的隔离形状（`blackboxHost.ts:326-333` 外层 + `:291-319` 内层）。
8. **M6 的"标签随态翻转"**：全屏按钮必须写 `退出全屏` 而不是永远写 `全屏`（生产现状见 §3.3）。

### 3.2 不可直接迁移（形态不同，硬搬会坏）

1. **M22 固定 720×480 / 无 resize**：黑盒是"报告面板"，一张固定版式的纸；集群树是空间画布（相机、缩放、标签层、卡片），固定小尺寸会直接杀死可用性。**不可迁移**。
2. **M18 无滚动 + 贴底事件流**：只适用于 append-only 事件流，不适用于可交互拓扑。
3. **M23 无焦点管理**：黑盒是"只读监视器"，无输入控件，所以没做 Tab 陷阱也无碍；集群树有按钮、卡片、归档行，**必须**做焦点归还（Esc 关闭后焦点回入口按钮），否则只学到黑盒的缺陷。
4. **M20 零装饰动画**：黑盒是"观测域"，其红线是 `一像素一真相 / 动即真动`，所以拒绝一切装饰动效；集群树是空间/氛围视图，人类明确要"背景动效"。**不迁移**，但可迁移其内核：**动效必须有真实驱动（running 才动）**。
5. **M24 `<span onClick>` 触发器**：黑盒这里是技术债，生产入口已是 `<button aria-expanded aria-pressed>`（`ClusterTreeTrigger.tsx:82-91`），**保持生产更优的写法**。
6. **单层 Esc**：黑盒只有"关面板"一层，所以 `Esc = 关`。集群树已有分层 Esc（确认条 → 卡片 → 聚焦 → 全屏，`ClusterTreeCanvas.tsx:573-594`），黑盒无此证据，**不适用**。

### 3.3 生产侧对照（仅用于说明投诉的代码根据）

| 投诉 | 生产代码根据（file:line · 逐字） | 说明 |
|---|---|---|
| 1 归档弹层、再点归档才收 | `ClusterTreePanel.tsx:146-165`：`onClick={() => setArchiveOpen((open) => !open)}` + `{archiveOpen ? (<ArchiveInline ...>`；`ClusterTreePanel.tsx:278-290`：`position: absolute; ... bottom: 6px; z-index: 7; max-height: 240px` | 归档是**覆盖画布底部的浮层**，开与关都只能点同一个 chip；Canvas 的 Esc 分层不处理归档（`ClusterTreeCanvas.tsx:573-594`），归档层自身也无关闭按钮 |
| 1' 两个归档入口互相遮蔽 | `ClusterTreeHud.tsx:237-240`：`[data-gov-dock-toggle], [data-cluster-archive-toggle] { display: none; }`；顶栏"归档"scene 经 `clickPanelToggle('[data-cluster-archive-toggle]')` 代理（`ClusterTreeHud.tsx:284-291`） | 面板里的归档 chip 被 CSS 隐藏，真正可点的是顶栏"归档"；人看到"点归档 → 弹出，再点归档 → 收起"实为**绕了两层控件** |
| 2 "集群/大宽度"是样张按钮 | `ClusterTreeHud.tsx:292-307`：`非集群` / `大宽度` 均 `disabled` + `title="样张演示场景…不伪造"` | 已在 R5 处理为 disabled，但**仍占位可按**（人看得到却点不动 = 噪音） |
| 3 全屏/取消全屏反人类 | `ClusterTreeTrigger.tsx:374-379`：`R5 视觉还原：打开集群树即进入 V10.3 全屏视图` + `useEffect(() => { setClusterFs(true); ... })`；`ClusterTreeHud.tsx:310-318`：可见文案恒为 `全屏`（仅 `title` 随态变 `退出全屏`）；全屏态由 `body[data-fs]` → `position:fixed; inset:0; z-index:2000`（`ClusterTreeTrigger.tsx:562-579`） | **默认就全屏**（没有"浮窗"起步），退出入口文案不变、且 Esc 只有在"无选中/无相机栈"时才退全屏（`ClusterTreeCanvas.tsx:586-590`）→ 人点几次都退不出来 |
| 5 左上角"集群树 · V10.3" | `ClusterTreeHud.tsx:278`：`<BrandSub>集群树 · V10.3 收敛</BrandSub>`（≤620px 被 CSS 隐藏，`:657-659`） | 用户面出现内部版本号；黑盒顶栏无版本号（`BlackboxPanel.tsx:312`） |
| 6 右下角"收起/展开"零意义 | `ClusterTreeIso.tsx:120`：`const [dismissed, setDismissed] = useState(false)`；`:201`：`{dismissed ? null : (<ClusterTreeCanvas .../>)}`；`:215-221` 按钮仍在 | "收起"= 把整个画布从 DOM 删掉，只留两条 bar；**没有任何替代承载** → 零信息收益 |
| 8 求解器/总节点/委派 | `ClusterTreeHud.tsx:531`：`{`求解器 = 主会话根 · ${scopedTotal} 子代理`}`；`:527-529`：`{`总节点 ${scopedTotal}`}`；`:349`/`:525`：`${meta.delegates} 委派`；`ClusterTreeHud.tsx:112-122`：`delegates: Math.max(0, vm.order.length - 1)`；`clusterTree.ts:378-381`（stats.total 跳过 root）与 `:406-410`（同） | **三处同数**：`stats.total === order.length - 1 === meta.delegates`（治理剔除时三者同时重算，`ClusterTreeIso.tsx:69-96` 与 `clusterTree.ts:396-412` 口径一致）→ 确为同一事实的三种写法 |
| 10 背景动效没看到 | `ClusterTreeCanvas.tsx:787`：`const motionActive = !reduced && !staticScene && runningNodes.length > 0`；`:791`：`const bgLive = motionActive`；`:828`：`{bgLive ? <BackgroundFx /> : null}` | **实现存在，但被三重门控**（无 running / `prefers-reduced-motion` / 静态场景时整层不挂载）。人的"没看到"与代码不矛盾 |
| 11 点击不好使 / 悬停没有 | 点击：`ClusterTreeCanvas.tsx:628-631`（`if (performance.now() - lastDragAtRef.current < 250) return`，拖拽后 250ms 内点击被吞）；悬停：`:226-227` `onMouseEnter={() => onHover(node.id)}` → `:597-610` 140ms 迟滞 → 只喂给标签层 `:924` | 两条链路**都存在**；"没有"更可能是观感问题：hover 只改标签层，无 tooltip/无光标/无节点高亮承诺（对比黑盒 M12/M13） |

---

## 4. Behavior spec recommendation for cluster tree

> 原则：**借机制不借形态**。黑盒的可迁移点是"开合语义、单承载面、一处一事实、就地详情、关闭后仍有摘要"；不是"720×480"。

| # | 交互 | 黑盒行为（锚点） | 集群树建议 | 理由 |
|---|---|---|---|---|
| R1 | 归档入口（投诉 1） | 无归档 UI；唯一内容级切换是 **FULL ⇄ POP 同一表面**（`BlackboxPanel.tsx:329-331, 250-252`） | **改成顶栏分段控件 `当前 \| 归档`**（同一画布区域切换内容，不叠浮层）；归档态下画布区显示 `ClusterTreeArchiveView`（复用现有组件，`ClusterTreeArchive.tsx:177-322`）；切回"当前"即收起，`Esc` 亦收起，**不再要求"再点归档"** | 黑盒的直接证据是"同一时刻只有一个承载面"；当前生产是"画布 + 画布上浮层"（`ClusterTreePanel.tsx:156-165, 278-290`），违反单表面原则。分段控件本身**无黑盒直接证据**（见 §5），属形态建议 |
| R2 | 归档条位置 | 顶栏承载所有模式切换（`BlackboxPanel.tsx:297-335`） | 归档/治理开关**全部并入顶栏分段**，删除画布内的绝对定位 chip 条（`ClusterTreePanel.tsx:249-254` 的 `top:52px; left:7px`）与隐藏规则（`ClusterTreeHud.tsx:237-240`） | 消除"两个归档入口 + CSS 隐藏其一"的绕行 |
| R3 | 打开模型（投诉 3） | 打开 = 浮窗（`BlackboxPanel.tsx:5-8`）；不默认全屏 | **默认开 760px 浮窗**（即 `ClusterTreeTrigger.tsx:516-536` 的既有 `panelPosition`），删除 `useEffect(() => { setClusterFs(true) })`（`ClusterTreeTrigger.tsx:376-379`） | 默认全屏不可逆、无处可退；黑盒给出的是"小窗起步，需要时才放大" |
| R4 | 全屏切换（投诉 3） | 单按钮、标签随态翻转 `FULL/POP`（`BlackboxPanel.tsx:329-331`）；全屏时禁用拖拽（`:257`）；关闭复位全屏（`blackboxHost.ts:305-308`） | 全屏按钮**可见文案随态**：`全屏` ⇄ `退出全屏`（当前恒为 `全屏`，`ClusterTreeHud.tsx:310-318`）；全屏下隐藏窗口拖拽手柄；`Esc` 先退全屏（保持既有分层 `ClusterTreeCanvas.tsx:586-590`，但**去掉"必须先取消选中/退相机栈"的前置**——这是"退不出全屏"的机制原因） | 人无法从"全屏"二字读出"点它=退出"；状态残留会让下次打开仍在全屏 |
| R5 | 关闭 | `✕` + `Esc`，无点外关闭（`BlackboxPanel.tsx:222-232, 332-334`；`blackboxHost.ts:305-308`） | 保留顶栏 `✕` + `Esc`；**新增**：`Esc` 的最外层 = 关面板（当前最外层是退全屏，再按一次才…） | 语义阶梯要能被穷尽；黑盒的"关闭是显式动作"避免误关 |
| R6 | 收起/展开（投诉 6） | **不存在此交互**；关闭后由 44px 常驻链承担摘要（`chainGeometry.ts:17`、`BlackboxChain.tsx:4-9`） | **删除**底栏 `收起/展开`（`ClusterTreeHud.tsx:547-549` + `ClusterTreeIso.tsx:201`）；改为"入口按钮关闭面板"，关闭后入口按钮**保留运行态摘要**（呼吸点 + 运行计数，`ClusterTreeTrigger.tsx:84-95` 已有 `data-cluster-tree-breathing`，只需把计数带上） | "收起"把画布删空属纯损失；黑盒的证据是"缩小承载面但保留事实" |
| R7 | 回合跳转（投诉 6 后半） | 无回合概念（黑盒只有 5 分钟时间桶，`panelLayout.ts:64-67`） | 归档分段内的历史行**整行可点 = 跳到该回合**（`ClusterTreeArchive.tsx:275-285` 已有 `data-archive-row-toggle` 行头，当前只做展开）；不要另设"收起/展开" | **无黑盒证据**；用生产既有归档行承载，避免新增控件 |
| R8 | 标题 chrome（投诉 5） | 顶栏只有 `BLACK BOX` + 真值读数，无版本号（`BlackboxPanel.tsx:312-324`） | 删除 `<BrandSub>集群树 · V10.3 收敛</BrandSub>`（`ClusterTreeHud.tsx:278`）；保留品牌主词一处，版本信息移出用户面 | 版本号对用户零信息量；黑盒的顶栏每个字都是"当下事实" |
| R9 | 求解器/总节点/委派（投诉 8） | 去冗余纪律（`BlackboxPanel.tsx:139-149`）；每事实只落一处 | **三选一**：保留 `总节点 N`（`ClusterTreeHud.tsx:527-529`），删除 `求解器 = 主会话根 · N 子代理`（`:531`）与"规模"里的 `N 委派`（`:349`/`:525`，与 `总节点` 恒等：`clusterTree.ts:378-381` vs `ClusterTreeHud.tsx:121`）；"求解器=主会话"这一**关系**已有画布根节点的 `SOLVER` 视觉与 `data-cluster-solver`（`ClusterTreeCanvas.tsx:211`），无需再写一遍 | 同数三次出现 = 噪音；黑盒证明"同义前缀可在呈现层剥掉，不改数据" |
| R10 | 悬停（投诉 11） | cursor 承诺（`BlackboxChain.tsx:119`）+ 就地 tooltip（`:171-187`）+ 行级 `title`（`BlackboxPanel.tsx:420-425`） | 节点 hover 必须有**可见产物**：至少 `title`（节点已有，`ClusterTreeCanvas.tsx:223`）+ 光标 `pointer` + 节点轮廓高亮（当前 hover 只喂标签层 `:924`，立方体本身无反馈） | 生产 hover 链路存在但"看不见"；黑盒的 hover 有明确产出（tooltip）与明确的鼠标形态 |
| R11 | 点击（投诉 11） | 点击 = 单一明确动作（链 → 开面板），且 `cursor` 先告知 | 保留"点击 = 选中 + 聚焦 + 开卡"（`ClusterTreePanel.tsx:122-125`）；**缩短/取消拖拽后点击抑制**（`ClusterTreeCanvas.tsx:630-631` 的 250ms 窗口会吞掉"拖完马上点"的正常意图）→ 改为"仅抑制产生该次拖拽的同一 pointer 序列"，不设时间窗 | 黑盒无画布拖拽，**无直接证据**；此处是生产缺陷修复建议（见 §6 待验） |
| R12 | 背景动效（投诉 10） | 立场相反：`周期动画/装饰性元素零引入`（`BlackboxPanel.tsx:19`） | **不迁移黑盒立场**；现状是"有实现但被门控"（`ClusterTreeCanvas.tsx:787-828`）。若人要"一直看得见"，需把门控从 `runningNodes.length > 0` 解耦（或提供"氛围常开"）；此为人因取舍，**呈人类裁决** | 黑盒是观测域（动=真相），集群树是空间视图（动=氛围）；两者红线不同 |
| R13 | 层级 | 面板 `1200`、tooltip `1000`（`BlackboxPanel.tsx:239`、`BlackboxChain.tsx:185`） | 统一 z 阶梯：黑盒面板应 ≥ 集群树浮层（现 1200 < 1250，见 §1b），建议 `chain 1000 < blackbox 1200 < cluster 1250 < fullscreen 2000 < close 2100` | 现状两面板同开时黑盒被遮 |
| R14 | 崩溃隔离 | 两级 Guard（`blackboxHost.ts:291-292, 326-333`） | 集群树面板包一层 Guard：面板崩 → 画布位立墓碑 + 可重挂；不拖垮 AgentNavbar | 全屏大组件崩溃代价高 |
| R15 | 空态 | `尚无快照（…本面板零填充假数据）`（`BlackboxPanel.tsx:337-341`） | 归档无历史 / 无 running 时沿用既有诚实空态（`ClusterTreeArchive.tsx:263, 316`）；**不要**用"样张 disabled 按钮"充当空态（`ClusterTreeHud.tsx:292-307`） | 样张按钮占位 = 可见但不可用 = 噪音 |

**对投诉 1 的明确结论**：黑盒**没有**归档/分段控件可直接抄（§5），但"归档应是**标签/分段**而不是弹层"这一方向与黑盒的**单承载面**原则一致；建议按 R1 落到"顶栏分段 `当前 | 归档` + 同区域内容切换"，并以 `Esc`/`✕` 为统一出口，彻底去掉"再点归档才收"。

---

## 5. Evidence gaps（黑盒无法回答的项）

| 项 | 结论 | 依据 |
|---|---|---|
| 归档 UI（标签 / 分段控件 / 历史列表） | **no evidence in blackbox** | `BlackboxPanel.tsx` 无 tab/segmented/历史结构；黑盒"历史"只有 5 分钟 TIMELINE 桶（`panelLayout.ts:64-67`） |
| 回合（turn）概念与"跳到对应回合" | **no evidence in blackbox** | 全模块无 turn 模型；黑盒只有会话（B 区 `SESSION RING`，`BlackboxPanel.tsx:459-479`）与事件 seq |
| 多级 Esc 语义栈 | **no evidence in blackbox**（只有单层"关面板"） | `BlackboxPanel.tsx:224-232` 唯一一层；分层 Esc 只存在于生产（`ClusterTreeCanvas.tsx:573-594`） |
| 面板 resize（手柄 / min / max / 尺寸持久化） | **no evidence in blackbox**（明确不存在） | `BlackboxPanel.tsx:250-252`、`panelLayout.ts:14-43`；全 `src/ui` 无 resize |
| 几何持久化到磁盘（重启后仍在原位） | **no evidence in blackbox**（仅内存） | `blackboxHost.ts:113`；无 localStorage |
| Tab 焦点陷阱 / focus 归还 | **no evidence in blackbox**（未实现） | `BlackboxPanel.tsx` 无 tabIndex/autoFocus/focus() |
| 画布类手势（拖拽平移、滚轮缩放、拖拽后点击抑制） | **no evidence in blackbox**（黑盒拖的是窗口，不是内容） | `BlackboxPanel.tsx:256-280` 仅窗口拖拽 |
| 空间视图的 hover 预览形态（节点 tooltip） | **弱证据**：黑盒 hover 是"固定 44px 条 + 文本 tooltip"，非画布节点预览 | `BlackboxChain.tsx:171-187` |
| 装饰性/氛围动效策略 | **反向证据**：黑盒明确禁止（`BlackboxPanel.tsx:19`），不构成"背景动效应怎么做"的依据 | 同上 |
| 黑盒运行期真实观感（tooltip 是否易读、拖拽是否跟手） | **未证实**（本次只读源码，未起 dev/Cherry，符合任务约束） | — |
| 生产侧"点击不好使"的真实根因 | **未证实**（两条链路在代码上均存在：`ClusterTreeCanvas.tsx:224` 点击、`:226-227` 悬停；250ms 抑制窗口是**可疑点**而非已证因） | 同上 |
| 生产侧"背景动效没看到"是否因门控 | **代码事实**：`motionActive` 三重门控（`ClusterTreeCanvas.tsx:787`）；**人当时处于哪一分支未证实** | 同上 |
| 黑盒是否曾按人类意见迭代过"全屏" | **仅有文档痕迹**：变更档 `20260920_模块10_启动演出与面板交互修复.md` 记录"移除点击外关闭 / FULL 保留"；无"全屏被投诉"记录 | `.trae/documents/20260920_模块10_启动演出与面板交互修复.md:83-86` |
