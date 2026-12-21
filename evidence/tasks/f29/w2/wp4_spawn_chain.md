# f29 WP4 · spawn 链复核（启动侧 B 方案前置）

> 日期：2026-11-03 · 执行者：f29 WP4（GL-S5-W1-PLAN 委派）
> 设备：offset 21（vite 5194 / cdp 9354 / api 23354）；共享核 4096（owner 34132）+ 共享桥 8770（owner 39560）**不重启**；人类 Cherry 23333 不碰。
> 性质：只读复核（不改 `start_dev.py` / cherry / `opencode/**`）。

## 一、结论（先给）

1. **普通核（shared 4096 段）唯一 spawn 路径 = guardian `KernelGuardian._spawn_and_bind`**（经 `u0_kernel_standalone` launcher 拉起 guardian，`apply_decision(action=spawn/respawn)` 是唯一入口）。
2. **dev 不绕过**：`start_dev.py` 只探测/attach（guard pidfile + lease + `/api/health`），全文无 `opencode.exe` spawn。
3. **SI 路径不归 guardian**：cherry `OpenCodeKernelManager.spawnKernel` 仅 SI（`isSelfIteration()`）可达；非 SI 一律 attach-only，口被占即 fail-loud。本轮不改 SI。
4. **env 生效需下一次核 spawn**：当前 4096 由 guardian 于 2026-11-01 spawn（`startedAt=2026-11-01T20:00:55+08:00`，`guardPid=8348`，`kernelPid=34132`），本轮不重启 → 新增 mask env 只能在下一次 spawn（guard 重启/核回收重建）生效。

## 二、证据

### 2.1 当前 lease（唯一权威）

`modules/模块0_核适配层/data/logs/kernel_instance.json`：

| 字段 | 值 |
|---|---|
| `kind` | `kernel_lease` |
| `state` | `ready` |
| `guardPid` | `8348` |
| `pid` / `kernelPid` | `34132` / `34132` |
| `actualPort` / `canonicalPort` | `4096` / `4096` |
| `startedAt` | `2026-11-01T20:00:55.043907+08:00` |
| `fallback.used` | `false` |

出生证 `test_reports/kernel_birth/34132.json` 存在，`exePath` = `D:\eureka_agent\opencode\packages\opencode\dist\opencode-windows-x64\bin\opencode.exe`，`leaseId` 同 lease。

`python -m 模块0_核适配层.u0_kernel_standalone --status`（本轮实跑）：
`guardPresent=true` / `guard.pid=8348` / `guard.state=ready` / `freshness=fresh` / `lease.pid=34132` / `actualPort=4096` / `kernelHealthy=true`。

### 2.2 dev offset 21/22 attach 共享核 4096

| 证据文件 | `ports.kernel` | `source` | `instanceTag` | `asOf` |
|---|---|---|---|---|
| `test_reports/runtime_ports_dev-21.json` | 4096 | `lease` | dev-21 | 2026-11-02T14:55:30Z |
| `test_reports/runtime_ports_dev-22.json` | 4096 | `lease` | dev-22 | 2026-11-03T00:40:18Z |

两者 `source=lease`，即经 lease 解析（不是自行 spawn）。本轮实跑前 5194/9354/23354 均 closed；4096 owner = 34132；8770 owner = 39560；人类 Cherry 23333 owner = 38440（未触碰）。

### 2.3 `start_dev.py` 只探测/attach、不 spawn 核（D11=A）

| 位置 | 证据 |
|---|---|
| `start_dev.py:16-17` | 本脚本**永不清场核口（4096）**——核由独立 kernel guardian 托管 |
| `start_dev.py:21-23` | f36 W3（D11=A）：本脚本**不托管、不探测后兜底拉起核**；只探测 guard pidfile / lease / 健康 |
| `start_dev.py:384-414` | `probe_kernel_guard()`：「只读探测独立 kernel guard（不启动/不停止/不触发 respawn）」 |
| `start_dev.py:417-456` | `evaluate_kernel_startup()`：「启动期核可用性判定（不拉起核）」 |
| `start_dev.py:459-497` | `resolve_live_shared_kernel_port()`：lease 唯一权威 + canonical 4096 单次探测；「禁止扫描区间、禁止读 runtime_ports 旧值兜底」 |
| `start_dev.py` 全文 grep `opencode.exe / serve / Popen` | 无 `opencode.exe` spawn；`Popen` 仅用于本脚本子链（tee 等）；`taskkill` 仅 `--scope=all` 清场且显式排除 `opencode.exe`（L126-131） |

### 2.4 guardian 唯一 spawn 入口

`modules/模块0_核适配层/kernel_guardian.py`：

| 位置 | 证据 |
|---|---|
| `kernel_guardian.py:1316-1339` | `apply_decision()`：`action == "spawn"` → `_spawn_and_bind(int(decision["port"]), ...)` |
| `kernel_guardian.py:1445-1541` | `_spawn_and_bind()`：资源门 → `sanitize_kernel_env` → `self.spawn_fn(port, env)` → health → lease |
| `kernel_guardian.py:1678-1684` | `_respawn()` 复用同一 `_spawn_and_bind`（`event_ok="respawn_ok"`） |
| `kernel_guardian.py:1934-1959` | `_default_spawn_fn()` 是**唯一** `opencode.exe serve --port` 的 `subprocess.Popen` 点 |

### 2.5 cherry：普通模式 attach-only，spawn 仅 SI

`cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts`（只读）：

| 位置 | 证据 |
|---|---|
| `:54` | f36 W3（D4=A）：所有非 SI 实例（含 baseline offset=0）**attach-only** |
| `:57` | `spawnKernel` / `killExisting` 仅保留给 SI（D12=A） |
| `:569` | `ensureRunning()`：非 SI 实例一律 attach-only |
| `:576-579` / `:646-648` | `spawnKernel()` 只在 `isSelfIteration()` 分支调用 |
| `:631-632` | `isAttachOnlyInstance() { return !isSelfIteration() }` |
| `:742-746` | `spawnKernel()` 首行守卫：attach-only 且口被占 → **抛错拒绝起第二核（fail-loud）** |
| `:719-723` | `killExisting()`：attach-only 不杀共享核 |

`EurekaInstanceLauncher.ts:774` 的 `spawn(python, args, opts)` 是**实例 launcher**（SI/独立实例），不是普通共享核 spawn。

## 三、对 WP4 启动侧（B 方案）的边界含义

1. 改动落点只能是 `kernel_guardian.py::_spawn_and_bind`（普通核唯一 spawn 点）；改其它点无效果。
2. 本轮不得写 `start_dev.py` / cherry / `opencode/**`；发现新 spawn 路径才停手返回闸门包 —— 本次未发现。
3. 通道 B 的 env 生效判据 = **下一次核 spawn**；本轮共享核 4096 不重启 ⇒ env 真实生效判 `当前不可判定`（不得写成「核侧屏蔽已生效」）。

## 四、下一窗口验法（env 真实生效）

在获授权的核重启窗口（需跨支线协同通告，AGENTS §4.15）：

1. 工程根放 ``.eureka/config/settings.json``（mask 或 dual_projection，合法组合）；**本窗口不写**。
2. 停/重启共享核（guardian 下次 spawn 读 settings → 注入 `OPENCODE_DISABLE_PROJECT_CONFIG=1`）。
3. 核侧验证：`GET http://127.0.0.1:4096/config` 读 `instructions`（应只含显式 eureka 配置的 instructions，不含项目 `AGENTS.md` 派生项）；并查 `test_reports/kernel_stdout.log` 无项目配置加载痕迹。
4. 对照：切回 `compat` 再重启一次，`instructions` 恢复含项目配置 → 证明 env 是唯一变量。
