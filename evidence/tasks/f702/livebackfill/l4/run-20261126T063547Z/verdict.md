# F702 livebackfill L4 · 判定（B9 + C4b live 腿）—— **待独立复核**

> run：`test_reports/f702/livebackfill/l4/run-20261126T063547Z/`
> **判定 owner ≠ 实现者**：本文件由 live 回填叶起草，**不构成 B9/C4b 点闭合**；点级三值 = `未闭合`（live PASS 但待独立复核）。
> **不写产品代码**：本 run 未改 `modules/**`；**未发现新的真实缺陷**。
> 四值口径：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`；`BLOCKED` 不写产品红/绿。

## 〇、结论总览

| 点 | live 腿四值 | 一句话 |
|---|---|---|
| **B9（`_sessions` 有界淘汰）** | **`PASS`（m1–m4）** | limit=8，24 真实会话驱到 terminal；resident 峰值 **8**（≤上限、不增长）、淘汰 **16**、busy 会话穿越 churn 未被淘汰、淘汰会话读面回落账本重建且语义一致、计数可观测。 |
| **C4b（SSE 入口护栏）** | **`PASS`（m1–m4）** | 预算=2，4 条并发 SSE → **2×200 / 2×503**（`Retry-After: 1`）；未饱和 200 且收到 terminal；关一条后重连 200（槽位释放）；A1 新建连接速率 **0.0/s**、投递抽样 **21/21**、游标无回归。 |

> 口径：本叶视角 + 自建装置；独立复核（面-B leader / GN-004 / 人类）未发生。披露「无桥 / 单分片 / 主进程 harness」见 MANIFEST §二。

---

## 一、B9 live —— `PASS`（m1–m4）

栈：单分片 fixed；`EUREKA_MAX_SESSIONS=8`；创建 **24** 真实会话（B 长 run + 23 short，交错 create→terminal）全部驱到 terminal（DB：`session.created=24 / session.terminal=24 / message.user=24`，见 `verify_db.py`）。观测 `_sessions` 经分片 `/healthz`（`ExecutionService.healthz`）。

| # | 判据 | 阈值 | live 实测 | 结果 |
|---|---|---|---|---|
| m1 | 创建 > 上限 → resident **有界且不增长** | `max≤8` | resident 曲线 22 samples：`0→5→7→8→7→8…→8`，**峰值 8**，随淘汰（0→16）呈锯齿有界、无单调增长 | **PASS** |
| m2 | 活跃 run 保护：busy 会话穿越淘汰压力**未被淘汰** | busy 不变 | B 全程 busy 前缀 10/10 采样全 `busy`→`terminal`（完成；**未出现 idle**=未被淘汰）；同期 `evicted 0→16`（其它终态会话被淘汰）；B run 正常 terminal | **PASS** |
| m3 | 淘汰后读面**回落账本重建**，`/state`+messages 与淘汰前一致 | state/messages 一致 | 23 个 short 在 terminal 瞬间（仍驻留）快照；末态复读触发重建（`rebuilt_delta≥1`）；chosen `ses_zhdh6h…`：state 除 `executor_pid`（重建后 None，与 mechanism m3 一致）全等；messages **语义等**（role/seq/created_at_ms/text 全等；`part_id` 运行时合成，见 §五） | **PASS** |
| m4 | 淘汰计数/条目数**可观测** | 计数存在且合理 | 分片 healthz：`sessions_resident=8 / sessions_max=8 / sessions_evicted_total=16 / sessions_evict_rejected_total=0 / sessions_rebuilt_total=5`，全部 int | **PASS** |

**resident / evicted 曲线（`live/b9.json#healthz_series`）**

```
t(s) : resident / evicted
4.96 : 0/0   5.27 : 5/0   5.59 : 5/0   5.90 : 5/0   6.23 : 7/0   6.54 : 7/2
6.85 : 7/2   7.17 : 7/2   7.49 : 8/4   7.81 : 7/6   8.14 : 8/6   8.45 : 8/8
8.78 : 7/10  9.11 : 8/10  9.42 : 7/12  9.75 : 7/14  10.06: 8/14  10.39: 7/16
10.70: 7/16  11.03: 8/16  11.34: 8/16  11.67: 8/16
```
峰值 resident=8（==上限），evicted 单调到 16 后稳态；无超限、无增长。

**busy 保护（`live/b9.json#busy`）**：`state_samples=[busy×10, terminal]`、`evicted_delta=16`、`evicted_during_busy_seen_idle=false`、`busy_not_evicted=true`。resident 曲线亦证 evicted 在 B busy 窗内由 0→2→4 增长（t≈6.5–7.5）。

**m3 淘汰前/后（`live/b9_rebuild.json#chosen`）**：`evicted_and_rebuilt=true`；state（排除 `executor_pid/executor_shard_id`）逐字段相等（terminal/seq=5/fencing_token=2/terminal_event_id=`evt_438940b02f8449e7b2029c48`/updated_at_ms 同）；messages 语义归一相等。

---

## 二、C4b live —— `PASS`（m1–m4）

栈：`EUREKA_SSE_ENTRY_MAX=2`（护栏默认开，`EUREKA_SSE_ENTRY_GUARD` 未设）；对核 `/api/event` 并发 4 条原始 SSE。

| # | 判据 | 阈值 | live 实测 | 结果 |
|---|---|---|---|---|
| m1 | 达预算新连接被拒 | 503+Retry-After | 4 并发 statuses=`[503,200,200,503]` → **accepted=2 / rejected=2**；两条 503 均带 `Retry-After: 1`（整数≥1，非 0） | **PASS** |
| m2 | 未饱和 200 且能收到 terminal | 200 + 投递 | 2 条 holder 均 200；drive 24 会话期间两 holder 各收 **24** 个 terminal 事件（`delivered_aggregates=24`） | **PASS** |
| m3 | 关一条后再连成功（槽位释放） | 再连 200 | 满预算下额外探测→503；关 1 条 holder 后重连（第 2 次尝试）→ **200** | **PASS** |
| m4 | A1 复用/游标不回归 | rate≈0 & 21/21 | idle 2s 窗 `new_upstream_conn=0`（**0.0/s**）；投递抽样 **21/21**；两连接 seq **0 回归** | **PASS** |

**503 / Retry-After 原始头（`live/c4b_entry.json`）**

```
statuses: ["503","200","200","503"]  budget=2  accepted=2  rejected=2
rejected[0]: HTTP 503  retry-after: 1  (server=EurekaProkaryonExec/0.1 Python/3.13.5, content-length=161)
rejected[1]: HTTP 503  retry-after: 1
saturation_probe: HTTP 503  retry-after: 1
release: closed one holder -> reopen HTTP 200 (tries=2)
per_conn delivery: idx=2 frames=144 terminal=24 seq_regressions=0 ; idx=201 frames=144 terminal=24 seq_regressions=0
```

---

## 三、器械自检（观测动作确实发生）

- 真实会话 + 真 provider：DB `session.created=24 / session.terminal=24 / message.user=24`，`model_calls_total=24`、`model_failures_total=0`（`live/b9_rebuild.json#counters_final`）。
- SSE 命中：`c4b_entry.statuses` 原始状态行 + `Retry-After` 头来自真实 TCP 响应；`distinct_terminal_delivered=24`（holders 实收）。
- 核内 obs：`refresh_round_start=201 / end=201`（全配对 → A5 冷启动自死锁修复在 live 成立）；`new_upstream_conn=9`（全程，含启动）；`sse_enter=7`。
- 资源/时间：wall≈13.7s（≤120s 单案 / ≤300s 整轮）；avail≥12.9GB；清场后端口 FREE。

---

## 四、是否发现真实缺陷

**未发现新的真实缺陷。** B9/C4b live 行为与机制级设计一致。附带佐证：本 run 全局 SSE 驱动 24 个真实 terminal 全投递（24/24），显示 A5 `router.py` 冷启动自死锁修复（l2 已 FAIL 的真实缺陷）在 live 下已收敛（`refresh_round 201/201`）。

**观察项（非产品红，登记 vs. 待 owner 口径）**：
1. **B9 上限是「每分片」**：`config.max_sessions` 由分片 `ExecutionService` 承载；本 run 固定单分片以确定性放大。多分片生产下总 resident = 分片数 × 8 属配置语义，非缺陷，但「全局 resident 上限」若被当作跨分片不变量则不成立——建议 owner 在 spec 明确「per-shard bound」口径。
2. **淘汰重建的 message `part_id` 为运行时合成**（user 侧 `prt_<seq>` 与 live 随机 part_id 不同；assistant 侧 `step:null` 键补齐）。语义内容与 durable 字段全等；与 mechanism m3 归一口径一致。如未来有消费者依赖跨淘汰稳定的 `part_id`，需另行固化——当前非缺陷。
3. **装置披露**：无桥（C4b 预算须精确=2，桥订阅会占槽）；单分片；主进程 harness（非 Electron）。见 MANIFEST §二。

---

## 五、回退 / 残余（供复核对齐）

- B9 回退开关：`EUREKA_MAX_SESSIONS=0`（关闭淘汰）；消融 `EUREKA_SESSION_EVICT_IGNORE_ACTIVE=1`（仅红先证用）。
- C4b 回退开关：`EUREKA_SSE_ENTRY_GUARD=0`（移除入口护栏）；预算 `EUREKA_SSE_ENTRY_MAX` / `EUREKA_BRIDGE_SSE_MAX_CONNECTIONS` / `U0_SSE_MAX_CONNECTIONS`。
- 残余（沿用机制级登记）：`aep/pool.py` 的 `shard.sessions` 仍保留已绑定 session 终态条目（B9 只解分片 `_sessions`）；本 run 分片 healthz 的 `sessions_resident` 只反映 `ExecutionService._sessions`。

---

## 六、对「live 覆盖表」的更新建议

1. **B9 live 腿**：由 `BLOCKED(kernel_window)`（机制级 m6）→ 更新为 **`PASS`（待独立复核）**；备注口径：per-shard bound / limit=8 / 单分片 / 无桥直连核 / 主进程 harness。证据：本 run `live/b9.json`、`live/b9_rebuild.json`、`live/kernel-data/truth_eureka.db`。
2. **C4b live 腿**：由 `BLOCKED(kernel_window)` → 更新为 **`PASS`（待独立复核）**；备注：预算=2、4 并发→2×(503+Retry-After:1)、槽位释放 200、A1 0.0/s + 21/21。证据：本 run `live/c4b_entry.json`、`live/b9.json#delivery_per_conn`。
3. **新增「装置维度」列**：建议 live 覆盖表增列 `bridge`（有/无）与 `shard_mode`（single/multi）与 `device`（main-process / Electron），以便区分「核内点级 live」与「全栈 UI live」，避免把本类点级 live 误读为全栈活测。
4. **A5 佐证条目**：建议在 A5 live 行追加「l4 run 复核：24/24 terminal 投递 + refresh 201/201 配对（无自死锁）」作为第二证据源。

---

## 七、三段交接（强制）

- **(1) 工程过程**：起单分片专用核 23458（offset 49）→ C4b 入口（4 并发 SSE 503/200 + 释放重连）→ B9 drive（B 长 run + 23 short 交错 create→terminal，24 会话全 terminal）→ busy 保护采样 → 淘汰重建对比 → 计数观测 → 精确清场。
- **(2) 交接状态**：B9/C4b live 腿均 **`PASS`（待独立复核）**；点级三值 = **`未闭合`**（live PASS 但独立复核未发生）。
- **(3) 最终结果**：B9 m1–m4 PASS；C4b m1–m4 PASS；无新缺陷；披露与残余在案；证据根 = 本 run。
