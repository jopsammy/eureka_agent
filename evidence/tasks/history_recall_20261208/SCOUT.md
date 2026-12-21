# SCOUT — 「重启后只剩最后一轮正常」根因侦察（只读）

- 支线：history_recall_20261208
- 日期：2026-12-08
- 角色：只读侦察叶（未改产品代码、未重启共享核/桥、未杀进程、未写 current-note）
- 已知前提（主线程已确认）：**F1 = user 消息 content 在 module0 adapter 投影中丢失**
  （`u0_kernel_adapter.py` `_normalize_prokaryon_message` 只从 parts 构造；A1 事件模型下 user 消息 `rm_message.content` 有值、`rm_part` 为空 → 投影零块）。
- 本报告任务：独立排查「重启后只剩最后一轮正常」**是否还有别的根因**，三值判定。

> 判定值：`SUPPORTED` / `REFUTED` / `UNDECIDABLE`（三值；不压扁）。
> 编码说明：本机 PowerShell 控制台为 GBK，DB 中文在终端回显为乱码，**数据本身完好**；证据以 JSON/结构化字段为准。

---

## 0. 结论速览

| 假设 | 判定 | 一句话 |
|---|---|---|
| **H1 初始分页（5 条/滚回顶部）** | **REFUTED** | 分页机制正确、有真实滚轮/scrollTop/保位/尽头测试；它只能忠实渲染 store 里的内容，**不能凭空丢历史**。唯一缺口是「store 只含最后一轮」这类源侧残缺**未被测试覆盖**（测试缺项，非产品缺陷）。 |
| **H2 readmodel vs raw-replay/shard 双源分歧** | **SUPPORTED** | 历史有三条投影路径，**user/tool/reasoning 表示不一致**：readmodel 有 tool/reasoning 但 user `parts` 空；shard 与 raw-replay 有 user 文本但**丢 tool/reasoning**。重启后未 adopt 的旧会话走 readmodel（F1 命中），adopt/prompt 后走 shard（工具/推理消失）。**F1 只修了 readmodel 的 user 侧，shard/raw-replay 的 tool/reasoning 丢失仍未修。** |
| **H3 取数失败保留本地（E3）** | **REFUTED** | E3 三值：失败只 `markHistoryUnavailable`，**物理不 REPLACE**（本地不清空）。2026-12-08 观测实例 0 次 GetHistory 失败。冷启动失败=空白+banner，不是「只剩最后一轮」。 |
| **H4 子会话 1s 轮询路径** | **REFUTED（作为独立根因）** | `useClusterChildDetail` 走**同一条** `dbService.fetchMessages → GetHistory → 桥 → 核` 链路，同一 F1 命中；额外只有 2s 重读 + 1s tick，无独立「丢轮次」逻辑。桥日志确有每秒 message+state（3452 次）。 |
| **H5 排序/合并（assistant 合并 / 同毫秒 tie / 反转）** | **REFUTED（作为丢轮次根因）** | 用 DB 真实数据离线模拟：134 条 record → 84 条消息（42 轮，一轮不丢）。全库 `created_at_ms` 同毫秒 tie = **0**。合并按数组序（非 createdAt 排序），对 tie 稳健。**但模拟同时复现了 F1：无 F1 时 42/42 user 块为空，有 F1 时 0。** |
| **H6 其它** | 见 §7 | F2 分页（limit=50 截断）**当前数据几乎不触发**（>50 条会话仅 13 个、>200 条 0 个、max 134）；`persistedCount=2` 是「多 assistant step 合并成 1 条」的正常结果，不是截断。`next_cursor` 类型 str/int 分歧是**潜在**缺陷（>200 条才触发）。 |

**核心回答**：**需要在 module0（核/桥）追加修复，不需要 renderer（cherry）追加修复。**
- 追加修复点 = **H2：统一三条历史投影路径**（尤其 shard/raw-replay 的 tool/reasoning 投影），以及 `next_cursor` 类型统一。
- renderer 分页/滚动（H1）本身可靠，**无需改**；仅建议补一条「源侧只含最后一轮」的测试缺口（非产品缺陷）。

---

## 1. 方法 / 证据源（全部只读）

| 证据源 | 路径 | 取法 |
|---|---|---|
| 核真相库（readmodel 同库） | `modules/模块i_EurekaProkaryon/data/truth_eureka.db` | sqlite `mode=ro` |
| cherry 登记簿 | `C:\Users\jopsa\AppData\Roaming\EurekaAgentDev\Data\agents.db` | sqlite `mode=ro` |
| app 主进程日志（含历史轮转） | `C:\Users\jopsa\AppData\Roaming\EurekaAgentDev\logs\app*.log` | 逐行正则统计 |
| 桥日志（当前实例 dev-default） | `test_reports/logs/relaunch_bridge.log` | 逐行正则 |
| 核日志（当前实例 dev-default） | `test_reports/logs/prokaryon_kernel_dev-default.log` | 逐行正则 |
| 桥实例登记 | `modules/模块0_核适配层/data/logs/bridge_instance.json` | 读取 |
| 源码 | 见各条 file:line | Read/Grep |

**运行期事实**：`bridge_instance.json` = `instanceTag=dev-default, pid=29032, bridgePort=8770, kernelBaseUrl=http://127.0.0.1:23336, boundAtMs=1796713446757`（≈ 2026-12-08 15:04:06）。
**关键时序**：app 日志里的 GetHistory 观测发生在 **14:51–14:57**，早于当前桥进程的 **15:04** 绑定 —— 即被观测到缺陷的那次 GetHistory 由**更早的桥进程**服务；当前源码已含 F1+F2 修复（见 §3/§7）。因此「源码已修 ≠ 观测时已部署」。

探针脚本（本目录）：
- `probe_history_recall.py` → `probe_output.json`（truth/agents 概况、会话解剖、app 日志、桥轮询、核日志）
- `probe_session_sizes.py`（会话大小分布、tie、被轮询会话父级）
- `probe_join_persisted.py`（cherry→kernel→rm_message 计数对拍 persistedCount）

---

## 2. H1 初始分页 —— REFUTED（分页可靠；测试有缺项）

### 证据（file:line）
- `AGENT_PAGE_SIZE = 5`：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionMessages.tsx:101`
- 初始页 = **从尾部（最新）反向取**：`paginateMessages(messages, 0, AGENT_PAGE_SIZE)` `:825`；`pagination.ts:14-45`（`index = messages.length-1-safeCursor` 递减）。
- 滚回顶部加载：`loadMoreMessages` `:968-994`（300ms 节流）；顶端监听 `scrollTop <= 240px` `:1009-1019`；prepend 保位 `:1022-1033`。
- `useAutoLoadMore`（内容不足一屏时自动补页）：`:996-1002` → `hooks/useAutoLoadMore.ts:15-48`（`scrollHeight <= clientHeight` 才 `loadMore`）。
- `useScrollPosition`（滚动位置持久化）：`:801-803` → `hooks/useScrollPosition.ts:13-41`（keyv `scroll:agent-session-<id>`，mount + 50ms 恢复）。

### 测试实际覆盖（`__tests__/AgentSessionMessages.historyPaging.test.tsx`）
5 个用例（`:282-415`），**真实覆盖**：
1. **真滚轮**（CDP `Input.dispatchMouseEvent` mouseWheel，deltaY=-400×3）→ 加载更早历史（`:282-332`）。
2. 拖拽滚动条等价路径（scrollTop 置顶 + scroll 事件）→ 触发加载（`:334-353`）。
3. 首屏锚底（初始视口在最新端，`:355-362`）。
4. prepend 保位（加载更早后视口不跳，±5px，`:364-390`）。
5. 尽头判据（反复加载到 `hasMore=false` 不再增长，`:392-415`）。
底层链路全真：真 `newMessage` reducer、真 `useTopicMessages`、真 `useAutoLoadMore`/`useScrollPosition`。

**未覆盖**：① 源侧 `messages` 只含最后一轮（本缺陷的真实形态）——测试一次性注入 12 条完整历史；② 跨重启滚动位置恢复；③ `useAutoLoadMore` 的「内容不足一屏」分支（测试视口 300px、5×200px=1000px 已超屏，不触发）。

### 判定
**REFUTED**：分页本身正确且能被真实输入驱动；它**只能忠实渲染 store 内容**，无法制造「只剩最后一轮」。
- 「最后一轮正常」不是分页造成，而是**上游 store 内容被 F1 洗空**（见 §5/H5 模拟）。
- 若要更稳：补一条「源侧只含最后一轮 + 分页」的红锚测试（测试缺项，不是产品缺陷）。

---

## 3. H2 readmodel / raw-replay / shard 三源分歧 —— SUPPORTED（第二根因，F1 未覆盖）

### 三条历史投影路径（同一 URL `/session/{id}/message`，由 router 决定）
`router.py:1796-1819` `messages()` 决策：
- `readmodel_enabled` 且 `_meta_for_read` 返回 **live meta**（shard 已持有）→ 转发 **shard** `GET /session/{id}/message`（`:1811-1819`）。
- 返回 **durable meta**（`recovered_from=='durable'`，即核重启后未被 adopt）或 meta 缺失但账本有 `session.created` → `_replay_messages`（`:1806/1808/1819`）。
- `_replay_messages`（`router.py:1821-1856`）**优先 readmodel**（`_readmodel_messages`），readmodel 不可用才走**原始账本重放**。

三条路径的 user/tool/reasoning 表示：

| 路径 | user 文本 | tool | reasoning | 来源 |
|---|---|---|---|---|
| **readmodel**（`readmodel/query.py:207-243` `list_messages` + `list_parts`） | `rm_message.content` 有值，**`parts` 为空**（A1 事件模型） | ✅ `tool_call`/`tool_result` | ✅ `reasoning` | rm_message/rm_part |
| **shard**（`execution.py:691-799` `_project_history_nodes`；`messages()` `:3983-4006`） | ✅ 写入 `parts[].data.text` | ❌ **docstring `:696`「tool 事件不入节点」** | ❌ 只投影 `part.text` | `sess.messages`/durable |
| **raw-replay**（`router.py:1827-1856`） | ✅ `data.text` | ❌ 只处理 `message.user` + `part.text.delta` | ❌ | 账本事件 |

### 触发条件（重启场景）
- 核重启后，旧会话**未 adopt**（shard 内存无该会话；read 路径不主动 adopt，`messages()` 是纯读）→ router 返回 durable meta → `_replay_messages` → **readmodel**：user `parts` 空（F1 命中，user 气泡空）、tool/reasoning 在。
- 用户对该会话发 prompt / 触发 404-adopt（`u0_http_bridge.py:4796-4825` `_run_messages_with_adopt`，**仅 404 才 adopt**）后，shard 持有会话 → 后续 GetHistory 走 **shard**：user 文本回来，**但 92 个 tool + 全部 reasoning 消失**。
- 同一会话可在「readmodel 形态」与「shard 形态」之间**翻转**——这正是「重启后首次/后续不一致」的结构性来源。

### 证据（DB / 源码）
- 会话 `ses_z6uxz5phaenferr5pqwld27l`（DB 最大 134 条）：`rm_part` 类型 = `{text:39, tool_call:92, tool_result:92}`；**user 消息 `rm_part_count=0`、`rm_part_types={}`**（`probe_output.json` → `H5_one_session_dissect`）。
  → readmodel 路径：user 靠 `content`、tool/reasoning 齐全；shard 路径：user 靠 parts、**92 tool + reasoning 全丢**。
- `execution.py:696` 原文：「tool 事件不入节点（与实时 /message 一致）」；`:746` 只处理 `part.text*`。
- `router.py:1855` raw-replay `next_cursor = str(...)`；`execution.py:4001` shard `next_cursor = str(...)`；而 `readmodel/query.py:242` 是 `int`。

### 判定
**SUPPORTED**。这是 F1 之外的**独立第二根因**：**shard/raw-replay 路径丢 tool/reasoning**（F1 完全没触及）。影响面：任何「重启后已被 adopt / 被 prompt 过的会话」，其历史工具卡片与思考段会消失（只剩文本），与「只剩最后一轮/只有文本正常」的观感叠加。

---

## 4. H3 取数失败保留本地（E3 三值） —— REFUTED

### 证据
- 失败分支**物理不 REPLACE**：`messageThunk.ts:2065-2072`（`markHistoryUnavailable`，注释明写「取数失败绝不 `messagesReceived([])`」）。
- 三值分流测试：`store/thunk/__tests__/loadAgentSessionMessages.threeValue.test.ts` T3「unavailable 注入后 `messageIdsByTopic/entities` 逐字节不变（物理禁 REPLACE）」、T5「reducer 守卫：`source=history-unavailable` 非权威 payload 物理拒绝 REPLACE」。
- mount 同步：`AgentSessionMessages.tsx:290-402`（`syncFromKernel`：dirty/无缓存/未同步/丢帧疑云才拉核快照；catch 分支回退本地 `loadTopicMessagesThunk`，不清空）。
- **观测实例（2026-12-08）**：`app.2026-12-08.log` GetHistory=15，`session-gone=0`、`mapping-missing=0`、`kernel fetch failed=0`、`mapping not ready=0`。
- **历史轮转日志（区分观测实例 vs 旧日志）**：失败集中在更早的日志/代码——`app.2026-12-01.log`（kernel-fetch-failed 11 / unavailable 18 / mapping-missing 28）、`app.2026-12-02.log`（kernel-fetch-failed 88 / unavailable 90 / mapping-missing 8）等（`probe_output.json` → `H3_app_logs.per_file`）。这些是旧日/旧码，不代表当前实例。

### 判定
**REFUTED**：取数失败**保留本地**（不清空）；冷启动失败=空白+banner，不是「只剩最后一轮」。观测实例无 GetHistory 失败。

---

## 5. H5 排序/合并（assistant 合并 / 同毫秒 tie / 反转） —— REFUTED（丢轮次），但复现 F1

### 源码
- `kernelMessagesToPersisted`：`EurekaAgentService.ts:3321-3539`
  - user 分支 `:3472-3486`；assistant 合并到当前回合 `:3488-3510`（两条 user 之间连续 assistant 合并为一条）；`lastTurnInFlight` 尾回合置换 `:3518-3536`。
  - **合并按数组迭代序**（user 为分界），**不是按 createdAt 排序** → 对同毫秒 tie 稳健。
- `fetchKernelSessionMessages`：`:2945-3099`；`createdAt = created ?? 0`（`:3082`）；最后 `.reverse()`（`:3089`，服务端倒序→正序）。
- 渲染层再合并：`turnCoalesce.ts:140` `coalesceTurnFragments`（`mergeRun` `:52-88`，按块 createdAt 稳定排序 `:68`，跨 user 不合并）。

### DB 真实数据离线模拟（`probe_output.json` / 脚本内联）
- 会话 `ses_z6uxz5…`：134 条 record（user 42 / assistant 92）。
- **合并结果：84 条消息（42 user + 42 assistant），一轮不丢、不跨轮合并。**
- `created_at_ms` 同毫秒 tie（全库 `rm_message`，按 `session_id,created_at_ms` 分组）：**0 组** → tie 反转风险在真实数据中**不存在**。
- 对照 F1：**无 F1 → 42/42 user 块为空；有 F1 → 0 空**（直接复现确认缺陷机制）。

### 对拍 persistedCount（`probe_join_persisted.py`）
| cherry session | persistedCount | kernel rm_message | user | 解释 |
|---|---|---|---|---|
| `…fg34uhsuy` | 2 | 11 | 1 | 1 轮：1 user + 10 assistant step 合并=2 ✅ |
| `…gcc1qmoxo` | 4 | 7 | 2 | 2 轮 → 4 ✅ |
| `…4m8wmm7nf` | 2 | 5 | 1 | 1 轮 → 2 ✅ |
| `…wsel1phdl` | 2 | 5 | 1 | 1 轮 → 2 ✅ |

→ **`persistedCount=2` 是「assistant 多 step 合并为 1 条」的正常结果，不是截断**。全库 `persistedCount` 直方图里 2 占多数（1991），主要由「单轮会话（464 个恰好 2 条/1 user）」贡献。

### 判定
**REFUTED**（作为「丢轮次/把历史合到最后一轮」的根因）：合并与排序在真实数据上一轮不丢、无 tie。残余仅两个**潜在**隐患（未在现数据触发）：① 排序依赖「服务端倒序 + reverse」，若服务端顺序/`next_cursor` 类型漂移会错位；② `createdAt` 缺失统一落 0（但当前无缺失/无 tie）。

---

## 6. H4 子会话（`useClusterChildDetail` / 1s 轮询） —— REFUTED（无独立根因）

### 证据
- `useClusterChildDetail`：`pages/agents/hooks/useClusterChildDetail.ts:277-378`
  - 数据源 = `dbService.fetchMessages(buildAgentSessionTopicId(childSessionId), true)`（`:318-324`）——**与主会话同一条** GetHistory→桥→核链路 → **同一 F1 命中**。
  - 额外节奏：运行中 `refreshTick` **2s** 重读（`:294-298`）+ `tick` **1s**（`:358-362`，仅刷新 elapsedMs，不取数）。
  - 解析 `parseChildSessionDetail`（`:163-251`）只从 `messages/blocks` 取 task/report/tools，无「丢轮次」逻辑。
- 桥日志：`GET /session/{id}/message|state` 合计 **3452** 次；Top：`ses_4vqws…` 1207（**root**，62 条消息）、`ses_npe2…` 922、`ses_rvnc…` 248、`ses_6y5rwv…` 237（root，3 条）、`ses_k5vb244…` 172（**child**，parent=`ses_4vqws…`）。→ 每秒 message+state 轮询**确实存在**，但既覆盖 root 也覆盖 child，非子会话独有。
- 结论：子会话**没有**额外的渲染/取数差异会导致「只剩最后一轮」；它只是**同样暴露于 F1/H2**。轮询负载偏高（3452 次）是可优化项，非正确性根因。

### 判定
**REFUTED（作为独立根因）**。

---

## 7. H6 其它候选（限有证据）

1. **F2 分页（默认 limit=50 截断）——当前数据几乎不触发（潜在，已修）**
   - 源码：`u0_kernel_adapter.py:2307-2347` `_fetch_prokaryon_messages_paged`（after_seq/limit=200 翻页）、`:2350-2374` `fetch_session_messages`（strict 走分页）。
   - 但 app 实际 `/api/session/{id}/message`（无 after_seq/limit）优先走 `u0_http_bridge.py:5018-5071` `_bp2_compat_messages_with_seq`（`limit=_BP2_MESSAGE_LIMIT_MAX=200` 单页；`next_cursor` 非空→返回 None 才回落到 `fetch_session_messages`）。
   - 数据：1112 个会话中 **>50 条仅 13 个、>200 条 0 个、max=134**（`probe_session_sizes.py`）。→ 单页 200 覆盖全部现有会话，F2 分页路径**几乎不会被触发**。**F2 不解释「只剩最后一轮」。**
2. **`next_cursor` 类型分歧（潜在，>200 条才触发）**
   - shard `execution.py:4001` / raw-replay `router.py:1855` = **str**；readmodel `query.py:242` = **int**。
   - `_fetch_prokaryon_messages_paged:2342` 只接受 **int** → shard/raw-replay 路径翻页会在第 1 页后**停止**（200 条封顶）。当前无 >200 会话，未触发；属 H2 同源的**潜在**缺陷。
3. **核日志 916 条 Traceback**：`prokaryon_kernel_dev-default.log` 有 916 次 `Traceback`（`probe_output.json` → `H2_kernel_readmodel`），但 `readmodel`/`catch_up` 关键字 0 次（该日志不打 readmodel 明细），无 `session_not_found`。与历史召回无直接证据链 → 本项 **UNDECIDABLE**（仅登记，不下结论；疑与 cold store `COLD_TERMINAL_DUPLICATE` 重试有关，见日志头）。

---

## 8. 「是否需要在 module0 之外追加修复」——明确回答

**不需要改 renderer（cherry 分页/滚动）。** H1 分页可靠、H5 合并/排序在真实数据上无损、H3 失败保留本地；renderer 只是忠实渲染 store。

**需要在 module0（核/桥）追加修复**（按优先级）：
1. **H2 统一历史投影**：让 shard/raw-replay 路径也投影 tool/reasoning（或统一改为读 readmodel）。当前 `execution.py:691-799` / `router.py:1827-1856` 丢工具与推理，F1 未覆盖。**这是 F1 之外最实质的根因。**
2. **`next_cursor` 类型统一**（str→int 或消费侧兼容）：`execution.py:4001` / `router.py:1855` vs `query.py:242`；`_fetch_prokaryon_messages_paged:2342` 只认 int。潜在（>200 条）。
3. F1（已确认）与 F2（分页）已在 `u0_kernel_adapter.py` 实现；**但需确认部署**：观测时刻（14:54）早于当前桥进程（15:04），缺陷由旧桥服务；当前源码修复需经受控重启桥/核后才生效。

### 若未来确实要动 cherry 写面（仅登记，本次不改）
- 唯一「可选」写面 = 测试补强：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.historyPaging.test.tsx` 增加「源侧 store 只含最后一轮」用例。
- 风险：低（纯测试）；**不属产品代码修复**。无其它 cherry 产品文件需要改。

---

## 9. 可复算命令

```powershell
# 1) 全量只读探针（truth/agents/app 日志/桥/核日志）
python D:\eureka_agent\test_reports\history_recall_20261208\probe_history_recall.py

# 2) 会话大小分布 / createdAt tie / 被轮询会话父级
python D:\eureka_agent\test_reports\history_recall_20261208\probe_session_sizes.py

# 3) cherry→kernel→rm_message 计数对拍 persistedCount
python D:\eureka_agent\test_reports\history_recall_20261208\probe_join_persisted.py

# 4) 单会话 134 条离线模拟（含 F1 开关）已在 probe_history_recall.py 内联；
#    产物：D:\eureka_agent\test_reports\history_recall_20261208\probe_output.json
```

关键源码锚点（file:line）：
- 分页：`AgentSessionMessages.tsx:101/825/968-1033`、`useAutoLoadMore.ts:15-48`、`useScrollPosition.ts:13-41`、`pagination.ts:14-45`
- 三源分歧：`router.py:1796-1856`、`execution.py:691-799/3983-4006`、`readmodel/query.py:207-243`
- F1/F2：`u0_kernel_adapter.py:2271-2287/2307-2374`、`u0_http_bridge.py:4796-4825/5018-5071/8154-8212`
- 合并：`EurekaAgentService.ts:2945-3099/3321-3539`、`turnCoalesce.ts:52-88/140`
- E3：`messageThunk.ts:2065-2072`、`loadAgentSessionMessages.threeValue.test.ts`
- 子会话：`useClusterChildDetail.ts:277-378`

---

## 10. 未闭合项 / 残差（如实登记）

- **部署状态未验证**：当前桥进程 15:04 起；源码含 F1/F2，但**未验证运行中的桥/核二进制/加载态确实加载了新码**（未重启、未注入探针，遵守只读约束）。→ `UNDECIDABLE`（部署验证留主线程/后续活测）。
- **核日志 916 Traceback** 未逐条归因（疑 cold store 重试，与本缺陷无证据链）。→ `UNDECIDABLE`。
- **H2 实际命中路径未在运行期直接观测**（只能从 router 决策 + DB 形态推断 readmodel vs shard）。→ 结构判定 SUPPORTED；运行期「本次 GetHistory 走哪条」未打点 → 该维度 `UNDECIDABLE`。
- 本报告未改任何产品代码 / 未重启共享面 / 未杀进程 / 未写 current-note。
