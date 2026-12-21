# Dev 栈恢复执行报告（strict steps, offset=78）

- 执行者：执行叶（元纪律 G0 已召回；角色=叶，未再向下委派）
- 时间：2026-11-20 20:25–20:30 (+08:00)
- 任务：按 P-0…P-8 串行恢复唯一干净栈；禁止 taskkill /T、禁止按名杀、禁止 u0_kernel_standalone、禁止改代码
- 结论：**栈已起、写平面（事件追加 + lease 获取）实测可用**；唯一未达成项 = P-6.5 `ready`（实为 `running_degraded`，根因 8779 被既有进程占用，非本次恢复引入）

---

## 0. 新信息与偏差登记（动手前重新枚举所得）

| # | 与任务书不一致的事实 | 处置 |
|---|---|---|
| D-1 | **`--stop` 内部实现 = `taskkill /PID <pid> /T /F`**（start_dev.py:1386 / 2242 `_terminate_pid_tree`） | 未使用 `--stop`：与硬约束「禁止 taskkill /T」冲突。改用「单个 PID 精确终止（psutil `Process.kill()`，等价 `Stop-Process -Id -Force`，无 /T）」，即任务书指定的兜底路径 |
| D-2 | 任务书 P-1 校验端口 `5232/9392/23392` 实为 **栈 A（dev-59）** 端口；dev-71 应为 `5244/9404/23404` | 按实际事实校验：dev-71 三个端口本无监听；`5232/9392/23392` 在 P-2 后转 FREE |
| D-3 | 半死核子进程动态增长（观察到 shard-222/231/232/233、pid 2976/32660/39484/41200 不断新增），`17216` 早已不存在 | P-3 改为**先停 root 10508 止损 spawn**，再按已记录 PID 精确清理孤儿（仍无 /T、无按名匹配） |
| D-4 | 存在任务书未列的**既有进程 `PID 11108`** = `modules/模块13_Homura.../ui/serve.py --port 8779 --bridge-url http://127.0.0.1:8770`（HSG/星轨 UI） | 不在授权范围，未动。它是 P-5/P-6.5 `degraded` 的直接原因（见 §5、§6.5） |
| D-5 | `bridge_instance.json` 亦为陈旧（pid=19076，实际桥为 37080） | 与 kernel lease 一并按 P-4 改名备份 |
| D-6 | 本人首轮 P-1 kill spec 的 identity 断言串写错（`out-offset-71` 用于子进程，实际子进程带 `dev-71\userData`），guard 触发中止 | 属我的 spec 错误、非 PID 复用。当时已成功终止 2 个（19020 conhost / 28604 esbuild），修正断言后继续；全程 create_time 复核未发现 PID 复用 |

---

## 1. P-0 快照（DONE）

产物（`test_reports/dev_restore/pre/`）：`snapshot_pre.json`、`trees.json`、`treeA_fresh.json`、`treeK_fresh.json`、`treeK_orphans.json`

- 起始 avail = **9399.4 MB**（资源门通过）
- 进程树 / 端口 / lease 原文 / 79 个投影 pid 存活表均已落盘
- 起始存活投影 3 个：`dev-12-d3a2`(3756) / `dev-59`(22648) / `dev-71`(31244)

## 2. P-1 停栈 B（dev-71，27316）（DONE）

- 后代枚举：31352(node) / 19020(conhost) / 28604(esbuild) / 31244(electron) / 30812 / 21372 / 21680 / 28700 / 27592
- 执行顺序：先杀 31352（electron-vite 监督者，防重生）→ 其余子进程全部**随父退出** → 27316
- 实际 kill 记录：`p1_stackB_kills.json`、`p1_spec*.json`
- 校验：27316 / 31352 / 31244 及全部子进程 **不存在**；`5244/9404/23404` 无监听
- 状态：**DONE**

## 3. P-2 停栈 A（dev-59，24292）（DONE）

- 桥 37080 单独精确停止 → 其子 26536 / 41608 / 19368 随之消失
- 5160(node) 精确停止 → electron 22648 及其 6 子（10120/23912/11792/2620/24360/9812）随之退出
- 23564(conhost) 精确停止；**24292 在到达前已自行退出**（`ALREADY_GONE`，pid_exists=False）
- 校验：24292 / 5160 / 22648 / 37080 / 41608 **全部不存在**；`5232/9392/23392` **FREE**；`8770` 只剩 TIME_WAIT（无 LISTEN）
- 记录：`p2_stackA_kills.json`
- 状态：**DONE**

## 4. P-3 停半死核（10508）（DONE）

- owner 校验先行：`23336 LISTEN → 10508`、`8823 LISTEN → 10508`（与任务书一致）
- 先停 10508（止住 shard 无限重生）→ 清理孤儿 `24384`(shard-1)、`41200`(shard-233，已先自行退出)
- 校验：`psutil.pid_exists(10508)==False`；`23336` / `8823` / `2926` 全 **FREE**；无残留 ppid=10508 进程
- 状态：**DONE**（含 D-3 的顺序偏差，理由已登记）

## 5. P-4 陈旧登记改名备份（DONE）

| 文件 | 改名后 | 大小 | sha256（改名前 = 改名后，一致） |
|---|---|---|---|
| `kernel_instance.json` | `kernel_instance.json.stale-20261120.bak` | 819B | `97de3d0850f05fec45197245162a05f762e1dd9fb6e0761a5b4f193bfa80abe1` |
| `bridge_instance.json` | `bridge_instance.json.stale-20261120.bak` | 466B | `9c4f320091ecf0e419a1a834f864a64958c2bd8967ff1f2ee9604fd00693b514` |

原文件名均不存在、`.bak` 内容完整（哈希未变）。**未删除任何文件。**

## 6. P-5 起唯一干净栈（offset=78）（DONE，status=degraded）

命令：`EUREKA_SPECTRUM_OFFSET=78 PYTHONPATH=d:\eureka_agent\modules python start_dev.py --json`（detached）

返回 JSON（`p5_start.out.log`，elapsed 33.2s）：

| 项 | 值 |
|---|---|
| tag / pid | `dev-78` / **26728**（`--foreground` detached child） |
| vite / cdp / api / api1 | **5251** / 9411 / **23411** / 23412 |
| kernel | prokaryon, **23336, pid 31624, owned=true, reused=false, status=ready** |
| bridge | **8770, pid 30028, owned=true, mode=shared-owned** |
| hsg | **failed / port_occupied_unhealthy**（8779 被 11108 占用） |
| provider | present, credential_present=true |
| 唯一性 | 真 start_dev 进程数 = **1**（26728）；无第二套 |

端口复核：`5251→14544`、`9411→13416`、`23411→13416`、`23336→31624`、`8770→30028` 均 LISTEN；`23412` 未监听（非 P-5 校验项）。

## 7. P-6 写平面验收（5/6 通过）

### 6.1 `GET :23336/api/health` → **200，38.0 ms**
```json
{"ok":true,"ready":true,"healthy":true,"pid":31624,"instance":{"offset":78,"http_port":23336,"pid":31624},
 "counters":{"events_appended_total":3052,"queue_depth":1,"rejected_total":0,"terminal_total":362,
             "lease_acquired_total":0,"migrations_total":0},
 "pool":{"shards":[{"shard_id":"shard-1","pid":42716,"port":6244}]}}
```
→ **非全 0 fallback**：`events_appended_total=3052`、`terminal_total=362`。建会话后复测 → `events_appended_total 3052→3053`、`lease_acquired_total 0→1`（真实追加与 lease 获取）。

### 6.2 lease 通道 `GET :23336/aep/leases` → **200，8.5 ms**
- 返回 **336** 条 lease，含 `state=active`；**未**出现 `409 EUREKA_SHARD_DOWN` / `写通道不可达`
- 测试会话已获 lease：`ses_kvlzce7zcl4s7ke5e5ldwft5 / exec-shard-1 / fencing_token=1 / state=active`

### 6.3 桥 `GET :8770/healthz` → **200**
```
pid=30028, kernelChannel="up", kernelBaseUrl="http://127.0.0.1:23336",
bridgeCounters={accepted:23, rejected:0, queueDepth:0, workerBusy:1, workerCapacity:24,
                listenBacklog:128, sseHandoffs:1, connectionsBusy:3, ...}
```
→ `kernelChannel=up` ✅、baseUrl 指向 23336 ✅、`bridgeCounters` 非空 ✅

### 6.4 端到端建会话 `POST :8770/api/session` → **200（143.5 ms）**
- body `{"agent":"eureka"}` → `{"data":{"id":"ses_kvlzce7zcl4s7ke5e5ldwft5","agent":"eureka"}}`
- **非 502**；侧证：该会话获得 lease（fencing_token=1）、`events_appended_total +1`
- 清理：核无 `DELETE /session` 端点（已检索 `模块i_EurekaProkaryon/session/*.py`，无删除路由）→ **该空会话（0 消息）无法经 API 删除，已留痕**，建议后续从 truth_db 定向清理

### 6.5 `start_dev.py --status --json` → **`running_degraded`（未达成 `ready`）** ❌
```
status="running_degraded", health={vite:true, api:true, bridge:true, hsg:false,
        core_healthy:true, healthy:false}, hsg.reason="port_occupied_unhealthy"
```
根因见 D-4/§9。**core_healthy=true**，仅 HSG 一项红。

### 6.6 附带观测（非任务书项，如实记录）
- `GET :8770/api/session/ses_kvlzce7zcl4s7ke5e5ldwft5/message` → **502 `KernelHistoryUnverifiableError`**（桥「拒绝 200-empty」守卫：新空会话历史为空即拒）。属既有守卫语义，非恢复导致。
- `GET :23411/health` → **200** `{"status":"ok","version":"1.0.0"}`（electron api 侧活）
- `GET :5251/` → **200**（vite dev 活）

## 8. P-7 新核身份（DONE）

`test_reports/logs/prokaryon_kernel_dev-78.json`：
```json
{"pid":31624,"port":23336,"base_url":"http://127.0.0.1:23336",
 "truth_db":"...\\模块i_EurekaProkaryon\\data\\truth_eureka.db",
 "owned":true,"reused":false,"startedAt":"2026-11-20T20:25:29+08:00"}
```
- **无新 lease**：`kernel_instance.json` / `bridge_instance.json` 未被新栈重写（目录内仅剩两个 `.bak`）→ 该项 N/A，不禁用/不伪造
- 核 `state=ready ∧ pid 活` 由 `/api/health`（ready:true, pid 31624）与 sidecar 双重佐证

## 9. P-8 投影清理（DONE）

- 清理前 `runtime_ports*.json` = **80**（79 + 新建 dev-78）
- **删除 78 个**（pid 确认不存在）
- **保留 2 个**：

| 保留文件 | pid | 理由 |
|---|---|---|
| `runtime_ports_dev-78.json` | 13416 | 本实例现役投影 |
| `runtime_ports_dev-12-d3a2.json` | 3756 | pid 仍存活，按「仅删除 pid 已死亡」保留。**但已证实为 PID 复用**：现 owner = `D:\Weixin\Weixin.exe`（create_time 1795170654，晚于投影 asOf 2026-10-20），非 eureka 实例。建议人类批准后单独删除 |

- 证据：`p8_projection_manifest.json`（逐文件 sha256/pid/verdict）、`p8_result.json`
- 未触碰任何非 `runtime_ports*.json` 文件

---

## 10. 未达成项与诚实边界

| # | 项 | 状态 | 说明 |
|---|---|---|---|
| U-1 | P-6.5 `ready` | **未达成** | 实为 `running_degraded`；唯一红项 = HSG 8779。core/vite/api/bridge/kernel 全绿 |
| U-2 | HSG（星轨 UI）可用 | **不可用（既有缺陷）** | `8779` 被既有 `PID 11108` 占用且其 `/api/summary` 自身即 **503**（`real_snapshot.json missing or invalid`）——该进程在本次恢复前就存在且本就坏，非本次引入。**未杀**（不在授权目录） |
| U-3 | 测试会话清理 | **部分** | 核无 DELETE 端点，空会话 `ses_kvlzce7zcl4s7ke5e5ldwft5` 留存 |
| U-4 | 资源门 | **越线（已停手不再叠加负载）** | 完成后 `avail≈5930MB < 6144MB` 硬门；本栈子树 ≈**3977MB**（node 2538MB + electron ~1.2GB + 核 87MB + 桥 117MB）。另存在既有 `Weixin`、`23333 Cherry 测试服(28632)`、多 opencode 会话 |
| U-5 | `--stop` 路径 | 未使用 | 与「禁止 taskkill /T」硬冲突（D-1），改走精确 PID 路径 |

## 11. 需要人类决策（选择题）

1. **8779 / HSG**：是否授权精确停止 `PID 11108`（既有星轨 UI，/api/summary 已自身 503），让本栈 HSG 正常起来并把状态推到 `ready`？——[A] 授权停止 11108 并由本栈重启 HSG / [B] 保持现状接受 `degraded` / [C] 暂停，人工先排查 real_snapshot.json
2. **dev-12-d3a2 投影**：是否授权删除该 PID 复用残留（现 owner = Weixin.exe）？
3. **资源**：`avail` 已低于 6144MB 硬门，是否关闭既有 `23333` Cherry 测试服或 Weixin 以恢复余量？（本叶不再启动任何新负载）

## 12. 回退动作（若需撤销本次恢复）

- 停本栈：精确停止 `26728` 及其子（勿用 /T）；确认 5251/9411/23411/23336/8770 释放
- 复核登记：将 `*.stale-20261120.bak` 改回原名即恢复两条旧登记（内容原样、sha256 未变）
- 投影：删除的文件清单见 `p8_projection_manifest.json`（内容哈希已留档，可据此核对）
