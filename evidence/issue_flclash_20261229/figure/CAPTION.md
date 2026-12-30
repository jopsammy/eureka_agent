# 图注 / Caption — Eureka issue #55

## 中文图注

本图是 Eureka issue #55（1.0.0-o 目标机「回合中断误报」）的全貌信息图：左栏给出设计意图——裁定真相的权力在权威层（核 / anya / 主进程看门狗），表现层只是投影、没有法槌；中栏沿时间刻度复原事故链——`16:33:46.144` 起回合 busy、无 VPN 使 GitHub 不可达（真值未生成），`16:34:14.636 → 16:34:38.395` 出现 **23.759s** 的事件流静默（期间 bash `23.8s` 正在跑），渲染层以 **5s** 一拍、**15s** 阈值的超时哨兵与否定式探针判「非 busy」而触发 D_div，界面据此结算出 TurnConvergenceError，而权威真相是核仍 busy、anya 正常（`stale_busy_healed_total=0` / `lease renew_failures_total=0`），于是留下「界面收据」与「权威收据」两张互相打架的收据。右栏解释为什么会这样：三条兜底/参照/判据链**局部都正确**（防 256.9s 永久转圈、参照 opencode A-8/A-9 持续校正回路、15s = 10× p90 1.086s、X1/X2 检出 3/3、正常轮 0/101 误报），叠加后语义漂移为「替代真相裁决」、正面 idle 证据退化为否定式探针（404 也算非 busy）、判死主体从 anya / 权威层逃逸到表现层；共享根因是单次闭合系统在信息尚未封闭的检查点上用已有材料强行闭合（预闭合 pre-closure），即论文《长程实践：超越单次能力的结构下限》所说的**失效 III**：在需要价值裁决的节点，用局部便利替代全局判断。图底四枚芯片标出信息当前不可得的四种来源（认知缺口 / 媒介强制 / 决策分叉 / 外部漂移）与治理盲区（anya 防呆抽象不覆盖表现层判死），并以横幅给出结论：**局部全部正确 ≠ 全局语义正确**；**修法 A：表现层只做投影，判死权归还权威层**。

## English caption

This infographic maps Eureka issue #55 (a 1.0.0-o field case of a spurious "turn interrupted" verdict) end to end. The left column states the design intent: the authority layer (kernel, anya, main-process watchdog) owns the verdict, while the presentation layer is a projection only and holds no gavel. The middle column replays the incident on a time scale — from `16:33:46.144` the turn is busy as GitHub is unreachable without a VPN (the ground truth is never produced); `16:34:14.636 → 16:34:38.395` is **23.759 s** of event-stream silence while a bash call runs `23.8 s`; the renderer's timeout sentinel (**5 s** cadence, **15 s** threshold) plus a negative probe ("not busy") fires D_div, the UI settles a TurnConvergenceError, while the authority truth is that the kernel is still busy and anya is healthy (`stale_busy_healed_total=0`, `lease renew_failures_total=0`) — leaving two conflicting receipts. The right column shows why: three locally correct rationales (a fallback against 256.9 s spins, the opencode A-8/A-9 continuous-correction loop, self-consistent criteria: 15 s = 10× p90 1.086 s, X1/X2 detection 3/3, 0/101 false positives on normal turns) superpose into semantic drift — from checking the truth to replacing it, from positive idle evidence to a negative probe (404 counted as not busy), and the adjudicating subject escaping from anya/authority to presentation. The shared root cause is that a single-shot closure system forces closure on an unclosed checkpoint with whatever materials are at hand (**pre-closure**) — i.e. **Failure III** of the paper *Long-Horizon Practice: Beyond the Structural Floor of Single-Shot Capability*: local convenience substituted for global judgement. Bottom chips name the four sources of information not yet obtainable (cognitive gap, medium constraint, decision fork, external drift) and the governance blind spot (adjudication escapes the anya abstraction), closed by the banner claim: **local correctness everywhere, semantic error globally**; **Fix A: projection only — return the verdict to the authority layer**.

## 关键词 / Keywords

- 长程实践 / long-horizon practice
- 投影层越权 / adjudication escape
- 预闭合 / pre-closure
- 失效 III / Failure III
- 否定式证据 / negative evidence
- 否定式探针 / negative probe
- 回合收敛超时（TurnConvergenceError）/ turn-convergence timeout
- 治理盲区 / governance blind spot
