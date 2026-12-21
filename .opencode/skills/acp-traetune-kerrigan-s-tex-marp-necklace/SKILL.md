---
name: acp-traetune-kerrigan-s-tex-marp-necklace
description: 通用 LaTeX / Marp 排版表达载体 skill——从零撰写、增量修改、格式故障处理、最小环境校验、双语写作与锚点治理收束为可复用工程链路。当用户需要新建/修改 LaTeX 论文/技术报告、Marp 幻灯片/演示文稿，或遇到排版溢出/图不居中/表格过宽等格式性问题时触发。Use when user needs to create/edit LaTeX documents or Marp slides, or encounters layout/overflow/alignment formatting issues.
---

# acp-traetune-kerrigan-s-tex-marp-necklace

**Description:** 通用 LaTeX / Marp 排版表达载体 skill——从零撰写、增量修改、格式故障处理、最小环境校验、双语写作与锚点治理收束为可复用工程链路。当用户需要新建/修改 LaTeX 论文/技术报告、Marp 幻灯片/演示文稿，或遇到排版溢出/图不居中/表格过宽等格式性问题时触发。Use when user needs to create/edit LaTeX documents or Marp slides, or encounters layout/overflow/alignment formatting issues.

**Details:**

## Hard Rules / 硬规则

1. **新写/修改分流**：从零撰写必须先读引导文档+环境预检；增量修改跳过环境预检，优先查 FAQ。
2. **内容决策人类对齐**：任何删减/拆页/结构重组/引用取舍/图表取舍，必须先 AskUserQuestion。
3. **不替代人审**：格式校验脚本仅覆盖机械性风险，不评价内容，不夸大结论。
4. **不过度设计**：不自动继承品牌色/Logo，不生成多余文件，不扩大修改范围。
5. **先参考后推理**：已有常见问题收录的，先读对应 FAQ + 范例，再给出修复建议。
6. **锚点先行**：Spec/Plan 模式先写大纲+目录结构到锚点文件，再 NotifyUser；常规模式先写大纲 note，再 NotifyUser。
7. **格式校验闸门**：任何 LaTeX 编译 / Marp 导出后，必须运行 `format_guard.py`，读取 JSON 证据，`errors>0` 则硬阻断并迭代修复至 `errors==0`，审查全部 warning 后方可进入下一步。不可跳过。详见 [格式校验闸门](#格式校验闸门--format-guard-gate)。
8. **TikZ 考量闸门**：LaTeX 撰写/修改路径中，编译前必须完成 TikZ 图必要性考量（可得出"不需要"，不可跳过考量）。若判定需要 TikZ 图，必须提交 GN-004 独立审查必要性、恰当性、目标对齐性，通过后方可实施。详见 [Step 5.5](#step-55-tikz-图必要性考量不可跳过)。
9. **图例外侧原则**：任何含图例的 TikZ/PGFPlots 图表，图例必须放置在绘图区外侧（`legend pos=outer north east` 或 `legend style={at={(x,y)}}` 定位至坐标轴外），禁止图例覆盖图表正文内容。TEX017 会静态校验此约束。

---

## 路由索引 / Route Index

```
用户输入 → 判断载体类型
  ├── LaTeX
  │     ├── 从零撰写   → 路径 A：读 latex-guide.md → 预检环境 → 搭骨架 → 写内容 → 编译 → 🚦闸门
  │     ├── 增量修改   → 路径 B：读目标文件 → 查 latex-faq.md → 修改 → 编译 → 🚦闸门
  │     ├── 格式问题   → 路径 C：查 latex-faq.md → 参考能力披露链 → 修复 → 编译 → 🚦闸门
  │     └── 结构治理   → 路径 D：读 latex-capability-map.md → AskUserQuestion 对齐 → 执行
  └── Marp
        ├── 从零撰写   → 路径 E：读 marp-guide.md → 预检环境 → 继承 front matter → 写内容 → 🚦闸门
        ├── 增量修改   → 路径 F：读目标文件 → 查 marp-faq.md → 修改 → 🚦闸门
        ├── 格式问题   → 路径 G：查 marp-faq.md → 参考能力披露链 → 修复 → 🚦闸门
        └── 结构治理   → 路径 H：读 marp-capability-map.md → AskUserQuestion 对齐 → 执行
```
> 🚦 = 格式校验闸门：`format_guard.py` → JSON 证据 → `errors==0` → 审查 warnings → 通过后方可继续

---

## 关键 CLI 命令 / Key CLI Commands

### LaTeX 编译（xelatex）

```bash
# 单次编译
xelatex -interaction=nonstopmode -shell-escape main.tex

# 带参考文献的完整链
xelatex -interaction=nonstopmode main.tex
biber main
xelatex -interaction=nonstopmode main.tex
xelatex -interaction=nonstopmode main.tex
```

### Marp CLI

```bash
# 导出 HTML
marp slide.md -o slide.html

# 导出 PDF
marp slide.md --pdf -o slide.pdf

# 预览（开发时）
marp -s .
```

### 格式校验闸门 / Format Guard Gate

> 🚨 **硬闸门规则**：任何 LaTeX / Marp 文档在编译/导出后，必须运行 format_guard.py 并以 JSON 证据判定是否可继续。未通过闸门的文档不得进入下一步（交付/合流/NotifyUser）。

#### CLI 命令

```bash
# 全量检查（默认：静态 + 视觉 + TikZ + 图例，自动检测依赖）
python scripts/format_guard.py <target> --out-dir <out> --out-prefix <prefix>

# 跳过 Playwright 视觉溢出检测（纯静态模式，适合无浏览器环境）
python scripts/format_guard.py <target> --skip-visual

# 跳过 TikZ 包围盒重叠检测（CI 或无 LaTeX 环境）
python scripts/format_guard.py <target> --skip-tikz-overlap

# 跳过图例位置校验
python scripts/format_guard.py <target> --skip-legend-check
```

#### 退出码与阻断判定

| exit_code | 含义 | 行为 |
|-----------|------|------|
| **2** | 存在 hard error（TEX008重度Overfull、MARP001分隔符非法、TEX005缺少\end{document}、TEX016文字重叠等） | **硬阻断**：必须修复全部 error 并重跑校验，直至 exit_code=0 |
| **0** | 无 hard error | 允许继续，但必须审查全部 warning 并对照编译 log 逐条判定 |

#### 证据链要求

每次编译后，agent 必须：
1. **跑 format_guard.py** → 产出 `<prefix>.json`（机器可读证据）
2. **读 JSON 中的 `overall.errors`**：`>0` → 阻断，逐条修复后重跑
3. **读 JSON 中所有 `severity=="warning"` 条目**，对照实际编译 log 逐条判定是否可接受
4. **读实际编译 log**（LaTeX `.log` / Marp 终端输出）→ 交叉验证 JSON 报告的溢出信号
5. **Marp 视觉验证**：format_guard.py 默认会同时运行静态高度估算（MARP015）和 Playwright 像素级溢出检测（VISUAL004），交叉验证后判定修复方案。若环境无浏览器可用，加 `--skip-visual` 回退到纯静态模式。
6. **不可跳过**：即使编译 log 看起来干净，也必须跑 format_guard.py 作为独立交叉验证

#### 迭代修复循环

```
编译 → format_guard.py → 读 JSON → errors>0?
  ├── YES → 逐条修复 → 重新编译 → 回到 format_guard.py
  └── NO  → 审查 warnings → 对照编译 log 判定
              ├── 有不可接受的 warning → 修复 → 重新编译
              └── 全部可接受 → 闸门通过，允许下一步
```

#### 报告格式

- `<prefix>.json`：机器可读，结构化字段 `files[].messages[].{severity, code, message, line}` + `overall.{errors, warnings, files_scanned}`
- `<prefix>.md`：人类可读 Markdown 表格
- 仅覆盖机械性格式风险，不替代人工审查，不评价内容质量

---

## LaTeX 路径 A：从零撰写

### Step 1: 读取引导文档
必须先读 `references/latex-guide.md`。

### Step 2: 环境预检
执行 `references/install-preflight.md` 中的预检流程：
- 检查 xelatex / biber 是否可用
- 如不可用，按原生源或清华源给出安装命令
- 增量修改路径跳过此步

### Step 3: 搭建目录结构（模块化模式）
```
project/
  main.tex              # ~70行，仅做 \input{} 组装
  preamble/
    packages.tex        # 宏包列表
    macros.tex          # 自定义宏
  sections/
    00_abstract.tex
    01_intro.tex
    ...
  figures/
  tables/
  bib/
    refs.bib
```

### Step 4: 继承 preamble
从 `references/latex-reference/main_cn.tex` 继承：
- 宏包列表与顺序
- ctex 中文配置
- booktabs 表格风格
- `[H]` 浮动锚定模式

### Step 5: 写入内容
每节一文件，`\input{sections/...}` 组装。示例见 `examples/latex_min_cn/main.tex`。

### Step 5.5: TikZ 图必要性考量（不可跳过）
**此步骤不可跳过。** 在编译前，必须完成 TikZ 图必要性分析。可得出结论"不需要"，但不能不进行考量。
1. 阅读 `references/latex-guide.md` §7（TikZ 图与正文分离策略），了解 TikZ 能力边界
2. 审视正文内容，识别以下可增强可读性的场景：
   - 系统架构 / 组件关系 → 框图
   - 数据流 / 流程 / 状态机 → 流程图
   - 多维度对比 / 矩阵 → 示意图
   - 数学关系 / 几何结构 → 示意几何图
   - 时间线 / 阶段演进 → 时序图
3. 对每个候选场景，评估：
   - **必要性**：图能否显著降低理解门槛？（不可仅因"好看"而加图）
   - **恰当性**：TikZ 是否为表达该信息的最佳载体？（表格/列表是否更合适？）
   - **目标对齐性**：图是否服务于论文核心论点？（装饰性图不应加入）
4. 输出判定结果（两种可能）：
   - **不需要**：明确写出判定依据（如"信息密度低，表格已充分表达"）→ 记录到 note 后跳过
   - **需要**：生成具体方案（图类型 + 位置 + 关键节点/元素描述）→ **必须提交 GN-004 独立审查**（审查必要性、恰当性、目标对齐性）→ GN-004 通过后方可进入编译
5. TikZ 方案经 GN-004 审查通过后，按 `references/latex-guide.md` §7 的分离策略实施：简单图内联于 sections，复杂图外置到 `figures/`

### Step 6: 编译验证 + 格式校验闸门
```bash
xelatex -interaction=nonstopmode main.tex
```
编译后必须执行：
1. 运行 `format_guard.py main.tex`（产出 JSON + MD 报告）
2. 读 JSON 中的 `overall.errors`：`>0` → 逐条修复 source 后重新编译，重复至 `errors==0`
3. 读 JSON 中所有 `severity=="warning"` 条目，对照 `.log` 逐条判定是否可接受
4. 闸门通过条件：`errors==0` 且全部 warning 已审查（见 [格式校验闸门](#格式校验闸门--format-guard-gate)）
5. 交付前必须无新增 Overfull，format_guard JSON 作为证据留痕

---

## LaTeX 路径 B：增量修改

1. 读取目标文件 + 对应章节文件
2. 读取 `references/latex-faq.md`，确认是否已有对应问题参考
3. 诊断问题类型：
   - **纯排版**（缩放/锚定/间距/Overfull）→ 直接修改
   - **语义改动**（删节/改结构）→ AskUserQuestion
4. **TikZ 图补充考量**：审视修改后的内容，判断是否有新增的图需求。若内容涉及架构/流程/对比/数学关系等需可视化增强的场景，按 [Step 5.5 TikZ 考量](#step-55-tikz-图必要性考量不可跳过) 流程执行（可跳过，不可不考量；若需要则走 GN-004）。
5. 修改后 xelatex 编译验证，并通过格式校验闸门（`format_guard.py` → `errors==0`）
6. 跳过环境预检

---

## Marp 路径 E：从零撰写

### Step 1: 读取引导文档
必须先读 `references/marp-guide.md`。

### Step 2: 环境预检
- 检查 marp-cli 是否可用：`marp --version`
- 如不可用：`npm install -g @marp-team/marp-cli`
- 如 npm 不可用，给出清华源/原生源安装 node 的命令
- 增量修改路径跳过此步

### Step 3: 继承 Front Matter 骨架
从 `references/marp-reference.md` 继承：
```yaml
---
marp: true
theme: default
paginate: true
backgroundColor: '#fff'
color: '#333'
style: |
  :root { --color-accent: #0366d6; }
  section { font-size: 32px; padding: 80px 100px; line-height: 1.6; }
  h1 { font-size: 2.5em; }
  h2 { font-size: 1.8em; }
  h3 { font-size: 1.3em; }
---
```

> **配色层级强制约束**：标题色（h1/h2）必须与正文色形成视觉层级区分——禁止标题与正文同色。必须使用 `--color-heading`（或等价变量）以低饱和深色（如 `#1B2A3B`）渲染标题，`--color-text`（如 `#2D2D2D`）渲染正文。`strong` 加粗文本使用标题色以强化关键词视觉突出度。详细色值见 `references/marp-guide.md` §一。**每页关键信息（结论、数字、对比结论）必须通过 `**strong**` 或 `<em>` 标签获得视觉突出，不可与正文同色无声淹没。**

### Step 4: 按内容节奏编排
大标题页 → 概念定义页 → 详细论述页 → 总结页

### Step 5: 分页纪律
- `---` 独占行
- 文件以换行结束
- 无连续分隔符

### Step 6: 校验 + 格式校验闸门
- 确认 front matter 完整 + 分隔符纪律 + EOF newline
- **必须运行** `format_guard.py slide.md`（产出 JSON + MD 报告）
- 读 JSON 中 `overall.errors`：`>0` → 逐条修复后重新校验，重复至 `errors==0`
- 读 JSON 中所有 `severity=="warning"` 条目，对照 Marp 导出日志逐条判定
- 闸门通过条件：`errors==0` 且全部 warning 已审查（见 [格式校验闸门](#格式校验闸门--format-guard-gate)）

---

## Marp 路径 F：增量修改

1. 读取目标文件 + `references/marp-reference.md`（对照正确模式）
2. 读取 `references/marp-faq.md`
3. 诊断：
   - **纯排版**（front matter/分隔符/EOF/参数调整）→ 直接修改
   - **语义改动**（删页/改内容/拆页）→ AskUserQuestion
4. **检查配色层级**：确认 h1/h2 标题色与正文色是否形成视觉区分（禁止同色），关键信息是否通过 `**strong**`/`<em>` 获得视觉突出。必要时修正 front matter 的 `style` 块。详细色值见 `references/marp-guide.md` §一。
5. 修改后通过格式校验闸门（`format_guard.py` → `errors==0`）
6. 跳过环境预检

---

## LaTeX 常见问题处理（路径 C）

### 能力披露链
```
用户反馈 → 查 latex-faq.md → 对照 LaTeX 经验教训文档案例 → 查 latex-capability-map.md → 执行修复动作 → 编译 → 🚦闸门
```

### 已收录问题与承接路径

| 问题 | 第一参考 | skill 文档 | 执行动作 |
|------|---------|-----------|---------|
| 图不居中/视觉偏移 | 经验教训文档 bounding box 案例 | latex-faq.md §图片 | 调整 `\includegraphics` 参数 / trim clip |
| 表格横向溢出 | 早期tex参考 booktabs 范例 | latex-faq.md §表格 | 换 tabularx / 调整列宽 / 缩写表头 |
| `[H]` 漂移 | 早期tex参考 float 配置 | latex-faq.md §浮动体 | 检查 `\usepackage{float}` + `[H]` |
| 图片文字重叠 | references/latex-reference/main_cn.tex overlay 案例 | latex-faq.md §图片 | 调整 `\vspace` / 拆分 figure |
| 长表拆分 | AC技术报告 longtable 实践 | latex-faq.md §表格 | 使用 longtable / supertabular |
| 导言错误 | 早期tex参考 preamble 顺序 | latex-faq.md §导言 | 对照标准 preamble 顺序修正 |
| TikZ 图例覆盖内容 | latex-guide.md §7.5 图例约束 | latex-faq.md §FAQ-011 | 改用 `legend pos=outer` 或手动外侧定位 |
| TikZ 文字重叠 | TEX016 pdftotext -bbox 检测 | latex-faq.md §FAQ-011 | 调整节点坐标/拆分重叠元素 |

---

## Marp 常见问题处理（路径 G）

### 能力披露链
```
用户反馈 → 查 marp-faq.md → 对照 marp经典参考 正确模式 → 查 marp-capability-map.md → 执行修复动作 → 🚦闸门
```

### 已收录问题与承接路径

| 问题 | 第一参考 | skill 文档 | 执行动作 |
|------|---------|-----------|---------|
| 图片路径错误 | format_guard.py 资产检查 | marp-faq.md §图片 | 修正相对/绝对路径 |
| 内容密度过高 | marp经典参考 排版参数 | marp-faq.md §信息密度 | 拆页 / 减字 / 增大 padding |
| 文字溢出 | format_guard.py MARP008（密度检查） | marp-faq.md §溢出 | split_slide / reduce_density |
| 图片不居中 | marp经典参考 图片模式 | marp-faq.md §图片 | 加 `style="display:block;margin:auto"` |
| 表格溢出/不居中 | marp经典参考 表格写法 | marp-faq.md §表格 | simplify_table / 换宽版布局 |

---

## parallel-sub-agent 策略

### 适用场景
| 场景 | 并行任务 | 说明 |
|------|---------|------|
| LaTeX + Marp 双路线 | LaTeX 文档 + Marp 文档 | 无直接依赖，可并行 |
| 环境策略与锚点策略 | install-preflight | 依赖边界清晰 |
| 多文件格式校验 | 多个 .tex/.md 并行校验 | 每个文件独立 |

### 并行规则
- 每个 parallel-sub-agent 分支必须显式写明各自必读参考文件
- 并行上限：单批 ≤2，全局 ≤3（与 rules-0 §四-4 对齐）
- 每个分支预设失败回退点：回退到上一已完成检查点
- 不可并行场景：新写路径的环境预检必须先于文档创建

---

## AskUserQuestion 触发场景

以下场景必须使用 AskUserQuestion，禁止自行裁决：

| 触发条件 | 问题类型 | 闭合规制 |
|---------|---------|---------|
| 页面内容过多需拆页或删减 | 拆页 / 压缩 / 删减 三选一 | 人类裁决 |
| LaTeX 章节结构需重组 | 调整大纲/章节顺序/引用取舍 | 人类裁决 |
| 信息密度压缩决策 | 减字/缩表/去层级 | 人类裁决 |
| 图表取舍 | 保留/删除/合并 | 人类裁决 |
| 破坏性文件操作 | DeleteFile / Write 覆盖 public/ 或 .trae/rules/ | ec7_action_gate 拦截 |
| [V] 价值判断节点 | 架构定稿/契约冻结/交付前批准 | 双重闸门（GN-004 + AskUserQuestion） |

**原则**：人类不填空，LLM 给选项。任何需要人类输入才能继续的节点，构筑 2-4 个选择项通过 AskUserQuestion 呈现。

---

## NotifyUser 触发场景

| 触发条件 | 前置动作 |
|---------|---------|
| Spec/Plan 模式下大纲、目录结构、关键文件布局已形成 | 先写入锚点文件，再 NotifyUser |
| 常规模式下大纲 note 已完成 | 先在 note 中写明目录结构+大纲+要点，再 NotifyUser |
| 阶段切换/里程碑到达 | NotifyUser（L2 信号） |
| GN-004 降级通知 | NotifyUser 告知"GN-004 不可用，已人工替代" |

---

## 文件索引 / File Index

| 路径 | 用途 |
|------|------|
| `references/latex-guide.md` | LaTeX 从零撰写引导文档 |
| `references/latex-faq.md` | LaTeX 常见问题文档 |
| `references/latex-capability-map.md` | LaTeX 能力披露链 |
| `references/marp-guide.md` | Marp 从零撰写引导文档 |
| `references/marp-faq.md` | Marp 常见问题文档 |
| `references/marp-capability-map.md` | Marp 能力披露链 |
| `references/install-preflight.md` | 环境预检与安装策略 |
| `references/problem-capability-registry.md` | 常见问题总表与能力承接设计 |
| `examples/latex_min_cn/` | LaTeX 中文最小范例 |
| `examples/latex_min_en/` | LaTeX 英文最小范例 |
| `examples/marp_min_cn.md` | Marp 中文最小范例 |
| `examples/marp_min_en.md` | Marp 英文最小范例 |
| `scripts/format_guard.py` | 极简格式性校验脚本 |
| `references/latex-reference/main_cn.tex` | LaTeX 核心参考本体（早期tex参考） |
| `references/latex-reference/long-practice-cn.tex` | LaTeX 参考本体：长程实践主文件 |
| `references/latex-reference/ac-report-cn.tex` | LaTeX 参考本体：AC技术报告主文件 |
| `references/marp-reference.md` | Marp 核心参考本体（经典参考长程实践v2） |
| `evals/smoke/` | 构建期格式夹具（路由触发验证用例），供后续维护者理解 skill 触发边界 |