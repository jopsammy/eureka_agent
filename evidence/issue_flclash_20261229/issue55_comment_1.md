:::zh
## 整件事，用一句话说清

一句话：**界面替内核下了一个它没资格下的判决。**

那台机器连不上 GitHub，一个下载命令跑得很久；界面自己数了 15 秒没等到消息，又问了一句「内核你还在忙吗」，得到「没在忙」，就当场合上了这一轮，还在界面上写下「内核已收口」。可内核一直在跑，几秒后把结果交了出来。

这里有两个角色：**界面**（你看到的那个窗口，只负责把状态照实显示出来）和**内核**（真正在调用模型、执行工具的那一层，它说结束才算结束）。这次出事不是因为哪条判断写错了——每一处单独看都说得过去——而是「谁有资格宣布结束」被放错了地方。

![issue55 全貌：界面替内核下了判断](https://raw.githubusercontent.com/jopsammy/eureka_agent/main/docs/figures/issue55_projection_verdict_case.png?v=2)

图注：图里画的就是这条链——界面的本地计时器 + 一次「不在忙」的回答，最后被写成了一句「这一轮结束了」。图里出现的词，后面各节都会解释。

:::en
## The whole thing in one line

In one line: **the UI window passed a verdict on the kernel that it had no right to pass.**

The machine could not reach GitHub, so a download command ran long. The UI counted 15 seconds with no incoming message, asked the kernel "still busy?", got "not busy", and closed the turn on the spot — writing "the kernel has closed the turn" into the window. The kernel was still running and handed the result back seconds later.

Two roles: the **UI** (the window you see; it only shows state) and the **kernel** (the layer that calls the model and runs tools; a turn ends only when it says so). No predicate was wrong — every piece holds up alone — but "who may declare a turn finished" sat in the wrong place.

_(the figure above draws that chain: a local timer plus one "not busy" answer, written out as "this turn is over". Terms in the figure are explained as you read on.)_

:::zh
## 发生了什么（三步）

1. 机器连不上 GitHub，下载命令就一直卡着；卡着的时候，负责往外发消息的那一层没有新消息可发。
2. 界面那套「防一直转圈」的等待等满了 15 秒，就去问内核「还在忙吗」，得到一个类似「不在忙」的答复——**连「查不到这段对话」也算成「不在忙」**。
3. 界面据此宣布这一轮被打断，并写下「内核已收口」。内核其实一直在跑，几秒后还交了结果。

补一句：那一拍核对到底问到了什么，事后打包出来的现场记录里没有存，还不能确定。

:::en
## What happened (three steps)

1. The machine could not reach GitHub, so the download command just sat there; while it sat, the layer that sends messages outward had nothing new to send.
2. The UI's anti-spinner wait ran out at 15 seconds; it asked the kernel "still busy?" and got a "not busy"-like answer — **a conversation it could not even find counted as "not busy"**.
3. On that basis the UI declared the turn interrupted and wrote "the kernel has closed the turn" — while the kernel was still running and returned a result seconds later.

Also: what that check actually got answered is not stored in the field bundle, so it cannot be determined yet.

:::zh
## 真正的问题：裁判权放错了地方（局部都对 → 全局错）

**谁在当裁判。** 决定「这一轮是不是结束了、是不是被打断了」的，本该是说话算数的那一层：内核自己的结论、上面盯着它有没有卡住的那套看门狗、或者治理层的正式裁决。这次下判决的却是界面——一个本地计时器、一次本地询问、一行写死的文案。

**判决主体在叙述里被隐去。** 报错文案写的是「内核已收口」，读起来像内核自己在宣布，实际是界面替它宣布的。正因如此，这条判决怎么读都「像对的」：每一句都有依据，只是依据不在它手上。

**三个局部都对。** 兜底的本意对——界面死等一个永远不会来的答复，用户会对着转圈干等好几分钟；参照也对——别家桌面端用的也是「本地计时 + 定期核对」这套形状；判据自洽、也验证过——条件是机器能判的，阈值是量出来的，故意造故障能检出，正常回合几乎不误报。

**叠加之后，语义漂了。** 三处「看起来差不多」的替换：

- **核对真相 → 代替真相下结论**：原本是「去问一下现在什么状态」，变成了「问不到就当它没问题」。
- **「没看到它在忙」→「已经结束了」**：查不到一段对话、读到一份过期的记录，都只说明「不知道」，不说明「已经结束」；可这条判据里，「不知道」和「已经结束」走同一个出口。
- **裁判权从说话算数的那一层滑到界面**：界面不再只是显示状态，它自己写了结局（把消息标成失败、插一条错误、存进本地数据库），一步跨过了不该跨的那条线。

**这就是「局部全对 ≠ 全局对」。** 三个局部结论都站得住，合起来却改了系统的意思：「这一轮到底结束没有」从「只有内核那边能定的事」变成「界面的一个技术指标」。

**第二层根因：为什么一触发就一定是报错。** 触发之后，代码本来会先试着把这一轮接着跑完（续跑），而续跑要看「这一轮已完成」的证据。默认内核的记录里根本没有这份证据——不写完成时间，也不写「这一步做完了」的标记——于是续跑永远失败，只能落到这条报错上。也就是说，默认内核下这个判决只要触发一次，就一定是一条用户看得见的错误，没有静默恢复这回事。

:::en
## The real problem: the right to judge was misplaced (every local piece right → globally wrong)

**Who is judging.** Whether a turn ended, was interrupted or is stuck should belong to the layer that speaks with authority: the kernel's own conclusion, the watchdog above it, or a formal governance ruling. Here the judge was the UI — a local timer, a local query, one hard-coded sentence.

**The judge is hidden in the telling.** The message says "the kernel has closed the turn", as if the kernel said it; the UI said it on its behalf. So it reads as right however you take it: every sentence has a basis — just not one of its own.

**Three local pieces, each right.** The motive — a UI waiting forever for an answer that never comes leaves the user at a spinner for minutes. The reference — other desktop clients use the same "local timer + periodic check" shape. The criteria — machine-checkable, measured threshold, injected faults caught, normal turns almost never tripped.

**Stacked together, the meaning drifts** — three "looks about the same" swaps:

- **checking the truth → speaking for the truth**: "let me ask what state it is in" became "no answer means no problem".
- **"we do not see it busy" → "it has finished"**: not found, stale record, only mean "unknown", not "finished" — yet here both exit through one door.
- **the right to judge slid from the authority layer to the UI**: the UI no longer just displays state; it writes the ending itself (marks the message failed, inserts an error, stores it locally).

**Every piece right, the whole wrong.** Each conclusion stands, yet together they change what the system means: "has this turn really ended" stops being the kernel side's call and becomes a UI metric.

**Second-layer root cause: why any trigger becomes an error.** After firing, the code first tries to carry the turn on (resume), and resuming needs evidence that the turn completed. The default kernel's record holds none — no completion time, no "this step finished" marker — so resuming always fails and lands here. Under the default kernel, one firing necessarily surfaces as a visible error; there is no silent recovery.

:::zh
## 设计沿革（为什么一直没被发现）

兜底的初衷是正当的：网络抖一下、通道掉一次，界面就会永远转圈，实测能转到四分多钟。后来判据从「正面证据」（确认对方已经空闲）悄悄换成了「没看到它在忙」，再后来又添了一条「查不到这段对话，也算已经收口」。之后两次补丁修的都是误报那一面——一次补上丢失消息的补送，一次给判据加「先确认不在忙」「连续两拍才算」的前置——没有人回头问一句「谁有资格判它结束」。而开发机挂着 VPN、GitHub 秒回，根本造不出 20 秒以上的合法沉默，所以这条链长期全绿。

:::en
## Design history (why it stayed hidden)

The motive was legitimate: a dropped channel leaves the UI spinning forever — measured at over four minutes. The criterion then quietly moved from positive evidence ("the other side is confirmed idle") to "we do not see it busy", and later a clause was added: "a conversation we cannot find also counts as closed". Both patches after that fixed only the false-alarm side — one restored the delivery of lost messages, one added "confirm not busy first" and "two ticks in a row" preconditions — and nobody asked "who may declare it dead". And with a VPN and instant GitHub replies on the dev machine, a legitimate 20+ second silence cannot be produced, so the chain stayed green for months.

:::zh
## 长程实践里这是什么

在长程实践里这是**失效 III**：原文说「每一步在局部看都合理，但累积数步之后，系统已经偏离了原始目标」——一件要越出局部才能定的事，被当成局部指标就能定的优化问题。

共享根因是**预闭合**：在信息还没到齐的那个检查点上，用手上已有的材料把下一步强行定掉。「这一轮结束没有」本该由工具返回、内核空闲或权威裁决确定，这次被界面在 15 秒沉默处提前定掉了。

四种「信息此刻拿不到」的来源，这次同时在场：

- **认知缺口**：没开 VPN，下载成不成、要多久，只有跑完才知道；界面在 15 秒处替它定了。
- **媒介强制**：消息流只向前、不重放，终态那一条可能就丢在那段死窗里；而事后打包的现场记录里连那几拍核对的记录都没留。
- **决策分叉**：「该不该判它结束、由谁来判」本来是件没定的事（判，就写下结局；不判，就继续等、报「还不知道」，或交给治理层），界面用本地计时器把它压成了一个技术指标。
- **外部漂移**：目标机的网络状态是后来才出现的真值；开发机有 VPN，这份真值从来没进过开发期的视野。

还有一处**治理盲区**：这类判决从来不经过那套防呆与自愈机制，也不在任何登记里——它只以一个本地定时器、一次本地询问和一行文案的形态，活在界面这个进程里。所以把那套机制从头扫到尾也扫不到它，只能从它的后果（用户看到的这条报错）里看见它。

:::en
## What this is in long-horizon practice

This is **Failure III**: "every step looks reasonable locally, yet after several steps the system has drifted from its original goal" — a fork that can only be settled outside the local scope is treated as an optimization a local metric can settle.

The shared root cause is **pre-closure**: at a checkpoint where the information has not arrived, whatever is at hand forces the next step closed. "Has this turn ended" belongs to the moment after the tool returns, the kernel goes idle, or the authority rules; here the UI settled it at 15 seconds of silence.

All four sources of "information not yet obtainable" are present:

- **Cognitive gap**: no VPN — whether the download works and how long it takes is known only once it runs; the UI settled it at 15 seconds.
- **Medium constraint**: the message stream only moves forward and never replays, so the terminal message may have died in that dead window; and the field bundle kept none of those check ticks.
- **Decision fork**: "should it be declared dead, and by whom" was never settled (declare → the ending is written; decline → wait longer, report "unknown", or hand to governance); the UI collapsed it into a local metric with a timer.
- **External drift**: the target machine's network is a truth that only appeared later; the dev machine's VPN kept it out of the dev-time picture.

And a **governance blind spot**: this kind of verdict never passes through the anti-hang and self-healing machinery and appears in no registry — it lives only as a local timer, a local query and one sentence inside the UI process. Scanning that machinery end to end never finds it; only its consequence — the error the user sees — shows it.

:::zh
## 修法原则（尚未实施）

- 界面只做投影（把状态照实显示出来）：不写结局，不替内核宣布结论。
- 裁判权还给说话算数的那一层：内核真实结论、盯着卡住的看门狗、治理裁决。
- 长时间没有结论，只报「还不知道」——三值里「当前不可判定」的那一档；不写失败结局、不落库、不写「可重试」。
- 判据只能用看见的证据，不能拿「没看见」当看见：查不到、记录过期、问不到答复，都不等于「已经收口」。
- 补齐「这一轮已完成」的证据，否则任何续跑通道都是白搭。
- 事后打包的现场记录里补上那几拍核对的记录，否则无法回放。

> 以上是原则，尚未实施；实施另立任务。

:::en
## Fix principles (not yet implemented)

- The UI is a projection only (it shows state as it is): it writes no ending and announces no conclusion for the kernel.
- Return the right to judge to the layer that speaks with authority: the kernel's real conclusion, the watchdog that watches for hangs, a governance ruling.
- Long silence with no conclusion reports "unknown" only — the "currently undecidable" slot of the tri-state; no failed ending, nothing stored, no "retryable".
- Criteria may use only evidence that was seen; "not seen" is not evidence: not found, stale record, no answer — none of them means "closed".
- Provide the "this turn completed" evidence, or no resume channel can work.
- Add those check-tick records to the field bundle, or nothing can be replayed.

> The above are principles, not yet implemented; implementation gets its own task.

:::zh
## 材料

- 案例全文：`.eureka/documents/20261230_模块0_表现层越权判死案例.md`
- 总览图：`docs/figures/issue55_projection_verdict_case.png`
- 证据目录：`evidence/issue_flclash_20261229/`

:::en
## Materials

- Full case write-up: `.eureka/documents/20261230_模块0_表现层越权判死案例.md`
- Overview figure: `docs/figures/issue55_projection_verdict_case.png`
- Evidence directory: `evidence/issue_flclash_20261229/`
