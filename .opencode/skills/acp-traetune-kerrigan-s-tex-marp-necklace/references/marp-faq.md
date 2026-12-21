# Marp 常见问题文档

> 用途：Marp 幻灯片 8 类常见格式问题的症状识别、根因分析、修复步骤与代码示例。每个问题附带相关参考链。
>
> 关联文档：`references/marp-reference.md`（排版本体）、`references/marp-guide.md`（撰写引导）、`references/marp-capability-map.md`（能力披露链）。

---

## 1. 图片路径错误

### 症状描述
- 渲染后图片显示为空白或占位图标
- `format_guard.py` 报告资产路径不可解析
- 在不同机器或目录下运行 `marp` 命令时图片有时显示有时不显示

### 根因分析
Marp 对图片路径的解析基准是 **Markdown 文件所在目录**。常见错误：
1. 使用了绝对路径（`C:\Users\...` 或 `/home/...`）
2. 使用了 Windows 反斜杠（`figures\img.png`）
3. 路径相对于项目根目录而非 `.md` 文件目录
4. 图片文件实际不存在（文件名拼写错误、未提交到仓库）

### 修复步骤
1. 确认图片文件确实存在于期望路径
2. 改用相对于 `.md` 文件的**正斜杠**路径
3. 用 `format_guard.py` 扫描验证：
   ```bash
   python "scripts/format_guard.py" "slide.md" --out-dir "." --out-prefix report
   ```
4. 检查报告中的 `referenced_assets` 字段，确认所有资产路径可解析

### 代码示例

```markdown
<!-- 错误：绝对路径 -->
![logo](C:/Users/me/project/img/logo.png)

<!-- 错误：反斜杠 -->
![logo](img\logo.png)

<!-- 正确：相对路径 + 正斜杠 -->
![logo](img/logo.png)

<!-- 正确：相对于 md 文件的子目录 -->
![diagram](figures/architecture/diagram.png)
```

### 相关参考
- `marp-guide.md` 第六节（图片稳健写法）
- `format_guard.py` 资产路径解析逻辑

---

## 2. 内容密度过高

### 症状描述
- 页面底部文字被截断或与页脚/页码重叠
- `format_guard.py` 报告 `overflow_bottom_px > 2` 或 `min_gap_bottom_px < 12`
- 推荐动作中出现 `split_slide` 或 `reduce_density`

### 根因分析
单页信息承载量超出 1280x720 视口在 32px 字号 + 80px/100px padding 下的物理容量。常见原因：
1. 单页中文字数超过 200 字
2. 列表项超过 8 项
3. 表格行数超过 8 行
4. 图片高度超过 60vh
5. h3 下嵌套过多内容

### 修复步骤
1. 确认溢出的具体页面（`format_guard.py` 报告中的 `slide_index`）
2. 评估内容是否可以删减（先 AskUserQuestion 确认删减方向）
3. 按优先级执行：
   - **优先拆页**：将内容按逻辑断点拆为两页
   - **其次减字**：精简冗余表述，合并重复要点
   - **最后调参**：减小 `font-size` 到 28px 或减小 `padding`（仅作为最后手段）
4. 重新渲染验证

### 代码示例

```markdown
<!-- 修复前：单页8个列表项，底部可能溢出 -->
## 系统特性

- 特性1：高性能渲染引擎
- 特性2：分布式缓存层
- 特性3：自动故障转移
- 特性4：实时监控面板
- 特性5：多租户隔离
- 特性6：API版本管理
- 特性7：审计日志
- 特性8：数据加密

<!-- 修复后：拆为两页 -->
## 系统特性（上）

- 特性1：高性能渲染引擎
- 特性2：分布式缓存层
- 特性3：自动故障转移
- 特性4：实时监控面板

---

## 系统特性（下）

- 特性5：多租户隔离
- 特性6：API版本管理
- 特性7：审计日志
- 特性8：数据加密
```

### 相关参考
- `marp-guide.md` 第八节（页面信息密度边界）
- `references/marp-reference.md` 排版参数基线

---

## 3. 文字溢出

### 症状描述
文字溢出分为三种表现：
- **右溢出**：长代码块、宽表格或长 URL 超出右边界
- **下溢出**：页面底部文字被截断，与页脚重叠
- **padding 不足**：文字紧贴页面边缘，视觉压迫感强

### 根因分析
1. **右溢出**：代码块或 URL 无自动换行（`word-break` 未设置），表格列总宽度超过容器宽度
2. **下溢出**：同"内容密度过高"——内容总高度超过可用空间（720px - 160px padding = 560px 可用高度）
3. **padding 不足**：front matter 中 `section` 的 `padding` 值过小，或未设置 padding

### 修复步骤

**右溢出修复：**
1. 为代码块添加 `word-break: break-all` 或 `overflow-wrap: break-word`
2. 长 URL 改用短链或脚注
3. 宽表格按 FAQ #5 处理

**下溢出修复：**
同 FAQ #2（内容密度过高）

**Padding 不足修复：**
1. 确认 front matter 中有 `section { padding: 80px 100px; }`
2. 如果已经设置但仍感觉压迫，增大到 `90px 110px`
3. 注意不要同时大幅增大 padding 和字号，避免可用空间反而缩小

### 代码示例

```css
/* 在 front matter 的 style 块中添加 */
section code {
  word-break: break-all;
  overflow-wrap: break-word;
}

section a {
  word-break: break-all;
  overflow-wrap: break-word;
}
```

### 相关参考
- `format_guard.py` 安全边距检查（`min_gap_bottom_px` / `min_gap_right_px`，警戒 12px/28px）
- `marp-guide.md` 第二节（排版参数基线）和第八节（信息密度边界）

---

## 4. 图片不居中

### 症状描述
- 图片偏左显示，右侧留有大量空白
- 图片看起来"偏右"但实际是 bounding box 导致的视觉错觉
- 在宽屏上图片位置不一致

### 根因分析
Markdown 的 `![alt](src)` 语法生成的 `<img>` 默认是 `display: inline`，会左对齐且受周围文本流影响。Marp 的 default 主题未对 `<img>` 做居中处理。

### 修复步骤
1. 在 front matter 的 `style` 块中为 `img` 添加全局居中样式：

```css
img {
  display: block;
  margin: 0 auto;
  max-width: 100%;
  max-height: 60vh;
}
```

2. 单张图片特殊需求时使用 HTML 标签覆盖：

```html
<img src="figures/diagram.png" alt="架构图" style="display:block;margin:auto;max-width:80%;">
```

### 代码示例

```markdown
<!-- 错误：默认左对齐，无尺寸控制 -->
![架构图](figures/arch.png)

<!-- 正确：通过 front matter 全局样式居中 -->
<!-- 在 front matter 中已设置 img { display: block; margin: 0 auto; ... } -->
![架构图](figures/arch.png)

<!-- 正确：需要特殊尺寸时使用 HTML -->
<img src="figures/arch.png" alt="架构图" style="display:block;margin:auto;width:70%;">
```

### 相关参考
- `marp-guide.md` 第六节（图片稳健写法）
- `references/marp-reference.md` 排版参数

---

## 5. 表格溢出与不居中

### 症状描述
- 表格横向超出页面右边界
- 表格列宽不均，某些列被压缩到无法阅读
- 表格偏左，右侧有大量空白
- `format_guard.py` 报告 `container_overflow` 或 `table_dense`

### 根因分析
Marp 中表格宽度默认为 `width: 100%`，但总列宽（列数 x 每列最小宽度）超过容器宽度时仍会溢出。常见触发条件：
1. 列数超过 4 列
2. 某列包含长代码或无空格的长字符串
3. 表格未设置 `table-layout: fixed` 导致列宽由内容决定
4. 表格在 `center-statement` 等非标准布局页中使用

### 修复步骤

**宽表处理：**
1. 评估是否可以减列（合并次要信息列）
2. 缩写表头（如"平均响应时间"缩为"平均延迟"）
3. 对长字符串列添加 `word-break: break-all`
4. 使用 `font-size: 0.7em` 缩表（不推荐低于 0.65em）
5. 若上述均不可行，拆为两表或改用列表逐行展示

**列宽控制：**
- 在 front matter 中添加 `table-layout: fixed` + 列宽分配
- 或在 Markdown 中通过 HTML `<table>` 标签精确控制列宽

### 代码示例

```css
/* front matter 中添加 */
table {
  border-collapse: collapse;
  width: 100%;
  font-size: 0.75em;
  table-layout: fixed;
}
th, td {
  border: 1px solid #ddd;
  padding: 8px 12px;
  text-align: left;
  word-break: break-all;
  overflow-wrap: break-word;
}
th { background-color: #f6f8fa; font-weight: bold; }
```

```markdown
<!-- 宽表拆为两表示例 -->

<!-- 原表（5列，可能溢出） -->
| ID | 名称 | 类型 | 创建时间 | 状态 |
|----|------|------|---------|------|
| 1 | ... | ... | ... | ... |

<!-- 拆为 -->
| ID | 名称 | 类型 |
|----|------|------|
| 1 | ... | ... |

| ID | 创建时间 | 状态 |
|----|---------|------|
| 1 | ... | ... |
```

### 相关参考
- `marp-guide.md` 第七节（表格稳健写法）
- `references/marp-reference.md` 表格样式参考

---

## 6. 分页异常

### 症状描述
- 渲染后多页内容合并到一页
- 本应分页的地方出现一条水平线（`<hr>`）
- `format_guard.py` 报告 `---` 分隔符格式错误
- 连续出现空白页

### 根因分析
Marp 将 `---` 解析为分页符有三个硬性条件：
1. `---` 独占一行（前后无其他字符）
2. `---` 前不能有空行（空行会使 `---` 被解析为 `<hr>` 而非分页符）
3. 前后内容不能与 `---` 同行

常见错误模式：
- 在 `---` 前留了空行
- `---` 后跟了注释（`--- <!-- comment -->`）
- `---` 前有缩进（空格或 tab）
- 连续两个 `---` 之间无内容

### 修复步骤
1. 检查所有 `---` 是否独占行且前后无空行
2. 确保连续 `---` 之间有内容（至少一个非空行）
3. 将 `<!-- _class: ... -->` 指令放在 `---` **之后**的独立行

### 代码示例

```markdown
<!-- 错误1：分隔符前有空行 -->

# 标题

---

<!-- 错误2：分隔符与注释同行 -->
--- <!-- _class: center-statement -->

<!-- 错误3：连续分隔符 -->
---

---

<!-- 正确模式 -->
# 上一页内容

---

<!-- _class: center-statement -->

# 下一页标题
```

### 相关参考
- `marp-guide.md` 第十节（分页纪律）
- `format_guard.py` `_check_marp()` 函数（MARP001/MARP002/MARP006 检查项）

---

## 7. Front Matter 缺失或错误

### 症状描述
- Marp CLI 不识别文件为幻灯片（当作普通 Markdown 渲染）
- 样式不生效，使用浏览器默认样式
- `format_guard.py` 报告 front matter 锚点缺失
- 页码不显示或主题不生效

### 根因分析
Marp 依赖 YAML front matter 声明文件类型和渲染参数。缺少 `marp: true` 是最常见的根因——没有此行，Marp CLI 不会将此文件当作幻灯片处理。

其他常见错误：
1. 首行不是 `---`（front matter 必须在文件最开头）
2. `marp: true` 拼写错误（如 `marp: True`、`Marp: true`）
3. `style: |` 中的管道符缺失（导致 CSS 被当 YAML 解析）
4. front matter 未正确闭合（末尾缺少 `---`）
5. YAML 缩进错误（`style` 内容块缩进不一致）

### 修复步骤
1. 确认文件第一行是 `---`
2. 确认 `marp: true` 在 front matter 中（小写 m）
3. 确认 `style: |` 后有 CSS 内容且缩进一致
4. 确认 front matter 以第二个 `---` 闭合
5. 从 `marp-guide.md` 第三节复制完整骨架替换

### 代码示例

```yaml
# 正确的最小 front matter
---
marp: true
theme: default
paginate: true
backgroundColor: #fff
style: |
  section {
    font-size: 32px;
    padding: 80px 100px;
  }
---

# 第一页标题

内容开始。
```

### 相关参考
- `marp-guide.md` 第三节（Front Matter 完整骨架）
- `references/marp-reference.md` L1-L48（front matter 原始参考）
- `format_guard.py` `_split_front_matter()` 函数（L223-L237）

---

## 8. 配色不协调

### 症状描述
- 正文与背景对比度不足，文字难以阅读
- 多种高饱和度颜色同时使用，视觉混乱
- 强调色与正文色冲突（如红色强调 + 蓝色正文）
- 无意中继承了 SRO 品牌色（`#0D5C75`、`#14B8A6`）
- `format_guard.py`（品牌路径）报告配色违例

### 根因分析
1. **对比度不足**：浅灰文字（`#999`）在白色背景上对比度仅 2.85:1，远低于 WCAG AA 要求的 4.5:1
2. **色彩过多**：超过 3 种不同色相的颜色同时出现
3. **品牌色误用**：从 SRO 模板复制时未替换色值
4. **缺少 CSS 变量**：色值硬编码在各选择器中，修改时遗漏导致不一致

### 修复步骤
1. 使用中性配色（`#333` 正文 / `#0366d6` 强调 / `#fff` 背景）作为基线
2. 所有颜色通过 `:root` CSS 变量统一定义
3. 用 [WebAIM Contrast Checker](https://webaim.org/resources/contrastchecker/) 验证正文/背景对比度 >= 4.5:1
4. 限制色相种类：正文色 + 强调色 + 次级色，不超过 3 种
5. 如果之前继承了 SRO 品牌色，替换为中性色值

### 代码示例

```css
/* 错误：低对比度正文 + 品牌色 */
:root {
  --color-text: #999;          /* 对比度不足 */
  --color-accent: #0D5C75;    /* SRO 品牌色 */
}

/* 正确：高对比度中性配色 */
:root {
  --color-bg: #fff;
  --color-text: #333;          /* WCAG AA 通过 */
  --color-accent: #0366d6;    /* 中性蓝色，非品牌专属 */
  --color-text-secondary: #555; /* 仅用于辅助文字 */
}

section { background-color: var(--color-bg); color: var(--color-text); }
h1, h2 { color: var(--color-text); }
em { color: var(--color-accent); }
```

### 相关参考
- `marp-guide.md` 第一节（最低限度配色参考）和第四节（CSS 变量模式）
- `references/marp-reference.md` L7-L12（CSS 变量定义原型）
- `format_guard.py` 配色校验逻辑（品牌路径专属，通用路径不强制色值）
