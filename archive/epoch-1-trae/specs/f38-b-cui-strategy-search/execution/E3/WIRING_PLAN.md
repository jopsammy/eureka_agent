# f38-b · W1-C · S1/S2 + oracle/random 接线设计（WIRING_PLAN）

> **叶**：W1-C（执行叶；上级链显式指定为叶；不建代表、不主持协商、不裁定）。
> **唯一写面**：本文件（`execution/E3/WIRING_PLAN.md`）。**本波只写设计文档，不改任何产品代码。**
> **性质**：静态接线**设计**。**不执行实验、不跑测试、不采 trace、不启进程/端口、不改产品代码**。凡写「接地 / 接线 / 探针」处一律是**设计触点 + 判据 + 落地波次**，不是已发生动作。
> **claim 上限**：`model-conditional`（G1-product 未闭合）。**J 未冻结（待 H2）⇒ 本文件不出任何 outcome 结论**；只产设计。
> **上游权威（只读）**：`execution/GROUP_CONTRACT.md`、`PLAN.md §5 阶段7`、`leaves/L5_productization_redteam.md §2`、`test_reports/f38/rd_20261120/RD_WIRING.md`、产品代码现状（`modules/模块14_崔判官系统/cui/**` 只读勘察）。
> **消费者**：group lead（整合）；Wave 2 接线执行；人类产品化裁决。

---

## §0 召回记录（三项纪律逐节点点名；未点名 = 未召回）

> 角色 = **叶**（上级链显式指定，覆盖 G0 默认主线程锚定，按 G0 §点名锚定 #1「上级指定角色」例外）。本叶**未向下委派**；若后续被要求下派，须按 M4 §三·补重嵌召回块（叶级 ≥ TSL + lelouch），未含 = 委派无效。

| 节点 | ① 翁法罗斯之环（M4-ringofamphoreus） | ② 石心十人（TSL = cross-branch-coordination） | ③ lelouch（G0-zero-mask-meta-discipline-ritual） | 产物 / 证据落点 |
|---|---|---|---|---|
| **N0 召回 + 读入** | 我是 W1-C 执行叶（非父中层；不建代表、不主持协商、不裁定）；§一触发判定 → 本任务为分支内设计叶 | §十二边界「分支内，无跨支线共享写面、无涉争面停手」，仅作边界确认；I-1 锚点先行（GROUP_CONTRACT/PLAN/L5/RD_WIRING） | 点名锚定 #1 上级指定=叶；读 `references/leaf.md` 判闭合/接口/验收 | 本文件头部 + 本消息 |
| **N1 touchpoint 清点** | §四节点 4「供料」：只读勘察产品代码、不代他叶表态 | 卡 4 只读：证据带路径；不改他线、不背书他叶结论 | 叶 §二「可复算证据」：触点须可判 + 不自闭合 | §2 |
| **N2 W1–W6 映射** | §四节点 5：产物 = 映射 + 判据；自建判据请求独立复核 | 卡 4：逐项给判据；不可判定显式单列（I-5 沉默 ≠ 同意） | 叶 §二：完成闭合 + 逐项留证据；自建设计不自审当独立验证 | §3–§5 |
| **N3 风险 + 交回** | §四节点 6「交回」：不宣称全局闭合（G2 归主线程 closeout） | I-5：`当前不可判定` / 未闭合显式保留；I-7 各锚其锚 | 叶 §二「返回：交付物 + 证据 + 未闭合项 + 回退点」 | §4 + §6 |

> 三项均逐节点点名；未点名 = 未召回。**本叶全程无跨支线协同事项**（纯只读设计供料，不约束他方资产），故 TSL 走卡 4 只读路径，不触发停手/协商。

---

## §1 范围、边界、claim 与读入记录

| 项 | 内容 |
|---|---|
| **覆盖** | S1（固定点层 / 五时点 producer）+ S2（确定性 per-step 打点）+ 二者与 oracle/random 对照的**产品路径接线设计基底**（oracle/random 的**执行驱动**归 bench/W1-B；本叶只给**产品侧需暴露的钩子**与**接线点**）。 |
| **不覆盖** | S3/S4/S5 的**可接地部分**（受授权/估计器缺口阻断）；bench 实现（W1-B）；通道 A/红队（L5）；阈值/单位真值（H2）；结果判定（J 未冻结）。 |
| **写面** | 仅本文件。**禁写**：其他叶 / 主 MD / `modules/**`（**本波绝对不改产品代码，含 `cui/core/**`、`cui/producer.py`**）/ `public/**` / `.eureka/**` / 根 `AGENTS.md` / `.trae/rules/**` / `current-note.md` / `cherry/**` / `opencode/**` / 他支线 / `modules/模块0_*` / `test_reports/**`。 |
| **claim 上限（硬）** | `model-conditional`。本文件不宣称产品可用 / 真实九成 / causal；J 未冻结 ⇒ 不出 outcome 结论。 |
| **读入记录（四源 + 产品代码，已读原文）** | `GROUP_CONTRACT.md`（§1 H / §3 时间语义 / §5 bench↔arm / §8 写面 / §9 J）；`PLAN.md §5 阶段7 必做A`；`leaves/L5_productization_redteam.md §2`；`test_reports/f38/rd_20261120/RD_WIRING.md`；`cui/producer.py`、`cui/core/{policy,checkpoint,coverage,runtime}.py`、`cui/compat.py`、`cui/api.py`、`u0_cui_producer.py`、`tests/test_cui_producer.py`。 |

---

## §2 文件级 touchpoint 清单（核心交付 ①）

> **纪律**：全线 **Wave 2 落地项**——本波零改动。原因 = 硬红线「`cui/core/**` 本波不改 + `modules/**` 本波不改」。下列触点给到 **文件 : 符号（行锚）**，并标 **flag / 默认 / 如何回 S0 / 落地波次 / 当前阻断**。
>
> **命名消歧（承重，防接错物）**：本仓存在两个「density」，**不得混用**：
> - `cui/core/policy.py` 的 `theta.density`（`density_from_D` / `D_from_density` / `derive_D_hours`）= **RPO 派生参数**（`D_hours = D_REF_HOURS / density`，`D_REF_HOURS=0.25`），是**配置输入**，**从来不是 checkpoint 触发器**。
> - PLAN `§4.2` / `_OUTLINE §2` 的 **metric `density` = 额外点 / 窗口**（策略 P 层产出，**输出**）。
> - 「density 派生非旋钮」（P3/T4）= **metric density 由 D/策略派生、不得作调度输入**；**不等于**要用 `theta.density` 去触发打点。S2 的触发轴是 **k（tool event 计数）/ B（byte 累加）**，不是 density。

### §2.1 S1 —— 五时点固定点层 touchpoints

> **上游事实（RD_WIRING §二 / §十）：producer = idle-only；五时点「未接」**（Geass/Homura/GN-004 始末无 `record_timepoint_called=true`）。`api.py:FIVE_TIMEPOINTS=("tp1".."tp5")` 是**不透明占位名**，与语义 `{Geass始, Geass末, Homura始, Homura末, GN-004始}`（GROUP_CONTRACT §1）**尚未建立映射**——这是 S1 的首要结构缺口。

| ID | 文件 : 符号（行锚） | 变更（设计） | flag | 默认 | 回 S0 | 波次 | 当前阻断 |
|---|---|---|---|---|---|---|---|
| **T1.1** | `cui/producer.py` : `normalize_event`（L118） | 增 `kind=="timepoint"` 分支：识别治理边界事件（Geass/Homura/GN-004 始末）并归一为 `timepoint=<semantic-name>`；**不改**现有 idle/tool/other 语义 | `--sparse-enabled` | off（仅 idle） | off ⇒ 该分支不激活，事件仍走 `other` | Wave 2 | **not_wired**：U0 事件流是否已投递三族边界帧未证（T7） |
| **T1.2** | `cui/producer.py` : `CheckpointProducer.feed`（L415） | 增 `kind=="timepoint"` → 调 `_finalize(buf, reason="timepoint:<name>")`（或复用 `runtime.checkpoint(trigger_id=<name>)`，见 T1.5） | 同上 | off | off ⇒ 无 timepoint 分支 | Wave 2 | 同上 |
| **T1.3** | `cui/producer.py` : `PublishResult`（L245）/ `snapshot`（L373） | **加只读探针** `record_timepoint_called: bool`（仅供证据/红队核验，T7 修正项），`snapshot()["sessions"][sid]` 暴露 | 无（探针常驻只读） | 恒 false（S0） | 关闭 timepoint 分支 ⇒ 恒 false，零行为变化 | Wave 2 | 探针未接即 S1 不可判（RD_WIRING §十-1） |
| **T1.4** | `cui/api.py` : `FIVE_TIMEPOINTS`（L36） | 增**语义名映射**（`tp1..tp5` ↔ `{Geass始,…}`）或改为语义常量；**须与 producer 归一一致** | 无 | 保留旧占位（向后兼容） | 关闭策略层 ⇒ 不消费映射 | Wave 2 | 语义映射未定；若改公共可见结构 ⇒ **走 s0601** |
| **T1.5** | `cui/compat.py` : `TrackARuntime.record_timepoint`（L246） | **复用为参考实现**：其语义 = `runtime.checkpoint(trigger_id=timepoint, coverage=coverage)`；producer 的 timepoint 发布应与其等价（**不重写核心**） | 无 | — | — | Wave 2（只作对齐基准） | 该 facade 当前**无生产者调用**（RD_WIRING 未列） |
| **T1.6** | `cui/core/checkpoint.py` : `CheckpointPublisher.publish`（L191）/ `_build_record`（L371） | `trigger_id` 已 opaque 支持任意串（**无需改**）；若 retention 需「固定点不可回收」⇒ 增 `five_timepoint` marker（对齐 `FIVE_TIMEPOINT_LEGACY_KEY` L20 / `retention.py` L211 读口） | 无 | 不写 marker（现状） | — | Wave 2 | **core 本波零改动**；marker 写入属 core 变更 |
| **T1.7** | `u0_cui_producer.py` : `_build_parser`（L370）/ `_consume`（L127） | 增 timepoint 订阅/参数（`--arm S1`、`--timepoint-source`）；`_feed_frame` 已 `producer.feed(raw)`，只要 producer 识别即通 | `--arm` | `S0` | `--arm S0` ⇒ 今日行为 | Wave 2 | 入口未接 |

> **S1 基线开销口径**：固定点层 = 额外投机点 0（GROUP_CONTRACT §5 / `_OUTLINE §2`），但计入 baseline；与 S0 idle 打点须在**同 trace 折算**（否则 coverage/cost 口径错位）——设计上要求 T1.2 明确「timepoint 与 idle 是否互斥或叠加」。

### §2.2 S2 —— 确定性 per-step 打点 touchpoints

> **上游事实**：producer 现仅在 `idle` 调 `_finalize`（`feed` L434-435）；`_observe_tool`（L482）只累积变更不发布。S2 = 每 k tool event / 每 B bytes 触发发布（**决策事件仅 tool/window，禁中点**，GROUP_CONTRACT §3）。`counted ⟺ persisted ∧ verified`（INV-B3 / trace schema `counted/verified`）需 verify 步。

| ID | 文件 : 符号（行锚） | 变更（设计） | flag | 默认 | 回 S0 | 波次 | 当前阻断 |
|---|---|---|---|---|---|---|---|
| **T2.1** | `cui/producer.py` : `_observe_tool`（L482）/ `feed`（L415） | 在 `status=="completed"` 且成功登记变更后，累计 `tool_events_since_cp`、`bytes_since_cp`；命中 `%k==0` 或 `>=B` ⇒ 调 `_finalize(reason="step:<n>")` | `--arm S2` + `--k` + `--B` | off / 不触发 | `--arm S0` ⇒ 不进入 step 分支 | Wave 2 | not_wired（S2 无实现） |
| **T2.2** | `cui/producer.py` : `CheckpointProducer.__init__`（L322） | 增构造参数 `k: int`、`B_bytes: int`、`budget_tier: float`、`arm: str`；**纯注入、不改数据流** | 同 T2.1 | `arm="S0"`、`tier=0.0` | 传 S0 ⇒ 折旧路径 | Wave 2 | 同上 |
| **T2.3** | `cui/producer.py` : `_finalize`（L692） | `trigger_id` 现固定 `"turn:<sid>:<n>"`；S2 需可区分 step 触发（如 `"step:<sid>:<n>"`），**仍 opaque 合法**（checkpoint.py 不枚举）。turn_counter 语义须在 snapshot 区分 | 无 | 保持 `turn:` | — | Wave 2 | 语义扩展；不得破坏 S0 `turn:` 回归 |
| **T2.4** | `cui/producer.py` : `_publish`（L766） | 增 **verify 回读**（发布后核对写集哈希）→ `PublishResult.verified`；`counted⟺persisted∧verified` 由 trace 层断言 | 无 | 现状不 verify | — | Wave 2 | `verified` 现无字段（RD_WIRING trace 需外部补） |
| **T2.5** | `cui/core/policy.py` : `clamp`（L28）/ `derive_D_hours`（L171） | **S2 触发轴用 k/B，不用 density**；预算上限 `ρ_max` 属 metric 断言（bench trace 层），**core 不新增 density→checkpoint 路径**（P3 / §2.2-2 判据） | 无 | — | — | **不改（护栏）** | 反证：若新增 density→checkpoint 触发 = 回阶段 1/2 |
| **T2.6** | `cui/core/coverage.py` : `classify_coverage`（L34） | S2 窗口 coverage 复用现有三水位（**无需改**）；`bash_present`/`scope_breach` 语义保持 | 无 | — | — | **不改** | core 本波零改动 |
| **T2.7** | `u0_cui_producer.py` : `_build_parser`（L370） | 加 `--k`/`--B`/`--budget-tier` 参数并透传构造 | 同 T2.1 | 不启用 | `--arm S0` | Wave 2 | 入口未接 |

> **S2 资源/越界**：per-step 会放大 checkpoint 数；设计护栏 = `budget_tier` **clamp 到 `ρ_max`**（超限 clamp + 告警，不静默超发，INV-B1/§5 红队 R5）；单实例不得无界。k/B 真值待 H2（P-5 `k`）。

### §2.3 density「派生非旋钮」touchpoints（护栏，非新功能）

| ID | 文件 : 符号（行锚） | 设计立场 | 判据 |
|---|---|---|---|
| **T3.1** | `cui/core/policy.py` : `derive_D_hours`（L171）/ `density_from_D`（L41） | **保持不变**：metric density 为输出，不新增调度入口 | 静态反证：全仓无 `density → checkpoint()` 触发路径（Grep 断言） |
| **T3.2** | trace 层（bench，W1-B）/ 产品 trace | `density = extra_points / windows`，由 k/B(+固定点) 结果**派生**并断言 `≤ρ_max` | 读回 density 为派生值，非输入回填 |

### §2.4 S3 / S4 / S5 touchpoints（条件 / 阻断；只登记不设计可接）

| 臂 | 设计触点（若解锁） | 当前阻断（硬） |
|---|---|---|
| **S3**（同密度随机 + propensity） | T2.1/2.2 + 随机决策函数（`arm="S3"`）+ trace `propensity` 记录（现恒 `null`，GROUP_CONTRACT §4） | **BLOCKED（授权缺口）**：H3 未授权随机化；且依赖 S2 先接地 |
| **S4**（固定点 + `q>τ` 硬预算） | `estimate_q` 消费者 + horizon `H`：需新增估计器 + 消费点 | **当前不可判定**：全仓 `estimate_q` **零引用**（已 Grep 证实），无消费者、无 horizon（RD_WIRING §十 / PLAN §4.1 S4 `not_wired`） |
| **S5**（`π(q,budget,cost)` 混合） | S4 + 混合策略 | 第二代/后置；建在 S4 之上，S4 不接则不可设计可接地部分 |

### §2.5 Feature flag 矩阵（默认 off / 可回 S0）

| 开关 | 作用 | 默认 | 落位（设计） | 回 S0 |
|---|---|---|---|---|
| `cui.sparse_strategy.enabled` | 总开关：冻结策略 vs S0 idle | **off** | 产品配置；若入公共 schema ⇒ `public/config_template/` 走 **s0601**；生产者本地可先走 CLI/env（非契约） | false ⇒ 完全 S0 idle-only，零行为变化 |
| `cui.strategy.arm` | 臂 S0/S1/S2/…（仅冻结卡允许） | `S0` | 同上 | `S0` ⇒ 折旧路径 |
| `cui.budget.tier` | 预算档 0 / 0.25 / 0.5 / 1.0 | `0` | 同上（`ρ_max=1.0` 上限，占位待 H2） | `0` ⇒ 无额外点 |
| `cui.q.enabled` | estimate_q 消费者（S4/S5） | **off** | 同上 | off ⇒ S4 不启用 |
| `--k` / `--B`（S2） | 每 k tool event / 每 B bytes | 未设（不触发） | 生产者 CLI（本地参数，非公共契约） | 不设 ⇒ 不触发 |

> **flag 纪律（冻结参照 GROUP_CONTRACT §8 / L5 §2.3）**：默认全 off = 零行为变化；非法组合（如 `arm=S4` 且 `q.enabled=off`）⇒ **拒绝启动 + 可行动理由**（对齐「拒绝必须带理由」）；**不得**在未过 G7 前把 flag 默认置 on。

### §2.6 回退 / kill switch（设计）

| 层 | 动作 | 可验判据 |
|---|---|---|
| L0 配置 | `enabled=false` 或 `--arm S0` | 回归：与接线前**同 trace 逐字一致**（S0 回归基线 = `tests/test_cui_producer.py` T1–T6 + E2E 全绿） |
| L1 臂 | `arm` 回 `S0` | 同上 |
| L2 契约 | 若跨进程字段新增（如 `record_timepoint_called` 出口）⇒ 走 s0601，失败回阶段 6（`_OUTLINE §9 边 f`） | 契约版本元组哈希不变 |
| kill switch | 运行期关策略层、恢复 S0；**须落账告警**、不得静默降级 | 告警可观测 + 无副作用 |

---

## §3 与 `PLAN §5 阶段7 前置 W1–W6` 逐项映射（核心交付 ②）

> **编号口径说明**：本表按**委派任务给定**的 W1–W6 命名（五时点 / density 派生 / estimate_q / 逐臂 / G6 / 成本门）。`L5 §2.11` 对同一组前置采用**另一套编号**（W1=G6冻结、W2=选定臂、W3=五时点、W4=estimate_q、W5=成本门、W6=s0601）；两套**语义集相同**，本叶按任务命名并在此交叉标注，避免歧义。

| 任务 W# | 前置项 | 本叶设计触点（§2） | 三值（现状） | 解锁条件 |
|---|---|---|---|---|
| **W1** | 五时点 producer | T1.1–T1.7（producer 归一/feed/探针 + api 映射 + 入口） | **BLOCKED(not_wired)**（T7） | U0 三族边界帧可投递 + `record_timepoint_called` 探针可观测 |
| **W2** | density 派生非旋钮 | T3.1–T3.2（护栏；core 零改） | **护栏成立（设计层）** | 静态反证「无 density→checkpoint」持续成立 |
| **W3** | estimate_q 补 H（+成熟/删失/漂移） | §2.4 S4 行 | **当前不可判定**（`estimate_q` 零引用） | 增估计器 + horizon `H` + 消费者 + 校准（L3 §5） |
| **W4** | 逐臂接线（S1/S2 可设计；S3 条件；S4 阻断；S5 后置） | T1.*（S1）、T2.*（S2）、§2.4（S3–S5） | S0 wired；S1/S2 **not_wired**；S3 BLOCKED；S4 不可判定 | 各臂触点落地 + 探针可观测 +（S3）H3 授权 |
| **W5** | G6 冻结（策略卡 + 一致性契约） | 前置门：flag 未过 G6 拒绝启动（§2.5） | **未闭合**（待 L4/阶段 6） | G6 通过（先于任何接线落地校验） |
| **W6** | 成本门口径（bytes/window vs turn + T1） | T2.4（verify/bytes）+ §2.6 L2 | **当前不可裁定**（T1 未定） | T1 成立或人类显式封顶；`B_max` 单位 H2 裁 |

> **oracle / random 对照定位**：oracle（阳性）/random（阴性）的**执行与配对**属 bench（W1-B，GROUP_CONTRACT §5）；本叶只保证**产品侧暴露** S0/S1/S2 的确定性决策序列（T1.3/T2.3 的可观测 trigger），使 bench 能以**同 trace/seed/灾点**驱动并对齐。产品**不实现** oracle/random 臂本身（它们是实验对照，非产品臂）。

---

## §4 风险与不可行点（核心交付 ③）

| # | 风险 / 不可行点 | 性质 | 处置 |
|---|---|---|---|
| R1 | **五时点 producer 未接（T7 not_wired）** | **不可本波落地** | S1 只能**设计**；活体打点部分标 `Wave 2 待批项`；不可把 idle 冒充五时点 |
| R2 | **`FIVE_TIMEPOINTS=("tp1".."tp5")` 与语义名未映射** | 结构缺口 | T1.4 须先定映射；若改公共可见结构 ⇒ s0601；未定前 S1 语义不可判 |
| R3 | **`estimate_q` 全仓零引用、无 horizon** | **不可接（S4）** | §2.4 S4 标 `当前不可判定`；Wave 2 之后（需估计器投资 + 校准） |
| R4 | **`cui/core/**` 本波不改** | 硬约束 | 所有 core 触点（T1.6/T2.5/T2.6）写为「**Wave 2 落地项**」；本波零改动 |
| R5 | **「density」双义混淆**（`theta.density` RPO 参数 vs metric density 额外点/窗口） | 语义陷阱 | §2 消歧：S2 触发轴 = k/B；density 仅输出断言；**严禁**把 `theta.density` 当触发器 |
| R6 | **S2 放大 checkpoint 数 → 越 `ρ_max` / 无界** | 资源/预算逃逸 | `budget_tier` clamp + 告警（INV-B1/红队 R5）；单实例有界；k/B 真值待 H2 |
| R7 | **`counted⟺persisted∧verified` 缺 `verified` 字段** | 证据缺口 | T2.4 增 verify 回读；未加前 trace `verified` 只能外部补，**不得**把未 verify 计为安全点 |
| R8 | **成本门 `B_max` 单位 + T1 未定** | 当前不可裁定 | W6 标 `当前不可裁定`；成本验收只能给「量级 + 待裁定」，不得写 PASS |
| R9 | **S3 随机化未授权（H3 off）** | BLOCKED | 无授权 ⇒ 拒绝 `arm=S3`；propensity 恒 null ⇒ 不进覆盖轴 / 无 causal |
| R10 | **本波无产品代码改动**（事实声明） | 边界 | 本文件为设计；任何「已接/已冻结/已跑」均不得冒充 |
| R11 | **J 未冻结（待 H2）** | 硬红线 | 本文件**不出任何 outcome 结论**；只产设计 |

---

## §5 执行期验收点（核心交付 ④；每触点落地后如何机判）

> **纪律**：红先证（RED 期望 `AssertionError` / GREEN 期望通过，两跑成立才判据非恒真，`rules-MDLT §五.1`）；唯一入口 `test_reports/_harness/test_entry_adapter.py`（直跑不构成证据）；证据 run-scoped 唯一目录。**本节为设计判据**，非已执行。

| 触点 | 机判（落地后） | RED 反证 |
|---|---|---|
| **T1.1** `normalize_event` timepoint | 喂合成 Geass-始帧 → 归一 `kind=="timepoint"`,`timepoint=="Geass始"`；喂 idle 仍 `kind=="idle"` | 移除 timepoint 分支 ⇒ Geass 帧退化为 `other`（断言失败） |
| **T1.2/T1.3** producer timepoint + 探针 | timepoint 帧 ⇒ `PublishResult.trigger_id==<name>` 且 `snapshot.record_timepoint_called==true`；idle ⇒ false | idle-only 冒充 ⇒ `record_timepoint_called==false` 时判 S1 未接 |
| **T1.4** 语义映射 | `FIVE_TIMEPOINTS` ↔ 语义名双向映射表存在且一致 | 占位名未映射 ⇒ 映射断言失败 |
| **T2.1** per-step 触发 | 喂 N 个 completed 写事件，`k` 命中 ⇒ 恰 `floor(N/k)` 个 step checkpoint；不越 `ρ_max` | 不触发 ⇒ 计数 0（期望非 0） |
| **T2.4** counted⟺persisted∧verified | trace `counted == persisted && verified` 恒成立 | 伪造 `counted=true` 而 `verified=false` ⇒ 必须 FAIL（检出假保护） |
| **T2.5/T3.1** density 非旋钮 | 静态 Grep：无 `density → checkpoint()` 调用链 | 人为加 density 触发 ⇒ 静态断言红 |
| **T2.7** 预算 clamp | `tier>ρ_max` ⇒ clamp + 告警，读回 density ≤ ρ_max | 静默超发 ⇒ 读回 > ρ_max 判 FAIL |
| **S0 回归** | `tests/test_cui_producer.py` T1–T6 + E2E 全绿（arm=S0/flag off） | 接线后 S0 行为漂移 ⇒ 回归红 |
| **S3** | 无 H3 ⇒ `arm=S3` 拒绝启动（`BLOCKED`，带理由） | 未授权却启动 ⇒ 判违规 |
| **S4** | `estimate_q` 仍零引用 ⇒ `arm=S4` 拒接 / `UNDECIDABLE` | 无 consumer 却宣称 S4 可接 ⇒ 判红 |
| **W5** | 未过 G6 ⇒ flag 拒绝启动（策略卡 hash 未冻结） | 未冻结卡上线 ⇒ 拒绝失败判红 |
| **W6** | T1 未定 ⇒ cost 判 `UNDECIDABLE`（不得 PASS） | 把不可裁定写成 PASS ⇒ 红线 |

---

## §6 三段交接 + 未闭合项（三值）

**三段交接**：

- **(1) 工程过程**：N0 召回 + 四源读入 → N1 产品代码只读勘察（producer/core/compat/api/entry/test）→ N2 触点清点 §2 + W1–W6 映射 §3 → N3 风险 §4 + 验收点 §5 + 收口 §6。
- **(2) 交接状态**：**已闭合（本叶设计交付）**；未闭合项见下（均为上游/阶段6/H2/授权/执行期待解，非本叶可闭合）。
- **(3) 最终结果**：产出 §2 文件级触点 / §3 W1–W6 映射 / §4 风险与不可行点 / §5 执行期验收判据；claim 上限 `model-conditional`，**不宣称全局闭合、不宣称产品可用/九成、不出 outcome 结论**，交 group lead 整合。

**未闭合项（三值，不得空值冒充）**：

| # | 项 | 三值 | 解锁条件 |
|---|---|---|---|
| 1 | S1 五时点 producer 接地 | **BLOCKED(not_wired)** | U0 三族边界帧 + 探针（T7） |
| 2 | S1 语义名映射（tp1..tp5↔Geass/Homura/GN-004） | **未闭合** | H1/契约确认；若改公共结构走 s0601 |
| 3 | S2 per-step 接地 | **BLOCKED(not_wired)** | T2.1–T2.4 落地 + k/B 真值（H2） |
| 4 | `verified` 字段 / counted 语义 | **未闭合** | T2.4 verify 回读 |
| 5 | S3 随机化 | **BLOCKED（H3 未授权）** | H3 授权 + S2 先接地 |
| 6 | S4 estimate_q / horizon | **当前不可判定** | 估计器 + H + 校准 |
| 7 | S5 混合策略 | **未闭合（后置）** | S4 先成立 |
| 8 | G6 冻结（W5） | **未闭合** | L4/阶段 6 冻结 |
| 9 | 成本门口径（W6） | **当前不可裁定** | T1 成立或人类封顶；`B_max` 单位 H2 |
| 10 | flag 落位（公共 schema 与否） | **未定** | 若入公共契约 ⇒ s0601 |
| 11 | oracle/random 产品侧钩子 | **benched（归 W1-B）** | bench 驱动契约（GROUP_CONTRACT §5） |

---

## §7 写面合规与事实声明

- **写入**：仅 `execution/E3/WIRING_PLAN.md`（本文件）。
- **未写**：其他叶 / 主 MD / `modules/**`（**含 `cui/core/**`、`cui/producer.py` 零改动**）/ `public/**` / `.eureka/**` / 根 `AGENTS.md` / `.trae/rules/**` / `current-note.md` / `cherry/**` / `opencode/**` / 他支线 / `modules/模块0_*` / `test_reports/**`。
- **未执行**：未跑实验/测试、未采 trace、未启进程/端口、未改产品代码、未改治理模式、未改 public 契约、未出 outcome 结论。
- **事实声明**：本文件为**接线设计**；所有触点为「Wave 2 落地项」，**本波零产品代码改动**；「已写设计」≠「已接线/已冻结/已跑」。
