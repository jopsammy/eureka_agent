# f42 E1/E5 修复证据 · VERDICT（叶级双缺陷单闭合）

> 角色：f42 cherry 修叶（叶级）。日期：2026-11-26。**不宣称 FC 闭合**（GUI 端到端复测归另一支线）。
> 授权：人类 2026-11-26 追加授权第 8 文件 `ProtocolClient.ts`；E5 修法形态确认 = 新开独立控制台窗口。
> 写面（累计 8 文件，本轮实改 2 个）：`ProtocolClient.ts`（E1）+ `EurekaTuiLauncher.ts`（E5）。

## 〇、s0401 写前闸门

| 目标 | 场景归类 | 判定 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/ProtocolClient.ts`（第 8 文件） | f42 受控定向写面（U 组；人类 2026-11-26 追加授权）→ 先登记后写 | **ALLOWED**（路径逐文件命中；非 public/·rules/·入口·破坏性） |
| `cherry-studio-v1.9/src/main/services/EurekaTuiLauncher.ts` | f42 受控定向写面（U 组） | **ALLOWED** |
| `cherry-write-surface.md` / 变更档 `20261126_...md` | 工程交接锚点（append-only） | **ALLOWED**（rules-6 frontmatter） |
| `test_reports/f42/**` | 证据域 | **ALLOWED** |

## 一、E1（深链注册被无条件覆盖）

**修法**：`ProtocolClient.ts` 抽纯函数 `resolveProtocolClientPlan({defaultApp,argv,execPath})` →
`{shouldRegister, execPath, args}`。dev 且 `argv.length≥2` → 带 `execPath+[argv[1]]`；dev argv 不足 → 不注册；
packaged（`!defaultApp`）→ 单参注册（`execPath=null`）。`registerProtocolClient` 按 plan 分派，
**第二次单参注册只在 packaged 分支**（消除无条件覆盖）。**不改** `handleProtocolUrl`（mcp/providers/兜底 `protocol-data` 全保留）、**不改** scheme `eurekaagent`。

**位置**：`ProtocolClient.ts:17-66`（`resolveProtocolClientPlan` :37-59、`registerProtocolClient` :61-72）。
diff：`E1E5_E1_protocolclient.diff`。

**两分支单测**（`protocolClient.f42.test.ts`，7 tests）：
- pure：dev→execPath+[appPath]；dev argv 不足→不注册；packaged(false)→单参；packaged(undefined)→单参。
- wiring：dev 只注册 **1 次**且为 `(scheme, execPath, [argv[1]])`（断言无「仅 scheme」的无参调用）；packaged 只单参 1 次；dev argv 不足不注册。

**红先证**：`red/counterfactual.red.test.ts` 的 E1 反事实断言旧双注册 `toHaveBeenCalledTimes(2)` →
实测 **「expected 2 times, but got 1 times」= 红**（证明修复生效、非恒真）。

## 二、E5（TUI 无控制台致 raw-mode 失败）

**采用方案 1（首选，实测可行）**：`detached:false + windowsHide:false + stdio:'ignore'`。
未使用方案 2（`cmd start` + WMI 反查）/ 方案 3（BLOCKED），因方案 1 实测已满足全部判据。
**pid 获取** = `child.pid`（直接，无 WMI 反查；清理按该精确 pid，禁按名）。
preview 一致性：`preview().args` 与 `spawn()` 同由 `buildTuiArgs()` 产出；新增单测 ⑤ 断言 `preview.args===spawn.args`。

**机制核实（只读）**：crossterm 0.29.0 `enable_raw_mode`（`terminal/sys/windows.rs:32`）与 event poll
（`event/sys/windows/poll.rs:44`）均用 `Handle::current_in_handle()` = CreateFileW("CONIN$")，**不依赖 stdin**；
故 `stdio:'ignore'` 无碍，唯一前提 = 进程已附加控制台；`detached:true`(DETACHED_PROCESS) 剥夺之。

**实测证据**（`E1E5_E5_spawn.json`，探针自 `DETACHED_PROCESS` 拉起 = 无控制台父，复现 Electron GUI 主进程；
`probe_getconsolewindow=0` / `probe_has_console=false` 证前提成立）：

| 跑 | 选项 | 结果 |
|---|---|---|
| **NEW**（detached:false, stdio ignore） | launcher 等价 | **alive_at_6s=true**；listen_port=8865；`surface.state.payload={attached:true, mode:"spawned", surface_mode:"spawned"}` |
| **OLD**（detached:true=DETACHED_PROCESS） | 缺陷复现 | **died_within_6s=true，exit_code=1**；stderr=`eureka-tui error: enable_raw_mode: 句柄无效。 (os error 6)` |
| **NEW_PIPE**（detached:false, 捕获 stdio） | 输出取证 | **alive_at_5s=true**；stdout 为完整 TUI 渲染（alt-screen + `SPAWNED · 无裁决通道（裁决请到 root 面）` 横幅）；stderr 空；`has_raw_mode_error=false` |

**红先证**：OLD 分支实测死于 `enable_raw_mode ... os error 6`（= 旧 detached 行为），NEW 分支存活 → 修复前后差异经真实二进制证实；
单测层另有反事实「spawn opts.detached===true → must fail」（实测红）。

**清理**：探针按精确 pid terminate/kill；复核 pids {27336,22448,7096,5920} 均 `pid_exists=False`，端口 8841/8865 无残留 LISTEN。

## 三、构建结果（offset 11）

- 命令：`node electron-vite.js build`，env `EUREKA_SPECTRUM_OFFSET=11`，`creationflags=CREATE_NO_WINDOW`，deadline 300s（runner：`run_build_11.py`）。
- 结果：**rc=0，14.6s**（`build_11.log`）。
- out：`cherry-studio-v1.9/out-offset-11/main/index.js`，mtime **2026-11-26 12:28:08**，size 26675311（旧 26711492，已变）。
- 新符号命中（`E1E5_build_check.txt`）：`resolveProtocolClientPlan` ⇒ 2；`detached: false` ⇒ 2（其中 TUI spawn 块 @~528475 为 `{cwd,env,windowsHide:false,detached:false,stdio:'ignore'}`）；`windowsHide:false` ⇒ 1；`--surface-parent` ⇒ 1。
- E1 构建上下文：`if (!plan.shouldRegister) return; if (plan.execPath !== null) app.setAsDefaultProtocolClient(..., plan.execPath, plan.args); else app.setAsDefaultProtocolClient(...);` ✓。

## 四、定向测试

| 跑 | 命令 | 结果 | 证据 |
|---|---|---|---|
| GREEN | `node vitest.mjs run --config vitest.f42cherry.config.mts` | **RC 0 · 3 files / 22 tests passed**（`protocolClient` 7 + `eurekaTuiLauncher` 8 + `idePanelHost` 7） | `E1E5_green_run.log`（原 `green_run.log`） |
| RED | `node vitest.mjs run --config vitest.f42red.config.mts` | **RC 1 · 5 failed（全部预期反事实）**：arg 顺序/ env 保留 / 缺 path / **E1 双注册(got 1)** / **E5 detached===true(false)** | `E1E5_red_run.log`（原 `red_run.log`） |

单轮均 <2s；经 Python→node.exe；runner `run_f42_tests.py`。

## 五、写面登记表 + 变更档更新

- `cherry-write-surface.md`：U 组修订行追加「2026-11-26 追加授权（f42 E1，第 8 文件）」段；U 行精确路径补列 `ProtocolClient.ts`（仅 `registerProtocolClient` 区段）。append-only。
- 变更档 `20261126_模块0_f42cherry深链与一键拉起.md`：`related_files` 加 `ProtocolClient.ts`；追加 **§2.6 E1**、**§2.7 E5**（问题/修法/风险/回滚）；`status` 保持 `修复中`。

## 六、诚实边界

1. **E5 是机制级实测，非 GUI 端到端**：探针以「无控制台父 + launcher 等价 spawn 选项」复现 Electron 场景（CreateProcess 控制台分配由父是否持有控制台决定，等价成立），但**未经真实 Electron 主进程 → launcher.spawn** 路径；GUI 端到端重启复测按任务分派归另一支线。本叶**不宣称 FC8 闭合**。
2. **桥 8770 当前不在线**：TUI 在 bridge 不可达下仍存活并起 surface 监听（loop 容错），`surface_mode=spawned` 来自其自身 surface 监听回读；**「连桥成功」未证**（非 E5 判据，属桥侧复测）。
3. **pid 反查可靠性边界**：本轮走**方案 1**，pid 直接来自 `child.pid`，**无 WMI 反查**，故无该可靠性风险；若未来改用方案 2（`cmd start`），pid 必靠唯一令牌 `--surface-parent gui:<tag>:<nonce>` 反查（可靠性边界届时另记）。
4. **测量装置弹出 2 个短暂真实控制台**（NEW / NEW_PIPE）：该控制台即被测对象（DUT）本身，属 AGENTS §4.16「适用范围」排除项（非观测/等待装置）；OLD 分支无窗（无控制台）。已按精确 pid 清理。
5. **未跑全量 typecheck / 全量测试 / GUI**：仅定向 vitest + 单文件构建；类型全量核验建议合流前由集成叶跑一次 `typecheck:node`。
6. **未改** `EurekaAgentService.ts` / `OpenCodeKernelManager.ts`（J5 禁写）；未写 `public/**`、`.eureka/**`、`modules/**`、其他 cherry 文件、`IpcChannel.ts/.js`、`current-note.md`；未 git；未按名清场；未停/启桥·核·GUI。
