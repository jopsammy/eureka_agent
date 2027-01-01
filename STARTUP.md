# STARTUP.md——Eureka Agent 启动与重启指南

> 本文件是工程启动/重启的**唯一最短路径入口**。任何 agent 或开发者需要启动/重启本工程时，先读本文件，不要自行猜测命令。

> **2026-12-22 路径迁移说明（开仓卫生）**：运行态根改为 `runtime/`（`runtime_ports*.json`、`instances/`、`logs/`、`start_dev_latest.log` 等，实际位置以运行期为准）；`test_reports/` 已腾空（仅保留 `.gitkeep`）；最小证据在 `evidence/`；历史过程档案在 `archive/`（旧 `.trae/...` → `archive/epoch-1-trae/...`，旧 `.eureka/specs|documents` → `archive/epoch-3-eureka/...`）。**本文中仍出现的旧 `test_reports/...` 路径为历史示例**，如引用请按新目录理解；完整迁移对照见 `README.md`「2026-12-22 开仓卫生路径迁移说明」与 `archive/HYGIENE_20261222.md`。

## 一、架构与进程关系（先懂再动）

```
[表现层] Cherry 1.9.13 (Electron, dev 端口 5173)
   └─ 主进程内含 API Server (端口动态：配置默认 23333，随 store/disk-cache 持久值；
      被占自动顺延 +1——2026-09-30 E34 校正，详见 §五「API Server 端口说明」)
         └─ EurekaAgentService（消息/历史不直连核，一律经 8770 桥接）
               └─ [桥接层] U0 桥接 (端口 8770) ← 必须随 dev 一并启动（§二 第 2 步）
                     └─ [核层] Eureka Prokaryon（默认，2026-11-17 起；端口 23336，
                                start_dev.py 自起/复用，健康 GET /healthz 200）
                           └─ legacy（仅 --kernel-backend opencode / --legacy-kernel）：
                              kernel guardian → opencode serve（canonical 4096）
```

- **Cherry 表现层 + API Server**：`npm.cmd run dev` 一并启动（一个命令）。
- **U0 桥接（8770）**：**必须手动启动**（§二 第 2 步）——历史会话拉取（GetHistory）与治理链路全部经它中转；不启动 = 会话列表为空、治理失效。
- **核（默认）**：Eureka Prokaryon，由 `start_dev.py` 默认自起/复用（§二「默认新核（prokaryon）」；端口 **23336**，健康 `GET /healthz` 200）。
- **legacy opencode 核**：仅显式 `--kernel-backend opencode` / `--legacy-kernel` 时使用；**f36 D15 起由独立 kernel guardian 拉起/看护**（§二「legacy 旧核」）——guard 是租约（`kernel_instance.json`）的**唯一写方**；Cherry / 桥 / start_dev **只读 lease**，不再各自扫描或拉起第二核。

> **2026-11-17 起默认核后端 = prokaryon（新核）**：`start_dev.py` 默认自起/复用
> `modules/模块i_EurekaProkaryon/session/server.py`（端口 **23336**，健康 `GET /healthz` 200）。
> `kernel guardian + opencode serve 4096` 为 **legacy 旧核路径**，仅在显式
> `--kernel-backend opencode` / `--legacy-kernel` 时使用（详见 §二「legacy 旧核」）。

## 二、启动（首次 / 日常）

> **默认启动 = Prokaryon 新核（见本节「默认新核（prokaryon）」）**：日常只需 `python d:\eureka_agent\start_dev.py`。下文「legacy 旧核：共享核独立看护」**仅**在使用 `--kernel-backend opencode` / `--legacy-kernel` 时需要。

### legacy 旧核：共享核独立看护（f36 D15，2026-10-20；仅 --kernel-backend opencode）

> 端口真相源 = **规范端口 canonical 4096 + 租约 lease 唯一权威 + 确定性回退 + 消费方不扫描**。
> 依据：`.trae/specs/f36-kernel-independence/ledger/D15_canonical_lease_ports.md`。

**启动顺序（必须按序）**：

```powershell
# 0) 前置：PYTHONPATH 必须含 modules（cwd = 工程根）；失败会 ModuleNotFoundError
cd d:\eureka_agent
$env:PYTHONPATH = 'd:\eureka_agent\modules'
python -c "import 模块0_核适配层, bridge_guardian"

# 1) kernel guardian（独立常驻；由它拉起/看护核，不是 Cherry/start_dev）
#    - 先探测 canonical 4096；仅 4096 被「非本工程进程」占用时，由 guardian 在 4096..4115
#      升序取首个空闲口回退（消费方无扫描分支）
#    - 写 lease：modules/模块0_核适配层/data/logs/kernel_instance.json（kind=kernel_lease）
#    - 可选 env：EUREKA_KERNEL_LEASE_PATH / EUREKA_KERNEL_STANDALONE_GUARD_PATH
python -m 模块0_核适配层.u0_kernel_standalone

# 只读状态 / 停止（精确 PID，不树杀；核 pid 必须与 lease 一致）
python -m 模块0_核适配层.u0_kernel_standalone --status
python -m 模块0_核适配层.u0_kernel_standalone --stop

# 2) U0 桥接（8770）——启动时读 lease；lease 缺失/失效才探测 canonical 4096 一次
$env:PYTHONPATH = 'd:\eureka_agent\modules'
python -m 模块0_核适配层.u0_http_bridge

# 3) dev 实例（start_dev / Cherry）——只读 lease，不再拉起核
python d:\eureka_agent\start_dev.py
```

**消费方解析顺序（唯一规则，任何组件不得另立）**：

```text
lease（state=ready ∧ pid 活 ∧ GET /api/health 200）→ lease.actualPort
  └─ lease 缺失/失效 → canonical 4096 单次探测（附身份谓词）
       ├─ 命中 → 4096（临时地址，由 guardian 归位）
       ├─ 健康但身份不可判定 → 不采用（fail-closed）
       └─ 失败 → 显式错误 / absent（不扫描、不读 runtime_ports 旧值）
```

- **`EUREKA_KERNEL_PORT_SOURCE` 值域 = `lease` / `canonical` / `absent`**（start_dev 观测面）。
- `runtime_ports.json` 降为 **lease 的只读投影**（`ports.kernel = lease.actualPort`；lease 不可用 ⇒ `null` + WARN；`source` 字段 = `lease` / `si` / `absent`，仅为投影自证，**不得**反推寻址）。篡改投影不影响寻址。
- 自迭代（SI）实例仍 `base+offset` 独占核，不经 guard/lease（不变）。
- 实例 attach-only 的完整行为（不 spawn/不 kill、config reload）由 **W3** 落地；W8 只切端口消费面。

#### 回退与 canonical 归位（f36 D15/W6 说明）

- **回退**：仅当 canonical 4096 被**非本工程进程**占用时，由 **kernel guardian** 在 `4096..4115` **升序取首个空闲口**；lease 记录 `actualPort` + `fallback{used,reason}`。消费方只读 lease，**不得自行扫描/猜口**。
- **归位**：guardian **运行期不迁移**（避免在飞会话换口）；4096 释放后由**下一次 guard 启动/下次判定**归位到 4096（`fallback.used=false`）。
- **投影篡改**：手工把 `runtime_ports.json.ports.kernel` 改成别的口或 `null` **不影响寻址**（投影非权威）；修复方式 = 让实例重新写投影（重启实例）或直接忽略该文件。
- **看护失明**：guard 缺席/心跳 `stale_warn`/`blind` 时核仍可用（D7=A），但重启语义不可依赖；先按 §二 恢复 guardian。

> **协调窗口（只读提醒）**：重启 / 替换**共享核（4096 段）或桥（8770）**会重置全部支线的会话面 ⇒ 必须先走跨支线协同通告（`cross-branch-coordination`，AGENTS §4.15），取得窗口后执行；**本文件不授权任何 agent 单方重启共享面**。

> ⚠️ **不要**在 guardian 运行时手动再拉一个 `opencode serve`（会形成第二核）；手动拉起仅作 guardian 缺席时的应急（§四）。

### 一键启动（推荐，2026-09-20 起；2026-11-20 起默认 detached）

> **前置工具链要求**：Python **3.x**（推荐 3.13+；随包运行时固定 3.13）、Node.js **>= 24.11.1**（`cherry-studio-v1.9/package.json` engines）、pnpm **>= 10.27.0**（`packageManager` 锁定 `pnpm@10.27.0`）。macOS 一键脚本 `启动Eureka座签活测.sh` 会检查这些版本；默认只提示缺失项，加 `--auto-install` 才自动安装（`--check/--status/--stop` 恒为只读）。

```powershell
# 默认：detached 启动——父进程在就绪后打印摘要并返回（agent 命令不会长期占用）
# 日志：test_reports/start_dev_<tag>.log + test_reports/instances/<tag>/detached_child.{out,err}.log
python d:\eureka_agent\start_dev.py

# 机器可读（stdout 单个 JSON；父进程就绪后退出）
python d:\eureka_agent\start_dev.py --json

# 只读状态 / 精确停止本实例（dev + 自有桥 + 自有 HSG；永不杀核/共享桥）
python d:\eureka_agent\start_dev.py --status --json
python d:\eureka_agent\start_dev.py --stop --json

# 前台长驻（旧行为，调试用；Ctrl-C 精确清理本实例自有子进程）
python d:\eureka_agent\start_dev.py --foreground

# provider 默认 fail-closed：缺 key 时启动失败（不 spawn kernel/bridge/dev）
# 仅 UI 诊断可显式放行（状态 provider.status=absent_by_opt_in 可见；不注入/不继承 key）：
python d:\eureka_agent\start_dev.py --allow-no-provider

# R17 launcher 用法（Lane B）：前台 + 显式 require-provider（默认即不清场）
python d:\eureka_agent\start_dev.py --foreground --require-provider
# 注：--no-kill 已废弃（默认即不清场，等价空操作，仅为兼容保留）

# 端口被占用且非健康：默认显式失败、保留现场；确认可清理后再显式清场
python d:\eureka_agent\start_dev.py --force      # 仅按本实例端口 owner 精确清理
python d:\eureka_agent\start_dev.py --replace    # 先停本实例已记录进程，再启动
```

**行为变更（2026-11-20 / 2026-11-21 收敛）**：默认**不清场**——端口被占且无本实例健康状态时
显式失败（防误杀同端口现有 dev）。`--no-kill` **已废弃**（等价默认，仅为兼容保留，不改变行为）；
`--scope=all` **已废弃为兼容别名**（语义同 `instance`，只按本实例端口 owner 精确清理，**不再按名
全局杀** node/electron）。`--force/--replace` 才按本实例端口 owner 精确清理。重复启动同实例 =
`already_running`（不重启、不清场、不杀）。状态文件 =
`test_reports/instances/<tag>/start_dev_state.json`。

**detached 就绪判据收紧（2026-11-20）**：父进程仅当 `child alive + state.status∈{ready,degraded}
+ core_healthy + state.pid==child_pid + vite/api（含 api+1）端口 owner ∈ child 递归进程树`
才判 ready；child 已退出（即使 exit=0）且健康不成立 → `FAILED(dev_bringup)`
（父结果带 `child_exit_code` / state / 日志尾）。psutil 不可用 → `owner_check=unavailable` →
`degraded` + WARN（**禁止伪造 ready**）。桥口不参与 owner 核对（共享桥可能属他实例）。
child 主体按 `dev.wait()` 退出码判定：非 0 → `dev_bringup` 非零返回。

**status / offset 契约**：`--status` 按 `EUREKA_SPECTRUM_OFFSET` / `EUREKA_INSTANCE_TAG`
寻址（只读，不启停）。默认 tag=`dev-default` 显示 `absent` 是正确行为——它不代表
“没有 dev”，只代表**没有 dev-default 实例**。查询/操作其他实例必须带 offset：

```powershell
# 当前运行的是 dev-59（5232/9392/23392/8770/23336）
$env:EUREKA_SPECTRUM_OFFSET='59'
python d:\eureka_agent\start_dev.py --status --json     # tag=dev-59, source=runtime_ports
python d:\eureka_agent\start_dev.py --stop --json       # 精确停 dev-59（勿在他人实例上用）
```

无 state 文件时 `--status` 对**仍存活**的实例回退读 `runtime_ports_<tag>.json`（只读）；
陈旧投影（pid 已死）不会被复活，仍报 `absent`。`kernel` / `bridge` 的 `pid` 取**实时端口 owner**
（`pid_source=live_port_owner`）；state 快照值降级为 `spawn_pid`（`pid_source=state_spawn_snapshot`）。
无 state 时 `--stop` 会核对「投影 pid == 端口 owner」，不一致则 `stop_refused`（拒绝假停，不杀进程）。

**HSG 星轨（8779，2026-11-20）**：桥就绪后自动托管 `modules/模块13_Homura-s-gun锚点契约/ui/serve.py`
（`--port 8779 --bridge-url http://127.0.0.1:<实际桥口>`）。8779 已健康且桥语义一致 → attach
（不重复启动）；HSG 失败 → `WARN` + 状态 `degraded`（dev 仍 ready，不写成 dev failed）。
显式禁用：`EUREKA_HSG_DISABLE=1` → `hsg.status=disabled`（不 spawn、不 attach；
`healthy` 判定只看 core，不因 disabled 降级）。`EUREKA_HSG_PORT` 仅诊断/隔离测试覆盖（默认 8779）。

**provider 默认 fail-closed（2026-11-20，覆盖旧「缺失降级」语义）**：默认 prokaryon 下，
`Cherry-deepseek.options.apiKey` 缺失/为空 → **立即 `FAILED(provider_absent)`（非零退出）**，
**不 spawn kernel/bridge/dev**；detached 父进程在 spawn child 之前预检，`--foreground` 同样。
仅 UI 诊断可显式 `--allow-no-provider`（默认关；**完全跳过 provider 配置读取与校验**；
状态 `provider.status=absent_by_opt_in` 可见；不注入空 key、不继承外层 key、不伪造模型可用）。
`--require-provider` 保留（与默认等价；与 `--allow-no-provider` 同时给出 → 参数冲突，退出码 2）。
未给 `--allow-no-provider` 时，配置 malformed / 条目缺失 / `baseURL` 非法 / provider 契约文件缺失仍 fail-loud。
诊断用 env（不影响生产路径）：`EUREKA_PROVIDER_CONFIG_PATH` 仅覆盖 provider 配置**读取路径**
（仍不打印/不落盘 key）；`EUREKA_START_DEV_TEST_STOP_AFTER_PREFLIGHT=1` 在 provider 预检通过后、
任何 kernel/bridge/dev spawn 之前停止（状态 `status=stopped` + `stop_reason=test_stop_after_preflight`），
用于无副作用验证。

> **桥守护（E17，2026-09-28 起）**：start_dev.py 含桥进程守护（崩溃自动退避重启 + stderr 落盘 `test_reports/bridge_stderr.log`，事件见 `test_reports/bridge_guardian_events.log`）。**offset/SI 实例的守护落点随实例目录**（如 `test_reports/instances/dev-300/bridge_stderr.log`、`.eureka-self-iteration/self-iteration-20000/bridge_stderr.log`；2026-10-08 M2 补登）。手工分步启动（下方）无守护，建议用 start_dev.py；调试需桥保持死亡时先 `$env:EUREKA_BRIDGE_GUARDIAN='0'`。

### 默认新核（prokaryon）与旧核参数（2026-11-17，F701）

```powershell
# 默认：prokaryon 新核（健康判据 GET /healthz 200；口 23336）
python d:\eureka_agent\start_dev.py

# 旧核：opencode（lease/canonical 4096 + guard 探测）；两种写法等价
python d:\eureka_agent\start_dev.py --kernel-backend opencode
python d:\eureka_agent\start_dev.py --legacy-kernel
```

- **新核口**：`EUREKA_PROKARYON_PORT` 优先，默认 **23336**（非法值 fail-loud）；口已有健康新核
  （`GET /healthz` 200）→ **复用**（不重复起）；口空闲 → 本脚本 hidden 无窗自起
  `modules/模块i_EurekaProkaryon/session/server.py`；口被占但 `/healthz` 非 200 → fail-loud
  （不劫持/不复用）。等待上限：整轮 ≤90s、单步 ≤30s、连续 30s 无进展即 stall 早停。
- **truth DB**：`EUREKA_TRUTH_DB` > `modules/模块i_EurekaProkaryon/data/truth_eureka.db`
  （目录自动创建）。未显式给路径时 prokaryon 会落 tempfile 随机名，故启动器总是显式传 `--db`。
- **落点**：内核日志 `test_reports/logs/prokaryon_kernel_<tag>.log`；侧车（供核对与精确清理）
  `test_reports/logs/prokaryon_kernel_<tag>.json`，字段
  `{pid, port, base_url, truth_db, log_path, owned, reused, startedAt}`；
  `EUREKA_PROKARYON_LOG_DIR` 可覆盖目录，`EUREKA_PROKARYON_SIDECAR` 可覆盖侧车路径。
- **provider**：key 只从 `~/.config/opencode/opencode.json`（或
  `EUREKA_PROVIDER_CONFIG_PATH` 覆盖路径）读取，注入子进程 env `DEEPSEEK_API_KEY`
  （**禁止打印/落盘**；日志只出现 `provider_status` / `credential_present=true/false`）。
  **缺失/为空 = 默认 fail-closed**（见上「provider 默认 fail-closed」）：`FAILED(provider_absent)`，
  不 spawn kernel/bridge/dev；仅显式 `--allow-no-provider`（UI 诊断）**跳过配置检查** →
  `provider.status=absent_by_opt_in`，不注入空 key、不注入外来 key、不伪造模型可用。
  模型运行器 env：`EUREKA_MODEL_RUNNER=active` / `F701_MODEL_STREAM=1` /
  `EUREKA_MODEL_REF`（默认 `Cherry-deepseek/deepseek-v4-flash`，env 可覆盖）/
  `EUREKA_PROVIDER_CONTRACT` = `modules/模块i_EurekaProkaryon/contracts/provider_contract.json`
  （缺失 fail-loud）；`EUREKA_KERNEL_DEFAULT_MODEL=deepseek:deepseek-flash`；
  provider absent 时另注入 `EUREKA_PROVIDER_ABSENT=1`（观测/UI 可用）。
- **冷启 vs 复用（provider absent_by_opt_in）**：仅 `--allow-no-provider` 诊断路径会走到这里。
  当前验证场景 = **复用已健康共享核 23336**（state `kernel.status=ready, reused=true`）。
  冷启无 key 时启动器仍会尝试起核；若核失败则 `WARN` + `kernel.status=failed`，dev/UI 仍尽量
  启动（核/模型能力不可用，**不伪造健康**）。需可调用模型时补 key 后按默认 fail-closed 启动
  （或显式 `--require-provider` 提前失败）；需要旧核路径用 `--legacy-kernel`。
- **AEP**：保持 adaptive 默认（min 1 / max 8 / 16 sessions per shard / avail_floor 6144MB）；
  启动器不注入 `AEP_MODE` / `AEP_TARGET` / `AEP_MIN` / `AEP_MAX` 等覆盖变量。
- **清场**：新核口**不进清场名单**；正常退出**不杀**新核（复用的他进程核同样不动）；
  自起失败仅按**本次自起 PID** 精确清理（`taskkill /PID <pid> /T /F`，禁按名/按端口模糊杀）。
- **runtime_ports**：electron `buildRuntimePorts` 在 prokaryon（无 lease）下把
  `ports.kernel` 写 `null`；start_dev 在 dev/API 就绪后**合并写刷新**为实际新核口
  （只动 `ports.kernel` / `asOf`，失败仅 WARN 不阻断）。
- **参数冲突**：`--kernel-backend prokaryon` 与 `--legacy-kernel` 同时给出 → fail-loud（退出码 2）。
- 旧核路径（`--kernel-backend opencode` / `--legacy-kernel`）**逐字保持** lease/canonical 4096、
  guard 探测/告警、`--require-kernel`、端口谱与清场清单语义，并显式注入
  `EUREKA_KERNEL_BACKEND=opencode` 以防上一次 prokaryon 继承值污染。

#### 新核治理文件工具（read / write，2026-11-17）

新核内置工具面在 `echo / task / bash(ping)` 之外新增受控治理文件工具
（`modules/模块i_EurekaProkaryon/session/builtin_tools.py`），供 Geass / Homura 在新核落盘：

| agent | read | write |
|---|---|---|
| `Geass` | 仅 `public/**` | 仅 `public/**` |
| `Homura` | 仅 `.eureka/.anchors/**`、根 `.anchors/**` | 同 read |
| `GN-004` / 其他 | 全仓只读 | 拒绝 |

- 权限由**代码级路径门 + agent 门**裁决（不靠 prompt）；路径必须 `resolve()` 到仓库根内，
  禁止 `..` / symlink / 绝对路径逃逸；`write` 单文件 ≤2MB、原子写（temp + `os.replace`）。
- `read`/`write` 由 `TOOL_SPECS` 自动进入工具意图判定，无需额外硬编码。
- 变更档 = `.trae/documents/20261117_模块i_EurekaProkaryon_治理文件工具.md`。
- **重启新核才会加载**：新核进程导入 `builtin_tools` 于启动时，改后须精确重启
  `23336` owner（`taskkill /PID <owner> /T /F`，禁按名/按端口模糊杀），再按 §二 默认新核路径复用/自起。

就绪口径（F11-C，2026-09-20 起；E34 修订 2026-09-30：API Server 端口动态化）双段汇报：
1. `端口全链路就绪`（~+25s）= 5173 + API Server（实际口，当前 23333/23334 候选任一 LISTENING）+ 8770 三项 LISTENING——**此时尚不可交互**；
2. `里程碑：渲染层可交互`（~+32-36s）= 首个 module-top 已出现——**此刻起可开始活测**。

启动后在 Cherry GUI 点「Eureka Agent」——默认实例连接 `start_dev.py` 显示/自起的 Prokaryon 核（23336）；legacy opencode 路径下则 attach 到 guardian 租约指向的核（lease 寻址，不再由 Cherry 拉起第二核）。
> **legacy opencode（f36 D15）**：核由 **kernel guardian** 独立看护（§二「legacy 旧核」），Cherry / start_dev / 桥只读 lease。`runtime_ports.json` 只是 lease 的只读投影（`ports.kernel = lease.actualPort`；不可用 ⇒ `null`）。Prokaryon 默认路径无 lease，kernel 口由 `start_dev.py` 合并写 `runtime_ports.ports.kernel`。

> **端口谱与多开 / 自迭代（2026-10-02 E59/E60/E61；2026-10-05 补登对齐；2026-10-08 M2 修订）**：端口**唯一真相源** = `cherry-studio-v1.9/src/main/apiServer/port_spectrum.json`（base + offset 端口谱，含核 4096 / 桥 8770）+ 运行期实际口落点 `runtime_ports.json`；渲染层寻址取**运行时实际口**（不信持久期望口）——此即 **E60 多开浅隔离**（N 实例并存，共享核/桥，`instanceTag` 归属，"无跨实例串扰"）。**自迭代模式（深隔离 · 完整两套）** = `python d:\eureka_agent\start_dev.py --self-iteration`，或 env `EUREKA_SELF_ITERATION=1`（**两入口判据已统一**：env-only 亦走完整 SI 路径；修复前 env-only 为「半隔离」混合态——桥/核 attach 共享、XDG 不注入。packaged 路径经 `portSpectrum.ensureSelfIterationEnv` 进程内补全；端口整体偏移 +20000 + 四 XDG 根 + flock 命名空间隔离，与任何正常 eurekaagent 端口不相交）。变更档 = `.trae/documents/20261002_模块0_端口谱集中化与可偏移E59.md` / `..._多开浅隔离与自迭代模式E60E61.md` / `20261004_模块0_E61五XDG根隔离与UI证据.md` / `.trae/documents/20261008_模块0_自迭代隔离补口与STARTUP多开指引.md`。

### 多开（浅隔离）实例：offset 领用（2026-10-08 M2 补登）

轻量并行（不整树复制）用「浅隔离」——共享核/桥 attach 复用，仅本实例端口与数据落点偏移：

```powershell
# 领用 offset N（本实例端口 = base + N：vite=5173+N / cdp=9333+N / api=23333+N）
$env:EUREKA_SPECTRUM_OFFSET='N'
python d:\eureka_agent\start_dev.py          # 默认即不清场；--no-kill 已废弃
```

- **共享模型（浅隔离）**：核（默认 Prokaryon 23336；legacy opencode 4096 段）/桥（8770）全机共享——后续实例检测已健康桥后 **attach 复用**（默认并行态，AGENTS §4.15）；数据面落 `test_reports/instances/dev-N/`。
- **对照：自迭代（SI 全隔离 · 完整两套）**：端口整偏移 +20000、**独占**核/桥（24096 / 28770 段）、四 XDG 根 + 账本 + 治理锚点全部 per-instance（`.eureka-self-iteration/self-iteration-N/`）。
- **领用登记（防撞号）**：拉起前在 `test_reports/instances/OFFSET_REGISTRY.md` 登记（append 领用/释放行）；避开 f17 保留段（offset 1~10）与近期已用槽。登记表 = 计划面；运行期事实面 = `test_reports/runtime_ports_<tag>.json` + 实际监听 owner（冲突以事实面为准）。

### 手工分步（排障/脚本不可用时）

```powershell
# 第 1 步：dev（Cherry 主进程 + API Server + 渲染层，一个命令）
# 在 cherry-studio-v1.9 目录下执行（注意用 npm.cmd，不要用 npm）
cd d:\eureka_agent\cherry-studio-v1.9
npm.cmd run dev
```

```powershell
# 第 2 步：U0 桥接（8770）——必须启动，否则历史会话全部拉不到（GetHistory 经 8770）
# 另开一个终端执行（PYTHONPATH 必须指向 modules/，原因见 §四）
$env:PYTHONPATH = 'd:\eureka_agent\modules'
cd d:\eureka_agent\modules\模块0_核适配层
python -m 模块0_核适配层.u0_http_bridge
```

启动后会自动：
1. 生成 OpenAPI spec（`generate:openapi`）
2. 编译并启动 Electron 主进程（内嵌 API Server，端口动态——默认/持久值 23333，被占顺延 +1）
3. 拉起渲染层 dev server（端口 5173）

然后**在 Cherry GUI 里点「Eureka Agent」**，内核（4096）会自动就绪。

### 环境注意：agent/自动化终端启动

- **人类桌面终端**：直接执行上面的 `npm.cmd run dev` 即可，无额外步骤。
- **agent/自动化终端（如 TraeAI 沙箱）**：直接执行 `npm.cmd run dev` 可能报 `node.exe 拒绝访问`——即使已按 §三 清空残留进程仍如此（属环境对 node.exe 进程创建的限制，与锁进程无关）。已验证的代理方式（等价于 `npm.cmd run dev`，全链路 node → npm-cli.js → electron）：

```powershell
# 方案一（推荐，复用启动脚本，日志在 %TEMP%\eureka_dev.log）
python C:\Users\jopsa\AppData\Local\Temp\eureka_launch_dev.py

# 方案二（脚本被清空时，内联等价命令，阻塞运行）
python -c "import subprocess; subprocess.run([r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe',r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node_modules\npm\bin\npm-cli.js','run','dev'],cwd=r'd:\eureka_agent\cherry-studio-v1.9')"
```

> ⚠️ 若 dev 由 python 代理拉起，按 §三 重启时「本实例 vite 口 owner 树终止」可杀 Electron/API Server，但 python→node 父链可能残留——重启前按**本实例树/端口**复查残留再启动（**不得**按名全清 `node/electron`（含 legacy `opencode`）——多开下会误杀他路实例与共享核，见 §三 纪律）。

#### 已知坑：`PYTHONUTF8=1` 致启动器崩溃（2026-10-04 记录并已修复）

- **现象**：agent / 自动化终端（如 TraeAI 沙箱）注入了 `PYTHONUTF8=1`（+ `PYTHONIOENCODING=utf-8`），执行 `python start_dev.py` 时在 dev 拉起后立即崩溃、退出码 1，报 `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xbb ...`，紧随 `port_owner` 的 `AttributeError: 'NoneType' object has no attribute 'splitlines'`。
- **根因**：该变量把 Python 抬入 UTF-8 模式，`subprocess.run(['netstat','-ano'], text=True)` 按 utf-8 解码中文版 Windows 的 **GBK** netstat 输出 → 子进程 stdout 读取失败置 `None` → `port_owner` 二次崩溃。**只对注入了该变量的终端复现，桌面终端不受影响**。
- **已修复（2026-10-04）**：`start_dev.py` 的 netstat 调用显式补 `encoding='utf-8', errors='replace'`（解析只需 ASCII 记号，GBK 部分被 replace 不影响）。变更档 = `.trae/documents/20261004_模块0_start_dev编码兼容修复.md`。修复后 agent 终端**无需**再回退环境变量。
- **若在自建 / 旧版启动脚本中遇到同类 `UnicodeDecodeError`**：根因即此——给该子进程调用补 `encoding='utf-8', errors='replace'`（根治），或临时 `$env:PYTHONUTF8='0'` 后再启动（绕过）。**面向"任何终端都能跑"的启动脚本，子进程文本解码一律显式指定 encoding + errors，不得依赖 locale / `PYTHONUTF8` 的隐式取值。**

## 三、重启（最短路径，2026-10-08 M2 重写）

> 重启 = 杀**本实例**进程树 + 重新执行启动命令。**清场纪律（承 AGENTS §4.15 N-A）**：
> 1. 只按 **本实例 PID 树 / 本实例端口 owner / 本实例 offset 域** 定位清场；
> 2. **禁止按进程名全局终止**（`Get-Process node,electron,opencode | Stop-Process`、`taskkill /IM node.exe` 等）——会连带杀死**共享核**（agent 宿主 + 全部支线会话）、**共享桥**与他路实例；
> 3. **共享面（核：默认 Prokaryon 23336 / legacy opencode 4096 段；桥 8770）的重启或替换 = 影响全部支线** ⇒ 必须先走跨线协同通告（`cross-branch-coordination`，AGENTS §4.15），不得单方执行；核的重启仅人类经 Cherry GUI / 手动；
> 4. 基线（dev-default）重启的 5173 树终止会**连带本树上的核子进程**（核宿主随基线树）——有他路 attach 时先通告；无他路时直接重启（核随后由 GUI/编排拉起）。

```powershell
# 基线（dev-default）重启：按本实例 vite 口 owner 整树终止（本树含 Electron/API Server/核子进程）
$p = Get-NetTCPConnection -State Listen -LocalPort 5173 -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty OwningProcess
if ($p) { taskkill /PID $p /T /F }

# 多开 / SI 实例：换成该实例的 vite 口（base+N / base+20000），或按 runtime_ports_<tag>.json / start_dev_<tag>.log
# 定位本树 PID 后，同样 /T 树终止：
#   $p = Get-NetTCPConnection -State Listen -LocalPort <本实例 vite 口> ... ; taskkill /PID $p /T /F

# 独占桥（仅 SI 实例的 base+20000 桥；基线/浅隔离的 8770 为共享桥——不在此列，需协同）：
$b = Get-NetTCPConnection -State Listen -LocalPort <本实例桥口> -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty OwningProcess
if ($b) { taskkill /PID $b /F }

# 重新启动（见 §二；推荐 `python start_dev.py`——其清场已按本实例端口收窄）
python d:\eureka_agent\start_dev.py
```

**注意**：
- 若残留 node 进程锁住 `node.exe`，`npm run dev` 会报「拒绝访问」——先按**本实例树**清场（上法）再启动；**不得**用按名全清（多开会误杀他路）。
- 若 `npm`（不是 `npm.cmd`）报错，改用 `npm.cmd`。
- 修订前原文（含危险指引）保真留档 → 本文件文末「修订记录（2026-10-08，F21 M2 批）」。

## 四、U0 桥接（8770）与核手动控制

### 桥接（8770）

桥接是 Cherry 主进程与核（默认 Prokaryon）之间的治理消费者 + 消息中转层。**它是启动链路的必备环节（§二 第 2 步），不是排查可选件**——不启动则历史会话拉取（GetHistory）与治理功能全部失效。

```powershell
# 健康检查（无副作用；2026-10-08 M2 修订：原 checkpoint 探针有写副作用）
curl.exe -s -m 3 http://127.0.0.1:8770/healthz

# 治理 checkpoint 探针（注意：有写副作用——写 <锚点目录>/<ref>.json + 落治理账；仅演练治理写链时用）
# curl.exe -s -m 3 "http://127.0.0.1:8770/api/governance/checkpoint?ref=health_check"

# 正确启动方式（PYTHONPATH 必须指向 modules/，否则治理消费者初始化失败：
# ModuleNotFoundError: No module named '模块2_状态投影引擎'）
$env:PYTHONPATH = 'd:\eureka_agent\modules'
python -m 模块0_核适配层.u0_http_bridge
```

> ⚠️ **不要直接运行 .py 文件**（`python modules/模块0_核适配层/u0_http_bridge.py`）——
> 相对导入会失败；也**不要省略 PYTHONPATH**（`python -m modules.模块0_核适配层.u0_http_bridge` 从工程根目录启动）——
> 模块2/模块3 等兄弟模块不可见，治理消费者初始化静默失败（日志仅在终端可见，HTTP 接口返回 `治理消费者未就绪`）。

### 默认 Prokaryon 核（23336）

正常由 `start_dev.py` 自起/复用（§二「默认新核（prokaryon）」），排查时：

```powershell
# 健康检查
curl.exe -s -m 3 http://127.0.0.1:23336/healthz

# 日志 / 侧车（pid / port / truth_db；精确清理按侧车 PID，禁按名/按端口模糊杀）
Get-ChildItem d:\eureka_agent\test_reports\logs\prokaryon_kernel_*.json | Sort-Object LastWriteTime -Descending | Select-Object -First 1
```

### legacy opencode 核（canonical 4096；仅 --kernel-backend opencode）

**f36 D15 起正常情况由 kernel guardian 托管**（§二「legacy 旧核」），不要手动再拉一个核（会形成第二核）。排查时：

```powershell
# 健康检查（canonical；若 guardian 已回退，实际口以 lease 为准）
curl.exe -s -m 3 http://127.0.0.1:4096/api/health

# 租约（唯一权威；消费方都读它）
Get-Content d:\eureka_agent\modules\模块0_核适配层\data\logs\kernel_instance.json

# guardian 只读状态
python -m 模块0_核适配层.u0_kernel_standalone --status

# 手动拉起核（仅 guardian 缺席时的应急；恢复后应停手并交回 guardian）
& "d:\eureka_agent\opencode\packages\opencode\dist\opencode-windows-x64\bin\opencode.exe" serve --port 4096
```

## 五、验证入口

| 项 | 路径 |
|---|---|
| dev 端口 | 5173（Vite）/ API Server（**动态**，当前 23333；见下方说明）/ 23336（默认 Prokaryon 核；legacy opencode = 4096）/ 8770（U0 桥接）/ 9333（CDP 调试，dev-only） |
| prokaryon 新核（默认，2026-11-17） | 23336（`EUREKA_PROKARYON_PORT` 可覆盖）；健康 `GET /healthz` 200；日志/侧车 `test_reports/logs/prokaryon_kernel_<tag>.{log,json}` |
| 多开 / SI 实例端口与落点 | base+N / base+20000 偏移；以 `test_reports/runtime_ports_<tag>.json`（如 `runtime_ports_dev-300.json`）+ 实例目录（`test_reports/instances/<tag>/` 或 `.eureka-self-iteration/<tag>/`）为准（2026-10-08 M2 补登） |
| Cherry 主进程日志 | `%APPDATA%\cherrystudioDev\logs\app.YYYY-MM-DD.log`（offset/SI 实例的 userData 在实例目录，日志随之） |
| Cherry agents.db | `%APPDATA%\cherrystudioDev\Data\agents.db` |
| Prokaryon 数据（默认真相源） | `modules/模块i_EurekaProkaryon/data/truth_eureka.db`（`EUREKA_TRUTH_DB` 可覆盖） |
| legacy opencode 数据（legacy 真相源） | `%USERPROFILE%\.local\share\opencode\opencode-dev.db`（**SI 实例例外**：DB 在 `.eureka-self-iteration/<tag>/opencode-data/opencode/opencode-dev.db`） |

> **API Server 端口说明（2026-09-30 E34 全面校正，取代 2026-09-20 版「23334 刻意配置」表述）**：API Server 端口是**动态值**——配置默认 23333（cherry 原生 `API_SERVER_DEFAULTS.PORT`），实际取 store/disk-cache（`userData/api-server-config-cache.json`）持久值，**被占自动顺延 +1（上限 +20，顺延仅同步本实例运行时，不写穿持久配置）**。历史沿革：2026-08-07 端口鲁棒性改造时正式版 Cherry 占 23333，dev 顺延 23334 且被旧逻辑写穿持久化，此后文档长期把 23334 当「刻意配置」——2026-09-24 起 disk-cache 实值已回到 23333（OB-10），近 10 次启动全部实际监听 23333，而 `start_dev.py` 硬探 23334 连续 13 次超时（每次 +190s 白等，OB-27 外部视角失真的直接来源）。**真实端口以三源为准**：主进程日志 `API server started {port}` 行 / 黑盒导出包 N5 `apiPort`（= `server.address()` 真实绑定值）/ `Get-NetTCPConnection` 端口 owner 对账。多开（独立 userData 第二实例）语义：A 占配置口则 B 顺延 +1，两侧导出包各自如实；变更文档 = `.trae/documents/20260930_模块0_E34端口分叉与多开鲁棒性.md`。**【2026-10-05 补登对齐】**：端口权威已上移为**单一真相源** = `cherry-studio-v1.9/src/main/apiServer/port_spectrum.json`（**E59** 端口谱集中化与可偏移，含核 4096 / 桥 8770）+ `runtime_ports.json`；**多开（浅隔离，E60）** 与 **自迭代模式（深隔离，E61 = `start_dev.py --self-iteration`）** 见 `.trae/documents/20261002_模块0_{端口谱集中化与可偏移E59,多开浅隔离与自迭代模式E60E61}.md`。原 E34 表述保留为历史沿革。原「Redux store 未就绪 → fallback」竞态修复（F1，2026-09-20）仍有效：store 未就绪时读 disk-cache，就绪后经 `reevaluateStartupIfFallback()` 自愈重评估（E34 起漂移判定用配置期望口，多开顺延不误触发）。

## 六、数据持久化边界（重启不丢）

- **默认对话真相源 = Prokaryon truth DB**（`modules/模块i_EurekaProkaryon/data/truth_eureka.db`；`EUREKA_TRUTH_DB` 可覆盖）——重启、删 Cherry 库都不影响模型上下文。
- **legacy 真相源 = opencode 的 sqlite**（`opencode-dev.db`，仅 `--kernel-backend opencode` / `--legacy-kernel`）。
- Cherry 侧只存 `sessions.agent_session_id` 指针（Cherry 会话 ↔ 核会话映射），**不存消息副本**。
- GUI 历史显示：进入会话时从当前核拉取（GetHistory）。

> 修订：2026-08-08 建立（随二次存储改造验收）；2026-08-11 补「环境注意：agent/自动化终端启动」（实测 node.exe 拒绝访问成因 + python 代理方式）；**2026-09-20 对齐 r10 实机验证**：① §一/§二 补 U0 桥接为启动必备环节（原 §二 漏写桥接 → 按文档启动历史会话必空；原 §四「仅排查用」定性错误已纠正）；② §三 重启补桥接处置；③ §五 补 23334 刻意配置缘由 + API Server 端口竞态登记；④ §七 CDP 9222 → 9333（保留段静默失败归因）。依据 = `.trae/documents/20260919_模块0_dev调试端口CDP不可用归因.md` + r10 重启实证（`test_reports/dev_20260919_r10.log`）。**2026-09-20 晚（dev 启动提速支线，人类授权）**：§二 置顶一键启动 `start_dev.py`（F6）；§五 端口竞态登记 → 已修复（F1）；同轮构建层提速 F2（主进程 dev sourcemap 关闭，49MB map 不再写盘）+ F5（openapi mtime 缓存）；F3（vite warmup）A/B 实测劣化已否决回退。依据 = `.trae/documents/20260920_模块0_{dev启动Redux竞态修复,dev构建层提速,dev一键启动脚本}.md` + 三轮冷启动实测（`test_reports/start_dev_latest.log`）。

## 七、dev 下的已知插桩与预期噪声（2026-09-14 补）

排查/防护插桩均在 **dev-only** 门控内，生产不生效；看到下列输出属**预期**，不是故障：

| 现象 | 说明 | 落点 / 回退 |
|---|---|---|
| 渲染层控制台周期性出现 `[oom-guard] cleared N measures (heap X MB; trigger=…)` | **有界缓冲守卫**在按标定阈值清理 React 19 dev 的性能埋点条目（防 `performance.measure` 无界累积导致渲染进程 OOM）。**它只在超过阈值时打印**，频率高表示面板渲染很热 | [devMeasureGuard.ts](file:///d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/devMeasureGuard.ts)；删文件 + `entryPoint.tsx` 两行即回退 |
| `http://127.0.0.1:9333` 可访问（CDP） | dev 排查用的调试端口。**2026-09-20 起由 9222 改为 9333**——9222 落在 Windows TCP 保留端口段（当时为 9193-9292，`netsh int ipv4 show excludedportrange protocol=tcp` 可查），绑定 `WinError 10013` **静默失败**（无任何报错，CDP 从未 LISTENING）。⚠️ 保留段随系统重启变化：若重启后 9333 不可绑，换端口并同步 `test_reports/f9_t8_dom_probe.py` 的 `CDP_BASE` 与 `oom_watch_20260913/cdp_snapshot.py` | [main/index.ts](file:///d:/eureka_agent/cherry-studio-v1.9/src/main/index.ts) `isDev` 门控块；整块删除即回退 |
| 渲染进程内存采样脚本 `test_reports/oom_watch_20260914/proc_mem_sampler.py`（角色分列 CSV） | 排查资产，**非必需**；常驻时每秒写一行（1s 粒度），会构成约 1 次/秒的 fs 事件 | 不启动即无影响；启动后 Ctrl+C 停止 |

> 背景与红绿对照证据：`.trae/documents/20260914_模块0_OOM消融测量方法修复.md`（根因 = React 19 dev 埋点无界累积，仅展开 IDE 面板即可复现 OOM）。

> ⚠️ **模块8 资产改动纪律（2026-09-14 实测教训）**：cherry 经 alias `'@ide-panel' → modules/模块8_IDE协同面/dist/index.js` 消费模块8（**单测同径**）。改模块8 **src 后必须 `pnpm build`** 才生效——只改 src 不重建，运行时与测试都不会有变化（上一轮「组件消融」即因此全部成为 no-op）。

> **修订记录（2026-10-08，F21 M2 批）**：① §二「端口谱与多开 / 自迭代」段 SI 入口表述修订——`--self-iteration` 与 env `EUREKA_SELF_ITERATION=1` 判据统一（env-only 亦走完整 SI；修复前为半隔离混合态）；② §二 新增「多开（浅隔离）实例：offset 领用」小节（offset 用法 + `OFFSET_REGISTRY.md` 指针 + 浅隔离 vs SI 对照；依据 AGENTS §4.15）；③ §三 重写为「PID/offset 域精确清理」——原步骤含**危险指引**（按名全清会连带共享核/agent 宿主/他路实例，违反 AGENTS §4.15 N-A）；④ §四 健康检查改 `/healthz`（无副作用），原 checkpoint 探针降为注释并标注写副作用；⑤ §五 补多开/SI 端口与落点行；⑥ §二 桥守护段补 offset/SI 落点句、一键启动命令块补 `--scope=all` 警示。依据 = `test_reports/f21/r10/m1/startup_doc_audit.md` + `m1/self_iteration_isolation_audit.md`；变更档 = `.trae/documents/20261008_模块0_自迭代隔离补口与STARTUP多开指引.md`；改前快照 = `test_reports/f21/r10/m2/STARTUP.md.presnap`（SHA256 = `F591AF2644E3CA73CBA11588A2541C109D246A0A0D58BA86A39EB824A2101392`）。
>
> 修订前原文（保真留档，非静默删除）——
>
> §三 原文（2026-10-08 前）：
> ```
> 第 1 步：找到 5173 的监听进程并整树杀掉（Electron / 核 / API Server 一起停）
> $p = Get-NetTCPConnection -State Listen -LocalPort 5173 -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty OwningProcess
> if ($p) { taskkill /PID $p /T /F }
>
> 第 2 步：确认杀干净（无残留 node/electron 再继续，避免 node.exe 被锁导致启动失败）
> Get-Process node,electron,opencode -ErrorAction SilentlyContinue | Stop-Process -Force
>
> 第 2.5 步：U0 桥接（8770）如需一并重启——按端口定位再杀（不要盲杀全部 python）
> $b = Get-NetTCPConnection -State Listen -LocalPort 8770 -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty OwningProcess
> if ($b) { taskkill /PID $b /F }
>
> 第 3 步：重新启动（dev + 桥接两步，见 §二）
> cd d:\eureka_agent\cherry-studio-v1.9
> npm.cmd run dev
> ```
> （危险点：第 2 步按名清 `node,electron,opencode` 会连带共享核/他路实例；2026-10-08 M1 审计 + AGENTS §4.15 N-A 判定为过时危险指引。）
>
> §四 健康检查原文（2026-10-08 前）：
> ```
> curl.exe -s -m 3 http://127.0.0.1:8770/api/governance/checkpoint?ref=health_check
> ```
> （写副作用：落锚点文件 + 落治理账；无副作用体检改用 `/healthz`。）
