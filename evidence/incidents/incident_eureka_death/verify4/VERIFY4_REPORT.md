# Wave 5 部署后末端盲复算报告（verifier · 续接）

- 断面：2026-12-05 15:54–16:0x
- 角色：独立复核叶（只读 / 隔离测试 / 证据核验；**不改代码、不重启、不宣称全局闭合**）
- 对象：第二次受控重启后的 U1 共享账本锁 / U3 保留-超时-尾读 / U5p 子会话淘汰（Wave5 applied）
- 方法：进程/文件时间线 + live 端点 3× + 60s 稳定性 + 独立多进程/合成探针 + 4 套件进程隔离 pytest + 边界取证

> **一句话结论：新核 24380 / 新桥 16988 / app 844 均新于 Wave5 全部文件 mtime，端点全 200、日志洁净、60s 稳定；U1/U3/U5p 部署后盲复算全部 PASS（U1 900/900 lost=0、U3 3000→2000 + 尾读 ratio 1.01、U5p 2050→2000 + 桥周期接线）；无阻断项，可交人类 live test。唯一不可判定=集群树 TS 运行时消费侧（未跑 node/vitest）。不得宣称全局闭合。**

---

## 0. 环境与证据

| 项 | 值 |
|---|---|
| 复核时间 | 2026-12-05 15:54–16:0x |
| avail | 12130MB（起）/ 10291MB（末），≥6144 |
| 共享栈 | 核 23336=24380（起 15:50:58）/ 桥 8770=16988（起 15:51:16）/ HSG 8779=5972 / app electron 844（起 15:51:22） |
| Wave5 文件 mtime | u1_governance_ledger 15:17:46 / u0_subagent_state 15:21:45 / u0_http_bridge 15:21:55 / submission_store 15:26:10（最新门 15:26:10） |
| live 探针 | `verify4/p1_deploy_probe.py` → `p1_deploy_probe.json` |
| U1/U3/U5p 探针 | `verify4/probe_u1.py` / `probe_u3.py` / `probe_u5p.py` → `probe_u1.json` / `probe_u3.json` / `probe_u5p.json` / `bench_verify.json` |
| pytest 日志 | `p2_u1_pytest.log` / `p3_u3_pytest.log` / `p4_u5p_state_pytest.log` / `p4_u5p_evict_pytest.log` |

---

## 1. P1 部署加载确认 —— **PASS**

### 1.1 加载时间线（独立确认）

| 组件 | 启动 | Wave5 最新 mtime | 结论 |
|---|---|---|---|
| 核 24380 | 15:50:58.149 | 15:26:10 | 新于全部 ⇒ 加载 Wave5 |
| 桥 16988 | 15:51:16.850 | 15:21:55 | 新于桥/state 文件 ⇒ 加载 U5p/U1 桥侧 |
| app electron 844 | 15:51:22.499 | — | 新于全部 |
| guardian | kernel 16748（12:20:15）/ bridge 5884（15:51:06） | — | 存活；桥 guardian 新于 Wave5 |

父链：核 24380 ← guardian 16748；桥 16988 ← guardian 5884；B7 worker 37032 ← 桥 16988；app 844 ← node 37444（dev 树）。

### 1.2 `start_dev --status` unhealthy = prebuilt 假阴性（确认）

`status_final.json`：`status=unhealthy`，`health={pid_alive:true, vite:false, cdp:false, api:true, bridge:false, hsg:true, core_healthy:false}`；但 `start_dev_state.json` 为 `status=ready / phase=chatbox_ready`，且实测端点全 200。原因与部署叶一致：prebuilt 不跑 vite/cdp，bridge 为独立 standalone 不在 state 跟踪树。**按端点/进程判故障，不据 status。**

### 1.3 端点 3 次（`p1_deploy_probe.json`）

| 端点 | 3 次耗时 | 状态/字节 | 形状 |
|---|---|---|---|
| `GET :23336/healthz` | 26.12 / 1.76 / 15.81ms | 200 / 1504B | `ok/ready/pool/lease/counters` |
| `GET :23336/session/status` | 10.75 / 10.02 / 23.31ms | 200 / 53017B | `n_total=1128, n_busy=0` |
| `GET :23336/session?limit=1` | 24.6 / 2.05 / 23.0ms | 200 / 291B | `{sessions:[1],next_cursor}` |
| `GET :8770/healthz` | 16.09 / 2.29 / 2.69ms | 200 / 3689–3694B | `kernel_backend.state unknown→up` |
| `GET :8770/api/session/status` | 35.43 / 1.56 / 1.71ms | 200 / 12B | `data=[]` |
| `GET :8770/api/session/active` | 1.48 / 22.3 / 1.71ms | 200 / 98B | `source=kernel, stale=false` |

- 状态码统计：**18×200，0×504/502**。
- 60s 稳定性（0/20/40/60s）：核/桥/app/HSG 全 alive；kernel healthz 1.8–27.0ms、bridge healthz 2.09–16.66ms，均 200，无重启。

### 1.4 日志洁净

- 核 `data/logs/kernel.log`（191 行）：`ModuleNotFoundError / Traceback / ManifestError / LedgerLockTimeoutError / shard_lock / lock error / ERROR` 均 **0**。
- 桥 `bridge.log` 部署窗口（15:5x–）219 行：上述模式均 **0**。
- `events.jsonl.lock` 存在（15:51:17，size 1）；`events.jsonl` 15:51:17 / 6,283,433B；`submission_events.jsonl` 11:18:01（部署后无新 U3 写）。

**P1 = PASS**。

---

## 2. P2 U1 共享账本锁 —— **PASS**

### 2.1 代码

- `u1_governance_ledger.py:385-406` `_interprocess_lock`：Windows `msvcrt.locking(LK_NBLCK)` / POSIX `fcntl.flock(LOCK_EX|LOCK_NB)`，有界轮询，超时抛 `LedgerLockTimeoutError`（`:131`），`finally` 释放并关 fd。
- `_lock_path_for`（`:320`）默认 `<ledger>.lock`，`EUREKA_LEDGER_LOCK_PATH` 可覆盖；**不落 public/**。
- `_append`（`:435-474`）：同进程 `_SHARED_WRITE_LOCK` → 跨进程锁 → `_write_and_feed()`；`append` 与 `_feed_manifest` **同一临界区**（`:458-461`）。`EUREKA_LEDGER_SHARED_WRITE=0` 回退旧行为；`EUREKA_LEDGER_LOCK_WAIT_S` 默认 10s。

### 2.2 独立多进程（临时账本，`probe_u1.json`）

| 场景 | 结果 |
|---|---|
| GREEN（6 进程 ×150，默认） | **900/900，distinct_ids=900，lost=0**，invalid=0；6 个不同 worker PID，各 150；manifest committed_bytes=file_size=258300 |
| RED（`=0` 旧行为，3 次） | lost = **11 / 5 / 11**（invalid=0）⇒ 旧行为确实丢行 |
| 锁超时（holder 持锁，wait=0.3s） | 抛 `LedgerLockTimeoutError`，elapsed=**0.308s**，**未写入事件** |
| 崩溃释放（kill holder） | append 成功，elapsed=**0.003s**，无死锁 |
| 锁路径 | 默认同目录 `<ledger>.lock`；override 生效；**不在 public/** |

- pytest `test_u1_shared_write.py`：**5 passed**（`p2_u1_pytest.log`）。
- live：`events.jsonl.lock` 存在（15:51:17），部署窗口日志无 `LedgerLockTimeoutError`；部署后 live 未产生新账本写（无争用样本），故“live 死锁”无正/负证据，按“存在且无超时错误”记 PASS（caveat）。

**P2 = PASS**（残差：跨主机共享 FS advisory 锁不支持；每账本串行化）。

---

## 3. P3 U3 保留 / 超时 / 尾读 —— **PASS**

### 3.1 代码

- `submission_store.py:145-149` 默认：`EUREKA_SUBMISSION_TERMINAL_MAX=2000`、`TERMINAL_TTL_S=604800`、`AWAITING_HUMAN_TTL_S=86400`、`DURABLE_TAIL_INCREMENTAL=1`。
- `sweep_retention`（`:847-884`）：awaiting TTL 仅写 `awaiting_expired` + WARN + 计数，**不改 status、不自动拒绝**；终态由 `_evict_terminal`（`:823`）按时间+数量淘汰内存投影（durable 保留）。
- `_durable_tail`（`:741`）全局 offset + 按 submission 增量缓存；`_load_from_durable`（`:798`）淘汰后回退 durable 折叠。

### 3.2 独立合成（`probe_u3.json`）

| 子项 | 结果 |
|---|---|
| A 默认值 | terminal_max=**2000**、ttl=**604800**、awaiting=**86400**、incremental=true |
| B 3000→2000 | terminal=**2000**、evictions=**1000**；durable 前后 **2570010 == 2570010**（未改账本） |
| C 淘汰后回退 | `sub-0` get→**rejected/version 3/session ses-fb**；`find_by_session` 含该 id（count 3000）；缺失 id→None |
| D awaiting TTL | expired=1；sweep 后仍 **awaiting_human**、`auto_rejected=false`；`decide("allow")`→**decision_approved** |
| E 尾读 | on：2k **364B/0.14ms**、16k **368B/0.12ms**，bytes_ratio=**1.011**；off：2k 731022B、16k 5851104B，bytes_ratio=**8.004** |
| F 回退开关 | retention=0→300 全留/0 淘汰；awaiting=0→expired 0；incremental=0→727382B/call 全扫 |

- pytest `test_submission_store_retention.py`：**9 passed**（`p3_u3_pytest.log`）。
- live 启动日志无 U3 异常（P1 §1.4）。

**P3 = PASS**（残差：durable 账本 append-only 无轮转，属设计级）。

---

## 4. P4 U5p 子会话淘汰 —— **PASS（TS 运行时 UNDECIDABLE）**

### 4.1 代码

- `u0_subagent_state.py`：`DEFAULT_SUBAGENT_TERMINAL_MAX=2000`、`TTL=86400`；`_terminal_order` LRU；`evict_terminal`（`:581`）双上限；`_archive_locked`（`:558`）有界 tombstone（`state=unknown`，非 `requested`）；`periodic_maintenance`（`:725`）→ `reconcile_stale`（`:710`）+ `evict_terminal`。
- 桥：`u0_http_bridge.py:11107-11136` `_bridge_subagent_maintenance` → `periodic_maintenance`；`_bridge_periodic_tick` 由**既有** `_sidecar_kernel_reconciler` 线程调用（`:11284`），异常有界捕获（`_SUBAGENT_MAINT_ERR`），**无新 Timer**。

### 4.2 独立合成（`probe_u5p.json`）

| 子项 | 结果 |
|---|---|
| A/B 有界+tombstone | 2050→**2000**、size 2000；最旧 `c00000` state=**unknown**、archived=true、priorState=succeeded、**非 requested**；最新 succeeded |
| C 非终态 | terminal_max=2 下 10 个 running 全保留，evicted=**0** |
| D TTL | 旧终态淘汰（archived），新终态保留 |
| E periodic | 陈旧 running→unknown，swept=**1**、evicted=0，返回含 swept/evicted |
| F 关闭淘汰 | 2050 全留（旧行为） |
| G 桥接线 | import/tick/maint 均 true；`tick_called_maintenance=true`；注入异常不抛、`_SUBAGENT_MAINT_ERR` delta=1 |
| H 静态 | reconciler 线程启动=**1**，`Timer(` 构造=**0** |

- pytest：`test_u0_subagent_state.py` **27 passed**、`test_u0_subagent_eviction.py` **11 passed**（进程隔离，`p4_*`）。
- **集群树 TS 运行时消费侧：UNDECIDABLE**（未跑 node/vitest；替代证据=tombstone `state="unknown"` 属既有终态枚举、public/ 未改）。字面「已归档」标签未实现，列为残差。

**P4 = PASS**（TS 运行时 UNDECIDABLE；字面标签残差）。

---

## 5. P5 边界 / 资源 —— **PASS（含 1 条清理残差）**

- `public/` 2026-12-05 15:00 后新写：**0**。
- 共享 DB：`truth_eureka.db` mtime **12:24:33**、`cold.db` **12:24:24**（均早于本次部署 15:50，部署后 live 尚无新回合写）；`events.jsonl` 15:51:17（启动锁/正常写）、`submission_events.jsonl` 11:18:01；无复核写入。
- 外部栈：人类 Cherry `23333=10292` 仍存活；app electron 844 / dev 25628 正常；**无按名杀证据**（部署记录为 `Stop-Process -Id 23220` 单核 + `start_dev --stop` 自身树）。
- 进程：单核 24380、单桥 16988、单 B7 worker 37032；guardian 16748/5884 存活；无重复/孤儿。
- 隔离端口：24237/24238/9671/9672/9680/9681 全 FREE；无 `probe_u1/u3/u5p` 残留进程。
- avail：12130→10291MB（≥6144）。
- **清理残差**：`%TEMP%\verify_u1_*` 目录仍留（本回复核 16:02 的 5 个 + 前次 15:36 的 5 个）；非进程孤儿，未删除（避免越界）。

**P5 = PASS**（临时目录残留为低风险清理项）。

---

## 6. P6 结论 —— **可交人类 live test（无阻断）**

- **部署后 U1/U3/U5p 盲复算全部 PASS**：U1 900/900 lost=0（RED 11/5/11，超时显式、崩溃释放）；U3 3000→2000 + durable 不变 + awaiting 不自动拒绝 + 尾读 1.011（off 8.004）；U5p 2050→2000 + tombstone 非 requested + 周期 swept=1 + 桥既有线程接线 + 0 新 Timer。
- **P1 部署加载成立**：三进程均新于 Wave5 mtime；18 端点样本全 200、无 504/502；日志洁净；60s 稳定；`start_dev --status unhealthy` 为 prebuilt 假阴性（端点为准）。
- **无阻断项**；唯一不可判定 = 集群树 TS 运行时消费侧（未跑 node/vitest）。
- **可交人类 live test**：建议真实回合覆盖 U1 共享写、U3 awaiting 决策、U5p 子代理终态；观察 `LedgerLockTimeoutError`、`awaiting_expired`、集群树 tombstone 展示。
- **不宣称全局闭合。**

---

## 7. 与部署叶自述不一致处

1. **`start_dev --status unhealthy`**：部署叶已自述为 prebuilt 假阴性；本次以 18 端点全 200 + `start_dev_state=ready` 独立确认（非实质不一致）。
2. **延迟数字**：部署叶核 `/session/status` 79.5ms、桥 `/api/session/status` p50 15.3ms；本次对应 10–23ms、1.56–35.43ms（p50 ~1.7ms），属采样/冷热方差，方向一致。
3. **“无孤儿”**：进程孤儿=0 确认；但 `%TEMP%\verify_u1_*` 测试临时目录仍留（非进程孤儿，属清理残差）。
4. **live 锁争用**：部署叶仅记录 `events.jsonl.lock` 15:51:17 出现；本次确认存在且无超时错误，但部署后 live 尚无新账本写，故“live 无死锁”无正样本，仅“无超时/异常证据”。

---

## 8. 残差与下一步

1. **集群树 TS 运行时消费侧 UNDECIDABLE**：tombstone `state="unknown"` 契约未变，但未跑 node/vitest；字面「已归档」标签未实现。
2. **prebuilt `start_dev --status` 假阴性**：持续存在；运维/验收须以端口+端点为准。
3. **U1 跨主机共享 FS**：advisory 锁不支持；每账本串行化（正确性优先，非推荐拓扑）。
4. **U3/U5p 设计级**：durable 账本 append-only 无轮转；awaiting TTL 仅标记不自动拒绝（符合设计）；tombstone 需消费侧标签适配。
5. **live 未覆盖**：部署后无真实回合；U1 锁争用、U3 awaiting 决策、U5p 周期清理均未在 live 流量下复现（仅隔离/合成）。
6. **清理**：`%TEMP%\verify_u1_*` 残留；建议后续统一清理。
7. **U6 卡/native RSS**：本轮不在 Wave5 范围，未覆盖。

---

## 9. 边界声明

- 未修改产品代码、未写 `public/`/共享 DB、未重启/停止共享核/桥/HSG/electron；只写 `test_reports/instances/incident_eureka_death/verify4/**`（pytest/import 的 `__pycache__`/`.pytest_cache` 为工具副产物）。
- 探针均临时目录 + 无窗子进程；按 PID 精确清理；无进程孤儿。
- **本报告为部署后末端盲复算输入，不构成全局闭合，不替代人类裁决。**
