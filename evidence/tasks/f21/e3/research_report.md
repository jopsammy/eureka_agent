# F21 支线 E3「终端可读性」调研报告（阶段 A · R.3）

> 日期：2026-10-05 · 执行：F21 E3 调研 subagent · 纪律：popper-sword-coding（器械自检 + 红先证两跑制）
> 范围：**纯调研，零产品改动**；探针与证据全部落 `test_reports/f21/e3/`；临时依赖装在隔离目录 `test_reports/f21/e3/sandbox/`（@xterm/headless@6.0.0 + @xterm/addon-fit@0.11.0 + opentype.js@1.3.4，未进产品目录）。
> 任务基准：`.trae/specs/f21-ide-workbench/spec.md` §三 E3 / `tasks.md` SubTask R.3.1~R.3.5。

---

## 1. 读证摘要（R.3.1，file:line 全落）

| # | 事实 | 来源 |
|---|------|------|
| 1 | 终端载体 = xterm.js（R8 裁决点名；ANSI 保真是硬需求），只读无 PTY | `modules/模块8_IDE协同面/src/IdeTerminal.tsx:1-9`（头注）、`:11-12`（import + css） |
| 2 | 三态帧写入：exit_code → 彩色 `[exit N]` 行 / chunk → 原样 `term.write`（ANSI 保真）/ 开始帧 → `$ command (agent)` 回显 | `IdeTerminal.tsx:25-38` |
| 3 | xterm 配置：`convertEol / disableStdin / fontSize:11 / fontFamily 'Menlo','Monaco','Courier New',monospace / scrollback:4000 / cursorBlink:false` | `IdeTerminal.tsx:52-59` |
| 4 | auto-scroll 仅底部停留（viewport scroll 监听 + `atBottomRef`，增量帧后 `scrollToBottom`） | `IdeTerminal.tsx:63-69,103` |
| 5 | **无 fit addon**；resize 用近似度量 `cols=max(20,floor(width/7.2))`、`rows=max(4,floor(height/14))`（ResizeObserver） | `IdeTerminal.tsx:71-83` |
| 6 | 回放：`consumedRef` 游标增量写入；序列缩短视为重置（`term.reset()` + 全量重放）；`lastExit` 徽标 | `IdeTerminal.tsx:124-142` |
| 7 | 容器结构恒定原则（EmptyOverlay/ExitBadge 不替换子树——保 mount 时序） | `IdeTerminal.tsx:106-120,144-180` |
| 8 | 数据面上限：`TERMINAL_MAX=1000`、`TRACE_MAX=500`、`WATCHER_HEALTH_MAX=100`、批合并窗 `BATCH_WINDOW_MS=200` | `modules/模块8_IDE协同面/src/idePanelStore.ts:63-69` |
| 9 | 运行时依赖仅 `@xterm/xterm ^6.0.0` + `monaco-editor ^0.56.0`；**实际安装 xterm = 6.0.0**（node_modules 实测） | `modules/模块8_IDE协同面/package.json:22-25`；`node_modules/@xterm/xterm/package.json` `"version":"6.0.0"` |
| 10 | **external 正则现状** = `^(react|react-dom|react-i18next|i18next|styled-components|antd|lucide-react|motion|monaco-editor|@xterm\/xterm)(\/.*)?$` —— 只覆盖 `@xterm/xterm` 及其子路径，**不覆盖 `@xterm/addon-fit`** | `modules/模块8_IDE协同面/vite.config.ts:16`（⚠️ 与 spec 冲突，见 §8） |
| 11 | 回放基线测试 `e7Replay.test.ts`（C4/C5/C6：整段重放零新增 + 零通知 + 不吞新帧） | `modules/模块8_IDE协同面/src/__tests__/e7Replay.test.ts:39-111` |

## 2. 探针记录（器械自检 / 红先证 / 证据路径）

三探针均按**红先证两跑制**执行（RED=反事实断言期望 AssertionError；GREEN=正向断言期望通过），器械自检行（模块/字体/缓冲区确实加载观测）全部成立。全部原始输出：`test_reports/f21/e3/probe_outputs.txt`（探针脚本：`probe1_compat.mjs` / `probe2_metrics.mjs` / `probe3_reflow.mjs`，执行副本在 `sandbox/`——ESM 按脚本位置解析 node_modules）。

### 探针 1（R.3.2 运行时兼容）
- **器械自检**：`SELF_CHECK module_loaded function function`（Terminal/FitAddon 均真实加载）。
- **RED**：反事实「FitAddon 不是构造函数」→ 如期 AssertionError（判据非恒真）。
- **GREEN**：9 断言全过——FitAddon 可 `loadAddon`、API 面完整（activate/dispose/fit/proposeDimensions）、`proposeDimensions()` 在无 DOM 时按设计返回 `undefined`（FitAddon.ts:56-58 静默早退，不炸）、`resize` 正常、buffer 写入正常。
- **证据**：`probe_outputs.txt` 探针1两段。

### 探针 2（R.3.3 度量对比）
- **器械自检**：`font_exists true` / `font_loaded Courier New upm=2048` / `W_advance_units 1229`（C:\Windows\Fonts\cour.ttf 真实字形度量，opentype.js）。
- **RED**：反事实「近似==精确」→ 如期 AssertionError。
- **GREEN**：`approx!=exact confirmed`（9 格全表输出 json，见 §4 表 B）。
- **证据**：`probe_outputs.txt` 探针2两段；字体事实 = Courier New `W` advance 1229/2048em = **0.6001em**（与字号成正比：11px→6.601px、12px→7.201px、13px→7.801px）。

### 探针 3（R.3.4 reflow 行为）
- **器械自检**：写入 150 字长行后 `@80 totalA=150`（缓冲区确实成形，观测动作发生）。
- **RED**：反事实「resize 截断丢内容」→ 如期 AssertionError（内容全程完整）。
- **GREEN**：`2 a-lines @80 → 4 @40 → 2 @120`，`isWrapped` 标志随动（[F,T]→[F,T,T,T]→[F,T]），150 字符全程保留——**xterm 6.0.0 默认 reflow（重排保留），非截断**。
- **证据**：`probe_outputs.txt` 探针3两段。

### 基线回归（R.3.4）
- `e7Replay.test.ts` 现状全绿：**3/3 passed（rc=0，vitest 3.2.7，12ms）**。证据：`e7replay_baseline.txt`。

## 3. R.3.2 版本兼容结论（registry 证据：`registry_evidence.json`）

- 本地实际：`@xterm/xterm` **6.0.0**（package.json `^6.0.0` 解析到位）。
- `@xterm/addon-fit` 最新稳定版 = **0.11.0**（2025-12-22 发布）；**未声明任何 peerDependencies/dependencies**（registry 实测 `null`）。
- **发布节拍锁步实证**：addon-fit 0.11.0（13:50:25）与 @xterm/xterm 6.0.0（13:50:12）、@xterm/headless 6.0.0（13:50:15）**同一发布列车相差 13 秒内**；上一代 addon-fit 0.10.0（2024-04-05 14:01:59）与 xterm 5.5.0（14:01:38）同样锁步。⇒ xterm.js 官方以「addon 0.(x) ↔ core 同代」节拍发布。
- **运行时实证**：探针 1 GREEN 证明 addon-fit 0.11.0 在 @xterm/headless 6.0.0 上激活/调用/resize 全通（headless 与 @xterm/xterm 6.0.0 同码同发布列车）。
- ✅ **确定结论：装 `@xterm/addon-fit@^0.11.0`**（唯一与 xterm 6.x 同代的稳定版；0.12.0 尚在 beta 序列，不取）。

## 4. R.3.3 度量对比关键数字

**度量链（全部 file:line 可溯）**：单元宽 = `measureText('W').width`（`CharSizeService.ts:115,123-124`，无取整）；单元高 = `fontBoundingBoxAscent+Descent`（`:124`）→ `DomRenderer.ts:116-119` cell.w=charW+round(letterSpacing=0)、cell.h=floor(ceil(h)×lineHeight=1.0) → `FitAddon.ts:84-88` cols=floor((父宽−element padding−scrollbar)/cellW)、rows=floor(高/cellH)；scrollbar=`DEFAULT_SCROLL_BAR_WIDTH=14`（`browser/shared/Constants.ts:7`，scrollback>0 时启用，FitAddon.ts:68-70）。

**表 A：真实单元度量（Courier New，实测 advance + hhea/typo 两组高度）**

| fontSize | cellW（实测·精确） | cellH(hhea) | cellH(typo) |
|---|---|---|---|
| 11（现状） | **6.601px** | 13px | 9px |
| 12 | **7.201px** | 14px | 10px |
| 13 | **7.801px** | 15px | 11px |

> ⚡ **锋利发现**：近似公式除数 `7.2`/`14` **恰好是 12px 字号的真实单元宽/高**（7.201≈7.2、13.59→14）——但产品配置是 **fontSize 11**（IdeTerminal.tsx:55）。⇒ 现状近似度量是为 12px 标定的，用在 11px 上必然系统性偏小列数。

**表 B：近似（width/7.2, height/14） vs 精确 fit（探针 2 GREEN 输出摘录，hhea 高度）**

| fontSize | 容器 | 近似 cols×rows | 精确 cols×rows(hhea) | Δcols | Δrows |
|---|---|---|---|---|---|
| 11 | 800×300 | 111×21 | **119×23** | **+8** | +2 |
| 11 | 600×200 | 83×14 | 88×15 | +5 | +1 |
| 11 | 1000×400 | 138×28 | 149×30 | +11 | +2 |
| 12 | 800×300 | 111×21 | 109×21 | −2 | 0 |
| 13 | 800×300 | 111×21 | 100×20 | −11 | −1 |

**结论（红侧判据支撑）**：现状 11px 下近似度量**每行少给 5~11 列**（800px 宽少 8 列 ≈ 6.7% 有效宽度），行数少 1~2 行——「列宽错位」实证成立：xterm 渲染按真实 6.601px 排布，而 grid 按 7.2px 假设给定 ⇒ 终端右侧留白 + 行数不足；若换成 13px 又不改公式，则会**多给 11 列** ⇒ 水平溢出/硬换行错位。**近似度量不可随字号调整伸缩，必须换精确 fit。**

> 诚实标注（未验证项）：cellW 精确（advance 实测）；cellH 取 hhea 组（与 Chrome `fontBoundingBoxAscent/Descent` 在 Windows 的惯常映射一致，且与 DOM fallback `offsetHeight`≈1.13em 互证）；typo 组仅作下界参考。浏览器真机 cellH 待 F16 送显帧/渲染探针复核——**cols 结论不依赖此不确定项**（宽是精确的）。

## 5. R.3.4 回放在 fit 后仍可读——结论

- **源码证据**：`Buffer.ts:248-249`（resize→`_reflow`）、`:296-302`（启用条件 = 有 scrollback 且非 windowsMode——本终端 scrollback:4000 ✓、windowsMode 未设 ✓ ⇒ reflow 开）、`:304-315`（变宽 rejoin / 变窄重排）。
- **实证**：探针 3 GREEN——软换行内容在 80→40→120 列间重排/回并，150 字符零丢失。
- **对回放链的影响**：`replayFrames`（IdeTerminal.tsx:124-142）是「帧序列 → term.write」的增量写入，**不依赖固定 cols**；fit 引起的 resize 只改变既有 buffer 的**呈现换行**（reflow），帧语义（三态）不变 ⇒ **回放序列无需重排，fit 后仍可读**。基线 e7Replay 3/3 全绿（改动前快照已留，供实施批消融对照）。
- 残余（标注）：reflow 重排只影响**软换行**段；agent 输出中的**硬换行表格/ASCII 图**在变窄时仍会折行变形（任何终端皆然）——精确 fit 减少「列给少」的发生频率即是对策。

## 6. C1~C4 选型对比表定稿（以 spec §三 E3 表为基线，实测修订）

| 候选 | 代价 | 风险 | 结论（实测修订） |
|---|---|---|---|
| **C1** xterm 增强（`@xterm/addon-fit@^0.11.0` 精确 fit + 字号 11→12/13 + 滚动策略保留；可选 web-links/search） | 新增 1 项 addon 依赖（须授权 + s0401）；**external 正则须扩（vite.config.ts:16 现不覆盖 `@xterm/addon-fit`——与 spec「已在 external 内」冲突，见 §8）** | 低（同代锁步版本，运行时实证兼容；不改协议） | **采纳（主）**——版本/兼容性/度量收益均已实证 |
| **C2** 改「monaco 内嵌终端」 | — | — | **否决定稿（证据充分）**：① monaco-editor 包树 = `base/basic-languages/editor/features/internal/language/languages/nls/platform`（`node_modules/monaco-editor/esm/vs/`），**无任何 terminal 模块**；② `editor.api.d.ts` 无 terminal API（唯一 "terminal" 命中是选项注释「editor / terminal receives tabs」）；③ 唯一生态桥接 = `@codingame/monaco-vscode-terminal-service-override`（npm 实测 description: "VSCode public API plugged on the monaco editor - terminal service-override"）——那是拉起整套 VS Code workbench 服务层的巨型方案，**且 VS Code 终端底层仍是 xterm.js** ⇒ 「用 monaco 替代 xterm 做终端」在技术上不成立 |
| **C3** 纯文本 `<pre>` | 丢 ANSI 色彩（R8 裁决点名 xterm，`IdeTerminal.tsx:2-4`） | 高（回退既有裁决） | **否决**（维持 spec） |
| **C4** `ansi-to-react` 等 | 丢 xterm 能力（scrollback/reflow/度量/selection） | 中 | **否决**（维持 spec；reflow 实证进一步加强 xterm 沉没价值） |

## 7. 可行性预判（C1 具体配方，逐项标实测/推断）

| 子项 | 结论 | 标 |
|---|---|---|
| addon-fit 版本 | **`@xterm/addon-fit@^0.11.0`**（与 xterm 6.0.0 同代锁步；registry 时间戳 + 运行时探针双证） | 实测 |
| 替代 `:72-83` 近似度量的改法 | `new FitAddon()` → `term.loadAddon(fit)` → ResizeObserver 回调改 `fit.fit()`（内部= proposeDimensions + resize，FitAddon.ts:35-49）；保留 `max(20/4)` 下限语义可由 FitAddon 自带 MINIMUM_COLS/ROWS=2/1 承接（如需 20/4 可在外层 clamp）；**注意 fit 量的是 `term.element.parentElement` 尺寸——现有 TerminalBody/TerminalContainer 结构（`:144-157`）天然满足**；首次 `term.open` 后调用一次 `fit()` | 实测（公式）+ 推断（接线细节，实施批先红后绿） |
| 字号建议 | **11→12**：12px 下近似公式恰等于精确值（7.201≈7.2/13.59→14）——即 12px 是「现状观感的设计点」，升 12px 既不改变 grid 密度、又提升可读性，视觉变化最小；13px 列数骤降 11 列（表 B），密度损失大，**不建议** | 实测（度量）+ 推断（观感，[V] 人类裁决） |
| 字体/行高 | 维持 `fontFamily` 不变（R8 裁决域外无争议；Windows 实际命中 Courier New 已实测）；`lineHeight` 默认 1.0 即可——xterm 6 的 cellH 取自 fontBoundingBox（≈1.13em），天然带行距，**无需额外 lineHeight** | 实测（机制）+ 推断（不设 lineHeight） |
| addon-web-links | **值得**（只读终端里 agent 输出大量文件路径/URL，可点击提升可操作性）；版本 = `@xterm/addon-web-links@^0.12.0`（registry 实测：2025-12-22 13:50:56 发布，与 xterm 6.0.0 同一发布列车） | 实测（registry）/ 运行时兼容未实测（实施批按探针 1 同法验证） |
| addon-search | **值得但可缓**（只读回放场景搜索是舒适增强非必需）；版本 = `@xterm/addon-search@^0.16.0`（registry 实测：2025-12-22 13:50:39，同列车） | 实测（registry）/ 运行时兼容未实测 |
| external 扩展 | `vite.config.ts:16` 正则须把 `@xterm/xterm` 段改为 `@xterm/(xterm\|addon-fit)`（或 `@xterm` 全段），**实施批必须做，否则 addon-fit 被打进 dist 或构建报错** | 实测（现状正则不含） |

## 8. 与 spec §一「已确立事实」冲突（重点报告）

1. **spec §三 E3 表 C1 行与 tasks R.3/3.1 称「`@xterm/*` 已在 external 正则内（`vite.config.ts:16`）」——实测为假**：正则 `^(…|monaco-editor|@xterm\/xterm)(\/.*)?$` 只匹配 `@xterm/xterm` 及其子路径，**`@xterm/addon-fit` 不在内**。§一 事实 4 表述「monaco-editor/@xterm/xterm 等一律 external」本身不错（它只点了 xterm），但 E3 的延伸断言错误。⇒ 实施 E3 时 external 正则**必须扩**，此为 spec/tasks 需更正处。
2. 事实 12「近似度量」描述属实，但实测补充：除数 7.2/14 是 **12px 标定值**，与配置 fontSize 11 不匹配（§4 表 A）——现状比 spec 描述的「近似」更糟：是「错字号标定」。

## 9. 「xterm vs 备选」选型结论文档（K4 附带交付物 · 初稿）

**结论：维持 xterm.js（C1 增强），不换载体。**

理由链（全部实测）：
1. R8 裁决已点名 xterm（ANSI 保真硬需求），C3/C4 回退裁决域，门槛在人类裁决而非技术；
2. xterm 6.0.0 的 reflow（Buffer.ts:296-315）、scrollback、DOM renderer（v6 唯一渲染器，`src/browser/renderer/` 仅 dom/）、精确 CharSizeService 度量构成完备终端能力——探针 3 实证 resize 内容零丢失；
3. C2「monaco 内嵌终端」**技术不成立**：monaco 无终端模块、无 API，唯一桥接生态底层仍是 xterm；
4. 唯一短板（fit 缺失 + 字号偏小）由 `@xterm/addon-fit@^0.11.0` + fontSize 12 精确补齐——同代锁步、运行时实证兼容、度量收益量化（800px 宽 +8 列/+2 行）。

## 10. 未验证项清单（如实标注）

| # | 项 | 状态 |
|---|---|---|
| 1 | 浏览器真机 `fontBoundingBoxAscent+Descent` 精确 cellH（hhea 组为推断主值） | 未验证（待 F16 渲染探针/送显帧；不影响 cols 结论） |
| 2 | FitAddon 在 jsdom/真实 DOM 容器内的端到端 `fit()` 行为（本调研 headless 只证 API 兼容与公式） | 未验证（实施批先红后绿；dpr≠1、element padding、scrollbar 实际宽须真机复核） |
| 3 | `@xterm/addon-web-links@0.12.0` / `addon-search@0.16.0` 的**运行时**兼容（registry 已证实同列车：2025-12-22 13:50 批次） | 运行时未验证（实施批按探针 1 同法验证） |
| 4 | 观感判据 K4（字号/fit/滚动是否「可读」） | 未验证——渲染类判据，**依赖 F16 复核**（spec §五硬约束） |
| 5 | dpr=1.25/1.5 等非整数缩放下 cell 尺寸的取整行为（`DomRenderer.ts:116-127` 有 ceil/floor/round 混合） | 未验证（推断：fit 用 css.cell 浮点商，天然吸收） |

## 11. craft 候选（实现工艺锚点 · 待走 spec §11.3 通道）

| 候选 | 作用域标签 | 证据 | 日期 |
|---|---|---|---|
| **「npm 同代锁步验证法」：无 peerDependencies 的 addon 包，用 registry `time` 字段的发布时刻差（<1min）判定与 core 的版本配对** | [实现内通用]（可晋级范式候选——任何 npm 生态适用） | `registry_evidence.json`（addon-fit 0.11.0 与 xterm 6.0.0 相差 13 秒；上一代同样锁步） | 2026-10-05 |
| **「字体文件直读度量法」：无浏览器环境下用 opentype.js 读系统字体 advance/hhea，替代 canvas measureText 做单元格尺寸计算（等宽字体 advance=measureText.width）** | [实现内通用] | 探针 2（probe2_metrics.mjs + SELF_CHECK 行） | 2026-10-05 |
| **「xterm headless 作行为探针」：@xterm/headless 可在纯 Node 下跑真实 buffer/reflow 行为（write/resize/translateToString/isWrapped），无需 DOM 即可给终端机制出红绿证据** | [实现内通用] | 探针 1/3（probe1/probe3 + probe_outputs.txt） | 2026-10-05 |
| **陷阱：Node ESM 按「脚本所在目录」解析 node_modules——隔离 sandbox 的探针必须拷进 sandbox 内执行，否则 ERR_MODULE_NOT_FOUND** | [本实例] | 本调研 probe1 首跑失败记录（§2 注） | 2026-10-05 |

---

## 附：证据文件索引

| 文件 | 内容 |
|---|---|
| `test_reports/f21/e3/probe1_compat.mjs` / `probe2_metrics.mjs` / `probe3_reflow.mjs` | 探针脚本（红先证两跑制；执行副本在 `sandbox/`） |
| `test_reports/f21/e3/probe_outputs.txt` | 三探针 RED+GREEN 全部原始输出（含 SELF_CHECK 行） |
| `test_reports/f21/e3/registry_evidence.json` | npm registry 版本/peerDeps/发布时间戳证据 |
| `test_reports/f21/e3/e7replay_baseline.txt` | e7Replay 基线 3/3 全绿输出 |
| `test_reports/f21/e3/sandbox/` | 隔离依赖目录（@xterm/headless@6.0.0 + @xterm/addon-fit@0.11.0 + opentype.js@1.3.4；已登记，非产品目录） |
