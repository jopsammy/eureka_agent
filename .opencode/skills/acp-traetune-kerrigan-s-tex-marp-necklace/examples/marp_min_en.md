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

# A Minimal Marp Slide Deck

Robust typesetting from scratch

---

## What Is Marp

Marp converts Markdown into presentation slides. A single Markdown source file can be exported to HTML, PDF, and PowerPoint.

### Key Benefits

- *Zero learning curve*: Markdown syntax is the slide syntax
- *Version-controllable*: Plain text files, track changes with Git
- *Customizable styles*: Unified visual control via CSS variables
- *Batch export*: One command produces multiple output formats

---

## Typography Baseline

The following parameters define the minimum acceptable typographic quality for Marp slides:

| Parameter | Value | Description |
|-----------|-------|-------------|
| font-size | 32px | Base body text size |
| padding | 80px 100px | Page padding (vertical, horizontal) |
| line-height | 1.6 | Line spacing multiplier |
| h1 | 2.5em | Top-level heading |
| h2 | 1.8em | Second-level heading |
| h3 | 1.3em | Third-level heading |

> Image example: Place images under a `figures/` directory and reference them with relative paths.

![Placeholder](https://placehold.co/600x200/eee/999?text=Example+Image)

*Figure: Images are globally centered via `display: block; margin: 0 auto`, with max-height capped at 60vh.*

---

<!-- _class: center-statement -->

# Summary

The engineering robustness of Marp comes from three pillars:

*A complete front matter* ensures style consistency

*Typography baseline* prevents information density loss of control

*Page break discipline* guarantees cross-platform rendering fidelity

That's all. With the full reference chain attached, it's ready for production use.
