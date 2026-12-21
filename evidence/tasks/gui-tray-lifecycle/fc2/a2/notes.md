# f48 W2 / A2 · FC2（每实例 tray + tooltip 含实例标识）证据

> 本文件记录 A2 在通道 A 单测层的 FC2 载体证据（图标资产合法 + tooltip 含实例标识 + 菜单态）。
> **FC2 端到端 MDLT（N 实例枚举 tray 对象 / getToolTip 文本清单）属后续波，本点未做 → 未闭合。**

## 图标资产（N7/N8，fail-visible 已核）

由 Python（zlib+struct，不依赖 PIL）生成合法 PNG，生成后校验非空 + PNG magic + IHDR 尺寸：

| 资产 | 语义 | 字节 | PNG magic | 尺寸 | MD5 |
|---|---|---|---|---|---|
| `build/tray_icon_eureka_orange.png` | orange（后端可达） | 159 | ✓ | 32×32 | `7afe60afb7509639a63b7231fbb7bea4` |
| `build/tray_icon_eureka_gray.png` | gray（仅壳） | 160 | ✓ | 32×32 | `e28778f52ce1718966003d3247313edb` |

颜色：橙 ~#F59E0B / 灰 ~#9CA3AF；均为 RGBA 圆盘形态 32×32。

## tooltip（含实例标识）

代码：`buildEurekaTrayTooltip(instanceTag)` → `Eureka Agent · <tag>`；`resolveEurekaInstanceTag(env)` 优先注入，其次 `process.env.EUREKA_INSTANCE_TAG`，缺失回落 `default`（不抛）。

单测断言（GREEN 通过）：
- `buildEurekaTrayTooltip('inst-7')` 含 `inst-7`；空 tag 含 `default`。
- `resolveEurekaInstanceTag({EUREKA_INSTANCE_TAG:'  inst-9  '})` = `inst-9`；空 env = `default`。
- 实例启用后 `Tray.getToolTip()` 替身文本含注入的 `inst-7`。

## 菜单（结构 / 两态）

`buildEurekaTrayMenu({health,hidden,instanceTag,locale})` → 结构：
`[show, toggle, separator, quit]`；`toggle` 文案 = `hidden ? expand : hide_window`。
单测断言非 hidden = 隐藏、hidden = 展开；含「显示窗口」「退出 Eureka」。

## 引用

- 单测：`cherry-studio-v1.9/src/main/services/__tests__/TrayService.eureka.test.ts`
- GREEN/RED 日志与结果：`../fc1/a2/{GREEN.log,RED.log,result.json}`
