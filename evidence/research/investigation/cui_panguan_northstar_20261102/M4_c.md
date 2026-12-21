> 归属：M4-c
> 证据等级约定：[实证]/[源码]/[推断]/[设计]/[不可判定]
> 性质：设计研究，不构成闭合

# M4-c · 集群化：共享 CAS / 分布式 GC / 跨实例安全点 / 多写者并发 / 网络分区

> 起点 = `M4_architecture.md` §七（6 行提要）。本文把它展开为可实现协议，并补齐失败模式与可机判判据；**不宣称闭合**。
> 写面：仅本文件。源码只读；未启停 dev/核/桥；未 kill；未调用 question。
> 术语沿用 `M0_contract.md` §2（CAS / manifest / root / journal / jseq / cp / RPO / RTO / SA），不另造同义词。

## 〇、结论

**一句话：集群化不新增第二套正确性模型——它把单机的三条不变量（I1「blob 先于 journal」、I2「journal 先于 root」、守卫式逐路径回滚）原样抬升为「写一次对象 + 单写者日志 + 带 epoch 的 root CAS + 完整根集的 GC」；凡抬升不了的一律显式降级（partial / stale-root / partition=minority），绝不静默。**

关键结论（每条均给等级；协议细节见对应节）：

| # | 结论 | 等级 |
|---|---|---|
| C1 | 共享 CAS = 全集群唯一的 **write-once 对象命名空间**；blob 与 node 都内容寻址，而 **root / journal / 租约是可变面**，必须 CAS / 租约保护。 | [设计]（对齐 REPORT §4.1 :220-223） |
| C2 | 可移植原子原语只有三种：本地/共享 FS 的 `tmp→fsync→rename(+dir fsync)`、对象存储的条件 PUT（`If-None-Match:*`）、共享 FS 的独占创建（`O_CREAT\|O_EXCL`）。epoch 分配与 root CAS 都以「独占创建」为底座。 | [设计] |
| C3 | GC 必须同时满足「**完整根集 + 租约 + 多数派 + 两代观察**」；分区少数派一律停 GC——宁空间上涨，不删可达。 | [设计]（M4_architecture §7.2 :347-350） |
| C4 | **同 worktree 不做多写者 journal**：单写者 + epoch 分配 + root CAS；旧 writer 收 `E_WRITER_FENCED` 即自停。 | [设计] + [源码] `sync/README.md:29-33` |
| C5 | **跨 worktree 不做全局合并树**：checkpoint 是 per-worktree root 的复合体；barrier 收齐各参与者 watermark；全局序 `(clusterEpoch, instanceID, jseq)` 只用于记账与 tie-break，不冒充因果序。 | [设计] |
| C6 | 脑裂 = **双 root 保留 + 显性 divergence 事件 + 阻塞 GC**；绝不自动覆盖，绝不删任何「已提交」分段。 | [设计] |
| C7 | CAP：`checkpoint`/`verify`/`status` = AP（本地可用 + 显式标记）；`rollback` = CP（新鲜 root 守卫）；`gc` = CP（quorum）。 | [设计] |
| C8 | 多写者并发的真实边界：`KeyedMutex` **只在进程内有效**；跨进程互斥只能靠「单写者服务 + OS 级原子替换 / 独占创建」，不能靠它。 | [源码] `file-mutation.ts:71-73,78-83`；`keyed-mutex.ts:20-39` |

关键数字（不混级）：

| # | 数值 | 来源 | 等级 |
|---|---|---|---|
| N1 | CAS 分片 256 目录（`oid[0:2]`）；blob 布局 `blobs/<oid[0:2]>/<oid>` | REPORT §4.1 :220 | [实证]（原型已验证） |
| N2 | 树 diff（rebase 的量级参照）Δ=1/10/100 → 0.54 / 1.02 / 8.35 ms | REPORT §4.6 :324 | [实证] |
| N3 | 租约 TTL 默认 30s（心跳 TTL/3） | M4_b 配置 schema `cluster.lease_ttl_sec` :187 | [源码]（字段）/[设计]（取值） |
| N4 | GC grace 默认 3600s、`minGenerations` 默认 1 | M4_a §2.4 :324-326；M4_architecture §3.4 :189 | [源码]（字段）/[设计] |
| N5 | checkpoint 发布 O(1)，Δ=0 时 6.39ms | M0 B1 / REPORT §4.6 :322 | [实证] |

### 〇bis、结构对照（对应交付要求的七项）

| 要求 | 本文位置 |
|---|---|
| ①结论 | §〇 |
| ②证据 | 全文行内 `[实证]/[源码]/[推断]/[设计]/[不可判定]` + §十索引 |
| ③接口 / 表 | §1.3 / §1.7 / §2.1-2.4 / §3.1-3.3 / §4.2 / §5.1 / §六 |
| ④失败模式 | §1.8 / §2.8 / §3.4 / §4.6 / §六 |
| ⑤未判定 | §七 |
| ⑥与基线冲突 | §八 |
| ⑦索引 | §十 |

---

## 一、共享 CAS

### 1.1 命名空间与布局

```
<cluster_store>/
  blobs/<oid[0:2]>/<oid>              # 文件内容，write-once
  nodes/<oid[0:2]>/<oid>              # 树节点，write-once（与 blob 同构，不同前缀）
  journals/<journalID>/journal.log    # append-only（可变面，单写者）
  roots/<worktreeID>/v<version>.json  # 每次发布一个不可变版本文件（root CAS 记录）
  roots/<worktreeID>/current.json     # 指针（原子替换）
  cps/<cpID>.json                     # checkpoint 注册表行（不可变）
  leases/<name>/epoch-<n>.json        # epoch 分配（独占创建）
  leases/<name>/current.json          # 当前持有者指针（原子替换）
  pins/<leaseName>/<oid>              # 租约保护集
  gc/<gen>.digest | gc/state.json     # GC 代与状态
  quarantine/<oid>.<ts>               # 损坏对象隔离
  service-<instanceID>.json           # 实例登记/心跳
```

- 分片采用 `oid[0:2]` = 256 个目录；[设计]，对齐 REPORT §4.1 :220 的 `blobs/<oid[0:2]>/<oid>`（该布局已在 L-CORE 原型使用 [实证]）。
- `worktreeID = H(realpath(worktree))`；该派生方式与核现有「per project + worktree 派生 gitDirectory」一致：[源码] `snapshot.ts:97-98`（`Hash.fast(worktree)`）。
- `journalID = H(worktreeID)`：**一个 journal 只有一个合法写者**（§三）。
- node 与 blob 分前缀但共用同一内容寻址规则：`nodeID = H(serialize(DirNode))` [源码/设计] REPORT §4.1 :205 ⇒ **节点也能跨实例去重**。
- **不用共享 sqlite 作 node 库**：核的 sqlite 串行化是进程内 `Semaphore.make(1)` [源码] `sqlite.node.ts:115`，WAL 只是单连接 PRAGMA [源码] `sqlite.node.ts:159`；跨进程/跨机共享一个 sqlite 文件没有本工程的加锁保证，WAL over 网络卷不可依赖 [推断]。共享节点一律走文件 CAS；本地可加 sqlite 作**只读缓存**。

### 1.2 write-once 语义

- `put(o, content)`：若 `o == H(content)` 且目标不存在 → 原子写；若已存在 → 校验 `size` 相符即视为成功（paranoid 模式可重算哈希）。**永不覆盖**。
- 同 `oid` 不同内容 = 碰撞或损坏：不覆盖，写入 `quarantine/`，返回 `E_BLOB_MISSING` 并告警 [设计]（对齐 M4_a §6.1 `oid` 行 :635）。
- 直接收益：读者免锁；同对象并发写幂等；GC 只需判「是否可达」，无需判「是否正在被改」。
- 节点的 write-once 还携带结构共享红利：未变子树直接复用旧 nodeID [实证] REPORT §5.4 :412。

### 1.3 两阶段原子写（三种后端）

| 后端 | 两阶段实现 | 可见性时刻 | 约束 |
|---|---|---|---|
| 本地盘 | `write tmp/uuid` → `fsync(file)` → `rename(tmp, final)` → `fsync(parent dir)` | rename + dir fsync 之后 | Windows 用 `os.replace`/`ReplaceFile`；部分平台不支持目录 fsync → 退化为 rename + 存在性校验 [不可判定] |
| 共享 FS（SMB/NFS） | 同上；**目录 fsync 可能不被服务端支持**；同目录 rename 仍原子 | 同 rename | 需 close-to-open 一致性；读端遇 ENOENT 必须短重试后判 missing [推断] |
| 对象存储 | 单次 PUT（对象级原子）；write-once 用 `If-None-Match: *`；412 = 已存在 | PUT 返回成功后 | 无 rename / fsync；**LIST 可能最终一致 → GC 禁用 LIST 做 mark**；读后写一致性因厂商而异 [不可判定] |

- 两阶段写与单机 I1 同构：**对象先持久，引用（journal / root）后发布** [实证] REPORT §4.2 :225-229。
- 崩溃残留 `tmp/*` 半文件由启动清理删除 [实证] REPORT §4.8 :344——它与 GC 是两条独立清理路径。

### 1.4 跨实例可见性

- 读者只信任「已存在且 size/hash 校验通过」的对象；root 未读到 → 一律用上一个 committed root。
- 因 root 在对象持久之后发布（I1+I2），**看见 root 就应看见其引用对象**；若出现「root 可见而 blob 不可见」，唯一合法处置是 `E_BLOB_MISSING` → verify 深检 → **不回退 root、不静默**。
- 对象存储读后写可能延迟：发布 root 前对关键对象做一次 HEAD 复核 [设计]；无法确认 → 延后发布或标 `partial`。
- 节点/对象缓存只做读加速；命中后仍校验 size；脏缓存不得作为发布依据。

### 1.5 去重

| 维度 | 机制 | 必须注意 |
|---|---|---|
| 跨会话 | blob/node 内容寻址 | 同内容只存一份 |
| 跨实例 | 同一 `cluster_store` 命名空间 | 任意实例 put 同 `oid` 幂等 |
| 跨 worktree | 同一命名空间 + 结构共享 | 相同子树得相同 nodeID；**去重是全局的 ⇒ GC 根集也必须全局**（§2.1） |
| 跨版本 | 持久树结构共享 | 未变子树复用旧 nodeID [实证] REPORT §5.4 :412 |

- 本设计不承诺具体去重率（内容分布决定，[不可判定]，属 M2 域实测）。
- 必须显式承认的后果：**对象生命周期不由单一 worktree 决定**；任何「只看本 worktree 引用」的 GC 都会误删他 worktree 的对象 [设计]。

### 1.6 损坏检测与隔离

| 检测点 | 判据 | 处置 |
|---|---|---|
| 读时浅检 | 文件不存在 / size 不符 | `E_BLOB_MISSING`；触发 verify 深检 |
| 读时深检（verify deep） | `H(content) != oid` | `Mismatch{kind:"bad-blob"}`；隔离；引用 cp 降 `undecidable` |
| 节点解码 | DirNode 反序列化失败 / 子引用缺失 | `Mismatch{kind:"bad-node"}` |
| 周期 scrub | 后台按分片抽样重哈希、限速 | 上报 `status`；不阻塞关键路径 |
| 写入碰撞 | put 时同 oid 不同内容 | 隔离 + 告警；不覆盖 |

- 隔离 ≠ 删除：移入 `quarantine/` 保留证据，需人类/运维裁定 [设计]。
- 修复来源：其他实例缓存/备份可重新 put 同一 oid；否则该版本永久 `undecidable`，但**不影响其他版本**（内容寻址的隔离性）。

### 1.7 后端差异总表

| 能力 | 本地盘 | 共享 FS | 对象存储 |
|---|---|---|---|
| rename 原子 | 是 | 同目录内是 | 无（用 PUT） |
| fsync | 是 | 取决于服务端 | 无（用 PUT 成功语义） |
| 独占创建（epoch/CAS 底座） | `O_EXCL` | 取决于服务端锁语义 | `If-None-Match:*` |
| 目录枚举可信 | 是 | 是 | **否（可能最终一致）** |
| 时延 | 最低 | 中 | 最高（每对象一次往返） |
| GC mark 方式 | 图遍历 | 图遍历 | **只能图遍历（禁 LIST）** |
| 多实例共享 | 否 | 是 | 是 |

结论：**原子原语决定后端能力**；对象存储必须放弃「rename 两阶段 + LIST 扫描」两个假设 [设计]。

### 1.8 失败模式（共享 CAS）

| # | 失败 | 处置 |
|---|---|---|
| CAS-F1 | `tmp` 半写 | 启动清理；不影响可见对象 |
| CAS-F2 | rename 成功但目录项未持久（掉电） | 重启后对象可能「消失」→ verify 报 missing；[不可判定] 需 power-cut 实测 |
| CAS-F3 | 对象存储 PUT 成功但读不到（最终一致） | 发布前 HEAD 复核；失败则 `partial` |
| CAS-F4 | 同 `oid` 不同内容 | 隔离 + 告警；不覆盖 |
| CAS-F5 | 共享 FS 锁语义不成立，两实例同时「独占创建」成功 | 视为后端不支持 → `E_UNSUPPORTED_BACKEND`；若已发生则由 epoch 冲突检测兜底（§3.3） |
| CAS-F6 | 跨实例缓存读到旧 node | node 内容寻址 ⇒ 旧 node 仍是合法历史值；不得据此发布新 root |

---

## 二、分布式 GC

### 2.1 根集（跨实例汇总）

保留集 `Mark` 必须覆盖以下全部来源，**缺一即可能误删**：

| # | 来源 | 为什么必须在内 |
|---|---|---|
| G-1 | 所有实例、所有 worktree 的**保留 cp 的 root** | 基本可达集 |
| G-2 | 每个 journal **尾部**（`> 该 journal 最后 committed root 的 jseqHi`）记录引用的 blob/node | I1：对象已持久但尚未被 root 引用，下一 cp 会引用它们 [源码/设计] M4_a §2.4 :352 |
| G-3 | **open intents**（未结算工具调用的 `before/after` 候选 oid） | 结算前对象可能已 put |
| G-4 | **活跃租约的 pin 集**（writer / rollback / barrier 显式钉住的对象） | 长操作期间不得失效 |
| G-5 | **进行中 rollback 的 `before/after`** | 回滚需要读回旧对象 |
| G-6 | 脑裂未决的两侧 root 与**双方已提交分段** | 冲突未裁决前都算可达 |

- G-2 最易被漏：只按 root 做 mark 会删掉「已写盘、待引用」的对象，导致下一个 checkpoint 发布时立刻 `E_BLOB_MISSING`。
- 汇总方式：每个实例心跳上报 `{roots[], tailWatermarks[], pins[], leaseEpochs[]}` 的**摘要**；GC 协调者向所有成员**拉取**完整根集，而不是只读本地 [设计]。
- 对象存储上不做 LIST 汇总（§1.7）；mark 是**图遍历**（root → 子引用闭包）。

### 2.2 mark / sweep + generation + grace

```
gc():
  acquire gc-lease(epoch = maxSeen+1)             # §2.3
  if !quorum_ok(): abort E_QUORUM_UNAVAILABLE     # §2.4
  if divergence_flag: abort E_DIVERGENCE          # §3.3
  gen = generation + 1
  Mark = collect(G-1 .. G-6)                       # 图遍历，不 LIST
  digest = H(sorted(Mark))
  persist {gen, digest, phase:"marked"} + fsync    # 先持久，再删除
  for o in candidates(gen):                        # candidates = 上代未标记者
      if o in Mark: continue
      if unmarked_generations(o) < minGenerations: continue
      if now - first_unmarked_at(o) < graceSec: continue
      if pinned(o): continue
      rename(o -> trash/<oid>.<gen>); fsync(dir); unlink(trash/<oid>.<gen>)
  persist {gen, phase:"done"}; release lease
```

- `generation` 单调；**digest 持久化之后才允许任何删除** → 崩溃后同代重算，digest 不一致即 `E_GC_GENERATION_STALE`（对齐 M4_a §2.4 :349、崩溃点 C8 :619）。
- **grace 的正确对象是「引用年龄」，不是 blob mtime**：一个老 blob 可能被刚发布的 root 引用（去重），其 mtime 很老；按 mtime 判 grace 会误删。因此 grace 必须与「连续 N 代未被标记」联用，且**绝不能替代完整根集**——这是本设计对 M4_a `graceSec` 语义的加强 [设计]。
- `minGenerations` 默认 1 [源码] M4_a :324（即至少观察两代）；提高它只增安全裕度，不改变正确性前提。
- 删除经 `trash/` 中转（rename 原子可逆）：`unlink` 前仍可回退，为误删留证据窗口 [设计]。

### 2.3 租约（TTL / 续租 / 丢失）

| 项 | 设计 | 依据 |
|---|---|---|
| 记录 | `leases/<name>/epoch-<n>.json = {name, epoch, holder, ttlSec, acquiredAt}` | [设计] |
| 分配 | 独占创建 `epoch-<prev+1>`；成功者即新 epoch，失败者读当前值 | 独占创建是唯一可移植 CAS 原语（§1.3） |
| 生效 | 写 `current.json` 指向自己的 epoch（原子替换） | [设计] |
| TTL | 默认 30s（`cluster.lease_ttl_sec` 默认 30 [源码] M4_b :187）；心跳 = TTL/3 = 10s | [设计] |
| 续租 | 追加心跳 `hb-<epoch>-<seq>`（独占创建、不覆盖）；expiry = max(hb.ts) + ttl | 避免「续租写丢 → 误判过期」 |
| 丢失 | 到期未续 → 新来者可分配 epoch+1；旧持有者在下一次写前的 epoch 校验中发现并自停 | §三 / §四 |
| 时钟 | 一致性依赖各机时钟；**偏差 > TTL/2 时租约语义不可靠** ⇒ 集群模式要求 NTP 或中心时钟，否则标 `[不可判定]` | [设计]/[不可判定] |

- 租约不是性能优化，而是**安全前提**：没有租约，两个 writer 可同时改 root；GC 可在别人写的中途删对象。

### 2.4 多数派 quorum

- 成员集 `M` = 已注册且心跳未过期的实例；`quorum = floor(|M|/2) + 1`。
- GC 的前置条件不是「本地觉得可以」，而是三条同时成立：
  1. 持有 **gc 租约**；
  2. 超过半数成员对「本次 mark 使用的根集摘要」**返回 ack**；
  3. 所有未 ack 成员都已被**显式认定为离群**（运营动作 + 审计），否则一律 abort。
- 为什么不是「可达成员的多数」：可达成员可能正好是少数派；把「可达」当全员会直接导致少数派误删（§2.5）。
- 离群认定是**运营/人类动作**，不是 GC 自己的推断 [设计]（承 AGENTS §4.11：删除语义不能靠默认推断）。

### 2.5 为什么分区少数派必须停 GC（证明）

设全部成员根集 `R_all`，可达闭包 `closure(·)`。
若实例 `i` 处于少数派分区，存在成员 `m` 不可达，其保留 root `r_m` 引用对象 `b`，而 `b` 不被 `i` 可见的任何 root / tail / intent 引用。
则 `b ∈ closure(R_all)` 但 `b ∉ closure(R_i)` ⇒ `b` 进入删除候选。
若分区持续 > grace（宽限按时间、不按可达性），`b` 会被删除 ⇒ 违反 `INV-G1`。
因此：**任何无法观测全部保留根的实例都无权删除**。多数派不是「够多就行」，而是「必须没有不可达成员」。∎（[设计] 论证）

推论：grace 只降低「短分区」误删概率，**不能把「分区中 GC」变成安全操作**；故少数派硬停。

### 2.6 崩溃恢复后 GC 幂等

| 崩溃点 | 盘上 | 恢复 |
|---|---|---|
| marking，未持久 digest | 无 digest | 丢弃本次，重新分配代 |
| marked（digest 已持久）、未删 | digest 在 | 同代重算 digest；一致 → 续 sweep；不一致 → `E_GC_GENERATION_STALE` |
| sweeping，删了一半 | 已删对象不在、待删仍在 | 同代续跑；「已不存在」视为成功（幂等） |
| 删完未写 done | 对象已删 | 重跑同代：候选为空，写 done |
| sweep 中租约丢失 | 新 epoch 他人持有 | 立即停；下次从新一代重来，**不承接旧代删除权** |

- 幂等键 = `(generation, digest)`；绝不使用进程内状态判断进度。

### 2.7 误删防护不变量

| ID | 不变量 |
|---|---|
| INV-G1 | `Mark ⊇ closure(所有保留 root ∪ journal 尾 ∪ open intents ∪ pins ∪ in-flight rollback ∪ 未决脑裂分段)` |
| INV-G2 | 只删除「不在 Mark + 连续 ≥ `minGenerations` 代未标记 + 超过 grace + 未被 pin」的对象 |
| INV-G3 | 任何删除都发生在「gc 租约有效 + 完整根集 ack」之后；租约丢失即停 |
| INV-G4 | 删除前逐个复核（TOCTOU 缓解）：对象仍不可达、租约仍是自己的、generation 未变 |
| INV-G5 | 已提交 root 引用的对象在任何情况下不可删（含脑裂两侧） |

### 2.8 失败模式（分布式 GC）

| # | 失败 | 处置 |
|---|---|---|
| GC-F1 | 漏算 journal 尾 | G-2 显式纳入；契约测试断言「尾对象不被删」 |
| GC-F2 | 分区少数派 GC | 硬停 `E_QUORUM_UNAVAILABLE` |
| GC-F3 | mark 与 sweep 之间新写 | grace + 两代观察 + sweep 前复核 |
| GC-F4 | 对象存储 LIST 不一致导致误判 | 禁 LIST 做 mark；只按图遍历 |
| GC-F5 | 删除中租约丢失 | 立即停；不承接删除权 |
| GC-F6 | 两个 GC 同时跑 | 租约单持 + epoch；后到者 `E_LEASE_HELD` |
| GC-F7 | 脑裂未决时 GC | `divergence_flag` 阻塞（`E_DIVERGENCE`） |
| GC-F8 | 误删后仍宣称 verify 通过 | verify 必须覆盖「全部保留 cp」，missing 非空即红 |

---

## 三、跨实例安全点（分布式 checkpoint）

### 3.1 同 worktree 多进程：单写者 journal + writer fencing

前提：**同一 worktree 的 journal 永远只有一个合法写者**。核现有 sync 设计同样显式单写者（"only one device is allowed to write"）[源码] `sync/README.md:29-33`；核内 seq 分配是单事务 `latest+1` [源码] `event.ts:294-302,351`，且由进程内 `Semaphore(1)` 串行 [源码] `sqlite.node.ts:115`——跨进程无此保证，因此不能靠核兜底。

协议（启动 / 接管）：

```
1. jid = H(worktreeID)
2. e = read("leases/journal-<jid>/current").epoch or 0
3. try exclusive_create("leases/journal-<jid>/epoch-<e+1>", {holder, ttl})
     成功 -> 写 current -> 我是 epoch e+1 的 writer
     失败 -> 读 winner；若 winner 活着 -> E_LEASE_HELD（可退避）或作为只读客户端接入
4. 我 append 的每条 journal 记录标 writerEpoch = e+1
5. 每次 append / publish_root 前重读 current.epoch：
     不一致 -> 立即 E_WRITER_FENCED 并停止（§4.5）
```

- 恢复扫描规则：从最后 committed root 之后逐条读；**遇 `record.writerEpoch < currentEpoch` 即在该条前截断**。理由：旧 epoch 在失去 `current` 后不可能再成功发布 root（发布前校验 epoch），这些记录必为未提交尾部 [设计]。
- 若旧 epoch 在失去 `current` **之前**已发布 root，该 root 是既成事实，**保留**；只丢弃其 `jseqHi` 之后、且 epoch 已过期的记录。
- 非写者进程（dev 其余 4 个）只发 `checkpoint/rollback/verify/status` + intent，不直接写 journal。**这就是本架构「多写者并发」的真实形态：并发在 API/对象层，不在日志层。**

### 3.2 跨 worktree / 实例：DAG + 全局逻辑序 + barrier

- **不做全局合并树**：每个 worktree 有自己的 root；「集群安全点」是**复合 checkpoint**：

```
CompositeCP = {
  id:       H("bar" ‖ sorted(members[])),
  parents:  members[].cpID,                       # DAG 的真实来源
  root:     H(sorted([(worktreeID, root)])),      # 复合根也是 CAS 对象（无文件类型）
  members:  [{instanceID, worktreeID, cpID, root, jseqHi,
              qEvent, qWrite, qEffect, epoch}],
  confidence: worst(members.confidence),
  missing:  instanceID[]                          # 未参与者，显式列出
}
```

- **全局逻辑序 `(clusterEpoch, instanceID, jseq)`**：
  - `clusterEpoch` 在成员变更 / 租约主换届时单调 +1；
  - `instanceID` 打破同 epoch 内并列；
  - `jseq` 只在同一实例内可比。
  - 三元组只用于**记账、日志展示与 tie-break**；**不冒充跨 worktree 的因果序**（worktree 物理不相交，唯一耦合是显式 barrier）。向量时钟被否决：O(N) 代价换不来任何跨 worktree 因果信息 [设计]。
- **barrier 收集 watermark**（两阶段）：

```
prepare(barrierID, boundary, members, deadline, mode = strict | best_effort)
    每个成员返回 {instanceID, worktreeID, cpID, root,
                  qEvent, qWrite, qEffect, jseqHi, epoch}
commit(barrierID):
    all replied                      -> 发布 CompositeCP(confidence = worst)
    replies >= quorum & best_effort  -> 发布 partial，missing[] 显式列出
    else                             -> E_QUORUM_UNAVAILABLE / E_DEADLINE_EXCEEDED（不发布）
```

- `strict` 用于 `risk.pre`（灾前点）：宁可失败，不给「假安全点」；`best_effort` 用于 `periodic`：允许 partial，但 `missing[]` 必须可机判、必须进 status 与 EC-6 L2。
- barrier **不冻结捕获**：捕获连续进行，barrier 只收集「某一瞬间各成员已提交的 root」（对齐「五点是边界不是捕获边界」[源码] 人类裁决 :99-103）。

### 3.3 脑裂：双 root 保留 + 冲突显性化

| 检测 | 判据 |
|---|---|
| root 分叉 | 同一 `(worktreeID, version)` 出现两个不同 `digest` |
| epoch 分叉 | 同一 `epoch-<n>` 出现两个不同 holder（分区两侧各自独占创建成功） |
| journal 分叉 | 同一 `journalID` 出现两个「已提交 root」且互不为祖先 |

处置（**不静默覆盖**）：

1. **两侧 root 全部保留**，各自可加载；registry 标 `divergent=true`。
2. 发 `cluster.divergence {worktreeID, roots[], epochs[], journalSegments[]}`（EC-6 L2 到人类可见面）。
3. `status.cluster.partition = "stale"`，`divergence[]` 列出冲突项。
4. **阻塞 GC**（`E_DIVERGENCE`）直至裁决完成；若强制运行，`Mark` 必须同时包含两侧 root + 双方已提交分段（G-6）。
5. 裁决 = 人类/策略选基线 root，或做三方合并（共同祖先由 `parents[]` 给出）；**绝不自动选一个覆盖另一个**。
6. 裁决后：新的 `clusterEpoch + 1`；被弃一侧标 `superseded`（保留记录，**不删数据**）。

### 3.4 失败模式（安全点）

| # | 失败 | 处置 |
|---|---|---|
| SP-F1 | 双 sidecar 同时起 | 独占 epoch 只有一个成功；另一侧 `E_LEASE_HELD` / 只读（fail-loud，不双写） |
| SP-F2 | 旧 writer 被 fence 后仍尝试 append | 服务拒绝 `E_WRITER_FENCED`；恢复时按 epoch 截断 |
| SP-F3 | barrier 成员超时 | strict → 失败；best_effort → partial + `missing[]` |
| SP-F4 | 分区两侧都发布 root | 双保留 + divergence + 阻塞 GC |
| SP-F5 | 复合 root 引用的某成员 root 缺失 | `E_BLOB_MISSING` / `undecidable`；不重建、不猜 |
| SP-F6 | `clusterEpoch` 未推进导致复合 cp 重号 | cpID 含成员元组，天然去重；同 id 异内容 → `E_INTERNAL` 告警 |

---

## 四、多写者并发

### 4.1 per-path 锁：作用域与跨进程限制

- 核现有 `KeyedMutex`：`Map<Key, {semaphore, users}>`，同 key 排队、异 key 并行 [源码] `keyed-mutex.ts:20-39`；`Semaphore.makeUnsafe(1)` 在 `:28`。
- 使用点 1：`FileMutation.withTargetLock`（key = `target.canonical`）[源码] `file-mutation.ts:78-83`；`writeIfUnchanged` 在**同一把锁内**做「读 → 比对 → 写」[源码] `:144-157`；`StaleContentError` 在 `:32-34`。
- 使用点 2：`Git.locked`（key = `repository.gitDirectory`）包住 capture / restore / checkout [源码] `git.ts:180-182`，调用点 `:541 / :645 / :692 / :720`。
- **限制（源码级）**：注释明确写 "process-local lock" [源码] `file-mutation.ts:71-73`；`KeyedMutex` 是纯内存 Map，**跨进程不共享**。因此：
  - 进程内：per-path 串行 + 条件写有效；
  - 跨进程：per-path 锁**完全失效**，两个进程可同时通过各自的「读→比对→写」；
  - 跨进程只能靠：单写者服务（§3.1）+ OS 级原子替换 + 独占创建/条件 PUT（§1.3）。
- 旁证：`Git.index.refresh` 用 `git diff-files / ls-files / add --sparse` 改共享索引 [源码] `git.ts:429-489`；两个进程在**同一仓库**同时 capture 时进程锁不互斥 → 索引竞争/快照错乱 [推断]。这进一步支持「同 worktree 单写者」。

### 4.2 root CAS + rebase

```
publish(worktreeID, baseVersion, newRoot, epoch):
  rec = {worktreeID, version: baseVersion+1, root: newRoot,
         prevRoot: read(baseVersion).root, writerEpoch: epoch}
  ok = exclusive_create("roots/<worktreeID>/v<baseVersion+1>.json", rec)
  if ok:
     atomic_replace("roots/<worktreeID>/current.json", {version: baseVersion+1, root: newRoot})
     return
  winner = read("v<baseVersion+1>.json")
  if winner.prevRoot == myBaseRoot: rebase(myDelta, winner.root)
  else: E_STALE_ROOT
```

- 版本文件的独占创建 = 真 CAS（共享 FS 的 `O_EXCL`、对象存储的 `If-None-Match:*`）；`current.json` 只是读优化指针，不是真相 [设计]。
- rebase：把本地 `Δ`（自 base 起的 journal 记录）按 `jseq` 升序重放到 winner.root：每条 `tree.put(path, oid)`，成本 `O(Δ·depth)`；树 diff 实测 0.54 / 1.02 / 8.35 ms（Δ=1/10/100）[实证] REPORT §4.6 :324，可作为量级参照。
- **rebase 只在路径不相交时安全**；`Δ` 中任一路径在 winner 中已有不同 `after` → 该路径记 `E_CONFLICT` / 结果 `partial`，**不做 last-writer-wins**（对齐守卫式回滚「不抹他人」[设计] REPORT §4.5 :310-313）。
- 重试上限：指数退避 20 / 40 / 80 / 160 / 320 ms，最多 5 次；超限 → `E_STALE_ROOT`（禁止无界重试，承 AGENTS §4.16）。
- 读不阻塞：读 `current.json` 是单次文件读；rebase 全在写侧完成。

### 4.3 同路径并发写 / 跨实例同路径写

| 场景 | 是否可能 | 处理 |
|---|---|---|
| 同进程两会话同路径 | 是 | KeyedMutex 串行；后写者以先写者结果为 `before` |
| 同 worktree 多进程同路径（经服务） | 是（逻辑并发） | 服务内 KeyedMutex 串行；外部 bash 写 → watcher + 哈希 → `uncertain` |
| 同 worktree 多进程同路径（绕过服务直写） | 是 | **无锁可依赖**；只能事后哈希核对，冲突显性化，不保证顺序 |
| 跨 worktree 同相对路径 | 是 | 物理不同文件，互不影响；仅去重共享 blob |
| 同一 worktree 被两实例挂载 | 是（配置错误/脑裂） | epoch fencing 只允许一个写者；另一侧 `E_WRITER_FENCED` |

### 4.4 rollback 与并发写并发时的守卫

- 基本守卫（沿用 REPORT §4.5 / M4_a §2.2）：逆序；`cur==before` 跳过；`cur!=after` 记冲突不覆盖；`before==ABSENT` 删除；否则条件写。
- 竞态窗口：`hash(cur)` 与最终写之间可能插入他写。`writeIfUnchanged` 把「读比对写」放在同一把锁内 [源码] `file-mutation.ts:144-157`，但**仅进程内**。
- 跨进程/实例的加固（[设计]）：
  1. 回滚持有 `opLease`（pin `before/after` oid），GC 不删；
  2. 写前 `backup`：把当前文件 hardlink/copy 到 `backup/<uuid>`；
  3. 原子替换后复核 `backup` 的哈希是否 == `expected(cur)`；不等 ⇒ **判定我们覆盖了别人的写**，立即从 backup 恢复并记 `Conflict{reason:"modified-by-other"}`；
  4. 平台不支持 hardlink（Windows 跨卷等）→ copy（成本 O(bytes)），仍可复核。
  - 即使窗口内有人写，也能**事后检出并回退**，把「静默覆盖」降为「显性冲突」。代价 = 每路径一次 link/copy + 一次读。
- 回滚中收到 `E_WRITER_FENCED`：在路径边界停止，写审计 `aborted(reason=fenced)`，返回 `partial` + 已处理/未处理清单（§4.5）。

### 4.5 writer fencing：旧 writer 收到 `E_WRITER_FENCED` 的具体行为

```
on E_WRITER_FENCED:
  1. state -> degraded（degradedReasons += "fenced"）；发布 svc.fenced
  2. 立即停止接受新写；不 flush 缓冲中的 journal（它们没有 epoch 授权）
  3. 未完成 checkpoint：不发布 root；已 append 记录成为未提交尾（新 epoch 恢复时截断）
  4. 已发布 root：既成事实，保留（不尝试撤销）
  5. 进行中 rollback：在当前路径边界停止；写 audit aborted(fenced)；
     返回 partial + 未处理路径
  6. 不删除任何对象、不改任何 root、不自动重新抢租约
  7. 客户端：E_WRITER_FENCED 不可本地重试；必须重新 attach / 连接新 writer
```

- 为什么「不自动抢回」：抢回会造成 epoch 乒乓与双写窗口；默认保持只读，重新成为写者需显式重走 §3.1（通常由运维/重启触发）。
- 与 M4_a §6.1 `leaseEpoch` 一致：`req.epoch < current` → `E_WRITER_FENCED`；提交时二次校验防「长操作中途过期」→ `E_LEASE_EXPIRED` [源码/设计] M4_a :638。

### 4.6 失败模式（并发）

| # | 失败 | 处置 |
|---|---|---|
| CC-F1 | 依赖 KeyedMutex 做跨进程互斥 | 明确禁止；跨进程走单写者 + CAS |
| CC-F2 | rebase 覆盖同路径他写 | 冲突显性化，不 LWW |
| CC-F3 | 无界重试风暴 | 退避 + 上限 5；超限报错 |
| CC-F4 | rollback 覆盖窗口内他写 | backup + 复核 → 恢复 + `Conflict` |
| CC-F5 | 旧 writer 抢回 | 禁止自动抢回；显式重新接管 |
| CC-F6 | 外部 bash 写与服务写交错 | watcher + 哈希 → `uncertain`/`partial`，不声称 `complete` |

---

## 五、网络分区 / CAP 取舍

### 5.1 逐操作表（5 行）

| 操作 | 取舍 | 分区时行为 | 拒绝/退避码 | 恢复后对账 |
|---|---|---|---|---|
| `checkpoint` | **AP** | 本地可发布；标 `partition=minority`；无法确认全局序时 `confidence=partial` | `E_STALE_ROOT`（expectedRoot 不符，可退避重读）；建议 M4-a add-only 追加 `E_PARTITION_MINORITY` | heal 后做 divergence 检查；本侧 root 作为 DAG 分支保留 |
| `rollback` | **CP（守卫）** | 需新鲜 root；无法确认权威 root → 拒绝 | `E_STALE_ROOT`（默认）、`E_CONFLICT`；不自动重试 | heal 后按新 root 重算守卫；未执行则无副作用 |
| `verify` | **AP（本地）** | 只验证本地证据；结果标 `partition` | 无（只读）；`E_BLOB_MISSING` 仍是 mismatch | heal 后重跑深检；补齐他侧对象 |
| `gc` | **CP** | **禁止**；不删除任何对象 | `E_QUORUM_UNAVAILABLE`、`E_LEASE_HELD`、`E_DIVERGENCE` | heal + 全成员 ack 后从新一代重跑 |
| `status` | **AP（本地）** | 返回本地视图，显式 `partition` / `asOfGlobalSeq` | 无 | heal 后更新 cluster 段 |

### 5.2 `stale-root` 与 `partition=minority` 的语义（不得混用）

| 词 | 含义 | 后果 |
|---|---|---|
| `E_STALE_ROOT` | 调用方期望的 root 不是当前权威 root（并发写或分区分叉） | 可重读后重试；**不表示集群不可用** |
| `partition=minority` | 本实例无法达到 quorum，看不到全部成员 | 标记字段：checkpoint 可本地发布但必须标 partial；gc 禁止；rollback 默认拒绝 |
| `partition=stale` | 已知存在 divergence 且未裁决 | 阻塞 gc；status 列 divergence；需人工 |
| `E_QUORUM_UNAVAILABLE` | 集群操作缺少多数派 / 完整成员 ack | 仅 gc / barrier-strict；退避，不删除 |
| `E_WRITER_FENCED` | 本 writer 的 epoch 已被接管 | 不可重试；必须重新 attach |

### 5.3 退避与拒绝策略

| 码 | 退避 | 上限 / 纪律 |
|---|---|---|
| `E_STALE_ROOT` | 20ms 起指数 ×2 + 抖动 | 5 次 → 上报 |
| `E_LEASE_HELD` | 按租约剩余 TTL + 抖动 | 不紧循环 |
| `E_QUORUM_UNAVAILABLE` | 30s 起，或等 membership 变更事件 | **不删除、不降低门槛** |
| `E_WRITER_FENCED` | **不重试** | — |
| `E_PARTITION_MINORITY` | 不重试（本地已成功）；等 heal 事件 | — |

### 5.4 恢复后对账

1. 重新取得租约（epoch = maxSeen + 1）。
2. 用 `parents[]` 求各 root 的共同祖先；同 worktree 分叉 → §3.3。
3. 逐 journal 段重放：只截断「epoch 过期且非任何已提交 root 祖先」的尾部。
4. 对可达集做抽样深检（verify）；`mismatches` 非空 → 相关 cp `undecidable`。
5. 发布 `cluster.reconciled`；`divergence_flag` 需裁决完成才清除（**不自动清**）。
6. 只有完成 1-5 且全成员 ack 后，GC 才恢复。

---

## 六、失效模式与可机判判据（故障注入 ≥6）

> 每个场景给「注入 → 期望（可机判）→ 红先证反事实」。反事实用于证明判据非恒真（跑出 `AssertionError`），正向断言用于判绿。

| # | 注入 | 期望（可机判） | 红先证反事实 | 覆盖 |
|---|---|---|---|---|
| F1 | **租约丢失**：writer 停止续租 → 起第二个 writer | `current.epoch == old+1`；旧 writer 下一次写返回 `E_WRITER_FENCED`；旧 epoch 未提交尾被截断；`ROOT.version` 单调不回退 | 断言 `oldWriter.state == "attached"`（应为 degraded）→ `AssertionError` | INV-G3 / §4.5 |
| F2 | **脑裂**：同一 worktree 两侧各自挂载并各自 checkpoint | 恰好一侧 CAS 成功、另一侧 `E_STALE_ROOT`；heal 后 `cluster.divergence` 事件 ≥1；两 root 均可加载；`gc` 返回 `E_DIVERGENCE`；`blobs_missing == 0` | 断言 `divergence_events == 0`（应为 1）→ `AssertionError` | §3.3 / INV-G5 |
| F3 | **GC 与写并发**：GC 进入 marked 后，writer 提交引用新 blob 的 cp | 新 blob 不在 sweep 集（`skippedYoung ≥1` 或 `skippedPin ≥1`）；GC 后 `verify` 对全部保留 cp 报 `mismatches == 0` | 断言 `newBlob ∈ swept`（应为否）→ `AssertionError` | INV-G1/G2 |
| F4 | **quorum 不足**：停掉 > 半数成员心跳后请求 gc | `E_QUORUM_UNAVAILABLE`；`gc.started` 未发出；`sweptBlobs == 0`；对象总数不变 | 断言 `sweptBlobs > 0`（应为 0）→ `AssertionError` | INV-G3 |
| F5 | **CAS 冲突**：两 writer 同 baseVersion 并发 publish（路径相交 / 不相交各一次） | 成功数 == 1/版本；失败方 `E_STALE_ROOT`；不相交 → rebase 成功且 `verify` 全路径无丢失；相交 → `E_CONFLICT` 且冲突路径**未被覆盖** | 断言 `successCount == 2`（应为 1）→ `AssertionError` | §4.2 |
| F6 | **节点崩溃**：在 P1(blob 落盘) 与 P4(root 发布) 之间 kill writer | `recover` 回到旧 root；registry `prepared` 行被丢弃或前滚（二者之一且可判定）；`E_BLOB_MISSING == 0`；孤儿 blob 在 grace 后被回收 | 断言 `recoveredRoot != oldRoot`（应相等）→ `AssertionError` | I1/I2、REPORT §4.8 |
| F7 | **对象损坏**：翻转某保留 cp 引用 blob 的一个字节 | `verify(deep)` 报 `mismatch kind=bad-blob`；该 cp `undecidable`；回滚该 cp 返回 `E_BLOB_MISSING` 而非静默成功 | 断言 `verify.mismatches == []`（应非空）→ `AssertionError` | §1.6 |
| F8 | **fenced writer 回滚中**：rollback 执行到一半被 fence | `rb.aborted` 审计存在；返回 `partial`；未处理路径列表非空；无进一步写 | 断言 `op.state == "completed"`（应为 aborted）→ `AssertionError` | §4.4 / §4.5 |

- 器械自检（每案）：注入动作确实发生（PID / epoch / root 版本变化可查）；否则判「当前不可判定」，不报产品红/绿（承 AGENTS §4.13）。
- 判据均为等值 / 计数 / 结构，不含开放描述。

---

## 七、未判定

| # | 项 | 缺什么 | 等级 |
|---|---|---|---|
| U1 | 真实多写者/多实例并发（同 worktree 多进程、跨机共享卷）**从未实现与实测**；REPORT §4.9 明确「仅设计论证」[实证] | 原型 + 压测（本机未做） | [不可判定] |
| U2 | 对象存储后端：条件 PUT / 读后写一致性 / 分片 PUT 原子性 逐厂商差异 | 目标厂商实测 | [不可判定] |
| U3 | 共享 FS（SMB/NFS）上 rename + 目录 fsync 的掉电持久性 | power-cut 实验（承基线 U7） | [不可判定] |
| U4 | 无 NTP 时的租约过期判定与时钟漂移上界 | 时钟注入实验 | [不可判定] |
| U5 | 复合 root（跨 worktree）是否被 f28/渲染层真正需要；若不需要，barrier 可降为纯记账 | 产品/消费方裁决 | [不可判定] |

> 说明：U1 是全局最大的不确定性——本文所有多写者协议均为 [设计]，无一条 [实证]。

---

## 八、与基线冲突 / 更正

| # | 冲突 | 处理 |
|---|---|---|
| X1 | M4_b 配置 schema 把 `cluster.store` 限定为 `["local","shared"]`、`quorum` 最小 2 [源码] M4_b :180-189,213，**无对象存储 / 成员表 / 后端能力位** | 本设计要求扩为 `local｜shared-fs｜object`，并增 `membership`、`clock_source`、`backend.capabilities`。属 MINOR 级新增（向后兼容），需 M4-b / f29 契约方确认 |
| X2 | REPORT §4.9 与基线 §14.11 把「多写者并发」列为**未实现 / 未判定** [实证] 缺位 | 本文只给协议，**不改变其未判定状态**；任何把本文当「已解决」的引用都是越级（见 §七 U1） |
| X3 | M4_a §六-1 把「跨进程锁」留为未判定 U2 [源码] M4_a :257 | 本文选定机制（单写者 + 独占创建 epoch + backup 复核），但 OS 级 rename 原子性与 FS 语义仍未实测 → **部分收敛，U2 保持开放**（并新增 §七 U2/U3） |

> 与总基线 DJCT **无实质冲突**：不新增第二套正确性模型，只把 I1/I2 + 守卫式回滚抬升为集群形态。

---

## 九、独立闭合判据（可机判）+ 红先证

### 9.1 判据

| # | 判据 | 复算方式 |
|---|---|---|
| J1 | 共享 CAS 含 6 要素（布局 / write-once / 两阶段原子写 / 跨实例可见性 / 去重 / 损坏检测），且 §1.8 失败模式 ≥5 | 解析 §1.1-§1.7 标题数 ≥6；§1.8 表行数 ≥5 |
| J2 | 分布式 GC 含 6 要素（根集 ≥4 来源 / mark+sweep+generation+grace / 租约 TTL 续租丢失 / quorum / 少数派停 GC 论证 / 崩溃幂等 + 不变量） | §2.1 行 ≥6；§2.2/2.3/2.4/2.5/2.6/2.7 均存在 |
| J3 | 跨实例安全点含三项（同 worktree fencing 步骤 / 跨实例 DAG+全局序+barrier / 脑裂双保留） | §3.1/§3.2/§3.3 各有协议步骤，且 §3.4 有失败模式 |
| J4 | CAP 逐操作表**恰好 5 行**，每行含 AP/CP + 拒绝码 + 对账 | §5.1 表行数 == 5 |
| J5 | 故障注入 ≥6，每行含期望与红先证反事实 | §六 表行数 ≥6；每行含 "`AssertionError`" |
| J6 | 机制结论带 `文件:行号` 或 `[设计]` 标签 | 正则扫描 |
| J7 | 文件头三行与 M0 §5 模板一致 | 逐字比对 |

### 9.2 红先证记录（RED 反事实 → AssertionError；GREEN 正向 → 通过）

（实际执行输出见 §9.3；脚本只读本文，不写任何文件。）

### 9.3 两跑记录

见文件末「红先证执行记录」小节。

---

## 十、证据索引

| 类型 | 路径 | 用途 |
|---|---|---|
| 组级契约 | `test_reports/investigation/cui_panguan_northstar_20261102/M0_contract.md` | 术语 / 证据等级 / 纪律 / §5 模板 |
| 中层稿 | `.../M4_architecture.md` §七 :340-369 | 集群六点提要（本文起点） |
| 已回叶稿 | `.../M4_a.md` §2.4 :345-357、§5.1 :520-535、§6.1 :630-639、§六-1 :257 | GC 根集 / 提交顺序 / epoch / 跨进程锁未判定 |
| 已回叶稿 | `.../M4_b.md` §3.2 :180-213 | cluster 配置 schema（冲突 X1） |
| 人类裁决 | `.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md` :37-43, :99-103, :112 | 定位 / 五点边界 / 集群化四项 |
| 总基线 | `.trae/documents/20261102_模块0_调研总基线_快照与回滚.md` §14.6 :372-381、§14.7 :383-388、§14.9 :405-409、§14.11 :421-424 | 复杂度 / 空间换时间 / dev-产品 / 未判定 |
| 算法报告 | `test_reports/investigation/snapshot_algo_20261102/REPORT.md` §4.1 :199-223、§4.2 :225-229、§4.5 :291-314、§4.6 :316-329、§4.8 :340-351、§4.9 :353-362、§5.4 :408-416、§6.1 :435-448 | 布局 / 不变量 / 守卫回滚 / 复杂度 / 崩溃 / 多写者 / 树策略 / watermark |
| 源码 · 快照 | `opencode/packages/core/src/snapshot.ts:97-105,129-144,211-224` | worktree 派生 / Location scope / 选择性 restore / checkout |
| 源码 · git | `opencode/packages/core/src/git.ts:180-182,429-489,534-548,690-727` | 进程内 repo 锁 / index.refresh / capture / restore / checkout |
| 源码 · 文件写 | `opencode/packages/core/src/file-mutation.ts:32-34,71-73,78-83,144-157` | 条件写 / **process-local lock** |
| 源码 · 互斥 | `opencode/packages/core/src/effect/keyed-mutex.ts:20-39` | KeyedMutex 实现（内存 Map） |
| 源码 · 事件 | `opencode/packages/core/src/event.ts:205-366,262-302,351,525-532` | durable 事务 / seq / owner / claim（无 CAS） |
| 源码 · sqlite | `opencode/packages/core/src/database/sqlite.node.ts:115,159` | 进程内 Semaphore(1) / WAL |
| 源码 · sync | `opencode/packages/opencode/src/sync/README.md:29-33` | 核显式单写者设计 |
| 规则 | `.opencode/rules/rules-0.md` §四-7；`.opencode/rules/rules-7.md` §八 K4；AGENTS §4.11/§4.13/§4.16 | EC-6 L2 / question 出口 / 奠基性权衡 / 器械自检 / 资源护栏 |

---

## 红先证执行记录

方法：本机 `python -`（stdin 传脚本，无落盘、无副作用）只读解析本文并断言；RED = 故意期待 CAP 表 6 行（实际 5 行），必须 `AssertionError`；GREEN = 正向断言通过。

```
RED   assert cap_rows == 6
      -> AssertionError: RED expected failure: cap_rows != 6   [OK：判据非恒真]

实测计数：
cap_rows=5  fault_rows=8 with_red=8  cas_fault_rows=6  gc_root_rows=6  header_ok=True

GREEN assert cap_rows == 5
      assert fault_rows >= 6 and fault_red == fault_rows
      assert cas_fault_rows >= 5
      assert gc_root_rows >= 6
      assert head_ok
      -> GREEN PASS
```

对应判据：CAP 行数（J4）、故障注入 ≥6 且每行含红先证反事实（J5）、共享 CAS 失败模式 ≥5（J1）、GC 根集来源 ≥6（J2）、文件头模板（J7）。
