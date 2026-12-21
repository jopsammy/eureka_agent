# dev-30 API 端口根因（只读分析）

> 结论一句话：`start_dev` 期望 `23363`（23333 + offset 30）且已注入，但 API Server 在启动时用了**陈旧 disk-cache 的 23333**，因 23333 被正式版 Cherry Studio 占用而顺延到 `23334`；随后 Redux 就绪触发的 K5 播种把配置改成 `23363`，却**没有重启监听**，于是「实际监听 23334 / 配置与渲染层 23363」永久分叉。

- 实例：`dev-30`
- 取证时刻：2026-11-04 07:35 (+08:00)
- 实例状态：**已停止**（`dev30_cleanup.json` Phase A，05:40 精确 PID 清理）；本文全部基于持久化证据与启动日志，未重启任何进程。
- 脱敏：`api-server-config-cache.json` 中的 `apiKey` 未记录。

## 一、直接答案（对应六问）

| # | 问题 | 答案 |
|---|---|---|
| 1 | `start_dev` 期望 api 口？是否注入？ | `23363`（`23333 + 30`）。**已注入**：`start_dev.py:602` 设 `env['EUREKA_API_PORT']='23363'`；日志 `03:50:30 端口谱：... api=23363`；主进程后续播种也取到 23363，反证 env 在场。 |
| 2 | 端口选择优先级？23363 为何没被 bind？ | 优先级：**persisted store / disk-cache > env 派生的 DEFAULT_API_PORT > base**；`EUREKA_API_PORT` 只参与「没有持久值时的默认值」，不是直接 bind 覆盖。`23363` 没被 bind 是因为 store 未就绪时读到**陈旧 disk-cache 的 `23333`**，env 默认值被跳过。 |
| 3 | 23334 是顺延还是持久化？owner？ | **base+1 顺延**：configuredPort=`23333`（陈旧 disk-cache），23333 被占 → `23333+1=23334`。不是 offset（offset 值应为 23363），也不是持久化值。owner = PID `10480`（electron `out-offset-30/main/index.js`）= **dev-30 自己**。 |
| 4 | 渲染层 `apiServerActualPort` / `getStatus.config_port` 从哪来？为何 23363？ | 渲染层取 `ApiServer_GetStatus.config.port`（`useApiServer.ts:84-89`），主进程取 `ConfigManager._config.port`。75s 时 K5 播种把 `_config.port` 置为 `DEFAULT_API_PORT=resolvePort('api')=23363`，**覆盖**了先前的 `syncRuntimePort(23334)`，所以 GetStatus 返回 23363。 |
| 5 | 性质判定 | **代码缺陷为主**：`ConfigManager` 播种路径与 `reevaluateStartupIfFallback` 的漂移判定顺序竞态（播种覆盖 `_configuredPort` → 漂移比较 23363==23363 → 不重启）。**触发因素**：陈旧 disk-cache（23333）+ 外部端口冲突（正式版 Cherry 占 23333）。不是单纯「端口漂移」——分叉是症状。 |
| 6 | MDLT 前置门 | 见 §五：三源对账（expected / actual / renderer）+ owner 校验，任一不等 → `BLOCKED(port_mismatch)`。 |

## 二、时间线（证据链）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 03:50:30 | 端口谱计算 `api=23363`，注入 `EUREKA_API_PORT` | `test_reports/start_dev_dev-30.log` |
| 03:50:44.759 | Redux store 未就绪 → 用 **disk-cache `port=23333`** | 同上 |
| 03:50:44.797 | 23333 被占（正式版 Cherry PID 26436）→ 尝试 23334 | 同上 |
| 03:50:44.799 | `API server started port 23334` | 同上 |
| 03:50:44.801 | fallback 记录 `configuredPort:23333, actualPort:23334`；`syncRuntimePort(23334)`（仅内存） | `server.ts:53-59` |
| 03:50:44.960 | `runtime_ports_dev-30.json` 写入 `api=23334`, pid=10480 | `runtime_ports_dev-30.json` |
| 03:51:45.836 | store 就绪 → K5 播种 `port=23363`，覆盖 `_config` / `_configuredPort` / disk-cache；**无** restart 行 | `start_dev_dev-30.log`；cache mtime 03:51:45 |
| 之后 | GetStatus 返回 23363 → 渲染层 `apiServerActualPort=23363` → AgentApiClient 连 23363 被拒（Network Error） | `recon.json` `config/port_diagnosis` |

对照：上一轮 `01:47:56 → 01:48:09-11` 曾正确 `restarting with healed config`（期望 23363 → 23333），说明漂移重启逻辑本身存在，只是本轮被播种竞态绕过了。

## 三、为什么是「代码缺陷」

`ApiServerService.reevaluateStartupIfFallback()`（`ApiServerService.ts:74-106`）：

1. `wasLoadedFromFallback()` 为 true（走了 disk-cache）；
2. `startedConfig = config.peek()`（此时实际口已被同步为 23334）；
3. `fresh = await config.get()` —— 这一步内部执行 K5 播种，把 `_configuredPort` **改写为 23363**；
4. `configuredPort = config.getConfiguredPort()` 取到 **23363**（已被改写）；
5. 比较 `configuredPort(23363) !== fresh.port(23363)` → false → **不重启**。

因此监听 socket 仍是 23334，而配置/GetStatus 已是 23363。根修方向：漂移判定用**真实绑定口**（`apiServer.getActualPort()`）或**在 reload 前快照期望口**，并禁止播种覆盖运行中实例的期望口。

最小修复（**未执行**）：
- 代码：`reevaluateStartupIfFallback` 以 `apiServer.getActualPort()` 与实际期望口比较，不等即 `restart()`；或 `syncRuntimePort` 后 GetStatus 运行态直接返回 `getActualPort()`。
- 规避（未执行）：让首次配置源等于谱口（清/对齐 stale `api-server-config-cache.json`，当前已被写成 23363，下次干净启动可 bind 23363）；或释放 23333 冲突（关闭/迁移正式版 Cherry）；或换一个 api 口空闲的 offset。

## 四、复算命令（只读）

```powershell
# 1) 期望口：从启动日志取端口谱行
Select-String -Path "D:\eureka_agent\test_reports\start_dev_dev-30.log" -Pattern "端口谱" | Select-Object -Last 3

# 2) 实际口 + 实例身份（server.ts 绑定时落盘）
Get-Content "D:\eureka_agent\test_reports\runtime_ports_dev-30.json" -Raw

# 3) 监听 owner 对账（23333 冲突 / 23334 归属 / 23363 是否有人听）
Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
  Where-Object { $_.LocalPort -in 23333,23334,23363 } |
  Select-Object LocalPort,OwningProcess

# 4) 进程身份（确认 23334 owner 是 dev-30，23333 owner 不是）
Get-WmiObject Win32_Process -Filter "ProcessId=10480" | Select-Object ProcessId,CommandLine
Get-WmiObject Win32_Process -Filter "ProcessId=26436" | Select-Object ProcessId,CommandLine

# 5) 启动期裁决证据（fallback / 播种 / 是否重启）
Select-String -Path "D:\eureka_agent\test_reports\start_dev_dev-30.log" -Pattern "fallback port|seeded apiServer|restarting with healed|API server started" |
  Select-Object -Last 20

# 6) 持久化缓存（apiKey 已脱敏，不打印其值）
$c = Get-Content "D:\eureka_agent\test_reports\instances\dev-30\userData\api-server-config-cache.json" -Raw | ConvertFrom-Json
$c | Select-Object enabled,port,host   # 不输出 apiKey

# 7) 渲染层/getStatus 真相（来自已有 recon）
python -c "import json;o=json.load(open(r'D:\eureka_agent\modules\模块14_崔判官系统\evidence\cui\live\recon.json',encoding='utf-8'));print(json.dumps(o['config']['port_diagnosis'],ensure_ascii=False,indent=1))"
```

## 五、MDLT 前置门判据（`BLOCKED(port_mismatch)`）

**三源定义（只读）**：
- **T1 expected** = 启动日志 `端口谱 ... api=<N>`（或 `23333 + runtime_ports.spectrumOffset`；若显式设了 `EUREKA_API_PORT` 则以它为准）
- **T2 actual** = `runtime_ports_<tag>.json.ports.api` + OS 监听表
- **T3 renderer** = `ApiServer_GetStatus.config.port`（= 渲染层 `runtime.apiServerActualPort`；可用 recon/IPC）

**放行条件（全部满足）**：
1. `T1 == T2 == T3`；
2. T2 口有 `LISTENING` socket，且 owner PID `== runtime_ports.pid`，且该进程是 `dev-<offset>`（cmdline 含 `out-offset-<N>`）；
3. 启动日志**无** `API server started on fallback port (configured port in use)`；若有且 `configuredPort != T1` 直接阻断。

**阻断条件（任一命中即 `BLOCKED(port_mismatch)`）**：
- `T1 != T2`（期望口未绑定/被顺延）；
- `T2 != T3`（渲染层会打错口，典型即本轮 23334 vs 23363）；
- owner 不是本实例 pid（他实例/他产品占用）；
- `runtime_ports.ports.api` 为 null 或无监听（actual 不可判定，不得用持久化期望口冒充）；
- 期望口无监听而实际口是 `base+1`（顺延态）。

> 纪律：只读真相源，不修改配置、不重启实例；三源不能全等时一律判 `BLOCKED(port_mismatch)`，不得以「UI 能点」代替端口对账。
