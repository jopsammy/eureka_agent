---
timestamp: "2026-12-08 14:12:00"
issue_id: "模块0-20261208-01"
status: "已完成"
related_files:
  - "D:/eureka_agent/kill_eureka_dev.py"
  - "D:/eureka_agent/kill_eureka_dev.bat"
  - "D:/eureka_agent/test_reports/kill_eureka_dev/run_20261208_141020/snapshot_livestack.py"
  - "D:/eureka_agent/test_reports/kill_eureka_dev/run_20261208_141020/sandbox_harness.py"
  - "D:/eureka_agent/test_reports/kill_eureka_dev/run_20261208_141020/"
affected_modules: ["模块0"]
---

# 增强 kill_eureka_dev 清理脚本（性能 + 完整性 + 抑制误杀）

## 第一章：问题分析

### 问题现象

`kill_eureka_dev.py` 用于一键清理 dev 环境的 eureka 相关进程。实测存在两类问题：

1. **性能慢（热点在进程枚举）**：`--dry-run --json` 端到端实测中位 **5718.9 ms**（本机，miniconda Python 3.13 + psutil 7.2.2；主线程参考基线 7394 ms，同一量级）。
   - 进一步分解：`psutil.process_iter(['pid','name'])` 仅 **~9 ms**，但 `psutil.process_iter(['pid','ppid','name'])` 骤增到 **~3686 ms**，带 `exe`+`cmdline` 全量枚举 **~5590 ms**；`targeted Process(pid).ppid()` 全量 **~4229 ms**（≈13.6ms/进程）。
   - 结论：**Windows 上 `ppid`/`exe`/`cmdline` 的逐进程获取极贵**（不是 netstat，netstat 仅 ~52 ms）。原先每轮对全部 ~300 进程取 `exe`+`cmdline` 是绝对大头。
2. **完整性与误杀**：
   - HSG 的 `模块13_Homura-s-gun锚点契约\ui\serve.py`（端口 8779）仅有端口命中（`reason=port:8779`），路径不含任何 MARKER → 若端口未及时绑定则漏杀。
   - 误杀根因：一个测试 harness 的 `powershell.exe`（cmdline 里 `cd` 到 `模块i_EurekaProkaryon\session`）被当作 seed（命中 `模块i_eurekaprokaryon`），再经 `expand_subtree` + `taskkill /T` 把其 **pytest 子进程、conhost** 一起判成 eureka → 误杀无关测试。
   - 成功判据用同一套弱匹配，可能「假干净」；且原 `clean` 要求所有 `EUREKA_PORTS` 无任何监听（非 eureka 进程占用也会误判未清理）。

### 影响范围

- `kill_eureka_dev.py`（核心逻辑）与 `kill_eureka_dev.bat`（薄包装）。
- 使用场景：dev 环境收尾/重启前清理；慢与误杀直接影响开发效率与误伤他路共享面（AGENTS §4.15）。

### 根因分析

1. 枚举策略对全部进程取昂贵属性（`ppid`/`exe`/`cmdline`）。
2. 识别仅靠「cmdline 是否含 MARKER 子串」，未区分**解释器/启动器**与 **shell/包装器**；shell（cmd/powershell/pwsh/conhost/WindowsTerminal）cmdline 中出现 eureka 路径即被当 seed。
3. 子树扩展与 `taskkill /T` 无 shell 过滤，导致从 shell seed 连带拖杀 pytest/conhost。
4. 路径型特征（本仓 `modules/模块*`、`start_dev.py`、`模块13 ui/serve.py`）未纳入主判据。

## 第二章：修复方案

### 方案描述

**A. 枚举（性能）**：改用**单次 WMI/CIM 查询** `Get-CimInstance Win32_Process`（一次取回 pid/ppid/name/exe/cmdline），实测 **~840–1030 ms**，一次到位得到完整父子树；psutil 全量枚举作为 powershell 不可用时的回退。
- 为何不用「psutil 两阶段」：原以为 `pid/ppid/name` 便宜，实测 `ppid` 才是热点（全量 ppid ~4.2s），两阶段反而绕不开逐进程 ppid；CIM 单查询同时拿到 ppid+cmdline，是更优的「一次便宜快照 + 窄处理」。
- 每轮仅一次 CIM + 一次 netstat，复用结果，不重复枚举/重复 netstat。
- PowerShell 中文会 mojibake（`模块0_核适配层`→乱码），故识别**只用 ASCII 令牌 + 本仓 ASCII 路径**（如 `u0_http_bridge`、`eureka_agent\modules`），使编码问题不影响判据。

**B. 精准识别（完整性）**：主判据 = 「解释器/启动器 + 本仓 eureka 路径/模块令牌」，端口仅作辅助。
- 解释器族（按 name 前缀）：`python*`、`node*`、`electron*`、`bun*`、`deno*`、`esbuild*`、`cherry*`。
- 路径型特征（由 `ROOT` 派生，随仓移动自适应）：`<ROOT>\modules`、`<ROOT>\start_dev.py`。
- 模块令牌（ASCII）：`u0_http_bridge`、`u0_kernel_standalone`、`u0_bridge_standalone`、`u0_hsg_standalone`、`u0_cui`、`kernel_guardian`、`bridge_guardian`、`b7_worker`、`aep.shard_worker`、`startup_ui`、`f34_eureka_guard`、`electron-vite`、`homura-s-gun`、`cherry-studio-v1.9`。
- cherry（electron 桌面基座）按 exe/cmd 含 `cherry-studio-v1.9` 识别。
- 归一化：小写 + `/`→`\`，兼容大小写与正反斜杠。

**C. 抑制误杀（安全）**：
- **shell/包装器永不作为 seed、也不进入杀集**：`cmd.exe`/`powershell.exe`/`pwsh.exe`/`conhost.exe`/`WindowsTerminal.exe`/`wt.exe`/`openconsole.exe`/`wsl*`/`bash.exe`/`git.exe`/`ssh.exe`/`winpty.exe`。
- 子树扩展时**跳过 shell 与受保护进程、不穿越**；仅从真 eureka 解释器/启动器种子出发；对确属 eureka 的子进程（解释器 / esbuild / cherry 子进程）保留纳入杀集的能力。
- **杀法改为逐 PID `taskkill /PID <pid> /F`（不再 `/T`）**：避免 `/T` 越过 shell 过滤连带拖杀；未识别的后代若携带 eureka 令牌会在下一轮自身成为 seed 被清掉。
- 测试哨兵排除：cmdline 含 `pytest` / `eureka_test_`（大小写归一）者永不作为候选（保护正在运行的测试）。

**D. 成功判据（可信）**：清理后以**同一套增强识别**复核；`clean = 无 eureka 候选 且 无被判为 eureka 的端口 owner`（非 eureka 进程占用 EUREKA_PORTS 不再阻断 clean，但仍在 `listening_ports` 报告中列出）。残留如实列出，不谎报。

**E. 沙箱专用硬开关（仅测试用）**：`--sandbox-only --sandbox-token <TOKEN>`——开启后**只可能杀 cmdline/exe 含该 TOKEN 的进程**（逐 PID 复核，缺失即跳过），且**强制跳过 graceful_stop**；逻辑上无法触达无 TOKEN 的 live 共享栈。默认关闭、无副作用。

**F. 轮询**：移除固定 `sleep(0.8)` 空等；每轮「扫描→杀→复核」，复核直接重扫（一次 CIM 已含等待时间），仅在杀后加极短 settle（~0.1s），保留 `--max-rounds`/`--timeout-s` 上限。

### 替代方案与否决理由

- 仅 psutil 两阶段（pid/name→子集→exe/cmdline/ppid）：`ppid` 全量仍慢，且拿不全父子树；否决为主路径，仅作回退。
- 纯端口识别：HSG 等路径型进程在端口未绑定时漏杀；否决为主判据（保留为辅助）。
- 保留 `taskkill /T`：会越过 shell 过滤连带拖杀；否决为默认杀法。

### 风险评估

- CIM 依赖 powershell：不可用时回退 psutil 全量（慢但可用），并如实报告。
- 排除 `pytest`/`eureka_test_` 属保守，可能漏杀「自带这些字样的真 dev 进程」（极罕见）；文档记为残余。
- 用 `--sandbox-only` 做功能验证，绝不裸跑非 dry-run 触碰 live 栈。

## 第三章：实现步骤

- [x] 1. 重写 `kill_eureka_dev.py` 枚举：`CreateToolhelp32Snapshot`（≈15ms 取全量 pid/ppid/name，完整父子树）+ 仅对解释器子集用 psutil 定向取 exe/cmdline（≈3ms）；CIM 单查询、psutil 全量作为回退。ROOT 派生路径令牌 + ASCII 模块令牌；解释器/shell 分类；增强 `is_eureka`。
- [x] 2. 重写候选计算：seed=增强识别命中；端口 owner 仅作辅助；子树扩展对已确认 eureka seed 的后代，**除 shell/受保护/测试哨兵外一律纳入杀集（恢复 `/T` 等价完整性）**，shell/harness/pytest 跳过且不穿越。
- [x] 3. 杀法改 `taskkill /PID /F`（去 `/T`）；主循环去固定 sleep、小 settle + 提前退出；复用单轮枚举与 netstat。
- [x] 4. 新增 `--sandbox-only` / `--sandbox-token`（硬 TOKEN 复核 + 跳过 graceful）；保留并兼容 `--dry-run/--json/--no-graceful/--max-rounds/--timeout-s` 与退出码 0/2。
- [x] 5. `.bat`：新增空参 usage 提示，参数仍透明透传 Python（逻辑全在 .py）。
- [x] 6. 安全测试（沙箱 + dry-run + 快照 diff + 静态 grep），证据落 `test_reports/kill_eureka_dev/run_20261208_141020/`。

## 第四章：预期效果

### 验证方式

- **A 计时**：改前/改后 `--dry-run --json` 各 3 次取中位；有 live 栈时改后目标 **< 1500 ms**。
- **B 沙箱功能**：合成假 eureka 进程全被杀、对照（普通 python / shell / shell 子进程）存活、pytest/shell/conhost 不牵连。
- **C 器械自检 + 未触碰共享面**：测试前/后各抓 live 栈 PID+端口快照，diff 为空。
- **D 静态**：grep 确认无 `taskkill /IM`、无按名 `Stop-Process -Name`、无按 name 直接杀。

### 回滚方案

- 保留改前 `kill_eureka_dev.py` 原文快照于证据目录（`kill_eureka_dev.py.before`）；如需回滚直接还原该文件。

## 第五章：实测结果（2026-12-08，run_20261208_141020）

> 全程遵守 §4.15：测试前/后 live 共享栈快照 diff 为空；未裸跑非 dry-run 触碰共享面；沙箱用唯一 TOKEN 硬隔离。

### A. 计时（`--dry-run --json`；补强后重测）

> 口径更正（复核意见）：早前「219ms / 定向取 cmdline ~3ms」为 favorable-window，**非代表值**；dry-run 成本随**解释器数**与机器负载增长，不得夸大。

| | 中位 | 说明 |
|---|---|---|
| 改前（baseline） | **5718.9 ms** | 全量 `process_iter` 取 exe+cmdline（~5.6s 热点） |
| 改后·本机当前负载（5 次） | **258.7 ms**（245.1–268.9） | toolhelp≈11ms + 定向 exe/cmdline（35 解释器时 ~1.8ms，随负载/数目增长） |
| 本机当前负载加速比 | **22.11×** | 目标 <1500ms → 达成 |
| 改后·独立复核重载实测 | **~1220 ms** | 复核方机器，~48 解释器/较重在跑；仍 <1500ms，加速比 ~4.69× |

- 真实机理：`psutil` 的 `ppid`/`exe`/`cmdline` 逐进程极贵（全量 ppid ~4.2s）→ 改用 **toolhelp 单快照取全量 pid/ppid/name（常数级 ~11–16ms）+ 仅解释器子集定向取 exe/cmdline**；后者成本**随解释器数线性增长**（本机 35 个时为数 ms，重载/大量解释器时可达数十 ms/个）；CIM（~840ms）与 psutil 全量为回退。
- 结论：本机常态与复核重载两种口径均 <1500ms；以复核重载口径（~1220ms）作**保守代表值**，不以 favorable-window 的 219ms 宣称。

### B. 完整性与误杀（安全沙箱 15/15 PASS，`SANDBOX_ALL_PASS=True`）

合成覆盖（均带唯一 TOKEN）：
- 期望被杀：6 个直命中假 eureka（hsg / 模块13 serve.py 路径 / electron-vite / b7_worker / f34_guard / u0_cui）；
  - **链 A（深度 2、非 eureka 中间层）**：`seed(解释器·eureka) → child(普通 python·非eureka) → grandchild(普通 python·非eureka)` —— child/grandchild 自身非 eureka，只能经子树被杀；
  - **链 B（非解释器后代）**：`seed(解释器·eureka) → wscript.exe(非解释器、非 shell)` —— 验证 `/T` 等价把非解释器后代纳入杀集；
  - S7：eureka seed 拉起 `cmd` 子壳。
- 期望存活：普通 python、pytest 哨兵 python、独立 cmd 壳、S7 的 cmd 子壳（shell，子树跳过）。

| 断言 | 结果 |
|---|---|
| dry-run 列出全部应杀目标（含链 A/B 后代） | PASS（missing=[]） |
| dry-run 排除全部对照 | PASS（leaked=[]） |
| dry-run 只含 TOKEN 命中者（未触 live） | PASS（foreign=[]） |
| 全部应杀目标被杀 | PASS（still_alive={}） |
| **链 A child（深度 1）被杀** | PASS（A_child_killed） |
| **链 A grandchild（深度 2）被杀** | PASS（A_grandchild_killed） |
| **链 B wscript（非解释器后代）被杀** | PASS（B_wscript_noninterp_killed） |
| 对照全存活 | PASS（wrongly_killed={}） |
| 脚本自报 clean | PASS（ok=True remaining=[]） |
| shell 未被牵连（C2/C3） | PASS（shells_not_dragged） |

- **必修 1 落地**：`expand_subtree` 对已确认 eureka seed 的后代，除 shell/受保护/测试哨兵外**一律纳入杀集**；shell/harness/pytest 仍被跳过且不穿越。
- **必修 2 落地**：链 A 证明深度≥2 后代被杀；链 B 证明「非解释器、非 shell」后代被纳入杀集。
- sandbox TOKEN 屏障保持严格：非解释器后代枚举时无 cmdline，改用**按需定向取单个进程 cmdline**复核 TOKEN（`_enrich_cmd`），不豁免 TOKEN。
- HSG `模块13...ui/serve.py` 由**仓库路径**命中（`reason=eureka`），不再仅靠 `port:8779`。
- 残留检查：测试后无任何 TOKEN 进程残留（`LINGERING_SANDBOX_PROCS: []`）。

### C. 未触碰 live 共享栈（器械自检）

- 两轮补强测试均做「harness 前/后」快照（端口 owner + 关键 PID 指纹）语义 diff，均 `identical: true, differences: []`（`live_diff2.json` / `live_diff3.json`）。
- 说明：补强期间另有外部真实测试在跑（会起/停 dev UI），live 端口 owner 集合在本批不同时刻自然变化；故判据严格限定为**每次 harness 前后同一时间窗内的 diff**——该窗口内 owner/指纹零变化，即证明本 harness 未触碰共享面。
- 沙箱以唯一随机 TOKEN 硬隔离 + `--sandbox-only` 逐 PID 复核，逻辑上不可能触达无 TOKEN 的 live 进程。

### D. 静态断言（`static_assertions.json`，ok=true）

- `has_IM=false`、`has_StopProcess=false`、`has_pkill=false`、`taskkill_pid_argv=true` —— 仅 `taskkill /PID <pid> /F`，无按名杀。

### 残余 / 未闭合（补强后登记）

- **非解释器后代现已纳入杀集**（`/T` 等价）：已确认 eureka seed 的非 shell/受保护/哨兵后代均会清；shell/harness/pytest 永不作为 seed、子树中跳过且不穿越，从而不连带误杀测试。
- 诚实边界（存量，非本次可完全消除）：
  - **ppid 链已断的孤儿**：父进程先死被 reparent 的 eureka 后代，若自身无 eureka 特征、且不再是任何 seed 后代，可能漏杀（下一轮其 cmdline 若带特征会作为新 seed 捕获）。
  - **非解释器、无特征、且非任何 seed 后代**的进程：无特征即无法归属 eureka，不识别。
  - 识别以解释器 name 前缀为准（python*/node*/electron*/bun*/deno*/esbuild*/cherry*）；重命名解释器且不监听 EUREKA_PORTS 可能漏识别（CIM/psutil 回退同口径）。
  - 排除 `pytest`/`eureka_test_` 属保守，可能漏杀 cmdline 自带这些字样的真 dev 进程（极罕见）。
  - 非 eureka 进程占用 EUREKA_PORTS 不再阻断 clean（更符合语义，仅在 `listening_ports` 报告）。
- 未在真实「非 dry-run、无 sandbox」下跑清理（避免触碰 live 栈）；首次真实使用由人类择窗执行并复核。本变更以沙箱 + 快照 diff 作为等价正确性证据。

## 第六章：硬化轮（graceful 默认关 + taskkill 失败可见 + 有界轮询）

> 触发：用户用**默认参数**跑 `kill_eureka_dev.bat` 报“未完全清理干净”，残留 7 个 eureka 进程且 PID 与运行前完全一致（= 根本没被杀，不是重生）。

### 6.1 根因（本轮）

1. **唯一已知差异 = `graceful_stop()` 默认开启**：默认跑先 `python start_dev.py --stop`，而该路径在处理“孤儿栈”（launcher 20236/23020 已死）时未生效/无助于精确清理，却成为与 `--no-graceful` 的关键差异项。
2. **`taskkill` 静默失败**：旧 `taskkill()` 直接 `_run(...)` 且**丢弃返回码**——任何一次 taskkill 失败（rc!=0）都被吞掉，随后该进程在复核里仍存活，被当作“残留”而**看不到为什么没杀掉**。
3. 主线程实测佐证：`taskkill /PID 19084 /F` 直接 rc=0 成功、OpenProcess(PROCESS_TERMINATE) 全 OK——**不是权限问题**；`--no-graceful` 实跑 `ok:true / remaining_procs:[] / listening_ports:[]`，3 轮 3.35s 清干净整栈（含 guardian 期间 kernel 3276→5192 重生，多轮已收敛）。

### 6.2 硬化（A–D）

- **A. graceful 默认关闭、opt-in**：新增 `--graceful` 才执行 `start_dev.py --stop`；默认不跑；`--no-graceful` 保留为兼容占位（=默认，无副作用）；`--dry-run`/`--sandbox-only` 永不触发 graceful。帮助文本同步。
- **B. `taskkill` 硬化（`kill_pid`）**：捕获 `rc/stdout/stderr`；`rc!=0` 时回退 `psutil.Process(pid).kill()`，再不行 `terminate()`；返回 `{pid, taskkill_rc, taskkill_stderr, fallback, success}`——**绝不静默吞失败**。
- **C. 有界轮询复核（`_poll_gone`）**：把固定 `sleep(0.1)` 换成小步轮询（~60ms step，上限 ~1.6s / 受整体 `--timeout-s` 约束），直到本轮候选 PID 全部消失——捕获 teardown / guardian 重生，不无限等；重生者以新 PID 在下一轮被重新识别并清掉。
- **D. 结果可见性**：`--json`/文本均输出 `kill_failures`（pid + taskkill_rc + stderr 摘要 + fallback）；每个残留项附 `last_kill`（上轮 taskkill/回退结果），`cleaned = not final` 不变，但“为何没杀掉”可见。

### 6.3 本轮证据（run_20261208_141020）

- **带重生者合成栈**（`respawn_harness.py`，`RESPAWN_ALL_PASS=True`，11 断言全 PASS）：假 guardian（含 `kernel_guardian`）循环重生假 kernel；先自证重生（K1=32696 → 主动杀 → K2=32276 重生）；ran `--sandbox-token` 后断言 **ok=True / remaining=[] / kill_failures=[] / rounds=2 / guardian 及全部（含重生）kernel + bridge + hsg 全死 / 无 TOKEN 残留 / 普通 python 对照存活**。
- **既有功能/误杀回归**（`sandbox_harness.py`，`SANDBOX_ALL_PASS=True`，15 断言全 PASS）：链 A 深度2、链 B 非解释器 `wscript`、对照存活、shell 未牵连，全部仍绿。
- **graceful 门控 + 失败可见性**（`test_graceful_and_failure.py`，`GRACEFUL_FAILURE_ALL_PASS=True`，10 断言全 PASS）：
  - 默认运行 **不调用** `graceful_stop`（calls=0，report `graceful=false`）；`--graceful` 才调用（calls=1，`graceful=true`）——in-process 单测，无真实 OS 杀/无真实 `start_dev` 调用。
  - 对**不存在/已退出 PID** 走真实 `kill_pid`：`taskkill_rc=128` 且 stderr 被记录（非静默）。
  - 把 kill 桩成失败时：report 含 `kill_failures`（pid+rc+stderr+fallback），残留项含 `last_kill`（why-not-killed 可见），`ok=false`。
- **计时（补强后，5 次）**：dry-run 中位 **210.0ms**（204.9–214.2，当前 live 栈 23 候选），**27.23×**；复核重载口径 ~1220ms（~4.69×）；均 **<1500ms**（成本随解释器数增长）。
- **live 未触碰**：本轮 harness 前后快照（`snapshot_pretest4`↔`snapshot_posttest4`）`identical:true, differences:[]`；全程仅 `--dry-run` 与 `--sandbox-only+token`，绝不裸杀。
- **说明**：本轮验证期间外部另起了一套真实 dev 栈（start_dev 30460 / kernel 30096 / server 28368 / bridge 22880 / hsg 24880 / electron 29020 等，`would_kill≈23`，均 python/node/electron，**无 shell**）；dry-run 如实列出、未杀；沙箱以唯一 TOKEN 硬隔离，未触及其一。

### 6.4 残余（本轮补充）

- 死亡 PID 的 taskkill rc!=0 属“目标已消失”，会记录 rc/stderr，但因已死亡 `success=true`（不计入 kill_failures）——这是“失败可见但不误报残留”的正确口径。
- guardian 重生导致的额外轮次受 `--max-rounds/--timeout-s` 有界约束；极端高频重生可能需较大轮数，但不会无限等待。
- 其余存量残余同 §五“残余 / 未闭合”。

