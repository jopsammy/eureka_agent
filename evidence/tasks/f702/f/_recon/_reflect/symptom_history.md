# 症状追根因：EUREKA GUI「进会话看不到历史记录」（dev-68）

> 角色：叶（历史加载链调查叶）。只读诊断，未改任何产品代码 / `public/` / `.eureka` / 四锚，未起 dev。
> 证据源：`test_reports/instances/dev-68/**`（dev 日志、`userData/Data/agents.db`、`kernel-data/truth_eureka.db`）+ `test_reports/f702/f/residual-live-20261127T153326Z/**` + cherry 源码静态追踪。
> 召回：`G0-zero-mask-meta-discipline-ritual`（叶）已显式加载；本叶未再向下委派。

---

## 一、一句话根因

**「看不到历史」= GetHistory 三值信封返回 `unavailable/fetch-error`：Cherry `agents.db` 里持久化的 `agent_session_id`（跨重启存活）指向当前内核 `rm_session` 中已不存在的会话，内核 `GET /session/{id}/message` 回 404 → 信封落 `fetch-error` → 渲染层不 REPLACE（本地 agent 消息本就是 memory-only、进程重启即空）→ 只剩「历史加载失败」banner + 空白。** 不是 mapping 丢失（mapping 在 SQLite 里好好的），而是 **mapping 指向的核侧会话已不存在**（跨内核存储代际的陈旧指针），叠加 **唯一还在核里带数据的 11-25 会话是 `mirror=1` 行、被主列表过滤、用户点不到**。

日志直证（`instances/dev-68/detached_child.out.log`，15:32:46 起，dev-68 启动后默认会话打开瞬间）：

```
15:32:46 [INFO] IPC GetHistory called { sessionId: 'session_1795051908540_oonn69xof' }
15:32:46 [WARN] EurekaAgentService Failed to fetch kernel session messages
        { kernelSessionId: 'ses_gnbhba4ixuxrbc6vjqe44ni5', status: 404 }
15:32:46 [WARN] EurekaAgentService GetHistory: kernel fetch failed { status: 404 }
15:32:46 [INFO] IPC GetHistory: envelope built { reason: 'fetch-error' }
15:32:47 [WARN] AgentMessageDataSource Agent session history unavailable
        { sessionId: 'session_1795051908540_oonn69xof', reason: 'fetch-error' }
15:32:47 [ERROR] Failed to load agent session messages for session_1795051908540_oonn69xof:
        Error: Agent session history unavailable: fetch-error
```

`fetch-error` 在 UI 的文案 = **「历史加载失败」**（`AgentSessionMessages.tsx:211-212`）——与 REPORT.md 第 15/22 行观测的 banner 文本完全一致，互相印证（不是 `mapping-missing` 的「会话映射缺失」）。

---

## 二、逐环链路表（环 / 代码位置 / 正常行为 / 实际行为 / 证据）

| # | 环 | 代码位置 `file:line` | 正常行为 | 实际行为（dev-68） | 证据 |
|---|---|---|---|---|---|
| 1 | 会话登记（新建） | `SessionService.ts:517-596` `createSession` | insert 一行，`agent_session_id` 初始为 NULL，等首回合回写 | 11-19 批 28 行 `workspace_key=d:/eureka_agent` 落库 | `agents.db` sessions 表 |
| 2 | 映射回写 | `SessionMessageService.ts:628-702` `persistAgentSessionId`（`complete`/`cancel` 时触发，`:313-314`/`:425`） | 首回合末把 `agent_session_id` 写入 sessions 行（**SQLite 持久化，跨重启存活**） | 46 行中 27 行有非空 mapping；19 行为空（未走完/未走该路径） | `agents.db` |
| 3 | 子会话登记 | `SessionService.ts:1151-1306` `registerChildSession` | insert 即写 `agent_session_id=childKernelSessionId` | 一批 task-child 行持有 11-19 的核 id | `agents.db` |
| 4 | 主列表可见性 | `SessionService.ts:857-909` `listSessionsFromLocalDb` | `parent null` + `source=user/NULL` + **`mirror is not 1`** + `sort_order ASC, created_at DESC` | 46 行 → **可见 28 行**；9 个 11-25 `mirror:true` 行被过滤掉（`json_extract(...mirror)` 实测回 1） | `agents.db` + 查询复算 |
| 5 | 自动选会话 | `useAgentSessionInitializer.ts:38-48` | 取 `sessions[0]`（排序最新）设为 active | `sessions[0]` = `session_1795051908540_oonn69xof`（11-19，排序位 0） | dev 日志 15:32:46 GetHistory 该 id |
| 6 | 读历史 IPC | `AgentMessageDataSource.ts:275` → `AgentMessage_GetHistory` | 调主进程 getAgentSessionHistoryEnvelope | 同左 | `:275` |
| 7 | 主进程取 mapping | `EurekaAgentService.ts:2671-2672` → `SessionService.ts:1108-1124` | 读 `sessions.agent_session_id` | 命中 `ses_gnbhba4ixuxrbc6vjqe44ni5`（非空→走核拉取，不进 E23 分支） | dev 日志 kernelSessionId |
| 8 | 拉核消息 | `EurekaAgentService.ts:2477-2494` `fetchKernelSessionMessages` → `GET {bridge}/api/session/{id}/message` | 200 + 正序消息 | 桥→核 404（该 id 不在 `rm_session`）→ `onError({kind:'http',status:404})` | dev 日志 `status: 404`；bridge.log `GET /session/.../message 404` |
| 9 | 信封三值 | `EurekaAgentService.ts:2729-2736` | http 失败 → `unavailable` + `fetch-error` | 实际 `reason:'fetch-error'` | dev 日志 `envelope built {reason:'fetch-error'}` |
| 10 | 渲染消费 | `AgentMessageDataSource.ts:285-292` | `unavailable` → `throw HistoryUnavailableError(reason)` | 同上（reason=fetch-error） | dev 日志 `Agent session history unavailable` |
| 11 | thunk 收口 | `messageThunk.ts:2045-2052` | catch → `markHistoryUnavailable`，**绝不 `messagesReceived([])`** | 只置标记，本地消息不动（本地本就空） | `newMessage.ts:147-150`（REPLACE 守卫）/ `:174-177`（置标记） |
| 12 | UI 呈现 | `AgentSessionMessages.tsx:208-213` / `:1059-1066` | reason→文案 + banner | `fetch-error`→「历史加载失败」+ 重试按钮，正文空白 | REPORT.md:15/22 + 截图口径 |

### 关键量化（DB 实测对比，dev-68 结束时点）

- `agents.db` sessions = **46**；`kernel-data/truth_eureka.db rm_session` = **12**（全部为 11-25 之后及本次 run 的会话）。
- 27 个有 mapping 的行里：**10 hit**（mapping id 在 `rm_session`）、**17 miss（陈旧指针→必然 404）**。
- **可见主列表 28 行**（启动时点）≈ **9 行 stale-mapping（→404→`fetch-error`→banner）+ 19 行空 mapping（→E23 `confirmed-empty`→静默空，无 banner）**。启动即 banner 的 `session_1795051908540_oonn69xof` 正在这 9 行里（`ses_gnbhba…` 启动时不在 `rm_session`；run 中用户真发一轮后 `persistAgentSessionId` 才把它改指到新核会话）。
- `session_messages` 表 = **0 行**（agent 消息 memory-only，代码注释 `AgentMessageDataSource.ts:188-189`）。

> 结论：**启动时，可见主列表里没有一行能加载出历史**——stale 行走 banner，空 mapping 行静默空；而真正在核里有数据的 11-25 会话是 `mirror=1` 被过滤、用户点不到。

---

## 三、为什么测试没抓到（3~5 条，具体文件 + mock 了什么）

1. **`EurekaAgentService.getHistoryEnvelope.test.ts` 把 mapping 与核拉取都钉成替身**：`getKernelSessionMapping` 由 `hoisted` mock 直接返回（`:43-48`、`:77` 等），`fetchKernelSessionMessages` 的 HTTP 用 `vi.stubGlobal('fetch', ...)` 桩（`:52-53`、`:78-79`）。它验证的是「拿到 mapping 后 404 → fetch-error」的**信封逻辑正确**（A-1b 500 用例），但**从不构造「mapping 指向的 id 在真实核里不存在」这一跨存储真实态**——因为核永远被 mock 成可控的 200/500。

2. **`loadAgentSessionMessages.threeValue.test.ts` 把 `dbService.fetchMessages` 整个 mock 掉**（`:39` `vi.mock('@renderer/services/db', ...)`），直接 `mockRejectedValue(new Err('fetch-error'))`（T2 `:137-140`）。它断言「fetch-error → 本地逐字节不变 + 置标记」（这条止血逻辑是对的），但**根本不经 `listSessions → mirror 过滤 → sessions[0] → 真实 GetHistory` 这条链**，所以看不到「默认打开的会话恰好是 stale 行」这个真实入口。

3. **没有任何一条测试跨两代内核存储跑真实数据**：`SessionService`/`getHistory` 套件都用 `:memory:` 或临时 sqlite 自造「mapping 与核会话同代匹配」的种子（如 `SessionService.test.ts` 直接 `registerChildSession(...,'ses_child_kernel')` 后立即断言）。**没有用例让 Cherry `agents.db` 持久行与 `kernel-data/truth_eureka.db rm_session` 产生代际漂移**（11-19 行 vs 11-25 起的核），因此 17/27 陈旧指针的 404 从没被当作测试断言面。

4. **`hasLocalSessionMessages`（E23 两态分离）在真实态下是恒假判据**：`SessionService.ts:1133-1141` 依据 `session_messages` 表判断「曾有对话」，但该表实测 **0 行**（agent 消息改成 memory-only 后不再写，见 `AgentMessageDataSource.ts:188-189`/`:683-684`）。E23 的「真丢失」分支在 agent 会话上**永远进不去**，空 mapping 行一律被判 `confirmed-empty`。相关单测却用 `hasLocalSessionMessages` mock 返回 true/false 两种形态（`getHistoryEnvelope.test.ts:29-31`、E23 用例 `:110-132`），**mock 掩盖了「真实表恒空」的自相矛盾**。

5. **mirror 过滤（E19）与排序（`sessions[0]`）只被各自单测过、没有被联合端到端测「过滤后 newest 指向死核」**：`SessionService.sessionDirectory.test.ts` 只断言「mirror 行不进目录 / 行数不增」，`useAgentSessionInitializer` 无专属真实链测试；两者组合产生「可见集合全是 11-19 老行」的后果，无人断言。

---

## 四、不确定项（显式标注）

- **不确定①：11-19 的核会话为何不在 `rm_session`。** 可确证的事实：11-25 会话在本 run（11-27）的 `rm_session` 里仍在（说明 prokaryon `kernel-data` **不是每次 dev 启动都清空**）；仅 11-19 那批不在。最可能是 11-19→11-25 之间内核存储代际切换/重置（prokaryon 迁移或实例 reset），但**无直接证据锁定该次重置动作**。→ 标「不确定」，但结论不受影响：这些 id 当前不在核里（客观 404）。
- **不确定②：是否另有 offset/userData 共享面导致 46 行来自历史不同 run。** `agents.db` 位于 `instances/dev-68/userData/Data/agents.db`（本实例 userData，mtime 本 run 15:49），46 行跨 11-19/11-25 两代 → 该 userData 被多代 run 复用。确认「userData 持久、内核存储非全量持久」这一不对称即为机制核心。
- **不确定③：WP9「agents.db 46→46 未登记」与本症状是否同源。** WP9 注入后内核新建 `ses_b4rz…` 但 Cherry 无新行（`wp9_live_result.json` `kernel_session_count` 0→2、`cherry 46→46`），说明还有一条独立的「出生-登记缺口」（注入/回合走了核但未落到 Cherry 行）。**它加重了症状（新会话也进不了 Cherry 列表/命名器），但不是「进已有会话看不到历史」的主因**，本叶把二者分开：主因见 §一，登记缺口属另一支线（WP8 登记域）。

---

## 五、修复方向建议（只给方向，不实施）

1. **commit 5：区分「核侧会话已消亡」与「核不可达」**——`fetchKernelSessionMessages` 404 目前一律落 `fetch-error`（「历史加载失败」）。404 语义应是「该映射指向的核会话不存在」，可派生为显式子态（如 `session-gone`），UI 文案从「历史加载失败/重试」改为「该会话的核侧历史已不存在」并**同时停用无限重试**（重试对死指针无意义）。
2. **卷对账/自愈**：GetHistory 前或 404 后，用 `GET /session`（或核 session 列表）校验 mapping 指向 id 是否仍在；不在则标 stale（持久化一个 `agent_session_id_stale` 标记），不再反复 404，并触发「新回合重建映射」。
3. **让带真实核数据的会话可见**：`mirror=1` 过滤（`SessionService.ts:879`）是按来源防污染，但它把 prokaryon 时代真正有历史的会话挡在主列表外。需要对「有核历史的 mirror 根行」放宽/晋升为可见（例如具备 assistant 消息后 promote 为 user 根行），否则用户永远点不到有历史的会话。
4. **空 mapping 行（19 行）**：`hasLocalSessionMessages` 已失效（表恒空）。应改用「该 Cherry 行是否曾有有效核会话/是否有 kernel_message_map 痕迹」作为「真丢失 vs 新会话」判据，或干脆对空 mapping 且无核会话的行做 `confirmed-empty` 且不展示误导 banner（现状已是 confirmed-empty，OK，但「真丢失」检测实际被禁用需知悉）。
5. **数据迁移/一次性对账**：对现存 17 条 stale mapping 做一次「重指或标记失效」，避免每次启动默认会话都命中死指针。

---

## 六、三段交接

### (1) 工程过程
1. 显式加载 `G0-zero-mask-meta-discipline-ritual`（叶），读 leaf 参考；读 REPORT.md 与 WP9 证据。
2. 静态追：`EurekaAgentService.getAgentSessionHistoryEnvelope`/`fetchKernelSessionMessages` → `SessionService.getKernelSessionMapping`/`listSessionsFromLocalDb` → `SessionMessageService.persistAgentSessionId` → `useAgentSessionInitializer` → `AgentMessageDataSource.fetchMessages` → `messageThunk.loadAgentSessionMessagesThunk` → `newMessage` reducer → `AgentSessionMessages` banner 文案。
3. 读 dev-68 运行日志，定位 15:32:46 GetHistory → 404 → `fetch-error` → 15:32:47 banner（直证）。
4. sqlite 实测对比 `agents.db`（46 行 / 27 mapping / 17 stale / 19 空 mapping / `session_messages`=0）与 `kernel-data/truth_eureka.db rm_session`（12 行，仅 11-25+），并复算 `mirror` 过滤后的可见 28 行。
5. 审相关测试（getHistoryEnvelope / threeValue / SessionService），归因 mock 假阴。

### (2) 交接状态
- **已闭合**：本叶闭合 = 「症状根因 + 逐环表 + 测试漏抓归因 + 修复方向」。三值状态 = **已闭合（诊断面）**；诊断本身**待独立复核**（本叶 owner ≠ 验证者）。
- **未闭合 / 不确定**：§四 三项不确定；「出生-登记缺口（WP9）」作为独立支线未在此叶闭合。

### (3) 最终结果
- 产出：本文件 `test_reports/f702/f/_recon/_reflect/symptom_history.md`。
- 结论：根因见 §一（stale `agent_session_id` → 核 404 → `fetch-error` banner + memory-only 本地空；mirror 行被隐藏）。
- 关键证据两处：dev 日志 15:32:46-47（404→fetch-error banner 全链），`agents.db` vs `rm_session` 实测（17/27 陈旧、`session_messages`=0）。

---

## 七、是否需要补 live（本叶建议）

**需要（但要串行、可控、定点）**——当前根因已由**现有 live 日志 + 落盘 DB 实测**强证，静态面不缺；补 live 的价值在于把「偶发性/代际性」坐实为「可复现机制」，并验证修复方向。建议（交中层串行执行，勿与并行叶抢实例）：

1. **死指针 404 复现**：起 dev-68（userData 已有 11-19 行），UI 默认打开的会话应仍是 stale → 抓 `GetHistory` 日志 `status=404 / reason=fetch-error` + banner 是否存在（预期复现）。
2. **mirror 隐藏验证**：调 `GET :{api}/v1/agents/:agentId/sessions`（或 `listSessions`）确认返回集不含 9 个 11-25 mirror 行；再直接 `GET {bridge}/api/session/ses_pvslz…/message` 确认这些 mirror 行对应的核会话**有**消息却不在列表 → 证「有历史但点不到」。
3. **新回合自愈验证**：对某 stale 会话真发一轮，观察 `persistAgentSessionId` 改指新核会话 + `GetHistory persistedCount>0`（仅新消息，旧历史永久缺），确认「发一轮后能显示新内容但旧历史不回来」。
4. **登记缺口分离**（WP8 域）：复跑 WP9 注入，抓 `session.created` 事件是否到达 Cherry 而 `registerKernelMirrorSession` 未落行（或落行被过滤），定位「出生-登记缺口」与本次历史症状两条独立问题。

> 诚实边界：以上均为建议探针，本叶未执行（不起 dev，避免资源争用）；未以任何未执行的 live 冒充 PASS/FAIL。
