# f43 UI 构思索引（ui3）

> 本目录 = f43 启动 / 预热 UI 重构的**构思证据与分叉原稿**。主交付 = 可审 MD（见下）。本轮**未改任何代码/配置/进程**。

## 主交付（人类审阅入口）

- **`.trae/specs/f43-startup-runtime/UI_REDESIGN_CONCEPT.md`** —— 整合稿：设计原则、两个表面、启动 splash、预热呼吸灯、文案 deck、视觉规范、信息架构、A/B/C 方向对比、实施边界/风险、≤6 个待裁决问题。

## 分叉叶原稿

| 叶 | 文件 | 贡献 |
|---|---|---|
| A 文案 / 信息架构 | `leaves/leaf_A.md` | 三套文案 deck、删除清单、坏例→好例、A 推荐 |
| B 启动动画 / 布局 | `leaves/leaf_B.md` | 380×200 像素规格、不重叠证明、动效、反例诊断、DPI 坑 |
| C 预热呼吸灯 | `leaves/leaf_C.md` | 五态状态机、位置安全区、hover、IPC 诚实对接、机测锚点 |
| D 架构可行性 | `leaves/leaf_D.md` | Tk/B/C 对照、A+ 推荐、写面与授权、130 测试影响 |

## 一句话结论

启动 splash 只覆盖到 `chatbox_ready`（≈2.1s，极简真实信号）；预热整段移出 splash，落到 chatbox 右下角 10px 呼吸灯（黄呼吸→绿→淡出消失，hover 才展开真实五阶段）。文案推荐「极简留白」；载体推荐「Tk splash + renderer 呼吸灯」低风险基线，高级感升级路径为 Electron 独立 splash 窗（待人类裁决）。
