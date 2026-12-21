# f48 W4.1 · FC13 静态审计（编辑文件无按名 kill）

> 判据：本批编辑文件不得引入按名 kill 形态；未新增 kill 路径。
> **三值：局部静态通过；FC13 全量（kill 全路径精确 PID 正向证明 + 执行日志）仍归 C2/C3，未闭合。**

## 1. 扫描对象

编辑/新增的 7 个文件（4 生产 + 3 测试）：
`EurekaInstanceCensus.ts` · `EurekaLifecycleBootstrap.ts` · `EurekaTuiLauncher.ts` · `WindowService.ts` ·
`EurekaInstanceCensus.test.ts` · `EurekaLifecycleBootstrap.w41.test.ts` · `EurekaTuiLauncher.w41.test.ts`。

按名 kill 形态：`taskkill /IM` / `Stop-Process -Name` / `pkill -f` / `wmic process where name=` / `psutil name=`。

## 2. 结果

全部 5 类按名 kill 形态 **0 命中**（见 `static_audit.log`）；非按名原语：
- `EurekaInstanceCensus.ts`：`process.kill(pid, 0)`（**仅探活，不终止**）。
- `EurekaLifecycleBootstrap.ts`：`child.kill()`（超时只杀精确子 PID；entry/args 来自 `ExitPlan`）。
- `EurekaTuiLauncher.ts`：`spawn`（精确二进制路径）。
- `WindowService.ts`：`app.quit()` / `eurekaWindowRegistry.hideAll()`（不 kill）。

## 3. 结论

- 本批**未新增**任何 kill 路径；close 的「彻底退出」仅 `app.quit()`（触发 before-quit → C2 精确停）。
- **不宣称 FC13 全局闭合**：完整 FC13 的「kill 全路径精确 PID 正向证明 + 执行日志含 PID」仍由 C2/C3 承载，本轮未改动 C2/C3。
