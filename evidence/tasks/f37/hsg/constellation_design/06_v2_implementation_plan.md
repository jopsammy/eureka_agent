# 06 · V2 可施工分步计划

> **性质**：施工计划。**当前未改任何文件**（除本文件与 `05_v2_design.md`）；本计划执行时也只在人类授权的写面内动。V2a = UI/外壳/本地服务；V2b = 机械头/数据契约（s0601 + 人类批准）。
> **依据**：`05_v2_design.md`（下称 05）、01/02/V1 计划/手册 11/V1 独立复验。
> **纪律**：每步给「文件 / 函数或区段 / 改什么 / 验收」；前一步不通过不进下一步；任何超时/失败不写成 PASS。

---

## 0. 施工前置（V2a 与 V2b 都要）

### 0.1 备份（无 git，备份是唯一回滚源）

```
test_reports/f37/hsg/constellation_v2/rollback/<YYYYMMDD>_pre_v2a/
  ├─ constellation.html
  ├─ src_constellation.js
  ├─ src_real_model.js
  ├─ serve.py
  ├─ README.md
  ├─ react_src_components_HsgEntry.tsx
  ├─ react_src_components_HsgButton.tsx
  ├─ ui_dist/                     # 现有 dist（或记录“将由源码重建”）
  ├─ cherry_HsgEntry.tsx          # 仅在 G-A 获批后
  └─ baseline.sha256
```
- 记录 `Get-FileHash` 与 `git status --porcelain`（只作现场留痕；本仓无提交，不能作回滚依据）。
- V2b 另建 `rollback/<date>_pre_v2b/`：44 篇 documents、`classification.json`、`state44.json`、`oracle_frozen.json`、`real_snapshot.json`、schema 文件。

### 0.2 Gate 检查（未决不得开工的部分）

| Gate | 影响步骤 | 未决时 |
|---|---|---|
| G-A Cherry host 写权 | V2a-8 的 IDE 跳转 | D6 标 `BLOCKED(write_surface)`；其余 V2a 可做 |
| G-B host 协议落位 | V2a-8 的协议契约 | 若选 B2，先落模块内 `ui/HSG_HOST_PROTOCOL.md` 并登记例外；若选 B1，先 s0601 MINOR |
| G-C/D/E/F V2b | 全部 V2b | V2b 不启动；V2a 完成即止，未闭合项显式登记 |

### 0.3 资源与纪律

- 不启停 dev/核/桥；只在既有 8779 静态服务上改/测（必要时由人类/主线程按 STARTUP 启停）。
- 所有测试经 `test_reports/_harness/test_entry_adapter.py`（F40）；探针代码级墙（页面 10s、单步 30s、整案 110s、stall 30s、finally 关浏览器）。
- spawn 子进程带 `creationflags=0x08000000`（py）/`windowsHide`（node），不弹窗。
- 测试写 `real_snapshot.json` 只通过被测刷新端点，不手工伪造。

---

## 1. V2a（UI / 外壳 / 本地服务，不触公共契约）

### S1 `serve.py`：`/api/summary` + `/api/refresh`

**文件**：`modules/模块13_Homura-s-gun锚点契约/ui/serve.py`

**改动**
1. 顶部导入：`json, os, subprocess, sys, tempfile, threading, time, uuid`；常量 `PRODUCER = MODULE_DIR / "ui" / "real_snapshot.py"`、`SNAPSHOT = MODULE_DIR / "ui" / "data" / "real_snapshot.json"`、`REFRESH_TIMEOUT_S=120`、`CREATE_NO_WINDOW=0x08000000`（win32）。
2. 模块级：
   ```python
   _refresh_lock = threading.Lock()
   _job = None          # dict: id, state, started_at, finished_at, result, proc
   _job_history = []    # 最近 5 个终态
   ```
3. `Handler.do_GET` 在 `_redirect_entry()` 之前分流：
   - `/api/summary` → `_send_json(200, build_summary())`（加 CORS 头）。
   - `/api/refresh` → `_send_json(200, public_job())` 或 204。
   - 其余走原静态逻辑。
4. `Handler.do_POST`：
   - 仅 `/api/refresh`；其他 405。
   - `Origin` 校验（缺省允许；host ∈ {127.0.0.1, localhost} 且 port=8779 允许；否则 403）。
   - `with _refresh_lock:` 若 `_job.state=="running"` → 409；否则 `_job = start_job()` → 202。
5. `build_summary()`：读 `SNAPSHOT`；缺失/坏 → 503；只投影：
   ```python
   {"schema":"hsg-summary/v1","scope":d["scope"],"generated_at":d["generated_at"],
    "claims":d["counts"]["claims"],"settled":d["state_counts"]["S"].get("settled",0),
    "open":d["state_counts"]["S"].get("open",0),"unknown":d["state_counts"]["S"].get("unknown",0),
    "conflict":d["state_counts"]["S"].get("conflict",0),
    "critical_clusters":[{"key":c["key"],"reasons":c.get("critical_reasons",[])}
                          for c in d.get("clusters",[]) if c.get("critical")],
    "oracle":{"status":(d.get("oracle") or {}).get("status","unknown")}}
   ```
6. `start_job()`：生成 `job_id=uuid4().hex`；`subprocess.Popen([sys.executable,str(PRODUCER),"--quiet"], cwd=str(REPO_ROOT), stdout=tmp_out, stderr=tmp_err, creationflags=CREATE_NO_WINDOW)`；启动 `threading.Thread(target=_wait_job, args=(job,), daemon=True)`；返回 job。
7. `_wait_job(job)`：
   - `proc.wait(timeout=REFRESH_TIMEOUT_S)`；`TimeoutExpired` → `proc.kill()` → `state="timeout"`。
   - `returncode==0` → 重新读 `SNAPSHOT`，校验 `schema in {"hsg-real-snapshot/v1","hsg-real-snapshot/v2"}` 且 `generated_at` 可解析 → `state="ok"`；否则 `state="failed", error_code="SNAPSHOT_INVALID"`。
   - `returncode==2` → 从 stdout 尾部解析 `{"error":{"code":...}}` → `state="refused"`。
   - 其他 → `state="failed"`；保存 `stdout_tail/stderr_tail`（≤4KB）。
   - `finally`：关闭临时文件；`_job_history.append`；释放 running；不按进程名杀。
8. `public_job()`：只暴露 id/state/started_at/finished_at/generated_at/error_code/exit_code/tails；不暴露 cmd/env。
9. `atexit`/`server_close`：若 `_job.proc` 仍在跑，`terminate()` + `wait(5)`；不树杀。
10. `--port/--host` 不变；根路径重定向不变。

**验收**
- `GET /api/summary` 200 且 JSON 与快照现算一致；文件缺失时 503。
- `POST /api/refresh` 202；并发第二次 409；Origin 非本地 403。
- 生产者正常时 `ok`，`real_snapshot.json` mtime 与 `generated_at` 变化；把 `--out` 指向坏路径/坏文档时 `refused` 或 `failed`，**不出现 ok**。
- 超时模拟（环境变量或临时改 `REFRESH_TIMEOUT_S=1` 的测试分支）→ `timeout`，子进程被终止。
- 全程无可见窗；无 `PIPE`。

### S1b `real_snapshot.py` 原子写（防刷新期间读到半个 JSON）

**文件**：`ui/real_snapshot.py`（仅写入方式；不改字段/语义）

**改动**：`out_path.write_text(...)` 改为同目录临时文件 + `os.replace(tmp, out_path)`（同一卷内原子替换）；失败清理临时文件。
**验收**：刷新期间连续 `GET /api/summary` 不出现 JSON 解析错误；写入失败不破坏旧快照；producer `--selfcheck` 仍 PASS。**注意**：这是 V2a 的唯一 producer 改动，走 rules-6 变更档；若认为“V2a 不碰 producer”，可把本步移到 V2b（但刷新读半文件的概率会保留）。

---

### S2 页面骨架与 CSS（去假形态）

**文件**：`ui/constellation.html`

**改动**
1. `<title>全局进展锚点星轨图</title>`；`<html lang="zh-CN">` 保留。
2. `.app` 网格改 `grid-template-rows:48px auto minmax(0,1fr)`；删除 `.familybar`/`.viewbar` 样式；新增 `.views`/`.view-tab`/`.scope-chip`/`.topbtn`/`.trajectory`/`.stats-sheet`/`.source-row`。
3. topbar：
   ```html
   <header class="topbar" data-chrome>
     <div class="brand">全局进展锚点星轨图</div>
     <span class="scope-chip" id="scopeChip"></span>
     <nav class="views" id="views" role="tablist" aria-label="视图">
       <button role="tab" data-view="global" aria-selected="true">全局 <b data-view-count="global">—</b></button>
       <button role="tab" data-view="state" aria-selected="false">状态锚点 <b data-view-count="state">—</b></button>
       <button role="tab" data-view="craft" aria-selected="false">工艺锚点 <b data-view-count="craft">—</b></button>
       <button role="tab" data-view="other" aria-selected="false">其他锚点 <b data-view-count="other">—</b></button>
     </nav>
     <div class="top-actions">
       <button class="topbtn" id="refreshBtn" data-refresh-state="idle" aria-live="polite">锚点轨迹更新</button>
       <button class="topbtn" id="statsBtn" aria-expanded="false" aria-controls="stats">统计</button>
       <button class="topbtn" id="foldBtn" data-fold-toggle aria-expanded="true">收起星轨</button>
       <button class="topbtn icon" id="helpBtn" aria-label="说明与边界">?</button>
       <button class="topbtn icon" id="exitBtn" hidden aria-label="退出星轨图">×</button>
     </div>
   </header>
   ```
4. overview：删除 `[data-ov-what]` 与 `[data-ov-total]`（总数只放 `全局` tab 的 `[data-view-count=global]`）；保留三态按钮/关键/时点；时点节点 `[data-ov-asof]`（由 JS 写「轨迹追踪时点 …」）。
5. 删除 `familybar`、`viewbar`、`real-badge`、`provDetails` 顶层 details、`cartouche`、`count86`、`evidenceCap`、`capCore`、`status-caption`、`active-slot`。
6. stage：roster 文案按钮改 `data-roster-mode="attention"` 文本「现状 —」/`all`「全部」（**全部不带数字**，总数在 4 视图 tab）；保留 `#rosterNote`。
7. mapwrap：保留 `#map`/`#glyphLayer`/`#expandedLayer`/`#relationLayer`/`#labelLayer`；新增 `<div class="trajectory" id="trajectory" hidden></div>`；删除 `.rel-edge.evidence` 等伪图样式，新增 `.focus-source` 样式；`#map` 内不再有 `#status-hit`。
8. 卷宗：`dosDocLink` 由 `<a>` 改 `<button type="button" data-dos-action="document">打开锚点文档</button>`；删除 `dosEvidenceLink`；新增 `#dosSources` 容器；`dosRel` 改「所属」；`dosCluster` 保留；新增 `#dosTechnical`（`<details>`）。
9. 统计面板：`<section class="stats-sheet" id="stats" hidden role="dialog" aria-label="锚点统计">…</section>`，内部 `data-stat` 占位；技术细节容器沿用 `#provPanel`（从 topbar details 移入面板，元素 id 不变以便测试）。
10. help 标题「说明与边界」。

**验收**
- `[data-view-tab]`=0、`[data-hsg-bar]` 不在页面、`.familybar/.viewbar` 不存在、`#provDetails` 顶层不存在。
- `[role=tab]`=4；`#trajectory` 存在且默认 hidden；`#dosSources` 存在；`a[target=_blank]`=0。
- 三视口无横向滚动（CSS 先过；JS 后验）。

---

### S3 数据适配与词汇映射（`real_model.js`）

**文件**：`ui/src/real_model.js`

**改动**
1. `VIEW_KINDS`：接受 `sources`/`evidence` 双读。**唯一正确写法**：必需键 = `constellation/task/time/responsibility` + **`sources|evidence` 恰一**；不再要求五键全在，也不允许两者都缺：
   ```js
   const REQUIRED_VIEW_KEYS = ['constellation','task','time','responsibility'];
   const sourceKey = v => v.sources ? 'sources' : v.evidence ? 'evidence' : null;
   ```
   `assertRealSnapshot` 对 `sourceKey` 为 null 报错；其余四键必须存在。V2b 后主读 `sources`，`evidence` 仅作回滚兼容。
2. 新增纯函数：
   ```js
   export function sourcesOf(member) {
     if (Array.isArray(member?.sources)) return member.sources;
     if (Array.isArray(member?.evidence)) return member.evidence;
     return [];
   }
   export function sourceRefOf(entry) { /* string | {ref} | {path} */ }
   export function claimTypeLabel(value) {
     if (value === 'support' || value === 'evidence') return '支撑';
     if (value === 'closure') return '闭合';
     if (value === 'coverage') return '覆盖';
     if (value === 'counter') return '反例';
     if (value === 'craft') return '工艺';
     return '其他';
   }
   export function sourceStats(snapshot) { /* 184 / 55 / present */ }
   ```
3. `assertRealSnapshot`：`members[].sources` 可选；若 `sources` 与 `evidence` 都无 → 允许（空来源）；不因旧字段缺失报错。
4. 删除 `evidenceHref`（页面不再新窗）；保留 `documentHref` 仅供测试/兼容，不被 UI 使用。
5. `deriveCounts`：`evidencePresent` 改 `sourcesPresent`（双读 `counts.sources_present ?? counts.evidence_present`）。

**验收**
- 用当前 v1 快照：`sourcesOf` 返回 4/5 条；`claimTypeLabel('evidence')='支撑'`；`sourceStats` = 184/55/44。
- 用构造的 v2 快照（`sources`/`support`）：同结果；无 `evidence` 不报错。
- 页面不出现 `证据`/`evidence` 可见文本。

---

### S4 4 视图 + 左侧现状/全部 + 状态筛选（`constellation.js`）

**文件**：`ui/src/constellation.js`

**改动**
1. 状态：`let currentView = 'global'`；`VIEW_KEYS = ['global','state','craft','other']`。
2. `familyKey(member)`：`state`/`craft` → 同名；其他 → `other`。
3. `visibleClaims()`：按 `currentView` 过滤；`other` = 非 state/craft。
4. `renderViews()`：更新 4 个 tab 的 `aria-selected` 与 `[data-view-count]`（现算）；事件委托处理 `[data-view]`。
5. `setView(view)`：更新 `app.dataset.view`；若选中对象不在新视图 → `closeDossier()`；`renderRoster()`、`buildGlyph()`、`applyFilters()`、`renderTrajectory()`。
6. `renderRosterModes()`：`现状 ${attentionClaims().length}` / `全部`（全部不带数字；总数在 4 视图按钮）；`attentionClaims()` 只取 `visibleClaims()` 的非 settled。
7. 删除 `renderFamilyBar()` 与 `familyNames/familyCounts` 的 UI 使用（保留 `counts.families` 给统计）。
8. `matchClaim`：先视图、再状态；空视图可见空态。
9. `renderOverview()`：三态计数（`[data-ov-open/undet/closed]`）、关键簇（中文「关键 支撑组（授权不足）」）、时点（「轨迹追踪时点 …」）；**不写总锚点**（总数在 `全局` tab）；删除 `V 可疑`/`oracle` 文本（移到统计面板）。

**验收**
- 4 个 tab 计数 = 44/36/5/3（当前快照）；切 `state` 后可见 claim=36；切 `craft`=5；`other`=3。
- "现状" 在 `global`=12、`state`=11?（craft 内非 settled = 1，其他=0；以快照现算断言）。
- 切视图不关帮助；若选中不在视图 → 卷宗关闭、`data-selected-claim=""`。
- 无英文 family 文本。

---

### S5 星轨几何 / 状态语法 / 标签 / 焦点来源（`constellation.js` + CSS）

**文件**：`ui/src/constellation.js`、`ui/constellation.html`（样式）

**改动**
1. `buildGlyph()` 改为只渲染 `visibleClaims()` 的三组；所有 claim `r=3.2`；状态类：
   - `data-state-group="closed|open|undet"`；CSS：closed 实心墨、open 实心琥珀、undet 空心虚线。
2. 删除 `groups` 的固定半径差（2.4/3.4/3.2）。
3. 三段弧按可见计数比例；轨道名（`已闭合/未闭合/不可判定`）渲染在弧外侧，**不带数字**；中心不放大文本/进度环。
4. 关键簇：**不在画布上画簇弧/图标**（成员横跨三条轨道，画段会伪造连续性）；节点加 `data-critical="true"` 供 hover `title` 用；组级事实由总览条 + 现状注释 + 统计面板承载。
5. `placeLabels()`：`attentionClaims()` 取自 `visibleClaims()`；预算/碰撞/引线保持 V1；标签文本仅 `subject.id`。
6. `drawRelation()` 重命名/重写为 `drawFocusSources()`：
   - 选中 claim 后，取 `sourcesOf(claim)`（最多 6 条；超过显示前 5 + “+N”）。
   - 从节点向四周（右/上/下/左）固定槽画细实线到小方块；方块 `data-source-node`；`title="来源 · <ref>"`；`dashed` 仅当真实边 `dashed=true`（当前数据都 false）。
   - 在焦点徽标旁写「来源 N 条」；无来源时写「无来源记录」，不画方块。
   - **授权者辐条**：按真实 `owned_by` 语义（`authority.kind+actor`）画 **1 条**细线到「授权者」节点，标签「授权」；映射：`human→人类`、`gn004→GN-004`、`human+gn004→人类 + GN-004`、`none→未授权`；无权威值不画假节点。
   - **删除**固定 `cluster/claim/evidence` 三点伪图、`part_of/evidenced_by/document` 线。
7. 删除 `ring-evidence`/`rel-edge.evidence`/`rel-node.evidence` CSS；新增 `ring-sources`/`focus-source`/`source-node`。
8. 折叠：`#trajectory` 渲染（S6）。

**验收**
- 44 个 `.claim` 的 `r` 全等；`data-state-group` 分布 32/11/1；无 `[data-status-icon]`/图例。
- 选中 `f24-beta-final-freeze`：来源辐条 4 条，端点 `data-source-node`=4；无 `at_time`/`owned_by`/`part_of` 线。
- 选中任意当前成员（如 `converge-s3a-runtime`，4 条来源）同验；授权者辐条恰 1 条且文本正确；另用构造的无来源 fixture → 0 来源辐条 + 「无来源记录」文本（当前 44/44 有来源，必须用 fixture 覆盖空态）。
- 标签 ≤预算、不重叠、≤140px、`#map [tabindex=0]`=1。

---

### S6 折叠轨迹条（`constellation.js` + CSS）

**改动**
1. 新增 `renderTrajectory()`：用 `visibleClaims()` 的 closed/open/undet 计数生成三段宽；`attentionClaims()`（当前视图现状，全局 12）按风险排序放在 0–100% 上（x 位置 = rank/(n-1)，**不是时间**）；关键簇括号；meta 文本「轨迹追踪时点 … · 本批 N · 按风险排列」。
2. `setFold('collapsed')`：隐藏 `#expandedLayer`/`#labelLayer`；显示 `#trajectory`；关闭卷宗；不改变视图/筛选；`#foldBtn` 文本「展开星轨」。
3. `setFold('expanded')`：反向；保留 V1 的 340ms 过渡只作用于 opacity/transform，标签在 `layout()` 后显示（无额外延迟重算）。
4. tick 点击：`setFold('expanded')` + `openDossier(id)`；段点击：`setStatusFilter`。
5. 删除 `count86` 的渲染/样式。

**验收**
- collapsed 时 `#trajectory` 可见、`#expandedLayer [data-claim]`=0（或不可见）；expanded 反向。
- 3 段宽度比例 ≈ 当前视图的 closed/open/undet（全局 32/11/1，容差 1px）；tick 数 = 当前视图现状数（全局 12）；meta 含「按风险排列」；无「44 members」大字。
- Esc 不折叠；空白点击不改 fold。

---

### S7 卷宗 / 帮助 / 统计（`constellation.js` + CSS）

**改动**
1. `paintDossier()` 重写：
   - `dosName`、`dosPill`（未闭/不可判/已闭）、`dosVerdict`（人话）、`dosMeaning`（人话）、`dosTrust`（四分量的中文值）。
   - `dosArchived`（原「族 · state」）：「分类：状态锚点/工艺锚点/其他锚点」；`familyKey` 映射，不显示 `state/craft/structural`。
   - `dosCluster`：「支撑组 · 关键缺口（授权不足）」；用 `claimTypeLabel(cluster.claim_type)`。
   - `dosRel`：「所属：支撑组」；删除 `part_of/evidenced_by/generation` 英文串（generation 移技术细节）。
   - `doc_kind`/`status`/`carrier`/`position_ok` 在可见行全部中文映射（文档类别 闭合/支撑/延后；生命周期 已关闭/已声明/未验证；机械头 头部；位置 正确）；原始值只在技术细节。
   - `dosSources`：`sourcesOf(claim)` 列表（ref + 类型中文 + 复制按钮）；顶部标题 `来源 N 条（引用存在，不等于逐份核验）`。
   - `dosDocLink`：button；点击 `requestOpenDocument(claim.document_ref)`（S9）；无 doc_ref → disabled「无文档」。
   - 删除 `dosEvidenceLink` 与所有「证据」文案。
   - `#dosTechnical`：原始 id/anchor_id/document_ref/carrier/position_ok/provenance/claim_type/family/S/V/I/C；默认折叠，且**内容在用户展开时才创建/写入 DOM**（保证闭合态可见文本与 DOM 不含 `evidence`）。
   - 复制 id/路径保留；`data-dos-action="copy|copy-archive"` 保留。
2. `renderHelp()`：8 段（05 §3.8）；删除「证据」「原型未接线」。
3. `renderStats()`：按 05 §3.7 生成 `[data-stat]`；打开/关闭 `#stats`；Esc 关闭回 `#statsBtn`；面板外无隐形点击区。**技术细节不列原始 `views` 键名**（旧 `renderProvDetails` 的 `views` 行必须删/映射 `evidence→来源`），否则会重新引入禁用词。
4. `renderOverview()` 只保留总览事实；`V 可疑`/`oracle` 移入统计（校验/验证区）。
5. 所有可见英文 token 映射：`settled→已闭合`、`open→未闭合`、`unknown/conflict→不可判定`、`valid→有效`、`suspect→可疑`、`human→人类`、`gn004→GN-004`、`none→未授权`、`declared→待定`、`unverified→未验证`、`closed→已关闭`；原始值只在技术细节。

**验收**
- 可见文本无 `证据/evidence/evidenced_by/part_of/cluster/as-of/source header/oracle/authority`（技术细节默认折叠且不计入可见断言）。
- 来源条数 = `sourcesOf`；复制 id/路径出现「已复制」。
- 统计数值逐项 = 快照现算；总览与统计无重复计数（脚本比对）。
- 帮助 Tab 不逃逸；Esc 关帮助。

---

### S8 刷新状态机（`constellation.js` + CSS）

**改动**
1. `refreshState = 'idle'`；`refreshSnapshot()`：
   - 若 `location.protocol` 非 http(s) 或 `/api/refresh` 404 → `unavailable`。
   - `POST /api/refresh`（`cache:'no-store'`，无 body）；202/409 → `running` + `pollRefresh()`；403/其他 → `failed`。
2. `pollRefresh()`：每 800ms `GET /api/refresh`（4s 超时）；`ok` → `fetchSnapshot()` → 验证 → 渲染 → `status='ok'` + `已更新 · <new time>`；`refused/failed/timeout` → 对应文案；10s 无状态变化只更新“仍在追踪…”；130s 硬上限 → `timeout`。
3. `fetchSnapshot()`：原 `boot()` 的 fetch/assert/start 抽成 `loadSnapshot()`，供初始/刷新共用；刷新后保留 view/filter/selection（不存在则清）。
4. 成功后 `postMessage({type:'hsg:refreshed', generated_at, counts})`（若在 iframe）。
5. 按钮文案/`data-refresh-state`/`aria-busy` 按 05 §4.2；失败不重拉旧快照冒充新。
6. `renderChrome()`：`scopeChip` = `范围 <D.scope> · 本批`（**不写 44**，总数只在总览）；`generated_at` 用于「轨迹追踪时点」与触发条。

**验收**
- 点击 → `running`；真实 producer 执行；快照 mtime/generated_at 变；完成 `ok` 且文案含新时点。
- 端点 404 / 返回 refused / 人为超时：分别 `unavailable/refused/timeout`，**无 ok**。
- 刷新期间重复点击 disabled；409 接管同一任务；页面无假 spinner 常驻。

---

### S9 IDE 跳转（页面侧协议 + 库侧 + host，受 G-A/G-B）

**文件**：`ui/src/constellation.js`、`ui/react/src/components/HsgEntry.tsx`、`ui/react/src/components/HsgButton.tsx`、`ui/react/src/types.ts`（如有）、Cherry host（G-A 后）

**页面侧**
1. 常量 `HOST_PROTOCOL_V=1`；`isEmbedded = window.parent !== window`。
2. 启动时 `postMessage({v:1,type:'hsg:ready',summary}, parentOrigin)`；`parentOrigin` 未知时用 `'*'`（只发不含敏感数据）；监听 `message`，只接受 `event.source===window.parent` 的 `hsg:host`/`hsg:open-document-result`。
3. `requestOpenDocument(path)`：校验仓库相对路径（无 `..`/scheme/反斜杠，长度 ≤1000）；`postMessage({v:1,type:'hsg:open-document',path,anchor_id})`；600ms 无 `hsg:host` 或 `capabilities.openDocument=false` → 复制路径 + 页面提示「IDE 面板未接入，路径已复制」，**不关页**、不新窗。
4. 收到 `ok:true` → 页面不自行关闭（由宿主卸载）；收到 `ok:false` → 提示 + 复制。
5. `exitBtn` 仅在 `isEmbedded` 时显示；点击 `postMessage({v:1,type:'hsg:close'})`；Esc 在根层同样发 close（standalone 不发、不折叠）。

**库侧（HsgEntry）**
1. 删除 40px bar / 新窗口链接 / `REAL_PAGE_TITLE` 条；overlay 仅 iframe（+ 握手失败角落 chip）。打开时焦点移到 iframe（`iframeRef.current?.focus()`）；关闭时焦点回 trigger（`internalRef`）。
2. `useEffect` 监听 `message`：校验 `event.source===iframeRef.current?.contentWindow` 且 `event.origin===EXPECTED_ORIGIN`（`new URL(REAL_PAGE_URL).origin`）；处理 `hsg:ready/hsg:close/hsg:open-document/hsg:refreshed`。
3. 新增 prop `onOpenDocument?: (path:string)=>{ok:boolean;reason?:string}`；收到 `hsg:open-document` → 调用；回 `hsg:open-document-result`；`ok` 后 `setOpen(false)` + 焦点回 trigger；`ok:false` 不关闭。
4. iframe `load` 后发 `hsg:host`（capabilities 由 `onOpenDocument` 是否存在 + 是否 active 决定）；6s 无 `hsg:ready` 显示角落 chip「星轨页未响应 · 关闭 / 重试」。
5. `HsgButton`：`星轨` + orbit 图标 + `data-hsg-state/attention`；tooltip 3 行；不可达点击 toast + 不打开；`aria-label` 更新。
6. `HsgEntry` 挂载时 `fetch SUMMARY_URL`（4s AbortSignal.timeout），无轮询；失败 `unreachable`；打开/收到 `hsg:refreshed` 时更新；不可达时点击不打开空白 iframe，tooltip/`aria-live` 提示「星轨页未启动：请运行 serve.py」。
7. 删除/更新测试中 `[data-hsg-bar]`/`[data-hsg-external]`/`新窗口` 断言。

**Cherry host（G-A 后）**
1. `pages/agents/components/HsgEntry.tsx`：import `{ idePanelStore } from '@ide-panel'`；传 `onOpenDocument={(path)=>{ if(!idePanelStore.isHostActive()) return {ok:false,reason:'ide_unavailable'}; idePanelStore.requestJump({path,source:'anchor_doc'}); return {ok:true}; }}`。
2. 不改 `AgentNavbar` 挂载点；不改 `hsgHost`（除非 host 需要 portal 关闭协调）。
3. 测试：`HsgEntry.h13b.test.tsx`/`HsgAlias.h13b.test.ts`/`AgentContent.hsg.test.tsx` 更新；新增「postMessage 触发 requestJump + overlay 关闭」单测（mock store）。

**验收**
- Standalone：`capabilities.openDocument=false`；按钮「复制路径（IDE 未接入）」；点击复制、页面不关、无新窗。
- Embedded mock：`hsg:open-document` 只发一次；host `ok` → overlay 卸载；`ok:false` → 页面保留 + 提示；路径非法 → 拒绝。
- 单元：`requestJump` 带 `source:'anchor_doc'` 且 path 原样；`isHostActive=false` 不调用；`open` 状态变 false。
- Live IDE 跳转：标 `UNDECIDABLE`（需 Electron/Cherry 真机，V2a 探针不覆盖）。

---

### S10 V2a 验证与收尾

1. 新增 `test_reports/f37/hsg/constellation_v2/probe_v2.py`（Playwright headless；只读 + 刷新端点；三视口；4 视图/折叠/卷宗/统计/标签/无热区/刷新成功与失败模拟）。
2. 经 F40 执行；证据九件套 + `redfirst.json`；红先证 8 条（05 §8.3）。
3. 更新 `ui/README.md`：4 视图、来源词汇、刷新端点、IDE 协议、scope 诚实、V2b 未闭合。
4. 更新 `ui/tests/real_model.test.mjs`：`sourcesOf`/`claimTypeLabel`/`sourceStats`/v1+v2 双读。
5. 重建 `@eureka/hsg-ui`：`pnpm build`（或项目既定），确认 `ui/dist/index.js` 含新组件；Cherry alias 指向 dist（`electron.vite.config.ts:159`）。
6. 三视口截图（1440/1024/760）+ 折叠/统计/卷宗/刷新中/刷新失败；证据落 `constellation_v2/screens/`。
7. **不宣称** V2b、不宣称“无证据”在机械层已改。

**V2a 完成判据**：05 §8.1 A1–A20 全绿；F40 PASS；红先证成立；无 console/pageerror；三视口无横向滚动；`a[target=_blank]`=0；刷新真实生效；IDE 单元链路成立（live 标 UNDECIDABLE）。

---

## 2. V2b（机械头/数据契约；G-C/D/E/F 批准后）

### B0 前置

- 人类裁决 G-C（C1/C2/C3）、G-D（D1/D2）、G-E（E1/E2/E3）、G-F（F1/F2/F3）。
- 若 C3：**不执行 B1–B8**；在 05/06 与本批 note 写 `V2b 未启动（C3）`，V2a 照常闭合。
- 若 C1/C2：先补独立审计生成器（F1/F2）；无生成器不得开始 44 篇迁移。

### B1 schema v2（s0601 + Geass）

**文件**：`public/schema/anchor/anchor_header_v2.schema.json`（新）、`anchor_source.schema.json`（新）、`anchor_adapter.interface.json`（MINOR）、`public/schema/anchor/CHANGELOG.md`、`public/schema/CHANGELOG.md`。

**要点**
- v2 claim 必填：`… body_hash / sources / authority / valid_until / provenance`；`claim_type` 枚举 `closure/support/coverage/counter/craft/custom`；`additionalProperties:false`；notary 派生字段仍拒绝。
- `source` 定义与旧 `evidence` 同形（`kind/ref/hash`）；`$id=urn:eureka:anchor-source:v1`。
- adapter `input_kind` 新增 `markdown_anchor_header_v2_block`；旧值保留。
- v1 文件不改；archive 继续用 v1。

**验收**：契约测试（合法/非法双通过双拒绝）+ 红先证；Geass 落位；人类批准留痕。

### B2 提取器/校验器（双版本）

**文件**：`extractors/header_declared.py`、`extractors/l1_structured.py`、`validators/anchor_validate.py`、`validators/README.md`。

**要点**
- `HEADER_SCHEMAS = {"anchor-header/v1","anchor-header/v2"}`；`declared.schema_value` 保留；v2 `sources` 归一为内部 `evidence`（`AnchorLeaf.evidence` 不变）。
- validator：按 `declared.schema_value` 选 schema；v2 必填 `sources`、指针 `/sources/j`；L-03/L-08 规则号不变；archive 谓词同时接受 v1 `evidence` 与 v2 `sources`；AH-SCHEMA 消息列 v1/v2。
- L1：`sources`/`来源` 别名；`no_sources_unbacked`（若保留旧 reason 字符串，加兼容断言）。

**验收**：v1 archive fixture 通过；v2 合法通过/非法拒绝；v2 缺 `sources` → L-03/AH-SCHEMA；红先证。

### B3 core / views / producer / u0（词汇与关键语义）

**文件**：`core/api.py`、`core/fold.py`、`views/common.py`、`views/model.py`、`views/evidence.py`→`views/sources.py`、`views/registry.py`、`views/constellation.py`/`task.py`/`time.py`/`responsibility.py`、`ui/real_snapshot.py`、`modules/模块0_核适配层/u0_anchor_d2.py`。

**要点**
- `CLAIM_TYPES` 加 `support`（保留 `evidence` legacy）；`AUTHORITY_GATED` 加 `support`；`ARCHIVE_EXEMPT` 加 `support`；critical 谓词保持。
- `VIEW_KINDS` 改 `sources`；`evidence.py` 改名/新增 `sources.py`；edge `sources_of`；node `source`/`source_missing`；attributes `missing_sources/expired_sources`；legend 文案改「来源」。
- `ui/real_snapshot.py`：`SNAPSHOT_SCHEMA="hsg-real-snapshot/v2"`；member `sources`；`counts.sources_present`；`_EXPECTED_MEMBER_KEYS` 改；`check_snapshot` 断言 `sources == [dict(item) for item in leaf.evidence]`；view 循环含 `sources`；fixture/red-first 改字段。
- `u0_anchor_d2.py`：`CLAIM_TYPES` 加 `support`；否则 `custom` 静默降级（P0）。
- **不改**：`core/state_vector.py`（内部属性 evidence）、`core/commitment.py`（canonical 键 evidence）、`core/snapshot.py`（notary payload）、`signal_api` 的原因码/令牌字段、`live_snapshot.py`/`h14_snapshot.py`（legacy）。

**验收**：用 1 篇 v2 fixture 跑通 producer `--no-write`；`views.sources` 节点/边数与旧 evidence 相同（55/184）；`u0` 对 support 不降级；v1/v2 **混合输入可读**（迁移窗口/回滚需要），但迁移批要求 44/44 全量 v2，producer 不因版本混合而拒绝整轮。

### B4 44 篇文档迁移（原子批）

**文件**：`test_reports/f37/hsg/h14/documents/*.md`（44）、`test_reports/f37/hsg/h14/b/classification.json`。

**步骤**
1. 生成改前清单：path / sha256 / body_hash / generation / claim_type / evidence 数 / valid_until.dependency。
2. 按 05 §2.4 逐篇迁移（只改头块；schema v2；sources；support；generation+1；supersedes=self；asserted_at 统一）。
3. `classification.json`：14 条 `kind=evidence`/`claim_type=evidence` → `support`；`family` 不变；`support_label` 不变。
4. 逐篇断言：`body_hash` 不变；`sources` 数与旧 `evidence` 数相等；总 184；`claim_type` 30/14；`valid_until.dependency` 字符串不变。
5. 跑 v2 validator：PASS；跑 producer `--no-write`：`state_counts` 与旧逐项相等；clusters 仍 2，support 簇 critical/authority 不足；`root` 记录为“预期变化”。

**验收**：5 条断言全过；任何一条失败整批回滚。

### B5 独立审计重生成（G-F）

**文件**：`test_reports/f37/anchor_audit/full44/state44.json`（由独立生成器重生成）、其 `REPORT.md`/`before_after.json`（留痕）。

**要点**
- 独立链重扫 44 篇：status/generation/claim_type/authority_kind/body_hash/state_vector/document_bytes_sha256。
- 断言：`body_hash` 稳定；`claim_type` 30/14；`state_vector` 与 producer 一致；`document_bytes_sha256` 与 producer `content_hash` 逐篇一致；`files=44`。
- **不得**用 producer 自己生成审计（失去第二证据源）。

**验收**：`real_snapshot.py` 的 `audit_diff` 为空；否则停止。

### B6 oracle 显式重钉 + 自检

1. 记录旧 `oracle_frozen.json` 与新 root/claim_type 期望。
2. `python ui/real_snapshot.py --pin-oracle test_reports/f37/hsg/h14/g/oracle_frozen.json`（仅在 B5 通过后；不自动）。
3. `python ui/real_snapshot.py --selfcheck` → PASS；`oracle.status=match`、`audit_crosscheck.diff=[]`。
4. 写 `real_snapshot.json`；记录新 `generated_at`/root/state_counts。

**验收**：selfcheck PASS；旧 v1 文档（archive）仍可被 validator 读；页面双读 v2 快照 PASS。

### B7 UI 切换到 v2 主读

**文件**：`ui/src/real_model.js`（保留双读，主读 `sources`）、`ui/src/constellation.js`（已用 `sourcesOf`）、`ui/README.md`、`ui/tests/*`、probe。

**要点**
- 删除 V2a 的 `evidence` 显示映射中的「兼容文案」分支（数据已 v2）；保留读取兼容一版（rollback 用）。
- probe 期望 `sources`/`support`；`views.sources`；统计键 `sources_present`。
- `ui/data/real_snapshot.json` 重新生成并纳入证据（hash/mtime/generated_at）。

**验收**：V2a A1–A20 在 v2 快照上复跑 PASS；无「证据」；`claimTypeLabel` 对 `support` 正确；v1 快照回放仍 PASS（兼容）。

### B8 文档/模板/提示词/u0 同步

**文件**：`templates/anchor_doc_template.md`、`modules/模块2.../Homura_prompt.md`、`validators/README.md`、`ui/README.md`、`core/INTERFACES.md`、`adapters/claim_types.py`（如枚举来源）。

**要点**
- 模板示例 v2；14 项改 `sources`；`claim_type` 示例 `support`（支撑件）/`closure`。
- Homura 操作卡与 11 条规则同步；仍是“文档顶部唯一块”。
- README 写清：v1 archive 只读、v2 新件、页面只读、刷新端点、IDE 协议、scope 边界。

**验收**：新写一篇 v2 样板文档通过 validator；模板与 prompt 字段逐字一致；无「证据」人类文案（内部规则号 L-03 除外）。

---

## 3. 测试计划（通道 A + 通道 B）

### 3.1 通道 A（机械化）

| 层 | 用例 |
|---|---|
| L1 纯函数 | `real_model.sourcesOf/claimTypeLabel/sourceStats` v1+v2；`buildGlyph` 分组/半径；`trajectory` 比例；`path validator` |
| L1 契约 | `assertRealSnapshot` v1/v2；`hsg-summary/v1` schema；host protocol schema（若 B1） |
| L1 组件 | HsgEntry：bar/external 删除、handshake、postMessage 校验、ok/fail 分支、6s 兜底 chip；HsgButton 状态/不可达 |
| L1 serve | summary/refresh 单飞/409/403/timeout/refused/ok；无可见窗 |
| L2 跨进程 | 页面 → 8779 → producer → 快照 → 页面；F40 探针 |
| L5 故障注入 | producer 拒绝/超时/快照坏/API 404/iframe 不 ready/IDE 不可用 |

### 3.2 通道 B（MDLT/真实行为）

- 触发路径：打开 8779 → 首屏 → 4 视图切换 → 折叠/展开 → 打开卷宗 → 统计 → 点击刷新（真实 producer）→ 观察新时点 → 模拟 IDE 不可用（standalone）。
- 机判：`data-view/state`、可见 claim 集合、文本断言（无「证据」/无 `as-of`/无 `新窗口`）、`generated_at` 变化、刷新状态机、辐条数、三视口无横向滚动。
- 陷阱规避：V1 的标签/热区/空白点击/焦点回退清单全部复跑；快照不一致 → `BLOCKED`；`#map` 命中 0 → `UNDECIDABLE`。
- 人类活测只做：观感、价值裁决、Cherry 真机 IDE 跳转签收。

---

## 4. 回滚（分阶段）

| 阶段 | 回滚源 | 动作 | 验收 |
|---|---|---|---|
| V2a | `rollback/<date>_pre_v2a/` | 覆盖 UI/serve/外壳源码；重建 dist；Cherry 改动回退（若获批） | 8779 ready；V1 行为恢复；无 console 错 |
| V2b | `rollback/<date>_pre_v2b/` | 恢复 44 篇/classification/audit/oracle/snapshot；删新增 schema；重建 producer 快照 | 旧 root/旧 state_counts/selfcheck PASS；页面 v1 仍可读 |
| 失败中途 | 同阶段备份 | 不写半批；不“删除重建” | 三值状态如实登记 |

---

## 5. 残余与未闭合（必须显式）

| 项 | 状态 | 说明 |
|---|---|---|
| V2b 机械头迁移 | **未闭合** | 等 G-C/D/E/F；当前仅有设计 |
| 独立审计生成器 | **缺失** | V2b 硬阻塞；不得用 producer 自审 |
| IDE live 跳转 | **UNDECIDABLE**（V2a） | 需 Cherry/Electron 真机；V2a 只到单元/协议 |
| Cherry host 写权 | **BLOCKED** | G-A 未决前不改 |
| host 协议落 public | **待定** | G-B；B2 例外需留痕 |
| 时间视图 | **已裁决不做** | 无新契约；`at_time` 不画 |
| 锚点间关系线 | **当前不可做** | 数据无 anchor↔anchor `refines`；`supersedes` 未投影且均为 self；不伪造 |
| 760 卷宗遮挡焦点徽标 | P2 残留 | V1 已知；V2 不承诺修 |
| 8779 端口发现 / 打包内页面 | 出范围 | 仍硬编码 `http://127.0.0.1:8779/`（`HsgEntry.tsx:25`）；V2 只做 dev 端口；生产化另批 |
| `views.*` 视觉字段消费者 | 未接线 | V2 不消费 `color/impact/brightness/pulse`；统计只用计数 |

---

## 6. 交接（三段）

- **(1) 工程过程**：先 V2a S1–S10（serve → 页面骨架 → 词汇 → 4 视图 → 几何/关系 → 折叠 → 卷宗/统计 → 刷新 → IDE 协议 → 验证）；V2b B1–B8 仅在 gates 批准后启动。
- **(2) 交接状态**：**计划已交付**；V2a 可开工（S9 的 host 部分受 G-A/G-B）；V2b 未启动；未改任何产品文件。
- **(3) 最终结果**：每个 S 有文件/函数/验收；测试经 F40；红先证 8 条；回滚源明确；未闭合项显式。
