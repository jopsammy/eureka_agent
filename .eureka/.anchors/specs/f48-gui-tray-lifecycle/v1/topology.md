# `gui-tray-lifecycle` · 结构面（topology.md）

> **锚位**：四锚点之「结构面」（定形 = `spec.md` / 结构 = 本文件 / 执行 = `tasks.md` / 证据 = `checklist.md`）。
> **定位**：承载**工作图 / 点级矩阵 / 冲突图 / 最大独立集 / 决策表 / 委派结构 / 调度设计 / 逐点 brief / 回退 / 证据落点**。读者 = 调度者、独立审查方。
> **生命周期**：**滚动（高频变）**；变更走 append 区，不覆写已闭合结论。
> **来源**：本文件由规划续接节点只读取证产出，**不动 `spec.md`**；`spec.md §十` 引用的「决策表 (a)-(d)」落本文件 **§六**。三值 = `未闭合`（待 GN-004 无 HARD → 人类 `[V]` → Homura 固定）。

## 〇、单元定位

`gui-tray-lifecycle` 把「人类感知（托盘/确认框/TUI 退出提示）」与「后台真实进程（核/桥/guardian/AEP/HSG）」在**单实例 / 多实例(shared) / 深隔离(SI, full)** 三种情形下对齐，并用**精确 PID / 端口 owner / 既有 `--stop`** 实现语义正确的退出——绝不按进程名 kill（J1）、多实例绝不误杀共享面（J2）、SI/单实例退干净（J3/J4）、隐藏不杀进程（J5）。它是一个整体方案，因为退出决策必须同时依赖「活实例计数 + isolation + owned/shared 归属」三类判定的**同一口径**，任何单件都无法独立给出安全退出语义。

## 一、工作图总览

- **根**：`gui-tray-lifecycle`（eureka 感知与退出治理）
- **分支（闭包单元）**：`A 健康与托盘感知` / `B 统一退出确认与隐藏` / `C 退出作用域决策与精确 kill` / `D 展开还原` / `E TUI 二选一退出`
- **当前工作包层（单点工作包）**：**`12` 个**（A1/A2 · B1/B2 · C1/C2/C3/C4 · D1 · E1/E2/E3）
- **可选叶层**：C2/E1 若单包超上下文上界，可再下钻为叶（见 §七）；不改变 N=12 的计数。

```mermaid
flowchart TD
  ROOT["gui-tray-lifecycle"]
  A1["A1 BackendHealth"] --> A2["A2 TrayService+图标"]
  B1["B1 ExitConfirm+WindowService.close"]
  B2["B2 WindowRegistry+hide"]
  D1["D1 expand/showAll"]
  C1["C1 InstanceCensus"]
  C3["C3 精确stop入口(start_dev/standalone)"]
  C2["C2 ExitOrchestrator"]
  E3["E3 ControlEndpoint(TS)+env注入"]
  E1["E1 TUI 命令/二选一UI"]
  E2["E2 TUI control client"]
  C4["C4 bootstrap/wiring+IPC"]
  ROOT --> A1
  ROOT --> B1
  ROOT --> C1
  ROOT --> C3
  ROOT --> E1
  ROOT --> E3
  A1 --> A2
  A2 -.同文件M1.-> B2
  B1 -.同文件M2.-> B2
  B2 --> D1
  C1 --> C2
  C3 --> C2
  E3 --> E2
  E2 --> E1
  A2 --> C4
  B1 --> C4
  B2 --> C4
  C2 --> C4
  E3 --> C4
```

**图例**：实线 = 严格依赖边；虚线 = 同文件写面串行边（非逻辑依赖）；**ROOT→子节点 = 包含边（非依赖边）**；装置调度边不入图（见 §八）。

**拟委派树清单**：

```
根 gui-tray-lifecycle
 ├─ 分支 A 健康与托盘感知（写面：N3 / M1(icon,tooltip,menu,quit) / N7,N8）
 │    ├─ A1 BackendHealthService
 │    └─ A2 TrayService + 图标 + tooltip
 ├─ 分支 B 统一确认与隐藏（写面：N6 / M2 / N4 / M1(hide/expand 段) / i18n）
 │    ├─ B1 ExitConfirmService + WindowService.close 路由
 │    └─ B2 WindowRegistry + hide-to-tray（依赖 A2/B1 的同文件写面）
 ├─ 分支 C 退出作用域与精确 kill（写面：N2/M4 / N1 / start_dev.py / M3+IPC）
 │    ├─ C1 InstanceCensus
 │    ├─ C3 精确 stop 入口核实/改造
 │    ├─ C2 ExitOrchestrator（依赖 C1+C3）
 │    └─ C4 bootstrap/wiring（集成收口；与 D1 同波并行，写面不相交）
 ├─ 分支 D 展开还原（写面：M1(show 段) / N4(showAll)）
 │    └─ D1 expand
 └─ 分支 E TUI 二选一退出（写面：module16 src / N5+M5+M6；依赖链 E3→E2→E1）
      ├─ E3 ControlEndpoint(TS)+env 注入（N5/M5/M6；最上游契约）
      ├─ E2 control client（R1/R2/R3；依赖 E3）
      └─ E1 command/UI 二选一（R4/R5/R6/R7；依赖 E2 的 control client）
```

## 二、从交付物反推拆点

**第 1 步 列交付物**（从 `spec.md §三` FC1–FC14 与 `§五` 输出契约反推）：

| 交付物（spec 引用） | 候选点 |
|---|---|
| N3 BackendHealthService（FC1） | A1 |
| M1 TrayService + N7/N8 图标（FC1/FC2） | A2 |
| N6 ExitConfirmService + M2 close + i18n（FC3/FC9） | B1 |
| N4 WindowRegistry + hide + M1 hide 段（FC3/FC4/FC9） | B2 |
| N2 InstanceCensus + M4 只读描述（FC14；+FC6/7/8 载体） | C1 |
| N1 ExitOrchestrator（FC6/7/8/13/14） | C2 |
| P1 start_dev `--stop`/`--exclude-pid` + P2/P3/P4 核实（FC6/7/8/13） | C3 |
| M3 index.ts bootstrap + IPC/preload（FC6/7/8） | C4 |
| N4 showAll + M1 show 段（FC4/FC5） | D1 |
| module16 R4/R5/R6/R7 二选一（FC10/FC11） | E1 |
| module16 R1/R2/R3 control client（FC10/FC12） | E2 |
| N5 ControlEndpoint + M5/M6 env 注入（FC10；E3 端点/故障源） | E3 |

**第 2 步 闭合检验**：12 个候选点均写出独立闭合判据（见 §三第 7 列），且每点至少承载一条 FC（见 `checklist.md §一` 双向覆盖）。

**第 3 步 粒度双界（E1）**：
- `L_min` = 可独立判定并可机判取证的语义单元（例：Census 对夹具输出正确 scope；Orchestrator 对夹具决策树输出正确 kill 集）。
- `S` = 单上下文可稳定完成的量。`C2 ExitOrchestrator` 与 `E1 TUI 二选一` 是本层最大包；若实测超出单上下文上界，在**不改 N=12 计数**前提下按 §七「可选叶层」下钻。
- 各点均落在 `[L_min, S]`。

**第 4 步 冲突面标注**：→ §三 六列矩阵。

**良构点五标准核对**：①有独立闭合判据 ✓；②产出可交付（具体文件/资产）✓；③写面单一或已声明（M1/M2/N4 多点共享已在 §四声明串行）✓；④上下文可隔离（每点可写 brief）✓；⑤粒度在界内 ✓。

## 三、点级矩阵（六列）

| 点 | 写面（文件 / 函数 / 区段） | 装置 | 验证批次 | 依赖 | 上下文 | **独立闭合判据** |
|---|---|---|---|---|---|---|
| **A1** | `src/main/services/EurekaBackendHealthService.ts`（新增 N3） | 主进程 vitest（L1） | VB-1 | 无（读 `EurekaRuntimeManager.status/handles`） | 可隔离 | 当后端 healthz 200（kernel 或 bridge 任一可达）→ 发 `orange` 事件；二者皆不可达 → `gray`；切换在 ≤1 轮询周期，夹具探针可复算（FC1） |
| **A2** | `TrayService.ts`（M1：`createTray`/`updateTray`/`updateContextMenu`/`quit`）+ `build/tray_icon_eureka_{orange,gray}.png`（N7/N8） | 主进程 vitest + live tray（MDLT） | VB-1, VB-Live-1 | A1（消费 health 事件） | 可隔离 | 当 health 事件到达 → 托盘图标资源名切橙/灰且 tooltip 含实例标识；夹具断言图标选择函数（FC1/FC2） |
| **B1** | `EurekaExitConfirmService.ts`（N6 新增）+ `WindowService.ts`（M2：`setupWindowLifecycleEvents` 的 `close` 段）+ i18n `I1/I2/I3` | 主进程 vitest | VB-1 | 无严格（自含 dialog 构造器） | 可隔离 | 当 X 关闭或托盘退出触发 → 调用**同一**确认构造器，返回三选项且文案 = 托盘退出文案（单例断言 + 两入口 MDLT 比对，FC3/FC9） |
| **B2** | `EurekaWindowRegistry.ts`（N4 新增）+ `WindowService.ts`（M2：主/mini 创建处登记段）+ `TrayService.ts`（M1：hide 段与「展开」按钮态） | 主进程 vitest + live（MDLT） | VB-1, VB-Live-1 | A2（M1 同文件串行）、B1（M2 同文件串行） | 可隔离 | 当选「隐藏到托盘」→ 全部已登记窗口可见性=false、后台 PID/端口快照**不变**、托盘菜单变「展开」（FC4） |
| **C1** | `EurekaInstanceCensus.ts`（N2 新增）+ `EurekaRuntimeManager.ts`（M4：`status`/`handles` 邻近新增只读 `describeOwnership`/`resolvedUrl`） | 主进程 vitest（夹具） | VB-1 | 无（读 state + runtime_ports + live owner） | 可隔离 | 当输入夹具（state/runtime_ports/live owner）→ 输出 `{aliveCount, isolation, ownership, selfIsOnly}` 与决策表 (a)(b)(c) 一致；红先证两跑（FC14；+FC6/7/8 载体） |
| **C2** | `EurekaExitOrchestrator.ts`（N1 新增） | 主进程 vitest（决策树）+ live（MDLT） | VB-1, VB-Live-2/3/4 | C1（census）、C3（stop 入口） | 可隔离 | 当 scope 决策输入（单/多/SI + 归属）→ 输出精确 kill 集（PID/入口清单）符合 (d)；夹具决策树全分支 PASS，红先证（FC6/7/8/13/14） |
| **C3** | `start_dev.py`（P1：argparse `--stop` 增 `--exclude-pid` + `cmd_stop`/`_stop_instance`/`_run_guard_stop` 透传）+ P2/P3/P4 只读核实 | Python CLI（dry/status） | VB-1, VB-Live-2/3/4 | 无（既有 `--stop` 已存在） | 可隔离 | 当 `--stop --exclude-pid <self>` → 不杀发起 Electron 而停本实例栈；三 standalone `--stop` 精确停核/桥/f34；静态断言无按名 kill（FC6/7/8/13） |
| **C4** | `src/main/index.ts`（M3：bootstrap 初始化 N1–N6 + `before-quit`/`will-quit`）+ `IpcChannel.ts/.js`（C1/C2）+ `preload/index.ts`/`preload.d.ts`（C3/C4） | 主进程 vitest + live（集成） | VB-1, VB-Live-2/3/4 | A2、B1、B2、C2、E3（集成最后） | 可隔离 | 当 app ready → N1–N6 实例化且常驻托盘；`before-quit` 调 C2 编排并按 scope 精确停；`will-quit` 清理控制端点（FC6/7/8） |
| **D1** | `TrayService.ts`（M1：show 段与按钮态回切）+ `EurekaWindowRegistry.ts`（N4：`showAll`） | 主进程 vitest + live（MDLT） | VB-1, VB-Live-1 | B2（M1/N4 同文件串行） | 可隔离 | 当选「展开」→ 全部已登记窗口可见性=true、后台进程/端口不变、菜单回切「隐藏」（FC4/FC5） |
| **E1** | module16 `src/ui/command.rs`（R4：`Intent::QuitCurrent`/`QuitSystem`、命令表、`dispatch`）+ `app.rs`（R5）+ `ui/modal.rs`（R6：多选项）+ `ui/layout.rs`（R7：键位路由） | cargo test + live TUI（MDLT） | VB-TUI | E2（control client）/E3（控制端点契约） | 可隔离 | 当 root/root_gui 下 `/quit` → 弹「只关当前 TUI / 彻底关 eureka 系统」二选一；spawned 仅「只关当前 TUI」；复用既有 `decision::root_spawned`（FC10/FC11） |
| **E2** | module16 `src/main.rs`（R1：`mod control;`）+ `src/control/mod.rs`（R2 新增）+ `src/control/client.rs`（R3 新增） | cargo test + live TUI（故障注入） | VB-TUI | E3（URL/token/descriptor 契约） | 可隔离 | 当控制端点 200 + token 合法 → POST `/control/system-quit`；不可达/鉴权失败 → **不 kill**、仅关当前 TUI + 诚实提示（FC10/FC12） |
| **E3** | `EurekaControlEndpoint.ts`（N5 新增：127.0.0.1 + token + descriptor + `/control/system-quit`）+ `EurekaTuiLauncher.ts`（M5：env 注入 + TUI 窗口登记）+ `EurekaInstanceLauncher.ts`（M6 可选：tag/isolation env） | 主进程 vitest + live（MDLT） | VB-1, VB-TUI | 无（对 E1/E2 是上游契约） | 可隔离 | 当端点起于 127.0.0.1 → descriptor 落盘、token 鉴权生效、收 `/control/system-quit` 后回调 C2；未授权请求 401（FC10；E3 为端点/故障源，FC11=E1、FC12=E2 不单独承载） |

> **六列填满，不得留「待定」**——空列即 A2 判据不成立。

## 四、冲突图（边型四分类）

### 4.1 边分类

| 关系 | 点对 | 边型 | 处理 |
|---|---|---|---|
| 严格依赖（health→tray） | `A1 → A2` | 串行边 | 阻断性门禁 |
| 严格依赖（census→orchestrator） | `C1 → C2` | 串行边 | 阻断性门禁 |
| 严格依赖（stop 入口→orchestrator） | `C3 → C2` | 串行边 | 阻断性门禁 |
| 严格依赖（endpoint→client） | `E3 → E2` | 串行边（接口契约） | 阻断性门禁（契约冻结后） |
| 严格依赖（client→TUI command） | `E2 → E1` | 串行边（真实代码依赖：E1 UI 调用 E2 control client） | 阻断性门禁（E2 就绪后） |
| 共享写面（同文件 `TrayService.ts`） | `A2 ↔ B2 ↔ D1` | **串行边** | 令牌：A2 → B2 → D1 |
| 共享写面（同文件 `WindowService.ts`） | `B1 ↔ B2` | **串行边** | 令牌：B1 → B2 |
| 共享写面（同文件 `EurekaWindowRegistry.ts`） | `B2 ↔ D1` | **串行边** | 令牌：B2 → D1 |
| 共享装置（module16 同 crate 编译） | `E1 ↔ E2` | **调度边** | cargo build 令牌（可分头写码，构建/测试串行） |
| 集成依赖 | `A2/B1/B2/C2/E3 → C4` | 串行边 | C4 最后集成门禁 |
| 无关系 | `A1,C1,C3,E3` 组内 | 并行边 | 进入独立集 |

### 4.2 冲突图

```
A1 ──(严格)── A2 ══(M1 串行)══ B2 ══(M1/N4 串行)══ D1
B1 ══(M2 串行)══ B2
C1 ──(严格)── C2
C3 ──(严格)── C2
E3 ──(严格)── E2 ──(严格)── E1
E1 ══(cargo 调度)══ E2
{A2,B1,B2,C2,E3} ──(严格集成)── C4
```

## 五、最大独立集（MIS）+ 宽度声明

```
MIS-1 = { A1, B1, C1, C3, E3 }        （5 点）
MIS-2 = { A2, C2, E2 }                （3 点）
MIS-3 = { B2, E1 }                    （2 点）
MIS-4 = { D1, C4 }                    （2 点；C4 按自身依赖声明无 D1 依赖、写面不相交 → 与 D1 同波并行，无第五波）
```

- **逐对复算（MIS-1）**：
  - 写面：A1=N3；B1=N6/M2/i18n；C1=N2/M4；C3=start_dev.py；E3=N5/M5/M6 —— **两两不相交** ✓。
  - 严格依赖：MIS-1 内部无（A1 的继任 A2、C1 的继任 C2、C3 的继任 C2、E3 的继任 E2 均在下一波）✓。
  - 装置：A1/B1/C1 主进程 vitest 可共存；C3 Python 独立；E3 主进程 —— 可共存（live 窗口另排见 §八）✓。
  - **E1 为何不在 MIS-1**：N1 采纳方案 **(B) 承认真依赖**——E1 的 UI 要调用 E2 的 control client，故 E1 依赖 E2 代码，E2 依赖 E3 的契约/env/端点/descriptor ⇒ 依赖链 **E3→E2→E1**；E1 必须落 E2 之后的波（MIS-3）。
- **逐对复算（MIS-2）**：A2=M1/N7/N8；C2=N1；E2=module16 control —— 两两不相交 ✓；依赖 A1/C1/C3/E3 均已完成 ✓。
- **逐对复算（MIS-3 = {B2, E1}）**：B2=`TrayService.ts`(M1 hide)+`WindowService.ts`(M2 登记)+`EurekaWindowRegistry.ts`(N4)；E1=module16 `ui/{command,modal,layout}.rs`+`app.rs` —— **两两不相交** ✓（cherry 主进程 vs module16 Rust）；依赖 B2 需 A2(W2)/B1(W1)、E1 需 E2(W2)/E3(W1) 均已完成 ✓；装置 B2 主进程 vitest+live / E1 cargo+live TUI 可错峰共存 ✓。故 B2 与 E1 **同波并行 W3**。
- **逐对复算（MIS-4 = {D1, C4}）**：写面 D1=`TrayService.ts`(M1 show 段)+`EurekaWindowRegistry.ts`(N4 showAll)；C4=`index.ts`(M3)+`IpcChannel.ts/.js`+preload —— **两两不相交** ✓；严格依赖 C4 声明={A2,B1,B2,C2,E3}（**不含 D1**）、D1 声明={B2}，二者均已在 W2/W3 完成，**无 D1↔C4 严格依赖** ✓；装置均主进程 vitest+live（错峰窗口）可共存 ✓。故 D1 与 C4 **并行同波 W4**（无第五波）。
- **B4 取最大核对**：MIS-1 是否还有可加的点？B2 需 A2(MIS-2)+B1，C2 需 C1/C3 且与 A2 无冲突但 A2 在 MIS-2，D1 需 B2，C4 需 A2/B1/B2/C2/E3 集成（**D1 不为其依赖**），E1 需 E2(MIS-2)。无「无冲突却被拆到不同波」的点 → 宽度未被人为缩窄。**MIS-1=5 为当前结构最大值**（受 E3→E2→E1 依赖链与 M1/M2 串行链约束；E1 因承认真依赖无法提前到 W1）；**总波次 = 4**，点数 5+3+2+2 = 12。

> **宽度声明**：结构可并行宽 = **5**（MIS-1；诚实声明，不再保留 6）；实际宽度 = min(5, 主线程调度注意力, 失效隔离, 资源护栏 §4.15/§4.16)。规划阶段不 spawn；执行阶段按资源门收窄（如 live 批强制串行窗口）。

## 六、决策表（关键；`spec.md §十` 引用）

> 每点给「结论 / 依据 / 残余风险 / 重开条件」。落地承载体 = `EurekaInstanceCensus`(C1) + `EurekaExitOrchestrator`(C2) + `start_dev.py`(C3)。本表是**方案定稿基线**，非执行结果。

### (a) 活实例计数判据与算法（含 H1 失效安全不变量 + TOCTOU 防护）

- **存活定义（H1 明确）**：`alive` = **该实例的 Electron 壳进程（`state.pid`）本身存活**，**不是「端口被占用」**：
  - 残留 child 进程持有端口、壳进程已死 → 判 **dead**（不得判活）；
  - 壳进程存活、端口瞬时未绑定 → 判 **alive**（不得因端口缺失判死）；
  - 端口 owner 仅作**归属佐证**（定位/交叉核对 owned/shared），**不作存活定义**；
  - 壳 PID 存活须带身份校验（cmdline/启动时间）防 PID 复用，不得只判「PID 存在」。
- **结论**：`aliveCount` = 对 `test_reports/instances/*/start_dev_state.json` 逐候选，**以 Electron 壳 PID 存活为主判、live 端口 owner 为归属佐证**（事实面优先，state 仅候选）。
  - 算法：① 枚举每实例目录读 `start_dev_state.json`；② 过滤 `status ∈ {stopped, absent}` 与空/缺 `pid`；③ 对 `state.pid` 做**壳进程存活 + 身份校验**：存活且身份符合 → alive；壳死（含端口仍被残留 child 占用）→ **dead**；身份不可核实 → **`unverifiable`**；④ 以 `ports.{vite,api,cdp}` 解析监听 owner 作**归属佐证**（不用于定存活）；⑤ `aliveCount = Σ(alive)`；**`selfIsOnly = (aliveCount==1 && !hasUnverifiable && self∈alive && candidateSetComplete)`**——与失效安全不变量 AND，四项任一不满足即 **不**为 `selfIsOnly`（**禁止仅凭 `aliveCount==1` 判单实例**）。
    - 其中 `hasUnverifiable` = 存在步骤 ③ 的 `unverifiable` 候选；`self∈alive` = 本实例自身 `state.pid` 被判 alive（非 dead/unverifiable）；`candidateSetComplete` = 实例目录枚举完整（无读取失败 / 无权限缺口 / 无缺失候选）。
  - 归属口径：`runtime_ports*.json` 与实际监听 owner 为运行期权威，二者冲突以事实面为准（对齐 spec §四 输入 #3/#4）。
- **H1 失效安全不变量（硬）**：**归属或存活任一不可核实**（`unverifiable`，含 PID 身份不明、owner 不匹配、state/runtime_ports 双缺失、候选集不完整）→ **一律视为「存在其他实例」** → 退出走 `multi` 语义（**绝不杀共享核/桥/guardian/AEP**）→ 记 **`BLOCKED` / `当前不可判定`** 并上报人类（V2）。**禁止**因计数歧义退化为「单实例全杀」；宁可少杀（留孤儿由 V2 显式处置），不可多杀（误杀他实例）。对齐 J2 / spec §八。
- **TOCTOU 防护（census → kill 之间）**：对共享面执行 kill 前**立即二次复核** `aliveCount`（串行锁 / lease / 二次快照三者至少其一）；二次快照与首次 census 不一致 → **重新决策、不得沿用旧的「单实例」结论**。并发退出（两实例同时判 `selfIsOnly` 并各自清共享面）必须由锁/lease 串行化 → **不得双杀，也不得因竞态留孤儿**。
- **依据**：spec §四 输入 3/4/5；`start_dev` 状态字段实测（见 `note.md §四`：`status/isolation/ports/pid/dev/bridge/hsg/kernel`）；§4.15「运行期事实面权威」；J2。
- **残余风险**：PID 复用导致壳存活误判（以身份校验缓解）；state/runtime_ports 双缺失 → 按失效安全不变量转 `BLOCKED`（原口径「退化为仅 self」**已按 H1 废止**）。
- **重开条件**：实例登记字段/端口谱语义变更；出现新运行期事实面来源；存活定义或壳身份校验口径变更。

### (b) shared vs full(SI) 判定来源

- **结论**：**主判据 = `state.isolation`**（`shared` | `full`）；以自身 `process.env.EUREKA_ISOLATION` / instance tag / offset 交叉核对。冲突时**以 `state.isolation` 为准并记 WARN**，不静默采信 env。
- **依据**：spec §四 输入 #5 明文；`_stop_instance` 实测以 `state.get('isolation') or _isolation_or_shared()` 为准（`start_dev.py:4863`）。
- **残余风险**：陈旧 state 把 SI 误报为 shared（会导致泄漏独占栈）或反之（会误杀共享面）。缓解：SI 实例的 `state.isolation=full` 与独占端口段/独占 lease 交叉证据联合判定；任一冲突 → 该退出路径记 `当前不可判定` 并上报（V2）。
- **重开条件**：isolation 语义/默认值变更；引入第三种 isolation 档。

### (c) shared vs owned 归属判定（核 / 桥 / guardian / AEP）

- **结论**：
  - **本实例自有**：`state.dev`（恒 owned）；`state.bridge/.hsg/.kernel` 当且仅当 `rec.owned==true` 且 PID 经 `_pid_verified_instance` 校验 → owned。
  - **共享面（勿杀）**：`shared` 模式下 offset=0 的**共享核 4096 / prokaryon 23336**、**共享桥 8770**、**共享 f34 guardian/HSG/AEP** → 归 shared，退出任一实例**不杀**（J2）。
  - **SI(full)**：核/桥/guardian/HSG/AEP 均随本实例 owned（J3），退出全杀。
  - **单实例（aliveCount==1）**：共享面认知上视作「该唯一实例的」，彻底退出时按 J4 一并清理（详见 (d)）。
- **依据**：spec §四 输入 #5/#6；`start_dev.py:4878-4907`（dev 恒 owned、其余看 `rec.owned` + PID 校验）；`bridge_guardian`/`u0_*_standalone` sidecar/pidfile 归属。
- **残余风险**：**共享 opencode 4096 核的精确停止入口不完整**——它可能由 Electron 侧 `OpenCodeKernelManager` 持有（非独立 standalone guard）。该路径的 `--stop` 语义须由 KernelManager/provider `disposeOwned` 兜底；缺此能力时**不得按名兜底**。
- **重开条件**：核/桥/guardian 归属模型或 sidecar 权威变更；出现新的共享资源。

### (d) 精确 kill 执行路径（复用 `--stop` vs 新增 orchestrator）

- **结论（优先级）**：
  1. **本实例自有栈**：`start_dev.py --stop`（精确 PID，`scope=instance`）。为避免「自带 Electron 在 child tree 内被连带杀」，**必须新增 `--exclude-pid <self Electron PID>`**（P1），由 `cmd_stop`/`_stop_instance` 在终止前排除该 PID。不可用时兜底 = **detached 延迟 stop + 立即 `app.quit`**（spec §八）。
  2. **SI(full) 独占面**：`_stop_instance` 已通过 `_full_isolation_guard_stops` 调 `u0_kernel_standalone --stop` / `u0_bridge_standalone --stop` / `f34_eureka_guard_standalone --stop`（`start_dev.py:4793-4821`）——复用，不新增 orchestrator。
  3. **单实例共享面清理**：在停完本实例后，对共享组件分别调 `u0_kernel_standalone --stop`（沿用 lease/guard-path/lock env）、`u0_bridge_standalone --stop --guard-path`、`f34_eureka_guard_standalone --stop --pidfile`（三入口均已具备 `--stop`，见 `note.md §四`）。
  4. **多实例**：仅走 1（+ 若 SI 走 2），**绝不触碰共享面**（J2）。
  5. **opencode 4096 共享核缺口**：优先 `KernelManager.disposeOwned()` / provider `disposeOwned()` 精确停止；若入口缺失 → 该退出路径记 **`BLOCKED`/当前不可判定** 并上报人类（V2），**禁止回退 `taskkill /IM` 或进程名匹配**（J1）。
- **前置核实条款（C3 · 共享面孤儿）**：对**共享组件**（prokaryon 23336 核 / 桥 8770 / f34 guardian / AEP / HSG）执行 `--stop` 前，**必须先核实其由 standalone sidecar 托管**（存在 sidecar 登记 / `guard-path` / `pidfile` 可定位）：
  - 核实通过 → 走对应 `u0_kernel_standalone --stop` / `u0_bridge_standalone --stop --guard-path` / `f34_eureka_guard_standalone --stop --pidfile`（精确 PID）。
  - 核实不通过（无 sidecar/guard-path 定位）→ 走 **state 内 `kernel/bridge.pid` 精确 PID 停**（J1 明确允许精确 PID），或记 **`BLOCKED`/当前不可判定** 并上报 V2。
  - **禁止**在无托管定位的情况下静默跳过 → **禁止静默留孤儿**（留孤儿须由 V2 显式处置，不得无声放过）。
- **依据**：三个 standalone 均实测有 `--stop`（`u0_kernel_standalone.py:283` / `u0_bridge_standalone.py:1487` / `f34_eureka_guard_standalone.py:784`）；`--exclude-pid` 全仓**不存在**（实测 NONE，见 `note.md §四`）→ 属**新增**（P1）；`start_dev` `--stop` 实测存在（`start_dev.py:5152`）。
- **残余风险**：`--exclude-pid` 尚未实现 → 存在「退出编排杀到本 Electron」的竞态；KernelManager 共享核 `disposeOwned` 是否覆盖 4096 待执行期核实。
- **重开条件**：新增/修改 `--stop` 语义；KernelManager 归属实现变化；三 standalone `--stop` 任一被裁撤。

> **`--exclude-pid` 缺失时的 BLOCKED 语义**（显式）：若执行期实测 `start_dev --stop` 无 `--exclude-pid` 且 detached 兜底不可行 → 该「单实例/多实例彻底退出」路径判 **`BLOCKED`（前置能力缺失，未进入被测 kill 路径）**，不得以任何按名/模糊杀兜底，也不得报产品红。

## 七、委派结构与深度

**中层准入三问（每分支带证据）**：

| 分支 | ① 闭包证据 | ② 接口证据 | ③ 净收益 | 结论 |
|---|---|---|---|---|
| `A` 健康与托盘 | FC1/FC2 独立判据 | A1→A2 接口（health 事件）入表 | 父层免管轮询+图标选择细节 | 扁平 2 叶（A1→A2） |
| `B` 确认与隐藏 | FC3/FC4/FC9 | B1↔B2 同 M2；B2 依赖 A2 的 M1 | 统一 dialog 语义集中，防两套行为 | 扁平 2 叶（B1、B2 串行） |
| `C` 退出决策与 kill | FC6/7/8/13/14 | C1/C3→C2→C4 | 三类判定同口径，跨 Python/TS 统一编排 | 扁平分波（C1+C3 并→C2→C4） |
| `D` 展开 | FC4/FC5 | 依赖 B2 的 N4/M1 | 与 B2 同写面，独立仅因 FC5 专归 | 扁平 1 叶（B2 后） |
| `E` TUI 二选一 | FC10/11/12 | E3→E2→E1；cargo 共享 | TUI 与端点为跨进程契约，集中冻结 | 扁平 3 叶（E3→E2→E1 串行；cargo 令牌） |

**深度自定**：当前 12 点/4 波扁平分波即可闭合，**不建空壳中层**。仅当 C2 或 E1 实测超单上下文上界时，按叶下钻（C2 → {决策树, kill 编排, 证据日志}；E1 → {command, modal, layout}），下钻不改变 N=12 根点计数，且下钻层须重新过三问。

**集群根口径**：主线程 = 集群根 + 全局调度；本规划节点只产四锚，执行期 spawn 由主线程按 §五 波次派发。

## 八、调度设计（共享装置 / 共享写面）

| 共享面 / 装置 | 调度设计 |
|---|---|
| `TrayService.ts`（M1：A2/B2/D1） | **串行令牌**：A2 → B2 → D1（同文件区段不可并行） |
| `WindowService.ts`（M2：B1/B2）+ `WindowRegistry.ts`（N4：B2/D1） | **串行令牌**：B1 → B2 → D1 |
| module16 同 crate（E1/E2） | **cargo build/test 令牌**：可并行写码，构建/测试串行；E3 契约先冻结 |
| live dev 实例（VB-Live-*） | **offset 领用 + 串行窗口**：每次仅起所需实例（单/双/SI），≤5min/轮；AV ≥6144MB；按 §4.15/§4.16 |
| TUI live（VB-TUI） | 单 TUI 实例串行；控制端点 token 一次性注入；故障注入单发 |
| 主进程 vitest（A1/B1/C1/C2/C4/D1/E3） | 同一 workspace 构建可分组；整轮 ≤5min，RSS ≤1GB（重载 2048 需审批） |

> **不靠减路回避**：冲突一律「排程」（令牌/分时/错峰），不因共享而砍点。

## 九、逐点委派就绪 brief（12 点全量 + 证据落点）

**A1**
- 边界：只新增 `EurekaBackendHealthService.ts`；不改 TrayService。
- 接口：读 `EurekaRuntimeManager.status()/handles.{kernelBaseUrl,bridgeBaseUrl}`；发出 health 事件给 A2。
- 判据：FC1。
- 禁区：不硬编码 4096/23336；不按名探活。

**C1**
- 边界：只新增 `EurekaInstanceCensus.ts` + M4 只读方法；不改生命周期。
- 接口：读 `start_dev_state.json` + `runtime_ports*.json` + live owner；输出 `{aliveCount,isolation,ownership,selfIsOnly}` 给 C2。
- 判据：FC14（同时作为 FC6/7/8 的 census 载体）。
- 输出口径：**`selfIsOnly = (aliveCount==1 && !hasUnverifiable && self∈alive && candidateSetComplete)`**——与失效安全不变量 AND；**禁止仅凭 `aliveCount==1` 判单实例**（防实现漏判）。
- 禁区：不写 state、不 kill。

**C2**
- 边界：只新增 `EurekaExitOrchestrator.ts`；不直接 taskkill。
- 接口：消费 C1 的 census + C3 的 `--stop` 能力；产出 kill 集与证据日志。
- 判据：FC6/7/8/13/14。
- 禁区：禁止按名 kill；共享面在 shared 下禁杀。

**E2**
- 边界：新增 `src/control/{mod,client}.rs`，改 `main.rs` 一行 `mod control;`。
- 接口：读 `EUREKA_CONTROL_BASE_URL/TOKEN/INSTANCE_TAG` + descriptor；POST `/control/system-quit`。
- 判据：FC10/FC12。
- 禁区：失败不得 kill，仅诚实返回。

**A2**
- 边界：只改 `TrayService.ts`（M1：`createTray`/`updateTray`/`updateContextMenu`/`quit` 段）+ 新增图标资产 N7/N8；不改 WindowService。
- 接口：消费 A1 的 health 事件（orange/gray）；tooltip 注入实例标识；菜单{显示窗口 / 隐藏|展开 / 退出}，退出走 B1 的确认服务。
- 判据：FC1/FC2。
- 禁区：不硬编码 4096/23336；不按名探活；不在此直调退出 kill。

**B1**
- 边界：只新增 `EurekaExitConfirmService.ts`（N6）+ 改 `WindowService.ts` close 段（M2）+ i18n I1–I3；不改 TrayService。
- 接口：被 A2(tray quit) 与 M2(X close) **共用同一确认构造器**；返回三选项（隐藏到托盘 / 彻底退出 Eureka / 取消）。
- 判据：FC3/FC9。
- 禁区：不另造第二套文案；确认前不执行任何 kill / 隐藏。

**B2**
- 边界：新增 `EurekaWindowRegistry.ts`（N4）+ `WindowService.ts` 登记段（M2）+ `TrayService.ts` hide 段（M1）；与 A2/B1 同文件串行（A2→B2、B1→B2）。
- 接口：登记 main/mini/TUI 窗口；`hideAll()` 收敛全部已登记窗口；托盘菜单切「展开」。
- 判据：FC3/FC4/FC9。
- 禁区：hide 不得杀任何进程/端口（J5）；不得因漏登记遗漏 TUI 窗口。

**C3**
- 边界：改 `start_dev.py`（P1：`--stop` 增 `--exclude-pid` + `cmd_stop`/`_stop_instance`/`_run_guard_stop` 透传）+ P2/P3/P4 只读核实（仅缺口才改）。
- 接口：提供 `--stop --exclude-pid <self Electron PID>` 与三 standalone `--stop`（精确 PID）；供 C2 调用。
- 判据：FC6/7/8/13。
- 禁区：禁按名/模糊杀；共享面 `--stop` 须先过 §六(d) 前置核实条款（无 sidecar/guard-path → 精确 PID 或 BLOCKED）。

**C4**
- 边界：改 `index.ts`（M3：bootstrap 初始化 N1–N6 + 强制托盘 + `before-quit`/`will-quit`）+ `IpcChannel.ts/.js` + preload；与 D1 **同波并行**（写面不相交）。
- 接口：集成 A2/B1/B2/C2/E3；`before-quit` 调 C2 编排按 scope 精确停；`will-quit` 清理控制端点；IPC 暴露 getHealth/onHealthChange/hideAll/showAll。
- 判据：FC6/7/8。
- 禁区：不改各服务内部语义；IPC `.ts`/`.js` 必须同键（只改 `.ts` 会死键）。

**D1**
- 边界：`TrayService.ts` show 段（M1）+ `EurekaWindowRegistry.ts` `showAll`（N4）；依赖 B2（同文件串行 B2→D1）；与 C4 **同波并行**（写面不相交）。
- 接口：选「展开」→ `showAll()` 恢复全部已登记窗口；菜单回切「隐藏」。
- 判据：FC4/FC5。
- 禁区：show 不得触发任何进程启停；不得漏恢复 TUI 窗口。

**E1**
- 边界：改 module16 `ui/command.rs`(R4)/`app.rs`(R5)/`ui/modal.rs`(R6)/`ui/layout.rs`(R7)，扩 `ConfirmChoice` 多选项、`Intent::QuitCurrent`/`QuitSystem`；复用 `decision::root_spawned`。
- 接口：root/root_gui 下 `/quit` → 二选一；spawned 仅「只关当前 TUI」；系统退出经 **E2 control client → E3 控制端点**回调（E1 依赖 E2）。
- 判据：FC10/FC11。
- 禁区：不得重写 root/spawned 判定；spawned 不得暴露系统退出项；须同步改现有 `Intent::Quit` 单测断言。

**E3**
- 边界：新增 `EurekaControlEndpoint.ts`（N5：127.0.0.1 + token + descriptor + `/control/system-quit`）+ 改 `EurekaTuiLauncher.ts`(M5：env 注入 + TUI 窗口登记) + `EurekaInstanceLauncher.ts`(M6：tag/isolation env，按 §附录A.2 二值裁定必改/不改)。
- 接口：对 E1/E2 是**上游契约**；descriptor 落盘、token 鉴权、收 `/control/system-quit` 回调 C2；未授权 401。
- 判据：FC10（E3 为端点/故障源；FC11=E1、FC12=E2，不单独由 E3 承载）。
- 禁区：端点只绑 127.0.0.1；无 token 不放行；失败不得回调 kill（诚实提示）。

**证据落点（双落点）**：

| 点 | 主落点 | 第二落点 | 台账行 |
|---|---|---|---|
| A1/A2 | `test_reports/gui-tray-lifecycle/**` | `note.md` | `tasks.md §四` |
| B1/B2/D1 | 同上 | `note.md` | `tasks.md §四` |
| C1/C2/C3/C4 | 同上（含 `--stop` 日志 + PID/端口快照） | `note.md` | `tasks.md §四` |
| E1/E2/E3 | 同上（含控制端点收件日志） | `note.md` | `tasks.md §四` |

## 十、接口表（跨界边）

| 相邻单元 | 我产出 | 我依赖 | 共享面 |
|---|---|---|---|
| `EurekaRuntimeManager` | 读取 | `status/handles` + M4 只读描述 | 主进程内存 |
| `TrayService` | 托盘 UI + 菜单态 | health 事件 / 确认服务 / 窗口登记 | `TrayService.ts`（A2/B2/D1 串行） |
| `WindowService` | close 路由 + 窗口登记 | 确认服务 / registry | `WindowService.ts`（B1/B2 串行） |
| `EurekaTuiLauncher` | 拉起 TUI + env 注入 | 控制端点 URL/token/descriptor | `EurekaTuiLauncher.ts`（E3） |
| module16 TUI | 系统退出请求 | 控制端点契约 | 本地 HTTP + descriptor |
| `start_dev.py` / standalones | 精确停止调用 | `--stop`（+ 新增 `--exclude-pid`） | CLI/进程 |

## 十一、失败回退锚点

| 点 | 回退锚点 |
|---|---|
| A1 | 删除 N3，health 事件回退为无（托盘默认灰且 fail-visible） |
| A2/B2/D1 | 回退 M1/M2/N4 区段到改前快照；托盘回 Cherry 原行为（仅 eureka 开关关闭时无此路径） |
| C1/C2 | 删除 N1/N2，退出回退为「只 `app.quit` 不编排」，并登记未闭合 |
| C3 | `start_dev.py` 回退到无 `--exclude-pid` 版本；退出路径转 detached 兜底或 BLOCKED |
| C4 | 回退 M3/IPC 区段；恢复原 bootstrap |
| E1/E2/E3 | 回退 module16 control/ 与 R4–R7；TUI 恢复单一 `Intent::Quit` |
| **单元级** | 任一执行批失败 → 回到该波入口的已知有效状态（改前文件快照），不重写整层 |

## 十二、假设清单（推断项不得用于合并 / 拆分）

**已验证（附证据）**：
- 三 standalone 均具备 `--stop`：`u0_kernel_standalone.py:283`、`u0_bridge_standalone.py:1487`、`f34_eureka_guard_standalone.py:784`。
- `start_dev.py` 具备 `--stop`：`start_dev.py:5152`；`_stop_instance` 逻辑：`4856-4944`；full 隔离 guard stops：`4793-4821`。
- 全仓**无** `--exclude-pid`/`exclude_pid`（命令实测 NONE）。
- module16 **无** `src/control/`（新增）；`main.rs` 现有 `mod app/bridge/decision/glue/surface/ui`；`ui/command.rs` 现有单一 `Intent::Quit`；`ui/modal.rs` 现有二值 `ConfirmChoice{Yes,No}`；存在 `decision/root_spawned.rs`。
- `EurekaRuntimeManager` 暴露 `status()/handles.{kernelBaseUrl,bridgeBaseUrl,agentId}/disposeOwned`（`EurekaRuntimeManager.ts:118,167,744,767,1378`）。

**推断（不得用于合并 / 拆分，待执行期核实）**：
- 共享 opencode 4096 核的精确停止可由 `KernelManager.disposeOwned()`/provider 覆盖（待核实，缺口则 BLOCKED）。
- `start_dev --stop` 的 child-tree 终止会连带自身 Electron（故需 `--exclude-pid`；机制推断，执行期以实测确认）。
- module16 `decision::root_spawned` 可直接复用于 E1 的 spawned 判定（待读其 API 确认）。

## 十三、树级自检（A-E + F）

- **A 结构完整**：A1 判据↔点双向覆盖（见 checklist §一）✓；A2 六列填满 ✓；A3 边标型（§四.1 每条有文件/依赖依据）✓。
- **B 并行合理性**：B1 MIS 逐对复算 ✓；B2 串行边均归因（M1/M2/N4 同文件、cargo 同 crate）✓；B3 前置真需（A1→A2、C1/C3→C2、**E3→E2→E1**、→C4；**无 D1→C4 边**）✓；B4 **MIS-1=5** 未缩宽（E1 因 E2 真实依赖落 W3，不人为塞回 W1）、**MIS-3={B2,E1}** 与 **MIS-4={D1,C4}** 复算通过（**总 4 波，12 点 = 5+3+2+2**）✓。
- **C 调度**：C1 每共享面有令牌/串行设计 ✓；C2 验证批次按 VB 合并（不每点全量）✓。
- **D 可复算**：D1 矩阵→冲突图→MIS 重算一致 ✓；D2 假设清单区分已验证/推断 ✓。
- **E 风险**：E1 逐点回退在案（§十一）✓；E2 重开条件在案（§十四）✓。
- **F 树级**：F1 每层准入证据在案 ✓；F2 接口表完整（§十）✓；F3 叶=单点工作包 ✓；F4 无空壳层（当前扁平，不建壳层）✓；F5 无硬深度、按需下钻 ✓；F6 跨簇共享面有调度（§八）✓。
- **G 失效安全（H1 · 修正后重算）**：(a) 失效安全不变量（任一无核实→视为有他实例→不杀共享面+BLOCKED/V2）+ TOCTOU 二次复核 + alive=Electron 壳 PID 存活（非端口占用）+ **`selfIsOnly` 四条件 AND 定义**已落定；checklist §三/§四 同步 ✓。波次按 **E3→E2→E1 真依赖** 重算为 4 波（W1–W4，MIS-1 宽 5）✓。

> 通过标准：A-F 全过 + 无「未归因项」→ 可提交 GN-004。

## 十四、重开条件

| 触发 | 动作 |
|---|---|
| `--exclude-pid` 执行期无法落地 | 重评 C3/C2 的 (d)，退出路径转 detached 兜底或 BLOCKED（V2） |
| 共享 4096 核 `disposeOwned` 不覆盖 | 重评 (c)/(d)，把 4096 清理列为 BLOCKED 并呈人类 |
| isolation 语义/默认变更 | 重评 (b) 及 C1 夹具 |
| 实例登记字段或运行期事实面变更 | 重评 (a) 及 C1 算法 |
| module16 `decision::root_spawned` 不适用 E1 | 重评 E1 内部实现（不改 FC 语义） |
| 人类否决 kill 边界 | 回到 §六 决策表重定，不改已闭合证据 |
| 共享面无 sidecar/guard-path 托管定位（C3） | 按 §六(d) 前置核实条款走 state 内精确 PID 或 BLOCKED（V2），**禁静默留孤儿** |
| 活实例计数/归属不可核实（H1） | 按 §六(a) 失效安全不变量转 multi + BLOCKED（V2），**禁单实例全杀** |

## 十五、变更区（append-only）

> v1（`2026-12-04`）：初版。基于 `spec.md` 只读取证；补全结构面。模块16 实测布局与 `spec.md §附录A.5` 列名一致（`control/` 为新增、其余均存在）；细化项（`Intent::Quit` 现有测试需同步、`ConfirmChoice` 现为二值需扩、`decision/root_spawned` 可复用）已记 `note.md §四`，未改 spec。
> v2（`2026-12-04`，GN-004 修正续接）：§六(a) 增 H1 失效安全不变量 + TOCTOU + alive=壳 PID 存活；§六(d) 增 C3 共享面孤儿前置核实；§五 重算 MIS（MIS-4={D1,C4}，删 MIS-5，总 4 波）；§九 由「节选」补全为「12 点全量 brief」；§十三/§十四 同步。C2 选 (i)：C4 并入 W4 与 D1 并行（无 D1→C4 依赖、写面不相交）。
> v3（`2026-12-04`，GN-004 第二轮重审修正续接）：按 **N1(HARD)** 采纳方案 **(B) 承认真依赖**，明确 **E3→E2→E1**（E1 依赖 E2 的 control client，E2 依赖 E3 契约/env/端点/descriptor）；§一 mermaid/树补 `E2→E1`；§三 E1 依赖改 **E2/E3**；§四 补 `E2→E1` 严格边；§五 重算 `MIS-1={A1,B1,C1,C3,E3}`(5)、`MIS-3={B2,E1}`(2)，**宽度=5**（旧宽度声明作废）；§六(a)/C1 brief 强化 `selfIsOnly` 四条件 AND；§七 分支 E 改 E3→E2→E1；§十三 B4/G 同步。**N2** FC 承载对齐由 spec 承载；**N4** J4/spec、**N5** spec §A.3、**N6** 本文件 §六(a)/§九 C1。**FC 编号语义未变**。
> v4（`2026-12-04`，冻结前收尾续接）：按 GN-004 第三轮 **CAUTION（无 HARD）** 处置 **G-1/G-2/G-3 + O-1/O-2**。**G-1** §二 E3 行/§三 E3 行/§九 E3 brief 承载列统一为 `FC10`（E3 端点/故障源；FC11=E1、FC12=E2）；**O-1** §一 图例补「ROOT→子节点 = 包含边（非依赖边）」；**O-2** §二/§三 C1 行补「(+FC6/7/8 载体)」。**FC 编号语义未变**；**未新增 HARD**。G-2 证据面（selfIsOnly 四夹具）落 checklist/tasks（`topology §六(a)`/§九 C1 定义未变）。

## 十六、交接（三段，强制）

- **(1) 工程过程**：读 spec 全文（J1–J10/FC1–FC14/§五/§六/§附录A）→ 读 §四模板 → 只读核实 module16 + 三 standalone + start_dev（见 `note.md §四`）→ 定档 L2 → 拆 12 点六列矩阵 → 冲突图 → MIS **4 波**（v3 按 E3→E2→E1 重算；v2/MIS-4 修正；v1 为 5 波）→ 决策表 (a)-(d) → 委派树/调度/逐点 brief → 落盘。
- **(2) 交接状态**：结构面草案完成 · 三值 = `未闭合`（待主线程自检 → GN-004 无 HARD → 人类 `[V]` → Homura 固定）。
- **(3) 最终结果**：12 点矩阵 / **4 波 MIS**（MIS-1={A1,B1,C1,C3,E3} 宽 5；MIS-2={A2,C2,E2}；MIS-3={B2,E1}；MIS-4={D1,C4}）/ 决策表 (a)-(d) 定稿基线 / 共享面串行与 cargo 令牌 / 接口表 / 回退与重开在案；未闭合项与风险见 `note.md §二`；接续入口 = 主线程自检 → GN-004 → 人类 `[V]`。
