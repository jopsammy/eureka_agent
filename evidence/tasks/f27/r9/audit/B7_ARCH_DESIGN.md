# B7 对账架构重构设计（LDR：分层派生对账）

> **⚠️ 历史证据说明（2026-10-28 人类裁决后追加）**：本文为 **B7 裁决前的设计证据**（2026-10-28 早于最终裁决）。文中出现的「人日 / 工作日 / 工期 / 墙钟 / 天 / 周」等数字**仅为当时的历史估算，已按人类 2026-10-28 裁决撤回，不得作为工程量基准、不得作为排期或承诺引用**；文中的方案选项（含 KEEP/SHADOW/真接线、Tier A/C 等）亦为裁决前备选，**现行执行口径以 f37 四锚（`.trae/specs/f37-b7-reconcile-overhaul/`）与 `.trae/documents/20261028_模块0_B7裁决与f37基线.md` 为准**。正文不改写，保留原文以保证证据可追溯。

> 角色：B7-ARCH lead（只做分析与设计）。
> 纪律：**未实现、未启停任何进程、未跑 live、未改产品代码/`.anchors`/`public`/`.trae/rules`/`current-note.md`；未宣称闭合。**
> 日期：2026-10-28。证据分级：**【实证】**=本次只读复核或根因正本实测；**【推断】**=由实证与源码推出、未单独实测；**【当前不可判定】**=缺证据。
> 三叶草稿（各 850–1020 行，完整方案）：
> - D1 `test_reports/f27/r9/audit/design_drafts/D1_incremental_readmodel.md`
> - D2 `test_reports/f27/r9/audit/design_drafts/D2_event_pipeline_backpressure.md`
> - D3 `test_reports/f27/r9/audit/design_drafts/D3_snapshot_merkle_integrity.md`

---

## 0. 一句话结论

**把 B7 从「每个 step 在桥进程内把整本账本重算 86 遍」改为：账本侧增量折叠（fold）＋完整性分段（manifest）＋独立低优先级 worker 的有界合并求值＋仅在「结论依据」变化时写一条治理注记＋桥只读状态面。**
它不是 6 条补丁的集合，而是把算法复杂度从 `O(锚点 × 账本行)` 换成 `O(增量字节 + 锚点数)`，把触发模型从「每个 step 一趟、无界队列」换成「有界合并、最坏收敛有上界」，把证据模型从「每趟采样都入账」换成「状态区间入账 + 观测另存」。

预期：现状 **804 s/趟、单核 100%、每趟 +12 行**；目标 **10k 行 3–5 ms/趟、标称 step 速率下 CPU <0.01%（1/s 峰值 ≤0.5%）、稳态 append=0**；100k 行 3–6 ms；1M 行 5–15 ms（冷建一次性 8.4 s）。桥 `/healthz` 在满载下 p99 <100 ms。

---

## 1. 事实基线（先钉死现场，再谈方案）

### 1.1 机制链（全部可定位到行）

| 环节 | 证据 | 事实 |
|---|---|---|
| 触发 | `modules/模块0_核适配层/u0_governance_consumer.py:2572-2574` | 每个 `session.next.step.ended` 调 `_RECONCILE_EXECUTOR.submit(reconcile_all)`，**无合并、无去重、无节流** |
| 执行器 | `:278-280` | `ThreadPoolExecutor(max_workers=1, thread_name_prefix="b7-reconcile")`，**队列无界** |
| 放大 | `modules/模块2_状态投影引擎/u2_upgrade_reconcile.py:392-479` | 逐个 ref 调 `_replay_events`（源 B/C 共用） |
| 回放 | `modules/模块1_治理事件日志/u1_governance_ledger.py:160-204` | 打开整份 JSONL，逐行 `json.loads`（:175）+ **逐行 `jsonschema.validate`**（:183），最后才按 `checkpoint_ref` 过滤（:196） |
| 正反馈 | `u2_upgrade_reconcile.py:289-306` + `:309-321` + `:353-389` | `_extract_gn004_conclusion` **恒 None** ⇒ 投影恒「当前不可判定」⇒ 非该态锚点永久不一致 ⇒ 每趟新 UUID append |
| 同进程 | `modules/模块0_核适配层/u0_http_bridge.py:117`、`:292-325` | 治理消费者与桥同进程；jsonschema 纯 Python ⇒ GIL 饥饿 |
| guard | `modules/模块0_核适配层/u0_bridge_standalone.py:260-294` | 只看 guard 记录 + healthz + sidecar pid，**不看 CPU/线程/队列** |
| 日志 | `u0_http_bridge.py:3363-3404`、`:3418` | `_AsyncLogWriter` 只 append，**无 maxBytes/backupCount** |

### 1.2 数据形态（本次实测，可复算）

| 项 | 值 | 口径 |
|---|---|---|
| 账本 | **10,107 行 / 5,042,539 B** | `events.jsonl` |
| 单次全量 replay | **9.345 s** | 逐行 jsonschema |
| 仅 `json.loads` | **0.079 s** | 118× 放大 |
| 锚点 | **86**；74 当前不可判定 / 8 未闭合 / 4 已闭合 | `.anchors/*.json` |
| 零事件锚点 | **66** | 账本中该 ref 无任何事件 |
| 永久不一致 | **12**（8 未闭合 + 4 已闭合） | 锚点态 ≠ 投影「当前不可判定」且无支撑 |
| B7 注记 | **6,486 行 / 仅 12 ref**（每 ref 538–542） | 占全账本 **64%** |
| 12 ref 的事件类型 | **全部只有 `状态_标注`**；`【锚点域】` 裁决 **0**；`审查_结论` **0** | 逐事件统计 |
| 全账本 `审查_结论` | **58 条 / 21 ref**；与 86 锚点**交集 = 0** | ⇒ 「接 GN-004」对当前 12 条**零效果** |
| 账本格式坑 | **7 行 CRLF**；**1 处 30µs 时间戳逆序**；`Z`/`+08:00` 混用 13/10,094 | 水位不能靠 timestamp/文本模式 |
| 单趟 | 86 × 9.345 s = **803.7 s ≈ 13.4 min** | 一个核 |
| 生产/消费 | step ≈ **1/80 s**；消费 ≈ 1/9 min | 队列只增不减 |
| 历史量级 | 09-26 起 **3,149 趟**；今日 **122 趟** | `b8_d1_step6` 计数 |
| CPU | **623.53 s / 656 s ≈ 95%** | 进程生命周期算术 |
| 日志 | **699,475,144 B / 6,875,118 行**；无轮转 | 09-05 起累积 |

### 1.3 三个「语义空洞」（比性能更根本）

1. **源 B 是常数函数**：`_extract_gn004_conclusion` 恒 None，`_projected_status` 恒「当前不可判定」【实证：`u2:289-321`】。因此 `consistent ≡ anchor_status ≠ 当前不可判定`——74 个「一致」中 66 个是**空洞一致**（双侧都不可判定），不是「有证据的一致」。
2. **12 条不是「可疑」而是「结构必然」**：它们只是「锚点态 ≠ 常数投影」，而源 C 又无 `【锚点域】` 肯定裁决 ⇒ 必然走 `human_intervention`。从锚点内容看，这 12 条均为 probe / test / sandbox 类锚点（`handover_sections.process` 自述）【实证：字段内容；但是否由人改写仍不可判定】——B7 把它们永久标为「疑似人类介入」，语义上不算错，但**是永久噪声**，不是真异常。
3. **「每趟追加」不携带新决策信息**：同一 `(anchor_status, projected_status, supports)` 下，542 条注记除了 `id`/`timestamp` 完全相同。治理事件的语义单位是「决策/状态」，不是「轮询采样」——`u1_governance_ledger.py` 模块 docstring 自己写的是「以**治理决策**为单元的不可变事件日志」。

> 这三条决定了：**性能修复必须同时把「证据模型」改对**，否则修得越快，正反馈越快（见 §6.3）。

---

## 2. 第一性原理推导（为什么这个方案可以解决）

### 2.1 形式化

设：
- `L` = 账本字节串（append-only），`A` = `ref → 锚点字节` 的映射，`P` = 对账策略常量集。
- `E_r(L) = { e ∈ parse(L) : e.checkpoint_ref = r }`，按 `(timestamp, 文件序)` 升序（对齐 `u1:196-202`）。
- `V_r = F(E_r(L), A[r], P)`，输出五个字段：`anchor_status / projected_status / consistent / has_governance_record / human_intervention`（`ReconcileResult`，`u2:68-77`）。

**B7 的义务**（把「原意」写成可检验的命题）：

| # | 不变量 | 含义 |
|---|---|---|
| I1 | **Append-only** | 已写事件不可改、不可删；历史可独立审计 |
| I2 | **确定性** | 同一 `(L, A, P)` ⇒ 同一 `V`（逐字段） |
| I3 | **收敛性** | 任一变化发生后，`V` 在 `≤ 2μ + W` 内反映（μ=单趟成本，W=限速窗） |
| I4 | **不干扰** | 对账的任何成本不得改变桥请求路径的 p99 |
| I5 | **证据幂等** | 每个「结论依据」区间恰好一条开放证据；解除有对应事件；重复观测不得放大账本 |
| I6 | **可重建** | 所有派生状态可由 `L + A` 重建；删索引只变慢，不变错 |
| I7 | **完整性 fail-closed** | 字节被改/截断/不合契约 ⇒ 不得输出「一致」 |
| I8 | **崩溃安全** | 任意点崩溃后，要么旧一致态、要么新一致态；不丢检测、不重复爆炸 |
| I9 | **可分区** | 分片键 = `(账本 realpath, 锚点目录 realpath)`；多实例/多项目互不污染 |
| I10 | **诚实** | 「一致」必须区分「有证据一致」与「空洞一致」；未决必须是 gauge，不是反复事件 |

### 2.2 定理 1（局部性）：未被触碰的 ref 不可能改变结论

**命题**：若 `F` 只依赖 `E_r` 与 `A[r]`（代码可验证：`_replay_events(ledger, ref)`、`_governance_record_supports(events, …)`、`_extract_gn004_conclusion(events)`、`_projected_status(ref, events)`，`u2:254-321 / 324-350`），则 `V_r(t)` 只可能在三种情况下改变：(i) 新增一条 `ref=r` 的事件；(ii) `A[r]` 字节变化；(iii) `P` 变化。

**证明**：`V_r` 是这三项的函数；三项均不变时函数值不变。∎

**推论**：每个 step 触发的「全量 86 锚点重算」中，对**未被触碰**的 ref 的计算是**可证明的冗余**。当前 66 个零事件锚点每趟被重算 122 次/天，纯属浪费。

> 诚实边界：这依赖「策略不引入跨 ref 依赖」。`policy_version`（`P` 的哈希）变化时必须重建；若未来策略改为跨 ref（例如「全局是否存在某类裁决」），局部性失效 ⇒ 回退全量。**依赖契约必须显式声明并被差分测试守住**（§5.6、§10）。

### 2.3 定理 2（最小充分统计量）：O(1) fold 存在且可增量维护

`F` 只通过两个谓词消费 `E_r`：

```
support(r, s) := ∃ e ∈ E_r :
      source(e) ∈ {人类裁决, 规则引擎, GN-004}
   ∧ [ event_type(e)=permission_裁决 ∧ decision(e)=allow
     ∨ event_type(e)=审查_结论   ∧ decision(e) ∈ {通过, 警示放行} ]
   ∧ "【锚点域】" ∈ rationale(e)
   ∧ closure_status(e) = s
gn004_last(r) := argmax_{(ts, seq)} { e ∈ E_r : event_type(e)=审查_结论 }
```

- 存在性 = 有限集合（3 来源 × 3 状态 = 9 组合）上的**布尔或**；
- 最后一条 = 全序 `(ts, seq)` 上的 **max**。

两者都是**幂等、可结合、可交换**的（join semilattice）。因此存在 `S_r`（9 bit mask + 一个 argmax 槽 + 计数），满足：

```
F(E_r) = G(S_r)，  |S_r| = O(1)
S_r ⊔ e = 增量更新（O(1)/事件）
```

**证明**：布尔或满足结合/交换/幂等；max 满足结合/交换/幂等；逐事件应用 `⊔` 的最终值等于一次性对全量求值（归纳）。∎

**推论**：把 `S_r` 持久化后，每趟成本从 `O(|E_r|)` 降为 `O(新增事件数)`；全账本只需在**首次建索引**时付一次 `O(M)`。这也自动解决「同一事件被应用两次」——幂等，不需要 event-id 去重集合。

> 实证支撑：仓库内已有同构先例 `u2_state_projection.py:468-500 _iter_ledger_events`——其注释记录了「201 ref 各自 replay ⇒ 64 s；单遍扫描解决」。本设计是把该先例从「每次重建」推进到「持久化 + 增量」。

### 2.4 定理 3（下界与最优性）：Ω(Δ + A) 不可避免，本方案达到 O(Δ + A + D)

**命题**：任何正确的增量对账器，在两次触发之间，必须 (a) 读取每一段新追加的字节（否则可能漏掉一条改变结论的事件），且 (b) 观察每个锚点的当前内容（否则可能漏掉一次锚点写）。故每趟下界 `Ω(Δ + A)`（Δ=新增字节，A=锚点数），除非使用 OS 级目录通知把 (b) 降为 `O(脏锚点)`。

**本方案**：`O(Δ + A + D + 段数)`，其中 `D ≤ A` 是「结论依据实际变化」的 ref 数，段校验只在冷启/审计时 `O(段数)`。⇒ **在无 OS 通知的约束下达到渐近最优（差常数因子）**；引入 `ReadDirectoryChangesW` 后可逼近 `O(Δ + D)`。∎

这解释了为什么「只去掉 jsonschema」不够：它把 `804 s` 降到约 `7.2 s`，仍是 `O(A×M)`；而本方案把 `M` 从每趟成本里**结构性移除**。

### 2.5 定理 4（幂等证据）：每趟追加是零信息放大

**命题**：若两次触发有相同 `(r, E_r, A[r], P)`，则 `V_r` 相同；此时写出的两条注记除 `id`/`timestamp` 外**语义内容完全相同**。因此「触发 → 记录」不是信息单射；保持信息的发射粒度是**依据类（basis class）**，不是触发次数。

**证明**：注记内容由 `(ref, anchor_status, projected_status, supports, policy_version)` 决定（`u2:353-389` 的字段全部来自这些输入）；两次触发这些输入相同 ⇒ 内容相同。每条重复记录新增的信息熵 = 0（仅时间戳/随机 id）。∎

**推论（定理 7 的前身）**：按「依据类」发射时，`|L|` 的增长 = `O(结论转移次数)` = `O(锚点写 + 治理裁决)`，**与 step 速率 λ、对账频率无关**。这就是「越审计越慢」闭环的结构性切断。

> 关键等价性：去重**不改变任何 `V` 字段**。`_governance_record_supports` 排除 `source=系统自动`（`u2:334-336/543`），`_latest_anchor_decision` 只认 `permission_裁决/审查_结论`（`:604-626`），`_projected_status` 只认 `审查_结论`（`:289-306`）。⇒ 注记（`状态_标注` + 系统自动）对结论**完全惰性**；删未来重复只改证据体量，不改判定。

### 2.6 定理 5（隔离）：同进程线程隔离必然失败

**命题**：若对账是纯 Python CPU 密集（jsonschema），且与请求处理共享解释器，则它按 GIL 量子（默认 5 ms）抢占，请求线程的尾延迟随对账工作量增长。

**实证**：现状已经是线程隔离（`max_workers=1`），但 0 客户端时 CPU 96.8–100%、healthz 67–104 ms【实证：根因正本 §2.4/§3.3】；19:35 形态 222 客户端 + 243 CLOSE_WAIT【中置信度，见正本 §10】。线程无法设优先级/亲和性、不可强杀、故障域不隔离。

**结论**：要满足 I4，必须**进程隔离 + CPU 预算 + 低优先级 + 可强杀**；线程池不够。∎

### 2.7 定理 6（完整性等价）：读侧逐行 schema 可分解

现状读侧 `jsonschema.validate`（`u1:183`）的唯一功能 = 判定 `Q(line) = "这一行是合法治理事件"`。对 append-only 文件：

```
Q(line) = Q_write(line) ∧ Q_history(line) ∧ Q_bytes(line)
```

- `Q_write`：append 时已校验（`u1:141`）——不可移除；
- `Q_history`：迁移时一次性对 10,107 行校验（唯一一次能确认「历史字节符合当时契约」）；
- `Q_bytes`：字节未被改/截断——由**段级 SHA-256 + manifest 守恒**承担（`Σ段长 + 尾长 == file_size`，`Σ行数 == 行数`）；
- 另加 `schema_sha`：契约漂移时对该段**重验一次**（否则「schema 收紧后旧行本就不合规」是真洞）。

⇒ 在 `Q_write ∧ Q_history ∧ Q_bytes ∧ schema_drift 检测` 成立时，**读侧逐行校验是冗余的**；检测力等价，成本从 `O(行数) × 读取次数` 变为 `O(行数) × 1 + O(段数) × 读取次数`。∎

**残留不等价（必须显式批准）**：
- 现状遇坏行**抛 `ReplayError`**（`u1:176-189`）；新方案对**已登记**坏行可跳过（默认仍可 `EUREKA_LEDGER_STRICT=1` 恢复抛错）。
- 「mtime 回拨」类免验快路径**默认关闭**；开启时结论标 `integrity=heuristic`。

### 2.8 定理 7（有界增长）

由定理 4：按依据类发射 ⇒ `|L|` 增长与 λ 无关。⇒ **性能修复不会加速账本增长**；反过来，若只修性能不做去重，注记率从 `1,464 行/天` 涨到 `12 × 86,400/W`（W=5 s 时 **207,360 行/天**，142×）——这是 D2 的 C4 发现，也是本设计把「去重」列为**第一优先级**的原因。

### 2.9 推论：最小必要工作

每趟只做四件事：

1. **读新字节**：`[watermark_off, committed]`，`committed = 最后一个 '\n'`；
2. **更新 fold**：只为命中的 ref 做 O(1) join；
3. **看锚点**：stat/hash（变了才算脏）；必要时全量 stat 扫描；
4. **求值 + 幂等发射**：只对「依据变了」的 ref 产出结论；依据未变则只记观测（telemetry），不写账本。

其余（全量重放、逐行验章、每趟追加、桥内执行、无界队列）都是**可证明的不必要工作**。

---

## 3. 三个真实分叉（隔离 subagent 的完整方案摘要）

> 三叶在**隔离上下文**中各自独立完成，倾向不同、互不参考。完整方案见各自草稿（850–1020 行）。本节只摘「内核 + 取舍 + 不解决什么」。

### 3.1 D1：增量读模型 / 物化视图

**一句话**：U1 账本是 append-only，`.anchors` 可哈希 ⇒ B7 结论是 `(账本前缀, 锚点字节, policy_version)` 的纯函数；把它的**最小充分统计量**物化为 SQLite(WAL) 关系读模型，B7 退化为 `O(锚点数) 查表 + O(新增字节) 尾部折叠`。

**数据模型（Tier-0，必建）**：
- `meta`：`schema_version / builder_version / policy_version / ledger_dev / ledger_ino / ledger_size / watermark_off / watermark_seq / head_prefix_sha256`
- `ref_fold`：`ref, n_events, first_seq, last_seq, support_mask(9bit), gn004_seq, gn004_decision, last_annotation_key`
- `anchor`：`ref, status, content_hash, mtime_ns, size, parsed_ok`
- `reconcile`：记忆化结论（`memo_ref_seq, memo_anchor_hash, memo_policy_version` + 五字段 + `reason_code`）
- `annotation_span`：`dedup_key, first_ts, last_ts, count_ledger, count_observed, open`
- `integrity` / `telemetry`（刻意分表：可复算 vs 只观测）

**算法**：冷建单遍二进制扫描 → 建 fold（10k=0.09 s / 100k=0.85 s / 1M=8.4 s）；增量 `O(Δ)`；dirty = fold 变 ∪ 锚点 hash 变；结论按 `(ref, last_seq, anchor_hash, policy_version)` 记忆化。

**关键取舍**：SQLite 只因「崩溃恢复是最贵的部分」；薄索引只存 `(off,len)`，正文仍回账本读 ⇒ 可重建性构造性成立；**不加 `dedup_key` 字段**（派生信息不升为权威，故不需要 s0601）；时间戳**不可**作水位（实测 30µs 逆序 + 格式混用），必须 `(off, seq)` 且二进制读（7 行 CRLF）。

**它不解决**：进程隔离（仍在桥内则 GIL 照样）；完整性证明（只做到「索引可重建」，不防字节篡改）；触发合并（仍每 step 一趟）。

**发现的关键语义事实（本次已独立复核）**：源 B 常数 ⇒ 74 个「一致」中 66 个是空洞一致；12 条与 GN-004 结论交集为 0 ⇒ 接 GN-004 对它们零效果。

### 3.2 D2：事件驱动流水线 / 背压与隔离

**一句话**：把 B7 从桥的请求/事件路径中彻底摘除，改为「桥侧 O(1) 脏标记单文件信箱 → 独立低优先级 worker 进程（容量 1 合并槽 + latest-wins + token bucket + 预算硬中止 + 全程可观测）→ outbox 回交桥单写者提交 U1」。

**核心论证**：B7 是**派生诊断任务**，其正确性义务是「最终收敛 + 有界滞后 + 可审计结论」，不是「每个 step 跑一趟」。因此**可合并、可丢中间趟、可限速**而不损失语义（每次只需对当前状态求值）。

**拓扑**：
```
kernel ──SSE──▶ bridge ──(热路径只做 ① 事件转发 ② 脏标记 O(1))──▶ tick.json（原子覆盖，容量恒 1）
                   │                                                   │
                   ├─ result.json（只读）◀──────────────────────────────┤
                   ├─ outbox.jsonl（≤12 行/趟）──▶ u1.append()           │
                   └─ healthz `b7` 块（add-only）                        ▼
                                                        b7-worker（独立进程，低优先级、1 核上限）
                                                        ├ 只读 .anchors / events.jsonl
                                                        ├ status.json / trips.jsonl / outbox.jsonl
                                                        └ 不写 U1 / .anchors / public
```

**关键取舍**：
- **必须进程**：线程无法给 CPU 预算/优先级/强杀/独立 RSS；现状线程隔离已实证失败。
- **有界性靠语义**：容量 1 合并槽 ⇒ `Q ≡ 0`，与事件数无关；旧队列 `Q(t)=max(0, λt−t/μ)` 会积压 973 趟/天（排空 ≈9 天）【推断：由 λ=1/80s、μ=804s 算】。
- **U1 单写者不破**：worker 不 append，注记走 outbox → 桥轻提交器（每行亚毫秒）。保持「留痕脊梁只有一个写者」。
- **注记幂等键** = `sha256(ref ‖ anchor_status ‖ anchor_content_fingerprint)`，**内嵌 rationale 文本**（不违反 8 字段契约）⇒ 崩溃后可从账本自恢复去重索引，零本地状态依赖。
- **分片键** = `(账本 realpath, 锚点目录 realpath)`。
- **B7 故障不进桥 health 判定**：诊断不得拖垮主业务；但 degraded/lag 必须可见并告警。

**它不解决**：单趟 `μ` 不变（只隔离不优化，仍是 804 s/趟、100% CPU 一核）；账本仍按趟增长（若不去重，性能修好后反而 207k 行/天）；完整性。

**真分叉（D2 明确列出）**：注记粒度（per-trip vs per-state-version）；「短暂不一致是否入账」；worker 直读账本是否绕过 replay 校验；`/api/governance/reconcile` 同步→快照；GN-004 只 gauge 不修。

### 3.3 D3：快照 + 内容寻址 / 分段 / Merkle 完整性

**一句话**：把 `events.jsonl` 当作**不可改写的字节流**：段 = 同一文件上的只读字节区间（**不切文件、不回写**），段级 SHA-256 + 原子替换的侧车 manifest 承接完整性；per-consumer **字节水位** + per-ref **半格 fold** 把 B7 从 `O(86×行×jsonschema)` 降到 `O(新增字节)`。

**核心洞察**：append-only 文件天然是「不可变前缀 + 可变尾部」⇒ 段是**描述**（`[start,end)` + 长度/行数/SHA-256/首末事件锚），不是实体。零文件切分 ⇒ 不触碰 I1。

**manifest（唯一权威侧车）**：`ledger{path,uuid,file_id,generation,committed_bytes,head_hash,sealed_head_hash}` + `segments[]` + `quarantine{torn_tail,bad_lines,faulted_segments}` + `schema{sha256,version}`；`tmp + os.replace` 原子提交，保留 5 代。

**关键取舍**：
- **不做 per-event `prev_hash` 链**：段级 SHA-256 在「manifest 可信」前提下 = 逐字节全知；跨段顺序用 `sealed_head_hash` 串联（O(段数)、零字段）；单事件 Merkle 证明只省 ~10 ms，ROI 为负，且加字段要 s0601。⇒ **零契约变更拿到同等保证**。
- **三件侧车严格分级**：manifest = 权威（丢了丢篡改基线，不静默重建）；`snapshot/watermarks/inverted` = 全可弃（删了只是变慢）。
- **恢复三值**：缓存类故障可继续；完整性类故障（截断/哈希不符/manifest 落后账本）**一律 fail-closed**，绝不允许「哈希不对但继续出结论」。
- **水位用字节偏移**，行号只作校验；封段时记录 `schema_sha`，schema 漂移触发该段重验。

**它不解决**：单独 D3 **不能根治 CPU**——v1（封段校验 + 单趟全解析）在 10k 是 0.09 s（已销事故），但 1M 仍 9.15 s/趟、RSS ~500 MB；必须叠加 per-ref fold/水位才到 5–15 ms。D3 自己承认「fold 是自然延伸」。

**诚实边界**：manifest 与账本同盘同权限被同时篡改（T4）不防；需把 `head_hash` 周期性外锚（治理流程，非本叶职权）。

### 3.4 差异表

| 维度 | D1 增量读模型 | D2 流水线/背压 | D3 分段/完整性 |
|---|---|---|---|
| 主攻 | 单趟多贵 | 跑多少次/在哪跑/滞后/可观测 | 字节可信吗/读多少 |
| 把 `O(A×M)` 降到 | `O(A + Δ)`（查表） | 不改 μ，改 λ 与拓扑 | `O(段 + Δ)`（+ fold 才到 `O(Δ)`） |
| 解决 100% CPU | ✅（μ 降 5 个数量级） | ❌（仅隔离，机器仍烧一核） | 部分（v1 10k 可，1M 需 v2） |
| 解决桥被饿死 | ❌（同进程仍抢 GIL） | ✅（进程隔离） | ❌ |
| 解决账本自增长 | ❌（只提供判重状态） | 部分（per_state_version 才根治） | ❌ |
| 解决完整性 | ❌（只保证可重建） | ❌ | ✅（fail-closed） |
| 解决崩溃恢复 | ✅（WAL/事务/重建） | ✅（tick/outbox/租约） | ✅（manifest 三值） |
| 新依赖 | `sqlite3`（stdlib） | 新进程/文件信箱 | 无（侧车 + hashlib） |
| 契约变更 | 无（若 API 不外扩） | 无（文件信箱） | 无（侧车） |
| 工程量（推断） | 4–6 pd | 4–6 pd | 4–6 pd |
| 单独上线价值 | 高（但仍在桥内） | 中（隔离但烧核） | 中（完整性但不够快） |

**结论**：三者不是三选一，而是**三个正交维度**：成本（D1）、调度（D2）、可信（D3）。简单相加会重复建设（D1 与 D3 都想维护 fold/水位）；必须按「**谁拥有哪种真相**」重新切分（§4）。

---

## 4. 融合架构：LDR（Layered Derived Reconciliation）

### 4.1 总体拓扑

```
┌─────────────────────────────── 真相源（不变，唯一写者） ───────────────────────────────┐
│  U1 events.jsonl（append-only，桥进程唯一写）        .anchors/*.json（Homura 唯一写）      │
└───────────────┬───────────────────────────────────────────────┬────────────────────────┘
                │ append 成功后喂段哈希（best-effort）             │ stat/hash（只读）
                ▼                                               ▼
┌──────────────────────── L1 账本侧车（U1 拥有，权威） ─────────────────────────┐
│  ledger_manifest.json：段表 + 段级 SHA-256 + sealed_head_hash + committed_bytes │
│  + schema_sha + quarantine；tmp+os.replace；保留 5 代                           │
└───────────────┬───────────────────────────────────────────────────────────────┘
                │ 只读（committed_bytes = 水位上界）
                ▼
┌──────────────────────── L2 派生读模型（可弃，重建即真理） ────────────────────┐
│  ref_fold（9bit support_mask + gn004 argmax）                                   │
│  anchor（status + content_hash + stat 缓存）                                    │
│  reconcile（记忆化结论 + reason_code）                                          │
│  annotation_span（依据区间 + count_ledger / count_observed）                     │
│  meta（watermark_off/seq、policy_version、file identity）                        │
└───────────────┬───────────────────────────────────────────────────────────────┘
                │ O(1) 读
                ▼
┌──────────────── L3 求值与发射（独立 b7-worker 进程，低优先级、可强杀） ────────┐
│  tick（容量 1，latest-wins） → 读 Δ → 更新 fold → stat/hash 锚点 → 求值脏 ref    │
│  → 依据变化？是：写 outbox 一条；否：只写 trips.jsonl（观测）                    │
│  → status.json（state/lag/coalesced/annotations/persistent）                    │
└───────────────┬───────────────────────────────────────────────────────────────┘
                │ outbox.jsonl（≤12 行/趟，幂等键）
                ▼
┌──────────────── L4 桥（单写者 + 只读状态面） ─────────────────────────────────┐
│  热路径：事件转发 + 脏标记 O(1)（200ms 节流原子写 tick）                        │
│  轻提交器：outbox → u1.append()（保持单写者）                                   │
│  healthz `b7` 块（add-only）：state/lagMs/queueDepth(≤1)/coalesced/             │
│    annotationsEmitted/persistentInconsistencies/watermark/integrity             │
│  /api/governance/reconcile：返回最近 result.json 快照 + X-B7-Lag（形状不变）      │
└───────────────────────────────────────────────────────────────────────────────┘
```

### 4.2 五层职责（每层只拥有一种真相）

| 层 | 拥有 | 不拥有 | 失败后果 |
|---|---|---|---|
| **L0 真相源** | 字节与锚点 | 任何派生 | 不可替代 |
| **L1 manifest** | 完整性基线 + `committed_bytes` | 语义/结论 | 丢了丢篡改基线（不静默重建），B7 降级 |
| **L2 读模型** | 语义折叠 + 记忆化 | 权威性 | 删了重建，只变慢 |
| **L3 求值** | 结论 + 发射意图 | U1 写权、锚点写权 | 崩溃重启，幂等重放 |
| **L4 桥** | 请求路径 + U1 单写 | 求值 | 桥挂则 worker 停；账本不丢 |

### 4.3 核心裁决：**增量用在贵的地方，全扫用在便宜的地方**

这是本设计与三个叶的关键差别，也是「巧妙」所在：

- **贵的维度 = 账本行数 M**（10k→1M，每行 7.8µs 解析）⇒ **必须增量**（fold + 字节水位）。
- **便宜的维度 = 锚点数 A**（86 个 stat 0.5 ms、hash 86 个 <5 ms）⇒ **每趟全扫**，不做细粒度 dirty tracking。
- 理由：细粒度 dirty tracking 是**正确性风险**（漏标记就漏检），而全扫 A 的代价在 A=86 时只有毫秒级；把风险放在「必须增量」的地方，把简单放在「可以全扫」的地方。
- 规模拐点：A=1k 时全扫 stat ≈ 6 ms、hash ≈ 60 ms，仍可接受；A=10k 时启 `ReadDirectoryChangesW`（溢出则回退全扫）。**拐点显式，不靠猜**。

> 这消解了 D1 与 D2 的表面冲突：D2 说「不要按 ref 增量」（因为策略可能跨 ref），D1 说「按 ref fold」。融合答案是：**数据获取按 ref 增量（当前谓词确实 per-ref），求值范围每趟全量 A（便宜且安全）**；并用 `policy_version` + 差分测试守住「per-ref 依赖」这一前提。一旦策略跨 ref，`policy_version` 变 ⇒ 全量重建 + 每趟全扫。

### 4.4 幂等发射：依据键 + 区间 + 解除

```
basis_key(r) = sha256(
    policy_version ‖ r ‖ anchor_status ‖ projected_status
  ‖ has_governance_record ‖ anchor_basis_hash
)[:16]
```

- `anchor_basis_hash`：优先 `handover_sections.final_result.content_fingerprint`（锚点内已有，实测存在），缺失则 `sha256(规范化 JSON)`。**刻意不用 mtime/updated_at**——Homura 原样重写同状态不得制造新注记。
- **发射规则**：`basis_key` 变 ⇒ append **一条** `状态_标注`（rationale 内嵌 `[b7:<key>]`）；未变 ⇒ **不 append**，只 `trips.jsonl` + `annotation_span.count_observed++`。
- **解除规则**：旧 basis 关闭时 append 一条「解除」注记（同 event_type，decision 明确「解除」），并关闭 span。⇒ 「曾提出过」= 首事件 + 区间 + 解除事件，三者齐备。
- **历史 6,486 行**：**不回写、不删除、不追加折叠声明**；离线构建 `annotation_span`，把每个 ref 的 538–542 行折成 **1 个 open span**（`count_ledger=542`），并提供 `tools/ledger_audit.py` 输出「12 个区间、6,486 行、同一 rationale」的可复核报告。⇒ 账本自证「曾经提出过」，但不被重新解释。

> 若人类要求「账本自证观测次数」，可选**保守退路**：不写 542 条，只在 span 关闭时写一条「累计观测 N 次」的聚合注记（仍是 8 字段，不需 schema 变更）。这是 §12 的裁决点 F1-c。

### 4.5 三源一致性协议（ledger → manifest → DB）

**写路径**（U1 `_append`，在持久写成功之后）：
1. `write(line)` + flush（现有）；
2. `hasher.update(line_bytes)`（内存，O(1)）；
3. 达段阈值（4 MiB / 20k 行 / 7 d / 干净关机）⇒ `sha256` 封段，`committed_bytes = 最后 '\n' 之后`，`tmp + os.replace` 提交 manifest（保留 5 代）；
4. 侧车失败 ⇒ **只记日志 + `manifest_stale=true`**，绝不阻断 append（留痕脊梁优先）。

**读路径**（worker，每趟）：
1. 读 manifest；校验 `format` / `schema_sha` / `Σ段长 + 尾长 == file_size`；
2. `committed = manifest.committed_bytes`（若 manifest 落后，用 `last_newline_end(file)` 兜底并标 `degraded`）；
3. 读 `[watermark_off, committed)`，只解析新字节；逐行 `json.loads`（**不跑 jsonschema**——已由 `Q_write ∧ Q_history` 覆盖）；尾部半行入 `quarantine.torn_tail`，下次覆盖；
4. 更新 fold + `watermark_off/seq`（**同一 SQLite 事务**）；
5. 求值 → 发射意图。

**崩溃点分析**：

| 崩溃点 | 结果 | 恢复 |
|---|---|---|
| append 写到一半 | 尾半行 | `committed` 回退到最后 `\n`；半行隔离；重写时覆盖（不重复） |
| append 完成、manifest 未提交 | manifest 落后 | 用 `last_newline_end` 兜底；下次封段补上 |
| manifest 提交、DB 未提交 | DB 落后 | 从旧 `watermark_off` 重放；fold 幂等 |
| DB 提交、outbox 未写 | 结论已存、注记未发 | 下一趟 basis 对比会发现「未发射」并补发（幂等键去重） |
| outbox 写、桥未提交 | 注记待发 | 桥重启后扫 outbox；键去重 |
| 桥提交、worker 未更新 span | span 落后 | 下一趟从账本 `last_annotation_key` 回读（D2 的 key 内嵌 rationale 正是为此） |

⇒ I8 成立：**每一步都幂等，任一前缀可重放**。

### 4.6 为什么这些手段不打架（冲突消解表）

| 潜在冲突 | 消解 |
|---|---|
| D1 fold vs D3 fold（重复建设） | **只有一个 fold，归 L2**；D3 只提供 `committed_bytes` + 段哈希，不维护语义 fold。D1 的 SQLite 就是 L2。 |
| D1「按 ref 增量」vs D2「不要按 ref 增量」 | 数据获取按 ref（谓词确实 per-ref）；求值范围每趟全量 A；`policy_version` + 差分测试守住前提。见 §4.3。 |
| D2 进程隔离 vs D1 仍想同进程 | **进程是硬要求**（定理 5）；D1 的读模型作为库被 worker 进程打开（单写多读 WAL）。桥内只留 O(1) 脏标记与轻提交器。 |
| D2 worker 不写 U1 vs D1 span 需要落账 | worker 只写 outbox；桥单写者提交；span 由 worker 在「账本已含该 key」后推进（可回读账本，无分布式事务）。 |
| D3 fail-closed vs D1「索引可重建」 | **不同对象**：manifest 故障 ⇒ B7 降级（不输出一致）；DB 故障 ⇒ 重建（不升格为完整性故障）。 |
| D3「读侧校验降级」vs B7 想快 | 三个前置（写侧校验/历史一次/schema 漂移重验）是**契约**，不是优化开关；缺失任一项则拒绝启用快路径。 |
| D2 per-trip 保语义 vs 定理 7 | per-trip 只是**过渡开关**；默认 `per_state_version`，per-trip 时 W 必须 ≥300 s 且显式登记（否则增长失控）。 |

### 4.7 故障矩阵与降级

| 故障 | 桥 | B7 状态 | 结论 | 处置 |
|---|---|---|---|---|
| worker 挂 | 200 | `failed`（lag 增长） | 停更，不输出新结论 | guard/桥重启 worker（退避）；阈值告警 |
| tick 丢 | 200 | `degraded` | 最多滞后 `SAFETY_TICK=300s` | 定时兜底 tick |
| DB 锁/损坏 | 200 | `degraded` | 用旧快照，标 stale | 重建（1M 冷建 8.4 s） |
| 段哈希不符 | 200 | `integrity_failed` | **不输出「一致」**（fail-closed） | 告警 + 人工；隔离该段 |
| 尾部半行 | 200 | `ok`（登记） | 以最后完整行为准 | 下次覆盖；不重复 |
| schema 漂移 | 200 | `degraded` | 对该段重验；不合规 ⇒ fail-closed | 人工裁决 |
| 锚点半写/解析失败 | 200 | `ok`（`anchor_unstable`） | 保留上次 hash，不发射新结论 | 下趟重试 |
| outbox 溢出 | 200 | `degraded` | 注记延迟 | 键幂等 ⇒ 下趟重发；不永久丢 |
| 双 worker | 200 | 单活 | — | 分片锁（pid+start time），第二个退出 |
| 账本被替换（dev/ino 变） | 200 | `degraded` | 旧 DB 归档 | 重建；manifest 重新绑定 |
| 时钟回拨 | 200 | `ok` | 顺序仍按 `(ts,seq)` | 水位用字节，不用时钟 |

### 4.8 与现有代码的接缝（最小改造点，不改 `public/`）

> 以下只是**接缝清单**，不是实现；所有改动都必须先走 `.trae/documents/` 变更档 + GN-004。

| 接缝 | 现状 | LDR 改法 | 契约影响 |
|---|---|---|---|
| 触发 | `u0_governance_consumer.py:2572-2574` 直接 submit | 换成 `b7_kick(reason)`：内存 gen++，200ms 节流写 `tick.json` | 无 |
| 执行器 | `:278-280` 线程池 | 退役（保留 legacy 开关）；worker 进程 | 无 |
| B7 入口 | `:2778-2789` `reconcile_all` | 改为「读 result.json 快照 / 或触发一次同步求值（仅测试）」 | 无 |
| 回放 | `u1:160-204` 每行 schema | 索引化 `replay(ref)`（同签名、同异常语义）+ 尾部增量 | 无（若只优化实现）；新增 `fold()` 则 MINOR |
| 对账 | `u2:392-479` 逐 ref replay | 改为 `reconcile_from_fold(folds, anchors)`；五字段逐字一致 | 无（内部函数） |
| 发射 | `u2:353-389` 每趟 append | basis 对比 + outbox；解除事件 | **语义变更，需批准** |
| 锚点读取 | `u0:2755-2775` 每趟全读 | stat/hash 缓存 + 全扫（§4.3） | 无 |
| 日志 | `u0_http_bridge.py:3418` 单文件 | `RotatingFileHandler` 语义（归档不删）+ B7 独立 `b7.log` | 无 |
| 健康 | `u0:2033` healthz | add-only `b7` 块；`/api/governance/reconcile` 返回快照 + 滞后头 | add-only（建议） |
| guard | `u0_bridge_standalone.py:260-294` | 读 `status.json` + CPU 预算；**只重启 worker，不杀桥** | 无 |

> 关于 `fold()` API：若不改 `.pyi`，B7 可用「索引化 `replay()` + 全局水位记忆化」；要 per-ref 增量到 1M 仍需一个读模型接口。**推荐 s0601 MINOR 只加 `replay_fold(ref)` / `watermark()`**（add-only）；备选是 B7 自行读 `_DATA_FILE`（有 `_iter_ledger_events` 先例，但泄漏存储细节）。见 §12 F9。

---

## 5. 复杂度模型与规模预测

### 5.1 公式

```
现状:        μ0(A,M) = A × M × c_schema
局部修(去schema): μ1(A,M) = A × M × c_json
单遍+分桶:    μ2(A,M) = M × c_json + A × c_eval
LDR-稳态:    μ3(A,ΔM,D) = ΔM × c_parse + A × c_stat_hash + D × c_eval + 段校验摊销
LDR-冷建:    C(M) = M × c_parse + M × c_fold        （一次性，可离线）
负载:        ρ = λ_eff × μ,   λ_eff = min(λ, 1/W, 1/μ)
积压:        现状 Q(t)=max(0, λt − t/μ)；LDR Q ≡ 0（容量 1）
滞后:        L ≈ W + μ（稳态），≤ 2μ + W（最坏）
CPU:         min(1, λ_eff × μ)
```

**实测常数**：

| 常数 | 值 | 来源 |
|---|---|---|
| `c_schema` | **924.6 µs/行** | 9.345 s / 10,107【实证】 |
| `c_json` | **7.81 µs/行** | 0.079 s / 10,107【实证】 |
| `c_parse+fold` | **~8.3 µs/行** | 0.084 s / 10k【实证：D1 冷建】 |
| `c_stat` | **5.8 µs/锚点** | 86 个 0.5 ms【实证：D1 实测】 |
| `c_eval` | **~10 µs/ref** | 【推断：谓词 + 字典，需标定】 |
| `c_sha`（段） | ~2.5 µs/KB（400 MB/s） | 【推断：需实测标定】 |

### 5.2 三档规模（A=86；λ=1/80 s 与 1/s）

| 规模 | 现状/趟 | 只去 schema | 单遍+分桶 | **LDR 稳态** | LDR CPU@1/80s | LDR CPU@1/s |
|---|---|---|---|---|---|---|
| **10k 行** | **803.7 s** | 6.8 s | 0.084 s | **≈3–5 ms** | **~0.006%** | **~0.5%** |
| **100k 行** | 7,951 s（2.2 h） | 68 s | 0.84 s | **≈3–6 ms** | ~0.007% | ~0.6% |
| **1M 行** | 79,515 s（22.1 h） | 680 s | 8.4 s | **≈5–15 ms** | ≤0.02% | **0.5–1.5%** |

冷建：10k **0.09 s** / 100k **0.85 s** / 1M **8.4 s**（一次性；worker 启动可后台做，桥不等）。
段校验：4 MiB/段 ≈ 10–25 ms；1M/500 MB ≈ 125 段 ⇒ 全量校验 ~1.3–3 s，**只在冷启/审计**，不在热路径。

### 5.3 锚点维度（A 增长）

| A | 现状（M=10k） | LDR（stat+hash 全扫） | 拐点处置 |
|---|---|---|---|
| 86 | 803.7 s | **~3–5 ms** | — |
| 1,000 | 9,346 s | **~20–60 ms** | 仍全扫 |
| 10,000 | 93,460 s | **~0.2–0.6 s** | 启 `ReadDirectoryChangesW`，溢出回退全扫 |

> N 维成本不会被 D1/D2 消除（O(A) 读文件 + 谓词）；但 LDR 把它变成**线性、有界、可预算中止**，而现状是 A×M。A=10k 时若需 <100 ms，必须目录通知或 per-ref 索引。

### 5.4 与「局部修 performance」的对比（为什么架构上更优）

| 方案 | 10k/趟 | 100k/趟 | 1M/趟 | 1M@1/80s | 1M@1/s | 账本增长 | 桥隔离 | 完整性 |
|---|---|---|---|---|---|---|---|---|
| 现状 | 804 s | 2.2 h | 22 h | 饱和（100% 一核，lag 增长） | 饱和 | 无界（+12/趟） | ❌ | 逐行（慢） |
| audit B1（去 schema） | 6.8 s | 68 s | 680 s | **850%**（饱和） | 饱和 | 无界 | ❌ | ❌ |
| audit B1+B2（单遍分桶） | 0.084 s | 0.84 s | 8.4 s | **10.5%** | 840%（饱和） | 无界 | ❌ | ❌ |
| audit B1+B2+B3（合并） | 0.084 s | 0.84 s | 8.4 s | 10.5% | 饱和 | **仍无界** | 部分 | ❌ |
| 仅 D2（隔离） | 804 s | 2.2 h | 22 h | 饱和 | 饱和 | 无界 | ✅ | ❌ |
| **LDR（融合）** | **3–5 ms** | **3–6 ms** | **5–15 ms** | **≤0.02%** | **0.5–1.5%** | **有界（转移数）** | ✅ | ✅ fail-closed |

> 读法：μ > 1 s 时「@1/s」没有百分比意义——单核已饱和，表现为 lag 无界增长；故标「饱和」。B1+B2 在 1M/1s 需 8.4 核，仍不可接受；LDR 是唯一在所有档位都留 50× 以上余量的方案。

> 关键：audit 的 6 条里，1/2 仍 `O(A×M)` 或 `O(M)`；3 只改调度；4 是去重；5 是 GN-004；6 是日志。**没有一条改变「每趟仍要碰全账本」这一事实**。LDR 把 M 从热路径移除，并把证据增长从「观测次数」改为「结论转移次数」——这是**算法与证据模型**的双重改变，不是局部调参。

### 5.5 常数标定计划（诚实标注推断）

必须在实现前/首 WP 内实测标定（否则本表后半是推断）：
1. `c_eval`（每 ref 谓词）——用 86/1k/10k 合成锚点测；
2. `c_sha`（本机 SHA-256 吞吐）——4 MiB × 100 次；
3. SQLite 事务/查询延迟（Windows/WAL，含杀毒软件影响）；
4. 段封/ manifest 原子替换延迟；
5. 冷建 RSS（1M 行流式解析）；
6. 桥 healthz p99 在 worker 满载时的实测。

---

## 6. 语义等价（原意对齐）

### 6.1 「原意」的形式化

| 原意 | 形式化 | LDR 如何满足 |
|---|---|---|
| 可审计 | 任一结论可回链到事件 id + 字节区间 + 策略版本 | `reconcile` 存 `memo_*` + `evidence id`；manifest 给字节区间；`policy_version` 可复算 |
| append-only | 不修改/删除已写事件 | 不回写；只追加；历史原样 |
| 不丢证据 | 每个「曾提出过」可证 | 首事件 + `annotation_span` 区间 + 解除事件；`trips.jsonl` 留观测 |
| 同一输入同一结论 | `F` 纯函数 | fold 半格 + `(ts,seq)` 排序 + `policy_version`；差分测试 |
| 人工介入可追溯 | 谁在何时改了什么 | 注记保留 `id/timestamp/source`；span 给区间；解除有事件 |
| 完整性 | 字节不可被静默篡改 | 段级 SHA-256 + 守恒 + schema_sha；fail-closed |

### 6.2 逐字段等价

| 字段 | 现状 | LDR | 等价依据 |
|---|---|---|---|
| `anchor_status` | 读 `.anchors` JSON 的 `status` | 同（stat/hash 缓存，内容不变则复用） | 同一字节源 |
| `projected_status` | `evaluate_closure({id}, None)` | **仍传 None**（默认） | 不接线 ⇒ 逐位一致 |
| `consistent` | `anchor_status == projected_status` | 同式 | 直接复用 |
| `has_governance_record` | 遍历 events 真值表（`u2:324-350`） | 9-bit `support_mask` | 3×3 组合完备编码；alias 归一在 fold 时做 |
| `human_intervention` | `not consistent and not supports` | 同式 | 直接复用 |
| `logged_event_id` | 每条注记的新 UUID | 该 basis 首条注记 id（未发射则 None） | 语义从「本次」改为「该区间」；**需批准** |

> `logged_event_id` 是唯一**语义解释变化**的字段：现状 = 本次对账写的那条；LDR = 该依据区间的首条。全仓检索该字段仅出现在 `u2_upgrade_reconcile.py` 与其测试 `test_u2_b8b7.py`【实证】，无其他消费者；风险低但仍登记。

### 6.3 去重是否损失证据（关键论证）

**不损失治理证据，只损失一个运行计数。**

1. **语义层**：542 条同 `rationale`/同 `closure_status` 的事件不是 542 个决策，是同一判定被采样 542 次。治理事件的单位是「决策/状态」（`u1` docstring 自述）。
2. **证据层**：真正的可审计事实是三个时刻——首次观测（首事件 id）、持续到何时（span.last_ts + count_ledger）、解除时刻（解除事件）。三者都保留。
3. **丢失项**：`count_observed`（对账跑了多少趟看到它）是运行指标，且**本来就不可靠**——趟数由 step 速率决定，不由问题严重度决定。把 542 当严重度读是误读。
4. **可选补偿**：若人类要求账本自证次数，用「span 关闭时一条聚合注记」（`decision="累计观测 N 次"`，8 字段内），总量 O(转移数)。

> 这是 §12 F1 的裁决点：**治理事件 = 决策（可去重）还是 = 观测采样（不可去重）**。我倾向「决策」，但不自行拍板。

### 6.4 GN-004 恒 None 的处置

**事实**：`_extract_gn004_conclusion` 恒 None（`u2:289-306`）；全账本 58 条 `审查_结论` 与 86 锚点**交集 0** ⇒ **接线不会消除 12 条**，只会改变「一致」的含义（74 条可能整体翻转）。

**三条路线（不自行拍板）**：
- **A（推荐现在）**：保持 None，但在读模型加 `reason_code`：
  - `R-VACUOUS-UNDECIDED`（双侧不可判定，空洞一致）
  - `R-CONST-PROJECTION`（锚点非该态但投影恒不可判定 —— 当前 12 条）
  - `R-SUPPORTED` / `R-UNRESOLVED`
  并在 gauge 暴露 `vacuousCount / unresolvedCount / supportedCount`。**不改账本语义**，只把「 epistemic 状态」显式化。
- **B（影子）**：实现解析 + `EUREKA_GN004_CONCLUSION_ENABLED=0` 默认关；影子跑 ≥50 趟对比，确认翻转面后再议。
- **C（真接线）**：接线并重新定义源 B（语义变更，需 GN-004 + 人类 + 可能 s0601）。

> 禁止：用「静默跳过」冒充一致；用「接 GN-004」宣称修好 12 条（事实不成立）。

### 6.5 12 条永久不一致的处置

**不能**：删注记、回写历史、改锚点状态、假装一致。
**可以**：
- 保留 12 个 open span（各 1 条首事件 + 区间 + 当前 gauge）；
- `status.persistentInconsistencies = 12`（每趟覆盖写，不追加）；
- `healthz.b7.persistentInconsistencies = 12`；
- 每条 `reason_code=R-CONST-PROJECTION`，附「投影侧信息不足」而非「疑似人类介入」的**读模型解释**（账本原文不改）；并在读模型标注「探针/测试锚点」类别（来自 `handover_sections.process`，仅派生展示）；
- 人类/GN-004 若要真正消除，需为这 12 个 ref **补治理证据**（裁决/结论），这是治理动作，不是代码修复。

> §12 F4：是「gauge + span」（推荐）、「逐条裁决」、「显式抑制」三选一。抑制风险最高（安静 ≠ 一致）。

### 6.6 历史 10,107 行迁移

| 动作 | 做/不做 | 理由 |
|---|---|---|
| 回写/重排/删除 | **不做** | I1 |
| 建 manifest（只读分段 + 哈希） | 做 | 一次性；不改文件 |
| 建 fold/span 索引 | 做 | 只读账本；可重建 |
| 一次性 schema 校验 | 做 | `Q_history`；9.3 s 离线 |
| 追加「折叠声明」事件 | **默认不做** | 会重新解释历史；需批准（F8） |
| 旧账本独立审计 | 做 | `tools/ledger_audit.py`（新工具，离线；不动产品路径） |
| 版本化/回滚 | 做 | manifest `format/1`、DB `schema_version`；未知 major 拒绝 |

### 6.7 残留不等价清单（必须显式批准）

| # | 不等价 | 影响 | 处置 |
|---|---|---|---|
| N1 | 注记粒度 per-trip → per-basis | 账本体积/审计口径 | 默认 per-basis；per-trip 保留开关（W≥300s） |
| N2 | 短暂不一致（两趟之间恢复）不入账 | 「曾短暂不一致」只在 trips | 显式登记；跃迁记录补强 |
| N3 | 读侧逐行 schema → 写侧 + 一次 + 段哈希 | 防线形态变化 | `EUREKA_LEDGER_STRICT=1` 可回退；需批准 |
| N4 | 坏行：抛 `ReplayError` → 已登记可跳过 | 局部降级 | 仅对已登记且已 loud 的行；strict 恢复 |
| N5 | `/api/governance/reconcile` 同步 → 快照 | 可能旧结果 | 形状不变 + `X-B7-Lag`；无生产消费者【实证：仓内】 |
| N6 | `logged_event_id` 解释变化 | 消费者若当运行 id | 全仓检索；登记 |
| N7 | `replay()` 排序仍按 timestamp | 不改 | 保持现状（改了才是不等价） |

---

## 7. 未来扩展（不假设 86 锚点 / 单进程永久成立）

### 7.1 分区与水平扩展

- **分片键** = `(账本 realpath, 锚点目录 realpath)`；一 shard 一 worker（锁 + 启动时间双判）。
- **多项目**：每项目独立账本/锚点目录 ⇒ 天然分片；worker 注册表（`b7/shards.json`）只读。
- **多分支/多实例**：`EUREKA_LEDGER_PATH` / `EUREKA_BRIDGE_ANCHORS_DIR` 已支持；SI 自然隔离。
- **共享账本多桥**（若出现）：只能有一个 worker（分片锁）；桥各自只读 `result.json`，不重复计算。
- **水平读**：SQLite WAL 单写多读；`/api/governance/*` 用只读连接；未来可加只读副本（复制 DB 或共享只读挂载）。

### 7.2 更大规模

- **1k 锚点**：全扫 stat/hash ~20–60 ms；验收阈值按 A 线性放宽。
- **10k 锚点**：启 `ReadDirectoryChangesW`（溢出回退全扫）；或 per-ref 索引 + 只读脏段。
- **1M+ 行**：fold O(1)/ref；段校验 O(段数) 仅冷启；流式解析 RSS <150 MB（Tier-1 索引可选，~40 MB）。
- **并发 step**：合并槽 Q=1；CPU = λ_eff×μ；λ=100/s × 5ms = 50% 单核 ⇒ token bucket + 预算中止（单趟 ≤5 s，硬 deadline）。

### 7.3 新复杂度（多策略/跨 ref）

- 新增策略谓词若跨 ref ⇒ `policy_version` 变 ⇒ 全量重建 + 每趟全扫；**不得**继续用 per-ref fold（定理 1 的边界）。
- 新增事件类型/字段 ⇒ schema 变更 ⇒ s0601；段 `schema_sha` 触发重验。
- 新增消费者（审计/报表）⇒ 只读 DB/段，不碰热路径。

### 7.4 资源护栏（对齐 AGENTS §4.15/§4.16）

- worker：RSS ~60–120 MB（实测待标定）、1 核上限、BELOW_NORMAL、无窗（`CREATE_NO_WINDOW`）、单趟 deadline 5 s、无无界循环。
- spawn 前检查 avail ≥6144 MB；与共享核/桥的预算叠加后仍 <N=4 背景。
- 清场只按自有 PID/端口，禁按名；跨线重载先通告。

---

## 8. 迁移与回滚

### 8.1 阶段（推荐 Tier C）

| 阶段 | 内容 | 门槛 | 回滚 |
|---|---|---|---|
| **P0 只读建 manifest** | 离线分段 + 哈希 + 一次性 schema；不改账本 | `Σ` 守恒；坏行登记 | 删侧车 |
| **P1 止血 + 去重** | 索引化 `replay`（单遍/去 schema）；合并调度；basis 去重 + span；日志轮转；healthz b7 | 10k μ<50 ms；第二趟 append=0；桥 p99<100 ms | env 回 legacy；账本不动 |
| **P2 完整性 + 增量** | manifest 接入读路径；fold + 水位；冷建 | 1M μ<300 ms；哈希故障 fail-closed | 关 manifest 快路径；回单遍 |
| **P3 进程隔离** | worker 进程 + outbox + guard 预算 | worker 崩溃可恢复；CPU<5%；lag<10 s | 回桥内合并器（仍比现状快） |
| **P4 扩展** | 目录通知、多 shard、外部锚 | A=10k / 多项目 | 逐项开关 |

### 8.2 影子与切换

- **影子期**：旧路径仍权威（per-trip）；新路径只算不写（`compute-only`），每趟对比五字段，≥50 趟全等才切换。
- **切换**：`EUREKA_B7_ENGINE=ldr`；先去重关（per-trip）跑一轮，再开 `per_state_version`（需批准）。
- **回滚矩阵**：引擎 / 去重 / manifest / fold / worker 各自独立开关；账本永不回写；侧车可删。
- **版本化**：manifest `format/1`（major 不符拒绝）；DB `schema_version`（不符重建）；`builder_version`（fold 定义变 ⇒ 重建）。

---

## 9. 测试与验收

### 9.1 通道 A（机械化，必须）

| 组 | 用例 | 判据 | 红先证（反向断言必须失败） |
|---|---|---|---|
| L0 | 契约：事件 8 字段不变；manifest 格式；DB schema | 双通过/双拒绝 | 改字段数 → 契约测试必红 |
| L1 | **差分 F**：随机 `(L 前缀, A)`，fold 结果 == 全量 replay | 五字段逐字相等 | 故意丢 1 个 support bit → 差分必红 |
| L2 | 冷建 10k/100k/1M | 0.09/0.85/8.4 s ±50% | 断言 10k<0.01 s 必红 |
| L3 | 稳态：第二趟 append=0；100 submit → ≤2 趟 | append==0；trips≤2 | 容量改 100 → 「≤2」必红 |
| L4 | 崩溃注入：append 前/后、manifest 前/后、DB 前/后、outbox 前/后 | 每点恢复后不变量成立 | 跳过幂等 → 重复注记必红 |
| L5 | 故障注入：撕裂尾、位翻转、schema 漂移、坏行、锚点半写、DB 损坏、账本替换 | 各自三值状态正确；完整性 fail-closed | 关校验 → 「不输出一致」必红 |
| L6 | 并发：双 worker、桥写+worker 读、读中写 | 单活；无撕裂；无死锁 | 去锁 → 双写/重复必红 |
| L7 | 幂等：同输入两跑；删 DB 重建 | 第二跑 append=0；重建后同结论同 span | 依赖本地状态 → 重建不一致必红 |
| L8 | 性能：p50/p95/p99（≥50 趟；标注「负载敏感」） | 10k p95<50 ms；100k<150 ms；1M<300 ms | 人为注入 100 ms 延迟 → 「p95<50 ms」必红；空跑恒真则判据无效 |

**必测阈值**：
- `replay(ref)` p95 < 50 ms（10k）；单趟 <50 ms；冷建 1M <15 s；
- 第二趟 append = 0；100 次 submit → ≤2 趟；
- worker CPU @λ=1/80s <5%；@λ=1/s <20%；
- lag p95 ≤ W+2μ；桥 healthz p99 <100 ms（worker 满载）；
- 完整性故障 ⇒ `integrity_failed` 且 **0 条** `consistent=True`。

### 9.2 通道 B（机械活测，只设计不执行）

| 案 | 触发 | 机判判据 | 陷阱规避 |
|---|---|---|---|
| B1 单回合 | 原生 setter 注入一条真实提示词 → step.ended | worker CPU 峰值<30%、5 min 回落；healthz p99<100 ms；首趟 ledger Δ≤12（初始 span）且重复趟 Δ=0；lag<10 s | 区分 UI 驱动 vs 直连核注入（R-04#1） |
| B2 第二回合 | 重复同输入 | ledger Δ=0；span.count_observed+1；trips+1 | 必须等首趟完成（否则判据不稳） |
| B3 kill worker | 中途杀 worker | 桥 200；state=failed→重启；lag 恢复；无重复注记 | 只杀自有 PID；用 `creationflags` |
| B4 段损坏（沙箱副本） | 改 1 字节 | `integrity_failed`；无一致输出；告警 | 必须副本，不碰真账本 |
| B5 100 回合突发 | 连续注入 | queueDepth≤1；coalesced 增长；桥 p99 不变 | 单次 ≤5 min；拆批 |

**器械自检**（每案必做）：注入内容可在核侧检索；目标锚点 `querySelector` 命中>0；reload 类 `timeOrigin` 变 + `nav_type=reload`；进程类 PID/端口 owner 双栈去重。**任一项不成立 ⇒ 该案「当前不可判定」，不报红/绿。**

### 9.3 回归面

U1（`test_u1_*`）、U2（`test_u2_b8b7.py` / `test_u2_write_before_decision.py` / `test_u2_b3b5.py`）、桥（`test_u0_blackbox.py` / 桥单测）、F20–F24 治理对账、f27 探针；以及 `u0_governance_consumer.py:1618` 的 anchor-write readback（索引化 `replay` 的同签名等价）。

---

## 10. 风险与工程量

### 10.1 风险表

| # | 风险 | 级别 | 缓解 |
|---|---|---|---|
| R1 | 去重是治理语义变更 | 高 | GN-004 + 人类批准；默认 per-trip 开关；span/trips 补证 |
| R2 | 读侧校验降级被视为削弱防线 | 高 | 三前置 + fail-closed + strict env；一次性历史校验 |
| R3 | 接线 GN-004 导致 74 条结论翻转 | 高 | 默认不接线；`reason_code` 替代；影子 |
| R4 | SQLite/WAL 在 Windows/杀软下异常 | 中 | 压测；两文件 JSON 退路；单写多读 |
| R5 | worker 生命周期/双实例 | 中 | 分片锁；父进程 watchdog；无窗 |
| R6 | outbox 丢/重复 | 中 | 键幂等；账本回读；溢出 degraded |
| R7 | 1k+ 锚点 stat/hash 成本 | 中 | 目录通知；阈值；分片 |
| R8 | 迁移期双跑掩盖差异 | 中 | ≥50 趟差分；逐字段；失败即停 |
| R9 | 「安静被误读为一致」 | 高 | gauge + reason_code + 文档；12 条未决持续可见 |
| R10 | 奠基期过度工程 | 中 | 三档位；每阶段独立可上线/回滚 |

### 10.2 工程量（推断，人日；1 WP≈0.5–1 人日）

| 包 | 内容 | 人日 |
|---|---|---|
| W1 | 索引化 `replay`（单遍 + 去 schema + 尾增量） | 2–3 |
| W2 | 合并调度 + 容量 1 + tick | 1–2 |
| W3 | basis 去重 + span + 解除事件 + 历史 span 构建 | 2–3 |
| W4 | manifest 分段 + 哈希 + 迁移 + 审计工具 | 3–4 |
| W5 | fold + SQLite + 冷建/增量 + 记忆化 | 3–4 |
| W6 | worker 进程 + outbox + 单写者提交 | 2–3 |
| W7 | healthz/guard/日志轮转/观测 | 1–2 |
| W8 | 测试（差分/崩溃/故障/性能/红先证）+ 回归 | 3–4 |
| **合计** | Tier A 3–5；Tier B 12–18；Tier C 10–14 | |

---

## 11. 与 audit「6 条补丁」的关系（为什么不是补丁集）

| audit 项 | 单独做能解决 | 单独做留下什么 | LDR 里它的位置 |
|---|---|---|---|
| B1 去 schema | 118× | 仍 O(A×M)；1M 680 s | 被定理 6 吸收（写侧 + 一次 + 段哈希） |
| B2 单遍分桶 | O(M) | 1M 8.4 s/趟；@1/s 84% | 冷建路径；稳态由 fold 取代 |
| B3 合并 | 队列不炸 | μ 不变；烧核；滞后 13 min | L3 的 tick/容量 1 |
| B4 注记去重 | 账本不涨 | 无 span/解除/观测分离 | 升级为 basis + span + trips |
| B5 GN-004 | —— | 对 12 条零效果（交集 0） | 改为 `reason_code` + 影子，不擅自接线 |
| B6 日志轮转 | 磁盘 | 不解决 CPU | L4 日志（+ B7 独立日志） |

⇒ audit 的 6 条是**必要条件**，不是**充分架构**。LDR 把其中 5 条重新表述为「层与不变量」，并补上 audit 未覆盖的三件事：**证据模型（区间）**、**完整性（段哈希）**、**诚实性（空洞一致/未决 gauge）**。

---

## 12. 决策点（供人类裁决，本文不拍板）

> 每条都给选项与我的倾向；**倾向不是裁决**。

**F1 注记粒度（最重要）**
- (a) per-basis（推荐）：每个「结论依据」1 条 + 解除 1 条；历史 6,486 行折成 12 span（只读）。
- (b) per-trip（现状）：增长无界；若选此，W 必须 ≥300 s，且账本增长仍 3,456 行/天（1.2M/年）。
- (c) per-basis + 关闭时聚合计数（折中）。
- 需：GN-004 + 人类；变更档。

**F2 读侧校验降级**
- (a) 写侧 + 一次历史 + 段哈希 + schema 漂移重验（推荐；`STRICT` 可回退）。
- (b) 保留逐行，但只在后台/抽样（CPU 仍高）。
- (c) 保留逐行（1M 不可行）。
- 需：GN-004 + 人类（留痕脊梁防线形态）。

**F3 GN-004**
- (a) 保持 None + `reason_code`（推荐现在）。
- (b) 影子接线（默认关）。
- (c) 真接线 + 重定义源 B（大变更）。
- 事实：接线**不消除** 12 条（交集 0）。

**F4 12 条未决**
- (a) gauge + 12 个 open span（推荐）。
- (b) 逐条人类/GN-004 裁决补证据。
- (c) 显式抑制为「已知形态」（风险最高）。

**F5 `/api/governance/reconcile`**
- (a) 快照 + `X-B7-Lag`（推荐；无生产消费者【实证：仓内】）。
- (b) 保留同步全量（可被慢请求打爆）。
- (c) 同步但加超时（仍占桥）。

**F6 进程隔离**
- (a) 独立 worker 进程（推荐；+1 进程 ~80 MB）。
- (b) 线程池（已实证失败）。
- 需：资源预算确认（§4.15/§4.16）。

**F7 manifest 信任边界**
- (a) 同盘侧车（推荐现在）。
- (b) 周期外锚 `head_hash`（若要求「不可否认」）。
- 需：治理流程设计。

**F8 历史处理**
- (a) 不回写 + 只读 span + 审计工具（推荐）。
- (b) 追加 12 条「折叠声明」（重新解释历史，需批准）。

**F9 读模型接口**
- (a) s0601 MINOR：U1 `.pyi` 增 `replay_fold(ref)` / `watermark()`（推荐长期）。
- (b) 索引化 `replay()` + 全局水位（无契约变更；1M 高事件率时退化）。
- (c) B7 自读 `_DATA_FILE`（有先例，泄漏存储细节）。

**F10 档位**：见 §13。

---

## 13. 三个实现档位与建议

### 档位 A：最小可上线（3–5 人日）
- 索引化 `replay`（单遍 + 去 schema + 尾增量）、合并调度（容量 1）、basis 去重 + span、日志轮转、healthz b7、guard 阈值。
- 10k：μ 3–5 ms；100k：μ 3–6 ms；**1M 不可**（若仍 O(M) 全扫）。
- 风险低、可快速解 R9 人类活测阻断；但账本历史 6,486 行仍在（仅停止增长）。

### 档位 B：完整奠基版（12–18 人日）
- A + manifest 分段/哈希 + fold/SQLite + worker 进程 + outbox + 故障注入 + 1M 验收。
- 1M：μ 5–15 ms；完整性 fail-closed；多实例分片。
- 风险中；需 GN-004/人类批准 F1/F2。

### 档位 C：分阶段（10–14 人日，**推荐**）
- P1 止血 + 去重（3–5）→ P2 完整性 + 增量（3–4）→ P3 进程隔离（2–3）→ P4 扩展（2）。
- 每阶段独立可上线/回滚；账本永不回写；先让「证据模型」正确，再让「成本」下降，最后让「隔离」到位。
- 理由：奠基期最贵的错误是**安静被误读为一致**；先去重 + gauge + span 把语义钉住，再压成本不会掩盖问题。

**建议**：C。若 R9 人类活测本周必须恢复，先做 P1（3–5 人日），并明确「1M 未覆盖、完整性未 fail-closed」为已知边界。

---

## 14. 附录

### 14.1 三叶 task_id（逐字）

| 叶 | task_id |
|---|---|
| D1 增量读模型 | `ses_e7d5b7558ffe4fTG8zv7cVLh6t` |
| D2 事件流水线/背压 | `ses_e7d5b3e35ffeEZVddHtQnKhLEd` |
| D3 分段/快照/完整性 | `ses_e7d5b0e40ffeWB5gFolMMhF2uk` |

### 14.2 融合过程（我是怎么合的）

1. 先读根因正本 + 呈报 + 源码，独立复算关键数字（行数/耗时/锚点/注记/交集/CRLF/时间戳逆序）。
2. 三叶隔离产出后，逐条核验其**实证主张**：66 零事件锚点、12×~540、6,486、58 条审查结论/21 ref/交集 0、7 CRLF、1 逆序、`/api/governance/reconcile` 无生产消费者——全部复核通过。
3. 找出三处表面冲突：
   - D1「按 ref 增量」 vs D2「不要按 ref 增量」→ 统一为「数据获取按 ref；求值每趟全量 A；`policy_version` 守前提」。
   - D1 fold vs D3 fold 重复 → 统一为「唯一 fold 在 L2；D3 只给字节水位与哈希」。
   - D3 fail-closed vs D1 可重建 → 区分「manifest 权威」与「DB 可弃」。
4. 用第一性原理（局部性/最小充分统计量/下界/幂等证据/GIL/完整性分解/有界增长）把融合压成 7 条定理 + 10 条不变量。
5. 按不变量反推每层职责与故障矩阵，确保任一层失效都不会输出**错误的「一致」**。

### 14.3 实证 / 推断 / 不可判定（诚实边界）

**实证**：§1.2 全部数字；§1.1 全部行号；12 条注记构成；58 条审查结论交集 0；`/api/governance/reconcile` 仓内无生产消费者；锚点字段；日志无轮转；guard 判据。

**推断**：`c_eval`/`c_sha`/SQLite 延迟/1M 冷建 RSS；「4 个已闭合锚点重写会 escalate」（未执行重写）；19:35 CLOSE_WAIT 与对账的因果（正本置信度中）；100k/1M 为线性外推。

**当前不可判定**：
- 12 条锚点的「未闭合/已闭合」是否**事实正确**（账本无证据；需人类）。
- 是否存在仓库外的 `/api/governance/reconcile` 消费者（仓内已查无）。
- 生产部署是否存在**多进程写同一账本**（代码无跨进程锁；SI 通常分账本，但未证）。
- 「不可否认审计」是否治理硬要求（决定 F7）。
- 74 条空洞一致是否可接受为现语义（决定 F3）。

### 14.4 复算命令（只读）

```powershell
# 账本行数 / CRLF / 时间戳逆序 / 注记规模 / 交集
python - <<'PY'
import io,json,os,collections,datetime
p=r'modules\模块1_治理事件日志\data\events.jsonl'
raw=open(p,'rb').read(); print('bytes',len(raw),'crlf',raw.count(b'\r\n'),'lines',raw.count(b'\n'))
evs=[json.loads(l) for l in raw.split(b'\n') if l.strip()]
prev=None; bad=0
for e in evs:
    d=datetime.datetime.fromisoformat(e['timestamp'])
    if prev and d<prev: bad+=1
    prev=d
print('ts_backwards',bad)
refs=collections.Counter(e['checkpoint_ref'] for e in evs)
notes=collections.Counter(e['checkpoint_ref'] for e in evs if '锚点变更检测' in (e.get('rationale') or ''))
print('notes',sum(notes.values()),notes.most_common(3))
anchors={json.load(open(os.path.join('.anchors',n),encoding='utf-8'))['id'] for n in os.listdir('.anchors') if n.endswith('.json')}
rev={e['checkpoint_ref'] for e in evs if e['event_type']=='审查_结论'}
print('anchors',len(anchors),'review_refs',len(rev),'intersect',len(anchors&rev))
PY
```

### 14.5 不做的事

未实现、未启停、未跑 live、未改产品/锚点/契约/rules、未宣称闭合。所有结论可由上述命令与根因正本复算。
