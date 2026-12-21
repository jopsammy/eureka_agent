# W3/W4 生产栈重启 — 78 栈（offset=78, shared 模式）

- 执行时间：2026-11-21 11:54 — 12:01（+08:00）
- 执行叶角色：单闭合（停旧栈 → 起新栈 → 健康与 W3/W4 生效验证），顺序执行于同一端口窗口，未向下委派
- 代码版本：W3/W4 落地版（lease TTL 旁路 / HSG 有界重试 / runtime_ports 退出 unlink + 启动清死 pid / guardian_config 单点 / EUREKA_ISOLATION 默认 shared）
- 隔离模式：`shared`（人类要求保持）

## I-0 前置

- avail = 14129 MB（≥6144MB 硬门通过）
- 快照目录：`test_reports/guardian_w34/pre/`
  - `process_tree.txt`（root 3908 闭包 22 pid）
  - `status_pre.json` / `ports_pre.txt` / `runtime_ports_top_pre.txt` / `lease_pre.txt`
- 旧栈 PID（现场枚举，非盲用）：root 3908 / guardian 41620 / kernel 36364 / shard 32376 / bridge-standalone 3248 / u0_http_bridge 34380 / b7_worker 9604 / HSG 15296 / electron-vite 19768 / electron main 29800 + 6 子进程 / esbuild 39964 / conhost ×5
- 旧 lease：`modules/模块0_核适配层/data/logs/kernel_instance.json`，leaseId 329f99fb-…，gen=2，state=ready
- 旧 TTL 旁路：`kernel_instance.json.ttl.json` **不存在**（符合预期：旧栈跑的是 W3 之前代码）

## I-1 精确停栈（无 /T、无按名杀、无 start_dev --stop）

- 顺序：先停**监督者**（kernel guardian 41620 / bridge standalone 3248）以阻断自动重启，再按深度倒序（叶→根）逐 pid `Stop-Process -Id`，最后 root 3908。
- 停 supervision 后 kernel 36364 / bridge 34380 成孤儿（父链断，闭包不再包含），按原始快照 pid 逐个补杀，顺序 36364 / 32376 / 4460 / 34380 / 9604 / 35712 / 31180。
- 结果：原始 22 pid **全部死亡**（`alive_after=` 空）。停栈记录：`pre/stop_plan.txt`。

## I-2 端口释放

| 端口 | 状态 |
|---|---|
| 23336 kernel | FREE |
| 8770 bridge | FREE |
| 8823 | FREE |
| 5251 vite | FREE |
| 23411 api | FREE |
| 9411 cdp | FREE |
| 8779 hsg | FREE |

残留 guardian / bridge-standalone / start_dev：**none**（排除自身 shell）。

## I-3 起新栈

命令（offset=78 / shared）：
```
$env:EUREKA_SPECTRUM_OFFSET='78'; $env:PYTHONPATH='d:\eureka_agent\modules'; $env:EUREKA_ISOLATION='shared'
D:\miniconda3\python.exe D:\eureka_agent\start_dev.py --json
```
- rc=0，`status=ready`，`elapsedMs=37707`，`health.healthy=true`，`owner_check.status=ok`
- 原始输出：`start_json.json`

新 PID：

| 角色 | PID | 说明 |
|---|---|---|
| start_dev root（--foreground） | **19740** | 父 37340（一次性 launcher） |
| kernel guardian | **9864** | `modules.模块0_核适配层.kernel_guardian --backend prokaryon --port 23336` |
| prokaryon kernel | **33908** | I-7 重启后（启动时 36556） |
| aep shard worker | 见 live 树 | kernel 子进程 |
| bridge standalone | **22560** | `u0_bridge_standalone --port 8770 --env EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336` |
| u0_http_bridge | **23496** | 占用 8770 |
| b7_worker | 42956 | bridge 子进程 |
| HSG serve.py | **18164** | `:8779 --bridge-url 8770` |
| electron-vite | **33348** | 5251 |
| electron main | **39156** | 23411 / 9411 |

## I-4 基础健康

- `--status --json`：`status=healthy`，`host.healthy=true`，`kernel.ready`，`hsg.status=ready`（`status_post.json` / `status_final.json`）
- `GET :23336/api/health` → 200，**139ms**，`ready=true`
- `GET :8770/healthz` → 200，`kernelChannel=up`，`kernelBaseUrl=http://127.0.0.1:23336`
- `GET :8779/api/summary` → **200**

## I-5 W3 生效验证

### 5a TTL 旁路续约（实测）

文件：`modules/模块0_核适配层/data/logs/kernel_instance.json.ttl.json`

| 采样 | 时间 | renewedAtMs | ttlMs | generation | leaseId |
|---|---|---|---|---|---|
| T1 | 12:00:11 | **1795233606638** | 30000 | 1 | c219ef19-… |
| T2 | 12:00:23（间隔 12.0s） | **1795233621762** | 30000 | 1 | c219ef19-… |

- Δ = **15124ms**，单调递增 ✅；`ttlMs=30000` 存在 ✅
- I-7 重启后复核（gen=2）：renewedAtMs=1795233679351，leaseId=26ecf677-…（新 leaseId 下续约正常）
- 原始：`ttl_samples.json`

### 5b runtime_ports 启动清死 pid

- 启动前顶层投影：仅 `test_reports/runtime_ports_dev-78.json`，pid=29800（旧 electron main），creation=08:19:00
- 启动后：同名文件 **creation=11:59:54**，pid=39156（新 electron main）→ CreationTime 前移证明旧文件被**删除后重建**（覆盖写不会改 CreationTime）
- 删除清单：`runtime_ports_dev-78.json`（死 pid 29800 投影）1 个
- 保留清单：无其他顶层 `runtime_ports*.json`（`runtime_ports_archive_batch5/` 与 `*/userData/*/baselines/**` 下的快照不在清理范围，未触碰）
- 证据：`pre/runtime_ports_top_pre.txt` vs `runtime_ports_post.txt`
- 退出 unlink（`unlink_own_runtime_ports`）路径本次未走（未使用 `--stop`），以启动清理路径作为本次证据

### 5c HSG 有界重试配置可读

- `EUREKA_HSG_RETRY_ATTEMPTS` 默认 **6**；`EUREKA_HSG_RETRY_INTERVAL_S` 默认 **10** → 10s×6
- `_HSG_RETRY_STATUSES=('failed','unavailable')`，`should_retry_hsg('failed')=True`
- 探针：`_probe_hsg_env.py`；未制造 8779 占用

## I-6 shared 行为不变

- `start_dev_state.json`：`isolation=shared` ✅
- kernel **23336** / bridge **8770** / HSG **8779** —— 不随 offset 偏移（vite 5251 / api 23411 / cdp 9411 为实例端口）✅
- guardian 命令行无 `EUREKA_KERNEL_LEASE_PATH` 等 full 专属注入；bridge 仅 `--env EUREKA_KERNEL_BACKEND=prokaryon --env EUREKA_KERNEL_BASE_URL=…` ✅
- kernel 路径为共享默认：`modules/模块0_核适配层/data/logs/kernel_instance.json`、`test_reports/kernel_shared.lock` ✅
- bridge sidecar `instanceTag=dev-default` / `spectrumOffset=0` = 共享桥设计（pre-existing，与旧栈一致）

## I-7 快速复活抽检（PASS）

- 12:01 前 kill kernel 36556（+旧 shard 22288）
- guardian 自动重启：**16.2s**（≤30s ✅），新 kernel **33908**
- lease `generation 1 → 2`，leaseId c219ef19-… → 26ecf677-…，state=ready
- 桥 `kernelChannel=up`，base 23336
- 旧 kernel 子树无孤儿（36556 / 22288 / 38144 均 dead）
- 证据：`i7_revive.json`

## I-8 收口状态

`--status --json`（final）：`status=healthy`，`health={pid_alive,vite,api,bridge,hsg,core_healthy,healthy}=true`

最终端口 owner：

| 端口 | owner PID 角色 |
|---|---|
| 23336 | 33908 kernel |
| 8770 | 23496 u0_http_bridge |
| 8779 | 18164 HSG |
| 5251 | 33348 electron-vite |
| 23411 / 9411 | 39156 electron main |
| 8823 | FREE |

守护进程存在性：
- kernel guardian **9864**（`kernel_guardian --backend prokaryon --port 23336 --truth-db … --provider-contract … --model-ref Cherry-deepseek/deepseek-v4-flash`），guard record seq=22，state=ready，retry 未触发（total=0）
- bridge standalone **22560**（`u0_bridge_standalone --port 8770 …`）
- 无残留旧守护；无本栈孤儿

## 观察 / 未闭合项（不阻断）

1. `start_dev_state.json` 的 `kernel.pid` 仍记录 **36556**（启动时 spawn pid），guardian 重启后实际为 33908 —— 与旧栈同类现象（旧状态记 35472 / 实际 36364）。`--status` 的 health 判定为实时（healthy=true），但 pid 字段是 spawn 投影，属既有状态投影滞后，非本次回归。
2. `test_reports/guardian_land/live*` 遗留约 30 个 `aep.shard_worker`（父 PID 27108/34944 等）属他路装置遗留，**未触碰**。
3. 本次未验证 `runtime_ports` 的**退出 unlink** 路径（需走 `--stop`，任务明令禁用）。

## 失败项 / 回退

无。未触发回退。
