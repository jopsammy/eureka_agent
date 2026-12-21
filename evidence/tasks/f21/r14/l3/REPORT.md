# F21 R14 Lane 3（案3 卡顿性能剖析）· 报告

> 环境：dev 5173 / CDP 9333 / 核 4096（未重启、未杀进程、零产品改动）；人类会话 `session_1791690738141_0nelb8078`；全部测量含器械自检（longtask 观察器 + React 性能轨 + 双通道 eval）。**关键方法学**：窗口「遮挡/非前台」态会使渲染层 IPC 量化到 ~1s、rAF 1Hz（Chromium 背景节流），人类实际用时为前台态——故所有结论以**前台态**数字为准（遮挡态 40+ 分钟数据已定性为伪影并归档）。

## 一、逐项数字表（前台态）

| 场景 | 时延 | 期间长任务 |
|---|---|---|
| readFile IPC（91KB/54KB 文件，×12） | **2–4ms**（12/12；1 例 21ms） | — |
| reveal IPC（消息/裁决链前置） | **1.6–10.7ms** | — |
| **点文件（树）→ 路径切换可见 ×3** | **175 / 264 / 366 ms** | 169–362ms（即点击本身同步阻塞） |
| 打字（主会话输入框）单键同步 | **11.5–15.4ms/键** | 2×~220ms（窗内，源未定） |
| 打字 20 键合计：面板开 vs 关 | **205.2ms vs 220.4ms**（无差） | 0 |
| 空闲 10s（面板开+MD 预览） | — | **0** |
| 会话切换 | 未测得（见未闭合） | — |

## 二、对照实验结论

1. **点击 178ms 长任务分解**（M20 剖面）：ReactMarkdown 重解析（remark `go` 27.3ms self + 配套 ~20ms）＋**预览 DOM 布局/绘制**（styled.div 单链 147ms max）＋ antd 树重渲（MotionTreeNode×147，~60ms）＋ React dev 资产开销（addObjectDiffToProperties）。
2. **打字面**：面板开/关无差、无长任务 ⇒ 打字路径自身不卡；「打字卡」为遮挡/后台态（IPC ~1s）或与偶发长任务碰撞的体感（登记）。
3. **空闲 churn（遮挡态 6–13 长任务/6s、remark 解析循环）在前台态归零** ⇒ 非稳态缺陷，系背景节流下积压工作集中释放。

## 三、Top 热点（file:line）

1. `cherry MarkdownPreview.tsx:27-43`——**无 memo/无解析缓存**：父组件每次重渲即全量 `ReactMarkdown` 重解析（每次 ~30–50ms JS+大 DOM 重排）。
2. `模块8 IdeEditorPane.tsx:78`——`useIdePanelStore()` **全量订阅**：idePanelStore 任何 setState（含 fs 噪声 trace 批、gate、200ms 批）都重渲编辑器→经 1 触发重解析。
3. `模块8 idePanelStore.ts:1135`——`useIdePanelStore` 无 selector（6 个消费者全量重渲）。
4. `cherry traceAggregator.ts:271-286`——fs 事件（含 test_reports 日志洪流）→trace→store 批刷新，是噪声到 2 的传导链。
5. `模块8 IdeFileTree.tsx:742`（onSelect→activeFile→selectedKeys）——选择态提交依赖 IPC 往返后才重渲全树（147 节点）。

## 四、主因判定

**（c）两者叠加、以 IDE 面为主**：点文件卡顿主因＝IDE 打开链（预览重解析＋面板/树重渲，0.18–0.37s/次，三入口共享）；聊天面自身仅 ~13ms/键。存疑的周期 churn 为遮挡伪影，不计入。

## 五、修复预案（性价比排序）

1. `MarkdownPreview` 加 `memo`＋按 content `useMemo` 解析（低险；-30~50ms/次）。
2. `IdeEditorPane` 收窄为字段 selector（低-中险；消重复解析）。
3. `useIdePanelStore` 提供 selector 变体，6 消费者收窄（中险）。
4. antd Tree `motion={false}` / 选中文档轻量化（低险；~-60ms/点击）。
5. 点击乐观选中（本地 selectedKeys 先置）改善跟手感（低险）。
6. fs/trace 噪声治理（忽略 test_reports 日志路径；中险，与 R12A 登记合流）。

## 六、未闭合项

① 会话切换时延未取到（合成点击不触发，真切换一次已还原）；② 消息路径链接/裁决中心本会话无样本（无 pending），链上共享 openFile 管线、预估同量级；③ 打字窗 2×220ms 长任务根因未定；④ 遮挡态 8s/20s stall 机理未深挖（前景 40s 零复现）；⑤ dev 模式 React 性能轨放大数字，生产构建未测；⑥ 首点 976ms 偶发（12:37，遮挡态）未复现。
