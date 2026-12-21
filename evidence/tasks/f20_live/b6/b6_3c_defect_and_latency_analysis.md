# F20 B6-3c 复跑红判归因 —— 目标 A：R2 缺陷根因 ｜ 目标 B：收敛耗时分解

> **任务**：B6-3 复跑（修正后第二轮，首次全程有效）G1 判红后的归因批——为「下一步修什么、怎么修」提供 file:line 链、机制解释（可证伪）、修复候选与段账。
> **方法**：显式调用 `popper-sword-coding`（观测先行 / 证据可复算 / 红归因锚三件套 / 三值纪律）。
> **纪律**：全程**只读**（代码 / 日志 / 证据）；未改产品代码、未动探针、未做任何进程/环境操作；写盘仅限本报告。
> **证据窗口**：2026-10-08 00:31:29–00:39:35（b63c 复跑 R1/R2/R3）；辅助窗口 = 同夜各轮附近的主日志 / dev stdout / 桥日志 / 核日志。
> **时钟口径**：探针 click wall（ms，探测端）＞ dev stdout（主进程日志 ms）＞ 核/桥日志（ms；核为 UTC，+8h=本地）。主日志 JSONL 仅**秒级**——探针派生的 `req_rel_s` 出现负值（-0.1~-0.7）即此截断伪差（见 §B.1）。
> **器械自检（观测动作发生性）**：本报告所有引用的日志行 / JSON 字段 / 代码行均在只读轨内逐一实测存在（条数 >0）；未发生动作：未启动/杀/重启任何进程，未触碰 F17/F21 在飞面。（详见 §四-0）

---

## 摘要（先行）

**目标 A（R2 缺陷根因）**：R2 点击时治理（GN-004）子会话 `ses_ee8c985e…` 在飞（click−created ≈ 2.1s）。其停止走的**两停路径**（治理确认 POST → 回退会话流 POST）在点击风暴瞬间**四发全灭**（两轮 × 两发，`fetch failed`，ms 级瞬时拒绝）；该路径**无重试、无核内传播兜底、事后无自动重入** ⇒ 治理子未被中止，核侧续跑 **4m07s** 后自然错误收尾（治理快照 `execution_failed`/「目标文件不存在：」，非 human_aborted）。
**口径修正**：R1 的治理子**首轮同样双发全灭**（主日志 00:32:39.386/.388 两条，非摘要所记「×1」），靠**级联重入**（+1.5s）救回——「23s 后点击成功」**不是**因为子会话年龄，而是重入恰好避开队列满窗；R3 为一次成功（无失败发）。

**目标 B（t_conv 3.412s / 3.804s 为什么 >3s）**：段账 = **front**（click→最慢子 kernel cancel：**1.697s / 2.503s**）+ **tail**（cancel→DOM 收敛：**1.715s / 1.301s**）。
- front 主体 = 短路预检腿（0.7~1.4s，风暴 RTT 膨胀 ~10×）+ 会话流 POST→核 abort（0.6~0.9s，含桥/核滞后）；
- tail 主体 = confirm 轮询（每拍一次桥 GET `/api/session/status`）+ 渲染采样量化（~0.32s）。
- 单点小改**难达 ≤2s**；需组合「桥饱和硬化（根因）+ busy 轮询 coalescing + 预检去重」并复跑验证。

**批次建议**：A 缺陷批（治理两停重试 + 观测补齐，独立先行）｜B 桥 accept 饱和硬化（独立批）｜C C2 压缩（独立实验批，**不建议并入 A**）。

---

## ① 目标 A：R2 缺陷根因与修复候选

### A.1 发射位与触发条件（file:line）

两条 warn 均为 catch 兜底（代码：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`）：

| # | 发射位 | 消息 | 触发条件 |
|---|--------|------|---------|
| 1 | `EurekaAgentService.ts:3350-3356`（`interruptKernelSessionById` catch） | `F20-E1 session-stream interrupt failed` | `eurekaBridgeRequest('/api/session/:id/interrupt', POST, {timeoutMs: INTERRUPT_TIMEOUT_MS=5000})`（:3344-3348）抛错。本次四发均 `error.message='fetch failed'`（undici 网络级 `TypeError: fetch failed` 的固定 message 形态；非超时/非 HTTP 错误；cause 未落盘） |
| 2 | `EurekaAgentService.ts:3215-3220`（`interruptGovernanceChildConfirmed` catch） | `Failed to interrupt governance child session (confirmed)` | `fetch('${bridge}/api/governance/child/:id/interrupt', {signal: AbortSignal.timeout(GOVERNANCE_HTTP_TIMEOUT_MS=5000)})`（:3201-3204）抛错 |

**观测缺口**：两处 catch 仅落 `error.message`（"fetch failed"），**`.cause`（undici 的具体拒绝原因：ECONNRESET / ECONNREFUSED / socket closed…）未落盘**——这是本缺陷「为什么失败」不能 100% 钉死到 TCP 层的直接原因（§四-1）。

### A.2 调用链（IPC → TS → 桥 → 核），逐段 file:line

```
渲染层点击停止
 └─ IPC: AgentSessionStream_InterruptGovernanceChild
      channels/sessionStreamIpc.ts:118-134  → stopGovernanceChild(sessionId, actor)
 └─ stopGovernanceChild            EurekaAgentService.ts:3495-3582
      ├─ resolveGovernanceChildId :3499 → :3299-3319（Cherry id→核 ses id；映射落 agents.db）
      ├─ shouldShortCircuitTaskStop :3525 → :3453-3489（腿① kind 读 :3460 非 task ⇒ 直接 false；gov 子不短路）
      ├─ 【短路分支，仅 task 类】:3532-3548 → interrupt: interruptKernelSessionById（含 250ms 单发重试 :3533-3537）
      ├─ 【两停·首停，gov 走此】:3550-3556 → interrupt: interruptGovernanceChildConfirmed :3195-3222
      └─ 【首停 unknown ⇒ 回退二停】:3565-3579 → interrupt: interruptKernelSessionById（无重试）
 └─ interruptKernelSessionById      EurekaAgentService.ts:3341-3357
      └─ eurekaBridgeRequest :345-382（fetch :367）→ base=resolveBridgeBaseUrl() :366
           └─ portSpectrum.ts:452-469（env → sidecar 实际口 → 谱回退；本实例恒定 http://127.0.0.1:8770，sidecar 22:35 写后未变）
 └─ 桥 POST /api/session/:sid/interrupt
      u0_http_bridge.py:1336-1346 (_handle_interrupt_session) → interrupt_session → 核 POST /session/:sid/abort
 └─ 桥 POST /api/governance/child/:sid/interrupt
      u0_http_bridge.py:1529-1560 (_handle_child_interrupt)
        ├─ interrupt_session(sid) :1540（核 abort）
        ├─ 10×200ms busy 轮询 :1541-1544 → settle_submission_human_aborted :1543
        └─ 异常 ⇒ {ok:false, status:'unknown'} :1551-1558
 └─ 协调器 ChildSessionCoordinator.stop channels/ChildSessionCoordinator.ts:166-223
        interrupt 'error' ⇒ 直落 unknown（:199-202，不轮询）；'accepted' ⇒ poll busy 50ms×40（:203-212）
```

要点：
- **两条 POST 都只打桥（8770），从不直连核**；IPC 仅为渲染层→主进程一跳。
- 桥为**有界并发** `_BoundedThreadingHTTPServer`（`u0_http_bridge.py:1894-1944`：`BoundedSemaphore(BRIDGE_MAX_WORKERS=16)` :1928 阻塞 accept 循环；`protocol_version='HTTP/1.0'` :1059；**listen backlog 未扩，默认 5**）——B6-2.0 §五已登记的「桥饱和形态」结构。

### A.3 「2.4s 失败 / ≥23s 成功」差异的机制解释（可证伪）

**先把事实钉准（本轮 ms 级证据）**：

| 项 | R1 | R2 | R3 |
|---|---|---|---|
| click（探针 wall） | 00:32:39.340 | 00:33:30.702 | 00:38:58.102 |
| gov 子会话 created / prompt_async | （早 23.3s，已结束） | 00:33:28.604 / 29.088（在飞 1.6~2.1s） | （早 32.1s） |
| 治理确认 POST 失败 | **00:32:39.386** | 00:33:30.735 + 00:33:31.539 | — |
| 会话流回退 POST 失败 | **00:32:39.388** | 00:33:30.737 + 00:33:31.540 | — |
| 桥入站中断 POST（该 sid） | **0 条**（整夜全日志） | **0 条** | 有（成功 1 发） |
| 级联重入救回 | ✅（核 cancel +1.535s；gov P3 +2.648s） | ❌（第二轮再次全灭） | 无需 |
| 结果 | failed/human_aborted | **未中止**，续跑 4m07s | failed/human_aborted |

> 勘误：`b6_3_final_rerun_summary.md` §⑤/§⑦-2 记「R1 亦有 1 条 session-stream interrupt failed」= 只数了 E1 一条；实际 R1 的**首轮双发均失败**（另有 `Failed to interrupt governance child session (confirmed)` 一条，合计 2 条 warn，见主日志 6376/6377 行）。R1 的失败被级联重入覆盖，故「无实际影响」的结论不变。

**机制（三层表述，每层可证伪）**：

1. **失败形态 = 连接级瞬时拒绝**（毫秒级），与端点和会话属性无关：
   - 四发失败的「发→败」间隔 ≈ 1~8ms（P2 30.727 → 30.735 → 30.737 两发连败；次轮 31.539/.540 同）。非 5s 超时（超时会以 "Eureka kernel request timeout"/TimeoutError 落盘，均未出现）。
   - 桥同秒存活且服务其他请求（同窗 GET `/api/session/status`、甚至**同一 sid** 的 GET status 均 200）——排除「桥死/端点未就绪」。
   - 桥 access log 中该 sid **零入站中断 POST**——请求未到达 handler 层（连接在到达前已被拒/中断）。

2. **与子会话年龄无因果；差异在桥 accept 队列的瞬时占用**：
   - 反例直证：R1 的 gov 子**已结束**（点击前 kernel 活动已停），首轮同样双发全灭——年龄不是变量。
   - 「排队 / 被拒」并存直证：同一窗口（R2 31.0~31.6s）**主会话中断 fetch**（31.057 发出）被桥**排队后成功处理**（由其核侧 cancel 31.610 反推 handler 起点 ≈31.6；桥响应日志 33.138/33.348 系核侧响应滞后），等待 ≈0.55s 未失败；而 gov 的两发在同一秒内被**即拒**。同一服务、同一秒——队列有时有位置（排队）、有时满（即拒）= **accept 队列瞬时饱和**的直接指征。
   - 结构性证据：桥 16 worker 信号量阻塞 accept + 默认 backlog 5 + HTTP/1.0（§A.2）；点击瞬间的请求风暴（每子停止链 + 级联重入 + 渲染层轮询 + 预检腿）为既有已登记形态（B6-2.0 §五；C1-3 即为削减该风暴而立项）。
   - **可证伪判据**：受控压测下（隔离桥实例）同时发 N 连接——若「拒绝」与 session-id / 子会话年龄 / 端点类型系统性相关，或桥未饱和时仍拒 ⇒ 本归因被证伪。当前证据强度：高（三源互证），但**精确拒绝机制**（Windows backlog 溢出 RST vs undici 侧其他）仍缺直接取证（cause 未落盘，§四-1）。

3. **后果差异 = 未中止的 gov 子没有任何兜底（R2 特有的「三重保险全缺」）**：
   - ① 短路路径的 250ms 重试——gov 不走短路（kind=governance），**无**；
   - ② 核内原生传播（task 工具子会话在主中止时被自行 cancel）——gov 是桥经 `POST /api/session` 建的 API 子会话，**不在传播面**。直证：R2 核 cancel 批（16:33:31.610-.612）含 main + 两 task + 孙辈，**不含 985e**；985e 从 step0 续跑至 step13（16:33:29→16:37:37.929「exiting loop」）；
   - ③ 事后自动重入——无第三轮（两轮后即止；渲染层 ok:false 后仅 UI 自愈轮询，无再发停止）。对照 R1：级联重入（第二轮）恰逢队列有位置 ⇒ 救回。
   - 「在飞 vs 已完成」的差别只在**影响面**：在飞 ⇒ 失败 = 继续执行 4m07s + UI 不收敛（G2/G3 红、stall 8.514s、MB-6 27 坏样本）；已完成 ⇒ 失败无可见后果（R1）。

### A.4 为何 fetch failed 无重试/兜底（对照表）

| 路径 | 重试/兜底 | file:line |
|---|---|---|
| task 短路 interrupt（会话流） | **有**：单发 + 250ms 退避单重试 | :3533-3537（常量 :137-139） |
| gov 两停·首停（治理确认） | **无**（单发直判 unknown） | :3550-3556 → :3195-3222 |
| gov 两停·回退二停（会话流） | **无** | :3565-3579 |
| 级联 kernel 腿直停 | **无** | :3755-3765 |
| 核内传播 | 仅 task 工具子（B6-2.0 §A2 已勘验） | opencode `task.ts:284/310-342` 等 |
| 渲染层 ok:false 后 | 无自动重入（仅一次级联；UI 自愈不重发停止） | R2 主日志观察：失败后仅 §5.5 周期警告至 00:33:48，无第三次 stop |

即：C1-3 引入的 250ms 单发重试**只补在短路分支**；恰好「必须停掉在飞治理子」的路径（两停）是遗漏面。

### A.5 关联证据（复核）

- **治理快照** `f20b63b-gov-2oo8a9`（只读查询）：`status=execution_failed`；`error="目标文件不存在："`；`updated_at=2026-10-08T00:37:38.364+08:00`——**非 human_aborted**（对照 R1 `f20b63b-gov-xa0jjh` / R3 `f20b63b-gov-4o8zvl` = 人类中止）。
- **核侧续跑**：`ses_ee8c985e…` 无 cancel 记录；steps 0→13 持续至 `16:37:37.929Z exiting loop` = click+**4m07.2s**；期间仍在本轮探针文件上活动（读取 `b6_3_final_rerun_summary.md` 等）。
- **UI/观测面后果**：gov 块 `post_status=writing`（pred_data）；lifecycle `unknown`；MB-2 未收敛（`stopping=1/active=1` 35 样本）；stall **8.514s**；MB-6 `regress_n=27`；`kernel_all_idle=false`（G2 红）。
- **风暴窗**：R2 `storm_window.invalid_storm_lines=4`（00:34:07-08，e35-errsem-invalid）= 该 GN-004 子会话自身复审活动产物，非外来污染。

### A.6 修复候选（≥2 方案，含风险与最小面）

| # | 方案 | 机制 | 最小改动面 | 预期效果 | 风险 | 语义 |
|---|------|------|-----------|---------|------|------|
| **F1（推荐·缺陷批）** | 治理两停补重试 | 在 :3552（首停闭包）与 :3569（回退闭包）复用短路路径同款「250ms 单发重试」（抽 `interruptWithRetry` helper 或内联） | `EurekaAgentService.ts` 2 处闭包 + 1 helper（~20 行） | R2 类：第二轮发必救回（把「零兜底」补为「一次兜底」） | **低**——abort/settle 幂等已有结构性 + 实测双证（B6-2.0 D1-D7）；仅失败路径计支 | 不变（全败仍 unknown，fail-safe 不动） |
| **F2（推荐·独立批）** | 桥 accept 容量硬化 | `request_queue_size` 提升（默认 5→如 128）+ `BRIDGE_MAX_WORKERS` 评估 + accepted/rejected/queue 计数指标 | `u0_http_bridge.py`（服务器类 1~2 处 + 计数器） | 根因级：消除「满队列即拒」（R2 类不可中止 + 全链路 RTT 稳定化） | **中**——核适配层关键路径；需饱和红先证（§四-2） | 不变（只扩容量/可见性） |
| **F3（备选·中）** | 协调器级重试参数化 | `StopOptions.interruptRetries`（全路径统一，短路分支改为复用该参数） | `ChildSessionCoordinator.ts` + 3 处调用 | 同 F1 且覆盖 kernel 腿直停 | **中**——改共享状态机默认行为，需全路径回归 | 近不变（需定义「重试期间状态语义」） |
| **F4（备选·中）** | 渲染层 unknown 延迟再入 | §hygiene 兜底：unknown 后延迟（如 1~2s）单次再停 | 渲染层（F18 邻域） | 兜底面宽（含桥忙、F1/F2 未覆盖形态） | **中**——UI 语义（可能重复「停止失败」toast/状态闪动），与 F18 态度需对齐 | 轻微改变用户可见行为 |
| **F5（必带·观测）** | cause + 计数器落盘 | `error.cause` 入 warn payload；桥侧饱和计数器 | 两处 catch + 桥 | 下次红可归因到 TCP 层；红先证/复跑可机判 | **极低** | 不变 |

推荐组合：**F1 + F5（批 A）**；**F2（批 B）**；F3/F4 视批 A 复跑残留再评估。
（不建议本批：stopping 期事件确认——见 §四-1-5 / 候选 C6，需重构订阅保留，改 T-13 语义。）

---

## ② 目标 B：段账表与压缩点候选

### B.1 方法学与口径

- **三层时钟**：探针 click wall（ms）＞ dev stdout（主进程 ms，`start_dev_restore_stdout.log`）＞ 核/桥日志（ms；核 UTC）。主日志 JSONL 秒级——探针 `task_p1_log_elapsed.req_rel_s` 的负值（-0.3/-0.7/-0.1）为**截断伪差**，非真实提前（本报告以 dev stdout ms 取代该字段做段账）。
- **两个收敛口径并列**：`mb2_t_conv`（双计数器 DOM 收敛采样，间隔 ~0.32s）与 `lifecycle first_failed`（另一 IPC，采样 0.03~0.3s）。二者可有 0.1~0.3s 错位（如 R3：DOM 3.804 / lifecycle 4.129）。

### B.2 分段用时表

**R1（click 00:32:39.340；t_conv 3.412s）** — 证据：dev stdout 23959-24393 / 核日志 370450-370461 / 探针 r1 JSON

| 相对时刻 | 事件 | 来源 |
|---|---|---|
| +31/+35/+41ms | P2 stopGovernanceChild ×3（task1/task2/gov） | dev 39.371/.375/.381 |
| +46/+48ms | gov 治理确认失败 / 回退会话流失败 ⇒ P1(gov) ok:false unknown | dev 39.386/.388 |
| +480ms | 级联轮 P2 ×4（含孙辈） | dev 39.820/.821 |
| +743~+1648ms | task 短路线 ×4（含级联轮重复预检） | dev 40.083/40.317/40.733/40.988 |
| +1535ms | 核 cancel gov（级联重入成功） | 核 40.875Z |
| +1625ms | 核 cancel task2 | 核 40.965Z |
| **+1697ms** | **核 cancel task1（front 终点）** | 核 41.037Z |
| +2151ms | P3 孙辈（kZs，status undefined） | dev 41.491 |
| +2461ms | lifecycle gov = failed/human_aborted | 探针 |
| +2483ms | P1 completed task2 ok:true failed | dev 41.823 |
| +2648ms | P3 gov（aa1b，`execution_failed`；级联轮直停，**无 P1 包装**） | dev 41.988 |
| +3163ms | P1 completed task1 ok:true failed | dev 42.503 |
| **+3412ms** | **lifecycle task1 = failed（= t_conv，tail 终点）** | 探针 |
| +3799ms | cascade stop 落账 | dev 43.139 |
| （探针） | P1 log elapsed：task2 2.0s / task1 3.0s；click→lastdone 2.7s；stall 2.373s | r1 JSON |

**R3（click 00:38:58.102；t_conv 3.804s）** — 证据：dev stdout 27071-27397 / 核 371343-371358

| 相对时刻 | 事件 | 来源 |
|---|---|---|
| +12~+19ms | P1/P2 ×3 | dev 58.114-.121 |
| +703/704ms | 级联轮 P2 ×4 | dev 58.805/.806 |
| **+869ms** | **核 cancel gov（首停一次成功，快路径参照）** | 核 58.971Z |
| +1414~+1673ms | task 短路线 ×3 | dev 59.516/.551/.775 |
| +2099ms | P3 gov ok:true `execution_failed` | dev 00:39:00.201 |
| +2220ms | P1 completed **gov** ok:true failed（首停一路成功） | dev 39:00.322 |
| +2290ms | 核 cancel task2 | 核 39:00.392Z |
| +2451ms | lifecycle gov failed | 探针 |
| **+2503ms** | **核 cancel task1（front 终点）** | 核 39:00.605Z |
| +3180ms | P3 孙辈（status undefined） | dev 39:01.282 |
| +3845/+4065ms | P1 completed task2 / task1 ok:true failed | dev 39:01.947/02.167 |
| **+3804ms** | **mb2 DOM 收敛（t_conv；lifecycle task 为 4.129s）** | 探针 |
| +4411ms | cascade stop 落账 | dev 39:02.513 |
| （探针） | P1 log elapsed：3.0s/4.0s；click→lastdone 3.9s；stall 2.093s | r3 JSON |

**R2（click 00:33:30.702；未收敛）** — 证据：dev 24978-25262 / 核 370551-371237

| 相对时刻 | 事件 |
|---|---|
| +20~+25ms | P2 ×3 |
| +33/+35ms | gov 双发失败 ⇒ P1(gov) ok:false unknown（+36ms） |
| +355ms | `Eureka invocation aborted by client`（主中断 fetch 发出：31.057） |
| +823/824ms | 级联轮 P2 ×4 |
| +837/+838ms | gov **第二轮双发再次失败** |
| +908~910ms | 核 cancel 批：main + task2 + 孙 + task1（**不含 gov**） |
| +1088~2000ms | task 短路线 ×3 |
| +4020/+4424ms | P3 任务子 ×2；+4518/+6286ms P1 completed |
| +4612ms | lifecycle task1/task2 = failed（tasks 正常收敛） |
| +6890ms | cascade stop 落账 |
| **+4m07.2s** | gov「exiting loop」（自然收尾）；+4m07.7s 治理结算 execution_failed |
| （探针） | t_conv=null；stall 8.514s；MB-6 regress_n=27 |

### B.3 段账结论（为什么 >3s）

```
t_conv = front（click→最慢子 kernel cancel） + tail（cancel→DOM 收敛观测）
R1:  3.412s = 1.697s + 1.715s
R3:  3.804s = 2.503s + 1.301s（若按 lifecycle 口径 tail=1.626s）
```

- **front 组成**（R1/R3 同构）：
  1. P1 派发（渲染→主进程）：~10-40ms；
  2. **短路预检腿**（腿①DB + 腿②③并行桥/核对账）：首条短路线落盘 R1 +0.743s / R3 +1.414s。C1-3d 设计常态 50~150ms（c1_3d_timing_sim §四），实测**风暴窗膨胀 ~10×**（每腿桥 GET 的 RTT 与 1.5s 上限同一量级）；
  3. **会话流 POST→核 abort**：短路线落盘→cancel 的差 R1 ~0.65-0.95s / R3 ~0.88s（含桥 accept 排队 + 桥→核响应滞后）；
  4. 参照：gov 无预检，R3 cancel +0.869s 即「若免预检可多快」。
- **tail 组成**：
  1. `interrupt` 响应等待（桥/核滞后：R1 gov 436ms、R2 main 1.5s 级的实测滞后窗）；
  2. **confirm 轮询**：每拍 = 桥 GET `/api/session/status`（`getKernelBusySessionIds`）+ 50ms 睡眠（常量 :159-160；调用点 :3546-3547 / :3577-3578），需 ≥1 拍见 idle；风暴窗每拍 RTT 数百 ms ⇒ 数拍即 0.5~1.2s；
  3. 状态迁移→lifecycle IPC→渲染采样量化 ~0.32s。
- **结论**：两个大头（预检/会话流 RTT、confirm 尾）被**同一宏观因素**支配——点击风暴下的桥+核 RTT 膨胀。常态设计值（停链 ≤1.8s 目标、C1-3 预期 ~1.0-1.5s）在风暴窗内不可达；**先治风暴（桥饱和/请求量），再谈单点微调**。

### B.4 可压缩点候选清单（按收益/风险排序）

| # | 候选 | 预期收益 | 风险 | 改语义？ | 备注 |
|---|------|---------|------|---------|------|
| C3 | **桥 accept 容量硬化**（同 F2：backlog/worker/计数器） | 根因级：消除即拒；front/tail 的 RTT 全链路稳定化（潜在 -0.5~-1.5s 综合） | 中 | 否 | 与批 B 同体；需饱和红先证 |
| C1 | **busy 轮询 coalescing / 短 TTL（100~200ms）**：同窗多子/多轮询合并一次桥 GET（含预检腿③与 confirm 尾共享快照） | tail -0.3~-0.8s | 低-中 | 否（TTL 需标定：恒 busy 不得误报为 idle） | 常量须走两跑制红先证 |
| C2 | **预检去重**：同停止周期内 `shouldShortCircuitTaskStop` 结果 in-flight/TTL 复用（现 P1 轮+级联轮各跑一次；R1 4 条/R3 3 条短路线） | 降全局风暴（间接压 front/tail）；单独延迟收益小 | 低-中 | 否（只去重只读判定，fail-safe 不变） | 缓存键须含 child+停止周期 |
| C4 | **收敛观测 push 化**（coordinator lifecycle 变更→IPC push，替代 0.3s 采样） | tail -0.1~-0.3s | 低-中 | 否 | 触 F18/F16 呈现链 |
| C5 | 桥内首停轮询上限降（10×200ms→3×200ms） | 在飞 gov 场景 -1.4s 级（R2 类） | 中 | **是**（结算时机提前） | 桥批评估项 |
| C6 | stopping 期接受核终态事件直接结算 | tail 可至 ~0.1s | 高 | **是** | 需重构订阅保留（stop 时 generation++ 弃事件，:167/:278-284）；不建议本批 |
| C7 | cause + 计数器观测（同 F5） | 0（为复归因） | 极低 | 否 | 必带 |

### B.5 R2 未收敛的阻塞链 + R3 前门影响复核

- **未收敛机制**：gov 块无终态事件、停止链失败 ⇒ 双计数器保持 `stopping=1 / active=1 / terminal=2`（35 样本直到 15.4s 窗末；MB-6 27 个坏样本）；15.4s 内无收敛 ⇒ t_conv=null；`stall=8.514s`。
- **R3 前门影响链（复核摘要 ~3.5min）**：
  - 前门样本（探针 `excl_pre.3`）：`00:34:19 busy=2` → `00:36:49 busy=1` → `00:37:20 busy=1` → **`00:37:50 busy=0`（放行）**；
  - gov 子自然结束 00:37:37.9 + 治理结算 38.4s ⇒ 与 37:50 放行吻合（gov 占 busy 至末段）；
  - **复核**：摘要「~3.5min」= 前门采样区间 00:34:19→00:37:50 = **3m31s（一致）**；若以 R2 点击为起点计 = 00:33:30.7→00:37:50 = **4m19s**；R2 click→R3 click 全程 **5m27s**。
  - `busy=2` 的**第二源**：同核他线（run=50434705 族，00:33:13–00:34:20 仍在建子会话）活动——00:34:19→00:36:49 间消解其一；细分未归因（登记，§四-3）。

---

## ③ 建议批次划分（缺陷批 vs C2 并入 vs 独立）

| 批 | 内容 | 依据 | 建议 |
|---|------|------|------|
| **批 A：缺陷批（先行·独立）** | F1（治理两停补 250ms 重试）+ F5（cause/计数器观测）+ 通道 A 注入用例 + b63c 复跑 | R2 类 = 正确性缺陷（不可中止 + 4min 残留）；修复面小、幂等已证 | **独立**。不与 C2 性能目标绑定（验收口径不同：A=「失败可被兜底救回」，C=「t_conv 数字」），避免性能调优拖滞缺陷修复 |
| **批 B：桥饱和硬化（独立）** | F2/C3（backlog/worker/指标）+ 饱和压测红先证 | 根因面（accept 队列）；且为 C2 的最大杠杆 | **独立**（桥=核适配层关键路径，风险面与 A 不同；可并行论证） |
| **批 C：C2 收敛压缩（独立实验批）** | C1+C2（+C4 评估）组合；复跑 b63c 验证 | 段账显示单点难达 ≤2s；组合后预期 -0.6~-1.3s | **不建议并入 A**。先做 C1/C2（语义不变/近不变）；若仍不达 ≤2s，再评估 C5/C6（改语义，须人类裁决）或重议 C2 线 |
| 不建议 | C6（stopping 期事件确认）入本批 | 需重构订阅保留 + 改 T-13 语义 | 另立评估 |

---

## ④ 不可判定项与验证设计建议

### 四-0 本报告器械自检（观测动作发生性）
- 已实测存在：R2 四发失败 warn（dev ms：30.735/.737、31.539/.540）；桥全夜对该 sid 仅 1 行（prompt_async）；核 cancel 批不含该 sid + 985e 续跑至 16:37:37.929Z；治理快照 execution_failed/00:37:38.364；R1/R3 段账各行（dev stdout 行号已录）；探针 JSON 字段（t_conv/stall/MB-6）与聚合 verdict 一致。
- 未发生动作：零进程操作、零产品/探针写、未再跑任何测试。

### 四-1 不可判定项（显式登记）
1. **`fetch failed` 的确切拒绝机制**（undici `.cause`：ECONNRESET / ECONNREFUSED / socket closed…）——catch 未落 cause，**当前不可判定**；主判=桥 accept 队列瞬时饱和（三源互证），但排除「其他本机网络层瞬时拒绝」需补观测（F5）。
2. **R2 核 cancel 批（31.610-.612）的触发源精确定位**：主判 = 主会话中断（aborted-by-client，31.057 发出）经桥排队后于 ≈31.6 送达（核 cancel 31.610 反推）；但桥响应日志滞后（33.138/33.348）使该链条不能排他直证；备选 = 其他核内传播源。登记（与 B6-2.0 §九-2/3 同族）。
3. **R2 前门 busy=2 的第二源**细分（未定位到具体 session id）——候选 = 同核他线 run=50434705 族（登记）。
4. **桥-核响应滞后（0.4~1.5s）中桥 worker vs 核事件循环的占比**——未分离（影响 C1/C3 收益估算的精度）。
5. **C6 路径的可行性**（stop 的 generation++ 会丢弃在途事件）——须重构，未评估。

### 四-2 验证设计（红先证 / 复跑口径）

**F1（治理两停重试）**
- 通道 A（单测，复用 `EurekaAgentService.c13ShortCircuit/e1e2.test.ts` 骨架）：① 红侧（改前）= mock fetch「首败次成」→ 断言 `stopGovernanceChild` 终态 failed/succeeded ⇒ 期望 AssertionError（改前落 unknown）；② 绿侧（改后）通过；③ 全败侧 = fetch 恒失败 → 断言有界 unknown + 尝试次数 = 配置；④ 首停失败+回退成功、首停成功不触发回退（调用序 spy）。
- 通道 B（b63c 复跑）：三轮 + 排他窗 + I7/I8 不变；新增**条件机判**：若出现 `session-stream interrupt failed`，则同一 sid 桥日志须出现 ≥2 条 interrupt 入站（重试证据）或最终 lifecycle ∈ {failed, succeeded}；全败时须有 attempts 计数落盘。注意 R2 形态随机——判据不得要求「每轮都触发失败」。

**F2/C3（桥饱和硬化）**
- 饱和红先证：**隔离桥实例**（`EUREKA_BRIDGE_PORT=0` 嵌入模式，不碰 dev 实例）→ 固定小 backlog + 并发 N 连接施加队列压力 → 红侧复现「部分连接即拒」（拒绝计数 >0 且与并发度相关）；绿侧（硬化参数）同压测拒绝 = 0。器械自检：区分「器械自身连接超时」与「服务端拒绝」（错误类型/计数分开）。
- 语义回归：既有 bridge 单测全量 + `/healthz`/`interrupt`/`status` 端点契约不变。

**C1/C2（压缩项）**
- 通道 A：计时断言（注入 RTT/恒 busy 场景：断言 TTL 内轮询合并次数、恒 busy 不误报 idle——红侧两跑制 for 新常量）。
- 通道 B：b63c 复跑（≥3 轮），对比 `t_conv_all/stall_worst/c13` 与**段账 ms**（dev stdout 解析已证明可行，直接算 front/tail，不再依赖秒级 JSONL）。
- 红先证：每个新常量（TTL 值、去重窗）沿用「反事实断言红 + 正向绿」。

**复跑口径保持**：b63c 三轮同构场景 + 排他窗（busy=0 + f21 new=0）+ I7 器械自检 + I8 对（RED 有效 + GREEN 判产品）。

### 四-3 记录口径修正（本报告引入）
- 勘误①：R1 治理子首轮**双发全灭**（原摘要「×1」按 E1 单线计数）；「R1 无实际影响」结论不变（重入救回）。
- 勘误②：探针 `task_p1_log_elapsed.req_rel_s` 负值 = 秒级截断伪差（本报告以 dev stdout ms 口径替代）。
- 复核①：「R3 前门 ~3.5min」= 采样区间 00:34:19→00:37:50；以 R2 点击为起点 = 4m19s（双口径并列）。

---

## 附录 A：证据文件与复算命令

| 文件 | 用途 |
|---|---|
| `test_reports/f20_live/wave/b63c_20261008_003129.json` + `b63c_r{1,2,3}_20261008_003129.json` | 探针总账/逐轮（verdict、mb2、lifecycle_poll、c1_3、storm、MB-6） |
| `test_reports/f20_live/b6/b6_3_final_rerun_summary.md` | 摘要（本报告勘误两处） |
| `%APPDATA%\cherrystudioDev\logs\app.2026-10-08.log` | 主日志（行 6376/6377=R1 失败对；6680/6681、6705/6706=R2；7850=R3 cascade） |
| `test_reports/f21/r9/fixf/start_dev_restore_stdout.log` | 主进程 ms 级（23959-24393=R1；24978-25262=R2；27071-27397=R3） |
| `modules/模块0_核适配层/data/logs/bridge.log` | 桥 access/httpx（5079449-5079480=R1 窗；5079596-5079661=R2 窗；985e 全夜 217 行零入站中断） |
| `C:\Users\jopsa\.local\share\opencode\log\opencode.log` | 核（370450-370461=R1 cancel；370551-371237=R2（985e 0→13 step、无 cancel）；371343-371358=R3） |
| 治理快照（只读查询） | `f20b63b-gov-{xa0jjh,2oo8a9,4o8zvl}` |
| 前置分析 | `b6_2_0_sideeffect_overlap.md`（§五 fetch failed 形态、§九-4）、`b6_3_block_degradation_analysis.md`（R3 外因）、`c1_3d_timing_sim.txt`（C1-3 设计数字） |

复算示例（PowerShell / Python）：

```powershell
# R2 四发失败（ms 级）
python -X utf8 -c "p=r'D:\eureka_agent\test_reports\f21\r9\fixf\start_dev_restore_stdout.log';[print(i,l[30:110]) for i,l in enumerate(open(p,encoding='utf-8',errors='replace').read().splitlines(),1) if 25000<i<25120 and ('interrupt failed' in l or 'Failed to interrupt' in l)]"
# 桥全夜该 sid 的入站中断零证
python -X utf8 -c "p=r'D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log';[print(i,l[:180]) for i,l in enumerate(open(p,encoding='utf-8',errors='replace'),1) if 'ses_ee8c985e' in l and ('interrupt' in l or 'POST' in l)]"
# 核 cancel 批（R2）与 985e 无 cancel
python -X utf8 -c "import os;p=os.path.expanduser(r'~/.local/share/opencode/log/opencode.log');[print(i,l[:140]) for i,l in enumerate(open(p,encoding='utf-8',errors='replace'),1) if '2026-10-07T16:33:3' in l[:25] and ('cancel' in l or 'ses_ee8c985e' in l)]"
```

## 附录 B：红归因锚三件套（R2 未中止）

```yaml
red_attribution_anchor:
  defect_stack:
    - "EurekaAgentService.ts:3351 catch → 'F20-E1 session-stream interrupt failed'（网络级失败唯一落点）"
    - "EurekaAgentService.ts:3216 catch → 'Failed to interrupt governance child session (confirmed)'"
    - "缺口：两处仅落 error.message，未落 error.cause（拒绝类型不可判，F5 修复项）"
  log_line:
    - "dev stdout：00:33:30.735/.737 与 00:33:31.539/.540 四发 fetch failed（两轮×两发）"
    - "bridge.log：该 sid 全夜零入站中断 POST（唯一行 = prompt_async 出站）"
    - "kernel：cancel 批 16:33:31.610-.612 含 main/99232/993a9/98af，不含 985e；985e step0→13 至 16:37:37.929 exiting loop"
  state_snapshot:
    - "治理快照 f20b63b-gov-2oo8a9：status=execution_failed / error=「目标文件不存在：」/ updated 00:37:38.364（非 human_aborted）"
    - "UI：gov 块 writing；stopping=1/active=1 至窗末；MB-6 regress_n=27；stall 8.514s"
  attribution_argument:
    - "『未中止』的触发路径 = 两停 POST 在点击风暴瞬间被连接级拒绝（ms 级 ×4）+ 该路径无重试 + 无核内传播兜底 + 无事后重入；三件套排除『探针目标设置错误』与『子会话自然完成导致误判』——985e 因外部停止失败而继续执行 4m07s 并以执行错误自然收尾。"
```

---

## 三段交接

1. **工程过程**：显式调用 popper-sword-coding → 目标 A：发射位（EurekaAgentService.ts:3351/3216）→ 调用链逐段 file:line（IPC→TS→桥→核）→ ms 级时间线三源互证（主日志/dev stdout/桥/核）→ 机制三层表述 + 勘误 → 修复候选 F1-F5。目标 B：读三轮证据 JSON + dev stdout ms + 桥/核日志 → 段账表（R1/R3 + R2）→ 压缩候选 C1-C7 → 批次建议。
2. **交接状态**：**已完成**（分析交付、报告落盘）。未闭合项 = §四-1 五条不可判定（其中 1/2 为关键，待 F5/F2 批次补证据）。
3. **最终结果**：A = R2 根因链闭合（file:line + 三源证据 + 红归因锚三件套），修复推荐 F1+F5（缺陷批）/F2（独立批）；B = 段账（front 1.70/2.50 + tail 1.71/1.30），压缩推荐 C3>C1>C2>C4，单点难达 ≤2s 需组合复测；批次划分见 §③。
