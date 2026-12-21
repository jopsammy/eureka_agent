# `gui-tray-lifecycle` · note（三段交接 + 诊断草稿）

> **锚位**：跨断面状态接力锚点（与四锚并列的交接件）。
> **性质**：承载**工程过程 / 交接状态 / 最终结果**三段；**不作规范性判据**（判据见 `spec.md §三`）。
> **纪律**：**外置不占常驻**；审查记录**只追加不修改**。
> **来源**：本文件由规划续接节点产出；`spec.md §十` 引用「未闭合项见 note.md §二」、`spec.md` 附录注引用「见 note.md §四 取证」。

## 一、工程过程（已完成哪些 task / check，以什么顺序）

1. **读输入**：逐行读 `spec.md`（J1–J10 / FC1–FC14 / §四输入 / §五输出 / §六接口 / §十三 / 附录A）；读 `.eureka/specs/_template/{topology,tasks,checklist,note}.md`；加载 skill `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）+ `X4-kongming-spec-forge`。
2. **只读取证**（未改任何代码）：核实 module16 真实 Rust 文件布局；核实 `start_dev.py --stop` 与三 standalone `--stop` 参数；核实 `EurekaRuntimeManager` 的 `status/handles/disposeOwned`；核实实例登记字段（见 §四）。
3. **判定**：定档 `L2`（Q2/Q3 明确「是」）；按交付物反推拆 **12 点**（A1/A2/B1/B2/C1/C2/C3/C4/D1/E1/E2/E3）；冲突图 → MIS（v1 5 波 → v2 4 波 → **v3 按真实依赖 E3→E2→E1 重算 4 波，MIS-1 宽 5，见 §九/§十**）；落决策表 (a)-(d)。
4. **产出**：`topology.md`（结构面 + §六 决策表）、`tasks.md`（4 波 + 台账 + 双通道计划）、`checklist.md`（FC1–14 映射 + 红先证 + 检查点）、本 `note.md`。`spec.md` 初版未改（**v2 做了 H1/FC6/J2 最小同步，见 §九**）。

**过程纪律**：先取证再判、先结构后策略；本轮**未 spawn** 任何子代理（纯规划落盘，单节点）。

## 二、交接状态（当前处于哪个 task / check / 三值）

- **当前断面**：四锚草案（`spec.md` + topology/tasks/checklist/note）已齐；GN-004 第三轮已判 **CAUTION（无 HARD）**，本轮收尾 **G-1/G-2/G-3** 后进入主线程提呈人类 `[V]` → Homura 固定。
- **三值状态**：
  - `gui-tray-lifecycle 四锚` = **`未闭合`**
  - 12 工作包 = 全部 `未闭合`（`未开始`）
  - `[V]` 节点 V1/V2/V3 = `未开始`
  - GN-004 = 第三轮 `RV-3` 已完成（CAUTION，无 HARD；G-1/G-2/G-3 已由 `REV-4` 收尾，见 §五/§十一）→ 待主线程提呈 `[V]`
- **未闭合项（显式列举，不得沉默）**：

  1. **(a) 活实例计数**：算法已定（state 候选 + live 端口 owner 复核，事实面优先），**待执行期以真实多开栈夹具验证**；端口复用/瞬时占用误判风险未消。
  2. **(b) shared vs full**：主判据 = `state.isolation`，交叉 env/tag/offset；**陈旧 state 误报风险**未消（SI 泄漏栈 / shared 误杀共享面两种方向）。
  3. **(c) owned/shared 归属**：`dev` 恒 owned；`bridge/hsg/kernel` 看 `rec.owned`+PID 校验；**共享 opencode 4096 核精确停止入口是否由 `KernelManager.disposeOwned` 覆盖 = 未核实**（缺口则 BLOCKED，呈 V2）。
  4. **(d) 精确 kill 路径**：复用既有 `--stop`；**`--exclude-pid` 全仓不存在 → 属新增（P1 待实现）**；`opencode 4096` 共享核缺 standalone stop 的处理与 BLOCKED 语义已写入 `topology §六(d)`，待执行期确认。
  5. **module16 布局核实**：与 `spec.md §附录A.5` 列名**一致**（无硬不一致，未改 spec）；但发现三处需按实测细化（见 §四-1）：
     - 现有 `ui/command.rs` 为**单一** `Intent::Quit`（R4 要改为 `QuitCurrent`/`QuitSystem`）——**同文件 `mod tests` 现有断言需同步改**；
     - 现有 `ui/modal.rs` 的 `ConfirmChoice` 为**二值** `{Yes,No}`（R6 需扩多选项）；
     - 存在 `decision/root_spawned.rs`（root/spawned 判定已实现）——E1 应**复用**而非重写。
  6. **本人未越级宣称闭合**：本节点只到四锚草案，闭合权在主线程自检 → GN-004（无 HARD）→ 人类 `[V]` → Homura 固定。

- **未决风险**：
  - `--exclude-pid` 缺失 → 「退出编排杀到本 Electron」竞态（阻断性，d 已给兜底）。
  - 4096 共享核停止入口不完整（阻断部分退出路径，c/d 已给 BLOCKED 语义，呈 V2）。
  - `spec.md §附录A.5` 的 `Intent::Quit` 改造会牵动现有单测（需在 E1 执行时同步，非本规划范围）。

## 三、最终结果（验证结论 / 产出物清单 / 接续入口）

- **产出物清单**（均在 `.eureka/specs/gui-tray-lifecycle/`）：
  - `spec.md`（v2 最小同步（J2/FC6/§八/M6/§A.7/§十三）+ v3（N2 FC 承载/N4 J4/N5 §A.3 测试自省通道）；26227 B）
  - `topology.md`（结构面：12 点六列矩阵 / 冲突图 / 4 波 MIS / §六 决策表 (a)-(d) / 委派树 / 调度 / 接口 / 回退 / 重开）
  - `tasks.md`（执行面：4 波 [P] 组 / 12 点未闭合 / §四 委派台账占位 / 双通道 + 红先证）
  - `checklist.md`（证据面：FC1–14 双向映射 / 逐点三值 / 检查点 / 重开 / 对照物 / 红先证表 / G2）
  - `note.md`（本文件）
- **验证结论（已完成部分）**：结构面自检 A–F 全过；判据↔工作包双向覆盖无漏无余；决策表 (a)-(d) 有依据（见 §四取证）。**全部为规划草案，未执行**，故判据本身三值仍=`未闭合`。
- **接续入口**：主线程自检（对照 `checklist §五` 对照物清单）→ **GN-004 前置审**（迭代至无 HARD，不得以自检替代）→ **人类 `[V]`（V1）** → **点名 Homura 固定** `gui-tray-lifecycle` 四锚 → 进入执行（按 `tasks.md` 4 波）。

## 四、取证（本轮只读核实事实，附 file:line / 命令输出摘要）

> **性质**：只读取证，未改任何代码/契约/锚点权威表。以下 facts 供执行期复核。

### 4.1 module16 Rust 真实布局（`modules/模块16_TUI终端面/src/**`）

- 目录（命令 `Get-ChildItem -Recurse -File .../src`）：`app.rs`、`main.rs`，以及子模块 `bridge/`、`completion/`、`decision/`、`glue/`、`surface/`、`ui/`。
  - `ui/` 含 `command.rs`、`modal.rs`、`layout.rs`、`app` 相关配套（`composer.rs`/`transcript.rs`/`palette.rs`/`scroll.rs`/`theme.rs`/`cjk.rs`/`markdown.rs`/`cluster_tree.rs`/`deep_link.rs`）。
  - **无 `src/control/` 目录** → `spec.md §附录A.5` 的 `R2 src/control/mod.rs`、`R3 src/control/client.rs` 为**新增**，与实测一致。
- `main.rs:3-8`：`mod app; mod bridge; mod decision; mod glue; mod surface; mod ui;` —— **无 `mod control;`**（R1 待加）。
- `ui/command.rs`：`pub enum Intent { ... Quit, ... }`（约 L107-109）；`/quit|/exit|/q` → `Intent::Quit`（约 L244）；`mod tests` 现有断言 `dispatch("/quit")==Intent::Quit`（约 L387/L522/L553）→ **R4 改二选一须同步改这些断言**。
- `ui/modal.rs`：`pub enum ConfirmChoice { Yes, No }`（约 L20）；`open_confirm` 默认 `No`（约 L118）；二值 `confirm()`（约 L193）→ **R6 需扩多选项**。
- 存在 `decision/root_spawned.rs`、`decision/mode.rs` → **root/spawned 判定已实现，E1 应复用**（`spec.md §附录A.5` 未列 `decision/`，属可复用既有能力，非冲突）。

> **结论**：`spec.md §附录A.5` 列名与实测一致（`control/` 正确声明为新增），**无需按实测校正**；但仍需在 E1 执行时同步 `Intent::Quit` 现有单测、扩 `ConfirmChoice` 多选项、复用 `decision/root_spawned`。此三点已记于 §二-5。

### 4.2 `start_dev.py --stop` 参数现状

- `--stop` 存在：`start_dev.py:5152`（`--stop` store_true）；`--scope {instance,all}` 默认 `instance`：`:5108`；`--force`/`--replace`/`--no-kill`：`:5105/5154/5156`。
- `cmd_stop`：`:4989`；`_stop_instance(tag, state)`：`:4856-4944`（精确停 child tree + `dev` 恒 owned + `bridge/hsg` 看 `rec.owned` + PID 校验 `:4878-4907`；`_pid_verified_instance` 复用保护）。
- full 隔离 guard stops：`_full_isolation_guard_stops` `:4793-4821` → 调 `u0_kernel_standalone --stop`（带 `--lease/--guard-path/--lock/--launch-lock`）、`u0_bridge_standalone --stop --guard-path`、`f34_eureka_guard_standalone --stop --pidfile`；`_run_guard_stop` `:4777-4790`（30s 超时、WARN 不硬崩）。
- **`--exclude-pid` / `exclude_pid` / `excludePid` 全仓命中 = NONE**（对 `start_dev.py` + `modules/模块0_核适配层/*.py` 实测）→ **属新增（P1）**，非既有能力。
- 结论：`start_dev --stop` 现为**实例级精确停止**，但**无 `--exclude-pid`** → `spec.md §八` 风险「退出编排杀到本 Electron」的缓解项（P1）**尚未落地**，执行前须先实现或启用 detached 兜底。

### 4.3 三 standalone `--stop` 现状（P2/P3/P4 核实）

- `u0_kernel_standalone.py:283`：`--stop`「停 guard + 核（精确 PID）」；另有 `--status/:282`、`--restart/:284`、`--lease/:300`、`--guard-path/:301`、`--lock/:302`、`--launch-lock/:303`。
- `u0_bridge_standalone.py:1487`：`--stop`「停守护 + 桥（精确 PID）」；`--guard-path/:1492`、`--sidecar/:1495`。
- `f34_eureka_guard_standalone.py:784`：`--stop`；`--pidfile` 由 `start_dev` 调用时传入（`start_dev.py:4819`）。
- 结论：三入口**均已具备精确 `--stop`**（满足 P3/P4「已具备」；P2 guardian/HSG/AEP 由 f34 `--stop` 覆盖，待执行期确认 HSG/AEP 子进程覆盖度）。

### 4.4 实例登记字段现状

- 状态文件路径：`start_dev.py:234` → `instance_dir(tag)/start_dev_state.json`。
- 实测字段（`_stop_instance` 读取，`:4863-4907`）：`isolation`、`pid`、`dev{pid}`、`bridge{pid,owned}`、`hsg{pid,owned,port}`、`kernel{pid}`、`ports`、`status`（写回 `status/stoppedAt/ports_released` `:4922-4924`）。
- 与 `spec.md §四 输入 #3` 一致（`status/isolation/ports/pid/bridge/kernel`）；`owned` 用于 bridge/hsg 归属判定，`dev` 恒 owned。

### 4.5 `EurekaRuntimeManager` 接口现状（供 A1/C1 消费）

- `RuntimeHandle` 含 `handles.{kernelBaseUrl,bridgeBaseUrl,agentId}`（`EurekaRuntimeManager.ts:118,167,182`）。
- `status(appInstanceId?)`（`:744`）、`disposeOwned`（`:767,1378`）、provider `disposeOwned?`（`:192,1383`）。
- 结论：`spec.md §四 输入 #1` 与 §六 接口成立；N2/C1 的 owned/shared 与 health url 可从此读取（M4 仅补只读描述，不改生命周期）。

## 五、认知分区

- **阅读记录**（只做事实摘录）：见 §四（module16/start_dev/standalone/state/RuntimeManager）。
- **诊断草稿**（允许修改；静默记录层）：
  - **拆点理由**：按「交付物反推」得 12 点；不为并行而拆。同文件 `TrayService.ts`(M1)、`WindowService.ts`(M2)、`WindowRegistry.ts`(N4) 只能串行（A2→B2→D1 / B1→B2 / B2→D1）。
  - **MIS-1=5 的依据**：A1/B1/C1/C3/E3 写面两两不相交、无内部严格依赖、装置可共存；E1 因 **E3→E2→E1 真实依赖**（E1 UI 调用 E2 control client）落 MIS-3，B2/C2/D1/C4 均被前置约束挡在后续波。宽度未人为缩窄（非把 E1 硬塞 W1）。
  - **决策表 (a)-(d) 的关键判断**：事实面（live owner）优先于 state；`state.isolation` 优先于 env；共享面在 shared 下禁杀、单实例时按 J4 清、SI 全清；`--exclude-pid` 缺失是当前最大执行风险。
  - **不越级**：本节点只产四锚草案；GN-004 与人类 `[V]` 由主线程/人类承接。
- **审查记录**（只追加不修改）：
  - `RV-1` GN-004（`ses_dbfd6f18effedq1pXSezoyMwib`）对四锚独立观察：**HARD H1**（活实例计数/单实例全杀安全边界）+ **CAUTION C1–C4**（C1 引用完整性/对照物、C2 MIS 可复算、C3 共享面孤儿、C4 通道 B 驱动）+ **SOFT S1–S5**。台账见 `tasks.md §4.1`。
  - `REV-2`（修正续接节点，2026-12-04）已按 H1/C1–C4/S1–S5 修正四锚；落点见 §九。修正后须交主线程**完整重审**（非只审修正点），至无 HARD 方可提呈人类。
  - `RV-2` GN-004（`ses_dbfc80559ffexivne3BvaXBdNx`）对 v2 四锚**完整重审**：**HARD N1**（E 分支依赖自相矛盾：E1 旧波位未承认真实依赖 E2 的 control client，而 E2 依赖 E3 ⇒ 真实链 E3→E2→E1）+ **N2–N6**（FC6/7/8/FC13 三方承载列对齐 / note §三 stale 字节与「未改」矛盾 / J4 与 FC6「实际使用」措辞 / 测试自省通道未入 `spec §附录A.3` 写面 / `selfIsOnly` 定义需 AND 失效安全不变量）。台账见 `tasks.md §4.1`。
  - `REV-3`（本修正续接节点，2026-12-04）已按 N1–N6 修正四锚；落点见 §十。修正后须交主线程**完整重审**（非只审修正点），至无 HARD 方可提呈人类。
  - `RV-3` GN-004 **第三轮**（会话 id 待主线程回填）对 v3 四锚独立观察：**CAUTION（无 HARD）可提呈 [V]**，要求 [V] 冻结前处理 **G-1**（E 分支 FC11/FC12/E3 承载三方对齐）、**G-2**（`selfIsOnly` 四条件 AND 红先证四夹具；安全最高优先），执行前处理 **G-3**（FC13 测试钩子不可达断言）。台账行待主线程回填（本节点无 RV-3 会话 id）。
  - `REV-4`（本冻结前收尾节点，2026-12-04）已按 G-1/G-2/G-3（+可选 O-1/O-2）处置四锚；落点见 §十一。**本轮无 HARD**；供主线程提呈 `[V]`。未越级闭合。
- **终态处理**：未到终态（规划草案，待主线程自检 → GN-004 → [V] → Homura 固定）。

## 六、降级声明（如有）

- 无 skill/工具位降级。module16 与 stop 入口核实为**只读命令**（`Get-ChildItem` / `Select-String` / python 读源码），未运行任何会改变状态的进程。

## 七、失败回退点

| 触发 | 回退到 |
|---|---|
| GN-004 有 HARD | 修正四锚后**完整重审**（非只审修正点） |
| 人类否决 (c)/(d) kill 边界 | 回 `topology §六` 决策表重定，不改已闭合证据 |
| 执行期 `--exclude-pid` 不可落地 | (d) 转 detached 兜底或 BLOCKED（V2） |
| 共享 4096 核 `disposeOwned` 不覆盖 | 4096 清理列 BLOCKED，呈人类（V2） |
| 写面清单（§附录A）被拒 | 回 §附录A 调整列名，未授权不进入执行 |

## 八、证据落点

| 内容 | 主落点 | 第二落点 |
|---|---|---|
| 四锚草案 | `.eureka/specs/gui-tray-lifecycle/**` | 本 note |
| 只读取证事实 | 本 note §四 | `tasks.md §四` 台账 |
| 执行期证据（未来） | `test_reports/gui-tray-lifecycle/**` | `note.md` / `tasks §四` |

## 九、本轮修正记录（GN-004 H1+C1–C4+S1–S5；2026-12-04）

> 只到四锚修正，不执行、不越级闭合；修正后交主线程完整重审。

| 项 | 修正落点 | 内容 |
|---|---|---|
| **H1** | topology §六(a)、spec §二 J2、spec §八、checklist §三/§四 | 失效安全不变量（归属或存活任一无核实→视为有他实例→不杀共享面 + `BLOCKED`/当前不可判定/V2）+ TOCTOU 二次复核（census→kill 串行锁/lease/二次快照）+ **alive=Electron 壳 PID 存活**（非端口占用；残留 child 持端口不判活、壳死端口在判死）；**禁单实例全杀** |
| **C1** | topology §九（补全 12 点 brief、标题改「12 点全量」）、tasks §四（引用改真实小节）、checklist §五（补变更记录 N/A）、note §五 | 补齐 A2/B1/B2/C3/C4/D1/E1/E3 brief；对照物镜像 + 变更记录 N/A 留痕；GN-004 记入审查记录 |
| **C2** | topology §五/§十三/§十五、tasks §一/§二/§三/§四/§八 | 选 **(i)**：C4 无 D1 依赖且写面不相交 → C4 并入 W4 与 D1 并行，**取消第五波**；重算 MIS/波次/自检 |
| **C3** | topology §六(d)/§十四、spec §八、checklist §四 | 共享面 `--stop` 前置核实 sidecar/guard-path；不满足走 state 内 `kernel/bridge.pid` 精确 PID 或 `BLOCKED`（V2）；**禁静默留孤儿** |
| **C4** | tasks §六.2、checklist §6.2 | 通道 B 非人工点选驱动（`EurekaControlEndpoint`/IPC 注入）+ 器械自检锚点（自省端点/日志/CDP）；纯 UI 形态类显式豁免 |
| **S1** | checklist §一 FC13、tasks §6.1 C3 | 枚举全部按名 kill 形态（`taskkill /IM`/`Stop-Process -Name`/`pkill -f`/`wmic process where name=`/`Get-Process\|Stop-Process`/psutil `name=`）+ kill 全路径精确 PID 正向证明 |
| **S2** | spec 附录 A.2（M6 二值+判据）、spec 新增 §A.7（测试落点）、checklist §五 | 测试落 cherry `__tests__` 或 `test_reports` 自管二选一并登记；M6 由「可选」改必改/不改二值 + 判据 |
| **S3** | checklist §一 FC2/FC4/FC5、tasks §6.2 | 补 MDLT 观测挂钩（`TrayService.listTrayObjects()`/`getToolTip()`、`eureka.window.describe()`/`isVisible()`、CDP 主进程 eval） |
| **S4** | checklist §五 | 已含于 C1（对照物镜像 + 变更记录 N/A） |
| **S5** | spec §三 FC6 | 条件化「仅当实例实际使用该后端」+ opencode 4096 BLOCKED 回指 `topology §六(d)` |

- **C2 选择 (i) 理由**：`topology §一` mermaid 与 §三/§六 依赖声明均**无 `D1 → C4` 边**；C4 依赖 = {A2,B1,B2,C2,E3}，D1 依赖 = {B2}；写面（C4=M3+IPC+preload / D1=M1(show)+N4(showAll)）**两两不相交** → 二者可同波并行，无需第五波。
- **重算后波次（4 波，12 点；v3 按真实依赖 E3→E2→E1 更正）**：`W1={A1,B1,C1,C3,E3}(5)` · `W2={A2,C2,E2}(3)` · `W3={B2,E1}(2)` · `W4={D1,C4}(2)`。（v2 曾记旧结构——E 分支与 A/B/C 同波、宽度按较大值计——系未承认真实依赖 E2 所致，**已废止**；以本行与 §十 为准。）
- **spec.md 最小同步**：J2（H1 失效安全）、FC6（S5 条件化+4096 回指）、§八（H1/C3 风险行）、附录 A.2 M6（S2）、新增 §A.7（S2）、§十三（v2 变更行）；**FC 编号语义未变**。
- **自检结论**：H1/C1–C4/S1–S5 已逐条落到四锚；**已达「可提交 GN-004 完整重审」**（非宣称闭合）。残余：见 §二 未闭合项；本轮未执行任何代码/ kill / live。

## 十、本轮修正记录（GN-004 RV-2 N1–N6；2026-12-04）

> 只到四锚修正，不执行、不越级闭合；修正后交主线程完整重审。

| 项 | 修正落点 | 内容 |
|---|---|---|
| **N1(HARD)** | topology §一(mermaid/树)/§三/§四/§五/§七/§九/§十三/§十五/§十六；tasks §一/§二/§三/§四/§五；spec §十三 | 采纳方案 **(B) 承认真依赖**：E1 UI 调用 E2 control client → **E3→E2→E1**。重算 `W1={A1,B1,C1,C3,E3}(5)` · `W2={A2,C2,E2}(3)` · `W3={B2,E1}(2)` · `W4={D1,C4}(2)`（5+3+2+2=12）；**MIS-1 宽=5**（诚实声明；旧宽度声明已作废）；§三 E1 依赖改 E2/E3；§四 补 `E2→E1` 严格边；tasks 原 E 链表述改为 `E3→E2→E1`、E1 从 W1/P1 移入 W3/P3 |
| **N2** | spec §三 FC7/FC8/FC13 | 统一 `FC6/FC7/FC8 = C1/C2/C3/C4`；`FC13 = C2/C3`（FC7/FC8 由 C1/C2/C3、C2/C3/C4 补齐；FC13 由 C3/C4 改 C2/C3）；checklist §一与 topology §三 C2–C4 行原本已一致，核对无改 |
| **N3** | note §三 | `spec.md` 条目由「既存，本轮未改；21353 B」改为「v2 最小同步（J2/FC6/§八/M6/§A.7/§十三）+ v3（N2/N4/N5）；26227 B」，与 §一/§九/§十 三处一致 |
| **N4** | spec §二 J4 | 增「（按 FC6『实际使用』口径：未实际使用的后端不在停止集）」，与 spec §三 FC6 条件化一致 |
| **N5** | spec §附录A.3（C1/C2/C3/C4/M3 行 + 纪律注）、tasks §6.2、checklist §6.2 | 测试自省通道 `eureka.test.requestClose`/`eureka.tray.invoke`/`eureka.exit.request`/`eureka.*.describe()` **逐文件列名**（ipc 常量/preload/handler 落点）；**仅 `EUREKA_TEST_HOOKS=1` 开启、生产默认禁用**；写面纪律「逐文件列名不泛化」保持 |
| **N6** | topology §六(a)、§九 C1 brief | `selfIsOnly = (aliveCount==1 && !hasUnverifiable && self∈alive && candidateSetComplete)`，与失效安全不变量 AND，**禁仅凭 aliveCount==1 判单实例** |

- **FC 编号语义未变**（FC1–FC14 编号与语义均不改）。
- **一致性自检（grep）**：全锚无旧结构残留（第五波、旧宽度、旧 MIS 计数、E1 旧波位、E 分支旧链方向均已清除）；FC6/7/8/FC13 承载三方（spec §三 / checklist §一 / topology §三）一致；note 三处（§一/§三/§九/§十）字节与「v2 最小同步」口径一致。
- **自检结论**：N1–N6 已逐条落到四锚；**已达「可提交 GN-004 完整重审」**（非宣称闭合）。残余风险：E1→E2 承认真依赖后 TUI 波次后移（W3），与 B2 同波需错峰装置（carry 见 `topology §八`）；`EUREKA_TEST_HOOKS` 门控须执行期以生产构建静态断言证明不可达。本轮未执行任何代码 / kill / live。

## 十一、本轮修正记录（GN-004 第三轮 CAUTION 的 G-1/G-2/G-3 + O-1/O-2；2026-12-04）

> 只到四锚收尾，不执行、不越级闭合；**本轮无 HARD**；G-1/G-2/G-3（+O-1/O-2）已处置，供主线程提呈 `[V]`。

| 项 | 修正落点 | 内容 |
|---|---|---|
| **G-2**（安全，最高优先） | checklist §一 FC14、§二 C1、§6.1 FC14 红先证行；tasks §6.1 C1 | 明确 `selfIsOnly = (aliveCount==1 && !hasUnverifiable && self∈alive && candidateSetComplete)` 四条件 AND；C1 输出集补 `selfIsOnly`；增 **4 条 RED 夹具**（每条断言「应判单实例」必须失败 → 期望 `multi` 且共享面不入 kill 集）：① `aliveCount==1` 但 `hasUnverifiable=true`；② `self∉alive`；③ `candidateSetIncomplete=true`（`candidateSetComplete=false`）；④ `aliveCount==2`。**GREEN**：四情形均 `multi` 且共享面不在 kill 集；仅 `aliveCount==1 && !hasUnverifiable && self∈alive && candidateSetComplete` → `single` 且（仅此时）共享面可入 kill 集。口径与 `topology §六(a)`/§九 C1 brief 逐字一致 |
| **G-1** | spec §三「判据粒度要求」句；topology §二/§三/§九 E3；checklist §一双向覆盖；tasks E3 行/§6.1 E3 | 统一 `FC10=E1/E2/E3；FC11=E1；FC12=E2`（E3 为端点/故障源，不单独承载 FC11/FC12）；去掉 E3 对 FC11/FC12 的误载；**FC10 仍横切 E1–E3** |
| **G-3** | checklist §一 FC13；tasks §6.1 C3 | 增「非 test env（`EUREKA_TEST_HOOKS != 1`）下 `eureka.test.*` / `eureka.tray.invoke` / `eureka.exit.request` 不可达（不注册 / 拒绝）」静态断言，与 `spec §A.3` 门控一致，落实 N5「生产禁用」 |
| **O-1**（可选） | topology §一 图例 | 补「ROOT→子节点 = 包含边（非依赖边）」 |
| **O-2**（可选） | topology §二/§三 C1 行 | 补「(+FC6/7/8 载体)」对称化（与 §九 C1 brief「同时作为 FC6/7/8 census 载体」一致） |

- **一致性自检（grep 实测）**：① FC11/FC12 承载三方（spec §三 / checklist §一 / topology §三）一致 = `FC11=E1；FC12=E2`；E3 承载列统一 `FC10`（topology §二/§三/§九、tasks E3 行/§6.1 均已改；残留 `FC10/11/12` 仅见于「E1/E2 或 E1/E2/E3 组合行 / 分支 E 汇总 / spec v4 变更引文」等合法并集，无 E3 单独误载）✓。② `selfIsOnly` 四条件夹具命中 checklist L25/L121、tasks L111（三处齐）✓。③ FC13 测试钩子不可达断言命中 checklist L24、tasks L115（与 `spec §A.3` 一致）✓。
- **结论**：`[V]` 冻结前安全证据缺口（G-1/G-2/G-3）已补齐；**本轮无 HARD**；供主线程提呈 `[V]`。**残余** = `note §二` 未闭合项（执行期验证类，原值保留）+ RV-3 台账会话 id 待主线程回填。**未执行任何代码 / kill / live；未越级闭合。**

## 2026-12-10 · program-level 闭合（人类授权；残余视作通过）

> 依据：人类 2026-12-10「锚点净化；除黄金基线/宣发外全部支线闭合；进入人类活测座签」。
> 原三值：`未闭合`（四锚草案已落盘，待 GN-004 前置审 + 人类 [V] + Homura 固定）；残余：见 `note.md` §二 / §十·§十一 / `checklist.md`（原残余原值保留，不删除）。
> 活动态不再；复开 = 新立小 task，不续旧锚。

## 2026-12-19 闭合对齐（人类指令）

> 人类指令（2026-12-19）：「至今所有支线只剩下打包编译，以及黄金基线两条支线未完成，余已经全部完成。令所有除了这两个以外的支线都闭合。包括人类活测座签装修也已经完成」。
> 状态对齐：原三值 `未闭合`（2026-12-10 program-level 闭合记录：`已闭合（program-level，2026-12-10；残余视作通过）`）→ `已闭合`；残余按人类 2026-12-10/2026-12-19 口径视为 accepted，不再作为活动支线。
