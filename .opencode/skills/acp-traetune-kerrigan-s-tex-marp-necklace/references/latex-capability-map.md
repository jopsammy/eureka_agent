# LaTeX 能力披露链

> 适用范围：`acp-traetune-kerrigan-s-tex-marp-necklace` skill 的 LaTeX 路线。
> 本文档按"常见问题 -> 参考案例 -> FAQ -> 范例/脚本动作"四层结构组织。
> 当 skill 在执行中遇到 LaTeX 排版需求时，沿此链条快速定位解决方案。

---

## 四层结构说明

```
用户需求 / 问题现象
    │
    ▼
[层1] 常见问题分类 ──→ 快速判断问题属于哪个领域
    │
    ▼
[层2] 参考案例定位 ──→ 在现有 LaTeX 本体中找到对应模式
    │
    ▼
[层3] FAQ 入口 ──→ 获取根因分析和分步修复方案
    │
    ▼
[层4] 范例 / 脚本动作 ──→ 可直接复制的最小可编译代码
```

---

## 能力映射表

### CM-001: 新建 LaTeX 项目

| 层 | 内容 |
|----|------|
| **常见问题** | "我需要从零开始新建一个 LaTeX 文档，不知道目录怎么组织" |
| **参考案例** | — `references/latex-reference/long-practice-cn.tex`（76行，极简模块化组装） <br> — `references/latex-reference/ac-report-cn.tex`（75行，同样模块化模式） |
| **FAQ** | FAQ-001（导言错误）— 正确的宏包加载顺序 |
| **范例** | — [examples/latex_min_cn/](../examples/latex_min_cn/)（中文最小范例） <br> — [examples/latex_min_en/](../examples/latex_min_en/)（英文最小范例） |
| **指南** | [latex-guide.md §1-§6](latex-guide.md) — 完整从零指引 |

### CM-002: Preamble 组织

| 层 | 内容 |
|----|------|
| **常见问题** | "我的 preamble 报各种冲突错误 / 中文不显示 / 字体不对" |
| **参考案例** | — `references/latex-reference/main_cn.tex` L4-45: 完整 50+ 宏包 preamble，按严格顺序排列 |
| **FAQ** | FAQ-001（导言错误）— 宏包冲突、加载顺序、缺失宏包 |
| **范例** | — [examples/latex_min_cn/preamble/packages.tex](../examples/latex_min_cn/preamble/packages.tex)（最小必要宏包列表） |
| **指南** | [latex-guide.md §9](latex-guide.md#9-preamble-组织顺序) — 十段组织顺序表 |

### CM-003: 中文排版配置

| 层 | 内容 |
|----|------|
| **常见问题** | "ctex 怎么配？字体怎么选？中英文混排怎么搞？" |
| **参考案例** | — `references/latex-reference/main_cn.tex` L7-9: fontspec + babel + ctex 加载顺序 <br> — `references/latex-reference/main_cn.tex` L52-56: 字体设置（Times New Roman / Arial / SimSun） <br> — `references/latex-reference/main_cn.tex` L67-69: ctex + babel 冲突修复 |
| **FAQ** | FAQ-001（导言错误）— ctex 与 babel 冲突修复 |
| **范例** | — [examples/latex_min_cn/](../examples/latex_min_cn/)（中文完整范例） |
| **指南** | [latex-guide.md §3](latex-guide.md#3-中文配置) — 中文配置完整说明 |

### CM-004: 英文排版配置

| 层 | 内容 |
|----|------|
| **常见问题** | "纯英文文档怎么配？和中文版有什么不同？" |
| **参考案例** | — `references/latex-reference/long-practice-cn.tex`: 虽为中文项目但展示模块化 preamble <br> — `references/latex-reference/ac-report-cn.tex`: 同样模块化 |
| **FAQ** | FAQ-001 — 英文版宏包列表 |
| **范例** | — [examples/latex_min_en/](../examples/latex_min_en/)（英文完整范例） |
| **指南** | [latex-guide.md §4](latex-guide.md#4-英文配置) — 英文配置说明 |

### CM-005: 表格排版

| 层 | 内容 |
|----|------|
| **常见问题** | "表格太宽 / 太丑 / 不跨页 / 浮动到奇怪的位置" |
| **参考案例** | — `references/latex-reference/main_cn.tex` L169-180: `tabularx` + booktabs 三线表 <br> — `references/latex-reference/main_cn.tex` L188-209: 5列宽表（`p{3.2cm}` 固定列宽） <br> — `references/latex-reference/main_cn.tex` L214-229: 3列自适应表（`Xcc` 配置） <br> — `references/latex-reference/main_cn.tex` L262-279: 6列复杂表（混合 p 列与 tabularx） <br> — `references/latex-reference/main_cn.tex` L165: 所有表格使用 `[H]` 强制锚定 |
| **FAQ** | — FAQ-004: 表格横向溢出 <br> — FAQ-005: 表格过长（longtable） <br> — FAQ-007: 长表拆分 |
| **动作** | 从 reference 中复制表格模板，替换列配置和内容 |

### CM-006: 图片与浮动体管理

| 层 | 内容 |
|----|------|
| **常见问题** | "图片跑到了完全不相关的位置 / 不居中 / 和其他内容重叠" |
| **参考案例** | — `references/latex-reference/main_cn.tex` L281-286: `[H]` + `\includegraphics[width=0.9\textwidth]` <br> — `references/latex-reference/main_cn.tex` L364-368: `[H]` + `\includegraphics[width=0.8\textwidth]` <br> — `references/latex-reference/main_cn.tex` L790-794: 含 caption 和 label 的标准模式 |
| **FAQ** | — FAQ-002: 图片不居中（bounding box / Overfull 假性偏移） <br> — FAQ-003: 图片文字重叠 <br> — FAQ-006: `[H]` 漂移（float 宏包配置） |
| **动作** | 使用 `\begin{figure}[H]...\end{figure}` 模式，参考上述行号 |

### CM-007: 数学公式

| 层 | 内容 |
|----|------|
| **常见问题** | "公式间距不对 / 多行公式对齐不了 / 行内公式把行距撑大了" |
| **参考案例** | — `references/latex-reference/main_cn.tex` L13-16: 数学宏包清单（amsmath + mathtools + bm） <br> — `references/latex-reference/main_cn.tex` L61-65: 数学命令定义（`\R`, `\N`, `\abs`, `\dd`） <br> — `references/latex-reference/main_cn.tex` L637: 行间数学模式 `$$...$$` <br> — `references/latex-reference/main_cn.tex` L570-581: 复杂数学内容的 `\begin{small}...\end{small}` 包装 |
| **FAQ** | FAQ-009: 数学公式间距异常 |
| **动作** | 从 `references/latex-reference/main_cn.tex` L61-65 继承 `\abs`、`\dd` 等宏 |

### CM-008: 参考文献管理

| 层 | 内容 |
|----|------|
| **常见问题** | "引用都是 [?] / 参考文献列表是空的 / biber 报错" |
| **参考案例** | — `references/latex-reference/main_cn.tex` L33: `biblatex` + `gb7714-2015` 格式 <br> — `references/latex-reference/main_cn.tex` L59: `\addbibresource{references.bib}` <br> — `references/latex-reference/main_cn.tex` L1170: `\printbibliography` <br> — `references/latex-reference/long-practice-cn.tex` L7: `\addbibresource{bib/references.bib}` <br> — `references/latex-reference/ac-report-cn.tex` L6: `\addbibresource{refs.bib}` |
| **FAQ** | FAQ-010: 参考文献编译链（xelatex -> biber -> xelatex x2） |
| **动作** | 执行完整编译链：`xelatex main && biber main && xelatex main && xelatex main` |

### CM-009: 模块化文档组织

| 层 | 内容 |
|----|------|
| **常见问题** | "我的 main.tex 太长了 / 修改一个章节要滚动很久 / 多人协作冲突" |
| **参考案例** | — `references/latex-reference/long-practice-cn.tex`: 76 行的组装文件 <br> &nbsp;&nbsp;&nbsp;— L4-5: `\input{preamble/packages}` + `\input{preamble/macros}` <br> &nbsp;&nbsp;&nbsp;— L42: `\input{sections/00_abstract}` <br> &nbsp;&nbsp;&nbsp;— L51-57: 7 个 `\input{sections/...}` 顺序组装 <br> &nbsp;&nbsp;&nbsp;— L60: `\input{appendix/...}` 附录独立 <br> — `references/latex-reference/ac-report-cn.tex`: 75 行的组装文件 <br> &nbsp;&nbsp;&nbsp;— L4: `\input{preamble}`（单文件 preamble） <br> &nbsp;&nbsp;&nbsp;— L51-59: 9 个 `\input{sections/...}` 顺序组装 |
| **FAQ** | FAQ-001 — 模块拆分后的宏包冲突 |
| **范例** | — [examples/latex_min_cn/main.tex](../examples/latex_min_cn/main.tex) <br> — [examples/latex_min_en/main.tex](../examples/latex_min_en/main.tex) |
| **指南** | [latex-guide.md §6](latex-guide.md#6-主线程组装模式) |

### CM-010: 双语版本维护

| 层 | 内容 |
|----|------|
| **常见问题** | "中英文版本要分开维护 / 一份内容两套输出 / 翻译同步困难" |
| **参考案例** | — `references/latex-reference/main_cn.tex` L109-141: 中英双语标题页（中文标题 + 英文标题） |
| **FAQ** | FAQ-001 — 中文版 vs 英文版的宏包差异 |
| **范例** | — [examples/latex_min_cn/](../examples/latex_min_cn/) vs [examples/latex_min_en/](../examples/latex_min_en/)：目录级对比 |
| **指南** | [latex-guide.md §5](latex-guide.md#5-双语版本组织建议) — CN/EN 分目录 + 共享资源 |

### CM-011: TikZ 绘图

> **闸门**：TikZ 考量是强制步骤（Hard Rule #8）。可得出"不需要"，不可跳过。若需要则走 GN-004。

| 层 | 内容 |
|----|------|
| **常见问题** | "是否需要 TikZ 图？加在哪里？怎么画？颜色怎么统一？" |
| **参考案例** | — `references/latex-reference/main_cn.tex` L27-29: `\usepackage{tikz}` + `\usetikzlibrary{arrows.meta}` |
| **FAQ** | FAQ-002（若 TikZ 图为外部 PDF 的 bounding box 问题） |
| **闸门流程** | 1. 审视内容 → 2. 按场景表判定（latex-guide.md §7.0）→ 3. 不需要则记录依据并跳过；需要则拟方案 → 4. GN-004 审查必要性/恰当性/目标对齐性 → 5. 通过后实施 |
| **动作** | 复杂图外置到 `figures/`；在 preamble 的 `macros.tex` 中统一定义色板 |
| **指南** | [latex-guide.md §7](latex-guide.md#7-tikz-图与正文分离策略) |

### CM-012: 编译与调试

| 层 | 内容 |
|----|------|
| **常见问题** | "编译不通过但不知道错在哪 / 警告太多找不到关键问题" |
| **参考案例** | — `references/latex-reference/main_cn.tex` L46-49: `\tabmath` / `\tabtext` 保护表格数学模式 <br> — `references/latex-reference/main_cn.tex` L76-80: hyperref 冲突修复 <br> — `references/latex-reference/main_cn.tex` L82-98: 表格浮动修复配置 |
| **FAQ** | — FAQ-008: Overfull/Underfull 信号解读 <br> — FAQ-001: 导言错误排查 |
| **动作** | 1. 清理辅助文件（`.aux`, `.bbl`, `.bcf`, `.log`）重新编译 <br> 2. 用 `\listfiles` 在 preamble 末尾列出所有加载的宏包版本 <br> 3. 二分法注释排除：注释掉一半 preamble，逐步缩窄问题范围 |

---

## 从问题到行动的决策树

```
遇到 LaTeX 问题
│
├─ 新项目创建 ─────────────────────► CM-001 → [examples/latex_min_cn/] 或 [examples/latex_min_en/]
│
├─ 编译错误 / 中文不显示 / 字体不对 ─► CM-002 / CM-003 / CM-004 → FAQ-001
│
├─ 表格相关
│   ├─ 溢出 ───────────────────────► CM-005 → FAQ-004
│   ├─ 太长要跨页 ─────────────────► CM-005 → FAQ-005
│   ├─ 拆分不自然 ─────────────────► CM-005 → FAQ-007
│   └─ 浮动到错误位置 ─────────────► CM-005 → FAQ-006
│
├─ 图片相关
│   ├─ 不居中 ─────────────────────► CM-006 → FAQ-002
│   ├─ 重叠 ───────────────────────► CM-006 → FAQ-003
│   └─ 浮动漂移 ───────────────────► CM-006 → FAQ-006
│
├─ 数学公式有问题 ────────────────► CM-007 → FAQ-009
│
├─ 引用 [?] / 参考文献空 ──────────► CM-008 → FAQ-010
│
├─ main.tex 太长要拆分 ────────────► CM-009 → [examples/latex_min_cn/main.tex]
│
├─ 双语版本 ───────────────────────► CM-010 → [examples/latex_min_cn/] vs [examples/latex_min_en/]
│
├─ TikZ 图 ───────────────────────► CM-011 → [latex-guide.md §7]
│
└─ 编译卡住不知原因 ──────────────► CM-012 → FAQ-008 + 二分法排查
```

---

## 参考本体行号速查

### `references/latex-reference/main_cn.tex` 关键行号

| 模式 | 行号 | 说明 |
|------|------|------|
| Preamble 完整结构 | L4-45 | 50+ 宏包有序列表 |
| 字体设置 | L52-56 | Times New Roman / Arial / SimSun |
| 数学宏定义 | L61-65 | `\R`, `\abs`, `\dd` |
| ctex + babel 修复 | L67-69 | 语言冲突修复 |
| 表格浮动修复 | L82-98 | 英语环境表格锚定 |
| 标题页模板 | L104-141 | 中英双语标题页 |
| 摘要模板 | L145-147 | 标准 abstract 环境 |
| 三线表基础 | L169-180 | tabularx + booktabs |
| 5列固定宽表 | L188-209 | `p{3.2cm}` 模式 |
| 3列自适应表 | L214-229 | `Xcc` 配置 |
| 6列复杂表 | L262-279 | 混合列类型 |
| 图片标准模式 | L281-286 | `[H]` + `\includegraphics` |
| 数学内容包装 | L568-581 | `\begin{small}` 大段数学 |
| 公式展示 | L637 | `$$...$$` |
| 致谢模板 | L1153-1167 | enumerate 列表 |
| 参考文献打印 | L1170 | `\printbibliography` |

### `references/latex-reference/long-practice-cn.tex` 关键行号

| 模式 | 行号 | 说明 |
|------|------|------|
| Preamble 拆分 | L4-5 | `\input{preamble/packages}` + `\input{preamble/macros}` |
| 参考文献引入 | L7 | `\addbibresource{bib/references.bib}` |
| 标题页 | L15-37 | 中英双语 titlepage |
| 摘要组装 | L42 | `\input{sections/00_abstract}` |
| 章节串联 | L51-57 | 7 个 `\input{sections/...}` |
| 附录 | L60 | `\input{appendix/...}` |
| 致谢 | L62-72 | enumerate 列表 |
| 参考文献 | L74 | `\printbibliography` |

### `references/latex-reference/ac-report-cn.tex` 关键行号

| 模式 | 行号 | 说明 |
|------|------|------|
| 单文件 Preamble | L4 | `\input{preamble}` |
| 参考文献引入 | L6 | `\addbibresource{refs.bib}` |
| 标题页 | L14-36 | 中英双语 titlepage |
| 摘要 | L40-42 | 内联摘要 |
| 章节串联 | L51-59 | 9 个 `\input{sections/...}` |
| 致谢 | L63-71 | enumerate 列表 |
| 参考文献 | L73 | `\printbibliography` |
