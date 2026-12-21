# f34 · Subagent 无响应仲裁（Madoka 卡死守卫）· 长程接力锚点（note.md）

> **V10.3 冻结覆盖（2026-10-23）**：旧“父 kernel user 消息命中”= 违规证据，不是通过；f34 final 归 W1-β R2 + 串行 infra train；root auto 仅 fake，不能判真实绿。**R0-M13 修订包已交付（G0-r2）；GN-004 阻断 P0/P1 修复批已落、待复审；R0-M13 已闭合（警示放行级）；R1~R5 未启动**。见 [W1-β 波次重排](file:///d:/eureka_agent/.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md)。

> **M13 覆盖（2026-10-23 已裁；G0-r2 修订批同步）**：终止语义 = 单条 **`TerminalRecord`**（`frameId / idempotencyKey / targetSessionId / parentSessionId / scope / affected / actor / state / cause / requestedAt / confirmedAt / evidence / note? / tags? / reasonCode?`），载体 = **`ClusterTerminateResult.record`**；M2（task error/tool_result）/ M3（后台 task-result continuation）/ M4（terminate IPC）/ M9/M10（事件/状态）均为**同一 record 的投影**；C2/C3 **不再分 frame/receipt 两套**；`parentProjection` 常量（`userMessagesAdded=0` 等）**下沉为测试断言，不作 schema 字段**；**UI 单步 terminate（一次携带 `note/tags/reasonCode`），不再第二步 `sendParentMessage`**；`subagent_state` **不加** `cause`，`subagent_signal` **不加** terminal。（本文旧称「原子终止帧」= 单条 `TerminalRecord` 的同义表述，不另有独立 frame/receipt 语义。）

> **H4=A（措辞修正）**：仅 root 自身 continuation 可以走 user message；**禁止 child→parent 的裸 user prompt；允许结构化 terminal projection / tool_result / frame**。M3 后台注入必须是 kernel 生成的 task-result continuation（`synthetic:true` + `taskResult:true` + `frameId`），不是 child→parent 裸 prompt。

> **锚位**：f34 支线**交接锚点**（rules-5 §二 三段交接 / §三 note 元原则）。
> **定位**：跨断面接力——后续 agent 只读本文件即知「做到哪 / 为什么 / 未闭合 / 从哪接」。
> **修订记录 v1（2026-10-19）**：初版；含**缺陷定位登记**与**嵌套委派级联分析**（回应人类 2026-10-19 指令「确认子/孙/多重嵌套委派是否仍存在卡死导致整个集群卡死；确认问题是否已清晰定位记录进支线内」）。

---

## ① 工程过程（已完成，按顺序）

1. 人类 2026-10-18 立项指令（15min 无活动 → 强制终止 + 上级「疑似卡死」上报；判「没反应」非总时长；特批参数；全类型全覆盖）→ 落 `spec.md` v1。
2. 2026-10-19 三次卡死实证（f31 L1 ×2 = case 0/case 1；f24 L1 = case C）→ 归因档 `.trae/documents/20261019_模块0_subagent卡死归因与防卡规范.md`（R1~R6 防卡规范 + f34 需求输入）→ spec 补 case 0 复盘 / case 1 / case C。
3. 2026-10-19 人类追加指令 → 本 note 新增 **⑦ 缺陷定位登记** + **⑧ 嵌套委派级联分析** + **⑨ 需求增补**。
4. 2026-10-19 人类规划批准（「F34 涵盖本工程 + eureka，支线下分两条独立支线」；「W1∥ 并行启动 F34 B0 设计」）→ **B0 机制设计产出 = `ledger/B0_design.md`**（机制总纲 + F34-E/F34-D 拆分 + 双通道 + 决策点①~⑥ + 分层闭合判据）+ spec §八 + tasks §〇/§四。

## ② 交接状态（三值）

- **未闭合**——四锚齐（spec ✓ / topology ✓ / tasks ✓ / checklist ✓ + `note.md`）+ **B0 设计 v7 已产出（`ledger/B0_design.md`）**；**GN-004 一~十三审**（十三审警示放行，无硬阻断）→ **C-f34-1 = 人类 2026-10-20 批准（「批准，进入实现」）** → **B2 实现已完（P1/P2，2026-10-22；本条历史时点原为“进行中”）**。
- 三值：B0 设计 = **已定稿并获批（C-f34-1 满足）**；实现（E/D 分线）= `进行中（P1）`；双通道 = `未开始`；**f36（核独立看护）= 已立项（加入 W1-β）**。

## ③ 做到哪了

立项 + 三次卡死案例登记 + 防卡规范（R1~R6）就位；**机制设计草稿在 spec §三**；**本 note 完成缺陷定位与嵌套级联的显式化登记**（此前仅隐含于归因档 §三-1「不区分父/子/主会话」）。**B0 设计 v7 已产（`ledger/B0_design.md`；GN-004 一~十三审；十三审警示放行 → 待人类批准）。**

## ④ 为什么

- **判据 = 「无活动」而非「总时长」**：case 1 证明「子任务已完成但父调用未恢复」（父静止、子正常）——只看子任务状态/进程状态会漏判，故必须取「会话 last-activity」为唯一判据，且作用于**每一层会话**。
- **检测器独立于被监控对象**：case A 桥/核/脚本卡死时检测器仍须存活（I2）——落点倾向 U0 桥侧看护 / 主进程服务，与「桥独立看护（方案 b）」同源纪律。

---

## ⑦ 缺陷定位登记（问题是否已清晰定位）

**结论：已清晰定位，且已记录进支线（f34）与归因档。**

| 项 | 内容 |
|---|---|
| **缺陷层** | **引擎层**（opencode 工具调用路径）——非 f24/f31 单支线、非 bash 专属 |
| **内核缺陷** | **工具调用（`task` / `bash`）挂起或返回 error 后，父（执行）会话不能恢复**；父调用等待无界（无超时仲裁） |
| **判据证据** | **case C**（2026-10-19 14:31，f24 L1）：**守了 R1（单 task、无并行、无 bash 混发）仍卡** → 排除「并行/bash 专属」，确证核心 = 「task 调用 error 后父会话不能恢复」。case A（bash 管道持有）、case B（并行 task + 长跑/error）为诱因形态 |
| **级联成因** | 父会话**阻塞式等待**子调用 → 父无 part 增量（静止）→ 若父为更上层的子会话，则上层同样阻塞等待 → **逐层向上传导，直至主线程（根）冻结 = 整个集群卡死** |
| **记录落点** | 归因档 `.trae/documents/20261019_模块0_subagent卡死归因与防卡规范.md`（§一现象/§二根因分层/§三需求输入/§四落地）+ 本支线 `spec.md`（case 0/1/C 三案例 + I1~I7）+ 本 note ⑦⑧ |
| **修复归属** | **f34 = 机制修复**（无活动仲裁）；R1~R6 = 缓解纪律（非根治，case C 已证） |

## ⑧ 嵌套委派级联分析（子 / 孙 / 多重嵌套）

> 人类关注点：**子委派、孙委派、多重嵌套委派是否仍存在「卡死 → 整个集群卡死」？**

**分析结论：**

1. **不产生新的缺陷种类**——嵌套不改变引擎缺陷本身；无论单层或多层，卡死本质同源（见 ⑦）。
2. **但会放大恢复代价**：若无仲裁，**任一层**卡死都会经「阻塞等待」传导至根（因每层的父都在同步等待子），故**整个集群卡死**在多级下同样成立。
3. **级联可被「逐层解开」的必要条件 = 检测点覆盖每一层**（含**中间父会话**——既非叶也非根）。归因档 §三-1 已声明「仲裁对象 = 所有会话的 last-activity，**不区分父/子/主会话**」，即检测点在**每一层**，此点**成立**。
4. **有界性**：逐层解开时，最坏恢复时间 ≈ **深度 × 窗口**（默认 15min/层）。3 层 ≈ 最坏 45min 才完全解开至根。**这是当前设计的固有边界**，需显式登记（见 ⑨ R-c）。
5. **case 1 的关键印证**：卡死点常在**父**（父等待未恢复、子已正常完成）→ 故检测**不能只挂叶**，须挂**所有层**；若只监控叶，case 1 形态将**漏判**。

**因此：「子/孙/多重嵌套卡死导致集群卡死」的问题依然存在（机制修复前），且已清晰定位；f34 的无活动仲裁是全层覆盖、可逐层解开的修复。**

## ⑨ 需求增补（本分析对 f34 spec §三 设计草稿的输入 · 供 B0 设计并入）

| # | 需求 | 理由 |
|---|---|---|
| **R-a** | **仲裁作用于每一层会话**（根 / 中间父 / 叶一视同仁） | ⑧-3/⑧-5：保证多级级联可被逐层解开；仅挂叶会漏判 case 1 形态 |
| **R-b** | **逐层解链语义**：某会话窗口期满 → ①终止该会话 ②向其**直接上级**发「疑似卡死」结构化信息 → 上级若被阻塞等待，则其自身窗口亦将触发 → 链式向上直至根可继续 | ⑧-2/⑧-4：把「级联卡死」转为「级联解开」 |
| **R-c** | **有界性声明**：多级最坏恢复 ≈ 深度 × 窗口；须支持**向上跃迁通知**可选增强（子卡死可越级直达根）或按需缩短窗口，以压缩多级恢复时长 | ⑧-4 固有边界显式化 |
| **R-d** | **测试须含多级嵌套用例**（不止 case 0/1 单级）：叶静止 → 中间父静止 → 根解脱；短窗口验证 | C-f34-3 双通道需覆盖嵌套形态 |
| **R-e** | **检测器覆盖「中间父会话」须显式**（非仅由「所有会话」隐含） | 消除歧义 |

## ⑤ 未闭合项（显式，非沉默）

| # | 未闭合项 | 性质 | 处置入口 |
|---|---|---|---|
| U1 | B0 机制设计（信号源 / 检测器落点 / 参数 / 动作 / 降级） | **已完成（v7，十三审警示放行 + 人类 2026-10-20 批准 C-f34-1）** | —（转入 B2 实现） |
| U2 | 信号源择优 | **已裁 = 核 SSE 主（桥备 / DB 兜底）** | — |
| U3 | 检测器落点 | **已裁 = E 混合 / D 独立进程+守护** | — |
| U4 | 「向上跃迁通知」 | **已裁 = 后置（④=B 逐层）** | — |
| U5 | 特批参数形态 | **已裁 = per-task 特批（动核 K-11）+ 审计留痕（N7）** | — |

## ⑥ 接续入口

- **接续（历史时点 2026-10-20；C-f34-1 已批准）**：B2 实现已完（P1/P2，2026-10-22）；**当前接续入口见 §⑥ 末段**，不是本条。P1 = K-3a/K-4/K-5/K-6/K-7/K-9/K-11，P2 = K-1/K-2/K-3b。
- **第一入口**：`spec.md §一~§四 / §七 / §八 / §九` + **本 note ⑦⑧⑨⑪ + §⑮ 人类决策** + **`ledger/B0_design.md` v7 + `ledger/v3/**`**。
- **完成路径**：B2 实现（P1 → P2）→ 双通道（C-f34-3/4，含 R-d 多级嵌套）→ 锚点登记（C-f34-5）。
- **协同**：检测器落点若涉桥/主进程共享面 → `cross-branch-coordination`；与在飞线（f24/f30/f31/f33）协同资源窗口。

## ⑩ 终态处理

- 当前：**未终结**。终态条件：C-f34-1~5 全满足 + 双通道含多级嵌套用例全绿 → 标注「吸收完毕」，可归档。

---

## ⑪ 现状鲁棒性盘点（2026-10-19，回应人类「eureka 能否解决 / 如何阻止再发生」）

> **结论：目前 eureka 内不存在「会话级无活动仲裁 + 汇报上级 subagent」的系统级机制；f34 仅立项、未实现。**

| 层 | 现有装置 | 覆盖 | 缺口 |
|---|---|---|---|
| **eureka 产品 · 根回合** | `EurekaAgentService` **turn watchdog**（`EUREKA_TURN_WATCHDOG_IDLE_MS` 默认 **90s**；stalled → 失败关闭；busy 窗上限 `MAX_BUSY_WINDOWS` 默认 **20 ≈ 30min** → 失败关闭；completed → 对账收口） | **仅「根回合」**的「无事件」保底（≈最坏 30min 失败关闭）+ 与核证据对账 | 回合级；**只对账、不终止会话**；**不汇报父 subagent**（根无父）；**不清理悬挂的子孙会话** |
| **eureka 产品 · subagent 会话** | —（无） | — | **无**会话级无活动仲裁 |
| **dev 执行面（本 agent 运行所在）** | —（无） | — | 三次卡死（case A/B/C）均在此层，**无任何看护** |
| **纪律** | R1~R6（归因档 §二） | 缓解 | 非根治（**case C 单 task 亦卡已证**） |

- **缺口本质**：引擎层缺陷（`task` 调用 error/挂起后**父会话不恢复**）→ 父**阻塞等待**逐层传导至根 = **集群卡死**。
- **f34 定位**：**外部会话级仲裁**（15min 无活动 → 强制终止 + 汇报上级；全层覆盖 + 逐层解链），**非修引擎**；修引擎属**内核定向改动**（I1，需人类裁决）。
- **保底路径（当前）**：仅 R1~R6 纪律 + 上述回合级 turn watchdog（不覆盖 subagent 会话级）。**根治路径 = f34 实现；B0 设计 v7 已产（十三审警示放行 → 待人类批准）。**

---

## ⑫ 审查记录（B0 设计 · GN-004）

### B0 一审（2026-10-19）= **阻断（BLOCKED）**

- **task_id** = `ses_eac74738affeOft41YeeAJuFyd`。
- **阻断三项**：
  - **B1**：§一判据「每层会话各自 last-activity」会**误杀正在等待合法长子任务的父会话**（父阻塞在 `task` 上时子产出不算父 part；case B 子跑 21min）→ 须引入**树级活动豁免**。
  - **B2**：`per-dispatch hangWindow` **无实现面**（核 `task` 工具 schema 在 opencode 基线内，基线零改动）→ 须并入 `subagent_limits` 契约（s0601）或降级实例级/env。
  - **B3**：终止动作 `abort/delete` 混用（`delete` 毁证据；`abort` 在 runner 已消失时**静默 no-op**；无终止确认/升级）→ 须**只 abort + 确认 + 升级 + 单会话作用域**。
- **其余缺口**：I1 活动信号歧义（SSE `server.heartbeat` 10s；`delta` **不落库**）；I2 检测器存活矩阵缺；I3 F34-D 漏根会话；I5 参数化不可实现；I6 误伤核心场景未覆盖；I7 红先证单向；R-c 有界性论证不足；5.3 信号契约未登记（新枚举须 s0601）；5.5 **既有资产未盘点**（`u0_subagent_state.reconcile_stale` 30min→unknown；`subagent_limits.timeouts.blockedMs=300s`+`BLOCKED_TIMEOUT_POLICIES` 禁静默悬挂）；5.6 与 turn watchdog 关系未写（非复用而是**新组件**）；检测器生产生命周期未声明（常驻与 §4.16 规则4 冲突）。
- **决策点问题**：①~⑥ 多不可裁决（缺选择判据/存活矩阵）；③ 含「其他」= 违反 EC-7；**缺 8 项关键决策**（活动白名单 / 父等待豁免语义 / abort vs delete / 终止确认升级 / 信号契约落点 / 参数宿位 / 所有权谓词 / 根终止授权）。
- **GN-004 指出须人类裁定**：父等待合法长子任务是否算「没反应」；根会话终止授权；共享面协同锚点。
- **处置**：出 `B0_design.md` **v2** 修正 → 复审（见 §⑫）。

### B0 二审（2026-10-19）= **阻断（BLOCKED）**

- **task_id** = `ses_eac4f698dffeN8K7M2PCw72j5W`。
- **B2 基本闭合**（`subagent_limits.timeouts.*` 可自动加载；核 task schema 确无参数字段）；**B1 部分闭合**（树级豁免方向对，但落不了地）；**B3 未闭合**。
- **三项硬阻断（引擎级，非设计可绕过）**：
  - **BLK-1**：核 `abort` **必然级联取消后代 task job**（`run-state.cancel` → `cancelBackgroundJobs` 按 `parentSessionId` 递归，`run-state.ts` L77-143；`task.ts` L272-285 前台注册子 job）⇒「只终止本级、不连带整树」在**核基线零改动**下**不可实现**。
  - **BLK-2**：**「疑似卡死」无信号承载**——`subagent_signal.schema` `additionalProperties:false`（L13）+ **无 payload 字段**；且**被阻塞的父会话收不到任何消息**（case C）⇒「上报直接上级」**运输路径未定义**；`task` 取消错误是通用 `"Task cancelled"`（`task.ts` L328）非结构化。
  - **BLK-3**：**信号源词表错配**——U0 桥**重写**事件名（`message.part.updated`→`session.next.*`，`u0_kernel_adapter.py` L1569-1612）；`delta` **不落库**（DB `%delta%`=0）又是**唯一流式活动** ⇒ v2 白名单按桥流**采不到活动**→ 全量误杀。
- **新引入问题**：① 无**活跃态谓词**（空闲/等待人类会话会被判疑卡死 → 周期噪声 + 无意义 abort 确认）；② **树级豁免无上界**（任一后代活跃则祖先永不触发，未声明）；③ 决策点「各带判据」不成立（无判据列）；④ `⑩ [B] 调整` = 开放填空（回归 EC-7）。
- **遗漏既有资产**：cherry **停止级联/会话树派生**（`EurekaAgentService.ts` L5047-5248）、**`ChildSessionCoordinator` 停止+确认 idle**（L4200+ / `ChildSessionCoordinator.ts` L163-206）、**kernel busy mirror**（L3631-3743）——F34 动作/确认的**现成资产**。
- **GN-004 §八 人类裁定点保持开放，未经裁定不得进入实现**。
- **处置**：出 **v3**（需先由人类裁定架构方向：级联终止是否接受 / 信号运输路径 / 是否允许定向改核）→ 三审。

### B0 三审（2026-10-19）= **阻断（BLOCKED）**

- **task_id** = `ses_eac1d4a7cffe9iNJZT2o4oydeG`。
- **已闭合**：**BLK-3**（词表/白名单/heartbeat/delta 正确）；**E-2 载体**（`Info.metadata` / `ToolStateError.metadata` 自由字段 → **零 schema 变更成立**）；placement 存活矩阵/freshness；tests 16+4 结构。
- **仍阻断/新发现**：
  - **BLK-1 未闭合**：存在**第三条级联线** `tool/task.ts:284`（`Effect.onInterrupt(() => ops.cancel(nextSession.id))`）——三审指出 `eng_terminate` 全集缺席；⇒ E-1「非递归」按 A-1/A-3/A-7 **不可实现**（须把 `task.ts:284` 纳入 A-3 抑制，或**采纳候选 D：Phase 1 只终止「最深沉默叶」**——叶级联为空，自洽）。
  - **★ 新机制矛盾（最重要）**：**仲裁器自身动作会重置被监控父/祖先的静默计时**——noReply 注入（`prompt.ts:1046` MessageUpdated / `:1060` touch→Session.Updated / part `updatePart`→PartUpdated）+ 终止子时父 task part 置 error（PartUpdated）→ 父/祖先「活动」被反复刷新 ⇒ **假豁免/假绿**，与 R-c 有界性、`tests.md` A-05/B-D 期望直接矛盾。须加「**仲裁/线束诱发事件不计活动**」条款。
  - **BLK-2 表述修正**：E-3 主路径应为**结构化取消原因（task part metadata）**；`noReply` 仅 best-effort；`promotion` 非信号路。**§13.3 错误**：加 `payload` 本身即须 **s0601**（非仅「新枚举」）。
  - **定稿未同步**：决策点 ⑮ 自相矛盾且无表项；④/⑥ 悬空；§七（`⑩[B]`/判据列）、§五（存活矩阵本体）、§十（v3 未验证项）、`spec.md I5` 仍为 v2。
  - **`/children` 裁定**：**存在**（`opencode .../httpapi/groups/session.ts:82,144-155`；`assets.md` 查错面）→ 删「待实测」。
- **授权留痕**：A-1~A-10 文件级逐项授权须补齐（人类已授权「定向改核」口径，实现前须落痕）。
- **处置**：出 **v4**（建议采 **候选 D Phase 1 叶级终止** 绕开 BLK-1 + 仲裁自扰排除条款 + §13.3 修正 + 定稿同步）→ 四审。

### B0 四审（2026-10-19）= **阻断（BLOCKED）**

- **task_id** = `ses_eabeec168ffehiMkSMd0me1v4Z`。
- **六项硬阻断 B-1~B-6**：
  - **B-1** Phase-1 目标谓词缺 `!awaiting_human`（自身+后代）/「后代无运行中 job」/根排除/tie-break → **可误杀等待人类的会话**。
  - **B-2** 仲裁自扰排除**不可落地**（`synthetic:'arbiter'` 非法（应 `metadata.arbiter`）；漏 `session.status`/`session.idle`）；与「下一窗口」及 A-05/B-D 期望矛盾；tests **未修**（假闭合）。
  - **B-3** BLK-2 行级引用不实（`task.ts:327-328` **不读** `cancelReason`，那是计划改动）；Phase-1 授权集排除 A-3/A-5 → 无法交付；`A-7 mode:"self"` **假保证**。
  - **B-4** §14.4 只是待办清单，**实体未同步**（§一/§四/§五/§七/§十/I5 等大量自相矛盾）；`assets.md` 的 `/children` 结论未更新。
  - **B-5** F34→F27 契约与 `f27_iface` **不一致**（字段/状态枚举/幂等 revision/owner/window/parent/result）；E/D 边界缺；M2 无定义；协同锚点回应为空。
  - **B-6** 重播种/freshness 未接入判定（缺 `known/seeded_at` → 重启后假杀）；树级上界未决；**静默长工具误杀**；根/状态不可达/tie-break 未定义。
- **根因判断**：**append-only 补丁**导致「声称已修、实体未同步」→ 必须**单一权威 v5 重写**（非追加）。
- **处置**：出 **v5（clean rewrite）** → 五审。

### B0 五审（2026-10-19）= **阻断（BLOCKED）**

- **task_id** = `ses_eabe2a756ffejSU59yjor9KzZH`。
- **已确认**：v5 是**单一权威重写**（非追加），B0 件内 §一/§四/§五/§七/§十/§十一/§十二 均已实际改写；`busy=type!=idle`、`metadata.arbiter` 合法、`task.ts:326-333/284` 行号属实、`/children`/`/session/status` 实存。
- **仍阻断（根因在锚点集层复发 + 安全判据/契约）**：
  1. **tests.md 未同步**：graceMs / A-03b / A-07b / A-01 mode 均未改（mtime 19:15 < B0 v5 20:22）→「声称已修、实体未同步」。
  2. **spec/note/tasks 陈旧**：spec §九/§八⑥、note §②③⑤⑥⑪、tasks §〇/§四 仍 v2/待三审。
  3. **f27 契约未采完整字段**：缺 `type/atMs/lastActivityType/lastSource`；`status` vs `state`；时间类型（ISO vs number）；IS2 预留实为 **B6**。
  4. **安全判据**：**D 侧 awaiting_human 无源**（dev 面无 U0/Madoka；核 pending 为内存态 → 可用 `GET /permission`+`GET /question`）；awaiting 源不可达**无 fail-closed**；**unknown 后代 fail-open**；`no_running_job` **不可观测**（无列举 API）。
  5. **契约/命名不一致**：结构化原因**三套字段**；参数名**三写**（hangWindowMs/hangMs/EUREKA_HANG_IDLE_MS）；**A-1~A-10（改核）与 A-01~A-16（测试）编号撞名**。
  6. **缺 topology.md / checklist.md**（四锚不齐）。
  7. **Phase-1「叶级」命名不精确**（实际 = deepest eligible，可能级联静默后代）。
  8. **⚠ SB-A 疑似方向漂移**：人类原话「**特批给参数**（per-dispatch）」被静默降为**实例/env**（`spec.md:24`），而 `spec.md:40` C-f34-2 仍要求「特批路径」→ **须人类裁定**。
- **处置**：**v6 + 全锚点同步**（tests/spec/note/tasks/f27_iface + 补 topology/checklist）+ **人类裁决关键项**（⑦ 特批语义 / ④⑤⑧⑨⑭⑯⑰ / Phase-1 目标定义）→ 六审。

### B0 六审（2026-10-19）= **阻断（BLOCKED）**

- **task_id** = `ses_eab7ba88fffetYXXI5ZzDaOGrk`。
- **根因（复发）**：**锚点集未随 v6 实际同步**——B0 件内已 v6，但 `spec.md`/`tasks.md`/`tests.md`/`f27_iface.md`/`note.md §③⑤⑥⑪` 仍旧口径（mtime 证据：tasks 19:15 / tests 19:15 / f27_iface 19:11，均早于 v6 22:14）。
- **D1~D9 阻断**：
  - **D1 锚点集未同步**（spec I5 `:24` 仍「per-task 不可达」、spec §八⑥、note §③⑤⑥⑪、tasks §〇/§四、tests 相反期望、`checklist:37` 引用不存在的节）。
  - **D2 graceMs 三义 + 未入 §1.1 谓词**。
  - **D3 命名/编号/schema 未统一**（`hangWindow` vs `hangMs` vs `EUREKA_HANG_IDLE_MS`；K- vs A-；cancelReason 单一 schema）。
  - **D4 `mode`**：P1 仅接受 `subtree`，`self`/`node` 均须 400（`node` = 旧 `self` 换名风险）。
  - **D5 f27 契约非单一**（status 含 `cleared` 的语义、action 闭集、ISO 类型；f27_iface 陈旧）。
  - **D6 E 侧 awaiting 源覆盖不足**（`_PENDING_ASK` 仅 U3=="ask" 登记；应**同用核 `GET /permission`+`/question`**，与 D 侧同源）。
  - **D7 fail-closed 缺 `/children`（树源）+ 实例域枚举**。
  - **D8 ⑦ per-task 无检测器传输路径**（父 task part→子会话 `hangWindow` 绑定未定义）。
  - **D9 根策略三向矛盾 + 不可测**（`B0:52` vs `B0:146` vs checklist vs tests；须数值化严格判据 + 起搏/终止对象定义）。
- **已通过**：D 侧 awaiting 源、unknown 后代/warm-up/tie-break、双支线+所有权谓词、§十二字段集、IS2→B6、M2、f36/协同锚点实体、决策 ④⑤⑯ 落地。
- **SB-A（送达人类）**：`spec.md:24` 残留「核 task schema 零改动、per-task 不可达」——与人类决策 ⑦ 相反。
- **须人类裁定**：SB-A 方向确认 · N7（per-task `hangWindow` 由模型自填，无 cap/审批 — 是否允许自批）· N6（provider `retry` 长挂是否算无活动终止）· ⑧ 协同锚点 f34 回应/ack。
- **处置**：**全锚点集实际改写**（非 delta；spec/tasks/tests/f27_iface/note 全部落 v6）+ D2/D4/D6/D7/D9 安全项 + 人类裁决 → 七审。

### B0 七审（2026-10-19）= **阻断（BLOCKED）**

- **task_id** = `ses_eab68c2dfffep7MBKRij7EBQlr`。
- **BLK-1~6**：**BLK-1 锚点同步**（B0 版本/修订记录失真、note §②/§⑤/§⑥ 陈旧、spec §六仅 v1、tasks 悬空引用、topology/checklist 轮次陈旧、**v3 取证件〔assets/placement/eng_terminate/signal〕无 superseded 且反向**）；**BLK-2** 命名/编号/契约（`hangWindow` vs `hangMs`、K- vs A-、cancelReason 缺 `source`）；**BLK-3** D4 mode（A-7 仍写拒 self、未提 node）；**BLK-4** D5 单一契约（status `cleared` 语义、`action` 无闭集）；**BLK-5** D9 根策略（`B0:147` 与 `:52` 矛盾 + **起搏机制未定义**）；**BLK-6** N6/N7 验收用例缺。
- **SB-1（送达人类）**：assets/tests 残留「反对 per-dispatch / env 参数宿位」——与裁 ⑦ 相反。
- **已闭合**：D2（graceMs 主体）· D6（B0 内 awaiting 同源）· D7（fail-closed 含 /children+实例域）· D8（per-task 传输路径）· 源码级核实（`GET /permission`/`question` 含 sessionID、`/children`、`/workspace/list` 实存）。
- **处置**：v7 全锚点集整合（已做：B0→v7 + §十五 + 根策略统一 + A-7 mode + action 闭集 + 4 件 v3 superseded 标注 + 根起搏定义 + spec/tasks/note 同步）→ **待补**：N6/N7 机判用例 + `spec §六` 修订记录 + topology/checklist 轮次统一 → **八审**。

### B0 八审（2026-10-19）= **阻断（B-1~B-10）**

- **task_id** = `ses_eab5a8539ffeQ2SSzfFqmvJDgO`。
- 八审 B-1~B-10：锚点同步残留（note §②/③/⑤/⑥、tasks 悬空引用、topology/checklist v6、v3 件 superseded 冲突行）+ B0 内部不一致（cancelReason 缺 `source`、§十一 A- vs K-、A-10 叶级、f27_iface 循环授权、`ensureReady` 不存在、N7 不可机判、tests env/hangMs）。→ v7 修正。

### B0 九审（2026-10-19）= **阻断（R1~R3；实质项大多已闭合）**

- **task_id** = `ses_eab48bd59ffeFLM6kolkl6AszC`。
- 九审：**B-4 / B-5 / B-6 / SB-1 / 新裁（N6/N7/起搏 42/两档续跑）已闭合**；仅 **R1**（`topology §4/§73` 仍 v6）/ **R2**（`checklist A-10 叶级`）/ **R3**（`B0:114` 字段缺 `source`）+ 观察 O2~O5。→ 首轮修（R1/R2/O2/O3/O4/O5）；十审/十一审证实 R1(:36/:63)/R3/O5 仍有残留 → 见十审/十一审记录。
- **下一检查点 = GN-004 十审**。

### B0 十审（2026-10-19）= **阻断（BLK-A/B/C）**

- **task_id** = `ses_eab42ac8effe3QYXqXDeEEBHZA`。
- 十审：R1/R2/O1~O4 已闭合；BLK-A（§4.1 双清单/枚举）、BLK-B（轮次「待八审」残留）、BLK-C（spec §三 与 v7 相反）→ 已修。

### B0 十一审（2026-10-19）= **阻断（B-1/B-2/B-3/O-1/O-2）**

- **task_id** = `ses_eab3c5f57ffetEm0U8311NoKcA`。
- 十一审：B-1 `source` 闭集不统一（2/3 值并存 + markdown 破损）；B-2 轮次语义残留（`B0:296`/`topology:36/:63`/`tasks:10`/`note:73`/`tests_v6_delta:41`/`B0:278`）；B-3 `spec:33` 进程级降级 vs `B0:34/:51` fail-closed 互斥；O-1 §十五 标题/正文不一致；O-2 N7 未机判化 + 首选档无验收。→ 已修（闭集统一 `arbiter|engine|interrupted`；轮次统一「一~十一审」；核不可达 = fail-closed；补 R1~R3 正文；N7 字段+命令 + 首选档机判）。
- **下一检查点 = GN-004 十二审**。

### B0 十二审（2026-10-19）= **阻断（B-2/O-1）**

- **task_id** = `ses_eab374ebfffe0ziry41NPNi82U`。
- 十二审：B-1/B-3/O-2 闭合；B-2（13 处状态行仍「十审」+ B0 头尾矛盾）、O-1（§十五 标题集 ≠ 正文集）→ 已全量同步（状态行统一「一~十一审 → 待十二审」；§十五 补「九审 R1~R3」正文条，标题含七/八/九/十/十一审）。

### B0 十三审（2026-10-19）= **警示放行（CAUTION-PASS，无阻断/无 SOFT_BLOCK）**

- **task_id** = `ses_eab30d26cffe2JS3jY1zmMHLkD`。
- 十三审：B-2/O-1/B-1/B-3/O-2 + 八审 B-1~B-10 实质项**全部闭合**；无方向漂移、无假闭合、无 [V] 批量模板化。**明确结论：可进入人类批准（C-f34-1）**。
- 观察项已同步：§1.2 补「起搏上限 42 次」、`spec` 决策点 ①~⑰、note 引用 §⑬→§⑫、topology §⑫~⑮→§⑫/§⑮、B0 头部轮次描述；§⑫ 补十二/十三审记录。
- **下一步 = 人类批准（C-f34-1）→ 实现（E/D 分线）。**

---

## ⑮ 人类决策登记（2026-10-19，v6 前置）

| # | 决策 | 裁定 |
|---|---|---|
| ⑦ 特批参数 | **B 仅 per-task**（动核 `task` 工具 schema / U0 合成器注入；不降级实例/env） |
| Phase-1 目标 | **A deepest eligible**（满足「自身 busy 非等待人类 + 整棵子树零活动」的最深会话；可有静默后代） |
| ④ 越级通知 | **B 逐层上报**（先直接父，父也卡则下一窗口再上一级） |
| ⑤ 核独立化 | **另立基建支线**（核独立看护），**立完直接加入 W1-β** |
| ⑧ 仲裁器协同 | **A 立协同锚点 + 所有权谓词**（防双重终止/上报） |
| ⑨ 信号契约 | **P1 复用 `notification` + payload**（走 s0601） |
| ⑭ 根终止 | **给人类提示 → 自动终止 → 自动尝试「起搏」（重启/恢复）**；判据**更严格（低灵敏、高准确率，假阳性率必须压低）**；**起搏成功 → 提示消失、继续任务**；**失败 → 持续起搏 + 持续提示，直到人类在右下角主动按「终止」** |
| ⑯ Phase-1 级联 | **A 接受级联**（整棵子树已零活动，连带取消可接受） |
| ⑰ 静默长工具 | **接受误杀并声明**；**必须在「返回上级 subagent 的信号」中显式给出该信号**；并明确指示：下次委派/续接委派时——① 主动加豁免特批，或 ② 显式优化静默脚本，或 ③ 在大而长脚本中主动引入过程/进度/反馈设计（**不得纯静默跑**）；**逾 15min 无反馈的合法静默脚本 = 失败的委派指引**；**终止反馈中须明确：大概率是基建/指引问题，不到万不得已不要轻易动用豁免特批（否则导致整体系统效率低下）** |

> 以上为 v6 的直接输入；`⑦` 触发**定向改核（task 工具 schema）**，归入 F34 的 I1 授权范围。
> **追加（2026-10-19 九审前）**：**N6** = `retry` 无 part **计无活动**（会终止）；**N7** = per-task `hangWindow` **允许模型自填 + 须审计留痕**；**根起搏上限 = 42 次**；**起搏方式 = 两档「中断续跑」**（首选：上下文快照 + 字节一致前缀重投上游〔直连 provider〕；兜底：内注最小闭合信号；不可约项 = 悬空 tool call 协议闭合；不重放用户 prompt）。


---

## ⑯ B2-P1 实现记录（2026-10-20）

> 依据 = ledger/P1_impl_plan.md（含 §十 主线程裁定）；执行四组，均未自称闭合。

| 组 | 内容 | task_id | 结果 |
|---|---|---|---|
| G0 | CancelReason schema + ackground.cancel(reason) | ses_eaabdbe38ffeiYpPwp7kBQqevl | core 7P0F；typecheck 0 |
| G1a | run-state 原因寄存器 + prompt 中断透传 + task.ts K-3a/K-11 | ses_eaab6b071ffe0UyribKeJfwvgf | task 25P0F / prompt 44P0F；typecheck 0 |
| G1b | processor abort 清理带 cancelReason | ses_eaa9fb3deffeyVA7OUVVBhqqR8 | processor 16P0F；typecheck 0 |
| G2 | /session/:id/terminate（仅 subtree）+ abort 404 + exercise + client generate | ses_eaa97bd86ffeqeYlK01LfiomMR | terminate 4P / abort 2P；check:generated 0；test:httpapi 唯一 missing = 既有 POST /config/reload |
| 复核 | 主线程全量定向验证 | 主线程 | schema/core/opencode typecheck 0；core 7P / task 25P / processor 16P / schema-decoding 25P 全绿 |

- **红先证**：各组均有 RED（反事实）/ GREEN 两跑，证据 test_reports/f34/p1_{g0,g1a,g1b,g2}/**；汇总 test_reports/f34/p1_final_verify.log。
- **偏差**：interrupted() 多一个 owner 入参；prompt 兜底与 K-3a 主路径双写（均保留 metadata）；client generate 无 diff（experimental 端点不进 SDK）。
- **未闭合**：P2（K-1/K-2/K-3b）、检测器本体、双通道、U-1/U-2 不可判定项。
- **冻结（2026-10-20 02:50，人类裁 A）**：按 W1 T2 内核列车队列（f31 F4 → f36 → f34），P1 代码留工作树但**不构建不部署**；补丁 test_reports/f34/p1_parked/f34_p1.patch；W1-β 转 f36 B0 设计。

## ⑰ 卡死形态 case D（2026-10-20，Geass 契约写入现场）

- **现象**：核工作区为 D:\eureka_agent\opencode 时，Geass 的 read 工具对**工程根外绝对路径**（.trae/...、public/...）持续 running > 6min，会话冻结；同一 step 内工作区内的不存在文件 read 立即 error。
- **解脱**：POST /session/:id/abort 后仍无法完成；改为 **核工作区 = 工程根**（opencode serve cwd = D:\eureka_agent）后，同一契约 Geass execution_succeeded。
- **意义**：为「无活动仲裁」增加一类现场（工具调用悬挂）；同时给出运维事实：**治理核应以工程根为工作区**，否则跨工作区读取会悬挂。

---

## ⑱ F34-D 本工程侧外部看护 · 实现批（2026-10-21，未闭合）

> 执行者 = W1-β / F34-D 实现叶；**task_id 待主线程回填**（本 note 不自报）。依据 = `ledger/B0_design.md` v7 + `ledger/P1_impl_plan.md` + 本 note ⑮⑯⑰。

### ⑱-1 工程过程

1. 新建 `modules/模块0_核适配层/f34_hang_guard.py`：lease 只读（actualPort 权威；缺失时 canonical 4096 **单次**探测，不扫描）/ 核 SSE `/api/event` 主源 / `/session/status` + `/session`（parentID）+ `/permission` + `/question` 判据面 / 树级豁免 / deepest eligible / 一次性 grace / root 严格级与 42 上限 / terminate(subtree)+确认 idle+失败降级 / 结构化 cancelReason 事件 / N7 审计 / heartbeat freshness / 资源护栏 / 有界集合与 deadline。
2. 新建 `f34_hang_guard_standalone.py`：全脱离无窗 launcher（`DETACHED_PROCESS|CREATE_NEW_PROCESS_GROUP|CREATE_NO_WINDOW` + `stdin=DEVNULL` + std 重定向 + `close_fds=True`）、单实例 pidfile、`--status`、`--stop`（精确 PID）、`--watch`（有界外部守护，失明即精确重启，预算耗尽上报）。
3. 通道 A：`test_f34_hang_guard_logic.py`（25 案）+ `test_f34_hang_guard_integration.py`（8 案，本地 fake HTTP/SSE 核 + fake lease，临时端口，不启真实核/dev）。每案红先证（反事实断言必须 AssertionError）+ 器械自检。
4. 证据落 `test_reports/f34/f34d/`：`REPORT.md`（矩阵/红先证/自检/边界）、`pytest_final.log`（33 passed（约 8.4s））、`red_green.jsonl`、`selfcheck.jsonl`、`runs/**`。

### ⑱-2 交接状态（三值）

- **未闭合**——实现与通道 A 完成；通道 B / 真实核 / case 复刻未执行（按本叶指令不启动真实核/dev）。
- 未修改保护路径：`public/**`、`bridge_guardian.py`、`kernel_guardian.py` 零改动。P1 仍处冻结/未部署状态。

### ⑱-3 覆盖与未闭合项

- **覆盖**：A-01 冻结触发 / A-02 父等待活跃子 / A-03 活跃长任务 / A-03b 静默长工具 + ⑰指引 / A-04 白名单（含仲裁注入与 abort part error 不计）/ A-05 多级嵌套 + grace / A-06 idle / A-07+A-07b awaiting_human / A-08 freshness（blind=红）/ A-09 终止失败降级 / A-10 deepest+subtree / A-11 结构化原因 / A-12 父通知（父 task part 实测确认）/ A-13 长期活跃子树告警不杀 / A-N6 retry / A-N7 per-task hangWindow + 审计 / 重播种 warm-up / root 严格级 + 42 上限 / lease 只读 + canonical 单探针 / launcher 无窗 + watch。
- **未闭合**：D-U1 真实核实机；D-U2 P1 未部署时 terminate 404 降级（代码路径已覆盖，实机未验）；D-U3 abort 对悬挂工具/子进程的实际收割（B0 §十 U-1）；D-U4 root 自动起搏（属 F34-E/f36，本批显式 `unsupported_in_f34d`）；D-U5 共享核多实例所有权仅按 directory/project 过滤；D-U6 `/session` 清单完整性假设；D-U7 SSE 丢 delta 盲区；D-U8 hangWindow 下限 1000ms；D-U9 外部守护需 supervisor 托管；D-U10 通道 B / case 0/1/C 复刻。
- **接续入口**：`test_reports/f34/f34d/REPORT.md` §六 → 主线程复核 → B3 通道 B（短窗口）→ P1 解冻部署后真实 terminate 验证 → GN-004/人类裁决。


---

## F34-D 实现（2026-10-21）

- 新增 `modules/模块0_核适配层/f34_hang_guard.py` / `f34_hang_guard_standalone.py`：lease 只读 + SSE 活动白名单 + 树级豁免 + deepest eligible + 一次性 grace + freshness + terminate(subtree) + 审计/资源护栏。
- 测试：`pytest test_f34_hang_guard_logic.py test_f34_hang_guard_integration.py -q` = **33 passed**（`test_reports/f34/f34d/pytest_final.log`）。
- 新核 `0.0.0-dev-202610201752` 真机 terminate：subtree 200（结构化 cancelReason）、self 400；核健康保持 30s。
- **未闭合**：真实悬挂会话复刻、F34-E、abort 收割（D-U3）。


## F34-D 真实 B3（2026-10-21）

- 在 dev-22 eureka 模式（DeepSeek）注入“用 bash 执行 ping -n 20 127.0.0.1” → tool running 且无活动。
- F34-D 以 window 3s / root strict 3 窗触发：silence 9366ms，仲裁 terminated、terminate_confirmed=1；会话 assistant MessageAbortedError、tool error；核 health 200。
- 证据 `test_reports/f34/f34d/b3_real_silent_tool.json`。
- 未覆盖：多级嵌套树、F34-E 专用适配、根起搏。


## 更正（2026-10-21，GN-004 HARD-02）

- 旧 B3 使用 `--no-stream`：SSE 未连接（frames=0），`in_flight_part` 永假；tool start 距 abort 0.27s，9.366s 是从 inventory seed 算的。
- 已将 no-stream 根终止改为 **fail-closed**（`root_termination_requires_stream`），34 passed。
- 旧 `b3_real_silent_tool.json` **不得作为 GREEN 证据**；需用 SSE + 子代理树重跑（待办）。


---

## C-5 统一模型与 F34-E 实现（2026-10-21 人类裁决后）

- **人类裁决 C-5**：判卡死 → 掐断无响应 subagent → 向父级传完整信号（父级收到 task 结果 = 自动起搏）→ 父仍无响应则逐层上判；与 f27 任意节点终止+理由同构。**原「case 0/1/C 逐案复刻」框架作废**，改为拓扑测试矩阵 T1~T8（见 .trae/documents/20261021_模块0_W1β裁决回执与C5统一模型.md §二）。
- **F34-E 实现（fake 核/SSE 层）**：modules/模块0_核适配层/f34_eureka_guard.py（EurekaHangGuard 复用 F34-D 引擎）：
  - eureka 根 + 全子树作用域；deepest eligible 终止；
  - 父级通知沿用 F34-D 校验；**H2=E 后不得走桥 /prompt fallback**（父级只收 `TerminalRecord` 的 terminal 投影）；
  - 根严格窗终止后用桥 /prompt 做**内注续跑兜底**（perfectReplay=false，非前缀重投）；**H4=A：仅 root 自身例外，synthetic + 继承 originInputId**；
  - 事件/心跳/pidfile 独立 test_reports/f34/f34e/。
- **测试**：test_f34_eureka_guard.py 10 passed（子终止+父通知、逐层上判、一静默一完成、根续跑、非 eureka 排除、awaiting/长任务不终止、fallback 成功/失败/耗尽）；红先证 46 组；F34-D 回归 34 passed。证据 test_reports/f34/f34e/REPORT.md。
- **未闭合**：真实 MDLT 未跑（当前 DeepSeek API key ****3a4d 与 ****jSzN 均 401 invalid；.cn DNS 不可解析）；主进程优先动作未接线；完美重投/前缀缓存未实现；f27 仲裁事件消费未接。

## ⑰ 2026-10-22 W1-β 真机动作链（交接）

- **F34-E 真机 T1/T8**：root ses_ea11da201ffe5LxsjT6g7ki46S / child ses_ea089112effeqtPiiSeizWhf5V；guard window 8000ms；arbitrating/terminated、main_action_ok、terminatedBy=cherry_main_action、父自动 retry 新子；UI B6 data-cluster-arbitration=terminated。证据 = test_reports/f34/f34e/b6_live/REPORT.md。
- **F34-D direct**：root ses_ea08552... / child ses_ea0853...；terminatedBy=f34d_hang_guard、confirmed、delivered。证据 = 同上 §3。
- **F4 旧真机（[V10.3 失效] 历史）**：UI 留言 F4-live-message-20261022-01 在父 kernel user 消息命中；该命中与零 user message 冲突，只能作违规证据。
- **仍不可判定**：root auto-repacing 真实（无合法 root busy 无 in-flight 样本；fake E-d 覆盖）；T2/T3 真实多级（T2 SSE 初始连接超 45s deadline；fake E-c/E-b 覆盖）。**f34 不宣称闭合。**

## ⑱ T2 / T3 真实样本补齐（2026-10-22 02:26~02:32；子会话卡死仲裁后由父会话接续）

> 背景：T2 尝试轮（02:25 起）中，父会话侧的驱动子会话被 F34-E 自身仲裁终止（`ses_ea04961f...`，silence 45396ms），父会话据仲裁通知接续；本段仅为**取证与锚点记录**，未重复任何已完成副作用（未重启核/桥、未重跑已绿批次、未改产品代码）。

- **T2 真实双叶 = 旧口径通过；父 fallback prompt = [V10.3 失效] 违规证据**（`t2_essay/`）：A 静默终止、B 存活行为有证据；**H2=E 要求父级只收 `TerminalRecord` 的 terminal 投影，不得 `parent_notification_fallback`**；R2-4 重跑。
- **T3 真实多级 = 旧口径通过；父 fallback prompt = [V10.3 失效] 违规证据**（`t3_nested/`）：depth2 终止/恢复行为有证据；**H2=E 要求父级只收 `TerminalRecord` 的 terminal 投影，不得父 fallback**；R2-4 重跑。
- **两处证据缺口（不改变红绿）**：① T2 决策 tick 无「stream 已连接」过渡事件（前两 tick 为 blind fail-closed），健康度靠 `frames=256` 推断 → 改进项 = guard 落连接/断开事件；② 父 task part 的结构化 `cancelReason` 仍为 `interrupted/0`（H1 遗留）→ 旧父收 fallback 文本；**H1=A/H2=E 后应改为 `cancelled` + `TerminalRecord` terminal 投影**，R2-4 重跑。
- **验证副作用面**：guard pid 32936 / 41248 均已自行退出（`stopReason=deadline_s` 或无残留）；无残留 `time.sleep(120)` python 进程；共享核 4096 / 桥 8770 未重启。
- **三值**：T2/T3 = **旧口径通过、V10.3 未通过**（父 fallback prompt 违规，H2=E 单条 `TerminalRecord` 待 R2-4；附证据缺口）；**root auto-repacing 真实（H4=A 窄例外）仍 = 当前不可判定**；C-f34-3 双通道全绿**未达成** → CP-f34-2 未闭合、f34 不闭合。
- **接续入口**：①构造 root auto-repacing 真实合法样本（H4=A 下仅 root 自身例外；fake E-d 不能判真实通过）；② guard 增记 stream 连接/断开过渡事件；③ H1=A/H2=E 后由 R2-4 把终止原因改为 `TerminalRecord` 投影（`CancelReason.terminal`，不写父 user message），不再走父 prompt。证据 = `test_reports/f34/f34e/b6_live/REPORT.md` §8/§9 + `t2_essay/` + `t3_nested/`。

---

## ⑲ 2026-11-01 W1-INFRA · 前置核查（诊断草稿，全离线）

### 做到哪了

- 读完 f34 四锚 + 本 note + `test_reports/f34/w0/R2-4_OFFLINE.md` + 人类批#2 裁决档；
- **M2** 只读核对通过（源码在位）：`opencode/packages/schema/src/cancel-reason.ts:7`（Source 含 `human`）/ `:12`（TerminalActor）/ `:17`（TerminalState）/ `:22`（TerminalCause）/ `:47-64`（Terminal = frameId+state+cause+actor+confirmedAt+note?/tags?/reasonCode?）/ `:66-71`（actor-state-cause 闭集）/ `:81-88`（`Info.terminal` optional）；
- **M3** 只读核对通过（源码在位）：`opencode/packages/opencode/src/tool/task.ts:292`（`synthetic:true`）/ `:293`（`metadata.taskResult + frameId`）/ `:275-282`（cancelled 无 record 不伪造 continuation）；
- **部署态**：**当前不可判定**——4096 无 LISTEN；lease `kernel_instance.json` 的 `pid=16972` 已不存在、`state=degraded`、`asOf=2026-11-01T17:03:14`（陈旧）；8770 在运行（pid 12320，未连未动）；`opencode/packages/opencode/package.json` version = `1.18.11` 只是源码仓版本；
- **guard 短窗口参数**：全可查（`f34_hang_guard.py:2385-2412`，默认 window 900000 / tick 5000 / grace 30000 / confirm 5000；下限 `MIN_HANG_WINDOW_MS=1000`）；`f34_eureka_guard.py:1293` 继承同一 parser，另有 `--no-repacing`(`:1315`) / `--no-parent-fallback`(`:1316`)；
- **live 资产盘点**：事实执行器 = `test_reports/f27/r9/t3t5/probes/v4_probe.py`（内置 `f34_t2`/`f34_t3` + `--selftest-judge` 红先证 + 8 项器械自检 + `kernel_deltas`）；f34 侧 `f34e/b6_live/create_t2_essay.py` / `create_t3_nested.py` 仅造数造链，需改造（硬编码 4096/8770、无零父 user 断言、无 frameId 同值断言）；
- 产出：`.trae/documents/20261101_模块0_f34_W1Live前置核查.md` + `test_reports/f34/w1/LIVE_PREREQ.md` + 四锚 append（spec §十 / topology §八 / tasks §十二 / checklist §七）。

### 为什么

- **源码在 ≠ 运行期生效**：M2/M3 两条只是"代码在位"，本轮**无任何运行期样本**；若据此判绿即为假闭合（历史 B3 `--no-stream` frames=0 假绿先例）。
- **不得自行起核**：红线段明确禁止启停/替换共享核与桥；4096 无监听只能登记为「当前不可判定」，恢复须人类窗口 + 跨线协同。
- **root-auto 必须与 T2/T3 解耦**：fake E-d 长期占据"root repositing 通过"的位置，导致 final 判据被污染；批#2 裁决 #5 已裁，本叶把它从 W1 同窗剔除并在四锚落到文字。
- **T3 判据必须先声明驱动方式**：`cancel-reason.ts:66-71` 是闭集，UI 人点终止 = `human/cancelled/human_terminated`，guard 仲裁 = `guard/failed/arbitrated`；派发口径只写了前者，若由 guard 驱动仍套前者会造出**器械假红**。

### 未闭合项

| # | 项 | 三值 | 入口 |
|---|---|---|---|
| N1 | 运行期部署态（M2/M3 是否生效） | **当前不可判定** | `LIVE_PREREQ.md` §3（4096 监听 → lease → `GET /` version → record 样本） |
| N2 | 共享核 4096 未运行 | 阻塞 | 人类窗口 + `cross-branch-coordination`（禁自行起核） |
| N3 | T2 真机 | **当前不可判定** | `LIVE_PREREQ.md` §5 七环 |
| N4 | T3 真机 | **当前不可判定** | `LIVE_PREREQ.md` §6 七环（含 §6 T3-0 前置 depth≥2 + ≥2 后代） |
| N5 | root-auto 真实路径 | **当前不可判定（fake 不代）** | S5 残余，不在 W1 同窗 |
| N6 | T2 决策 tick 无 stream 连接过渡事件 | 证据可读性缺口 | guard 增记连接/断开事件（后续批，本轮不改码） |
| N7 | 无 f34 专用 live 执行器 | 资产缺口 | 只读引用 f27 `v4_probe.py`（缺 offset/out-dir 适配与 `cdp_common` 路径） |
| N8 | C-f34-3 / CP-f34-2 | **未达成 / 未闭合** | N3+N4 全绿后重判 |

### 接续入口

1. **第一入口** = `test_reports/f34/w1/LIVE_PREREQ.md` §0 前提表（核是否在运行）→ §1 协同 → §2 offset → §3 部署态 → §4 短窗口 → §5/§6 T2/T3；
2. **执行器** = `test_reports/f27/r9/t3t5/probes/v4_probe.py --case f34_t2|f34_t3`（只读引用；`R9_CDP_PORT` 指向 offset 实例，`--out-dir` 指向 `test_reports/f34/w1_live/**`）；
3. **判据回归** = `checklist.md` §七（三值 + 缺口 + 进窗口条件）+ `LIVE_PREREQ.md` §11 三值速查；
4. **禁止**：以 `test_reports/f34/w0/**` 覆盖新证据；以 baseline 9333 作前置门；以 fake 证据代 root-auto；在未满足 §1~§3 时开局 live。

> 本段为诊断草稿（rules-5 §3.2），**不宣称 f34 闭合**。

---

## ⑬ 2026-11-02 W1-INFRA · 窗口申请单 + M2/M3 只读方法（诊断草稿，全离线）

### 做到哪了

- 产出 **f34 窗口申请单（一页）** = `test_reports/f34/w1/WINDOW_REQUEST.md`（申请对象 / 窗口类型 / 前置 P1~P7 / 命令 C1~C6 / 机判 / 回滚 / 证据落点 / 时长 / 协同 / **不执行声明**）；
- 产出 **运行中核 M2/M3 只读确认方法** = `test_reports/f34/w1/KERNEL_M2M3_READONLY_METHOD.md`（四类证据源定位构建 → M2 五字段/三值闭集判据 → M3 `taskResult`+`frameId` 同值判据 → SQL/日志模板 → 无样本时最小代价造样（窗口内动作）→ 六条诚实边界）；
- `LIVE_PREREQ.md §12` 追加 **2026-11-02 运行期复核补记**（更正 §0「核未运行 / lease degraded」旧口径）；
- 四锚 append：`checklist.md §八` / `tasks.md §十三` / 本段（spec/topology 未改，因本批不涉结构面变更）。

### 运行期只读复核（关键更正）

| 项 | 2026-11-01（旧） | **2026-11-02 20:1x 实测** |
|---|---|---|
| 4096 | 无监听；lease `pid=16972` 不存在 / `degraded` | **在运行**：owner **34132**（parent 8348 = kernel_guardian，created 2026-11-01 20:00:52） |
| 构建 | 未确认 | **`0.0.0-dev-202610240406`**（dist `package.json` + exe 176,447,488 B / 2026-10-24 12:07:24） |
| lease | degraded | `state=ready` / `actualPort=4096` / `pid=34132` / `guardPid=8348` / `adopted=false` / `generation=2` / `asOf=2026-11-02T20:13:34+08:00` |
| 8770 | 在运行（12320） | 在运行（owner **12320**） |
| 核库落点 | 按 `opencode-dev.db` 查 | **运行期库 = `opencode.db`**；`opencode-dev.db` 自 2026-10-29 起无新数据 → 查它是**假阴** |
| M2/M3 样本 | 未查 | **抽样**扫描（21 个最近会话 4316 parts + 21 个 terminate/cancel 主题会话 ≤800 parts/个）= **0 条结构化记录**；非全库扫描（边界 → 方法档 §1.6） |
| offset / 资源 | offset 14 已释放 | **24 / 26 三口 FREE**；25 被未登记实例占用（34368/33068）；`avail ≈ 10497MB` |

### 为什么

- **版本号 ≠ 生效**：`0.0.0-dev-202610240406` 只证构建身份；M2/M3 必须由**真实 terminate 的运行期记录**证明，否则即假闭合（与历史 `--no-stream` frames=0 假绿同型）。
- **库落点已漂移**：运行中核写 `opencode.db`（本会话在库内），而 §4.7.1 默认口径写 `opencode-dev.db`；在旧库查会得出「无证据」的**假阴**，故方法档把「库选择」列为第一等诚实事項。
- **申请单先行**：无申请单 = 执行叶无可执行口径，也无人可裁授权层级；先成文、待 **D5 第二段授权**，避免「先跑再说」。

### 未闭合项

| # | 项 | 三值 | 入口 |
|---|---|---|---|
| N1 | M2/M3 运行期生效 | **当前不可判定** | 方法档 §2/§3（判定）+ §4（造样，窗口内） |
| N2 | T2 真机 | **当前不可判定** | `WINDOW_REQUEST.md §3 C4/C5` + `§4` 七环 |
| N3 | T3 真机 | **当前不可判定** | 同上 C5 + `§4` 六环 |
| N4 | root-auto 真实路径 | **当前不可判定（fake 不代）** | S5 残余（`checklist.md §七`） |
| N5 | 窗口授权 | **未获**（待 D5 第二段） | 本文件 §⑬ 接续入口 1 |
| N6 | 跨线 ack（f27 R9 / f36 W6） | **未取得** | `cross-branch-coordination` |
| N7 | C-f34-3 / CP-f34-2 | **未达成 / 未闭合** | N2+N3 全绿后重评 |

### 接续入口

1. **授权入口** = 向 GL-S5-W1-INFRA 上报本申请单，等 **D5 第二段授权**；获授权后由执行叶按 `WINDOW_REQUEST.md §3` 执行。
2. **第一步必做** = M2/M3 门（`KERNEL_M2M3_READONLY_METHOD.md §1` 定位构建 → §2/§3 判据 → 缺样本走 §4）——**不得**跳过直接跑 T2/T3。
3. **口径回归** = `LIVE_PREREQ.md §12`（新事实）+ `checklist.md §八`（三值不变）。

> 本段为诊断草稿（rules-5 §3.2），**不宣称 f34 闭合**，不宣称 T2/T3/root-auto/M2/M3 通过。


---

## 2026-11-02 W1 真机窗口执行（诊断草稿，append-only）

### 做到哪了

- 已完成 offset 24 真 live：T2 `observed`、T3 `observed_partial`、M2 观察生效、M3 无样本。
- 证据：`test_reports/f34/w1_live/**`；执行记录：`.trae/documents/20261102_模块0_f34_W1Live执行记录.md`。

### 为什么

- offset 实例必须设 `R9_CHERRY_DB` 指向 `test_reports/instances/dev-24/userData/Data/agents.db`，否则 cherry↔核映射失败、precondition 恒不命中。
- 首启无 provider 时首页走 CherryAI 报 API Key 无效；必须打开 Madoka 开关进入 `#/agents` 才走核默认模型（`Cherry-deepseek/deepseek-flash`）。
- 秒级子代理无法终止，改用长任务（`ping -n 150`）制造 running 窗口；这是装置必要条件，不是放宽判据。
- T3-5 红是真实产品面：B 的 task 投影已 interrupted，但 C1/C2 会话仍 running（无新 part）；单链场景 C 已落 bash 才被中断（不同）。
- 探针 `judge_all_descendants_terminal` live 调用把 kernel id 传给 DOM-keyed judge → 器械假红；已用 DOM id 复核并记录。

### 未闭合项

| # | 项 | 三值 | 入口 |
|---|---|---|---|
| N1 | T2 guard 三环 | **缺项** | 起 guard 重跑 T2 |
| N2 | T3-5 在途孙会话 | **红（产品候选）** | 缺陷裁决 |
| N3 | M3 运行期 | **当前不可判定** | 真实 background continuation |
| N4 | 探针 id 空间 | **器械缺陷** | 修 f27 探针（另一支线） |
| N5 | C-f34-3 / CP-f34-2 | **未达成/未闭合** | N1+N2+N3 后重判 |

### 接续入口

1. 先看 `w1_live/99_closeout/SUMMARY.md` 与 `machine_judge.json`。
2. 补 guard：`f34_eureka_guard.py --root-session-id <root> ...`（本叶未起，属下一批）。
3. 共享面未动：4096 owner 34132 / 8770 owner 12320。

## ⑲ 2026-11-02 T3-5 根因调查（只读；诊断草稿）

> 全文：`test_reports/f34/w1/T3-5_ROOT_CAUSE.md`。本段只记结论 + 证据 + 待裁。
> 性质：只读调查；未改产品、未启停进程、未连核 4096 / 桥 8770、未杀会话、未执行 git 写。

### 做什么

- 对 W1 live 的 T3-5 红做归因（(a) f34 缺陷 / (b) 核能力缺口 / (c) 预期语义），并给最小改法与判据建议。
- **不改** f34 判据、不改 spec 闭合条件（只登记发现）。

### 结论（主因 + 次因）

- **主因 = (c) 判据-驱动不匹配 / 判据过严**：本轮 T3 用「UI 单节点终止（默认 `scope=node`）」驱动，而产品对 node 的明文契约是「**仅终止该节点**」（`模块12_集群树可视化/src/view/NodeActionPanel.tsx:57-58` 默认 node；`TerminationModal.tsx:64-74` 预览「仅终止该节点」）；T3-5 却要求「后代全部进入终态（`terminal_events` 全覆盖）」。且 T3-1/T3-2 依赖 guard 的 `arbitration` / `parent_notification_*`，本轮 guard 未起。
- **次因 = (a) 投影缺口（归属 f27/cherry 协调器/模块12，非 f34 guard）**：核已级联 abort 后代，但 `scope=node` 只对目标发出终态帧（`EurekaAgentService.ts:5688-5717` 仅 subtree 走 `stopSessionCascade`），renderer `subagentStateRegistry` 未收到 C1/C2 终态 → DOM 仍 `running`。
- **(b) 排除**：核 `abort` 本就递归取消后代（`session.ts:946-992`、`run-state.ts:97-121`），且已实证发生。

### 关键证据（可复算）

- **核真值（DB）**：C1 `ses_e632e7905ffeZ4wxH4wEPSMDrY` / C2 `ses_e632e759affeVNEFhAyAt9yAkE` 的 assistant message 均 `error={name:"MessageAbortedError"}`，`time.completed=1793632341799 / 1793632341805`（= **2026-11-02T15:12:21.799Z / .805Z**）；目标 terminal `confirmedAt=15:12:21.751Z`。
- **核日志**（`~/.local/share/opencode/log/opencode.log`，行号 1592277-1592280）：
  `15:12:21.790 cancel session.id=C1`、`.795 cancel session.id=C2`、`.797 error=Aborted`、`.803 error=Aborted`。
- **父侧投影**：B 的两条 `task` part `state.status=error`，`metadata.cancelReason.terminal.frameId=trm_81a452ce-6ff9-409f-9593-aa08d8e70767`（与 `machine_judge.json` kernel_truth 一致）。
- **「parts 3/3」不是仍在跑**：C1/C2 仅 `text → step-start → reasoning` 三 part，无 tool part；它们在首次模型调用、尚未落 bash 时被 abort，故「无新 part」是 abort 的预期形态。
- **renderer 仍 running**：`T3/descendants_recheck_run2.json`（`data-state=running` / `terminated=false`）；`terminal_events` 仅 3 条 `actor=human/scope=node`，无 C1/C2。集群树状态源 = `ClusterTreeTrigger.tsx:1024-1027` 的 `subagentStateRegistry`。

### 修复选项（详见全文 §4）

1. **改判据/驱动（零产品改动，首选）**：(1a) 起 guard 按其闭集判（与 T3-1/T3-2 自洽）；或 (1b) 保留 UI node 驱动，但后代改判「核执行终止」（message errored/completed 或窗口内 idle），不要求 renderer `terminal_events` 覆盖。→ 需人类裁决改判据；无需核授权。
2. **产品侧补投影（f27/cherry）**：node 终止后对已被核 abort 的后代补 terminal frame / 协调器结算（最小实现可复用 `stopSessionCascade`，无需新原语）。→ 需人类/架构裁决 + f27 授权；会与「仅终止该节点」文案冲突，须同步语义。
3. **核侧 E-1 非递归 abort（反向）**：`CancelOptions.recurse` 已存在但 abort 路由未透传（`handlers/session.ts:272-296`）。→ **需 V2 核授权**；且会使 T3-5 更不可能通过，除非同时采纳 1b。
4. **f34 guard 监听事件流补投后代 terminal**：不推荐（职责越界；`CANCEL_SOURCES` 仅为 source 白名单，`f34_hang_guard.py:94`，不含级联控制）。

### 判据建议

- **T3-5 应改判**（当前形态在本轮 node 驱动下不可成立），但属**判据/驱动修正**，需人类裁决；本叶不改判据、不改 spec 闭合条件。
- 对 f34 闭合：**不应**据 T3-5 判产品红/阻断 C-f34-3；应记「判据待裁决」。若人类认定「node 终止必须让后代进 UI 终态」，则转产品需求（选项 2），另立 f27/cherry 变更档，不由 f34 自身闭合。

### 未闭合项 / 待裁决

| # | 项 | 状态 | 入口 |
|---|---|---|---|
| N6 | T3-5 判据是否改判（1a/1b） | **待人类裁决** | 本段 + 全文 §5 |
| N7 | node 终止是否需为后代补终态投影（选项 2） | **待人类裁决** | 全文 §4 |
| N8 | T3-1/T3-2 需 guard 驱动补跑 | **缺项未补** | 起 guard 后重跑 |

### 接续入口（本轮之后）

1. 读 `test_reports/f34/w1/T3-5_ROOT_CAUSE.md`（全文证据与可复算命令）。
2. 待人类在 N6/N7 裁决策项后，再决定是否改 `LIVE_PREREQ.md §6` / `v4_probe.py`（测试面）或另立 f27 变更档（产品面）。
3. 共享面未动：核 4096 / 桥 8770 均未触碰。

---

## 2026-11-03 T2 带 guard / T3 严格复验（诊断草稿 · 未进入用例）

> 全文与证据：`test_reports/f34/w1_live/SUMMARY_GUARD.md`。状态：**T2/T3 未执行 → 当前不可判定**（非产品红/绿）；不宣称 f34 闭合。

- **offset**：任务书 offset 23 的 CDP **9356 被 `gsupservice.exe`(pid 5872, 0.0.0.0:9356 Bound) 占用**（EACCES 13）→ 按 §4.15 真阻塞②改领 **offset 26**（vite 5199 / cdp 9359 / api 23359，领用前三口 bind 实测 OK）；未占 offset 24（f27 在用）。registry 已 append 23「未启用（转 26）」+ 26「在用/已释放」。
- **共享核中断（非本叶操作）**：00:45 前置 4096 owner 34132 / 8770 owner 39560 / avail 9179MB；00:50:02 lease degraded（34132 失活）；guardian 00:50:19–00:50:40 五次 respawn 均被 **spawn gate 拒**（avail 3684/4643/4514/4240 < 6144）；00:51:52 本叶 UI engage 失败（kernel.ensureReady）；00:55:15 按纪律停自有 dev-26（精确 PID）后 avail 回升；**00:56:16 guardian 自行恢复核：新 pid 32628 / generation 3**；00:56:31 lease ready、`/api/health` 200、version `0.0.0-dev-202610240406`。**本叶对 4096/8770 仅只读，未启停/替换共享面。**
- **owner/config 变化**：4096 34132→32628；lease `configHash` `cd708158…`→`2618d301…`（**非本叶写入**）；8770 owner 39560 前后不变。
- **guard**：未启动（仅 `--help` 参数自检；无 pidfile/heartbeat/events）；未指向/终止任何共享核既有会话。
- **器械**：`v4_probe.py --selftest-judge` = ok=true（28 + common 17，failed=[]）；live 案自检**未成立**（观测动作未发生）⇒ T2/T3 只能判「当前不可判定」（§4.13）。
- **清理**：dev-26 renderers 38576/17040、electron 41492/41096/13380/29756、esbuild 21048、node 39084、launcher 31404 全部精确停止；5199/9359/23359 FREE；无非自有进程被 kill。
- **接续入口**：若继续，须以**新基线 owner 32628** 重新登记窗口，先确认 avail ≥6144 稳定（避免与重实例/大镜像对账同窗），再起 guard（`--root-session-id` 限本叶测试树）；判据不放宽。


## 2026-11-03 T2 带 guard / T3 严格路径（重试 · 诊断草稿，append-only）

> 全文证据：`test_reports/f34/w1_live/retry_20261103/SUMMARY.md`；状态：**T2 已闭合（本轮 live）/ T3 未闭合**；不宣称 f34 闭合。

### 事实

- 前置：free 11399MB；4096 owner 32628；8770 owner 39560；5199/9359/23359 FREE。
- offset 26 领用（单 dev + 单 guard 同时）；guard 参数 window 8000 / tick 3000 / grace 500 / confirm 2000 / deadline 120 / max-iter 40 / root-mode never / no-repacing；`--event-path /event`（默认 `/api/event` 在原生核上只回 server.connected + heartbeat 后 EOF）。
- T2 主证据：`T2/v4_f34_t2_20261103_013028.json`（observed；8/8 self-check）；guard_t2b arbitration `ses_e62af1132…` confirmed=true / silenceMs=12648。
- T3 主证据：`T3/v4_f34_t3_20261103_013544.json`（observed_partial；descendants_also_terminal 失败）；`T3/post_descendants_dom.json`（窗口后 depth3 succeeded）。
- M2：核 part `cancelReason.terminal` 与事件 frameId 同值；闭集合法。M3：taskResult 缺位。

### 根因/器械登记（不改判据）

1. `R9_CHERRY_DB` 必须指向 `test_reports/instances/dev-26/userData/Data/agents.db`；否则 root/子节点映射失败 → 假红。
2. UI `data-r9-root-phase` 在异常结束后可能滞留 `working`；先跑一轮 neutral 使其回落 idle。
3. 根忙时注入排队；task 可能复用既有子会话 → 用新会话 + “新的子代理”。
4. T3-5 属**观测窗 vs 投影收敛**问题：窗口内 running、窗口后 succeeded → N13 待裁决（与 N6 同域）。

### 共享核事故（N12）

- 01:25:21 / 01:25:28 / 01:25:36 三次 `probe_miss` → 01:25:39 respawn → **01:25:44 respawn_ok pid 40016 / generation 4**。
- 8770 owner 39560 全程不变；本叶对共享面只读；采集后停手，未再发起新 live 用例。

### 未闭合项

| # | 项 | 状态 |
|---|---|---|
| N9 | T2 三环 + 全链 | **已闭合（本轮）** |
| N10 | T3 严格路径 | **未闭合**（T3-5 窗口内 + T3-1/2 缺环 + T3-0 严格口径） |
| N12 | 本轮核中断（32628→40016） | **事故登记，根因未定** |
| N13 | T3-5 判据时间窗 vs 收敛 | **待人类裁决** |
| N14 | M3 taskResult 样本 | **当前不可判定** |
| N15 | 器械时序事实（DB / phase / 复用） | **已登记** |

- **2026-11-03 GN-004 复审（`ses_e62a5bb8cffeEAA3cVceI1HU5p`）= 阻断，否决 T2「已闭合」**：七环跨运行拼接（guard target 与 probe target 不同）、**T2-6 反证**（守卫 fallback 向根注入裸 user message，根 user 5→6）、T2-4 不可求值（守卫 arbitration 无 `result.terminal`）。**T2 现行三值 = 未闭合 / 当前不可判定**；T3 未闭合（诚实成立）。
- **产品红候选（未修产品）**：① 守卫卡死仲裁走 `parent_notification_fallback` 注入父/根裸 user message（H2=E 违规）；② 守卫终止 record 归因为 `human/cancelled/human_terminated`，与 guard 闭集 `failed/arbitrated` 不符；③ 主行动 timeout 竞态（真实 record 01:31:46.355 早于 fallback 01:31:48.344，已成功仍回落并补发）。
- **下一入口**：单窗同目标 guard 驱动样本 + 修上述三项 → 再送 GN-004。§十二 的 T2 结论已由 §十三 覆盖（原文保留）。

---

## 2026-11-03 守卫三项修复（诊断草稿 · append-only）

> 叶：GL-S5-W1-INFRA / f34。只做代码 + 离线单测（禁 live / 禁 dev / 禁 CDP / 禁共享核 4096 / 桥 8770）。
> 变更档：`.trae/documents/20261103_模块0_f34_守卫三项修复.md`；证据：`test_reports/f34/w1/fix_r1/**`。

### 做到哪了

- **① 已修**：`_post_terminate` 在父 task part 无 `cancelReason` 时只发
  `parent_notification_skipped`（`via=structured_terminal_projection`、`userMessagesAdded=0`）；
  `_notify_parent_fallback` / `_parent_fallback_text` / `MainActionClient.send_parent_message` 删除。
  父/根 user message 增量为 0（含 synthetic）。
- **② 守卫投影已修 / 真实 record 需闸门**：`_guard_terminal_projection` 输出
  `guard/failed/arbitrated`，锚定核 record `frameId`；`cancelReason.terminal`、
  `arbitration.result.terminal` 可求值（T2-4）。核 record 原样保留，`terminalAttribution`
  并列 `record` 归因 + `mismatch`。**真实核 record 仍为 human/cancelled/human_terminated**：
  需授权改 `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`
  L5501-5544 / L5618-5751 / L5675-5684（未改，闸门）。
- **③ 已修**：稳定 `idempotencyKey` + timeout 同 key 重取主进程幂等缓存；成功不回落核直连、
  不发父消息；重取仍失败才允许核直连。

### 为什么（判据）

- ①②③ 均按 V10.3 H2=E（父级零 user message / 结构化投影）与 M13 闭集
  （`opencode/packages/schema/src/cancel-reason.ts:66-71`）实现。
- ③ 复用 `terminateClusterNode` 既有 `idempotencyKey` 幂等缓存（`EurekaAgentService.ts:5631-5760`），
  不新增 cherry 端点、不改核。

### 未闭合项

| # | 项 | 三值 |
|---|---|---|
| N16 | ② 真实核 record 归因（cherry 授权闸门） | **未闭合 / 待人类授权** |
| N17 | T2 同目标单窗七环 live 复验（父 user delta=0 / record↔event frameId） | **未闭合 / 当前不可判定**（本轮禁 live） |
| N18 | T3 严格路径（承接 N10/N13） | **未闭合** |

### 证据与接续

- RED（改前）：3/3 真 `AssertionError` → `fix_r1/RED_run.log`；GREEN（改后）：3/3 →
  `fix_r1/GREEN_run.log`；pytest 60 passed（logic 29 / integration 8 / eureka 23）→
  `fix_r1/pytest_*.log`。
- 接续：GL 排程单窗同目标 live → 复验 ①②③ → ② 闸门裁决后决定是否改 cherry → 再送 GN-004。
- 共享面未动：核 4096 / 桥 8770 未触碰；未起 dev / CDP。


## 2026-11-03 守卫三项修复 · live 复验（append-only）

> 证据全文：`test_reports/f34/w1_live/guard_fix_20261103/SUMMARY.md`。
> 状态：**T2 = 未闭合（5/7）**；**T3 = 未闭合（6/7）**。不宣称 f34 闭合。

### 做到哪了
- 单 dev（offset 24）+ 每案单 guard + 单目标单窗口完成 T2/T3 全链观测。
- T2 目标 `ses_e6274c919…`（depth1）、guard 前置；T3 目标 `ses_e626e7369…`（depth2，2 后代）、
  `--guard-stage after_target`（先成立形态再起 guard；同一目标/窗口，guard 驱动）。
- 修复①（父/根零 user message）**live 成立**：两案 `parent_delta=0 / root_delta=0`，
  `parent_notification_skipped=1`、`parent_notification_fallback=0`、parent prompt 调用 0。
- 修复②（守卫 terminal 投影）**live 未成立**：`arbitration.result.terminal` 与
  `terminalAttribution` 均缺失，`skipped.reason=terminal_record_absent`。
- 修复③（timeout 竞态）**未触发**：主 action 首调 ~1.8s 成功，无 timeout 样本。

### 为什么（关键判断）
- 守卫把核 `ses_*` id 作为 `sessionId` 调 Cherry 主行动；`terminateClusterNode` 的 record 生成
  需要解析 Cherry 父会话，核 id 解析不到 ⇒ 回执 `{ok,state:'cancelled',scope}` 无 `record`。
- 真实 record 仍存在（target tool part / parent task part）：T2 `trm_bf10857b-…`、
  T3 `trm_c938e4ef-…`，`human/cancelled/human_terminated`；守卫未取得 → 无投影。
- 同一 id 边界导致目标渲染层节点长期 `running`（T2-5 / T3 目标），数分钟后复核仍 running。
- 这是**产品/边界缺陷（红候选）**，不是器械假红：红先证 RED 4/4、GREEN 8/8、红环检测 5/5。

### 未闭合项
| # | 项 | 三值 |
|---|---|---|
| N18 | T2-4 record↔terminal 帧一致 | **未闭合**（不可求值） |
| N19 | T2-5 目标渲染层 terminated 桶 | **未闭合 / 产品红候选** |
| N20 | T3-4 守卫驱动归因 | **未闭合** |
| N21 | 守卫→主进程 action id 空间边界 | **产品红候选（待人类裁是否授权修）** |
| N22 | 修复③ timeout live 样本 | **当前不可判定（未触发）**；离线 60 passed |
| N23 | T2-5 DOM 不收敛（与 N21 同域） | 已观测不收敛，不作窗口后收敛判绿 |

### 接续入口
- 绕开 id 边界的修复需改 `modules/模块0_核适配层/f34_eureka_guard.py`（把 Cherry id 传给 action）
  或改 `EurekaAgentService.ts` 的 terminate 入参解析（cherry 定向写面未授权）→ 先呈人类裁决。
- 修复后复验顺序：复用 `guard_fix_20261103/guard_case.py --case t2|t3`，判据不变。
- 共享面：4096=36228 / 8770=39560 前后不变；核异常未触发。

- **2026-11-03 守卫修复后 live（`ses_e627d5c47ffeRs7rqbY2pyxFOo`）：T2 = 未闭合（5/7 绿）、T3 = 未闭合（6/7 绿）**。修复①（父/根 user delta=0）**live 成立**；修复②/③ 未在 live 闭合。
- **新根因（产品红候选）**：守卫传核 `ses_*` id 给 Cherry 主行动 → `terminateClusterNode` 解析不到 Cherry 父会话 → 回执无 record、渲染层不收终态帧（T2-4/T2-5/T3-4 同源）。
- **闸门**：②真实 record 归因需授权改 cherry `EurekaAgentService.ts`（未列名）或裁决契约例外。

## 2026-11-03 核 id → Cherry 会话 id 映射（诊断草稿 · append-only）

> 叶：GL-S5-W1-INFRA / f34。变更档：`.trae/documents/20261103_模块0_f34_核id映射.md`
> （issue_id `模块0-20261103-04`，改前 SHA256 已登记）；证据：`test_reports/f34/w1/fix_r2/**`。
> 本轮**只做代码 + 离线单测**；live 由 GL 排程（避免与 f27 抢实例）。

### 做到哪了

- **新增只读映射器** `modules/模块0_核适配层/f34_session_mapping.py`：
  `agents.db` `sessions`（`id` ↔ `agent_session_id`；`parent_session_id` = Cherry id）→
  核 `ses_*` → Cherry 目标 id / Cherry 父 id。`mode=ro` + `PRAGMA query_only=ON`；有界候选、超时、
  正/负缓存。失败一律 `mapping_missing:<reason>` + `mapping=None`（不猜、不伪造）。
- **守卫接入** `f34_eureka_guard.py`：主行动调用前解析映射；成功传 Cherry id（根无父时 actor=目标自身）；
  失败跳过主行动 → 核直连兜底，并登记 `main_action_mapping_missing` +
  `parent_notification_skipped(recordAbsent=true, parentState=unknown, mappingMissing=true)`；
  未配置映射源保持既有行为。CLI：`--agents-db` / `--agents-db-auto` / `--no-session-mapping`。
- **真实登记簿只读 smoke**：`ses_e6274c919…` → `session_1793644511835_sguux5ga9`
  （parent `session_1793644489002_ha62g2rcp`）→ `MAPPING_SMOKE_real_dev24.json`。

### 为什么（判据）

- 上一轮 live 根因 = 守卫把核 `ses_*` 传给 Cherry `terminateClusterNode`，主进程解析不到 Cherry 父会话
  ⇒ 回执无 record、渲染层不收目标终态帧（T2-4/T2-5/T3-4 同源）。
- 修复优先在模块0 内完成，**不改 cherry**；映射失败走诚实路径而不是继续用错误 id 空间调用。
- 归因闭集（`guard/failed/arbitrated`）与「父级零 user message」保持；映射失败不注入父消息。

### 未闭合项

| # | 项 | 三值 |
|---|---|---|
| N24 | 映射实现 + 失败语义（离线） | **已闭合**（20 mapping 单测 + real DB smoke） |
| N25 | 守卫映射接入 / 失败诚实路径（离线） | **已闭合**（E-m8/E-m9/E-m10 + 83 passed） |
| N26 | T2-4 record↔terminal 帧一致 | **未闭合**（live 待复验） |
| N27 | T2-5 渲染层 terminated 桶 | **未闭合**（live 待复验） |
| N28 | T3-4 守卫驱动归因 | **未闭合**（live 待复验） |
| N29 | 映射在真实 live 的 Cherry 登记簿一致性 | **当前不可判定**（仅 dev-24 只读 smoke） |

### 接续入口

1. GL 排程**单窗单目标** live；guard 参数追加 `--agents-db <dev-N>/userData/Data/agents.db`
   （建议显式，避免多实例候选扫描）或 `--agents-db-auto`；判据不变。
2. 首看 `main_action_attempt.sessionId/actorSessionId` 是否 `session_*`；
   再看 `arbitration.result.terminal` / `terminalAttribution` 与目标渲染层终态桶。
3. 若 live 发现登记簿路径不可达或 `parent_session_id` 非 Cherry id ⇒ 按任务书返回闸门包
   （精确路径 + 最小改法 + 备选）。
4. 共享面未动：4096 / 8770 未触碰；未起 dev / CDP。



---

## 2026-11-03 守卫归因 + T3-1 严格收口（诊断草稿，append-only）

### 做到哪了
- A（record 归因）与 B（T3-1 计量）代码 + 离线单测完成；证据 `test_reports/f34/w1/fix_r3/`。

### 为什么
- 真实 record 归因必须由**驱动源**决定（`driver=guard`），否则守卫投影与权威 record 永久分叉；
- T3-1 的 1 不是「只终止一次」，而是驱动只统计了目标会话（`wait_arbitration` 过滤 target）。

### 未闭合项
- T3-4 / T3-1 真机未执行；T3-5 按 N6/N7 待裁；M3 `taskResult=true` 仍无样本。

### 接续入口
- GL 合窗后：重启 dev（主进程 bundle 不热加载）→ 跑 `guard_case.py` → 看
  `terminalAttribution.record == guard/failed/arbitrated` 且 `mismatch=false`；
  `T3_1_layered.terminated_events >= max(2, depth)`。

---

## 2026-11-03 T3 计量口径修正（诊断草稿，append-only）

> 叶：GL-S5-W1-INFRA / f34（本叶 `task_id` 由拉起方捕获回填）。变更档：
> `.trae/documents/20261103_模块0_f34T3计量口径修正.md`；证据：`test_reports/f34/w1/fix_r4/**`。
> 仅代码 + 测试夹具；live 由 GL 合窗排程。

### 做到哪了

- 新增 `modules/模块0_核适配层/f34_t3_criteria.py`（纯判定，不参与 runtime）：
  - `judge_t3_1`：目标子树（target + 后代）内 termination 按 `depth(sid)-depth(target)` 去重，
    `ok = subtree_terminated_layers >= target_depth`；**tree-wide 兄弟事件不参与**，只进 `excluded`。
  - `judge_t3_2`：`delivered=true`（≥1 且全部真）+ `parent_delta=0` + `root_delta=0` +
    `parent_message_calls=0`；`skipped` 仅记录。
  - `judge_t3_4`：`guard/failed/arbitrated` + `mismatch=false`（不回退）。
- `guard_case.py` 移除 tree-wide `terminated_all`，改调上述判定并落 `criteria.tree_snapshot`。
- 单测：四节点链逐层绿、同父兄弟反例红、T3-2 新口径；guard pytest **88 passed**。

### 为什么

- GN-004 `ses_e61d78869ffe7MhRRi5rm15nPK`：`terminated_all=2` 两条均为 depth2、同父
  （`ses_e61ea0e5…` / `ses_e61e9b8c6…`），target 子树仅 1 条终止 ⇒ 旧 tree-wide 口径无区分力。
- T3-2 的 `skipped≥1` 只是 H2=E 安全路径的**分支产物**，不是必要条件；真实成功信号是
  `delivered=true` + 父/根零 user message（旧 artifact 实测 2/2 delivered、skipped=0）。
- T3-1 的 1 层不是「只终止一次」，而是**目标后代为 succeeded、未形成更深层挂起**；
  产品在 depth2 上确实只终止了目标这一层。按人类裁决**如实判未闭合**，不改阈值。

### 未闭合项

| # | 项 | 三值 |
|---|---|---|
| N31 | T3-1 判据/夹具（离线） | **已闭合** |
| N32 | T3-1 对 `fix_r3_live` artifact | **未闭合**（1 层 < depth2） |
| N33 | T3-2 新口径（离线） | **已闭合** |
| N34 | T3-4（离线） | **已闭合（不回退）** |
| N35 | T3-1/T3-2 新 live 样本 | **当前不可判定**（待 GL 合窗） |
| N36 | C-f34-3 | **仍未达成** |

### 接续入口

1. GL 合窗：单窗单目标 depth2，**后代也挂起**（C1/C2 执行 `time.sleep(300)`），守卫最深层优先终止。
2. 看 `criteria.T3_1_layered`：`evaluable=true` 且 `subtree_terminated_layers >= target_depth`；
   `excluded_terminated_session_ids` 仅审计，不得补层。
3. 看 `criteria.T3_2_parent_notification`：delivered/parent_delta/root_delta/parent_message_calls。
4. 复算：`python test_reports/f34/w1/fix_r4/analyze_live_r4.py --result <T3/result.json>` → GN-004。
5. 共享面未动：4096 / 8770 未触碰；本轮未起 dev / 未连 CDP。

---

## 2026-11-03 支线收口准备（诊断草稿 · append-only）

> 叶：f34 收口准备叶；只读汇总 + 文档写入。收口包 = `test_reports/f34/closeout_package.md`；
> GN-004 首轮回执 = `test_reports/f34/gn004_closeout_result.md`；闸门包 = `test_reports/f34/closeout_gate_package.md`。

### 做到哪了

- 汇总逐项三值：T2 = 已闭合（附披露）；T3-1/T3-2/T3-3/T3-4（同一样本 `t3_record_20261103`）= 已闭合；
  T3-0/T3-6 = 已闭合；T3-5 = 当前不可判定；T1/T8 = 当前不可判定（W1 同窗）/ 历史旧证据；
  C-f34-1/C-f34-2/C-f34-5 = 已闭合（C-f34-2 附 G-5）；C-f34-3/C-f34-4 = 未达成；CP-f34-2/final = 未闭合；
  root-auto = 当前不可判定（fake 不代）。
- 真拉 GN-004 `ses_e5e4eeed4ffeaj2Xievgwqkya6`：**阻断（BLOCKED）**——P0-1 C-f34-5 假闭合 +
  P1-1~P1-9；裁定「仅 T2 + T3-1/T3-2/T3-4 可条件签收，T1 移出；支线总闭合硬阻断」。
- 按阻断项修正：T1 移出同窗、T2 补 5 项披露、T3-5 文字与证据对齐、C-f34-2 附 G-5、
  四锚 append（本节 + checklist §十九 + topology §十一 + spec 证据指针）、变更档状态修正。
- 复审结论见 `closeout_package.md §十` / `gn004_closeout_result.md`。

### 为什么

- W1 同窗的绿证据只覆盖「单目标/逐层样本的 guard 仲裁」，**不覆盖根策略真实样本与 case 0 形态**；
  把 C-f34-3 写成「技术态绿」会构成过度声称。
- T1/T8 是 2026-10-21/22 旧 guard 代码证据，`fix_r1~r4` 已改 fallback/映射/归因，不能当作当前代码证据。
- T3-5 的 `terminal_states` 是允许值词表，不是实际状态；artifact 又缺 `terminal_events`，
  正本「覆盖差集=∅」不可直接求值 ⇒ 只能判「当前不可判定」。
- T3-3 有正本判据（`LIVE_PREREQ.md:254`）但无独立计量键，由 T6/T3-2 承载 ⇒ 等价可接受，记 P2。

### 未闭合项

| # | 项 | 三值 |
|---|---|---|
| N37 | C-f34-3 双通道全绿（含根策略真实样本） | **未达成** |
| N38 | C-f34-4 case 0 复刻（bash 管道持有 → 主线程解脱） | **未达成 / 无独立证据** |
| N39 | T3-5（N6/N7/N13） | **当前不可判定（待人类裁决）** |
| N40 | C-f34-2 的 I5 `graceMs/confirmMs` 契约项（G-5） | **未闭合（观察）** |
| N41 | T2 单目标未覆盖活跃叶不误杀（G-10） | **登记（边界）** |
| N42 | T1/T8 未在当前 guard 代码重跑（G-9） | **当前不可判定（W1 同窗）** |

### 接续入口

1. 人类签收：只签 **T2 + T3-1/T3-2/T3-4 同窗子集**；C-f34-3/4/5 与 CP-f34-2/final 继续留 S5 残余。
2. 若要推进支线总闭合：先补 **case 0 复刻** + **root-auto 真实样本**（短窗、≤5min/案、共享面协同）；
   再按 `t3_strict` 复算 + GN-004。
3. T3-5：先裁 N6/N7/N13（1a/1b/2/3），再补 `terminal_events` 计量。
4. 复算入口：`python test_reports/f34/w1/t3_strict_20261103/analyze_t3_strict.py --artifact test_reports/f34/w1/t3_record_20261103/T3R/result.json`。



---

## ⑳ 2026-11-04 f34「做干净」叶（诊断草稿，append-only）

### ① 工程过程

1. 只读前置：共享核 4096(30864)/桥 8770(25880)/人类 Cherry 23333(3620) 快照；offset 26 三口 FREE；free 13695MB；dev-26 无窗启动（launcher 30300）。
2. 通道 A：pytest 90 passed（logic/integration/eureka/session_mapping）；主行动 vitest 22；终止回归 68；`typecheck:node` exit 2 仅既有基线 `R9BusContract.test.ts:140`。
3. 通道 B：
   - T3 逐层（`sleep 300` × B/C1/C2）：guard 8000/3000/500/2000 → 3/3 `guard/failed/arbitrated`；T3-0/1（strict）/2/4 绿；T3-5 strict coverage 绿；8/8 self-check；原生 T4/T5 false 已披露。
   - case 0：`CASE0FG2` 前台 task + bash sleep 120 → 12259ms 终止、父 task settle、根恢复、delta=0；`CASE0` 后台 stdout-hold + M3 synthetic task-result（frameId 同值）解除父级；`CASE0FG`（600s stdout-hold 前台）被子代理依 §4.16 拒绝 → 当前不可判定（非产品红）。
   - 根策略真实门：根直接 bash sleep 60 + `--root-mode strict` → `root_strict_pending`（reason 含 in-flight part）、根未终止。
4. 红先证 + 自检：3 组两跑全红/全绿；12/12 自检；deadline_ok。
5. 清理：launcher 后代 + 端口 owner 精确 PID；5199/9359/23359 FREE；共享 owner 前后不变；无 sleep 残留。

### ② 交接状态（三值）

- **C-f34-4 = 已闭合**；**T3-5（guard subtree）= 已闭合**；**C-f34-3 = 未达成**（root-auto 严格级终止+起搏真实样本 = 当前不可判定）；**root-auto = 当前不可判定（fake 不代）**；T1/T8 本批未重跑（当前不可判定）；T2 未在本批重跑。
- `C-f34-1/C-f34-2/C-f34-5` 维持已闭合（C-f34-2 附 G-5）；`CP-f34-2/CP-f34-final` 未闭合。

### ③ 最终结果 / 接续入口

- 证据根 = `test_reports/f34/w1/clean_20261103/`（`SUMMARY.md` / `three_valued_clean.json` / `red_first_clean.json` / `T3/` / `CASE0/` / `CASE0FG2/` / `ROOTGATE/` / `cleanup.json`）。
- 机制表 = `test_reports/f34/mechanism_table.md`（条件→判定→动作→证据 + 精确参数 + file:line + 测试）。
- **接续**：C-f34-3 只剩 root-auto（严格级终止+起搏）真实样本；需能稳定制造「根 busy 无 in-flight part 且 3×window 静默」的 provider 挂起窗口，否则维持当前不可判定。T3-5 node-scope 变体按 N6/N7/N13 待人类裁。


---

## 2026-11-04 f34 root-auto 红队叶 note（append-only）

### 一、工程过程

1. 读齐 f34 四锚/closeout/机制表，确认 root strict 判据（`f34_hang_guard.py:1641-1689`）与 E 起搏（`f34_eureka_guard.py:1093-1187`）。
2. A1–A6 攻击向量探索：v2 ModelUnavailable → 500 无 retry → v2 挂起无 legacy status → 嵌套 location config 不可达 → 项目配置 lmstudio + dummy credential 两栈可达（`phaseA/probe_both_stacks.json`）。
3. 首次完整跑失败归因：legacy prompt 未带 `agent:"eureka"` 使会话 agent 落成 build 被 root 过滤；`tick=1000` 使 `blind=3s` 先于 strict=9s（`superseded_1654_guard/`）。
4. 修正后完整跑 PASS：`agent:"eureka"` + `tick=5000` + `sse-read-timeout=30`（`run_165637/`）。
5. 红先证两跑 + 器械自检 + 精确清理。

### 二、交接状态（三值）

- **root-auto 严格级 = 已闭合（PASS，受控 provider 边界）**。
- **C-f34-3 = 未闭合**（root-auto 子项已清；剩余 Cherry main-action / TerminalRecord + T1/T8）。
- **CP-f34-2 / CP-f34-final = 未闭合**。
- 未自报 task_id（闸门包由上级续接）。

### 三、最终结果

- 证据：`test_reports/f34/w1/redteam_20261104/README.md` / `phaseB/root_strict/result.json` / `run_165637/guard/**` / `phaseB/red_first.json` / `MANIFEST.sha256.json`。
- 变更档：`.trae/documents/20261104_模块0_f34root-auto红队强制样本.md`。
- 边界：唯一受控替换 = provider 上游 + 临时可用性注入；kernel-direct 终止；未起 Cherry dev；未触碰人类 Cherry 23333 / 共享核桥进程。

### 四、接续入口

- 若人类要求补 Cherry 主行动样本：需 dev 实例窗口（预计 free 需先 >8.7GB，或人类批准资源豁免），以 `test_reports/instances/dev-33-f34redteam` 为落点；主行动 sidecar 由该实例写，`terminatedBy` 应为 `cherry_main_action` 且 `cancelReason.terminal` 存在。
- 若不补：由上级按 `phaseB/gate_package.md` 选项 A/B/C 裁决 C-f34-3 与 CP 三值。


---

## 2026-11-04 根会话语义特殊处理（诊断 / 证据 / 接续）

### 做到哪了

- 根会话语义已按人类授权落地为「特殊处理」：RootTerminalRecord（scope=root / parent=null / actor=guard）+ guard-only 专用门；M13 子代理记录零变化。
- dev-41 live 完成：真实 eureka 根 root strict（treeSilence 10114ms）→ main-action 根终止 → 起搏 → 恢复；root record 三路同帧 PASS。
- 证据：test_reports/f34/w1/root_semantics_20261104/**；变更档 .trae/documents/20261104_模块0_f34根会话语义特殊处理.md。

### 为什么

- 根无祖先导致 §5.5 自指 FORBIDDEN + M13 parent 必填 + 第 4 路无父 task part 三层同时为真；不改 M13、不削弱一般门、不伪造第 4 路。
- 专用门四条件（driver=guard / actor=target / registered / parent=null）确保人类自控 root 仍走输入栏；集群 IPC 无法触达。

### 未闭合项

- C-f34-3 / CP-f34-2 / CP-f34-final 未闭合：待 GN-004 + 人类终签；T1/T8 未在本批重跑。
- public 契约未落位（Geass s0601 MINOR）。
- 闸门包 4 问已列于变更档 §5.5。

### 接续入口

1. Geass 落位 public/schema/subagent/root_terminal_record.schema.json（以 contract_package/ 为提案）+ ClusterTerminateResult.record oneOf 扩展。
2. GN-004 独立审查 + 人类 [V] 回答 §5.5 四问。
3. T1/T8 另行核算后更新 C-f34-3 / CP 三值。

---

## 2026-11-04 GN-004 CAUTION-PASS 后回修（诊断 / 证据 / 接续）

### 做到哪了

- GN-004 结论 = 警示放行（无 SOFT_BLOCK）；本叶只做回修，不改产品语义。
- P1-3 已精确化：root「三路同帧」= 1 个 frameId + ②③ 两份 guard 投影，不是三个独立本源；③ 由 guard 再次 `terminate` 取得，核端点硬编码 `reason=hung`/`source=arbiter`，`nativeTerminalPresent=false`；父 task part = N/A。
- P2 已修：change doc §5.1 转义吞字（控制字符 0 残留）；补 pytest 全量日志（91 passed）、typecheck:web/node 日志、contract_check 日志。
- P2 已登记：双实现 / `scope` 语义 / F34E token 信任边界 / `cause` 超集 / human root 仅单测。

### 为什么

- 三路原措辞易被读成三个独立本源；实际只有 ① 是 record 本源，②③ 是同一 frameId 的 guard 投影，③ 的 native 部分只有核 cancelReason（无 terminal/frameId）。
- typecheck:node 的 R9BusContract(140,26) TS18046 与 typecheck:web 的 R2C1DetailSafe(17,10/28) TS2305 均早于本批（文件 mtime 2026-10-27 / 2026-10-25），不在本叶写面；本批未修改这两个测试文件。

### 未闭合项

- C-f34-3 / CP-f34-2 / CP-f34-final **仍未闭合**：待人类终签；T1/T8 未在本批重跑。
- public 契约未落位（Geass s0601 MINOR）。
- typecheck 预存在错误是否接受不在本批修复 → 闸门包第 5 问。
- 登记项（双实现收敛 / cause 超集收紧等）未在本批修改。

### 接续入口

1. 人类回答变更档 §5.5 五问（含 typecheck 预存在错误是否接受）。
2. Geass 落位 public/schema/subagent/root_terminal_record.schema.json + ClusterTerminateResult.record oneOf 扩展。
3. 独立支线处理 R9BusContract / R2C1DetailSafe 预存在类型错误。
4. T1/T8 另行核算后更新 C-f34-3 / CP 三值。

---

## 2026-11-04 C-f34-3 收口（授权口径：诊断 / 证据 / 接续）

### 做到哪了

- Geass 已落位 RootTerminalRecord 1.0.0 + `subagent_cluster_actions` 1.2.0 + 两份 CHANGELOG；四文件 SHA256 实算与 LANDING 一致。
- 落位后契约复验：**38/38 PASS**（oneOf 唯一命中、M13 七定义 + errorCodes/namespace/invokeHandlers 未变、非法载荷 8/8 拒绝、红先证变异判红）；证据 `test_reports/f34/w1/root_semantics_20261104/reverify_20261104/**`。
- **C-f34-3 = 已闭合（授权口径）**：人类显式批准 + GN-004 警示放行（无 SOFT_BLOCK）+ P1/P2 回修；通道 A/B 证据齐；T1/T8 本批未重跑按授权接受。
- 收口登记：`ledger/closure_f34_20261104.md`（含残余、渲染层适配请求、治理账本差异）。

### 为什么

- C-f34-3 的阻断点（root main-action TerminalRecord）已由根会话语义特殊处理补齐并 live 验证；契约落位后复验证明 oneOf 判别唯一、M13 未被污染。人类明确授权推进收口，故按 `已闭合（授权口径）` 登记，而非以「技术面 PASS」偷换产品闭合。
- CP-f34-2 的判据仍含 T1/T8 真机；T1/T8 未在本批重跑 → **不能**随 C-f34-3 外溢闭合，如实保持未闭合。
- typecheck 预存在错误非本批写面，人类已授权接受，但仍作为残余登记，避免「无错误」假象。

### 未闭合项

- **CP-f34-2 = 未闭合（条件未闭合）**：T1/T8 当前版本未重跑。
- **CP-f34-final = 未闭合**：W1-β 联合收口未启动。
- **R1** typecheck 预存在错误（node 1 / web 2）已获接受但未修复。
- **R2** T1/T8 当前不可判定（历史证据 + 本批 root 样本）。
- **R3** 渲染层 `useClusterTreeActions.ts` `record` 类型窄于 1.2.0 契约（f27 所有者适配；f34 不直写）。
- **R4** 前批 P2 登记项（双实现 / scope 语义 / token 边界 / cause 超集 / human root 仅单测）。
- **治理差异**：submission `awaiting_human`、缺 `human_approved`；执行领先账本，交治理面核对（未伪造）。

### 接续入口

1. f27 所有者按 closure ledger §四 适配 `useClusterTreeActions.ts`（file:line + 补丁建议 + 验收建议已给出）。
2. 治理面核对 submission `f34-root-terminal-record-1.2.0-20261104`：按真实人类裁决补记 `human_approved` 或回问人类；f34 侧不改账本。
3. 若需收紧 CP-f34-2：在同一版本上重跑 T1/T8 并回填；独立支线处理 `R9BusContract.test.ts` / `R2C1DetailSafe.r2c1.test.tsx` 预存在类型错误。
4. 收口后状态以 `current-note.md` 七字段为全局权威（本叶只读，未写）。

---

## 2026-11-07 S-B2 收口准备叶（静态证据 / 方案；append-only）

> 性质：**只做静态证据整理与方案**；不跑 live、不启 dev、不启停共享核/桥、不改产品码、不写 `public/**`/`current-note.md`/rules/根 AGENTS。
> 交付：`ledger/s_b2_package.md`（CP-f34-2 缺口 / root-auto 真机方案 / T3-5+N6/N7/N13 / 双通道缺口 / 三段交接）。
> 四锚已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（全文，2026-11-07）。

### (1) 工程过程

1. 读齐四锚全文 + note 关键段 + branch_gap_audit f34 段 + `f34e/b6_live/REPORT.md` + `LIVE_PREREQ.md` + `T3-5_ROOT_CAUSE.md` + `redteam_20261104/phaseB/{SUMMARY,gate_package}.md` + `root_terminal_record.schema.json`（只读）。
2. 消歧：`CP-f34-2`（检查点=双通道全绿）≠ `C-f34-2`（实现判据）；N6/N7 存在三套撞号（A-N6/A-N7 设计判据 / T3-5 域 N6/N7 / W1-INFRA 域 N6/N7）。
3. 逐条整理 CP-f34-2 子项（CP-2a~2h）证据/缺口/owner；**发现 G-5 已由 `public/config_template/subagent_limits.schema.json` 1.1.0 补齐（graceMs/confirmMs）**，checklist §十九「无 graceMs/confirmMs」为旧口径。
4. 设计 root-auto 最小真机测试（设计A：真实 provider + 代理黑洞；设计B：人类裁定接受受控 provider 边界），含六值/时间墙/live 前置；本轮不执行。
5. 经 F40 静态复算 A-N6/A-N7：`3 passed in 1.26s`，适配器 wall `7.742s`（证据 `ledger/s_b2_static_evidence_v2/**`）。

### (2) 交接状态（三值）

- **CP-f34-2 = 未闭合**：T1/T8 当前版本未重跑、root-auto 真实模型未证、T3-5 node-scope 待 N6/N7/N13 人类裁决、人类未终签。
- **C-f34-3（严格双通道全绿）= 未达成**（仅授权口径闭合）；**C-f34-2（实现）/ G-5 = 已闭合**。
- **root-auto = 受控 provider 边界 PASS；真实模型路径当前不可判定**。
- **T3-5 guard subtree = 已闭合；node-scope = 待裁**；**A-N6/A-N7 通道 A = 已闭合**（本轮复算）。
- 不宣称 f34 / CP-f34-2 / 双通道全绿闭合。

### (3) 最终结果 / 接续入口

- 结论：CP-f34-2 剩余缺口收敛为「T1/T8 重跑 + root-auto 真实 provider（或裁定）+ N6/N7/N13 裁决 + final [V]」；实现/契约项（含 G-5）已非缺口。
- 建议：N6=1a（guard 驱动，T3 本质 guard 测试）、N7 转 f27/cherry（node 语义产品需求）、N13 以终止记录为准 + 定义结算窗。
- 接续：人类先裁 N6/N7/N13 → live 叶单窗口重跑 T1/T8（经 F40）→ 按设计A补 root-auto 或人类设计B销项 → 回填 checklist（G-5 旧口径更正 + CP-f34-2 子项三值）→ 送 GN-004 复核。
- 详见 `ledger/s_b2_package.md`。

---

## 2026-11-07 S-B6 T1/T8 当前版本重跑叶（append-only）

> 角色：S-B6（f34 CP-f34-2 机器复核叶）。只补证据；**不宣称 f34 / CP-f34-2 闭合**。写面 = 本 ledger + 本 note + `test_reports/f34/**`。未写 `public/` / 产品码 / rules / 根 AGENTS / current-note。未起 dev、未触 offset 45/48、未碰人类 Cherry。
> 简报全文 = `ledger/s_b6_t1t8_brief.md`。

### (1) 工程过程

1. 读齐四锚原文（spec/topology/tasks/checklist 关键判据段）+ note 末段 + `ledger/s_b2_package.md` + `f34e/b6_live/REPORT.md` + `test_reports/_harness/README.md` + `f24gb/live_window/**` + AGENTS §4.13/§4.16。
2. 判定 T1（双叶）/ T8（多级）为共享核 4096 + 桥 8770 + `f34_eureka_guard` 的行为链 MDLT，**不需要 Cherry dev**（沿用历史 `b6_live` T2/T3 形态）；因此不消耗 offset 45/47/48。
3. 新增探针 `test_reports/f34/f34e/b6_live/s_b6_probe.py`（内建 110s case deadline、PROGRESS 心跳、精确 PID 清理）。
4. 经 F40 执行：T1 三次（run1 oracle 缺陷 / run2 守卫 blind=UNDECIDABLE / run3 canonical PASS）、T8 一次（PASS）。

### (2) 交接状态（三值）

| 项 | 三值 | 证据 |
|---|---|---|
| **T1 双叶（当前代码）** | **PASS（本叶 live）** | `test_reports/f34/s_b6_live/t1_run3/**`：A 静默 terminated+confirmed+idle（silence 65524ms）；B 文本 134→29492 且未终止；零 fallback；root user delta=0；F40 `20261107T030339Z_34276`，wall 77.6s |
| **T8 多级解链（当前代码）** | **PASS（本叶 live）** | `test_reports/f34/s_b6_live/t8_run1/**`：grandchild terminated；child 无误伤；child task part error+cancelReason → 恢复 `T3-CHILD-DONE`；零 fallback；root delta=0；F40 `20261107T030509Z_35456`，wall 36.5s |
| 红先证 / 器械自检 | **成立** | 两案反事实断言均触发 AssertionError；T1 frames=418、T8 frames=52/connected=true；`observations_made=true` |
| root-auto 真实模型 | **当前不可判定** | 未做、未用 fake 冒充 |
| N6 / N7 / N13 / T3-5 node-scope | **待人类** | 未改判 |
| **CP-f34-2 / f34** | **未宣称闭合** | 本叶只补 T1/T8 子项；不外溢 |

### (3) 最终结果 / 接续入口

- 事件：T1 run1 = oracle 误用 `decision.target`（事件实际顶层 `sessionId`），非产品结论；T1 run2 = 守卫全程 stream blind（23×undecidable、0 arbitration）→ **UNDECIDABLE（器械未接通），非产品红**；run3 将 tick 调 5000ms（stale 15s）后稳定。两轮均原样保留于 `t1_run1/`、`t1_run2/`。
- 资源：T1 avail min 10087MB / child RSS 88MB；T8 avail min 9813MB / child RSS 80.6MB；均未触 6144 / 1024 门。守卫按自身 PID 清理，无残留；共享面 owner 前后不变（4096=9892 / 8770=11180 / 23333=16492）。
- 残余（装置层，不改产品判据）：共享核 SSE 心跳稀疏导致守卫启动期 blind 约 50–65s；建议后续调大 tick 或补连接过渡事件。
- 接续：CP-f34-2 仍差 root-auto 真实 provider 样本（或人类裁定）+ N6/N7/N13 裁决 + 人类 final [V]。**不得**把本叶 T1/T8 PASS 写成 f34 / CP-f34-2 闭合。

---

## W3-I · 测量/验证设计登记（2026-11-08；append-only）

> 身份：W3-I（测量/验证设计叶）。**静态设计，未跑 live / 未起 dev / 未注入 / 未改产品码·current-note·public·用户 DECISION_SHEET**。

- **N6 guard 展开**：N6 的「guard」= **G1 f34-E eureka 无响应仲裁器**（`f34_eureka_guard.py`；`arbitration/terminated` / `guard/failed/arbitrated`）；G2 f34-D 同判据族；其余权限/核看护/桥看护/B7/资源/UI 状态 guard 属不同层，见设计 §一全量清单。
- **T3-5/N13 测量设计**：三档（general/extreme/heavy_tail）；指标 `D_abort / D_record / D_proj / D_total`；`D_total<300ms` = PASS、300ms–1s = OBSERVABLE（必须上报）、`≥1s` = DEFECT（N13）；预终止态须显式非终态且有界；含采样、幂等、红先证、器械自检、F40/墙/资源/证据落点。
- **现有锚点**：`t3_5_terminal_events_strict.json` 的 `D_record` = +302/+303/+350ms（已贴/超 300ms 线）；`record→UI` 是主要未知（node-scope 曾 2.5min running）。
- **脚本骨架**：`test_reports/f34/w3i/probe_w3i_async_termination.py`（**未执行**；dry-run 只跑合成 RED/GREEN；live collector 为显式桩）。
- **2G/A1-02**：`f34/ledger/gn004_2g_request.md`（GN-004 问题 + 候选 + 可验证判据）；**不批准 2G、不写永久 2G**。
- **N7**：确认由 f27/cherry + f39 投影承接，**不作 f34 闭合门**；接口/验收见设计 §四。
- 三值：设计**已完成**；实测**未执行（当前不可判定）**；f34/CP-f34-2 **未宣称闭合**。

---

## ⑳ 2026-11-08 F34-TAIL · 四锚已读 + 器械 anchor0 修复（诊断草稿）

### 四锚已读

- f34 spec.md / 	opology.md / 	asks.md / checklist.md 原文主体 + 
ote.md；ledger/{n13_fix_brief,w5l5c_live_brief,w5l5b_si_brief,w3i_measurement_design}.md；	est_reports/f34/w3i/**；F40 README；decision_reconciliation T3-5/N6/N13 段。**读取时间 2026-11-08。**

### 做到哪了

- 只读定位 W5-L5c 重尾 4/4 UNDECIDABLE(anchor0) 为**器械缺陷**：(A) reload 后未等 cluster tree 重填充目标节点即装 observer（旧 
ead_post_reload.hits=0/mut=2）；(B) 复用/污染 root 上 
ewbusy 选到历史遗留 busy 子会话（旧 child e482/e483 旧基），其终止 record 不在当前 root part（repeat 	_record=null）。
- 器械修复（不改 judge/oracle）：probe_f34tail.py 新 root 绑定 + fresh-child 选择 + reload 先锚点后观测（45s 有界）+ 记录 fallback（真实 parent / frameId 扫描）。
- 红先证：
ed_first() 10/10 ll_ok=true（含 anchor 判据三例）。

### 为什么

- reload 后 renderer 重建、树重拉与 React commit 有可观测延迟；固定 14s 立即判 UNDECIDABLE 会掩盖真实观测机会（器械假 UNDECIDABLE）。
- 共享核按 directory 过滤，历史 dev 会话残留；探针若按「任一 busy 子会话」选目标，会测到无关旧会话（器械假红/假不可判定）。新 root + fresh-child 是测量正确性前提，不改产品语义。

### 未闭合项（本段）

| # | 项 | 三值 |
|---|---|---|
| T-TAIL-1 | 重尾/reload/repeat live 样本 | 待执行（本段仅器械修复） |
| T-TAIL-2 | D_proj <300ms | 未达（承接 N13-FIX） |
| T-TAIL-3 | T3-5 闭合 | 未宣称 |

### 接续入口

- ledger/f34_tail_brief.md（本叶交付）；live 证据 	est_reports/f34/w3i/f34tail/**。

### ⑳-结果（2026-11-08 live，dev-47 / offset 47）

- **器械 anchor0 修复成立**：reload nchor_established=true 4/4（旧 W5-L5c 4/4 UNDECIDABLE 已消）；red-first 10/10 all_ok。
- **general 11/11 有效 OBSERVABLE**：D_total p50 345.7 / max 419.1（11/11 <1s，2/11 <300ms）；D_proj p50 690.7 / max 756.7（11/11 <1s，0 <300ms）。
- **extreme 11/11 有效 OBSERVABLE**：D_total p50 502.4 / max 616.9（11/11 <1s，1/11 <300ms）；D_proj p50 1127.4 / max 1292.9（3/11 <1s，8/11 ≥1s，0 <300ms）。
- **repeat 4/4 有效 OBSERVABLE**：frame_stable 4/4（重复 abort 未改 frameId）；D_total 4/4 <1s。
- **reload**：anchor 4/4 建立；post-reload 终态收敛 **1/3 ~12.6s（DEFECT）/ 2/3 >30s 无 flip（UNDECIDABLE ui）** ⇒ 投影恢复不一致（f27/模块12/f39 面，非 f34 guard）。
- **<300ms 未达**（D_proj 0/26；D_total 3/26）⇒ 触发设计分叉：写 ledger/second_decision_f34_t3_5.md，**停止该点不自行裁**。
- **三值**：T3-5 **未闭合（UNDECIDABLE 长尾）**；重尾 **部分测量**；预终止态 **当前不可判定**。**不宣称 T3-5 闭合、不把 OBSERVABLE/UNDECIDABLE 写成 PASS、不批 2G。**
- 清理：launcher 33284 /T /F 精确终止；实例三口 FREE；共享面 owner 前后一致；offset 47 释放。证据 	est_reports/f34/w3i/f34tail/**；brief ledger/f34_tail_brief.md。

---

## ㉑ F02-DEEP3（2026-11-09）终止链路优化与 HTML 报告

> 四锚已读（spec/topology/tasks/checklist + 本 note）；DEEP1/DEEP2 + n13/w5l5c + f39/f27 终端链 + U0/桥/核 abort + F40。dev-45 offset45；共享核 4096(21340)/桥 8770(7544) 只读；23333(6656) 未触；**未起 dev 实例**。

### 阅读记录
- DEEP2 已钉死 A_pre 主导（~72%）与全表分页机制；本批据此实现 O1，并补齐 O8/O9。
- O1 核端点为 `/session/:id/children`（`SessionPaths.children`，按 `parent_id` 精确查询）；无/失败回退全表。

### 诊断草稿
- **O1**：`childrenOfKernelSession()` + `kernelTreeDescendants()` children BFS；保留 `kernelTreeDescendantsViaFullList()` 回退；节点上限 5000；环保护。微基准 30×2：1 后代 770.4→55.7 ms（13.83×）、8 后代 834.3→176.2 ms（4.73×）；集合等价 true；65 真实目标 BFS p50 32.5ms / p95 89.3ms（0 失败）。cherry typecheck:node RC0。
- **O1 建模**：A_pre 1129.8→415.1–471.7 ms；D_abort 1583.3→868.6–925.2 ms（−42–45%）。**未跑 live ⇒ UNDECIDABLE，不冒充绿**。
- **O8**：`preTerminationOverlay.ts` store + NodeActionPanel mark/clear/TTL 15s + ClusterTreeNode `data-pre-terminating`/`data-terminate-request-id`/「终止中…」徽标。不写 `data-state=cancelled/failed`、不写 terminalFacts；真实终态优先；按 nodeId 幂等。模块12 tsc RC0；store 单测 6/6。
- **O9**：`ClusterTreeTrigger` 面板 open 态 sessionStorage 持久化；cherry typecheck:web RC0。reload 恢复省 ~0.75 s。
- **纠正**：DEEP1「terminalFacts 不跨 reload 持久化」废弃；reload 长尾 = 恢复/重锚，不是投影。9/11 terminal + 2/11 running。
- **未做/未测**：O1 live post-O1、O8/O9 live、2/11 reload running 修复、O2/O3（需裁决）、provider/SSE/负载/深>3 层。

### 审查记录
- F40 唯一入口；代码级墙；六值；红先证（O1 判据可区分前后；O8 overlay≠终态反事实）；集合等价独立校验。
- 未写 public/current-note/DECISION_SHEET；未重启共享核/桥；未触 23333。

### 三段交接
- (1) 过程：读齐输入 → 变更档 → O1 → O8 → O9 → 双端 typecheck → O8 单测 → O1 微基准（30×2，F40 PASS）→ 汇总分析 → 8 图 → HTML → 四锚 append。
- (2) 状态：O1/O8/O9 代码 **已实现**；O1 微基准 **已取得**；O1 live post-O1 / O8 live / O9 live **UNDECIDABLE**；2/11 reload running **已定位未修**；f34 完全闭合 **未宣称**。
- (3) 产物：`ledger/F02_DEEP_DIVE_3.md`；`test_reports/f34/w3i/f02deep3/**`；`test_reports/f34/f02_report/F02_TERMINATION_REPORT.html`（8 图内嵌）；变更档 `.trae/documents/20261109_模块0_F02终止链路优化O1O8O9.md`。
- 接续：live post-O1 复测（各场景 ≥10）；O8/O9 live 断言；2/11 running 取证；O2/O3 呈裁。

### 终态处理
- 本段为 append；不改写既有段落。**不得**据本段宣称 f34 完全闭合。


---

## F02-EXTREME 第四轮（2026-11-09，append-only）

> 身份：F02-EXTREME 极端优化组 lead｜dev-45（offset 45，共享核 4096 / 桥 8770 只读；23333 未触）｜G0/lelouch + performance-lowering-meta **显式加载**。**不宣称 f34 完全闭合**。

### 阅读记录
- 四锚已读：spec.md / topology.md / tasks.md / checklist.md（2026-11-09）；继承 DEEP1/2/3 + f39/f27 终端链 + U0/桥/核 abort + F40 README。

### 诊断草稿（关键结论）
- **post-O1 live 实测（补 DEEP3 最大缺口）**：pre-O1 → post-O1，`A_pre 1129.8 → 24.7 ms（−97.8%）`、`D_abort 1583.3 → 350.6 ms（−77.9%）`。DEEP3 的 ESTIMATE(845–925ms) **作废**（高估 ~2.4×）。
- **瓶颈搬家**：`A_pre 72%→9.5%`，`A_stop 26%→89.2%`（325ms，含核 `processor.ts` 250ms tool settle）。软件枚举已榨干。
- **N5（完成 O4）已实现 + live**：`pollKernelSessionIdle` 改 push mirror；parent `A_cascade 139.5→102.0（−37.5ms）`，目标链 D_abort/D_proj 无显著变化（符合预期）。typecheck:node EXIT 0。
- **N2 审计后撤回**：活动路径 `/children` BFS 为 O(后代) 次请求，大子树可能慢于全表（回归风险）→ 未落码，从 `pre_edit_snapshot/` 回滚。
- **reload**：post 10 样本 **10/10 锚点即 terminal**（无 2/11 running 回退）；恢复 ~9.0s = boot 0.21 + re-anchor/hydrate 8.76 + flip 0.23（非终止语义）。

### 未闭合项
- provider 黑洞 / SSE 断连 / 机器负载 / deep>3 层 = **UNDECIDABLE（未测，依纪律）**。
- O2/O3/O5/跨进程 terminating/confirmedAt/抢先帧 = **分叉，呈裁**（`ledger/F02_DEEP_DIVE_4_FORKS.md`）。
- f34 完全闭合 = **未宣称**。

### 接续入口
- 下探 <350ms → 裁 O5（核 settle）；affected 取舍 → 裁 O2/O3（s0601）；活动路径 → 先做大小分档+层并行再评 N2。详 `ledger/F02_DEEP_DIVE_4.md`。


## 2026-11-09 F02-EXTREME5 第五轮交接（诊断草稿区）

- 做到哪了：O2/O3 已实现+live（f27ClusterActions 43/43；84/84；O3 命中 32）；O5 源码改+typecheck 0+单测 16/16，live UNDECIDABLE（binary 未重建）。
- 为什么：O5 的 250ms 在 abort 路径是死等（流断⇒done 永不 settle），且经 Runner.cancel→Fiber.interrupt→cleanup 计入 A_stop；O3 初版违 F6 已自纠为「跳中断但确证 idle」。
- 未闭合项：O5 live（需 binary 重建+共享面授权窗口）；reload n≥10；provider/SSE/负载/deep>3（UNDECIDABLE）。
- 接续入口：O5 binary 重建 runbook → 复测；O2 契约语义 s0601/Geass。详见 `ledger/F02_DEEP_DIVE_5.md` / `ledger/F02_ROUND5_BRIEF.md`。
- 四锚已读：spec.md / topology.md / tasks.md / checklist.md（2026-11-09）。

---

## 2026-11-09 F02-ROUND6 第六轮交接（诊断草稿区）

> 四锚已读：spec.md / topology.md / tasks.md / checklist.md（2026-11-09）；继承 DEEP5/ROUND5 + f39/f27 终端链 + U0/桥/核 abort + F40 README。**不宣称 f34 完全闭合。**

### 做到哪了
- **O5 永久切除**：`processor.ts` abort 路径完全跳过 250ms settle（非 abort 保留）；单测 20/20；typecheck 0；红先证旧 279/337/261ms→红、新 11/9/11ms→绿。
- **binary + 核**：baseline `BA4F04FD…` → 新 `49E415C4…15C`（`0.0.0-dev-202611090044`）；旧 guard 25960 / kernel 2360 → 新 guard 26256 / kernel **30504**；lease/health/真实 exe/桥/Cherry 五验 PASS；桥 8770 未重启；23333 未触。
- **七类 live**：158 valid（22/22/22/21/25/22/24，每类 n≥20），全 OBSERVABLE。**D_abort 291–593 → 31–79ms（−83%~−88%）**；D_total_click parent 892.5→**614.0**（−31.2%）、deep 727.5→**546.7**（−24.9%）、single 475.0→**535.1**（+12.7%）、chain 556.1→**569.9**（+2.5%）。
- **报告**：`F02_TERMINATION_REPORT_ROUND6.html`（5 图内嵌、自包含、外链 0）；DEEP6；BRIEF；四锚 + 本 note append；旧两版 HTML 顶部取代横幅。

### 为什么
- 250ms 在 abort 路径是**死等**：流 fiber 已断 ⇒ 残留 `done` 永不 settle ⇒ timeout 必烧满；`Runner.cancel` 的 `Fiber.interrupt` await `ensuring(cleanup())`，故它直接计入 D_abort。O5 直接切除，不改变正确性（残留项必未结算、已结算已 delete、其后仍标 aborted）。
- **瓶颈搬家**：D_abort 已不是用户可见延迟主项；剩余 504.6–628.4ms 在 `record→UI` 投影（D_proj）。O5 让核更早停，把此前被慢 ack 重叠/掩盖的投影延迟完整暴露。
- **口径效应**：`D_total_kernel = D_proj + D_record`，`D_record ≈ −D_abort`；abort 变快会让 D_total_kernel 等量上升。**不是回退**，判据只看 D_total_click。

### 未闭合项
- **＜300ms 点击→UI 未达**（508.6–635.1ms，缺口全在 D_proj）。
- **D_proj 投影链路未动**——是否属 f34 授权面、是否需跨进程时序语义改造，**须人类裁决**。
- **负载方差未隔离**：single/chain 的 D_proj +57/+13ms 可能含负载方差（avail 6100–12684MB；4 次 BLOCKED），需低负载对照复测才能定论。
- provider / SSE / 负载 / deep>3 = **UNDECIDABLE（未测）**；reload 本轮未测（沿用 R4 10/10 terminal，不作为本轮结论）。
- **f34 完全闭合 = 未宣称。**

### 接续入口
- ① D_proj 立项（呈裁：授权面 + 是否改跨进程时序语义）；② 低负载对照复测（判定 D_proj 方差）；③ provider/SSE/负载/deep>3 受控扰动另批；④ reload 口径补测。
- 详见 `ledger/F02_DEEP_DIVE_6.md` / `ledger/F02_ROUND6_BRIEF.md` / `F02_TERMINATION_REPORT_ROUND6.html`。

### 四锚已读
- spec.md / topology.md / tasks.md / checklist.md（2026-11-09）；note.md（本节）。

<!-- F02-ROUND7-ADDENDUM-20261109 -->


---

## F02-ROUND7（2026-11-09）诊断记录

### 阅读记录
- 四锚已读（spec/topology/tasks/checklist）+ 本 note；DEEP6/ROUND6 已读；读取时间 2026-11-09。
- 数据源：`f02deep6/dev45_f02deep6_stdout.log`（frames=336/stops=172/cascades=172）、`round6_*/timeline.json`、`stats_round6.json`。

### 诊断草稿
- **发现**：D_proj 可拆为 `A_main 137ms + B_render 411ms`（n=124，p50）；渲染段占 74%，且 single 小树也≈390ms ⇒ 近常数、非规模。
- **证伪**：record 推送晚（级联收尾后 DOM 仍迟 370–508ms）；swapHold hold（已移除）；主进程停止仍慢（仅 137ms）。
- **判断**：瓶颈二次搬家至渲染末端；主进程继续压最多 ~100ms，真正的 ＜300ms 关卡在 `B_render ≈ 400ms`。
- **未决**：`B_render` 内 IPC 投递 vs React commit（需 live 插桩）。
- **下界**：≈90–150ms ⇒ ＜300ms 物理可行。
- **自审边界**：自算数字已回链原始日志/样本并给复算脚本；**独立复核未做**（需 GN-004/他人），故不升级为「已优化」。

### 审查记录
- 无（本轮未发起 GN-004；如需对外结论应另起独立复核）。

### 终态处理
- 保留；接续入口 = DEEP7 §七 插桩协议。


<!-- F02-ROUND8-ADDENDUM-20261109 -->

---

## 2026-11-09 F02-ROUND8 交接（append-only）

- **做到哪了**：R8 完成 G0+popper-sword(coding) 显式加载、D_proj 全链矩阵（9 节点）、R7 反向取证（对照段 A_main +29.0ms / H1–H6）、离线复算（R6 124 / R7 157，identity 0.0）、P1-b 默认 OFF 代码 + gate/红先证/typecheck、插桩协议、preflight（BLOCKED）、7 图 R8 HTML、DEEP8/BRIEF/变更档、四锚 append。
- **为什么**：R7 反向需先分「环境漂移 vs 代码项」；无收益证据的最高嫌疑项（flushSync）应默认关而非保留；无插桩不改 B_render 内部（防盲改）。
- **未闭合项**：R8 live（BLOCKED；共享面 DOWN 未重启）；B_render 内部 IPC/commit/paint；H6 流式积欠；P1-b 净效应；＜300ms；f34 完全闭合。
- **接续入口**：授权窗口起共享核/桥 + dev-45（offset 45）→ 按 `R8_INSTRUMENTATION.md` 先 single n≈8 定性 H6 → P1-b/流式降载 feature-off A/B → 七类 ≥150 复测。**不得**把本轮当 PASS / ＜300ms / f34 闭合。
- **四锚读取**：spec.md / topology.md / tasks.md / checklist.md（+ 本 note）已读，2026-11-09。


<!-- F02-ROUND9-ADDENDUM-20261109 -->
---

## F02-ROUND9（2026-11-09）交接（append-only）

- **做到哪了**：完成 G0/lelouch + popper-sword(coding) 显式加载；A_main/B_render 双链插桩（renderer 6 点 + 主进程 6 阶段）；facts hook flushSync 门控（默认 OFF）；typecheck web/node RC0；dev-45 + preflight PASS；single 诊断取得 2 个可分解样本（diag1/diag3）；B_render 内部 n=2 分账；R9 HTML 8 图 + BRIEF/DEEP9；清理 PASS。
- **为什么**：R8 只剩「B_render 359ms」一个黑箱；不插桩就无法判断 H6 vs commit vs flushSync。插桩先把黑箱变成可对照波形，再谈优化。
- **未闭合项**：R9 七类 ≥150（BLOCKED host CPU）；配对 A/B（UNDECIDABLE）；＜300ms（未达）；H-facts-flushSync / H-dup hooks（UNDECIDABLE）；f34 完全闭合（未宣称）。
- **接续入口**：干净主机窗口 → 同实例/同剧本配对 A/B（facts flushSync ON/OFF、轮询 50/20、P1-a/P1-b/P2）→ 七类 ≥150；terminal 优先通道 proposal（s0601）；React 侧（共享 facts store / 分段渲染 / 跳过终态重探）先 A/B。**不得**把本轮当 PASS / ＜300ms / f34 闭合。
- **四锚读取**：spec.md / topology.md / tasks.md / checklist.md + note 已读，2026-11-09。


---

## F02-ROUND9 完成轮（2026-11-09 晚）交接（append-only）

- **做到哪了**：G0/lelouch + popper-sword(coding) 显式加载；H6 terminal 专用优先通道实现（delivery/IPC/preload/renderer 去重/回退/F6 不变）；typecheck web/node RC0；fresh dev-45 + preflight PASS；H6/P1-b/facts 交错配对 A/B；七类矩阵 161 有效；analyze/build/report；清理 PASS。
- **为什么**：宿主 CPU 释放后重跑早前 BLOCKED 的 R9；H6 是「把 terminal 从 chunk/流队列剥离」的唯一直接验证；A/B 用同实例/同剧本/交错配对控制漂移。
- **未闭合项**：multi-session BLOCKED（第二 root 绑定未建立）；P1-a/P2 无运行时开关（继承 R7/UNDECIDABLE）；＜300ms 未达（+453.4ms）；f34 完全闭合未宣称。
- **接续入口**：① multi 探针补第二 root 后补 ≥20；② React commit 侧（共享 facts store / Canvas 分段 / 跳过终态重探）先 A/B；③ H6 保留 opt-in；④ 不把本轮当 PASS / ＜300ms / f34 闭合。
- **四锚读取**：spec.md / topology.md / tasks.md / checklist.md + note 已读（2026-11-09）。


---

## 2026-11-10 F02-R10 诊断草稿（append-only）

- **做到哪了**：四项实现 + 集成 + 同实例交错 A/B（P1/P2/P3/P4）+ 最终默认七类矩阵 + HTML + DEEP10/BRIEF + 四锚 append。P4 KEEP（−64.7ms，t=−2.26；帧→renderer −378ms）；P1/P2/P3 ROLLBACK。矩阵 7/7 ≥20，总 153；single p50 363.4，gap +63.4；不宣称 ＜300/f34。
- **为什么**：
  1. P1 的共享 store 用 `useSyncExternalStore` 把旧路径被 React 批处理的两次 `setState` 拆成两次同步提交（store→commit −17ms，commit→DOM +159ms），净 +121ms；证伪的是**实现假设**，不是「重复订阅」现象。
  2. P2 追加到 14 对后效应从 −27.8 收缩到 −10.6（t=−0.80），不显著。
  3. P3 在 single 只有 2 个节点，结构复用无总收益（t≈0）；树规模效应不在 single 外推。
  4. P4 让 stop 确证不等固定 50ms 拍，并把终态帧提前到 renderer 未进入 follow-up 忙碌窗口之前（帧→renderer 420→4ms）。
- **未闭合项**：＜300ms（+63.4）、f34 完全闭合、Worker 卸载（NOT_DONE）、P3 的树规模效应未单独 A/B、P4 在 final-defaults 下的纯粹效应（A/B 是在 all-ON 栈上做的）。
- **测试装置/环境事故**：共享核累计 ~6865 会话 + 启动期 mirror 全量回填导致 12s 冷样本/CDP 超时；处置 = fresh userData + 产品既有 env 旋钮限 1 页 100 条（复现 R9 ~100 会话实例）；未重启/未清理共享核/桥。另有一次把健康 run 误判为卡死而提前 kill（已归档在 `out_aborted_batch*`），不计入结果。
- **接续入口**：① 攻 React 提交 / A_main 剩余 ~63ms；② P3 在 parent/deep/long-tail 单独 A/B；③ Worker/Offscreen 卸载（先 A/B 再落地）；④ multi 已可观测，可扩样。
- **四锚读取**：spec.md / topology.md / tasks.md / checklist.md + note 已读（2026-11-10）。
- **current-note**：按本轮人类指令**未写**（`不碰 current-note`）；G2 全局同步留待授权窗口。

- **关键证据**：`test_reports/f34/w3i/f02deep10/stats_round10.json`、`out/ab_*/timeline.json`、`out/r10_matrix_*/timeline.json`、`F02_TERMINATION_REPORT_ROUND10.html`。

---

## 2026-11-10 F34 冻结登记（人类裁决 D-2；append-only）

> **性质**：**冻结登记**，不是闭合、不是结论；**不覆写** R1–R10 任何记录。

| 项 | 内容 |
|---|---|
| **裁决（原文）** | **F34 立即冻结**：保留 R1–R10 证据，停止 R11；F701 完成并接线后再解冻。不要动 F34 代码/实验。 |
| **冻结生效** | 2026-11-10（本行落盘即生效） |
| **保留（只读）** | R1–R10 全部证据（`test_reports/f34/**`、`F02_*` 报告、本 note 全部历史、四锚历史）；**不删、不改、不重跑** |
| **停止** | **R11 不启动**；R11 输入包（`test_reports/f34/r10_1/wp6/R11_INPUT_PACKAGE.md`）**只读保留**，不作核侧基线 |
| **禁止** | 不动 F34 代码（`modules/模块0_核适配层/f34_*.py` 等）；不跑 F34 探针/守卫；不重启 F34-E guard；不因 F34 起任何实例 |
| **解冻条件** | F701（eureka prokaryon）`FULL-WIRE` 完成并接线验收后，由人类/主线程解冻；**F34 支线自身不得自行解冻** |
| **冻结期口径** | 不得宣称 f34 已闭合 / 已达标；`<300ms` 仍为**未达**（single p50 363.4ms，gap +63.4ms）；`multi-session` 仍 BLOCKED（第二 root 未建立） |
| **与 F701 的关系** | F34 证据面仅作 F701 的**只读夹具口径参考**；F701 不改造 F34 资产、不复跑其探针 |
| **四锚读取** | spec.md / topology.md / tasks.md / checklist.md + note 已读（2026-11-10，F701 group lead 冻结登记） |


---

## 2026-11-12 F02-R11 第十一轮交接（诊断草稿区，append-only）

> 四锚已读：spec.md / topology.md / tasks.md / checklist.md + 本 note（2026-11-12）。**不宣称 f34 闭合、不宣称 ＜300ms。**

### 做到哪了
- **R10 复算（n=21）**：`evt→store_pre` p50 0.7ms；**`store_post→commit` p50 170.4ms（min 139.6 / max 187.8，σ≈12）**；`commit−t_ui` p50 −48.4ms。稳定性 ⇒ 确定性工作，非队列噪声。
- **P5 实现**（开关 `__eureka_entry_narrow`，默认 OFF）：入口不再直接订阅 `messages`/`messageBlocks` 原始快照（窄化臂返回冻结占位），assistantText 证据改为**布尔快照**；判定收敛为纯函数 `computeAssistantTextEvidence`；OFF 逐字保留 R10 行为。
- **插桩**：`render_start`/`render_end` 只读打点，把 `store→commit` 拆成「调度等待 / render 体 / commit 收尾」。
- **通道 A**：typecheck:web RC0；单测 7/7；harness 红先证经 F40（RED 缺 mark + RED 40ms drift 均 AssertionError；GREEN abs_err=0.0）。
- **装置**：offset 51（5224/9384/23384）；dev-51 自起；共享核/桥只读；启动器已删「按名扫 start_dev」。

### 为什么
- R10-P1/P2/P3 已证伪回滚、P4 KEEP，本轮不重做；`store→commit` 是唯一主导（占 B_render 73.6%），而入口对两片 store 原始快照的订阅会在终端提交窗口内级联重渲染面板 ⇒ 用「窄化订阅 + 布尔快照」而非新 store/双路径。

### 未闭合项
- **live = BLOCKED(resource)**：spawn 前 8976MB PASS；实例建立后 avail 4871–5803MB；F40 `avail_floor_mb=6144` 拒注入，有效样本 0。⇒ ＜300ms/ A/B / 七类矩阵 / B_render 内部三段 = **UNDECIDABLE**。
- 他支线驻留 opencode 会话约 5.1GB（不得杀）；单 dev 栈约 3.1GB 是测量必需成本。

### 接续入口
- 释放 ≥6144MB 或取得人类显式授权后：`launch_dev51_r11.py` → `run_ab_r11.py --item entry_narrow --runs-per-arm 7` → `run_matrix_r11.py --tier <t> --count 7`（每片 ≤120s，F40 唯一入口）。
- **不得**把 BLOCKED 写成红/绿；不得降 `avail_floor_mb`。


---

## 2026-11-12 F02-R11 live 执行（覆盖上轮 BLOCKED 登记；诊断草稿区）

### 做到哪了
- R1：`_fix_model.py` 改 ISO-Z；`agents` 1/1 ISO-Z；eureka 模型 `Cherry-deepseek:deepseek-v4-flash`；前端 #/agents、textarea×3、eureka 可见；核默认模型可解析。
- A/B：7 对 entry_narrow（21/臂）；ON p50 368.4 / OFF 376.0；Δ +2.9ms，t=0.05，wins 4:3 ⇒ **无收益，ROLLBACK（默认 OFF）**。
- 矩阵：7 tier 全 ≥20（21/20/20/20/23/20/22）。single p50 **317.8**、p95 693.4 ⇒ **＜300ms 未达（+17.8）**。
- B_render：4.1 / 0.6 / **151.0** / 35.4；store→commit 内 render_wait 10.4、**render_body 0.5**、**子组件 render+commit 136.5**。

### 为什么（归因）
- 170ms 级 `store→commit` 不是宿主/入口 render（0.5ms），而是**子组件 render + React commit/DOM/layout**。这解释了 R10-P1/P3 与本轮 P5 均无效：它们改的是宿主/入口，不是子组件树与 commit。
- single 317.8 与 R10 363.4 的 −45.6ms 来自环境/配置恢复（模型可解析、fresh 实例），**不能归因 P5**。

### 未闭合项
- ＜300ms（+17.8）；parent tier p50 725.3 / p95 1908.1（含 DEFECT，需单独归因）；identity 不可求值 6/146；GN-004 未发起。
- 期间 3 次 `BLOCKED(resource_avail_low)`：trim 空闲 working set 后重跑，未降阈值。

### 接续入口
- 下一步杠杆：子组件树 render/commit 分段（Profiler/longtask）→ 针对性裁剪；parent tier 单独归因。
- 不得据本轮宣称 ＜300ms 或 f34 闭合。

- **GN-004**：派发成功但执行失败（未取得子会话结论文本）→ 当前不可判定；不据执行者自述宣称审查通过。
- **清理**：dev-51 自起 PID 精确清场（cleanup.json verdict=PASS）；5224/9384/23384 FREE；共享 4096(29028)/8770(17960) 不变；23333(32184) 未触；offset 51 已 RELEASED。


---

## 2026-11-12 F02-R12 小规模 MDLT（诊断草稿区；append-only）

### 做到哪了
- 定义小规模档（single 3 对 = 9/臂，取自 R5 n=8 / R10.1 “single n≈8”）。
- 新增模块12 只读插桩（r12Marks）并做 4 次诊断：组件 render 体均 ≤2.8ms；**~120–160ms 落在 commit 阶段**（DOM + 子组件 layout effects）。
- 实现 Cube memo（`__eureka_r12_cube_memo`，默认 OFF）；修复 R12 探针 FRAME_LOG 路径（identity 从 0 可求值 → 3/3+3/3）。
- 正式小规模：ON p50 **355.2**、OFF p50 **451.3**；配对 Δ **−63.2ms**、t=**−0.42**。

### 为什么停
- 人类规则：小规模未达 <300ms 即停止；ON p50 355.2 ≥300，且 memo 未降低 store→commit（ON 163.3 vs OFF 148.5）。
- 不再连续重试；大规模 7 tier / parent 修复未进入。

### 未闭合项 / 接续（需人类裁决后再开新轮）
- 真正的杠杆不在「单节点 memo」，而在 commit 阶段整体（约 150ms）：候选 = 终态投影不触发整棵 Canvas 重渲染（投影分层/overlay，但须避免 renderer 合成终态与双路径税）或 LOD/feature-off 拆分；属架构取舍。
- parent tier 未修/未验证（R11 p50 725.3 / p95 1908.1，含 DEFECT）。
- identity 修复边界：R11 的 6/146 缺 mark 个例未逐例回放。
- **GN-004（R12）**：execution_succeeded 但 conclusion=当前不可判定（无实质判词）→ 不自批闭合。
- **清理（R12）**：dev-51 精确清场 PASS；三口 FREE；共享面 owner 不变；23333 未触；offset 51 RELEASED。


---

## 2026-11-13 F02-R13 N++ 工程落地与实测（诊断草稿区；append-only）

### 做到哪了
- 5 叶并行：域（结构/状态键、稳定复用、后代）、画布/ISO（节点值 memo、布局结构键、camera 门控、rails 缓存、force-fallback 钩子）、标签（placement/state 分离）、宿主/面板（vm 复用 + Panel memo）、装置（七项 + A_main + 路径 + 红先证）。
- 集成：模块12 `tsc` RC0、`vitest` 37 files/395 tests PASS、cherry `typecheck:web` RC0、dist 重建。
- R13 live：ON n=21、OFF n=22；**A_main 117.9 已补齐**；七项齐全；path=iso 21/21；fallback UNDECIDABLE。

### 结果
- **single D_total p50 439.6 ⇒ NOT_MET**；快模式（D_DOM≤200）ON 268.9 / OFF 253.4 ⇒ N++ 在 commit 段中性。
- **慢模式（D_DOM 200–300ms）9/21 ON、5/22 OFF**：双峰、与 arm 无关，是端到端主因。
- N++ 后 `D_commit` 110.5（OFF 108.0）基本持平；A_main 未改善（117.9 vs R10 119.0）⇒ 仅渲染层。

### 为什么（归因）
- R12 已证 commit ~150ms；N++ 把未变化节点/label 的 re-render/commit 降下来，但**没有消除慢模式的 post-commit 长延迟**（D_DOM 200–300ms），因此 p50 仍 >300。
- AB 切臂（OFF→ON）后 waiting_flip STALL：器械/切换缺陷（observer 目标节点未更新/被替换），不写成产品红；ON/OFF 顺序矩阵数据保留并披露漂移。

### 未闭合 / 接续
- 慢模式成分（post-commit 长任务/流式竞争/第二次 commit）需下一轮定位；fallback n>160 路径需真实/可信构造；AB 切臂需 reload-per-arm 或单实例单臂。
- **不宣称 <300ms、不宣称 f34 闭合**；需 GN-004。
- **GN-004（R13）**：execution_succeeded 但 conclusion=当前不可判定（无实质判词）→ 不自批闭合。
- **清理（R13）**：dev-51 精确清场 PASS；三口 FREE；共享面 owner 不变；23333 未触；offset 51 RELEASED。


---

## 2026-11-13 F02-R13.5a finalize（收口核验；诊断草稿区；append-only）

### 做到哪了
- 以**全新独立中层**（不复用 R13.5a 旧中层）读齐 R13.5a 全部落盘件 + `r13_5/**` 原始报告（只读）+ F34 四锚/note，按 5 类核验项（关键结论 / 旧口径 / 三处数值 / 证据链 / key）逐项核对。
- 向下拉起 1 个独立复核叶（`general`，task_id `ses_e2acd344effefjVdQpNo6G7Fpi`）从 raw 逐样本重算 14 项 → `INDEPENDENT_CHECK=PASS`（0 数值差）。
- 产出：`test_reports/f34/r13_5a/finalization/{FINALIZATION_RECORD.md, corrections_log.md, verification.json, independent_check.md, R13_5_R13_5a_FINAL.md|html}`。
- 最小修正 7 处文档不一致（F1–F7）+ 1 处 checklist 破损路径（F13）；未改 raw、未改 R13.5 原报告、未写 public、未起栈/未碰共享面。

### 为什么（关键判定）
- 核心结论全部成立：`A_main_kernel` 是 `A_main` 严格子区间（21/21）；preflight 63ms；post_idle 67ms（p95 1174）；frame 1ms；152 逐样本中位 151.6；p50 相加=164.0≠151.6；H4 CONFIRMED / H7 PASS / H8 对 152ms 证伪（限定）。
- 实质残留只有 1 处：`hypotheses.json` 的 `unattributed_ms.value=0.0`（与 MF6 冲突）→ 已改 `null` + 因果残差 `UNDECIDABLE`，旧文逐字保留。
- **F40 单案证据追溯缺口**：现有 PASS 1/1 证据（21:23:29）早于入口脚本加入 `build_summary`/`key_scan`（21:42:41，MF9），产物（21:43:24）在 F40 证据目录外 ⇒ 「single F40 case 覆盖全部步骤」未被现有证据支撑；不写成绿。
- 独立复核叶项 13 漏检（称无 `unattributed_ms.value`），中层直读纠正 → 归类器械漏检，不重跑凑绿。

### 未闭合项
- **R-1 F40 证据追溯缺口**（需一次经适配器复跑）；R-2 `redfirst.generated_at=null`；R-3 `final_ledger_b_new.json` 大小写重复键；R-4 preflight 子腿 / post_idle 机制 = **UNDECIDABLE**；R-5 顺序非随机/臂不平衡/无新 live 臂；R-6 已补锚点。
- **GN-004 = CAUTION-PASS（session `ses_e2aeb4cb2ffeIRqsVDcofUAYn4`）**；MF1–MF10 落地已核；**不宣称闭合**。

### 接续入口
- 下一轮首件事：经 `test_reports/_harness/test_entry_adapter.py` 复跑 R13.5a 单案（闭合 R-1）。
- 之后按 R14：A 先插桩 preflight 子腿、B 先插桩 mirror/SSE；不改 N++ 默认；不得把 `A_main_kernel` 当核总耗时。

### 追加（同日 R-1 收口轮）
- **R-1 已闭合**：入口脚本加 `R135A_OUT_DIR`（默认行为不变），经 F40 唯一入口复跑 → `f40/r13_5a_entry_rerun_r1/`（run `20261113T141311Z_26524`）**PASS 1/1**、`progress.txt` **7/7 步**（含 build_summary/key_scan）、产物全在 case 证据目录、entry `14:13:11Z` > script mtime `14:12:40Z`、key 扫描 82 文件 0 命中。
- 旧证据 `f40/r13_5a_entry/**` 保留；另保留 `_preflight_blocked`（whole=300 未带 overrun 审批被拒，未 spawn）与 `_draft_resbug`（首次复跑 res 重复初始化，steps 只剩 2 项；修正后重跑）。
- raw/canonical summary 备份对比 24/24 SHA256 一致（内容未改）；**F14**：canonical `summary.json` 的 `amk_driver_population_p50_ms` 由 null 同步为 6.7（MF10 落地，逐键仅此一字段）。
- **F15**：首轮 key 复扫与叶写文件并发、分母不完整；全量扫描发现 1 条自匹配假阳性（文档写出 env-assign 正则前缀），已改写，复扫 0。
- 仍不宣称闭合：R13.5a = CAUTION-PASS；R-2（generated_at=null）、R-3（大小写重复键）、R-4（机制 UNDECIDABLE）、R-5（顺序非随机）只登记。


---

## 2026-11-14 F02-R13.5b 彻底归因（诊断草稿区；append-only）

### 做到哪了
- 以全新独立中层读齐 R13.5/R13.5a + F34 四锚/note；冻结 R13.5b 契约；给 `EurekaAgentService.ts` 加 env 门控 `F02R9B` 插桩（preflight kind/gov/truth/busy、mirror event/probe、confirm poll/wake）；渲染层加 `f02Seq` commit 序号（默认 OFF）。
- 独立栈 live B-new n=21（5+5+5+6 片，F40 每案 PASS）；静态叶 `ses_e2a170febffexI9teeFIGhaoHU` 完成代码/F701/G5/G8/A0 扩展。
- 产出合并 HTML `r13_5b/R13_5_R13_5a_R13_5b_MERGED.html`（图内嵌）、`analysis/summary.json`、逐样本 CSV、红先证 10/10；GN-004 `ses_e29f76becffeNSJQ4SOorUYTkm` = CAUTION-PASS。

### 为什么（关键判定）
- **preflight 63ms = 配套**：truth 腿 → 桥 `/api/session/status` → prokaryon **全量** `/session/status`；clean p50 36ms（truth 31）。
- **post_idle 67ms/p95 1174ms = 配套**：桥已 idle，主进程等 `session.status idle` SSE；clean p50 39/p95 78；R13.5 尾部 3/4 ≈ 1200ms = `STOP_BUSY_MIRROR_MAX_AGE_MS` 兜底（idle 事件缺失）。
- **store→commit = 渲染**：label layout ~92–101ms；**D_DOM 慢簇 = 二次 commit/post-commit 更新**（A2 7/21→1/21；N++ 1-commit 是语义漂移）。
- **F701 31.5 vs 409.0 不可比**：不同事件语义/负载/n；不混算。
- 时间戳级未解释 0（max err 1.04ms）；因果残差列明 UNDECIDABLE。

### 未闭合项
- 编码事故恢复：`EurekaAgentService.ts` 基座 2026-11-09，缺 O2/O3 与 R9 stage；A_main 绝对值需分列。
- 片墙 377/387/390/446s > 300s（过程违规）。
- probe judge guard 面 21/21 UNDECIDABLE（`guard_face_not_established`）；kernel/ui/clock/identity 为真。
- D_DOM 二次 commit 精确触发、post_idle case20 433ms 尾、A0 prod commit 计数、G5/G8 = UNDECIDABLE。
- GN-004 为 CAUTION-PASS；不自批闭合。

### 接续入口
- 先按 n=21 口径统一 report/HTML（M1），披露 guard 面（M2），修正 tail 表（M3），重写本 append 段（M4），补 harness 栈记录（M5），补 preflight/label 红先证（M6），修 generated_at/child_kernel（M7），片墙 P0 人类裁定（M8）。
- 报告：`test_reports/f34/r13_5b/R13_5_R13_5a_R13_5b_MERGED.html`；逐样本：`analysis/per_sample_r135b.csv`。

---

## 2026-11-14 F02-R13.5c 直接拆段 + 统计敏感性（诊断草稿区；append-only）

### 做到哪了
- 新独立中层 + 波普尔之剑/G0；B_render/A_main 全段直接时间戳（n=21），不改原图。
- B_render 直接段 p50：frame→stream 2.9、stream→store_pre 0.8、store_pre→post 0.0、store_post→render_start 9.0、render_start→render_end 0.5、render_end→commit 121.1（label layout 100.8）、commit→DOM 36.0；端点残差 0.0ms。
- A_main 直接段 p50：decide→kind 11.5、preflight 36（kind4/gov3/truth31/busy30）、pre_dispatch 4.2、A_main_kernel 29.1（子区间）、post_idle 39；端点 max err 1.04ms。
- 统计敏感性：全量 21（SET-A）vs 剔除 #6/#11（SET-B）；B_render p50 190.6→178.3、p95 467.7→266.1；A_main 118.9→122.3；B_render/D_total 由拒绝正态转不拒绝，frame→stream/commit→paint 仍拒绝。
- 异常：#11 Grubbs B_render p=6.8e-4、D_total 1.0e-3、D_commit 1.6e-3；#6 非 Grubbs 极值，modified-z/IQR/Mahalanobis 标记；#6/#11 为 A_main 低 / B_render 高 的相反极值组合。
- 合并 HTML：`test_reports/f34/r13_5c/R13_5_R13_5a_R13_5b_R13_5c_MERGED.html`（新增 `#r135c-stats-exclusion`）。

### 未闭合项
- D_DOM 二次 commit 精确触发、O2 delta、G5 桥端点、commit→paint 254.9ms 主线程占用、post_idle 3/4 无 idle 事件原因 = UNDECIDABLE。
- G8 truth→synth 机制闭合但 `interrupted→completed` 语义 FAIL；guard native 面 21/21，但 D_proj 仍缺 terminal_record。
- 21 case 数据：段级时间戳可靠；因果完整性与绝对验收不可靠；O2 未重放、顺序非随机、历史片墙事故、guard 面受限。
- 整体未闭合；GN-004 closure PASS 仅限 direct decomposition/closure 范围。

### 接续入口
- 若继续：R13.5d 新 live 补 D_DOM commit 序号/trace、O2 重放、G5 桥 body、commit→paint longtask、post_idle per-case SSE；每片≤3 case、单案≤120s/片≤300s。
- 事故：`test_reports/f34/incidents/R13_5B_INCIDENTS.md`；统计：`r13_5c/stats_exclusion/**`。

---

## 2026-11-24 F34 人类闭合登记（诊断草稿区；append-only）

### 做到哪了
- 人类 2026-11-24 指令「F34 闭合」；本叶读 F34 四锚 + note（尾部 R13.5c，2026-11-14），确认长期未形成正式闭合登记；随后以 append-only 在四锚尾部 + note 追加闭合段。
- 状态统一写：`已闭合（program-level, human directive 2026-11-24）`；现存技术残余标为 accepted residual（未修复）；证据引用 F34 收口登记 + R13.5b/c 归因 + R18 最终报告（仅现状对齐）。

### 为什么（关键判定）
- 本问题是**闭合登记缺失**，不是代码缺陷：技术残余分散在多轮 note/ledger，未收敛成闭合状态。
- 因此按人类指令登记 **program-level 闭合**，而不是逐项补齐 O2/O3/G5/G8/D_DOM/commit→paint；后者多为 `UNDECIDABLE`/过程违规，且超出本叶写面。
- **不用 R18 结果冒充 F34 技术修复**：R18 是停止时延主线（`interrupt()` 异步 join），不证明卡死守卫残余已修。

### 未闭合项 / Accepted residual
- O2/O3 阶段日志缺失；G5 桥端点零观测；G8 synth replay 无入口/判据。
- D_DOM 触发 / commit→paint / post_idle 尾部 = UNDECIDABLE。
- 片墙过程违规（377/387/390/446s > 300s）；T1/T8 当前版本未重跑；typecheck 预存在错误；渲染层类型投影交 f27。
- `CP-f34-2` / `CP-f34-final` 不宣称闭合；本闭合为 program-level，不等价于 CP 级/全局，不宣称整体通过。

### 接续入口
- 本支线无后续强制接续（已按人类指令闭合）；若未来收紧：在同一版本重跑 T1/T8 并回填 CP-f34-2，逐项处置 O2/O3、G5/G8、D_DOM、commit→paint 残余。
- 档：`.trae/documents/20261124_模块0_F34_F701_F701a闭合.md`
- 注：F701 / F701-a 由 Homura 另行闭合，本叶只读引用、不写其锚点。

### 2026-12-03 增补 · 产品接线落地（append-only 指针）

- **状态**：F34 产品接线已落地（program-level）；核心 + 默认 300s 墙 + 15min 守卫窗受控验证 + 审批 503 修复 + 双通道 + 守卫重启。
- **新任务锚点**：`.trae/specs/f34-product-wiring/`；最终报告 = `test_reports/f34_product_wiring/FINAL_REPORT.md`。
- **边界/残余**：15min 为受控 provider（fake SSE；真实模型 1200s 拒跑属模型策略）；E1 语义卡死不判；治理事务 awaiting_human（人类已批准、Geass 已落盘）。
- **旧 accepted residual 原值保留**；本段不重开旧判据。
