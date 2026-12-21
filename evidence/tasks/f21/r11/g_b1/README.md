# F21 R11 G-B1 组证据（#4 裁决中心收纳 / #5 路径可点 / #9 终端标签收纳）

> 变更档：`.trae/documents/20261010_模块8_R11裁决中心收纳与路径可点.md`（复算命令/回滚点/未闭合项见其第四章）。
> 调研依据：`test_reports/f21/r11/r11_u6_report.md`。

## red/（修前红先证——两跑制 RED 侧）

| 文件 | 内容 |
|---|---|
| `renderer_browser_u6_red.txt` | cherry renderer-browser 4 文件（U6QuestionCardList/U6AdjudicationCenter/U6QuestionCard/GovernanceVisualSeparation）：**10 用例红 / 28 既有绿**——R11-1（maxHeight='none'）、R11-3、R11-4（3 卡全渲染 + getMultipleElementsFoundError 原文）、R11-5（360px > 1/3 视口）、R11 #5 四用例（getByRole('link') 找不到原文）、视觉测试 toHaveLength(2) 红锚 |
| `codeblock_cjk_red.txt` | CodeBlock.test：**4 CJK 用例红 / 27 绿**（含空格负例绿=边界不变） |
| `module8_tabs_red.txt` | module8 r11TerminalTabsSingleRow：**2 红 / 1 绿**——AssertionError 原文含修前规则 `flex-wrap:wrap`、TabItem 无 flex-shrink:0 |

## green/（修后 GREEN 侧）

| 文件 | 内容 |
|---|---|
| `renderer_browser_u6_green.txt` | 同 4 文件 **38/38 绿**（含 R11-1/3/4/4b/4c、R11-5、#5 四用例、视觉新形态断言） |
| `codeblock_cjk_green.txt` | CodeBlock.test **31/31 绿** |
| `module8_tabs_green.txt` | r11TerminalTabsSingleRow **3/3 绿** |

## regression/（回归，对照修前基线零新增红）

| 文件 | 内容 |
|---|---|
| `renderer_browser_u6_all.txt` | renderer-browser u6 全套 **9 文件 63/63 绿** |
| `renderer_jsdom_u6_markdown.txt` | 首跑：u6/jsdom 侧 216 绿 + R11-5 jsdom NaN 红（min() 无布局解析）→ 修 skipIf；Markdown.test 9 红 |
| `renderer_jsdom_u6_markdown_r2.txt` | 复跑：**216 绿 / 2 skip（browser-only 先例）**；唯一红 = Markdown.test 9 用例 = **既有红**（git 实证 Markdown.tsx 为并行组 F17 在途改动 +247/-65；失败面全在其接线层；本批 CodeBlock.test 31/31 证零回归） |
| `module8_all.txt` | module8 全套 **39 文件 297/297 绿** |
| `module8_typecheck.txt` | module8 `tsc --noEmit` clean（EXIT 0 零输出） |
| `cherry_typecheck_web.txt` | cherry `tsgo --noEmit -p tsconfig.web.json` clean |

## 器械自检声明（§4.13）

- DOM 类断言前置 `getByTestId`/`toBeInTheDocument` 命中（命中数 >0）；reload 类不涉；进程类不涉（纯组件测试）。
- 判据非恒真由红先证两跑背书（RED 期 AssertionError 原文留证于 red/）。
- 环境事实：cherry renderer-browser = playwright chromium（真布局）；module8 = jsdom（CSSOM 规则判据——布局级断言不可用，已按 GovernanceVisualLanguage collectCssText 先例落判据）。
