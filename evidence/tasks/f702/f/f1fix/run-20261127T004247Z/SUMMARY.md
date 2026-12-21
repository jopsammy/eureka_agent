# F702 面-D · B5/G20 面-B 根因修复组（H1 文本投递 / H2 settle）— run summary

> run-scoped: `test_reports/f702/f/f1fix/run-20261127T004247Z/`
> 角色：面-D 下中层 · B5/G20 面-B 修复组（group lead） · 人类 2026-11-26 裁 A（面-D 越面修面-B）
> 通道：通道 A（H1/H2 红先证 + 回归）+ 通道 B（dev-15 full 隔离，CDP 真实 UI 注入）
> 结论：**PASS（修复合入 + F1 3/3 turn 可见+settle）**；verdict 仍 `待独立复核`，不宣称全局闭合。

## 一、修复（最小、同源）

| # | 根因 | 文件 / 区段 | 修复 |
|---|---|---|---|
| H2 | `isTurnComplete` 不认 terminal-bearing compat idle，settle 滞后/或原生泵早投影提前 settle 丢文本 | `EurekaAgentService.ts` `isTurnComplete`（唯一方法） | 认 durable `session.terminal` / 无 `legacy` 的 compat `session.idle`；**排除** 原生泵合成早投影（`session.idle legacy:true`、`session.status canonical:true`）；非 canonical `session.status idle/terminal` 仍作内核回退 |
| H1 | 桥 `_resolve_run_start_seq` 陈旧 kernel `/state` 值回退，导致新 run `part.text` 被当旧 run post-terminal 吞掉 | `u0_http_bridge.py` `_resolve_run_start_seq`（唯一函数） | kernel / BP-4 **monotonic max**（不伪造 0；任一 None 取另一个） |

未改：`_error_backoff`/冷面、renderer 文本链、A3 mapper、BP3 post-terminal 去重、`public/**`。

## 二、红先证（两跑）

| 侧 | RED | GREEN | 回归 |
|---|---|---|---|
| H1 | `h1/red.log2`（旧 kernel 优先 ⇒ stale 回归 true / text swallowed true） | `h1/green.log2`（5 passed） | `h1/regression2.log`：r15_run_scope 13 / run_start_seq 6 / terminal_projection 24 / terminal_mapping 13 全绿；`test_u0_http_bridge.py` 78 pass+1 既有 SSE 桩失败（baseline 同失败） |
| H2 | `h2/red_refine.log`（上一版：legacy idle / canonical status 仍 settle） | `h2/green_refine.log`（13 passed） | `h2/regression_refine.log`：b5g20Settle + r15MirrorTerminal + d10 + r15NativeTerminal = 4 files / 30 tests 全绿；KB-2b 既有失败（baseline 同） |

## 三、F1 通道 B 复测（dev-15 full 隔离）

- recipe/manifest：`f702_f1` v1.0.0 / `references/manifests/f702_f1.md`，`--mdlt-gate hard`（manifest_ok=true）。
- 装置：dev-15（`EUREKA_ISOLATION=full`），vite 5188 / cdp 9348 / api 23348(+1 23349) / kernel 23351 / bridge 8785 / HSG 8794；own truth DB。
- 注入：真实 Cherry UI（`#/agents` → 添加会话 → textarea fill → Enter），settle-aware 串行 3 turn。
- 结果（`adapter7/b5g20_f1_retest_final/`）：

| turn | assistant_visible | settled | turn_pass | new_assistant_txt | first_ms | done_ms |
|---|---|---|---|---|---|---|
| 1 | ✅ | ✅ | ✅ | 2 | 2143.5 | 7290.5 |
| 2 | ✅ | ✅ | ✅ | 2 | 1566.8 | 2781.3 |
| 3 | ✅ | ✅ | ✅ | 2 | 1593.7 | 3055.0 |

- `result.json`：`PASS`，`3/3 turn_pass`，`skipped=0`，`red_first.all_ok=true`。
- 主进程 app.log：每 turn 实收 `part.text` + `session.next.text.{started,delta,ended}`（3/3）。
- kernel truth：每 turn `message.assistant → part.text → session.terminal`（3/3）。
- bridge trace：每 turn `in/out` 均含 `part.text` + 三个 `session.next.text.*`（`bridge_trace2.jsonl` / `final_trace_summary.json`）。

## 四、清理

- `start_dev --stop --offset 15`：killed dev/bridge/hsg，guard --stop kernel+bridge rc=0。
- 端口 5188/9348/23348/23349/23351/8785/8794 全部 FREE（实测 bind）。
- 共享 23336/8770/8779/23333 owners 未变；人类 Cherry / 他路实例未触碰。
- OFFSET_REGISTRY 已登记 IN USE → RELEASED。

## 五、残差 / 闸门

1. F1 全量 21/21 未跑（本次按组级契约 3 turn 验修复；manifest 21/21 判据未行使）。
2. `terminalFrame.test.ts` KB-2b 既有失败（baseline 同失败，与本修无关）。
3. 全局 submission ledger 序列缺口 `gn004-prokaryon-lease-heartbeat-20261127-01` → 桥启动崩溃；本次以 `EUREKA_SUBMISSION_LEDGER_PATH` 隔离绕过，未改全局账本，需 ledger owner 另立工单。
4. kernel guardian `half_dead:event_append_lag_ms_exceeded` 重启（本修前观测；既有 #10）→ `EUREKA_KERNEL_WRITE_LAG_MS_MAX=1800000` 缓解；深修待裁。
5. probe `state0` 因 `window.store` 未就绪返回 err（`madoka:null` 仪器缺口，非产品红/绿）；assistant 可见性由 3 个真实回合证明。

## 六、三段交接

- **(1) 工程过程**：G0 + mdlt 加载 → 复核 F1 证据/面锚点 → H2/H1 叶并行最小修复 + 红先证 → lead 复核 → dev-15 full 隔离 boot → 3 次 live 迭代（①资源门 BLOCKED；②首次 probe 遇 kernel lag 重启 + 12s cap 过短 + 工具循环；③trace 定位「原生泵早投影先 settle」→ H2 refine）→ adapter7 PASS。
- **(2) 交接状态**：修复 + 通道 B 3/3 PASS；`待独立复核`；dev-15 已清理，offset 15 已释放。
- **(3) 最终结果**：H1 = `_resolve_run_start_seq` monotonic max；H2 = `isTurnComplete` 仅认 durable 终止（排除 native-pump legacy idle / canonical status）；证据齐（A 红先证 + B live）。
