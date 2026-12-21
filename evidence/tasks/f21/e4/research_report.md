# F21/E4 调研报告 —— 多开按钮（E60 产品内入口）

> 任务基准：`.trae/specs/f21-ide-workbench/spec.md` §三 E4 + `tasks.md` SubTask R.4.1~R.4.4。
> 日期：2026-10-05。性质：**调研/刺探，零产品改动、零契约改动、零进程拉起**（全程只读 + 子进程内 env 复算）。
> 纪律：popper-sword-coding（器械自检 / 红先证 / 先红后绿）。

---

## 1. 读证摘要（R.4.1，file:line 全落）

### 1.1 E60 渲染层寻址链（已落地，消费侧）

| # | 位置 | 关键行 | 事实 |
|---|------|--------|------|
| 1 | `cherry-studio-v1.9/src/renderer/src/store/runtime.ts:81-89` | `apiServerActualPort: number \| null` | 运行时实际口**瞬态覆盖层**；runtime 在 persist blacklist，不落盘、不写穿期望口 |
| 2 | `runtime.ts:244-247` | `setApiServerActualPortAction` | 回填 reducer |
| 3 | `cherry-studio-v1.9/src/renderer/src/utils/agentBaseURL.ts:15-21` | `const port = actualPort ?? apiServer.port` | `resolveAgentBaseURL` 纯函数：实际口优先，缺席回退持久化口（逐位等价改前） |
| 4 | `cherry-studio-v1.9/src/renderer/src/hooks/useApiServer.ts:84-91` | `setApiServerActualPort(status.running ? (status.config?.port ?? null) : null)` | 实际口源 = `ApiServer_GetStatus.config.port`（主进程 syncRuntimePort 顺延后内存值） |
| 5 | `cherry-studio-v1.9/src/main/services/ApiServerService.ts:141-158` | `ApiServer_GetStatus` 返回 `{running, config, bridgeBaseURL}` | 渲染层取口的既有 IPC 面（E60 C 案已裁定**不新增 IPC**，本 E 可沿用/扩展此面） |
| 6 | `cherry-studio-v1.9/src/renderer/src/utils/__tests__/agentBaseURL.test.ts:19-45` | 4 条定向用例（含消融对照） | E60 回归资产在案；E60 证据原件存在（`evidence/SB8/L3_e60_e61/raw/vitest_addressing_green.txt`，本轮核实文件在） |

### 1.2 端口谱与共享边界（机制侧）

| # | 位置 | 事实 |
|---|------|------|
| 7 | `cherry-studio-v1.9/src/main/apiServer/port_spectrum.json:14-31` | `shared_boundary`：跨实例共享 = `kernel:4096/bridge:8770/opencode_config/opencode_data/governance_ledgers`；**per-instance = `userData/vite/cdp/api`**；无串扰三判据（寻址不串/观测不串/副作用可归因） |
| 8 | `port_spectrum.json:32-44` | services 谱：vite 5173 / cdp 9333(free_scan) / api 23333(sequential, 期望值非权威) / kernel 4096 / bridge 8770(external) |
| 9 | `port_spectrum.json:18-20` | U-4 桥规则：普通多开桥期望口**钉 base 8770**（attach 复用，不起第二座）；**U-4b 登记：核共享未实现**——当前核口随谱 base+offset、各实例各起核（`OpenCodeKernelManager` killExisting 按本实例核口扫杀） |
| 10 | `cherry-studio-v1.9/src/main/apiServer/portSpectrum.ts:65-74` | `getOffset()`：`EUREKA_SPECTRUM_OFFSET` > 自迭代 20000+suffix*100 > 0 |
| 11 | `portSpectrum.ts:76-82` | `instanceTag()`：env `EUREKA_INSTANCE_TAG` > `self-iteration-<offset>` > `dev-default`/`dev-<offset>` |
| 12 | `portSpectrum.ts:280-308` | `resolveRuntimePortsPath()`（dev-default → `runtime_ports.json`，否则 `runtime_ports_<tag>.json`）+ `writeRuntimePorts`（浅合并写） |
| 13 | `portSpectrum.ts:420-453` | `buildRuntimePorts()`：产出 `{instanceTag, pid, asOf, mode, appVersion, spectrumOffset, ports}`——**入口显式态提示的主进程数据源已现成** |
| 14 | `cherry-studio-v1.9/src/main/index.ts:137-154` | `publishRuntimePorts()`：CDP 复验后落盘（`isDev \|\| isSelfIteration()`） |
| 15 | `cherry-studio-v1.9/src/main/apiServer/server.ts:108-116` | API onListening 后 `writeRuntimePorts({ports:{api: port}})` 落实际口 |

### 1.3 实例 env 注入范式（编排侧）

| # | 位置 | 事实 |
|---|------|------|
| 16 | `start_dev.py:230-270` | `build_instance_env(self_iteration)`：offset 来自 `EUREKA_SPECTRUM_OFFSET`（无 --offset 参数）；注入 `EUREKA_PROJECT_ROOT/SPECTRUM_OFFSET/INSTANCE_TAG/VITE/CDP/API/KERNEL/KERNEL_BASE_URL/BRIDGE_HOST/BRIDGE_PORT/BRIDGE_BASE_URL` |
| 17 | `start_dev.py:251-256` | shared 模式桥口钉 base（`_rp.base_no_offset('bridge')`） |
| 18 | `start_dev.py:268-282` | **仅 offset≠0 或自迭代**才设 `base_dir` 并注入账本/日志/`EUREKA_KERNEL_CONFIG_PATH`/`EUREKA_DEV_USER_DATA`（per-instance userData 由此来） |
| 19 | `start_dev.py:299-309` | XDG 四根**仅自迭代**注入；shared 共用全局根（正设） |
| 20 | `start_dev.py:315-319` | `EUREKA_RUNTIME_PORTS_FILE` 按 tag 分置 |
| 21 | `start_dev.py:353-375` | shared 桥：`probe_shared_bridge` 健康则 attach 复用 + `SharedBridgeSupervisor` 跨实例守护 |
| 22 | `start_dev.py:443-446` | dev 拉起 = `subprocess.Popen([NODE, NPMCLI, 'run', 'dev'], cwd=CHERRY_DIR, env=env)`（`npm run dev` = `dotenv electron-vite dev`，见 `cherry-studio-v1.9/package.json` scripts.dev）——**第二实例 dev 路径 = 同一命令 + offset env** |
| 23 | `test_reports/lib/runtime_ports.py:54-85` | `_rp.offset()/instance_tag()` 与 TS 侧同构（start_dev.py 实际消费此模块） |

### 1.4 E60 文档口径确认（被取代对象原文）

- `.trae/documents/20261002_模块0_多开浅隔离与自迭代模式E60E61.md:89`：「**模式开关**：沿用 L1 的 `EUREKA_SELF_ITERATION=1` / `start_dev.py --self-iteration`（主线程 2026-10-02 裁定：启动 env/参数形态，**不做 GUI 开关**）」——原文确认，E4/E5 须显式取代。
- 同文档 `:95`：「**明确不做**（F15 边界）：复杂编排 / 端到端任务矩阵 / 大规模调度器 / **GUI 开关**」——原文确认。
- 同文档 §2.1 第 1 点（`:77-82`）：E60 = 渲染层寻址改取运行时实际口（瞬态覆盖、不写穿）——本轮实读与产品码一致。

### 1.5 electron 单例锁（R.4.3 读证）

| # | 位置 | 事实 |
|---|------|------|
| 24 | `cherry-studio-v1.9/src/main/index.ts:186-188` | `if (!app.requestSingleInstanceLock()) { app.quit(); process.exit(0) }`（**现行位置 :186**，E60 文档所引 :154 已漂移） |
| 25 | `index.ts:355-361` | `second-instance` 事件：聚焦主窗 + `handleOpenUrl(argv)` |
| 26 | `cherry-studio-v1.9/src/main/config.ts:7-17` | userData 重定向条件 = `isDev \|\| isSelfIteration()`；dev 下落点 = `resolveDataRoot('user_data')`（env `EUREKA_DEV_USER_DATA` 优先） |
| 27 | `index.ts:1-6` | `import './bootstrap'` + `import '@main/config'` 在文件顶部 ⇒ **userData 在 :186 锁调用前已 setPath**（顺序安全） |
| 28 | **外部源码** `electron/shell/browser/api/electron_api_app.cc:1121-1146`（main 分支，本轮经 raw.githubusercontent.com 实取） | `RequestSingleInstanceLock` 取 `chrome::DIR_USER_DATA` 构造 `ProcessSingleton(program_name, user_dir, …)`（Win 带 program_name，其余平台仅 user_dir）⇒ **锁粒度 = userData 目录（Win 附 app name）**；不同 userData 即不同锁，互不干扰 |

**单例锁结论**：产品内一键多开（dev）**不会被单例锁阻断**——第二实例 userData 经 `EUREKA_DEV_USER_DATA` 注入与首实例不同（start_dev.py:281），锁天然分置。**但打包（非 dev、非自迭代）路径 userData 不重定向**（config.ts:7 条件不含「打包普通多开」）⇒ 打包普通多开**会撞锁**（与 E60 文档 §1.1:44 已登记的缺口同根）。

---

## 2. 探针记录（R.4.2 / R.4.3）

### 2.1 探针 P1——「以 offset 启动第二实例」最小 env 路径（降级实证：静态推导 + 脚本复算，**零进程拉起**）

- 资产：`test_reports/f21/e4/probe_instance_env.py`（探针）+ `run_probe.py`（主控两跑）+ `probe_output.txt`（输出）+ `ports_before.json` / `ports_after.json`（端口基线）。
- **最小 env 集合（结论）**：复现 `build_instance_env` 只需 **2 个变量**——`EUREKA_SPECTRUM_OFFSET=<N>` + `EUREKA_PROJECT_ROOT`；其余（INSTANCE_TAG/各口/账本/userData/runtime_ports 路径）全部由 `_rp`（python）/ `portSpectrum.ts`（TS）推导。N 的选取策略 = 候选四口（vite/cdp/api/kernel = base+N）均空闲的最小 N。
- **端口计算（N=100，本轮实测复算）**：vite 5273 / cdp 9433 / api 23433（期望值，允许顺延）/ kernel 4196 / **bridge 8770（shared 钉 base，attach 复用）**；tag=`dev-100`；runtime_ports 落点=`test_reports/runtime_ports_dev-100.json`；userData=`test_reports/instances/dev-100/userData`；XDG 四根不注入（shared 正设）。
- **器械自检**：当前进程 env 无 `EUREKA_SPECTRUM_OFFSET/INSTANCE_TAG/SELF_ITERATION`（基线 offset=0/`dev-default` 成立）；观测动作 = 子进程内 import 生产编排实际消费的 `runtime_ports.py` 复算并打印 ACTUAL 行（已落 `probe_output.txt`）。
- **红先证**：反事实断言（vite=5274）→ `AssertionError: vite: expect 5274 got 5273`（exit 1）✓；正向断言 → `ALL_EXPECTATIONS_HOLD`（exit 0）✓。
- **端口基线前后对比**：`ports_before.json == ports_after.json`——live 六口（5173/28892, 9333/8296, 4096/29020, 23334/8296, 8770/2692, 23333/24988）全程未动；候选四口（5273/9433/23433/4196）探针前后均 FREE。**零进程拉起、零端口副作用**。
- **渲染层取口解析结果**（静态推导 + 既有回归证据，未真起第二实例）：第二实例渲染层经**本实例主进程** `ApiServer_GetStatus.config.port`（=23433，syncRuntimePort 顺延后）→ `apiServerActualPort=23433` → `resolveAgentBaseURL({port:23333}, 23433)` → `http://127.0.0.1:23433`（agentBaseURL.ts:18；定向用例 agentBaseURL.test.ts:20-22 已在 E60 转绿）。**未实测环节**：真起第二 electron 实例端到端（含 electron-vite 双 dev server 并存）。

### 2.2 探针 P2——单例锁行为（推断 + 文档/源码证据，未真撞锁）

- 锁存在（index.ts:186）；锁粒度 = userData（electron 源码 :1121-1146）；dev 第二实例 userData 必不同（start_dev.py:268-282 注入）⇒ **不撞锁**。
- 佐证（项目内既有实证）：E60/E61 跨进程无串扰实测（crosstalk_probe 全 true，E60 文档 :170）即在多开形态下取得——多开在 dev 已实际成立。
- **打包普通多开会撞锁**（config.ts:7 条件）——登记为 D1 打包路径阻断点。

### 2.3 副产物观测（非本 E 范围，如实登记）

- **runtime_ports.json 的 `ports.api` 会被回填为 null**：`buildRuntimePorts` 未传 `api` 时显式置 null（portSpectrum.ts:435-443），`writeRuntimePorts` 浅合并把该 null 写穿（portSpectrum.ts:300-304）；`publishRuntimePorts`（index.ts:152, whenReady）在 API server 落口（server.ts:111）之后执行 ⇒ 现网 `test_reports/runtime_ports.json` = `api:null`（asOf 2026-10-04T18:44:24Z，本轮实读）。**对 E4 的意义**：入口显式态提示/探针**不得**读 `runtime_ports.ports.api` 当实际口；渲染层取口走 IPC（`ApiServer_GetStatus`）不受影响。疑似既有缺陷，留待主线程登记。
- **start_dev.py 23333 杀伤面精确边界**：`start_dev.py:379-381`（api_candidates = base+offset 及其 +1）+ `:386-391`（occupied → `cleanup(owned_ports)`）+ `:94-97`（kill_port_tree）⇒ **仅 offset=0 实例**清场含 23333；offset≠0 实例清场面不含 23333/23334（如 N=100 → 23433/23434）。事故前科根因坐实；D1 若 spawn `start_dev.py` 必须带 offset env（offset=0 等价于杀人类正式版）。

---

## 3. D1~D4 选型对比表定稿（以 spec §三 E4 表为基线，实测修订）

| 候选 | 代价 | 风险 | 结论（修订） |
|---|---|---|---|
| **D1** 顶栏/工具栏一键按钮 → 主进程 spawn 新实例 + env 注入 | 新增 1 个 IPC（如 `Eureka_SpawnInstance`，内部 IPC 非 public 契约）+ 1 个主进程 spawn 函数（**先例可复用**：`BridgeProcessManager.ts:62-106` spawn+custom env+exit/error 处理）+ offset 选取策略（候选四口空闲扫描；`portSpectrum.ts:99-114` `listeningPorts()` 现成） | 单例锁：**已实证不阻（dev）**；打包普通多开撞锁（config.ts:7 缺口，**打包路径阻断点**）；误触防护（须显式态提示） | **拟采纳（主）——dev 路径可行性升级为「可行（机制三层已实证）」；v1 实现建议 = spawn `python start_dev.py --no-kill` + `EUREKA_SPECTRUM_OFFSET=N`（整体复用桥 attach/守护/端口谱编排），不做 TS 重写编排** |
| **D2** 设置页入口 | 中（改动小；复用同一 spawn 能力） | 可发现性弱 | **备选**（若 CP2 人类不要顶栏） |
| **D3** 仅 CLI | 无 | 与人类意图直接冲突 | **否决**（维持） |
| **D4** 命令面板/快捷菜单 | 中 | 中 | **备选**（维持；可与 D1 并存为第二入口） |

**D1 主进程需新增能力清单（落定）**：
1. IPC handler（仿 `ApiServerService.registerIpcHandlers` 范式，ApiServerService.ts:112-158）+ preload 暴露；
2. offset 选取：扫描 N∈{100,200,…} 使 vite/cdp/api/kernel = base+N 四口均空闲（netstat 快照，复用 `listeningPorts()`）；
3. env 构造：`EUREKA_SPECTRUM_OFFSET=N` + `EUREKA_PROJECT_ROOT`（**仅这两项为必需输入**，其余由编排层推导——本轮 P1 实证）；
4. spawn 目标（v1）：`python start_dev.py --no-kill`（cwd=项目根，env 注入，detached）——复用桥 attach（start_dev.py:353-375）与 SharedBridgeSupervisor；**禁止不带 offset 调用**（23333 杀伤面，§2.3）；
5. 打包路径（v2+）：spawn `process.execPath` + env，**前置缺口** = config.ts:7 userData 重定向须扩到「打包普通多开」（否则撞锁）——登记，不在本 E v1。

**可行性预判**：spec 原判「中→待验证」⇒ **升级：dev = 可行**（寻址层 E60 已转绿 / env 层本轮 P1 红绿复算 / 锁层 electron 源码 + 项目实证三层互证；残留未实测 = 真起第二 electron 实例端到端）；**打包 = 部分可行**（撞锁缺口待补）。**D1 待证实→回落 D2 的判定现在可以落定：采纳 D1（dev v1），打包缺口登记后补，无需回落 D2**（入口形态本身仍由 CP2 `[V]` 裁决）。

---

## 4. 产品内入口形态建议

- **形态**：顶栏按钮（D1）为 主；设置页（D2）作为第二入口可叠加。按钮点击 → 确认 toast（显式态提示）→ IPC → spawn。
- **显式态提示数据源（已现成，零新增契约）**：
  - 当前实例 tag/模式/offset：主进程 `instanceTag()/getOffset()/isSelfIteration()`（portSpectrum.ts:60-82）——渲染层**目前无消费面**（grep 实证：renderer 零命中 instanceTag），须新增 IPC 透出（建议扩 `ApiServer_GetStatus` 返回或新增 `Eureka_GetInstanceInfo`，内部 IPC 不动 public 契约）；
  - 当前实际口：渲染层已有 `runtime.apiServerActualPort` / `bridgeBaseURL`（E60/F-1 瞬态面）；
  - 端口谱全景：`buildRuntimePorts()`（portSpectrum.ts:420-453）已组装好 {tag, mode, offset, ports}——**注意 §2.3 观测：勿读 runtime_ports.ports.api**。
- **误触防护**：按钮二次确认 + 显示「将拉起 dev-<N>（vite/cdp/api/kernel = …，共享核 4096/桥 8770）」。

---

## 5. 未验证项清单（如实）

| # | 项 | 状态 |
|---|----|------|
| 1 | 真起第二 electron 实例端到端（electron-vite 双 dev server 并存 + 渲染层实际取口） | 未实测（本轮降级为静态+复算；风险已限定：三层机制各自实证，组合未验） |
| 2 | 打包普通多开撞锁的实测（推断自 config.ts:7 + electron 源码） | 未实测（按任务纪律未真撞锁） |
| 3 | dev 实例内 spawn `start_dev.py --no-kill` 的进程树清理语义（按钮拉起后由谁 kill） | 未设计/未实测（实施期须定：spawn 句柄留存 + 关实例入口或 OS 级清理） |
| 4 | offset 选取与在跑实例的竞态（两个按钮几乎同时按下选到同一 N） | 未实测（建议实施期以「先占 runtime_ports_<tag>.json 或 userData 目录锁」裁决，或交人类活测） |
| 5 | `npm run dev` 含 `generate:openapi` 前置（package.json scripts.dev）——第二实例并发跑该前置是否安全 | 未验证 |
| 6 | TS 侧 `getOffset/resolvePort` 与 python `_rp` 的执行级等价（本轮 TS 侧为静态读证，python 侧为执行复算） | 部分验证（静态等价论证 + E59/E60 既有回归） |

## 6. craft 候选（作用域标签 + 证据 + 日期 2026-10-05）

1. **[实现内通用] 多开/env 类调研的最小验证面 = 单变量注入 + 生产编排同源复算**：验证「实例 env 推导」不必真起进程——子进程注入 `EUREKA_SPECTRUM_OFFSET` + import 生产编排实际消费的 `test_reports/lib/runtime_ports.py` 复算端口/tag/落点，配红先证两跑即成证据链。证据：`test_reports/f21/e4/probe_output.txt`（RED AssertionError → GREEN HOLD → 端口基线不变）。
2. **[实现内通用] electron 单例锁粒度 = userData 目录（Win 附 app name）**：取证路径 = raw.githubusercontent `electron/shell/browser/api/electron_api_app.cc` `RequestSingleInstanceLock`（:1121-1146 `ProcessSingleton(program_name, user_dir, …)`）。推论：多开放行的充分条件 = 每实例不同 userData；调研锁类问题先取 userData 分置证据，不必真撞锁。证据：本报告 §1.5 #28 + §2.2。
3. **[本实例] PowerShell 内嵌多行 `python -c` 会触发参数绑定炸**（`ֻӦ�� ScriptBlock…InvalidArgument`）：本机探针一律落 `.py` 文件再 `python file.py`，输出重定向 `Out-File` 再读。证据：本轮首次内嵌尝试即炸（会话记录），改文件态后一次通过。
4. **[本实例] start_dev.py 23333 杀伤面的精确边界**：仅 offset=0 实例清场含 23333（api_candidates=base+offset）；offset≠0 实例清场面不含 23333/23334。凡 spawn start_dev.py 必须带 `EUREKA_SPECTRUM_OFFSET≠0`。证据：`start_dev.py:379-381,386-391,94-97` + 本报告 §2.3。

---

## 7. 清理声明

本任务**全程未拉起任何产品进程**（无 electron/vite/python 服务进程 spawn）；仅运行只读探针（netstat 快照 + 子进程内 env 复算，子进程随脚本结束即退出）。端口基线前后对比一致（`ports_before.json == ports_after.json`）；人类正式版 23333（pid 24988）与在跑 dev 实例（5173/9333/4096/23334/8770）全程未触碰。探针资产 = `test_reports/f21/e4/{probe_instance_env.py, run_probe.py, probe_output.txt, ports_before.json, ports_after.json, research_report.md}`。
