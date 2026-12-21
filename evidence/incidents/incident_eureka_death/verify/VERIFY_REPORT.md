# 事故修复独立复核报告（verifier leaf）

- 断面：2026-12-05 01:0x
- 角色：独立复核叶（只读复算 / 对抗性检查 / 证据核验；**不改产品代码、不宣称全局闭合、不替代人类裁决**）
- 对象：eureka 会话假死事故三处修复（K1 核状态扇出 / B1 桥线程饥饿 / B7 跨实例锁）
- 方法：代码只读审计 + 隔离端口 before/after 复算 + 既有测试复跑 + 边界/副作用取证
- **结论一句话**：**未发现阻断性代码缺陷，K1/B1/B7 修复在隔离条件下可复算成立、既有测试全绿；但存在 2 项不可判定（共享核 down 归因、真实共享面端到端活测）与 3 项实施方自述不一致，可交主线程/人类裁决，不得视为全局闭合。**

> 隔离实验证据，非正式 MDLT 证据；本报告不替代 `checklist.md` 正式闭闸。

---

## 0. 环境与证据索引

| 项 | 值 |
|---|---|
| 复核时间 | 2026-12-05 00:50–01:10 |
| 系统 avail | 12377MB（起始）/ 10666MB（结束），≥6144 门 |
| 隔离端口 | 24190（fast）/ 24191（legacy，FAST=0），启动前均 FREE |
| 未触碰共享面 | 23336/8770/8779/4901 全程未启动/停止/重启 |
| 复算脚本 | `verify/measure_verify.py` |
| 复算结果 | `verify/verify_measure.json` |
| shard 接线探针 | `verify/probe_shard_wiring.py` → `verify/shard_wiring_probe.json` |
| 原始服务日志 | `verify/server_fast.stdout.log` / `server_fast.stderr.log` / `server_legacy.*` |
| 边界取证 | `verify/collect_boundary.py` → `verify/boundary_evidence.json` |
| 测试原始日志 | `verify/r6_k1_pytest.log` / `verify/r6_b1_pytest.log` / `verify/r6_b7_pytest.log` |

复算命令（可重跑）：

```powershell
& "D:\miniconda3\python.exe" "test_reports/instances/incident_eureka_death/verify/measure_verify.py"
& "D:\miniconda3\python.exe" "test_reports/instances/incident_eureka_death/verify/collect_boundary.py"
```

---

## 1. R1 根因复算 —— **PASS**

### 1.1 独立 before/after（同一 1101 副本、同一当前代码）

| 路径 | 实现 | 样本 | p50 | p95 | 超时 | n_total |
|---|---|---|---|---|---|---|
| `/session/status` | 修复后 fast | 3 | **20.3ms** | **753.8ms**（max 835.3） | 0/3 | 1101 |
| `/session/status` | `EUREKA_SESSION_STATUS_FAST=0`（保留旧逐会话实现） | 1 | — | — | **>60000ms 未完成** | — |
| `/session?limit=1` | 当前代码 | 3 | 705.5ms | 713.5ms | 0/3 | 279B |

- 副本计数（独立快照）：`rm_session=1101 / event=24594 / rm_part=10381`，`integrity=ok`（`verify_measure.json.fast_snapshot`）。
- 与 V0 基线（`baseline/baseline.json`）对比：`/session/status` 3/3 超时（120s / 120s / 39.75s）；`/session?limit=1` p50 906.8 / p95 1833.4（max 1936.4）。
- **关键**：同一代码、同一副本，仅切 `FAST=0` 即从 p95 0.75s 退化为 >60s 未完成 ⇒ 耗时主因确为**逐会话 `state()` 扇出**，不是 shard 本身。
- **shard 接线独立探针**（`shard_wiring_probe.json`）：隔离实例 shard 原生 `GET /session?state=busy&limit=200` = **200 / 22.6ms / `{sessions:[],next_cursor:null}`**（即 `router.active_session_ids` 实际使用的路径，接线有效）；shard 原生 `/session/status` = **200 / 15.4ms / 2B**（O(busy) 快速）；负向对照 `state=bogus` = **400**（state 过滤确被解析）。⇒ shard 侧本身不是瓶颈，且 busy 扫描路径可用。

### 1.2 数字复算

- K1 估算：per-state p50 1732.6ms × 1101 = **1,907,592.6ms ≈ 1907.6s**（上界，含 HTTP/冷面竞争；本次复算 1732.6×1101 与 K1 一致）。
- 本次 legacy 实测：60s 内未完成（客户端 60s 超时），与 V0 基线 >120s 方向一致。
- 结论：**主导项 = O(全部历史) 的 `state()` 逐会话扇出**；列表翻页（约 5s 全量）为次要项。

### 1.3 是否真的压到 O(busy)（不是换名）

代码审计（当前固定代码）：

- `http_api.py:282-329` `_opencode_session_status`：候选集 = `active_session_ids()` ∪ 列表行 `state=="busy"`；**仅对候选逐个 `service.state()` 确认**（`:307-318`）。无 busy ⇒ `state()` 调用 **0 次**。
- `http_api.py:241-256` `_collect_busy_ids`：`active_session_ids()` 缺失/抛错 → 返回 `None` → 回退 legacy。
- `router.py:1235-1284` `active_session_ids`：busy 权威 = 各 shard `GET /session?state=busy` + router `_meta.state==busy`；有界（整体 3s、单分片 2s、每分片 ≤10 页）。
- `router.py:1324-1377` `status_snapshot`：整快照只 `catch_up` 一次，并用 truth `event` 表 `MAX(rowid)` 信号 + 0.5s TTL 门控跳过重复全扫（`router.py:1286-1321`）；会话行查询为只读毫秒级。
- `execution.py:3463-3471` `active_session_ids`：分片内存 `_sessions` 中 `state==busy` 集合（只读）。

**判定**：`state()` 调用次数 = |候选 busy|（单测 `test_session_status_scale.py:104-121` 在 total=50/500/2000 下断言 `len(state_calls)==len(busy)`；`test_state_calls_zero_when_no_busy` 断言 0 次）。**不是换名**。剩余 O(N) 只是 readmodel 全量行查询与响应组装（非 `state()`/durable 扇出），实测暖态 20ms 量级。

### 1.4 可能漏报 busy 的路径（风险评估）

1. **单分片读超时/失败被静默降级**（`router.py:1266-1269`：任一 `_http` 异常即 `break`，只用已收集集合）——若该分片上的 busy 会话不在 router `_meta` 中，会被报成 idle。而 `http_api.py` docstring 声称“异常 → 回退 legacy（宁可慢，不静默漏 busy）”**仅对 `active_session_ids()` 抛异常成立**，对分片级部分失败不成立（`active_session_ids` 内部吞掉分片异常）。→ **中度风险/语义不一致**，非本报告阻断项，但应在收口前决定是否把“分片扫描失败”显式标记 unknown/回退 legacy。
2. readmodel 滞后：列表行滞后 idle 时，靠 shard 权威扫描补偿；若同时命中 (1) 则漏报。
3. `state()` 异常 → 按 busy（`http_api.py:311-318`，安全方向，可能多报 busy 而非漏报）。

**R1 结论：PASS**（根因复算成立；“不漏报 busy”在分片部分失败路径上有残余，见风险清单 R-1）。

---

## 2. R2 隔离 before/after —— **PASS**

- 隔离端口 24190（启动前 FREE），单 shard（`EUREKA_AEP_MODE=fixed`），DB = `baseline/db/truth_copy.db` 的只读 sqlite backup 副本（110,661,632B，integrity=ok）。
- 3 次 `/session?limit=1`：p50 **705.5ms** / p95 **713.5ms**，200，279B。
- 3 次 `/session/status`：p50 **20.3ms** / p95 **753.8ms**（冷启动首帧 835.3ms），200，51748B，**0 超时**，n_total=1101，n_busy=0。
- 判据 `status p95 < 1s`：**满足（753.8ms）**；即使取最大值 835.3ms 仍 <1s。
- 对照 V0：3/3 超时；`/session?limit=1` p50 906.8→705.5（本次环境更暖，非修复项）。
- legacy 对照（FAST=0，24191）：`/session/status` **60008.6ms 客户端超时仍未返回**，复现“修复前”行为。
- busy 会话：隔离副本无 provider/模型，未构造真实 busy 回合（会驱动真实核，超出只读边界）。busy 判定由单测覆盖：`test_busy_detected_when_row_state_stale_idle`、`test_busy_not_in_list_page_still_reported`、`test_state_exception_keeps_candidate_busy_without_crashing`、`test_http_status_shape_and_busy_predicate`；本次 1101 idle 副本返回 n_busy=0（无假 busy）。
- 清理：仅按本脚本 PID 精确 terminate/kill（server + shard 子进程），24190/24191 清理后 FREE；未触碰共享端口。

**R2 结论：PASS**（live busy 子项由单测覆盖，已说明）。

---

## 3. R3 桥接饥饿复算 —— **PASS（附 1 条 caveat）**

测试复跑：`test_u0_bridge_status_starvation.py` **5 passed**（7.76s）。

覆盖真实性（读测 + 代码）：

- 测试起**真实** `_BoundedThreadingHTTPServer`（随机端口，绝不 8770），mount `fetch_busy_session_ids` 为挂起 **60s** 的 fake，发起 **50 并发真实 HTTP** `/api/session/status`（`test:156-254`）；风暴中场实测 `/healthz` <1s、workerBusy 被 status 专用上限（4）界住、status 全部 503/504 有界失败、风暴后 workerBusy 归零、核恢复后 200。**不是只测 helper**。
- 代码：`_status_slot` = `BoundedSemaphore(4)`（`u0_http_bridge.py:10612-10617`）；status/active 非阻塞取槽，满即 503（`:7024-7040`，`:7224-7226`，`:8212-8214`）；leader 核读与 follower 等待同界 8s（`:341-354`，`:7228-7235`，`:10460-10463`），超界 504；`/healthz` 在 `parse_request` 豁免 worker 槽（`:6939-6960`），连接准入仍受 `BRIDGE_MAX_CONNECTIONS=128` 约束。

`parse_request` healthz 豁免的新风险：

- 只绕过 **worker 槽**，不绕过连接准入；`/healthz` 处理轻量、连接线程数仍有界。可接受。
- **caveat**：`/healthz` 自身还调用 `kernel_backend_healthz_block()`（`u0_http_bridge.py:4096-4114` → `u0_kernel_adapter.py:193-195` 同步 `/api/health` 探测，TTL 5s / 探测超时 5s）。B1 测试**刻意 stub** 了该块以隔离 worker 饥饿归因。故“慢核下 /healthz <1s”在“核**挂起**（非拒连）且探测缓存过期”时最坏仍可达 ~5s——worker 饥饿根因已修复，但“healthz 绝对 <1s”是条件性结论（风险 R-2）。

**R3 结论：PASS**（worker 饥饿修复成立；healthz 绝对时延有 caveat）。

---

## 4. R4 B7 锁复算 —— **PASS（含 1 项边界偏差）**

测试复跑：`test_b7_lock_contention.py + test_b7_protocol.py + test_b7_worker.py` **55 passed**（69.20s）。

- PID 复用判定（`b7_protocol.py:1156-1186`）：pid 死 → stale；pid 活但 `进程创建时刻 > lock.start_time + 5s` → stale；创建时刻不可得 / start_time 不可解析 → **不 stale（保守，不误抢活锁）**。Windows 用 `GetProcessTimes`（FILETIME→epoch，`:1093-1146`），psutil 兜底。测试用真实解析器自检并验证“正常活锁不误抢”（`test_b7_lock_contention.py:209-283`）。
- 双 shard 共目录第二个 worker：真实子进程、真实锁文件，断言 rc=4 / elapsed≥1.2s（有界等待而非热循环）/ 持有者锁与心跳未被篡改（`test:398-484`）。**真实，非空壳**。
- 默认路径兼容：`resolve_b7_dir(None, env={}) == DEFAULT_B7_DIR`；`resolve_b7_env({tag}) == {}`；仅 `EUREKA_ISOLATION=full` / `EUREKA_SELF_ITERATION=1` 才派生 `b7-<tag|offset-N>`（`b7_protocol.py:236-264`，`u0_bridge_standalone.py:638-672`；测试 `:492-529`）。**默认共享行为不变，隔离只影响显式隔离实例**。
- 现场 artifact 复核：`data/b7/shard.lock` 记录 pid=29936，该 pid 当前为 **WeChatAppEx**（启动 22:19:23，晚于 lock start 22:14:50），`is_shard_lock_stale=true`（`b7/incident_lock_start_time_check.log`）——PID 复用判定在真实 Windows 现场成立。

**边界偏差（不阻断，但需登记）**：`data/b7/shard.lock` 的 mtime = **2026-12-05 00:33:03**（本次工作窗口内；内容已恢复为原文 pid=29936/start_time 14:14:50Z）。`b7/RESULT.md:32-34` 自述“原始记录**恢复**至真实 data/b7/shard.lock 原文、status.json 为宿主进程写”。即**共享 data/b7 在本次工作中被写过（随后恢复原字节）**，与 `GROUP_REPORT.md` “共享 data/b7/shard.lock 未改（应为 0）”**不一致**。语义内容无漂移，但“0 写入”不成立。

**R4 结论：PASS（锁修复与测试）**；子项“data/b7/shard.lock 写入=0” = **不成立（已恢复原文）**。

---

## 5. R5 边界与副作用 —— **UNDECIDABLE（主因：共享核 down 归因）**

### 5.1 边界检查（干净项）

| 检查 | 结果 | 证据 |
|---|---|---|
| `public/` 新写入（>2026-12-04 23:30） | **0 个文件** | `boundary_evidence.json.public_files_after_...` = `[]`；最新 public 文件 2026-12-04 20:18 |
| `.eureka/{rules,skills,config,.anchors}` 新写入 | **0** | 逐目录扫描 after 23:30 = 0 |
| 共享 `truth_eureka.db` / `cold.db` | mtime **23:32:40 / 23:31:57**（均在修复工作开始前），未改 | `boundary_evidence.json.shared_db` |
| 共享桥 8770 | pid **34824**，启动 **23:31:18**，**仍为同一进程**（未重启/未杀） | 端口/进程取证 |
| HSG 8779 / shard 4901 | 未启动、未触碰 | 端口 FREE |
| 修复脚本危险动作 | incident 脚本仅按**自身 PID** `Stop-Process/kill`；无 `start_dev --stop`、无按名 taskkill | 全目录 grep |
| B7 测试危险动作 | `taskkill /PID <自身 spawn pid>` only | `test_b7_lock_contention.py:107-115`；`test_b7_worker.py:70` |

### 5.2 共享核 down 归因 —— **UNDECIDABLE**

- `kernel_instance.json`：kernelPid=5504 / guardPid=17360 / port 23336 / startedAt 22:47:20 / **last asOf 00:20:32**，二者现均 DEAD。
- `bridge.log`：**00:20:52** 起报 `kernel backend ... /api/health 非 2xx; backend_state=down`；此前 00:16:28 已有成片 504（旧桥进程行为）。
- 修复叶证据时间线：V0 baseline 00:04、C1 00:13（均在核 down 前）；K1 测量 00:30:51、B1 00:34、B7 00:26–00:35（均在核 down 后）；各脚本只清理自起 PID、未触碰共享核/桥。
- **判定**：无证据表明修复叶直接杀死共享核；但核 down 发生在修复工作窗口内，且 `bridge.log` 在 00:20:52 后仅见“backend down”，**无法确定是自崩、外部 stop、还是资源/旧事故连锁**。按纪律：**UNDECIDABLE，不臆断**。（与 `GROUP_REPORT` “非本组动作”一致但不构成证明。）

### 5.3 代码回归风险清单（严重度 / file:line / 原因）

| ID | 严重度 | 位置 | 风险 |
|---|---|---|---|
| R-1 | 中 | `router.py:1266-1269`（`active_session_ids` 分片异常 `break`） | 分片读超时/失败时静默用部分集合，busy 可能被报 idle；与 `http_api.py:282` “不静默漏 busy”口径不一致。建议失败时标记 unknown 或回退 legacy。 |
| R-2 | 中低 | `u0_http_bridge.py:6939-6960` + `:4096-4114` + `u0_kernel_adapter.py:193-195` | healthz 豁免 worker 槽，但自身 `kernel_backend_healthz_block` 可同步探测 `/api/health`（TTL/超时 5s）⇒ 核**挂起**且缓存过期时 healthz 最坏 ~5s；B1 测试 stub 了该块，故“<1s”是条件性结论。 |
| R-3 | 低 | `u0_http_bridge.py:7055-7061`、`:7224-7226`、`:8212-8214` | status/active 上限满时快速 **503**。消费侧已 fail-closed（`EurekaAgentService.ts:5342-5366` 非 2xx 抛错；`turnConvergenceSentinel.ts:132-151` 非 2xx → `reachable:false`，不伪造 idle），**不会误判 idle**；但高频 503 可能让门控保持保守锁定/重试，属可接受降级。 |
| R-4 | 低 | `router.py:1301-1305` | `_status_sig_conn` 仅按**路径字符串**缓存；若 truth DB 在同路径被替换/轮转，连接可能仍指向旧文件 → 签名停滞 → 跳过 catch_up。当前生产 `EUREKA_READMODEL_DB` 未设置、readmodel 与 truth 同库，风险低；建议按文件身份（stat）失效缓存。 |
| R-5 | 低 | `router.py:1391-1398` | 若未来显式设置 `EUREKA_READMODEL_DB` 指向**无 `event` 表**的独立派生库，`_status_ledger_signature` 恒 None → 仅靠 0.5s TTL 门控（不是错误，但退化为更频繁全扫）。 |
| R-6 | 低 | `b7_protocol.py:1181-1186` | 进程创建时刻不可得时判“不 stale”（保守）；若长期无权限读取，陈旧锁可能不被接管（安全方向，但可能持续 crash-loop 失败）。 |
| R-7 | 低 | `b7_protocol.py:236-264` | 派生隔离仅在 `EUREKA_ISOLATION=full` / `SELF_ITERATION=1` 生效；若 launcher 只给 tag/offset 而未置 isolation，仍落共享 `data/b7`（有意默认，但需 f29/start_dev 契约保证）。 |

**R5 结论：UNDECIDABLE**（边界项干净；共享核 down 归因不可判定；风险清单如上，无阻断级）。

---

## 6. R6 现有测试 —— **PASS**

| 命令 | 结果 |
|---|---|
| `pytest session/test_session_status_scale.py test_w3_session_status.py test_router_lease_healthz.py -q` | **23 passed**（4.33s） |
| `pytest modules/模块0_核适配层/test_u0_bridge_status_starvation.py -q` | **5 passed**（7.76s） |
| `pytest test_b7_lock_contention.py test_b7_protocol.py test_b7_worker.py -q` | **55 passed**（69.20s） |

- 失败：**0**。无域外既存失败出现。
- 原始日志：`verify/r6_*.log`。
- 备注：本次未跑组报告提到的 `test_u0_bridge_standalone.py`（非本复核必跑项；其结果不影响上述判定）。

**R6 结论：PASS**。

---

## 7. 与实施方自述不一致之处（逐条）

1. **“共享 `data/b7/shard.lock` 未改（应为 0）” → 不成立**：mtime 2026-12-05 00:33:03（工作窗口内），`b7/RESULT.md:32-34` 自述已“恢复”原文；内容虽恢复为 pid=29936/start_time 14:14:50Z，但确有一次写入/恢复。`GROUP_REPORT.md §3` 的“0 写入”应更正为“被恢复写、内容与原文一致”。
2. **“共享核 down 非本组动作” → 未获独立证明**：时间线与脚本审计支持“修复叶未定向杀共享核”，但核 down 原因本身**不可判定**（不是“已证明非本组”）。
3. **“`u0_kernel_adapter.py` 可能小改” → 未改**：该文件 mtime 2026-12-03 02:37:23（早于本次修复窗口），与 B1 diff 摘要一致（本轮无实际改动）。
4. **K1 “state() 调用 = O(busy)” 表述需限定**：`state()`（durable 扇出）确实 O(busy)；但 `active_session_ids` 的分片扫描为 O(resident in-memory)，readmodel 行为 O(total sessions 查询)。结论成立，措辞宜精确为“**state()/durable 扇出 O(busy)**”。
5. **“status 异常 → 回退 legacy，不静默漏 busy” 仅部分成立**：仅在 `active_session_ids()` 整体抛错时回退；**分片级读超时被内部吞掉并静默降级**（R-1）。
6. **共享桥 8770 未加载新代码**：桥进程 pid 34824 启动于 **23:31:18**，早于修复文件写入（`u0_http_bridge.py` 00:31:26 等）。因此本轮 `bridge.log` 中 00:16/00:59 的 504/502/503 是**旧桥代码**行为，不能作为 B1 修复的线上验证；真实共享面端到端活测仍**不可判定**（与组报告 §4-3 一致，但需强调“桥也未热加载”）。

---

## 8. 共享核 down 归因结论

**UNDECIDABLE**。可得事实：kernel pid 5504 / guard 17360 于 ~00:20:32–00:20:52 前后失联（`kernel_instance.json.asOf=00:20:32`；bridge 00:20:52 检测 backend down）；修复叶脚本只按自身 PID 清理、无 `start_dev --stop`/按名 taskkill；K1/B1/B7 正式测量均在核 down 之后启动。**无证据指向修复叶，但也不足以排除外部 stop/自崩**——按纪律不臆断。

---

## 9. 清理与资源

- 隔离 server + shard 子进程按本脚本 PID 精确清理；24190/24191 事后 FREE，无残留 `session/server.py`。
- 未启动/停止/重启共享 23336 / 8770 / 8779 / 4901；共享桥仍为 pid 34824。
- 结束 avail ≈10666MB，本机壳进程 RSS ≈140MB（隔离核另计且已清理）。
- 仅写 `test_reports/instances/incident_eureka_death/verify/**`（+ 临时 DB 副本 `verify/db/`）。

---

## 10. 未闭合项 / 建议（供主线程/人类裁决）

1. R-1（分片部分失败静默漏 busy）——建议收口前明确 unknown/回退策略。
2. 共享核 down 归因与真实端到端活测（需人类授权重启共享核/桥）——当前不可判定。
3. `data/b7/shard.lock` 恢复写须在组报告更正，并确认 `data/b7-dev-322/` 归属（**未删除**；疑似 dev-322 实例遗留，非本修复叶测试目录）。
4. B1/B7 修复尚未在共享桥/真实隔离实例热加载验证；合流后需按 §4.13/§4.15 做正式双通道活测。
5. 本报告为独立复核输入，**不构成全局闭合**；最终合流与人类验收归主线程/人类。
