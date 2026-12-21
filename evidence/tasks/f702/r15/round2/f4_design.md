# F4 方案设计（人类提出的替代方案）——可行性判定 + 与 F1 对比 + 红先证计划

> 任务②。**本轮不实现 F4**（等人类裁），只出设计与判定。
> F4 提案（人类）：「收到一次**终止语义**时，不管是否在拍，均**强制 fresh 一次**；结果**回注等待循环（跳过首拍）**」。

## 一、动机（数据支撑，来自本轮 E14 分解 `ablation/e14_decomp.json`，n=21）

- `post_idle` = `first_poll_rtt + inter_poll_wait(50ms 拍 + starvation) + second_poll_rtt + emit_delay`。
- 实测：`post_idle` p50 **65.0** / p95 **196.0**；`inter_poll_wait−50`（starvation）p50 14.5 / **p95 146.9** / max 183；`fresh_rtt`（两拍 RTT 和）p50 8 / p95 37。
- 尾部（≥100ms：c03/c07/c16/c18）**81.3% 的超出 56ms floor 来自 starvation**（50ms 拍被拉到 ~195–233ms），fresh RTT 仅 18.7%。
- **关键机理**：现首拍是 mirror 回显 busy（`rtt1≈0–1ms`，**零 fresh**）⇒ 必须等下一个（被饿死的）50ms 拍再 fresh 才可能结算。若首拍即得 fresh idle，则可**在饿死的那拍之前直接结算**，绕开 starvation 尾。这正是 F1/F4 的真实收益来源，也是对“56ms floor 为何实测 196ms”的工程应对。

## 二、触发源（三选项）

| 触发 | 可靠性 | 滞后 | 评价 |
|---|---|---|---|
| (i) **user stop 请求**（主进程 `stopGovernanceChild` 自发起，进 `coordinator.stop` 之前） | **最高**（停止是本地事件、与用户动作同刻） | ~0 | **推荐主触发**：在已知“正在停止”的点强制 fresh，最贴近语义 |
| (ii) canonical `session.terminal`（R15 W1 正在建） | 高（终态事实） | 取决于投递（durable 即时 / live 可能滞后） | 作辅触发；须去重（同 terminal id/runId 不重复） |
| (iii) `session.idle` | 低 | **0.04–7.2s**（实证） | **仅次级**（只当唤醒，不作触发主依据） |

## 三、机制（建议实现形态，本轮不落地）

1. 在 `stopGovernanceChild` 进入 `coordinator.stop` **之前**：`const seeded = await readKernelBusyFreshBounded(sid)`（复用 E11 有界 fresh：`?fresh=1`、bypass 120ms/500ms、窗口 500ms、单在途）。
2. 把 `seeded` 回注循环首拍：若 `seeded===false`（明确 idle）⇒ **跳过等待循环直接结算**（等价“首拍即闲”）；若 `seeded===true`（busy）或 `'unknown'` ⇒ **回落正常拍循环**（不改变既有语义）。
3. 幂等：同一 stop 的一次强制 fresh 用一次性 flag（或按 `(sid, runId)` 去重）；同 stop 内不重复强制。
4. 失败/超时：`readKernelBusyFreshBounded` 超时/不可达 ⇒ `'unknown'` ⇒ 回落拍循环（**绝不伪造 idle**，T-13 口径不变）。

## 四、与 F1 对比

| 维度 | **F4（强制 fresh + seed 循环）** | **F1（首拍 busy 亦 fresh；round2 已 opt-in 落地）** |
|---|---|---|
| 触发点 | 停止**语义**发生时（循环前） | 循环**内首拍**（进入 `probeKernelBusyForStop` 时） |
| 是否触碰 N1 | **否**——独立入口（user-stop 前），N1 直接调默认 `probeKernelBusyForStop` 不经此入口 | **否**（opt-in；默认签名/测试默认 pollBusy 仍零 fresh；REG_run1 N1 通过） |
| 实现复杂度 | 中：新增 pre-loop 强制 fresh + seed 回注 + 幂等 flag（写面：stop 确认区段） | 低：已落地（`StopBusyProbeOptions.forceFreshFirstOnBusy` + stopPollBusy 传 true） |
| 对 T1 尾（首拍陈旧） | 直接消除（语义点即 fresh，不等拍） | 消除（首拍 busy 也 fresh） |
| 对 T3 starvation 尾 | **可绕开**（idle 时在饿死拍前结算） | 同样可绕开（首拍 fresh idle 即结算） |
| 每次停止成本 | +1 次本地 HTTP（fresh），受 500ms 超时/单在途约束 | +1 次（首拍）fresh，受 E11 MAX/间隔约束 |
| 语义纯度 | 更高（“已知在停”才读，最省） | 稍低（首拍总 fresh，含少量不必要 fresh） |
| 失败行为 | 回落拍循环 | 回落（fresh 不可达⇒unknown/保持 busy） |

**判定**：F4 **可行**、**不触碰 N1**、且与 F1 在“绕开 starvation 尾”上**同向**；二者不是互斥——F4 语义更纯、可作主修复；F1 已落地可作兜底。是否用 F4 替换/叠加 F1，请人类裁（F1 是否翻默认仍 HOLD）。

## 五、红先证计划（F4，未来实施时）

- **RED**（反事实，期望 `AssertionError`）：在“停止语义到达 ⇒ 应强制 fresh”路径注入断言“应发生 1 次 `?fresh=1` 调用”，对**未实现**代码运行 ⇒ 无该调用 ⇒ 断言失败（红）。
- **GREEN**：实现后该断言通过；并附负向：`seeded='unknown'` ⇒ 不得结算（保持 unknown，T-13）。
- **回归钉**：N1 默认入口仍零 fresh（`busyFetches` 不增）；E11 有界预算不被突破（≤3 次/stop）。
- 判据不恒真两跑：RED 见 AssertionError + GREEN 通过，同存。

## 六、结论

- F4 = **可行 + 不触碰 N1 + 数据支撑（直击 starvation 尾 81.3%）**；建议作为“停止语义点强制 fresh”的主修复候选，待人类裁后实施（含红先证 + 回归）。
- 本轮**不实现**；F1 默认开启仍 HOLD（N1 未裁）。
