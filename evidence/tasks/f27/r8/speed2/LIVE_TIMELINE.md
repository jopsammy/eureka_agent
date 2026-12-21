# f27 R8 speed2 —— 简单 echo 委派 T0–T5 实测时间线

> 范围：**只读 / 可注入提示词**的 live 调查。未改产品代码、未重启 dev、未杀核/桥、未触碰 `public/`。
> 结果口径：**3 轮串行真实 UI 委派**（不是全量、不宣称产品闭合）。每轮单次 ≤ 280s。
> 生成时间：2026-10-26 23:28（本机 UTC+8）。

## 一、结论先行

1. **本轮 3 轮 `T0→T2` 为 9.35s / 9.77s / 10.17s，没有复现 18s**。历史 18.08s 样本属于偏慢样本。
2. **18s 已可分解，主因不是桥、不是 DB 登记、不是 UI**：
   - 历史 18.08s = 用户/助手消息提交 **0.57s** + **核内 pre-stream 准备 12.02s** + **模型流+task 工具派发 5.42s** + DB 登记 **0.065s**。
   - 3 轮同结构：pre-stream **6.31–7.68s** + 模型流+派发 **1.35–1.77s** + DB **38–150ms**。
   - **pre-stream 窗口内部到底在做什么 = 当前不可判定**（没有更细粒度的核内插桩）；但可确定它发生在 `LLM.run` 打 `message=stream` 日志之前，即**尚未开始任何模型 token 生成**。
3. **T1 不可作为委派发出时刻**：桥/核可观测的 `session.next.tool.called` 与 task part `state.time.start` **全部晚于 T2**（核事件 +4.6~+5.5s，桥带 input 事件 +10.4~+11.7s，state.start +4.6~+5.5s）。因此「父线程发出委派」的语义时刻 **当前不可判定**；不能用这些时间戳反推 T0→T2。
4. **T4 首次直接测到**：面板已提前打开时，集群树立方体在 **DB 登记后 2.08–2.47s** 出现（T2 后 2.22–2.52s）。旧报告用 DB `created_at` 作 T3 代理是合理的下限，但树节点的真实可见还要再加 ~2.2–2.5s。
5. **副作用发现（同样重要）**：child 自身在每个模型 step 前也有 **10.3–11.5s（step0）/ ~6.0s（step1）** 的核内 pre-stream 窗口。简单 echo 的 child 首文本 `T2→T5` 为 34.8–37.2s，其中约 **16.4s 是核内 pre-stream**，约 18.9s 才是模型/工具执行。说明该开销不是父会话独有，也不是「大历史上下文」独有（空 child 也会发生）。

---

## 二、测量口径与证据源

| 点 | 定义 | 本轮取法 |
|---|---|---|
| T0 | 用户输入发送 | CDP 注入前 renderer `Date.now()`（同机时钟），再记录注入后 `Date.now()` 作对照 |
| T1 | 父线程「发出委派」可观测时刻 | 桥 `session.next.tool.called`（tool=task）与核原始 SSE `message.part.updated`（task part pending）**接收时刻**；另记 task part `state.time.start` 作对照。**三者均在 T2 之后，见 §五** |
| T2 | child 子会话创建 | 核 `/session` 中 `parentID=父会话` 且 `time.created≥T0-5s` 的新会话；另用核 SSE `session.created` 交叉验证 |
| T3 | 后台登记完成 | cherry `agents.db.sessions.created_at`（`agent_session_id=child`）+ 主进程日志 `Kernel mirror session registered` 时间（日志秒精度） |
| T4 | 集群树立方体首次可见 | 面板提前打开；页面内 MutationObserver 监听 `[data-cluster-node]` 新增，节点 id == child **cherry id** 的首现时刻；并用 DOM 轮询复核 |
| T5 | child 首条 token/文本 | child `/session/{id}/message` 的 assistant `text` part `time.start`；同时记录 assistant message created/completed |

附加证据源：核日志 `~/.local/share/opencode/log/opencode.log` 的 `message=loop / process / stream`、cherry 主日志 `.../EurekaAgentDev/logs/app.2026-10-26.79.log`。

> 口径说明：`message=process` 是 `SessionProcessor.process` 入口，紧接着调用 `llm.stream`；`message=stream` 是 `LLM.run` 第一行日志（provider 调用之前，源码锚点 `opencode/packages/opencode/src/session/llm.ts:86`）。因此 `loop→process/stream` 的间隔 = **核内 pre-stream 准备**，不是模型生成。

### 2.1 器械自检（每轮）

| 项 | R1 | R2 | R3 |
|---|---|---|---|
| 注入后父 user 消息文本可读（ASCII） | ✅ `SPEED2-R1...` | ✅ `SPEED2-R2...` | ✅ `SPEED2-R3...` |
| 面板在注入前已打开 | 注入前由关→开，注入时 `panel=true` | ✅ `panel=true` | ✅ `panel=true` |
| 目标 child 节点 id 与 DB cherry id 一致 | ✅ | ✅ | ✅ |
| DOM 命中时节点状态 | `running`，节点数 2 | `running`，节点数 2 | `running`，节点数 2 |
| 首文本内容 | `OK` | `OK` | `OK` |
| 页面 `timeOrigin` 是否稳定 | 未重载（同一 CDP 会话） | 同左 | 同左 |

> 与上一轮失败的差别：上次轮询用错 id（核 id vs cherry id）与节点过滤判断混同；本轮以 **child cherry id** 精确匹配，并保留 panel 自检，因此 T4 真正测到。

---

## 三、3 轮 T0–T5 表（本机本地时间 UTC+8）

### 3.1 绝对时刻

| 轮 | T0 | T1 桥观察 | T1 核观察 | T2 child 创建 | T3 DB 登记 | T4 立方体首现 | T5 首文本 |
|---|---|---|---|---|---|---|---|
| R1 | 23:16:20.920 | 23:16:36.443 | 23:16:36.429 | 23:16:31.094 | 23:16:31.132 | 23:16:33.599 | 23:17:06.087 |
| R2 | 23:22:03.699 | 23:22:17.742 | 23:22:17.685 | 23:22:13.044 | 23:22:13.177 | 23:22:15.260 | 23:22:47.829 |
| R3 | 23:23:35.277 | 23:23:51.124 | 23:23:50.600 | 23:23:45.051 | 23:23:45.201 | 23:23:47.575 | 23:24:22.214 |

### 3.2 相对 T0 的差值（ms）

| 轮 | T1 桥 | T1 核 | T2 | T3 DB | T4 立方体 | T5 首文本 |
|---|---:|---:|---:|---:|---:|---:|
| R1 | +15,523 | +15,509 | **+10,174** | +10,212 | +12,679 | +45,167 |
| R2 | +14,043 | +13,986 | **+9,345** | +9,478 | +11,561 | +44,130 |
| R3 | +15,847 | +15,323 | **+9,774** | +9,924 | +12,298 | +46,937 |

> T1 列仅作「可观测事件」记录，**不是合法委派时刻**（晚于 T2，见 §五）。「T1 桥」取最早一帧 `session.next.tool.called`（R1 为 pending/空 input；R2/R3 为 running+input），「T1 核」取 task part pending。

### 3.3 关键相邻差值（ms）

| 腿 | R1 | R2 | R3 |
|---|---:|---:|---:|
| T0 → 父 user 消息 created | 668 | 1,133 | 1,345 |
| T0 → 父 assistant 消息 created | 842 | 1,269 | 1,497 |
| 父 assistant created → 核 `process/stream`（pre-stream） | **7,675** | **6,308** | **6,923** |
| 核 `stream` → T2（模型流+task 派发） | **1,655** | **1,765** | **1,352** |
| T2 → T3 DB 登记 | **38** | **133** | **150** |
| T3 DB → T4 立方体首现 | **2,467** | **2,083** | **2,374** |
| T2 → T4 立方体首现 | 2,505 | 2,216 | 2,524 |
| T2 → T5 首文本 | 34,993 | 34,785 | 37,163 |
| T0 → T5 首文本 | **45,167** | **44,130** | **46,937** |
| 桥最早 `tool.called` − T2 | +5,349 | +4,698 | +6,073 |
| 桥 `running+input` − T2 | +10,449 | +10,432 | +11,684 |
| 核 task pending − T2 | +5,335 | +4,641 | +5,549 |
| task part `state.time.start` − T2 | +5,295 | +4,613 | +5,512 |
| 桥最早事件 − 核 task pending | +14 | +57 | +524 |

> R1 桥最早帧是 pending（empty input）；R2/R3 未捕获 pending 帧，最早为 running+input。后两行的对照因此不是同一状态帧（仅作桥接收延迟上界）。

---

## 四、立方体出现 vs DB 登记

| 轮 | DB 登记 | 立方体首现（observer） | 差 | DOM 轮询复核 |
|---|---|---|---:|---|
| R1 | 23:16:31.132 | 23:16:33.599 | **+2,467ms** | +2,577ms，命中且 `running` |
| R2 | 23:22:13.177 | 23:22:15.260 | **+2,083ms** | +2,090ms，命中且 `running` |
| R3 | 23:23:45.201 | 23:23:47.575 | **+2,374ms** | +2,509ms，命中且 `running` |

结论：**登记腿本身快（38–150ms），但「登记 → 树可见」还有约 2.1–2.5s 的渲染/投影延迟**。这解释了为什么从「DB 有行」到「人类看到立方体」仍有一段体感差。面板是提前打开的，因此这 2.1–2.5s 不含「打开面板」本身。

附加日志：`Kernel mirror session registered` 与 `Governance child session already registered` 均与 DB `created_at` 同一秒（日志秒精度），T3 事件侧与 DB 侧一致。**本轮未捕获到字面 `subagent-start` / `[probe]` 行**（新路径下未打印该调试行）；可用的登记事件侧证据即 `Kernel mirror session registered`。

---

## 五、T1 专项：可观测事件为什么不能当「发出委派」

3 轮一致出现「**child 先存在，父 task 事件后到**」：

| 轮 | T2 | 核 task pending | task part state.start | 桥 tool.called（带 input） | 桥/核相对 T2 |
|---|---|---|---|---|---|
| R1 | :31.094 | :36.429 | :36.389 | :41.543 | 核 +5.3s / 桥 +10.4s |
| R2 | :13.044 | :17.685 | :17.657 | :23.476 | 核 +4.6s / 桥 +10.4s |
| R3 | :45.051 | :50.600 | :50.563 | :56.735 | 核 +5.5s / 桥 +11.7s |

- **不能用** `task part state.time.start` 作 T1：它比 child 创建晚 4.6–5.5s，是**持久化/提交时间**，不是委派发出时间。
- **桥本身不慢**：R1 桥 pending 帧与核 task pending 仅差 14ms；桥的 10s 级延迟来自「带 input 的 running 帧」本身在核侧就晚。
- **语义 T1 = 不可判定**：没有任何可观测事件落在 T0 与 T2 之间并明确对应「父模型发出 task 调用」。最接近的上游边界是 `message=stream`（父 provider 流开始，T0+7.6~8.5s），但它不是 tool called。

> 因此对 T0→T2 的解释不能引用 T1；只能按 **消息提交 / pre-stream / 模型+派发** 三段来分。

---

## 六、18s 归因（历史样本 + 3 新轮对照）

历史样本：`test_reports/f27/r8/live_speed_t0.json`，child `ses_e88021b9fffeM2q2hxkyB3xslm`，T0 = 23:34:32.196（本地），T0→T2 = **18,012ms**。

### 6.0 历史样本的父会话时间戳（均相对 T0，ms）

| 事件 | 相对 T0 | 说明 |
|---|---:|---|
| 父 user 消息 `time.created` | +457 | 提交/落库正常 |
| 父 assistant 消息 `time.created` | +577 | 助手消息建立 |
| **child 内核 `time.created`（T2）** | **+18,012** | child 真正存在 |
| 父 reasoning part `time.start` | +22,963 | **晚于 child 4,951ms** |
| 父 text part `time.start` | +23,102 | **晚于 child 5,090ms** |
| 父 task part `state.time.start` | +23,206 | **晚于 child 5,194ms** |
| 父 assistant 消息 `time.completed` | +98,814 | 回合结束（含 child 执行与二次汇报） |
| 桥 `session.next.tool.called` | **不可判定** | 历史轮未挂桥监听；3 新轮已补测且该事件晚于 T2 |

> 这张表是「时间戳记录口径」问题的直接证据：父 assistant 的 reasoning/text/task part 时间戳全部晚于 child 创建，而 child `time.created` 与 DB `created_at` 一致。**因此不能用这些 part 时间戳反推委派顺序或 T1。**

| 分段 | 历史 18s 样本 | R1 | R2 | R3 |
|---|---:|---:|---:|---:|
| T0 → 父 `loop step0` | 570 | 835 | 1,263 | 1,491 |
| **父 `loop` → 核 `process/stream`（pre-stream 准备）** | **12,022** | **7,682** | **6,314** | **6,929** |
| **核 `stream` → T2（模型流 + task 工具创建 child）** | **5,418** | **1,655** | **1,765** | **1,352** |
| T2 → T3 DB 登记 | 65 | 38 | 133 | 150 |
| T0 → T2 | **18,012** | 10,174 | 9,345 | 9,774 |

### 6.1 判定

| 问题 | 判定 |
|---|---|
| 18s 是父模型生成吗？ | **不是「整段 18s 都是模型生成」**。其中约 12.0s 发生在 provider 流开始之前（核内 pre-stream），不是 token 生成 |
| 18s 是桥/IPC 吗？ | **无证据**。桥事件在 T2 之后；桥 pending 与核 pending 仅差 14ms（R1） |
| 18s 是核 spawn 吗？ | **部分**。`stream→T2` 5.4s 包含模型生成 task 参数 + task 工具内 `sessions.create`；spawn 自身没有独立可观测耗时，**不可再细分** |
| 18s 是时间戳记录口径吗？ | **部分相关**：task part `state.time.start` 比 child 晚 5.2s，`reasoning/text` part 时间也同样晚于 child。**part 时间戳不能当日志顺序真相**；但 T2（child `time.created`）与 DB 时间彼此一致，T0→T2 本身是真实的 |
| 18s 是 DB 登记/树渲染吗？ | **不是**。DB 65ms；树渲染在 T3 之后（本轮 2.1–2.5s），不计入 T0→T2 |
| pre-stream 12s 里具体做了什么？ | **当前不可判定**。代码位置在 `runLoop` 的 `loop` 日志之后、`SessionProcessor.process` 之前；可含消息读取/压缩、上下文组装、会话锁/排队、工具注册等，但无更细插桩 |

### 6.2 为什么历史样本 18s、本轮只有 ~10s

- 差异几乎全在 **pre-stream**：12.0s → 6.3–7.7s；
- `stream→T2` 也从 5.4s 降到 1.35–1.77s；
- DB 仍为 38–150ms；T0→消息提交为 0.46–1.50s，量级未变。
- 该差异可能来自负载、上下文状态、provider 排队、核内调度等，**单样本无法判定**；3 轮也不足以定分位数。

---

## 七、附带发现：child 自身的 pre-stream 同样显著

简单 echo 的 child 首文本并非「child 创建后马上出字」：

| 段（相对 T2） | R1 | R2 | R3 | 历史 |
|---|---:|---:|---:|---:|
| T2 → child `loop step0` | 93 | 91 | 76 | 91 |
| **step0 pre-stream**（loop0→stream0） | **10,370** | **10,336** | **11,544** | **14,019** |
| step0 执行（stream0→loop1，含 bash） | 11,204 | 12,228 | 13,151 | 18,339 |
| **step1 pre-stream**（loop1→stream1） | **6,011** | **5,977** | **5,967** | **10,411** |
| stream1 → 首文本 `OK` | 7,315 | 6,153 | 6,425 | 10,476 |
| **T2 → T5 合计** | **34,993** | **34,785** | **37,163** | **53,336** |

即：child 首文本等待中约 **16.4s 是核内 pre-stream**（R1/R2/R3 合计 16.4/16.3/17.5s），其余才是模型/工具。**空 child 也一样**，说明这不是「父会话历史太大」单一因素，而是系统性的每步 pre-stream 开销（具体组成不可判定）。

---

## 八、不可判定项（显式登记）

1. **语义 T1**：父线程「发出 task 委派」的精确时刻 → 当前不可判定（所有可观测事件晚于 T2）。
2. **pre-stream 12s / 6–8s 的内部构成** → 当前不可判定（缺核内分段插桩；只能定位到 `loop` 与 `process/stream` 之间）。
3. **`stream→T2` 内「模型生成 task 参数」vs「task 工具 sessions.create」的拆分** → 当前不可判定。
4. **18s 是否可复现为常态** → 当前不可判定；本轮 3 轮为 9.3–10.2s，历史为 18.1s，样本量不足。
5. **首文本延迟的模型基线** → 当前不可判定；未与其他 provider/模型做对照。
6. **树立方体 2.1–2.5s 的具体投影链内部占比** → 当前不可判定（只测到 DB→DOM 的端到端差）。
7. **`global event dropped: no listener for session`**（3 轮均在登记同秒出现）是否造成任何丢失/延迟 → 未证明因果，当前不可判定。

---

## 九、残余与限制

- 仅 **3 轮**、同一父会话、同一 provider（`Cherry-deepseek/deepseek-flash`）、同一台机器；**不能当全量，不宣称产品闭合**。
- 面板在注入前已打开；未测「面板关闭时用户点开」的路径（T4 会额外叠加打开成本）。
- T1 的否定结论来自本轮 3 轮 + 历史 1 轮，机制上可解释，但仍建议在核内 event/persist 层加打点复核。
- `/healthz` 等日志无异常；未发现桥/DB/UI 在 T0→T2 段内的异常等待。
- 本轮未改产品代码、未重启 dev、未杀核/桥、未触碰 `public/`。

---

## 十、原始证据

- `test_reports/f27/r8/speed2/round1_raw.json`
- `test_reports/f27/r8/speed2/round2_raw.json`
- `test_reports/f27/r8/speed2/round3_raw.json`
- `test_reports/f27/r8/speed2/rounds_raw.json`（3 轮原始合并）
- `test_reports/f27/r8/speed2/rounds.json`（T0–T5 / 差值 / 日志分解聚合）
- `test_reports/f27/r8/speed2/probe_timeline.py`（本轮探针）
- `test_reports/f27/r8/speed2/analyze_timeline.py`（日志分解与聚合）
- 历史对照：`test_reports/f27/r8/live_speed_t0.json`、`test_reports/f27/r8/R8_SPEED_RESEARCH.md`
- 核日志：`%USERPROFILE%\.local\share\opencode\log\opencode.log`
- cherry 主日志：`%APPDATA%\EurekaAgentDev\logs\app.2026-10-26.79.log`
- cherry 登记库：`%APPDATA%\EurekaAgentDev\Data\agents.db`
