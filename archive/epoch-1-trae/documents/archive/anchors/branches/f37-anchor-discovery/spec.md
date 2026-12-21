# f37-anchor-discovery · Spec（发现机制设计）

- 状态：**实现定形（四锚已补 2026-11-13；GN-004 第三轮通过）；落地已执行（WP-01..09）；2026-11-16 LAND-GN004 R2 CAUTION-PASS；人类 [V] 已接受（带残差）；LAND-G2 done，但不可宣称全包闭合**。
  - 〔修订引文〕原状态：「**实现定形（四锚已补 2026-11-13；GN-004 第三轮通过；待人类裁决；不启动 Homura's Gun 落地）**」
  - 〔修订引文〕原状态：「**设计草案（待人类裁决开放问题后方可执行）**」（2026-11-12）
- 日期：2026-11-12（原设计）／2026-11-13（实现定形 + 四锚）
- 作者：f37 锚点发现研究组（GL-AD 整合，5 个只读/构造叶 + 1 独立核验叶）
- 性质：只做设计，不写产品代码；不裁决契约；不宣称闭合
- 上游：`.trae/specs/f37-homura-s-gun/**`、`.trae/specs/f37-b7-reconcile-overhaul/**`、`.trae/specs/f37-drift-repair/**`
- 研究报告：`test_reports/f37/drift/anchor-discovery/report.md`

---

## 1. 背景与问题

长程实践中，锚点是跨断面的唯一连续载体。f37 已定义「检测与诊断分离：全局检测必须 O(1)/O(log n)」（`f37-homura-s-gun/spec.md:52`），并规定了 Merkle DAG + 属性图 + 范围偏序的结构层（`:179-181`）。但这些是**已声明锚点的组织与证明层**，**不回答「锚点怎么被找到」**。

现状实现（实测）：
- 发现 = 逐 scope 前缀 `os.walk` + 只收 `.md` + cap=64 截断 + 逐文件解析（`u0_hsg_signal.py:389-432`）。
- 无持久索引、无增量、无 O(1)/O(log n) 路径；Merkle 建树 O(n²)（1000 叶 6.31s，1e5 外推 ≈19.6h）。
- 135 份语料在默认 cap=64 下**命中 0 份**；5 份非标文档（路径不在任何 scope 前缀）**系统性不可见**。

**核心问题（人类纠正后的正确问题）**：在「**任意非标锚点** + 大项目/长项目/复杂项目 + 大 agent 集群」下，如何做**高性能锚点发现**——不靠固定目录、不过度依赖 Homura 基座、支持增量与一致性。

---

## 2. 意图考古结论（为何需要本设计）

| 问题 | 结论 |
|---|---|
| 原 spec 是否明确表达「高性能发现」意图？ | **否**。只有 §1.3 一条 O(1)/O(log n) 原则 + §1.4「不做全量扫描」非目标，无机制、无作用集合、无验收项 |
| 给的是机制还是原则？ | **原则 + 数据结构**（Merkle/属性图/偏序），非发现机制 |
| 现状假设？ | 固定目录 + `.md` + registry 前缀 + 显式清单 + 会话 scope |
| Homura 依赖方向？ | I12/I13 把**正式化责任**交给 Homura，但发现链**不调用** Homura/LLM；「不能过度依赖 Homura 基座」针对的是不要把发现推给 Homura 推理 |

⇒ 本设计补上「发现层」，且把 Homura 限定为**正式化权威**而非**发现引擎**。

---

## 3. 设计原则

1. **发现 ≠ 声明 ≠ 正式化**：发现产出候选/提案；正式化归 Homura（I12/I13）；发现不得直接产生 `SUPPORTED`。
2. **变更信号驱动，而非目录遍历**：热路径只消费「什么变了」（Δ），稳态检测 O(1)。
3. **内容寻址**：`claim = f(blob_oid, extractor_version)`；同内容跨路径/跨 rename 复用，去重免费。
4. **分层索引，可弃可重建**：索引落 L3（U2 投影器），可删重建；不碰 U1（U1 不反向依赖任何 Unit）。
5. **四值一致性**：`FRESH / STALE(rebaseline_required) / DEGRADED / UNKNOWN`，**绝不静默**把陈旧当新鲜。
6. **诚实下界**：首次/重建 Ω(N)；稳态 O(Δ)；检测 O(1)；诊断 O(log A+k)。不把 O(1) 说成首次发现。
7. **push + pull 双通道**：变更源可推送（USN 读线程 / hook）或按水位轮询（pull）。

---

## 4. 语义分层（判据基座）

| 层 | 问题 | 输出 | 复杂度 | 承担者 |
|---|---|---|---|---|
| **D1 文档级枚举** | 哪些文件**可能**是载体？ | `path` 候选集 | 基线 O(N)；增量 O(Δ)；检测 O(1) | **变更信号源** + 持久索引 |
| **D2 claim 级抽取** | 文件里哪段是声明？ | `ClaimRecord[]` | O(doc_bytes)，仅对命中变更文档 | 确定性提取器（L0/L1 可影响闭合；L2/L3 只提案） |
| **D3 变更检测/陈旧** | 自上次什么变了？还作不作数？ | Δ 集 + 失效标记 | O(Δ) / 检测 O(1) | 变更源 + 对账 worker |

> 现行实现把三层揉在一条 `os.walk + 逐文件 parse` 里——既慢又漏。**本设计的核心即把三者拆开。**

---

## 5. 推荐架构：分级变更信号源 × MMR 新鲜度预言机 × 内容寻址 claim 缓存 × 待确认队列

```
┌──────────────────── 发现层（D1/D3） ────────────────────┐
│  A1 写路径自注册（权威 push 快路径；合法写入 0 延迟可查） │
│  A2 USN Journal（OS push 兜底；全卷任意路径/后缀/O(Δ)）  │
│  A3 Git stat-cache（非 NTFS / 无卷权限的等价备选）        │
│  A4 有界全扫（仅在基线/重建/对账窗口，不进热路径）        │
└──────────────────────────┬──────────────────────────────┘
                           │ Δ（候选文档 + content_hash）
                           ▼
┌──────────────────── 抽取层（D2） ───────────────────────┐
│  头部 magic 探针（≤4KB）→ 未命中即丢；命中才全文抽取      │
│  claim = f(blob_oid, extractor_version)（内容寻址缓存）    │
└──────────────────────────┬──────────────────────────────┘
                           │ Δ（ClaimRecord + scope/type/status）
                           ▼
┌──────────────────── 索引层（L3，可弃可重建） ────────────┐
│  MMR（增量 Merkle，O(log A) 追加 / 包含证明；修 O(n²)）    │
│  roaring 倒排（scope×type×status → bitmap；O(log A+k)）    │
│  bloom/cuckoo（O(1) 成员判定，FP 二次确认）                │
│  待确认队列（发现候选 → Homura 批量正式化）                │
└──────────────────────────┬──────────────────────────────┘
                           │ 查询
                           ▼
        pull: anchor_view / 信号卡（O(1) 检测 + O(log A+k) 诊断）
```

### 5.1 发现源适配器（分级，自动降级）

| 适配器 | 触发 | 覆盖 | 稳态成本 | 前置 |
|---|---|---|---|---|
| A1 写路径自注册 | Homura 写锚点 | 合法写路径（前向 100%） | O(1) 事件 | 依赖 I13 被执行 |
| A2 USN Journal | 卷级变更流水 | 全卷任意路径/后缀、含关机期 | O(Δ) | 卷句柄（完整读权限**未验证**） |
| A3 Git stat-cache | 会话边界/hook | git 工作区 | O(Δ_files) | 非 git 失效、ignored 盲区 |
| A4 有界全扫 | 基线/重建/对账窗口 | 全域 | O(N)，低频 | 不进热路径 |

**降级语义**：A2 不可用 → A3；A3 不可用 → A4 周期对账并标 `DEGRADED`。任何降级都显式记录盲区，不静默。

### 5.2 数据结构（概念层）

```
baseline:   { source, volume/ref, first_pos, next_pos_checkpoint, root_hash }
usn_event:  (record, reason_flags, file_ref, parent_ref, name, timestamp)
git_entry:  (path, blob_oid, mtime_ns, size, ino)
claim_cache: blob_oid -> ClaimRecord[]
anchor_index: anchor_id -> (path, generation, scope, claim_type, status, body_hash)
path_index:  path -> { blob_oid, body_hash, generation, anchor_ids[] }
scope_idx:   B-tree (scope, claim_type, status) -> roaring bitmap(anchor_ids)
mmr:         peaks[]（持久化，O(1) 根哈希 = 全局新鲜度预言机）
pending:     candidate(anchor_id, path, evidence) -> awaiting Homura formalize
```

### 5.3 复杂度契约

| 操作 | 复杂度 | 备注 |
|---|---|---|
| 首次发现 / 重建基线 | O(N) | 一次性，低优先级窗口 |
| 稳态增量发现 | O(Δ) | 热路径不遍历目录 |
| 全局新鲜度检测 | **O(1)** | 比对持久根哈希 / `next_pos` |
| 按 id 查询 | O(1) | 哈希主键 |
| 范围诊断 | O(log A+k) | roaring |
| 成员判定 | O(1) | bloom FP 二次确认 / cuckoo |
| MMR 追加 / 证明 | O(log A) | 替换现 O(n²) |

### 5.4 一致性 / 陈旧

- `FRESH`：`current_pos` == OS/VCS 当前水位，且根哈希匹配。
- `STALE(rebaseline_required)`：USN 落后超保留窗口 → 显式状态，**不静默重建**。
- `DEGRADED`：仅 watcher / 无卷权限 → 标注「关机期变更可能漏」。
- `UNKNOWN`：无任何变更源可用 → 发现结果不可信，不得进闭合判定。

### 5.5 与现有契约的关系

| 契约 | 关系 |
|---|---|
| I1（L0 唯一事实） | 兼容：索引是 L3 可弃投影；USN 原始记录只入 L3 |
| I5（禁自指） | 兼容：发现候选不进入支持集，除非经 Homura 正式化 + 权威 |
| I12/I13（Homura 正式化） | 兼容：发现 ≠ 正式化；候选入待确认队列 |
| C12/C13（L2/L3 只提案） | 兼容：自由文本/正则/LLM 发现只提案；L0 显式块可影响闭合（OQ-B） |
| C14（claim_type 适配器注册） | 兼容：非标形态仍走适配器注册 |
| C-HSG-14（Merkle/roll-up/偏序） | 正合：MMR + roaring 直接服务 |
| 六稿 U1（不反向依赖） | 兼容：不把发现逻辑放进 U1 |
| 六稿 U2（投影器注册表） | 兼容：发现作为新投影器 |
| `f37-drift-repair:220`（禁全仓扫描枚举源） | **正面张力**：一次性基线 vs 禁全扫 → OQ-A |

---

## 6. 验收判据（设计层，待执行时细化）

- **C-AD-1 覆盖**：任意路径（含非注册前缀、非 `.md`、`.eureka/` 类）的声明锚点可被发现；以 5 份 F701 文档回归为最小反例集。
- **C-AD-2 复杂度**：稳态全局检测 O(1)（根哈希/水位比对），范围诊断 O(log A+k)；1e5 级不出现 O(N) 热路径。
- **C-AD-3 增量**：改一个文件，稳态发现只处理 Δ，不重扫全域（可观测计数）。
- **C-AD-4 一致性**：回绕/降级/失联显式落四值状态，不得静默当 FRESH。
- **C-AD-5 不越权**：发现只产候选；无 Homura 正式化不得影响闭合（I12/I13/C12）。
- **C-AD-6 性能修复**：Merkle 追加 O(log A)（替换 O(n²)），1e3 不再 6s 级。
- **C-AD-7 可维护**：索引可删重建；重建 = O(N) 且可断点续读。
- **C-AD-8 Homura 依赖上限**：Homura 停摆时，A2/A3 仍能发现（覆盖率降级但不为零），且状态标 DEGRADED。

---

## 7. 非目标

- 不做 ZK；不做「证明锚点为真」的法庭；不重写账本历史。
- 不要求所有文档都成为锚点（仅对声明了 claim 的文档负责）。
- 不把语义判断交给机械谓词或 LLM 发现（语义仍归 GN-004/人类）。
- 不在本设计内落产品代码。

---

## 8. 风险与回退

| 风险 | 缓解 | 回退 |
|---|---|---|
| USN 权限/环境不可用 | 分级适配器自动降级 A2→A3→A4 | 回 A4 周期对账，标 DEGRADED |
| USN 回绕丢事件 | 落后超阈值显式 `STALE(rebaseline_required)` | 重建基线 O(N) |
| MMR/roaring 依赖缺失 | 只用标准库可实现的最小版（镜像/排序数组） | 回退到排序数组 + 二分 |
| 旁路写入（不走 Homura/变更源） | A2/A4 对账兜底 | 标 DEGRADED，不静默认绿 |
| 与 `drift:220` 冲突 | OQ-A 人类裁决改述 | 若维持字面，则限缩需求 |

---

## 9. 待人类裁决（详见 `decision.md`）

OQ-A（基线边界）· OQ-B（权威等级）· OQ-C（发现源/Homura 依赖）· OQ-D（加权口径）· OQ-E（发现→正式化边界）· OQ-F（索引落点）· OQ-G（陈旧/回绕）· OQ-H（N 定义）· OQ-I（文档级 vs claim 级）。

---

## 10. GL-GAP 刺探结论（2026-11-13 追加）

> 原始证据：`test_reports/f37/drift/anchor-discovery/gap/GAP_REPORT.md`；整体方案：`gap-plan.md`。
> 独立核验：24 PASS / 4 MISMATCH / 3 GAP / 0 UNDECIDABLE（`gap/verify/VERIFY_GAP.md`）。

**已证明（定性）**：
1. 热路径非 O(N)：1e4→1e7，query_id 8.2→39.0µs、segment k100 0.696→2.408ms、Δ100 持平；N=1e5 全扫比索引慢 78×（核验值）。
2. memory 后端 1GB 交叉点 N≈2.15e6；1e6+ 必须落盘/分片。
3. CUI 持久化短板已定位：`synchronous=FULL`+每对象 commit（1e4 87.4s）；反向 Δ 单帧 >1MB（1e4 3.94MB）→ `CUI-E-204`；分段 256KB 后读回 N/N。
4. RDCW watcher 非管理员可用且 1e3/1e4 捕获 100%；但同步溢出「TRUE+0 字节」会静默丢事件（4KB+停滞 → 2999/3000）。
5. watcher-only 无持久账本，停机窗口变更永久缺失；四值必须显式（DEGRADED/STALE/UNKNOWN，绝不静默 FRESH）；USN 仍 `BLOCKED(WinError 5)`。
6. CUI D1/D3 → HTM1 D2 在 1e4 端到端可用（Δ1/10/100 = 9.2/37.6/248.6ms，recall 1.0，delete 消失）；但 CUI 事件无 anchor_id、op 词表不一致、双投影无水位。
7. 分片基线可后台/可恢复/不阻塞注入（1e4 索引 0.044s、1e5 1.192s、resume final/unique=N、构建期注入 p95 1.08× 空闲）。

**已修正/降级（核验）**：
- wp1 R1/R2 精确倍数不可复现（1.87×/168× → 核验 1.26×/78×）；非 O(N) 定性保留。
- wp1 1e7 cold open 2385ms 仅单跑观测；wp5 chain 分项恒等式不成立；wp6 medians 证据不足；wp7 1e6 build 以 11.92s 为准；wp2 fs 1e4 不作 baseline。

**规模边界**：1e4–1e6 实测可用；1e7 热路径实测、构建 141–219s/索引 ~2GB；**1e8 真实文件全量基线本机不可达**（索引 ~20.5GB、构建 ~23.5min 下界、真实文件 Ω(N)）。

## 11. 最终架构与工作包（建议，见 `gap-plan.md`）

- **角色边界**：CUI DJCT = D1/D3 + 内容/版本/回滚 + 四值 + 基线分片；HTM1 = D2 探针/claim 抽取 + anchor 索引 + 注入段；桥 = 单一 change schema + `(path, content_oid)` 连接键 + 水位对账。
- **持久化**：CUI WAL+NORMAL+批提交+缓存 seq/offset；reverse 分段 256KB+清单+流式 undo；memory ≤1e5 缓存；索引分片 SQLite。
- **变更源**：RDCW 主 + 溢出修复 + 周期对账 + 四值；USN 提权可选。
- **冷启动**：分片 manifest + 后台 + 断点续跑 + reader `not_ready`。
- **工作包**：WP-01 契约冻结 → WP-02 持久核 / WP-03 分片索引+注入 / WP-04 D2 边界 → WP-05 四值 / WP-06 冷启动 / WP-07 多写者 → WP-08 对账/边界。验收与回退见 `gap-plan.md` §3/§4。

## 12. 新增待人类裁决（详见 `decision.md` §E）

OQ-J 持久化路线 · OQ-K 规模目标 · OQ-L 变更源 · OQ-M D2/change schema · OQ-N 注入段归属 · OQ-O 多写者 · OQ-P 冷启动 · OQ-Q 1e8 边界 · OQ-R >4KB header。

---

## 13. 实现定形（2026-11-13 追加；四锚叶 SPEC 编写）

> 性质：**只做实现定形（设计约束）**，不写产品代码、不改契约、不宣称闭合；凡标 `[设计建议]` 者**尚未成为契约**。
> 上游：`gap-plan.md`、`lifecycle-plan.md`、`gap/GAP_REPORT.md`、`lifecycle/verify/VERIFY_LIFE.md`、`prebatch/GL_PRE_GROUP_CONTRACT.md`、`.trae/documents/20261113_模块14_CUI鲁棒性前置批.md`。
> 全文口径：**「设计/声明」≠「已实现」**；现状事实一律附 `file:line` 或证据指针，设计建议一律带 `[设计建议]`。

### 13.0 定形范围与启动门

- 本批（PRE）性质：CUI 鲁棒性前置批**进行中** + 四锚补齐；**落地已执行（WP-01..09；LAND 审查完成（[V] 已接受））**。〔旧表述引文〕「本批（PRE）性质：CUI 鲁棒性前置批进行中 + 四锚补齐；不启动 Homura's Gun 落地」。
- **启动落地的四道门（全开才可启动 WP-02 及以后）**：
  1. **PRE 门**：PRE-F1 / PRE-F2 / PRE-F3 / PRE-F4 全部销号（红先证 RED+GREEN、恢复证据、器械自检、f38 定向回归），证据落 `test_reports/f37/drift/anchor-discovery/prebatch/evidence/**`。
     - 当前状态（2026-11-16）：PRE 门 + 契约门 + 治理门已过，四门已开、落地已执行；**LAND 审查完成（LAND-GN004 R2 CAUTION-PASS；人类 [V] 已接受（带残差）；LAND-G2 done）——不可宣称全包闭合**。〔旧态引文〕2026-11-13：「人类 [V] 未给、WP-01 契约门未开 ⇒ 不得写成整体闭合或已启动落地」。
  2. **契约门**：WP-01 的 `ChangeRecord` / `AnchorRecord` / `InjectionSegment` / `PendingCandidate` / `ShardManifest` 经 **s0601 MINOR** 冻结。
  3. **治理门**：本四锚过 **GN-004**（完整读取，不得限读）。
  4. **人类门**：人类 `[V]` 批准（16 项裁决 + 启动落地）。
- **禁止**：把 `BLOCKED` / `UNDECIDABLE` 写成 `PASS`；把「变更信号可用」当作「发现已完成」；把「设计已定形」当作「产品已实现」。

#### 13.0.1 10 类生命周期场景覆盖映射（冻结清单，补齐 VERIFY D3）

| # | 任务场景 | 本 spec 落点 | 上游落点 |
|---:|---|---|---|
| 1 | 初始化 / 冷启动 | §13.3.7 + §13.4 D6 | `lifecycle-plan.md` §3 |
| 2 | 增量扳机点 | §13.3.4（迁移/触发）+ §13.1（D1/D2/D3） | §4 |
| 3 | 灾难 / 索引损坏 | §13.4 D1–D8 | §5 |
| 4 | 降级 Homura | §13.1（Homura 行）+ §13.2.4（pending）+ §13.8 | §6 |
| 5 | 人工 / 迁移锚点 | §13.2.2（origin/身份）+ §13.8（rename 依赖） | §7 |
| 6 | 锚点净化协调 | §13.4（来源/隔离）+ 拓扑 §3（写面） | §8 |
| 7 | 对账 / 防爆 / 不干扰 | §13.3.7（不阻塞边界）+ C-AD-14 | §9 |
| 8 | 集群 / 多写者 / 跨进程 | C-AD-15 + 拓扑 §3/§6 | §10 |
| 9 | 可观测状态机 | §13.3.1 + C-AD-16 | §2/§11 |
| 10 | 生命周期边界 | §13.8（>4KB/rename/USN）+ C-AD-17 | §12 |

> 本清单为**任务级冻结口径**（10 类）；后续任何场景增删须改本表并留痕，不得以「域级覆盖」替代清单级核对。

### 13.1 角色边界（定形）

| 层 | 拥有 | 不拥有 | 写面/通道 | 关键禁止 |
|---|---|---|---|---|
| **CUI DJCT** | D1 变更源、D3 陈旧、内容/版本（journal/CAS/tree/checkpoint/rollback）、四值、基线分片、单写者锁 | anchor 语义/抽取/注入段 | `modules/模块14_崔判官系统/cui/**`（`cui/api.py` / `cui/core/**` / `cui/root/**` / `cui/adapters/**`） | 不把 anchor 索引塞进 tree；不反向依赖 HTM1 |
| **HTM1** | D2 ≤4KB 头探针/claim 抽取、anchor 元数据索引、查询、注入段格式化 | 内容真值/版本历史/回滚 | `modules/模块0_核适配层/u0_hsg_signal.py` 及后继索引模块 | 热路径不重读全文；不拥有 `content_oid` 真值 |
| **桥** | 单一 `ChangeRecord` 映射、`(path, content_oid)` 连接键、双投影水位对账 | 语义裁决 | `u0_http_bridge.py` 及桥侧映射器 | 字段缺失必须显式失败，不得默认值糊过去 |
| **Homura** | **正式化权威**（`governance_submit(anchor)` → 人类裁决 → Homura 写状态） | 发现引擎；不得被当作发现推理器 | `.anchors/**`（仅 Homura） | **任何发现层/降级路径都不得直写 `.anchors/**`**；不得 `task` 直拉（`Homura_prompt.md:18`） |
| **U1 / U2** | U1 append-only 事件账本；U2 投影器注册 | 不反向依赖任何 Unit | `modules/模块1_治理事件日志/**`、`modules/模块2_状态投影引擎/**` | 索引是可弃 L3 投影；U1 不承载发现逻辑 |

### 13.2 契约定形（草案；权威落 `public/schema/`，须 s0601 MINOR；`[设计建议]`）

> 本节为**字段级设计**，不是已冻结契约；WP-01 才负责落 schema 与消费方契约测试。

#### 13.2.1 `ChangeRecord`（CUI 与 HTM1 唯一变更词表）

| 字段 | 类型/取值 | 必填 | 语义 |
|---|---|---|---|
| `op` | `add \| modify \| delete \| rename` | 是 | **唯一合法词表**；CUI 现状 `change/add/unlink` 与 HTM1 `modify/add/delete` 必须经映射归一，**非法 op 直接拒绝，不得猜测** |
| `path` | string | 是 | 仓库相对路径（`/` 分隔） |
| `from` | string | 仅 `rename` 必填 | 源路径；非 rename 出现即非法 |
| `anchor_id` | string? | 否 | 已知锚点身份；未知则 `null`（不得编造） |
| `content_oid` | string? | 否 | 内容对象 id；`delete` 允许为空但必须带 `before_hash` |
| `before_hash` | string? | `delete`/`modify` 必填 | 变更前内容哈希（delete 的 before image 由内容层反查，GAP-D2） |
| `version` | string | 是 | 契约版本（语义版本），消费方按 MAJOR 拒绝 |
| `source` | `a1 \| rdcw \| usn \| git \| reconcile` | 是 | 来源；用于跨源去重与权威排序 |
| `seq` | int | 是 | 单调序号（per-source 子水位 + 全局归并水位） |
| `ts` | int (ms) | 是 | 采集时刻（仅审计，不参与真伪裁决） |
| `cross_volume` / `case_only` | bool | 否 | rename 语义（跨卷非原子；仅大小写由对账发现） |

**不变量**：`op=rename` ⇔ `from` 存在；`op=delete` ⇒ `before_hash` 存在；`seq` 不得回退（回退 = `CUI-E-307` 类显式错误）。

#### 13.2.2 `AnchorRecord`（HTM1 索引行；身份 vs 元数据分离）

`{ anchor_id, path, scope, claim_type, status, body_hash, content_oid, generation, supersedes?, origin, source_state }`

- `anchor_id` = **身份**；`path` = **元数据**（rename 只迁 path，不改 id/generation/body_hash）。
- `origin ∈ {declared, imported, inferred, legacy, unknown}`（独立字段，**不扩 `provenance` 枚举**，Q6）。
- `source_state ∈ {FRESH, STALE, DEGRADED, UNKNOWN, REBUILDING, INITIALIZING, QUARANTINED, DRAINING}`：**I-4 的来源盖章点**（缺此字段则 I-4 不可判）。

#### 13.2.3 `InjectionSegment`（注入段；单一 formatter 产出）

`{ version, generated_at, watermark{q_event,q_write,q_effect}, coverage{state: complete|partial, missing_shards[], not_ready_count, timeout_count, k_truncated?}, items[] }`

- `items[]` 每条带 `anchor_id / path / claim_type / status / source_state / body_hash`；**按 `path` 排序 + `anchor_id` 去重**（O(k)，永不整表扫；N1 / GAP-A2）。
- `items==0` 时必须联合判定：`not_ready_count>0 || timeout_count>0` ⇒ 表达「未就绪/不可判定」，**不得表达「没有锚点」**（I-7）。
- `k>500` ⇒ 显式 `k_truncated=true` + 计数，**不得静默截断**（anti-explosion E2）。

#### 13.2.4 `PendingCandidate`（降级 Homura 的持久候选）

`{ candidate_id, idempotency_key, anchor_id?, path, claim_type, scope, body_hash, content_oid, generation, provenance, origin, pending_reason, state, age_s, retry_count, next_retry_at, closure_relevant, supersedes?, batch_key, hard_ttl_at }`

- **幂等键不含 `path`**：`sha256(anchor_id|body_hash|extractor_version|claim_type|generation|scope_id)`；无 `anchor_id` 时退化为 `sha256(content_oid|extractor_version|claim_type|scope_id)`（修正 VERIFY B6-1）。rename 不得产生二次正式化。
- `closure_relevant`：发现器只能写 `null`；**由闭合 preflight 写入**（规则：候选 `(anchor_id, generation)` ∈ 本次闭合 `required_anchor_ids`）。preflight 未跑 ⇒ 视为 false，但闭合时不得引用 pending（修正 VERIFY B6-2）。
- 队列满（硬 4096 / 32MB）⇒ **显式 `queue_full` + ESCALATED**，并落溢出区 `pending_overflow.jsonl`（append-only，带候选最小字段）；不得静默丢（修正 VERIFY B6-3；HD-2 与 HB-6 张力以此解）。

#### 13.2.5 `ShardManifest` / `Readiness`（reader `not_ready` 契约）

- `ShardManifest { shard_id, generation, rows, max_anchor, status ∈ {pending,building,partial,complete,failed}, root_hash, input_watermark }`。
- 读侧返回**五种值**：`ok(rows)` / `not_ready(reason)` / `timeout` / `failed(error_code)` / `corrupt(evidence)`。
- 注入面映射（冻结）：`not_ready` ⇒「第 N 片尚未就绪（reason），未参与本次判断」；`ok(rows=0)` ⇒「该片已就绪，确认无声明头」；`timeout` ⇒「当前不可判定（超时）」+ `UNDECIDABLE`。**三者不得同形**。

#### 13.2.6 契约验证纪律

- 生产者-消费者**双喂等价**：同一 fixture 同时喂 CUI 与 HTM1，映射结果逐字段一致。
- 合法/非法载荷**双通过/双拒绝**；非法 `op`、`rename` 缺 `from`、`delete` 缺 `before_hash` 必须拒绝。
- 版本化：MAJOR（删字段/类型变更/必填反转）需下游适配；MINOR（新增可选字段）通知不阻断；PATCH 仅记录。权威定义落 `public/schema/`（§4.12），`modules/**` 内 TS/Python 类型仅作投影并由契约测试钉死。

### 13.3 生命周期状态机（8 态，定形；`[设计建议]`）

#### 13.3.1 状态定义（承 `lifecycle-plan.md` §2.1，冻结）

| 状态 | 定义 | 允许影响闭合 | 注入行为 |
|---|---|---|---|
| `INITIALIZING` | 首次建索引，磁盘无可用代际 | 否 | `annotate_only`（横幅 + 零 claim） |
| `FRESH` | 持久源 + 全片 complete + 对账覆盖 + 根哈希一致 | **是** | `allow` |
| `STALE(rebaseline_required)` | 落后超阈 / 溢出 / 离线窗口未覆盖 | 否 | `annotate` +「可能过期」，禁作闭合证据 |
| `DEGRADED` | 能用但结构性不完整（watcher-only / 盲区 / 只读副写） | 否 | `annotate` + 盲区清单 |
| `UNKNOWN` | 无变更源 / 未 armed / 不可打开 | 否 | `annotate_only`（横幅 + 零 claim） |
| `REBUILDING` | 有旧代际，新代际重建中 | **否**（complete 片**仅可展示/检索**，不作闭合证据） | `annotate` + 只注入 complete 片 |
| `QUARANTINED` | 自检不通过，已隔离 | **否（禁止）** | `deny`：不注入 claim |
| `DRAINING` | 安全关闭/交接，停收新 Δ | 否 | `annotate`：只读最后完整视图 |

#### 13.3.2 40 条合法迁移（摘要，白名单）

| from | 合法目标 | 条数 |
|---|---|---:|
| `INITIALIZING` | FRESH / DEGRADED / STALE / UNKNOWN / QUARANTINED / DRAINING | 6 |
| `FRESH` | STALE / DEGRADED / UNKNOWN / REBUILDING / QUARANTINED / DRAINING | 6 |
| `STALE` | REBUILDING / UNKNOWN / QUARANTINED / DRAINING（**不得 → FRESH / DEGRADED**） | 4 |
| `DEGRADED` | FRESH（仅源升级 + 全覆盖对账）/ STALE / REBUILDING / UNKNOWN / QUARANTINED / DRAINING | 6 |
| `UNKNOWN` | INITIALIZING / REBUILDING / DEGRADED / QUARANTINED / DRAINING | 5 |
| `REBUILDING` | FRESH / DEGRADED / STALE / QUARANTINED / UNKNOWN / DRAINING | 6 |
| `QUARANTINED` | REBUILDING（授权修复）/ INITIALIZING（人类授权硬重置）/ DRAINING（**不得 → FRESH / DEGRADED**） | 3 |
| `DRAINING` | INITIALIZING / REBUILDING / DEGRADED / UNKNOWN（重开重分类；**不得 → FRESH**） | 4 |
| **合计** | 8 态 × 7 目标 = 56 有序对；40 合法 + 16 非法 | **40** |

#### 13.3.3 16 条非法迁移（逐条，补齐 VERIFY A2）

| # | from → to | 理由/守卫 |
|---:|---|---|
| 1 | `INITIALIZING → REBUILDING` | 无旧代际可重建；只能冷启动完成或隔离 |
| 2 | `FRESH → INITIALIZING` | 有索引却回冷启动 = 掩盖损坏 |
| 3 | `STALE → INITIALIZING` | 绕过 rebaseline 且掩盖已有索引 |
| 4 | `STALE → FRESH` | 落后必须先经 REBUILDING/rebaseline 取证，不得直接洗白 |
| 5 | `STALE → DEGRADED` | 用降级掩盖「必须重建」；先 REBUILDING 再分类 |
| 6 | `DEGRADED → INITIALIZING` | 有索引却回冷启动 = 掩盖损坏 |
| 7 | `UNKNOWN → FRESH` | 未确认源与完整性前不得声称新鲜 |
| 8 | `UNKNOWN → STALE` | 未建立可比水位，无法定义「落后」 |
| 9 | `REBUILDING → INITIALIZING` | 重建中回冷启动会丢旧代回退点 |
| 10 | `QUARANTINED → FRESH` | 隔离态不得被「重开一次」洗白 |
| 11 | `QUARANTINED → STALE` | 隔离态必须先授权修复（REBUILDING） |
| 12 | `QUARANTINED → DEGRADED` | 同上；不得以盲区替代隔离 |
| 13 | `QUARANTINED → UNKNOWN` | 同上；隔离语义不可降级为「不知道」 |
| 14 | `DRAINING → FRESH` | 关闭中不得声明新鲜 |
| 15 | `DRAINING → STALE` | 关闭中不做落后判定；重开后重分类 |
| 16 | `DRAINING → QUARANTINED` | 隔离须重开后由完整性检测触发，不得在 drain 中跳变 |

#### 13.3.4 迁移执行器（补齐 VERIFY A3/A5；`[设计建议]`）

**核心**：`classify(snapshot)` 只算**候选目标态**，不得直接赋值；所有写入必须经 `transition(current, target, evidence)` 查 40 条白名单。

```text
candidate = classify(snapshot)                 # 无状态；只读字段，不读 current
if (current, candidate) in LEGAL_TABLE:        # 40 条白名单
    write_state(candidate, reason, since, evidence_ref)
elif (current, candidate) in ILLEGAL_TABLE:    # 16 条显式非法
    keep(current); audit(transition_blocked, candidate, evidence_ref)
else:                                          # 表外一律拒绝
    keep(current); audit(transition_blocked, candidate, evidence_ref)
```

**冲突处置（按序）**：

1. **保持 current + `state_reason=transition_blocked` + `evidence_ref`**（默认；不得静默）；
2. 若目标是「必须重建才能到达」（`STALE→FRESH`、`DRAINING→FRESH`），**强制插入 `REBUILDING` 中间态**，由重建完成后再分类；
3. **`DEGRADED→FRESH` 只在「源升级 + 全覆盖对账」证据齐备时合法**；证据不足 ⇒ `transition_blocked`（不得以盲区消失冒充源升级），或显式经 `REBUILDING` 重建后转 FRESH；
4. 若 `current` 为 `QUARANTINED` 且无 `authorized_by`，**拒绝任何迁出**（I-10）。

**必须插入 REBUILDING 的典型路径**：`STALE --rebaseline--> REBUILDING --> FRESH`；`DRAINING --> INITIALIZING/REBUILDING --> ...`；`DEGRADED --（源升级+全覆盖对账，或重建）--> FRESH`。

#### 13.3.5 机判顺序（修正 `torn_tail` vs `corrupt`；补齐 VERIFY D2）

```
写损坏分类：
  corrupt      = 中段断链 / 哈希不符 / 帧体损坏（含中段位翻转）
  torn_tail    = 仅尾部不完整帧；有效前缀完整且链可验证
机判顺序（顺序即语义）：
  1. corrupt            → QUARANTINED
  2. torn_tail          → 持锁时截断到 valid_offset → DEGRADED → 复核（通过可回原态）
  3. drain 进行中        → DRAINING
  4. rebaseline 进行中   → REBUILDING
  5. 无变更源            → UNKNOWN
  6. 无索引              → INITIALIZING / UNKNOWN
  7. 片不全              → INITIALIZING / STALE
  8. 落后/溢出/对账未覆盖 → STALE
  9. 结构性盲区/只读      → DEGRADED
 10. 否则                → FRESH
```

**不得**把 `torn_tail` 当 `corrupt` 整代隔离（会把一次崩溃尾部撕裂误判为整代损坏）；**不得**把中段损坏当 `torn_tail` 截断（会丢后续有效帧）。

#### 13.3.6 不变量与落地依赖（I-1..I-10）

| ID | 不变量 | 机判点/落地依赖 |
|---|---|---|
| I-1 | `INITIALIZING` 不得当 `FRESH` | 依赖 per-shard manifest（PRE-F4 / LIFE-03） |
| I-2 | watcher-only 永不 `FRESH` | `source_kind ∈ {rdcw_only, git_only}` ∧ FRESH ⇒ 失败 |
| I-3 | `QUARANTINED` 不进闭合 | 闭合 preflight 读到即拒绝 |
| I-4 | **只有 `FRESH` 可影响闭合** | 注入构建器给每条 claim 盖 `source_state`；preflight 逐条校验。**本定形统一裁决**：`REBUILDING` 的 complete 片**仅可展示/检索，不得作闭合证据**（修正 VERIFY A6） |
| I-5 | 无静默降级 | `state_reason/state_since/evidence_ref` 缺一即拒绝 |
| I-6 | 代际单调、根哈希跨代不复用 | generation 回退/跨代复用 ⇒ QUARANTINED |
| I-7 | 超时/未就绪 ≠ 空 | 注入段落 `not_ready_count/timeout_count/complete_shard_count`；`claims==0 ∧ (not_ready>0 ∨ timeout>0)` ⇒ 禁止「无锚点」 |
| I-8 | 同 generation 根哈希唯一 | 两个不同 root ⇒ QUARANTINED |
| I-9 | 迁移只沿白名单 | `transition()` 表外拒绝 + 审计 |
| I-10 | 隔离不自动解除 | 无 `authorized_by` 迁出 ⇒ 拒绝 |

#### 13.3.7 冷启动边界（不阻塞 agent）

| 路径 | 允许降级 | 降级返回 | 硬边界 |
|---|---|---|---|
| 会话创建 / 首 token | 必须 | 不读索引；`prepare_prompt` 立即 `annotate_only` | 会话创建路径零索引 IO；注入构建硬超时 ≤50ms |
| anchor 查询/信号卡/诊断 | 是 | 只读 complete 片 + 状态 | 禁止同步等后台 worker |
| 健康检查/状态查询 | 是 | 最近快照 | 不得触发全量 verify |
| 闭合声明 / GN-004 preflight | **否** | 有界等待（建议 ≤2s）；拿不到 FRESH 证据 ⇒ 显式拒绝 | 超时 = 不可判定，不得当通过 |
| 显式 rebaseline / 迁移校验 | 否 | 有界等待 + 进度 | 必须给 deadline |

发布纪律：`shard_N.db.tmp → fsync → rename → manifest_N.json.tmp → fsync → rename`；集合级 `manifest_set.json.tmp → fsync → rename → 32B ROOT`。`complete` 必须先有可打开 final DB；`.tmp` 存在而 final 不存在 ⇒ `partial`；`complete_count == count(complete)`；旧代不删（≥1 代只读回退点）。

### 13.4 灾难矩阵 D1–D8（检测 / 隔离 / 来源 / 目标态 / 验收 / 回退；`[设计建议]`）

> 补齐 VERIFY B1「整合层缺验收/回退列」。来源按对象分轴（当前文档真值：`fs` 升第 1；历史/回滚：journal/checkpoint 优先）。

| # | 场景 | 检测首查 | 第一隔离 | 恢复来源 | 目标状态 | 自动? | 验收判据 | 回退 |
|---|---|---|---|---|---|---|---|---|
| D1 | root hash 不一致 | ROOT 摘要 vs checkpoint digest；checkpoint.root vs tree.verify | 代际 QUARANTINED 只读 | checkpoint→CAS 节点→journal→fs 抽样→备份 | QUARANTINED→REBUILDING→FRESH | 摘要层部分自动；树根重算不等 = 人工 | **PRE-F1**：ROOT 1B 篡改 ⇒ 显式错误/非 ready；根正常重开 PASS | 只读 + BLOCKED(需人类/需备份) |
| D2 | journal 截断/损坏/torn | `scan_frames` / `Journal.recover` | 先分类 `ok/torn_tail/corrupt` | 有效前缀→checkpoint→CAS→fs→备份 | `torn_tail`→DEGRADED→复核→原态；`corrupt`→QUARANTINED | 尾部自动；中段断链人工 | 截断 → `CUI-E-306` + valid_offset；位翻转 → corrupt 隔离 | 保留原代只读；禁止自动硬重置 |
| D3 | CAS 缺失（blob/节点） | `tree.verify().missing`、`CUI-E-202` | 受影响片/代际只读 | journal reverse/before_oid→CAS 副本→fs 重哈希→备份 | QUARANTINED→REBUILDING→FRESH；不可恢复 = BLOCKED | 内容可从 fs 找回 = 自动；否则人工 | **PRE-F2**：删 blob ⇒ `verify.ok=False` + `missing_content`；写回复原 | BLOCKED(需备份) |
| D4 | checkpoint 不可解/缺 manifest | `CUI-E-304`、registry 解析 | 选上一有效 checkpoint 只读 | 上一 checkpoint→journal→CAS→fs→备份 | STALE/UNKNOWN→REBUILDING→FRESH | 有上一有效 = 自动；全坏 = 人工 | **PRE-F3**：ghost root ⇒ 非 ready/错误；registry 删除 ⇒ 回退 journal head 或 UNKNOWN，**禁止 seq=0** | 旧代只读 + STALE |
| D5 | 索引库损坏 | sqlite `integrity_check`（**产品当前未实现**）、manifest 计数对账 | 索引整体隔离，不原地修 | complete 片→journal/水位→fs 重扫→备份 | 索引 QUARANTINED；全局 DEGRADED/STALE→REBUILDING | 索引级自动重建（新代）；库文件不可修 | `integrity_check != ok` ⇒ 隔离；重建后 root 一致 | 索引只读；新代重建 |
| D6 | 部分分片丢失/半写 | 片 manifest partial/failed、final DB 缺失、`.tmp` 存在 | 仅该片 `not_ready` | 已完成片→片内 rows 续建→fs 重扫该片→备份 | INITIALIZING/REBUILDING（ratio<1） | 自动（断点续跑） | **PRE-F4**：半片读侧 `not_ready=True`；complete ⇒ False | 丢弃未发布代际；complete 片保留 |
| D7 | watcher overflow（count==0） | 原型 `gap/wp4_source/rdcw_watcher.py:199-207`、overflow_count、对账 missing | 全局 STALE(rebaseline_required) | rebaseline（fs 全扫）→水位对账→备份 | STALE→REBUILDING→FRESH | 自动 rebaseline | overflow 显式（不得当正常读取）；rebaseline 后 lag=0 | 保留旧索引只读 + DEGRADED |
| D8 | 崩溃恢复 | `op.started` 无 `op.finished`、journal 重放 | 先恢复 op 台账 + torn tail；不删旧代 | journal→checkpoint→CAS→fs 对账→备份 | 回原态；未提交脏数据 ⇒ STALE | 自动（恢复后必须对账） | 未提交 kill ⇒ 回滚；已提交 kill ⇒ 可读；`integrity_check=ok` | 回最近已提交检查点 |

**重建来源优先级（分轴，冻结）**：变更历史 `journal→checkpoint→CAS→fs→备份`；当前文档真值 `fs` 第 1（索引/片重扫/内容找回）；anchor 声明**只允许 Homura 正式化**（发现层只能给 pending）。

### 13.5 验收判据（C-AD，设计层 → 可执行层）

| ID | 判据 | 归属 WP | 证据形式 | 允许判定 |
|---|---|---|---|---|
| C-AD-1 | 任意路径（非注册前缀、非 `.md`、`.eureka/` 类）声明锚点可被发现；5 份 F701 回归为最小反例集 | WP-03/WP-04 | recall 表 + 5 份文档前后对照 | PASS/FAIL |
| C-AD-2 | 稳态全局检测 O(1)（根哈希/水位）；范围诊断 O(log A+k)；1e5 无 O(N) 热路径 | WP-03 | 计数 + `EXPLAIN ... SEARCH USING INDEX` + fullscan/indexed 比 >5 两跑 | PASS/FAIL |
| C-AD-3 | 改一个文件只处理 Δ（可观测计数） | WP-03 | processed==Δ 计数 | PASS/FAIL |
| C-AD-4 | 回绕/降级/失联显式落四值，不静默 FRESH | WP-05 | 状态矩阵 + 溢出/停机 case | PASS/FAIL |
| C-AD-5 | 发现只产候选；无 Homura 正式化不得影响闭合 | WP-04/WP-08 | pending→闭合 preflight 拒绝 | PASS/FAIL |
| C-AD-6 | MMR 追加 O(log A)（替换 O(n²)）；1e3 不再 6s 级 | WP-03 | MMR 5000 叶 ms 级 + 旧 Merkle 对照 | PASS/FAIL |
| C-AD-7 | 索引可删重建；重建 O(N) 且可断点续读 | WP-06 | resume final/unique=N、dup=0 | PASS/FAIL |
| C-AD-8 | Homura 停摆时 A2/A3 仍发现（覆盖率降级但不为零），状态标 DEGRADED | WP-05/WP-08 | 停摆注入 + 候选>0 | PASS/FAIL |
| **C-AD-9** | 8 态 + 40 合法 / 16 非法迁移：表外拒绝且不写状态 | WP-01/WP-05 | 迁移执行器单测 + 表驱动 56 对 | PASS/FAIL |
| **C-AD-10** | `not_ready` 五值契约：半片 ≠ 完整；超时 ≠ 空 | WP-03/WP-06 | 半片/超时/complete 三对照（红先证） | PASS/FAIL |
| **C-AD-11** | watcher-only 永不 FRESH；停机窗口 STALE/DEGRADED | WP-05 | 四值矩阵 + 停机 50 变更 case | PASS/FAIL |
| **C-AD-12** | D1–D8 每类「检测→隔离/重建→四值」闭环；PRE-F1..F4 销号 | WP-05/WP-08 | 8 案证据 + 恢复 + 器械自检 | PASS/FAIL/BLOCKED |
| **C-AD-13** | 非 Homura 的 `.anchors` 写 = 0；三条直写路径退役 | WP-04/WP-08 | 审计断言 + 代码扫描 | PASS/FAIL |
| **C-AD-14** | 对账让路四项同时成立（preempt p95≤50ms、注入 ratio≤2.0、slice≤20s、RSS<1GB） | WP-08 | 探针四指标 | PASS/FAIL/UNDECIDABLE |
| **C-AD-15** | 多写者零静默丢写：`accepted==applied+explicitly_rejected`（幂等重复单列） | WP-07 | 两写者 20/20 + naive RMW 反例 | PASS/FAIL |
| **C-AD-16** | 可观测 8 态全覆盖（含 INITIALIZING/DRAINING）+ healthz O(1) | WP-08 | 状态×指标×文案×注入表 + healthz 耗时 | PASS/FAIL |
| **C-AD-17** | 1e6 硬目标 / 1e7 best-effort / 1e8 本机不可达：标注诚实 | WP-03/WP-06 | 实测/外推分列；1e8 不得写「实测」 | PASS/FAIL |
| **C-AD-18** | **ROOT↔journal digest 不一致 ⇒ 非 ready / 显式 `stale`**；未实现前不得宣称「registry 缺失 + ROOT 篡改」组合 fail-closed | **WP-08** | 注入 case（G-7）+ `root_pointer.stale` 观测 + 消融 | PASS/FAIL/BLOCKED |
| **C-AD-19** | 顺序两实例+锁关闭反事实（W-VERIFY-1）：开锁+reload（A close 后 B open）持久 MMR 叶数==并集（空库 40 / seed 41）、root/行真值一致；lock off+reload off（A/B 均先 open）seed=21（RED）；仅 reload 开=41（CONTROL，GREEN 承重）；开锁第二写者 busy；不承诺真实并发多写者；R4 跨片 2PC 残差 | WP-07/08 | RED/GREEN+CONTROL+busy+独立核验 | PASS/FAIL |

> 判定字段与 `BLOCKED/UNDECIDABLE` 纪律：未跑 = 不得 PASS；前置不满足 = `BLOCKED(reason)`；观测面缺失 = `UNDECIDABLE(reason)`。**本四锚本身不产生任何 PASS**。

### 13.6 PRE 批前置（6 案实现侧闭合 + 独立核验；GN-004 第三轮通过）

> 状态口径：**「修复已落 + F40 PASS」≠「已闭合」**；G-2/G-3/G-6 另有「独立核验闭合」，但仍**不等于整体闭合**。GN-004 **第三轮通过（PASS；HARD=0 / SOFT_BLOCK=0）**，仅表示治理审查通过，**不等于人类 [V] 或落地启动**。

**证据根（最终轮）**：`test_reports/f37/drift/anchor-discovery/prebatch/evidence/runs/20261113_prebatchFIX_g6_131948/`
**F40 汇总**：`run_id=20261113T051949Z_28508`，counts `{PASS:6}`，exit 0，`wall_actual_total=16.988s`，`orphans=[]`，九件套齐全，无窗。
**历史轮（前序/等价）**：5 案 `run_id=20261113T050825Z_21216`（`runs/20261113_prebatchFIX_g2_130825/`）；4 案 `run_id=20261113T044425Z_41076`（`runs/20261113_prebatchFIX_final_124425/`）；4 案等价 `20261113T044116Z_43408`（`runs/20261113_prebatchFIX_124116/`）。**最终证据以 `..._g6_131948/` 为准。**
**独立核验（最终）**：6 案 `run_id=20261113T052327Z_1496`，`{PASS:6}`，`10.654s`，`orphans=[]`，证据 `prebatch/verify/runs/verify_independent_g6/**`；G-6 专项 `run_id=20261113T052426Z_28640`（A/B + 消融），证据 `prebatch/verify/runs/verify_g6_special/**`；报告 `prebatch/verify/VERIFY_REPORT.md` §0–§12。
**GN-004**：`task_id=ses_e2c9a4449ffegg1YHmr1rftYJ8`，**第三轮通过（PASS；HARD=0 / SOFT_BLOCK=0）**；第一/二轮观察项（11 + F-12..F-15）处置见 `note.md §6.2`。**治理通过 ≠ 人类 [V] ≠ 落地启动**。
**f38 定向回归（最终）**：FIX `run_id=20261113T052012Z_34552`（25.54s）；**独立核验 `run_id=20261113T052443Z_29396`**（`103 passed, 37 subtests passed in 27.73s`，exit 0，`orphans=[]`）。证据分别见 `runs/20261113_f38regression_g6_132012/**`、`prebatch/verify/runs/verify_f38_g6/**`。
**探针**：`prebatch/evidence/probe_{root_mismatch,cas_missing,checkpoint_bad,reader_not_ready,checkpoint_double_loss,checkpoint_g6}_v2.py` + `RESULTS.md`。

| ID | 注入 | 必须观测到（原判据保留） | 证据路径（真实） | 当前状态 |
|---|---|---|---|---|
| PRE-F1 | ROOT 32B 翻转 1B 后重开 | 显式错误（`CUI-E-213/201/304/506`）或 `state != ready`；不得 `ready/verify ok` | `..._g6_131948/root_mismatch/**` + `probe_results/root_mismatch/root_mismatch.json` | **修复已落 + F40 PASS**（`CUI-E-213`；写回后 ready + verify ok）；**独立核验 PASS**（G-1 残留：旧代回退仍 ready，`root_pointer.rollback` 可观测）；**GN-004 第三轮 PASS** |
| PRE-F2 | 删除 entry 的 `object_oid` blob | `runtime.verify()` 显式 `ok=False`（内容可达性）；写回复原 | `.../cas_missing/**` + `probe_results/cas_missing/cas_missing.json` | **修复已落 + F40 PASS**（`ok=false, missing_content=["a0.md"]`；写回后 ok）；**独立核验 PASS**（成本口径已更正为 O(对象字节)；G-5 低风险残留）；**GN-004 第三轮 PASS** |
| PRE-F3 | registry root 改 ghost；registry 删除 | ghost ⇒ 非 ready/错误；registry 删除 ⇒ 回退 journal head（root/seq 一致）或 UNKNOWN；禁止 seq=0 | `.../checkpoint_bad/**` + `probe_results/checkpoint_bad/checkpoint_bad.json` | **修复已落 + F40 PASS**（ghost → `CUI-E-304`；journal head seq=2/root 一致，新 checkpoint seq=3）；**G-2 已由独立核验闭合**；**GN-004 第三轮 PASS** |
| PRE-F4 | partial checkpoint（实现以 `coverage=partial` 表达半片；`ShardManifest` 归 WP-06） | 读侧 `not_ready=True`（partial/undecidable）vs `False`（complete）；**`read_entries()` 受 guard**：partial → `CUI-E-900`、无 checkpoint → `CUI-E-901`、complete 放行；`tree.entries` 保持 f38 兼容 | `.../reader_not_ready/**` + `probe_results/reader_not_ready/reader_not_ready.json` | **修复已落 + F40 PASS**（complete→false；partial→true + `manifest_status=partial` + `read_guard` `CUI-E-900`；`read_entries()` 同 guard）；**G-3 受 guard 入口已独立闭合**（余量：`tree.entries` 可绕过，f38 兼容）；**G-4 留待 WP-06**；**GN-004 第三轮 PASS** |
| PRE-F5 | f38 定向回归（不改断言、不破既有正常路径） | `103 passed, 37 subtests passed`；测试文件 mtime 仍 2026-11-04；exit 0 / `orphans=[]` | `runs/20261113_f38regression_g6_132012/**`；独立 `prebatch/verify/runs/verify_f38_g6/**` | **F40 PASS + 独立核验 PASS**（25.54s / 27.73s）；**GN-004 第三轮 PASS** |
| PRE-G2 | registry+journal 双丢、ROOT 保留 | 不得 ready+seq=0；须显式非 ready + reason（`status().root_pointer.stale`）；写回 registry 复原 | `.../checkpoint_double_loss/**` + `probe_results/checkpoint_double_loss/checkpoint_double_loss.json` | **修复已落 + F40 PASS**（`state=degraded, seq=0, reasons=["checkpoint_registry_unresolved"]`，`root_pointer.stale` 可观测；写回后 ready seq=2/root 复原）；**独立核验闭合（含消融承重）**；**GN-004 第三轮 PASS** |
| PRE-G6 | registry 最新行缺 root/manifest | journal 完好 → journal 重建 head（ready seq/root 一致）；journal 也删且 ROOT 在 → degraded + reason；写回复原 | `.../checkpoint_registry_rootless/**` + `probe_results/checkpoint_registry_rootless/checkpoint_registry_rootless.json`；独立：`verify/runs/verify_g6_special/**` | **修复已落 + F40 PASS + 独立核验闭合（含消融）**（A：journal 重建 seq=2/root 一致；B：`degraded` + `checkpoint_registry_unresolved`；消融重现坏态；写回复原）；**GN-004 第三轮 PASS** |

**六案共同证据**：各案 `machinery_all_passed=true`、`green_all_passed=true`、RED 反事实自检成立（逐案 `probe_results/*.json`）；**RED 口径按独立核验 M-5 更正**：同 build 反事实自检，红→绿由修复前 lifecycle 证据 + 独立消融共同支撑，不得单独读作红绿对比。
**探针 superseded 登记**：旧 `probe_reader_not_ready.py` A 段「产品无读侧契约」断言在 PRE-F4 落地后失效（D-T5 契约漂移）→ **superseded，不作绿证**；本批证据仅认 `probe_reader_not_ready_v2.py`。

**已登记残留（后续批次，不得写成已闭合）**：

| ID | 残留 | 处置 |
|---|---|---|
| G-1 | ROOT 旧代回退（合法旧 digest / 截断+`.prev`）仍 `ready`，仅 `status().root_pointer.rollback` 可观测 | 后续契约批（需评估 f38 `FC27-E`） |
| G-4 | `complete` 由调用方声明，无 `ShardManifest`/分片校验 | WP-06 |
| G-5 | 非 typed 端口异常被当 CAS 可达 / root 可解析（生产 `FsCas` 全 typed） | 低风险，后续端口硬化批 |
| **G-7** | **registry 缺失 + ROOT 被篡改（32B）时，journal 重建 head 仍 `ready`**；journal 帧尚无 `checkpoint_digest`，ROOT↔journal 交叉校验未实现 | **LAND 现状（WP-08，2026-11-16）**：注入 case 达非 ready（`degraded` + `CUI-E-213`）+ 消融；**`root_pointer.stale=null` 残差**，显式 stale 字段未接线。〔旧表述引文〕「**归 WP-08**；**未注入验证**，WP-08 前不得宣称该双故障组合 fail-closed（非产品红、非已闭合）」 |
| U-1 | marker-only checkpoint 在 registry 丢失后的 head 精度 | UNDECIDABLE，未注入验证 |
| G-3 余量 | `tree.entries` 仍可绕过 guard（f38 兼容） | 后续落地批（强制接入 guard） |

> 〔旧态引文 ①〕2026-11-13 12:35 本表状态为「**待取证**（`prebatch/evidence/` 目录尚未出现；修复档 status=`修复中`）」。
> 〔旧态引文 ②〕2026-11-13 12:49 本表为 **4 案**（`run_id=20261113T044425Z_41076`）；后续补 G-2/G-6 并形成 6 案最终轮，保留引文以回溯。
> 本批硬边界：**SPEC 叶不跑 dev/live、不写 `prebatch/**`**；表内状态依据为 FIX 证据 + GL-PRE 捕获的 task 结果 + 独立核验报告，**最终验收归 GN-004 / 人类**。

### 13.7 16 项裁决推荐（`lifecycle-plan.md` §15；本四锚不代裁）

> 「采纳结论」列 = 本定形建议；**人类未批准前一律按设计建议执行，不视为冻结**。若人类否决，按「影响」列调整实现，禁止静默沿用。
>
> **F-7 之外新增节点（2026-11-15/16）**：**WP-09（Δ100 端到端 tree/checkpoint 优化）**不在 F-7 独立集推导的 6 波原始节点内；它由 WP-02 端到端 Δ100 红（322–532ms）催生，现并入 **W3 与 WP-03 并行**（写面不相交，不延长波次，见 `topology.md §1.1/§10.7`）。本表 16 项裁决不覆盖 WP-09；其验收见 `checklist.md §9.3`。

| # | 问题 | 推荐选项 | 采纳结论 | 对实现的影响（若否决） |
|---|---|---|---|---|
| Q1 | FRESH 是否要求持久变更源 | (a) `source_kind=persistent`；watcher-only 恒 DEGRADED | 建议采纳 (a) | 若 (b)/(c)：四值语义弱化，停机窗口可能被误判新鲜，I-2 需重写 |
| Q2 | 灾难恢复来源是否分轴 | (a) 分对象两轴（历史 journal 优先；当前真值 fs 第 1） | 建议采纳 (a) | 若固定单轴：回滚/当前真值二选一必错，D1–D8 来源列需重排 |
| Q3 | 自动恢复边界 | (a) 索引/片/尾部/overflow/崩溃自动；中段断链/根重算不等/CAS 缺失/checkpoint 全坏 → 人类/备份 | 建议采纳 (a) | 若全自动：有静默覆盖风险；若全人工：可用性崩塌 |
| Q4 | 降级 Homura 时 `task` 直拉是否允许只读咨询 | (a) 一律禁止；只读走 advisory 或读 `.anchors` 投影 | 建议采纳 (a) | 若 (b)：须新增 `Homura-readonly` 配置 + 审计，写权边界变复杂 |
| Q5 | 现状三条 `.anchors` 直写路径如何处置 | (a) 立即迁移为只入 pending；`direct` 退役；加审计断言 | 建议采纳 (a) | 若保留：C-AD-13 无法通过，HD-6 持续 FAIL |
| Q6 | provenance 扩展 vs `origin` 字段 | (a) 不扩枚举，新增独立 `origin` | 建议采纳 (a) | 若扩枚举：触发 validator L-01 + s0601 连锁 |
| Q7 | imported 锚点落点 | (a) 导入即 `quarantined(imported)`，本仓新代重声明才活跃 | 建议采纳 (a) | 若 (c)：绕过 scope/证据重绑，闭合可信度下降 |
| Q8 | rename 配对口径 | (a) `content_oid`+size 全同才配；跨卷一对 + 非原子标记；case-only 由对账发现 | 建议采纳 (a) | 若 (b)/(c)：误配风险；须补反向证据 |
| Q9 | 净化批上限 | (a) ≤500 文件 / ≤256MB / ≤5min | 建议采纳 (a) | 若放宽：与 AGENTS §4.16 冲突，需人类特定轮授权 |
| Q10 | 净化期间注入策略 | (a) scope/path 租约局部隔离；last-good；无则 DEGRADED 不注入 | 建议采纳 (a) | 若全局暂停：违背「不全局暂停」；若用半成品：零半成品验收失败 |
| Q11 | 对账默认预算档 | (a) 20k files / 64MiB / 15–20s 每片、300s 每轮；1000 files/s、4MiB/s | 建议采纳 (a) | 若加档：须重算注入 p95 ratio 与 RSS 判据 |
| Q12 | 预算耗尽语义 | (a) DEGRADED + coverage=partial + undecided_ranges + 游标续跑 | 建议采纳 (a) | 若 (b)：STALE 停注入过于激进；若 (c)：阻塞注入违规 |
| Q13 | 多写者策略 | (a) 单写者 + `BEGIN IMMEDIATE`/busy_timeout + 显式 busy | 建议采纳 (a) | 若跨进程写队列：新增服务与故障面 |
| Q14 | >4KB header 策略 | (a) 读取层阈值 + 运行层降级先落；写入层契约禁止待裁 | 建议采纳 (a) | 若 (b)：O(bytes) 热路径风险；若 (c)：可能排除真实文档 |
| Q15 | `X1-anchor-purification` 命名漂移 | (a) 统一 `anchor-purification` | 建议采纳 (a) | 若不修：净化交接断链（skill 加载失败） |
| Q16 | 时钟漂移阈值 | (a) time 型 `valid_until` 带 `max_skew=5min`；超阈不可判定；对账只比 seq/root | 建议采纳 (a) | 若信任墙钟：C11 场景无法机判 |

**`decision.md` §E 映射（OQ-J..R）**：

| OQ | 推荐 | 落点 |
|---|---|---|
| OQ-J 持久化路线 | J1 修 CUI sqlite（WAL+NORMAL+批 500+缓存 seq/offset+reverse 256KB） | WP-02 |
| OQ-K 规模目标 | K1 1e6 硬目标、1e7 best-effort、1e8 本机不可达 | §1.2 / C-AD-17 |
| OQ-L 变更源 | L1 RDCW 主 + 周期对账 + 四值（watcher-only 恒 DEGRADED） | WP-05 / Q1 |
| OQ-M D2/change schema | M1 单一 `ChangeRecord` + 事件带 anchor_id/content_oid | §13.2 / WP-01/WP-04 |
| OQ-N 注入段归属 | N1 发现层统一 formatter（版本头/path 排序/anchor_id 去重） | WP-03 / §13.2.3 |
| OQ-O 多写者 | O1 单写者 + 显式 busy/lock | WP-07 / Q13 |
| OQ-P 冷启动 | P1 分片 + manifest + 后台 + resume + reader `not_ready` | WP-06 / §13.3.7 |
| OQ-Q 1e8 边界 | Q1 声明本机真实文件全量基线不可达 | §1.2 / C-AD-17 |
| OQ-R >4KB header | R1 同句柄探针 + 大小阈值 + 显式盲区/DEGRADED | WP-04 / Q14 |

### 13.8 非目标与不承诺（防误读）

1. **不承诺 1e8 实测**（索引 ≈20.5GB、构建 ≈23.5min 下界、真实文件 Ω(N)；只允许外推/外部语料/分布式）。
2. **不承诺 rename 现状可用**：`tree.apply` 仅接受 `add/change/unlink/symlink`（`cui/root/tree.py:788-824`），`diff` 仅产 `rename_hint`（`tree.py:1027-1067`，VERIFY_LIFE C3 复核区间）；落地须新增 `rename` delta kind **或** 桥拆两阶段，否则显式 `DEGRADED(unpaired_rename)`。
3. **不承诺 USN 非提权可用**（当前 `BLOCKED(WinError 5)`）；RDCW 为主源。
4. **不承诺 Homura 可被直拉**；发现层不得写 `.anchors/**`。
5. **不承诺本四锚已闭合**：本文件是执行前锚点；闭合归 GN-004 + 人类。
6. **落地已执行但不可全包闭合**：四门已开、WP-01..09 已执行（LAND 审查完成（[V] 已接受））；**2026-11-16 LAND-GN004 R2 CAUTION-PASS；人类 [V] 已接受（带残差）；LAND-G2 done；不可宣称全包闭合**。〔旧表述引文〕「不启动落地：PRE 门 + 契约门 + 治理门 + 人类门未全开前，WP-02..08 一律「未开始」。」

#### 13.8.1 假设清单（GN-004 F-6；已验证 ≠ 推断）

| 假设 | 状态 | 证据 | 重开条件 | 影响节点 |
|---|---|---|---|---|
| 状态机 8 态 / 40 合法 / 16 非法可枚举且无遗漏 | **已验证（设计层）** | `lifecycle-plan.md §2` + `VERIFY_LIFE.md` A1（56 有序对复算） | 人类否决 Q1–Q16 或新增状态 | WP-01/05 |
| ROOT digest 校验可拦截 32B 1B 篡改 | **已验证** | PRE-F1 F40 + `verify/runs/verify_independent_g6/root_mismatch/**` + 消融 | f38 `FC27-E` 语义变更 / 契约收紧 | WP-08（含 G-1） |
| CAS 可达性可纳入 `verify()`（带 `object_oid` 条目） | **已验证** | PRE-F2 F40 + 独立复跑；`_FakeTree` 按设计跳过 | 取消 `object_oid` 或加字节级哈希 | WP-02/08 |
| journal `checkpoint_root/seq/manifest` 可回退重建 head | **已验证** | PRE-F3/G-2/G-6 F40 + 独立复跑 + 消融 | journal 帧格式/字段变更 | WP-02/08 |
| `not_ready` 为元数据级（`coverage=partial`），非 per-shard manifest | **已验证（元数据级）**；分片语义 **推断/待 WP-06** | PRE-F4/G-3；G-4 登记 | WP-06 落 `ShardManifest` | WP-06 |
| f38 契约不变（测试未改、103/37 四轮可复现） | **已验证** | 4 轮 f38 run + 测试 mtime 2026-11-04 | WP-01 契约变更 | WP-01 |
| 1e8 真实文件全量基线本机不可达 | **推断/外推（非实测）** | `gap-plan.md §2`、`GAP_REPORT.md §5` | 外部语料/分布式基座 | WP-03/06 |
| registry 缺失 + ROOT 篡改组合可 fail-closed | **LAND：非 ready 已达成（G-7 注入；`root_pointer.stale=null` 残差）**；〔旧态引文〕2026-11-13「未验证（G-7）：无注入证据；journal 帧无 `checkpoint_digest`」 | WP-08 `storage.py root_binding/read_root` + 注入/消融；`GL_C/WP08/ledger.json` items.G-7 | 显式 `stale` 字段落地 | WP-08 |

> 「推断/外推」不得写成「已验证」。**G-7 现状（2026-11-16）**：WP-08 注入已达非 ready（`degraded` + `CUI-E-213`），但 `status().root_pointer.stale` 仍为 `null`；〔旧表述引文〕「G-7 未验证前不得宣称该组合 fail-closed」。

### 13.9 增量风险与回退（承 §8，补状态机/契约面）

| 风险 | 缓解 | 回退 |
|---|---|---|
| 状态机被误用为「坏了也能绿」 | 白名单 + `transition()` + I-1..I-10 + 闭合 preflight 硬拒 | feature flag 回旧四值 |
| 半片冒充完整 | manifest 5 值 + `not_ready` + 红先证 | 同步首跑（不推荐） |
| 陈旧 checkpoint 覆盖当前真相 | 分轴来源 + 三方根比对 + fs 优先（当前真值） | 只读 + QUARANTINED |
| 降级路径直写 `.anchors` | P-1 迁移 + 审计断言（非 Homura 写=0） | 停用降级写，仅 pending |
| 契约变更漂移 | s0601 MINOR + 双喂等价 + 非法双拒绝 + 版本 pin | 版本 pin 旧契约 |
| 1e6/1e7 资源爆炸 | 分片 + 后台 + 资源门（RSS<1GB / avail≥6144MB） | 封顶 1e6/1e7 |
