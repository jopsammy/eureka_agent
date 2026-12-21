# f43 启动运行时 · 权威执行线程指导文档

> **读者**：隔壁负责落地的权威执行线程（实现 owner）。**你不是**协商线程；本文是父中层在 lelouch-a / schneizel-b 四轮协商后的收敛稿。
> **状态**：DRAFT，供执行；**不是闭合声明**。文中 `[V]` 项须人类裁决；`当前不可判定` 项不得当事实用。
> **日期**：2026-12-02。
> **关联锚点**：`.trae/specs/f43-startup-runtime/{spec,topology,tasks,checklist,note}.md`；证据 `test_reports/f43/**`。
> **一句话目标**：把「一次性全栈启动」改为「chatbox 先可用 + 主进程唯一运行时协调器按需/预热 eureka + 左上角按钮完整承担 Madoka 唤起语义 + 演出只表达真实状态」。

---

## 0. 人类四条意图（逐字，最高优先级）

1. **分裂开两步测量启动时间**，但仍然进一步无所不用其极地优化启动速度，尽最大努力去优化加速。
2. **启动后（不管是打包后还是 py 还是 bat）均开始预热**。
3. **让左上角按钮完整符合人类意图，完整承担包括核桥唤起的语义**。
4. **根据人类意图，对启动演出动画进行适配顺延调整**。

> 不可让渡：不得用「窗口出现 / 进程存在 / 动画结束 / RC=0 / `phase=idle`」冒充 `eureka_ready`；不得把等待藏起来冒充消除等待；不得在未测前把 chatbox 20s 或 packaged cold 数字写成结论。

---

## 1. 不变量（实现期不得违反）

| # | 不变量 |
|---|---|
| J1 | **chatbox 不依赖核/桥**：`chatbox_ready` 不得要求 kernel/bridge/HSG/GES/CUI 就绪。 |
| J2 | **eureka_ready 只由主进程运行时协调器裁决**：治理 handshake + 首 prompt 被接受；动画/探针/端口监听都不能单独判 ready。 |
| J3 | **单一 owner**：预热与按钮点击必须汇入同一个 `ensureEurekaRuntime` operation；单飞、幂等；不得双起。 |
| J4 | **物理进程 owner 唯一**：kernel 由 `OpenCodeKernelManager`（+ prokaryon provider）拥有；bridge 由 `BridgeProcessManager` 拥有；其他层只 attach/调用。 |
| J5 | **不杀他人资源**：只清理由本 manager 记录且 PID/cmdline/configHash 核验通过的自有进程；共享核/桥只 attach，不 kill。 |
| J6 | **不假绿**：预热未完成、资源门阻断、打包运行时缺失、模型空、桥降级，都必须如实显示 `degraded/blocked`，不得 resolve 为 `ready`。 |
| J7 | **dev / packaged 同一套代码路径**：差异只在 provider 的「如何启动」；不允许 bat/py/打包三套 owner。 |
| J8 | **回滚可一步到位**：所有新行为都有 env 开关，能回到当前「一步全栈」行为。 |

---

## 2. 事实基线（执行前先核对；标三值）

| # | 事实 | 证据 | 三值 |
|---|---|---|---|
| F1 | 左上角按钮链：`useMadokaMode.enter` → `useEurekaEngage.engage`：Git Bash → `kernel.ensureReady()` → API Server → 模型 → eureka agent → 激活。 | `useMadokaMode.ts` enter；`useEurekaEngage.ts` engage | 已证实 |
| F2 | prokaryon 下 `kernel.ensureReady()` 是 **skip 门**，不 spawn/attach/探测。 | `OpenCodeKernelManager.ts:334` `skipForProkaryonBackend` | 已证实 |
| F3 | 桥不在 engage 链；dev 主进程不代管桥（`index.ts:249 if (app.isPackaged)`）；dev 桥由 `start_dev.py` 起（`:5273`）；打包版由主进程 boot 起。 | `BridgeProcessManager.ts:32-52`；`index.ts:247-250`；`start_dev.py:5273` | 已证实 |
| F4 | `start_dev.py` 无条件先起 kernel（`:5147+`）→ bridge（`:5273`）→ dev（`:5525`）；HSG 在 dev 之后。 | `start_dev.py` | 已证实 |
| F5 | 产品默认 `madokaEnabled=false`（chatbox）；chatbox 走 provider 直连。 | settings 默认；`MadokaSwitch` 两态 | 已证实 |
| F6 | 现有 S1/S4/S5 的 warm/cold 是「chatbox shell + eureka 全栈」混合数，未拆两段。 | `test_reports/f43/speed/*` | 已证实 |
| F7 | 打包运行时是否包含 Python / kernel / bridge 所需模块：**未审计**。 | `electron-builder.yml`；F44-E packaging defer | **当前不可判定** |
| F8 | 点击视觉转场约 3.15s（900+1200+1050）。 | `useMadokaMode.ts` 常量 | 已证实 |

> 执行线程第一步必须把 F7 变成可判定：列出打包物清单，确认 `python`、`modules/模块0_核适配层`、`modules/模块i_EurekaProkaryon`、sidecar 路径是否进包。**未确认前，packaged 预热只能报 `blocked`，不得假装成功。**

---

## 3. Owner 矩阵（必须逐项落地）

| 面 | owner | 职责 | 禁止 |
|---|---|---|---|
| 用户意图 | 左上角 `MadokaSwitch` / `useMadokaMode` | 翻转 chatbox/eureka；点击请求 `ensureEurekaRuntime({trigger:'click'})`；展示真实状态 | renderer 自己 spawn 核/桥；自己判 ready |
| 工作流 | 主进程 **`EurekaRuntimeManager`**（新） | 单飞、状态机、预热/点击合并、资源门、事件、失败/取消 | 被 bat/py/start_dev 绕过；双份 operation |
| kernel 物理进程 | `OpenCodeKernelManager` + prokaryon provider | 真实 start/attach/probe；写 sidecar；健康核验 | 使用 prokaryon skip 当启动；回落 4096 |
| bridge 物理进程 | `BridgeProcessManager` | on-demand start/attach；sidecar 权威；owned 标记 | dev 由 start_dev 私自起（迁移期可回退）；杀共享桥 |
| 启动入口 | bat / py / packaged main | 只起 chatbox；`chatbox_ready` 后触发预热 | 在 chatbox 前 eager 起核/桥/HSG |
| 观测/演出 | bringup emitter + 启动 UI + 按钮 indicator | 只消费真实事件；缺事件=UNDECIDABLE | 自编进度；动画完成=ready |

---

## 4. 状态机与事件契约

### 4.1 状态机

```
idle → chatbox_ready
        ├─(prewarm)→ prewarming → prewarmed | prewarm_degraded | prewarm_skipped
        └─(click) → engaging → ready | degraded | blocked | failed
prewarming +(click) → engaging（提升同一 operation 优先级，不新建）
prewarmed +(click) → engaging（快路径）
engaging +(cancel/abort) → cancelled（回 chatbox，不杀已 owned runtime）
```

- `ready` 判据 = kernel live + bridge live + API live + 模型配置已注入 + agent 已确保并激活 + **governance handshake 成功 + 首 prompt 被接受**。
- `degraded` = 可选步失败（如模型空、桥降级）但仍可 chatbox/部分功能；必须显示原因。
- `blocked` = 资源门 / 打包运行时缺失 / 鉴权 / 端口不可用；不得重试到假 ready。
- `cancelled` = 用户取消/abort；已 owned runtime 保留，不杀。

### 4.2 事件契约（JSONL，`eureka-runtime-event/v0.1`）

| 事件 | 触发 | 必填 |
|---|---|---|
| `chatbox_ready` | renderer 首屏可交互（2 帧 rAF + 输入 enabled + 无 longtask） | `ts_main`, `ts_renderer`, `elapsed_ms` |
| `prewarm_started` | 主进程收到 chatbox_ready 并评估资源 | `resource_snapshot` |
| `prewarm_step` | kernel/bridge/api/models/agent/activation 每步 | `step`, `status`, `duration_ms`, `evidence_ref` |
| `prewarm_done` / `prewarm_degraded` / `prewarm_skipped` | 预热终态 | `reason`, `steps` |
| `eureka_engage_started` | 用户点击 | `click_ts`, `prewarm_state` |
| `eureka_step` | 点击链每步 | `step`, `status`, `duration_ms` |
| `eureka_ready` | governance handshake + 首 prompt 接受 | `handshake_ts`, `agent_id`, `evidence_ref` |
| `eureka_hydrated` | 历史/mirror 水位完成 | `not blocking first prompt` |
| `eureka_error` / `eureka_cancelled` | 失败/取消 | `code`, `step`, `retryable` |

字段统一：`run_id`, `seq`（连续）, `phase_id`, `status`（started/ok/fail/skip/degraded）, `detail`, `evidence_ref`, `terminal`。**UI 只读，不补绿。**

---

## 5. `ensureEurekaRuntime` 接口契约（唯一入口）

```ts
type RuntimeTrigger = 'prewarm' | 'click' | 'retry' | 'boot';
type RuntimeState =
  | 'idle' | 'prewarming' | 'prewarmed' | 'engaging'
  | 'ready' | 'degraded' | 'blocked' | 'failed' | 'cancelled';

interface StepResult {
  state: 'pending' | 'running' | 'ok' | 'skipped' | 'degraded' | 'failed';
  startedAt?: number; endedAt?: number; durationMs?: number;
  detail?: string; evidenceRef?: string; errorCode?: string;
}

interface RuntimeHandle {
  operationId: string;
  state: RuntimeState;
  steps: {
    kernel: StepResult; bridge: StepResult; api: StepResult;
    models: StepResult; agent: StepResult; activation: StepResult;
    governance: StepResult;
  };
  handles: { kernelBaseUrl?: string; bridgeBaseUrl?: string; agentId?: string };
  timings: Record<string, number>;
  error?: { code: string; message: string; sack: string; retryable: boolean };
}

ensureEurekaRuntime(opts: {
  trigger: RuntimeTrigger;
  requestId: string;
  appInstanceId: string;
  configFingerprint: string;      // backend/baseUrl/bridgePort/provider+model/agentId
  priority?: 'background' | 'foreground';
  deadlineMs?: number;
  allowColdStart?: boolean;
  abortSignal?: AbortSignal;
}): Promise<RuntimeHandle>;
```

**语义**：
- **单飞**：key = `appInstanceId + configFingerprint`；`prewarm` 与 `click` 合并到同一 `operationId`；`click` 只提升优先级/请求 activation，不开第二份。
- **幂等**：每步 memo；已 ready 直接返回；配置指纹变化只失效 owned 资源，shared attach/reload，不 kill。
- **失败**：`blocked`/`failed`/`degraded` 必须带 `step` + `errorCode` + `retryable`；不得降级 resolve 为 `ready`。
- **取消**：`AbortSignal` 只取消等待/前端，不杀已 owned 进程；下次点击复用。
- **资源门**：`avail≥6144MB`（硬门）、RSS 预算、预热步骤之间 `setImmediate` 让出；chatbox 输入 p95 超阈值即暂停预热。

---

## 6. Kernel / Bridge provider 接线

### 6.1 Kernel（prokaryon 必须真启动，不能 skip）

- 健康检查：`GET {EUREKA_KERNEL_BASE_URL}/healthz` 200 → attach，不 spawn。
- 不健康且 `allowColdStart`：
  - dev：调用与 `u0_kernel_standalone` 同源的启动 helper（hidden、code-level deadline、sidecar）。
  - packaged：调用 f44 runtime bundle / private root 的同一 helper；**打包物缺失 → `blocked`**。
- 写 sidecar、注入 `EUREKA_KERNEL_BASE_URL`；失败 fail-closed，不回落 4096。
- `OpenCodeKernelManager.ensureReady` 保留给 opencode 路径；prokaryon 路径不得再走 skip。

### 6.2 Bridge（dev / packaged 同一 manager）

- 若 sidecar ready → attach，不 spawn。
- 若 `EUREKA_BRIDGE_EXTERNAL=1` 且外部健康 → attach（仅显式外部编排）。
- 否则 → `BridgeProcessManager.spawn()`（dev 用本仓 `python -m 模块0_核适配层.u0_http_bridge`，packaged 用随包运行时）；等 sidecar；返回实际口。
- **迁移期**：`start_dev.py` 不再无条件起桥；用 `EUREKA_BRIDGE_ON_DEMAND=0` 可回退到「start_dev 预起桥」的旧行为。
- 共享桥只 attach；只清 owned PID；防双起：sidecar + 互斥 + PID/cmdline/configHash。

---

## 7. 启动入口与预热

| 入口 | 行为 |
|---|---|
| `启动Eureka座签活测.bat`（人类） | 默认 `--target chatbox`：只起 Electron/main + Vite/renderer；不启 kernel/bridge/HSG。`chatbox_ready` 后主进程自动预热。 |
| `python start_dev.py`（agent/测试） | 默认同 chatbox；`--target eureka` / `--target full` 保留当前一步全栈，用于活测/回归。 |
| packaged exe | main 只起 chatbox；`chatbox_ready` 后 coordinator 自动预热；boot 不 eager 起核/桥。 |

**预热触发**：renderer 发 `chatbox_ready` → main `EurekaRuntimeManager` 评估资源 → 自动 `ensureEurekaRuntime({trigger:'prewarm', priority:'background'})`。
**用户开关**：`EUREKA_PREWARM=0` 关闭；设置项“后台预热 eureka（约 1GB 内存）”；≥16GB 默认开，低内存默认 deferred/询问（[V] 策略）。
**idle-stop**：预热完成后 worker 退出；owned runtime 在内存压力/用户释放/退出时停；`leave`（退回 chatbox）保持“机制不停、上下文保留”，不杀预热成果。

---

## 8. 按钮与演出适配

- **MadokaPhase 管视觉，RuntimeState 管事实**；两者不得互相冒充。
- 新增 `data-prewarm`（idle/prewarming/prewarmed/degraded/blocked）在按钮/提示层；**不改变 MadokaPhase、不锁按钮、不播放到达演出**。
- 点击 → `engaging`；真实 `eureka_step` 驱动进度；`eureka_ready` 到达后才 `arriving`。
- **3.15s 转场从 ready 起算**，不从 click 起算；功能就绪与视觉时长解耦；cold click 走真实 engaging，不假快。
- 预热完成点击：快路径（真实 ready 后 3.15s 演出）；预热未完成点击：同一 operation 提升优先级 + 真实进度；`blocked/degraded` 显示原因 + 重试/回 chatbox。
- 假绿反例（必须红先证拒绝）：动画完=ready；`ensureReady` skip=核就绪；端口有人监听=本实例健康；API listening=全栈 ready；agent 创建=已激活；旧 configHash=prewarmed；RC=0/`phase=idle`=成功。

---

## 9. 测量协议（两步 + 端到端）

| 段 | 起点 → 终点 | 口径 |
|---|---|---|
| **Step 1** | launcher 启动 → `chatbox_ready` | cold / warm / weak；不要求核/桥/HSG |
| **预热** | `chatbox_ready` → `prewarm_done` | 记录资源快照、每步 duration；degraded/skipped 单列 |
| **Step 2** | click → `eureka_ready` | 分 `prewarm_done`（warm click）与 `prewarm_incomplete`（race/cold click） |
| **端到端** | launcher → `eureka_ready` | 保留总时长，不得用 Step 1 冒充 |

- **样本**：n≥21 初筛；p95 尾部终验每档 n≥100（对外 SLA 建议 n≥300 跨设备）；失败单列，不混均值。
- **分层**：P0 本机 dev / P1 8C16G NVMe / P2 4C8G SATA / P3 低功耗 4C；产品只测 packaged。
- **器械**：bringup/runtime 事件为 SSOT；`test_reports/_harness/test_entry_adapter.py`；单案 ≤120s / 整轮 ≤300s；资源门；run-scoped 证据。
- **目标（候选，待 [V]）**：Step 1 chatbox dev ≤20s（优先压）；packaged 更快；Step 2 warm click 功能 ≤3s（视觉 3.15s 后置）；cold click 15–40s；弱机另档。

---

## 10. 写面与任务安排（执行线程照此排）

### 10.1 写面（逐文件；超出需 [V]）

| 文件/目录 | 内容 | owner |
|---|---|---|
| `start_dev.py` | `--target chatbox|eureka|full`；移除无条件核/桥；预热触发；回退开关 | 启动叶（单写者） |
| `cherry/src/main/services/EurekaRuntimeManager.ts`（新） | 单飞/状态机/事件/资源门 | 主进程 coordinator 叶 |
| `cherry/src/main/services/OpenCodeKernelManager.ts` | prokaryon 显式 start/attach provider | kernel 叶 |
| `cherry/src/main/services/BridgeProcessManager.ts` | on-demand 桥；dev/packaged 统一 | bridge 叶 |
| `cherry/src/main/index.ts` | 去掉 packaged boot eager 桥（改由 coordinator） | main 接线叶 |
| `cherry/src/main/ipc.ts` + `preload/index.ts` | `eureka-runtime:ensure/status/events` IPC（若成公共契约走 s0601） | 接线叶 |
| `cherry/src/renderer/src/hooks/useEurekaEngage.ts` | 退化为 IPC 适配层 | 按钮叶 |
| `cherry/src/renderer/src/hooks/useMadokaMode.ts` | 点击调 `ensureEurekaRuntime`；预 warm indicator；3.15s 后置 | 按钮/动画叶 |
| `cherry/src/renderer/src/pages/agents/{AgentPage,AgentNavbar,blackboxHost}.tsx/ts` | chatbox 探针/懒加载（已授权） | 渲染叶 |
| `modules/模块0_核适配层/startup_ui/**` | 两步演出/预热状态 | 演出叶 |
| `test_reports/f43/**` | 证据 | 全体 |

**禁写**：`public/**`（除非 s0601）、`.eureka/rules/**`、`AGENTS.md`、`current-note.md`（主线程写）、未列名的 cherry 文件。

### 10.2 顺序与并行

```
P0 埋点 + chatbox-only 基线（串行，先做；否则无法验收）
  → P1 EurekaRuntimeManager 接口/单飞/IPC/事件（串行）
      → P2a kernel provider（可并行）
      → P2b bridge provider（可并行）
          → P3 三入口 chatbox-only + 预热触发（依赖 P1/P2）
          → P4 按钮/动画适配（依赖 P1；与 P3 可并行）
              → P5 分段测量/回归/验收（依赖 P3/P4）
```

- P0 必须先：定义事件、埋点、跑 chatbox-only 基线；**不改行为**。
- P1 先冻结接口/状态名/事件 schema，再分头实现；共享接口未冻结前不得各造状态名。
- P2a/P2b 可并行（不同文件）；P3/P4 可并行（不同写面）。
- 每阶段带红先证；正式执行经适配器。

---

## 11. 验收判据（执行线程自检）

- **功能**：chatbox_ready 不依赖核/桥；点击触发同一 operation；预热+点击单飞；无双重启动；无孤儿；只清 owned；`eureka_ready` 前发送/工具被拒（负向探针）。
- **失败/降级**：资源门阻断→`blocked`；预热失败→chatbox 仍可用；打包运行时缺失→`blocked`；桥降级→`degraded`；取消→`cancelled`。
- **性能**：Step 1/Step 2/端到端分段 p50/p95/CI；cold/warm/weak；n≥21 初筛、n≥100 尾部；与基线同口径对比。
- **演出**：UI 序列 == runtime 事件 seq；缺事件=UNDECIDABLE；动画完成不触发 ready；3.15s 从 ready 起算。
- **回归**：renderer-browser 受影响套件；`start_dev.py` py_compile；HMR .tsx 仍生效；dev+packaged 两路径。
- **证据**：run-scoped 目录、事件 JSONL、runtime snapshot、健康探针、UI 截图、适配器 summary。

---

## 12. 回滚开关（必须实现）

| env | 作用 |
|---|---|
| `EUREKA_LAZY_RUNTIME=0` | 回到当前「一步全栈」 |
| `EUREKA_PREWARM=0` | 关闭后台预热 |
| `EUREKA_BRIDGE_ON_DEMAND=0` | 回到 start_dev 预起桥 |
| `EUREKA_KERNEL_ON_DEMAND=0` | 回到 start_dev 预起核 |
| `EUREKA_TARGET=chatbox|eureka|full` | 启动目标 |

回滚只清理由本 manager 记录的 owned PID；不杀共享核/桥/他实例。

---

## 13. [V] 人类裁决项（执行前/中需确认）

1. **新增主进程 `EurekaRuntimeManager` + IPC**（架构扩展）。
2. **自动预热默认策略**：≥16GB 默认开、低内存 deferred/询问；是否允许用户关闭。
3. **dev 桥 ownership 切换**：从 `start_dev` 预起改为 manager on-demand（共享桥语义变化）。
4. **packaged Python/kernel/bridge 运行时打包**：必须审计并补齐；否则 packaged prewarm 只能 `blocked`。
5. **MadokaPhase/动画调整**：3.15s 固定还是自适应；预热 indicator 形态。
6. **点击 SLA**：功能 1–3s vs 5–8s；样本 n=21 初筛/n≥100 尾部。
7. **新 IPC/schema 是否成公共契约**：若是，走 s0601，不直改 `public/`。

---

## 14. 未决项 / 风险（执行线程需回报）

- **F7 打包运行时依赖未审计**（当前不可判定）——最高风险；先做清单核对。
- `EUREKA_BRIDGE_EXTERNAL` 语义：代码 `isExternallyManaged` 只看 env；dev 主进程不代管由 `index.ts:249 if (app.isPackaged)` 决定；文档/实现需统一，避免误判。
- 多实例/共享桥下 coordinator 的互斥与 owned 归属。
- 预热对 chatbox 的 CPU/IO/RSS 干扰；弱机降级阈值。
- 3.15s 视觉与功能 ready 的解耦口径。
- HMR 与 lazy/预构建的兼容。
- 旧 configHash 失效与 stale prewarmed。

---

## 15. 交接与台账

- 协商代表：lelouch-a `ses_dc8504783ffeVQmHaPdOrXM2ac`；schneizel-b `ses_dc85032c1ffefKjWoIS2POyTwV`（第四轮）。
- 前序：S1 `ses_dca660757ffe7HuFfJIZARIITw`；S0 `ses_dca65e794ffeTXuOkz5MLA3vo7`；W2 `ses_dca819e0affe4cBKZtvNUq24A2`；S5 `ses_dc8fe69a3ffel7BVM2L2jkyCvL`。
- 本文是**指导稿**，不是闭合声明；执行线程完成后把证据回填 `test_reports/f43/**` 与 `tasks.md`，由主线程做 G2 与最终验收。
- 最小可落地闭环：**chatbox-only 启动 + 主进程 `ensureEurekaRuntime` 单飞（预热/点击共用）+ kernel/bridge provider 真启动 + 按钮只调它 + 演出在 ready 后顺延 3.15s。**
