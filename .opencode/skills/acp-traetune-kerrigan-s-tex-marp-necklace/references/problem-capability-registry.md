# 常见问题总表与能力承接设计

> 用途：将 LaTeX 与 Marp 两侧所有常见问题收束为单一可索引的能力入口。当 skill 的格式问题处理路径（路径 C / 路径 G）触发时，本文件是第一查找点。
>
> 关联文档：`latex-faq.md`、`latex-capability-map.md`、`marp-faq.md`、`marp-capability-map.md`。

---

## 快速查找索引

按症状关键词 → 锚定到具体条目编号：

| 症状关键词 | LaTeX 条目 | Marp 条目 |
|-----------|-----------|----------|
| 编译报错 / 不通过 / 冲突 | LTX-01（导言错误）、LTX-11（宏包冲突） | — |
| 图片不居中 / 偏左 / 偏右 | LTX-02（图文视觉偏移）、LTX-12（图片 width 缺失） | MP-04（图片不居中） |
| 图片空白 / 不显示 / 占位符 | — | MP-01（图片路径错误） |
| 图片文字重叠 / 紧贴 | LTX-03（图片文字重叠） | — |
| 表格溢出 / 超宽 / 右边截断 | LTX-04（表格横向溢出） | MP-05（表格溢出与不居中） |
| 表格过长 / 跨页 | LTX-05（表格过长）、LTX-07（长表拆分） | — |
| 浮动体漂移 / 图跑到别处 | LTX-06（[H] 漂移） | — |
| Overfull / Underfull / 编译警告 | LTX-08（Overfull/Underfull） | — |
| 公式间距不对 / 行距变化 | LTX-09（数学公式间距） | — |
| 引用 [?] / 参考文献空 | LTX-10（参考文献编译链） | — |
| 文档编译后不完整 / 截断 | LTX-13（\end{document}缺失）、LTX-14（\input路径不可解析） | — |
| 内容截断 / 底部被切 | — | MP-02（内容密度过高）、MP-03（文字溢出） |
| 分页错误 / 水平线 / 空白页 | — | MP-06（分页异常）、MP-09（分隔符纪律）、MP-10（EOF newline） |
| 样式不生效 / 不识别为幻灯片 | — | MP-07（Front Matter 缺失） |
| 颜色刺眼 / 对比度差 | — | MP-08（配色不协调） |
| 不同模式溢出表现不一致 | — | MP-11（布局模式分歧） |
| TikZ 文字重叠 / 节点打架 | LTX-15（TikZ 文字重叠） | — |
| 图例覆盖图表内容 | LTX-16（图例在图表内侧） | — |

---

## 严重度分布

| 严重度 | LaTeX 条目数 | Marp 条目数 | 总计 |
|--------|------------|-----------|------|
| **阻断** | 3 | 7 | 10 |
| **警告** | 12 | 3 | 15 |
| **参考** | 2 | 1 | 3 |
| **合计** | 17 | 11 | 28 |

---

## 用户对齐需求分布

| 对齐类型 | LaTeX 条目 | Marp 条目 |
|---------|-----------|----------|
| **是**（必须 AskUserQuestion） | — | MP-02（内容密度过高）、MP-03（文字溢出）中的拆页/删减决策 |
| **条件性**（特定子场景触发） | LTX-02（bounding box 裁剪决策）、LTX-08（判断是否可忽略）、LTX-06（替换浮动策略） | MP-05（减列/拆表决策）、MP-08（配色选型）、MP-11（布局切换） |
| **否**（纯机械修复，不涉及内容决策） | LTX-01、LTX-03、LTX-04、LTX-05、LTX-07、LTX-09、LTX-10、LTX-11、LTX-12、LTX-13、LTX-14 | MP-01、MP-04、MP-06、MP-07、MP-09、MP-10 |

---

## LaTeX 问题登记

### [LaTeX] LTX-01：导言错误（宏包冲突、加载顺序、缺失宏包）

- **症状**：编译报 `Option clash` / `Command already defined`；编译通过但中文不显示、超链接无效、表格线消失
- **第一参考（过去实践）**：
  - `references/latex-reference/main_cn.tex` L4-45（完整 50+ 宏包 preamble 顺序）
  - `references/latex-reference/main_cn.tex` L67-69（ctex + babel 冲突修复）
  - `references/latex-reference/main_cn.tex` L76-80（hyperref 冲突修复）
- **skill 文档**：`references/latex-faq.md` FAQ-001（导言错误——症状、根因、修复步骤、正确顺序代码示例）；`references/latex-guide.md` §9（preamble 十段组织顺序表）
- **范例/脚本**：
  - `examples/latex_min_cn/preamble/packages.tex`（最小必要宏包列表）
  - `scripts/format_guard.py`：TEX001（缺少推荐宏包）、TEX002（hyperref 不是最后加载）、TEX003（ctex 与 fontspec 冲突检测）
- **严重度**：警告
- **用户对齐**：否（纯机械性宏包检查，不涉及内容决策）

---

### [LaTeX] LTX-02：图不居中 / 视觉偏移（bounding box 假性偏移 vs. Overfull 真实偏移）

- **症状**：图片「看起来」偏右但有 `\centering`；编译日志 `Overfull \hbox`；`width=0.9\textwidth` 的图仍超宽
- **第一参考（过去实践）**：
  - `references/latex-reference/main_cn.tex` L281-286（标准 `[H]` + `\centering` + `\includegraphics[width=0.9\textwidth]` 模式）
  - `references/latex-reference/main_cn.tex` L364-368（`width=0.8\textwidth` 变体）
  - `references/latex-reference/main_cn.tex` L790-794（含 caption 和 label 的标准模式）
- **skill 文档**：`references/latex-faq.md` FAQ-002（图片不居中——假性 vs 真实偏移的区分、Overfull 判断三步法、`trim/clip` 裁剪方案）
- **范例/脚本**：
  - `examples/latex_min_cn/sections/01_body.tex`（图片居中写法示例）
  - `scripts/format_guard.py`：TEX008（.log 中 Overfull/Underfull 检测）、TEX010（`\includegraphics` 缺 width 参数）
  - LaTeX 编译日志逐行检查 `.log` 文件中 `Overfull \hbox` 行号
- **严重度**：警告
- **用户对齐**：条件性——若需 `trim/clip` 永久裁剪图片文件，涉及是否修改原图的决策

---

### [LaTeX] LTX-03：图片文字重叠

- **症状**：浮动体与上下文文字覆盖/重叠；图后段落紧贴图底；连续浮动体之间无间距
- **第一参考（过去实践）**：
  - `references/latex-reference/main_cn.tex` L165-180（连续表格的间距处理可复用为连续浮动体间距模式）
- **skill 文档**：`references/latex-faq.md` FAQ-003（图片文字重叠——`\vspace` 不足、`\intextsep` 全局调整、`wrapfig` 控制三种修复方案）
- **范例/脚本**：`scripts/format_guard.py`：无直接检测项（此问题需编译后视觉校验）
- **严重度**：警告
- **用户对齐**：否（`\vspace` 数值调整属于机械性参数调整）

---

### [LaTeX] LTX-04：表格横向溢出

- **症状**：表格超出页面右边界；Overfull \hbox 警告；部分列被截断或与相邻列重叠
- **第一参考（过去实践）**：
  - `references/latex-reference/main_cn.tex` L169-180（`tabularx` + booktabs 三线表，`Xccc` 配置）
  - `references/latex-reference/main_cn.tex` L188-209（5 列固定宽表 `p{3.2cm}` 模式）
  - `references/latex-reference/main_cn.tex` L214-229（3 列自适应表）
  - `references/latex-reference/main_cn.tex` L262-279（6 列复杂混合表）
- **skill 文档**：`references/latex-faq.md` FAQ-004（表格横向溢出——`tabularx` X 列自适应、表头缩写、`adjustbox` 缩放三级方案）
- **范例/脚本**：
  - `scripts/format_guard.py`：TEX011（tabular 列数 > 8 且未用 tabularx）、TEX012（`\resizebox{\textwidth}` 强制缩放警告）
- **严重度**：警告
- **用户对齐**：否（列宽调整、缩写表头均属排版性修复）

---

### [LaTeX] LTX-05：表格过长（需跨页处理）

- **症状**：表格超过一页，后续内容完全丢失；表格底部被截断
- **第一参考（过去实践）**：
  - 无直接 `longtable` 参考案例（`references/latex-reference/main_cn.tex` 中表格均为单页）
- **skill 文档**：`references/latex-faq.md` FAQ-005（`longtable` 宏包完整配置，含 `\endfirsthead`/`\endhead`/`\endfoot`/`\endlastfoot`；`supertabular` 备选方案）
- **范例/脚本**：`scripts/format_guard.py`：无直接检测项（`longtable` 为正确方案，非错误模式）
- **严重度**：参考
- **用户对齐**：否（`longtable` 切换为机械性方案选择）

---

### [LaTeX] LTX-06：[H] 漂移（float 宏包未加载或配置错误）

- **症状**：`\begin{figure}[H]` 报 `Unknown float option 'H'`；标记了 `[H]` 的图仍浮动到其他位置；图片跑到章节标题之前
- **第一参考（过去实践）**：
  - `references/latex-reference/main_cn.tex` L22（`\usepackage{float}` 加载）
  - `references/latex-reference/main_cn.tex` L82-98（`\fixtablefloats` 浮动修复配置）
  - `references/latex-reference/main_cn.tex` L165（所有表格使用 `[H]` 强制锚定）
- **skill 文档**：`references/latex-faq.md` FAQ-006（[H] 漂移——`float` 宏包引入、`\FloatBarrier`、最小完整配置）
- **范例/脚本**：
  - `scripts/format_guard.py`：TEX004（使用 `[H]` 但未加载 `\usepackage{float}`）
- **严重度**：警告
- **用户对齐**：条件性——若选择放弃 `[H]` 改为 `htbp` 浮动策略，需人类确认排版偏好

---

### [LaTeX] LTX-07：长表拆分（longtable 分页不理想）

- **症状**：`longtable` 分页位置不自然；表头在跨页时丢失；`longtable` 与 `table` 环境冲突
- **第一参考（过去实践）**：
  - 无直接 `longtable` 参考案例（参考 FAQ-005 中的完整 longtable 模板）
- **skill 文档**：`references/latex-faq.md` FAQ-007（长表拆分——`longtable` 四段式表头/表尾配置、`\\*` 禁止分页、`\pagebreak` 强制分页、`\caption` 交互差异）
- **范例/脚本**：`scripts/format_guard.py`：无直接检测项
- **严重度**：参考
- **用户对齐**：否（分页控制属于排版调整）

---

### [LaTeX] LTX-08：Overfull / Underfull 信号

- **症状**：编译日志 `Overfull \hbox (XXpt too wide)`；`Underfull \hbox (badness 10000)`；页边距不一致；某些行间距异常大
- **第一参考（过去实践）**：
  - `references/latex-reference/main_cn.tex` L67-69（ctex 缩进修复——间接关联 Underfull 修复模式）
- **skill 文档**：`references/latex-faq.md` FAQ-008（四种信号对照表——hbox/vbox 的 Overfull/Underfull；含 `microtype`、`\hyphenation`、`\sloppypar`、`\emergencystretch` 修复策略）
- **范例/脚本**：
  - `scripts/format_guard.py`：TEX008（.log 中 Overfull/Underfull 正则匹配）、TEX009（未找到 .log 文件提示）
  - LaTeX 编译日志 `.log` 文件行号定位
- **严重度**：警告
- **用户对齐**：条件性——`badness < 2000` 的 Underfull 可忽略（LLM 自行判断）；`badness >= 10000` 且影响阅读时才 AskUserQuestion

---

### [LaTeX] LTX-09：数学公式间距异常

- **症状**：行内公式 `$...$` 导致行距变大；`align` 环境列间距不对称；`\left(...\right)` 产生过大括号；数学模式中文字渲染异常
- **第一参考（过去实践）**：
  - `references/latex-reference/main_cn.tex` L13-16（数学宏包清单：amsmath + mathtools + bm）
  - `references/latex-reference/main_cn.tex` L61-65（`\abs`、`\dd` 等数学宏定义）
  - `references/latex-reference/main_cn.tex` L568-581（`\begin{small}...\end{small}` 包装大段数学）
  - `references/latex-reference/main_cn.tex` L637（行间 `$$...$$` 模式）
- **skill 文档**：`references/latex-faq.md` FAQ-009（四类间距问题——行内过高→改行间、align 列间距 `\minalignsep`、`\left\right` 过大→手动 `\biggl/\biggr` 尺寸、`\text{}` 包裹数学模式文字）
- **范例/脚本**：`examples/latex_min_cn/preamble/macros.tex`（`\abs`、`\dd` 等基础数学宏）；`scripts/format_guard.py`：无直接检测项
- **严重度**：警告
- **用户对齐**：否（间距调整属于排版规范内的机械修正）

---

### [LaTeX] LTX-10：参考文献编译链

- **症状**：引用显示为 `[?]` 或粗体引用键名；参考文献列表为空；修改 bib 后引用不更新；`biber` 报错
- **第一参考（过去实践）**：
  - `references/latex-reference/main_cn.tex` L33（`biblatex` + `gb7714-2015` 格式）
  - `references/latex-reference/main_cn.tex` L59（`\addbibresource{references.bib}`）
  - `references/latex-reference/main_cn.tex` L1170（`\printbibliography`）
  - `references/latex-reference/long-practice-cn.tex` L7（`\addbibresource{bib/references.bib}`）
  - `references/latex-reference/ac-report-cn.tex` L6（`\addbibresource{refs.bib}`）
- **skill 文档**：`references/latex-faq.md` FAQ-010（4 步编译链：xelatex→biber→xelatex×2；`latexmk` 自动化；biber 四种常见报错排查表；GB/T 7714 / APA 配置差异）
- **范例/脚本**：
  - `examples/latex_min_cn/bib/refs.bib`（bib 文件最小示例）
  - `scripts/format_guard.py`：TEX007（biblatex 配置不完整——缺少 `backend=` 或 `.bib` 文件声明）
- **严重度**：阻断
- **用户对齐**：否（编译链执行属于纯机械操作）

---

### [LaTeX] LTX-11：宏包冲突（format_guard 中的 TEX 检查项）

- **症状**：与 LTX-01 症状相同，但覆盖范围为格式脚本可自动检测的机械性子集——缺少推荐宏包、hyperref 加载顺序、ctex+fontspec 共存检测、`[H]` 无 float
- **第一参考（过去实践）**：同 LTX-01
- **skill 文档**：`scripts/format_guard.py` 错误码 TEX001-TEX004（每项检查均为纯机械性存在/顺序检查）
- **范例/脚本**：
  - `scripts/format_guard.py`：TEX001（缺少推荐宏包）、TEX002（hyperref 顺序）、TEX003（ctex+fontspec 冲突）、TEX004（[H] 无 float）
- **严重度**：警告
- **用户对齐**：否（所有检查项均为机械性存在/顺序检查）

---

### [LaTeX] LTX-12：图片 width 缺失

- **症状**：`\includegraphics{...}` 缺少 `width=` 参数，图片以原始像素尺寸渲染，可能超出页面边界；与 LTX-02 的 Overfull 高度相关
- **第一参考（过去实践）**：
  - `references/latex-reference/main_cn.tex` L281-286（所有 `\includegraphics` 均含 `width=` 参数）
- **skill 文档**：`references/latex-faq.md` FAQ-002（Overfull 修复策略中覆盖 `width` 设置）；`references/latex-guide.md` §6（主线程组装模式中图片写法规范）
- **范例/脚本**：
  - `examples/latex_min_cn/sections/01_body.tex`（标准 `\includegraphics[width=0.9\textwidth]{...}` 模式）
  - `scripts/format_guard.py`：TEX010（`\includegraphics` 缺少 `width=` 参数）
- **严重度**：警告
- **用户对齐**：否（添加 `width=` 为纯机械补全）

---

### [LaTeX] LTX-13：文件不以 \end{document} 结尾

- **症状**：编译后 PDF 可能不完整；LaTeX 编译器在文件末尾报语法错误；部分编译链静默忽略此问题但输出不完整
- **第一参考（过去实践）**：所有参考 tex 文件均以 `\end{document}` 结尾（如 `references/latex-reference/main_cn.tex` 末尾）
- **skill 文档**：`scripts/format_guard.py` TEX005（`\end{document}` 存在性检查，纯字符串匹配）
- **范例/脚本**：`scripts/format_guard.py`：TEX005（文件不以 `\end{document}` 结尾——阻断级检查）
- **严重度**：阻断
- **用户对齐**：否（补全 `\end{document}` 为纯机械修复）

---

### [LaTeX] LTX-14：\input 路径不可解析

- **症状**：编译报 `File 'xxx.tex' not found`；模块化文档中部分章节缺失；`\input` / `\include` 引用的子文件不存在或路径错误
- **第一参考（过去实践）**：
  - `references/latex-reference/long-practice-cn.tex` L4-5, L42, L51-57（`\input` 链完整可解析）
  - `references/latex-reference/ac-report-cn.tex` L4, L51-59（同上）
- **skill 文档**：`scripts/format_guard.py` TEX006（`\input{}` 路径可解析性，`os.path.exists()` 文件系统检查）
- **范例/脚本**：`scripts/format_guard.py`：TEX006（`\input{...}` 引用文件不可解析）
- **严重度**：警告
- **用户对齐**：否（路径修正为纯机械操作）

---

### [LaTeX] LTX-15：TikZ 文字重叠（包围盒相交）

- **症状**：TikZ 图中节点文字互相重叠、曲线标签覆盖坐标轴刻度、多元素挤在同一坐标区域；编译通过但视觉上文字不可读
- **第一参考（过去实践）**：N/A（此检查项为新增自动化检测能力）
- **skill 文档**：`scripts/format_guard.py` TEX016；`references/latex-faq.md` FAQ-011（TikZ 图例覆盖）
- **范例/脚本**：`scripts/format_guard.py`：TEX016（standalone 编译 + pdftotext -bbox 包围盒相交检测，error 级阻断）
- **检测流程**：1) 定位所有 tikzpicture → 2) 编译为 standalone PDF → 3) pdftotext -bbox 提取包围盒 → 4) 逐对检查矩形相交 → 5) 报告重合文字对及坐标
- **严重度**：阻断（error）
- **用户对齐**：条件性——重叠文字对已自动列出，但修复方案（调整节点坐标 / 拆分元素 / 缩小字号）涉及排版判断

---

### [LaTeX] LTX-16：图例在图表内侧（覆盖内容）

- **症状**：PGFPlots 图例（legend）位于绘图区内部，与数据曲线、数据点或轴标签重叠；`\legend{...}` 或 `\addlegendentry{...}` 未声明外部定位
- **第一参考（过去实践）**：
  - `references/latex-guide.md` §7.5（图例位置约束——正确/错误模式对比）
- **skill 文档**：`references/latex-faq.md` FAQ-011（TikZ 图例覆盖——根因、`legend pos=outer` 修复、手动 `legend style={at={...}}` 外部定位）
- **范例/脚本**：`scripts/format_guard.py`：TEX017（静态检查所有 TikZ 图的图例是否声明外部定位——warning）
- **严重度**：警告
- **用户对齐**：否（`legend pos=outer` 切换为纯机械排版修复）

---

## Marp 问题登记

### [Marp] MP-01：图片路径错误

- **症状**：渲染后图片显示为空白或占位图标；`format_guard.py` 报告 `referenced_assets` 不可解析；不同机器/目录下运行 `marp` 时图片时有时无
- **第一参考（过去实践）**：
  - `references/marp-reference.md`：该参考以纯文本为主，但其 Markdown 链接语法为正确模式
- **skill 文档**：`references/marp-faq.md` §1（图片路径错误——根因：绝对路径/反斜杠/文件不存在；修复：相对正斜杠路径 + `format_guard.py` 资产扫描验证）
- **范例/脚本**：
  - `examples/marp_min_cn.md`（图片路径正确写法示例）
  - `scripts/format_guard.py`：MARP007（图片路径不可解析——阻断）、MARP014（远程 URL 图片跳过检查——info）
- **严重度**：阻断
- **用户对齐**：否（路径修正为纯机械操作）

---

### [Marp] MP-02：内容密度过高

- **症状**：页面底部文字被截断或与页脚/页码重叠；`format_guard.py` 报告 `overflow_bottom_px > 2` 或 `min_gap_bottom_px < 12`；推荐动作出现 `split_slide` / `reduce_density`
- **第一参考（过去实践）**：
  - `references/marp-reference.md` L58-L98（每页内容密度合理范例：h3 下约 3-4 行正文、一页表格不超过 6 行）
  - `references/marp-reference.md` 排版参数基线（32px 字号 / 80px/100px padding）
- **skill 文档**：`references/marp-faq.md` §2（内容密度过高——单页信息承载量边界：≤200 字/≤8 列表项/≤8 行表格/图片≤60vh；拆页→减字→调参三级优先级策略）
- **范例/脚本**：
  - `examples/marp_min_cn.md`（安全密度范例）
  - `scripts/format_guard.py`：MARP008（单页字数 > 300 字 / 600 字符）
- **严重度**：警告
- **用户对齐**：**是**——拆页/删减决策必须通过 AskUserQuestion 向人类呈现选项（拆为几页/删减哪些内容/是否接受小字号），LLM 不得自行裁决

---

### [Marp] MP-03：文字溢出

- **症状**：三类表现——右溢出（长代码块/宽表格/长 URL 超出右边界）、下溢出（同 MP-02，页面底部文字截断）、padding 不足（文字紧贴边缘）
- **第一参考（过去实践）**：
  - `references/marp-reference.md` 排版参数基线（80px/100px padding）
- **skill 文档**：`references/marp-faq.md` §3（文字溢出——右溢出修复：`word-break: break-all` + `overflow-wrap: break-word`；下溢出修复同 MP-02；padding 修复：`section { padding: 80px 100px; }`）
- **范例/脚本**：
  - `scripts/format_guard.py`：`min_gap_bottom_px` / `min_gap_right_px`（警戒线 12px/28px），MARP008（密度检查）
- **严重度**：警告
- **用户对齐**：**是**——下溢出场景的拆页/删减决策同 MP-02；右溢出场景若需删减代码/URL 内容，需 AskUserQuestion

---

### [Marp] MP-04：图片不居中

- **症状**：图片偏左显示，右侧大量空白；或看起来偏右但实际是 bounding box 导致的视觉错觉；宽屏上图片位置不一致
- **第一参考（过去实践）**：
  - `references/marp-reference.md` L39-L46（`center-statement` 类的 flex 居中范式可复用）
- **skill 文档**：`references/marp-faq.md` §4（图片不居中——根因：`<img>` 默认 `display: inline` 左对齐；修复：front matter 中添加 `img { display: block; margin: 0 auto; max-width: 100%; max-height: 60vh; }`；单图特例用 HTML `style` 覆盖）
- **范例/脚本**：
  - `examples/marp_min_cn.md`（含全局 `img` 居中样式 + HTML 特殊尺寸示例）
  - `scripts/format_guard.py`：MARP010（`<img>` 标签缺少居中样式）、MARP011（`![](...)` 无居中指令）
- **严重度**：警告
- **用户对齐**：否（添加居中样式为纯 CSS 机械修复）

---

### [Marp] MP-05：表格溢出与不居中

- **症状**：表格横向超出右边界；列宽不均，部分列压缩到不可阅读；表格偏左；`format_guard.py` 报告 `container_overflow` / `table_dense`
- **第一参考（过去实践）**：
  - `references/marp-reference.md` L189-L199（6 行 × 3 列表格范例，Marp 表格安全上限参考）
- **skill 文档**：`references/marp-faq.md` §5（信息密度边界：≤4 列 / ≤8 行；宽表五级策略：减列→缩写表头→`word-break`→`font-size: 0.7em`→拆表；列宽控制用 `table-layout: fixed`）
- **范例/脚本**：
  - `examples/marp_min_cn.md`（表格样式示例含 `table-layout: fixed` + `word-break`）
  - `scripts/format_guard.py`：MARP009（单页表格 > 6 行 × 5 列）、MARP012（表格列数 > 6）、MARP013（表格某单元格 > 60 字符）
- **严重度**：警告
- **用户对齐**：条件性——减列/拆表决策需 AskUserQuestion；字号调整/`word-break` 添加为机械修复

---

### [Marp] MP-06：分页异常

- **症状**：多页内容合并到一页；出现 `<hr>` 水平线而非分页；连续空白页；`format_guard.py` 报告分隔符格式错误
- **第一参考（过去实践）**：
  - `references/marp-reference.md` L1-L291（全文分页纪律：所有 `---` 独占行、无连续分隔符、文件以换行结尾）
- **skill 文档**：`references/marp-faq.md` §6（三个硬性条件：独占行 / 前无空行 / 不跟注释；四种常见错误模式及正确写法示例）
- **范例/脚本**：
  - `examples/marp_min_cn.md`（分页纪律正确示范）
  - `scripts/format_guard.py`：MARP001（`---` 前后存在非空白内容——阻断）、MARP002（连续 `---` 分隔符——阻断）
- **严重度**：阻断
- **用户对齐**：否（分隔符修正为纯文本纪律）

---

### [Marp] MP-07：Front Matter 缺失或错误

- **症状**：Marp CLI 不识别文件为幻灯片（当普通 Markdown 渲染）；样式不生效使用浏览器默认样式；页码不显示；`format_guard.py` 报告 front matter 锚点缺失
- **第一参考（过去实践）**：
  - `references/marp-reference.md` L1-L48（完整 front matter：所有必填字段、CSS 变量定义、语义类定义）
- **skill 文档**：`references/marp-faq.md` §7（五种常见错误——首行非 `---`/`marp: true` 缺失/管道符缺失/未闭合/缩进错误；完整最小 front matter 骨架）
- **范例/脚本**：
  - `references/marp-guide.md` §三（Front Matter 完整骨架——可直接复制的中性配色版）
  - `scripts/format_guard.py`：MARP003（文件不以 front matter `---` 开始——阻断）、MARP004（缺少 `marp: true`——阻断）、MARP005（缺少 `theme:`——阻断）
- **严重度**：阻断
- **用户对齐**：否（front matter 补全为纯机械模板操作）

---

### [Marp] MP-08：配色不协调

- **症状**：正文与背景对比度不足文字难以阅读；多种高饱和度颜色同时使用视觉混乱；无意中继承 SRO 品牌色（`#0D5C75`、`#14B8A6`）；`format_guard.py` 品牌路径报告配色违例
- **第一参考（过去实践）**：
  - `references/marp-reference.md` L7-L12（CSS 变量色彩分层模式——brand/accent/text 三层语义色，原理可复用但色值不可继承）
- **skill 文档**：`references/marp-faq.md` §8（中性配色基线：`#333` 正文 / `#0366d6` 强调 / `#fff` 背景；WCAG AA 4.5:1 对比度要求；`:root` CSS 变量统一定义；色相种类 ≤3；品牌色替换方案）
- **范例/脚本**：
  - `references/marp-guide.md` §一（最低限度配色参考——完整中性色值表 + CSS 变量模板）
  - `scripts/format_guard.py`（配色校验为品牌路径专属，通用路径不强制色值）
- **严重度**：参考
- **用户对齐**：条件性——配色选型涉及审美判断，建议通过 AskUserQuestion 呈现中性色基线 + 对比度证据供人类选择

---

### [Marp] MP-09：分隔符纪律违规

- **症状**：`---` 前后有空格/缩进导致解析为 `<hr>` 而非分页符；`---` 后同行写注释；`---` 前有空行导致分页失效。本条目与 MP-06（分页异常）为同一根因，但作为脚本自动检测的独立检查项存在
- **第一参考（过去实践）**：同 MP-06（`references/marp-reference.md` 全文分页纪律）
- **skill 文档**：`references/marp-faq.md` §6（分隔符三个硬性条件及常见错误模式，纯格式纪律，与品牌无关）
- **范例/脚本**：
  - `scripts/format_guard.py`：MARP001（`---` 前后非空白——阻断）、MARP002（连续分隔符——阻断）
- **严重度**：阻断
- **用户对齐**：否（纯文本纪律修正）

---

### [Marp] MP-10：EOF newline 缺失

- **症状**：文件末尾缺少换行符；某些 Marp 版本或 CI 环境因 EOF newline 缺失导致渲染异常（文件以内容行结尾而非空行）；`format_guard.py` 报告 EOF 检查未通过
- **第一参考（过去实践）**：
  - `references/marp-reference.md`（全文分页纪律中包含"文件以换行结尾"要求）
- **skill 文档**：`references/marp-faq.md` §6（分页异常中附带 EOF newline 说明）；`scripts/format_guard.py` MARP006（EOF newline 纯文本检查）
- **范例/脚本**：
  - `scripts/format_guard.py`：MARP006（文件末尾缺少换行——警告）
- **严重度**：警告
- **用户对齐**：否（添加末尾换行为纯机械操作）

---

### [Marp] MP-11：布局模式分歧（mode_divergence）

- **症状**：同一文件在不同渲染模式下溢出表现不一致——`serve_screen` 通过但 `pdf_print` 溢出；`format_guard.py` 多模式对比检测标记 `mode_divergence`
- **第一参考（过去实践）**：N/A（此问题为 `format_guard.py` 多模式对比检测的新增能力，无历史参考案例）
- **skill 文档**：`references/marp-capability-map.md` §8（布局模式分歧——含多模式对比检测完整披露链）；`references/marp-faq.md` §2, §3（溢出处理策略含 `switch_layout` 推荐动作）
- **范例/脚本**：
  - `scripts/format_guard.py`（多模式对比检测，不一致时标记 mode_divergence）
- **严重度**：参考
- **用户对齐**：条件性——布局切换决策（如从 `default` 主题切到更紧凑的布局）涉及排版风格取舍，需 AskUserQuestion

---

## 脚本错误码 → 问题条目速查

### LaTeX 错误码

| 错误码 | 严重度 | 对应问题条目 | 含义 |
|--------|--------|------------|------|
| TEX001 | warning | LTX-01、LTX-11 | 缺少推荐宏包 |
| TEX002 | warning | LTX-01、LTX-11 | hyperref 不是最后加载 |
| TEX003 | warning | LTX-01、LTX-11 | ctex 与 fontspec 共存 |
| TEX004 | warning | LTX-06、LTX-11 | [H] 但未加载 float |
| TEX005 | error | LTX-13 | 不以 \end{document} 结尾 |
| TEX006 | warning | LTX-14 | \input 路径不可解析 |
| TEX007 | warning | LTX-10 | biblatex 配置不完整 |
| TEX008 | warning | LTX-02、LTX-08 | .log 中 Overfull/Underfull |
| TEX009 | info | LTX-08 | 未找到 .log 文件 |
| TEX010 | warning | LTX-02、LTX-12 | \includegraphics 缺 width |
| TEX011 | warning | LTX-04 | tabular 列数 > 5 无 tabularx |
| TEX012 | warning | LTX-04 | \resizebox 强制缩放 |
| TEX013 | warning | LTX-02 | table/figure 环境缺少 \centering |
| TEX014 | warning | LTX-04 | tabular 窄列说明符 + 列数 ≥ 5 |
| TEX015 | warning | LTX-02 | tabular 不在 table 内且缺居中 |
| TEX016 | error | LTX-15 | TikZ 文字重叠（pdftotext -bbox） |
| TEX017 | warning | LTX-16 | TikZ 图例未声明外部定位 |

### Marp 错误码

| 错误码 | 严重度 | 对应问题条目 | 含义 |
|--------|--------|------------|------|
| MARP001 | error | MP-06、MP-09 | --- 前后非空白 |
| MARP002 | error | MP-06、MP-09 | 连续 --- 分隔符 |
| MARP003 | error | MP-07 | 不以 front matter --- 开始 |
| MARP004 | error | MP-07 | 缺少 marp: true |
| MARP005 | error | MP-07 | 缺少 theme: |
| MARP006 | warning | MP-10 | 文件末尾缺换行 |
| MARP007 | error | MP-01 | 图片路径不可解析 |
| MARP008 | warning | MP-02 | 单页字数 > 300 字 |
| MARP009 | warning | MP-05 | 单页表格 > 6×5 |
| MARP010 | warning | MP-04 | <img> 缺居中样式 |
| MARP011 | warning | MP-04 | ![](...) 无居中指令 |
| MARP012 | warning | MP-05 | 表格列数 > 6 |
| MARP013 | warning | MP-05 | 表格单元格 > 60 字符 |
| MARP014 | info | MP-01 | 远程 URL 图片跳过检查 |

---

## 能力承接链路总图

```
用户反馈 / 脚本报告错误码
    │
    ├─ 匹配 LTX-xx / MP-xx 问题条目（本文件）
    │
    ├─ 第一参考：过去实践（`references/latex-reference/main_cn.tex` / `references/marp-reference.md` 行号定位）
    │
    ├─ skill 文档：FAQ 根因 → 修复步骤 → 代码示例（`latex-faq.md` / `marp-faq.md`）
    │
    ├─ 范例/脚本：可直接复制的最小可编译/可渲染代码 + 自动化检查（`examples/` + `scripts/format_guard.py`）
    │
    └─ 用户对齐判定：是（AskUserQuestion）→ 构筑 2-4 选项 / 条件性 → 子场景判定 / 否 → 直接机械修复
```

---

## 不覆盖的领域（明确边界）

以下问题**不在**本总表覆盖范围内，分别由其他模块承接：

| 问题 | 不覆盖原因 | 承接位置 |
|------|-----------|---------|
| 环境安装/依赖缺失 | 环境预检是独立路径（路径 A/E 的 Step 0） | `references/install-preflight.md` |
| LaTeX / Marp 从零撰写指引 | 新写路径（A/E）有独立引导文档 | `references/latex-guide.md` / `references/marp-guide.md` |
| SRO 品牌色值 / Logo / 模板骨架 | 品牌专属约束，非通用格式 | 本 skill 的 SRO 品牌路径 |
| 内容语义质量评价 | 需要人类判断，不属于格式性检查 | AskUserQuestion 对齐 |
| 拆页/删减/结构重组的终局裁决 | 需要人类判断 | AskUserQuestion 对齐（强制） |
| Marp 主题开发 / 自定义布局 | 超出排版修复范围 | Marp 官方文档 |
| TikZ 复杂绘图 / 节点自定义 | 属于创作性排版，非故障修复 | `references/latex-guide.md` §7 |
