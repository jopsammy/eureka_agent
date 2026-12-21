# W3-G5 · f34_hang_guard_live probe 落成 + 隔离 smoke

- 角色：f34-product-wiring / W1-G5 叶（端到端装置）
- 性质：`--live` 从 SKELETON 落成可用装置；smoke 为**开发核验**，非正式证据、不冒充 PASS
- 召回：G0-zero-mask-meta-discipline-ritual（Zero/lelouch）逐节点显式加载
- 消费者：W3 G6（正式执行经 `test_entry_adapter.py --mdlt-gate hard --recipe f34_hang_guard_live`）

## 1. 实现范围（`probe/f34_hang_guard_live_probe.py`）

| 阶段/臂 | 实现 |
|---|---|
| 实例解析 | offset→`test_reports/instances/dev-<N>/`；读 kernel lease(`actualPort`/pid)、bridge sidecar(`bridgePort`/kernelBaseUrl)、runtime_ports、f34 pidfile/heartbeat、truth DB、seed |
| P0 | 九项 checks：`target_identity`（lease+pid+port+sidecar 端口一致）/`port_reconcile`（listen owner）/`kernel_health`(`/healthz`→`/api/health`)/`agent_api`(bridge `/healthz`)/`eureka_state`(seed/config)/`provider_model`(deepseek-flash 三级只读)/`guard_health`(pid+heartbeat fresh+端口指向本实例)/`input_surface`/`resource`(avail≥6144) |
| P1 | 桥 `POST /api/session` + `POST /api/session/<sid>/prompt` 注入 600s 静默 bash（含唯一 needle）；注入前写 `pids.json` 基线；注入后读回 bash part + 采进程树 |
| P2 | truth DB `rm_part/rm_terminal` 观察：bash part `interrupted` / terminal `cause=arbitrated` / `cancelReason.source=arbiter` / 父根 delta（消息 seq 基线 vs settle 后）/ heartbeat fresh；终止后 PID 消失 + `orphans.json` + `kill_method.json`（从 bash part typed error 提取，缺失即 `unknown`→不可判 cleared）；红先证两跑（假 check 不得 PASS） |
| grant 臂 | 隔离 grant 路径直验 `time_wall_grant`：approve=issue→consume 单次（timeout 600）/ deny/无 grant=consume None=clamp 300 / 指纹不符自填绕过=miss |
| guard kill→watch | 精确 PID terminate → 轮询 pidfile/heartbeat 观察 watch 重启 + 核桥 owner 不变；未恢复记 `watch_not_recovered_or_not_armed`（不假绿） |
| P3 | run-scoped 证据/`time_wall.json`/`orphans.json`/`phases.jsonl`/四值归并；subset run（无 e2e）不得报 PASS |
| 时间墙 | 代码级 watchdog（case_wall+30s→os._exit 124）+ 每步 socket timeout ≤30s + 轮询 deadline |

## 2. Smoke 命令

```powershell
python test_reports/f34_product_wiring/probe/f34_hang_guard_live_probe.py `
  --live --offset 300 --arms preflight,e2e,grant `
  --case-id smoke_20261202_213035 `
  --evidence-dir test_reports/f34_product_wiring/runs/smoke_20261202_213035 `
  --window-ms 8000 --case-wall 115
```

- 隔离 offset 300 六口预检：5473/9633/23633/23636/9070/9079 全 FREE；共享 23336/8770/8779/23333 未触碰。
- 未起栈（`full` 约 3.7GB + Electron boot >120s；且 G2 `ensure_hang_guard` 未就绪）；按任务口径 P0 `BLOCKED` 并说明。

## 3. Smoke 结果（四值）

| 项 | 值 |
|---|---|
| overall | **BLOCKED**（`arm_blocked:e2e`） |
| preflight | **BLOCKED(instance_unavailable)**：offset 300 无 lease/sidecar/guard；resource=true（free_mb=10774≥6144） |
| grant 臂 | **PASS**（approve: grant issued, timeout=600, consume single-use, self-fill blocked；deny: no grant → clamp 300，awaiting terminate=0） |
| e2e 臂 | **BLOCKED**（preflight 未过，未进入被测路径） |
| exit code | **2**（BLOCKED；不假绿） |
| elapsed | 7.23s（≤ case wall 115s） |
| 证据目录 | `test_reports/f34_product_wiring/runs/smoke_20261202_213035/` |

证据文件：`preflight.json / cmd.json / resources.json / phases.jsonl / approve_deny.json / result.json / time_wall.json / orphans.json / kill_method.json / grants/time_wall_grants.json{,l}`。

## 4. 阻塞项（如实）

1. **无隔离栈运行**：offset 300 尚无一整套 full 实例；未在叶子内起 Electron 栈（资源/时间/G2 未就绪）。
2. **provider 未在隔离实例绑定**：P0 `provider_model=false`（seed/config 未找到 eureka agent model）；正式执行前 G6 需先 `--ensure-binding`。
3. **G2 `ensure_hang_guard` 未就绪**：P0 `guard_health=false`（guard_absent）；guard kill→watch 臂因此未执行。
4. 命令进程树 `kill_method` 需 bash part typed error 佐证；无则 `unknown`，`process_tree_cleared` 不成立（防 D-U3 假闭合）。

## 5. W2 / W3 交接

- W2：无 recipe/manifest 结构修正（结构闸门仍 `ok=true`）。若 A/B/C/D 接口冻结后变化，由 G5 追加新版本。
- W3（G6）正式执行步骤：
  1. 起 offset 300 full 实例（`EUREKA_ISOLATION=full`，串行，avail≥6144）。
  2. `--ensure-binding --offset 300` 确认 deepseek-flash。
  3. 确认 f34_e guard 由 `ensure_hang_guard` 拉起（`--watch`），`--status --json` fresh。
  4. 经适配器跑 `--mdlt-gate hard --recipe f34_hang_guard_live`，证据 run-scoped 唯一。
  5. 默认 15min 窗口复跑须单独人类授权（单案>120s/整轮>300s）。

## 6. 快照

- 改前快照：`test_reports/f34_product_wiring/snapshots/20261202_212736/`（probe/manifest/recipes.yaml + SHA256SUMS）。
