# B1 桥接 worker 饥饿修复 · 改动摘要与复算

- 事故：Eureka 会话假死（组级契约 `../GROUP_CONTRACT.md`，根因 B1）
- 角色：B1 叶（`u0_http_bridge.py` 单写者）
- 变更档：`.trae/documents/20261204_模块0_Eureka会话假死桥接线程饥饿修复.md`
- 状态：代码 + 测试完成；**不宣称全局闭合**（组 lead 整合复跑 / 主线程独立复核待办）

## 改动文件与要点

| 文件 | 行 | 改动 |
|------|----|------|
| `modules/模块0_核适配层/u0_capacity_params.py` | ~161-187 | 新增单点参数 `BRIDGE_SESSION_STATUS_MAX_CONCURRENCY`（缺省 4）、`BRIDGE_SESSION_STATUS_TIMEOUT_S`（缺省 8.0）；env 覆盖 + 回退口 |
| `modules/模块0_核适配层/u0_http_bridge.py` | 341 | `_await_status_read(coro, timeout_s)`：status/active 核读有界（`asyncio.wait_for`，超界转 `KernelTimeoutError` -> 504；<=0 不设界） |
| 同上 | 3710-3711 | 模块级接入两常量（`_capacity.*`，测试可 patch） |
| 同上 | 2746 / 2769 | `_b7_should_warn_stale(reason,pid)` + `_b7_downgrade_if_stale` 接入：b7 陈旧 warning 去重（同 reason+pid 每 ≥1s 至多一条），降级语义不变 |
| 同上 | 7024-7064 | `_status_read_acquire/_status_read_release/_send_status_overloaded`：status/active 专用并发准入（非阻塞，超上限快速 503 `BRIDGE_SESSION_STATUS_OVERLOADED`） |
| 同上 | 7214-7243 | `_handle_session_status`：专用上限 + 有界读 + 有界 follower 等待 |
| 同上 | 8207-8235 | `_handle_native_active_sessions`：同上（共用 `session-status` 键/上限） |
| 同上 | 9642 | `_stream_events` metrics 取值容错：`getattr(getattr(self,"server",None),"_metrics",None)`（修复单测 mock 无 `server` 的既存失败） |
| 同上 | 10460 | `_ReadCoalescer.run(..., wait_timeout_s=None)` follower 有界等待 |
| 同上 | 7013-7022 | `_coalesced_read(..., wait_timeout_s=None)` 透传 |
| 同上 | 6951 | `parse_request`：`/healthz` 豁免 worker 槽（per-request 模式） |
| 同上 | 10030 / 10322 / 10597 / 10614-10618 | `_BridgeServerMetrics.mark_session_status` + snapshot add-only 计数（sessionStatusCapacity/Busy/Rejected/Timeouts）；server 构造 `_status_slot` |
| `modules/模块0_核适配层/test_u0_bridge_status_starvation.py` | 新增 | fake slow kernel 60s + 50 并发：S1–S6 判据（有界失败/healthz<1s/worker 有界/恢复/豁免/去重） |

## 复算命令

```powershell
# 新套件（fake slow kernel，无需真实核；纯进程内）
& D:\miniconda3\python.exe -m pytest modules/模块0_核适配层/test_u0_bridge_status_starvation.py -v

# 现有相关 bridge 测试（不含 slot_decouple；见下）
& D:\miniconda3\python.exe -m pytest `
  modules/模块0_核适配层/test_u0_http_bridge.py `
  modules/模块0_核适配层/test_u0_bridge_overload.py `
  modules/模块0_核适配层/test_u0_connection_pool_limits.py `
  modules/模块0_核适配层/test_u0_b7_guard_healthz.py -q

# slot_decouple 的 A2 依赖「可达核 / prokaryon env」才不受 4s 冷探测干扰
$env:EUREKA_KERNEL_BACKEND="prokaryon"
& D:\miniconda3\python.exe -m pytest modules/模块0_核适配层/test_u0_bridge_slot_decouple.py -q
Remove-Item Env:EUREKA_KERNEL_BACKEND

# 证据脚本（slow-kernel 高并发 + 豁免 RED/GREEN + cap 对照）
& D:\miniconda3\python.exe <b1_evidence.py>   # 输出见 02_slow_kernel_evidence.txt
```

## 实测证据（02_slow_kernel_evidence.txt，fake slow kernel hang=60s）

- healthz worker 槽豁免 RED/GREEN（workers=1，槽被占满）：
  - OLD(无豁免)：healthz **超时失败 2.005s**
  - NEW(豁免)：healthz **200 / 0.002s**
- 专用并发上限对照（status timeout=2s，50 并发）：
  - **cap=4**：`workerBusy=4`（worker=24）；status = **4×504 + 46×503**，最大 status 耗时 2.02s；
    healthz 200/0.004s；rejected=46，timeouts=4；恢复 200。
  - cap=0（模拟旧无界并发）：`workerBusy=24`（占满全部 worker）；status = 50×504，最大 6.04s（两波）。
- 结论：专用上限把 status 占用的 worker 从「全部 24」压到「4」；健康探针始终 <1s 可服务；
  status/active 有界失败（504 超时 / 503 过载），无 300s 级悬挂。

## 测试结果

- 新增套件：5 passed（`01_pytest_new_and_existing.txt` 内）。
- 现有相关：**114 passed**（`01_pytest_new_and_existing.txt`：starvation + http_bridge + overload +
  connection_pool_limits + b7_guard_healthz）。
- slot_decouple：**14 passed**（`01b_pytest_slot_decouple.txt`，prokaryon env）。
- 其他 bridge 相关批量：**104 passed / 1 failed**（`01c_pytest_bridge_related.txt`）——
  唯一失败 = `test_u0_b7_guard_telemetry.py::TestT2BoundedRotation::test_t2_rotation_preserves_rows`
  （`13 != 20`），**隔离复现同样失败、与本改动无交互（b7 日志轮转子系统，未触碰）**，登记为域外既存残差。

## 回退开关

- `EUREKA_BRIDGE_SESSION_STATUS_MAX_CONCURRENCY=0` → 关闭专用上限（旧无界并发）。
- `EUREKA_BRIDGE_SESSION_STATUS_TIMEOUT_S=300` → 恢复旧 300s 等待/读超时（近似旧行为）。
- 代码级：还原 `_status_slot`/`wait_timeout_s`/`parse_request` healthz 分支即逐字节旧行为。

## R-2 回炉（2026-12-05，独立复核 `verify/VERIFY_REPORT.md` R-2）

> 复核发现：`/healthz` 虽已豁免 worker 槽，但其 `kernel_backend_healthz_block()`
> 调 `kernel_backend_info()`；当 `EUREKA_KERNEL_BACKEND` 未显式设置时，`probe(refresh=False)`
> 在缓存过期时仍会同步探测 `/healthz`+`/api/health`（每次 ≈5s），故上轮「慢核下 healthz <1s」
> 因 stub 该块而是**条件性结论**。本轮回炉修复。

| 文件 | 行 | 本轮改动 |
|------|----|----------|
| `modules/模块0_核适配层/u0_kernel_adapter.py` | 407 | `kernel_backend_info(refresh=False, cached_only=False)` 增 `cached_only` 形参 |
| 同上 | 422-437 | 文档化：`cached_only=True` = 纯缓存读、绝不联网；含「缓存过期刷新」策略取舍 |
| 同上 | 454 | prokaryon 分支：`refresh and base and not cached_only` 才 `_sync_base_health_ok` |
| 同上 | 460-465 | opencode 分支：`cached_only` 时 health 仅取 `_health_cached`（不回退通道状态、不联网） |
| 同上 | 471-478 | opencode 身份：`cached_only` 时只读 `_identity_cached`（不调 `_probe_backend_identity` 网络） |
| `modules/模块0_核适配层/u0_http_bridge.py` | 4096-4109 | `kernel_backend_healthz_block()` 改调 `kernel_backend_info(cached_only=True)` |
| `test_u0_bridge_status_starvation.py` | 324-441 | 新增 `TestHealthzNoKernelProbeR2`（3 例：GREEN/RED/端到端 HTTP） |

- **刷新策略 = (b)**（接受 unknown 直到下一次非 healthz 路径刷新；不建后台定时器）。
  依据与「避免永久 unknown」：grep 确认 `kernel_backend_info` **无生产非 healthz 调用方、无 `refresh=True` 调用方**；
  - prokaryon（生产缺省，start_dev 注入）：`_BACKEND_HEALTH` 由每次 strict 核读
    `_request_json`→`_ensure_strict_ready` 在 TTL(5s) 过期时经 `_async_base_health_ok` 刷新
    ⇒ `cached_only` 的 health 随真实流量更新，**非永久 unknown**；
  - opencode（env 未显式设置）：本路径无生产调用方，healthz 走 `cached_only` 时缓存缺失→`unknown`（诚实）；
    通道活性仍由 healthz 顶层 `kernelChannel`（真实请求维护 `KERNEL_CHANNEL_STATE`）表达，不失明。
  - 不选 (a) 后台定时器：避免引入新观测线程生命周期（合 §4.16 有界/可收尾）。

### R-2 实测（`05b_r2_measure.txt`，`_probe_backend_identity`/`_sync_*` 均为 sleep 5s 探针）

```
A) kernel_backend_info(cached_only=True): elapsed=0.000s state=unknown health=None probe_calls=0
B) GET /healthz: status=200 elapsed=0.007s kernel_backend.state=unknown probe_calls=0
```

- 缺省路径 RED 反证（`TestHealthzNoKernelProbeR2::test_default_path_would_probe_red`）：
  `kernel_backend_info()`（cached_only 缺省）确实调用身份探测并 ≥5s —— 证明被拦截点真实存在。
- 本轮测试：`test_f37_w1_kernel_identity.py` + `test_u0_kernel_backend_r13_5.py` +
  `test_u0_bridge_status_starvation.py` = **30 passed**；相关回归（http_bridge/overload/
  connection_pool_limits/b7_guard_healthz）= **109 passed**（`04_r2_pytest_regression.txt`）；
  slot_decouple = **14 passed**（`04b_r2_slot_decouple.txt`，prokaryon env）。

### 措辞更正（复核要求 5）

- 上轮 `03_diff_summary.md`/回报将 `u0_kernel_adapter.py` 列入改动文件，但该文件当时 mtime
  2026-12-03，**实际未改**（复核已确认）。**本轮 R-2 才首次实际修改** `u0_kernel_adapter.py`
  （`cached_only`）；上方 R-2 文件表即本轮真实改动。

### 共享桥热加载与线上验证（复核要求 6）

- 共享桥 8770 pid **34824 启动于 23:31:18**，早于修复文件写入（`u0_http_bridge.py` 约 00:31、
  本轮 adapter 约 01:0x）⇒ **未热加载新代码**；此前 `bridge.log` 的 504/502/503 属**旧桥代码**行为，
  **不得**作为 B1 线上验证。
- 真实共享面端到端（重启桥/核加载新代码）= **未验证**，需人类授权重启/隔离实例活测。

## 残差（诚实登记）

1. 本叶只修**桥侧 worker 饥饿**；核侧 K1（`/session/status` O(全历史) 扇出）仍会让 status 变慢——
   本修复使其**有界失败且不再拖垮全桥**，但 status 语义延迟需 K1 叶收敛（cross-leaf）。
2. R-2 已修：`/healthz` 的 `kernel_backend` 块改 `cached_only=True`，**本身不再同步探测核**
   （见上「R-2 回炉」实测 0.007s / state=unknown / probe_calls=0）。仍存在：真实 provider/真实核慢下
   1200s 级行为、真实共享桥/核**热加载**后的端到端未活测（需授权重启/隔离实例）；本叶用
   fake slow kernel + 5s-sleeper 探针隔离归因。
3. `test_u0_b7_guard_telemetry` 轮转行守恒失败（域外既存）；`test_u0_connection_pool_limits` 若全局
   设 `EUREKA_KERNEL_BACKEND=prokaryon` 会因 strict 前置门 peak=0（测试调用面互相干扰），按文件隔离跑。
4. 未做 >5min / 真实共享桥/核重启；未触碰 8770/23336/8779/用户 electron。
