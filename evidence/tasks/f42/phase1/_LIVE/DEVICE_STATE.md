# f42 Phase1 通道 B 装置状态（_LIVE）

> 角色：f42 通道 B 与装置 组级 lead。更新时间：2026-11-26（R1b 仅重启 dev 后）。
> 纪律：不写产品代码、不打印/落盘密钥、不按进程名清场、只读共享核/桥。

## 一、实例身份

> 2026-11-26 第四断面：**只重启 dev**（按 5184 owner 的树终止 vite/electron，再 kill start_dev child 不带 /T），桥/核保留。pid 会漂移，**端口 owner 为准**；详见 §八。

| 项 | 值 |
|---|---|
| tag | `dev-11` |
| spectrum offset | `11` |
| 端口 | vite `5184`(pid 26584) / cdp `9344`(pid 8784) / api `23344`(+1 `23345`, pid 8784) |
| 共享桥 | `8770`（standalone-attach；bridge pid `22052`，本实例 guard pid `2444`）——本轮**未重启**（attach 复用） |
| 共享核 | prokaryon `23336`（live owner `25976`；ready；reused=true）——本轮**未重启** |
| HSG | `8779`（owned，pid `27472`，ready；旧 HSG 随 dev 树退出后新起） |
| start_dev child | pid `15876`（detached） |
| provider | `present`（key 只读注入，未打印未落盘） |
| health（三源） | `status=ready` + bridge 200 + kernel 200 + cdp 200 + 5184 200 |

## 二、关键侧车 / 日志路径

| 物 | 路径 |
|---|---|
| state | `test_reports/instances/dev-11/start_dev_state.json` |
| runtime_ports | `test_reports/runtime_ports_dev-11.json` |
| start_dev 日志 | `test_reports/start_dev_dev-11.log` |
| dev child out | `test_reports/instances/dev-11/detached_child.out.log` |
| kernel 日志 | `test_reports/logs/prokaryon_kernel_dev-11.log` |
| kernel 侧车 | `test_reports/logs/prokaryon_kernel_dev-11.json` |
| 桥 guard（本实例） | `test_reports/instances/dev-11/bridge_standalone_guard.json` |
| 桥 sidecar | `test_reports/instances/dev-11/logs/bridge_instance.json` |
| HSG 日志 | `test_reports/instances/dev-11/hsg_8779.log` |

## 三、本实例启动的关键前提（本轮实测坑，务必复算）

**默认 `start_dev.py` 的 standalone 桥守护使用全局 guard 侧车 `test_reports/bridge_standalone_guard.json`。**
本轮该全局文件残留了 **dev-64 / 端口 8772 的外部 guard（pid 13052，他路）**，导致：
`already_running` 被误判为本实例桥已起，随后在 `8770` 上 `bridge_healthz_timeout`（见 `evidence/01_start_dev_stdout.txt` + `detached_child.out.log`）。
**解法（本轮采用）**：启动前设置 `EUREKA_BRIDGE_STANDALONE_GUARD_PATH` 到**本实例独立路径**：

```powershell
$env:EUREKA_SPECTRUM_OFFSET='11'
$env:EUREKA_INSTANCE_TAG='dev-11'
$env:EUREKA_BRIDGE_STANDALONE_GUARD_PATH='D:\eureka_agent\test_reports\instances\dev-11\bridge_standalone_guard.json'
python d:\eureka_agent\start_dev.py --json
```

> 该缺陷归属 **start_dev / 桥守护**（非模块16）。RED 证据与最小复现见 `RESULTS.md §缺陷`。

## 四、精确停止命令（按 offset / 本实例 guard，不按进程名）

```powershell
# 1) 停本实例 dev + 自有 HSG（shared 隔离：不杀共享核/桥）
$env:EUREKA_SPECTRUM_OFFSET='11'
$env:EUREKA_INSTANCE_TAG='dev-11'
$env:EUREKA_BRIDGE_STANDALONE_GUARD_PATH='D:\eureka_agent\test_reports\instances\dev-11\bridge_standalone_guard.json'
python d:\eureka_agent\start_dev.py --stop --json

# 2) 停本实例独立桥守护（standalone-attach，不随 shared stop 停止）
python -m 模块0_核适配层.u0_bridge_standalone --stop --guard-path D:\eureka_agent\test_reports\instances\dev-11\bridge_standalone_guard.json
#   （PYTHONPATH=d:\eureka_agent\modules，cwd=d:\eureka_agent）

# 3) 共享核 23336（当前 owner 以 runtime_ports/live owner 为准；本轮实测 pid 38764）
#    为 shared 复用态，start_dev 不杀；本支线首个失败尝试实际自起过它。
#    若要精确退休（不影响他路前需确认无消费者）：
#    taskkill /PID <23336 live owner> /T /F
#    taskkill /PID 21348 /T /F      # 本轮 kernel_guardian（父=首尝试 child 9136）
```

**禁止**：按进程名（`python` / `start_dev`）全局杀；触碰外部 `8772`（pid 6184 / guard 13052）、人类 Cherry `23333`（pid 10524）。

## 五、未触碰的外部资源（复核基线）

- Cherry 人类实例 `23333`（pid 10524）——未触碰。
- 外部桥 `8772`（pid 6184；guard 13052）——他路 dev-64 残差，未触碰。
- 默认全局 guard 文件 `test_reports/bridge_standalone_guard.json`——未改写（只读诊断）。

## 六、本轮保留策略

按指令**保留栈运行**（后续波次还要用）；若判定无价值或异常再精确停并写原因。当前栈健康，保留。

## 七、R2 重启事件说明（2026-11-26，诚实记录）

- **目标**：仅重启 dev-11 的 vite/electron/API 树，保住 8770 桥与 23336 核。
- **实际**：`start_dev.py --stop --json`（shared）杀掉 `start_dev child 21476 / dev 41360 / hsg 37500`；但 **standalone 桥 guard（42932）与桥（37804）随 child 树被 `/T` 连带终止**（`killed` 未逐项列出），8770 变为 FREE。核 23336（34040）**未受影响**。
- **恢复**：以同口径 `start_dev.py --json`（offset 11 + `EUREKA_BRIDGE_STANDALONE_GUARD_PATH` 本实例）重新拉起桥 + dev，`status=ready`、三源 200；核复用未重启。
- **归类**：`start_dev` shared 停止路径的实际行为与"shared 永不杀共享桥"声明不符（guard 是 dev child 树内子进程，树杀连带）。RED 证据：`evidence/R2_stop.json`（health_after.bridge=false）+ 重启后 `R2_start.json`。如后续再停，需改用**端口 owner 精确处理**或把 guard 移出 dev 树。

## 八、只重启 dev（不杀桥/核）方法（2026-11-26 R1b 实操）

1. 记录：5184 owner(vite)、9344/23344 owner(electron main)、8770 owner(桥)、23336 owner(核)。
2. `taskkill /PID <electron main> /T /F`（杀 electron 树；其父 vite 在树杀后自然退出）。
3. `taskkill /PID <start_dev child> /F`（**不带 /T** → 不连带 bridge guard/HSG/kernel）。
4. 校验：8770/23336 仍 LISTEN；5184/9344/23344 FREE。
5. 同口径 `start_dev.py --json`（offset 11 + `EUREKA_BRIDGE_STANDALONE_GUARD_PATH` 本实例）→ attach 桥、reuse 核、重建 dev/HSG。
6. 复验三源 + `electron main 计数=1`。
- 证据：`evidence/R1b_start.json`。

## 九、第六轮（P1.8 e2e）装置状态

- **本轮未重启**装置；pids 沿用 §一（dev 15876 / vite 26584 / cdp+api 8784 / 桥 22052 / 核 25976 / HSG 27472）。
- 复验：8770/23336/5184/9344 全 200；`electron main=1`；无 stray（cmd-eurekaagent=0 / eureka-tui=0 / rundll32=0）。
- **保留运行**。停止命令见 §四；单停 dev 方法见 §八；影响面：停 dev 只影响本实例 GUI/HSG，桥/核不动，其他支线不受影响。

## 十、第七轮（V1–V3）装置状态

- 未重启；pids 沿用 §一。V1/V2/V3 各起短时 ConPTY TUI 并在用例内 Ctrl-C 退出，无残留 eureka-tui。
- 复验：8770/23336/5184/9344 全 200；`electron main=1`；无 stray。**保留运行**。
