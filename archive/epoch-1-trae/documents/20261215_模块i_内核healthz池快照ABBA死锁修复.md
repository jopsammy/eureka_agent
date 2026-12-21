---
timestamp: "2026-12-15 18:25:00"
issue_id: "模块i-20261215-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/aep/pool.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/aep/autoscaler.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/aep/test_pool_autoscaler_lock_order.py"
affected_modules: ["模块i"]
---

# 内核 /healthz 池快照 ↔ Autoscaler ABBA 自死锁修复

## 第一章：问题分析

### 问题现象

- 2026-12-15 18:13 起内核端口 23336 无响应：connect 约 2s 后 ConnectionRefused；
  `Get-NetTCPConnection` 显示 LISTEN backlog=1 满；桥 healthz 显示 kernelChannel down，
  所有 provider 不可用。
- 现场 py-spy 取证表明 MainThread 阻塞在
  `_BoundedThreadingHTTPServer.process_request (http_api.py:2542)` 的
  `_worker_slot.acquire()`（64 个 handler 槽全被占）；大量 handler 线程阻塞在
  `Pool.alive_shards`（pool.py `with self._lock`）/ `Pool.shards` / `Pool.shard_of`。
- 两个关键线程形成 ABBA 永久互锁：
  - `Thread-1573`：`RouterService.healthz (router.py)` → `Pool.snapshot_nonblocking`
    取得 **pool._lock** → `Pool._snapshot_locked` → `Autoscaler.status`
    （`autoscaler.py` `with self._lock`）**阻塞等 autoscaler._lock**；
  - `aep-autoscaler`：`Autoscaler.evaluate`（持 **autoscaler._lock**）→ `_current_n`
    → `Pool.alive_shards` **阻塞等 pool._lock**。
  - 互锁持续 → `/healthz` handler 不返回 → 64 槽耗尽 → MainThread accept 阻塞 →
    listen backlog 满 → 连接被拒。

### 影响范围

- 内核只在 `GET /healthz`（含 router `healthz()`）被调用且后台 autoscaler 运行时触发；
  一旦触发，整个 HTTP 服务被拖死（连接被拒），桥与 provider 观测全部失效。
- 此前 `healthz` 无人调用所以潜伏；今晨读面批只做单测、未在含 autoscaler 的运行态下
  打过 `/healthz`。

### 根因分析

- `Pool._snapshot_locked()`（pool.py：旧 1320-1329）在**持有 `pool._lock`** 时调用
  `autoscaler.status()`；而 `Autoscaler.status()` 与 `evaluate()/run_once()` 均在
  **持有 `autoscaler._lock`** 时调用 `_current_n(self.pool)` → `pool.alive_shards()`
  （需要 `pool._lock`）。
- 锁定嵌套方向相反：`pool._lock → autoscaler._lock` 与
  `autoscaler._lock → pool._lock` 同时存在，构成经典 ABBA 自死锁。
- 触发源 = 内核 `/healthz` 被 f34e 传输观测首次调用（`/healthz` 探活本身合理，
  根因在 pool 持锁调用 autoscaler；不改 f34e / 模块0）。
- 修复前文件指纹：
  - `aep/pool.py` mtime 2026-12-15 02:20:20，
    SHA256 `86E35E900173D78936DDB36429DBDD93B909D3E98D72FB7E6BFAFCBFC165C415`；
  - `aep/autoscaler.py` mtime 2026-12-15 02:22:28，
    SHA256 `AE14A1C5BD94920FF4A79F2F40CD32AE9F0C9BC50037572D561DA29D6F20DE17`。

## 第二章：修复方案

### 方案描述（统一锁序 + 健康面非阻塞）

1. **统一锁序规则（唯一合法嵌套方向）**：`autoscaler._lock → pool._lock`。
   **禁止**持有 `pool._lock` 时再取 `autoscaler._lock`。
2. `Pool._snapshot_locked()` 只构造 pool 块（去掉内部 `autoscaler.status()` 调用）；
   `Pool.snapshot()` 与 `Pool.snapshot_nonblocking()` 均在**释放 `pool._lock` 之后**
   再补齐 autoscaler 字段（锁外合并）。
3. `Autoscaler` 新增 `status_snapshot(current=...)`：**不触碰 pool（不取 pool 锁）**，
   以调用方传入的 pool 快照 `n_current` 计算状态；`self._lock.acquire(blocking=False)`
   可取则返回新鲜状态并刷新发布缓存，不可取则返回最近发布的状态缓存（降级不阻塞）。
   `Autoscaler` 维护只读发布缓存 `_status_cache`（在 `status()/status_snapshot()` 内刷新），
   初始值在 `__init__` 构造，保证锁不可得时字段结构仍完整。
4. `Pool.snapshot_nonblocking()`：
   - pool 锁可取：锁内只构 pool 块 → 释放 → 锁外调 `status_snapshot(current=...)`（非阻塞，
     失败/缓存降级）→ 合并返回；
   - pool 锁不可取（缓存回退/最小静态块）：**不调用任何 autoscaler 方法**、不取
     autoscaler 锁，直接返回缓存拷贝（`snapshot_stale=True`）或既有最小静态块。
   - 保持 G7 廉价不阻塞语义与既有对外字段（`shards/desired/current/last_action/
     cooldown_remaining_ms` 等）不变。
5. 同步 `Pool.snapshot()` 在释放 `pool._lock` 后调用 `autoscaler.status()`（同步可等），
   锁序为 `autoscaler → pool`，一致无环。
6. 全仓（`aep/` + `session/`）检查其他 pool↔autoscaler 持锁嵌套点：
   - `Autoscaler.evaluate/run_once/status` 持 `autoscaler._lock` 调 pool 方法 → 属
     `autoscaler → pool` 合法方向；
   - `aep/` + `session/` 内除 `Pool._snapshot_locked` 外未发现任何持 `pool._lock` 调用
     autoscaler 的点（`pool.autoscaler` 仅 pool.py 与 server.py 写属性、settings.py 调
     `apply_config` 且不持 pool 锁）。

### 替代方案

- 反向统一为 `pool._lock → autoscaler._lock`（让 `Autoscaler.evaluate/status` 不调用
  pool 方法）：`evaluate/run_once/status` 与 `shrink_to` 多处读取 pool 状态，改动面大且
  仍需在持 autoscaler 锁时调 `pool.scale/shrink_to`（本身取 pool 锁），反向会引入更多
  重排风险；否决。
- 仅给 `/healthz` 加超时/降级：不消除根因（其他 `pool.snapshot()` 同步路径仍 ABBA），
  否决。

### 风险评估

- 新 `status_snapshot` 在 autoscaler 锁忙时返回最近发布缓存（`desired` 可能滞后一个 tick），
  仅影响 `/healthz` 遥测观测，不影响扩缩决策/执行；且 `current` 用本次 pool 快照值刷新。
- 不改任何对外字段名与类型；既有测试断言（`/healthz.pool` 含 `desired/current/
  last_action/cooldown_remaining_ms`）保持。

## 第三章：实现步骤

- [x] 1. 新增红先证测试 `aep/test_pool_autoscaler_lock_order.py`：
      - 编排式 `snapshot_nonblocking` 与 `evaluate` 并发（旧实现 ABBA 死锁 → 超时失败）；
      - 并发 N 轮 `snapshot_nonblocking` / `snapshot` / `evaluate` 无死锁、字段完整；
      - pool 锁不可得时缓存回退路径不触碰 autoscaler 锁（mock 断言）；
      - autoscaler 锁被占用时 `snapshot_nonblocking` 不阻塞（G7）。
- [x] 2. 修改 `aep/autoscaler.py`：`status(current=...)` 可选 current；新增
      `status_snapshot(current=...)`（不触碰 pool、非阻塞自锁、缓存降级）；
      新增 `_status_cache` 发布缓存。
- [x] 3. 修改 `aep/pool.py`：`_snapshot_locked` 只构 pool 块；新增
      `_merge_autoscaler_status` 在锁外合并；`snapshot` / `snapshot_nonblocking`
      按新锁序与非阻塞语义返回。
- [x] 4. 先跑 RED（旧实现应失败），再落地修复跑 GREEN，再跑 `aep` 相关既有测试子集
      （`test_pool*` / `test_autoscaler*` / `test_health_debounce*` 等，≤5min/次）。
- [x] 5. 记录修复后 sha、结果与残余风险，更新本档状态。

## 第四章：预期效果

### 验证方式

- RED：编排式测试在旧实现上因线程 join 超时失败（证明判据非恒真）；
- GREEN：新实现下编排式与并发多轮测试通过、字段完整、无死锁；
- 回归：`aep/test_autoscaler.py`、`aep/test_health_debounce.py`、
  `aep/test_aep.py`（逻辑池相关子集）、`session/test_redteam_20261215_health_recover.py`
  等既有测试通过；不启停任何进程（不碰现场活栈/共享核/桥）。

### 回滚方案

- 回滚仅需恢复 `aep/pool.py` 与 `aep/autoscaler.py` 两文件到修复前 sha；
  测试文件可保留或移除。修复不触碰 `public/`、`.eureka/`、cherry 与真实 DB。

## 第五章：最终结果（2026-12-15 18:25）

### 修改点（file:line 与锁序规则）

- 统一锁序规则：`autoscaler._lock → pool._lock` 为唯一合法嵌套方向；**禁止**持
  `pool._lock` 再取 `autoscaler._lock`。
- `aep/pool.py`：
  - `_snapshot_locked`（约 1291-1325）：仅构 pool 块，移除内部 `autoscaler.status()`；
  - `_merge_autoscaler_status`（约 1327-1349）：在 `pool._lock` 外补齐
    `desired/current/last_action/cooldown_remaining_ms`（同步走 `status()`，非阻塞走
    `status_snapshot(current=...)` 失败降级）；
  - `snapshot`（约 1351-1359）：锁内构块 → 释放锁 → 锁外合并 → 更新缓存；
  - `snapshot_nonblocking`（约 1372-1429）：锁可取 → 锁内构块 → 显式释放 →
    锁外非阻塞合并；锁不可取 → 缓存拷贝/最小静态块，**零 autoscaler 调用**；
    最小块补齐降级字段结构（`desired/current/last_action/cooldown_remaining_ms`）。
- `aep/autoscaler.py`：
  - `_status_dict_locked`（约 728-739）与 `status(current=None)`（约 741-748）：
    保持同步语义并刷新发布缓存（锁序 autoscaler→pool）；
  - `_status_cache` 初始化（约 587-600）；
  - `status_snapshot(current=None)`（约 750-795）：**不触碰 pool**；自锁
    `acquire(blocking=False)` 可取 → 以传入 `current` 构新鲜状态；不可取 → 返回最近
    发布缓存（刷新 `current`），不阻塞、字段结构完整。

### 红/绿/回归结果

- RED（修复前旧实现，`pytest test_pool_autoscaler_lock_order.py -k orchestrated`）：
  `FAILED ... AssertionError: snapshot_nonblocking 死锁/超时（线程未返回）`（1 failed，4.45s）。
- GREEN（修复后同文件全量）：`4 passed in 0.26s`。
- 回归（均 ≤5min/次，全部通过）：
  - `aep/test_health_debounce.py + test_pool_concurrent_spawn.py + test_job_object.py`：22 passed / 8.21s；
  - `aep/test_autoscaler.py`：19 passed / 8.42s；
  - `aep/test_aep.py`：18 passed / 41.75s；
  - `session/test_redteam_20261215_health_recover.py`：25 passed / 0.50s；
  - `session/test_redteam_20261215_busy_pool.py`：17 passed / 0.67s；
  - `aep/test_pool_autoscaler_lock_order.py + test_health_debounce.py`：15 passed / 0.25s。
- 修复后文件指纹：
  - `aep/pool.py` SHA256 `DD7AE8C26B4F39F014BB19596DA7277C5184F098E639523FAF7674B8096279E3`；
  - `aep/autoscaler.py` SHA256 `212A33EC06021AC679FB47BD5739AFB53A28622EFE7F8D4E2F88ED6EA1714203`；
  - `aep/test_pool_autoscaler_lock_order.py` SHA256 `8880A5BA82016D364463D91F9A5E93EA03C78A9FAF055FC5466E77E2253D5BCA`。

### 其它 pool↔autoscaler 持锁嵌套点审计

- `aep/` + `session/` 全检：持 `autoscaler._lock` 调 pool 方法的点 = `evaluate` /
  `run_once` / `status`（+ 其内 `shrink_to` 的 pool 调用）→ 均属合法方向
  `autoscaler → pool`；
- 持 `pool._lock` 调 autoscaler 的点：原仅 `Pool._snapshot_locked` 一处（已消除），
  未发现其它处；`session/settings.py` 持 settings 锁串行调 `pool.apply_config` /
  `autoscaler.apply_config` / `pool.scale/shrink_to`，无 pool/autoscaler 反向嵌套；
  `session/server.py` 仅赋值 `pool.autoscaler` 与启动线程。
- 触发源记录：`/healthz` 由 f34e 传输观测首次调用（探活本身合理，根因在 pool 死锁）；
  未改 f34e / 模块0。

### 残余风险

- 非阻塞快照在 autoscaler 自锁被长操作持有时返回最近发布缓存的 `desired/cooldown`
  （`current` 已用本次 pool 快照 `n_current` 刷新），属健康遥测观测滞后，不影响扩缩
  决策与执行；同步 `snapshot()` 仍按原语义取最新 `status()`。
- 无缓存且 pool 锁被占时返回最小静态块，其 autoscaler 字段为降级默认值
  （`last_action.reason="pool_lock_busy"`），不与真实 autoscaler 状态混淆。
- 本次仅改 `aep/pool.py`、`aep/autoscaler.py` 与新增测试/变更档；**未启动、未重启、
  未终止任何进程**（未触碰现场内核 / 桥 / dev 栈 / 真实 DB / `public/` / `.eureka/` / cherry）。
