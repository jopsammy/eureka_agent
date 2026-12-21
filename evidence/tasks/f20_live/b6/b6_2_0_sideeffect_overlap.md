# F20 B6-2a 报告 —— 6.2.0 第一停副作用重叠分析（C1-3 开工前置）

> **任务**：按协同 MD `.trae/documents/20261007_模块0_F20F19_终止语义与集群事件架构协同.md` §8.1 澄清② + §4.1 C1-3 行，验证「task 类子会话停止时，第一停（桥治理 interrupt → 核 abort）与第二停（会话流 interrupt）是否重复/幂等」——探针实证，不得纸面推定。
> **结论用途**：C1-3「task 类第一停短路/并行 → 直走会话流端点」是否安全。
> **方法**：显式调用 `popper-sword-coding`（观测先行 / 红先证两跑制 / 三值纪律 / 证据可复算）。
> **纪律**：产品代码只读；零进程操作；未启动/未杀/未重启任何进程；未碰 `public/`、`opencode/**` 写面、`.trae/`、F19 文件；**未使用新探针**（证据优先序 1+2 已足够支撑结论，零扰动；见 §九）。
> **证据窗口**：case1（`b6_1_probe2.json` 停止路径复现，2026-10-07 00:00:52 点击）+ Run B（w6 正式证据轮，2026-10-06 23:16:03 点击）。两窗口互为对照。
> **红先证**：`b6_2_0_redfirst.py` / `b6_2_0_redfirst.json`（J1~J4 全部 GREEN=PASS + RED=AssertionError(期望)，两跑制有效）。

---

## 〇、结论先行

1. **重叠判定 = 同一操作的两次调用（真实重复，非纸面）。** 第一停与第二停在**核侧的副作用是同一个操作**：`interrupt_session`（→ `POST /session/:id/abort`）。第一停 = 桥治理包装（abort + busy 轮询 + 结算尝试），第二停 = 桥会话流包装（纯 abort）——包装不同、核操作相同（§二 调用链 A1）。运行时实证：**每个 task 子会话每次停止周期收到核侧 `cancel` 执行 3 次**（两窗口 3/3/3 一致，J1 通过）；其中 host 桥 abort 每子 2 次（Run B：6 条出站 abort 全部 200 OK）。
2. **幂等判定 = 可安全重复（含近并发）。** 核 abort 对已 idle / 已 abort 会话是**结构性 no-op**（`Runner.cancel` 的 `Idle → Effect.void` 分支 + `SynchronizedRef` 原子状态转移，并发下第二调用必见 Idle；`SessionRunState.cancel` 无 runner 时仅置 idle）。运行时实证：两窗口 10 次 cancel/窗口，**每子恰 1 条 `error=Aborted` 副作用**（J3 通过）；全部 abort/interrupt 响应 200（J2 通过）；全部子会话收敛 `failed/human_aborted`（J4 通过）；**1ms 间隔的双 cancel 实例直接出现在 Run B**（bg 子会话自取消级联），第二条为 no-op、无第二条错误。
3. **C1-3 建议 = 短路（推荐）**：task 类判定护栏（无上交记录才短路；**任何不确定即回退原两停**，fail-safe）+ 会话流端点确认；**并行不推荐**（协调器在途去重使「同子双确认并行」结构性不可达，绕行即退化为异步）；**异步为备案**（不做判定、fire-and-forget 治理首停保留结算副作用）。预计停链 3.4~4.3s → **~1.0~1.5s**（§六 估算表）。改动 sketch 见 §六。
4. **附带发现（超出预计，影响 C1-3 论证强度）**：
   - **核内原生传播 = 第三个 abort 来源**：核 task 工具在主回合中止时自行 cancel 子会话（`task.ts:284/310-342`）+ bg 自取消级联（`run-state.cancelBackgroundJobs` → `BackgroundJob.cancel` → scope close → `onInterrupt`）——即便 host 一个 child abort 都不发，主停场景下子会话也会被核停。**「重复 abort」在本系统已是常态而非异常**，且全部被幂等路径吸收。
   - **case1 实测 5 次瞬时 `fetch failed`**（A 组两子 × 两停 + 1 次 busy 查询）：两停结构在桥饱和形态下自身两次 fetch 全灭，靠**级联重入第三次执行**才收敛——现有冗余不是「设计冗余」而是「意外救场」；短路减少点击请求风暴，反而降低该形态概率。
   - case1 渲染层 `P1 completed ok:false ×2` 逻辑上必然触发 Inputbar 的「停止失败」toast 分支（`AgentSessionInputbar.tsx:422-424`）——B6-1 §8.5 待查项的机理证据补齐（是否实际弹窗未独立观测，登记）。

---

## 一、方法（popper-sword-coding 六步骨架实例化）

| 骨架步 | 本案实例化 |
|---|---|
| ① 定标尺 | 三选一不变量落成 coding 断言：**(b) 失败关闭 + (c) 对账收口**——注入「重复 abort」后，要么以 typed 终态（failed/human_aborted）收敛且无重复副作用，要么显式失败（unknown，不得假装已停）。「静默永久错误（悬挂/分叉）」= FAIL。窗口化：每子 `cancel 计数 ≥3` 且 `Aborted 副作用 ==1` 且终态收敛（J1/J3/J4）。 |
| ② 布探针 | **观测面 = 三个既有证据源**（零新探针）：桥 access/httpx 日志（出站 abort 与入站 interrupt 时间线）、核 `opencode.log`（`SessionPrompt.cancel` 与 `error=Aborted` 执行记录）、主进程 app 日志 + `b6_1_probe2.json`（P2/P3/P1/cascade）。**参照通道（基线）**：①同一会话「单次 abort」的正常形态（核 idle → no-op）；②期望终态（failed/human_aborted）；③独立反查（桥/核/主进程三源互证）。 |
| ③ 证据勘察 | 逐行读码定位「两停对核的实际副作用」（§二）；对端 = **核 abort 机制**（决策点内部不可直接读出 → 属本域；同一输入必得同一输出只决定复现方式）。 |
| ④ 注入设计 | **本案的「注入」= 运行史中已发生的真实重复**（两停结构自身 + 核内传播产生的多次 abort/cancel）——不需构造注入即可观测重复幂等性（观测先行）。 |
| ⑤ 先红 + 归因锚 | §七 两跑制（J1~J4）；红归因锚 = 核侧 cancel 行 + Aborted 行 + 桥 abort 行三件套（§三/§四）。 |
| ⑥ 收口 | 本任务为**分析类**（C1-3 开工前置）——「修复」= C1-3 实施（属 B6-2 批）；本报告给实施建议与红先证衔接（§六）。 |

---

## 二、调用链逐段 file:line（证据优先序 1：代码路径实证）

### A1. 两停在核侧的副作用 = 同一操作

```
第一停（EurekaAgentService.ts:3339-3345）
  └─ interruptGovernanceChildConfirmed  :3124-3151
       └─ fetch POST {bridge}/api/governance/child/:sid/interrupt   :3130-3132
            └─ 桥 _handle_child_interrupt  u0_http_bridge.py:1325-1356
                 ├─ await interrupt_session(sid)                    :1336   ← ★核 abort 副作用
                 ├─ for 10×: fetch_session_busy 假 ⇒ settle_submission_human_aborted  :1337-1340
                 │    └─ 无上交记录 ⇒ {"ok": False, "message": "未找到…"}  u0_governance_consumer.py:1664-1665
                 └─ 返回 {ok:false} ⇒ TS bridgeOk=false ⇒ coordinator interrupt 'error'
                      ⇒ transition('unknown')（无轮询）              ChildSessionCoordinator.ts:199-202

第二停（EurekaAgentService.ts:3352-3363）
  └─ interruptKernelSessionById  :3270-3286
       └─ eurekaBridgeRequest POST {bridge}/api/session/:sid/interrupt  :3273-3277
            └─ 桥 _handle_interrupt_session  u0_http_bridge.py:1132-1139
                 └─ await interrupt_session(sid)                    ← ★同一核 abort
                      └─ u0_kernel_adapter.py:488-502 → POST /session/:id/abort
                           （docstring :492「空闲会话中断为 no-op」）
```

**两停唯一差异 = 桥包装层**：治理包装多出「busy 轮询 + 结算尝试」（task 类注定 `{ok:false}`），会话流包装为纯 abort。**核操作完全同一**。

### A2. 核 abort 幂等性的结构性证据（代码级）

| 层 | file:line | 行为 |
|---|---|---|
| 路由 handler | `opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/session.ts:232-235` | `promptSvc.cancel(sessionID)` → `return true`（永远 200） |
| Prompt 层 | `opencode/packages/opencode/src/session/prompt.ts:152-155` | `cancel` → `state.cancel(sessionID)` |
| RunState 层 | `opencode/packages/opencode/src/session/run-state.ts:77-86` | **无 runner（idle）⇒ 仅 `status.set(idle)` 后返回**；有 runner ⇒ `Runner.cancel` |
| Runner 层 | `opencode/packages/opencode/src/effect/runner.ts:171-202` | `SynchronizedRef.modify` **原子**状态转移；`Idle → [Effect.void, st]` = **纯 no-op**（:173-174）。**并发/重复调用下第二次必见 Idle**——幂等为结构保证，非经验断言 |
| bg 作业层 | `opencode/packages/opencode/src/session/run-state.ts:111-143` + `opencode/packages/core/src/background-job.ts:337-358` | `cancelBackgroundJobs` 重扫时 `status !== 'running'` 过滤（:342）；`BackgroundJob.cancel` 重复调用为 no-op；`Scope.close` 仅首次 |
| 核内传播 | `opencode/packages/opencode/src/tool/task.ts:284`（bg job `onInterrupt → ops.cancel(child)`）、`:310-342`（fg `ctx.abort` 监听 + release 路径 cancel） | 主回合中止 ⇒ 核**自行** cancel 子会话（第三来源） |

### A3. 两停的编排层（为何「注定重复」）

| 锚点 | file:line | 语义 |
|---|---|---|
| 首停选项 | `EurekaAgentService.ts:3339-3345` | `interruptGovernanceChildConfirmed`（治理端点）+ `isGovernanceChildBusy` |
| 首停回收注释 | `:3346-3351` | task 类「桥治理端点先打核 abort、结算因无上交记录拒 ⇒ {ok:false}」——**本轮实测确认** |
| 二停触发 | `:3352-3363` | `first.state === 'unknown'` ⇒ 会话流端点 + 核 busy 真相表确认 |
| 协调器 | `ChildSessionCoordinator.ts:166-223` | `:181-190` unknown 可重试（复位重走）；`:191-192` 在途确认去重（同子并发调用返回同一 promise）；`:194` stopping；`:199-202` interrupt error ⇒ 直落 unknown；`:203-212` poll idle ⇒ failed(human_aborted) |
| 主停路径 | `EurekaAgentService.ts:938-959` | 客户端中止 ⇒ `interruptKernelSession(main)`（:942，→ 桥 `/api/session/:id/interrupt`）+ `stopSessionCascade`（:953） |
| 级联 | `:3449-3553` | registry 腿逐子 `stopGovernanceChild`（:3513-3529）；kernel 腿直停（:3530-3536）；outcomes（:3537） |
| IPC | `sessionStreamIpc.ts:82-95`（Abort→cascade）/ `:118-134`（interrupt；ok 判定 `:127-131`） | 渲染层入口 |

> 现状注记：工作树中 C1-1（`markSubagentStopIntents`，`AgentSessionInputbar.tsx:409-414`）已落；**C1-3 未实施**（`stopGovernanceChild` 仍为两停结构）。

---

## 三、运行时实证（证据优先序 2：既有运行证据挖掘）

### 3.1 桥日志窗口（出站 abort / 入站 interrupt，原文行）

**Run B（2026-10-06 23:16，正式证据轮；点击 03.770）：**

| 时刻 | 事件（原文摘录） |
|---|---|
| 04,962 | `POST http://127.0.0.1:4096/session/ses_eee36d1a7ffeoBDpiusLmGPMhp/abort "HTTP/1.1 200 OK"` ← 1a7 首停 abort |
| 05,165 | `...ses_eee36d7abfferjtvTke1FAo0df/abort "HTTP/1.1 200 OK"` ← 7ab 首停 abort |
| 05,326 | `...ses_eee36f7b5ffe69ornMdsAMG1Da/abort "HTTP/1.1 200 OK"` ← **主会话** abort |
| 05,540 / 05,902 / 06,350 | `POST /api/governance/child/<1a7|7ab|cc0>/interrupt HTTP/1.1" 200 -` ← 三子治理首停应答（bridgeOk=false） |
| 06,528 / 07,000 / 07,189 | `...<1a7|7ab|cc0>/abort "HTTP/1.1 200 OK"` ← **二停 abort（同会话第二次）** |
| 06,753 / 07,313 / 07,392 | `POST /api/session/<1a7|7ab|cc0>/interrupt" 200 -` ← 会话流应答 |

**case1（2026-10-07 00:00:52.648 点击）：** 出站 abort 6 条（rnzk 54,038+55,343；4wbhnbeu 54,384+55,595；kmr6wy6s 55,833；main 54,168——全部 `200 OK`）；入站 interrupt 7 条（治理 ×3 + 会话 ×4）。

### 3.2 核日志窗口（`cancel` 执行与 `error=Aborted` 副作用）

**每 task 子会话 cancel 计数 = 3（两窗口一致）；每子 Aborted = 1；主会话 cancel=1、Aborted=1。**

case1 原文（UTC；本地 +8）：
```
16:00:53.489 cancel ses_eee0dd2d8… (rnzk)      16:00:53.513 process … rnzk error=Aborted
16:00:53.491 cancel ses_eee0dd2d8… (rnzk)      16:00:53.555 process … 4wbhnbeu error=Aborted
16:00:53.532 cancel ses_eee0df02b… (main)      16:00:53.576 process … kmr6wy6s error=Aborted
16:00:53.533 cancel ses_eee0dccb3… (4wbhnbeu)  16:00:53.840 process … main error=Aborted
16:00:53.534 cancel ses_eee0dc51e… (kmr6wy6s)
16:00:54.194 cancel …(4wbhnbeu)   16:00:54.598 cancel …(kmr6wy6s)
16:00:55.226 cancel …(rnzk)       16:00:55.457 cancel …(4wbhnbeu)   16:00:55.642 cancel …(kmr6wy6s)
```
Run B 原文（关键差异 = **1ms 间隔双 cancel**）：
```
16:16:04.545 cancel …1a7   16:16:04.546 cancel …1a7   ← 双 cancel（1ms）
16:16:04.567 process …1a7 error=Aborted
16:16:04.762 cancel …7ab   16:16:04.763 cancel …7ab   ← 双 cancel（1ms）
16:16:04.868 cancel …main  16:16:04.869 cancel …cc0
16:16:05.482 cancel …cc0   16:16:06.316 cancel …1a7   16:16:06.750 cancel …7ab   16:16:06.880 cancel …cc0
```

### 3.3 主进程日志（case1 A 组瞬时失败原文）

```
00:00:52 warn {"childSessionId":"ses_eee0dccb3…(4wbhnbeu)","error":"fetch failed","message":"Failed to interrupt governance child session (confirmed)"}
00:00:52 warn {"childSessionId":"ses_eee0dc51e…(kmr6wy6s)","error":"fetch failed","message":"Failed to interrupt governance child session (confirmed)"}
00:00:52 warn {"error":"fetch failed","kernelSessionId":"ses_eee0dccb3…","message":"F20-E1 session-stream interrupt failed"}
00:00:52 info {"message":"P1 governance child interrupt IPC completed","ok":false,"sessionId":"session_…j4wbhnbeu","state":"unknown"}
00:00:52 warn {"error":"fetch failed","kernelSessionId":"ses_eee0dc51e…","message":"F20-E1 session-stream interrupt failed"}
00:00:52 info {"message":"P1 governance child interrupt IPC completed","ok":false,"sessionId":"session_…wkmr6wy6s","state":"unknown"}
00:00:52 warn {"childSessionId":"session_…wkmr6wy6s","error":"fetch failed",…"message":"F19 E2: task child kernel truth reconcile unavailable (no evidence, fail-closed)"}
00:00:56 info {"message":"F20-E1 cascade stop", "outcomes":[3× failed/human_aborted]}
```
A 组（Inputbar 直发）两子两停 fetch 全灭 → unknown（<1s，验证 §8.1-4「interrupt 阶段快速失败」机理）；**C 组（级联）重入后经治理首停+会话二停收敛 failed**（outcomes 3× failed/human_aborted @00:00:56）。

---

## 四、重叠/幂等判定（每条附证据引用）

| # | 判定 | 证据 |
|---|---|---|
| D1 | **两停对核的副作用为同一操作（真实重复）** | 代码：§A1（`u0_http_bridge.py:1336` 与 `:1138` 同调 `interrupt_session`；`u0_kernel_adapter.py:488-502`）。运行时：Run B 每子 2 条出站 abort（同子会话 id 各出现两次，均 200）；case1 同型（rnzk/4wbhnbeu 各 2 次）。 |
| D2 | **重复 abort 幂等（结构性）** | 代码：`runner.ts:171-174`（Idle→no-op + SynchronizedRef 原子）；`run-state.ts:81-84`（无 runner 仅置 idle）。 |
| D3 | **近并发重复实测无害** | Run B 1a7/7ab 双 cancel 相隔 1ms（16:16:04.545/546、.762/.763），各仅 1 条 Aborted（.567/.793）——第二条 cancel 无任何副作用。 |
| D4 | **每次停止周期核侧 cancel ≥3（host 两停 + 核内传播）** | J1 通过：两窗口每子 cancel=3。核内传播代码：`task.ts:284/310-342` + `run-state.ts:111-143` + `background-job.ts:337-358`；运行时：Run B 主 cancel（04.868）紧邻 fg 子 cancel（04.869）；bg 子「host cancel→自取消级联」双行。 |
| D5 | **全部 abort/interrupt 响应 200（无错误形态）** | J2 通过：case1 13 条 + Run B 14 条桥行，非 200 = 0。 |
| D6 | **单副作用：重复 cancel 不产生重复效果** | J3 通过：每子 cancel=3 而 Aborted=1（两窗口 6 子全一致）。 |
| D7 | **终态收敛正确** | J4 通过：case1 cascade outcomes 3× failed/human_aborted；Run B P1 completed 3× failed ok:true。 |
| D8 | **首停对 task 类的治理侧价值为零（settle 注定失败）** | 代码：`u0_governance_consumer.py:1664-1665`（无记录 ⇒ ok:false）→ `ChildSessionCoordinator.ts:199-202`（error ⇒ unknown）→ `:3352` 必触发二停。运行时：case1/Run B 全部治理应答 bridgeOk=false（P3 行）。 |
| D9 | **（推断）核内原生传播使「重复 abort」成为常态** | 机制代码 + 计数一致（host 2 + native ≥1 = 3）。**精确逐行归因受限**（日志粒度 + 多源并发）：case1 kmr6wy6s 治理首停的桥出站 abort 行缺失（核侧 cancel@54.598 疑似其处理）、Run B cc0 第 2 cancel 归属两可——登记 §九-2/3，不影响 D1~D8。 |

**判定结论：重叠 = 成立（同操作双调用 + 核内第三来源）；幂等 = 成立（结构性 no-op + 两窗口实测无害 + 终态收敛）。C1-3「短路」在副作用维度 = 安全。**

---

## 五、fetch failed 形态分析（为什么它影响 C1-3 选型）

- **事实**：case1 点击后 ~350ms 内 5 次 `fetch failed`（4 次中断 fetch + 1 次 busy fetch），全部**瞬时失败**（非 5s 超时：常量 `GOVERNANCE_HTTP_TIMEOUT_MS=5_000` / `INTERRUPT_TIMEOUT_MS=5_000`，`EurekaAgentService.ts:100/125`；P1 completed 落在点击后同秒内）。Run B 窗口 0 次中断类 fetch failed（背景存在 16 条 `F19 E2 … reconcile unavailable` 的 busy fetch 失败——系统既有噪声形态）。
- **机制（推断，登记）**：点击瞬间对桥的并发请求风暴（A 组 3 治理 fetch + C 组 3 治理 fetch + 主会话 interrupt + busy 轮询 + blackbox/healthz 高频轮询）；桥为**有界并发** `_BoundedThreadingHTTPServer`（`BRIDGE_MAX_WORKERS=16`，`u0_http_bridge.py:283/1696`；accept 循环受信号量阻塞，listen backlog 未扩为默认 5）。超限连接在 Windows 下快速拒绝 → undici `fetch failed`。**未独立归因到具体拒绝机制**（backlog 溢出 vs RST 等），登记 §九-4。
- **对 C1-3 的意义**：① 两停结构把点击时桥请求数放大（6 中断 fetch + 各级联重入）；② 该形态下 A 组自身两停全灭，靠级联第三次执行收敛——**短路（+ 单发重试）直接削减风暴规模与自愈依赖**。

---

## 六、对 C1-3 的实施建议（短路 vs 并行 vs 异步 + 改动 sketch）

### 6.1 三方案对照

| 方案 | 机制 | 安全性 | 收益 | 代价/风险 | 裁决 |
|---|---|---|---|---|---|
| **短路**（推荐） | 前置判定「无上交记录 ⇒ task 类」→ 跳过治理首停，直走会话流端点 + busy 确认 | ✅ 只跳过注定 `{ok:false}` 的重复操作；核 abort 幂等 + 核内传播兜底；治理子会话路径不动 | 停链 3.4~4.3s → **~1.0~1.5s**；请求数↓（每子少 1 次 abort+轮询+结算） | 需要「task 类判定」判别器（唯一新增风险面）→ 用严格判别 + **不确定即回退原两停**（fail-safe = 现行为） | **采纳** |
| 并行 | 首停与二停同时发起 | ✅（幂等） | 延迟改善有限（仍发全部请求） | **结构性受限**：协调器 `stopConfirmations` 在途去重（`ChildSessionCoordinator.ts:191-192`）使同子双确认塌缩为一个；绕行 = 脱离协调器 fire-and-forget ⇒ 退化为异步 | 不推荐 |
| 异步 | 治理首停 fire-and-forget（保留结算副作用）+ 立即会话流确认 | ✅ | 免判定；治理子会话结算语义天然保留 | 仍发重复 abort + 全量请求（风暴不减）；fire-and-forget 失败仅日志；延迟≈短路 | **备案**（若判定判别器被 B6-2 评估为不可靠时切换） |

### 6.2 改动 sketch（`EurekaAgentService.ts:3314-3365` 内；仅示意，实施走变更档 + 先红后绿）

```ts
// 新增：task 类判定（严格判别器；只在「真无记录」时短路，其余一律 'unknown' → 回退原两停）
async function governanceChildSubmissionPresence(kernelSessionId: string): Promise<boolean | 'unknown'> {
  try {
    const res = await fetch(
      `${resolveBridgeBaseUrl()}/api/governance/child/${encodeURIComponent(kernelSessionId)}/status`,
      { signal: AbortSignal.timeout(GOVERNANCE_HTTP_TIMEOUT_MS) }
    )
    const body = (await res.json().catch(() => null)) as Record<string, any> | null
    const data = (body?.data ?? body) || {}
    if (data.ok === true) return true
    // OV-1 口径的「真无记录」仅在 message 明确时采信（防「反查失败」同形误判）
    if (data.ok === false && typeof data.message === 'string' &&
        data.message.startsWith('未找到子会话对应的上交记录')) return false
    return 'unknown'
  } catch { return 'unknown' }
}

// 提取会话流停止 options（现 :3352-3363 二停 options 原样）：
function sessionFlowStopOptions() {
  return {
    interrupt: async (sid: string) => {
      const ok = await interruptKernelSessionById(sid)
      if (ok) return 'accepted' as const
      await new Promise((r) => setTimeout(r, STOP_INTERRUPT_RETRY_BACKOFF_MS)) // 可选单发重试（标定见 6.4）
      return ((await interruptKernelSessionById(sid)) ? 'accepted' : 'error') as 'accepted' | 'error'
    },
    pollBusy: async (sid: string) => {
      try { return (await getKernelBusySessionIds()).includes(sid) } catch { return 'unknown' as const }
    }
  }
}

// stopGovernanceChild 主体（首停前插入短路分支；其余不动）：
const presence = await governanceChildSubmissionPresence(kernelSessionId)
if (presence === false) {
  // C1-3：task 类——跳过注定 {ok:false} 的治理首停，直走会话流端点 + 核 busy 确认
  return await childSessionCoordinator.stop(kernelSessionId, sessionFlowStopOptions())
}
// —— 原两停结构保留（治理子会话路径不变）——
const first = await childSessionCoordinator.stop(kernelSessionId, { /* 原 :3339-3345 */ })
if (first.state === 'unknown') return await childSessionCoordinator.stop(kernelSessionId, sessionFlowStopOptions())
return first
```

### 6.3 护栏（必须写入 B6-2 变更档）

1. **判定必须 fail-safe**：`presence !== false`（含桥不可达/语义不明）⇒ 走原两停——**任何歧义下行为与现状一致**。
2. **不得无条件短路**：治理子会话的 `settle_submission_human_aborted`（execution_failed + U1 镜像）是承重语义，短路仅限 task 类。
3. **T-13 不变**：短路路径的 `unknown`（fetch 失败/超时）= 未确证，不得当已停；由既有兜底（级联重入 / hygiene 反查）收口。
4. **判别器脆弱点显式登记**：桥 `governance_query_by_child_session` 的「真无记录」与「反查失败」同形（`ok:false`，靠 message 区分，`u0_governance_consumer.py:1629-1637`）。若 B6-2 评估 message 匹配不可接受 → 两条备选：① 异步方案（免判定）；② 桥侧 add-only 增字段（`reason:'no-submission'`，需与模块0 写面协同，属本批外变更）。
5. **重试参数标定**：`STOP_INTERRUPT_RETRY_BACKOFF_MS` 初值建议 250ms，标定依据 = case1 瞬时失败簇形态 + 桥 RTT 量级；按 §4.13 标定纪律记算式（Guardrail 3）。

### 6.4 预期收益（基于段实测估算，非承诺）

| 段 | 实测（Run B） | 短路后（估） |
|---|---|---|
| 首停（治理 abort+轮询+结算） | ~1.2~1.6s/子（abort 04.962 − 点击 03.770；应答 05.540+） | 0（替换为 precheck GET ~0.1~0.3s） |
| 二停（会话 abort+确认） | ~0.2~0.7s/子（06.528→06.753→cascade） | 同（~0.5~0.9s，含 busy 轮询） |
| 每子合计 | **3.4~4.3s**（B6-1 实测） | **~1.0~1.5s**（与协同 MD「~1.5s」预期一致） |

---

## 七、红先证（两跑制 + 复算命令）

**脚本**：`test_reports/f20_live/b6/b6_2_0_redfirst.py`（只读四类源文件；自包含）。
**复算**：`cd D:\eureka_agent\test_reports\f20_live\b6 && python -X utf8 b6_2_0_redfirst.py`（输出 `b6_2_0_redfirst.json`）。

| 判据 | GREEN（正向，实测） | RED（反事实，期望 AssertionError） | 有效 |
|---|---|---|---|
| **J1 重叠**：每子核侧 cancel ≥3 | PASS（case1 3/3/3；Run B 3/3/3） | PASS（反事实「每子 ==1（无重复）」被拒） | ✓ |
| **J2 响应通性**：abort/interrupt 全 200 | PASS（case1 13 行、Run B 14 行，非 200=0） | PASS（反事实「存在非 200」被拒） | ✓ |
| **J3 单副作用**：每子 Aborted==1 且 cancel≥3 | PASS（6 子全 3/1） | PASS（反事实「Aborted≥2」被拒） | ✓ |
| **J4 终态收敛**：全 failed/human_aborted | PASS（case1 outcomes 3×；Run B P1 3×） | PASS（反事实「存在 unknown」被拒） | ✓ |

**器械自检（观测动作发生性）**：case1 桥 abort 行 6 / interrupt 行 7 / 核 cancel 行 10 / Aborted 行 4；Run B 7 / 7 / 10 / 4；cascade outcomes 3；Run B P1 3——全部 >0（观测确实发生）。首跑曾因核日志 `timestamp=` 前缀与 J2 匹配串两处器械缺陷误报（已修正并复跑）——修正留痕于脚本 git-less 工作区（首跑输出：J1/J3/J4 有效、J2 GREEN=FAIL（匹配串缺陷）→ 修正后全绿）。

---

## 八、对 B6-2 实施批的测试衔接建议（通道 A/B）

- **通道 A（L1 单测）**：判定表——`presence=false ⇒ 会话流路径（断言治理 interrupt 未被调用）`；`true/unknown ⇒ 原两停`（spy 断言调用序）。
- **通道 A（L2）**：`stopGovernanceChild` spy——task 子：桥调用 = 1×precheck + 1×会话流 interrupt（无治理 interrupt）；每停恰 1 次核 abort；重复点击经协调器终态短路（`:181-186`）不再发 abort。
- **通道 B（MDLT）**：C1-3 红线 = 停链 ≤1.8s（协同 MD §5.3）；探针复用 `w6_p1p2.py` 点击/采样框架 + 桥日志 abort 计数（本报告 §3.1 行格式即机判锚）。
- **红先证衔接**：本报告 J1~J4 可作为实施批「重复/幂等」不变量的既有基线（改前已成立；实施后必须保持——主停场景每子 cancel 应降为 ≥2（host 会话流 1 + 核内传播 ≥1）、子视图节点停可为 1（host 1），且 J2~J4 仍成立；J1 的「≥3」是**改前**重叠基线，改后按新口径重钉）。

---

## 九、未闭合项 / 风险（显式登记，不得沉默）

1. **未使用新探针（登记）**：证据优先序 1+2 已足够支撑全部判定（代码结构性证据 + 两独立运行窗口）；新探针需持 CDP 锁、存在与 F21 排程冲突与扰动风险——按任务边界「仅当 1+2 不足」未启用。**新探针可补的增量**：①短路实现后的停链实测（属 B6-2 实施批验证）；②精确同时（同事件循环轮次）双 abort 的观测（现有 1ms 间隔 + SynchronizedRef 结构证据已覆盖）。
2. **case1 kmr6wy6s 治理首停桥出站 abort 行缺失**（核侧 cancel@54.598 疑似其处理）：两种可归因（治理 abort 响应在桥↔核层丢失 / 核内第二原生 cancel），**未独立归因**；不影响 D1~D8。
3. **Run B cc0 第 2 次 cancel 归属两可**（治理首停处理 vs 核内第二原生传播）：同上，计数与安全结论不受影响。
4. **fetch failed 具体拒绝机制未独立归因**（backlog 溢出 vs 连接重置 vs 其他）：仅登记「点击风暴 + 桥有界并发（16 workers / backlog 默认 5）」的形态相关性与瞬时性实测。**该形态是探针环境放大还是自然形态待定**（Run B 无此形态、case1 有；同窗口存在高频 blackbox 轮询）。
5. **「停止失败」toast**（B6-1 §8.5 延续）：case1 逻辑上必然触发 `.then` ok:false 分支（`AgentSessionInputbar.tsx:422-424`）；实际弹窗未独立观测。C1-3 + 重试可降低触发率，但 unknown 语义下的 UI 策略（是否 toast）属另一议题。
6. **C1-3 收益为估算**（§6.4）：实测数字属 B6-2 实施批验证目标。
7. **判别器 message 匹配脆弱性**（§6.3-4）：B6-2 需在「短路 / 异步 / 桥增字段」间做一次显式选型（本报告给推荐与备选，不代裁决）。

---

## 十、证据文件索引

| 文件 | 内容 |
|---|---|
| `test_reports/f20_live/b6/b6_2_0_redfirst.py` / `b6_2_0_redfirst.json` | 本案红先证（两跑制 J1~J4）+ 全部引用原文行（桥/核/主日志提取） |
| `test_reports/f20_live/wave/b6_1_probe2.json` | case1 复现证据（P2/P3/P1/cascade outcomes/桥行） |
| `test_reports/f20_live/b6/_log_window_runB.jsonl` | Run B 主进程日志窗口（P1/P2/P3 原文） |
| `modules/模块0_核适配层/data/logs/bridge.log` | 桥 access/httpx 日志（两窗口 abort/interrupt 时间线） |
| `%USERPROFILE%\.local\share\opencode\log\opencode.log` | 核日志（`cancel` / `error=Aborted`；UTC） |
| 代码锚 | §二 表（cherry / bridge / kernel 三段 file:line） |
| 协同 MD | `.trae/documents/20261007_模块0_F20F19_终止语义与集群事件架构协同.md` §8.1 澄清② / §4.1 C1-3 |

> **三段交接**：(1) 工程过程 = 读协同 MD 两节 → 代码路径逐段核对（cherry/bridge/kernel 三层）→ 两窗口运行证据挖掘（桥/核/主日志）→ 红先证两跑（首跑暴露器械缺陷已修正复跑）→ 本报告。(2) 交接状态 = **已完成**（判定 D1~D9 全部附证据；未闭合项 7 条显式登记）。(3) 最终结果 = 重叠/幂等判定成立（短路安全）；C1-3 建议 = 短路 + 判定护栏 + fail-safe 回退（备案：异步）；红先证 J1~J4 全有效。
