# L-P 缺陷 RED→GREEN 判定设计（供修复支线照此落测）

> 本叶**未应用**任何模块代码改动（写边界 + 共享面纪律，见 `proposed_fixes.patch` 头）。
> 下列每项均为「反事实失败(RED) + 正向通过(GREEN)」两跑口径，须在真实隔离实例上执行。
> 判据值冻结：PASS / FAIL / BLOCKED / UNDECIDABLE（rules-MDLT）。自算数字须交独立盲复算。

## D3 — `_readmodel_catch_up` 缺账本签名门（list/state/message 重复全扫）

### 单元级（推荐，快，可在 session 测试目录）
- 装置：临时 DB（用 `EventStore` + 批量 INSERT 造 N=50_000 事件，1100 聚合），
  构造 `RouterService`（readmodel 开启，`eureka port` 用只读桩），或用最小 fake 持有
  `(projector, query)` 并 monkeypatch `ReadModelProjector.catch_up` 为**计数器 spy**。
- RED 断言（当前代码）：
  1. 首次 `_readmodel_catch_up()` → spy 计数 +1（全量 catch_up 一次，预期）；
  2. 账本**不变**，间隔 >`_readmodel_min_interval_s`（默认 50ms）再调 5 次 →
     **spy 计数再 +5**（缺陷：每次都全量）；断言 `calls_after == 6`。
  3. 计时：5 次额外调用的累计耗时 ≈ 5 × 全量扫描（N=50k 约 5×~1s）。
- GREEN 断言（修复后）：
  1. 首次 → +1；后续 5 次（账本不变）→ **spy 计数仍为 1**；断言 `calls_after == 1`；
  2. 追加 1 条新事件（写 event + event_sequence）→ 再调 → spy 计数 2（正常跟进）；
  3. 额外调用累计耗时 < 20ms。
- RED 复算命令（现状）：
  `python -m pytest "modules/模块i_EurekaProkaryon/session/test_d3_sig_gate.py" -q`
  期望当前代码下 `calls_after == 6` 的 RED 断言失败（即现状为 6）。

### 端到端（规模，慢）
- 用 `http_bench.py 100000`（本叶已建）：现状 `/session?limit=1` p50≈2334ms / p95≈2420ms。
- GREEN 目标：同装置（账本不变，多轮间隔 >50ms）p95 < 100ms（目标 ~10ms）。
- 注意：首轮仍触发一次 catch_up（暖机丢弃）；判据看**第 2 轮起**。

## D2 — `/healthz` 每次全表 `COUNT(*)`

### 单元级
- 装置：`EventStore` 在 N=1_000_000 事件库（本叶 `db/s1000000/truth.db`）；monkeypatch
  `store.count_events` 为计数器 spy；构造 `GatewayRuntime` 或直接调 `router.healthz()`。
- RED 断言（当前）：连调 `counters()`/`healthz()` 10 次 → `count_events` 被调 **10 次**
  （每次全表 COUNT）；单次耗时 @1M ≈ 21ms（实测 best_ms=21.28）。
- GREEN 断言（修复后）：同 10 次 → `count_events` 被调 **0 次**（改用 `count_events_cached()`）；
  `count_events_cached()` 返回值 == 真实 `SELECT COUNT(*)`；healthz p50 @1M 的 COUNT 分项 ≈ 0。
- 复算命令（现状）：
  `python -m pytest "modules/模块i_EurekaProkaryon/session/test_healthz_counters.py" -q`
  （基线 19 passed，未覆盖 O(N) 计数；新增 case 断言 cached 路径不触 COUNT。）

## D1 — catch_up 全量全扫 + 全量物化（增量投影，设计级）

- 不在本叶强改（architecture 级，AGENTS §4.11 呈中层/人类 + rules-6/s0601）。
- RED 已有强证据（本叶实测，可直接作为修复前基线）：
  - 1M cold catch_up：`direct_bench.py 1000000 950` → exit 42，`direct_1000000.json`
    `status=aborted_rss, peak=950.4MB, elapsed=75.18s`（未完成）。
  - materialize-only：`materialize_probe.py 1000000 950` → aborted @950.9MB（不含 apply）。
  - 斜率：cold 411ms/128MB(delta)→5255ms/128MB@99k；no-op 135ms→2486ms。
- GREEN 目标（增量投影落地后）：
  1. 1M **稳态**（rm_* 已追平，账本无新增）`catch_up()` < 1s 且 RSS 增量 < 50MB；
  2. 1M **冷态 backlog**（RM 空）分块完成：RSS 峰值恒定（不随总量增长，< 256MB 建议），
     总耗时按新增事件线性；
  3. `session/test_session_status_scale.py` / `readmodel/test_readmodel.py` 全绿。
- 契约注意：`readmodel_contract@0`「同步投影须在同一事务内」——分块事务需 s0601 评估/
  说明；这正是「非叶强改」的原因。

## 器械自检（每跑必附）
- 端口/实例：本实例隔离口 26200（http）或临时 DB（单元）；观测动作确实发生（pytest 计数、
  spy 调用数、DB 行数前后）。
- 只读/资源：单进程 RSS ≤ 1GB（D1 冷态用看门狗，超门即 abort 记 BLOCKED）。
- 清理：只按自记录 PID 树精确终止；共享栈 23336/8770/8779 不触碰。
