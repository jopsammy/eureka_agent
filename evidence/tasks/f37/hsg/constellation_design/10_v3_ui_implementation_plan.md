# 10 · V3 可施工分步计划（三环 / 单过滤 / 去校验 / 卷宗预览）

> **性质**：施工计划。**当前未改任何文件**（除本文件与 `09_v3_ui_design.md`）；执行时只在人类授权的写面内动。
> **依据**：`09_v3_ui_design.md`（下称 09）、V1/V2a 源码与截图、`08_independent_verification.md`、手册 11、`real_snapshot.json`、`ui/README.md`。
> **纪律**：每步给「文件 / 函数或区段 / 改什么 / 验收」；前一步不通过不进下一步；任何超时/失败不写成 PASS；不启停 dev/核/桥；所有测试经 `test_reports/_harness/test_entry_adapter.py`（F40）。
> **范围**：V3 = UI/DOM/CSS + 页面本地读取 + `HsgButton` 呈现；**不碰** `public/`、44 篇机械头、`classification.json`、`oracle_frozen.json`、`state44.json`、V2b 任何文件、Homura prompt。

---

## 0. 施工前置

### 0.1 备份（无 git，备份是唯一回滚源）

```
test_reports/f37/hsg/constellation_v3/rollback/20261118_pre_v3/
  ├─ constellation.html
  ├─ src_constellation.js
  ├─ src_real_model.js          # 预计不改，仍备份
  ├─ react_src_components_HsgButton.tsx
  ├─ react_src_components_HsgEntry.tsx   # 预计不改，仍备份
  ├─ ui_dist_index.js           # 改前 dist（或记录“将由源码重建”）
  ├─ ui_README.md
  └─ baseline.sha256
```

- 记录 `Get-FileHash` 与 `git status --porcelain`（现场留痕；本仓无提交，不能作回滚依据）。
- 改后重建 `@eureka/hsg-ui` dist；回滚 = 覆盖源码 + 重建 dist + 刷新 8779。
- **不覆盖** `constellation_v2/rollback/20261118_pre_v2a/` 与 V1 备份；V3 新建独立目录。

### 0.2 资源与纪律

- 不启停 dev/核/桥；只在既有 8779 静态服务上改/测（必要时由人类/主线程按 STARTUP 启停）。
- 所有测试经 F40；探针代码级墙（页面 10s、单步 30s、整案 ≤110s、stall 30s、finally 关浏览器）。
- spawn 子进程带 `creationflags=0x08000000`（py）/`windowsHide`（node），不弹窗。
- 测试写 `real_snapshot.json` 只通过被测 `/api/refresh`，不手工伪造。
- 不按进程名杀；只清理自己记录的 PID/浏览器。

### 0.3 前置判定

| 项 | 判定 | 未决时 |
|---|---|---|
| K1 收纳态隐藏清单 | 建议 A；人类未否决可先按 A 施工（CSS 一行可回退） | 若人类选 B，改 `.roster` 不隐藏、stage 保留 200px |
| K2 现状/全部 = 过滤预设 | 建议 A；这是 V3 核心，施工前必须确认 | 若选 B，停止 S3，重写状态机 |
| K3 standalone 阅读卷宗 | 建议 A | 若选 B，改 `paintDocButton`/click 分支 |
| 8779 可读 | `GET /` 200；快照 `data-load-state=ready` | 不可达 → `BLOCKED`，不施工 |
| `/api/refresh` 可探测 | `GET /api/refresh` 204/200 或 404 | 404 时 S8 只能验证 unavailable 分支 |

---

## 1. 文件 / 函数改动总表

### 1.1 从 V1 恢复 / 从 V2a 保留 / 重写 / 删除

| 资产 | 来源 | 处置 | 落点 |
|---|---|---|---|
| 三环几何半径 104/166/232、中心 36 | V1 `src_constellation.js:467-579` | **恢复并简化** | `buildGlyph` / `ringLayer` |
| 点视觉 r=3.2、命中 r=10 | V1 `addClaim`、V2a `addClaim` | **恢复统一** | `addClaim` |
| 标签预算/四槽/碰撞/引线/焦点徽标 | V1 `placeLabels` / `mountLabel` | **保留** | `placeLabels` / `renderFocusBadge` |
| 空白点击 no-op / roving tabindex / Esc | V1 已修 | **保留** | `bindEvents` / `updateRoving` |
| 4 视图 + 计数 | V2a | **保留** | `renderViews` / `setView` |
| `sourcesOf` / `claimTypeLabel` / `sourceStats` / `documentHref` | V2a `real_model.js` | **保留** | `real_model.js`（预计零改） |
| 刷新状态机（idle/running/ok/refused/failed/timeout） | V2a `refreshSnapshot/pollRefresh` | **保留 + 加启动探测** | `probeRefreshEndpoint` / `setRefreshState` |
| `hsg:open-document` → HsgEntry → 关闭 overlay | V2a | **保留 + 改按钮语义** | `requestOpenDocument` / `HsgEntry`（不改） |
| 中文卷宗骨架、来源、复制、焦点回退 | V2a | **重写密度** | `paintDossier` |
| 统计六段 | V2a | **重写口径** | `renderStats` |
| 三段弧 + 长条 trajectory | V2a | **删除** | `buildGlyph` / `renderTrajectory` / HTML / CSS |
| `filtered-out` 隐藏 | V1/V2a | **删除** | `applyFilters` → `is-dimmed` |
| `rosterMode` 双语义 | V2a | **删除** | `renderRosterModes` / `renderRoster` |
| 技术细节 | V1/V2a | **删除** | `fillTechnical` / `renderProvDetails` / HTML |
| 灰底药丸 HsgButton | V2a | **重写** | `HsgButton.tsx` |
| 状态按钮 `.ov-filter` 灰底 | V2a | **重写** | HTML/CSS |

### 1.2 预计改动的文件（逐文件）

| 文件 | 改动级别 | 说明 |
|---|---|---|
| `modules/模块13_Homura-s-gun锚点契约/ui/constellation.html` | 大 | 删 trajectory/glyphLayer/filterChip/rosterFilters/dosTechnical/statsTechnical；加 filterbar/刷新提示/卷宗预览；CSS 三环/灰显/按钮/浮层 |
| `.../ui/src/constellation.js` | 大 | buildGlyph 三环、单过滤、dim、卷宗预览、统计、按钮、刷新探测；删 trajectory/rosterMode/technical |
| `.../ui/src/real_model.js` | 零/极小 | 预计不改；若预览需要 `documentHref` 已有，直接用 |
| `.../ui/react/src/components/HsgButton.tsx` | 中 | icon + 待看数、无药丸、tooltip |
| `.../ui/react/src/components/HsgEntry.tsx` | 零 | 保留现有 `onOpenDocument` + ok 后关闭；仅在需要 `data-hsg-doc` 时加 add-only 属性 |
| `.../ui/README.md` | 中 | 更新 V3 两态/过滤/按钮/预览/未接线说明；标 V2b 未闭合 |
| `.../ui/dist/**` | 构建 | `pnpm build` 重建（Cherry alias 指向 dist） |
| `test_reports/f37/hsg/constellation_v3/probe_v3.py` | 新 | V3 探针 |
| `test_reports/f37/hsg/constellation_v3/REPORT.md` | 新 | 实现报告 |

**不改**：`public/**`、`.eureka/**`、四锚、44 篇 h14 文档、`classification.json`、`oracle_frozen.json`、`state44.json`、`real_snapshot.py`、`serve.py`、Cherry 其他文件、Homura prompt。

---

## 2. 分步施工（V3-0 … V3-9）

### V3-0 备份与基线

**动作**
1. 建 `constellation_v3/rollback/20261118_pre_v3/`，复制 §0.1 文件；写 `baseline.sha256`。
2. 记录 8779 `GET /` 200、快照 `generated_at`/sha256、当前 `data-fold-state`、44 点、`#trajectory` 存在等基线。
3. 截图 `screens/v3_before_1440.png`（只作对照）。

**验收**：备份文件可读、hash 与工作区一致；8779 ready；无 console/pageerror。

**回滚点**：无（基线）。

---

### V3-1 三环几何恢复（A）

**文件**：`ui/constellation.html`、`ui/src/constellation.js`

**HTML**
- 删除 `#trajectory`、`.trajectory` 及 `.traj-*` 全部 CSS（`constellation.html:76-91,316`）。
- `#map` 内保留 `#clusterScene > #ringLayer / #expandedLayer / #relationLayer / #labelLayer`；删除 `#glyphLayer`（V2a 未用）。
- 新增三环 DOM 由 JS 生成（`ringLayer`），HTML 只留空 `<g id="ringLayer" aria-hidden="true"></g>`。
- `.app` 增加 `data-emphasized-claims="" data-dimmed-claims=""`；默认 `data-fold-state="expanded"`。

**JS**
- 常量：`TRACK_RADIUS = { closed:104, open:166, undet:232 }`、`CORE_RADIUS=36`、`NODE_RADIUS=3.2`、`HIT_RADIUS=10`。
- `buildGlyph()` 重写：
  1. `ringLayer.textContent=""`；画 3 个 `circle.ring`（`data-ring=closed|open|undet`）+ `circle.core` + 3 个 `text.ring-label` + `text.core-label`（坐标按 09 §4.2）。
  2. `byGroup = {closed:[],open:[],undet:[]}`（当前 `viewClaims()`）。
  3. 每组：`angle(i,n) = -90 + 180/n + 360*i/n`；`polar(radius, angle)`；`addClaim`。
  4. 删除 `seg` 比例弧、`VIEW_SEGMENTS` 弧绘制、`track-name` 弧名。
- `addClaim`：所有点视觉 `r=3.2`；`data-emphasis="match"`；`data-state-group`；`data-critical`；`aria-label` 用 `subject.id/状态/来源 N`；不再有 `data-status-icon`。
- 删除 `renderTrajectory()` 及其调用（`start/applyFilters/setView/setFold`）。
- `setFold` 改为只切 `data-fold-state`；不隐藏 `#expandedLayer`；不写 `trajectory`；不调用 `renderTrajectory`。
- **删除旧折叠隐藏规则**：`constellation.html` 中 `.app[data-fold-state="collapsed"] #expandedLayer, ... * { pointer-events:none!important; opacity:0 }`（V2a `:116`）与 `#glyphLayer` 过渡；若不删，收纳态点会不可见/不可点。同理删除 `.claim.filtered-out{display:none}`（`:111`）。

**验收**
- `#map circle.ring` = 3，`r` 属性 = 104/166/232；`circle.core` r=36；`text.ring-label`=3；`#trajectory`=0；`.traj-*`=0。
- 44 个 `.claim`；所有 `.star` 的 `r=3.2`；`data-state-group` 分布 32/11/1。
- 1440/1024/760 截图；无 console/pageerror；无横向滚动。
- 空白点击不改 fold/filter/selection；`#map [tabindex=0]`=1。

**回滚**：覆盖 `constellation.html` + `src_constellation.js` 到 pre_v3。

---

### V3-2 两态密度（A）

**文件**：同上

**JS**
- `setFold('collapsed')`：
  - `app.dataset.foldState='collapsed'`；`#roster` 加 `aria-hidden=true` 并 CSS `display:none`；
  - `#labelLayer` 清空（`textContent=""`）；`#relationLayer` 清空；`#focusBadge` hidden；
  - `#expandedLayer` **保持可见**；点仍可点；`layout()` 同一 tick 重算；
  - 关闭卷宗 + 清选中（`closeDossier({silent:true})`）；filter/view 不变。
- `setFold('expanded')`：反向；恢复 roster；`layout()`；`placeLabels()`；不自动开卷宗。
- `#foldBtn` 文案/`aria-expanded`：`收纳`/`展开`；`title` 说明「只改密度，不动筛选/视图」。
- `openDossier` 在 collapsed 时：卷宗使用 `.app[data-fold-state=collapsed] .dossier` 浮层样式；不强制展开。

**CSS**
- `.app[data-fold-state="collapsed"] .roster{display:none}`；
- `.app[data-fold-state="collapsed"] .stage{grid-template-columns:0 minmax(0,1fr) 0}`；
- `.app[data-fold-state="collapsed"] #labelLayer{opacity:0}`；
- `.app[data-fold-state="collapsed"] .dossier{position:absolute; right:16px; ...}`；
- 删除 `#glyphLayer` 相关过渡；保留 `#expandedLayer` 无过渡（同一几何，不做缩放）。
- `@media` 下 collapsed 的 stage/roster/dossier 规则同步。

**验收**
- collapsed：`#roster` 不可见；`.claim`=44 且可见（opacity>0）；`#labelLayer text`=0；`#relationLayer` 子节点=0；`#focusBadge` hidden。
- expanded：roster 可见；标签 ≤ 预算；选中后辐条=来源数。
- 同视口切换两态：44 个 claim 的 SVG 坐标不变（±0.5）；屏幕坐标允许因画布宽度变化而缩放。
- 折叠后空白点击 no-op；点可见 claim 开卷宗（浮层）；Esc 关卷宗不展开。

**回滚**：同 V3-1。

---

### V3-3 单一过滤与灰显（B）

**文件**：`ui/constellation.html`、`ui/src/constellation.js`

**HTML**
- 删除 `#rosterFilters`（现状/全部按钮）、`#filterChip`。
- `#overview` 改为：
  ```html
  <div class="filterbar" role="group" aria-label="筛选">
    <button data-filter="current" aria-pressed="false"><b data-filter-count="current">—</b><span>现状</span></button>
    <button data-filter="all" aria-pressed="true"><span>全部</span></button>
    <button data-filter="open" aria-pressed="false"><b data-filter-count="open">—</b><span>未闭</span></button>
    <button data-filter="unknown" aria-pressed="false"><b data-filter-count="unknown">—</b><span>不可判</span></button>
    <button data-filter="closed" aria-pressed="false"><b data-filter-count="closed">—</b><span>已闭</span></button>
  </div>
  <span data-ov-critical></span>
  <span data-ov-asof></span>
  <span id="filterNote"></span>
  ```
- `#roster` 头部只留 `<div class="roster-head"><span>清单</span><span id="rosterCount"></span></div>` + `#rosterNote` + `#rosterList`。

**JS**
- 删 `let rosterMode`、`attentionClaims` 对 roster 的直接使用、`renderRosterModes`。
- 新增：
  ```js
  const FILTERS = ['all','current','open','unknown','closed'];
  let currentFilter = 'all';
  function filterOf(claim) { ... } // current -> open/undet
  function emphasizedClaims() { return viewClaims().filter(filterOf); }
  function dimmedClaims() { return viewClaims().filter(c => !filterOf(c)); }
  function setFilter(next) { ... } // toggle active -> all
  ```
- `applyFilters()`：
  - `claims.forEach`：`inView` + `filterOf` → `data-emphasis=match|dim`；不再 `display:none`；`data-filtered-out` 删除。
  - `app.dataset.filter=currentFilter`；`data-emphasized-claims`/`data-dimmed-claims`；`filterNote` 文案。
  - `renderRoster()`（列 view 全部行，emphasized 排前、dim 排后）；`placeLabels()`（只 emphasized）；`updateRoving()`；`drawFocusSources()`；不重排坐标。
- `renderRoster()`：`list = viewClaims()`；排序：
  - 先 `emphasized`（all/current/open/unknown 用风险排序；closed 用 subject.id 升序）；
  - 后 `dimmed`（同一排序规则）；
  - 行带 `data-emphasis=match|dim`，dim 行加 `.is-dimmed`（CSS `opacity:.38`）；不删除行。
  - 空行只在 `viewClaims().length===0`；`#rosterCount` = `强调 N / 总 M`。
- `renderOverview()`：3 个 status 计数现算 **当前视图**；`current` 计数 = open+undet；`all` 无数字；`filterNote` = `强调 N / 总 M · 其余灰显`。
- `updateRoving()`：只选 emphasized；dimmed 节点 `tabindex=-1`。
- `nearestClaim`：折叠态返回 null；展开态包含 view 内全部（含 dim），但点击 dim 仍开卷宗；空白无操作。
- `setStatusFilter` 删除；`bindEvents` 中 `[data-status-filter]` / `[data-roster-mode]` / `.traj-tick` / `[data-seg]` 分支删除；改 `[data-filter]`。
- Esc：`filter!==all` → `setFilter('all')`；不再 `dataset.statusFilter`。
- 刷新保留 `currentFilter`（`start()` 的 `statusBefore` 改 `filterBefore`）。

**验收**
- `#app[data-filter]` 单值；5 个按钮恰 1 个 `aria-pressed=true`；无 `#rosterFilters`/`data-roster-mode`/`#filterChip`/`[data-status-filter]`。
- 点「未闭」：`data-emphasis=match`=11、`dim`=33、`.claim`=44、`display:none` 的 claim=0；清单 44 行（11 match / 33 dim）；`#filterNote` 含「33」。
- 点「现状」：match=12（若当前视图 global），清单 44 行（12/32）；点「已闭」：match=32，清单 44 行（32/12）；点「全部」：44 match / 0 dim。
- 点 dim 点/dim 行：卷宗打开，filter 不变。
- 切 view 后 filter 保留；若 match=0，清单仍列全部 view 行但全 dim、无异常。
- `aria-pressed` 不在 claim 上；`aria-current` 在选中 claim/行。

**回滚**：同 V3-1。

---

### V3-4 卷宗密度 + 原文预览（E）

**文件**：`ui/constellation.html`、`ui/src/constellation.js`

**HTML**
- 用 09 §8.2 的卷宗 DOM 替换当前卷宗；删除 `#dosArchived`、`#dosMeaning`、`#dosStatus`、`#dosTechnical`/`#dosTechnicalBody`、`#dosEvidenceLink`（已无）。
- 加 `#dosAuthority`、`#dosDocPath`、`#dosDocNote`、`#dosPreviewMeta`、`#dosPreviewBody`、`#dosPreviewMore`、`#dosSourcesDetails`/`#dosSourcesCount`。

**JS**
- 删除 `humanI/humanV/humanC/humanS`、`fillTechnical`、`verdictText` 的长 `m` 段、`state_detail` 使用。
- `paintDossier(claim)` 重写：
  - 名称、pill（短状态）、1 行 verdict（模板）；
  - `dosCluster`：`clusterLabel + 关键缺口（authorization）` 或「未归入簇」；
  - `dosAuthority`：`authorityLabel`；
  - `dosDocPath`：basename + `title=full path`；
  - 来源：`dosSourcesCount = sourcesOf(claim).length`；列表只在 `<details>` 展开时构建（默认空 DOM；避免闭合态出现无关文本）；
  - 清空 `dosPreviewBody`；调用 `loadPreview(claim)`；
  - `paintDocButton` 按 §7.3。
- 新增：
  ```js
  const PREVIEW_LINES = 18;
  const previewCache = new Map(); // key: claim.id + '@' + D.generated_at
  let previewAbort = null;
  function previewHref(claim) { ... } // 校验 document_root + .md + 无 ..
  function stripMechanicalHeader(lines) { ... } // 09 §8.3 步骤 2–7
  function previewSlice(text, start, count) { ... }
  async function loadPreview(claim) { ... } // AbortController 5s; state loading/ready/unavailable/blocked
  function renderPreview(claim, append) { ... }
  ```
- `#dosPreviewMore` 点击：`renderPreview(claim, true)`；最多 72 行；无更多则 hidden。
- 路径非法/`file://`/fetch 非 ok：`data-preview-state=unavailable`；文案「原文预览需本地服务；请用「阅读卷宗」在 Cherry 中打开」。
- 缓存按 `id@generated_at`；刷新成功 `previewCache.clear()`；切换选中 `previewAbort?.abort()`。
- 来源列表：只在 `#dosSourcesDetails` 的 `toggle` 为 open 时构建；默认不写 DOM（避免「证据」/hash 文本）。
- 删除 `sourceKindLabel` 的「证据」相关（已是「来源」）；来源行只 `kind + ref + 复制`，不显示 hash。

**验收**
- 任一成员：`#dosName`、`#dosPill`、`#dosVerdict`（1 行）、`#dosCluster`、`#dosAuthority`、`#dosDocPath`、`#dosDocLink` 文本「阅读卷宗」、`#dosPreviewBody` 18 行非空。
- `#dosTechnical`/`#dosStatus`/`#dosMeaning`/`#dosArchived` 不在 DOM；`#dosPreviewBody` 不含 `anchor-header`/`body_hash`/`evidence`/`sha256`。
- 44 篇抽查（至少 5 篇含 open/unknown/closed）：预览非空；`converge-s3a-runtime` 首行是「## 一、本文件是什么」类正文，不是 blockquote。
- `#dosSources` 默认空；展开后才出现来源行；无 hash。
- 760 宽：卷宗全屏，预览可滚，关闭回触发。

**回滚**：同 V3-1。

---

### V3-5 按钮：HsgButton icon+数字 + topbar 统一（D）

**文件**：`ui/react/src/components/HsgButton.tsx`、`ui/constellation.html`、`ui/src/constellation.js`

**HsgButton**
- 删除 `TriggerText` 的「星轨」文本 + `StateDot` 药丸背景；改为：
  ```tsx
  <OrbitIcon />
  <Count data-hsg-count>{unreachable ? '' : attention}</Count>
  ```
- `TriggerButton` 样式：`background: transparent; border: 1px solid transparent; padding: 0 6px; height: 28px; gap: 4px; border-radius: 6px;` hover/focus 才出边框；删除深色底。
- tooltip 4 行（09 §7.1）；`aria-label` 含待看数；`data-hsg-attention` 保留；`data-hsg-state` 保留；无呼吸/闪。
- unreachable：不渲染数字；点击只 toast；不打开 iframe（现有 `handleTrigger` 保留）。
- 不改 HsgEntry 逻辑（已有 ok 后关闭）；若加 `data-hsg-doc` 仅 add-only。

**页面 topbar**
- HTML 按钮加 inline SVG 图标（14px）+ `<span>` 文案；`#refreshHint` 加在 top-actions。
- `refreshSnapshot` 前加 `probeRefreshEndpoint()`：
  ```js
  async function probeRefreshEndpoint() {
    if (location.protocol !== 'http:' && location.protocol !== 'https:') return 'unavailable';
    try { const r = await fetch(REFRESH_URL, {cache:'no-store', signal: AbortSignal.timeout(2000)});
      return r.status === 404 ? 'unavailable' : 'idle';
    } catch { return 'unavailable'; }
  }
  ```
- `start()` 调用 probe；unavailable 时 `refreshBtn.disabled=true`、`data-refresh-state=unavailable`、`#refreshHint` 可见「更新未接线：需 serve.py」；idle 才可点。
- `setRefreshState` 增加 `probing`/`unavailable` 的 disabled/title/hint。
- `#foldBtn` 文案「收纳/展开」，图标切换；不碰 filter/view。

**验收**
- HsgButton 计算样式无背景色（transparent）、无 `.pill`、含 `[data-hsg-count]` 文本 12；tooltip 含 4 行；unreachable 点击不产生 `[data-hsg-overlay]`。
- 404 服务：`#refreshBtn.disabled=true`、`aria-disabled=true`、`#refreshHint` 可见文本含「未接线」；点击无 POST。
- 正常 serve：`GET /api/refresh` 204 → idle 可点；running 时 disabled。
- topbar 每个按钮有 icon + label/tooltip；无灰底。

**回滚**：覆盖 `HsgButton.tsx` + HTML/JS；重建 dist。

---

### V3-6 阅读卷宗：宿主收起 UI（D）

**文件**：`ui/src/constellation.js`（宿主侧预计不改）

**JS**
- `paintDocButton(claim)`：
  - `hasDoc`；`canOpen = hostAvailable && hostCapabilities?.openDocument === true`；
  - 文本固定「阅读卷宗」；`disabled = !hasDoc || !canOpen`；
  - `#dosDocNote`：无 doc「无文档」；无 IDE「需在 Cherry IDE 中打开；当前为独立页面」；pending「正在打开…」；failed「IDE 未能定位，页面已保留」。
- click `data-dos-action=document`：
  - 无 doc return；
  - `!canOpen` → 不复制、不发消息；只保持 note；
  - `canOpen` → `requestOpenDocument`；`data-doc-state=pending`；8s 超时恢复；
  - 收到 `hsg:open-document-result`：`ok` → note「已交给 IDE」（宿主会卸载 overlay）；`!ok` → failed note + re-enable；
  - **绝不** `copyPathWithHint` 作为主路径。
- 保留次要 `data-dos-action=copy-path`（用户主动点才复制）。
- `requestOpenDocument` 现有路径校验保留；`onHostMessage` 处理 result 时更新 note。
- HsgEntry 不改：`ok` 后 `handleClose` 已卸载整个 overlay（`HsgEntry.tsx:228-231`）。

**验收**
- standalone：`#dosDocLink.disabled=true`、note 含「需在 Cherry IDE 中打开」；点击不调用 clipboard、不发 `hsg:open-document`；`#dosDocLink` 不是 `<a>`、无新窗。
- embedded mock：点击发 1 次 `hsg:open-document`，path=document_ref；host 回 `ok:true` → `[data-hsg-overlay]` 卸载、焦点回 trigger；`ok:false` → overlay 保留、note 失败。
- 无 `window.open`、无 `a[target=_blank]`。

**回滚**：同 V3-1（仅 JS；HsgEntry 未改）。

---

### V3-7 统计/帮助/去校验（C）

**文件**：`ui/constellation.html`、`ui/src/constellation.js`

**HTML**
- 删除 `#statsTechnical`/`#provPanel`；`statsBody` 保留。
- 帮助文案由 JS 生成；删除「证据/校验/独立验证数」。

**JS**
- `renderStats()` 重写为 5 区（09 §6.3）：簇、授权、声明、文档类别、来源；所有值现算；`sourceStats` 只取 `refs/unique`。
- **删除**：`byI/byV`、`oracle/audit`、`integrity/validation/crosscheck`、`present/total`、`renderProvDetails`、`provPanel`、`statsTechnical` toggle、`copy-random-root`。
- `renderHelp()` 8 段改：
  1. 这是什么；2. 三态；3. 关键缺口；4. 点/筛选/灰显；5. 收纳/展开；6. 更新；7. 阅读卷宗；8. 边界。禁用词零。
- `renderChrome()` 删除 `app.dataset.root`/`data-document-root` 等可见无关属性？可保留 `data-generated-at`（探针）但**不作为可见文本**；`data-root` 删除（无消费者）。
- `summaryOf()` 不发 oracle；只 counts/generated_at/scope。
- `#scopeChip` 只 `范围 … · 本批`。

**验收**
- `document.body.innerText` 不含禁用词（`证据/校验/oracle/audit/sha256/root/一致性/完整性/验证有效/验证可疑`）；卷宗/统计/帮助均无。
- 统计 5 区；值 = 快照现算（44 成员下：2 / 35·8·1 / 30·14 / 30·13·1 / 184·55）；无 `#statsTechnical`。
- 无 `data-root`/`provPanel`/`copy-random-root`；无 `[data-dos-action=copy-random-root]`。
- 帮助 8 段；Tab 不逃逸；Esc 关。

**回滚**：同 V3-1。

---

### V3-8 4 视图与过滤联动（F）

**文件**：`ui/src/constellation.js`

**JS**
- `setView(view)`：更新 `data-view`；`renderViews`；若选中不在新视图 → `closeDossier()`；`buildGlyph()`（新成员集合）；`applyFilters()`（filter 保留）；`renderOverview()`；不调用 trajectory。
- `renderViews` 计数仍 `viewCounts()`；`other = total - state - craft`。
- 视图切换后若 `emphasizedClaims().length === 0`：`#filterNote` 写「本视图没有「X」· 全部灰显」；清单仍列全部 view 行（全 dim）；画布全 dim；不自动切 filter。
- 视图 tab 键盘（左右/Home/End）保留；不触发 filter。
- `start()` 保留 `viewBefore`/`filterBefore`；刷新后恢复。

**验收**
- 4 个 `[role=tab]`；计数 44/36/5/3；无时间视图。
- 切 state/craft/other：`.claim` 数 = 36/5/3；filter 保持；选中不在视图 → 卷宗关闭。
- `craft` + `已闭`：若 0 match，清单仍列 craft 全部行（全 dim）+ 说明，不崩。
- 切视图不新开路由、不改 fold。

**回滚**：同 V3-1。

---

### V3-9 验证、文档、收尾

1. 新增 `constellation_v3/probe_v3.py`（Playwright headless，三视口，覆盖 §3 判据 + 红先证）。
2. 经 F40 执行；证据九件套 + `result.json` + `redfirst.json`。
3. `ui/README.md` 更新：V3 两态/单过滤/按钮/预览/未接线/未闭合（V2b、IDE live）。
4. `pnpm build` 重建 `ui/dist/index.js`；确认 dist 含新 HsgButton（无药丸、count）。
5. 截图：1440/1024/760 的 expanded/collapsed/dossier/filter/stats；`constellation_v3/screens/`。
6. 写 `REPORT.md`：改动、验收、红先证、残余、回滚指纹。

**验收**：§3 全绿 + F40 PASS + 红先证成立 + 无 console/pageerror + 三视口无横向滚动 + `a[target=_blank]`=0 + 快照未被手工改。

---

## 3. 测试计划（通道 A + 通道 B）

### 3.1 通道 A（机械化）

| 层 | 用例 |
|---|---|
| L1 纯函数 | `filterOf`（5 值 × 3 组）、`emphasized/dimmed`、`stripMechanicalHeader`（44 篇 fixture + 无 header/无 blockquote/异常）、`previewSlice`、`viewCounts`、`riskScore` |
| L1 契约 | `assertRealSnapshot` v1/v2；`documentHref`/`sourcesOf`/`sourceStats` 不变 |
| L1 组件 | HsgButton count/tooltip/unreachable；HsgEntry `hsg:open-document` ok/fail；dist smoke |
| L2 跨进程 | 8779 → snapshot → DOM；`/api/refresh` 204/404/202/409；document fetch |
| L5 故障注入 | 快照坏、预览 404/超时、无 `/api/refresh`、无 host、iframe 不 ready、暗色/窄屏 |

### 3.2 通道 B（MDLT/真实行为）

- 触发路径：8779 → 首屏三环 → 点「未闭」（看灰显+清单 11）→ 点「现状」→ 点「已闭」→ 收纳/展开 → 点 open 点开卷宗 → 预览 18 行 → 阅读卷宗（standalone disabled）→ 统计 → 帮助 → 刷新（真实 producer/404）。
- 机判：`data-filter`、`data-emphasis` 计数（11/33、12/32、32/12）、`.claim`=44、`#trajectory`=0、`#map circle.ring`=3、`#dosPreviewBody` 行数=18、禁用词=0、`#refreshBtn.disabled`、`#dosDocLink.disabled`、`[data-hsg-count]`=12、overlay 卸载。
- 陷阱规避：折叠态空白点击 no-op（V2a P1 回归）；dim 点点击开卷宗但 filter 不变；标签不压点；无 `display:none` 的 view claim；`#map [tabindex=0]`=1；无横向滚动。
- 器械自检：`#map` 命中=1、`body.innerText>200`、`timeOrigin>0`、`#overview`=1、`data-load-state=ready`；失败 → `UNDECIDABLE`。

### 3.3 红先证（两跑制）

| 用例 | RED（故意错期望，必须 `AssertionError`） | GREEN |
|---|---|---|
| R1 无长条 | 断言 `#trajectory` 存在 | 不存在 |
| R2 三环 | 断言 `circle.ring`=1 | =3 且 r=104/166/232 |
| R3 收纳仍有点 | 断言 collapsed 下 `.claim`=0 | =44 |
| R4 灰显不消失 | 断言「未闭」后 `.claim`=11 | =44 且 dim=33 |
| R5 单过滤 | 断言 `aria-pressed=true`=2 | =1 |
| R6 无禁用词 | 断言 body 含「证据」 | 不含 |
| R7 原文预览 | 断言 `#dosPreviewBody` 文本为空 | 18 行非空 |
| R8 文档不复制 | 断言点击「阅读卷宗」调用 clipboard | 不调用；embedded 发 postMessage；standalone disabled |
| R9 未接线 | 断言 404 时 `#refreshBtn.disabled=false` | =true 且 hint 含「未接线」 |
| R10 无新窗 | 断言 `a[target=_blank]>0` | =0 |

- 记录到 `constellation_v3/redfirst.json`；器械自检失败 → `UNDECIDABLE`，不报产品红/绿。

### 3.4 F40 命令

```
python test_reports/_harness/test_entry_adapter.py ^
  --script test_reports/f37/hsg/constellation_v3/probe_v3.py ^
  --case-timeout-s 120 --whole-timeout-s 300 ^
  --evidence-dir test_reports/f37/hsg/constellation_v3/evidence
```

- 探针：`page.set_default_timeout(10000)`；单步 ≤30s；整案 watchdog ≤110s；stall 30s；`finally` 关浏览器；不启 dev/核/桥；不写 localStorage；刷新测试记录改前/改后 hash/mtime。
- 三视口 + 两态 + 5 过滤 + 4 视图 + 卷宗/预览 + 统计 + 刷新（真实/404）+ embedded mock。
- 刷新真实写快照是被测副作用，不是伪造；preflight 记录改前值。

---

## 4. 回滚

| 阶段 | 回滚源 | 动作 | 验收 |
|---|---|---|---|
| V3 全量 | `constellation_v3/rollback/20261118_pre_v3/` | 覆盖 HTML/JS/HsgButton/README；`pnpm build`；刷新 8779 | `data-load-state=ready`；`#trajectory` 恢复（若回 V2a）或 44 点；无 console 错 |
| 单步失败 | 同上 | 只覆盖该步文件；不写半批 | 三值如实登记 |
| HsgButton | 同备份 | 覆盖 + 重建 dist | Cherry alias 读新 dist；无旧药丸残留 |
| 文档预览 | 仅 JS | 关掉 `loadPreview` 调用 + `#dosPreview` 隐藏 | 卷宗其他字段正常 |

- **禁止**：删除文件再重建；用 git checkout 作承诺（仓内无提交）；覆盖 V1/V2a 备份目录。

---

## 5. V2b / 契约依赖

| 项 | 依赖 | 未决时 |
|---|---|---|
| 机械头 `evidence→sources` | **无**（V3 双读） | V2b 未启动，照常显示「来源」 |
| `claim_type evidence→support` | 无（显示映射） | 机械值仍 evidence，UI 不显示 |
| 统计 `sources_present` | 无（`sourceStats` 回退） | v1 快照照常 |
| 原文预览 | 依赖 8779 服务根 = REPO_ROOT | standalone/file:// 显示 unavailable |
| host 协议落 `public/schema/` | G-B 未决 | V3 沿用模块内协议；不扩大 |
| IDE 真机跳转 | Cherry/Electron | `UNDECIDABLE`，人类试用签收 |
| 打包后预览 | 宿主 read 能力 | V3 不做 |

- **V3 不启动 V2b**；不修改 44 篇文档；不重钉 oracle/audit。

---

## 6. 风险与未闭合

| 风险 | 级别 | 缓解 |
|---|---|---|
| 收纳隐藏清单导致身份不可达 | 中 | K1 人类裁决；hover/卷宗/展开兜底 |
| 单过滤改动面大，易留双语义 | 高 | 删除 `rosterMode/statusFilter`；探针断言无旧属性 |
| dim 点仍可点，用户误以为筛选未生效 | 中 | `#filterNote` 明写「其余 M 个灰显」；dim 点 hover 仍出 tooltip |
| 预览解析 44 篇边界 | 中 | 纯函数 fixture + 44 篇实跑；失败显示 unavailable，不伪造 |
| 预览读仓库路径 | 低-中 | `document_root` 前缀 + `.md` + 无 `..` + 2MB 上限；只读 |
| 阅读卷宗真机定位 | 中 | V2a 遗留；人类试用必须点一次 |
| HsgButton 改动影响 Cherry 单测 | 中 | 更新 dist/单测；保留 `data-hsg-*` 锚 |
| 760 卷宗遮挡 | 低 | 沿用 V2a；全屏卷宗可滚 |

**未闭合**：V2b 机械头、host 协议落 public、IDE live、打包预览、1e6/缩放/深链。

---

## 7. 交接（三段）

- **(1) 工程过程**：V3-0 备份 → V3-1 三环 → V3-2 两态 → V3-3 单过滤 → V3-4 卷宗/预览 → V3-5 按钮 → V3-6 阅读卷宗 → V3-7 统计/帮助 → V3-8 4 视图 → V3-9 验证/文档。每步独立验收，失败回退该步。
- **(2) 交接状态**：**计划已交付**；未改任何产品文件；V3-1 可开工；K1/K2/K3 需人类确认（K2 未确认不得开工 V3-3）。
- **(3) 最终结果**：每步有文件/函数/验收；测试经 F40；红先证 10 条；回滚源明确；V2b/契约未闭合项显式。