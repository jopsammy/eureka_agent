# 08 · V2a 独立验证报告（全局进展锚点星轨图）

> **后续状态（2026-11-18 19:50 更新）**：P1-A17 修复后复验已完成，见 §10。**V2a 结论由 FAIL 更新为 PASS（P1 已通过；IDE live 仍 UNDECIDABLE；V2b 仍未闭合）**。§0–§9 保留为修复前独立验证原文，供追溯。

> **日期**：2026-11-18　**角色**：lelouch/Zero 权威支线下的独立验证叶（V2a）
> **性质**：独立复跑 + 只读 DOM/API 复核 + 静态/测试代码核对。**未修改** UI/产品代码、数据、`public/`、`.eureka/`、四锚、HsgEntry/Cherry、44 篇 h14 机械头、任何 V2b 文件。
> **写面**：本文件；同目录追加只读探针与截图（`08_probe_independent.py`、`08_run_pure_unit.py`、`evidence_independent*`、`screens_independent*`）。
> **环境**：8779 由实现方运行（PID 40652，`127.0.0.1:8779`）；未启停 dev/核/桥；`real_snapshot.json` 仅经被测 `/api/refresh` 变更，未手工编辑。
> **读入**：`05_v2_design.md`、`06_v2_implementation_plan.md`、`REPORT.md`、`probe_v2.py`、当前 `constellation.html` / `src/constellation.js` / `real_model.js` / `serve.py` / `HsgEntry.tsx` / `HsgButton.tsx` / Cherry `HsgEntry.tsx`、`ui/dist/**`、单测文件、当前快照与 V2b 相关 schema/validator/机械头。

---

## 0. 四值结论

| 项 | 结论 |
|---|---|
| **V2a** | **FAIL**（187 项独立判据中，**1 项产品判据失败**：折叠态空白点击命中隐形热区；其余全绿） |
| **P0** | **0** |
| **P1** | **1**（折叠态隐形热区，见 §4） |
| **P2** | 若干（见 §6；含未观测/覆盖缺口、协议合规债、测试 oracle 脆性） |
| **V2b** | **未闭合**（44 篇机械头仍 v1/evidence；schema/validator/core/views/producer/u0/classification/oracle/state44 均未改） |
| **建议人类试用** | **可做观感试用，但不建议作为 V2a 验收/签收**；先修 P1 并补 collapsed 空白点击判据、重跑 F40，再由人类在 dev 8779 做终验（含 IDE 真机跳转）。 |

一句话：V2a 的主体（4 视图、无「证据」、无时间视图、星轨/轨迹、卷宗、统计、真实刷新、外壳）经独立复跑**确实落地**；但折叠态的「空白点击」仍会通过隐藏节点的旧坐标打开卷宗——这是一条真实存在的**隐形热区**，实现方探针只在展开态测过空白点击，故其「无热区」绿证不覆盖该分支，不能据此判 V2a 全绿。

---

## 1. 复跑与证据

### 1.1 主探针（实现方 `probe_v2.py`）独立复跑

命令（F40 唯一入口，代码级墙 case 120s / whole 120s / step 30s / stall 30s）：

```
python test_reports\_harness\test_entry_adapter.py \
  --script test_reports\f37\hsg\constellation_v2\probe_v2.py \
  --script-arg=--out=<...>\probe_result_independent.json \
  --script-arg=--redfirst-out=<...>\redfirst_independent.json \
  --script-arg=--screens=<...>\screens_independent \
  --case-timeout-s 120 --whole-timeout-s 120 \
  --evidence-dir test_reports\f37\hsg\constellation_v2\evidence_independent
```

- run_id：`20261118T110827Z_12040`；**PASS**；`wall_actual=24.853s`；**177 checks / 0 fail**；**8 red-first 全红（可区分）**。
- 资源：avail before 7437.8 MB / min 6992.9 MB；child RSS max 432.2 MB；未触墙。
- 真实刷新：`generated_at 2026-11-18T10:54:23Z → 2026-11-18T11:08:41Z`；`sha256 9eaa5521… → e75daa4c…`；mtime 变化。
- 证据：`constellation_v2/evidence_independent/**`、`probe_result_independent.json`、`redfirst_independent.json`。

> 结论：实现方 177 checks 的 PASS 可复现，不是伪造；但其判据覆盖缺口见 §5。

### 1.2 我的独立只读探针（新增）

```
python test_reports\_harness\test_entry_adapter.py \
  --script test_reports\f37\hsg\constellation_v2\08_probe_independent.py \
  --case-timeout-s 120 --whole-timeout-s 120 \
  --evidence-dir test_reports\f37\hsg\constellation_v2\evidence_independent2
```

- run_id：`20261118T111509Z_39264`；11.6s；**187 checks，1 项产品判据失败**（折叠态空白点击），另 1 条 red-first 因缺陷实际发生而呈现「非常量」——见 §4/§5。
- 数值期望全部**从 `real_snapshot.json` 现算**（不是硬编码）：44 / 36 / 5 / 3；32 / 11 / 1；12；184 / 55 / 44；30 / 14；30 / 13 / 1；35 / 8 / 1；43 / 1；32 / 12。
- 结果：`constellation_v2/08_independent_result.json`；证据：`evidence_independent2/**`；截图：`screens_independent2/`。

### 1.3 纯函数单测（独立复跑）

```
python test_reports\_harness\test_entry_adapter.py \
  --script test_reports\f37\hsg\constellation_v2\08_run_pure_unit.py \
  --case-timeout-s 120 --whole-timeout-s 120 \
  --evidence-dir test_reports\f37\hsg\constellation_v2\evidence_independent_unit
```

- run_id：`20261118T111831Z_38488`；**PASS**；`tests 45 / pass 45 / fail 0`；0.56s。
- 覆盖 `sourcesOf` / `sourceRefOf` / `claimTypeLabel(evidence→支撑)` / `sourceStats` v1+v2 / `documentHref` / `clusterOfMember` 等。
- 未复跑模块13 vitest 5 文件与 Cherry `renderer-browser`（资源门口径见 §5.3）；只做了内容核对。

### 1.4 快照/服务状态

- 最终快照：`sha256 085e888b…`，`generated_at 2026-11-18T11:15:20Z`，`members=44`，`schema=hsg-real-snapshot/v1`，`counts` 不变；`oracle.status=match`、`audit_crosscheck={status:match, rows:44, diff:[]}`。
- `GET /api/summary`：200，`schema=hsg-summary/v1`，claims 44 / settled 32 / open 11 / unknown 1，`critical_clusters` 1 条（authority:insufficient），`oracle=match`。
- `POST /api/refresh`：真实 202；立即第二次 **409（同 job_id）**；轮询至 **ok**；`generated_at 11:14:49Z → 11:15:20Z`，sha/mtime 变；刷新后 members/counts/state_counts **语义不变**（幂等）。
- `Origin: http://evil.example` → **403**；`POST /api/nope` → **405**。
- 无可见窗：`serve.py` 以 `CREATE_NO_WINDOW`、stdout/stderr 重定向临时文件、无 `PIPE`；本次只做代码级核对（见 §5.3）。

---

## 2. V2a 判据逐项表

> 结果含义：`PASS(live)` = 真实页面/真实端点观测；`PASS(stat)` = 源码/构建产物/测试内容静态核对；`UNDECIDABLE` = 本轮无法观测（不判产品红/绿）。

| # | 判据 | 结果 | 证据 / 备注 |
|---|---|---|---|
| A1 | 页面加载、无 console/pageerror | **PASS(live)** | 三视口 selfcheck：`#map`/claims>0/body>200/`data-load-state=ready`；主探针 `console_errors=0`、`pageerrors=0`（仅 404 分支预期诊断已标注） |
| A2 | 标题/品牌 = `全局进展锚点星轨图` | **PASS(live/stat)** | `<title>`、`.brand` 逐字（live）；overlay `aria-label` 见 HsgEntry 源码（静态） |
| A3 | 人类界面无「证据」 | **PASS(live)** | 三视口 body 初始、卷宗、统计均无 `证据`；`evidence` token 无；技术细节默认折叠/懒加载（展开才写入原始 `evidence`） |
| A4 | 4 视图精确 44/36/5/3，无时间/任务/证据/责任伪视图 | **PASS(live)** | `[role=tab]`=4，keys=`global/state/craft/other`，计数=快照现算；`#views` 无「时间」；无 `data-view=time/task/evidence/responsibility` |
| A5 | 左侧 `现状 12` / `全部`，无英文 family 文本 | **PASS(live/stat)** | `现状 ${attention}`=12；`全部` 不带数字；行数=12；切换视图后 attention=11/1/0 与快照一致；可见分类均为「状态/工艺/其他锚点」，原始 `state/craft/structural` 只在技术细节展开时出现（源码核对） |
| A6 | 视图切换 claim 集 / 选中过滤关卷宗 | **PASS(live)** | state=36、craft=5、other=3、global=44；选中后切 craft → 卷宗关闭、`data-selected-claim=""` |
| A7 | 星轨几何/状态语法 | **PASS(live/stat)** | 全部 `.star r=3.2`；groups closed/open/undet=32/11/1；3 个轨道名；undet 空心+虚线；无 status icon；三段弧按可见计数绘制（源码核对，未逐段量弧长） |
| A8 | 折叠态轨迹条 | **PASS(live)** | collapsed 时 `#trajectory` 可见；3 段；12 tick；含「按风险排列（不是时间）」；无 `44 members` 大字；expanded 时节点可见、轨迹隐藏；Esc 不折叠 |
| A9 | 刷新真实 | **PASS(live)** | 202→轮询→ok；POST 被抓到；`generated_at`/sha/mtime 均变；文案「已更新 · 11-18 19:08」类 |
| A10 | 刷新失败分支不伪装成功 | **PASS(判据映射，mock)** | 404→unavailable、refused→「更新被拒绝」、timeout→「更新超时」；均为路由 mock 的诊断映射，不作为产品闭合证据；真实 403/409/405 见 §1.4 |
| A11 | 统计面板与快照现算一致、无一事实多处 | **PASS(live)** | 独立探针按快照现算 9 组字符串全部命中；统计不含「证据」；技术细节懒加载；overview 无「验证 有效/人类 35/引用 184」 |
| A12 | 卷宗全中文、来源、复制、技术细节折叠 | **PASS(live)** | 无 `证据/evidence/evidenced_by/part_of/as-of/oracle/authority/cluster/打开证据文件`；`来源 N 条`=sources；复制 id→「已复制」；`#dosSources` 在、`#dosEvidenceLink` 不在；技术细节默认关且 body 为空 |
| A13 | 无新窗 | **PASS(live)** | `a[target=_blank]`=0；`window.open` 调用记录=0；文档按钮是 `<button>`，无新窗 |
| A14 | IDE 跳转协议 / 降级 | **PASS(live 降级) / UNDECIDABLE(live 跳转)** | standalone：按钮「复制路径（IDE 未接入）」，点击提示「IDE 面板未接入」、页面不关、无新窗；embedded mock：`hsg:open-document` 恰 1 次、路径 `.md`、锚点 id 有；真机 Cherry 跳转未观测 |
| A15 | 关系不伪造 | **PASS(live)** | 全局无对象间线；焦点来源辐条数=来源数；授权者线恰 1 条；无伪三点图/`part_of`/`at_time` |
| A16 | trigger 状态 / hover 摘要 | **PASS(stat)** | 「星轨」+ orbit 图标 + `data-hsg-state/attention`；3 行 tooltip（未闭/不可判/已闭/本批/时点）；不可达→toast、不打开空白 iframe；无呼吸/闪；**未真机观测** |
| A17 | 无隐形热区（空白点击不改 fold/filter/selection；`status-hit`=0；单 tabstop；16px 不误开） | **FAIL(live)** | 展开态：`#map .status-hit`=0、`[data-fold-toggle]` in map=0、空白点击 no-op、`#map [tabindex=0]`=1、isolated node 24px 外 no-op；**折叠态：空白点击打开隐藏节点卷宗**（见 §4） |
| A18 | V1 回归（标签/焦点徽标/帮助焦点/三视口无横滚） | **PASS(live 部分) / UNDECIDABLE(帮助焦点)** | 标签数≤预算、无重叠、宽度≤140.5；焦点徽标显示；三视口无横向滚动；帮助 Tab 焦点陷阱未运行观测（源码有 preventDefault） |
| A19 | 深色条删除（`data-hsg-bar`/`data-hsg-external`=0） | **PASS(stat)** | 模块 HsgEntry 源码、`ui/dist/index.js`、Cherry HsgEntry 均无 `data-hsg-bar/data-hsg-external/新窗口`；单测 `dom.ui`/`dist.smoke` 断言为 null；未在真实 Cherry 中 live 观测 |
| A20 | scope 诚实 | **PASS(live)** | `scopeChip` 含 `f37/homura-s-gun`+`本批`；总数 44 只在全局 tab；统计写「本批统计，不代表全仓」 |
| B | V2b 未闭合项未被触碰 | **PASS(stat)** | 44 篇文档 `anchor-header/v1` + `evidence` 44/44，无 `sources`；无 `anchor_header_v2.schema.json`/`anchor_source.schema.json`/`views/sources.py`；`CLAIM_TYPES` 无 `support`；`AUTHORITY_GATED={closure,evidence}`；validator 无 `anchor-header/v2`；`real_snapshot.py` 仍 v1/`evidence_present`；`classification.json` 30 closure/14 evidence；`oracle_frozen.json`/`state44.json` 未改（11-16） |

---

## 3. 关键结果摘要（按要求）

- **4 视图**：44 / 36 / 5 / 3；tab 文本「全局 / 状态锚点 / 工艺锚点 / 其他锚点」；无时间视图、无任务/证据/责任伪视图；无英文 family 文本（原始键只在技术细节展开时出现）。
- **无「证据」**：初始 body、卷宗、统计均无「证据/evidence」；`#dosEvidenceLink` 不存在；技术细节默认折叠且懒加载（展开后才写入原始 `claim_type=evidence` 等调试值）。
- **刷新**：`GET /api/summary` 200；真实 `POST /api/refresh` 202；并发第二 POST 409；恶意 Origin 403；`/api/nope` 405；轮询到 ok；`generated_at`/sha/mtime 变；刷新后 44 成员与 counts/state_counts 不变；无可见窗（代码级）。
- **外壳**：`data-hsg-bar`/`data-hsg-external` 不存在（源码+dist+单测）；HsgButton 文案「星轨」、hover 3 行摘要（静态）；HsgEntry 已无 40px 条/标题/新窗口；standalone 文档按钮降级为复制+提示、不新窗；`ui/dist` 已重建并含 `onOpenDocument`/`hsg:open-document`（新代码）。
- **Cherry 写面**：仅 `cherry-studio-v1.9/src/renderer/src/pages/agents/components/HsgEntry.tsx` 有 2026-11-18 18:37 的改动；`hsgHost.ts`、`AgentNavbar.tsx`、`AgentContent.tsx`、`electron.vite.config.ts`、`vitest.config.ts` 均为 11/9 或更早。**单文件改动成立**。

---

## 4. P1 失败：折叠态隐形热区（可复现）

**现象**：在 1440×900、`data-fold-state="collapsed"` 下，点击轨迹条上方的空白区域（节点不可见），如果落点距某个隐藏 claim 的旧屏幕坐标 ≤16px，就会打开该隐藏锚点的卷宗。

**复现（独立探针自动执行）**：

1. 打开 `http://127.0.0.1:8779/`，等 `data-load-state=ready`；
2. 点击 `#foldBtn` 折叠；
3. 读取隐藏节点屏幕中心（节点仍在 DOM，`opacity=0`），选一个不在 `.traj-track` 与 tick 附近、视觉上完全空白的点；
4. 点击该点（本次为 `x=862.49, y=371.07`，对应隐藏节点 `h14.task.converge-s3a-runtime`）。

**观测**：

```
before = {fold: "collapsed", filter: "none", sel: ""}
after  = {fold: "collapsed", filter: "none", sel: "h14.task.converge-s3a-runtime",
          dossier: false}     # dossier.hidden=false → 卷宗被打开
```

**判据**：05 §3.5/§3.9、06 S6、A17 明确「空白点击不改变任何状态」「无看不见但会改状态的热区」。该点击视觉上为空白，却改变了 `selection` 并打开卷宗 → **A17 FAIL**。

**代码位置**：

- `modules/模块13_Homura-s-gun锚点契约/ui/src/constellation.js:2271-2274`：`mapwrap` 的 click 兜底无条件调用 `nearestClaim(event.clientX, event.clientY, CLICK_HIT_RADIUS_PX)`。
- 同文件 `:837-855`：`nearestClaim()` 只跳过 `.filtered-out`，**不检查折叠态 / `shown(node)`**；隐藏节点的 `claimXY` 仍保留。

**修复方向（未由本叶实施；写面禁止）**：在该兜底前加 `if (app.dataset.foldState !== "expanded") return;`，或在 `nearestClaim` 内跳过 `!shown(node)` 的节点；补一条 collapsed 空白点击判据（红先证：反事实断言“状态应改变”）后再跑 F40。

**红先证说明**：本独立探针的 `RED-hidden-hotspot.change_expected`（断言“状态应发生改变”）未呈现 RED——因为产品**确实发生了改变**。按两跑制，这恰说明 `collapsed_blank_click_noop` 不是恒真判据，且当前为绿判据的**反例**。

---

## 5. 与实现方 REPORT 的差异 / 假绿 / 未发生观测

### 5.1 可复现且一致

- `177 checks / 8 red-first / PASS`、刷新端点 202/409/403/405/ok、统计数字、4 视图计数、卷宗中文化、无新窗、dist 重建、Cherry 单文件、纯函数 45/45（独立复跑）——均与 REPORT 一致或可独立坐实。
- REPORT §9 的风险（IDE live、host 协议合规、超时只验映射、F40 单测资源门）与实测一致，属于如实登记。

### 5.2 覆盖缺口导致的「假绿」

1. **A17 折叠态空白点击从未被实现方探针观测**：`probe_v2.py` 的 `check_blank_click()` 只在 **expanded** 态点击 map 左下角；`check_roster_and_fold()` 折叠后只按 Esc 并重新展开，没有在 collapsed 态点空白。REPORT §4.3 写「覆盖：… 无热区/空白点击」属于**覆盖表述过宽**；实际该分支为红（§4）。
2. **统计判据是硬编码**：实现方探针断言 `"完整性 完好 43"`、`"引用 184 条…"` 等字面量，不是从快照现算（A11 要求「值由快照现算」）。本次数值恰好一致（我的探针按快照现算也全过），但判据会随快照漂移，属 `D-T1` 测试 oracle 脆性。
3. **帮助焦点陷阱（A18）**：两个探针都未打开帮助、未做 Tab 逃逸测试；只做了源码核对。
4. **HsgEntry/HsgButton 组件（A16/A19）**：本轮未独立重跑模块 vitest / Cherry renderer-browser；仅核对测试内容与构建产物。
5. **IDE 真机跳转**：如实标 `UNDECIDABLE`，未观测；不应被任何「全绿」表述覆盖。

### 5.3 未观测 / 不可判定（不判产品红绿）

- 真实 Cherry/Electron 中的 `requestJump` 定位与 overlay 收起（协议/降级/单测成立）。
- 130s 客户端硬上限 / 120s 服务端超时的真实长任务注入（仅 route mock 映射）。
- 桌面级「无可见窗」（仅代码级 `CREATE_NO_WINDOW` + 重定向 + 无 `PIPE`）。
- 模块13 vitest 5 文件、Cherry `renderer-browser` HsgEntry/HsgAlias：受 F40 1024MB 资源门限制，未复跑（未获 2048 例外；REPORT 的 BLOCKED 说明属实）。

### 5.4 Cherry 写面/授权

- 仅改 `HsgEntry.tsx` 一个 Cherry 文件；`DISPATCH_LEDGER.md:20` 有「Homura's Gun 权威支线负责人…直接改一版 dev 可试」的 2026-11-18 授权，但 V2 REPORT 未明写 Gate G-A 的授权结论。建议补记一句「G-A 由该支线授权覆盖」以免与只读避让表产生歧义；**不据此判 P0**。

---

## 6. 残余 P0/P1/P2

### P0（无）

无数据损坏、无契约越权写入、无 public/.eureka/机械头被改。

### P1

1. **折叠态隐形热区**（§4）：空白点击打开隐藏节点卷宗；违 A17 / 05 §3.9；建议 1 行 guard + 新增 collapsed 空白点击判据。

### P2

1. **IDE live 跳转风险（待活测，当前 UNDECIDABLE；若失败升 P1）**：页面发给宿主的 `path` 是仓库相对路径；`idePanelStore.requestJump` 只做斜杠归一，`IdeFileTree.ideTreeAncestorChain` 以 roots 前缀匹配。若 IDE roots 为绝对路径，跳转可能只关闭 overlay 而 IDE 不定位。**未观测，不判产品红**；人类试用时必须实际点一次「打开锚点文档」并确认 IDE 定位。
2. **host 协议未落 `public/schema/`**（Gate G-B 未决）：`hsg:*` 载荷仍在模块内 + README；合规债，需 s0601 或显式例外登记。
3. **Cherry host glue 无单测**：`isHostActive()` / `requestJump({source:'anchor_doc'})` / 失败回执没有 Cherry 侧测试；现有 `HsgEntry.h13b` 仍是 2026-10-31 的旧 6 条（门控/overlay/Esc/close），只验证库行为。
4. **统计判据硬编码**（§5.2-2）：实现方探针用字面量而非快照现算；建议改为现算，避免快照重生成后误红。
5. **帮助焦点陷阱未观测**（A18 的一部分）：源码有 `preventDefault + focus(helpClose)`，但无本轮运行证据。
6. **760 卷宗遮挡画布外焦点徽标**：V1 已知 P2 残留，V2a 未修（REPORT 已登记）。
7. **折叠轨迹 meta 未写「本批 N」**：06 S6 模板为「… · 本批 N · 按风险排列」；实现为「… · 本批 · 按风险排列（不是时间）」。信息不缺失关键判据，但与计划逐字有差；且「一事实一处」与「本批 N」本身有张力，建议明确口径。
8. **Origin 校验略宽**：`_origin_allowed` 允许 `port=None`（默认 80/443）与 https；设计写「port=8779」。本地 CSRF 触发刷新的风险低，但属口径偏差。
9. **`renderStats` 的 claim_type/doc_kind 归类对未来类型不封闭**：非 `closure` 一律计入「支撑」、`docKindLabel` 返回「其他」但 `docKinds` 只统计三桶；当前 30/14、30/13/1 正确，未来新增类型会少计。
10. **dist 仍含 legacy `HsgOverlay` 死代码**（`宝石星座` 3 处）：不被新 HsgEntry 引用，但会让「全仓无宝石星座」的静态 grep 误报；建议后续清理或标注 legacy。
11. **现状注释文案**：「按风险排序；全部为关键缺口 支撑组 成员」语法生硬（视觉 P2，非功能）。

---

## 7. V2b 未闭合（明确）

| 检查 | 结果 |
|---|---|
| 44 篇 h14 机械头 schema | **44/44 `anchor-header/v1`**；`claim_type` 30 closure / 14 evidence；`evidence` 44/44；`sources` 0/44；无今日修改（最新 mtime 2026-11-16 22:41） |
| `classification.json` | 44 docs，`claim_type` 30 closure / 14 evidence；`kind` 30 closure / 13 evidence / 1 deferred |
| `public/schema/anchor/` | 无 `anchor_header_v2.schema.json`、无 `anchor_source.schema.json`；`anchor_header.schema.json`/adapter 仍 11-12 |
| validator/extractor | `HEADER_SCHEMA="anchor-header/v1"`；validator 无 `anchor-header/v2` / `/sources` 指针 |
| core | `CLAIM_TYPES` 无 `support`；`AUTHORITY_GATED={closure,evidence}` |
| views | 仍 `views/evidence.py`，无 `views/sources.py` |
| producer | `hsg-real-snapshot/v1`；`evidence_present` 仍在；无 `sources_present` |
| u0 | `CLAIM_TYPES` 无 `support` |
| oracle / audit | `oracle_frozen.json`/`state44.json` 仍 11-16，未重钉/未重生成 |

> **V2b 机械头仍未闭合；V2a 的显示映射不等于机械值迁移。**

---

## 8. 建议

1. **不建议**以当前状态给 V2a 签「PASS」或让人类做终验签收；可做一次**观感试用**（四视图、轨迹、卷宗、统计、刷新均值得看），但需知悉折叠态 P1 与 IDE live UNDECIDABLE。
2. 实现方修 P1（折叠态兜底 guard / `shown()` 过滤），并在 `probe_v2.py` 增加「collapsed 空白点击 no-op」判据（含红先证）后复跑 F40；同时在折叠态对隐藏节点做一次 `nearestClaim` 负例。
3. 人类试用时重点点：① 折叠后点空白是否弹卷宗；② 「打开锚点文档」在真实 Cherry/IDE 中是否定位到文件（当前 UNDECIDABLE）；③ 4 视图/统计观感。
4. V2b 仍待人类裁决 G-C/D/E/F；在获得裁决与独立审计生成器前不得启动 44 篇迁移。

---

## 9. 三段交接

- **(1) 工程过程**：读 05/06/REPORT/probe/当前 UI/serve/外壳/dist/单测/快照 → F40 复跑实现方探针（24.85s PASS 177/8）→ 自建只读探针（187 checks，含 4 视图/折叠/卷宗/统计/热区/API 409/403/真实刷新）→ 自建纯函数单测（45/45）→ 静态核对 V2b 未动、Cherry 单文件、dist 新代码。
- **(2) 交接状态**：**V2a = FAIL（1 项 P1）；V2b = 未闭合**。本叶只写本文件与同目录探针/证据；未改产品代码，未启停 dev/核/桥。
- **(3) 最终结果**：V2a 主体判据全部可复现通过；唯一产品失败 = 折叠态隐形热区（§4）。证据链路：`evidence_independent/**`（实现方探针复跑）、`08_independent_result.json` + `evidence_independent2/**`（独立探针）、`evidence_independent_unit/**`（纯函数 45/45）、`screens_independent*/**`（截图）。实现方 REPORT 的 177/8 属实，但其「无热区」绿证不覆盖折叠态，属覆盖缺口。

---

## 10. P1 修复后复验（2026-11-18 19:50）

### 10.1 修复审查（静态）

实现方修复只落在 `modules/模块13_Homura-s-gun锚点契约/ui/src/constellation.js`（mtime 2026-11-18 19:31:33）与 `probe_v2.py`（19:33:21）；44 篇机械头、`public/schema/anchor`、validator/core/views/producer/u0、`classification.json`、`oracle_frozen.json`、`state44.json` 均未变（仍 11-12/11-16，无 v2 schema/`views/sources.py`）。

- `claimVisible(id)`（`constellation.js:814-826`）：要求 `foldState === "expanded"`、`data-visible-claims > 0`、`claimInView`、status filter、`.filtered-out`/`data-filtered-out`、`shown(node)`（祖先 opacity）。
- `nearestClaim()`（`:857-877`）：折叠态首行 `return null`；循环内改用 `claimVisible(claim.id)`。
- mapwrap 空白点击兜底（`:2293-2297`）：折叠态 `return`；只对 `hit && claimVisible(hit.id)` 打开卷宗。
- 修复语义与 `05_v2_design.md §3.5/§3.9`、`06 S6`、A17 一致；未发现以显示层伪装折叠态的绕行。

### 10.2 F40 复跑

| 运行 | run_id | 结果 | 墙 | 证据 |
|---|---|---|---|---|
| 实现方 `probe_v2.py`（本叶经 F40 复跑） | `20261118T114035Z_37292` | **PASS，185/185 checks，9 red-first** | 27.853s | `evidence_p1_reverify/**`、`probe_p1_result.json`、`redfirst_p1.json` |
| 实现方自报（对照） | `20261118T113404Z_29456` | PASS，185/9，26.77s | — | `REPORT.md §10.4`；与本叶复跑一致 |
| 本叶独立 P1 探针 | `20261118T114854Z_21536` | **PASS，58/58 checks** | 17.324s | `evidence_p1_independent/**`、`08_p1_reverify_result.json`、`screens_p1_independent/**` |

- 实现方探针新增 `check_hidden_hotspots()`：折叠态 3 个旧坐标点 + 展开态筛选隐藏 3 点 + `RED-hidden-hotspot.change_expected`；本叶复跑结果与自报一致。
- 快照：复跑刷新 `11:40:52Z → 11:49:09Z`（多次独立轮次）；最终 `sha256 59872cbc…`，44 成员，`oracle=match`、`audit_crosscheck={status:match,rows:44,diff:[]}`。

### 10.3 折叠态隐藏点（独立探针）

三视口回归在 1440×900 执行。折叠后 `expandedLayer` opacity=0；已知 3 个失败点（与前期报告同点）与 2 个**不同**节点均为 `ownOpacity=0`，`elementFromPoint` 命中 `DIV.trajectory`（空白/轨迹容器，不是 claim/tick/seg）：

| 点 | 坐标 | 点击前 → 后 | 结果 |
|---|---|---|---|
| `h14.task.converge-s3a-runtime` | (862.49, 371.07) | fold=collapsed/filter=none/view=global/sel="" / dossierClosed=true → 全等 | **no-op PASS** |
| `h14.task.converge-s45-render-alignment` | (879.31, 373.44) | 同上 | **no-op PASS** |
| `h14.task.converge-s45-unified` | (895.63, 378.13) | 同上 | **no-op PASS** |
| `h14.task.f10-website-progress-tree`（独立补点） | (911.12, 385.07) | 同上 | **no-op PASS** |
| `h14.task.f12-anchor-system`（独立补点） | (925.50, 394.10) | 同上 | **no-op PASS** |

- 点击计数自检：每次点击后 `window.__clicks` 递增（如 7→8、8→9），证明观测动作确实发生，不是“没有点击”。
- **正控制**：点击可见 `.traj-tick` → fold=expanded、`sel=f24-beta-final-freeze`、卷宗打开；证明点击链路未失效。点击 roster 行同样打开卷宗（可见控件，预期行为）。

### 10.4 展开态筛选隐藏点

在展开/global/无筛选下取 3 个 open claim（`f25-eureka-planning-system` / `f26-mode-switch-system` / `f27-agent-cluster-tree`），点击真实 UI「已闭合」筛选；`statusFilter=已闭合`、可见 closed 节点=32。对 3 个旧坐标逐点点击：

- `sel` 保持 `""`、`dossierClosed` 保持 true、fold/filter/view 不变 → **3/3 no-op PASS**。
- **正控制**：点击同一坐标 (862.49, 371.07) 的**可见 closed 节点** `converge-s3a-runtime` → 卷宗打开、`sel` 为该 id。说明同一坐标在“可见”时仍正常工作，证明 no-op 不是点击失效或坐标失效。

### 10.5 其他“隐藏但可点”入口排查

| 入口 | 结果 | 证据 |
|---|---|---|
| tick | 折叠态可见 tick 为**预期**控件：点击展开并打开卷宗 | 正控制 PASS |
| roster | 可见清单行点击打开卷宗（预期） | 正控制 PASS |
| 标签 | 折叠后标签层隐藏，点其旧坐标 → no-op | `collapsed.hidden_label_noop` PASS |
| 焦点徽标 | 折叠后徽标隐藏，点旧坐标 → no-op | `badge.old_point_noop` PASS |
| 统计面板关闭 | 可见关闭按钮正常工作；关闭后旧坐标 `elementFromPoint=SECTION.overview`，点击 no-op | `stats.closed_by_button` + `stats.old_close_no_hidden_open` PASS |
| 视图切换 | 折叠态依次切 state/craft/other/global：fold 仍 collapsed、sel=""、卷宗关闭 | 4/4 PASS |
| 空白点 | 法向空白点 no-op（原 A17） | 结合上述 5 点 |

### 10.6 回归

- 44 claims、`[role=tab]`=4（44/36/5/3）、无时间视图、无「证据/evidence」、无 `a[target=_blank]`、无 `window.open`、`现状 12`。
- 标签：5 个 / 预算 6 / 重叠 0 / 最大宽 115.9px；`#map [tabindex="0"]=1`。
- 折叠：`#trajectory` 可见、3 段、12 tick、含「按风险排列」、节点 0 可见；Esc 不折叠。
- 卷宗：来源 4 条、无「证据」、无「打开证据文件」；统计面板：文档 44/簇 2 等现算值、技术细节懒加载、关闭正常。
- 刷新：`idle → running → ok`；真实刷新 `generated_at 11:46:25Z → 11:49:09Z`、sha/mtime 变；随后 404 路由 → `unavailable`（不伪装 ok）；`console_errors=0`（仅 404 预期诊断 1 条）、`pageerrors=0`。
- 视口/布局：本次 P1 复验在 1440×900 执行；实现方 185 检查仍覆盖三视口与既有回归项。

### 10.7 新判据是否真能红 / 是否只在夹具成立

- **折叠态判据是真红**：本叶**修复前**独立结果 `08_independent_result.json`（2026-11-18 19:15:20，早于修复 mtime 19:31:33）在同一点 (862.49,371.07) 记录 `sel: "" → h14.task.converge-s3a-runtime`、`dossier.hidden=false`；实现方 `evidence_pre_fix/pre_fix_red.json` 也记录 3/3 `changed=true`。本次修复后同一断言（反事实：点击应改变 sel）返回 `AssertionError` → `RED-hidden-hotspot.change_expected` 通过。该判据有区分力，不是恒真。
- **点来源是 live DOM**：实现方与本叶探针都在运行页上取隐藏节点旧坐标与 `elementFromPoint`，不是硬编码夹具；本叶另加两个不同节点（f10/f12）仍 no-op。
- **展开态筛选 no-op 不是“修复前必红”**：旧版 `nearestClaim` 已跳过 `.filtered-out`，所以该分支在修复前很可能已 no-op；它是**回归守卫**，不能单独当作本次修复的必要性证据。真正证明修复必要性的是折叠态前置红证。
- **测试卫生 P2**：实现方 `probe_v2.py:577` 存在“状态非 none 时直接写 `app.dataset.statusFilter='none'` + 合成 click”的兜底；本次实际流程起始为 none，该分支**未执行**，但若未来执行会绕过真实 UI 操作。建议后续改为只点真实 `#clearFilter`。
- **实现方折叠判据缺同态正控制**：若整个折叠 stage 吞掉点击，3 个 no-op 会假绿；实现方 `check_hidden_hotspots()` 未在折叠态点击一个可见 tick 作正控制。本叶独立探针补了该正控制（折叠态点 tick → 展开 + 打开 `f24-beta-final-freeze` 卷宗），证明 click 链有效；建议实现方把该正控制并入探针。

### 10.8 残余（修复后）

- **P0**：0。
- **P1**：0（A17 折叠态隐形热区已通过本叶独立复验；同一坐标在可见态正控制正常）。
- **P2**：
  1. **IDE live 跳转仍 UNDECIDABLE**：`requestJump` 接收仓库相对路径，IDE 树 reveal 以 roots 前缀匹配；真机 Cherry/Electron 尚未验证。人类试用时请点一次「打开锚点文档」确认定位。
  2. host 协议未落 `public/schema/`（Gate G-B）。
  3. Cherry host glue 无单测（现有 `HsgEntry.h13b` 仍是 2026-10-31 的旧 6 条，只覆盖门控/overlay/Esc/close）。
  4. 实现方探针统计数字仍为字面量而非快照现算（D-T1 脆性；本叶独立探针按快照现算通过）。
  5. 帮助焦点陷阱未运行观测（源码有 preventDefault；V1 已 PASS）。
  6. 760 卷宗遮挡焦点徽标（V1 已知）。
  7. 折叠轨迹 meta 未写「本批 N」（与 06 S6 逐字有差）。
  8. `_origin_allowed` 允许 port=None（80/443）与 https，宽于设计「8779」。
  9. `renderStats` 的 claim_type/doc_kind 归类对未来新类型不封闭。
  10. dist 仍含 legacy `HsgOverlay` 的「宝石星座」死代码（未被新 HsgEntry 引用）。
  11. `probe_v2.py:577` 兜底直改 dataset（本次未执行）。

### 10.9 结论（P1 复验）

| 项 | 结论 |
|---|---|
| **P1-A17** | **PASS**（折叠态已知 3 点 + 独立 2 点 no-op；展开筛选隐藏 3 点 no-op；可见正控制正常；ops 计数证明点击发生） |
| **V2a** | **PASS**（P1 已清除；其余 A1–A20 回归维持；IDE live 按既定边界 UNDECIDABLE，不计 FAIL） |
| **V2b** | **未闭合**（44 篇仍 v1/evidence；机械头/schema/validator/oracle/audit 未迁移） |
| **人类试用** | **建议现在进行 dev 8779 试用/签收**；试用时重点：折叠后空白点击（应无反应）、tick/清单/标签/徽标、统计关闭、真实刷新、以及「打开锚点文档」在真实 Cherry/IDE 的定位（当前 UNDECIDABLE）。 |

> **不得混读**：V2a PASS ≠ 产品化闭合；V2b 机械头仍未闭合；IDE live 跳转仍需该次人类试用确认。

