# V3.2 调优报告（样例关系 / 连线 / 人类文案 / 四区 / 颜色）

> **角色**：lelouch/Zero 权威支线下的 V3.2 调优叶（G0 已逐字召回）。
> **日期**：2026-11-18
> **基线**：V3.1（三环 / 单过滤 / 连续 18 行 Markdown / IRPSG / 无问号）已 PASS。
> **未宣称**：V2b、host 协议落公共契约、IDE 真机跳转、产品化闭合。

---

## 1. 写面与备份

**改动文件**：

| 文件 | 改动 |
|---|---|
| `ui/data/relations_demo.json`（新） | 10 条样例对象关系（44 个真实 subject id） |
| `ui/constellation.html` | `#edgeLayer`、删除「声明」区、demo 边 CSS、颜色改 ink2/ink3、topbar hover |
| `ui/src/constellation.js` | 加载/规范化 demo、合并 `objectRelationStats`、画布 demo 连线与 incident 高亮、四区、verdict 文案、统计 demo 区分 |
| `ui/react/src/components/HsgButton.tsx` | `color: inherit` / currentColor、color-mix hover、浅色 paper/ink tooltip |
| `ui/tests/hsg_button_v3.v3.test.mjs`、`tests/hsg_button_computed.v3.test.mjs`（新） | dist 样式断言 + 浅/深宿主 color 继承 |
| `ui/dist/**` | `pnpm build` 重建 |
| `ui/README.md` | V3.2 语义更新 |
| `test_reports/f37/hsg/constellation_v3/probe_v3.py` | demo/连线/四区/文案/颜色断言 + 红先证 |
| `test_reports/f37/hsg/constellation_v3/14_v32_report.md`（本文件） | 报告 |

**零改动（hash 与备份一致）**：`ui/src/real_model.js`、`ui/react/src/components/HsgEntry.tsx`。
**未触碰**：`ui/serve.py`、Cherry、`ui/data/real_snapshot.json`、44 篇 h14、`public/**`、
`.eureka/**`、四锚、Homura prompt、V2b。
**备份**：`constellation_v3/rollback/20261118_v32_pre/`；
**P1 badge 修复前备份**：`constellation_v3/rollback/20261118_v32_badge_pre/`。

---

## 2. 样例关系（明确标注，不冒充真实）

`ui/data/relations_demo.json`：

```json
{ "schema": "hsg-demo-relations/v1", "demo": true,
  "note": "样例关系：真实 44 篇尚无 anchor↔anchor 关系，待 V2b 正式录入",
  "relations": [ ... 10 条，每条 demo:true ... ] }
```

10 条（全部使用 44 个真实 subject id，经 subject→anchor 映射）：

| # | source → target | type |
|---|---|---|
| 1 | f37-b7-reconcile-overhaul → f37-homura-s-gun | depends_on |
| 2 | f37-homura-s-gun → f12-anchor-system | refines |
| 3 | popper-sword → f37-homura-s-gun | supports |
| 4 | f27-agent-cluster-tree → f26-mode-switch-system | depends_on |
| 5 | f28-capability-fusion → f27-agent-cluster-tree | supports |
| 6 | f34-subagent-hang-guard → f27-agent-cluster-tree | supports |
| 7 | converge-s3a-runtime → converge-s45-render-alignment | refines |
| 8 | converge-s45-render-alignment → converge-s45-unified | refines |
| 9 | f24-beta-final-freeze → f37-homura-s-gun | depends_on |
| 10 | f37-homura-s-gun → s5-finalization | implements |

- 页面启动 `fetch('./data/relations_demo.json')`；失败/缺失 → 空关系、页面照常（不报错）。
- `normalizeDemoRelations` 只接受 `schema=hsg-demo-relations/v1`、`demo:true`、每条 `demo:true`，
  且 source/target 必须是快照内真实 subject 且能映射到 `views[].nodes` 的 anchor；否则 `rejected`。
- `objectRelationStats(snapshot, demo)` 合并真实 + demo；demo 计数独立（`demo.count/byType/byAnchor`），
  真实计数保留（`real.*`）；真实与 demo 的同 `(kind,source,target)` 去重。
- **真实关系仍为 0，不隐藏**：统计 `10 条对象关系（样例） · 样例 10 / 真实 0 / 待正式录入 ·
  depends_on 3 · implements 1 · refines 3 · supports 3`，并有一行
  `样例关系：真实 0 条，待正式录入`。
- 卷宗端点示例：`f37-homura-s-gun` = `5 条对象关系（样例） · 样例 5 / 真实 0 / 待正式录入`；
  非端点 = `0 条对象关系（本批尚未记录）`。

---

## 3. 画布连线

- 新增 `#edgeLayer`（位于 `ringLayer` 与点层之间），全局绘制 10 条 demo 关系。
- **11 条 SVG 线**（`implements` 双线画 2 条）：`depends_on 3 / refines 3 / supports 3 / implements 2`。
- 线型：`depends_on` 实线、`refines` 细虚线（4 3）、`supports` 点线（1.5 3）、`implements` 双线
  （垂直偏移 ±1.8）。无图例。
- 颜色：`--ink3`、opacity `0.30`，非橙色；选中/悬停时 incident 边 → `--ink2`、opacity `0.9`、
  stroke-width 1.3。`data-relation-demo=true`、`data-relation-type`、`data-edge-source/target`。
- 实测：选中 `f37-homura-s-gun` 时 incident 线 6 条（5 度，其中 implements 双线）；
  悬停 `f27-agent-cluster-tree` 时 3 条；收纳态 `#edgeLayer` opacity=0；三视口无横滚。

### 3.1 首屏样例 badge（P1 修复）

- overview 固定新增 `#relationDemoBadge`（`data-relation-demo-badge=true`），文本现算：
  - 有样例：`样例关系 10 · 真实 0 · 待正式录入`；
  - 无样例/真实 0：`真实关系 0 · 暂无对象关系`；
  - title：「样例仅用于展示连线效果；真实 44 篇暂无 anchor↔anchor 关系，待 V2b 正式录入」。
- 画布 `#edgeLayer` 带 `data-demo=true`，左上角显示「样例连线 · 待正式录入」低调提示；
  收纳态隐藏提示；三视口首屏可见；`--ink3` 低对比、非橙色、无图例。
- demo 缺失（route 404）：badge = `真实关系 0 · 暂无对象关系`，提示隐藏，
  `data-demo=false`，统计关联 0，页面不报错。
- 红先证：R19（首屏无 badge）、R20（样例数写成 0）、R21（真实数写成样例数）全部成立。

---

## 4. 文案 / 四区 / 统计

- **verdictText**：closed=`已完成`；open=`推进中`；undet=`需要独立考虑进展`。
  删除“不能当作完成 / 不能推断”等防御句。
- **卷宗四区**：身份 / 关联 / 进展 / 依据；**删除「声明」区**（claim_type 人类名不再显示）。
- **统计**：项目进展 / 项目结构 / 关联（样例区分 + byType）/ 来源 / 关键缺口；
  无「声明」、无授权/校验/oracle/audit/sha256/root。
- **按钮/线色**：
  - HsgButton：`color: inherit`；icon/数字/边框 currentColor；hover `color-mix(currentColor 10%/30%)`
    + rgba fallback；tooltip/ toast 浅色 paper/ink（`--color-background-soft` / `--color-text-1`）。
  - 页面 topbar/filter/view/关系线与 focus 改为 `--ink2`/`--ink3`；橙色仅保留在状态点/open pill
    的小面积状态色。`--focus` 改为 `#5A4A34`。
- **计算色证据**：新增 jsdom 组件测试，把 HsgButton 挂在
  `color: rgb(43,38,32)` 与 `rgb(238,238,238)` 两个宿主下：
  按钮 `getComputedStyle(...).color === 'inherit'`，有效色分别解析为宿主色（浅/深都可见）。

---

## 5. F40 / 构建

| 用途 | 结果 |
|---|---|
| 主探针 | **PASS**（463 checks，27 条红先证 / **21 唯一**，47.5s；adapter wall 48.277s） |
| HsgButton 组件（dist + computed） | **PASS**（6/6：4 dist + 2 computed color） |
| 既有全量 vitest | **PASS**（5 files / 40 tests） |
| `pnpm build` | rc 0；dist 673.52 kB；含 `data-hsg-count`、无 `data-hsg-tone` |

- demo 缺失分支（route 404）：页面 ready、0 边、关联 0 文案，无 pageerror。
- 三视口（1440/1024/760）无横向滚动；console/pageerror=0（demo 404 分支除外，预期诊断）。
- 未启停 dev/核/桥；未 POST refresh；真实快照 sha/mtime 未变。
- 红先证：R1–R12（V3/V3.1 回归）、R13/R14（关联硬编码/被忽略）、R15/R16/R17（ghost/self-loop/dedupe）、
  **R18（demo 关系被忽略）**、**R19/R20/R21（首屏 badge 缺失/样例写成 0/真实写成样例）** 均成立。
- 如实记录：首次 P1 复跑在 1024 视口出现一次 `open_page` ready 10s 超时（page load flake，非产品红）；
  原样重跑 PASS。未把该次超时写成产品 PASS/FAIL。

---

## 6. 残余风险

1. **样例关系不是真实关系**：10 条全部来自 `relations_demo.json`，真实快照仍为 0；V2b 正式录入前
   统计/卷宗都明确标注「样例 / 待正式录入」，不能当作产品事实。
2. **demo subject→anchor 映射依赖 `views[].nodes`**：若 producer 视图缺节点，demo 会被 `rejected`；
   非法 id/self-loop 不会计数，但会被静默过滤（无 UI 提示）。
3. **线型可读性**：10 条低对比线在 1024/760 下较细；用户要求“不毛线球”，因此保持低对比，
   复杂关系批次（>20 条）需要重新评估布局/分层。
4. **HsgButton 真实 Cherry 观感 / IDE live** 仍 `UNDECIDABLE`：dist/SSR/jsdom 只能证明
   inherit/currentColor 与浅色 tooltip 的代码事实，真机需点一次。
5. 资源余量敏感：三视口 Chromium + 44 篇预览 + demo 连线贴近 6144MB 边界；本轮两次
   `BLOCKED(resource_avail_low)` 后复跑 PASS，未写成 PASS。

---

## 7. V2b 未闭合（未启动、未改动）

- `anchor-header/v2`、`sources`、`claim_type=evidence → support`、schema/validator/extractor 双版本、
  44 篇机械头迁移、独立审计重生成、oracle 重钉。
- host 协议仍只在模块内，未落 `public/schema/`（G-B 债）。
- 1e6 / 缩放 / 深链 / 打包预览未做。
- **V3.2 完成 ≠ V2b 完成 ≠ 产品化完成。**
