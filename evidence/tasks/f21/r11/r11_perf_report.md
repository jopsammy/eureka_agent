# F21 R11 调研报告：#6 搜索逐键整机卡 / #7 会话改动等半天+重开重等

> 性质：只读调研（代码考古 + 既有证据复算 + 纯静态推理）。零产品码改动、零进程 spawn、未触运行实例。
> 方法：popper-sword-coding 六步骨架的观测面设计阶段（本轮只定位、不注入；注入/复现归修复批）。
> 输入证据：`test_reports/f21/r10/m3_a_search/measurement_rg.json`、`m3_c/live_search.json`、`m4_c/live_m4c_s.json`。
> 环境：人类体感来自**基线长对话实例**（消息量大、IDE 面板常开）；既有活验均在**隔离实例**（dev-300）上测——两者机器负载与 store 事件密度根本不同，这是「活验绿而人类仍卡」的第一层解释。

---

## 案1（#6）：搜索「一输入就整个 IDE 卡」

### 1.1 完整链路（键入一个字符 → 结果呈现）

| 步 | 位置 | 行为 |
|---|---|---|
| 1 | `modules/模块8_IDE协同面/src/IdeSearchBar.tsx:133` | 键入 → `setPattern`（本地 state，组件自身重渲） |
| 2 | `IdeSearchBar.tsx:84-120` | 防抖 **300ms**（`setTimeout`，deps=`[pattern, rootsKey]`；roots 值键 join 防引用抖动）；每键 clearTimeout+重设 |
| 3 | `IdeSearchBar.tsx:100` | 300ms 停顿后 `Promise.allSettled(roots.map(root => onSearchRef.current(root, trimmed)))` —— **每个 root 各发一笔 IPC**（fan-out） |
| 4 | `IdePanel.tsx:716` | `onSearch=(root,pattern)=>idePanelApi().search(root,pattern,{maxHits:200})`（行内箭头；经 `onSearchRef` 收口 IdeSearchBar.tsx:75-78，M3-A 修复确认完好） |
| 5 | `cherry-studio-v1.9/src/main/services/idepanel/idePanelIpc.ts:410-435` | `IdePanel_Search` handler：stat root → 直调 `searchWorkspace`（无节流无缓存） |
| 6 | `cherry-studio-v1.9/src/main/services/idepanel/ripgrepSearch.ts:455-556` | filename rg + content rg **并发 spawn**（L172-178 / L300-311，`windowsHide`）；per-root supersede（L482-487）；整体 5s 预算（L488-491）；filename 枚举行数 50 万预算；合并去重 maxHits 封顶 |
| 7 | `ripgrepSearch.ts:191-219 / 325-345` | stdout 流式解析：filename 通路逐行 `matcher.test`；content 通路**逐行 `JSON.parse`**（L274-288，含 rg 的 begin/end 非匹配行也先 parse 再过滤） |
| 8 | `IdeSearchBar.tsx:106-111` | 结果合并（跨 root filename 置首）→ `setState({hits,...})`（**本地 state，不入 idePanelStore**） |
| 9 | `IdeSearchBar.tsx:151-174` | 渲染 `hits.slice(0,200)`：每项 `new RegExp(pattern)` 高亮（L55-65,154）+ `toRelativePath`；`fileCount = new Set(hits.map(path))`（L122，每次渲染全量重算） |

结果规模：每 root ≤200 hits（IdePanel 传 maxHits:200）；多 root 合并后渲染仍 slice(0,200)。**列表无虚拟化但天然 ≤200 项**——不是无界渲染问题。

### 1.2 机制排序（按可能性，附证据）

**M1（最可能·机器级）：rg CPU 风暴夺占全核——预算封的是时长、不是 CPU 足迹**

- `ripgrepSearch.ts:172-177/300-310` 两个 spawn 的 args **均未传 `--threads`** → rg 默认占满全部逻辑核。
- 证据复算（measurement_rg.json）：root=`d:/eureka_agent`，`rg --files` 枚举 **317,996 文件**（TREE_IGNORED_DIRS 仅 7 项：node_modules/.git/dist/build/out/coverage/.next，`treeList.ts:17`——**不含 `__pycache__`/`.venv`/tmp 等**，Python 缓存与 vscode/opencode 源码全在扫描面）；content 全扫单笔 76.7s~120s+。
- 证据复算（m3_c/live_search.json）：普通档打 `probe_note`，`latency_inpage_ms=5419`（**撞穿 5s 预算**）、truncated=true；rg 双进程存活窗口 t=0.83s→5.2s（约 4.4s 满速扫描）。即**每打完一段词，机器就被 rg 拉满 ~5s**；打字中途每次 ≥300ms 停顿都触发新一轮全树冷启扫描（rg 无结果复用，pattern 每变一字符从零扫）。
- 对照证据：同活验 G3/G7 逐键时长 max 16.3/20.7ms **全绿**——隔离实例+空闲机器上渲染层输入路径本身健康。人类基线实例卡 ⇒ 差异量 = 机器既有负载（基线 dev + 核 + 桥 + 长会话）+ rg 风暴夺核。「整个 ide 变慢」（不止搜索框）与机器级 CPU 饥饿的症状吻合（Electron 主/渲染进程一起被饿）。
- 次级放大：主进程对流解析——content 通路 `--json` 下 rg 对**每个被搜文件**都发 begin/end 记录，`rgLineToHit` 先 `JSON.parse` 再判 type（L274-288）；5s 窗内数十万行 JSON.parse 占主进程事件循环（叠加 IPC 延迟）。filename 通路 318K 行字符串处理（L191-219）同理但更轻。

**M2（渲染层·结果在场时逐键全列表重渲）：IdeSearchBar 未 memo + 无项级缓存**

- `IdePanel.tsx:714-718` 直接渲染 `<IdeSearchBar>`（对照：重子树全部 memo 化 L67-73，IdeSearchBar 不在其列；props 为行内箭头）。
- 修订搜索词时（结果已显示，最常见使用姿势）：**每键** setPattern → 200 项全量重渲 × 每项 `new RegExp` 构造（IdeSearchBar.tsx:154）+ `fileCount` Set 全量重算（L122）。200 项×styled-components×dev 开销 ≈ 每键 20-50ms 级；与 M1/M3 叠加成「使劲卡」。

**M3（渲染层·背景重渲风暴）：store 全量订阅无 selector × 基线高频帧**

- `idePanelStore.ts:1010-1012`：`useIdePanelStore` = `useSyncExternalStore(subscribe, getState)` **整 state 订阅**；`setState` 每次新对象（L634-637）→ 任一字段变化 → IdePanel（IdePanel.tsx:205 全量解构订阅）及其**全部未 memo 子树**（IdeSearchBar/IdeStatusBar/DiffList…）重渲。
- agent 活动期（基线长会话常态）：terminal/trace 帧 200ms 批窗 flush（idePanelStore.ts:764-804）每窗一次 setState；fs-event activeFile 流式刷写**直通** `openFile`→setState（IdePanel.tsx:254-261，不经批窗）；`addWatcherHealth` 直通（idePanelStore.ts:698-700）。⇒ IdePanel 每 ~200ms 全树重渲，IdeSearchBar（未 memo）连带 200 项列表每次全渲。
- 注：`roots` 引用在未 patch 时保持稳定（spread 保留原引用）+ rootsKey 值键 → 防抖 effect 不被背景重渲重置（复核确认，无 M3-A 假阳性）。

**M4（dev-only）**：无 StrictMode（grep 零命中，诚实排除）；styled-components/React dev 开销是 M2/M3 的放大系数而非独立根因。

### 1.3 M3-A 覆盖面核对（人类仍卡的缺口清单）

M3-A 修的是「单次搜索的预算/取消/合并」；逐键期间仍存在：
1. **CPU 足迹无界**：5s 预算内 rg 满核跑（无 --threads、无 --max-filesize）；
2. **防抖固定 300ms + 无最小字符门**：打字中途的「半词」稀有 pattern（最坏形态）反复触发 5s 全扫；
3. **旧搜索只在『新搜索启动时』被杀**（ripgrepSearch.ts:482-487 supersede 时机）——键入后的 300ms 防抖窗内旧 rg 继续烧；
4. **结果渲染零 memo**（M2/M3）；
5. **渲染层订阅面过宽**（M3）。
防抖实现本身复核**无缺陷**：onSearchRef 收口真实生效，effect deps 干净（IdeSearchBar.tsx:75-78,120）。

### 1.4 修复方案（分层，file:line 最小改动点）

| # | 方案 | 改点 | 层 |
|---|---|---|---|
| P1 | rg 限核 + 文件大小上限：spawn args 加 `--threads=N`（建议 max(2, 物理核/2)）与 `--max-filesize=2M` | `ripgrepSearch.ts:172-177`（filename）与 `:300-310`（content）两处 args | 主进程 |
| P2 | 防抖加固：最小 2 字符才发内容搜索（1 字符可只跑 filename 通路）；发生过超时/截断后防抖自适应升至 600-800ms | `IdeSearchBar.tsx:86-93`（门槛）+ `:116`（防抖值）；主进程单 root 通路跳过需 `searchWorkspace` 加 opts（`ripgrepSearch.ts:504-506`） | 渲染+主进程 |
| P3 | 搜索面 memo 化：`IdeSearchBar` 包 `memo`（对齐 IdePanel.tsx:67-73 先例）+ 传稳定回调（onJump 已可 useCallback 化 IdePanel.tsx:717）；列表项抽组件 + `splitHighlight` 按 (text,pattern) memo + `fileCount` useMemo | `IdePanel.tsx:714-718`、`IdeSearchBar.tsx:122,151-174` | 渲染 |
| P4 | store 通知收窄：`useIdePanelStore` 增加 selector 版 hook（useSyncExternalStore + 缓存比较），IdePanel 按域拆订阅（terminal 域/文件域/UI 域）——**架构级，[V] 呈裁**（与 F17 B3-P2 同族问题：订阅面过宽） | `idePanelStore.ts:1010-1012`、`IdePanel.tsx:205` | 渲染（大） |
| P5 | 主进程解析减负：content 流处理先 `"type":"match"` 子串预过滤再 JSON.parse | `ripgrepSearch.ts:325-345`（解析循环）+ `:274-288` | 主进程 |
| P6（可选） | 键入即取消：pattern 每变即向主进程发轻量 cancel（新 IPC 通道=契约变更，[V]；或降级用「新搜索启动提前到防抖窗内预声明」） | `IdeSearchBar.tsx:85`（clearTimeout 处）+ 新 handler | 渲染+主进程 |

投入产出序：**P1 > P2 > P3 > P5 > P4 > P6**。P1+P2 直接打掉 M1（人类主诉），P3 打掉 M2，P4 治本但大。

### 1.5 红先证测试设计

- **R-M1（P1）**：主进程单测 `searchWorkspace`（fake rgPath 脚本记录 argv，既有 `ripgrepSearch.cancelBudget.test.ts` 装置可扩）——RED=现状断言「argv 含 `--threads`」应失败（证判据有区分力）；GREEN=加固后含 `--threads=N`。复算命令：pnpm test ripgrepSearch。
- **R-M2（P3）**：renderer-browser 组件测试 mount IdeSearchBar 注入 200 hits，子组件渲染计数器；RED=反事实「外层重渲 5 次 → 列表项渲染总次数 ≤ 5×首帧」应 AssertionError（现状每键全量，计数远超）；GREEN=memo 化后项渲染次数受 props 隔离。
- **R-M3（P4 前置观测）**：store 测试——注入 N 个终端帧批 → 订阅回调计数 vs IdeSearchBar 渲染计数（memo 前 1:1 传递、memo 后解耦），为 P4 提供基线波形。
- 活测（修复批通道 B）：基线实例复刻 m3_c 探针，判据 = 逐键 P95 长任务（PerformanceObserver longtask）与 rg 进程 CPU 时间（`Get-Process rg` 采样），窗口常量按 m3_c 实测底噪×3 标定。

---

## 案2（#7）：会话改动「等半天 + 换会话/文件回来又重等」

### 2.1 完整链路与成本构成

| 步 | 位置 | 行为与成本 |
|---|---|---|
| 1 | `IdePanel.tsx:723` | 点击「会话改动」→ `handleSessionDiff`（L601-627）——**无 loading 态**（点击到清单出现之间 UI 零反馈） |
| 2 | `IdePanel.tsx:603` | `idePanelApi().sessionDiff(sessionId)` IPC，每次点击全新调用 |
| 3 | `idePanelIpc.ts:500-511` | handler **无缓存直调** `sessionDiff(getBaselinesDir(), sessionId)` |
| 4 | `sessionBaseline.ts:395-442` | ① `readBaseline` JSON.parse 清单（≤2000 条，L311-321）；② **`walkFiles` BFS 全 root 枚举 ≤2000 文件**（L153-179）——每文件 `await stat`（`fingerprintForDiff` L328-340，**串行 await 链无并发**；stat-first 短路=未变文件零读盘；**变更文件全读+MD5**）；③ changed 判定（hash/stat 双键）；④ `markDiffable` ≤200 次额外 stat（L359-385） |
| 5 | `IdePanel.tsx:604-618` | `setDiffResult` → `orderDiffEntries` 排序渲染 slice(0,50)（L772）→ **自动打开首条** `openDiffEntry`（L547-598）：readFile 基线快照 + readFile 当前 + `setDiffPreview` → Monaco DiffEditor（`IdeDiffPanel.tsx:41` → IdeDiffView） |

冷耗时来源（复算）：
- m4_c 实测（隔离实例）：fixture 会话 0.06s（2 条/小 root）；**human 会话 2.23s**（19 条；`live_m4c_s.json` human_list——任务书引的 1.86s 为 M4-S 收口轮数值，同源同量级）。构成 ≈ 2000 串行 stat（Windows NTFS 每 stat 0.1-1ms 起，冷缓存/Defender 扫描时 1-5ms）+ 变更文件全读 MD5 + 200 stat 预算 + 首条 diff 双 readFile + Monaco diff 计算（~0.57s，m4_c 自动打开项）。
- 基线实例劣化因子：长会话改动文件更多（logs/notes/test_reports 持续追加）、NTFS 元数据冷、机器忙（主进程 stat 虽走 libuv 线程池但 await 链串行）→ 轻松 3-8s =「等半天」。
- 会话 root = 基线清单的 `manifest.root`（captureBaseline 时的工作区，eureka 会话通常 = d:/eureka_agent 全工作区）——BFS 枚举面与搜索同一棵 318K 树（受 2000 文件上限与 BASELINE_SKIP_DIRS 约束，sessionBaseline.ts:63-65）。

### 2.2 「换个文件/会话回来又重等」的机制（缓存缺失精确位置）

1. **主进程零缓存**：`idePanelIpc.ts:500-511` 每次调用全量重算（sessionBaseline.ts 无任何结果缓存层）。
2. **渲染层结果不落 store**：`diffResult`/`diffPreview` 是 IdePanel **本地 useState**（`IdePanel.tsx:179,184-188`）——而面板折叠即卸载（`IdePanelDock.tsx:48` `open=false` 时 AnimatePresence 退出、`IdePanel` lazy 组件卸载）、「换文件」离开 agents 页时 `AgentChat.tsx:755` 整链卸载 ⇒ **diffResult 必丢**，回来重开=重算全价。store 只记了折叠/宽度等 UI 态（`diffCollapsed` 等在 store，L158-166），偏偏没记 diffResult。
3. 顺带登记（正确性）：**sessionId prop 变化不清 diffResult**（IdePanel.tsx 无相应 effect）——切会话后旧会话清单残留展示。
4. 无 loading 态放大「卡死感」：handleSessionDiff 全程无 spinner/禁用，2-8s 内按钮毫无响应（「等半天都没东西跳出来」的直接观感来源）。

### 2.3 修复方案（按投入产出排序）

| # | 方案 | 改点 | 备注 |
|---|---|---|---|
| A1 | loading 态：`diffLoading` state + 按钮禁用/文案（~10 行） | `IdePanel.tsx:601-627` | 治观感，最小 |
| A2 | 渲染层会话级缓存：diffResult 迁 store（`sessionDiffCache: Record<sessionId,{result,ts}>`，对齐 `terminalGroupCollapsed` 纯 UI 态先例 idePanelStore.ts:146-148）+ 面板重开/切回命中缓存秒出 | `idePanelStore.ts`（新增字段+action）、`IdePanel.tsx:179,601-627` | 与 A3 失效口径联动 [V] |
| A3 | 主进程缓存：handler 层按 sessionId 缓存结果 + 失效（fs-event 到达标脏该 root 会话——失效信号现成：watcher 已在 watch root，`idePanelBridge.ts` 100ms 防抖窗后可挂 invalidate；或 TTL 30s 兜底） | `idePanelIpc.ts:500-511`（包装层） | **[V]：失效口径（fs-event 精确失效 vs TTL vs 手动刷新钮）是产品语义取舍，呈人类选择题** |
| A4 | 预取：面板打开/会话切换时 idle 预热 sessionDiff | `IdePanel.tsx`（新 effect） | 依赖 A2/A3，否则白预取 |
| A5 | 增量化（新改动追加而非全量重扫） | sessionBaseline.ts 架构级 | 大改，本批不推荐 |

**[V] 点汇总**：① A3 失效口径（选择题：fs-event 标脏 / TTL / 手动刷新）；② A2 缓存跨面板存活的语义确认（对齐「折叠记忆跨开合」既有先例）；③ 若选 A5 则契约级另裁。

### 2.4 红先证设计

- **R-A2/A3（二次打开命中缓存）**：组件测试 mock `api.sessionDiff` 计数——同一 sessionId 两次触发，断言底层调用数=1；RED=反事实「调用数==2」在修复后应失败（现状=2 应通过反事实，形成红绿对照）；窗口：缓存命中断言需在失效信号（fs-event/TTL）之外采样，TTL 常量按 m4_c human_list 实测 2.23s×3≈7s 内标注依据。
- **R-A1（loading 存在性）**：点击后立即断言 DOM 出现 loading 标记（现状无此标记=红，证明判据非恒真）。
- **R-A3（主进程缓存）**：sessionBaseline/ipc 单测计数 `readdir` 调用次数——同 sessionId 二次调用应 1 轮枚举；RED=反事实「两轮」修复后应失败。
- 活测（修复批）：基线实例 b2b 探针（复用 m4_c live_m4c_b2b 形态）——二次点击时延断言 <500ms（底噪=m4_c fixture 0.06s×安全系数）。

---

## 附录：file:line 索引

**案1**
- 防抖/渲染：`modules/模块8_IDE协同面/src/IdeSearchBar.tsx:69,75-78,84-120,122,151-174`
- 挂载/订阅：`modules/模块8_IDE协同面/src/IdePanel.tsx:205,254-261,714-718`；`modules/模块8_IDE协同面/src/idePanelStore.ts:634-637,764-804,1010-1012`
- 搜索引擎：`cherry-studio-v1.9/src/main/services/idepanel/ripgrepSearch.ts:172-177,274-288,300-310,325-345,455-556`
- IPC：`cherry-studio-v1.9/src/main/services/idepanel/idePanelIpc.ts:410-435`
- 忽略集：`cherry-studio-v1.9/src/main/services/idepanel/treeList.ts:17`
- 证据：`test_reports/f21/r10/m3_a_search/measurement_rg.json`（318K 文件/全扫 76-120s）；`test_reports/f21/r10/m3_c/live_search.json`（probe_note 5419ms 撞预算、rg 存活 0.83→5.2s、逐键 7-20ms 绿）

**案2**
- 按钮/handler：`modules/模块8_IDE协同面/src/IdePanel.tsx:179,184-188,547-598,601-627,723,772`
- Dock 卸载：`modules/模块8_IDE协同面/src/IdePanelDock.tsx:48`；`cherry-studio-v1.9/src/renderer/src/pages/agents/AgentChat.tsx:755`
- IPC：`cherry-studio-v1.9/src/main/services/idepanel/idePanelIpc.ts:500-511`
- 比对引擎：`cherry-studio-v1.9/src/main/services/idepanel/sessionBaseline.ts:153-179,328-340,359-385,395-442`
- diff 呈现：`modules/模块8_IDE协同面/src/IdeDiffPanel.tsx:41`
- 证据：`test_reports/f21/r10/m4_c/live_m4c_s.json`（fixture 0.06s / human 2.23s / diffable 13/19）

## 诚实边界

- 本轮零运行时观测：M1「机器级夺核」为静态代码 + 既有 rg 存活窗口证据的推因，基线实例上的量化波形（longtask/rg CPU 时间）留给修复批通道 B。
- 基线实例的 roots 数（accessible_paths）与人类实际打词形态未观测——影响 M1 强度但不影响机制成立。
- store 通知频率（M3）在基线实例上的实际 Hz 未实测（静态推断：200ms 批窗下界 + fs-event 直通上浮）。
