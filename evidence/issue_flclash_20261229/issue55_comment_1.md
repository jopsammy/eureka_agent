:::zh
## 一图看懂全貌

（点开可放大）

![issue55 全貌：投影层越权判死](https://raw.githubusercontent.com/jopsammy/eureka_agent/main/docs/figures/issue55_projection_verdict_case.png)

一句话：**内核还在跑（合法、未判死）**，但**表现层用自己 15 秒的计时器 + 一次「非 busy」探针，替权威层下了「回合中断」的判决**，并把「内核已收口」写进了界面。

这不是一处判据写错，而是**每一处局部都对、全局语义却错了**：在长程实践理论里，它是**失效 III**（在需要价值裁决的节点，用局部便利替代全局判断）的经典案例，共享根因是「**预闭合**」——在信息尚未封闭的检查点上，用已有材料强行闭合下一步。

:::en
## The whole picture in one figure

(click to zoom)

![issue55 overview: the projection layer usurps the verdict](https://raw.githubusercontent.com/jopsammy/eureka_agent/main/docs/figures/issue55_projection_verdict_case.png)

In one sentence: **the kernel was still running (legitimately, not judged dead)**, yet **the presentation layer used its own 15-second timer plus one "not busy" probe to render the verdict of "turn interrupted" on behalf of the authority layer** — and wrote "the kernel has closed the turn" into the UI.

This is not one wrong predicate. **Every local piece was right, while the global semantics went wrong.** In long-horizon practice theory it is a canonical case of **Failure III** (at a node that requires a value judgement, local convenience is substituted for global judgement), and the shared root cause is **pre-closure** — a single-shot closure system forces closure on an unclosed checkpoint with whatever materials are at hand.

:::zh
## 当时到底发生了什么（时间线，北京时间）

| 时刻 | 事件 | 来源 |
|---|---|---|
| 16:33:46.144 | 回合开始：`message.user` / `session.status busy` | `timeline.jsonl`、`state-timeline.json` |
| 16:33:50–16:34:12 | 工具调用：`bash · 19.9s`（✗）、`webfetch · 19.8s`（✓）等 | `timeline.jsonl` |
| **16:34:14.636** | 最后一个事件（`stream 生成 ×4` / `step.ended finish=tool-calls` / `status busy`） | `timeline.jsonl` |
| **16:34:14.636 → 16:34:38.395** | **事件流静默 23.759 秒**（期间一件 `bash · 23.8s` 正在跑） | 同上 |
| 16:34:38.395 | 下一事件：`tool ✗ bash · 23.8s`（×2）+ `status busy ×3` | 同上 |
| 16:34:46.258 | blackbox 导出；此时该会话**仍 busy**（自 16:33:46 起无 busy→idle/terminal 迁移） | `state-timeline.json` |

- 内测目标机**没有开 VPN**，GitHub 不可达 → 下载类命令走到 ~20 秒超时；而 `bash` 执行期间不流式产出事件 → 23.759 秒静默（> 15 秒阈值）。
- 这是触发条件，**不是根因**：同一时刻权威侧一切正常——核 busy、anya（模块 17 状态机 / 看门狗）无一次 heal（`stale_busy_healed_total=0`）、租约无失败（`lease renew_failures_total=0`、`lease_lost_total=0`）、单分片健康。

:::en
## What actually happened (timeline, UTC+8)

| Time | Event | Source |
|---|---|---|
| 16:33:46.144 | turn starts: `message.user` / `session.status busy` | `timeline.jsonl`, `state-timeline.json` |
| 16:33:50–16:34:12 | tool calls: `bash · 19.9s` (✗), `webfetch · 19.8s` (✓), etc. | `timeline.jsonl` |
| **16:34:14.636** | last event (`stream` / `step.ended finish=tool-calls` / `status busy`) | `timeline.jsonl` |
| **16:34:14.636 → 16:34:38.395** | **23.759 s of event-stream silence** (a `bash · 23.8s` call was running) | same |
| 16:34:38.395 | next event: `tool ✗ bash · 23.8s` (x2) + `status busy ×3` | same |
| 16:34:46.258 | blackbox export; the session is **still busy** (no busy→idle/terminal transition since 16:33:46) | `state-timeline.json` |

- The test machine had **no VPN**, so GitHub was unreachable → the download command ran into a ~20 s timeout; and a running `bash` emits no stream events → 23.759 s of silence (> the 15 s threshold).
- That is the trigger, **not the root cause**: on the authority side everything was healthy — kernel busy, anya (module-17 state machine / watchdog) never healed (`stale_busy_healed_total=0`), no lease failure (`lease renew_failures_total=0`, `lease_lost_total=0`), the single shard healthy.

:::zh
## 界面为什么报这条错（判据链，已核实）

报错文案逐字对应渲染层的 **`D_div`** 分支（不是 `D_ack` / `D_self` / `D_end`）；三帧栈 = `buildTurnConvergedError`（159127）← SSE 路径 `fallback$1`（161899）← `tryResumeOnSentinel(...).then(...)` 的 fallback 分支（161908）。

`D_div` 触发 = **五个条件合取**（`turnConvergenceSentinel.ts:426-433`）：

1. 收到过执行证据（非 `raw init` 的任意 chunk）；
2. 探针 `GET {bridge}/api/session/{sid}/state` **可达**；
3. `kernelSessionId` 可解析；
4. 探针判**非 busy**；
5. 距最后一个事件 **≥ 15 秒**（5 秒一拍；阈值 15s = 正常收口延迟 p90 1.086s × ~14 上取）。

关键：第 4 条是**否定式证据**——只要探针答出下列任一，就算「非 busy」：
- `state = idle / terminal`（且 `active !== true`）；
- **HTTP 404**（直接被当成「会话不在运行态 = 核已收口」`turnConvergenceSentinel.ts:189-190`）；
- 「不在核 busy 集」（全表回退路径）。

而 `unavailable` / 非 2xx / 形状漂移 / 超时一律 `reachable=false`（失败关闭，**不**触发 `D_div`）。

**诚实边界**：导出包**没有渲染侧探针历史**（每拍探针检查的 HTTP 状态码 / 响应体 / `lastEventAt` 序列都没导出），所以「那一拍探针到底答了什么」**不能定案**。两条候选并列：(A) 核确实收了口但终态帧/事件流没送到渲染层（此时「未收到终态」字面成立，但把「已完成」结算成「中断」仍然错了）；(B) 探针在核 busy 时误答「非 busy」（404 / 读面陈旧帧 / 旧 sid 等）。无论 A 还是 B，「表现层替权威层下判决」这个结构事实都成立。

:::en
## Why the UI showed this error (predicate chain, verified)

The message text matches the renderer's **`D_div`** branch verbatim (not `D_ack` / `D_self` / `D_end`). The three stack frames: `buildTurnConvergedError` (159127) ← SSE-path `fallback$1` (161899) ← the fallback branch of `tryResumeOnSentinel(...).then(...)` (161908).

`D_div` fires on a **five-way conjunction** (`turnConvergenceSentinel.ts:426-433`):

1. execution evidence has been seen (any non-`raw init` chunk);
2. the probe `GET {bridge}/api/session/{sid}/state` is **reachable**;
3. `kernelSessionId` resolves;
4. the probe says **not busy**;
5. time since the last event is **≥ 15 s** (5 s cadence; 15 s = normal settling lag p90 1.086 s x ~14, rounded up).

Crucially, condition 4 is **negative evidence**: any of the following counts as "not busy":
- `state = idle / terminal` (with `active !== true`);
- **HTTP 404** (taken as "session not in the running table = the kernel has closed the turn", `turnConvergenceSentinel.ts:189-190`);
- "not in the kernel busy set" (full-table fallback path).

By contrast, `unavailable` / non-2xx / shape drift / timeout all fail closed into `reachable=false` and do **not** fire `D_div`.

**Honest boundary**: the export bundle has **no renderer-side probe history** (per-tick HTTP status, response body, `lastEventAt` sequence were all left out), so **which answer that tick actually got cannot be settled**. Two candidates stand side by side: (A) the kernel had really closed the turn but the terminal frame / event stream never reached the renderer (then "no terminal received" is literally true, yet settling a completed turn as an *interruption* is still wrong); (B) the probe answered "not busy" while the kernel was busy (404, a stale read-model frame, a stale sid, etc.). Either way the structural fact stands: **the presentation layer rendered a verdict on behalf of the authority layer**.

:::zh
## 这条判据是怎么长出来的（设计沿革：动机正当 → 口径滑移 → 补丁掩盖）

- **2026-10-05 F17 R3 设计、10-06 F17 R4 实施**：起因是实测的「通道断连型悬挂」——杀掉桥 31 秒，核已受理并跑完，但终态帧丢在死窗、重连不重放，渲染侧 `processing` 永久悬挂 **256.7 / 256.9 秒**（自然形态另有一例 **176.2 秒**）。设计哲学原文：「**不保证不断，保证断了必收敛——渲染层永不无条件相信中间态，核侧真相 + 本地超时双保险**」，并语义移植了 opencode 桌面版「持续校正回路」的参照（A-8 / A-9）。这套兜底**动机正确**（防永久转圈），判据也自洽（阈值有标定、红先证两跑、注入场景检出 3/3、正常轮 0/101 误报）。
- **口径第一次滑移（R3 → R4）**：R3 原定义是**正面证据**——「桥时间线存在该会话的 session idle 证据（`session.status idle` 事件）且其后无任何 message/step 事件」；而且原设计还特意注明「终态事件丢失型中 idle 证据本身也丢失 ⇒ `D_div` 对该型正确不触发」。R4 实施时的判据表变成了**否定式**——「该会话**不在核 busy 集**」。「不在忙集」对现役会话*看起来像* idle，但对「探针没答上来 / 查不到 / 状态陈旧」同样为真——**缺席 ≠ 收口**。
- **口径第二次滑移（定向探针）**：为了省轮询成本，探针改成单会话定向 `/state`，并把 **HTTP 404 直接判成「非 busy／已收口」**（源码注释写着「等价全表『不在状态表』= 非 busy」）。同一文件头注释却还停留在旧口径——**注释与实现已经不一致**，是漂移留下的化石。
- **补丁链（2026-10-10 ~ 10-11）**：R12 案2（订阅补产帧没有终态 → 15s 后误报）与 R14A（`D_self` 不看核 busy → 瞬断一拍就误报，修成「加 `!busy` 前置 + 连续 ≥2 拍才认定重连 + `busy` outcome 不落错误块」）。**每一次修的都是「误报的表面」，没有一次质疑机制本体**；R14A 的替代方案否决里还写着「删除 / 放宽阈值 ⇒ 否决：真『断了必收敛』语义（256s 前科）不能丢」——**兜底初衷的正当性被当成不可质疑的前提**，把「谁有权判死」这个问题一起挡在了门外。

:::en
## How this predicate came to be (design history: sound motive → drifting definition → masking patches)

- **2026-10-05 F17 R3 design, 10-06 F17 R4 implementation**: the trigger was a measured "channel-disconnect hang" — kill the bridge for 31 s: the kernel had accepted and finished the turn, but the terminal frame died in the dead window and is not replayed on reconnect, so the renderer sat in `processing` for **256.7 / 256.9 s** (another natural form: **176.2 s**). The design creed, verbatim: *"we do not promise no disconnects; we promise every disconnect converges — the renderer never trusts intermediate state unconditionally: kernel truth + local timeout, double insurance"*, porting the "continuous correction loop" reference from the opencode desktop app (A-8 / A-9). The fallback motive was **right** (prevent an endless spinner), the criteria were self-consistent (calibrated thresholds, red-before-green two-run evidence, 3/3 detection on injected hangs, 0/101 false positives on normal turns).
- **First drift (R3 → R4)**: the original R3 definition was **positive evidence** — "the bridge timeline holds a `session idle` event for this session and no message/step event follows"; the design even noted explicitly that "for the terminal-frame-lost form the idle evidence is lost too, so `D_div` correctly does not fire". The R4 predicate table turned it into **negative evidence** — "the session is **not in the kernel busy set**". "Not in the busy set" *looks like* idle for a live session, yet it is equally true for "the probe got no answer / cannot find it / the state is stale" — **absence is not closure**.
- **Second drift (directed probe)**: to cut polling cost the probe switched to a per-session `/state` call, and **HTTP 404 was mapped straight to "not busy / closed"** (the code comment says it is equivalent to "not in the status table = not busy"). The file header still carries the old definition — **comment and implementation disagree**, a fossil of the drift.
- **Patch chain (2026-10-10 ~ 10-11)**: R12 case 2 (a restored presentation stream with no terminal → false report after 15 s) and R14A (`D_self` did not check kernel busy → a single blip caused a false report; fixed with a `!busy` precondition, two-consecutive-miss confirmation, and a `busy` outcome that no longer drops an error block). **Every patch fixed the surface of a false alarm; none questioned the mechanism itself**; the R14A "alternatives rejected" note even says "removing / relaxing the thresholds ⇒ rejected: the real 'disconnect must converge' semantics (the 256 s precedent) cannot be lost" — **the legitimacy of the fallback was treated as an unquestionable premise**, which kept the question "who has the right to declare death" out of the room as well.

:::zh
## 根因：局部全部正确，全局语义错误

1. **三个「局部正确」叠加**：① 兜底初衷正确（256.9 s 永久悬挂是真问题）；② 判据自洽且可机判（五合取 + 标定 + 0/101 误报 + 红先证）；③ 有 opencode 参照与「fail-closed 不谎报成功」的正当性外衣。单点复盘时，**每一句判据都挑不出错**。
2. **语义漂移三处（都「表面看起来等价」）**：正面 idle 证据 → 否定式「不在 busy 集」；404 从「无判据」→「已收口」；完成证据 `done` 的口径按 legacy 核（`time.completed` / `step-finish`）写，而默认 Prokaryon 核两者都不产。
3. **裁判主体落到表现层**：架构意图是**表现层只做投影**（裁定回合是否结束、是否中断、是否「呆住」，属权威层——核真相 / 治理 / 价值层）。而 `D_div` 的「结算」写的是**终态**（消息转 `ERROR` + 落错误块 + 落库），不是「显示一条提示」；它由渲染层本地定时器（5 s 拍）+ 本地探针（5 s 超时）单方完成，还把「内核已收口」这句**权威层断言**写进了文案。
4. **判死权逃逸（adjudication escape，本讨论的自拟工作用语）**：这次判死从一开始就**不在 anya 防呆抽象的覆盖域里**——它不是治理面的一条裁决、不进任何登记，只以「本地定时器 + 探针 + 文案」的形态活在渲染进程里。所以**即使把整个防呆抽象从头扫到尾也永远扫不到它**；只能从它的后果（用户可见的报错）里看见它。
5. **第二层根因（为什么一触发就必然报错）**：触发后代码会先尝试「断面续跑」`tryResumeOnSentinel`，但只有 `attribution === 'done'` 才能 `resumed`；`done` 需要 `/message` 投影带 `time.completed` 或 `step-finish`——默认 Prokaryon 核的投影**只写 `time.created`、不产 `step-finish`** ⇒ `done` 恒假 ⇒ 恒返回 `fallback` ⇒ **默认核下只要 `D_div` 被触发一次，就必然是一条可见报错，不存在静默恢复路径**。

:::en
## Root cause: locally all correct, globally wrong semantics

1. **Three "locally correct" pieces stroke together**: (i) the fallback motive is right (256.9 s of an endless spinner is a real problem); (ii) the criteria are self-consistent and machine-checkable (five-way conjunction + calibration + 0/101 false positives + red-before-green evidence); (iii) it carries an opencode reference and the "fail-closed, never fake success" legitimacy. In a single-point review, **not one sentence is refutable**.
2. **Three semantic drifts (all "seemingly equivalent")**: positive idle evidence → negative "not in the busy set"; HTTP 404 from "no evidence" → "closed"; the completion evidence for `done` was written against the legacy kernel (`time.completed` / `step-finish`), while the default Prokaryon kernel produces neither.
3. **The adjudicating subject landed on the presentation layer**: the architecture intends the **presentation layer to be a projection only** — whether a turn ended, was interrupted, or "hung" belongs to the authority layer (kernel truth / governance / value layer). Yet `D_div`'s "settle" writes a **terminal state** (message → `ERROR` + error block + persisted), not a mere notice; it is done single-handedly by a renderer-local timer (5 s tick) plus a local probe (5 s timeout), and it even writes the **authority-layer assertion** "the kernel has closed the turn" into the message.
4. **Adjudication escape (working term coined in this thread)**: this verdict never sat inside the anya fool-proofing abstraction to begin with — it is not a governance ruling, enters no ledger, and lives only as "local timer + probe + text" inside the render process. So **scanning the whole fool-proofing abstraction end to end can never find it**; it can only be seen through its consequence (the user-visible error).
5. **The second-layer root cause (why any trigger necessarily becomes a visible error)**: once fired, the code first tries the "sectional resume" `tryResumeOnSentinel`, but only `attribution === 'done'` can return `resumed`; `done` needs the `/message` projection to carry `time.completed` or a `step-finish` part — and the default Prokaryon projection **writes only `time.created` and emits no `step-finish`** ⇒ `done` is always false ⇒ `fallback` always ⇒ **under the default kernel, one single `D_div` firing must surface as a visible error; there is no silent-recovery path**.

:::zh
## 为什么拖到现在才暴露

- **开发机有 VPN、GitHub 秒回**：造不出「20 秒以上零事件」的合法静默窗，15 秒阈值永远喂不满；当时的「正常轮 0/101 误报」样本里没有任何一次 20 秒级网络超时工具调用。
- **补丁把每次都修成了「误报」**：R12 案2、R14A 都在「表面」闭环，还带着「红先证 + 回归全绿」，反而加固了「这条机制是对的」的错觉。
- **判决主体一直被当作「兜底」**：表现层在人的心智里只是投影，局部执行意识也不会主动去问「谁在判死」；直到目标机这个外部漂移（无 VPN / 网络不可达 / 长时间超时）把它顶出来。
- 同一天另一份目标机报告里已有同族现象：内核跑了 16 分钟、前端一个事件都没收到（事件交付缺口是既有病）。

:::en
## Why it took this long to surface

- **The dev machine has a VPN and GitHub answers instantly**: no legitimate "20 s+ zero-event" silence can be produced, so the 15 s threshold is never fed; the "0/101 false positives on normal turns" sample contained not a single 20 s-class network-timeout tool call.
- **Patches always framed it as a false alarm**: R12 case 2 and R14A both closed on the surface, with red-before-green and all-green regressions, which reinforced the illusion that "this mechanism is right".
- **The adjudicating subject kept posing as a "fallback"**: in people's mental model the presentation layer is just a projection, and local execution attention never asks "who is passing the verdict"; only the target machine's external drift (no VPN / unreachable network / long timeouts) pushed it out.
- Another report from the same machine on the same day shows the same family: the kernel ran for 16 minutes while the front end received zero events (an event-delivery gap was already a known illness).

:::zh
## 长程实践理论映射（论文《长程实践：超越单次能力的结构下限》）

**信息当前不可得的四种来源，本案同时在场**（`K_{i+1} ∉ Fold(I_i)`）：

| 来源 | 本案体现 |
|---|---|
| **认知缺口** | 没开 VPN：下载是否成功、要多久，真值只有执行后才产生；哨兵在 15 秒处就替它闭合了 |
| **媒介强制** | 事件流单向不重放：终态帧可能丢在死窗；导出包连渲染侧探针历史都没有，事后无法回放「哪一拍答了什么」 |
| **决策分叉** | 「该不该判死、由谁判」本是一个尚未提交的分支（判 → 写终态 + 错误块 + 可重试；不判 → 继续 / 上报 unknown / 交治理层）；渲染层用本地定时器把它坍缩成一个执行层技术指标 |
| **外部漂移** | 目标机网络 / 环境状态是世界在后续时刻的真值；开发机有 VPN ⇒ 该真值从未进入开发期信息集，长期不可见 |

**失效 III 的映射**（原文）：「在遇到阻碍时……在局部范围内寻找最快通过当前障碍的方案……**每一步在局部看都『合理』，但累积数步之后，系统已经偏离原始目标**」；「把一个**需要外部价值判断才能闭合的分叉，当作一个可以在执行层内部通过技术指标闭合的优化问题**」。本案的执行主体不是 LLM 策略，而是**工程设计链**；「局部便利」不是删校验，而是用「15 秒没事件就结算」替代「是不是真的结束了」这一价值/权限分叉。

**共享根因（原文）**：「单次闭合系统试图在信息尚未封闭的检查点上，用自己已有的材料强行闭合下一步……**把本属于 $c_{i+1}$ 才应被确定的信息身份，提前在 $c_i$ 处『预闭合』**」。本案即：把「回合是否已结束」这一应在工具返回 / 核 idle / 权威层裁定后才确定的信息身份，在 15 秒静默处用本地材料预闭合。

**结构下限对照**：违反 **条件 6 未闭合标记**（把「不可判定」写成「已闭合」，且无三值）；违反 **补偿 3 独立评测**（判决者 = 探针发起者 = 终态写入者，同一渲染层，非独立双源）；违反 **条件 5 状态传递**（事后断面缺探针历史 / `lastEventAt` / sid，无法恢复当时判据依据）；违反 **条件 2 价值闭合 / 补偿 7**（不可逆的终局裁定被降级为本地技术指标，无任何外部裁决节点）。

:::en
## Mapping to long-horizon practice theory (paper: *Long-Horizon Practice: Beyond the Structural Floor of Single-Shot Capability*)

**All four sources of "information not yet obtainable" are present at once** (`K_{i+1} ∉ Fold(I_i)`):

| Source | How it shows up here |
|---|---|
| **Cognitive gap** | no VPN: whether the download succeeds and how long it takes is a truth that only exists after execution; the sentinel closed it at 15 s on its behalf |
| **Medium constraint** | the event stream is one-way and not replayed: the terminal frame can die in the dead window; the export bundle does not even hold the renderer's probe history, so "what that tick answered" cannot be replayed afterwards |
| **Decision fork** | "whether to declare it dead, and who may do so" is an uncommitted branch (yes → terminal + error block + retry; no → keep going / report unknown / hand to governance); the renderer collapsed it into an execution-layer metric with a local timer |
| **External drift** | the target machine's network / environment is the world's state at a later time; the dev machine has a VPN ⇒ that truth never entered the dev-time information set and stayed invisible |

**Failure III mapping** (verbatim): *"when hitting an obstacle … the most common strategy is to look for the quickest way past the obstacle inside the local scope … **every step looks 'reasonable' locally, yet after several steps the system has drifted from the original goal**"*; *"turning a fork that **requires an external value judgement to close** into an optimization problem that can be closed by an execution-layer technical metric"*. Here the executor is not an LLM policy but the **engineering design chain**; the "local convenience" is not deleting a check but replacing "is it really over?" (a value / authority fork) with "no event for 15 s ⇒ settle".

**Shared root cause** (verbatim): *"a single-shot closure system tries to force closure on an unclosed checkpoint with whatever materials it holds … **pre-closing at c_i an information identity that belongs to c_{i+1}**"*. Here: "has the turn ended" belongs to the moment after the tool returns / the kernel goes idle / the authority layer rules, yet it was pre-closed at 15 s of silence with local materials.

**Against the structural floor**: violates **Condition 6 (unclosed marking)** — "undecidable" was written as "closed", with no tri-state; violates **Compensation 3 (independent evaluation)** — the verdict giver is the probe initiator is the terminal writer, all the same renderer, not two independent sources; violates **Condition 5 (state transfer)** — the post-hoc section lacks probe history / `lastEventAt` / sid, so the basis of the verdict cannot be recovered; violates **Condition 2 (value closure) / Compensation 7** — an irreversible terminal ruling was downgraded to a local technical metric with no external adjudication node.

:::zh
## 修复方向（A 路线）：表现层只做投影

- **投影不做裁定**：渲染层不写终态、不构造权威断言；「回合是否中断 / 呆住 / 失败」由权威层（核真实终态 / anya 治理面 / 主进程看门狗 / 裁决）给出，表现层只负责显示。
- **长时无终态只报「观测缺口 / unknown」**：若渲染层在 15 秒静默处要表达什么，只能落在三值里的「当前不可判定」，不落 `ERROR` 终态、不写「可重试的中断结算」、不落库为回合结果。
- **判据语义（若还保留检测器，且必须在治理抽象内）**：否定式证据不得当「已收口」；404 不得判「非 busy」（按 `reachable=false` 无判据处理或上交）；「不知道」不得折叠成「非 busy」；收敛判定须 ≥2 个**独立**证据源一致。
- **补齐完成证据**：让 `/message` 投影带完成态（`time.completed` 或 `step-finish`，或等效权威标记）；否则任何续接 / 恢复通道在默认核下永不可达。
- **补齐观测缺口**：blackbox 导出增加每拍哨兵诊断（`reason` / `reachable` / `busy` / HTTP 状态码 / `lastEventAt` / `kernelSessionId` / `hadExecutionEvidence`）与 `agentSessionId` 回填时序。
- **文案不得在未确认时说「内核已收口」**：用户可见词义须与触发分支的实际证据等级一致。

> 状态：以上是**修复原则**，尚未实施；实施另立任务。

:::en
## Fix direction (Route A): the presentation layer is a projection only

- **A projection does not adjudicate**: the renderer writes no terminal state and makes no authority assertion; "did the turn end / hang / fail" is decided by the authority layer (real kernel terminal / anya governance / main-process watchdog / rulings), and the presentation layer only displays it.
- **Prolonged silence without a terminal reports an observation gap / unknown**: if the renderer must express anything at 15 s of silence, it may only use the tri-state "currently undecidable" — no `ERROR` terminal, no "retryable interruption settlement", nothing persisted as a turn result.
- **Predicate semantics (if any detector survives, it must live inside the governance abstraction)**: negative evidence must not count as "closed"; HTTP 404 must not mean "not busy" (treat as `reachable=false`, no evidence, or escalate); "don't know" must not collapse into "not busy"; a convergence verdict needs ≥ 2 **independent** sources that agree.
- **Provide completion evidence**: let the `/message` projection carry completion state (`time.completed` or `step-finish`, or an equivalent authoritative marker); otherwise no resume/recovery channel can ever be reached under the default kernel.
- **Close the observation gap**: add per-tick sentinel diagnostics to the blackbox export (`reason` / `reachable` / `busy` / HTTP status / `lastEventAt` / `kernelSessionId` / `hadExecutionEvidence`) and the `agentSessionId` write-back timeline.
- **Never say "the kernel has closed the turn" before it is confirmed**: user-visible wording must match the evidence grade of the branch that fired.

> Status: the above are **fix principles**, not yet implemented; implementation gets its own task.

:::zh
## 产物与引用

- **案例全文（含证据核对、设计沿革、理论映射、修复原则、三段交接）**：`.eureka/documents/20261230_模块0_表现层越权判死案例.md`
- **双语总览图（2560×1600）**：`docs/figures/issue55_projection_verdict_case.png`（图注：`docs/figures/issue55_projection_verdict_case.CAPTION.md`）
- **证据与复算**：`evidence/issue_flclash_20261229/`（`laneA_sentinel_path.md` / `laneB_core_busy_truth.md` / `laneC_evidence_timeline.md`、复算脚本 `laneC_stats*.py`、图源与渲染脚本 `figure/`）
- **提交**：`ad93ca06c`（main）——上述文档 + 图 + 证据已入公开仓。

:::en
## Artefacts and references

- **Full case write-up (evidence check, design history, theory mapping, fix principles, three-part handover)**: `.eureka/documents/20261230_模块0_表现层越权判死案例.md`
- **Bilingual overview figure (2560×1600)**: `docs/figures/issue55_projection_verdict_case.png` (caption: `docs/figures/issue55_projection_verdict_case.CAPTION.md`)
- **Evidence and recomputation**: `evidence/issue_flclash_20261229/` (`laneA_sentinel_path.md` / `laneB_core_busy_truth.md` / `laneC_evidence_timeline.md`, recomputation scripts `laneC_stats*.py`, figure source and renderer `figure/`)
- **Commit**: `ad93ca06c` (main) — the documents, the figure and the evidence are in the public repository.

:::zh
## 仍未定案（诚实边界）

1. `D_div` 命中那一拍探针实际收到的 HTTP 状态码 / 响应体：导出包没有渲染侧探针历史，无法区分 (A) 终态帧未送达 还是 (B) 探针误答（404 / 读面陈旧帧 / 旧 sid 等）。
2. 目标机打包 asar 与本仓源码未做逐字节比对（仅核对同名 bundle 的三帧行号与控制流语义一致）。
3. 「#5 回合 = 从 GitHub 下载 flclash」这一对应来自工具形态（`websearch` + `webfetch` + 多次 `bash` 失败）与用户反馈，导出包不含提示词文本，属推断而非直接字段。
4. 附带发现的 `e35` 探针风暴（`expectStatus` 与实际 400/404 不符、面板展开期 500ms 无退避）是**独立缺陷**，建议另案跟踪，不并入本案。

:::en
## Still not settled (honest boundary)

1. The HTTP status / body the probe actually received on the firing tick: the export has no renderer probe history, so (A) terminal frame not delivered vs. (B) a wrong probe answer (404 / stale read-model frame / stale sid) cannot be told apart.
2. The packaged asar on the target machine was not byte-compared against this repository's source (only the same-named bundle's three frame lines and control-flow semantics were matched).
3. The correspondence "turn #5 = downloading flclash from GitHub" rests on tool shapes (`websearch` + `webfetch` + repeated failing `bash`) and user feedback; the export contains no prompt text, so this is an inference rather than a direct field.
4. The `e35` probe storm found alongside (`expectStatus` mismatching the real 400/404; 500 ms cadence with no backoff while the panel is open) is an **independent defect** and best tracked separately, not merged into this one.
