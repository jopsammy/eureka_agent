# 核潜力审计 · 第 4 波：U1–U8 覆盖补齐（ADDENDUM）

> **性质**：只读静态分析补卡。**不跑 live、不启进程、不改产品**（`modules/**`、`public/**`、`cherry-studio-v1.9/**` 零改动）。
> **不替代** `final/REPORT.md`；本文件是给报告 v1.1 的**增量输入**，合并由上层单独做（`REPORT_DELTA.md` 提供建议段落）。
> **基线**：`final/gaps.json`（18 条：G01–G19，无 G18）、`final/REPORT.md` §1.4 覆盖矩阵、`.trae/documents/20261118_模块0_核潜力审计总报告与裁决.md`（D1–D5）。
> **方法**：中层冻结组级契约（`_contract.md`）→ 2 叶只读静态定位（U1/U7/U4 · U6/U2/U8）→ 中层独立复核关键判据 → 收口。
> **人类裁决对齐**：D4「先静态补覆盖」；D1 工具轮无产品硬上限；D2 G01/G03 归 R15 后新支线；D3 bash 放开为受治理 shell。

---

## 1. 补卡总表（12 张：新增 10 / 并入 1 / 部分并入 1）

> 判定类型枚举：能力缺失 · 配置未启用 · 投影策略 · 器械假象 · 契约错配 · 设计选择 · UNDECIDABLE。
> **本波无新增 P0**：P0 仍是既有 G01/G02/G03。P1 = 2 张（W4-06/W4-07），其余 P2。

| ID | U | 一句话机制 | 判定类型 | 优先级 | 代码定位（首行） | 影响量 | 并入 | 可信度 |
|---|---|---|---|---|---|---|---|---|
| **W4-01** | U1 | 活跃回合期 1s 直连核轮询首屏 200 行登记子会话 | 投影策略 | P2 | `EurekaAgentService.ts:9430` | 1 req/s/进程；200 行/拍；载荷字节 UNKNOWN | — | 已证实 |
| **W4-02** | U1 | 回合内 90s 零事件看门狗反查 `/message` 全投影并重臂 20 窗 | 设计选择 | P2 | `EurekaAgentService.ts:115` | 90s/窗；10s 超时；3 次退避；20 窗≈30min | — | 已证实 |
| **W4-03** | U1 | 渲染哨兵 5s 轮询全表 busy、15s 静默收敛（失败关闭） | 投影策略 | P2 | `turnConvergenceSentinel.ts:71-79` | 1 req/5s/活跃回合；全表 busy | **G13** | 已证实 |
| **W4-04** | U7 | 1200ms 是 mirror **有效期**（seed 龄），非等待窗 | 设计选择 | P2 | `EurekaAgentService.ts:4260` | 最坏陈旧上界≈1820ms（1200+120+500，相加非串行） | — | 已证实 |
| **W4-05** | U7 | 桥 500ms 微缓存单键（不含 sid/fresh）；`fresh=1` 仅停止链消费 | 设计选择 | P2 | `u0_capacity_params.py:149` | TTL 500ms；fresh 生产消费方 1 处 | — | 已证实 |
| **W4-06** | U4/U5 | canonical 终态无生产消费者（`ingestKernelEvent` 0 调用）；判据只读 `status` ⇒ 只落 settling；状态机不读 runId | **能力缺失** | **P1** | `subagentState.ts:294-311` | 生产调用点 0；canonical 形状 4 字段 | — | 已证实 |
| **W4-07** | U4 | mirror 直连核且静默回落 4096，与同进程 manager 的 fail-closed 互斥 | **契约错配** | **P1** | `EurekaAgentService.ts:9600` | 回落值 1 个；直连点 ≥5 处；桥能力全绕 | — | 已证实 |
| **W4-08** | U4 | 子会话身份靠 title 正则互认；能力账本只覆盖 fork/branch/compact | 设计选择 | P2 | `u0_task_subagent_synthesizer.py:56` | 正则 1 条；账本覆盖 3 类 | — | 已证实 |
| **W4-09** | U6 | AEP 128 槽满后等 5s→409（不排队）；扩容可跳、缩容 −1 片/5s | 设计选择 | P2 | `aep/pool.py:713-745` | 8×16=128（**含子会话**）；5s 等待；缩 ≤1 片/5s | **N5（部分）** | 已证实 |
| **W4-10** | U6 | 并发 0/0 = 不设硬上限；但 `task` 同步阻塞父 worker ≤600s ⇒ 每父并行度 1 | 设计选择 | P2 | `builtin_tools.py:244-249` | 0/0 不设限；600s；深度 2；每父=1 | — | 已证实 |
| **W4-11** | U2 | 集群树 BFS 单次 ≤256 节点/2s；逐节点查 `parent_session_id` 索引 | 投影策略 | P2 | `useChildSessions.ts:39,42` | 256 节点、2000ms、调用数=已展开节点+1 | — | 已证实 |
| **W4-12** | U8 | 桥单全局 loop + handler `future.result()` + 长等待占线程池，与请求处理同进程 | **UNDECIDABLE** | P2 | `u0_http_bridge.py:259-288` | `UNKNOWN(no_profile)` | — | UNDECIDABLE |

### 1.1 逐卡要点（`potential_block` 是准入判据：为什么新核潜力释放不出来）

- **W4-01**：核有 `session.created`，却被 1s/200 行轮询替代；每秒一次首屏序列化证明不了事件通路可达，事件驱动 O(1) 释放不出来。触发=`subscribeTurn` 登记活动 turn（`:1773`）；自停=无活跃 turn 下一拍（`:9449-9452`）。修复面：tick 改订阅/`since` 增量（`:9449-9464`）、`listKernelSessionsHotFromKernel` 加 cursor（`:9787-9794`）。**r15**：部分（同文件 E2/E3/E11 串行面，行段不在 Q-1 令牌内）。**depends_on**：W4-07、G01。
- **W4-02**：核 terminal 已落账，UI 仍要等 90s 再整条重放 `/message` 才能收口；事件可达性恢复后这条兜底就是纯延迟与重复读。误触发面=只要有任何 chunk 就重置窗口；真触发先读证据、busy 则重臂 ⇒ 不产假终态。修复面：证据源换 `/state` 或 canonical `runId+terminal` 帧（`:1862-1901`），保留失败关闭语义。**r15**：部分。**depends_on**：G01。
- **W4-03**：哨兵轮询成本与 G13 同根（同端点 `/session/status`、同全表 busy、同 N 线性）；同一份核真相被主进程与渲染层各轮一遍。收敛语义经核对为**有意的失败关闭**（多前置 + fire 前复核 + 只结算为中断），不构成独立缺陷 ⇒ **整卡并入 G13**（其"假终态"残留实际归 W4-06）。**r15**：否。
- **W4-04**：三层是**择一降级**而非串联等待（mirror 命中=0 HTTP；未命中落 120ms；再未命中打桥 500ms）；但作为**陈旧上界**可相加≈1820ms。fresh 只 bypass 120/500，mirror busy 侧由 R15 E11 有界复核兜底。修复面：语义澄清与 E2/E3/E11 同批，**不单独改值**。**r15**：是（常量邻域在 Q-1 令牌内）。**depends_on**：W4-05。
- **W4-05**：核已能近实时给出状态、桥也留了 fresh 通道，但生产只有停止确认一个消费者（`getKernelBusySessionIds`/`getKernelBusySessionIdsCoalesced`/`readKernelBusyFreshBounded`/`probeKernelBusyNearRealTime`），其余 43 处命中全在测试；渲染哨兵与 mirror 重播种均不带。漏用后果=停止确认读 ≤500ms 旧 busy（叠加 120ms）⇒ 停止按钮空转（R15 E5R：13 拍零 `?fresh=1`、ageMs 24→951、空转≈1s）。**r15**：是（E3/E6/E10 同文件）。
- **W4-06**：核给了 run 级 exactly-once 终态，渲染状态机**无生产订阅者**且判据只读 `status` ⇒ 该能力在 UI 层等于不存在。证据链：`mapKernelEvent` 只被 `subagentState.ts:685` 调用，而 `ingestKernelEvent` 全仓 5 处命中 = 1 定义 + 4 测试，生产 0 调用；`session.status` 只认 busy/running/idle，`state`/`runId`/`terminal` 不读；canonical `{state:terminal,status:idle}` ⇒ `settling`，之后只能再等 legacy `session.idle` 或 Madoka status。**与 G01 不同根**：G01 是事件没到；本卡是到了也没人读、读了也不认（R15 E14 旁证：canonical 已送达、`historicalSuppressed=0`，但 `branch=fast` 0/21）。修复面：`:294-311` 增 `state==='terminal'` 分支 + runId 门；补生产接线点（当前无 caller）。**r15**：部分（消费侧不在写面，canonical 形状由 E6/E10 定义）。**depends_on**：G01。
- **W4-07**：同进程两套端点策略：manager 严格 fail-closed「prokaryon 不得回落 4096」（`OpenCodeKernelManager.ts:231-234,384-397`，注释 `:220`「4096 不在路径上」），mirror 却 `?? 'http://127.0.0.1:4096'`（`:9600`）。只要回落不消除，「4096 不在路径上」就不成立；旧核在线时会把旧核会话登记进委派树（污染 K2C=0），并绕掉桥的令牌/合流/投影/计数器。**r15**：部分。**depends_on**：无。
- **W4-08**：消费方按 title 文本认身份，逼生产者保持旧格式；核本可用更稳的 `parentID`/结构化标记，却被一条正则钉在原地（新核注释自证：「缺它则零合成」，`builtin_tools.py:690-692`）。可测代价：title 被 `label[:120]` 截断并强加固定后缀（`:693-694`）。但新核只是 **additive 追加**后缀（`<description>` 原样保留），未放弃更优语义 ⇒ 按纪律判**设计选择**、登记为技术债，**不升级契约错配**。附带：账本 `REPLAYABLE={fork,branch,compact}`，spawn/task 不入账 ⇒ 重放无幂等去重依据（发生率 UNKNOWN）。**r15**：部分。**depends_on**：无（账本项建议与 f28 契约同批）。
- **W4-09**：消费侧唯一准入就是这 128 个槽：满槽只等 5s 就 409（不排队、不背压），缩容每次仅 −1 片且 5s 冷却 ⇒ 容量无法按需求快速回收/扩张。**三点口径修正**：① 计数对象=**非终态会话（含子会话）**，N5 的「root 会话」表述不准；② 满槽是**先有界等 5s 再 409**，非 fail-fast；③ 题面「−1/tick」不准确，实际 **−1 片/次动作、受 5000ms cooldown**。容量上界本身仍判非缺陷 ⇒ **部分并入 N5**。**r15**：部分（aep/** E12；router.py E7/E9）。
- **W4-10**：核与桥的并发门都已放开（0/0 = 不设硬上限，已在 `public/config_template/subagent_limits.schema.json` v2.0.0 冻结），但 `task` 工具在父 worker 线程内同步轮询 child 至终态（≤600s）⇒ **同一父的委派并发被结构性钉成 1**，并行只发生在不同父之间。⇒「并发参数放开」不等于「父 turn 并行度提升」。深度 2 与 600s 已被 G17 覆盖（`depends_on: G17`）；本卡聚焦并发语义与调用点串行。**中层复核追加子项（见 §3.2）**：public 契约 `maxDepth` 默认 **0（不设硬上限）**，核 `DEFAULT_TASK_MAX_DEPTH` 默认 **2**，二者不一致。**r15**：部分（`builtin_tools.py` 属 E7 的 session/**）。
- **W4-11**：核/主进程已有 `session.created`、parent 关系与列表变更事件，但渲染层只把事件当「重拉」边沿（payload 不含行数据），数据仍按节点逐个枚举 ⇒ 深树要 N+1 次往返；事件化增量能力没被消费。**超界是显式截断**（`omitted` + `truncatedReason ∈ {limit,time_budget}` + `nextParents` 可续采），**不是静默丢**；单节点失败 fail-soft 并计 `queryTimeouts`。与 G10 非同根（此处是 cherry SQLite 按 parent 索引，非核 `list_sessions` 全量物化）。**r15**：否。
- **W4-12**：若进程内串行/排队成立，桥的多 worker 与异步 IO 并发会在高峰被单一 loop 与有界线程池重新压成串行——**这是待测假设，不是已证结论**。机制判断=`可能`：唯一全局 loop + handler `future.result()`；`to_thread(...,300s)` 占默认 executor；合流 follower `Event.wait(≤300s)` 阻塞 handler 线程。反证：临界区普遍短、锁内无 IO、治理队列 `put_nowait` 丢弃而非阻塞、SSE 写已离 loop ⇒ 排队**不由锁竞争直接产生**。测量设计见 §4。**r15**：部分（只做只读测量设计，不含改动）。

---

## 2. U1–U8 补齐后的覆盖矩阵

> 状态口径：**已补齐** = 有可定位 file:line + 分级 + 排期（静态证据充分）；**部分** = 仍有未定位面；**已设计测量** = 无 profile，但有埋点/判据/墙。本波全部为静态，**不含 live 验证**。

| 维 | 补前（报告 §1.4） | 补后 | 证据卡 | 残留（仍不可判定/未测） |
|---|---|---|---|---|
| **U1 轮询替代事件** | 部分 | **已补齐** | W4-01 / W4-02 / W4-03→G13 | 热扫单拍载荷字节 UNKNOWN；90s 看门狗误触发率无 live |
| **U2 全量枚举** | 较好 | **已补齐** | W4-11 | 深树续采次数/总往返成本 UNKNOWN |
| **U3 串行多跳** | 部分 | **部分（本波未动）** | （G18 残差；W4-10 交叉） | 子会话全链无 live；桥建会话 46ms 残差仍 UNDECIDABLE |
| **U4 兼容双发/双路径** | 部分 | **已补齐**（三项缺席全部补上） | W4-06 / W4-07 / W4-08 | W4-06 生产接线点位置未定；动态 dispatch 未 100% 排除 |
| **U5 能力未消费** | 部分 | **已补齐** | W4-06（runId 状态机不读） | runId 在核侧的其他消费者未系统清点 |
| **U6 策略参数** | 部分 | **已补齐** | W4-09→N5 / W4-10 | 128 槽真实吞吐 UNKNOWN；实际并行量级 UNKNOWN |
| **U7 缓存/一致性** | 弱 | **已补齐**（语义已定：三层择一，非叠加） | W4-04 / W4-05 | 最坏陈旧 1820ms 的量级未 live 复核 |
| **U8 进程内竞争** | 未测 | **已设计测量（UNDECIDABLE）** | W4-12 | 需 profile 执行；埋点在 R15 写面 ⇒ 须受控分支/外部旁路 |

**矩阵变化**：从「1 较好 / 5 部分 / 1 弱 / 1 未测」→「**6 已补齐 / 1 部分（U3）/ 1 已设计测量（U8）**」。

> ⚠️ **计数口径更正**：报告 §1.4 正文写「3 维较好 / 4 维部分 / 1 维未测」，但其表内实际是「U2 较好、U1/U3/U4/U5/U6 部分、U7 弱、U8 未测」= 1/5/1/1。v1.1 应改正正文计数行（表为准）。

---

## 3. 中层独立复核（不采信叶自述，逐条回读源码）

### 3.1 复核通过（与叶卡一致）

| 复核项 | 方法 | 结论 |
|---|---|---|
| W4-06「生产 0 消费者」 | 全仓 grep `ingestKernelEvent` / `mapKernelEvent` | 5 处 = 1 定义 + 4 测试；`mapKernelEvent` 仅被 `subagentState.ts:685` 调用 ⇒ **成立** |
| W4-06「判据只读 status」 | 读 `subagentState.ts:294-311` | `session.status` 只认 busy/running/idle，`state`/`runId` 不读 ⇒ **成立** |
| W4-07「同进程两套口径」 | 读 `:9600` / `:9596-9599` / `OpenCodeKernelManager.ts:231-234,384-397` | 注释互相否定 ⇒ **成立** |
| W4-01「1s / 200 行 / 直连核」 | 读 `:9430`、`:9449-9464`、`:9608-9611`、`:9787-9794` | 全部命中 ⇒ **成立** |
| W4-04「有效期非等待窗」 | 读 `:4256-4263`、`:4558-4562` | 注释即「最大有效期…回退 coalesced 并重播种」⇒ **成立** |
| W4-05「fresh 仅停止链」 | grep `fresh` 全文件 + 读 `u0_capacity_params.py:149` | 生产仅停止链；其余为英文词/测试 ⇒ **成立** |
| W4-09「5s 等待 + 缩 −1/5s」 | 读 `pool.py:713-745`、`autoscaler.py:336-371` | `place_wait_ms=5000`；scale_down `n−1`；cooldown 5000 ⇒ **成立** |
| W4-10「0 = 不设限」 | 读 `u0_subagent_batch.py:164,188-201` + public 契约 | 0 短路校验 ⇒ **成立** |
| W4-11「256/2s/显式截断」 | 读 `useChildSessions.ts:39,42,175-240` | 节点上限 + 总预算 + `truncated/nextParents` ⇒ **成立** |

### 3.2 中层更正（叶卡表述有偏差，收口以本节为准）

1. **W4-07 的回落条件**：`??` **只对 `null/undefined` 生效，空串不会回落 4096**。准确表述：① 环境变量**未设置** ⇒ 静默用 `http://127.0.0.1:4096`；② 显式空串 ⇒ base 为空，请求变成相对 URL ⇒ 解析/连接失败（仍无 fail-closed，只是现象不同）。**两者都缺 fail-closed 诊断**，但「注空也打 4096」不准确。
2. **W4-10 追加子项（契约错配）**：`public/config_template/subagent_limits.schema.json` 的 `maxDepth` 默认 **0 = 不设硬上限**，核 `builtin_tools.py:247` 的 `DEFAULT_TASK_MAX_DEPTH` 默认 **2**；两者不一致，且未见核读取该 public 契约的接线 ⇒ 契约与实现漂移（与 G17 同族，建议并入 G17 的修复面一并核）。
3. **W4-06 的 runId 表述**：题面「runId 不被读」过宽。准确：**runId 被 f39 集群树/终止事实链读**（`terminalFacts.ts`、`clusterTerminalFactsStore.ts`、`useClusterTerminalFacts.ts`、`ClusterTreeTrigger.tsx`），但**被 subagent 状态机不读**（`ingestKernelEvent` 形参只有 `{type,status}`）。
4. **W4-08 的题面路径**：`opencode/packages/opencode/src/tool/builtin_tools.py:690-694` **不存在**；旧核参考为 `opencode/packages/opencode/src/tool/task.ts:206`，新核为 `modules/模块i_EurekaProkaryon/session/builtin_tools.py:690-704`。
5. **W4-09 的三处口径修正**：见 §1.1 W4-09（计数含子会话、先等 5s、缩 −1 片/5s）。
6. **W4-03 整卡并入 G13 的边界**：其「假终态」残留不在 G13，实际归 W4-06（canonical 不被消费）；G13 只承接轮询成本。避免两处重复修复。

---

## 4. U8 测量设计（只设计，未执行）

- **埋点**：① `eureka-bridge-loop` 内 100ms `call_soon` 心跳测 loop lag；② `_run_async`（`u0_http_bridge.py:281-288`）提交→完成耗时 + 待处理任务数；③ `asyncio.to_thread(...,300s)`（`:6285`）提交/开始/结束（排队 = 开始−提交）；④ `_SingleFlight.run`（`:7792-7859`）leader/joined/cache/fresh_bypass + follower 等待时长；⑤ 治理队列 `qsize()` 与 `_governance_event_dropped` 增量（`:626-645`）；⑥ 准入槽等待时长。
- **预注册判据（四值）**：`PASS` = 并发下 `loop_lag_p95 ≤ 50ms` ∧ `executor_wait_p95 ≤ 50ms` ∧ `admission_wait_p95 ≤ 100ms` ∧ `governance_dropped 增量 = 0`；`FAIL` = 任一 p95 超阈 **且器械自检通过**（埋点命中 > 0、并发窗口请求数=预期）；`BLOCKED` = 前置/实例/资源门不满足；`UNDECIDABLE` = 埋点命中 0 或计时源不同源（**不得报红/绿**）。
- **墙**：单案 ≤120s（预热 20s + 稳态 60s + 收尾）；单步 ≤30s；stall 30s 无新样本 ⇒ `STALL`；整轮 ≤5min；本进程 RSS >1GB 或系统 avail <6144MB 立即停手；`finally` 按**自身 PID 树**精确清理（禁按名/端口模糊杀）。
- **红先证**：同一判据两跑——RED = 在 loop 内注入 100ms 同步睡眠（期望 FAIL）+ GREEN = 移除注入（期望 PASS）；同时成立才认判据非恒真。
- **写面约束**：埋点即改 `u0_http_bridge.py`（R15 W1-E1/E6/E10 写面）⇒ 必须走受控分支或外部旁路（只读 `/healthz` 计数器 + 本地采样），本卡不执行。

---

## 5. 子代理调度台账

| 阶段标签 | [P]组 | subagent_type | description | actual_agent_id | 第二落点 | 组级包 / owner | 状态 |
|---|---|---|---|---|---|---|---|
| W4-叶1 | P1（与叶2并行派发） | general | W4 leaf1 UI主进程覆盖补卡 | `ses_e10c51d96ffeLG3bVdjxmkJUNa` | `wave4_coverage/_leaf1/cards.json` + `notes.md` | 组级契约 `_contract.md`（中层持有） | 已完成 |
| W4-叶2 | P1（与叶1并行派发） | general | W4 leaf2 容量采集U8补卡 | `ses_e10be4168ffe0z7KG2SzpbWomM` | `wave4_coverage/_leaf2/cards.json` + `notes.md` | 组级契约 `_contract.md`（中层持有） | 已完成 |

- 两叶均逐字携带召回块 `G0-zero-mask-meta-discipline-ritual`（lelouch）；两叶均未再向下委派。
- 中层不自行宣称整体闭合：本 ADDENDUM 的验收与合并归上层；`final/REPORT.*` 未改动。
- 失败回退点：若上层认为 W4-03 不应整卡并入 G13，可退回 `_leaf1/notes.md` §W4-03 重新拆卡（依据已留）。

---

## 6. 局限（必须随 v1.1 一起读）

1. **全部为静态证据**：无 live、无 profile；`impact_magnitude` 中凡写 `UNKNOWN` 者不得被当作 0。
2. **W4-05 的「空转≈1s」来自 R15 E5R live 注释转述**，本轮未复测；机制与消费方已查实，量级可作参考不可作闭合证据。
3. **W4-12 是假设**：机制判断=`可能`，不是「已发生」；未按 v46 时间墙执行任何测量（仅设计）。
4. **W4-06 的「0 调用」是静态判定**：动态反射/字符串派发未 100% 排除；但 `mapKernelEvent` 仅一个调用点，风险很低。
5. **与 R15 写面**：除 W4-11（渲染层）外，多数卡或多或少的落地都要与 R15 串行；§1.1 已逐卡标 `r15`。本波未触碰 R15 写面。
