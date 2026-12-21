# D3 设计草稿：快照 + 内容寻址 / 分段 / Merkle 完整性

> **⚠️ 历史证据说明（2026-10-28 人类裁决后追加）**：本文为 **B7 裁决前的叶设计草稿**。文中的「人日 / 工作日 / 天 / 周」等数字仅为当时的历史估算，**已按人类 2026-10-28 裁决撤回，不得作为工程量基准或排期引用**；现行口径以 f37 四锚与 `.trae/documents/20261028_模块0_B7裁决与f37基线.md` 为准。正文不改写，保留证据可追溯。

> **叶身份**：B7-ARCH / D3 设计叶（快照 + 内容寻址/分段/Merkle 完整性派）。
> **范围**：只做分析与设计。**未实现代码、未启停进程、未跑 live、未修改产品代码 / `.anchors` / `public` / `.trae/rules` / `current-note.md`、未删除或截断任何日志**。唯一写操作 = 本文件。
> **不宣称闭合**：本文是设计输入，不是闭合声明；闭合属主线程 + GN-004 + 人类。
> **现状正本**：`test_reports/f27/r9/audit/BRIDGE_SPIN_AUDIT.md`（下称「审计正本」）；本文不重复其取证过程，只补做定点复核。
> **结论分级口径**：`【实证】`= 本次或审计正本已实测/源码可定位；`【推断】`= 由实证外推，未直测；`【不可判定】`= 缺证据，给出判定所需证据清单。

---

## 0. 一句话方案

**把 `events.jsonl` 当作「不可改写的字节流」，用**只读字节区间（段）+ 每段 SHA-256 + 侧车 manifest** 把「完整性」从「每趟读全量、逐行跑 jsonschema」搬到「写入时校验一次 + 封段时哈希一次 + 读时只验未验过的段」；再用 **per-consumer 字节水位 + per-ref 半格折叠（semilattice fold）** 把 B7 对账从 `O(锚点 × 账本行数)` 降到 `O(新增字节)`。**

关键点：**不需要回写、不需要重写、不需要给事件加字段、不需要改 `public/schema`**——段不是物理切分出来的新文件，而是**同一份 append-only 文件上的逻辑区间**；历史 10,107 行原封不动，旧账本仍可独立审计。

---

## 1. 不变量与威胁模型

### 1.1 现状实证基线（设计约束的来源）

| # | 事实 | 证据 |
|---|---|---|
| F1 | 账本 10,107 行 / 5,042,539 B；均行 498.9 B、p95 571 B | 【实证】本次只读统计 |
| F2 | `_replay` 打开整份文件、逐行 `json.loads` + **逐行 `jsonschema.validate`**，最后才按 `checkpoint_ref` 过滤 | 【实证】`u1_governance_ledger.py:160-198`（校验 `:183`、过滤 `:196`） |
| F3 | 单趟全量回放 9.345 s；仅 `json.loads` 0.079 s（**118×**） | 【实证】审计正本 §4 |
| F4 | 写侧**已**校验：`_append` 在落盘前调用 `_validate_event` | 【实证】`u1_governance_ledger.py:141`、`:78-102` |
| F5 | 写侧**无 fsync**：`open('a') → write → close`，只保证进 OS 页缓存 | 【实证】`u1_governance_ledger.py:147-148` |
| F6 | 960 个唯一 ref 中：686 个 ref ≤2 事件、20 个 >10 事件；**12 个 ref 各约 538–542 条**（合计 6,486 行，占 64% 体积）；另有 1,027 条空 ref 事件 | 【实证】本次只读统计 |
| F7 | 事件类型：`状态_标注` 7,788 / `permission_裁决` 2,261 / `审查_结论` 58；来源：`系统自动` 9,164 / `人类裁决` 506 / `规则引擎` 379 / `GN-004` 58 | 【实证】同上 |
| F8 | B7 对账对每个 ref 独立调 `replay` ⇒ `O(refs × lines)` | 【实证】`u2_upgrade_reconcile.py:392-479`（`:444` 循环、`:453`） |
| F9 | B7 必需的两个判定谓词只依赖「存在性」与「最后一条」 | 【实证】`:324-350`（support：source∈{人类裁决,规则引擎,GN-004} ∧ affirmative ∧ 锚点域 ∧ closure==状态）、`:289-306`（GN-004 结论取 `reversed(events)` 首条） |
| F10 | `.anchors/*.json` 写入**非原子**（`open(path,"w")` 直接截断重写） | 【实证】`u0_governance_consumer.py:483`（`_write_checkpoint_anchor`，`:417` 起） |
| F11 | 锚点读取单文件失败即静默跳过（`except → warning`） | 【实证】`u0_governance_consumer.py:2761-2774` |
| F12 | 账本 schema `additionalProperties:false` + 8 固定字段 | 【实证】`public/schema/governance_event_log.schema.json:8-18` |
| F13 | 桥与对账同进程；`_AsyncLogWriter` 无轮转（699MB / 6.87M 行） | 【实证】`u0_http_bridge.py:117`、`:3363-3404`、`:3418` |
| F14 | 接口存根只有 `append` / `replay` 两个方法 | 【实证】`public/interface_stub/U1_governance_ledger.pyi:34-50` |
| F15 | U2 冷重建已经在**鸭子类型**地探测可选扩展 `replay_all()` / `_DATA_FILE` | 【实证】`u2_state_projection.py:468-500`（`:479-482`） |

### 1.2 必须保持的不变量（I1–I8）

| 编号 | 不变量 | 谁在保证 |
|---|---|---|
| **I1** | 账本 append-only：**任何已落盘字节永不被改写/删除/截断**（含历史 10,107 行） | 本文设计的**硬约束**；段只是区间，不触发文件重写 |
| **I2** | 证据不丢：任何一条**曾经完整落盘**的事件，都必须在某处可被独立复核 | manifest 的 `lines`/`bytes` 守恒 + 隔离区（quarantine）记录 + 审计工具 |
| **I3** | 三值闭合状态不被降级为二值 | 与本文无关，不得因优化被顺手改 |
| **I4** | 读侧不得因「优化」而**假绿**：完整性故障必须可判定，不允许静默返回空/空列表冒充「无记录」 | 崩溃恢复三值（§5.4） |
| **I5** | **不加事件字段**：`public/schema` 不动（`additionalProperties:false`，F12） | 全部元数据落**侧车**；如需接口扩展走 s0601 MINOR |
| **I6** | 旧账本（无 manifest 时代）**必须能单独审计**：只给 `events.jsonl` 一个文件，也能证明其完整性与内容 | §6.3 离线审计工具（不依赖侧车也能给出「完整性=未知但内容可复算」的明确三值） |
| **I7** | 对账语义等价：`replay()` 的返回集合与排序、B7 的两谓词结论，与现状逐条一致 | §7 逐条论证 |
| **I8** | 单写者纪律可检测：若出现第二个写者，必须显式失败，而不是静默交叉写坏 | §5.1 写者锁 + 代际声明 |

### 1.3 威胁模型（防什么 / 不防什么）

| # | 威胁 | 防？ | 机制 | 处置 |
|---|---|---|---|---|
| T1 | **撕裂写**（崩溃时最后一行只有半行） | 部分防 | 段边界以「最后一个 `\n`」为准；`committed_bytes` 之外不进入任何段 | 撕裂尾部记入 `quarantine.torn_tail = {offset, bytes, sha256}`，读者跳过并告警；**文件不再后续拼接**（见 §5.4 C1） |
| T2 | **磁盘位翻转 / 扇区损坏** | 防 | 段级 SHA-256 不匹配 | fail-closed：该段隔离，引用它的 ref 结论降级为「当前不可判定」，并落**一条**（去重）完整性事件 |
| T3 | **人为改一行 / 插一行 / 删一行** | 防（manifest 未同时被改） | 段哈希变化 / `Σ段长 ≠ file_size` / `Σ行数 ≠ 行计数` | fail-closed，同 T2 |
| T4 | **篡改账本 + 同时重算 manifest** | **不防** | 无外部信任锚 | 诚实边界：本地哈希只能防「意外 + 局部恶意」。升级路径 = 把 `head_hash` 记入独立存储（note/锚点/git commit），但那仍不是密码学不可否认（§2.4.3） |
| T5 | **截断 / 回滚旧版本** | 防 | `manifest.file_size > 实际 file_size`，或 `head_hash` 不匹配 | fail-closed（可判定）；需人工 `--accept-rollback` 显式开新代并保留 `prior_head` |
| T6 | **并发写者**（多进程/多线程同时 append） | 防（检测层） | 写者锁文件（pid+start+generation）+ 单行解析完整性 | 运行期检测到第二写者 → 拒绝写并 loud；**多进程共写仍不支持**（§5.1） |
| T7 | **语义伪造**（格式合法但内容撒谎的事件） | **不防** | 属治理语义，不属完整性 | 归 GN-004 / 三族；本文只保证「这条事件确实被这样写过」 |
| T8 | **崩溃前未 fsync 导致的静默丢事件** | **不防** | 现状 `_append` 无 fsync（F5） | 边界声明：可证明「账本里没有」，不可证明「从未打算写」。是否加 fsync 是**独立取舍**（§10.3） |
| T9 | **时钟回拨**导致 `replay()` 的 timestamp 排序与文件序不一致 | 不改变现状 | fold 的「最后一条」以 `(timestamp, seq)` 为键，与 `reversed(sorted_by_ts)` 等价 | 语义等价优先于「更好」；不趁机改排序 |

### 1.4 一句话总结威胁边界

> **本文保证「字节没变过」与「变了能被发现」，不保证「写它的人说的是真话」，也不保证「它一定被写下来了」。**

---

## 2. 段格式与 manifest

### 2.1 核心洞察：段 = 只读字节区间，不是新文件

现状最大的诱惑是「把大文件切成小文件」。**这在本工程是被 I1 直接否决的**：切分 = 重写 = 改历史。

可行且更强的做法：**同一份 append-only 文件天然就是「不可变前缀 + 可变尾部」**。
任何时刻，字节区间 `[0, N)` 一旦写入就**永不再变**（append-only 的物理含义）。因此：

> **段 = 文件上的一个半开字节区间 `[start, end)`，外加一份「这个区间长什么样」的证明（长度、行数、SHA-256、首末事件锚）。**

文件不需要切、不需要搬、不需要改名。段是**描述**，不是**实体**。

### 2.2 段的定义与切分

```
Segment := {
  id           : "s<seq:06d>-<start:012d>-<len:09d>"   # 含内容寻址成分（start+len）
  seq          : 1..N            # 段序号（单调）
  start        : int             # 字节偏移（含）
  length       : int             # 字节长度
  lines        : int             # 完整行数
  sha256       : hex64           # sha256(bytes[start:start+length])
  first_line_no: int             # 全局行号（1-based）
  last_line_no : int
  first_ts     : ISO8601
  last_ts      : ISO8601
  first_event_id: uuid
  last_event_id : uuid
  schema_sha   : hex64           # 封段时所依据的 public/schema 文件哈希
  sealed_at    : ISO8601
  seal_reason  : "size"|"lines"|"age"|"shutdown"|"migrate"
}
```

**封段触发（先到先封）**：

| 触发 | 阈值（默认） | 理由 |
|---|---|---|
| 字节 | `4 MiB` | 单段哈希 ≈ 10–25 ms；尾部重哈希上界 |
| 行数 | `20,000` | 防「短行拖长段」 |
| 年龄 | `7 d` | 防「低流量时永远不封段」 |
| 干净关机 | — | 把尾部固化，减少下次重启的重算 |

**为什么不按「每轮对账」封段**：段数会爆炸（122 段/天），manifest 增长快，且每段只有 12 行（≈6 KB），调用开销反超收益。**段大小应当让「每段一次性成本」摊薄到可忽略**：4 MiB ≈ 8,388 行 ≈ 5.6 天（按今日 1,483 行/天，见审计正本 §2.3 相邻口径）。

**段与行的关系是严格的**：`Σ lines == 全部完整行数`，`Σ length + tail_length == file_size`。这两个等式是 §5.4 完整性判定的骨架。

### 2.3 manifest（唯一权威侧车）

放置：`modules/模块1_治理事件日志/data/ledger_manifest.json`（模块数据区，非 `public/`、非 `.anchors/`，符合 §4.1 可写边界）。

```jsonc
{
  "format": "eureka-ledger-manifest/1",
  "min_reader": "1.0",
  "ledger": {
    "path_rel": "events.jsonl",              // 相对 manifest 目录
    "uuid": "8f2c…",                         // 账本身份（首次建立时生成，永不改）
    "file_id": "vol:0x1a2b/inode:…",         // 设备+inode（Windows: file index）；不进哈希
    "generation": 17,                        // 每次 manifest 提交 +1
    "committed_bytes": 5042539,              // 已纳入段的字节（= 最后完整行的 \n 之后）
    "file_size_seen": 5042539,               // 上次提交时观察到的物理大小
    "head_hash": "sha256(bytes[0:committed_bytes])",   // 可选、O(全量) 但只在封段时算
    "sealed_head_hash": "……"                 // 所有 sealed 段串起来的链哈希（见 §2.4.2）
  },
  "writer": { "pid": 32028, "started_at": "…", "host": "…", "generation": 17 },
  "segments": [ { /* Segment */ }, … ],
  "quarantine": {
    "torn_tail":  { "offset": 5042500, "bytes": 39, "sha256": "…", "observed_at": "…" },
    "bad_lines":  [ { "line_no": 9001, "offset": 4_100_000, "reason": "json",
                      "sha256_of_line": "…" } ],
    "faulted_segments": [ { "id": "s000007-…", "reason": "hash_mismatch", "at": "…" } ]
  },
  "schema": { "path": "public/schema/governance_event_log.schema.json",
              "sha256": "…", "version": "1.0.0" },
  "updated_at": "…"
}
```

**写入协议**：`tmp` 文件 + `os.replace()`（与工程既有的 `atomic_write_json` 同法，见 `kernel_guardian.py:158-167`）。**永远不原地改**。保留最近 `K=5` 代（`ledger_manifest.json.1..5`）用于崩溃回退比较。

### 2.4 哈希算法与「要不要 Merkle / 要不要 per-event 链」

#### 2.4.1 段级 SHA-256 已覆盖的检测力

设攻击者**不能改 manifest**。则：
- 改任一字节 → 该段 `sha256` 变 → 检测。
- 插/删一行 → 该段 `length` 与 `lines` 变（`Σ` 守恒被破坏）→ 检测；即使 reflow 使 `Σ` 恰好不变，段内字节也变了 → `sha256` 变。
- 交换两行 / 重排 → 同上。
- 截断尾部 → `committed_bytes`/`file_size_seen` 不一致 → 检测。
⇒ **在「manifest 可信」这一前提下，段级 SHA-256 的检测力 = 逐字节全知**。逐行 hash 链**不增加任何检测力**。

#### 2.4.2 逐事件 `prev_hash` 链的唯一增量价值 + 为什么仍不做

`prev_hash` 额外能给的只有两件事：

1. **跨段顺序不可否认**（把段串成链）：用 **`sealed_head_hash` 串联**即可，无需进事件：
   `sealed_head_hash(n) = sha256(sealed_head_hash(n-1) ‖ segment[n].sha256)`。
   成本 O(段数)，且在 manifest 里，零事件字段。
2. **单事件的部分证明**（远程/归档后不读全段即可验证某一事件）：
   段只有 4 MiB，本地读段 ≈ 10 ms；**Merkle 的收益 = 省下 10 ms，代价 = 段内所有叶子哈希（≈8k × 32B）与实现复杂度**。
   ⇒ 本地单机场景 **ROI 为负**。

同时，加 `prev_hash`/`segment_id` 到事件上**必须走 s0601**（F12 `additionalProperties:false`），会带来：schema 版本跃迁、58 条历史 `审查_结论` 的读侧兼容、全部 U1 消费者的契约适配。**用侧车拿到同样的保证，却零契约变更**——这是本文最强的取舍。

#### 2.4.3 「密码学完整性」是否真的必要（诚实回答）

- **对 CPU 问题：不必要**。真正治 CPU 的是「不再每读一次跑 86 遍 jsonschema」（§8）。
- **对治理可信：必要但不充分**。U1 是「留痕脊梁」，读侧校验的**唯一真实价值**就是 T2/T3/T5。既然要保留这个价值，用哈希承接是**最便宜的正确做法**。
- **不充分之处必须写明**：manifest 与账本同盘同权限时，T4（同时篡改）不可防。**若治理要求「账本不可否认」，唯一正解是把 `head_hash` 周期性外锚**（写进 `.anchors` 的某条锚点 / 提交流程记录 / 人类签收记录），而这属于治理流程设计，不在本叶职权内——**本文只提供可外锚的 `head_hash` 与 `sealed_head_hash` 两个出口**。

#### 2.4.4 算法选择

`SHA-256`（`hashlib.sha256`）。理由：Go/Node/Python 全线可用、无第三方依赖、本机吞吐足够（4 MiB 单段 10–25 ms，见 §8.1）。**不用 MD5**（工程里 `content_fingerprint` 是 MD5，但那只是「内容指纹」，不作完整性证明）。

### 2.5 侧车布局（三件，权威性严格分级）

```
modules/模块1_治理事件日志/data/
├── events.jsonl                  # 唯一真相源（永不改）
├── ledger_manifest.json          # ← 权威：完整性 + 段表（原子替换，保留 5 代）
├── ledger_manifest.json.1..5     # 崩溃回退比较用
└── ledger_cache/                 # ← 全部派生，可随时删，删了只是变慢
    ├── snapshot.json             # per-ref fold + 它对应的 offset（§3.5）
    ├── watermarks.json           # 各消费者的 last_committed_bytes / segment seq
    └── index_inverted.json       # ref -> [segment_id…]（§3.3）
```

**分级铁律**：

| 文件 | 丢了会怎样 | 可以重建吗 |
|---|---|---|
| `events.jsonl` | 全部证据丢失 | **不能**（唯一真相源） |
| `ledger_manifest.json` | 完整性证明丢失，但可由账本 **重算**（重算不能区分「本来如此」与「被改过」⇒ 只能在**首次建立**时有意义） | 可重算，但**会丢失篡改检测的基线** |
| `ledger_cache/*` | 只是一次冷启动变慢（≤1 s @10k 行） | 可完全重建 |

⇒ **崩溃恢复只需要关心 manifest**；`ledger_cache/` 的任何损坏都退化为「重算」。

### 2.6 版本化

- `format`：`eureka-ledger-manifest/1`，**MAJOR 变更 = 读者拒绝**（fail-closed，不猜）。
- `min_reader`：读侧能力下限；例如未来若引入 `sealed_head_hash` 外锚校验，老读者仍可读（不校验），新读者必校验。
- `schema.sha256`：**封段时**记录。若当前 `public/schema` 哈希 ≠ 某段的 `schema_sha`，该段进入「schema 已漂移」状态（§7.1 的处置）。

---

## 3. 索引 / 水位 / 快照

### 3.1 三个坐标系与它们的关系

| 坐标 | 含义 | 单调？ | 用途 |
|---|---|---|---|
| **byte offset** | 文件字节偏移 | 是（append-only） | **水位主键**（判「读到哪」） |
| **line_no (seq)** | 全局行号 1..N | 是 | 守恒校验、行级定位、日志/证据引用 |
| **event id (uuid)** | 事件身份 | — | 证据引用、去重 |

水位**必须用 byte offset**（不是行号）：后续要按区间读，行号需要再扫一遍才能定位。行号只作校验与展示。

### 3.2 per-ref 折叠（fold）：为什么它是「半格」而不是「计数器」

B7 需要的两个谓词（F9）本质是：

```
support(ref, status) := ∃ e ∈ events(ref):
      source(e) ∈ {人类裁决, 规则引擎, GN-004}
   ∧ event_type(e) = permission_裁决 ∧ decision(e)=allow
     ∨ event_type(e)=审查_结论 ∧ decision(e) ∈ {通过, 警示放行}
   ∧ "【锚点域】" ∈ rationale(e)
   ∧ closure_status(e) = status
gn004_last(ref)     := argmax_{(ts,seq)} { e ∈ events(ref) : event_type=审查_结论 }
```

两者都是**单调联结**（存在性 = 布尔或；最后一条 = 按 `(ts,seq)` 取最大）。于是定义：

```python
Fold(ref) = {
  "n_events": int,                       # 仅供观测，不参与判定
  "first_ts", "last_ts", "last_id",
  "support": {                            # 稀疏集合：只有出现过的 pair 才存在
      ("人类裁决","已闭合"), ("规则引擎","未闭合"), ("GN-004","当前不可判定"), …
  },
  "gn004": None | { "decision": "...", "ts": "...", "seq": 1234, "id": "uuid" },
  "self_notes": { "count": 542, "last_ts": "..." }   # source=系统自动 的 状态_标注
}
```

**联结律（半格）**：

```
Fold₁ ⊔ Fold₂ = {
  n_events: n₁+n₂,                         # 可加，但不参与判定
  support : support₁ ∪ support₂,           # 幂等：重复应用同一事件不改变结果
  gn004   : max_by_(ts,seq)(gn004₁, gn004₂),
  self_notes: {count: …, last_ts: max(…)}
}
```

⇒ **同一事件被应用两次，判定结果不变**。这一条直接消灭了「崩溃后重放导致重复计数」的整类问题（§5.4），**不需要 event-id 去重集合**（1M 行时那个集合本身就是内存炸弹）。

### 3.3 倒排段表（`ref → [segment_id…]`）

- 封段时，扫描该段内的 `checkpoint_ref`，把 `ref → segment_id` 追加进 `index_inverted`（段不可变 ⇒ 该映射**只增不改**，天然幂等）。
- 用途：`replay(ref)` 只读「包含该 ref 的段」，**不再读全文件**。
- **诚实的局限**：12 个热 ref 出现在**每一个**段里（它们每轮都被追加一条），所以倒排对它们**零收益**。但热 ref 合计只有约 6,500 行 / 3.2 MB，`json.loads` 全解析 ≈ 50 ms，已经在可接受域。
- 倒排不参与 B7（B7 用 fold），所以它是「读 API 的正确性/延迟优化」，不是 CPU 主战场。

### 3.4 dirty 判定（「只读脏段」精确定义）

对某个消费者 `c` 和某个 ref `r`：

```
dirty_segments(c, r) = { s ∈ index[r] : s.seq > c.last_sealed_seq } ∪ { tail }
dirty(r)             = dirty_segments(c, r) ≠ ∅
                     ∨ fingerprint(anchor[r]) ≠ c.anchor_fp[r]
```

- 段是脏的 ⟺ 「我上次之后新封了段，且新段里有这个 ref」。
- 锚点指纹变脏 ⟺ 源 A 变了（`updated_at` + `content_fingerprint`；**注意 F10 非原子写 ⇒ 指纹必须配合「解析成功」才采用**，见 §6 风险）。

### 3.5 快照与水位的关系（一句话）

> **snapshot = fold(events[0 : watermark.offset))；watermark = 该 fold 覆盖到的字节边界。**

于是查询退化为：

```
state(r) = snapshot.fold[r] ⊔ fold(events[snapshot.offset : committed_bytes])[r]
```

`committed_bytes == snapshot.offset` 时（稳态）**增量部分为空，查询 = 一次字典查找**。

---

## 4. 算法

### 4.1 冷启动（首次为已有账本建立分段 + manifest）——离线、一次性

```
build(path):
  fsz = size(path)
  committed = last_newline_end(path)            # 尾半行 → quarantine.torn_tail
  offset = 0; seq = 1; chain = GENESIS
  while offset < committed:
      end = min(offset + SEG_BYTES, committed)  # 不切断行：回退到 ≤end 的最后一个 \n+1
      if end == offset: break                   # 单行 > SEG_BYTES 的极端情况：单独成段
      h = sha256(read(offset, end))
      lines = count(parse_ok(read(offset,end))) # 见下：解析失败 → quarantine 或 abort
      seg = Segment(seq, offset, end-offset, lines, h, …)
      chain = sha256(chain ‖ h)
      append(manifest.segments, seg); offset = end; seq += 1
  manifest.committed_bytes = committed
  manifest.sealed_head_hash = chain
  atomic_write(manifest)                        # tmp + os.replace
  rebuild_cache()                               # fold 全量一次（§4.2 末）
```

**首次建立的三值出口**（关键：不假装成功）：

| 情况 | 处置 |
|---|---|
| 全部行 `json.loads` 成功且通过 schema | `manifest.status = "verified"`（一次性付 9.3 s，离线做） |
| 有行 JSON 非法 | 记入 `quarantine.bad_lines`，`status = "verified_with_quarantine"`，**报告人类**；不删行 |
| 有行 JSON 合法但不合 schema | **默认 abort**（这可能是历史 schema 漂移，也可能是篡改）；需人类裁决走 `--allow-schema-drift`，并把该段标 `schema_drifted` |
| 尾部半行 | 记 `torn_tail`，`status = "verified_with_torn_tail"` |

> **为什么首次必须跑 schema**：因为这是**唯一一次**能确认「历史字节确实符合当时的契约」的机会；之后只靠哈希（§7.1）。

### 4.2 增量追加（封段成本 ≈ 0）

`_append` 在写盘成功之后（**不是之前**）追加：

```python
with _LOCK:                                   # 见 §5.1
    f.write(line_bytes)                       # 现有逻辑（u1:147-148）
    _tail_hasher.update(line_bytes)           # ← 新增：增量 sha256
    _tail_bytes += len(line_bytes); _tail_lines += 1
    if _tail_bytes >= SEG_BYTES or _tail_lines >= SEG_LINES:
        seg = seal_tail()                     # finalize() → digest，零重读
        manifest.segments.append(seg)
        manifest.committed_bytes += seg.length
        atomic_write(manifest)
```

- **增量哈希**让「封段」从「重读 4 MiB」变成「`hasher.hexdigest()`」，成本 ≈ 0。
- 崩溃后内存中的 hasher 状态丢失 ⇒ 重启时按「从最后一个 sealed 边界读到 `committed_bytes`」重算，**上界 = 一个段（4 MiB ≈ 10–25 ms）**。
- **顺序很重要**：必须先 `write` 成功再 `update` 哈希。反了就会把「没写进去的字节」算进哈希 → 永久性哈希漂移。

### 4.3 增量校验（verify-once）

```python
def verify_once(seg):
    if _verified_in_this_process.get(seg.id): return OK         # 进程内缓存
    if seg.sha256 != sha256(read(seg.start, seg.length)): return FAULT
    _verified_in_this_process[seg.id] = True
    return OK
```

- **每个段在一个进程生命周期内最多哈希一次**；冷段（已封且未变）在稳态下**完全不读**。
- 跨进程重启后第一次会重验全部段——`4 MiB × 125 段 = 500 MiB` @1M 行 ≈ 1.3 s（400 MB/s），**启动窗口内一次性**，可接受；若不可接受，可做「按需验证」（只验本次要读的段）。
- **可选的「免验」快路径**：若 `(file_id, file_size, mtime_ns)` 与 manifest 记录一致，说明「文件没被别人动过」——这是**启发式**，只能**加速**，不能替代哈希；`EUREKA_LEDGER_PARANOID=1` 时禁用。

### 4.4 只读脏段扫描（B7 主路径）

```python
def scan(consumer):
    m = read_manifest()
    ensure_same_file(m)                       # file_id / uuid 不符 → INVALIDATE_ALL
    end = last_newline_end(m)                 # = m.committed_bytes
    if end < consumer.offset: return ROLLBACK_DETECTED
    if end == consumer.offset: return NOTHING_NEW          # 稳态：O(1)
    # 只读增量字节 —— 不碰任何已 sealed 的字节
    chunk = read(consumer.offset, end)
    for s in segments_overlapping(consumer.offset, end):
        if s.sealed: verify_once(s)           # 新封段：验一次
    events = parse_lines(chunk)               # 但只 parse 增量
    return events, end
```

**四点必须写死**：

1. 快照 `end` **在读取前取一次**，处理完才推进 `offset = end`；读取期间新增的字节属于下一轮（不可能漏）。
2. 若 `parse_lines` 遇到非法行：**不得跳过继续**（那是 T3/T1 的未记录状态）→ `FAULT`（`quarantine.bad_lines` 里已登记的行除外）。
3. `consumer.offset` 不是「锚点水位」，而是**消费者水位**；不同消费者（B7 / 冷重建 / U0 读回）各持一份，互不影响。
4. **不调用 `replay()`**：B7 走 `fold`，不物化事件列表。

### 4.5 结论计算（B7 的等价改写）

现状（`u2_upgrade_reconcile.py:444-469`）：

```
for ref in refs:
    events = replay(ref)                       # O(全账本) × 86
    projected = evaluate_closure({id:ref}, _extract(events))
    supports  = any(support predicate)
    if anchor_status != projected and not supports: 落一条 状态_标注
```

D3 改写：

```
snap = load_snapshot()                         # {fold[ref], offset}
for ref in refs:
    if not dirty(ref, snap.offset): 
        result[ref] = snap.result[ref]         # 完全命中缓存
        continue
    fold = snap.fold[ref] ⊔ fold_of(new_bytes)[ref]
    projected = evaluate_closure({id:ref}, fold.gn004_conclusion())
    supports  = (anchor_status, "…") ∈ fold.support   # 谓词等价（§7.2 证明）
    …
    snap.result[ref] = result[ref]
```

- **复杂度**：稳态 = `O(锚点数)` 次字典查找（86 次）≈ **微秒级**。
- **正确性锚**：`fold.support` 与 `_governance_record_supports` 的逐条映射见 §7.2；`fold.gn004` 与 `_extract_gn004_conclusion` 的等价见 §7.4（**注意：现状恒 None，fold 也不得擅自改语义**）。

### 4.6 注记判重与摘要折叠（正反馈的结构性切断）

现状的正反馈链（审计正本 §2.3）：

```
每轮追加 12 条 状态_标注
   → 下一轮 replay 读到更多行
   → 更慢
   → 但结论不变（因为 source=系统自动 不计入 support，:334-348）
   → 于是再追加 12 条
```

D3 提供的是**判据材料**，不是判据本身：

```python
Fold(ref)["self_notes"] = {count, last_ts}     # 自己写过的注记
# 可选判据（由 D2 裁决，不是 D3 默认开）：
should_write_note(ref) = (fold_last_ts(ref) ≠ snap.last_noted_fold_ts[ref])
```

- **D3 只保证**：判定所需的「该 ref 的实质状态是否变过」可以在 O(1) 内回答（`support` 集合 + `gn004` + `last_ts` 的联合摘要）。
- **D3 不决定**：`系统自动` 的注记是否算「实质状态变化」。**这是治理语义**（`self_notes` 与 `support` 分离存放，就是为了把这个决定权留给 D2，而不是偷偷埋进 fold）。

> **重要**：即使**完全不做**去重，D3 也已经把 CPU 问题解决（因为「贵」的是 replay，不是 append）。去重解决的是**账本增长**与 **`+12/轮` 的噪声**。两个问题必须分开记账，不能互相冒充。

### 4.7 `replay()` 的等价实现（接口不变，语义不变）

```
replay(ref):
    ensure_manifest_verified()                 # 段哈希校验（verify-once）
    segs = index[ref]                          # 空 → 抛 CheckpointNotFoundError
    events = [ parse(l) for s in segs for l in read_segment(s) if ref_of(l)==ref ]
    if not events: raise CheckpointNotFoundError
    return sorted(events, key=ts)              # 与现状 :202 一致
```

- **接口存根不动**（F14）：`replay` 签名与异常语义不变 ⇒ **不触发契约变更**。
- `quarantine.bad_lines` 中被登记的行**跳过**（这是唯一的行为差异，且只对「已登记并已告警」的行生效；§7.5 列为显式不等价项）。
- 性能：热 ref ≈ 3.2 MB 读 + 6.5k 行 parse ≈ 50 ms（对比今天 9.3 s）。

---

## 5. 并发与崩溃恢复

### 5.1 单写者纪律（可检测，不是靠自觉）

现状：账本只被桥进程写（`u0_http_bridge.py:760/3313` 把同一 `u1_governance_ledger` 注入 U3/U5/U6；同进程内多线程也可能同时 append）。`_append` 用 `open('a')` 每写一行开关一次文件，**无跨线程锁、无跨进程锁**（F5、`u1:147`）。

设计（最小可行）：

```
writer_lock = data/.writer.lock   # JSON: {pid, started_at, host, generation}
acquire():
    if exists and pid alive and host==self: 拒绝（或复用，若同进程）
    if exists and pid dead: 接管，generation += 1，manifest.writer 同步更新
    write own
append():
    with _THREAD_LOCK:            # 进程内串行
        f.write(...) ; hasher.update(...) ; maybe_seal()
```

- **跨进程共写 = 不支持**，且**可检测**：`manifest.writer.pid` 与 `file_id` 双校验；发现第二写者 → 拒绝写 + loud（而不是交叉写坏）。
- 工程现实里 `start_dev.py` 用 `EUREKA_LEDGER_PATH` 让不同实例各写各的账本（`u1:31`），所以「多进程共写同一文件」本来就是配置违规；本设计只是让它**立刻可见**。

### 5.2 段切换的原子性

段切换 = 三步，**任何一步之间崩溃都必须可恢复**：

```
1) 内存中 finalize tail hasher → (digest, length, lines)      [无副作用]
2) 追加 manifest.segments（内存）
3) atomic_write(manifest)   → tmp + os.replace                 [唯一提交点]
```

- 提交点**只有一个**：`os.replace`。之前崩溃 ⇒ manifest 仍是旧代，文件多了字节 ⇒ 下次按旧 `committed_bytes` 重算尾段（幂等）。
- 之后崩溃 ⇒ manifest 已是新代，账本未变 ⇒ 无需动作。
- **不存在「段写在半截」**：段是描述，不是文件。

### 5.3 manifest 提交协议的不变式

```
I-M1: manifest.committed_bytes ≤ file_size
I-M2: Σ seg.length == committed_bytes
I-M3: Σ seg.lines == lines_in(committed_bytes)
I-M4: seg[i].start + seg[i].length == seg[i+1].start      (无缝且无重叠)
I-M5: manifest.ledger.uuid == uuid_persisted_in_manifest_only   (文件本身不带 uuid)
I-M6: sealed_head_hash == fold_chain(segments)
```

每次读 manifest 都先断言 I-M1..I-M4（O(段数) = 125 @1M 行，微秒级）。**违反任一 ⇒ fail-closed**。

> I-M5 的诚实边界：账本文件里没有 uuid（不能加字段），所以「文件被整体替换成另一份账本」**无法从文件本身检测**。检测手段只能是「`file_id` 变了 + `file_size` 不匹配 + 哈希不匹配」——一个**精心构造**的替换（同大小、同前缀、改尾部）在 manifest 未同步改的情况下仍会被哈希抓到；manifest 同步改则归 T4（不防）。

### 5.4 崩溃点矩阵（三值，必须逐项给出口）

| # | 崩溃点 | 可检测？ | 处置 | 三值 |
|---|---|---|---|---|
| C1 | `write()` 写了半行就崩（尾部无 `\n`） | 是（末尾无换行） | 记 `quarantine.torn_tail`；`committed_bytes` 停在最后完整行；**后续 append 前必须先补一个 `\n` 把半行封成一条「已登记坏行」，否则新行会与残行粘连** | `已闭合（降级）`：该半行**永远不可解析**，但被记录、被审计工具列出；不删不改 |
| C2 | `write()` 成功、`hasher.update` 前崩 | 是（重算尾哈希与内存无关） | 重启后按 `committed_bytes` 重算尾段 | `已闭合` |
| C3 | manifest 写好 tmp、`os.replace` 前崩 | 是（tmp 残留；manifest 仍是旧代） | 丢弃 tmp，按旧代重算尾段 | `已闭合` |
| C4 | `os.replace` 后、`snapshot` 更新前崩 | 是（snapshot.offset < manifest.committed_bytes） | snapshot 视为过期，从 `snapshot.offset` 增量重放 | `已闭合`（fold 幂等，§3.2） |
| C5 | `snapshot` 写到一半（非原子） | 是（JSON 解析失败） | **删缓存重建**（cache 可弃） | `已闭合` |
| C6 | 账本被截断（`file_size < manifest.committed_bytes`） | 是 | **fail-closed**：拒绝出结论；落一条（去重）完整性事件；要求人类 `--accept-rollback` 显式开新代（保留 `prior_head`） | `未闭合`（阻断） |
| C7 | 段哈希不匹配 | 是 | 该段 `faulted_segments`，引用它的 ref 结论 = `当前不可判定`，loud | `未闭合`（阻断，局部） |
| C8 | manifest 丢失/损坏 | 是（文件在、manifest 没了） | **不得静默重建**：重建会丢失篡改基线。默认 fail-closed，需人类 `--rebuild-manifest`（并在 manifest 里记 `rebuild_reason`） | `当前不可判定` |
| C9 | 第二个写者 | 是（writer 锁） | 拒绝写入 + loud；本进程降级为只读消费者 | `未闭合` |

**总口径**：**完整性类故障（C6/C7/C8）一律 fail-closed；缓存类故障（C4/C5）一律可继续**。绝不允许「哈希不对但继续返回结论」——那会制造比 CPU 自旋严重得多的问题（假绿）。

### 5.5 失败降级（当 D3 不可用时的退路）

| 场景 | 降级 |
|---|---|
| 无法建立 manifest（权限/磁盘） | 退回现状 `replay()`（慢但正确），**显式 WARN**，并在 `last_rebuild_status()` 同款状态口暴露「未启用分段完整性」 |
| 段故障且人类要求继续 | **只允许**以「降级模式」返回结论，且每条结论附 `integrity="degraded"`；**B7 不得据此落任何「人类介入」注记**（否则就是用损坏的数据污染账本） |

---

## 6. 迁移（对 10,107 行历史账本）

### 6.1 「只读分段 + 侧车 manifest」

1. **只读**扫描 `events.jsonl`（`open(..., 'rb')`，绝不 `'a'`/`'w'`），计算 8 个段（4 MiB × 1 + 尾段）的哈希与行数。
2. 一次性 schema 校验（9.3 s，离线，**在桥进程外执行**——见 §8.2 的 GIL 理由）。
3. 写 `ledger_manifest.json`（原子）+ 建 `ledger_cache/`。
4. **零字节写入账本**（可用文件 mtime + size + `head_hash` 前后对比作证据）。
5. 迁移脚本必须 `--dry-run` 默认，输出「将写入哪些侧车文件」的清单。

### 6.2 影子期（shadow）

```
阶段 S0（只读影子）：桥仍然走现状 replay；另起一个「影子消费者」按 D3 路径算结论。
   判据：对全部 86 个 ref，两侧 ReconcileResult 逐字段相等（anchor/projected/consistent/
         has_governance_record/human_intervention）。**不一致即阻断，不允许放行**。
阶段 S1（D3 主路 + 现状对照）：D3 出结论，现状路径仍在旁路跑一次用于对账（成本可接受，
   因为此时账本还小；一旦账本 > 50k 行，对照降为抽样）。
阶段 S2（D3 唯一）：删掉旁路，保留 `EUREKA_LEDGER_LEGACY_REPLAY=1` 逃逸开关。
```

- 影子期**必须覆盖**：追加一条新事件后、封段瞬间、以及一次**受控重启**后的第一轮。
- 回滚：**删 `ledger_cache/` + 置 `EUREKA_LEDGER_SEGMENTS=0`**，立即回到现状路径；manifest 可留着（无害）。**回滚不需要碰账本**——这是「侧车化」的最大好处。

### 6.3 旧账本独立审计工具（`tools/ledger_audit.py`，设计）

必须能**只给一个 `events.jsonl`** 就工作（无 manifest 也能给出明确三值）：

```
ledger_audit.py <path> [--manifest M] [--revalidate-schema] [--json]

输出：
  content:
    lines, bytes, first_ts, last_ts, unique_refs, event_type/source 分布
    sha256(bytes[0:committed])        ← 任何人都能复算的「内容摘要」
  integrity:
    with manifest  → verified | hash_mismatch(seg=…) | truncated | ahead_of_file | unknown
    without manifest → "unverifiable"（明确说：无基线，只能证明「现在的字节是什么」，
                                    不能证明「它一直如此」）
  quarantine:
    torn_tail / bad_lines / faulted_segments（逐条列出 offset 与 hash）
  head:  head_hash + sealed_head_hash + 段链（供外锚/人工签收）
```

- **`--revalidate-schema` 是慢路径**（≈0.92 ms/行），只用于「schema 变更后」或「怀疑历史漂移」。
- 工具必须**只读**：`open(...,'rb')`，并在退出码上区分 `0=ok / 3=integrity_fault / 4=unverifiable`（可被机械判据消费）。

### 6.4 归档 / 压缩（冷段）

- **不删、不截断、不压缩原文件**（压缩即改写，违反 I1）。
- 「冷段归档」= **复制**到备份目录（`data/archive/<date>/events.snapshot-<head8>.jsonl`），原文件保留；manifest 记录 `backup_refs`。
- **墓碑（tombstone）不是删除**：`faulted_segments` / `bad_lines` 就是墓碑——**记录「这里有洞」比填洞更重要**。
- 恢复：从备份复制回**新文件名**（不是覆盖原文件），新账本 `uuid` 不同 ⇒ 所有水位/缓存失效 ⇒ 重算。绝不做「拿备份覆盖现账本」。

---

## 7. 语义等价论证

### 7.1 「读侧全量校验降级为段校验」是否等价

**结论：在三个前置条件成立时等价；否则不等价，且必须显式降级。**

| 前置 | 内容 | 若违反 |
|---|---|---|
| **P1 写侧校验仍在** | `_append → _validate_event`（`u1:141`）**不可移除** | 新写入可能不合契约，且无人知晓 |
| **P2 历史已一次性校验** | 迁移时对 10,107 行跑一次 schema（§4.1） | 历史行的合规性变成「假设」 |
| **P3 schema 漂移可触发重验** | manifest 记 `schema_sha`；当前 schema 哈希变了 ⇒ 对该段重跑一次 schema（或标 `schema_drifted`） | 契约收紧后，旧行可能**本就不合规**，而哈希无法发现 |

**等价性的精确表述**：

> 现状读侧 `jsonschema.validate` 的**唯一**功能是「发现这一行不是合法治理事件」。它**不是**业务判定（业务判定在 U2）。
> D3 把这个功能拆成两半：**「字节是否变过」→ 哈希**（每次读都验，O(段数)）；**「字节是否曾经合规」→ 封段时/迁移时一次性验**（每个字节一生只验一次）。
> ⇒ **检测能力等价（在 P1–P3 下），成本从 `O(行数) × 读取次数` 变为 `O(行数) × 1 + O(段数) × 读取次数`。**

**不等价的精确位置**（必须承认，不能糊过去）：

1. **幂等重验**：现状每次读都重验，所以「有人改了磁盘上一个字节」在**下一次读**就被发现。D3 若启用 `(file_id,size,mtime)` 免验快路径，理论上存在「mtime 被回拨到原值」的攻击窗口。⇒ **默认关闭免验**，只在显式 env 打开，且打开时把 `integrity="heuristic"` 写进结论。
2. **schema 收紧的时点**：现状在 schema 变更后的第一次读就会炸；D3 只在下一次「封段/schema 哈希变化检测」时炸。⇒ 把 `schema.sha256` 检查放进**每次读 manifest** 的路径（O(1)），把这个窗口压到零。
3. **已登记坏行的跳过**：现状 `replay` 遇坏行**抛 `ReplayError`**（`u1:176-189`）；D3 对 `quarantine.bad_lines` 里的行**跳过**。⇒ 这是**行为差异**，只在「已登记且已 loud」时生效（§7.5）。

### 7.2 fold ↔ 两谓词的逐条等价

| 现状代码 | fold 字段 | 等价说明 |
|---|---|---|
| `_SUPPORTING_SOURCES`（`:342`） | `support` 的键只允许 3 个 source | 构造 fold 时过滤 |
| `_LEGACY_SOURCE_ALIASES`（`gn004→GN-004`） | 构造 fold 时**先做 alias 归一** | 若漏做 ⇒ 历史 9 条（代码注释语）旧事件失去支撑 ⇒ **不等价** |
| `_event_affirmative`（`permission_裁决/allow`、`审查_结论/通过|警示放行`） | 只为这两类事件写 `support` | 其余 event_type 一律不写 |
| `_is_anchor_domain`（rationale 含「【锚点域】」） | 同上 | 关键词必须**逐字一致**（含全角括号） |
| `closure_status == anchor_status`（`:348`） | `support` 存 `(source, closure)` 对 | 查询时做集合成员判断 |
| `reversed(events)` 取最后一条 `审查_结论`（`:300-306`） | `gn004 = max_by_(ts,seq)` | **必须用 timestamp 主序**，与 `replay` 的 `sorted(key=ts)`（`:202`）一致 |

**等价性证明骨架**（可在测试里机械化）：

```
∀ ref, ∀ 事件前缀 P:
    fold(P) 计算出的 (supports(s), gn004) == 现状 replay(P) 计算出的同值
```
用「逐事件增量 join 后与全量重算比较」做差分测试（§9.1 A3）。

### 7.3 「证据不丢」与「曾提出过」

- **字节层面**：I1 + `Σ` 守恒 + 哈希 ⇒ 没有任何一个字符被丢弃。`torn_tail` / `bad_lines` 是**登记在案**的洞。
- **语义层面（「曾提出过」）**：今天 `replay(ref)` 返回该 ref 的**全部**历史事件，包括 542 条重复注记。D3 的 `replay()` **保持返回全部**（§4.7）；只有 B7 的**判定路径**用 fold 折叠。⇒ **「曾提出过」在原始账本与 `replay()` 上都完整保留；被折叠的只是「判定时不必再看第 542 次」**。
- **审计层面**：`ledger_audit.py` 能列出每个 ref 的完整事件数（`--per-ref`），且与 manifest 的 `lines` 守恒对账。

### 7.4 GN-004 恒 `None` 的处置（**必须不动**）

`_extract_gn004_conclusion` 恒返回 `None`（`:289-306`，函数体只有 `debug` 日志 + `return None`）。
- **D3 不得"顺手修好"**：一旦 fold 开始返回真实结论，`_projected_status` 会从「恒当前不可判定」变成「按结论」，**86 个锚点的对账结论会整体翻转**（74 个「一致」的可能变成「不一致」）。
- **D3 的正确做法**：fold **如实保存** `gn004`（有就存），但 `gn004_conclusion()` 在 `EUREKA_GN004_CONCLUSION_ENABLED=0`（默认）时**仍返回 `None`**。这样：
  - 语义与今天**逐位一致**；
  - 数据已就位，未来 D1/D2 接线时**不需要重建索引**（只是把开关打开）。
- **判定**：`GN-004 接线` 属于 **D1/D2 的治理语义变更**，不在 D3 职权内。D3 只提供「已折叠好的输入」。

### 7.5 残留不等价清单（明确登记，不粉饰）

| # | 不等价点 | 影响 | 处置 |
|---|---|---|---|
| N1 | `quarantine.bad_lines` 中的行被跳过（现状抛 `ReplayError`） | 从「整次回放失败」变为「局部降级」 | 仅对已登记+已 loud 的行生效；`EUREKA_LEDGER_STRICT=1` 时恢复抛错 |
| N2 | 免验快路径（默认关闭） | 篡改检测窗口 | 默认关闭；开启时结论标 `integrity=heuristic` |
| N3 | 首次迁移的 schema 校验是**一次性历史快照** | 之后新增行只靠写侧校验 | P1 不变；schema 变更触发重验（P3） |
| N4 | `replay()` 的读路径变为「按段读」 | 若倒排索引损坏 ⇒ 可能漏段 | 倒排是缓存；每次 `replay` 用「段表 ∩ 倒排」并断言 `Σ` 守恒；索引损坏 ⇒ 重建 |
| N5 | 排序键仍是 timestamp | 时钟回拨时顺序「不对」 | **保持现状**，不趁机改（改了才是不等价） |

---

## 8. 性能模型

### 8.1 成本分解（全部基于实测常数）

| 常数 | 值 | 来源 |
|---|---|---|
| `c_schema`（jsonschema/行） | **0.925 ms** | 9.345 s / 10,107 行【实证】 |
| `c_json`（json.loads/行） | **7.8 µs** | 0.079 s / 10,107 行【实证】 |
| `c_sha`（SHA-256） | ≈ **2.5 µs / KB**（≈400 MB/s，保守）【推断：按 hashlib 常见量级取保守值，需实测标定】 |
| `c_read`（页缓存命中读） | ≈ **0.2 µs / KB**【推断】 |
| 现状每轮 | `86 × lines × c_schema` | 审计正本 §4 |

**关键比例**：`c_schema / c_json = 118×`。所以**第一刀（读侧去掉 jsonschema）就拿到 118×**；D3 在此之上再拿「不读不变字节」。

### 8.2 三档规模（86 锚点恒定；每轮新增 12 条事件）

| 规模 | 字节 | **现状/轮** | **D3-v1**（封段校验一次 + 单趟全解析） | **D3-v2**（水位 + fold 增量） |
|---|---|---|---|---|
| **10k 行**（今日） | 5.0 MB | **803.7 s**（13.4 min） | 哈希 12 ms + 解析 79 ms ≈ **0.09 s** | **2–5 ms** |
| **100k 行** | 50 MB | **8,037 s**（2.23 h） | 哈希 125 ms + 解析 0.79 s ≈ **0.92 s** | **3–6 ms** |
| **1M 行** | 500 MB | **80,367 s**（22.3 h） | 哈希 1.25 s + 解析 7.9 s ≈ **9.15 s** ⚠️ + RSS 峰值 ~500 MB | **5–15 ms** |

**CPU 占比**（单核）：

| 规模 | 现状 @13min/轮 | 现状 @80s/轮 | v1 @80s/轮 | v2 @80s/轮 |
|---|---|---|---|---|
| 10k | 103% ❌ | 100% ❌ | 0.11% ✅ | 0.005% ✅ |
| 100k | 1029% ❌❌ | 100% ❌ | 1.1% ✅ | 0.007% ✅ |
| 1M | 10290% ❌❌❌ | 100% ❌ | **11.4% ⚠️**（且 9 s 内持续持 GIL） | 0.02% ✅ |

> **推论（必须写清）**：**v1 在 100k 行以内已足够；1M 行必须 v2**。也就是「水位/fold 不是锦上添花，而是规模上界的必要条件」。

### 8.3 冷 / 热分离

| 层 | 内容 | 稳态成本 |
|---|---|---|
| **冷** | 已封段 | **0**（进程内 verify-once 缓存；跨进程重启一次性全验） |
| **温** | 未封尾段 | 每次判定的增量哈希（≈0，增量 hasher） |
| **热** | 本轮新增 12 行 | 每行 `c_json` + fold join ≈ 0.1 ms |
| **冷启动** | 首次建 manifest / 重启后首验 | 10k: ~0.1 s；100k: ~1 s；1M: ~10 s（**必须在桥进程外或启动窗口内**） |

**GIL 警告**：`json.loads` 与 `jsonschema` 都是纯 Python，**不释放 GIL**。所以：
- 封段**不要**在桥进程里做全段重读；**增量 hasher** 的意义正在于此。
- 迁移/重建必须离线（独立进程），不得在桥进程内跑 9 s 循环（否则就是重演今天的事故形态）。

### 8.4 **只做 D3 能否根治 CPU？**（必须量化回答）

**分两层回答**：

1. **能根治「每轮 800 s」这个量级**：D3-v1 在 10k 行把 13.4 min 压到 0.09 s（**约 8,900×**），因为成本主项 `c_schema` 从「每轮 86 次全量」变成「一生一次」。
2. **不能单独根治「O(行数)」这件事**：v1 每轮仍要 `json.loads` 全量。10k 行无感（79 ms），**1M 行就是 7.9 s/轮 + 500 MB RSS**，在 80 s/轮的触发率下回到 11% CPU 并有内存尖峰。
3. **⇒ 必须与「水位 + fold」结合**，而这两者是 **D3 的自然延伸，不是外借**：
   - 段的存在 ⇒ 「从哪个字节开始是新的」有唯一正确答案（字节偏移）；
   - 段不可变 ⇒ 「已读部分永不需要重读」是**结构性保证**而非约定；
   - fold 是半格 ⇒ 崩溃重放安全，不需要 event-id 集合；
   - 换个角度说：**没有分段的 watermark 是"猜"；有分段的 watermark 是"证明"**。

**一句话**：**D3 的 v1 已经把事故销掉（10k 行 0.09 s/轮）；v2 是为 100k–1M 预留的天花板，且 v2 完全建立在 v1 的段语义之上。**

---

## 9. 测试计划（只设计，不执行）

> 纪律：通道 A（过饱和机械化）+ 通道 B（机械活测，MDLT）**双通道全绿**才进人类活测。**每条新判据必须先红后绿**（RED = 故意断言错的期望，必须 `AssertionError`；GREEN = 正向）。**器械自检**：报告结论前先证明「观测动作确实发生」。

### 9.1 通道 A：合成 + 故障注入（每条都含红先证）

| ID | 用例 | 判据（可复算） | 红先证做法 |
|---|---|---|---|
| **A1** | 合成 10k / 100k / 1M 行账本，建 manifest | `Σseg.length == file_size`；`Σseg.lines == lines`；每段 `sha256` 复算相等 | 故意把某段 `length` 改 +1 → 必须 `AssertionError` |
| **A2** | 增量追加 12 条后 `scan()` | 只读字节数 == 新增字节数（用 monkeypatch 计数 `read`） | 断言 `read_bytes == 0`（应为 12 行字节）→ 必红 |
| **A3** | **fold ↔ 现状差分**：对全部 ref，比较 `fold` 结论与 `replay+evaluate_closure` | 逐字段相等（含 `support` 集合、`gn004`） | 故意漏做 `gn004→GN-004` alias → 必红（历史 9 条事件） |
| **A4** | 幂等：同一事件应用两次 | `fold ⊔ fold == fold`（半格律） | 用计数型 fold 跑 → 必红（证明为什么必须半格） |
| **A5** | **段撕裂注入**：写 `b'{"id":"x"'`（无换行）后建 manifest | `torn_tail` 被登记；`committed_bytes` 不含残行；**下一次 append 不产生粘连坏行** | 断言 `torn_tail is None` → 必红 |
| **A6** | **哈希篡改注入**：改段内 1 字节 | `verify_once` 返回 `FAULT`；对应 ref 结论 = `当前不可判定`；**不返回空列表冒充「无记录」** | 断言 `FAULT == OK` → 必红 |
| **A7** | **截断注入**：`truncate(file_size - 100)` | C6 fail-closed；审计工具退出码 3 | 断言 `rows == 0`（应 raise）→ 必红 |
| **A8** | **manifest 超前**：手工把 `committed_bytes` +1000 | I-M1/I-M2 断言失败 → fail-closed | 断言 `ok` → 必红 |
| **A9** | **崩溃点注入**（参数化 C1–C5）：在 `os.replace` 前后各插一次 `SIGKILL` 等价物（子进程自杀） | 重启后：账本字节**逐字节不变**（哈希对比）；manifest 处于旧代或新代之一，无中间态 | 断言"账本 mtime 变了" → 必红（证明没有回写） |
| **A10** | **并发 append**：4 线程 × 1,000 条 | 全部行可解析、无粘连；`lines == 4000`；manifest 守恒成立 | 去掉锁跑 → 必红（验证锁真的在起作用） |
| **A11** | **双写者检测**：伪造 writer.lock（另一 pid） | 启动时拒绝写 + loud | 断言 `acquired == True` → 必红 |
| **A12** | **不改历史**：迁移前后对 `events.jsonl` 做 `(size, mtime, sha256)` 三元对比 | 三者**完全相等** | 断言 `sha256 != before` → 必红（证明「迁移真的没写账本」） |
| **A13** | `replay()` 等价：随机 200 个 ref，比较现状与 D3 的返回（集合+顺序） | 逐条相等 | 故意丢一段 → 必红 |
| **A14** | 首次 schema 校验失败路径 | JSON 合法但合 schema 违规的行 → **abort**（默认），除非 `--allow-schema-drift` | 断言"静默通过" → 必红 |

**性能判据（负载敏感，需标注）**：
- 10k 行、86 锚点、稳态：单轮 `p95 < 50 ms`（v1）/ `< 10 ms`（v2）；**连续 3 次隔离复跑**取中位（避免负载噪声误判）。
- 1M 行：v2 单轮 `p95 < 50 ms`；RSS 增量 `< 32 MB`。
- 红先证：把阈值设成 `0 ms` → 必红。

### 9.2 通道 B：机械活测判据草案（只设计，不执行）

| 项 | 设计 |
|---|---|
| **触发路径** | 复用 `test_reports/` 既有探针：CDP 9333+offset 注入一条真实提示词 → 产生 `session.next.step.ended` → 桥提交 `reconcile_all`。**不新建装置**，只加观测点。 |
| **判据 B1（主）** | 注入后 0–5 min 内：桥进程 CPU **峰值 < 30% 单核**，且 5 min 内回落到 < 5%；`bridge.log` 中 checkpoint 行**不再 6–13 s 一条**。 |
| **判据 B2（账本）** | 同一轮内账本新增行数 = `12`（现状）→ **`0 或 1`**（需 D2 去重；D3 单独上线时为 12，可接受）——**D3 单独上线时该判据不设红，改为记录**。 |
| **判据 B3（结论等价）** | 对 86 个锚点，D3 与 legacy 路径的 `ReconcileResult` 逐字段相等（影子期）。 |
| **判据 B4（完整性）** | 活测期间把 `ledger_cache/` 整个删掉 → 下一轮自动重建且结论不变（证明缓存可弃）。 |
| **器械自检** | ① `timeOrigin`/`nav_type` 证明真的是同一实例；② 桥 PID 与端口 owner 匹配（IPv4/IPv6 双栈全 owner 去重，**禁 `Select -First 1`**）；③ 注入内容在核侧可检索；④ 判据锚点 `querySelector` 命中数 > 0。**任一项不成立 ⇒ 只能报「当前不可判定」**。 |
| **已知陷阱规避** | §4.13 索引 ①–⑥ 全部适用（尤其⑤「主进程 bundle 不热加载」⇒ 改 collector/orchestrator **必须重启 dev**；本文只改 U1/U2，属主进程 bundle）。 |

---

## 10. 风险、工程量、与 D1/D2 的边界

### 10.1 工程量（**[推断]**，按 1 人熟练工程师计）

| WP | 内容 | 人日 | 可并行 |
|---|---|---|---|
| **WP1** | manifest 结构 + 段封段 + 增量哈希 + 原子提交 + 崩溃恢复（§2/§4.2/§5） | 2.5–3.5 | — |
| **WP2** | 水位 + fold 半格 + 增量扫描 + 结论改写（§3/§4.4/§4.5） | 2.5–3 | 与 WP1 后半并行 |
| **WP3** | 迁移（离线）+ `ledger_audit.py` + 影子对账器（§6） | 2 | 依赖 WP1 |
| **WP4** | 通道 A 全部 14 例 + 红先证 + 性能标定（§9.1） | 2.5–3.5 | 与 WP1/WP2 并行（可先写失败用例） |
| **WP5** | 通道 B 判据接线（只设计 + 探针接入，**执行需人类授权**） | 1–1.5 | 依赖 WP1–WP4 |
| **合计** | | **10.5–13.5 人日** | 关键路径 ≈ 6–7 人日 |

### 10.2 与 D1 / D2 的边界（按「功能面」表述，避免归类歧义）

> 任务书口径未给出 D1/D2 的精确定义。以下按**功能面**切割；若主线程的 D1/D2 归类与此不同，映射关系仍然成立（只是标签需对齐）。

| 面 | 谁解决 | 具体 |
|---|---|---|
| **读路径「每行都跑 jsonschema」** | **D3 主张拥有** | 迁移到「写侧一次 + 封段一次 + 哈希」 |
| **「每 ref 全量扫描」→「单趟分桶」** | **D1（读路径）** | D3 提供段/水位，使「单趟」变成「只读增量」；**D3 不实现分桶本身** |
| **触发合并 / 背压 / 队列上限** | **D2（触发侧）** | D3 明确**不做**：`_RECONCILE_EXECUTOR` 的 coalescing 与 D3 正交 |
| **注记去重（+12/轮）** | **D2（写入侧）** | D3 只提供 `self_notes` / `fold 摘要` 作为判据材料，**不决定判据** |
| **GN-004 接线** | **D1/D2（治理语义）** | D3 只存 `gn004`，开关默认关（§7.4） |
| **日志轮转（699 MB）** | **不在 D3** | 但「归档不删除」的形态可直接借用本设计的侧车思路（manifest + 只读归档副本） |
| **锚点写入非原子（F10）** | **D1/D2 或独立小修** | D3 **强依赖**它：源 A 撕裂 ⇒ 指纹不可信 ⇒ B7 误判。建议 `tmp + os.replace`（既有 `atomic_write_json` 可复用） |

### 10.3 主要风险

| 风险 | 等级 | 缓解 |
|---|---|---|
| 迁移时误写账本 | **高** | `--dry-run` 默认 + A12（三元对比）+ 只读打开 |
| fold 与现状语义漂移 | **高** | A3 差分（全 ref）+ A4 半格律 + 影子期 B3 |
| 免验快路径引入假绿 | 中 | 默认关闭；开启时标 `integrity=heuristic` |
| 封段哈希在桥进程内造成 GIL 尖峰 | 中 | 增量 hasher（零重读）；重启重算 ≤4 MiB |
| manifest 与账本同权限（T4 不防） | **中（诚实登记）** | 外锚 `head_hash`（治理流程）；本文只提供出口 |
| 1M 行时 `replay(热 ref)` 仍需 ~50 ms | 低 | 可接受；B7 不走 `replay` |
| 加 fsync 的取舍 | 低（需人类裁决） | 现状无 fsync（F5）；D3 不擅自加（会显著拖慢 append）。**建议**：仅对「封段边界前最后一条」fsync，或交由 D2 的批量策略决定 |

### 10.4 我解决什么 / 我解决不了什么（一句话清单）

**解决**：
- 每轮 `O(锚点 × 行数 × jsonschema)` 的算力放大器（→ 0.09 s/轮 @10k）；
- 读侧完整性从「反复校验」升级为「一次性证明 + 每次哈希」；
- 历史账本零改写前提下的可审计性；
- 为「只读增量」提供结构保证（而不是约定）。

**不解决**：
- `+12 条/轮` 的写入正反馈（D2）；
- `step.ended` 无合并的提交风暴（D2）；
- `_extract_gn004_conclusion` 恒 `None`（D1/D2 的治理语义）；
- 699 MB 日志无轮转（独立问题）；
- 锚点写非原子（F10，需独立小修）；
- 「manifest 与账本同时被篡改」的不可否认性（需外锚，属治理流程）。

---

## 11. 真实语义分叉（需主线程 / GN-004 / 人类裁决的清单）

| # | 分叉 | 选项 A | 选项 B | **本叶立场** | 裁决者 |
|---|---|---|---|---|---|
| **F-A** | **读侧全量校验能否降级为段校验？** | **能**（写侧一次 + 封段一次 + 哈希；P1–P3 成立） | 不能（必须每次读都验） | **A**，但保留 `EUREKA_LEDGER_STRICT=1` 恢复现状行为 | GN-004 + 人类（触及留痕脊梁） |
| **F-B** | 历史坏行/半行的处置 | 登记 quarantine 并跳过（可继续） | 出现即 fail-closed 全线阻断 | **尾半行 = 登记+跳过；中段坏行 = fail-closed** | GN-004 |
| **F-C** | 是否给事件加 `prev_hash` / `segment_id` | 加（走 s0601，per-event 链） | **不加**（侧车段级 SHA-256 + 段链） | **B**：段级已覆盖全部检测力，且零契约变更 | 人类（若选 A 必须 s0601） |
| **F-D** | `replay()` 遇已登记坏行 | 跳过并告警 | 抛 `ReplayError`（现状） | **A（默认）+ strict 开关**——**这是与现状真实不等价的一处，必须显式批准** | GN-004 |
| **F-E** | GN-004 结论是否随 fold 一起上线 | 一起上（结论整体翻转） | **不上**（fold 存而不用，默认关） | **B**（D3 不做治理语义） | D1/D2 |
| **F-F** | 账本是否轮转（单文件 forever vs 按时间/大小开新文件） | **单文件 + 段区间**（本文） | 轮转 + 账本链 | **A 现在，B 预留**（manifest 的 `segments` 结构可平滑扩展为 `files[]`） | 人类（若选 B 需 U1 接口扩展 + s0601 MINOR） |
| **F-G** | 是否加 fsync | 不加（现状） | 封段边界 fsync | 本叶不裁；**建议 D2 与批量策略一起决定** | 人类 |
| **F-H** | B7 是否用「实质变化」做判重门（从而跳过 12 个热 ref） | 用（CPU 再降、写入停） | 不用（每轮全算，D3 已够快） | **不用**——D3 不擅自改变 B7 的评估覆盖（那是治理语义） | D2 |

> **F-A 与 F-D 是本叶最需要裁决的两条**：F-A 决定「读侧防线的形态」，F-D 决定「坏行时是炸还是降级」。二者都**直接影响 U1 作为留痕脊梁的可信度**，不能由实现叶自行拍板。

---

## 12. 附：可复算命令（只读）

```powershell
# 1) 账本形状（行数/字节/行长方差）
python -c "import statistics; p=r'D:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl'; s=[len(l) for l in open(p,'rb')]; print(len(s), sum(s), round(statistics.mean(s),1))"

# 2) ref 分布（验证 12 个热 ref 占 64%）
python -c "import json,collections; p=r'D:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl'; c=collections.Counter(json.loads(l).get('checkpoint_ref') for l in open(p,encoding='utf-8') if l.strip()); print(len(c)); print(c.most_common(6))"

# 3) 单趟回放成本分解（jsonschema vs json）
python -c "import json,time,jsonschema; s=json.load(open(r'D:\eureka_agent\public\schema\governance_event_log.schema.json',encoding='utf-8')); p=r'D:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl'; t=time.perf_counter(); n=0
for l in open(p,encoding='utf-8'):
    if l.strip(): jsonschema.validate(json.loads(l), s); n+=1
print(n, round(time.perf_counter()-t,3))"

# 4) 尾部是否撕裂（应为 b'\n'）
python -c "p=r'D:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl'; f=open(p,'rb'); f.seek(-1,2); print(repr(f.read()))"

# 5) 锚点写入非原子的证据（应命中 :483 open(path,'w')）
Select-String -Path "D:\eureka_agent\modules\模块0_核适配层\u0_governance_consumer.py" -Pattern 'open\(path, "w"'
```

---

## 13. 本文结论摘要（给主线程）

1. **方案**：账本字节流按 4 MiB 切「逻辑段」（不切文件）→ 段级 SHA-256 + 侧车 manifest（原子替换、可外锚）→ per-consumer 字节水位 + per-ref 半格 fold ⇒ B7 每轮从「86 × 全量重放」变为「读增量 + 字典查找」。
2. **不需要**改 `public/schema`（`additionalProperties:false` 不动）、**不需要**给事件加字段、**不需要**回写历史。
3. **性能**：10k 行 803.7 s → **0.09 s（v1）/ 2–5 ms（v2）**；100k 行 2.23 h → 0.92 s / 3–6 ms；1M 行 22.3 h → 9.15 s ⚠️ / **5–15 ms（必须 v2）**。
4. **D3 单独能销事故（v1 @10k），但不能销 1M 规模的 O(行数）**——水位 + fold 是 D3 的自然延伸（段不可变 ⇒ 水位可证明）。
5. **不解决**：`+12/轮` 的写入正反馈、提交风暴、GN-004 恒 None、699 MB 日志、锚点写非原子——分属 D2 / D1 / 独立小修。
6. **两处真实语义分叉必须裁决**：**F-A**（读侧全量校验能否降级）与 **F-D**（已登记坏行是跳过还是抛错）。
7. **诚实的完整性边界**：段级 SHA-256 在「manifest 可信」前提下等价于逐字节全知；per-event 链 / Merkle **不增加**本地检测力，**不做**；manifest 与账本同权限被同时篡改（T4）**不防**，需外锚（治理流程）。
