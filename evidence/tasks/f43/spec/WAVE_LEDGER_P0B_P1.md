# f43 · P0b / P1 委派台账（2026-12-03）

- 权威：`.trae/specs/f43-startup-runtime/EXECUTION_GUIDE.md`；采纳登记 `test_reports/f43/spec/GUIDE_ADOPTION.md`

## P0b（Step 1 chatbox 首屏提速）
- task_id（逐字）：`ses_dc80a8fcdffe35Ywibup2h3kWz`（general）
- 结论：chatbox_ready 判据改为 strict（2 rAF + 聊天壳 + 输入 enabled + 近 500ms 无 ≥50ms longtask + 输入稳定 500ms）；full 走 legacy 不变。
- 82–107s 拆解（CDP）：+9.3s vite 就绪 → +73.1s App 求值完（首屏 eager 图按需转译 ~62s）→ +81s 持久 Madoka ON 落 `/agents` → +90.8s 输入 enabled/ready。kernel/bridge/HSG/CUI 未起。
- Step1 n=9：7 PASS + 2 FAIL（115s 超时单列）；PASS p50 95,218ms / p95 105,666ms / CI[84,246,98,252]；≤20s 未达（4–5×）。
- 红先证 12 场景 PASS；App/init esbuild OK、start_dev py_compile OK；HMR 未 live 测（config 零改动）。
- 剩余瓶颈（P0b 写面外）：① Vite dev renderer 按需转译首屏图 ~62–73s（需 electron.vite.config/预构建/preview 或 HomePage 结构重排）；② main 无条件 bootstrapBuiltinAgents + apiServer + mirror/GES（`src/main/index.ts:322/344`，P1/P3 写面）。
- 证据：`test_reports/f43/p0b/P0B_REPORT.md`、`_runs/measure_*/**`、`STEP1_STATS.json`、`probe_gate_redgreen.json`。

## P1（EurekaRuntimeManager）
- task_id（逐字）：`ses_dc80a5fc2ffeyzwsGykZQAE7Be`（general）
- 新增 `cherry-studio-v1.9/src/main/services/EurekaRuntimeManager.ts` + 2 测试；改 `src/main/ipc.ts`（幂等注册一行）、`src/preload/index.ts`（eurekaRuntime 命名空间）；未改 `index.ts`/`useEurekaEngage.ts`（默认行为不变）。
- 单飞 key=appInstanceId+configFingerprint；prewarm/click 合并；状态机；资源门；AbortSignal；指纹失效仅 dispose owned；事件 JSONL v0.1 seq 连续；IPC `eureka-runtime:ensure/status/events`。
- `EUREKA_LAZY_RUNTIME` 缺省关闭 → blocked(lazy_runtime_disabled) 零副作用；默认一步全栈不变。
- P2a/P2b 接口：KernelRuntimeProvider / BridgeRuntimeProvider + 7 步 RuntimeProviders；默认 createUnavailableProviders → blocked；ready 强制 governance handshake + 首 prompt。
- 通道 A GREEN 15/15；红先证 2 例；tsgo 新增/改文件无类型错误（仅 traceAggregator.ts:308 既有无关错误）。
- 证据：`test_reports/f43/p1/{P1_REPORT.md,EVIDENCE.md}`；变更档 `.trae/documents/20261203_模块0_f43P1运行时协调器.md`。

## 协调事件（须人类/f34 owner 确认）
- P0b 清理期按 PID 树终止了一个 `dev-306`（f34 G6 guard_window rerun，`OFFSET_REGISTRY` 标 IN USE / human-approved `user-2026-12-03-f34-15min-special`）。
- dev-306 `stop_dev_306.log` finishedAt 03:03:21、killed=[]、guard_stops kernel/bridge/f34 rc=0；f34 `guard_window_run2` verdict = **UNDECIDABLE**（`guard_window_no_termination_observed`）。
- 需 f34 owner 确认该 run 是否已被污染 / 是否重跑，并释放 dev-306 登记；f43 后续严格按 registry 避让。
