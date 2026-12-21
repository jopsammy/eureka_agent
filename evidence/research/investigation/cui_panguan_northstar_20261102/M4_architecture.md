> 归属：M4
> 证据等级约定：[实证]/[源码]/[推断]/[设计]/[不可判定]
> 性质：设计研究，不构成闭合
> 状态：v0 组级中间稿（随 M4-a..d 收敛；本文件由 M4 lead 维护，叶只写各自 M4_x.md）

# M4 · 崔判官系统北极星架构（组件 / 接口 / 生命周期 / Madoka / 集群 / 施工）

## 〇、一句话结论

**崔判官系统 = 一个可独立进程运行、以 durable 事件流为 WAL、以 CAS+持久树为状态、以 checkpoint 为唯一提交点、以稀疏保留对抗磁盘爆炸的「写账本服务」；对会话只暴露 `checkpoint(seq)` 与五个只读/受控 API（checkpoint / rollback / verify / gc / status），对治理三族只提供「五点 = checkpoint 边界」的锚点，不做调用内联。**

[设计] 北极星形态不追求秒级闪回；以「分钟级 RTO + 稀疏保留 + O(Δ) 发布」换磁盘与算力（人类裁决 6）。
[源码] 现有核已具备两套快照实现：v1 `packages/opencode/src/snapshot/index.ts`（track/patch/restore/revert，per-worktree Semaphore）、v2 `packages/core/src/snapshot.ts`（capture/files/diff/preview/restore/checkout，git tree、Location scoped）。
[源码·更正] **f28 HTTP 路由实际消费 v1**：`server/routes/instance/httpapi/handlers/session.ts:12,81` 注入 `@/session/revert`（= `packages/opencode/src/session/revert.ts`，内部用 v1 `snap.track/restore/diff`）；v2 `core/src/session/revert.ts`（stage/clear/commit）当前未接路由。本文 v0 旧表述「f28 消费 v2」据此更正，见 §十二 X2 与 §十五。
[推断] 北极星应保留「按会话消息选择路径集 + 定向 restore」的消费语义，但把底层从「全树 git 捕获」换成 DJCT journal/CAS/tree；否则 f28 的 revert 会继续绑死全树成本。

---

## 一、结论（分层）

| # | 结论 | 等级 |
|---|---|---|
| C1 | **服务与核解耦**：会话流只发 `checkpoint(seq, boundary)`；捕获/存储/发布由后台服务独立完成。 | [设计]（依据人类裁决①） |
| C2 | **五 API 是完整产品面**：checkpoint / rollback / verify / gc / status；错误码与幂等键在接口层一次钉死。 | [设计] |
| C3 | **checkpoint 是唯一提交点**：先 blob、再 journal fsync、再 root CAS 发布；崩溃只留孤儿不留悬空引用。 | [设计]（I1/I2，REPORT §4.2）[实证] L-CORE 构造式复现 |
| C4 | **五点只是边界**：Geass/Homura 始末 + GN-004 始 = checkpoint 网格的必打点，不是捕获开关；业务叶写也进 journal。 | [设计]（人类裁决①） |
| C5 | **f28 对齐而非重开**：f28 `revert(messageID)` → 崔判官 `rollback(target=messageID, mode=paths)`；`unrevert` → `rollback(direction=forward, target=head)`；冲突从「静默覆盖」改为 `E_CONFLICT` 报告。 | [设计] + [源码] f28 spec/revert.ts |
| C6 | **集群是可选部署形态**：单机单服务是基线；共享 CAS / 分布式 GC / 多写者 fencing 是增量能力。 | [设计] |
| C7 | **分区取舍**：checkpoint 可分区可用但必须标 `partition=minority`/`stale-root`；GC 必须多数派/租约，宁停不误删。 | [设计] |
| C8 | **施工顺序 ≠ MVP**：北极星目标一次确定；施工顺序是依赖排序，每步有可机判验收。 | [设计]（人类裁决 7） |

---

## 二、组件图（逻辑）

```
┌──────────────────────────────────────────────────────────────────┐
│ Madoka 抽象层（eureka 相对 chatbox 的差异总和）                    │
│                                                                  │
│  ┌──────────────────┐   checkpoint(seq,boundary)   ┌───────────┐  │
│  │ 会话/核事件流      │ ───────────────────────────▶ │ 崔判官服务 │  │
│  │ v1 message.part.* │                              │ (sidecar) │  │
│  │ v2 session.next.* │ ◀── cp.published/partial ─── │           │  │
│  └──────────────────┘                              │ ┌───────┐ │  │
│         │ tool.called/success (durable)             │ │ingest │ │  │
│         ▼                                           │ ├───────┤ │  │
│  ┌──────────────────┐   watcher（仅触发器）          │ │journal│ │  │
│  │ 文件系统（只读核对）│ ───────────────────────────▶ │ │ CAS   │ │  │
│  └──────────────────┘                              │ │ tree  │ │  │
│                                                     │ │ cp reg│ │  │
│  ┌──────────────────┐   status/verify/rollback/gc   │ └───────┘ │  │
│  │ 治理三族          │ ◀─────────────────────────── │           │  │
│  │ Geass/Homura/GN004│   (五点只发 checkpoint)       └───────────┘  │
│  └──────────────────┘                                             │
└──────────────────────────────────────────────────────────────────┘
```

组件边界：
- **Adapter（事件摄取）**：订阅 `/api/event`（v1/v2 双适配），把 `tool.called/success/failed` 归一为 `Record`；watcher 只入脏集。
- **Store**：blobs（CAS）、nodes（radix/Merkle）、journal（append-only + CRC）、checkpoint registry、root。
- **Engine**：ingest / checkpoint / rollback / verify / gc / recover。
- **Control**：lease/epoch、writer fencing、config、status。
- **API**：五 API（本地 IPC 或 HTTP）；事件总线（cp/gc/verify/svc）。

---

## 三、五 API 契约（v0；M4-a 负责细化，M4-b 负责 f28/Madoka 接线）

> 通用约定：所有请求带 `callID`（幂等键，客户端生成 UUID/ULID）；所有响应带 `confidence`（complete/partial/undecidable）与 `auditSeq`（写入 journal 的审计序号）。时间单位 ms / epoch ms。路径为项目相对路径（POSIX 分隔）。

### 3.1 checkpoint

```
checkpoint(req: CheckpointRequest) -> CheckpointResult
CheckpointRequest {
  callID: string                 // 幂等键：同 callID 重投返回同一 cpID
  session: SessionID
  seq: u64                       // 事件流边界 seq
  boundary: Boundary             // geass.start|geass.end|homura.start|homura.end|
                                 // gn004.start|submission.terminal|task.return|
                                 // risk.pre|periodic|manual
  messageID?: MessageID          // f28 对齐：会话消息锚点
  parent?: cpID                  // 显式 DAG 父；缺省 = 该 session 当前 head
  policy?: "strict"|"best_effort" // default strict
  deadlineMs?: u32               // default 250
  expectedRoot?: oid             // 可选 CAS 守卫（writer 期望的当前 head）
}
CheckpointResult {
  cpID: cpID
  parent: cpID[]
  root: oid
  jseqLo: u64; jseqHi: u64
  qEvent: Watermark; qWrite: Watermark; qEffect: Watermark
  confidence: "complete"|"partial"|"undecidable"
  uncertain: Path[]
  openIntents: callID[]
  publishedAt: ts
}
```

语义：
- `strict`：等待 `applied_seq ≥ seq`（deadline 内）；超时→`partial`（不报错）。
- `best_effort`：立即发布当前可达 root；未追平部分标 `partial`。
- **cpID 稳定生成**：`cpID = H(session || seq || boundary || root || parent[])`（内容寻址）或 registry 单调 ID；同 callID 重投返回首次结果。
- **不得静默 partial**：partial 必须发 `cp.partial` 事件并进 status；治理层以 EC-6 L2 消费。

事件：`cp.published`、`cp.partial`、`cp.failed`。

### 3.2 rollback

```
rollback(req: RollbackRequest) -> RollbackResult
RollbackRequest {
  callID: string
  session: SessionID
  direction: "back"|"forward"     // back=逆向撤销；forward=正向重放（f28 unrevert）
  target: cpID | MessageID | u64  // cpID / messageID / seq 三选一
  mode: "exact"|"paths"|"dry_run"
  paths?: Path[]                  // mode=paths 时
  expectedRoot?: oid              // 不匹配 → E_STALE_ROOT
  onConflict?: "report"|"abort"   // default report
}
RollbackResult {
  opID: string
  target: cpID
  direction: "back"|"forward"
  reverted: Path[]; skippedAlready: Path[]; conflicts: Conflict[]
  confidence: "complete"|"partial"|"undecidable"
  auditSeq: u64
}
Conflict { path: Path; expected: oid|ABSENT; observed: oid|ABSENT;
           reason: "modified-by-other"|"half-write"|"unknown-effect" }
```

守卫式规则（REPORT §4.5）：
- back：逆序；`cur==before` 跳过（幂等）；`cur!=after` 记冲突不覆盖；`before==ABSENT` 删；否则原子写回。
- forward：顺序重放 `after`；同样以 `cur` 守卫，冲突不覆盖。
- rollback 自身 append `Record(op=rollback)`（可审计；不允许"消失式回滚"）。
- **L3 语义**：rollback 只能由人类/闸门包触发；服务不在 checkpoint 内自动 rollback。

事件：`rb.completed`、`rb.conflict`、`rb.aborted`。

### 3.3 verify

```
verify(req: VerifyRequest) -> VerifyResult
VerifyRequest {
  callID: string
  scope: "checkpoint"|"paths"|"tree"|"store"
  session?: SessionID; cpID?: cpID; paths?: Path[]
  deep?: bool                    // 是否校验 blob 内容哈希（默认 true）
  deadlineMs?: u32
}
VerifyResult {
  checked: u64; mismatches: Mismatch[]; orphans: oid[]; missing: oid[]
  confidence; durationMs: u64
}
Mismatch { path?: Path; oid?: oid; kind:
  "disk!=after"|"missing-blob"|"bad-node"|"journal-crc"|"stale-root" }
```

- 只读（除审计 append）；不修改工作区。
- `verify(checkpoint)` 校验：root 可达、引用 blob 存在、journal 区间完整、磁盘 `hash==after`。
- 周期全量 stat 校验由服务内部调度（O(F) 后台摊销），不占关键路径。

事件：`verify.completed`、`verify.mismatch`。

### 3.4 gc

```
gc(req: GcRequest) -> GcResult
GcRequest {
  callID: string
  scope: "local"|"cluster"
  mode: "mark_sweep"|"dry_run"
  retention?: { keepCps?: u32; minAgeSec?: u32; keepPreRisk?: bool }
  graceSec?: u32                 // default 3600（孤儿宽限）
  quorum?: u32; leaseID?: string // cluster 必填
}
GcResult {
  generation: u64; marked: u64; sweptBlobs: u64; sweptNodes: u64
  freedBytes: u64; skippedLeases: u64
  startTs: ts; endTs: ts; confidence
}
```

- mark 根集 = 所有保留 cp 的 root ∪ open intents ∪ 活跃租约/未结算写。
- 只 sweep 不可达且年龄 > grace 的 blob/node；**绝不删可达**。
- cluster：必须持有 GC 租约且达到 quorum；否则 `E_QUORUM_UNAVAILABLE` / `E_LEASE_HELD`（宁停不误删）。
- 两阶段：mark generation → 持久化 generation → sweep；崩溃后重跑同 generation 幂等。

事件：`gc.started`、`gc.completed`、`gc.aborted`。

### 3.5 status

```
status(req: StatusRequest) -> StatusResult
StatusRequest { session?: SessionID; includeStats?: bool }
StatusResult {
  service { state: "starting"|"attached"|"degraded"|"stopped";
            instanceID; pid; version; startedAt; uptimeMs }
  session? { session; headCp; jseqHead; qEvent; qWrite; qEffect;
             openIntents; uncertain; confidence }
  store { blobs; bytes; nodes; journalBytes; checkpoints; gcGeneration; lastGcTs }
  cluster? { instanceID; peers; lease; partition: "healthy"|"minority"|"stale" }
  degradedReasons: string[]
}
```

- 只读；运维与治理共用。`degraded` 时仍可 status/verify，checkpoint 返回 `E_READ_ONLY` 或 `E_UNDECIDABLE`（见 §五）。

---

## 四、错误码表（v0）

| code | HTTP 类比 | 含义 | 可重试 | 备注 |
|---|---|---|---|---|
| `E_INVALID_ARG` | 400 | 参数/枚举/路径非法 | 否 | 路径逃逸必须拒 |
| `E_NOT_ATTACHED` | 503 | 服务未 attach / 未就绪 | 是（指数退避） | 启动竞态 |
| `E_UNKNOWN_SESSION` | 404 | 无该会话登记 | 否 | |
| `E_CP_NOT_FOUND` | 404 | cpID/messageID 无对应 cp | 否 | |
| `E_STALE_ROOT` | 409 | expectedRoot 与当前 head 不符（CAS 失败） | 是（读新 head 重试） | 集群/并发写核心 |
| `E_WRITER_FENCED` | 409 | 租约/epoch 已被新 writer 接管 | 否（重连新 writer） | 旧 writer 必须自停 |
| `E_CONFLICT` | 409 | rollback 存在冲突路径（结果里带列表） | 否（人工/策略） | **不覆盖他人写** |
| `E_PARTIAL` | 200/206 | 已成功但覆盖不完整（结构化，不是故障） | 可选 | 必须发事件，不得静默 |
| `E_UNDECIDABLE` | 409/503 | 证据不足（journal 尾部损坏、DB 不可读、越界） | 否 | 三值状态第三值 |
| `E_QUORUM_UNAVAILABLE` | 503 | cluster GC 无多数派 | 是 | 宁停不误删 |
| `E_LEASE_HELD` | 409 | GC/写入租约被他实例持有 | 是 | |
| `E_BLOB_MISSING` | 500 | 引用 blob 不存在（I1 违约/损坏） | 否 | 高危，进 verify/告警 |
| `E_DEADLINE_EXCEEDED` | 504 | strict checkpoint 未在 deadline 内追平 | 是 | 退化为 partial |
| `E_READ_ONLY` | 503 | degraded 只读态拒绝写 | 是（恢复后） | |
| `E_IDEMPOTENCY_KEY_REUSED` | 409 | 同 callID 但 payload 不同 | 否 | 防止"改名重放" |
| `E_VERSION_MISMATCH` | 400 | schema/协议版本不兼容 | 否 | |

错误对象统一形状：

```
Error { code; message; retryable: bool; details?: {path?, cpID?, conflicts?, watermark?, partition?}; auditSeq?: u64 }
```

---

## 五、生命周期与崩溃恢复（v0；M4-a 细化）

### 5.1 状态机

```
starting ──recover_ok──▶ attached ──lease_lost/stream_gap/store_error──▶ degraded
   │                         ▲                                             │
   └──recover_fail──▶ degraded└──────────recovered─────────────────────────┘
attached/degraded ──stop()──▶ stopped
```

| 状态 | 允许 | 拒绝 |
|---|---|---|
| starting | 内部 recover/verify | 全部外部 API（E_NOT_ATTACHED） |
| attached | 五 API 全开 | — |
| degraded | status/verify；rollback（仅当本地 root+blob 可读）；checkpoint 视原因 | gc、cluster 写、需要 quorum 的操作 |
| stopped | status（只读） | 其余 |

attach 语义（Route B 关键）[源码 REPORT §7.1]：
- **先 attach 再跑会话**；若漏 attach，首 checkpoint 必须标 `partial`（`attach_gap`），不得冒充 complete。
- v1/v2 双适配：v1 `message.part.updated.1`（running 态含 input）；v2 `session.next.tool.*`。[源码 C-8]
- `/sync/history` 回放可补 attach 前窗口；补不齐则 `partial`。

### 5.2 recover() 伪代码

```
recover():
  # 1. 清理半成品
  for f in blobs/tmp/*: remove(f)
  # 2. 找最后一个"root 存在且 registry CRC 通过"的 cp
  reg = last_valid_checkpoint()
  if reg == null:
     tree = empty(); jseq = 0; state = "empty"; conf = undecidable  # 需 baseline
  else:
     tree = load_tree(reg.root); jseq = reg.jseqHi; conf = reg.confidence
  # 3. 重放 journal 尾部（确定性；遇 CRC 坏即截断到上一条）
  tail = journal.scan(after=reg.jseqHi)   # stop at first bad CRC
  for rec in tail: tree.apply(rec); jseq = rec.jseq
  truncate_journal_after(jseq)
  # 4. 未结算 intent（intent 先于副作用 durable）
  for it in open_intents:
     h = hash_file(it.path) if exists else ABSENT
     if h == it.after: adopt(it)            # 已写
     elif h == it.before: discard(it)       # 未写
     else: uncertain.add(it.path)           # unknown_effect → partial
  # 5. 后台校验
  verify_async(uncertain ∪ confidence != exact)
  full_stat_verify_async()
  # 6. 租约/fencing
  lease = acquire_or_fence(instanceID)
  return RecoveryReport{reg, jseq, uncertain, conf, leaseEpoch}
```

崩溃点与处置（REPORT §4.8）：

| 崩溃点 | 盘上状态 | 恢复动作 | 是否 GC |
|---|---|---|---|
| blob tmp 半写 | tmp 半文件 | 删除 tmp | 否 |
| blob 已 rename、未 append journal | 孤儿 blob | 旧 root 可用；mark/sweep | 是 |
| journal 记录半写 | 尾部 CRC 失败 | 截断上一条完整记录 | 否 |
| 节点已写、root 未发布 | 不可达节点 | 旧 root 可用；标记不可达 | 是 |
| root 已 replace | 新 root | 直接可用 | 视保留 |
| intent 已落盘、settle 缺失 | 磁盘可能已写 | `hash==after` 采纳 / `==before` 丢弃 / 否则 partial | 否 |

### 5.3 幂等键

| 键 | 作用域 | 用途 |
|---|---|---|
| `callID` | 单请求 | 重投返回首次结果；同 key 不同 payload → E_IDEMPOTENCY_KEY_REUSED |
| `oid` | 内容 | CAS 去重；`H(content)`；blob 写幂等 |
| `cpID` | checkpoint | 内容寻址 / registry 主键；重复发布同一 cp 安全 |
| `opID` | rollback | 回滚操作审计 ID；同 callID 同 opID |
| `leaseID/epoch` | 集群 | writer fencing；旧 epoch 写被拒 |

### 5.4 审计日志字段

`AuditRecord { auditSeq:u64, ts, actor:"human"|"governance"|"service"|"rollback", op, session?, cpID?, opID?, callID, paths?, result, confidence, details? }`
- append-only；与 journal 同源 fsync。
- 回滚自身必须留审计（谁、对哪个 cp、哪些路径、冲突集）。

---

## 六、Madoka 集成（v0；M4-b 细化）

- **服务注册**：崔判官服务 = Madoka 抽象层机械化子部分，独立进程（sidecar）优先；注册到 Madoka 的 service registry（配置文件 + 状态探针）。
- **配置**：建议新增 `.eureka/config/snapshot.schema.json`（或 settings 的 `snapshot` 段），字段：`enabled`、`mode: "sidecar"|"in-process"`、`endpoint`、`scope.exclude[]`、`retention{keepCps,minAgeSec,keepPreRisk}`、`checkpoint.grid{riskPre,periodicSec,deltaK}`、`cluster{enabled,store,quorum,leaseTtlSec}`、`confidence{allowPartial}`。
- **多实例**：dev = 一个机器级 sidecar 跨 5 进程；产品 = 每项目/每实例一个服务或共享集群服务。
- **三点解耦**：治理三族调用链**不内联** snapshot；五点只调 `checkpoint(seq,boundary)`（异步、非阻塞）；不得在 Geass/Homura/GN-004 的执行体里 await 全树捕获。
- **五点映射**（详见 M4-b）：Geass 始（提交前）、Geass 末（契约裁决后）、Homura 始（状态写前）、Homura 末（锚点写后）、GN-004 始（审查前）。
- **f28 语义对齐**（不得重开 DJCT）：
  - f28 `revert(messageID)` → `rollback(back, target=messageID, mode=paths)`；返回 `conflicts` 给渲染层。
  - f28 `unrevert` → `rollback(forward, target=head)`（恢复被回滚的消息/文件），或取消 staged（未 commit）回滚。
  - 幂等键：f28 的 `request_id`/`messageID` 与崔判官 `callID`/`cpID` 同源构造；重复 revert 收敛到同一 opID。
  - 冲突：f28 不再是 git checkout 静默覆盖；`E_CONFLICT` 必须呈现在 UI。
  - `partial`：f28 回滚若遇 bash 未知效应，返回 partial 并由治理 L2 提示人类。

---

## 七、集群化（v0；M4-c 细化）

### 7.1 共享 CAS
- 布局：`<shared>/blobs/<oid[0:2]>/<oid>`，write-once；两阶段 `tmp→fsync→rename`；对象存储用条件 PUT（If-None-Match）。
- 去重：跨会话/跨实例天然按 oid；节点（tree node）也可共享。
- 一致性：blob 不可变 ⇒ 无锁；root/journal 是可变面，需 CAS/租约。

### 7.2 分布式 GC
- 根集 = 所有实例保留 cp roots ∪ open intents ∪ 活跃租约。
- 需要 **GC 租约 + 多数派**；generation 单调；mark 后持久化再 sweep；grace 期内不删。
- 分区少数派 **禁止 GC**（`E_QUORUM_UNAVAILABLE`）；宁可空间涨，不可删可达。

### 7.3 跨实例安全点（分布式 checkpoint）
- 同一 worktree 多进程：**单写者 journal + writer fencing（lease/epoch）**；其他进程只提交 intent/checkpoint 请求。
- 不同 worktree/实例：checkpoint DAG（`parent[]`）；全局逻辑序 = `(epoch, instanceID, jseq)`；跨实例 checkpoint = 各参与者 watermark 的 barrier，root 仍按 worktree 分治。

### 7.4 多写者并发
- 同路径：per-path 锁（参考 `core/file-mutation.ts` KeyedMutex）+ 版本 CAS；rollback 守卫。
- root：`UPDATE meta SET root=?, version=version+1 WHERE version=?`，失败 rebase 重放 O(Δ·depth)。
- writer：epoch 单调；旧 writer 收到 `E_WRITER_FENCED` 必须停写（防脑裂）。

### 7.5 分区 CAP 取舍
| 操作 | 取舍 | 行为 |
|---|---|---|
| checkpoint | AP | 本地可发布，标 `partition=minority`/`stale-root` |
| rollback | 需新鲜 root | expectedRoot 不符 → `E_STALE_ROOT`，不盲回滚 |
| verify | 本地 | 只验证本地证据 |
| gc | CP | 无 quorum → 拒绝 |
| status | 本地 | 显式暴露 partition |

---

## 八、dev vs 产品（v0；M4-d 细化）

| 维度 | dev（本工程） | 产品 eureka |
|---|---|---|
| 拓扑 | 5 进程同 worktree | 单实例多会话（可集群） |
| git 历史 | 无 commit，HEAD 不存在 | 真实仓，可 seed |
| F | 42,847（scope 后 ≈13,016/8,542/~1.7k） | 10²–10⁵ |
| bootstrap | overlay 0（首写可能 UNKNOWN→partial） | O(F) 一次（git seed） |
| 事件 | v1 为主（`message.part.updated.1`） | 可 v2 |
| 服务形态 | 机器级 sidecar 跨 5 进程 | 随包 sidecar / in-process |
| 配置 | `.opencode/opencode.json`（现 snapshot:false） | 随包默认 + 项目配置 |
| 回滚消费者 | f28 未接线 | f28 在建 |
| watcher | flag 默认 false | 可随包开启 |

可搬：O(Δ)、watermark、守卫式回滚、CAS/树、稀疏保留；不可搬：dev 绝对毫秒数/双实例/无 git 前提/5 点频率。

---

## 九、施工顺序（v0；M4-d 细化 ≥6 步）

> 不是 MVP 降级，是依赖排序；每步都必须可机判验收。

| 步 | 内容 | 可机判验收（示例） |
|---|---|---|
| S1 | 单实例 sidecar：journal/CAS/tree + checkpoint/rollback/verify/status | 契约测试全绿；70k Δ≤10 checkpoint ≤40ms；kill -9 注入后 recover 无悬空引用；rollback 冲突红先证 |
| S2 | 接入治理五点 + f28 revert/unrevert 对齐 | 5 点各发 `cp.published`；partial→EC-6 L2；revert(messageID) 幂等；conflict 409；unrevert forward |
| S3 | 稀疏保留 + 本地 GC（mark/sweep/retention） | N 轮 GC 后所有保留 cp 可达（不变量测试）；dry_run diff=0；SA 达标 |
| S4 | 共享 CAS + 多实例（同机/共享卷） | 两实例同 worktree 单 journal 无重复计数；去重率；lease 丢失→旧 writer E_WRITER_FENCED |
| S5 | 分布式 GC + 分区语义 | 少数派禁止 GC；quorum GC 无可达删除；分区恢复对账；stale-root 可见 |
| S6 | 红队回归（R1 全场景） | 投机投毒/预测错误/半写/并发/恶意 bash 全部 fail-safe；无静默 complete；红先证留档 |
| S7 | 周期校验 + 冷压缩/纠删码 + 550k 外推 | 全量 verify 不阻塞；压缩率/恢复时间达标；550k 未实测标注 |
| S8 | 产品打包 + 升级/回退演练 | 随包 sidecar 启停；f28 回退到原生能力可用；升级不改契约 |

---

## 十、失败模式 / 边界（v0）

| # | 失败模式 | 处置 |
|---|---|---|
| F1 | attach 前写未捕获 | 首 cp 标 partial（attach_gap）；`/sync/history` 补 |
| F2 | bash/外部写 effect 未知 | watcher 触发 + 哈希核对；必标 partial |
| F3 | 半写（物理撕裂） | `hash(disk)!=after` → conflict/partial；不冒充 complete |
| F4 | journal 尾损坏 | 截断到上一条完整记录；不丢已提交 root |
| F5 | blob 丢失 | E_BLOB_MISSING；verify 告警；I1 违约高危 |
| F6 | 并发同路径写 | per-path 锁 + CAS；rollback 守卫 |
| F7 | 脑裂/租约丢失 | writer fencing；旧 writer 自停 |
| F8 | GC 与写并发 | grace + 根集含 open intents/租约；宁停不误删 |
| F9 | 分区 | checkpoint 可用但标 stale；GC 停 |
| F10 | 治理层把 partial 当成功 | API/事件强制 partial 结构化；EC-6 L2 |

---

## 十一、未判定（Top，随叶收敛）

| # | 项 | 缺什么 |
|---|---|---|
| U1 | f28 侧是否接受「revert 改用崔判官引擎、冲突显性化」的语义变更 | f28 归属方裁决 |
| U2 | 五点各自的确切调用点/seq 语义（Geass 末是否等于接受） | M4-b 源码/运行期证据 |
| U3 | 多写者真实并发（同 worktree 5 进程）未实现未测 | 原型 + 压测 |
| U4 | 550k 规模 CAS/树/GC 实测 | 本机纪律限制（单次≤5min） |
| U5 | 分布式 checkpoint 的全局序与 DAG 收敛证明 | 形式化 + 故障注入 |
| U6 | 产品打包形态（sidecar 生命周期、升级） | 产品架构裁决 |
| U7 | 真实掉电下 root/目录项持久性 | power-cut 实验（未做） |

---

## 十二、与基线冲突 / 更正

| # | 冲突 | 处理 |
|---|---|---|
| X1 | 总基线「产品默认关快照」与 f28 在建回滚冲突 | 本设计取「默认开、稀疏 checkpoint」；不再以关快照为产品默认（需人类裁决） |
| X2 | f28 现 revert **实际走 v1**（`opencode/src/session/revert.ts` → v1 `snap.track/restore/diff`；handler `handlers/session.ts:12,81`）；v2 未接路由。v0 旧表述「f28 用 v2 全树 capture」据此更正。成本仍随 F | 改为消费崔判官 cp/rollback；**替换对象 = v1**，接口形状保持（见 §十五） |
| X5 | 配置键双源分叉：v1 读 `snapshot`（`opencode/src/snapshot/index.ts:167-170`），v2 读 `snapshots`（`core/src/snapshot.ts:124-127`） | 施工 S1 先做「开关单点化」，再迁移；过渡期双读并显式告警 |
| X6 | 基线 §14.10「MVP / North Star 两档」与人类裁决 7「不做 MVP」冲突 | 本设计只保留施工顺序（S1–S8），不设降级交付档 |
| X3 | v1 `snapshot/index.ts` 的 `restore` 是整树 checkout（覆盖他人） | 崔判官用守卫式逐路径；旧 API 保留但新路径不调用 |
| X4 | `snapshot:false` 为当前止血配置 | 北极星目标为常开；过渡期可保留开关 |

---

## 十三、叶分工与 task_id 台账

| 叶 | 写面 | 独立闭合判据（机判） | task_id（逐字） | 状态 |
|---|---|---|---|---|
| M4-a | `M4_a.md` | 五 API 签名/错误码/生命周期/崩溃恢复齐；每条接口带源码行号；错误码表 ≥12 | `ses_e6376dc4cffeCO3qGD0cRfl4qs` | 已回（23 错误码 / 10 崩溃点 / 6 幂等键 / 4 态） |
| M4-b | `M4_b.md` | 五触发点→checkpoint 映射表；f28 revert/unrevert↔rollback 映射表；配置 schema 草案 | `ses_e6376bde4ffeAdIlAtLsDXLy3Z` | 已回（五点行号经函数定义核验；f28 实际 v1 更正） |
| M4-c | `M4_c.md` | 共享 CAS/分布式 GC/分区三方案各含失败模式与判据 | `ses_e63733d93ffeqeFrrtzUidIWO5` | 已回（write-once CAS / GC 租约+全成员 ack / CAP 逐操作） |
| M4-d | `M4_d.md` | dev/产品差异表 + ≥6 步施工顺序（每步可机判） | `ses_e63732570ffeZe387NaPZbVfRt` | 已回（16 行差异表 / S1–S8） |

---

## 十四、索引

- 组级契约：`test_reports/investigation/cui_panguan_northstar_20261102/M0_contract.md`
- 人类裁决：`.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md`
- 总基线（§14 DJCT）：`.trae/documents/20261102_模块0_调研总基线_快照与回滚.md`
- 单次算法方案：`.trae/documents/20261102_模块0_快照单次算法方案.md`
- 算法报告 §4/§6/§7/§8：`test_reports/investigation/snapshot_algo_20261102/REPORT.md`
- 源码：`opencode/packages/opencode/src/snapshot/index.ts`、`packages/opencode/src/session/processor.ts:111/:434/:445/:467`、`packages/core/src/snapshot.ts`、`packages/core/src/session/revert.ts`、`packages/core/src/git.ts`、`packages/core/src/event.ts`、`packages/core/src/file-mutation.ts`、`packages/core/src/patch.ts`、`packages/core/src/filesystem/watcher.ts`、`packages/core/src/database/sqlite.node.ts`
- f28：`.trae/specs/f28-capability-fusion/{spec.md,note.md,tasks.md,topology.md,checklist.md}`；U0：`modules/模块0_核适配层/u0_session_capability_bridge.py`

---

## 十五、v1 收敛（四叶复核后；本节优先于前文冲突处）

> 本节收口四叶结论，供 GL-CUI-NS 闸门包直接引用。前文若与本节冲突，以本节为准（前文旧表述保留可回溯）。

### 15.1 五 API 最终签名要点（M4-a）

| API | 签名要点 | 幂等键 | 关键错误 |
|---|---|---|---|
| `checkpoint` | `{session,seq,boundary,policy,onDeadline,deadlineMs,expectedRoot,forcePublish}` → `{cpID,root,jseqLo/Hi,qEvent/qWrite/qEffect,confidence,uncertain,openIntents,deduped}` | `callID→cpID`（内容寻址） | `E_DEADLINE_EXCEEDED`（policy=error 时）/ `E_STALE_ROOT` |
| `rollback` | `{session,direction,CPSelector(恰一),mode,paths?,expectedRoot?,onConflict,actor,reason}` → `{opID,targetCp,range,reverted,skippedAlready,conflicts,dryRun,opRecordOid}` | `callID→opID`；`opID=cap.<cap>:<sid>:<target>` | `E_CONFLICT` / `E_STALE_ROOT` / `E_ROLLBACK_REQUIRES_HUMAN` |
| `verify` | `{scope,mode,cpID?,paths?,deep,includeOrphans,deadlineMs}` → `{jobID?,finished,checked,mismatches,orphans,missing,truncated}` | `callID`（只读+审计） | `E_BLOB_MISSING` / `E_JOURNAL_CORRUPT` |
| `gc` | `{scope,mode,retention,graceSec,quorum?,leaseID?,maxDurationMs}` → `{jobID?,generation,marked,sweptBlobs/Nodes,freedBytes,skippedLeases/Young}` | `callID`；`generation` 重跑幂等 | `E_QUORUM_UNAVAILABLE` / `E_LEASE_HELD` / `E_GC_GENERATION_STALE` |
| `status` | `{session?,includeStats,includeCluster,jobID?,opID?}` → `{service,session?,store?,cluster?,job?,op?,degradedReasons,lastRecovery}` | 只读 | `E_NOT_ATTACHED` / `E_SERVICE_STOPPED`（降级可用） |

**错误码 23 条（M4-a，合并 v0 后）**：`E_INVALID_ARG`、`E_PATH_ESCAPE`、`E_VERSION_MISMATCH`、`E_ROLLBACK_REQUIRES_HUMAN`、`E_UNKNOWN_SESSION`、`E_CP_NOT_FOUND`、`E_NOT_ATTACHED`、`E_SERVICE_STOPPED`、`E_STALE_ROOT`、`E_STALE_ATTACH`、`E_WRITER_FENCED`、`E_CONFLICT`、`E_IDEMPOTENCY_KEY_REUSED`、`E_LEASE_HELD`、`E_GC_GENERATION_STALE`、`E_PARTIAL`、`E_DEADLINE_EXCEEDED`、`E_READ_ONLY`、`E_UNDECIDABLE`、`E_QUORUM_UNAVAILABLE`、`E_LEASE_EXPIRED`、`E_BLOB_MISSING`、`E_JOURNAL_CORRUPT`、`E_INTERNAL`（24 条，含分型）。`partial` 是**成功但覆盖不全**的结构化结果，不是故障；`undecidable` 不冒充成功。

**提交序（M4-a 细化）**：`blob tmp→fsync→rename→fsync(dir) → journal fsync → registry(prepared)+audit fsync → ROOT 原子替换（唯一提交点）→ committed 前滚`；重启时 prepared 行丢弃或前滚可判定。

### 15.2 五触发点 → checkpoint（M4-b；函数定义行号已核验）

| # | boundary | 源码落点（函数定义） | 必打 | 置信/降级 |
|---|---|---|---|---|
| 1 | `geass.start` | `u0_governance_consumer.py:2082` `_dispatch_geass_for_submission` → `:1110` `_spawn_geass`（`dispatch_started` 前） | 是 | complete；失败→`cp_gap`，不阻塞 |
| 2 | `geass.end` | `:2167` `_settle_submission_terminal`（终态结算/回执） | 是 | complete/partial（bash 未知效应） |
| 3 | `homura.start` | `:2099` `_dispatch_homura_for_submission` → `:984` `_dispatch_homura` → `:845` `_spawn_homura` | 是 | complete/partial（attach_gap） |
| 4 | `homura.end` | `:919` 终态观察 + `:632` `_write_checkpoint_anchor` + `:2167` 结算 | 是 | complete；锚点写失败→undecidable |
| 5 | `gn004.start` | `:2113` `_dispatch_gn004_for_submission` → `:1245` `_spawn_gn004` | 是 | complete/partial；不阻塞 |

> 关键语义：`seq` = as-of 事件流逻辑序号（非 wall-clock）；五点不产生 `messageID`，用 `anchorRef`（submission_id / checkpoint_ref）。**调用解耦**：执行体只入队即返回，不 await 捕获，cp 失败不传播为治理失败。

### 15.3 f28 对齐（M4-b；**实际消费 v1**，不重开 DJCT）

| f28 | 崔判官 | 说明 |
|---|---|---|
| `revert(messageID)` | `rollback(back, target=messageID, mode=paths)` | `opID=cap.revert:<sid>:<messageID>`；cpID = 序号 ≤ message 的最近 cp |
| `unrevert(session)` | `rollback(forward, target=pre-revert cp)` | 恢复被回滚路径；无 staged 则 no-op |
| 冲突 | `conflicts[]` | `onConflict=report` → 200+conflicts+partial；`abort` → 409 `E_CONFLICT`；**禁止静默覆盖/吞成功** |
| 幂等 | 机制层单点派生 `cap.<cap>:<sid>:<target>[:requestID]` | 桥不做拼接，只做同源校验；渲染只传参数 |

> 替换对象 = **v1**（`opencode/src/session/revert.ts` + `snapshot/index.ts`）；v2 保留为未来。接口形状不变，仅底层引擎 + 新增冲突返回。

### 15.4 集群三难点（M4-c）

| 难点 | 方案要点 | 失败判据 |
|---|---|---|
| 共享 CAS | 全局 `blobs|nodes/<oid[0:2]>/<oid>` write-once；本地/共享 FS `tmp→fsync→rename(+dir fsync)`；对象存储 `If-None-Match:*`；node 不入共享 sqlite；损坏 quarantine | 同内容多份 / 半写可见 → fail |
| 分布式 GC | 根集 = 保留 cp roots ∪ journal 尾 ∪ open intents ∪ 租约 pins ∪ in-flight rollback ∪ 脑裂双方；mark→持久化 digest→sweep；两代观察 + grace（按未标记代数）；**gc 租约 + 全成员 ack**；少数派硬停 | 可达 blob 被删 / 少数派执行 GC → fail |
| 分区 / 脑裂 | checkpoint/verify/status = AP（本地 + `partition=minority` 标记）；rollback = CP（`E_STALE_ROOT`）；gc = CP（`E_QUORUM_UNAVAILABLE`/`E_LEASE_HELD`/`E_DIVERGENCE`）；双 root 全保留 + `cluster.divergence`，heal 按 parents 求共同祖先，**绝不自动覆盖** | 自动 LWW 覆盖 / 静默丢一侧 root → fail |

多写者：同 worktree 永不多写者 journal——epoch 独占创建；append/publish 前校验 current；旧 writer `E_WRITER_FENCED` 即停；root 版本文件独占创建（真 CAS）；disjoint 冲突 rebase O(Δ·depth)，相交 `E_CONFLICT`。`KeyedMutex` 仅进程内（`file-mutation.ts:71-73`），跨进程靠单写者 + OS 原子替换。

### 15.5 施工顺序（M4-d；8 步，每步可机判）

| 步 | 内容 | 可机判验收（摘要） | 回退点 |
|---|---|---|---|
| S1 | 单实例 sidecar + 五 API + 开关单点化 + v1/v2 Adapter | 契约全绿；70k Δ0≤10ms/Δ≤10≤40ms/Δ100≤300ms；6 类崩溃注入 `missing=0`；冲突不覆盖红先证 | `snapshot.enabled=false` |
| S2 | 治理五点 + f28（**v1 引擎替换**） | 单 submission 恰 5 boundary/5 `cp.published`；cp 失败不阻塞；revert 同 opID；冲突 200+conflicts/409；unrevert=forward | 移除调用点，f28 回落 v1 |
| S3 | 稀疏保留 N=7/30/90 + 本地 GC | 10 代 GC 保留 cp 全可达；dry_run 集==实扫集；SA ≤0.10(N=50)/≤0.03(N=200) | 关 GC 调度 |
| S4 | 共享 CAS + 多实例 | 同内容 1 份；第二 writer `E_LEASE_HELD`/`E_WRITER_FENCED`；5 写者 journal CRC 全绿；同路径冲突不覆盖 | `cluster.enabled=false` |
| S5 | 分布式 GC + 分区 | 少数派 `E_QUORUM_UNAVAILABLE` 且删除=0；quorum GC 可达集不变；mid-sweep 同代幂等；`E_STALE_ROOT` 不盲回滚 | 关集群 GC |
| S6 | 红队回归（R1） | 五类攻击 fail-safe；无静默 complete；每案 RED+GREEN | 冻结发布，回 S5 末 |
| S7 | 周期校验 + 冷压缩/EC + 550k 外推 | 全量 verify 时 cp p95 劣化≤10%；压缩/EC 回读哈希一致；550k 标不可判定 | 关压缩/EC |
| S8 | 产品打包 + 升级/回退演练 | 随包启停 + `/healthz` 200；升级双读+备份还原；服务停机后 f28 回落可用；MAJOR 拒绝 | 卸载新 sidecar，回旧二进制 |

### 15.6 未判定 Top5

1. 五点 hook 的**实际插入代码**（函数已定位，但当前无 checkpoint 调用点；需施工 S2 落点）。
2. f28 是否接受「冲突显性化 + 引擎替换」的语义变更（f28 归属方裁决）。
3. dev 5 进程真实并发写 / 多写者协议未实现未测。
4. 550k 规模 CAS/树/GC 实测（本机单次≤5min 纪律）。
5. 真实掉电 / 网络盘下 ROOT rename + 目录 fsync 持久性；对象存储条件 PUT 一致性差异。

### 15.7 需人类裁决点（≤3）

1. **f28 替换路径**：原地替换 v1 引擎（推荐）vs 迁移 v2 vs 双轨过渡。
2. **产品服务形态**：随包 sidecar（推荐）vs in-process；以及产品默认是否常开（与 f28/止血口径）。
3. **开关单点化时点**：`snapshot`（v1）/`snapshots`（v2）双键统一，涉及共享配置热改与跨支线窗口。

### 15.8 复核声明

- 四叶均只写各自 `M4_x.md`，未改源码/锚点/规则；本 lead 已复核文件存在、篇幅、关键源码引用（`handlers/session.ts:12,81`、`u0_governance_consumer.py` 函数定义行号、`core/snapshot.ts`、`opencode/src/snapshot/index.ts`）。
- **b 叶五点行号经函数定义核验为真**（`_dispatch_geass_for_submission` L2082 等）；「现无 checkpoint 调用点」为其自报未判定项，非虚构。
- 本文件不构成闭合；无人类裁决前不得进入施工。
