# L-P 投影/性能增长 —— Wave 1a 叶结果

> **状态：`measured`（L-P 叶闭合；不是全局闭合，最终验收归中层/人类）。**
> 性质：隔离实验（自有端口 + DB 副本/合成），**非正式 MDLT 证据**；EUREKA_COLD_CONSUMER=0（HTTP 段，隔离读路径投影成本，生产默认 ON）。
> 日期：2026-12-05 ｜ 角色：Wave 1a 叶 L-P ｜ 判定值：PASS / FAIL / BLOCKED / UNDECIDABLE（rules-MDLT）。

## 0. 一句话结论

**`catch_up()` 是 O(全部事件) 全扫 + 全量物化**：11k→99k 事件下 cold 411ms→5.26s、no-op 复扫 135ms→2.49s、物化内存 ≈1.3KB/事件；**1M 事件档 cold catch_up 在 950MB 看门狗处 75.18s 内未完成（abort）**，同路径的 `/session/status` 与 `/session?limit=1` 在 1M 下要么 30s 超时、要么把服务端 RSS 顶到 **950.7MB 后被看门狗终止**（从未返回）。因此**增量投影是必要的（已量化）**。另有两个可低风险修的次生缺陷：`/session?limit=1` 缺账本签名门（每次 >50ms 全量 catch_up：180ms@11k→2.3s@99k），`/healthz` 每探针一次全表 `COUNT(*)`（0.01ms@11k→21ms@1M）。H13/H36/H37 未发现缺陷（见 §6）。

## 1. 方法与建模（可复算）

- **真实 schema**：用真实 `event.store.EventStore` 建表（event/event_sequence/aep_lease/outbox/event_run_terminal + 唯一索引），再裸连接 **append-only INSERT** 灌 `event`/`event_sequence`（无 DELETE/UPDATE）。`integrity_check=ok`。
- **soak 形态**：会话数固定 **1100**（对齐生产基线 1101），靠**每会话事件数增长**（长会话/长对话）达到目标事件数，而非会话数爆炸。事件类型 = 执行面真实落账形：`session.created` / `message.user` / `part.text` / `message.assistant` / `session.state_changed`。
- **三档实际事件数**：11,000 / 99,000 / **1,001,000**。
- **隔离**：核 `session/server.py` 于端口 **26200**（26200–26219 领用，bind 实测）；DB 用 event-only 副本（HTTP 段对副本 DROP rm_* 后由 projector 派生，源库零触碰）；固定 1 shard；`EUREKA_COLD_CONSUMER=0`。
- **测量器**：`gen_db.py` / `direct_bench.py`（直测 projector，带 RSS 看门狗）/ `materialize_probe.py`（只物化不 apply，隔离内存主因）/ `http_bench.py`（隔离核端点，带 280s deadline + server RSS 看门狗）/ `probe_h13_h36_h37.py` / `aggregate.py`。

## 2. 阶梯关键数字（measured）

| 档（events） | cold catch_up | no-op 复扫 catch_up | 物化-only 峰值RSS | 物化-only 耗时 | DB 大小 | cold 后 WAL |
|---|---|---|---|---|---|---|
| 11,000 (11k) | **411.4 ms** | 135.1 ms | 38.0 MB (Δ≈17) | 96.5 ms | 3.4 MB | 2.3 MB |
| 99,000 (99k) | **5,255.4 ms** | 2,486.5 ms | 146.1 MB (Δ≈125) | 1,512.1 ms | 31.2 MB | 22.7 MB |
| 1,001,000 (**1M**) | **aborted @950.4MB / 75.18s（未完成）** | aborted（同物化路径） | **aborted @950.9MB** | — | 306.8 MB | — |

HTTP 端点（隔离核，cold=首轮含 catch_up；warm=后续）：

| 档 | /healthz p50 / p95 | /session/status p50 / p95 | /session?limit=1 p50 / p95 | 服务端 RSS 峰值 |
|---|---|---|---|---|
| 11k | 4.0 / 4.6 ms | 10.9 / 415.4 ms（首轮 549.7ms 冷，其余 9–13ms） | **180.7 / 196.3 ms** | 56 MB |
| 99k | 27.3 / 40.7 ms | 13.6 / 4287.4 ms（首轮 5708ms 冷，其余 10–26ms） | **2334.2 / 2420.4 ms** | 167 MB |
| 1M | **197.6 / 204.0 ms**（cold 231/329） | **BLOCKED**：2×30s 超时 + 2 连接重置，**0 成功**；RSS 655→935→**950.7MB 被终止** | **BLOCKED**（status 先爆门，未进入） | 950.7 MB（killed） |

> 判据对照（「p95 > 首档 1.5× 即退化需归因」）：list 180ms→2334ms（**13×**）、healthz 4.6ms→204ms（**44×**）、status 冷 550ms→5708ms（**10×**）——**均远超 1.5×**，且已归因（§4）。status **暖态** p50 10.9→13.6ms（基本持平，M1 签名门生效）。

## 3. 是否近线性 / 内存是否超线性

- **时间**：cold 与 no-op、list 端到端均随事件数**近线性~略超线性**（9×事件 → 10.4–18.4×时间；每事件单价 13.6→25µs）。这是「全扫全部事件」的直接后果，非噪声。
- **内存**：物化-only 峰值 ΔRSS ≈ 17MB@11k → 125MB@99k，**约 1.3KB/事件、近似线性（不超线性）**；但线性外推 1M ≈ **1.3GB**，已 **> 1GB 资源门**——实测 1M 物化在 950MB 处 abort 即为证。**结论：内存非超线性，但线性系数 × 1M 规模 = 不可行。**

## 4. 缺陷清单（file:line / 根因 / 修复 / 测试 / 残差 / 回退）

| # | 级别 | file:line | 根因（实测） | 修复 | 测试 RED→GREEN | 残差 | 回退开关 |
|---|---|---|---|---|---|---|---|
| **D1** | **严重 / H2** | `readmodel/projector.py:534` `catch_up→_apply_batch(iter_events())`；`:542` `validated=[...]` 全量物化 | `iter_events` 恒扫**全部** event（含已投影），且**先全量物化**再单事务 apply。1M cold 75.18s/950MB 未完成；no-op 也 O(N)；物化-only 1M 亦 >950MB | **增量投影（设计级，未强改）**：只读未投影事件（`event LEFT JOIN rm_watermark WHERE e.seq > COALESCE(w.projected_seq,-1) ... LIMIT`）+ 分块 apply（块大小钉内存上界）。见 `proposed_fixes.patch` D1 / `RED_GREEN_design.md` D1 | 已有强 RED（本叶实测）；GREEN 目标：1M 稳态 catch_up <1s 且 ΔRSS<50MB；冷态分块 RSS 恒定。需 s0601（「同事务」契约） | **1M 冷态不可用**（>1GB、>75s）；list/state/message 在 1M 下经 D1 路径均不可用 | `EUREKA_ROUTER_READMODEL=0`（降级内存路径，非读模型） |
| **D3** | 中 / H1·H2 | `session/router.py:1457-1482` `_readmodel_catch_up` | 仅 50ms 时间节流、**无账本签名门**；list/state/message 均经它 → 每次 >50ms 全量 catch_up（list 180ms@11k→2.3s@99k 线性）。status_snapshot 已有签名门故暖态 ~10ms | 复用 `MAX(rowid)` 廉价信号加门（独立只读连接，避免跨线程共用 `_status_sig_conn`）。见 `proposed_fixes.patch` D3 | RED：账本不变连调 5 次 spy 计数 +5；GREEN：计数 1（只全扫一次）。端到端 100k list p95 <100ms（现状 2420ms）。复算见 `RED_GREEN_design.md` | 首次调用仍全量（暖机丢弃）；1M 冷态仍受 D1 限 | 同 D1（读模型整体可关） |
| **D2** | 中 / H1 | `event/gateway.py:287` `count_events()` → `event/store.py:858-868` `SELECT COUNT(*) FROM event` | `/healthz`→`gateway.counters()` 每探针一次**全表 COUNT**；0.01ms@11k→21ms@1M；healthz p50 4→197ms（COUNT 为已确认 O(N) 分项） | append-only 单点维护 `_event_count`（init seed 一次 + append 提交后 +1），`count_events_cached()` 供 counters。见 `proposed_fixes.patch` D2 | RED：连调 10 次 → COUNT 调 10 次；GREEN：0 次且 cached==真实 COUNT。复算见 `RED_GREEN_design.md` | healthz 其余开销（~175ms@1M，见 §5 可疑项）另计 | 保留 `count_events()` 供运维按需 |

> **未在本叶落盘修改**：写边界 = `test_reports/longrun_soak/wave1/L-P/**` + `.trae/documents/**`；`modules/**`（router/gateway/store）为并行波次共享面（L-B 亦涉后端），按 CAMPAIGN §0 与 AGENTS §4.15 不单方改。D2/D3 为**低风险可修**，最小 diff 与 RED/GREEN 已就绪，请中层/修复支线取授权后应用。

## 5. 测量到的其它现象（区分「实测」与「可疑」）

- **实测**：`/healthz` 在 1M 下 p50 197.6ms / p95 204.0ms，稳定复现（9 样本，非单点）；其中 **COUNT(*) 全表扫描 21ms 已证实为 O(N) 分项**（D2）。
- **可疑（需另支线归因，不作结论）**：healthz 剩余约 ~175ms@1M 的高于 COUNT 的部分（`pool.snapshot()` + gateway 快照 + 调度等）未隔离；可能与本机负载/分片快照有关，**未证实与事件数线性相关**。不得据此判红。
- `session/status` cold 第 1 轮 549.7ms@11k / 5708ms@99k，与 direct cold catch_up（411ms / 5255ms）同量级——**证明冷态首请求主因 = catch_up 全扫**（非 query 本身，`get_state` 单次 ~0.02ms）。

## 6. H13 / H36 / H37 检查结论（探针：`probe_h13_h36_h37.py`）

- **H13（热表无 delete / WAL、append-only）**：**PASS**。生产代码对 `event`/`event_sequence` **只有 INSERT**（`event/store.py:576/594`），`store_has_delete_from_event=False`；`aep_lease` 为设计上可变租约表（非 append-only event）；`test_event.py:432` 的 `DELETE/UPDATE/DROP event` 是**负向测试**（验证 append-only 强制）。WAL：全部只读/写连接关闭后 `wal_checkpoint(TRUNCATE)` busy=0，WAL 2.3MB@11k / 22.7MB@99k → **0**（可正常回主库）。
- **H36（只读连接长期持有不 checkpoint）**：**机制存在但产品模式未触发 → 未见缺陷**。实测：只读连接 **idle** → checkpoint busy=0、WAL 截断为 0；只读连接**持有打开读事务**（SELECT 未耗尽）→ busy=1、WAL 保持不截断；释放后→busy=0。产品侧 `LedgerReadConnection`/`ReadModelQuery`/`_status_sig_conn` 均 autocommit + `fetchall()`，不持长读事务。**残差风险**：任何路径若 `.execute()` 后不耗尽游标/不结束事务，会阻塞 WAL 截断——留作巡检项。
- **H37（cold/hot 迁移与轮转）**：**接线且功能正常**。`server.py:318-319` 启动 `_start_cold_plane`（默认 ON，`EUREKA_COLD_CONSUMER=0` 关）；`cold/service.py:359-367` 每轮 publish→consume→`_maybe_rotate`；消费批 500 / 轮询 150ms ≈ **3333 行/s**；轮转阈值 `EUREKA_COLD_DB_MAX_BYTES` 默认 **2 GiB**（force 阈值 1B 触发 `rotated=true` + gzip 归档成功）。**量化**：1M 事件 cold.db ≈ 300MB < 2GiB → 默认阈值下**轮转不会在 1M 档触发**（设计使然，非缺陷）；未观察到 outbox/rm_* 迁移 lag 单调增长（该 h37 仅为 artifact 级检查；百万级 cold 长跑建议 Wave2 专项）。

## 7. 隔离端口 / 清理 / 共享栈

- 隔离端口 **26200**（26200–26219 领读）；三次 http 跑 server PID 39404 / 18812 / 33632（1M 由 RSS 看门狗终止）。**全部自记录 PID 已清理、26200–26219 无监听**（明细 `cleanup.json`）。
- 共享栈**零触碰**：全程未向 23336/8770/8779/38252 发请求、未启停共享进程；检查时 owner 23336=pid37500 / 8770=pid38020 / 8779=pid39180（与 CAMPAIGN 基线一致）；38252 检查时未监听（非本叶操作）。
- 资源：单进程 RSS 看门狗 950MB（1M 触发即 abort，未压垮机器）；end avail ≈10.1GB（>6144 门）。

## 8. 基线与复算

- 基线全绿（现状未覆盖规模）：`readmodel/test_readmodel.py` **22 passed**；`session/test_session_status_scale.py` + `session/test_healthz_counters.py` **19 passed**。→ 本叶缺陷为**规模/性能覆盖缺口**，非既有测试失败。

```powershell
# 生成阶梯库（真实 schema + append-only）
& "D:\miniconda3\python.exe" "...\L-P\gen_db.py" 10000
& "D:\miniconda3\python.exe" "...\L-P\gen_db.py" 100000
& "D:\miniconda3\python.exe" "...\L-P\gen_db.py" 1000000
# 直测 projector（cold + no-op + 物化）；1M 会因 RSS 门 abort(exit 42)
& "D:\miniconda3\python.exe" "...\L-P\direct_bench.py" 1000000 950
& "D:\miniconda3\python.exe" "...\L-P\materialize_probe.py" 1000000 950
# 隔离核端点（26200；1M status 会超时并触发 RSS 终止）
& "D:\miniconda3\python.exe" "...\L-P\http_bench.py" 10000
& "D:\miniconda3\python.exe" "...\L-P\http_bench.py" 100000
& "D:\miniconda3\python.exe" "...\L-P\http_bench.py" 1000000
# H13/H36/H37 + 聚合
& "D:\miniconda3\python.exe" "...\L-P\probe_h13_h36_h37.py"
& "D:\miniconda3\python.exe" "...\L-P\aggregate.py"
```

- 产物：`bench.json`（汇总）、`samples.jsonl`（逐样本 56 条）、`direct_<s>.json` / `materialize_<s>.json` / `http_<s>.json` / `probe_h_h36.json` / `cleanup.json` / `logs/`。

## 9. 未闭合 / 残差 / 回退

- **未闭合**：D1 增量投影（设计级，未实现）——1M 冷态 readmodel 路径在 1GB 门下不可用；D2/D3 修复未落地（待授权/修复支线）。0.5M~1M 之间 catch_up 完成/超门拐点未逐点二分（当前 99k OK、1M 不全）。healthz@1M 剩余 ~175ms 开销未归因（可疑）。
- **回退点**：本叶未改任何产品代码，无代码回退；DB 产物均在 `L-P/db|http`，可删除/重生成；隔离口已释放。
- **复算独立性**：本报告数字为叶自算，**须交中层/独立 verifier 盲复算**后方可作验收输入；本叶不宣称全局闭合。
