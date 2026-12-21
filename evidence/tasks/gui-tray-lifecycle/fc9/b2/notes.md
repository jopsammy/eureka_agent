# f48 W3 · B2 notes（FC9 取消语义 + 缺省接线）

## 覆盖范围

- 本目录证据聚焦 **FC9 取消语义** 与 **TrayService hide/show 缺省接线**，由新增
  `src/main/services/__tests__/TrayService.hideWiring.test.ts` 承载。
- 未修改既有 `TrayService.eureka.test.ts`（其取消路由断言仍保留）；新增文件独立隔离 electron 依赖。

## 关键依赖

- `vi.mock('../EurekaWindowRegistry')` 注入 `{ hideAll, showAll, isHidden }` 替身，只断言调用关系，
  不触达真实窗口；registry 本体行为由 `..\..\fc4\b2\EurekaWindowRegistry.test.ts` 覆盖。
- `vi.mock('electron')` 提供 MockTray / Menu / dialog 替身；不真实开窗。

## 判据映射

- **FC9**：取消 → `registry.hideAll` 未调、`registry.showAll` 未调、`hidden` 仍 false。
- **FC4**：缺省「隐藏」→ `registry.hideAll`；「展开」→ `registry.showAll`（与 fc4 目录形成接线侧证据）。

## 残余 / 未闭合

- FC9 完整端到端（取消后进程表/端口 owner/窗口可见性三快照均不变）属 MDLT，未闭合。
- `WindowService` X 关闭确认框的取消分支由 B1 既有路径覆盖，本点未改。

## 证据

- `GREEN.log` / `RED.log` / `GREEN.regression-a2.log` / `result.md`
