# metrics_contract@0 · 四指标外部观测面（A0-METER 唯一依据）

> **身份**：F701 · A0-ARCH 产出；机器可读正本 = `metrics_contract@0.json`。
> **A0-METER 交付物**：探针定义 + 触发方式 + 复算命令 + 器械自检项（**不实现核内埋点**，只定义外部读数）。
> **本契约不含任何阈值数字**：阈值由 `threshold_manifest` 在基线后派生（spec §4.2）。`[UNMEASURED]` 全部保留。

## 一、公共纪律

1. **外部探针**：HTTP / SSE / SQLite 文件 / OS 进程指标；**不采信核内自述**。
2. **两臂同一探针**：基线臂（opencode 冻结指纹）与处理臂（A0）使用同一脚本、同一版本、同一 `prereg.load.W_ms`、同一注入脚本。
3. **测量独占**：`BASE → fixed → adaptive → SEM` 串行；窗口内禁构建/子代理/另一臂。
4. **诚实三值**：未测 = `[UNMEASURED]`；观测动作未发生 = `UNDECIDABLE`；**超时不得写成空/`False`/0 条**。
5. **方向**：M1/M2 **必须超越**；M3/M4 **不劣化**；不得用「不劣化」替代 M1/M2。

## 二、指标定义与观测面

### M1 `A_main_kernel`（两臂共同端点）

- `t0` = `POST /session/{id}/interrupt` 响应的 `accepted_at_ms`（**服务端时钟**，探针不得用本机时间替代）。
- `t` = 最早满足下列两条的时刻：
  1. `[t, t + W_ms]` 内 `event` 表**无新增 durable 行**；
  2. `GET /session/{id}/state` 报 `state ∈ {idle, terminal}`。
- `M1 = t − t0`（ms），报 p50 / p95。
- 处理臂附加断言（**不替代**共同端点）：`terminal_count == 1` ∧ `post_terminal_events == 0`。
- `W_ms = prereg.load.W_ms`（默认 200，两臂同值；当轮不得改）。
- 探针轮询间隔 **25ms**（记录在案；M1 分辨率为 25ms 的整数倍 + 服务端处理延迟）。

**判定式**（字段名与 manifest 对齐）：
`M1_pass = (p50_treat / p50_base <= manifest.m1_ratio) ∧ additional_ok`，`manifest.m1_ratio == manifest.relative_threshold`。

### M2 `throughput_queue`（AEP 扩缩下；吞吐 ∧ 队列双面）

- 口径 `N_declared = max(N_sweep)`。
- `throughput = (events_appended_total_end − events_appended_total_start) / duration_s`。
- `max_depth = counters.queue_depth_max`（窗口最大值）；`queue_bounded = max_depth <= manifest.queue_bound`。
- **吞吐面与队列面任一不可观测 → M2 = `UNDECIDABLE` → `G-ROUND-GO` 不过**。

**判定式**：
`M2_pass = observable(throughput) ∧ observable(queue) ∧ (throughput_treat / throughput_base >= manifest.m2_ratio) ∧ queue_bounded`。

AEP 子项：`scale_events_total` / 迁移正确性 / p95 尖峰有界（阈值来自 `secondary_aep` manifest，**不 gate GN**）。

### M3 `memory_per_session`（AEP；全扫描 `N_sweep`）

- 对每个 `N ∈ N_sweep`：起 N 个空会话 → 预热 5000ms → 每 250ms 采样一次、共 **40** 次 → 取中位数。
- `mem[N] = (median(sum_rss_at_N) − median(sum_rss_at_0)) / N`。
- 口径 = **进程树合计**（不按单进程）；PID 集合由 `/healthz.pool.shards[].pid` + 子进程组成。

**判定式**：`M3_pass = ∀N: mem_treat[N] <= manifest.mem_threshold[N]`（**全部 N 通过**，不得只取最好 N）。
`manifest.mem_threshold.keys() == set(prereg.load.N_sweep)`，`relative_threshold == null`。

### M4 `crash_recovery`（两臂共同注入对象）

| 臂 | 注入对象 | 选择规则（写死） |
|---|---|---|
| 基线 | `unique_opencode_executor` | 被测隔离实例内**唯一** opencode executor 进程；由端口 owner + 进程树根确定，**禁止按进程名匹配** |
| 处理 | `one_of_n_aep_shards` | 在 `sessions_active > 0` 的 shard 中取 `shard_id` **字典序最小**者；kill 前记录 `{shard_id, pid, sessions_active}` |

- 三分量：`affected_ratio` / `fail_closed` / `recovery_bounded`（**同时成立**）。
- `affected_ratio = 受影响 session 数 / 该对象承载的 active session 数`。
- `fail_closed` = 受影响 session 的请求返回 **409/503 + 机器可读错误码**，不得静默假就绪。
- `recovery_bounded` = 有界重放置/重建；状态可由 `event` 账本重建；无越界丢失。
- **隔离纪律**：只用本实例隔离核/分片；禁止杀共享核/桥；注入前落协同锚点。

**判定式**：`M4_pass = (affected_ratio_treat <= affected_ratio_base) ∧ fail_closed ∧ recovery_bounded`。

## 三、`n_min_design`（数值与依据）

| 项 | 值 | 说明 |
|---|---|---|
| **`n_min_design`** | **40** | 每指标每臂的**观测数**下限；manifest 字段 `samples_n_min_design = 40` |
| 连续型（M1/M2/M3/`aep_scale_events`） | 40 | `n = ceil((z_{0.975}·CV/δ)²)`，`z=1.96`，`CV=0.30` **[推断，待噪声底校准]**，`δ=0.10` → 35；上取 **40** 使 `n·(1−0.95)=2`（p95 尾部至少 2 个观测） |
| 比例型（M4 `affected_ratio`） | 40 | `n = ceil(z²·p(1−p)/e²)`，`p=0.5` 最坏，`e=0.20` → 25；统一取 40（对应 `e≈0.155`，更保守） |
| 布尔不变量（`aep_oom` / `aep_split_brain`） | 40 次断言观测 | 不做统计显著性；40 次跨 **≥3 个注入轮次**仅为 flake 检出（`D-T4`），不是显著性样本 |
| 上调规则 | `samples_n_min = max(40, ceil((z·σ_measured/δ_abs)²))` | 由 manifest 实测噪声底决定；**只许上调**，不许下调 |

> **单位歧义消解**：`n_min` 计的是**观测数**而非"轮次/会话数"。
> **诚实标注**：`CV=0.30` 是假设值 `[推断]`，不是实测；首轮 manifest 派生必须用实测 `noise_floor_sigma` 覆盖该假设。

## 四、触发方式（通道 B：提示词注入驱动）

| 指标 | 触发 |
|---|---|
| M1 | 注入长任务提示词 → 运行中 `GET /state = busy` → `interrupt` → 25ms 轮询至非 busy → 读账本窗口 |
| M2 | 按 `N_declared` 注入 N 路会话与事件 → 稳态窗口 100ms 采样 counters |
| M3 | 对 `N_sweep` 每个 N 起会话 → 预热 → 采样进程树 RSS |
| M4 | 外部 kill 选定 pid → 100ms 轮询 `/healthz` 与 `/session` → 枚举受影响 → 重建读模型 → 校 fail-closed |
| AEP-1..5 | 并发抢占 / 缩容 / 强制迁移 / 内存压力 注入 |

`NDLT` 行为系统必须走**提示词注入**；纯 UI 点选不能替代行为链（AGENTS §4.13）。

## 五、复算命令（A0-METER 必须提供）

```text
python modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/recompute.py \
  --run run_<n> --metric <A_main_kernel|throughput_queue|memory_per_session|crash_recovery|aep_*|M1_additional> \
  --arm <baseline|fixed|adaptive> --json-out <path>
```

输出必须含：`metric / arm / value / unit / samples_n / window_ms / source_files / source_fingerprint / status(PASS|FAIL|UNDECIDABLE)`。
复算**只读**本地证据文件与 sqlite 副本；**不得联网**；同一输入必须同输出（确定性）。

## 六、器械自检（报红/绿前必交）

| 指标 | 自检项 | 不成立后果 |
|---|---|---|
| M1 | `interrupt_id` 可在 `session.terminal` 行检索到；`accepted_at_ms` 与探针墙钟差 ≤ 5000ms；state 端点命中数 > 0；实例 offset/PID/端口三源一致 | `UNDECIDABLE` |
| M2 | 注入器完成计数 == 创建 session 数；两次 counters 单调；`queue_depth` 与 `queue_depth_max` 同时存在；DB 行增长与 `events_appended_total` 差 ≤ 1% | `UNDECIDABLE` |
| M3 | pid 集合非空且数量 == `n_current`；pid owner 属于本实例；IPv4/IPv6 双栈去重（禁 `Select -First 1`）；采样期无构建/子代理 | `UNDECIDABLE` |
| M4 | 被杀 pid 属于 shard 列表且非共享核；kill 前 `active_sessions > 0`；kill 后 `/healthz` 可达或按预期 503；恢复事件可在账本检索 | `UNDECIDABLE` / `BLOCKED` |

> **锚点命中数为 0 不得报成产品缺陷**；任一项不成立 → 该案 `UNDECIDABLE`（AGENTS §4.13 v46）。

## 七、红先证（16 键 → 13 行，逐键 1:1）

键集（缺一即 `BLOCKED`）：
`A_main_kernel` / `M1_additional` / `throughput_queue` / `memory_per_session` / `crash_recovery` / `aep_scale_events` / `aep_migration` / `aep_oom` / `aep_split_brain` / `semantic_alignment` / `AEP-1..5` / `honesty`。

- **RED** = 反事实断言，期望 `AssertionError`（例：M1 断言「处理 ≥ 基线」）。
- **GREEN** = 正向断言，期望通过（例：M1 断言「处理 < 基线 显著」）。
- 两跑同时成立才判「判据非恒真」；映射细节见 `checklist.md §5.1`。

## 八、测试装置纪律

- 唯一入口：`tests/_harness/test_entry_adapter.py`（F40）。
- 代码级时间墙：`case ≤120s / whole ≤300s / step ≤30s / stall ≤30s`；单轮 ≤5min；超需该轮授权。
- 六值：`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`。
- 九件证据：`result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`。
- 明确不得计入：渲染层指标、端到端 UI 口径、8GB/100 concurrent、process-per-agent 内存推断值。

## 九、healthz 扩展计数器（AR0-4 additive · 2026-11-11）

> **性质**：additive。`GET /healthz.counters` 的旧 5 项（`events_appended_total` /
> `queue_depth` / `queue_depth_max` / `rejected_total` / `terminal_total`）**逐字不变**，
> 语义不变；本节只补充 6 项真实来源计数器。所有值均来自真实运行观测，**不得常量**。

| 字段 | 来源（真实） | 语义 / 口径 |
|---|---|---|
| `events_appended_since_start` | gateway `_Counters.note_append`（`event/gateway.py`） | **gateway 进程启动以来新落账行数**（append + terminal 的新行；dedupe 重放不计）。与 `events_appended_total`（DB 总行数，可含进程启动前既有行）区分 |
| `interrupts_total` | exec 前端 `RouterService.interrupt` 受理成功（200 noop / 202 accepted）；分片内 `ExecutionService.interrupt` 同步计数 | interrupt **受理**次数（不是终态发生次数） |
| `lease_acquired_total` | gateway `/internal/lease/acquire` 成功响应 | acquire 端点成功计数（含同 holder 续租） |
| `lease_conflicts_total` | gateway lease 路径 `EUREKA_LEASE_HELD` + `EUREKA_FENCING_STALE` | acquire / renew / release 的显式冲突计数（不静默成功） |
| `migrations_total` | controller `handoff`（`/aep/drain` 成功迁移）+ pool `record_migration` | drain/handoff 迁移次数（幂等重放不增计） |
| `event_append_lag_ms` | gateway `last_append_at_ms` 与墙钟差 | `now - last_append_at_ms`；**从未落账 → `null`（不是 0）** |

- 兼容性：`probe_m2` 只读旧键（不受影响）；`probe_aep` 可读 `lease_conflicts_total` /
  `migrations_total`（此前为 `null`，现为真实值）。
- `events_appended_total` 仍为 DB 真相（M2 吞吐面），`events_appended_since_start` 只作
  进程内 additive 观测，**不得替代** M2 判据。

## 十、router `/healthz.lease` 聚合租约计数（G2=B additive · 2026-11-27）

> **性质**：additive。既有 `counters` / `pool` 字段逐字不变；本节只补充 router 对
> shard `counters.lease_*` 的只读聚合。形状与失败语义见
> `execution_contract@0.md §2.8`「实现注记（G2=B）」。

| 字段 | 来源（真实） | 语义 / 口径 |
|---|---|---|
| `lease.renew_failures_total` | 各 shard `counters.lease_renew_failures_total` | 可达 shard 求和；无任何可达 shard 时为 `null`（不是 0） |
| `lease.heartbeat_lock_timeouts_total` | 各 shard `counters.lease_heartbeat_lock_timeouts_total` | 同上 |
| `lease.lease_lost_total` | 各 shard `counters.lease_lost_total` | 同上 |
| `lease.status` | 聚合器 | `ok`（全部可达且键齐）/ `partial`（部分可达或缺键）/ `unavailable`（全不可达）/ `unknown`（首轮未完成） |
| `lease.shards.{ok,total,truncated}` | `Pool.shards` + 探测结果 | 可达数 / 总数 / 是否因上限截断 |
| `lease.per_shard[]` | 每 shard `/healthz.counters` | 逐 shard 明细（失败行 `status=unavailable` + `error`） |
| `lease.stale` | 最近成功刷新时刻 | 距最近成功刷新 > 2×TTL 时为 true |
| `lease.updated_at_ms` | 最近成功刷新墙钟 | 从未成功 → `null` |

- **采集**：router 后台有界定时器（TTL 默认 2s），并发 ≤8，单 shard 超时 ≤500ms，
  shard 数上限默认 32；`/healthz` 请求路径只读缓存，不做串行阻塞抓取。
- **只读**：探测不调用 `pool.mark_dead()`，不产生 lease / 事件副作用。
- **兼容性**：旧探针只读既有键，不受影响；本块用于生产可观测租约容错，不替代
  `lease_conflicts_total`（gateway 侧冲突计数）。
