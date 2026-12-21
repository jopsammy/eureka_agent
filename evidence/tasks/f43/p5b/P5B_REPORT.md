# f43 P5b · click→eureka_ready 真机 E2E + 测试专用 CDP + 单飞键对齐 + 分段测量

> 执行：f43 P5b 中层组 lead（主线程内联；回归子代理 `ses_dc6a3fb79ffeA6huJLA6ehp0Gw`，只跑测试）。
> 依据：`EXECUTION_GUIDE.md` §8/§9/§11；前置 P5 `test_reports/f43/p5/P5_REPORT.md`。
> 变更档：`.trae/documents/20261203_模块0_f43P5b点击E2E与键对齐.md`（已完成）。
> 三值（整体）：**已闭合（P5b 范围）**——click→eureka_ready 真机 21/21 PASS；键对齐红先证；首 prompt 真实契约修复；UI live 截图；Step2/端到端 n=21 统计；回归全绿。未闭合残差见 §九。

## 〇、召回、四锚、写面

- 强制召回（skill 工具显式调用）：`G0-zero-mask-meta-discipline-ritual`（中层）、`popper-sword-coding`、`X4-kongming-spec-forge`。
- 四锚已读（`D:\eureka_agent\.trae\specs\f43-startup-runtime\`，2026-12-03）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `EXECUTION_GUIDE.md` + P5 报告。
- 写面：`src/main/index.ts`、`EurekaRuntimeManager.ts`、`src/preload/index.ts`、`useMadokaMode.ts`、`test_reports/f43/p5b/**`、变更档。**未写** `public/**`、`.eureka/**`、`.trae/rules/**`、`AGENTS.md`、`current-note.md`；**未改** `start_dev.py`（env 继承已足够）。
- 资源纪律：共享核 23336(pid 25248)/桥 8770(pid 26840) **全程存活、未杀**；单栈串行；avail≥6144MB；自起实例按自身 PID/tag 精确清理。

## 一、测试专用 CDP 门（已闭合）

- 根因：prebuilt（`NODE_ENV=production`，`isDev=false`）下 `index.ts` 仅 `isDev` 开 CDP，且 `publishRuntimePorts` 在 production 早退 → 无法外部驱动按钮。
- 修复：新增 env `EUREKA_E2E_CDP=1`——非 dev 也 `appendSwitch('remote-debugging-port')` 并落 runtime_ports；`isDev` 语义不变，**生产默认仍关**。
- live 验证：prebuilt 启动后 `GET :9333/json/version` 达；CDP `Runtime.evaluate` 真点击左上角按钮成功。

## 二、单飞键对齐（红先证，已闭合）

- 根因（P4 R2）：prewarm 由主进程以 `appInstanceId=env.EUREKA_RUNTIME_TAG||app-<pid>` + `fingerprint=[kernel,bridge,target,version]`；click 由 renderer 以 localStorage UUID + `['prokaryon',agentId,...providers]`。key 恒不等 → 点击另开 operation。
- 修复（主进程权威）：
  - `EurekaRuntimeManager`：`resolveRuntimeIdentity(env)` / `canonicalizeEnsureOptions(opts,env)` / `identity()`；`ensure` IPC 入口归一化；新增 `eureka-runtime:identity` 通道。
  - `index.ts` prewarm 改用 `eurekaRuntimeManager.identity()`。
  - `preload` 暴露 `eurekaRuntime.identity()`；`useMadokaMode` 状态轮询改无参 `status()`（读最新 operation，避免 renderer 自算 id 漂移）。
- **红先证（两跑制）**：反事实变异 `canonicalizeEnsureOptions` 原样返回 → `AssertionError: expected 'app-999' to be 'renderer-uuid'` / `'op_1' to be 'op_2'` / `'app-1' to be 'dev-320'`（3 failed）；还原 → **15/15 GREEN**（4 新增键对齐用例）。
- live 合并证据：每 run 恰 5×`prewarm_step` + 1×`prewarm_done` + `eureka_engage_started(prewarm=complete)`，**无第二次 prewarm**；click→ready ~0.25s（不可能重预热）→ 同一 operation。

## 三、首 prompt 真实契约修复（P5 单元桩漏 live，已闭合）

- 现象：live click 链走到 `activation ok` 后 `create session HTTP 502` → `eureka_error degraded`。
- 根因（file:line）：`POST /api/session` body=`{}` → 桥转发核 `POST /session` → 核 400 `{"code":"EUREKA_BAD_REQUEST","message":"agent 缺失","details":{"field":"agent"}}` → 桥包 502。核 `session/execution.py:create_session` 要求 `agent` + `model:{provider,model_id}`；P5 单测用 mock fetch 恒 2xx，未 live 取证。
- 修复：`probeFirstPrompt` 发 `{agent:'eureka', model:{provider:<env EUREKA_KERNEL_DEFAULT_MODEL 拆分, 缺省 deepseek>, model_id:<缺省 deepseek-flash>}}`；prompt body 保持 `{prompt:{text}}`（核接受）。
- live 验证：桥日志 `POST /api/session HTTP/1.1" 200` + `POST /api/session/<sid>/prompt HTTP/1.1" 200`（每 run 各一条）；`eureka_ready` detail=`eureka ready (handshake + first prompt accepted)`。

## 四、真机 E2E（prebuilt + `EUREKA_LAZY_RUNTIME=1`，21/21 PASS）

链路：`start_dev --target chatbox --renderer prebuilt` → `chatbox_ready`（~8-10s）→ 自动 prewarm（attach 共享核 23336/桥 8770）→ CDP 点击左上角 Madoka 开关 → `eureka_engage_started` → `eureka_step`(activation/governance) → **`eureka_ready`**（governance handshake + 首 prompt accepted）→ `eureka_hydrated`。

- 每 run：14 个主进程 runtime 事件，`seq` 1..14 连续、单 `run_id`；key/status 一致。
- 未假绿：ready 只由主进程在 handshake+firstPrompt 双真后发出（`RuntimeEngageProviders` 硬化；provider 任一失败→degraded，manager 不 ready）。
- 环境注（诚实）：prebuilt `config.ts` 仅 `isDev||isSelfIteration()` 重定向 userData。若沿用真实 userData，上一 run engage 后持久化 `#/agents`，下次启动在该路由触发 `renderer-interactive-blocked(reason=longtask-blocking)`（首屏卡死）。E2E 采用 **`EUREKA_SELF_ITERATION=1` + 每 run 独立 `EUREKA_DEV_USER_DATA`**（run 后清理；含 `.eureka-self-iteration/<tag>`，已清 264MB），使启动回到 home、确定复现；**不改产品默认**、**不删用户真实 userData**。构建期并发支线改动无关 renderer 源，故 `EUREKA_PREBUILT_STALENESS=warn`（已核 out/main 含 `EUREKA_E2E_CDP`、out/preload 含 `eureka-runtime:identity`）。

## 五、启动演出 GUI live（truth，无假绿）

- `startup_ui`（pythonw，Tk 窗口 class=`TkTopLevel`，title `Eureka Agent · 启动中`）以 `--events <主进程 runtime jsonl>` 实时消费真实事件。
- 截图（按 startup_ui pid 精确抓取）：
  - `runs/p5b-ui6/startup_ui_prewarm.png`：chatbox 首屏可用 + 预热·内核/事件桥/API/模型/Agent（全 ✓）。
  - `runs/p5b-ui6/startup_ui_ready.png`：+ 激活·Agent / 激活·治理握手 / **eureka 就绪**。
- seq 对账：`runtime/ui/observation.json` → `state=READY_CLOSING`、`snapshot.last_seq=14`（== 主 runtime seq 1..14 连续）；显示序列由事件驱动，无预设动画。
- 就绪后 §8 顺延：`useMadokaMode` 仍 `buildEnterPlan(readyAt)`（ready 起算 900+1200）→ `arrive 1050`（≈3.15s 自 ready，不从 click）；该函数由 `madokaP4` 单测锁定（28/28）。live ready 截图在 ready+0.4s 取得。

## 六、分段测量（§9；真实模型 deepseek-flash/共享核桥 attach；失败单列）

> 口径：每样本独立 prebuilt 启动（fresh userData，单栈串行）。Step1/预热**沿用 P5**，不重复、不冒充。Step2 计时 = CDP 派发 click 时刻 → `eureka_ready.ts`；端到端 = harness spawn start_dev 时刻 → `eureka_ready.ts`。

| 段 | n | PASS | FAIL | p50 | p95 | mean/std | bootstrap 95% CI(median) | min/max |
|---|---|---|---|---|---|---|---|---|
| **Step 2 click→eureka_ready** | 21 | 21 | 0 | **248 ms** | **369 ms** | 265.0 / 73.2 | **[230, 261] ms** | 201 / 528 ms |
| **端到端 launcher→eureka_ready** | 21 | 21 | 0 | **9744 ms** | **10783 ms** | 9857.4 / 540.7 | **[9660, 10219] ms** | 8805 / 10959 ms |

- 失败：**0**（该 21 样本批）。每样本 `seq_contiguous=true`、`event_count=14`。
- 早期 UI 试跑 `p5b-ui2/ui3/ui4` 因未修复的 `#/agents` 首屏 `longtask-blocking` 失败（环境工件，见 §四注），不计入统计；修复 harness 后 21/21 全 PASS。
- 对照：P5 Step1 launcher→chatbox p50 6747/p95 9053ms（沿用）；本批端到端因此约为 Step1 + prewarm(~56ms) + click→ready(~0.25s) + 富余。

## 七、回归 / 类型 / 默认（子代理执行，证据 `p5b/regression/**`）

| 套件 | 命令/项目 | 结果 |
|---|---|---|
| renderer 纯逻辑 | vitest `renderer` project（madokaSwitch.wp6 + madokaP4） | **28/28 passed** |
| startup_ui 全量 | `modules\模块0_核适配层\startup_ui\tests\run_all.py` | **107/107 passed** |
| manager 单测 | vitest `main`（EurekaRuntimeManager.test.ts，含 4 新增键对齐用例） | **15/15 passed** |
| start_dev 套件 | `test_reports/f43/robustness/{test_f43_ports_unit,test_f43_adversarial_ports}.py` + `bringup/test_f43_bringup.py`（P5 同源独立 oracle 脚本） | **3/3 overall PASS** |

- 类型：`tsgo -p tsconfig.node.json` 仅既有无关 `idepanel/traceAggregator.ts:308` TS2322（非本波）；本波改动文件 0 error。`tsconfig.web.json` 仅既有 f702/trace 无关错误。
- **默认不变**：`EUREKA_LAZY_RUNTIME` 缺省关闭 → manager `blocked(lazy_runtime_disabled)` 零副作用（单测覆盖）；CDP 仅 `EUREKA_E2E_CDP=1` 开；`start_dev.py` 未改 → `resolve_target(None)=full` 不变；`electron.vite.config.ts` 未动。
- **HMR**：配置未改；本波仅 `.ts`（hook/preload/manager/index）改动，按项目既有语义为整页重载；**未另跑 live HMR 重载活测**（与 P5 同口径，如实登记）。

## 八、证据路径

- 报告/统计：`test_reports/f43/p5b/P5B_REPORT.md`、`STEP2_STATS.json`（n=21 合并）、`STEP2_STATS_B.json`、`STEP2_STATS_B` 原始批。
- 单测红先证：`p5b/unit_manager.log`（GREEN）、`p5b/unit_manager_RED.log`（RED 3 failed）。
- 构建：`p5b/build_p5b2.log`；标记核验（out/main 含 `EUREKA_E2E_CDP`，out/preload 含 `eureka-runtime:identity`）。
- 真机 run：`p5b/runs/p5b-m0..m20/`（每 run `result.json` + `runtime/*.jsonl`）；UI：`p5b/runs/p5b-ui6/{startup_ui_prewarm.png,startup_ui_ready.png,runtime/ui/observation.json}`。
- 契约探针：`p5b/probe_session_create.txt`（`{}`→400/带 agent+model→200）、`p5b/probe_prompt.txt`（`{prompt:{text}}`→200；`{text}`→400）。
- 回归：`p5b/regression/{renderer,startup_ui,manager,startdev_*.log,*.case_result.json}`。
- 变更档：`.trae/documents/20261203_模块0_f43P5b点击E2E与键对齐.md`。

## 九、未闭合 / 残留风险（显式）

1. **首屏路由工件**：prebuilt 下 engage 后持久化 `#/agents`，下次启动该路由 `longtask-blocking` 阻塞首屏——是产品级启动缺陷（`/agents` 同步重载 12MB `useAgentClient` + blackbox host），本波用 E2E 隔离 userData 绕过，**非产品修复**；建议另案（首屏在 /agents 的诚实探针/懒加载）。
2. **`blackbox:panelVisibility` 无 handler** 日志（prebuilt）——既有问题，非本波引入，未整理。
3. **E2E 用了 `EUREKA_SELF_ITERATION=1`** 以启用 per-run userData；这是测试编排手段，产品默认不受影响；若未来在 base 9653/offset 需并行，注意自迭代目录清理（本波已清）。
4. **HMR live 重载活测未跑**（`.ts` 语义整页重载）；如需可另起 dev 实例补。
5. **Step2 端到端 n=21**（非尾部 n≥100）；对外 SLA 仍需更大样本/跨档。
6. **真实模型**：固定 `deepseek-flash`；首 prompt「被接受」= 桥 create+prompt 200；模型实际推理完成非 ready 判据（按 §4.1）。
7. GN-004 独立观察未发起（主线程按流程决定）。
8. 器械口径：本波 E2E 经 `p5b/e2e_run.py`（run-scoped、代码级 deadline、只清自有 PID/tag）**直跑**，未经 `test_entry_adapter.py` 封装——作为 dev 证据；正式闭合前建议经适配器复跑。

## 十、交接（三段）

- **(1) 工程过程**：召回 3 skill → 读四锚+GUIDE+P5 → 冻结组级契约（CDP 门/键对齐/首 prompt 契约）→ 写变更档 → 代码改动+红先证 → 构建 → 真机 E2E 冒烟（暴露并修复 create 502）→ UI live 截图 → 21 样本测量 → 子代理回归 → 本报告。
- **(2) 交接状态**：P5b 范围 **已闭合**；click→eureka_ready 真机可复现（n=21）；残差见 §九。
- **(3) 最终结果**：CDP 测试门 + 键对齐（红先证）+ 首 prompt 契约修复 + 21/21 真机 ready + UI live 双截图 + Step2 p50 248/p95 369ms、端到端 p50 9744/p95 10783ms + 回归全绿；默认不变、共享核桥存活。
