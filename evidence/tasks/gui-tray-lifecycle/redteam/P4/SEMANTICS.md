# f48 红队 P4 · 退出语义与人类意图一致性

- 日期：2026-12-04
- 依据：P1 单测（vitest 134 pass / cargo 459 pass）、P2/P3 live、源码实证（file:line）。
- 口径：只报证据可支撑的「满足 / 未实机覆盖 / BLOCKED 诚实」；不把单元当实机、不空口宣称。

## 一、逐条一致性

### 1) X 关闭 = 三选项（隐藏到托盘 / 彻底退出 / 取消）
**满足（单元级，且 X 与托盘共用同一构造器）。**
- `EurekaExitConfirmService.ts:34` `EUREKA_EXIT_CHOICE_ORDER = ['hide','quit','cancel']`；`:36 buildExitConfirmOptions` 生成三选项；`:52 closeOptions`（X 关闭）与 `:56 trayQuitOptions`（托盘退出）**返回同一构造器** → J7「X 与托盘同一确认对话框/同文案/同三选项」成立。
- `applyEurekaExitChoice`：`hide→handlers.hide`、`quit→handlers.quit`、`cancel→无动作`（`:73-84`）。
- 单测：`EurekaExitConfirmService.test.ts`（7 pass）+ `TrayService.eureka/hideWiring/expandWiring`（12/4/2 pass）+ `EurekaWindowRegistry`（9 pass）全绿。
- **实机覆盖**：未做人类 GUI 点击（按纪律不做纯点选）；X→三选项的「框体文案 = 托盘文案」由单测同构造器断言保证。

### 2) 彻底退出 = 单实例全杀 / 多实例只杀自有 / SI 全杀 / 不可核实→multi 不杀共享+BLOCKED
**满足（决策树单元全绿 + live 单/SI 实测；multi-shared live 未构造，单元覆盖）。**
- 单实例（shared 唯一，四条件 AND 真）：`EurekaExitOrchestrator.test.ts:86`「killShared=true；共享面按『实际使用』入 kill 集；`--stop --exclude-pid <selfPid>`；toctou 复核」；`:108` 未实际使用的共享面不入 kill 集（J4 口径）。
- 多实例：`:123`「killShared=false；共享核/桥/guardian 不在 targets；仅本实例自有」（J2）；反事实 `:321`（multi 下共享核入 kill 集必须 AssertionError）。
- SI(full)：`:148`「独占全停、共享面不触碰」；`:165` SI 独占 ownership=unverifiable → 该组件 blocked 不杀。
- 不可核实（H1 失效安全）：`:180`「四夹具均判 multi，共享面不入 kill 集」；census `:76/:90/:105/:239`（self∉alive / candidateIncomplete / aliveCount==2 / 不可核实 → multi）。
- 4096 共享核缺精确停止：`:208`「4096 使用且无 disposeOwned → 4096 路径 blocked，且无按名兜底 target」→ **该路径 BLOCKED 诚实**（不报产品红、不按名）。
- **live 实测**：P2 三轮 full-isolation 单实例 `start_dev --stop` → 本实例自有栈全停（child/dev + guard_stops kernel/bridge rc0），**共享核 23336 owner 不变**；P3(c) 启动中并发 stop 亦无孤儿。
- **未实机覆盖（诚实）**：① 多实例 **shared** 双实例 live 未构造（外部测试正 churn 共享 23336，构造会冲突/误判 → 单元决策树覆盖，标 BLOCKED-live）；② 「单实例 shared 时全杀共享核/桥/guardian」的 live 路径未跑（同上共享面被外部占用）；③ 4096 legacy live 路径未跑（缺 disposeOwned，按 BLOCKED 语义，单元覆盖）。

### 3) 隐藏（hide）不杀任何进行中进程
**满足（逻辑 + 单元）；未实机点选。**
- `applyEurekaExitChoice('hide')` 仅调 `handlers.hide`，**无任何 stop/kill 调用**（`EurekaExitConfirmService.ts:77-80`）。
- `EurekaWindowRegistry` 的 hideAll 仅隐藏已登记窗口（`EurekaWindowRegistry.test.ts` / `hideWiring.test.ts` 4 pass 绿）。
- 结构上 hide 路径与 `EurekaExitOrchestrator`（kill 编排）**不相交**，不可能触发进程终止。
- 实机未做人类点选（纯 UI 交互）；逻辑隔离 + 单测已足判「隐藏不杀进程」。

### 4) TUI 退出 = 只关当前 / 彻底关 eureka 系统
**满足（cargo 单测实证）；未实机跑 TUI 实例。**
- `app.rs request_quit`（`:2074`）：`decision::root_spawned::can_decide(mode)` 为真（root/root_gui）→ 弹 `[QuitCurrent, QuitSystem, No]` 二选一+取消（`:2080-2084`）；否则（spawned）→ 直接 `self.quit()`（仅关当前 TUI，**无系统退出项**）。
- `request_system_quit`（`:2093`）：仅 root 可请求；spawned 降级。
- `on_modal_confirm`（`:2051`）：`QuitSystem → execute_system_quit()`（经 E2 control client → E3 控制端点），`QuitCurrent → quit()`。
- 单测：`app.rs:2723-2881` 覆盖 root 三选项、选 QuitCurrent 只停 TUI 不调 system handler、spawned request_quit 直接关当前、spawned QuitSystem 降级关当前。cargo 459 pass（唯一失败为既有无关 cjk 歧义宽度）。
- FC12（控制端点不可达/鉴权失败 → 不 kill，仅关当前+诚实提示）由 E2 `control/client` 失败诚实返回 + 既有 fc12 单测覆盖（P1/既有证据）。
- **未实机覆盖**：live TUI `/quit` 两路未跑（需 TUI 实例 + 控制端点注入）；cargo 单测覆盖语义。

## 二、汇总

| 人类意图点 | 结论 | 实机覆盖 |
|---|---|---|
| ① X 关闭=三选项（隐藏/退出/取消） | 满足（X 与托盘同构造器） | 未点选（单元） |
| ② 彻底退出：单实例全杀 | 满足（单元+SI live） | shared-single live 未跑（单元） |
| ② 多实例只杀自有（不杀共享） | 满足（单元决策树+红先证） | shared 双实例 live 未构造（外部 churn，单元覆盖） |
| ② SI 全杀独占 | 满足 | **live 实测 PASS**（P2 三轮） |
| ② 不可核实→multi 不杀共享+BLOCKED | 满足（H1 四夹具单元） | 未实机（单元） |
| ② 4096 缺精确停止→BLOCKED 无按名 | 满足（单元） | 未实机（BLOCKED 语义） |
| ③ 隐藏不杀进程 | 满足（逻辑+单元） | 未点选（逻辑隔离） |
| ④ TUI 只关当前 / 彻底关 | 满足（cargo 单测） | live TUI 未跑（单元） |

## 三、结论
- **退出语义与人类意图一致（以单元 + 可得的 live 证据支撑）**：三选项、隐藏不杀、单/SI 全杀、多实例不杀共享、不可核实失效安全、4096 诚实 BLOCKED、TUI 二选一均成立。
- **未实机覆盖项（诚实标注）**：shared-single 全杀 live、multi-shared 双实例 live、4096 live、TUI live `/quit` 两路、X/托盘点选——均由单测语义覆盖，实机因外部共享面被并行测试占用/需 GUI 点选而未做，**不据此宣称「实机全绿」**。
