# F2 · child-stop 八段计时 — SEGMENTS TABLE（真驱动，2026-11-27）

> run-scoped: `test_reports/f702/f/run-20261127T060406Z_faceE-f2childstop/f2/`
> 实例：dev-56（EUREKA_ISOLATION=full，own kernel 23392 / bridge 8826 / HSG 8835；vite 5229 / cdp 9389 / api 23389）
> 判据：child-stop 八段之和 Σ ≈ D_total，`|Σ−D_total| ≤ max(20ms, 5%·D_total)`；child-stop only。
> 驱动：`stop_pilot_r17.py --mode child-stop`，经 `test_entry_adapter.py`（§4.13 唯一入口），真指针四步 + 真核 interrupt。

## 一、有效样本（n=3；child-stop only；全部真指针 + 真核 interrupt + 目标 child DOM flip）

| 样本 | verdict | t_stop(click) | t_ui(DOM) | D_total | click→main | main→bridge | bridge→kernel/term | kernel(core) | terminal_append→DOM | Σ_chain(=t_ui−t_stop) | Σ_chain−D |
|---|---|---|---|---|---|---|---|---|---|---|---|
| s1b | PASS(same_round_stop_measured) | 1795759690710 | 1795759690970.6 | **260.6** | 6.0 | 28.519 | 1.415 | 15.092 | **221.6** | 260.6 | 0.0 |
| s3  | PASS(same_round_stop_measured) | 1795759964663.2 | 1795759964915.2 | **252.0** | 5.8 | 23.359 | 4.641 | n/a | **218.2** | 252.0 | 0.0 |
| s4  | PASS(same_round_stop_measured) | 1795759994926.4 | 1795759995175.5 | **249.1** | 5.6 | 21.413 | 5.587 | n/a | **216.5** | 249.1 | 0.0 |

> 单位 ms。`terminal_append` = 核 truth DB `event.appended_at_ms`（session.terminal，reason=interrupted）。
> D_total 分布：**min 249.1 / p50 252.0 / max 260.6 / mean 253.9**（child-stop only；root-stop 不入分母）。
> 无效样本 1 个（不计入）：s2 = `UNDECIDABLE(no_terminal_dom_flip_observed)`（真指针 terminate 已点，目标 DOM 55s 内无终态 flip）。

## 二、八段（click→main→bridge→kernel→terminal→store→commit→DOM）实际采集情况

| # | 段 | 采集状态 | 证据源 | 备注 |
|---|---|---|---|---|
| 1 | click | ✅ | stop_pilot `pointer_steps.confirm.t_stop` | 真指针 confirm pointerdown |
| 2 | main | ✅ | app.2026-11-27.log `hop=main {sessionId,recvEpochMs,fwdEpochMs,ownMs,totalMs}` | s1b own 0 / total 177；s3 total 227；s4 total 149 |
| 3 | bridge | ✅ | logs/bridge.log `hop=bridge-recv sid=… recv_epoch_ms … own_ms total_ms` | own≈0，total 20.7/26.4/24.5 |
| 4 | kernel | ⚠️ s1b✅ / s3,s4 缺 | prokaryon_kernel_dev-56.log `hop=kernel-recv … own_ms status` | s1b own 15.092 status 202；s3/s4 该行未落 |
| 5 | terminal | ✅ | truth DB `event.appended_at_ms`（session.terminal reason=interrupted） | s1b 1795759690749 / s3 …964697 / s4 …994959 |
| 6 | store-update | ❌ **不在关键路径** | `window.__eurekaTiming` hop=store-update | 仅 `mode:"deferred"`，且发生在 t_ui **之后** +361..+614ms（见 §三） |
| 7 | commit | ❌ **从不触发** | `window.__eurekaTiming` | 3 样本 6 条 ring 全为 store-update，**commit 0 条** |
| 8 | DOM | ✅ | stop_pilot `flips[target]` / `t_ui` | 目标 child 终态 flip |

## 三、store-update / commit 缺失实证（window.__eurekaTiming 环，CDP 回读）

`window_eurekaTiming_all.json`：6 条，全部 `hop=store-update`，`hop=commit` **0 条**。

| 样本 | store-update epoch | 相对 t_ui | mode |
|---|---|---|---|
| s1b | 1795759691347.3 / 1795759691584.6 | **+376.7 / +614.0** | deferred |
| s3  | 1795759965276.3 / 1795759965283.0 | **+361.1 / +367.8** | deferred |
| s4  | 1795759995551.2 / 1795759995579.3 | **+375.7 / +403.8** | deferred |

- **store-update 不在 click→DOM 关键路径**：插桩位于 `useClusterTreeActions.ts:420-538` 的 `applyTerminalRecordToRenderer`（终止记录**延迟对账**），在 DOM 已 flip 后 ~0.36–0.61s 才跑。
- **commit 从不触发**：插桩位于 `模块12/ClusterTreeCanvas.tsx:977-1007` 的 `useLayoutEffect`，其门控 `terminalPriority && legacyTerminalFacts` 且 `terminalFactOf` 要求 `!factsStoreActive`（`ClusterTreeCanvas.tsx:960-961,968`）。live child-stop 走 facts-store 路径 ⇒ `legacyTerminalFacts=undefined` ⇒ effect 提前 return ⇒ commit 永不 push。

## 四、Σ 组装判定（诚实口径）

- **Σ_chain（可用 6 跳 epoch 相邻差分，store+commit 并入 terminal→DOM 一段）= D_total，差 0.0ms** —— 但这是**望远镜折叠**（telescoping），把未插桩的 store/commit 整个 ~210ms 渲染段塞进单段，**不构成任务要求的八段分解**，不得冒充 PASS。
- **Σ_own（各 hop own_ms 求和）**：仅 main/bridge/kernel 有 own_ms（s1b=15.092；s3=0.0；s4=0.001）——store/commit/DOM 无 own_ms ⇒ 无法组成 8 段 own 求和。
- **Σ_8hop（click/main/bridge/kernel/terminal/store/commit/DOM 各为独立段）= 不可组装**：store-update 在路径外、commit 缺。
- ⇒ `|Σ−D_total| ≤ max(20ms,5%)` **无法在八段口径下计算** ⇒ 四值 **UNDECIDABLE**（观测未建立八段分解；非产品红/绿）。

## 五、时间事实（D_total 画像，供父层参考）

- 请求路径（click→terminal_append）：**32.6–39.0ms**（s1b 39 / s3 33.8 / s4 32.6）。
- 渲染路径（terminal_append→DOM）：**216.5–221.6ms**，占 D_total **~85%**，此段在 store/commit hop 粒度上未插桩。
- s1b 细节：`kernel_exit(…761.026) > terminal_append(…749)`（−12.026ms）——核 interrupt handler **先 append terminal 再返回 202**，故 kernel 段与 terminal 段**时序重叠**，naive「kernel 先于 terminal」不成立。
