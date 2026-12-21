---
marp: true
theme: default
paginate: true
backgroundColor: #fff
style: |
  :root {
    --color-bg: #fff;
    --color-text: #2D2D2D;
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
  h1, h2 { color: var(--color-text); font-weight: bold; margin-top: 0; }
  h1 { font-size: 2.5em; margin-bottom: 0.6em; }
  h2 { font-size: 1.8em; margin-bottom: 0.8em; }
  h3 {
    font-size: 1.3em;
    color: var(--color-text);
    border-left: 6px solid var(--color-accent);
    padding-left: 15px;
  }
  strong { color: var(--color-text); font-weight: 800; }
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

<!-- _class: center-statement -->

# Marp 幻灯片最小范例

从零开始的稳健排版指南

---

## 什么是 Marp

Marp 是将 Markdown 转为演示幻灯片的工具。一套 Markdown 源文件即可导出 HTML、PDF 和 PowerPoint 三种格式。

### 核心优势

- *零学习成本*：Markdown 语法即幻灯片语法
- *版本可控*：纯文本文件，可用 Git 追踪变更
- *样式可定制*：通过 CSS 变量统一控制视觉风格
- *批量导出*：一条命令即可产出多格式文件

---

## 排版参数一览

以下参数是 Marp 幻灯片可接受排版质量的工程下限：

| 参数 | 值 | 说明 |
|------|-----|------|
| font-size | 32px | 正文基准字号 |
| padding | 80px 100px | 页面内边距 |
| line-height | 1.6 | 行高倍数 |
| h1 | 2.5em | 一级标题 |
| h2 | 1.8em | 二级标题 |
| h3 | 1.3em | 三级标题 |

> 图片示例：将图片放在 `figures/` 目录下，使用相对路径引用。

![占位图](https://placehold.co/600x200/eee/999?text=Example+Image)

*图：图片通过 `display: block; margin: 0 auto` 全局居中，最大高度限制为 60vh。*

---

<!-- _class: center-statement -->

# 总结

Marp 的工程稳健性来自三个方面：

*完整的 front matter* 确保样式一致

*排版参数基线* 防止信息密度失控

*分页纪律* 保证跨平台渲染一致

以上。附完整参考链，可直接投入生产。
