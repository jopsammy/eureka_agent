# f37 锚点发现机制 · 候选方案（E-Schemes）

- 日期：2026-11-12
- 角色：叶（方案构造），由中层 GL-AD 派发。已加载并召回 `G0-zero-mask-meta-discipline-ritual`（叶角色，读 `references/leaf.md`），并携带 M4/TSL 跨支线纪律块。
- 输入（已读原文）：`intent/findings.md`、`impl/findings.md`、`theory/findings.md`；`.trae/specs/f37-homura-s-gun/spec.md` §1.3/§1.4/§二/§4.2/§4.5/§5.1；`.trae/specs/f37-drift-repair/spec.md` §4.1（P1-9，L220）。
- 写面：仅本文件（`schemes/candidates.md`）。
- 性质：**方案构造与取舍草案，不裁决契约、不改代码、不宣称闭合**。凡涉「与现行硬口径正面冲突」处，一律登记为待裁项（§六），不自行消解。
- 边界：未跑 dev/live；无网络、无 LLM 调用；无长循环；未写任何受保护路径。

> **诚实前提（复杂度声明，先立后论）**：对「任意位置、任意文件类型的锚点」做首次发现，**任何方案都不能低于 `Ω(N)`**（N = 需观测的文件数）——因为未被观测过的文件不可能被证明不含锚点。因此本文件所说 **O(1)/O(log n)** 一律指**稳态检测/查询**（基线之后），首次/重建是 `O(N)`，增量是 `O(Δ)`。这与 b7 `Ω(Δ+A)` 下界（`impl/findings.md:57` 引 b7 §1.3）一致，不是文字游戏。

---

## 〇、先把「发现」拆成语义分层（三件事，别混谈）

这是全篇的判据基座。现行实现把三者揉在一条 `os.walk + 逐文件 parse` 里（`impl/findings.md:17-35`），所以既慢又漏。**好的机制必须把三件事拆开，由不同角色承担、复杂度不同。**

| 层 | 问题 | 输出 | 天然复杂度 | 现状（impl） | 谁来承担才合理 |
|---|---|---|---|---|---|
| **D1 文档级枚举** | 哪些文件**可能**是锚点载体？ | `path` 候选集 | 基线 `O(N)`；增量 `O(Δ)`（Δ=变更文件数）；稳态检测 `O(1)`（比水位/根哈希） | 逐 scope 前缀 `os.walk` + 只收 `.md` + cap=64（`u0_hsg_signal.py:389-432`） | **发现源**（写路径 / OS 变更日志 / VCS 增量）+ 一个持久索引；**不是** Homura，也**不是** LLM |
| **D2 claim 级抽取** | 该文件里**哪段**是声明、claim 是什么？ | `ClaimRecord[]` | `O(doc_bytes)`（单文档，且**只对命中的变更文档**做） | `extract_declared` 全文扫描（`header_declared.py:167-345`） | 确定性提取器（L0/L1 可影响闭合；L2/L3 只提案，`spec.md:250-257`） |
| **D3 变更检测 / 陈旧处理** | 自上次以来**什么变了**？变了的东西还作不作数？ | `Δ` 集 + 失效标记 | 事件驱动 `O(Δ)`；纯检测 `O(1)`（水位/根哈希） | 无（会话内仅内存去重，跨会话丢失，`impl/findings.md:157`） | 发现源自身（USN/git/写事件）+ 一致性对账 worker |

> **落点判据（沿用 C1 原意）**：「全局检测必须 O(1)/O(log n)；诊断按需拉取」（`spec.md:52`）。拆开后即：**D3 的稳态检测 = O(1)**（比较一个持久根哈希/水位）；**D2/诊断 = 按需 `O(log A + k)`**（A = claim 数，k = 返回条数）。D1 不进每回合热路径。

**所有候选方案的差异，本质只在「D1/D3 的发现源取哪个」；D2 四案共用同一套提取器。**

---

## 一、方案总表

| # | 方案 | 一句话 | 依赖固定目录 | 依赖 Homura 推理 | push | pull | 稳态发现复杂度 | 「非显然」 |
|---|---|---|---|---|---|---|---|---|
| **S1** | 写路径自注册 + L3 投影索引 | 锚点写入本就经 Homura 单调写路径（I12/I13），写入即登记，查询走索引 | 否 | **是（写路径）** | 是 | 是 | `O(1)` 事件 / `O(log A)` 查询 | 否 |
| **S2** | **文件系统变更日志（USN Journal / MFT）+ 内容寻址 L3 索引** | 用 OS 本来就在维护的卷级变更日志当发现源，全卷任意文件 `O(Δ)` 增量 | 否 | 否 | 是（OS 推送） | 是（可轮询位点） | `O(Δ)` 读日志 + `O(1)` 命中探测 | **是（核心非显然方案）** |
| **S3** | Git 对象树 + stat-cache 增量 + CAS 锚点索引 | 用 git 现成的内容寻址与 index stat-cache 做增量，claim = f(blob_oid, extractor_ver) | 否 | 否 | 否（可挂 hook） | 是 | `O(Δ_files)` | 中（repo 原生取巧） |
| **S4** | 增量 MMR + roaring 倒排 + bloom（索引/服务层） | 不是发现源，是把「发现结果」变成 `O(log n)` 可证的索引层；顺带修 O(n²) Merkle | 否 | 否 | 否 | 是 | 查询 `O(1)/O(log A)` | **是（数据结构的解法）** |

> S1–S3 是**互斥的发现源选择**；S4 是**正交的索引/服务层**，可与 S1/S2/S3 任一配对。推荐拓扑见 §三。

---

## 二、每方案详表

### S1 · 写路径自注册（push）+ L3 投影索引

**机制原理**
利用一条现行不变量：**执行者不写锚点，Homura 维护/声明/正式化**（I12/I13，`spec.md:90-91`）。既然所有合法写入都收敛到 Homura，就可以在写路径上「写入即登记」——写一个 `anchor.declared` 事件进 U1，并把索引更新成 L3 投影。发现因此从「事后扫描」变成「写入时顺手记账」。

**数据结构**
- U1 事件：`anchor.declared / anchor.superseded / anchor.retired`（含 `anchor_id, path, body_hash, content_hash, generation, scope, claim_type`）。
- L3 投影：`readmodel.sqlite` 表 `anchor_index(anchor_id PK, path, scope, claim_type, generation, body_hash, status)` + `path_index(path)`；`anchor_id → tuple` 为 `O(1)` 主键查。
- 一致性对账表：`reconcile(path, expected_content_hash, last_seen_usn)`。

**写入路径**
`Homura formalize → U1.append(anchor.declared) → projector 增量刷 L3`。契约级（L1 文档块）与索引同事务（先落块+事件，再刷索引；索引失败可重建）。

**查询复杂度**：`anchor_id` 直查 `O(1)`；`scope × claim_type` 范围扫 `O(log A + k)`；全局「有无漂移」= 比对持久根哈希 `O(1)`。
**更新复杂度**：每次写 `O(log A)`（单行 upsert）；无扫描。

**失败模式**
1. **旁路写入**（违反 I13、外部脚本/git checkout 直接落块、迁移导入）→ 该锚点**静默不可见**，即现状缺陷的复刻。→ 需 S2/S3 或周期对账兜底。
2. **删除/改名无事件** → 索引残留幽灵；需 tombstone 或对账。
3. **写路径 = Homura** ⇒ 任务明确说「不能过度依赖 Homura 基座」时，这是**结构性依赖**：Homura 停摆则发现停摆（虽然索引可读）。
4. 冷启动 legacy 覆盖为零，需一次性 backfill（`O(N)`）。

**迁移成本**：低到中。无需新进程/新权限；主要成本 = 在 Homura 写路径加事件发射 + L3 投影器注册（U2 已有「投影器注册表」扩展位，`theory/findings.md:277`）。

**与 f37 契约**
- I1（L0 唯一事实）：**完全兼容**——索引是 L3 可弃投影，事件进 U1。
- I12/I13：**正合**——发现入口就在 Homura 写路径，不越权。
- U1 事件流：**兼容**——但注意 U1「不反向依赖任何 Unit」（`theory/findings.md:256`），投影器读 U1 即可，索引不写回 U1。
- 属性图 / 范围偏序：写入时可顺带产出 `part_of/owned_by` 边与 scope 坐标，兼容。
- Merkle：写入时增量 append 叶即可（配合 S4 可 O(log n)）。
- **冲突**：无正面契约冲突；弱点是覆盖率而非合规性。

---

### S2 · 文件系统变更日志（USN Journal / MFT）+ 内容寻址 L3 索引 ★非显然方案

**机制原理（一句话：把「谁变了」这件事外包给操作系统）**
NTFS 的 **USN Change Journal** 是卷级、内核维护、**本来就一直在写**的变更流水：每一次创建/写/改名/删除都产生一条带递增 `USN` 的记录。配合同卷的 **MFT 枚举**（`FSCTL_ENUM_USN_DATA`），可以在**一次卷级基线**（`O(N)`，常数极小——Everything/voidtools 即以此索引数百万文件）之后，只读「自上次位点以来」的 USN 记录（`FSCTL_READ_USN_JOURNAL`，`O(Δ)`）拿到**卷内任意目录、任意扩展名**的变更文件清单。发现不再依赖目录约定，也不再依赖每次重扫——它是**一个持续跟读的位点**。

这正是「极巧妙/高性能」点：**不需要自己造 watcher、不需要遍历目录、不需要每回合扫**；OS 已经为此付出了记账成本，我们只是复用它。`ReadDirectoryChangesW` 只覆盖运行期、易丢事件；USN journal 覆盖**进程不在场时**发生的变更（含关机期间），天然解决「陈旧」。

**数据结构**
```
baseline:  { volume, journal_id, first_usn, next_usn_checkpoint }   # 位点
usn_event: (record, reason_flags{CREATE|DATA_EXTEND|DATA_OVERWRITE|RENAME_OLD|RENAME_NEW|DELETE},
            file_ref, parent_ref, name, timestamp)
cas:       blob_oid = sha256(content)  -> claim_cache[blob_oid] = ClaimRecord[]   # claim = f(content)
doc_index: path -> { blob_oid, body_hash, generation, anchor_ids[] }
id_index:  anchor_id -> (path, generation)            # O(1) hash
scope_idx: B-tree (scope, claim_type, status) -> roaring bitmap of anchor ids  # O(log A + k)
han:       HyperLogLog / exact set of "volume files whose header matched magic"  # O(1) 成员判定
```
- `claim = f(blob_oid, extractor_version)`：同一内容只抽取一次，跨路径/跨 rename 复用。
- **头部探针**：drift 期已把块挪到文档头（`drift/spec.md:201-206`），故「是否载体」= 读文件头 ≤4 KB 查 `anchor-header` magic，`O(1)`/命中文件；未命中即刻丢弃，不读全文。

**写入路径（这里指「发现器自身」的写）**
索引 worker 持续跟读 `next_usn`：`Δ` 条记录 → 按 repo 根前缀 `O(1)` 过滤（卷内无关活动直接丢）→ 对命中文件读头 → 命中则读全文 `extract_declared` → `O(log A)` upsert index + CAS。断点续读：持久化 `next_usn`。

**查询复杂度**
- `anchor_id` 查：`O(1)`。
- `scope × claim_type` 拉取：`O(log A + k)`（B-tree/roaring）。
- 成员判定「claim X 是否已发现」：bloom `O(1)`（FP 需二次确认）/ cuckoo `O(1)` 精确。
- 全局检测「是否有未同步变更」：读持久 `next_usn` vs OS 当前 `NextUsn`，`O(1)`。

**更新复杂度**：稳态 `O(Δ)`（Δ=卷内变更记录，再乘一个很小的过滤因子）；单条记录处理 `O(1)`；单文档抽取 `O(doc_bytes)`。

**失败模式（必须显式登记）**
1. **权限**：读 USN journal 需卷句柄（通常管理员 / `SeBackupPrivilege`）。**这是部署硬门**。
2. **journal 回绕**：`MaximumSize/AllocationDelta` 有上限；consumer 落后超过保留窗口 ⇒ 必须 `O(N)` re-baseline。→ 用「落后量 > 阈值即重建」的显式状态，不静默。
3. **非 NTFS / 网络盘 / 容器 / ReFS 差异** ⇒ 退化为 `ReadDirectoryChangesW` + 周期对账（保底但不保证关机期变更）。
4. **rename 语义**：`RENAME_OLD/NEW` 成对出现，索引要把 path 迁移而非删+建（否则世代/去重键漂移）。
5. **卷内噪声**：全卷变更含与 repo 无关者 → 必须路径前缀过滤；否则 `Δ` 被无关活动放大。
6. **多卷/工作区跨盘**：每卷一个位点，索引需合并。
7. **闭源环境/审计**：USN 读盘可能被安全策略禁。

**迁移成本**：中到高。需要：① 一个常驻低优先级索引 worker（可复用既有 worker 形态）；② 卷级权限申请；③ 首次 `O(N)` 基线；④ 与 L3 可弃缓存接线（`SnapshotStore` 目前无人消费，`impl/findings.md:127`）。不需改提取器。

**与 f37 契约**
- I1/L0：索引是 L3，事件可进 U1；**兼容**。
- **与 D6「不得以扫描全仓 md 作为枚举源」正面张力**：S2 的基线 `O(N)` 在字面上就是一次全卷枚举。**必须在文本层区分**：「每回合枚举源」vs「一次性基线 + 增量位点」。（→ §六 OQ-A，不自行消解）
- Merkle：CAS 的 `blob_oid` 天然可作 Merkle 叶内容寻址；配 S4 修 O(n²)。
- 属性图/范围偏序：抽取后可顺手产出边/坐标，兼容。
- U1：USN 事件**不应**直接灌 U1（会污染「治理决策」语义并违反 U1 低耦合）——U1 只记「发现了什么/谁确认」，原始 USN 留 L3。

---

### S3 · Git 对象树 + stat-cache 增量 + CAS 锚点索引

**机制原理**
本仓是 git 仓库（`D:\eureka_agent\.git` 实测存在）。git 本身已提供：① 内容寻址对象库；② `.git/index` 里的 stat-cache（`mtime/size/ino`）；③ `git diff-index` / `git diff-tree` 的 `O(Δ)` 变更集；④ `git ls-tree -r` 的树遍历。于是发现可以写成 **claim = f(blob_oid, extractor_version)**，变更检测复用 git 的「racily clean」判定（mtime+size 快速判同，命中则跳过哈希）。

**数据结构**
```
git_index_entry: (path, blob_oid, mtime_ns, size, ino)
claim_cache:     blob_oid -> ClaimRecord[]
anchor_index:    anchor_id -> (blob_oid, path, generation)
overlay:         untracked/ignored 路径的补充清单（必须单列，git 默认看不到）
```
- 每次刷新：读 `.git/index` stat 表 → 与上次快照 diff → 只对「疑似脏」文件重算（`O(Δ_files)`），命中提交/对象时直接取 `blob_oid` 无需自算 SHA。

**写入路径**：索引 worker 在边界（会话开始/定时/commit hook）触发 `git diff-index --cached` + `--others` 增量；结果刷 L3。**push**：可挂 post-commit / post-checkout hook 主动触发；默认是 pull 轮询。

**查询复杂度**：`anchor_id O(1)`；`scope×type O(log A + k)`；全局检测 = 比 `HEAD tree oid` + 工作区 dirty 水位 `O(1)`。
**更新复杂度**：`O(Δ_files)`（stat 快路径），最坏退化为 `O(M)`（全仓重算，例如时钟漂移/批量 touch）。

**失败模式**
1. **`.gitignore` 下的锚点不可见**（如 `test_reports/**`、临时产物被忽略）→ 与「任意非标」冲突。必须叠加 overlay 清单，或改用 `git ls-files --others --ignored`（代价高）。
2. **非 git 工作区**（`.eureka` 独立部署？）⇒ 整案失效。
3. **submodule / worktree / sparse-checkout** ⇒ 边界复杂。
4. `.git/index.lock` 竞争、大仓 `git status` 抖动。
5. **运行时生成、未提交的新锚点**：等 commit 才可见（若只读 HEAD）；用工作区 diff 可缓解。
6. 仓库历史极长时 `ls-tree -r` 是 `O(M)`，但仅基线/重建，不进热路径。

**迁移成本**：中。无需卷权限；需解决「ignored/untracked」与「非 git 降级」。

**与 f37 契约**：与 I1/L0 兼容（L3 索引）；与「禁全仓扫描」同样的**基线张力**（`git ls-tree -r` 是一次全仓枚举）；U1/属性图/偏序兼容；Merkle 可复用 `blob_oid`。

---

### S4 · 增量 MMR + roaring 倒排 + bloom（索引 / 服务层，正交）

**机制原理**
这三件不是发现源，而是**把「已发现集合」变成可 `O(1)/O(log n)` 检测、可证明、可诊断**的索引层；同时修掉现有 `MerkleDAG.add_leaf` 的 `O(n²)`（`impl/findings.md:110`：1000 叶 7.07s，1e5 ≈19.6h，不可接受）。
- **MMR（Merkle Mountain Range）**：append-only 增量 Merkle，`add_leaf` 摊还 `O(log n)`，包含证明 `O(log n)`，无需每次重算整根（替换 `_mth(self._hashes)` 全量重算，`merkle.py:165-179`）。
- **roaring bitmap 倒排**：`(scope, claim_type, status) → bitmap(anchor_ids)`，交并差近 `O(1)`（按容器），输出 `O(k)`。
- **bloom / cuckoo**：`O(1)` 成员判定「某 `anchor_id` / `body_hash` 是否已在索引」；bloom 有 FP → 命中需回表确认，cuckoo 精确但容量管理复杂。

**数据结构**：`MMR peaks[]`（持久化）、`roaring postings`、`bloom filter`；**根哈希 = 全局检测的 O(1) 锚**（C-HSG-14 的包含证明/roll-up 直接受益）。

**写入路径**：由 S1/S2/S3 产出的 `Δ` 批量 append/更新；`O(Δ log A)`。
**查询复杂度**：全局检测 `O(1)`（根哈希/水位比对）；诊断 `O(log A + k)`；成员 `O(1)`。
**更新复杂度**：`O(log A)`/叶（MMR）；删除走 tombstone（MMR 本身 append-only）+ 周期 compaction。

**失败模式**：bloom FP（假「在」→ 需二次确认）；MMR 只追加 ⇒ 删除靠 tombstone，长期需 compaction，否则膨胀；roaring 内存（极大规模下按容器切分）；**它自己发现不了任何东西**——没有 S1/S2/S3 喂它就只是空转。

**迁移成本**：中。可作为**纯替换**：先把 `MerkleDAG` 的建树换成 MMR（局部改动，收益确定），再逐步接入倒排。契约上无冲突（只是把「O(1)/O(log n)」从原则变成事实）。

**与 f37 契约**：与 C-HSG-14（Merkle 包含证明 / roll-up / 范围偏序）**正合**；与 C1（O(1)/O(log n) 检测）**正合**；与 I10（关键簇保留、还有 K）配合良好（roaring 计数 + 有界枚举）。

---

## 三、方案组合与推荐拓扑

四案不是四选一：**发现源选一个（S1/S2/S3）+ 索引层固定 S4**。推荐：

```
┌──────────────────────────── 发现层（D1/D3） ────────────────────────────┐
│  S1 写路径自注册（权威 push 快路径）                                     │
│      └─ 合法写入 = 0 延迟可查（forward 覆盖 100%）                      │
│  S2 USN journal（OS push 兜底）                                         │
│      └─ legacy / 旁路 / 关机期变更 / 非标目录 全覆盖（O(Δ) 稳态）        │
│  （S3 git 增量 = 非 NTFS 或无卷权限环境下的等价备选）                    │
└─────────────────────────────────────────────────────────────────────────┘
                                   │ Δ
                                   ▼
┌──────────────────────────── 索引层（L3，可弃） ─────────────────────────┐
│  S4 增量 MMR（完整性/包含证明，修 O(n²)）                               │
│     + roaring 倒排（scope×type×status，O(log A+k)）                     │
│     + bloom/cuckoo（O(1) 成员判定）                                    │
└─────────────────────────────────────────────────────────────────────────┘
                                   │ 查询
                                   ▼
        pull: anchor_view / 信号卡（O(1) 全局检测 + O(log A+k) 诊断）
```

**为什么不是只选 S1**：S1 覆盖率取决于「所有锚点都走 Homura 写路径」这条不变量，而**当前缺陷恰恰是不变量被绕过/历史存量**（impl：135 份中 130 落在前缀内、5 份 F701 系统性不可见，`impl/findings.md:140`）。只靠 S1 会把「发现」变成「信任一条尚未被强制执行的纪律」。
**为什么不是只选 S2**：S2 需要卷级权限 + 常驻 worker；在 CI/容器/非 Windows 上不可用。S1 是它的零成本快路径，两者互补。
**为什么 S4 必须有**：即使发现源给出 `Δ`，没有 MMR/roaring，查询仍是线性扫，O(1)/O(log n) 只是口号；且现有 O(n²) Merkle 在 1e5 级直接不可用。

---

## 四、方案排名草案（standalone，供 GL-AD 取舍）

| 排名 | 方案 | 理由 | 主要风险 |
|---|---|---|---|
| **1** | **S2 + S4** | 唯一能同时对「任意非标锚点 / 大项目 / 长项目 / 大集群」给到稳态 `O(Δ)` 发现 + `O(1)/O(log A)` 查询，且天然解决关机期/进程不在场的陈旧问题 | 卷权限、journal 回绕、与 D6「禁全仓扫描」的文本冲突需人类裁决 |
| **2** | **S1 + S4** | 契约最干净（不碰目录、不碰 U1 反向依赖），实现成本最低，前向覆盖 100% | 覆盖率依赖 I13 被真正执行；legacy/旁路不可见；强依赖 Homura 写路径 |
| **3** | **S3 + S4** | repo 原生、无卷权限、复用 git CAS，增量成本极低 | ignored/untracked 盲区、非 git 失效、基线仍是全仓枚举 |
| **4** | **S4 单独** | 只是索引层，不是发现源 | 无法独立解决发现，只能修性能与查询 |
| — | S1+S2+S4（组合） | **推荐落点**：快路径 + 兜底 + 服务层 | 复杂度最高，须分阶段落地（先 S4 修 O(n²)，再 S1，再 S2） |

> 排名是**性能/覆盖率**维度的；若把「部署可用性/权限」加权，S3/S1 会上浮。请 GL-AD 明确加权口径（→ OQ-D）。

---

## 五、明确标注（任务要求逐项）

| 方案 | 依赖固定目录 | 依赖 Homura 推理 | push | pull |
|---|---|---|---|---|
| S1 | **否**（写路径不判目录） | **是**（写路径=Homura；但**不做语义推理**，只做写入登记） | 是 | 是（读索引） |
| S2 | **否**（全卷任意路径） | **否** | 是（OS journal 推送） | 是（读位点/索引） |
| S3 | **否** | **否** | 可（hook） | 是（默认） |
| S4 | 否 | 否 | 否（被动接收 Δ） | 是 |

> 关于「依赖 Homura 推理」的精确口径：S1 依赖的是 **Homura 的写路径位置**，**不是** Homura 的推理能力；D2 抽取仍是确定性提取器（C15/C12 要求）。这是与「不能过度依赖 Homura 基座」最接近的合规形态，但**仍是结构性依赖**，须在 OQ-C 明示。

---

## 六、与 f37 现有契约的冲突登记（**不裁决，待人类/GL-AD**）

| # | 冲突/张力 | 原文 | 影响方案 | 待裁问题 |
|---|---|---|---|---|
| **X1** | 「任意非标锚点发现」 vs 「禁止全仓扫描作枚举源」 | `drift/spec.md:220`「**不得**以"扫描全仓 md"作为枚举源」；`f37/spec.md:61`「不做全量历史扫描」 | **S2/S3 的基线、S1 的 backfill** | **OQ-A** |
| **X2** | 发现域 = 文档级还是 claim 级 | theory §5.3：文档级禁、claim 级仅限已注册载体（`theory/findings.md:228-235`） | 全部 | **OQ-B** |
| **X3** | 发现结果能否影响闭合 | C12/C13：L2/L3 只提案；L0/L1 才可影响（`spec.md:250-257`） | 全部（尤其 S2 自动发现） | **OQ-E** |
| **X4** | 索引落点是否可弃 | L3 定义为可弃可重建（`spec.md:152`）；但 S2 的 `next_usn` 位点重建需基线 | S2/S4 | **OQ-F** |
| **X5** | 是否引入"sidecar/附属文件" | `spec.md:202`「不引入 sidecar / 逐锚点文件」 | S2/S3 的索引文件本身 | 索引是 **L3 单库**而非逐锚点 sidecar，**判为兼容**；但需确认（OQ-F） |
| **X6** | U1 低耦合 | `theory/findings.md:256`：U1 不反向依赖任何 Unit | S2 若把 USN 灌 U1 | 明确规定：USN 原始记录**只入 L3**，U1 只记「发现/确认」治理事件 → 判为兼容 |
| **X7** | 非标锚点"合法性/正式化"归属 | I12/I13：Homura 负最终责任 | S2 自动发现 | 发现 ≠ 正式化；S2 只能产出「候选/提案」，正式化仍过 Homura → 兼容，但须写死边界（OQ-E） |

> 本叶立场：X1/X2 是**需求口径问题**，不是工程实现能自行消解的；X3/X4/X7 是可工程化收敛的，但需要一句明确裁决。

---

## 七、开放问题（选择题化，供 GL-AD/人类）

> 每题给 2–4 个互斥选项；**不填空**。

**OQ-A（发现域与基线扫描边界）——最关键**
「发现任意非标锚点」是否允许**一次性全量基线**（`O(N)`，仅首次/重建）+ 增量位点？
- **A1** 允许：明确把 D6 改述为「**禁止把全仓扫描作为每回合枚举源**」，一次性基线 + 增量合法（推荐）。
- **A2** 不允许：保持 D6 字面，则「任意非标锚点」**永久排除**，只能发现已注册载体/清单内文档。
- **A3** 有条件允许：基线只在**离线/低优先级窗口**跑，不进每回合热路径，也不进会话注入判定。
- **A4** 允许但**分域**：仅对声明可信等级的路径域做基线，其余域仍走注册表。

**OQ-B（发现的语义权威等级）**
发现出的东西是什么？决定 D2 与闭合判定的关系。
- **B1** 发现**仅提案**（L2/L3），必须 Homura 确认才影响闭合（最保守，合 C12/C13）。
- **B2** 分层：**显式 `anchor-header` 块**（L0）可直接影响闭合；自由文本/正则命中（L2/L3）只提案（推荐）。
- **B3** 发现即认领（不推荐：与 C12/C5 冲突）。

**OQ-C（发现源首选 / Homura 依赖上限）**
- **C1** S2（USN journal）为首选 + S1 快路径（推荐，需卷权限）。
- **C2** S1（写路径自注册）为首选，接受「覆盖率依赖 I13 被真正执行」。
- **C3** S3（git 增量）为首选，接受「仅 git 工作区 + ignored 盲区」。
- **C4** S2/S3 双源按环境自动降级（工程最稳，实现最贵）。

**OQ-D（排名加权口径）**
- **D1** 以**覆盖率/性能**为主加权（则 S2+S4 第一）。
- **D2** 以**部署可用性/零权限**为主加权（则 S1/S3 上浮）。
- **D3** 以**契约合规零冲突**为主加权（则 S1 第一，但需承认覆盖率缺口）。

**OQ-E（发现 → 正式化的边界）**
- **E1** 发现器可产出**候选**并写入 L3「待确认队列」，Homura 批量确认（推荐）。
- **E2** 发现器只**报告**，不落任何候选，避免污染。
- **E3** 发现器可直接把 L0 块入册（仅当块已显式声明，且不越 I12/I13）。

**OQ-F（索引落点与可弃性）**
- **F1** 单库 L3（`readmodel.sqlite`）+ U2 投影器注册（推荐，最多一处新写面）。
- **F2** 独立 L3 库 + 独立 worker（隔离好，但与「无人消费的 SnapshotStore」同风险）。
- **F3** 不落盘（每轮重建）——与 O(1) 要求直接冲突，仅作对照基线。

**OQ-G（陈旧/回绕语义）**
- **G1** USN 落后超阈值 ⇒ **显式 `BLOCKED(rebaseline_required)`**，绝不静默。
- **G2** 自动静默 re-baseline（不推荐：违反「四值判据」精神）。
- **G3** 降级为 watcher + 周期对账，标注「关机期变更可能漏」。

---

## 八、边界声明与未验证项

- 写面：仅 `test_reports/f37/drift/anchor-discovery/schemes/candidates.md`。
- 未写：`public/**`、`.eureka/**`、`.anchors/**`、`modules/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.trae/specs/**`。
- 未跑 dev/live、未启子进程、无弹窗、无网络、无 LLM；单命令 ≤120s；本叶总时长 <5min。
- **未做独立复核**（本叶产物属自建方案结论）：建议 GL-AD 另派叶做两项**盲复核**——① 复算 §〇/§一 的复杂度声明与 `impl/findings.md` 实测是否自洽；② 抽查 §六 X1/X2 的原文引文（须与 `drift/spec.md:220`、`theory/findings.md:228-235` 逐字一致）。
- **未验证**：USN journal 在本机是否可读（需卷权限，本叶不越界试）；MMR/roaring 的实际常数（未写原型）；`SnapshotStore` 接线可行性（仅引 impl 结论「无人消费」）。
- 所有「推荐」均为**方案层建议**，不构成契约变更、不构成闭合声明。
