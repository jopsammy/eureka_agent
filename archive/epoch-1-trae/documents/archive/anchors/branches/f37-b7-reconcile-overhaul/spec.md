# f37 · B7 对账重构（LDR 分层派生对账）· 定形面（spec.md）

> **2026-10-30 升级**：本目录已冻结为 predecessor；活跃计划 = [f37-homura-s-gun](../f37-homura-s-gun/spec.md)。本文件仅作历史基线，不再新增 W1–W7 工作。

> **状态：已批准基线 v1.2 + 实施进行中（2026-10-29 现状对齐）。** 四锚 v1.2 基线仍有效；W1–W7 主体已实施（W1–W6 代码/测试、W7-02 SI、W7-03 共享手动 tick），**W7 共享真实回合未跑、B7 未闭合、CH-1 仍 `awaiting_human`**。本文件只做规划与约束定形；**不宣称任何闭合**。当前进度摘要 = `tasks.md §十三` / `checklist.md §九`。
>
> **支线定位**：独立新支线 `f37-b7-reconcile-overhaul`（下称 f37 或 B7 支线），与 f27（集群树产品线）/ R9（W1-β 人类活测波次）**分开闭合**。B7 是 R9 人类活测的**前置基础设施门**，但**不并入 R9 闭合**，R9 也**不代 B7 闭合**。
>
> **实施档位**：人类已批准 **完整档（Tier B）**，**独立支线**，执行上是 **W1–W7 并行工作流**，**不是「先 T0 再 T1」串行提交**；**不采用**分阶段/最小档。执行上按**工作流 DAG + 写面互斥 + 资源门**并行推进；只有 W7（集成/live）是串行收口。
>
> **写前闸门（s0401，历史 v1.2 记录）**：目标 = `.trae/specs/f37-b7-reconcile-overhaul/**`（工程交接锚点）+ `test_reports/f27/r9/audit/B7_TOPO.md`（证据域摘要）；动作 = 状态对齐编辑，不覆盖、不删除、不移动任何既有文件；命中场景 = **工程交接锚点**；判定 = **ALLOWED**；历史三值 = 未闭合（v1.2 基线）；**当前三值/证据见 `tasks.md §十三` / `checklist.md §九`**。`public/**`、`.trae/rules/**` 不在本次写面内。
>
> **依据**：
> - `.trae/documents/20261028_模块0_B7裁决与f37基线.md`（Lead 收口档；Lead 同步产出）
> - `.trae/documents/20261028_模块0_B7对账重构设计与裁决.md`（裁决点 + Tier B 批准）
> - `test_reports/f27/r9/audit/B7_ARCH_DESIGN.md`（LDR 五层 / 七定理 / 故障矩阵 / 决策点 F1–F10）
> - `test_reports/f27/r9/audit/BRIDGE_SPIN_AUDIT.md`（根因正本）
> - `AGENTS.md §4.15/§4.16/§4.17`、`rules-7 §八/§十一`、`rules-5`、`rules-6`
> - 代码接缝：`modules/模块0_核适配层/{u0_governance_consumer.py,u0_http_bridge.py,u0_bridge_standalone.py}`、`modules/模块1_治理事件日志/u1_governance_ledger.py`、`modules/模块2_状态投影引擎/u2_upgrade_reconcile.py`

---

## 〇、三段交接（跨断面最小依赖集）

### (1) 工程过程

1. 读裁决档、LDR 设计正本、桥自旋根因正本，复核机制链与关键数字（账本 10,107 行 / 5,042,539 B；单次 replay 9.345 s；86 锚点；12 条永久不一致；6,486 条 B7 注记；日志 699,475,144 B / 6,875,118 行；09-26 起 3,149 趟、今日 122 趟）。
2. 读现有四锚样板（f34 / f27 / R9 拓扑规划），对齐 spec/topology/tasks/checklist 的写法、三段交接、三值状态与 subagent 台账字段。
3. 只读核对代码接缝：`u0_governance_consumer.py:273-280/2572-2574`（无合并 submit + 无界线程池）、`u1_governance_ledger.py:160-204`（全量逐行 jsonschema）、`u2_upgrade_reconcile.py:289-479`（恒 None 投影 + 逐 ref replay + 每趟 append）、`u0_http_bridge.py:3363-3418`（日志无轮转）、`u0_bridge_standalone.py:260-294`（guard 不看 CPU/队列）。
4. 形成**工作流 DAG**（W1–W7，非阶段序列）、写面互斥、并行宽度、依赖链、语义决策门（W4 的 G1/G2 两个子门）、与 R9 的边界。
5. 产出本目录四锚草案 + `test_reports/f27/r9/audit/B7_TOPO.md` 摘要；**只派了 G-F37-0 设计审查（GN-004）**，未派实现 subagent。
6. 2026-10-28 人类最终裁决 1–7 落锚；四锚升 v1.2（已批准基线，实施未启动）。

### (2) 交接状态

- **状态 = 实施进行中 / B7 未闭合**（2026-10-29 现状对齐）：W1–W6 代码与测试已落地；W7-02 SI 私面绿；W7-03 共享 8770 手动 tick 绿，**共享真实回合尚未执行**；W7-01/04/05（共享回滚）/06 未闭合。
- 四锚齐（spec / topology / tasks / checklist），基线 v1.2 有效；语义门 G-SEM 已闭合（G1-C + G2-A）；CH-1 已裁（`.pyi` MINOR，**s0601 仍 `awaiting_human`**）、CH-2 暂缓。GN-004 G-F37-0 r1 BLOCK → r2 CAUTION-PASS；G-F37-1 已闭合；G-F37-2 语义门已裁；**G-F37-3/G-F37-4 未执行**。
- 下一接续点：**等待人类指令**；先更新最终真实回合探针判据（等 B7 trip/watermark，不等 `step.ended`），再按 120s 硬墙跑一次；不得自动重试。
- 已派实现：W1–W7 工作流（主线程/分叶）、W7 修复组（`ses_e78791654ffeQN21ITKIpDD4aR`）、独立复核（`ses_e78198006ffeaPJKrLXNkASKE0`）；详细 task_id/证据 = `tasks.md §十三` / `checklist.md §九`。

### (3) 最终结果（本轮产物）

| 产物 | 路径 | 性质 |
|---|---|---|
| 定形面 | `.trae/specs/f37-b7-reconcile-overhaul/spec.md` | 已批准基线 v1.2（2026-10-28） |
| 结构面 | `.trae/specs/f37-b7-reconcile-overhaul/topology.md` | 已批准基线 v1.2（2026-10-28） |
| 执行面 | `.trae/specs/f37-b7-reconcile-overhaul/tasks.md` | 已批准基线 v1.2（2026-10-28） |
| 证据面 | `.trae/specs/f37-b7-reconcile-overhaul/checklist.md` | 已批准基线 v1.2（2026-10-28） |
| 拓扑摘要 | `test_reports/f27/r9/audit/B7_TOPO.md` | 摘要，非闭合证据 |

> 本轮**没有**实现、没有测试执行、没有 live、没有契约变更、没有锚点回写；因此除「四锚已升 v1.2 基线」外，**无任何可判绿的产出**。

---

## 一、目的与 Why

### 1.1 一句话目的

把 B7 从「每个 step 在桥进程内把整本账本重算 86 遍」改为：

**账本增量折叠（O(Δ)）+ 锚点每趟全扫（O(A)，便宜且安全）+ 分段哈希/manifest 完整性 + 独立低优先级 worker（进程隔离、有界合并）+ 仅在「结论依据」变化时写一条注记 + 桥只留 O(1) 脏标记与只读状态面。**

### 1.2 现场问题（为什么必须做）

| 事实 | 数值 / 证据 | 后果 |
|---|---|---|
| 单次 replay | 9.345 s / 10,107 行（逐行 jsonschema） | 单锚点回放已到 10 秒级 |
| 单趟 | 86 × 9.345 s ≈ **804 s ≈ 13.4 min** | 每个 step 排队一趟，消费速率 1/9 min |
| 生产/消费 | step ≈ 1/80 s；消费 ≈ 1/9 min | 队列无界增长（容量无上限） |
| CPU | 单核 95–100%；0 客户端仍 100% | 桥请求路径被 GIL 饥饿，healthz 67–104 ms |
| 账本正反馈 | 每趟固定 +12 条注记；6,486 行 / 仅 12 ref（每 ref 538–542） | 账本越大，下一趟越慢；占全账本 64% |
| 历史规模 | 09-26 起 3,149 趟；今日 122 趟；日志 699 MB / 6.87M 行无轮转 | 不是偶发；是常态化算力占用 |
| 语义空洞 | GN-004 恒 None；74 个「一致」中 66 个是空洞一致；12 条永久不一致；58 条审查结论与 86 锚点交集 = 0 | 性能修复若不改证据模型，修得越快正反馈越快 |

> 根因不是「V1 之后才出现」，也不是「死循环」；是长期代码结构：**O(锚点 × 账本行) + 无合并 + 无去重 + 桥内执行**。见 `BRIDGE_SPIN_AUDIT.md §0/§8`。

### 1.3 第一性原理：增量用在贵维度，全扫用在便宜维度

- **贵的维度 = 账本行数 M**：10k→1M；实测 `c_schema = 924.6 µs/行`，`c_json = 7.81 µs/行`。⇒ 必须**增量**（字节水位 + per-ref fold），把 M 从每趟热路径结构性移除。
- **便宜的维度 = 锚点数 A**：A=86；`c_stat = 5.8 µs/锚点`，全量 hash <5 ms。⇒ **每趟全扫**，不做细粒度 dirty tracking。
- **理由**：细粒度 dirty tracking 是**正确性风险**（漏标记 = 漏检）；全扫 A 在当前规模只有毫秒级。把风险放在「必须增量」的地方，把简单放在「可以全扫」的地方；A=1k/10k 有显式拐点（目录通知/回退全扫），不靠猜。
- **下界**：任何正确增量器必须读每段新字节并观察每个锚点 ⇒ `Ω(Δ + A)`；LDR 达到 `O(Δ + A + D + 段数)`，在无 OS 通知约束下渐近最优。

### 1.4 为什么这不是局部补丁

只看单点会得到错误结论：

| 只做 | 能解决 | 留下的结构问题 |
|---|---|---|
| 去掉逐行 schema | 118× | 仍是 `O(A×M)`；1M 仍需 680 s/趟 |
| 单遍分桶 | `O(M)` | 1M 8.4 s/趟；@1/s 饱和 |
| 提交合并 | 队列不炸 | μ 不变；仍烧一核；滞后 13 min |
| 注记去重 | 账本不涨 | 无 span/解除/观测分离；证据模型未改 |
| GN-004 接线 | —— | 与 12 条交集 = 0，对它们零效果 |
| 日志轮转 | 磁盘 | 不解决 CPU |

LDR 同时改变**算法**（M 移出热路径）、**证据模型**（按依据发射，不按趟采样）、**执行拓扑**（进程隔离 + 有界合并）、**完整性模型**（段哈希 + manifest + 一次历史校验）。四者互相支撑：没有进程隔离，快引擎仍抢 GIL；没有去重，快引擎会加速账本正反馈；没有完整性，读侧降级会削弱防线。**这是架构改写，不是六条补丁的集合。**

### 1.5 为什么「完整但并行」优于「分阶段串行」

- **语义顺序风险**：Tier C 的「先止血/去重 → 再完整性 → 再增量 → 再隔离」会在中间窗口产生「引擎变快、证据模型未改」的状态；按定理 7，注记率可从 1,464 行/日涨到 207,360 行/日（观测频率口径；W=5s 时 142×）。完整档一次性把证据模型与成本模型对齐，避免这个反噬窗口。
- **接口返工**：分阶段会先做「无 manifest 的 replay」再改「manifest 水位」、先做「桥内合并器」再改「worker 进程」，每次都要重做接口与测试。完整档从一开始就按最终五层切分，W1/W2/W3 可并行。
- **集成次数**：分阶段至少 4 次独立集成 + 4 次 GN-004 + 4 次 live 窗口；完整档只有 1 次总集成 + 1 次 live 窗口（W7）。
- **回滚不等于分阶段**：完整档仍按层提供独立开关（引擎/去重/manifest/fold/worker），回滚粒度不比分阶段粗。

---

## 二、不变量（I1–I10）

> 所有实现、测试、审查都以本表为准；任一不变量被违反，不得宣称「一致」或「闭合」。

| # | 不变量 | 可检验含义 | 证据形态 |
|---|---|---|---|
| **I1** | Append-only | 已写事件不可改/删；历史可独立审计；B7 不回写、不重排、不删除历史 | 文件字节前后对比；无 update/delete API；审计工具只读 |
| **I2** | 确定性 | 同一 `(L, A, P)` ⇒ 同一五字段结论；`P = policy_version` | 差分测试：fold 结果 == 全量 replay；随机前缀 ≥50 组 |
| **I3** | 收敛性 | 任一变化后 ≤ `2μ + W` 内反映（μ=单趟成本，W=限速窗） | 时序测试；lag gauge；负载敏感标注 |
| **I4** | 不干扰 | 对账成本不得改变桥请求路径 p99 | worker 满载时 healthz p99 <100 ms；0 客户端 CPU 回落 |
| **I5** | 证据幂等 | 每个「结论依据」区间恰好一条开放证据；解除有事件；重复观测不放大账本 | basis_key / annotation_span / 解除事件；第二趟 append=0 |
| **I6** | 可重建 | 所有派生状态可由 `L + A` 重建；删索引只变慢不变错 | 删 SQLite 重建后同结论同 span |
| **I7** | 完整性 fail-closed | 字节被改/截断/不合契约 ⇒ **不得输出「一致」** | 段 SHA-256 + manifest 守恒 + schema_drift；故障注入 |
| **I8** | 崩溃安全 | 任一点崩溃后要么旧一致态、要么新一致态；不丢检测、不重复爆炸 | 6 点崩溃注入；幂等键；outbox 重放 |
| **I9** | 可分区 | 分片键 = `(账本 realpath, 锚点目录 realpath)`；多实例/多项目互不污染 | 双 worker 单活；多账本隔离测试 |
| **I10** | 诚实 | 「一致」是 evidence-based 四值（SUPPORTED / CONTRADICTED / UNVERIFIED / NO_CLAIM）；未决是 gauge，不是反复事件 | `reason_code` 四值 + `evidence_state` 四值 + `persistentInconsistencies`（=12 可见）+ `supportedCount`（=0 显式） |

---

## 三、范围与非目标

### 3.1 范围内（Tier B 完整档）

| 工作流 | 范围 |
|---|---|
| **W1 完整性 / manifest** | 段表 + 段级 SHA-256 + `sealed_head_hash` + `committed_bytes` + `schema_sha` + quarantine；tmp+os.replace；保留 5 代；历史一次性校验；审计工具 |
| **W2 读模型 / 索引** | SQLite(WAL) 的 `meta/ref_fold/anchor/reconcile/annotation_span/integrity/telemetry`；冷建；`O(Δ)` 增量；字节水位；记忆化；`policy_version`；可重建 |
| **W3 worker / 解耦** | 桥热路径只留 O(1) 脏标记（tick，容量 1，latest-wins）；独立低优先级 worker 进程；outbox → 桥单写者提交；`/api/governance/reconcile` 快照；单实例分片锁；legacy 开关 |
| **W4 语义 / 发射** | `reconcile_from_fold` 保持五字段；basis_key；annotation_span；解除事件；`reason_code` 四值；12 条按 **G2-A**（gauge + span + UNVERIFIED；不做 U3 join/scope/suppress）；历史 span 构建 |
| **W5 可观测 / guard / 日志** | healthz `b7` 块（add-only）；`status.json` / `trips.jsonl`；guard 读 CPU/队列并只重启 worker；日志轮转（归档不删）；B7 独立日志 |
| **W6 验证 / 1M / 混沌** | 合成 10k/100k/1M；差分；崩溃注入；故障矩阵；并发；性能；红先证；回归 |
| **W7 集成 / live / R9 交接** | 代码冻结；**live = ① SI 私面功能 + 性能证据 ② 共享 8770 单窗口验收**；单趟 <2s；第二趟 append=0；一次受控 eureka 回合 CPU 峰值 <30% 且 5 分钟内回落；0 客户端 CPU <1%；healthz 200；R9 交接门。**SI 证据不能替代人类签收。** |

### 3.2 非目标（明确不做）

- 不改 `opencode/` 核、不改 `cherry-studio-v1.9/` 产品代码、不改 f27 集群树 UI / module12。
- 不改 8 字段治理事件 schema（`public/schema/governance_event_log.schema.json`）；去重靠 `rationale` 内嵌 `[b7:<key>]`，不新增字段。
- 不接线 GN-004 真结论：**GN-004 已从 B7 对账语义中切掉（G1-C，人类裁决 2）**，B7 不再依赖 GN-004，GN-004 留在质量层、不作为锚点对账真相源；不承诺消除 12 条永久不一致——它是「锚点态 ≠ 常数投影 + 源 C 无肯定裁决」的结构必然，需治理动作而非代码修复。
- 不回写、不删除、不追加折叠声明到历史 6,486 行；只离线构建只读 span + 审计报告。
- 不做分布式锁/多写者账本；不承诺跨机器一致性；不把 `/api/governance/reconcile` 变成实时 SLA。
- **不并入 R9 闭合**；不代 R9 宣称 L2-LIVE / V3 / V4 通过；不解决 R9 的 GUI 端到端覆盖缺口。
- 不做「先 T0 再 T1…」的分阶段交付；但保留按层回滚开关（见 §八）。

---

## 四、与 R9 / f27 的边界

### 4.1 三方关系

| 方 | 角色 | 与 B7 的关系 |
|---|---|---|
| **f37（本支线）** | 模块0/1/2 的 B7 对账基础设施重构 | 自身闭合；不代 R9/f27 闭合 |
| **R9（W1-β）** | f27 的人类活测波次（预委派/跨回合/终止链等产品行为） | **B7 是 R9 L2-LIVE 的前置基础设施门**；**R9 等 B7 稳定门通过后才恢复 L2-LIVE**；**R9 不并行跑 SI 替代；R9 不代 B7 闭合；B7 不代 R9 闭合**；R9 闭合范围仍 = R9-1~R9-5 |
| **f27** | 集群树产品线（模块12 + cherry 薄挂点） | B7 不改 UI、不改 IPC、不改 f27 契约；f27 的 live 使用 B7 修好的桥，但 f27 不代 B7 闭合 |

### 4.2 硬边界

- **闭合边界**：B7 闭合 = 本 spec `C-f37-*` 全满足 + GN-004 T3 + 人类接受；**R9 不代闭合**。R9 闭合不要求 B7 并入其账本；R9 只消费 B7 的桥稳定证据。
- **写面边界**：R9 在 live 期间不得写 B7 产品文件（`u0_http_bridge.py` / `u0_governance_consumer.py` / `u1_*` / `u2_*` / `b7_*`）；R9 只写自己的探针与证据。B7 在 live 窗口内同样冻结产品写面。
- **共享面**：8770 共享桥/4096 共享核是全局单点；B7 的 W7 若需重启共享桥，按 `cross-branch-coordination` 协同 + **单 PID/standalone**；不得杀 baseline、不得按进程名清场。
- **B7 live 验收口径（H-F37-4）**：**live = ① SI 私面功能 + 性能证据 ② 共享 8770 单窗口验收**；**SI 证据不能替代人类签收**。
- **R9 恢复 L2-LIVE 的门（B7 输出，五项判据）**：① 单趟 <2s；② 第二趟 append=0；③ 一次受控 eureka 回合 CPU 峰值 <30% 且 5 分钟内回落；④ 0 客户端 CPU <1%；⑤ healthz 200。**五项同时满足才允许 R9 恢复 L2-LIVE**；**R9 不并行跑 SI 替代**（不以 SI 私面代跑共享面验收），未满足则 R9 只做只读窗口并登记三值；**R9 不代 B7 闭合，B7 不代 R9 闭合**。
- **R9 门的诚实边界**：B7 门证明「B7 算力放大器被消除、桥不再被对账拖垮」；**不证明** 19:35 形态的 222 客户端连接/CLOSE_WAIT 洪水是 B7 直接导致（`BRIDGE_SPIN_AUDIT §3.3` 置信度中）。连接风暴/SSE 池缺陷仍归 R9/F21 自己的覆盖；B7 不代其闭合。

---

## 五、闭合判据（C-f37）

> 状态列：**C-f37-1 已闭合（人类批准；2026-10-28）**；其余仍为 **未闭合/未执行**；不得以「设计完成」替代实现/证据。

| # | 判据 | 独立证据 | 承载 |
|---|---|---|---|
| **C-f37-1** | 四锚 + 拓扑 + 语义门方案经 GN-004 设计审查 + 人类批准 —— **已闭合（人类批准；2026-10-28）** | 审查记录（G-F37-0 r2 CAUTION-PASS）+ **人类批准记录 = 本文件 v1.2 + Lead 收口档** | 本目录 |
| **C-f37-2** | W1 完整性成立：manifest `format/1` + 段哈希 + `committed_bytes` + 5 代；历史 10,107 行一次性校验；`Σ段长+尾长==file_size`、`Σ行数==行数`；审计报告「12 区间 / 6,486 行 / 同一 rationale」可复核 | manifest 文件 + 守恒断言 + `tools/ledger_audit.py` 输出 | W1 |
| **C-f37-3** | W2 读模型成立：10k/100k/1M 冷建达标（0.09/0.85/8.4 s ±50%）；`O(Δ)` 增量；删 DB 重建同结论；分片键隔离 | 基准日志 + 重建测试 + 差分 | W2 |
| **C-f37-4** | W3 解耦成立：worker 独立进程、低优先级、可强杀；tick 容量 1 latest-wins；100 次 submit → ≤2 趟；单实例分片锁；桥热路径无对账计算 | 进程/PID 证据 + 队列计数 + 单活测试 + **静态 grep（桥模块无 `reconcile_anchors` 调用）+ step.ended 路径耗时 + CPU 归因** | W3 |
| **C-f37-5** | W4 证据幂等成立：basis 不变第二趟 append=0；basis 变恰好 1 条开放证据；解除有事件；span `count_ledger/count_observed` 可复核；五字段与全量 replay 逐字一致 | 差分 + 账本 delta + span 查询 | W4 |
| **C-f37-6** | W4 未决诚实：12 条按 **G2-A** 呈现（**gauge + annotation_span + evidence_state=UNVERIFIED**），不得静默变「一致」；`reason_code` 四值 `R-SUPPORTED` / `R-CONTRADICTED` / `R-UNVERIFIED` / `R-NO-CLAIM`；`persistentInconsistencies=12` 可见、`supportedCount=0` 显式；不做 U3 join/scope/suppress | status/healthz gauge + 12 条逐条理由 + span | W4 |
| **C-f37-7** | W5 可观测成立：healthz `b7` 块 add-only；guard 只看 CPU/队列/status 并只重启 worker；日志轮转归档不删；0 客户端 CPU <1% | healthz JSON + guard 事件 + 日志归档清单 | W5 |
| **C-f37-8** | W6 通道 A 全绿：L0–L10（单元/契约/差分/冷建/稳态/崩溃/故障/并发/幂等/性能/1M/回归）；每条判据有红先证 + 器械自检 | `test_reports/f37/w6/**` | W6 |
| **C-f37-9** | W7 桥稳定门：单趟 <2s；第二趟 append=0；一次受控 eureka 回合 CPU 峰值 <30% 且 5 分钟内回落；0 客户端 CPU <1%；healthz 200（p99 <100 ms 为更强附加判据）；无 100% 单核 | `test_reports/f37/w7/**` | W7 |
| **C-f37-10** | 契约合规：8 字段不变；**CH-1（U1 `.pyi` MINOR，add-only `replay_fold(ref)` / `watermark()`）已裁、s0601 未提交**；CH-2 暂缓（非本期）；`public/` 零直改 | 契约 diff + CHANGELOG + s0601 记录 | W2C |
| **C-f37-11** | 回滚演练：`EUREKA_B7_ENGINE=legacy` 可回旧 B7；manifest/worker 可关；桥仍 200；账本只追加 | 演练日志 + 前后指纹 | W7 |
| **C-f37-12** | R9 交接：B7 产物与门证据交付 R9；R9 不代闭合；B7 不宣称 R9 闭合 | 交接档 + 双签 | W7 |

---

## 六、接口与契约

### 6.1 不变契约

- **治理事件 8 字段不变**：`event_type/checkpoint_ref/decision/rationale/source/closure_status/id/timestamp`。B7 的幂等键内嵌在 `rationale` 文本（`[b7:<basis_key>]`），不新增字段、不改 schema。
- **`ReconcileResult` 五字段语义不变**：`anchor_status / projected_status / consistent / has_governance_record / human_intervention`；`logged_event_id` 语义从「本次对账那条」改为「该依据区间首条」，需在变更档中显式登记（`N6`）。
- **`/api/governance/reconcile` 形状不变**：返回最近快照 + `X-B7-Lag` 头；不新增必填字段；若加 `reason_code` 为 add-only。
- **healthz `b7` 块 add-only**：`state / lagMs / queueDepth(≤1) / coalesced / annotationsEmitted / persistentInconsistencies / watermark / integrity`。
- **manifest / tick / outbox / status / SQLite schema** 为 B7 内部派生格式：版本化（`format/1`、`schema_version`），**不升为 public schema**（无跨角色消费者）；若未来外供审计，再走 s0601/§4.12。

### 6.2 契约变更取舍（CH-1 已裁 / CH-2 暂缓）

| 编号 | 变更 | 必要性 | 方案 | 影响 | 若拒绝的回退 |
|---|---|---|---|---|---|
| **CH-1（已选，人类裁决 4）** | `public/interface_stub/U1_governance_ledger.pyi` add-only：`replay_fold(ref) -> FoldSnapshot`、`watermark() -> Watermark`（**人类点名项**）。可选附加 add-only（**非人类点名项，不作为本期必需**）：`manifest_status() -> ManifestStatus`——W5 可在需要时用 `watermark` + gauge 表达，**不得写成已被批准** | 让 worker/读模型不读 `_DATA_FILE` 私有路径；把「按 ref 增量」变成正式接口 | **s0601 MINOR**（1.0.0 → 1.1.0）；Geass 写 `public/`；人类已裁但 **s0601 未提交** | 纯新增，现有消费者不破；W2/W3 依赖 | 回退 F9-b：索引化 `replay()` + 全局水位 + U1 实现内暴露（注册「内部导入/存储细节泄漏」偏差）；1M 高事件率时退化 |
| **CH-2（暂缓 / 非本期）** | `public/interface_stub/U2_state_projection.pyi` add-only：`reconcile_from_fold(folds, anchors, policy_version) -> dict` | 让 worker 通过契约消费 U2 纯求值，不跨模块导入内部实现 | **暂缓，非本期**；若未来重启走 s0601 MINOR（1.0.0 → 1.1.0） | 纯新增；若不做，worker 走 `模块2_状态投影引擎` 包导入（现有先例，登记偏差） | 内部导入；或把纯求值搬到 U0 worker 侧（重复语义，不推荐） |

> **纪律**：`public/**` 只能由 Geass 经 s0601 写；W2C 只产出草案与测试，不直接编辑 public。任何「先改了再说」均不合规。**CH-1 当前状态 = 已裁（选择 `.pyi` MINOR），s0601 未提交；CH-2 = 暂缓/非本期，不得作为待选，不得阻塞 W3A。** 人类裁决记录见 H-F37-3。

### 6.3 内部协议（W3-0 冻结，W3A 拥有）

| 文件 | 形状 | 约束 |
|---|---|---|
| `b7/tick.json` | `{generation, reason, ts}` | 容量 1；latest-wins；200 ms 节流；tmp+replace |
| `b7/outbox.jsonl` | 每行 ≤1 条注记意图，≤12 行/趟；含 `basis_key`/`event`/`idempotency_key` | 键幂等；桥单写者提交；溢出 degraded |
| `b7/status.json` | `{state, lagMs, queueDepth, coalesced, annotationsEmitted, persistentInconsistencies, watermark, integrity, pid, startedAt}` | 原子覆盖；worker 写，桥只读 |
| `b7/trips.jsonl` | 观测：每趟 `{ts, durMs, deltaBytes, dirtyRefs, emitted, coalesced}` | 有界轮转；不进治理账本 |
| `b7/shard.lock` | `{ledger_realpath, anchors_realpath, pid, start_time}` | 单活；第二个 worker 退出 |

### 6.4 数据流（只读/单写）

```
kernel SSE → 桥热路径（事件转发 + b7_kick O(1) 200ms 节流）
  → tick.json（容量 1）
  → b7-worker（只读 manifest/账本/锚点；写 outbox/status/trips）
  → outbox.jsonl
  → 桥轻提交器（唯一 U1 写者）→ u1.append() → 账本
  → worker 回读账本确认 basis 已落 → 推进 span
```

- worker **不写** U1、不写 `.anchors`、不写 `public/`。
- 桥**不做**求值、不跑 jsonschema、不读整本账本。
- 任何一层故障都不得让桥输出「一致」的假结论（fail-closed 只对完整性；worker 挂 = `failed`/停更，不是「一致」）。

---

## 七、语义决策门（G-SEM）—— **G-SEM = 已闭合（2026-10-28 人类裁决 2/3）**

> **结论：G1-C + G2-A。** B7 对账语义**不再依赖 GN-004**；`consistent` 改为 **evidence-based 四值**（SUPPORTED / CONTRADICTED / UNVERIFIED / NO_CLAIM）；GN-004 留在质量层，**不作为锚点对账真相源**。12 条永久不一致按 **G2-A**：gauge + span + UNVERIFIED，U1-only 证据模型。**W4 唯一变体 = W4-CUT**（可直接按 W4-CUT 实施）。

### 7.1 门 1：GN-004 是否切掉（已裁）

| 选项 | 含义 | 状态 |
|---|---|---|
| **G1-A KEEP** | 保留恒 None 占位、不接线、用 reason_code 标注「投影侧无结论」 | **已否决，不再作为本期执行选项** |
| **G1-B SHADOW** | 实现解析但默认关，影子跑 ≥50 趟对比 | **已否决，不再作为本期执行选项** |
| **G1-C CUT** | 从 B7 求值路径移除 GN-004；`consistent` 改 evidence-based 四值 | **已选（人类裁决）** |

> 注：**CUT 已选**；「真接线」**不在本期、不再作为待选**（GN-004 留在质量层）。
>
> 事实约束（保留）：全账本 58 条 `审查_结论` / 21 ref，与 86 锚点**交集 = 0**。因此「接 GN-004」**不解决** 12 条；任何宣称「接线修好 12 条」都是假的。

### 7.2 门 2：12 条永久不一致的处理（已裁 = G2-A）

| 选项 | 含义 | 状态 |
|---|---|---|
| **G2-A gauge + 12 open span + UNVERIFIED** | 12 条各保留 1 条首事件 + 区间 + `persistentInconsistencies=12`；不反复写账本；`evidence_state=UNVERIFIED` | **已选（人类裁决）** |
| **G2-B 逐条裁决补证据** | 人类/GN-004 为 12 个 ref 补裁决/结论 | **已否决/不再作为本期执行选项**（GN-004 已切出对账语义） |
| **G2-C scope（显式范围）** | 定义 scope 谓词并审计 | **已否决/不再作为本期执行选项**（不做 scope 过滤） |
| **G2-D suppress** | 标为「已知形态」不再提示 | **已否决/不再作为本期执行选项**（不做显式抑制） |

### 7.3 W4 单变体（W4-CUT）—— G2-A 具体口径

| 维度 | W4-CUT（G1-C + G2-A） |
|---|---|
| GN-004 代码路径 | 从 B7 求值路径移除；不消费 `审查_结论` |
| `consistent` | evidence-based 四值：SUPPORTED / CONTRADICTED / UNVERIFIED / NO_CLAIM |
| 12 条 | **gauge + annotation_span + `evidence_state=UNVERIFIED`**；`basis_key` **必须纳入 `evidence_state`**；`persistentInconsistencies=12` 可见；`supportedCount=0` **必须显式**（不得显示为「一致」） |
| 范围 | **不做 U3 join（现在）、不做 scope 过滤、不做显式抑制**；历史 6,486 行**不回写/不删除**，折成 12 个 open span |
| 接口 | 五字段不变；reason_code 内部/add-only |
| 测试重点 | 12 条不静默；`supportedCount=0` 显式；第二趟 append=0；无 GN-004 调用断言 |

> **W4A 公共前置**（保留）：`basis_key` 规范化、`anchor_basis_hash`（优先 `final_result.content_fingerprint`，缺失则规范 JSON SHA-256；**不用 mtime/updated_at**）、历史 span 只读构建、离线审计工具。W4A 不写账本、不改投影。

### 7.4 reason_code 词典（四值，取代旧词典）

| 取值 | 含义 |
|---|---|
| `R-SUPPORTED` | 有正面证据支持一致 |
| `R-CONTRADICTED` | 证据与声明矛盾 |
| `R-UNVERIFIED` | **有锚点一致性声明但无证据** |
| `R-NO-CLAIM` | **锚点无一致性声明** |

> 旧值 `R-VACUOUS-UNDECIDED` / `R-CONST-PROJECTION` / `R-NO-PROJECTION` / `R-OUT-OF-SCOPE` / `R-UNRESOLVED` **已被新词典取代**，**不得继续作为活跃取值**（历史引文保留，不删）。区分：`UNVERIFIED` = 有声明无证据；`NO_CLAIM` = 无声明。
>
> **语义归属（保留）**：`reason_code` 的**取值词汇与分类语义归 W4**；W2 只做**不透明透传**（字段存在、类型 string、不解释取值），W5 只做**传输/单位/stale 语义**（不解释 `persistentInconsistencies` 的取值来源、不定义计数规则）。**`gn004 argmax` 列同归 W4**：W2 只提供可空数据列，G1-C 下不接线、恒空；只换列来源，不改 W2 结构。W2/W5 的任务不得固化任何 `R-*` 常量；W2/W5 测试只断言「字段可透传/类型正确」，不断言分类含义。

---

## 八、风险、回退、版本化

### 8.1 风险表

| # | 风险 | 级别 | 缓解 |
|---|---|---|---|
| R1 | 去重是治理语义变更（per-trip → per-basis） | 高 | **人类批准**（G-SEM 已裁 G1-C：GN-004 不参与对账语义，不再作为本项审批方）；默认 per-basis，保留 per-trip 开关（W≥300 s）；span/trips 补证 |
| R2 | 读侧逐行 schema 降级被视为削弱防线 | 高 | 三前置（写侧 + 历史一次 + 段哈希 + schema 漂移重验）+ fail-closed + `EUREKA_LEDGER_STRICT=1` 回退 |
| R3 | GN-004 不再参与对账语义 | — | **已由裁决 2 消除**：GN-004 不参与对账求值；**残留风险 = 有人误把 GN-004 审查结论当对账真相源（文档/口径风险）**，以 W4-CUT + 文档显式边界缓解 |
| R4 | SQLite/WAL 在 Windows/杀软下异常 | 中 | 压测；单写多读；两文件 JSON 退路；DB 可弃重建 |
| R5 | worker 存续/双实例/可见窗 | 中 | 分片锁 + watchdog + `CREATE_NO_WINDOW` + 只杀自有 PID |
| R6 | outbox 丢/重复 | 中 | 幂等键 + 账本回读 + 溢出 degraded + 下趟重发 |
| R7 | 1k+ 锚点 stat/hash 成本 | 中 | 目录通知；A 阈值；溢出回退全扫；分片 |
| R8 | 迁移期双跑掩盖差异 | 中 | ≥50 趟差分；逐字段；差异即停；不得以「大部分相等」放行 |
| R9 | 「安静被误读为一致」 | 高 | gauge + reason_code + 12 条持续可见 + 文档 |
| R10 | 奠基期过度工程 | 中 | 按层开关；每层独立回滚；不做未来规模的空转 |
| R11 | 共享桥/单 live 窗口冲突 | 高 | offset/SI 替代；`cross-branch-coordination`；单 PID/standalone；不碰 baseline |
| R12 | CH-1 s0601 未落地导致读模型退化 | 中 | CH-1 已裁（`.pyi` MINOR）；s0601 未提交前可用 F9-b 回退（索引化 replay + 全局水位）；1M 高事件率标「已知边界」 |
| R13 | W4-CUT 实施偏差（口径误读） | 中 | G-SEM 已闭合（G1-C + G2-A）；按 W4-CUT 单变体实施；W2/W5 只透传，`R-*` 归 W4 |
| R14 | 资源崩溃 / 单测 >5 min | 高 | spawn 门 avail ≥6144（目标 8192）；单测试 ≤5 min；无界循环禁止；deadline；超限停手上报 |
| R15 | 历史 6,486 行被误解为「删除/折叠」 | 中 | 不回写；只读 span；审计工具；文档显式「未重新解释历史」 |

### 8.2 回退矩阵（按层，账本永不回写）

| 层 | 开关 / 回退 | 行为 |
|---|---|---|
| 引擎 | `EUREKA_B7_ENGINE=ldr|legacy` | legacy = 旧桥内 reconcile_all；ldr = 新 worker |
| 发射 | `EUREKA_B7_EMIT=per_basis|per_trip` | per_trip 必须 W≥300 s 且显式登记，否则禁止 |
| manifest | `EUREKA_B7_MANIFEST=1|0` | 关 = 不启用完整性快路径；标 `integrity=off`，**不得输出「有证据一致」** |
| fold/读模型 | 删 SQLite / 重建 | 只变慢不变错；重建 1M ≈8.4 s |
| worker | 停 worker / 回桥内合并器 | 桥仍 200；B7 `failed`/停更；账本不丢 |
| 去重 | 回 per-trip（W≥300 s） | 账本恢复增长，但语义回到旧口径 |
| 契约 | CH-1 s0601 未落地 → F9-b 内部导入 | 注册偏差；1M 高事件率标边界 |
| 日志 | 回单文件 append | 仅磁盘风险回来，不解决 CPU |

> **硬纪律**：任何回退都**不删除/不改写账本**；manifest 是权威侧车，丢了 = 丢篡改基线（不静默重建）；DB 是派生，可弃重建；两者不得混为一谈。

### 8.3 版本化

- manifest `format/1`；未知 major 拒绝。
- SQLite `schema_version`；不符重建。
- `builder_version`：fold 定义变 ⇒ 重建。
- `policy_version`：谓词/策略变 ⇒ 全量重建 + 每趟全扫。
- `PROTOCOL_VERSION`（tick/outbox/status）随内部协议变更递增；worker/桥不匹配时拒绝启动并告警。

---

## 九、GN-004 设计审查门

| 门 | 时点 | 范围 | 通过条件 |
|---|---|---|---|
| **G-F37-0（可选）** | 四锚草案交付时 | 拓扑/写面/语义门（G1/G2）/边界 | **已执行（历史保留）**：GN-004 `ses_e7cf5a35fffeQPfev30XN6lzuX` = **r1 BLOCK**（P0-1 语义门泄漏 W2/W5；P0-2 W3B/W5 无合法集成环境；P0-3 任务级写面破单 owner）→ **r2 CAUTION-PASS**（无 P0；P1 已修） |
| **G-F37-1（设计门）** | 人类批准四锚后、任何产品代码前 | spec/topology/tasks/checklist + 写面 + 接口 CH-1/CH-2 + 回退 | **已闭合（批准门：人类 2026-10-28 批准四锚 + G-F37-0 r2 CAUTION-PASS）** |
| **G-F37-2（语义门）** | W4-CUT 实施前 | G-SEM 两门 + 12 条处理 + 证据模型 | **未执行（三值未闭合）**；语义门已由**人类裁决 2/3**（G1-C + G2-A）闭合，不构成 W4-CUT 的实施前置 |
| **G-F37-3（live 门）** | W1–W6 完成、W7 前 | 通道 A 全绿 + 红先证 + 器械自检 + 回滚演练 | GN-004 警示放行/通过 + 人类批准 live 窗口 |
| **G-F37-4（收口门）** | W7 后 | 全证据 + 桥稳定门 + R9 交接 | GN-004 T3 + 人类接受；B7 单独闭合，不代 R9 |

> **GN-004 独立性**：不得由执行者自扮；不得只给节选摘要；必须读四锚 + `.trae/documents/` 相关变更档 + note/证据。子代理可在自身委派范围内发起并闭环，但不得越级宣称闭合。

### 9.1 GN-004 审查记录（append-only）

| 轮次 | task_id | 结论 | 处置 |
|---|---|---|---|
| G-F37-0 r1 | `ses_e7cf5a35fffeQPfev30XN6lzuX` | **BLOCK** | P0-1：`reason_code`/gauge 泄漏到 W2/W5 → 改为 W4 独占语义、W2/W5 只透传/传输；P0-2：W3B/W5 无合法桥环境 → 增开发期 SI 私面；P0-3：W1-05/W4-01/W5-04 写面冲突 → 串行/改证据面/需求单；P1 映射/工程量口径/红先证/CH-1 同步修 |
| G-F37-0 r2 | `ses_e7cf5a35fffeQPfev30XN6lzuX` | **CAUTION-PASS**（无 P0；P1-1 checklist 留痕/P1-2 gn004 argmax 归属已修；P2 登记） | 可呈人类批准（条件：批准同批修 P1 留痕） |
| 人类批准 | — | **批准四锚（2026-10-28 最终裁决 1–7）** | 四锚升 **v1.2（已批准基线）**；实施未启动；G-F37-1 随之闭合 |

---

## 十、工作流、依赖与验收画像（非时间口径）

> **人类裁决 7（2026-10-28）**：本工程**废止以日历或人时单位作为工程量基准**，改用工作流、依赖深度、门数、测试层、风险、并行宽度、资源量级表达。**不存在日历承诺；进度以门与依赖满足度衡量。**

### 10.1 非时间画像表

| 工作流 | 依赖深度（上游→本流） | 门数（G-*/C-*） | 主要测试层（L0/L1/L2/L3/L4/L5 + 通道 B） | 风险等级 | 并行宽度（可同时推进的叶数） | 资源量级 |
|---|---|---|---|---|---|---|
| **W1 完整性/manifest** | 无上游（起点）；manifest `format/1` 冻结 → 段哈希/历史校验 | G-F37-1（已闭合）+ C-f37-2 | L0/L1/L3/L5 + B-B4 | 中 | 2–3（W1-A/B/C） | 无 dev；单 subagent ~0.9 GB |
| **W2 读模型/索引** | spec §六 + W1 侧车（软） + CH-1 草案 → fold/watermark | C-f37-3、C-f37-10 | L0/L1/L2/L3/L4 + B-B1 | 中 | 2–3（W2-A/B/W2C） | ~0.9 GB + 基准进程 |
| **W3 worker/解耦** | W2 fold API + W1 append 缝 + 协议 → 进程/桥宿主 | C-f37-4、C-f37-7 | L0/L3/L6/L8 + B-B1/B-B3/B-B5/B-B6 | **高**（热路径/进程存续） | 2–3（W3A/W3B） | ~0.9 GB×2 + SI 私面 ~2.6 GB（集成期） |
| **W4 语义/发射** | W2 fold + W4A 离线前置 → 发射/12 条（W4-CUT 单变体） | C-f37-5、C-f37-6 | L0/L1/L3/L7 + B-B1/B-B2 | **高**（证据模型） | 2（W4A/W4B） | ~0.9 GB |
| **W5 可观测/guard/日志** | W3 status/worker + 桥接线 → healthz/guard/轮转 | C-f37-7 | L0/L8 + B-B3/B-B6/B-B7 | 中 | 2–3（W5-A/B/C） | ~0.9 GB |
| **W6 验证/1M/混沌** | 全上游只读 → 差分/崩溃/故障/性能/回归 | C-f37-8 | L1–L5/L9/L10 + 全通道 B harness | 中 | 4–5（W6-A/B/C/D） | 语料 1M RSS 150–500 MB + 测试进程 1–2 GB |
| **W7 集成/live/R9 交接** | 全上游 → 冻结/单窗口/交接 | G-F37-3、G-F37-4 + C-f37-9/11/12 | L4/L8 + B-B1/B-B6/B-B7/B-B8 | **高**（单 live 窗口） | 1（串行收口） | 单 dev ~2.6 GB + 共享桥 ~60 MB |

> **关键路径 = 依赖链（W1→W2→W4→W6→W7），不以日历衡量；资源不足时只减宽度/串行化，不删语义层。**

### 10.2 档位对比（历史记录）

**Tier A（最小档）与 Tier C（分阶段串行）已被人类 2026-10-28 裁决否决/撤回，不再作为执行计划；仅保留为历史备选记录。**（档位名保留；不保留任何工程量数字。）

### 10.3 为什么不是「分阶段但并行」

分阶段的阶段边界是**语义/接口边界**，不能靠并行消除；把 T0/T1/T2 同时做，等于直接做完整档，只是多了三套临时接口。**完整但并行** = 最终接口从一开始生效，W1/W2/W3/W5/W6 并行填充；W4 按已闭合的 G-SEM（G1-C + G2-A）直接落 W4-CUT 发射。这是「并行」的正确用法。

---

## 十一、修订记录（append-only）

- **v1（2026-10-28）**：立项草案。依据人类 Tier B 批准 + B7 LDR 设计正本 + 桥自旋根因；建立目的/不变量 I1–I10/范围/非目标/R9 边界/闭合判据 C-f37-1~12/接口 CH-1~2/语义门方案/风险回退/GN-004 门/工程量口径；四锚齐（spec/topology/tasks/checklist）；未实现、未启停、未派 subagent、未宣称闭合。
- **v1.1（2026-10-28，GN-004 阻断修复）**：① 语义归属钉死（P0-1）——`reason_code`/`gn004 argmax` 归 W4，W2 只透传/可空列、W5 只传输，W2/W5 不固化 `R-*`；② 补 R9 门的诚实边界（不证明 19:35 CLOSE_WAIT 直因）；③ 当时对工作量的时间型推导（已于 v1.2 按人类裁决撤回，不再作为工程量基准）；④ 开发期 SI 私面（W3B/W5 集成）。GN-004 r1 = BLOCK → r2 = **CAUTION-PASS（无 P0；P1 已修）**；`ses_e7cf5a35fffeQPfev30XN6lzuX`。
- **v1.2（2026-10-28，人类最终裁决）**：**状态对齐编辑**（不新建/不删除文件、不动 `public/`）；四锚状态 → **已批准基线 v1.2（实施未启动）**。逐条落裁决：
  - ① **Tier B 批准 + 独立支线 + W1–W7 并行**（不是「先 T0 再 T1」串行提交）；不采用分阶段/最小档。
  - ② **G1-C**：GN-004 从 B7 对账语义中切掉，B7 不再依赖 GN-004；`consistent` 改 **evidence-based 四值**（SUPPORTED / CONTRADICTED / UNVERIFIED / NO_CLAIM）；GN-004 留在质量层，不作为锚点对账真相源。
  - ③ **G2-A**：12 条 = **gauge + span + UNVERIFIED**，U1-only 证据模型；**不做 U3 join（现在）、不做 scope 过滤、不做显式抑制**；历史 6,486 行**不回写/不删除**，折成 12 个 open span；`persistentInconsistencies=12` 必须可见；0 supported 必须显式。
  - ④ **CH-1 chosen**（`.pyi` MINOR，add-only `replay_fold(ref)` / `watermark()`）；**CH-2 暂缓**（非本期，不阻塞 W3A）。
  - ⑤ **live = SI 私面功能/性能证据 + 共享 8770 单窗口验收（H-F37-4）**；**SI 证据不能替代人类签收**。
  - ⑥ **R9 等 B7 稳定门**（单趟 <2s / 第二趟 append=0 / 一次受控 eureka 回合 CPU 峰值 <30% 且 5 分钟内回落 / 0 客户端 CPU <1% / healthz 200）；R9 不并行跑 SI 替代，不代 B7 闭合，B7 不代 R9 闭合。
  - ⑦ **工程量表述纪律**：废止以日历或人时单位作为工程量基准，改用工作流、依赖深度、门数、测试层、风险、并行宽度、资源量级；§十 整节改写为非时间画像。

---

## 十二、附：设计选项与命名分叉（已由人类 2026-10-28 裁决）

| # | 分叉 | 选项 | 裁决 |
|---|---|---|---|
| N-1 | 支线 slug | A `f37-b7-reconcile-overhaul` / B `f37-ldr-reconcile` / C 留在 f27 子轨 | **A 已选**：独立支线，不与 R9 合并闭合 |
| N-2 | GN-004 | G1-A KEEP / G1-B SHADOW / G1-C CUT | **G1-C 已选**（GN-004 从对账语义切出，留质量层）；KEEP/SHADOW 已否决 |
| N-3 | 12 条 | G2-A gauge+span / G2-B 逐条裁决 / G2-C scope / G2-D suppress | **G2-A 已选**；B/C/D 已否决（不做 U3 join/scope/suppress） |
| N-4 | 契约 | CH-1 MINOR / F9-b 无契约 / 两者并行 | **CH-1 已选**（s0601 未提交）；CH-2 暂缓 |
| N-5 | live 面 | 共享 8770 单窗口 / SI 私面替代 / 两者都做 | **SI 先做功能/性能证据 + 共享 8770 单窗口做验收（H-F37-4）**；SI 不替代人类签收 |

---

## 十三、2026-11-04 B7 五项活测推进（append-only 状态追加；不重开 W1–W7）

> 性质：执行侧状态追加；不改 W1–W7 基线，不宣称 B7 最终闭合。证据 = `test_reports/f37/b7/run_20261104/`（`README.md` / `SUMMARY.json` / `GATE_PACKAGE.json` / `items/B7-*.json`）。

- **B7-1..5 技术面 = 5/5 真实绿样本**（私面隔离窗口：真实核 4096 + 真实模型回合 + 0 SSE 客户端；私有 bridge 28772 + 私有 ledger/anchors 副本）。
- **共享 8770 单窗口 = 3/5 绿 + B7-3/B7-4 当前不可判定**：时刻内 `sseClientBusy=2`（offset-30 dev + 代理），bridge 8s 空闲基线 20.3%；按 §4.13 器械自检 / R-04#4 不判产品红。
- **B7-1** 单趟 89/44/72/48ms（shared）与 45/35ms（暖私面）<2s；**B7-2** 第二趟 emitted=0 / ledgerDelta=0（shared + 私面），且「第二趟缺失→当前不可判定」已红先证；**B7-3** 暖私面 1s 窗 3.12/6.24%、instant 7.8/15.6%、quiet 0.6/0.7；**B7-4** 私面 0 客户端 15s idle 0.5/0.3%；**B7-5** 8/8 200、p99 24.841ms（shared）/18.191ms（私面）。
- **f27 CP-V-Value 前置**：按严格「共享 8770 单窗口同时 5/5」= **未满足**；闸门包见 `GATE_PACKAGE.json` 选项 A/B/C（A 接受组合证据；B 协同取得 0 客户端共享窗口；C 保守维持）。
- 本轮未改产品代码 / `public/` / cherry；未重启共享 4096/8770/人类 23333；私面桥按 PID 精确清理（bridge 32560 / worker 30348）。
