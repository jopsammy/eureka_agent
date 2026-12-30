:::zh
## 追踪和分析后续：一个经典的黑圣杯事件

> 「黑圣杯」是形容一种处境——**愿望会被兑现，但兑现的方式本身就是扭曲的**。

一句话：**界面替内核下了一个它没资格下的判决。**

那台机器连不上 GitHub，一个下载命令跑得很久；界面自己数了 15 秒没等到消息，又问了一句「内核你还在忙吗」，得到「没在忙」，就当场合上了这一轮，还在界面上写下「内核已收口」。可内核一直在跑，几秒后把结果交了出来。

:::en
## Follow-up: Tracking and Analysis — A Classic Black Grail Incident

> "Black Grail" describes a situation in which **a wish is granted, but the way it is granted is itself twisted**.

In one line: **the UI passed a verdict on the kernel that it had no right to pass.**

The machine could not reach GitHub, so a download command ran long. The UI counted 15 seconds with no incoming message, asked the kernel "still busy?", got "not busy", and closed the turn on the spot — writing "the kernel has closed the turn" into the window. The kernel was still running and handed the result back seconds later.

:::zh
这里有两个角色和一个背景。**界面**（也叫表现层）就是你看到的那个窗口；按设计意图，**界面只是投影**——它只把权威层的真实状态如实显示出来：不写结局、不改状态、不判生死；写下来、显示出来之外的事，都归说话算数的那一层（下面叫它**权威层**：内核自己的结论、盯着系统有没有卡住的守护程序、以及做正式裁断的治理层）。**内核**才是真正在调用模型、执行工具的那一层，**它说结束才算结束**。背景是：这套系统本来就有自己的**防呆与自愈体系**（一套专门防错、防卡死、能自己修回来的机制：有盯着有没有卡住的看门狗，有断了线自己接回去，有把跑偏的一轮拉回来）。

所以「15 秒」不是凭空冒出来的：它是防呆体系里的一小块局部兜底，长在界面这一侧，本意是防界面永远转圈（后面「设计沿革」一节会说它是怎么来的）。但「防呆」的意思是**系统卡住了别让用户干等**，不是**替内核宣布这一轮已经结束**。这套体系里正经有登记的机制，挂在权威层那一侧；这 15 秒这一条，从来没被登记进那套体系里去。

![issue55 全貌：界面替内核下了判断](https://raw.githubusercontent.com/jopsammy/eureka_agent/main/docs/figures/issue55_projection_verdict_case.png?v=2)

图注：界面的本地计时器 + 一次「不在忙」的回答，最后被写成了一句「这一轮结束了」

:::en
Behind this story sit two roles and one piece of background. The **UI** (also called the presentation layer) is the window you see; by design intent **the UI is only a projection** — it just shows the authoritative state as it really is: it writes no ending, changes no state, decides no life or death; everything beyond writing it down and displaying it belongs to the layer that speaks with authority (call it the **authority layer**: the kernel's own conclusion, the watchdog that checks for hangs, and the governance layer that gives formal rulings). The **kernel** is the layer that actually calls the model and runs the tools — **a turn ends only when it says so**. The background: the system already has its own **fool-proofing and self-healing apparatus** — a family of mechanisms that guard against mistakes and hangs and repair themselves: a watchdog that checks for hangs, automatic reconnection when a channel drops, ways to pull a derailed turn back.

So the "15 seconds" did not come out of nowhere: it is one small local piece of fallback inside that apparatus, living on the UI side, meant to keep the window from spinning forever (the "Design history" section below tells where it came from). But "fool-proofing" means **do not leave the user staring while the system hangs** — it does not mean **declaring the turn over on the kernel's behalf**. The registered mechanisms of that apparatus sit on the authority-layer side; this 15-second piece was never registered in that apparatus.

_Caption: the UI's local timer plus one "not busy" answer, written out as "this turn is over"._

:::zh
## 发生了什么（三步）

1. 机器连不上 GitHub，下载命令就一直卡着；卡着的时候，负责往外发消息的那一层没有新消息可发。
2. 界面那套「防一直转圈」的等待等满了 15 秒，就去问内核「还在忙吗」，得到一个类似「不在忙」的答复——**连「查不到这段对话」也算成了「不在忙」**。
3. 界面据此宣布这一轮被打断，并写下「内核已收口」。内核其实一直在跑，几秒后还交了结果。

补一句：那一拍核对到底问到了什么，事后打包出来的现场记录里没有存，还不能确定。

:::en
## What happened (three steps)

1. The machine could not reach GitHub, so the download command just sat there; while it sat, the layer that sends messages outward had nothing new to send.
2. The UI's anti-spinner wait ran out at 15 seconds; it asked the kernel "still busy?" and got a "not busy"-like answer — **a conversation it could not even find counted as "not busy"**.
3. On that basis the UI declared the turn interrupted and wrote "the kernel has closed the turn" — while the kernel was still running and returned a result seconds later.

Also: what that check actually got answered is not stored in the field bundle, so it cannot be determined yet.

:::zh
## 真正的问题：宣布「这一轮结束了」的资格，放错了地方（每一处单看都对，合起来却错）

**本该由谁说了算。** 「这一轮到底结束没有、是不是被打断了」——这是关于整件事的结论，本该由说话算数的那一层来定：内核自己的结论、上面盯着它有没有卡住的那套看门狗，或者治理层的正式裁决。这次下判决的却是界面：一个本地计时器、一次本地询问、一行写死的文案。

**从头到尾，没有一处写下「谁有资格宣布这一轮结束」。** 这不是某一句写错了，而是整条链上从来没人写过这一句：最初写这条兜底时没有，后来打两次补丁时没有，留下来能查到的讨论和测试说明里也没有。于是每个读到它的人，都可以顺理成章地把它放回自己熟悉的那个框里——读的人可以把它当作界面自己的防卡死兜底（这本身完全没问题，界面上有个兜底不奇怪）；也很自然会把它当成「那套防呆体系里的某个机制」（它看起来就是在防呆）。写它的人也一直先入为主地以为，这是挂在某个更权威的层级上的东西。更麻烦的是一处时间差：**那套独立出来的防呆体系（作为一个整体被命名、被单独看待），是在这层兜底写好之后才成形的**——先有这条兜底，后才有「防呆体系」这个整体名分。这是本次漂移逃逸的重要诱因；所以后来把防呆体系从头扫一遍也扫不到它：它从没被登记为防呆体系的一员，也从不以「判决」的样子出现。

**文案写的是「内核已收口」。** 读起来像是内核自己宣布的；实际是界面替它写的。

**「三个局部都对」到底指什么。** 它说的是两层三处。其一，**工程过程**里的三处局部都对：兜底的初衷对——界面死等一个永远不会来的答复，用户会对着转圈干等好几分钟；参照的范本对——别家成熟的桌面客户端用的也是「本地计时 + 定期核对」这个形状；做法也对——先把时间阈值量出来，再写判断条件，再用故意造的故障验证。其二，**产物的每个局部单看也都对**：每一条文案、每一个条件、每一个阈值、每一次测试，逐条拿出来审都挑不出错——条件是机器能判的，阈值是实测出来的，故意造的故障能检出，正常回合几乎不误报。可这两层说的都只是「局部」：把过程里的每一步和产物里的每一处拼在一起，合起来做出来的那个东西，意思是错的。

**叠加之后，语义漂了。** 三处「看起来差不多」的替换：

- **去问一下真相 → 代替真相下结论**：原本是「去问一下现在什么状态」，变成了「问不到就当它没问题」。
- **「没看到它在忙」→「已经结束了」**：查不到一段对话、读到一份过期的记录，都只说明「不知道」，不说明「已经结束」；可这条判据里，「不知道」和「已经结束」走同一个出口。
- **裁判权从说话算数的那一层滑到界面**：界面不再只是投影（显示状态）；它自己写了结局——把消息标成失败、插一条错误、存进本地数据库——一步跨过了不该跨的那条线。

**这就是「局部全对 ≠ 全局对」。** 过程里每一步、产物里每一处都站得住，合起来却改了系统的意思：「这一轮到底结束没有」从「只有内核那边能定的事」变成了「界面的一个技术指标」。

**另一层原因：为什么一触发就一定是报错。** 触发之后，代码本来会先试着把这一轮接着跑完（续跑），而续跑要看「这一轮已完成」的证据。现在默认使用的那套内核，记录里根本没有这份证据——不写完成时间，也不写「这一步做完了」的标记——于是续跑永远失败，只能落到这条报错上。也就是说，在默认内核下这个判决只要触发一次，就一定是一条用户看得见的错误，没有静默恢复这回事。

:::en
## The real problem: the right to declare "this turn is over" was placed in the wrong hands (each local piece right, the whole wrong)

**Who should have had the last word.** Whether a turn has ended, was interrupted or is stuck is a conclusion about the whole matter; it should have been settled by the layer that speaks with authority: the kernel's own conclusion, the watchdog above it that watches for hangs, or a formal ruling from the governance layer. This time the verdict was issued by the UI: a local timer, a local query, one hard-coded sentence.

**Nowhere along the way did anyone write down "who has the right to declare a turn over."** This is not one sentence that was written wrong; it is a sentence nobody ever wrote anywhere along the chain: not when the fallback was first written, not in either of the two patches later, not in any surviving discussion or test note. So every reader could naturally file it under the frame they already know — a reader could take it for the UI's own anti-hang fallback (which in itself is perfectly fine: a fallback in the UI is no surprise), and just as naturally take it for "some mechanism inside the fool-proofing apparatus" (it looks exactly like fool-proofing). Whoever wrote it also assumed all along that it hung on some more authoritative layer. And there is a timing gap that makes this worse: **the fool-proofing apparatus as a named whole took shape only after this fallback had been written** — first came the fallback, and only later came "the fool-proofing apparatus" as a whole with a name. This is an important cause of this drift-escape; so even a later end-to-end scan of that apparatus cannot find it: it was never registered as a member, and it never appears in the shape of a "verdict".

**The message says "the kernel has closed the turn."** It reads as if the kernel announced it; in fact the UI wrote it on the kernel's behalf.

**What "the three local pieces are right" really means.** It covers two layers, three pieces. First, **three local pieces of the engineering process** were right: the motive — a UI waiting forever for an answer that never comes leaves the user at a spinner for minutes; the reference — other mature desktop clients use the same "local timer + periodic check" shape; and the method — measure the time threshold first, write the judgement condition next, then verify with deliberately injected faults. Second, **every local piece of the artifact is right when looked at on its own**: each sentence of the message, each condition, each threshold, each test passes any single inspection — the conditions are machine-checkable, the thresholds are measured, the injected faults are caught, and normal turns almost never tripped it. Yet both layers are about *local* pieces: put every step of the process and every piece of the artifact together, and the thing they make means something wrong.

**Stacked together, the meaning drifts** — three "looks about the same" swaps:

- **checking the truth → speaking for the truth**: "let me ask what state it is in" became "no answer means no problem".
- **"we do not see it busy" → "it has finished"**: a conversation that cannot be found, a record that is stale — both only mean "unknown", not "finished"; yet in this criterion both "unknown" and "finished" exit through the same door.
- **the right to judge slid from the authoritative layer to the UI**: the UI no longer just projects (displays the state); it wrote the ending itself — marked the message failed, inserted an error, stored it in the local database — one step across a line it should never have crossed.

**This is "every local piece right ≠ the whole right".** Every step of the process and every piece of the artifact stands; put together, they change what the system means: "has this turn really ended" stops being something only the kernel can settle and becomes a UI metric.

**Another layer of cause: why any firing necessarily surfaces as an error.** After firing, the code first tries to carry the turn on (resume), and resuming looks for evidence that "the turn is completed". The kernel used by default holds no such evidence in its record — no completion time, no "this step finished" marker — so resuming always fails and everything lands on this error message. Under the default kernel, one firing of this verdict necessarily shows up as an error the user can see; there is no silent recovery.

:::zh
## 设计沿革（为什么一直没被发现）

这条兜底不是一天写成的，而是一环扣一环推进到今天。每一步在当时看都合理——这才解释了它为什么一直没被发现：

1. **最初动机是对的**：如果通往内核的消息通道断一下，界面就可能永远转圈——实测有卡到四分多钟的。用户对着一个永远转的圈，什么也做不了。所以要给一个「实在等不到消息就别再等」的兜底。
2. **参照的范本看着稳妥**：另一个成熟的桌面客户端就是这么做的——「本地计时 + 定期去问一下对方还在不在忙」。有先例可照，看起来不会错。
3. **最初的判据是谨慎的**：最早的设计稿要的是**正面证据**——不只是「没看到它在忙」，而是要**确认它已经空闲**（拿得到它空闲的凭据）才算收口；拿不到凭据就不判。
4. **实现是最省事的那条路**：落成界面里的一个本地计时器，每隔几秒去问一句「还在忙吗」。都在本地，不用动内核。
5. **第一次口径漂移**：判据不知不觉从「确认对方空闲」变成了「没看到它在忙」。两个说法听起来差不多，其实不一样：前者要求证据在场，后者只要「没看到忙」就成立；「没查到」「查不到」也一并算进了「没看到」。
6. **第二次口径漂移**：后来又添了一条——「连这段对话都查不到」也算成「已经收口」。当时想来也合理：查不到它，就说明它不在了。
7. **两次补丁，修的都是「误报」这一面**：用户试用时发现正常回合也会被误判，于是修了两次——一次给补出来的消息流补上收尾与对账（补出来的流到点自己收尾、重新去跟内核的真实状态对一次账、迟到的终态回来要把错误块清掉）；一次给判据加「先确认它不在忙」的前置，并把「需要重连」的标记改成连续两次核对不上才立起来。两次都修得对，而且每修一次，判据都更保守、看起来更严谨；但没有一次回头问那句最根本的话——「谁有资格宣布这一轮结束」。
8. **开发机里没有那种沉默**：要验证「合法的长时间沉默」会不会被误伤，就得让内核真的安静十几二十秒。但开发机有 VPN、网络畅通，开发期没出现过长时间的合法沉默，测试因此一直是绿的（这本身也没错：测的是当时造得出来的所有情形）。
9. **直到内测机把它暴露**：内测机没有 VPN，下载卡住，内核安安静静地干活 23.7 秒。这个沉默超过了 15 秒的门槛（超出约 8.7 秒），于是触发、报错，整条链第一次被看见。

:::en
## Design history (why it stayed hidden)

This fallback was not written in a day; it grew ring by ring, and every ring looked reasonable at the time — which is exactly why it was never caught:

1. **The original motive was right.** If the message channel to the kernel drops for a moment, the UI may spin forever — measured at over four minutes. A user facing a spinning wheel forever can do nothing. So there should be a fallback for "if no message ever arrives, stop waiting".
2. **The reference was safe to follow.** Another mature desktop client does exactly this — "a local timer + a periodic check on whether the other side is still busy". With a precedent in hand, it looked like a choice that could not go wrong.
3. **The first criterion was careful.** The earliest design draft asked for **positive evidence** — not merely "we do not see it busy" but **confirmation that it is idle** (holding proof of idleness); without proof, no verdict was issued.
4. **The implementation took the easiest path.** It became a local timer inside the UI, asking "still busy?" every few seconds. Everything stays local; the kernel needs no change.
5. **The first drift.** The criterion quietly moved from "confirming the other side is idle" to "not seeing it busy". The two sound alike but are not: the former requires evidence to be present, the latter holds as soon as busy is not seen — and "not found", "cannot be found" also fell under "not seen".
6. **The second drift.** Later a clause was added: "even a conversation we cannot find counts as closed". The thinking at the time — if we cannot find it, it must be gone — sounded reasonable too.
7. **Two patches, both on the false-alarm side.** When trials showed normal turns being misjudged, two fixes were made — one gave the replayed message stream its own ending and a reconciliation against the kernel's real state, and made sure a late terminal frame clears the error block; one added a "confirm it is not busy first" precondition to the criterion and made the reconnect mark latch only after two consecutive failed checks. Both fixes were right, and each one made the criterion more conservative and more rigorous in appearance; but neither went back to the one fundamental question — "who has the right to declare this turn over".
8. **The dev machine never has that silence.** To check whether a "legitimate long silence" would be hurt, the kernel has to stay genuinely quiet for ten or twenty seconds. But the dev machine has a VPN and an open network; no long legitimate silence ever occurred during development, and the tests stayed green (which in itself was not wrong: they tested every case that could be produced there).
9. **Then the pilot machine exposed it.** The pilot machine has no VPN, the download got stuck, and the kernel worked quietly for 23.7 seconds. That silence crossed the 15-second threshold (by about 8.7 seconds), so it fired, an error appeared, and the whole chain was seen for the first time.

:::zh
## 长程实践里这是什么

这个案例正好落在长程实践研究（Zeng 2026a：[Long-Horizon Practice](https://doi.org/10.5281/zenodo.20470866)）讲的**失效 III** 上：**在需要价值裁决的节点，用局部便利替代全局判断**——原本说的是：需要有人做价值取舍的地方，被当成了用眼前局部方便就能打发的判断。论文里说，每一步在局部看都合理，但累积几步之后，系统已经偏离了原来的目标；一个本来要在局部之外才能定下来的分叉，被当成了执行层面用技术指标就能解决的优化问题。这里做决策的不是某个模型，而是一整条工程设计链——但长出来的形状一模一样。

共同的根子是**预闭合**：在信息还没到齐的那个节点上，用手上已有的材料把下一步强行定掉。「这一轮结束没有」本该等到工具返回、内核空闲，或者权威层裁定之后才定；这次被界面在 15 秒沉默处提前定掉了。

四种「信息此刻拿不到」的来源，这次同时在场：

- **认知缺口**：机器上没有 VPN，下载成不成、要多久，只有跑完才知道——真值在跑完之前根本不存在，界面在 15 秒处替它定了。而且这份缺口**只有拿到不同性能、不同网络环境的内测机、在生产任务里真跑，才补得上**：没有这样的机器、没有真的跑起来，这个问题就暴露不出来——在开发机的环境里，它连「是个问题」都还看不出来。
- **媒介强制**（这一层有两个面）：
  - 一是**消息流只进不退、不能重放**：表态的那一条可能就丢在那段死窗里，事后打包的现场记录里连那几拍核对的记录都没留——真值也许有，但见证进不了事后的信息集。
  - 二是**工程体量本身就构成强制**：这样的工程非常庞大——连第三方依赖一起算，全仓约五百四十万行（其中大部分是随仓的第三方依赖，不是自研）。不可能要求一个合理的 Agent 系统、一个大模型（LLM 基座）、或者一位优秀的工程师，在动其中一个局部之前把整个工程从头读完——这在物理上不可能，也不合理。而「这一轮结束由谁宣判」这条线，恰恰横切过整座工程：它不写在任何一个局部里，要看见它，得把散在各处的归属约定拼起来。这种「横切归属」在局部视角里天然不可见，这本身就是一种媒介强制。
- **决策分叉**：这不是一次点选，而是一条足够长的认知推进链上的一连串小分叉——要不要设超时？按什么依据判？去问什么？问不到算什么？补丁该修哪一侧？每到一个分叉，就近选一个局部最优（更保守、更安全、更不出错的那个）；设计之初不可能事无巨细，把后面所有分叉都预判到。
- **外部漂移**：目标机的网络环境是后来才出现的真值；开发机有 VPN，这份真值从来没进过开发期的视野。

还有一处**治理盲区**：这类判决从来不经过防呆与自愈体系，也不在它的任何登记里——它只以一个本地定时器、一次本地询问和一行文案的样子，活在界面这个进程里。所以把整套防呆体系与自愈体系从头扫到尾也扫不到它，因为核心的设计漂移早就发生了非常隐晦的逃逸，只能从它的后果（用户看到的那条报错）里看见它。

:::en
## What this is in long-horizon practice

This case sits squarely on **Failure III** in the long-horizon-practice study (Zeng 2026a: [Long-Horizon Practice](https://doi.org/10.5281/zenodo.20470866)): **substituting local convenience for global judgement at a node that requires value adjudication** — a place where someone has to weigh values gets treated as if local convenience were a global judgement. The paper says that every step looks reasonable locally, yet after several steps the system has drifted from its original goal — a fork that could only be settled outside the local scope gets treated as an optimization problem an execution-level metric can solve. Here the decider was not a model but a whole engineering design chain — and the shape it grew into is exactly the same.

The shared root is **pre-closure**: at the node where the information has not arrived, whatever is at hand forces the next step closed. "Has this turn ended" should have been settled after the tool returns, after the kernel goes idle, or after the authoritative layer rules; this time the UI settled it at 15 seconds of silence.

All four sources of "information not obtainable right now" are present at once:

- **Cognitive gap**: no VPN — whether the download works and how long it takes is known only once it has run; the truth does not even exist before then, and the UI fixed it at 15 seconds. And this gap **can be filled only by pilot machines with different performance and different network environments, actually running on production tasks**: without such machines, without really running it, the problem cannot be exposed — on a dev machine it does not even look like a problem yet.
- **Medium constraint** (this layer has two faces):
  - One is that **the message stream only moves forward and cannot be replayed**: the terminal message may have died in that dead window, and the field bundle kept none of those check ticks — the truth may exist, but the witness cannot enter the later information set.
  - The other is that **the sheer size of the engineering is itself a constraint**: a project like this is enormous — about 5.4 million lines in the whole repository including third-party dependencies (most of which are vendored, not self-authored). No reasonable Agent system, no large language model, and no excellent engineer can be expected to read the whole project through before touching one local piece — that is physically impossible and unreasonable. And the line "who adjudicates whether this turn has ended" cuts right across the whole project: it is not written in any one local piece, and to see it you would have to assemble ownership conventions scattered all over. Such cross-cutting ownership is naturally invisible from a local view — and that invisibility is itself a medium constraint.
- **Decision fork**: this is not one choice but a long chain of cognition carrying a string of small forks — should there be a timeout at all? On what basis? What to ask? What if no answer? Which side should the patch fix? At each fork the nearest local optimum was chosen (the more conservative, safer, less error-prone one); at design time it is impossible to foresee every fork down the chain in detail.
- **External drift**: the target machine's network environment is a truth that only appeared later; the dev machine has a VPN, so this truth never entered the dev-time picture.

And there is a **governance blind spot**: this kind of verdict never passes through the fool-proofing and self-healing apparatus and appears in none of its registries — it lives only as a local timer, a local query and one line of text inside the UI process. So an end-to-end scan of the whole fool-proofing and self-healing apparatus never finds it, because the core design drift had long since escaped in a very subtle way; it can only be seen through its consequence — the error the user sees.

:::zh
## 修法原则（尚未实施）

- 界面（表现层）只做投影（把权威状态照实显示出来）：不写结局，不改状态，不判生死，不替内核宣布结论。
- 裁判权还给说话算数的那一层：内核真实结论、盯着卡住的看门狗、治理裁决。
- 长时间没有结论，只报「还不知道」——三种状态（已闭合 / 未闭合 / 当前不可判定）里「当前不可判定」的那一档；不写失败结局、不写进本地记录、不写「可重试」。
- 判据只能用看见的证据，不能拿「没看见」当看见：查不到、记录过期、问不到答复，都不等于「已经收口」。
- 补齐「这一轮已完成」的证据，否则任何续跑通道都是白搭。
- 事后打包的现场记录里补上那几次核对的记录，否则没法事后还原。

> 以上是原则，尚未实施；实施另立任务。

:::en
## Fix principles (not yet implemented)

- The UI (the projection layer) is a projection only (it shows the authoritative state as it is): it writes no ending, changes no state, decides no life or death, and announces no conclusion for the kernel.
- Return the right to judge to the layer that speaks with authority: the kernel's real conclusion, the watchdog that watches for hangs, a governance ruling.
- Long silence with no conclusion reports "unknown" only — the "currently undecidable" slot of the three states (closed / open / currently undecidable); no failed ending, nothing written to the local store, no "retryable".
- Criteria may use only evidence that was seen; "not seen" is not evidence: not found, stale record, no answer — none of them means "closed".
- Provide the "this turn completed" evidence, or no resume channel can work.
- Add those check records to the field bundle, or nothing can be reconstructed afterwards.

> The above are principles, not yet implemented; implementation gets its own task.

:::zh
## 参考资料

- Zeng, Sammy. 2026a. "Long-Horizon Practice: Structural Lower Bounds Beyond Single-Step Capability." Zenodo, May 31, 2026. https://doi.org/10.5281/zenodo.20470866.
- Zeng, Sammy. 2026b. "From the Black Grail to the Command Spell System: The Discrete Nature of Long-Horizon Practice and the Boundaries of Agent Governance." Zenodo, July 24, 2026. https://doi.org/10.5281/zenodo.21532460.

## 材料

- 案例全文：`.eureka/documents/20261230_模块0_表现层越权判死案例.md`
- 总览图：`docs/figures/issue55_projection_verdict_case.png`
- 证据目录：`evidence/issue_flclash_20261229/`

:::en
## References

- Zeng, Sammy. 2026a. "Long-Horizon Practice: Structural Lower Bounds Beyond Single-Step Capability." Zenodo, May 31, 2026. https://doi.org/10.5281/zenodo.20470866.
- Zeng, Sammy. 2026b. "From the Black Grail to the Command Spell System: The Discrete Nature of Long-Horizon Practice and the Boundaries of Agent Governance." Zenodo, July 24, 2026. https://doi.org/10.5281/zenodo.21532460.

## Materials

- Full case write-up: `.eureka/documents/20261230_模块0_表现层越权判死案例.md`
- Overview figure: `docs/figures/issue55_projection_verdict_case.png`
- Evidence directory: `evidence/issue_flclash_20261229/`
