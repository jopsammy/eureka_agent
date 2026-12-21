# R8 委派 T0–T5 全链路报告（给人类）

> 调查目的：确认「用户提交 → 主线程发出委派 → 子会话创建 → 集群树立方体 → 首条文本」每一步的真实时点，解释 18s 和「立方体看起来像首 token」的疑问。
>
> **结论先行：**
> 1. **立方体不绑定首 token**。代码语义上，立方体由 cherry child 登记行（T3）驱动；实测 **T3→立方体 2.08–2.47s**，而 **T3→首文本约 32–36s**。
> 2. **「发出委派」目前没有可观测时间戳（T1）**。核/桥的 `task` 事件全部晚于 child 创建（T2）+4.6~11.7s，不能拿来当 T1。
> 3. **T0→T2 本轮 9.35–10.17s，历史 18.08s 是偏慢样本**。18s 的历史分解中约 **12.02s 是核内 pre-stream**（模型 token 开始之前），5.42s 是模型流+task 派发，DB 仅 65ms。
> 4. **T2→T5 首文本约 34.8–37.2s**；其中 child 自身每步的核内 pre-stream 约 **16.4s**，不是「立方体出现慢」。
> 5. **T0→立方体** 本轮约 **11.56–12.68s**；T2→立方体约 **2.22–2.52s**；T3→立方体约 **2.08–2.47s**。

---

## 一、口径（本次重新编号）

| 点 | 定义 | 取法 |
|---|---|---|
| **T0** | 用户点击发送 | renderer `Date.now()`（注入前记录） |
| **T1** | 主线程“发出委派” | **当前不可观测**；桥/核 `task` 事件、task part `state.time.start` 均晚于 T2，不能当 T1 |
| **T2** | child 子会话创建 | 核 `/session`：`parentID=父会话` 且 `time.created` ≥ T0 的新会话；SSE `session.created` 交叉验证 |
| **T3** | child 后台登记完成 | cherry `agents.db.sessions.created_at`；主日志 `Kernel mirror session registered`（秒精度） |
| **T4** | 集群树立方体首次可见 | 面板提前打开；MutationObserver 命中 **child cherry id** 的 `[data-cluster-node]` 首现；DOM 轮询复核 |
| **T5** | child 首条文本/token | 核 child `/session/{id}/message` 的 assistant `text` part `time.start` |
| **T6** | child 完成、父 task 返回 | 本轮仅记录 assistant `completed`/父 task end，用于解释「委派动作是否完成」 |

> 与旧报告不同：旧报告的 T4 是首文本、T5 是终态；本报告为对齐本轮调查重新编号，**T4=立方体**、**T5=首文本**。

---

## 二、3 轮实测（简单 echo，串行）

提示词：只委派 1 个 `general`，child 执行 `python -c "print('OK')"` 并回报 `OK`。面板注入前已打开。

### 2.1 相对 T0（ms）

| 轮 | T2 child | T3 DB | T4 立方体 | T5 首文本 | T0→立方体 | T2→立方体 | T3→立方体 | T2→首文本 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| R1 | 10,174 | 10,212 | 12,679 | 45,167 | 12,679 | 2,505 | 2,467 | 34,993 |
| R2 | 9,345 | 9,478 | 11,561 | 44,130 | 11,561 | 2,216 | 2,083 | 34,785 |
| R3 | 9,774 | 9,924 | 12,298 | 46,937 | 12,298 | 2,524 | 2,374 | 37,163 |

### 2.2 分腿

| 腿 | R1 | R2 | R3 |
|---|---:|---:|---:|
| T0→父 user created | 668 | 1,133 | 1,345 |
| T0→父 assistant created | 842 | 1,269 | 1,497 |
| **父 pre-stream**（loop→process/stream） | **7,675** | **6,308** | **6,923** |
| **核 stream→T2**（模型流 + task 创建 child） | **1,655** | **1,765** | **1,352** |
| T2→T3 DB 登记 | **38** | **133** | **150** |
| **T3→T4 立方体** | **2,467** | **2,083** | **2,374** |
| T2→T5 首文本 | 34,993 | 34,785 | 37,163 |
| T0→T5 首文本 | 45,167 | 44,130 | 46,937 |

> 结论：**DB 登记很快（38–150ms）；但 DB→立方体还有 2.08–2.47s**。面板已提前打开，所以这 2s 不是「打开面板」的成本。

### 2.3 立方体状态自检

3 轮 DOM 首现时，节点状态均为 **`running`**，节点数 2（root+child），首文本内容均为 `OK`。因此：**立方体出现时，child 已经处于 running，但尚未返回首 token**。

---

## 三、T1 专项：为什么「发出委派」现在量不出来

3 轮都是「child 先存在，父 task 事件后到」：

| 轮 | T2 | 核 task pending | task part `state.time.start` | 桥 `tool.called`（带 input） |
|---|---:|---:|---:|---:|
| R1 | :31.094 | :36.429（+5.335s） | :36.389（+5.295s） | :41.543（+10.449s） |
| R2 | :13.044 | :17.685（+4.641s） | :17.657（+4.613s） | :23.476（+10.432s） |
| R3 | :45.051 | :50.600（+5.549s） | :50.563（+5.512s） | :56.735（+11.684s） |

- `task` tool part 的 `state.time.start` **晚于 child 创建** 4.6–5.5s，它是持久化/提交时间，不是“发出委派”的时刻。
- 桥最早的 pending 帧与核 task pending 只差 14–524ms；桥的 10s 级“带 input”帧本身在核侧就晚。
- **没有任何可观测事件落在 T0 与 T2 之间并能明确对应“父模型发出 task 调用”**。
  ⇒ **T1 当前不可判定**；因此严格说，“发出委派→立方体”这个问题的起点无法用现有事件定义。
  ⇒ 可测的替代量是 **T2（child 创建）→T4（立方体）**，本轮 **2.22–2.52s**；以及 **T0→T2** 的 **9.35–10.17s**。

---

## 四、18s 到底花在哪

历史样本：`live_speed_t0.json`，child `ses_e88021b9...`，T0→T2 **18,012ms**。

| 分段 | 历史 18s 样本 | R1 | R2 | R3 |
|---|---:|---:|---:|---:|
| T0→父 loop step0 | 570 | 835 | 1,263 | 1,491 |
| **父 loop→核 process/stream（pre-stream）** | **12,022** | **7,682** | **6,314** | **6,929** |
| **核 stream→T2（模型流 + task 创建 child）** | **5,418** | **1,655** | **1,765** | **1,352** |
| T2→T3 DB 登记 | 65 | 38 | 133 | 150 |
| **T0→T2** | **18,012** | 10,174 | 9,345 | 9,774 |

**判定：**

- **不是桥**：桥事件在 T2 之后；pending 帧与核只差 14–524ms。
- **不是 DB/UI**：DB 38–150ms，立方体在 T2 后 2.2–2.5s；都不在 T0→T2 里。
- **不是“整段模型生成”**：历史 12.0s 发生在 `LLM.run` 的 `message=stream` 日志之前，**尚未开始任何模型 token 生成**。
- **主要变量是核内 pre-stream**：历史 12.0s，本轮 6.3–7.7s；`stream→T2` 历史 5.4s，本轮 1.35–1.77s。18s 是偏慢样本，本轮未复现。
- **pre-stream 内部做什么：当前不可判定**。可位于 `runLoop` 的 `loop` 之后、`SessionProcessor.process/LLM.run` 之前，可能包含消息读取、上下文/压缩、会话锁、队列、provider 初始化等；**缺核内分段插桩，不能臆断**。

> 所以「主线程要求 subagent 委派后 18s 才发生子会话」不是准确的因果描述：
> 在可观测链路上，child 创建前主要是一段 **pre-stream 准备** + **模型流/task 参数生成**；但“主线程发出委派”的瞬时点我们还没有；这 18s 里也没有 DB/桥/UI 的等待。

---

## 五、立方体为什么和后台注册有时间差

### 5.1 代码语义

- 立方体节点来自 `delegatedSessions`（DB 行 ∪ SUBAGENT block）：`ClusterTreeTrigger.tsx:556-581`。
- 当前回合窗口已知时，**block-only 条目会被过滤**；节点要等 DB 行经 reload 进入 VM：`ClusterTreeTrigger.tsx:790-812`。
- 节点/回合归属时间取 **DB `created_at`（T3）**：`ClusterTreeTrigger.tsx:633,796`。
- `subagent-start` 在 `registerChildSession`（DB）之后才 emit；turn 路径还会先 `await isRestoredSubagentStart` 的核反查：`EurekaAgentService.ts:1805→1826-1831`。
- 面板只在 `open` 时挂载，且宿主自己再跑一次 `useDelegatedSessions`；打开面板会重新走空初始态 → BFS reload：`ClusterTreeTrigger.tsx:688,723-741`。

### 5.2 实测时差

| 段 | 实测 |
|---|---:|
| T2 child 创建 → T3 DB 登记 | **38–150ms** |
| T3 DB → T4 立方体 | **2,083–2,467ms** |
| T2 → T4 立方体 | **2,216–2,524ms** |
| T4 立方体 → T5 首文本 | **约 32–36s** |

**原因不是首 token**，而是 **DB→树可见的投影链**：`SUBAGENT_MANIFESTED`/reload → BFS `listChildSessions` → 当前回合过滤 → VM 重建 → React render（面板提前打开时已包含这 2.1–2.5s）。动画 700ms/620ms 只影响“看见后”的观感，不决定节点存在。

### 5.3 孙辈/面板关闭会更大

- 根 topic 通常没有孙辈的 SUBAGENT block（relay 投到 child 自己的频道），根树靠 DB BFS 发现；孙辈依赖 **15s 节流**的 `DELEGATION_SUBTREE_REFRESH`，或 focus/visibility/重开面板。
- 面板关闭时，立方体只在打开后 BFS 才出现，用户可能在 T5 才第一次看到。
- 这解释“实际看到立方体=首 token”的观感：**是面板/树投影晚，不是 child 晚，也不是首 token 才建 child**。

---

## 六、状态在集群树上什么时候变

| 状态点 | 来源 | 实测/语义 |
|---|---|---|
| child 子会话创建 | 核 `session.time.created`（T2） | 渲染层**没有直接节点**；只用于 restored 判定 |
| DB 登记 | cherry `sessions.created_at`（T3） | 38–150ms |
| 立方体出现 | DB 行 + BFS/过滤/render（T4） | T3 后 2.08–2.47s；本轮首现状态已 `running` |
| 首条文本 | child assistant text part（T5） | T2 后 34.8–37.2s |
| 终态/cancelled | terminal fact/record 更新 | **只改状态，不创建节点**；不存在“终态才长立方体” |

---

## 七、直接回答你的理解

> “用户提交本身不会发生委派” —— **对**。T0 只是提交；父 assistant/`loop` 先启动，T2 才有 child。

> “主线程发出委派，到出现首个立方体/建立首个子会话，时间差多大” —— **当前不能直接量 T1→T4**，因为 T1 无可靠事件；可测的是：
> - **T2 子会话创建 → T4 立方体：2.22–2.52s**
> - **T0 提交 → T4 立方体：11.56–12.68s**

> “集群树看到出现，和后台真实子会话成功注册，是不是有时间差” —— **是**：DB 登记在 T2 后 38–150ms；立方体在 DB 后 2.08–2.47s；总 T2→立方体 2.2–2.5s（面板已开）。

> “T0→child 18s，为什么主线程要求委派后 18s 才发生子会话” —— **18s 不全是“发出委派后的等待”**；它包含 **pre-stream 12.0s + 模型流/task 5.4s**（历史样本）。本轮 9.3–10.2s，其中 pre-stream 6.3–7.7s。DB/桥/树都不在这 18s 里；**pre-stream 的 12s 是当前最大未知**。

> “立方体是不是首 token？” —— **不是**。立方体来自 DB/T3 投影；首 token 在 T5，立方体比首文本早约 32–36s。你看到“同时”更可能是面板/树投影延迟（2–2.5s 是已开面板的最优值；孙辈/关面板会更久）。

> “委派所有动作完成了吗？” —— **T2 只完成 child 出生/派发；父 task 仍 pending**，直到 child 完成/父收到结果（T6）。不能把 T2 称为“委派全部完成”。

---

## 八、建议的下一步

1. **给核内 pre-stream 加分段埋点**：`loop`→消息读取/上下文组装/压缩/会话锁/队首/provider 初始化→`process/stream`。这是 6–12s 的主战场，不能再用“模型慢”概括。
2. **补 T1 语义事件**：在 task 工具调用真正发出处打时间戳；当前所有 task 事件都在 T2 后，无法回答“发出→child”。
3. **树侧减 T2→T4 的 2.1–2.5s**：直接子用 `subagent-start`/block id 先挂 `requested/spawning` 占位节点，DB 行到达后校正 `created_at`，不要等“当前回合过滤 + BFS”才首次出现。
4. **孙辈刷新**：不要只靠 15s 节流；subagent-start 在根树可见时插入 pending 占位。
5. **多轮标定**：至少 10–20 轮简单 echo + 真实短任务，报 p50/p95/max；当前 3 轮只能证明趋势。
6. **人类复测口径**：只看三段——提交 → 立方体 → 首文本；不要把 API ack 和首 token 直接比。

---

## 九、证据与限制

- 3 轮原始：`test_reports/f27/r8/speed2/round1_raw.json`、`round2_raw.json`、`round3_raw.json`、`rounds.json`。
- 静态数据流：`test_reports/f27/r8/speed2/TREE_STATE_TRACE.md`。
- 核/父日志：`~/.local/share/opencode/log/opencode.log`；cherry `EurekaAgentDev/logs/app.2026-10-26.79.log`；DB `agents.db`。
- 限制：同一父会话/provider/机器；3 轮；面板已提前打开；T1 不可判定；pre-stream 内部构成不可判定；历史 18s 单样本。
