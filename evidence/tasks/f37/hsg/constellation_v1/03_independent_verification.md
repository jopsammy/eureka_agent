---
timestamp: "2026-11-18 12:52:00"
issue_id: "模块13-20261118-03"
status: "已完成"
related_files:
  - "d:/eureka_agent/.trae/documents/20261118_模块13_锚点星座UI信息设计调优计划.md"
  - "d:/eureka_agent/.trae/documents/工艺锚点族/11_集群树与星座信息设计手册.md"
  - "d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/ui/constellation.html"
  - "d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/ui/src/constellation.js"
  - "d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/ui/README.md"
  - "d:/eureka_agent/test_reports/f37/hsg/constellation_v1/REPORT.md"
  - "d:/eureka_agent/test_reports/f37/hsg/constellation_v1/probe_v1.py"
  - "d:/eureka_agent/test_reports/f37/hsg/constellation_v1/result.json"
  - "d:/eureka_agent/test_reports/f37/hsg/constellation_v1/evidence_independent/indep_verify_v1.py"
  - "d:/eureka_agent/test_reports/f37/hsg/constellation_v1/03_independent_verification.md"
affected_modules: ["模块13"]
---

# 03 · 模块13 锚点星座 V1 独立验证报告

> **性质**：独立验证叶报告（只读）。验证对象 = `20261118_模块13_锚点星座UI信息设计调优计划.md` 的 V1 实现（`modules/模块13_Homura-s-gun锚点契约/ui/` 三文件）。
> **边界**：未修改 UI、产品代码、`data/real_snapshot.json`、`public/`、`.eureka/`、四锚、`HsgEntry` / Cherry；未启停 dev / 核 / 桥；8779 由实现方原进程提供。所有执行均经 `test_reports/_harness/test_entry_adapter.py`（F40）。
> **输入**：计划全文、手册 11、实现方 `REPORT.md` / `result.json` / `probe_v1.py` / `screens/`、UI 三文件与快照（均独立读取，不复用实现方摘要）。

> **2026-11-18 修复后复验追加（两轮）**：首轮 P1 修复复验 **FAIL**（P1-1 PASS；P1-2 焦点标签中心误开，详见 §10）；第二轮改为画布外 `#focusBadge` 后，最终复验 **PASS**（P1-1 / P1-2 均 PASS；仅 760 徽标遮挡等 P2，详见 **§11**）。§0 的 V1 基础结论 PASS 仍成立。

---

## 0. 结论

**PASS**

- 计划 §6.3 的 **V1–V12 按字面判据全部通过**（独立复跑 200 条断言，0 失败；4 条独立红先证成立）。
- 仍存在 **2 条 P1 残余**（标签遮挡其它宝石点、选中已闭合对象无焦点标签）与若干 P2；它们不构成 V1 机器门槛失败，但属于人类试用时应留意的可见问题（§6）。
- 无 P0；未发现“看起来可点但无效果”或“看不见但会改状态”的控件/热区。
- 计划 §6.6 显式出范围项（HsgEntry iframe 内 Esc/焦点、生产可达性、live、深链、跨视图 id 归一、1e6、`state.V(k)` 语义）仍为 **UNDECIDABLE（不属 V1）**，未混入本结论。

---

## 1. 前置门与只读保证

| 项 | 实测 | 判定 |
|---|---|---|
| 8779 服务 | `GET http://127.0.0.1:8779/` → 302 → `/modules/.../ui/constellation.html` → 200，28203 bytes；LISTEN owner PID **22760**（python，未重启） | PASS |
| 快照一致性 | 页面服务端 `data/real_snapshot.json` sha256 = 本地文件 sha256 = `cabd0154c57c16b65bec7b99f9aa24d69d2ce2cb151065a41c9b79c60c29d29b`；`generated_at = 2026-11-16T14:57:13Z`；mtime = `2026-11-16 22:57:13` | PASS |
| 器械自检 | `#map`=1、`#overview`=1、`body.innerText` > 200、`performance.timeOrigin` > 0、`data-generated-at` = 快照 | PASS |
| 浏览器 | Playwright Chromium headless；1440×900 / 1024×768 / 760×900；无可见窗 | PASS |
| UI 未被本验证修改 | `constellation.html` `1f6ff498…`、`src/constellation.js` `1a1b1430…`、`README.md` `f5e3f2b8…`，与实现方改后指纹逐字一致；快照 hash/mtime 不变 | PASS |

---

## 2. 独立复跑（F40 唯一入口）

### 2.1 实现方探针复跑

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/constellation_v1/probe_v1.py `
  --script-arg=--out `
  --script-arg=test_reports/f37/hsg/constellation_v1/evidence_independent/probe_repro_result.json `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f37/hsg/constellation_v1/evidence_independent/repro_impl_probe
```

- 结果：**PASS**，adapter `counts={'PASS':1}`，rc=0，实际 **12.042 s**（case 120 / whole 120 / step 30 / stall 30；`wall_violation=false`，`natural_exit`）。
- 探针自报 150 条断言、0 失败；RED-A（`[data-ov-total]` 期望 45）与 RED-B（`.status-hit` 期望 1）均按预期抛 `AssertionError`。
- 资源：child RSS max **407.4 MB**（限 1024 MB）；avail min **12423.8 MB**（门 6144 MB）；`orphans: []`。
- 证据：`test_reports/f37/hsg/constellation_v1/evidence_independent/repro_impl_probe/**`、`.../probe_repro_result.json`。

> **关于 300 s 参数**：题面给的 `--whole-timeout-s 300` 在适配器规则下超过 120 s 且无 `--approved-overrun`/`--approval-ref`，会被拒绝（实现方早期 adapter.log `2026-11-18T04:22:37` 即有一条 `whole_timeout_s=300.0s>120s` 的 BLOCKED 记录）。本次实际以 **120 s** 运行；实测 12 s，未触墙，无需 overrun。实际命令如上。

### 2.2 独立探针（本验证自建，只读）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/constellation_v1/evidence_independent/indep_verify_v1.py `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f37/hsg/constellation_v1/evidence_independent/indep_run_final_v4
```

- 结果：**PASS**，adapter `counts={'PASS':1}`，rc=0，实际 **19.964 s**；`wall_violation=false`，`natural_exit`。
- 断言：**200 条，0 失败**；独立红先证 4 条（`ov_total=45`、`status_hit=1`、`roster=13`、`tabstop=2`）全部按预期抛 `AssertionError`。
- 代码级墙：page 10 s / step 30 s / whole 100 s（探针内 watchdog 硬退 124）；adapter 墙 120/120/30/30；`finally` 关闭 browser/context。
- 资源：child RSS max **415.97 MB**；avail min **9502.0 MB**；`orphans: []`；证据 `result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans` 齐全。
- 证据：`test_reports/f37/hsg/constellation_v1/evidence_independent/indep_result.json`、`.../indep_run_final_v4/**`、`.../screens/indep_*.png`。

### 2.3 取证过程披露（诚实项）

- 复跑实现方探针时，我以 `--out` 重定向其 JSON 结果（避免覆盖 `result.json`），但探针内部把截图写死到 `screens/`。我用 `Copy-Item -LiteralPath "...\screens\*"` 做的截图备份未展开通配符（备份为空），故 **实现方原始截图被本次复跑覆盖**。原始截图 SHA256 已记录于 `evidence_independent/evidence_provenance.md`；当前截图与原始为同一 UI 状态，仅 `as-of` 相对年龄随墙钟从“37 小时前”变为“38 小时前”。机器证据 `result.json` 未被覆盖（sha256 `CE19…6591` 未变）。本报告不把实现方截图当作独立断言证据。
- 未启动/停止 dev、核、桥；未写 localStorage；未改快照；未执行 live / 1e6。

---

## 3. V1–V12 判据逐项结果

| # | 判据（计划 §6.3） | 结果 | 独立证据（实测） |
|---|---|---|---|
| V1 | 页面加载成功、无 console error / pageerror | **PASS** | 三视口 `data-load-state=ready`；console error 0 / pageerror 0；器械自检通过 |
| V2 | 首屏四问可答（总览与快照一致） | **PASS** | `[data-ov-what]`=`锚点契约总览（只读）`；44 / 11 / 1 / 32；`V 可疑 12`；`oracle match`；`关键 evidence（authority 不足）`；`as-of 2026-11-16T14:57:13Z（38 小时前）`；`根`/`document_root` 在「数据」details；清单首行 = 唯一 unknown |
| V3 | 12 个 open+unknown 全部有文字身份且可点 | **PASS** | `#rosterList [data-roster-claim]`=12，中线/主题 id 均等于快照现算集合；首行 `f24-beta-final-freeze`、次行 `f35-ux-soundscape`；`#rosterList a`=0；`需要看 12` / `全部 44` 双模式 |
| V4 | 画布标签按风险预算、近场、不重叠 | **PASS（按 V4 字面）** | 1440：5 标签 / 预算 6；1024：4 / 4；760：0 / 0；标签两两 `getBoundingClientRect` 重叠 = 0；leaders = 标签数；最大引线 **14.0 px** ≤ 140；标签 id 全部 ∈ 非 settled。**额外发现：标签遮挡其它宝石点（P1-1，见 §6）** |
| V5 | 按钮语义正确 | **PASS** | `[data-claim][aria-pressed]`=0；选中时 `aria-current="true"` 恰 1；`.ov-filter` 边框 1px；`#rosterList a`=0；复制 id / 复制路径均出现「已复制」；文档链接 HTTP 200（f24 6744 B）、证据链接 HTTP 200（2969 B） |
| V6 | 无隐形热区 | **PASS** | `#map .status-hit`=0、`.cluster-tap`=0、`[data-fold-toggle]`=0、`[data-status-filter]`=0；`#mapwrap` cursor=default；独立扫描找到 6 个空白点，点击前 3 个后 fold / status / family / selected / dossier 全不变 |
| V7 | 点击/关闭/Esc 闭环 | **PASS** | 行→卷宗（名=`f24-beta-final-freeze`）→ `×` 关闭→焦点回行（`h14.task.f24-…`）；宝石→卷宗同名；Esc：帮助→卷宗→筛选→无操作；Esc 从不折叠。760 下卷宗 `position:fixed`，`×`/Esc 均关闭且焦点回行 |
| V8 | 双向高亮 | **PASS** | 悬停行→`[data-claim].is-hover`=1；悬停宝石→行 `.is-hover`=1（且自身 1）；选中行 `.is-selected`=1；tooltip 不含 `none` |
| V9 | 帮助与加载态 | **PASS** | 帮助打开后 Tab×5 焦点始终在 `.help-card`；Esc 关闭并回焦 `#helpBtn`。加载态用页面内 1.5 s fetch 延迟诊断：期间 `#loading` 可见、`aria-busy=true`、`data-load-state=loading`；ready 后 hidden、`aria-busy=false` |
| V10 | 视图诚实收敛 | **PASS** | `[data-view-tab]`=0；`#viewLayer/#viewLegend/#viewUnavailable`=0；`.view-proto` 含「原型未接线」与「任务 / 证据 / 时间 / 责任」 |
| V11 | 筛选组合与无副作用 | **PASS** | `craft` → visible=5；`craft+未闭合` → visible=1；chip=`族 craft · 状态 未闭合`；状态 `aria-pressed`=1；清状态后 craft=5；筛选不折叠、不关卷宗；chip × 同清两维并保持模式 |
| V12 | 三视口布局 | **PASS** | 1440/1024/760：`scrollWidth=clientWidth`、body 同；roster 宽 270/224/760，行 12；画布高 759/627/**210.0**；overview/family/viewbar/stage 均不超出视口；1024 清单可见 |

---

## 4. 按钮 / 热区审计

### 4.1 可点击元素与效果（全量类别）

| 元素 | 数量 | 效果 | 实测 |
|---|---|---|---|
| `#provDetails > summary`（数据） | 1 | 展开/收起 `#provPanel` | 原生 details 开合；含 `generated_at`/`document_root`/完整 `root`/`source`/oracle/audit/views/scope |
| `#foldBtn`（收起/展开） | 1 | 切换 `data-fold-state`；折叠时标签/`#map` tab 停靠点归零 | 每次点击状态真实变化 |
| `#helpBtn` / `#helpClose` | 2 | 开/关帮助；打开时 Tab 焦点陷阱 | 开/关 + 焦点回 `#helpBtn` |
| `.ov-filter[data-status-filter]`（未闭/不可判/已闭） | 3 | toggle 状态筛选，更新 `aria-pressed` | 边框可见，状态真实变化 |
| `.fam-btn`（全部/state/craft/structural） | 4 | 族筛选；与状态可组合 | 每次点击 `data-family-filter` 变化 |
| `[data-roster-mode]`（需要看/全部） | 2 | 切换 12/44 行 | `aria-pressed` 与行数均变化 |
| `#rosterList [data-roster-claim]` | 12（attention）/44（all） | 打开卷宗；键盘 Enter/Space 同效 | 12/44 行；点击/键盘打开、选中高亮、焦点回行 |
| `#map [data-claim]` | 44 | 打开卷宗；方向键/Home/End roving 焦点；Enter/Space 打开 | 44 个 `role=button`，恰 1 个 `tabindex=0`；点击/键盘有效 |
| `#clearFilter`（chip ×） | 1（有筛选时） | 同清族 + 状态，保持模式 | 实测生效 |
| `#dossier .dos-close` / `[data-dos-action=close]`（返回） | 2 | 关闭卷宗，焦点回触发元素 | 1440 与 760 均实测 |
| `#dosDocLink` / `.rel-doc-link` | 1 +（选中时 1） | 新标签打开锚点文档 | f24 文档 200；`.rel-doc-link` 同一 `document_ref` |
| `#dosEvidenceLink` | 1 | 新标签打开第 1 条证据 | f24 证据 200 |
| 复制 id / 复制路径 | 2 | 写剪贴板并显示「已复制」 | 两个都显示「已复制」（仅写系统剪贴板，不写页面数据/localStorage） |
| 总览中的 `V 可疑 / oracle / 关键簇 / as-of` | 0 | 纯文本（非按钮） | 无 cursor:pointer、无点击监听 |
| 画布弧线 / 点文字 / 关系图非 document 节点 | 0 | 纯视觉；标签 `pointer-events:none` | 无隐形状态变更 |

### 4.2 “看起来可点但无效果” / “看不见但会改状态”

- `cursor:pointer` 元素全部能映射到上述真实交互选择器（`unmappedPointer = 0`）；无空名按钮（`buttonsNoName = 0`）。
- 祖先可见性 + `elementFromPoint` 复核后的“不可见但可命中”元素 = **0**；无隐藏状态带、无整画布折叠、无 grab、无 `status-hit`。
- 代表性效果探针（fold / 状态 / 族 / 清除 / 两种 roster 模式 / 帮助开 / 帮助关 / 数据 details / roster 行）**10/10 均产生真实状态变化**；复制两个按钮均产生「已复制」回执；文档/证据链接均解析到 200。
- 唯一“点击不是按文字语义”的情况来自标签遮挡（P1-1）：点击落在 `f25-eureka-planning-system` 标签内、但正压在 f26 宝石点上的坐标时，打开的是 **f26** 卷宗（实测 `name=f26-mode-switch-system`）。标签本身 `pointer-events:none`，故这不是“标签按钮无效果”，而是“标签遮挡了另一个可点击对象”的视觉/路由误导。

---

## 5. 与实现方自报的差异

### 5.1 无“假绿”结论

- 独立复跑实现方探针 **PASS**；独立探针 **200 条断言全绿**，覆盖 V1–V12、按钮效果、空白点、三视口与 760 卷宗；未发现实现方 PASS 断言“实际未发生”。
- 未发现器械假绿：器械自检、页面/服务端快照 hash、`#map`/`#overview` 命中、`timeOrigin` 均真实成立；独立红先证 4 条均可红。
- 实现方红色先证只覆盖 RED-A/RED-B（2 条）——这不足以覆盖其 150 条判据（AGENTS §4.13 的两跑制要求）；但它不使现有绿色失效，只是“判据充分性”的证据缺口（P2）。

### 5.2 实现方 9 项偏差逐条判断

| # | 偏差 | 是否影响 V1 验收 | 判断 |
|---|---|---|---|
| D1 | `data-label-claim` 用 member id，文本用 `subject.id` | 否 | 与 `[data-claim]` 同一 id 空间；V4 用 attention mid 集合校验，行为一致 |
| D2 | `.leaders` 置于 `#map` 之下（z-index 0） | 否 | 实测引线可见、最大 14 px、无标签互相压字；但见 P1-1 节点遮挡（非引线造成） |
| D3 | roster `.rid` 改为可换行 | 否 | 12 行仍常驻；1024 下 `unfreeze…` 换行；无横向滚动 |
| D4 | roster note 按簇动态生成 | 否 | 当前输出 `按风险排序；全部为关键簇 evidence 成员`；快照变化时不伪造 |
| D5 | 空字段整行不渲染 | 否 | 与手册 B-11-04 一致；卷宗无 `—` 噪声 |
| D6 | cartouche 保留 `簇 N · scope` + authority 计数，删族行/惰性胶囊 | 不影响 V1 | 族行已删；但 scope/簇数出现多处（P2-1） |
| D7 | `count86` 在 expanded 由 CSS 隐藏 | 否 | 展开态不可见；折叠态显示 44 |
| D8 | 1440 标签 5 / 预算 6 | 否 | S4 允许“放不下不显示”；V4 只要求 ≤ 预算 |
| D9 | 卷宗 `×`；≤900 仍 fixed 覆盖 | 否 | 760 实测 fixed，`×`/Esc 均可关且焦点回行 |

### 5.3 实现方 4 项未验证逐条判断

| # | 未验证项 | 本验证结论 |
|---|---|---|
| 1 | V9 加载态（人为延迟 2 s 的 fetch mock）未执行 | **已补**：独立用 1.5 s fetch 延迟验证“加载中可见 + `aria-busy`；ready 后隐藏”（PASS）。该项本来在计划中标注“仅作诊断，非闭合证据” |
| 2 | 1024 标签密度偏紧 | **已复核**：4/4 标签，标签-标签 overlap=0；最大引线 14 px；但存在 **2 处标签-其它宝石点遮挡**（P1-1） |
| 3 | HsgEntry iframe 内 Esc/焦点/生产可达性、live、深链、id 归一、1e6、`state.V(k)` | 按计划 §6.6 出范围，保持 **UNDECIDABLE（不属 V1）** |
| 4 | `probe_v1.py` 是冒烟探针，不构成产品闭合证据 | 同意；本报告的 PASS 仅为 **V1 UI 机器判据 + 独立只读复核**，不是模块13 / F37 闭合 |

### 5.4 实现方未登记的差异（补充）

- **§2.3 排序键**：计划写“同分按成员 id 升序”，实现按 `subject.id` 排序。当前快照所有 member id 共享 `h14.task.` 前缀，两种排序产生同一顺序（实际 roster 顺序与两者都一致），故无用户可见差异（P3）。
- **`#provPanel` 多写 `scope` 行**：计划 S2 的清单未列 `scope`；当前 scope 同时出现在 scope chip、cartouche、数据 details（P2-1）。
- **all 模式 44 行均为 `tabindex=0`**：计划只对 `#expandedLayer .claim` 要求 roving；roster 44 个 tab 停靠点可用但键盘负担较重（P2-4）。
- **`result.json.formality` 仍写 `smoke_only_not_run_through_F40_adapter`**：而 adapter 日志与证据均显示已跑 PASS；这是**陈旧元数据**，不是假绿（P2-3）。

---

## 6. 仍存在的问题（P0 / P1，最多 8 条）

**P0：无。**

| # | 级别 | 问题 | 证据 | 影响 / 建议 |
|---|---|---|---|---|
| P1-1 | **P1** | **标签遮挡其它宝石点**：1440 有 4 对、1024 有 2 对“标签矩形覆盖其它 claim 点”；如 f25 标签压住 f26 点、f26 标签压住 f25 点、f27 标签压住 f29+f34 点。标签 `pointer-events:none`，点击该区域会打开被遮住的点（实测 f25 标签区域打开 f26） | `indep_result.json`：`label_covers_other_claim_points`=4/2/0；`label_cover_detail`；`interaction.label_covered_dot_click`；截图 `screens/indep_1440x900.png` | 计划 V4 只检查标签-标签重叠，未检查标签-节点；视觉上“名字与点不对应”，可能误导点选。**不阻断 V1 机器门槛**，但人类试用应重点看 1024/1440 右上簇。建议后续把“不得覆盖其它节点”加入放置拒绝条件（属下一轮，不在本验证修改） |
| P1-2 | **P1** | **选中已闭合对象无焦点标签**：计划 S4 要求“选中对象始终显示一个焦点标签（即使预算为 0）”；实现只遍历 `attentionClaims()`，故选中已闭合项时无该对象的标签 | `interaction.closed_selection_labels`：选中 `h14.task.converge-s3a-runtime` 后 `labelForSelected=0`、`labels=4`、`shown=4`、`budget=6` | 与 V4 的“所有标签 id ∈ 非 settled”字面一致，但与 S4 文本冲突（计划内部张力）。卷宗/清单仍能识别；若人类希望“选中必有标签”，需一次设计裁决 |
| P2-1 | P2 | **一事实多处**：`scope` 出现在 scope chip、cartouche（`簇 2 · scope`）、数据 details；簇数出现在 cartouche 与 details | 截图；`prov` 文本；计划 S2 未列 `scope` 行 | 手册 B-11-02 的负信息风险；不影响判据 |
| P2-2 | P2 | **红先证覆盖不足**：实现方 2/150；本独立 4/200；其余判据未逐条两跑 | `result.json.redfirst` 2 条；`indep_result.json.redfirst` 4 条 | 判据充分性 / 证据强度问题，不是产品红绿 |
| P2-3 | P2 | **探针结果自标签陈旧**：`probe_v1.py` 的 `formality` 固定写 `smoke_only_not_run_through_F40_adapter`，即使在 adapter 下 PASS | `probe_repro_result.json` / 实现方 `result.json`；`repro_impl_probe/adapter.log` | 若下游按 `formality` 读取会误判“未过 F40”；建议后续修正文案 |
| P2-4 | P2 | **all 模式 44 个 roster 行均为 `tabindex=0`** | 44 行、每行 `role=button`；键盘 Tab 需 44 次 | 计划 S3 即如此，属可用性观察（非实现偏差）；键盘/辅助技术负担 |
| P2-5 | P2 | **总览不可判计数只取 `S.unknown`**：未来 `S.conflict>0` 时，roster 归入“当前不可判定”，总览“不可判”却不计 | 代码 `renderOverview` 使用 `byS.unknown`；当前 snapshot `conflict=0` | 当前无影响；快照口径变化时需重算 |
| P2-6 | P2 | **1440 预算 6 只显示 5；1024 标签紧邻** | `metrics`：5/6、4/4；label-label overlap=0 | 计划允许（放不下不显示；1024 未低于 2 才允许降预算）；视觉近邻风险见 P1-1 |

> P1-1 / P1-2 都不导致 V1–V12 失败；P2 均不影响 V1 机器判据。若后续要产品化闭合，建议先处理标签-节点碰撞与 S4/V4 的焦点标签口径冲突。

---

## 7. 能否让人类在 dev 直接试用

**建议试用（仅 8779 只读页，不等于产品闭合）。**

- 支持试用的理由：8779 真实加载、`ready`、无 console/pageerror；首屏四问可读；左侧 12 条清单常驻；44 个宝石、44 个 role=button、1 个 tab 停靠点；空白点击不变天；行/宝石→卷宗→×/Esc 闭环成立；筛选组合与无副作用成立；760 布局可用；帮助、折叠、数据 details、复制与链接均有真实回执/产物。
- 试用时请重点看：
  1. 1440/1024 右上簇的标签是否压住其它宝石点（P1-1）；点标签区域可能出现“名字是 f25、打开的是 f26”。
  2. 选择已闭合对象时画布无该对象的焦点标签（P1-2），身份需看卷宗/清单。
  3. 1024 下 f25/f26 标签近邻；760 下卷宗为 fixed 覆盖层（有 ×/Esc）。
  4. 数据 details、复制、文档/证据链接是否满足人类预期（本次均 200 / 「已复制」）。
- 不建议把本次 PASS 解读为：模块13 / F37 闭合、HsgEntry iframe 内可用、生产 8779 可达、live/深链/1e6 已验。以上仍为 **UNDECIDABLE / 出范围**。

---

## 8. 证据清单

| 证据 | 路径 |
|---|---|
| 独立探针源码 | `test_reports/f37/hsg/constellation_v1/evidence_independent/indep_verify_v1.py` |
| 独立探针结果（200 条 + 4 红先证 + findings） | `test_reports/f37/hsg/constellation_v1/evidence_independent/indep_result.json` |
| 独立 F40 证据（六值、墙、preflight、资源、orphans） | `test_reports/f37/hsg/constellation_v1/evidence_independent/indep_run_final_v4/**` |
| 独立截图（1440/1024/760 + 卷宗） | `test_reports/f37/hsg/constellation_v1/evidence_independent/screens/` |
| 实现方探针 F40 复跑 | `test_reports/f37/hsg/constellation_v1/evidence_independent/repro_impl_probe/**`、`.../probe_repro_result.json` |
| 实现方原始机器证据（未被覆盖） | `test_reports/f37/hsg/constellation_v1/result.json`（sha256 `CE19AE5C…6591`） |
| 取证过程披露 / 原始截图 hash / UI 未改指纹 | `test_reports/f37/hsg/constellation_v1/evidence_independent/evidence_provenance.md` |
| 实现方报告 | `test_reports/f37/hsg/constellation_v1/REPORT.md` |

---

## 9. 交接状态（三段式）

1. **工程过程**：逐份读取计划 / 手册 11 / 实现方报告与证据 / UI 三文件 / 快照；检查 8779 前置门；独立复跑实现方探针（F40 PASS）；编写并 F40 执行独立只读探针（PASS，200 断言 + 4 红先证）；独立复核按钮/热区/标签/三视口/卷宗/帮助/加载态；对照 9 项偏差与 4 项未验证；核查 UI 与快照未被本验证修改。
2. **交接状态**：**已闭合（独立验证）**。V1–V12 全 PASS；P1-1 / P1-2 与 P2 残余已登记；出范围项保持 UNDECIDABLE。未修改 UI / 数据 / 契约 / 四锚。
3. **最终结果**：结论 **PASS**；F40 复跑 **PASS**（实现方探针 12.0 s；独立探针 19.96 s，均 `wall_violation=false`、`orphans=[]`）；最高风险 = **标签遮挡其它宝石点（P1-1，f25→f26 实测误路由）**；建议人类在 dev 8779 试用，但按 §7 的重点观察，且不视为产品闭合。

---

## 10. 修复后复验（P1-1 / P1-2，2026-11-18）

> 输入：`04_fix_report.md`、`REPORT.md §8`、修复后的 `ui/src/constellation.js` 标签段、`probe_v1.py`（171 断言版本）、`result.json`。独立读取，不采信自报结论。
> 边界：未修改 UI / 数据 / `public/` / `.eureka/` / 四锚；未启停 dev / 核 / 桥；所有执行经 F40 adapter。UI 复验时指纹：`constellation.html` `1f6ff498…`（未变）、`src/constellation.js` `653f29d8…`（修复版）、`README.md` `2f01caa6…`；快照仍 `cabd0154…`（未变）。

### 10.1 执行与证据

**修复版探针（实现方 `probe_v1.py`）复跑**：

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/constellation_v1/probe_v1.py `
  --script-arg=--out `
  --script-arg=test_reports/f37/hsg/constellation_v1/evidence_independent/p1fix_probe_repro_result.json `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f37/hsg/constellation_v1/evidence_independent/p1fix_probe_repro
```

- **PASS**（adapter `counts={'PASS':1}`，rc=0）；**171 条断言 / 0 失败 / 8 条红先证全红**；实际 14.205 s；child RSS 404.6 MB；avail min 6415.1 MB；`orphans=[]`；墙 120/120/30/30，`wall_violation=false`。
- 证据：`evidence_independent/p1fix_probe_repro/**`、`.../p1fix_probe_repro_result.json`。

**独立复验探针（本验证自建）**：

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/constellation_v1/evidence_independent/indep_verify_p1fix.py `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f37/hsg/constellation_v1/evidence_independent/p1fix_indep_run_final
```

- **FAIL**（adapter `counts={'FAIL':1}`，rc=1）：**95 条断言，1 条失败**（`P1-2.focus_center_no_misopen`）；3 条独立红先证成立；实际 12.585 s；child RSS 408.8 MB；avail min 6534.5 MB；`orphans=[]`；墙 120/120/30/30，`wall_violation=false`。
- 证据：`evidence_independent/indep_p1fix_result.json`、`.../p1fix_indep_run_final/**`、`.../p1fix_indep_screens/indep_1440_closed_focus.png`。

### 10.2 最终结论（四值）

**FAIL**

- **P1-1：PASS**（默认标签的 label-vs-claim 覆盖 0；3 个标签中心点击不误开）。
- **P1-2：FAIL**（焦点标签存在/文本/不计预算/清除均通过，但**点击焦点标签中心会打开 `converge-s45-render-alignment`**，不是选中的 `converge-s3a-runtime`；按用户判据这不是“只是视觉覆盖”）。
- 基础 V1（§0–§9 的 V1–V12）仍 PASS；本次“P1 修复验收”不通过。F40 自报 171 PASS 可复现，但其 P1-2 断言未覆盖焦点标签中心点击，不能作为 P1-2 闭合证据。

### 10.3 P1-1 逐项复判

| 项 | 修复前（§6） | 修复后独立实测 | 判定 |
|---|---|---|---|
| label-vs-claim（`.star-hit` 屏幕圆-矩形） | 1440/1024/760 = 4/2/0 | **0/0/0**（BBox 公式与 SVG `r × CTM` 公式均 0） | PASS |
| 默认标签数 / 预算 | 5/6、4/4、0/0 | **3/6、3/4、0/0** | PASS（≤预算；S4 允许放不下就减） |
| 标签-标签重叠 / 引线 | 0 / 5、0 / 4、0 / 0 | **0 / 3、0 / 3、0 / 0**；最大引线 **14.0 px** ≤140 | PASS |
| 3 个标签中心点击（1440 与 1024） | — | 6 次点击全部 `opened = null`（无 dossier 打开） | PASS |
| 标签 `pointer-events` | — | 全部 `none`；中心 underlay 为 `null` 或自身 | PASS |
| 预算标签 id ∈ attention | — | 是（f24/f25/f26） | PASS |

> 3/3/0 低于修复前 5/4/0，但计划 S4 明确允许“全部槽位被拒 → 该标签不显示”，V4 只要求 ≤ 预算；故 **不判 FAIL**。代价是 1440/1024 只有 3 个画布标签，身份由常驻清单兜底（P2 记录）。

### 10.4 P1-2 逐项复判

**通过部分**：

| 项 | 独立实测 | 判定 |
|---|---|---|
| 选中 closed `converge-s3a-runtime` 后 `text[data-label-focus]` | **1**，`data-label-claim = h14.task.converge-s3a-runtime` | PASS |
| 焦点标签文本 / title | `converge-s3a-runtime` / 同名 | PASS |
| `pointer-events` | `none` | PASS |
| 焦点不计预算 | `data-label-shown` 选前 3 → 选后 3；`data-label-focus-shown=1`；总 `text[data-label-claim]` = 4 = shown+1 | PASS |
| 关闭 / Esc 后 | focus=0、focusShown=0、shown=3、selected="" | PASS |
| 760 下选中 closed | focus=1、labels=1、shown=0、`pointer-events=none`、卷宗 fixed | PASS |

**失败部分（导致 P1-2 FAIL）**：

- 选中 closed 后，焦点标签覆盖 **2** 个其它 claim 的命中圈：`h14.task.converge-s45-render-alignment`、`h14.task.converge-s45-unified`。
- 焦点标签中心 `elementFromPoint` = **null**（表面空白），但距 `converge-s45-render-alignment` 的 `.star-hit` 中心仅 **11.21 px**（距自身 `converge-s3a-runtime` 为 18.13 px）；`mapwrap` 的 `nearestClaim(...,16)` 兜底因此把点击判给该 claim。
- **实际点击焦点标签中心**（文本 `converge-s3a-runtime` 的可见区域）：打开 **`converge-s45-render-alignment`**，而不是 `converge-s3a-runtime`。这不是“只是视觉覆盖”，是实际误开/误读。
- 点击被覆盖的 `converge-s45-render-alignment` 点（在焦点标签下）同样打开该 claim；指针确实不拦截（`pointer-events:none`），但底层 16 px 最近对象规则仍产生误路由。
- **根因**：标签放置拒绝使用 `.star-hit` 命中半径（约 9.5 px），而画布点击兜底使用 16 px 最近对象半径；焦点标签中心 11.21 px > 9.5 px、< 16 px，放置检查通过，点击却命中其它对象。只修“覆盖命中圈”不足以覆盖点击语义。

**P1-2 判定：FAIL**（“焦点标签存在”已修；“焦点标签中心不误开”未修）。

### 10.5 修复引入的回归检查

| 项 | 独立实测 | 判定 |
|---|---|---|
| 44 claims / `role=button` / `#map [tabindex=0]` | 44 / 44 / 1（closed 选中后仍 1） | PASS |
| `status-hit` / `cluster-tap` / map 内 fold/filter | 0 / 0 / 0 / 0 | PASS |
| 空白点击（1440，3 点） | fold / status / family / selected / dossier 均不变 | PASS |
| console error / pageerror | 0 / 0（1440/1024/760 默认加载） | PASS |
| 横向滚动 | 1440/1024/760 均 `scrollWidth=clientWidth` | PASS |
| 总览数值 | 44 / 11 / 1 / 32；`V 可疑 12`；`oracle match` | PASS |

### 10.6 残余 P1 / P2

| 级别 | 残余 | 证据 / 影响 |
|---|---|---|
| **P1** | **焦点标签中心误开**：选中 closed 的中心标签文本区域距 `converge-s45-render-alignment` 11.21 px，点击打开该 claim | `P1-2.focus_center_no_misopen` FAIL；`interaction.focus_center_click`；`focus_center_nearest`；截图 `indep_1440_closed_focus.png` |
| P2 | 焦点标签覆盖 2 个其它命中圈（视觉）；`pointer-events:none`，不拦截指针；底层点点击打开被覆盖 claim | `coverPairsBBox` 2；`focus_covered_dot_click`；P1-2 允许的临时覆盖，但仍可读性风险 |
| P2 | 长 closed 名称焦点标签仍按 S4 截断：`converge-s45-render-alignment` → `converge-s45-render-align…`；title 保真全名 | 与修复报告“文本 = subject.id”表述不完全一致；S4 允许 >26 截断，故不判 FAIL |
| P2 | 标签数 5/4/0 → 3/3/0：1440/1024 仅 3 个画布标签；计划允许放不下就减，未用“减到 0”规避 | 3/3/0；≤ 预算；无重叠；最大引线 14 px；清单兜底 |
| P2 | 修复探针未覆盖焦点标签中心点击：`closed_selection` 只检查 `coversOther` 数值，不点击焦点中心，故 171 PASS 不能证明 P1-2 | `probe_v1.py` `closed_selection.*` 断言；独立 `focus_center_click` |
| P2 | 修复报告内部数字不一致：`04_fix_report.md` §0/§3 写 171，§6 写“最终 170 断言”；实测/复跑为 171 | 文档一致性 |
| P2 | 放置拒绝半径（`.star-hit` 约 9.5 px）与点击兜底半径（16 px）不一致，是本次误开根因，也可能影响未来标签 | 代码 `claimHitCircles` / `nearestClaim`；建议对齐 16 px 或禁止标签矩形内最近对象命中 |

> 未发现新的隐形热区、死控件、console error 或 claims/tabstop 回归。P1-1 的默认标签修复是有效的；P1-2 的“焦点标签存在”是有效的，但“点击语义”未闭合。

### 10.7 是否建议现在让人类在 dev 8779 试用

**不建议以“P1-1/P1-2 已修复”作为人类验收/试用前提。**

- P1-1 默认标签已可接受；但 P1-2 仍是可复现的误开：人类选中任意 closed 后，若点击画布中央焦点标签文本（尤其 `converge-s3a-runtime`），可能打开 `converge-s45-render-alignment`。
- 若只是继续观察 V1 页面，可在 dev 8779 做**有条件只读试用**，但必须知情：P1-2 未闭合，焦点标签中心有 16 px 最近对象误路由；不要把它当作修复完成或产品闭合。
- 建议修复叶先对齐“放置拒绝半径”与“点击最近对象半径”（或让标签矩形内不触发 `nearestClaim`），并给焦点标签中心点击增加 P1-2 断言 + 红先证，再复验。

### 10.8 证据清单（复验）

| 证据 | 路径 |
|---|---|
| 修复版探针 F40 复跑 | `test_reports/f37/hsg/constellation_v1/evidence_independent/p1fix_probe_repro/**`、`.../p1fix_probe_repro_result.json` |
| 独立复验 F40（FAIL） | `test_reports/f37/hsg/constellation_v1/evidence_independent/p1fix_indep_run_final/**`、`.../indep_p1fix_result.json` |
| 独立截图（默认 / closed 焦点 / 760） | `test_reports/f37/hsg/constellation_v1/evidence_independent/p1fix_indep_screens/` |
| 修复报告 | `test_reports/f37/hsg/constellation_v1/04_fix_report.md`、`REPORT.md §8` |

---

## 11. 最终复验（focusBadge + 16px，2026-11-18 第二轮）

> 输入：`04_fix_report.md`（最终形态）、`REPORT.md §9`、修复后 `ui/src/constellation.js` 的 `CLICK_HIT_RADIUS_PX` / `#focusBadge` / `pickLabelSlot` / `renderFocusBadge` 段。独立读取，不采信自报结论。
> 边界：未修改 UI / 数据 / `public/` / `.eureka/` / 四锚；未启停 dev / 核 / 桥；所有执行经 F40 adapter。复验时 UI 指纹：`constellation.html` `8bd2854a…`、`src/constellation.js` `e7a65897…`、`README.md` `c02df962…`（修复版）；快照仍 `cabd0154…`（未变）。

### 11.1 执行与证据

**修复版 `probe_v1.py` F40 复跑**：

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/constellation_v1/probe_v1.py `
  --script-arg=--out `
  --script-arg=test_reports/f37/hsg/constellation_v1/evidence_independent/p1fix2_probe_repro_result.json `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f37/hsg/constellation_v1/evidence_independent/p1fix2_probe_repro
```

- **PASS**（adapter `counts={'PASS':1}`，rc=0）：**195 条断言 / 0 失败 / 10 条红先证全红**；实际 18.465 s；child RSS 399.8 MB；avail min 9060.0 MB；`orphans=[]`；墙 120/120/30/30，`wall_violation=false`。
- 证据：`evidence_independent/p1fix2_probe_repro/**`、`.../p1fix2_probe_repro_result.json`。

**独立最终复验探针**：

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/constellation_v1/evidence_independent/indep_verify_p1fix2.py `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f37/hsg/constellation_v1/evidence_independent/p1fix2_indep_final2
```

- **PASS**（adapter `counts={'PASS':1}`，rc=0）：**131 条断言 / 0 失败 / 4 条独立红先证**；实际 27.732 s；child RSS 393.8 MB；avail min 8842.9 MB；`orphans=[]`；`wall_violation=false`。
- 证据：`evidence_independent/indep_p1fix2_result.json`、`.../p1fix2_indep_final2/**`、`.../p1fix2_indep_screens/indep_*_focus.png`。
- 探针内墙：whole 100 s / step 30 s / page 10 s；`finally` 关闭 browser/context。

### 11.2 最终结论（四值）

**PASS**

- **P1-1：PASS**（默认标签 label-vs-claim 0/0/0；中心点击 0 误开；边缘/角点 48 次实测 0 次打开其它 claim）。
- **P1-2：PASS**（画布外 `#focusBadge` 存在/文本/属性/pointer-events/不计预算/清除均正确；徽标矩形与中心 vs 全部 16px 命中圈 = 0/0/0；中心点击 1440/1024/760 均不改选中/卷宗、不打开其它 claim）。
- 760 全屏卷宗遮挡徽标为 **P2**（卷宗标题显示同一 `subject.id`，符合用户允许的降级路径）；1024 打开卷宗后预算标签 3→2 为 **P2**（画布宽度变化，不是徽标占预算）；标签边缘/角点的 16px 约束仍非全像素穷举（P2 观测项，不是已证 P1）。
- 基础 V1（§0–§9）仍 PASS；本次“P1-1/P1-2 修复”验收 **PASS**。

### 11.3 P1-1 最终结果

| 项 | 独立实测 | 判定 |
|---|---|---|
| label-vs-claim（1440/1024/760） | **0 / 0 / 0**（默认标签矩形 vs `.star-hit` 屏幕圆） | PASS |
| 标签中心 vs 其它 claim 的 16px 圆 | **0 / 0 / 0** | PASS |
| 默认标签数 / 预算 | **3 / 6、3 / 4、0 / 0** | PASS（≤ 预算；S4 允许放不下就减） |
| 标签-标签重叠 / 最大引线 | **0 / 14.0 px**（≤140） | PASS |
| 标签中心点击（1440+1024） | 6 次全部 `opened=null`，选中不变 | PASS |
| 标签边缘/角点点击（每标签 8 点；1440+1024 共 **48** 次） | **0 次打开其它 claim**；5 次打开自身 claim（左/右/上/下/角点落点），43 次无打开 | PASS（未见 P1；非全像素穷举，保留 P2 观测） |
| 标签 `pointer-events` / 中心 underlay | 全部 `none`；underlay 为 null 或自身 | PASS |

> 未发现“设计上允许”带过的边缘误开：48 个边/角点实测没有打开其它对象；若未来布局/字体变化改变几何，仍需重新测（P2 观测）。

### 11.4 P1-2 最终结果

| 视口 | 徽标存在/文本/属性 | 16px 覆盖（rect / center） | 中心 under | 中心点击 | 结果 |
|---|---|---|---|---|---|
| 1440×900 | `count=1`、`焦点 · converge-s3a-runtime`、`data-label-focus=1`、`focusClaim=h14.task.converge-s3a-runtime`、`pointer-events=none`、`focusShown=1` | **0 / 0** | `svg#map`（非 canvas claim） | 选中与卷宗不变 | PASS |
| 1024×768 | 同上；`shown` 从 3 变 2（打开卷宗后画布变窄） | **0 / 0** | `svg#map`（非 claim） | 选中与卷宗不变 | PASS |
| 760×900 | 同上；`shown=0`、`focusShown=1` | **0 / 0** | 画布 under=`null`；落点 `#dossier`（其 `data-claim` = 选中 id，**非画布 claim**） | 选中与卷宗不变 | PASS（徽标视觉被全屏卷宗遮挡 → P2） |

补充：

- `#labelLayer text[data-label-focus]` = **0**（旧 SVG 焦点标签已移除）；`#focusBadge[data-label-focus]` = 1；徽标不计预算（`labelCount = data-label-shown`）。
- `#app[data-click-hit-radius]` = **16**（三视口）；`#focusBadge` 中心点击 1440/1024/760 均满足“选中/卷宗不变、无其它 claim 打开”。
- 关闭卷宗（×）后：`#focusBadge[data-label-focus]`=0、`data-label-focus-shown=0`；本次未单独复测折叠态（不在本轮判据内）。
- 1024 打开卷宗后标签数 3→2：这是画布宽度变化导致标签放置变化，不是徽标占预算；徽标 `focusShown=1` 且 `labelCount=2`（P2 信息）。
- 760 徽标 `intersectsDossier=true`，`elementFromPoint` 落在 `#dossier`（其 `data-claim` 为选中 id，不是画布 claim）；卷宗标题 = `converge-s3a-runtime`，身份仍可见（P2，符合用户允许的降级）。

### 11.5 回归

| 项 | 实测 | 判定 |
|---|---|---|
| 44 claims / `role=button` / `#map [tabindex=0]` | 44 / 44 / 1 | PASS |
| `status-hit` / `cluster-tap` / map 内 fold/filter | 0 / 0 / 0 / 0 | PASS |
| 空白点击（1440，3 点） | fold / status / family / selected / dossier 均不变 | PASS |
| console / pageerror | 三视口 + 徽标交互均 0 | PASS |
| 横向滚动 | 1440/1024/760 均 `scrollWidth=clientWidth` | PASS |
| 总览 | 44 / 11 / 1 / 32；`V 可疑 12`；`oracle match` | PASS |

### 11.6 残余 P1 / P2

| 级别 | 残余 | 证据 / 影响 |
|---|---|---|
| **P1** | **无**（本次未复现 P1-1/P1-2 的误开；F40 195 与独立 131 均 PASS） | — |
| P2 | 760 全屏卷宗遮挡画布外徽标；身份由卷宗标题同一 id 呈现 | `intersectsDossier=true`；`underDossier=h14.task.converge-s3a-runtime`；截图 `indep_760x900_focus.png` |
| P2 | 1024 打开卷宗后预算标签 3→2（画布变窄）；徽标不计预算 | `focus_badge` 1024：`shown=2`、`labelCount=2`、`focusShown=1` |
| P2 | 预算标签仅中心受 16px 约束，边缘/角点未被逐像素穷举；本次 48 次边/角点实测 0 次打开其它 claim | `label_edge_clicks` 24+24：0 other；保留观测项 |
| P2 | 默认标签 3/3/0 低于旧 5/4/0；计划 S4 允许放不下就减，未用“减到 0”规避 | `metrics` 3/3/0；≤预算；无重叠；最大引线 14 px |
| P2 | 760 徽标在 DOM 存在但视觉不可见，若人类要求窄屏同时看到徽标需一次设计裁决 | 同上；用户已允许按卷宗标题呈现的降级 |

### 11.7 是否建议现在让人类在 dev 8779 试用

**建议试用（只读，非产品闭合）。**

- P1-1 / P1-2 机验均 PASS：默认标签无覆盖、无中心误开；画布外徽标中心 0 误开、0/0/0 覆盖；760 行为由卷宗标题兜底。
- 试用时重点看：760 全屏卷宗是否接受“徽标被遮挡、身份看标题”；1024 打开卷宗后标签 3→2 的观感；标签边缘点击的偶发行为（本次 48 点未见误开，但不是全像素穷举）。
- 不建议把本次 PASS 解释为模块13 / F37 产品闭合；HsgEntry iframe、live、深链、1e6 等仍在 V1 外（UNDECIDABLE）。

### 11.8 证据清单（最终复验）

| 证据 | 路径 |
|---|---|
| 修复版探针 F40 复跑 | `test_reports/f37/hsg/constellation_v1/evidence_independent/p1fix2_probe_repro/**`、`.../p1fix2_probe_repro_result.json` |
| 独立最终复验 F40 | `test_reports/f37/hsg/constellation_v1/evidence_independent/p1fix2_indep_final2/**`、`.../indep_p1fix2_result.json` |
| 独立截图（默认 / 徽标 1440/1024/760） | `test_reports/f37/hsg/constellation_v1/evidence_independent/p1fix2_indep_screens/` |
| 修复报告 | `test_reports/f37/hsg/constellation_v1/04_fix_report.md`、`REPORT.md §9` |
