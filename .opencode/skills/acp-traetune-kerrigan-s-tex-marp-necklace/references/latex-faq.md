# LaTeX 常见问题文档

> 适用范围：`acp-traetune-kerrigan-s-tex-marp-necklace` skill 的 LaTeX 路线。
> 本文档按问题编号覆盖 LaTeX 排版中最常见的 10 类问题，每项包含症状描述、根因分析、修复步骤和代码示例。

---

## FAQ-001: 导言错误（宏包冲突、加载顺序、缺失宏包）

### 症状描述
- 编译时报 `Option clash for package xxx`
- 出现 `Command already defined` 错误
- 编译通过但某些功能不生效（如中文不显示、超链接无效）
- 加载顺序引发的静默错误（表格线消失、字体回退到默认）

### 根因分析
LaTeX 宏包之间存在严格的加载顺序依赖。最常见的冲突模式：
1. **fontspec 加载顺序错误**：必须在 `babel` 和 `ctex` 之前加载
2. **hyperref 位置错误**：应尽量靠后加载（仅 `cleveref` 在其后）
3. **宏包被重复加载**：文档类和某些宏包可能默认加载同名包
4. **ctex 与 babel 冲突**：两者争夺语言定义

### 修复步骤
1. 确认 preamble 按推荐顺序排列（参见 [latex-guide.md §9](latex-guide.md#9-preamble-组织顺序)）
2. 将 `fontspec` 移至最前
3. 将 `hyperref` 移至倒数第二（`cleveref` 最后）
4. 用 `\PassOptionsToPackage` 在加载前传递参数以避免选项冲突

### 代码示例
**错误顺序**：
```latex
\usepackage[UTF8]{ctex}
\usepackage{fontspec}          # 错误：ctex 已隐式加载 fontspec
\usepackage{amsmath}
\usepackage{hyperref}
\usepackage{cleveref}
```

**正确顺序**：
```latex
\usepackage{fontspec}          # 1. 字体引擎最前
\usepackage[english]{babel}
\usepackage[UTF8,space=auto]{ctex}  # 2. 语言支持
\usepackage{amsmath,amssymb}   # 3. 数学
\usepackage{booktabs,tabularx} # 4. 表格
\usepackage{graphicx,xcolor}   # 5. 图形
\usepackage{hyperref}          # 6. 超链接（倒数第二）
\usepackage{cleveref}          # 7. 最后加载
```

**ctex + babel 冲突修复**（参见 `references/latex-reference/main_cn.tex` L67-69）：
```latex
\usepackage[russian,english]{babel}
\usepackage[UTF8,space=auto]{ctex}
% ... 其他宏包 ...
% 修复配置（放在所有宏包之后）：
\babelprovide[import, main]{english}
\ctexset{autoindent=2}
```

### 相关参考
- `references/latex-reference/main_cn.tex` L4-45: 完整 preamble 顺序
- [latex-guide.md §9](latex-guide.md#9-preamble-组织顺序)

---

## FAQ-002: 图片不居中（bounding box / Overfull 引起的假性偏移 vs. 真正不居中）

### 症状描述
- 图片"看起来"偏右，但 `\centering` 已显式写出
- 编译警告中出现 `Overfull \hbox`
- 编译日志中 `width=0.9\textwidth` 的图仍然超宽

### 根因分析
两类不同问题常被混淆：

**A. 假性不居中（bounding box 问题）**：
- 图片文件自身的 bounding box 包含右侧多余空白
- `\includegraphics` 的宽度按 bounding box 计算，导致视觉上的有效内容偏左
- 本质：LaTeX 已正确居中整个盒子，但盒子内部有不可见的空白

**B. 真实不居中（Overfull 引起）**：
- 图片宽度 + 浮动体的缩进/边距 > `\textwidth`
- 编译警告 `Overfull \hbox` 且超出部分向右溢出
- 即使 `\centering` 生效，图片仍偏右

### 修复步骤

**步骤 1**：编译并检查 `.log` 文件中是否有 `Overfull \hbox` 警告。

**步骤 2**：若存在 Overfull：
```latex
% 减小图片宽度
\includegraphics[width=0.85\textwidth]{figure.png}  % 从 0.9 降到 0.85

% 或在 figure 内加 \hspace 补偿
\begin{figure}[H]
\centering
\hspace*{-0.05\textwidth}%
\includegraphics[width=0.9\textwidth]{figure.png}
\caption{...}
\end{figure}
```

**步骤 3**：若无 Overfull 但视觉上不居中：
检查图片文件本身的空白裁剪。使用 `trim` 选项临时修复：
```latex
\includegraphics[width=0.9\textwidth, trim={2cm 0 0 0}, clip]{figure.png}
```

### 代码示例
**标准居中模式**（参见 `references/latex-reference/main_cn.tex` L281-286）：
```latex
\begin{figure}[H]
\centering
\includegraphics[width=0.9\textwidth]{四象限重构图.png}
\caption{GPQA vs HLE 内部占比构图 (含基准)}
\label{fig:quadrant-chart}
\end{figure}
```

### 相关参考
- `references/latex-reference/main_cn.tex` L281-286, L364-368, L790-794
- [latex-guide.md §6](latex-guide.md#6-主线程组装模式)

---

## FAQ-003: 图片文字重叠

### 症状描述
- 浮动体与上下文文字发生覆盖/重叠
- 图后的段落文字直接紧贴图底
- 标题与正文间距不一致

### 根因分析
1. **`\vspace` 不足**：浮动体前后的垂直间距未显式控制
2. **浮动体摆放冲突**：多个浮动体连续出现时 LaTeX 的浮动算法可能将后图推到前图上方
3. **`[H]` 使用不当**：`[H]` 强制锚定但未保留上下呼吸空间

### 修复步骤

**方案 1**：增加浮动体前后的间距
```latex
\vspace{0.5cm}  % 浮动体前增加间距
\begin{figure}[H]
\centering
\includegraphics[width=0.8\textwidth]{chart.png}
\caption{图表标题}
\label{fig:chart}
\end{figure}
\vspace{0.5cm}  % 浮动体后增加间距
```

**方案 2**：使用 `\intextsep` 调整全局浮动体间距
```latex
\setlength{\intextsep}{12pt plus 2pt minus 2pt}  % 默认为 12pt
```

**方案 3**：对于图文混排，使用 `wrapfig` 但需控制提前量
```latex
\begin{wrapfigure}{r}{0.4\textwidth}
\vspace{-0.5cm}  % 微调垂直对齐
\centering
\includegraphics[width=0.38\textwidth]{small.png}
\caption{侧边图}
\end{wrapfigure}
```

### 代码示例
**典型修复**（连续浮动体之间留呼吸空间）：
```latex
\section{实验结果}

% 第一张图
\begin{figure}[H]
\centering
\includegraphics[width=0.8\textwidth]{result_a.png}
\caption{实验结果 A}
\label{fig:result_a}
\end{figure}

\vspace{0.3cm}  % 关键：防止两张图紧贴

% 第二张图
\begin{figure}[H]
\centering
\includegraphics[width=0.8\textwidth]{result_b.png}
\caption{实验结果 B}
\label{fig:result_b}
\end{figure}

\vspace{0.5cm}  % 关键：防止图与正文重叠
以下是对实验结果的详细分析...
```

### 相关参考
- `references/latex-reference/main_cn.tex` L165-180: 连续表格的间距处理

---

## FAQ-004: 表格横向溢出

### 症状描述
- 表格超出页面右边界
- Overfull \hbox 警告
- 部分列内容被截断或与相邻列重叠

### 根因分析
1. **列宽为固定值**（`p{3cm}`）而实际内容超出
2. **总列宽之和 > `\textwidth`**
3. **未使用自适应列宽**（应使用 `tabularx` 的 `X` 列类型）
4. **列数过多**（>6 列时即使使用 `tabularx` 也可能溢出）

### 修复步骤

**方案 1**：使用 `tabularx` + `X` 列自动分配宽度
```latex
\begin{table}[H]
\centering
\caption{自适应列表格}
\label{tab:adaptive}
\begin{tabularx}{\textwidth}{l X X X}  % X 列自动分配剩余宽度
\toprule
\textbf{ID} & \textbf{列1} & \textbf{列2} & \textbf{列3} \\
\midrule
1 & 内容 & 内容 & 内容 \\
\bottomrule
\end{tabularx}
\end{table}
```

**方案 2**：表头缩写 + 表注展开
```latex
\begin{table}[H]
\centering
\caption{含缩写的表格}
\label{tab:abbrev}
\begin{tabularx}{\textwidth}{l X X}
\toprule
\textbf{缩写} & \textbf{全称} & \textbf{描述} \\
\midrule
MF & Mean Field & 平均场近似 \\
GCE & Grand Canonical Ensemble & 巨正则系综 \\
\bottomrule
\end{tabularx}
\end{table}
```

**方案 3**：极端情况下使用 `adjustbox` 缩放
```latex
\usepackage{adjustbox}
% ...
\begin{table}[H]
\centering
\begin{adjustbox}{width=\textwidth,totalheight=\textheight,keepaspectratio}
\begin{tabular}{lcccccccc}
% ... 超宽表格
\end{tabular}
\end{adjustbox}
\end{table}
```

### 代码示例
**参考 `references/latex-reference/main_cn.tex` 的表格模式**（L169-180, L214-229）：
```latex
\begin{table}[H]
\centering
\caption{数据集质量审计}
\label{tab:dataset-quality}
\begin{tabularx}{0.8\textwidth}{Xccc}  % 总宽 0.8\textwidth，X 列占剩余
\toprule
\textbf{维度指标} & \textbf{GPQA} & \textbf{HLE} & \textbf{总体} \\
\midrule
总题目数 & 198 & 100 & 298 \\
数学题比例 & 46.0\% & 63.0\% & 51.7\% \\
\bottomrule
\end{tabularx}
\end{table}
```

### 相关参考
- `references/latex-reference/main_cn.tex` L165-278: 完整表格示例集
- [latex-guide.md §9](latex-guide.md#9-preamble-组织顺序) 表格宏包部分

---

## FAQ-005: 表格过长（跨页处理）

### 症状描述
- 表格超过一页，后续内容丢失
- 表格底部被截断
- 需要手动拆分表格

### 根因分析
`table` + `tabular` 环境是单页浮动体，不支持自动跨页。超过一页的表格需要使用专门的跨页表格环境。

### 修复步骤

**方案 1**：`longtable` 宏包（标准方案）
```latex
\usepackage{longtable}

% 使用 longtable 替代 table+tabular
\begin{longtable}{lccc}
\caption{跨页长表示例 \label{tab:long}} \\
\toprule
\textbf{列1} & \textbf{列2} & \textbf{列3} & \textbf{列4} \\
\midrule
\endfirsthead   % 首页表头

\caption{跨页长表（续）} \\
\toprule
\textbf{列1} & \textbf{列2} & \textbf{列3} & \textbf{列4} \\
\midrule
\endhead        % 续页表头

\midrule
\multicolumn{4}{r}{续下页}
\endfoot       % 续页表尾

\bottomrule
\endlastfoot   % 末页表尾

% 数据行
Data & Data & Data & Data \\
Data & Data & Data & Data \\
% ... 任意多行 ...
\end{longtable}
```

**方案 2**：`supertabular` 宏包（更简单但功能较少）
```latex
\usepackage{supertabular}

\tablecaption{简单跨页表}
\tablehead{\toprule \textbf{A} & \textbf{B} \\ \midrule}
\tabletail{\bottomrule}
\begin{supertabular}{cc}
1 & 2 \\
3 & 4 \\
% ... 任意多行 ...
\end{supertabular}
```

### 代码示例
```latex
\usepackage{longtable,booktabs}

\begin{longtable}{p{2cm} p{5cm} p{3cm}}
\caption{实验结果汇总}\\
\toprule
\textbf{实验编号} & \textbf{配置描述} & \textbf{结果} \\
\midrule
\endfirsthead

\caption{实验结果汇总（续）}\\
\toprule
\textbf{实验编号} & \textbf{配置描述} & \textbf{结果} \\
\midrule
\endhead

\bottomrule
\endlastfoot

E001 & 基础基线配置 & 0.852 \\
E002 & 增强特征工程 & 0.891 \\
% ... 更多行 ...
\end{longtable}
```

### 相关参考
- LaTeX Wikibook: [longtable 文档](https://en.wikibooks.org/wiki/LaTeX/Tables#Tables_across_pages)

---

## FAQ-006: `[H]` 漂移（float 宏包 + [H] 的正确配置）

### 症状描述
- `\begin{figure}[H]` 编译报错 `Unknown float option 'H'`
- 标记了 `[H]` 的图片仍然浮动到其他位置
- 图片跑到了章节标题之前

### 根因分析
`[H]` 选项由 `float` 宏包提供，不是 LaTeX 原生选项。根因只有两种：
1. **未加载 `float` 宏包**
2. **`float` 与 `[H]` 被其他宏包覆盖**

### 修复步骤
1. 确保 `\usepackage{float}` 存在于 preamble
2. 确认 `float` 在 `hyperref` 之前加载
3. 使用 `\FloatBarrier` 在关键位置强制输出所有浮动体

### 代码示例
**最小完整配置**：
```latex
\documentclass[12pt,a4paper]{article}
\usepackage{float}          # 提供 [H] 选项
\usepackage{graphicx}       # 图片支持
% ...
\begin{document}
% ...

\begin{figure}[H]           # H = HERE（强制在此处）
\centering
\includegraphics[width=0.8\textwidth]{image.png}
\caption{精确定位图片}
\label{fig:pinned}
\end{figure}

% 使用 \FloatBarrier 防止后续浮动体越过此点
\FloatBarrier
```

**全局浮动体默认位置修复**（参见 `references/latex-reference/main_cn.tex` L82-98）：
```latex
\usepackage{etoolbox}
\makeatletter
\newcommand{\fixtablefloats}{%
  \def\fps@table{htbp}%
  \def\ftype@table{1}%
  \floatplacement{table}{htbp}%
}
\AtBeginDocument{%
  \ifdefstring{\languagename}{english}{\fixtablefloats}{}%
  \appto\english{\fixtablefloats}%
}
\makeatother
```

### 相关参考
- `references/latex-reference/main_cn.tex` L22, L82-98: float 宏包引入与浮动修复配置
- [latex-guide.md §9](latex-guide.md#9-preamble-组织顺序)

---

## FAQ-007: 长表拆分（跨页长表的正确处理）

### 症状描述
- 表太长需要拆分，但 `longtable` 分页位置不理想
- 表头在跨页时丢失
- `longtable` 与 `table` 环境冲突

### 根因分析
`longtable` 是独立于 `table` 浮动体机制的环境，有自己的分页算法。分页不理想通常由以下原因导致：
1. 未设置 `\endfirsthead` / `\endhead` 导致表头丢失
2. 行高过大导致分页点不自然
3. `longtable` 与 `\caption` 的交互方式不同于 `table`

### 修复步骤

**步骤 1**：正确设置分页表头和表尾
```latex
\begin{longtable}{p{2cm} p{6cm} p{2cm}}

% === 首页表头 ===
\caption{完整标题 \label{tab:split}}\\
\toprule
\textbf{列1} & \textbf{列2} & \textbf{列3} \\
\midrule
\endfirsthead

% === 续页表头 ===
\caption{完整标题（续）}\\
\toprule
\textbf{列1} & \textbf{列2} & \textbf{列3} \\
\midrule
\endhead

% === 每页表尾（续下页提示） ===
\midrule
\multicolumn{3}{r}{\footnotesize 续下页} \\
\endfoot

% === 最后一页表尾 ===
\bottomrule
\endlastfoot

% === 数据 ===
row1 & content & value \\
row2 & content & value \\
% ...
\end{longtable}
```

**步骤 2**：手动控制分页点
使用 `\\*` 禁止在某行后分页，或使用 `\pagebreak` 强制分页：
```latex
row3 & critical & 0.95 \\*   % 禁止在此处分页
row4 & normal  & 0.87 \\
\pagebreak                      % 强制在此处分页
row5 & another & 0.73 \\
```

### 代码示例
```latex
\usepackage{longtable,booktabs}

\begin{longtable}{p{2.5cm} p{5cm} p{2.5cm}}
\caption{实验参数配置与对应结果}\\
\toprule
\textbf{参数组} & \textbf{配置详情} & \textbf{评估指标} \\
\midrule
\endfirsthead

\caption{实验参数（续）}\\
\toprule
\textbf{参数组} & \textbf{配置详情} & \textbf{评估指标} \\
\midrule
\endhead

\midrule
\multicolumn{3}{r}{\footnotesize 续下页}
\endfoot

\bottomrule
\endlastfoot

A-1 & 学习率 0.001，批次 32 & 0.923 \\
A-2 & 学习率 0.0005，批次 64 & 0.918 \\
% ...
\end{longtable}
```

### 相关参考
- FAQ-005: 表格过长（`longtable` vs `supertabular`）
- LaTeX 官方文档: `texdoc longtable`

---

## FAQ-011: TikZ 图例覆盖图表内容

### 症状描述
- 图例（legend）出现在绘图区内部，与曲线、数据点或轴标签重叠
- 多系列图表中图例项覆盖了关键数据区域
- 编译无报错，但视觉上信息被遮挡

### 根因分析
PGFPlots 的 `legend pos` 默认为 `north east`（绘图区内侧右上角）。当数据点也分布在右上角时，图例会覆盖数据。此外：
1. 手动 `legend style={at={(0.95,0.95)}}` 若未验证坐标是否在绘图区外，同样导致内侧覆盖
2. 多个 `\addlegendentry` 叠加时图例框扩大，覆盖范围增加
3. `\legend{...}` 在 axis 环境内默认为内侧

### 修复步骤

**步骤 1**：将 `legend pos` 改为外侧值
```latex
\begin{axis}[
    legend pos=outer north east,  % 从 north east 改为 outer north east
]
```

**步骤 2**：或使用 `legend style={at={...}}` 手动定位至坐标轴下方
```latex
\begin{axis}[
    legend style={
        at={(0.5,-0.15)},    % 在坐标轴下方 0.15 单位
        anchor=north,         % 图例以顶部锚定
        draw=none,            % 可选：无边框
    },
]
```

**步骤 3**：对于多系列图表，考虑使用 `legend columns` 水平排列以减少高度
```latex
\begin{axis}[
    legend pos=outer north east,
    legend columns=2,  % 两列水平排列
]
```

### 代码示例
**错误模式**（图例在绘图区内）：
```latex
\begin{tikzpicture}
\begin{axis}[
    xlabel={温度 (K)},
    ylabel={压力 (Pa)},
    legend pos=north east,  % ✗ 内侧，可能覆盖数据
]
\addplot[blue] coordinates {(0,0) (100,50) (200,200)};
\addlegendentry{实验数据}
\addplot[red] coordinates {(0,0) (100,60) (200,210)};
\addlegendentry{理论预测}
\end{axis}
\end{tikzpicture}
```

**正确模式**（图例在绘图区外）：
```latex
\begin{tikzpicture}
\begin{axis}[
    xlabel={温度 (K)},
    ylabel={压力 (Pa)},
    legend pos=outer north east,  % ✓ 外侧
    legend cell align={left},
]
\addplot[blue] coordinates {(0,0) (100,50) (200,200)};
\addlegendentry{实验数据}
\addplot[red] coordinates {(0,0) (100,60) (200,210)};
\addlegendentry{理论预测}
\end{axis}
\end{tikzpicture}
```

### 格式校验覆盖
- **TEX017**：静态检查所有 TikZ 图的 `\legend` / `\addlegendentry` 是否声明外部定位
- **TEX016**：通过 standalone 编译 + pdftotext -bbox 检测实际文字重叠（error 级阻断）

### 相关参考
- [latex-guide.md §7.5](latex-guide.md#75-图例位置约束) 图例位置约束
- PGFPlots 手册: `texdoc pgfplots` §4.9.5 Legend

---

## FAQ-008: Overfull/Underfull 信号（log 解读、修复策略）

### 症状描述
- 编译日志出现 `Overfull \hbox (XXpt too wide)`
- 编译日志出现 `Underfull \hbox (badness 10000)`
- 页边距不一致
- 某些行间距异常大

### 根因分析

| 信号 | 含义 | 常见原因 |
|------|------|---------|
| `Overfull \hbox` | 行/盒子内容超出边界 | 图片过宽、长单词无法断词、表格列宽不足 |
| `Underfull \hbox` | 行内容过少，被过度拉伸 | 短段落最后一行的松散单词、`\newline` 后无内容 |
| `Overfull \vbox` | 页面内容超出高度 | 浮动体过高、`[H]` 导致内容无法分页 |
| `Underfull \vbox` | 页面内容不足 | 章节结尾空白过大 |

### 修复步骤

**Overfull \hbox 修复策略**（优先级从高到低）：
1. 缩小内容：`width=0.85\textwidth`（图片）、减少列宽（表格）
2. 允许断词：`\hyphenation{com-pu-ta-tion-al-ly}` 或 `\usepackage{hyphenat}`
3. 手动换行：在不自然断词处插入 `\-`
4. 使用 `microtype` 宏包微调字符间距

**Underfull \hbox 修复策略**：
1. 通常可忽略（日志中 `badness` 值 < 2000 可接受）
2. 在短段落最后使用 `\looseness=-1` 尝试减少行数
3. 使用 `\emergencystretch` 增加紧急拉伸量

### 代码示例
**解读 log 输出**：
```
Overfull \hbox (15.3pt too wide) in paragraph at lines 120--125
[]\OT1/cmr/m/n/12 This-is-a-very-long-unbreakable-technical-term-tha
```
上述表示：第120-125行间的段落中，某行超出15.3pt。超出的内容是一个长技术术语。

**修复：允许正确断词**：
```latex
\hyphenation{tech-ni-cal un-break-able}
```

**修复：使用 `microtype` 微调**：
```latex
\usepackage{microtype}  % 自动微调字符间距和突出
```

**紧急拉伸（临时方案）**：
```latex
\begin{sloppypar}
包含长URL或代码的段落...
\end{sloppypar}
% 或全局设置
\sloppy  % 降低断行的严格程度（但可能降低排版质量）
```

### 相关参考
- `references/latex-reference/main_cn.tex` L67-69: ctex 缩进修复
- The TeXbook (Knuth, 1984) 第 6 章

---

## FAQ-009: 数学公式间距异常

### 症状描述
- 公式与周围文字间距不均
- 行内公式 `$...$` 导致行距变大
- 多行公式环境中各列间距不对称
- `\left(...\right)` 产生过大括号

### 根因分析
1. **行内公式过高**：`\frac`、`\sum` 等大型符号在行内模式下增加行高
2. **align 环境列间距**：默认对齐列间距 `\minalignsep` 过小/过大
3. **`\left...\right` 过度扩张**：自动定界符可能比实际内容高出很多
4. **手动间距命令滥用**：过度使用 `\,` `\:` `\;` `\!` 导致间距不自然

### 修复步骤

**问题 1**：行内公式过高 → 使用 `\displaystyle` 或改为行间公式
```latex
% 避免
文本中的 $\frac{a}{b}$ 导致行距变化

% 改为
文本中的 $a/b$ 或
\[ \frac{a}{b} \] 独立行间公式
```

**问题 2**：align 列间距
```latex
% 调整对齐列间距
\setlength{\minalignsep}{10pt}  % 全局设置

% 或单次调整
\begin{alignat}{2}
x &= a + b  &\qquad  y &= c + d \\
u &= e + f  &\qquad  v &= g + h
\end{alignat}
```

**问题 3**：`\left...\right` 过大 → 手动指定尺寸
```latex
% 避免
\[ \left( \sum_{i=1}^{n} x_i \right) \]

% 改为手动尺寸
\[ \biggl( \sum_{i=1}^{n} x_i \biggr) \]

% 或使用 \bigl / \bigr / \Bigl / \Bigr / \biggl / \biggr
\[ \Bigl( a + b \Bigr) \bigl[ c + d \bigr] \]
```

**问题 4**：数学模式中的文字
```latex
% 错误
\[ R_{total} = R_1 + R_2 \quad where \quad R_1 > 0 \]

% 正确：使用 \text{} 包裹文字
\[ R_{\text{total}} = R_1 + R_2 \quad \text{其中} \quad R_1 > 0 \]
```

### 代码示例
**参考 `references/latex-reference/main_cn.tex` L61-65 的数学宏定义**：
```latex
% 简洁的绝对值命令
\newcommand{\abs}[1]{\left|#1\right|}

% 微分算子（正确间距）
\newcommand{\dd}{\mathop{}\!\mathrm{d}}

% 使用
\[ \int_a^b f(x) \dd x \]  % 积分中的 d 符号获得正确间距
\[ \abs{\frac{a}{b}} \]    % 优雅的绝对值
```

### 相关参考
- `references/latex-reference/main_cn.tex` L13-16, L61-65: 数学宏包与自定义命令
- [latex-guide.md §9](latex-guide.md#9-preamble-组织顺序) 数学部分

---

## FAQ-010: 参考文献编译链

### 症状描述
- 引用显示为 `[?]` 或粗体引用键名
- 参考文献列表为空
- 修改 bib 文件后引用不更新
- `biber` 报错但信息不清

### 根因分析
LaTeX + biblatex + biber 的完整编译需要4步（至少3步）：
1. `xelatex main.tex` → 写入引用请求到 `.aux`
2. `biber main` → 读取 `.bcf`，匹配 `.bib`，生成 `.bbl`
3. `xelatex main.tex` → 将引用写入 `.pdf`
4. `xelatex main.tex` → 稳定交叉引用（可选但推荐）

跳过任一步骤都会导致引用解析失败。

### 修复步骤

**完整的编译链**（推荐脚本化）：
```bash
# Windows PowerShell
xelatex -interaction=nonstopmode main.tex
biber main
xelatex -interaction=nonstopmode main.tex
xelatex -interaction=nonstopmode main.tex
```

**使用 latexmk 自动化**（推荐）：
```bash
latexmk -xelatex -silent main.tex
```
前提是项目根目录有 `.latexmkrc`：
```perl
$pdflatex = 'xelatex -interaction=nonstopmode';
$bibtex = 'biber %O %B';
$pdf_mode = 1;
```

**biber 常见报错排查**：
| 报错 | 原因 | 修复 |
|------|------|------|
| `WARN - I didn't find a database entry for 'KEY'` | bib 中缺少该条目 | 检查 bib 文件中的 citekey |
| `ERROR - BibTeX subsystem ...` | bib 文件中语法错误 | 检查未闭合的 `{` 或缺失的 `,` |
| `FATAL - Cannot find control file 'main.bcf'` | 未先运行 xelatex | 先运行 `xelatex main.tex` |
| `WARN - Entry ... has no 'year' field` | 参考文献条目缺少必填字段 | 补充 `year` 字段 |

### 代码示例
**preamble 中的 biblatex 配置**：
```latex
% 中文（GB/T 7714-2015）
\usepackage[style=gb7714-2015,backend=biber,sorting=none]{biblatex}
\addbibresource{bib/refs.bib}

% 英文（APA）
\usepackage[style=apa,backend=biber]{biblatex}
\addbibresource{bib/refs.bib}

% 在文档末尾打印参考文献
\printbibliography
```

**bib 文件最小示例**：
```bibtex
@article{key2024,
  author  = {Author, A.},
  title   = {Article Title},
  journal = {Journal Name},
  year    = {2024},
  volume  = {1},
  pages   = {1--10},
}
```

### 相关参考
- `references/latex-reference/main_cn.tex` L33, L59, L1170: biblatex 引入与使用
- [latex-guide.md §8](latex-guide.md#8-参考文献管理)
- `biblatex` 官方文档: `texdoc biblatex`
