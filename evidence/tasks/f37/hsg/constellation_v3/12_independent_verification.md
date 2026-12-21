# V3 三环样张 · 独立验证（12）

> **角色**：lelouch/Zero 权威支线下的独立验证叶（G0 已逐字召回；未兼任实现/主线程）。
> **日期**：2026-11-18
> **对象**：`modules/模块13_Homura-s-gun锚点契约/ui/` 的 V3 样张（8779 静态页 + `@eureka/hsg-ui` dist）。
> **写面**：本文件 + `12_independent_evidence/**`（只读截图/临时证据）；未改 UI/产品代码、`public/`、`.eureka/`、四锚、44 篇机械头、V2b、HsgEntry/Cherry。
> **纪律**：所有复跑经 F40 唯一入口；不启停 dev/核/桥；不手工写 `real_snapshot.json`；未把 BLOCKED 写成 PASS。

---

## 0. 结论（四值）

**PASS（页面级 + 组件级）**，但**不是全绿闭合**：

| 项 | 判定 |
|---|---|
| V3 页面 8 条用户反馈（三环/两态/过滤/去校验/卷宗/4 视图等） | **PASS**（独立探针 66/66，红先证 6/6） |
| HsgButton 组件（dist SSR） | **PASS**（组件测试 4/4；独立静态核对；dist 被 Cherry alias 消费） |
| HsgButton **真实 Cherry 宿主**观感/计算样式 | **UNDECIDABLE**（未在真实 bundler + React 19 双实例下渲染） |
| IDE 真机 `requestJump`（阅读卷宗后定位） | **UNDECIDABLE**（只观测到 postMessage + note 分支） |
| V2b / Homura 契约 | **未闭合**（未启动、未改动；见 §7） |

**是否建议人类试用**：**建议在 8779 试用页面级反馈（三环/两态/过滤/卷宗/4 视图）**；**不建议**把 8779 试用当作 HsgButton 与「阅读卷宗→IDE」的验收——这两项必须到 Cherry 真机点一次。V3 是 UI 样张，不构成 V2b 或产品化闭合。

> **第二轮更新（2026-11-18）**：§5-P1-1「预览静默跳行」已由实现叶修复；本叶独立复验 **PASS**（324→0、44/44 逐字相等、meta 精确、UI chrome 无禁用词），见 **§10**。HsgButton 真实宿主与 IDE live 仍为 **UNDECIDABLE**。
>
> **第三轮更新（2026-11-18 V3.1）**：IRPSG 人类投影 / Markdown 摘录 / 人类统计 / 去问号去授权 / HsgButton 中性化已复验，见 **§11**。页面与 dist 组件级 **PASS**；HsgButton 真实 Cherry 宿主与 IDE live 仍 **UNDECIDABLE**；V2b/Homura 仍未闭合。
>
> **第四轮更新（2026-11-19 P2 关系现算）**：统计/卷宗“关联”改为 `objectRelationStats(snapshot)` 同源现算；当前 0、fixture `depends_on` 1、两关系 2、零关系 0 均独立复验 PASS，见 **§12**。边界项（ghost 前缀、self-loop、文案）仍 P2。
>
> **第五轮更新（2026-11-19 关系边界终验）**：ghost/self-loop/跨 view dedupe/byType/0-1-2 文案/关键缺口现算已复验 **PASS**（§13）；F40 414 checks；残留仅 observability/探针覆盖等 P2。HsgButton 宿主/IDE live 仍 UNDECIDABLE，V2b 未闭合。
>
> **第六轮更新（2026-11-19 V3.2）**：10 条样例关系、11 条画布线、f37/f27/非端点高亮、四区文案、HsgButton 浅/深继承已复验，见 **§14**。功能 **PASS**；**首屏无可见“样例/待正式”标注 = P1**（统计/卷宗内有，但画布首屏可误读为真实）。HsgButton 真实宿主/IDE live UNDECIDABLE，V2b 未闭合。
>
> **第七轮更新（2026-11-19 V3.2 P1 终验）**：首屏 `#relationDemoBadge` + 画布「样例连线」提示 + demo 缺失分支已复验 **PASS**（§15）；三视口可见、文本/标题/颜色正确，demo 缺失 =「真实关系 0 · 暂无对象关系」、0 边、提示隐藏。P1 已闭合；残余仅 console 404/aria/低对比等 P2。HsgButton 宿主/IDE live 仍 UNDECIDABLE，V2b 未闭合。

---

## 1. 独立复跑（F40 唯一入口）

命令（每次均以 `test_reports/_harness/test_entry_adapter.py` 为唯一入口；证据落 `12_independent_evidence/`）：

| 用途 | 脚本 | 结果 | 实际墙 |
|---|---|---|---|
| 实现方 MDLT 探针复跑 | `constellation_v3/probe_v3.py` | **PASS**（343 checks / 0 failed） | adapter 32.964s；探针 32.2s |
| 独立页面探针（本叶新写） | `indep_probe_v3.py` | **PASS**（66 checks / 0 failed；6 红先证） | 14.613s |
| 独立嵌入宿主探针 | `indep_embedded_probe.py` | **PASS**（9 checks；1 红） | 4.717s |
| 独立刷新分支探针 | `indep_refresh_probe.py` | **PASS**（4 checks；1 红） | 2.114s |
| 独立 V1 回归探针 | `indep_regression_probe.py` | **PASS**（15 checks；2 红） | 4.152s |
| HsgButton dist 组件测试复跑 | `pnpm exec vitest run --config tests/vitest.v3.config.mjs` | **PASS**（4/4） | 2.113s |
| HsgEntry overlay ok→关闭复跑 | `pnpm exec vitest run react/src/__tests__/dom.ui.test.tsx` | **PASS**（24/24） | 4.208s |
| V2a 判别力复刻（只读静态 replica，8799） | `v2a_replica_probe.py` | **FAIL（预期）**：GREEN 在 V2a 上 7/10 为假 | 4.185s |

**资源/环境**：preflight avail 8.5 GB（≥6144）；无 BLOCKED；快照 `generated_at=2026-11-18T11:49:09Z`、sha256 `59872cbc…` 与实现方 preflight **逐字一致**；快照 mtime 19:49（V3 前），未被本验证或实现方刷新；未发 `/api/refresh` POST。

**代码级墙**：探针内 watchdog（整轮 ≤110s）、单步 30s、finally 关浏览器；F40 case 120s。V2a replica 的临时静态服务按记录 PID 精确关闭（未按名杀）。

---

## 2. 用户 8 条反馈逐项结果

> 证据：`indep_probe_result.json` / `embedded_result.json` / `refresh_result.json` / `regression_result.json` / `shots/`。

| # | 反馈 | 判定 | 独立实测 |
|---|---|---|---|
| 1 | 主视图/收纳态都回到三环 | **PASS** | `#map circle.ring`=3，r=`104/166/232`；`circle.core` r=36；44 点，点 r=3.2，组 32/11/1；`#trajectory`=0、`.traj-*`=0；环名=已闭合/未闭合/不可判定，中心「本批」；**收纳后 44 点仍可见**（opacity>0），清单 `display:none`、标签 0、辐条 0、焦点徽标 hidden，坐标逐字不变；收纳点开卷宗为 `absolute`（760 为 `fixed`）浮层 |
| 2 | 两态：收纳更干净、展开更丰富 | **PASS** | 默认 `expanded`；Esc 不折叠；空白点击 no-op（fold/filter/selection 均不变）；标签 1440=6/6、1024=4/4、760=0/0（≤预算）；展开恢复清单与标签 |
| 3 | 单一过滤，非匹配**灰显不消失** | **PASS** | `#app` 仅 1 个 `data-filter`；5 按钮恰 1 个 `aria-pressed=true`；未闭 11 match/33 dim/44 点/`display:none`=0、dim 星 computed opacity=0.18；现状 12/32；已闭 32/12；不可判 1/43；清单恒 44 行（11/33、12/32、32/12）；点灰显点开卷宗且 filter 保持 `open`；无 `#rosterFilters/[data-roster-mode]/#filterChip/[data-status-filter]` |
| 4 | 去校验（可见文本/统计/卷宗） | **PASS**（附 P2 覆盖缺口） | 默认屏、**卷宗打开态**、**统计打开态**、**帮助打开态** 均无禁用词（`证据/校验/oracle/audit/sha256/root/一致性/完整性/验证有效/验证可疑/S=/V=/I=/C=`，S= 等用词界正则避免误命中 `status=`）；统计恰 5 节（簇/授权/声明/文档类别/来源），无 `#statsTechnical/#provPanel`；卷宗无技术节点；44 篇预览均无禁用词。**但**实现方探针的禁用词只扫默认屏（卷宗/统计/帮助关闭），见 §5-P2 |
| 5 | 按钮：透明 icon + 数字、无灰底药丸、页面按钮 icon+文案、未接线 disabled | **PASS（组件级）/ 真实宿主 UNDECIDABLE** | dist 含 `data-hsg-count`/`data-hsg-tone`，无旧 `rgba(16,24,48,.72)`；SSR 组件测试 4/4：数字 12、四行 tooltip、transparent、无 999px 药丸、unreachable 无数字；`/api/summary` 实测 `open=11,unknown=1`→待看 12；页面主操作（更新/统计/收纳）均 icon+文案，help/exit 按设计 §7.2 为 icon-only + `aria-label`；live 分支 idle/可点、404 分支 disabled+`aria-disabled`+可见「更新未接线：需 serve.py」且点击 0 POST；HsgEntry 无 `data-hsg-bar`/`新窗口`/`window.open`；Cherry `electron.vite.config.ts` alias → `ui/dist/index.js`，`hsgHost.ts` 只 import `@eureka/hsg-ui`。**真实 Cherry 渲染未观测**（见 §6） |
| 6 | 阅读卷宗：不复制路径；standalone disabled；嵌入发消息并收起 UI | **PASS（页面/宿主协议侧）** | standalone：`#dosDocLink` 是 `BUTTON`、`disabled=true`、note「需在 Cherry IDE 中打开；当前为独立页面」；点击 clipboard 0、`window.open` 0、postMessage 0、新页 0、页面不跳转；源码 `document` 分支只走 `requestOpenDocument`，`copy-path` 仅为次要按钮；嵌入 mock：点击**恰 1 次** `hsg:open-document`（path 以 `.md` 结尾、anchor_id 非空），ok→note「已交给 IDE」、fail→「IDE 未能定位，页面已保留」且 iframe 保留；ok→宿主卸载 overlay 由 `dom.ui.test.tsx` 24/24 复跑覆盖（HsgEntry 侧，非真实 Cherry） |
| 7 | 卷宗密度：必要信息 + 18 行原文预览 + 来源折叠 | **PASS**（附 P1 保真风险） | 名称/状态/1 行判断/所属/授权/文档/动作齐备；`#dosPreviewBody` 18 行非空；5 篇抽查（open/unknown/closed/craft/converge-s3a）均 18 行；`converge-s3a` 首行「## 一、本文件是什么（性质与边界）」，非 blockquote；来源默认 0 行、展开才出行、无 hash；无 `#dosTechnical/#dosStatus/#dosMeaning/#dosArchived`；预览 404 时保留必填字段（此分支由实现方探针覆盖，本叶未独立复跑）。**但预览会静默跳过含技术词的行**（见 §5-P1-1） |
| 8 | 4 视图（无时间/任务/证据/责任） | **PASS** | tab 键 = global/state/craft/other，计数 44/36/5/3；无 time/task/evidence/responsibility；切 state/craft/other 后 filter=`open` 保持、点数 36/5/3；选中不在新视图→卷宗关闭、fold 仍 expanded；`other+open` 0 match 时仍列 3 行全 dim、note「全部灰显」 |

---

## 3. 与实现方 REPORT 的差异

1. **红先证的“旧版判别力”不足**（REPORT §4 称 10 条“RED 均成立”；这是**对当前 V3 的反事实断言成立**，不等于能在 V2a 上红）。
   我用只读 V2a replica（`constellation_v3/rollback/20261118_pre_v3/` + 当前快照，8799 临时静态服务；证据 `v2a_replica_result.json`）实测：
   - **4/10 的 RED 若在 V2a 上运行不会抛 `AssertionError`**：R1（V2a `#trajectory`=1）、R7（V2a 无 `#dosPreviewBody`，文本本来为空）、R8（V2a 阅读卷宗**确实复制路径**，clip=1）、R9（V2a 404 时按钮仍 enabled）。
   - 其余 6 条会在 V2a 上抛，但其中 R3/R4/R5/R6 的断言与 V2a 实际失败形态**不一致**：V2a 收纳是 44 个 claim 但 `opacity:0`（不是 claims=0）；过滤是 `.filtered-out{display:none}`（不是 DOM 只有 11 个）；双语义是 roster-mode + status 两套（不是“2 个 aria-pressed”本身）；校验词在**卷宗/统计面板**（默认 body 不含）。
   ⇒ 结论：10 条是**当前构建上的非恒真反事实**（符合 §4.13 字面），**不是 V2a 回归判别器**。GREEN 侧才是判别器：V2a replica 上 GREEN 有 7/10 为假（G4/G6 为测量口径假象，G10 V2a 本就无 blank target）。
2. **实现方探针的禁用词覆盖窄于用户口径**：`check_forbidden` 只扫默认屏 `document.body.innerText`（此前卷宗已关闭、统计/帮助未打开），而 V2a 的「校验/交叉校验/完整性」正出现在**统计与卷宗**（V2a replica：stats 6 节，含「验证/校验」；dossier 含「完整性」）。V3 实际已修好（我的独立面板扫描 PASS），但探针本身不能防止这三处回归。
3. **REPORT 的“跳过机械行”低估了规模**：实现方称预览跳过 `anchor-header/body_hash/sha256/evidence/…` 机械行；实测（`preview_skip_audit.log`）44/44 篇都存在跳过，18 行窗口内共跳过 **324 行**（平均 7.4 行/篇），其中包括**正文标题**（如 `## …证据…`）与 `asserted_status` 说明；`#dosPreviewMeta` 显示的行号区间仍把被跳过行算在区间内。REPORT 未量化，也未提“无省略标记”。
4. **HsgButton 与 IDE live 的边界 REPORT 已如实披露**；本验证确认其为 **UNDECIDABLE**，不能算 PASS 覆盖。
5. REPORT 的 F40 数字（343 checks / 32.2s / 1 PASS）与我的复跑（343 / 32.2s / PASS）一致；`redfirst.json` 的 16 条记录是 10 个唯一用例在多次阶段追加，非 16 个独立用例。

---

## 4. 假绿 / 未发生观测检查

- **未发现“自己写 DOM 自己测”**：`probe_v3.py` 只读页面，不改 DOM/localStorage；计数 oracle 由快照独立现算（`load_expected`），不是读页面自报值。
- **部分判据依赖页面 `data-*`，但均有独立交叉**：`data-emphasis` 之外还查 `getComputedStyle().display`；我的独立探针进一步查 `opacity=0.18`（不只看 `data-emphasis`）。
- **器械自检**：`#map`=1、`#ringLayer`=1、44 点、`data-load-state=ready`、`timeOrigin>0`、`bodyLen>200`、`#overview`=1；三视口均成立。
- **“折叠隐藏点 no-op”的口径**：V3 收纳态**不隐藏点**（44 点全可见），因此该 V1 回归项在 V3 没有对应对象；等价回归按「收纳态空白点击 no-op」+「收纳态点仍可开卷宗」判，均 PASS。标签中心 vs 其它 claim 的 16px 圆在三视口均为 0 覆盖；点击空白不改 fold/filter/selection；焦点徽标选中后可见（main probe），其与 16px 圆的重合本叶未独立复测（V1 报告为 0/0/0）。
- **未发生观测（必须标 UNDECIDABLE）**：
  1. HsgButton 在真实 Cherry 中的计算样式/双 React 实例（只到 dist SSR + alias 静态）。
  2. IDE 真机 `requestJump`（只到 postMessage 与 note；宿主 `ok` 后的 overlay 卸载是 HsgEntry 单测，不是真实 Cherry）。
  3. 8779 页面在 `file://`/打包形态下的预览（只测 http 8779）。

---

## 5. 残余风险

### P0

无。

### P1

1. **预览静默跳行，破坏“原文 18 行”的连续性**（**第二轮已修复并复验 PASS，见 §10**）：44/44 篇、18 行窗口内共跳过 324 行（平均 7.4），含正文标题/技术说明；UI 无“…已省略 N 行…”标记，`dosPreviewMeta` 的行号区间包含被跳行。建议二选一：①按字面连续 18 行（正文技术词是内容，不是 UI 校验语义）；②保留跳过但在预览中插入显式省略标记，并在 meta 标“已折叠 N 行”。需人类裁决，不宜静默。
2. **HsgButton 真实宿主未体检**：用户反馈 #5 是观感项；alias/SSR/组件测试只能证明“产物与静态样式”，不能证明 Cherry 内透明底/数字/四行 tooltip 的实际观感。必须人类在 Cherry 点一次。
3. **IDE live 跳转 UNDECIDABLE**：`requestJump` 成败、焦点落点、真机路径解析未观测。

### P2

1. 红先证不是 V2a 判别器（4/10 在 V2a 不抛；6/10 抛但机理不符）；建议补“旧版 GREEN 必红”或 mutation 证据。
2. `probe_v3` 禁用词只扫默认屏；建议把卷宗/统计/帮助打开态纳入同一词表扫描（V3 当前实测通过）。
3. 预览 meta 行号含被跳过行，读起来像连续区间。
4. V2a replica 的 G4 因 V2a 过滤值是中文枚举、且点击未改变 `statusFilter`，未能运行时复现“display:none”；该点仅由 V2a 源码（`.claim.filtered-out{display:none}`、`node.classList.toggle("filtered-out", !ok)`）证明。
5. 启动探测把 `GET /api/refresh` 的 200（历史 job）视为 idle；若历史 job 为 failed，按钮仍可点。影响低（点击走单飞 POST），但提示语不反映历史失败。
6. 760 全屏卷宗遮挡画布焦点徽标（V1 既有 P2；卷宗标题是同一身份，符合允许的降级）。

---

## 6. 建议

- **建议人类在 8779 试用**：三环主视图、收纳/展开、单过滤灰显、卷宗密度、4 视图、按钮未接线提示。页面级 8 条已可机判 PASS。
- **不要用 8779 试用替代**：HsgButton 真实 Cherry 观感、阅读卷宗→IDE 真机跳转。这两项必须到 Cherry 真机各点一次，之后再决定是否闭合。
- 试用时请重点看：**预览是否有“跳行/断章”感**（P1-1）；若有，先定“连续原文”还是“折叠技术行”的产品口径，再改实现与探针。

---

## 7. V2b / Homura 契约状态（明确未闭合）

- **V2b 未启动、未改动**：44 篇 h14 文档 mtime 全部 ≤ 2026-11-16（今日 0 篇改动）；无 `anchor-header/v2`；`sources/evidence` 双读仍在 `real_model.js`（hash 与 V3 前备份一致）。`claim_type=evidence→support`、schema/validator/extractor 双版本、oracle 重钉均未做。
- **host 协议仍未落公共契约**：`public/schema/**` 无 `hsg` / `open-document` / `openDocument`（仅 ide_panel 的既有 `host_protocol.schema.json`，与 hsg 无关）；hsg 协议仍只在模块内（G-B 债）。
- **Homura 头部重设计（`11_homura_header_redesign.md`）是提案**：含元渲染纪律、VSCI 判读、机械头 vNext、关系字段与 prompt 改写，未实现、未落 schema、未改 44 篇文档；本 V3 未触碰 Homura prompt。
- 因此：**V3 完成 ≠ V2b 完成 ≠ Homura 契约闭合 ≠ 产品化完成**。

---

## 8. 交接（三段）

- **(1) 工程过程**：读 09/10/11、REPORT、probe_v3、V1/V2a 回滚；F40 复跑实现方探针 → 自写独立页面探针（66 checks）→ 独立嵌入/刷新/回归探针 → HsgButton dist 组件与 dom.ui 复跑 → V2a replica 判别力实测 → 面板/预览词表审计 → 快照/V2b/alias 静态核对。
- **(2) 交接状态**：页面与组件级 **PASS**；HsgButton 真实宿主、IDE live = **UNDECIDABLE**；V2b/Homura 契约 **未闭合**；未开人类签收。
- **(3) 最终结果**：见 §1 证据与 §2 表；无 FAIL/BLOCKED/P0；P1 三项（预览保真、HsgButton 真机、IDE 跳转）需人类决策/真机点验。

---

## 9. 证据索引

| 路径 | 内容 |
|---|---|
| `12_independent_evidence/indep_probe_result.json` | 独立页面探针 66 checks + 6 红先证 + metrics |
| `12_independent_evidence/embedded_result.json` | 嵌入 mock：1 次 `hsg:open-document`、ok/fail note、fail 保留 iframe |
| `12_independent_evidence/refresh_result.json` | live idle 可点；404 disabled + 可见原因；0 POST |
| `12_independent_evidence/regression_result.json` | 三视口标签预算/16px 不相交/空白 no-op/无横滚 |
| `12_independent_evidence/v2a_replica_result.json` | V2a 上 GREEN/RED 判别力（含 4/10 RED 不抛） |
| `12_independent_evidence/v2a_panels_result.json` | V2a 统计 6 节（验证/校验）、卷宗「完整性」 |
| `12_independent_evidence/logs/*.json` | 各次 F40 adapter summary（PASS/墙值/资源） |
| `12_independent_evidence/logs/preview_skip_audit.log` | 44 篇预览共跳过 324 行、平均 7.4 行/篇 |
| `12_independent_evidence/logs/preview_token_audit.log` | 44 篇预览无真实 `S=/V=/I=/C=` 与禁用词 |
| `12_independent_evidence/shots/` | 1440 默认/收纳/卷宗/统计、1024、760 截图 |
| `12_independent_evidence/*_probe.py` | 本叶探针源码（可复算） |

---

## 10. 预览修复后复验（第二轮，2026-11-18）

> **对象**：实现叶声称“机械头后连续 18 行、旧 324 行静默 skip → 0、meta 真实连续、44/44 与磁盘逐字相等、F40 356 checks/12 唯一红 PASS”。本段只采信独立复跑与磁盘复算，不采信自报。
> **写面**：本节 + `12_independent_evidence/preview_reverify/**`；未改 UI 代码。

### 10.1 四值结论

**PASS**（预览 P1 修复本身）；无 FAIL / BLOCKED / P0。HsgButton 真实宿主与 IDE live 仍为 **UNDECIDABLE**（不因本节变化）。V2b / Homura 契约仍未闭合（§10.7）。

### 10.2 F40 复跑

| 项 | 命令/结果 |
|---|---|
| 实现方探针 | `probe_v3.py` 经 F40；**PASS**，**356 checks / 0 failed**；探针 36.6s，adapter 37.22s；`redfirst` 18 条记录 / **12 个唯一用例** / 0 失败；`preview_audit` = `docs 44 / failed 0 / missing_rows 0`，starts `[60,65]`，s3a `60–77 / 143` |
| 独立复验探针 | 本叶新写 `preview_reverify_probe.py`，经 F40；**PASS**，**21 checks / 0 failed**，11.8s；3 条反事实红先证（UI=磁盘、meta 连续、旧 skip 仍活跃）全部 `AssertionError` |
| 磁盘旧管线复算 | `disk_skip_audit.py`：旧管线 44 篇 18 行窗口共跳过 **324** 行（avg 7.36，与实现方/上一轮一致）；新管线按物理行切片，skip=0 |
| 环境 | avail 13.5 GB；快照 sha `59872cbc…`、mtime `19:49:09` 未变；未发 `/api/refresh` POST；未手工写 `real_snapshot.json` |

**证据**：`12_independent_evidence/preview_reverify/{preview_reverify_result.json, adapter_probe_summary.json, adapter_indep_summary.json, disk_skip_audit.log}`。

### 10.3 连续预览逐项结果（44/44 + 8 篇明列）

独立算法（与实现契约同义但本叶自写）：只剥 `# 标题`（若首行）+ 顶部唯一 `anchor-header` 围栏（围栏前只允许空行），随后只跳空行；预览 = `lines[start:start+18]` 的**连续物理行**（空行保留）。

- **44/44 逐字相等**：每篇 `#dosPreviewBody.textContent` 与磁盘 `lines[start:start+18]` 的 `"\n".join` **完全相同**；UI 行数恒 18；44 篇总物理行 792、非空 572。
- **meta 精确**：每篇 `第 start+1–start+len / 共 total` 与磁盘一致；`Y-X+1 = 18`（末页除外）。
- **旧 skip 已归零**：旧管线跳过的 **324** 行中，有 **179** 行落在新的 18 行物理窗口内，现已全部出现在 UI；其余 145 行位于首个 18 行窗口之后——新管线在 72 行预览上限内按物理行连续推进、不做按词跳过（超出 72 行需在 IDE 阅读）。
- **无“跳过/折叠”伪标记**：默认屏、统计、帮助、卷宗 chrome 均无 `已跳过/已折叠/省略 N 行/skip N` 文案。

| 抽查篇（8+） | 状态/族 | meta（UI=磁盘） | 行数 |
|---|---|---|---|
| `converge-s3a-runtime` | closed / state | `60–77 / 共 143` | 18 |
| `f25-eureka-planning-system` | **open** / state | `60–77 / 共 149` | 18 |
| `f24-beta-final-freeze` | **unknown** / state | `60–77 / 共 139` | 18 |
| `f16-human-viewpoint-livetest` | closed / **craft** | `60–77 / 共 144` | 18 |
| `f12-anchor-system` | closed / **other(structural)** | `65–82 / 共 147` | 18 |
| `f13-infra-sweep` | closed / state | `60–77 / 共 144` | 18 |
| `f14-session-abstraction` | closed / state | `65–82 / 共 150` | 18 |
| `f10-website-progress-tree` | closed / state | `60–77 / 共 143` | 18 |

- **正文标题按物理位置出现**：`converge-s3a` 的 `## 一、本文件是什么（性质与边界）` 在预览 **0-based index 9 / 物理第 10 行**（chunk 第 10 行）。
- **blockquote / 元数据 bullet 保留**：s3a 预览首行是 `> **状态锚点 / 已闭合状态** … claim_type=closure … status=closed`，随后是 `>` 续行与 `task 标题/来源目录/映射来源/生成器` 四条 bullet；均按物理行出现，未被跳过。
- **“再读 18 行”**：s3a 追加后 UI 与磁盘 `lines[start:start+36]` 逐字相等，meta `60–95 / 共 143`（36 行连续）——独立 PASS。

### 10.4 UI chrome 去校验（预览正文除外）

| 区域 | 禁用词命中 |
|---|---|
| 默认屏 | **0** |
| 统计打开态 | **0** |
| 帮助打开态 | **0** |
| 卷宗 chrome（删去 `#dosPreviewBody` / `#dosSources` 的 clone） | **0** |

- **正文预览中的 `证据/校验/sha256/claim_type/status=…` 是原文内容**：44/44 篇预览均含至少一个词表词（主要来自状态 blockquote 与 `asserted_status` 说明），UI 未做任何替换/省略；按要求视为**内容**，不判 UI 语义违规。
- 残余观感风险（P2）：预览前 10 行被“状态 blockquote + 4 条元数据 bullet”占据，正文从第 10 行才开始；这是“用户原话优先（连续物理行）”的必然结果，但人类试用可能仍觉得像重复机械头。

### 10.5 回归

- 三环 `r=104/166/232`、`#trajectory=0`、44 点；未闭过滤 `11 match / 33 dim / 44 点 / display:none=0 / dim opacity=0.18`；4 视图 `global/state/craft/other`；`#map [tabindex=0]=1`；console/pageerror=0。
- standalone `#dosDocLink` disabled、文案「阅读卷宗」；点击 0 clipboard / 0 `window.open` / 0 postMessage / 0 新页 / 卷宗不关闭；`a[target=_blank]=0`。
- 空白点击 no-op / 折叠隐藏点口径 / 热区：沿用第一轮同代码独立证据（本轮仅改预览函数，事件代码未改）。
- **V2b 未被动过**：44 篇 h14 文档今日 0 篇改动（mtime 仍 ≤ 2026-11-16）；快照 sha/mtime 未变；`real_model.js` / `HsgEntry.tsx` mtime 仍为 18:28 / 18:58（早于本轮）；无 `anchor-header/v2`。

### 10.6 与实现方 REPORT 的差异 / 证据卫生

1. **REPORT 的“converge-s3a 第 9 行 = ## 一…”是 0-based 说法**：按 1-based 物理行号它是**第 10 行**（0-based 9）。内容与物理位置正确，属**报告措辞歧义（P2）**，不是产品缺陷。
2. **F40 时间有正常波动**：REPORT 34.8s / wall 35.53s；本叶复跑 36.6s / wall 37.22s，均 PASS，未超墙。
3. **证据卫生（需披露）**：本轮 F40 复跑未加 `--out/--screens`，探针按默认路径覆盖了 `constellation_v3/result.json`、`redfirst.json` 与 `screens/*.png`（同一脚本、同为 PASS 356；`elapsed` 变为本次 36.6s）。**未改 UI/产品代码**，但实现方原时间戳证据已被本次复跑覆盖；后续复跑应显式指向临时目录。
4. 上一轮的 **P2 红先证非 V2a 判别器**、**HsgButton 真实宿主 / IDE live UNDECIDABLE** 仍成立，不因预览修复改变。

### 10.7 V2b / Homura 契约（明确未闭合）

- V2b 未启动：机械头仍 v1；无 `anchor-header/v2`、无 `sources` 迁移、无 44 篇重写、无 oracle 重钉。
- host 协议仍未落 `public/schema/`（`public/schema/**` 无 hsg / open-document）。
- `11_homura_header_redesign.md` 仍是设计/提案，未实现、未改 Homura prompt。
- **预览修复 PASS ≠ V2b 完成 ≠ Homura 契约闭合 ≠ 产品化完成**。

### 10.8 残余与建议

- **P0**：无。
- **P1**：无（原 P1-1 已修复并复验 PASS）。
- **P2**：
  1. 预览前 10 行是 blockquote + 元数据 bullet，正文起点靠后——忠实但密度观感需人类裁决；另 meta 文案「机械头后」按实现口径只含 `# 标题` + `anchor-header` 围栏，不含紧随其后的 blockquote/元数据，若人类把后者也视为机械头，文案会显得不够精确。
  2. 44/44 预览显示 `证据/校验/claim_type/status=` 等词（原文内容）；UI chrome 干净，但可能被误读为“校验回来了”。
  3. REPORT “第 9 行”措辞应按 0-based 注明，或改为“物理第 10 行”。
  4. 本轮复跑覆盖了实现方 `result.json/redfirst.json/screens`（同 PASS，已披露）。
  5. 预览到 72 行上限时“再读 18 行”直接隐藏，未显示设计 §8.3 期望的“预览到此为止，完整阅读见 IDE”提示（非 skip，属提示缺失 P2）。
- **建议人类在 8779 试用**：页面级 8 条与新的连续预览可试用；重点看预览前 10 行的密度是否可接受。HsgButton 真机观感与“阅读卷宗→IDE”仍需到 Cherry 各点一次，不能用 8779 替代。

---

## 11. V3.1 复验（IRPSG / Markdown / 统计 / 入口收敛，2026-11-18 第三轮）

> **对象**：实现叶 `13_v31_report.md` 声称的 V3.1：IRPSG 五区、真实关联 0、Markdown 摘录、去行号 meta、人类统计、删问号/帮助、HsgButton 中性化、F40 403 PASS、dist 重建。本段只采信独立复跑与独立数据推导。
> **写面**：本节 + `12_independent_evidence/v31/**`；未改 UI。

### 11.1 四值结论

**PASS（页面级 + dist 组件级）**；无 FAIL / BLOCKED / P0。HsgButton 真实 Cherry 宿主观感与 IDE live 仍 **UNDECIDABLE**（不因本节变化）；V2b / Homura 契约仍未闭合（§11.8）。**未发现 P1**。

### 11.2 F40 / 复跑

| 项 | 结果 |
|---|---|
| 实现方 `probe_v3.py`（第 1 次本叶复跑） | **FAIL（测试装置 flake，不判产品）**：398 checks 后 `probe.exception`，`#hsg-frame` iframe `#app[data-load-state=ready]` 10s 超时；wall 46.672s。同 URL 独立诊断 6s 内 ready（`embedded_diag`），判定为 iframe 加载时序 flake |
| 实现方 `probe_v3.py`（第 2 次复跑） | **PASS**：**403 checks / 0 failed**；探针 38.5s，adapter 39.34s；`redfirst` 18 条记录 / 12 唯一 / 0 失败；`preview_audit` 44/0/0，starts `[60,65]` |
| 本叶独立探针 | **PASS**：**94 checks / 0 failed**，8.6s；4 条反事实红先证（关系真值、XSS 执行、无行号 meta、帮助已删）成立 |
| HsgButton dist 组件 | **PASS**：4/4（transparent、count 12、无 tone、无橙、无药丸、四行 tooltip） |
| 环境 | 快照 sha `59872cbc…`、mtime `19:49:09` 未变；未发 `/api/refresh` POST；未手工写快照；无 BLOCKED |

**证据**：`12_independent_evidence/v31/{probe_result_pass.json, probe_result_flake_fail.json, v31_indep_result.json, adapter_*_summary.json, shots/}`。

### 11.3 用户第 3–9 点逐项

| # | 项 | 判定 | 独立结果 |
|---|---|---|---|
| 3 | 卷宗 Markdown 摘录 | **PASS** | `#dosPreviewBody` = **DIV**；输入 18 行连续（8 篇 start/end/lines 全部等于磁盘切片）；含真实 `H2/UL/BLOCKQUOTE/CODE`；s3a 再读 54 行出现 `PRE/CODE`；`#dosPreviewMeta`=0；无“机械头后 · 第 X–Y 行”；无 `##`/`**` 原始标记 |
| 4 | IRPSG 五区、无授权、关联真实 0 | **PASS**（附 P2 口径） | 顺序 `身份/关联/进展/声明/依据`；身份=`subject.id`+状态锚点；关联=`0 条对象关系（本批尚未记录）`，独立推导全 5 个 view 的 anchor↔anchor 非结构边 = 0；进展=状态 pill+一行判断；声明=`claim_type` 人类标签（evidence→支撑声明）；依据=来源 N/文档/阅读与复制；五区/chrome 无 `授权`/`Authority`/IRPSG 字样；无旧技术字段。**但**预览正文（原文内容）含 `authority` 等词，见 §11.7 P2 |
| 5 | 统计人类全貌 | **PASS**（附 P2） | 五区 `项目进展/项目结构/关联/来源/关键缺口`；独立现算：`44 总 · 32 完成 · 11 未完成 · 1 待定 · 12 待看` / `36 状态锚点 · 5 工艺锚点 · 3 其他锚点 · 2 任务族` / `引用 184 条 · 55 个不同来源` / `1（支撑组）`；无 `授权/校验/oracle/audit/sha256/root/Authority`；非内部账本换标题。**关联行是硬编码常量**（见 P2） |
| 6 | 删问号/帮助、解释改 hover | **PASS** | `#helpBtn`/`#help`/`.help-card`=0；无“说明与边界”文本；5 个 filter 按钮 title 齐全；fold/stats/refresh/other/阅读卷宗 title/aria 齐全 |
| 7 | HsgButton 中性 icon+count | **PASS（dist/组件）/ 真实宿主 UNDECIDABLE** | HsgButton 源码与 SSR CSS 无 `data-hsg-tone`、无旧药丸 `rgba(16,24,48,.72)`、无 `#fbbf24`/橙；color=`#e6ecff`；transparent；count=12；四行 tooltip；unreachable 无 count；dist 整体无 `data-hsg-tone`（其他组件仍可含 warn 色，不属 HsgButton）。真实 Cherry 计算样式未观测 |
| 8 | 刷新/阅读卷宗按钮 | **PASS（页面/协议侧）** | 刷新是真 `<button>`、aria-label「锚点轨迹更新」、404 disabled+可见原因、运行中 disabled；standalone `#dosDocLink` disabled + title/aria，可见句「需在 Cherry IDE…」**已无**、note 隐藏；点击 0 clipboard / 0 新窗 / 0 postMessage / 0 新页；embedded 发 1 次 `hsg:open-document`；IDE live **UNDECIDABLE** |
| 9 | V3 回归 | **PASS** | 三环 r=104/166/232、44 点、`#trajectory`=0；未闭 11/33、dim opacity=0.18；4 视图；空白点击/收纳空白点击 no-op；`#map [tabindex=0]`=1；标签≤预算；1440/1024/760 无横向滚动；console/pageerror=0 |

### 11.4 IRPSG 是否实质投影

**是实质投影，不是五个 h3 + 旧字段换皮**：

- **身份**：`dosIdentityId` = 快照 `subject.id`；`dosIdentityView` = family 人类标签（状态/工艺/其他锚点）。
- **关联**：`objectRelationCount` 读 `claim.raw.relations`（本批 44 个 member 均无 `relations`）；独立扫描 `views.*.edges`：`part_of`（簇归属）、`evidences`（来源）、`at_time`、`owned_by`、`refines`（cluster→scope）均非 anchor↔anchor 对象关系；**anchor↔anchor 非结构边 = 0**。dossier 文案未用簇归属/来源冒充。**结论：0 是真实对象关系，不是换皮。**
- **进展**：状态 pill（未闭合）+ `verdictText`（“未闭合：不能当作已完成。”）。
- **声明**：`claimTypeLabel(claim.claim_type)` + “声明”；evidence→“支撑声明”，不显示原始 `evidence`。
- **依据**：`sourcesOf(member)` 数量 + `document_ref` basename + 阅读/复制动作 + 来源折叠；无 hash/授权/S/V/I/C。
- 五区均为 `<section data-irpsg=...>`，非纯 h3；无 `#dosTechnical/#dosStatus/#dosMeaning/#dosArchived/#dosCluster/#dosAuthority`。

**P2 口径**：统计“关联”行是硬编码字符串 `0 条对象关系（当前只有簇归属，不画假线）`，不是从快照/关系图现算；当前值正确，但未来关系数据变化不会自动更新。dossier 侧则通过 `member.relations` 读真实字段（当前缺失→0）。

### 11.5 Markdown 渲染与安全

- **容器/输入**：`#dosPreviewBody` 是 `DIV`；`data-preview-lines=18`，8 篇抽查（s3a、f25/open、f24/unknown、f16/craft、f12/other、s45-render、s45-unified、f10）的 `start/end` 与磁盘切片逐字一致；渲染可见文本（去空白）与源 18 行 Markdown 去标记文本一致。
- **真实元素**：首屏含 `H2`（2）、`BLOCKQUOTE`（1）、`UL`（2）、inline `CODE`；s3a 再读 54 行出现 `PRE`（1）+ `CODE`（51），`end=113`。
- **去 meta**：`#dosPreviewMeta`=0；卷宗可见文本无“机械头后 · 第 X–Y 行 / 共 Z 行”；`##`/`**` 不以原始标记出现。
- **XSS fixture（独立）**：`<script>window.__xss=1</script>` 仅作为文本（`window.__xss` 未定义）；`<img onerror=...>` 不生成 `IMG`；`javascript:`/`data:` 链接不生成 `A`（`a[href^=javascript|data]`=0）；raw `<a href=javascript>` 被转义；唯一安全链接 `https://example.com` 无 `target`、`rel="noopener noreferrer"`；子标签 ⊆ `P/UL/OL/LI/BLOCKQUOTE/H1-6/PRE/CODE/STRONG/EM/A/BR/HR`。
- **边界**：表格/嵌套列表/图片/脚注未支持（18 行窗口的表格行按段落 `<br>` 渲染）；72 行上限隐藏“再读”但无“完整阅读见 IDE”提示（P2）。

### 11.6 统计是否人类视角

- 五区值全部与独立现算一致（progress/structure/sources/critical）；无 `授权/校验/oracle/audit/sha256/root/Authority`。
- 统计不是内部账本：没有 S/V/I/C、hash、root、oracle 状态；数字是人类可读的总数/分类/来源/关键缺口。
- 唯一非现算项：**关联行硬编码 0**（P2）；当前快照确实 0（独立 5 view 扫描 anchor↔anchor=0），所以当前不产生错误数字。

### 11.7 残余风险

**假绿检查**：未发现“自己写 DOM 自己测”或只查 `data-*` 的假绿——本叶独立探针从磁盘复算 18 行切片/关系图/统计值，并检查真实 DOM 结构、computed opacity/display、XSS 节点；但实现方 `probe_v3` 的 IRPSG/统计“关联”断言是常量字符串，属覆盖缺口（P2-4），不是当前产品错误。

- **P0**：无。
- **P1**：**无**（IRPSG 非换皮、Markdown 安全、统计值正确、帮助/入口已收敛）。
- **P2**：
  1. **统计“关联”硬编码**：`0 条对象关系…` 不随快照关系图变化；若后续引入 anchor↔anchor 关系，统计会与 dossier 不一致。建议改为从同一关系图现算，或在文案明确“当前模型无关系字段”。
  2. **预览正文含 `authority`/`证据`/`校验` 等原文词**：五区 chrome 干净；这些词来自文档正文（本文 f25 预览含 `authority`），属内容不是 UI 语义；若人类要求“整个卷宗无 Authority”，需先定义是否允许过滤正文（会与连续原文冲突）。
  3. **F40 首次 iframe flake**：`#hsg-frame` ready 10s 超时（第 2 次 PASS；诊断 6s ready）。建议 embedded wait 放宽或加重试；不判产品 FAIL。
  4. **`probe_v3` 覆盖缺口**：IRPSG 关联/统计关联断言的是常量字符串，不验证数据推导；`dossier_no_authority_word` 只查中文；stats 词表只查“授权/校验”；XSS fixture 未含 `<img onerror>`/`data:`（本叶独立补测均 PASS）。建议把这些补进探针，防未来回归。
  5. **预览密度**：18 行窗口前 10 行仍是状态 blockquote + 4 条元数据 bullet，正文从第 10 行开始；忠实但人类可能仍觉得像机械头。
  6. **Markdown 覆盖边界**：表格/嵌套列表/图片/脚注未做；72 行上限无“完整阅读见 IDE”提示。
- **HsgButton 真实 Cherry 宿主 / IDE live**：**UNDECIDABLE**，见 §11.3 #7/#8；不因 V3.1 段改为 PASS。

### 11.8 V2b / Homura（明确未闭合）

- h14 44 篇今日 **0 改动**；无 `anchor-header/v2`；快照 sha/mtime 未变。
- `real_model.js`、`HsgEntry.tsx` hash 与 `rollback/20261118_pre_v31/baseline.sha256` **逐字一致**；V2b 未动。
- `public/schema/**` 无 hsg host / `open-document` 契约；host 协议仍只在模块内（G-B 债）。
- `11_homura_header_redesign.md` 仍是设计/提案；Homura prompt 未改。
- **V3.1 PASS ≠ V2b 完成 ≠ Homura 契约闭合 ≠ 产品化完成**。

### 11.9 建议

- **建议人类在 8779 试用**：IRPSG 五区、Markdown 摘录、人类统计、去问号/帮助、单过滤/三环回归。重点看：①预览前 10 行密度；②正文中的 `authority/证据/校验` 词是否可接受；③统计“关联 0”是否符合人类预期。
- **不能用 8779 替代**：HsgButton 真实 Cherry 观感、阅读卷宗→IDE 真机跳转；这两项仍需 Cherry 各点一次。
- 修复/调优优先级：P2-1（统计关联现算）> P2-4（探针覆盖）> P2-3（embedded flake）；均为非阻断。

---

## 12. P2 关系现算复验（2026-11-19 第四轮）

> **对象**：实现叶声称新增 `objectRelationStats(snapshot)`：排除 `part_of/at_time/owned_by/evidences/shares_source`，仅 anchor↔anchor 计；当前 0，fixture `depends_on` 1；统计与卷宗同源；F40 408 checks/14 唯一红 PASS。本段只采信独立纯函数与只读页面复跑。
> **写面**：本节 + `12_independent_evidence/rel/**`；未改 UI。

### 12.1 四值结论

**PASS**（P2 修复本身）；无 FAIL / BLOCKED / P0 / P1。HsgButton 真实 Cherry 宿主与 IDE live 仍 **UNDECIDABLE**；V2b / Homura 仍未闭合（§12.5）。边界项（ghost 前缀、self-loop、文案）见 §12.4 P2。

### 12.2 F40 / 独立复跑

| 项 | 结果 |
|---|---|
| 实现方 `probe_v3.py` | **PASS**：**408 checks / 0 failed**；探针 38.2s，adapter 38.587s；`redfirst` 20 条记录 / **14 唯一** / 0 失败；`relations_fixture` = `count 1 / byType {depends_on:1}`；`stats` fixture = `1 条对象关系…`；两个端点卷宗 1，第三成员 0 |
| 本叶独立纯函数 + 页面 | **PASS**：**27 checks / 0 failed**，6.3s；3 条反事实红先证（当前写成 1、fixture 写成 0、双关系写成 0）全部 `AssertionError` |
| 环境 | 快照 sha `59872cbc…`、mtime `19:49:09` 未变；未发 `/api/refresh` POST；未手工写快照；无 BLOCKED |

**证据**：`12_independent_evidence/rel/{probe_result.json, rel_indep_result.json, rel_indep_probe.py, adapter_*_summary.json, shots/}`。

### 12.3 关系现算结果

**当前真实快照（0 条）**：

- 独立纯函数 `count=0`、`byType={}`、所有 anchor `byAnchor=0`。
- 被排除的边（跨 5 个 view 原始计数；`part_of` 去重后 44）：`part_of` 220 raw（44 unique）、`at_time` 43、`owned_by` 51、`evidences` 184、`refines` 2（cluster→scope）、`shares_source` 0；均不计入。
- 真实页面统计 = `0 条对象关系（当前只有簇归属，不画假线）`；卷宗 = `0 条对象关系（本批尚未记录）`。

**内存 fixture（`depends_on` anchor↔anchor + 各类排除边 + 非锚 `links`）**：

- 1 条真实关系 → `count=1`、`byType={depends_on:1}`、两端 `byAnchor=1`、第三成员 0；排除边（part_of/at_time/owned_by/evidences/shares_source/refines）与非锚 endpoint（scope/owner/evidence/cluster）均为 0。
- 再加第二条 `depends_on` → `count=2`、`a=2 / b=1 / c=1`；删掉真实关系 → `count=0`；同 `(kind,source,target)` 跨 view 重复 → 计 1。**证明不是硬编码 0/1。**
- **UI 同源**：fixture 2 时统计 = `2 条对象关系…`，卷宗 a/b/c = `2/1/1`；fixture 0 时统计与卷宗均 = 0。统计调用 `objectRelationStats(D).count`，卷宗调用 `byAnchor[anchorNodeId(claim)]`——同一函数、同源现算。
- **关键缺口现算**：当前 `1（支撑组）`；fixture 把两簇都设 `critical=true` → `2（闭合组 · 支撑组）`；说明来自 `clusters.filter(critical===true)`，非硬编码 1。

### 12.4 残余风险 / 边界（P2）

1. **ghost 前缀锚**：端点 `anchor:ghost@9` 不在任何 `views[].nodes` 时，严格 node-set 语义 = 0，但实现因 `startsWith("anchor:")` 兜底会计 1。当前数据无 ghost；若“非端点”要求严格节点集，这是过度计数。建议去掉前缀兜底或只认 `views[].nodes` 的 anchor 节点。
2. **self-loop**：`depends_on a→a` 的 `count=1` 但 `byAnchor[a]` 累加 source+target = **2**，卷宗会显示 2 条；当前数据无 self-loop。建议按边只计一次或显式拒绝 self-loop。
3. **统计文案**：关联 >0 时仍显示「（当前只有簇归属，不画假线）」；fixture 2 条时该括号与数字矛盾。当前真实 0 时正确；建议按 count 分支改文案。
4. **探针覆盖**：实现方 `object_relation_stats` 是页面函数的镜像；fixture 只测 1 条，未测 2/0/dedupe/ghost/self-loop，且 `stats` fixture 断言了上述固定括号文案。本叶独立补测均 PASS/已记录；建议把这些加入正式探针。
5. F40 本轮无 flake；上一轮 embedded iframe 10s flake 仍属测试装置 P2（未改）。

### 12.5 回归 / V2b

- 回归：三环 `104/166/232`、44 点、`#trajectory=0`；未闭 `11 match / 33 dim / display:none=0 / opacity=0.18`；4 视图；IRPSG 五区；Markdown DIV/无 meta；五区无 `授权/Authority`；无 `#helpBtn`；HsgButton dist 无 `data-hsg-tone`；1440/1024/760 无横向滚动；console/pageerror=0。
- **V2b 未动**：44 篇 h14 今日 0 改动；快照 sha/mtime 未变；`real_model.js`/`HsgEntry.tsx` hash 与 `rollback/20261118_pre_v31/baseline.sha256` 一致；`public/schema/**` 无 hsg host / `open-document` 契约；Homura prompt 未改。**V3.1/P2 修复 PASS ≠ V2b 完成 ≠ Homura 契约闭合 ≠ 产品化完成。**

### 12.6 建议

- **建议人类在 8779 试用**：关系现算的 0/1/2 已可机判；重点看统计“关联”在 0 与 >0 时的文案是否自然（P2-3）。
- HsgButton 真机观感与“阅读卷宗→IDE”仍需 Cherry 各点一次（**UNDECIDABLE**）。
- P2 修复优先级：P2-2（self-loop）≈ P2-1（ghost）> P2-3（文案）> P2-4（探针覆盖）；均非阻断。

---

## 13. 关系边界终验（2026-11-19 第五轮）

> **对象**：实现叶声称修好 P2 边界：严格 node-set（ghost 不计）、self-loop 不计/不双计、跨 view dedupe、byType、count=0/1/2 文案；F40 414 checks/17 唯一红 PASS。本段只采信独立纯函数与只读页面。
> **写面**：本节 + `12_independent_evidence/rel_final/**`；未改 UI。

### 13.1 四值结论

**PASS**（关系边界）；无 FAIL / BLOCKED / P0 / **P1**。HsgButton 真实 Cherry 宿主与 IDE live 仍 **UNDECIDABLE**；V2b/Homura 未闭合（§13.5）。残留为 observability/覆盖类 P2（§13.4）。

### 13.2 F40 / 独立复跑

| 项 | 结果 |
|---|---|
| 实现方 `probe_v3.py` | **PASS**：**414 checks / 0 failed**；探针 41.6s，adapter 42.392s；`redfirst` 23 条记录 / **17 唯一** / 0 失败；`relations_boundary` = `count 2 / byType {depends_on:1, refines:1} / unresolved 3 / selfLoops 1`；统计 `2 条对象关系（跨 3 个锚点）· depends_on 1 · refines 1`；dossiers a1/b2/c1/d0 |
| 本叶独立纯函数 + 页面 | **PASS**：**34 checks / 0 failed**，9.5s；5 条反事实红先证（当前写成 1、ghost 计入、self-loop 计入、dedupe 双计、旧文案仍在）全部 `AssertionError` |
| 环境 | 快照 sha `59872cbc…`、mtime `19:49:09` 未变；未发 `/api/refresh` POST；无 BLOCKED |

**证据**：`12_independent_evidence/rel_final/{probe_result.json, relations_final_result.json, relations_final_probe.py, adapter_*_summary.json, shots/}`。

### 13.3 逐项边界结果

| 项 | 独立结果 |
|---|---|
| **当前真实快照 = 0** | 纯函数 `count=0`、`byType={}`、`byAnchor={}`；`unresolved=2`（2 条 cluster→scope `refines`），`selfLoops=0`。排除边原始计数：`part_of` 220（去重 44）、`at_time` 43、`owned_by` 51、`evidences` 184、`refines` 2（非锚端点）、`shares_source` 0。真实统计与卷宗 = `0 条对象关系（本批尚未记录）`；统计关键缺口 = `1（支撑组）`。 |
| **1 条 depends_on** | `count=1`、`byType={depends_on:1}`、`byAnchor={a:1,b:1}`（c/d=0）；统计 = `1 条对象关系（跨 2 个锚点）· depends_on 1`；卷宗 a/b=1、c/d=0。 |
| **2 条 depends_on** | `count=2`、`byType={depends_on:2}`、`byAnchor={a:1,b:2,c:1}`；统计 = `2 条对象关系（跨 3 个锚点）· depends_on 2`；卷宗 a1/b2/c1、d0。 |
| **depends_on + refines** | `count=2`、`byType={depends_on:1,refines:1}`；统计 = `2 条对象关系（跨 3 个锚点）· depends_on 1 · refines 1`。`refines` 只在两端都是 anchor 时计；cluster→scope 的 `refines` 不计。 |
| **跨 view dedupe** | 同一 `(kind,source,target)` 在 task view 重复出现 → `count=1`、`byType={depends_on:1}`。 |
| **ghost `anchor:ghost@9`** | 不在任何 `views[].nodes` → `byAnchor["anchor:ghost@9"]=0`、`unresolved` 增加、`count` 不增；只含 ghost+self 的页面统计/卷宗 = 0。 |
| **self-loop `a→a`** | `selfLoops=1`、`count` 不增、`byAnchor` 不加倍（仍 a1/b1）；只含 ghost+self 的页面统计/卷宗 = 0。 |
| **count>0 文案** | 不再出现「当前只有簇归属，不画假线」；改为 `N 条对象关系（跨 X 个锚点）· <type> N…`。 |
| **count=0 文案** | `0 条对象关系（本批尚未记录）`；统计与卷宗同源。 |
| **关键缺口** | 当前 `1（支撑组）`；fixture 两簇 `critical=true` → `2（闭合组 · 支撑组）`，从 `clusters.filter(critical)` 现算，非硬编码。 |
| **同源现算** | 统计 `relationSummary(objectRelationStats(D))`；卷宗 `byAnchor[anchorNodeId(claim)]`；UI 1/2/0 fixture 均与纯函数一致；无硬编码 0/1。 |

### 13.4 残余风险（P2，非阻断）

1. **observability**：`unresolved`（ghost/非锚端点）与 `selfLoops` 在函数内计数但不在 UI 显示；边界数据被静默忽略，排障只能读快照。建议在调试探针/README 说明，暂不必上 UI。
2. **探针覆盖口径**：`relations_boundary` 的“2 条”是 `depends_on + refines`，未显式测“2 条 depends_on”；本叶独立补测 `depends_on 2` 通过。建议把 2 条同 kind、ghost-only、self-loop-only 加入正式 fixture。
3. **镜像实现**：`probe_v3` 的 `object_relation_stats` 是页面函数镜像；本叶独立实现复算作第二证据，但正式探针仍非独立 oracle（P2）。
4. 预览密度/正文含 `authority/证据/校验` 等原文词（§11 P2）仍存在；本轮未改。
5. 上一轮 embedded iframe 10s flake 仍属测试装置 P2（本轮 F40 PASS）。
6. **HsgButton 真实 Cherry 宿主 / IDE live**：**UNDECIDABLE**（非 P2，见 §13.1）。

### 13.5 回归 / V2b

- 回归：三环 `104/166/232`、44 点、`#trajectory=0`；未闭 `11 match / 33 dim / display:none=0 / opacity=0.18`；4 视图；IRPSG 五区；Markdown `DIV`/无 `#dosPreviewMeta`；五区无 `授权/Authority`；无 `#helpBtn`；HsgButton dist 无 `data-hsg-tone`；1440/1024/760 无横向滚动；console/pageerror=0。
- **V2b 未动**：44 篇 h14 今日 0 改动；快照 sha/mtime 未变；`real_model.js`/`HsgEntry.tsx` hash 与 `rollback/20261118_pre_v31/baseline.sha256` 一致；`public/schema/**` 无 hsg host / `open-document` 契约；Homura prompt 未改。**V3.1/P2 终验 PASS ≠ V2b 完成 ≠ Homura 契约闭合 ≠ 产品化完成。**

### 13.6 建议

- **建议人类在 8779 试用**：关系 0/1/2、ghost/self-loop 不计、跨 view dedupe、byType/跨锚点文案、关键缺口 1/2 均已可机判；重点看统计/卷宗文案与 IRPSG/Markdown 观感。
- HsgButton 真机观感与「阅读卷宗→IDE」仍需 Cherry 各点一次（**UNDECIDABLE**）。
- P2 均非阻断；建议按 observability > 探针覆盖 > 既有预览 P2 的顺序跟进。

---

## 14. V3.2 复验（样例关系 / 连线 / 四区 / 按钮颜色，2026-11-19 第六轮）

> **对象**：实现叶 `14_v32_report.md` 声称的 V3.2：`relations_demo.json` 10 条真实 subject 样例、画布 11 条 SVG 线、f37 6 / f27 3 / 非端点 0 高亮、收纳隐藏、四区（删声明）、open/unknown/closed 文案、HsgButton `color: inherit`、F40 443 checks/18 唯一红、dist 重建。本段只采信独立复跑与独立判定。
> **写面**：本节 + `12_independent_evidence/v32/**`；未改 UI。

### 14.1 四值结论

**PASS（功能与渲染）**；无 FAIL / BLOCKED / P0。**P1：首屏/画布无可见“样例/待正式录入”标注**（统计/卷宗打开后有，但首屏 11 条线可被误读为真实）；HsgButton 真实 Cherry 宿主与 IDE live 仍 **UNDECIDABLE**；V2b/Homura 未闭合（§14.6）。

### 14.2 F40 / 组件复跑

| 项 | 结果 |
|---|---|
| 实现方 `probe_v3.py` | **PASS**：**443 checks / 0 failed**；探针 45.9s，adapter 46.533s；`redfirst` 24 条记录 / **18 唯一** / 0 失败；demo 分支、关系 fixture/boundary、Markdown fixture 全 PASS |
| 本叶独立页面探针 | **PASS**：**40 checks / 0 failed**，8.9s；2 条反事实红先证（demo 线存在、f37 incident）成立 |
| HsgButton dist + computed | **PASS**：**6/6**（4 dist + 2 computed color；浅 `rgb(43,38,32)` / 深 `rgb(238,238,238)` 均继承成功） |
| 环境 | 快照 sha `59872cbc…`、mtime `19:49:09` 未变；未发 `/api/refresh` POST；无 BLOCKED；demo 404 分支页面 ready、0 边、无 pageerror |

**证据**：`12_independent_evidence/v32/{probe_result.json, v32_indep_result.json, adapter_*_summary.json, shots/}`。

### 14.3 样例关系 / 真实关系

- **文件**：`ui/data/relations_demo.json`，schema `hsg-demo-relations/v1`、`demo:true`、note「样例关系：真实 44 篇尚无 anchor↔anchor 关系，待 V2b 正式录入」、**10 条**，每条 `demo:true`。
- **端点**：20 个 source/target 全部命中 44 个真实 subject id；并全部映射到 `views[].nodes` 的 `kind=anchor` 节点（无 rejected）。类型：`depends_on 3 / refines 3 / supports 3 / implements 1`。
- **真实快照仍 0**：独立关系图复算 `real=0`；统计显示 `10 条对象关系（样例） · 样例 10 / 真实 0 / 待正式录入 · depends_on 3 · implements 1 · refines 3 · supports 3`，并有 `样例关系：真实 0 条，待正式录入`；卷宗 f37 = `5 条对象关系（样例） · 样例 5 / 真实 0 / 待正式录入`；非端点 = `0 条对象关系（本批尚未记录）`。
- **不冒充真实**：真实计数保留为 0，demo 与 real 分开计数；统计/卷宗文案明确「样例 / 待正式录入」。

### 14.4 画布连线 / 高亮 / 颜色

- `#edgeLayer`=1，`line` **11 条**：depends_on 3、refines 3、supports 3、implements **2**（双线，同一 `data-edge-index=9`，垂直偏移）。全部 `data-relation-demo=true`、`data-relation-type`、`data-edge-source/target`（真实 claim id）。
- **线型**：depends_on 实线 1px；refines `4px, 3px` 0.8px；supports `1.5px, 3px` 1px；implements 0.9px 双线。普通线 stroke=`rgb(110,97,80)`（`--ink3`）、opacity=0.30；**非橙色**。`edgeLayer` 在点层之前、全局可见（display inline、opacity 1）；收纳态 `edgeLayer` opacity=0，线仍在 DOM（11 条）。
- **高亮**：选中 `f37-homura-s-gun` → **6 条** incident（5 关系，其中 implements 双线）；stroke=`rgb(90,74,52)`（`--ink2`）、opacity=0.9、width=1.3px。选中 `f27-agent-cluster-tree` → **3 条**；非端点 `f25` → **0 条**；悬停 f27 → **3 条**。
- **可读性**：低对比 0.30 是有意的「不毛线球」；1024/760 线较细（P2，非阻断）。

### 14.5 四区 / 文案 / HsgButton

- **四区**：`data-irpsg` = `identity / relation / progress / basis`，**无 claim/声明**；无 `授权/Authority`。
- **verdict**：closed=`已完成`（f37）；open=`推进中`（f25）；unknown=`需要独立考虑进展`（f24）；无「不能当作/不能推断」防御句。
- **统计**：五区不变（项目进展/项目结构/关联/来源/关键缺口）；关联含样例拆分与 byType；无旧「当前只有簇归属」句。
- **HsgButton**：源码 `color: inherit`；icon/count/border `currentColor`；hover/focus 用 color-mix currentColor；tooltip/toast 浅色 `--color-background-soft` / `--color-text-1`；无 `data-hsg-tone`、无橙/药丸。computed 测试浅/深宿主均通过；**真实 Cherry 渲染 UNDECIDABLE**。

### 14.6 P1：首屏 demo 标注不足

**实测**：默认首屏 `document.body.innerText` **不含** `样例` / `待正式录入`；11 条 SVG 线可见且无可见图例/徽标；`#edgeLayer` 为 `aria-hidden=true`，线无可见 caption。只有打开**统计**（`10 条…（样例）…`、note）或**卷宗**（`5 条…（样例）…`）才看到样例标识。

**判定**：按用户“demo 明确标注；若没有，判 P1”的口径，这是 **P1 文案/可读性缺口**——首屏可被误读为 11 条真实关系。统计/卷宗内的标注是充分的，但不在首屏。建议在 overview/画布角落加可见“样例关系 · 待正式录入”徽标或图例（不遮线、不改变数据），或默认展开一条 demo 说明；否则不建议把 11 条线作为事实向人类展示。

### 14.7 残余风险

- **P0**：无。
- **P1**：首屏 demo 标注不足（§14.6）。
- **P2**：
  1. `#edgeLayer` aria-hidden，屏幕阅读器不可达；线低对比（0.30）在 1024/760 较细。
  2. demo rejected/404 静默（无 UI 提示）；依赖 `views[].nodes` 节点映射。
  3. 真实/样例去重按 `(kind,source,target)`；未来真实关系与 demo 同名会被 demo.duplicates 吃掉（当前 0）。
  4. 统计/卷宗样例文案清楚，但画布无 legend；建议与 P1 一并处理。
  5. HsgButton 真实 Cherry/IDE live UNDECIDABLE（非 P2）。
- **回归**：三环 104/166/232、44 点、`#trajectory=0`；未闭 11/33、opacity .18；4 视图；IRPSG 四区；Markdown DIV/无 meta；无授权/无问号；doc disabled；空白 no-op；三视口无横滚；console/pageerror=0。
- **V2b 未动**：44 篇 h14 今日 0 改动；快照 sha/mtime 未变；`real_model.js`/`HsgEntry.tsx` hash 与 `rollback/20261118_pre_v31/baseline.sha256` 一致；`public/schema/**` 无 hsg host；Homura prompt 未改。**V3.2 PASS ≠ V2b 完成 ≠ Homura 契约闭合 ≠ 产品化完成。**

### 14.8 建议

- **建议先补首屏 demo 徽标，再让人类在 8779 试用**；在此之前，11 条线只应作为内部演示，不作为真实关系验收。
- HsgButton 真机观感与「阅读卷宗→IDE」仍需 Cherry 各点一次（**UNDECIDABLE**）。
- P2 均为非阻断；P1 修好后再做人类观感签收更合适。

---

## 15. V3.2 P1 终验（首屏样例 badge / demo 缺失，2026-11-19 第七轮）

> **对象**：实现叶声称新增首屏 `#relationDemoBadge`「样例关系 10 · 真实 0 · 待正式录入」、`#edgeLayer data-demo=true`、画布「样例连线 · 待正式录入」提示；demo 缺失显示「真实关系 0 · 暂无对象关系」并隐藏提示；F40 463 checks/21 唯一红 PASS。本段只采信独立复跑与独立复核。
> **写面**：本节 + `12_independent_evidence/v32p1/**`；未改 UI。

### 15.1 四值结论

**PASS**；无 FAIL / BLOCKED / P0 / **P1**（§14 的首屏 demo 标注 P1 已闭合）。HsgButton 真实 Cherry 宿主与 IDE live 仍 **UNDECIDABLE**；V2b/Homura 未闭合（§15.5）。残余 P2 见 §15.4。

### 15.2 F40 / 组件复跑

| 项 | 结果 |
|---|---|
| 实现方 `probe_v3.py` | **PASS**：**463 checks / 0 failed**；探针 47.5s，adapter 48.24s；`redfirst` 27 条记录 / **21 唯一** / 0 失败 |
| 本叶独立页面探针 | **PASS**：**43 checks / 0 failed**，8.3s；3 条反事实红先证（badge 缺失/样例写 0/真实写样例）成立 |
| HsgButton dist + computed | **PASS**：**6/6**（4 dist + 2 computed color；浅/深宿主均继承成功） |
| 环境 | 快照 sha `59872cbc…`、mtime `19:49:09` 未变；未发 `/api/refresh` POST；无 BLOCKED |

**证据**：`12_independent_evidence/v32p1/{probe_result.json, v32p1_indep_result.json, adapter_*_summary.json, shots/}`。

### 15.3 badge / 提示 / demo 缺失逐项

| 项 | 独立结果 |
|---|---|
| **1440 / 1024 / 760 首屏 badge** | 三视口均 **visible=true**；文本 `样例关系 10 · 真实 0 · 待正式录入`；`data-relation-demo-badge=true`；颜色 `rgb(110,97,80)`（`--ink3`，非橙）；无横滚；console=0 |
| **badge title** | `样例仅用于展示连线效果；真实 44 篇暂无 anchor↔anchor 关系，待 V2b 正式录入`（三视口一致） |
| **画布提示** | 三视口 `#edgeDemoHint` 可见，文本 `样例连线 · 待正式录入`；`#edgeLayer data-demo=true` |
| **收纳态** | `#edgeLayer` opacity=0；`#edgeDemoHint` display=none；11 条线仍在 DOM（隐藏） |
| **demo 缺失（route 404）** | 页面 **ready**；badge `真实关系 0 · 暂无对象关系`；无“样例 10”；`edgeLayer data-demo=false`；**0 边**；提示 hidden/display none；统计 `0 条对象关系（本批尚未记录）`；无 pageerror（仅预期 404 resource 诊断） |
| **一致性** | badge `样例 10 / 真实 0`；统计 `10 条…（样例） · 样例 10 / 真实 0 / 待正式录入 · byType 3/1/3/3`；卷宗 f37 `5 条…（样例）…`、f27 `3 条…（样例）…`、非端点 0；首屏默认文本含 badge 文本，未发现无「样例」限定的“10 条对象关系” |
| **样例 vs 真实清楚** | 首屏 badge + 画布提示 + 统计 note + 卷宗文案四层一致；真实计数保留 0，不再可被首屏误读为真实 |

### 15.4 残余风险（P2，非阻断）

1. **demo 缺失分支的 console 404**：这是 fetch 404 的预期资源诊断（pageerror 为空）；若测试要求“任意 console 错误为 0”，需在测试中显式排除该预期 404（不是产品红）。
2. **`data-relation-demo-badge=true` 是静态探针属性**：demo 缺失时仍为 true（文本已改为真实 0）；它不面向用户，但读属性者可能误判。建议按 hasDemo 动态设置或改名。
3. **`#edgeLayer` aria-hidden**：11 条线屏幕阅读器不可达；首屏 badge/提示可读，但线本身无语义。低对比 0.30 在 1024/760 较细（既有设计取舍）。
4. **badge `title` 在触屏不可 hover**：文本本身已清楚；title 仅补充。
5. 统计/卷宗/首屏样例文案已一致；若 V2b 正式录入，demo 应关闭（当前 demo 文件与真实数据并存）。
6. **HsgButton 真实 Cherry 宿主 / IDE live**：**UNDECIDABLE**（非 P2，见 §15.1）。

### 15.5 回归 / V2b

- 回归：三环 `104/166/232`、44 点、`#trajectory=0`；未闭 11/33、opacity .18；4 视图；IRPSG 四区；Markdown DIV/无 `#dosPreviewMeta`；无授权/无问号；阅读卷宗 disabled；空白点击 no-op；`#map [tabindex=0]`=1；三视口无横滚；console/pageerror=0（1440 正常分支）。
- **V2b 未动**：44 篇 h14 今日 0 改动；快照 sha/mtime 未变；`real_model.js`/`HsgEntry.tsx` hash 与 `rollback/20261118_pre_v31/baseline.sha256` 一致；`public/schema/**` 无 hsg host；Homura prompt 未改。**V3.2 P1 终验 PASS ≠ V2b 完成 ≠ Homura 契约闭合 ≠ 产品化完成。**

### 15.6 建议

- **建议人类在 8779 试用**：首屏 badge/提示已可见且与统计/卷宗一致；重点看 badge 在 760 宽度下的占位与文案可读性，以及样例线低对比观感。
- HsgButton 真机观感与「阅读卷宗→IDE」仍需 Cherry 各点一次（**UNDECIDABLE**）。
- P2 均非阻断；建议优先处理 demo 缺失 console 预期 404 的测试口径与 `data-relation-demo-badge` 动态属性。












