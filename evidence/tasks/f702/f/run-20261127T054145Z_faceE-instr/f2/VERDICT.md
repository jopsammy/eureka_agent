# 面-E · F2 八段计时（插桩后重跑）— VERDICT（additive 插桩批次）

> run-scoped: `test_reports/f702/f/run-20261127T054145Z_faceE-instr/f2/`
> 实例：dev-25（EUREKA_ISOLATION=full，own kernel 23361 / bridge 8795 / HSG 8804；vite 5198 / cdp 9358 / api 23358）
> 判据：child-stop 八段之和 Σ ≈ D_total，`|Σ−D_total| ≤ max(20ms, 5%·D_total)`；child-stop only。

## 一、四值：`BLOCKED`（未凑数；非 PASS/FAIL）

- **前置（八段可观测的实际场景）不满足 → 未进入被测路径**：
  - 插桩已交付（先前 BLOCKED 的「需产品插桩」阻断**已解除**）；本次 live 器械自检确认 **bridge-recv + kernel-recv** 逐跳发起火（见 §二）。
  - 但八段之 `main / store-update / commit`（及 click/DOM 的 D_total 两端）只在「真实子会话被终止 → renderer 收 terminal record → store/commit → DOM flip」链路上触发。驱动该链路需要 **R17/R18 child-stop CDP harness（`test_reports/r17/tree/stop_pilot/**`）**：
    - 该 harness 探针文件对当前叶**访问被拒**（PermissionDenied）；
    - 其前提是**真实模型委派**生出 child（delegation prompt，单跑 ~117s，R18 `wall_actual_s=116.8`）——超出本叶可执行范围与单案 ≤120s 的时间墙余量。
  - 故 `Σ` 无法在不伪造的前提下组装 → `BLOCKED(full_8seg_sum_requires_child_stop_cdp_harness)`。
- **不写 PASS/FAIL**：数值不齐不判绿/红；`bridge-recv/kernel-recv` 的 own_ms 是**真实**片段值，不冒充 Σ。

## 二、Live 器械自检（additive 插桩确实生效）

通道：dev-25 bridge `POST /api/session`（create ses_gbovb6mel5scbpeukv6kthet）→ `POST /api/session/<sid>/interrupt`（200）。

| 段 | 证据（原文） | own_ms | recv_epoch_ms |
|---|---|---|---|
| bridge-recv | `[eureka-timing] hop=bridge-recv sid=ses_gbovb6mel5scbpeukv6kthet recv_epoch_ms=1795758716221.870 fwd_epoch_ms=1795758716221.871 own_ms=0.001 total_ms=6.285` | 0.001（total 6.285） | 1795758716221.870 |
| kernel-recv | `[eureka-timing] hop=kernel-recv sid=ses_gbovb6mel5scbpeukv6kthet recv_epoch_ms=1795758716223.311 own_ms=1.721 status=200` | 1.721 | 1795758716223.311 |

- 相关性 sanity：bridge recv(…221.870) → kernel recv(…223.311) = **+1.44ms**，落在 bridge total(6.285ms) 内 — 同主机 epoch 时钟可复算，符合假设（同机 wall clock，偏斜 << 20ms 门）。
- 证据：`instrumentation_live_selfcheck.json`；bridge 日志 `test_reports/instances/dev-25/logs/bridge.log`；kernel 日志 `test_reports/logs/prokaryon_kernel_dev-25.log`。

## 三、插桩清单（additive-only；不改控制流/语义/契约）

| 段 | 文件 | 改动（只增观测） |
|---|---|---|
| main | `cherry-studio-v1.9/src/main/services/agents/services/channels/sessionStreamIpc.ts` | cluster-terminate handler 入口/委托前/完成 `Date.now()`，`logger.info('[eureka-timing] hop=main',{...})` |
| bridge-recv | `modules/模块0_核适配层/u0_http_bridge.py` `_handle_interrupt_session` | recv/forward/done perf_counter+epoch，`logger.info('[eureka-timing] hop=bridge-recv ...')`；响应语义不变 |
| kernel-recv | `modules/模块i_EurekaProkaryon/session/router.py` `interrupt()` | 入口 perf_counter+epoch，出口 stderr 单行 `[eureka-timing] hop=kernel-recv ...` |
| store-update | `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTreeActions.ts` `applyTerminalRecordToRenderer` | 三个出口 `__eurekaRecordTiming('store-update', ...)` 写 `window.__eurekaTiming` 环形 |
| commit | `modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx` 终态 `terminal_commit` effect | `window.__eurekaTiming.push({hop:'commit', epochMs})`（该 effect 在 commit 后运行，DOM 已 flip） |

> 注：任务清单写「`模块12/ClusterTreeNode.tsx` 终态 commit effect」，但 `ClusterTreeNode.tsx` 为纯 render 组件、**无 commit effect**；真正的终态 commit 观测点在 `ClusterTreeCanvas.tsx`（`isMark('terminal_commit:')` 处），已在彼处插桩。此为清单与代码实况的偏差，如实登记。

## 四、时间基假设（记录）

- 各段 own_ms 为**本进程内** start/end 区间时长（offset-invariant，不跨进程相减）。
- 如需统一时基：各段另记 epoch_ms（JS `Date.now()`/`performance.timeOrigin+now`、Python `time.time()*1000`），均在**同一主机系统 wall clock**。假设：同机 epoch 偏斜 << 20ms 门（本次 bridge→kernel +1.44ms 一致）。Σ 组装时应以 epoch 相邻 hop 差分求「段跨距」，own_ms 求和为「各 hop 自身工时」，二者并列报告，不混为单一数。

## 五、Σ 组装解锁契约（供下一波/有 harness 面执行）

1. 用 `stop_pilot`（或等价 CDP harness）在真实 child-stop 采样：`t_stop`=`pointer_steps.action.t_stop`/`confirm.t_stop`，`t_ui`=`flips[child_sid]`，`D_total=t_ui-t_stop`。
2. 同一时间窗抓：main 日志 `hop=main`、bridge `bridge.log` `hop=bridge-recv`、kernel `hop=kernel-recv`、renderer `window.__eurekaTiming` 的 `hop=store-update`/`hop=commit`。
3. n≥21 采样；判 `|Σ−D_total| ≤ max(20ms, 5%·D_total)`（Σ 用 own_ms 求和为主口径，epoch 跨距作校核）；四值。

## 六、三段交接
- **(1) 过程**：5 文件 additive 插桩 → 红先证/回归（见下）→ boot dev-25 full → F5 实测 PASS → F2 live 器械自检（create+interrupt）确认 bridge/kernel 段发起火 → 组装八段 Σ 前置（child-stop harness）不可达 → BLOCKED。
- **(2) 交接状态**：F2 = **BLOCKED**（插桩已交付并通过 bridge/kernel live 自检；八段 Σ 需 child-stop CDP harness）。非 PASS/FAIL。
- **(3) 回归**：见批次总结（bridge/router/module12 绿；bridge 5 例 pre-existing 失败与插桩无关）。
