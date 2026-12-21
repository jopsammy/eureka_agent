# L4 · 对账 / 防爆 / 预算 + 集群 / 多写者 + 可观测性（设计草案）

- 日期：2026-11-13
- 角色：**L4 叶**（GL-LIFE 生命周期与鲁棒性架构组 · P1 并行设计叶）
- 性质：**只做设计**。不写产品代码、不改 `public/**`、不触碰 `.eureka/**` / `.anchors/**` / `modules/**`（CUI 仅只读引用）、不启动 Homura's Gun 落地、不跑 dev/live、不重启共享核/桥、不安装依赖、不弹窗。
- 上游（必读已读）：`lifecycle/GL_LIFE_GROUP_CONTRACT.md`；`.trae/specs/f37-anchor-discovery/{spec.md,decision.md,gap-plan.md}`；`gap/GAP_REPORT.md`（§2.1/2.2/2.7、GAP-A1/A2/A3/A4/M1/M2/M3/C4、WP-07/08）
- 实测证据：`gap/wp1_scale/result.json`、`gap/wp6_multi/result.json`、`gap/wp7_cold/result.json`（含独立核验降级口径）
- 下游：GL-LIFE 整合 `lifecycle-plan.md`、L5 故障注入、L7 独立核验、人类裁决
- 状态：**未闭合（设计草案）**。本文所有验收判据均标「待执行时验证」，**不宣称 PASS**。

---

## 0. 强制召回块（逐字保留）与角色声明

> 本节点在执行前必须显式加载/召回 `G0-zero-mask-meta-discipline-ritual`（别名 lelouch / Zero）：先过门（多来源/多文件/多模块、多个独立部分、自建产物结论、需要独立核对），按角色读 `references/`；中层不得亲自包揽全部业务攻坚，必须最大化有效委派；结论必须外置独立核对。**后续每一级委派都必须逐字携带本召回块并继续向下传递；未携带的委派无效；所有节点未召回 = 未执行。**

**召回执行记录**

- 已加载 `G0-zero-mask-meta-discipline-ritual`（本回合首个实质工具结果后过门：多来源 ≥6、多文件、多模块、结论需独立核对 → 命中）。
- 角色：上级链（GL-LIFE 组级契约 §2）已显式指定 **L4 叶**，故按 `references/leaf.md` 执行；**不自行升格为中层**。
- **未向下委派**：本叶唯一写面是单文件 `lifecycle/drafts/L4_reconcile-multi.md`；并行子代理写同一文件会直接撞写面（组级契约 §2 写面隔离硬规则）。且本任务为「单一口径下的设计收束」，拆分会产生多份互相漂移的口径，与组级 §1.4「不得自行改口径」冲突。故本叶自闭合，**委派台账为空**（`task_id` 台账：无）。
- 独立核对：本叶结论不自我认证，交由 **L7 独立核验叶** 与 GL-LIFE 收口复核（组级契约 §0/§4）。

**格式约定**

- `[现状]` = 可查证的代码事实（`file:line`）或已实测证据（`result.json` 字段）；`[建议]` = 设计建议，**尚未实现**。
- 每条设计断言若当前无法机测，显式标 `BLOCKED(reason)` / `UNDECIDABLE(reason)`，不写成「通过」也不写成「空/False」。
- 「四值」沿用组级冻结语义：`FRESH / STALE(rebaseline_required) / DEGRADED / UNKNOWN`；对账调度器另用五值状态机（§3.8），二者**不得混用**。

---

## 1. 范围与非目标

**覆盖（对应组级验收 §4 的第 6/7 条与 WP-07/08）**

1. 后台/同步对账的预算、限速、让路、可中断、断点与降级语义；
2. anti-explosion 硬规则（热路径、无界集合/循环/队列、分页/流式、内存、可分片）；
3. 集群/多写者/跨进程的 7 类场景、能力矩阵、争用决策树、崩溃恢复、静默丢写零容忍、分片写入路由与跨片聚合边界；
4. 状态机指标、事件字段、用户可见文案，与 CUI `healthz/status`、HTM1 注入段版本头、桥 `/healthz` 的连接。

**非目标**

- 不实现任何代码；不修改 `gap/` 证据；不重跑实验；不裁决 `decision.md` 的 OQ-A..R（本文只新增 L4 领域的 OQ-L4-*）。
- 不重定义组级冻结的规模/一致性口径（1e6 硬目标、1e7 best-effort、1e8 本机不可达；单写者 + `BEGIN IMMEDIATE`）。
- 不设计 Homura 降级路径（L2 负责）、冷启动/增量扳机（L1 负责）、人工/净化（L3 负责）；本文只在接口处引用其状态。

---

## 2. 冻结基线与证据口径（本叶不得自行改）

### 2.1 已实测的关键数字（本叶预算推导的依据）

| 事实 | 数值 | 证据 |
|---|---|---|
| 真实语料 D2 基线（10,000 文件 / 5,013 anchors） | 1.87–3.69 s | `gap/GAP_REPORT.md` §2.6 |
| 分片索引构建（1e4 真实 / 4 片） | 0.0441 s；RSS 34.39 MB；storage 1.10 MB | `wp7_cold/result.json` `measurements.shard1e4.*` |
| 分片索引构建（1e5 合成 / 10 片） | 1.1918 s；83,906.7 rows/s；RSS 34.95 MB | `wp7_cold/result.json` `measurements.synth1e5.*` |
| 构建期注入 p95 比 | 1.102×（核验 1.08×）；reader 3,487 次；最长间隔 10.2 ms | `wp7_cold/result.json` `nonblocking.*` |
| 断点续跑 | boundary completed=[0,1,2] → resume from 3；mid partial=500 rows→`not_ready`；final 10,000/unique 10,000/dup 0 | `wp7_cold/result.json` `resume.*` |
| 1e6 构建外推 | 11.92 s | `wp7_cold/result.json` `extrapolations.build_1e6_from_1e5` |
| 热路径（1e7） | query_id 39.0 µs；segment k=100 2.408 ms；Δ100 0.326 ms | `wp1_scale/result.json` §2.1 / 自检 |
| 全扫 vs 索引（1e5） | 159.545 ms vs 0.9497 ms（叶 168×，**核验 78×**） | `wp1_scale/result.json` `red_first.R2_*` + `GAP_REPORT.md` §4 |
| memory 1GB 交叉点 | N ≈ 2,150,991（900MB ≈ 1,886,314） | `wp1_scale/result.json` `extrapolations.memory_crossover_*` |
| 1e7 索引存储 | 2,049.8 MB；1e8 外推 20,497.9 MB | `wp1_scale/result.json` `extrapolations.1e8_storage_mb` |
| 两写者 `BEGIN IMMEDIATE`+busy_timeout | 20/20 成功、final=20、无丢写；争用显式 `database is locked`（busy=1） | `wp6_multi/result.json` `concurrency:b1_*`/`b2_*` |
| naive RMW 对照 | base1=base2=0，双方 success，**final=1（静默丢写）** | `wp6_multi/result.json` `concurrency:b3_*` |
| 崩溃恢复 | 未提交 kill → `integrity_check=ok` + C1_OLD；提交后 kill → C2_NEW 可读 | `wp6_multi/result.json` `recovery:*` |
| 锁降级 | 后到者 `read_only=true`、`held=false`、holder_pid=先到者；`result=null` | `wp6_multi/result.json` `cuilock:*` |
| 纯 Python crc32c | ≈6.3 MB/s | `GAP_REPORT.md` GAP-P5（`core/journal.py:43-49`） |

**独立核验降级（必须随本文一起读）**：wp1 精确倍数（1.87×/168×→1.26×/78×）不作硬判据，只保留「非 O(N)」定性；wp6 中位值样本只存前 500 条，**精确中位降级为「运行中位、证据不足」**；1e7 cold open 2,385 ms 为单跑观测（`UNDECIDABLE`，不作预算依据）；wp7 1e6 以 11.92 s 为准。

### 2.2 现状事实（与本文直接相关的代码面）

| # | 事实 | 证据 |
|---|---|---|
| F1 | runtime 维护 `_dirty: set[str]`、`_dirty_payloads: dict`、`_reverse_deltas: dict`、`_reverse_by_checkpoint: dict` —— **均为无界容器** | `cui/core/runtime.py:284-288` |
| F2 | 水位状态机 `q_event >= q_write >= q_effect`，回退抛 `CUI-E-307` | `cui/core/coverage.py:60-117`；`cui/core/runtime.py:323-324` |
| F3 | `verify()` 对 `targets` **全量循环**（无分页/游标），默认 `paths=None` 时遍历全部 entries | `cui/core/runtime.py:1297-1335`（循环在 `:1314-1327`） |
| F4 | `status()` 已聚合 state/last_seq/last_root/watermarks/lock/in_flight/recovery_in_progress 等，**无对账状态、无 lag、无 pending/quarantine、无重建进度** | `cui/core/runtime.py:1412-1438` |
| F5 | `healthz()` 为 O(1) 健康门（journal_opened/recovery code/root 32B/event_source/workspace），**不承载对账进度** | `cui/core/runtime.py:725-741`、`:684-702` |
| F6 | `_degrade(reason)` 只在 state 变更时追加 reason，`_require_ready` 在 degraded 时拒绝动作（`CUI-E-506`） | `cui/core/runtime.py:743-751`、`:753-766` |
| F7 | 单写者租约：`O_CREAT|O_EXCL` 抢锁；holder pid 死亡且 lock mtime > `2*lease_ttl_ms` 才 takeover；否则后到者 `read_only=true` | `cui/lock.py:165-228`（`92:182` 阈值） |
| F8 | 后到者未缓存 `AcquireResult`：`status().result` 为 `null`，`lock_held` 原因不可读 | `cui/lock.py:247-271`、`:386-397`；实测 `wp6_multi` `cuilock.*.lock_status.result=null` |
| F9 | CUI sqlite：`WAL` + `synchronous=FULL`；`append_journal` 每对象 `SELECT last_seq/offset` + 逐对象 commit；CAS `put` 同 | `cui/adapters/sqlite/storage.py:106-107`、`:169-179`、`:181-222`、`:326-357` |
| F10 | checkpoint 发布校验 coverage ∈ {complete,partial,undecidable}，发布后 `fsync_journal` | `cui/core/checkpoint.py:188-314`（`:203-204`、`:340-344`） |
| F11 | 恢复：`attach()` 先从 journal 重放 op.started/finished 与 reverse deltas，再判健康门；`recover()` 仅从 degraded 回 attaching→ready | `cui/core/runtime.py:607-641`、`:643-649` |
| F12 | `verify()` 成功后 `advance_effect(seq)`；失败不推进（无副作用） | `cui/core/runtime.py:1327-1328` |
| F13 | 发现现状仍为逐 scope `os.walk` + 只收 `.md` + cap=64 + 逐文件解析（对账的输入侧） | `modules/模块0_核适配层/u0_hsg_signal.py:389-432`（组级契约 §1.2） |
| F14 | HTM1 索引当前 `apply_changes` 为纯 UPDATE、无版本号、无写锁 | `exp3/adapters/htm1.py:293-352`（`GAP_REPORT.md` GAP-M1） |

---

## 3. A · 对账 / 防爆 / 预算协议

### 3.1 对账分层：哪些同步、哪些后台

**同步面（允许进入 prompt / 注入路径）只做 O(1) + O(S) 元数据判定，不读文件、不扫表：**

| 同步检查 | 成本 | 现状支撑 | 失败语义 |
|---|---|---|---|
| `q_event/q_write/q_effect` 水位比对 | O(1) | F2 | 不回退；不一致 → 不 FRESH |
| `root_hash` 与持久 root 比对 | O(1) | F5 / F10 | 不一致 → `STALE(rebaseline_required)` |
| 分片 manifest 状态计数（complete/pending/partial） | O(S)，**S 硬上限 256** | wp7 `statuses[]` | 任一非 complete → `DEGRADED` + `not_ready` |
| pending / quarantine 计数（计数器读取，非扫表） | O(1) | `[建议]` 新增计数器 | 计数缺失 → `UNKNOWN`（不猜 0） |
| 注入段版本头与水位比对 | O(k)（k 为本次注入条目数） | gap-plan §1 `InjectionSegment` | 版本头落后 → 注入段标「可能过期」 |

**后台面（只能在基线/重建/对账窗口）：** 文件枚举、逐文件 D2 探针、全量 anchor 对账、跨投影水位差分摊、`verify()` 全量路径比对（F3）、MMR/root 重算。**不得进入热路径**（组级 §1.4-4；GAP-A2）。

**同步部分的最大预算（`[建议]`）**：`p95 ≤ 20 ms`、`0` 次文件读取、`0` 次全表扫描、`S ≤ 256`、注入段 `k ≤ 500`。超预算 → **立即返回降级四值**，不等待、不补扫。

### 3.2 后台对账预算：文件 / 字节 / 时间三重上限

**默认档（`[建议]` 保守档，作为冻结默认值候选）**

| 维度 | 单片（slice）上限 | 整轮（round）上限 | 数值依据 |
|---|---|---|---|
| 文件数 | **20,000 files/片** | 不设总量（按轮预算截断） | 真实 D2 实测 10,000 文件 1.87–3.69 s；20,000 ≈ 3.7–7.4 s，对 15 s 软墙留 ≥2× 余量 |
| 字节数 | **64 MiB/片** | 不设总量 | 纯 Python crc32c ≈6.3 MB/s（GAP-P5）→ 64 MiB ≈10.2 s，与 15 s 软墙相容 |
| 时间 | **软墙 15 s / 硬墙 20 s** | **300 s/轮**（§4.16 硬上限） | 单片硬墙 < §4.13 单案 120 s；整轮对齐 §4.16「单次测试 ≤5 min」；到点即 `BUDGET_EXHAUSTED` 并保留游标 |

**三上限的取值规则**：任一维度先到即 **slice 结束**（不是三者都要打满）；slice 结束后统一落一次进度（§3.4）。

**为什么不用「按文件数固定 chunk」**：`BASELINE_CHUNK=2000` 按文件数分段在 2 KB/条时产生 ≈4 MB 单帧，必然触发 `CUI-E-204`（GAP-C1 / GAP-WP7-03）。**预算必须按字节 + 时间双约束，文件数只作辅助上限。**

**1e6 的诚实边界**：按 1.87–3.69 s/10k 线性外推，1e6 真实文件对账 ≈187–369 s；**可能跨 2 轮**（300 s/轮）。不得宣称「1e6 单轮必然完成」；只能宣称「可分片、可续跑、不阻塞注入」。

### 3.3 限速与低优先级（让路给 prompt / 注入）

| 控制项 | 默认值（`[建议]`） | 依据 / 机制 |
|---|---|---|
| 文件速率 | **1,000 files/s**（可调 500–2,000） | 真实语料枚举+D2 实测约 1,540 files/s（10,000/6.49 s 语料枚举；D2 另计），取 0.65× 作稳态上限 |
| 字节速率 | **4 MiB/s**（可调 2–8） | 0.63× 纯 Python crc32c 6.3 MB/s，留哈希与 IO 余量 |
| 令牌桶 | 容量 = 1 s 配额；空桶即 sleep，**禁止忙等** | 防突发；sleep 可被取消令牌打断 |
| 让路触发 | ① 注入/prompt 在飞；② checkpoint 发布在飞；③ 距上次人类输入 < 2 s；④ 系统 avail < 6,144 MB 或本进程 RSS > 1 GB | ①–③ 对齐「不阻塞用户」；④ 对齐 §4.16 资源门 |
| 让路动作 | 立即停在**抢占点**，sleep 200 ms 后重查；不释放已获得的持锁 | 抢占点 = 每 64 files 或每 4 MiB 或每 1 s，三者先到 |
| 抢占延迟目标 | **p95 ≤ 50 ms，max ≤ 200 ms** | 注入 p95 实测 0.48 ms（空闲）/0.53 ms（并发），50 ms 远大于必要裕度，可机判 |
| 自适应降速 | 若注入 p95 比 > 2× 空闲 → 速率减半；连续 3 片仍 > 2× → 暂停本轮并标 `DEGRADED` | 反向保护：对账不得把注入拖入长尾 |

**平台低优先级（`[建议]`，当前 `UNDECIDABLE`）**：Windows 可尝试 `THREAD_MODE_BACKGROUND_BEGIN` / 低 IO 优先级；**本机未做过该 API 的效果实测**，故任何「已降低 CPU/IO 优先级」的声明在 L5 取证前一律 `UNDECIDABLE`；只允许以「限速 + 抢占点」作为可机判的让路证据。

### 3.4 可中断与断点（watermark / 游标）

**游标结构（`[建议]`，落盘原子发布）**

```json
{
  "schema": "cui.reconcile.cursor/1",
  "round_id": "uuid",
  "shard_id": 3,
  "scope": "…",
  "from_path": "…",
  "last_path": "…",
  "last_seq": 123456,
  "q_event": 123456,
  "q_write": 123400,
  "q_effect": 123300,
  "budget_consumed": {"files": 20000, "bytes": 67108864, "wall_ms": 15234},
  "undecided_ranges": [{"shard": 3, "from_path": "…", "to_path": "…"}],
  "fsync": true
}
```

- **原子发布**：写 `.tmp` → `fsync` → `rename`（与 wp7 `manifest` 同工艺，GAP-C3/GAP-C4）。
- **中断点**：取消令牌（shutdown / preempt / 人类 prompt）在抢占点检查；中断前**必须**先落游标，再退出。
- **恢复点**：从 `last_path` 之后继续；同一 shard 内允许最多重做 **1 片**（≤20,000 files）以保证幂等（重复处理靠 `(path, content_oid)` / `anchor_id` 去重）。
- **watermark 传播**：对账只**推进** `q_effect`（F12 现状即如此），从不回退；回退尝试抛 `CUI-E-307`（F2）。对账游标与水位**分开存**：游标是「工作进度」，水位是「已确认覆盖」，不得互相冒充。

### 3.5 anti-explosion 硬规则（七条，全部可机判）

| # | 规则 | 现状缺口 | 机判方式（`[建议]`） |
|---|---|---|---|
| E1 | **热路径禁止 O(N)**：只允许 `anchor_id` / `path` 索引点查、`k` 上限注入段 | 全扫 159.5 ms @1e5（GAP-A2） | `EXPLAIN` 断言 `SEARCH … USING INDEX`（wp1 `R5` 已有范式）；全扫/索引比 > 5 两跑 |
| E2 | **注入段 `k` 硬上限 500** | 现状无上限 | 请求 `k > 500` → 拒绝并返回 `k_truncated`，不得静默截断后当完整 |
| E3 | **禁止无界集合**：`_dirty` / `_dirty_payloads` / `_reverse_*`（F1）必须有上限与溢出策略 | F1 全无界 | 达到上限 → 置 `overflow=true`、`coverage=partial`、触发 rebaseline；**禁止静默丢弃** |
| E4 | **禁止无界循环/队列**：枚举、`verify()`（F3）、reconcile 主循环均需游标/分页 | F3 全量循环 | 单次调用处理条目 ≤ 上限；返回 `has_more=true` + 游标 |
| E5 | **分页/流式**：文件读取 ≤4 KB 头探针，命中才续读；reverse 分段 256 KB、流式 undo | GAP-D2/GAP-P2 | 单次驻留 payload ≤ 256 KB；读回 N/N |
| E6 | **内存上限**：本进程 RSS < 1 GB；系统 avail ≥ 6,144 MB；memory 索引只作 ≤1e5 LRU | memory 1GB 交叉点 2.15e6（GAP-A1） | 适配器 `--rss-limit-mb 1024` / `--avail-floor-mb 6144`；超限 `BLOCKED(resource)` |
| E7 | **单次对账可拆分**：按 shard × scope 分片，每片独立 manifest + 游标 + 原子发布 | GAP-C2/C3/C4 | 任一片 `partial` → reader `not_ready`（wp7 已证） |

### 3.6 四值降级而非等待（预算耗尽 / 被中断 / 失败）

**硬规则：不得把「没跑完 / 被中断 / 超时」表达成空列表、`False`、`0 条` 或 `FRESH`。**

| 情形 | 调度器状态（§3.8） | 发现四值 | 必须返回的字段 | 续跑方式 |
|---|---|---|---|---|
| 片文件/字节/时间到限 | `BUDGET_EXHAUSTED`（片级则先记录再继续下一片；轮级则停轮） | `DEGRADED` | `coverage=partial`、`undecided_ranges[]`、`cursor`、`reason=budget_exhausted` | 下一窗口 / 下一轮从游标续跑 |
| 人类 prompt / 注入抢占 | `PAUSED` | `DEGRADED` | 同上 + `reason=preempted`、`pause_ms` | 空闲后自动 resume |
| 进程退出 / kill | `PAUSED`（持久化后） | `DEGRADED` | 游标已 fsync；重启读游标 | 重启后 resume（**不得**从 IDLE 假装干净） |
| 单次异常（IO/解析/锁） | `FAILED` | `DEGRADED`（连续 3 次） | `error_code`、`consecutive_failures`、`last_error_at` | 退避重试：1 s → 5 s → 30 s → 封顶 300 s |
| 完整性/计数不一致 | `FAILED` + 隔离 | `DEGRADED` / `UNKNOWN` | `quarantine[]`、期望值/实际值 | 人工或自动重建（L2 路径） |
| 无任何变更源 | 不启动对账 | `UNKNOWN` | `reason=no_source` | 考 watcher/USN（GAP-S6 `BLOCKED`） |

**「确认空」与「不可判定」的区分（强制）**：

- `确认空` = 完成覆盖且计数为 0，可与 `FRESH` 同现；
- `不可判定` = 覆盖未完成 / 中断 / 超时 → 必须带 `undecided_ranges`；产品四值用 `DEGRADED/UNKNOWN`，**探针级**结论才写 `UNDECIDABLE`。

### 3.7 如何观测「对账是否让路」

**必须落盘的计数器（`[建议]`，单行 JSON，按片聚合，禁止逐文件日志）**

| 指标 | 语义 | 机判 |
|---|---|---|
| `reconcile_slices_total` | 完成的片数 | 单调递增 |
| `reconcile_files_total` / `bytes_total` | 已处理量 | 与游标一致 |
| `preempt_count` / `preempt_latency_ms{p50,p95,max}` | 抢占次数与延迟 | `p95 ≤ 50 ms`、`max ≤ 200 ms` |
| `pause_total_ms` / `pause_reasons{}` | 让路总时长与原因 | 原因分布可解释 |
| `injection_p95_idle_ms` / `injection_p95_during_ms` | 注入 p95（空闲/对账期） | 比值 `≤ 2.0`（wp7 实测 1.102） |
| `slice_wall_ms` / `slice_files` / `slice_bytes` | 每片实际消耗 | 不得超过 §3.2 上限 |
| `budget_exhausted_count` | 预算耗尽次数 | 与 `BUDGET_EXHAUSTED` 状态一致 |
| `undecided_ranges_count` | 未覆盖区间数 | `>0` ⇒ 不得 FRESH |

**「让路成立」的机器判据**：`preempt_latency_p95 ≤ 50 ms` **且** `injection_p95_during/ idle ≤ 2.0` **且** `slice_wall ≤ 20 s` **且** `RSS < 1 GB`。四项同时成立才可声明「不阻塞用户 prompt / 工程进度」；缺一项 → `UNDECIDABLE`（器械/前置不足），不得报绿。

### 3.8 对账预算状态机（五值）

```
                 start_round / resume
   ┌────────┐  ───────────────────────▶  ┌─────────┐
   │  IDLE  │                              │ RUNNING │
   └────────┘  ◀───────────────────────  └─────────┘
       ▲          round_complete            │  │  │
       │                                     │  │  └── round_budget_hit ──▶ ┌──────────────────┐
       │                                     │  │                            │ BUDGET_EXHAUSTED │
       │          next_window / resume       │  │                            └──────────────────┘
       │                                     │  └── error ────────────────▶ ┌────────┐
       │                                     │                              │ FAILED │
       │        retry(backoff)               │                              └────────┘
       │                                     └── preempt/shutdown ─────────▶ ┌────────┐
       │                                                                     │ PAUSED │
       └──────────────────────────────────────────────────────────────────── └────────┘
```

**迁移表（无未定义迁移；所有迁移必须落 `last_transition_at` + `transition_reason`）**

| From | To | 触发 | 副作用 |
|---|---|---|---|
| IDLE | RUNNING | 窗口到达 / 人工触发 | 生成 `round_id`，读游标（若有） |
| RUNNING | IDLE | 本轮全部 shard `complete` 且预算未耗尽 | 清游标，写 `round_complete` |
| RUNNING | PAUSED | 抢占（prompt/注入/checkpoint 发布）、shutdown | 落游标（fsync）、记 `pause_reason` |
| PAUSED | RUNNING | 空闲 / 重启后 resume | 从游标续跑；允许 ≤1 片重做 |
| RUNNING | BUDGET_EXHAUSTED | `round_wall ≥ 300 s`（或片级预算连续打满） | 落游标 + `undecided_ranges`，四值降 `DEGRADED` |
| BUDGET_EXHAUSTED | RUNNING | 下一窗口 | 续跑，不改 `round_id`（可新建轮次但保留来源） |
| RUNNING / PAUSED | FAILED | 未捕获异常 / IO / 锁超时 | 记 `error_code`、`consecutive_failures`；四值降 |
| FAILED | RUNNING | 退避到期重试（1/5/30/300 s） | 同一游标；`consecutive_failures` 保留 |
| BUDGET_EXHAUSTED / FAILED | IDLE | 人工重置（显式动作） | 必须留痕；**不得自动静默重置** |
| PAUSED（持久化） | PAUSED | 进程重启 | 读游标；**不得**从 IDLE 开始 |

**数值化验收（`[建议]`，待执行时验证；本叶 `NOT_RUN`）**

1. `IDLE`：`reconcile.state=="IDLE"` 且 `cursor==null`；对账期无 slice 事件。
2. `RUNNING`：任一片 `files ≤ 20,000`、`bytes ≤ 64 MiB`、`wall ≤ 20 s`；`preempt_latency_p95 ≤ 50 ms`；`injection_ratio ≤ 2.0`。
3. `PAUSED`：游标可读回且 `fsync=true`；resume 后重复文件数 `≤ 20,000`（或边界 0）；`not_ready` 片仍返回 `not_ready`。
4. `BUDGET_EXHAUSTED`：`round_wall ≤ 300 s + ε`；`undecided_ranges` 非空；发现四值 `≠ FRESH`。
5. `FAILED`：`error_code` 非空；`consecutive_failures` 正确递增；退避间隔符合 1/5/30/300 s；期间 `≠ FRESH`。
6. 反例（红先证）：把「预算耗尽」断言成 `FRESH` 或 `items==[]` 必须 `AssertionError`；把 `PAUSED` 断言成 `IDLE` 必须 `AssertionError`。

---

## 4. B · 集群 / 多写者 / 跨进程协议

### 4.1 写者/读者能力矩阵

| 角色 | 读内容 | 写内容/CAS | 写 anchor 索引 | 写 shard manifest | 发布 checkpoint | 生成注入段 | 争用时表达 |
|---|---|---|---|---|---|---|---|
| **主写者**（worktree lease holder） | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `acquired` |
| **后到实例**（`read_only=true`，F7） | ✅ | ❌ | ❌ | ❌ | ❌ | ✅（读） | `read_only=true` + **原因可读**（本文要求补 F8） |
| **只读副本**（replica） | ✅ | ❌ | ❌（只读副本索引） | ❌ | ❌ | ✅（标注副本） | `replica_lag` |
| **分片构建 worker** | ✅ | ❌ | ✅（仅本片） | ✅（仅本片） | ❌（交主写者汇聚） | ❌ | `busy`（片级） |
| **HTM1 索引写者** | ✅ | ❌（内容真值归 CUI） | ✅ | ❌ | ❌ | ✅ | `version_conflict` / `busy` |
| **桥对账器** | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | `read_only` + 水位差 |

**硬边界（`[建议]`）**：内容/版本/回滚只归 CUI；anchor 元数据/查询/注入只归 HTM1；桥只做映射与水位对账，不做语义裁决（gap-plan §1.1 已冻结，本文不重开）。

### 4.2 争用决策树

```
请求写入
├─ 本进程是否持有 worktree lease？(F7)
│  ├─ 否
│  │  ├─ lock.status.held == true 且 holder pid 存活
│  │  │  ├─ holder 正在 recovery？(runtime.py:1202-1211)
│  │  │  │  ├─ 是 → 观测并退避（不偷锁）；返回 read_only + reason=recovery_in_progress
│  │  │  │  └─ 否 → 返回 read_only + reason=lock_held（本文要求 F8 修复后必须可读）
│  │  │  └─ 写入需求 → 走 §4.3 场景 5（不本地写、不暂存冒充成功）
│  │  └─ holder pid 已死 且 lock mtime > 2×lease_ttl (lock.py:182)
│  │     ├─ takeover 成功 → 继续
│  │     └─ takeover_race_lost → 返回 read_only + reason=takeover_race_lost（重试有上限）
│  └─ 是 → 继续
├─ 目标是内容/CAS？
│  ├─ 是 → 单写者路径（进程内 `_write_mutex`）+ 批量提交；跨进程靠 lease 串行
│  └─ 否 → 目标是 anchor 索引？
│     ├─ 是 → `BEGIN IMMEDIATE` + `busy_timeout`（或 `WHERE version=?`）
│     │  ├─ 成功 → commit；写 audit（含 seq/version）
│     │  ├─ `database is locked` → 显式 busy + 退避（≤3 次，指数 20/50/100 ms）
│     │  └─ version 冲突（rowcount==0）→ 重读 → 重试 ≤3 → 仍失败 → 显式 conflict
│     └─ 否（manifest/游标）→ 只允许本片 owner 写；非 owner → 拒绝 `not_owner`
└─ 幂等键已存在？
   ├─ 同 payload → 返回既有结果（idempotent=true）(storage.py:188-204)
   └─ 异 payload → `CUI-E-303`（禁止覆盖）
```

### 4.3 七场景 × 七字段

> 每场景固定七字段：**状态 / 触发 / 机制 / 用户可见行为 / 恢复 / 验收 / 回退**。
> 每场景先给 `[现状]`（代码/实测），再给 `[建议]`。

#### 场景 1 · 单写者 + busy/lock

- **[现状]** `WriteLock` 用 `O_CREAT|O_EXCL` 抢锁（`lock.py:165-228`）；进程内 `_REGISTRY` 阻止同进程第二实例（`lock.py:120-124`）；runtime 写方法串行于 `_write_mutex`（`runtime.py:302`）；`_require_writable` 在未持锁时抛 `CUI-E-216`（`runtime.py:768-775`）。
- **状态**：单写者持有 / 未持有（只读）。
- **触发**：任意 `ingest` / `checkpoint publish` / `rollback` / `record_residual` / `put_settings`。
- **机制**：进程内 RLock + 跨进程文件 lease（`lease_ttl_ms` 默认 30,000，`lock.py:138`）；lease 续租 `renew()`（`lock.py:274-298`）。
- **用户可见行为**：主写者正常；后到实例显示「本工作区由另一实例写入中，当前为只读」。
- **恢复**：holder 崩溃 → pid 死亡 + mtime > 2×TTL → takeover（`takeover_stale`）；不偷活锁。
- **验收**（`[建议]`）：`held=true` 时 `write_locked=false`；`held=false` 时任何写调用抛 `CUI-E-216`；抢锁 `busy` 有显式原因；takeover 竞态失败返回 `takeover_race_lost`。
- **回退**：仅单进程（`lock` 注入为 `None`）→ 退化为进程内串行；不得宣称跨进程安全。

#### 场景 2 · 只读副本

- **[现状]** CUI sqlite 支持 `read_only` 打开（`storage.py:101-103` `mode=ro` + `query_only=ON`）；runtime `read_only` 标志使 `write_locked=true`（`runtime.py:327-339`）；`verify()` / `status()` 可读。
- **状态**：副本（只读）、可能落后（`replica_lag`）。
- **触发**：第二实例 / 分析工具 / 报告侧只读访问。
- **机制**：SQLite `mode=ro`；WAL 允许多读一写（wp6：两进程读 + 一写，`busy=0`，未提交不脏读）。
- **用户可见行为**：界面标「只读副本 · 可能滞后 N 秒」；写入入口置灰并给出原因。
- **恢复**：复制/重开以获取新 WAL 快照；不得在副本上「就地修复」。
- **验收**：读侧 `busy=0`；未提交数据不可见（wp6 `r1_no_dirty_read` RED/GREEN）；副本写调用 100% 被拒。
- **回退**：WAL 不可用时退回「只读快照文件」，并显式标 `UNDECIDABLE(lag)`。

#### 场景 3 · watermark 传播

- **[现状]** `WatermarkState` 保证 `q_event >= q_write >= q_effect`，回退抛 `CUI-E-307`（`coverage.py:60-117`）；`verify()` 成功推进 `q_effect`（`runtime.py:1327-1328`）；`status()` 暴露 `q_event/q_write/q_effect/sources`（`runtime.py:1421-1424`）；checkpoint 记录 `coverage`（`checkpoint.py:188-314`）；但 **CUI 与 HTM1 双投影无水位对账**（GAP-D5）。
- **状态**：水位一致 / 落后 / 不可判定。
- **触发**：每次 ingest / verify / checkpoint 发布 / HTM1 应用变更。
- **机制（`[建议]`）**：HTM1 持久记录 `last_cui_seq` + `last_root`；注入段版本头携带 `{q_event,q_write,q_effect,root}`；桥对账器只比对、不推进。传播路径 = 主写者发布 → 桥/HTM1 读取 → 注入段版本头。**禁止**反向推进 CUI 水位。
- **用户可见行为**：一致时无提示；落后时信号卡显示「锚点索引落后于内容版本（差 N 条），结果可能不含最新变更」。
- **恢复**：按水位差重放 Δ；超出保留窗口 → `STALE(rebaseline_required)`。
- **验收**：注入段 `watermark.q_event == CUI.status.last_seq`（或显式 `lag>0` 标注）；回退尝试必须抛 `CUI-E-307`（红先证）；双投影水位差可机判为 0 或显式 lag。
- **回退**：水位不可读 → `UNKNOWN`，注入段标「不可信」，不得参与闭合判定。

#### 场景 4 · 跨进程恢复

- **[现状]** `attach()` 先从 journal 重放 `op.started/finished` 与 reverse deltas（`runtime.py:607-627`），恢复后判健康门；`recover()` 仅允许 degraded→attaching→ready（`runtime.py:643-649`）；wp6 实测：事务中 kill → `integrity_check=ok` + 回滚 C1_OLD；提交后 kill → C2_NEW 可读。
- **状态**：`init / attaching / ready / degraded / draining / stopped`（`runtime.py:276`、`:607-681`）。
- **触发**：进程启动、崩溃后重启、租约接管。
- **机制**：journal 为单一真相源（`attach` 重放）；lock 文件残留按 mtime+pid 判 stale；`op.started` 无 `op.finished` → `abandoned_ops`（`runtime.py:346-347`）。
- **用户可见行为**：恢复中显示「正在恢复上次未完成操作」；恢复失败显示「内容库需要重建，请稍候」。
- **恢复**：`recover()` + 完整性校验（§4.4）；未完成 op 标 abandoned，不重放副作用。
- **验收**：kill 后 `integrity_check=ok`；未提交不可见、已提交不丢；`recovery_in_progress` 对他人可观测（`runtime.py:1202-1211`）。
- **回退**：journal 损坏（`CUI-E-300..303`）→ `degraded`，禁止 ready；走 L2 重建。

#### 场景 5 · 锁降级（后到者 read_only）

- **[现状]** 后到者 `AcquireResult(acquired=False, read_only=True, reason="lock_held", holder_pid=..., holder_instance=...)`（`lock.py:211-218`）；实测 `read_only=true`、`held=false`、`holder_pid=先到者`；**但 `lock_status().result == null`**（F8 / GAP-M3），降级原因不可读。
- **状态**：`read_only`（显式降级）。
- **触发**：第二实例启动且 holder 存活；或同进程第二实例（`lock_held_in_process`）。
- **机制**：不偷活锁（`pid_alive` + mtime 双条件）；降级后所有写调用在 `_require_writable` 被拒（`CUI-E-216`）。
- **用户可见行为**：「另一实例正在写入，当前为只读模式」+ 持有者 pid/实例（可选展示）。
- **恢复**：holder 释放或接管成功后自动升级（需重新 acquire，不得原地改标志）。
- **验收**：`read_only=true` 且写调用 100% 拒绝；`lock_status().result.reason ∈ {lock_held, lock_held_in_process, takeover_race_lost}` 可读（修复 F8 后）；`holder_pid` 与先到者一致（不偷锁）。
- **回退**：若无法暴露原因 → `UNDECIDABLE(reason_not_exposed)`，但仍必须 `read_only=true`（安全侧）。

#### 场景 6 · 写冲突（乐观版本号 / `BEGIN IMMEDIATE`）

- **[现状]** 两写者 `BEGIN IMMEDIATE` + `busy_timeout`：20/20 成功、final=20、无丢写；争用显式 `database is locked`（wp6 `b1/b2`）。naive RMW 对照：双方 success 但 final=1（**静默丢写**，wp6 `b3`）。HTM1 `apply_changes` 纯 UPDATE 无版本（F14 / GAP-M1）。
- **状态**：无冲突 / 显式 busy / 版本冲突 / 拒绝。
- **触发**：跨进程或跨线程同时写同一行 / 同一 anchor。
- **机制（`[建议]`）**：写入统一 `BEGIN IMMEDIATE` + `busy_timeout`（默认 5,000 ms，退避上限 3 次）；或乐观版本号 `WHERE version=?`，`rowcount==0` 即冲突；**禁止** naive RMW（跨事务读后写）。
- **用户可见行为**：冲突可重试时静默重试（≤3）；超限显示「索引正忙，已保留你的操作，请重试」——不谎报成功。
- **恢复**：冲突 → 重读 → 重试；持续冲突 → 显式失败 + `consecutive_conflicts`。
- **验收**：两写者 20/20 或显式 busy，`final==20`；naive RMW 反例必须被红先证（`final==10` 期望失败）；冲突不得产生「双方成功但只落一次」。
- **回退**：退回单进程（`仅单进程`，`gap-plan` WP-07 回退口径）。

#### 场景 7 · 幂等（重复事件 / 重复提交）

- **[现状]** sqlite `append_journal` 用 `idem` 键查重：同 payload 返回既有 `JournalAppend(idempotent=True)`；异 payload 抛 `CUI-E-303`（`storage.py:188-204`）；`_append_op` 以 `f"{kind}:{op_id}"` 作 `idempotency_key`（`runtime.py:385`）。
- **状态**：首次 / 重复（同 payload）/ 冲突（异 payload）。
- **触发**：事件重放、客户端重试、恢复重放、断点重做。
- **机制**：`(idempotency_key, fingerprint)` 唯一；anchor 索引侧以 `(anchor_id, content_oid, generation)` 去重；注入段以 `anchor_id` 去重（gap-plan OQ-N1）。
- **用户可见行为**：重复提交不报错、不重复计入；异 payload 报「重复键但内容不同」并拒绝。
- **恢复**：重复事件直接返回既有 seq/offset；冲突需人工/上游修正键。
- **验收**：同 fixture 双喂 → 结果等价且只落一次（`idempotent=true`）；异 payload → `CUI-E-303`；断点续跑 `dup=0`（wp7 实测 10,000/10,000）。
- **回退**：幂等键不可用时 → 退化为「单写者串行 + 内容寻址去重」，并显式标 `DEGRADED`。

### 4.4 kill / 崩溃后的恢复与 integrity 校验

**恢复顺序（`[建议]`，与 F11 现状对齐）**

1. 读 lock：holder pid 存活 → 只读；死亡且 mtime > 2×TTL → takeover（`lock.py:177-210`）。
2. 打开 journal → 重放 `op.started/finished`（无 finished 的 op 入 `abandoned_ops`）→ 重放 reverse deltas（`runtime.py:607-627`）。
3. 健康门：journal recovery code、root 32B、event source 连接、workspace id（`runtime.py:684-702`）。
4. **integrity 校验**：sqlite `PRAGMA integrity_check`；计数校验（journal records vs manifest rows vs 索引 rows）；root hash 校验。
5. 任一失败 → `degraded`（禁止 ready）；不得静默 FRESH。
6. 校验通过后，恢复对账游标（§3.4），状态 `PAUSED`（非 IDLE）。

**零容忍：静默丢写**

- 判据：`accepted_writes == applied_writes + explicitly_rejected_writes`（按 slice/事务窗口对账）。
- 现状反例：naive RMW `final=1`（wp6 `b3`），双方 `success=true` → **必须被红先证为失败**。
- 强制：每次写返回必须携带 `{seq, version|None, idempotent}`；audit 落 `write_ack`；对账不一致 → `FAILED` + `quarantine[]` + 用户可见。
- 禁止路径：不得用「best-effort 覆盖」或「后写胜出」掩盖冲突。

### 4.5 多进程 / 多分片写入路由与跨片聚合边界

**路由（`[建议]`）**

| 对象 | 路由键 | 说明 |
|---|---|---|
| 内容 / CAS | `hash(normalized_path) % S_content` | 每片一个 SQLite 文件（WAL）+ 单写者 |
| anchor 索引 | `hash(anchor_id) % S_anchor` | 每片 ≤1e6–2e6 行（GAP-A3/A4） |
| 范围诊断 | `scope → shard 范围表` | roaring 位图在片内 |
| manifest / 游标 | 片内单一 owner | 非 owner 拒绝写 `not_owner` |
| 全局 root / 水位 | 协调者（主写者） | 等所有片 `complete` + fsync 后发布 |

**跨片聚合边界（硬）**

- **允许**：scatter-gather，扇出 `≤ S`（S ≤ 256），每次返回 `{items, partial, missing_shards[]}`；合并排序有 `k` 上限。
- **禁止**：跨片事务；无界 `IN` 列表；假设所有片都存在；静默把缺失片当空。
- **全局新鲜度**：`all(shard.status==complete) && all(watermark equal) && global_root match` 才可 `FRESH`；否则 `DEGRADED` + `missing_shards`。
- **全局 root**：对每片 root 做 MMR（O(log S) 追加/证明）；不得对全量 anchor 重算 root。
- **1e7/1e8**：1e7 需 80 片（125k 行/片，`wp1` `extrapolations.1e7_shard_requirement`）；1e8 只允许外推/外部语料（`BLOCKED(physical)`）。

---

## 5. C · 可观测性

### 5.1 现状事实

- `status()` 已有：`state / last_seq / last_root / last_coverage / generation / q_* / sources / dirty / capabilities / revert_enabled / reasons / journal / watermarks / read_only / write_locked / lock / in_flight / recovery_in_progress`（`runtime.py:1412-1438`）。
- **缺**：对账状态、lag、pending、quarantine、rebuild 进度、preempt/pause 指标、last_transition_at/transition_reason（F4）。
- `healthz()` 为 O(1) 健康门（F5）；桥 `/healthz` 已有 `bridgeCounters`（add-only，AGENTS §4.15）；HTM1 注入段契约草案含 `{version, generated_at, items[], watermark}`（gap-plan §1）。
- 账号/事件：`_safe_telemetry` 仅发 `runtime_degraded` 等事件（`runtime.py:750-751`、`:1466-1472`），**无片级/预算级字段**。

### 5.2 状态机指标（`[建议]`，全部进 `status().reconcile` 块）

| 指标 | 类型 | 语义 | 来源 | 机判 |
|---|---|---|---|---|
| `reconcile.state` | enum | IDLE/RUNNING/PAUSED/BUDGET_EXHAUSTED/FAILED | §3.8 | 取值合法；无未定义迁移 |
| `reconcile.round_id` | str/null | 当前轮次 | 调度器 | RUNNING 时非空 |
| `reconcile.last_transition_at` | ISO8601 | 上次迁移时间 | 调度器 | 与事件一致 |
| `reconcile.transition_reason` | enum | start/round_complete/preempt/shutdown/budget/error/retry/reset | 调度器 | 非空 |
| `reconcile.coverage` | enum | complete/partial/undecidable | `classify_coverage`（F2） | partial ⇒ ≠ FRESH |
| `reconcile.cursor` | obj/null | §3.4 游标 | 磁盘 | PAUSED/BUDGET_EXHAUSTED 时非空 |
| `reconcile.budget_consumed` | obj | files/bytes/wall_ms | 调度器 | ≤ 上限 |
| `reconcile.undecided_ranges[]` | list | 未覆盖区间 | 调度器 | `>0` ⇒ 不得 FRESH |
| `discovery.freshness` | enum | FRESH/STALE/DEGRADED/UNKNOWN | 四值判定 | 与 coverage 一致 |
| `discovery.root_hash` | str/null | 全局 root | checkpoint（F10） | 32B/hex；与注入段一致 |
| `discovery.watermark` | obj | q_event/q_write/q_effect/sources | F2 | 单调；回退=错 |
| `discovery.lag` | int | `q_event - source_current`（或 missed 计数） | 调度器 | `>阈值` ⇒ STALE |
| `discovery.pending` | int | 待 Homura 正式化候选数 | 队列计数器 | 只增/降可解释 |
| `discovery.quarantine` | int | 隔离条目数 | 隔离区计数器 | `>0` ⇒ 用户可见 |
| `rebuild.progress` | obj | `{shards_complete,total,rows,done}` | manifest（wp7） | 半片不得当完整 |
| `locks.state` | obj | `{held, read_only, holder_pid, reason}` | `lock_status`（F8 修复后） | reason 非空 |
| `perf.injection_p95_idle/during` | float | 注入 p95 | 探针 | ratio ≤ 2.0 |

### 5.3 事件 / 日志字段（可机判）

**必落字段（单行 JSON，`schema` 版本化）**

```json
{
  "schema": "eureka.reconcile.event/1",
  "ts": "2026-11-13T10:00:00+08:00",
  "event": "reconcile.slice | reconcile.transition | reconcile.preempt | reconcile.fail | lock.degrade | write.ack | integrity.result",
  "seq": 123456,
  "root": "…",
  "state_from": "RUNNING",
  "state_to": "PAUSED",
  "reason_code": "preempted|budget_exhausted|lock_held|version_conflict|integrity_fail|…",
  "shard": 3,
  "counts": {"files": 20000, "bytes": 67108864, "rows": 12500},
  "budget": {"files": 20000, "bytes": 67108864, "wall_ms": 15234},
  "coverage": "partial",
  "watermark": {"q_event": 123456, "q_write": 123400, "q_effect": 123300},
  "actor": "reconciler|writer|reader|bridge|human",
  "trace_id": "…"
}
```

**避免日志成为 O(N) 热路径（硬规则）**

1. **禁止逐文件 INFO 日志**；只在 slice 边界、状态迁移、异常、`write_ack` 聚合时落事件。
2. 单 slice 事件 ≤ 4 条（start/end/preempt/fail 各至多 1）；异常可采样（首 10 条 + 每分钟汇总）。
3. 计数用**单调计数器**而非扫描；日志写入不得持业务锁；日志失败不得阻断主流程（`[建议]` 异步、有界队列）。
4. 保留期：与 checkpoint retention 对齐；超期归档，不得无限增长（防日志本身成为无界集合，E3）。

### 5.4 用户可见（中文文案；不暴露内部术语）

| 场景 | 中文文案（`[建议]`） | 禁止出现 |
|---|---|---|
| 后台对账中 | 「正在后台校正锚点索引（已检查 12,000 / 50,000 个文件）」 | `slice` / `budget_exhausted` / `q_effect` |
| 预算耗尽 | 「锚点索引尚未校正完，结果可能不完整；系统会在空闲时继续」 | `O(N)` / `coverage=partial` |
| 被中断 | 「已暂停校正，稍后自动继续」 | `preempt` |
| 重建中 | 「正在重建锚点索引（4/10 个分片已完成）」 | `manifest` / `shard_id` |
| 只读 | 「另一实例正在写入，当前为只读模式」 | `lock_held` / `O_EXCL` |
| 索引落后 | 「锚点结果可能不含最近 N 条变更」 | `watermark` / `lag` |
| 无变更源 | 「未检测到文件变更来源，锚点结果暂不可信」 | `UNKNOWN` / `USN WinError 5` |
| 完整性异常 | 「检测到索引与内容不一致，已隔离相关条目并等待修复」 | `integrity_check` / `quarantine` |
| 恢复中 | 「正在恢复上次未完成的操作，请稍候」 | `abandoned_ops` |

**双通道**：人类读中文文案；机器读同事件的 `reason_code`（英文枚举）。文案与码一一映射，禁止只给码或只给文案。

### 5.5 与 CUI `healthz/status`、HTM1 注入段、桥 `/healthz` 的连接

| 面 | 现状 | `[建议]` 连接 |
|---|---|---|
| CUI `status()` | 已聚合大量字段（F4） | **新增** `reconcile{}`、`discovery{lag,pending,quarantine}`、`rebuild{}`；不改变现有字段语义（向后兼容） |
| CUI `healthz()` | O(1) 健康门（F5） | **只加** `reconcile_state` 与 `degraded_reason[]` 两个标量；**禁止**在 healthz 做扫描/IO |
| HTM1 注入段 | `InjectionSegment{version,generated_at,items[],watermark}`（草案） | 版本头 **必须**含 `{q_event,q_write,q_effect,root,coverage}`；`coverage≠complete` 时在注入段头部标「结果可能不完整」；注入器不得把旧版本头当新 |
| 桥 `/healthz` | `bridgeCounters` add-only（AGENTS §4.15） | **add-only** 新增 `reconcileState`、`reconcileLag`、`quarantine`、`pending`；字段缺失时消费者必须降级，不得当 0 |
| 事件/遥测 | `_safe_telemetry` 现有 `runtime_degraded`（F4） | 新增 `reconcile.transition/slice/preempt/fail`，字段见 §5.3 |

### 5.6 状态 × 指标 × 用户文案 × 注入行为

| 状态（发现四值 / 对账五值） | 关键指标 | 用户文案（中文） | 注入行为 |
|---|---|---|---|
| `FRESH` / `IDLE` | `coverage=complete`、`lag=0`、`undecided=0`、`root` 一致 | 无提示 | 正常注入；版本头标 `complete` |
| `FRESH` / `RUNNING` | `coverage=complete`、后台片进行中、`injection_ratio≤2.0` | 「正在后台校正（不影响使用）」 | 正常注入；版本头标 `complete`，附 `reconcile_in_progress=true` |
| `DEGRADED` / `PAUSED` | `coverage=partial`、`cursor!=null`、`pause_reason` | 「已暂停校正，稍后自动继续」 | 注入可用但标「可能不完整」；**不得**宣称闭合完整 |
| `DEGRADED` / `BUDGET_EXHAUSTED` | `undecided_ranges>0`、`budget_consumed` 达上限 | 「索引尚未校正完，结果可能不完整」 | 注入标 `partial` + `missing_ranges`；闭合判定须人工/后续轮次确认 |
| `DEGRADED`（仅 watcher） | `no_persistent_ledger=true`、`lag` 可观测 | 「关机期间的变更可能未被捕获」 | 注入标 `watcher_only`；**永不 FRESH** |
| `STALE(rebaseline_required)` | `lag>阈值` / 保留窗口越界 | 「索引已过期，正在等待重建」 | **暂停**参与闭合的注入；只读展示旧结果并标「已过期」 |
| `UNKNOWN` | 无 source / 未 armed / 不可观测 | 「未检测到变更来源，结果暂不可信」 | 注入**拒绝**用于闭合；可只读展示并标「不可信」 |
| 重建中（L1/L2 态） | `rebuild.progress{complete,total}`；半片 `partial` | 「正在重建索引（4/10 片）」 | 只注入 `complete` 片；未完成片 `not_ready`（wp7 已证） |
| `QUARANTINED`（完整性异常） | `quarantine>0`、`integrity=fail` | 「检测到不一致，相关条目已隔离」 | 注入**剔除**隔离条目并显式标注；不得静默包含 |
| `FAILED` / `FAILED` | `consecutive_failures≥1`、`error_code` | 「校正失败，将自动重试（第 N 次）」 | 注入标 `partial`；连续 3 次 → 提示人工 |
| 只读（lock 降级） | `read_only=true`、`lock.reason` | 「另一实例正在写入，当前为只读」 | 只读注入允许；写入一律拒绝（`CUI-E-216`） |

---

## 6. 未闭合 / 不可判定（显式，不沉默）

| # | 项 | 状态 | 原因 / 需要的前置 |
|---|---|---|---|
| U1 | USN 完整读权限 | `BLOCKED(WinError 5)` | 非管理员 `CreateFileW(\\.\D:, GENERIC_READ)` 拒绝；需提权 worker 或换源（GAP-S6） |
| U2 | 1e8 真实文件全量基线 | `BLOCKED(physical)` | 索引 ≈20.5 GB、构建 ≈23.5 min 下界、真实文件 Ω(N)；§4.13 单案 ≤120 s / 整轮 ≤300 s 下不可达 |
| U3 | 1e7 cold open 2,385 ms | `UNDECIDABLE` | 仅单跑 stdout，无结构化 partial，非破坏性不可复现（GAP_REPORT §4） |
| U4 | wp6 写者/读者延迟中位 | `UNDECIDABLE` | samples 仅存前 500；复算与报告值偏差 +54%~+143%；只保留「运行中位、证据不足」 |
| U5 | 锁降级原因可读 | `BLOCKED(not_implemented)` | F8：`lock_status().result=null`；只有实现缓存 `AcquireResult` 后才能机判 |
| U6 | 「让路成立」的产品级证据 | `UNDECIDABLE(not_implemented)` | 本文只是设计；产品侧无 `preempt_count/injection_p95_during` 指标；需实现后经 F40 跑 probe |
| U7 | Windows 后台 IO/线程优先级效果 | `UNDECIDABLE(not_probed)` | 未实测 `THREAD_MODE_BACKGROUND_BEGIN`；只允许以限速+抢占点作证据 |
| U8 | 桥 `/healthz` 对账字段 | `BLOCKED(not_implemented)` | 需 add-only 字段落地并做兼容性测试 |
| U9 | HTM1 注入段版本头 `watermark/coverage` | `BLOCKED(schema_pending)` | `InjectionSegment` 仍属 WP-01 草案（s0601 未执行） |
| U10 | 跨片聚合 `missing_shards` 语义 | `BLOCKED(not_implemented)` | GAP-A4：分片仅行区间路由，hash 路由 + 跨片聚合未实现 |
| U11 | 1e6 真实文件单轮对账完成 | `UNDECIDABLE` | 外推 187–369 s，可能跨 2 轮；不得宣称单轮必成 |
| U12 | 对账预算默认档位 | 开放问题 | 见 OQ-L4-1；本文给保守档为推荐，未裁决 |

---

## 7. 开放问题（选择题 + 推荐）

> 每题互斥；推荐项不代表已裁决。呈 GL-LIFE 汇总、最终由人类裁决。

**OQ-L4-1 对账默认预算档位**
- (a) **保守**：20,000 files / 64 MiB / 15 s 软墙 20 s 硬墙 / 300 s 整轮 **【推荐】**
- (b) **平衡**：50,000 / 128 MiB / 30 s / 300 s
- (c) **激进**：100,000 / 256 MiB / 60 s / 300 s
- 推荐理由：a 与实测 1.87–3.69 s/10k、crc32c 6.3 MB/s、注入 p95 1.08× 相容，且给 §4.16 资源门留余量；b/c 在 1e6 下更易触发资源/长尾。

**OQ-L4-2 预算耗尽时的语义**
- (a) **`DEGRADED` + `coverage=partial` + 游标续跑 【推荐】**
- (b) 立即 `STALE(rebaseline_required)` 并停用注入
- (c) 同步阻塞直到完成
- 推荐理由：a 满足「不阻塞 + 不谎报 FRESH」；b 会把可续跑问题升级为不可用；c 违反 §3.1/§4.16。

**OQ-L4-3 同步对账的最大预算**
- (a) **仅 O(1)+O(S≤256) 元数据比对，p95 ≤ 20 ms，0 文件读取 【推荐】**
- (b) 允许 ≤2,000 文件 / ≤500 ms 的同步子批
- (c) 同步执行完整批（对齐隐藏的 `BASELINE_CHUNK`）
- 推荐理由：a 才能保证 prompt/注入不被对账拖长尾；b 的 500 ms 已在人类可感区间；c 直接违反热路径非 O(N)。

**OQ-L4-4 多写者路线**
- (a) **单写者 + `BEGIN IMMEDIATE` + 显式 busy 【推荐】**（与 gap-plan OQ-O1 一致）
- (b) 单写者 + 跨进程写队列（broker），写者只入队
- (c) 乐观版本号 `WHERE version=?` 为主
- 推荐理由：a 已被 wp6 实测（20/20、无丢写、显式 busy）；b 增加一个跨进程组件与故障面；c 需全表加版本列，改动面更大。

**OQ-L4-5 只读副本收到写请求**
- (a) **显式只读拒绝 + 提示主写者 【推荐】**
- (b) 转发给 holder 的队列（异步）
- (c) 本地暂存，等租约释放后提交
- 推荐理由：a 最安全、语义最清晰（`CUI-E-216` 已有）；b/c 都会让「写成功」的语义变模糊，且 c 可能与主写者产生二次冲突。

**OQ-L4-6 跨片聚合策略**
- (a) **scatter-gather + 显式 `missing_shards[]` + `partial` 标志 【推荐】**
- (b) 建全局二级索引（额外写面与一致性负担）
- (c) 禁止跨片查询（只允许单 shard）
- 推荐理由：a 与 GAP-A3/A4 的「hash 路由 + 范围表」方向一致，且不新增全局索引；b 是新的 O(N) 写面；c 会让范围诊断退化。

**OQ-L4-7 让路触发与抢占点**
- (a) **注入/prompt 在飞即暂停；每 64 files / 4 MiB / 1 s 抢占点 【推荐】**
- (b) 仅按固定限速（不感知注入）
- (c) 固定夜间窗口（不在交互期跑）
- 推荐理由：a 可直接机判（`preempt_latency_p95 ≤ 50 ms`）；b 无法保证注入长尾；c 会让「空闲时也不校正」。

**OQ-L4-8 用户文案粒度**
- (a) **中文细粒度进度 + 机器 `reason_code` 分离 【推荐】**
- (b) 仅一句汇总（「正在校正」）
- (c) 直接展示内部术语
- 推荐理由：a 兼顾可读与可机判；b 无法定位；c 违反「不暴露内部晦涩术语」。

**OQ-L4-9 可观测性落点**
- (a) **CUI `status()` 扩展 `reconcile{}` + 桥 `/healthz` add-only + 注入段版本头 【推荐】**
- (b) 独立 metrics 端点（新服务/新端口）
- (c) 仅写日志，不暴露 API
- 推荐理由：a 复用现有面、向后兼容、无新共享面；b 增加部署/协同成本；c 无法被 UI 与探针读取。

**OQ-L4-10 预算参数承载方式**
- (a) **配置契约（JSON Schema + 默认值 + 版本）承载，可热更新 【推荐】**
- (b) 代码常量（改参数需发版）
- (c) 仅环境变量
- 推荐理由：a 符合 rules-3 配置契约与 §4.12 落位原则；b 不可调；c 不可审计/不可 schema 校验。

---

## 8. 写面自证

**本叶实际写入（唯一）**

- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\lifecycle\drafts\L4_reconcile-multi.md`（本文件）

**未写入（逐一对照禁写清单）**

- `public/**`、`.eureka/**`、`.anchors/**`、`modules/**`、cherry（`cherry-studio-v1.9/**`）、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`f37-drift-repair/**`、`f37-homura-s-gun/**`：**均未写**。
- 未修改 `gap/**` 任何证据、未修改 `.trae/specs/f37-anchor-discovery/**`。
- 未创建目录以外的任何文件；`lifecycle/drafts/` 目录为新建成（组级契约 §2 允许的 L4 写面）。

**执行纪律自证**

- 未跑 dev/live、未启动或重启共享核/桥、未 pip 安装、未弹窗、未起浏览器、未发网络请求。
- 未拉起任何 subagent（理由见 §0）；无 `task_id` 台账可填。
- 本叶结论**未自我认证**；§3–§5 的所有验收判据均标「待执行时验证」，当前证据状态 = `NOT_RUN(design-only)`；U1–U12 已显式标 `BLOCKED/UNDECIDABLE`。
- 若后续执行验证，统一入口 = `test_reports/_harness/test_entry_adapter.py`（`--case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --rss-limit-mb 1024 --avail-floor-mb 6144`，默认无窗）；>300 s 须人类跑前授权（§4.13 v46 / §4.16）。

---

## 9. 交给 GL-LIFE 的合并钩子（对应组级验收 §4）

| 组级验收项 | 本文落点 |
|---|---|
| 对账有预算（文件/字节/时间）、限速、可中断、断点 | §3.2 / §3.3 / §3.4 / §3.8 |
| 多写者有显式 busy/lock 与幂等 | §4.1 / §4.2 / §4.3（场景 1/5/6/7）/ §4.4 |
| 每条关键断言有证据或显式 `BLOCKED/UNDECIDABLE` | §2.1 / §6 |
| 不得静默把陈旧/降级当 FRESH | §3.6 / §5.6 / §4.4 |
| 不得把超时当空/False | §3.6 |
| 热路径禁止 O(N) | §3.5（E1–E7） |
| 灾难路径闭环（检测→隔离/重建→四值） | §4.4 + §5.6（`QUARANTINED` / 重建态） |
| 开放问题均为选择题 + 推荐项 | §7 |

> 本文不替代 L1/L2/L3 的状态机与灾难路径设计；与 L1 的衔接点是「对账调度器状态（§3.8）× 生命周期状态」，与 L2 的衔接点是「integrity 失败 → 重建/隔离」，与 L3 的衔接点是「用户文案 × 人工/迁移」。上述三处若口径冲突，以 GL-LIFE 整合稿为准，本文只提供 L4 域内的默认值候选与机判判据。
