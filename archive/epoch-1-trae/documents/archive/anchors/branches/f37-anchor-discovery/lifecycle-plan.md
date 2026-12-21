# f37-anchor-discovery · 生命周期与鲁棒性完整方案（GL-LIFE 整合）

- 日期：2026-11-13
- 角色：GL-LIFE（生命周期与鲁棒性架构组中层 lead）
- 性质：**只做设计**；不写产品代码、不裁决开放问题、不宣称闭合；不启动 Homura's Gun 落地
- 上游：`.trae/specs/f37-anchor-discovery/{spec.md,decision.md,gap-plan.md,experiments.md}`；`test_reports/f37/drift/anchor-discovery/gap/GAP_REPORT.md`
- 叶草案：`test_reports/f37/drift/anchor-discovery/lifecycle/drafts/L1..L5_*.md`（本方案为整合层；细节以草案为证据）
- 故障注入：`test_reports/f37/drift/anchor-discovery/lifecycle/evidence/**`
- 独立核验：`test_reports/f37/drift/anchor-discovery/lifecycle/verify/**`
- 人类报告：`test_reports/f37/drift/anchor-discovery/report_lifecycle/index.html`

> 读法：本文件给**架构级统一口径 + 可执行判据**；逐场景的完整论证、代码行号与红先证明细在 L1–L5 草案与证据卷。`[设计建议]` 表示尚未成为契约；`现状事实` 均附 file:line。
>
> **本批性质**：本文件是「设计输入」，不是执行批的冻结四锚。进入执行前仍需补 `topology.md / tasks.md / checklist.md`（f37 任务级四锚）并过 GN-004；在此之前不得宣称闭合。

### 任务 10 类场景覆盖映射

| # | 任务场景 | 本方案落点 |
|---|---|---|
| 1 | 初始化/冷启动 | §3（六场景 + not_ready + 非阻塞边界） |
| 2 | 增量扳机点 | §4（七扳机 + 优先级/去重矩阵） |
| 3 | 灾难/索引损坏 | §5（8 类灾难 + 分轴来源 + 决策树 + L5 缺口） |
| 4 | 降级 Homura | §6（正常路径 + 四态 + pending + 禁止项） |
| 5 | 人工/迁移锚点 | §7（A1–A8 + provenance + id 裁决 + rename） |
| 6 | 锚点净化协调 | §8（动作×跟随 + skill 交接 + 净化期行为 + 防灾难） |
| 7 | 对账/防爆/不干扰 | §9（预算/限速/让路/游标/七条 anti-explosion/四值降级） |
| 8 | 集群/多写者/跨进程 | §10（能力矩阵 + 争用树 + 七场景 + 分片路由） |
| 9 | 可观测状态机 | §2 + §11（8 态 + 扩展 + 状态×指标×文案×注入） |
| 10 | 生命周期边界 | §12（11 条 + >4KB/符号链接/时钟专答） |

---

## 0. 一页总览（结论先行）

1. **生命周期不是四值，而是「四值 + 三个执行态」**：`FRESH / STALE / DEGRADED / UNKNOWN` 描述「已有索引的新鲜度」；`INITIALIZING / REBUILDING / QUARANTINED` 描述「索引还不存在 / 正在重做 / 已确定损坏」；`DRAINING` 描述「安全关闭」。共 **8 态 + 40 条合法迁移**，表外迁移一律拒绝。
2. **热路径只做 O(1) 判定，O(N) 只允许在基线/重建/对账窗口**；七个增量扳机统一产出单一 `ChangeRecord` 流，`pre-injection` 是最后一道闸。
3. **灾难恢复按「对象分轴」取来源，不给单一线性顺序**：历史/内容走 `journal→checkpoint→CAS→fs→备份`；当前文档真值（索引/rebaseline/片重扫）把 `fs` 升到第 1；anchor 声明只允许 Homura 正式化。
4. **Homura 降级 ≠ 直写**：发现继续、候选入持久 pending、闭合不假绿；**任何路径都不得由发现层/降级路径直写 `.anchors/**`**。L5 发现现状存在三条直写路径（`_write_checkpoint_anchor`、spawn 失败兜底、`homura_mode=direct`），列为必须上呈项。
5. **人工/迁移/净化都遵守同一身份模型**：`anchor_id` 是身份、`path` 是元数据、`generation` 单调、修正必须 `supersedes`、删除只做 tombstone；净化按 scope/path 租约局部隔离，不全局暂停。
6. **对账有明确预算与让路判据**：默认 20k files / 64MiB / 15–20s 每片、300s 每轮；限速 1,000 files/s + 4MiB/s；四项同时成立才可宣称「不阻塞用户」（preempt p95≤50ms、注入 p95 ratio≤2.0、slice≤20s、RSS<1GB）。
7. **多写者 = 单写者 + 显式 busy/lock**：后到者只读、不偷活锁；静默丢写零容忍（`accepted == applied + explicitly_rejected`）。
8. **L5 实测暴露 3 个产品级缺口**（root 指针篡改不检测、CAS 内容缺失 verify 仍 ok、ghost checkpoint 静默 ready + registry 丢失回退到 seq 0）——它们在灾难协议中各有对应重建路径与验收判据；不得当作已修复。

---

## 1. 冻结基线（承 spec / gap-plan / decision）

### 1.1 算法与角色边界

| 组件 | 拥有 | 不拥有 |
|---|---|---|
| **CUI DJCT** | 变更源 D1、陈旧 D3、内容/版本（journal/CAS/tree/checkpoint/rollback）、四值、基线分片、单写者锁 | anchor 语义/抽取/注入段 |
| **HTM1** | D2 头部探针/claim 抽取、anchor 元数据索引、查询、注入段格式化 | 内容真值/版本历史/回滚 |
| **桥** | 单一 `ChangeRecord` 映射、`(path, content_oid)` 连接键、水位对账 | 语义裁决 |

### 1.2 已冻结口径

- 规模：**1e6 硬目标、1e7 best-effort、1e8 本机真实文件全量基线不可达**。
- 变更源：RDCW watcher 主 + 周期 O(N) 对账 + 四值；USN 可选（当前 `BLOCKED(WinError 5)`）；**watcher-only 永不 FRESH**。
- 持久化：WAL + `synchronous=NORMAL` + 批提交（500/事务）+ 缓存 seq/offset；reverse 分段 256KB + 段清单原子发布 + 流式 undo。
- 冷启动：分片 + per-shard manifest + 后台 + 断点续跑 + reader `not_ready`。
- 多写者：单写者 + `BEGIN IMMEDIATE`/busy_timeout（或乐观版本号）；争用显式 busy。
- 词表：`ChangeRecord` 单一 schema（`op ∈ add|modify|delete|rename`，含 `from`/`anchor_id`/`content_oid`/`before_hash`/`version`）。

### 1.3 现状关键事实（file:line）

| 事实 | 证据 |
|---|---|
| sqlite `journal_mode=WAL` + `synchronous=FULL`（1e4 基线 87.43s 的根因之一） | `modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py:106-107` |
| journal 单帧上限 1MB | `cui/core/journal.py:25,71-73` |
| journal 分帧 + crc32c + 链式 hash + torn 检测 | `cui/core/journal.py:100-151,239-310` |
| checkpoint 发布 `{root,seq,manifest_oid,coverage}` + DAG | `cui/core/checkpoint.py:168-179,188-364` |
| runtime attach/recover/degrade/ingest/checkpoint/rollback/verify | `cui/core/runtime.py:607-702,778-934,1265-1328` |
| tree sharded HAMT + Merkle + verify | `cui/root/tree.py:361-392,1076-1169` |
| 单写者文件锁 lease/preempt/read_only | `cui/lock.py:237-397` |
| 发现只收 `.md` + cap 64 + 深度 6 + registry 前缀 | `modules/模块0_核适配层/u0_hsg_signal.py:280-282,398-431` |
| 注入异常吞错返回空段（「坏了」与「确认没有」同形） | `u0_hsg_signal.py:813-821` |
| 治理通道：`governance_submit`（anchor→Homura；contract→Geass；GN-004；advisory） | `u0_http_bridge.py:3052,4146-4176` |
| Homura 明确「不得经 task 直拉」 | `Homura_prompt.md:18` |
| 现状存在发现层/兜底直写 `.anchors` 的路径（违规） | `u0_governance_consumer.py:651-719,1020,3416-3417` |

---

## 2. 生命周期状态机

### 2.1 状态定义（8 态）

| 状态 | 定义 | 允许影响闭合？ | 注入行为 | 用户可见文案（中文） |
|---|---|---|---|---|
| `INITIALIZING` | 首次建立索引，磁盘无可用代际 | **否** | `annotate_only`：横幅 + 零 claim | 「锚点索引正在首次建立（X/Y 片）。看不到的锚点**不代表不存在**。」 |
| `FRESH` | 持久源 + 全片完成 + 对账覆盖 + 根哈希一致 | **是** | `allow` | 「锚点索引已与磁盘一致（最近核对 HH:MM）。」 |
| `STALE(rebaseline_required)` | 落后超阈值 / 溢出 / 离线窗口未覆盖 | **否** | `annotate` + 「〔可能过期〕」，禁作闭合证据 | 「索引落后：可能有 N 处变更没算进来，需重新建立基线。」 |
| `DEGRADED` | 能用但结构性不完整（watcher-only/盲区/只读副写） | **否** | `annotate` + 盲区清单 | 「关机期间的改动可能漏掉。已知盲区：…。内容可用但可能不完整。」 |
| `UNKNOWN` | 无变更源 / 未 armed / 不可打开 | **否** | `annotate_only`：横幅 + 零 claim | 「无法确认索引是否最新，请勿当作完整事实。」 |
| `REBUILDING` | 有旧代际，新代际重建中 | **否**（complete 片仅可展示/检索，**不作闭合证据**） | `annotate` + 只注入 complete 片，未完成片 `not_ready` | 「索引正在重建（X/Y 片）。未完成部分这次不参与。」 |
| `QUARANTINED` | 自检不通过，结果不可信，已隔离 | **否（禁止）** | `deny`：不注入 claim | 「索引自检未通过（原因），已隔离，本次不得引用。」 |
| `DRAINING` | 安全关闭/交接，停收新 Δ | **否** | `annotate`：只读最后完整视图 | 「索引正在安全关闭/交接，显示的是关闭前状态。」 |

> 不引入 `SERVING_PARTIAL`：部分可用是 `INITIALIZING/REBUILDING/STALE` 的属性，用 `shard_complete_ratio` + `shard_status` 表达，避免状态爆炸。

### 2.2 迁移表（40 条合法迁移，摘要）

| from | 合法目标 |
|---|---|
| `INITIALIZING` | FRESH / DEGRADED / STALE / UNKNOWN / QUARANTINED / DRAINING |
| `FRESH` | STALE / DEGRADED / UNKNOWN / REBUILDING / QUARANTINED / DRAINING |
| `STALE` | REBUILDING / UNKNOWN / QUARANTINED / DRAINING（**不得 → FRESH / DEGRADED**） |
| `DEGRADED` | FRESH（仅源升级 + 全覆盖对账）/ STALE / REBUILDING / UNKNOWN / QUARANTINED / DRAINING |
| `UNKNOWN` | INITIALIZING / REBUILDING / DEGRADED / QUARANTINED / DRAINING |
| `REBUILDING` | FRESH / DEGRADED / STALE / QUARANTINED / UNKNOWN / DRAINING |
| `QUARANTINED` | REBUILDING（授权修复）/ INITIALIZING（人类授权硬重置）/ DRAINING（**不得 → FRESH / DEGRADED**） |
| `DRAINING` | INITIALIZING / REBUILDING / DEGRADED / UNKNOWN（重开重分类；**不得 → FRESH**） |

**16 条非法迁移（逐条列出；表外一律拒绝）**：

| from | 非法目标 | 理由 |
|---|---|---|
| `INITIALIZING` | REBUILDING | 无旧代际可重建；只能冷启动完成或隔离 |
| `FRESH` | INITIALIZING | 有索引却回冷启动 = 掩盖损坏 |
| `STALE` | INITIALIZING / FRESH / DEGRADED | 绕过 rebaseline / 用降级掩盖必须重建 |
| `DEGRADED` | INITIALIZING | 有索引却回冷启动 = 掩盖损坏 |
| `UNKNOWN` | FRESH / STALE | 未确认源与完整性前不得声称新鲜/落后 |
| `REBUILDING` | INITIALIZING | 重建中回冷启动会丢旧代回退点 |
| `QUARANTINED` | FRESH / STALE / DEGRADED / UNKNOWN | 隔离态不得被「重开一次」洗白 |
| `DRAINING` | FRESH / STALE / QUARANTINED | 关闭中不得声明新鲜；隔离须重开后重分类 |

> 数量核对：8 态 × 7 目标 = 56 有序对；40 合法 + 16 非法 = 56，无遗漏/无重复。

**迁移执行层（防「classify 算出表外迁移」）**：`classify(s)` 只计算**候选目标态**，不得直接赋值状态；任何状态写入必须经 `transition(current, target, evidence)`，先查 40 条白名单，命中才写 `state_reason/state_since/evidence_ref`，表外即拒绝并记审计。`classify` 不读当前 state 只读快照字段，因此**禁止**把 `classify` 的返回值直接当新状态。

**迁移判据（机判字段）**：`index_present`、`shard_complete_ratio`、`integrity`、`root_hash == expected`、`source_kind ∈ {persistent, rdcw_only, git_only, none}`、`source_armed`、`overflow_count`、`lag`、`reconcile_covered`、`blind_spot_flags`、`lock_state`、`op_in_progress ∈ {cold_init, rebaseline, drain}`、`authorized_by`。

**机判顺序（顺序即语义）**：损坏（`corrupt`）→ QUARANTINED；尾部撕裂（`torn_tail`）先截断→DEGRADED；drain → DRAINING；rebaseline → REBUILDING；无源 → UNKNOWN；无索引 → INITIALIZING/UNKNOWN；片不全 → INITIALIZING/STALE；落后/溢出/对账未覆盖 → STALE；结构性盲区/只读 → DEGRADED；否则 FRESH。

### 2.3 不变量（违反即阻断）

| ID | 不变量 | 违反检测 |
|---|---|---|
| I-1 | `INITIALIZING` 不得被当作 `FRESH` | 任一片非 complete 而状态为 FRESH → 断言失败 |
| I-2 | watcher-only 永不 `FRESH` | `source_kind∈{rdcw_only,git_only}` ∧ FRESH → 失败 |
| I-3 | `QUARANTINED` 不得进入闭合判定 | 闭合 preflight 读到 QUARANTINED → 拒绝 |
| I-4 | 只有 `FRESH` 可影响闭合 | **机判点**：注入构建器给每条 claim 盖 `source_state`；闭合 preflight 逐条校验 `source_state==FRESH`，任一非 FRESH → 拒绝。非 FRESH 被引用为闭合证据 → 审计红 |
| I-5 | 无静默降级 | 状态变更缺 `state_reason/state_since/evidence_ref` → 拒绝 |
| I-6 | 代际单调、根哈希跨代不复用 | generation 回退 / 跨代复用 root → QUARANTINED |
| I-7 | **超时/未就绪 ≠ 空** | **机判点**：注入构建器落 `not_ready_count` / `timeout_count` / `complete_shard_count`；`claims==0 且 (not_ready_count>0 或 timeout_count>0)` → 禁止输出「无锚点」，必须输出「未就绪/不可判定」 |
| I-8 | 同 generation 根哈希唯一 | 同代两个不同 root → QUARANTINED |
| I-9 | 迁移只能沿白名单表 | 表外 (from,to) → 拒绝 + 审计 |
| I-10 | 隔离不自动解除 | QUARANTINED 无 `authorized_by` 直接迁出 → 拒绝 |

**关键现状缺口**：现行 `ready` 同时兼收「正常 / root 不可解析 / partial」三态（L5 F-L5-01/04/08）；注入异常返回空段（`u0_hsg_signal.py:813-821`）。⇒ 状态机落地必须先把「确定损坏 / 未就绪 / 确认空」三者分开。

---

## 3. 初始化 / 冷启动协议

### 3.1 六个场景（七字段摘要）

| # | 场景 | 状态 | 机制要点 | 用户可见 | 验收 | 回退 |
|---|---|---|---|---|---|---|
| 1 | 空索引首启 | UNKNOWN→INITIALIZING | 建 `gen_0` 空骨架；后台 worker；reader 立即 `not_ready` | 首次建立横幅（X/Y 片） | 会话创建/首 token 不被索引阻塞；注入 P99 ≤50ms；首片前 claims=0 | 删未发布代际，重冷启动 |
| 2 | 首次基线 Ω(N) | INITIALIZING→FRESH/DEGRADED/STALE | 分片枚举 + D2；**按字节预算 256KB 分段**（禁 2000 文件旧口径）；reverse 分段 + 原子发布 | 片粒度进度；完成提示「共 N 条、覆盖 M 目录」 | 1e4 索引 ≤0.5s（实测 0.044s）；1e5 ≤5s（1.192s）；0 次 `CUI-E-204`；entries==anchors；sum(rows)==entries；构建期注入 p95 <5× | `legacy(2000 files)` **不合格**，仅作故障复现 |
| 3 | 部分基线（半片/中断） | INITIALIZING（ratio<1）或 STALE | 片提交按字节预算；final DB 不存在不得置 complete；reader 该片 `not_ready` | 未完成片「这次不参与」 | 半片不得冒充完整（红先证）；`complete_count == count(complete)`；not_ready 计数>0 | 丢弃未发布代际重跑；complete 片保留 |
| 4 | 断点续跑 | INITIALIZING/REBUILDING | `resume_from=min{非complete}`；按 `rows` 行水位续；排序键 path；行级 `(path,content_oid)` 去重 | 「从第 K 片第 R 行继续」 | `final=unique=N, dup=0`；`resume_from` 正确；无 `CUI-E-204` | `duplicates>0` → 立即 QUARANTINED，全量重建 |
| 5 | 预构建索引导入 | UNKNOWN→REBUILDING→FRESH/QUARANTINED | 校验 `schema_version/extractor_version/hash_alg` + generation/root 自洽 + 抽样重算（≥1% 且 ≥100 文件）+ 一次全覆盖对账 | 「正在核对与本机磁盘是否一致」 | 版本不匹配必须拒绝；抽样不一致率 0；对账覆盖后才 FRESH | `prebuilt_import=off` 强制本地冷启动 |
| 6 | 迁移导入（旧索引/manifest） | QUARANTINED（迁移期）→REBUILDING→FRESH | 旧索引隔离（词表 `change/add/unlink` vs `modify/add/delete`）；新代 `generation+1`；旧代只读回退点 | 「旧索引不参与判断，正在升级」 | 新旧词表双喂等价；迁移期注入 deny；旧代可打开且 verify=ok | 切回旧代只读 + STALE；保留 ≥1 代 |

### 3.2 reader `not_ready` 契约（冻结五值）

片 manifest `status ∈ {pending, building, partial, complete, failed}`；`complete` 才可读：

| 读侧返回 | 注入面必须表达为 | 不得表达为 |
|---|---|---|
| `not_ready(reason)` | 「第 N 片尚未就绪（reason），这部分未参与本次判断」 | 「没有锚点」/空段 |
| `ok(rows=0)` | 「该片已就绪，确认无声明头」 | 「未就绪」 |
| 读超时 | 「当前不可判定（超时）」+ UNDECIDABLE | 空 / False / 0 条 |

### 3.3 「不阻塞 agent 启动」的边界

| 路径 | 允许降级？ | 降级返回 | 硬边界 |
|---|---|---|---|
| 会话创建 / 首 token | **必须** | 不读索引；`prepare_prompt` 立即返回 `annotate_only` | 会话创建路径上零索引 IO；注入构建硬超时 ≤50ms |
| anchor 查询/信号卡/诊断 | **是** | 只读 complete 片 + 状态 | 禁止同步等后台 worker |
| 健康检查/状态查询 | **是** | 最近快照 | 不得触发全量 verify |
| 闭合声明 / GN-004 preflight | **否** | 有界等待（建议 ≤2s）；拿不到 FRESH 证据则显式拒绝 | 超时 = 不可判定，不得当通过 |
| 显式 rebaseline / 迁移校验 | **否** | 有界等待 + 进度 | 必须给 deadline |

### 3.4 manifest 原子发布与幂等

- 片级：`shard_N.db.tmp` → fsync → rename → `manifest_N.json.tmp` → fsync → rename。
- 集合级：`manifest_set.json.tmp`（generation/shard_count/complete_count/root_hash）→ fsync → rename → 写 32B ROOT。
- 不变式：`complete` 必须先有可打开 final DB；`.tmp` 存在而 final 不存在 ⇒ `partial`；`complete_count == count(complete)`；旧代际不删（≥1 代只读回退点）。
- 幂等键：`(generation, shard_id, input_watermark)`；行级 `(path, content_oid)`；双启先到者持锁，后到者只读。

---

## 4. 增量扳机点表

### 4.1 七个扳机

| 扳机 | 触发 | 优先级 | 成本 | 热路径？ | 去重键 | 失效/降级 → 状态 |
|---|---|---|---|---|---|---|
| A1 写路径自注册 | 受管写落盘同步登记 | **P0** | O(1) | 是 | `(path,content_oid,source=a1)` | 旁路/ Homura 停摆 → DEGRADED（覆盖率缺口） |
| pre-injection | 每次 `prepare_prompt` 前 | **P0** | O(1) 3.45µs | 是 | `(session,turn,watermark)` | 超时 ≤50ms → annotate + UNDECIDABLE |
| RDCW watcher | 变更通知 | P1 | O(Δ) | 是（消费） | `(path,content_oid)` | count==0 → overflow → STALE；watcher-only → DEGRADED |
| USN（提权） | 读线程越过 next_usn | P1 | O(Δ) | 是 | `(usn,path,content_oid)` | 回绕 → STALE；不可用 → BLOCKED |
| 会话边界 | 会话创建/恢复/关闭/风险边界 | P1 | O(1)+可选 O(Δ) | 是（检测） | `(session,boundary_kind)` | 长会话无边界不保证新鲜度 |
| git stat-cache | 会话边界/hook | P2 | O(Δ_files) | 否 | `(path,blob_oid)` | ignored/非 git → DEGRADED |
| 周期对账 | 定时（≥10min）/ STALE 自动 / 手动 | P3 | O(N) | **否** | `(path,content_oid)+window_id` | 预算耗尽 → STALE（不得当已覆盖） |

**权威性**：A1 > USN（若可用）≈ RDCW > 会话边界（通知）> git stat > 周期对账（兜底真相）。
**分区纪律**：热路径只允许 A1/RDCW 消费/会话边界检测/pre-injection；全扫只允许基线/重建/对账窗口；**禁止**全扫进注入、`verify()` 进 prompt、建片进首 token。

### 4.2 合并与幂等

1. 单一 `ChangeRecord` 流 + 单调 `change_seq`（per-source 子水位 + 全局归并水位）。
2. 幂等键 `idem = hash(source|path|content_oid|op|version)`；`content_oid` 不变 + modify ⇒ 吸收（只更新 mtime）；同 path 窗口内多次变更折叠为「首条 before_hash + 末条 content_oid」。
3. `rename` 一条；内容也变则 `rename + modify` 共享 `rename_seq`。
4. 去抖：RDCW/USN 200–500ms（可配）；**A1 与 pre-injection 不参与去抖**。
5. 跨源去重：A1 与 RDCW 同时报告同 `(path,content_oid)` → 保留 A1，RDCW 标 `dup_of` 丢弃，不得双计。
6. 水位不变量 `q_event ≥ q_write ≥ q_effect`；回退即错（`CUI-E-307`）。

---

## 5. 灾难恢复与索引重建协议

### 5.1 灾难矩阵（8 类）

| # | 场景 | 检测首查 | 第一隔离 | 恢复来源（分对象） | 目标状态 | 自动？ |
|---|---|---|---|---|---|---|
| D1 | root hash 不一致 | ROOT 摘要 vs checkpoint digest；checkpoint.root vs tree.verify | 代际 QUARANTINED 只读 | checkpoint→CAS 节点→journal→fs 抽样→备份 | QUARANTINED→REBUILDING→FRESH | 摘要层部分自动；树根重算不等=人工 |
| D2 | journal 截断/损坏/torn | `scan_frames`/`Journal.recover` | **先分类** `ok / torn_tail / corrupt`：`torn_tail` 截断到 valid_offset（持锁时）；`corrupt` 隔离 | journal 有效前缀→checkpoint→CAS→fs→备份 | `torn_tail`→DEGRADED→复核→原态；`corrupt`→QUARANTINED | 尾部自动；中段断链人工 |
| D3 | CAS 缺失（blob/节点） | `tree.verify().missing`、`CUI-E-202` | 受影响片/代际只读 | journal reverse/before_oid→CAS 副本→fs 重哈希→备份 | QUARANTINED→REBUILDING→FRESH；不可恢复=BLOCKED | 内容可从 fs 找回=自动；否则人工 |
| D4 | checkpoint 不可解/缺 manifest | `CUI-E-304`、registry 解析 | 选上一有效 checkpoint 只读 | 上一 checkpoint→journal→CAS→fs→备份 | STALE/UNKNOWN→REBUILDING→FRESH | 有上一有效=自动；全坏=人工 |
| D5 | 索引库损坏 | sqlite integrity_check（**产品未实现**）、manifest complete_count 对账 | 索引整体隔离，不原地修 | complete 片→journal/水位→fs 重扫→备份 | 索引 QUARANTINED；全局 DEGRADED/STALE→REBUILDING | 索引级自动重建（新代）；库文件不可修 |
| D6 | 部分分片丢失/半写 | 片 manifest partial/failed、final DB 缺失、`.tmp` 存在 | 仅该片 `not_ready` | 已完成片→片内 rows 续建→fs 重扫该片→备份 | INITIALIZING/REBUILDING（ratio<1） | 自动（断点续跑） |
| D7 | watcher overflow（count==0） | `rdcw_watcher.py:203-216`、overflow_count、对账 missing | 全局 STALE(rebaseline_required) | rebaseline（fs 全扫）→水位对账→备份 | STALE→REBUILDING→FRESH | 自动 rebaseline |
| D8 | 崩溃恢复 | `op.started` 无 `op.finished`、journal 重放 | 先恢复 op 台账 + torn tail；不删旧代 | journal→checkpoint→CAS→fs 对账→备份 | 回原态；有未提交脏数据→STALE | 自动（恢复后必须对账） |

> **torn_tail vs corrupt 的冻结区分（防前后矛盾）**：`torn_tail` = 仅尾部不完整帧，有效前缀完整、链可验证 → 截断后 DEGRADED，复核通过可回原态；`corrupt` = 中段断链/哈希不符/帧体损坏（含 L5 F-L5-09 的中段位翻转）→ QUARANTINED，必须隔离重建。二者不得混用同一状态。

### 5.2 重建来源优先级（按对象分轴）

| 对象 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| CUI 变更历史 | journal 有效前缀 | checkpoint 记录 | CAS | fs | 备份 |
| reverse/undo | journal reverse_delta | checkpoint+CAS before | CAS before_oid | fs 反推 | 备份 |
| 内容 blob | CAS（content_oid 校验） | fs 同哈希重入 | journal 引用（仅 oid） | 备份 | — |
| tree 节点/root | checkpoint.root/manifest | CAS 节点 | journal deltas 重放 | fs 重新 ingest | 备份/旧代 |
| checkpoint 元数据 | checkpoints 注册表 | journal checkpoint 记录 | 旧代 ROOT.prev | 备份 | — |
| 发现索引分片（HTM1） | complete 片 manifest | CUI ChangeRecord/水位 | fs 重扫 | 旧代索引 | 备份 |
| anchor 声明 | **只允许 Homura 正式化** | 草稿/候选 pending | — | — | — |

**覆盖规则**：目标是「当前文档真值」→ fs 升第 1；目标是「历史点/回滚」→ journal/checkpoint 优先，fs 最后（可能已被后续写入污染）。

### 5.3 重建决策树（摘要）

```
不一致
├─ 仅尾部不完整帧？→ 截断 valid_offset（只写在持锁时）→ 复核 → 原态(DEGRADED until verified)
├─ 仅片级 partial/failed？→ 片 not_ready + rows 续跑 → retry>3 → failed → ESCALATED/BLOCKED
├─ 三方根不一致？
│   ├─ ROOT.digest ≠ latest checkpoint.digest → ROOT.prev 回退 / 重算 digest → 仍不等 QUARANTINED
│   ├─ checkpoint.root ≠ tree.verify → 重建树（manifest→CAS→journal→fs）→ 仍不等 QUARANTINED
│   ├─ manifest_oid 不可解析 → 上一有效 checkpoint → 无则 BLOCKED(需备份)
│   └─ integrity_check≠ok / complete_count 矛盾 → 隔离库 → 新代重建
├─ CAS 缺对象？→ journal reverse/before_oid 或 fs 同哈希 → 否则 BLOCKED(需备份)
├─ overflow / 对账 missing>0？→ 强制 rebaseline → STALE→FRESH
└─ 崩溃遗留？→ 恢复 op 台账 → 处理 torn tail → 对账 → 原态/STALE
任一「重算仍不等 / 无可信来源」→ QUARANTINED + BLOCKED(需人类/需备份)
禁止：自动硬重置、自动删旧代、自动把 0 当空、自动直写 .anchors
```

### 5.4 L5 故障注入发现（必须纳入重建验收）

| ID | 严重度 | 发现 | 对应协议动作 |
|---|---|---|---|
| F-L5-01 | high | 32B ROOT 指针只校验长度；1B 篡改后 attach 仍 ready、verify ok | D1 必须加「ROOT.digest vs checkpoint.digest」比对；加红先证 |
| F-L5-02 | high | `verify()` 只做 entry hash vs 工作区文件，不校验 CAS 内容可达 → blob 缺失仍 ok | D3 验收必须含「CAS 可达性」；verify 扩展 `missing_blobs` |
| F-L5-03 | low | root 不可解析归入 decode_error 且 oid=null，定位信息丢失 | 错误码补充 `root_oid`/偏移 |
| F-L5-04 | high | ghost root 重开静默 ready 且 `revert_enabled=True` | D4 必须「checkpoint 记录根存在且可解析」才 ready |
| F-L5-05 | high | registry 丢失不回退 journal；seq 2→0 后新 checkpoint 从 1 重来 | D4 必须「registry 缺失 → 回退 journal checkpoint 记录」；加 `CUI-E-307` 类错误 |
| F-L5-06 | medium | registry 尾行不可解析按 torn-tail 静默丢弃 | 尾行损坏必须显式 `degraded` + 告警，不得无告警回退 |
| F-L5-07 | high | `count==0` 溢出被当正常读取 → 静默丢事件 | D7 必须显式 overflow + rebaseline（已对齐 gap-plan） |
| F-L5-08 | high | 无 reader `not_ready` 契约；partial 对读侧等价于完整 | §3.2 契约落地；验收用 L5 reader 对照 |
| F-L5-09 | medium | 中段位翻转连同后续完整帧一并截断 | 设计层显式声明：中段损坏 = corrupt（不是 torn_tail），必须隔离 |

> 失败案（root_mismatch / cas_missing / checkpoint_bad）的 GREEN 不成立 = **产品契约被违反**；RED 反事实已证明判据有区分力（8/8 judge_discriminating）。证据见 `lifecycle/evidence/L5_EVIDENCE.md`。

---

## 6. 降级 Homura 协议

### 6.1 正常路径与「不得 task 直拉」

正常：`governance_submit(anchor)` → HSG 观测 → Madoka 校验 → 落账 + 人类裁决 → 派发 Homura → 写前判定（三值/16 字段/11 硬规则）→ `anchor_validate` → 终态回执。

「不得经 task 直拉」的正确解释：**不是引擎无 spawn 能力**，而是写权必须经人类裁决 + 账本 + U1 留痕；直拉会绕过 `store.submit/ask_question/resolve_submission_decision`，等于执行者自己批准自己写状态。`task` 直拉 Homura（含只读咨询）**一律禁止**；只读咨询走 `governance_submit(advisory, bind_agent=Homura)` 或读 `.anchors` 只读投影。

### 6.2 降级触发

| 触发 | 语义 | 处理 |
|---|---|---|
| Madoka 未启用 | 裁决通道关闭 | QUEUED |
| 信封/目标域校验失败 | 确定性拒绝 | 不重试；改信封后重提 |
| 人类 deny | 拒绝 | 不重试 |
| 并发准入拒绝 | 瞬时 | QUEUED + 重试 |
| Homura 拉起/投递失败 | 瞬时 | QUEUED + 重试；**禁止兜底直写** |
| `homura_mode=direct` | 配置性绕过 | **退役**（不得直写） |
| Homura 慢/超时 | 等待超时 | 事务保持 awaiting_human；超时=UNDECIDABLE，不判失败 |
| Homura 未在环 | 未在环 | QUEUED；回合末兜底改为「只入队」 |
| 人类中止治理子会话 | 终止 | 需重新提交 |
| 请示卡投递失败 | 通道故障 | fail-closed，不得静默 |

### 6.3 降级状态机（正式化侧，与发现侧正交）

`NORMAL / QUEUED / STALE_PENDING / ESCALATED`

| 状态 | 进入 | 退出 |
|---|---|---|
| NORMAL | 最近一次 anchor 提交成功 ∧ pending=0 ∧ 无 closure-relevant pending | 任一降级触发 → QUEUED；backlog/age 超阈 → STALE_PENDING；冲突/确定性拒绝 → ESCALATED |
| QUEUED | 降级但未超阈 | 批量成功 + pending=0 → NORMAL；age>T1/backlog>B1/失败≥K1 → STALE_PENDING；age>T2/失败≥K2/满/冲突 → ESCALATED |
| STALE_PENDING | age>T1(24h) ∨ backlog>B1(512) ∨ 失败≥K1(3) | 排空 + 健康探测成功 → NORMAL；部分排空 → QUEUED；更严 → ESCALATED |
| ESCALATED | age>T2(7d) ∨ 失败≥K2(8) ∨ 队列满 ∨ 冲突 ∨ closure-relevant 超 T2 | **仅人类授权**可回 QUEUED/NORMAL |

**闭合口径**：发现继续、closure 流程不冻结；但 `closure-relevant pending` 存在时闭合结论必须为 `未闭合/当前不可判定` + `pending_formalization=N`；与 closure 无关的 pending 可继续闭合，但报告必须列「待正式化 N 条（不影响本次结论）」。

### 6.4 pending 队列

- 记录：`candidate_id / idempotency_key / anchor_id / path / claim_type / scope / body_hash / content_oid / generation / provenance / pending_reason / state / age_s / retry_count / next_retry_at / closure_relevant / supersedes / batch_key / hard_ttl_at`。
- 容量：硬 4096 / 32MB；软 512；T1 24h；T2 7d；硬 TTL 30d（归档保留 provenance）；重试 1s/5s/30s/2m/10m（jitter，最多 8 次）；批量 ≤50，在飞 ≤4。
- 幂等键：`sha256(anchor_id|body_hash|extractor_version|claim_type|generation|scope_id)`；**不得含 `path`**（path 是元数据，rename 会破坏幂等）；无 `anchor_id` 时退化为 `sha256(content_oid|extractor_version|claim_type|scope_id)`。同键合并；同 anchor_id 异 body_hash = conflict → ESCALATED（禁止覆盖；修正必须新 generation + supersedes）。
- 去重/冲突不得静默择一。
- **`closure_relevant` 机判规则**：由闭合 preflight 写入，不由发现器自设。`closure_relevant=true` ⇔ 该候选的 `(anchor_id, generation)` 出现在本次闭合 `required_anchor_ids` 集合中（preflight 从任务四锚/上交信封读取）；发现器只能写 `closure_relevant=null`。preflight 未运行 → 视为 `false` 但闭合时不得引用 pending。

### 6.5 明确禁止（含现状违规）

| # | 禁止 | 现状 |
|---|---|---|
| P-1 | 发现层/降级路径直写 `.anchors/**` | **违反**：`_write_checkpoint_anchor`（`u0_governance_consumer.py:651-719`）、spawn 失败兜底（`:1020`）、`direct`（`:3416-3417`）→ 必须迁移为「只入 pending」 |
| P-2 | `task` 直拉 Homura 写锚点 | 提示词已禁；本方案建议连只读咨询也不开（除非有 `Homura-readonly` 独立配置 + 审计） |
| P-3 | 发现候选直接 SUPPORTED / 影响闭合 | 设计已禁 |
| P-4 | 队列满静默丢 | 必须 `queue_full` + ESCALATED |
| P-5 | 重试覆盖旧 generation | 禁止；冲突升级 |
| P-6 | pending 当已正式化、闭合假绿 | HB-2/HB-3 硬断言 |

### 6.6 验收

| ID | 判据 | 阈值 |
|---|---|---|
| HD-1 | 发现不中断 | Homura 停摆时 D1/D3 仍产出候选 >0 |
| HD-2 | 候选不丢 | 降级期候选 100% 入 pending |
| HD-3 | 不假绿 | closure-relevant pending 时闭合 ≠ 已闭合 |
| HD-4 | 可补正式化 | 恢复后 pending=0 且 formalized_ratio=1.0 |
| HD-5 | 幂等 | 重放同批新增 `.anchors` 写 = 0 |
| HD-6 | 无直写 | 非 Homura 的 `.anchors` 写 = 0（**现状 FAIL**） |
| HD-7 | 队列有界 | pending ≤ cap 且溢出显式 |
| HD-8 | 可观测 | 四态 + pending 统计出现在 status/healthz |

---

## 7. 人工 / 迁移锚点协议

### 7.1 场景总表（A1–A8，七字段详见 L3）

| # | 场景 | 目标状态 | 机制要点 | 验收（红先证要点） |
|---|---|---|---|---|
| A1 | 任意路径手写（非 `.md`/非标准目录） | UNKNOWN（未覆盖）或 FRESH | D1 不按后缀/固定目录；头部探针；未绑 scope 进 `unbound` 候选池 | 非标准目录 + 非 `.md` 的合法 header 出现候选；删 header 候选消失 |
| A2 | 迁移/复制 | `quarantined(imported)` | `origin=imported`；不继承来源 scope；证据按目标仓重算；重声明新代 | `migration apply=True` 必拒（RED）；导入 `anchor/v1` 不进活跃集 |
| A3 | rename/move/delete | FRESH（已配对）或 DEGRADED(unpaired) | 一等 `rename{from,to,content_oid_before/after,cross_volume}`；纯移动 generation/body_hash 不变 | 同卷 rename 1 条、anchor_id/gen 不变；目标已存在 BLOCKED；case-only 由对账发现 |
| A4 | 无 header 自由文本 | 默认零候选 | 默认不做语义猜测；开启 proposal_mode 才出 L2/L3 低置信候选 | 默认 0 候选；正文代码块里的 `anchor-header` 不识别 |
| A5 | 未知/多 scope | `quarantined(unknown_scope/multi_scope)` | 不默认归并、不落默认 scope；注册 scope + 新代退出 | 未知 scope 不进活跃集；注册后新代进入 |
| A6 | 重复 id/冲突 | conflict(k) 或收敛为单活跃 | 按 §7.3 确定性裁决；不可裁隔离 + 人类 | 同代异内容双方隔离（断言「自动择一」失败）；完整 supersedes 链 → 链头活跃 |
| A7 | generation/supersedes | 合法链 active(n)→superseded(n+1) | correct/relocate/reopen 四语义；**overwrite 禁止** | 覆盖被 L-06/validator 拒；relocate generation 不变 |
| A8 | QUARANTINED 进入/退出 | quarantined | 进入写 reason+fix；退出必须 validator 通过 + 新代 + supersedes | 隔离项不进注入；退出后新代 active、旧代 archived |

### 7.2 provenance 分级（不扩枚举，加 `origin`）

| 协议级别 | 现行枚举映射 | 能否闭合 | 必要条件 |
|---|---|---|---|
| declared | declared | **能** | authority∈{human,gn004} + witness + valid_until + validator |
| imported | structured + `origin=imported` | 不能（重声明前） | 重绑 scope + 证据重算 + 本仓新代 |
| inferred | heuristic/llm | 不能 | 仅提案 |
| legacy | structured + archived | 不能 | 只分类/隔离，不得重声明 |
| unknown | 不写 | 不能 | 隔离 |

> 直接扩 `provenance` 枚举会触发 validator L-01 与 s0601 连锁；建议独立 `origin` 字段（开放问题 Q-L3-1）。

### 7.3 id 冲突确定性裁决顺序

① 按 `anchor_id` 聚合（不按 path）→ ② 同代同 content_hash = 幂等重复（alias）→ ③ 高代 `supersedes` 链可达 → 高代生效、低代 archived → ④ I6 活动唯一性：完整链取链头，链断则全部隔离 → ⑤ 同代异内容 = 冲突隔离 → ⑥ 跨 scope/项目同 id = 命名空间冲突（建议 id 带命名空间）→ ⑦ 权威/来源只用于等价内容标注，不得覆盖更高代 → ⑧ 仍不定 = 隔离 + 人类。

**必须升级人类**：同代异内容；I6 冲突无完整链；跨项目同 id 双 active；隔离退出涉闭合；imported 首声明；同一证据异哈希；时钟漂移致时间型 `valid_until` 不可判定。

### 7.4 rename 一等语义

| 情形 | 判定 |
|---|---|
| `content_oid_after == before`（或省略） | 纯 rename；anchor_id/generation/body_hash 不变；仅 path 元数据迁移 |
| oid 不同 | rename + modify；claim 字段变才升代 |
| size 同 oid 不同 | 内容变；不得用 size/mtime 判「未变」 |
| 目标已存在 | `BLOCKED(rename_target_exists)`；显式 overwrite 需人类/规则 |
| 跨卷 | `cross_volume=true`；FS 表现为 delete+add，按 content_oid 配对；非原子，两阶段 manifest |
| 仅大小写 | `case_only=true`；由对账按 `(casefold, content_oid)` 发现 |
| 目录 rename | 展开 N 条 rename；单 manifest/事务批；anchor 按前缀迁移 |
| TOCTOU | `UNDECIDABLE(concurrent_write)`；回退 delete+add，不配 rename |

> **现状依赖（不得遗漏）**：`CUI tree.apply` 只接受 `add/change/unlink/symlink`，**无 `rename` 一等 op**（`cui/root/tree.py:788-824`）；`diff` 的 `_pair_renames` 仅在 `content_oid + size` 全同才给 `rename_hint` 且 `identity=False`（`tree.py:1043-1058`）。因此 §7.4 的一等 rename **必须先落 ChangeRecord/schema + tree op 扩展**，否则只能退化为 delete+add 并显式标 `DEGRADED(unpaired_rename)`；不得在设计中假设 rename 已可用。

---

## 8. 锚点净化协调协议

### 8.1 净化动作 × 索引跟随

| 动作 | 索引跟随 | 锚点状态 | 谁执行 | 验收 |
|---|---|---|---|---|
| 归档 | re-path + tombstone(旧,reason=archived) + 保留 content_oid | archived（Homura） | 净化执行者起草；Homura 正式化 | 旧路径零活跃；归档可查；内容哈希不变 |
| 移动 | re-path（§7.4 rename） | 不变（path 元数据迁移） | 净化执行者 | 1 条 rename；id/gen 不变 |
| 合并 | re-link（part_of/supersedes）+ re-path；被合并 tombstone | 被合并 archived；保留 claim 去重新代 | 净化执行者 + Homura | 活跃 claim 数守恒或减少可解释；无 I6 违例 |
| 删除 | tombstone（path+last oid+last seq+reason）；不硬删历史 | archived/quarantined（不得静默消失） | 净化执行者起草；Homura | 查询不再返回；历史可回放；注入计数显式减少 |
| 改 scope | re-link：旧 scope inactive + 新 scope 新键 | 新 generation + supersedes | Homura | 旧代 archived；新代 active；I6 唯一 |
| 压缩/改写正文 | body_hash/content_oid 变；claim content_hash 不变则不升代 | evidence 含文件哈希则重算 | 净化执行者 | body_hash 更新；claim content_hash 同值 |
| 重建索引 | 新 index generation；旧索引整体 tombstone | **不写锚点** | 索引 worker | 新根==L2 投影；计数一致；抽样一致 |

**统一规则**：tombstone 保留 `last content_oid + last seq + reason + 时间`，不是删除；re-link 只改关系边；改 scope/升代/状态跃迁只能 Homura 写。

### 8.2 与 `anchor-purification` skill 的交接

| 环节 | 责任方 |
|---|---|
| 发起 | 任意线程；Homura 可提醒但不阻断 |
| 执行 | 被指派净化执行者加载 `anchor-purification`（canonical 名） |
| 写前快照 | 净化执行者，强制（无 VCS 时唯一回滚依据） |
| 归档路由登记 | 先归档后删源 + 归档必登唯一索引 |
| 索引冻结 | 索引 worker 按 path 集取 `purification lease`；批内只增量、不重建 |
| 索引重扫 | 批完成 + 二次校验通过后增量提交；失败才 rebaseline（限受影响 shard） |
| 状态正式化 | Homura（anchor 型 governance_submit + 人类裁决） |
| 结果回填 | 净化执行者补方案结果 + note + 清理临时夹 |

> 命名漂移：Homura 提示词写 `X1-anchor-purification`，实际加载面为 `anchor-purification`（开放问题 Q-L3-10）。

### 8.3 净化期间发现/注入行为

| 阶段 | 发现 | 注入 | 状态 | 反半成品 |
|---|---|---|---|---|
| 批进行（lease 持有） | 只读；lease 内 path 不进候选或标 rebuilding | 继续服务，但只用 last-good generation | `REBUILDING(scope)` | 校验 manifest `content_oid/body_hash`；不一致跳过并计 `stale_skipped` |
| 批提交校验中 | 只读 | last-good | `REBUILDING(scope)` | 不切新代 |
| 校验通过 | 恢复 | 新代 | `FRESH(scope)` | manifest complete 才切 |
| 校验失败 | 只读 + 告警 | last-good 或停该 scope | `STALE(rebaseline_required)` | 不写半成品 |
| 无 last-good | 只读 | **不注入** | `DEGRADED(rebuilding_no_base)` | 宁缺勿假 |

**硬规则**：净化不全局暂停；注入不读正在被改写的文件；禁止把 `REBUILDING` 写成 `FRESH`；禁止把「跳过」写成「不存在」。

### 8.4 防「净化即索引灾难」

1. **原子性**：文件 `.tmp` → fsync → `os.replace`；索引单批一个事务（≤500/事务）；manifest 原子发布；禁止原地截断写。
2. **批次上限**：≤500 文件/批、≤256MB/批、≤5min/批（AGENTS §4.16）；超限拆分并落 manifest。
3. **断点**：manifest `{batch_id,base_root,base_generation,entries[],status}`；entry 三值 `pending/verified/failed`；resume 跳过 verified。
4. **回滚双保险**：CUI checkpoint（capability + expected_post_image）+ 净化 skill 改前快照；索引侧切回 base_root/base_generation（不做反向重建）。
5. **二次校验（缺一不得 complete）**：计数守恒、未改 shard 根不变、≥10 组抽样、路由真断链=0、注入 dry-run 差异仅限预期 path。
6. **禁止**：批内全量重建、批内静默改 scope/批量升代、借净化改 `public/**`/`.trae/rules/**`、把 `BLOCKED/UNDECIDABLE` 改写成 PASS。

### 8.5 验收（红先证）

零半成品注入；计数守恒；未改 shard 根不变；断点续跑 final==expected；失败可回滚且不 FRESH；路由零断链。

---

## 9. 对账 / 防爆 / 预算协议

### 9.1 同步面 vs 后台面

**同步面（可进 prompt/注入）只做 O(1)+O(S≤256) 元数据判定，0 文件读取、0 全表扫描**：水位比对、root_hash 比对、manifest 状态计数、pending/quarantine 计数器、注入段版本头。同步预算 p95 ≤20ms；超预算立即返回降级四值，不等待。

**后台面（仅基线/重建/对账窗口）**：文件枚举、逐文件 D2 探针、全量 anchor 对账、跨投影水位差分摊、`verify()` 全量、MMR/root 重算。

### 9.2 三重预算（默认档）

| 维度 | 单片 | 整轮 | 依据 |
|---|---|---|---|
| 文件 | 20,000 | 按轮预算截断 | 真实 D2 10k 1.87–3.69s；20k ≈3.7–7.4s |
| 字节 | 64 MiB | — | 纯 Python crc32c ≈6.3MB/s → ≈10.2s |
| 时间 | 软 15s / 硬 20s | **300s** | §4.16；到点即 BUDGET_EXHAUSTED + 游标 |

任一维度先到即 slice 结束。**禁止按文件数固定 chunk**（旧 2000 文件在 2KB/条时 ≈4MB 单帧 → `CUI-E-204`）。

### 9.3 限速 / 让路 / 抢占

- 限速：1,000 files/s（500–2,000）、4 MiB/s（2–8）；令牌桶容量 1s，空桶 sleep（禁忙等）。
- 让路触发：注入/prompt 在飞；checkpoint 发布在飞；距人类输入 <2s；avail<6144MB 或 RSS>1GB。
- 让路动作：停在抢占点（每 64 files / 4MiB / 1s 先到），sleep 200ms 后重查；不释放持锁。
- 抢占延迟目标：p95 ≤50ms、max ≤200ms。
- 自适应降速：注入 p95 ratio >2× → 速率减半；连续 3 片仍 >2× → 暂停本轮并 DEGRADED。
- **「让路成立」机器判据**：preempt p95≤50ms **且** injection ratio≤2.0 **且** slice≤20s **且** RSS<1GB；四项同时成立才可声明，缺一 → UNDECIDABLE。

### 9.4 游标与断点

`cui.reconcile.cursor/1`：`round_id/shard_id/scope/from_path/last_path/last_seq/q_*/budget_consumed/undecided_ranges`；`.tmp`+fsync+rename 原子发布；中断前先落游标；恢复从 `last_path` 之后，同一 shard 允许重做 ≤1 片；对账只推进 `q_effect`，从不回退。

### 9.5 anti-explosion 七条

E1 热路径禁 O(N)（EXPLAIN 断言 SEARCH USING INDEX；全扫/索引比 >5 两跑）；E2 注入段 k≤500（超出拒绝并返回 `k_truncated`，不得静默截断）；E3 禁无界集合（`_dirty/_dirty_payloads/_reverse_*` 必须有上限 + overflow→partial+rebaseline）；E4 禁无界循环/队列（游标/分页，返回 `has_more`）；E5 分页/流式（≤4KB 头探针，命中续读；reverse 256KB 分段）；E6 RSS<1GB / avail≥6144MB / memory 仅 ≤1e5 LRU；E7 单次对账可拆分（shard×scope，独立 manifest+游标）。

### 9.6 四值降级而非等待

| 情形 | 调度器状态 | 发现四值 | 必须返回 | 续跑 |
|---|---|---|---|---|
| 预算到限 | BUDGET_EXHAUSTED | DEGRADED | coverage=partial、undecided_ranges[]、cursor、reason | 下一窗口从游标续 |
| 被 prompt/注入抢占 | PAUSED | DEGRADED | cursor、reason=preempted、pause_ms | 空闲自动 resume |
| 进程退出/kill | PAUSED（持久化后） | DEGRADED | 游标已 fsync | 重启 resume（不得假装 IDLE） |
| 单次异常 | FAILED | DEGRADED（连续 3 次） | error_code、consecutive_failures | 退避 1/5/30/300s |
| 完整性/计数不一致 | FAILED + 隔离 | DEGRADED/UNKNOWN | quarantine[]、期望/实际 | 人工或自动重建 |
| 无变更源 | 不启动 | UNKNOWN | reason=no_source | 启 watcher/USN |

**「确认空」与「不可判定」强制区分**：确认空 = 完成覆盖且计数 0（可与 FRESH 同现）；不可判定 = 覆盖未完成/中断/超时（必须带 undecided_ranges，产品四值用 DEGRADED/UNKNOWN）。

### 9.7 对账预算状态机（五值）

`IDLE / RUNNING / PAUSED / BUDGET_EXHAUSTED / FAILED`；迁移必须落 `last_transition_at + transition_reason`；`PAUSED/BUDGET_EXHAUSTED → RUNNING` 续跑；`FAILED → RUNNING` 退避；重启从游标 `PAUSED` 起，不得假装 IDLE。

---

## 10. 集群 / 多写者 / 跨进程协议

### 10.1 写者/读者能力矩阵

| 角色 | 读内容 | 写内容/CAS | 写 anchor 索引 | 写 manifest | 发布 checkpoint | 注入段 | 争用表达 |
|---|---|---|---|---|---|---|---|
| 主写者（lease holder） | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | acquired |
| 后到实例（read_only） | ✅ | ❌ | ❌ | ❌ | ❌ | ✅读 | read_only + 原因可读 |
| 只读副本 | ✅ | ❌ | ❌ | ❌ | ❌ | ✅标副本 | replica_lag |
| 分片 worker | ✅ | ❌ | ✅本片 | ✅本片 | ❌ | ❌ | busy（片级） |
| HTM1 索引写者 | ✅ | ❌ | ✅ | ❌ | ❌ | ✅ | version_conflict/busy |
| 桥对账器 | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | read_only + 水位差 |

### 10.2 争用决策树

未持锁：holder 存活 → read_only（recovery 中退避；`lock_held` 原因必须可读）；holder 死亡且 mtime>2×TTL → takeover，竞态失败 `takeover_race_lost`。
持锁：内容走进程内 `_write_mutex` + lease；anchor 走 `BEGIN IMMEDIATE`+busy_timeout（或 `WHERE version=?`）；`database is locked` 显式 busy + 退避 ≤3；manifest 仅片 owner 可写。
幂等：同 payload 返回既有；异 payload `CUI-E-303`。

### 10.3 七场景要点

| 场景 | 状态 | 验收 |
|---|---|---|
| 单写者 + busy/lock | held / read_only | held=true 时 write_locked=false；held=false 写调用 100% `CUI-E-216`；takeover 竞态有显式原因 |
| 只读副本 | 只读、可能 lag | 读 busy=0；未提交不可见；副本写 100% 拒 |
| watermark 传播 | 一致/落后/不可判定 | 注入段 `q_event==last_seq` 或显式 lag；回退抛 `CUI-E-307`；双投影水位差可机判 |
| 跨进程恢复 | init/attaching/ready/degraded/draining/stopped | kill 后 integrity_check=ok；未提交不可见、已提交不丢；recovery 可观测 |
| 锁降级 | read_only | 不偷活锁；`lock_status().result.reason` 可读（修 F8）；无法暴露 → UNDECIDABLE 但仍 read_only |
| 写冲突 | 无冲突/显式 busy/版本冲突/拒绝 | 两写者 20/20 或显式 busy，final==20；naive RMW final=1 必须红先证为失败 |
| 幂等 | 首次/重复/冲突 | 同 fixture 双喂结果等价且只落一次；异 payload `CUI-E-303`；续跑 dup=0 |

**静默丢写零容忍**：`accepted_writes == applied_writes + explicitly_rejected_writes`；每次写返回 `{seq, version|None, idempotent}`；不一致 → FAILED + quarantine[] + 用户可见。

### 10.4 分片路由与跨片聚合

- 路由：内容 `hash(path)%S_content`；anchor 索引 `hash(anchor_id)%S_anchor`；manifest/游标片内单一 owner；全局 root/水位由主写者汇聚。
- 跨片：允许 scatter-gather（扇出 ≤S=256），返回 `{items, partial, missing_shards[]}`；合并 k 上限；**禁止**跨片事务、无界 IN、假设片都存在、静默把缺失片当空。
- 全局 FRESH：`all(shard.complete) && all(watermark equal) && global_root match`；否则 DEGRADED + missing_shards。
- 全局 root：对片 root 做 MMR（O(log S)），不得对全量 anchor 重算。

---

## 11. 可观测性（四值 + 扩展）

### 11.1 状态 × 指标 × 用户文案 × 注入行为

| 状态 | 关键指标 | 用户文案（中文） | 注入行为 |
|---|---|---|---|
| INITIALIZING | shard_complete_ratio、built/total、source_armed | 「索引正在首次建立（X/Y 片）」 | annotate_only：横幅 + 零 claim |
| FRESH / IDLE | coverage=complete、lag=0、undecided=0、root 一致 | 无提示 | 正常；版本头 complete |
| FRESH / RUNNING | 后台片进行中、injection_ratio≤2.0 | 「正在后台校正（不影响使用）」 | 正常 + reconcile_in_progress |
| DEGRADED / PAUSED | cursor≠null、pause_reason | 「已暂停校正，稍后自动继续」 | 可用但标「可能不完整」 |
| DEGRADED / BUDGET_EXHAUSTED | undecided_ranges>0 | 「索引尚未校正完，结果可能不完整」 | 标 partial+missing_ranges |
| DEGRADED（watcher-only） | no_persistent_ledger=true | 「关机期间的变更可能未捕获」 | 标 watcher_only；永不 FRESH |
| STALE | lag>阈值 | 「索引已过期，等待重建」 | 暂停参与闭合的注入 |
| UNKNOWN | 无 source | 「未检测到变更来源，结果不可信」 | 拒绝用于闭合 |
| REBUILDING | rebuild.progress{complete,total} | 「正在重建索引（4/10 片）」 | 只注入 complete 片 |
| QUARANTINED | quarantine>0、integrity=fail | 「检测到不一致，相关条目已隔离」 | 剔除隔离条目并标注 |
| FAILED | consecutive_failures、error_code | 「校正失败，自动重试（第 N 次）」 | 标 partial；3 次提示人工 |
| 只读降级 | read_only=true、lock.reason | 「另一实例正在写入，当前只读」 | 只读注入；写拒绝 |
| DRAINING | draining=true、last_good_root、inflight=0 | 「索引正在安全关闭/交接」 | annotate：只读最后完整视图 |

### 11.2 指标与事件

- `status().reconcile{}`：state/round_id/last_transition_at/transition_reason/coverage/cursor/budget_consumed/undecided_ranges[]。
- `status().discovery{}`：freshness/root_hash/watermark/lag/pending/quarantine。
- `status().rebuild{}`：shards_complete/total/rows/done。
- `status().locks{}`：held/read_only/holder_pid/reason。
- `healthz()` 只加 `reconcile_state` + `degraded_reason[]` 两个标量（O(1)，禁扫描/IO）。
- 事件单行 JSON（`eureka.reconcile.event/1`）：ts/event/seq/root/state_from/state_to/reason_code/shard/counts/budget/coverage/watermark/actor/trace_id；单 slice ≤4 条；禁逐文件 INFO；计数用单调计数器。
- 桥 `/healthz` add-only：reconcileState/reconcileLag/quarantine/pending；字段缺失消费者必须降级，不得当 0。
- HTM1 注入段版本头必须含 `{q_event,q_write,q_effect,root,coverage}`；coverage≠complete 时头部标「结果可能不完整」。

---

## 12. 生命周期边界

| # | 边界 | 检测 | 行为（设计） | 用户可见 | 恢复/回退 | 判定 |
|---|---|---|---|---|---|---|
| C1 | 项目搬迁/复制 | realpath/workspace_id 与持久值比对 | 搬迁→新 id→冷启动 rebaseline；复制→两 workspace 并存 + `origin` 命名空间 | 「workspace 已变更，索引重建中」；复制体标 imported | 稳定 project_id 配置 + 重扫；复制体不串写 | 搬迁首启 UNDECIDABLE；重扫后 FRESH |
| C2 | 分支合并 | 合并后同内容 add+delete；同键多活跃 | 不自动语义合并；按 §7.3 裁决；rename 仅内容全同才配 | 「合并冲突(k)」+ 两条来源 | 新代+supersedes；回退合并前 checkpoint | 并发写未对账前 UNDECIDABLE |
| C3 | git 忽略 | FS 存在 vs git 可见；loss reason | 发现以 FS 为真相（忽略≠不存在）；git 仅可选源 | 导出覆盖率 + loss reason | 周期对账；关 git 源 | 非 git/忽略语义未核验 = UNDECIDABLE |
| C4 | UNC 路径 | `CUI-E-104`；workspace 根 `//` | CUI `BLOCKED(unc_unsupported)`；发现可运行但键不稳定 | 「UNC 不受支持」 | 映射本地盘/显式支持（需契约） | CUI BLOCKED；发现 UNDECIDABLE |
| C5 | 符号链接 | realpath != canonical；`(st_dev,st_ino)`；深度 | 默认不跟随；显式跟随需 visited + 深度上限；循环该 path BLOCKED，不中断全局 | 「alias/盲区」；循环明确报错 | 删链/改指向/重扫 | 循环 BLOCKED(path)；未跟随 DEGRADED(blind_spot) |
| C6 | NTFS ADS | 路径含 `:` | 拒绝索引；发现不枚举 ADS → **静默不可见**（风险） | 显式「ADS 不在扫描面」 | 不支持 | DEGRADED(unsupported_stream)，不得报「确认不存在」 |
| C7 | 二进制/超大 | 后缀/魔数/解码失败/大小 | 非声明载体不候选；超大/非 UTF-8 skip + 计 `capture_errors`；不得静默 | 统计上浮「跳过原因」 | 调阈值/显式注册 | DEGRADED(skipped_oversize/undecodable) |
| C8 | >4KB header | 探针未命中但全文命中；probe 与全文 hash 不一致 | 见 §12.1 | DEGRADED(header_beyond_probe) + 盲区清单 | 后台全文复核 → FRESH(scope) | 无法复核 = UNDECIDABLE；不得报「无 header」 |
| C9 | 权限拒绝 | EACCES/WinError 5；lease read_only | 不中断全局；该 path BLOCKED(permission)；写显式拒绝 | 「N 个路径无权限」 | 提权/改 ACL/缩范围 | 不可读 = UNDECIDABLE（不是空） |
| C10 | 磁盘满 | ENOSPC / sqlite full | 立即停批、保留 partial、不 log-and-continue；标 STALE/DEGRADED；不 FRESH | 「索引写入失败：磁盘满」 | 释放空间→resume；回退最后提交根只读 | 未提交 = UNDECIDABLE；禁止报绿 |
| C11 | 时钟漂移 | 墙钟回退/跳变；monotonic 差 vs 墙钟 | generation 与时钟解耦；time 型 valid_until 标不可信；对账只用 seq/root | DEGRADED(clock_skew) | 校时 + 新代重算 time 型 | 时间型 UNDECIDABLE |

### 12.1 >4KB header 三层策略

| 层 | 策略 | 落地 | 代价/边界 |
|---|---|---|---|
| 读取层：阈值 | probe 4KB + 文档大小阈值 T（建议 64KB）；≤T 全文读，>T 先探针 | 超窗不丢，转「探针未命中但候选」；`body_hash` 标 `hash_kind=probe`，不得与全文 hash 混用 | 大文档多一次全文读（受预算限速） |
| 运行层：降级 | `DEGRADED(header_beyond_probe)` + 后台全文复核队列 | 复核成功 → FRESH(scope)；失败/无预算 → DEGRADED/UNDECIDABLE | 覆盖率暂时下降；不得静默 |
| 写入层：契约禁止 | AH-POS 扩展：header 起始偏移 < 探针窗口；违反 validator warn（现）/block（需裁决） | 写入侧拒绝或告警 | 可能排除真实文档（OQ-R R3） |

**落地顺序**：先读取层+运行层，再依 OQ-R 裁决写入层。**禁止只做探针并把超窗当「无 header」**（`probe_4kb_blindspot` 已红先证）。

### 12.2 符号链接循环防法

默认不跟随（`os.walk(followlinks=False)`）；`realpath` + `(st_dev,st_ino)` 作为物理身份；canonical 只允许一个，重复记 alias；拒绝中间段 symlink/junction；visited + 最大深度（建议 ≤64）；循环 → `BLOCKED(symlink_cycle)`，不中断全局；目录 junction 计 `LOSS/junction` 或 `DEGRADED`。验收：A→B→A 环，探针 30s 内返回 BLOCKED、进程无挂起（器械自检访问计数>0）；RED：去掉 visited → 超时/栈溢出。

### 12.3 时钟漂移影响

generation 只由 anchor_id 内单调计数驱动，与墙钟解耦；`valid_until` 优先 seq/dependency，time 型必须带时钟源 + `max_skew`（建议 5min），漂移超阈 → 时间型标不可判定；对账只比 seq/root；`asserted_at` 仅审计参考，裁决不得以时间先后定真伪；capability 过期用 monotonic + 持久 start。

---

## 13. 故障注入与红先证结果（L5）

### 13.1 判定表（8 案，全部经 F40 适配器）

| 案 | 判定 | 红先证 | 器械自检 | 关键实测 |
|---|---|---|---|---|
| journal_corrupt | **PASS** | ✓ | ✓ | 截断→torn+`CUI-E-306`+records 2/valid_offset=640；位翻转→records 1；strict→`CUI-E-301` |
| root_mismatch | **FAIL** | ✓ | ✓ | 节点篡改/内容漂移显式失败；**ROOT 指针 1B 篡改→state=ready、verify ok** |
| cas_missing | **FAIL** | ✓ | ✓ | 节点缺失→missing+`CUI-E-202`；**blob 缺失 verify 仍 ok、entries 仍列出**；写回后复原 |
| checkpoint_bad | **FAIL** | ✓ | ✓ | 中间行损坏→`CUI-E-300`（正向）；**ghost root 静默 ready + revert_enabled=True**；**registry 丢失 seq 2→0、新 ckpt 从 1 重来**；写回 registry 后 head 复原 |
| overflow_semantics | **PASS** | ✓ | ✓ | 真实 reader 循环：溢出 count==0→overflow=0、静默丢 300 条；显式→STALE(rebaseline_required)→FRESH、lag=0 |
| concurrency | **PASS** | ✓ | ✓ | 同/跨进程第二写者 read_only+`CUI-E-216`；takeover_stale 恢复；sqlite 29 成功=29 行、1 次 typed `CUI-E-308` |
| crash_recovery | **PASS** | ✓ | ✓ | 未提交 kill→回滚[1,2]；已提交 kill→[1,2,3]；两次 integrity_check=ok |
| reader_not_ready | **UNDECIDABLE** | ✓ | ✓ | 产品无 `not_ready` 契约（grep 0）；partial 重开 state=ready/entries=5；对照模型 half→拒读/complete→400 行 |

**计数**：PASS 4 / FAIL 3 / UNDECIDABLE 1 / BLOCKED 0；**8/8 判据有区分力（red-only `judge_discriminating`）**、**8/8 器械自检通过**。严格口径 `redfirst_all_non_tautological` = **6/8**：`root_mismatch` / `checkpoint_bad` 的 GREEN 侧因产品本身为红而不成立（这不是判据恒真，而是产品契约违反；两跑制的 RED 侧仍成立）。

> FAIL 的语义：GREEN 不成立 = 产品契约被违反；判据恒真性由 RED 反事实单独证明。三项 FAIL 对应 §5.4 的 F-L5-01/02/04/05，必须在灾难协议落地时销号。

### 13.2 不可测/不可判定

- `reader_not_ready` 产品面 = UNDECIDABLE（无观测面；需 manifest status + reader 闸门落地后重测）。
- 真实 RDCW 缓冲区溢出源属概率时序：已用 fake kernel 驱动**真实 reader 循环** + 真实 FS 观测面取证，不冒充真实溢出实测。
- 冷缓存/断电级持久化、1e6+ 崩溃恢复超出本叶时间墙。
- 测试自身缺陷 3 项（sqlite 跨线程连接、CAS 恢复字节来源、一次资源门 BLOCKED）已修正复跑，未写成产品红。

---

## 14. 工作包 / 顺序 / 验收 / 回退

| WP | 优先级 | 内容 | 依赖 | 验收判据 | 回退 |
|---|---|---|---|---|---|
| **LIFE-01 契约冻结** | P0 | `ChangeRecord` / `AnchorRecord` / `InjectionSegment` + `pending_candidate` schema（s0601 MINOR）；`origin` 字段 | 无 | 合法/非法载荷双通过/双拒绝；同一 fixture 双喂等价 | 版本 pin 旧契约 |
| **LIFE-02 状态机落地** | P0 | 8 态 + 40 迁移白名单 + 不变量 + `status().discovery/lifecycle` | LIFE-01 | 表外迁移拒绝；INITIALIZING≠FRESH；watcher-only 永不 FRESH；QUARANTINED 不进闭合 | feature flag 回旧四值 |
| **LIFE-03 reader not_ready + manifest** | P0 | 5 值片状态 + manifest 原子发布 + `read_shard` 闸门 | LIFE-01 | 半片不冒充完整（红先证）；not_ready 显式；complete_count==count(complete) | 同步首跑（不推荐） |
| **LIFE-04 冷启动/续跑** | P0 | 分片后台 + 字节预算分段 + resume + 双启幂等 | LIFE-02/03 | 1e4 ≤0.5s、1e5 ≤5s、final=unique=N、dup=0、0 次 CUI-E-204 | `legacy(2000)` 仅故障复现 |
| **LIFE-05 灾难检测/重建** | P0 | ROOT/checkpoint/tree 三方比对 + CAS 可达性 + registry→journal 回退 + overflow 显式 | LIFE-02/03 | 销号 F-L5-01/02/04/05/07；重建可断点；不得静默 FRESH | 只读 + QUARANTINED + BLOCKED |
| **LIFE-06 降级 Homura + pending** | P0 | 持久 pending 队列 + 四态 + 幂等/批量/过期；**移除三条直写路径** | LIFE-01 | HD-1..HD-8；非 Homura `.anchors` 写=0 | 保留 pending，不写锚点 |
| **LIFE-07 人工/迁移/净化** | P1 | provenance/origin + id 裁决 + rename 一等 + tombstone/re-path/re-link + purification lease | LIFE-01/03 | A1–A8 红先证；净化零半成品；计数守恒；断点续跑 | 关闭 proposal/净化增量，标 DEGRADED |
| **LIFE-08 对账预算/让路** | P1 | 三重预算 + 限速 + 抢占 + 游标 + 五值状态机 | LIFE-02/03 | 四项让路判据同时成立；预算耗尽 DEGRADED+游标；不 FRESH | 降预算/串行化 |
| **LIFE-09 多写者/分片** | P1 | 单写者 + BEGIN IMMEDIATE/busy_timeout + 只读副本 + 跨片聚合 | LIFE-03 | 无静默丢写；争用显式 busy；integrity=ok；missing_shards 显式 | 仅单进程 |
| **LIFE-10 可观测性** | P1 | status/healthz/桥/注入段版本头 + 事件字段 + 用户文案 | LIFE-02/08 | 状态×指标×文案×注入表全可读；healthz O(1)；字段缺失降级 | 仅日志汇总 |
| **LIFE-11 边界硬化** | P2 | >4KB/符号链接/ADS/UNC/时钟/磁盘满/权限 | LIFE-04/05 | 每条边界有显式状态；不可测标 UNDECIDABLE | 逐项 feature flag |

**关键路径**：LIFE-01 → LIFE-02 → LIFE-03 → LIFE-04/05；LIFE-01 → LIFE-06；LIFE-02/03 → LIFE-07/08/09/10。
**并行**：LIFE-04/05/06 可在 01–03 后并行；LIFE-07/08/09/10 在 02/03 后并行。
**回退点**：每个 WP 验收后为检查点；P0 改动带 feature flag；`public/` 变更必须 s0601。

---

## 15. 需人类裁决（选择题 + 推荐）

> 汇总 L1–L4 开放问题，去重后按影响面排序；**本方案不自行裁决**。

**Q1 · FRESH 是否要求持久变更源？**
- (a) **【推荐】** 要求 `source_kind=persistent`（USN 或持久账本+周期对账+根哈希一致）；watcher-only 恒 DEGRADED。
- (b) 允许「持久账本+周期对账」在无 USN 时算 FRESH。
- (c) 只要根哈希一致就算 FRESH（会放过停机期变更）。

**Q2 · 灾难恢复来源是否分轴？**
- (a) **【推荐】** 分对象两轴（内容/历史 journal→checkpoint→CAS→fs→备份；当前文档真值 fs 第 1）。
- (b) 全局固定 journal→checkpoint→CAS→fs→备份。
- (c) 全局固定 fs→journal→checkpoint→CAS→备份。

**Q3 · 自动恢复边界？**
- (a) **【推荐】** 索引/片/尾部/overflow/崩溃可自动；journal 中段断链、root 重算不等、CAS 内容缺失、checkpoint 全坏 → 人类/备份。
- (b) 所有不一致都自动重建（含硬重置）。
- (c) 所有不一致都停手等人类。

**Q4 · 降级 Homura 时 `task` 直拉是否允许只读咨询？**
- (a) **【推荐】** 一律禁止；只读走 advisory bind_agent 或读 `.anchors` 投影。
- (b) 允许只读咨询（需 `Homura-readonly` 独立配置 + 审计）。
- (c) 允许直拉写（**不推荐，违反状态-权力二分**）。

**Q5 · 现状三条 `.anchors` 直写路径如何处置？**
- (a) **【推荐】** 立即迁移为「只入 pending」，`direct` 模式退役；先加审计断言「非 Homura 写=0」。
- (b) 保留直写但加审计。
- (c) 保留到后续批次（**不推荐，违反 HB-1**）。

**Q6 · provenance 扩展 vs `origin` 字段？**
- (a) **【推荐】** 不扩 `provenance` 枚举，新增独立 `origin ∈ {declared,imported,inferred,legacy,unknown}`。
- (b) 扩 `provenance` 枚举（需 s0601 + validator L-01 适配）。
- (c) 不区分来源（**不推荐**）。

**Q7 · imported 锚点落点？**
- (a) **【推荐】** 导入即 `quarantined(imported)`，必须本仓重声明（新代）才活跃。
- (b) 导入即 archived。
- (c) 导入即可 active（**不推荐，绕过 scope/证据重绑**）。

**Q8 · rename 配对口径？**
- (a) **【推荐】** `content_oid` + size 全同才配；跨卷一对 rename + 非原子标记；case-only 由对账发现。
- (b) 仅 content_oid。
- (c) 用 mtime/size 启发式（**不推荐，误配风险**）。

**Q9 · 净化批上限？**
- (a) **【推荐】** ≤500 文件 / ≤256MB / ≤5min（三重取先到）。
- (b) ≤2000 文件 / ≤1GB / ≤15min。
- (c) 不设上限（**不推荐**）。

**Q10 · 净化期间注入策略？**
- (a) **【推荐】** 按 scope/path 租约局部隔离；注入用 last-good generation；无 last-good 则不注入 + DEGRADED。
- (b) 全局暂停注入。
- (c) 直接用半成品（**不推荐**）。

**Q11 · 对账默认预算档？**
- (a) **【推荐】** 20k files / 64MiB / 15–20s 每片、300s 每轮；1,000 files/s、4MiB/s。
- (b) 50k / 128MiB / 30s。
- (c) 100k / 256MiB / 60s。

**Q12 · 预算耗尽语义？**
- (a) **【推荐】** DEGRADED + coverage=partial + undecided_ranges + 游标续跑。
- (b) 立即 STALE 停注入。
- (c) 同步阻塞直到完成（**不推荐**）。

**Q13 · 多写者策略？**
- (a) **【推荐】** 单写者 + `BEGIN IMMEDIATE`/busy_timeout + 显式 busy；后到者只读。
- (b) 跨进程写队列。
- (c) 乐观版本号为主。

**Q14 · >4KB header 策略？**
- (a) **【推荐】** 读取层阈值 + 运行层降级先落；写入层契约禁止待裁。
- (b) 全量读所有文档（O(bytes)）。
- (c) 契约直接禁止 >4KB（可能排除真实文档）。

**Q15 · `X1-anchor-purification` 命名漂移？**
- (a) **【推荐】** 统一为实际 canonical 名 `anchor-purification`（修正 Homura 提示词引用）。
- (b) 保留两个名字并加别名。
- (c) 忽略（**不推荐，交接会断链**）。

**Q16 · 时钟漂移阈值？**
- (a) **【推荐】** time 型 `valid_until` 带 `max_skew=5min`；超阈标不可判定；对账只比 seq/root。
- (b) 10min。
- (c) 不设阈值，信任墙钟（**不推荐**）。

---

## 16. 风险与回退（总）

| 风险 | 缓解 | 回退 |
|---|---|---|
| 状态机被误用为「坏了也能绿」 | 白名单迁移 + I-1..I-10 + 闭合 preflight 硬拒 | 回旧四值（feature flag） |
| 半片冒充完整 | manifest 5 值 + `not_ready` + 红先证 | 同步首跑（不推荐） |
| 灾难恢复用陈旧 checkpoint 覆盖当前真相 | 分轴来源 + 三方根比对 + fs 优先（当前真值） | 只读 + QUARANTINED |
| 降级路径直写 `.anchors` | P-1 迁移 + 审计断言 | 停用降级写，仅 pending |
| 净化批中断留下半成品 | 原子发布 + 批次上限 + 断点 + 二次校验 | 回滚 base_root + 只重扫受影响 shard |
| 对账拖慢注入/prompt | 三重预算 + 限速 + 抢占 + 四项让路判据 | 降预算/串行化 |
| 多写者静默丢写 | 单写者 + busy/版本号 + `accepted==applied+rejected` | 仅单进程 |
| 1e6/1e7 资源爆炸 | 分片 + 后台 + 资源门（RSS<1GB/avail≥6GB） | 封顶 1e6/1e7 |
| 契约变更影响下游 | s0601 + 版本化 + 消费方 schema 测试 | 版本 pin |

---

## 17. 证据索引 / task_id 台账 / 写面自证

### 17.1 证据索引

| 对象 | 路径 |
|---|---|
| 组级契约 | `test_reports/f37/drift/anchor-discovery/lifecycle/GL_LIFE_GROUP_CONTRACT.md` |
| L1 状态机/冷启动/扳机 | `.../lifecycle/drafts/L1_lifecycle-core.md` |
| L2 灾难/降级 Homura | `.../lifecycle/drafts/L2_disaster-degrade.md` |
| L3 人工/迁移/净化/边界 | `.../lifecycle/drafts/L3_human-purify.md` |
| L4 对账/多写者/可观测 | `.../lifecycle/drafts/L4_reconcile-multi.md` |
| L5 证据摘要 | `.../lifecycle/drafts/L5_evidence-summary.md` |
| L5 证据卷 | `.../lifecycle/evidence/L5_EVIDENCE.md` + `result_matrix.json` + `runs/**` |
| 独立核验 | `.../lifecycle/verify/**` |
| 人类报告 | `.../report_lifecycle/index.html` + `charts/*.png` |

### 17.2 task_id 台账（逐字）

| 叶 | subagent_type | task_id |
|---|---|---|
| L1 | general | `ses_e2d3cfff0ffej5d5rk2w1CgNVm` |
| L2 | general | `ses_e2d3cd139ffecpCANwOCMjPBPk` |
| L3 | general | `ses_e2d3ca07effe0jCWpb2M2gEdx6` |
| L4 | general | `ses_e2d3c72a0ffeMKEDU5oloW8MXS` |
| L5 | general | `ses_e2d3c3b11ffe4cEh05PZaO7cS0` |
| L6 | general | `ses_e2d1f357affe37RtIYqmewB4ma` |
| L7 | general | `ses_e2d1ef127ffeebC25cwGmSJJ36` |

### 17.3 写面自证（本批）

- 已写：`.trae/specs/f37-anchor-discovery/lifecycle-plan.md`、`test_reports/f37/drift/anchor-discovery/lifecycle/**`、`test_reports/f37/drift/anchor-discovery/report_lifecycle/**`。
- 未写：`public/**`、`.eureka/**`、`.anchors/**`、`modules/**`（CUI 只读 import）、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`f37-drift-repair/**`、`f37-homura-s-gun/**`。
- 未跑 dev/live、未重启共享核/桥、未 pip 安装、未弹窗、未启动 Homura's Gun 落地。
