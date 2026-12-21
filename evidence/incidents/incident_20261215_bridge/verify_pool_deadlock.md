# 独立复核 V4：内核 `/healthz` 池快照 ABBA 死锁修复

- 复核时间：2026-12-15 18:32–18:36（本地）
- 角色：独立复核叶 V4（对抗性、只读）
- 范围：只读生产代码；未改代码；未启停任何进程；未访问真实 DB；仅新增本报告
- 被复核对象：叶 P（`20261215_模块i_内核healthz池快照ABBA死锁修复.md`）

## 结论

**PASS（核心锁序修复成立；附 2 项低风险、非阻断 GAP）**。建议接受本次 ABBA 死锁修复；GAP-1 / GAP-2 为异常降级/观测缺口，不影响无死锁结论，可作为后续小修。

- PASS：`pool._lock` 内已无 `autoscaler._lock` 获取；`/healthz` 路径在 pool 锁被占时非阻塞且零 autoscaler 调用；独立测试与自建反例多线程 storm 均无死锁。
- GAP-1（低）：autoscaler 状态异常时，`snapshot()` 直接省略 `desired/current/last_action/cooldown_remaining_ms` 四个字段（不崩溃、不伪造，但结构不完整）。
- GAP-2（低）：autoscaler 锁忙时 `status_snapshot()` 返回真实缓存值，但未设置 stale 标记；仅 pool 锁不可得路径设置 `snapshot_stale=True`。

## 一、代码独立审计

### 1.1 锁序（唯一方向 `autoscaler._lock -> pool._lock`）

已实读当前生产代码：

- `modules/模块i_EurekaProkaryon/aep/pool.py:1291-1325`：`_snapshot_locked()` 只构建 pool 块；方法内**无任何 autoscaler 调用**。
- `pool.py:1327-1349`：`_merge_autoscaler_status()` 在 `pool._lock` 外补齐字段；同步路径调 `autoscaler.status()`，非阻塞路径调 `status_snapshot()`。
- `pool.py:1351-1359`：`snapshot()` 先以 `with self._lock` 构块并释放，再调用 `_merge_autoscaler_status(nonblocking=False)`；之后才更新缓存。
- `pool.py:1372-1437`：`snapshot_nonblocking()`：
  - 取得 pool 锁：仅 `_snapshot_locked()`，`finally` 释放锁后才调用非阻塞合并；
  - 未取得 pool 锁：直接返回缓存拷贝（置 `snapshot_stale=True`）或最小静态块；**零 autoscaler 方法调用、零 autoscaler 锁获取**。
- `modules/模块i_EurekaProkaryon/aep/autoscaler.py:741-748`：`status()` 持 `autoscaler._lock`，`current is None` 时调用 `_current_n(pool)` → `alive_shards()` 取 `pool._lock`；方向为 `autoscaler -> pool`，与声明一致。
- `autoscaler.py:750-798`：`status_snapshot()` 用 `self._lock.acquire(blocking=False)`；可取得时只读自身配置/`_desired`/`_last_action` 等，不调用 pool 方法；不可取得时返回 `_status_cache` 拷贝并刷新 `current`；全程不触碰 pool 锁。
- `autoscaler.py:612-724`：`evaluate()/run_once()` 持 `autoscaler._lock` 调 `_current_n/_active_sessions/pool.scale/shrink_to`，均为合法的 `autoscaler -> pool` 方向。
- `autoscaler.py:587-599`：`_status_cache` 在 `__init__` 初始化，字段结构完整。

### 1.2 `/healthz` 路径

- `modules/模块i_EurekaProkaryon/session/router.py:4124-4210`：`RouterService.healthz()` 优先调用 `pool.snapshot_nonblocking()`（`router.py:4126-4131`）；`ready` 从快照 `n_current` 读取（`router.py:4139-4143`）；健康三态走 `pool.health_snapshot_nonblocking()`（`router.py:4182-4189`）。
- `router.py:4095-4103`：`_lease_agg_view()` 在无 lease 缓存时同样优先 `snapshot_nonblocking()`；不会调用 `pool.shards` 长锁（仅旧测试替身回退）。
- 未发现 `/healthz` 其他分支获取 `autoscaler._lock`；`pool.snapshot_nonblocking` 的 autoscaler 合并在锁外、非阻塞。

### 1.3 全仓静态审计（`aep/` + `session/`）

- 生产代码中 `autoscaler` 的引用仅限：`pool.py` 的 `_merge_autoscaler_status`、`autoscaler.py` 自身、`session/server.py` 注入与启动、`session/settings.py` 配置串行调用、`session/http_api.py` 停止/引用。
- `settings.py:247-286` 的 `_apply()` 只在自身 `settings._lock` 下依次调用 `pool.apply_config` / `autoscaler.apply_config` / `pool.scale`，两次调用之间 pool 锁已释放，无 pool/autoscaler 反向嵌套。
- 未发现除已消除的 `_snapshot_locked` 之外，持有 `pool._lock` 再取 `autoscaler._lock` 的生产路径；符合叶 P“全检仅此一处”的声明。
- 结构性备注（非当前缺陷）：若外部调用方在已持有 `pool._lock` 时调用同步 `snapshot()`，因 `RLock` 可重入且合并发生在 `with` 外层之后，理论上仍可能出现 `pool -> autoscaler` 嵌套；当前生产调用方无此用法。

### 1.4 字段完整性与缓存诚实性

- 正常路径：`snapshot()` / `snapshot_nonblocking()` 均包含原 autoscaler 四字段（`desired/current/last_action/cooldown_remaining_ms`）；实测与 `autoscaler.status()` 一致。
- 异常路径（GAP-1）：`_merge_autoscaler_status()` 捕获异常后 `status=None`，四字段**全部不写入**（实测 `pool_fields_present=true`，四字段均 `false`），而非保留默认结构。未崩溃、未伪造；但调用方若假定字段恒在，异常时缺键。
- 缓存降级（GAP-2）：实测 autoscaler 锁被占用且内部 `_desired` 已变为 7 时，`snapshot_nonblocking()` 返回缓存 `desired=1`、`current` 用 pool 快照刷新、字段齐全、无 `snapshot_stale` 标记。返回的是最后发布真实缓存（不伪造），但消费者无法区分缓存滞后与新鲜状态。P 的变更档已声明该字段可能滞后一个 tick。

## 二、独立复跑与反例证据

### 2.1 经 F40 唯一入口的测试复跑

命令经 `test_reports/_harness/test_entry_adapter.py`，case timeout=120s / whole timeout=120s，纯逻辑测试，不启动真实分片/桥/内核。

- 证据目录：`test_reports/f40_test_adapter/runs/20261215T103207Z_30980/`
- 结果：`PASS: 3`，`total_wall=5.912s`

| case | 内容 | 结果 |
|---|---|---|
| `lock_order` | `aep/test_pool_autoscaler_lock_order.py` | 4 passed in 0.18s |
| `aep_subset` | `aep/test_health_debounce.py` + `aep/test_autoscaler.py -k "not real_process"` | 29 passed, 1 deselected in 0.26s |
| `session_subset` | `session/test_redteam_20261215_health_recover.py` + `session/test_redteam_20261215_busy_pool.py` + `session/test_router_lease_healthz.py -k "not real_shards"` | 46 passed, 1 deselected in 1.36s |

说明：为遵守“不启停进程”，未复跑会启动真实子进程的 `real_process` / `real_shards` 用例；核心无死锁与行为回归由上述纯逻辑用例覆盖。

### 2.2 自建反例检查（并发 storm + 锁占用路径）

- 临时脚本：`C:\Users\jopsa\AppData\Local\Temp\opencode\verify_v4_counterexample.py`（仅内存对象，无 DB/无网络/无进程）
- 证据目录：`test_reports/f40_test_adapter/runs/20261215T103342Z_27940/`（adapter PASS，wall 1.564s）
- 脚本内置 15s 代码级 timer 硬墙；所有线程 join 限时。

实测输出（节选）：

```json
{
  "A_concurrency_storm": {
    "elapsed_s": 0.848,
    "counts": {"nb": 300, "sync": 100, "run_once": 300, "hold_pool": 80, "hold_auto": 80},
    "max_latency_ms": {"nb": 0.39, "sync": 212.65, "run_once": 192.76},
    "alive": [], "errors": [], "fields_ok": true
  },
  "B_healthz_pool_lock_busy": {
    "elapsed_ms": 0.06, "autoscaler_calls": [], "snapshot_stale": true, "ready": true
  },
  "C_sync_snapshot_status_failure": {
    "pool_fields_present": true,
    "autoscaler_fields_present": {"desired": false, "current": false, "last_action": false, "cooldown_remaining_ms": false},
    "last_action": null
  },
  "D_status_cache_fallback": {
    "elapsed_ms": 0.16, "live_internal_desired": 7, "returned_desired": 1,
    "returned_current": 1, "pool_n_current": 1,
    "snapshot_stale_present": false, "snapshot_stale": null,
    "fields_present": {"desired": true, "current": true, "last_action": true, "cooldown_remaining_ms": true}
  },
  "E_status_snapshot_no_pool_touch": {"desired_after_refresh": 7, "pool_touched": false}
}
```

反例要点：

- 300 次 `snapshot_nonblocking` + 100 次同步 `snapshot` + 300 次 `run_once`，同时有线程反复占用 pool 锁/autoscaler 锁；全部完成，无存活线程、无异常，非阻塞快照最大延迟 0.39ms。
- 持有 `pool._lock` 时调用 `RouterService.healthz()`：0.06ms 返回、`autoscaler_calls=[]`、`snapshot_stale=true`——`/healthz` 路径不阻塞、不取 autoscaler 锁。
- `status_snapshot()` 在 autoscaler 锁忙时返回缓存；锁空闲时刷新到 live `_desired=7`，且在 pool 方法被改为抛错时仍不触碰 pool。
- 同时确认 GAP-1（异常缺字段）与 GAP-2（缓存降级无 stale 标志）均存在且可复现。

## 三、边界/越界核查

核心改动文件指纹（与叶 P 变更档一致）：

| 文件 | mtime | SHA256 |
|---|---|---|
| `aep/pool.py` | 2026-12-15 18:23:58 | `DD7AE8C26B4F39F014BB19596DA7277C5184F098E639523FAF7674B8096279E3` |
| `aep/autoscaler.py` | 2026-12-15 18:23:24 | `212A33EC06021AC679FB47BD5739AFB53A28622EFE7F8D4E2F88ED6EA1714203` |
| `aep/test_pool_autoscaler_lock_order.py` | 2026-12-15 18:22:50 | `8880A5BA82016D364463D91F9A5E93EA03C78A9FAF055FC5466E77E2253D5BCA` |
| `.trae/documents/20261215_模块i_内核healthz池快照ABBA死锁修复.md` | 2026-12-15 18:26:06 | `47EAED44E9977843C99F813D6DC16DDD7011A9C4A3C3FA5A120BC0A7E4CD796C` |

- 模块 i 全树（排除 `data/`、`__pycache__`、`.pytest_cache`）在叶 P 窗口 `18:13–18:27` 内被改动的文件仅 3 个：`aep/test_pool_autoscaler_lock_order.py`、`aep/autoscaler.py`、`aep/pool.py`；`session/` 无改动。
- `public/`：窗口内改动 0；`18:05` 后改动 0。
- `.eureka/`：窗口内改动 0；窗口前最近改动为 `18:04:41` 的锚点状态文件，早于叶 P 修复窗口。
- `cherry-studio-v1.9/src`、`cherry-studio-v1.9/out`：窗口内改动 0（见下方备注）。
- `modules/模块0_核适配层` 生产代码：窗口内改动 0（`data/` 运行日志/状态变化来自活栈运行，非叶 P 改动）。
- 关键受保护/相关文件当前指纹：
  - `modules/模块0_核适配层/f34_eureka_guard.py`：mtime `17:05:16`，SHA256 `2CB72413F88C4C72C10203C7BADB773D0321E4D8CAC8B85B565EB5C1CBB4A7FC`
  - `modules/模块0_核适配层/u0_http_bridge.py`：mtime `17:26:42`，SHA256 `ED623BCF1825C1385AECD34EB8C2ADB632E2DF4D1954F176394E2D7B218E6AE2`
  - `modules/模块0_核适配层/u0_kernel_adapter.py`：mtime `17:26:26`，SHA256 `9C01EDCFB4294A0DA1B1298C97E4D40B500C81B2F1D51013D05050A76BF9F6FE`
  - `modules/模块i_EurekaProkaryon/session/router.py`：mtime `16:41:57`，SHA256 `E69CBE0214E9D16E672A68086D623DDB2CBA6198F8A8752B93833B16B019F1AA`
  - `modules/模块i_EurekaProkaryon/session/http_api.py`：mtime `15:35:36`，SHA256 `4DFC7BF16FB850730D89ACBBC89EC053EDDA77BBEBCD972216A523433F6F1CB1`
  - `cherry-studio-v1.9/src/main/index.ts`：mtime `17:53:51`，SHA256 `532493E20D1C868D87A213EAC8992FD69FF7149976D6AB37C422E6821DD1B852`
- 备注：`cherry-studio-v1.9/src` 有 8 个文件 mtime 为 `18:32–18:34`（opencode provider/i18n 相关），晚于叶 P 交接（18:26）且不在 `18:13–18:27` 窗口，不属于叶 P 本次修复。
- 未发现叶 P 越界写入 `public/**`、`.eureka/**`、cherry、f34e、模块0 生产代码。

## 四、现场只读核验（2026-12-15 18:33–18:36）

### 4.1 进程/代码加载

- 当前内核：PID **24404**，进程启动时间 **2026-12-15 18:26:53**（`kernel_birth/24404.json` createdAtMs 1797330413389；父进程 24600）；`pool.py` mtime 18:23:58 **早于**内核启动，且 `__pycache__/pool.cpython-313.pyc` mtime 18:24:03，确认 guardian respawn 的新内核加载的是修复后代码。
- `kernel_instance.json`：pid 24404，actualPort 23336，state ready。
- 桥：PID 24692（17:58:36 起，修复前已运行；桥不加载内核 pool 代码），`/healthz` 持续 `kernelChannel=up`、`kernelChannelSource=kernel_channel`、`build.stale=false`、`comm.bridge_to_kernel.state=healthy`。

### 4.2 端点连续实测（均 200）

| 端点 | 次数 | 最大耗时 | 结果摘要 |
|---|---|---|---|
| `GET http://127.0.0.1:23336/healthz` | 5 | 37.1ms | `ok=true, pid=24404, ready=true, pool.n_current=1, desired=1, current=1`；无 `snapshot_stale` |
| `GET http://127.0.0.1:23336/api/health` | 5 | 25.2ms | 200，ok=true，pid=24404 |
| `GET http://127.0.0.1:23336/session/status` | 5 | 46.0ms | 200，44896 bytes（注：内核直连路径为 `/session/status`；内核 `/api/session/status` 返回 404） |
| `GET http://127.0.0.1:8770/healthz` | 5 | 28.4ms | 200，`kernelChannel=up`，`kernelChannelAgeMs` ~0.9–1.9s，`build.stale=false` |
| `GET http://127.0.0.1:8770/api/providers/catalog` | 5 | 38.2ms | 200，4187 bytes，含 deepseek/eureka-local/MiniMax providers |
| `GET http://127.0.0.1:8770/api/session/status` | 5 | 23.2ms | 200 `{"data": []}`（桥侧别名；与内核 `/session/status` 对应） |

- 内核 `/healthz` 输出完整：`shards_health.healthy=["shard-1"]`，`counters` 正常，`pool.last_action` 为 `scale_down/idle_shrink`（7→1），`pool.shards` 中 shard-1 healthy。
- 连续 5 次 `/healthz` 均 <200ms，未见 handler 槽再次卡满/请求堆积迹象。
- 现场无连接拒绝、无 bridge kernelChannel down、无 provider catalog 503。

## 五、残余风险与建议

1. **GAP-1（低，非阻断）**：`_merge_autoscaler_status` 在 autoscaler 状态调用抛异常时仅捕获，不补齐四个字段。建议后续将降级块补齐默认结构（如 `desired/current` 取 pool 的 `n_target/n_current`，`last_action.reason` 标明 `autoscaler_status_unavailable`，`cooldown_remaining_ms=0`），避免契约缺键。
2. **GAP-2（低，非阻断）**：`status_snapshot` 缓存降级未在返回体中标记 stale；`/healthz` 读者仅凭 `pool` 块无法区分 autoscaler 字段是新鲜还是上一发布缓存。建议后续 add-only 增加 `autoscaler_status_stale=True` 或在合并时设置现有 `snapshot_stale`；不影响扩缩决策。
3. **缓存滞后**：autoscaler 锁忙（如 evaluate/run_once/shrink 迁移期间）时 `/healthz.pool` 的 `desired/cooldown_remaining_ms` 可能滞后一个 tick；`current` 已按本次 pool 快照刷新。属健康遥测滞后，不影响决策。
4. **f34e 探活频率/端点**：无需因本次死锁修改。`/healthz` 是语义正确的探活端点且现在非阻塞、低延迟；f34e 已保留 `/healthz` 优先 + 404/405 回退 `/session/status?busy_only=1`（`f34_eureka_guard.py:774-848`）。本次事故根因在 pool 持锁调用 autoscaler，而非探活本身；不建议在本修复中调整探活节奏/端点。
5. **接受建议**：**建议接受**叶 P 的 ABBA 死锁修复（核心锁序正确、现场恢复、独立测试/反例通过、未越界）。GAP-1/GAP-2 可在后续小批补齐，不阻断本次接受。
