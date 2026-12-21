> 归属：M4-a
> 证据等级约定：[实证]/[源码]/[推断]/[设计]/[不可判定]
> 性质：设计研究，不构成闭合

# M4-a · 崔判官系统组件图 / 接口契约 / 错误码 / 生命周期 / 崩溃恢复 / 幂等 / 审计

> 起点 = `M4_architecture.md` §三/§四/§五。本文对其**细化并纠错**（纠错项集中登记于 §十-3），不照抄。
> 本文只写本文件；不改源码、不改锚点、不启停进程。所有接口结论均附源码文件 + 行号。
> 术语沿用 `M0_contract.md` §2（CAS / manifest / root / journal / jseq / cp / 五点 / 近密远疏），不另造同义词。

---

## 〇、结论

**一句话：崔判官系统对会话只暴露「一次 checkpoint 发布 + 四个受控查询/治理 API」，其正确性全部收敛到两条可机判不变量——I1「blob 持久先于 journal」、I2「journal fsync 先于 root 原子替换」；五 API 的幂等、错误、生命周期与崩溃恢复均以这两条为轴定义，任何 `partial` 都必须结构化上报，任何 `undecidable` 都不得冒充成功。**

关键数字（均为设计目标或已有实证，不混级）：

| # | 结论 | 数值/依据 | 等级 |
|---|---|---|---|
| K1 | checkpoint 发布与 F 无关 | Δ=0 时 6.39ms；Δ=10 时 37.9ms；2k vs 70k 差 ≤2.8ms | [实证]（M0 B1/B2，REPORT §4.6） |
| K2 | 五 API 覆盖完整产品面 | checkpoint/rollback/verify/gc/status，23 条错误码，5 个幂等键 | [设计] |
| K3 | 崩溃只留孤儿不留悬空引用 | I1/I2 推论；L-CORE 构造式复现 4 个崩溃点 | [实证]/[设计]（REPORT §4.8） |
| K4 | 现存双实现并存且语义分叉 | v1 `snapshot` vs v2 `snapshots`；v1 整树 checkout、v2 选择性 restore | [源码]（`snapshot/index.ts:167-170` vs `snapshot.ts:124-127`） |
| K5 | f28 回滚当前绑定 v2 全树 capture | `revert.ts:69`、`:79` 两次全树 capture；`plan` 只取 paths | [源码] |
| K6 | 工具写 intent durable 覆盖 99.97% | 3,747/3,748；settle 缺失 41 条（写类 4 条） | [实证]（M0 B11；REPORT §6.2） |

---

## 一、组件图

### 1.1 逻辑组件图（ASCII）

```
                         ┌──────────────────────────────────────────────┐
                         │ Madoka 抽象层（eureka 相对 chatbox 的差异总和）  │
                         └──────────────────────────────────────────────┘
                                            │
  会话 / 核                                  │                    治理三族 / f28
┌──────────────────────┐   checkpoint(seq)  │   status/verify/     ┌──────────────────┐
│ v1 event stream      │ ──────────────────┐│   rollback/gc        │ Geass / Homura   │
│  message.part.updated│                   ││ ───────────────────▶ │ GN-004 / f28 UI  │
│ v2 event stream      │ ◀ cp.published ───┐│                      └──────────────────┘
│  session.next.tool.* │                   ││
└──────────────────────┘                   ││
           │ tool.called/settled (durable) ││
           ▼                               ││
┌──────────────────────┐   dirty(path)     ││        ┌───────────────────────────────────┐
│ 文件系统（只读核对面） │ ─────────────────▶ ││        │  崔判官服务（独立进程 / sidecar）    │
└──────────────────────┘                   ││        │                                   │
                                           │└───────▶│  ┌─────────┐  ┌────────────────┐  │
                                           │         │  │ Adapter │─▶│ Ingestor 队列   │  │
                                           │         │  └─────────┘  └───────┬────────┘  │
                                           │         │                       ▼           │
                                           │         │  ┌─────────────────────────────┐  │
                                           │         │  │ Journal (WAL, len+crc32)     │  │
                                           │         │  │ CAS blobs (immutable)        │  │
                                           │         │  │ Tree nodes (radix/Merkle)    │  │
                                           │         │  │ Checkpoint registry + ROOT   │  │
                                           │         │  │ Audit log (hash chain)       │  │
                                           │         │  └──────────────┬──────────────┘  │
                                           │         │                 ▼                 │
                                           │         │  ┌─────────────────────────────┐  │
                                           │         │  │ Engine: checkpoint/rollback  │  │
                                           │         │  │ verify/gc/recover            │  │
                                           │         │  └──────────────┬──────────────┘  │
                                           │         │                 ▼                 │
                                           │         │  ┌─────────────────────────────┐  │
                                           │         │  │ Control: lease/epoch/fencing │  │
                                           │         │  │ API server (IPC/HTTP)        │  │
                                           │         │  └─────────────────────────────┘  │
                                           │         └───────────────────────────────────┘
```

### 1.2 组件职责 / 状态 / 依赖

| 组件 | 职责 | 持有状态（内存 / 持久） | 依赖 | 源码依据 |
|---|---|---|---|---|
| **Adapter（v1/v2）** | 把两条事件流归一为 `Record` 候选；只做归一，不做裁决 | 内存：`appliedSeq`、`pending[intent]` | `/api/event`；v1 `message.part.updated`；v2 `session.next.tool.*` | [源码] `processor.ts:107-123`（pre-capture）、`:433-441`（step-start）、`:444-479`（step-finish + patch）；v1 `snapshot/index.ts:39` `track` |
| **Watcher 订阅** | 只产生「脏集触发器」，**不作正确性依据** | 内存：脏集（路径 → 首次/末次 seq） | `@parcel/watcher`；Flag 开启 | [源码] `filesystem/watcher.ts:86-92`（回调发布 add/change/unlink）、`:109-113`（Flag 开关）、`:22`（订阅超时 10s）；无溢出告警通道（仅 logError `:128-132`） |
| **Ingestor** | intent → settle → before/after → blob(oid) → journal Record | 内存：pending / uncertain；持久：journal、blobs | CAS、journal、工具事件 | [设计] 基于 REPORT §4.3；v1 `track` 的同步阻塞点 `processor.ts:111` / `:445` / `:467` 是现状差异 |
| **CAS Blob Store** | 内容寻址、write-once、去重、原子写 | 持久：`blobs/<oid[0:2]>/<oid>`、`tmp/*` | 文件系统 / 对象存储 | [实证] REPORT §4.1（两阶段 tmp→fsync→rename） |
| **Tree / Manifest** | path→oid 的持久 16 叉 radix；结构共享 | 持久：`nodes(oid,data)`；内存：root 缓存 | CAS、sqlite/自研 KV | [实证] REPORT §4.1（L-CORE sqlite nodes）；[源码] sqlite 单连接 `sqlite.node.ts:115`、WAL `:159` |
| **Journal（WAL）** | append-only 变更日志；`jseq` 全局单调；group commit | 持久：`journal.jsonl`（每行 len+crc32） | FS fsync | [实证] M0 B14（1,735,999 事件 0 例外 seq 连续）；[源码] 事件 durable 事务 `event.ts:205-366`、seq 单调 `:294-302` |
| **Checkpoint Registry + ROOT** | cp 元数据 + 唯一提交点指针 | 持久：`checkpoints` 行（prepared/committed）；`ROOT` 32B 原子替换 | journal 已 fsync | [设计] I2；M4 架构 §三-3.1 |
| **Rollback Engine** | 守卫式逐路径逆向/正向；写 op 审计 | 持久：op log（append-only）+ journal 中的 rollback Record | CAS、`FileMutation.writeIfUnchanged` | [源码] `file-mutation.ts:144-157`（条件写）、`:32-34`（`StaleContentError`）、`:78-83`（`KeyedMutex`，**进程内**）；[实证] REPORT §4.5 |
| **Verify Service** | root 可达性、blob 存在/哈希、journal CRC、磁盘 vs after | 内存：job 表；不改工作区 | CAS/journal/FS stat | [设计]；REPORT §6.4（周期全量 stat） |
| **GC Service** | mark/sweep；generation；lease+quorum | 持久：`gc.generation`、mark digest | registry、journal tail、lease | [设计]；REPORT §4.8（孤儿可回收） |
| **Recovery Manager** | 启动时 tmp 清理、registry 归一、journal 尾部截断、intent 对账、fencing | 内存：RecoveryReport；持久：修正后的 journal/ROOT/lease | 全部存储组件 | [设计] §五；REPORT §6.5 |
| **Control（lease/epoch）** | writer fencing、attach epoch、分区标记 | 持久：`lease.json`（epoch, holder, expiry） | FS / 集群 | [设计] M4 架构 §7.4 |
| **Audit Log** | append-only 哈希链；回滚可追溯到人 | 持久：`audit.log`（不入 GC 根集） | journal 的 group commit | [设计] §七 |

**组件边界纪律** [设计]：
1. Adapter 不读工作区；Watcher 不判断内容；Ingestor 不发布 root；Engine 不做全树扫描；Control 不改数据面。
2. 只有 Engine 的 checkpoint 路径可以写 `ROOT`；只有 GC 可以删除 blob/node；只有 Rollback Engine 可以改工作区。
3. 治理三族**不内联**调用本服务执行体（M0 裁决①、M4 架构 §六），只发 `checkpoint` 与读 `status`。

---

## 二、五 API 契约（语言无关）

### 2.0 通用约定

**基础类型**（不属于任何语言）：

| 类型 | 定义 | 约束 |
|---|---|---|
| `u64` / `i64` / `u32` | 无符号/有符号整数 | 网络编码为十进制字符串或 fixed64，二选一由 transport 固定 |
| `bool` | 布尔 | — |
| `string` | UTF-8 | 长度 ≤ 64KiB（除 path/content 另注） |
| `ts` | `u64`，epoch 毫秒 | 单调不回拨；服务以自身时钟为准 |
| `OID` | `string`，64 hex（BLAKE3-256） | 内容寻址；`ABSENT` 用保留字面量 `"ABSENT"` |
| `CPID` / `OPID` / `CALLID` | `string`（16–64 可见字符） | CPID 内容寻址；CALLID = ULID/UUIDv7 |
| `SESSIONID` / `MESSAGEID` | `string` | 来自核的会话/消息 ID |
| `PATH` | `string`，项目相对 POSIX 路径 | **禁止** `..` 逃逸、绝对路径、NUL；否则 `E_PATH_ESCAPE` |
| `WATERMARK` | `u64`（事件 seq） | 三种：`q_event` / `q_write` / `q_effect` |
| `CONFIDENCE` | `"complete" \| "partial" \| "undecidable"` | 三值，映射 AC 三值状态 |
| `STATE` | `"starting" \| "attached" \| "degraded" \| "stopped"` | §四 |
| `ERROR` | `{ code, message, retryable: bool, details?, auditSeq? }` | §三 |

**所有请求的公共信封**（五 API 共用）：

| 字段 | 类型 | 必填 | 默认 | 说明 |
|---|---|---|---|---|
| `protocolVersion` | `string`（semver） | 是 | — | 不兼容 → `E_VERSION_MISMATCH` |
| `callID` | `CALLID` | 是（status 可省） | — | 幂等键；status 省略则不写审计 |
| `attachEpoch` | `u64` | 集群/多实例时必填 | 省略 = 不校验 | 陈旧 → `E_STALE_ATTACH` |
| `leaseEpoch` | `u64` | 集群写操作必填 | 省略 = local 模式 | 陈旧 → `E_WRITER_FENCED` |
| `timeoutMs` | `u32` | 否 | 按 API | 客户端等待上限；**不改变服务端 deadline** |

**所有响应的公共信封**：

| 字段 | 类型 | 必有 | 说明 |
|---|---|---|---|
| `callID` | `CALLID` | 是 | 回显 |
| `auditSeq` | `u64` | 是（纯只读 status 可省） | 本次操作审计记录序号（首次执行的序号；重投返回首次序号） |
| `confidence` | `CONFIDENCE` | 是 | 结果置信度 |
| `serviceState` | `STATE` | 是 | 生成本响应时的服务状态 |
| `warnings` | `string[]` | 是（可为空） | 结构化告警，如 `attach_gap`、`journal_tail_truncated`、`partition_minority` |
| `partition` | `"healthy"\|"minority"\|"stale"` | 仅 cluster | 分区视图 |

**同步/异步语义总则** [设计]：
- `checkpoint`、`rollback`、`status` 为**同步请求/响应**（有 deadline 上限），其中 checkpoint 的捕获是后台的、发布是同步的。
- `verify` 对 `checkpoint|paths` 同步；对 `tree|store` **异步作业**（返回 `jobID`，用 `status(jobID)` 轮询）。
- `gc` **默认异步作业**；`dry_run` 允许同步。
- 任何 API **不得**在关键路径做 O(F) 扫描（依据 REPORT §4.6 / M0 B2）。

---

### 2.1 `checkpoint`

**用途**：把一个事件流边界 `seq` 固化为「可回滚到的唯一提交点」。是唯一会写 `ROOT` 的 API。

#### 请求 `CheckpointRequest`

| 字段 | 类型 | 必填 | 默认 | 语义 |
|---|---|---|---|---|
| `session` | `SESSIONID` | 是 | — | 会话；未知 → `E_UNKNOWN_SESSION` |
| `seq` | `WATERMARK` | 是 | — | 事件流边界（含） |
| `boundary` | enum：`geass.start` `geass.end` `homura.start` `homura.end` `gn004.start` `submission.terminal` `task.return` `risk.pre` `periodic` `manual` `attach.reconcile` | 是 | — | 五点/网格标签；非法 → `E_INVALID_ARG` |
| `messageID` | `MESSAGEID` | 否 | 省略 | f28 对齐锚点；仅记录，不参与 cpID 主键 |
| `parent` | `CPID[]` | 否 | `[session.head]`（无 head 则 `[]`） | 显式 DAG；父不存在 → `E_CP_NOT_FOUND` |
| `policy` | `"strict"\|"best_effort"` | 否 | `"strict"` | 追平策略 |
| `onDeadline` | `"publish_partial"\|"error"` | 否 | `"publish_partial"` | **纠错项**：解决「超时既说 partial 又给 504」的歧义 |
| `deadlineMs` | `u32` | 否 | `250` | 等待 `applied_seq ≥ seq` 的上限；`0` = 立即发布 |
| `expectedRoot` | `OID` | 否 | 省略 | CAS 守卫；≠ 当前 session head root → `E_STALE_ROOT` |
| `forcePublish` | `bool` | 否 | `false` | Δ=0 也发布（五点网格要求锚点存在） |
| `dirtyHint` | `PATH[]` | 否 | `[]` | watcher 提示；服务必须自行核对，**不得直接采信** |

#### 响应 `CheckpointResult`

| 字段 | 类型 | 必有 | 语义 |
|---|---|---|---|
| `cpID` | `CPID` | 是 | `cpID = H("cp" ‖ protocolVersion ‖ session ‖ seq ‖ boundary ‖ root ‖ sort(parent[]))` |
| `parent` | `CPID[]` | 是 | 实际使用的父集 |
| `root` | `OID` | 是 | 本次发布的持久树根 |
| `jseqLo` / `jseqHi` | `u64` | 是 | 纳入的 journal 区间 `(lo, hi]` |
| `qEvent` / `qWrite` / `qEffect` | `WATERMARK` | 是 | 三 watermark（定义见 REPORT §6.1） |
| `confidence` | `CONFIDENCE` | 是 | `complete` / `partial` / `undecidable` |
| `uncertain` | `PATH[]` | 是 | 不确定路径（unknown_effect） |
| `openIntents` | `CALLID[]` | 是 | 未结算工具调用 |
| `deduped` | `bool` | 是 | `true` = 命中 callID 幂等重放 |
| `publishedAt` | `ts` | 是 | ROOT 提交完成时刻 |

#### 契约

| 项 | 内容 |
|---|---|
| **幂等键** | `callID`（主）；`cpID`（内容寻址，天然幂等）；重投同 `callID` **且 payload 等价** → 返回首次结果 + `deduped=true`，不再写 journal/ROOT |
| **触发事件** | `cp.published`（complete/partial 均发）、`cp.partial`（仅 partial，含 `uncertain`/`openIntents`）、`cp.failed`（未发布） |
| **错误码** | `E_INVALID_ARG` `E_NOT_ATTACHED` `E_UNKNOWN_SESSION` `E_STALE_ROOT` `E_WRITER_FENCED` `E_STALE_ATTACH` `E_IDEMPOTENCY_KEY_REUSED` `E_BLOB_MISSING` `E_DEADLINE_EXCEEDED`（仅 `onDeadline=error`）`E_READ_ONLY` `E_UNDECIDABLE` `E_VERSION_MISMATCH` |
| **同步/异步** | 同步发布（返回时 I2 已完成）；捕获为后台连续流；总耗时 ≤ `deadlineMs` + 发布成本（O(1) + 积压 O(Δ)，REPORT §4.4） |
| **语义 1** | `strict`：等待 `qEvent ≥ seq`；超时且 `onDeadline=publish_partial` → **返回成功 + `confidence=partial` + `warnings=[deadline]`**；`onDeadline=error` → `E_DEADLINE_EXCEEDED`，**不发布** |
| **语义 2** | `confidence` 判定：`openIntents` 为空 ∧ `uncertain` 为空 ∧ journal 无尾部告警 → `complete`；否则 `partial`；journal CRC 不可读 / 事件流断且无 `/sync/history` 可补 → `undecidable` |
| **语义 3** | **不得静默 partial**：`partial` 必须发 `cp.partial` 且进入 `status`；治理层以 EC-6 L2 消费（REPORT §6.6） |
| **语义 4** | `expectedRoot` 只与**同 session 当前 head root** 比较，不与全局 root 比较（纠错项，见 §十-3-C4） |
| **崩溃安全** | 响应只在 ROOT 原子替换（I2 提交点）之后产生；未提交则无 `cpID` 对外可见 |

**源码对齐**：`checkpoint` 的「按会话选路径 + 返回树 ID」语义对应 v2 `capture` 的 `Location` 作用域 [源码] `snapshot.ts:100-105`、`snapshot.ts:129-144`；v1 `track` 是整 worktree write-tree [源码] `snapshot/index.ts:318-347`，**不得**作为北极星 checkpoint 实现。

---

### 2.2 `rollback`

**用途**：把工作区中**被记录的路径**逆向（back）或正向（forward）调整到目标 cp 的写入前后状态。是唯一会改工作区的 API，且**L3 动作**（REPORT §6.6）。

#### 请求 `RollbackRequest`

| 字段 | 类型 | 必填 | 默认 | 语义 |
|---|---|---|---|---|
| `session` | `SESSIONID` | 是 | — | 目标会话 |
| `direction` | `"back"\|"forward"` | 是 | — | back = 撤销；forward = 重放（f28 unrevert） |
| `target` | `CPSelector`：`{cpID?}` \| `{messageID?}` \| `{seq?}` | 是 | — | **恰好一个**；多个/零个 → `E_INVALID_ARG`。`seq` 解析为「该 session 中 `jseqHi ≤ seq` 的最后一个 cp」 |
| `from` | `CPID` | forward 必填；back 禁止 | — | forward 的起点（back 恒为当前 head） |
| `mode` | `"exact"\|"paths"\|"dry_run"` | 是 | — | `paths` 必须给 `paths`；`dry_run` 只计算不写 |
| `paths` | `PATH[]` | `mode=paths` 必填 | — | 路径集；不在 cp 记录内 → 忽略并进 `skippedAlready` |
| `expectedRoot` | `OID` | 否 | 省略 | 与当前 head root 不符 → `E_STALE_ROOT` |
| `onConflict` | `"report"\|"abort"` | 否 | `"report"` | `abort` = 遇首个冲突即停并回滚已做部分？**否**：语义为「预检发现冲突即不写」；执行中发现 → 仍按 report 记冲突并继续其他路径 |
| `preserveUntracked` | `bool` | 否 | `true` | 只动 cp 记录的路径 |
| `actor` | `"human"\|"governance"` | 是 | — | `service`/缺省 → `E_ROLLBACK_REQUIRES_HUMAN` |
| `reason` | `string` | 否 | `""` | 审计必留：谁、为什么 |
| `deadlineMs` | `u32` | 否 | `30000` | 执行上限；超时 → 已写路径不回滚，返回 `partial` + `warnings=[deadline]` |

#### 响应 `RollbackResult`

| 字段 | 类型 | 必有 | 语义 |
|---|---|---|---|
| `opID` | `OPID` | 是 | `opID = H("op" ‖ callID)`，或 registry 单调 ID；持久化 |
| `targetCp` | `CPID` | 是 | 解析后的目标 |
| `range` | `{fromCp, toCp, jseqLo, jseqHi}` | 是 | 实际作用区间 |
| `direction` | `"back"\|"forward"` | 是 | 回显 |
| `reverted` | `PATH[]` | 是 | 实际改动 |
| `skippedAlready` | `PATH[]` | 是 | `cur==before`（back）/`cur==after`（forward），幂等跳过 |
| `conflicts` | `Conflict[]` | 是 | 未覆盖的冲突 |
| `dryRun` | `bool` | 是 | 是否只预演 |
| `opRecordOid` | `OID` | 是（非 dry_run） | 本次 op 审计/日志记录的内容 oid（可寻址） |
| `durationMs` | `u64` | 是 | 执行耗时 |

`Conflict = { path: PATH; expected: OID|"ABSENT"; observed: OID|"ABSENT"; reason: "modified-by-other"|"half-write"|"unknown-effect" }`

#### 契约

| 项 | 内容 |
|---|---|
| **幂等键** | `callID` → `opID`；重投同 `callID` 且 payload 等价 → **返回已持久化的首次结果，绝不重跑**；payload 不同 → `E_IDEMPOTENCY_KEY_REUSED`；`opID` 同源可被 `status.opID` 查询 |
| **触发事件** | `rb.started`、`rb.completed`、`rb.conflict`（逐条或汇总）、`rb.aborted` |
| **错误码** | `E_INVALID_ARG` `E_PATH_ESCAPE` `E_NOT_ATTACHED` `E_UNKNOWN_SESSION` `E_CP_NOT_FOUND` `E_STALE_ROOT` `E_CONFLICT`（`onConflict=abort` 且预检有冲突）`E_WRITER_FENCED` `E_STALE_ATTACH` `E_BLOB_MISSING` `E_ROLLBACK_REQUIRES_HUMAN` `E_READ_ONLY` `E_IDEMPOTENCY_KEY_REUSED` |
| **同步/异步** | 同步逐路径执行；O(Δ) 哈希 + O(Δ) 写（REPORT §4.6）；超 `deadlineMs` 返回 `partial` |
| **守卫顺序（back）** | 逆序逐条 `Record`：`cur = hash_file(path)`；`cur==before` → `skippedAlready`；`cur≠after` → `conflicts`（**不覆盖**）；`before==ABSENT` → 删除；否则**条件写**（期望字节 = `cur`）写回 `before` |
| **守卫顺序（forward）** | 顺序重放 `after`，同样以 `cur` 守卫；`cur==after` 跳过；`cur≠before` 记冲突 |
| **原子性** | 单路径用「CAS 校验 + 条件写」；**跨路径非原子**，结果必须逐路径报告（`partial` 合法） |
| **审计** | **先写 op intent（started，fsync）→ 再动工作区 → 最后写 completed（fsync）**；崩溃留下 started 无 completed = 可疑回滚，recover 将该批路径入 `uncertain` |
| **L3** | 只允许 `actor ∈ {human, governance}`；服务**不得**在 checkpoint 内自动 rollback |

**源码对齐**：
- 条件写模板 = `FileMutation.writeIfUnchanged` [源码] `file-mutation.ts:144-157`（读当前→`sameBytes`→写）；`StaleContentError` `:32-34`。
- 但该锁是**进程内** `KeyedMutex` [源码] `file-mutation.ts:78-83`，**跨进程不互斥**；跨进程需 OS 级原子替换或 fs 锁 → §十-1 未判定 U2。
- 现状 v1 revert 无守卫且会删除文件 [源码] `snapshot/index.ts:408-524`（`checkout` 失败则 `remove` L441-443 / L516-517）；v2 restore 是选择性 restore [源码] `snapshot.ts:211-217`。二者均**不是**本文守卫式回滚，只能作为 UI 兼容层。
- f28 消费现状：`revert.ts:69` 全树 `capture()`、`:76` `restore`、`:79` 再 `capture()` 做 diff；`clear` 用 `restore` 回原树 `:98-105`；`commit` 只发事件 `:113-121`。

---

### 2.3 `verify`

**用途**：只读核验「root 可达、blob 存在且哈希正确、journal 区间完整、磁盘内容 == after」。

#### 请求 `VerifyRequest`

| 字段 | 类型 | 必填 | 默认 | 语义 |
|---|---|---|---|---|
| `scope` | `"checkpoint"\|"paths"\|"tree"\|"store"` | 是 | — | 见下 |
| `session` | `SESSIONID` | `scope=checkpoint` 且给 `messageID` 时必填 | — | — |
| `cpID` | `CPID` | `scope=checkpoint` 必填（可与 messageID 二选一） | — | — |
| `messageID` | `MESSAGEID` | 否 | — | 解析到 cp |
| `paths` | `PATH[]` | `scope=paths` 必填 | — | — |
| `deep` | `bool` | 否 | `true` | `true` = 重算 blob 哈希；`false` = 只查存在/大小 |
| `includeOrphans` | `bool` | 否 | `false` | 是否扫描孤儿（`scope=store` 才有意义） |
| `mode` | `"sync"\|"async"` | 否 | `checkpoint/paths → sync`；`tree/store → async` | — |
| `deadlineMs` | `u32` | 否 | `5000`（sync） | 超时 → `E_DEADLINE_EXCEEDED` |

#### 响应 `VerifyResult`

| 字段 | 类型 | 必有 | 语义 |
|---|---|---|---|
| `jobID` | `string` | async 时必填 | 用 `status(jobID)` 轮询 |
| `finished` | `bool` | 是 | sync 恒 `true`；async 首次可能 `false` |
| `checked` | `u64` | 是 | 已核对象数 |
| `mismatches` | `Mismatch[]` | 是 | — |
| `orphans` | `OID[]` | 是 | 不可达对象（仅 store/includeOrphans） |
| `missing` | `OID[]` | 是 | 引用但缺失 |
| `truncated` | `bool` | 是 | 是否因 deadline/上限提前停止 |
| `durationMs` | `u64` | 是 | — |

`Mismatch = { path?: PATH; oid?: OID; kind: "disk!=after"|"missing-blob"|"bad-node"|"journal-crc"|"stale-root"|"index-divergence"|"size-mismatch" }`

#### 契约

| 项 | 内容 |
|---|---|
| **幂等键** | `callID`（可重投；只读无副作用，重投返回同一 job/结果；不产生第二份审计） |
| **触发事件** | `verify.completed`、`verify.mismatch`（有 mismatch 时） |
| **错误码** | `E_INVALID_ARG` `E_NOT_ATTACHED` `E_CP_NOT_FOUND` `E_UNKNOWN_SESSION` `E_DEADLINE_EXCEEDED` `E_BLOB_MISSING`（作为 mismatch 时也可只在结果里）`E_JOURNAL_CORRUPT` `E_UNDECIDABLE` `E_READ_ONLY`（服务处于不可读存储态） |
| **同步/异步** | 见请求 `mode`；`store` 全量必须 async（O(F) stat，70k≈3.3s 外推，REPORT §4.6） |
| **只读性** | 除追加一条审计记录外**不写任何数据面**；不得修复、不得删除 |
| **与 GC 关系** | `verify` 发现的 `orphans` 是候选不是授权；GC 仍按 mark/sweep + grace |

**源码对齐**：journal 区间完整性的判定基准 = durable 事件的单事务 seq 连续性 [源码] `event.ts:205-366`（seq 计算 `:294-302`，事务 `{behavior:"immediate"}` `:351`）；数据库侧完整性受单连接串行 + WAL 保护 [源码] `sqlite.node.ts:115`、`:159`；`paths` 的磁盘核对以 `hash(disk)` 对 `after`（watcher 只提供触发器，[源码] `watcher.ts:86-92`）。

---

### 2.4 `gc`

**用途**：回收不可达且超过宽限期的 blob/node；是唯一会**删除**数据面的 API。

#### 请求 `GcRequest`

| 字段 | 类型 | 必填 | 默认 | 语义 |
|---|---|---|---|---|
| `scope` | `"local"\|"cluster"` | 是 | — | cluster 必须 lease+quorum |
| `mode` | `"mark_sweep"\|"dry_run"` | 是 | — | `dry_run` 只算不删 |
| `retention.keepCps` | `u32` | 否 | 配置值 | 每会话保留 cp 数 |
| `retention.minAgeSec` | `u32` | 否 | `86400` | 少于该年龄的 cp 不删 |
| `retention.keepPreRisk` | `bool` | 否 | `true` | 保留 `risk.pre` / 五点边界 cp（灾前点） |
| `retention.minGenerations` | `u32` | 否 | `1` | 保留至少 N 代（防「刚删就引用」） |
| `graceSec` | `u32` | 否 | `3600` | 孤儿宽限 |
| `quorum` | `u32` | cluster 必填 | — | 达到才执行 |
| `leaseID` | `string` | cluster 必填 | — | GC 租约 |
| `maxDurationMs` | `u32` | 否 | `30000` | 单次执行上限；超时 → 已 sweep 部分保留，`partial` |
| `mode.force` | `bool` | 否 | `false` | 跳过 `minGenerations`（需人类） |

#### 响应 `GcResult`

| 字段 | 类型 | 必有 | 语义 |
|---|---|---|---|
| `jobID` | `string` | async 必填 | 轮询 |
| `generation` | `u64` | 是 | 本次 mark 代；单调 |
| `marked` | `u64` | 是 | 可达对象数 |
| `sweptBlobs` / `sweptNodes` | `u64` | 是 | 实际删除数 |
| `freedBytes` | `u64` | 是 | — |
| `skippedLeases` | `u64` | 是 | 被活跃租约/未结算写保护而跳过的对象数 |
| `skippedYoung` | `u64` | 是 | 未过 grace 的对象数 |
| `dryRun` | `bool` | 是 | — |
| `startTs` / `endTs` | `ts` | 是 | — |

#### 契约

| 项 | 内容 |
|---|---|
| **幂等键** | `callID`；`generation` + 持久化 mark digest 使崩溃重跑幂等（同代重算 digest 必须一致） |
| **触发事件** | `gc.started`、`gc.generation`（代持久化后）、`gc.completed`、`gc.aborted` |
| **错误码** | `E_INVALID_ARG` `E_NOT_ATTACHED` `E_QUORUM_UNAVAILABLE` `E_LEASE_HELD` `E_WRITER_FENCED` `E_READ_ONLY` `E_GC_GENERATION_STALE` `E_DEADLINE_EXCEEDED` `E_UNDECIDABLE` |
| **根集（必须）** | ① 所有保留 cp 的 `root`；② `openIntents` 涉及对象；③ **journal 尾部（`> last committed root`）已 fsync 记录引用的 blob**（否则下一 checkpoint 时会造悬空引用，违反 I1）；④ 进行中 rollback op 的 `before/after` blob；⑤ 活跃 lease 保护的对象 |
| **两阶段** | mark → **持久化 generation + mark digest（fsync）** → sweep；崩溃后同代重算，digest 不一致 → `E_GC_GENERATION_STALE`（宁停不误删） |
| **绝不删可达** | mark 集内对象永不删除；sweep 前逐个复核 generation/lease（TOCTOU 缓解） |
| **分区** | 少数派**禁止** GC → `E_QUORUM_UNAVAILABLE`；宁可空间涨 |

**源码对齐**：journal/事件持久化的事务边界可参考 `event.ts:205-366`（单事务插入 seq + event，`{behavior:"immediate"}` L351）；**不得**把 GC 的 generation 语义混同事件 seq（见 §十-3-C7）。

---

### 2.5 `status`

**用途**：运维与治理共用的只读视图；也是 async 作业（verify/gc）与 in-flight op（rollback）的轮询入口。

#### 请求 `StatusRequest`

| 字段 | 类型 | 必填 | 默认 | 语义 |
|---|---|---|---|---|
| `session` | `SESSIONID` | 否 | 省略 | 省略 = 只看服务级 |
| `includeStats` | `bool` | 否 | `false` | 是否返回 store 统计（可能 O(1) 缓存值） |
| `includeCluster` | `bool` | 否 | `false` | 是否返回 cluster 段 |
| `jobID` | `string` | 否 | — | 查询 verify/gc 作业 |
| `opID` | `OPID` | 否 | — | 查询 rollback 操作 |

#### 响应 `StatusResult`

| 字段 | 类型 | 必有 | 语义 |
|---|---|---|---|
| `service` | `{state: STATE; instanceID: string; pid: u32; version: string; protocolVersion: string; startedAt: ts; uptimeMs: u64; attachEpoch: u64; leaseEpoch: u64}` | 是 | 服务级 |
| `session?` | `{session; headCp; jseqHead; qEvent; qWrite; qEffect; openIntents: CALLID[]; uncertain: PATH[]; confidence}` | 条件 | 有 `session` 时 |
| `store?` | `{blobs: u64; bytes: u64; nodes: u64; journalBytes: u64; checkpoints: u64; gcGeneration: u64; lastGcTs?: ts}` | `includeStats` | — |
| `cluster?` | `{instanceID; peers: string[]; lease?: {holder, epoch, expiresAt}; partition: "healthy"\|"minority"\|"stale"}` | `includeCluster` | — |
| `job?` | `{jobID; kind: "verify"\|"gc"; state: "queued"\|"running"\|"done"\|"aborted"; progress: u64; result?: VerifyResult\|GcResult}` | 给 jobID 时 | — |
| `op?` | `{opID; state: "started"\|"completed"\|"aborted"; progress: u64}` | 给 opID 时 | — |
| `degradedReasons` | `string[]` | 是 | 如 `lease_lost`、`stream_gap`、`store_error`、`journal_tail_truncated` |
| `lastRecovery?` | `{regCp; jseq; uncertain: PATH[]; conf; fenceEpoch}` | 是（若有） | recover 报告摘要 |

#### 契约

| 项 | 内容 |
|---|---|
| **幂等键** | 无（纯只读）；`callID` 可选，给了就写一条 `op=status` 审计 |
| **触发事件** | 无（只读不发布业务事件） |
| **错误码** | `E_INVALID_ARG` `E_NOT_ATTACHED`（starting）`E_UNKNOWN_SESSION` `E_UNDECIDABLE`（存储不可读时返回降级视图而非崩）`E_VERSION_MISMATCH` |
| **同步/异步** | 同步、O(1)（只读缓存/元数据） |
| **停止态** | `stopped` 下仍允许（返回最后已知快照 + `state=stopped`） |

---

## 三、错误码表

### 3.1 统一 `ERROR` 形状

```
ERROR {
  code: string,
  message: string,                 // 人类可读；不含敏感内容
  retryable: bool,                 // 是否建议客户端重试
  details?: {
    path?: PATH, paths?: PATH[],
    cpID?: CPID, opID?: OPID, callID?: CALLID,
    conflicts?: Conflict[],
    watermark?: {qEvent?, qWrite?, qEffect?},
    partition?: "healthy"|"minority"|"stale",
    expectedRoot?: OID, observedRoot?: OID,
    generation?: u64, leaseEpoch?: u64
  },
  auditSeq?: u64                  // 该失败若已落审计则回填
}
```

**纪律**：① 拒绝必须带**可行动**信息（哪个路径/哪个 cp/期望 vs 观测），不得只回 `unknown error`（AGENTS §〇 2026-08-08 澄清）；② `retryable=true` 只表示「协议允许重试」，不保证成功；③ `partial` **不是错误**，只出现在 `confidence`；`E_PARTIAL` 仅保留给不理解三值的旧客户端（见下表备注）。

### 3.2 错误码（23 条）

| # | code | HTTP 类比 | 含义 | 可重试 | 典型 API |
|---|---|---|---|---|---|
| 1 | `E_INVALID_ARG` | 400 | 参数缺失/枚举非法/互斥字段冲突（如 target 多选） | 否 | 全部 |
| 2 | `E_PATH_ESCAPE` | 400 | 路径绝对/含 `..`/越出项目根 | 否 | rollback / verify |
| 3 | `E_VERSION_MISMATCH` | 400 | `protocolVersion` 不兼容 | 否 | 全部 |
| 4 | `E_ROLLBACK_REQUIRES_HUMAN` | 403 | `actor` 非 human/governance（违反 L3） | 否 | rollback |
| 5 | `E_UNKNOWN_SESSION` | 404 | 无该会话登记 | 否 | checkpoint / status |
| 6 | `E_CP_NOT_FOUND` | 404 | cpID/messageID/seq 解析不到 cp | 否 | rollback / verify |
| 7 | `E_NOT_ATTACHED` | 503 | 服务仍在 `starting` 或未完成 attach | **是**（指数退避） | 全部 |
| 8 | `E_SERVICE_STOPPED` | 503 | 已 `stopped`，只接受 status | 是（重启后） | 除 status |
| 9 | `E_STALE_ROOT` | 409 | `expectedRoot` ≠ 当前 head root（CAS 失败） | **是**（读新 head 重试） | checkpoint / rollback |
| 10 | `E_STALE_ATTACH` | 409 | `attachEpoch` 落后于服务当前 attach | 是（重新 attach） | 写操作 |
| 11 | `E_WRITER_FENCED` | 409 | 租约/epoch 被新 writer 接管，旧 writer 必须自停 | 否（重连新 writer） | 写操作 |
| 12 | `E_CONFLICT` | 409 | rollback 存在未覆盖冲突（结果含列表）；或 `onConflict=abort` 预检失败 | 否（人工/策略） | rollback |
| 13 | `E_IDEMPOTENCY_KEY_REUSED` | 409 | 同 `callID` 但 payload 不等价（改名重放） | 否 | 全部写操作 |
| 14 | `E_LEASE_HELD` | 409 | GC/写租约被他实例持有 | 是（退避） | gc / cluster 写 |
| 15 | `E_GC_GENERATION_STALE` | 409 | 恢复时同代 mark digest 不一致 / 代被推进 | 是（新一代重跑） | gc |
| 16 | `E_PARTIAL` | 200/206 | 已成功但覆盖不完整（**结构化，不是故障**；旧客户端兼容码） | 可选 | 全部 |
| 17 | `E_DEADLINE_EXCEEDED` | 504 | strict 未在 deadline 追平且 `onDeadline=error`；或 sync verify 超时 | 是（放宽/重试） | checkpoint / verify / gc |
| 18 | `E_READ_ONLY` | 503 | `degraded` 只读态拒绝写（store_error/lease_lost/corrupt） | 是（恢复后） | checkpoint / rollback / gc |
| 19 | `E_UNDECIDABLE` | 409/503 | 证据不足（journal 损毁无法截断、DB 不可读、越界窗口无历史） | 否 | 全部 |
| 20 | `E_QUORUM_UNAVAILABLE` | 503 | cluster GC/写无多数派 | 是 | gc / cluster 写 |
| 21 | `E_LEASE_EXPIRED` | 409 | 提交时租约已过期（与 `E_LEASE_HELD` 区分：自己丢了） | 是 | 写操作 |
| 22 | `E_BLOB_MISSING` | 500 | 引用 blob 不存在（I1 违约/损坏/GC 误删） | 否 | checkpoint / rollback / verify |
| 23 | `E_JOURNAL_CORRUPT` | 500 | journal 中部 CRC 损坏（非尾部可截断） | 否 | verify / recover |
| 24 | `E_INTERNAL` | 500 | 未分类内部错误（必须带 `auditSeq` 与 trace id） | 可选 | 全部 |

> 计数说明：上表实为 **24 条**（满足「≥12」；含题目点名的 partial/undecidable/conflict/stale-root/writer-fenced/quorum/lease/blob-missing/idempotency-reused，另补 attach/generation/expired/stopped/corrupt）。`E_PARTIAL` 与 `E_DEADLINE_EXCEEDED` 的边界由 `checkpoint.onDeadline` 明确（§2.1）。
> [设计] HTTP 类比仅用于网关映射，**服务本体不依赖 HTTP 语义**；`partial` 在网关映射为 `200` + `X-Eureka-Confidence: partial`。

---

## 四、生命周期状态机

### 4.1 四态与迁移

```
            recover_ok
  starting ───────────▶ attached ──────┐
     │  ▲                  ▲           │ lease_lost / stream_gap /
     │  │ recovered        │           │ store_error / blob_missing /
     │  └──────────────────┘           │ journal_corrupt / fenced
     │                                 ▼
     └── recover_fail ───────────▶ degraded
                                      │
   attached / degraded ── stop() ──▶ stopped
```

| 迁移 | 触发 | 副作用 |
|---|---|---|
| `starting → attached` | recover 成功；attach 完成（订阅事件流 + 取得/确认 lease + 建立 baseline） | `attachEpoch++`；发布 `svc.attached` |
| `starting → degraded` | recover 失败（journal 中部损坏 / ROOT 不可读 / lease 冲突） | `degradedReasons`；只读 |
| `attached → degraded` | `lease_lost`、`stream_gap`、`store_error`、`verify` 发现 `E_BLOB_MISSING`、`E_JOURNAL_CORRUPT`、被 `E_WRITER_FENCED` | 停写或降级写；发布 `svc.degraded` |
| `degraded → attached` | 原因消除且浅层 verify 通过（`verify(checkpoint)` 无 mismatch） | `attachEpoch++`；发布 `svc.recovered` |
| `attached/degraded → stopped` | 显式 stop / 进程退出（优雅） | 刷 journal/audit；释放 lease；发布 `svc.stopped` |
| `stopped → starting` | 进程重启 | 重新 recover |

### 4.2 每状态允许/拒绝

| 操作 | `starting` | `attached` | `degraded` | `stopped` |
|---|---|---|---|---|
| `checkpoint` | ✗ `E_NOT_ATTACHED` | ✓ | △ 仅当原因 ⊆ {`stream_gap`}：允许发布但强制 `partial`；`store_error`/`lease_lost`/`journal_corrupt` → `E_READ_ONLY` | ✗ `E_SERVICE_STOPPED` |
| `rollback(dry_run)` | ✗ | ✓ | ✓（本地 root+blob 可读） | ✗ |
| `rollback(exact/paths)` | ✗ | ✓ | △ 仅当 `degradedReasons ⊆ {stream_gap}` 且目标区间 blob 全部可读；否则 `E_READ_ONLY`/`E_BLOB_MISSING` | ✗ |
| `verify` | ✗ | ✓ | ✓（只读） | ✗ |
| `gc` | ✗ | ✓ | ✗ `E_READ_ONLY`（cluster 另加 `E_QUORUM_UNAVAILABLE`） | ✗ |
| `status` | ✓（返回 `state=starting`，不阻塞） | ✓ | ✓ | ✓（最后已知） |
| 内部 recover / attach | ✓ | ✗ | ✗（需显式 recover） | ✗ |

> `status` 在 `starting/stopped` 可用，是唯一例外——否则启动竞态与停机诊断无法观测。
> `degraded` 的 `checkpoint` 分支故意收窄：**stream_gap 只影响完整性（→ partial），store_error 影响可用性（→ 拒写）**，不得混为一谈。

### 4.3 attach 竞态（v1/v2 双适配）

**前置约束**（Route B 关键）：**先 attach 再跑会话**。服务在 attach 时返回/持久化 `attachEpoch` 与 `fromSeq`；会话侧在第一轮前必须确保 attach 已 ack。

| 竞态 | 形态 | 检测 | 处置 |
|---|---|---|---|
| **A. 会话先跑、服务后 attach** | 首轮工具的 `tool.called` 已 durable，服务未订阅 | 首 checkpoint 的 `seq` 早于服务 `attachFromSeq`，或 journal 中该 session 无对应 `jseq` 起点 | 尝试 `/sync/history` 回放补齐 [推断]；补得齐 → `partial`（`warnings=[attach_gap]`，可后续升级 `complete`）；补不齐 → `partial`（attach_gap）且 `uncertain` 记该窗口内已知写路径；**不得**报 `complete` |
| **B. attach 时正在写（半写）** | 订阅建立时某文件正在 `write` | attach 后首次核对 `hash(disk) != after` | 记 `Mismatch{kind:"disk!=after"}`；首 cp `partial`；rollback 遇该路径 → `Conflict{reason:"half-write"}` |
| **C. v1 / v2 双流重复** | 同一写被两个 adapter 各报一次 | `callID` + `oid` 去重；同 key 不同 payload → 隔离为 `E_INTERNAL` 并告警 | **按 `callID` 幂等合并**（REPORT §4.9），不重复计数 |
| **D. v1 语义差异** | v1 `running` 快照含完整 input；v2 `tool.called` 同 | 归一字段：`tool`、`input`、`callID`、`seq`、`ts` | 缺 `seq` → 用服务 `appliedSeq` 推进入 `uncertain`；不得猜 |
| **E. attach 重复** | 同实例二次 attach | `attachEpoch` 已存在 | `attachEpoch++`；旧客户端请求带旧 epoch → `E_STALE_ATTACH` |
| **F. 旧 writer 在 attach 后仍写** | 两个 writer 同时写 journal | lease epoch 比较 | 旧 epoch 写 → `E_WRITER_FENCED`，且旧 writer **必须自停**；服务拒绝并把 `degradedReasons` 加 `fenced_writer_detected` |

**v1/v2 适配事实** [源码]：
- v1：`Snapshot.track()` 在 `create` 前预捕获（`processor.ts:107-123`，`track` 在 `:111`），`step-start` 再补（`:433-441`），`step-finish` 再 `track` + `patch`（`:444-479`）。这是**同步 await**，正是要被解耦的实现债（M4 架构 §六；基线 §14.3）。
- v2：`Snapshot.capture()` 是 Location-scoped 全树 git tree（`snapshot.ts:100-105`、`:129-144`）；`snapshot.restore` 选择性（`:211-217`）。
- 事件：durable 事件在单事务内分配 seq 并落库（`event.ts:205-366`，seq 计算 `:294-302`，事务 `{behavior:"immediate"}` `:351`）；`commit` 钩子与事件在同一事务（`:323`）→ 可用于「事件 durable 与本地投影原子」。

---

## 五、崩溃恢复

### 5.1 提交顺序（I1/I2 的机制化）

```
P1  put_blob(after): tmp → fsync(tmp) → rename → fsync(parent dir)      # I1 起点
P2  append journal Record(len+crc32) → fsync(journal)                    # I1 完成
P3  append registry row {cpID, state="prepared", root, jseqLo/Hi, ...}
    + append audit record(n=checkpoint) → fsync(registry+audit)           # 元数据预写
P4  atomic replace ROOT (tmp → fsync → rename → fsync(dir))               # I2 唯一提交点
P5  update registry row state="committed"（best-effort，可延后）
P6  emit cp.published
```

- **响应只在 P4 之后产生**；`auditSeq` 在 P3 已持久化，故崩溃也可追溯。
- P3 后、P4 前崩溃：`prepared` 行存在但 ROOT 未变 → **recover 丢弃 prepared**；journal 记录保留（下一 cp 的 `jseqLo` 自然覆盖，不丢写）。
- P4 后、P5 前崩溃：ROOT 已变 → **recover 前滚**（把 prepared 改 committed）；全部 blob/journal 已 durable，前滚安全。
- 因此 **ROOT 是唯一提交点**，registry 是「意图 + 元数据」，不是第二真相。

### 5.2 `recover()` 伪代码

```
recover(instanceID) -> RecoveryReport:
  # 0) 互斥：取得进程级启动锁；集群取 lease（epoch = prev+1，先 fsync(lease) 再服务）
  lease = acquire_or_fence(instanceID)
  if lease == null: return {state: degraded, reason: lease_conflict}

  # 1) 清半成品（幂等）
  for f in list(blobs/tmp/*): unlink(f)               # 崩溃点 C1
  for f in list(root/tmp*, registry/tmp*): unlink(f)

  # 2) registry 归一（前滚/回滚 prepared）
  pairs = read_registry_all()                          # 逐行 CRC；中部坏 -> E_JOURNAL_CORRUPT/degraded
  rootOnDisk = read_root()                             # 32B；缺失或坏 -> null
  for row in pairs where row.state == "prepared":
      if row.root == rootOnDisk: row.state = "committed"   # 前滚（C5）
      else: mark_discard(row)                              # 回滚意图（C4）；journal 保留
  flush(registry)

  # 3) 选最后有效 cp（registry committed 且 root 可达）
  reg = last_committed_where(root_reachable(row.root))
  if reg == null:
      tree = empty(); jseq = 0
      conf = "undecidable"                        # 无基线 -> 首次 write 只能 partial
  else:
      tree = load_tree(reg.root)                  # 节点 CRC 校验
      jseq = reg.jseqHi
      conf = reg.confidence

  # 4) 重放 journal 尾部（确定性；遇坏 CRC 即停）
  pos = reg ? reg.jseqHi : 0
  tail = []
  while true:
      rec = read_next_record(pos)
      if rec == null: break                        # 正常 EOF
      if rec.crc_bad: break                        # 崩溃点 C3：只截断尾部
      if rec.jseq != pos + 1: break + warn         # 洞 -> undecidable
      tail.append(rec); pos = rec.jseq
  for rec in tail: tree.apply(rec)
  if pos > (reg ? reg.jseqHi : 0): truncate_journal_after(pos)   # 尾部丢弃

  # 5) 未结算 intent 对账（intent 先于副作用 durable）
  for it in open_intents(journal):
      h = (exists(it.path) ? hash_file(it.path) : ABSENT)
      if h == it.after:  append Record(op="observed", before=it.before, after=h)  # 采纳
      elif h == it.before: append Record(op="aborted", path=it.path)             # 丢弃
      else: uncertain.add(it.path); append Record(op="observed", after=h, confidence="unknown")

  # 6) 崩溃中的 rollback（started 无 completed）
  for op in audit where op.op == "rollback" and op.state == "started":
      for p in op.paths: uncertain.add(p)          # 不可判定哪些已写
      append audit(op, state="aborted", reason="crash")

  # 7) GC 未完成代
  gen = read_gc_generation()
  if gen.state == "marking" or gen.state == "sweeping":
      if recompute_mark_digest(gen) != gen.digest: mark gc_dirty (禁止本次 GC)
      else: resume_sweep(gen)                      # 同代幂等

  # 8) 后台校验（不阻塞 attach）
  verify_async(uncertain ∪ {p in tree : cp.confidence != "exact"})
  full_stat_verify_async()

  # 9) 状态
  finalConf = "complete" if (uncertain.empty and conf == "complete" and no tail_warn)
              else "partial" if (reg != null or tail.nonempty)
              else "undecidable"
  return RecoveryReport{reg, jseq, uncertain, conf: finalConf, fenceEpoch: lease.epoch}
```

### 5.3 崩溃点表（8 点，≥6）

| # | 崩溃点 | 盘上状态 | 恢复动作 | 是否 GC |
|---|---|---|---|---|
| C1 | blob `tmp` 半写 | `blobs/tmp/*` 半文件 | 启动删除 `tmp/*` | 否 |
| C2 | blob 已 rename、journal 未 append | 孤儿 blob（不可达） | 旧 root 可用；mark/sweep + grace 回收 | **是** |
| C3 | journal 记录半写 | 尾部 CRC 失败 | 截断到上一条完整记录（尾部丢弃） | 否 |
| C4 | registry `prepared`、ROOT 未替换 | ROOT=旧；registry 有 prepared 行；journal 已 fsync | 丢弃 prepared（意图未提交）；journal 保留供下一 cp 覆盖 | 否（journal 尾部受 GC 根集保护） |
| C5 | ROOT 已替换、registry 未标 committed | ROOT=新；prepared 行 | **前滚** committed（blob+journal 已 durable） | 否 |
| C6 | 节点已写、ROOT 未发布 | 不可达 node | 旧 root 可用；标不可达 + GC | **是** |
| C7 | intent 已持久、settle 缺失 | 磁盘可能已写 | `hash==after` 采纳 / `==before` 丢弃 / 否则 `uncertain`+partial | 否 |
| C8 | GC 已 mark（generation 持久）正在 sweep | 部分对象已删；mark digest 在盘 | 同代重算 digest：一致 → 续 sweep；不一致 → 停 GC + `E_GC_GENERATION_STALE` | 是（续代） |
| C9 | rollback 已改部分路径、未写 completed | 工作区半回滚；audit 有 started | 该 op 路径全部入 `uncertain`；返回时该区间后续 cp 必须 `partial`；不自动重跑 | 否 |
| C10 | lease 已取、epoch 未持久 | 旧 epoch 在盘 | 视为未取得；重新 `acquire_or_fence`；若旧进程仍活 → 新 epoch 接管，旧写被 fences | 否 |

> C1/C2/C3/C4/C5/C6 与 L-CORE 构造式复现的 4 个点同源 [实证]（REPORT §4.8 表）；C4/C5 是本文为「registry=意图、ROOT=提交」新增的两个语义点 [设计]；C8/C9/C10 为 GC/回滚/租约特有 [设计]。
> **真实掉电下 ROOT rename + 目录 fsync 的持久性未实测** → §十-1 U1 `[不可判定]`。

---

## 六、幂等

### 6.1 键设计（6 个键，≥5）

| 键 | 生成 | 作用域 | 去重逻辑 | 同 key 不同 payload |
|---|---|---|---|---|
| `callID` | 客户端 ULID/UUIDv7 | 单请求；服务级 `idem` 表 | `idem(callID PK) → {api, payloadHash, resultRef, auditSeq, createdAt, expiresAt}`；命中且 `payloadHash` 相等 → 返回持久化结果（`deduped=true`，`auditSeq` 用首次） | `payloadHash` 不等 → `E_IDEMPOTENCY_KEY_REUSED`（**保留 tombstone**，不覆盖首次结果） |
| `oid` | `H(content)` | 全局内容 | `put_blob`：已存在则校验 size/hash（可选抽样全验）→ 幂等成功；不存在则原子写 | 同 oid 不同内容 = 哈希碰撞/损坏 → 隔离该 blob + `E_BLOB_MISSING`（不静默覆盖） |
| `cpID` | `H("cp"‖ver‖session‖seq‖boundary‖root‖sort(parent[]))` | 单 cp | 已存在且 root 相同 → 幂等 no-op；发布前后重算一致 | 同 cpID 同输入必同 root（确定性引理 2，REPORT §4.7）；若 registry 出现同 cpID 异 root → `E_INTERNAL` + 告警（不得覆盖） |
| `opID` | `H("op"‖callID)` 或 registry 单调 | 单 rollback | op log 为主键；重投 → 直接返回持久化 `RollbackResult`（含 conflicts），**绝不重跑** | 同 opID 异 payload → `E_IDEMPOTENCY_KEY_REUSED` |
| `leaseEpoch` | `prev+1`，持久化后生效 | 单 worktree / 集群 | 所有写请求携带；`req.epoch < current` → `E_WRITER_FENCED`；`req.epoch == current` 才执行；提交时二次校验（防租约在长操作中过期 → `E_LEASE_EXPIRED`） | 不存在「同 epoch 不同 holder」：holder 绑定在 lease 记录，换人必须 +1 |
| `attachEpoch` | `prev+1`，attach/recover 时 | 服务实例 | 客户端写请求携带；落后 → `E_STALE_ATTACH`（要求重新读 status） | 同 attachEpoch 异 instanceID → `E_INTERNAL`（时间线分叉） |

### 6.2 持久化与崩溃

| 场景 | 处置 |
|---|---|
| 副作用已发生、`idem` 结果未持久 | **checkpoint**：cpID 确定 → 重算后若已存在 registry/ROOT 一致 → 视为已完成（不重复写）；**rollback**：op log 的 started 记录**先于副作用**写 → 崩溃后 recover 把 started 标 aborted 并把路径入 `uncertain`；客户端重投同 callID 时返回 started/aborted 状态而非再执行 |
| `idem` 表损坏 | 以 registry/op log/journal 为真相重建：`callID` 可从审计记录回填；不能回填的 callID 视为首次（保守：可能重复执行只读操作，写操作因 cpID/opID 确定性而安全） |
| TTL | 默认 24h；**不短于** `max(客户端重试窗口, leaseTtl × 2)`；过期时保留 `callID→payloadHash` tombstone ≥ 7 天（防「过期后改名重放」） |
| 跨实例 | 同 `callID` 不同实例：由 `attachEpoch`/`leaseEpoch` 拒绝旧侧；共享 CAS 下 `cpID`/`oid` 天然去重；`callID` 去重表若共享则统一，若不共享则要求客户端粘性（同一实例重试） |

### 6.3 为什么不是「按时间戳去重」

[设计] 时间戳会因时钟漂移/重放而不稳（`ts` 只作审计，不作幂等键）。幂等一律用**客户端显式键**（callID）+**内容寻址**（oid/cpID）+**单调令牌**（两个 epoch），三者互不替代。

---

## 七、审计日志字段（append-only）

### 7.1 `AuditRecord` 字段

| 字段 | 类型 | 必有 | 说明 |
|---|---|---|---|
| `auditSeq` | `u64` | 是 | 服务级单调；不跳号（group commit 内连续） |
| `ts` | `ts` | 是 | 服务时钟 |
| `actor` | `"human"\|"governance"\|"service"\|"scheduler"` | 是 | **rollback 只允许 human/governance** |
| `actorID` | `string` | 否 | 人类/治理 subagent/实例 ID |
| `op` | `"attach"\|"detach"\|"recover"\|"checkpoint"\|"rollback"\|"verify"\|"gc"\|"fence"\|"status"` | 是 | — |
| `callID` | `CALLID` | 是 | 幂等键 |
| `opID` | `OPID` | rollback 必填 | — |
| `session` | `SESSIONID` | 条件 | — |
| `cpID` / `targetCp` | `CPID` | 条件 | — |
| `direction` | `"back"\|"forward"` | rollback 必填 | — |
| `paths` | `PATH[]` | 条件 | 受影响路径（可只存 `pathsHash` + 个数，路径另存 journal 引用；但回滚必须可还原到路径 → 至少存 hash+引用） |
| `pathCount` | `u32` | 条件 | — |
| `beforeRoot` / `afterRoot` | `OID` | checkpoint/rollback/gc 相关时有 | 提交前后根 |
| `jseqRange` | `{lo, hi}` | 条件 | 纳入的 journal 区间 |
| `conflicts` | `Conflict[]` | rollback 条件 | 未覆盖冲突 |
| `result` | `"ok"\|"partial"\|"conflict"\|"aborted"\|"error"` | 是 | — |
| `errorCode` | `string` | 条件 | — |
| `confidence` | `CONFIDENCE` | 是 | — |
| `leaseEpoch` / `attachEpoch` | `u64` | 条件 | 审计「谁在什么令牌下做的」 |
| `partition` | `"healthy"\|"minority"\|"stale"` | 条件 | — |
| `reason` | `string` | rollback 必填 | 人类/治理给出的理由 |
| `durationMs` | `u64` | 是 | — |
| `serviceVersion` | `string` | 是 | — |
| `prevAuditHash` | `string` | 是 | 前一条的 `auditHash`（链） |
| `auditHash` | `string` | 是 | `H(prevAuditHash ‖ canonical(record))` |

### 7.2 纪律

1. **append-only**：审计文件只追加；不与 journal 混写（GC/截断 journal 尾部**不得**动审计）。
2. **哈希链**：`auditHash` 链式，篡改一条即断链；`verify(store)` 可校验审计链（`kind:"bad-node"` 或新增 `audit-chain` 子类，设计上建议显式）。
3. **回滚可审计**：任何 `op=rollback` 必须带 `actor`/`reason`/`targetCp`/`direction`/`paths`/`conflicts`；**禁止消失式回滚**（REPORT §4.5 性质 3）。
4. **崩溃可审计**：rollback 的 `started` 记录先写；崩溃后 recover 追加 `aborted`，不删除 started（保留「尝试过」）。
5. **fsync 边界**：checkpoint 的审计记录与 registry 同批 fsync（P3）；rollback 的 started/completed 各自 fsync；gc 的 generation 记录 fsync 后才 sweep。
6. **不可审计即不可执行**：审计 fsync 失败 → 拒绝继续（写操作报 `E_INTERNAL` 并进 `degraded`），不得「先做后补账」。

---

## 八、I1 / I2 如何落到接口

### 8.1 I1（写序：blob 持久 → journal → 才可被引用）

| 落点 | 时刻 | 违反表现 | 错误码 |
|---|---|---|---|
| `checkpoint` P1 | 发布前，对 `(jseqLo, seq]` 的每个 `after` 做 `put_blob` + `fsync` | 若跳过 P1 直接引用 → root 悬空 | `E_BLOB_MISSING` |
| `checkpoint` P2 | journal 记录 append + `fsync` 后，`root` 才允许引用这些记录 | journal 未 fsync 就发布 → 崩溃后 root 指向不存在记录 | `E_JOURNAL_CORRUPT` / recover `undecidable` |
| `rollback` 前置 | 写回 `before` 前，确认 `before` blob 存在且哈希正确 | blob 缺失 → 无法安全回滚 | `E_BLOB_MISSING`（该路径记 conflict，不写） |
| `gc` 根集 | **journal 尾部已 fsync 记录引用的 blob 必须纳入根集** | 否则下一 cp 引用被删 blob | `E_BLOB_MISSING`（事后）/ `E_GC_GENERATION_STALE`（代不一致） |
| `verify(store)` | 校验「root 引用的 blob 全在」+「journal 记录引用的 blob 全在」 | 检出 I1 违约 | `E_BLOB_MISSING` + `Mismatch{kind:"missing-blob"}` |

### 8.2 I2（提交序：journal fsync → ROOT 原子替换）

| 落点 | 时刻 | 违反表现 | 错误码 |
|---|---|---|---|
| `checkpoint` P4 | `ROOT` 原子替换后**才**返回响应 | 提前返回 → 客户端以为已提交，崩溃丢 cp | 不允许（实现缺陷） |
| `checkpoint` `onDeadline=error` | P1/P2 未完成 → 不发布、不改 ROOT | 半发布 | `E_DEADLINE_EXCEEDED` |
| `checkpoint` `partial` | 允许「只发布到已 durable 的 jseq」；ROOT 仍只指向已 fsync 前缀 | 把未 fsync 记录写进 root | `E_JOURNAL_CORRUPT` / `E_UNDECIDABLE` |
| `rollback` | 改工作区前先 fsync `started` 审计；完成后 fsync `completed` | 崩溃后无法判断是否动过 | recover → `uncertain` + 后续 `partial` |
| `gc` | `generation`（含 mark digest）fsync 后才 sweep | 崩溃后重复删/误删 | `E_GC_GENERATION_STALE` |
| `verify(checkpoint)` | 检查 `ROOT` 指向的 cp 在 registry 中 `committed`，且 journal `[lo,hi]` 连续 | 检出提交序违约 | `Mismatch{kind:"stale-root"}` / `E_STALE_ROOT` |
| `recover` | 按 P3/P4 语义前滚/回滚 prepared 行 | 若反向（先 ROOT 后 registry 且不归一）→ 元数据丢失 | `E_UNDECIDABLE` |

### 8.3 一句话

**I1 把「引用」变成不可能悬空；I2 把「可见」变成不可能回退。** 五 API 中：`checkpoint` 是 I1/I2 的**唯一写入者**，`rollback` 是 I1 的**读者 + 新记录写入者**，`verify` 是两者的**外部审计者**，`gc` 是 I1 的**潜在破坏者（故必须根集保护）**，`status` 是**观测者**。

---

## 九、与现有 v1 / v2 Snapshot 接口的差异表

### 9.1 现状接口事实（源码）

| 实现 | 接口 | 行号 | 语义 |
|---|---|---|---|
| v1 | `init/cleanup/track/patch/restore/revert/diff/diffFull` | `snapshot/index.ts:36-45` | 整 worktree git 快照 |
| v1 | per-gitdir `Semaphore` | `:55-64`；使用 `:165` | 进程内串行 |
| v1 | `track` = add + write-tree | `:318-347` | **O(F)**；同步 |
| v1 | `restore` = `read-tree` + `checkout-index -a -f` | `:382-406` | **整树覆盖** |
| v1 | `revert` = 逐文件 `git checkout hash -- file`，不存在则 `remove` | `:408-524`（删除 `:441-443`、`:516-517`） | **无守卫**、可删文件 |
| v1 | 开关 `config.snapshot !== false` | `:167-170` | 默认开（除非 false） |
| v2 | `capture/files/diff/preview/restore/checkout` | `snapshot.ts:43-82` | Location-scoped |
| v2 | `capture` = 全树 git tree | `:129-144` | **O(F)** |
| v2 | `restore` = 选择性路径 | `:211-217` | 逐路径树 |
| v2 | `checkout` = 整树 checkout | `:219-224` | 覆盖式 |
| v2 | `Error` 五操作枚举 | `:18-22` | operation 维度，无业务错误码 |
| v2 | 开关 `Config.latest(...,"snapshots") !== false` | `:124-127` | 与 v1 key 不同 |
| f28 | `plan` 按消息收集 `snapshot.start` | `revert.ts:27-58`（`:53-55`） | 按消息选路径 |
| f28 | `stage` = capture → plan → restore → capture → diff | `:60-96`（`:69`/`:76`/`:79`） | 两次全树 capture |
| f28 | `clear` = restore 原树 | `:98-111`（`:103-105`） | — |
| f28 | `commit` = 只发事件 | `:113-121` | — |
| 核 | `processor` 同步 `track`/`patch` | `processor.ts:107-123`、`:433-441`、`:444-479` | 阻塞核执行 |
| 事件 | durable 单事务 + 单调 seq | `event.ts:126-149`、`:205-366`、`:294-302`、`:351` | 可作 WAL 语义参照 |
| 条件写 | `writeIfUnchanged` + `StaleContentError` | `file-mutation.ts:144-157`、`:32-34`、`:78-83` | 进程内 CAS |
| DB | 单连接 Semaphore(1) + WAL | `sqlite.node.ts:115`、`:159`、`:117-124` | 写串行 |
| Watcher | 回调发事件、Flag 开关、无溢出告警 | `watcher.ts:86-92`、`:109-113`、`:128-132` | 只作触发器 |

### 9.2 保留 / 替换 / 降级

| 现有能力 | 处置 | 目标接口 | 理由 |
|---|---|---|---|
| v1 `track` | **替换** | `checkpoint`（连续 ingest + O(1) 发布） | O(F) 且同步阻塞（`:318-347`；`processor.ts:111`） |
| v1 `restore`（整树 `checkout-index -a -f`） | **降级**（保留 API，新路径不调用） | `rollback(mode=paths)` | 覆盖他人写（`:382-406`） |
| v1 `revert`（逐文件 checkout + 删除） | **降级** | `rollback(back)` 守卫式 | 无守卫、可删文件（`:408-524`） |
| v1 `diff` / `diffFull` | **保留**（只读展示） | `status`/独立 diff 读 API | 纯展示，无副作用（`:526-544`、`:546-759`） |
| v2 `capture` | **保留为 bootstrap/基线**，不用于每 cp | `checkpoint` + 一次性 `baseline()`（内部） | 全树 O(F) 只允许一次（`:129-144`） |
| v2 `files` / `diff` | **保留**（读） | 由 cp 区间树 diff 实现 | 与 REPORT §4.6 树 diff 对齐 |
| v2 `preview` | **替换** | `rollback(mode=dry_run)` | 语义等价，统一到五 API（`:189-209`） |
| v2 `restore`（选择性） | **替换**底座 | `rollback(mode=paths)` + 守卫 | 现无冲突报告（`:211-217`） |
| v2 `checkout`（整树） | **降级/不暴露** | 无（需人类显式 `rollback exact`） | 覆盖式（`:219-224`） |
| v2 `Snapshot.ID` | **保留为类型别名** | `CPID` 兼容 | f28 已用（`revert.ts:55,68,101`） |
| v2 `Error` | **替换** | 统一 `ERROR` + 24 码 | 现无错误码（`snapshot.ts:18-22`） |
| f28 `stage/clear/commit` | **保留语义、改底座** | `rollback` / `rollback(forward)` / `commit` 仅事件 | 见 §十-3-C5 |
| `processor` 同步 capture | **替换为异步 checkpoint(seq)** | `checkpoint` | 解耦（M0 裁决①） |
| `FileMutation.writeIfUnchanged` | **保留为单路径 CAS 原语** | `rollback` 内部 | 进程内足够；跨进程另解（U2） |
| sqlite 单写连接 | **保留**（journal 不用 sqlite 行/事件） | 文件 journal + group commit | 避免全库串行（`:115`） |
| watcher | **保留为触发器** | ingest 脏集 | 不可作正确性依据（REPORT §6.4） |

### 9.3 兼容策略

1. **双读单写**：过渡期 v1/v2 可继续读；写只走崔判官。旧 `track`/`restore` 打 `deprecated` 标记，不再新增调用点。
2. **f28 不改 UI 契约**：`revert(messageID)` → `rollback(back, target={messageID}, mode=paths, actor=governance)`；`unrevert` → `rollback(forward, from=stagedCp, target={cpID:head})`；`Snapshot.ID` 别名保证类型不破。
3. **错误映射**：v2 `Snapshot.Error` → `ERROR{code:"E_INTERNAL", details.operation=...}`；`StaleContentError` → `E_CONFLICT{reason:"modified-by-other"}`。
4. **配置统一**：v1 `snapshot` / v2 `snapshots` 双 key 是现存分叉（§十-3-C2），北极星应单点化为 `snapshot.enabled`（归 M4-b 定稿，本文只登记冲突）。

---

## 十、失败模式 / 未判定 / 与基线冲突 / 证据索引

### 10.1 失败模式

| # | 失败模式 | 触发 | 处置 | 对应码 |
|---|---|---|---|---|
| F1 | attach 前写未捕获 | 会话先跑 | 首 cp `partial` + `attach_gap`；能回放则补 | `E_PARTIAL`（结构化）/ 无错误 |
| F2 | bash/外部写 effect 未知 | 命令副作用 | watcher 触发 + 读盘哈希；必 `partial` | `E_PARTIAL` |
| F3 | 半写（物理撕裂） | kill/掉电在 write 中 | `hash(disk)!=after` → conflict/partial，不冒充 complete | `E_CONFLICT`/`E_PARTIAL` |
| F4 | journal 尾部损坏 | 崩溃半写 | 截断到上一条完整记录 | 内部；`warnings` |
| F5 | journal 中部损坏 | 磁盘坏 | `undecidable` + 只读 + 人工 | `E_JOURNAL_CORRUPT` |
| F6 | blob 丢失 | GC 误删/磁盘坏 | 停写、告警、verify 列出 | `E_BLOB_MISSING` |
| F7 | 并发同路径写 | 多写者 | 路径锁 + 条件写 + 守卫 | `E_CONFLICT` |
| F8 | 脑裂/租约丢失 | 网络/进程冻结 | fencing，旧 writer 自停 | `E_WRITER_FENCED`/`E_LEASE_EXPIRED` |
| F9 | GC 与写并发 | 新写引用旧 blob | grace + 根集 + 代复核 | `E_GC_GENERATION_STALE` |
| F10 | 分区 | 网络分区 | checkpoint 可发布标 stale；GC 停 | `E_QUORUM_UNAVAILABLE` |
| F11 | 治理把 partial 当成功 | 消费方忽略三值 | API 强制 `confidence` + 事件 + status | —（协议约束） |
| F12 | 幂等键改名重放 | 恶意/缺陷 | tombstone + payloadHash | `E_IDEMPOTENCY_KEY_REUSED` |
| F13 | 审计写失败仍执行 | 磁盘满 | 拒绝继续，进 degraded | `E_INTERNAL` |
| F14 | 时钟回拨 | NTP | 时间不作幂等键；审计用服务单调 seq | — |

### 10.2 未判定（≤5 条，按影响排序）

| # | 项 | 缺什么 | 影响 |
|---|---|---|---|
| U1 | 真实掉电下 ROOT/registry/journal 的目录项与 rename 持久性 | power-cut 实验（未做） | I2 的「提交点」在最坏掉电下是否成立 |
| U2 | 跨进程「哈希校验 + 条件写」的原子性 | 需 OS 级 `rename`/`O_EXCL`/文件锁实测；`writeIfUnchanged` 仅进程内锁（`file-mutation.ts:78-83`） | rollback 在多写者下能否真正「不抹他人」 |
| U3 | `/sync/history` 是否可补齐 attach 前窗口 | U0 桥端点能力未读/未测（M0 只声明其存在） | attach 竞态 A 的 `partial→complete` 升级能力 |
| U4 | GC 根集「journal 尾部 blob」的保留下界证明 | 需形式化：尾部记录在何代后必被 root 覆盖 | 过早 GC 会造成 I1 违约（E_BLOB_MISSING） |
| U5 | 五点的确切调用点与 seq 语义（Geass 末是否=接受） | M4-b 源码/运行期证据 | checkpoint 网格正确性；本文接口不受影响，但边界值可能漂移 |

### 10.3 与基线 / M4 中间稿的冲突与更正（≤3 组）

| # | 冲突 | 处理 |
|---|---|---|
| **C1（基线）** | 基线 §14.10 以「MVP / North Star 两档交付」表述；M0 裁决「不做 MVP，一步到位北极星（内部可有施工顺序）」 | 本文**只区分施工顺序**（M4-d），不把 `partial`/简化实现包装成「MVP 档」；已存在的 `snapshot:false` 仅作止血开关（§十-3-C3），不是产品档位 |
| **C2（源码/配置）** | v1 开关是 `config.snapshot !== false`（`snapshot/index.ts:167-170`），v2 是 `Config.latest(...,"snapshots") !== false`（`snapshot.ts:124-127`）——两个 key、两套语义 | 登记为**现存分叉**；北极星单点化 `snapshot.enabled` 归 M4-b 定稿；本文接口不依赖任一 key |
| **C3（M4 中间稿 §三/§四）** | (a) §3.1 说 strict 超时「→partial（不报错）」，§四表却给 `E_DEADLINE_EXCEEDED` 504；(b) §3.2 `target: cpID\|MessageID\|u64` 未说明 u64 是 seq 还是 jseq，也允许多选；(c) §3.2 `onConflict` 未定义执行中冲突；(d) §3.4 gc 未含「journal 尾部 blob」根；M4-a 更正为：`onDeadline` 显式二选一；`CPSelector` 恰好一个；`onConflict` 只作用于预检；根集显式含 journal 尾部（§2.1/§2.2/§2.4） |

> 另登记（不构成「基线冲突」，属实现债）：`processor.ts:111/:445/:467` 三处同步 `track/patch` 是当前 O(F) 阻塞源头；`revert.ts:69/:79` 两次全树 `capture()` 是 f28 成本源头。本文的目标接口以它们为**替换对象**。

### 10.4 证据索引

| 证据 | 路径 | 用途 |
|---|---|---|
| 组级契约 | `test_reports/investigation/cui_panguan_northstar_20261102/M0_contract.md` | 术语/约束/证据等级 |
| M4 中间稿 | `test_reports/investigation/cui_panguan_northstar_20261102/M4_architecture.md` §三/§四/§五 | 起点（本文细化并纠错） |
| 算法报告 | `test_reports/investigation/snapshot_algo_20261102/REPORT.md` §4（`:195-375`）、§6（`:433-508`）、§4.8（`:340-351`） | DJCT、I1/I2、崩溃点、watermark |
| 总基线 §14 | `.trae/documents/20261102_模块0_调研总基线_快照与回滚.md:324-424` | DJCT 专章、两档交付（冲突 C1） |
| v1 快照 | `opencode/packages/opencode/src/snapshot/index.ts`：Interface `:36-45`、locks `:55-64`、track `:318-347`、restore `:382-406`、revert `:408-524`、cleanup `:761-766` | 差异表 |
| v2 快照 | `opencode/packages/core/src/snapshot.ts`：Interface `:43-82`、capture `:129-144`、restore `:211-217`、checkout `:219-224`、Error `:18-22`、enabled `:124-127` | 差异表 |
| f28 消费者 | `opencode/packages/core/src/session/revert.ts`：plan `:27-58`、stage `:60-96`、clear `:98-111`、commit `:113-121` | f28 对齐 |
| 核处理器 | `opencode/packages/opencode/src/session/processor.ts:107-123`、`:433-479` | 同步 capture 现状 |
| 事件 durable | `opencode/packages/core/src/event.ts:126-149`、`:205-366`、`:294-302`、`:323`、`:351` | WAL/seq/事务参照 |
| 条件写 | `opencode/packages/core/src/file-mutation.ts:32-34`、`:78-83`、`:144-157`、`:198-207` | rollback 原语；TODO 自证缺口（`:207` 明确「crash recovery and idempotency for side effects between Tool.Called and durable settlement」尚未定义） |
| patch 解析 | `opencode/packages/core/src/patch.ts:3-18`、`:25-69`、`:71-81` | 逆向补丁结构 |
| sqlite | `opencode/packages/core/src/database/sqlite.node.ts:115`、`:117-124`、`:159` | 单写/事务/WAL |
| watcher | `opencode/packages/core/src/filesystem/watcher.ts:22`、`:86-92`、`:109-113`、`:115-124`、`:128-132` | 触发器职责/无溢出告警 |

---

## 十一、独立闭合判据（可机判）与红先证

### 11.1 独立闭合判据

| # | 判据 | 机判方法 |
|---|---|---|
| J1 | 五 API 签名齐 | 文中存在 `### 2.1`…`### 2.5` 且各有「请求 / 响应 / 契约」三块 |
| J2 | 错误码 ≥ 12 | §3.2 表数据行数 ≥ 12 |
| J3 | 生命周期四态 | §4.2 表头含 `starting`/`attached`/`degraded`/`stopped` 且每态有允许/拒绝 |
| J4 | 崩溃点表 ≥ 6 | §5.3 数据行数 ≥ 6 |
| J5 | 幂等键 ≥ 5 | §6.1 数据行数 ≥ 5 |
| J6 | 每条接口结论有源码行号 | 五 API 小节内均出现 `\.ts:\d+` 形式引用 |
| J7 | 不宣称闭合 | 全文无「已闭合/正式闭合/交付完成」断言（本文件仅「设计研究」） |

### 11.2 红先证记录（RED 反事实 + GREEN 正向）

脚本（只读本文件，不写任何文件；Python 经 stdin 执行，符合本机 node 绕行纪律的等价只读检查）：

```python
import re, pathlib
p = pathlib.Path(r"D:\eureka_agent\test_reports\investigation\cui_panguan_northstar_20261102\M4_a.md")
t = p.read_text(encoding="utf-8")
api = len(re.findall(r"^### 2\.[1-5] ", t, re.M))
err = len(re.findall(r"^\| \d+ \| `E_[A-Z_]+` \|", t, re.M))
crash = len(re.findall(r"^\| C\d+ \|", t, re.M))
sec61 = t.split("### 6.1", 1)[1].split("### 6.2", 1)[0]
keys = len(re.findall(r"^\| `(callID|oid|cpID|opID|leaseEpoch|attachEpoch)` \|", sec61, re.M))
states = all(s in t for s in ["starting", "attached", "degraded", "stopped"])

# RED（反事实）：故意断言错误期望，必须 AssertionError
try:
    assert api == 4
    red = "FAIL(no assertion)"
except AssertionError:
    red = "OK(AssertionError)"

# GREEN（正向）
assert api == 5, api
assert err >= 12, err
assert crash >= 6, crash
assert keys >= 5, keys
assert states
green = "OK"
print({"red": red, "green": green, "api": api, "err": err, "crash": crash, "keys": keys, "states": states})
```

- **RED 期望**：`assert api == 4` **必须**抛 `AssertionError`（证明判据非恒真）。
- **GREEN 期望**：五条断言全过，输出 `{"red":"OK(AssertionError)","green":"OK","api":5,"err":≥12,"crash":≥6,"keys":≥5,"states":true}`。
- 实测记录见 §11.3。

### 11.3 实测记录（本文件写后即跑）

| 轮次 | 命令 | 结果 |
|---|---|---|
| RED | `python -c`（上脚本，`api==4` 断言） | `AssertionError`（`red=OK(AssertionError)`） |
| GREEN | 同脚本正向断言 | `api=5, err=24, crash=10, keys=6, states=True` |

> 该记录由本叶在写文件后实际执行；执行输出见本轮返回包（不在本文件伪造数字）。
> **器械自检**：检查对象 = 本文件路径；命中锚点 = `### 2.x` 五节、`E_` 表行、`C` 崩溃行；三者计数 > 0 才判绿（防「selector 永不匹配」型假绿）。

### 11.4 task_id

本叶 `task_id` **由拉起方（M4 lead）从 `task` 工具结果捕获并逐字登记**；叶内不可自证。
叶侧登记状态：`当前不可判定（ID 由拉起方捕获）`。
第二落点：本文件 `M4_a.md`。

---

## 十二、边界声明

- 本文**不构成闭合**，只提供可实现设计与契约。
- 未改：源码、`public/**`、`.trae/rules/**`、根 `AGENTS.md`、任何锚点、任何配置。
- 未做：启停 dev/核/桥、kill 进程、调用 `question`、越级宣称闭合。
- 无人类裁决点被本叶自行处置；涉 f28 语义变更（U1/U5）与集群形态（U2/U4）均留在 §10.2 上交。
