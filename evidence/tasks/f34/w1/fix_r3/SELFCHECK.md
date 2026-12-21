# f34 fix_r3 器械自检（SELFCHECK）

> 纪律：AGENTS §4.13「观测动作发生性断言」+「红先证两跑制」。
> 本文件只证明**观测动作确实发生**与**判据有区分力**，不替代 live 三值判定。

## 1. 观测动作发生性（每类至少 1 项）

| 类 | 自检项 | 证据 | 结果 |
|---|---|---|---|
| 代码路径 | `terminateClusterNode` 确实走到停止链 | `F34EMainActionServer.test.ts` guard 用例内 `expect(mod.childSessionCoordinator.stop).toHaveBeenCalled()`（RED/GREEN 均先过此断言） | ✅ |
| 代码路径 | 默认 handler 确实收到并透传 driver | `expect(terminateClusterNode).toHaveBeenLastCalledWith(..., {driver:'guard'})` | ✅ |
| 守卫出站 | 守卫 `/terminate` payload 实际含 `driver=guard` | `test_main_action_terminate_payload_declares_guard_driver`（fake main action 实际收到 1 次调用） | ✅ |
| 守卫投影 | 真实 record 与守卫投影同值 ⇒ mismatch=False | `test_guard_attributed_record_yields_mismatch_false`（terminated 事件实际产生） | ✅ |
| 逐层终止 | depth2 链实际产生 ≥2 条 `arbitration/terminated` | `test_t3_1_depth2_chain_emits_two_terminated_events`（`terminated_events>=2`） | ✅ |
| 文件还原 | 红先证临时改动已完全还原 | `red_first.py` finally 内逐文件 SHA256 比对（`956E4A8E…` / `E1AE9941…`） | ✅ |

## 2. 判据区分力（红先证两跑）

| 断言 | RED（改前模拟） | GREEN（改后） | 区分力 |
|---|---|---|---|
| guard 驱动 record = `guard/failed/arbitrated` | `AssertionError`（实测 human/cancelled/human_terminated） | 通过 | ✅ |
| 默认 handler 透传 `driver='guard'` | `AssertionError`（实测 `{}`） | 通过 | ✅ |
| human 缺省 record = `human/cancelled/human_terminated` | 通过（防回归） | 通过 | ✅（不放宽） |
| depth2 链 ≥2 次 terminated | 由 guard 用例（改前即具备能力） | 通过 | ✅ |

## 3. 未观测项（诚实边界）

- **未执行 live**：无 dev / 无 CDP / 未连 4096 / 未连 8770；
  T2/T3 真机、T3-4 端到端、T3-5 口径均**不得**由本文件判绿。
- **未跑全仓 main 全量**：只跑本文件 22 + 相关回归 4 文件 68；其余文件未观测。
- `typecheck:node` 退出码 2，唯一错误在**未改动**的
  `EurekaAgentService.R9BusContract.test.ts:140`（`TS18046: 'service.invoke' is of type 'unknown'`），
  属既有基线问题；本次改动的两文件无类型错误输出。见 `typecheck_node.log`。

## 4. 器械假红/假绿风险

- 红先证通过「临时退回 + 字节级还原」实现，已用 SHA256 双次校验排除残留；
- 中文测试名在 `RED_run.log` 中的乱码为控制台代码页现象，不影响 ASCII 断言差异。
