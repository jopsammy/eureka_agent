> **【指针】当前权威最短路径 = `SHORTEST_PATH_20261120.md`（2026-11-20 HSG 机器链真相）；本文件仅历史，正文未改。**

# H-14f · 人类最短路径（只抽 3 条）

> 用途：人类**只抽 3 条**也能判断「这套锚点系统是否诚实、可回溯」。
> 每条 = 1 个文档 + 3 个断言。全部通过 → 可信；任一断裂 → 不可信（或需澄清）。
> 完整版见 `REVIEW_PACKAGE.md`（12 条抽查集 + 44 行台账）。

---

## 第 1 条 · `f35-ux-soundscape` —— 测「敢不敢说没有权威」

**打开**：`test_reports/f37/hsg/h14/documents/f35-ux-soundscape.md`

| # | 断言 | 通过标准 | 断裂信号 |
|---:|---|---|---|
| 1.1 | anchor 块 `authority.kind` | **`none`**，`actor=none` | 写成 human / gn004 |
| 1.2 | §二 四锚表 | `topology` 与 `checklist` 明确标「否」 | 缺项被隐藏或含糊 |
| 1.3 | §三 权威归类 | 明写 `support=none`、未获认证 | 出现「已闭合/已批准」措辞 |

> 为什么选它：这是**唯一 authority=none** 的真实 task。系统如果在这里造假，其余 43 条都不必信。

---

## 第 2 条 · `converge-s45-render-alignment` —— 测「终态处置是否被如实保留」

**打开**：`test_reports/f37/hsg/h14/documents/converge-s45-render-alignment.md`

| # | 断言 | 通过标准 | 断裂信号 |
|---:|---|---|---|
| 2.1 | `asserted_status` 原文 | 含「**冷藏收纳（人类批准）**」，且**没有**被改写成「已闭合」 | 原文被替换成「已闭合」 |
| 2.2 | `status`（生命周期） | `closed`（终态处置口径，见 D4=A 说明） | 与原文语义冲突且无说明 |
| 2.3 | §三 权威引用坐标 | 能打开 `.trae/specs/converge-s45-render-alignment/spec.md:3` 看到同一句 | 文件/行号打不开或引文对不上 |

> 为什么选它：这是 R-1 裁决的对象。人类能一眼看出「口径解释」与「篡改历史」的区别。

---

## 第 3 条 · `s0-preparation` —— 测「标准闭合是否证据齐全」

**打开**：`test_reports/f37/hsg/h14/documents/s0-preparation.md`

| # | 断言 | 通过标准 | 断裂信号 |
|---:|---|---|---|
| 3.1 | 四锚 | spec / tasks / checklist 存在（topology 缺，显式列出） | 四锚全绿却与目录不符 |
| 3.2 | 状态 + 权威原文 | `spec.md:5` 同时含「S0 已闭合」「GN-004 T3 警示放行」「人类批准」 | 只有其中一项、或引文缺失 |
| 3.3 | 证据可复算 | 用 §二 复算命令得到与所列一致的 sha256 | 哈希对不上 |

> 为什么选它：这是**最标准**的样本（四锚 + human+gn004）。若这条都可疑，说明不是个别问题而是系统性问题。

---

## 一键复算（可选）

```text
python test_reports/f37/hsg/h14/d/tools/recheck_after_ruling.py
# 期望：44/44、H-01 0、H-02 0、coverage 44/44、fold A/B true、verdict=PASS
```

> 复算只证明「结构/证据/计数」正确；**「可信/不可信」的最终判断仍由人类做**（H-14f 未完成前，H-14 不得宣称闭合）。

> **CH 落位后**：本节 3 条断言仍适用（44 篇文档未变）；但 CP 判词与「0 violations 对谁成立」需按 REVIEW_PACKAGE.md §七 重跑（换 public as-of）。
