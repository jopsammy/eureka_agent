# `gui-tray-lifecycle` · 执行面（tasks.md）

> **锚位**：四锚点之「执行面」（定形 = `spec.md` / 结构 = `topology.md` / 执行 = 本文件 / 证据 = `checklist.md`）。
> **定位**：承载**批次 / [P] 组 / 三值状态 / 逐次委派台账 / 双通道测试计划 / 依赖 / 追加批**。读者 = 执行者、主线程。
> **生命周期**：**滚动**；新工作走**追加批**（append-only），不污染既有闭合。
> **现状**：本阶段为**规划只读取证产出**，全部工作包三值 = **`未闭合`**（`未开始`），**规划未执行**。（2026-12-19 状态推进：单元三值 = **`已闭合`**，人类指令；工作包历史状态不改。）

## 〇、状态标记约定

- 三值：`已闭合` / `未闭合` / `当前不可判定`；批次级另用 `未开始` / `进行中` / `阻塞` / `已完成`。
- **禁止**把「未开始」写成「已完成」，把「不可判定」写成「未闭合」。

## 一、任务总览（波次 / 批次，对齐 `topology.md §五`）

| 波次 | [P]组 | 成员 | 装置 / 约束 |
|---|---|---|---|
| **W1** | `P1` | `A1, B1, C1, C3, E3` | 主进程 vitest + Python CLI；结构宽 5，live 另排串行窗 |
| **W2** | `P2` | `A2, C2, E2` | 主进程 vitest + live（A2）；主进程 vitest+live（C2）；cargo（E2） |
| **W3** | `P3` | `B2, E1` | 主进程 vitest + live（B2）；cargo + live TUI（E1）；B2 依赖 W1(B1)/W2(A2) 同文件写面；E1 依赖 W1(E3)/W2(E2)（E3→E2→E1 真依赖），B2/E1 写面不相交 → 同波并行 |
| **W4** | `P4` | `D1, C4` | 主进程 vitest + live 集成；D1 依赖 W3(B2) 同文件写面；C4 依赖 A2/B1/B2/C2/E3，写面与 D1 不相交 → 并行 |

**分配核对**：`W1=5 + W2=3 + W3=2 + W4=2 = 12` = 总点数 12（与 `topology.md §一 N=12` 一致）。**总 4 波**（N1 修正：E1 因依赖 E2 的 control client 移入 W3；C4 并入 W4 与 D1 并行，无第五波）。

> **资源提示**：结构宽 5 ≠ 实际并发 5。执行期按 §4.15/§4.16 资源门（AV ≥6144MB、单实例 ≈2.6GB、subagent ≈0.9GB）收窄；live 批强制单/双实例串行窗口、≤5min/轮。

## 二、工作包任务清单（逐点；全部初始 = 未闭合 / 未开始）

### 波次 W1（P1）

- [ ] **`A1`**：新增 `EurekaBackendHealthService.ts`（healthz 轮询→橙/灰事件）　依赖 无　判据 `FC1`　回退：删除 N3、托盘默认灰 fail-visible　三值：`未闭合`
- [ ] **`B1`**：新增 `EurekaExitConfirmService.ts`（统一三选项 dialog）+ `WindowService.ts` close 路由（M2）+ i18n I1–I3　依赖 无　判据 `FC3/FC9`　回退：回退 M2/i18n 区段　三值：`未闭合`
- [ ] **`C1`**：新增 `EurekaInstanceCensus.ts` + `EurekaRuntimeManager.ts` 只读描述（M4）　依赖 无　判据 `FC14`　回退：删除 N2/M4　三值：`未闭合`
- [ ] **`C3`**：`start_dev.py --stop` 增 `--exclude-pid`（P1）+ `_stop_instance`/`_run_guard_stop` 透传 + P2/P3/P4 核实　依赖 无（既有 `--stop`）　判据 `FC6/7/8/13`　回退：回退 start_dev 到无 exclude-pid 版　三值：`未闭合`
- [ ] **`E3`**：新增 `EurekaControlEndpoint.ts`（N5）+ `EurekaTuiLauncher.ts`(M5)/`EurekaInstanceLauncher.ts`(M6) env 注入　依赖 无　判据 `FC10`（E3 为端点/故障源；FC11=E1、FC12=E2，不单独由 E3 承载）　回退：回退 N5/M5/M6　三值：`未闭合`

### 波次 W2（P2）

- [ ] **`A2`**：`TrayService.ts`（M1：图标/tooltip/menu/quit）+ 图标资产 N7/N8　依赖 A1　判据 `FC1/FC2`　回退：回退 M1/删除图标　三值：`未闭合`
- [ ] **`C2`**：新增 `EurekaExitOrchestrator.ts`（scope 决策 + 精确 kill 编排 + 证据日志）　依赖 C1、C3　判据 `FC6/7/8/13/14`　回退：删除 N1、退出回退「仅 app.quit」并登记未闭合　三值：`未闭合`
- [ ] **`E2`**：module16 `main.rs`(R1)+`control/mod.rs`(R2)+`control/client.rs`(R3) control client　依赖 E3 契约　判据 `FC10/FC12`　回退：回退 control/ 与 R1　三值：`未闭合`

### 波次 W3（P3）

- [ ] **`B2`**：新增 `EurekaWindowRegistry.ts`（N4）+ `WindowService.ts` 登记段（M2）+ `TrayService.ts` hide 段（M1）　依赖 A2、B1　判据 `FC3/FC4/FC9`　回退：回退 M1/M2/N4 区段　三值：`未闭合`
- [ ] **`E1`**：module16 `command.rs`(R4)/`app.rs`(R5)/`modal.rs`(R6)/`layout.rs`(R7) 二选一退出　依赖 E2、E3（E2 control client 就绪后）　判据 `FC10/FC11`　回退：回退 R4–R7、恢复单一 `Intent::Quit`　三值：`未闭合`

### 波次 W4（P4）

- [ ] **`D1`**：`TrayService.ts` show 段（M1）+ `EurekaWindowRegistry.ts` `showAll`（N4）　依赖 B2　判据 `FC4/FC5`　回退：回退 show 段　三值：`未闭合`
- [ ] **`C4`**：`index.ts`（M3：bootstrap 初始化 N1–N6 + before-quit/will-quit）+ `IpcChannel.ts/.js`（C1/C2）+ preload（C3/C4）　依赖 A2/B1/B2/C2/E3（**不含 D1**，与 D1 写面不相交 → 同波并行）　判据 `FC6/7/8`　回退：回退 M3/IPC 区段　三值：`未闭合`

> 勾选至多表示**动作完成**；**闭合须证据**（见 `checklist.md`）。当前全部为**未闭合/未开始**。

## 三、[P] 并行合法性依据（可复算，对齐 `topology.md §四/§五`）

| 组 | 依据 |
|---|---|
| `P1`(W1) | A1=N3 / B1=N6+M2.close+i18n / C1=N2+M4 / C3=start_dev.py / E3=N5+M5+M6 → 写面两两不相交；无内部严格依赖（A1→A2、C1/C3→C2、E3→E2 均在后续波）；装置可共存（vitest+python）→ 逐对复算通过（MIS-1 宽 5） |
| `P2`(W2) | A2=M1+N7/N8 / C2=N1 / E2=module16 control → 两两不相交；A1/C1/C3/E3 已完成；E2 依赖 E3（W1）→ 就绪 |
| `P3`(W3) | B2=`TrayService.ts`(M1 hide)+`WindowService.ts`(M2 登记)+`EurekaWindowRegistry.ts`(N4)；E1=module16 `ui/{command,modal,layout}.rs`+`app.rs` → 写面**两两不相交**（cherry 主进程 vs module16 Rust）；B2 依赖 W2(A2)/W1(B1)、E1 依赖 W2(E2)/W1(E3) 均已完成 → **同波并行合法** |
| `P4`(W4) | D1=M1(show 段)+N4(showAll)；C4=M3+IPC+preload → D1/C4 写面**两两不相交**；D1 依赖 B2(W3) 完成、C4 依赖 A2/B1/B2/C2/E3 均已完成；无 D1↔C4 严格依赖 → **同波并行合法** |

## 四、逐次委派台账（逐次委派一行，字段不可删减）

> `actual agent id` **本轮规划叶未启动**，保持「待回填（启动后由主线程/拉起方填入真实 task_id）」；**禁止填状态描述、禁止编造 ID**。主线程内联执行注明「主线程（非 subagent）」。组级包 owner 无组级层填 `—`。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 组级包 owner | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|---|
| `A1` | P1 | general | BackendHealthService | topology §九 A1 | `EurekaBackendHealthService.ts` | `note.md` | — | 删除 N3 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| `B1` | P1 | general | ExitConfirm + close 路由 | topology §九 B1 | `EurekaExitConfirmService.ts`+M2+i18n | `note.md` | — | 回退 M2/i18n | 待回填（同上） | 未开始 |
| `C1` | P1 | general | InstanceCensus | topology §九 C1 | `EurekaInstanceCensus.ts`+M4 | `note.md` | — | 删除 N2/M4 | 待回填（同上） | 未开始 |
| `C3` | P1 | general | 精确 stop 入口 | topology §六 (d) | start_dev `--exclude-pid` + 核实记录 | `note.md §四` | — | 回退 start_dev | 待回填（同上） | 未开始 |
| `E3` | P1 | general | ControlEndpoint + env | topology §九 E3 | `EurekaControlEndpoint.ts`+M5/M6 | `note.md` | — | 回退 N5/M5/M6 | 待回填（同上） | 未开始 |
| `A2` | P2 | general | TrayService + 图标 | topology §九 A2 | M1 + N7/N8 | `note.md` | — | 回退 M1 | 待回填（同上） | 未开始 |
| `C2` | P2 | general | ExitOrchestrator | topology §九 C2 | `EurekaExitOrchestrator.ts` | `note.md` | — | 删除 N1 | 待回填（同上） | 未开始 |
| `E2` | P2 | general | TUI control client | topology §九 E2 | `src/control/*` + R1 | `note.md` | — | 回退 control/ | 待回填（同上） | 未开始 |
| `B2` | P3 | general | WindowRegistry + hide | topology §九 B2 | `EurekaWindowRegistry.ts`+M1/M2 | `note.md` | — | 回退 M1/M2/N4 | 待回填（同上） | 未开始 |
| `E1` | P3 | general | TUI 二选一 | topology §九 E1 | module16 R4–R7 | `note.md` | — | 回退 R4–R7 | 待回填（同上） | 未开始 |
| `D1` | P4 | general | expand/showAll | topology §九 D1 | M1 show 段 + N4 showAll | `note.md` | — | 回退 show 段 | 待回填（同上） | 未开始 |
| `C4` | P4 | general | bootstrap/wiring/IPC | topology §九 C4 | M3 + IPC/preload | `note.md` | — | 回退 M3/IPC | 待回填（同上） | 未开始 |
| `G2` | — | 主线程（非 subagent） | closeout 全局同步（[V] 后更新 current-note 七字段） | — | current-note 七字段更新 | `current-note.md` | — | 未过 G2 不得宣称全局闭合 | 主线程（非 subagent） | 未开始 |

### 4.1 规划节点台账（本轮；主线程回填）

| 阶段标签 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|
| `PLAN-1`（spec 锻造） | general | 四锚锻造（首节点；只写 spec.md 后被中断） | `spec.md` | `.eureka/specs/gui-tray-lifecycle/spec.md` | **缺失（任务中断，无可捕获 task_id）** | 中断（spec.md 已落，余锚未落） |
| `PLAN-2`（续接补全） | general | 补全 topology/tasks/checklist/note（不重做 spec） | `topology.md`/`tasks.md`/`checklist.md`/`note.md` | 同目录 | `ses_dbfde7d31ffeY7ogzMuIg1vbhE` | 已完成（四锚草案；未越级闭合） |
| `RV-1`（GN-004 独立观察） | GN-004 | L2 四锚前置独立审 | GN-004 反馈（HARD+CAUTION+SOFT） | 本文件 + `note` 审查记录 | `ses_dbfd6f18effedq1pXSezoyMwib` | 已完成（H1 HARD → 须修正完整重审） |
| `REV-2`（修正续接） | general | 按 GN-004 H1/C1–C4/S1–S5 修正四锚（不执行） | 修正后四锚草案 | 本目录 | `ses_dbfd1ec39ffe6iXSgc0i1gUT6T` | 已完成（修正落盘；待主线程完整重审） |
| `RV-2`（GN-004 完整重审） | GN-004 | v2 四锚完整重审 | GN-004 反馈（N1 HARD + N2–N6） | 本文件 + `note` 审查记录 | `ses_dbfc80559ffexivne3BvaXBdNx` | 已完成（N1 HARD → 须修正后再完整重审） |
| `REV-3`（N1–N6 修正续接） | general | 按 RV-2 的 N1(HARD)+N2–N6 修正四锚（不执行） | 修正后四锚草案 | 本目录 + `note §十` | `ses_dbfc02f7dffeNZHCf0doPfION0` | 已完成（修正落盘；待主线程完整重审） |
| `RV-3`（GN-004 完整重审） | GN-004 | v3 四锚完整重审 | GN-004 反馈（CAUTION 无 HARD；G-1/G-2/G-3） | 本文件 + `note` 审查记录 | `ses_dbfb5186effeTyDRjztT7XOur2` | 已完成（无 HARD → 补 G-1/G-2/G-3 后 [V]） |
| `REV-4`（G-1/G-2/G-3 冻结前收尾） | general | 补 selfIsOnly 红先证夹具 + FC11/12 承载对齐 + FC13 test-hook 断言 | 收尾四锚草案 | 本目录 + `note §十一` | `ses_dbfaf2761ffedNt0ton4utJZF1` | 已完成（无 HARD；待主线程提呈 [V]） |

## 五、任务依赖

- **外部**：module16 现有 crate 可构建；`start_dev.py`/standalone 可运行；cherry 主进程 vitest 通道可用（§4.9）。
- **内部严格链**：`A1 → A2`；`C1 → C2`；`C3 → C2`；**`E3 → E2 → E1`**（E1 依赖 E2 的 control client，E2 依赖 E3 契约/env/端点/descriptor）；`{A2,B1,B2,C2,E3} → C4`；`B2 → D1`。
- **同文件串行**：`A2 → B2 → D1`（M1/N4）；`B1 → B2`（M2）。
- **门（[V]）**：V1 四锚定稿（GN-004 无 HARD 后人类确认）；V2 共享核/桥/guardian 归属与 kill 边界上线前；V3 `cherry-write-surface.md` 追加授权。
- **三段交接**：由 `spec.md §十` + `note.md` 承载。

## 六、双通道测试计划（缺通道 B = 计划不完整，不得执行）

> 唯一入口 = `test_reports/_harness/test_entry_adapter.py`（§4.13）。每条判据→证据映射指向 `checklist.md` 的 FC 编号。**红先证（两跑制）**：RED = 反事实断言期望 `AssertionError`；GREEN = 正向断言通过；两跑同时成立方判「非恒真」。

### 6.1 通道 A（过饱和机械化）

| 工作包 / 波次 | 通道 A 用例 | FC |
|---|---|---|
| A1 | `EurekaBackendHealthService` 单测：healthz 200/404/超时/双后端组合 → orange/gray 事件；红先证（把 200 判灰） | FC1 |
| C1 | `EurekaInstanceCensus` 夹具：`state`/`runtime_ports`/`live owner` 组合 → `aliveCount/isolation/ownership/selfIsOnly`（`selfIsOnly = (aliveCount==1 && !hasUnverifiable && self∈alive && candidateSetComplete)`）期望 scope；红先证（把 shared 判 full）。**selfIsOnly 四条件 AND 四 RED 夹具（每条断言「应判单实例」必须失败 → 期望 `multi` 且共享面不入 kill 集）**：① `aliveCount==1` 但 `hasUnverifiable=true`；② `self∉alive`（self 不在 alive 集）；③ `candidateSetIncomplete=true`（即 `candidateSetComplete=false`）；④ `aliveCount==2`。**GREEN**：四情形均输出 `multi` 且共享面不在 kill 集；反之 `aliveCount==1 && !hasUnverifiable && self∈alive && candidateSetComplete` → `single`（仅此时共享面可入 kill 集）。口径与 `topology §六(a)`/§九 C1 brief 逐字一致 | FC14 |
| C2 | `EurekaExitOrchestrator` 决策树：单/多/SI × owned/shared × exclude-pid 有无 → 期望 kill 集；红先证（shared 下把共享核列入 kill） | FC6/7/8/13/14 |
| B1/B2/D1 | `EurekaExitConfirmService` 构造器三选项文案单例；`WindowRegistry` hide/showAll 幂等；红先证（X 与托盘文案不等） | FC3/4/5/9 |
| E3 | `EurekaControlEndpoint`：token 鉴权 401/200、descriptor 落盘、`/control/system-quit` 回调 C2；红先证（无 token 允许） | FC10 |
| C3 | 静态断言**枚举全部按名 kill 形态**无命中（`taskkill /IM`、`Stop-Process -Name`、`pkill -f`、`wmic process where name=`、`Get-Process … \| Stop-Process` 按名、psutil `name=` 匹配）+ **kill 全路径含精确 PID 正向证明**（遍历所有 kill 调用点断言携带精确 PID/端口 owner 或 `--stop` 入口）+ **测试钩子不可达断言**：非 test env（`EUREKA_TEST_HOOKS != 1`）下 `eureka.test.*` / `eureka.tray.invoke` / `eureka.exit.request` 不可达（不注册 / 拒绝，与 `spec §A.3` 一致）；`--stop --exclude-pid` 参数解析单测 | FC13 |
| E1/E2 | cargo test：`Intent` 二选一映射、spawned 仅当前、control client 失败诚实返回；红先证（spawned 出现系统退出项） | FC10/11/12 |

### 6.2 通道 B（非人工点选驱动 → 端到端行为链 → 逐环机判）

> **驱动纪律（C4）**：X 关闭 / 托盘退出 / 彻底退出 **不得以人工点选充当通道 B**；必须经 `EurekaControlEndpoint` / IPC **模拟用户动作注入**（见下方驱动与自检锚点）。**纯 UI 形态项**（窗口可见性布局 / 托盘图标渲染外观）显式标「**纯 UI 形态类，允许 UI 手法单独收口**」；其余端到端行为链必须走注入 + 逐环机判。

| 工作包 / 波次 | 通道 B 触发路径（注入）+ 机判 + 器械自检锚点 | FC |
|---|---|---|
| A1/A2 | 起单实例 → 经 IPC 停后端（bridge/kernel）→ 抓托盘图标资源名 + healthz 探针（前后快照）；器械自检：主进程自省端点 `eureka.tray.describe()` 返回 tray 对象计数 > 0 且 `iconResourceName` 锚点命中 | FC1 |
| A2 | 起 N 实例 → 自省端点枚举 `Tray`（`TrayService` 暴露 `listTrayObjects()` / `trayRegistry.size`）+ 逐个 `getToolTip()` 文本清单；断言计数=N 且 tooltip 含实例标识、互不重复 | FC2 |
| B1/B2/D1 | 注入 X 关闭（`eureka.test.requestClose(windowId)`）/ 托盘退出（`eureka.tray.invoke('quit')`）两入口各一次 → 框体文案比对；选隐藏 → hide 前后进程表+端口 owner 快照 diff 空、窗口 `isVisible=false`（`eureka.window.describe()` 或 CDP 主进程 eval `BrowserWindow.getAllWindows().map(w=>w.isVisible())`）；选展开 → `isVisible=true`、进程不变；选取消 → 全不变 | FC3/4/5/9 |
| C1-C4 | **彻底退出驱动**：注入 `eureka.exit.request(scope)` 或控制端点 `POST /control/system-quit`（token）；**单实例**：退出 → PID/端口快照清空、`--stop` 证据日志；**多实例**：双实例一退一留，共享口 owner 不变、留者 healthz 仍 200；**SI**：独占面全停、共享口不变；器械自检：编排日志锚点含 scope + kill 集 + 精确 PID | FC6/7/8 |
| C3 | 执行日志含精确 PID（kill 全路径精确 PID 正向证明）；对构造场景确认无按名 kill 痕迹（静态枚举见 §6.1） | FC13 |
| E1/E2/E3 | TUI 内注入 `/quit` 两路：只关 TUI（后端继续）/ 彻底关（经控制端点→Electron 动态策略）；spawned 无系统退出项；停控制端点后触发彻底关 → 后端 PID 不变 + 诚实提示；器械自检：控制端点收件日志 + 后端 PID 快照 | FC10/11/12 |

**驱动与自检锚点（C4）**：
- 驱动入口：`EurekaControlEndpoint` `POST /control/system-quit`（token）/ 测试 env 开启的 IPC 自省端点（`eureka.test.requestClose` / `eureka.tray.invoke` / `eureka.exit.request`）——**仅 `EUREKA_TEST_HOOKS=1` 开启，生产禁用；写面逐文件列名见 `spec §附录A.3`（不泛化）**。
- 器械自检锚点（观测动作确实发生，任一缺失即 `当前不可判定`）：① 主进程自省端点 `eureka.test.describe()`（返回 tray/window/exit 状态）；② 日志锚点（`EurekaExitOrchestrator` 记录 scope + kill 集 + `--stop` PID）；③ CDP 主进程 `eval`（`BrowserWindow.getAllWindows().map(w=>w.isVisible())` / tray 旁路）。

**红线**：
- **器械自检**：报红/绿前须提交「观测动作确实发生」证据（reload → `timeOrigin` 变化；DOM → 锚点命中 >0；注入 → 核侧可检索；进程 → PID/端口 owner 一致）；不成立 → `当前不可判定`。
- **红先证两跑**：见 §六 导语。
- **行为系统必须走提示词注入范式**：不得以 UI 点选代替通道 B（纯 UI 形态类验证除外）。
- **单轮 ≤5min**；超墙未获批 = P0 事故。

## 七、追加批（append-only）

> 新工作以**新批次**入场（自带闭合判据 / 负责人 / 回退点），不污染既有闭合；追加不覆写。

| 批次 | 内容 | 前置门 | 产物 / 证据 |
|---|---|---|---|
| （暂无） | 执行期若发现新共享面/新失败类别，按追加批入场 | 现有闭合不受影响 | 追加四锚 + 证据 |

## 八、交接（三段，强制）

- **(1) 工程过程**：读 spec/模板 → 只读取证 → 定档 L2 → 拆 12 点/4 波 → 双通道计划落盘（未执行）→ 台账占位。
- **(2) 交接状态**：执行面草案完成 · 12 点全部 `未闭合/未开始` · 三值 = `已闭合`（2026-12-19 人类指令推进；历史「未闭合」记录保留见上）。
- **(3) 最终结果**：4 波批次 + [P] 组 + 依赖/回退 + 委派台账（ID 待回填）+ 双通道测试计划（含红先证）齐备；未闭合项见 `note.md §二`；接续入口 = 主线程自检 → GN-004 → 人类 `[V]`。
