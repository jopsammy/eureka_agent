# F02-ROUND10 攻坚指导（极简）

> 性质：R1–R9 分析与讨论的浓缩交接，供 R10 快速上手。非代码变更档。
> 数字源：`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND9.html`（完成轮）+ R8/R9 ledger。
> 口径：绝对毫秒**不可跨环境比较**；只读结构。

## 0. 一句话

- **缺口主要在 B_render（renderer 主线程可用性 + React commit），不在 A_main。**
- R10 主攻：**renderer 主线程减负**；stop 确证（A_main）只做"收敛优化"，不作主战场。
- **H6 专用通道、flushSync 已被 R9 A/B 证伪，不要重跑。**

## 1. 链路（一行）

```
点击 → D_abort(核受理 35–42ms)
     → A_main / stop 确证(133–167ms；五步)
     → 终态帧 emit
     → 帧→renderer / H6(~60% of B_render)
     → React commit(~35%)
     → paint(4–6%)
```

- `B_render` ≠ "绘制慢"：是 **renderer 主线程被流式摄入 + React 占住**，终态帧排队；落像素只占 4–6%。
- 串行关键路径：加核/加 GPU 不能缩短；只能"减负 / 重叠 / 提前"。

## 2. A_main = stop 确证五步 = 五招

| 步 | 语义（不能牺牲什么） | 招 | 收益 | 风险 |
|---|---|---|---|---|
| ① 取消后台任务（`cancelBackgroundJobs`，默认递归） | 主店打烊前先叫停外送单 | 目标无子任务时**短路**；扫描并行 | 小 | 低 |
| ② 协作式中断（`Fiber.interrupt` 等待到 yield 点） | 不能抽走切到一半的刀 | abort 信号加速；与①**并行**；**不跳过等待** | 中 | 中（不得破坏收尾） |
| ③ finalizer 一致性回写 DB（`updatePart`/`updateMessage`） | idle 必须在回写**之后**，否则"已停但还有在跑" | **N 写合并单事务**；非关键写移出关键段 | 中 | 中（一致性优先） |
| ④ `status.set(idle)` | 状态翻转点 | 已最轻，**不动** | ≈0 | — |
| ⑤ 事件传输到 cherry（SSE→桥→busy mirror） | 没证据传出去 = 不算确证 | **事件驱动 wake**（替固定 50ms sleep）、push mirror、降 batching | 小（尾巴） | 低 |

> 轮询 50→20ms **不是一招**：只改变"看牌子的频率"，不改变"牌子何时翻"（收费站抬杆慢 ≠ 收费员数钱慢）。

**A_main 账**：约 27% of total；即便压到理论下限（~80–100ms）也只省 ~50–60ms，**单独跨不过 300ms**。

## 3. B_render（真正的缺口）

| 段 | 招 | 预期 | R9 状态 |
|---|---|---|---|
| 帧→renderer（H6） | terminal 专用通道 | 绕开 chunk 队列 | **已证伪**：Δ≈0，ON 均值/方差更差，默认 OFF |
| 帧→renderer（H6） | 把流式解码/派生移出主线程（Worker）、`SharedArrayBuffer`/transferable | 中–大 | 未做 |
| React commit | **共享 facts store（单订阅）** | 去重复订阅/重复 commit | 未做（**首推**） |
| React commit | **跳过已终态节点 subtree 重探** | 减终态后重算/重渲 | 未做（**次推**） |
| React commit | **Canvas 分段渲染（结构/状态分离）** | 拆开 `buildHostClusterTree + layoutClusterTree + ClusterTreeCanvas` 重建 | 未做 |
| paint | GPU/WebGL/OffscreenCanvas | 现在只占 4–6%，**规模上来才做** | 未做 |

## 4. R9 已证伪（R10 不要重复）

- H6 terminal 专用通道：n=9+9 交错 A/B，D_total 均值 −1.8ms（噪声内），帧→renderer 均值 ON **更慢**（+34.6ms）、方差更大 → 默认 OFF，仅保留 opt-in。
- facts hook flushSync：ON 更慢（store→commit **+24.5ms** / total **+57.2ms**）→ 默认翻 OFF。
- P1-b 逐块 flushSync：ON 更慢（total **+37.2ms**）→ 维持 OFF。
- P1-a / P2：继承 R7，无运行时开关，UNDECIDABLE。
- DOM-only fastpath：**假绿**（视觉由 React state 驱动）→ REJECTED。
- 抢先终态（F6）：人类永久否决 → 禁用。

## 5. R10 建议顺序

1. **共享 facts store（单订阅）** — 最小改动、直接削 commit 与主线程占用。
2. **跳过已终态节点 subtree 重探** — 减终态后的额外 IPC/渲染。
3. **Canvas 分段渲染（结构/状态分离）** — 削 commit 里最贵的树重建。
4. **A_main 收敛**：① 后台任务短路 + ⑤ 事件驱动 mirror wake（+ 轮询 50→20 作尾巴）。
5. **（可选）Worker 卸载**：树构建/布局、流式解码派生；transferable 零拷贝。
6. 每项**先做同环境交错配对 A/B**，再进七类矩阵。

## 6. 语义红线（违反即假绿）

- **T-13**：`unknown` ≠ 已停；HTTP 200 只是"受理"，不是"已停"；只有核 busy 集缺席（idle）才算证据。
- **idle 必须在一致性回写之后**。
- **禁止 F6 抢先终态**；**禁止 DOM-only 假绿**。
- 招的边界：**只能让每步更便宜/可重叠，不能删步/抢先/假停**。

## 7. 度量口径（R10 必须遵守）

- 唯一入口：`test_reports/_harness/test_entry_adapter.py`（每案 ≤120s，代码级墙）。
- 干净主机 + **同实例/同剧本交错配对 A/B**（≥20/臂）；A/B 无收益 ≠ 产品无问题。
- 七类各 ≥20、总 ≥150；`multi-session` 若仍无法建立第二 root，按 **BLOCKED** 记，不伪造。
- **读结构不读绝对**：B_render 占比、帧→renderer、commit 分段；跨环境绝对毫秒不作回退证据。
- 不因本轮宣称 <300ms 或 f34 闭合。

## 8. 预期账（诚实）

| 杠杆 | 可省 | 备注 |
|---|---|---|
| A_main 五招合计 | ~50–60ms | 有语义下限，单独不够 |
| B_render：H6 减负 | ~85–125ms（估） | 需 Worker/共享 store 真正让出主线程 |
| B_render：commit 降载 | ~37–62ms（估） | 共享 store / 分段 / 跳过重探 |
| 合计潜力 | **可摸到 ~300ms 附近** | 需两项同时兑现，且干净主机验证 |

> 结论：**停确证值得打（便宜、有界、改善尾延迟），但 185ms 缺口的主战场在 renderer 主线程（H6 + commit）。**
