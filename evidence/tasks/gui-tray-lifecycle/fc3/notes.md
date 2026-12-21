# FC3 证据（B1 · 统一退出确认三选项）

## 结论

- 通道 A 单测：**GREEN**（7 passed）。
- 三值：**未闭合**（通道 B 双入口 MDLT 文案比对未做；A2/B2/C2 尚未接线）。

## 判据映射

- FC3：X 关闭与托盘退出共用同一构造器，三选项文案完全一致。
- 单测断言：`closeOptions(t)` 与 `trayQuitOptions(t)` 返回同一 `buildExitConfirmOptions(t)` 结构；`choices` 顺序固定 `hide|quit|cancel`；`buttons` 与 `eureka.exit.confirm.*`（zh-cn）文案一致。
- 静态断言：`WindowService.ts` 的 eureka close 分支引用 `EurekaExitConfirmService` 的 `confirmEurekaExit` / `applyEurekaExitChoice`，且以 `isMadokaEnabled()` 进入。

## 红先证（两跑制）

- RED：反事实断言「X 与托盘退出文案应不相等」→ `AssertionError`，rc=1（`RED.log`）。
- GREEN：正向断言「文案相等」→ 通过，rc=0（`GREEN.log`）。
- 最终测试文件仅保留 GREEN 断言。

## 边界

- B1 不实现 hide 执行（B2）与退出编排（C2）；WindowService eureka 分支仅弹统一确认并留痕，hide/quit 执行均延后。
- chatbox 模式（`isMadokaEnabled() === false`）完全走原 Cherry close 路径，未改动其字节。
