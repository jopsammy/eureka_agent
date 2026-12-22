# 图表规划 note

> 本文档独立于正文，专门记录论文《长程实践：超越单次能力的结构下限》的图表规划与插入策略。
> 每一张图/表至少需要写明：图名、服务章节、插入位置、图像内容、传达意图、传达目标、生成提示词、文件名或标识。
> 正文写作过程中逐章补写，最终在图片处理阶段集中落盘。

---

## 核心图（5 张，策略文档 v3 §6.1 定义）

### 图1：单次闭环 vs 长程实践对比图
- **图名**：单次闭环与长程实践的结构对比
- **服务章节**：§2 严格定义
- **插入位置**：§2 定义给出后的第一次可视化解释
- **图像内容**：左侧为单次闭环（单环，输入→输出），右侧为长程实践（多检查点链，中间有不可预计算的依赖箭头断裂）
- **传达意图**：让读者一眼理解"长程不是更久，而是结构不同"
- **传达目标**：学术审稿人 — 理解定义的精确边界；产业决策者 — 建立"这不是加长版单次任务"的第一印象
- **生成提示词**：A minimalist academic diagram in flat vector style, contrasting two systems. On the left, a smooth continuous circular loop labeled 'Single-step'. On the right, a sequence of broken nodes connected by chained arrows passing through a gray fog area, labeled 'Long-Horizon'. Clean lines, tech blue and warning red accents, white background, high clarity, UI/UX diagram style.
- **文件名**：`fig_single_vs_long.png` / `fig_single_vs_long.tex`

### 图2：四种来源穷举图
- **图名**：关键输入当前不可得的四种来源
- **服务章节**：§3 四种来源
- **插入位置**：§3 完成四种来源推导后，作为总结性可视化
- **图像内容**：中心为"关键输入当前不可得"，向外分四支：认知缺口 / 媒介强制 / 决策分叉 / 外部漂移
- **传达意图**：证明这四种来源是穷举而非枚举，建立论证完备性
- **传达目标**：学术审稿人 — 验证穷举逻辑的闭合性；研究综述者 — 作为与其他分类体系的对比锚点
- **生成提示词**：A clear logical decision tree diagram in flat vector style. Starting from a single root node on the left branching out into two, and then one of them branching into three terminal nodes. The nodes should look like data blocks. Clean geometric shapes, thin connecting lines, minimalist aesthetic, academic infographic style, white background.
- **文件名**：`fig_four_sources.png` / `fig_four_sources.tex`

### 图3：三层结构下限层级图
- **图名**：长程实践的三层结构下限
- **服务章节**：§5 条件体系
- **插入位置**：§5 开篇或三层关系首次展开处
- **图像内容**：自上而下三层：运载前提（准入边界）→ 逻辑必要条件（断裂防护）→ 工程补偿条件（脆弱性缓解），层间有箭头和标注
- **传达意图**：让读者理解这不是13条同质清单，而是有层级和依赖的结构
- **传达目标**：学术审稿人 — 理解层级推导关系；产业决策者 — 知道该从哪一层开始检查自己的系统
- **生成提示词**：A conceptual architectural cross-section diagram in flat vector design. A solid dark-gray foundation layer at the bottom, supporting six vertical pillars in the middle layer. The pillars are surrounded by an outer protective scaffold or shield layer in semi-transparent blue. Minimalist, technical blueprint style, clean white background, conveying structural stability.
- **文件名**：`fig_three_layers.png` / `fig_three_layers.tex`

### 图4：人-机双重运载前提对照图
- **图名**：人类与 LLM 的运载前提对称性与不对称性
- **服务章节**：§5 条件体系（运载前提小节）
- **插入位置**：§5 运载前提讨论中
- **图像内容**：双栏镜像图，左栏机器元素（齿轮/运算核心），右栏人类元素（眼睛/天平），中间"长程连续性"中轴贯穿
- **传达意图**：一次讲清 LLM 与人类在承载长程实践时的资格对称性与执行/价值不对称性
- **传达目标**：学术审稿人 — 防止把"运载前提"误解为"AI特有缺陷"；所有读者 — 建立"人类同样面临此问题"的认知
- **生成提示词**：A symmetrical split-screen infographic diagram. The left side features abstract AI computing elements like simple nodes, the right side features abstract human elements like an eye and a scale. A strong central vertical axis connects them, with supporting arms reaching out from both sides to hold up the central axis. Clean flat vector style, minimalist, academic presentation, white background.
- **文件名**：`fig_transport_prereqs.png` / `fig_transport_prereqs.tex`

### 图5：三段非蕴含链图
- **图名**：单次能力与长程能力的非蕴含链
- **服务章节**：§7 能力错位
- **插入位置**：§7 核心论证段落
- **图像内容**：三个方块横向排列，中间用带红色叉号的箭头连接：[单次能力强]→(X)→[单检查点完成]→(X)→[跨检查点推进]→(X)→[长程Benchmark高分]
- **传达意图**：把"单次能力 != 长程能力"压缩成全篇最强、最易被截图转发的记忆点
- **传达目标**：所有读者 — 这是论文最核心的传播钩子；学术审稿人 — 每一段非蕴含都有对应的命题和反例支撑
- **生成提示词**：A simple progressive flow diagram with three distinct rectangular blocks arranged horizontally. Between each block is a prominent arrow that has a bold red 'X' through it, symbolizing non-implication. Flat vector design, minimalist, stark contrast between neutral blocks and the red negation symbols, clean white background, highly legible academic figure.
- **文件名**：`fig_non_implication_chain.png` / `fig_non_implication_chain.tex`

---

## 可选图表（2 张，策略文档 v3 §6.2 定义）

### 图6：断裂升级图
- **图名**：软断裂到硬断裂的升级路径
- **服务章节**：§3 或 §5
- **插入位置**：待正文确定
- **图像内容**：展示哪些缺口是软断裂、哪些在依赖结构下升级成硬断裂
- **传达意图**：说明并非所有信息缺口都致命，但特定类型的缺口会在依赖链中放大
- **传达目标**：学术审稿人 — 细化断裂的类型学
- **生成提示词**：待定
- **文件名**：`fig_fracture_escalation.png`

### 表1：条件覆盖映射表
- **表名**：外部样本对 13 条条件的覆盖与缺口映射
- **服务章节**：§6 外部样本验证
- **插入位置**：§6 完成外部样本分析后
- **表格内容**：行=13条条件，列=Claude Code、SWE-agent等外部样本，单元格=覆盖/缺口/不适用。
- **传达意图**：让读者快速看到哪些条件已被外部工程验证、哪些仍是理论缺口，强化“本文是下限理论”的定位。
- **传达目标**：产业决策者 — 可直接对照检查自己的系统；学术审稿人 — 体现论证的诚实性，避免将外部样本包装成完美解。
- **文件名**：`tab_condition_mapping.tex`

---

## 表格补充（策略文档 v3 §6.3 建议）

以下内容更适合以表格形式呈现，将在正文写作中确定是否单独建表文件：

1. 13 条条件的层级与作用表
2. 断裂类型与条件映射表
3. 三段非蕴含命题与对应最小反例表
