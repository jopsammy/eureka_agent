# F21 R17 Lane D4 —— 治理尾链三处滞后的机制细分（只读）

> 日期：2026-10-11（23:0x-23:5x） · 环境：dev 实例已全停，**未启动任何 dev/核/桥**；按 §4.16 纪律：只读调查（读代码 + 读既有证据/日志），单脚本 deadline ≤90s、无窗、无残留。
> 输入：R16 n4 证据（`test_reports/f21/r16/n4/`：`n4_final_events.json` / `n4_kernel_data.json` / `n4_result.json`）+ 本批新增交叉证据（cherry 主进程日志 20:39-20:41 窗口 / 桥 stderr 日志 / 核日志 / `.anchors/` mtime / 提交库检索）。
> 口径更正：任务书所述「委派卡更新相对治理会话 tu +5.4s」经本次细分，其载体 = **15s 级轮询自愈相位**（非固有传输时延）；详细机制见 §二-B。

---

## 零、结论速览

| 链 | 机制一句话 | 根因层位 |
|---|---|---|
| A 活动解除（J1 口径背景） | `AgentSessionInputbar` 的 `isLoading = canAbort ‖ delegatedRunning`——**`delegatedRunning`（委派块未收口）是保持 pause 在场的主项**；核回合完成 +13.1s 时它仍为真，直至委派块被收口才同刻消失。 | 渲染层组合条件（OR 项耦合治理链） |
| B 委派卡更新（J2） | 非 submission 路径的 `subagent-finish` 在 **prompt 投递即发布**（早于块创建 246ms、早于锚点落盘 6.2s）；两份 frame 均被渲染层 **"No matching SUBAGENT block found" 丢弃**（start 异步登记 → finish 先到；且 finish 载荷被主进程映射与桥侧双路径**都不带 childSessionId**，只能按 ref 匹配）⇒ 卡滞留 WRITING ⇒ 直到 **15s 轮询自愈**（bridge 无记录 → task 核态腿 kernel-idle='succeeded'）才收口：**04.279 查询 → 04.453 DONE**。 | 事件语义（近似 finish）+ 投递乱序 + 无窄腰缓冲 + 轮询相位 |
| C 组头计数收敛（J3） | 计数由 `ToolBlockGroup` 渲染期从块表推导；+13.3s 时块表为两段折叠组（3/2/2 + 1/1/1），**20:40:07 一次消息重物化（GetHistory）** 后重新分组为单组 4/3/3 ⇒ +29.2s DOM 收敛。收敛时刻绑定于「下一次消息重物化」，非流式完成。 | 渲染层重物化时机（上游触发源未闭合） |

**跨链耦合（对 J1 修复的关键提示）**：J1 与 J2 **共享同一收口点**——`delegatedRunning` 读状态机投影，其 false 化由委派块收口（自愈/ finish）驱动，与卡片同一次 React 提交；**若 J1 修复保留 `‖ delegatedRunning` 项，活动解除仍会被 J2 的收口延迟连带**（当前磁盘上 J1 修复尚未落盘——本会话观测内 `AgentSessionInputbar.tsx` mtime 仍为 10/7）。

---

## 一、证据时间轴（全部同源：页面墙钟 / 桥 stderr / cherry 日志 / 核日志；t=0 = send 1791722378787 = 20:39:38.787）

| rel | 时刻 | 事件 | 来源 |
|---|---|---|---|
| +0 | 20:39:38.787 | 注入（send_key） | n4_final_events |
| +10.06s | 20:39:48.846 | 桥发布 start#1 `ref=S2:步1`（**无归属** sessionID=None）——`_spawn_homura` 显式上报路径 | bridge_stderr:14521 |
| +10.07s | 20:39:48.857 | E28 归属补发启动（B2 信号到达，与 spawn 竞态窗口内） | bridge log 6539377 |
| +10.19s | 20:39:48.979 | **桥发布 finish#1（无归属）**——非 submission 路径「prompt 成功≈完成委派」最近似判定点 | bridge log 6539379 |
| +10.23s | 20:39:49.014 | 桥发布 start#2（带归属，childSessionId=ses_ed50602bcffe…） | bridge log 6539382 |
| +10.24s | 20:39:49.028 | 桥发布 finish#2（带归属，**但无 childSessionId**） | bridge log 6539383 |
| +10.44s/+10.53s | 20:39:49.231/.319 | 桥收到 child-status 查询 ×2（主进程 T-03 一次性对账 + 渲染层首查） | bridge_stderr:14534/14536 |
| +10.5s | 20:39:49 | **渲染层 `[subagent-finish] No matching SUBAGENT block found` ×2**（childSessionId=null） | cherry 5455/5465 行 |
| +10.49s | 20:39:49.274 | DOM：委派卡「Homura 正在被委派…」出现 + activity `svgPause=1` | n4_final_events +10487 |
| +16.2s | 20:39:55 | **`.anchors/S2_步1.json` 落盘**（mtime） | `.anchors/` 磁盘实证 |
| +20.28s | 20:39:59.068 | 治理会话（Homura#1）tu（n4 口径）；核日志 20:39:59.059 "exiting loop"；20:39:59.16 mirror idle | n4_result + 核日志 524632 + cherry F20-MIRROR |
| +24.78s | 20:40:03.569 | 桥 child-status 查询 #4（**10.02s 于 #3——主进程门控扫描 10s 节拍**，`gateState.ts:44`） | bridge_stderr:14575 |
| +25.49s | 20:40:04.279 | 桥 child-status 查询 #5（**≈15.0s 于渲染层首查 .319**——自愈 tick） | bridge_stderr:14578 |
| +25.66s | 20:40:04.453 | DOM：卡「Homura治理锚点已写入 S2:步1」；activity `svgPause 1→0`（+25.67s） | n4_final_events +25666/67 |
| +28.88s | 20:40:07.665 | 核日志：探测会话 message 拉取 ×3；cherry "GetHistory called / persisted converted=2" | 桥日志 6539440 + cherry 5770 |
| +29.09s | 20:40:07.876 | U2 B8 对账：`checkpoint 'S2: 步1' 在 U1 日志中无记录` | bridge log 6539443 |
| +29.2s | 20:40:08.0 | DOM：组头计数 3/2/2→4/3/3、i2 组→文本 113 字、i3 移除（收敛） | n4_final_events +29201 |

---

## 二、三条链的机制图（文字 + 代码锚）

### A. 活动状态链（J1 口径背景）

```
send → (messageThunk.ts:1034) setTopicLoading(true)
     → Inputbar: loading=loadingByTopic[topic]  (useMessageOperations.ts:36; Inputbar.tsx:168)
活动指示（svg.lucide-circle-pause）显示条件（AgentSessionInputbar.tsx:627）：
   isLoading = canAbort ‖ delegatedRunning
     ├─ canAbort = isTopicRunning(loading) ∧ streamingAskIds.length>0   (AgentSessionInputbar.tsx:378)
     └─ delegatedRunning = delegatedBlocks.some(b => childSessionId? runningChildIds.has(...) : isActiveBlockStatus(b.status))
                                                          (AgentSessionInputbar.tsx:389-392；runningChildIds ← 状态机投影)
解除路径：
   核回合完成（+13.1s）→ 流收口 → messageThunk.ts:3207-3209 的 adapter.finally：setTopicLoading(false)
   但 delegatedRunning 仍真（块 WRITING）⇒ isLoading 仍真 ⇒ pause 在场
   块收口（自愈 04.453）→ registry ingest（AgentChat.tsx:391 / subagentCallbacks.ts:589）→ 投影翻转
   ⇒ delegatedRunning=false ⇒ pause 消失（与卡片同一提交；实测 +25.67s 与卡片 +25.66s 同刻）
```

**判定**：n4 观测「活动解除 +12.6s（对核完成）」**不是独立第三条链**——它就是 J2 收口滞后在输入栏的投影。J1 修复（改挂核回合完成）若仅改 `canAbort/loading` 而**不动 `‖ delegatedRunning`**，则解除时刻仍由委派块收口决定 ⇒ 需明确取舍（详见 §四-J1 交互）。

代码锚（当前磁盘态）：
- `AgentSessionInputbar.tsx:627` `isLoading={canAbort || delegatedRunning}`；`:389-392` `runningChildIds/delegatedRunning`；`:378` `canAbort`。
- `InputbarCore.tsx:620-628` `if (isLoading) { … <CirclePause size={20} … /> }`。
- `newMessage.ts:132-135` reducer `setTopicLoading`；`useMessageOperations.ts:36` selector；`messageThunk.ts:3207-3209` finally 释放。

### B. 委派卡更新链（J2）

```
桥侧（Python）：
  _spawn_homura（u0_governance_consumer.py:605-699）
    ├─ submission 路径：不在此发 finish；_schedule_terminal_observation（:679）→ 子会话终态结算
    │    → report_submission_execution（:1759-1792）发 finish【带 childSessionId】
    └─ 非 submission 路径（本例）：prompt 投递成功即发 finish（:680-695）【不带 childSessionId】
         + E28 归属补发（:541-603）复刻 start（带 childSessionId）/finish（不带）
主进程（cherry main）：
  turn-listener → processKernelEvent → mapSubagentFinish（EurekaAgentService.ts:600-611）
     ★ rawValue 仅 {type,ref,anchorPath,status,decision}——**childSessionId 被丢弃**
  start 走异步登记（registerChildSession → 流桥 → 再 emitChunk）⇒ **finish（同步 emit）可先于 start 到达渲染层**
渲染层：
  handleSubagentFinish（subagentCallbacks.ts:566-599）→ findBlockIdByKey（:236-261）
     ├─ childSessionId 主键：本帧为 null/空 ⇒ 不可用
     └─ ref 回退：refToBlockIdMap 由 handleSubagentStart 落块时写入（:506/:519）——**块未建/尚未处理 ⇒ miss**
  ⇒ warn `[subagent-finish] No matching SUBAGENT block found`（:570）——**无缓冲/无重试/无待配对接**（丢弃）
自愈兜底（AgentChat.tsx:326-500）：
  runHygienePass（挂载/块变更 + 15s 周期 :495-500；冷却 SELF_HEAL_LOOKUP_COOLDOWN_MS=15_000 :96）
  → getGovernanceChildStatus（:355-356）→ 主进程 queryGovernanceChildStatusChain（EurekaAgentService.ts:3223）
     → 桥查询：非 submission 子会话 **无记录（ok:false）**（u0_governance_consumer.py: query_submission_by_child_session）
     → `data.ok===false` 分支（:3229-3239）→ settleTaskChildFromKernelTruth（:3584）
        → 核 busy 表不含 ⇒ {ok:true, status:'succeeded', decision:'核态对账：task 类子会话回合已收口（kernel idle）'}
  → 渲染层 mapMadokaStatus=succeeded ⇒ DONE（:392-396）→ 卡更新【04.453】
```

**5 次 child-status 查询归因（桥日志全量）**：`.231`=主进程流桥 T-03 一次性对账（`EurekaAgentService.ts:3023`）；`.319`=渲染层首查（块生成即查）；`53.547`/`03.569`=主进程门控扫描 10.02s 节拍（`gateState.ts:44 GATE_POLL_INTERVAL_MS=10_000`；其结果只更新门控态，**不改卡**）；`04.279`=渲染层自愈 tick（≈15.0s 相位）。

**「+5.4s（对治理 tu）」的真相**：治理 tu(+20.28s) 落入渲染层 15s 自愈相位中间；下一次 tick 在 +25.49s ⇒ 查询 → DONE +25.66s。**延迟 = 轮询相位差（0~15s 均匀分布），非传输固有**。同时刻事实：卡片 DONE 时锚点文件已落盘（+16.2s）且子会话已 idle（+20.3s）——**自愈结论正确**。

**附带语义缺陷（修复方向的决定性依据）**：非 submission 路径的 finish 在 **prompt 投递即发布**（+10.19s），早于锚点落盘（+16.2s）6 秒。当前卡文本 `message.subagent.done = "治理锚点已写入 {{ref}}"`（zh-cn.json:2589）——**若该 finish 及时送达并被匹配，界面将提前 6s「谎报已写入」**。即：本例卡片滞后与「快而失真」是同一语义缺口的两面。

### C. 组头计数收敛链（J3）

```
渲染推导：MessageBlockRenderer（Blocks/index.tsx:304-334）
  → groupSimilarBlocks（:232-294）→ groupCompletedExecutionBlocks（:147-190）
     折叠判据全部完成 ∧ 末执行块后有正文（:131-144）；**折叠遇 SUBAGENT 块切段**（:177-185）
  → 段数组 → ToolBlockGroup（:361-366）→ GroupHeaderContent（ToolBlockGroup.tsx:252-333）
     计数 = blocks.filter(TOOL/THINKING/MAIN_TEXT).length（:255-262）——**纯渲染期推导，无独立存储**
实测块表形态：
  +13.29s（回合完成判定落定后）：【组 A 3工具/2思考/2消息】【卡 S2:步1】【组 B 1/1/1】【i3】——委派卡把折叠切成两段（f8 规则）
  +29.2s： 【组 A' 4工具/3思考/3消息】【卡】【i2 变为 113 字文本】【i3 移除】——两段并一段 ⇒ 计数「收敛」
近似驱动（实证）：+29.1s 前 1.3s 发生 20:40:07.665 探测会话消息重拉（cherry 主进程 "GetHistory called/persisted converted" +
  核 message GET ×3）——**块表重物化 → 重分组 → 计数更新**。收敛时刻绑定「下一次消息重物化」，非流式完成时刻。
上游触发源：**未闭合**（见 §五-3）；候选 (a) AgentSessionMessages syncFromKernel effect 重跑
  （deps 含消息计数 :192/:254；分支条件 dirty‖无缓存‖未同步‖疑云 :220），(b) F19 R4a 订阅期补产，
  (c) R15 Lane E 后台对账——实测期间无 subscribe/unsubscribe/dirty 事件落盘（cherry 窗口全量扫描），三候选中 (a) 最可能（计数或疑云边沿），本批证据不可终判。
```

**影响面**：J3 纯展示层（计数与分组形态），对内容可见性无影响——优先级低于 J2。

---

## 三、证据对齐（交叉验证表）

| 机制断言 | n4 证据 | 新增交叉证据（本批只读采集） |
|---|---|---|
| 卡创建 +10.49s | `n4_final_events` block_add/block_header +10487 | 桥发布 start#2 20:39:49.014（bridge log 6539382） |
| finish 先到、块后建（乱序） | — | 桥 finish#2 发布 49.028 < DOM 卡 49.274；渲染层 "No matching" ×2（cherry 5455/5465）；start 异步登记链（EurekaAgentService handleSubagentStart） |
| finish 无 childSessionId | 渲染层 warn `"childSessionId":null` | 非 submission finish 桥侧无该键（consumer :680-695/:581-593）+ 主进程 mapSubagentFinish 丢键（:600-611）双重实证 |
| 卡收口=轮询自愈 | +25666 卡 DONE | 桥查询 #5 20:40:04.279（bridge_stderr:14578）→ DOM 04.453；渲染层首查 .319 → Δ≈15.0s；`SELF_HEAL_LOOKUP_COOLDOWN_MS=15_000`、周期 setInterval（AgentChat.tsx:96/:498） |
| 自愈「succeeded」来源=核态腿 | — | 提交库检索 `submission_events.jsonl` 2165 行 **0 命中**两个子会话 ⇒ 桥必然回无记录 ⇒ `data.ok===false` → 核 busy 腿（EurekaAgentService.ts:3229-3239/3584-3614） |
| 治理 tu 时刻 | `n4_result` tu_rel=+20281 | 核日志 "exiting loop" 20:39:59.059；cherry mirror idle 20:39:59.16 |
| 活动解除与卡同刻 | activity svgPause 1→0 +25667（卡 +25666） | `isLoading=canAbort‖delegatedRunning`（AgentSessionInputbar.tsx:627）——机构级解释 |
| 计数收敛绑定重物化 | +29201 三组 DOM 事件 | cherry "GetHistory called" 20:40:07（5770）；桥/核 message GET 20:40:07.665-.766；B8 对账 07.876 |
| 15s 相位（非固有） | — | 首查 49.319 → 收口查询 04.279 = 14.96s（桥日志毫秒级）；同类查询 53.547→03.569=10.02s 属门控 10s 节拍（另一机构） |

---

## 四、J2 / J3 修复方向提案（含风险 / 与 J1 交互 / 验证）

### J2 修复（分级；建议 1+2 组合，3 走协同）

**J2-1（渲染层窄腰·低风险，首选）**：`subagentCallbacks` 增加「**孤儿 finish 缓冲**」——
`handleSubagentFinish` 未命中块时，按 `(ref, childSessionId?)` 暂存 finish 载荷（TTL 60s、容量上限如 50、仅内存）；
`handleSubagentStart` 落块成功后（含 placeholder 转换路径）立即消费匹配项并执行同一 smartBlockUpdate+persist 收口。
- 收益：本例乱序窗口（finish 早于块 246ms）被毫秒级闭合；不依赖轮询。
- 风险：同 ref 多次委派（S2:步N 语义）误配——以 childSessionId 为主键、ref 仅在无 childSessionId 时回退且 TTL 有界；终态禁降级守卫（同文件既有 DELEGATION_ROW_SETTLED）复用。
- 与 J1：无冲突（更快收口 ⇒ 更快解除）；反而缩短 J1 现有耦合的滞后面。
- 验证（通道 A）：新增单测两跑——RED：finish→start 乱序序列（先 finish 后 start）断言块必须 DONE（修前红）；GREEN：start→finish 正常序、重复 finish 幂等、TTL 过期不配对。通道 B：MDLT 复跑 n4 场景，机判锚 = 卡 DONE 与 start 的 Δ ≤ 500ms + 无自愈查询依赖。

**J2-2（主进程映射补键·低风险）**：`mapSubagentFinish` rawValue 增补 `childSessionId`（消费侧既有 `findBlockIdByKey` 主键路径即可用），使渲染层配对不再单腿依赖 ref。
- 风险：载荷字段新增（add-only，渲染层兼容旧缺省）；需核对 relay/turn 两路径同构。
- 验证：单测钉 mapSubagentFinish 输出含 childSessionId（红侧：删键断言）。

**J2-3（桥侧语义对齐·需协同，中风险）**：非 submission 锚点路径改为**对齐 submission 路径**——`_schedule_terminal_observation` 同构（子会话 idle→效果验证→发 finish 带 childSessionId）；「prompt 投递完成」不再发终态 finish（或降级为不呈现的非终态帧）。
- 收益：修掉「提前 6s 谎报已写入」的语义缺口（卡片文案与事实一致）。
- 风险：U0 治理链行为变更（跨支线面——须走协同/变更档；涉及 U1 留痕口径）；若「即时 finish」有其它消费方需逐一核对。
- 验证：红先证（子会话未 idle 前不得出现 DONE 卡）+ 活测（MDLT）对照锚点文件 mtime 与卡 DONE 时刻（应 ≥ 锚点写入）。

**J2-4（可选·降低轮询最坏相位）**：自愈触发源增补「主进程对治理子会话 idle 事件的推送」（F20 已有 in-process busy mirror 事件源，可复用），使事件驱动优先、轮询仅兜底。
- 风险：新增推送通道需防洪泛（仅对存在未收口卡的 child）；与 J2-3 部分重叠，若采纳 J2-3 可缓。

### J3 修复方向（先测后修）

**J3-1（观测补齐·零产品风险）**：为 `syncFromKernel` 重跑与「折叠重组」加 dev 级原因标记（计数变更/疑云/重物化来源），MDLT 复跑一次 n4 场景即可终判 §五-3 的触发源是 (a)/(b)/(c) 哪个。
**J3-2（结构修复候选）**：若确认 (a)——把组头计数的重算与「消息重物化」解耦（折叠分组改为对块表版本号响应，或在计数变更处显式触发一次 regroup），使收敛绑定「回合完成」而非「下一次重载」。
- 风险：折叠分组与 f8 规则（委派切段）正交性需回归；收益仅为计数显示（低优先）。
- 验证：单测钉块序 → 分组函数输出；MDLT 判据 = 卡 DONE 后 ≤1s 组头计数字符串稳定。

### 与 J1 的交互（重要）

J1 若仅改输入栏 `canAbort`/loading 来源而**保留 `‖ delegatedRunning`**：解除仍挂钩块收口 ⇒ 仍吃 J2 的 0~15s 相位。建议 J1 明确口径二选一：
(1) **保留 OR 项**（语义：委派未完 = 会话仍忙）⇒ 必须同时落 J2-1/2/4 把收口拉到事件级；
(2) **移除 OR 项**（仅核回合驱动活动态，委派改由 DelegatedRunningBar 表达）⇒ J1 独立成立，但需确认「停止全停」入口仍在委派期可达（AgentSessionInputbar 停止按钮语义）。
两口径的验收判据不同，勿混。

---

## 五、不可判定清单（如实登记）

1. **J2 收口查询 04.279 vs 03.569 的应用结果差异**：03.569 查询（门控方）时子会话已 idle 4.5s，若其结果可达渲染层本可早 0.7s 收口——现证据只能判定「门控查询不写卡」，其在门控态内的具体结论未留档（桥不记响应体）。**不可判定（响应体内不可见）**。
2. **finish#2 到达渲染层的精确时刻**：cherry 日志秒级精度，无法把「warn 第 2 枚」精确定位到 finish#2（vs finish#1）；乱序结论由发布时刻（49.028 < 49.274）与警告次数（2 枚）间接支撑。**精确到亚秒不可判定**。
3. **J3 重物化（20:40:07 GetHistory）的触发者**：三候选（syncFromKernel 重跑 / R4a 补产 / R15E 对账）在日志中均无落痕（渲染层 info 未全量转发、无 subscribe/dirty 事件）。**不可判定**；J3-1 已给终判实验设计。
4. **S2:步2 卡完整尾链**：全窗口扫描（含全量桥日志）对 `ses_ed505fb46` 的 child-status 查询 **0 命中**，其卡如何/何时收口不在本批证据内。**越出本批取证面，登记**。
5. **查询 #3/#4 门控归属的最终确证**：10.02s 节拍与 `GATE_POLL_INTERVAL_MS=10_000` 吻合，但门控扫描日志未带 child id；**高置信推断，非逐条确证**。

---

## 六、器械自检 + 红先证（§4.13 纪律）

脚本：`d4_selfcheck.py`（只读；输出 `d4_selfcheck.json`）。结果：

| 项 | 结果 |
|---|---|
| **代码锚命中（观测动作发生）** | **28/28 锚命中**（每条 pattern `count≥1`；见 json `anchors[]`；miss=[]） |
| **红先证（判据非恒真）** | 不存在符号 `__d4_no_such_symbol_20261011__` 全锚文件集合命中 **0**（pass=true）⇒ 判据有区分力 |
| **两向校准 ①**（桥 finish 缺键） | `_backfill_ownership_publish._run()` 段：start 含 `"childSessionId"`（阳性对照=在场）∧ finish 段缺席（目标断言）⇒ pass=true |
| **两向校准 ②**（主进程丢键） | `mapSubagentFinish` 段缺 `childSessionId`（目标）∧ `report_submission_execution` 段含 `"childSessionId": dispatch.get(...)`（阳性对照=在场）⇒ pass=true |

复现：`python -X utf8 test_reports/f21/r17/d4/d4_selfcheck.py`。
旁证观测计数：cherry 窗口扫描 kept=103 行、桥查询全量 5 条、核窗口 44 行、提交库命中 0、DOM 事件流 160 条——各扫描脚本 header 均留 `hits/kept/trunc` 计数与 deadline 记录。

---

## 七、证据路径（全部于 `D:\eureka_agent\test_reports\f21\r17\d4\`）

| 文件 | 内容 |
|---|---|
| `REPORT.md` | 本报告 |
| `d4_selfcheck.py` / `d4_selfcheck.json` | 器械自检 + 红先证（28 锚 + 红侧 + 两向校准） |
| `scan_cherry.py` / `_tmp_cherry_win.txt` | cherry 主进程日志 20:39:55-20:40:15 关键词行 |
| `scan_cherry2.py` / `_tmp_cherry_all.txt` | 同上窗口全量行（103 行） |
| `scan_cherry3.py` / `_tmp_cherry_subagent.txt` | 20:39:38-20:40:12 subagent/governance/流生命周期 140 行 |
| `scan_bridge.py` / `_tmp_bridge.txt` | 桥 stderr+主日志：subagent publish / settle / idle 窗口 |
| `scan_queries.py` / `_tmp_queries.txt` / `_tmp_queries_wide.txt` / `_tmp_s2queries.txt` | child-status 查询全量（5 条 S2:步1 / 0 条 S2:步2） |
| `scan_kernel.py` / `_tmp_kernel_win.txt` | 核日志 12:39:5x-12:40:1x（exiting loop / 子会话步进） |
| `scan_submission_store.py` / `_tmp_submission_store.txt` | 提交库 2165 行检索（两个子会话 0 命中） |
| `scan_gethistory.py` / `_tmp_gethistory.txt` | GetHistory/重物化时刻（20:39:51 / 20:40:07） |
| `scan_subscribe.py` / `_tmp_subscribe.txt` | 窗口内 subscribe/dirty/restore 扫描（无命中） |
| `find_sites.py` / `_tmp_headers.txt` | Python 发布点定位（581/682/1777）；DOM block_header 原文解码 |

**复算入口**：`python -X utf8 scan_*.py`（各带 45-90s deadline）；关键原始证据在 `test_reports/f21/r16/n4/`（n4 final_events / kernel_data / result）与 `C:\Users\jopsa\AppData\Roaming\CherryStudioDev\logs\app.2026-10-11.57.log`（cherry）、`test_reports/bridge_stderr.log`（桥）、`C:\Users\jopsa\.local\share\opencode\log\opencode.log`（核）。

**纪律声明**：全程只读（未改任何产品代码/证据文件；未启动/未触碰 dev/核/桥进程）；脚本 deadline + 无窗；本报告落盘即收尾，无后台残留。

**口径注记（诚实边界）**：`EurekaAgentService.ts` 于本次调查期间（23:33）被并行支线（R17 K1/K2/K3 核镜像批）修改（行号已按现盘态引用并逐锚校验命中；n4 行为对应改前逻辑——涉及锚均为该文件本次未改动的既有段）。J1 修复当前**未落盘**（`AgentSessionInputbar.tsx` mtime=10/7）——§四-J1 交互节按「修复前态」给出对齐建议。
