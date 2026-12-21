# 超长期运行稳定性 soak —— 独立 verifier 盲复算报告

- 断面：2026-12-05
- 角色：独立 verifier（盲复算叶，只读；未改任何业务代码，只写 `test_reports/longrun_soak/verify/`）
- `approval_ref = human-20261205-longrun-soak`
- 性质：**叶内独立复核结论**。**不宣称全局闭合、不是上线**；最终验收归中层 / 主线程 / 人类。
- 判定值：`PASS` / `FAIL` / `UNDECIDABLE`（未使用 BLOCKED；无把部分写成 PASS）。
- 独立性口径：不信任 Wave 1/2a 各叶自述数字；自己读代码、自己写探针、自己算。所有探针都在隔离副本 / 进程内装置上运行；**未触碰共享核 23336=37500 / 桥 8770=27576 / HSG 8779=39180 / Cherry / 外部 dev 栈**；未写共享 DB。

## 0. 一句话结论

**六项全部 PASS（D2 / D3 / D1 / L-KM D-LKM-1 / L-MSG D-LKM-2 / L-BM），0 FAIL，0 UNDECIDABLE。**
关键独立数字：D1 **真 1M 盲复算 = 88.3s / 峰值 RSS 28.75MB / 1,001,000 事件全部 apply**；D1 100k cold 4286.9ms、空摊 0.60ms（O(1)）、增量 1k 精确 apply 1000；D2 缓存计数与直接 sqlite `COUNT` 全步一致且 healthz 路径 0 次全表 COUNT；D3 账本不变时 40 次 list `catch_up` 调用=0、HTTP warm p95 2.54ms；L-MSG 历史全量 160 条与 durable 投影逐节点一致、模型回放与无界逐字节等价。
发现 **1 处报告层 DISCREPANCY（WAVE2A_REPORT 把 D-LKM-2 记为"未修"，但后续 L-MSG 已实现且有界——代码正确，报告滞后）**；其余叶数字与实测一致或为测量层差异（已注明）。

## 1. 逐项判定表

| 项 | 判定 | 独立复算关键数字 | 叶自述对照 | 自检（观测确实发生） |
|---|---|---|---|---|
| **D2** healthz 缓存计数 | **PASS** | seed/200 append/terminal/dedupe 各步 cache==直接 SQL COUNT；terminal==COUNT(type=terminal)；healthz 20 次路径 `count_events` 调用=0（用抛错桩替换后仍通过） | L-FixP 一致（count spy=0、缓存==真实） | 5 步 cache/real 对照表全 match（见 §2.1）；healthz snapshot 207/3 == 直接 COUNT 207/3 |
| **D3** 账本签名门控 | **PASS** | 99k 副本 warm cold 4.26s（一次性）；账本不变 40 次 list：`catch_up` 调用 **0**，handler p95 **0.74ms**；HTTP `GET /session?limit=1` warm p95 **2.54ms**；追加 1 事件→`catch_up` 调用 1、applied 1；其后 5 次再归 0 | L-FixP 99k warm p95 17.4ms（含完整核 HTTP 栈）；机制一致 | 计数桩包 projector.catch_up，实测调用次数 0/1/0；HTTP 200 且 sessions=1 |
| **D1** 增量投影 | **PASS** | 100k：cold **4286.9ms**/RSSΔ**7.86MB**/applied 99000；空摊 **0.60ms**(O(1))；fresh projector 已投影 46ms(一次性 SQL 扫描，applied 0)；增量 1k **71.6ms**/applied **1000**；MAX(rowid) 0.015ms。**真 1M：88.3s / 峰值 RSS 28.75MB / applied 1,001,000 / DB 306.9→533.7MB / WAL 0** | L-D1 100k 4457ms/7.87MB、空摊 0.738ms、增量 1k≈77ms；1M 叶未真跑 | 每次 applied 与 `SELECT COUNT(*)` 精确对齐；1M 子进程 watchdog 采样峰值 RSS |
| **L-KM** D-LKM-1 | **PASS** | 默认 `prompt_cache_max==512`；cap=64/200 回合→`len(prompts)==64`、峰值≤64、`messages` 仍 400（历史不变）；cap=0/80 回合→`len==80`（旧行为）；env 0/-5→0、7→7 | L-KM 一致（封顶 512、env 回退） | 逐 20 回合采样 peak_prompts=64；bounded 与 cap0 同装置对照 |
| **L-MSG** D-LKM-2 | **PASS** | cap=30/80 回合：内存 messages=**30**、evicted_upto=323、evicted_total=130；分页取回 **160 条**，user/assistant 各 80、首 `turn-00000-payload`/末 `turn-00079-payload`，**与独立 durable 投影逐节点一致**；模型回放 bounded(durable 重建) 与 unbounded(内存) **逐字节相等**(80 条)；cap=0→80 节点、evicted=-1（旧行为） | L-MSG 一致（历史完整、prompt 等价、回退可复现） | 旁路 `_project_history_nodes(port.events_for(sid))` 独立重投影做逐节点比对；evicted_upto 随回合推进 |
| **L-BM** 桥/AEP/forest 上限 | **PASS** | 桥 `_BP8_MESSAGE_CACHE_MAX=512`、`_BP8_CACHE_AUDIT_MAX=64`、TTL=5s：put 600→len **512**、过期键读即删；AEP `_RELEASED_TOKENS_MAX=256`→实测 **256**、`_MIGRATIONS_MAX=1024`→**1024**；pool `_SCALE_EVENTS_MAX=512`→len **512**、累计 total 1201（含构造期 1 条，单调不因裁剪失真）；forest `AUDIT_MAX=1000` + 独立 vitest 2500 次 observe→**恰 1000**、clear→0 | L-BM 一致（600→≤512、1100→窗、1500→1000） | 动态触达每个上限（600/1100/1200/2500 次）+ forest.ts 结构断言 + 独立 vitest 2 passed |

叶级 pytest（我独立复跑）：**20 + 29 + 33 + 53 + 37 = 172 passed，0 failed**（见 `pytest_verify.log`）。

## 2. 逐项明细

### 2.1 D2 —— healthz 不再全表 COUNT，缓存与真实一致

代码事实（`event/store.py`）：`__init__` 启动 seed `_event_count`/`_terminal_count` 一次真实 `COUNT`；唯一的 `INSERT INTO event` 在 `append()` 内，且**新行提交后**才 `_event_count += 1`（dedupe 早退不增）；`terminal()` 委托 `append()`，故终态也走同路径；`count_events_cached()/count_terminals_cached()` 为 O(1)。`event/gateway.py` healthz 只调 cached（grep 确认无 `COUNT(`）。

独立探针 `probe_d2.py`（cache 与**另开 sqlite 连接**的直接 `COUNT(*)` 对比）：

| 步 | cache | 直接 COUNT | cache_term | COUNT(terminal) | match |
|---|---|---|---|---|---|
| seed | 5 | 5 | 2 | 2 | ✅ |
| +200 append | 205 | 205 | 2 | 2 | ✅ |
| +terminal | 206 | 206 | 3 | 3 | ✅ |
| +append(为 dedupe) | 207 | 207 | 3 | 3 | ✅ |
| dedupe replay | 207 | 207 | 3 | 3 | ✅ |

- 若 dedupe 误增则第 5 步会变 208 → 实测稳定。
- healthz 路径：把 `store.count_events` 替换为「被调用即抛错」的桩，连调 20 次 `gateway.counters()` **无异常**、返回 207/3 == 直接 COUNT → **证明 healthz 不再走全表 COUNT**。
- 结论 **PASS**。

### 2.2 D3 —— 账本不变时 list 跳过全量 catch_up

代码事实（`session/router.py`）：`_readmodel_ledger_sig()` 读 `SELECT COALESCE(MAX(rowid),0) FROM event`（O(1) 量级、只读连接）；`_readmodel_catch_up()` 在 `catch_up` **之前**取 sig，`sig==_rm_last_sig 且 db 路径未变` → 直接返回（跳过）；db 切换强制失效；读失败 fail-open（返 None 走正常 catch_up）。

独立探针 `probe_d3.py`（99k 隔离副本，`CATCHUP_MS=0` 关节流，isolate 只看签名门）：

- warm cold catch_up **4256ms**（一次性，首次建投影）。
- 账本不变 40 次 `list_sessions(limit=1)`：**projector.catch_up 调用 = 0**；handler p50 **0.47ms** / p95 **0.74ms** / max 0.77ms；real HTTP `GET /session?limit=1` warm p50 1.78ms / **p95 2.54ms** / max 27.9ms（首请求 TCP 建立 outlier）。
- 追加 1 条 `session.created` → 下一次 list：`catch_up` 调用 **1**、applied **1**；其后 5 次再归 **0**。
- 结论 **PASS**。
- 注：叶自述 17.4ms 是**完整核 HTTP 栈**的端到端 p95；本 verifier 的 0.74ms 是 router handler，2.54ms 是薄 HTTP socket 层——**测量层不同，非矛盾**，均 <100ms。

### 2.3 D1 —— 增量投影（只读未投影 + 流式单事务 + O(1) 短路）

代码事实（`readmodel/projector.py`）：
- `iter_unprojected()`：`event LEFT JOIN rm_watermark ... WHERE e.seq > COALESCE(w.projected_seq,-1)`，SQL 侧过滤已投影事件，keyset 分页，空摊 0 行进 Python。
- `max_rowid()`：`SELECT COALESCE(MAX(rowid),0) FROM event`。
- `catch_up()`：`_ledger_rowid_signal()` 与上次相同 → O(1) 短路；否则 `_apply_batch(_iter_unprojected())`，**单写事务 BEGIN IMMEDIATE 内逐条校验+apply**，不再 `validated=[...]` 全量物化。

100k 独立探针（隔离副本，drop rm_* 强制冷投影）：

| 阶段 | 结果 |
|---|---|
| cold catch_up | **4286.9ms**，applied **99000**（== 事件数），峰值 RSSΔ **7.86MB** |
| same-projector 空摊 | **0.60ms**，applied 0（O(1) 短路） |
| MAX(rowid) | 0.015ms，值 99000 |
| fresh-projector 已投影 | 46.1ms，applied 0（重启后首次必须跑一次 LEFT JOIN，之后 O(1)） |
| 追加 1k 后增量 | **71.6ms**，applied **恰 1000** |
| 再空摊 | 0.65ms，applied 0 |

**真 1M 盲复算**（`probe_d1_million.py`：321MB 隔离副本、drop rm_*、子进程 + 父进程 watchdog 采样 RSS，门 400MB / deadline 240s）：

| 指标 | 值 |
|---|---|
| 事件数 | **1,001,000** |
| cold catch_up 耗时 | **88.33s**（< deadline） |
| applied | **1,001,000**（全量，skipped 0） |
| 子进程峰值 RSS | **28.75MB**（≪400MB 门） |
| DB / WAL | 306.88MB → 533.73MB；WAL 结束后 0 |
| verdict | **PASS**（returncode 0、未被 kill） |

> 对照：旧实现 L-P 在 1M 冷态 abort @950MB/75s。新实现真 1M 冷投影 **28.75MB / 88.3s 全量成功**，D1 的"1M 不可用"残差在**当前码**上已被消除。
- 空摊 O(1) 的精确口径：**同 projector 幂等再次 catch_up = 0.6ms（O(1)）**；进程**重启后首次**已全投影仍有一次 ~46ms 的 LEFT JOIN 扫描（一次性），之后归 O(1)。
- 结论 **PASS**。

### 2.4 L-KM D-LKM-1 —— prompts 热缓存有界 + 回退

代码事实：`config.py` `prompt_cache_max=512`（env `EUREKA_PROMPT_CACHE_MAX`，0=旧行为，负数夹 0）；`execution.py:_remember_prompt_locked` FIFO 淘汰最旧、不碰 durable。

独立探针 `probe_lkm.py`：默认 **512**；env 0/-5→**0**、7→**7**；cap=64/200 回合→`len(prompts)==64`、逐 20 回合峰值 ≤64、`messages` 仍 **400**（历史读不变）；cap=0/80 回合→`len==80`（旧行为可复现）。结论 **PASS**。

### 2.5 L-MSG D-LKM-2 —— 消息热窗口有界 + durable 回读 + 历史完整 + prompt 等价

代码事实：`config.py` `session_messages_hot_max=512`；`execution.py` `_enforce_message_window_locked`（只淘汰队头、**保护当前 run** `seq>=run_start_seq`、`cap<=0` 旧行为）、`_full_history_nodes`、`_messages_page_from_durable`（O(limit) 分页）、`_project_history_nodes` 覆盖 user/assistant/part 双形/tool.call/tool.result/attachments；`_model_messages` 淘汰后从 durable 全量重建；`messages()` 旧页走 durable 分页。

独立探针 `probe_lmsg.py`（cap=30/80 回合；旁路独立重投影做逐节点比对）：

| 维度 | 结果 |
|---|---|
| 内存热窗口 | `len(sess.messages)=30`（≤cap）、evicted_upto=323、evicted_total=130、durable 节点 160 |
| 历史完整性 | 分页（小页 13）取回 **160 条**，user/assistant 各 **80**，首 `turn-00000-payload` / 末 `turn-00079-payload` |
| 与独立 durable 投影 | `(role,text)` 序列**逐节点相等** = True |
| prompt 等价 | bounded(durable 重建) 与 unbounded(内存) `_model_messages` **list 完全相等**，len 80 |
| 回退开关 | cap=0 → 80 节点、evicted=-1（旧行为可复现） |

结论 **PASS**（内存有界 + 历史完整 + prompt 等价三者同时成立）。

### 2.6 L-BM —— 桥 / AEP / forest 上限真实生效

代码事实：
- `u0_http_bridge.py`：`_BP8_MESSAGE_CACHE_MAX=512`、`_BP8_CACHE_AUDIT_MAX=64`；`_bp8_message_cache_sweep` 删过期 + 按 cached_at 溢出 FIFO；`_bp8_message_cache_get` 过期即 pop；`_put` 写后 sweep。
- `aep/controller.py`：`_RELEASED_TOKENS_MAX=256`、`_MIGRATIONS_MAX=1024`，每次记录即裁剪。
- `aep/pool.py`：`_SCALE_EVENTS_MAX=512`，append 后裁窗口；`scale_events_total` 改独立单调计数（不因裁剪失真）。
- `模块12/.../forest.ts`：`AUDIT_MAX=1000`，`recordAudit` push 后 `splice(0, overflow)`。

独立验证：bridge put 600 → len **512**、过期键读即删；controller released_tokens 1100→**256**、migrations 1100→**1024**；pool `_record_scale` 1200 次→len **512**、total **1201**（含构造期 1 条，单调）；forest 用我自己的 vitest（N=2500）→auditLog **恰 1000**、clear→0（`vitest_forest_verify.log` 2 passed）。结论 **PASS**。

## 3. DISCREPANCY / 说明

1. **报告层 DISCREPANCY（报告滞后，非代码缺陷）**：`WAVE2A_REPORT.md §6` 与 `§3` 把 **D-LKM-2（sess.messages 无上限）记为"未修·设计级残差"**；但当前码已被后续 **L-MSG 叶**实现为「热窗口 + durable 回读」并有界（本 verifier 实测 cap=30 内存 30 条、历史 160 条完整、模型回放等价、cap=0 可回退）。即：**代码正确且已修，WAVE2A_REPORT 未纳入 L-MSG 的产物（时间线滞后）**。建议中层在合流报告更正 D-LKM-2 状态。
2. 测量层差异（非矛盾）：D3 叶 17.4ms（完整核 HTTP 栈）vs 本 verifier handler 0.74ms / 薄 HTTP 2.54ms；D1 1M 叶仅"流式单测<20MB、未真跑"vs 本 verifier 真跑 28.75MB/88.3s。均已在对应节注明，不构成叶数字造假。
3. D1 空摊 O(1) 口径已精确化（同 projector 幂等=0.6ms；重启后首次=一次性 ~46ms 扫描）。

## 4. 资源 / 清理 / 共享栈零触碰

- avail 观测 **14842MB**（>6144 硬门）；全部探针单进程；**单跑最长 88.45s**；**子进程峰值 RSS 28.75MB**（<400MB 门）。无被 kill 的探针。
- 自有进程：无固定端口占用（D3 HTTP 绑 `127.0.0.1:0` 后关闭）；跑完**无残留 verifier 进程**（`Win32_Process` 过滤 `probe_/_d1m_child/_run_vitest` = 0）。孤儿 **0**。
- 临时工作区（仅本 verifier 自建，已精确删除）：`tmp_d2` 0.23MB / `tmp_d1` 51.39MB / `tmp_d3` 72.96MB / `tmp_d1m` 533.73MB（见 `cleanup.json`）。清理按本自建路径精确删除，**未按进程名 kill、未触碰共享栈**。
- **共享栈 owner 前后不变**：核 23336=**37500**、桥 8770=**27576**、HSG 8779=**39180**；外部 dev 3004 前后均未监听（同基线）。未写共享 DB、未重启/停止任何共享面。

## 5. 交付物（均在 `test_reports/longrun_soak/verify/`）

- `VERIFY_REPORT.md`（本文件）
- `bench_verify.json`（D2/D3/D1-100k/D1-1M/L-KM/L-MSG/L-BM 聚合）
- `million_verify.json`（真 1M 盲复算）
- `pytest_verify.log`（172 passed 聚合）
- `cleanup.json`（自有资源清理、孤儿 0、共享栈前后一致）
- `samples/`（各探针日志 + pytest 分项 + vitest 独立日志）
- 探针源码：`probe_d2.py` / `probe_d3.py` / `probe_d1.py` / `probe_d1_million.py` + `_d1m_child.py` / `probe_lkm.py` / `probe_lmsg.py` / `probe_lbm.py` / `forestAuditBound.verify.test.ts` + `vitest.forest.verify.mjs` + `_run_vitest.py` / `_combine.py`

## 6. 边界声明

- 本报告为**独立 verifier 叶内复核结论**，**不宣称全局闭合、不是上线**；不含对人类活测价值裁决的替代。
- 未改任何业务代码；仅写 `test_reports/longrun_soak/verify/`。发现的报告滞后项（§3-1）已如实上报，未自行修改他人报告。
