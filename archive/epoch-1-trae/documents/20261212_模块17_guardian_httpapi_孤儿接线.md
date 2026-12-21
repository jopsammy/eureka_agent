---
timestamp: "2026-12-12 00:00:00"
issue_id: "模块17-20261212-02"
status: "已关闭"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/server.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/router.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/http_api.py"
  - "d:/eureka_agent/modules/模块0_核适配层/kernel_guardian.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_mod17_r1_wiring.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_mod17_guardian_no_kill.py"
affected_modules: ["模块17", "模块i", "模块0"]
---

# 模块17 实件 #1/#2 + R-1（守护 slow≠dead / healthz comm / 启动孤儿对账接线）

> 上位契约：`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md`
> §三 断→判→接→续 / §四 判定阶梯 / §五 控制权分层 / §六 重启纪律 / §八 #1/#2。
> 本档为**变更留痕**（rules-6），先写后改。

## 一、问题分析

### 1.1 问题现象（契约反例 C1 / C5）

- **C1 孤儿**：`reconcile_startup_orphans()`（`execution.py:6356`，W1 已落）**尚未接线**——生产启动路径（`server.py` → `Pool` → `aep/shard_worker.py` → `ExecutionService`）从不在启动时调用它，硬杀/重启后在飞 run 无 `session.terminal`（`running-without-terminal > 0`）。
- **C5 慢→重启**：`kernel_guardian._poll_kernel_once` 在「lease PID 仍存活但 `/api/health` 短探不可达（慢/不可观测）」时走 `_consec_miss→_respawn`，把**传输波动当死亡**（「观测=故障通道」）。
- **#2 comm 读面**：核 `/healthz` 无 `comm` 块，桥/守护无法读取每通道健康信号（add-only 缺口）。

### 1.2 根因

- 生产 `ExecutionService` 位于 shard 子进程（`aep/shard_worker.py:91`），主进程 `RouterService` 无 `ExecutionService` 实例；启动对账须跨层触发。
- guardian 的运行期判死只依赖「lease PID 存活 + 浅探」，未区分「慢/未知（reconnecting/abnormal）」与「确死（disconnected_confirmed）」。

### 1.3 影响范围

模块0（guardian）、模块i（server/router/http_api）、模块17 契约落地。

## 二、修复方案

### 2.1 R-1 启动孤儿对账接线（生产启动即对账，§六-4 never-orphan）

跨层通道（不改 `shard_worker.py`，遵守写面边界）：

1. `http_api.py` 新增内部端点 `POST /session/reconcile-orphans`（add-only，不新增事件类型、不改 public 契约）：`app.service.reconcile_startup_orphans()` 存在则调用并回 `{ok,summary}`。
2. `router.py` 新增 `RouterService.reconcile_startup_orphans()`：对每个存活 shard POST 该端点，**每 shard 有界超时、失败隔离（不 mark_dead、不抛）**。
3. `server.py` `main()` 启动后经 **daemon 线程**调用 `router.reconcile_startup_orphans()`——不阻塞 `serve_forever`、失败不阻断启动、幂等（shard 侧 reconcile 幂等）。

### 2.2 #1 guardian：slow/unknown 只升级，仅确死重启（§四 4.2 / §六）

- 运行期判定：`pid_ok`（lease PID 存活）为**独立死亡证据的唯一门**。
  - `pid_ok=False`（进程退出）→ 死亡路径 → `_consec_miss→_respawn`（确死才重启）。
  - `pid_ok=True` 且 `comm_health` 已接线（生产/显式注入）→ **严格态**：浅探不可达 / half_dead / 深探不可观测 → `_escalate_slow`，**不累计 miss、不 respawn、不 terminate**（reconnecting/abnormal）。
  - `pid_ok=True` 且 `comm_health` 未接线（纯 legacy 注入单测）→ 保持既有语义（零回归）。
- 旁路采样：存活上报 `report_peer_alive(True)`；进程退出上报 `report_death("lease_pid_dead")`（→ 映射 `disconnected_confirmed`）；恢复上报 `report_revive`（防死证据粘滞）。
- **重启触发对账**：`_spawn_and_bind` 成功（首启 / respawn 共用）后 `_trigger_orphan_reconcile(port)` → POST 核 `/session/reconcile-orphans`（有界 3s、no-proxy、不抛）。
- `7×1s` 起搏重连保留（`_pacing_retry_attempts/interval`，未改）。

### 2.3 #2 http_api：`/healthz` 增 `comm` 块（add-only，纯缓存读）

- `body["comm"] = comm_health.healthz_block()`（A2 纯缓存读，绝不触发探测）；`comm_health` 不可导入则省略（add-only 降级）；
- 可注入 hook `app.comm_health_block_fn` 供测试；
- SSE `after_seq`/`Last-Event-ID` 续读链路经勘察**已完整**（`http_api.py:1928-2061`、`_assert_replay_window:1389`），本批仅补测试，不改实现；不新增事件类型、不改 public 契约。

### 2.4 替代方案与否决

- 直接改 `aep/shard_worker.py` 调 reconcile：**否决**——在本批写面边界之外（仅 server/router/guardian/http_api）。
- guardian 按 pid 存活直接判死（不改判定）：否决——正是 C5 缺陷本身。

### 2.5 风险评估

- 严格态仅在 `_comm_enabled`（生产 / 显式注入 comm）生效，legacy 注入单测零变化 → 低回归风险。
- reconcile 线程失败隔离、不阻塞启动；端点幂等，重复调用安全。

## 三、实现步骤

- [x] `http_api.py`：`_resolve_comm_health_block` / `_apply_comm_block` + `_handle_healthz` 增 `comm`；新增 `POST /session/reconcile-orphans` 路由 + `_handle_reconcile_orphans`。
- [x] `router.py`：新增 `reconcile_startup_orphans()` 扇出（`_http_pool` 直连、失败隔离）。
- [x] `server.py`：`_kick_startup_orphan_reconcile(router)` daemon 线程 + `main()` 接线（`import threading`）。
- [x] `kernel_guardian.py`：`default_reconcile_orphans_post` / `_trigger_orphan_reconcile` / `_comm_backend` / `_report_comm_peer_alive|death|revive` / `_poll_kernel_once` 严格态判定。
- [x] 新增测试：`test_mod17_r1_wiring.py`（session）、`test_mod17_guardian_no_kill.py`（模块0）。

## 四、预期效果

- **RED→GREEN**：
  - 孤儿接线：RED=启动后 reconcile 未调用（POST 404 / 计数 0）；GREEN=启动即调用，`summary.interrupted` 计入、孤儿收敛。
  - 守护不因慢重启：RED=alive+慢/不可观测仍 respawn；GREEN=alive 时不 respawn（仅升级），确死（pid 退出）才重启。
  - healthz comm：RED=无 `comm` 键；GREEN=有且为纯缓存读结果。
- **回滚方案**：三处接线均为 add-only / 线程隔离；移除 `_kick_startup_orphan_reconcile` 调用与 guardian 严格态分支即回退（不改既有 legacy 行为）。

## 五、结果（实测）

- 红先证（实测）：
  - guardian：消融 `strict_no_kill_on_alive=False`（模拟改前）→ `test_alive_slow_unreachable_does_not_respawn` FAIL（`spawn_calls` 含 3 条 port=4096 = 慢被当死重启）；恢复后 GREEN。
  - R-1：消融路由 `.../reconcile-orphans-DISABLED`（模拟改前）→ 端点用例 FAIL（`404 EUREKA_SESSION_NOT_FOUND "未知路径: POST /session/reconcile-orphans"`）；恢复后 GREEN。
- 回归（实测，全绿）：
  - 模块0（`test_mod17_guardian_no_kill.py` + `test_u0_kernel_guardian.py` + `test_u0_kernel_guardian_p3_deep_health.py` + `test_kernel_guardian_prokaryon.py` + `test_comm_health.py` + `test_comm_health_transport.py`）：**119 passed**。
  - 模块i（`test_mod17_r1_wiring.py` + `test_mod17_orphan_reconcile.py` + `test_f702_kernel_f2_sse_entry.py` + `test_server_system_hint.py` + `test_router_lease_healthz.py` + `test_healthz_counters.py`）：**46 passed**（13.05s）。
- 窗口标定：fake clock `poll_interval=5s`、`miss_threshold=3`（生产同源）；pacing `7×1s` 保留；无真实长阻塞（单案 ≪ 30s 代码级墙）。
- 残差：正式取证入口应经 `test_reports/_harness/test_entry_adapter.py`（本批用 `python -m pytest` 作开发期红/绿）；未宣称全局闭合（G2 由主线程）。
