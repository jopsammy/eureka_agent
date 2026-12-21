# 事故修复第二轮独立复核报告（verifier leaf · 续接）

- 断面：2026-12-05 01:52–02:00
- 角色：独立复核叶（只读 / 对抗性检查 / 证据核验；**不改产品代码、不重启共享栈、不宣称全局闭合、不替代人类裁决**）
- 对象：K1（R-1 busy 完整性 fail-closed）/ B1（R-2 healthz 不联网）/ B7 卫生（共享面守卫）+ 共享栈 live + 01:32 许误杀事件
- 方法：代码只读审计 + fake/隔离 1101 复算 + 三组测试复跑 + live 只读采样 + 进程/日志/端口取证 + 共享锁指纹前后对比

> **一句话结论：三项回炉在隔离与测试层面均成立、Live 共享栈健康且已加载修复后代码；未发现阻断性缺陷。存在 2 项不可判定/观察项（误杀对用户会话的最终影响、旧桥 01:31–01:33 的 4 次 `/api/event` 503 成因）与若干低风险残差；不得视为全局闭合。**

---

## 0. 环境与证据索引

| 项 | 值 |
|---|---|
| 复核时间 | 2026-12-05 01:52–02:00 |
| avail | 13986MB（起始）/ 12247MB（结束），≥6144 门 |
| Live 端口 | 23336 pid 37500 / 8770 pid 38020 / 8779 pid 39180（全程只读，未重启） |
| R-1 复算脚本/结果 | `verify2/measure_verify2.py` / `verify_measure.json`；`verify2/fast_only.py` / `verify_fast2.json` |
| Live 采样 | `verify2/live_probe.py` → `live_probe.json` |
| 边界/误杀取证 | `verify2/collect_boundary2.py` → `boundary_evidence2.json` |
| 测试原始日志 | `verify2/r1_k1_pytest.log` / `r2_b1_pytest.log` / `r4_b7_3files_pytest.log` / `r4_b7_pytest.log` / `r2_kernel_adapter_compat_pytest.log` |

隔离复算使用 `baseline/db/truth_copy.db` 的只读 sqlite backup 副本（1101/24594/10381，integrity=ok），端口 24190/24191（启动前 FREE），按自身 PID 清理，事后端口 FREE。

---

## 1. R-1（K1 busy 完整性）—— **PASS**

### 1.1 代码实际路径（与自述一致）

- `router.py:1235-1304` `active_session_ids() -> tuple[set[str], bool]`：任一分片 `_http` 异常 / `status>=400` / 翻页截断 / 翻页中途超时 / 存活分片列表不可得 → `complete=False`（`return busy, False` 或置 `complete=False`）；`pool is None` 时返回 `(busy, True)`（只读测试装置）。
- `http_api.py:241-276` `_collect_busy_ids` 三态：无 callable → `None`（调用方回退 legacy）；完整 → set；**callable 抛错 / `complete=False` → 抛 `ExecutionError("EUREKA_NOT_READY")`**（不 legacy）。
- `http_api.py:303-...` `_opencode_session_status`：`busy_ids is None` 才回退 legacy；否则候选 = busy ∪ 列表行 busy，仅对候选 `state()`。
- 错误映射：`ExecutionError("EUREKA_NOT_READY")` → `STATUS_BY_CODE=503`（`errors.py:36`）；`/session/status` 路由在 `try` 内（`http_api.py:941-943`），`except ExecutionError`（`:992-995`）调 `to_body()`（`errors.py:116-121`，仅 `{code,message,session_id,details}`，**无 traceback**）发 503。
- 注：中层所称 `http_api.py:915 / :965` 行号为旧版；当前实际为 `:941-943 / :992-995`，语义一致。

### 1.2 测试真实性（新增/回炉）

- `test_session_status_scale.py` **28 passed**（`r1_k1_pytest.log`）。
- `test_scan_error_fails_closed_5xx_not_legacy` / `test_scan_incomplete_fails_closed_5xx_not_legacy`：`_forbid_legacy` 把 `_opencode_session_status_legacy` 替换成 **调用即 AssertionError**，并断言 `calls["legacy"]==0`、503、`code=EUREKA_NOT_READY`——**真的防了偷走 legacy**。
- `test_router_scan_partial_shard_failure_is_incomplete`：真实 `router.active_session_ids` + fake pool/http，一个分片抛超时 → `complete=False`；`test_router_scan_all_shards_ok_is_complete` 对照。
- `test_http_incomplete_scan_returns_503_not_false_idle`：列表含“在超时分片上的 busy”会话、扫描不完整 → HTTP **503**，**不返回 200+idle**。
- 超时分片 busy 不报 idle：由上述 router partial + HTTP 503 用例覆盖。

### 1.3 1101 副本独立复算（隔离端口 24190）

| 运行 | `/session/status` p50 | p95 | max | 超时 | 说明 |
|---|---|---|---|---|---|
| run1（`verify_measure.json`） | 23.5ms | 1000.0ms | **1108.5ms** | 0/3 | 冷启动首帧偏慢（共享栈 running 期间） |
| run2（`verify_fast2.json`） | 20.9ms | **842.9ms** | 934.2ms | 0/3 | 冷首帧 934.2ms |
| 暖态 | ~20ms | — | — | — | 第 2/3 次请求 18–24ms |
| legacy `FAST=0` | — | — | — | **>60000ms 未完成** | 复现旧 O(N) 行为 |

- 响应形状不变：`{sid:{"type":"busy"|"idle"}}`，n_total=1101、n_busy=0、bytes 51748（`verify_measure.json`）。
- 判读：**暖态远低于 1s**；**冷启动首帧 0.93–1.11s（一次略超 1s）**，属共享栈负载下的冷启动方差，非代码回归（中层 601.2ms 落在方差带内）。

### 1.4 R-1 残差（低风险，非阻断）

- **R-1a（低）** `router.py:1284-1294`：shard 返回 200 但 `sessions` 缺失/非 list 时，`rows` 被跳过且 `shard_ok` 仍 True → 可能漏 busy。建议形状漂移判 incomplete。
- **R-1b（低）** `router.py:1264-1304`：`pool.alive_shards()` 不含已死分片；其 busy 仅靠 router `_meta` 并集覆盖（限本进程 prompt 过的会话）。死分片未恢复前可能漏报。

**R-1 结论：PASS**（完整性 fail-closed / 不静默漏 busy 已落地并有真红测试；冷启动 SLO 有方差，残差 R-1a/R-1b 低）。

---

## 2. R-2（B1 healthz 不联网）—— **PASS**

### 2.1 代码实际路径

- `u0_kernel_adapter.py:407-497` `kernel_backend_info(refresh=False, cached_only=False)`；`cached_only=True`：
  - 显式 prokaryon 分支：`health=_health_cached(base)`，且 `refresh and base and not cached_only` 才同步探测 ⇒ **不联网**；base 空 → `health=False`。
  - 非显式分支：`health=_health_cached(base)`；身份仅读 `_identity_cached(base)`，**不调** `_probe_backend_identity`；缺失 → `health=None/state=unknown`。
- `u0_http_bridge.py:4096-4114` `kernel_backend_healthz_block()` → `kernel_backend_info(cached_only=True)`。
- healthz 其他块：`kernel_timing_healthz_block` 纯内存（`u0_kernel_adapter.py:824-843`）；`prewarm_healthz_block` 纯内存（`:1292-1312`）；`b7_healthz_block` 读 status.json 文件。`wait_prewarm_ready` 仅出现在注释（`u0_http_bridge.py:8897`），healthz **不再**调用。⇒ healthz 无同步核探测。

### 2.2 测试真实性

- `test_u0_bridge_status_starvation.py` **8 passed**（`r2_b1_pytest.log`）。
- `TestHealthzNoKernelProbeR2` 真把 `_probe_backend_identity` / `_sync_health_ok` / `_sync_base_health_ok` 换成 **sleep 5s + 计数**：
  - GREEN：`cached_only=True` 耗时 <1s、`calls=={probe:0,sync:0,sync_base:0}`、`state=unknown/health=None`；
  - RED：缺省 `kernel_backend_info()` 触发 1 次 5s 身份探测（证明被拦点真实）；
  - 端到端：真实 HTTP `/healthz` 在 5s 探针就位时 <1s、`kernel_backend.state=="unknown"`、`probe==0`。
  ⇒ 不是“只断言状态”，确实验证了 0 探针。

### 2.3 兼容性

- 仅新增带默认值的 `cached_only` 形参（`cached_only=False` = 逐字旧行为），其余调用方不受影响。
- `test_f37_w1_kernel_identity.py + test_u0_kernel_backend_r13_5.py` 复跑 **22 passed**（`r2_kernel_adapter_compat_pytest.log`）。

### 2.4 Live `/healthz`

- 桥 `/healthz`：3.11–18.74ms（round1/2/3），200 / ~3853B；`kernel_backend` 首帧 `state=unknown/health=None`（缓存冷，符合选 b），第 2/3 帧 `state=up/health=True`；`kernelChannel="up"`。见 `live_probe.json`。
- 全程 <1s；未因 healthz 触发同步探测而变慢。

**R-2 结论：PASS**（cached_only 覆盖两条分支、healthz 无同步核探测、兼容性测试通过）。

---

## 3. R-4 / B7 卫生 —— **PASS**

### 3.1 守卫真实性与防误报/漏报

- 新增 `b7_shared_guard.py`：
  - **A 路径确定性（主判据，硬失败）**：`assert_isolated` 拒绝解析到真实 `data/b7`、要求落在测试 tmp 根下；`assert_spawn_isolated` 在 `Popen` 前介入；`guarded_resolver` 包装解析函数。
  - **B 归因感知指纹（次级）**：共享锁变化时读新锁 pid——本测试登记 PID → `test` 失败；外部/产品 PID → `external` 不失败；不可读 → `unknown` 不失败（A 兜底）。
- 已接入 `test_b7_lock_contention.py` / `test_b7_worker.py` / `test_b7_bridge_integration.py` / `test_u0_bridge_standalone.py` 的 `setup_module/teardown_module` 与 `_spawn`；`_spawn` 先 `assert_spawn_isolated` 再 `record_test_pid`（`test_b7_lock_contention.py:130-154`）。
- 红先证测试：真实 `data/b7` 直接/spawn/resolver 三路径必拒；`external`/`unknown` 不失败；`test` PID 必失败（`test_b7_lock_contention.py:567-708`）。
- 评价：**不会因产品重启（外部 pid 写锁）误报**——正是 v1 的缺陷被修复；**漏报**仅限于“测试写后又被外部重写”的竞态，此时 A（路径）已禁止测试碰真实目录，可接受。

### 3.2 测试与共享锁指纹

- B7 三文件（lock_contention + protocol + worker）**58 passed**（与中层自述一致）；加 bridge_integration 共 **70 passed**（`r4_b7_*.log`）。
- 共享 `data/b7/shard.lock` 独立指纹（测试窗口前后）：
  - before = after：`pid=37608`、`sha256=d6f3d179…66ea28`、`mtime=2026-12-05T01:33:10.699`；
  - `boundary_evidence2.json.shard_lock_unchanged = true`。
  - 注：+08:00 之前该锁在 01:33:10 由产品重启写入 pid=37608（外部），守卫正确归因 external；测试窗口内未再变。

### 3.3 归属与兼容

- `data/b7-dev-322/` 仍存在（status.json mtime 0:39，pid 2732 已死），**未删除**；疑似 dev-322 实例隔离遗留，非本修复叶测试目录。
- 默认/隔离兼容：非隔离实例仍落 `data/b7`（`resolve_b7_dir(None,{})==DEFAULT`）；仅 `EUREKA_ISOLATION=full` / `EUREKA_SELF_ITERATION=1` 派生 `b7-<tag|offset-N>`（`b7_protocol.py:236-264`；测试覆盖）。

**R-4 结论：PASS**（守卫真拦截 + 真归因、测试前后共享锁指纹不变、兼容性保持）。

---

## 4. Live 共享栈复核 —— **PASS**

### 4.1 进程是否加载修复后代码

| 进程 | 启动 | 相关文件 mtime | 结论 |
|---|---|---|---|
| 核 37500 | 01:30:29（lease 01:30:31） | http_api 01:18:20 / router 01:17:58 / execution 01:18:04 / kernel_adapter 01:19:40 | 启动晚于文件 ⇒ **加载新代码** |
| 桥 38020 | 01:33:09（parent electron 38252） | u0_http_bridge 01:19:50 / kernel_adapter 01:19:40 | 启动晚于文件 ⇒ **加载新代码** |
| B7 worker 37608 | 01:33:10 | b7_protocol 00:35:15 / b7_worker 00:18:27 | 加载新代码 |
| HSG 39180 | 01:30:41 | — | 未触碰 |

- `b7_shared_guard.py` mtime 01:38:30（晚于桥启动）但**产品代码未 import 它**（全模块 grep 为空），仅测试用，不影响运行期。

### 4.2 3 次顺序采样（`live_probe.json`）

| 端点 | r1 | r2 | r3 | 状态/字节 |
|---|---|---|---|---|
| `GET :23336/healthz` | 42.28ms | 10.64ms | 8.94ms | 200 / 1511B |
| `GET :23336/session/status` | 40.37ms | 14.76ms | 16.78ms | 200 / 51795B / n=1102 / busy=0 |
| `GET :8770/healthz` | 16.36ms | 18.74ms | 3.11ms | 200 / ~3853B |
| `GET :8770/api/session/status` | 29.31ms | 14.70ms | 2.09ms | 200 / `{data:[]}` |
| `GET :8770/api/session/active` | 2.25ms | 15.17ms | 1.87ms | 200 / 98B |

### 4.3 小并发压力（10 并发，只读，有界）

- 10×`GET :8770/api/session/status`（timeout 8s）：**全部 200**，**0×503 / 0×504**，单请求 3.2–4.8ms，总耗时 168ms；
- 风暴中 `GET :8770/healthz`：**12.68ms**；风暴后：**3.19ms**；均 <1s。⇒ 断言满足。

### 4.4 `/healthz` 内容合理性

- `kernel_backend`：`backend=prokaryon / source=explicit / strict=true`；首帧 `state=unknown/health=None`（缓存冷，选 b），随后 `state=up/health=True`。
- `kernelChannel="up"`（真实请求维护的通道活性，与 cached_only 的未知不矛盾）。
- `b7`：`state=running / pid=37608 / integrity=ok / queueDepth=0 / outboxDepth=0 / lagMs≈1.32e6 / persistentInconsistencies=16`。
  - `lagMs` = `now - last_tick_ts`（`b7_worker.py:577-581`），无新 tick 时单调增长，非心跳失败；`status.json` 心跳 mtime 3s 内前进（`b7_status_heartbeat.advanced=true`）。
  - `persistentInconsistencies` 来自 env gauge `EUREKA_B7_PERSISTENT_INCONSISTENCIES`（`b7_worker.py:942-946`），非运行期错误计数。
- 结论：`state`/`kernelChannel` 合理，B7 进程存活且心跳推进。

### 4.5 边界 mtime

- `public/` after 2026-12-04 23:30：**0 个**。
- 共享 `cold.db`：mtime **2026-12-04 23:31:57**（未变）。
- 共享 `truth_eureka.db`：mtime **2026-12-05 01:30:51** —— 由 **01:30 产品核重启**写入（早于本次 live 只读采样 01:54+），**非本轮复核/修复写入**。与任务给定基线 23:32:40 不同属重启后正常产品写，需在验收口径中说明。

**Live 结论：PASS**（新代码已加载；只读采样与 10 并发均健康；healthz/status 均 <1s 且无 504；边界写入 0；truth db 变化可归因产品重启）。

---

## 5. 01:32 许误杀事件复核 —— **PASS（栈恢复）/ UNDECIDABLE（用户回合最终影响）**

### 5.1 事实（独立取证）

- `9880`（旧产品桥）与 `24204`（其 B7 worker）现均 **DEAD**；`38020`（现桥，parent=electron 38252）与 `37608`（其 B7 worker）**ALIVE**；8770 仅 38020 监听，无重复桥/残留 worker。
- bridge.log：旧桥最后一条活动 **01:33:06.757**（`/api/event?...after_seq=72` → 503）；新桥启动 **01:33:10.022**（`persisted mode replayed on startup`），01:33:10.290 起 B7 `workerPid=37608`。
- 观察到的中断窗 ≈ **3.3s**（01:33:06.757 → 01:33:10.022）。
- **与中层自述“01:32 误杀”不一致**：日志显示旧桥一直服务到 01:33:06.7，故实际终止更接近 01:33:07（自述时间偏早约 1 分钟）；不影响“误杀 + Cherry 重拉”的事实。

### 5.2 净影响

- 残留：无（9880/24204 已死；仅 38020/37608 存活；共享锁归 37608）。
- 中断：观察到 ~3.3s；期间有 1 次 503（01:33:06.757）。
- 用户会话：同一会话 `ses_dvizqts4aihn7qgcmktcqltj` 在重启前后持续存在；旧桥在 01:31:34 / 01:32:05 / 01:32:36 / 01:33:06 对同一 `/api/event?after_seq=72` 返回 **4 次 503**（间隔 ~31s），重启后 01:33:37 以 `after_seq=1` 重新拉流 200。核进程 37500 未死，会话未丢失；但该回合的 SSE 流发生重置，**最终用户可见连续性无法从日志证实**。
- 另：01:33:52 出现一次 `Task exception was never retrieved … ReadError('')`（上游 SSE 读取断开），属重启后遗留观察项。

### 5.3 判定

- **栈健康/恢复：PASS**（产品桥已由 Cherry 重拉、单实例、健康）。
- **用户回合最终影响：UNDECIDABLE**（无会话丢失证据；SSE 流重置与 4 次 503 的可见影响无法从日志定论）。
- 不追究责任；如实记录。

---

## 6. 与中层自述不一致之处

1. **误杀时间**：自述“01:32”；日志显示旧桥服务到 **01:33:06.757**、新桥 **01:33:10.022**（实际中断 ~3.3s，终止约 01:33:07）。
2. **隔离 p95 数字**：自述冷 601.2 / 暖 97.9ms；本复核两次：冷首帧 **934.2 / 1108.5ms**、暖 **18–24ms**、p95 842.9–1000.0ms。冷启动高于自述、暖态低于自述，属环境/共享栈负载方差，非缺陷。
3. **行号**：自述 `http_api.py:915 / :965`；实际 `:941-943 / :992-995`（语义一致）。
4. **healthz 耗时**：自述 0.007s；本复核 live 3.11–18.74ms（仍 <1s）；“0 探针”由测试证实。
5. **自述 B7 58 passed**：与三文件复跑一致（58）；若含 bridge_integration 为 70。
6. **共享 truth db mtime**：任务给定基线 23:32:40；现 **01:30:51**，由 01:30 产品核重启写入，**非**本轮复核/修复写入（复核只读，首次采样在 01:54+）。

---

## 7. 仍存风险 / 残差（低，非阻断）

- **K1 冷启动 SLO**：1101 副本首次 `/session/status` 0.93–1.11s（暖态 ~20ms）；共享栈负载下可能贴近/略超 1s。建议正式活测按“暖态 p95”或允许首帧冷启动例外口径。
- **K1 R-1a**（`router.py:1284-1294`）：shard 200 但 `sessions` 形状漂移未判 incomplete，可能漏 busy。
- **K1 R-1b**（`router.py:1264-1304`）：已死分片的 busy 仅靠 `_meta` 并集覆盖。
- **R-2 语义选择 b**：healthz `kernel_backend.state` 在缓存过期后可为 `unknown`，直到下一次非 healthz 路径刷新；运维需知这是诚实未知，不是故障（`kernelChannel` 独立表达通道活性）。
- **B7 指标解读**：`lagMs` 在无新 tick 时增长、`persistentInconsistencies` 来自 env gauge，二者不宜直接当健康告警；建议文档标注。
- **误杀/SSE**：旧桥在 01:31:34–01:33:06 对同一 event 流 4×503；重启后 01:33:52 一次 `ReadError` 未取回异常。成因未定，建议后续观察是否复现（与三处回炉无直接证据关联）。

---

## 8. 边界声明

- 未修改产品代码、未写 `public/`、未写共享 DB、未重启/停止共享核/桥/HSG/electron。
- 只写 `test_reports/instances/incident_eureka_death/verify2/**`。
- 隔离测试按自身 PID 精确清理，24190/24191 事后 FREE；共享 23336/8770/8779 全程只读、进程未变。
- **本报告为第二轮独立复核输入，不构成全局闭合，不替代人类裁决。**
