# 模块8 组件渲染测试基建缺陷登记（F21 R1-A 批 · Guardrail ⑤ 归因分离）

- **登记时间**：2026-10-06 16:24 首现（F21 R1-A 批 RED 跑批）
- **登记人**：F21 R1-A 实施 subagent
- **性质**：**测试基建缺陷**（与产品代码缺陷归因分离——popper-sword-coding Guardrail ⑤）

## 现象

模块8 vitest（module8-ide-panel project）下，**src/ 内 .tsx 组件文件的 React hooks 全炸**：

```
TypeError: Cannot read properties of null (reading 'useState')
    at process.env.NODE_ENV.exports.useState (react.development.js:1263:33)
    at <任意 src tsx 组件第一个 hook 行>
```

- 组件在**测试文件内定义**（同样 JSX + hooks）→ 正常渲染；
- 组件在 **src/ 下 .tsx 文件**（哪怕零依赖最小文件）→ 必炸；
- src/ 下**纯 .ts 文件**（无 JSX，import react）→ 正常（实例对比探针：src 与 test 拿到**同一 react 实例**）。

## 受影响面（既有套件同样全炸——非本批引入）

| 套件 | 域 | 实测（2026-10-06 16:24-16:45） |
|---|---|---|
| e2DefaultFace.test.tsx（16 tests） | F21-E2 既有 | 12 红 + 4 级联（面板容器 null） |
| r5GateBadge / govVisual / f21R6SearchBar | F21-R5/R6 既有 | 全炸（IdeSearchBar.tsx:61 useState 同栈） |
| r1aTerminalFold.test.tsx（本批新写） | F21 R1-A | 12/12 炸（首个断言即「面板容器 null」） |
| idePanelStore.test.ts 等纯 TS 域 | — | **20/20 绿**（纯逻辑层不受影响） |

## 劣化窗口实证

- **15:07:20** R5 批 `full_suite_module8.txt`：**18 文件全绿**
- **15:19:01** R6 批 `regression_module8_full.txt`：**19 文件全绿**（含 e2DefaultFace）
- **16:24:34** R1-A 首跑：全炸
- ⇒ 劣化发生于 **15:20 ~ 16:24** 之间；期间模块8 src 无产品代码变更（R5/R6 收尾后仅 dist 构建）；并行批（obs⑩fix / R4-B / F17-R4D blackbox）均在 cherry 侧活动，文件面与模块8 无交叠。

## 已排除 / 已尝试（全部无效）

1. 清 `node_modules/.vite`（vitest transform 缓存）→ 重跑仍炸；
2. `resolve.alias` 钉 react 单实例（`node_modules/react/index.js` 与 `.pnpm/react@19.2.8/...` 绝对路径两种形态）→ 仍炸；
3. `server.deps.inline: [/react/, /react-dom/]` → 仍炸；
4. pool 矩阵：threads / vmThreads / no-file-parallelism / no-isolate → 全炸（排除 pool 因素）；
5. subprocess 最小环境变量（仅 PATH/SystemRoot/TEMP）→ 仍炸（排除 NODE_ENV/NODE_OPTIONS 污染）；
6. node_modules/.pnpm mtime = 2026-09-03（劣化窗口内无依赖安装）。

## 勘察中间结论（部分定位）

- vite transform 产物正常：`transformRequest('/src/probePureJsx.tsx')` 的 SSR 产物为标准
  `__vite_ssr_import__("react", {importedNames:["useState"]})`——**产物无坏 import**；
- 坏点在 **vite-node runner 对 bare `'react'` 的运行时解析**（src 文件作为 importer 时）：
  解析产物模块名为 `process.env.NODE_ENV`（异常模块 id）、exports 为 null；
- react 全局仅一份（`node_modules/.pnpm/react@19.2.8`），实例对比探针证实 src/test 同实例——
  排除经典「双 react 目录」形态；疑为 runner 解析层对中文路径（`模块8_IDE协同面`）或
  pnpm symlink 的某种状态性劣化（不可复现窗口性故障，未定位到根因）。

## 最小复现（保留复现资产）

- `src/probePureJsx.tsx`（零依赖 JSX 组件：`import { useState } from 'react'` + 一个组件）+
  `src/__tests__/probe_case.test.tsx`（mount 它）→ 必炸；
- 同组件移入测试文件内定义 → 通过。
- 探针脚本：`C:\Users\jopsa\AppData\Local\Temp\opencode\r1a_pure.py`（生成上述两文件并跑）。

## 处置

- 本批（R1-A）**不修基建**（配置面属共享资产，乱动波及并行批；且三方向修复尝试已证无效）；
- R1-A 通道 A 降级执行：**纯逻辑层断言照常红绿**（store 字段/折叠判定纯函数——纯 TS 测试域不受影响）；**组件 DOM 层断言入库为永久回归资产，标「基建阻断 · 当前不可判定」**；
- 升级建议（主线程/人类裁决）：① 专用批深修（runner 解析层/中文路径/pnpm symlink 逐项消融）；② 或模块8 测试链整体迁移 cherry 侧 runner（该侧组件渲染测试此刻正常——`regression_cherry_idepanel.txt` 15:18 实证）。

## 附：本批探针资产清单（test_reports/f21/r1a/）

- `red_r1a.txt`（首跑全量输出）、`baseline_e2.txt` / `baseline_e2_retry.txt`（E2 既有套件复跑同炸）
- `baseline_store.txt`（纯 TS 域 20/20 绿——降级路线依据）
- `baseline_r5r6.txt`（R5/R6 既有套件同炸）
- `probe_min.txt`（最小 React 探针 PASS——测试文件内组件正常）
- `probe_panel_full.txt`（E2 头 + 真 IdePanel FAIL 全文）
