---
timestamp: "2026-10-22 00:00:00"
issue_id: "模块0-20261022-02"
status: "分析中"
related_files:
  - "d:/eureka_agent/.trae/documents/20261022_模块0_f27集群树视觉交互重构.md"
  - "d:/eureka_agent/.trae/specs/f27-agent-cluster-tree/spec.md"
  - "d:/eureka_agent/.trae/specs/f27-agent-cluster-tree/tasks.md"
  - "d:/eureka_agent/.trae/specs/f27-agent-cluster-tree/checklist.md"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterTreePanelF6.f27f6.test.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/__tests__/R18J2OrphanFinishBuffer.test.ts"
  - "d:/eureka_agent/test_reports/f27/iso_review/cdp_open_tree.py"
  - "d:/eureka_agent/test_reports/f27/iso_review/cdp_screenshot_tree.py"
  - "d:/eureka_agent/test_reports/f27/iso_review/cdp_ensure_tree.py"
affected_modules: ["模块0", "模块8"]
---

# f27 集群树「过饱和机械测试 + MDLT」覆盖审计（只读）

> **H1=A 口径注记（2026-10-23）**：本审计内 `failed(human_aborted)` 期望为旧口径；V10.3/H1=A 后人类终止目标 = `cancelled` + `cause=human_terminated`，`failed(human_aborted)` 仅历史兼容。R0-2 需按此重写。

> **性质**：只读审计。本次**未修改任何生产代码**、**未启动 dev / 核 / 桥 / subagent**、**未执行 vitest 或 MDLT**；结论来自：① 测试与实现源码逐行静态核对；② `test_reports/f27/**` 既有日志与截图的重新判读；③ 人类 16 条裁决与 f27 四锚的规范对照。仅新增本文件。
>
> **配套证据**：同一目录的 `state_projection.md` / `state_projection_trace.json` 已对「出生即 completed」的**生产侧根因**做了完整追证；本文件不重复根因推导，只回答**为什么现有测试与 MDLT 没有抓住它**，并扩展长尾测试方案。
>
> **判定口径（三值）**：
> - **已闭合**：有独立证据证明目标属性发生（不是字段/dataset 的替代物）。
> - **未闭合**：目标属性未被任何判据覆盖，或覆盖判据可被错误状态满足。
> - **当前不可判定**：观测动作是否发生无法证明，或证据只来自一次性快照。
>
> **总判定**：现有 F1–F6「机器闸门绿」**只对旧契约的字段/计数成立**；对人类 16 条中的 **第 4、5、6、7、8、9、10、11、12、13 条**不能判定为成立（未覆盖 / 未充分成立）。当前测试体系**不能**支撑「f27 机器闸门满足」这一结论；只能支撑「旧 F1–F6 的字段级投影正确」。

---

## 〇、最严重的 5 个假绿风险（摘要）

| # | 假绿风险 | 级别 | 直接证据 | 为什么绿 |
|---|---|---|---|---|
| 1 | **状态获取路径完全未被测试，测试只注入静态状态**；同时 `R18J2OrphanFinishBuffer.test.ts` 把「finish 先到 → 新建块立即 DONE」制度化成正确行为 | P0 | `ClusterTreePanel.f27b1.test.tsx:39-58`（`STATES` 常量）、`ClusterTreePanelF6.f27f6.test.tsx:14-28`（静态 `iState`）、`R18J2OrphanFinishBuffer.test.ts:145,163-195,307-311`、`subagentCallbacks.ts:409-451` | 组件测试只证明「把给定 VM 画出来」；状态机测试把「缺失/未知 finish token 默认 DONE」当作契约；MDLT 只在单点抓图 |
| 2 | **F4 的验收判据与人类第 7 条的验收目标错位**：现有证据把「父会话 kernel user 消息命中」当作留言送达的唯一证据，既不区分「人类可选留言」与「终止/理由注入」，也完全没有「父线程不被打断」的判据 | P0 | `checklist.md:171`、`tasks.md:194`、`test_reports/f34/f34e/b6_live/REPORT.md:23-30`、人类裁决 `20261022_模块0_f27集群树视觉交互重构.md:24` | 机器在验一个**不能证明第 7 条的替代物**；越绿越偏离 |
| 3 | **视觉/交互几乎不在断言面内**：标签常显、白色硬边、无全屏、无回合收纳、无治理聚合、上下栏零信息，全部没有判据 | P0 | `ClusterTreeIso.tsx:712-729`（Label 常显 + 1px 硬边）、`ClusterTreeIso.tsx:459-462`（SOLVER FIELD 文案）、`ClusterTreeIso.tsx:493-498`（求解器=…）、`ClusterTreeTrigger.tsx:185-201`（只有 open，无 fullscreen）、测试文件全文无 `fullscreen/380/hover/回合` 命中 | 测试只断言 `data-cluster-*` 字段与 DOM 计数；视觉属性（opacity/border/visibility/几何关系）不在判据内 |
| 4 | **F6「通过」是选择性样本**：合并闸门实测 38.00ms，报告却引用隔离复跑的 16.10/16.40ms；测试自身预算还是 50ms，不是 C1-strict 的 16.7ms | P1 | `final_all_browser4.log:11`（mount=181.90 / median=38.00）、`f6_c1_final_c.log:8`（median=16.10）、`F6_DECISION.md:27`、`ClusterTreePanelF6.f27f6.test.tsx:74-75`（`<50`） | 用「最好的一次隔离跑」代表合并闸门；用 median 代表 p95；用 50ms 预算冒充 16.7ms |
| 5 | **MDLT 探针多数只打印、不断言；且 `cdp_open_tree.py` 会无条件点击 toggle（已开时反而关闭）**，不证明日志里的 0 节点是产品缺陷还是探针把面板关掉 | P1 | `cdp_open_tree.py:26-31`、`cdp_ensure_tree.py:23-29`、`cdp_screenshot_tree.py:29-48`、`cdp_send_prompt.py:46-51`、`cdp_terminate.py:9,27-38` | 没有断言、没有退出码、没有 `timeOrigin/nav_type`、没有 PID/端口 owner；只凭一次打印无法区分「观测动作发生」与「观测对象错误」 |

> 另有两个次级假绿：`subagentStateWiring.test.ts:239-242` 用 `expect(true).toBe(true)` 占位；`Fva2B3UnknownRunningEdge.test.ts:26-57` 是**已知应红**的契约缺边基线，被 `vitest.config.ts:305` 列入 include，却在所有 f27 闸门日志中从未出现——按源码与断言，全量套件若执行该用例不能绿（本次未执行），闸门只是选择性跑 f27 子集。

---

## 一、现有 F6/机械测试的真实断言面

### 1.1 测试矩阵（逐文件）

| 测试文件 | 真实断言 | 没有断言 | 假绿类型 |
|---|---|---|---|
| `ClusterTreePanel.f27b1.test.tsx` | DOM 节点数 = VM `order.length`；根/深度；5 个节点的 bucket/role；统计行 6 个计数；点击 emit `NAVIGATE_SUBAGENT`；空树/孤儿 | **VM 状态从哪来**；节点是否真实可见/可读；标签策略；hover；全屏；回合；治理聚合；视觉（边框/颜色/动画） | L1 判据不含目标属性；L2 同义反复（输入 `STATES` 决定输出） |
| `ClusterTreeActions.f27f.test.tsx` | 动作入口存在/根无入口/已终止禁用；scope 切换；空留言不投递；有留言投给 parentId；失败 `role=alert`；busy；终止先于留言 | **真实 hook/IPC**（`actions` 全是 `vi.fn()`）；终止后状态桶；父线程是否继续；是否新增 user 消息；终态不可逆的跨层证据 | L1 只测 UI 组合；L2 mock 永远返回成功也能绿 |
| `ClusterTreeTrigger.test.tsx` | `data-cluster-tree-trigger=idle/active`；无/有 `data-subagent-running`；点击 `onToggle`；阈值 1/2；面板开关 | **是否真的在呼吸**（CSS animation/opacity）；灰态是否可辨；**状态是否来自真实事件流**（Entry 测试直接 `applyRunning`）； hydration/cold start | L1 data-attr ≠ 视觉；L2 可被静态灰点满足 |
| `ClusterTreeViewport.f27e.test.tsx` | 大 N DOM 数 ≤ windowLimit；`count+omitted=total`；滚动窗口推进；空树/单节点；纯函数稳定 | **帧时/交互延迟阈值**（最后一个用例只 `console.info`，断言仅 `domCount>0`）；标签可见性；真实 Panel 路径；380px | L2 性能用例恒真（216-237） |
| `ClusterTreePanelF6.f27f6.test.tsx` | N=1001 时进入 viewport；DOM ≤ 40；total=1001；omitted=total−dom；滚动后 windowStart 推进；**median < 50ms** | 95 分位；3 次独立复跑；与 C1 16.7 的一致性；标签/视觉；380px；Panel 的 iso 路径；React 提交时间 | L1 指标口径错（median/单次/50ms）；L4 选择性样本 |
| `ClusterTreeArbitration.f27b6.test.tsx` | 3 种仲裁徽标、silence、终止禁用、state/6 桶不变 | 与真实 F34 事件的端到端（真机在 f34 侧另测）；树视觉；与主树聚合的关系 | L1 只测叠加属性 |
| `clusterTree.test.ts` | 纯函数：C1 形状、9 态桶、stats 复算、孤儿/环、1110 节点计数、layout 纯函数、activity 边界 | **状态获取路径**；回合；治理聚合；UI；冷启动 unknown（`get()` 实际返回 requested） | L2 模型自洽 ≠ 系统一致 |
| `clusterIso.test.ts` | 12 节点布局：根在上、层级向右、11 个标签两两不重叠、不越界、纯函数 | **80+/深度 6**；380px 实际宽；DOM/CSS 标签可见性；hover；全屏；缩放/平移；真实数据 | L1 布局数学 ≠ 视觉可用 |
| `subagentState.test.ts` / `subagentStateWiring.test.ts` | 转移合法性、投影、注册表写读、session 删除；一条跨进程 placeholder | **跨进程真三面**（文件自己标注待 dev 集成）；**出生→idle→completed** 的真实时序；`unknown→running` 缺边 | L2 单元自洽；占位测试 `expect(true).toBe(true)` |
| `R18J2OrphanFinishBuffer.test.ts` | finish 先到、start 后到 → 新块 DONE；同 ref 多 finish 的归位 | **这个 DONE 是否合理**；stale finish 是否应隔离；ref-only 是否会误配新子会话；finished 前是否必须见 busy | **L5 规范反向锁定**：把「刚创建即完成」的缺陷写成期望 |

### 1.2 逐项指出：它到底测了什么

#### （1）`ClusterTreePanel.f27b1.test.tsx`：测的是「组件对夹具的忠实度」

- 第 39-58 行先写死 `STATES`：`root/w1=running`、`w1a=succeeded`、`w2=blocked`、`w3=failed`、`w4=unknown`，再把这个表传给 `buildClusterTree`。
- 第 88-127 行断言 `nodes.length === vm.order.length`、根在首位、`w1/w1a/w2/w3/w4` 的 `data-cluster-bucket`、统计行计数。
- **它证明的是**：给定一个 VM，Panel 会把 bucket/role/统计正确映射到 DOM。**它不证明**：真实系统里这个 VM 的 `state` 是否等于核的真实状态。
- **假绿风险**：如果生产的状态获取把 `running` 错误映射成 `succeeded`（这正是人类第 5 条），这套测试的输入表仍然是 `succeeded`，输出仍然是 `completed`，**全绿**。第 115-126 行甚至把「1 completed」写死为期望。
- 红先证（220-236）也只反事实「navChain 少一段」「统计 2」，没有反事实「状态来源错误」。

#### （2）`ClusterTreeActions.f27f.test.tsx`：测的是「按钮编排」，不是终止语义

- 第 61-64 行 `makeActions()` 用 `vi.fn()` 返回 `{ok:true,state:'failed'}` / `{delivered:true}`；第 69 行把 mock 注入 Panel。
- 第 117-133 行：点确认 → 断言 `terminateNode('w1','node')` 被调用、留言零调用、notice 出现。它不验证：
  - 真实 `useClusterTreeActions` 是否把 IPC 打到 `agent-session-stream:cluster-terminate`；
  - 子会话是否真的到 `failed(human_aborted)` 且不可逆；
  - **父线程是否继续**；
  - 父会话是否多了一条 **user 消息**（人类第 7 条明确禁止）。
- 第 163-198 行测的是「mock reject → alert」，不是真实 IPC 的 `FORBIDDEN` 路径。
- `useClusterTreeActions.test.tsx` 虽然存在，但它的 IPC 面也是 mock（`clusterSendParentMessage` 等 `vi.fn()`），只断言参数形状，不断言核侧结果。

#### （3）`ClusterTreeTrigger.test.tsx`：测的是「data-attr 的开关」，不是「呼吸」

- 第 139-158 行：`idle` 时断言 `data-cluster-tree-trigger="idle"` 且无 `[data-subagent-running]`；`active` 时断言 `"active"` 且 `[data-subagent-running="true"]` 存在。
- **一个静态灰点、一个 CSS 永远 opacity:0.4 的按钮，都能满足**。没有断言 `animation-name`、`animation-play-state`、`opacity` 的周期变化、`prefers-reduced-motion` 分支。
- 第 237-291 行 Entry 测试直接 `subagentStateRegistry.apply('c1','spawning'/'running')`，没有走真实桥/真实事件；因此它证明的是「注册表变了，按钮 data-attr 变了」，不是「真实委派让按钮呼吸」。
- 第 191-199 行还保留「WP-B 未落地 → pending 占位」用例；第 263-265 行又断言集成后「无 pending」。这是历史状态的残留断言，说明该文件是**按施工阶段拼接**的，不是按最终语义重写的。

#### （4）`ClusterTreeViewport.f27e.test.tsx`：性能用例是恒真

- 第 216-237 行「实测数据记录（阈值未标定 → 不预设通过，只记录 DOM/耗时）」：做了 mount/scroll 测量，最后只 `expect(domCount).toBeGreaterThan(0)`。
- 产品即使慢 100 倍，这条仍然绿。它把自己的职责定义为「记录」，但闸门却把它计入「过饱和」。
- 第 90-143 行的窗口计数是有效的（count/omitted/total 守恒），但它只证明**窗口算法**，不证明**交互跟手**。

#### （5）`ClusterTreePanelF6.f27f6.test.tsx`：F6 的口径混用与选择性样本

- 第 31-76 行只有 1 个用例：N=1001，`expect(domCount) <= 40`，`total=1001`，`omitted=total-dom`，滚动 3 个 offset 后 `windowStart` 推进，最后 `expect(scrollMs).toBeLessThan(50)`（第 74-75 行明确注释为 "Panel smoke budget"）。
- `mountMs` 只 `console.info`（第 39、71-72 行），没有任何上限。
- 三个滚动样本取 `samples[1]`（中位数），不是 p95；每次只测「滚事件后下一帧」的间隔（第 58-66 行），不是整帧渲染成本。
- **证据链断裂**：
  - 合并闸门 `final_all_browser4.log:11`：`mountMs=181.90`、`scrollMs=32.10/38.00/44.00 median=38.00`；
  - `F6_DECISION.md:27` 却写「Panel 全路径 N=1001 隔离复跑 median 16.10/16.40ms（≤16.7 C1）」；
  - 16.10 来自 `f6_c1_final_c.log:8`（`dom=24`，隔离单跑），16.40 来自 `f6_c1_final_b.log:8`；
  - 同一测试在 `final_all_browser4.log:34-63` 连续报 `not wrapped in act(...)`，说明滚动触发 React 更新时测量点与提交点并未对齐。
- 结论：**C1-strict 的绿是「挑出来的最好一次隔离跑」+「中位数」+「测试预算 50ms」三者叠加的假绿**。按 F6_DECISION 自己的 16.7ms 口径，合并闸门的 38.00ms 不达标。

#### （6）`clusterIso.test.ts`：12 节点数学正确，不等于视觉可用

- 第 29-52 行只测 12 个节点、11 个标签、两两矩形不重叠、不越界。
- 第 60-68 行红先证只反事实「两个已知不重叠的盒子重叠」。
- 没有 80+/深度 6；没有 380px 下的标签裁切；没有「非全屏默认隐藏，hover 才出现」；没有全屏；没有缩放/平移后的稳定性。
- 真实 380px 截图 `live_tree_panel.png`（实测 352×410）显示标签纵向堆叠、第 7 个标签被容器底部裁切——这些都不是这套测试的判据。

#### （7）`R18J2OrphanFinishBuffer.test.ts`：把「出生即完成」写成了期望

- 第 145 行构造的 finish 事件 `status: '已闭合'`（不是 `succeeded/failed/cancelled/error/unknown` 中任何一个）。
- 第 163-195 行 R1：先投 finish（此时无块），再投 start；断言新块 `status === DONE`（第 184 行），并断言日志出现 `orphan finish consumed`。
- 第 307-311 行 R6：在同 ref 的 50 个 start 中，第 50 个 start 也被缓冲 finish 收口为 `DONE`。
- 生产映射在 `subagentCallbacks.ts:417-426`：`eventFailed` 只认 `failed/cancelled/error`；`event.status === 'unknown'` 才 UNKNOWN；**其余任何 token（包括缺失、`'completed'`、`'已闭合'`、乱码）一律 `DONE`**；第 450 行再把 `DONE` ingest 成 `succeeded`。
- 这正是「刚创建即 completed」的**组件级入口**。而 `state_projection.md §0.1/§0.3` 已证明桥侧 birth-idle 会先合成 `finish status=completed`；两条 fail-open 叠加，批量出现「运行 sleep 120 的节点显示已完成」。
- **这套测试不是漏测，而是反向锁定**。它使任何修复「未知 finish 不得 DONE」的改动都会先把这条测试打红，从而被误判为回归。

#### （8）`subagentStateWiring.test.ts`：真实跨进程三面被明确留在缺口里

- 第 181-229 行用协调器/注册表/块面三个进程内对象做一致性；第 235-238 行注释明确写「桥作为内核事件数据面权威未在本用例内实跑」「真正的跨进程三面须 dev/live 集成」。
- 第 239-242 行占位用例 `expect(true).toBe(true)`。
- 因此「状态唯一口径」只在**三个内存对象之间**成立；桥 → 主进程 → 渲染层的真实链路没有自动化证据。人类第 5 条的缺陷恰好发生在这条链上。

### 1.3 真实断言面总结

| 维度 | 现有覆盖 | 证据 |
|---|---|---|
| **DOM 数量/字段** | 强 | Panel、Viewport、Trigger、Actions |
| **纯函数模型** | 强 | `clusterTree.test.ts`（29 例）、`clusterIso.test.ts`（3 例） |
| **状态机转移合法性** | 强（单元） | `subagentState.test.ts` |
| **状态获取（桥→主→渲染）** | **无** | 只有进程内 wiring + placeholder；跨进程自标缺口 |
| **视觉/语义/状态时序** | **无** | 无 computed style、无动画、无 hover、无 fullscreen、无回合、无治理聚合 |
| **性能** | **弱/假绿** | Viewport 只记录；PanelF6 50ms + 中位数 + 选择性样本 |
| **终止父线程语义** | **规范相反** | F4 以 kernel user 消息命中为通过；人类第 7 条禁止 |

---

## 二、MDLT 探针的「观测动作发生性」

### 2.1 逐脚本判定

| 脚本 | 做了什么 | 断言 | 器械自检 | 恒真/可被错误状态满足的风险 |
|---|---|---|---|---|
| `cdp_open_tree.py` | 取 9333 页面；**无条件**点 `[data-cluster-tree-trigger]`；sleep 1s；打印 nodes/labels/trigger/body | **无** | 无 | **最高**：面板已开时点击会**关闭**面板 → nodes=[]；脚本仍打印，读者可能当成「产品没有节点」 |
| `cdp_ensure_tree.py` | 先看 `[data-cluster-iso]`，已开则不点；sleep 1s；打印 | **无** | 仅 `iso` 布尔 | 比 open 好，但仍不证明节点/状态/标签；面板处于 fallback-large 时 `data-cluster-iso` 也在，可能误判 |
| `cdp_screenshot_tree.py` | 取 `[data-cluster-iso]` 的 `getBoundingClientRect()`；`Page.captureScreenshot` clip | **无** | 无尺寸/非空/内容校验 | 元素 `display:none`/0×0 时仍会「saved」；不证明面板可见、不证明状态正确；`el` 为空时直接 `json.loads(null)` 崩，不是受控失败 |
| `cdp_send_prompt.py` | 原生 setter 注入 prompt；sleep **8s**；单次采样 body/nodes/labels/trigger | **无** | 不校验注入文本在核侧命中 | 固定等待而非条件轮询；8s 可能早于/晚于状态转换；单点快照无法证明「created→running→completed」 |
| `cdp_send_new.py` | 同上，sleep **12s**；单次采样 node bucket | **无** | 无 | 同上；且先按两次 Escape，可能关闭面板/输入框，未断言 |
| `cdp_terminate.py` | **硬编码** TARGET 会话；点 terminate → sleep 0.5 → 点 confirm → sleep 4 → 打印 notice/error/bucket | **无** | 无 | 只测 DOM notice/bucket，不测核侧父会话/父线程；4s 后单点；目标 id 固定，换会话即失效；不测空理由/理由、不测快速连点、不测 subtree |
| `f2_nav_probe.py` | 点击树节点后打印 `data-nav-current/path/mode` | 仅打印 | 无 | 导航成功/失败都要靠人读日志；没有「点击前后 current 必须变化」的断言 |

### 2.2 共同缺陷

1. **硬编码 baseline 端口**：所有脚本取 `127.0.0.1:9333` / `127.0.0.1:5173`（如 `cdp_open_tree.py:12-13`、`cdp_terminate.py:13-14`）。违反 `AGENTS.md §4.15`：实例必须用 `9333+N` / `5173+N`，且不得连接 baseline 9333。多开时可能操作到**别人的窗口**。
2. **无 `timeOrigin` / `nav_type`**：无法证明 reload 真的发生；无法区分「冷启动」与「热态」。
3. **无 PID / 端口 owner 校验**：脚本不证明它连的是 f27 自己的 dev；一旦 5173 被别的实例占用，结论直接错配。
4. **无 deadline**：固定 `sleep` + 无总超时；WebSocket 挂起时脚本会挂住，违反 `§4.16`。
5. **无红先证**：没有一条断言，自然也没有「先证能红」；不满足 `§4.13` 两跑制。
6. **无状态矩阵**：只抓「节点数/标签数」或单个 bucket；没有逐节点 `{id,state,bucket,parent,depth}` 与核侧 `{session.status, task part status, cancelReason}` 的逐行对照。
7. **无父线程证据**：`cdp_terminate.py` 完全不看父会话消息/父 turn；人类第 7 条无法判定。
8. **截图与声明不一致**：`live_iso/REPORT.md:21` 称 380px 实机 rect **358×344**、无横向溢出；交付样张 `live_tree_panel.png` 实测 **352×410**，且第 7 行标签在底部被裁切。说明「报告里的 rect」与「留存的截图」不是同一时刻/同一路径，探针没有把尺寸写进证据 JSON 做一致性校验。

> **结论**：现有 MDLT 的多数脚本是**观测打印器**，不是**判据执行器**。它们只能产生「人眼可读的日志」，不能产生「机器可判的绿/红」，更不能支撑「机器闸门满足」。按 `§4.13`，这些结果应判 **当前不可判定**，而不是通过。

---

## 三、为什么严重缺陷没有被抓住（因果链）

1. **测试从「输入 VM」开始，而缺陷发生在「生成 VM」之前。**
   - `Panel.f27b1` / `PanelF6` / `Actions` 都直接构造 VM 或注入 state；桥 → 主进程 → registry → `stateOf` 的真实链路没有测试。
   - 真实链路里，桥的 birth-idle 先产出 `finish status=completed`（`state_projection.md §0.1`），渲染层 `settleFinishOnBlock` 把任意非失败 token 当 DONE（`subagentCallbacks.ts:417-426`），registry 得到 `succeeded`，`clusterTree` 得到 `completed`。测试的静态 `STATES` 永远不会走到这一步。

2. **「缺失/未知 = 成功」被两处代码和三处测试同时固定。**
   - 产品：`settleFinishOnBlock` 默认 DONE；`stateFromTopicLoading(false) = succeeded`（`subagentState.ts:224`）；`mapKernelEvent` 对 idle 直接 succeeded。
   - 测试：`subagentState.test.ts:165`（loading false → succeeded）、`:379`（路径）、`R18J2OrphanFinishBuffer.test.ts:184/191/207/223/230/311`（finish 先到 → DONE）。
   - 所以「刚创建即 completed」在测试语义里不是 bug，是**期望行为**。

3. **MDLT 的「通过」是单点快照，不是时间序列。**
   - `cdp_send_prompt.py:48` 只 sleep 8s 采样一次；`live_iso/REPORT.md:18` 的「1 running / 1 completed」是早期 2 节点快照。
   - 交付样张 `live_tree_panel.png` 显示 7 个节点全部「已完成」，头部「运行中 0 / 已完成 7」。若 sleep 仍在运行，这是缺陷；若是完成后截图，则证明报告没有在运行中采样。
   - 两种解释都无法从现有证据区分 → 按 `§4.13` 应判**当前不可判定**，而不是「running/completed 呈现正确」（`tasks.md:159`）。

4. **视觉断言被「data-attr 断言」替代。**
   - `data-cluster-bucket="completed"` 能证明状态桶字段，不能证明用户看到的是「已完成」还是「运行中」；更不能证明标签是否常显、是否有白边、是否被裁切、是否在全屏下才显示。
   - `ClusterTreeIso.tsx:712-729` 的 Label 是 `opacity: 1` 常显、`border: 1px solid rgba(232,228,220,0.16)`；`:hover` 只改边框色，不做显示/隐藏。人类第 2、12 条直接命中，但测试文件对 `hover/fullscreen/380` 的命中数为 0。

5. **规范漂移：F4 的绿不能证明人类第 7 条，且可能把错误形态锁死。**
   - 旧 F4 / checklist 把「父会话 kernel user 消息命中」当作留言送达的证据（`checklist.md:171`、`tasks.md:194`、`f34/.../REPORT.md:23-30`）。
   - 人类第 7 条明确要求：终止/理由**不得**以 user 消息注入父会话，必须是结构化、渲染层隐藏的 tool-result 式反馈；父线程不得被打断。
   - 即使「人类可选留言」本身允许以 user 消息投递给**上级 subagent**，现有 F4 证据也**没有区分**「可选留言」与「终止理由注入」，更没有「父线程不中断 / user 消息差集=0」的判据。继续按旧 F4 加测，只会把无法证明第 7 条的替代物锁得更死。

6. **闸门是选择性执行，不是全量。**
   - `vitest.config.ts:305` 包含 `Fva2B3UnknownRunningEdge.test.ts`（预期红：`unknown→running` 无边）；所有 f27 日志只跑 `ClusterTree*` 子集，从未出现该文件。
   - `subagentStateWiring.test.ts:239-242` 的 `expect(true).toBe(true)` 是占位。
   - 同一批证据在 `tasks.md` / `checklist.md` 中曾出现 **27 / 36 / 41 / 42** 多个计数（B2 集成 27、技术收尾 36、b6 合并 41、final_all 42），但没有「同一提交 + 同一 include 清单」的冻结版本；因此计数本身不能作为覆盖证明。
   - 因而「42 passed」不能代表项目测试全绿，只能代表「被点名的 6 个文件绿」。

7. **性能证据的统计口径不成立。**
   - `PanelF6` 取 3 个滚动样本的**中位数**，测试上限 **50ms**；C1-strict 要求 **p95 ≤16.7ms**。
   - 合并跑 38.00ms（>16.7），报告却用隔离跑的 16.10/16.40（≤16.7）作为通过证据。
   - 这不是「测量误差」，而是**指标、样本、路径三处不一致**。

---

## 四、长尾场景扩展（S01–S14）

> **统一要求**：每条都必须同时给出「真实触发路径」「机判」「RED 先证」「器械自检」。判据禁止开放描述；RED 必须是反事实断言并期望 `AssertionError`。所有 MDLT 单轮 ≤5min（`§4.16`），探针必须带 deadline、无窗旗标、按 offset 连本实例端口。

### 4.1 场景总表

| # | 场景 | 对应人类条目 | 主要证据源 |
|---|---|---|---|
| S01 | 刚创建即 completed（出生 0–5s） | 第 5 条 | UI DOM + 核 task part/busy + registry |
| S02 | 状态回退（completed→running / terminated→running / unknown→running） | 第 5 条 | registry audit + 核事件 |
| S03 | 重连 / reload | 第 5/6 条 | `timeOrigin` + 核 session 集 + 树 DOM |
| S04 | 快速连续终止（双击 / 连点 / subtree） | 第 7 条 | 动作收据 + 账本 + 终态次数 |
| S05 | 并行 A/B/C 只终止 C | 第 7 条 | 三节点桶 + 父回执 + 父 turn |
| S06 | 无理由终止 | 第 7 条 | 回执 JSON (`reason_code=null`/`human_no_reason`) |
| S07 | 父线程不被打断、不注入 user 消息 | 第 7 条 | 核 message role 差集 + 父 turn 连续性 |
| S08 | 历史回合折叠 / 当前回合只演当前 | 第 4/16 条 | 回合 id + 归档视图 + 节点时间 |
| S09 | 治理任意深度聚合 | 第 8 条 | role/source + 聚合计数/最大深度 |
| S10 | 80+ 节点 / 深度 6 / 宽度 12+ | 第 6/9/13 条 | layout + DOM/omitted + 标签框 + 380px |
| S11 | 全屏 / 退出全屏 | 第 10 条 | `document.fullscreenElement` + 标签/rect |
| S12 | 标签密度（非全屏隐藏 / 全屏常显 / hover 增量） | 第 12 条 | computed style + 标签框 + hover |
| S13 | 冷启动 unknown（未水合） | 第 5 条 | registry size=0 + 核 session 集 + 时间序列 |
| S14 | 跨回合泄漏（旧节点/旧 overlay 进新回合） | 第 4/16 条 | 回合边界 + 节点 id 集 + 未映射 overlay |

### 4.2 逐条剧本

#### S01 刚创建即 completed

- **触发路径**：真实 UI 提示词注入（受控 textarea setter + input + Enter）→ eureka 根会话 → `task` 拉起 general 子代理，子任务 `python -c "import time; time.sleep(90)"`；在 t=0.25s / 0.5s / 1s / 2s / 5s / 15s 采样。另跑一条「短任务（print ok）」作对照。
- **机判**：
  - 对每个 child：若核侧 `task part.status in {pending,running}` 或 child `session.status=busy` 或工具 part `status=running`，则 UI `data-cluster-bucket` **必须**是 `running`，`data-cluster-state ∈ {spawning,running,settling}`。
  - 在 sleep 子真正完成前，`completed` 计数 **必须为 0**；完成后 **恰好为 1**，且转换只发生一次。
  - 同一时刻的 `stats.running + stats.completed + stats.terminated + ... = total`，且 `stats.running =` 核侧 busy 子会话数（允许 1 个事件的收敛窗口，≤1s）。
- **RED 先证**：单测里“start 后不做任何 finish” → 正向断言 `state ∈ running`；反事实断言 `state === 'succeeded'` 必须抛 `AssertionError`。在 MDLT 中，把期望改成「t=2s 时全部 completed」并断言其**失败**；若该反事实通过，说明探针恒真或产品确实提前完成，必须重新取证。
- **器械自检**：① 注入文本在核侧可检索（消息 part 原文）；② `[data-cluster-node]` 命中 >0 且 child id 与核 session id 映射成功；③ CDP 页面 URL 为**本实例** offset 端口，PID/端口 owner 一致；④ 采样时间戳与 prompt 发送时间差可复算；⑤ 截图尺寸写入 evidence JSON。

#### S02 状态回退

- **触发路径**：① 先完成一个子代理（succeeded），再对同一 ref 发起 retry；② 将 `unknown` 记录接到权威 `running`（当前 `Fva2B3` 已证明该边不存在）；③ 重启后 restored 帧 + 新 busy 事件。
- **机判**：
  - 同一 child 的 `state` 时间序列必须单调可解释：每次终态→非终态都必须带 `lastEvidence.kind ∈ {action_receipt,cancel_reason}` 且 `audit[].priorState` 可查；否则 **必须 fail-loud**（不是静默回退）。
  - `completed` 不得在无证据时被 `running` 覆盖；`terminated` 不得在无证据时被 `running` 覆盖。
  - 30s 内单节点状态翻转次数 ≤ 2（除合法 retry 新 child id 外）。
- **RED 先证**：`apply('succeeded')` 后 `ingestMadokaStatus('running')`，正向断言抛 `SubagentStateError` 或保持 succeeded；反事实断言「变成 running」必须抛。`unknown→running` 单独跑 Fva2B3 两跑：修复前 RED，修复后 GREEN。
- **器械自检**：registry `audit` 数组长度/内容、`lastEvidence.id`；同 child id；核事件 `seq/at`。

#### S03 重连 / reload

- **触发路径**：运行中（sleep 子）按 Ctrl+R / dev 重载；等待 UI 重新水合；再等 5s。
- **机判**：
  - reload 后 `performance.timeOrigin` 变化 + `PerformanceNavigationTiming.type === 'reload'`；
  - 树节点 id 集 = 核 session 集（C2K/K2C 差集 = 0，或有逐条归因）；
  - 重载后 **≤3s** 内 running 桶恢复为核 busy 数；不得把运行中节点显示为 completed；
  - 节点数不重复、不丢失；label 数 = 可见节点数（按标签策略）。
- **RED 先证**：reload 后故意断言「节点数=0」或「全 completed」；应失败。若通过，说明探针没有真正 reload 或读的是缓存。
- **器械自检**：`timeOrigin` 前后值、`nav_type`、`[data-cluster-node]` 命中 >0、CDP 目标 URL + PID/端口 owner、核 session 列表。

#### S04 快速连续终止

- **触发路径**：运行中子节点上「终止」→ 确认；500ms 内再次点终止/再次确认；再对另一节点用 subtree；再对已终止节点点一次。
- **机判**：
  - 每个目标 child 的动作收据 **恰好 1 条**（submission/action ledger 计数）；第二次为幂等 no-op 或 disabled；
  - 子会话终态恰好一次 `failed(human_aborted)`；无第二次 `interrupt` 调用；
  - 父会话留言（若有）恰好 1 条；无留言则 0 条；
  - 统计桶只增一次 terminated。
- **RED 先证**：断言「动作收据=2」必须抛；或断言「第二次仍调用 IPC」必须抛（在修复后）。
- **器械自检**：按钮 `disabled`/busy 属性、IPC 调用计数（主进程日志）、ledger 事件数、child 终态时间戳。

#### S05 并行 A/B/C 终止 C

- **触发路径**：一次提示词让根并行拉起 A（3s）、B（print）、C（sleep 90）；A/B 完成、C 运行；终止 C（node 域，无理由）。
- **机判**：
  - A/B `bucket=completed`，C `bucket=terminated`，C 的后代按 scope 规则 terminated/stale；
  - `stats = {completed:2, terminated:1, running:0, total:3}`（根不计）；
  - 父会话收到：A/B 两条完成结果 + C 一条终止结果；**没有** 3 条 user 消息；
  - 父 turn 在终止后继续（后续 assistant/tool 事件），不被 abort。
- **RED 先证**：断言「C=completed」或「A/B=terminated」必须抛；断言「父 user 消息 +1」必须抛（人类第 7 条）。
- **器械自检**：三 child 的核 id ↔ DOM id 映射；父会话 message role 差集；父 turn `step-finish`/`status`；统计 `data-cluster-stat-*`。

#### S06 无理由终止

- **触发路径**：终止弹层不选理由、不填备注 → 确认。
- **机判**：
  - 回执/动作收据含 `terminated_by=human`；`reason_code` 为 `null` 或 `human_no_reason`；`reason_label` 显示「人类终止（无理由）」；
  - **不得**出现 `timeout/error/hung`；不得伪造理由；
  - 子会话 `failed(human_aborted)`；父回执 1 条；父线程不中断。
- **RED 先证**：断言「reason 必须为 timeout」必须抛；断言「无理由被拒绝/无法终止」必须抛（I6：留言可选、无理由可终止）。
- **器械自检**：确认按钮初始是否可用、reason 选择器状态、回执 JSON 字段、核 `failureKind`。

#### S07 父线程不被打断、不注入 user 消息

- **触发路径**：同 S05；在终止前后分别拉取父会话完整 message 列表；终止后再等 10s 观察父 turn。
- **机判**：
  - 父会话 `role=user` 的消息条数 **差集 = 0**（除本轮原始用户输入外）；
  - 终止反馈只出现在结构化 tool-result / 渲染层隐藏通道（UI DOM 中不得出现 user message 气泡）；
  - 父会话在本轮没有 `MessageAbortedError` / `status=error(cancelled)`；父 turn 的 `step-finish` 继续出现；
  - 父会话收到 A/B 的完成结果 + C 的终止结果（计数 = 3 条结果，不是 3 条用户消息）。
- **RED 先证**：断言「父 user 消息 +1」必须抛；断言「父 turn aborted」必须抛。
- **器械自检**：`GET /session/<root>/message` 前后 role 计数；`task part.metadata.cancelReason`；父会话最后事件时间；DOM `[data-cluster-action-notice]` 与聊天区消息节点分离。

#### S08 历史回合折叠

- **触发路径**：回合 1 发一次并产生子代理；回合 2 再发一次；打开树 → 打开归档/历史 → 切回当前 → reload。
- **机判**：
  - 当前回合视图只含当前回合派生的节点（节点 created/round id 过滤）；
  - 历史回合以**独立只读视图/折叠行**出现，折叠时显示回合号、节点数、深度、状态摘要；
  - 历史不得以无限横向节点铺开：在 380/720/1600 三宽下页面 `scrollWidth <= innerWidth`；
  - 历史视图只读：终止按钮/演示按钮 disabled；切换回当前不丢状态。
- **RED 先证**：断言「当前视图含历史节点 id」必须抛；断言「历史视图可终止」必须抛（只读）。
- **器械自检**：回合边界 id（user message/turn id）、节点创建时间、`data-round`/`data-scene`、归档节点锚点命中、三宽截图尺寸。

#### S09 治理任意深度聚合

- **触发路径**：制造 Geass/Homura/GN-004 参与（含 depth 2/3 嵌套，可用 F34 或真实 governance 任务）；打开树。
- **机判**：
  - 治理节点**不**出现在主树分支中；聚合入口恰好 1 个；
  - 折叠态显示：总数、最大嵌套深度、运行/完成/终止摘要；
  - 展开态：三家族分组、每个治理节点 depth 正确、父子缩进正确；
  - 聚合计数 = 核侧 governance session 数；治理节点**不**计入主树 stats。
- **RED 先证**：断言「治理节点出现在主树」必须抛；断言「折叠计数 ≠ 核计数」必须抛；断言「最大深度少 1」必须抛。
- **器械自检**：治理 identity/source、核 session 列表、聚合 `data-*` 计数、展开后节点 id 集。

#### S10 80+ 节点 / 深度 6 / 宽度 12+

- **触发路径**：真实造 80+ 子代理成本高，允许「真实 dev 大 N 压测 + 样张 large + 纯函数 fixture」三证据；至少一次真实 dev 的 80+ 树（可用批量 task 或既有大 N 历史）与一次 380px 实机。
- **机判**：
  - `rendered + omitted = total` 显式守恒；omitted 文案可见；
  - 标签包围盒两两不重叠（同一坐标系），且不出画布边界；
  - 深度 6 的节点 depth 正确，根 depth 0；
  - 380px 下 `scrollWidth <= clientWidth`；控制按钮不出界；
  - 平移/缩放后布局纯函数稳定（同输入同输出）。
- **RED 先证**：断言「rendered + omitted ≠ total」必须抛；断言「两个标签重叠」必须抛；断言「380 有横向溢出」必须抛。
- **器械自检**：`data-cluster-window-total`、`data-cluster-omitted`、DOM 计数、`getBoundingClientRect`、截图 CSS 尺寸、真实 dev offset 端口。

#### S11 全屏 / 退出全屏

- **触发路径**：真实按钮/`F` 键进入 Fullscreen API；检查后 `Esc`/按钮退出；在 live / large / idle / archived 四场景各一次。
- **机判**：
  - 进入后 `document.fullscreenElement !== null`（或明确记录「API 不可用 → 沉浸回退」并标注）；
  - 全屏默认显示标签；非全屏默认 **0** 个标签（hover/选中除外）；
  - 全屏 hover 只增加 3 项增量（运行时长、工具调用量、最后命令），不重复名称/状态；
  - 退出后场景、缩放、选中、面板开合状态与进入前**逐字段相等**；
  - 全屏画布 rect ≈ 视口，无横向溢出。
- **RED 先证**：断言「全屏标签数=0」必须抛；断言「退出后状态多/少一个节点」必须抛。
- **器械自检**：`fullscreenchange` 事件、`document.fullscreenElement`、computed `opacity/visibility`、进入前/后状态快照 JSON、rect/视口尺寸。

#### S12 标签密度

- **触发路径**：large 场景；非全屏 hover 10 个节点；全屏在 100%/150% 两档；380px 视口。
- **机判**：
  - 非全屏默认可见标签数 = 0；hover 后 = 1（不含选中锚定）；移出后回 0；
  - 全屏可见标签数 = 策略值（小集群全显；大集群按 LOD 抽稀，且 `labelStat` 计数与 DOM 一致）；
  - 可见标签两两不重叠、不出界、文字不截断到不可辨（或明确省略号）；
  - hover 增量字段 = `{duration, tools, lastCmd}`，且每项非空/格式合法。
- **RED 先证**：断言「非全屏默认标签 >0」必须抛；断言「两个可见标签重叠」必须抛；断言「hover 增量字段缺失」必须抛。
- **器械自检**：`[data-cluster-label]`/样张 `[data-label]` 命中、computed style、包围盒、labelStat 文本、截图。

#### S13 冷启动 unknown

- **触发路径**：重启 dev（registry 清空）→ 打开已有会话 → 立刻打开树 → 在 0/100ms/500ms/1s/3s 采样；随后等 busy/finish 事件。
- **机判**：
  - registry 未水合时，节点状态必须是 **`unknown`**（或显式「未水合」态），**不得** `requested`，更不得 `completed`；
  - 水合后 `unknown → spawning → running` 合法；若先收到 finish，必须有 `cancel_reason/action_receipt` 证据；
  - 冷启动 3s 内不得出现「全部 completed」；`stats.unknown` = 未水合数；
  - 不把 `project()` 的默认值 `requested` 当作真实状态（当前 `subagentState.ts:462-466` 的默认值是 requested，这是缺口）。
- **RED 先证**：断言「冷启动节点=completed」必须抛；断言「未水合=requested 且计入待命」必须抛（目标语义）。
- **器械自检**：registry `size()`、核 session 列表、`timeOrigin`/`nav_type`、0/100ms/500ms/1s/3s 时间戳、节点锚点。

#### S14 跨回合泄漏

- **触发路径**：回合 1 产生 child X 与终止 overlay；回合 2 不产生子代理；打开树/归档/切回；reload；再发回合 3。
- **机判**：
  - 回合 2 当前视图节点数 = 0（根除外），不含 X；
  - 回合 1 归档视图含 X 且只读；
  - 仲裁 overlay 只附加到本回合已知节点；未知 id 走 `data-cluster-arbitration-unmapped` 显式提示，不静默挂到新节点；
  - reload 后回合边界不串：节点 id 集按回合分组，交集为空（同一 child id 跨回合 retry 除外，需逐条归因）。
- **RED 先证**：断言「回合 2 含 X」必须抛；断言「overlay 挂到未知 id 且无提示」必须抛。
- **器械自检**：每回合 user message/turn id、节点创建时间/round 标记、`data-cluster-arbitration-unmapped`、归档/当前视图节点 id 集。

---

## 五、三个新样张（v1/v2/v3）的试玩验收剧本

> 样张只用于**方向裁决**，不是生产验收；但样张层也必须用机判补齐，否则「三稿对比」会退化成观感记忆。

### 5.1 人类快速比较（盲测，约 24 分钟）

**准备**：同一浏览器、同一 1600×980 窗口、同一缩放；三个文件分别开在三个标签；**先不读 NOTES**；每个样张先点「重置」。

**每个样张 8 分钟，固定 8 步**（建议用秒表，不做跨稿讨论）：

| 步 | 操作 | 只回答一个问题（1–5 分） |
|---|---|---|
| T0 | 打开 live，静止看 10s | 我能否在 10s 内说出：本回合是否还活着、谁在跑、谁异常、治理是否介入？ |
| T1 | 非全屏 hover 两个节点 | 标签是否**只在 hover 出现**？是否遮挡树？信息是否够读？ |
| T2 | 进入全屏（按钮/`F`），退出（`Esc`） | 全屏是否真的更沉浸？标签是否默认出现？退出后画面是否回到原样？ |
| T3 | 切 large（89 节点/深度 6） | 是否一眼看出规模/深度/宽度？标签密度是否可接受？是否卡顿？ |
| T4 | 切 archived，展开一个历史回合，进入只读回放，再返回 | 我能否快速找到「上一回合发生了什么」？历史是否横向堆叠？ |
| T5 | 回 live，终止 C（先试“无理由”，再试“有理由”），看父线程回执 | 我是否相信「A/B 继续、C 被人类终止、父线程没被打断」？回执是否像工具结果而不是聊天消息？ |
| T6 | 展开治理聚合，按家族筛选，再收起 | 折叠时我能否知道数量/最大深度/状态？展开后是否过载？ |
| T7 | 把窗口缩到 380px（或点样张内置 380 视口） | 是否还能操作？标签/按钮/回执是否出界？ |

**盲测规则**：
- 三稿顺序随机（例如 V2 → V3 → V1），避免首因；
- 每步只记分数 + 一个词（如“清楚/拥挤/假/可信”），不写长评；
- 三稿完成后才允许看 NOTES 与实现说明；
- 最后做一次 30 秒「如果只能留一稿，你留哪一稿？为什么？」的强制选择。

### 5.2 机器辅助采集（每稿同一脚本，同一视口）

**采集矩阵**：5 场景（live / archived / idle / large / fullscreen）× 4 视口（1600×980、1280×800、720×900、380×720）；每个组合 1 张 PNG（记录 CSS 尺寸与 DPR）+ 1 份 JSON。

**每张图/每个场景必须落盘的字段**：

```json
{
  "sample": "v1|v2|v3",
  "viewport": {"w": 1600, "h": 980, "dpr": 1},
  "scene": "live|archived|idle|large|fullscreen",
  "fullscreenElement": false,
  "nodeCount": 0,
  "labelCount": 0,
  "visibleLabelCount": 0,
  "governance": {"count": 0, "maxDepth": 0, "running": 0, "completed": 0, "terminated": 0},
  "statusCounts": {"running": 0, "completed": 0, "terminated": 0, "blocked": 0, "requested": 0, "unknown": 0},
  "receipt": {"count": 0, "userMessagesAdded": 0, "parentInterrupted": false},
  "overflow": {"scrollWidth": 0, "clientWidth": 0, "horizontal": false},
  "labelBoxes": [{"id": "", "x": 0, "y": 0, "w": 0, "h": 0}],
  "overlaps": 0,
  "consoleErrors": 0,
  "screenshot": {"path": "", "w": 0, "h": 0}
}
```

**交互清单机判**（脚本逐项执行并记录 `ok/time`）：
- 场景切换：5 个 scene 按钮全部可达、切换后节点数/标签策略符合预期；
- hover：非全屏 hover 1 个节点 → `visibleLabelCount` 0→1→0；
- fullscreen：进入/退出 → `fullscreenElement` 翻转；退出后状态快照深等；
- 终止：无理由/有理由两态 → 回执 JSON 的 `userMessagesAdded=0`、`parentInterrupted=false`（样张是演示字段，但必须存在）；
- 归档：展开/只读/返回 → 终止按钮 disabled；
- 治理：折叠/展开/筛选 → 计数/最大深度与数据表一致；
- 380：`scrollWidth <= clientWidth`；按钮/回执/治理不越界；
- 性能：large 场景 pan/zoom 120 帧，记录 rAF p50/p95；标签密度 = `visibleLabelCount / nodeCount`。

**RED 先证**（样张层也要）：
- 故意断言「非全屏 `visibleLabelCount > 0`」→ 必须失败；
- 故意断言「全屏 `visibleLabelCount=0`」→ 必须失败；
- 故意断言「380 有横向溢出」→ 必须失败；
- 若任一反事实通过，说明探针/选择器没有命中目标，判「当前不可判定」。

**器械自检**：
- 每场景 `[data-scene]`/`[data-label]`/`[data-node-id]` 命中 >0；
- `document.fullscreenElement` 变化事件确实发生；
- 视口尺寸 = 设定值；截图尺寸 = CSS×DPR（允许 ±1）；
- 无 console error / pageerror；
- 文件为 `file://` 且无外部网络请求（样张硬约束）。

### 5.3 三稿对比矩阵（建议直接贴入裁决表）

| 维度 | V1 eukaryon | V2 garden | V3 orbit |
|---|---|---|---|
| 第一眼气质 | 暗色等轴测、暖墨、最接近参考 D1 | 明亮纸感、建筑图板、最易长时间读 | 深青轨道、最强空间聚焦 |
| 默认标签 | 非全屏隐藏 | 非全屏隐藏 | 非全屏隐藏 |
| 全屏标签 | 常显 + hover 增量 | 常显 + LOD + 右侧信息板 | 常显 + LOD + 常显增量行 |
| 回合收纳 | 5 盘回合架 + 历史只读 | 回合册 + 按日归档 + 行展开 | 侧栏回合列表 + 归档总览 + 只读回放 |
| 治理聚合 | 右下治理平台（7 / d4 / 2 运行） | 右下治理温室（7 / d3 / 2 运行） | 治理舱（6 / d3 / 4 运行） |
| 终止回执 | C2 单点终止 + 回执 JSON | C1 终止 + 级联/上递 + 回执 | C 终止 + 回执抽屉 + 事件流 |
| 全屏 | 真实 API + 沉浸回退 | 真实 API + 沉浸回退 + 信息板 | 真实 API + 伪全屏 + 侧栏抽屉 |
| 380px | 已做四档无溢出 | 已做 1024/720/380 | 已做 720/380 + 实际 500 视口 |
| 主要风险 | 暗色细节依赖 hover；大 N 标签抽稀 | 纸面低对比；覆盖层遮挡 | 信息密度高；放射布局不表达派发顺序 |
| 人类一句话裁决 | ______ | ______ | ______ |

### 5.4 三稿对比的采信边界

- 样张的「状态正确」是 mock 状态，**不能**用来证明生产状态链修复；
- 样张的「终止回执」是演示字段，**不能**替代核侧 `task part`/`cancelReason`/父消息 role 差集；
- 样张的「380 无溢出」只证明样张布局，不证明生产 Panel 在 380px 下的标签/动作/回执；
- 任何「三稿都很顺」的结论，必须附带上面的 JSON 矩阵与至少 20 张截图（5 场景 × 4 视口），否则只能算观感记忆。

---

## 六、哪些现有测试必须重写，而不是追加

> 判定标准：如果一条测试的**断言对象**与人类目标不在同一层（字段 vs 视觉、mock vs 真实、记录 vs 阈值），追加只会增加噪音，必须重写断言语义。

### 6.1 必须重写

| 测试 | 现状问题 | 重写方向 |
|---|---|---|
| `ClusterTreePanel.f27b1.test.tsx` | 静态 `STATES` 输入 + data-attr 断言；证明组件忠实度，不证明状态来源 | 拆两层：① 纯模型（保留 `clusterTree.test.ts`）；② **真实 registry + useDelegatedSessions + buildClusterTree** 集成；断言「核 busy ⇒ bucket=running」；保留 navChain 案 |
| `ClusterTreePanelF6.f27f6.test.tsx` | 单次、中位数、50ms 预算、`mountMs` 不限；与 C1 16.7 不一致 | 3 次独立跑 + p95 + 明确 C1-strict；`mountMs` 设上限；分「Viewport-only」与「Panel 全路径」两个口径；合并跑与隔离跑都必须记录，不得用隔离跑替代合并跑 |
| `ClusterTreeViewport.f27e.test.tsx` | 性能用例只 `console.info`，断言仅 `>0` | 把「记录」改为「阈值断言」；无阈值时标 `当前不可判定`，不得计入绿；增加 380/标签/真实 Panel 路径 |
| `ClusterTreeTrigger.test.tsx` | data-attr = 呼吸；Entry 直接 apply registry | 断言 computed `animation-name/play-state/opacity` 周期；用真实事件源（桥/主进程）驱动；增加 `prefers-reduced-motion` |
| `ClusterTreeActions.f27f.test.tsx` | `actions` 全 mock，只测按钮编排 | 用真实 `useClusterTreeActions` + IPC mock 边界；断言核侧终态、父消息 role 差集、父 turn 连续性、动作收据唯一 |
| `R18J2OrphanFinishBuffer.test.ts` | R1/R6 把「finish 先到 → 新块 DONE」写成期望 | **反转语义**：无 busy/无证据的 finish 必须 `UNKNOWN` 或隔离；ref-only 不得跨 child 误配；先证新用例能红；这是产品修复的“红先证”基线 |
| `clusterIso.test.ts` | 只测 12 节点数学 | 扩到 80+/深度 6；380px 标签裁切；hover/全屏/缩放后的标签框；与真实 DOM 的 computed style 对照 |
| `F4` 验收判据（`checklist.md:171` / `tasks.md:194`） | 把父会话 kernel user 消息命中当通过；未区分可选留言与终止理由，未验证父线程不中断 | 改为：结构化 tool-result、UI 隐藏、`userMessagesAdded=0`、`parentInterrupted=false`、父 turn 继续；可选留言单独走「上级 subagent 收件」判据；旧判据作废并留引文 |

### 6.2 保留并追加（不要重写）

| 测试 | 保留理由 | 追加 |
|---|---|---|
| `clusterTree.test.ts` | 纯函数/9 态桶/孤儿/环/1110 节点是扎实的模型基线 | 追加「冷启动 unknown」与「回合过滤」纯函数；保留现有 |
| `subagentState.test.ts` | 转移合法性是必要约束 | 追加「终态→failed 证据门」与「unknown→running 契约决策」；Fva2B3 必须纳入闸门 |
| `arbitrationState.test.ts` | 单调键/cleared/tombstone 逻辑完整 | 追加「跨回合 overlay 不泄漏」 |
| `clusterActionsContract.test.ts` | 契约投影锁定 | 追加「动作收据字段」与父消息语义 |
| `navPath.test.ts` | 导航链完整 | 追加「根/孤儿/跨回合」 |
| `ClusterTreeArbitration.f27b6.test.tsx` | 叠加态不改 state/6 桶 | 追加「治理聚合中的仲裁徽标」 |

### 6.3 新增测试文件建议

- `ClusterTreeStateIntegration.f27.test.tsx`：registry + useDelegatedSessions + buildClusterTree 的真实装配，注入 start/finish/busy 序列，断言 0.5s 内不 completed。
- `ClusterTreeVisualContract.f27.test.tsx`：computed style（label opacity/border/fullscreen visibility）、420/380 布局、hover。
- `ClusterTreeTurnHistory.f27.test.tsx`：两回合、归档、只读、跨回合无泄漏。
- `ClusterTreeGovernanceAggregation.f27.test.tsx`：三家族、深度 1/2/3、折叠计数/最大深度。
- `ClusterTreeTerminationParent.f27.test.tsx`：终止 + 父消息 role 差集 + 父 turn 继续 + 动作收据唯一。
- `ClusterTreeColdStart.f27.test.tsx`：registry 空 + 核会话存在 → unknown → 水合。
- `ClusterTreeFullscreen.f27.test.tsx`：API/回退、标签策略、退出恢复。
- `mdlt_cluster_state_matrix.py` / `mdlt_parent_receipt.py` / `mdlt_fast_terminate.py` / `mdlt_turn_archive.py` / `mdlt_governance_depth.py`：见 §七。

---

## 七、双通道测试计划缺口（A 机械化 / B MDLT）

### 7.1 通道 A 缺口

| 缺口 | 现状 | 补法 |
|---|---|---|
| 状态获取链 | 只有进程内 wiring + placeholder | 真实 registry + useDelegatedSessions + Panel；核事件序列 fixture |
| 出生即完成 | R18J2 反向锁定 | 反转 R1/R6；新增「无 busy 的 finish 不得终态」 |
| 视觉契约 | data-attr | computed style + 截图 + 几何断言（label box） |
| 回合 | 无 | 两回合 fixture；归档只读；跨回合隔离 |
| 治理聚合 | 只有 role 字段 | 三家族 fixture；折叠计数/最大深度；主树不含治理 |
| 全屏 | 无 | Fullscreen API mock + label policy + 退出恢复 |
| 380px | 无 | browser mode 视口 380 + 溢出/裁切断言 |
| 父线程 | 无 | 核 message role 差集 + 父 turn 连续 |
| 性能 | 只记录/50ms | C1-strict p95 + 3 次复跑 + Viewport/Panel 分口径 |
| 已知红 | Fva2B3 不跑 | 纳入闸门；修复前 RED，修复后 GREEN；不得静默跳过 |
| 占位 | `expect(true)` | 删除或明确 `todo`，不得计入 passed |

### 7.2 通道 B（MDLT）缺口

| 缺口 | 现状 | 补法 |
|---|---|---|
| 观测动作发生性 | 打印 + 固定 sleep | 每条断言前先证锚点/注入/时间 origin/PID；0 命中 → 当前不可判定 |
| toggle 语义 | `cdp_open_tree` 无条件点击 | 先读 `[data-cluster-iso]`/`[data-cluster-panel]`，已开则不再点；记录 `wasOpen` |
| 冷启动/水合 | 无 | 重启后 0/100ms/500ms/1s/3s 采样；`registry.size=0` 证据 |
| 时间序列 | 单点 8s/12s | 250ms 轮询 30s；JSONL 每帧 `{t,nodeId,state,bucket}` |
| 父线程 | 无 | 终止前后拉父 message；role 差集；父 turn 继续；`deliveries` 计数 |
| 回合 | 无 | 两回合注入；归档/切回；节点 id 集按回合 |
| 治理 | 无 | 造/复用治理任务；depth 1/2/3；聚合计数 |
| 全屏/标签 | 无 | 真实 Fullscreen API；computed style；标签框 |
| 端口/多开 | 硬编码 9333/5173 | `EUREKA_SPECTRUM_OFFSET`；本实例 CDP；PID/端口 owner；禁止 baseline |
| 红先证 | 无 | 每案两跑；RED 期望 `AssertionError`；留存命令 |
| 时限 | 固定 sleep 无 deadline | 总 deadline ≤5min；连接/等待超时；断线即停 |

### 7.3 建议的两条新 MDLT 主脚本

1. `mdlt_cluster_state_matrix.py`
   - 注入 S05 的 A/B/C 提示词；
   - 轮询 30s，每 250ms 采样：DOM `[data-cluster-node]` 的 `{id,state,bucket,depth}` + 核 `/session/<id>/message` 的 `task part.status` / `cancelReason` / child `session.status`；
   - 输出 JSONL + 断言：任何 `t<child completion` 的 `bucket=completed` → RED；
   - 记录 `timeOrigin`、dev offset、PID/端口 owner、prompt 注入命中。
2. `mdlt_parent_receipt.py`
   - 终止前后拉父会话完整 message 列表；
   - 断言 `user` role 差集 = 0；父 turn 继续；C 终止以 tool-result/隐藏通道出现；
   - 同时检查 `events.jsonl` / submission ledger 的 action receipt 唯一。
3. `mdlt_turn_archive.py` / `mdlt_governance_depth.py` / `mdlt_fullscreen_labels.py` 分别覆盖 S08/S09/S11/S12。

---

## 八、复算命令与证据索引

> 本次未执行；以下命令供复核者复跑。`node.exe` 须经 Python subprocess 调用（`AGENTS.md` 工具链约束），不得在 PowerShell 直接调。

```powershell
# A 通道（示例：只跑 f27 子集；注意这不是全量）
python test_reports/f27/final_tech/run_vitest.py <log_name> browser `
  src/renderer/src/pages/agents/components/__tests__/ClusterTreePanel.f27b1.test.tsx `
  src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.test.tsx `
  src/renderer/src/pages/agents/components/__tests__/ClusterTreeViewport.f27e.test.tsx `
  src/renderer/src/pages/agents/components/__tests__/ClusterTreeActions.f27f.test.tsx `
  src/renderer/src/pages/agents/components/__tests__/ClusterTreeArbitration.f27b6.test.tsx `
  src/renderer/src/pages/agents/components/__tests__/ClusterTreePanelF6.f27f6.test.tsx

# 关键反例（应红；若绿说明判据未命中）
# 1) R18J2 R1 当前期望 DONE；修复后应改为「start 后仍 running」
# 2) Fva2B3 当前应红（unknown→running 无边）；确认它是否被闸门执行
```

**证据索引**：

| 证据 | 路径 | 用途 |
|---|---|---|
| 状态根因 | `test_reports/f27/redesign/audit/state_projection.md` | 出生→idle→completed 的生产链；本文件配套 |
| 状态追踪 | `test_reports/f27/redesign/audit/state_projection_trace.json` | 逐节点/逐帧证据 |
| 合并 browser 日志 | `test_reports/f27/b6/final_all_browser4.log:11,21,34-63` | 42 passed、Panel 38ms、act 警告 |
| F6 隔离跑 | `test_reports/f27/b6/f6_c1_final_b.log:8` / `f6_c1_final_c.log:8` | 16.40 / 16.10 的来源 |
| F6 决策 | `test_reports/f27/wp-f/F6_DECISION.md:27` | 声称 16.10/16.40 ≤16.7 |
| 真实 UI 报告 | `test_reports/f27/live_iso/REPORT.md:18-35,45-50` | 早期 1 running/1 completed；终止后 bucket 缺陷 |
| 当前样张 | `test_reports/f27/iso_review/screenshots/live_tree_panel.png` | 352×410；7 节点全「已完成」；标签底部裁切 |
| 终止后样张 | `.../live_tree_panel_after_terminate.png` | 3 节点；1 running/1 completed/1 terminated |
| 生产 Label CSS | `ClusterTreeIso.tsx:712-729` | 常显 + 1px 硬边；hover 只改边框色 |
| 生产面板文案 | `ClusterTreeIso.tsx:459-462,493-498` | SOLVER FIELD / 求解器=… |
| F4 旧判据 | `checklist.md:171` / `tasks.md:194` | 父会话 kernel user 消息命中 |
| 人类第 7 条 | `20261022_模块0_f27集群树视觉交互重构.md:24` | 禁止注入 user 消息 / 不打断父线程 |
| 人类第 5 条 | 同文件 `:22` | 刚启动即已完成；测试有覆盖缺陷 |
| 出生即 DONE | `R18J2OrphanFinishBuffer.test.ts:145,163-195,307-311` | 测试反向锁定 |
| finish 映射 | `subagentCallbacks.ts:409-451` | 任意非失败 token → DONE |
| registry 默认 | `subagentState.ts:462-466` | 未登记 → requested（不是 unknown） |
| 已知红 | `Fva2B3UnknownRunningEdge.test.ts:26-57` / `vitest.config.ts:305` | unknown→running 无边；闸门未跑 |
| 占位测试 | `subagentStateWiring.test.ts:239-242` | `expect(true).toBe(true)` |
| MDLT 探针 | `cdp_open_tree.py:26-31` / `cdp_ensure_tree.py:23-29` / `cdp_screenshot_tree.py:29-48` | 无断言 / 无条件 toggle / 只裁图 |
| 注入探针 | `cdp_send_prompt.py:46-51` / `cdp_terminate.py:27-38` | 固定 sleep + 单点 + 仅 DOM |
| 样张 | `test_reports/f27/redesign/v1-eukaryon/index.html` 等 | 三稿试玩 |

---

## 九、交接状态（三段）

- **(1) 工程过程**：读人类 16 条裁决 + f27 四锚 → 逐行审计 10 个测试文件与 4 个状态/渲染实现 → 重判 `b6`、`wp-f`、`iso_review`、`live_iso` 证据 → 对照 `state_projection.md` 根因 → 产出本覆盖审计与 14 条长尾场景 → 给出三样张试玩剧本与「重写/追加」清单。
- **(2) 交接状态**：**审计已完成**；**未执行任何测试**；**未修改生产代码**。本文件为只读结论。现有 F1–F6 机器闸门对旧字段/计数成立；对人类第 4–13 条中的相关目标（尤其 5/7/10/11/12）**未覆盖/当前不可判定**。
- **(3) 最终结果**：产出 = 本文件（`test_reports/f27/redesign/audit/test_coverage.md`）；配套 = `state_projection.md` / `state_projection_trace.json`。下一步建议：① 先反转 `R18J2` 语义并修 `settleFinishOnBlock` 默认 DONE；② 把 S01/S05/S07 做成 MDLT 主脚本；③ 重写 F4 验收与 PanelF6 性能口径；④ 再谈人类坐签。
