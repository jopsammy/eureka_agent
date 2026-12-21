# D2 设计草稿：事件驱动流水线 / 背压与隔离

> **⚠️ 历史证据说明（2026-10-28 人类裁决后追加）**：本文为 **B7 裁决前的叶设计草稿**。文中的「人日 / 工作日 / 天 / 周」等数字仅为当时的历史估算，**已按人类 2026-10-28 裁决撤回，不得作为工程量基准或排期引用**；现行口径以 f37 四锚与 `.trae/documents/20261028_模块0_B7裁决与f37基线.md` 为准。正文不改写，保留证据可追溯。

> **叶身份**：B7-ARCH / D2 设计叶（事件驱动流水线 / 背压与隔离派）。
> **范围**：只做分析与设计。**未实现代码、未启停任何进程、未跑 live、未修改产品代码 / `.anchors` / `public` / `.trae/rules` / `current-note.md`、未删/截任何日志**。唯一写操作 = 本文件。
> **不宣称闭合**：本文是设计输入，不是闭合声明。闭合属主线程 + GN-004 + 人类。
> **现状正本**：`test_reports/f27/r9/audit/BRIDGE_SPIN_AUDIT.md`（下称「审计正本」）；根因链本文不复述，只在需要时定点引用。
> **同批邻叶**：`design_drafts/D3_snapshot_merkle_integrity.md`（快照/段/水位/fold 派）。D3 §10.3 已把「触发合并 / 背压 / 队列上限」与「注记去重（+12/轮）」**显式划归 D2**；本文按该分工执行，不重写 D3 的段/水位/fold。
> **分级口径**：`【实证】` = 本次或审计正本已实测 / 源码可定位；`【推断】` = 由实证外推、未直测；`【不可判定】` = 缺证据，附所需证据清单。

---

## 0. 一句话方案与结论速览

**方案一句话**：把 B7 从「核事件 → 桥请求线程 → 进程内后台线程」这条路径上**彻底摘除**，改为「核事件 → 桥侧 O(1) 脏标记信箱 → 独立低优先级 worker 进程（有界、每 ref latest-wins 合并、token bucket 限速、预算硬中止、全程可观测）→ 结论写回 worker 状态文件 → 桥只读转发 / 单写者提交 U1」，使**桥永不被对账饿死**，而 B7 的正确性义务从「每个 step 跑一趟」改为「**最终收敛 + 可观测滞后 + 可审计结论**」。

### 0.1 五条硬结论

| # | 结论 | 依据 |
|---|---|---|
| C1 | **当前状态已经是「线程隔离」，而且它失败了**——20:13–20:24 有 0 客户端、CPU 99%、healthz 67–104ms，说明 `ThreadPoolExecutor` 并没有保护桥。因此「再加一层线程/队列」不是修复。 | 【实证】审计正本 §1、§3.1；`u0_governance_consumer.py:278-280` 已是单 worker 线程 |
| C2 | **单纯做隔离（把火搬到隔壁）不解决任何资源问题**：μ 不变、CPU 占用不变、滞后仍是 μ（当前 804s）。它只把「桥死」换成「机器烧一个核 + 结论 13 分钟陈旧」。 | 【实证】§8.2 表第 2 行；μ = 86 × 10,107 × 0.925ms = 804s |
| C3 | **真正让队列消失的是语义，不是容量**：B7 是「对当前快照求值」，每趟工作量与排队事件数无关 ⇒ 有界信箱（容量 1）+ latest-wins 后，**积压永远是 0**，滞后上界 = 2μ+W。现状则是积压 **≈973 趟/天**、无人操作也永不排空（排空需 ≈9 天）。 | 【实证】§1.3 T3 + §8.2；λ=1/80s、μ=804s ⇒ ρ=10.05 |
| C4 | **注记去重不是「降噪」，是稳定性条件**：若只做性能不做去重，`+12/趟` 会从当前 1,464 行/天升到 **207,360 行/天**（12 × 86400/5s）——性能修复会**加速**正反馈。 | 【实证】`u2_upgrade_reconcile.py:353-389` 无去重 + §8.5 |
| C5 | **D2 必须显式依赖 D1/D3 的读路径**，否则 1M 行时 worker 自己会饱和（μ=9.15s > 1s 步间隔）。D2 的交付判据里必须钉住「μ 与 M 的缩放关系」，而不是只钉「进程分开了」。 | 【推断/可算】§8.3；D3 §8.2 同结论 |

### 0.2 与其他叶的分工（不越界）

| 关注点 | 归属 | 本文态度 |
|---|---|---|
| 逐 ref 全量扫描 → 单趟分桶 | **D1（读路径）** | 只提**接口要求**：一次 `reconcile_once` 内账本只顺序读一遍 |
| 段 / 水位 / fold / 完整性 | **D3** | 只**消费**其 `fold` 摘要与字节水位；不实现、不改其语义 |
| **触发合并 / 背压 / 队列上限 / 进程隔离 / 可观测 / 准入** | **D2（本文）** | 全部交付 |
| **注记去重（写入侧判据）** | **D2（本文）** | 交付**机制 + 默认策略**；策略本身是治理语义，须 GN-004 + 人类批准（§7.4、§10.4） |
| GN-004 结论恒 None | 语义面（非本文） | 只保证「不擅自接线、不擅自抑制」，把它变成 **gauge** 而非事件流（§7.4） |

---

## 1. 不变量与「可合并性」证明

### 1.1 现状不是「快照函数」——这是必须先修的前提

`reconcile_anchors(anchor_states)` 读起来像纯函数：源 A（锚点）vs 源 B（投影）vs 源 C（治理记录）。但它**带副作用**：

```
每趟：refs 中 12 个 ref 恒不一致（GN-004 结论恒 None）
      → _log_human_intervention() 每次 new uuid4() append（:353-389）
      → 账本 M + 12
      → 下一趟 replay 更慢
```

【实证】`u2_upgrade_reconcile.py:289-306`（`_extract_gn004_conclusion` 恒 `None`）、`:309-321`（投影恒「当前不可判定」）、`:353-389`（无去重 append）；账本 6,486 条 B7 注记 / 12 个 ref（≈540/ref），占 64%。

**因此现状的可合并性是「假的」**：跳过一趟不只少一次观测，还少写 12 行账本 ⇒ 合并会改变账本内容。要让它成为可合并的快照函数，**必须先让注记变成 (ref, 状态版本) 的函数**，而不是「趟数」的函数。

### 1.2 不变量（I1–I10）

| # | 不变量 | 谁保证 | 失败后果 |
|---|---|---|---|
| **I1** | 桥的请求/事件热路径**永不做** O(M) 或 O(N×M) 工作；每 step ≤ O(1) | 本文（脏标记写入） | 复现审计正本事故 |
| **I2** | 待处理集合**有界**：容量恒为 1（合并槽），不存在可增长队列 | 本文（§4.2） | 内存/延迟无界 |
| **I3** | 任一时刻**最多一个** B7 求值在跑（同 shard） | worker 单线程 + 锁 | 争抢账本/U1，重复注记 |
| **I4** | **最终收敛**：任意脏状态在 ≤ `SAFETY_TICK`（默认 5min）内被至少一次完整求值覆盖 | worker 安全拍 + 启动 bootstrap | 静默不收敛（假绿） |
| **I5** | **幂等**：同一 (锚点内容, 账本前缀) 重复求值 → **0 条新注记** | §1.3 T2 + annotKey | 正反馈复发 |
| **I6** | **单写者**：U1 账本在任一时刻只有一个写者进程（桥） | §5.1 | 交叉写坏（账本无跨进程锁，`u1:147-148`） |
| **I7** | **可观测三值**：worker 未跑 / 未收敛 / 正常，必须可区分，且**不得**用「空结果」冒充「无问题」 | §3.3 status.json + healthz | 假绿 |
| **I8** | **不丢证据**：曾经落盘的判定结论在账本或 `trips.jsonl` 中可独立复核 | §7.3 | 审计不可回溯 |
| **I9** | **不阻断**：B7 失败/不存在**不得**影响桥的服务能力（healthz 200、SSE 转发、checkpoint） | §2.3 边界 | 诊断拖垮主业务 |
| **I10** | **资源门**：worker 单进程 CPU ≤ 1 核、RSS ≤ 300MB、系统 avail < 6GB 时自降频 | §4.4 | 违反 AGENTS §4.16 |

### 1.3 可合并性证明

设：
- `A(t)` = t 时刻 `.anchors/*.json` 的 `{ref → (status, content_fingerprint)}` 快照；
- `L(t)` = 账本前缀（append-only，字节水位 w(t)）；
- `N(L)` = `B7 注记索引`：从 `L` 中可解析出的 `{ref → 最后一条 B7 注记的 annotKey}`（解析法见 §3.5，key 内嵌于 `rationale` 文本）。

定义求值函数
```
F(A, L) → (results, Δannotations)
results[ref]   = (anchor_status, projected_status, consistent, supports, human_intervention)
Δannotations   = { ref | human_intervention(ref) ∧ N(L)[ref] ≠ annotKey(ref, A[ref]) }
```

**T1（快照函数）**：`Δannotations` 只依赖 `(A, L)`，不依赖「跑过几趟」。
证明：`N(L)` 是 `L` 的函数；`annotKey` 是 `A[ref]` 的函数（§3.5）；`human_intervention` 是 `(anchor_status, supports)` 的函数，而 `supports` 由 `L` 中该 ref 的存在性谓词决定（`u2:324-350`，只依赖「是否存在」）。∎

**T2（幂等）**：设 `L' = L + Δannotations(A,L)`，且 `A` 不变，则 `F(A,L')` 的 `Δannotations = ∅`。
证明：新增注记的 `rationale` 携带 `annotKey(ref, A[ref])`，故 `N(L')[ref] == annotKey(ref, A[ref])`；`human_intervention` 不因 `source=系统自动` 的注记而改变（`:334-336` 自掩蔽修复已排除）。∎

**T3（丢中间趟等价）**：对任意票据序列 `t1 < t2 < … < tn`，只执行 `tn` 得到的 `results` 等于 `F(A(tn), L(tn)).results`，与执行全部 `tn` 的**最终** `results` 相同。
证明：`results` 无跨趟状态（T1），每趟都从当前快照重算。∎

**T4（不可丢集合）**：以下情形**不得**合并/丢弃，必须排队或立即重跑：
1. **未完成**：上一趟启动后未成功结束（异常/预算中止/被杀）⇒ 脏位保持，且**不得**被「后来的票据」清掉（用 generation 比较，见 §4.2）；
2. **求值期间又变**：trip 开始后锚点 mtime 变化或账本 size 增长 ⇒ 追加一次 re-run（§4.9 后置校验）；
3. **停机**：优雅停机窗口内至少尝试一趟完整求值；超时则记 `incomplete` 并持久化脏位；
4. **首启**：worker 冷启动必须先做一次 bootstrap 求值（否则「上次崩溃漏的那趟」无人补）。

> T3 的代价只有一个：**「曾经在 t1 短暂不一致」这一观测不再进入账本**。这不是治理事实的丢失——见 §7.2 的登记与 §7.3 的替代证据（trip journal + transition witness）。

### 1.4 「可合并」与「绝不可合并」的语义分界

| 类别 | 例子 | 可合并？ | 理由 |
|---|---|---|---|
| 诊断采样 | 「此刻 ref X 不一致」 | ✅ | 下一趟仍会看到同样的状态（若持续） |
| 状态跃迁 | 「ref X 由 未闭合 → 已闭合 且无支撑」 | ✅（但必须记 transition） | 用**前后趟差分**保留跃迁证据（§4.8） |
| 治理事实 | GN-004 结论、人类裁决 | ❌ | 不属 B7 产出，B7 只读 |
| 闸门决策 | 写前判定 `produce_write_before_decision` | ❌ | 与 B7 不同通道，本文不碰 |
| 注记写入 | 「X 处于状态 S 且无支撑」 | ✅ 按 (ref, 状态内容) 去重 | 这是 T2 的前提；policy 见 §10.4 |

---

## 2. 拓扑

### 2.1 现状（问题形态）

```
kernel 4096 ──SSE──▶ bridge 8770 (asyncio + ThreadingHTTPServer)
                        │
                        ├─ _dispatch_governance_event → queue(4096) → eureka-gov-consumer 线程
                        │                                     └─ feed_kernel_event()
                        │                                          └─ step.ended → _settle_pending_anchors()
                        │                                                       → _RECONCILE_EXECUTOR.submit(reconcile_all)  ← 无界队列
                        │
                        └─ b7-reconcile 线程（同进程）: 86 × 全量 replay(10,107 行 × jsonschema) ≈ 804s/趟
                                                             └─ 12 条注记 append U1
```
【实证】`u0_http_bridge.py:117`、`:292-325`；`u0_governance_consumer.py:2572-2574`、`:278-280`、`:2778-2789`。

### 2.2 目标（本文拓扑）

```
kernel 4096 ──SSE──▶ bridge 8770 ──── 热路径只做两件事：
                        │              ① 事件转发（原样）
                        │              ② step.ended / anchor-write / ledger-append → 脏标记（O(1)）
                        │
                        ├── tick 信箱（单文件，原子写，≤5 次/s 节流）  b7/tick.json {gen, at, reasons}
                        ├── 结果读取（只读 ≤30KB）                     b7/result.json
                        ├── 单写者提交器（轻线程，≤12 行/趟）          b7/outbox.jsonl → u1.append()
                        └── healthz 增补 b7 块（add-only）              {state, lagMs, workerPid, ...}

 独立进程 b7-worker（每 shard 一个）
    ├─ 只读：.anchors/*.json（T0 快照）
    ├─ 只读：events.jsonl（顺序流 / 或 D3 水位 + fold）
    ├─ 求值：reconcile_once(refs) —— 有预算、可中止、可轮转
    ├─ 写：b7/status.json（原子替换）、b7/trips.jsonl（追加）、b7/outbox.jsonl（追加）
    └─ 不写：U1、.anchors、public、任何桥内状态
```

### 2.3 边界与所有权（谁拥有什么）

| 资源 | 唯一所有者 | 其他方 | 依据 |
|---|---|---|---|
| `events.jsonl`（U1） | **桥进程**（现有唯一写者） | worker 只读；**不 append** | I6；`u1:137-157`（`open("a")`，无跨进程锁） |
| `.anchors/*.json` | Homura / `_write_checkpoint_anchor` | worker 只读（T0 快照） | `u0_governance_consumer.py:417-485` |
| `b7/*`（tick/status/trips/outbox） | **worker 独占写**；tick 由桥写、worker 读 | 桥只读 status/result | 本设计 |
| `/api/governance/*` 响应形状 | 桥 | 不变 | 「桥 API 不得变」 |
| 核（4096） | 核 | **D2 零接触** | AGENTS §4.4；不订阅额外流、不加端点 |

> **关键取舍：worker 不直接写 U1。** 原因：(a) U1 append 无跨进程锁（`u1:147-148`），双写会交叉；(b) 注记量极小（≤12 行/趟 × 极低趟频），让桥做提交的成本可忽略（每行 `_validate_event` ≈ 亚毫秒）；(c) 保持「留痕脊梁只有一个写者」这一现有事实，不引入新的失败面。代价 = 桥宕机期间注记延迟（outbox 堆积，可观测，不丢）。

### 2.4 为什么线程隔离不够（本条必须有实证）

1. **现状就是线程隔离，且已失败**：`_RECONCILE_EXECUTOR = ThreadPoolExecutor(max_workers=1)`（`:278-280`）。审计正本实测：0 客户端时 CPU 96.8–100%，healthz 67–104ms，线程数 7。【实证】
2. **GIL 是真实瓶颈**：`jsonschema` 纯 Python（`u1:183`），`json.loads` 也是。Python 的 GIL 切换（默认 5ms）只能让事件循环「偶尔插队」，不能给桥保留算力。healthz 67–104ms 与 5ms 切换周期 × 排队数量级一致。【实证/推断】
3. **线程无法被赋优先级/亲和性**：Windows 上没有可用的「线程级 nice」；`SetThreadPriority` 在 Python 标准库不可达，效果也不可靠。进程可以 `BELOW_NORMAL_PRIORITY_CLASS` + `cpu_affinity`。【实证：API 事实】
4. **故障域不隔离**：线程里 OOM/未捕获 C 扩展崩溃 = 桥死；进程崩溃 = 重启 worker。【推断，机制确定】
5. **不可被预算硬中止**：thread 无法安全 kill；进程可以（stop 标志 + 超时后 terminate）。【实证：Python 语义】
6. **观测面不可分**：线程 CPU 归属要采样推断；进程可直接 `psutil.Process(pid).cpu_times()`。【推断】

### 2.5 进程 vs 线程的边界（什么时候线程就够）

| 诉求 | 线程够 | 必须进程 |
|---|---|---|
| 不阻塞事件循环（短任务 <50ms） | ✅ | — |
| 共享内存状态、零拷贝 | ✅ | — |
| **CPU 预算可控（GIL 争抢）** | ❌ | ✅ |
| 优先级 / 亲和性 | ❌ | ✅ |
| 崩溃隔离 / 可强杀 | ❌ | ✅ |
| 独立 RSS 计量与上限 | ❌ | ✅ |
| 跨实例按 shard 独立伸缩 | ❌ | ✅ |

**结论**：B7 同时命中后 5 行 ⇒ 进程。**但**：进程不是万能药——它**只买隔离与可控**，不买吞吐（C2）。

### 2.6 为什么不是「再写一个桥」

方案诱惑：worker 也起 HTTP 服务、桥经 HTTP 调它。**否决**：
- 新增一条 HTTP 生命周期（端口、健康、鉴权、sidecar），与「共享面每实例只一个桥」的多开纪律（AGENTS §4.15）冲突；
- 桥→worker 的调用会引入**同步等待/超时语义**，又把 B7 拉回请求路径（I1 反面）；
- 文件信箱（tick/status/result/outbox）已足够：单向、幂等、崩溃安全、零端口、零契约。且与既有 `bridge_instance.json` sidecar 惯例同构（`start_dev.py:171-204`）。

---

## 3. 数据模型

所有 `b7/*` 落在实例运行目录：`<EUREKA_BRIDGE_LOG_DIR>/b7/`（缺省 = 桥日志目录，与 `bridge_instance.json` 同域，便于按实例隔离；SI / 多实例自然分片）。

### 3.1 tick 信箱 `tick.json`（桥 → worker，单文件覆盖，容量恒 1）

```json
{
  "schemaVersion": "1.0.0",
  "shard": "b7-3f9a1c2e",
  "gen": 10457,
  "at": "2026-10-28T20:31:05.123+08:00",
  "reasons": {"step_ended": 3, "anchor_write": 1, "ledger_append": 2, "manual": 0, "bootstrap": 0},
  "ledgerSizeAtTick": 5042539
}
```

- **写入语义**：桥侧内存累加 `gen` 与 `reasons`，由**一个轻线程每 200ms 至多落一次**（`tmp` + `os.replace` 原子替换）。⇒ 桥热路径成本 = 一次字典自增（纳秒级），落盘与 step 速率解耦。
- **为什么不是队列文件**：可增长文件 = 隐式无界队列（审计正本正是这个错误）。单文件覆盖 = 结构上有界（I2）。
- **丢 tick 的后果**：worker 用 `gen > lastSeenGen` 判脏；若 tick 丢失（极端），`SAFETY_TICK`（默认 300s）兜底 ⇒ 收敛上界 5min（I4）。

### 3.2 求值票据 / 脏集合（worker 内部，内存）

```
Ticket {
  gen: int                  # 触发代际（只增）
  firstSeenAt: float
  reasons: Counter[str]
  refsHint: set[str] | None # 可选：anchor_write 带来的具体 ref（优化，不参与正确性）
}
DirtyState {
  pending: Ticket | None    # 容量 1（合并槽）——I2 的结构性保证
  running: Ticket | None
  runningStartedAt: float
  coalesced: int            # 被合并掉的票据数（观测）
  lastSuccessGen: int
  dirtySinceAt: float | None
}
```

**关键**：`refsHint` 只是提示，求值范围恒为**全量锚点集合**（今天 86 个，O(N) 读文件 ≈ 4ms）。不做「只对账脏 ref」——因为源 C 的支撑谓词可能因**任意**新事件而改变，跨 ref 关联（例如策略事件）不可局部化。这一点必须写明，避免后人误以为可以按 ref 做增量。

### 3.3 `status.json`（worker → 世界，原子替换，≤2KB）

```json
{
  "schemaVersion": "1.0.0",
  "shard": "b7-3f9a1c2e",
  "workerPid": 41288,
  "startedAtMs": 1793100000000,
  "heartbeatAtMs": 1793100068000,
  "state": "ok|busy|degraded|failed|stopped",
  "lastTickGen": 10457,
  "lastSuccessGen": 10450,
  "lastSuccessAtMs": 1793100060000,
  "lagMs": 8000,
  "dirtySinceMs": 1793100064000,
  "lastTripMs": 96,
  "lastTripId": "t-10450",
  "trips": 3150,
  "coalesced": 98213,
  "budgetAborts": 0,
  "annotationMode": "per_state_version",
  "annotationsEmitted": 14,
  "anchors": {"count": 86, "readErrors": 0, "digest": "sha256:..."},
  "ledger": {"size": 5042539, "lines": 10107, "cursor": 5042539},
  "persistentInconsistencies": ["F24:CG:C1:B03-D08-3835538", "..."],
  "lastError": null,
  "resource": {"cpuPct": 3.1, "rssMb": 78, "systemAvailMb": 15230}
}
```

- `state` 三值语义：`ok`=最近一趟成功且无脏；`busy`=正在跑；`degraded`=有脏但滞后超阈值 / 资源降频 / 锚点读错；`failed`=连续失败；`stopped`=优雅停机。
- **`lagMs` 是核心 SLO 指标**：`now - lastSuccessAtMs`，但当 `lastSuccessGen == lastTickGen` 且无脏时应报 `0`（不制造假滞后）。

### 3.4 `trips.jsonl`（观测日志，追加，自轮转）

每趟一行（**每趟一行，不按 ref 展开**，控体积）：

```json
{"tripId":"t-10450","startedAt":...,"endedAt":...,"durationMs":96,"gen":10450,
 "refsEvaluated":86,"inconsistent":12,"humanIntervention":0,"annotationsWritten":0,
 "aborted":false,"cause":null,"ledgerBytes":5042539,"anchorsDigest":"sha256:...",
 "transitions":["S2:probe:未闭合→已闭合(no-support)"],
 "inconsistentRefs":["S2:probe","F24:CG:C1:B03-D08-3835538", "..."]}
```

- 体积：~500B/趟 × 122 趟/天 ≈ 61KB/天 ≈ 22MB/年；超 32MB 轮转为 `trips.<yyyymmdd>.jsonl`（**归档不删**）。
- **这就是「曾经观测过」的第二证据源**（§7.3）：账本记「事实/跃迁」，journal 记「采样」。

### 3.5 `outbox.jsonl` + annotKey（worker → 桥，待提交注记）

```json
{"key":"b7a1:3f9a1c2e7b40","ref":"S2:probe","anchorStatus":"未闭合","projectedStatus":"当前不可判定",
 "rationale":"锚点变更检测：...（B7 三方对账） [b7a1:3f9a1c2e7b40]",
 "at":"2026-10-28T20:31:05.123+08:00","tripId":"t-10450"}
```

**annotKey 定义**（本设计的核心去重键）：

```
annotKey = "b7a1:" + sha256(
    ref ‖ "\x00" ‖ anchor_status ‖ "\x00" ‖ anchor_content_fingerprint
)[:12]
```

- `anchor_content_fingerprint`：优先取锚点 `handover_sections.content_fingerprint`（实测存在，如 `69fcde9f…`）；缺失时退回 `sha256(status + handover_sections 的规范化 JSON)`。**刻意不使用文件名/mtime/updated_at**——否则「Homura 原样重写同一状态」会制造新注记，去重失效。
- **key 内嵌于 `rationale` 文本**（自由文本字段，不违反 `additionalProperties:false` 的 8 字段契约）⇒ 崩溃后**可从账本自身重建 `N(L)`**，不依赖任何本地状态文件（I5 的崩溃安全版本）。
- 语义：key 表达「**ref 在状态内容 S 下存在无支撑不一致**」这一治理事实——**首次观测即记录，重复观测不重复记**（策略取舍见 §10.4）。
- outbox 上限 4,096 行 / 2MB；溢出 = `annotationsDropped++` + `state=degraded`（**不静默**），且因为 key 幂等，下一趟会对未提交的 ref 重新产出——不会因溢出永久丢事实。

### 3.6 result 读面 `result.json`（原子替换，≤64KB）

`{tripId, at, lagMs, results: {ref: {anchor_status, projected_status, consistent, has_governance_record, human_intervention}}}`，直接支撑 `/api/governance/reconcile` 的只读返回（§4.10）。

### 3.7 shard 键（多实例 / 多桥 / 多项目如何分片）

```
shard = "b7-" + sha1(realpath(ledger_path).lower() ‖ "\x00" ‖ realpath(anchors_dir).lower())[:8]
```

- **分片键 = (账本, 锚点目录) 对**，不是端口、不是项目名。理由：可合并性的边界由「同一份账本 + 同一批锚点」定义。
- `lock` 文件（`b7/<shard>/lock`，内含 pid + 进程启动时间）保证**一个 shard 一个 worker**（I3）；第二实例启动即读锁：若 pid 存活且启动时间一致 → **退出**（`state=standby` 一行日志），不做「双活」。
- 多桥共用一个 ledger（配置违规，但工程上可能）：仍只有一个 worker；`owner.json` 记录当前「提交桥」（由桥启动时原子写入 pid+port）。非 owner 桥只读 result/status，**不提交**。
- 多项目：anchors_dir 不同 ⇒ 不同 shard ⇒ 各自 worker。资源预算按 §4.4 的 CPU/RSS 上限逐实例执行；N=4 实例时 4 个 worker 各 ≤ 1 核低优先级（总量受 §4.15 的 N=3~4 口径约束）。

---

## 4. 算法

### 4.1 主循环（设计伪码，非实现）

```
loop:
  wait_for(tick.gen > lastSeenGen, timeout=IDLE_POLL_MS)      # 1s 轮询 stat；无脏则继续睡
  if ticket = merge(pending, tick):                            # 容量 1
      if token_bucket.take(1) and not resource_gate_blocked():
          run_trip(ticket)                                     # 单线程，预算内
      else:
          # 限速/资源门：保留脏位，等下一轮（不丢）
          state = degraded(reason="rate-limited"|"resource-gate")
  if now - lastSuccessAt > SAFETY_TICK_MS: run_trip(synthetic_safety_ticket)
```

`run_trip(ticket)` 的固定骨架（顺序不可交换）：

```
t0 = now; anchorsA = read_anchor_states()          # 含 readErrors 计数
ledgerW0 = ledger_watermark()                      # size + (可选) D3 水位
results = reconcile_once(anchorsA, budget=TRIP_BUDGET_MS, cursor=lastCursorRef)
     # reconcile_once 只读一遍账本（D1/D3 提供），逐 ref 求两谓词
     # 超预算 → partial results + aborted=True（不写注记，见 T4-1）
     # 轮转：起点 = cursor 的下一 ref（公平，§4.7）
Δ = compute_annotations(results, N(L))             # §1.3 F
append_outbox(Δ)                                   # 幂等键
post_check:                                        # T4-2
  if any_anchor_mtime > t0 or ledger_size > ledgerW0: mark_dirty(gen+1)
write result.json + status.json + trips.jsonl line
```

### 4.2 合并（coalescing）与 latest-wins

- **合并槽容量恒 1**。新票据到来时若 `pending` 非空 → 合并：`gen = max`、`reasons` 累加、`refsHint` 并集、`coalesced++`。**没有队列**（I2）。
- **latest-wins 而非 drop-oldest**：没有「旧票据」实体可丢——票据只是「脏」的表示；求值永远针对**当前快照**，所以「旧票据」在语义上等价于「当前票据」。这不是近似，是 T3。
- **drop 的语义**：被「丢掉」的只是「中间那几次观测的机会」，不是「一次待写的事实」；事实只在状态持续时才存在（§7.2 登记）。
- **反例（禁止）**：把 `refsHint` 当作求值范围去做「局部增量」。源 C 的支撑谓词可能被任意事件改变，且 `.anchors` 是全量读；局部化会静默改变结论。

### 4.3 触发语义收敛（比「每个 step」更准）

现状触发 = `session.next.step.ended`（`:2572-2574`）。B7 的真实输入只有两样：**锚点内容**与**账本前缀**。因此：

| 事件 | 是否置脏 | 说明 |
|---|---|---|
| `step.ended` | ✅（保留） | 经过 `_settle_pending_anchors()` 可能写锚点，是当前唯一已知锚点写入口 |
| 锚点文件写（`_write_checkpoint_anchor` 后） | ✅ | 更精确；可作为 step tick 的超集冗余 |
| U1 append 后（桥内任何 append 路径） | ✅ | 新事件可能改变 `supports` |
| 人类手改 `.anchors`（无事件） | ✅（靠 mtime 轮询） | worker 每次 trip 前 stat；`SAFETY_TICK` 兜底 |
| `manual`（`/api/governance/reconcile`） | ✅ | 只置脏，不内联跑（§4.10） |

> **设计意图**：即使 `step.ended` 被上游改频率，B7 的 λ 也不再被 step 速率绑架；真实 λ 由「锚点/账本变化」决定，通常远小于 step。

### 4.4 限速与预算（背压的执行形态）

| 参数 | 缺省 | 作用 |
|---|---|---|
| `EUREKA_B7_MIN_INTERVAL_MS` | 5000 | 两趟最小间隔（含 jitter ±10%，避免多实例同拍） |
| `EUREKA_B7_TOKENS_PER_MIN` / burst | 12 / 2 | token bucket（每趟 1 token） |
| `EUREKA_B7_TRIP_BUDGET_MS` | 10000 | **硬中止**（远低于 §4.16 的 5min；中止即 `aborted`，不写注记） |
| `EUREKA_B7_MAX_RSS_MB` | 300 | 超限 → 记 `failed`，退出由 guard 重启 |
| `EUREKA_B7_SAFETY_TICK_MS` | 300000 | 无事件时的收敛兜底（I4） |
| `EUREKA_B7_IDLE_POLL_MS` | 1000 | 空闲轮询（stat 一次）；不做忙等 |
| `EUREKA_B7_RESOURCE_GATE_MB` | 6144 | 系统 avail 低于此值 → 降频（不跑新趟） |

**背压方向**：
1. **桥 → worker**：tick 只写 gen（不会被 worker 反压）；worker 慢时 tick 自然合并。桥**永不等** worker。
2. **worker → 桥**：outbox 满时 worker `degraded`，但仍可继续求值（结果覆盖写 `result.json`）；桥若宕机，outbox 持续累积直到上限，然后**只丢「待提交」不丢「事实」**（下一趟重算会再产出同样 key）。
3. **系统 → worker**：`avail < 6144MB` → 暂停新趟；RSS > 300MB → 自杀重启（防呆滞，符合 §4.16）。

### 4.5 优先级与亲和性

- `psutil.Process(pid).nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)` → 桥/桌面优先，worker 让路。
- `EUREKA_B7_AFFINITY`（缺省空 = 不绑定）：若设置，`psutil.cpu_affinity([k])` 限单核，防多实例叠加打满全机。
- **不做** `IDLE_PRIORITY_CLASS`：Windows 上 idle 优先级在桌面交互场景会被长期饿死（B7 滞后不可控）；`BELOW_NORMAL` 是「让路但不饿死」的正确档位。【推断，需 A15 标定】

### 4.6 公平性与饥饿避免

- **ref 级无饥饿**：单趟内 O(N) 全量，天然公平。
- **但预算中止会把「后半段 ref」永远排在后面** ⇒ 用 **cursor 轮转**：`lastCursorRef` 记录上次中止点，下一趟从其后开始，绕回。保证任意 ref 在 ≤ `ceil(N / 每趟处理数)` 趟内被覆盖。
- **trip 级无饥饿**：token bucket + `SAFETY_TICK` 保证即使持续限速，也至少每 5min 一次完整求值（若无预算中止）。
- **多 shard 无饥饿**：不同进程、不同优先级实例；靠 offset 隔离（§4.15），不共享队列。

### 4.7 优雅停机

- 信号：`stop` 文件（跨平台可靠）+ `CTRL_BREAK_EVENT`；两者都置 `shutdown=true`。
- 行为：当前趟若剩余预算 ≤ `graceMs`（默认 5000）→ 跑完并写结果；否则**中止且不写注记**，持久化 `{gen, cursor}` 到 `status.json`，`state=stopped`，退出 0。
- 停机**不提交** outbox 的剩余（由桥在下次启动时 drain；或由 worker 下次启动重新产出）。**不得**在停机窗口内跑无预算的长趟。

### 4.8 崩溃补偿（漏跑如何补）

| 崩溃点 | 补偿 | 是否可能丢事实 |
|---|---|---|
| 求值中（未写 result） | 脏位保留在 `status.lastSuccessGen < lastTickGen`；重启 bootstrap trip | 否（重算） |
| 写完 outbox，未提交 | 重启后 `N(L)` 不含该 key ⇒ 重新产出**同一 key** ⇒ 提交器幂等去重 | 否 |
| 提交后，未写 result | 重启后 fold 看到该 key ⇒ 不重复产出；result 由新一趟覆盖 | 否 |
| 桥宕机（worker 活着） | tick 停更，但安全拍仍跑；outbox 累积 | 否 |
| tick 文件丢失/回退 | `gen` 单调比较失效 ⇒ 用 `SAFETY_TICK` + 锚点 mtime 差分兜底 | 最坏延迟 5min（I4） |
| 账本被截断/轮转 | `ledger.size < cursor` 或首行指纹变化 ⇒ **cursor 失效 → 全量重算**（慢但正确） | 否 |

### 4.9 后置校验（把「快照不一致」变成显式重跑）

一趟的输入不是一个瞬间的全局快照（锚点在 t0 读，账本在 t0..t1 读），因此**必须**在趟末校验：
- 任一锚点 `mtime > t0` ⇒ 置脏（`reason=anchor_changed`）；
- `ledger_size > ledgerW0` ⇒ 置脏（`reason=ledger_append`）；
- 校验本身是 O(N) stat + 一次 size，成本可忽略。

这保证了 T4-2：求值期间的变化不会被漏掉，只会被「下一趟」吸收。审计正本没有这一层（现状也没有），属于 D2 顺手补的**正确性收紧**，需登记为「相对现状的行为变化」（§7.2）。

### 4.10 桥侧准入与降级（`/api/governance/reconcile`）

| 情形 | 行为 |
|---|---|
| worker 正常 | 返回 `result.json` 的 `results`（**body 形状不变**），响应头增补 `X-B7-State/LaG/Trip-Id`（add-only） |
| worker `busy` | 同一返回（可能是上一趟结果）+ `X-B7-Stale: 1`；**不等待** |
| worker 不在 | 若 `result.json` 存在 → 返回最近结果 + `X-B7-State: worker-down`；否则 `{}` + `X-B7-State: unavailable`。**绝不**回落到进程内全量对账 |
| 显式要同步 | `?sync=1` 且 `EUREKA_B7_ALLOW_SYNC=1`：置脏 + 最多等 `SYNC_WAIT_MS`（5s），超时返回同上（绝不无限等） |
| 桥被压满 | 该端点与 `/healthz` 同级：`result.json` ≤64KB，单次读放大可忽略；不占 worker 槽 |

> 【实证】该端点**无生产消费者**（`grep` 全仓仅 `u0_http_bridge.py:1340/1807` 与 `test_u0_blackbox.py:47` 的路由表；无前端/主进程调用）。因此「改为快照语义」风险极低，但仍按「桥 API 不得变」只改**语义与时延**、不改 **body 结构**；`?sync=1` 仅测试/运维用，默认关闭。

### 4.11 对算法侧的最小要求（不写成 D1 的方案）

D2 只声明**接口级约束**，实现归 D1/D3：

| 编号 | 要求 | 为什么 D2 需要它 |
|---|---|---|
| R1 | 一次 `reconcile_once` 内账本只**顺序读一遍**（O(M)），不得 O(N×M) | 否则预算中止永远触发，cursor 轮转也救不回来 |
| R2 | 读路径**不逐行 jsonschema**（写侧已校验，`u1:141`） | 118× 成本差；否则 worker 只是「把火搬到隔壁」 |
| R3 | 支持「**只读增量**」：给定字节水位 w，只读 `[w, size)` 并折叠到已有 per-ref 摘要 | 1M 行时必须；否则 μ=9.15s 饱和 |
| R4 | 提供**折减摘要**（supports 三值布尔 / 最后审查结论 / 最后注记 key），不物化事件列表 | 保证 worker 内存 O(N) 而非 O(M) |
| R5 | 声明**一致性水位**：`(file_id, committed_bytes)`；截断/轮转可检测 | §4.8 崩溃补偿最后一行的正确性 |

> **D2 不拥有**：段格式、manifest、哈希、fold 的半格定义、`replay()` 等价实现。D2 只消费 R3/R4 的产物；若 D1/D3 未落地，D2 用「一次顺序读 + 内存 fold」的**临时适配器**（`c_json` 量级）作为 v0，并在 status 中标注 `deps: {index: false}`——这属于降级，不是终态。

---

## 5. 并发与失败恢复

### 5.1 单写者纪律（本设计最硬的一条）

- U1 的写者**永远只有桥进程**（现状事实，`u0_http_bridge.py:760/3313` 注入同一 ledger）。worker **不 append**。
- 因此不需要跨进程锁、不需要改 `u1`、不需要 s0601。worker 的写面**只有 `b7/` 自己的三个文件**。
- 桥侧提交器（轻线程）与既有 U1 写路径同进程；`_append` 是「每行 open/close」（`u1:147-148`），同进程多线程的**行级**竞争风险已经存在（D3 §5.1 指出无锁）；D2 **不扩大**这个风险面（注记 ≤12 行/趟），但**建议**顺带加进程内 `_THREAD_LOCK`（属 D3 范畴，本文只标注依赖）。

### 5.2 worker 崩溃

- 由 guard/launcher 监督（`u0_bridge_standalone.py` 的守护语义可复用；worker 作为第二个被守护对象）。重启策略：指数退避（1s→2s→…→60s 封顶），**不**重启桥。
- 重启后第一件事 = bootstrap trip（读 status 的 `lastSuccessGen`，必然 < `lastTickGen` 或安全拍到点）⇒ I4。
- 连续崩溃 ≥5 次 ⇒ `state=failed` 且**停止重启**（防崩溃风暴），guard 只告警不反复拉起（L2 信号）。

### 5.3 桥崩溃 / 重启

- worker 检测 `owner.json` 的 pid 不存活（每趟前检查）→ `annotationMode` 降级为「只产出不提交」，`state=degraded(no-owner)`；**求值继续**（诊断不依赖桥）。
- 新桥启动写 `owner.json` + `tick(gen+1, reason=bootstrap)`；worker 恢复提交，outbox 被 drain。
- 桥重启期间**不得**让 worker 去「找端口」或「等桥」——文件即契约。

### 5.4 双 worker

- `lock` 文件（pid + 进程创建时间，避免 pid 复用）互斥；第二者读锁 → 若 owner 存活 → 立即退出并记 `standby`（不参与）。
- 若 owner 崩溃但锁残留：用「进程创建时间 + pid 存活」双判；都失败则**夺取锁**（记 `lockTakeover` 事件到 trips.jsonl）。
- 不做 leader 选举、不做分布式协调（单机单 shard 已足够）。

### 5.5 账本并发 append

- 只有桥写（I6）。worker 只读。
- 读侧容忍「正在被追加的文件」：读到不完整末行是正常现象；**末尾半行必须跳过并计入 `tornTail`**，且**不得**让下一趟的 cursor 越过它（下次重读该行）。这是 worker 侧必须实现的细节（否则会永久漏读一行）。

### 5.6 幂等与重复执行

- 求值幂等：T2。
- 提交幂等：提交器维护「本进程已提交 key 的 LRU（4096）」；跨进程靠 `N(L)`（fold 解析 rationale）⇒ 重复提交被跳过。
- `outbox` 重放安全：同一 key 出现多次也只提交一次。

### 5.7 竞态清单

| 竞态 | 表现 | 处置 |
|---|---|---|
| 锚点在读全部文件的中途被替换（`open("w")` 非原子，`u0_gov:483`） | 读到半份 JSON | 解析失败 → 跳过 + `readErrors++` + `state=degraded`；**不**把该 ref 当「无锚点」（区分「不存在」与「读失败」） |
| 锚点被删 | ref 消失 | 从 result 移除；保留 `N(L)` 中的 key（避免重建后重复注记） |
| 账本在 trip 中被追加 | 少读尾部 | 后置校验置脏（§4.9） |
| 同 ref 同时被人类与 Homura 写 | 最后写者胜（现状语义） | 不在本文改；D3 的原子写是独立议题（D3 F10） |

### 5.8 账本损坏 / 截断 / 轮转

| 情形 | worker 行为 |
|---|---|
| 某行 JSON 损坏 | **整趟 `failed`**（不产出注记），`lastError` 记录行号与字节偏移；连续失败 ≥3 → `state=failed` 并停摆 + L2 告警。**禁止**静默跳过（I7：不得用空结果冒充） |
| 文件变短（截断/轮转） | cursor 失效 → 全量重算；记 `cursorReset` |
| 首行指纹变化（不同文件同名） | 同上 |
| 文件不存在 | 视为空账本（合法初始态），results 全部 `supports=false`；**不**报 failed |

---

## 6. 迁移

### 6.1 相位

| 相位 | 内容 | 风险 | 可回滚 |
|---|---|---|---|
| **M0** | `b7_scheduler` 纯函数核（ticket/merge/token bucket/cursor）+ 单测；**不动产品** | 无 | — |
| **M1（止血）** | 桥内把 `submit(reconcile_all)` 换成「有界合并调度器」：容量 1、min interval 5s、执行仍在进程内 | 低；仍是同进程 CPU 争抢，但**队列不再无界**、滞后有上界 | env 一键回旧 |
| **M2（影子）** | worker 进程上线：只求值 + 写 status/trips/result，**不产出注记**；桥继续用 M1 路径的结论（或直接采信 worker result 的只读面） | 中：需对齐两份结论 | 关 worker |
| **M3（切换）** | 桥停止进程内对账；`/api/governance/reconcile` 读 worker result；worker 产出 outbox，桥提交 | 中 | env 切回 M1 |
| **M4（去重上线）** | `annotationMode=per_state_version`（需人类批准，§10.4） | 中：账本语义变化 | 切回 `per_trip` |

> M1 单独就有独立价值：它把「无界队列 + 13 分钟一趟」变成「有界 + 滞后 ≤ 2μ+W」，且不引入新进程。若人类只批准最小改动，M1 是安全底座。

### 6.2 开关矩阵（全部 env，默认值在附录 A）

| 开关 | 值 | 说明 |
|---|---|---|
| `EUREKA_B7_ENGINE` | `inline` \| `worker` | 默认 `inline`（迁移期），M3 后默认 `worker` |
| `EUREKA_B7_ANNOTATION_MODE` | `per_trip` \| `per_state_version` \| `off` | 默认 `per_trip`（**保持现状语义**），M4 后默认 `per_state_version` |
| `EUREKA_B7_WORKER_ENABLED` | 0/1 | 独立于 ENGINE，便于只观测不接管 |
| `EUREKA_B7_ALLOW_SYNC` | 0/1 | 是否允许 `?sync=1` |
| `EUREKA_B7_TRIP_BUDGET_MS` | int | 硬中止 |
| `EUREKA_B7_AFFINITY` | `""` \| `k` | 单核绑定 |

### 6.3 与现有 in-process executor 并存

- `_RECONCILE_EXECUTOR` **保留**（不删）：`EUREKA_B7_ENGINE=inline` 时由它执行，但**提交入口改为调度器**（合并 + 限速），不再是裸 `submit`。
- 现有测试 `test_u0.py:1456-1474`（N-1：断言 `submit` 被调用一次且载荷为 `reconcile_all`）**必须更新**为断言「调度器入口被调用且 payload 为脏标记」；保留一个 `inline` 模式的等价断言，防回归。这是**测试契约变更**，需在变更档写明。
- 迁移期两路同时存在时，**只有一路产出注记**（`ENGINE` 决定），避免双写。

### 6.4 回滚

- 任一相位：`EUREKA_B7_ENGINE=inline` + 重启桥 = 回到 M1（有界版）或 M0（若同时置 `MIN_INTERVAL=0` 且关调度 → 旧行为，仅用于对照）。
- 回滚**不需要**动账本、`.anchors`、`public`；worker 的 `b7/` 目录可整目录归档（不删）。

### 6.5 迁移门禁

- M2 影子期必须跑 **A13 差分**：worker 结果 vs `reconcile_anchors` 在同一 (A, L) 上逐 ref 相等（含 `supports`、`projected_status`、`human_intervention`）。
- 影子期 **≥ 1 个真实回合 + ≥ 50 趟** 无差异才允许 M3；差异必须逐条归因（禁止「大概率是时序」）。

---

## 7. 语义等价论证

### 7.1 等价的范围

- **求值等价**（必须逐字一致）：`results[ref]` 的五个字段，与 `reconcile_anchors` 在**同一 (A, L)** 上的输出相等。这是 A13 的判据。
- **注记等价**：`per_trip` 模式下，注记条数与 uuid 生成时机与现状一致（唯一差别是**趟频**）；`per_state_version` 模式下，**不等价**（这是目的，见 §7.2 N1）。

### 7.2 不等价清单（登记，不粉饰）

| # | 不等价点 | 影响 | 处置 |
|---|---|---|---|
| **N1** | 注记从「每趟 12 条」变为「每个 (ref, 状态内容) 1 条」 | 账本体积、审计口径变化 | **默认关**（`per_trip`）；启用须人类批准 + GN-004；变更档记录 |
| **N2** | 短暂不一致（在下一趟前恢复）不再进账本 | 「曾经不一致过」只在 trips.jsonl（采样）可查 | 明文登记；transition witness 补强（§7.3） |
| **N3** | 趟频由「每个 step」变为「限速 + 合并」 | 结论滞后从「无界」变为「≤2μ+W」 | 这是修复目标；SLO 写入 status（`lagMs`） |
| **N4** | worker 直读 `events.jsonl`（若走 v0 适配器）绕过 `replay()` 的逐行校验 | 校验强度下降（只对命中行/全量 parse 不 validate） | 与 `u2_state_projection.py:468-500` 同构先例；A13 差分 + 全量 parse（坏行必炸）；D3 的写侧校验才是权威 |
| **N5** | `/api/governance/reconcile` 从「同步全量」变「最近快照」 | 调用方拿到的可能是旧结果 | body 形状不变；`X-B7-Lag` 显式暴露；无生产消费者【实证】 |
| **N6** | 趟末新增后置校验（§4.9） | 会多跑一趟（不改结论） | 纯收紧，登记 |

### 7.3 「曾提出过」的证据如何保留

三层，缺一不可：

1. **治理事实层（U1，单写者）**：`per_state_version` 下每个「状态内容无支撑」事实**首次**被记录（key 可复算）；`per_trip` 下保持现状。
2. **观测采样层（`trips.jsonl`）**：每趟一行，含 `inconsistentRefs` 全列表 ⇒ 「该趟确实看过、看到了什么」可逐趟复核；这替代了「每趟都写账本」的证据功能，且体积小 3 个数量级。
3. **跃迁层（`transitions`）**：相邻两趟之间，某 ref 的 `(anchor_status, human_intervention)` 发生变化的，记一条 `before→after + 触发原因`。⇒ 即使中间趟被合并，「变化发生过」不会消失。

> 诚实边界：**采样式证据永远不可能证明「两次采样之间没有发生过短暂异常」**。这是「快照语义」的固有代价，也是 C3 的必然对价；把它写进不变量（N2）而不是假装没有。

### 7.4 GN-004 恒 None 的处置边界

- **D2 不接线、不解析、不改变 `_extract_gn004_conclusion`**（`u2:289-306`）：一旦接线，86 个锚点的结论会整体翻转（D3 §7.4 同判断）。
- D2 只做一件事：把「12 个永久不一致」从**事件流**改成**gauge**——
  - `status.persistentInconsistencies` = 当前不一致 ref 列表（每趟覆盖写，不追加）；
  - 账本按 `per_state_version` 只记首次；
  - healthz 暴露 `b7.persistentInconsistencies: 12`。
- **为什么不「抑制」**：抑制是语义裁决（「这 12 条是已知形态，不算异常」），必须由人类/GN-004 决定；D2 只保证**不因重复而爆炸**。这是本设计的边界，不得越界。

---

## 8. 性能模型

### 8.1 常数（全部来自实测）

| 常数 | 值 | 来源 |
|---|---|---|
| `c_schema` | **0.925 ms/行** | 9.345s / 10,107 行【实证】审计正本 §4 |
| `c_json` | **7.8 µs/行** | 0.079s / 10,107 行【实证】 |
| `c_fold` | ≈ **10 µs/行**（json + 两谓词，保守 1.25×） | 【推断，需 A15 标定】 |
| `c_ref` | ≈ **0.2 ms/ref**（字典/哈希/求和） | 【推断，需标定】 |
| `N` | 86（当前） | 【实证】`.anchors` 86 个 json / 86 唯一 id |
| `λ_step` | 1/80s ≈ 0.0125/s（后半夜实测 59 step/80min）；峰值 1/s | 【实证】审计正本 §3.2；峰值【推断】 |

### 8.2 公式

```
每次求值成本（现状）      μ0 = N × M × c_schema
每次求值成本（D1/D3-v1）  μ1 = M × c_json + N × c_ref
每次求值成本（D3-v2 增量） μ2 = ΔM × c_fold + N × c_ref        (ΔM = 本轮新增行)
负载                      ρ  = λ × μ
单核占用                  CPU = min(1, λ_eff × μ)
有效趟率                  λ_eff = min(λ, 1/W, 1/μ)              (W = MIN_INTERVAL)
积压（现状，无合并）      Q(t) = max(0, λ·t − t/μ)  → 排空时间 ≈ Q·μ
积压（本设计）            Q ≡ 0（容量 1 的脏位）  → 滞后 L ≈ W + μ（稳态），≤ 2μ+W（最坏）
合并因子                  k = λ × μ（饱和时每趟合并掉的 step 数）
注记写入率（per_trip）    r = 12 × λ_eff
注记写入率（per_state_version） r ≈ 变化 ref 数 / 状态版本变化频率（静默期 ≈ 0）
```

### 8.3 三档规模（N=86；λ = 1/80s 与 1/s 两列）

| 规模 | 方案 | μ/趟 | CPU @1/80s | CPU @1/s | 滞后 L | 备注 |
|---|---|---|---|---|---|---|
| **10k 行**（今日） | 现状 | **804 s**（13.4min） | **100%** | 100% | 804s；旧队列排空 ≈ 9 天 | ρ=10.05 |
| | **D2 仅隔离** | 804 s | **100%** | 100% | 804s（**有界**） | 桥 CPU≈0；机器仍烧一核 |
| | D2 + D1/D3-v1 | **0.096 s** | 0.15% | 12% | ≈ W+0.1s | 单趟全解析 |
| | D2 + D3-v2 | **0.003–0.005 s** | 0.006% | 0.5% | ≈ W | 增量 |
| **100k 行** | 现状 | 7,955 s（2.2h） | 100% | 100% | 2.2h | ρ=100 |
| | D2 仅隔离 | 7,955 s | 100% | 100% | 2.2h（有界） | — |
| | D2 + v1 | **0.797 s** | 1.2% | **92%** ⚠️ | ≈ 0.8s | 1/s 时贴饱和线 |
| | D2 + v2 | **3–6 ms** | 0.008% | 0.6% | ≈ W | — |
| **1M 行** | 现状 | 79,550 s（22.1h） | 100% | 100% | 22h | ρ=1000 |
| | D2 仅隔离 | 79,550 s | 100% | 100% | 22h（有界） | — |
| | D2 + v1 | **7.82 s** | 11.4% | **100%** ❌ | ≈ 7.8s | RSS ~500MB，触上限 |
| | D2 + v2 | **5–15 ms** | 0.02% | 0.2% | ≈ W | 必须 |

> 数字可复算：`μ0(10k) = 86 × 10107 × 0.000925 = 804.0s`；`μ1(10k) = 10107×7.8e-6 + 86×2e-4 = 0.096s`。

### 8.4 N=1000 锚点变体（只给关键档）

| 规模 | 现状 | D2+v1 | D2+v2 |
|---|---|---|---|
| N=1000, M=10k | 9,346 s（2.6h）/ 100% | 0.28 s / 0.35%@1/80s，28%@1/s | ≈ 5+200ms≈0.2s |
| N=1000, M=1M | 259 h / 100% | 8.0 s（≈ v1+0.2s） | 0.2 s |

> N 维的成本**不会被 D2 消除**（O(N) 读文件 + O(N) 谓词）；D2 只保证它线性、有界、可预算中止。若 N 涨到 1k 且需要 <1s，必须靠 D3-v2 的摘要（R4）。

### 8.5 为什么单独 D2 不足以根治（必答）

1. **μ 一字不改**：隔离不改变 `86 × M × c_schema`。10k 行仍 804s/趟（C2）。
2. **CPU 一字不改**：ρ = 10.05 ⇒ 单核 100%。只是从「桥进程内」搬到「worker 进程内」。机器总量没少，其他支线/核仍被抢。
3. **滞后只从「无界」变「13 分钟」**：仍不满足「结论新鲜度」的业务预期（一次回合结束后 13 分钟内看不到对账结果）。
4. **规模不友好**：M 线性增长 ⇒ μ 线性增长 ⇒ 迟早再次饱和（100k @1/s 已 92%）。
5. **反过来，只做 D1/D3 不做 D2 也有洞**：μ 降到 ms 后，若触发仍是「每 step 一趟 + 无合并」，虽然 CPU 低，但**注记 per_trip 会从 1,464 行/天涨到 207,360 行/天**（C4），账本 3 个月翻 10 倍；且桥内仍保留一条「将来某天会再炸」的同步路径（端点仍可同步全量跑）。
6. ⇒ **D2 与 D1/D3 是正交且互补的**：D1/D3 决定「一趟多贵」，D2 决定「一趟跑多少次、跑在哪、滞后多少、能不能被打断、坏了谁看得见、会不会写爆账本」。

### 8.6 稳态曲线（文字，便于评审心算）

- ρ < 1：每来一个变化跑一趟，CPU = ρ，滞后 ≈ W + μ。
- ρ = 1：临界；建议设计点取 ρ ≤ 0.2（留 5× 余量）。
- ρ > 1：恒忙，CPU = 100%，滞后 ≈ μ（**不随 λ 增长**）——这是「合并」的核心价值；但 μ 本身必须靠 D1/D3 压下来。
- 若 `MIN_INTERVAL` W > μ：CPU = μ/W（限速主导），滞后 ≈ W + μ。默认 W=5s，μ≤0.1s（10k + v1）⇒ CPU ≈ 2%，滞后 ≤ ~5.1s。

---

## 9. 测试计划（只设计，不执行）

### 9.1 通道 A：机械化测试

| ID | 用例 | 判据 | 红先证（必做） |
|---|---|---|---|
| A1 | 连续 `submit` 100 次（间隔 10ms） | 实际执行趟数 ≤ 2；`coalesced ≥ 98`；`pending.size ∈ {0,1}` | 把容量改成 100 → 期望「≤2」必红 |
| A2 | 10k 事件突发（1s 内） | 进程 RSS 增量 < 20MB；`pending.size ≤ 1`；趟数 ≤ `1 + ceil(1s/W)` | 断言 `pending.size == 10000` 必红（证明结构有界） |
| A3 | 限速 | 60s 内趟数 ≤ `60/W + 2`（含 burst） | 关限速 → 断言「≤12」必红 |
| A4 | 合并语义 | 第 1 趟进行中到达的票据，必须在第 2 趟被覆盖；`reasons` 累加正确 | 丢弃第 2 票（只跑 1 趟）→ 断言「第 2 趟包含后到 reason」必红 |
| A5 | latest-wins | 两票之间锚点从 A→B，第 2 趟 results 反映 B | 用第 1 票的快照缓存跑第 2 趟 → 必红 |
| A6 | **kill -9 恢复** | 杀进程（求值中）→ 重启 → bootstrap 趟完成；`trips.jsonl` 有 `incomplete` 后 `ok`；账本注记数不变 | 把 bootstrap 去掉 → 断言「重启后 lagMs 归零」必红 |
| A7 | **幂等** | 同 (A,L) 连跑 3 趟 → 第 2/3 趟注记 = 0 | 关去重 → 断言「第 2 趟 = 0」必红（会是 12） |
| A8 | 去重键崩溃安全 | 删 `status.json` 后重启 → 仍 0 新注记（从账本 rationale 恢复 `N(L)`） | 只用内存态 → 必红 |
| A9 | outbox 溢出 | 桥停机，制造 > 4096 条待提交 → `annotationsDropped>0`、`state=degraded`；恢复后重算补齐 | 把溢出计为 0 → 必红 |
| A10 | 账本坏行 | 注入一行非法 JSON → `state=failed`、**0 条注记**、`lastError` 含行号 | 断言「跳过坏行继续」→ 必红 |
| A11 | 预算中止 + 轮转 | `BUDGET_MS` 设 5ms、N=86 → `aborted`，连续 3 趟覆盖全部 ref（cursor 轮转） | 不轮转 → 断言「3 趟覆盖全部」必红 |
| A12 | 双启动 | 同 shard 启两个 worker → 第二个退出，`standby` 日志 1 条 | 允许双活 → 断言「账本注记不重复」必红 |
| A13 | **差分等价** | 随机 100 组 (A,L) 夹具：worker results ≡ `reconcile_anchors` | 故意漏 `gn004→GN-004` alias → 必红 |
| A14 | 后置校验 | 趟中追加 1 行 / 改 1 个锚点 → 必须置脏并再跑一趟 | 删后置校验 → 断言「再跑一趟」必红 |
| A15 | 资源/CPU 标定 | 100k 行、λ=0.0125、60s soak：worker CPU ≤ 10%（单核）、RSS ≤ 300MB；`c_fold` 实测写入文档 | 用 `c_schema` 路径跑 → 必红（100%） |
| A16 | cursor 失效 | 模拟截断/轮转 → `cursorReset` 且结论正确 | 不检测 → 断言「结论正确」必红（会漏行） |
| A17 | 单写者 | 断言 worker 进程未 open `events.jsonl` 于写模式（用 monkeypatch/审计钩子） | 允许 worker append → 必红 |

> **A15 的坑**：CPU 断言必须标「负载敏感」并做 2 次隔离复跑（AGENTS §4.10 R-04#4）。

### 9.2 通道 B：机械活测（只设计，不执行）

> 全部在 **SI 私面**（`start_dev.py --self-iteration`：核 24096 / 桥 28770；或 sandbox 专用 `EUREKA_LEDGER_PATH`/`EUREKA_BRIDGE_ANCHORS_DIR`），**不触共享 4096/8770**（§4.15 / R-04#3）。

| ID | 触发路径 | 机判判据 | 器械自检 | 已知陷阱 |
|---|---|---|---|---|
| B1 | 受控 textarea 注入一次真实回合（原生 setter + input + Enter） | 回合结束后 10s 内：`tick.gen` +1；30s 内 `status.lastTripMs` 更新、`lagMs < 10000`；**桥 CPU（0 客户端）< 10%**；`bridge.log` 中 checkpoint 行**不再 6–13s 一条** | 注入文本在核侧可检索；桥 PID/端口 owner 双栈去重 | ⑤ 主进程 bundle 不热加载（改桥须重启）；③ 失焦 rAF 节流 |
| B2 | 在沙箱锚点目录改一个 ref 的 status（非 `受影响 ref`） | 下一趟：该 ref 恰 **1** 条注记；再下一趟：**0** 条；`trips.jsonl` 两趟 `inconsistentRefs` 均含它 | 改前/改后文件 mtime 与内容指纹均记录；`N(L)` 中 key 可复算 | ② DOM 文本无分隔连读；⑥ 区分「压缩」与「裁剪」 |
| B3 | kill -9 worker（live 中） | ≤ 30s 内 guard 重启；`lagMs` 在 60s 内回到阈值；**注记不重复**（`N(L)` 不变） | 目标 PID 与端口 owner 一致；重启后 pid 变化 | ① 点击链面会 toggle 面板 |
| B4 | 连续 20 个真实回合 | `coalesced > 0` 且 `trips < 20`（证明合并生效）；CPU ≤ 20% | 每回合 step.ended 计数从核库 part 表核对 | 负载敏感：两次隔离复跑 |
| B5 | 桥停机 60s 后恢复 | 恢复后 60s 内 outbox 被 drain；`annotationsDropped=0`；账本注记数 = 变化数 | outbox 行数与账本增量对账 | 不得用共享面桥做停机实验 |

> B2 的「改锚点」在共享环境是被禁动作（`.anchors` deny）；必须用 `EUREKA_BRIDGE_ANCHORS_DIR` 指向沙箱副本，并在报告里注明「非真实锚点」。

### 9.3 器械自检清单（每案必附）

1. 观测动作确实发生（`tick.gen` 前后差、`trips.jsonl` 新增行数 > 0）；
2. 目标锚点命中数 > 0（否则只能是「当前不可判定」，不得报产品红/绿）；
3. 进程 PID / 端口 owner 与预期一致（IPv4/IPv6 全 owner 去重，禁 `Select -First 1`）；
4. 红先证两跑（RED = 断言错误期望 → 必须 AssertionError；GREEN = 正向 → 必须过）。

---

## 10. 风险、工程量与边界

### 10.1 WP 拆分

| WP | 内容 | 人日 | 可并行 |
|---|---|---|---|
| WP1 | `b7_scheduler` 纯核（ticket/merge/token bucket/cursor/限速）+ 单测 A1–A5 | 2.0 | ✅ |
| WP2 | worker 进程 + launcher + lock + sidecar + status/心跳 | 3.0 | ✅ |
| WP3 | v0 顺序读 fold 适配器 + 差分夹具（A13） | 3.0 | ✅（依赖 D1/D3 接口定义） |
| WP4 | 注记通道（annotKey/outbox/桥提交器/`N(L)` 恢复） | 2.5 | ✅ |
| WP5 | 可观测面（healthz b7 块、guard 判据、trips 轮转） | 1.5 | ✅ |
| WP6 | 迁移/影子/开关 + A6–A17 + 现有测试改造 | 4.0 | 与 WP2–5 串行 |
| WP7 | 通道 B 活测（SI 私面） | 1.5 | 最后 |
| **合计** | | **≈ 17.5 人日** | 3 路并行 ≈ 3 周 |

### 10.2 风险表

| 风险 | 等级 | 缓解 |
|---|---|---|
| 去重改变账本语义（N1） | **高** | 默认 `per_trip`；启用需人类批准 + GN-004；变更档 + 回滚开关 |
| 漂移：worker 结论与 `reconcile_anchors` 不一致 | 高 | A13 全 ref 差分 + 影子期 ≥50 趟 + 逐条归因 |
| worker 直读账本绕过 U1 校验（N4） | 中 | 全量 parse（坏行必炸）+ 只对命中行 validate + 与 D3 写侧校验互补；D3 落地后切水位 |
| 多实例 worker 叠加 CPU | 中 | `BELOW_NORMAL` + 可选亲和 + `RESOURCE_GATE_MB` + 每实例 1 核上限 |
| 文件信箱在 Windows 上的原子性 | 中 | `tmp` + `os.replace`（同卷、单写者）；tick 丢失由安全拍兜底 |
| guard 误把 B7 故障当桥故障重启 | 中 | B7 健康**不进**桥 health 的 200/503 判定；只做 advisory + L2 告警 |
| 迁移期双路同时写注记 | 中 | `ENGINE` 单选；A12/A17 |
| 预算中止导致长期只对账前半段 | 低 | cursor 轮转（A11） |
| 日志/journal 再次无界 | 低 | trips 32MB 轮转；outbox 4096 行上限 + 计数；**不含** bridge.log（另一议题） |

### 10.3 与 D1/D3 的边界（我解决什么 / 解决不了什么）

| 我解决 | 我不解决（归属） |
|---|---|
| 桥热路径零 O(M) 工作（I1） | 单趟 μ 的量级（**D1/D3**） |
| 无界队列 → 有界脏位（I2），滞后有上界 | 账本完整性 / 段 / manifest（**D3**） |
| 进程隔离、优先级、亲和、可强杀 | 逐行 jsonschema 的 118×（**D1/D3**） |
| 限速 / 预算 / 资源门 / 公平轮转 | per-ref 索引 / 倒排（**D1/D3**） |
| 注记幂等机制（key + `N(L)` 恢复） | 「该不该抑制 12 条已知形态」（**人类 / GN-004**） |
| 可观测面（lag/queue=0/CPU/注记数）+ guard 判据 | GN-004 结论接线语义（**人类**） |
| 桥侧准入/降级（不再同步全量） | 桥 SSE/CLOSE_WAIT 的连接层根因（**F21 线**） |
| 多实例/多 shard 分片 | 日志轮转（699MB，独立议题；本文只建议） |

### 10.4 必须由人类裁决的点（本设计不自行决定）

1. **注记去重策略**（`per_state_version` 是否启用）：改变账本语义与审计口径（N1/N2），属 AGENTS §4.11 的「奠基性权衡」。
2. **「短暂不一致」是否可接受不入账**（N2）：这是治理语义（B7 是「采样诊断」还是「全量审计」）。
3. **是否允许 worker 直读账本**（N4），还是必须等 D1/D3 的读 API（会推迟 D2 的独立落地）。
4. **`/api/governance/reconcile` 语义变更**（N5）：虽无生产消费者，仍是外部可观测面。
5. **默认 `MIN_INTERVAL` / 滞后 SLO**（5s / 30s？）：影响人类对「对账及时性」的期望。
6. **是否允许 `?sync=1`**（运维逃生口）——它会短暂把全量对账拉回桥内。

### 10.5 当前不可判定 / 待标定

| 项 | 状态 | 所需证据 |
|---|---|---|
| `c_fold`（10µs/行） | 【推断】 | A15 标定（离线，只读同一账本） |
| `BELOW_NORMAL` 在 Windows 桌面负载下的实际让路效果 | 【不可判定】 | A15 对照实验（两档优先级 × 2 次） |
| 峰值 step 速率（是否真的到 1/s） | 【推断】 | 核库 `part` 表按 5min 分桶统计（只读） |
| 19:35 的 222 连接是否与对账延迟互为因果 | 【不可判定】 | renderer 侧连接创建时刻证据（审计正本 §10.3 同结论） |
| worker 在 4 实例并存时的叠加 CPU | 【不可判定】 | 多实例 soak（需 §4.15 协调 + 资源门） |

---

## 附录 A：参数总表（缺省值 = 建议，非承诺）

| env | 缺省 | 语义 | 失效条件 |
|---|---|---|---|
| `EUREKA_B7_ENGINE` | `inline`（迁移期）→ `worker` | 执行位置 | 回滚时改回 |
| `EUREKA_B7_WORKER_ENABLED` | `1` | worker 是否可被拉起 | — |
| `EUREKA_B7_MIN_INTERVAL_MS` | `5000` | 两趟最小间隔（±10% jitter） | μ > W 时该项让位于 μ |
| `EUREKA_B7_TOKENS_PER_MIN` | `12` | token bucket 速率 | — |
| `EUREKA_B7_TRIP_BUDGET_MS` | `10000` | 单趟硬中止 | 若 μ 常态 > 预算 ⇒ 永久降级（须告警） |
| `EUREKA_B7_SAFETY_TICK_MS` | `300000` | 收敛兜底 | — |
| `EUREKA_B7_IDLE_POLL_MS` | `1000` | 空闲轮询 | — |
| `EUREKA_B7_RESOURCE_GATE_MB` | `6144` | 系统 avail 门 | 机器规格变化 |
| `EUREKA_B7_MAX_RSS_MB` | `300` | worker 自限 | 1M 行 + v1 时需上调（但那是错误路径） |
| `EUREKA_B7_ANNOTATION_MODE` | `per_trip` → `per_state_version` | 注记去重策略 | 人类裁决 |
| `EUREKA_B7_ANNOTATION_KEY_SALT` | `b7a1` | key 前缀版本（未来换算法） | key 版本升级 |
| `EUREKA_B7_AFFINITY` | `""` | 单核绑定 | — |
| `EUREKA_B7_ALLOW_SYNC` | `0` | 允许 `?sync=1` | — |
| `EUREKA_B7_SYNC_WAIT_MS` | `5000` | 同步等待上限 | — |
| `EUREKA_B7_TRIPS_MAX_BYTES` | `33554432` | journal 轮转阈值 | — |
| `EUREKA_B7_OUTBOX_MAX_LINES` | `4096` | outbox 上限 | — |

## 附录 B：源码坐标（本文引用点）

| 主题 | 位置 |
|---|---|
| 触发点（每个 step 提交） | `modules/模块0_核适配层/u0_governance_consumer.py:2572-2574` |
| 单 worker 执行器 | 同上 `:278-280` |
| 锚点状态读取 / 对账入口 | 同上 `:2755-2775`、`:2778-2789` |
| 锚点写（非原子） | 同上 `:417-485`（写 `:483`） |
| 对账主循环 | `modules/模块2_状态投影引擎/u2_upgrade_reconcile.py:392-479`（`:444`、`:453`） |
| GN-004 恒 None / 投影恒不可判定 | 同上 `:289-306`、`:309-321` |
| 支撑谓词（存在性 + 锚点域 + 肯定性） | 同上 `:324-350`、`:543`、`:548-564`、`:596-601` |
| 注记 append（无去重） | 同上 `:353-389` |
| 自掩蔽修复（排除系统自动） | 同上 `:334-336` |
| U1 replay（逐行 jsonschema） | `modules/模块1_治理事件日志/u1_governance_ledger.py:160-204`（`:183`） |
| U1 append（每行 open/close，无锁） | 同上 `:137-157` |
| U1 账本路径 env | 同上 `:31` |
| 桥 import 消费者 / 消费线程 / 事件队列 | `modules/模块0_核适配层/u0_http_bridge.py:117`、`:292-325` |
| reconcile 端点 | 同上 `:1807-1813`（路由 `:1340`） |
| healthz / bridgeCounters（add-only 先例） | 同上 `:2033-2068`、`:2508-2529`、`:2678-2690` |
| 异步日志 writer（无轮转） | 同上 `:3363-3404`、`:3418` |
| guard status（只看 guard/healthz/sidecar） | `modules/模块0_核适配层/u0_bridge_standalone.py:260-294` |
| U2 直读账本的鸭子类型先例 | `modules/模块2_状态投影引擎/u2_state_projection.py:468-500` |
| 事件契约（8 字段 / additionalProperties:false） | `public/schema/governance_event_log.schema.json` |
| U1 接口存根（只有 append/replay） | `public/interface_stub/U1_governance_ledger.pyi:34-50` |

## 附录 C：复算命令（只读）

```powershell
# 1) 现状单趟成本（N=86, M=10107, c_schema=0.925ms）
python -c "print(86*10107*0.000925/60,'min/趟')"

# 2) 稳态 ρ / 排空时间（λ=1/80s）
python -c "mu=86*10107*0.000925; print('rho',(1/80)*mu); print('backlog/day',(1/80-1/mu)*86400); print('drain days',(1/80-1/mu)*86400*mu/86400)"

# 3) 注记规模（per_trip @ W=5s）
python -c "print(12*86400/5,'rows/day')"

# 4) 账本注记占比
python -c "print(6486/10107)"

# 5) 锚点分布（只读）
python -c "import os,json,collections; d=r'.anchors'; c=collections.Counter(json.load(open(os.path.join(d,n),encoding='utf-8')).get('status') for n in os.listdir(d) if n.endswith('.json')); print(sum(c.values()),c)"
```

---

## 结语（不宣称闭合）

本文交付的是**流水线与背压的完整设计**：可合并性证明、拓扑与所有权、有界数据模型、限速/公平/停机/补偿算法、单写者与失败恢复、迁移与回滚、语义等价与不等价登记、三档性能账、双通道测试设计与边界声明。

**D2 单独能把「桥死」变成「桥活」，但不能把「一核算力被烧掉」变成「不烧」**——后者必须靠 D1/D3（§8.5）。同时，**去重策略本身是治理语义**，本文只给出机制与默认保守值，最终启用须人类裁决（§10.4）。
