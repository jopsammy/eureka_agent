# xterm vs 备选 —— E3 选型结论（定稿）

> 日期：2026-10-05 · 定稿依据：调研报告 `../research_report.md`（阶段 A）+ 实施批验证（本档 §3）
> 任务基准：`.trae/specs/f21-ide-workbench/spec.md` §三 E3 / `tasks.md` Task 3.4（K4 附带交付物）
> CP2 口径：`@xterm/addon-fit@^0.11.0`（人类已授权）+ fontSize 11→12（样张裁决）

## 1. 结论

**维持 xterm.js（C1 增强），不换载体。** C2（monaco 内嵌终端）否决定稿；C3（纯文本 `<pre>`）/ C4（ansi-to-react 类组件）维持否决。

## 2. 理由链（调研实证，原文见 research_report.md §9）

1. R8 裁决已点名 xterm（ANSI 保真硬需求），C3/C4 回退裁决域，门槛在人类裁决而非技术；
2. xterm 6.0.0 的 reflow（Buffer.ts:296-315）、scrollback、DOM renderer（v6 唯一渲染器）、精确 CharSizeService 度量构成完备终端能力——探针 3 实证 resize 内容零丢失（150 字符 80↔40↔120 列重排回并）；
3. C2「monaco 内嵌终端」**技术不成立**：monaco-editor 包树无任何 terminal 模块、`editor.api.d.ts` 无 terminal API；唯一生态桥接 `@codingame/monaco-vscode-terminal-service-override` 是拉起整套 VS Code workbench 服务层的巨型方案，**且 VS Code 终端底层仍是 xterm.js**——「用 monaco 替代 xterm 做终端」为伪命题；
4. 唯一短板（fit 缺失 + 字号偏小）由 `@xterm/addon-fit@^0.11.0` + fontSize 12 精确补齐——同代锁步（registry 发布时间戳差 13 秒）、零 peerDeps、运行时实证兼容、度量收益量化。

## 3. C1 实施后验证结论（本档增量，2026-10-05 实施批）

| # | 验证项 | 结果 | 证据 |
|---|--------|------|------|
| 1 | 依赖落位 | `@xterm/addon-fit@0.11.0` 入模块8 dependencies；零 peerDeps/deps；pnpm-lock 更新 | `impl/red_jsdom.txt` 前置环境 + package.json |
| 2 | external 正则 | `@xterm\/(xterm\|addon-fit)` 扩定（spec C1 行登记式更正闭环） | `impl/diff_summary.txt` |
| 3 | 组件接线（jsdom） | fontSize=12、FitAddon 加载、mount 即 fit、resize→fit()、直接 resize 调用数=0（近似公式退役）；回放三态/缩短重置/仅底部自动滚语义零变更——**先红后绿**：RED 3 败（fontSize 11 / 无 addon / 近似 `[111,21]` 实值可见）→ GREEN 7/7 | `impl/red_jsdom.txt` / `impl/green_jsdom.txt` |
| 4 | fit() 数值精确性（真实 Chromium，dpr=1） | **800×300 容器：11px → cols=119（近似公式给 111，失真 +8 列）；12px → cols=109；rows=25/21**；与 FitAddon 公式（FitAddon.ts:86-89，分母=渲染器 propose 时刻 `css.cell`，scrollbar 14px）三点自洽（dims→提案→应用）；RED 反事实（近似==119）必败成立 | `impl/probe_fit_browser_output.txt` |
| 5 | 全量回归 | 模块8 16 文件 / 138 测试全绿（含 e7Replay 3/3 回放基线）+ `tsc --noEmit` 零错 | `impl/regression_full.txt` / `impl/typecheck.txt` |

**调研未验证项 #1（真机 cellH）以真机数据闭合**：Windows/Chromium/Courier New 下渲染器 propose 时刻 cell 高 = 12px@11 号 / 14px@12 号（11px 行数真机 25 > 调研 hhea 估 23；12px 21 = 调研值）——**cols 结论不受影响（宽精确）**，行数方向有利可读性。

**实施批新发现（组件接线边界条件）**：FitAddon 量的是 `term.element.parentElement`（FitAddon.ts:72-74）——`IdeTerminal` 现有 `term.open(containerRef)`（TerminalBody 定尺寸容器）**天然正确**；但**严禁在 open 时套自适应高包装层**（探针首版踩坑：wrapper 高=当前渲染高 ⇒ rows 收敛到 24 行自指不动点）。此为后续维护警示，已录变更档。

## 4. 可选增强（未纳入本批，留后续 [V]）

- `@xterm/addon-web-links@^0.12.0`（agent 输出大量文件路径/URL 可点击；registry 同列车实证，运行时兼容未实测）；
- `@xterm/addon-search@^0.16.0`（只读回放场景搜索舒适增强，非必需）。

## 5. 观感判据 K4 状态

机测层（本档）已证：精确 fit + 12px + 滚动语义保留数值级成立；**「人类观感可读」属渲染类判据，依赖 F16 复核（送显帧/渲染成功探针）与通道 B dev 实例活测**——本档不冒充闭合，标「待 F16 复核」。
