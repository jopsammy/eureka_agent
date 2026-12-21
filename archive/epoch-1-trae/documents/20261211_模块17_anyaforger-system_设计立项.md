---
timestamp: "2026-12-11 10:40:00"
issue_id: "模块17-20261211-01"
status: "分析中"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/event/store.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/event/lease.py"
  - "d:/eureka_agent/modules/模块0_核适配层/f34_eureka_guard.py"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
affected_modules: ["模块17", "模块i", "模块0", "模块8"]
---

# 模块17 anyaforger-system 设计立项（防呆统一抽象）

> 本文件记录人类 2026-12-11 的架构裁决与核心思想；具体设计提案由中层（Entelechy 双代表协商）产出后另附。

## 一、人类裁决（2026-12-11）

防呆机制上升为**正式统一抽象模块**：**模块 17，正式命名 `anyaforger-system`，整体解耦出来**。允许结构性大改；但**能最小化或非必要架构级改动的尽量不改**；架构级重构必须论证**充分性 / 必要性**，价值高才提案。

## 二、核心思想（人类原述，记录保留）

- **为什么要防呆**：eureka 的语义是**集群式推进任务**（前提）。没有防呆机制，要么全局被某个"呆叶"卡死，要么因某个"呆"造成全局混乱。
- **呆的来源**（排除 API 的 LLM 基建问题后）只有三类：**api 呆 / 本地机械运行呆 / 外部呆**。至于呆源自基建性问题还是运行性问题，并不重要——**重要的是"呆了"**。
- **呆是常态**：在一个足够复杂的任务里，呆是**必然发生、难以根治**的。
- **策略**：通过「**切掉呆**」+「**较为宽松的阈值**」+「**可豁免机制**」，使**局部呆不影响全局的自洽机制**，从而使集群式推进成为可能。
- **人与系统分工**：人类可凭**常识直觉**判断"呆源于哪里"；防呆系统本质上是**把人类对常见、可见问题的判断，翻译成工程化指标，再翻译成"呆"的判别，然后切掉**。
- **外加拿**：根会话的**起搏（re-pace）机制**。

## 三、背景：本次事故与架构判断（取证结论摘要）

- 一次 ~53.5s 的 WAL fsync 停顿（全平面零 append）；写平面**单连接 + 单 RLock + synchronous=FULL、commit 在锁内** ⇒ 整个网关（写/租约/读/healthz）**串行冻结**。
- 两个仍在真实产出的子代理被**每会话 lease（30s 绝对墙钟 TTL）** fail-close 成 `TX_UNAVAILABLE`（`lease_lost=2 / renew_failures=4 / heartbeat_lock_timeouts=8`）。
- 根会话被 `lease_expired` 回收成 `idle` 且**不写 terminal** ⇒ 渲染层 watchdog `reconcile='stalled'` ⇒ 报"终态丢失"。
- f34-E 守卫**在场且正确**（tree 级豁免 + 超时 fail-closed 不误杀），但**管不到 per-session lease**，且被 `inventory_over_budget` 降级。
- **无统一 liveness 抽象**：`lease 30s / safety V1V2V3 / f34-E 15min / watchdog 90s / reclaim` 各说各话；本次与之前多次事故（wave-7 `model_stream_interrupted`、42min F34、`failed` 伪装 `completed`）**同族**。

## 四、待中层提案的议题

1. 现有"anyaforger-system"（分散 5–6 套判死）整体机制盘点：哪些是"呆判别"、哪些是"切呆"、哪些是"起搏"。
2. 是否值得全解耦为模块 17（必要性/充分性论证）；最小改动是否够用。
3. 统一 liveness 抽象设计（核级卡顿信号 + 租约相对卡顿顺延 + 阈值收敛）。
4. 写平面读写分离 + `synchronous=NORMAL` 是否纳入（它是"呆"放大器还是独立问题）。
5. 参数（TTL / 窗口 / 阈值）如何定。
6. 根会话起搏如何整合进 anyaforger-system。
7. 分阶段落地路径（先止血后架构 / 直接架构）。

## 五、流程

中层（Entelechy 双代表 lelouch-a / schneizel-b 协商）出提案 → 主线程综合 T1–T3 / L1–L4 → 汇报人类 → **批准后全面落地**。

## 六、中层协商结论（Entelechy 双代表，2026-12-11）

### 核心思想（精炼版，供模块17记录）
> 把「活着还是呆了」从**「最早到期的超时说了算」**收敛为**统一的生存语义与仲裁模型**——先确认观察者是否可靠，再判断局部是否真的没进展，最后核对处置结果；观察面失效时**有界等待并升级**，**只切被证实停滞的局部**，根会话才起搏。

**四要素**：① **呆判别**——用可观测指标（心跳/进展纪元/终态证据/全局健康）翻译人类的「卡住了」直觉，且区分「看不见」与「看坏了」（**unknown ≠ dead**）；② **切呆**——移出推进链，但**必须留可审计终态**；③ **宽松阈值 + 可豁免**——阈值相对操作类型与全局健康，豁免**具名/有界/可审计**；④ **根会话起搏**——切叶不起搏叶，只对根在「全局健康 + 根停滞 + 无终态」时起搏。
**理论定位**：工程补偿（EC），保护 HC-3 状态传递与 SC-3 未闭合标记不被「呆」击穿，**不是新的必要条件（HC）**。

### 7 条共识（摘要）
1. 机制盘点按「判别 / 正向切除 / 防误切(unknown 不杀) / 写 fencing / 根起搏」五维；**判死 ≠ 已切除**；注释声称的起搏 ≠ 已验证能力。
2. 模块17 = **薄策略层**（持生存语义/仲裁/阈值单一来源/豁免登记/起搏策略）；**执行器（lease/safety/watchdog/store）各留原处**，不做 god module、不做同步仲裁单点、不一次性大迁移。
3. 统一 liveness = **三层分离**（观察者健康 / 会话进展 / 动作结果）+ **独立 fencing 安全层**；unknown≠dead；多源**禁先到先杀**。
4. 写平面（读写分离 + `synchronous=NORMAL`）= **独立事故治理包，不属防呆本体**；信号不得依赖写平面锁；NORMAL 属**契约级耐久裁决**，不默认切。
5. 参数：**fencing 初始 30s 固定**；kill 顺延有界、仅观察者不健康时生效；具体阈值待 shadow；90s 仅临时豁免、非主修复。
6. 根会话起搏：触发 = 健康模型 + 根停滞 + 无终态（**不用 lease_expired**）；单次提示+读回+有界；幂等/退避/终态/升级；**全局 stall 不起搏**；复用 f34-E 入口（其实际起搏契约待核清）。
7. 分阶段：**Phase0 契约修复 → Phase1 shadow → Phase2 激活(带 kill switch) → Phase3 抽薄策略层 → Phase4 写平面独立**；激活前必须 shadow；新旧判死不得并行谁先到谁杀（新模型权威、旧 oracle 仅证据）。

### 统一规则句（可直接落执行）
> 观察者健康为 unknown/stalled 时，禁止以「无进展」推定「死亡」；只暂停或有界延后 kill 与 reclaim（写 fencing 仍 30s fail-closed），除非存在与会话独立、且不依赖被卡观察面的死亡证据（如进程死亡、独立路径终态）；观察者恢复后立即重评，仍无进展则按本地证据切。

### 代表台账
- lelouch-a `ses_d9bde2c5bffeFmXvzxCdGY7109`
- schneizel-b `ses_d9bdde7ceffeJnS4YxYapVsova`

## 七、深化结论（设计哲学，Entelechy 双代表 2026-12-11，四轮收敛）

**三轴分离（承重创新）**：把「判死」与「处置」拆成三正交轴——Liveness(alive/unknown/dead)、Run 生命周期(active/closed)、隔离(attached/isolated/superseded)。
- `dead` 只发给「独立死亡证据 D=1（按故障域判独立）∨ 带死亡原因的终态(process_exit/panic/oom_kill/executor_lost)」；**unknown ≠ dead**；`completed/cancelled` 只关 run 不是 dead；`lease_expired` 是 fencing 事件、不进死亡原因。
- unknown 到限 → **`quarantine_requeue`（隔离旧代 + 新代续推，旧代终态记 superseded/quarantined，非 dead）**，而非判死。→ 同时守住「不误杀活人」与「不被一个呆叶卡死」。

**双向护栏不变量**：防过严（unknown≠dead / blocked 不判死 / global_stall 不批量判死 / 切前保产出必写终态）；防过宽（顺延有界 / 全局进展不变量 G / 关键路径 unknown 隔离续推 / 豁免具名有期可审计 / 阈值单源 threshold_version）。

**权衡判据**：`min Loss=α·FK+β·MD+γ·Fork`；门槛按「爆炸半径 × 可逆性」调、非「谁先到点」：局部/可逆/可续派→早隔离重派；全局/不可逆/无独立证据→多等+升级。

**三对齐线**：① 目标不变量=ProgressEvidence(tree)（非某会话 deadline）；② 直觉映射（heartbeat 不冒充 progress）；③ 跨层单源（lease/safety/watchdog/f34/reclaim 收敛同模型，禁先到先杀）。

**处置序列**：救 → 有界等 → 起搏 → 隔离重派 → 续派；「切」拆 `quarantine_requeue`(续推) / `cut_terminal`(真死)，切是最后手段、目的为「续」。

**条件式鲁棒性（诚实）**：独立观测 ∧ 代际 fencing ∧ 替代派发 ∧ 终态对账 均可用 → 单呆影响 ≤ T_fence+B_defer+T_repase+T_requeue 且旧代不可写；全失效 → 只 unknown+升级、不伪造鲁棒性。

**朴素直觉元判据**：「同一证据下理性人类会不会同判？」；dead/cut 须带人话解释供抽样审计。**read 路径 reclaim 改为只观察不回收**（读无生命周期副作用）。

### 未决（落地前需解）
f34-E 实际起搏契约 / 替代派发通道是否具备 / 各组件独立故障域探针覆盖 / 非幂等副作用重派安全性(generation token+幂等键) / 锁内 I/O 拆分范围 / 53.5s 触发(OS/磁盘) / 具体阈值 θ(op)·Bmax / αβγ 权重(人类裁)。

## 八、感知层（追加深化，Entelechy 双代表 2026-12-11）

**核心**：canonical `StateProjection`（三轴+处置+reason）→ 双消费者双粒度：**父 agent** 拿 `StateEnvelope + Delta`（机器、最小、可决策），**人类**拿「三轴可见 + 处置叠加 + 可展开 chip」的 GUI/TUI。
**观测四问（正交，两两合并会藏呆）**：故障域(谁在看) / 观察者健康(能不能看) / 覆盖(该看的看全没有) / 进展(子代有没有产出)。

**StateEnvelope 关键字段**：`liveness` / `lifecycle` / `isolation` / `progress`(raw: progress_epoch+age) / `observer`(health+fault_domain) / `coverage`(complete/partial/unavailable) / `last_action`(action+actor+reason+generation+from_gen/to_gen) / `reason_code` / `closed_cause` / `terminal`(仅 closed，**不合成**) / `detail_ref`。
**真实不变量**：unknown 不压扁；observer≠progress；**heartbeat≠progress**；dead 仅 D=1/死亡原因终态；closed≠dead；处置四件套同现；陈旧=`unknown`；旧代 delta 拒收。
**父接口**：`get_child_state` / `subscribe_child_state(since_rev)→Delta` / `await_child_outcome→{closed|dead|unknown|superseded}`（超时返**最后完整信封**，不压成失败）。
**GUI 矩阵**：三轴×observer/coverage → 色+图标+文案+reason；**rollup 硬规则**=多数健康不得抵消关键路径 unknown/dead、**未覆盖≠健康**；处置徽标 Who/What/Why/Old→New。
**禁止渲染**：unknown→failed ❌ / observer-degraded→alive ❌ / closed→dead ❌ / superseded→dead ❌ / heartbeat→progress ❌ / terminal-lost→failed ❌ / inventory_over_budget→绿 ❌ / read-reclaim→不可见 ❌。
**UI 衔接**：anyaforger(决策) / U2(canonical 投影) / U6(人话信号) / 模块8·12(渲染) / cherry watchdog(**退役或只渲染 canonical**)。
**三不变量**：真实(不压扁·不静默变绿) / 最小(信封+delta+drill-down) / 一致(同 state_rev·禁第二套判死)。
**未决**：U2/6/8/12 是否已具备三轴/coverage 能力、`task`/`await_child_outcome` 能否改返 StateEnvelope、`reason_code` 枚举与文案、cherry watchdog 退役/兼容、关键路径依赖图接口。

## 九、分阶段落地计划（2026-12-11 人类批准「全 A，分阶段落地」）

- **Phase0 止血 / 契约修复（立即）**：watchdog `stalled` 探树 + 文案；reclaim 网络移出 `sess.lock`（锁解耦）；读路径 reclaim 改**只观察**（无生命周期副作用）；state view 暴露 `last_status_reason`(lease_expired) 供对账；reconcile 消费之→报「被租约回收/中断」而非「终态丢失」。**保持 FULL、只移锁内慢 I/O（append 锁不动）。**
- **Phase1 shadow**：U2 扩 canonical 三轴 + coverage + observer + fault_domain（契约级）；anyaforger 影子判据（只观察、与旧 oracle 逐条对照、红先证）；父接口 `StateEnvelope+Delta` 设计/桩；UI 状态矩阵映射。
- **Phase2 激活**：三轴判死（unknown≠dead / quarantine_requeue / bounded defer）带 kill switch；cherry watchdog **退役本地判死、改渲染 canonical**；父接口渐进兼容；U6/8/12 适配。
- **Phase3 抽薄策略层**：模块17 anyaforger（`Decision`/`Exemption`/`PaceContract` + executor adapters；阈值单源 `threshold_version`；豁免登记）。
- **Phase4 写平面独立**：读写分离 + `synchronous=NORMAL`（契约耐久裁决）+ shard stderr 通道；retention/瘦身另立项。

## 十、落地进度（2026-12-11）

### Phase0 止血（代码级已闭合；待重启/重建生效）
- **核（模块i）**：reclaim 网络移出 `sess.lock`（两短临界区 + `reclaim_inflight` 单飞 + version 代际复核，不破 append 单连接串行）；读路径 reclaim 默认关（只走独立扫描）；state view/list 暴露 `last_status_reason`；`terminal_reason` 保持 null（不为 lease 伪造终态）。测试 `test_phase0_reclaim_lock_decoupling` 6 + `test_r15_e12_lease_reclaim` 8 = **14 passed**。
- **cherry（模块8 主进程）**：`stalled`/`reclaimed` 共用 `probeTreeAndDecideWait`（有活跃后代→父等待续等、受硬顶；无→fail-close）；文案区分「被租约回收」vs「终态丢失」；reconcile `idle+lease_expired`→`reclaimed`。新套件 exit0（7 passed）+ 41 passed。
- **待用户重启核 + 重建 cherry** 生效。

### Phase1a shadow（已完成）
- **校正（重要）**：核运行时 canonical = `sess.frame()`（`execution.py:1041`）；**U2 是治理 checkpoint 投影、非会话三轴之家** → 三轴落**核帧**，U2 转 Phase2 消费者。（修正 §八「U2 canonical」表述；"单一源"仍成立，只是落点非 U2。）
- `session/state_axes_shadow.py`：纯计算三轴(liveness/lifecycle/isolation)+observer/coverage/progress/last_action/reason；`EUREKA_STATE_AXES_SHADOW` **默认关**；关时 frame/list_row 逐字段等值。`frame()`/`list_row()` flag 门控 **additive** 追加 `axes_shadow`（桥 compat 忽略未知键）。
- `modules/模块17_anyaforger-system/state_envelope.py`：`StateEnvelope`/`StateDelta`/`ChildOutcome` + `from_frame` 映射 + `get_child_state`/`subscribe_child_state`/`await_child_outcome` 桩（不实现传输）。
- **不变量（落代码）**：`unknown≠dead`（`lease_expired`→unknown）；`heartbeat≠progress`（`epoch=activity_epoch`、`age` 按 `last_progress_mono`、无则 None）；`closed≠dead`；`dead` 仅 `DEATH_CAUSES`(process_exit/panic/oom_kill/executor_lost)。
- 测试：`test_state_axes_shadow` **19 passed**；回归 **103 passed**。
- **待 Phase2**：消费三轴激活（kill switch）+ `session_state_view`/U0 白名单/桥映射/UI 契约（Geass）+ generation/requeue 补 isolation + router 读面对齐。

## 十一、激活记录（2026-12-11 20:06，全栈 live）

- **核 18068**（guardian 自愈重启两次）：Phase0 + Phase1 shadow + wave-9 + **①② 写平面鲁棒化**；`stale=False`、`codes=1.1.0`。
- **桥 944**（手动起，detached，`-m` 模块形式）：wave-9 adapter；`stale=False`、`codes=1.1.0`、`kernelChannel=up`、kernelUrl=23336。
- **cherry**：`electron-vite build` 成功（`out/` 20:05），electron 5512（20:06，`--renderer prebuilt`）加载 Phase0 cherry。
- API 23333=200、dev=ready、`/session` 50。
- **诚实边界**：① 写平面鲁棒化红先证 4 passed（全局卡顿不判死/真死仍切/fencing 不破/有界）；**未做真实 53s 停顿注入活测**（不现实），逻辑级已证。② 桥为**手动起、不在 guardian 监督下**（崩溃不自愈）——需后续纳入 start_dev 守护。③ Phase1 shadow 默认关（三轴存在但未开观察）。④ 未做：Phase2 三轴消费激活(kill switch) / Phase3 薄策略层 / Phase4 读写分离 + NORMAL 旋钮。

## 十二、委派超时硬顶 + 瞬态续推（2026-12-11 活测 A/B 组「掐死」后）

> §十一 的核 18068 / 桥 944 已被用户自主重启（20:22 新核 → 34032）取代；本节修复需**再次重启核**加载。

- **事故**：A 组中层（kmog）被 `builtin_tools.py:3880` `max_total=3600s` 总时长硬顶在 `reasoning.delta` 中砍死（死前 seq 9083 仍活跃）；B 组中层（rvrx）被 `model_runner.py:1218` `model_stream_incomplete`（流截断、已 emit 后 `execution.py:4691` 保护不重试）判死。
- **修复（人类裁决）**：
  - **A**：`DEFAULT_TASK_TIMEOUT_MAX_S` 3600→**21600（21600s=6h）**；兜底触发结果明确提示父 agent「若确认非卡死，可用同一 `task_id` 续接 child」。
  - **B**：`await_child_terminal` 遇 child 瞬态终态（model_stream_incomplete/timeout/network/interrupted/first_byte/stalled/429/5xx/generation_interrupted）→ re-prompt 同一 child 续推（历史保留，有限 `_TASK_TRANSIENT_RESUME_MAX=3`），非瞬态照旧。
- **可行性**：`execution.py:3086-3089` prompt(terminal)→`_reopen_run_locked` 开新 run，故 re-prompt / task_id 续接真核可续推。
- **验证**：`test_task_transient_resume.py` 5 passed（续推至 completed/非瞬态不续推/有界 3/6h/兜底含"续接"）+ 联动回归 66 passed、无回归。
- 变更档：`20261211_模块i_委派超时硬顶与瞬态续推修复.md`。**待核重启加载**（旧核仍 3600s/不重试）。

---

## 2026-12-15 更新指针（anyaforger-full-wiring）

- **Phase0–4 现况**：Phase0/1（止血 + shadow 地基 + 写平面鲁棒化）的语义已被 12-13 四轴与 12-15 全面接线吸收——canonical = 四轴（`lifecycle/liveness/suspend_kind/transport` + `terminal_resumable` 三态）+ 模块17 `StateEnvelope` 1.0.0；模块17 已重建为真实策略/决策/信封/阈值单源并生产接线（核/模块0 经 `anyaforger_public` 消费）；旧三轴 shadow 退役为兼容投影（`canonical=False/deprecated=True`）。
- **Phase4 写平面独立仍未做**（残差）。见 `.trae/documents/20261215_模块17_anyaforger全面接线.md`、`20261215_模块17_anyaforger核心实现.md`、`test_reports/anyaforger_full_wiring/verify.md`。
