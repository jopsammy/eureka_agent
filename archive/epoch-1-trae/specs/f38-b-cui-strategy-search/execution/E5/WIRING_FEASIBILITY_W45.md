# f38-b · W45 · 产品接线与端到端可行性包（WIRING_FEASIBILITY_W45）

> **角色**：f38-b-b 产品接线与端到端可行性组（W45）中层 lead（group lead，子代理承载）。
> **性质**：只读勘察 + 可行性判断 + MVP 提案。**本文件不改任何代码、不启实例、不跑 bench/测试、不宣称闭合。**
> **claim 上限**：`model-conditional`（本包自身只到**可行性判断**；其内 MVP 提案的 claim = `mechanism-only`）。
> **唯一写面**：本文件。**禁写**：`modules/**`、`public/**`、`.eureka/**`、根 `AGENTS.md`、`current-note.md`、`.trae/rules/**`、`cherry/**`、`opencode/**`、他支线、其他叶。
> **上游权威（只读）**：`spec.md`、`execution/GROUP_CONTRACT.md`、`execution/E3/WIRING_PLAN.md`、`PLAN.md §5/§7`、`E2/J_FROZEN.md`、`E4/STAGE4_HANDOFF.md`、产品代码现状。

---

## §0 召回记录（三项纪律逐节点点名；未点名 = 未召回）

> 本节点三项均召回；三个叶 prompt 逐字携带召回块，各叶在返回消息首段再次声明召回。

| 节点 | ① M4-ringofamphoreus | ② TSL= cross-branch-coordination | ③ lelouch= G0-zero-mask-meta-discipline-ritual | 产物 |
|---|---|---|---|---|
| N0 group lead（本节点） | 我是 W45 中层 lead；只整合、不自闭合；三模块只读共享面 | 单支线内三叶并行，共享组级契约=组级产物 → 建中层；无写面冲突 | 按点名锚定=中层；读 `middle-layer.md`，冻结口径/定并行/整合/不自闭合 | 本文件 |
| N1 B1 叶 | 只读三模块，不自裁 | 只读，不私了 | 显式调用，角色=叶 | B1 结论（§3.1） |
| N2 B2 叶 | 只读三模块，不自裁 | 只读，不私了 | 显式调用，角色=叶 | B2 结论（§3.2） |
| N3 B3 叶 | 只读三模块，不自裁 | 只读，不私了 | 显式调用，角色=叶 | B3 结论（§3.3） |

> 三叶均只读（未写文件、未启进程/端口/核/桥、未跑 bench/测试/trace）；**判需改模块 i/模块 0 处一律走闸门包，未动手**。

---

## §1 一句话判决

**今天不能把任何"搜索赢家臂"接进真产品——缺的不是一个臂，而是整条产品接线入口。** 严格按"product-wired（真实产品运行路径、不注入 fixture、自动拉起）"判：**没有任何臂是自动 product-wired**；`u0_cui_producer` 是**手动 `python -m` 旁挂 sidecar**，`start_dev.py` 对其零引用，连 S0 也只是"手动旁挂 + 有真实端到端 undo 收据"，S1–S5 全未接入产品运行路径。S1 另被 producer 代码硬拒（`strategy_arms.py:111-117`；`--arm` 仅 `S0/S2/S3`，`u0_cui_producer.py:412`）。

**差多少**：若目标只是"产品里能开出一个真实稀疏检查点（固定密度 k）"，机制面已基本具备（S2 per-step 在 `producer.py` 内实现，含 verify），两周内可交付一个 **reduced `S2′(F=∅)` + mechanism-only** 的证据包；若目标是**完整含五时点 F 的冻结策略卡**，需补 S1/T7（producer 本体 16–24h；含语义统一与含治理 spawn 的活取证 24–40h），且可能触发跨模块 0/模块 i 授权。

> **对母问题的直答**：阶段 4/5 就算今天收敛出"给定密度 k 的均匀打点"赢家，**接进真产品仍要先补一条产品启动链路 + 一次消费端回读**；赢家臂本身可插拔（`--arm/--k`），但**没有产品入口**时，接上也只到"手动旁挂 CLI 可见"，不是"产品里跑得到"。

---

## §2 接线现状图（文字拓扑，标 wired / not_wired / 缺口）

```
① 事件源（真实核/桥 SSE）
   GET /api/event                                [wired — 真实 SSE]
        │
        ▼
② 启动接线（谁把 producer 拉起来）
   手动: python -m 模块0_核适配层.u0_cui_producer ……   [NOT wired — start_dev.py 零引用]
        │   --strategy-enabled(默认False) --arm(默认S0) --k/--b-bytes/--budget-tier/--seed
        ▼
③ 归一/决策（模块14）
   normalize_event(producer.py:123) → idle/tool/other
   _finalize(producer.py:878) → _publish(producer.py:1011)
   （S0=idle窗口；S2/S3=_maybe_step_emit(producer.py:652)）
        │
        ▼
④ 存储
   <data_dir>/checkpoints.jsonl + ROOT(CAS)      [wired]
   字段: v/kind/seq/root/parent_root/coverage/trigger/session_id/generation/total_bytes/ts
   ⚠ 缺口: arm_id / decision_rule / seed / propensity / counted / verified / durable.seq 均不落盘
        │
        ▼
⑤ 消费端（产品可见）
   POST /api/session/:sid/undo (u0_http_bridge.py:6113→6945)
     → u0_gb2_endpoints.py:157 create_runtime → :410 build_turn_projection
     → turn 语义 = checkpoint 粒度（cp:<seq>:<root>），不是内核回合
   [wired — 但: (a) 读 data_dir 依赖 env 对齐; (b) step: 会被投影成额外"回合"]

臂状态：
  S0   : 机制在 + 手旁挂 + 真实 undo 已证（证据较强）   | 非自动 wired
  S1   : BLOCKED(producer T7)：profile 无五时点、--arm 无 S1、strategy_arms 硬拒 | not_wired
  S2   : 机制在 + CLI 可选 + 私栈回放有产点；无产品消费端回读 | NOT product-wired
  S3   : 同 S2（覆盖轴 S3 采样），无产品消费端回读         | NOT product-wired
  S4/S5: estimate_q 全仓零消费者、无 horizon H             | not_wired / UNDECIDABLE
```

**三处最硬缺口**：① 无产品启动入口（连 S0 都是手旁挂）；② 产品存储不承载 arm/verified/counted（无法从产品存储审计"这是哪个臂、是否 verified"）；③ S1 五时点 producer 未接（且语义名四套表示未统一）。

---

## §3 三叶结论（每条带 file:line）

### §3.1 B1 · 五时点 producer 缺口

**① 五时点 = 5 个语义锚**：`{Geass始, Geass末, Homura始, Homura末, GN-004始}`（GN-004 只有始、无末）。
- 语义正本：`cui_contract.py:36-42`（`FIVE_TIMEPOINTS`）；`cui/adapters/eurekaagent/settings.py:30-36`；`GROUP_CONTRACT.md §1`（`:28`）。
- 但 `cui/api.py:36` 是**另一套不透明占位名** `("tp1".."tp5")`，与语义名**无映射**（= WIRING_PLAN `T1.4` 首要结构缺口）。

**② producer 现状**：只产 `turn:`（idle/terminal 窗口，`producer.py:941`）与 `step:`（S2/S3，`producer.py:935`）两类触发，**无固定点触发**。
- `normalize_event`（`producer.py:123`）只识别 idle（`:170/174/180`）/ tool（`:189/210`）/ other（`:168` 初值）；`feed`（`:501`）对 `other` 直接返回 None（`:536`）。
- S1 被硬拒：`strategy_arms.py:111-117`；`u0_cui_producer.py:412` `--arm` choices=`["S0","S2","S3"]`。
- `decision_rule="five_tp"` 在代码中**不存在**（`strategy_arms.py:49-53` 仅 idle/window_close/per_k/per_B/random_same_density），与 `GROUP_CONTRACT.md:82` 必产字段冲突 = schema 缺口。

**③ 最小实现面（估工作）**：
- `strategy_arms.py:111-117` 放开 S1 + 补 `five_tp` 常量（2–3h）。
- `producer.py:123` 加 `kind=="timepoint"` 分支（识别治理族 session.created(session.terminal)，3–5h）。
- `producer.py:501` `feed` + sessionID→agent 映射 + 新 `_publish_timepoint`（3–5h）。**陷阱**：不能走 `_finalize`——其在无变化时返回 None（`producer.py:906-917`），会让"无写盘的固定点"静默消失；须照 `cui/compat.py:246-263` 走 `runtime.checkpoint(trigger_id=<name>)`（`core/runtime.py:1110-1134` 支持空 deltas）。
- `PublishResult`/`snapshot` 加只读探针 `record_timepoint_called`/`timepoint`（1–2h）。
- `u0_cui_producer.py:404-417` 入口加 S1 与 `--timepoint-source`（2–3h）。
- 语义名统一（api/cui_contract/settings/host 四套）+ RED 先证 + S0 回归（8–20h；若视为公共可见结构走 s0601）。
- **合计：producer 本体 ≈16–24h（2–3 人日）；含语义统一 + 含治理 spawn 的活取证 ≈24–40h（3–5 人日）。**

**④ 是否必然动模块 i**：**不必然。**
- 模块 i 只发通用事件（`模块i_EurekaProkaryon/session/execution.py`：`session.created` 于 `:855`，data 带 `agent`（`"agent": agent` 见 `:826/837`，`session_kind` 见 `:849-851`）；无 `governance.*`/`geass.*` 一等边界事件）。
- "谁被拉起"的权威其实在**模块 0**：`u0_governance_consumer.py:913/1174/1313`（Homura/Geass/GN-004 spawn），`dispatch_started` 落 `submission_events.jsonl` 且 `payload.agent` 含三族。
- 因此「从 SSE `session.created(agent)`+`session.terminal` 推导」或「从 submission ledger 取」都可不动模块 i。
- **若要做一等边界帧**（在 `execution.py:855` 区新增 emit，或在模块 0 `_spawn_*` 发帧）⇒ **跨支线（模块 i / 模块 0）共享面变更，须人类授权（闸门包），不得动手**。

**⑤ 不动模块 i 的近似**：
- 近似 S（SSE 会话生命周期）：`session.created(agent∈三族)=start`、`session.terminal=end`、GN-004 只取 start。代价：`session.terminal` 无 agent → 需持久映射，断连/回放会 under-emit；fallback agent 会漏。
- 近似 L（submission ledger）：`dispatch_started→start`、`execution_succeeded/failed→end`，直接得 `host:tp:1..5`。代价：换/加事件源（架构级选择）；`dispatch_started` 与 `execution_started` 都含 start → 会重复计；`_classify` 子串启发式有误分风险。
- **INV-F1 影响**：只要 5 个锚类型完整即未削减 F；任一族缺失/合并即破 INV-F1（判红，不得以"近似"免责）。近似带来"派发≠实际开始/执行≠边界正确"的语义漂移与重复发射，须先冻结口径。

**未闭合（B1）**：治理三族子会话是否确会进 producer 消费的全局 SSE——**当前不可判定**（现有回放均单一 `agent=eureka`，缺一次含治理 spawn 的 live 取证）；WIRING_PLAN §2.1 行锚已漂移（本包以现状 file:line 为准）。

### §3.2 B2 · 产品路径插点与 S0 真实形态

**S2/S3 wired 真相裁决：不是 product-wired。** 与 GROUP_CONTRACT §11 台账 W2-A"接线已完成"并不矛盾——后者只指 `cui/**` 内实现了臂逻辑与单测（写面= `cui/**`，`GROUP_CONTRACT.md:274`），是"模块内实现 + CLI 可选臂"，不是产品运行路径 wired。

**① S0 真实路径**：`python -m 模块0_核适配层.u0_cui_producer`（`u0_cui_producer.py:6`，**手动**；`start_dev.py` 零命中）→ 连 `GET /api/event` SSE（`u0_cui_producer.py:66-112/320-363`）→ `producer.normalize_event` → `_finalize/_publish`（`producer.py:878/1011`）→ `<data_dir>/checkpoints.jsonl`（`adapters/fs/storage.py:72`）→ 桥 undo（`u0_http_bridge.py:6113/6945-6947`）→ `u0_gb2_endpoints.py:157/410` 投影。
- **关键**：消费端读同一 `data_dir`（`u0_gb2_endpoints.py:90-92`，env `EUREKA_CUI_DATA_DIR`），但**产品侧无自动保证 producer 的 `--data-dir/--workspace` 与之对齐**；不对齐 ⇒ 消费端读空 / undo `no_previous_turn`。

**② S2/S3 插点是否同构**：基本同构（同 producer→checkpoints.jsonl→桥 undo，换策略），但两处非对称：
- 必须走**模块 0 入口**：`u0_cui_producer.py:120-145` 的 `_maybe_strip_post_exec_write` 仅 S2/S3 active 时剥离 write content；绕开入口直接 in-process `CheckpointProducer(arm=S2)` ⇒ `after_mismatch:write` → 0 发布。
- `step:` 会被 undo 投影成额外"回合"（`u0_gb2_endpoints.py:403-414/418-420`）——**产品可见语义改变**（undo 粒度），非纯换策略。

**③ 开关/字段/迁移/可观测**：仅 CLI 参数（`u0_cui_producer.py:410-417`；无 public 配置/schema 入口）；回 S0 = 不传 flags（`producer.py:385-390`，逐字节不变）；存储无迁移；**无 U1 治理账**，仅内存 snapshot + `--report`；`arm_id/verified` 不落盘 ⇒ 产品存储无法审计臂与 verified。

**④ 语义缺口（产品侧现状）**：
| 语义 | 产品侧 |
|---|---|
| canvas | **无对应物**（bench 分析构造） |
| counted∧verified | `verified` 仅内存 `PublishResult`（`producer.py:1065-1093`）；`counted` 不存在；均不落盘（`core/checkpoint.py:384-401`） |
| durable.seq | 用于去重/缺口降级（`producer.py:82-105/565-578`），不逐点持久化 |
| window 边界 | 产品 turn = 已发布 checkpoint 窗口 `(prev seq, this seq]`，非内核回合；T1（turn↔window）未成立（`GROUP_CONTRACT.md:67`） |
| rd-trace §4 | 产品侧无 rd-trace emitter（arm_id/decision_rule/seed/propensity/bytes/counted 均缺） |

**⑤ 假接线前提（任一生效即假接线）**：
1. data_dir/workspace 未对齐 → 消费端读空（判据：真实回合后 `checkpoints.jsonl` 增记录 **且** undo 返回 applied）。
2. 事件源是 fixture/回放而非 live 真实回合。
3. 绕开模块 0 入口（strip 不生效 → after_mismatch）。
4. 期望产品存储承载 verified/counted（现状无）。
5. 把产品 checkpoint 窗当 bench 回合窗（T1 未成立 ⇒ cost/coverage 应 `UNDECIDABLE`）。
6. step checkpoint 进入用户可见 undo 粒度而产品不接受（当前无过滤）。
7. `step_counter` 跨进程归 0 复用（`producer.py:1233-1245` 只读 turn floor）。
8. 期望从产品存储还原 arm（不落盘）。

**未闭合（B2）**：S2/S3 step checkpoint 是否曾被产品消费端实际读取——**无法判定**（W8 只到 producer 产出，无 undo applied 证据）；当前 dev 栈是否曾以 `--arm S2/S3` 跑过 product producer——**无法判定**。

### §3.3 B3 · 最小可交付 MVP

**① MVP 形态**：**reduced `S2′(F=∅)` + mechanism-only**。
- 选臂：S2 固定密度 k（确定性；不选 S3 随机、不选 S0 floor、不选 S1/S4/S5）。
- 插点：`producer.py:652 _maybe_step_emit`→`strategy_arms.py:173-191 decide_s2`→`producer.py:1011 _publish`（verify `:1065-1093`）→`checkpoints.jsonl`；消费端 `cli.py:205-211/286-296` 或桥 undo。
- 开关：`u0_cui_producer.py:410-417`，默认 `strategy_enabled=False / arm=S0`；MVP 推荐 `--strategy-enabled --arm S2 --k 3`（b=0）。
- 证据：run-scoped `test_reports/f38/f38b_mvp_<UTC>/`，经唯一入口 `test_entry_adapter.py`：①产点（`step:` + arm/decision_rule + counted∧verified 逐条）；②密度按**额外点/窗口**口径；③消费端能列出；④回滚 E2E（红先证：篡改→verify FAIL，未篡改→PASS）；⑤回 S0 无漂移。
- **两周判断**：到 **CLI/守护可见** 可行（机制已接，W9 有真实回放产点；需补 MVP 证据包 + 变更档 + 一处小改）；到 **UI 可见** 需另派渲染层 owner，超出本组两周范围。

**② 硬前置不变量（不满足则 MVP 无意义）**：
| INV | 硬前置? | 当前满足性 |
|---|---|---|
| INV-F1 固定点不可被预算削减 | 是（凡称 S2 却 F=∅ = 冒充分冻结卡） | 完整 F：不满足（S1/T7）；MVP=S2′ 可，**须显式标 F=∅ + claim mechanism-only** |
| INV-P1 禁 midpoint | 是 | **满足**（仅 completed tool event，`producer.py:646-650`；全文件无 midpoint） |
| INV-B1 ρ_max = 额外点口径 | 是 | 口径定义满足；**运行期强制未落地**（`_budget_tier` 只存不用，`producer.py:416/434-437`）⇒ MVP 须补预算门或锁 k |
| INV-B3 counted⟺persisted∧verified | 是 | **机制满足**（`producer.py:1065-1093`→`core/runtime.py:2025-2073` content-hash）；文档有 size>0 漂移需复核 |
| INV-R1 回滚到最近已验证安全点 / total_loss fail-closed / session-leg partial | 是 | 实现存在（`runtime.py:1992-2023`），产品路径 E2E **未证（UNDECIDABLE）** |
| INV-R2 false_protection≤ε_fp | 是（凡称"保护"） | 冻结"假 complete"定义满足；W9 操作化 fp（0.5）≠ 冻结定义，**口径未统一须先裁** |

**③ claim 上限 = `mechanism-only`**：MVP 只证"真实路径产生稀疏点→落产品存储→可读→可回滚"；不产 `coverage@loss≥C_min` 效果结论，`d*`/T1/H/G1-product 均未定 ⇒ 不能借 `model-conditional`。

**④ 不能声称**：①策略有效/优于 S0；②稀疏点出现=九成；③bench 结果=产品效果；④完整 S2 已落地；⑤production-conditional/causal；⑥density≤ρ_max 用总点数口径 / fp≤0.01 用 W9 操作化口径；⑦cost≤B_max（单位/T1 未定）；⑧回滚已验证（MVP 前无产品证据）；⑨该臂是搜索赢家。

**⑤ 与阶段 4/5 并行**：**安全**（写面基本不相交：MVP=`producer.py`+小改+tests+`f38b_mvp`；搜索=`bench/f38b`+trace）。冻结接口：`strategy_arms` 决策 API 签名、trace §4 字段、`trigger_id` 格式、存储路径、开关名/默认值（**不冻** k/B/阈值/臂选择）。可插拔族 = `{S0,S2,S3}×k/B`；**S1/S4/S5 赢家接不上**（需新接线 episode）。合流点 = 阶段 6 G6 策略卡冻结 → 赢家设 `--arm/--k`（默认仍 off）→ 重跑 harness↔产品等价性 E1–E4 + MVP E2E → G7+H6 后才允许默认 on。

**未闭合（B3）**：消费端是否真读 step checkpoint（UNDECIDABLE，MVP 须补）；产品默认栈是否拉起 producer（未接线）；`verified` 语义漂移；`false_protection` 权威口径未裁；INV-B1 运行期强制未落地；是否含 UI 暴露。

---

## §4 最小可交付 MVP 提案（含不变量前置、claim 上限）

**MVP 定义**：`S2′ = per-k 确定性打点（无五时点 F）`，接在**现有 producer 路径**上，默认 off、可回 S0，仅到 **CLI/守护可见**。

**范围（两周）**：
1. **启用真实路径**：由 ops/守护显式拉起 `u0_cui_producer --strategy-enabled --arm S2 --k <k> --data-dir=<对齐 EUREKA_CUI_DATA_DIR> --workspace=<对齐 EUREKA_URSL_WORKSPACE>`（不新建产品通道）。
2. **一处小改（module14 写面，默认 off）**：在 `producer.py:_maybe_step_emit` 加**每窗额外点预算门**（`extra ≥ ρ_max` 即不再 emit），或在证据里锁小 k 使额外点≤1——否则 INV-B1 只是口径不是约束。
3. **证据包**（run-scoped）：产点（含 counted∧verified 逐条）、密度（额外点/窗口）、消费端读取、回滚 E2E 红先证、回 S0 无漂移；四值不压扁，缺证据不得 PASS。
4. **变更档**（rules-6 先文档后码）+ 启动方式写入 STARTUP/运维说明。

**明确前置**：走**模块 0 入口**（不可 in-process 绕开 strip）；data_dir/workspace 与消费端 env 对齐；T1 未成立时 cost/coverage 标 `UNDECIDABLE`，不硬报。

**不变量硬前置**：INV-P1（已满足）、INV-B3（机制满足，须复核 verified 语义）、INV-B1（补预算门或锁 k）、INV-R1/R2（须补产品路径回滚 E2E 与统一 false_protection 口径）、INV-F1（**显式标 F=∅**，否则不得称 S2）。

**claim 上限**：`mechanism-only`。**可交付 = 机制事实**；**不可 = 策略效果/九成/可用/causal**。

**两周内不可行**：完整含 F 的冻结策略卡（需 S1/T7）；UI 可见（需渲染层 owner）。

---

## §5 与阶段 4/5 并行推进方案与合流点

**并行方案（可立即并行，互不阻塞）**：
- 搜索线（阶段 4/5）：只动 `bench/f38b/**` + trace 采集；**不改 `cui/**` 产品臂代码**。
- MVP 线：只动 `cui/producer.py`（一处预算门）+ tests + `f38b_mvp` 证据；**不改 bench**。
- 共享面冲突点 = `cui/producer.py` / `cui/strategy_arms.py`：搜索若需新增产品臂（S4/S5/S1）会碰同文件 ⇒ 按 TSL 先协同、串行化。

**冻结接口（MVP 期不改，供搜索消费）**：`validate_config/decide_s2/decide_s3/is_strategy_active` 签名与 `ArmConfig` 字段；trace §4 字段与 `trigger_id` 格式；`checkpoints.jsonl`/ROOT 落点与消费端读取；开关名与默认值。

**合流点（何时把赢家接入）**：
1. **G6 策略卡冻结**（阶段 6）：把赢家设为 `--arm/--k` 参数，**默认仍 off**。
2. **合流必重跑**：同 trace/seed/灾点的 harness↔产品等价性四量 E1–E4 + MVP 的"消费端读 + 回滚 E2E" + 密度/假保护按统一口径重算。
3. **G7 + H6 后**才允许默认 on。
4. 若阶段 5 结论"无臂优于 S0"：MVP 仍可交付机制，**保持默认 off、不产策略 claim**（合法收口，非失败）。
5. 赢家族限定：`{S0,S2,S3}×k/B` 可直接接；**S4/S5/S1 赢家 = 新接线 episode**（先补估计器/H 或五时点 producer）。

---

## §6 必须先由人类裁决的事项（≤3）

| # | 事项 | 为什么必须人类裁 | 选项（给人类选） |
|---|---|---|---|
| **H-1** | **是否授权改模块 i / 模块 0 发一等治理边界帧**（`模块i/session/execution.py:855` 区 或 模块0 `_spawn_*`） | 跨支线共享面变更，本组无权动手（M4 闸门包） | (A) 授权一等帧（S1 语义最干净，需改共享面）；(B) 不授权，走 SSE 会话生命周期近似；(C) 不授权，走 submission ledger 近似 |
| **H-2** | **产品存储/消费端是否新增 `arm_id/verified/counted/durable.seq`** | 跨进程契约新增，属 s0601 决策；直接决定"产品 trace"是否可为真证据 | (A) 增字段（走 s0601，产品可审计臂与 verified）；(B) 不增，明确"trace 仅为 bench 证据、产品存储不承载 verified" |
| **H-3** | **MVP 验收口径与产品语义**：可见范围 + 是否允许 step checkpoint 进入 undo 投影成额外"回合" | 决定两周范围与用户可见语义，是产品取舍非执行细节 | (A) 仅 CLI/守护可见、允许 step 作额外回合；(B) 仅 CLI/守护可见、需过滤 step 不入 undo；(C) 必须 UI 可见（另派渲染层 owner，超两周） |

---

## §7 附录：缺口清单 / 工作量估算 / 未闭合项

### §7.1 缺口清单（按优先级）

| # | 缺口 | 位置 | 性质 | 归属 |
|---|---|---|---|---|
| G-1 | **无产品启动入口**（producer 手动旁挂，`start_dev` 零引用） | `u0_cui_producer.py:6`；`start_dev.py` | 接线入口缺失（**影响全部臂**） | 产品/运维集成 |
| G-2 | 产品存储不承载 arm/verified/counted/durable.seq | `core/checkpoint.py:384-401` | 可观测/证据缺口（疑 s0601） | 契约决策（H-2） |
| G-3 | S1 五时点 producer 未接 + 语义名四套未统一 | `strategy_arms.py:111-117`；`api.py:36`；`producer.py:123/501` | 功能缺口（T7） | 模块14 + 可能模块0/i（H-1） |
| G-4 | `_budget_tier` 存值不参与发射门 | `producer.py:416/434-437` | INV-B1 运行期未强制 | 模块14（MVP 小改） |
| G-5 | `decision_rule=five_tp` 常量缺失 | `strategy_arms.py:49-53` | schema 缺口 | 模块14 |
| G-6 | verified 文档漂移（size>0 vs content-hash） | `core/runtime.py:2058-2073`；W9 报告 | 口径漂移 | 复核 |
| G-7 | step checkpoint 进入 undo 成额外回合（无过滤） | `u0_gb2_endpoints.py:403-420` | 产品语义 | H-3 |
| G-8 | 消费端读 data_dir 依赖手工 env 对齐 | `u0_gb2_endpoints.py:90-92` | 假接线风险 | 产品集成 |

### §7.2 工作量估算（人-小时，量级）

| 项 | 估算 | 依据 |
|---|---|---|
| MVP（S2′ CLI/可见，含证据包+预算门+变更档） | 到 CLI 可见：约 2 周内（机制已具备；主要成本=证据包与回滚 E2E） | B3；W9 已有真实回放产点 |
| S1 五时点 producer 本体 | 16–24h | B1 §③ |
| S1 含语义统一 + 含治理 spawn 活取证 | 24–40h（3–5 人日） | B1 §③ |
| 产品存储加 arm/verified/counted（若 H-2=A） | 需 s0601 + 适配；量级另估 | 跨进程契约 |

### §7.3 未闭合项（三值，不压扁）

| # | 项 | 三值 |
|---|---|---|
| U-1 | 治理三族子会话是否进 producer 全局 SSE | **当前不可判定**（缺含治理 spawn 的 live 取证） |
| U-2 | S2/S3 step checkpoint 是否曾被产品消费端读取 | **当前不可判定** |
| U-3 | 产品默认栈是否拉起 producer | **未接线**（现状无自动入口） |
| U-4 | `false_protection` 权威口径（冻结 vs W9 操作化） | **未决**（须先裁） |
| U-5 | `verified` 语义（size>0 vs content-hash） | **文档漂移，需复核** |
| U-6 | step checkpoint 作额外回合是否可接受 | **未决**（H-3） |
| U-7 | 是否含 UI 可见 | **未决**（范围） |
| U-8 | T1（turn↔window）未成立 | **未闭合**（cost/coverage 相关结论 `UNDECIDABLE`） |

### §7.4 叶 task_id 台账（逐字，`task` 工具返回）

| 叶 | subagent_type | task_id（逐字） | 唯一写面 | 状态 |
|---|---|---|---|---|
| B1 五时点 producer 缺口 | general | `ses_de4cfa706ffe6ZZ8PHoq3fcC07` | 无（只读；结论回 group lead） | 已完成（只读交付） |
| B2 产品插点 + S0 真实形态 | general | `ses_de4cf81e6ffeO1P4stXsz9gGVI` | 无（只读） | 已完成（只读交付） |
| B3 最小可交付 MVP | general | `ses_de4cf5757ffe8QTvMa2vgPpNMU` | 无（只读） | 已完成（只读交付） |

### §7.5 写面与事实声明

- **写入**：仅本文件（`execution/E5/WIRING_FEASIBILITY_W45.md`）。
- **未写**：`modules/**`、`public/**`、`.eureka/**`、根 `AGENTS.md`、`current-note.md`、`.trae/rules/**`、`cherry/**`、`opencode/**`、他支线、组级契约/其他叶。
- **未执行**：未跑 bench/测试/trace、未启进程/端口/核/桥/Cherry、未改产品代码、未改治理模式、未改 public 契约、未出产品效果结论。
- **事实声明**：本文件为**只读可行性判断 + MVP 提案**；"设计/提案件"≠"已接线/已冻结/已跑"。所有跨支线改动（模块 i / 模块 0）均为**闸门包，须人类授权**。**不宣称闭合。**
- **行锚注意**：`模块i/session/execution.py` 存在混合换行导致 `Get-Content` 与 `Select-String` 行号漂移；本文件以 `Select-String` 结果为准（`session.created` :855；agent :826/837；session_kind :849-851），落地时须二次核验。
