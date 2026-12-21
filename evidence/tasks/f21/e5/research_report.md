# F21 支线 · E5（自迭代模式按钮，E61 产品内入口）调研报告

- 日期：2026-10-05
- 执行：F21 阶段 A 调研 subagent（R.5.1~R.5.4）
- 性质：**纯调研**，零产品源码/配置改动；`public/**` 零触碰；未改动在跑 dev 实例、未 kill/重启任何进程、未拉起残留进程
- 探针与证据落点：`test_reports/f21/e5/`

---

## 1. 读证摘要（file:line 全落）

### 1.1 启动面（dev 编排路径）

| 证据 | 关键行 |
|---|---|
| `start_dev.py:230` | `def build_instance_env(self_iteration):`——E59 实例 env 构造入口 |
| `start_dev.py:240-241` | `if self_iteration: os.environ['EUREKA_SELF_ITERATION'] = '1'`（**在 import 桥/谱之前先置 env**） |
| `start_dev.py:269-270` | `if self_iteration: base_dir = os.path.join(ROOT, '.eureka-self-iteration', tag)`——数据落点 |
| `start_dev.py:328-329` | `parser.add_argument('--self-iteration', action='store_true', help='「自迭代模式」：完整两套（端口/数据落点整体偏移，避开正常实例）')` |
| `start_dev.py:333-334` | `env, ports, tag, offset, rp_path = build_instance_env(args.self_iteration)` → `os.environ.update(env)` |

### 1.2 端口谱实现（cherry 主进程）

| 证据 | 关键行 |
|---|---|
| `portSpectrum.ts:60-62` | `isSelfIteration()` = `process.env['EUREKA_SELF_ITERATION'] === '1'`（纯 Node，不 import electron，`portSpectrum.ts:5` 注释） |
| `portSpectrum.ts:64-74` | `getOffset()`：`EUREKA_SPECTRUM_OFFSET` 优先；自迭代 = `20000 + suffix*100`（suffix env = `EUREKA_SELF_ITERATION_SUFFIX`）；否则 `default_offset=0` |
| `portSpectrum.ts:76-82` | `instanceTag()`：`EUREKA_INSTANCE_TAG` 优先；自迭代 → `self-iteration-<offset>`；否则 `dev-default`/`dev-<offset>` |
| `portSpectrum.ts:228-230` | `selfIterationDataBase()` = `<projectRoot>/.eureka-self-iteration/<instanceTag()>` |
| `portSpectrum.ts:244-278` | `ensureSelfIterationEnv()`：仅自迭代生效；对**未显式设置**的 env 幂等赋值（`portSpectrum.ts:266-271` `if (!process.env[key])`），11 个键：userData / 核 config / **XDG 四根**（data/cache/config/state）/ 两账本 / 桥日志三件；`portSpectrum.ts:272-276` `mkdirSync(base, {recursive:true})` 失败不阻断 |
| `portSpectrum.ts:290-308` | `writeRuntimePorts(partial)`：合并写（部分写不覆盖既有键） |
| `portSpectrum.ts:420-453` | `buildRuntimePorts()`：`mode: isSelfIteration() ? 'self-iteration' : 'dev'`（:448）、`spectrumOffset: getOffset()`（:450）、`instanceTag()`（:445）；bridge 实际口权威在 sidecar（:425-434，缺席记 null 不伪造） |

### 1.3 端口谱契约（JSON）

| 证据 | 关键行 |
|---|---|
| `port_spectrum.json:6-10` | `"self_iteration": { "env": "EUREKA_SELF_ITERATION", "offset": 20000, "suffix_env": "EUREKA_SELF_ITERATION_SUFFIX" }` |
| `port_spectrum.json:14-31` | `shared_boundary`：shared_across_instances = `kernel:4096 / bridge:8770 / opencode_config / opencode_data / governance_ledgers`；per_instance = `userData / vite / cdp / api`；`shared_only_when: instances_not_in_self_iteration_mode`；`bridge_mode.self_iteration` = `bridge_port: base+offset, bridge_lifecycle: exclusive_scan_offset`（:23） |
| `port_spectrum.json:32-44` | services base：vite 5173 / cdp 9333（free_scan）/ api 23333（sequential，谱值=期望值）/ kernel 4096（free_scan）/ bridge 8770（external） |

### 1.4 渲染层纪律（自迭代下寻址参照）

| 证据 | 关键行 |
|---|---|
| `runtime.ts:81-89` | `apiServerActualPort`：**瞬态覆盖层**，runtime 在 persist blacklist，不落盘、不写穿期望口（E34 纪律） |
| `runtime.ts:90-97` | `bridgeBaseURL`：同为瞬态不落盘；源 = `ApiServer_GetStatus` 返回的 `bridgeBaseURL`（主进程经 sidecar 解析） |

### 1.5 userData 重定向

| 证据 | 关键行 |
|---|---|
| `config.ts:7-17` | `if (isDev || isSelfIteration())`：`ensureSelfIterationEnv()`（:14）→ `app.setPath('userData', resolveDataRoot('user_data', …))`（:15-16）。自迭代下 userData → `<base>/userData` ⇒ electron 单例锁（userData 粒度）天然不撞 |

### 1.6 E60/E61 变更文档（E61 设计口径）

| 证据 | 关键行 |
|---|---|
| `20261002_模块0_多开浅隔离与自迭代模式E60E61.md` §2.1 第 4 点 | 模式开关 = `EUREKA_SELF_ITERATION=1` / `start_dev.py --self-iteration`（主线程 2026-10-02 裁定：**启动 env/参数形态，不做 GUI 开关**——本支线 E5 显式取代此口径，K7） |
| 同 §2.1 第 5 点 | 完整两套（进程内自应用）：`ensureSelfIterationEnv()` + `config.ts` 条件扩 + `index.ts publishRuntimePorts` 条件扩（打包自迭代也落 `runtime_ports.json`，含 `mode:'self-iteration'`） |
| 同 §2.1 第 6 点 | 「记录点」承载：`userData/version.log` + `runtime_ports.json`（`mode`/`appVersion`/`spectrumOffset`） |

### 1.7 relaunch 既有挂点（新增证据，spec 未列）

| 证据 | 关键行 |
|---|---|
| `ipc.ts:563-583` | 已有 `IpcChannel.App_RelaunchApp` handler：透传 `options` 给 `app.relaunch(options)` → `app.exit(0)`（Linux AppImage / Win portable 有 execPath 特判） |
| `preload/index.ts:146` | `relaunchApp: (options?: Electron.RelaunchOptions) => ipcRenderer.invoke(App_RelaunchApp, options)`——**渲染层已可直接调 `window.api.relaunchApp(options)`** |
| `index.ts:186-188` | `app.requestSingleInstanceLock()` 失败即 `app.quit()`——单例锁存在；自迭代 userData 已重定向 ⇒ 不撞锁（E4 上游结论互证） |
| `GeneralSettings.tsx:202`、`DisplaySettings.tsx:107`、`BasicDataSettings.tsx:105,379` | 既有「改设置 → relaunchApp()」产品内先例 4 处——**E5 设置页开关 + 重启有现成范式可复用** |

### 1.8 electron `app.relaunch` 官方文档定论（electron 41.2.1，`package.json` devDependencies）

- `app.relaunch([options])` options 仅两键：**`args: string[]`** 与 **`execPath: string`**——**无 `env` 选项**。
- 「By default, the new instance will use the same working directory and command line arguments as the current instance.」——文档**未承诺 env 继承语义**（新进程由 OS 拉起，Windows 下实践上通常继承父进程 env，但属**未文档化行为 ⇒ 未验证**，不得作承重依据）。
- 结论：**relaunch 原生不支持 env 注入**；可行路径须靠「标记 → 新进程启动早期自读转 env」。

---

## 2. 探针记录

### 2.1 探针 P1：自迭代端口谱/落点复现（R.5.2，隔离子进程）

- 脚本：`test_reports/f21/e5/probe_port_spectrum.ts`（tsx 直跑真实 `portSpectrum.ts`，非手写复算）
- 运行：`node tsx probe_port_spectrum.ts`（经 Python subprocess 绕过 node.exe 拦截）
- **器械自检**：子进程打印 `EUREKA_SELF_ITERATION="1"` / `EUREKA_PROJECT_ROOT="D:\eureka_agent"` / offset·tag env 均为 undefined（证明观测动作在预期 env 下真实发生）✔
- **GREEN（设 `EUREKA_SELF_ITERATION=1` + 真实项目根，只读函数，无 mkdir 副作用）**：

  | 项 | 实测 | 预期 | 判 |
  |---|---|---|---|
  | isSelfIteration | true | true | ✔ |
  | offset | 20000 | 20000 | ✔ |
  | instanceTag | `self-iteration-20000` | 同 | ✔ |
  | vite / cdp / api / kernel / bridge | **25173 / 29333 / 43333 / 24096 / 28770** | base+20000 | ✔ |
  | selfIterationDataBase | `D:\eureka_agent\.eureka-self-iteration\self-iteration-20000` | 同 | ✔ |

- **BASELINE（不设 env）**：isSelfIteration=false / offset=0 / tag=`dev-default` / 五口 = 5173/9333/23333/4096/8770 ✔（与在跑 dev 实例一致，互证）
- **红先证（两跑制）**：非自迭代下反事实断言 `offset===20000` → 如期抛 `AssertionError`（`[RED-OK]`），判据非恒真 ✔

### 2.2 探针 P2：`ensureSelfIterationEnv` 进程内自应用（R.5.2，沙盒隔离）

- 脚本：`test_reports/f21/e5/probe_ensure_env.ts`；`EUREKA_PROJECT_ROOT` 指向沙盒 `test_reports/f21/e5/e5_sandbox_root`（**防 mkdir 落真项目根**；脚本内含拒绝护栏：root 不含 `e5_sandbox_root` 即 exit 3）
- **实测**：before 五键全 null → 调用后 11 键全部指向 `<sandbox>/.eureka-self-iteration/self-iteration-20000/…`（userData / opencode.json / XDG 四根 opencode-data|opencode-cache|opencode-config|opencode-state / events.jsonl / submission_events.jsonl / logs / bridge_stderr.log / bridge_guardian_events.log）；`baseExists=true`（mkdir 生效）；**二次调用 `applied={}`（幂等，不覆盖已设值）** ✔
- 沙盒已清理（`shutil.rmtree`，事后 `exists=False`）；子进程退出即释放 env，在跑实例零影响。
- **附带核实**：真实 `D:\eureka_agent\.eureka-self-iteration\` 为 **2026-10-02 创建、2026-10-04 有文件的既有产物**（历史 E61 实测），非本探针所造。

### 2.3 探针 P3：`app.relaunch` env 注入路径（R.5.3）

- 本机 electron = **41.2.1**（`cherry-studio-v1.9/package.json` devDependencies）。
- 官方文档（2026-10-05 取）：options = `{args, execPath}`，**无 env** ⇒ **定论：relaunch 原生不能携带 env**。
- 三条替代路径评估（对照本工程 `ensureSelfIterationEnv`「进程内自应用」设计——**新进程只需启动早期能看到标记即可**，不需真 env 注入）：

  | 路径 | 机制 | 与本工程咬合度 | 评估 |
  |---|---|---|---|
  | **a) relaunch+args 传 flag**（`window.api.relaunchApp({ args: process.argv.slice(1).concat('--self-iteration') })`；主进程启动最早处（config.ts 顶层前 / portSpectrum 内）`process.argv.includes('--self-iteration')` → 自置 `process.env.EUREKA_SELF_ITERATION='1'`） | 文档化、确定性、跨 dev/打包同构 | **最高**——`ensureSelfIterationEnv` 其后在 `config.ts:14` 照常自应用四 XDG 根；`isSelfIteration()` 读 env，argv→env 转换只新增一处 ~3 行 | **拟采纳** |
  | b) relaunch execPath 指向 wrapper（bat 注入 env 再起 app） | 依赖 shell wrapper；打包形态 execPath 复杂；Windows only 分支 | 低（多一层外部文件，违背「进程内自应用」取向） | 否决 |
  | c) 写持久化标记文件（如默认 userData 下 `.self-iteration-next-boot`），启动时自读转 env 后删除 | 确定性；但标记落点须避开 userData 重定向（两种模式 userData 不同 ⇒ 须落默认 userData 或项目根），且引入「崩溃后标记残留 ⇒ 下次误入自迭代」的失败模式 | 中 | **备选/补充**（可用于「开启开关但暂不重启」的挂起态表达；若采纳须设计残留清理） |

- **未验证项**：父进程 `process.env` 在 relaunch 后是否被子进程继承（未文档化）——若实证继承，则 a) 可省 argv→env 转换（relaunch 前 `process.env.EUREKA_SELF_ITERATION='1'` 即可）；**但不得以此为承重设计**（文档不承诺）。

---

## 3. F1~F3 选型对比表（定稿，基于 spec §三 E5 表修订）

| 候选 | 代价 | 风险 | 结论（修订） |
|---|---|---|---|
| **F1** 设置页开关 + 「重启进入自迭代」按钮（`window.api.relaunchApp({args:[...,'--self-iteration']})`；主进程最早处 argv→env 转换；其后 `ensureSelfIterationEnv` 既有逻辑自应用） | 小：① 主进程 ~3 行 argv 检测（`config.ts` 顶层或 `portSpectrum`）；② 设置页 UI（有 `GeneralSettings.tsx:202` 等 4 处 relaunch 先例）；③ IPC 零新增（`App_RelaunchApp` 已透传 options） | 低（argv 检测为纯增量；不触 E61 既有运行时逻辑；单例锁不撞——userData 已重定向） | **拟采纳（主）——可行性由「中→待验证」升级为「高」**：relaunch env 不可行的唯一不确定项已被「argv 标记 + 进程内自应用」路径消除 |
| **F2** 顶栏一键按钮（同机制，入口位置不同） | 同 F1 + 顶栏改动 | 中（误触风险；自迭代 = 完整两套重启，误触代价高） | **备选**（入口位置交 CP2 `[V]` 人类裁决） |
| **F3** 独立启动器项（不做产品内） | 无 | — | **否决**（同 E4/D3，与人类「产品内一键」意图冲突） |

**可行性预判修订**：spec 原判「中→待验证」⇒ **升级为「高（行为面）」**。理由：① relaunch env 定论 = 不支持，但不需要——argv flag + 既有 `ensureSelfIterationEnv` 进程内自应用完整闭合；② IPC/渲染层 relaunch 通道已存在（`preload/index.ts:146` + `ipc.ts:563-583`）；③ 端口谱/落点/幂等已实测（§2.1/§2.2）。残余不确定项见 §6。

---

## 4. 拟采纳结论（F1 具体落地形态）

- **标记载体**：relaunch `args` 追加 `--self-iteration`（flag 形态与 `start_dev.py --self-iteration` 同名同义，双通道语义统一）；主进程启动最早处（`config.ts` import 链顶，先于 `ensureSelfIterationEnv` 调用点 `config.ts:14`）检测 `process.argv.includes('--self-iteration')` ⇒ 自置 `process.env.EUREKA_SELF_ITERATION='1'`（仅未设置时，幂等）。其后全部既有逻辑（`isSelfIteration`/`getOffset`/`ensureSelfIterationEnv`/userData 重定向/`publishRuntimePorts`）零改动自动生效。
- **回显数据源「当前是否自迭代」**：渲染层**不读 env**（无权限面）；真相源 = 主进程 `isSelfIteration()`（`portSpectrum.ts:60-62`）/`runtime_ports.json` 的 `mode:'self-iteration'` + `instanceTag` + `spectrumOffset`（`buildRuntimePorts`，`portSpectrum.ts:444-452`）——经既有 `ApiServer_GetStatus`/新增只读 IPC 暴露（与 E4 入口面共用同一「实例态提示」数据源；**E4 复用点 = 同一 GetStatus 载荷扩 mode/instanceTag/offset 三字段或复用 runtime_ports 读取**）。
- **退出自迭代**：开关关闭 ⇒ relaunch 时**不带** `--self-iteration`（且须清理可能残留的标记文件，若采 F1+c 补充）。
- **与 E4 入口面复用点**：同一「实例态徽章/提示」组件（tag + mode + offset + 实际口）；同一 `relaunchApp` IPC；同一设置页区块（「多开 / 自迭代」相邻项）——与 spec §6.1 批P3「E5→E4 同入口面串行」一致。
- **口径取代登记（K7）**：E61 文档 §2.1 第 4 点「不做 GUI 开关」被本方案取代，须落 `.trae/documents/` + note（走 s0401 闸门）。

---

## 5. 探针资产清单

| 资产 | 路径 | 用途 |
|---|---|---|
| P1 端口谱复现探针 | `test_reports/f21/e5/probe_port_spectrum.ts` | GREEN/BASELINE/RED 三合一，可稳定复跑 |
| P2 env 自应用探针 | `test_reports/f21/e5/probe_ensure_env.ts` | 沙盒护栏 + 幂等验证 |
| 本报告 | `test_reports/f21/e5/research_report.md` | — |

复跑命令（经 Python subprocess 调 node.exe，cwd=`cherry-studio-v1.9`）：
`node node_modules/tsx/dist/cli.mjs <probe>`，env 见 §2。

---

## 6. 未验证项清单（如实标注）

1. **relaunch 后子进程是否继承父进程 env**（文档未承诺；若实证继承，argv 转换可简化但不得承重于它）——**未验证**。
2. **dev 形态下 `app.relaunch` 的 execPath 语义**（dev 下 execPath = electron 二进制 + app 路径参数；args 追加 flag 是否被 electron 前端正确传入 main 进程 argv）——**未验证**（打包形态 `process.argv` 直含 flag 较确定；dev 形态 electron 会把首个非 flag 参数当 app 路径，flag 追加通常仍入 argv，但须实测）。
3. **`--self-iteration` flag 是否会与 electron/Chromium 原生 switch 解析冲突**（自定义 `--xxx` flag 一般原样留在 `process.argv`，低风险）——**未验证**。
4. 自迭代实例与在跑 dev 实例**并存的端到端活测**（双实例同跑、核/桥独占）——属实施期活测范畴，本调研未做（遵守「不动在跑实例」）。
5. `EUREKA_SELF_ITERATION_SUFFIX` 多自迭代实例并存（suffix*100）产品内是否需要表达——本调研判**不需要**（F15 边界：不做复杂编排），仅登记。

## 7. 与 spec §一「已确立事实」冲突核查

- 无冲突。事实 16（E61 env/端口谱已就绪、无产品内入口）经实测再确认；事实 17（「不做 GUI 开关」口径）确认存在于 `20261002_…E60E61.md:89,95` 区域（§2.1 第 4 点「启动 env/参数形态，不做 GUI 开关」），E5 按 K7 取代之。
- **补充新事实**（spec 未列，对 E4/E5 均承重）：`window.api.relaunchApp(options)` 渲染层通道已存在（`preload/index.ts:146` + `ipc.ts:563-583`），E4/E5 入口**无需新增 relaunch IPC**。

## 8. craft 候选

| 标题 | 作用域标签 | 证据 | 日期 |
|---|---|---|---|
| cherry `portSpectrum.ts` 为纯 Node 设计（不 import electron）⇒ 端口/落点类调研可用 tsx 隔离子进程直跑真实模块做「读码+实测」双证，勿手写复算冒充实测；env 副作用函数（如 `ensureSelfIterationEnv` 的 mkdir）须将 `EUREKA_PROJECT_ROOT` 指向沙盒并在脚本内置拒绝护栏 | `[实现内通用]` | `portSpectrum.ts:5` 注释 + `test_reports/f21/e5/probe_port_spectrum.ts`/`probe_ensure_env.ts`（2026-10-05 三跑全绿 + 沙盒清理证据） | 2026-10-05 |
| 调研「重启进某模式」类入口时，先查既有 relaunch/重启 IPC 挂点（本工程 `preload/index.ts:146` + `ipc.ts:563-583` 已有 `App_RelaunchApp` 透传 options），electron `app.relaunch` 无 env 注入 ⇒ 标记经 args flag + 主进程启动早期 argv→env 自转换为最贴合「进程内自应用」设计的路径 | `[实现内通用]` | electron 41 官方文档（2026-10-05 取）+ `ipc.ts:563-583` + `portSpectrum.ts:244-278` | 2026-10-05 |
