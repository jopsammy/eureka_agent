# F21-E1 调研报告 —— markdown/mermaid 渲染 + 关闭开关

> 日期：2026-10-05 ｜ 执行：F21 阶段 A E1 调研 subagent ｜ 基准：`f21-ide-workbench/spec.md` §三 E1 + `tasks.md` R.1.1~R.1.5
> 纪律：零产品改动（探针临时文件已删除并留证据副本）；popper-sword-coding（器械自检 + 红先证两跑）。
> 证据目录：`test_reports/f21/e1/`——`probe_run1.log`（器械假红①）/ `probe_run2.log`（器械假红②）/ `probe_run3.log`（器械假红③）/ `probe_run4.log`（**6/6 全绿**）+ `e1.probe.test.tsx.evidence` + `vitest.e1probe.config.mts.evidence`。

---

## 一、读证摘要（R.1.1，全部实读，file:line）

| 对象 | 关键行 | 结论 |
|---|---|---|
| `cherry.../pages/home/Markdown/Markdown.tsx` | :44-49（Props.block = `MainTextMessageBlock\|Translation\|Thinking\|Compact`）、:51、:56-95（useSmoothStream 流式耦合 block.status）、:122/:134/:135（`block.id` 渗入 rehype/components）、:97-108（remark 组合）、:117-129（rehype 组合）、:131-145（components 映射） | **入参确为消息 block，不可直用**（证实 spec 事实 6）。**可剥离复用的渲染配置**：`remarkGfm{singleTilde:false}` + `remarkAlert` + `remarkCjkFriendly` + `remarkDisableConstructs`（:97-103）与 `components` 映射范式（:131-145，a/code/table/img/pre/p/svg）——薄封装只需其中 `remarkGfm` + `code` 一条映射 |
| `components/Preview/MermaidPreview.tsx` | :16-20（入参 = `BasicPreviewProps{children:string}` + ref）、:21（`useMermaid()`）、:29-58（parse→量宽→render→shadow DOM）、:133（`ShadowTransparentContainer className="mermaid special-preview"`） | **`children:string` 可复用**（证实 spec 事实 7）；类型定义 `Preview/types.ts:4-7` |
| `hooks/useMermaid.ts` | :6-8（模块级 `mermaidModule/mermaidLoading/mermaidLoadPromise`）、:13-30（惰性单例 `import('mermaid')`）、:50-53（theme 变化 → `mermaid.initialize` + forceRenderKey 重渲） | 惰性单例机制证实；**依赖面 = `@renderer/context/ThemeProvider`（useTheme）+ `@renderer/types`**，无 Redux store |
| `components/CodeBlockView/constants.ts` | :6（`SPECIAL_VIEWS=['mermaid','plantuml','svg','dot','graphviz']`）、:11-17（语言 → Preview 组件映射） | SPECIAL_VIEWS 接线范式 = 「语言名 → 组件」常量表；薄封装可用同构的一行 `code` 映射替代，无需搬整张表 |
| `modules/模块8/src/deps.ts` | :37-48（`IdePanelHostDeps` 五注入项）、:50-62（模块级 holder + fail-fast 未注入抛错）、:69-71（`resetIdePanelHostForTest`） | **新增 React 组件注入的类型扩展方式 = 机械扩面**：接口加 1~2 个 `ComponentType` 字段（参照 `U6SignalLike` 收窄投影先例 :14-17），cherry 挂点同步塞实现；测试经 `resetIdePanelHostForTest` + stub 注入隔离，模式现成 |
| `modules/模块8/src/monacoLoader.ts` | :8-10（最小面纪律：editor.api.js 不注册任何 tokenizer）、:39（`MonacoModule = typeof import('monaco-editor/editor/editor.api.js')`）、:195（动态 import editor.api.js） | 最小面加载机制证实；markdown-only 注册可作为 loadMonaco 成功后的追加一步（见 §三 P-C） |
| `modules/模块8/src/IdeEditorPane.tsx` | :246-281（EditorToolbar：PathText :248 / OversizeTag :249 / QuoteButton :250-255 / SaveButton :256-261 / LockTag :262 / DegradedTag :265-269 / MaximizeButton :272-281）、:283-299（空态三分支：load-error / file&&!oversize→EditorBody / EditorEmpty） | 工具栏按钮族 = styled.button 小按钮（10-11px、border、transparent 底、lucide 12px 图标、data-testid 钉）；「预览/原始」切换按钮落点 = EditorToolbar 右端（MaximizeButton 左邻），样式照抄 `MaximizeButton` :425-441；预览态分支可与 :293-299 空态分支并列插入 |
| `cherry.../pages/agents/idePanelHost.ts` | :27-55（`ensureIdePanelHost` 幂等注入）、:57（模块顶层调用一次）、:12（`@ide-panel` alias 指向模块8 dist） | 宿主侧接线位置 = 此文件 deps 对象字面量（:30-52），新增注入项 = 此处加 1~2 行 + import 薄封装组件 |
| MermaidPreview 依赖闭包（逐层实读） | `MermaidPreview.tsx` → `@reduxjs/toolkit`(nanoid 仅工具函数) / `useMermaid`(→ThemeProvider 上下文) / `useDebouncedRender`(→`@logger`+lodash) / `ImagePreviewLayout`(→`useImageTools`→`@logger`+`ImagePreviewService`+`utils/image`+`utils/download`；→antd Spin；→`ImageToolbar`→Icons+lucide+`utils/classNames`+i18n) / `styles`(antd Flex+styled) / `utils`(→`utils/image` makeSvgSizeAdaptive:543 + dompurify) | **闭包无 Redux store / useAppSelector**；cherry 内部触点 = `@logger`、`ThemeProvider` 上下文、`ImagePreviewService` 单例、`window.toast`（仅 copy/download 动作时）、i18n。全部触点在「组件留在 cherry 侧、经 deps 注入组件引用」形态下**天然在宿主内运行**，不构成阻断 |
| `ThemeProvider.tsx` | :16-21（ThemeContext **有默认值** theme:system）、:95（`useTheme = use(ThemeContext)`） | useTheme 无 Provider 也能跑（默认值兜底）——MermaidPreview 在任意子树可挂载 |
| cherry `package.json` | :395 `react-markdown ^10.1.0`、:411 `remark-gfm ^4.0.1`、:366 `mermaid ^11.15.0`、:388-389 react 19.2、:423 styled-components、:285 antd 5.27.0、:311 dompurify、:205 @reduxjs/toolkit | 渲染栈全部现成于 cherry node_modules |
| 既有薄封装先例 | `components/MarkdownEditor/index.tsx:45-51`（`className="markdown"` + ReactMarkdown + remarkGfm/cjk/math + rehypeRaw/Katex，children = 裸字符串）；另 10 处 `react-markdown` 薄用（TaskTool/AboutSettings/ExitPlanModeTool/PromptSettings 等） | **「ReactMarkdown + 裸字符串」是 cherry 既有模式**，薄封装 ~40-60 行，有现成参照 |
| markdown 全局样式 | `src/renderer/src/assets/styles/markdown.css:1-45+`（72 处 `.markdown` 规则）；`assets/styles/index.css:74` | IDE 面板在 cherry DOM 内，`className="markdown"` 白捡全套排版样式 |
| 模块8 `vite.config.ts` | :16（HOST_EXTERNAL 正则：react/react-dom/i18n/styled/antd/lucide/motion/monaco/@xterm 全 external） | 注入组件不增 external——组件代码不打进模块8 dist（注入的是引用），零 dist 体积增量 |
| cherry `electron.vite.config.ts` | :126（`@ide-panel` → 模块8 dist）、:133-140（react 等单例钉 cherry node_modules）、:142-148（monaco 深路径精确键钉法先例）、:145-147（editor.api.js 精确键） | 注入组件与模块8 共享同一 React 实例（:133），hooks 可用；**monaco markdown register 深路径将踩同款 alias 陷阱（见 §三 P-C 与 §六 实施前置项）** |

---

## 二、探针记录（R.1.2 / R.1.3 / R.1.4）

**探针工程形态**：临时独立 vitest browser 配置（`vitest.e1probe.config.mts`，复用 cherry `electron.vite.config` renderer alias + `tests/renderer.browser.setup.ts`）+ 临时探针文件（`tests/e1probe/e1.probe.test.tsx`），真实 Chromium headless（playwright provider）。跑完**已删除**临时文件；源副本留存本目录（`*.evidence`）。运行命令：`node node_modules/vitest/vitest.mjs run --config vitest.e1probe.config.mts`（经 Python subprocess 调 node.exe）。

**器械假红登记（三次，均为探针基建缺陷，非产品缺陷，已修复并留 log）**：
1. `probe_run1.log`：monaco 深路径 import 经 cherry 目录级 alias 前缀拼接绕过 exports 映射 → 拼出不存在路径 → rolldown `extractExportsData` ENOENT。**修法 = 精确键钉 alias**（同 electron.vite.config.ts:142-148 先例）。
2. `probe_run2.log`：TDZ 环 `Cannot access 'MermaidPreview' before initialization`（环 = MermaidPreview→ImagePreviewLayout→useImageTools→ImagePreviewService→TopView→…→CodeBlockView/constants.ts:12→Preview barrel→MermaidPreview）。**修法 = mock 切断环端点 `@renderer/components/Preview/ImagePreviewLayout`**（与 cherry 自有 MermaidPreview.test.tsx:24-26 同法；被测面 useMermaid/useDebouncedRender/shadow svg 全保真）。
3. `probe_run3.log`：`globals:false` 下 testing-library 不自动 cleanup → 上一用例残留 DOM 致 `getByText` 多重命中。**修法 = 显式 `afterEach(cleanup)` + `within(container)`**。

### P-A（R.1.2）：A3 宿主注入可行性

- **目的**：实证「薄封装 `MarkdownPreview({content})`（react-markdown + remark-gfm，不引 block）+ 复用 MermaidPreview 渲染 ```mermaid 块」可渲染、可卸载、错误可降级。
- **脚本**：`e1.probe.test.tsx.evidence` describe P-A。
- **mock 面**：`@renderer/context/ThemeProvider`（切 useSettings→Redux 链，导出面补齐 ThemeProvider/useTheme）+ `ImagePreviewLayout`（TDZ 断环，stub 保留 children/error 渲染）。**mermaid 未 mock**（真加载，optimizeDeps include）。
- **器械自检**：每断言前锚点命中数 > 0（`[data-testid]` querySelectorAll）；mermaid host `.mermaid.special-preview` 先行 waitFor 命中再查 shadow svg。
- **红先证两跑**：RED = Plain 变体（无 mermaid 映射 + 无 remark-gfm ≈ 模块8 现状）→ `svg===null` 且 `table===null` 成立（判据可红）；GREEN = 薄封装 → h1/table 命中 + shadow DOM 内 svg 出现（300ms 防抖 + 惰性加载经 waitFor 收敛）。
- **输出证据**：`probe_run4.log`（6 passed (6)，P-A 三例全绿：RED-first / GREEN 渲染+卸载 / GREEN 非法 mermaid 源码错误面上屏不炸组件）。
- **结论**：**A3 技术可行**——薄封装 + MermaidPreview 复用在真实 Chromium 渲染出 markdown + mermaid svg；`unmount()` 后容器清空（可卸载）；非法 mermaid 走 PreviewError 降级（对齐 spec「解析失败降级为代码块+提示」语义）。

### P-B（R.1.3）：mermaid 单例共享

- **目的**：实证 cherry `useMermaid` 模块级单例在同一渲染进程多消费方不重复加载。
- **脚本**：describe P-B（两 `<Probe>` 组件各调 `useMermaid()`，捕获返回的 mermaid 实例）。
- **器械自检**：两组件均 ready 且捕获非空实例后才开始比对。
- **红先证两跑**：反事实断言 `expect(a).not.toBe(b)` 必抛 AssertionError（证明 `toBe` 有区分力）→ 正向 `expect(a).toBe(b)` 通过；`import('mermaid')` 两次同对象（同样先反事实后正向）。
- **静态佐证**：`useMermaid.ts:6-8` 模块级缓存 + :14-15 双重短路（已载回缓存 / 载中回同一 Promise）。
- **输出证据**：`probe_run4.log`（P-B 两例绿）。
- **结论**：**单例共享成立**——模块8 经注入消费 MermaidPreview/useMermaid 时与 cherry 主界面共用同一 mermaid 实例，**无双份 mermaid**（spec 调研问题 3 闭环）。

### P-C（R.1.4）：Monaco markdown-only 语言加载（原未验证项 → 已验证）

- **静态证据**：`modules/模块8/node_modules/monaco-editor@0.56.0` 的 `esm/vs/languages/definitions/markdown/` 存在**独立贡献**：`register.js`（269B，`registerLanguage({id:'markdown', extensions:['.md',...], loader:()=>import('./markdown.js')})`）+ `markdown.js`（6646B tokenizer）；`_.contribution.js` 的 `registerLanguage` 依赖面 = `{languages} from '../../editor/editor.api.js'`（与模块8 monacoLoader 同一入口模块）；`editor.api.js` 导出 `languages` 命名空间（`createMonacoLanguagesAPI` 含 `register/registerTokensProviderFactory/setMonarchTokensProvider/setLanguageConfiguration/onLanguageEncountered`）；package.json exports `'./*.js'→'./esm/vs/*.js'` ⇒ 正确 specifier = `monaco-editor/languages/definitions/markdown/register.js`。
- **动态证据**：describe P-C——`import('monaco-editor/editor/editor.api.js')` 后 `getLanguages()` **不含** markdown（RED baseline①）；未注册语言 tokenize 全 plain（RED baseline②）；`await import('.../markdown/register.js')` 后 `getLanguages()` **含** markdown；直接 import tokenizer + `setMonarchTokensProvider` 后 `tokenize('# Title\n**bold** text','markdown')` 产出**非 plain** token（红先证：反事实「全 plain」必抛）。
- **输出证据**：`probe_run4.log`（P-C 绿，4160ms 含 monaco 加载）。
- **结论**：**可行**——editor.api 最小面 + 单语言 register.js 成立，tokenizer ~6.6KB 惰性加载。**代价**：①实施时需在 cherry `electron.vite.config.ts` 补 2 个 monaco 深路径精确 alias 键（probe_run1 实证缺失即 ENOENT；同 :145-147 先例）；②模块8 `monacoLoader.ts` 在 editor.api 就绪后追加一步 register import（不违最小面纪律——只加一个语言，非 `editor.main` 全量）。

---

## 三、A1~A4 选型对比表定稿（以 spec §三 E1 表为基线修订；标注 实测/推断）

| 候选 | 代价 | 风险 | 结论 |
|---|---|---|---|
| **A1** Monaco 内置 markdown 全量入口做高亮，无 HTML 预览 | 与最小面纪律（`monacoLoader.ts:8-10`）直接冲突；不产出渲染 DOM（推断，同 spec） | 高（推断，同 spec） | **否决**（同 spec；但其「源码态高亮」内核 = markdown-only register 已实测可行，见 A3 附带的 P-C 结论——可作独立可选增强） |
| **A2** 模块8 自持 `markdown-it`/`marked` + `mermaid` 自建预览 | 新增 2 项依赖（须人类授权 + s0401）；**双份 mermaid 与 cherry 重复加载**（实测 P-B：cherry 单例已存在，自持即第二份）；mermaid 体积大（推断）；external 列表需扩（实测 `vite.config.ts:16` 正则需加新依赖名） | 中（同 spec + 双份 mermaid 实测坐实） | **回退**（维持 spec 定位；仅当 A3 在 cherry 侧改动被否决时启用） |
| **A3** host deps 注入 cherry 渲染能力（薄封装 `MarkdownPreview` + 复用 `MermaidPreview`，mermaid 走 cherry 惰性单例） | 模块8 **零新依赖**（实测：注入的是组件引用，不进 dist/external）；cherry 侧 = 新建 1 个 ~40-60 行薄封装（有 `MarkdownEditor/index.tsx:45-51` 先例）+ `deps.ts:37-48` 扩 1~2 字段 + `idePanelHost.ts:30-52` 加 1~2 行；样式白捡 `markdown.css` 全局 `.markdown`（实测存在）；mermaid 零双份（实测 P-B） | 中→**低**（实测消解了两个主要不确定项：薄封装可渲染可卸载 P-A；单例共享 P-B）；残余风险 = ImagePreviewLayout 真身携 ImagePreviewService/TopView 重闭包在宿主内行为（推断，低风险——cherry 既有套件覆盖） | **拟采纳（主）**——实测支持 spec 预判 |
| **A4** 系统默认程序打开 | 脱离产品内（同 spec） | 高（同 spec） | **否决**（同 spec） |

---

## 四、可行性预判（spec 点名关键待验证项 → 已验证）

**A3 薄封装的存在性/代价 = 已验证可行，代价低**：
- 存在性：薄封装 ~40-60 行（ReactMarkdown + remarkGfm + `code` 映射一行：language-mermaid → MermaidPreview，见探针源 64-79 行），cherry 已有 11 处 ReactMarkdown 薄用先例（`MarkdownEditor/index.tsx:45-51` 最近似）。
- 渲染实证：markdown（h1/GFM 表格）+ mermaid svg（shadow DOM）在真实 Chromium 上屏（P-A GREEN）。
- 卸载实证：`unmount()` 后容器清空（P-A GREEN）。
- 降级实证：非法 mermaid 源码 → 错误面上屏，组件不炸（P-A GREEN 降级语义）。
- mermaid 共享实证：单例，无双份（P-B）。
- 注入面扩展实证（静态）：`deps.ts` 接口 + holder 模式机械可扩；`idePanelHost.ts:57` 模块顶层已自动执行注入。

---

## 五、拟采纳结论

1. **A3 主 / A2 回退 维持成立**（spec 预判被实测加强）。薄封装放 cherry 侧（建议落点 `cherry.../components/Preview/MarkdownPreview.tsx` 或 `pages/agents/idepanel/` 下），经 `deps.ts` 新增注入项（如 `MarkdownPreview: ComponentType<{content:string}>` + 可选 `MermaidBlock`）注入模块8。
2. **MermaidPreview = 直接复用**（注入组件引用），**不抄核另写**——闭包无 Redux 依赖（实读），单例/主题跟随/降级语义白捡；ImagePreviewLayout 的工具栏/图像服务属宿主内既有能力，随组件一并生效（本探针 stub 了它，见未验证项 2）。
3. **Monaco markdown-only 值得做但属独立可选增强**（与 A3 预览正交）：成本 = 2 个 alias 精确键 + monacoLoader 追加一步 + ~7KB 惰性 tokenizer；收益 = 原始文本态（Monaco 源码态）获得 .md 语法高亮，正好补齐 E1「切回原始文本」的观感。建议列入 E1 实施可选项，CP2 交人类裁决。
4. **开关载体建议维持 spec**：EditorToolbar 右端按钮（`MaximizeButton` 左邻，同族 styled.button + lucide 12px + data-testid 钉），预览态分支与 `IdeEditorPane.tsx:293-299` 空态分支并列；状态入 `idePanelStore`（纯 UI 态，不入 public 契约）。

---

## 六、未验证项清单（如实标注）

1. **模块8 单测注入 stub 验证渲染/卸载未做**（tasks R.1.2 后半句）——本探针在 cherry browser 环境实证了组件本体可渲染可卸载；「模块8 vitest(jsdom) 注入 stub」路径未跑。判断：实施阶段以 stub 注入 + 模块8 既有测试基建即可覆盖，**风险低**（deps.ts:69-71 测试隔离模式现成）。
2. **ImagePreviewLayout 真身（含 ImageToolbar/useImageTools/ImagePreviewService/TopView 闭包）在探针中被 stub**——其渲染在 cherry 主界面已生产在跑 + cherry 自有 jsdom 套件覆盖（`Preview/__tests__/` 9 个测试文件），推断低风险；E1 实施后的 F16 复核（送显帧）为终判。
3. **薄封装组件经 deps 注入模块8 dist 后的端到端渲染未实测**（需实施阶段改产品代码，本阶段禁止）——探针实证的是「同 React 实例下组件可渲染」（探针与组件同进程同 React）；alias 单例钉（electron.vite.config.ts:133）保证实施时同实例。
4. **mermaid 主题跟随在 IDE 面板暗色下的观感**未验（渲染类判据 K1 依赖 F16 送显帧，按 spec §五标「当前不可判定」直到 F16 复核）。
5. **monaco markdown register 在模块8 库模式构建（dist external）下的 chunk 行为**未验——register.js 的 `loader:()=>import('./markdown.js')` 动态段在 cherry dev（经 alias 钉模块8 node_modules）应可解析（同 editor.api.js 先例），但**未实测**；且 cherry 侧需先补 2 个 alias 精确键（probe_run1 实证缺失即 ENOENT）。
6. **大 .md 文件预览性能**（oversize 交互、长文档 ReactMarkdown 耗时）未测。

**与 spec §一「已确立事实」冲突**：**未发现冲突**——事实 1/2/3/4/5/6/7 全部经本轮实读复核成立（其中事实 5 的 deps.ts 行号精确为 :37-48 + :50-62；事实 7 的 useMermaid 惰性单例行号精确为 :5-30，spec 记 :13-30 略窄但不构成错误）。

---

## 七、craft 候选（实现工艺锚点候选，2026-10-05）

1. **「vitest browser 探针外挂法」（不改产品测试配置的独立探针跑批）** — 作用域标签 **[实现内通用]** ｜ 证据：本报告 §二 + `probe_run1~4.log` ｜ 要点：临时独立 config（import 产品 `electron.vite.config` 取 renderer alias/plugins + 复用 browser setup）+ 临时 `tests/<probe>/` 探针文件 + CLI `--config` 指定；跑完删档、源文件以 `.evidence` 副本留 `test_reports/`。两坑：`globals:false` 须显式 `afterEach(cleanup)`；锚点查询用 `within(container)` 防跨用例残留命中。
2. **monaco-editor 0.56 深路径 import 的 alias ENOENT 陷阱与精确键钉法** — 作用域标签 **[实现内通用]** ｜ 证据：`probe_run1.log` + `electron.vite.config.ts:142-148` + monaco package.json exports（`'./*.js'→'./esm/vs/*.js'`）｜ 要点：cherry/rolldown-vite 目录级 alias（`'monaco-editor': resolve(dir)`）以前缀拼接绕过 exports 映射 → 深路径（如 `languages/definitions/<lang>/register.js`）拼出缺 `esm/vs/` 的不存在路径，rolldown `extractExportsData` readFileSync ENOENT（collect 前炸）；修法 = 精确键置前缀键**之前**。
3. **MermaidPreview 依赖闭包图谱与两刀切断法** — 作用域标签 **[本实例]** ｜ 证据：`probe_run2.log` + §一闭包表 ｜ 要点：browser 模式渲染 MermaidPreview 只需 mock 两刀——`@renderer/context/ThemeProvider`（切 store 链）+ `@renderer/components/Preview/ImagePreviewLayout`（切 TDZ 环：…→ImagePreviewService→TopView→…→CodeBlockView/constants→Preview barrel）；useMermaid/useDebouncedRender/shadow svg 保真即得真实渲染证据。
4. **「缺机制 Plain 变体」作天然红侧的红先证形态** — 作用域标签 **[实现内通用]** ｜ 证据：P-A RED-first / P-C 双 baseline ｜ 要点：渲染/能力类探针的红侧不必伪造反事实——用「无该机制的最小变体」（无 remark-gfm 无映射的 Plain、未注册语言 tokenize 全 plain）跑同一判据即得真实可红证据，且该变体恰好就是「改前现状」基线（对齐手法库⑦变因对照的基线要求）。
