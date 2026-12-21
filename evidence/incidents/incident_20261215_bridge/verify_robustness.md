# 独立复核报告 V5：叶 HK（内核快照/投影游标）与叶 HB（桥通道真值/healthz 稳健）

- 复核角色：独立复核叶 V5（对抗性，不采信实施方自述）
- 复核时间：2026-12-15 19:5x–20:0x（本地）
- 规划三问结论：Q1=是｜Q2=是｜Q3=否｜定档=L2（按上级指派范围执行，不另派发）
- 边界声明：**未修改任何生产代码**；仅新增/运行临时验证脚本（`%TEMP%/opencode/verify_v5/`）与本报告；未启停/终止任何进程；未访问真实 DB；未写 `public/**`、`.eureka/**`；未按名 kill。正式测试/脚本均经 `test_reports/_harness/test_entry_adapter.py`（单次 ≤120s）。
- 输入：两份变更档（HK task `ses_d868b9ff0ffeFRhMqMEdKQJRMw` / HB task `ses_d868b2e79ffe3EqdWz3Dm4suC4`）、前置复核 `verify_pool_deadlock.md` / `verify_kernel_f34.md` / `verify_blackbox.md`。实施方自述只作待验证假设。

---

## 〇、三值结论总表

| 对象 / 项 | 判定 | 一句话依据 |
|---|---|---|
| **HK 总体** | **GAP（低；核心指定场景 PASS，条件可接受）** | GAP-1/GAP-2 四字段完整性、锁序、R2-A/R2-B 指定反例均通过；但发现 **3 项残余语义缺口 + 1 项新的确定性反例（相同锚点重放丢事件）**，不阻断核心结论但不应称“绝对不丢”。 |
| HK · GAP-1/GAP-2 快照字段/stale | PASS（核心）+ GAP（低残余） | 缺失/异常/非 dict/畸形类型/锁忙/无缓存/池锁忙四字段恒在且类型正确；但畸形 status 缺 `stale`/非 bool 时被标 `False`，池锁忙完整缓存仍 `autoscaler_status_stale=False`，部分 `last_action` 缺子键仍保留且标新鲜。 |
| HK · 锁序 / healthz 非阻塞 | PASS | `_snapshot_locked` 无 autoscaler 调用；400/120/400/200 并发 storm 0.762s 无死锁；router.healthz 双锁被持 0.053ms、零额外 autoscaler 调用。 |
| HK · R2-A / R2-B（指定场景） | PASS（核心）+ GAP（低残余） | 老库补列幂等、旧游标缺锚点重扫不丢不重复；event_id+seq+type+data_hash 四分量校验有效；rewind/purge 同 rowid+同 event_id 不同内容均不丢；无 after_rowid 包装源 rewind/purge 全量重放水位/消息一致、不重复。**新反例：rewind 后精确重放相同锚点（同 id+seq+type+data）会被 O(1) 短路漏投影**。 |
| HK · 性能 O(新增) | PASS | 20k 事件 steady `catch_up` 中位 **0.062ms**（vm calls 1–2），追加 1 条 **1.44ms**，cursor 推进正确。 |
| **HB 总体** | **PASS（条件接受）** | 所有声称的 strict 通道出口/无 base/成功刷新均独立核对成立；healthz 恒 200、异常/慢诊断可降级；核心字段实时；worker 豁免既有测试通过。两项风险需主线程裁决/登记（单次超时→down；1s 诊断缓存陈旧窗），不阻断核心 PASS。 |
| HB · 通道真值 | PASS | `_request_json`（超时/连接失败/成功）、SSE/原生 SSE（超时/连接失败/成功/PoolTimeout）、`_tx_http_json`、`_tx_replay_raw_events`、strict 无 base、`kernel_backend_info(refresh/cached_only)` 全部按声明更新/不更新，实测输出见 §三。 |
| HB · 单次超时→down 风险 | **需主线程裁决（建议改 unknown 或阈值）** | 独立反例：单次 `ReadTimeout` 后 channel=down（新鲜），backend health 仍 True/state=up；healthz effective 输出 `kernelChannel=down` 同时 `kernel_backend.health=True/state=up`（自相矛盾）。不触发 P3 判死（f34/guardian 不据该字段判死；comm 将 down→slow 只升级），但健康面/blackbox 会瞬时报 down。 |
| HB · healthz 稳健 / 缓存 | PASS（附 1s 陈旧窗风险） | 所有诊断块异常/外层异常均 200；慢诊断 150ms 仍 200；核心字段 TTL 内实时；b7/f34 仅缓存健康态，失败不缓存、b7 failed→ok 即时恢复；但 running→failed/degraded 在 key 不变且 TTL 内最多返回 1s 旧 running（b7 仅以存在性+大小换 key，同尺寸改写同 key）。有界、非无限掩盖。 |
| HB · worker 槽豁免 | PASS | `parse_request` per-request 模式对 `/healthz` 跳过 `_acquire_worker_slot()`；`test_u0_bridge_status_starvation.py::TestHealthzWorkerExemption` 随子集通过（55 passed）。 |
| 保护面 / 活栈 | PASS（附并发外部写入） | 双方目标文件哈希与变更档一致；`public/**` 最新 14:05:29，cherry 最新 19:03:07，`event/purge.py` / `rewind.py` 未变；PID 24404/24692/40132 仍存活、启动时间早于两叶改动（未重启/未杀，新代码未加载）。`current-note.md` 19:58:02、`.eureka/**` 19:41–20:02 有他任务并发写，非两叶变更档范围。 |

**总体接受建议：HK 有条件接受（建议先小修两项残余：相同锚点重放 + stale 语义）；HB 有条件接受（单次超时语义需主线程/owner 裁决，缓存陈旧窗登记）。**

---

## 一、HK · GAP-1 / GAP-2 快照字段、stale 与锁序

### 1.1 代码实读（file:line）

- `modules/模块i_EurekaProkaryon/aep/pool.py:1291-1325` `_snapshot_locked()`：只构建 pool 块，**无任何 autoscaler 调用**（源码中 `autoscaler` 仅出现于 docstring；`.status(` 0 命中）。
- `pool.py:1328-1345` `_autoscaler_degraded_fields`：诚实降级（desired=n_target、current=n_current、cooldown=0、last_action 含全 6 子键）。
- `pool.py:1348-1384` `_complete_autoscaler_fields`：四字段类型校验/补全；`incoming_stale` 仅在 bool 时采用，否则 `not complete`。
- `pool.py:1387-1403` `_ensure_cached_autoscaler_fields`：缓存回退路径不触碰 autoscaler；字段非法才补；`existing_stale` 为 bool 且 complete 时保留。
- `pool.py:1405-1427` `_merge_autoscaler_status`：autoscaler 缺失/异常均归一化补齐；异常被吞不反噬健康面。
- `pool.py:1429-1518` `snapshot()` / `snapshot_nonblocking()`：合并均在池锁释放后；池锁不可得缓存/最小块路径**零 autoscaler 调用**。
- `modules/模块i_EurekaProkaryon/aep/autoscaler.py:589-600 / 728-803`：`_status_cache` 初始 `stale=False`；`_status_dict_locked` 返回 `stale=False`；`status_snapshot` 锁忙缓存降级 `stale=True`（:790）、无缓存兜底 `stale=True`（:802）。

### 1.2 独立验证与反例（脚本 `%TEMP%/opencode/verify_v5/hk_snapshot_verify.py`，run `20261215T120414Z_35800`，adapter PASS，1.115s）

结果摘要（详输出见 `test_reports/f40_test_adapter/runs/20261215T120414Z_35800/01_hk_snapshot_verify.py/stdout.log`）：

- **四字段恒完整/类型正确 PASS**：
  - autoscaler 缺失（sync/nb）、抛异常、返回 `None`/`list`/`{}`、bool/str/float 非法类型、缺 `last_action`、部分字段：四字段均存在，`desired/current/cooldown_remaining_ms` 为 int、`last_action` 为 dict、`autoscaler_status_stale` 为 bool，降级 reason 分别为 `autoscaler_unavailable` / `autoscaler_status_unavailable`。
  - autoscaler 锁忙：`snapshot_nonblocking()` 0.117ms 返回缓存 `desired=1`（live `_desired=7`）、`autoscaler_status_stale=True`；释放后 `0.117→fresh` 变 `desired=7`、stale=False。
  - 池锁忙：完整缓存 0.011ms 返回、`snapshot_stale=True`、零 autoscaler 调用；不完整缓存补齐 6 子键且 `autoscaler_status_stale=True`；无缓存最小块完整且 stale=True、零调用。
- **锁序 / 并发 PASS**：
  - 400 次 `snapshot_nonblocking` + 120 次 `snapshot` + 400 次 `run_once` + 200 次 `status_snapshot` + 各 100 次 4ms 持池锁/持 autoscaler 锁：总 **0.762s**，alive=[]、errors=[]，nb 最大延迟 **0.62ms**，sync 最大 103.86ms，run_once 47.82ms。
  - `RouterService.healthz()` 在 `pool._lock` 与 `autoscaler._lock` 同时被持时 **0.053ms** 返回 200，pool 块四字段完整、`snapshot_stale=True`、`autoscaler_status_stale=True`；预置缓存后锁持有期间零 autoscaler 调用（注：输出中的 `fake_autoscaler_calls=["status_snapshot"]` 为测试预置缓存那一次调用，非锁忙路径）。
- **残余 GAP（低，均已独立复现）**：
  1. **畸形 status 缺 `stale` 或 `stale` 非 bool → `autoscaler_status_stale=False`**：独立输出 `all_fields_no_stale.sync.autoscaler_status_stale=false`、`all_fields_nonbool_stale.sync...=false`。`pool.py:1379-1383` 的 `else: block[...] = not complete` 在四字段齐全时给 False，语义上未把“缺 stale 标记的畸形 status”当降级。建议 `else` 分支保守置 `True`（或不完整即 `True`）。
  2. **池锁忙“完整缓存”路径 `autoscaler_status_stale=False`**：测试构造缓存四字段完整且缓存内 stale=False，结果 `snapshot_stale=true` 但 `autoscaler_status_stale=false`（`pool.py:1400-1402` 保留 existing bool）。与 HK 变更档“`autoscaler_status_stale` 指 autoscaler 字段来自降级/缓存”的表述不一致（消费者若只看该字段会误认新鲜；但 `snapshot_stale=True` 已标整体缓存）。建议池锁不可得缓存路径统一置 `autoscaler_status_stale=True`，或在文档明确两者分工。
  3. **部分 `last_action` 不补子键**：返回 `{"action":"none","reason":"partial"}` 时 `last_action_keys={action:true,reason:true,ts_ms:false,from_n:false,to_n:false,migration_count:false}` 且 `autoscaler_status_stale=false`；与变更档“`last_action` 为 dict（含 action/reason/ts_ms/from_n/to_n/migration_count）”形状声明不完全一致。测试 `test_gap1_partial_autoscaler_status_is_completed_with_types` 也固化了该保留行为，建议至少标记 stale 或补全子键。

### 1.3 结构性备注（非本轮新增）

- 正常调用路径 `snapshot()` 在 `with self._lock` 结束后才合并 autoscaler，无 `pool._lock -> autoscaler._lock` 嵌套。若外部调用方**已持 `pool._lock`** 再调同步 `snapshot()`，因 `RLock` 可重入仍会出现 `pool -> autoscaler` 嵌套；当前生产无该调用点（同 V4 备注），本次修改未恶化。

---

## 二、HK · R2-A / R2-B 投影游标、迁移与性能

### 2.1 代码实读（file:line）

- `readmodel/projector.py:226-233` DDL 增列 `last_seq/last_type/last_data_hash`；`:752-766` `_ensure_projection_cursor_columns` 在 `__init__`（:660-665）执行，PRAGMA + ALTER ADD COLUMN，幂等；`:768-773` 建单行游标。
- `projector.py:327-354` `_anchor_data_hash`（SQL 原始 data 串与解析 dict 统一 canonical sha256）与 `_build_event_anchor`；`:467-480` `event_anchor_at_rowid`（读 event_id/seq/type/data 计算完整锚点）。
- `projector.py:973-1007` `_cursor_state_is_valid`：`rowid>0` 必须四分量全等，缺行/缺锚点/复用/任意分量不同即 False；`:1014-1028` `_probe_accepts_after_rowid`；`:1030-1149` `_catch_up_sql`：
  - 短路面（:1039-1048）`cursor_rowid == signal && anchor valid`；
  - 每轮锚点校验（:1060-1063），失效重置 `after_rowid=0`；
  - R2-B 全量回退 `full_replay_fallback`（:1076-1080）经 `_iter_unprojected()`（水位过滤）全量重放，再写 `tx_signal` 锚点（:1107-1123）；
- `projector.py:2205-2307` `rebuild_all`：热面在写事务内取信号/事件/落游标；冷面/外源游标重置 `(0, None)`。
- `event/rewind.py`、`event/purge.py` 未改（sha 见 §五）。

### 2.2 独立验证与反例（脚本 `%TEMP%/opencode/verify_v5/hk_projector_verify.py`，run `20261215T120635Z_39316`，adapter PASS，2.139s；临时库仅在 `%TEMP%/verify_v5_projector_*`，测完删除）

| 场景 | 实测结果 | 判定 |
|---|---|---|
| 老库 `rm_projection_cursor` 缺 3 新列 + 旧游标行缺锚点 + 有 2 条未投影尾事件 | 重开后列变为 `id,last_rowid,last_event_id,last_seq,last_type,last_data_hash`；首次 `catch_up={applied:2}`（仅尾巴），cursor rowid=7 且完整锚点；消息 6 条与账本一致；二次=0；再次重开列幂等、三次=0、vm calls=3（O(1)） | **PASS**：ALTER 幂等、安全重扫不丢不重、不无限重扫 |
| 锚点四分量校验 | base valid=True；分别篡改 event_id/seq/type/data_hash 均 False；旧行缺 seq/type/hash=False；多字段篡改=False | **PASS**（代码 + 实测覆盖 event_id+seq+type+data_hash） |
| rewind 后复用游标 rowid + 同 event_id 但内容改变 | `rewind removed=2`；row5 event_id 与旧相同 True；`catch_up={applied:2}`；msgs/expected 均 `[msg_u1,msg_a1,msg_u3,msg_a3]`；next=0 | **PASS** |
| purge 后复用游标 rowid + 同 event_id 但内容改变 | `removed=3`；row5 同 id=True；`catch_up={applied:3}`；msgs/expected 均 `[u1,a1,u2,a2]`；next=0 | **PASS** |
| R2-B 无 `after_rowid` 包装源（有 max_rowid/anchor 回退）rewind | `catch_up={applied:2}`；cursor rowid=5 完整锚点；msgs/expected 一致；水位 `{agg:4}`；next=0 | **PASS** |
| R2-B 同包装源 purge | `removed=2`；回填至旧 cursor rowid=7；`catch_up={applied:2}`；msgs/expected 一致；水位 `{agg:6}`；被 purge 会话消息=[]；next=0 | **PASS** |
| 性能：20k 事件 | 首次 applied=20000/379.51ms；steady ×7 `[0.62,0.097,0.068,0.062,0.06,0.059,0.056]ms` 中位 **0.062ms**，vm calls `[1,2,1,2,2,1,2]`；追加 1 条 applied=1/1.44ms；cursor=20001 完整锚点 | **PASS**（O(新增)/O(1)） |
| **新反例：rewind 后精确重放相同锚点** | rewind 删 rows4,5；行4 为 u3；行5 为与旧行5 **完全相同 event_id/seq/type/data**（`identical_anchor=True`, max=5=旧 cursor）；`catch_up` 因 `cursor_rowid == signal && anchor valid` 直接短路 `{applied:0}`；msgs 仅 `[msg_u1,msg_a1]` 缺 u3/a2（`loss_before_reset=true`）；手工把 cursor 归零后 `catch_up={applied:2}` 恢复 4 条 | **GAP（低，残余）**：锚点设计无法区分“同 id 同内容重放”与旧代；需 rewind/purge 同事务归零 cursor 或引入 rowid 代际 token |
| 残余探针：无 max_rowid、plain dict 包装源 | 首次 applied=5 但 cursor 保持 rowid=0；rewind 后 `catch_up={applied:2, skipped_out_of_order:3}`；msgs 正确；next `{applied:0, skipped_out_of_order:5}`；cursor 永远 0 | **残余（低，非生产）**：不丢事件但每次都全量扫描且游标不推进；`_ledger_rowid_signal` 无 max_rowid 时走 probe() 路径 |

**结论**：HK 对变更档明确要求的 GAP-1/GAP-2/R2-A（同 rowid+同 event_id 不同内容）/R2-B（无 after_rowid 包装源 rewind/purge）均已达到；但“rewind/purge 两路径都不丢”仍有**同内容同 id 精确重放**这一确定性反例（概率低、需显式复用 event_id 且恰好填满回退 rowid），建议作为残余登记，若要求零反例则需在删除侧同事务归零游标（`event/purge.py` 为他任务在改，需协调）或加代际计数。

---

## 三、HB · 严格通道真值全出口核对

### 3.1 代码实读（file:line）

- `u0_kernel_adapter.py:860-875` `mark_strict_kernel_channel_down`：timeout=True 仅写 `_channel_state("down")`，不改 backend health；timeout=False 且 resolved 时同时 `_set_backend_health(False)`；仅 strict 生效。
- `:511-523` `kernel_backend_info(refresh=True)` strict 无 base → health=False + `_channel_state("down")`；`cached_only=True` 只读不写 channel（:1590 附近单测亦证）。
- `:679-681` `resolve_shared_kernel_endpoint` strict 无 base → down；`:682-689` 健康探测 false→down/absent，success→up。
- `:1213-1242` `_ensure_strict_ready`：无 base/非法 base/cached False/fresh probe False 均 down；cached True / fresh True 均 mark up。
- `:1665-1717` `_request_json`：strict 前置门；超时→timeout down；连接失败→reanchor（strict 内 `:1106-1120` 先记 down+health False 再节流）；2xx→up。
- `:2896-2934` `connect_event_stream`：超时（首连/重锚后）→timeout down；`PoolTimeout` 不记 down；连接失败 reanchor→down；2xx→up；非 2xx 不记 down。
- `:2971-2997` `connect_native_event_stream`：超时→timeout down；连接失败→down+health False；2xx→up。
- `:4233-4245` `_tx_http_json`：超时→timeout down；连接失败→down+health False；status<400→up。
- `:4410-4477` `_tx_replay_raw_events`：strict 前置门；httpx 超时→timeout down；连接失败→down+health False；成功结束→up（流内 0.5s idle 读超时走 `asyncio.TimeoutError` 分支 break，不记 down）。

### 3.2 独立验证（脚本 `%TEMP%/opencode/verify_v5/hb_channel_healthz_verify.py`，run `20261215T120845Z_30252`，adapter PASS，2.711s）

实测出口结果（均基于假 client，无真实网络）：

| 出口 | 异常/结果 | channel | backend health | checkedAt 刷新 |
|---|---|---|---|---|
| `_request_json` 超时 | KernelTimeoutError | down | True（保护业务门） | True |
| `_request_json` 连接失败 | KernelConnectionError | down | False | True |
| `_request_json` 2xx | dict | up | True | True |
| `_tx_http_json` 超时 | KernelTimeoutError | down | True | True |
| `_tx_http_json` 连接失败 | KernelConnectionError | down | False | True |
| `_tx_http_json` 200（legacy） | tuple | up | 不涉及 | True |
| `_tx_replay_raw_events` 超时 | KernelTimeoutError | down | True | True |
| `_tx_replay_raw_events` 连接失败 | KernelConnectionError | down | False | True |
| `_tx_replay_raw_events` 成功（legacy） | (events,True,False) | up | 不涉及 | True |
| `connect_event_stream` 超时 | KernelTimeoutError(SSE_CONNECT_TIMEOUT) | down | True | True |
| `connect_event_stream` PoolTimeout | KernelTimeoutError(SSE_POOL_TIMEOUT) | **up（不记 down，符合声明）** | True | True |
| `connect_event_stream` 成功（legacy） | EventStreamHandle | up | True | True |
| `connect_native_event_stream` 超时 | KernelTimeoutError | down | True | True |
| `connect_native_event_stream` 连接失败 | KernelConnectionError | down | False | True |
| `connect_native_event_stream` 2xx legacy | EventStreamHandle | up | 不涉及 | True |
| strict 无 base `resolve` | `(None,"absent")` | down | — | True |
| strict 无 base `kernel_backend_info(refresh=True)` | `state=down, health=False` | down | — | True |
| strict 无 base `cached_only=True` | `state=down, health=False`，`same_channel_obj=True` | 不变 | 不写 | 不变 |
| strict 有 base probe False/True | health/state 与 channel down/up 一致 | down/up | False/True | 刷新 |
| strict resolve 成功/probe False | `(23336,"explicit")`/`(None,"absent")` | up/down | backend True/False | 刷新 |

- **无 config→down/unknown 一致性**：strict 无 base 在 `resolve` / `kernel_backend_info(refresh)` / `_ensure_strict_ready` 均为 `down`；`cached_only` 读路径返回 `down/false` 且不伪造 channel/checkedAt；非 strict 默认未观测为 unknown（既有语义）。PASS。
- **`effective_kernel_channel_block` 矩阵**（11 组）：backend down/health False/state down 覆盖 up→down（source=healthz_guard:kernel_backend_down）；stale>60s 无证据→unknown（source=healthz_guard:channel_stale_without_backend_evidence）；stale+health True 保留 up；up fresh 保留；checked=0 且无证据→unknown；down/unknown 不改写；非法/ bool checkedAt 安全降为 unknown/0/null。PASS，与 healthz 顶层/comm 一致（既有 39 tests + 厂内测试）。
- **关键风险 R-HB-1（单次超时→down）**：独立构造 strict 后端健康缓存为 True，`_request_json` 注入 ReadTimeout 后：`channel={status:"down", checkedAt 新鲜}`、`kernel_backend(cached_only)=health:true,state:"up"`、`effective={status:"down", source:"kernel_channel"}`，**同一 `/healthz` 载荷出现 `kernelChannel=down` + `kernel_backend.state=up/health=true` 矛盾**（输出 `contradiction_channel_down_backend_up: true`）。
  - **判断：不建议维持“单次超时即 down”，建议改为 `unknown`（如 source=`kernel_channel_timeout`）或阈值化（连续 ≥2 次超时 / 跨越 backend TTL 再 down）**。理由：正常慢核时 30s SSE 建连超时、5s terminal replay 超时或 300s 读超时都会瞬时打 down，健康面/blackbox 会显示 fresh down 而 backend 仍 up；与 P3「slow≠dead」张力。**不构成 P3 判死冲突的证据**：`f34_eureka_guard` 的 `f34_to_kernel` 使用独立 `/healthz` HTTP 采样（`f34_eureka_guard.py:774-878`，只看 HTTP/对象），不解析 `kernelChannel`；`kernel_guardian._deep_health_ok` 消费的 `comm.bridge_to_kernel` 由 `comm_healthz_block` 将 down 映射为 `slow`，调用方 `_escalate_slow` 只升级、不 respawn/terminate（`kernel_guardian.py:3244-3249`）。因此这是**健康面/观测语义风险（低–中）**，非判死越界；成功请求随后 `mark_kernel_channel_up` 即恢复 up。

---

## 四、HB · `/healthz` 稳健与诊断缓存

### 4.1 代码实读

- `u0_http_bridge.py:4520-4544` `_healthz_diag_cached`：仅缓存 `cacheable(value)` 为真结果；TTL 内命中返回浅拷贝；超 64 键 clear；key=None 或 TTL<=0 直通。
- `:4547-4581` `_healthz_file_sig` 仅 `isfile/getsize`（避开 bridge 源码 stat/mtime 禁用模式）；b7 key=dir+engine+文件存在性/大小；f34 key=mode+pidfile/heartbeat 路径（不含文件内容/指纹）。
- `:10120-10161` `_handle_healthz` 外层保险：任何未预期异常→200 最小核心载荷（`kernelChannel=unknown`, `source=healthz_fallback`, `healthz_error`），finally 记录 ≥500ms warning。
- `:10163-10360` `_handle_healthz_impl`：核心字段实时；b7/f34 走缓存（cacheable 仅 running 且 enabled；b7 state!=failed）；kernel_backend/build/kernel_timing/comm/D2/index/governance 均 try/except 降级 200。
- `:7772-7793` per-request 模式下 `/healthz` 不取 worker 槽；`u0_capacity_params.py:192` `BRIDGE_HTTP_KEEPALIVE` 默认 True。

### 4.2 独立验证（同 run `20261215T120845Z_30252` + 既有测试）

- **恒 200**：所有诊断块同时抛 `RuntimeError("diag boom")` → status=200，`b7.state=failed`、`f34_guard.reason` 带 boom、`kernel_backend.state=unknown/error`、`build.error` 记录；`effective_kernel_channel_block` 抛错→外层 fallback 200，`kernelChannel=unknown`, `kernelChannelSource=healthz_fallback`, `healthz_error` 记录；b7 慢诊断 sleep 150ms→200（150.7ms）。PASS。
- **核心字段实时**：同一 TTL 内第一次 kb up/channel up、第二次 kb down/channel down（未清缓存），输出 `kernelChannel=down`、`kernel_backend.state=down`、`checkedAt=expected`。PASS。
- **缓存陈旧反例（有界 ≤1s）**：
  - b7 先 running 入缓存；同 key 下底层改 failed（及真实文件同尺寸改写时 `_healthz_file_sig` 同为 `present:10`）→ TTL 内仍返回 `running`；TTL 过期后返回 `failed`；`failed→ok` 不缓存故即时返回 ok（`b7_failed_then_ok_immediate=running`）。
  - f34 先 running 入缓存；虽 running→degraded/停，key 仍相同→TTL 内返回 `running`；TTL 过期后 degraded。
  - 缓存安全：返回值浅拷贝防外部篡改（`shallow_copy_safe=true`）；100 key 后长度 36（clear 策略有界，≤65）。
  - 结论：**不会无限隐瞒故障；但最多 1s（默认 TTL）返回旧 running/ok；b7 同尺寸内容变化不换 key、f34 完全不看文件内容**。若产品要求“停转即时可见”，需缩短 TTL 或加内容/心跳指纹（注意既有 `test_u0_blackbox` 禁 `os.stat` 约束，需另辟安全指纹）。
- **worker 槽豁免**：代码确认 `parse_request` 跳过 `/healthz`；`TestHealthzWorkerExemption` 随 `test_u0_bridge_status_starvation.py` 运行通过（在 run `20261215T120023Z_40228` 的 55 passed 内；其 2 个失败均为既有非本轮项，见 §六）。

---

## 五、保护面 / 并发 / 活栈核验

### 5.1 目标文件指纹（复核结束时；与变更档“改后”完全一致）

| 文件 | 大小 | mtime | SHA256 |
|---|---:|---|---|
| `aep/pool.py` | 81387 | 2026-12-15 19:33:30 | `C61FDE5F5E98E0946A9C3084D76DDBF46F51B69628C8578379C0F509D1672750` |
| `aep/autoscaler.py` | 38877 | 2026-12-15 19:33:06 | `A33B82C5783CC21448C168FD11841314BF888EBCE56C9AAFB70A6FD0CEBE39C1` |
| `aep/test_pool_autoscaler_lock_order.py` | 20872 | 2026-12-15 19:32:04 | `1215AD258449D49D19FD5FFD4D3E2F7778FFB84E09426F64B1659F925A25685E` |
| `readmodel/projector.py` | 126306 | 2026-12-15 19:36:04 | `780B282084A62A99EF7D9251A489E0253B5CF20BEBC40A146FDA97C1F1295707` |
| `readmodel/test_leafK_incremental_cursor.py` | 36365 | 2026-12-15 19:38:13 | `ABBCB2FA30568F1DA3BC9B6F071E34D40DD1EF3FD35FC445B7ABAD354F51F918` |
| `u0_kernel_adapter.py` | 267907 | 2026-12-15 19:37:44 | `A36F7AE22F8B4C8580753D289E674667B9FF426AA996B937DAD9A847AEC0D801` |
| `u0_http_bridge.py` | 633321 | 2026-12-15 19:44:10 | `999C39C2DC31AA6A0FAE629489AAB1F661BE70C0B2531B758FAC456C79D30574` |
| `test_healthz_channel_truth.py` | 38045 | 2026-12-15 19:36:46 | `156F695EADB9EEC02233224F9855D23ABA09E1545498C220265CD6818BB73DE2` |

### 5.2 保护面与并发

| 路径 | 当前状态（复核期） | 结论 |
|---|---|---|
| `public/**`（98 文件） | 最新 mtime **2026-12-15 14:05:29** `public/schema/CHANGELOG.md` | 两叶窗口前，未改 |
| `event/rewind.py` | mtime 2026-12-13 15:44:29，sha `24C264B473D766802372B6F1CBADACDBA33A05F91869D7E8449A11420846A1B0` | 未改，与 HK 档一致 |
| `event/purge.py` | mtime 2026-12-14 18:31:49，sha `0ABFA930B0CE390AF7A91EF4AF9C062FB31DC9B0F3AACD20C17280F603FA640F` | 未改，与 HK 档一致（他任务在改文件未受本批影响） |
| `cherry-studio-v1.9/src`（3654 文件） | 最新 mtime **2026-12-15 19:03:07**（`prokaryonProviderContract.test.ts`） | 早于 HK/HB 改动，未改 |
| `current-note.md` | 复核首见 18:36:54 `091215C7…`；复核结束变为 **19:58:02 `BF0AD775…`**（516989B） | 晚于 HB 交接 19:51；属他任务/主线程并发写，不归因 HK/HB；与两叶“未写 current-note”自述不冲突 |
| `.eureka/**` | `anyaforger-full-wiring` 固定文件 19:39–19:41；`.anchors/state/…opencode-go-provider…json` 20:02:45 | 他任务锚点/治理写入；非 HK/HB 变更档写面。无基线，不能绝对排除，但路径/文件名与两叶无关 |
| 本复核写入 | 仅 `test_reports/incident_20261215_bridge/verify_robustness.md`、adapter 证据目录、`%TEMP%/opencode/verify_v5/` | 未改生产代码 |

### 5.3 活栈进程（未启停/未杀）

- PID **40132** `start_dev.py --target chatbox --renderer prebuilt --foreground`：创建 **2026-12-15 17:58:24**
- PID **24692** `-m 模块0_核适配层.u0_http_bridge`：创建 **2026-12-15 17:58:36**
- PID **24404** `modules/模块i_EurekaProkaryon/session/server.py --port 23336`：创建 **2026-12-15 18:26:53**
- 三者复核开始与结束均在存活，创建时间早于 HK/HB 目标文件 mtime（19:32–19:44）→ **未重启、未终止；新代码尚未加载**。本叶未做任何进程操作。
- 进行中 `current-note.md` / `.eureka` 的 mtime 变化属其他任务并发活动，非本叶写入。

---

## 六、独立测试执行记录（均经唯一入口 adapter；单次 ≤120s）

| 套件/脚本 | run_id | 结果 |
|---|---|---|
| `aep/test_pool_autoscaler_lock_order.py` | `20261215T115945Z_31072` | **9 passed in 0.14s**（adapter PASS） |
| `readmodel/test_leafK_incremental_cursor.py` | `20261215T115946Z_28788` | **13 passed in 21.12s**（PASS） |
| `test_healthz_channel_truth.py` | `20261215T115947Z_10572` | **39 passed in 2.15s**（PASS） |
| `readmodel` 套件 | `20261215T120020Z_26948` | **107 passed in 36.67s**（PASS） |
| `event/test_rewind.py + test_leafA_rewind_axes.py + test_event.py` | `20261215T120021Z_7660` | **33 passed in 3.12s**（PASS） |
| 桥子集1：`test_u0_blackbox + test_u0_bridge_status_starvation + test_u0_b7_guard_healthz + test_m17_comm_healthz_block + test_w2_healthz_prewarm_decouple + test_u0_kernel_reanchor` | `20261215T120023Z_40228` | **2 failed, 55 passed, 34 subtests passed in 26.30s**；失败=既有 `test_no_stat_mtime_anywhere_in_bridge_source`（`u0_http_bridge.py:4681 os.stat` 他任务既有）与 `test_m17_comm_healthz_block`（`bridge_to_kernel.rtt_ms=None != 12.5` 既有覆盖缺陷），与 HB 档登记一致 |
| `aep/test_autoscaler + test_health_debounce + session 3 文件 -k "not real_process and not real_shards"` | `20261215T120135Z_23860` | **74 passed, 3 deselected in 1.46s**（PASS） |
| 桥子集2：`test_u0_http_bridge + test_f702_yellow_bridge_semantics` | `20261215T120137Z_8008` | **1 failed, 95 passed in 79.36s**；失败=既有 `test_brg011_checkpoint_decodes_query_and_delegates` fake 缺 `session_id`，与 HB 档一致 |
| 桥子集3：`test_u0_kernel_backend_r13_5 + test_f37_w1_kernel_identity + test_f37_bridge_liveness` | `20261215T120138Z_25132` | **1 failed, 65 passed in 74.24s**；失败=既有 `test_d2_send_prompt_registers_turn_after_kernel_200` fake 缺 `location`，与 HB 档一致 |
| `session/test_leafK_read_hotpath.py` | `20261215T120140Z_25952` | **7 passed in 13.38s**（PASS） |
| 自建脚本 `hk_snapshot_verify.py` | `20261215T120414Z_35800` | adapter **PASS**（1.115s），输出见 §一/§二 |
| 自建脚本 `hk_projector_verify.py` | `20261215T120635Z_39316` | adapter **PASS**（2.139s），输出见 §二 |
| 自建脚本 `hb_channel_healthz_verify.py` | `20261215T120845Z_30252` | adapter **PASS**（2.711s），输出见 §三/§四 |

临时脚本：`%TEMP%/opencode/verify_v5/{snapshot.py,run_pytest.py,hk_snapshot_verify.py,hk_projector_verify.py,hb_channel_healthz_verify.py}`；所有 temp DB 在 `%TEMP%/verify_v5_*` 下，已删除（或随 finally 清理）。未使用真实 DB/活栈写入路径。

---

## 七、残余 / 需主线程转裁决或转他组

### 需主线程/人类裁决

1. **HB R-HB-1 单次请求超时→down**：当前与 `kernel_backend.health=True` 并存时 `/healthz` 输出 `kernelChannel=down` + `kernel_backend.state=up/health=true` 自相矛盾；建议改为 `unknown` 或要求阈值（≥2 次超时/跨 TTL）后 down。若接受现状，需登记为“观测面可短时误报 down，成功即恢复；不参与判死链”。
2. **HK 残余 GAP 是否本批小修**：
   - `pool.py` stale 语义：畸形 status 缺/非 bool `stale` → 应 `autoscaler_status_stale=True`；池锁忙完整缓存路径也建议 `True`（或文档明确 `snapshot_stale` 已覆盖）；部分 `last_action` 子键补齐。
   - 投影游标 **相同锚点重放**反例：建议在 `rewind.py` / `purge.py` 同事务归零 `rm_projection_cursor`（`purge.py` 为他任务在改，需跨线协调），或加 rowid generation 锚点；否则“不丢”仅在“不同内容/不同 id”前提成立。
3. **HB 诊断缓存 1s 陈旧窗**：b7/f34 running→故障最多滞后 1s；若可接受即登记；若要求即时需另设计安全指纹/缩短 TTL（注意不能新增违反既有 `test_u0_blackbox` 禁 `os.stat` 的调用）。

### 转他组（既有、非本两叶引入）

- `comm_healthz_block._fill`（`u0_http_bridge.py:4397-4410`）在 `status` 非空时用最小 dict 覆盖 `bridge_to_kernel` 丢 `comm_health.report_rtt`（`test_m17_comm_healthz_block` 稳定失败）→ bridge owner。
- `u0_http_bridge.py:4681/4685` 既有 `os.stat` 命中 `test_u0_blackbox` N2 禁模式 → 既有/他任务来源。
- `test_f37_bridge_liveness.py` fake `_fake_send_prompt` 缺 `location`、`test_f702_yellow_bridge_semantics.py` fake 缺 `session_id` → 测试与 handler 签名同步（既有）。
- `current-note.md`（19:58:02）与 `.eureka/**`（19:41–20:02）并发更新 → 主线程/Homura 核对归属。

### 重启加载建议

- 当前活栈（内核 PID 24404 启动 18:26:53、桥 PID 24692 启动 17:58:36）均早于 HK/HB 目标文件 mtime（19:32–19:44）→ **新代码/新行为尚未生效**。建议主线程在合适窗口按 `STARTUP.md` 受控重启核/桥（勿在本复核中执行）；重启后复验 `/healthz` 字段与桥通道真值。本叶未启停任何进程。

---

# 第二轮复验（2026-12-15 20:1x–20:3x 本地；独立复核叶 V5）

> 对象：HK2（task `ses_d866080e2ffe9pDNgML4Kaag4t`：pool stale fail-closed / `event/rewind.py` 游标归零 / `projector.py` `fresh_with_existing_watermarks`）与 HB2（task `ses_d866064b7ffebUuW6t2v44flEI`：超时出口改 `unknown` / `effective` down+backend-up 护栏）。**仍不采信实施方自述**；未修改任何生产代码；未启停进程；未碰真实 DB；仅新增/运行 `%TEMP%/opencode/verify_v5/` 临时脚本与 adapter 证据目录。

## 〇、二轮三值结论

| 对象 | 最终三值 | 一句话结论 |
|---|---|---|
| **HK2** | **PASS（可接受；附已知残余）** | 上轮三项残余回修（stale fail-closed、rewind 同事务归零游标、R2-B `fresh_with_existing_watermarks`）均独立复核成立；上轮两个反例（相同锚点精确重放、缺/非 bool/池锁忙缓存 stale）均已修复。残余仅剩 **`event/purge.py` 同型精确重放**（未改、需跨线/转 owner；本叶独立复现）与 rewind 后一次性 O(全量) 扫描成本（有界）。 |
| **HB2** | **PASS（可接受；附低风险残余）** | 5 个超时出口 + 兼容参数全部改为 `unknown` 且不改 backend health；连接失败/无 base 仍 `down` 一致；`effective` 护栏使 `down + backend up` 不再出现在 healthz 同一载荷；无组合违反。残余：`_consume_event_stream` 帧读超时（`u0_kernel_adapter.py:3067`）未写 `unknown`（保持原状，不产生 down+up 矛盾）；SSE `PoolTimeout`/HTTP 非 2xx 不写 channel、1s 诊断缓存陈旧窗仍登记。 |

## 一、HK2 复验

### 1.1 代码实读（file:line）

- `aep/pool.py:1348-1371` `_normalize_last_action`：六子键补全 + 类型校验，缺/非法视为不完整；`:1373-1408` `_complete_autoscaler_fields`：`autoscaler_status_stale = not (incoming_stale is False and complete)`；`:1410-1425` `_ensure_cached_autoscaler_fields`：池锁忙缓存路径一律 `autoscaler_status_stale=True` + `last_action` 补全；无 autoscaler 调用。
- `event/rewind.py:123-171`：`rewind_events` 末步 `_reset_projection_cursor(conn)`；`_has_table` 表不存在跳过；按 `PRAGMA table_info` 仅置存在列为 0/NULL（旧库无新列也安全）；由 `EventStore.rewind`（`event/store.py:857-893`）同一 `BEGIN IMMEDIATE` 事务调用，异常整体 rollback。
- `readmodel/projector.py:1064-1084`：新增 `fresh_with_existing_watermarks = is_fresh and self._rm_has_watermarks_locked()`；`full_replay_fallback = (needs_rescan or fresh_with_existing_watermarks) and not use_legacy_rescan and not probe_accepts_after_rowid`。新库空水位不触发；冷重建/rewind 后已有水位的包装源走 `iter_events` 全量重放并按水位过滤。

### 1.2 上轮反例重跑（自建脚本 `hk2_round2_verify.py`，run `20261215T123241Z_36212`，adapter PASS，2.193s）

- **① 相同锚点精确重放（独立构造）**：
  - 5 事件（created/u1/a1/u2/a2，seq0..4，row1..5）投影后 `rewind(seq3)`：`removed_events=2, new_head_seq=2`；游标立即为 `rowid=0, event_id/seq/type/data_hash 全 NULL`；rm 消息 `[msg_u1, msg_a1]`。
  - 重新追加与旧 row4/row5 **完全相同 event_id+seq+type+data** 的事件（新 row5 与旧 row5 `anchor_identical=true`，max rowid=5）后 `catch_up={applied:2, skipped_out_of_order:0}`，cursor 恢复到 rowid=5 完整锚点，msgs `[msg_u1,msg_a1,msg_u2,msg_a2]` 与账本一致，next `catch_up=0`。**上轮确定性丢事件反例已消除。**
- **② autoscaler 缺 stale / 非 bool / 池锁忙缓存 fail-closed**：
  - 矩阵：`stale_missing / stale_none / stale_str_false / stale_int_0 / stale_int_1 / stale_true` → sync 与 nonblocking 均 `autoscaler_status_stale=True`；`stale_false_complete` → `False`（唯一新鲜路径）；`stale_false_partial_la`（`last_action={"action":"none"}`）→ `True`，且 `last_action` 自动补全 6 子键；`stale_false_bad_desired=True` → `True`。所有路径四字段均存在、`desired/current/cooldown_remaining_ms` 为 int、`last_action` 为 dict 含全 6 子键。
  - 池锁忙完整缓存（缓存内 stale=False）：返回 `snapshot_stale=True`、`autoscaler_status_stale=True`、`last_action` 6 键、`autoscaler_calls=[]`；部分 `last_action` 缓存补齐 6 键（缺键 reason 保留原 action/reason、其余默认补 0/1）；无缓存最小块完整 stale=True 零调用。

### 1.3 rewind 改动安全性（同一 run）

| 场景 | 实测结果 | 判定 |
|---|---|---|
| 冷库无 `rm_projection_cursor` 表（从未初始化 projector） | 表不存在 true；`rewind={removed_events:2,new_head_seq:2}` 成功；事件剩 3 行 | PASS（幂等跳过） |
| 老 schema 游标表（仅 `id,last_rowid,last_event_id`）+ row(1,5,'evt_old') | rewind 成功；之后 `row_after=[0, null]`；列未增（`id,last_rowid,last_event_id`） | PASS（列缺失容错） |
| 游标表存在但 0 行 | rewind 成功 | PASS |
| 事务原子性：`BEFORE UPDATE ON rm_projection_cursor` 注入 `RAISE(ABORT)` 强制归零失败 | 抛 `IntegrityError: injected_cursor_failure`；回滚后 `event` 仍 5 行、cursor 仍 `(5, evt_..., seq4, ...)`、`rm_watermark` 仍 4、消息仍 4 条 | PASS（同事务回滚无半删） |
| 正常 rewind 后**20k 事件**首次 `catch_up`（含另一 agg B 保护） | `rewind` 删 2；cursor=0；catch_up `{applied:2}` **9.61ms**（vm calls 2403，一次性 legacy 扫描）；msgs A=`[new_u,new_a]`、B=`[b_u,b_a]` 未重放/未丢；cursor=20005 完整锚点；next `catch_up=0` **0.633ms** | PASS（有界一次全扫，之后恢复 O(1)） |
| `fresh_with_existing_watermarks` 新库首次/冷重建/包装源 | ① 新库 default：first applied=5 且 `iter_events_calls=0`，second=0、iter_calls=0；② 新库 wrapper（无 after_rowid/无 legacy）：first applied=5、iter_events_calls=0、cursor=5、msgs 正确；③ 冷面滞后重建（首 3 条）+ wrapper：rebuild replayed=3、cursor=0、wm=2；catch_up `{applied:2}`、本次 iter_events delta=1、cursor=5、msgs 完整；next=0 且 iter_events 不再增 | PASS（新库不误触发；冷重建补齐不重复） |

### 1.4 新引入风险评估

- **rewind 归零游标会令下一次 catch_up 做一次全表 legacy 扫描**（默认源、水位非空时；20k 实测 9.61ms/2403 VM calls vs steady 0.633ms；按本工程 715k 历史量级预计一次 ~0.1–0.4s，基于上轮 perf 副本量级；未改真实 DB）。**语义正确、仅一次、之后 O(1)**；属于可接受的有界成本，若未来需要可考虑 per-aggregate 游标/代际 token。并发下 `EventStore.rewind` 持 `BEGIN IMMEDIATE` 与 projector 写事务互斥，无新竞态；旧 schema/冷库/空表/失败回滚均已验证。
- **`fresh_with_existing_watermarks`**：新库首次不触发（默认源/包装源 `iter_events_calls=0`）；冷重建后包装源恰好一次 `iter_events` 重放并按水位过滤，cursor 落到完整锚点后不再重复；未发现回归。
- **仍存在的同型残余（不在 HK2 任务写面）**：`event/purge.py` 不归零游标。独立构造（脚本 `purge_same_anchor_verify.py`，run `20261215T123653Z_2572`，adapter PASS）实测：交错布局 A(row2 created/A seq1 user) + B(row1/3/5，B row5 = seq2 message.assistant evt_X data D) 投影 cursor=5；`purge_session(B)` 删 3 行，cursor 仍 `(5, evt_X)`；向 A 追加下一 seq=2 事件恰好复用 row5 且复用 `evt_X`+同 type/data（四分量完全相同）→ `catch_up={applied:0}`，msgs A 仅 `[a_u1]` 而期望 `[a_u1,a_a1]`（`loss_before_reset=true`）；手工归零 cursor 后 applied=1 恢复 `[a_u1,a_a1]`。**此残余已独立坐实**，应按 HK2 档建议转 purge owner/跨线协调（在 `purge_session` 同事务重置 `rm_projection_cursor`，复用表存在/列容错逻辑）。

## 二、HB2 复验

### 2.1 代码实读（file:line）

- `u0_kernel_adapter.py:860-872` `mark_strict_kernel_channel_unknown`：仅 strict，写 `_channel_state("unknown")`，不置 down、不改 `_BACKEND_HEALTH`；`:875-894` `mark_strict_kernel_channel_down(timeout=True)` 委托 unknown；非 strict 直接 return。
- 超时调用点全部核对：`:1689-1691` `_request_json`、`:2926-2928` `connect_event_stream` 首连、`:2939-2941` 重锚后、`:3005-3007` `connect_native_event_stream`、`:4257-4259` `_tx_http_json`、`:4485-4487` `_tx_replay_raw_events` 均 `mark_strict_kernel_channel_unknown()`；连接失败 `:3009/:4261/:4489` 与 strict reanchor 仍 `mark_strict_kernel_channel_down()`。
- `u0_http_bridge.py:4439-4485` `effective_kernel_channel_block`：新增 `status=="down" and kb_health is True and kb.state=="up" → unknown`（source `healthz_guard:channel_down_backend_up`）；raw `unknown` 保持 unknown；原有 up+backend-down / stale 规则不变。

### 2.2 独立验证（自建脚本 `hb2_round2_verify.py`，run `20261215T123417Z_22244`，adapter PASS，2.695s）

| 出口/情形 | 实测 channel | backend health | checkedAt 刷新 | 判定 |
|---|---|---|---|---|
| `_request_json` 超时 | **unknown** | True（不变） | True | PASS |
| `mark_strict_kernel_channel_down(timeout=True)` 兼容 | **unknown** | True（不变） | — | PASS |
| `connect_event_stream` 首连超时 | **unknown** | True | True | PASS |
| `connect_event_stream` 重锚后重试超时（mock reanchor 返回 base） | **unknown** | True | True | PASS |
| `connect_event_stream` PoolTimeout | up（不写） | True | — | PASS（既有约定） |
| `connect_native_event_stream` 超时 | **unknown** | True | True | PASS |
| `connect_native_event_stream` 连接失败 | down | False | True | PASS |
| `_tx_http_json` 超时 | **unknown** | True | True | PASS |
| `_tx_http_json` 连接失败 | down | False | True | PASS |
| `_tx_replay_raw_events` 超时 | **unknown** | True | True | PASS |
| `_tx_replay_raw_events` 连接失败 | down | False | True | PASS |
| `_request_json` 连接失败 | down | False | True | PASS |
| 成功出口（request_json/native/tx_http/tx_replay legacy） | up | 不改变/既有 | True | PASS |
| strict 无 base `resolve` | down | —（fresh） | True | PASS |
| strict 无 base `kernel_backend_info(refresh=True)` | down | health=False/state=down | True | PASS |
| strict 无 base `cached_only=True` | 不变（same object） | health=False/state=down | 不变 | PASS |
| `effective` `down + backend(True,up)` | **unknown** source `healthz_guard:channel_down_backend_up` | — | — | PASS |
| `effective` `down + backend(True,unknown)` | down source `kernel_channel` | — | — | PASS（非 up 状态不触发护栏） |
| `effective` `down + backend(False,down)` / `down + None` | down source `kernel_channel` | — | — | PASS |
| `effective` `unknown + backend(True,up)` | unknown source `kernel_channel` | — | — | PASS（不伪造 up/down） |
| `effective` `up + backend down` / stale 无证据 | down / unknown（既有护栏） | — | — | PASS |
| healthz 载荷 raw down + backend up | HTTP 200，`kernelChannel=unknown`、source=`healthz_guard:channel_down_backend_up`，backend `health=true/state=up` | — | — | PASS（不再同载荷 down+up） |

- **组合不变式**：枚举 `status∈{up,down,unknown} × health∈{True,False,None} × state∈{up,down,unknown}` 全 27 组，调用 `effective` 后 `result.status=="down" and backend health True/state up` 违反数 **0**。
- **单次超时后实测**：channel=`unknown`、backend cached=`health:true,state:up`、effective=`unknown`、`contradiction=false`。backend 健康缓存不被超时改 False（上表所有超时行均 True）。
- **残余 GAP（低）**：`_consume_event_stream` 的帧读超时（`u0_kernel_adapter.py:3067-3068`）直接 `raise KernelTimeoutError`，**未写 unknown**。独立模拟 `handle.aiter()` 抛 `httpx.ReadTimeout`：异常正确上抛、handle 已关闭，但 channel 保持之前的 `up`（`checked_fresh=false`）。不产生 `down+backend up` 矛盾，也非连接建立超时；建议补 `mark_strict_kernel_channel_unknown()`（strict 下）或在文档明确排除，当前登记为残余。
- `SSE PoolTimeout`、HTTP 非 2xx 仍不写 channel（既有约定，表内已确认）；1s 诊断缓存陈旧窗本轮代码未改，沿用首轮结论（b7/f34 running→故障最多滞后 1s；失败不缓存、核心字段实时）。

## 三、二轮测试执行记录（adapter 唯一入口；单次 ≤120s）

| 套件/脚本 | run_id | 结果 |
|---|---|---|
| `aep/test_pool_autoscaler_lock_order.py + test_autoscaler.py + test_health_debounce.py -k "not real_process"` | `20261215T122806Z_40652` | **40 passed, 1 deselected in 0.25s**（PASS；其中 pool 新测试 11 项） |
| `readmodel` 套件 | `20261215T122807Z_22520` | **108 passed in 31.11s**（PASS） |
| `test_healthz_channel_truth.py` | `20261215T122808Z_25048` | **41 passed in 2.29s**（PASS） |
| 桥聚焦子集：`test_u0_bridge_status_starvation + test_u0_b7_guard_healthz + test_w2_healthz_prewarm_decouple + test_u0_kernel_reanchor + test_u0_kernel_backend_r13_5 + test_f37_w1_kernel_identity` | `20261215T122811Z_26448` | **60 passed, 34 subtests passed in 81.01s**（PASS） |
| `event/test_rewind.py + test_leafA_rewind_axes.py + test_event.py` | `20261215T123439Z_32308` | **33 passed in 2.36s**（PASS） |
| 自建 `hk2_round2_verify.py` | `20261215T123241Z_36212` | adapter **PASS**（2.193s） |
| 自建 `hb2_round2_verify.py` | `20261215T123417Z_22244` | adapter **PASS**（2.695s） |
| 自建 `purge_same_anchor_verify.py` | `20261215T123653Z_2572` | adapter **PASS**（0.608s）；复现 purge 同型残余 |

## 四、二轮保护面 / 并发 / 活栈

### 4.1 目标文件指纹（与双方二轮变更档一致）

| 文件 | 大小 | mtime | SHA256 |
|---|---:|---|---|
| `aep/pool.py` | 82454 | 2026-12-15 20:19:56 | `9451BD801ECA46FC169B50220DFB40BEEF6FBDB28BBAE32A66962D0B67AC8453` |
| `aep/test_pool_autoscaler_lock_order.py` | 24728 | 2026-12-15 20:17:48 | `F42968C2F5EE02EE2447B9F6D8A6B062A083A3C262C7D0A9A8E1818B1B8CCECB` |
| `readmodel/projector.py` | 126578 | 2026-12-15 20:21:38 | `05BBDF3FB59D89BD85F62BC76E7727F99A87E8A80E3793C6A171F8B320F95EC6` |
| `readmodel/test_leafK_incremental_cursor.py` | 39785 | 2026-12-15 20:18:12 | `14CE0830B532AB37AD8D326F9B252475A4D9C81A888D58D6FF784C3DE9C11599` |
| `event/rewind.py` | 19429 | 2026-12-15 20:19:28 | `5A517E43E71CA7FAABCFE63F1CD0652E494F0396173E9FC02BEBB9C028FAB26E` |
| `u0_kernel_adapter.py` | 268815 | 2026-12-15 20:18:55 | `414346CD2BCAD0D3836C2D146842B70029AF7A21F815C528DF23E92ED20CDB01` |
| `u0_http_bridge.py` | 633988 | 2026-12-15 20:18:37 | `B83EFBB9F5CE2AB61049B2A180093CB0B5E0757B0F763EDA69EF7EA9DC3EA44D` |
| `test_healthz_channel_truth.py` | 41029 | 2026-12-15 20:16:20 | `12C855F4494380BF40C58AFB527907EA63B407BAF093F7601811E0FEBF3DA3E6` |

- 未改：`aep/autoscaler.py` `A33B82C5…`；`event/purge.py` mtime 2026-12-14 18:31:49、sha `0ABFA930B0CE390AF7A91EF4AF9C062FB31DC9B0F3AACD20C17280F603FA640F`（与两轮一致）。`current-note.md` 仍 19:58:02 `BF0AD775…`（本轮未变）。`.eureka/**` 最新仍 20:02:45（他任务锚点，未再变）。

### 4.2 并发外部改动（非 HK2/HB2 写面，已对账）

- **`public/**` 在 20:15–20:24 发生外部并发变更**（非两叶；`public/schema/CHANGELOG.md` 明确记载为 **anyaforger full wiring 的 s0601/Geass 契约落地**）：`terminal/session_state_view.schema.json`（20:15:36）、`session/rm_session_columns.schema.json`（20:16:04）、`interface_stub/anyaforger_api.pyi`（20:17:23）、`prokaryon/event_envelope.schema.json`（20:18:35）、`module17/state_envelope.schema.json`（20:20:49）、`session/rm_terminal_columns.schema.json` + `rm_terminal_quarantine_columns.schema.json`（20:20:51）、各 `CHANGELOG.md`（20:22–20:24）。文件数 98→102、最新 mtime 20:24:15。**HK2/HB2 的变更档与测试范围不含 `public/**`（HK2 仅 `pool.py`/`projector.py`/`rewind.py`/测试，HB2 仅 `u0_kernel_adapter.py`/`u0_http_bridge.py`/测试）；无证据归因两叶，但保护面已发生他任务写入，需主线程按 anyaforger/Geass 变更档对账。**
- `cherry-studio-v1.9/src` 最新 20:26:50（`providerConfig.ts` 等 2 文件，他任务并发）；`.eureka/**` 20:02:45 后未变；`current-note.md` 19:58:02 后未变。两叶目标文件复核结束 hash 与二轮变更档一致，未发现被覆盖。

### 4.3 活栈进程

- PID **40132**（17:58:24）、PID **24692**（17:58:36）、PID **24404**（18:26:53）复核开始/结束均存活、CreationDate 未变 → **未重启/未终止**。目标文件 mtime（20:16–20:21）晚于进程启动 → 新代码尚未加载；需主线程按 `STARTUP.md` 重启核/桥后生效（未在本复核执行）。

## 五、二轮残余与需转裁决/他组

1. **`event/purge.py` 同型精确重放（已独立复现）**：purge 不归零 `rm_projection_cursor`；需转 purge owner/跨线协调在 `purge_session` 同事务重置游标（表存在才更新、列容错，同 rewind）。`purge.py` 本批不得由 HK2 写；未修前该残余仍真实存在。
2. **`_consume_event_stream` 帧读超时未写 `unknown`**（`u0_kernel_adapter.py:3067`）：低风险残余，不产生 `down+backend up` 矛盾；建议小修补 `mark_strict_kernel_channel_unknown()` 或文档明确排除。
3. **HB 既有未改项**：SSE `PoolTimeout` / HTTP 非 2xx 不写 channel；1s 诊断缓存（b7/f34）陈旧窗；既有 `test_m17`/`os.stat`/f37/f702 测试失败（沿用首轮归因）。
4. **rewind 归零游标成本**：每次 rewind 后下一次 catch_up 一次 O(全量) legacy 扫描（20k 实测 9.61ms，之后 O(1)）；属可接受有界成本，登记为观察项。
5. **`public/**` 20:15–20:24 外部 anyaforger/Geass 契约更新**：与两叶无关但改变保护面基线，需主线程/契约变更档对账；本叶未写 `public/**`。

**二轮最终建议：HK2 PASS（可接受；`event/purge.py` 同型残余转跨线）；HB2 PASS（可接受；`_consume_event_stream` 帧读超时低风险残余登记）。** 活栈重启加载仍需主线程协调。
