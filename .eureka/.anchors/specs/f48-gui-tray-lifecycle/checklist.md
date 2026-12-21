# `gui-tray-lifecycle` · 证据面（checklist.md）

> **锚位**：四锚点之「证据面」（定形 = `spec.md` / 结构 = `topology.md` / 执行 = `tasks.md` / 证据 = 本文件）。
> **定位**：承载**判据 → 独立证据映射 / 逐点闭合信号 / 检查点（三值）/ 重开条件 / 对照物清单 / 双通道要点 / 红先证**。读者 = 验证者、接续者、独立审查方。
> **纪律**：**判据无独立证据 = 未定义**。勾选至多表示动作完成，**闭合须证据**。
> **现状**：全部判据 / 检查点三值 = `未闭合`（规划未执行）。（2026-12-19 状态推进：单元三值 = `已闭合`，人类指令；判据/检查点历史判定不改。）

## 一、闭合判据 → 工作包 → 独立证据映射（双向覆盖）

| 判据 | 承载工作包 | 独立证据（可复算） | 复算命令 / 方式 |
|---|---|---|---|
| **FC1** | A1/A2 | 托盘图标资源名（orange/gray）+ healthz 探针前后输出（JSON） | `test_reports/gui-tray-lifecycle/fc1/**`：切后端前/后抓图标 + `curl /healthz` 状态码；断言 icon 名与 healthz 一致 |
| **FC2** | A2 | N 实例枚举 tray 对象 + tooltip 文本清单 | 起 N 实例→经主进程自省端点/IPC 枚举 `Tray`（`TrayService` 暴露 `listTrayObjects()`/`trayRegistry.size`；或 CDP 主进程 eval 旁路）+ 逐个 `getToolTip()` 文本清单；断言计数=N 且 tooltip 含实例标识、互不重复 |
| **FC3** | B1/B2 | 共用构造器断言 + 双入口框体文案比对 | 单测断言 `EurekaExitConfirmService` 三选项；MDLT 各入口触发一次抓文案 → 字符串相等 |
| **FC4** | B2/D1 | hide 前后进程表 + 端口 owner + 窗口可见性快照 | 进程/端口：`Get-NetTCPConnection`/psutil 前后快照 diff 为空；窗口可见性：经主进程自省端点/IPC `eureka.window.describe()` 返回每窗口 `{id,kind,isVisible}`（或 CDP 主进程 eval `BrowserWindow.getAllWindows().map(w=>w.isVisible())`）→ 断言全部 `isVisible=false`；托盘菜单文案 =「展开」 |
| **FC5** | D1 | show 前后窗口可见性 + 进程表 | 可见性：`eureka.window.describe()` 每窗口 `isVisible=true`；进程/端口快照 diff 为空 |
| **FC6** | C1/C2/C3/C4 | 退出前后 PID/端口快照清空 + `--stop` 日志 | 单实例：快照 PID/端口全释放；`--stop` 证据日志含精确 PID |
| **FC7** | C1/C2/C3/C4 | 双实例一退一留：共享口 owner 不变 + 留者 healthz 200 | 共享核/桥口 owner PID diff 为空；留者 `/healthz` 200 |
| **FC8** | C1/C2/C3/C4 | SI 退出前后快照 + 共享口 owner | SI 独占面 PID/端口清空；共享口 owner 不变 |
| **FC9** | B1/B2 | 取消后进程/端口/窗口快照不变 | diff 为空（取消/关闭确认框） |
| **FC10** | E1/E2/E3 | TUI `/quit` 两路 + 控制端点收件日志 + 进程快照 | 只关路径后端继续（PID 不变）；彻底关路径端点收件 + Electron 动态策略执行 |
| **FC11** | E1 | spawned 起 TUI，断言无系统退出项 | `--surface-parent`/spawned 模式：UI 仅「只关当前 TUI」；断言无系统退出项 |
| **FC12** | E2 | 停控制端点后触发彻底关：后端 PID 不变 + 提示 | 故障注入：端点 down → 断言后端 PID 不变 + 诚实提示出现 + 无 kill |
| **FC13** | C2/C3 | 静态断言**枚举全部按名 kill 形态**无命中 + **kill 全路径含精确 PID 正向证明** + 执行日志含 PID | 静态：`rg` 逐一断言无 `taskkill /IM`、`Stop-Process -Name`、`pkill -f`、`wmic process where name=`、`Get-Process … \| Stop-Process`（按名）、psutil `name=` 匹配；正向：遍历所有 kill 调用点断言携带精确 PID/端口 owner 或 `--stop` 入口；**测试钩子不可达断言**：非 test env（`EUREKA_TEST_HOOKS != 1`）下 `eureka.test.*` / `eureka.tray.invoke` / `eureka.exit.request` **不可达（不注册 / 拒绝）**，与 `spec §A.3` 门控一致，落实 N5「生产禁用」；执行：`--stop` 证据日志 grep PID |
| **FC14** | C1/C2 | 夹具 state/runtime_ports → 期望 scope；**`selfIsOnly = (aliveCount==1 && !hasUnverifiable && self∈alive && candidateSetComplete)` 四条件 AND**；红先证两跑记录 | 单测夹具断言 + RED（反事实期望 AssertionError）+ GREEN 两跑记录。**selfIsOnly 四 RED 夹具（每条断言「应判单实例」必须失败 → 期望 `multi` 且共享面不入 kill 集）**：① `aliveCount==1` 但 `hasUnverifiable=true`；② `self∉alive`（self 不在 alive 集）；③ `candidateSetIncomplete=true`（即 `candidateSetComplete=false`）；④ `aliveCount==2`。**GREEN**：上述四情形均输出 `multi` 且共享面不在 kill 集；反之 `aliveCount==1 && !hasUnverifiable && self∈alive && candidateSetComplete` → `single` 且（仅此时）共享面可入 kill 集。口径与 `topology §六(a)`/§九 C1 brief 逐字一致 |

**双向覆盖核对**：
- **判据 → 工作包**：FC1→A1/A2；FC2→A2；FC3→B1/B2；FC4→B2/D1；FC5→D1；FC6→C1-C4；FC7→C1-C4；FC8→C1-C4；FC9→B1/B2；FC10→E1/E2/E3；FC11→E1；FC12→E2（E3 为端点/故障源，不单独承载 FC11/FC12）；FC13→C2/C3；FC14→C1/C2 —— **无漏**（每条判据 ≥1 工作包）。
- **工作包 → 判据**：A1→FC1；A2→FC1/FC2；B1→FC3/FC9；B2→FC3/FC4/FC9；C1→FC6/FC7/FC8/FC14；C2→FC6/FC7/FC8/FC13/FC14；C3→FC6/FC7/FC8/FC13；C4→FC6/FC7/FC8；D1→FC4/FC5；E1→FC10/FC11；E2→FC10/FC12；E3→FC10（E3 为端点/故障源，不承载 FC11/FC12）—— **无余**（每点 ≥1 判据）。
- **跨点判据**：FC6/FC7/FC8 横切 C1–C4；FC10 横切 E1–E3；FC3 横切 B1/B2；FC4 横切 B2/D1。

## 二、逐工作包闭合信号（三值）

| 工作包 | 闭合信号（可机判 / 可复算） | 三值 | 证据路径 |
|---|---|---|---|
| **A1** | healthz 组合夹具 → orange/gray 事件断言全绿 + 红先证两跑 | `未闭合` | `test_reports/gui-tray-lifecycle/fc1/` |
| **A2** | 图标选择函数断言 + 多实例 tooltip 计数 = N（MDLT） | `未闭合` | `.../fc1/`、`.../fc2/` |
| **B1** | 三选项构造器断言 + 双入口文案相等（MDLT） | `未闭合` | `.../fc3/` |
| **B2** | hide 后进程/端口不变 + 可见性 false（MDLT） | `未闭合` | `.../fc4/` |
| **C1** | 夹具 → `{aliveCount,isolation,ownership,selfIsOnly}` 与决策表 (a)(b)(c) 一致 + 红先证（含 selfIsOnly 四条件 AND 四夹具） | `未闭合` | `.../fc14/` |
| **C2** | 决策树全分支 → 期望 kill 集符合 (d) + 红先证 | `未闭合` | `.../fc6-8-13-14/` |
| **C3** | `--exclude-pid` 解析单测 + 三 standalone `--stop` 核实 + 无按名 kill 静态断言 | `未闭合` | `.../fc13/` |
| **C4** | bootstrap 初始化 + before-quit 按 scope 停 + will-quit 清理（集成 MDLT） | `未闭合` | `.../fc6-8/` |
| **D1** | showAll 可见性 true + 进程不变（MDLT） | `未闭合` | `.../fc5/` |
| **E1** | 二选一映射 + spawned 仅当前 + 字符串断言 | `未闭合` | `.../fc10-11/` |
| **E2** | 端点 200/token 合法 POST；不可达不 kill + 诚实提示 | `未闭合` | `.../fc10-12/` |
| **E3** | 端点 127.0.0.1 + token 鉴权 401/200 + descriptor 落盘 + 回调 | `未闭合` | `.../fc10-12/` |

> 任一点证据缺失或器械自检不成立 → 该点判 **`当前不可判定`**（不得降级为「默认完成」）。
> 同一检查点连续 2 次仍不可判定 → **必须升级请示**，不得继续静默搁置。

## 三、检查点（三值）

| 检查点 | 判据 | 状态 |
|---|---|---|
| **CP0** 规划四锚齐 + 主线程自检 + GN-004 无 HARD | 四锚五件齐 + 自检视图逐条过 + GN-004 反馈无硬阻断 | `未闭合` |
| **CP0b** 人类 `[V]`（V1）+ Homura 固定 | 人类批准记录 + `.eureka/.anchors/specs/gui-tray-lifecycle/` 固定指纹 | `未闭合` |
| **CP1** W1 首批收口 | P1 组 5 点（A1/B1/C1/C3/E3）达各自判据（通道 A+B） | `未闭合` |
| **CP2** W2–W3 收口 | W2 {A2/C2/E2} + W3 {B2/E1} 达各自判据（通道 A+B） | `未闭合` |
| **CP3** W4 集成收口 + V2（kill 边界）+ H1 失效安全 | D1/C4 达 FC4/5/6/7/8；`topology §六(a)` 失效安全不变量 + TOCTOU 二次复核已落地；V2 人类确认共享核/桥/guardian kill 边界 | `未闭合` |
| **CP4** 交付 | FC1–FC14 全满足 + 双通道全绿 | `未闭合` |

## 四、重开条件

| 触发 | 动作 |
|---|---|
| `--exclude-pid` 执行期无法落地 | 重评 C3/C2 (d)；退出转 detached 兜底或 BLOCKED（V2） |
| 共享 4096 核 `disposeOwned` 不覆盖 | 重评 (c)/(d)，4096 清理列 BLOCKED 并呈人类 |
| isolation 语义/默认变更 | 重评 (b) 与 C1 夹具 |
| 实例登记字段 / 运行期事实面变更 | 重评 (a) 与 C1 算法 |
| module16 `decision::root_spawned` 不适用 | 重评 E1 内部实现（不改 FC 语义） |
| 人类否决 kill 边界 | 回拓扑 §六 决策表重定，不改已闭合证据 |
| 写面清单（§附录A）被拒 | 回 §附录A 调整列名；未授权不进入执行 |
| 活实例计数/归属不可核实（H1） | 按 `topology §六(a)` 失效安全不变量转 multi + BLOCKED（V2），**禁单实例全杀**；census→kill 间须 TOCTOU 二次复核 |
| 共享面无 sidecar/guard-path 托管定位（C3） | 按 `topology §六(d)` 前置核实条款走 state 内精确 PID 或 BLOCKED（V2），**禁静默留孤儿** |

## 五、对照物清单（独立审查必备输入）

- [x] `spec.md`（定形面）
- [x] `topology.md`（结构面）
- [x] `tasks.md`（执行面）
- [x] `checklist.md`（证据面，本文件）
- [x] 点级矩阵（topology §三）
- [x] 冲突图 + 最大独立集（topology §四/§五）
- [x] 决策表 (a)-(d)（topology §六）
- [x] 调度设计（topology §八）
- [x] 逐次委派台账（tasks §四）
- [x] 双通道测试计划（tasks §六）
- [x] 假设清单（topology §十二）
- [x] 回退点清单（topology §十一）
- [x] 逐点委派就绪 brief（topology §九，**12 点全量**）
- [x] `note.md`（三段交接）
- [x] 变更记录（**N/A：本任务为规划只读、无代码变更**；`spec.md` 本轮仅 H1/FC6/J2 最小同步，见 `spec §十三` 与 `note §五/§九`）

> **缺任一 → 审查不可进行，判 `当前不可判定`（组织不可评定）**。

## 六、双通道测试要点

- 通道 A（过饱和机械化）+ 通道 B（提示词注入 → 端到端逐环机判），**两通道全绿才进人类活测**。
- **器械自检**：报红/绿前提交「观测动作确实发生」证据；不成立 → `当前不可判定`。
- **红先证（两跑制）**：RED = 反事实断言期望 `AssertionError`；GREEN = 正向断言通过；两跑都成立方判「非恒真」。
- **行为系统必须走提示词注入范式**，不得以 UI 点选代替（纯 UI 形态类除外）。

### 6.1 红先证要求（逐判据先证明能红）

| 判据 | RED（反事实，期望 AssertionError） | GREEN（正向） |
|---|---|---|
| FC1 | 断言「healthz 200 应判灰」→ 必须失败 | 200→orange / 双不可达→gray 通过 |
| FC2 | 断言「2 实例应只有 1 托盘」→ 必须失败 | 托盘计数=N 通过 |
| FC3 | 断言「X 与托盘退出文案应不相等」→ 必须失败 | 文案相等通过 |
| FC4 | 断言「hide 后进程应变化（变少）」→ 必须失败 | 进程/端口不变通过 |
| FC5 | 断言「show 后进程应变化」→ 必须失败 | 可见性 true + 进程不变通过 |
| FC6 | 断言「单实例退出后共享核应存活」→ 必须失败 | 快照清空通过 |
| FC7 | 断言「多实例退一个后共享核应被停」→ 必须失败 | 共享口 owner 不变通过 |
| FC8 | 断言「SI 退出后应触碰共享面」→ 必须失败 | 共享口不变 + 独占停通过 |
| FC9 | 断言「取消后应隐藏」→ 必须失败 | 全不变通过 |
| FC10 | 断言「只关 TUI 后端应停止」→ 必须失败 | 两路语义正确通过 |
| FC11 | 断言「spawned 应有系统退出项」→ 必须失败 | 仅当前 TUI 通过 |
| FC12 | 断言「端点不可达应 kill 后端」→ 必须失败 | 后端 PID 不变 + 提示通过 |
| FC13 | 断言「应存在按名 kill」→ 必须失败（grep 反证） | grep 无命中通过 |
| FC14 | 断言「shared 夹具应判 full」→ 必须失败；**selfIsOnly 四夹具断言「应判 single」→ 必须失败**（① `aliveCount==1 && hasUnverifiable`；② `self∉alive`；③ `candidateSetIncomplete`；④ `aliveCount==2`，均期望 `multi` 且共享面不入 kill 集） | 夹具期望 scope 通过；`aliveCount==1 && !hasUnverifiable && self∈alive && candidateSetComplete` → `single`（仅此时共享面可入 kill 集） |

> 本计划**无法执行时**（无装置窗口 / 无 live 分配），如实登记 `当前不可判定` + 理由，**禁止用静态断言冒充实测**。

### 6.2 通道 B 驱动（C4 · 非人工点选；纯 UI 形态类显式豁免）

> X 关闭 / 托盘退出 / 彻底退出 **不得以人工点选充当通道 B**；纯 UI 形态项（窗口可见性布局 / 托盘图标渲染外观）显式标「**纯 UI 形态类，允许 UI 手法单独收口**」。
>
> **测试自省通道门控（N5）**：下表所用 `eureka.test.requestClose` / `eureka.tray.invoke` / `eureka.exit.request` / `eureka.*.describe()` 为内部测试通道，**仅 `EUREKA_TEST_HOOKS=1`（test env）开启，生产默认禁用**；逐文件写面落点见 `spec §附录A.3`（C1/C2/M3/C3/C4，不泛化）；器械自检须确认该 env 已生效再判驱动发生。

| 场景 | 非人工驱动（注入） | 器械自检锚点 |
|---|---|---|
| X 关闭 | 测试 env 开启的主进程 IPC 自省端点 `eureka.test.requestClose(windowId)` → 触发 `WindowService` close 路径 | 自省端点返回 close 事件 + 确认框构造日志锚点 |
| 托盘「退出」 | 自省端点 `eureka.tray.invoke('quit')`（等价菜单退出） | tray invoke 日志 + 确认框构造日志 |
| 彻底退出 | `EurekaControlEndpoint` `POST /control/system-quit`（token）或 IPC `eureka.exit.request(scope)` | `EurekaExitOrchestrator` 日志（scope + kill 集 + `--stop` PID）+ 收件日志 |
| 枚举/可见性 | `eureka.tray.describe()` / `eureka.window.describe()`（`getToolTip()`、`isVisible()`）；或 CDP 主进程 eval `BrowserWindow.getAllWindows().map(w=>w.isVisible())` | 自省端点返回计数>0 / 锚点命中 |

> **器械自检判定**：上述锚点任一缺失 → `当前不可判定`（不得据「以为注入了」报绿）。

## 七、G2 全局锚点同步

- **本规划任务 G2 = N/A（规划态）**：本任务只产 `.eureka/specs/gui-tray-lifecycle/` 草案，**无全局现状变化**；`current-note.md` 由**主线程**在任务 closeout（人类 `[V]` 之后 / 执行交付之后）更新七字段。规划节点不写 current-note。
- **执行阶段 closeout G2 判据**（由主线程承接）：`tasks.md §四` G2 行完成 + `current-note.md` 七字段更新记录；证据 = `current-note.md` 改前/改后快照对比。
- **C0–C7 + G2 = 全局闭合**：G2 不计入本任务产物闭合，但为全局闭合前置；未过 G2 不得宣称全局闭合。

## 八、证据落点

| 判据 / 工作包 | 主落点（证据文件） | 第二落点（台账 / note） |
|---|---|---|
| FC1–FC2 (A) | `test_reports/gui-tray-lifecycle/fc1|fc2/**` | `note.md` / `tasks §四` |
| FC3–FC5/FC9 (B/D) | `test_reports/gui-tray-lifecycle/fc3|fc4|fc5|fc9/**` | `note.md` / `tasks §四` |
| FC6–FC8/FC13/FC14 (C) | `test_reports/gui-tray-lifecycle/fc6|fc7|fc8|fc13|fc14/**`（含 `--stop` 日志 + PID/端口快照） | `note.md` / `tasks §四` |
| FC10–FC12 (E) | `test_reports/gui-tray-lifecycle/fc10|fc11|fc12/**`（含控制端点收件日志） | `note.md` / `tasks §四` |
| 单测契约 (A 通道) | 各 `__tests__` 输出 | `tasks.md §四` 台账 |

## 九、交接（三段，强制）

- **(1) 工程过程**：读 spec/模板 → 只读取证 → 定档 L2 → 拆点/冲突图/MIS → 四锚落盘（含本证据面）→ 未执行。
- **(2) 交接状态**：证据面草案完成 · FC1–FC14 映射+红先证表+检查点齐 · 三值 = `已闭合`（2026-12-19 人类指令推进；历史「未闭合」记录保留见上）。
- **(3) 最终结果**：14 判据双向覆盖无漏无余 + 逐点闭合信号 + 6 检查点 + 重开条件 + 对照物齐 + 红先证两跑要求；未闭合项见 `note.md §二`；接续入口 = 主线程自检 → GN-004 → 人类 `[V]`。
