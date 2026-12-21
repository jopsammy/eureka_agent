# 系统性反思：为什么「测试全绿」而产品离可落地巨大？

> **角色**：语义中层（系统性反思 lead）。元纪律 `G0-zero-mask-meta-discipline-ritual`（别名 Zero/lelouch）已显式逐节点召回。
> **性质**：**只诊断、不改产品代码**。本轮产出 = 本文件 + 四个子叶 findings（`_reflect/`）。
> **判定值口径**：`已确证` / `不确定`（不把假设当结论；不压扁）。
> **一手 live 证据**：消费既有真实 dev run `test_reports/f702/f/residual-live-20261127T153326Z/`（dev-68，11-27）+ `test_reports/instances/dev-68/**`（dev 日志、`agents.db`、`truth_eureka.db`）+ `instances/dev-17/**`（桥三段 boot 日志 / stderr traceback）。**本轮未新起 dev**——理由见 §附一。
> **子叶台账**：见 §E。

---

## 〇、一句话主诊断（先给结论）

> **测试体系缺的不是「更多用例」，而是「整机会话状态完整性」这一层**——没有「真核 + 真桥 + 真渲染 + 真 DB 同跑、走完整用户旅程（新建会话→发消息→看历史→触发裁决→桥存活→重启恢复）」的 **L4-G 黄金路径 e2e**；没有把「一 session 一历史 / 一 session 一裁决中心 / 桥存活（默认路径）/ 重启 mapping 不丢 / 一 session 一登记」钉成**可自动红绿（red-first）的会话不变量套件**；也没有「**默认路径（无回退 env）必须绿**」的制度硬门。于是元素级补绿可以在流程层断掉时仍全绿——**因为断点恰好落在用例之间的接缝、序列、持久化与默认路径上，而这正是元素级测试的结构性盲区**。

三个症状不是三个孤立 bug，而是**同一种缺失在三个断面的暴露**：历史（持久化/代际）、裁决（跨会话键/主路径）、桥（默认路径/治理账本耦联）。它们都不在「单个元素的输入域」里。

---

## A. 三症状各自根因（逐条证据）

### A-1「GUI 历史不加载」—— stale `agent_session_id` 指向死核会话 → 404 → `fetch-error` banner

**根因（已确证）**：Cherry `agents.db` 的 `sessions.agent_session_id` **跨重启持久存活**，但它指向的核会话在当前内核 `rm_session` 里**已不存在**（跨内核存储代际的陈旧指针）→ 桥转发 `GET /session/{id}/message` 回 **404** → `getAgentSessionHistoryEnvelope` 落 `unavailable/fetch-error` → 渲染层抛 `HistoryUnavailableError` → **本地 agent 消息本就是 memory-only（`session_messages` 表实测 0 行）、进程重启即空** → 只剩「历史加载失败」banner + 空白。**不是 mapping 丢失，是 mapping 指向死指针。**

一手证据（dev-68，`instances/dev-68/detached_child.out.log` 15:32:46-47）：
```
GetHistory called { sessionId: 'session_1795051908540_oonn69xof' }
Failed to fetch kernel session messages { kernelSessionId: 'ses_gnbhba4ixuxrbc6vjqe44ni5', status: 404 }
GetHistory: kernel fetch failed { status: 404 }
IPC GetHistory: envelope built { reason: 'fetch-error' }
Agent session history unavailable { sessionId: '...', reason: 'fetch-error' }
```
与 `REPORT.md:15/22` 观测的「历史加载失败（…15:32:47 起）」文案完全一致（`fetch-error`→`AgentSessionMessages.tsx:211-212`）。

DB 实测（`instances/dev-68/userData/Data/agents.db` vs `kernel-data/truth_eureka.db`）：
- `agents.db` sessions = **46 行**；可见主列表（`mirror is not 1` 过滤 + `parent null`）= **28 行**；`rm_session` = **12 行**（仅 11-25 之后）。
- 27 个有 mapping 行：**10 hit / 17 miss（必然 404）**；可见 28 行 ≈ **9 stale（→banner）+ 19 空 mapping（→静默空）**；`session_messages` = **0 行**。
- **真正在核里有数据的 11-25 会话是 `mirror=1` 行，被 `SessionService.ts:879` 主列表过滤，用户点不到**。

关键 file:line：`EurekaAgentService.ts:2487-2492`（404→onError http）/`:2729-2736`（http→fetch-error）；`SessionService.ts:879`（mirror 过滤）/`:1108-1124`（mapping）；`useAgentSessionInitializer.ts:38-48`（取 `sessions[0]`，排序命中 stale 行）；`AgentMessageDataSource.ts:188-189`（agent 消息 memory-only）。

**不确定**：11-19 的核会话为何不在 `rm_session`——最可能是 11-19→11-25 间内核存储代际切换/重置，无直接证据锁定该次重置动作；但「当前不在核里（404）」是客观事实。

### A-2「裁决中心疯狂堆积」—— 全局单 store + 主路径无 `channel_session_id` + 过滤器「无戳=全显示」+ 去重回填缺失

**根因（已确证）**：裁决数据源是**全局单例 Redux store（`u6Adjudication`，不按会话分桶）**；「按会话隔离」全靠 UI 渲染期一个临时戳 `channel_session_id` 过滤。但**主路径（主进程 awaiting 持久化真相的 pull + push）产出的条目根本不打这个戳**（持久化表无 cherry 列、不解析 kernel→cherry），而过滤器兼容分支把「无戳」写成「**在所有会话都显示**」（`!e.channel_session_id || e.channel_session_id === sessionId`）。→ 所有会话经持久化/推送进 store 的裁决项，在**每个会话**的裁决中心都露面 = 堆积。

关键 file:line：
- 逃逸点：`U6AdjudicationCenter.tsx:378-385`（`!e.channel_session_id || === sessionId`）；`U6QuestionCardList.tsx:168-171`（同病）。
- 主路径无戳：`useU6AwaitingPull.ts:71-84`（pull/push 直 dispatch，不写戳）；`EurekaAgentService.ts:10298-10325`（全局 tap，无 cherry 映射）；`u6AwaitingSignals.schema.ts:14-29`（表无 cherry 列）。
- 去重竞态不回填：`u6Adjudication.ts:385`（同 question_id 先到先占直接 `return`，不补戳）。
- 唯一打戳路径：`AgentSessionMessages.tsx:649-658`（live 拦截）——仅少数路径。

**判定**：**实现缺陷（口径 key 未在最主路径透传）+ 数据来源缺口（持久化表无 cherry 列）**，不是「设计本就一个全局面板」——分区设计与 E26「盯会话」意图已存在，是 key 来源与兼容语义把分区打穿。

**不确定**：live `eureka-u6-signal` chunk 路径 vs pull/push 主路径的相对占比未量化；permission_ask vs governance_submission 的实际堆积比例未取证（二者同 tap/同表/同无戳路径，机制上同病）。

### A-3「桥永不在线」—— 默认路径剥账本 env 却无回注 → 回落全局损坏 ledger → 严格加载器抛错 → 桥死

**根因（已确证）**：`start_dev` **默认**桥路径把实例 env 交给 `u0_bridge_standalone`；`sanitize_launcher_env` **把 `EUREKA_SUBMISSION_LEDGER_PATH`/`EUREKA_LEDGER_PATH`/`EUREKA_INSTANCE_TAG` 剥掉却不注入替代落点**（sidecar/日志/事件/核寻址都「剥后回注」，唯独账本「剥后放空」）→ 桥回落**全局** `modules/模块3_控制面闸门/data/submission_events.jsonl` → 该全局账本在 2026-11-27 00:45:54 起带**同一 submission 的重复 `sequence=6`**（`recovery_required` + `execution_succeeded` 双写）→ 当日严格加载器 `_apply` 抛 `SubmissionStoreError` → 异常穿透 `run_bridge` → 桥进程退出 → `/healthz` 永不就绪 → `bridge_healthz_timeout`。`EUREKA_LEGACY_BRIDGE_GUARD=1` 走**栈内 SharedBridgeSupervisor，桥继承完整实例 env（含 per-instance 账本）**，既不读全局坏账本又恢复隔离 → 「绕过去」。

关键 file:line：`u0_bridge_standalone.py:98-118`（INSTANCE_ENV_KEYS）/`:337-351`（sanitize，`:346-347` pop 账本键）/`:1336-1339`（回注 sidecar/log_dir/kernel，**账本不回注**）；`submission_store.py:23-25`（回落全局缺省）/`:85`（仅 `threading.RLock`，**无跨进程锁**）；`start_dev.py:2401`（注入 per-instance 账本）/`:4199-4280`（默认 vs legacy 分支）。

**缺陷分解**：
- **D1（触发器）**：剥 env 而无替代落点 → 回落全局。
- **D2（坏账本成因）**：`SubmissionStore` 跨进程写**无锁**（两进程各自内存投影各自算 `seq=version+1` → 同 seq 双写）；7G-2 只让**读**变 tolerant，明确把 `_append` 并发碰撞留作已知残余 → **D2 未修**。
- **D3（放大器）**：严格加载 + fail-fast（**只修了这条**）。默认路径因此对全局账本**零容错**：坏账本出现后当日默认路径 **100% 失败**（dev-16/17/18/21/23/24/25/56/62/63/68/76/80 逐一回退到 legacy guard）。

**量化**：`start_dev*.log*` 中 `legacy-stack` 启动行 **19 条 / 14 个实例文件，全部落在 11-27（00:57→17:49）**；登记簿 817 行中 6 行显式用 guard、1 行（dev-82）明示未用。**11-27 前默认路径能用（缺陷潜伏），不是「从不验证」而是「零容错」。** dev-82 唯一默认路径成功样本依赖双前置（17:58 人工修账本 + 18:01 fail-soft）。

**不确定**：dev-82 桥自身账本落点无直接日志，只能由 env 解析离线探针 + 该窗口无治理写推断「仍指全局」，无直证。

---

## B. 结构性缺失诊断（一句话主诊断 + 支撑）

> **主诊断**：见 §〇。核心是**测试体系的层次/粒度固着在「元素级 + 单接口 mock」，缺少「整机会话状态完整性」这一层**——L4-G 整机黄金路径 e2e（缺）+ 会话不变量套件（缺）+ 默认路径 clean-env 硬门（缺）。元素级补绿与产品可用是两回事。

**支撑（可点数）**：

1. **无整机 e2e**：证据域内**不存在任何单次 run** 同时「真核+真桥+真渲染+真DB」并走完完整旅程。最接近的三者都差一层——F1 `full21` 只覆盖「文本可见/settle 可达」；S2GUI 是元素级逐按钮（113/176 因需真实回合/待决卡/委派数据而 BLOCKED）；4-01 集成仍 `BLOCKED(core_dependency)`（子集一跑 599 fail）。
2. **638 是元素级、不是流程级**：`SEM_GAP_vs_136.md`——638 = GUI176/TUI193/桥134/核135，**绿 462 的定义是「实现+有可定位测」，非人类签收、非 live 全绿**；真机 GUI 176 条实测 **PASS 59 / FAIL 3 / BLOCKED 113 / UNDECIDABLE 1**；136 行为剧本 live 仅 **28/136**。资源投向「补 433 个元素点」，而非「把旅程 live 化」→ 本末倒置。
3. **三症状全落在盲区**：陈旧指针跨存储代际（持久化）、全局 store 分区键缺失（跨会话序列）、默认路径 vs 回退 env（启动序列）——**都不在单元素输入域**。
4. **测试把 bug 写成 expected**：`U6AdjudicationCenter.test.tsx:493-500`（无戳=全显示断言为预期）；`getHistoryEnvelope.test.ts` mock 掉 mapping+fetch（从不构造 stale 真态）；`SessionService` 用 `:memory:` 自造同代匹配；桥 S1 单测 `assertNotIn(EUREKA_SUBMISSION_LEDGER_PATH)`（**把「剥离」断言成期望行为**）。
5. **制度缺口**：`rules-MDLT.md` / `AGENTS §4.10/§4.13` **全文无「默认路径（无回退 env）必须绿」条款**，也**不禁止**用 `EUREKA_LEGACY_*` 回退开关 → **回退路径绿 = 交付绿**。§4.14「K2C 应为 0」只是对账口径，非每 run 硬门。

---

## C. 测试体系增强方案（要补哪些层）

> 按「补哪一层」组织，优先级 P0→P2。只给方向与层次，不写实现、不改规则。

| 优先级 | 补的层 | 内容 | 为什么是它 |
|---|---|---|---|
| **P0** | **L4-G 整机黄金路径 e2e** | 一次 run：真核+真桥+真 Cherry 渲染+真 DB，走完「新建会话→发真模型消息→打开历史可见→触发一张 governance 裁决卡（验只归本会话）→桥 /healthz+写平面存活→重启核/桥/Cherry→mapping/历史仍在→可继续发」。全程 PASS 才算过；经 `test_entry_adapter.py` 唯一入口、run-scoped 证据。 | 一次性覆盖三症状 + INV-1/2/3/4/5，是「零件→整机」唯一桥 |
| **P0** | **clean-env 默认路径硬门** | 专用 job：`unset` 所有 `EUREKA_LEGACY_*`/隔离/缓解 env（保留真实 provider key），跑黄金路径 + 关键 L3/L4；**此 job 绿才算默认路径绿**；回退 env 只许分诊，不得作交付绿证据。可断言：`default_path_green = (golden_path_run with no fallback env)==PASS`。 | 制度级缺口；先量出默认路径真实红绿 |
| **P1** | **会话不变量套件（red-first）** | INV-1 一 session 一历史（stale→显式 `session-gone`，非无限 `fetch-error`）；INV-2 一 session 一裁决中心（多会话 pending 含无戳→只归本会话 / 无戳进孤儿桶）；INV-4 重启 mapping/历史/登记三方对账；INV-5 `session.created` vs Cherry 登记差分=0（K2C 升级为自动断言）。**必须跑真实数据/真实路径，不得再 mock 主路径。** | 直接对应三症状 |
| **P1** | **重启/持久化测试** | 覆盖核重启（会话面不可逆）/桥重启（可逆）/Cherry 重启；验证 mapping/历史/登记/命名回填重启后一致，陈旧指针被标记并自愈。 | INV-4 |
| **P2** | **多会话隔离测试** | N 并发会话：历史互不串、裁决卡只归本会话、池不串、登记不串。 | INV-2/3 |
| **P2** | **反 mock 审计 + 陈旧 oracle 卫生** | 凡标 e2e/live 证据必须标注 mock 了什么（桥/核/DB/渲染），每关键流程至少一条**非 mock twin**；给测试与其断言的产品制品建**指纹/版本联动**（prompt 版本 hash、索引存储类型），有意变更时自动把旧断言标 stale，而非 4-01 一跑 599 假红或静默假绿。 | 堵三类假绿的结构性来源 |

---

## D. 可落地路线（现状 → 人类能活测、基本可用）

> 原则：**逢山开路、就地修**；每阶段有明确「谁修什么 + 验收判据」。修复在下一轮按本方案执行（本轮只诊断）。

### 阶段 0 —— 止血 + 让人类「能活测」（先把三大症状从「永久坏」变「可用/可解释」）

| 修谁 | 修什么 | 验收判据 |
|---|---|---|
| 桥（面-B） | **D1 补回注**：`ensure_bridge_standalone` 的 `env_extra` 按隔离语义注入账本落点（full→per-instance；共享桥→显式共享账本并文档化），与 sidecar/log_dir 的回注纪律一致 | 落点自检：生产 `env_extra`（仅 kernel 两键）拉起后 `GET /healthz.governance.eventsPath` == 期望账本；坏账本时桥仍就绪 + `degraded=true`（D3 回归） |
| 桥（面-B） | **D3 收尾**：启动期不因治理账本失败而阻塞桥就绪 | 同上 |
| GUI（面/产品） | **历史**：404 派生 `session-gone` 显式子态 + 停无限重试（对死指针无意义）；`mirror=1` 但有核历史的根行晋升可见；17 条 stale 一次性标记/重指 | 打开 stale 会话显示「核侧历史已不存在」而非「加载失败/重试」；有核历史的 mirror 行可见可读 |
| GUI（面/产品） | **裁决**：主路径补 cherry 会话键（main 落账时解析并持久化 `channel_session_id` 列，或 renderer dispatch 前用现成 kernel→cherry 映射解析）；过滤器「无戳」改 fail-closed 进显式孤儿桶；去重回填戳 | 多会话 pending 只归本会话；无戳进孤儿桶不全会话可见；E26-2 断言反转 |

> 阶段 0 目标 = **人类能在默认路径（无 LEGACY_GUARD）下起 dev，进会话能看到历史（或明确「核侧已不存在」），裁决卡不再跨会话堆，桥稳定在线**。

### 阶段 1 —— 建立测试体系新层（防止再次「绿而不可用」）

| 修谁 | 修什么 | 验收判据 |
|---|---|---|
| 测试体系（面-E/测试 owner） | **P0 clean-env gate**：先把默认路径真实红绿量出来 | 有可执行的 clean-env job，输出 default_path PASS/FAIL 证据 |
| 测试体系 | **P0 L4-G 黄金路径 e2e**：先覆盖「发消息→历史可见→桥存活」最小闭环，再逐步加裁决/重启 | 单 run 走完最小旅程 PASS，证据 run-scoped；红先证 |
| 测试体系 | **P1 会话不变量套件 INV-1/2/4/5**：red-first | 每条能红（反事实 AssertionError）+ 能绿（正向） |

### 阶段 2 —— 治根 + 隔离 + 持久化

| 修谁 | 修什么 | 验收判据 |
|---|---|---|
| 桥/治理（面-B） | **D2 跨进程写锁**（Windows `msvcrt.locking`/`portalocker`/lock 文件）或收敛**单写者**（一桥/一守护做治理写，其余只读） | 并发写不再产生 duplicate seq（长期观测 0 新增） |
| 测试体系 | **P1 重启/持久化 + P2 多会话隔离** | INV-4 三方对账绿；N 会话互不串 |
| 测试体系 | **P2 反 mock 审计 + 陈旧 oracle 卫生** | 每关键流程有非 mock twin；4-01 子集不再 599 假红 |

### 阶段 3 —— 释放回退 env，回归默认路径

| 修谁 | 修什么 | 验收判据 |
|---|---|---|
| 全体 | 逐步 `unset` `EUREKA_LEGACY_BRIDGE_GUARD` / `EUREKA_KERNEL_BACKEND` / `EUREKA_SUBMISSION_LEDGER_PATH` 等，全部活测走默认路径 | 默认路径全绿；回退 env 仅在排障时出现，交付证据零回退 env |

> 停止条件（任意阶段）：默认路径仍坏 → 不得宣称「可落地」；任一不变量未钉死 → 不得宣称「测试完备」。

---

## E. 委派了哪些子调查叶 + 各自发现

> 4 叶并行、只读、各自独立闭合（写独立 findings 到 `_recon/_reflect/`），本中层整合。

| 叶 | `task_id` | 产出 | 一句话发现 |
|---|---|---|---|
| **A 历史加载链** | `ses_ddd7c4dd6ffesThTTSn95AJvPF` | `_reflect/symptom_history.md` | stale `agent_session_id`（跨重启存活）指向死核会话 → 核 404 → `fetch-error` banner + 本地 memory-only 空；17/27 stale、19/28 空 mapping、`session_messages`=0；真有大数据的 11-25 会话被 `mirror=1` 过滤点不到。测试 mock 掉 mapping/fetch，从不构造跨代 stale 真态。 |
| **B 裁决聚合** | `ses_ddd7c2f9fffeXQNP8CZ645emJH` | `_reflect/symptom_arbitration.md` | 全局单 store `u6Adjudication` + 主路径（pull/push/持久化）不打 `channel_session_id` + 过滤器「无戳=全会话可见」+ 去重不回填戳 → 跨会话堆积；持久化表无 cherry 列。`U6AdjudicationCenter.test.tsx:493-500` 把「无戳全显示」断言成预期。 |
| **C 桥启动** | `ses_ddd7c0065ffeU5BDred1YTjAah` | `_reflect/symptom_bridge.md` | `sanitize_launcher_env` 剥账本 env 无回注 → 回落全局损坏 ledger（duplicate seq=6）→ 严格加载器抛错 → 桥死；LEGACY_GUARD 继承完整 env 绕过。D1 触发器 / D2 跨进程无锁 / D3 放大器，7G-2 只修 D3。19 条 legacy 启动全在 11-27。S1 单测把「剥离」断言成期望。 |
| **D 测试体系形态** | `ses_ddd7bd1f0ffekWLuRPc1KEEMRH` | `_reflect/testsystem.md` | 缺 L4-G 整机 golden-path e2e + 会话不变量套件 + clean-env 默认路径硬门；638 元素级绿非签收、真机 113 BLOCKED、136 live 28/136；假绿三类（回退 env ≥6 个开关 / mock 桥核 DB / 4-01 子集 599 假红）；规则全文无「默认路径必须绿」条款。 |

**中层独立判断**：
- 叶间无冲突；A/B/C 三症状均有一手 live 证据或 file:line 强证，D 的结构诊断与 A/B/C 实证互洽。
- **诚实边界**：本轮**未新起 dev 复现**（见 §附一）；叶 A/C 建议修复轮前置做一次**定点串行小探针**（不跑全 dev）：A 验证 stale→404 banner + mirror 有数据不可见 + 新回合只回新消息；C 验证修复后桥 `healthz.governance.eventsPath` 是否仍指全局 + `degraded`。
- **待独立复核**：四叶 findings 均为「owner 诊断、未由独立主体复核」；本 REFLECTION 为整合件，建议 GN-004 / 人类盲复核（自审不算）。

---

## 附一：为什么本轮未新起 dev 复现

1. **历史症状已有一手 live 直证**：dev-68（11-27 residual-live）的 dev 日志 15:32:46-47 完整记录 404→fetch-error→banner，且落盘 DB 实测（17/27 stale、`session_messages`=0）可独立复算——这就是「真实 dev 复现」，只是本回合消费既有 run 而非新起。
2. **桥症状已有一手 live 直证**：dev-17 三段 boot 日志 + 桥 stderr traceback + 账本 pre/post 快照（duplicate seq=1 / gap=0）可只读复算。
3. **裁决症状为静态机制强证**：全局单 store + 主路径无戳 + 过滤器放行的 file:line 链完整，起 dev 只增「无戳占比」量化，不改变根因。
4. **资源纪律**：起 dev ≈2.6GB + 启动峰值 ~2.9GB；4 叶若各起 dev 会互抢；本轮为诊断反思，边际收益低。
5. **诚实标注**：以上不构成「已 live 验证修复」；修复轮必须在 clean-env 默认路径下做定点复现（阶段 1 P0）。

---

## 附二：三症状 ↔ 缺失层次 ↔ 修复阶段 一览

| 症状 | 根因层 | 缺的测试层 | 修复阶段 |
|---|---|---|---|
| 历史不加载 | 持久化/跨代 stale pointer + memory-only | INV-1 / INV-4 / 重启持久化 | 阶段0（止血）/ 阶段1（INV） |
| 裁决堆积 | 跨会话键缺失 + 全局单 store 分区失效 | INV-2 / 多会话隔离 | 阶段0（补键）/ 阶段2（隔离） |
| 桥永不在线 | 默认路径剥 env 无回注 + 跨进程无锁 | INV-3 / clean-env 硬门 / L4-G | 阶段0（D1/D3）/ 阶段2（D2） |
| （共同）绿而不可用 | 缺整机旅程层 + 缺默认路径硬门 | L4-G / clean-env gate | 阶段1 |
