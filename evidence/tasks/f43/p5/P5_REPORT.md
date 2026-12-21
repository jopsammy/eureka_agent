# f43 P5 · 集成验收 + 分段测量（bridge pid 修复 / prewarm 联调 / 演出 truth / §9 测量）

> 执行：f43 P5 中层组 lead（主线程内联；未通过 task 工具拉起子代理，不编造 actual agent id）。
> 依据：`EXECUTION_GUIDE.md` §9/§11；前置 P3 `../p3/P3_REPORT.md`、P4 `../p4/P4_REPORT.md`、P3b `../p3b/{P3B_REPORT.md,PREBUILT_STEP1.md}`、P2a/P2b、P1。
> 变更档：`.trae/documents/20261203_模块0_f43P5集成验收与分段测量.md`。
> 三值（整体）：**部分闭合** —— bridge pid 契约修复 + prewarm 联调（21/21 prewarm_done）+ Step1/预热测量已闭合；**click→eureka_ready 真实 UI 活测 BLOCKED**（prebuilt 无 CDP / dev 启动窗口），provider 就绪语义已红先证（unit）；packaged prewarm、operation 合并仍 residual。

## 〇、召回、四锚、写面

- 强制召回（skill 工具显式调用）：`G0-zero-mask-meta-discipline-ritual`（中层）、`popper-sword-coding`、`X4-kongming-spec-forge`。
- 四锚已读（`D:\eureka_agent\.trae\specs\f43-startup-runtime\`，2026-12-03）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `EXECUTION_GUIDE.md` + P1/P2/P3/P3b/P4 报告 + P0 `EVENT_CONTRACT.md`。
- 写面：`BridgeRuntimeProvider.ts`、`EurekaRuntimeManager.ts`（P5 新增 provider 工厂）、`src/main/index.ts`（activation/governance 真实 deps 接线）、`test_reports/f43/p5/**`、变更档。**未写** `public/**`、`.eureka/**`、`.trae/rules/**`、`AGENTS.md`、`current-note.md`、renderer。
- 资源纪律：dev-265（offset 265，pid 6780）在飞——**未触碰**；共享核 25248 / 共享桥 26840 **全程存活**；本实例（offset 0 / dev-default）按自身 PID/tag 精确清理。自起实例已清零（仅剩 dev-265）。

## 一、bridge health pid 契约修复（已闭合，红先证）

### 根因（file:line）
- 桥 `/healthz` 是 opencode 风格信封 `{"data":{pid,...}}`：`_handle_healthz` 构造 `payload={pid,...}`（`u0_http_bridge.py:8696-8700`），`_send_success` → `_send_json(200,{"data":result})`（`u0_http_bridge.py:7006`）。实测 8770：`data.pid=26840`，顶层无 `pid`，`data.b7.pid=24872`（b7 worker，**不可误采**）。
- 旧 provider 读顶层 `body.pid`（`BridgeRuntimeProvider.ts:424`）→ 恒 undefined → `bridge_unhealthy` → P3 预热 `bridge fail`。

### 修复
- 新增 `resolveHealthPid()`：优先 `body.data.pid`，回退顶层 `body.pid`（向后兼容），两者皆无 → 不健康（fail-closed）；**不读** `data.b7.pid`。共享桥只 attach 不 kill（不变）。

### 红先证（两跑制）
- 单测新增 4 例（`BridgeRuntimeProvider.test.ts`）：信封 `{data:{pid}}`+sidecar 一致→attach；旧顶层 `{pid}`→attach；`data.pid≠sidecar`（即使 `b7.pid` 命中）→failed（防误采）；仅 `data.b7.pid`→不健康。
- **RED**：反事实变异 `resolveHealthPid` 只读 `body.pid` → `AssertionError: expected 'failed' to be 'ok'`（信封用例，1 failed/13 passed）；还原 → **14/14 GREEN**。
- **live 验证**：`prewarm_step bridge ok` `bridge attach http://127.0.0.1:8770 (sidecar)`，21/21 样本全 ok（duration p50 20 / p95 37ms），共享桥 26840 前后存活、未被 kill。

## 二、activation / governance 真实 provider（unit 红先证；live 待独立环境）

- `EurekaRuntimeManager.ts` 新增可注入工厂：`createActivationRuntimeProvider`（延后服务就绪 + 解析 eureka agent，回填 `agentId`；缺 agent→degraded）、`createGovernanceRuntimeProvider`（handshake + firstPrompt **双真**才 `ok` 并显式置 `handshake/firstPromptAccepted=true`；任一失败→degraded，manager 再硬化，**绝不假 ready**）。
- `index.ts` 真实 deps：activation 走 `runDeferredRuntimeServices` + `agentService.listAgents`（bootstrap 已 `initEurekaAgentRow`）；handshake 读桥 `/api/madoka/state` 的单一状态源 `enabled===true`；firstPrompt 经桥 `POST /api/session` + `/api/session/:sid/prompt` 真实受理（2xx）。
- **红先证**（`RuntimeEngageProviders.test.ts`，8 例）：handshake 失败→degraded 且不触 firstPrompt；firstPrompt 拒绝→degraded；双真→ok+flags；manager 接入后「双真→ready / 拒绝→非 ready」。
  - **RED**：变异忽略 `hs.ok` → `AssertionError: expected 'ok' to be 'degraded'`（1 failed）；还原 → 8/8 GREEN。
- 既有 manager 回归 15/15 无损（新增工厂不改默认 `createUnavailableProviders` 链路）。

## 三、P3+P4 联调（prebuilt + `EUREKA_LAZY_RUNTIME=1`，attach 共享核/桥）

- 重建 prebuilt（含 main 改动）：`electron-vite build` rc=0 / 19.89s，`out/renderer/index.html` fresh（staleness `real_out=fresh`）。
- **prewarm live（21/21 PASS，prewarm_done）**：launcher → `chatbox_ready` → 自动 prewarm：
  - `prewarm_step kernel ok`（attach 23336）/ `bridge ok`（attach 8770，pid 修复生效）/ `api ok` / `models ok` / `agent ok`（agents=1）→ `prewarm_done`。
  - 事件 seq 连续、单 run_id、terminal 收口；外部 PID（25248/26840/6780）前后存活。
- **合并语义**：预 warm 与 click 由 `EurekaRuntimeManager` 单飞 key=`appInstanceId+configFingerprint` 持有；但 **renderer 与 main 的 appInstanceId/fingerprint 当前不一致**（P4 §七-2 residual），点击预计另开 operation（物理核/桥由 provider attach 保证不双起）。**未强行改 renderer（不在 P5 写面）**。
- **click→eureka_ready 真实 UI 活测：BLOCKED（如实，不假绿）**：
  - prebuilt（production）无 CDP（`index.ts:136` isDev 门控）→ 无法外部驱动按钮；
  - dev chatbox 可 CDP，但实测首屏 `chatbox_ready≈79s`，prewarm+click+清理叠加超出 ≤120s 单案 / ≤300s 整轮安全窗；一次尝试超 300s 被停（仅按本实例 PID 清理，dev-265/共享面未受影响），主进程 prewarm 事件未在窗内落盘。
  - 结论：真实 `eureka_ready`（handshake+首 prompt）**未在本次窗口达成**，provider 就绪语义仅 unit 级红先证；不写成 ready。

## 四、启动演出 GUI live（truth，无假绿）

- `startup_ui` 运行时 schema 消费真实 prewarm JSONL（`p5prewarm@...jsonl`，9 事件）：
  - headless replay 观测：`state=PREWARMED`、`ready=false`、`chatbox_ready=true(seq=2)`、prewarm 5 步 seq=4..8、`last_seq=9`、`anomalies=[]`。
  - **正确不假绿**：无 `eureka_ready` 即 `ready=false`（显示 hold `预热完成，尚未 eureka_ready`）。
- `startup_ui` 全量 107/107 passed（原 57 + 新 50，零回归）。
- 真实窗口视觉（弹窗观感）在本非交互上下文**当前不可判定**（未拉可见窗口做截图；P4 已证 display adapter + live/replay 路由）。

## 五、分段测量（§9；真实 provider/模型；失败单列；不混均值）

### Step 1（launcher → chatbox_ready；prebuilt；**真实启动时钟**，取 start_dev runtime `chatbox_ready.elapsed_ms`）
| n | PASS | FAIL | p50 | p95 | mean/std | bootstrap 95% CI(median) | min/max |
|---|---|---|---|---|---|---|---|
| **21** | 21 | 0 | **6747 ms** | **9053 ms** | 7089.0 / 908.1 | **[6450, 7375] ms** | 5769 / 9414 ms |

> 对照：P3b 二证据源 n=25 p50 6837/p95 7239；P3 官方 n=25 p50 5517/p95 6628（同口径族，主进程小改影响有限）。**Step1 目标 ≤20s 已满足。**

### 预热（chatbox_ready → prewarm_done；记录每步 duration）
| 段 | n | p50 | p95 |
|---|---|---|---|
| prewarm 总耗时（5 步求和） | 21 | **55 ms** | **109 ms** |
| kernel（attach） | 21 | 32 ms | 64 ms |
| bridge（attach，pid 修复） | 21 | 20 ms | 37 ms |
| api / models / agent | 21 | ≈0–3 ms | — |

> 预热为 attach 快路径（共享核/桥已 live）；degraded/skipped 样本 0。

### Step 2（click → eureka_ready）与端到端（launcher → eureka_ready）
- **BLOCKED / UNDECIDABLE（n=0）**：见 §三（prebuilt 无 CDP / dev 启动窗超限）。**不拿 Step1 冒充端到端**；provider 就绪语义见 §二 unit 红先证。

## 六、回归 / 类型 / 默认

| 套件 | 结果 |
|---|---|
| renderer 纯逻辑（madokaSwitch.wp6 + madokaP4） | **28/28 passed** |
| startup_ui 全量（`run_all.py`） | **107/107 passed** |
| start_dev 套件（ports unit / adversarial ports / bringup） | **3/3 overall PASS** |
| `py_compile start_dev.py` | OK |
| `tsgo --noEmit -p tsconfig.node.json` | 新增/修改文件 0 error；仅既有无关 `idepanel/traceAggregator.ts:308` TS2322（residual） |
| manager 既有单测（P1） | 15/15 passed（无回归） |
| HMR | `electron.vite.config.ts` 未改；renderer dev 路径未触碰 → HMR 语义不变（未跑重载活测） |

- **默认不变**：`resolve_target(None)='full'`、`resolve_renderer(None)='dev'`；`EUREKA_LAZY_RUNTIME` 缺省关闭 → 主进程立即启动服务、manager 不介入；新增 provider 仅注入 lazy 分支（`EUREKA_LAZY_RUNTIME=1`），且 `EUREKA_KERNEL/BRIDGE_ON_DEMAND=0`、`EUREKA_PREWARM=0` 回退保留。

## 七、剩余风险 / 未闭合（显式）

1. **click→eureka_ready 真实 UI**：BLOCKED（prebuilt 无 CDP；dev 首屏 ~79s + 安全窗）。需独立隔离核/桥 + 更长窗口或为 prebuilt 提供受控 CDP 旁路（架构取舍，呈裁）。
2. **operation 合并**：main 预热 appInstanceId/fingerprint 与 renderer 不一致 → 点击预计另开 operation（不双起物理进程，但不满足「合并同一 operation」），需 renderer 侧暴露身份/指纹（P4 R2 residual，超出 P5 写面）。
3. **governance 真实链路**（madoka enable / first prompt 命中真实模型）仅在 unit 红先证；未在 live 达到 ready。firstPrompt 会建会话并触发真实模型（共享核），须隔离环境/协调后再跑。
4. **packaged prewarm**：F7 未审计，仍 `blocked`（未真跑）。
5. **Step2/端到端统计**：n=0（BLOCKED），未产出 p50/p95/CI。
6. GN-004 独立观察未发起（主线程按流程决定）。
7. **器械口径**：本波 Step1/预热测量与 live 联调经 `p5/{test_p5_integration,run_batch}.py` 直跑（run-scoped、代码级 deadline、只清自有 PID）；**未经 `test_entry_adapter.py` 封装**——作为 dev 证据，正式闭合前建议经适配器复跑。

## 八、证据路径

- 代码：`cherry-studio-v1.9/src/main/services/BridgeRuntimeProvider.ts`（`resolveHealthPid`）、`EurekaRuntimeManager.ts`（`createActivationRuntimeProvider`/`createGovernanceRuntimeProvider`）、`src/main/index.ts`（真实 deps 接线）。
- 单测：`src/main/services/__tests__/BridgeRuntimeProvider.test.ts`、`RuntimeEngageProviders.test.ts`。
- 构建：`p5/build_p5.json`、`p5/build_p5.log`。
- **Step1/预热统计**：`p5/STEP1_LAUNCHER_STATS.json`（n=21，真实启动时钟）、`p5/STEP1_PREWARM_STATS.json`（main 内 elapsed + 预热）、`p5/batch{1,2,3}.json`、`p5/batch_runs/*/case_result.json`。
- prewarm live：`p5/live_prewarm/case_result.json` + `p5/live_prewarm/runtime/*.jsonl`。
- click 尝试（BLOCKED）：`p5/live_click/runtime/*.jsonl`（dev 首屏 78997ms；主进程 prewarm 未在窗内落盘）。
- 演出 truth：`p5/ui_observe_prewarm.json`（PREWARMED / ready=false / seq 对账）。
- 变更档：`.trae/documents/20261203_模块0_f43P5集成验收与分段测量.md`。
