# `gui-tray-lifecycle` · 定形面（spec.md）

> **锚位**：四锚点之「定形面」（定形 = 本文件 / 结构 = `topology.md` / 执行 = `tasks.md` / 证据 = `checklist.md`）；另配 `note.md`（三段交接）。
> **定位**：承载**不变量 / 闭合判据 / 接口 / 红线**。读者 = 验证者、人类、独立审查方。
> **生命周期**：**基线（少变）**；新工作走**追加批**（append-only），不覆写已闭合结论。
> **来源**：本轮为规划只读取证产出（不实现代码），由主线程做自检→GN-004→人类 `[V]`→Homura 固定后进入执行。

## 〇、元信息

| 字段 | 值 |
|---|---|
| 任务标识 | `f48 / gui-tray-lifecycle`（**f48 = 支线编号**，人类 2026-12-04 `[V]` 指定） |
| 分级 | `L2`（Q2 明确「是」：多分支/共享写面/多实例编排；Q3 明确「是」：退出即杀进程、跨进程、不可逆） |
| 版本 | `v1` |
| 建立日期 | `2026-12-04` |
| 三值状态 | `已闭合`（2026-12-19 人类指令：除打包编译与黄金基线外全部支线闭合；状态推进，不改判据） |
| 规划执行者 | spec-forge lead（规划中层；本轮只写 `.eureka/specs/gui-tray-lifecycle/`） |
| 独立审查 | `未拉起`（主线程负责 GN-004 前置审） |

## 一、Why（目的与价值）

- **目的**：把 Eureka 的「**人类感知**」与「**后台真实进程**」对齐——托盘颜色反映真实后端健康、每个实例一个可见 logo、关闭/退出/TUI 退出都走**同一套人类可理解的确认**，并按「单实例 / 多实例 / 深隔离(SI)」三种情形执行**语义正确的精确 kill**（绝不误杀他实例与共享核/桥/guardian）。
- **价值判据**：
  1. 不存在「以为关了其实还在跑」（人类退出 = 后台对应进程确实停止；隐藏 = 后台确实都还在）。
  2. 多实例并行下退出任一实例，**其他 eureka 必须继续运行**（共享核/桥/guardian 不被误杀）。
  3. 托盘色 / 隐藏-展开 / 退出确认 / TUI 退出四类交互，外观与后台状态机一致且可机判取证。

## 二、不变量（基线，少变）

| # | 不变量 | 理由（为什么不能被执行便利性侵蚀） |
|---|---|---|
| J1 | **禁止按进程名 kill**（`taskkill /IM`、进程名匹配一律禁止）；只允许**精确 PID / 端口 owner** 或既有 `--stop` 入口 | 跨支线同名进程可能属他路；按名杀会连带炸掉别人的 eureka（§4.15 跨支线清场禁忌） |
| J2 | **多实例时，彻底退出任一实例绝不杀共享核/桥/guardian/AEP**；仅杀该实例自有进程。**失效安全（H1）**：归属或存活**任一不可核实 → 视为存在其他实例 → 绝不杀共享面**，记 `BLOCKED`/当前不可判定并上报（V2）；**禁止因计数歧义退化为「单实例全杀」**；共享面 kill 前须 TOCTOU 二次复核 aliveCount（见 `topology.md §六(a)`） | 「不得让其他 eureka 炸掉，必须能继续运行」——人类已确认裁决 #2；宁可少杀不可多杀 |
| J3 | **深隔离(SI)实例的退出一律连其独占核/桥/guardian/HSG/AEP 杀干净**（其资源本就不共享） | SI = 独占资源；退出不清理会留孤儿栈 |
| J4 | **单实例（无其他活 eureka 实例）时，彻底退出要杀干净**：含共享核（opencode 4096 / prokaryon 23336）、桥 8770、guardian、HSG、AEP（按 FC6「实际使用」口径：未实际使用的后端不在停止集） | 人类认知「只有一个 = 一个」，留共享核/桥 = 「以为关了其实还在跑」 |
| J5 | **隐藏(hide) 不杀任何进行中进程**；仅收起窗口（含 TUI 窗口）；展开还原 | 需求 #7：「不杀任何进行中进程」 |
| J6 | **人类感知必须与后台真实一致**：托盘橙 = 后端在跑；灰 = 仅 Electron 壳；状态判定以 live healthz + 端口 owner 为准，不以「我以为」为准 | 需求 #1/#2 的直接落地 |
| J7 | **X 关闭与托盘「退出」走同一确认对话框**（同一文案、同一三选项、同一动态策略）；TUI 退出提示「只关当前 TUI / 彻底关 eureka 系统」二选一 | 需求 #4/#5/#6：同一套人类可理解语义，不允许两套行为 |
| J8 | **eureka 模式下强制常驻托盘**（`getTray()` 视为 true）；chatbox 模式保持原 Cherry 行为不变 | 人类裁决 #1：常驻 Electron 托盘；Madoka 开关语义（eureka ON 才有托盘治理，OFF = 纯 chatbox） |
| J9 | **不做多标签/多窗口容器式托盘**；托盘由本实例 Electron 进程持有，多实例 = 多 Electron = 多托盘（天然成立） | 人类裁决 #1；避免新增独立守护进程 |
| J10 | **所有正式测试经 §4.13 唯一入口适配器**；双通道（A 机械化 + B MDLT）全绿才进人类活测；新增/改判据先红先证 | §4.10/§4.13/§4.16 全局纪律 |

### 2.1 [V] 价值判断节点（双重闸门：独立审查 + 人类裁决）

| # | [V] 节点 | 触发时机 | 说明 |
|---|---|---|---|
| V1 | 四锚草案定稿 | 本文件 + 三锚完成、GN-004 无 HARD 后 | 人类确认是否进入执行（由主线程提交） |
| V2 | 「共享核/桥/guardian 的最后实例归属判定」上线前 | 执行前 | (c) 归属判定涉及跨实例安全，需人类确认 kill 边界（尤其 opencode 4096 共享核的精确停止路径） |
| V3 | 写面清单追加到 `cherry-write-surface.md` 权威表 | 执行前 | 逐文件列名清单经人类批准后才可追加为正式授权表 |

## 三、闭合判据（每条挂独立证据，见 `checklist.md`）

| # | 闭合判据 | 承载工作包 | 证据形态 |
|---|---|---|---|
| FC1 | 托盘图标随后端健康切换：后端 healthz 200（kernel 或 bridge 任一可达）→ 橙；二者皆不可达 → 灰；切换在 ≤ 一个轮询周期内 | A1/A2 | MDLT：切后端前/后抓托盘图标资源名 + healthz 探针输出 |
| FC2 | 每实例一个托盘：N 个 eureka Electron 实例 → N 个托盘；tooltip 含实例标识 | A2 | MDLT：多实例截图/枚举 tray 对象 + tooltip 文本 |
| FC3 | 关闭窗口(X) 弹统一确认对话框，三选项（隐藏到托盘 / 彻底退出 Eureka / 取消）文案与托盘退出完全一致 | B1/B2 | 单测断言共用构造器 + MDLT 双入口各触发一次，框体文案比对 |
| FC4 | 选「隐藏到托盘」：主/mini/TUI 窗口全部隐藏，后台 PID 与监听端口**全部不变**；托盘菜单变「展开」 | B2/D1 | MDLT：hide 前后进程表 + 端口 owner 快照一致；窗口可见性 false |
| FC5 | 选「展开」：全部已登记窗口恢复可见；后台进程无变化 | D1 | MDLT：show 前后窗口可见性 true + 进程表不变 |
| FC6 | 单实例彻底退出：对应栈的共享核(4096/23336)、桥(8770)、guardian、HSG、AEP 与该 Electron **全部停止——仅当该实例实际使用该后端时**（未使用的后端不在停止集）；端口全部释放 | C1/C2/C3/C4 | MDLT：退出前后 PID/端口快照按「实际使用」集合清空；`--stop` 证据日志。**opencode 4096 精确停止入口缺失时该路径记 `BLOCKED`（见 `topology.md §六(d)`），不报产品红** |
| FC7 | 多实例退出其一：只停该实例自有进程；共享核/桥/guardian 与其他实例**存活且继续可用** | C1/C2/C3/C4 | MDLT：双实例，一退一留；共享端口 owner 不变；留者 healthz 仍 200 |
| FC8 | SI 实例彻底退出：其独占核/桥/guardian/HSG/AEP 全部停止；共享面未被触碰 | C1/C2/C3/C4 | MDLT：SI 退出前后快照；共享端口 owner 不变 |
| FC9 | 选「取消」或关闭确认框：不隐藏、不退出、进程无变化 | B1/B2 | MDLT：取消后进程/端口/窗口均不变 |
| FC10 | TUI 退出命令弹「只关当前 TUI / 彻底关 eureka 系统」二选一；选前者只停 TUI/PTY，eureka 后端继续；选后者由拥有该实例的 Electron 执行动态策略 | E1/E2/E3 | MDLT：TUI 内注入 `/quit` 两路各跑一次 + 控制端点收件日志 + 进程快照 |
| FC11 | spawned/machine TUI 只提供「只关当前 TUI」（无系统退出决策权） | E1 | MDLT：`--surface-parent` 起 TUI，断言无系统退出选项 |
| FC12 | 控制端点不可达/鉴权失败时，TUI「彻底关 eureka 系统」**不执行任何 kill**，仅关闭当前 TUI 并给出诚实提示 | E2 | 故障注入：停控制端点后触发；断言后端 PID 不变 + 提示出现 |
| FC13 | 所有 kill 路径均以精确 PID/端口 owner 或既有 `--stop` 实现；源码/命令审计无按名 kill | C2/C3 | 静态断言（grep 无 `taskkill /IM`、无进程名匹配 kill）+ 执行日志含 PID |
| FC14 | 「活实例计数 / isolation / 归属」三类判定对构造夹具可复算且与决策表一致 | C1/C2 | 单测：夹具 state/runtime_ports → 期望 scope；红先证两跑 |

> **判据粒度要求**：每条闭合判据至少映射一个工作包；每个工作包至少承载一条闭合判据（**双向覆盖无漏无余**）。跨点判据：FC6/FC7/FC8 横切 C1–C4；**FC10 横切 E1–E3；FC11=E1；FC12=E2**（E3 为端点/故障源，不单独作为 FC11/FC12 承载）。

## 四、输入契约（我接收什么）

| # | 输入 | 来源 | 稳定性 | 不可用降级 |
|---|---|---|---|---|
| 1 | 运行时状态真值 | `EurekaRuntimeManager.status()`（`steps{kernel,bridge,api,models,agent}` + `handles.{kernelBaseUrl,bridgeBaseUrl}`） | 稳定（本进程内） | 缺失 → 回落 live 端口/handles 探针 |
| 2 | 健康探针 | kernel/bridge `/healthz`（用解析后的 baseUrl，非硬编码 4096/23336） | 波动 | 探针失败 = 该后端不可达（灰） |
| 3 | 实例登记（计划面） | `test_reports/instances/<tag>/start_dev_state.json`（`status`/`isolation`/`ports`/`pid`/`bridge`/`kernel`） | 波动（可能陈旧） | 仅作候选；以 live 端口 owner 复核后才计活 |
| 4 | 运行期事实面 | `test_reports/runtime_ports*.json` + 实际监听 owner（netstat/`Get-NetTCPConnection` 等价） | 权威 | 文件缺失 → 以监听 owner 直判 |
| 5 | isolation | `state.isolation`（`shared`/`full`）；自身 `process.env.EUREKA_ISOLATION` / tag / offset 交叉核对 | 稳定 | 冲突 → 以 state.isolation 为准，并记 WARN |
| 6 | 精确停止入口 | `start_dev.py --stop`、`u0_kernel_standalone --stop`、`u0_bridge_standalone --stop`、`f34_eureka_guard_standalone --stop` | 稳定（既有） | 某入口不可用 → **不按名兜底**，诚实 BLOCKED（见 §八） |

## 五、输出契约（我产出什么）

| # | 产出 | 消费方 | 闭合判据 | 载体 |
|---|---|---|---|---|
| 1 | 后端健康状态（橙/灰）与变更事件 | TrayService | FC1 | 主进程内存 + IPC |
| 2 | 每实例托盘（图标/tooltip/菜单） | 人类 | FC1/FC2 | `TrayService` |
| 3 | 统一退出确认对话框（三选项） | WindowService / TrayService | FC3/FC9 | `EurekaExitConfirmService` |
| 4 | 退出作用域决策（单/多/SI）+ 精确 kill 执行与证据 | 退出流程 | FC6–FC8/FC13/FC14 | `EurekaExitOrchestrator` + 证据日志 |
| 5 | 窗口登记表 + hide/showAll + 托盘按钮态 | TrayService | FC4/FC5 | `EurekaWindowRegistry` |
| 6 | 本地控制端点 + descriptor + 鉴权 | module16 TUI | FC10–FC12 | `EurekaControlEndpoint` + `control_endpoint.json` |
| 7 | TUI 二选一退出语义 | 人类 | FC10/FC11 | module16 Rust |
| 8 | 逐文件写面清单（供追加权威表） | 主线程/人类 | V3 | 本文件 §附录A |

## 六、与相邻单元的接口

| 相邻单元 | 我依赖 | 我产出 | 共享面 | 边型 |
|---|---|---|---|---|
| `EurekaRuntimeManager` | status/handles/owned 描述 | 读取 | 主进程内存 | 接口 |
| `TrayService` | health 事件 + 窗口登记 + 确认服务 | 托盘 UI | `TrayService.ts` 写面 | 严格（同文件） |
| `WindowService` | 确认服务 + 窗口登记 | close 路由 | `WindowService.ts` 写面 | 严格（同文件） |
| `EurekaTuiLauncher` | 控制端点 env 注入 + TUI 窗口登记 | 拉起 TUI | `EurekaTuiLauncher.ts` 写面 | 严格（同文件） |
| module16 TUI | 控制端点 URL/token/descriptor | 系统退出请求 | 本地 HTTP + descriptor 文件 | 接口（跨进程） |
| `start_dev.py` / standalones | `--stop`（+ `--exclude-pid`） | 精确停止调用 | CLI/进程 | 严格（跨进程） |

## 七、红线（写边界与禁止操作）

- **本轮（规划）写面白名单（仅此）**：`.eureka/specs/gui-tray-lifecycle/**`。
- **本轮禁止写入**：任何代码（`cherry-studio-v1.9/**`、`modules/**`、`start_dev.py`、preload、IpcChannel 等）、`public/**`、`.eureka/.anchors/**`、`.trae/specs/s5-finalization/cherry-write-surface.md`（权威写面表）、根 `current-note.md`。
- **执行阶段（人类授权后）写面**：见 §附录A（逐文件列名，供追加权威表）；**未列名一律不可写**；不得以「同类文件/同目录」外推。
- **禁止动作**：按进程名 kill；多实例时杀共享资源；隐藏时杀进程；未确认即退出；跨实例写他人文件区段；在 `.eureka/**` 新建平行规则正本。
- **契约纪律**：控制端点属**内部通道**（非 `public/` 契约）；如判定需固化载荷契约，走 §4.5 s0601，不在本任务内。

## 八、风险与降级

| 风险 | 缓解 |
|---|---|
| 共享 opencode 4096 核的精确停止入口不完整（KernelManager 持有，非 standalone guard） | 优先用 KernelManager/provider 的 `disposeOwned`/owner-PID 精确停止；若缺 → **不按名兜底**，该路径记 `BLOCKED`/`当前不可判定` 并上报人类（V2） |
| 启动顺序竞态：退出编排器调用 `--stop` 时可能连带杀掉本 Electron | 给 `start_dev.py --stop` 增 `--exclude-pid <self>`；不可用时改**detached 延迟 stop + 立即 app.quit** 兜底 |
| 活实例判定被陈旧 state 文件欺骗 | 以 live 监听 owner 复核（事实面优先）；state 仅候选 |
| TUI 控制端点不可达导致「以为系统退了其实没退」 | 失败即**只关 TUI + 诚实提示**，绝不静默 kill（FC12） |
| 托盘图标资源缺失 | 新增橙/灰 build 资产；缺失 fail-visible 不可静默用旧图标 |
| 与 chatbox 模式行为冲突 | 新行为仅在 eureka 模式生效（J8）；chatbox 保持原路径 |
| 活实例计数/归属不可核实（H1） | **失效安全**：任一不可核实即视为「有他实例」→ 不杀共享面 + `BLOCKED`/当前不可判定（V2）；census→kill 间 TOCTOU 二次复核；**禁单实例全杀**（`topology.md §六(a)`） |
| 共享面无 sidecar/guard-path 托管导致静默留孤儿（C3） | 共享组件 `--stop` 前核实 sidecar/guard-path；不满足走 state 内 `kernel/bridge.pid` 精确 PID 或 `BLOCKED`（V2），**禁静默跳过**（`topology.md §六(d)`） |

## 九、独立审查记录

- `未拉起`（主线程负责 GN-004 前置审；本规划层不越级宣称闭合）。

## 十、交接状态（三段，强制）

- **(1) 工程过程**：读模板 → 只读取证（TrayService/WindowService/index.ts/EurekaRuntimeManager/EurekaTuiLauncher/start_dev/standalone/module16）→ 定档 L2 → 拆点/冲突图/MIS → 四锚落盘。
- **(2) 交接状态**：四锚草案 + 写面清单 + 测试计划已落盘 · 三值 = `已闭合`（2026-12-19 人类指令推进；固定 gen1→gen2；历史「未闭合」记录保留见上）
- **(3) 最终结果**：产出 5 文件（spec/topology/tasks/checklist/note）；决策表 (a)-(d) 已定（见 `topology.md §六`）；未闭合项见 `note.md §二`；接续入口 = 主线程自检 → GN-004 → 人类 `[V]`。

## 十一、失败回退点

| 触发 | 回退到 |
|---|---|
| GN-004 有 HARD | 修正四锚后**完整重审**（非只审修正点） |
| 人类否决某决策（如 kill 边界） | 回到拓扑 §六 决策表重定，不改已闭合证据 |
| 执行期精确 stop 入口不可用 | 不按名兜底；该退出路径记 BLOCKED 并上报人类（V2） |
| 活实例计数/归属不可核实（H1） | 视为「有他实例」+ 不杀共享面 + `BLOCKED`/当前不可判定（V2）；**禁单实例全杀**（`topology §六(a)`） |
| 共享面无 sidecar/guard-path 托管导致孤儿（C3） | 走 `topology §六(d)` 精确 PID 或 `BLOCKED`（V2），**禁静默留孤儿** |
| 写面清单被拒 | 回到 §附录A 调整列名；未获授权不进入执行 |

## 十二、证据落点

| 判据 / 工作包 | 主落点 | 第二落点 |
|---|---|---|
| FC1–FC2 (A) | `test_reports/gui-tray-lifecycle/**` | `note.md` |
| FC3–FC5/FC9 (B/D) | 同上 | `note.md` |
| FC6–FC8/FC13/FC14 (C) | 同上（含 `--stop` 日志 + PID/端口快照） | `note.md` |
| FC10–FC12 (E) | 同上（含控制端点收件日志） | `note.md` |
| 单测契约 (A 通道) | 各 `__tests__` 输出 | `tasks.md §四` 台账 |

## 十三、变更区（append-only）

> v1（`2026-12-04`）：初版，规划只读取证产出，四锚草案。
> v2（`2026-12-04`，GN-004 修正续接）：按 GN-004 **H1(HARD)+C1–C4(CAUTION)+S1–S5(SOFT)** 修正四锚。本文件仅做**最小同步**：J2 增失效安全不变量（H1）；FC6 条件化「仅当实际使用该后端」+ 4096 BLOCKED 回指 `topology §六(d)`（S5）；§八 增 H1/C3 缓解与回退；附录 A.2 M6 改必改/不改二值 + 判据（S2）；新增 §A.7 测试落点（S2）。**FC 编号语义未变**；结构性修正落 topology/tasks/checklist/note（见 `note.md §五/§九`）。
> v3（`2026-12-04`，GN-004 第二轮完整重审修正续接）：按 **N1(HARD)+N2–N6** 修正。**N1** 采纳方案 **(B) 承认真依赖**：明确依赖链 **E3→E2→E1**，E1 不再在 W1；**N2** FC 承载对齐 `FC6/FC7/FC8 = C1/C2/C3/C4`、`FC13 = C2/C3`；**N4** J4 补 FC6「实际使用」口径；**N5** 附录 A.3 补测试自省通道（`eureka.test.requestClose`/`eureka.tray.invoke`/`eureka.exit.request` 等）逐文件列名 + `EUREKA_TEST_HOOKS=1` 门控 + 生产禁用纪律；**N6** `selfIsOnly` 定义强化落 `topology §六(a)`/C1 brief。**FC 编号语义未变**；结构性修正（波次/MIS/依赖）落 topology/tasks/checklist/note（见 `note §十`）。
> v4（`2026-12-04`，冻结前收尾续接）：按 GN-004 第三轮 **CAUTION（无 HARD）** 的 **G-1/G-2/G-3** 处置。**G-1** 唯一改动 = 本文件「判据粒度要求」句：「FC10/FC11/FC12 横切 E1–E3」→「**FC10 横切 E1–E3；FC11=E1；FC12=E2**（E3 为端点/故障源，不单独承载）」（三方对齐落 topology/checklist/tasks，见 `note §十一`）。**FC 编号语义未变**；**未新增 HARD**。

---

## 附录A：逐文件写面清单（供人类授权后追加到 `cherry-write-surface.md`）

> **性质**：这是**待授权清单**，不是授权本身；本轮**未写**权威表。全部逐文件列名，禁止「同类外推」。`区段/新增` 列说明改动位置。

### A.1 cherry 主进程（新增）

| # | 文件（相对 `cherry-studio-v1.9/`） | 类型 | 区段/新增 | 职责 |
|---|---|---|---|---|
| N1 | `src/main/services/EurekaExitOrchestrator.ts` | 新增 | 全文 | 退出作用域决策 + 精确 stop 编排 + 验证 + 证据日志（(a)-(d) 落地） |
| N2 | `src/main/services/EurekaInstanceCensus.ts` | 新增 | 全文 | 活实例计数 + isolation + owned/shared 归属发现 |
| N3 | `src/main/services/EurekaBackendHealthService.ts` | 新增 | 全文 | healthz 轮询（resolved kernel/bridge url）→ 橙/灰事件 |
| N4 | `src/main/services/EurekaWindowRegistry.ts` | 新增 | 全文 | main/mini/TUI 窗口登记 + hideAll/showAll + hidden 状态 |
| N5 | `src/main/services/EurekaControlEndpoint.ts` | 新增 | 全文 | 127.0.0.1 本地控制 HTTP + token 鉴权 + descriptor 写盘 + `/control/system-quit` |
| N6 | `src/main/services/EurekaExitConfirmService.ts` | 新增 | 全文 | 统一原生 dialog（三选项），X 与托盘共用；文案走 main locales |
| N7 | `build/tray_icon_eureka_orange.png` | 新增资产 | 全文 | 橙 logo（后端在跑） |
| N8 | `build/tray_icon_eureka_gray.png` | 新增资产 | 全文 | 灰 logo（仅壳） |

### A.2 cherry 主进程（修改，逐区段）

| # | 文件 | 类型 | 区段/新增 | 改动 |
|---|---|---|---|---|
| M1 | `src/main/services/TrayService.ts` | 修改 | `createTray` / `updateContextMenu` / `updateTray` / `watchConfigChanges` / `quit` + 新增 eureka 分支方法 | 橙/灰图标、tooltip、菜单{显示窗口 / 隐藏\|展开 / 退出}、隐藏态按钮切换、退出走确认服务 |
| M2 | `src/main/services/WindowService.ts` | 修改 | `setupWindowLifecycleEvents` 的 `close` 处理 + 主/mini 窗口创建处登记 | eureka 模式 close → 统一确认（三选项），不再静默 hide；登记窗口 |
| M3 | `src/main/index.ts` | 修改 | app ready bootstrap（初始化 N1–N6、强制托盘）+ `before-quit` + `will-quit` | eureka 模式初始化 + 退出编排 + 控制端点清理 |
| M4 | `src/main/services/EurekaRuntimeManager.ts` | 修改 | `status`/`handles` 邻近新增只读描述方法（ownership/resolved url） | 供 N2/N1 读取 owned/shared 与 health url（不改生命周期语义） |
| M5 | `src/main/services/EurekaTuiLauncher.ts` | 修改 | `buildTuiSpawnEnv` / `spawn` / `createBrowserWindow` | 注入 `EUREKA_CONTROL_BASE_URL`/`TOKEN`/`INSTANCE_TAG`；登记 TUI 窗口到 N4 |
| M6 | `src/main/services/EurekaInstanceLauncher.ts` | 修改（**必改/不改二值**） | env 注入区段 | **判据**：若 N5 descriptor 路径需要 per-instance tag/isolation 注入 → **必改**（注入 `EUREKA_INSTANCE_TAG`/`EUREKA_ISOLATION`）；若 N5 可从既有 env 推导、无需新增 → **不改（N/A）**且须在 E3 brief 注明推导来源。**不得停留「可选」含糊态** |

### A.3 通道 / preload（逐文件）

| # | 文件 | 类型 | 区段/新增 | 改动 |
|---|---|---|---|---|
| C1 | `packages/shared/IpcChannel.ts` | 修改 | 新增 eureka tray/exit/health/hide channel 常量 + **测试自省常量**（`eureka.test.requestClose`/`eureka.tray.invoke`/`eureka.exit.request`/`eureka.tray.describe`/`eureka.window.describe`/`eureka.test.describe`，仅 `EUREKA_TEST_HOOKS=1` 启用） | 新 IPC 键（TypeScript 面） |
| C2 | `packages/shared/IpcChannel.js` | 修改 | 与 C1 同键镜像（含测试自省常量） | **必须同步**（Vite 运行时权威 `.js`；只改 `.ts` 会死键） |
| C3 | `src/preload/index.ts` | 修改 | contextBridge 暴露区段新增 `window.eureka.*` + **`window.eureka.test.*`**（`requestClose`/`tray.invoke`/`exit.request`/`tray.describe`/`window.describe`/`describe`） | getHealth / onHealthChange / hideAll / showAll；测试自省通道**仅 `EUREKA_TEST_HOOKS=1` 暴露** |
| C4 | `src/preload/preload.d.ts` | 修改 | 类型声明追加（含 `window.eureka.test.*`） | 与 C3 对应类型 |
| M3 | `src/main/index.ts` | 修改 | 注册测试自省 IPC handler（`ipcMain.handle`，见 A.2 M3） | **仅 `EUREKA_TEST_HOOKS=1` 注册**；生产构建不注册（回调委托 `EurekaControlEndpoint`/`WindowService`/`TrayService`/`EurekaExitOrchestrator`） |

> **测试自省通道写面纪律（N5）**：`eureka.test.requestClose` / `eureka.tray.invoke` / `eureka.exit.request` / `eureka.*.describe()` 是为替代人工点选而设的**内部测试驱动通道**，非 `public/` 契约。① **逐文件列名**（C1/C2/M3/C3/C4），**不泛化为「同类文件/同目录」**；② **仅测试 env（`EUREKA_TEST_HOOKS=1`）开启，生产默认禁用**——未设该 env 时通道常量不注册、preload 不暴露、handler 不生效；③ 生产构建须有静态断言证明这些通道在非 test env 下不可达（并入 FC13 静态审计）。

### A.4 i18n（三语，`eureka.*` 命名空间）

| # | 文件 | 类型 | 区段/新增 | 改动 |
|---|---|---|---|---|
| I1 | `src/renderer/src/i18n/locales/zh-cn.json` | 修改 | 新增 `eureka.tray.*` / `eureka.exit.*` | 菜单/对话框/TUI 退出文案（简中） |
| I2 | `src/renderer/src/i18n/locales/en-us.json` | 修改 | 同上 | 英 |
| I3 | `src/renderer/src/i18n/locales/zh-tw.json` | 修改 | 同上 | 繁中 |

### A.5 module16 Rust TUI（逐文件）

| # | 文件（相对 `modules/模块16_TUI终端面/`） | 类型 | 区段/新增 | 改动 |
|---|---|---|---|---|
| R1 | `src/main.rs` | 修改 | 顶部 `mod` 声明 | `mod control;` |
| R2 | `src/control/mod.rs` | 新增 | 全文 | 控制端点客户端模块导出 |
| R3 | `src/control/client.rs` | 新增 | 全文 | 读 env/descriptor + `ureq` POST `/control/system-quit`（token），失败诚实返回 |
| R4 | `src/ui/command.rs` | 修改 | `Intent` 枚举 / 命令表 / `dispatch` | 新增 `QuitCurrent` / `QuitSystem`；`/quit` 语义改二选一 |
| R5 | `src/app.rs` | 修改 | `request_confirm_quit` / `apply_intent` / `run` | 二选一确认；系统退出调 R3；spawned 仅当前 TUI |
| R6 | `src/ui/modal.rs` | 修改 | confirm 多选项支持 / 文案渲染 | 承载二选一确认 UI |
| R7 | `src/ui/layout.rs` | 修改 | 键位路由（Ctrl-C/Ctrl-D/Ctrl-Q/leader q） | root/root_gui 走二选一；spawned 直接关当前 |

### A.6 启动栈 / 守护（精确 kill 接口）

| # | 文件（相对工程根） | 类型 | 区段/新增 | 改动 |
|---|---|---|---|---|
| P1 | `start_dev.py` | 修改 | argparse（`--stop` 增 `--exclude-pid`）+ `cmd_stop` + `_stop_instance` + `_run_guard_stop` 透传 | 实例精确停止时**不杀发起的 Electron**；shared/full 语义不变 |
| P2 | `modules/模块0_核适配层/f34_eureka_guard_standalone.py` | 核实/可能修改 | `--stop` 路径 | **先核实** guardian/HSG/AEP 精确停止覆盖；仅确认缺口才改（待执行核实） |
| P3 | `modules/模块0_核适配层/u0_kernel_standalone.py` | 核实 | `--stop` | 已具备 `--stop`（停 guard + 核，精确 PID）；确认可独立用于「最后实例共享核清理」 |
| P4 | `modules/模块0_核适配层/u0_bridge_standalone.py` | 核实 | `--stop` | 已具备 `--stop`（停守护 + 桥，精确 PID）；确认共享桥清理 |

### A.7 测试文件落点（S2）

> **二选一，执行前定并登记**：① 单测随实现同批落 cherry（`cherry-studio-v1.9/src/main/services/__tests__/*.test.ts` 或既有 vitest 约定目录，**须逐文件补入 §A.1/§A.2 式列名**）；② 若判定测试文件不宜进 cherry 写面 → **测试落 `test_reports/gui-tray-lifecycle/tests/**` 自管**（不改 cherry 写面清单）。module16 测试随 `cargo test` 在 crate 内（`src/**` 同 crate）或 `test_reports` 快照。**不得留「测试落点未定」含糊态**（否则 FC 证据无独立可复算载体）。

> **说明**：P2/P3/P4 以「先核实、仅缺口才改」处理；P3/P4 现有 `--stop` 已满足精确停止语义（见 `note.md §四` 取证）。
