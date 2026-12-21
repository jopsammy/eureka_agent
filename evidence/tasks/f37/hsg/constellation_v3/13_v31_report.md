# V3.1 调优报告（IRPSG 人类投影 / Markdown 摘录 / 统计与入口收敛）

> **角色**：lelouch/Zero 权威支线下的 V3.1 修复/调优叶（G0 已逐字召回）。
> **日期**：2026-11-18
> **基线**：V3（三环 / 单过滤 / 无长条 / 连续 18 行）已 PASS；本轮只做人类投影与呈现调优。
> **未宣称**：V2b、host 协议落公共契约、IDE 真机跳转、产品化闭合。
> **P2 修复（第三轮）**：统计与卷宗的「关联」改为 objectRelationStats(snapshot) 现算，
> 不再硬编码 0；当前快照 0 条，fixture（depends_on anchor↔anchor）1 条。

---

## 1. 写面与备份

**改动文件**（均在授权写面内）：

| 文件 | 改动 |
|---|---|
| `ui/constellation.html` | 卷宗 IRPSG 五区 + 正文摘录 DIV；删 `#helpBtn`/帮助模态/`#dosPreviewMeta`/授权行；过滤与顶栏 title；Markdown CSS |
| `ui/src/constellation.js` | 安全 Markdown 渲染、IRPSG 填充、统计改项目全貌、删帮助、去授权辐条、阅读卷宗 title 语义、过滤 title |
| `ui/react/src/components/HsgButton.tsx` | 中性 ink/text；删 `data-hsg-tone` 与橙/琥珀状态色；tooltip 仍四行真实摘要 |
| `ui/tests/hsg_button_v3.v3.test.mjs` | 断言 dist 无 tone、无橙、透明、数字 12 |
| `ui/dist/**` | `pnpm build` 重建 |
| `ui/README.md` | V3.1 语义更新 |
| `test_reports/f37/hsg/constellation_v3/probe_v3.py` | V3.1 断言 + Markdown fixture + 44 篇连续审计 |
| `test_reports/f37/hsg/constellation_v3/13_v31_report.md`（本文件） | 报告 |

**零改动（hash 与备份一致）**：`ui/src/real_model.js`、`ui/react/src/components/HsgEntry.tsx`。
**未触碰**：`ui/serve.py`、Cherry、`ui/data/real_snapshot.json`、44 篇 h14、`public/**`、
`.eureka/**`、四锚、Homura prompt、V2b。

**备份**：`constellation_v3/rollback/20261118_pre_v31/`（HTML/JS/HsgButton/HsgEntry/real_model/
dist/README/probe + `baseline.sha256` + `git_status.txt`）。

---

## 2. 用户 9 项反馈与实现

| # | 要求 | 实现 | 证据 |
|---|---|---|---|
| 1 | 删除「需在 Cherry IDE 中打开；当前为独立页面」可见句 | `paintDocButton` 在 standalone 只设 `disabled` + `title`/`aria-label`；`#dosDocNote` 仅显示 pending/failed/ok，不再显示该句 | probe `.no_visible_ide_sentence`、`.dossier_no_ide_sentence`、`.standalone_title_hint` |
| 2 | 卷宗详细用 Markdown 渲染 | `#dosPreviewBody` 由 `<pre>` 改 `<div class="dos-md">`；实现安全 Markdown（标题/段落/ul/ol/blockquote/代码块/行内 code/bold/italic/link）；全部先转义；禁 raw HTML/脚本 | probe `.preview_markdown_container`、`.preview_heading_visible`、`.preview_blockquote`、`.preview_list`、`.preview_code_block`、`markdown.*` fixture |
| 3 | 删除行号/机械头 meta | 删 `#dosPreviewMeta` 与全部 meta 写入；只保留「正文摘录」标题 + 再读按钮 | probe `.preview_meta_removed`、`.dossier_no_line_meta` |
| 4 | IRPSG 人类投影五区 | 卷宗固定 `身份 / 关联 / 进展 / 声明 / 依据`（无 IRPSG 术语、无授权） | probe `.irpsg_five_sections` + `.identity_*` `.relation_zero` `.progress_*` `.claim_*` `.basis_*` |
| 5 | 统计从人类/项目全貌 | 项目进展 / 项目结构 / 关联 / 来源 / 关键缺口；无授权/校验/oracle/audit/sha256/root | probe `.stats_*`（精确值） |
| 6 | 删右上角问号与帮助模态 | 删 `#helpBtn`、`.help` DOM/CSS、help JS、Esc/键盘帮助分支；解释改 hover title | probe `.help_removed`、`.filter_*_title`、`.fold_title`、`.stats_title` |
| 7 | HsgButton 对齐集群树 | 中性 ink/text；删 tone 与橙/琥珀；hover/focus 只 hairline；tooltip 深色小卡 4 行真实 summary | 组件测试 + probe `dist.hsg_no_tone` |
| 8 | 刷新/阅读卷宗按钮 | 刷新：真 `<button>`、aria-label「锚点轨迹更新」、不可用 disabled + 短提示、运行中 disabled；阅读卷宗：embedded 发消息/成功收 overlay，standalone disabled + title，不复制 | probe `.refresh_real_button`、refresh 分支；`.standalone_doc_disabled`、embedded 探针 |
| 9 | 保留 V3 PASS | 三环/无长条/单过滤灰显/4 视图/无热区/连续 18 行；三视口无横滚、console 0 | probe 全量 + 三视口截图 |

### 2.1 P2 修复：对象关系从快照现算

**新增纯函数**（`ui/src/constellation.js`）：

```js
const OBJECT_RELATION_EXCLUDED = new Set([
  "part_of", "at_time", "owned_by", "evidences", "shares_source"
]);

function objectRelationStats(snapshot) {
  // 严格 node-set：只认 views[].nodes 中 kind=anchor 的节点（无 anchor: 前缀兜底）；
  // 排除上述结构/派生/来源/授权边；
  // self-loop（source===target）不计数、不累加 byAnchor；
  // 跨 view 同 (kind, source, target) 去重；
  // 仅当两端都在 anchor node-set 时计数（refines 因此只在 anchor↔anchor 时计入）；
  // ghost/未解析边记 unresolved，不进入 count。
  return { count, byType, byAnchor, unresolved, selfLoops };
}

function relationSummary(stats) {
  // count=0 -> 0 条对象关系（本批尚未记录）
  // count>0 -> N 条对象关系（跨 M 个锚点） · byType（按 kind 排序）
}
```

- 统计「关联」= `relationSummary(objectRelationStats(D))`；卷宗「关联」=
  `objectRelationStats(D).byAnchor[anchorNodeId(claim)] || 0`——**同源、都现算**。
- 不再读取 `member.relations`，也不拿 `views.constellation` 的 `part_of` 冒充对象关系。
- **当前快照 = 0 条**（44 `part_of`、43 `at_time`、51 `owned_by`、184 `evidences`、
  cluster→scope `refines` 全排除；count=0 文案 =「0 条对象关系（本批尚未记录）」）。
- **fixture 1 条**：一条 `depends_on` anchor↔anchor + 各类排除边 → `1 条对象关系（跨 2 个锚点）· depends_on 1`；
  两端点卷宗 1，非端点 0。
- **边界 fixture**（0/1/2/ghost/self-loop/dedupe）：
  - `depends_on a→b` + `refines b→c`（两端 anchor）→ count **2**；
  - 同 `(kind,source,target)` 在另一个 view 再出现 → 仍 **2**（dedupe）；
  - ghost `anchor:ghost@9 → a` → **unresolved**，不进 count；
  - self-loop `a→a` → **selfLoops=1**，不进 count，`byAnchor[a]` 不翻倍；
  - 期望：`byAnchor a=1 / b=2 / c=1`，统计 = `2 条对象关系（跨 3 个锚点） · depends_on 1 · refines 1`，
    卷宗 a/b/c/d = 1/2/1/0。
- **关键缺口**：确认已从 `clusters.filter(c => c.critical)` 现算（统计 `1（支撑组）`，
  总览 `关键缺口 1 · 支撑组`），无硬编码 1。
- **红先证**：R13（真实页把关联期望写成 1）、R14（fixture 关联被忽略）、
  R15（ghost 被计入）、R16（self-loop 被计入）、R17（跨 view 重复被计两次）——全部必须红。

**F40（P2 边界复跑）**：`PASS`，**414 checks**，23 条红先证记录 / **17 个唯一用例**，41.28s；
adapter wall 41.924s；`relations_fixture`=1、`relations_boundary`=2；三视口无横滚、
console/pageerror=0；快照 sha 与 `generated_at` 未变。

---

## 3. IRPSG 展示位置（样张可见）

打开任一锚点卷宗（例：`f25-eureka-planning-system`）：

```
卷宗
f25-eureka-planning-system
身份   标识 f25-eureka-planning-system / 所属 状态锚点
关联   0 条对象关系（本批尚未记录）
进展   [未闭合]  未闭合：不能当作已完成。
声明   支撑声明
依据   来源 4 条 / 文档 f25-eureka-planning-system.md
       [阅读卷宗] [复制 id] [复制路径]
       ▸ 来源列表（引用存在）
正文摘录                         [再读 18 行]
       > 状态锚点 / 任务闭合与状态 · claim_type=evidence ...
       ## 一、本文件是什么（性质与边界）
       - task 标题：...
```

- 五区在 DOM 上是 `[data-irpsg=identity|relation|progress|claim|basis]`，标签为
  「身份/关联/进展/声明/依据」，**不出现 IRPSG 字样、不出现授权**。
- **关联**只报真实对象关系：本批没有 anchor↔anchor 关系 →「0 条对象关系（本批尚未记录）」；
  不拿簇归属或来源冒充。
- **声明**用 `claim_type` 人类映射：`closure → 闭合声明`、`evidence/support → 支撑声明`；
  不显示原始 `evidence`。
- **依据**只保留来源数、文档路径、阅读/复制与来源折叠；不显示 hash/授权/S/V/I/C。
- 截图：`screens/1440-dossier.png`、`screens/760-dossier.png`。

---

## 4. Markdown 渲染证据

- 输入仍为**机械头后连续 18 个物理行**（只剥 `# 标题` + 顶部唯一 `anchor-header` 围栏）；
  `data-preview-start/end/lines` 仅作探针溯源（不可见），44/44 篇与磁盘切片一致。
- `converge-s3a` 实渲染：`<div id="dosPreviewBody" class="dos-md">` 内含
  `<blockquote>`（状态锚点行）、`<ul><li><strong>…`（task 标题等）、`<h2>一、本文件是什么（性质与边界）</h2>`。
- 再读 36/54 行后出现 `<pre><code>…</code></pre>`（复算命令代码块）。
- 安全 fixture（route mock 文档，不改数据）：`<script>` 只作为文本出现，`window.__xss` 未定义；
  `[链接](https://example.com)` → `<a href="https://example.com" rel="noopener noreferrer">`；
  `[坏链接](javascript:alert(1))` → 纯文本，不生成 `a[href^=javascript]`；输出标签集合 ⊆
  `P/UL/OL/LI/BLOCKQUOTE/H1-6/PRE/CODE/STRONG/EM/A/BR/HR`。
- 行号 meta：`#dosPreviewMeta` 数量 0；卷宗可见文本不含「机械头后 · 第 X–Y 行 / 共 Z 行」。

---

## 5. F40 / 构建

| 用途 | 命令（摘要） | 结果 |
|---|---|---|
| 主探针 | `--script .../probe_v3.py --case-timeout-s 120 --whole-timeout-s 120 --evidence-dir .../evidence` | **PASS**（414 checks，23 条红先证 / 17 唯一，41.28s；wall 41.924s） |
| 组件（dist） | `--script pnpm --script-arg exec --script-arg vitest --script-arg run --script-arg --config --script-arg tests/vitest.v3.config.mjs --script-arg --environment --script-arg node --maxWorkers=1 --cwd <ui> --evidence-dir .../evidence_component_v31` | **PASS**（4/4） |
| 既有全量 | `--script pnpm --script-arg exec --script-arg vitest --script-arg run --maxWorkers=1 --cwd <ui> --evidence-dir .../evidence_unit_v31` | **PASS**（5 files / 40 tests） |
| 构建 | `pnpm build`（经 Python subprocess） | rc 0；dist 672.96 kB；含 `data-hsg-count`，不含 `data-hsg-tone` |

- 探针代码级墙：页面 10s / 单步 30s / 整案 110s / finally 关浏览器。
- 44/44 预览：`preview_audit = docs 44 / failed 0 / missing_rows 0`，起始行 60 或 65；
  每篇 `end-start+1 == sourceLines == 18`，且渲染可见文本与源切片 plain 指纹一致（无静默 skip）。
- 三视口（1440/1024/760）无横向滚动；console/pageerror=0；未启停 dev/核/桥；未 POST refresh
  （快照 `generated_at=2026-11-18T11:49:09Z` / sha 未变）。
- 统计实测：`44 总 · 32 完成 · 11 未完成 · 1 待定 · 12 待看` /
  `36 状态锚点 · 5 工艺锚点 · 3 其他锚点 · 2 任务族` /
  `0 条对象关系（当前只有簇归属，不画假线）` / `引用 184 条 · 55 个不同来源` / `1（支撑组）`。
- 红先证 R1–R17 全部成立（含 R13 关联硬编码 0、R14 fixture 被忽略、R15 ghost 被计入、R16 self-loop 被计入、R17 跨 view 重复被计两次）。

---

## 6. 截图

`constellation_v3/screens/`：`1440-default.png`、`1440-collapsed.png`、`1440-filter-open.png`、
`1440-dossier.png`、`1440-stats.png`、`1440-embedded-ok.png`、`1440-embedded-fail.png`、
`1024x768.png`、`760x900.png`、`760-dossier.png`（由本轮探针重刷）。

---

## 7. 残余风险

1. **HsgButton 真实 Cherry 观感仍 UNDECIDABLE**：dist SSR + 组件测试只能证明中性色/透明/
   数字/四行 tooltip 的产物与样式表；真实 bundler + React 19 双实例下需人类点一次。
2. **Markdown 覆盖边界**：支持标题/段落/列表/引用/代码块/行内 code/粗体/斜体/链接；
   表格、嵌套列表、图片、脚注未做（当前 18 行窗口会出现表格行，按段落 `<br>` 渲染）。
   若后续要求完整 Markdown，需单独评估（引入库或扩展渲染器）。
3. **IDE live 跳转 UNDECIDABLE**：「阅读卷宗」页内只验证 disabled/title 与 postMessage；
   宿主 `requestJump` 成功后收 overlay 由既有 `HsgEntry` 单测覆盖（40/40 PASS），真机未观测。
4. **对象关系口径依赖视图图节点集**：`objectRelationStats` 要求两端都出现在
   `views[].nodes` 且 `kind=anchor`；ghost/未解析边只记 `unresolved`、不计数。
   若未来 producer 新增语义关系但未写入视图图节点/边，该关系不会计入；需在数据/契约侧同步
   （V2b 之后）。
5. 资源余量敏感：三视口 Chromium 与 vitest 全量贴近 6144MB/1024MB 边界；本轮 F40 均 PASS，
   但并行重负载时可能出现 `BLOCKED(resource)`（历史已实证）。

---

## 8. V2b 未闭合（未启动、未改动）

- `anchor-header/v2`、`sources`、`claim_type=evidence → support`、schema/validator/extractor 双版本、
  44 篇机械头迁移、独立审计重生成、oracle 重钉。
- host 协议仍只在模块内，未落 `public/schema/`（G-B 债）；V3.1 不扩大、不解决。
- 1e6 / 缩放 / 深链 / 打包预览未做。
- **V3.1 完成 ≠ V2b 完成 ≠ 产品化完成。**
