# guardian_land 组级基线契约（A′：W1 + W2）

> 冻结时间：2026-11-20 23:10（中层 group lead）。所有叶按本基线交付；口径变更须回报中层，不得自行改方向。
> 人类裁决：A′ 两条独立守护线；lease 归口 prokaryon 守护（`kernel_instance.json` 唯一写方）；全部修好（W1/W2/W3）。

## 0. 环境事实（只读校验，2026-11-20 23:0x）

| 对象 | 值 |
|---|---|
| 在用栈 | start_dev pid **21988**（`--foreground`）、核 **30760**（23336）、桥 **31192**（8770）、HSG 20780（8779） |
| 4096 | 无监听 |
| avail | 12188 MB（≥6144） |
| 纪律 | **不得重启/杀 21988/30760/31192/20780**；真实复活只在隔离端口做 |

## 1. 契约不变项（硬）

- `public/**` 零写入。lease schema = `public/schema/kernel/kernel_sidecar.schema.json` 1.0.0（`additionalProperties:false`）→ **不得新增 lease 字段**；backend/truthDb 只能进 guard pidfile / events / logs（非公共契约）。
- `kernel_instance.json` 字段集与语义不变；prokaryon 守护成为**唯一写方**（旧 opencode 路径行为不变）。
- 默认后端：start_dev = prokaryon；kernel_guardian CLI 默认 = opencode（直调兼容），`--backend auto` 时读 `EUREKA_KERNEL_BACKEND`。
- 禁止 `taskkill /T` 用于任何对他路实例/共享面；守护自身内部既有的「同一已核验 PID 受控 /T」逻辑保持原样，不得扩大。

## 2. 文件写面与串行令牌

| 叶 | 可写文件 | 禁止 |
|---|---|---|
| 叶-W1 | `modules/模块0_核适配层/kernel_guardian.py`、`u0_kernel_standalone.py`、新增 `test_kernel_guardian_prokaryon.py` | 其它一切 |
| 叶-W2 | `modules/模块0_核适配层/u0_bridge_standalone.py`、新增 `test_u0_bridge_standalone_detach.py`；**仅必要时** `bridge_guardian.py`（须先回报） | 其它一切 |
| 叶-W3 | `start_dev.py`（**唯一令牌**） | 其它一切 |
| 叶-W4 | `test_reports/guardian_land/live/**`、`REPORT.md` | 产品代码 |

s0401 判定（start_dev.py = 入口文件 / 核心资产）：判 **ALLOWED（人类本任务逐项显式指令 + 精确范围：W1 ensure / W2 attach-only）**，范围外改动仍须请示。

## 3. W1 接口冻结（叶-W1 交付）

### 3.1 kernel_guardian.py

- 新增 `build_strategy(backend, ...)`（或等价 `KernelBackendStrategy`）：
  - `scan_ports: List[int]`；`other_backend_ports: List[int]`
  - `ownership`（opencode 用现有 `OwnershipPredicate`，**行为逐字不变**）
  - `spawn(port, env)` → `Popen`
  - `accept_health(body) -> bool`；`write_plane_ok(body) -> (bool, reason)`
- `KernelGuardian.__init__` 新参数（均可选，默认保持旧行为）：
  `backend="opencode"`、`truth_db=None`、`provider_contract=None`、`model_ref=None`、`host="127.0.0.1"`。
- prokaryon ownership（`ProkaryonOwnershipPredicate`，复用 F1/F2/F3 三态与 verdict 常量）：
  - F1+ ⇔ `norm(exe) == norm(sys.executable)`
  - F2+ ⇔ cmdline 同时含 `模块i_EurekaProkaryon`、`session/server.py`、`--port <canonical>`；若 `truth_db` 已配置且 cmdline 含 `--db`，其值须 `norm` 相等
  - F3 沿用出生证 createTime
  - F1− → basename 含 `opencode` ⇒ `foreign_kernel`，否则 `non_kernel`；判定矩阵与旧谓词一致
- prokaryon spawn argv（与 `start_dev.py:1027-1032` 同源）：
  `[sys.executable, <模块i>/session/server.py, "--host", host, "--port", str(port), "--db", truth_db]`，`cwd=<模块i根>`，stdout/stderr 追加到 `paths.stdout/stderr`，无窗 + detached。
  env = 守护 env 剔除 `INSTANCE_ENV_KEYS` 后注入：
  `EUREKA_KERNEL_BACKEND=prokaryon`、`EUREKA_KERNEL_PORT`、`EUREKA_KERNEL_BASE_URL`、`EUREKA_TRUTH_DB`、
  `EUREKA_MODEL_RUNNER=active`、`F701_MODEL_STREAM=1`、`EUREKA_MODEL_REF`、`EUREKA_PROVIDER_CONTRACT`、
  `EUREKA_KERNEL_DEFAULT_MODEL=deepseek:deepseek-flash`、`EUREKA_KERNEL_MIRROR_LEGACY_LIMIT=200`、
  `PYTHONPATH=<modules>`、`PYTHONUTF8=1`、`NO_PROXY=*`；**不得删除/打印 `DEEPSEEK_API_KEY`**。
- 扫描面：opencode `[4096..4115]`；prokaryon `[canonical]`；跨后端联合视图用于二核检测。
- 跨后端双核：任一见另一后端「ours」核 ⇒ 不 spawn，`action=cross_backend_kernel`（apply 后 emit ERROR + state degraded，不杀）。
- 写平面（`half_dead`）：
  - prokaryon：body 200 但 `ok/ready` 非真 ⇒ half_dead；`counters.event_append_lag_ms > EUREKA_KERNEL_WRITE_LAG_MS_MAX`（默认 30000）⇒ half_dead；`truth_db` 不可写（目录/文件 os.access）⇒ half_dead。
  - `_wait_healthy` 与 poll 健康判定都走 `accept_health + write_plane_ok`；half_dead 计入 miss（达阈值走既有 reclaim/respawn），emit `half_dead`。
  - opencode：`accept_health = body is not None`、`write_plane_ok = True`（**旧行为零变化**）。
- CLI：`--backend {auto,opencode,prokaryon}`、`--truth-db`、`--provider-contract`、`--model-ref`、`--host`；guard pidfile 增 `backend`（非公共契约）。
- 状态 `status_snapshot/status_report` 增 `backend`（add-only）。

### 3.2 u0_kernel_standalone.py

- 新增/转发：`--backend`、`--truth-db`、`--provider-contract`、`--model-ref`、`--host`。
- `launch_detached` 签名保持兼容（`guard_args` 已足够）；可加 `guard_args` 构造 helper，但不得改默认行为。

## 4. W2 接口冻结（叶-W2 交付）

### 4.1 u0_bridge_standalone.py

- 新增 `launch_detached(*, port, guard_path=None, sidecar_path=None, log_dir=None, stderr_path=None, events_path=None, env_extra=None, wait_ready_s=0.0, python=None, popen_factory=None, lock_factory=None, pid_alive_fn=..., now_fn=..., sleep_fn=...) -> dict`
  - 返回 `{"launched": bool, "reason": str, "guardPid": int|None, "guardPath": str, "command": list}`
  - 已有活 guard（pidfile + pid alive + cmdline 含 `u0_bridge_standalone`）⇒ `already_running`，不启第二个
  - launcher 短锁 `test_reports/bridge_launch.lock`；陈旧 pidfile 先删；detached + no-window + DEVNULL stdin；日志追加
  - env：剔除 `INSTANCE_ENV_KEYS`，**保留** `EUREKA_KERNEL_BACKEND` / `EUREKA_KERNEL_BASE_URL`（核目标由桥自身解析），强制 `PYTHONPATH=<modules>`、`PYTHONUTF8=1`
  - `--env K=V` 透传 env_extra
- guard pidfile 增 `createTime`（ISO）+ `createTimeMs`（int，取进程创建时刻；不可得则 null）。
- 事件默认落点修正：未显式 `--events` 时用 `DEFAULT_EVENTS_PATH`（`bridge_standalone_events.log`），修正 F-8。
- `run_guard` 保持：已有健康桥 ⇒ attach；否则首启；桥死亡由 `SharedBridgeSupervisor` 重起。**内核目标只由桥自身解析**（不在 start_dev 写）。
- `--stop` 只按 guard pidfile + sidecar 精确单 PID（保持）。

### 4.2 start_dev 侧（W3 使用）

- helper `ensure_bridge_standalone(env, port, sidecar_path, log_fn)`：探测 guard → 无则 `launch_detached` → 有界等 `bridge_health_info` 健康；
- 默认 shared 模式 = 「探测 → 拉起 standalone → attach-only」；`--legacy-bridge-guard` 才回退栈内 `SharedBridgeSupervisor`；
- 拉起失败/桥不健康 ⇒ **fail-loud**（不静默回落栈内 spawn）；
- prokaryon attach 后核对 `/healthz` 的 `kernelBaseUrl` 与本实例期望 base 一致，不一致 fail-loud（不覆盖）。

## 5. W3 接口冻结（叶-W3 交付，start_dev.py）

- 新参数 `--legacy-bridge-guard`（env `EUREKA_LEGACY_BRIDGE_GUARD=1` 等价）。
- helper `ensure_kernel_guardian(env, backend, port, truth_db=None, provider_contract=None, model_ref=None, log_fn=None)`：
  - 已探测到 fresh/alive guard ⇒ 不重复拉起；否则 `u0_kernel_standalone.launch_detached`，有界 8s 等 pidfile；
  - 显式转发隔离路径（若 env 有 `EUREKA_KERNEL_LEASE_PATH/GUARD_PATH/LOCK_PATH/...`）；
  - **不登记 RUNTIME、不做生命期看护**（只 ensure）。
- 调用时机：prokaryon → `ensure_prokaryon_kernel` 成功后 ensure；opencode → `probe_kernel_guard` 前 ensure（guardian 自起核，start_dev 仍不直接 spawn 核）。
- `_cleanup_runtime` 不得停独立 guardian / standalone bridge guard（不入 RUNTIME）。
- shared 且非 legacy：不创建 `SharedBridgeSupervisor` / `BridgeGuardian`，不改写桥 sidecar 的 `kernelBaseUrl`。

## 6. 红先证（两跑制）口径

每叶自证：修改前跑新增/修改判据 ⇒ 必须失败（RED，附命令+错误）；修改后同一命令 ⇒ 通过（GREEN）。
- W1 RED：`--backend prokaryon` 被拒（unrecognized）或 guardian 对 23336 无识别/无 lease。
- W1 GREEN：隔离 prokaryon 守护 adopt/spawn → 写 lease；杀核后自动重启（W4）。
- W2 RED：`u0_bridge_standalone.launch_detached` 不存在（AttributeError）。
- W2 GREEN：单元 + W4 杀桥自动重启。

## 7. 收口与残差

- 叶交付：改动 file:line、红先证两跑原文、测试命令+结果、未闭合项、回退开关。
- 中层负责交叉校验与 `REPORT.md` 整合；不自宣称整体闭合。
