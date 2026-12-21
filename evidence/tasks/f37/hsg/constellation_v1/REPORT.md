---
timestamp: "2026-11-18 12:25:00"
issue_id: "模块13-20261118-02"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/ui/constellation.html"
  - "d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/ui/src/constellation.js"
  - "d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/ui/README.md"
  - "d:/eureka_agent/test_reports/f37/hsg/constellation_v1/probe_v1.py"
  - "d:/eureka_agent/test_reports/f37/hsg/constellation_v1/REPORT.md"
affected_modules: ["模块13"]
---

# 模块13 · 锚点星座 UI V1 实现报告（S1–S9）

> **性质**：实现叶交付报告（模块13 8779 只读页面的 V1 信息设计调优）。不含产品闭合声明；模块13 / F37 的闭合由组 lead / 人类收口。
> **计划输入**：`.trae/documents/20261118_模块13_锚点星座UI信息设计调优计划.md`；**工艺依据**：`.trae/documents/工艺锚点族/11_集群树与星座信息设计手册.md`（描述性，非合规判据）。
> **未触碰**：`ui/data/real_snapshot.json`（sha256 `cabd0154c57c16b6…`，mtime `2026-11-16T22:57:13`，与 `generated_at 2026-11-16T14:57:13Z` 一致，未被重生成/修改）、producer、`ui/react/**`、`HsgEntry.tsx`/`HsgButton.tsx`、Cherry、`public/`、`.eureka/`、四锚、`styles.css`。未启停 dev / 核 / 桥。

---

## 1. S1–S9 完成状态

| 步 | 内容 | 状态 | 关键落点 |
|---|---|---|---|
| S1 | 骨架/网格/总览条/删假形态 | 完成 | `.app` 五行网格；`#overview` 常驻；`#famSpacer`/`[data-view-tab]`/`#viewLayer`/`#viewLegend`/`#viewUnavailable`/`.active-slot`/3 个 `.status-caption`/`#capCore`/`#evidenceCap`/`#keyLabels` 删除；`#labelLayer`、`#loading` 新增；roster 改模式按钮 + `#rosterNote` |
| S2 | 总览条 + 「数据」details | 完成 | `renderChrome()` / `renderOverview()` / `renderProvDetails()`；总量/未闭/不可判/已闭/`V 可疑 N`/`oracle`/关键簇/as-of 唯一出口；hash/生成时间/文档根/source/audit/views 收进 `#provDetails` |
| S3 | 需要看清单常驻 + 双向高亮 + 全部 44 | 完成 | `attentionClaims()` 按计划 §2.3 评分；`renderRoster()` 双模式；行内无 `<a>`；`syncHover()` `syncRosterSelection()` |
| S4 | SVG 近场标签 + 风险预算 | 完成 | `labelBudget()` 6/4/0；`placeLabels()` 四槽位 + 碰撞/越界/引线 ≤140px 拒绝；`drawLeaders()` 只画实际显示标签；选中焦点标签可越过预算 |
| S5 | 去陷阱 | 完成 | 删除整画布折叠 `cluster-tap`、三条 `status-hit` 隐形带、`drag`/`suppressClick`/`data-dragging`/`cursor:grab`；`tipContent()` 只剩 `[data-claim]`；空白点击 = 16px 最近对象或**无操作**；claims 去 `aria-pressed`，用 `aria-current`；`#map` 恰 1 个 roving tabindex |
| S6 | Esc 阶梯 + 折叠语义 | 完成 | Esc：帮助 → 卷宗 → 筛选 → `announce("已在总览")`；Esc 不再折叠/切视图；折叠只经 `#foldBtn`；折叠时全部 claim `tabindex=-1` + `#expandedLayer aria-hidden=true` |
| S7 | 筛选语义 | 完成 | 族/状态可组合；不自动展开、不清另一维、不关卷宗；`aria-pressed` 只更新 `#overview [data-status-filter]`；chip 文案「族 X · 状态 Y」；chip × 同清两维且保持模式 |
| S8 | 卷宗/帮助/加载态 | 完成 | 卷宗 `×`（`data-dos-action="close"`）+「返回」均可关且焦点回触发元素；`#dosName` / 关系 / 簇 / 记录可换行（无 `…`）；证据文案「打开证据文件（第 1 条）」+「引用存在 ≠ 已验证」；`doc_kind` 空则不渲染；删 `prov-copy`；帮助重写 8 段 + Tab 焦点陷阱；`#loading` + `aria-busy` |
| S9 | 视图收敛与死代码 | 完成 | 删 `VIEW_ORDER/VIEW_LABELS/setView/showViewUnavailable/layoutViewNodes/renderViewLayer/renderViewFilters/renderViewRoster/classToken/viewCounts/shortRoot/familySummary/stateText`；`#viewLayer` 等 DOM 与 CSS 同步删除；`ui/README.md` 五视图段改写 |
| S10 | 验证探针 | 完成（经 F40 adapter PASS） | `test_reports/f37/hsg/constellation_v1/probe_v1.py` + `evidence/**` |

**未留半删除状态**：静态审计（见 §5）确认 `data-view-tab / setView( / renderViewLayer / currentView / focusables / applyLabelBudget / keyLabels / viewLayer / status-hit / cluster-tap` 在 HTML/JS 中计数全为 0；`node --check` rc=0；页面无 console error / pageerror。

---

## 2. 关键 DOM / 行为（实现后）

- `#app` 数据属性：`data-load-state`、`data-fold-state`、`data-selected-claim`、`data-family-filter`、`data-status-filter`、`data-visible-claims`、`data-label-shown`、`data-label-budget`、`aria-busy`。
- `#overview`（`.app` 第 2 行）：`[data-ov-what]`=「锚点契约总览（只读）」、`[data-ov-total]`=44、三个 `button.ov-filter[data-status-filter]`（未闭 11 / 不可判 1 / 已闭 32）、`[data-ov-suspect]`=「V 可疑 12」、`[data-ov-oracle]`=「oracle match」、`[data-ov-critical]`=「关键 evidence（authority 不足）」、`[data-ov-asof]`=「as-of 2026-11-16T14:57:13Z（N 天前）」。
- `#overview`/`#scopeChip` 之外的技术串只在 `#provDetails`（`generated_at` / `document_root` / 完整 `root` / `source` / `oracle.*` / `audit_crosscheck.status` / views / scope）。
- `#rosterList`：attention 模式 12 行（`data-roster-claim`），顺序 = 评分降序、同分 subject.id 升序 → `f24-beta-final-freeze`、`f35-ux-soundscape`、其余 10 条 id 升序；`#rosterList a` = 0。
- `#labelLayer text[data-label-claim]`：数量 = `data-label-shown` ≤ 预算；引线在 `.leaders`（z-index 0，位于 `#map` 之下，不压字）。
- `#map`：44 个 `[role=button][data-claim]`（无 `aria-pressed`），恰 1 个 `[tabindex="0"]`；无任何 `[data-status-filter]` / `[data-fold-toggle]` / `.status-hit` / `.cluster-tap`；`#mapwrap` cursor=`default`。
- 卷宗：`#dosCluster`（`<key> · 关键：<reasons>` / 非关键）、`#dosTrust`（`S=… · V=… · I=… · C=… · authority … · 证据 N 条（引用存在 ≠ 已验证）`）、`#dosRel`、`#dosCausal`（只渲染非空字段）。
- 视图栏：`星座`（`span.view-current`）+ `原型未接线：任务 / 证据 / 时间 / 责任`（`span.view-proto`）。

---

## 3. 偏差（计划 vs 真实代码 / 实现判断）

| # | 偏差 | 理由 | 影响 |
|---|---|---|---|
| D1 | 计划写 `data-label-claim="id"`；实现取 **member id**（`h14.task.*`），显示文本取 `subject.id` | 与 `[data-claim]`、`claimById` 同一 id 空间，避免两套命名（手册 A-11-07 已知双命名问题），便于对账 | 无行为差异；V4 断言按 member id 集合校验 |
| D2 | 计划未提引线层级；实现把 `.leaders` 放在 `#map` 之下（`z-index:0` vs `#map:1`） | 冒烟实测引线穿过标签文字（"cluster-t**ree**"被打断），属可读性缺陷 | 引线仍可见、标签可读；不新增装饰体系 |
| D3 | 计划未给 roster 行的换行口径；实现把 `.rid` 从 `nowrap+ellipsis` 改为 `normal + overflow-wrap:anywhere` | 需求要求「清单兜底全部 12 个**全名**」；200/224px 列宽下 ellipsis 会截断 `unfreeze-tune-anchor-purification` | 行高可变（1–2 行），12 行仍常驻可见 |
| D4 | `#rosterNote` 的 attention 文案按簇计算：`按风险排序；全部为关键簇 <labels> 成员`（当前 = `evidence`）；不满足时回退「按风险排序（展示启发式，不参与判定）」 | 避免把「全部在关键簇」写死（快照重生成会失效） | 文案随快照成立性变化，不做假声明 |
| D5 | `#dosCausal` 只渲染非空字段（不再输出 `—`）；`doc_kind` 面在 `#dosTrust` 末尾且为空时整段省略 | 计划只要求 `doc_kind` 空不渲染；同批按手册 B-11-04「缺字段整行不渲染」扩展到其余记录字段 | 卷宗不再出现占位符噪声 |
| D6 | cartouche 保留 `簇 N · scope` + authority 计数，删除 `#cartFam`（族行）与 `#activeSlot`（clusters 惰性胶囊） | 计划 §2.4 要求删族行与惰性胶囊；簇数/authority 是总览未覆盖的独立事实 | 少一处族重复；cluster/authority 仍可读 |
| D7 | `layout()` 在 expanded 仍把 `#count86` 放到 (500,42)，但 CSS 在 expanded 下 `opacity:0` | 计划允许「CSS 或 JS 只保留 collapsed」；用 CSS 更少改动、回滚更简单 | 无可见影响 |
| D8 | 探针 `data-label-shown`（1440 = 5，预算 6） | 第 6 个候选四槽位均与已放置标签冲突 → 按计划「放不下不显示」，身份由清单兜底 | 属预期行为，非缺陷 |
| D9 | 卷宗 `×` 用 `button.dos-close`；`#dossier` 仍在 `≤900px` 为 fixed 覆盖层 | 计划只要求可关 + 焦点回退，未要求改变既有窄屏形态 | 760 下卷宗全屏覆盖（沿用旧行为） |

---

## 4. 未完成 / 未验证（显式）

1. **V9「加载态可见（人为延迟 2s 的 fetch mock）」未执行**——计划本身标注为「仅作诊断，非闭合证据」。已机验：`#loading` 在 ready 后 `hidden`、`aria-busy=false`；未做延迟注入。
2. **1024 标签密度偏紧**：4 个标签非重叠（机验 `overlaps=0`），但 `f26` 与 `f25` 相邻距离很小；计划 §7 允许「1024 实测 <2 才降预算」，此处为 4，未降。
3. **未覆盖**（计划 §6.6 已出范围）：HsgEntry iframe 内 Esc/焦点/生产可达性（`UNDECIDABLE`）、live 刷新、深链、跨视图 id 归一、1e6 规模、`state.V` 聚合 `(k)` 语义裁决。
4. **探针性质**：`probe_v1.py` 是 V1 冒烟探针（覆盖计划 §6.3 的 V1–V8/V10–V12 + 部分 V9），已通过 F40 adapter（PASS），但**不构成产品闭合证据**；正式闭合仍按计划与四锚走。

---

## 5. 验证（命令与结果）

### 5.1 静态 / 语法

```powershell
# 语法（本机须经 Python 调 node.exe）
python -c "import subprocess,shutil;print(subprocess.run([shutil.which('node'),'--check',r'modules/模块13_Homura-s-gun锚点契约/ui/src/constellation.js']).returncode)"
# -> 0

# 死引用审计（HTML/JS）
python <audit_refs.py>
# data-view-tab=0 / setView(=0 / renderViewLayer=0 / currentView=0 / focusables=0
# applyLabelBudget=0 / keyLabels=0 / viewLayer=0 / status-hit=0 / cluster-tap=0
# cursor:grab=0 / data-dragging=0 / prov-copy=0 / row-doc=0 / fam-spacer=0
# JS 残留 aria-pressed=4（族按钮 / roster 模式 / 总览三态 / 族同步，均为真 toggle）
```

### 5.2 页面可用性

```powershell
Invoke-WebRequest http://127.0.0.1:8779/ -UseBasicParsing
# -> 200, 28203 bytes（服务 PID 22760，未重启）
```

### 5.3 探针（headless Playwright，1440×900 / 1024×768 / 760×900）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/constellation_v1/probe_v1.py `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f37/hsg/constellation_v1/evidence
```

结果（最后一次）：

| 项 | 值 |
|---|---|
| adapter 状态 | **PASS**（`counts={'PASS':1,...}`，rc=0） |
| 总耗时 | 12.573 s（case 墙 120 s / whole 墙 120 s / step 30 s / stall 30 s；`wall_violation=false`） |
| 探针断言 | 150 条，失败 0 |
| 红先证 | `RED-A.ov_total_is_45` = AssertionError ✓；`RED-B.status_hit_is_1` = AssertionError ✓；对应 GREEN 44 / 0 ✓ |
| 控制台 | console error 0 / pageerror 0（三视口） |
| 器械自检 | `#map`=1、`#overview`=1、`body.innerText`>200、`timeOrigin`>0、`data-generated-at` == 快照 |
| 资源 | child RSS max **405.2 MB**（限 1024）；avail min **11730 MB**（门 6144） |
| 清理 | `orphans: []`；browser/context 于 `finally` 关闭 |

关键机验值：

| 断言 | 1440×900 | 1024×768 | 760×900 |
|---|---|---|---|
| 标签数 / 预算 | 5 / 6（overlaps 0，leaders 5） | 4 / 4（overlaps 0） | 0 / 0 |
| 清单行数 | 12 | 12 | 12 |
| `#map [role=button]` / `[tabindex=0]` | 44 / 1 | 44 / 1 | 44 / 1 |
| 横向滚动 | 无 | 无 | 无 |
| 画布高 | 759 | 627 | 210（±8 内） |

行为机验（1440）：行→卷宗→×（焦点回行）✓；宝石→卷宗同名 ✓；悬停双向 `.is-hover` 各 1 ✓；Esc 阶梯（帮助→卷宗→筛选→无操作）✓，且 Esc 不改折叠 ✓；`craft`+`未闭合` → `data-visible-claims=1`、清状态后 craft=5、筛选不关卷宗/不改折叠 ✓；chip × 同清两维 ✓；`全部 44` ↔ `需要看 12` ✓；3 个空白点点击后折叠/筛选/选中均不变 ✓；折叠按钮不产生 tooltip ✓；760 下选中对象仍显示 1 个焦点标签 ✓。

### 5.4 证据清单

- `test_reports/f37/hsg/constellation_v1/result.json`（150 断言明细 + 红先证 + 三视口 metrics）
- `test_reports/f37/hsg/constellation_v1/evidence/**`：`summary.json` / `adapter.log` / `01_probe_v1.py/{result,time_wall,preflight,cmd,stdout,stderr,progress,resources,orphans}.json|log`
- 截图（`screens/`，均为 headless、真实加载）：
  `1440x900.png`、`1440x900-dossier.png`、`1440x900-help.png`、`1440x900-collapsed.png`、`1440x900-interaction-end.png`、`1024x768.png`、`760x900.png`、`760x900-dossier.png`

---

## 6. 回滚（唯一可用 = 备份覆盖）

`git rev-parse HEAD` 在本仓失败（无提交），`git checkout` 不可用。

```
test_reports/f37/hsg/constellation_v1/rollback/20261118_pre_v1/
  ├─ constellation.html        (30214 B, sha256 0b9f7fe3…)
  ├─ src_constellation.js      (68883 B, sha256 a9502eb3…)
  ├─ README.md                 ( 8629 B, sha256 8ce1fd5b…)
  ├─ baseline.sha256
  └─ git_status.txt            (git status --porcelain 现场，exit=0；全 ?? 未跟踪)
```

回滚步骤（覆盖前先按 `baseline.sha256` 校验副本未被误改）：

```powershell
$b = "test_reports\f37\hsg\constellation_v1\rollback\20261118_pre_v1"
Copy-Item -LiteralPath "$b\constellation.html"   -Destination "modules\模块13_Homura-s-gun锚点契约\ui\constellation.html" -Force
Copy-Item -LiteralPath "$b\src_constellation.js" -Destination "modules\模块13_Homura-s-gun锚点契约\ui\src\constellation.js" -Force
Copy-Item -LiteralPath "$b\README.md"            -Destination "modules\模块13_Homura-s-gun锚点契约\ui\README.md" -Force
```

回滚验收：8779 刷新后 `data-load-state=ready`、`[data-view-tab]` 恢复 5、无 console error；`data/real_snapshot.json` mtime 不变。探针与证据目录保留（只读）。

**改后指纹**（当前工作区）：

| 文件 | 大小 | sha256（前 16） |
|---|---|---|
| `ui/constellation.html` | 28203 | `1f6ff49853f49015` |
| `ui/src/constellation.js` | 57743 | `1a1b1430e2a2133f` |
| `ui/README.md` | 9782 | `f5e3f2b8f792fe16` |

---

## 7. 残余风险

1. **标签与冻结样本的观感差异**：左侧 270/224/200px 清单压缩了画布宽度，比例与冻结样张不再逐像素一致（计划 §7 已列为「中-低」）。已保留米色 / 几何骨架 / 三区语法，未新增装饰体系；但人类观感裁决仍待。
2. **标签几何是估算式布局**：宽 = `len*6.3+8`、高 16（屏幕 px）为估算，非真实测量；不同字体回退/缩放下可能低估宽度，理论上存在轻微压字风险（本次三视口实测 overlaps=0，未覆盖全部 DPI 组合）。
3. **`data-*` 契约面新增**：`data-label-shown` / `data-label-budget` / `data-roster-mode` / `data-critical` 为页面内属性（非公共契约字段，未改 `public/`），但下游若按 DOM 取值需知晓。
4. **筛选与清单模式的语义边界**：attention 模式固定 12 条**不受筛选影响**，all 模式受筛选影响；若人类期望筛选也作用于 attention 清单，需要一次设计裁决（当前按计划 §7 风险表实现并在 `#rosterNote` 明示）。

---

## 8. P1 修复追加（2026-11-18，第二轮）

> 对象 = `03_independent_verification.md` §6 的 **P1-1 / P1-2**。完整改动、前后数据与残余风险见 [04_fix_report.md](04_fix_report.md)；本节只留接口级摘要。**未修改 `03_independent_verification.md`**（保持独立验证方文档独立），独立重判仍由验证方复跑其脚本。

- **P1-1（标签压住其它宝石点）**：`placeLabels` 的槽位拒绝条件新增「标签矩形（外扩 2 px）不得与**除自身外**任一 claim 的 `.star-hit` 屏幕命中圈相交」；不通过换槽，四槽全拒则该标签不显示。覆盖对数 **1440/1024/760 = 4/2/0 → 0/0/0**（独立验证方 `.star` 中心公式同为 0/0/0）；3 个标签中心实际点击 **0 次误开**。标签数 5/4/0 → **3/3/0**（预期代价；未用「减到 0」规避，探针有 ≥1 守卫）。
- **P1-2（选中已闭合对象无焦点标签）【该形态已被 §9 取代】**：选中任意 claim（含 closed）恒有 1 个 `#labelLayer text[data-label-focus]`，文本 = `subject.id`；右侧优先、左/上/下退让、四槽全冲突时按「覆盖最少」的槽位临时覆盖（`pointer-events:none`，不改变底层点击目标）。焦点标签**不计入 `data-label-shown`**（新增 `data-label-focus-shown`）；取消选中 / 关闭卷宗后归 0。实测 closed 选中 `converge-s3a-runtime`：focus=1、shown 3→3、coversOther=2、取消后 0；760 下 focus=1、shown=0。
- **§2 不变式的口径更新**：`text[data-label-claim] 数量 = data-label-shown` 仅在**无选中**时成立；有选中且焦点标签是预算外对象时，`text[data-label-claim]` = `shown + 1`。预算判据一律看 `data-label-shown`。
- **验证**：`node --check` rc=0；F40 `PASS`（171 断言 / 0 失败 / 8 红先证，13.72 s，`orphans=[]`），证据 `evidence_p1fix_final/**`；截图固化在 `evidence_p1fix/screens/**`（含 `1440x900-closed-focus.png`）。
- **回滚**：新增 `rollback/20261118_post_v1_pre_fix/`（**未覆盖** `20261118_pre_v1/`）；改后指纹 `ui/src/constellation.js` `653f29d8…`(61131 B)、`ui/README.md` `2f01caa6…`(10209 B)、`ui/constellation.html` 未变 `1f6ff498…`。
- **残余**：焦点标签在密集已闭合环上仍可能临时覆盖 2 个其它点的命中圈（P1-2 允许，不拦截指针）；标签几何仍是估算式；独立复验未由本叶执行。

---

## 9. P1-2 二次修复（画布外焦点徽标，2026-11-18 第二轮·续）

> 触发：独立复验 `03` §10 —— P1-1 PASS；**P1-2 仍 FAIL**：选中 closed `converge-s3a-runtime` 后焦点标签中心点击误开 `converge-s45-render-alignment`（中心距 11.2 px < `nearestClaim` 16 px）。完整记录见 [04_fix_report.md](04_fix_report.md)。

- **焦点形态（最终）**：移除画布内 SVG 焦点标签与「覆盖最少」兜底；改为画布外固定徽标 `#focusBadge[data-label-focus]`（mapwrap 左下、点云之外，文本「焦点 · <subject.id>」，`pointer-events:none`，`data-label-focus-claim`）。选中任意 claim（含 closed）恒显示，取消/关闭卷宗消失，折叠隐藏；`data-label-focus-shown` 同步 1/0，**不计入 `data-label-shown`**。
- **半径统一**：`CLICK_HIT_RADIUS_PX = 16` 单常量，同时用于 `nearestClaim()` 与标签中心判据，并经 `#app[data-click-hit-radius]` 暴露（探针读该属性，不写第二份）。
- **结果**：徽标 vs 所有 claim 16px 圆 = **0/0/0**（1440/1024/760）；徽标中心点击 **不打开对象、不改选中**（1440/1024 实测；760 徽标在既有全屏卷宗之后，`elementFromPoint` 未落在画布 claim）；首轮误开 1 → **0**。P1-1 保持 **0/0/0**（标签 3/3/0）。
- **验证**：`node --check` rc=0；F40 **PASS**（195 断言 / 0 失败 / 10 红先证，16.84 s，`orphans=[]`），证据 `evidence_p1fix2_final/**`；截图 `evidence_p1fix2/screens/**`（`1440x900-closed-focus.png`、`1024x768-closed-focus.png`、`760x900-closed-focus.png`）。
- **回滚**：`rollback/20261118_post_p1fix_pre_focusfix/`（未覆盖前两次备份）；改后指纹 `constellation.html` `8bd2854a…`(28737 B)、`constellation.js` `e7a65897…`(61707 B)、`README.md` `c02df962…`(10415 B)。
- **残余**：760 全屏卷宗（既有 D9）遮挡画布徽标，徽标由 DOM 断言保证、身份由卷宗标题呈现；预算标签仅有**中心**受 16px 约束（矩形对实际指针命中圈约束），点击标签边缘仍属未覆盖残余。
