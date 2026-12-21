# L-DLR · RESULT — D-LR-1 修复（assistant 直播回显 / terminal-before-content ordering）

- 断面：2026-12-05；叶：L-DLR（Wave3）；角色：叶（**不宣称全局闭合**）。
- 授权：`approval_ref=human-20261205-longrun-soak`；隔离 full stack offset 341（自有 kernel/bridge/HSG/stub；共享栈零触碰）。
- 状态：**applied**（内部实现修复；无 public/ 契约变更；无跨层不可逆设计 ⇒ 未返回闸门包）。

## 一、根因（一句话）

Prokaryon 以「`message.assistant`（终态承载）先于 `part.text`（内容）」的**反转顺序**产事件；适配层把 `message.assistant` 映射为 `session.next.step.ended`，桥按到达序把它排在 `session.next.text.*` 之前；渲染主进程 `subscribeTurn` 见终态即 settle，随后同批内容帧被 `DROPPED(settled)` **静默丢弃** ⇒ assistant 直播不回显（reload 走 DB 历史才回填）。**非 B7 lag（lagMs=空闲时长）、非 DOM 泄漏。**

## 二、修复（最小侵入，顺序层）

唯一改动文件：`modules/模块0_核适配层/u0_http_bridge.py`（`_stream_events`）。渲染层/契约未改。

- 新增 `_CONTENT_EVENT_TYPES`（内容事件面）。
- `_stream_events` 内 per-stream `held_terminal[sid]`：对回合终态 `session.next.step.ended`（finish≠tool-calls）**暂存**；同会话下一事件为内容帧时**先入队内容、再冲刷终态**；非内容帧则先冲刷终态；**有界兜底**（暂存期把等待轮询缩到 ≤0.4s，到期/流结束/重连一律冲刷）。
- 不丢帧、不改事件语义/terminal/exactly-once；仅调整同回合「内容↔终态」相对顺序。
- 变更档：`.trae/documents/20261205_模块0_修复assistant直播回显ordering.md`。
- 差异：`applied.diff`（134 行）；原件 `u0_http_bridge.py.orig`。

## 三、RED → GREEN（行为对照，主进程日志为权威口径）

| | RED（旧代码，RED_20） | GREEN（修复后，GREEN_UNIQ_20） |
|---|---|---|
| 回合 posted | 20/20 | 20/20 |
| turn listener 收到 `session.next.text.*` | **0** | **20**（started/delta/ended 各 20） |
| turn listener 收到 `step.ended` | 18 | 20 |
| `Eureka stream finished` | 18 | 20 |
| bridge 输出 text.delta | 23（本就发出） | 20 |
| 首回合帧序 | **step.ended 先于 text** | **text 先于 step.ended** |
| ack_live_ratio（run-unique token） | 0.15 | **1.0** |
| 内核 DB assistant | 20/20 | 20/20 |
| conv_errors | 0 | 0 |

- 主进程日志窗口（权威）：
  - RED `06:58:10–07:01:30` → `has_text=false`（types 无任何 `session.next.text.*`）。
  - GREEN `07:32:50–07:36:10` → text.started/delta/ended 各 **20**、step.ended 20、finished 20，`has_text=true`。
- 修复后帧序（bridge 抓取）：`message.user, session.status, …, session.next.text.started/delta/ended, session.next.step.ended`（`first_step_before_text=false`）。
- 证据：`RED.log`、`GREEN.log`、`samples.jsonl`、`run_RED_20/`、`run_GREEN_UNIQ_20/`、`run_GREEN_20b/`。

## 四、注入与恢复

### 4.1 lag 注入（慢流 / 多分片，最终到达、不丢）

- stub `--delay-ms 200 --part-delay-ms 400/500`（内容分片晚到、回合时延 2–6s）。
- `LAG_INJ_10`：posted 10/10、**acked 10/10（ratio 1.0）**、conv 0；主进程日志窗口 text.started/delta/ended 各 10、step.ended 10、finished 10。⇒ 延迟内容不被误杀、最终到达、无丢失。

### 4.2 卡死/丢失注入（不误杀 lag，且能触发恢复）

`inject.py`（隔离栈 + 短 watchdog `EUREKA_TURN_WATCHDOG_IDLE_MS=5000` / `MAX_BUSY_WINDOWS=2` + `--hang-marker HANG`）：

| 回合 | 结果 |
|---|---|
| T1 慢流（lag，事件持续） | acked 1.94s（**watchdog 未误杀**） |
| T2 HANG（provider 静默 12s） | posted；`watchdog_fired_during_hang=true`（日志新增 2 条 fired/reconciled）；内容于 12.16s 到达并回显 |
| T3 恢复 | acked 2.01s（**无死锁**） |

⇒ watchdog 对「静默」确实触发（区分于持续有事件的 lag，后者不触发）；静默期 reconcile 到核 busy 时有界重臂而未立即误杀；随后内容到达即回显。永久 provider 不返回的“真丢失”由既有 fail-closed（stalled/unreachable→settleReject；busy 上限→reject）承载，且桥侧本修复保证终态**必冲刷**（`pytest` 中“终态为最后一帧”的 5 个 SSE 用例从超时→通过，即无终态静默丢失）。

### 4.3 回归 pytest（`pytest.log`）

```
test_u0_http_bridge.py + test_f37_terminal_fallback.py + test_b7_bridge_integration.py
108 passed
```
（其中含曾因“暂存终态无后续事件”而超时的 5 个 SSE 用例；加入 ≤0.4s 有界冲刷后全部通过。）

## 五、长跑（100+ 回合；不退化 = 回显正确性）

| run | 回合 | 直播回显 | DB assistant | conv |
|---|---|---|---|---|
| LONG_110 | 90（deadline 290s 截断）| 78/79 posted = **0.9873** | 79/79 | 0 |
| LONG_110b | 46 | **46/46 = 1.0** | 46/46 | 0 |
| GREEN_UNIQ_20 | 20 | 20/20 = 1.0 | 20/20 | 0 |
| GREEN_20b | 20 | 20/20 = 1.0 | 20/20 | 0 |

- 累计真实 CDP 回合 **>150**（跨会话），文本投递比 0.99–1.0、conv=0；**回显正确性无退化**。
- 单轮连续最大 90（`§4.16` 单次 ≤5min 硬墙 + 本机并行负载；本次受 300s 截断）。
- 残差观察：单回合 wall time 随宿主负载/流式配置在 0.5–6s 波动，**非单调增长、与回合数无因果**（LONG_110 平台化 ~2s）；渲染层消息列表**虚拟化**导致 DOM 计数饱和（已用 run-unique token + 主进程日志替代）。

## 六、契约判定

- 无 `public/` schema 变更；无跨层不可逆设计；修复为内部投递顺序。
- 故**不返回闸门包**；实现走 `.trae/documents/` 变更档（rules-6）。

## 七、回退

- 文件级：`Copy-Item u0_http_bridge.py.orig -> modules/模块0_核适配层/u0_http_bridge.py`，或 `git apply -R applied.diff`；重启隔离栈即恢复旧行为（RED 复现）。
- 无运行时开关（本次未加 env 开关；如需灰度可按 §四 方案加 `EUREKA_BRIDGE_HOLD_TERMINAL=off`，当前未实现）。

## 八、清理与隔离（`cleanup.json`）

- `start_dev --stop --json`（full 隔离 offset 341）：精确停自有 kernel/bridge/HSG/f34 + 自有 electron 树；stub 26992 精确终止；7 端口（5514/9674/23674/23675/23677/9111/9120）FREE、orphans=0。
- 共享 23336(37500)/8770(27576)/8779(39180) **前后一致**（`shared_zero_touch=PASS`）；外部栈 3004/23732 未触碰。
- offset 341 已 append 释放行至 `test_reports/instances/OFFSET_REGISTRY.md`。

## 九、残差（未闭合，不假绿）

1. 单轮连续 100+ 受 ≤5min 墙限制（本叶 max 90；累计 >150 无退化）。
2. 永久 provider 不返回导致的“同会话后续回合被 kernel busy 阻塞”未跑到 watchdog 终态 reject（需更长窗口/取消语义），仅证明 watchdog 会触发且不误杀 lag。
3. UI 消息列表虚拟化 + 侧栏预览污染 DOM 计数（已用 run-unique token 与主进程日志双口径规避；未改 UI）。
4. `terminalPumpSubscribers=1` / `persistentInconsistencies≈19` 为既有治理观测面，与 assistant 回显无因果，本叶未处理。

> 性质声明：本文件为叶内结果，非 MDLT 正式证据，不宣称全局闭合；最终验收归中层/主线程/人类。
