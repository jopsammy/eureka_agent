# D1 设计草稿：增量读模型 / 物化视图派

> **⚠️ 历史证据说明（2026-10-28 人类裁决后追加）**：本文为 **B7 裁决前的叶设计草稿**。文中的「人日 / 工作日 / 天 / 周」等数字仅为当时的历史估算，**已按人类 2026-10-28 裁决撤回，不得作为工程量基准或排期引用**；现行口径以 f37 四锚与 `.trae/documents/20261028_模块0_B7裁决与f37基线.md` 为准。正文不改写，保留证据可追溯。

> **叶身份**：B7-ARCH / D1 设计叶（增量读模型 / 物化视图派）。
> **范围**：只做分析与设计。**未实现任何产品代码、未启停任何进程、未跑 live、未修改 `.anchors` / `public/` / `.trae/rules` / `current-note.md` / 产品代码、未删除或截断任何日志**。唯一写操作 = 本文件（以及 `%TEMP%/opencode/` 下一次性只读度量脚本）。
> **不宣称闭合**：本文是设计输入，不是闭合声明。闭合归主线程 + GN-004 + 人类。
> **现状正本**：`test_reports/f27/r9/audit/BRIDGE_SPIN_AUDIT.md`（下称「审计正本」）。本文不重复其取证过程；对新增论断补做定点复核，并给出可复算口径。
> **同级草稿**：`D2_event_pipeline_backpressure.md`（调度/背压/进程隔离）、`D3_snapshot_merkle_integrity.md`（段/哈希/完整性）。本文 §11 只写边界与融合内核，不复述其方案。
> **结论分级**：`【实证】`= 本次实测或源码可定位；`【推断】`= 由实证外推、未直测；`【不可判定】`= 缺证据，附「判定所需证据」。

---

## 0. 一句话方案

**把 B7 的结论从「每趟现算」改成「持久化派生读模型 + 增量维护」**：U1 账本是 append-only 事件源、`.anchors` 是状态源，两源都是「只增 / 可哈希」的，因此 B7 的每一项判定都是 `(账本前缀, 锚点字节, 策略版本)` 的纯函数；把该纯函数的**最小充分统计量**（per-ref 半格 fold + 锚点内容哈希 + 结论记忆）物化为一个**可事务更新、可崩溃恢复、可从账本重建**的关系读模型（SQLite + WAL），并让 B7 退化为「一次 O(锚点数) 的查表 + O(新增字节) 的尾部折叠」。

一句话代价账：**单趟 803.7s → 约 2ms（约 4×10⁵ 倍），且与账本行数解耦**；冷启动仍 O(N)（10k=0.08s / 100k=0.85s / 1M=8.4s，仅建 fold 层）。

---

## 1. 问题重述与不变量

### 1.1 现状链路（实证，逐点可定位）

| # | 环节 | 事实 | 坐标 |
|---|---|---|---|
| P1 | 触发 | 每个 `session.next.step.ended` 无条件 `submit(reconcile_all)`，无合并、无去重、无节流 | `u0_governance_consumer.py:2572-2574` |
| P2 | 排队 | 单 worker（`max_workers=1`），队列无界（`ThreadPoolExecutor` 默认） | `:278-280` |
| P3 | 范围 | `read_anchor_states()` 遍历 `.anchors/*.json`（当前 86 个） | `:2755-2775` |
| P4 | 循环 | 对每个 ref 独立调 `_replay_events` → `ledger.replay(ref)` | `u2_upgrade_reconcile.py:392-479`（`:444`/`:453`） |
| P5 | 放大器 | `_replay` 打开整份 JSONL、逐行 `json.loads` + **逐行 `jsonschema.validate`**，最后才按 ref 过滤 | `u1_governance_ledger.py:160-198`（校验 `:183`、过滤 `:196`） |
| P6 | 正反馈 | 不一致 → 新 UUID append 一条 `状态_标注`，无「同 ref 同态已标注」判据 | `u2_upgrade_reconcile.py:353-389` |
| P7 | 常量投影 | `_extract_gn004_conclusion` **无条件 `return None`** | `:289-306`（`:306`） |
| P8 | 次级放大器 | 锚点写入前的 `produce_write_before_decision` 也走同一条 `replay(ref)` 全量路径 | `:721` → `:254-286` |
| P9 | 同进程 | 桥 import 治理消费者、消费线程与桥共享 GIL | `u0_http_bridge.py:117`、`:292-317` |

### 1.2 规模与代价（实测）

| 指标 | 值 | 来源 |
|---|---|---|
| 账本 | 10,107 行 / 5,042,539 B（无空行、无坏行、**7 行 CRLF**） | 【实证】本次只读统计 |
| 单次全量 `_replay`（含 jsonschema） | **9.345 s** | 审计正本 §4 |
| 单次全量仅 `json.loads` | 0.079 s（本次复测 0.084 s，含字节偏移与 decode） | 审计正本 §4 / 【实证】本次 |
| jsonschema 放大 | **≈112–118×** | 同上 |
| 86 锚点单趟 | 803.7 s ≈ **13.4 min** | 【实证】算术 |
| step 生产速率 | ≈ 1/80 s | 审计正本 §3.2 |
| 利用率 | ρ = λ·S = 0.0125 × 803.7 = **10.05** | 【实证】算术 ⇒ 队列必然发散 |
| 进程 CPU | 623.53 s / 656 s ≈ 95%（单核打满） | 审计正本 §3.1 |
| 事件类型分布 | 状态_标注 7,788 / permission_裁决 2,261 / 审查_结论 58 | 【实证】本次 |
| 来源分布 | 系统自动 9,164 / 人类裁决 506 / 规则引擎 379 / GN-004 58 | 【实证】本次 |
| 唯一 ref | 960 个（含 1,027 条空 ref 事件） | 【实证】本次 |
| B7 人类介入注记 | **6,486 行 / 12 个 ref / 12 = 540.5 条每 ref**，占字节 64% | 【实证】本次 |

### 1.3 结构诊断：不是「慢」，是「每趟付全量」

`S = A × c_replay(N)`，其中 `A`=锚点数、`c_replay(N)=N × c_row`（含 jsonschema）。两项都在长大：

- `N` 每天 +1,483 行（审计正本 §2.3）；
- `A` 从设计假设的个位数涨到 86（`u0_governance_consumer.py:273-280` 的注释自述「5–9s」正是 **N×M 时代的单锚点量级**，现在单锚点就是 9.3s）。

⇒ **任何「微优化」只要仍保持「每趟 × 每锚点 × 全量」的结构，就只是把常数改小**。这是本文拒绝「只删 jsonschema」「只做单遍扫描」的唯一理由（数字见 §2.3）。

### 1.4 语义实证：B7 的「源 B」今天是常数函数（本次最重要的发现）

【实证】三条源码事实联立：

1. `_projected_status(ref, events)` = `evaluate_closure({"id": ref}, _extract_gn004_conclusion(events))`（`u2_upgrade_reconcile.py:309-321`）；
2. `_extract_gn004_conclusion` 无条件 `return None`（`:289-306`）；
3. `evaluate_closure(_, None)` 恒返回 `CLOSURE_UNDECIDED`（`u2_closure_validation.py:215-216`）。

⇒ **`projected_status` 恒等于「当前不可判定」，与 `events` 内容无关**。于是：

```
consistent        ≡ (anchor_status == "当前不可判定")
human_intervention ≡ (anchor_status != "当前不可判定")   # 因 supports 也不成立
```

用实测数据校验这条推论（可复算命令见 §12.1-C）：

| 锚点状态 | 有账本事件 | 无账本事件 | 合计 | 推论判定 |
|---|---|---|---|---|
| 当前不可判定 | 8 | 66 | 74 | `consistent=True`（**空洞一致**） |
| 未闭合 | 8 | 0 | 8 | `consistent=False` → 注记 |
| 已闭合 | 4 | 0 | 4 | `consistent=False` → 注记 |
| 合计 | 20 | 66 | 86 | 12 = 8+4 ✓ |

**三个必须点名的语义后果**：

- **S1｜「74/86 一致」是空洞一致。** 66 个锚点在账本中**零事件**，`_replay_events` 抛 `CheckpointNotFoundError` 被归一为 `[]`（`u2_upgrade_reconcile.py:276-285`），投影=不可判定；锚点状态也是不可判定。两边都说「不知道」，这不构成「验证通过」。任何把 74 当作健康指标的报告都是错读（审计正本未点破这一点）。
- **S2｜12 条不一致是结构必然，不是可疑行为。** 只要源 B 是常数，「非不可判定」的锚点就永远不一致。把它们标成「人类直接介入/外部变更」是**误标**：这些锚点是 agent 经 Homura 正式上报写入的（`_write_checkpoint_anchor`，`u0_governance_consumer.py:417-485`），账本里根本没有「人类介入」的证据。
- **S3｜接 GN-004 结论也消不掉这 12 条。** 58 条 `审查_结论` 分布在 21 个 ref 上，与 86 个锚点**交集为 0**（本次实测）；且即便有交集，源码也不会解析（`:306` 恒 None）。⇒ 「把 `_extract_gn004_conclusion` 接线」对当前 12 条**零效果**。

> 这三条不是 D1 要「修」的东西——它们是 D1 必须**暴露并分类**的东西。修它们属于治理语义变更（§8.4 呈裁点）。

### 1.5 目标不变量（I1–I9）

| 编号 | 不变量 | 保证方式 |
|---|---|---|
| **I1** | 账本 append-only：任何已落盘字节永不被改写/删除/截断（含 10,107 行历史与 6,486 条冗余注记） | 读模型**只读**账本；不提供任何写账本能力 |
| **I2** | 对账结论语义等价：`consistent / projected_status / has_governance_record / human_intervention / anchor_status` 与现状逐条一致 | §8.1 逐条映射（含排序与 tie-break） |
| **I3** | 三值不降级：`已闭合/未闭合/当前不可判定` 原样保留，禁止二值化 | 列约束 + 测试断言 |
| **I4** | 不假绿：任何不可解析/不可校验/被替换的输入必须显式降级为「当前不可判定 + 原因码」，不得静默返回空 | 三值恢复矩阵 §6 |
| **I5** | 契约不动：`public/schema`（`additionalProperties:false`，8 字段）与 `U1_governance_ledger.pyi`（仅 `append`/`replay`）均不改 | 读模型直接读 JSONL 字节（先例：`u2_state_projection.py:468-500` 鸭子类型读 `_DATA_FILE`） |
| **I6** | 幂等/可重建：删掉读模型任意时刻可重建，重建结果与增量维护结果**逐位相等**（在「结论表」意义上） | 自 §8.2 的「纯函数 + 只存可重算量」 |
| **I7** | 崩溃安全：任意时点断电，重开后不产生重复事件、不产生错误结论、不产生假「已解决」 | WAL + 事务边界 + semilattice fold |
| **I8** | 可审计：每一条被抑制的重复注记，其「曾提出过」事实仍可被独立复核 | `annotation_span` 折叠表（首/末时间、计数、首末事件 id） |
| **I9** | 失效可判定：索引落后 / 损坏 / 超前 / 账本被替换，四种状态必须可区分（不得都表现为「一切正常」） | `meta` 水位四元组 + 启动校验 §6.2 |

### 1.6 威胁边界（一句话）

**防**：索引落后（正确性不依赖新鲜度：`fold@watermark ⊔ fold(账本[watermark:committed))`）、索引超前、账本替换/截断（`(dev,ino,size,mtime)` + 首 4KB 哈希）、索引损坏（归档不删 + 重建）、锚点撕裂写（解析成功才采纳哈希）、并发写者（SQLite 事务互斥，败者降级只读）。
**不防**：磁盘位翻转（归 D3 段哈希）、语义伪造（归 GN-004/三族）、时钟回拨（水位用 `(byte_off, line_seq)` 而非 timestamp，见 §3.4-F1）。
**边界**：本文保证「解析成功且未变过」与「变了能发现」，不保证「写它的人说的是真话」，也不保证「无 fsync 的写入一定落盘」（`u1_governance_ledger.py:147-148` 现状无 fsync，本文不改）。

---

## 2. 为什么「读模型」是这个问题的最小必要结构

### 2.1 纯函数论证（这是全部设计的合法来源）

对任意时刻，B7 对单个 ref 的输出完全由三个输入决定：

```
result(ref) = F( events(ref), anchor_bytes(ref), policy_version )
```

- `events(ref)`：由 `replay(ref)` 定义 = 账本中 `checkpoint_ref==ref` 的全部记录，按 `timestamp` 升序（稳定排序保留文件序）（`u1:196-202`）；
- `anchor_bytes(ref)`：`.anchors/<safe_ref>.json` 的字节内容（只用到 `id` 与 `status`，但 `status` 的变更必然改变字节）；
- `policy_version`：源码中的谓词常量集（`_SUPPORTING_SOURCES` / `_AFFIRMATIVE_DECISIONS` / `_ANCHOR_DOMAIN_MARKER` / `_RESERVED_SUBMISSION_REF_PREFIX` / `_HUMAN_INTERVENTION_PHRASE` / `_LEGACY_SOURCE_ALIASES`，`u2_upgrade_reconcile.py:251/543/548/569/596`）。

**无环境依赖**：`reconcile_anchors` 不读时钟、不读随机数、不写除「注记 append」外的任何东西。【实证】`u2_upgrade_reconcile.py:392-479` 全文。

> 唯一不纯的是**注记事件的 `id`/`timestamp`**（`:385-386`）。这不影响 `result(ref)` 的五个字段——这正是可以「记忆化结论、单独治理注记发射」的分界线。

### 2.2 最小充分统计量

给定 `F` 的三项输入，任何「避免重复计算」的方案都必须持久化其中之一：

| 方案 | 持久化什么 | 每次读取的代价 | 判定 |
|---|---|---|---|
| A | 什么都不存，每趟重算 | `O(N)` 解析 × `A` | 现状 |
| B | 存账本（已有） | `O(N)` 解析 | 仍需每趟付 N |
| C | 存 `events(ref)` 的完整副本 | `O(events(ref))` | 12 个热 ref 各 542 条；仍优于 A，但不是最小 |
| D | 存 `F` 的**充分统计量** | `O(1)` per ref | **本文选择** |

`F` 只通过两个谓词消费 `events(ref)`（`u2_upgrade_reconcile.py:324-350`、`:289-306`）：

```
support(ref, s) := ∃ e: source(e) ∈ {人类裁决, 规则引擎, GN-004}
                    ∧ event_type(e) ∈ {permission_裁决, 审查_结论}
                    ∧ decision(e) ∈ affirmative(event_type(e))
                    ∧ "【锚点域】" ∈ rationale(e)
                    ∧ closure_status(e) == s
gn004_last(ref) := 最后一条 event_type == 审查_结论 的事件
```

两者都是**单调联结**（存在性 = 布尔或；最后一条 = 按 `(ts, seq)` 取最大）⇒ 可折叠为：

```
Fold(ref) = { n_events, first_seq, last_seq,
              support_mask ∈ [0, 2^9),      # 3 来源 × 3 状态 = 9 bit
              gn004_seq, gn004_decision,    # 当前恒空（S3）
              last_annotation_key }         # 注记去重锚
```

**这是最小充分统计量**：`support_mask` 的 9 bit 完整编码了 `_governance_record_supports` 的真值表（`bit = src_idx*3 + status_idx`，`support(s) = mask & (1<<s | 1<<(3+s) | 1<<(6+s))`），任何额外信息都不影响 `F` 的输出。

### 2.3 被否决的替代（带数字）

| 替代 | 单趟代价（10k 行 / 100k / 1M） | 为什么不够 |
|---|---|---|
| 仅去掉 replay 里的 jsonschema（审计正本 B1） | 6.8s / 68s / 680s | 仍 `O(A×N)`：把 803.7s 除以 112，剩 7.2s/trip，ρ 仍 ≈ 0.09（勉强），1M 时 ρ=8.5 复发 |
| 单遍扫描 + 分桶（审计正本 B2，D2 的 R1） | 0.084s / 0.84s / 8.4s | ρ = 0.001 / 0.0105 / 0.105。**可用但线性退化**；1M 时占 10% 单核，且与 D2 的预算/滞后目标冲突 |
| 进程内内存缓存结论 | 0 | 桥重启（guard respawn 是常态）+ 多线程/多进程多读者 ⇒ 冷缓存回到 A；不可审计 |
| 只做调度合并（D2） | S 不变 | λ 减到 1/分钟，ρ = 800/60 = 13.4，**依然发散**；且丢掉观测粒度 |
| 段 + manifest（D3） | `O(新段字节)` 读，但**结论仍每趟重算** | 只做 D3：每趟仍要跑 86 次 `F` + 重放未封段；若 D3 的 fold snapshot 也持久化，则与 D1 的 Tier-0 重叠（应合并为一套，见 §11.3） |
| **D1：持久化 fold + 结论记忆化** | **≈2 ms（与 N 无关）** | 本文 |

关键不等式：**调度只能改 λ，不能改 S；而 λ 不受我们控制（由核 step 驱动）**。所以必须让 `S` 掉 4–5 个数量级，这是 D1 不可替代的位置。

### 2.4 与 D3 的定位差异（防重复建设）

D3 的 fold 是**每次对账（worker 进程内）重建**的配置；D1 的 fold 是**跨重启存活、可事务更新、可 SQL 查询**的物化视图。D3 回答「哪些字节已被证明没变」，D1 回答「这些字节意味着什么，且这个含义上次算到哪儿了」；融合拓扑见 §11.3。

---

## 3. 数据模型

### 3.1 存储选型：SQLite 还是自建段索引

| 维度 | SQLite（WAL） | 自建段索引（JSON/binary + manifest） | 结论 |
|---|---|---|---|
| 崩溃恢复 | 内建（WAL + 原子提交） | 需自写「写临时文件 + `os.replace` + 版本号」 | SQLite 胜 |
| 增量更新 | `INSERT/UPDATE` + 事务 | 追加段 + 定期重写 manifest | SQLite 胜 |
| 查询 | 任意 SQL（per-ref、跨度、聚合） | 需自写倒排与游标 | SQLite 胜 |
| 依赖面 | Python stdlib（**但 modules/ 现无 sqlite3 使用先例**，本次全量 grep = 0） | 零新依赖 | 自建胜 |
| 体积 | 实测 16 MB / 100k 行、165 MB / 1M 行（含 12 列 + 1 索引） | 可更紧凑 | 自建胜 |
| Windows 语义 | 单文件、`os.replace` 在目标被打开时会 `PermissionError`（§6.5） | 同样有此问题 | 平 |
| 可审计 | `.db` 二进制，需工具读 | 文本可直接看 | 自建胜 |

**取舍：选 SQLite，但把「重依赖」压到最小**——只当它是一张带事务的表，不做 ORM、不做触发器、不做 `json1`/`FTS`。理由排序：(1) 崩溃恢复是本题的硬需求（I7），自建方案最贵的正是这块；(2) 增量更新是「每 80ms 可能一次小事务」，手写原子替换的写放大不可接受；(3) 读路径需要「按 ref 取 O(1)」与「按 span 聚合」，SQL 正好。

**若人类否决新依赖**：退路是「自建两文件」——`fold.json`（原子替换，O(refs)，~1 MB）+ `reconcile.json`（原子替换）+ `watermark.json`。代价：丢事务性（三个文件需两阶段换名）、增量更新变成「整表重写」（86 refs 时 ~0.5ms，1k refs 时 ~6ms，仍可接受）。此退路在 §10.3 登记为 **WP-0B（降级实现）**，不作为首选。

### 3.2 薄索引原则：账本仍是唯一内容源

**读模型不复制账本正文**。`ev` 表只存 `(off, len)` 指针 + 少量判定所需的编码列；正文按需 `seek+read` 回账本。

理由：
- 消除「索引正文与账本正文漂移」的整类问题（I6 可重建性变成构造性成立）；
- 体积降一个量级（1M 行：165 MB → 预估 ~40 MB）；
- 审计时「索引说 A、账本说 B」不可能发生——索引没有 B 可持。

代价：按 ref 取全文需要 `seek` 若干次。实测 86 refs 全取 = 35.5 ms（10k 行规模），仅供「钻取/审计」，不在 B7 热路径上。

### 3.3 两级物化：Tier-0（必建）与 Tier-1（可选）

| 层 | 内容 | 冷建代价 | 体积 | 是否 B7 必需 |
|---|---|---|---|---|
| **Tier-0** | `ref_fold` + `anchor` + `reconcile` + `annotation_span` + `meta` | 只解析、只写 O(refs) 行：10k=**0.08s** / 100k=**0.84s** / 1M=**8.4s** | ~0.2 MB（960 refs） | **是** |
| **Tier-1** | `ev`（逐事件偏移 + 编码列）+ `refs` 映射 | 实测 10k=0.08s / 100k=1.07s / 1M=35.4s | 10k=1.9 MB / 100k=16 MB / 1M=165 MB（thin 版预估 ~40 MB） | 否（只服务钻取/审计/`replay` 等价） |

**这是本设计最重要的成本决策**：B7 只需要 Tier-0。Tier-1 可以离线建、可以按需建、可以永远不建，B7 依然正确且快。1M 行时冷启动从 35.4s 降到 8.4s，且是**纯解析**（无索引维护）。

### 3.4 DDL（Tier-0 必建）

```sql
PRAGMA journal_mode = WAL;          -- 单写多读；崩溃恢复
PRAGMA synchronous  = NORMAL;       -- 账本是真相源，索引可重建；不需要 FULL
PRAGMA busy_timeout = 2000;         -- 并发写者互斥失败即降级（§5.3）
PRAGMA wal_autocheckpoint = 1000;
PRAGMA foreign_keys = OFF;          -- 无外键，避免额外 B-tree

-- ---------- 元数据：唯一权威水位与版本 ----------
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT NOT NULL);
-- 必备键：schema_version / builder_version（格式与 fold 定义 hash，不匹配 ⇒ 重建）；
--        policy_version（谓词常量 hash，变 ⇒ **重建 fold + 失效结论**，见 §7.3）；
--        ledger_path / ledger_dev / ledger_ino（NTFS file id）/ ledger_size / ledger_mtime_ns；
--        watermark_off（恒为「最后一个 \n 之后」）/ watermark_seq（= 账本完整行数）；
--        head_prefix_sha256（前 4 KiB，替换检测；D3 可替换为 manifest head）；
--        tier1_off（无 Tier-1 时 = -1）/ built_at / verified_at。

-- ---------- per-ref 半格 fold（最小充分统计量） ----------
CREATE TABLE IF NOT EXISTS ref_fold (
  ref            TEXT PRIMARY KEY,
  n_events       INTEGER NOT NULL,
  first_seq      INTEGER NOT NULL,
  last_seq       INTEGER NOT NULL,
  support_mask   INTEGER NOT NULL DEFAULT 0,   -- 9 bit：src*3+status
  gn004_seq      INTEGER NOT NULL DEFAULT 0,   -- 0 = 无审查_结论
  gn004_decision TEXT,                          -- 预留（当前恒 NULL，见 S3）
  last_annotation_key TEXT,                     -- 最近一条「B7 自产注记」的 dedup key
  last_annotation_seq INTEGER
);

-- ---------- 锚点侧状态（源 A 的物化 + 脏判定依据） ----------
CREATE TABLE IF NOT EXISTS anchor (
  ref          TEXT PRIMARY KEY,
  status       TEXT NOT NULL CHECK (status IN ('已闭合','未闭合','当前不可判定')),
  content_hash TEXT NOT NULL,        -- sha256(raw bytes)，仅在解析成功时更新
  mtime_ns     INTEGER NOT NULL,     -- stat 缓存（stat-gate 用）
  size         INTEGER NOT NULL,
  parsed_ok    INTEGER NOT NULL,     -- 0 = 最近一次读取解析失败（保留旧 hash）
  observed_at  TEXT NOT NULL
);

-- ---------- 结论记忆化（B7 的读面） ----------
CREATE TABLE IF NOT EXISTS reconcile (
  ref                  TEXT PRIMARY KEY,
  memo_ref_seq         INTEGER NOT NULL,   -- = ref_fold.last_seq 当时值
  memo_anchor_hash     TEXT NOT NULL,
  memo_policy_version  TEXT NOT NULL,
  anchor_status        TEXT NOT NULL,
  projected_status     TEXT NOT NULL,
  consistent           INTEGER NOT NULL,
  has_governance_record INTEGER NOT NULL,
  human_intervention   INTEGER NOT NULL,
  reason_code          TEXT NOT NULL,      -- 见 §3.5 R-*
  computed_at          TEXT NOT NULL,
  logged_event_id      TEXT                -- 本状态首次落账的事件 id（可为 NULL）
);

-- ---------- 注记跨度折叠（可审计性，I8） ----------
CREATE TABLE IF NOT EXISTS annotation_span (
  id            INTEGER PRIMARY KEY,
  ref           TEXT NOT NULL,
  dedup_key     TEXT NOT NULL,
  first_ts      TEXT NOT NULL,
  last_ts       TEXT NOT NULL,
  count_ledger  INTEGER NOT NULL,  -- 纯函数量：账本中该连续段的条数（可重算）
  count_observed INTEGER NOT NULL, -- 观测量：本读模型「看到」过多少趟（不可重算，非权威）
  first_event_id TEXT NOT NULL,
  last_event_id  TEXT NOT NULL,
  open          INTEGER NOT NULL   -- 1 = 当前仍处于该状态
);
CREATE INDEX IF NOT EXISTS ix_span_ref_open ON annotation_span(ref, open);

-- ---------- 完整性/异常登记（三值降级用） ----------
CREATE TABLE IF NOT EXISTS integrity (
  id          INTEGER PRIMARY KEY,
  kind        TEXT NOT NULL,   -- torn_tail|bad_json|schema_invalid|anchor_parse_failed|
                               -- ledger_replaced|db_recovered|index_ahead|index_behind
  ref         TEXT,
  detail_hash TEXT NOT NULL,
  detail      TEXT NOT NULL,
  first_seen  TEXT NOT NULL,
  last_seen   TEXT NOT NULL,
  count       INTEGER NOT NULL DEFAULT 1,
  UNIQUE(kind, detail_hash)     -- 同一异常只留一行（不刷屏）
);

-- ---------- 观测量（明确标注非权威，不参与 I6 可重建性） ----------
CREATE TABLE IF NOT EXISTS telemetry (
  k TEXT PRIMARY KEY,
  v TEXT NOT NULL
);
```

### 3.5 编码约定

| 项 | 约定 | 理由 |
|---|---|---|
| **support_mask** | `bit(src_idx*3 + status_idx)`，src_idx: 人类裁决=0/规则引擎=1/GN-004=2；status_idx: 已闭合=0/未闭合=1/不可判定=2 | 9 bit 精确复刻 `_governance_record_supports` 真值表；O(1) 判定（§8.1 等价证明） |
| **source 归一** | 入库前先过 `_LEGACY_SOURCE_ALIASES`（`gn004`/`gn-004` → `GN-004`） | 与 `:339-341` 读时归一一致；当前账本 4 个规范值，无遗留（实测） |
| **policy_version** | `sha256(repr(sorted(policy_consts)))[:16]`，`policy_consts` 从 `u2_upgrade_reconcile` / `u2_closure_validation` **运行时内省**取（`_SUPPORTING_SOURCES`、`_AFFIRMATIVE_DECISIONS`、`_ANCHOR_DOMAIN_MARKER`、`_RESERVED_SUBMISSION_REF_PREFIX`、`_HUMAN_INTERVENTION_PHRASE`、`_LEGACY_SOURCE_ALIASES`、`_GN004_CONCLUSION_VALUES`） | 常量被改 ⇒ 触发重建（fold 依赖它，§7.3），消除「代码变了但缓存还绿」的静默漂移 |
| **dedup_key** | `sha256(policy_version ‖ ref ‖ event_type ‖ source ‖ closure_status ‖ decision ‖ rationale)[:16]`，**排除 `id`/`timestamp`** | 同态重复注记 key 相同；状态一变（decision/closure 变）key 必变 |
| **reason_code** | `R-OK`（一致）/ `R-SUPPORTED`（不一致但有治理支撑）/ `R-VACUOUS-UNDECIDED`（双侧不可判定，空洞一致）/ `R-CONST-PROJECTION`（不一致且投影恒不可判定——当前 12 条）/ `R-RESERVED-REF`（`submission:` 前缀）/ `R-LEDGER-DEGRADED`（账本行不可解析）/ `R-ANCHOR-UNSTABLE`（锚点撕裂写） | 让「12 条已知形态」与「真异常」在数据层可区分（S2 的处置基础，供人类裁决） |

> **时间戳/水位三条硬口径**（均由本次实测逼出）：
> - **F1｜水位必须用 `(byte_off, line_seq)`，不能用 timestamp**：实测存在 1 处 30µs 逆序（行 2081 的 `07:56:41.643272` 早于行 2080 的 `.643302`），且历史行混用 `Z` 与 `+08:00` 两种格式。timestamp 不是可信排序键（`replay` 内部还依赖稳定排序的 tie-break，见 §8.1）。
> - **F2｜必须二进制读**：实测有 **7 行 CRLF**；文本模式会把 `\r\n` 归一为 `\n`，导致累加字节数 5,042,532 ≠ 实际 5,042,539（差 7 B）。任何按字节水位必须 `open(..., 'rb')` 并逐 `readline()` 累加 `len(raw)`。
> - **F3｜committed 边界 = 最后一个 `\n`**：尾部半行不计入水位（审计正本/D3 同口径），记 `torn_tail`，下次重读时覆盖（不追加重复行）。

### 3.6 表与不变量的映射（一句）

`meta` 管水位/版本/文件身份（I4、I9）；`ref_fold` 是最小充分统计量（I2、I6）；`anchor` 是源 A 物化 + stat 缓存（I2、撕裂写守卫）；`reconcile` 是记忆化结论（I2、I4、I7）；`annotation_span` 承担「曾提出过」证据（I8）；`integrity` 承担三值降级与异常去重（I4、I9）；`telemetry` **刻意单独成表**，用来划清「可复算」与「只观测」的边界（§8.2）。

---

## 4. 算法

### 4.1 冷启动（Tier-0）

```
cold_build(ledger_path, anchors_dir) -> db
  1. 若 db 已存在且 schema_version/policy_version 匹配 且 水位 == 当前 size：
        直接 return（幂等，一次空操作）
  2. 建临时 db：<db>.build（不触碰在用 db）
  3. 单遍扫描账本（二进制）：
       off = 0; seq = 0; committed = 0
       for raw in file:
           end = off + len(raw)
           if raw 不以 \n 结尾:      # 尾部半行
               integrity(torn_tail, off); break
           body = raw.rstrip(b'\r\n'); off = end
           if not body: continue
           seq += 1
           try: rec = json.loads(body.decode('utf-8'))
           except: integrity(bad_json, seq); mark ref('') degraded; continue
           fold(rec, seq, off-len(raw), len(raw))    # 见 4.5
           committed = end
  4. 写 meta：watermark_off=committed, watermark_seq=seq, ledger_size=stat.size,
             ledger_dev/ino, head_prefix_sha256 = sha256(file[0:4096])
  5. 读锚点目录（stat-gate），写 anchor 表
  6. 对每个 anchor ref 计算结论（86 次，微秒级），写 reconcile
  7. 对每个 ref 折叠 annotation_span（把 6,486 条连续同 key 折叠为 12 个 span）
  8. checkpoint + close，os.replace(<db>.build, <db>)
```

**关键取舍：冷建不做逐行 jsonschema。** 理由：写侧已校验（`u1_governance_ledger.py:141`），且实测 10,107 行**全部通过**（9.345s 全量校验无一处失败）。代价是「历史篡改」不会被冷建发现——归 D3 的段哈希与 `--verify=full` 离线模式（1M 行下 jsonschema 全量 ≈ 15 min，只能离线跑）。

**成本（实测/外推）**：

| 行数 | 仅解析+偏移 | Tier-0 fold（只写 O(refs) 行） | Tier-1 `ev` 全量 |
|---|---|---|---|
| 10,107 | 0.084 s | ≈ **0.09 s** | 0.08–0.11 s |
| 100,000 | 0.84 s【推断，线性】 | ≈ **0.85 s** | 1.07 s（实测 synthetic） |
| 1,000,000 | 8.4 s【推断，线性】 | ≈ **8.4 s** | 35.4 s（实测 synthetic） |

### 4.2 增量 catch-up（每趟对账的前置，O(新增字节)）

```
catch_up() -> { dirty_refs, degraded }
  1. st = stat(ledger)
  2. 一致性校验（§6.2）：
       if meta.ledger_ino != st.st_ino or st.st_size < meta.watermark_off:
            integrity(ledger_replaced); return { degraded: ALL }
       if st.st_size == meta.watermark_off and st.st_mtime_ns == meta.ledger_mtime_ns:
            return { dirty: ∅ }                       # 零字节新增：最常见路径
  3. f.seek(meta.watermark_off)
     单事务内循环读 [watermark_off, committed)：
       每 20,000 行 或 每 250 ms 提交一次并 yield（§5.2 预算）
       对每行：fold(rec) → 收集受影响 ref 到 dirty 集合
  4. 更新 meta（watermark_off/seq/size/mtime_ns），提交
  5. return { dirty: dirty ∪ {ref | anchor 变脏} }
     # policy_version 变化不走本路径：它在启动校验里触发重建（§6.2 / §7.3）
```

**稳态实测口径**：当前每趟新增 12 行（正反馈期）≈ 6 KB → 解析 12 × 8.3µs ≈ **0.1 ms**；去重生效后每趟新增 0 行 → **0 ms**（走第 2 步的 mtime 相等短路）。

### 4.3 dirty 计算（精确定义）

```
dirty(ref) :=
     ref_fold(ref) 缺失
  ∨ ref_fold.last_seq != reconcile.memo_ref_seq
  ∨ anchor.content_hash != reconcile.memo_anchor_hash
  ∨ reconcile.memo_policy_version != meta.policy_version
  ∨ reconcile 缺失
```

- **不用全局 `watermark_seq` 做记忆键**：账本每天都在被空 ref 与其它 ref 追加，全局水位变动会让 86 个 ref 全部失效（等于没缓存）。
- **用 per-ref 版本**（`ref_fold.last_seq`）——只有**该 ref 自己的事件集**变化才重算。
- **零事件 ref 必须落「零行」**：66 个锚点从未在账本出现，若 `ref_fold` 无行则永远命中「缺失 ⇒ dirty」，每趟重算（虽只 µs 级，但违背「一次算完」）。首次求值时写入 `ref_fold(ref, n_events=0, last_seq=0)`，此后 `last_seq(0) == memo_ref_seq(0)` ⇒ 永不重算。**这是实现细节但影响结论正确性**（否则 §9 的「热单趟 O(dirty)」不成立）。
- 实测今天：只有 12 个热 ref 会周期性变脏（去重生效后 **0**）；66 个无事件 ref 与 8 个只有历史事件的 `S2:步N` ref 永不重算。

### 4.4 结论记忆化

```
evaluate(ref) -> row:
  fold  = select ref_fold[ref]
  a     = select anchor[ref]
  if a.parsed_ok == 0:  status = 上次 good status; reason = R-ANCHOR-UNSTABLE
  else:                 status = a.status
  if ref startsWith 'submission:':      # u2:268-275 保留命名空间
      projected = UNDECIDED; supports = False; reason = R-RESERVED-REF
  else:
      projected = evaluate_closure({id: ref}, gn004_conclusion_from(fold))
      supports  = bool(fold.support_mask & bits(status))
  consistent = (status == projected)
  human      = (not consistent) and (not supports)
  reason     = R-LEDGER-DEGRADED      if ref in degraded
             | R-RESERVED-REF         if reserved(ref)
             | R-VACUOUS-UNDECIDED    if consistent and status == UNDECIDED   # 判定为「空洞」，不得当健康
             | R-OK                   if consistent
             | R-SUPPORTED            if supports
             | R-CONST-PROJECTION     if fold.gn004_seq == 0                  # 当前 12 条的形态
             | R-INCONSISTENT-OTHER                                          # 未来接结论后的真不一致
  upsert reconcile(ref, memo_ref_seq=fold.last_seq, memo_anchor_hash=a.content_hash,
                   memo_policy_version=policy_version, ...)
```

`gn004_conclusion_from(fold)` 是**预留接线位**：`gn004_seq == 0` → `None`；否则按 `gn004_decision` 构造 `{conclusion, evidence, affected_items}` 并可选择从 Tier-1 取原文。**D1 不接线、不改语义**；接线后本函数自动生效（这也保证了迁就未来的语义变更）。

### 4.5 fold 的增量联结（半格）

```
fold(rec, seq, off, length):
  ref = rec.checkpoint_ref
  src = normalize(rec.source)
  st  = rec.closure_status
  if src in {人类裁决, 规则引擎, GN-004}
     and rec.event_type in {permission_裁决, 审查_结论}
     and rec.decision in affirmative(rec.event_type)
     and "【锚点域】" in rec.rationale:
        mask |= 1 << (idx(src)*3 + idx(st))
  if rec.event_type == 审查_结论 and (seq > f.gn004_seq):
        f.gn004_seq = seq; f.gn004_decision = rec.decision
  if src == 系统自动 and is_b7_annotation(rec):
        f.last_annotation_key = dedup_key(rec); f.last_annotation_seq = seq
  f.n_events += 1; f.last_seq = max(f.last_seq, seq); f.first_seq = min(...)
```

**联结律**：`mask` 是位或（幂等、可交换）、`gn004_seq` 是 `max`（幂等、可交换）、`n_events` 可加但**不参与判定**。

⇒ 同一条事件被折叠两次，判定结果不变。这一条直接消灭「崩溃后重放导致重复」的整类问题（I7 的核心），**不需要 event-id 去重集合**（1M 行时那个集合本身就是内存炸弹）。

`is_b7_annotation(rec)` 的精确判据：`event_type == 状态_标注 ∧ source == 系统自动 ∧ rationale.startswith(_HUMAN_INTERVENTION_PHRASE)`。实测 6,486 行全部命中（§1.2）。

### 4.6 注记判重（状态驱动，不含心跳）

```
emit_or_fold(ref, result, emitted_key_candidate):
  key = dedup_key(template(result))          # decision/rationale 由 status 决定，内容恒定
  span = select annotation_span where ref=? and open=1
  if span and span.dedup_key == key:
        update span.count_observed += 1; span.last_ts = now   # 不写账本
        return None
  if span: update span set open=0
  ev = ledger.append(状态_标注, ref, decision=..., rationale=..., source=系统自动,
                     closure_status=status, id=uuid4(), timestamp=now)
  insert annotation_span(ref, key, first_ts=now, last_ts=now, count_ledger=1,
                         count_observed=1, first_event_id=ev.id, last_event_id=ev.id, open=1)
  return ev.id
```

- **发射条件 = 状态转移**（进入新不一致 / 离开不一致 / 不一致形态改变），不是「每次观测」。
- 实测效果：当前 12 条开放 span 的 `dedup_key` 恒定 ⇒ **第二趟起 append = 0**。
- 上界：`2 × 真实状态变更次数`，与 step 速率、与对账趟数**完全解耦**。
- **所有权**：本节交付的是「判重的持久状态 + 崩溃安全算法」；是否启用、默认策略（转移派 / N 小时心跳派）归 **D2 + 人类**（SF-3）。

### 4.7 单遍扫描与分桶（同时保留）

即使有读模型，**冷建**和**索引落后时的追赶**都是单遍扫描。分桶方式 = 直接写 fold（无需先建 `ref → [events]` 的倒排），因为 fold 是 O(refs) 的累加器，不是 O(N) 的列表。

若 Tier-1 存在，`replay(ref)` 的等价实现 = `SELECT ... WHERE ref_id=? ORDER BY ts, seq`（`ts` 与 `seq` 都存，才能复刻 `sorted(key=ts)` 的稳定 tie-break）。

### 4.8 锚点侧（源 A）读取

```
refresh_anchors() -> dirty_refs:
  for name in listdir(anchors_dir):                 # 实测 86 个 = 0.5 ms（stat-gate）
      st = stat(path)
      if not cached or st.mtime_ns != cached.mtime_ns or st.size != cached.size:
          try:
              raw = read_bytes(path); obj = json.loads(raw)
              status = obj['status']; assert status in THREE
              hash = sha256(raw)
              upsert anchor(parsed_ok=1, ...)
              if hash != old: dirty.add(ref)
          except Exception:
              upsert anchor(parsed_ok=0)        # 保留旧 hash/status（撕裂写守卫）
              integrity(anchor_parse_failed, detail=sha256(name+str(st.size)))
              if anchor 从未成功解析: dirty.add(ref)  # 首见即降级
```

**为什么必须 stat-gate**：实测「读+json+sha256 86 个文件」= **15.6 ms**，而「listdir+stat」= **0.5 ms**（31×）。当前 86 个锚点 7 天未变（最新 mtime 2026-10-21 22:18），stat-gate 后稳态 0.5 ms。

**为什么必须 parsed_ok 守卫**：`_write_checkpoint_anchor` 用 `open(path,"w")` 直接截断重写（`u0_governance_consumer.py:483-484`），并发读者可观测到**半截 JSON**。若把半截内容的哈希当新状态，会伪造出「锚点状态变了」的假转移 → 假注记。守卫 + 保留旧 hash 使假转移不可能发生。

### 4.9 单趟对账（读路径总装）

```
reconcile_once() -> results:
  t0 = now
  r  = catch_up()                    # O(新增字节)，通常 0
  refresh_anchors()                  # O(A) stat，通常 0.5 ms
  dirty = compute_dirty()            # SQL，O(A)
  for ref in dirty: evaluate(ref)    # 通常 0–12 个
  results = select reconcile where ref in anchors     # O(A) 主键查，实测 1.0 ms
  for ref in results where human_intervention and state_changed:
        emit_or_fold(ref, ...)
  assert now - t0 <= budget_ms       # 默认 2000；超时记 integrity(index_behind) 并延后
```

实测/外推单趟：

| A（锚点数） | catch_up（0 新增） | refresh_anchors | dirty 求值 | 读 reconcile | 合计 |
|---|---|---|---|---|---|
| 86 | 0.05 ms | 0.5 ms | ~0 | 1.0 ms | **≈ 1.6 ms**（实测分量，p50 估 2 ms） |
| 1,000 | 0.1 ms | 5.8 ms | ~0 | 12 ms | **≈ 18 ms** |
| 86 @ N=1M | 0.05 ms | 0.5 ms | ~0 | 1.2 ms（实测） | **≈ 1.8 ms（与 N 无关）** |

---

## 5. 并发与隔离

### 5.1 角色与所有权

| 角色 | 谁 | 连接 | 权限 |
|---|---|---|---|
| **单写者** | 一个专用线程（`b7-index`）或 D2 的独立 worker 进程 | 独占写连接 | `BEGIN IMMEDIATE` 事务 |
| **读者** | B7 对账线程、HTTP handler、（可选）U2 写前判定 | 每线程一个只读连接（`threading.local`） | `SELECT` only |
| **构建者** | 离线 CLI（冷建 / `--verify`） | 写临时 db | 不碰在用 db |

**单写者纪律（硬）**：任何时刻只有一个连接持有写事务。多进程场景（多实例各有各的账本，AGENTS §4.15 offset 领用）天然满足；同账本被两进程维护属配置错误，由 SQLite 事务互斥兜底（失败方降级，§5.3）。

### 5.2 与桥同进程的风险（必须量化，不能只说「没关系」）

| 风险 | 量化 | 处置 |
|---|---|---|
| GIL 饥饿 | 冷建 1M = 8.4s（Tier-0）/ 35.4s（Tier-1），期间纯 Python 解析占满 GIL | **冷建永不在桥进程内跑**；桥启动时若发现无 db 或需重建 ⇒ 起**子进程**构建（`windowsHide`），桥侧走「尾部扫描降级」直到 db 就绪 |
| 增量事务 | 12 行/趟 ≈ 0.1 ms；100 行 ≈ 0.9 ms | 可接受；分块预算 250 ms/块，全局 2000 ms/趟 |
| 读者查询 | 86 主键查 = 1.0 ms（10k）/1.2 ms（1M）；1k 锚点 = 12 ms | 可接受；`busy_timeout=2000` |
| WAL 检查点抖动 | `wal_autocheckpoint=1000` 页 ≈ 4 MB；写入量极小时几乎不触发 | 监控 `telemetry` |
| 句柄/文件锁 | 单文件，Windows 下 `os.replace` 对「被打开的目标」会失败 | §6.5 |

**结论**：D1 的桥内开销上界 = **每趟 2 ms（A=86）**，相对当前 803,700 ms 是本底噪声。**但这不是「桥内跑更好」的论据**——D2 若把 B7 移出进程，D1 的读模型可由外部 worker 独占写、桥只读，边界更干净。D1 对两种拓扑都成立（§11.3）。

### 5.3 快照一致性（避免「读到一半世界变了」）

三类输入各有一个时间点，必须显式定义读序，避免交叉：

```
读序：① refresh_anchors（拿 anchor 快照）
      ② catch_up（拿 ledger 水位 W）
      ③ 计算（只用 W 之前的 fold + ① 的 anchor 快照）
      ④ 写 reconcile（带 memo_ref_seq=W、memo_anchor_hash=①）
```

- 若 ② 之后账本又被 append：本次不用，下次 catch-up 自然折叠（幂等）。
- 若 ① 之后锚点又被写（撕裂）：本次用 stat 时的 `parsed_ok` 结果；失败则保留旧值（§4.8）。
- **禁止**在事务里读账本文件或锚点文件（长事务会阻塞 WAL 检查点）；文件读取一律在事务外完成，事务内只写。

### 5.4 隔离级别与降级

| 情形 | 行为 |
|---|---|
| 写事务拿不到锁（`database is locked`） | 本次 catch-up 跳过，`integrity(index_behind)` +1；B7 用「fold@水位 ⊔ 尾部直读」给出**正确但稍慢**的结果 |
| db 不可打开（损坏/权限） | 归档 + 走「纯尾部扫描」降级路径（等价于「单遍扫描 + 内存 fold」，即 D2 的 v0），并 loud warning |
| 读连接超时 | 返回上一趟 `reconcile` 行 + 标记 `stale=1`（不允许返回空冒充「无锚点」） |

---

## 6. 失败恢复

### 6.1 恢复矩阵

| 故障 | 检测 | 处置 | 对 B7 结论的影响 |
|---|---|---|---|
| 崩溃于 fold 事务中 | WAL 未提交 | 重开回滚到上一个 `meta.watermark_*`；从该 offset 重读 | **无**（semilattice 幂等） |
| 崩溃于账本 append 后、catch-up 前 | `watermark_off < size` | 下次 catch-up 补齐 | 无（只是滞后） |
| 崩溃于注记 append 后、span 写入前 | span 的 `dedup_key` 与账本末条注记不一致 | 启动修复：对该 ref 取账本最后一条 B7 注记的 key 回填 span（**从账本重建，不靠内存**） | 无重复注记 |
| 崩溃于 span 写入后、账本 append 前（顺序不可能，见下） | — | 设计上**先 append 账本、后写 span**：最坏「账本有、span 无」→ 启动修复可补 | 无 |
| 索引落后（gap 很大） | `size - watermark_off > 阈值`（默认 4 MB 或 20k 行） | 分块追赶（250 ms/块，2 s/趟预算）；仍追不上 ⇒ 起子进程构建新 db，期间尾部扫描降级 | 无（只慢） |
| 索引超前 | `watermark_off > size` 或 `head_prefix_sha256` 不匹配 | 判「超前损坏」⇒ 重建（旧 db 改名归档） | 重建期降级为「不可判定 + 原因码」 |
| db 损坏 | `PRAGMA integrity_check` ≠ ok / 打不开 | `os.replace(db, db.corrupt.<ts>)`（**不删**）+ 重建 | 同上 |
| 账本被替换（轮转/换文件） | `(dev,ino)` 变 或 `size < watermark_off` 或 首 4KB 哈希变 | 全量重建；旧 db 保留为 `db.prev.<ts>` | 重建完成后恢复 |
| 账本尾部半行 | 最后一个字节非 `\n` | 不入水位；`integrity(torn_tail)`；下次重读覆盖 | 无（半行没有事件 id，无「曾发生」可断言） |
| 锚点撕裂写 | `json.loads` 失败 | `parsed_ok=0`，保留旧 hash/status；不产生转移 | 无假转移 |
| `policy_version` 变化 | 启动/每趟比对 | **重建 fold + 全部结论失效**：`support_mask` 由谓词常量定义（`u2:324-350`），故 fold 是 policy 相关的 | 按新语义重算；代价 = 一次冷建（10k 0.09 s / 1M 8.4 s） |
| `schema_version` 变化 | 启动 | 重建（旧 db 归档 `.v<N>`） | 重建期降级 |

**注：顺序刚性**。`emit_or_fold` 必须 **先 append 账本 → 后写 span**。反过来会出现「span 说已发射、账本里没有」⇒ 重建后该注记永久丢失（违反 I8）。当前顺序的失败模式只有「账本有、span 无」，可由账本重建补齐。

### 6.2 启动校验（五问，全部可判定）

```
1. db 存在？                          否 → 冷建（子进程）
2. integrity_check = ok？              否 → 归档 + 冷建
3. schema_version / builder_version 匹配？ 否 → 冷建（归档旧）
4. (dev,ino) 匹配 ∧ size >= watermark_off ∧ 首 4KB 哈希匹配？ 否 → 冷建（账本被替换）
5. watermark_off <= size？             否 → 判「超前」→ 冷建
```

任一处失败都**不得**表现为「一切正常但结论为空」——必须写 `integrity` 并在 `/healthz` 或 B7 结果中带 `index_state`（`ok|building|stale|degraded`）。

### 6.3 回滚

- **代码级**：`EUREKA_B7_READ_MODEL=off` ⇒ 完全走旧 `reconcile_all` 路径（零行为变化）。读模型文件留在原地（纯增量资产，删除不影响产品）。
- **数据级**：读模型不进 U1、不进 `.anchors`、不进 `public/`，删掉就等于没发生过。
- **语义级**：注记去重若被人类否决，可只启用「读模型加速」而保持「每趟都 append」——此时账本仍按 12/趟增长，但每趟只花 2 ms（增长问题留给 §8.4 的裁决项）。

### 6.4 多实例/多账本

`EUREKA_LEDGER_PATH` 已支持每实例独立账本（`u1_governance_ledger.py:31`）。读模型 db 路径按账本路径分片：`<ledger_dir>/readmodel/<sha8(ledger_path)>.db`，避免跨实例串味。锚点目录同理按 `EUREKA_BRIDGE_ANCHORS_DIR`。

### 6.5 Windows 特有

| 现象 | 处置 |
|---|---|
| `os.replace` 在目标被另一进程打开时 `PermissionError` | 捕获后保留 `<db>.build`，写 `meta.pending_rebuild` 指针；旧 db 继续服务（正确但旧）；下次重启再替换 |
| NTFS file id 复用 | `(dev, ino)` + 首 4KB 哈希 + size 三重比对，不只靠 ino |
| 路径含中文/长路径 | 全部用绝对路径（`os.path.abspath`），与既有 `file_pathing` 规范一致 |

---

## 7. 迁移

### 7.1 五个相位

| 相位 | 动作 | 门禁 | 回滚 |
|---|---|---|---|
| **P0 只读建档** | 离线冷建 Tier-0（不改任何产品代码路径）；对比新旧结论（86 refs 逐条 diff） | diff = 0；冷建 < 1s @10k | 删 db |
| **P1 影子读** | B7 同时跑旧路径与读模型，**只比较不采纳**；`telemetry` 记 `shadow_mismatch` | 连续 24h / ≥300 趟 mismatch = 0 | 关开关 |
| **P2 读切换** | B7 改用读模型；**注记仍每趟 append**（先只解决性能，不做语义变更） | 账本增速恢复 12/趟（与旧一致）；CPU < 5% | 关开关 |
| **P3 注记转移** | 启用 `emit_or_fold`（状态转移驱动）；账本增速 → 0 | 需 **GN-004 + 人类** 批准（SF-3） | 关 `EUREKA_B7_ANNOTATION=transition` |
| **P4 收尾** | 停用 `_replay` 的逐行 jsonschema（写侧已校验）；Tier-1 按需建 | 需与 D3/D2 对齐（审计正本 B1） | 恢复旧实现 |

**相位独立性是刻意的**：P2 只改「怎么算快」，不改「写什么」；P3 才动语义。这样即使 P3 被否决，性能修复仍可单独落地（且此时 ρ 已从 10.05 降到 2.5e-5，队列问题消失）。

### 7.2 历史 10,107 行的处理

- **只建索引，不回写**：账本字节一个不动（I1）。
- 6,486 条冗余注记 → **12 个 span 折叠**（`count_ledger` 分别 542/542/542/542/542/540/540/540/540/540/538/538 = 6,486，可复算）。
- span 的 `first_event_id` / `last_event_id` 保留首末事件 id → 审计可 `grep` 回原行。
- **不删除、不截断、不归档**历史（禁止项）。审计正本 §8 的「1328 趟」式统计仍可从账本复算。

### 7.3 版本化

| 版本键 | 变更含义 | 处置 |
|---|---|---|
| `schema_version` | 表结构变更 | 重建（旧 db 归档 `.v<N>`） |
| `builder_version` | fold 定义/编码变更 | 重建 |
| `policy_version` | 谓词常量变更（`_SUPPORTING_SOURCES`/`_AFFIRMATIVE_DECISIONS`/锚点域标记等） | **重建 fold + 失效结论**（`support_mask` 是这些常量的函数）。可选精化：把 mask 扩为 `type×src×status×anchor_domain` = 120 bit 超集，读时按 policy 裁剪，可免重建（复杂度 +） |
| `anchors_dir` 变化 | 换锚点集 | 重建 `anchor` + `reconcile`（fold 保留） |

### 7.4 与「契约变更（s0601）」的关系

**不需要 s0601**。D1 不改 `public/schema`（不加 `dedup_key`/`supersedes` 字段，名额留给 §8.3 的替代路线）、不改 `U1_governance_ledger.pyi`（不加 `replay_all`）、不改锚点文件格式（`anchor` 表只投影 `id/status`，`handover_sections` 不参与判定）。

> 若要给事件加「显式去重键」字段，那才是 s0601（MAJOR/MINOR）+ GN-004 + 人类。**D1 的立场：不必加**——去重键可由既有 8 字段确定性导出（§3.5），加字段反而把「派生信息」提升为「权威信息」，制造第二真相源。

---

## 8. 语义等价论证

### 8.1 逐条等价（I2）

| 现状产出 | 现状定义 | 读模型等价 | 等价依据 |
|---|---|---|---|
| `events = replay(ref)` | 全量扫描 → 按 ref 过滤 → 按 `timestamp` 排序（`u1:196-202`） | `ref_fold` 的聚合 + （Tier-1 时按 `(ts, seq)` 排序） | `sorted` 稳定 ⇒ 同 ts 保文件序 ⇒ `(ts,seq)` 字典序等价 |
| `projected_status` | `evaluate_closure({id}, gn004_last)` | 同（直接调用原函数，不重写） | 复用同一实现 ⇒ 不可能漂移 |
| `gn004_last` | `reversed(events)` 首条 `审查_结论`（`:300-306`） | `argmax_(ts,seq)` = `gn004_seq` | 稳定排序后取尾部 = 取最大 `(ts,seq)`；两者等价（D3 §3.2 同结论） |
| `has_governance_record` | 遍历 events 的真值表（`:324-350`） | `support_mask` 位测 | 9 bit 精确覆盖 3×3 组合；`_event_affirmative` 白名单已在 fold 时求值 |
| `human_intervention` | `(not consistent) and (not supports)` | 同式 | 直接复用 |
| `submission:` 前缀 | 恒 `[]`（`:268-275`） | `ref_policy` 分支 | 显式编码 |
| 缺失 ref | `CheckpointNotFoundError → []`（`:276-285`） | `ref_fold` 无行 ⇒ `n_events=0` | 等价；且**不再打 66 行 info 日志**（每趟 66 行 × 122 趟/天 ≈ 8千行/天，属附带收益） |

**排序的两个陷阱（必须显式处理）**：

1. 实测 1 处 30µs 逆序 ⇒ 若用「文件序」代替「timestamp 序」，`gn004_last` 在极端情况下可能选错。当前无任何锚点有 `审查_结论`（实测 0/86），故**今天无观测差异**；但实现必须保留 `(ts,seq)` 双键，不能省。
2. 混合格式 `Z` / `+08:00` ⇒ 必须统一解析为 aware datetime（`fromisoformat` 在 3.11+ 支持 `Z`；项目 Python 版本需在实现时确认，否则归一为 `+00:00`）。

### 8.2 可重建性（I6）的精确边界

| 量 | 是否纯函数 | 是否参与 I6 |
|---|---|---|
| `ref_fold` 全部列 | 是 | 是 |
| `anchor`（`status`/`content_hash`，给定同一批文件字节） | 是 | 是 |
| `reconcile` 全部列 | 是 | 是 |
| `annotation_span.count_ledger` | 是 | 是 |
| `annotation_span.count_observed` | **否**（依赖观测历史） | **否**（物理上同表，语义归 `telemetry` 层，重建后允许变化） |
| `integrity` 行 | 否（依赖故障历史） | 否（只作告警） |

**这条区分是刻意的**：把「可复算」与「只观测」放在不同表/不同列，才敢声称「删库重建 = 同结论」。若把 `count_observed` 混进 `reconcile`，重建后数字会变，可重建性就变成一句空话。

### 8.3 注记去重是否损失「曾提出过」的证据（I8）

**结论：不损失治理证据，只损失一个操作性计数。** 论证分三层：

1. **语义层**：542 条同 `rationale` 同 `closure_status` 的事件**不是 542 个决策**——它们是同一判定被重复采样 542 次。治理事件的语义单位是「决策/状态」，不是「轮询」。
2. **证据层**：真正的可审计事实是三个时刻——
   - 首次观测到该不一致（`span.first_ts` + `first_event_id`，落账本一条）；
   - 该不一致持续到何时（`span.last_ts`，可在读模型查询；若已解除，则另有一条解除事件）；
   - 解除时刻（新 span 的 `first_ts` 即旧 span 的 `last_ts` 附近）。
   
   时长 = 区间差；「曾经提出过」= 那条首事件存在。二者都保留。
3. **丢失项**：`count_observed`（「对账跑了多少趟看到它」）。这是运行指标，不是治理事实，且**它本来就不可靠**——趟数由 step 速率决定，不是由问题严重度决定。把 542 当严重度读是误读。

**替代路线（若人类要求账本自证计数）**：不写 542 条，而是每次状态转移写一条，另加**显式聚合事件**（`event_type=状态_标注`，`decision="累计观测 542 次"`，仅当 span 关闭时写一条）。这样账本自证且总量 O(转移数)。此路线不需要 schema 变更（8 字段够），但需要 GN-004 批准其语义（新增一种注记语义）。

### 8.4 真实语义分叉（D1 发现、但 D1 不裁决）

| 编号 | 分叉 | 实证 | 影响的方案 | 呈裁形式 |
|---|---|---|---|---|
| **SF-1** | **源 B 是常数函数**，「一致」在 74 个锚点上是空洞一致；「人类介入」在 12 个锚点上是误标 | §1.4（`u2:289-306` + `u2_closure_validation.py:215-216` + 86 锚点状态分布 + `审查_结论` 与锚点零交集） | D1/D2/D3 全部：任何以 `consistent` 为健康指标的设计都会误判 | 三选一：① 承认「B7 今日只能检出『非不可判定锚点』」并如实标注；② 尽快接 GN-004 结论（但不解决 12 条，因零交集）；③ 重新定义源 B（语义变更，另立题） |
| **SF-2** | 12 条不一致应归为「投影侧信息不足」而非「人类介入」 | 12 条锚点全部由 agent 经 `_write_checkpoint_anchor` 写入（`:417-485`），账本仅有 `状态_标注`、无 `【锚点域】`、无 `审查_结论` | 注记语义（D2 拥有发射策略，D1 提供 `reason_code`） | 是否把 `reason_code=R-CONST-PROJECTION` 的 12 条改为「已知形态：投影不可用」，从而不再标「人类介入」 |
| **SF-3** | 注记从「每趟」改「每转移」是治理语义变更 | §8.3 | P3 相位 | §4.11 奠基性权衡：需 GN-004 + 人类；给出保守退路（N 小时心跳，增长有界） |
| **SF-4** | 4 个「已闭合」锚点在新写入闸门下会被 `escalate` | 推断：`produce_write_before_decision` 对 `claimed=已闭合` 且无近期锚点域肯定裁决 ⇒ `direction=diverge`、`tier=T1`、`supported=False` ⇒ `escalate`（`:709-767`）。这 4 个 ref 的 recent 事件里无锚点域裁决（实测 0） | 锚点重写路径（非 B7） | 【推断，未实测重写】若成立，意味着「历史已闭合锚点无法被重新写回已闭合」，需接线或豁免规则 |
| **SF-5** | 时间戳不可作序 | 30µs 逆序 + 混合格式（§3.4-F1） | 任何水位/排序设计 | 仅登记；D1 已用 `(off,seq)` 规避 |

> SF-1/SF-2 是本文与 D2/D3 融合时**必须保留的内核**：任何「性能修复 + 12 条继续每趟落账」的组合，都只是把正反馈的速率交给调度器决定。

---

## 9. 性能模型

### 9.1 常数（全部实测，本机 Windows / CPython）

| 常数 | 值 | 来源 |
|---|---|---|
| `c_parse` 每行解析+偏移 | 8.3 µs | 10,107 行 0.084 s【实证】 |
| `c_fold` 每行折叠（含 SQL upsert） | ≈ 3 µs（Tier-0）；≈ 34 µs（Tier-1 1M 点含 gen） | 0.09 s / 10k【实证】；35.4 s / 1M【实证】 |
| `c_stat` 每锚点 stat | 5.8 µs（86 个 0.5 ms） | 【实证】 |
| `c_hash` 每锚点读+json+sha256 | 181 µs（86 个 15.6 ms） | 【实证】 |
| `c_qref` 每 ref 主键查 | 11.6 µs（86 个 1.0 ms） | 【实证】 |
| `c_emit` 每条注记 append（含 commit） | 70 µs（100 次 7 ms） | 【实证】 |
| `c_tail` 每新增行追赶 | 8.3 µs | 同 `c_parse` |

### 9.2 公式

```
S_cold(N)        = N × (c_parse + c_fold)                    # 冷建
S_cold_tier1(N)  = N × (c_parse + c_fold_fat)                # 含 ev 表 + 索引
S_trip(A, ΔN, E) = A×c_stat + D×c_hash + ΔN×c_tail + A×c_qref + E×c_emit
                   D = 变更锚点数（稳态 0），E = 状态转移数（稳态 0）
ρ                = λ × S_trip,  λ = 1/80 s
```

### 9.3 三档规模（A=86，λ=1/80s）

| N（账本行） | 现状 S | 冷建 Tier-0 | 冷建 Tier-1 | 热单趟 S_trip | ρ（现状→D1） | D1 单核占用 |
|---|---|---|---|---|---|---|
| 10,107 | 803.7 s | **0.09 s** | 0.10 s | **≈ 2 ms** | 10.05 → **2.5e-5** | 0.0025% |
| 100,000 | ≈ 7,950 s（外推 9.345×9.9） | **0.85 s** | 1.07 s | **≈ 2 ms** | 99 → 2.5e-5 | 0.0025% |
| 1,000,000 | ≈ 79,500 s（≈22 h） | **8.4 s** | 35.4 s | **≈ 2 ms** | 994 → 2.5e-5 | 0.0025% |

> 现状列按 `S = 86 × N × 0.925 ms`（D2 口径，0.925 ms/行/锚点）外推，比 `9.345 s @10,107` 略保守；两口径差异来自 jsonschema 行的文本长度分布。

**三档的结论不同**：
- **10k（今天）**：D1 让「13 分钟/趟」变成「可忽略」，ready-queue 消失。
- **100k（≈ 2 个月后）**：不做 D1，「单遍扫描」也要 0.84 s/trip ⇒ ρ 仍 OK 但每趟抖动 0.8 s；做 D1 仍是 2 ms。
- **1M（≈ 1–2 年后）**：不做 D1，任何「每趟全量」方案都必死（8.4 s/trip ⇒ ρ=0.105，且预算中止永远触发）。**D1 是唯一在 1M 下仍然 O(1) 的读路径**。

### 9.4 锚点规模（N=10k 固定，λ=1/80s）

| A | refresh_anchors | 读 reconcile | 单趟 | ρ | 单核占用 |
|---|---|---|---|---|---|
| 86 | 0.5 ms | 1.0 ms | **1.6–2 ms** | 2.5e-5 | 0.0025% |
| 1,000 | 5.8 ms | 12 ms | **18 ms** | 2.2e-4 | 0.023% |
| 10,000 | 58 ms | 116 ms | **174 ms** | 2.2e-3 | 0.22% |

到 `S_trip = 80 s`（ρ=1）需要 **A ≈ 4.6×10⁶ 个锚点**（每锚点 17.4 µs）。相对今天 86 个，余量 **≈5.3×10⁴ 倍（4.7 个数量级）**。⇒ 锚点数量在本设计的生命周期内不是瓶颈；瓶颈只在冷建。

### 9.5 λ = 1/s 的极端情形（压力参考）

A=86/1,000/10,000 时 ρ = 0.002 / 0.018 / 0.17，均无压力。对比现状（S=803.7 s）：λ=1/s ⇒ ρ=803.7，**队列每秒涨 803 趟**——这是审计正本「后半夜无人操作仍每 8–13 分钟一趟」的另一面（实际 λ 因 step 稀疏更低，但 ρ 仍 >1，永不排空）。

### 9.6 冷/热分离

冷（首次/损坏/账本替换/schema 变更）：O(N)，**永不在桥进程内跑**（子进程 + 无窗 + deadline 300 s）。热：O(A)，与 N 无关。中间态（索引落后追赶）：O(ΔN)，分块 250 ms。⇒ 「账本变大」不再线性拖慢对账，只线性拖慢一次性重建——把**时间维度的问题**换成**空间维度的问题**（多存 0.2–40 MB）。

---

## 10. 测试计划（只设计，不执行）

### 10.1 通道 A：机械化测试

**A-1 等价性（最高优先，红先证）**

| ID | 用例 | 判据 |
|---|---|---|
| EQ-1 | 用真实账本（10,107 行）+ 真实 `.anchors`（86 个）跑读模型 vs 旧 `reconcile_anchors` | 5 个语义字段（`anchor_status/projected_status/consistent/has_governance_record/human_intervention`）**逐字段相等**；`logged_event_id` 只比「是否发射」不比 id，且**按相位声明**：P2 相位必须相等；P3 相位第 2 趟起新路径必然少发，属预期差异（不是判据失败） |
| EQ-2 | 对全部 960 个 ref 比对 `fold` 反推的 `events` 集合与 `ledger.replay(ref)` | 集合相等 + `(ts,seq)` 序相等 |
| EQ-3 | `support_mask` vs `_governance_record_supports` 在随机事件集上比对 | 随机 10 万组（含 legacy source、非锚点域、非肯定性裁决、`deny`/`HARD_BLOCK`）零不一致 |
| EQ-4 | `submission:xxx` ref | 两侧均 `projected=不可判定, supports=False` |
| EQ-5 | 尾部 30µs 逆序样本（真实行 2080/2081） | `gn004_last` 选择与旧实现一致 |

**A-2 幂等与崩溃（红先证）**

| ID | 用例 | 判据 |
|---|---|---|
| ID-1 | 同一段字节折叠 2 次 | `ref_fold` 位相同（除 `n_events`） |
| ID-2 | 冷建 → 增量维护（同一批事件）→ 冷建 | 两次 `reconcile` 表**逐行相等** |
| ID-3 | 在 fold 事务的每个 SQL 边界注入 `os._exit(1)`（参数化 6 个点）→ 重开 | 无重复 ev 行；重算结论与注入前相等；账本字节数不变 |
| ID-4 | 在「账本 append 后、span 写前」注入退出 → 重开 | 启动修复回填 span；后续 100 趟 append = 0 |
| ID-5 | 注记 100 趟 | 第 2 趟起 `append` 调用次数 = 0（用 spy 断言） |

**A-3 恢复/降级（三值）**

| ID | 用例 | 判据 |
|---|---|---|
| RC-1 | 账本截断到 50%（模拟替换） | 检测 `size < watermark_off` → 重建；重建后结论 == 用截断后文件冷建的结论；`integrity` 有 `ledger_replaced` |
| RC-2 | 账本被换成同长度不同内容 | 首 4KB 哈希不匹配 → 重建 |
| RC-3 | db 二进制内翻一个字节 | `integrity_check` 失败 → 归档 + 重建；**不得**返回空结论 |
| RC-4 | 索引超前（手改 `watermark_off`） | 判「超前」；重建；不返回错误结论 |
| RC-5 | 锚点文件写半截（并发写模拟） | `parsed_ok=0`；不产生转移注记；`integrity` 一条（重复 100 次仍一条） |
| RC-6 | 尾部半行 | 不入水位；下次补齐后结论与完整写入一致 |
| RC-7 | CRLF 行（真实 7 行） | 字节水位累加 == `os.path.getsize`（5,042,539） |

**A-4 并发**

| ID | 用例 | 判据 |
|---|---|---|
| CC-1 | 1 写线程 + 2 读线程 × 1,000 次 | 零 `database is locked`；读侧永远看到完整快照（不出现「一半 ref 有新结论一半没有」） |
| CC-2 | 2 个写者竞争 | 一方成功、一方降级为只读；不出现交叉写坏 |
| CC-3 | 读连接持有期间账本 append | 结论基于固定水位（可复算） |

**A-5 性能（合成 + 真实）**

| ID | 用例 | 判据 |
|---|---|---|
| PF-1 | 10k/100k/1M 合成账本冷建 Tier-0 | p95 ≤ 0.15 s / 1.2 s / 12 s |
| PF-2 | 热单趟（A=86，ΔN=0） | p95 ≤ **5 ms**（目标 2 ms） |
| PF-3 | 热单趟（A=1,000） | p95 ≤ 40 ms |
| PF-4 | 100 次连续 submit（若 D2 未落地） | 每次 service time ≤ 5 ms；总 CPU ≤ 0.5 s（**不断言被合并**——合并归 D2） |
| PF-5 | 追赶 1,000 行 | ≤ 20 ms；分块不超 250 ms |
| PF-6 | 负载敏感标注 | 所有 PF 断言旁注「负载敏感；单文件/隔离复跑 ≥2 次取 p95」 |

**A-6 红先证（纪律）**

每个新判据必须两跑：RED = 故意错断言（如把 `support_mask` 位序写反、把水位 `off` 减 1），必须 `AssertionError`；GREEN = 正确断言通过。任一不成立 ⇒ 判据无区分力，不得用于判绿。

### 10.2 通道 B：机械活测（只设计，不执行）

**触发路径**：复用 `test_reports/` 既有 CDP 9333 探针（§4.13 手册），向 dev 实例注入一条真实 prompt 驱动一个回合 → 产生 `session.next.step.ended`；不改产品、不启停共享桥（在 SI 私面或人类授权窗口执行）。

| ID | 判据（机判） | 器械自检（必附，否则「当前不可判定」） |
|---|---|---|
| LV-1 | 一个 step.ended 后 30 s 内，`bridge.log` 出现**恰好一轮** 86 条（或去重后 0 条不一致）对账记录 | reload/注入类：确认注入内容在核侧可检索（消息 id/role） |
| LV-2 | 该窗口内桥进程 CPU 峰值 < 20%，且 30 s 内回落 < 5% | 进程类：PID/端口 owner 与预期一致（9333+N / 本实例口） |
| LV-3 | 两趟之间账本字节增量 = 0（第二趟起）；用 `size` 前后差判 | 文件类：`os.stat` 的 `ino` 未变（证明确实是同一文件、确实读过） |
| LV-4 | `/healthz` p95 < 50 ms（对账窗口内 10 次采样） | HTTP 类：采样计数 > 0（不能 0 样本判绿） |
| LV-5 | 读模型 `reconcile` 表行数 = 86；`watermark_seq` 增加量与账本行增量一致 | 数据类：直接查 db 断言 `count(*)`/`watermark` 已推进（观测动作发生性） |
| LV-6 | 第 12 条热 ref 的 `annotation_span.count_observed` 递增而 `count_ledger` 不变 | 证明「去了重复、没丢观测」 |

**顺序纪律**：先 RED（故意断言「账本增量为 0」而实际跑旧路径 —— 期望失败），再 GREEN。仅 UI 点选不算通过（§4.13）。

---

## 11. 风险、工程量与边界

### 11.1 WP 拆分（人日，含测试与文档）

| WP | 内容 | 依赖 | 人日 |
|---|---|---|---|
| **WP-1** fold 核心（编码 / 半格 / policy_version 内省） | 表 + 折叠 + 等价测试 EQ-1/EQ-2/EQ-3 | — | 2.5 |
| **WP-2** 锚点侧（stat-gate / 解析守卫 / content_hash） | `anchor` 表 + RC-5 | WP-1 | 1.0 |
| **WP-3** 冷建 + 子进程 + 原子替换 | `cold_build` CLI + RC-1/2/3/4 + 分块 | WP-1 | 1.5 |
| **WP-4** 结论记忆化 + dirty + 读面 API | `reconcile` 表 + PF-2/3 | WP-1/2 | 1.5 |
| **WP-5** 注记转移语义 + span + 启动修复 | `annotation_span` + ID-4/ID-5 + 7.2 折叠 | WP-4 | 1.5 |
| **WP-6** 通道 A 全套（红先证 + 崩溃注入） | ID/RC/CC/PF | WP-1..5 | 2.0 |
| **WP-7** 迁移 P0–P3 脚本 + 影子对比 + runbook | 相位门禁 | WP-6 | 1.0 |
| **WP-8** 通道 B 设计与执行（受窗口限制） | 探针复用 | WP-7 | 0.5 |
| **合计** | | | **11.5 人日** |

**降级实现 WP-0B**（若 SQLite 被否决）：fold.json + reconcile.json + watermark.json 三文件原子替换，约 2.5 人日替代 WP-1/3/4，总工程量 ≈ 8 人日，但丢事务性（两阶段换名），且 1k 锚点时每趟整表重写 ~6 ms。

### 11.2 风险表

| 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|
| 注记去重被人类否决（SF-3） | 中 | 正反馈继续（12/趟 = 1,464 行/天） | P2 与 P3 解耦：性能先行；心跳退路（N 小时 1 条，增长有界且可算） |
| SQLite 引入新依赖（modules/ 现零使用） | 中 | 审查争议、打包/权限问题 | stdlib；单文件；有 WP-0B 退路；不引入 ORM/触发器 |
| Windows `os.replace` 冲突 | 高（发生）/低（影响） | 重建延后 | 捕获 + `pending_rebuild` + 旧 db 继续服务 |
| 索引损坏导致假绿 | 低 | 高（治理信任） | `integrity_check` + 三值降级 + 灰测影子对比 24h |
| `policy_version` 内省漏项（有人改常量但被漏检） | 中 | 静默用旧语义 | 内省覆盖**所有**谓词常量 + 单测断言「常量集合快照」；CI 级红先证 |
| 锚点撕裂写被误判为状态变更 | 中 | 假注记 | `parsed_ok` 守卫 + RC-5 |
| 冷建期间桥不可用/无结论 | 中 | B7 暂时空转 | 尾部扫描降级（正确但慢）+ `index_state=building` 显式暴露 |
| 实现者把「可重建」与「可观测」混表 | 中 | I6 失效 | 表级强制：`telemetry` 独立；review checklist |

### 11.3 与 D2 / D3 的边界（我解决什么、解决不了什么）

**我解决**：

1. 单趟 `S` 从 803.7 s 降到 ~2 ms（4.3×10⁵），且与 N 解耦；
2. 结论**跨重启**存活（桥 respawn 后不必重算）；
3. 冷启动成本工程化（Tier-0/Tier-1 分离、子进程、分块、可恢复）；
4. 锚点侧脏判定与撕裂写守卫；
5. 把 SF-1/SF-2 的语义空转**变成显式 `reason_code`**（可被 D2/D3/人类使用，但不由我裁决）；
6. 为 `produce_write_before_decision`（`u2:721`）提供同一份 fold，**顺手消掉锚点写入时的第二次全量回放**（实测同一条 `replay` 路径；此点审计正本未计入）。

**我不解决**：

1. **触发合并 / 背压 / 队列上限 / 进程隔离** → D2。D1 只让 `S` 变小；λ 仍由核驱动。
2. **注记发射策略的最终裁决**（是否允许「不每趟落账」）→ 人类 + GN-004（SF-3）。D1 提供机制（`emit_or_fold`）与退路。
3. **GN-004 恒 None 的接线** → 治理语义。D1 只保留 `gn004_*` 字段位，接线后自动生效。
4. **字节级完整性 / 段哈希 / 篡改检测** → D3。D1 的 `head_prefix_sha256` 只做「替换检测」，不是完整性证明。
5. **12 条已知形态的最终定性** → 人类（SF-1/SF-2）。
6. **日志轮转 699 MB** → 独立议题（审计正本 §6 选项 B-6）。

### 11.4 融合时必须保留的内核（给 D2/D3 的接口要求）

| # | 内核 | 对 D2 的含义 | 对 D3 的含义 |
|---|---|---|---|
| K1 | **fold 是半格**（幂等/可交换） | 允许任意重跑/跳跑/乱序 | 段可任意切分/重放 |
| K2 | **结论是 `(ref, per-ref seq, anchor_hash, policy_version)` 的纯函数** | 幂等重算是安全的；可安全丢弃中间趟 | 段合并/重组不改变结论 |
| K3 | **水位是 `(file_id, committed_bytes, seq)`，不是时间戳** | 崩溃补偿的游标准确 | manifest 的 `committed_bytes` 可直接复用 |
| K4 | **「可复算」与「只观测」物理分离** | 指标可丢，结论不可丢 | 快照可重建，遥测不可 |
| K5 | **注记发射 = 状态转移（先账本、后 span）** | 有界且可逆；`N(L)` 恢复有据 | 事件流不再是「轮询日志」，段统计更稳 |
| K6 | **空 ref 与 66 个无事件 ref 必须显式区分「空洞一致」** | 否则 D2 的滞后/健康指标会误读 | 否则 D3 的段统计会把「无事件」当「已覆盖」 |

**建议的收敛拓扑**（三方共存）：
- D3 拥有字节前缀与哈希 → 产出 `(committed_bytes, head_hash)`；
- D1 拥有持久 fold + 结论记忆（Tier-0），`watermark_off = D3.committed_bytes`，`head_prefix_sha256` 由 D3 的 manifest 提供；
- D2 拥有 worker 进程与触发/预算 → 每次 tick 调 `D1.reconcile_once()`，`S ≈ 2 ms`，因此 D2 的「合并/预算」从**救命机制**降级为**保险机制**（仍应保留，防未来 A 暴涨）。

**若只有 D3 没有 D1**：每次重启与每个 worker 都要重建 fold（10k 尚可 0.08 s，1M 8.4 s），且结论仍需每趟重算（`F` 是 O(1) per ref，但 86 次调用 × 每趟）；可接受但是「每次都付」。
**若只有 D1 没有 D3**：D1 靠 `(dev,ino,size,mtime)` + 首 4KB 哈希做替换检测，无法发现「同长度内容篡改」；可以跑，但完整性弱一档。

---

## 12. 附录

### 12.1 复算命令（只读）

```powershell
# A) 账本规模 / CRLF / 行数
python -c "raw=open(r'modules\模块1_治理事件日志\data\events.jsonl','rb').read(); print(len(raw), raw.count(b'\r\n'), raw.count(b'\n'))"
# 期望: 5042539 7 10107

# B) 单次全量 jsonschema vs 仅 json.loads
python -c "import json,jsonschema,time; s=json.load(open(r'public\schema\governance_event_log.schema.json',encoding='utf-8')); p=r'modules\模块1_治理事件日志\data\events.jsonl'; t=time.perf_counter(); n=0
for line in open(p,encoding='utf-8'):
    if line.strip(): jsonschema.validate(json.loads(line),schema=s); n+=1
print('jsonschema', n, round(time.perf_counter()-t,3))"
# 期望: 10107 约 9.3 s；同循环去掉 validate 约 0.08 s（放大 ≈112–118×）

# C) 锚点状态 × 是否有账本事件，并同时判 12 条热锚点的「无锚点域 / 无审查结论」（SF-1/SF-2 判定表）
python -c "import json,collections,os; P=r'modules\模块1_治理事件日志\data\events.jsonl'; A=r'.anchors'
rev=collections.defaultdict(list)
[rev[o['checkpoint_ref']].append(o) for o in map(json.loads, open(P,encoding='utf-8'))]
ids=[json.load(open(os.path.join(A,n),encoding='utf-8')) for n in os.listdir(A) if n.endswith('.json')]
print(collections.Counter((o['status'], bool(rev.get(o['id']))) for o in ids))
concl={e['checkpoint_ref'] for v in rev.values() for e in v if e['event_type']=='审查_结论'}
hot=[o['id'] for o in ids if o['status']!='当前不可判定']
print('hot',len(hot),'intersect_concl',len(set(hot)&concl),
      'anchor_domain',sum(1 for r in hot for e in rev.get(r,[]) if '【锚点域】' in e.get('rationale','')))"
# 期望（Counter）: {('当前不可判定',False):66, ('当前不可判定',True):8, ('未闭合',True):8, ('已闭合',True):4}
#       hot 12 intersect_concl 0 anchor_domain 0

# D) 6,486 冗余注记与 12 个 ref（每 ref 条数）
python -c "import json,collections; P=r'modules\模块1_治理事件日志\data\events.jsonl'; HI='锚点变更检测：无对应事件流操作，疑似人类介入或外部变更'
c=collections.Counter(o['checkpoint_ref'] for o in map(json.loads, open(P,encoding='utf-8')) if HI in o.get('rationale',''))
print(sum(c.values()), len(c), sorted(c.values()))"
# 期望: 6486 12 [538,538,540,540,540,540,540,542,542,542,542,542]

# E) 锚点 mtime（stat-gate 依据；本轮实测全部 < 2026-10-22，即 7 天未变）
python -c "import os,datetime; A=r'.anchors'; m=sorted(os.path.getmtime(os.path.join(A,n)) for n in os.listdir(A) if n.endswith('.json')); print(datetime.datetime.fromtimestamp(m[0]), datetime.datetime.fromtimestamp(m[-1]))"
```

### 12.2 已否决替代（速查）

| 替代 | 否决理由 |
|---|---|
| 给事件加 `dedup_key` 字段 | 需 s0601；把派生信息升为权威信息（第二真相源） |
| 把注记写进 `.anchors` | 锚点写入权唯一属 Homura；污染状态源 |
| 用 timestamp 作水位 | 实测 30µs 逆序 + 混合格式（§3.4-F1） |
| 删除 6,486 条历史注记 | 禁止项（append-only）；且不可逆 |

> 前三档（只删 jsonschema / 只单遍扫描 / 只调度合并 / 只内存缓存）的数字对比见 §2.3。

### 12.3 术语

| 词 | 含义 |
|---|---|
| fold | per-ref 的最小充分统计量（半格，可幂等联结） |
| Tier-0 / Tier-1 | 只建 fold / 额外建逐事件偏移索引 |
| watermark | `(dev, ino, off, seq, size, mtime_ns)` 六元组；水位恒落在 `\n` 后 |
| memo | `reconcile` 表的结论记忆（键 = ref + per-ref seq + anchor hash + policy_version） |
| span | 一段连续同 `dedup_key` 的注记折叠记录 |

> 「空洞一致」「常数投影」两个术语见 §1.4；被否决替代见 §2.3（不再重复列表）。

---

## 13. 结语（不宣称闭合）

B7 今天付出的是「86 × 10,107 行 × 逐行 jsonschema」的重复劳动，而它真正需要的只是「每个 ref 的 9 个 bit + 最后一条审查结论 + 锚点内容哈希」。把这三样物化、增量维护、并让结论可跨重启命中，单趟从 **13.4 分钟** 掉到 **约 2 毫秒**，且与账本规模解耦。但性能修复不会让那 12 条「不一致」消失——源 B 今天是常数函数（SF-1），「接 GN-004 结论」也不解决（零交集，SF-2）；D1 的贡献是把「每趟烧 13 分钟并灌 12 行」变成「每趟 2 毫秒、灌 0 行，并把 12 条标成 `R-CONST-PROJECTION`」，定性交人类与 GN-004。

**本文不闭合**：无代码、无 live、无审查；闭合属主线程 + GN-004 + 人类。
