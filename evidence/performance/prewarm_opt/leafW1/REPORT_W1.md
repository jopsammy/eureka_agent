# 叶 W1 报告（kernel shard 并行化）

> 上级 = 中层语义层（group lead）；组级基线 = `.trae/documents/20261204_模块0_prewarm暖机加速.md` §6.1。
> 本报告只覆盖 W1（`Pool.__init__` spawn 并行化）+ 单测 + 可观测性；不含 W2/W3，不声称通道 B / 人类活测通过。

## 一、工程过程（改了什么）

写面（逐文件）：
- `modules/模块i_EurekaProkaryon/aep/pool.py`（仅 `Pool.__init__` spawn 段 + 最小辅助）
- `modules/模块i_EurekaProkaryon/aep/test_pool_concurrent_spawn.py`（新增单测 5 例）
- `test_reports/prewarm_opt/leafW1/**`（本证据域）

关键改动：
1. **锁粒度重构**：`spawn_shard` 锁内只做 ID 分配/去重；`Popen + _await_ready`（含 `_await_serviceable`）移到锁外，完成后回锁登记（双检竞态：期间已被登记则杀本次进程、保留既有）。新增 `_spawn_shard_proc` 承载锁外单 shard 启动。
2. **并发启动**：`__init__` 改为 `_spawn_shards_concurrent(n)`——锁内批量分配 ID → `ThreadPoolExecutor` 并发 `Popen+等就绪` → 全部成功后回锁按分配顺序登记；随后统一 `wait_ready(ready_timeout_ms)`。任一 shard 失败 → 清理全部已起进程并抛原异常；`__init__` 统一 `shutdown()` 后重抛（不静默开窗）。
3. **资源门/峰值保护**：`_spawn_concurrency(count)` 用 `avail_probe()` 折算安全并发度：`avail <= avail_floor_mb(6144)` → 串行（1）；否则 `1 + (avail-floor)//spawn_shard_mb`；再受 `spawn_concurrency_max`（默认 0=不限）夹取。`avail_probe`/`rss_probe` 既有用法保留。
4. **可观测性**：新增 `Pool.spawn_timings_ms`（每 shard `spawn→可服务` 真实耗时，按登记顺序）。
5. **新增可配置项**（`PoolConfig`，env 可覆盖）：`spawn_concurrency_max`（`EUREKA_AEP_SPAWN_CONCURRENCY_MAX`，0=自动）、`spawn_shard_mb`（`EUREKA_AEP_SPAWN_SHARD_MB`，默认 96）。
6. **不变项**：`spawn_timeout_s=25s` 不变；`_await_ready`/`_await_serviceable`/`wait_ready` 判据不变；`shutdown()` 语义不变；`scale()` 路径未改（其锁内调用 spawn 仍串行，行为不变）。

## 二、交接状态

- 代码：已实现；`py_compile` OK。
- 通道 A（本叶既有 pool 单测）：全量 PASS。
- 红先证（两跑制）：完成，RED/GREEN 路径见下。
- 可观测性 live 探针：完成 n=3 轮 × n=7 shard（真实 gateway + 真实子进程）。
- 本叶闭合：**是（叶级）**；未越级宣称组级/全局闭合。

## 三、最终结果（证据 + 数字）

### 3.1 红先证（RED→GREEN）

| 跑 | 命令入口 | 结果 | 证据 |
|---|---|---|---|
| RED（串行实现） | adapter → pytest test_pool_concurrent_spawn.py | `4 failed, 1 passed`（`max_in_flight=1` 并发断言失败；失败清理未发生；无 timing/并发上限字段） | `test_reports/prewarm_opt/leafW1/red_serial_20261204b/**`（stdout `4 failed, 1 passed in 1.61s`） |
| GREEN（并发实现） | adapter → pytest 4 文件全量 | `42 passed in 14.99s`（case PASS） | `test_reports/prewarm_opt/leafW1/green_full_aep_final_20261204/**` |

单测 5 例：并发（RED 主断言）、失败清理全部、资源门降级串行、并发上限、耗时记录。

### 3.2 live 探针（真实 gateway + 真实 shard 子进程，隔离）

探针：`test_reports/prewarm_opt/leafW1/probe/probe_pool_spawn_timing.py`
证据：`test_reports/prewarm_opt/leafW1/live_spawn_n7_r3_20261204.json`（adapter case PASS，`test_reports/prewarm_opt/leafW1/live_spawn_20261204/**`）

- 隔离：进程内 `WriteGateway`（临时 sqlite）+ 本探针自建 shard 子进程；**未触碰共享核 23336 / 共享桥 8770**；未开窗；清理仅按本 Pool 自身 PID（shutdown）。
- 单 shard `spawn→可服务`（n=3）：**354.0 / 359.8 / 388.0 ms**，init wall 384.6 / 364.0 / 393.1 ms。
- 7 shard **串行**（`cap=1`，n=3）：init wall **2763.6 / 2733.1 / 2466.3 ms**（mean ≈2654ms；per-shard sum ≈2713.7 / 2664.5 / 2379.4 ms）。
- 7 shard **并发**（`cap=0`，n=3）：init wall **557.1 / 615.7 / 589.9 ms**（mean ≈588ms；每 shard 自身因 CPU 竞争升到 ≈475–542ms）。
- 本机 avail ≈13.9GB（>6144），`spawn_shard_mb=96` → 并发度 7（不受门限降级）。
- **本段收益 ≈4.5×（2654ms → 588ms）**。

### 3.3 与组级基线数字的关系（诚实标注）

- 组级基线 kernel 冷机 ≈11.19s 中最大项为 7-shard 串行 spawn（≈7.6–8.9s，冷 FS/.pyc）。
- 本叶实测为**热 FS**（Python 已缓存）：单 shard ≈0.38s、7 串行 ≈2.7s、7 并发 ≈0.59s。冷 FS 下绝对值更大，但串行→并发的**比例收益**同向；本叶**不伪造冷机 11.2s→3–4s** 的实测，该量级需 W3/组级 live 冷测在隔离 offset 冷机复测。

## 四、残差与风险

1. **冷机未直测**：本叶 live 探针为热 FS；冷机 kernel 段 11.2s→3–4s 的端到端数字需组级/独立验证叶在隔离 offset 冷机复测。
2. **并发瞬时峰值**：7 shard 同时起，实测 avail 仅降 ≈77MB（13925→13848），远高于 6144 门；但冷机/低内存环境应由资源门自动降级为小并发/串行（已单测覆盖 `avail<=floor` → 串行）。
3. **`scale()` 扩容仍串行**：未在本叶写面（仅 `__init__` spawn 段）；如需扩容并发化另开写面。
4. **失败清理语义**：新实现比旧串行更严格（旧实现 spawn 中途失败会遗留已起 shard，新实现清理全部），方向为更安全，非放宽。
5. 未声称通道 B / 人类活测通过；未触碰共享核/桥；无写面越界。
