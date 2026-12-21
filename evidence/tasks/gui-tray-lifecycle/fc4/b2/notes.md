# f48 W3 · B2 notes（WindowRegistry + WindowService/TrayService 接线）

## 改动文件（绝对路径 + 区段）

1. `D:\eureka_agent\cherry-studio-v1.9\src\main\services\EurekaWindowRegistry.ts`（**新增 N4，全文**）
   - `EurekaWindowKind` / `EurekaWindowLike` / `EurekaWindowRegistryDeps` / `EurekaWindowRegistry` / `eurekaWindowRegistry` 单例，逐字对齐组级冻结契约。
   - `hideAll()`：只 hide 可见且未销毁窗口，返回本次实际隐藏数；`isHidden()=true`；不 close/destroy/kill。
   - `showAll()`：恢复未销毁且不可见窗口，返回本次 show 数；`isHidden()=false`。
   - `register/unregister/clear/describe`；默认发现源 `BrowserWindow.getAllWindows()`，未登记窗口归类 `tui`。
   - 用 `import * as electron`，默认发现源在闭包内惰性取 `BrowserWindow`，避免测试替身缺 `BrowserWindow` 命名导出时炸其它模块。
2. `D:\eureka_agent\cherry-studio-v1.9\src\main\services\WindowService.ts`（**仅窗口登记段**）
   - `import { eurekaWindowRegistry }`。
   - `setupWindowLifecycleEvents(mainWindow)` 开头 `register('main', mainWindow)`；`closed` 时 `unregister(mainWindow)`（不改 B1 的 close/eureka 确认区段）。
   - `createMiniWindow` 创建并 `setupWebContentsHandlers` 后 `register('mini', this.miniWindow)`；`closed` 时 `unregister`。
3. `D:\eureka_agent\cherry-studio-v1.9\src\main\services\TrayService.ts`（**仅 hide/show 段接线**）
   - `import { eurekaWindowRegistry }`。
   - `enableEurekaTray` 中：调用方未传 `hideAll`/`showAll` 时，缺省指向 `() => eurekaWindowRegistry.hideAll()` / `showAll()`；显式传入者优先。既有 `toggleEurekaHidden()` 已实现「隐藏→hideAll+setEurekaHidden(true)」「展开→showAll+false」「取消不 hide」，本点仅补缺省接线，未改 A2 图标/tooltip/quit/确认逻辑。
4. `D:\eureka_agent\cherry-studio-v1.9\src\main\services\__tests__\EurekaWindowRegistry.test.ts`（**新增**）
5. `D:\eureka_agent\cherry-studio-v1.9\src\main\services\__tests__\TrayService.hideWiring.test.ts`（**新增**；不改既有 `TrayService.eureka.test.ts`）

## 判据映射

- **FC4**：`hideAll` 收起 main/mini/发现的 TUI 可见窗口、不可见者不 hide、`isHidden()=true`；`describe()` 全 `isVisible=false`。单测 GREEN 通过；真实进程/端口不变属 MDLT，未闭合。
- **FC9（取消不 hide）**：`TrayService.hideWiring` 断言确认框「取消」不调用 `registry.hideAll`、hidden 不变；`WindowService` 取消路径未改（B1 既有）。
- **FC3（共用构造器）**：B1 承载，本点未改确认构造器。
- **J5（hide 不杀进程）**：单测断言 `process.kill` / `window.close` / `window.destroy` 全程 0 调用。

## 语义口径说明（残余）

- `hideAll` 幂等按「终态一致」实现：第二次调用返回 0（无可隐藏者）、不重复 hide、`describe()` 与首次后一致、`isHidden()` 恒 true。组级契约「返回实际隐藏数」与「连调两次同一结果」在数值上张力，本叶取「实际隐藏数 + 终态幂等」——如 C4/D1 需要 `hideAll()` 返回稳定窗口总数，请在集成点调整口径（已上报，不改本点契约）。
- `showAll` 按组级契约「恢复全部已登记/发现窗口可见」实现，会显示当前所有不可见窗口（含并非由本 registry 隐藏者）；真实场景若出现「独立隐藏的快速助手窗口被展开误显示」，D1/C4 集成时可收窄为「仅恢复 hideAll 记录的窗口」。
- `WindowService` 的 `confirmEurekaClose` 的 `hide` 分支仍只记日志（deferred，B1 既有），未在本点接 `eurekaWindowRegistry.hideAll()`；如需「X 关闭 → 隐藏到托盘」真正生效，属 C4/D1 集成接线（本点写面仅登记段，不改 B1 区段）。

## 证据

- `GREEN.log` / `RED.log` / `typecheck.node.log` / `result.md`（同目录）
- FC9 取消语义：`..\..\fc9\b2\`（GREEN/RED/result.md/notes.md）

## 三值

- B2 = **未闭合**（通道 A 单测通过；通道 B / MDLT 端到端、C4/D1 集成接线属后续）。
