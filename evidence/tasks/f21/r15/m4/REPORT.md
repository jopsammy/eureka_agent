# F21 R15 Lane m4 报告：子会话首次点击加载缓慢——量化 / 根因 / 优化 / 加载演出设计

> 体：general subagent · 2026-10-11 · 只读调查（零产品代码改动、未重启 dev、未杀任何进程）
> 证据目录 = `test_reports/f21/r15/m4/`（12 个探针脚本 + JSON 全部留档）
> 器械：CDP 9333（`f16_live/e1_cdp_lib.py`）+ 页内 rAF 逐帧采样 + store 订阅 + 主进程日志（`%APPDATA%/CherryStudioDev/logs`）+ 核直连 4096 / 桥直连 8770 / 渲染层直 invoke IPC。

---

## 一、结论摘要（TL;DR）

1. **冷路径（首次/脏打开）**：点击 → 视图切换 ~52–120ms → 加载启动 ~80–142ms → **GetHistory 全链 0.37 / 4.36 / 5.08 / 6.3 / 9.6s（5 次实测）** → REPLACE → 首内容帧 +229–319ms。**全程消息区零加载演出**（spin=0、无骨架、无文字，spin/working 全采样恒 0）——这就是「巨大空白」的真实形态：**5–7s 纯空白（最坏 9.6s），屏幕只剩子会话头部**。
2. **慢在哪**：不是核、不是 payload 大小，而是**共享桥（8770）的 24-worker 槽饱和排队**——核直连同一端点 **15–36ms**（136–284KB 全量）；桥直连常态 46–97ms，但窗口期 1.3–13.4s、`busy 24/24`、连接被拒（WinError 10061）、739 TIME_WAIT、峰值 ~200 conn/s 连接风暴。8KB 小会话照样 4.4s（16:21:17→21）。
3. **暖路径（已同步+有缓存+不脏）**：零拉取，内容与视图切换同帧原子出现（187–354ms）；但只展示本地子集，**可陈旧**（GOV 本地 2 条 vs 核 11 条，PD2 2 vs 6）。
4. **优化建议**：A1 加载演出（本报告 §六，最小成本止血）+ A2 hover 预取短 TTL 缓存 + A3「先画本地、后台对账」；B1 桥层 HTTP/SSE 槽位解耦（治本，给模块0）；B3 查连接风暴源。
5. **动画方案**：复用 `AgentWorkingIndicator` 模式（呼吸三点+2.2s 文案轮播+reduced-motion 降级），挂 `AgentSessionMessages` 消息区槽（`readOnly && 空 && topicLoading`），机判锚 `data-subagent-loading`，与 R14E `RunningPulse`（运行中）语义分工、视觉同语言。

---

## 二、时间线量化（核心）

### 2.1 冷路径（kernel fetch，真“首次”路径；页内 rAF 帧级采样）

| run | 会话（核 id） | 点击→切换帧 | 加载启动 | REPLACE | 首内容帧 | 空白窗（消息区） | 主进程日志 GetHistory |
|---|---|---|---|---|---|---|---|
| FRESH1 | `ses_ed6c…` 0oddfjwe8（15.7KB/6rec） | 61.8ms | 79.8ms | 449.8ms（2 条） | 723.8ms | 77→387ms | 16:20:07 同秒（<1s） |
| FRESH2 | `ses_ed6c…` h8obr5ld2（12.4KB/5rec） | 119.3ms | 142.1ms | **5220.9ms** | 5470.6ms | **139→5166.9ms（79 样本）** | 16:20:15→20（~5s） |
| FRESH3 | `ses_ed6d…` 71imz65hf（**8.0KB**/4rec） | 61.0ms | 80.1ms | **4436.2ms** | 4665.6ms | ~80→4430ms | 16:21:17→21（~4.4s） |
| FRESH4 | `ses_ed6e…` r8gvyae6v（18.4KB/4rec） | 62.5ms | 92.7ms | **9670.1ms** | （干扰未捕获①） | ~93→9660ms | 16:22:53→16:23:03（**~10s**） |
| COLD3 | `ses_ed6d…` 701v3pmxj（283.7KB/7rec，GN-004 长内容） | 51.6ms | 72.4ms | **6354.5ms**（2 条/20 blocks） | 6673.1ms | **68.5→6316.9ms** | 16:16:28→34（~6s） |

① FRESH4 期间并有他 lane 操作（见 §七·环境注记），REPLACE 后 24s 内 DOM 未捕获到消息 → 不采信该段。

**历史冷点击（15:42–15:50 人类准备时段，主进程日志对）**：GHOST 15:42:01→08（7s，且 15:42:01 与 15:42:05 **两次同会话并发拉取**，均 15:42:08 完成）、15:42:13→22（**9s**）；PD2 15:46:32→38（6s）、15:47:16→22（6s）；GOV 15:49:40→43（3s）；TWT 15:49:47→53（6s）；另有 15:49:13 一次 `kernel-unreachable`（拒连窗）。

### 2.2 暖路径（已同步+有缓存+不脏；零拉取）

| run | 会话 | 点击→切换帧 | 首内容（与切换同帧） | 稳定 | 拉取 |
|---|---|---|---|---|---|
| A/B/C（p6） | GHOST / PD2 / GOV | 313.2 / 234.3 / 226.7ms | 同帧 | 979 / 903 / 877ms | **无（store 零事件）** |
| R1–R4（p4） | GHOST×2 / PD2×2 | — | 238.5–273.7ms（首个可读样本） | 858–897ms | 无 |

> 暖路径切换本身是一次 **211–285ms 长任务**（React 重渲）。内容与切换同帧 = 帧级无空白。

### 2.3 分段归属（隔离测量）

| 段 | 实测量 | 隔离证据 |
|---|---|---|
| 渲染层点击处理 → 视图切换 | 51.6–205ms（冷）/ 187–354ms（暖）；长任务 211–430ms | rAF 帧采样（p6/p8/p11 JSON `frameStat`） |
| 挂载 → 加载启动（isSessionDirty→clearDirty→thunk） | ~10–70ms（切换帧后） | store 订阅 loading 边沿 |
| **GetHistory 全链（主进程+桥+核+转换）** | **0.37–9.6s**（主进程日志 p 值同） | 渲染层直 invoke `agent-message:get-history`（p13：GHOST **4859ms/ok/2msgs/8blocks/23KB**）；主进程日志 called→envelope |
| 其中：核侧处理 | **15–36ms**（136–284KB，3 轮 ×4 会话） | python 直连 `:4096/session/{id}/message`（p2） |
| 其中：桥侧转发 | 常态 46–97ms；**冷首触 624–7289ms**；窗口期拒连/秒级等待 | python 直连 `:8770/api/...`（p2、p16） |
| REPLACE → 首内容渲染帧 | 229–319ms | rAF 帧采样 |
| 稳定（含后续帧/滚动锚定） | 暖 +~0.6s；冷重会话 5.3–7.7s（含并发干扰） | settle 采样 |

### 2.4 payload / 条数 / 块数（核直连，p18）

| 会话 | 字节 | records | parts（text/reasoning/tool） | text 字符 |
|---|---|---|---|---|
| GHOST 审查出戏点 | 216,092 | 4 | 3/3/2 | 2,649 |
| PD2 微调第六章 | 139,112 | 6 | 6/5/8 | 3,841 |
| GOV GN-004 | 247,237 | 11 | 2/10/17 | 4,251 |
| MAIN 主会话 | 236,169 | 19 | 13/15/14 | 2,929 |
| 组A 编排 | 224,180 | 8 | 8/7/10 | 2,807 |
| GN-004 审查（长内容） | **283,696** | 7 | 6/6/8 | 4,441 |

- 主进程 `kernelMessagesToPersisted` 将连续 assistant records **合并为回合**（user 分隔）：GN-004 审查 7 rec → **2 条消息/20 blocks**（IPC envelope 23–30KB）；这是「长 GN-004 内容」的真实形态（reasoning+tool 大块，text 只占少数）。
- **重复拉取**：冷=每次全量 GET（无跨会话快照缓存）；历史 GHOST 出现**同会话双并发 GET**；FRESH4 dlog 见 24s 内 5 次 kernel thunk 派发。暖=0 拉取。

---

## 三、根因归纳

| # | 根因 | 证据 | 等级 |
|---|---|---|---|
| R1 | **每会话全量拉取、无持久快照缓存**：cold 每次全量；warm 零拉取但可能陈旧（GOV 2/11、PD2 2/6、GHOST 3/4） | §2.1/2.2、p13 | 高 |
| R2 | **拉取走共享桥 24-worker 槽（HTTP 与 SSE 混用）→ 环境性排队**：busy 22–24/24、healthz 单次 4.3–13.4s、拒连 10061 频发、739 TIME_WAIT、峰值 ~200 conn/s、backlog ~129、sseWriteMaxBatch 2.95s | p2/p16 + 会话期采样 | 高（主慢因） |
| R3 | **子会话视图零加载演出**：`showSessionLoading` 在 readOnly 分支不可达（`useSession(null,null)` ⇒ isSessionLoading 恒 false，且需 +1s）；空消息区无骨架/文案；故障期唯一信号=无 | 全部采样 spin=0/working=0；代码 `AgentSessionMessages.tsx:635-648,800-804` | 高（体验直因） |
| R4 | 渲染段固定成本：REPLACE→首内容 229–319ms，切换长任务 211–430ms（回合合并后大块重渲） | rAF/longtask | 中 |
| R5 | 重复/并发拉取放大桥负载：GHOST 双并发历史实锤；mount effect 在慢载期重跑派发多次 thunk | 主日志、p15 dlog | 中 |
| R6 | （观察）快速桩路径：个别首开以 ~235ms 显示本地桩消息（subagent 块 unknown/3 blocks + unknown 块，createdAt=开视图当时），**无 GetHistory、无 banner**；即「快但非权威」的阴影通道 | p8 COLD1/2 + p10/createdAt 复核 | 待定因（未闭合①） |

**桥饱和机制（代码级）**：`u0_http_bridge.py` = ThreadingHTTPServer + `BoundedSemaphore(24)`：每连接取槽（含长驻 SSE）；槽满→accept 循环阻塞→新连接积压在 backlog（实测 ~129）→超出即拒连。history 拉取与全部 SSE 同一令牌池 ⇒ SSE 繁忙即拖慢一切 HTTP。

---

## 四、优化选项（A/B/C 分级）

### A 级（本批可落地，体验直接受益）
- **A1 加载演出（§五方案）**：把 5–7s 空白变成可见的「正在加载委派代理」演出。成本=1 组件+1 条件+测试；风险=与既有工作态演出/运行标识的锚冲突（按 §五 用独立锚规避）。
- **A2 预取 + 短 TTL 缓存**：`DelegatedSessionItem` 的 `onPointerDown`（或 hover）即发起 `GetHistory` 预取（按 sessionId 去重 in-flight；结果 TTL ~30s 内存缓存），视图挂载时消费预取 Promise。代价：中（缓存失效/脏标联动）；风险：展示期数据陈旧（配合 A3 的「同步中」提示）。
- **A3 先画本地、后台对账**：cold 且本地有投影（store/Dexie 子集）时**立即渲染本地内容 + 顶部细条「同步中…」**，核快照到达后无跳变收敛（复用 isSameSnapshot 幂等）。代价：中；风险：陈旧印象（用显式条标示，不静默）。

### B 级（跨模块，需协调；治本方向）
- **B1 桥层隔离（给模块0）**：history 类短 HTTP 与长驻 SSE 拆槽/拆池（或专用小池），目标：SSE 满载时 HTTP P95 < 500ms；同时保留 `/healthz` bridgeCounters 观测。代价：桥参数/路由变更 + 压测；风险：资源占用（需重标定 N/worker）。
- **B2 会话历史持久缓存+指纹对账**：per-session 快照落 Dexie，指纹=核 message 总数/max id/updated；打开先快照渲染、后台核对指纹差异增量拉。代价：高（失效/漂移治理）；风险：需保持「核为唯一权威」纪律。
- **B3 连接风暴治理（给模块0/blackbox 线）**：查 739 TIME_WAIT、~200conn/s 突发的产生方（订阅重连/轮询扇出），收敛为复用/退避策略——这是 R2 的放大器。

### C 级（长线）
- **C1 流式优先显示**：打开即订阅 SSE 增量渲染（已有 `setupChannelStream` 管线），全量快照仅作后台对账——彻底移除对单次大 GET 的可见依赖。代价：高（顺序/回合合并正确性）；风险：与 GET 路径的收敛一致性。
- **C2 懒渲染/分片**：首屏只渲最近 N 条 + 滚动加载，压低 REPLACE→首内容段（当前 229–319ms）；对当前 2 条/会话收益小，对长会话必要。

---

## 五、动画设计方案：「正在加载委派代理」（方案级，不实现）

### 6.1 挂点与条件
- **组件**：新增 `SubagentLoadingIndicator`（模式复用 `AgentWorkingIndicator.tsx`：呼吸三点 8px + 文案轮播 2.2s + `usePrefersReducedMotion` 降级）。
- **挂点**：`AgentSessionMessages.tsx` 渲染槽（`NarrowLayout>ContextMenu>ScrollContainer` 首子位，即现 `showWorkingIndicator` 同位，`:789-791`）。只在**子会话只读视图**（`readOnly`）生效；主视图不挂（避免与发送工作态演出竞争）。
- **触发条件**（全派生自既有状态，不新增判定源）：
  ```ts
  const showDelegatedLoading =
    readOnly &&
    groupedMessages.length === 0 &&
    topicLoading &&                       // state.messages.loadingByTopic[sessionTopicId]
    historyState?.status !== 'unavailable'
  ```
  建议增强（覆盖 await isSessionDirty 的前置小窗）：`syncFromKernel` 冷分支进入时置本地 `syncPending=true`，落在 finally 清零，条件用 `(topicLoading || syncPending)`（组件内状态，不改全局判定源）。
- **撤除**：首条消息组渲染（条件自动翻转）/ loading 落 false / `unavailable`（撤演出、保留既有 banner+重试）/ 组件卸载（切视图）。

### 6.2 与 R14E RunningPulse 的关系
- 语义分工：`RunningPulse`=「**运行中**」（会话仍在写；落左栏条目/组头/下钻头部，锚 `data-subagent-running`）；本演出=「**加载历史中**」（落消息区，锚 `data-subagent-loading`）。两者可并存（运行中子会话冷开：头部绿点 + 消息区加载演出），同视觉语言（8px 呼吸点、同一动画基元）不互斥。
- 与 `AgentWorkingIndicator`（发送空白期，锚 `data-agent-working`）零条件重叠：子视图无输入栏，`showWorkingIndicator` 在该窗不成立；实现上建议抽公共 `BreathingDots` 原语避免第三份复制。

### 6.3 机判锚与无障碍
- `data-subagent-loading="true"`（容器）
- `data-subagent-loading-phrase="<当前文案>"`（轮播可机读）
- `data-subagent-loading-motion="full|reduced"`（降级判读，镜像 RunningPulse）
- `role="status"` + `aria-live="polite"`；`prefers-reduced-motion` → 动画停、固定第一条文案。

### 6.4 文案建议（与 R14E 工作态文案池同调性，2.2s 轮播可选；常量单点 `DELEGATED_LOADING_PHRASES`）
1. 「正在唤醒委派代理…」
2. 「正在调取分身记忆…」
3. 「灵脉回传中…」
（备选：「正在接驳下界分身…」。落点注释同 R14E：人类审定后改此一处。）

### 6.5 测试判据（双通道，实现批执行）
- **A 通道**：组件测试——加载态锚现形；2.2s 轮播（fake timers）；reduced-motion 静态；`groupedMessages>0`/loading=false/unavailable 撤除；**修前红**（新锚断言全红）。
- **B 通道 live**：冷（dirty）子会话点击 → ≤300ms 锚现形、全程在泊（逐帧采样）、首 `.message` 出现即撤；unavailable → 演出撤+banner 在。红侧：warm 打开（内容同帧）→ 锚缺席断言（可红）。器械自检：锚命中数>0 + nav 切换命中。

---

## 六、器械自检 + 红先证（记录）

1. **点击命中证明**：p4/p6/p8/p11/p12/p15 全部 deleg 运行 `clickHit=True`（capture 相侦听证明事件落在目标 `[data-delegation-key]` 元素），且切换后 `data-nav-current` = 目标会话 id；p6 起加 `elementFromPoint` 预验证。
2. **判据红先证**：p6 `E_RED` run——对不存在目标轮询 8s，判定逻辑未匹配、`timedOut=True`（判据可红，非恒真）；p8 `needExpand` 流程内亦验证了目标缺席即中止（no-el 分支实触发于 FRESH5）。
3. **观测动作发生性**：全部 rAF 帧/长任务/存储边沿均实际产生（`nFrames` 40–565/run）；核/桥/主进程三方时间戳互证（§2）。
4. **脚本纪律**：全部 ≤280s；无窗（python 单发子进程）；零进程创建/终止；页内 patch（`store.dispatch` 记录器）运行后已还原（p17：`dispatchIsOrig=true`，残留 `__m4s` 已删）。

---

## 七、证据路径与环境注记

- **脚本/JSON（本目录）**：`p1_recon(.py/.json)` 侦察；`p2_endpoint_timing` 核/桥直连计时；`p3_dirty_recon` 初始态；`p4_runs.json` 点击 v1；`p6_runs.json` 点击 v2（帧级，含 E_RED）；`p7_children_scan.json` 旧根子会话扫描；`p8_cold_runs.json` 冷路径首测；`p10_store_dexie.json` 桩消息复核；`p11_branch_probe.json`/`p12_probe2.json`/`p15_probe3.json` 分支+帧级冷测；`p13_ipc_timing.json` 渲染层直 invoke；`p14_bundle_check.json` 线上 bundle=磁盘源码；`p16_bridge_saturation.json` 桥饱和采样+netstat；`p18_payload_summary.json` payload 结构。
- **环境注记（重要）**：本 dev（5173/9333）在测量期间**存在他 lane 并发操作**（观测到非本探针的点击事件、会话切换、乃至换根；主日志见多个陌生会话的 GetHistory "brand-new session"）。所有结论均以**主进程日志/端点直测/三方交叉**采信；受污染 run 已标注。
- **§4.16 遵循**：单脚本 ≤5min、deadline 内置、无长循环、无可见窗、未创建常驻进程；未改产品代码、未重启 dev。

---

## 八、未闭合项

1. **COLD1/2 快速本地/桩路径未定因**（~235ms 出桩、无 GetHistory、无 banner；桩=subagent 块 unknown 的 assistant 消息，createdAt=开视图当时）：候选=(a) `isSessionDirty` IPC 挂起/异常触发 catch 回退；(b) SSE 重放桩；(c) 并发 lane 干扰。需安静窗口复现定位。
2. **FRESH4 异常**：点击事件 20.8s 迟到、REPLACE(9.67s) 后 24s 内 DOM 未捕获内容——疑并发污染，未闭合。
3. **桥连接风暴来源未归因**（739 TIME_WAIT / 峰值 ~200conn/s / accepted 34k+）——建议模块0 专项（与 §四-B3 同）。
4. 桥饱和对「单次测试时限」的影响：本轮单 run ≤25s 均满足；但生产活测若落在饱和窗，冷开可 9.6s+，需登记为环境性风险。
5. 渲染段容量化仅到 19-rec 会话（MAIN）；更长会话的渲染成本未测。
6. 曾观察到主会话 dirty=true→false 的无 GetHistory 流转（16:10→16:13）——与 #1 或 #3 可能同源，未定因。
