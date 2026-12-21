# K1 改动清单与关键 diff（`/session/status` 扇出修复）

> 仓库无提交历史（`git log` = 无 commit），故以「改动文件 + 关键 diff」呈现，不使用 `git diff`。

## 一、改动文件

| # | 文件 | 类型 | 说明 |
|---|---|---|---|
| 1 | `modules/模块i_EurekaProkaryon/session/http_api.py` | 改 | `_opencode_session_status` 拆为快速路径 + 旧路径；新增 `_session_status_fast_enabled` / `_paginate_session_rows` / `_all_status_rows` / `_collect_busy_ids` / `_opencode_session_status_legacy` |
| 2 | `modules/模块i_EurekaProkaryon/session/router.py` | 改 | 新增 `active_session_ids()`（返回 `(busy_set, complete)`，O(busy) 权威 busy + 显式完整性）、`status_snapshot()`（整快照只 catch_up 一次 + rowid 信号/TTL 门控）、`_status_ledger_signature()`、`_open_readmodel_readonly()`；常量与 init/shutdown 配套；**未改** `state()` / `list_sessions()` / `_readmodel_catch_up()` 语义 |
| 3 | `modules/模块i_EurekaProkaryon/session/execution.py` | 改 | 新增 `active_session_ids()`（返回 `(busy_set, True)`，分片内存 busy 集合，只读，天然完整） |
| 4 | `modules/模块i_EurekaProkaryon/session/test_session_status_scale.py` | 新增/改 | 规模测试 + R-1 fail-closed：state() 次数=busy 数、不随 N 线性；busy 判定边界；无 scan→legacy；scan 抛错/不完整→5xx（不 legacy）；真实 router 单分片失败→complete=False；HTTP 503。 |
| 5 | `.trae/documents/20261204_模块i_Eureka会话假死内核状态扇出修复.md` | 新增 | rules-6 变更档（四章） |
| 6 | `test_reports/instances/incident_eureka_death/k1/*` | 新增 | 复测脚本 `measure_k1.py`、诊断探针 `probe_shard.py`、`RESULT.md`、`k1.json`、`pytest.log` 等 |

**未触碰**：`public/`、`.eureka/{rules,skills,config,anchors}`、`opencode/`、`cherry-studio-v1.9/`、readmodel/projector/query（核心全扫 `catch_up` 未改）、共享运行期 DB（只读/副本）、共享核 23336 / 桥 8770。

## 二、关键 diff（语义摘要）

### http_api.py —— `_opencode_session_status`（旧逐行 → 快速路径）

```diff
-def _opencode_session_status(service):
-    rows = paginate(list_sessions)          # ≤20 页
-    for row in rows:
-        frame = service.state(sid)          # O(全部历史) 逐会话扇出（durable fetch_events(5000)）
-        effective = frame.state or row.state
-        status[sid] = busy if effective=="busy" else idle
+def _opencode_session_status(service):
+    if not _session_status_fast_enabled():          # EUREKA_SESSION_STATUS_FAST=0 → 旧实现逐字保留
+        return _opencode_session_status_legacy(service)
+    busy_ids = _collect_busy_ids(service)           # 无 callable→None(legacy)；抛错/不完整→ExecutionError 503
+    if busy_ids is None:
+        return _opencode_session_status_legacy(service)
+    rows = _all_status_rows(service)                # 优先 status_snapshot()（整快照一次 catch_up）
+    candidates = busy_ids ∪ {row.sid for row in rows if row.state=="busy"}
+    confirmed = {sid for sid in candidates if service.state(sid).state=="busy"}  # 仅候选确认
+    status[sid] = busy if sid in confirmed else idle
+    for sid in confirmed if sid not in rows: status[sid] = busy   # 不在页内也不漏报
```

- **`state()`/durable 扇出 = O(busy)**（调用次数 = |候选 busy|，与 N 无关）；**readmodel 行查询 = O(total sessions)**（每请求全量 `rm_session` 行 + 响应组装；暖态 ~20-100ms，非扇出）。
- `_collect_busy_ids` 三态：**无** `active_session_ids` callable → `None`（回退 legacy）；**完整** → `set`；**callable 抛错 / 分片扫描不完整** → `ExecutionError(EUREKA_NOT_READY, 503)`（**不**回退 legacy）。

### router.py —— `active_session_ids()` 返回 `(busy, complete)`（R-1 回炉）

```diff
-def active_session_ids(self, *, deadline_s=3.0) -> set[str]:
+def active_session_ids(self, *, deadline_s=3.0) -> tuple[set[str], bool]:
     busy = {sid for sid, meta in self._meta.items() if meta.state==_BUSY}   # 本进程 prompt 已置 busy
+    complete = True
     for shard in pool.alive_shards():                                       # shard 内存执行态（权威）
-        GET /session?state=busy&limit=200 （有界翻页 ≤10 页；单分片失败降级；整体 deadline 3s）
+        GET /session?state=busy&limit=200 （有界翻页 ≤10 页；整体 deadline 3s）
+        # 单分片 _http 失败/超时/非 dict/翻页截断/整体 deadline 超 → shard_ok=False → complete=False
         busy |= {row.session_id ...}
-    return busy
+    return busy, complete
```

- **单分片失败不再静默降级**：`complete=False` 使调用方 fail-closed（503），缺失分片上的 busy 不会被报成 idle。

### router.py —— `status_snapshot()`（整快照一次 catch_up + 门控）

```diff
+def status_snapshot(self) -> list[dict]:
+    sig = self._status_ledger_signature()          # truth 库 event 表 MAX(rowid)（只读）
+    with self._status_snapshot_lock:
+        rm = self._ensure_readmodel()
+        skip = caught_once and (within_ttl_500ms or sig==last_sig)   # 账本无新增/短 TTL → 跳过全扫
+        if not skip: rm = self._readmodel_catch_up(); last_sig=sig
+    if rm: for page in readmodel.list_sessions(limit=200): rows[sid]={sid,state}   # 查询仅毫秒级
+    rows |= {sid: meta.state for sid,meta in self._meta.items()}                   # 新会话并集
+    return list(rows.values())
```

- `_status_ledger_signature` 经 readmodel 的 `open_readonly`（mode=ro + query_only）取连接，**不**在执行面写 `sqlite3.connect`（通过 `guards.assert_no_local_sqlite_write` 静态自检）。

### execution.py —— 分片权威 busy（返回 `(busy, True)`）

```diff
-def active_session_ids(self) -> set[str]:
+def active_session_ids(self) -> tuple[set[str], bool]:
     with self._lock:
-        return {sid for sid, sess in self._sessions.items() if sess.state == _BUSY}
+        busy = {sid for sid, sess in self._sessions.items() if sess.state == _BUSY}
+    return busy, True   # 分片内存是本分片完整真相
```

## 三、契约与语义不变

- `/session/status` 响应形状 `{session_id: {"type": "busy"|"idle"}}` 不变；U0 判读 `type != "idle"` 即 busy 不变。
- `/api/session/active|status` 契约不改（本轮未触碰桥侧）。
- busy 权威来源 = 存活 shard 内存 `sess.state`（`GET /session?state=busy`，反映 active_message / in-flight bash，规避列表行滞后）；并集 router `_meta.state==busy`；兜底列表行 `state=="busy"`；候选经 `state()` 权威确认，异常按候选 busy（不漏报）。
- **fail-closed 口径（R-1 更正）**：
  - **撤回**旧表述「分片异常必回退 legacy」；
  - 正确口径：**分片扫描不完整（任一存活分片失败/超时/截断）→ `ExecutionError(EUREKA_NOT_READY, 503)`（fail-closed，不 legacy）**；**仅当 service 无 `active_session_ids` callable（旧 fake / 无能力源）才回退 legacy**。
  - 闭集错误码：复用 `EUREKA_NOT_READY`（`STATUS_BY_CODE=503`），**未新增**错误码（`public/schema` 对齐）。
  - 路由已确认：`_opencode_session_status` 调用点在 `try` 内，`except ExecutionError` → `_send_json(exc.status, exc.to_body())`，不会 500 traceback。
- 回退开关：`EUREKA_SESSION_STATUS_FAST=0` → 旧逐行 `state()` 实现（`_opencode_session_status_legacy`，逐字保留）。

## 三-bis、R-1 回炉新增/更新测试（`test_session_status_scale.py`，17 用例）

| 用例 | 断言 |
|---|---|
| `test_scan_error_fails_closed_5xx_not_legacy` | scan 抛错 → `ExecutionError` status=503 / code=`EUREKA_NOT_READY`；legacy 调用计数=0 |
| `test_scan_incomplete_fails_closed_5xx_not_legacy` | 不完整（partial busy）→ 503；不 legacy |
| `test_router_scan_partial_shard_failure_is_incomplete` | 真实 `RouterService`：1 shard 超时 + 1 shard busy → busy 不丢且 `complete is False` |
| `test_router_scan_all_shards_ok_is_complete` | 全 shard 正常 → 两 shard busy 合并且 `complete is True` |
| `test_http_scan_error_returns_503_not_false_idle` | HTTP `/session/status` → 503 错误信封，非 `{sid:idle}` 映射；不 legacy |
| `test_http_incomplete_scan_returns_503_not_false_idle` | 超时分片 busy 会话**不得**报 idle（503，非 200 映射）；不 legacy |
| 其余（规模/busy 边界/无 scan→legacy/HTTP 形状） | 保持原断言（`active_session_ids` fake 已改返回 `(set, complete)`） |

## 四、复算命令

```powershell
# 单测（含规模 / 既有回归）
& "D:\miniconda3\python.exe" -m pytest "modules/模块i_EurekaProkaryon/session/test_session_status_scale.py" "modules/模块i_EurekaProkaryon/session/test_w3_session_status.py" "modules/模块i_EurekaProkaryon/session/test_router_lease_healthz.py" -q
# 隔离复测（隔离端口 + 1101 副本）
& "D:\miniconda3\python.exe" "test_reports/instances/incident_eureka_death/k1/measure_k1.py"
```
