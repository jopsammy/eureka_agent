# f42 TUI 独立窗口渲染修复（黑边 / 逐行错位）—— 证据与交接

> 修复叶回报；run-scoped 目录 `test_reports/f42-tui-terminal-window/run-20261201-fix1/`。
> 写面：仅 `cherry-studio-v1.9/src/renderer/tuiTerminal.html` + `src/renderer/src/tuiTerminal/main.ts`（两文件均为未跟踪新文件，git status = `??`）。

## 一、工程过程（已完成的动作，按顺序）

1. 改前 sha256 快照 → `pre_fix_sha256.txt`
2. 改 `tuiTerminal.html`：去 `#terminal` 的 `padding:4px`，改 `overflow:hidden`；`html,body` 保持 `height:100%;margin:0;padding:0;overflow:hidden;background:#1e1e1e`。
3. 改 `main.ts`：Terminal options 对齐已验证配置（fontSize 12 / Menlo 度量串 / convertEol / scrollback 4000 / cursorBlink true / theme 底色统一）；fit 稳健化（ResizeObserver(container) + document.fonts.ready + DPR matchMedia 变化重 fit，均 try/catch）。
4. `electron-vite build`（offset 21，无窗，代码级看门狗 290s）→ rc=0，产物 `out-offset-21/renderer/tuiTerminal.html` + `assets/tuiTerminal-9rHLZOs8.js`。
5. `tsgo -p tsconfig.web.json` typecheck → 仅 4 个全局既有红项（traceAggregator / f702 测试），f42 写面 `tuiTerminal/main.ts` **零错误**。
6. 产物配置断言（GREEN 新 token 全 FOUND + RED 旧 token 全 ABSENT）→ `artifact_config_check.txt`。

## 二、交接状态

- 实现闭合：**已闭合（渲染层源 + 构建产物 + typecheck 定向零新增）**。
- 视觉最终确认：**未闭合 → 人类复验项**（叶无法目视，诚实登记）。

## 三、最终结果与证据清单

| 证据 | 路径 |
|---|---|
| 改前/改后 sha256 | `pre_fix_sha256.txt` / `post_fix_sha256.txt` |
| build 日志（rc=0，built in 14.13s，ELAPSED 28.6s） | `V4_build_fix1.txt` |
| typecheck:web 日志（f42 写面零错误） | `V3_typecheck_web_fix1.txt` |
| 产物配置断言（新 token FOUND / 旧 token ABSENT） | `artifact_config_check.txt` |
| 构建产物 | `cherry-studio-v1.9/out-offset-21/renderer/tuiTerminal.html` + `assets/tuiTerminal-9rHLZOs8.js` |

## 四、改动如何对应消除症状（逐项）

1. **四边黑边** ← `#terminal{padding:4px}` 让 xterm 画布四周留出 4px 页面底色带；去 padding + `overflow:hidden` + `html/body` 与 xterm `theme.background` 同为 `#1e1e1e`，画布与页面无接缝 → 黑边消失。
2. **逐行亚像素错位** ← 原 `fontSize:13` 在分数 DPR 下 cell 高度非整，逐行累积亚像素偏移；改用已验证的 `fontSize:12` + `'Menlo','Monaco','Courier New'` 度量串（与模块8 `IdeTerminal.tsx:53-62` 一致），cell 高度更稳；`convertEol:true` 对齐已验证配置。
3. **首次度量偏差** ← 原仅监听 `window.resize`，首屏字体未就绪 / 容器未布局 / DPR 变化时度量错；新增 `ResizeObserver(container)` + `document.fonts.ready` 后重 fit + DPR `matchMedia` 变化重 fit（含新 DPR 重锚定），全部 try/catch 静默处理 0 尺寸，消除首次错位与缩放/跨屏后的错位。

## 五、人类复验指引

1. 重开（或重启应用后重新点击）TUI 入口，弹出独立终端窗口。
2. 目视：四边应无黑边、内容铺满窗口；长时间运行后各行应稳定对齐、无逐行错位/抖动。
3. 拖动窗口改变大小、跨不同 DPR 显示器移动后再看是否仍对齐。

## 六、纪律与资源

- §4.16：build/typecheck 均经 Python→node 包装、`CREATE_NO_WINDOW` 无窗、代码级看门狗（290s/280s）、单次有界运行（无无界循环）、过程自身结束无残留。
- 资源旁注：build 前 avail≈4.3GB（他支线 dev-122 在跑，未触碰）；build 峰值后 avail≈5.4GB，未见实例 RSS 越界；按 §4.15 未做跨线清场/按名杀。
- 未改 preload / 主进程 / IPC 协议 / 模块8 / public / modules 源码。
