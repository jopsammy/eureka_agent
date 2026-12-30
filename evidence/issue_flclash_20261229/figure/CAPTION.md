# 图注 / Caption — Eureka issue #55

## 中文图注

本图是 Eureka issue #55（1.0.0-o 目标机「回合中断误报」）的一页式总览：一张图讲清「界面替权威层下了判决」这件事。

**左栏 · 设计意图**：裁定「回合到底结束没有」的权力在权威层；表现层只是投影——镜子没有法槌，没有法槌就不下判决。

**中栏 · 那 15 秒**：网络不通 → 工具 23.8 秒没有回音 → 界面自己的 15 秒防呆被触发（它问「还在忙吗」，只听到「没看到在忙」）→ 界面自己下了判决：「回合中断，内核已收口」。但真实情况是内核一直在跑，于是留下两张互相打架的收据（界面收据「回合已中断」 vs 真实收据「内核一直在跑」）。

**右栏 · 为什么是经典案例**：防呆本意（不让界面永久转圈）、参照成熟实现、判据自洽——三件局部都对的事叠在一起，产生语义漂移：从核对真相变成替真相下判决（「没看到在忙」被读成「已经结束」，缺席 ≠ 收口），裁判权从权威层滑到了界面。这就是失效 III（用局部便利替代全局判断），共享根因是「预闭合」——事实还没到齐，先把结论合上。

**底部**：信息当前不可得的四种来源（认知缺口：真值还没生成；媒介强制：事件流不留痕；决策分叉：谁有权判没定清；外部漂移：目标机网络受限）+ 治理盲区（这类判决不进状态机与看门狗，防呆系统里扫不到它）；横幅两句：**局部全对 ≠ 全局对**；**修法：表现层只做投影，裁判权归还权威层**。

页脚：`Eureka · issue #55 · 1.0.0-o · 2026-12-29`。

## English caption

A one-page overview of Eureka issue #55 (a 1.0.0-o field case of a spurious "turn interrupted" message): **the UI delivered a verdict that belonged to the authority layer.**

**Left · Design intent** — whether a turn is really over is the authority layer's call; the presentation layer is a projection only. A mirror holds no gavel — no gavel, no verdict.

**Middle · The 15 seconds** — no network, the tool stays silent for 23.8 s; the UI's own 15 s timer fires, asks "still busy?" and hears "not seen busy"; the UI then rules on its own: "turn interrupted — the kernel has finished". In truth the kernel was still running, so two receipts now contradict each other (UI receipt: "interrupted" vs true receipt: "still running").

**Right · Why this is canonical** — a good intent (never let the UI spin forever), a pattern borrowed from a mature product, and criteria that agree with themselves: three locally right calls stacked into semantic drift — checking the truth becomes ruling in its place ("not seen busy" read as "it is over": absence ≠ closure), and the verdict slips from the authority layer to the UI. That is Failure III (local convenience standing in for global judgement), and the shared root cause is pre-closure: closing the case before the facts arrive.

**Bottom** — the four sources of information not yet obtainable (cognitive gap: the truth was never produced; medium constraint: the stream leaves no trace; decision fork: who may rule was never settled; external drift: the field machine had no way out) plus the governance blind spot (this verdict never registers with the state machine or watchdog — scan the guard system and it is not there); banner: **local correctness everywhere ≠ global correctness**; **fix: the presentation layer is a projection only — return the verdict to the authority layer**.

Footer: `Eureka · issue #55 · 1.0.0-o · 2026-12-29`.

## 关键词 / Keywords

- 长程实践 / long-horizon practice
- 表现层只是投影 / projection only
- 裁判权在权威层 / verdict belongs to the authority layer
- 预闭合 / pre-closure
- 失效 III / Failure III
- 缺席 ≠ 收口 / absence ≠ closure
- 局部全对 ≠ 全局对 / local correctness ≠ global correctness
- 治理盲区 / governance blind spot
