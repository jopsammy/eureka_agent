# f34 · Subagent 无响应仲裁（Madoka 卡死守卫）· 定形面（spec.md）

> **V10.3 冻结覆盖（2026-10-23）**：旧 F4/CP-f34 中“父会话 kernel user 消息命中”与 V10.3 冲突，降级为历史缺陷证据；终止/卡死回执必须以 V10.3 的 **结构化 tool_result + 父会话零 user message** 为准（`user_messages_added=0`、`parent_interrupted=false`）。**H1=A（cancelled + human_terminated）/ H2=E（原子终止帧 = 单条 `TerminalRecord`，父级信号 = 终态投影，不走 `/prompt`）/ H4=A（仅 root 自身 continuation 例外）已裁。** f34 final 并入 W1-β 的 R2 + 串行 infra train；root auto 真实路径仍待真机窗口。**R0-M13 修订包已交付（G0-r2）；GN-004 阻断 P0/P1 修复批已落、待复审；R0-M13 已闭合（警示放行级）；R1~R5 未启动**。见 [W1-β 波次重排](file:///d:/eureka_agent/.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md)。

> **M13 覆盖（2026-10-23 已裁；G0-r2 修订批同步）**：终止语义 = 单条 **`TerminalRecord`**（`frameId / idempotencyKey / targetSessionId / parentSessionId / scope / affected / actor / state / cause / requestedAt / confirmedAt / evidence / note? / tags? / reasonCode?`），载体 = **`ClusterTerminateResult.record`**；M2（task error/tool_result）/ M3（后台 task-result continuation）/ M4（terminate IPC）/ M9/M10（事件/状态）均为**同一 record 的投影**；C2/C3 **不再分 frame/receipt 两套**；`parentProjection` 常量（`userMessagesAdded=0` 等）**下沉为测试断言，不作 schema 字段**；**UI 单步 terminate（一次携带 `note/tags/reasonCode`），不再第二步 `sendParentMessage`**；`subagent_state` **不加** `cause`，`subagent_signal` **不加** terminal。（本文旧称「原子终止帧」= 单条 `TerminalRecord` 的同义表述，不另有独立 frame/receipt 语义。）

> **H4=A（措辞修正）**：仅 root 自身 continuation 可以走 user message；**禁止 child→parent 的裸 user prompt；允许结构化 terminal projection / tool_result / frame**。M3 后台注入必须是 kernel 生成的 task-result continuation（`synthetic:true` + `taskResult:true` + `frameId`），不是 child→parent 裸 prompt。

> **立项依据**：人类 2026-10-18 指令（要点逐字）：「立一个新支线项，解决 eureka 未来可能出现同样的委派 subagent 卡死导致整个集群卡死的机制。我的构想是，给 madoka 一个当一个 subagent『没反应』超过 15 分钟，没有任何动作，输入、输出，要强制终止，并且返回上级 agent 一个信息，表达疑似卡死。然后除非是特批。然后给一个参数，默认不填写就是 15 分钟。如果特批，就是给参数，就允许突破 15min。注意，我的意思是，委派的 subagent『没反应』超过 15 分钟。不管是啥原因的没反应。问题在于，要澄清如果委派 subagent（不管是什么 subagent，治理族的还是常规的都一样）是一直在行动的，是不算的。是要判它『没反应』，『没行动』，而不是运行总时长。不管是桥卡死，还是运行了脚本结果阻塞性等脚本导致卡死，还是核卡死，都要遵循这个机制。」
> **触发案例（case 0）**：2026-10-19 02:43，f31 L1（`ses_eb60c3e2affetJR5m75iCl91sH`）在起 dev-33 实例时，一条 bash 工具调用无返回（前台 start_dev/launcher 命令 + 子进程 stdout 持有嫌疑），致该 subagent 冻结、主线程（阻塞式 task 等待）级联冻结；以人工取消解脱（Task cancelled）。当时**无 15min 级超时仲裁装置**存在——本支线即补此机制。
> **case 0 复盘（2026-10-19，f31 恢复批上报）**：①`start_dev.py` 为**前台长驻监督器**（持续流式打印 `ApiServer isRunning check`，永不退出）——普通命令调用只能在工具 300s 超时处被终止；②改用 `CREATE_NO_WINDOW` 启动但 `close_fds=False` + 父进程退出未完成全脱离 → 子进程树**继承 bash 工具 stdout/stderr 管道句柄** → 工具侧等不到 EOF → 调用悬挂 → 主线程级联冻结（实例本身已起成功）。**防卡三原则**（并入本支线的「机制须处理」清单与 f34 测试用例）：①启动类必须全脱离（`DETACHED_PROCESS|CREATE_NEW_PROCESS_GROUP|CREATE_NO_WINDOW` + `stdin=DEVNULL` + 全部 std 重定向到文件 + `close_fds=True`，launcher 自身秒退）；②轮询不得与启动同调用、不得长循环——单发 ≤60s、多次短调用；③永不在工具调用内同步等待 `start_dev.py` 类长驻进程。
> **触发案例（case 1）**：2026-10-19 05:56，同一 f31 L1 在**单一 step 并行发起 task×2（P1-A1 error / P1-B1 长跑 21min）+ bash×1** 后，父会话自 05:56:23 起无任何新 part（静止 ≈8 小时直至人工取消）；**两子会话均正常完成且产物落盘（06:12/06:17）**——即「子任务完成但父调用未恢复」形态，证明仲裁须以「**会话 last-activity**」为唯一判据（不只看子任务/进程状态）。详见 `.trae/documents/20261019_模块0_subagent卡死归因与防卡规范.md`（R1~R6 防卡规范 + f34 需求输入）。
> **触发案例（case C）**：2026-10-19 14:31，f24 L1（`ses_eb60c5603ffeoRjgNFUFR5qEKj`）发起**单条** task 调用（「P4 内核 config canonical 落地」）返回 **error**，子会话仅存活 8 秒（14:31:33–14:31:41）；父会话自 14:31:26 起无任何新 part（静止）。**「守了 R1（单 task、无并行）仍卡」**——确证核心缺陷 = 「**task 调用 error 后父会话不能恢复**」；串行纪律仅为缓解，机制修复依赖本支线「无活动仲裁」。
> **定位**：Madoka 抽象层内的「集群稳健性」机制（子会话生命周期治理），非单支线功能；产出为机制设计 + 实现 + 双通道测试。

## 一、目的

- eureka/Madoka 层提供 **subagent 无响应仲裁**：任一子会话（不限类型：`general` / `GN-004` / `Geass` / `Homura` 一视同仁）在**窗口期内无任何活动信号** ⇒ 判「疑似卡死」⇒ **强制终止** + **返回上级「疑似卡死」信息**；
- **判据 = 「无活动」，不是「运行总时长」**——持续有动作的 subagent 无论运行多久都不触发；
- **默认窗口 = 15 分钟**；经参数**显式特批**可突破（参数缺省 = 15min）。

## 二、不变量（基线）

| # | 不变量 |
|---|---|
| I1 | **活动信号**：子会话的任一增量（输入/输出/工具调用/事件流 part/心跳）即「有活动」；仲裁只对「窗口内零增量」生效 |
| I2 | **检测器独立于被监控对象**：被监控会话卡死、甚至桥/核卡死时，检测器仍须存活并可按降级路径行动 |
| I3 | **全覆盖**：一切 subagent 类型、一切卡死成因（桥卡死/阻塞脚本/核卡死/工具挂起）均适用 |
| I4 | **动作**：①强制终止该子会话 ②上级通知（结构化「疑似卡死」：会话 id / 沉默时长 / 最后活动摘要 / 终止结果） |
| I5 | **参数化**：默认 15min；**per-task 特批参数 `hangWindow`**（核 `task` 工具 schema 新增字段 / U0 合成器注入，**K-11 动核**；人类 2026-10-19 裁 ⑦=B）——不填 = 默认；**允许自填但须审计留痕**（N7）；`graceMs/confirmMs` 走 `subagent_limits`（s0601） |
| I6 | **不误伤**：有活动记录即豁免；终止动作限本树/本会话范围（禁跨实例误杀） |
| I7 | 双通道验证：通道 A（受控注入）+ 通道 B（真实场景复现，测试用短窗口） |

## 三、机制设计（以 `ledger/B0_design.md` v7 为准）

> ⚠️ **本节已由 v7 定稿取代**（下列为 v7 结论；立项期「草稿」原文已移入历史，如与 v7 冲突一律以 v7 为准）：
> ① **活动信号源 = 核 SSE 主 / 桥 SSE 备 / DB 兜底**（**非「桥 SSE 主源」**）；
> ② **检测器落点 = F34-E 混合（主进程/桥侧/独立看护）/ F34-D 独立看护进程**（带无窗 + deadline 纪律）；
> ③ **终止动作 = 只 `abort`，禁 `delete`**（核不可达 → **fail-closed**：undecidable、不做终止决策；进程级降级不在本设计范围，归 f36 可用性）；
> ④ **上级通知 = 机→机结构化取消原因**（`task` part `metadata.cancelReason`；**非 EC-6/EC-7 机→人**）；
> ⑤ **参数 = per-task 特批 `hangWindow`**（动核 K-11）；⑥ **判据 = busy 且非 awaiting_human 且整子树零活动**（`graceMs` 过渡窗）。详见 B0 v7 §一~§四/§七。

## 四、闭合判据（C-f34）

| # | 判据 | 独立证据 |
|---|---|---|
| C-f34-1 | 设计定稿（信号源/判据/参数/动作/降级全链）经 GN-004 审查 + 人类批准 | 设计档 + 审查记录（**已满足：GN-004 十三审警示放行 + 人类 2026-10-20 批准**） |
| C-f34-2 | 实现落地（含参数化与特批路径）；默认 15min 可查证 | 代码 + 配置 |
| C-f34-3 | 双通道：通道 A（静止注入 → 触发；活跃长任务 → 不触发）；通道 B（case 0 复刻：起实例卡住场景 → 短窗口内仲裁解脱 + 上级收报） | 测试证据 |
| C-f34-4 | case 0 场景复验：同类冻结不再无限级联（主线程可被解脱） | 复验证据 |
| C-f34-5 | 锚点登记（本条 + current-note + 双载体语义） | 锚点 diff |

## 五、写面与排期（草）

- 写面（待设计定稿）：U0 桥侧 / 主进程 / 看护脚本 + 对应测试面；涉共享面改动走协同。
- 排期：S5 W1+ 追加支线；与在飞线（f24/f30/f31/f33）协同资源窗口。

## 六、修订记录（append-only）

- v1（2026-10-19）：立项（人类指令 + case 0 登记）；目的/不变量/设计草稿/判据。
- v2（2026-10-19）：补 §七 嵌套委派级联 + §八 双支线拆分（E/D）；R-a~R-e。
- v3（2026-10-19）：§九 定向改核授权 + 联动 f36;人类决策 ⑦/④/⑤/⑧/⑨/⑭/⑯/⑰ 并入（见 §八/§九）。
- v4（2026-10-19）：I5 改 per-task 特批（人类 ⑦=B）+ I1 定向改核授权登记。
- v5（2026-10-19）：GN-004 四审阻断 → 单一权威 v5 重写（D4 mode/A-10 subgroup 等）。
- v6（2026-10-19）：人类决策 ⑦/④/⑤/⑧/⑨/⑭/⑯/⑰ 并入 + 五审处置（graceMs/awaiting 同源/fail-closed）。
- v7（2026-10-19）：四锚齐（补 topology/checklist）+ 全锚点集整合（八审 B-1~B-10 + 九审 R1~R3）。

---

## 七、嵌套委派级联（2026-10-19 人类指令增补；全文详见 `note.md` ⑦⑧⑨）

> 人类关注：**子委派 / 孙委派 / 多重嵌套委派是否仍存在「卡死 → 整个集群卡死」？问题是否已清晰定位记录进支线内？**

- **结论（是否存在）**：**不存在新的缺陷种类**——任一层卡死经「父阻塞等待」逐层传导至主线程（根）= 整个集群卡死，多级嵌套下**同样成立**；机制修复前该问题**仍存在**。
- **定位（是否清晰）**：**已清晰定位并记录**——缺陷在**引擎层**：工具调用（`task`/`bash`）挂起或返回 error 后**父会话不能恢复**；**case C（单 task、无并行、无 bash 混发仍卡）确证非并行/bash 专属**。落点 = 本支线（case 0/1/C + 本 §七）+ 归因档 `.trae/documents/20261019_模块0_subagent卡死归因与防卡规范.md`。
- **修复要件（增补不变量）**：
  - **R-a**：仲裁须覆盖**每一层会话**（根 / 中间父 / 叶一视同仁）——仅挂叶会漏判 case 1 形态（卡死点在父）。
  - **R-b**：**逐层解链**——某会话窗口期满 → ①终止 ②向**直接上级**发「疑似卡死」→ 上级若被阻塞则自身窗口亦触发 → 链式向上直至根可继续。
  - **R-c**：**有界性**——多级最坏恢复 ≈ **深度 × 窗口**（默认 15min/层）；须显式声明，并评估「向上跃迁通知」（子卡死越级直达根）以压缩多级恢复时长。
  - **R-d**：测试须含**多级嵌套**用例（叶静止 → 中间父静止 → 根解脱；短窗口）。
  - **R-e**：检测器对「中间父会话」的覆盖须**显式**声明（非仅由「所有会话」隐含）。
- **测试要件**：C-f34-3 双通道须含多级嵌套形态（R-d）。

---

## 八、双支线拆分与 B0 设计（2026-10-19 人类批准）

> 人类指令：「F34 要涵盖**本工程以及 eureka**，直接**支线下分出两条支线独立处理**」；并批准「**W1∥ 并行启动 F34 B0 设计**」。**B0 机制设计 = `ledger/B0_design.md`**（判据/窗口/全层/逐层解链/双支线落点/双通道/决策点①~⑰/闭合判据）。

- **F34-E（eureka 侧）**：eureka 运行时（cherry 主进程 + U0 桥 + 核）subagent 会话无活动仲裁 → 防「向下传染到 eureka」。现有基础 = `EurekaAgentService` turn watchdog（回合级 → 升级会话级）。
- **F34-D（本工程侧）**：本工程 dev 执行面（agent `task` 委派）无活动仲裁 → 防「影响工程推进」。**落点 = 外部看护进程**（被监视会话冻结时不能自救）。附带候选 = **核独立化**（dev-抢 C 类根因）。
- **共享** = 机制语义 + 测试配方；**独立** = 实现落点 + 双通道 + 闭合判据（C-f34-E-* / C-f34-D-*）。
- **子支线表示** = 决策点⑥ = **A（f34 父 spec + E/D 内部轨道）**（已定 2026-10-19）。
- **协同**：F34-E 触 cherry 主进程/U0 桥、F34-D 触本工程看护进程 → 实现期与 W1 剩余批错峰 + 协同通告（§4.15）。

**下一步**：本文（B0 设计）→ **GN-004 审查 + 人类批准（C-f34-1）** → 实现（E/D 分线）。

> **四锚齐备（2026-10-19）**：spec.md / topology.md / tasks.md / checklist.md 同在 `f34-subagent-hang-guard/`。

---

## 九、定向改核授权与联动（2026-10-19 人类裁决）

- **I1 定向改核授权（按支线一次性）**：**F34 = 人类 2026-10-19 裁决授权**——「定向改核。奠基期，这种问题是 eureka 的核心约束；作为支线核心命题去定向改好」。**以「委派 subagent 深度嵌套集群运行」为前提**；**该动核动核、该改桥改桥、该配合渲染层改渲染层**。改核范围自决 + 变更留痕；触 `public/schema`（如 `subagent_signal`/`subagent_limits`）仍走 **s0601 + Geass + 人类**（§4.5/§4.12）。**[V] 登记（裁决⑧）。**
- **联动支线 = `f27-agent-cluster-tree`**（集群可视化，已核实）：F34「疑似卡死/仲裁/终止」接入 f27 **树节点状态 + 处置入口**；协调走 §4.15。
- **父等待边界 = 不算**（树级活动豁免，人类 2026-10-19 确认）。
- **当前进度**：B0 设计 **GN-004 一~十三审**（十三审警示放行，无硬阻断） → **v7 定稿**（B0 `ledger/B0_design.md` v7 + 全锚点集整合 §十五；四锚齐 = spec/topology/tasks/checklist）→ **C-f34-1 = 人类 2026-10-20 批准（「批准，进入实现」）** → **B2 实现进行中：P1（K-3a/K-4/K-5/K-6/K-7/K-9/K-11）先行，P2（K-1/K-2/K-3b）随后**。
- **人类决策（2026-10-19）**：⑦**仅 per-task 特批**（动核 A-11）· ④逐层 · ⑤**另立 `f36` 基建支线**（核独立看护，加入 W1-β）· ⑧协同锚点+所有权谓词 · ⑨P1（notification+payload）· ⑭**根 = 提示 + 自动终止 + 自动起搏（严格判据，压低假阳）** · ⑯接受 Phase-1 级联 · ⑰接受误杀并声明 + 委派指引。

---

## 十、2026-11-01 范围口径（W1 同窗）

> **root-auto 不在 W1 同窗闭合范围内**（人类批#2 裁决 #5：fake 不代 → 当前不可判定，留 S5 残余）；W1 同窗只做 **T2 / T3** 真机。前置核查与可执行清单见 `.trae/documents/20261101_模块0_f34_W1Live前置核查.md` 与 `test_reports/f34/w1/LIVE_PREREQ.md`；本口径**不改变** §四 的 C-f34-1~5 判据，也不降低任何判据强度。


---

## 2026-11-03 口径补记（append-only）：驱动源归因与 T3-1 计量

- 终止归因按**驱动源**分支：human ⇒ `human/cancelled/human_terminated`；
  guard ⇒ `guard/failed/arbitrated`（`cancel-reason.ts:66-71` 闭集）。
- T3-1 正本计量 = 全树 `arbitration/terminated` 计数 `>= max(2, target_depth)`；
  目标会话过滤计数只作对照，不得作为正本。
- 本补记不改变 T3-5 的 N6/N7 待裁口径。

---

## 2026-11-03 口径更正（append-only）：T3-1 目标子树逐层 / T3-2 delivered 口径

> **人类裁决（严格口径，2026-11-03；f34 叶）**。本节**覆盖**上方「T3-1 = 全树计数」旧补记；旧文保留不回删。

- **T3-1（新正本）**：只统计**目标子树**（target 自身 + 其后代）内
  `arbitration/terminated`，按相对层 `depth(session) - depth(target)` **去重**；
  判据 `subtree_terminated_layers >= target_depth`（depth2 ⇒ 至少 2 层各有终止）。
  **同父兄弟 / 全树其它分支事件不得计入**（仅作 `excluded` 审计信息）。
  目标子树内出现无法定层的终止 ⇒ `evaluable=false`，不臆断。**不得改阈值/口径凑绿**。
- **T3-2（新正本）**：`parent_notification.delivered == true`（至少 1 条且全部 true）
  且 `parent_delta == 0` 且 `root_delta == 0` 且 `parent_message_calls == 0`；
  `skipped` 仅记录，不参与判定（旧「skipped>=1」口径作废）。
- **T3-4**：保持真实 record `guard/failed/arbitrated` + `mismatch=false`，**不得回退**。
- **T3-5**：按 N6/N7 既有口径，未改变。
- 判定实现 = `modules/模块0_核适配层/f34_t3_criteria.py`；证据 = `test_reports/f34/w1/fix_r4/**`；
  变更档 = `.trae/documents/20261103_模块0_f34T3计量口径修正.md`。

---

## 2026-11-03 口径收紧（append-only）：T3-1 逐层每层 ≥2 证据 / T3-2 禁 fallback

> **人类裁决（更严格，2026-11-03；f34 车道叶）**。本节**收紧**上一节；旧文保留不回删。

- **T3-1（严格正本）**：只统计**目标子树**（target + 后代）内的终止证据，按
  `layer = depth(session) - depth(target)` 分层；`required_layers = 0 .. target_depth-1`；
  **每层必须 ≥2 条独立证据**（不是「子树总数 ≥2」）。证据面 =
  `arbitration`（守卫账本）/ `kernel_terminal`（核真值）/ `projection`（主进程投影），
  按 `(session, face)` 去重。兄弟/旁支终止只进 `excluded_terminated_session_ids`。
  无法定层 ⇒ `evaluable=false`。**不得改阈值/口径凑绿。**
- **T3-2（严格正本）**：`delivered=true`（≥1 且全 true）+ `parent_delta=0` +
  `root_delta=0` + `parent_message_calls=0` + **`fallback_count=0`**
  （禁止 fallback 以裸父消息顶替）；`skipped` 仅记录。
- **T3-4**：`guard/failed/arbitrated` + `mismatch=false`，不得回退。
- **T3-5**：N6/N7 既有口径，未改变。
- 判定实现 = `f34_t3_criteria.py::judge_t3_1_layered` / `judge_t3_2`；
  证据包 = `test_reports/f34/w1/t3_strict_20261103/**`；
  变更档 = `.trae/documents/20261103_模块0_f34T3逐层证据与fallback门.md`。

---

## 2026-11-03 收口准备证据指针（append-only；不改判据）

> 本节只登记证据与三值现状，**不改变 C-f34-1~5 判据强度**；收口包 = `test_reports/f34/closeout_package.md`。

- **同一 live 样本**（`root → A → B(target,depth2) → C1,C2`，B/C1/C2 同时挂起）：
  - T3-1 strict = 已闭合：`t3_record_20261103/T3R/result.json.criteria.T3_1_layered_strict`
    （required `[0,1]`；layer0 evidence=3、layer1 evidence=6；`missing/under_min=[]`）。
  - T3-2 = 已闭合：`criteria.T3_2_parent_notification`（delivered 3/3、fallback=0、双 delta=0、calls=0）。
  - T3-4 = 已闭合：`terminalAttribution_records.json`（3/3 `guard/failed/arbitrated`、
    `mismatch=false`、四路同帧）。
- **T2** = 已闭合（附披露）：`w1_live/fix_r3_live/SUMMARY.md §4` + `T2/result.json`；
  原生 `T4/T5=false` 已披露，结论经 guard-aware 重算。
- **T3-5** = 当前不可判定（N6/N7/N13 待裁；artifact 无 `terminal_events`）。
- **T1/T8** = 当前不可判定（作为 W1 同窗项）；历史技术面 = 2026-10-21/22 旧代码证据，未在 `fix_r1~r4` 后重跑。
- **C-f34-3 / C-f34-4** = 未达成（根策略真实样本缺失 + case 0 复刻无证据）；**支线总闭合不可宣称**。
- **C-f34-5** = 已闭合（本批四锚 append；见 `checklist.md §十九` / `note.md` 新段 / `topology.md §十一` / 本节）。
- 复审回执 = `test_reports/f34/gn004_closeout_result.md`；闸门包 = `test_reports/f34/closeout_gate_package.md`。



---

## 2026-11-04 f34「做干净」叶结果（append-only；**不改判据强度**）

> 叶：S5 f34 做干净叶。人类特批：单次实测可 >2min，但每脚本内置 ≤10min deadline/硬 watchdog。
> 环境：共享核 4096(owner 30864) / 桥 8770(owner 25880) 只读 attach 未重启；人类 Cherry 23333(owner 3620) 未触；offset 26，结束精确 PID 清理（`cleanup.json verdict=PASS`）。
> 写面：`test_reports/f34/w1/clean_20261103/**` + `test_reports/f34/mechanism_table.md` + 四锚/S5 tasks/current-note append；未改产品代码/cherry/public/.eureka/git。

### 结果（三值）

| 项 | 三值 | 证据 |
|---|---|---|
| **C-f34-4（case 0 复验）** | **已闭合** | `CASE0FG2/case0fg2_unlock.json`：真实前台 task + bash sleep 120 → 守卫 12259ms 终止并确认 idle → 子 record `guard/failed/arbitrated` → 父 task part settle → 根恢复；父/根 user delta=0、无裸 prompt。`CASE0/` 另证 stdout-hold 形态（子进程继承 stdout，bash 不返回）+ M3 synthetic task-result（`taskResult=true`、frameId 同值）解除父级。 |
| **T3-5（后代终态 / terminal_events）** | **已闭合（guard 驱动 subtree 样本）** | `T3/t3_5_terminal_events_strict.json`：目标子树 3 会话各有独立 record，`missing=[]`、`kernel_support_complete=true`。**node-scope 变体**仍按 N6/N7/N13 待裁，不冒充。 |
| **C-f34-3（双通道全绿）** | **未达成** | 通道 A 全绿（pytest 90 / vitest 22+68 / typecheck 仅既有基线）；通道 B T3/case0/**根策略门**均有真实样本；但 **root-auto 严格级终止+起搏真实样本仍当前不可判定**（需根 provider 挂起且无 in-flight part；fake 不代）。 |
| 根策略真实门样本 | **已取得** | `ROOTGATE/root_gate.json`：busy=true、`root_strict_pending`、reason 含 `in-flight part`、根未被终止。 |
| root-auto | **当前不可判定（fake 不代）** | 同上；本批只到严格门，不宣称终止+起搏。 |

### 披露（不隐去）

- T3 原生 `T4_frame_match.evaluable=false`（`result.record` 顶层缺失；record 在 `mainActionResult.record` / `terminalAttribution.record`，frameId 与 terminal 同值 = N30 键位）；`T5_dom_terminated=false`（目标 B DOM 窗口内仍 running，两后代 failed/terminated）。
- `CASE0FG` 第一次前台尝试因 600s stdout-hold 命令被**子代理依 AGENTS §4.16 拒绝执行**，无挂起样本 → **当前不可判定（非产品红）**；随后用 120s 受控命令取得 `CASE0FG2`。

### 证据指针

`test_reports/f34/w1/clean_20261103/SUMMARY.md`、`three_valued_clean.json`、`red_first_clean.json`、`T3/`、`CASE0/`、`CASE0FG2/`、`ROOTGATE/`；机制表 `test_reports/f34/mechanism_table.md`。


---

## 2026-11-04 root-auto 红队强制样本（append-only）

> 人类 2026-11-04：不接受 root-auto 残余，改用红队攻击性样本强制模拟打断。

- **样本**：真实核 4096 / 真实桥 8770 / `f34_eureka_guard`；唯一受控替换 = provider 上游（`127.0.0.1:1234` 对攻击回合永不响应；`CONTINUATION_TEXT` 回合返回合法 SSE）。临时可用性注入（项目配置 `lmstudio` + dummy integration credential）已精确还原（SHA256 前后一致）。
- **结果**：`root_strict_met=true`（treeSilence 10152ms ≥ 3×3000ms）、`in_flight` 27 次采样全空、`terminatedBy=f34d_hang_guard`、`cancelReason.source=arbiter`、`root_repacing_result.delivered=true`、根恢复文本 `F34-RT-RECOVERED`、`bare_prompt_count=0`、parent user delta=0。四值 = **PASS（受控 provider 边界）**。
- **边界**：未起 Cherry dev；`--no-main-action` → kernel-direct 终止，**无 main-action TerminalRecord**；不外推为 Cherry 端到端主行动全绿。
- **三值**：root-auto 子项 **已清（PASS）**；`C-f34-3` **未闭合**（剩余：Cherry main-action / TerminalRecord + T1/T8 当前版本）；`CP-f34-2` / `CP-f34-final` **未闭合**。
- 证据：`test_reports/f34/w1/redteam_20261104/**`；变更档：`.trae/documents/20261104_模块0_f34root-auto红队强制样本.md`。

---

## 2026-11-04 C-f34-3 Cherry 主行动 / TerminalRecord 样本（append-only）

> 人类 2026-11-04 指令：真实 Cherry dev + F34E main-action + 受控 provider 挂起，制造 root-auto 严格级终止并产出 `terminalAttribution.record` 四路同帧；若真实 Cherry 路径无法稳定构造，必须给可复算失败归因，不得写绿。

- **样本 A（eureka root）**：真实 Cherry dev-40（vite 5213 / cdp 9373 / api 23373）+ 真实 main-action server + 受控 provider 上游；guard `root strict` 达成（treeSilence 10070ms ≥ 3×3000ms、无 tool in-flight、busy 有观测），起搏 `delivered=true` + 根恢复 `F34-CM-RECOVERED`。**主行动终止被 §5.5 拒绝 403**（actor=target，root 无祖先），guard 降级 kernel-direct（`terminatedBy=f34d_hang_guard`）；**无 TerminalRecord / 无 terminal 投影**（`EurekaAgentService.ts:5782-5784`：无 Cherry parent 不生成 record）。⇒ 「eureka root-auto + main-action TerminalRecord」= **结构阻断**（两个独立产品约束：§5.5 祖先门 + R-M13-21 无 parent 不产 record）；C-f34-3 **仍未闭合**。
- **样本 B（guard 作用域根 = Cherry task child，有 parent）**：同一真实 dev/main-action/受控 provider 下，child 以 model 挂起（**无 tool in-flight**）满足 root strict；主行动 200，`terminalAttribution.record = guard/failed/arbitrated`、`mismatch=false`、`terminatedBy=cherry_main_action`、`terminationPath=main_action`；**四路同帧** = `record.frameId` / `result.terminal.frameId` / `cancelReason.terminal.frameId` / 核 DB 父 task part `metadata.cancelReason.terminal.frameId`（`trm_d0a95a5f-b4bf-4b22-b655-3c0d2bffdf4e`）；起搏 delivered + `F34-CM-RECOVERED`；零裸 prompt、guard 窗口父/根 user delta=0。
- **边界（不得外推）**：样本 B 的「根」= `--root-session-id` 过滤后的 guard 作用域根（Cherry 子会话），**不是 eureka 根**；因此样本 B 证明「main-action TerminalRecord 机制可用」，**不证明**「eureka root-auto + main-action TerminalRecord」。eureka 根路径由样本 A 判为结构阻断。
- **资源**：另一支线 dev-34（f28）在同机运行；二次复跑时系统 avail 跌破 6144 → guard `resource_guard_stop`（**BLOCKED(resource)，非产品红**），原样留在 `resource_blocked_1800/`；canonical 采用首跑（avail ≥6144）。
- 证据：`test_reports/f34/w1/cherry_mainaction_20261104/canonical/**`；变更档：`.trae/documents/20261104_模块0_f34Cherry主行动TerminalRecord样本.md`。


---

## 十二、2026-11-04 根会话语义特殊处理（append-only）

> 人类授权：根会话是一等会话；parentSessionId=null 是合法根，不是缺失。技术选择自主（无设计理念分叉）。

- **设计选择**：新增 RootTerminalRecord（scope=root / parentSessionId=null / actor=guard / state=failed / cause=arbitrated），作为 M13 TerminalRecord 的**同构兄弟**；M13 子代理记录逐字不变。
- **自指特殊处理**：§5.5 严格祖先门对 human 自控 root **保持 FORBIDDEN**；仅 driver=guard + actor=target + registered + parent=null 的专用门开放（assertGuardRootArbitration）。集群 IPC 不接受 driver，无法触达。
- **四路同帧（root 重定义）**：① result.terminal.frameId ② cancelReason.terminal.frameId ③ 根会话自身 kernel session-level terminal；④ 父 task part = **N/A（定义性，不伪造）**。精确口径见 §十二.1。
- **契约**：提案包 test_reports/f34/w1/root_semantics_20261104/contract_package/root_terminal_record.schema.json（MINOR 1.2.0），**待 Geass s0601 落位 public/**。
- **证据**：test_reports/f34/w1/root_semantics_20261104/live/SUMMARY.md（dev-41 live PASS，三路同帧 trm_0d031c04-f735-4104-992c-24610bdf90b1）。
- **三值**：root main-action TerminalRecord 技术面 PASS；C-f34-3 / CP-f34-2 / CP-f34-final 未闭合（GN-004 警示放行后已回修 P1/P2；待人类终签）。

### 十二.1 三路同帧精确定义（P1-3，2026-11-04 回修）

- root「三路同帧」= **1 个 frameId + ②③ 两份 guard 投影**，**不是三个独立本源**。
- ① `result.terminal.frameId` = `RootTerminalRecord.frameId`（唯一记录本源，guard `_guard_terminal_projection`）。
- ② `cancelReason.terminal.frameId` = guard 仲裁事件 `cancelReason.terminal`，对**同一记录**的投影。
- ③ `kernelSessionTerminal.terminal.frameId` = guard **再次调用** `/session/:id/terminate` 取得核 session-level 回应后，附着的**同一记录**投影；核端点原生只返回 `cancelReason`（`reason=hung` / `source=arbiter`，端点硬编码），**无 native terminal / 无 frameId**，故 `nativeTerminalPresent=false`、`terminalOrigin=guard_projection_attached`。
- ④ 父会话 task part = **N/A**（root 无父、strict 无 in-flight part；未伪造）。
- as-record 只有 ①；②③ 均为 guard 投影；③ 的 native 部分是核 `cancelReason`（作为 kernel anchor），不是 frame。

### 十二.2 P2 登记（2026-11-04 回修，均不在本批修改）

1. **同不变量双实现**：`assertGuardRootArbitration`（EurekaAgentService.ts:3690）/ `isGuardRootArbitration`（EurekaAgentService.ts:5846）同条件双写；建议后续收敛。
2. **`scope` 语义分离**：结果信封 `scope=subtree`（请求遍历面）vs `record.scope=root`（记录身份面）；不同维度，非冲突。
3. **F34E token 信任边界**：`driver=guard` 只能经 F34EMainActionServer `/terminate` body 设置，服务端强制 Bearer token（timingSafeEqual）+ loopback；生产须保护 token/sidecar 文件权限。
4. **`cause` enum 超集**：契约允许 `arbitrated|hung|timeout`，根路径只产出 `arbitrated`；`hung`/`timeout` 为保留位。
5. **human root FORBIDDEN 仅单测**：live dev-41 只覆盖 guard 路径；human root 拒绝目前只有单测证据。

---

## 十三、2026-11-04 C-f34-3 收口（授权口径，append-only）

> 人类显式批准契约签发并授权推进 C-f34-3 收口；Geass 已落位 RootTerminalRecord 1.2.0；GN-004 = 警示放行（无 SOFT_BLOCK）；P1/P2 已回修。本段只登记收口与实际三值，不改判据强度。

### 十三.1 契约落位后复验

- 落位文件四份 SHA256 实算与 Geass LANDING 一致；`contract_package` vs 落位件除 `$comment` 外结构深比对相等。
- 复验脚本 `test_reports/f34/w1/root_semantics_20261104/reverify_20261104/reverify_landed_contract.py`：**38/38 PASS**（`contract_reverify.json`）。
- 覆盖：oneOf 唯一命中（root/child）、record=root/child/omitted 合法与 `{}` 拒绝、M13 七定义 + errorCodes/namespace/invokeHandlers 未变、非法载荷 8/8 拒绝、红先证（变异 schema 后判据判红）。

### 十三.2 三值

| 项 | 三值 | 说明 |
|---|---|---|
| **C-f34-3** | **已闭合（授权口径）** | 人类授权 + GN-004 警示放行 + P1/P2 回修；通道 A 全绿 + 通道 B 真实样本（root main-action RootTerminalRecord / root-auto 红队 / Cherry child main-action TerminalRecord）。T1/T8 本批未重跑（授权接受，残余登记）。 |
| **CP-f34-2** | **未闭合（条件未闭合）** | 其判据含 T1/T8 真机通过；T1/T8 未在本批重跑，不能宣称双通道全绿。C-f34-3 授权闭合不外溢。 |
| **CP-f34-final** | **未闭合** | W1-β 联合收口未启动。 |

### 十三.3 残余（随授权闭合显式登记）

- **R1 typecheck 预存在错误**：node 1（`EurekaAgentService.R9BusContract.test.ts(140,26) TS18046`）/ web 2（`R2C1DetailSafe.r2c1.test.tsx(17,10/28) TS2305`），均早于本批、非本批写面；人类已授权接受不在本批修复。
- **R2 T1/T8 未在本批重跑**：当前版本结论仍为「当前不可判定」；C-f34-3 闭合依赖授权口径，不冒充重跑。
- **R3 渲染层类型投影**：`useClusterTreeActions.ts` 的 `record` 仍窄于 1.2.0 契约；**本叶不直写**（不在 f34 写面），精确适配请求交 f27 所有者（见 `ledger/closure_f34_20261104.md §四`）。
- **R4 前批 P2 登记项**继续有效（双实现 / `scope` 语义 / token 边界 / `cause` 超集 / human root 仅单测）。
- **R5 f27 不消费 root 记录**；人类 root 树终止仍 FORBIDDEN。

### 十三.4 治理账本差异

- `governance_query("f34-root-terminal-record-1.2.0-20261104")` 仍 `awaiting_human`；`submission_events.jsonl` 仅 `accepted` + `question_asked`，缺 `human_approved`。
- 实际推进 = 人类 chat 显式批准 + Geass 已落位；**执行领先账本**。本叶不伪造账本事件，差异与核对事项登记于 `ledger/closure_f34_20261104.md §五`，交治理面核对。

- 收口登记 = [ledger/closure_f34_20261104.md](file:///d:/eureka_agent/.trae/specs/f34-subagent-hang-guard/ledger/closure_f34_20261104.md)。

---

## 十四、2026-11-09 F02-DEEP3 终止链路优化（append-only；不改判据强度）

> 四锚已读；不写 public/current-note/DECISION_SHEET；未重启共享核/桥；23333 未触。**不宣称 f34 完全闭合。**

- **背景**：DEEP2 已钉死 `D_abort` 主导项 `A_pre`（≈72%）= 停止前 `kernelTreeDescendants()` 对整张核会话表分页（4655 会话/25 页）。
- **O1（已实现）**：`EurekaAgentService.ts` 的 `kernelTreeDescendants` 改 `/session/:id/children` 子树 BFS；保留全表回退（fail-safe）。微基准 30×2：1 后代 770.4→55.7 ms（13.83×）、8 后代 834.3→176.2 ms（4.73×）；集合等价；65 真实目标 p50 32.5ms。cherry typecheck:node RC0。
- **O8（已实现）**：模块12 预终止非终态 overlay（`preTerminationOverlay.ts` + `NodeActionPanel` + `ClusterTreeNode`）；显式非终态、不写 terminalFacts、真实终态优先、幂等、TTL 15 s。模块12 tsc RC0；store 6/6。
- **O9（已实现 landable part）**：`ClusterTreeTrigger` 面板 open 态 sessionStorage 持久化；cherry typecheck:web RC0。
- **三值**：O1/O8/O9 代码 **已实现**；O1 微基准 **已取得**；O1 live post-O1 D_abort（建模 869–925 ms）、O8/O9 live = **UNDECIDABLE（本批未跑）**；2/11 reload running = **已定位未修**；f34 完全闭合 **未宣称**。
- **纠正**：DEEP1「terminalFacts 不跨 reload 持久化」废弃；reload 长尾为恢复/重锚，非投影链。
- 证据：`ledger/F02_DEEP_DIVE_3.md`；`test_reports/f34/w3i/f02deep3/**`；`test_reports/f34/f02_report/F02_TERMINATION_REPORT.html`；变更档 `.trae/documents/20261109_模块0_F02终止链路优化O1O8O9.md`。


---

## 十五、2026-11-09 F02-EXTREME5 第五轮（O2/O3/O5；append-only；不改判据强度）

> 四锚已读；不写 public/current-note/DECISION_SHEET；本轮由 env_up 启动此前未监听的共享核/桥（非重启）；23333 未触。不宣称 f34 完全闭合。

- **O2 真正后置（已实现+live）**：`terminateClusterNode` abort 先发；`kernelTreeDescendants` 与 abort 并发；activity/affected 在 abort 后 best-effort；preBusy/descendantPairs/registry 停止前快照；no-op 加 abortK 空守卫。typecheck 0；f27ClusterActions 43/43。
- **O3 B+C（已实现+live，严格守 F6）**：`SessionCascadeScope.kernelConfirmedCancelled`=abortK.affectedSessionIds；命中后代跳重复 interrupt，但仍确证 idle 才发子终态帧；未确证回退原 interrupt+poll。84/84；live 命中 32 次 confirmed-idle。
- **O5（源码已改；live UNDECIDABLE）**：`processor.ts` cleanup `settleDeadline = aborted ? "1 millis" : "250 millis"`；typecheck 0 + processor-effect 16/16；核运行预编译 opencode.exe（2026-11-06），未重建/替换共享二进制 ⇒ 未取 live。250ms 剖析：abort 路径流已断 ⇒ done 永不 settle ⇒ 必烧满；parent ≈ 2×250。
- **live 对比（Round4→Round5，p50，n=8）**：D_total_click single 636→475（−25.3%）、parent 1120→892（−20.4%）、deep 932→727（−22.0%）、chain 674→556（−17.5%）；D_abort 342→299 / 726→593 / 404→326 / 346→291；reload n=1 UNDECIDABLE。
- **三值**：O2/O3 已闭合（代码+live）；O5 源码已改、live UNDECIDABLE；f34 完全闭合未宣称。
- 证据：`ledger/F02_DEEP_DIVE_5.md`、`ledger/F02_ROUND5_BRIEF.md`、`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND5.html`、`test_reports/f34/w3i/f02deep5/**`；变更档 `.trae/documents/20261109_模块0_F02终止链第五轮O2O3O5.md`。

---

## 十六、2026-11-09 F02-ROUND6 O5 永久切除（append-only）

> 四锚已读；不写 public/current-note/DECISION_SHEET；本轮**已按授权窗口重启共享核**（4096），桥 8770 未重启；23333 未触。**不宣称 f34 完全闭合。**

- **代码（WP1）**：`opencode/packages/opencode/src/session/processor.ts` `cleanup()` —— abort 路径**完全跳过** 250ms settle（`if (!aborted) { …250ms… }`），非 abort 保留 250ms。仅 abort 路径零等待，终态语义不变（残留项仍标 `Tool execution aborted` + `interrupted:true`）。目标单测 **20/20**（原 16 + 新增 4）；typecheck **EXIT 0**；红先证：旧行为 279/337/261ms → AssertionError，新行为 11/9/11ms → pass。
- **二进制（WP2）**：pre `BA4F04FD…39A6`（176501248B，`0.0.0-dev-202611061357`）→ post `49E415C402A51FFC10564B67F0E7ACDC8A1A81BDC0792D37C7F1E012148D015C`（176499712B，`0.0.0-dev-202611090044`）；`bun run script/build.ts --single` exit 0 / 39.9s / smoke passed；回滚备份 `test_reports/f34/w3i/f02deep6/build/opencode.round5.bak.exe`（SHA 与 pre 逐字一致）。
- **核重启（WP2）**：旧 guard 25960 / kernel 2360 → 新 guard 26256 / **kernel 30504**；lease `ready` / `actualPort=4096` / `canonicalPort=4096` / `configHash` 存在；`/api/health → 200`；`Process(30504).exe()` SHA = 新 build SHA；桥 8770 PID 25644 **未重启**且 `kernelChannel=up`；Cherry 23333 PID 6776 **未触**。
- **live（WP3，post-O5，p50 ms）**：D_abort single **36.2** / tool-in-flight 31.4 / chain 37.0 / parent 69.2 / deep 55.2 / multi-session 34.7 / long-tail 79.4（R5 291–593 → −83%~−88%）。D_total_click：single **535.1** / tool-in-flight 508.6 / chain 569.9 / parent **614.0**（−31.2%）/ deep **546.7**（−24.9%）/ multi-session 615.3 / long-tail 635.1。D_proj 504.6–628.4ms。158 valid，每类 n≥20，**七类全 OBSERVABLE（非 PASS）**。
- **判读**：O5 收益明确且解析正确；但**瓶颈搬家**——用户可见延迟主导项已从 D_abort 搬到 D_proj。`D_total_kernel` 上升（single +181.5%）是口径效应（`= D_proj + D_record`，`D_record ≈ −D_abort`），**不是回退**。**＜300ms 点击→UI 未达**；**＜1s p50 七类达成**（p95 尾部 parent/deep/long-tail 仍 >1s）。single/chain 的 D_proj 轻微上升可能含负载方差（F40 记录 avail 6100–12684MB，4 次 `BLOCKED(resource_avail_low)`），**不作因果结论**。
- **三值**：O5 代码 / 单测 / 红先证 = **已闭合**；binary / 核重启 / live = **已闭合**；七类统计 = **已闭合（OBSERVABLE，非 PASS）**；＜300ms = **未达**；D_proj 投影链路 = **未动**（下一杠杆）；provider/SSE/负载/deep>3 = **UNDECIDABLE**；f34 完全闭合 = **未宣称**。
- 证据：`ledger/F02_DEEP_DIVE_6.md`、`ledger/F02_ROUND6_BRIEF.md`、`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND6.html`（5 图内嵌）、`test_reports/f34/w3i/f02deep6/**`；变更档 `.trae/documents/20261109_模块0_F02终止链第六轮O5永久切除.md`。

<!-- F02-ROUND7-ADDENDUM-20261109 -->


---

## 十七、2026-11-09 F02-ROUND7 D_proj 全链拆解（append-only；不改判据强度）

> 四锚已读；不写 public/current-note/DECISION_SHEET；**未重启共享核/桥**、23333 未触；本轮为**只读审计 + 报告**，无产品代码改动。**不宣称 f34 完全闭合、不宣称 ＜300ms。**

- **人类裁决**：R6 符合意图但目标未达；continue 逼近物理极限（纯 D_proj 投影优化）。
- **方法**：复用 R6 `timeline.json` + R6 主进程 stdout（帧 `atMs`/stop/cascade），逐样本对齐，拆出 `A_main = t_frame_emit − t_record` 与 `B_render = t_ui − t_frame_emit`。
- **结果（n=124，p50/p95 ms）**：`D_proj` **555.4 / 693.0**；`A_main` **137.0 / 194.5**；`B_render` **411.4 / 536.3**（占 ~74%）。
- **分 tier（p50 A_main / B_render）**：single 132.5/389.5、tool-in-flight 121.0/384.4、chain 141.5/416.4、parent 166.0/450.5、deep 109.0/417.0、multi-session 137.0/465.1、long-tail 190.0/465.9。
- **判读**：瓶颈二次搬家——从「主进程停止链」搬到「渲染层投影末端」；single 小树 B_render 仍≈390ms ⇒ 近常数开销，非树规模。
- **证伪**：record 推送晚（级联收尾后 DOM 仍迟 370–508ms）；swapHold hold（已移除）；树规模；主进程停止仍慢（A_main 仅 137ms）。
- **未决**：`B_render` 内部 IPC 投递 vs React commit 比例（需 R7 live 插桩，协议见 DEEP7 §七）。
- **下界估**：核 abort 36 + 确认 10–50 + 渲染 25–50 ≈ 90–150ms ⇒ ＜300ms 物理可行。
- **三值**：宏观拆解 / 瓶颈重定位 = 已闭合（只读复算）；B_render 内部 = 未定；＜300ms = 未达；产品优化 = 未实现（proposal）；f34 完全闭合 = 未宣称。
- **证据**：`ledger/F02_DEEP_DIVE_7.md`、`ledger/F02_ROUND7_BRIEF.md`、`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND7.html`、`test_reports/f34/w3i/f02deep7/**`；变更档 `.trae/documents/20261109_模块0_F02第七轮Dproj拆解与渲染段定位.md`。


<!-- F02-ROUND8-ADDENDUM-20261109 -->

---

## 十八、2026-11-09 F02-ROUND8 D_proj 全链决战（append-only；不改判据强度）

> 四锚+note 已读；不写 public/current-note/DECISION_SHEET；**共享核 4096 / 桥 8770 本批 DOWN，按本轮指令未启动/未重启**；人类 Cherry 23333 未触。**不宣称 f34 完全闭合、不宣称 ＜300ms。**

- **方法**：显式 `G0-zero-mask-meta-discipline-ritual`（lelouch）+ `popper-sword`→coding 域；建 D_proj 全链矩阵（record→A_main→IPC/SSE→renderer→Store/selector→React commit→DOM，9 节点 + 敏感点排序）；R7 反向取证（对照段 A_main +29.0ms；H1–H6）；离线复算 R6 n=124 / R7 n=157（identity max_err 0.0ms）。
- **R8 实现**：P1-b `flushSync` 改为环境门控、**默认 OFF**（`EUREKA_TERMINAL_FLUSH_SYNC=on` 或 `globalThis.__eureka_terminal_flush_sync=true` 才 opt-in）；新增 `terminalFlushSync.ts`（纯函数）+ `subagentTerminal.ts` re-export + `AgentSessionMessages.tsx` 门控 + gate 测试。**F40 gate PASS（2.6s，exit 0）；红先证反事实 FAIL（AssertionError）= 判据非恒真；typecheck:web RC0（0 TS 错误）**。未改 public/契约/current-note。
- **三值**：D_proj 全链矩阵 = 已闭合（代码审计）；R7 反向对照段 / H2 结构证伪 = 已闭合；P1-b 默认关（代码级）= 已闭合；**R8 live（≥150）= BLOCKED（共享面 DOWN，未重启）**；B_render 内部（IPC/commit/paint）/ H6 流式积欠 / R8 净收益 = **UNDECIDABLE**；＜300ms = **未达**（R7 最近可测 single 597.4，缺口 +297.4）；f34 完全闭合 = **未宣称**。
- **证据**：`ledger/F02_DEEP_DIVE_8.md`、`ledger/F02_ROUND8_BRIEF.md`、`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND8.html`（7 图；图1 三线同图）、`test_reports/f34/w3i/f02deep8/**`；变更档 `.trae/documents/20261109_模块0_F02第八轮Dproj渲染段攻坚.md`。


<!-- F02-ROUND9-ADDENDUM-20261109 -->
---

## 十九、2026-11-09 F02-ROUND9 双链插桩与极限优化（append-only；不改判据强度）

> 四锚+note 已读；不写 public/current-note/DECISION_SHEET；**共享核 4096 / 桥 8770 只读 attach 未重启**；人类 Cherry 23333 未启未触。**不宣称 f34 完全闭合、不宣称 ＜300ms、不宣称 R9 七类 PASS。**

- **方法**：显式 `G0-zero-mask-meta-discipline-ritual`（lelouch）+ `popper-sword`→coding 域；单组 lead 主线程内联；新增只读插桩（renderer 6 点 + 主进程 6 阶段）；`useClusterTerminalFacts` 的 flushSync 降为门控（默认 OFF）。
- **内部分账（diag3 完整 + diag1 佐证；定性）**：diag3 B_render = 帧→renderer 729.8ms（60%）+ store→commit 426.9ms（35%）+ commit→DOM 53.8ms（4%）+ stream→store ≈1ms（diag1 佐证 700.9/203.6/62.9）；A_main（diag3 412ms）stop 确证 403ms，镜像 busy 在 +189/+244 仍 true、+402 idle。
- **env confound**：测量期主机 `ZenlessZoneZero` ≈333% CPU / 6.7GB、electron ≈192% CPU；R9 绝对毫秒**不可与 R6/R7/R8 比较**。
- **三值**：双链插桩 = 已闭合；B_render 内部分账 = 已闭合（n=2，定性）；R9 七类 ≥150 = **BLOCKED(host CPU)**；配对 A/B = **UNDECIDABLE**；＜300ms = **未达**（最近可比 R8 +185ms）；f34 完全闭合 = **未宣称**。
- **证据**：`ledger/F02_DEEP_DIVE_9.md`、`ledger/F02_ROUND9_BRIEF.md`、`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND9.html`（8 图；图1 六线）、`test_reports/f34/w3i/f02deep9/**`；变更档 `.trae/documents/20261109_模块0_F02第九轮A-B全链插桩与极限优化.md`。


---

## 二十、2026-11-09 F02-ROUND9 完成轮（append-only；不改判据强度）

> 四锚+note 已读；不写 public/current-note/DECISION_SHEET。**共享核 4096 / 桥 8770 只读 attach 未重启**；人类 Cherry 23333 未启未触。**不宣称 f34 完全闭合、不宣称 <300ms、不宣称七类全部达成**。

- **H6 上刀**：terminal 帧从普通 chunk 流队列剥离，走独立内部 IPC 通道（main→renderer）；能力握手 + 页面 reload 自动失效 + 幂等去重 + 有序 + 失败回退；F6 真实终态优先语义不变（不合成、不抢先）。
- **H6 A/B（n=9+9，交错）**：D_total 均值 ON 798.3 vs OFF 800.1（−1.8ms）；帧→renderer 均值 ON 465.3 vs OFF 430.7（ON 更慢、方差更大）⇒ **无统计显著净收益，默认 OFF**（opt-in）。
- **A/B**：P1-b flushSync ON 更慢（+37.2ms total）；facts flushSync ON 更慢（s2c +24.5ms / total +57.2ms）⇒ **facts 默认翻 OFF**；P1-a/P2 无运行时开关，继承 R7/UNDECIDABLE。
- **七类矩阵**：总有效 **161**；single 31 / tool 21 / chain 20 / parent 21 / deep 22 / long-tail 22；**multi-session = BLOCKED**（4 次 0 有效；第二 root 稳定 UI 绑定未建立），不伪造。
- **R9 single（production defaults, n=31）**：D_total p50 753.4ms、A_main 167.0、B_render 579.9、帧→renderer 397.6、store→commit 152.2；距 300ms **+453.4ms**。R6/R7/R8 = 535.1 / 597.4 / 485.0；环境不同，绝对毫秒不作回退证据。
- **证据**：`ledger/F02_DEEP_DIVE_9.md`、`ledger/F02_ROUND9_BRIEF.md`、`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND9.html`（9 图）、`test_reports/f34/w3i/f02deep9/**`；变更档 `.trae/documents/20261109_模块0_F02第九轮A-B全链插桩与极限优化.md`（第六章）。


---

## 二十一、2026-11-10 F02-ROUND10 renderer 主线程减负（append-only；不改判据强度）

> 四锚+note 已读；不写 `public/`、`current-note.md`、`DECISION_SHEET`；共享核 4096 / 桥 8770 只读 attach 未重启；23333 未触。**不宣称 f34 完全闭合、不宣称 ＜300ms。**

- **方法**：显式 `G0-zero-mask-meta-discipline-ritual`（lelouch）+ `popper-sword`→coding 域；4 叶并行实现（P1 共享 facts store / P2 跳过终态重探 / P3 结构-状态分段 / P4 mirror 事件唤醒）；同实例/同剧本/交错配对 A/B；最终默认七类矩阵。
- **P1（共享 facts store）**：实现（模块级单监听/单订阅/稳定快照 + `useSyncExternalStore`）；A/B n=21/21：D_total **+121.4ms**（t=5.02，wins 0/7），store→commit −17.2 但 commit→DOM +158.9（外部 store 双订阅破坏 React 批处理）⇒ **ROLLBACK，默认 OFF**。
- **P2（跳过终态重探）**：实现（纯函数 + 根恒探测 + 新 run 证据门）；14 对 A/B：D_total **−10.6ms**（t=−0.80，wins 7/7）⇒ **ROLLBACK（不显著）**。
- **P3（结构/状态分段）**：实现（node/point 全字段值相等复用 + 布局签名缓存）；7 对 A/B：D_total **−0.2ms**（t≈0）⇒ **ROLLBACK，默认 OFF**。
- **P4（mirror 事件唤醒）**：实现（`ChildSessionCoordinator.waitForChange` + mirror waiter + 内部 IPC 运行时 A/B）；A/B n=21/20：D_total **−64.7ms**（t=−2.26，wins 6/1）、B_render −50.1、A_main −25.3、**帧→renderer p50 420.6→3.9ms（t=−7.34）** ⇒ **KEEP，默认 ON**。
- **七类矩阵（最终默认）**：**7/7 ≥20，总 153**——single 21 / tool-in-flight 21 / chain 21 / parent 24 / deep 24 / multi-session 20 / long-tail 22。multi-session 本轮 **可观测（20）**（干净实例下第二 root 稳定绑定成立），不再 BLOCKED。
- **R10 single**：D_total p50 **363.4ms**、p95 757.1、std 160.9；A_main 119.0、B_render 231.4、帧→renderer 4.8、store→commit 170.4；距 300ms **+63.4ms**。**双峰**：~15 个 324–418ms、5 个 690–765ms（帧撞 renderer 忙碌窗口）。
- **三值**：四项实现 = 已闭合（代码+单测+typecheck）；P4 净收益 = 显著（KEEP）；P1/P2/P3 净收益 = 无显著收益（ROLLBACK）；七类矩阵 = 已闭合（7/7 ≥20）；＜300ms = 未达；Worker 卸载 = NOT_DONE；f34 完全闭合 = 未宣称。
- **证据**：`ledger/F02_DEEP_DIVE_10.md`、`ledger/F02_ROUND10_BRIEF.md`、`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND10.html`（9 图）、`test_reports/f34/w3i/f02deep10/**`；变更档 `.trae/documents/20261110_模块0_F02第十轮renderer主线程减负与配对AB.md`。

---

## 二十二、2026-11-24 人类闭合（append-only；不改判据强度）

> 人类 2026-11-24 指令：F34 闭合。本段只登记状态与证据指针；不改 §四 C-f34-1~5 判据强度，不伪填已修。

- **支线状态**：`已闭合（program-level, human directive 2026-11-24）`。
- **判据现状（不改口径）**：C-f34-1 已满足（设计定稿 + GN-004 警示放行 + 人类 2026-10-20 批准）；C-f34-3 已闭合（2026-11-04 授权口径）；C-f34-4 已闭合（2026-11-04 case0 复验）；C-f34-5 已闭合（四锚 append）。**C-f34-2** 实现已落地，但含 T1/T8 当前版本未重跑 → 作为 accepted residual，不宣称整体通过。
- **Accepted residual**：O2/O3 阶段日志缺失；G5 桥端点零观测；G8 synth replay 无入口/判据；D_DOM 触发 UNDECIDABLE；commit→paint 254.9ms UNDECIDABLE；post_idle 3/4 无 idle UNDECIDABLE；片墙过程违规；T1/T8 未重跑；typecheck 预存在错误；渲染层类型投影交 f27。
- **未回填**：`CP-f34-2` / `CP-f34-final` 不宣称闭合；program-level 闭合不等价于 CP 级/全局。
- **档**：`.trae/documents/20261124_模块0_F34_F701_F701a闭合.md`。

---

## 二十三、2026-12-03 产品接线落地（append-only；跨任务指针）

> 人类 2026-12-02 指令「全面接线、端到端落地、全面测试」；2026-12-03 完成。本节只登记状态与指针，不重开旧判据。

- **状态**：F34 产品接线已落地（program-level）；核心 + 默认 300s 墙 + 15min 守卫窗受控验证 + 审批 503 修复 + 双通道 + 守卫重启。
- **新任务锚点**：`.trae/specs/f34-product-wiring/`；最终报告 = `test_reports/f34_product_wiring/FINAL_REPORT.md`。
- **关键增量**：A3 宿主/ensure-only/`--watch`；B1 prokaryon 适配（inventory/V2 terminate/SSE ready）；C1 JobObject 树杀；D1 exemption 契约 2.2.0 + grant ledger；E1 语义卡死不判；核 `/session/status` 权威 busy；核安全阀 900→1200（守卫 900 为主）。
- **边界/残余**：15min 守卫窗为受控 provider 验证（fake SSE；真实模型 1200s 拒跑属模型策略）；E1 语义卡死不判；治理事务 `f34-time-wall-exemption-20261202` awaiting_human（人类已批准、Geass 已落盘）。
- **旧 accepted residual 原值保留**，本段不重开旧判据。
