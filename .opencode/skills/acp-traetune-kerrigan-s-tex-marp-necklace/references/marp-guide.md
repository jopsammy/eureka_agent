# Marp 从零撰写引导文档

> 用途：作为 `acp-traetune-kerrigan-s-tex-marp-necklace` skill 的 Marp 新写入口——继承本文档的排版参数基线、front matter 骨架和内容编排纪律后，再按任务需求写入具体内容。
>
> 必读参考：`references/marp-reference.md` ——本文档的全部排版参数、CSS 变量模式、语义 slide 类均从该参考提炼，是 Marp 生产级排版的实践本体。

---

## 一、最低限度配色参考

Marp 幻灯片采用**中性低饱和冷色调**配色（性冷淡风），不继承 SRO 品牌色（`#0D5C75`、`#14B8A6` 等），保持通用性与可移植性。**关键约束**：标题色必须与正文色形成视觉层级区分——标题用低饱和深蓝灰，正文用中性深灰，禁止标题与正文同色。

| 角色 | 色值 | 用途 |
|------|------|------|
| 背景色 (`--color-bg`) | `#fff` | 页面背景 |
| 正文色 (`--color-text`) | `#2D2D2D` | 正文段落、列表 |
| 标题色 (`--color-heading`) | `#1B2A3B` | h1/h2 标题专用——低饱和深蓝灰，与正文形成层级区分 |
| 强调色 (`--color-accent`) | `#5D727D` | 链接、`<em>` 强调、h3 左边框 |
| 次级文字 (`--color-text-secondary`) | `#757575` | 引文、脚注、辅助说明 |
| 表格边框 (`--color-border`) | `#D0D0D0` | 表格分隔线 |
| 代码背景 | `#f6f8fa` | 内联代码 `<code>` 背景 |

```css
:root {
  --color-bg: #fff;
  --color-text: #2D2D2D;
  --color-heading: #1B2A3B;
  --color-accent: #5D727D;
  --color-text-secondary: #757575;
  --color-border: #D0D0D0;
}
section {
  background-color: var(--color-bg);
  color: var(--color-text);
}
h1, h2 { color: var(--color-heading); }
h3 { color: var(--color-text); }
em { color: var(--color-accent); }
strong { color: var(--color-heading); }
```

**配色设计原则**：
- **标题 ≠ 正文**：h1/h2 使用 `--color-heading`（`#1B2A3B`），h3 及以下使用 `--color-text`（`#2D2D2D`），形成三级视觉层级
- **正文字色**：`#2D2D2D` 在白色背景上 WCAG AAA 12.6:1，久看不刺眼
- **标题色**：`#1B2A3B` 低饱和深蓝灰（饱~28%），WCAG AAA 12.3:1，与正文区分明确但不喧闹
- **强调色**：`#5D727D` 低饱和冷蓝灰（饱~15%），WCAG AA 4.8:1
- **strong 加粗**使用 `--color-heading` 色值进一步强化关键词视觉突出度
- 不引入品牌专属色值。新增 `--color-border` 替代硬编码 `#ddd`。

---

## 二、排版参数基线

以下参数继承自 `references/marp-reference.md`，是 Marp 幻灯片最小可接受排版质量的工程下限。

| 参数 | 值 | 说明 |
|------|-----|------|
| `font-size` | `32px` | 正文基准字号 |
| `padding` | `80px 100px` | 页面内边距（上下 80px，左右 100px） |
| `line-height` | `1.6` | 行高倍数 |
| `h1` | `2.5em` | 一级标题（~80px），`margin-bottom: 0.6em` |
| `h2` | `1.8em` | 二级标题（~58px），`margin-bottom: 0.8em` |
| `h3` | `1.3em` | 三级标题（~42px），左侧 `6px solid var(--color-accent)` 边框 |
| `font-family` | `system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif` | 系统字体栈，零外部依赖 |
| `ul padding-left` | `1.2em` | 无序列表缩进 |
| `li margin-bottom` | `0.8em` | 列表项间距 |

```css
section {
  font-size: 32px;
  padding: 80px 100px;
  line-height: 1.6;
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
}
h1 { font-size: 2.5em; margin-bottom: 0.6em; font-weight: bold; }
h2 { font-size: 1.8em; margin-bottom: 0.8em; font-weight: bold; }
h3 {
  font-size: 1.3em;
  border-left: 6px solid var(--color-accent);
  padding-left: 15px;
}
```

---

## 三、Front Matter 完整骨架

每份 Marp 文档必须以完整 front matter 开头。以下是**中性配色版**骨架（直接复制使用）：

```yaml
---
marp: true
theme: default
paginate: true
backgroundColor: #fff
style: |
  :root {
    --color-bg: #fff;
    --color-text: #2D2D2D;
    --color-heading: #1B2A3B;
    --color-accent: #5D727D;
    --color-text-secondary: #757575;
    --color-border: #D0D0D0;
    --font-system: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  }
  section {
    background-color: var(--color-bg);
    color: var(--color-text);
    font-family: var(--font-system);
    font-size: 32px;
    padding: 80px 100px;
    line-height: 1.6;
  }
  h1, h2 { color: var(--color-heading); font-weight: bold; margin-top: 0; }
  h1 { font-size: 2.5em; margin-bottom: 0.6em; }
  h2 { font-size: 1.8em; margin-bottom: 0.8em; }
  h3 {
    font-size: 1.3em;
    color: var(--color-text);
    border-left: 6px solid var(--color-accent);
    padding-left: 15px;
  }
  strong { color: var(--color-heading); font-weight: 800; }
  em { color: var(--color-accent); font-style: normal; font-weight: bold; }
  ul { padding-left: 1.2em; }
  li { margin-bottom: 0.8em; }
  section.center-statement {
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    text-align: center;
  }
  section.center-statement h1 { font-size: 3em; line-height: 1.2; }
  section.center-statement p { font-size: 1.5em; color: var(--color-text); opacity: 0.8; }
  section.section-divider {
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    text-align: center;
    background-color: #f5f5f5;
  }
  section.section-divider h2 { font-size: 2.2em; }
  table { border-collapse: collapse; width: 100%; font-size: 0.75em; }
  th, td { border: 1px solid var(--color-border); padding: 8px 12px; text-align: left; }
  th { background-color: #f6f8fa; font-weight: bold; }
  img { display: block; margin: 0 auto; max-width: 100%; max-height: 60vh; }
---
```

关键字段说明：

| 字段 | 必填 | 说明 |
|------|------|------|
| `marp: true` | 是 | 声明此文件为 Marp 幻灯片 |
| `theme: default` | 是 | 使用 Marp 内置 default 主题（CSS 变量均在 `style` 中覆盖） |
| `paginate: true` | 推荐 | 显示页码 |
| `backgroundColor` | 推荐 | 页面背景色（`#fff`） |
| `style` | 是 | CSS 变量 + section/h1/h2/h3/语义类样式 |

---

## 四、CSS 变量模式

采用 `:root` 下定义的 CSS 自定义属性，统一管理全局视觉参数。

```css
:root {
  --color-bg: #fff;              /* 页面背景 */
  --color-text: #2D2D2D;         /* 正文颜色 */
  --color-accent: #5D727D;       /* 强调色 */
  --color-text-secondary: #757575; /* 次级文字 */
  --color-border: #D0D0D0;       /* 表格边框 */
  --font-system: system-ui, ...;  /* 系统字体栈 */
}
```

所有 `section` 内的颜色引用必须通过 CSS 变量，禁止在单个选择器中硬编码色值。这保证：
- 换主题时只需修改 `:root` 变量
- 品牌路径可覆盖变量值而不改结构
- 校验脚本可通过检查变量使用情况判定配色一致性

---

## 五、语义 Slide 类设计范式

### 5.1 当前已定义类

| 类名 | 效果 | 适用场景 |
|------|------|---------|
| `center-statement` | flex 居中全屏，h1 3em，p 1.5em + 0.8 透明度 | 标题页、结语页、核心声明页 |
| `section-divider` | flex 居中全屏，灰色背景 `#f5f5f5`，h2 2.2em | 章节过渡页 |

### 5.2 使用方式

```markdown
<!-- _class: center-statement -->

# 演示标题

副标题或简要说明

---

<!-- _class: section-divider -->

## 第二章

---

## 内容页标题

正文内容。
```

### 5.3 扩展指南

如需新增语义类，遵循以下原则：
- 类名用连字符小写（`kebab-case`）
- 每个类只承载一个语义目的，不混合多个角色
- 在前端 matter 的 `style` 块中定义，保持单文件自包含
- 新增类不改变现有类的行为（开闭原则）

---

## 六、图片稳健写法

### 6.1 路径规范

Marp 中图片路径的实际解析基准是**Markdown 文件所在目录**。推荐使用相对于 Markdown 文件的路径：

```markdown
<!-- 推荐：相对于 md 文件的路径 -->
![描述](figures/diagram.png)

<!-- 避免：绝对路径（在不同机器上不可移植） -->
![描述](/home/user/project/figures/diagram.png)

<!-- 避免：Windows 风格反斜杠 -->
![描述](figures\diagram.png)
```

### 6.2 居中与尺寸控制

通过 front matter 中的 `img` 全局样式实现居中：

```css
img { display: block; margin: 0 auto; max-width: 100%; max-height: 60vh; }
```

单张图片的特殊尺寸控制在 Markdown 中通过 HTML 属性覆盖：

```html
<img src="figures/diagram.png" alt="描述" style="display:block;margin:auto;max-width:80%;max-height:50vh;">
```

### 6.3 图片稳健检查清单

- [ ] 路径使用正斜杠 `/`
- [ ] 路径相对于 `.md` 文件位置可解析
- [ ] 图片文件实际存在（`format_guard.py` 可自动检测）
- [ ] `max-height` 不超过 `60vh`，防止溢出
- [ ] `display: block; margin: 0 auto` 确保居中

---

## 七、表格稳健写法

### 7.1 不溢出的表格模式

通过 front matter 全局样式 + 内容侧合理设计实现表格不溢出：

```css
table { border-collapse: collapse; width: 100%; font-size: 0.75em; }
th, td { border: 1px solid #ddd; padding: 8px 12px; text-align: left; }
th { background-color: #f6f8fa; font-weight: bold; }
```

### 7.2 表格信息密度边界

| 约束维度 | 上限 | 说明 |
|----------|------|------|
| 列数 | 4列 | 超过4列时在 1280px 宽度下单元格内容挤压严重 |
| 行数 | 8行 | 含表头不超过9行，超过则页面下半部可能溢出 |
| 单元格字数 | 20字/格 | 中文约20字，英文约15词 |
| 首列宽度 | 不超过 35% | 首列通常为标签列，过宽挤压数据列 |

### 7.3 超限处理策略

当表格超出上述边界时，按以下优先级处理：

1. **减列**：合并次要列，或用脚注替代非关键列
2. **拆表**：将一个宽表拆为两个窄表
3. **缩字**：缩写表头，精简单元格文字
4. **拆页**：若行数过多，按逻辑分组拆为两页
5. **换布局**：改用列表逐项展开（放弃表格形式）

### 7.4 表格写法示例

```markdown
| 参数 | 值 | 说明 |
|------|-----|------|
| font-size | 32px | 正文基准字号 |
| padding | 80px 100px | 页面内边距 |
| line-height | 1.6 | 行高倍数 |
```

---

## 八、页面信息密度边界

单页 Marp 幻灯片的信息承载量有硬性上限。以下边界基于 1280x720 视口、32px 字号、80px+100px padding 推导。

| 指标 | 安全上限 | 警戒线 | 溢出风险 |
|------|---------|--------|---------|
| 总字数（中文） | 150字 | 200字 | >200字时底部可能溢出 |
| 总词数（英文） | 100词 | 150词 | >150词时底部可能溢出 |
| 列表项数 | 6项 | 8项 | >8项时需检查是否溢出 |
| 列表嵌套层级 | 2层 | 3层 | >3层时缩进累积导致右溢出 |
| 图片高度 | 50vh | 60vh | >60vh时大概率溢出 |
| 表格行列 | 4列 x 8行 | 5列 x 10行 | 超限处理见第七节 |
| 标题层级 | 到 h3 | — | h4 及以下不推荐用于幻灯片 |

**信息密度**自检：建议在浏览器中渲染后检查底部边距是否足够。若底部内容紧贴或超出页面边缘，即使未真正溢出也视为密度过高。

---

## 九、内容节奏编排

Marp 幻灯片的内容节奏推荐按以下模式组织：

```
大标题页 (center-statement)
  └── 概念定义页 (h2 + h3 层层推进)
      └── 详细论述页 (列表 + 表格 + 图片)
          └── 章节过渡页 (section-divider，如有)
              └── 详细论述页
                  └── 总结页 (center-statement)
```

每类页面的内容密度控制：

| 页面类型 | 建议内容量 | 语义类 |
|----------|-----------|--------|
| 大标题页 | 1个 h1 + 1行副标题 | `center-statement` |
| 概念定义页 | 1个 h2 + 1-2段正文 | — |
| 详细论述页 | 1个 h2 + h3分点 + 列表/表格 | — |
| 章节过渡页 | 1个 h2 | `section-divider` |
| 总结页 | 1个 h1 + 1-2行总结 | `center-statement` |

---

## 十、分页纪律

### 10.1 `---` 分隔符规则

- `---` 必须**独占一行**，前后不得有空格、注释或其他内容
- `---` 之前不允许有空行（Marp 会将空行前的 `---` 解析为 `<hr>` 而非分页）
- 语义类指令（如 `<!-- _class: center-statement -->`）紧接在 `---` **之后**，独占一行

```markdown
# 上一页内容

---

<!-- _class: center-statement -->

# 下一页标题
```

### 10.2 禁止模式

```markdown
<!-- 错误1：连续分隔符 -->
---

---

<!-- 错误2：分隔符前有空行 -->

# 标题

---

<!-- 错误3：分隔符与注释同行 -->
--- <!-- _class: x -->

<!-- 错误4：分隔符前有空格/缩进 -->
  ---
```

### 10.3 EOF Newline

文件必须以一个换行符结尾。`format_guard.py` 会检测末尾是否有空行。

---

## 十一、从零撰写完整流程

1. **复制 front matter 骨架**（第三节），粘贴到新 `.md` 文件
2. **确定内容节奏**：列出每页的页面类型（大标题/概念/论述/总结），估算每页字数是否在密度边界内
3. **逐页写入**：每页一个 `---` 分隔，先写标题再写正文
4. **图片/表格**：按第六、七节的稳健写法插入
5. **自检**：
   - `---` 是否全部独占行且无连续分隔符
   - 文件是否以换行结尾
   - 图片路径是否正确
   - 每页字数是否在边界内
6. **渲染验证**：`marp slide.md -o slide.html` 并用浏览器检查溢出

---

## 十二、参考链

| 参考 | 路径 | 用途 |
|------|------|------|
| Marp 经典参考 | `references/marp-reference.md` | front matter 原始骨架、CSS 变量模式、语义类原型 |
| Marp 常见问题 | `references/marp-faq.md` | 8类常见问题的症状-根因-修复 |
| 能力披露链 | `references/marp-capability-map.md` | 问题→案例→FAQ→脚本 四层披露 |
| 中文范例 | `examples/marp_min_cn.md` | 最小可工作的中文 Marp 幻灯片 |
| 英文范例 | `examples/marp_min_en.md` | 最小可工作的英文 Marp 幻灯片 |
| 格式校验脚本 | `scripts/format_guard.py` | Marp 静态校验 |
