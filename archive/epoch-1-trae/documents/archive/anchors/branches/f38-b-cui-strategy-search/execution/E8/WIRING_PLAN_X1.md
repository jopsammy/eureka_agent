# E8 · WIRING_PLAN_X1 — 第一代策略卡 X₁ 产品化最小接线计划（阶段 7 前置）

> 支线：W56 组级（中层）→ 叶2 · WIRING_PLAN。claim：**model-conditional**（v3 耦合 latent-risk 崩溃模型 `rho=0.5`，三档 hazard；X₁ 数字全部继承 W55，不推真实世界、不宣称产品可用、不宣称 causal、不宣称闭合）。三值标注，不伪绿。
> 召回（每节点）：`G0-zero-mask-meta-discipline-ritual`（G0，已加载并读过 `references/leaf.md`）· `M4-ringofamphoreus`（本支线执行面可写；产品代码只读；涉模块0/模块14 改动返回闸门包）· `cross-branch-coordination`（TSL：共享面只读、不重启核桥、不起实例）。
> 本文件仅写"计划"，**不是"接线已可用"**；本叶不做组级收口、不宣称整体闭合。
> 数字来源：`execution/E8/SPARSITY_LIMIT_W55.md`、本目录 `GROUP_CONTRACT.md` §1/§2；产品侧证据为代码原文（行号见下），**未做真实磁盘落盘实测**的部分一律标"当前不可判定 / 需实测"。

---

## §1 现状（核实到的文件行号 / 证据；区分"已证实"与"当前不可判定"）

### 1.1 手动旁挂、默认 S0/off —— **已证实**
- `modules/模块0_核适配层/u0_cui_producer.py:6-11`：入口为 `python -m 模块0_核适配层.u0_cui_producer`，docstring 明写"不写 `start_dev.py`"。
- `start_dev.py` 对 `u0_cui_producer` / `cui` **零引用**（`Select-String -Path start_dev.py` 返回空，无命中）⇒ 从未被产品栈自动拉起。
- 默认值：`u0_cui_producer.py:432-435`（`--strategy-enabled` `default=False`；`--arm` `default="S0"`，`choices=["S0","S2","S3"]`）；`cui/producer.py:385-390` ctor 默认 `strategy_enabled=False, arm=S0`；`cui/strategy_arms.py:90-97` `validate_config` 默认同。⇒ 产品默认 **S0 / off（byte-for-byte 不变）**。

### 1.2 `PublishResult` 携带 arm 元数据 —— **已证实**
- `cui/producer.py:250-268`：`PublishResult` 含 `arm_id`(262) / `decision_rule`(263) / `seed`(264) / `propensity`(265) / `verified`(268)。
- `to_dict` 落这些字段：`producer.py:296-302`；`_publish` 赋值：`producer.py:1088-1092`（`verified` 来自 `runtime.verify`，`producer.py:1069-1077`）。
- `counted` **不是独立字段**：仅 `producer.py:266-268` 注释声明不变量 `counted ⟺ persisted ∧ verified`；代码中无 `counted` 字段。

### 1.3 产品持久化记录**不含** arm 元数据 —— **已证实（静态代码路径）／落盘实测未做**
- 关键链路：`producer._publish` 调 `runtime.checkpoint(trigger_id=trigger, coverage=coverage)` **只传两项**（`producer.py:1060`）→ `runtime._checkpoint_locked` 调 `self._publisher.publish(... trigger_id/coverage/session_id/parents/supersedes/branch ...)`（`core/runtime.py:1174-1184`）→ `PublishOutcome.record` 由 `core/checkpoint.py::_build_record` 生成。
- `_build_record` 字段白名单：`v/kind/seq/root/parent_root/parents/supersedes/branch_id/manifest_oid/coverage/trigger/session_id/generation/total_bytes/total_entries/ts`（`core/checkpoint.py:384-400`）+ marker 字段 `receipt_id/open_branch/keep_class/keep_classes/quarantine/undo_key`（`checkpoint.py:404-406`）。**无 `arm_id/decision_rule/seed/propensity/verified/counted`**。
- 存储 adapter 是 `dict(record)` 透传：fs `publish_checkpoint`（`adapters/fs/storage.py:235-264`）与 sqlite `publish_checkpoint`（`adapters/sqlite/storage.py:708-742`）均只加 `seq/digest`。⇒ 上游不传即不存在。
- 结论：**arm 元数据只活在内存 `PublishResult` + `_history` + `--report` JSON**，不落 checkpoint 存储。`verified` 是否真为 True 的真实落盘记录**未实测**（如需坐实须读真实 `<data-dir>/checkpoints.jsonl` 或 `cui.db`，本叶未做）。
- ⇒ "产品存储是否真的持久化 verified/counted/arm_id" = **否（代码路径已证）**；"现存真实数据目录里是否已有" = **当前不可判定 / 需实测**。

### 1.4 存储后端被硬编码为 fs —— **已证实**
- `producer.py:1147` `_new_runtime` 固定 `backend="fs"`；`_read_turn_floor` 读 `<data_dir>/checkpoints.jsonl`（`producer.py:1218-1248`）。⇒ 当前 producer 路径**走不到 sqlite adapter**（sqlite 存在但未被此入口使用）。

### 1.5 `verified` 仅 fs 分支可得 —— **已证实**
- `core/runtime.py:2025-2028` `verify()` 先 `self._require_fs_branch("verify")`；非 fs 分支会抛，被 `producer.py:1076-1077` 吞成 `verified=False`。⇒ 若未来切 sqlite，`verified` 语义不可建立 ⇒ `counted` 不可成立。

### 1.6 X₁（结构间距表）**不是现有产品臂** —— **已证实**
- `strategy_arms.py:39-43` 仅 `S0/S1/S2/S3`；`S1` 硬拒（`111-117`）；`S2`=per-k/bytes 确定性（`173-191`）；`S3`=同密度 Bernoulli 随机（`194-207`）。**没有任何"按 (d,α) 间距表放点"的臂**。
- 离线 DP 能力只存在于 bench：`bench/f38b/v2/w54/instrument.py`（`spacing_place`）+ `w55/strategies.py:61-63` `spacing_blind_place(n,k,d)`；**仓库中无持久化间距表产物**（本目录仅 `SPARSITY_LIMIT_W55.md`/`STRATEGY_CARD_X1.md`/`X_FRONTIER_W54.md`，无 `.json` 表）。

### 1.7 核步口径存在潜在失真 —— **已证实（代码），影响面待 §4 判定**
- bench 冻结口径：核步 = **每个 `tool_event`**（`SPARSITY_LIMIT_W55.md:9`；`w55/params.py:11-13`）。
- 产品计数器 `tool_events_since_cp` **只在"已完成的可逆写"时 +1**（`producer.py:649,666`；非写/只读/bah 在 `_register_completed` 前 return None，`producer.py:786-833,602-610`）。⇒ 产品核步 ⊂ bench 核步，**两口径不等价**；密度分母天然可能不同。**当前不可判定**其真实偏差量（需实测回放）。

### 1.8 回合边界额外打点 —— **已证实（代码），对 X₁ 密度影响待裁**
- 产品在 `session.idle / session.terminal` 关闭窗口并发布 turn checkpoint（`producer.py:520-533,878-1000`），S0 即靠此打点；X₁ 若只按步计数放点，这些 turn 打点是**表外多余点**，会抬高密度、破坏"同策略"。

---

## §2 最小接线路径（6 动作，逐动作写清）

> 总纲：X₁ 需要**一个新的表驱动臂**（建议 `arm="X1"` 或独立 `--strategy x1`），**不改 S0/S2/S3 现有语义**；默认仍 off/S0。下列 6 动作是"最小但诚实"的路径，涉及产品代码（模块0 / 模块14）**均需人类授权**，本文件不改代码。

### ① d/α 从哪来（配置 / 滑块，谁写谁读）
- 来源：**外部配置**（建议 `<data-dir>/x1_config.json` 或 producer CLI `--x1-d/--x1-alpha`；**不落 `public/`**、不进 public schema）。写者 = 人类/ops；读者 = `u0_cui_producer` 启动时读一次并透传 `CheckpointProducer`。
- 取值域严格限定 `d ∈ {1,2,3,5,10}`、`α ∈ {0.01,0.05,0.10}`（`w55/params.py:31-32`）；域外 **BLOCKED（不静默 clamp）**。注意 `RHO_MAX=1.0` 是占位、**不是** d/α 的来源（`strategy_arms.py:45-47`）。
- 校验：`d/α` 与所加载表条目的 `(d,α)` 必须逐字匹配，否则 BLOCKED。

### ② 间距表怎么加载（离线产物格式、版本、校验）
- 现状：**无表产物**（§1.6）。需新增离线生成器（复用 `w55/strategies.py::spacing_blind_place` / `w54.instrument.spacing_place`，**只读**）产出表。
- 建议格式（JSON）：`{schema_version, generator, built_at, n_ref, z:1.95996, entries:[{d, alpha, k, density, positions:[int], gaps:[int]}], checksum_sha256}`；`n_ref=128`（W55 画布）。
- 加载校验：`schema_version` 命中 → `checksum` 命中 → `positions` 单调、末位 ≤ n → 每个 `gap ≤ d+1` → `density` 落在 `[(1−α)/(d+1), 1/(d+1)]` 带内（W55 §2）→ `k` 与 `positions` 长度一致。任一失败 = BLOCKED。
- 版本锚点：表文件须记录生成所用的 W55 结果目录（`test_reports/f38/f38b_w55_*`），换表 = 换版本 = 重新校验。
- **未闭合设计点（当前不可判定）**：表按 `n=128` 生成，产品会话长度 `n` 未知。落地必须二选一并验证：(a) 从 `gaps` 提取**周期性 stride 模板**按任意 n 平铺（需证明任意 n 仍保 `P(L≤d)≥1−α`）；(b) 在线重算 DP（CPU 成本待评估）。未验证前此点 **UNDECIDABLE**，不得当作已可接线。

### ③ 在哪个时点触发打点（核步计数 / 回合窗口 / 首末边界）
- 计数口径须先统一（§1.7）：X₁ 模式建议以**与 bench 等价的核步**计数（= 每个 `tool_event`，含只读/非写），**不复用** `tool_events_since_cp` 的"仅可逆写"语义（或为其设独立 `x1_core_step`，避免污染 S2/S3）。
- 触发：`core_step_index ∈ positions` 时发 `step:` checkpoint（沿用 `STEP_TRIGGER_PREFIX`，`producer.py:49,931-935`）。
- 首个打点：以表内最小 position 为准（若表含 0，则定义 0 是否为"会话起点基线"须显式写明，避免与"首变更前无 after"冲突）。
- 末步边界：**不强制**补齐表外末点；**turn 关闭打点**（§1.8）在 X₁ 模式下须显式决策——建议 `no-op` 或"仅当该步命中表位置才发"，否则表外点污染密度。**该决策属结构级取舍 → 返回组级/人类裁决，本叶不擅定。**

### ④ 落到哪个存储（fs/sqlite，字段 arm_id/decision_rule/verified/counted 语义）
- 当前路径 = **fs**（§1.4）。要让 X₁ 可审计，必须在持久化记录中**新增** `arm_id="X1"` / `decision_rule="structural_spacing_table"`（新常量）/ `verified`（fs 下 `runtime.verify` 结果）/ `seed`（X₁ 无常量随机，写 0）。`counted` **仍为不变量**（`persisted ∧ verified`），不新增存储列，读取方派生。
- 两种实现：
  - (A) 正规：在 `core/checkpoint.py::_build_record` 白名单 + `core/runtime.py` 透传新增 arm 字段（模块14 核心改动，授权 + 回归；digest 会随之变化，旧记录缺字段须按 `arm_id="S0"/verified=unknown` 兼容读）。
  - (B) 旁路：producer 另写 `audit.jsonl`（不改 core），但此时"官方 checkpoint 记录"仍缺字段 ⇒ **不能**声称存储已持久化 arm 元数据。
- 推荐 (A) 作单一真相源；(B) 仅作过渡。**是否把持久化 checkpoint 记录字段升格为"公共契约"→ 若是则需走 s0601（`public/schema/`）；否则视为模块14 内部记录（无需 s0601，但仍需产品代码授权）。此为需人类裁决点。**

### ⑤ 如何观测（密度、保护代理；指标口径与 W55 一致）
- 密度：`#checkpoints / #核步`（分母 = §3 统一定义后的核步；与 `SPARSITY_LIMIT_W55.md:9` 同式）。
- 保护：滚动/会话级 `P(L≤d)` 的 **Wilson 下界**（`Z95=1.959964`，`w55/params.py:36`），达标 = `wilson_lb ≥ 1−α`；`L` 定义 = 崩溃核步 − 最近含自身更早打点核步（无则回退会话起点，W55 §0）。
- 观测面：producer `snapshot()/history`（`producer.py:455-481`，含 `arm/step_counter/tool_events_since_cp`）+ `--report` JSON + 持久化记录（含 §④ 字段）。**保护 Wilson LB 属 bench 侧计算**：把产品真实 trace 回灌 `w55` 器械复算，产品侧只提供密度与 gap 分布，不自行宣称保护。
- 成本代理：打点数、存储字节/点、单次 emit 墙钟、总时延（见 §4 第三量）。

### ⑥ 如何回退（默认 off/S0，触发条件与幂等）
- 默认关：不传 flags / `strategy_enabled=False` / `arm=S0` ⇒ `producer.py:385-390` **byte-for-byte S0**；不删旧记录、不迁移数据（S0 读方忽略缺失 arm 字段）。
- 回退触发（任一命中即回 S0）：表 checksum/schema 不符；`d/α` 域外；滚动 `wilson_lb < 1−α`；密度越出 §4 容差；连续 verify 失败；存储写错误率超阈。
- 幂等：X₁ 为**确定性表驱动**（无 RNG），同 `(d,α,n,表版本)` 必得同 positions；回退后再开启，`_read_turn_floor`（`producer.py:1218-1248`）保证 turn 号不重放；step 计数重置语义须显式定义（避免与既有 `step_counter` 冲突）。

---

## §3 文件级 touch list（**不改代码，只列计划**）

| # | 路径 | 改动性质 | 风险 | 是否需人类授权 |
|---|---|---|---|---|
| T1 | `modules/模块0_核适配层/u0_cui_producer.py` | 新增参数（`--strategy x1`/`--x1-d`/`--x1-alpha`/`--x1-table`）+ 透传 | 模块0 入口；须保证默认 off/S0 字节不变 | **需**（模块0 → 返回闸门包） |
| T2 | `modules/模块14_崔判官系统/cui/strategy_arms.py` | 新增 `X1` 臂 + 表驱动决策函数 + 新常量 `DECISION_RULE_*` | 触碰冻结臂枚举；须不改 S0/S2/S3 语义 | **需**（模块14 产品代码） |
| T3 | `modules/模块14_崔判官系统/cui/producer.py` | 新增表加载调用 + 独立核步计数 + X₁ 模式下 turn-close 处置 | 计数器口径若共享会波及 S2/S3；须保证 S0 不变 | **需**（模块14 产品代码） |
| T4 | `modules/模块14_崔判官系统/cui/core/checkpoint.py` | 改一行级：`_build_record` 白名单新增 `arm_id/decision_rule/seed/verified` | digest 变化；旧记录须兼容读 | **需**（模块14 核心；若升格公共契约→**s0601**） |
| T5 | `modules/模块14_崔判官系统/cui/core/runtime.py` | 新增参数：把 arm 元数据透传到 `publish`/`checkpoint` | 调用面广，回归成本高 | **需**（模块14 核心；同上 s0601 条件） |
| T6 | `execution/E8/x1_spacing_table.json`（或 `bench/f38b/v2/w56/`） | **新增**离线产物（表） | 产物格式/版本必须可校验 | 低（新文件；须记录生成来源） |
| T7 | `modules/模块14_崔判官系统/bench/f38b/v2/w56/gen_x1_table.py` | **新增**生成器（只读复用 w54/w55） | 不得改 w54/w55/v2/v3 冻结物 | 低（新文件，在 W56 写面） |
| T8 | `modules/模块14_崔判官系统/tests/test_f38b_wiring_strategy.py`（扩展）/ 新测试 | 新增用例（S0 无漂移 + X1 间距/校验 + 回退） | 不得放宽既有 S0 断言 | **需**（模块14 测试面） |
| T9 | `.trae/documents/2026xxxx_模块14_X1产品化接线.md` | **新增**变更档（rules-6 先写后改） | 无文档禁止合流 | 否（但合流前必须存在） |
| T10 | `public/**` | **只读，不动** | 任何改动越界 | **禁止**（不授权也不得改） |
| T11 | `start_dev.py` | **只读，不改**（保持旁挂现状） | 改动会变更产品默认拉起面 | **不建议**（若需自动拉起另案授权） |

- 明确标注：**模块0 = T1**；**模块14 = T2/T3/T4/T5/T8**；**可能需走 s0601 的点 = T4/T5**（当把持久化 checkpoint 记录新字段视作公共数据契约时；否则为模块14 内部记录）。
- `public/` 全程不动。

---

## §4 一致性契约草案（harness（bench/w55）↔ 产品路径"同策略同数据同指标"等价判据）

### 4.1 三量（至少）
| 量 | 定义 | 等价判据 | 允许误差 | 不可比 → 判定 |
|---|---|---|---|---|
| **密度** | `#checkpoints / #核步` | 产品 trace 与 harness 在**同 `(d,α,n,表版本)`** 下 positions/gaps 逐位一致 | 因打点量化：`|Δ| ≤ 1/n`（n=128 → 0.0078）；且 gaps 多重集相等 | 核步分母定义不同（§1.7）→ **UNDECIDABLE** |
| **保护** | `P(L≤d)` 的 **Wilson 下界**（`Z95`，3 画布池化） | 产品 trace 回灌 harness 复算的 `wilson_lb ≥ 1−α`，且与 harness 直算差在容差内 | `|Δwilson_lb| ≤ 0.01` 且二者同侧于 `1−α` | 事件数/池化口径不同、产品侧无崩溃模型 → **UNDECIDABLE**（不得写红/绿） |
| **成本** | 打点数 / 存储字节/点 / CPU 或单次 emit 时延 | 打点数 == 表 `k`；存储增量与 S0 可比同阶；时延 p95 ≤ 阈值（待测） | 打点数零误差；字节/时延阈值待基准（当前不可判定） | 未测 → **UNDECIDABLE**（不得编造数值） |

### 4.2 无漂移验收矩阵（适用维）
- **d**：{1,2,3,5,10}（`w55/params.py:31`）
- **α**：{0.01,0.05,0.10}（`params.py:32`）
- **会话长度 n**：`n == n_ref(128)` 为直比格；`n ≠ 128` 为"周期/缩放"独立格，需单独证明（§2②），未证明前该维 **UNDECIDABLE**
- **画布/种子**：3 画布池化 `seeds=(20261127,20261128,20261129)`（`params.py:25`），必要时加 `CRASH_SEED=20261127`（`params.py:34`）
- **存储后端**：`fs`（主，verified 可成立）vs `sqlite`（verified 不可成立 → `counted` 不可得）
- **arm**：`X1`（被测）vs `S0`（回归无漂移基线）vs `S2/S3`（参考，非同策略）
- 单元判定：仅当 4.1 三量**全部同向达标且核步口径一致**记 `PASS`；任一项不可比记 `UNDECIDABLE`；一致但越界记 `FAIL`。

---

## §5 红队前置清单（≥5 类故障；注入方式 + 期望检测 + 失败判定）

| # | 故障类 | 注入方式 | 期望检测 | 失败判定 |
|---|---|---|---|---|
| R1 | **假打点**（未真实持久化却计入密度） | 打桩令 `storage.publish_checkpoint` no-op（或写后即删），或读取方直接数内存 `PublishResult` | 对账"持久化记录行数/seq 连续" vs "密度分子"；`runtime.verify` 回读 + digest 校验 | `counted>0` 但持久化行缺失 / 密度分子 > 持久化记录数 ⇒ FAIL |
| R2 | **间隔越界**（实际间距 > 表值 / `L>d`） | 丢一个表位置（模拟事件丢失/跳过一步），或注入 `gap=d+2` 的 trace | 由持久化 trigger/step 索引重算 gaps 多重集并与表比对；算 `P(L≤d)` | 任一 `gap > d`（存在超过可耐受损失的未保护段）或 `wilson_lb < 1−α` ⇒ FAIL |
| R3 | **滑块失效**（d/α 改了但策略不变） | 运行中改 `d`（3→10）/α 但不重启，或配置写成功而 producer 缓存旧值 | 记录"加载的 (d,α)+表 checksum"与"实际 positions"是否对应；换 (d,α) 时 positions 必须变 | 不同 (d,α) 得到相同 positions / 配置 hash 与表 hash 不匹配 ⇒ FAIL |
| R4 | **存储不持久**（重启后打点丢失） | 在 fsync 前杀 producer；或 sqlite durable 未 commit 即崩；重启重读 | 重启后 `checkpoints.jsonl`/`cui.db` 行数、seq 连续、digest 校验；`_read_turn_floor` 不重放 | 记录丢失 / seq 出现空洞或回退 / digest 不符 ⇒ FAIL |
| R5 | **回退失败**（off 后仍按 X₁ 打点） | 置 `arm=S0`/`strategy_enabled=False` 或移除表后再跑同一会话 | 断言无 `step:` trigger（仅 `turn:`）、密度回到 S0 基线、持久化记录无 X₁ arm 字段 | 出现任何 `step:` checkpoint 或 gap 模式与 X₁ 一致 ⇒ FAIL |
| R6（补） | **口径/版本漂移**（表版本与代码不符） | 注入旧 `schema_version` 或篡改 checksum / 用"仅可逆写"计数冒充核步 | 加载期版本/校验和/域校验；密度分母口径断言 | 校验失败仍放行，或以错口径分母宣称达标 ⇒ FAIL（应 BLOCKED 却被当作 PASS） |

---

## §6 三值状态（本叶）

- **已证实**：§1.1–§1.8 的代码路径事实（手动旁挂/默认 S0、PublishResult 有 arm 元数据、持久化记录缺 arm 字段、backend=fs、verify 仅 fs、X₁ 非现有臂、核步口径差异、turn 额外打点）。
- **未证实 / 当前不可判定**：真实数据目录是否已有 arm/verified 字段（需实测）；n≠128 的缩放/周期模板是否保保护（需证明）；产品侧真实时延/成本阈值（需测）；持久化字段是否升格公共契约（需裁决）。
- **本叶不宣称闭合**；claim = **model-conditional**。

## §7 证据与 task_id
- 契约/基线：`modules/模块14_崔判官系统/bench/f38b/v2/w56/GROUP_CONTRACT.md`；`execution/E8/SPARSITY_LIMIT_W55.md`。
- 产品代码（只读引用）：`modules/模块0_核适配层/u0_cui_producer.py`、`modules/模块14_崔判官系统/cui/{producer.py,strategy_arms.py,adapters/fs/storage.py,adapters/sqlite/storage.py,core/checkpoint.py,core/runtime.py}`。
- 本叶交付物：本文件 `execution/E8/WIRING_PLAN_X1.md`。
- **task_id（由拉起方逐字记录）**：本叶 ID 由 W56 组级从 `task` 工具返回结果捕获，本文件不代填（无自述 ID）。
