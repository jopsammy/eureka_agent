# LaTeX 从零撰写引导文档

> 适用范围：`acp-traetune-kerrigan-s-tex-marp-necklace` skill 的 LaTeX 路线。
> 本文档为从零开始的 LaTeX 项目撰写提供完整指引，覆盖目录结构、命名规范、中文/英文/双语配置、模块化组装、TikZ 分离策略、参考文献管理和 preamble 组织顺序。
> 所有模式均来自项目内三份经过验证的 LaTeX 参考本体。

---

## 1. 目录结构规范

```
my-latex-project/
├── main.tex              # 唯一的编译入口（只做组装，不塞内容）
├── preamble/
│   ├── packages.tex      # 宏包清单（无自定义命令）
│   └── macros.tex        # 自定义宏/命令/环境
├── sections/             # 正文章节，每节一个文件
│   ├── 00_abstract.tex
│   ├── 01_intro.tex
│   ├── 02_background.tex
│   └── ...
├── figures/              # 图片资源
├── tables/               # 表格独立文件（可选，视复杂度而定）
├── bib/
│   └── refs.bib          # 参考文献库
└── appendix/             # 附录（可选）
    └── ...
```

**原则**：
- `main.tex` 是唯一编译入口，仅通过 `\input{}` 组装其他文件。参考：`references/latex-reference/long-practice-cn.tex`（76行）和 `references/latex-reference/ac-report-cn.tex`（75行）均为纯粹的组装文件。
- 若 preamble 较简短，可合并为单个 `preamble.tex`（如 `references/latex-reference/ac-report-cn.tex` 使用 `\input{preamble}`）；若较复杂，则拆分为 `packages.tex` + `macros.tex`（如 `references/latex-reference/long-practice-cn.tex`）。

## 2. 文件命名规范

| 类别 | 命名规则 | 示例 |
|------|---------|------|
| 主文件 | `main.tex`（固定） | `main.tex` |
| Preamble | `preamble.tex` 或 `preamble/packages.tex` + `preamble/macros.tex` | — |
| 章节 | `sections/NN_slug.tex`，NN 为两位数序号 | `sections/00_abstract.tex`, `sections/01_intro.tex` |
| 图片 | `figures/` 下按类型或章节分组 | `figures/flowchart.png`, `figures/ch3_diagram.pdf` |
| 表格 | 小型表格内联于 sections；大型/复用表格放 `tables/` | `tables/benchmark_results.tex` |
| 参考文献 | `bib/refs.bib` 或 `bib/references.bib` | `bib/refs.bib` |
| 附录 | `appendix/NN_slug.tex` | `appendix/appendix_a_proof.tex` |

**额外规则**：
- 禁止在文件名中使用空格，使用下划线 `_` 或连字符 `-` 替代。
- `00_abstract` 固定为摘要章节编号，正文从 `01` 开始。

## 3. 中文配置

基于 `references/latex-reference/main_cn.tex` 的 preamble 配置提取。

### 3.1 编译引擎
必须使用 **xelatex**（支持 Unicode 和系统字体）：
```latex
% !TEX program = xelatex
```

### 3.2 核心宏包
```latex
\documentclass[12pt,a4paper]{article}

% 字体引擎（必须最先加载）
\usepackage{fontspec}

% 中文核心支持
\usepackage[UTF8,space=auto]{ctex}

% 基础必要包
\usepackage{amsmath,amssymb,amsthm}
\usepackage{mathtools}
\usepackage{bm}
```

### 3.3 字体设置
```latex
% 西文字体
\setmainfont{Times New Roman}
\setsansfont{Arial}
\setmonofont{Courier New}

% 中文字体
\setCJKmainfont{SimSun}[AutoFakeBold=true]
```

**字体备选方案**（不同操作系统）：
- Windows: `SimSun`（宋体）/ `SimHei`（黑体）/ `KaiTi`（楷体）
- macOS: `Songti SC` / `Heiti SC` / `Kaiti SC`
- Linux: `Noto Serif CJK SC` / `Noto Sans CJK SC`

### 3.4 ctex 文档类选项
也可使用 `ctexart` 文档类直接获得中文支持：
```latex
\documentclass[12pt,a4paper]{ctexart}
```
使用 `ctexart` 时无需再加载 `ctex` 宏包，且自动配置中文字体。

## 4. 英文配置

### 4.1 编译引擎
同样使用 **xelatex**：
```latex
% !TEX program = xelatex
```

### 4.2 核心宏包
```latex
\documentclass[12pt,a4paper]{article}

\usepackage{fontspec}
\usepackage[english]{babel}

% 数学
\usepackage{amsmath,amssymb,amsthm}
\usepackage{mathtools}
\usepackage{bm}
```

### 4.3 字体设置
```latex
\setmainfont{Times New Roman}
\setsansfont{Arial}
\setmonofont{Courier New}
```

## 5. 双语版本组织建议

当同一文档需要产出中英双语版本时，推荐以下目录组织：

```
project/
├── CN/                    # 中文版
│   ├── main.tex
│   ├── preamble/
│   │   └── packages.tex   # 含 ctex
│   └── sections/
│       └── ...
├── EN/                    # 英文版
│   ├── main.tex
│   ├── preamble/
│   │   └── packages.tex   # 含 babel (english)
│   └── sections/
│       └── ...
├── preamble_shared/       # 共享前置（可选）
│   └── macros.tex         # 中英通用的自定义命令
├── figures/               # 图片共享
├── tables/                # 表格共享
└── bib/
    └── refs.bib           # 参考文献共享
```

**要点**：
- preamble中的 `packages.tex` 按语言独立（中文版有 ctex，英文版有 babel）
- `macros.tex` 可共享（自定义命令通常与语言无关）
- 图片、表格、参考文献在语言之间共享

## 6. 主线程组装模式

`main.tex` 只做组装，不包含任何实际内容。参考 `references/latex-reference/long-practice-cn.tex` 和 `references/latex-reference/ac-report-cn.tex` 的结构：

```latex
% !TEX program = xelatex
\documentclass[12pt,a4paper]{article}

% === Preamble 组装 ===
\input{preamble/packages}
\input{preamble/macros}

% === 参考文献资源 ===
\addbibresource{bib/refs.bib}

% === 文档元信息 ===
\title{文档标题}
\author{}
\date{}

\begin{document}

% 标题页
\begin{titlepage}
...
\end{titlepage}

\newpage

% 摘要
\begin{abstract}
\input{sections/00_abstract}
\end{abstract}

\newpage

% 关键词
\textbf{关键词：} 关键词1；关键词2；关键词3

% 目录
\tableofcontents
\newpage

% === 正文章节（每节一个 \input） ===
\input{sections/01_intro}
\input{sections/02_background}
\input{sections/03_method}
\input{sections/04_results}
\input{sections/05_conclusion}

% === 附录 ===
\appendix
\input{appendix/appendix_a}

% === 致谢 ===
\section{致谢}
...

% === 参考文献 ===
\printbibliography

\end{document}
```

**组装原则**：
- 每个 `\input{}` 对应一个独立 `.tex` 文件
- chapters 按编号排序，确保 IDE 中按序显示
- `main.tex` 不应超过 ~80 行

## 7. TikZ 图与正文分离策略

> **闸门提示**：TikZ 图必要性考量是 LaTeX 撰写/修改路径中的**强制步骤**（SKILL.md Hard Rule #8）。可得出"不需要"，不可跳过考量。若判定需要，必须提交 GN-004 独立审查。

### 7.0 何时应考虑 TikZ 图

以下场景是 TikZ 图的强候选（但需逐项判定，不可默认全做）：

| 场景 | 图类型 | 判定标准 |
|------|--------|---------|
| 系统架构 / 组件关系 | 框图（nodes + arrows） | 组件 > 3 个且有非平凡交互关系 |
| 数据流 / 流程 / 状态机 | 流程图 / 状态图 | 分支 > 2 条或状态 > 3 个 |
| 多维度对比 / 矩阵 | 示意矩阵图 / 热力图 | 维度 > 3 且表格难以一眼看出模式 |
| 数学关系 / 几何结构 | 示意几何图 / 坐标图 | 空间关系是核心信息，文字描述需多次回读 |
| 时间线 / 阶段演进 | 时序图 / 甘特图 | 阶段 > 4 且存在并行/依赖关系 |
| 层级 / 分类关系 | 树图 / 思维导图 | 层级 > 2 且兄弟节点 > 4 |

**排除条件**（以下场景不加 TikZ 图）：
- 信息密度低，表格/列表已充分表达
- 图仅为装饰，不降低理解门槛
- 数据来自外部工具（用截图更准确）
- 论文篇幅紧张，图会挤占关键论证空间

### 7.1 分离原则
- **正文**：描述图在文档中的位置、大小、标题、标签
- **TikZ 代码**：可内联（简单图）或外置为独立文件（复杂图）

### 7.2 简单图（内联）
在 `sections/` 内直接使用 `tikzpicture` 环境：
```latex
\begin{figure}[H]
\centering
\begin{tikzpicture}
    % 简单图形
    \node[draw, fill=blue!10] at (0,0) {节点};
\end{tikzpicture}
\caption{简单示意图}
\label{fig:simple}
\end{figure}
```

### 7.3 复杂图（外置）
将 TikZ 代码放入 `figures/` 目录下的独立文件，然后在正文中通过 `input` 引入：
```latex
% figures/complex_diagram.tex（无需 preamble，直接 tikzpicture）
\begin{tikzpicture}
    % 复杂绘图代码
\end{tikzpicture}

% sections/03_method.tex（正文引入）
\begin{figure}[H]
\centering
\input{figures/complex_diagram}
\caption{复杂系统架构图}
\label{fig:complex}
\end{figure}
```

### 7.4 TikZ 颜色定义
推荐在 preamble 的 macros 中定义全局色板：
```latex
% preamble/macros.tex
\definecolor{primary}{HTML}{1A5276}    % 深蓝主色
\definecolor{accent}{HTML}{16A085}     % 青绿强调
\definecolor{graybase}{HTML}{2C3E50}   % 深灰正文
\definecolor{graylight}{HTML}{BDC3C7}  % 浅灰辅助
```

### 7.5 图例位置约束（硬规则 #9）

> **原则**：PGFPlots / TikZ 图表的图例必须位于绘图区外侧，禁止图例覆盖图表正文内容。

**正确模式**（图例外侧，使用 `legend pos=outer ...`）：

```latex
\begin{tikzpicture}
\begin{axis}[
    xlabel={X 轴},
    ylabel={Y 轴},
    legend pos=outer north east,  % 图例在坐标轴右上角外侧
]
\addplot coordinates {(0,0) (1,1) (2,2)};
\addlegendentry{系列 A}
\addplot coordinates {(0,2) (1,1) (2,0)};
\addlegendentry{系列 B}
\end{axis}
\end{tikzpicture}
```

**正确模式**（图例外侧，使用 `legend style={at={...}}` 手动定位）：

```latex
\begin{tikzpicture}
\begin{axis}[
    xlabel={X 轴},
    ylabel={Y 轴},
    legend style={at={(0.5,-0.15)}, anchor=north},  % 图例在坐标轴下方外侧
]
\addplot coordinates {(0,0) (1,1) (2,2)};
\addlegendentry{系列 A}
\end{axis}
\end{tikzpicture}
```

**错误模式**（图例在绘图区内，可能覆盖数据/文字）：
```latex
% ✗ 错误：legend pos=north east（默认内侧）
\begin{axis}[legend pos=north east]
% ✗ 错误：legend style 定位在坐标轴范围内
\begin{axis}[legend style={at={(0.95,0.95)}, anchor=north east}]
```

**`legend pos` 合法外侧值**：
- `outer north east`, `outer north west`
- `outer south east`, `outer south west`

**格式校验脚本覆盖**：TEX017 静态校验所有 TikZ 图的图例是否声明了外部定位。未声明外部定位的 `\legend` / `\addlegendentry` 将触发 warning。

**TikZ 文字重叠深度检测**：TEX016 通过 `standalone` 编译 + `pdftotext -bbox` 提取每个字符的包围盒，逐对检查矩形区域是否相交。若发现重叠（常由节点定位不当、`\node` 坐标冲突、legend 覆盖曲线引起），将报告为 error 并列出重叠的文字对及其坐标位置。

## 8. 参考文献管理

### 8.1 配置方式
使用 `biblatex` + `biber` 后端（推荐，中英兼容）：

```latex
% preamble/packages.tex
% 中文版本（GB/T 7714-2015 国标格式）
\usepackage[style=gb7714-2015,backend=biber,sorting=none]{biblatex}

% 英文版本（APA / IEEE 等国际格式）
\usepackage[style=apa,backend=biber]{biblatex}
```

### 8.2 bib 文件示例
```bibtex
@article{example2024,
  author  = {Author, First and Author, Second},
  title   = {An Example Article},
  journal = {Journal of Examples},
  year    = {2024},
  volume  = {1},
  number  = {1},
  pages   = {1--10},
  doi     = {10.1234/example.2024}
}
```

### 8.3 编译链
xelatex 环境下完整编译链：
```bash
xelatex main.tex     # 第一次编译（生成 .aux）
biber main            # 处理参考文献（生成 .bbl）
xelatex main.tex     # 第二次编译（写入引用）
xelatex main.tex     # 第三次编译（交叉引用稳定）
```

## 9. Preamble 组织顺序

参考 `references/latex-reference/main_cn.tex` 的 preamble 结构，按以下严格顺序组织：

| 顺序 | 类别 | 典型宏包 | 说明 |
|------|------|---------|------|
| 1 | 基础必要包 | `fontspec` | 字体引擎，必须最先加载 |
| 2 | 语言支持 | `babel`, `ctex` | 多语言支持，在字体引擎之后 |
| 3 | 底层支持 | `expl3` | LaTeX3 编程层 |
| 4 | 数学支持 | `amsmath`, `amssymb`, `amsthm`, `mathtools`, `bm` | 数学公式与定理环境 |
| 5 | 表格与浮动体 | `array`, `booktabs`, `tabularx`, `multirow`, `float`, `wrapfig` | 表格排版与浮动体控制 |
| 6 | 图形与颜色 | `graphicx`, `xcolor`, `tikz` | 图片插入与颜色管理 |
| 7 | 超链接与参考文献 | `hyperref`, `biblatex` | hyperref 应最后加载（少数例外） |
| 8 | 文档结构增强 | `titlesec`, `titling`, `enumitem` | 标题/列表格式定制 |
| 9 | 代码与工具 | `cleveref`, `makeidx`, `verbatim`, `ulem` | 交叉引用/索引/代码 |
| 10 | 修复配置 | 自定义命令 + 字体设置 | 冲突修复、宏定义、颜色定义 |

**关键加载顺序约束**：
- `fontspec` > `babel` > `ctex`（字体引擎必须在最前）
- `hyperref` 通常在最后（除 `cleveref` 需在 hyperref 之后）
- `cleveref` 必须在所有宏包之后加载
- 字体命令（`\setmainfont` 等）必须在 `ctex` 之后

## 10. 交叉引用

| 主题 | 详细文档 |
|------|---------|
| 常见错误与修复 | [latex-faq.md](latex-faq.md) |
| 能力到参考的映射 | [latex-capability-map.md](latex-capability-map.md) |
| 中文范例 | [../examples/latex_min_cn/](../examples/latex_min_cn/) |
| 英文范例 | [../examples/latex_min_en/](../examples/latex_min_en/) |
| 参考本体 1: 早期tex参考 | `references/latex-reference/main_cn.tex` |
| 参考本体 2: 长程实践 | `references/latex-reference/long-practice-cn.tex` |
| 参考本体 3: AC技术报告 | `references/latex-reference/ac-report-cn.tex` |
