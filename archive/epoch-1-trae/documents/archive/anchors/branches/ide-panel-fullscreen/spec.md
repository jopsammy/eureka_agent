# spec · IDE 面板编辑器/终端全屏按钮（fs1）

> 任务：`ide-panel-fullscreen`｜模块8｜2026-12-04｜组级中层（group lead）冻结
> 变更文档：`.trae/documents/20261204_模块8_编辑器终端全屏按钮.md`（issue_id `模块8-20261204-01`）
> MDLT 文档：`.trae/documents/20261204_模块8_全屏按钮MDLT.md`

## 一、人类意图（原话语义）

> 「现在 IDE 对于编辑器、终端只有『最大化编辑器』『最大化终端』按钮。各增加一个按钮，使其『全屏编辑器』『全屏终端』，使得画面铺满整个 Electron。做通道 A、MDLT。」

## 二、目标与范围

- **唯一产品写面**：`D:\eureka_agent\modules\模块8_IDE协同面\src\IdePanel.tsx`、`src\IdeEditorPane.tsx`，新增测试 `src\__tests__\fs1Fullscreen.test.tsx`，并重建 `dist/`。
- **消费链**：cherry renderer 经 `electron.vite.config.ts` alias `@ide-panel -> modules/模块8_IDE协同面/dist/index.js` 消费，**改源码后必须重建模块8 dist**。cherry-prebuilt 需重建 renderer 才会在用户下次重启加载（**本任务不重启用户实例**）。
- **不做 / 禁写**：不改 cherry `src/**`；不改 `public/**`；不改 `.eureka/rules/**` 等只读面；不重启/不触碰 `dev-default`、共享核 23336、共享桥 8770；不 git commit；不改根 `current-note.md`（主线程 G2 写权）。

## 三、设计基线（主线程冻结，不得擅自改变；需分叉返回闸门包）

1. **语义**：全屏 = IDE 面板从右侧栏扩展为**覆盖整个 Electron 窗口内容区**（应用内 overlay；**不调用 OS 原生全屏 IPC**）。编辑器全屏 = 编辑器独占全窗口；终端全屏 = 终端独占全窗口。全屏时面板标题栏（PanelHeader）、工具栏（ToolbarRow）、ChipLegend **隐藏**；编辑器自身 toolbar 与终端头行**保留**（退出全屏按钮在其中，必须可达）。
2. **新增按钮（各 1 个，紧邻既有最大化按钮）**：
   - 编辑器：`IdeEditorPane` 新增 props `fullscreen?: boolean`、`onToggleFullscreen?: () => void`；按钮 `data-testid="ide-panel-editor-fullscreen"`、`data-fullscreen={fullscreen ? 'true':'false'}`；文案 `title/aria-label` = `全屏编辑器` / `退出全屏编辑器`；图标 lucide `Expand`（进入）/ `Shrink`（退出，或等价成对图标）。
   - 终端：`IdePanel.tsx` 终端头行新增按钮 `data-testid="ide-panel-terminal-fullscreen"`、`data-fullscreen=...`；文案 `全屏终端` / `退出全屏终端`；同族风格。
   - **向后兼容**：宿主未传回调时不渲染对应按钮（沿用 maximize 先例）。
3. **状态与互斥**：
   - `IdePanel` 新增本地视图态 `editorFullscreen` / `terminalFullscreen`（**不入 store，remount 复位**）。
   - **五轴互斥**：`editorMaximized` / `terminalMaximized` / `diffMaximized` / `editorFullscreen` / `terminalFullscreen`，任一激活清其余。
   - 进入编辑器全屏：`editorFullscreen=true` 且 `editorMaximized=true`（编辑器独占）；进入终端全屏：`terminalFullscreen=true` 且 `terminalMaximized=true`；退出全屏回到**普通全布局**（对应 `maximized=false`）。
   - **脏组合零容忍**：全屏态下点「还原/最大化」不得留下 `fullscreen=true 但 maximized=false`。任何 maximize 切换同时清全屏轴；全屏切换同时按上述规则设置 maximized。
4. **测试锚点（冻结）**：
   - `PanelContainer` 增加 `data-fullscreen={'editor'|'terminal'|'none'}`。
   - `BodySplit` 增加 `data-editor-fullscreen` / `data-terminal-fullscreen`（`'true'|'false'`）。
   - 全屏时 `PanelContainer` computed style 必须 `position: fixed; inset: 0; width: 100vw; height: 100vh; z-index >= 1000`（建议 1200），且 `getBoundingClientRect()` 覆盖 viewport。
   - **风险兜底**：若 live 发现祖先 transform/containing block 使 fixed 不覆盖窗口，必须在**不重建 monaco/xterm 实例**前提下修正（例如按 containing block 祖先 rect 做偏移补偿，或等价方案）；不得以「jsdom 测不到布局」为由跳过 live 验证。
5. **关键实现约束**：
   - `MemoEditorPane = memo(IdeEditorPane)`（IdePanel.tsx:73）——新增 props 需从 IdePanel 透传（回调用稳定引用 `useCallback`，C 项纪律）。
   - 编辑器区在终端全屏/CSS 藏时保挂载（monaco + dirty 缓冲不丢，E12 先例）；终端折叠体恒挂载（TerminalFoldBody，xterm buffer 连续）。编辑器全屏沿用 editorMaximized 的「独占 + 树卸载 + 终端/diff 不渲染」既有语义。
   - 终端全屏沿用 terminalMaximized 的「编辑器 CSS 藏保挂载 + 树卸载 + 终端 tabs 保留」既有语义。

## 四、验收口径

### 通道 A（过饱和机械化测试，§4.10）

- 新测试 `src\__tests__\fs1Fullscreen.test.tsx`（fs1 前缀）：stub 子组件、真实 deps/store/contextBus，api mock 走 `window.api` 契约形（模板 `m4aDiffMaximize.test.tsx`，AGENTS §4.8 mock 导出面完整、`vi.mock` 用相对路径（模块8 既有约定））。
- 必测：默认态；编辑器全屏进入；退出回全布局；终端全屏进入/退出；五轴互斥；全屏态点 maximize/还原无脏组合；remount 复位；按钮无回调不渲染。
- **红先证**：先写测试并跑 RED（改前代码），存 `test_reports/ide_panel_fullscreen/red_first/`；再实现 → GREEN。RED 必须可归因（缺按钮/缺 data 属性），**不得用编译错误冒充**。
- 回归：至少 `m4aDiffMaximize`、`e12Zoom`、`r1aTerminalFold`、`b1TerminalTabs`、`w3TerminalScope.ui`；最好全量 `python run_tests.py run`；typecheck（模块8）零新增错误；`pnpm build`（经 Python subprocess 调 node.exe）成功更新 `dist/`。
- 结论四值：PASS/FAIL/BLOCKED/UNDECIDABLE，不得把 rc 当产品结论。

### 通道 B（MDLT，§4.13）

- 显式加载 `mdlt-machinery`；注册 recipe `ide_panel_fullscreen@1.0.0`（`recipes.yaml` 只追加）；manifest 落 `references/manifests/ide_panel_fullscreen.md`（字段契约 `recipe_id/version/applies_to/phases{P0,P1,P2,P3}/evidence`）。
- 隔离实例 `EUREKA_SPECTRUM_OFFSET=322`（vite 5495 / cdp 9655 / api 23655；领用前 BIND_OK 并登记 OFFSET_REGISTRY；被占顺延取空闲 offset）。**不得 touch dev-default**；共享核/桥 attach 不动。
- 真实 CDP 指针事件点击（不得 API 直连代替 UI）；进入 agents 页面与真实 eureka 会话后打开 IDE 面板。
- 判定（红先证 + 器械自检 + 四值）：
  - 编辑器全屏：按钮存在且 title/aria 切退出；`data-fullscreen=editor`；`getBoundingClientRect()` 覆盖 `window.innerWidth/innerHeight`（容差 ±2 CSS px，说明 deviceScaleFactor）；computed `position=fixed`、`z-index>=1000`；点击后紧接读回。
  - 退出：`data-fullscreen=none`，rect 回侧栏宽度档。
  - 终端全屏：`data-fullscreen=terminal`、rect 覆盖窗口、终端体可见且高度>0、tabs 保留、编辑器隐藏但仍在 DOM。
  - 互斥/脏组合：全屏中点 maximize/还原不得残留 fullscreen；maximize 后点 fullscreen 全屏生效且互斥。
  - 器械自检：真实点击（CDP trusted）+ DOM 锚点命中>0 + rect 读回 + screenshot；任一不成立 → UNDECIDABLE；`--red-control` 不点击时同一断言必须失败（落 `red_first.json`）。
  - P0：实例 tag/offset、端口三源对账、CDP target、agent API、eureka 状态、路由、provider/model（真实 provider 固定 `deepseek-flash`，密钥只读不落盘）、输入口、资源门（avail≥6144MB）；不满足 → BLOCKED(reason)，不得注入。
- 时间墙：单 case ≤120s、整轮 adapter ≤300s；probe 内部 watchdog + finally 清理；bring-up 单独记录。超墙返回闸门包，不自行放行。
- 证据：run-scoped 唯一目录 `test_reports/ide_panel_fullscreen/mdlt/runs/<UTC>/<case>/`；经 adapter/runner 正式执行，直跑 probe 不构成证据。
- 清理：`EUREKA_SPECTRUM_OFFSET=322; python start_dev.py --stop --json`；核对自有端口 free、共享核/桥 owner 不变；OFFSET_REGISTRY 追加释放行；不得按进程名杀。

## 五、红线 / 停手条件

- 触及 cherry `src/**`、`public/**`、`.eureka/rules/**` → 停手。
- 触碰/重启 dev-default、共享核 23336、共享桥 8770 → 停手。
- 单次测试 >5min、RSS>1GB、avail<6144MB → 停手报告。
- 发现设计分叉（must change baseline）、需人类裁决、需 >300s 单轮 → 返回闸门包（证据+选项+待决问题），不自行裁决。

## 六、闭合标准

- 通道 A PASS（叶 A 实现 + 叶 B 独立验收）。
- 通道 B PASS 或明确 BLOCKED/UNDECIDABLE 并登记残差（叶 C 装置 + 叶 D 独立执行）。
- dist 重建并记录 sha256/mtime；变更档 + MDLT 档填写实际结果；四锚 + note 回填 task_id 台账。
- 组级闭合结论由本中层给出，**不宣称全局闭合**（最终验收归主线程/人类）。

## 七、收口结果（2026-12-05）

- **通道 A = PASS**（叶 B 独立验收）：新测试 15/15、关键回归 44/44、typecheck 零错、独立重建与 live dist 逐字节一致；dist sha256 `E9B7DC…295233`。
- **通道 B（MDLT）= PASS（主 case）**：P0 6/6、六环全过、trusted 15、rect 覆盖 962×601（dpr1.5）、fixed/z1200、red_ok+green_ok、orphans=0、owner 未变。
- 独立 red-control case = UNDECIDABLE（装置 selfcheck 要求 trusted 点击而该模式 0 点击 → 模式 artifact，非产品红；红先证已由主 case `red_first.json` 满足）。
- 组级状态：**已闭合（组级）**；不宣称全局闭合。详见 `note.md §八`。

