---
timestamp: "2026-11-21 15:20:00"
issue_id: "模块0-20261121-02"
status: "已完成"
related_files:
  - "d:/eureka_agent/start_dev.py"
  - "d:/eureka_agent/modules/模块0_核适配层/guardian_config.py"
  - "d:/eureka_agent/test_reports/_harness/test_entry_adapter.py"
  - "d:/eureka_agent/test_reports/instances/OFFSET_REGISTRY.md"
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/scripts/mdlt_runner.py"
affected_modules: ["模块0"]
---

# 多开实例 + MDLT 使用指南（`start_dev.py` / `EUREKA_ISOLATION`）

> **一句话**：`shared`（默认）只隔离 vite / CDP / api 三个口，核 23336 / 桥 8770 / HSG 8779 **全机共享**；`full` 把**六个口全部隔离**，并为每个实例起独立核守护、桥守护与独立核数据，用于「互不串」的 MDLT 测量。

## 0. 本文范围

- 讲的是：怎么用 `start_dev.py` 起多套 dev 实例，以及怎么在其中一套上跑机器活测（MDLT）。
- 隔离**完全由** `start_dev.py` + 守护（kernel guardian / bridge standalone）+ env 实现；**不修改** `cherry-studio-v1.9/src/main/apiServer/port_spectrum.json` 与 `portSpectrum.ts`（只读事实源）。
- 规则口径（判定值、时间墙、证据契约、资源护栏）的正本仍是 `AGENTS.md` §4.13 / §4.15 / §4.16 与 `.opencode/rules/rules-MDLT.md`；本文只给可照做的操作与命令。

## 1. 两模式与选择

| 维度 | `shared`（默认） | `full` |
|---|---|---|
| `EUREKA_ISOLATION` | 不设 / `shared` | `full` |
| vite / CDP / api | `5173+N` / `9333+N` / `23333+N` | 同左（一样随 offset） |
| 核 kernel | **23336 固定（全机共享）** | `23336+N`（`EUREKA_PROKARYON_PORT` 显式值优先） |
| 桥 bridge | **8770 固定（全机共享）** | `8770+N` |
| HSG 星轨 | **8779 固定（全机共享）** | `8779+N` |
| 守护 | 全机一套共享守护 | **每实例各一套**（kernel guardian + bridge standalone） |
| 核侧落点 | 共享（共享 truth DB / lease / events） | `test_reports/instances/dev-N/kernel/`、`.../bridge/`、`.../kernel-data/` |
| 会话面 | 两实例共用核 ⇒ 会话/数据可能互相可见 | 两核两 DB ⇒ 会话互不串 |
| 适用 | 并行开 UI、互不撞端口、共享面可接受 | 需要按实例归因的 MDLT 测量 |

**选择建议**：

- 只想并行开两套、看看界面/改改渲染层 ⇒ 用 `shared`（默认，零额外 env）。
- 要做「A 的会话不出现在 B」「按实例核对会话/数据」的测量 ⇒ 用 `full`。
- `shared` 下即便端口不同，核/桥/HSG 与 truth DB 都是同一份：**渲染层看到的仍可能是他实例的会话**，结论不得归因到单个实例。

## 2. 无痛多开（照做）

> 下面所有命令都是 PowerShell，工程根固定 `D:\eureka_agent`。示例 `N=90`，实际换成你领用的 offset。

### 2.1 选 offset `N`（先查后领用）

- **避开** CDP 保留段 `9334–9343`（= offset 1–10，f17 保留块），并避开 `OFFSET_REGISTRY.md` 里已「在用」的 offset。
- `shared` 只需查三个隔离口；`full` 要查六个口。

```powershell
# shared：只查三个随 offset 的口
$N = 90
$ports = @(5173 + $N, 9333 + $N, 23333 + $N)
Get-NetTCPConnection -State Listen -LocalPort $ports -ErrorAction SilentlyContinue |
  Select-Object LocalPort, OwningProcess
```

```powershell
# full：六个口全查（核/桥/HSG 也随 offset）
$N = 90
$ports = @(5173 + $N, 9333 + $N, 23333 + $N, 23336 + $N, 8770 + $N, 8779 + $N)
Get-NetTCPConnection -State Listen -LocalPort $ports -ErrorAction SilentlyContinue |
  Select-Object LocalPort, OwningProcess
```

输出为空 = 端口族空闲，可领用。占用则换 `N`，**不要硬起**。

领用后在 `D:\eureka_agent\test_reports\instances\OFFSET_REGISTRY.md` **追加一行**（表头列：`offset | 用途 | 支线 | 状态 | 领用时刻 | 释放时刻 | 备注`）：

```text
| 90 | dev 隔离实例（full · MDLT 测量） | <支线名> | 在用 | 2026-11-21 15:00 | — | vite 5263 / cdp 9423 / api 23423 / kernel 23426 / bridge 8860 / hsg 8869；owner 待核对；日志 test_reports/start_dev_dev-90.log |
```

### 2.2 `shared`（默认）——领用 → 启动 → 查看 → 停止

```powershell
# ① 领用 offset（tag 必须与 offset 一致：tag 决定状态/锁/投影文件名）
$env:EUREKA_SPECTRUM_OFFSET='90'; $env:EUREKA_INSTANCE_TAG='dev-90'

# ② 启动（默认 detached，就绪后打印摘要并返回；--json = 单个机器可读 JSON）
python D:\eureka_agent\start_dev.py --json

# ③ 查看本实例（必须带相同 env）
python D:\eureka_agent\start_dev.py --status --json

# ④ 建会话（可选；shared 下核是共享的，默认 prokaryon 核口 23336，此步只验证核可用）
$k = 23336
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:$k/session" -ContentType 'application/json' -Body '{"agent":"eureka","model":{"provider":"Cherry-deepseek","model_id":"deepseek-v4-flash"}}'

# ⑤ 精确停止（必须带相同 env；shared 下永不杀核/共享桥/共享 HSG）
python D:\eureka_agent\start_dev.py --stop --json
```

### 2.3 `full`——同一套步骤，多一行 env

```powershell
# ① 领用 offset + 切 full
$env:EUREKA_SPECTRUM_OFFSET='90'; $env:EUREKA_INSTANCE_TAG='dev-90'
$env:EUREKA_ISOLATION='full'

# ② 启动（确保本实例核守护 + 桥守护，缺则自起；端口 = 23336+N / 8770+N / 8779+N）
python D:\eureka_agent\start_dev.py --json

# ③ 查看（同样带 full）
python D:\eureka_agent\start_dev.py --status --json

# ④ 建本实例会话（核口 = 23336+N）
$k = 23336 + [int]$env:EUREKA_SPECTRUM_OFFSET
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:$k/session" -ContentType 'application/json' -Body '{"agent":"eureka","model":{"provider":"Cherry-deepseek","model_id":"deepseek-v4-flash"}}'

# ⑤ 精确停止（full 下经 kernel / bridge 守护的 --stop 停本实例核/桥；不直接 taskkill）
python D:\eureka_agent\start_dev.py --stop --json
```

> `--status` / `--stop` 的状态文件按 **tag** 定位，所以必须带与启动相同的 `EUREKA_SPECTRUM_OFFSET` / `EUREKA_INSTANCE_TAG`；建议连 `EUREKA_ISOLATION` 一起带上（与启动同口径，避免误读）。**换一个 PowerShell 窗口 env 会丢，需重新设置。**

### 2.4 起第二套

把上面的 `N` 换成另一个已登记的空闲 offset（如 `91`），完整重走一遍。要点：

- **串行启动**：一台就绪后再起下一台（启动峰值 ≈2.9GB/台）。
- **同一 offset 重复启动**：第二个会 `status=failed reason=offset_in_use`（`test_reports/instances/dev-N/.instance.lock` 跨进程排他锁；不 spawn、不杀已有实例）。
- **不要为了省事改 `EUREKA_INSTANCE_TAG` 去复用同一 offset**：tag 与 offset 必须一致。

### 2.5 收尾（每台都要）

```powershell
# 带与启动相同的三个 env，逐台执行
python D:\eureka_agent\start_dev.py --stop --json
```

- `shared`：只停本实例自有 dev / 自有桥 / 自有 HSG；共享核、共享桥、共享 HSG 不动（这是正设，不是泄漏）。
- `full`：先经本实例 kernel / bridge 守护 `--stop` 停本实例核/桥，再按记录的 PID 精确清理 dev 树。
- `--stop` 会删除本 tag 的 `test_reports/runtime_ports_dev-N.json` 投影（不触他实例文件）。
- 到 `OFFSET_REGISTRY.md` 追加**释放行**（原领用行保留不删）：

```text
| 90（释放） | dev 隔离实例（full · MDLT 测量完成） | <支线名> | 已释放 | — | 2026-11-21 16:00（`--stop --json`） | 六口已释放；runtime_ports_dev-90.json 已删除 |
```

### 2.6 可选开关

| 开关 | 作用 | 边界 |
|---|---|---|
| `EUREKA_HSG_DISABLE=1` | 不启用星轨 HSG（不 spawn、不 attach） | 只关 HSG，dev 不受影响 |
| `--allow-no-provider` | 显式允许 provider 缺 key（仅 UI 诊断） | 默认 fail-closed；状态会标 `absent_by_opt_in` |
| `--legacy-bridge-guard` | 回退到栈内桥看护 | 仅排障用 |
| `--legacy-kernel` | 等价 `--kernel-backend opencode`（旧核 4096） | 与显式 `prokaryon` 冲突会 fail-loud |

## 3. 切 `full` 跑 MDLT

### 3.1 端口与落点（N=90 示例）

| 服务 | 端口 | 权威读取点 |
|---|---|---|
| vite | `5173+N` = 5263 | `test_reports/runtime_ports_dev-90.json` → `ports.vite` |
| CDP | 起点 `9333+N` = 9423（free_scan：跳过保留段与在占口，实际口可能顺延） | 同上 → `ports.cdp`（**以实际口为准**） |
| api | `23333+N` = 23423（可顺延） | 同上 → `ports.api` |
| kernel | `23336+N` = 23426 | 同上 → `ports.kernel`；侧车 `test_reports/logs/prokaryon_kernel_dev-90.json` |
| bridge | `8770+N` = 8860 | 同上 → `ports.bridge`；侧车 `test_reports/instances/dev-90/bridge/bridge_instance.json` |
| HSG | `8779+N` = 8869 | `start_dev_state.json` 的 `hsg.port` / `hsg.status` |

核/桥/HSG 的守护与数据落点：

```text
test_reports/instances/dev-90/
├─ .instance.lock                     # 同 offset 跨进程排他锁
├─ start_dev_state.json               # --status/--stop 的状态源
├─ events.jsonl / submission_events.jsonl   # 本实例治理/上交账本
├─ logs/ bridge_stderr.log userData/  # 本实例桥日志与渲染层 userData
├─ kernel/                            # 本实例核守护：lease / guard / lock / events / 日志
├─ bridge/                            # 本实例桥：sidecar / standalone guard / events
└─ kernel-data/truth_eureka.db        # 本实例核 truth DB（会话不共享）
```

`shared` 对照：同样有 `instances/dev-90/` 下的状态、锁、账本、日志、userData，但**没有** `kernel/` `bridge/` `kernel-data/` 目录；核/桥/HSG 与 truth DB 是共享面（truth DB = `<模块>/data/truth_eureka.db`）。

### 3.2 寻址纪律（别连 baseline）

- **CDP 一律连本实例口**：连 `9333+N`（或直接读 `runtime_ports_dev-N.json` 的 `ports.cdp`），**不连 baseline 9333**。
- 核/桥**不要硬编码**：从该实例 `runtime_ports_dev-N.json` 与上述 sidecar 读；`full` 下 `ports.kernel` = `23336+N`、`ports.bridge` = `8770+N`。
- `shared` 下 `ports.kernel` 是共享核（23336）、`ports.bridge` 是共享桥（8770）：别把这两项当作「属于本实例」。

### 3.3 会话互不串自检（full）

```powershell
# 在实例 A（N=90）建一个会话
$kA = 23336 + 90
$s = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:$kA/session" -ContentType 'application/json' -Body '{"agent":"eureka","model":{"provider":"Cherry-deepseek","model_id":"deepseek-v4-flash"}}'
$s.id

# 实例 B（N=91）不应看到 A 的会话（GET /session 返回 {sessions:[...], next_cursor}）
$kB = 23336 + 91
(Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:$kB/session").sessions |
  ForEach-Object { $_.session_id }
```

A 的 `id` 出现在 B 的列表里 ⇒ 这轮**不是**独立核，`full` 没生效（回 2.3 检查 env 与端口）。

### 3.4 正式执行入口

**一切正式执行 / 复跑 / 取证都必须经适配器**；直跑探针、直跑 `vitest` / `playwright`、直接 `python probe.py` 不构成证据。

```powershell
# MDLT 正式案（推荐）：runner 负责 recipe + manifest 闸门（缺省 hard）
python D:\eureka_agent\.opencode\skills\mdlt-machinery\scripts\mdlt_runner.py `
  --recipe <recipe_id> `
  --script <你的探针脚本.py> `
  --evidence-dir D:\eureka_agent\test_reports\<run-scoped-唯一目录> `
  --case-timeout-s 120 --whole-timeout-s 300
```

```powershell
# 通道 A / 非 MDLT 脚本：直接经适配器
python D:\eureka_agent\test_reports\_harness\test_entry_adapter.py `
  --script <你的脚本.py> `
  --evidence-dir D:\eureka_agent\test_reports\<run-scoped-唯一目录> `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30
```

- `--evidence-dir` 必须 **run-scoped 唯一**（重复使用会被拒 `evidence_dir_not_unique`）。
- `--mdlt-gate` 缺省 `off` 只适用于通道 A；MDLT 正式案用 runner（缺省 `hard`），缺 manifest / 未知 recipe ⇒ `BLOCKED`，**不得用 `off` 冒充通过**。
- 单案 ≤120s、整轮 ≤300s 是硬墙；探针自身也要内建 deadline，超时即停手落 partial 证据。
- 探针里的 CDP / 核 / 桥地址按 §3.2 从本实例读取；`shared` 模式下渲染层结论**不得**归因到单个实例。

## 4. 资源预算（起几台）

| 组件 | 量级 |
|---|---|
| dev 栈（vite + electron + node 子进程） | ≈2.6GB |
| 核（full 新增） | ≈1GB |
| 桥（full 新增） | ≈60MB |
| HSG（full 新增） | ≈100MB |
| **full 单实例合计** | **≈3.7GB**（2.6 + 1 + 0.06 + 0.1） |
| **shared 第二实例合计** | **≈2.6GB**（核/桥/HSG 复用共享面） |

- **硬门**：系统可用内存 `avail ≥ 6144MB`（目标 8192MB）。**每次 spawn 前实测**：

```powershell
[math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1024)
```

- **台数算法**：`台数 = floor((当前 avail − 6144MB) / 单实例预算)`，再按启动峰值复核。
- **首台例外**：本机尚无共享核/桥时，`shared` 首台要自起共享面，预算按 ≈3.7GB 计；后续 `shared` 实例按 ≈2.6GB 计。
- **串行启动**：单台启动峰值 ≈2.9GB，逐台起、逐台确认 `--status` 就绪。
- 示例：`avail = 16GB` ⇒ `floor((16384 − 6144) / 3789) = 2` 台 full（≈7.4GB），仍余 >6GB；同一余量下 shared 可起 3 台（`floor(10240 / 2662) = 3`）。
- 时间与资源纪律：单次测试 / 复跑 ≤5min；任一实例 RSS >1GB 或 `avail < 6144MB` ⇒ 立即停手，不叠加新负载。

## 5. 常见坑

| # | 现象 | 处置 |
|---|---|---|
| 1 | 起栈报端口占用，或 `GET /session` 连到别人 | offset 撞号：先看 `OFFSET_REGISTRY.md`，再用 §2.1 命令确认端口族空闲；冲突就顺延换 `N`，不要硬起。另核对 `EUREKA_INSTANCE_TAG` 与 offset 是否一致（不一致会读写错状态文件） |
| 2 | 端口被占，脚本显式失败退出 | 默认**不清场**（`--no-kill` 语义；无 `--force/--replace` 即 fail 保留现场）。确认占用者是本实例残留后，用 `--force`（按本实例端口 owner 精确清理）或 `--replace`（先停本实例已记录进程再起）；`--scope` 缺省 `instance`，不要随意用 `all` |
| 3 | `shared` 实例停止后核/桥/HSG 还在；或 `full` 停止后核还在 | 归属不同：`shared` 的核/桥/HSG 是**全机共享**，`start_dev --stop` **永不杀**；`full` 的核/桥属本实例，经 kernel / bridge 守护的 `--stop` 停止。**不要手工按名/按端口杀**；`full` 守护停止失败只会 WARN，再按记录 PID 精确处理 |
| 4 | `runtime_ports_dev-N.json` 指向死口 | 投影陈旧：启动时会清理 `pid` **确认已死**的 `test_reports/runtime_ports*.json`（pid 缺失/不可判定则保留）；正常退出与 `--stop` 会删除本 tag 投影。读到陈旧文件先 `--status` 看 `state_source`，再重启本实例 |
| 5 | 清理时误伤他实例 / 基线 | 只按 `--stop` 或状态文件里记录的精确 PID 清理；**禁用 `taskkill /T` 或按进程名杀**；**不得停生产 23336 / 8770 / 8779**。跨线清场前先按 `AGENTS.md` §4.15 协同 |
| 6 | 启动直接失败，提示 provider 预检不过 | 默认 fail-closed（未 spawn 任何进程）。补 key；**仅 UI 诊断**才用 `--allow-no-provider`，此时状态为 `absent_by_opt_in`，不能当正常栈交付 |
| 7 | `shared` 两实例看到的会话/数据一样 | 这是**正设**，不是 bug：核 23336 + 桥 8770 + HSG 8779 + truth DB 全机共享。需要「互不串」的 MDLT 测量（按实例归因会话/数据）必须切 `EUREKA_ISOLATION=full` |

## 6. 验收自检清单

> 以 `N=90` 为例，逐项勾选；命令均在设置了相同 env 的同一 PowerShell 窗口执行。

- [ ] **两实例六端口与 owner**（full）：每个口各只有一个 LISTEN owner，且 owner 属于对应实例的 PID 树
  ```powershell
  $N = 90
  $ports = @(5173 + $N, 9333 + $N, 23333 + $N, 23336 + $N, 8770 + $N, 8779 + $N)
  Get-NetTCPConnection -State Listen -LocalPort $ports | Select-Object LocalPort, OwningProcess
  ```
- [ ] **守护数量**（full）：每实例各 1 套 kernel / bridge 守护记录
  ```powershell
  Test-Path D:\eureka_agent\test_reports\instances\dev-90\kernel\kernel_standalone_guard.json
  Test-Path D:\eureka_agent\test_reports\instances\dev-90\bridge\bridge_standalone_guard.json
  ```
  两实例合计应为 2 份 kernel 记录 + 2 份 bridge 记录；`shared` 下不新增守护，仍只有全机共享那一套。
- [ ] **会话互不串**（full）：在 A 建会话，B 的 `GET /session` 列表不含该 id（§3.3）。
- [ ] **投影清理**：`--stop` 后本实例投影已删、他实例投影仍在
  ```powershell
  Test-Path D:\eureka_agent\test_reports\runtime_ports_dev-90.json   # 期望 False
  ```
- [ ] **registry 释放**：`OFFSET_REGISTRY.md` 已有该 offset 的释放行（原领用行保留）
  ```powershell
  Select-String -Path D:\eureka_agent\test_reports\instances\OFFSET_REGISTRY.md -Pattern '\| 90' |
    Select-Object -Last 3
  ```
- [ ] **生产栈未动**：共享核/桥/HSG 的 owner 与开工前一致（PID 未变）
  ```powershell
  Get-NetTCPConnection -State Listen -LocalPort 23336, 8770, 8779 |
    Select-Object LocalPort, OwningProcess
  ```
- [ ] **avail 余量**：收尾后可用内存仍 ≥6144MB
  ```powershell
  [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1024)
  ```

## 7. 成文核对（本文与代码一致性的锚点）

| 本文事实 | 代码锚点 |
|---|---|
| `shared`（默认）/ `full` 两模式判定；非法值 fail-loud | `modules/模块0_核适配层/guardian_config.py:166-178` |
| full 端口基底 `kernel 23336 / bridge 8770 / hsg 8779` | `guardian_config.py:39-43`；`full_mode_ports` :240-260 |
| full 每实例守护/寻址落点（kernel、bridge、truth DB） | `guardian_config.py:263-300` |
| `EUREKA_ISOLATION=full` 注入与 full 端口落地 | `start_dev.py:1686-1691`、`:3133-3146` |
| 同 offset 锁 `.instance.lock` 与 `offset_in_use` | `start_dev.py:330-338`、`:2717-2735` |
| `--stop`：full 经守护 `--stop`，shared 永不杀核/共享面 | `start_dev.py:2878-2900`、`:2903-2974` |
| 启动清死 pid 投影 / 退出删本 tag 投影 | `start_dev.py:253-286`、`:2972` |
| 端口被占默认不清场（`--force`/`--replace` 才清） | `start_dev.py:3445-3461` |
| `--status` 按 tag 定位、提示设 `EUREKA_SPECTRUM_OFFSET` | `start_dev.py:2809-2829` |
| 新核默认口 23336 / 默认 `model_ref` | `start_dev.py:1244-1256`、`:107` |
| 适配器参数（`--script` / `--case-timeout-s` / `--whole-timeout-s` / `--evidence-dir`） | `test_reports/_harness/test_entry_adapter.py:1821-1840` |
| runner 缺省 `hard` + recipe→manifest 解析 | `.opencode/skills/mdlt-machinery/scripts/gate_default.json`；`mdlt_runner.py:95-96` |
| `POST /session` 与 `GET /session` 返回形状 | `modules/模块i_EurekaProkaryon/session/http_api.py:383-387`、`router.py:1044` |

> 若代码后续改动使上表任一锚点失效，以代码与 `AGENTS.md` 为准，并同步修订本文。

---

> 依据：`.trae/documents/20261121_模块0_W3收尾与多开隔离.md`；端口谱事实源：cherry `port_spectrum.json`（只读，不修改）。规则正本：`AGENTS.md` §4.13 / §4.15 / §4.16 与 `.opencode/rules/rules-MDLT.md`。
