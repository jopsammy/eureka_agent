# 面-E · F2 插桩 + F5 queueProfile — 批次总 SUMMARY（dev-25 full 隔离）

> 人类授权：additive 插桩（不改语义、红先证），补 F2 5 段时间戳 + F5 桥 profile 后重跑取真四值。
> 证据根：`test_reports/f702/f/run-20261127T054145Z_faceE-instr/`（`f2/` `f5/` `cleanup.json`）。
> 判定值不压扁：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`。

## 一、四值总表

| 点 | 四值 | 关键结论 | 证据 |
|---|---|---|---|
| **F5** 桥内排队 | **PASS** | additive `queueProfile` live 可读；loopLagP95 14.974 / executorP95 0.007 / admissionP95 0.018 / dropped 0，四闸门全过；adapter hard f702_f5 PASS | `f5/adapter_run/f5_bridge_queue_v2/` + `f5/VERDICT.md` |
| **F2** 八段计时 | **BLOCKED** | 5 段插桩已交付（先前「需插桩」阻断解除）；live 自检确认 bridge-recv/kernel-recv 发起火；八段 Σ 需真实 child-stop CDP harness（`stop_pilot` 访问受限 + 真实模型委派 ~117s），未进入被测路径 → 不伪造 Σ | `f2/VERDICT.md` + `f2/instrumentation_live_selfcheck.json` |

## 二、additive 插桩清单（逐条只增观测，不改语义/契约）

1. `modules/模块0_核适配层/u0_http_bridge.py` — F5 `queueProfile`（deque+分位+dropped+loop-lag sampler+取槽/admission 计时）；F2 `_handle_interrupt_session` bridge-recv 计时日志。`EUREKA_BRIDGE_LOOP_LAG_PROFILE` 可关。
2. `modules/模块i_EurekaProkaryon/session/router.py` — `interrupt()` kernel-recv 计时（stderr 单行）。
3. `cherry-studio-v1.9/src/main/services/agents/services/channels/sessionStreamIpc.ts` — cluster-terminate main 计时（logger.info）。
4. `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTreeActions.ts` — store-update 计时（window.__eurekaTiming）。
5. `modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx` — commit 时刻（window.__eurekaTiming；真 commit effect 在此，非 ClusterTreeNode.tsx）。

## 三、红先证 + 回归

- F5 逻辑红先证 `f5_profile_redfirst.py`：RED 2 / GREEN 6 全 pass；live red_first both_ok。
- 回归（绿）：`test_u0_http_bridge.py`（79 测试，**5 例 pre-existing 失败** — TestBridgeEc7AskGate×4 + TestHumanWaitKeepsSseAlive×1；已用 `EUREKA_BRIDGE_LOOP_LAG_PROFILE=0` 隔离复现，与本次插桩无关，属环境/既往）；`test_b7_bridge_integration.py` EXIT0；`test_f37_bridge_liveness.py` EXIT0；`test_compat_opencode.py` EXIT0；`test_run_revival.py` 6 passed；cherry main `sessionStreamIpc.f27ClusterActions` 15/15；renderer `useClusterTreeActions` 13/13；module12 `perCommitMarks/isTerminalPriority/nodeFactsStore.canvas` 13/13；module12 `tsc --noEmit` EXIT0。

## 四、实例 / offset / 清理

- **dev-25**（EUREKA_ISOLATION=full）：vite 5198 / cdp 9358 / api 23358(+1 23359) / kernel 23361 / bridge 8795 / hsg 8804；provider present；`EUREKA_LEGACY_BRIDGE_GUARD=1` 回退（未修共享 ledger，登记）。
- 清理：`start_dev --stop offset25` killed start_dev 35920 / dev 25132 / bridge 32548 / hsg 4776；guard_stops kernel+bridge rc=0；own 7 口**全 FREE**；共享 5173=28160 / 8770=28544 / 8779=27472 / 23333=32644 / 23336=4556 **UNCHANGED**。offset25 IN USE → RELEASED。

## 五、红线遵守
- 四值不压扁；BLOCKED/UNDECIDABLE 不写 PASS；F2 不伪造 Σ；F5 数值实测不凑数；key 不落盘；未改产品语义/契约；插桩后回归绿（5 例为既有失败，已隔离证明与插桩无关）。

## 六、三段交接
- **(1) 过程**：5 文件 additive 插桩 → F5/回归红先证 → boot dev-25 → F5 live+adapter PASS → F2 create+interrupt live 自检（bridge/kernel 段发）→ 八段 Σ 前置（child-stop harness）不可达 → BLOCKED → 精确清理/释放。
- **(2) 交接状态**：F5 = PASS；F2 = BLOCKED（插桩已交付，bridge/kernel live 自检通过；main/store/commit 需 child-stop harness）。offset25 RELEASED。**待主线程 G2/独立复核**（本叶不写 current-note）。
- **(3) 结果**：见四值总表 + 证据路径；未伪造、未凑数、未触共享面。
