# F21-E1 实施 diff 摘要（2026-10-05）

> 执行：E1 实施 subagent（批P1）。红/绿证据 = 本目录 `red_module8.txt` / `green_module8_e1.txt` / `green_module8_full.txt` / `green_cherry_e1.txt` / `green_cherry_idepanel_regression.txt` / `typecheck_module8.txt` / `typecheck_cherry_web.txt`。

## 模块8（modules/模块8_IDE协同面/src/）

### deps.ts
- `+import type { ComponentType } from 'react'`
- `+export type IdePanelMarkdownPreviewComponent = ComponentType<{ content: string }>`（F21-E1 注入契约）
- `IdePanelHostDeps` 新增可选字段 `MarkdownPreview?: IdePanelMarkdownPreviewComponent`
- `+getIdePanelMarkdownPreview(): IdePanelMarkdownPreviewComponent | null`（安全读取——未注入返 null 不抛错，预览缺省降级 Monaco 态）

### idePanelStore.ts
- `IdePanelState` 新增 `markdownPreview: boolean`（纯 UI 态，不入 public 契约）
- 初始态两处（构造 + resetForTest）默认 `true`（CP2 定稿默认预览态）
- `+setMarkdownPreview(open: boolean)`（store 单例跨面板开合存活 ⇒ 「重开面板保持」）

### monacoLoader.ts
- `+registerMarkdownLanguage(monaco)`：幂等（getLanguages 含 markdown 短路）+ 失败关闭降级（catch + `[IDE_PANEL_MONACO_MARKDOWN_REGISTER_FAILED]` warn，不阻断 ready）
- `loadMonaco` 成功路径在 `setState ready` 前 `await registerMarkdownLanguage(monaco)`（单语言 register.js 269B，不违最小面纪律）

### IdeEditorPane.tsx
- imports：`+Code, Eye`（lucide）；`+getIdePanelMarkdownPreview`；`+idePanelStore, useIdePanelStore`
- 组件体：`markdownPreview` 订阅 + `isMarkdownFile`（`/\.(md|markdown)$/i`）+ `previewAvailable` + `showPreview` + `handleTogglePreview`
- `editorBodyMounted` 收紧为 `Boolean(file && !file.oversize && !showPreview)`（预览态卸载 EditorBody）
- 创建 effect 尾部 `+兜底首绑`：editor 重建（预览→原始切换重挂载窗口）时立即绑当前文件 model（文件切换 effect deps=[file] 不因 showPreview 翻转重跑——无此兜底则空 model 白屏）
- 工具栏：Quote/Save 按钮渲染条件 `+!showPreview`（预览态编辑器不在场）；`+PreviewToggleButton`（data-testid="ide-panel-editor-preview-toggle"、data-preview 迁移、MaximizeButton 同族、DegradedTag 后 MaximizeButton 前）
- 主体三分支 → 四分支：预览体（data-testid="ide-panel-editor-preview" + 注入组件）**优先于 monaco error 面**（markdown 渲染不依赖 monaco）
- styled：`+PreviewToggleButton`（抄 MaximizeButton）、`+PreviewBody`（flex:1 overflow:auto padding）

### src/__tests__/e1MarkdownPreview.test.tsx（新增，10 tests）
- R1 默认预览 + store 字段/setter（改前红 ×2）
- R2 切换按钮往返（改前红）
- R3 持久（unmount→重 mount 态保持）（改前红）
- C1/C2 对照格 ×3（非 .md / file=null / 未注入——改前即绿基线）
- R4 monacoLoader register ×3（加载副作用 / 幂等短路 / 失败降级不阻断 ready）（改前红）
- 红先证：改前 5 failed | 5 passed（红 = 机制缺位，绿 = 对照格）→ red_module8.txt
- 首跑两处器械红已修并留档：测试体直调 hook（Invalid hook call）；mock languages 面缺 `onLanguageEncountered`（§4.8 mock 导出面完整性）

## cherry（cherry-studio-v1.9/）

### src/renderer/src/pages/agents/components/idepanel/MarkdownPreview.tsx（新增薄封装）
- `MarkdownPreview({content: string})`：ReactMarkdown + remarkGfm；`code` 映射 language-mermaid → 既有 `MermaidPreview`（裸字符串）；容器 `className="markdown"` 白捡全局排版；解析失败由 MermaidPreview PreviewError 降级（组件不炸）

### src/renderer/src/pages/agents/idePanelHost.ts
- `+import MarkdownPreview`；deps 对象 `+MarkdownPreview` 一行（挂点接线）

### electron.vite.config.ts
- renderer alias `+2 个 monaco 深路径精确键`（`monaco-editor/languages/definitions/markdown/{register,markdown}.js` 钉模块8 node_modules 真实文件，置于 `monaco-editor` 前缀键之前——probe_run1 ENOENT 规避）
- renderer optimizeDeps.include `+2 键`（同上深路径预登记，对齐 f13 T9-A.2 include 化先例）

### vitest.config.ts
- renderer-browser include `+1 行`（MarkdownPreview.f21e1.test.tsx）

### src/renderer/src/pages/agents/components/idepanel/__tests__/MarkdownPreview.f21e1.test.tsx（新增，4 tests · browser mode）
- RED 判别格（Plain 变体 = 判据区分力永久资产）+ GREEN（GFM 表格 + mermaid shadow svg + 可卸载 / 非法 mermaid 降级 / 流式 content 刷写）
- mock 两刀照探针实证：ThemeProvider（切 Redux 链）+ ImagePreviewLayout（TDZ 断环）；mermaid 真加载

## 测试与验证汇总

| 项 | 结果 | 证据 |
|---|---|---|
| 模块8 E1 测试（改前） | 5 红（机制缺位）/ 5 绿（对照格） | red_module8.txt |
| 模块8 E1 测试（改后） | 10/10 绿 | green_module8_e1.txt |
| 模块8 全量回归 | 15 文件 / 131 tests 全绿（排除 E3 并行在写面 e3TerminalFit.test.tsx——其 3 红为 E3 红先证，非本批劣化） | green_module8_full.txt |
| cherry 薄封装（browser） | 4/4 绿（真实 Chromium + 真加载 mermaid） | green_cherry_e1.txt |
| cherry idepanel 域回归（browser） | 3 文件 / 26 tests 全绿（消费旧 dist ⇒ 同时证明挂点改动不破既有装配链） | green_cherry_idepanel_regression.txt |
| 模块8 typecheck | 本批文件面零错（仅 2 错 = E3 在写面 e3TerminalFit.test.tsx） | typecheck_module8.txt |
| cherry typecheck:web | 本批唯一错 = idePanelHost.ts MarkdownPreview 类型**来自旧 dist 的 .d.ts**（dist 重建归主线程，重建即消解）；另 5 错 = F18/F19 并行在写面（Sessions.f18a5 / DelegationGroup） | typecheck_cherry_web.txt |

## 并行冲突观测登记

- `e3TerminalFit.test.tsx`（E3 红先证测试）在本批全量回归中途出现（glob 时不存在）——已按「E3 在写面」排除并登记；IdeTerminal 域 3 红全为 fontSize 12/FitAddon 未实施（E3 计划内红）。
- cherry typecheck 的 F18/F19 面错误（delegationWindowLimit / sectionDelegations）同属并行在写面，非本批引入。

## 遗留项（如实）

1. **dist 未重建**（主线程统一做）：cherry dev/打包消费模块8 dist——E1 预览/切换/markdown 高亮**须 dist 重建后方在真实面板生效**；typecheck 的 1 错同步消解；重建须留 SHA256（spec §九）。
2. **K1/K2 渲染类终判**：依赖 F16 复核（送显帧），本批通道 A 闭合、观感终判当前不可判定（spec §五硬约束）。
3. ImagePreviewLayout 真身（工具栏/图像服务闭包）在 cherry 既有套件 + 生产在跑；E1 注入路径由 F16 送显帧终判。
4. register.js 深路径在**打包形态**（lib build external + cherry prod alias）未实测（dev alias 已实证路径存在性；同 editor.api.js 先例）。
