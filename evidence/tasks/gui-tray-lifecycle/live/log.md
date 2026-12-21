# f48 live smoke — 隔离实例 bring-up + 品牌托盘资产 + 彻底退出零残留

> **角色**：f48「验干净」live smoke 叶（末级执行节点，非 f48 闭合）。
> **权威锚点（只读）**：`.eureka/.anchors/specs/f48-gui-tray-lifecycle/`（FC8/FC13、`topology.md §六(d)`）。
> **日期**：2026-12-04（+08:00）。
> **结论口径**：只报实测；不做人类 GUI 点击；**不越级宣称 f48 闭合**。

## 一、工程过程（三段之(1)）

1. **预检**：`avail=16919MB ≥ 6144MB`；无任何 eureka 进程；共享端口 `23333/23336/8770/8779` 全 FREE；实例候选端口族 127.0.0.1 `BIND_OK`。读 f48 四锚（spec/topology/tasks/checklist/note）+ STARTUP.md + start_dev.py 端口/停止逻辑 + port_spectrum.json。
2. **领用**：`OFFSET_REGISTRY.md` 追加 offset=320 领用行（IN USE）。
3. **启动**：隔离实例（详见 §二「模式裁定」）。
4. **up 验证**：state/健康/托盘资产/CDP `window.eureka`（详见 §三）。
5. **彻底退出**：`start_dev.py --self-iteration --stop --json`。
6. **零残留验证**：实例端口/PID/orphans/共享端口前后快照（详见 §四）。

## 二、模式裁定（关键：为何加 `EUREKA_ISOLATION=full`）

任务给的最小 env = `EUREKA_SPECTRUM_OFFSET=<N>` + `--self-iteration`。实测代码路径（`test_reports/lib/runtime_ports.py::_offset` + `start_dev.py`）表明：

- `EUREKA_SPECTRUM_OFFSET` **优先于** SI 默认 20000；故显式 offset=320 生效。
- **`--self-iteration` 单独不够**：`isolation_mode()` 只看 `EUREKA_ISOLATION`（默认 `shared`）。仅 `--self-iteration` 时：
  - 桥 = base+offset = 9090（独占 ✓），但 **prokaryon 核口 = 默认共享 23336**、**HSG = 默认共享 8779**（✗ 触碰共享端口）。
  - `--stop` 时 `state.isolation=shared` → **不调用** `_full_isolation_guard_stops`（与任务预期的「隔离全杀」不符）。
- 因此为满足「独占 kernel/bridge/HSG + `_full_isolation_guard_stops` + 不触共享端口」，在任务 env 基础上**增补 `EUREKA_ISOLATION=full`**（此为本叶的显式裁定，已在此留痕）。
- 结果：`isolation=full` → `full_mode_ports(320)` 给 kernel=23336+320=**23656** / bridge=8770+320=**9090** / hsg=8779+320=**9099**；per-instance guard env 落 `test_reports/instances/dev-320/`；`--self-iteration` 使数据落 `.eureka-self-iteration/self-iteration-320/`。

**启动命令（实执行）**：
```
env: PYTHONPATH=D:\eureka_agent\modules
     EUREKA_PREBUILT_STALENESS=warn
     EUREKA_TEST_HOOKS=1
     EUREKA_SPECTRUM_OFFSET=320
     EUREKA_ISOLATION=full
cwd: D:\eureka_agent
python start_dev.py --self-iteration --allow-no-provider --json
```

## 三、up 验证（三段之(2) + 结果）

### 3.1 spawn（`spawn.json`）
- `status=ready`，`elapsedMs≈32694`（~33s，≤180s 达标）；`tag=dev-320`，`isolation=full`，`offset=320`。
- `ports`: vite 5493 / cdp 9653 / api 23653 (+1 23654) / **kernel 23656 / bridge 9090**；`hsg.port=9099`。
- 归属：kernel `owned=true, reused=false, pid=6536`；bridge `owned=true, pid=15132, mode=dedicated`；hsg `owned=true, pid=7984`；**均非共享面**。
- provider：`status=present`（宿主机存在 key；`--allow-no-provider` 未触发 absent_by_opt_in）。

### 3.2 健康（`up.json` + `health/health_matrix.json`）
| 后端 | URL | HTTP |
|---|---|---|
| kernel | http://127.0.0.1:23656/healthz | **200** |
| bridge | http://127.0.0.1:9090/healthz | **200**（`kernelChannel=up`, `kernelBaseUrl=http://127.0.0.1:23656`） |
| hsg | http://127.0.0.1:9099/api/summary | **200** |
| api | http://127.0.0.1:23653/health | **200** |

### 3.3 品牌托盘资产（`before.json`）
- 存在：`cherry-studio-v1.9/build/tray_icon_eureka_orange.png`（381B）与 `..._gray.png`（376B）。
- **SHA256 前缀对照 KNOWN 命中**：
  - orange `2998513D5612DCEF…` ≈ KNOWN `2998513d` ✓
  - gray `59212BF64453F21F…` ≈ KNOWN `59212bf6` ✓
- 形态：32×32，opaque 534px，distinct RGB 29（orange）/27（gray）→ **为图形 mark，非纯色占位** ✓
- （附：MD5 分别为 `EC348A0B…` / `452AB794…`；KNOWN 前缀是 SHA256 而非 MD5。）

### 3.4 CDP 读取 `window.eureka`（`cdp_windoweureka.json` / `cdp_describe.json`）
- renderer target：`Eureka Agent` @ http://127.0.0.1:5493/（cdp 9653）。
- `window.eureka` **已暴露**：keys = `getHealth, onHealthChange, hideAll, showAll, test`。
- test-hook 门控生效（`EUREKA_TEST_HOOKS=1`）：`window.eureka.test` keys = `requestClose, tray, exit, window, describe`。
- `test.describe()`：`bootstrapped=true, controlStarted=true, tray.enabled=true, instanceTag="dev-320"`, windows=`[{main,visible},{tui,hidden}]`, `mode=false`。
- **`getHealth()` = `gray`，`kernelReachable=false, bridgeReachable=false`**（t0 与 +3s 两次一致）。

> **⚠ 观察（不假绿）**：`window.eureka.getHealth()` 报 **gray / 双向不可达**，而 kernel/bridge 的真实 `/healthz` 均为 **200**。即「人类可见托盘健康色」与「后端真实健康」**当前不一致**（对应 FC1 / A1 健康感知域）。本叶**不据此判 FC1 绿**，记 **`当前不可判定` + 观察项**，交主线程/后续执行批定位（大概率 = A1 `EurekaBackendHealthService` 的 resolved-url 取用/轮询尚未与 full-isolation 端口对齐，或该实例未进入 eureka agent 会话）。另 `mode=false` 一并记录。

## 四、彻底退出 + 零残留（三段之(3)）

### 4.1 stop（`stop.json`）
- 命令：`EUREKA_SPECTRUM_OFFSET=320 EUREKA_ISOLATION=full`（**不设** `EUREKA_SELF_ITERATION`/`EUREKA_INSTANCE_TAG`，使 tag 解析回 `dev-320` 以命中 state 文件）`python start_dev.py --self-iteration --stop --json`。
- `status=stopped`，`ports_released=true`，`state_source=state`。
- `killed` = `[start_dev child 33128, dev(owned) 31972, bridge(owned) 15132, hsg(owned) 7984]`；kernel 6536 经 child 树 `/T` + guard-stop 一并终止。
- `guard_stops` = `[{kernel rc0}, {bridge rc0}]`。
- `health_after` = `{pid_alive:false, vite:false, cdp:false, api:false, bridge:false, hsg:false, core_healthy:false, healthy:false}`。

### 4.2 零残留（`after.json`）
- 实例 7 口全 **FREE**：5493 / 9653 / 23653 / 23654 / 23656 / 9090 / 9099。
- 记录 PID 全 **dead**：33128 / 31972 / 19168(electron) / 6536(kernel) / 15132(bridge) / 7984(hsg) / 29228(cui 早退)。
- orphans（cmdline 含 `out-offset-320|self-iteration-320|<ports>`）= **NONE**。
- 共享端口 `23333/23336/8770/8779` **前后均 FREE、未被触碰**。
- `runtime_ports_self-iteration-320.json` 投影已清（absent）；`instances/dev-320/start_dev_state.json` = `status=stopped, ports_released=True`。
- `OFFSET_REGISTRY.md`：offset 320 领用行 IN USE → **RELEASED** 已追加。
- `avail`：before 16919 → after **15582MB**（运行期回落，收尾已释放；全程 ≥6144，无崩溃）。

## 五、未闭合项 / 观察（显式，不得沉默）

1. **[观察] `getHealth`=gray vs healthz 200 不一致**（FC1/A1 域）→ 当前不可判定，待后续执行批定位。
2. **[观察] `test.describe().mode=false`**（eureka 模式标志），tray.enabled 仍为 true。
3. **[操作备注] tag 分裂**：main/state tag=`dev-320`，而数据/guard 目录=`self-iteration-320`（start_dev 在 SI env 设置前算 tag）。这使 `--stop` 必须**不设** `EUREKA_SELF_ITERATION` 才能命中 state；已在 §4.1 处理。
4. **[操作备注] `--self-iteration` 单独不隔离 prokaryon 核/HSG**（落共享 23336/8779）→ 深隔离须伴 `EUREKA_ISOLATION=full`（f48 J2/J3 前置事实）。

## 六、声明
- **未做人类 GUI 点击**；未改任何 product code / `public/` / `.eureka/` / `current-note.md`。
- 证据仅落 `test_reports/gui-tray-lifecycle/live/`（`before.json` / `spawn.json` / `up.json` / `cdp_windoweureka.json` / `cdp_describe.json` / `stop.json` / `after.json` / `health/health_matrix.json` / 本 `log.md` + stderr 存档）。
- 清理只用 `start_dev.py --stop`（精确 PID / child 树 / 独立 guard `--stop`），**未按进程名 kill**，未触碰共享核/桥/HSG。
- **不越级宣称 f48 闭合**；本叶仅交付「bring-up ✓ + 品牌资产 ✓ + 零残留 ✓」的 live smoke 证据与 `getHealth` 观察。
