# f43 P4 · 按钮完整承担 Madoka 唤起 + 启动演出适配（报告）

> 执行：f43 P4 中层组 lead。叶：startup_ui 只读演出适配（general `ses_dc7937ed7fferexvKmD9xBjv1B`，本中层独立复跑/反证）。
> 权威：`EXECUTION_GUIDE.md` §8/§10/§11。前置：P1（协调器/IPC/事件）、P2a/P2b（真 kernel/bridge provider）、P3b、P0b。
> 组级契约：`test_reports/f43/p4/GROUP_CONTRACT.md`。变更档：`.trae/documents/20261203_模块0_f43P4按钮动画适配.md`。
> 三值（整体）：**未闭合**（按钮/动画/演出代码与红先证落地；真实 live 点击烟测与 P3 预热触发/`EUREKA_LAZY_RUNTIME=1` 联调属后续）。

## 〇、召回与四锚

- 强制召回（skill 工具显式）：`G0-zero-mask-meta-discipline-ritual`、`popper-sword-coding`、`X4-kongming-spec-forge`。
- 四锚已读（`D:\eureka_agent\.trae\specs\f43-startup-runtime\`）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `EXECUTION_GUIDE.md`；P1/P0b/P3b 报告与 P1 事件契约（`EurekaRuntimeManager.ts` 只读）。

## 一、改了哪些文件

| 文件 | 改动 |
|---|---|
| `cherry-studio-v1.9/src/renderer/src/hooks/useEurekaEngage.ts` | **退化 IPC 适配层**：主路径 `window.api.eurekaRuntime.ensure({trigger,appInstanceId,configFingerprint,priority:'foreground',allowColdStart:true})`；`ready` 才激活 agent；非 ready 抛错（不假绿）；`lazy_runtime_disabled`/旧 preload 走 **legacy rollback only**。新增 `getEurekaAppInstanceId()` / `buildConfigFingerprint()`。 |
| `cherry-studio-v1.9/src/renderer/src/hooks/useMadokaMode.ts` | **3.15s 从 `eureka_ready` 起算**（`readyAt = Date.now()` 在 `engage` 之后，`buildEnterPlan(readyAt)`）；click 先 `engaging`（cold 真实 engaging）；新增只读 `eurekaRuntime.status` 轮询派生 `prewarm`/`prewarmError`（不改 MadokaPhase）；`enter({trigger:'retry'})` 支持重试；导出 `derivePrewarmIndicator`。 |
| `cherry-studio-v1.9/src/renderer/src/components/Eureka/MadokaSwitch.tsx` | 挂 `data-prewarm={prewarm}`；degraded/blocked 显示原因 + 重试（trigger=retry）/ 回 chatbox；**锁按钮仍只由 `phase` 驱动**，不播到达演出。 |
| `cherry-studio-v1.9/src/renderer/src/components/Eureka/__tests__/madokaP4.test.ts`（新增） | 通道 A 14 例：映射/3.15s 顺序/ensure 主路径/data-prewarm/红先证。 |
| `modules/模块0_核适配层/startup_ui/runtime_events.py`（叶新增） | 只读解析/严格校验 `eureka-runtime-event/v0.1`；seq 从 1 严格 +1；缺口/重复/乱序/异 run/未知 schema|event|phase → Anomaly。`is_ready_signal` 唯一 ready 谓词。 |
| `modules/模块0_核适配层/startup_ui/runtime_engine.py`（叶新增） | 投影响应快照：chatbox_ready / prewarm(kernel..agent) / eureka(activation|governance) / eureka_ready；`READY` 仅由 `eureka_ready ok` 翻转；`prewarm_done`→PREWARMED；失败/降级不绿。 |
| `modules/模块0_核适配层/startup_ui/app.py`（叶改） | 自动识别 schema（`--schema auto|bringup|runtime`）；runtime headless replay/live；**bringup 路径零改动**。 |
| startup_ui tests（叶新增） | `runtime_fixtures/test_runtime_events/test_runtime_engine/test_runtime_redgreen/test_app_runtime_routing`。 |

## 二、按钮如何单飞

- renderer 只发 **一次** `ensure({trigger:'click'})`；单飞 key = `appInstanceId + configFingerprint` 由主进程 `EurekaRuntimeManager` 持有（P1）。
- 已核实主进程：同 key 已有 operation 时 `click` 只置 `activationRequested`、提升优先级、合并 waiter（`EurekaRuntimeManager.ts` `ensureEurekaRuntime` 477–521）；`retry` 对 failed/blocked 重建。
- renderer 侧 `appInstanceId` 用 per-profile 稳定 id（localStorage），`configFingerprint` 由 provider/model/agentId 投影；**P3 预热触发须用同一 `appInstanceId`** 才能与点击合并（见残余 R2）。

## 三、3.15s 起算

- 常量不变：`900(ARCS_ENTERED) + 1200(MIN_BREATH) + 1050(ARRIVE_SETTLE) = 3150ms`。
- `enter()`：click → `engaging`（立即；冷启动持续到 ready，弧呼吸，不假快）→ `engage()` resolve（=`eureka_ready`）→ `readyAt` → `buildEnterPlan(readyAt)` 等 2100ms → `arriving` → 1050ms → `idle`。**不从 click 起算**。

## 四、prewarm indicator

- `data-prewarm ∈ {idle,prewarming,prewarmed,degraded,blocked}`，由 `eurekaRuntime.status` 只读轮询派生：`prewarming→prewarming`；`prewarmed/ready→prewarmed`；`degraded/failed→degraded`；`blocked→blocked`；`engaging→保持`；`idle/cancelled→idle`。
- 不写 `MadokaPhase`、不锁按钮（`locked = phase !== 'idle'`）、不播到达演出。

## 五、演出事件对账（startup_ui）

- 只读消费 `eureka-runtime-event/v0.1`；seq 严格 +1，异常 → `UNDECIDABLE` 冻结不绿关。
- `READY` 唯一 = `event=eureka_ready & status=ok`；`prewarm_done`/`chatbox_ready`/端口监听/`API listening`/`RC=0`/`phase=idle`/动画 均不产生 READY。
- CLI 端到端（replay）：`build_ok_runtime` → `state=READY, ready=true, last_seq=14`；`build_prewarm_only` → `state=PREWARMED, ready=false, last_seq=9`。

## 六、测试 / 红先证 / 回归

| 套件 | 命令 | 结果 |
|---|---|---|
| renderer 纯逻辑（受影响） | `vitest run --project renderer .../madokaSwitch.wp6.test.ts .../madokaP4.test.ts` | **28 passed**（wp6 14 + P4 14；含 WP6 既有锚点/单一写者约束） |
| startup_ui 全量 | `python run_all.py`（`startup_ui/tests`） | **107 passed**（原 57 + 新 50，零回归） |
| tsgo web typecheck | `tsgo --noEmit -p tsconfig.web.json --composite false` | 本波文件 **0 error**；仅 4 条既有无关错误（`traceAggregator.ts:308` + 3 个 `*.f702.test.tsx`） |

**红先证（两跑制，真实源码反事实变异后还原）**：

1. renderer：`derivePrewarmIndicator` 的 `case 'blocked'` 改成 `return 'prewarmed'` → **RED**：`AssertionError: expected 'prewarmed' to be 'blocked'`（`T1`，1 failed / 12 passed）；还原 → **28 passed**。
2. startup_ui：`runtime_engine` 的 `snap.state = PREWARMED` 改 `READY` → **RED**：`test_prewarm_done_is_not_ready` / `test_port_api_listening_rc_idle_never_ready` / `test_display_adapter_prewarmed_not_closing` **3 failed**（`assert 'READY_CLOSING' == 'RUNNING'` 等）；还原 → **107 passed**。

⇒ 「prewarm_done=ready / 端口·API·RC=0·phase=idle=ready」判据非恒真，确实能红。

## 七、剩余风险 / 未闭合

1. **真实 live 点击烟测未跑**（资源/协作窗口；dev-307 已停但不抢共享面）。代码路径经单测/类型/CLI replay 验证；真机 `eureka_ready`（governance handshake + 首 prompt）需 P5/人类活测。
2. **appInstanceId 合并契约**：P3 预热触发须与 renderer 共享同一 `appInstanceId`（当前 main 无「获取 renderer 实例 id」IPC，本波禁写 main）。未对齐则预热与点击可能不合并（会各自 operation，但不双起物理核桥由 provider 保证）。
3. **P3 预热触发/`EUREKA_LAZY_RUNTIME=1` 未落地**：默认 lazy 关闭 → renderer 走 legacy rollback（保产品可用）；协调器真正接管按钮需 P3 打开开关。本波保留 §12 回退语义。
4. **旧 configHash=prewarmed**：config 失效在 main `invalidateOtherKeys` 处理（renderer 侧 `data-prewarm` 只是事实投影）；未在 renderer 单测覆盖（属 P1 owner）。
5. **startup_ui 窗口 GUI 未跑**（无显示环境）：仅 headless replay + display adapter 单测；runtime live tail 未联真实栈。
6. tsgo 4 条既有无关类型错误（非本波引入，未修）。

## 八、证据路径

- 契约：`test_reports/f43/p4/GROUP_CONTRACT.md`
- 渲染测试：`cherry-studio-v1.9/src/renderer/src/components/Eureka/__tests__/madokaP4.test.ts`
- 演出报告：`test_reports/f43/p4/STARTUP_UI_REPORT.md`；测试 `modules/模块0_核适配层/startup_ui/tests/**`
- CLI replay：`test_reports/f43/p4/_runtime_ok.jsonl` → `_obs_ok.json`；`_runtime_prewarm_only.jsonl` → `_obs_prewarm.json`
- typecheck 日志：`test_reports/f43/p4/_tsgo_web.log`
- 红先证备份：`test_reports/f43/p4/_backup/*.green`
- 变更档：`.trae/documents/20261203_模块0_f43P4按钮动画适配.md`
