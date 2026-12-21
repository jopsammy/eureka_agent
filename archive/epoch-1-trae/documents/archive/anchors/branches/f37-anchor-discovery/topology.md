# f37-anchor-discovery · Topology（结构面：工作图 / 点级矩阵 / 写面 / 冲突 / 独立集 / 委派 / 调度 / 回退）

- 日期：2026-11-13
- 作者：PRE 批四锚叶 SPEC（general，叶角色；非组级 lead，不宣称整体闭合）
- 性质：**结构锚点**。PRE 段已闭合；落地已执行（WP-01..09，LAND 审查完成（[V] 已接受））；**2026-11-16 LAND-GN004 R2 CAUTION-PASS；人类 [V] 已接受（带残差）；LAND-G2 done，但不可全包闭合**。〔旧表述引文〕「执行前结构锚点。本批（PRE）不启动 Homura's Gun 落地；全部 WP 落地节点状态 = 未开始」。
- 基线：`spec.md` §13（实现定形）、`gap-plan.md` §3、`lifecycle-plan.md` §14、`prebatch/GL_PRE_GROUP_CONTRACT.md` §2–§3。
- 纪律：本文件只描述**结构**；判据与证据见 `checklist.md`，状态与台账见 `tasks.md`。

---

## 0. 拓扑总览（一句话）

两段结构，物理隔离：

1. **PRE 段（已在进行）**：GL-PRE 主持的 4 项 CUI 鲁棒性修复 + 四锚补齐 + 独立核验 + GN-004；**不碰落地 WP**。
2. **落地段（已执行；LAND 审查完成（[V] 已接受））**：WP-01 契约冻结为唯一契约门 → 三个组级语义层（GL-A 持久核与变更源 / GL-B D2 与索引注入 / GL-C 一致性与边界）承接 WP-02..08（+F-7 之外新增 WP-09）→ 独立核验 + LAND-GN004（CAUTION-PASS）+ 人类 `[V]`。

```
================================ PRE 段（进行中） ================================
GL-PRE（组级 lead：契约/调度/整合/验收/残差）
├─ [P1 ∥] PRE-FIX（general，修复叶）
│    └─ modules/模块14_崔判官系统/cui/**（4 项最小改动）+ prebatch/evidence/**
├─ [P1 ∥] PRE-SPEC（general，本叶）
│    └─ .trae/specs/f37-anchor-discovery/{spec,topology,tasks,checklist,note}.md
├─ [P2 收口] GL-PRE 整合 + 四锚校对
├─ [P3] PRE-VERIFY（general，popper-sword-coding；只读代码 + 独立复跑）
│    └─ prebatch/verify/**
├─ [P4] PRE-GN004（subagent_type='GN-004'）
└─ [P5] GL-PRE 返回人类；PRE-G2-CLOSEOUT=N/A（禁写 current-note）

================================ 落地段（已执行 / LAND 审查完成（[V] 已接受）） ================================
WP-01 契约冻结（P0，单叶 + Geass + s0601 + 人类）
   │  产出：ChangeRecord / AnchorRecord / InjectionSegment / PendingCandidate / ShardManifest（public/schema）
   ├──> GL-A「持久核与变更源」组 lead（子代理承载）
   │      ├─ WP-02 CUI 持久核（P0）
   │      ├─ WP-05 变更源四值（P0）
   │      └─ WP-06 冷启动分片（P1）
   ├──> GL-B「D2 与索引注入」组 lead（子代理承载）
   │      ├─ WP-03 分片索引 + 注入（P0）
   │      └─ WP-04 D2 边界（P0）
   └──> GL-C「一致性与边界」组 lead（子代理承载；依赖 A/B 基线）
          ├─ WP-07 多写者（P1）
          └─ WP-08 对账/边界（P2）
                 │
                 └─> LAND-VERIFY（独立核验）→ LAND-GN004 → 人类 [V] → 才可宣称落地闭合
```

> 组级语义层正类判据（`rules-7-b §三`）：GL-A 的两个以上叶共享 CUI 写面 + 同一切片基线（持久核口径）；GL-B 的两个叶共享 HTM1 写面 + `InjectionSegment` 契约；GL-C 的两个叶共享双投影水位/对账口径。**三者均非空壳层**。

---

## 1. 点级矩阵（PRE 段）

| 节点 | 角色 | 可写面（硬） | 交付物 | 消费者 | 闭合判据 | 失败回退点 |
|---|---|---|---|---|---|---|
| GL-PRE | 中层 lead（已存在） | `prebatch/**`（契约/整合）、变更档 | 组级契约 / 收口包 / 变更档 | 人类 / GN-004 / 后续批 | 组契约 §4 全项 | 回到组契约 §4 未闭合项 |
| PRE-FIX | 叶（general） | `modules/模块14_崔判官系统/cui/**`（4 项 + G-2/G-6 最小文件）、`prebatch/evidence/**`、变更档「实施结果」区 | 6 案修复 + 红先证 + f38 回归 | GL-PRE / VERIFY / GN-004 | 6 案 RED 反事实自检+GREEN+恢复+器械自检；f38 回归绿；G-2/G-3/G-6 独立复核（G-6 含消融） | 回滚该最小改动，保留 partial 证据 |
| PRE-SPEC（本叶） | 叶（general） | `.trae/specs/f37-anchor-discovery/**` | spec / topology / tasks / checklist / note | GL-PRE / VERIFY / GN-004 / 落地批 | 五件齐备 + 5 类要素吸收 + 三段交接 | 用现有 spec + lifecycle-plan 重派叶 |
| PRE-VERIFY | 叶（general） | `prebatch/verify/**` | 独立复跑 + 代码事实核对 | GL-PRE / GN-004 | 不采信自述；四值结论 | 报红 → FIX 叶同 task_id 续接 |
| PRE-GN004 | 治理审查 | 无（只读） | 审查结论 | GL-PRE / 人类 | 通过 / 警示放行且已处理 / 阻断修到通过 | 阻断 → 修到通过 |
| PRE-CLOSEOUT | 主线程 | **禁写 `current-note.md`（本批硬边界）** | 8 项返回 + 启动判定 | 人类 | PRE-G2-CLOSEOUT=N/A + 理由 | — |

## 1.1 点级矩阵（落地段，已执行 / LAND 审查完成（[V] 已接受））

| 节点 | 优先级 | 角色 | 主要写面 | 交付物 | 依赖 | 接受判据（摘要） | 回退 |
|---|---|---|---|---|---|---|---|
| WP-01 | P0 | 单叶 + Geass（契约唯一写者） | `public/schema/**`（经 s0601）+ `modules/**` 投影类型（只由 WP 各自写） | 5 类契约 + CHANGELOG + 双喂测试 | 无 | 合法/非法双通过/双拒绝；同 fixture 双喂等价 | 版本 pin 旧契约 |
| WP-02 | P0 | GL-A 叶 | `cui/adapters/sqlite/**`、`cui/core/journal.py`、`cui/core/runtime.py`（持久化区段） | WAL+NORMAL+批 500+缓存 seq/offset；reverse 256KB 分段+清单+流式 undo | WP-01 | 1e4 baseline ≤30s、Δ100 ≤50ms、无 `CUI-E-204`、读回 N/N、崩溃恢复 | `CUI_DURABLE_MODE=legacy` |
| WP-05 | P0 | GL-A 叶 | `rdcw_watcher` 侧、CUI D3/四值状态机、周期对账入口 | overflow 显式 + 四值 + 停机对账 | WP-02 | 1e4 捕获 100%；overflow 显式；停机 STALE/DEGRADED；无静默 FRESH | 仅轮询（UNKNOWN/DEGRADED） |
| WP-06 | P1 | GL-A 叶 | CUI 基线分片/manifest、HTM1 reader 接口（契约消费） | per-shard manifest + 后台 + resume + `not_ready` 读闸 | WP-02/03 | 1e5 baseline ≤5s；resume final/unique=N；构建期注入 <5× 空闲 | 同步基线（不推荐） |
| WP-03 | P0 | GL-B 叶 | HTM1 索引模块（分片 SQLite）、注入 formatter | hash/scope 分片；O(k) 注入段；memory ≤1e5 缓存 | WP-01 | 1e6 query ≤100µs、segment k100 ≤5ms、Δ100 ≤5ms、RSS<200MB | `single-shard` 开关 |
| WP-04 | P0 | GL-B 叶 | HTM1 D2 抽取、事件消费 | 事件带 anchor_id/content_oid 或消费 bytes；delete before；>4KB 策略 | WP-01 | 变更→注入 recall=1.0；delete 消失；>4KB 按策略可见/降级 | D2 磁盘重读 fallback |
| WP-07 | P1 | GL-C 叶 | CUI sqlite 事务/锁 + HTM1 `apply_changes` 版本列 | 单写者 + `BEGIN IMMEDIATE`/busy_timeout 或版本号 | WP-03 | 无静默丢写；争用显式 busy；kill 后 `integrity_check=ok` | 仅单进程 |
| WP-08 | P2 | GL-C 叶 | 桥映射/水位、HTM1 对账器、边界硬化 | `last_cui_seq/root` 对账；rename；>4KB；crc32c；fs 退役 | 全部 | 双投影可对账；rename 语义；边界显式 | 逐项 feature flag |

> **F-8（GN-004 观察项）**：WP-03..08 的**点级 brief**（输入/输出/接口/验收/失败回退的最小执行卡）**已于 2026-11-13 补齐（见 §10，六份执行卡全覆盖；含缺口登记 §10.7）**；F-8 与 F-7 同批收口，复核归 GN-004，见 §9。
> 〔旧表述引文〕「当前只有矩阵摘要，**须在 WP-01 前补齐**；F-8 与 F-7 同批收口，见 §9。」
>
> **WP-09（F-7 之外新增节点）**：Δ100 端到端 tree/checkpoint 优化由 WP-02 端到端红催生，**不在 F-7 6 波原始推导内**；现并入 **W3 与 WP-03 并行**（写面不相交，不延长波次），见 `tasks.md §2.1` 与 §10.7 注。

---

## 2. 写面隔离（硬）

| 角色/节点 | 允许写 | 禁止写 |
|---|---|---|
| PRE-FIX | `modules/模块14_崔判官系统/cui/**`（仅 4 项最小文件）、`prebatch/evidence/**`、变更档「实施结果」区段 | `public/**`、`.eureka/**`、`.anchors/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.trae/specs/**` |
| PRE-SPEC（本叶） | `.trae/specs/f37-anchor-discovery/**` | 产品代码、`prebatch/**`、`public/**`、`.eureka/**`、`.anchors/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`f37-homura-s-gun/**`、`f37-drift-repair/**`、`f38-cui-panguan-system/**` |
| PRE-VERIFY | `prebatch/verify/**` | 产品代码、四锚、`prebatch/evidence/**`（只读） |
| PRE-GN004 | 无 | 一切写面 |
| WP-01 | `public/schema/**`（**仅 Geass 执行 + 人类裁决 + s0601**） | 产品实现代码 |
| GL-A 叶（WP-02/05/06） | `modules/模块14_崔判官系统/cui/**`（各自文件级区段）、HTM1 侧 reader 契约消费点 | `public/**`（只读）、HTM1 索引实现、`.anchors/**`、cherry、`.trae/**` |
| GL-B 叶（WP-03/04） | HTM1 索引/D2 实现文件、`u0_hsg_signal.py` 后继模块 | `public/**`（只读）、CUI 内容/版本实现、`.anchors/**` |
| GL-C 叶（WP-07/08） | 桥映射器、双投影对账器、边界硬化点 | 语义裁决、`.anchors/**`、`public/**`（只读） |
| 任何 WP | — | `public/**` 直接编辑；`.eureka/**`；`.anchors/**`；`.trae/rules/**`；根 `AGENTS.md`；`current-note.md`；cherry 本体 |

**跨写面纪律**：同一文件不同区段需先取文件级令牌（本拓扑不发放并行同文件写权）；`GL-A` 内 WP-02/05/06 对 `runtime.py` 的写必须**串行**（见 §4 冲突图）。

---

## 3. 冲突图（文件级）

| 冲突对 | 共同文件/面 | 冲突性质 | 处置 |
|---|---|---|---|
| WP-02 × WP-05 | `cui/core/runtime.py`、journal 语义、D3 状态机入口 | 同文件写 + 语义耦合（持久化时段与四值判定） | **串行**：WP-02 先完成并冻结持久化接口，WP-05 再改状态机；或 WP-05 只写独立 `freshness` 模块 + runtime 单点接线 |
| WP-02 × WP-06 | `cui/core/checkpoint.py`、shard 发布 | 同文件（checkpoint 与分片 manifest） | WP-06 依赖 WP-02 的批/分段接口；WP-06 只加 manifest 层，不改 journal 帧 |
| WP-03 × WP-04 | HTM1 索引表/ingest、`InjectionSegment` formatter | 同文件 + 契约消费 | 同组内 GL-B 串行/文件令牌；WP-04 先定事件→claim 边界，WP-03 再定索引存储 |
| WP-03 × WP-07 | HTM1 sqlite schema/transaction | 同文件（版本列 vs 索引列） | WP-07 在 WP-03 验收后接；schema 变更走 WP-01 契约 |
| WP-07 × WP-02 | CUI sqlite 事务/锁 | 同文件（`BEGIN IMMEDIATE`/WAL） | WP-07 只加写路径保护，不改 WAL/NORMAL 参数；WP-02 先行 |
| WP-08 × WP-03/04 | 桥映射、HTM1 水位字段 | 契约字段消费 | WP-08 只读双投影 + 加对账器；不得改索引 schema（改则回 WP-01） |
| 全部 WP × `public/schema` | 契约 | 契约只能 WP-01 写 | 任何 WP 发现字段缺口 → 回 WP-01 走 s0601，**不得就地加字段** |
| PRE-FIX × PRE-SPEC | 无交集 | 可并行 | 已按 P1 并行 |

---

## 4. 独立集与并行分组（F-7：冲突图 ∪ 依赖 DAG 形式化推导）

- **状态替换（2026-11-13，L0-A 叶 F-7 交付）**：本节原「按交付顺序给出的表」已**替换**为可复算推导；旧表述全文以〔旧表述引文〕保留，不删。
- **复算入口（一条命令，第三方可复跑）**：
  `python test_reports/f37/drift/anchor-discovery/wp01/f7/wave_derive.py`
- **证据落点**：同目录 `f7_waves.json`（机读：波次 / 不变量 / 红先证 / 最优makespan / 时间墙）+ `f7_waves.txt`（stdout 逐字副本）+ `wave_derive.py`。
- **时间墙（代码级）**：脚本内建 30s 硬 deadline + 迭代上限 4096 + 无等待循环 + 无子进程 spawn（无弹窗、RSS 远低于 1GB）；实测 0.001s。
- **单值口径**：波次分配以脚本 `DERIVED_WAVES` 输出为唯一确定值，下方 §4.3 逐字对照。

〔旧表述引文〕（原文保真，不删）

```text
## 4. 独立集与并行分组

| 阶段 | 独立集 `[P]` | 说明 |
|---|---|---|
| P0（PRE） | — | 变更档先行（rules-6）；本批硬边界：不跑 dev/live |
| P1（PRE） | `[P1]` PRE-FIX ∥ PRE-SPEC | 写面不相交（组契约 §2 已裁决） |
| P2（PRE） | — | GL-PRE 收口（整合 + 四锚校对） |
| P3（PRE） | — | PRE-VERIFY 单叶独立核验 |
| P4（PRE） | — | PRE-GN004 |
| L0（落地） | — | **WP-01 契约冻结（唯一契约门，串行）** |
| L1（落地） | `[P2]` WP-02 ∥ WP-03 ∥ WP-04 | 契约冻结后三组可并行；WP-02 与 WP-03/04 写面不相交 |
| L2（落地） | `[P3]` WP-05 ∥ WP-06 ∥ WP-07 | 依赖 L1 对应产物；WP-05/06 在 GL-A 内串行（§3），WP-07 在 WP-03 后 |
| L3（落地） | — | WP-08（对账/边界；依赖全部） |
| L4（落地） | — | LAND-VERIFY → LAND-GN004 → 人类 `[V]` |

**宽度建议**：L1 最大宽度 3（受写面与组契约约束，不是资源上限）；L2 实际并行 2（GL-A 内串行）。**不得**为凑并行度删掉组级语义层。

> **F-7（GN-004 观察项）**：本表的独立集目前按交付顺序给出，**未按冲突图形式化推导**；须在 **WP-01 前补齐**（输入 = §3 冲突图 + 依赖 DAG，输出 = 可复算独立集与反例）。

> 命名域提醒：`[P1]/[P2]/[P3]` 是**并行组编号**，与 PRE 段波次 `P0..P5` 不是同一命名域；前者标「哪些任务可并行」，后者标「PRE 批推进波次」。
```

### 4.1 形式模型（输入即 §3 冲突图 + `tasks.md §2` 依赖 DAG）

| 要素 | 取值（脚本内编码，逐条注源） |
|---|---|
| 顶点 | `WP-01 … WP-08`（8 个） |
| 依赖边（`tasks.md §2`） | `01→02, 01→03, 01→04, 02→05, 03→05, 02→06, 03→06, 03→07, 02→08, 03→08, 04→08, 05→08, 06→08, 07→08` |
| §3 方向前置（`处置` 列原文给出的先后，按**硬序**建模） | `04→03`（"WP-04 先定事件→claim 边界，WP-03 再定索引存储"）；`02→07`（"WP-02 先行"） |
| 冲突边（互斥，不得同波次；`§3` 行号） | `02×05`（`cui/core/runtime.py` + D3 状态机入口）、`02×06`（`cui/core/checkpoint.py` + 分片发布）、`03×04`（HTM1 索引/ingest + `InjectionSegment` formatter）、`03×07`（HTM1 sqlite schema/事务）、`02×07`（CUI sqlite 事务/锁）、`05×06`（GL-A `runtime.py` 组内串行，`§2` 跨写面纪律 + `§4` 旧注） |
| 优先级（`§1.1`） | P0 < P1 < P2，同优先级按 `WP-id` 升序（确定性 tie-break） |
| 波次定义 | 就绪顶点（依赖全部已验收）中，取**冲突图内无相邻对**的极大集合；贪心 + 上述确定性顺序 |

**显式判为「不构成互斥边」的 §3 行（避免过度串行化）**：

- `WP-08 × WP-03/04`：WP-08 只读双投影 + 加对账器、明令不得改索引 schema；且依赖边 `全部→08` 已隐含串行。
- `全部 WP × public/schema`：唯一写者是 WP-01；其余一律消费者，字段缺口回 WP-01 s0601 —— 这是**写权**约束，不是同波次互斥。

### 4.2 推导算法与不变量（可复算）

```text
order = sort(vertices, by=(priority, id))          # 确定性
done  = {}
while not all(done):
    ready = [v for v in order if v not in done and deps[v] ⊆ done]
    wave  = []
    for v in ready:                                 # 已按 (priority,id) 排序
        if no conflict pair (v, x) for x in wave: wave.append(v)
    waves.append(wave); done |= wave
```

脚本同时校验四条不变量（任一失败即 `RESULT = FAIL` 且退出码 2）：

1. **依赖序**：每条有效依赖边 `d→v` 满足 `wave(d) < wave(v)`；
2. **冲突互斥**：每条冲突边两端不同波次；
3. **完备性**：8 个顶点各出现且仅出现一次；
4. **确定性**：同输入两次推导逐字相等；并与文档内嵌的 `EXPECTED_WAVES` 逐字相等。

**最优性（非仅可行）**：脚本用**子集 DP 精确求最小 makespan**（8 点 ≤256 态，实测 14 态）作 oracle，要求贪心结果**达到最优**，而非"看起来合理"。

### 4.3 推导结果（脚本 stdout 逐字，`f7_waves.txt` 同文）

```text
=== F-7 CONFLICT-AWARE WAVE ASSIGNMENT (deterministic) ===
INPUT_NODES = WP-01,WP-02,WP-03,WP-04,WP-05,WP-06,WP-07,WP-08
INPUT_TASK_DEP_EDGES = WP-01->WP-02,WP-01->WP-03,WP-01->WP-04,WP-02->WP-05,WP-03->WP-05,WP-02->WP-06,WP-03->WP-06,WP-03->WP-07,WP-02->WP-08,WP-03->WP-08,WP-04->WP-08,WP-05->WP-08,WP-06->WP-08,WP-07->WP-08
INPUT_S3_PRECEDENCE_EDGES = WP-04->WP-03,WP-02->WP-07
INPUT_CONFLICT_EDGES = WP-02xWP-05,WP-02xWP-06,WP-03xWP-04,WP-03xWP-07,WP-02xWP-07,WP-05xWP-06
PRIMARY_MODEL = task deps + S3 precedence + conflict exclusion
DERIVED_WAVES = 6
W1 = WP-01
W2 = WP-02, WP-04
W3 = WP-03
W4 = WP-05, WP-07
W5 = WP-06
W6 = WP-08
WIDTH_PER_WAVE = 1,2,1,2,1,1
WIDTH_MAX = 2
SERIAL_MAKESPAN = 8
DERIVED_MAKESPAN = 6
OPTIMAL_MAKESPAN = 6 (exact subset DP, states=14)
DEP_CRITICAL_PATH = WP-01>WP-04>WP-03>WP-05>WP-08 (nodes=5, edges=4)
SENSITIVITY_EXCLUSION_ONLY_WAVES = 5
V1 = WP-01
V2 = WP-02, WP-03
V3 = WP-04, WP-05, WP-07
V4 = WP-06
V5 = WP-08
SENSITIVITY_WIDTH_MAX = 3
SENSITIVITY_STATUS = REJECTED_BY_S3_ROW3
INVARIANT_DEP_ORDER = OK
INVARIANT_CONFLICT_EXCLUSION = OK
INVARIANT_COMPLETENESS = OK
INVARIANT_DETERMINISM = OK
INVARIANT_EXPECTED_BLOCK = OK
INVARIANT_OPTIMAL_MAKESPAN = OK
INVARIANT_SENSITIVITY_BLOCK = OK
RED_FIRST = 7/7 counterexamples detected; GREEN_CONTROL(serial) = 0 violations
TIME_WALL = 30.0s (actual 0.001s)
RESULT = PASS
```

**落地段独立集（可直接抄用的确定值）**：

| 波次 | 独立集 | 宽度 |
|---|---|---|
| W1 | `WP-01`（唯一契约门，串行是结构必然，不是自限） | 1 |
| W2 | `WP-02 ∥ WP-04` | 2 |
| W3 | `WP-03`（单独：受 `04→03` 前置与 `03×04` 同文件双重约束） | 1 |
| W4 | `WP-05 ∥ WP-07` | 2 |
| W5 | `WP-06`（GL-A 与 WP-05 串行） | 1 |
| W6 | `WP-08`（依赖全部） | 1 |
| 尾 | `LAND-VERIFY → LAND-GN004 → LAND-HUMAN([V]) → LAND-G2` | 串行 |

**PRE 段（不在本 DAG 内，沿用原结论）**：`[P1]` PRE-FIX ∥ PRE-SPEC（写面不相交）→ PRE 收口 → PRE-VERIFY → PRE-GN004；本批硬边界不跑 dev/live。

### 4.4 反例（为何这些「看起来能并行」的节点不能同波次）

> 每条均由脚本 `validate()` 机判为 `E_DEP` / `E_CONFLICT`（红先证 7/7 检出；另有串行控制组 0 违规，证明校验器不是恒红）。

| # | 反例构造 | 看似理由 | 实际违反 | 校验器报错（逐字） |
|---|---|---|---|---|
| C1 | 按「`1 + max(依赖层级)`」分桶 | 层级相同即可同波 | GL-A 内 `05×06` 都写 `runtime.py` | `E_CONFLICT WP-05xWP-06 wave 4 [GL-A runtime.py group serial]` |
| C2 | 契约门后全部并行 | 都只依赖 WP-01 | 依赖边 + 6 条冲突边全破 | `E_DEP WP-04->WP-03 …`（13 条）+ `E_CONFLICT …`（6 条） |
| C3 | `WP-05` 与 `WP-02` 同波 | 「WP-05 是变更源，和持久核正交」 | `05` 依赖 `02`；且同改 `runtime.py` | `E_DEP WP-02->WP-05 (wave 2 >= 2)`；`E_CONFLICT WP-02xWP-05 wave 2` |
| C4 | `WP-07` 与 `WP-03` 同波 | 「多写者只管 CUI 锁」 | `07` 需 `03` 的 HTM1 版本列/schema | `E_DEP WP-03->WP-07 (wave 3 >= 3)`；`E_CONFLICT WP-03xWP-07 wave 3` |
| C5 | `WP-08` 早于 `WP-06` | 对账器只读，可先做 | `08` 依赖全部（含 `06` 分片清单） | `E_DEP WP-06->WP-08 (wave 6 >= 5)` |
| C6 | `WP-03` 与 `WP-04` 同波（**星号反例**） | 二者都只依赖 WP-01 | 同改 HTM1 索引/ingest 与 formatter；且 §3 明令 `04` 先 | `E_DEP WP-04->WP-03 (wave 2 >= 2)`；`E_CONFLICT WP-03xWP-04 wave 2` |
| C7 | 只用「互斥」、忽略 §3 的先后（即灵敏度变体 V1–V5） | 冲突只说"不同波次"，未说谁先 | `WP-03` 会在 `WP-04` 前冻结索引存储 | `E_DEP WP-04->WP-03 (wave 3 >= 2)` |

**C6 是旧表 `[P2] WP-02 ∥ WP-03 ∥ WP-04` 失效的根因**：旧表只核了"We-02 与 WP-03/04 写面不相交"，漏了 `WP-03 × WP-04` 这一对内部的同文件冲突。

### 4.5 与旧表的差异、含义与边界

| 项 | 旧表（引文） | 形式化推导 | 含义 |
|---|---|---|---|
| 第 1 个并行波次 | `WP-02 ∥ WP-03 ∥ WP-04`（宽度 3） | `WP-02 ∥ WP-04`（宽度 2） | 旧表**不可调度**（`03×04` 同文件）；宽度 3 是纸面值 |
| 第 2 个并行波次 | `WP-05 ∥ WP-06 ∥ WP-07`（注称"实际并行 2"） | `WP-05 ∥ WP-07`（宽度 2） | 旧 `[P3]` 组标签与其自身注解（"WP-05/06 串行"）矛盾——`[P]` 组语义即可同波 |
| `WP-06` 位置 | 与 05/07 同组 | 单列 W5 | GL-A `runtime.py` 串行是硬约束，非"建议降宽" |
| `WP-03` 顺序 | 与 04 同波 | 在 04 之后单列 W3 | §3 `处置` 列的 `04→03` 是设计序（claim 边界先于索引存储冻结） |
| makespan（WP-01..08） | 4 波（L0–L3） | **6 波**（精确最优；串行上界 8） | 旧 4 波为**不可行下界**；6 是结构最小值，非保守拖延 |
| 最大宽度 | 3 | 2 | 并行空间真实上限，由写面决定 |

**边界与不越权声明**：

- 波次是**结构最小值**，不是交付承诺；实际推进仍受契约门 / 治理门 / 人类门与资源门约束。
- **不得**为恢复宽度 3 而删除 `§3` 冲突行（那是改结构事实）；如确需并行，只能由 GL-B 发**文件级令牌**并把 `04→03` 拆成"定边界 / 冻结存储"两段——该裁决属 **GL-B 组级基线**，不是本叶权限（本叶只登记，不代裁）。
- **灵敏度变体**（V1–V5，5 波 / 宽度 3）由脚本确定性算出并保留，状态 `REJECTED_BY_S3_ROW3`：它只在"GL-B 发文件级令牌、且接受 `03` 先冻结存储"时合法。
- 本节只替换 §4 状态；`§9` 的 F-7 行与 `§1.1` 的 F-8 注仍是旧状态（**超出本叶写面**），由 GL-PRE / PRE-T5 同步，见 §10.8。

---

## 5. 委派契约（按组/节点）

> 格式遵 `rules-7-a §八`。落地段每级委派 prompt **必须逐字携带 G0 强制召回块**，未携带 = 委派无效。

### 5.1 PRE-SPEC（本叶，已执行）

```yaml
委派契约:
  角色: "叶"
  边界: "只写 .trae/specs/f37-anchor-discovery/**；不写产品/prebatch/public/.eureka/.anchors/current-note"
  交付物: "spec.md（实现定形追加）/ topology.md / tasks.md / checklist.md / note.md"
  消费者: "GL-PRE（收口）、PRE-VERIFY、GN-004、落地批"
  验收: "5 类要素逐项吸收 + 三段交接 + 四锚已读记录 + 不预填 PASS"
  失败回退: "回到现有 spec + lifecycle-plan 重派叶"
  拓扑依赖: "并行于 PRE-FIX；不依赖其产出（只引用其契约口径与证据落点）"
  成本窗口: "单叶 ≤1 个上下文断面；无 dev/live；无时间墙风险（纯文档）"
```

### 5.2 GL-A / GL-B / GL-C（落地段，未启动；组级 lead 契约模板）

```yaml
委派契约:
  角色: "中层（group lead，由子代理承载；主线程不兼任）"
  边界: "持有组级基线/收口包与该组写面令牌；不代替叶做深度攻坚；不越级宣称闭合"
  交付物: "组级基线（接口/口径/回退点）+ 组内叶产物整合 + 残差清单"
  消费者: "下游组（GL-C）、LAND-VERIFY、GN-004"
  验收: "组内每叶独立闭合判据通过 + 组级口径双喂一致 + 残差显式"
  失败回退: "回最近已验收 WP 检查点；保留 partial 证据；不静默重试"
  拓扑依赖: "GL-A/B 依赖 WP-01；GL-C 依赖 A/B 基线"
  成本窗口: "1e6 级性能 case 单案 ≤120s、整轮 ≤300s；>300s 须人类特定轮授权"
```

### 5.3 叶契约（示例：WP-02）

| 项 | 内容 |
|---|---|
| 角色/边界 | 叶；只改 CUI 持久化最小文件；不改 HTM1/契约/`.anchors` |
| 交付物 | 代码改动 + 红先证 + 1e4/1e5 基线/Δ 数据 + 崩溃恢复证据 |
| 消费者 | GL-A（组级整合）、WP-05/06（水位/分片）、WP-07（事务） |
| 验收 | `checklist.md` C-AD-7 / WP-02 行；证据九件套（F40） |
| 失败回退 | `CUI_DURABLE_MODE=legacy`；回 WP-01 冻结点 |
| 拓扑/依赖 | 依赖 WP-01；与 WP-03/04 并行；CUI 写面独占 |
| 成本窗口 | case ≤120s、whole ≤300s、stall 30s、RSS<1GB、avail≥6144MB |

---

## 6. 共享装置窗口

| 窗口/装置 | 共享者 | 规则 |
|---|---|---|
| `test_reports/_harness/test_entry_adapter.py`（F40 唯一入口） | 全部测试/复跑 | 禁直跑探针/vitest/playwright；证据九件套；六值状态；审批门参数 |
| CUI 临时 `data_dir` | GL-A 全部叶、PRE-FIX/VERIFY | 每 case 独立临时目录；finally 清理；禁碰共享核/桥/人类 Cherry |
| 性能窗口（1e6/1e7） | WP-02/03/06/08 | **串行**：同一时刻只允许 1 个重性能 case（RSS/avail 门）；1e7 构建需分片 |
| sqlite 临时库 | WP-02/03/07 | 各自 temp 文件；跨进程 case 显式 `BEGIN IMMEDIATE`；结束后删 |
| dev/live 实例 | **本批全部禁用** | 通道 B = `BLOCKED(no_dev_live_boundary)`；落地后按 `checklist.md` §3 触发 |
| 共享核 / 桥 | 全机 | 禁重启/替换；任何跨线动作按 `cross-branch-coordination` |

---

## 7. 失败回退点

| 失败 | 回退到 | 接管 |
|---|---|---|
| PRE-FIX 回归 | 该修复前的文件状态（最小回滚） | PRE-FIX 同 task_id 续接 → PRE-VERIFY 复审 |
| PRE-SPEC 缺项 | 现有 `spec.md` + `lifecycle-plan.md` + `gap-plan.md` | GL-PRE 重派叶 |
| PRE-VERIFY 报红 | 对应修复的检查点 | PRE-FIX 修复 → 同 task_id 复审 |
| PRE-GN004 阻断 | 阻断点（四锚或证据） | 修到通过 / 警示放行且已处理 |
| WP-01 契约未过 | 不启动任何落地 WP | 人类裁决 / 回契约草案 |
| WP-02 持久化回归 | `CUI_DURABLE_MODE=legacy` | GL-A |
| WP-03 跨片查询缺陷 | 单 shard（≤1e6） | GL-B |
| WP-05 四值误判 | 提高对账频率 + 强制 DEGRADED | GL-A |
| WP-06 半片 | 丢弃未发布代际；complete 片保留 | GL-A |
| WP-07 争用 | 仅单进程 | GL-C |
| WP-08 对账不一致 | 逐项 feature flag 关闭 | GL-C |

---

## 8. 当前状态与调度裁定（本批）

- **PRE 段**：GL-PRE 已落组契约与变更档；PRE-FIX **实现侧 6 案闭合 + 独立核验闭合**（原 4 案 + G-2 + G-6；F40 `run_id=20261113T051949Z_28508`，`16.988s`；独立 6 案 `run_id=20261113T052327Z_1496`，`{PASS:6}`，`10.654s`；G-6 专项 `20261113T052426Z_28640` 含消融）。**G-2/G-3/G-6 均已独立闭合**；**GN-004 第三轮通过（PASS；HARD=0 / SOFT_BLOCK=0）**；PRE-SPEC = 本叶（已交付，本轮收口；复核归 PRE-T5）。**四门已开、落地已执行；LAND 审查完成（R2 CAUTION-PASS；人类 [V] 已接受（带残差）；LAND-G2 done；不可全包闭合）。**〔旧态引文〕「启动仍受人类 [V] / WP-01 约束，未启动落地。」
  - 〔旧态引文 ①〕2026-11-13 12:35 记录为「PRE-FIX 状态**当前不可判定**（`prebatch/evidence/` 目录尚未出现，无证据可判）」。
  - 〔旧态引文 ②〕2026-11-13 12:49 记录为「4 案 F40 PASS，待 PRE-VERIFY / GN-004」；后补 G-2/G-6 并形成 6 案最终轮，保留引文以回溯。
  - 〔旧态引文 ③〕2026-11-13 13:28 记录为「G-6 待独立复验」；第三轮复验后已闭合（含消融），保留引文以回溯。
  - 〔旧态引文 ④〕2026-11-13 13:31 记录为「GN-004 未开始」；CAUTION-PASS 后更新，保留引文以回溯。
  - 〔旧态引文 ⑤〕2026-11-13 13:57 记录为「GN-004 CAUTION-PASS，待复核」；第三轮最终通过后更新，保留引文以回溯。
- **落地段**：**已执行（WP-01..09；LAND 审查完成（[V] 已接受））**；〔旧表述引文〕「全部 **未开始**；本批**不启动**」。
- **写面**：本叶写面仅 `.trae/specs/f37-anchor-discovery/**`（自证见 `note.md` §8）。

### 8.1 拓扑复核（`rules-7-b §三` 五要点，逐条回答）

| # | 自问 | 本轮回答 |
|---|---|---|
| 1 | 组级语义层是否该建？ | **该建**：落地段 ≥2 叶共享组级产物/写面（GL-A CUI 写面+持久核口径；GL-B HTM1 写面+注入契约；GL-C 双投影水位）。PRE 段 GL-PRE 已存在，不新建空壳层。 |
| 2 | 串并行/深度/宽度/装置通道是否最优？ | **是**：PRE 段 FIX ∥ SPEC（写面不相交）；落地段 L1 宽度 3、L2 实际 2（GL-A 内串行是文件级约束，非资源自限）；深度按 WP 组合自然为 2 层（组 lead → 叶），无空壳。 |
| 3 | 现状/锚点/裁决变化是否需调 spec/topology/tasks/checklist？ | **需调**：① 本批新增 PRE 门与四锚；② `lifecycle-plan` 的 3 个前置 MISMATCH（迁移执行器/REBUILDING 闭合口径/torn_tail）已在 `spec.md` §13.3 落定形；③ 16 项裁决列入 `spec.md` §13.7，人类批准后须回写本拓扑的 WP 范围。 |
| 4 | 资源充足时是否最大化进度？ | **是**：落地段在资源门通过时按 L1 宽度 3 并行；资源紧张时减宽度/串行化，**不删组级层**。 |
| 5 | 中层是否可再分拆？ | **可**：GL-A/GL-B/GL-C 在获得抽象委派后可按叶规模再拆（如 WP-02 拆 journal/adapters 两叶），但须登记 task_id 与组级包，不得越级宣称闭合。 |

---

## 9. GN-004 观察项收口映射（第三轮 PASS；HARD=0 / SOFT_BLOCK=0）

> 结论来源：GN-004 `task_id=ses_e2c9a4449ffegg1YHmr1rftYJ8`；第一轮观察项 11 + 第二轮 F-12..F-15，**第三轮最终通过（PASS）**。本表登记已明确要求处置的项，其余随 WP-01/收口包处理。

| 观察项 | 处置 | 落点 | 状态 |
|---|---|---|---|
| **F-1**（G-7） | 登记「registry 缺失 + ROOT 篡改时 journal 重建 head 仍 ready；journal 帧无 `checkpoint_digest`；ROOT↔journal 交叉校验归 WP-08；未注入验证，WP-08 前不得宣称 fail-closed」〔旧表述引文〕 | `spec.md §13.6` 残留表、`note.md §6.1`、`tasks.md §5 R-10` | **LAND：非 ready 已达成**（WP-08 注入 `degraded`+`CUI-E-213`，`stale=null` 残差） |
| **F-3** | PRE-T3 状态/依赖矛盾：改为「已闭合（收口）」 | `tasks.md §1 PRE-T3` | **已处置** |
| **F-4** | closeout ID 冲突：主线程项改名 `PRE-G2-CLOSEOUT`；双丢案保留 `PRE-G2` | `tasks.md §1/§1.1/§4`、`note.md §1.2` | **已处置** |
| **F-5** | §8.2 首注与勾选项文字统一为「独立核验已闭合；待 GN-004 盖章」 | `checklist.md §8.2` | **已处置** |
| **F-9** | PRE-F5（f38）补入 spec/tasks，与 checklist 对齐 | `spec.md §13.6`、`tasks.md §1 PRE-T1b` | **已处置** |
| **F-6** | 假设清单单表化（已验证/推断/未验证分列） | `spec.md §13.8.1` | **已补** |
| **F-7** | 独立集按冲突图形式化推导 | 本文 §4 + `test_reports/f37/drift/anchor-discovery/wp01/f7/wave_derive.py` | **已补齐（2026-11-13），待 GN-004 复核** |
| **F-8** | WP-03..08 点级 brief 全覆盖 | 本文 §10（含 §10.7 契约对齐/缺口） | **已补齐（2026-11-13），待 GN-004 复核** |
| **F-12** | 8 处旧文字「GN-004 未跑 / ID 待回填」 | `spec.md §13.0/§13.6`、`checklist.md §1/§4/§7`、`tasks.md §3`、`note.md §10` | **已处置** |
| **F-13** | PRE-T2 与 PRE-T3 状态/依赖矛盾 | `tasks.md §1` | **已处置**（T2=已闭合，复核归 T5；T5=未闭合待复核） |
| **F-14** | `_restore_publisher_from_journal` 区间 575–649（verify/**） | 四锚未复制；引用一律 575–649 | **已核对** |
| **F-15** | G-7/F-2 去向 + F-7/F-8 准入门 | `spec.md §13.5 C-AD-18`、`tasks.md §2 WP-01/WP-08`、`checklist.md §1/§4` | **已归口**（LAND：G-7 非 ready 已达成；F-2 已消费 `missing_content`） |
| F-2 / F-10 / F-11 | F-2（`compat.verify` **已消费** `missing_content`；WP-08 通道 A + 独立核验闭合）；〔旧表述引文〕「F-2（`compat.verify` 不消费 `missing_content`）归 WP-08（消费）或显式接受『仓内无生产消费者』」；F-10/F-11 随 GN-004 原文与收口包 | `tasks.md §2 WP-08`、`note.md §6.2` | F-2 已闭合（LAND）；F-10/F-11 待复核 |

---

## 10. F-8：WP-03..08 点级 brief（最小执行卡；2026-11-13 L0-A 叶补）

- 性质：**执行卡 / 设计层**，不是闭合声明，不产生任何 PASS；6 个 WP 三值状态见 `tasks.md §7`。〔旧表述引文〕「6 个 WP 的三值状态仍一律「未开始」」。
- 上游：`spec.md §13.1/§13.2/§13.5/§13.8`、`tasks.md §2/§2.1`、`gap-plan.md §3/§4`、本文 §1.1/§2/§3/§4。
- 字段口径：每卡固定 10 项 —— **输入 / 输出 / 接口·契约消费 / 验收判据（C-AD） / 失败回退 / 写面允许 / 写面禁止 / 依赖 / 证据落点 / 时间墙**。
- 契约纪律：`public/schema/**` 只读；**任何字段缺口一律登记「回 WP-01 s0601」**，本叶**未加字段、未改 spec**（缺口见 §10.7）。

### 10.0 通用约定（所有 WP 共用，避免每卡重复）

| 项 | 约定 |
|---|---|
| 唯一测试入口 | `test_reports/_harness/test_entry_adapter.py`；禁直跑探针/vitest/playwright；六值状态 `PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT` |
| 证据九件套 | `result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json` |
| 时间墙 | case ≤120s、whole ≤300s、step ≤30s、stall 30s、RSS<1GB、avail≥6144MB、finally 精确清理（`AGENTS §4.13 v46 / §4.16`）；>300s 须人类特定轮授权 |
| 红先证 | 每新增/修改判据须 RED（反事实必 `AssertionError`）+ GREEN 两跑；器械自检先于结论 |
| 证据根 | `test_reports/f37/drift/anchor-discovery/impl/<wp>/`（与既有 `impl/` 同域） |
| 禁碰 | dev/live 实例、共享核/桥、人类 Cherry、`.anchors/**`、`.eureka/**`、根 `AGENTS.md`、`current-note.md` |
| 组级前置 | 各 WP 由对应组 lead（GL-A/GL-B/GL-C）拉起；委派 prompt 须逐字携带 G0 召回块；本卡不替代组级基线 |

### 10.1 WP-03 分片索引 + 注入（GL-B 叶，P0，W3）

| 项 | 内容 |
|---|---|
| **输入** | WP-01 冻结的 `AnchorRecord` / `InjectionSegment`；WP-04 在 W2 交付的「事件→claim 边界」与候选行流；GL-B 组级的分片路由口径（hash / scope）；1e4/1e5/1e6 语料（复用 `gap` 实验语料） |
| **输出** | ① hash/scope 分片 SQLite 索引（片内 path 索引，跨片范围查询 O(log A + k)）；② `InjectionSegment` **唯一 formatter**（版本头 / path 排序 / `anchor_id` 去重 / `coverage` 完整 / `k>500` 显式 `k_truncated`）；③ memory 后端 ≤1e5 缓存 + 超限落盘切换；④ 分片路由与跨片查询 |
| **接口·契约消费** | 写 `AnchorRecord` 索引行；**产出** `InjectionSegment`（N1 归属）；只读 `ShardManifest`（`generation/rows/status` → `coverage.not_ready_count`）；只读 `ChangeRecord`（`op/path` 驱动 Δ） |
| **验收判据（C-AD）** | **C-AD-2**（稳态 O(1)、范围 O(log A+k)、1e5 无 O(N) 热路径；`EXPLAIN … SEARCH USING INDEX` + fullscan/indexed 比 >5 两跑）· **C-AD-3**（`processed==Δ`）· **C-AD-6**（MMR 追加 O(log A)：5000 叶 ms 级 + 旧 Merkle 对照）· **C-AD-10**（五值契约：半片≠完整、超时≠空；红先证）· **C-AD-17**（1e6 实测 / 1e7 best-effort / 1e8 标注不可达） |
| **失败回退** | `single-shard` 开关（≤1e6 退回单库）；保留 partial 证据；跨片查询缺陷回 W3 检查点；**不删组级层** |
| **写面（允许）** | HTM1 索引模块 + 注入 formatter（`modules/模块0_核适配层/u0_hsg_signal.py` 后继索引模块；具体文件由 GL-B 基线与文件级令牌钉死）；`impl/wp03/**` |
| **写面（禁止）** | `public/**`（只读消费）、CUI 内容/版本/回滚实现、HTM1 D2 抽取（WP-04 面）、`.anchors/**`、cherry、`.trae/**`、`.eureka/**`、根 `AGENTS.md`、`current-note.md`、兄弟叶证据目录 |
| **依赖** | WP-01；WP-04（W2，`04→03`）；与 WP-02 可并行（写面不相交）；与 WP-07 互斥（同 schema，W4 后接） |
| **证据落点** | `impl/wp03/` 九件套 + `explain.txt` + `fullscan_vs_indexed.json` + `mmr_5000.json` + `f701_visible.json`（供 C-AD-1 交叉引用） |
| **时间墙** | case ≤120s（1e6 query / segment k100 / Δ100 各一案）；whole ≤300s；1e7 分片构建 >300s 须人类特定轮授权；stall 30s、RSS<1GB、avail≥6144MB |

### 10.2 WP-04 D2 边界（GL-B 叶，P0，W2）

| 项 | 内容 |
|---|---|
| **输入** | 桥映射后的 `ChangeRecord` 事件流；WP-01 契约；D2 头探针（≤4KB 同句柄读）；5 份 F701 回归语料（C-AD-1 最小反例集）；OQ-R（>4KB 策略）裁决 |
| **输出** | ① D2 ≤4KB 头探针 + claim 抽取；② 事件消费（事件带 `anchor_id`/`content_oid`，缺则消费侧取 bytes）；③ `delete` before-image 处理；④ >4KB 显式策略（可见 / 降级 / 盲区标记）；⑤ 候选按 `PendingCandidate` 语义落库（**不写 `.anchors`**） |
| **接口·契约消费** | 消费 `ChangeRecord`（`op` 归一、非法 op 拒绝、`rename` 需 `from`、`delete` 需 `before_hash`）；产出 `AnchorRecord` 语义的候选行 + `PendingCandidate`；**不得**产出 `InjectionSegment`（formatter 归 WP-03） |
| **验收判据（C-AD）** | **C-AD-1**（任意路径声明锚点可发现；5 份 F701 前后对照）· **C-AD-5**（发现只产候选；无 Homura 正式化不得影响闭合：pending→preflight 拒绝） |
| **失败回退** | D2 磁盘重读 fallback（拿不到事件字节则回读磁盘，并标 DEGRADED）；>4KB 不可探 → 显式盲区（不得当"无锚点"） |
| **写面（允许）** | HTM1 D2 抽取实现 + 事件消费点（GL-B 文件级令牌）；`impl/wp04/**` |
| **写面（禁止）** | `public/**`、CUI 内容/版本实现、HTM1 索引存储（WP-03 面）、**`.anchors/**`（任何直写）**、cherry、`.trae/**`、`.eureka/**`、根 `AGENTS.md`、`current-note.md` |
| **依赖** | WP-01；与 WP-03 同文件互斥且顺序 `04→03`；>4KB 实现受 OQ-R 裁决约束（人类否决则按 §13.7 Q14「影响」列调整） |
| **证据落点** | `impl/wp04/` 九件套 + `f701_recall.json`（5 份对照）+ `oversize_cases.json` + `anchors_write_scan.txt`（供 C-AD-13 交叉引用；C-AD-13 主验收归 WP-08，§13.5 列 WP-04/WP-08 共担） |
| **时间墙** | case ≤120s；whole ≤300s；stall 30s；RSS<1GB；avail≥6144MB |

### 10.3 WP-05 变更源四值（GL-A 叶，P0，W4）

| 项 | 内容 |
|---|---|
| **输入** | WP-02 冻结的持久化接口（journal/CAS/tree/checkpoint 水位、批提交、缓存 seq/offset）；WP-03 的索引与注入口径；`rdcw_watcher` 原型溢出观测点（`gap/wp4_source/rdcw_watcher.py:199-207`）；`AnchorRecord.source_state` + 8 态机（§13.3） |
| **输出** | ① `count==0` → 显式 overflow + rebaseline 触发（不得当正常读取）；② 目录事件分类（`add/modify/delete/rename` 归一）；③ 周期对账入口（预算档 Q11/Q12：20k files / 64MiB / 15–20s 每片）；④ 四值/8 态状态机（`transition()` 走 40 条白名单，表外拒绝且不写状态）；⑤ 停机窗口 STALE/DEGRADED 显式 |
| **接口·契约消费** | 写 `AnchorRecord.source_state` 与 `ChangeRecord.source`；`transition()` 只沿白名单；产出「状态 → 注入行为」映射（`allow/annotate/annotate_only/deny`）；不写 `InjectionSegment` 本体 |
| **验收判据（C-AD）** | **C-AD-4**（回绕/降级/失联显式四值，无静默 FRESH）· **C-AD-8**（Homura 停摆 A2/A3 仍发现、候选>0 + DEGRADED；与 WP-08 共担）· **C-AD-9**（8 态 40 合法/16 非法、表外拒绝；与 WP-01 共担）· **C-AD-11**（watcher-only 永不 FRESH；停机 50 变更 case）· **C-AD-12**（D1–D8 每类闭环；与 WP-08 共担） |
| **失败回退** | 仅轮询模式（UNKNOWN/DEGRADED，不宣称 FRESH）；四值误判 → 提高对账频率 + 强制 DEGRADED；保留旧索引只读 |
| **写面（允许）** | `rdcw_watcher` 侧、CUI D3 / 四值状态机、周期对账入口；`cui/core/runtime.py` **状态机区段（WP-02 冻结接口之后）**；`impl/wp05/**` |
| **写面（禁止）** | `cui/core/runtime.py` 持久化区段（WP-02 面）、HTM1 索引实现、`.anchors/**`、`public/**`、cherry、`.trae/**`、`.eureka/**`、根 `AGENTS.md`、`current-note.md` |
| **依赖** | WP-02（W2）+ WP-03（W3）；与 WP-06 组内串行（`05×06`）；与 WP-02 同文件但已在不同波次 |
| **证据落点** | `impl/wp05/` 九件套 + `four_value_matrix.json`（状态×case）+ `overflow_cases.json` + `stop_window_50.json` + `transition_56.json` |
| **时间墙** | 停机 50 变更 case ≤120s；whole ≤300s；对账单轮（Q11 300s/轮）须拆片进单案墙；stall 30s；RSS<1GB；avail≥6144MB |

### 10.4 WP-06 冷启动分片（GL-A 叶，P1，W5）

| 项 | 内容 |
|---|---|
| **输入** | WP-02 的批/分段接口与 checkpoint；WP-03 的分片索引与 manifest 口径；1e5 基线语料；PRE-F4 的 `coverage=partial`（元数据级）与 **G-4 残留**（`complete` 由调用方声明，无 `ShardManifest`） |
| **输出** | ① per-shard `ShardManifest`（`shard_id/generation/rows/max_anchor/status/root_hash/input_watermark`）；② 后台构建 + 断点续跑（resume）；③ reader `not_ready` 读闸（五值 `ok/not_ready/timeout/failed/corrupt`）；④ 发布纪律（`tmp→fsync→rename`，旧代 ≥1 只读回退） |
| **接口·契约消费** | 产出 `ShardManifest`；消费 `AnchorRecord`（片内行）；读侧契约映射 I-7（`items==0` 时联合判定 `not_ready_count/timeout_count`）；**不改 journal 帧** |
| **验收判据（C-AD）** | **C-AD-7**（索引可删重建、O(N) 可断点续读、`final==unique==N`、`dup==0`）· **C-AD-10**（五值契约半片≠完整、超时≠空；与 WP-03 共担）· **C-AD-17**（1e5 baseline ≤5s 实测、1e6 分级；与 WP-03 共担） |
| **失败回退** | 半片 → 丢弃未发布代际、complete 片保留；resume 不可用 → 同步基线（不推荐，显式标注） |
| **写面（允许）** | CUI 基线分片 / manifest 层（`cui/core/checkpoint.py` **manifest 层**）、HTM1 reader 契约消费点；`impl/wp06/**` |
| **写面（禁止）** | journal 帧格式、`AnchorRecord` 索引存储（WP-03 面）、`public/**`、`.anchors/**`、cherry、`.trae/**`、`.eureka/**`、根 `AGENTS.md`、`current-note.md` |
| **依赖** | WP-02 + WP-03；与 WP-05 串行；G-4 在本叶闭合 |
| **证据落点** | `impl/wp06/` 九件套 + `manifest_set.json` + `resume_final_unique.json` + `not_ready_three_way.json`（半片/超时/complete） |
| **时间墙** | 1e5 baseline case ≤120s；构建期注入 ratio 采样在单案墙内；whole ≤300s；1e7 分片 >300s 须授权；stall 30s；RSS<1GB；avail≥6144MB |

### 10.5 WP-07 多写者（GL-C 叶，P1，W4）

| 项 | 内容 |
|---|---|
| **输入** | WP-03 已验收的 HTM1 sqlite schema；WP-02 已冻结的 CUI WAL/NORMAL 参数（**不得改**）；OQ-O / Q13 裁决（单写者 + `BEGIN IMMEDIATE`/busy_timeout + 显式 busy） |
| **输出** | ① 单写者约束 + `BEGIN IMMEDIATE` + `busy_timeout`；② HTM1 `apply_changes` 写路径保护（版本列**或**立即事务，二选一须在本叶报备并留痕）；③ 崩溃后 `integrity_check=ok` |
| **接口·契约消费** | 写 HTM1 `apply_changes` 版本列 / CUI 事务参数；消费 `ChangeRecord`（幂等重复单列，不并入 `accepted`）；**不得改索引 schema**（改则回 WP-01） |
| **验收判据（C-AD）** | **C-AD-15**（`accepted==applied+explicitly_rejected`，幂等重复单列；两写者 20/20 + naive RMW 反例红先证） |
| **C-AD-19（W-VERIFY-1）** | 顺序两实例（A close 后 B open）+ 锁关闭反事实：并集 40/41；RED_OLD 21；CONTROL_RELOAD 41；第二写者 busy；不承诺真实多写者；R4 残差。 |
| **失败回退** | 仅单进程（关闭多写者，争用显式 busy，不重试吞掉）；`integrity_check != ok` → 隔离该库并回 W4 检查点 |
| **写面（允许）** | CUI sqlite 事务/锁写路径、HTM1 `apply_changes` 版本列；`impl/wp07/**` |
| **写面（禁止）** | WAL/NORMAL 参数（WP-02 冻结）、HTM1 索引 schema（改则回 WP-01 s0601）、语义裁决、`.anchors/**`、`public/**`、cherry、`.trae/**`、`.eureka/**`、根 `AGENTS.md`、`current-note.md` |
| **依赖** | WP-03（W3）+ `02→07` 前置（WP-02 W2 已验收）；与 WP-05 同波（写面不同） |
| **证据落点** | `impl/wp07/` 九件套 + `two_writer_20.json` + `naive_rmw_red.json` + `integrity_check.json` + `busy_events.json` |
| **时间墙** | 两写者 20/20 case ≤120s；kill/崩溃恢复 case ≤120s；whole ≤300s；stall 30s；RSS<1GB；avail≥6144MB |

### 10.6 WP-08 对账 / 边界（GL-C 叶，P2，W6）

| 项 | 内容 |
|---|---|
| **输入** | W1–W5 全部产物；桥映射器与双投影；**G-7**〔旧表述引文〕（ROOT↔journal digest 未实现，registry 缺失 + ROOT 篡改仍 ready）→ **LAND 已落非 ready（`stale=null` 残差）**；**F-2**〔旧表述引文〕（`compat.verify` 不消费 `missing_content`）→ **LAND 已消费**；**R-8**（`tree.apply` 无 rename，`tree.py:788-824`）；OQ-R（>4KB）、Q8（rename 配对）、Q16（时钟漂移） |
| **输出** | ① `last_cui_seq/last_root` 双投影水位对账器；② rename 一等语义（`content_oid`+size 配对 / 跨卷非原子 / case-only 由对账发现）；③ >4KB 策略落地；④ crc32c；⑤ fs 退役开关；⑥ **ROOT↔journal digest 交叉校验（G-7）**；⑦ **`compat.verify` 消费 `missing_content`** 或显式声明「仓内无生产消费者」（F-2）；⑧ `healthz` O(1) |
| **接口·契约消费** | 消费 `ChangeRecord`（`rename/cross_volume/case_only`）、`ShardManifest`（`input_watermark`）、`AnchorRecord.source_state`（8 态可观测）；产出对账结论；**不得改索引 schema** |
| **验收判据（C-AD）** | **C-AD-5**（与 WP-04 共担）· **C-AD-8**（停摆 DEGRADED，共担）· **C-AD-12**（D1–D8 闭环 + PRE-F1..F4 销号，共担）· **C-AD-13**（非 Homura 写 `.anchors`=0 + 三条直写路径退役）· **C-AD-14**（preempt p95≤50ms / 注入 ratio≤2.0 / slice≤20s / RSS<1GB **四项同时**成立）· **C-AD-16**（8 态全覆盖观测 + healthz O(1)）· **C-AD-18**（ROOT↔journal digest 不一致 ⇒ 非 ready / 显式 `stale`；G-7 注入 + 消融） |
| **C-AD-19（W-VERIFY-1）** | 顺序两实例+锁关闭反事实：GREEN 承重 = RED↔CONTROL（仅 reload 开关）；不承诺真实并发多写者；证据 `impl/wp07/cad19/**`。 |
| **失败回退** | 逐项 feature flag 关闭；对账不一致 → 保持只读 + 显式 `stale`，不静默、不自动洗白 |
| **写面（允许）** | 桥映射/水位、HTM1 对账器、边界硬化点、`compat.verify` 消费点；`impl/wp08/**` |
| **写面（禁止）** | 索引 schema、语义裁决、`.anchors/**`、`public/**`、cherry、`.trae/**`、`.eureka/**`、根 `AGENTS.md`、`current-note.md`、WAL/NORMAL 参数 |
| **依赖** | 全部（W1–W5）；无后继 WP（后接 LAND-VERIFY） |
| **证据落点** | `impl/wp08/` 九件套 + `reconcile_watermark.json` + `rename_cases.json` + `boundary_cases.json` + `perf_regression.json` + `g7_injection.json`（含消融）+ `anchors_write_scan.txt` + `healthz_timing.json` |
| **时间墙** | 对账 slice ≤20s、四项指标探针单案 ≤120s；1e6 性能回归 whole ≤300s；超墙须人类特定轮授权；stall 30s；RSS<1GB；avail≥6144MB |

### 10.7 与 WP-01 五类契约字段对齐 + 字段缺口登记

**对齐表**（`spec §13.2.1–§13.2.5`；◐ = 部分可表达但语义不精确）：

| WP | 消费 | 产出 | 依据 | 缺口 |
|---|---|---|---|---|
| WP-03 | `AnchorRecord`、`ShardManifest`（只读）、`ChangeRecord`（只读） | `AnchorRecord` 索引行、`InjectionSegment` | §13.2.2 / §13.2.3 / §13.2.5 | — |
| WP-04 | `ChangeRecord` | `AnchorRecord` 候选行、`PendingCandidate` | §13.2.1 / §13.2.2 / §13.2.4 | **F8-G1** |
| WP-05 | `ChangeRecord`、`AnchorRecord` | `AnchorRecord.source_state`、状态迁移记录 | §13.2.2 | **F8-G2** |
| WP-06 | `AnchorRecord` | `ShardManifest`、读侧五值 | §13.2.5 | — |
| WP-07 | `ChangeRecord` | HTM1 行写路径（事务/版本） | §13.2.1 / §13.2.2 | **F8-G3** |
| WP-08 | `ChangeRecord`、`ShardManifest`、`AnchorRecord` | 对账水位 / 状态观测 | §13.2.1 / §13.2.5 | **F8-G4** |

**缺口登记（全部 = 「回 WP-01 s0601」，本叶不加字段、不改 spec）**：

| ID | 缺口 | 影响 | 未决时的降级（可执行但不精确） |
|---|---|---|---|
| **F8-G1** | >4KB 的「可见 / 降级 / 盲区」标记无字段载体：`ChangeRecord` 无 size/oversize，`AnchorRecord` 无 visibility，`InjectionSegment.items[]` 无该维度 | WP-04 的 >4KB 策略无法逐条传到注入面 | 只能落 `source_state=DEGRADED` 做片级降级，注入面无法逐条区分 |
| **F8-G2** | overflow / rebaseline 变更源事件无契约载体（只有 `source_state` 状态，无 reason/水位字段） | WP-05 overflow 只能以状态表达，审计链缺事件级原因 | 以 `source_state=STALE(rebaseline_required)` + U1 事件账本旁证（须契约侧说明） |
| **F8-G3** | HTM1 行级「写者 / 版本」字段缺（`AnchorRecord.generation` 是代际，不是行版本） | WP-07 若走版本号方案缺字段 | 退 `BEGIN IMMEDIATE` + `busy_timeout`（不需新字段）⇒ **不阻塞 W4** |
| **F8-G4** | 桥侧「上一轮已对账水位」`last_cui_seq/last_root` 不在 5 类契约内 | WP-08 对账水位落点未定 | 声明为桥内部状态（不入契约）或由 `ShardManifest.input_watermark` 近似 |

> 本叶只**登记**缺口；是否扩字段、取何名、MINOR/PATCH 级别均由 WP-01（s0601 + Geass + 人类）裁决。**禁止**在任何 WP 内就地加字段（§3 最后一行）。
>
> **复核时点（只读交叉核对，2026-11-13 21:08；GN-004 复核后更正）**：兄弟叶 L0-B 的 `wp01/contracts/*.schema.json` 草案**字段面与 spec §13.2.1–§13.2.5 主体一致**（`anchor_record` 11 字段 / `change_record` 12 / `injection_segment.items` 6 / `shard_manifest` 8 / `pending_candidate` 20），另有 **4 项派生新增**（`error_code` / `complete_shard_count` / `k_total` / `k_included`，由 `failed(error_code)`、I-7、截断计数要求派生，已登记 `CHANGELOG.draft.md §4`，GN-004 O-7）；**上述 4 个缺口在草案层同样成立**。草案会继续演进，终态以 WP-01 s0601 定稿为准；本叶不据此宣称契约冻结。
>
> **WP-09（F-7 之外新增节点）**：本表 5 类契约对齐覆盖 WP-03..08；**WP-09 不新增契约字段**（仅优化 `cui/root/tree.py` rebuild 热路径，pack on；不涉 `public/schema`），故不在对齐表列行。详见 `tasks.md §2.1` 与 `checklist.md §9.3`。

### 10.8 本节的未闭合项与写面边界

| # | 项 | 状态 | 说明 |
|---|---|---|---|
| 1 | §9 表 F-7 / F-8 行 | **已同步（GL-L0，2026-11-13）** | 已由 GL-L0 在 F-7/F-8 区段更新为「已补齐，待 GN-004 复核」；〔旧表述引文〕保留在 §9 原行上下文 |
| 2 | §1.1 末尾 F-8 注 | **已同步（GL-L0，2026-11-13）** | 已由 GL-L0 更新为「已于 2026-11-13 补齐（见 §10）」，并保留〔旧表述引文〕 |
| 3 | §8.1 第 2/4 项 | **未同步（超写面）** | 仍写「L1 宽度 3」，已被 §4 形式化结果（宽度上限 2、6 波）取代 |
| 4 | 6 份 brief 的性质 | **执行卡，不是闭合** | 不产生 PASS、不改变任何 WP 三值状态；〔旧表述引文〕「仍「未开始」」→ 现行状态见 `tasks.md §7`（已执行 / LAND 审查完成（[V] 已接受）） |
| 5 | F8-G1..G4 | **待 WP-01 裁决** | 全部「回 WP-01 s0601」；本叶未加字段 |
| 6 | 时间墙数值 | **未实测** | 取自 `AGENTS §4.13/§4.16` 硬上限；各 WP 实际墙值须在落地批 `time_wall.json` 回填 |
| 7 | 灵敏度变体 V1–V5 | **登记不采用** | 5 波 / 宽度 3；仅在 GL-B 发文件级令牌并接受 `03` 先冻结存储时合法（GL-B 裁决，非本叶） |
