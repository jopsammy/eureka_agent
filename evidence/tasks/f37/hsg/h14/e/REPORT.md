# H-14e · Builder 交付报告（真实实践快照 + UI 样张）

- lane：`F37-SYS` · builder 叶（H-14e）
- 工程根：`D:\eureka_agent`
- 写面：`test_reports/f37/hsg/h14/e/**`（唯一写入面；44 篇文档、`h14/b|a|c|d`、`ui-redesign` 全部只读）
- 数据源：`test_reports/f37/hsg/h14/documents/*.md`（44 篇，每篇文末唯一 ` ```anchor ` 块、恰 1 条 claim）
- 生成时刻：`2026-11-02T06:08:30+08:00`

---

## 一、三段交接

### (1) 工程过程

1. 独立解析 44 篇文档文末 `anchor/v1` 块（未读取 `h14/c/**`、`h14/d/**` 中间 JSON），逐篇校验：1 个块 / 1 条 claim / `id == h14.task.<slug>` / `subject == task:<slug>` / scope 一致。
2. 仅从 `h14/b/classification.json` 读取 family 与 doc_kind 标签；计数全部由解析结果重算，再与 classification totals 做等值交叉校验（不复制 totals）。
3. 生成 `e/snapshot.json`（`h14-practice-snapshot/v1`）：counts + 5 视图投影 + fold/root + 44 claims + provenance。
4. 用模块13 `core/state_vector.py`（只读 import）对 44 个 `AnchorLeaf` 求 `from_leaves`，并与 `replay_state` 做差分；I6 唯一性无违规。
5. 生成 `e/hsg_snapshot.js`（`window.HSG_NEW_STANDARD_V2`，`hsg-new-standard-snapshot/v2` 同族 shape）。
6. 由冻结样张 `frozen_new_standard_v2/index.html` 复制生成 `e/sample/index.html`，只做数据接线 / 真实语义文案 / 五视图只读透镜；CSS 原样保留。
7. headless Edge 截图 7 张；`--dump-dom` 做 DOM 断言；独立脚本逐字段对账 44 篇。

### (2) 交接状态

| 项 | 三值状态 | 说明 |
|---|---|---|
| 解析器 + snapshot.json | **已闭合** | 44/44 解析成功，计数与 classification 交叉校验一致 |
| hsg_snapshot.js | **已闭合** | 冻结样张可直接消费；44 claims 渲染 |
| e/sample/index.html | **已闭合（本 lane 机器面）** | 44 claims / 36-5-3 / 44 文档链接 / 0 legacy |
| 截图 7 张 | **已闭合** | 7/7 非空，尺寸与请求一致 |
| DOM 断言 | **已闭合** | verdict=pass，器械自检成立 |
| 一致性检查 | **已闭合** | 0 mismatch |
| H-14f 人类审阅 | **未发生 / 未闭合** | 不在本 lane（人类视觉审阅与价值裁决） |
| F37-UI lane | **不在本 lane / 未闭合** | 本叶只交机器可验的样张与证据 |
| 整体 H-14 | **未闭合** | 待 H-14f 人类审阅与 lead 收口 |

### (3) 最终结果

全部机器判据通过；未发现产品缺陷，未发现观测失败。遗留项见 §八。

---

## 二、snapshot.json 核心数字

`e/snapshot.json`：`schema = h14-practice-snapshot/v1`，`source = h14`，`scope = f37/homura-s-gun`。

| 计数 | 值 |
|---|---|
| documents / claims | 44 / 44 |
| kind | closure **30** · evidence **13** · deferred **1** |
| family | state **36** · craft **5** · structural **3** |
| authority（归一） | human **35** · gn004 **8** · none **1** |
| support | supported **35** · asserted **8** · none **1** |
| 三值（显示映射） | 已闭合 **30** · 未闭合 **13** · 当前不可判定 **1** |

> 说明：`authority` 归一为 human = `human` + `human+gn004`；`support_label` 按 H-14b 同口径由 authority 推导（human→supported / gn004→asserted / none→none），并与 classification 逐条等值校验。

### 五视图投影（`views`）

| 视图 | nodes | edges | 分组 / 说明 |
|---|---|---:|---|
| constellation | 47 | 88（part_of 44 + document 44） | family：state 36 / craft 5 / structural 3 |
| task | 45 | 88（part_of 44 + document 44） | 1 scope + 44 task 节点 |
| evidence | 98 | 184（evidenced_by 140 + document 44） | 44 claim + 54 个唯一 evidence ref |
| time | 44 | 88（part_of 44 + document 44） | 按 `asserted_at`；唯一分组 `2026-11`（44 条） |
| responsibility | 47 | 88（part_of 44 + document 44） | human 35 / gn004 8 / none 1 |

> 边只使用真实关系：`part_of`、`evidenced_by`、`document`；`causal_edges` 全为 `[]`，未编造因果边。

### fold / root

| 项 | 值 |
|---|---|
| 实现 | `modules/模块13_Homura-s-Gun锚点契约/core/state_vector.py::from_leaves` |
| leaves / active_leaves | **44 / 44** |
| `(I, V, C, S)` | `I=intact` · `V=valid` · `C=complete` · `S=open(1)` |
| replay 差分 | 与 `replay_state` 完全一致 |
| I6 唯一性违规 | 0 |
| root | `sha256:358d6b647c876b5bb7e547ca1280285ab6eb121bd5f583b676933df1d094bdcd` |
| root 算法 | 对按 id 升序的 `<id>\t<generation>\t<body_hash>\n` 行做 SHA-256，前缀 `sha256:` |

---

## 三、样张与改动点

- 样张：`test_reports/f37/hsg/h14/e/sample/index.html`
- 基底：`test_reports/f37/hsg/ui-redesign/samples/frozen_new_standard_v2/index.html`（人类冻结版，只读）
- 数据：`e/hsg_snapshot.js`（`source:"h14"`, `scope:"f37/homura-s-gun"`）
- 视觉：**CSS 与视觉结构原样保留**；未改配色、字体、布局骨架、原有交互（点击/筛选/卷宗/键盘/拖拽逻辑保留）。

改动点清单（共 44 处字符串级接线，均由 `e/tools/build_sample.py` 可复现）：

1. `<script src>` → `../hsg_snapshot.js`；`<title>` → 「Eureka 实践锚点 · 44 篇真实 task 快照 · H-14」。
2. 标题/说明/aria 中写死的 `new standard v2`、`archive 86`、`f37/b7`、`86 成员/86 条` 全部改为真实 H-14 语义（44 / 30 / 13 / 1 / 36-5-3）。
3. family 条：`全部 44 / state 36 / craft 5 / structural 3`（默认「全部」，44 条全可见）；`matchClaim` 支持 `none` 全量。
4. 数据接线：claim 增加稳定属性 `data-claim-id`；`docHref` 指向 `../../documents/<slug>.md`；`evidenceHref` 指向仓库相对真实 evidence 文件；归档显示改为真实 doc 路径。
5. 卷宗语义：verdict / meaning / trust / provenance 改为真实支持等级、authority、证据条数，不再出现 legacy 桶文案。
6. 初始展开：进入页面即展开 44 个 claim（保证 44 条真实 claims 可见并可断言）；闭合簇从冻结样张的 4 个固定角度改为 30 个均布角度（否则 30 条闭合 claim 会重叠成 4 点，视觉上不可见）。
7. **五视图只读透镜**（新增，默认不启用）：`?view=constellation|task|evidence|time|responsibility`；仅重排 44 个真实节点并按真实字段分组（family / doc_kind / asserted_at / authority_class），不新增数据、不编造边。默认无参数时为冻结星座视觉。
8. 单条详情：`?claim=<claim-id>` 打开卷宗（截图使用 `h14.task.f10-website-progress-tree`）。

> 偏离说明：任务原文要求「只改 script src / 标题文案」。为满足「五视图截图」与「44 条真实 claims 可见」，本叶做了上述**加法式**数据/视图接线；冻结样张的 CSS 与默认视觉未被重写，默认视图仍是星座。此偏离在 §八显式登记。

---

## 四、截图（headless Edge，`--headless=new`，file://，无可见窗）

| # | 文件 | 视图 / query | 请求尺寸 | 实际 PNG | 字节 |
|---|---|---|---:|---|---:|
| 1 | `e/shots/01_constellation.png` | 默认星座 | 1440×900 | 1440×900 | 105,669 |
| 2 | `e/shots/02_task.png` | `?view=task` | 1440×900 | 1440×900 | 109,094 |
| 3 | `e/shots/03_evidence.png` | `?view=evidence` | 1440×900 | 1440×900 | 107,757 |
| 4 | `e/shots/04_time.png` | `?view=time` | 1440×900 | 1440×900 | 106,170 |
| 5 | `e/shots/05_responsibility.png` | `?view=responsibility` | 1440×900 | 1440×900 | 119,474 |
| 6 | `e/shots/06_detail.png` | `?claim=h14.task.f10-website-progress-tree` | 1440×900 | 1440×900 | 117,859 |
| 7 | `e/shots/07_narrow.png` | 窄屏默认 | 380×720 | 380×720 | 28,707 |

证据：`e/screenshots.json`（逐张 rc / 字节 / PNG 头尺寸）。视觉抽查：星座 30 黑点（已闭合）+ 13 琥珀点（未闭合）+ 1 灰点（不可判定）= 44；任务/证据/责任视图分组清晰；详情卷宗打开；窄屏响应式正常。

---

## 五、DOM 断言（器械自检 + 结果）

- 工具：`e/tools/dom_check.py`，headless Edge `--dump-dom`，`--virtual-time-budget=3000`，临时 `--user-data-dir`，`CREATE_NO_WINDOW`。
- DOM 证据：`e/evidence/dom_default.html`（150,177 bytes）。
- 结果文件：`e/dom_check.json` → `verdict = pass`。

| 断言 | 期望 | 实际 | 结果 |
|---|---|---|---|
| claim 锚点命中（`data-claim-id`） | 44 | **44** | ✅ |
| claim id 唯一 | 44 | **44** | ✅ |
| family state | 36 | **36** | ✅ |
| family craft | 5 | **5** | ✅ |
| family structural | 3 | **3** | ✅ |
| document 链接数（`.row-doc`） | ≥44 | **44** | ✅ |
| document 链接解析到真实 h14 文档 | 44 | **44**（0 bad） | ✅ |
| document slug 集合 == 44 篇 | 44 | **44/44** | ✅ |
| legacy id（`legacy.`） | 0 | **0** | ✅ |
| archive-86 / new standard v2 / f37/b7 可见文案 | 0 | **0** | ✅ |
| 可见文本出现 "86" | 否 | **否** | ✅ |

**器械自检**：claim 节点由页面脚本在渲染期创建；命中 44 且 `#clusterScene[data-cluster="f37/homura-s-gun"]` 成立，证明本次观测动作确实发生（非同源恒真判据）。若命中为 0，本工具会判 `observation-failure`，不报绿也不报产品红。

---

## 六、与 44 篇文档的一致性检查

- 工具：`e/tools/consistency_check.py` → `e/consistency_check.json`，`verdict = pass`。
- 逐条比较字段：`id` 集合、`subject`、`claim_type`、`status`、`authority.kind`、`asserted_at`、`generation`、`supersedes`、`body_hash`、`provenance`、`evidence(kind/ref/hash)`。
- 结果：**44/44 id 集合相等；0 mismatch；0 missing；0 extra**。
- 计数交叉校验：snapshot 自算 counts == classification totals（documents 44、closure 30、evidence 13、deferred 1、family 36/5/3、support 35/8/1）。

---

## 七、provenance / 产出哈希

- `snapshot.json` provenance：45 个输入（44 篇文档 + 1 份 classification）逐文件 SHA-256；`anchor_schema=anchor/v1`；`causal_edges=[]`。
- 关键产出：
  - `e/snapshot.json` — `sha256:632a8bbaa50f06aece289887baebeea368a65137e6bf8f23af09803e7ae3960b`
  - `e/hsg_snapshot.js` — `sha256:ccfa8a5fa42a39f14fbd2519880507f95abbd75ad9735305ae8715bc222b6ee3`
  - `e/sample/index.html` — `sha256:733464147537e9c92b425aaf17a7c52850d9f9558796db0566912886eea19119`
  - `e/dom_check.json` — `sha256:fccb38c89ac2d7c039b5257cb91924d1ee3471b366d691f93dc759409417a40d`
  - `e/consistency_check.json` — `sha256:2c23d474126d4d61d8ff987edae147f207d0e48952b7ee8f21e869009fd5405d`
- 全部工具：`e/tools/build_snapshot.py`、`build_sample.py`、`screenshot.py`、`dom_check.py`、`consistency_check.py`（可复跑）。

---

## 八、未闭合项 / 异常与偏离

1. **H-14f 人类审阅未发生**：本 lane 只交付机器可验快照与样张；人类视觉观感 / 价值裁决 / 最终签收不在本 lane，整体 H-14 未闭合。
2. **F37-UI 不在本 lane**：真实实践 UI 的正式接线、宿主集成与人类验收由 F37-UI lane 承担；本叶样张是冻结视觉基底上的可验证样张，不等同正式 UI 交付。
3. **样张加法式改动偏离**：为满足五视图截图与 44 claims 可见，新增只读视图透镜与初始展开；CSS 未改、默认视觉未重写，但严格意义上超出「只改 script src / 标题文案」的字面范围，已在此登记。
4. **时间视图只有单一分组**：44 篇文档的 `asserted_at` 全部为 `2026-11-01T19:20:00+08:00`（同批生成），因此时间视图是单一 `2026-11` 队列；这是真实数据事实，不是渲染缺陷。
5. **窄屏 family 条最右项被裁切**：380px 下冻结样张的 4 个 family 按钮 + 文案横向溢出（`overflow:hidden`），`structural` 计数在屏幕外但仍在 DOM 且断言通过；属冻结响应式布局的既有行为，未在本 lane 改 CSS。
6. **4 个 excluded_no_doc task 不在 44 篇内**：按 classification，48 个 task 中 4 个无文档被排除；本快照范围严格为 44 篇有文档 task。
7. **未做**：未启 dev / 未启 live / 未触共享核桥 / 未用 git / 未联网；所有命令 ≤5min，所有 spawn 无窗，Edge 全程 headless。
