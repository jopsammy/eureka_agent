# f48 W2 / A2（TrayService eureka 托盘）· 通道 A 证据

- 点：`A2`（拓扑 §三 A2 行 / §九 A2 brief）
- 判据承载：`FC1`（图标随健康切换）/ `FC2`（每实例 tooltip 含实例标识）
- 三值：**A2 通道 A 单测 = 已闭合（仅单测）**；**FC1/FC2 端到端 MDLT 属后续波 = 未闭合**。整体不越级宣称闭合。

## 两跑制（红先证）

| 跑 | 命令 | RC | 结果 | 证据 |
|---|---|---|---|---|
| GREEN | vitest main project 单跑 `TrayService.eureka.test.ts`（无 env） | `0` | 12 passed / 3 skipped（RED 用例默认跳过） | `GREEN.log` |
| RED | 同上 + `EUREKA_A2_RED=1` | `1` | 3 failed（反事实断言按预期失败）/ 12 passed | `RED.log` |

RED 失败三条（均为反事实，GREEN 下被跳过）：
1. 「orange 图标应等于 gray 图标」→ 实际两资产不同 → 断言失败。
2. 「hidden 态应显示『隐藏』文案」→ 实际为 `Expand` → 断言失败。
3. 「quit 选择应直接 app.quit」→ app.quit 未被调用（走 onConfirmedQuit 路由）→ 断言失败。

> RED 失败 = 判据非恒真；GREEN 通过 = 正向判据成立。两跑同时成立。

## 覆盖要点（GREEN 12 条）

- `selectEurekaTrayIcon('orange'|'gray')` → 两不同非空资产路径（`/build/tray_icon_eureka_{orange,gray}.png?asset`）。
- health 事件到达后托盘图标随 `orange→gray` 切换（applyEurekaTrayIcon）。
- 菜单模板：非 hidden = 显示窗口 / 隐藏 / 退出 Eureka；hidden = 展开。
- tooltip 含实例标识（注入 / `EUREKA_INSTANCE_TAG` / 默认值，缺失不抛）。
- 实例启用 = 强制常驻托盘 + 走 `eureka.tray.*` 文案。
- **未启用 eureka 保持 Cherry 原 chatbox 托盘菜单**（含 `tray.show_window` / `tray.quit`，不含 `eureka.tray.quit`）。
- 退出路由：show→quit 调 `onConfirmedQuit`；show→hide 调 `hideAll`；show→cancel 两者皆不调；**三路 app.quit 均未被调用**；缺省回调安全降级。
- `enableEurekaTray` 模块入口作用于已构造单例。

## 说明

- 单测经 `tests/main.setup.ts`（electron 由本测试文件 `vi.mock('electron')` 覆写 + WindowService/SelectionService 替身隔离），断言只在纯函数/实例行为层，不改生产语义。
- 图标资产由 Python(zlib+struct) 生成，见 `../../fc2/a2/notes.md`（PNG magic/尺寸/指纹）。
- 未做：B2/D1（hideAll/showAll 实现）与 C2（kill 编排）；本点仅注入回调、安全 no-op。
