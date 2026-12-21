# F02-ROUND10-BRIEF · F-02 终止链第十轮（renderer 主线程减负 + 同实例交错配对 A/B）

> **身份**：F02-R10 组 lead｜2026-11-10｜f34 支线｜offset 45（vite 5218 / cdp 9378 / api 23378）。
> **性质**：`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND10.html` 的**文本同叙事版**；HTML 为主入口，数字一致。
> **技术附录**：`F02_DEEP_DIVE_10.md`。上一轮：`F02_ROUND9_BRIEF.md`。
> **环境**：共享核 4096（pid 20004）/ 桥 8770（pid 3084）**只读 attach，未重启**；人类 Cherry 23333 **未触**；dev-45 fresh userData（mirror 回填限 1 页 100 条，复现 R9 的 ~100 会话实例）。
> **未宣称**：f34 完全闭合；＜300ms 达成；任何 `BLOCKED/UNDECIDABLE` 为产品红/绿；A/B 无收益 ≠ 产品无问题。

---

## 〇、30 秒总览

| 指标 | 数值 | 说明 |
|---|---|---|
| 实现项 | **4** | 共享 facts store / 跳过终态重探 / 结构-状态分段 / mirror 事件唤醒 |
| A/B 保留项 | **1/4** | 仅 P4 mirror 唤醒显著（D_total −64.7ms，t=−2.26，wins 6/1） |
| A/B 回滚项 | **3/4** | P1 +121.4ms（t=5.02）；P2 −10.6ms（t=−0.80）；P3 −0.2ms（t≈0） |
| 有效样本（A/B） | **>240**（P2 追加后 42/42） | 同实例/同剧本/交错 |
| 七类矩阵 | **7/7 ≥20，总 153**（21/21/21/24/24/20/22） | 生产默认 = facts off / skip off / stable off / mirror on；multi 本轮可观测（20） |
| R10 single D_total p50 | **363.4 ms** | p95 757.1 / std 160.9；距 300ms **+63.4ms** |
| 帧→renderer | OFF p50 420.6ms → ON 3.9ms（P4 A/B） | mirror 唤醒把帧落进 renderer 空闲窗口 |
| ＜300ms / f34 闭合 | **未宣称** | — |

**一句话**：R10 把「共享 store / 跳过重探 / 结构分段 / mirror 唤醒」四项都落成代码并逐项同实例交错 A/B。**只有 mirror 事件唤醒显著**：它把 stop 确证提前，使终态帧在 renderer 尚未进入 follow-up 忙碌窗口前送达（帧→renderer 420→4ms），D_total 降 64.7ms。共享 store 因 `useSyncExternalStore` 双订阅触发两次同步提交而净变慢 121ms；跳过重探与结构分段分别只有 −10.6ms（不显著）与 −0.2ms（无差）——按纪律回滚，不硬留。

---

## 一、四项 A/B 判决（同实例 / 同剧本 / 交错）

| 项 | n ON/OFF | D_total p50 ON/OFF | Δmean (t) | wins ON/OFF | B_render Δmean | A_main Δmean | 裁决 |
|---|---|---|---|---|---|---|---|
| P1 共享 facts store | 21/21 | 483.8 / 311.3 | **+121.4 (5.02)** | 0/7 | +124.8 | +0.2 | **ROLLBACK** |
| P2 跳过终态重探 | 42/42 | 641.8 / 664.6 | −10.6 (−0.80) | 7/7 | −10.5 | +1.2 | **ROLLBACK** |
| P3 结构/状态分段 | 21/21 | 624.0 / 615.4 | −0.2 (−0.01) | 4/3 | −8.3 | +10.1 | **ROLLBACK** |
| P4 mirror 事件唤醒 | 21/20 | 647.6 / 729.3 | **−64.7 (−2.26)** | **6/1** | −50.1 | −25.3 | **KEEP** |

- **P1 为什么反而慢**：旧路径两个 `setState` 在同一事件里被 React 自动批处理成**一次提交**；`useSyncExternalStore` 的两个订阅者各自触发同步更新，拆成**两次提交**。`store→commit` 确实快 17ms，但 `commit→DOM` 从 ~32ms 涨到 ~238ms。
- **P2 为什么不显著**：第一轮 7 对显示 −27.8ms，追加到 14 对后收缩到 −10.6ms、t=−0.80；方向一致但证据不足，回滚。
- **P3 为什么无差**：single 树只有根 + 1 个目标节点，结构复用收益被常数开销淹没；树规模效应不在 single 上外推。
- **P4 为什么有效**：mirror 收到 idle 事件立即唤醒 confirm（无需等 50ms 拍）；更关键的是终态帧提前发射，避开 renderer 的 follow-up 忙碌窗口——`frame→renderer` p50 420.6→3.9ms（t=−7.34）。

---

## 二、七类矩阵（最终生产默认）

| 场景 | n | D_total p50 | p95 | std | A_main p50 | B_render p50 | 帧→renderer p50 | store→commit p50 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| single | 21 | 363.4 | 757.1 | 160.9 | 119.0 | 231.4 | 4.8 | 170.4 |
| tool-in-flight | 21 | 361.7 | 783.4 | 192.2 | 115.0 | 228.3 | 4.3 | 165.6 |
| chain | 21 | 353.2 | 794.4 | 151.8 | 115.0 | 229.5 | 4.5 | 170.2 |
| parent | 24 | 440.0 | 839.4 | 177.1 | 186.0 | 244.6 | 2.6 | 183.2 |
| deep | 24 | 472.8 | 816.8 | 150.0 | 161.0 | 248.8 | 4.2 | 183.8 |
| multi-session | 20 | 378.6 | 864.1 | 214.4 | 122.5 | 247.8 | — | — |
| long-tail | 22 | 456.6 | 831.5 | 155.1 | 195.5 | 242.9 | 4.0 | 181.9 |

- **multi-session 本轮可观测（20）**：干净实例（mirror 回填限 100）下第二 root 的稳定绑定成立；R9 的 BLOCKED 不是永久不可测。
- single 呈双峰：~15 个 324–418ms，5 个 690–765ms（对应帧→renderer ~440ms 的忙碌窗口碰撞）；p95 757 比 p50 更能代表体验。
- 读结构不读跨环境绝对：共享核已累积 ~6865 会话（未清理），R9 当时 ~100。

---

## 三、B_render 内部结构（最终默认）

| 段（single 代表样本） | ms | 占 B_render |
|---|---:|---:|
| 帧→renderer | 6.4 | 2.8% |
| stream→store_pre | 2.4 | 1.0% |
| store apply | 0.0 | 0.0% |
| store→commit | 175.2 | 76.0% |
| commit→DOM | 46.4 | 20.1% |

- commit 是当前最大段（tier p50 165–184ms）；P4 已把帧→renderer 压到 p50 2.6–4.8ms。
- 帧→renderer 的 p95 仍 360–454ms（窗口碰撞），是双峰尾部的来源。

---

## 四、R6→R10 对比

| 轮 | D_total p50 | A_main | B_render | n | 环境 / 备注 |
|---|---:|---:|---:|---:|---|
| R6 | 535.1 | 132.5 | 389.5 | 22 | O5 binary rebuild |
| R7 | 597.4 | 145.0 | 439.0 | 20 | P1-a/P1-b/P2/F6 |
| R8 | 485.0 | 133.0 | 350.7 | 25 | P1-b OFF；facts ON |
| R9 | 753.4 | 167.0 | 579.9 | 31 | fresh 实例 + 共享核 ~100 会话 + 人类 Cherry |
| R10 | 363.4 | 119.0 | 231.4 | 21 | 最终默认（mirror ON；其余回滚）+ 共享核 ~6865 会话（mirror 回填限 100） |

- 跨环境绝对值不可比；可比的是结构：B_render 仍主导，A_main 有收敛（P4），但单轮不宣称跨 300ms。

---

## 五、为什么仍不能宣称 ＜300ms

- single p50 **363.4ms**，gap **+63.4ms**；p95 **757.1ms**。
- 物理下限（single）：D_abort ~52.7 + A_main ~119.0 + B_render ~231.4；B_render 内 store→commit ~170.4（React 提交）+ commit→DOM ~48.4 + 帧→renderer ~4.8。
- 要跨 300 必须从 **React 提交**或 **A_main** 再省 ~63ms；P1/P3 未做到（P1 +121ms；P3 ≈0）。Worker/Offscreen 卸载是下一候选，本轮 **NOT_DONE**。
- 尾部：5/21 样本 ~700ms（帧撞忙碌窗口）；p95 757 是更诚实的体验指标。
- 不把「R10 363 vs R9 753」当跨环境因果结论；可归因的是 P4 的 −64.7ms 配对 A/B。

---

## 六、证据 / 复算 / 交接三值

- **唯一入口**：`test_reports/_harness/test_entry_adapter.py`（每例 ≤120s）。
- **证据**：`f02deep10/out/ab_*/timeline.json`、`out/r10_matrix_*/timeline.json`、`f02deep10/f40/**`、`dev45_f02deep10_stdout.log`、`stats_round10.json`。
- **复算**：`python test_reports/f34/w3i/f02deep10/analyze_r10.py` → `python test_reports/f34/f02_report/charts_round10/make_round10_report.py`。

| 项 | 三值 |
|---|---|
| P1/P2/P3 实现 | 已闭合（代码 + 单测 + typecheck） |
| P1/P2/P3 净收益 | 无显著收益（回滚，默认 OFF） |
| P4 实现 | 已闭合 |
| P4 净收益 | 显著（KEEP，默认 ON） |
| 七类矩阵 | 7/7 ≥20，总 153（multi 本轮 20 可观测） |
| ＜300ms | 未达（single 363.4，gap +63.4；p95 757.1） |
| f34 完全闭合 | 未宣称 |

---

## 七、三段交接（rules-5）

- **(1) 工程过程**：四锚+note 已读 → G0/lelouch + popper-sword→coding → 4 叶并行实现 → 集成 typecheck/测试 → fresh dev-45（mirror 回填限 100）+ preflight PASS → 四项交错 A/B → 裁决（P4 KEEP；P1/P2/P3 ROLLBACK）→ 最终默认矩阵 → analyze → HTML → 文档/四锚 append → 清理。
- **(2) 交接状态**：见 §六三值。
- **(3) 接续入口**：① 继续攻 renderer 主线程可用性（P4 已证明「让帧落空闲窗口」有效）；可评估 Worker 卸载（本轮 NOT_DONE）；② P3 的树规模效应在 parent/deep/long-tail 单独 A/B；③ multi-session 先解决第二 root 绑定；④ 不宣称 f34 闭合。

---

*F02-ROUND10-BRIEF｜2026-11-10｜共享核 4096 / 桥 8770 只读未重启；23333 未触｜P4 KEEP（−64.7ms，t=−2.26；帧→renderer −378ms）；P1/P2/P3 ROLLBACK｜不宣称 ＜300ms / f34 闭合*
