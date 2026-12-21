# Marp 能力披露链

> 用途：按"常见问题 → 参考案例 → FAQ → 范例/脚本动作"四层结构，建立 Marp 幻灯片格式问题的全链路诊断与修复映射。供 `acp-traetune-kerrigan-s-tex-marp-necklace` skill 在格式问题处理路径（路径 G）中使用。
>
> 设计原则：每个问题可沿披露链从症状追踪到具体修复动作，不依赖执行者记忆。

---

## 结构说明

```
L1: 常见问题（用户反馈的症状描述）
  └── L2: 参考案例（references/marp-reference.md 中的正确模式）
      └── L3: FAQ 条目（marp-faq.md 中的症状-根因-修复）
          └── L4: 范例/脚本动作（可执行的修复示例或自动化检查）
```

---

## 能力披露表

### 1. 图片路径错误

| 层级 | 内容 | 位置 |
|------|------|------|
| **L1 常见问题** | 渲染后图片空白/占位符；format_guard 报告资产路径不可解析 | — |
| **L2 参考案例** | `references/marp-reference.md` 图片使用方式（该参考不含图片，但其 Markdown 链接写法为正确模式） | N/A（该参考以纯文本为主） |
| **L3 FAQ** | `marp-faq.md` 第1节——图片路径错误：症状、根因（绝对路径/反斜杠/文件不存在）、修复步骤、代码示例 | `references/marp-faq.md` §1 |
| **L4 动作** | `format_guard.py`：`referenced_assets` 字段检查所有引用资产是否可解析；MARP007 错误码 | `scripts/format_guard.py` |

---

### 2. 内容密度过高 / 文字溢出

| 层级 | 内容 | 位置 |
|------|------|------|
| **L1 常见问题** | 底部文字截断；overflow_bottom_px > 2；min_gap_bottom_px < 12；推荐 split_slide / reduce_density | — |
| **L2 参考案例** | `references/marp-reference.md` 每页内容量：h3 下约 3-4 行正文、一页表格不超过 6 行（L58-L98 各页为密度合理范例） | L58-L98 |
| **L3 FAQ** | `marp-faq.md` 第2节——内容密度过高 + 第3节——文字溢出：含信息密度边界表、拆页/减字/调参三级策略 | `references/marp-faq.md` §2, §3 |
| **L4.1 静态检查** | `format_guard.py` MARP008（单页字数检查）：按密度信号生成安全建议 | `scripts/format_guard.py` |

---

### 3. 图片不居中

| 层级 | 内容 | 位置 |
|------|------|------|
| **L1 常见问题** | 图片偏左；右侧大量空白 | — |
| **L2 参考案例** | `references/marp-reference.md` 无直接图片案例，但其 CSS 变量模式和 `center-statement` 类的 flex 居中范式可复用 | L39-L46（center-statement 类） |
| **L3 FAQ** | `marp-faq.md` 第4节——图片不居中：根因（`<img>` 默认 inline 左对齐）、修复（`display: block; margin: 0 auto`） | `references/marp-faq.md` §4 |
| **L4 范例** | `examples/marp_min_cn.md` 图片写法示例（含 `img` 全局居中样式 + HTML 特殊尺寸覆盖） | `examples/marp_min_cn.md` |

---

### 4. 表格溢出与不居中

| 层级 | 内容 | 位置 |
|------|------|------|
| **L1 常见问题** | 表格横向超出右边界；列宽不均；container_overflow / table_dense 标签 | — |
| **L2 参考案例** | `references/marp-reference.md` 表格范例（L189-L199）：6行3列表格，密度合理，是 Marp 表格的安全上限参考 | L189-L199 |
| **L3 FAQ** | `marp-faq.md` 第5节——表格溢出与不居中：含信息密度边界（4列8行）、宽表处理策略（减列/拆表/缩字/拆页/换布局） | `references/marp-faq.md` §5 |
| **L4.1 静态检查** | `format_guard.py` MARP009/MARP012/MARP013（表格尺寸检查）：表格行列数、单元格长度检测 | `scripts/format_guard.py` |
| **L4.3 范例** | `examples/marp_min_cn.md` 表格写法示例（含 `table-layout: fixed` + `word-break` 全局样式） | `examples/marp_min_cn.md` |

---

### 5. 分页异常

| 层级 | 内容 | 位置 |
|------|------|------|
| **L1 常见问题** | 多页合并为一页；出现 `<hr>` 线；连续空白页；format_guard 报告分隔符格式错误 | — |
| **L2 参考案例** | `references/marp-reference.md` 整篇分页纪律：所有 `---` 独占行、无连续分隔符、文件以换行结尾 | L1-L291（全文） |
| **L3 FAQ** | `marp-faq.md` 第6节——分页异常：三个硬性条件（独占行/前无空行/不跟注释）、常见错误模式、正确写法 | `references/marp-faq.md` §6 |
| **L4 静态检查** | `format_guard.py` MARP001/MARP002/MARP006：分隔符纪律、连续分隔符、EOF newline | `scripts/format_guard.py` |

---

### 6. Front Matter 缺失或错误

| 层级 | 内容 | 位置 |
|------|------|------|
| **L1 常见问题** | Marp CLI 不识别；样式不生效；页码不显示 | — |
| **L2 参考案例** | `references/marp-reference.md` 完整 front matter（L1-L48）：所有必填字段、CSS 变量定义、语义类定义 | L1-L48 |
| **L3 FAQ** | `marp-faq.md` 第7节——Front Matter 缺失或错误：常见错误（首行不是 `---`/`marp: true` 缺失/管道符缺失/YAML 缩进错误）、修复步骤 | `references/marp-faq.md` §7 |
| **L4 骨架** | `marp-guide.md` 第三节——Front Matter 完整骨架：直接可复制的中性配色版骨架 | `references/marp-guide.md` §三 |

---

### 7. 配色不协调

| 层级 | 内容 | 位置 |
|------|------|------|
| **L1 常见问题** | 对比度不足；色彩过多；无意继承品牌色 | — |
| **L2 参考案例** | `references/marp-reference.md` CSS 变量色彩分层模式（L7-L12）：brand/accent/text 三层语义色，原理可复用但色值不可继承 | L7-L12 |
| **L3 FAQ** | `marp-faq.md` 第8节——配色不协调：含中性配色基线、WCAG AA 对比度要求、色相种类限制、品牌色替换方案 | `references/marp-faq.md` §8 |
| **L4 配色基线** | `marp-guide.md` 第一节——最低限度配色参考：完整中性色值表 + CSS 变量定义模板 + 设计原则 | `references/marp-guide.md` §一 |

---

### 8. 布局模式分歧（mode_divergence）

| 层级 | 内容 | 位置 |
|------|------|------|
| **L1 常见问题** | 同一文件在不同渲染模式下溢出表现不一致（serve_screen 通过但 pdf_print 溢出） | — |
| **L2 参考案例** | N/A（此问题为多模式对比检测的新增能力） | — |
| **L3 FAQ** | `marp-faq.md` 第2、3节（溢出处理策略含 switch_layout 推荐动作） | `references/marp-faq.md` §2, §3 |
| **L4 检测逻辑** | `format_guard.py`：多模式对比检测，不一致时标记 mode_divergence | `scripts/format_guard.py` |

---

## 披露链使用流程

```
用户报告问题
    ↓
匹配 L1（症状 → 问题编号）
    ↓
查阅 L2（references/marp-reference.md 中的正确模式作为对照基准）
    ↓
查阅 L3（marp-faq.md 对应条目，获取完整症状-根因-修复-示例）
    ↓
执行 L4（按披露链指定的脚本检查 / 范例对照 / 修复动作）
    ↓
验证闭环（重新运行 format_guard.py / marp CLI 渲染确认）
```

## 脚本关联总览

| 脚本 | 路径 | 关键函数 | 检查维度 |
|------|------|---------|---------|
| format_guard.py | `scripts/format_guard.py` | `_check_marp()`，含 `MARP001-MARP014` 检查项 | 分页纪律、front matter、图片路径、密度、表格溢出、居中、EOF |
| format_guard.py | `scripts/format_guard.py` | `_split_front_matter()` | front matter 解析 |
| format_guard.py | `scripts/format_guard.py` | `_split_marp_slides()` | 按 --- 分隔符切页 |
| format_guard.py | `scripts/format_guard.py` | `_extract_markdown_image_paths()` | 图片路径提取 |
| format_guard.py | `scripts/format_guard.py` | `_extract_marp_tables()` | 表格尺寸提取 |
| format_guard.py | `scripts/format_guard.py` | `_has_centering_after_image()` | 图片居中检查 |

> 注：运行时 DOM 级溢出探测（`marp_overflow_probe.js`）不包含在本 skill 中。当前仅提供静态格式校验能力。

---

## 不覆盖的领域（明确边界）

以下问题**不在** Marp 能力披露链覆盖范围内，属于 SRO 品牌专属路径或人类决策范畴：

| 问题 | 不覆盖原因 | 替代路径 |
|------|-----------|---------|
| Logo 加载/位置/尺寸 | 品牌专属约束 | 由本 skill 的 SRO 品牌路径承接 |
| SRO v2.1 色值校验 | 品牌专属约束 | 不包含在本 skill 通用路径中 |
| 内容语义质量 | 需要人类判断 | 通过 AskUserQuestion 对齐 |
| 拆页/删减决策 | 需要人类判断 | 通过 AskUserQuestion 对齐 |
| Marp 主题开发 | 超出排版修复范围 | 参考 Marp 官方文档 |
