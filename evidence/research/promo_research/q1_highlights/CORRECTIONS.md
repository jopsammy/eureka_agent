# Q1 亮点证据回填修正记录（CORRECTIONS）

> 回填时间：2026-12-05｜执行：Q1 组长（回填整合，单闭合，未 spawn 下级）｜依据：`evidence_audit.json` + `AUDIT.md`
> 纪律：只读产品；本轮回填仅改 `highlights.json`、`REPORT.md` 的证据指针，并新增本文件。24 条亮点结构不变（未新增/删除亮点）。
> 结果：**23 处 WRONG_LINE 全部重定位；3 处 WEAK 全部采用补强证据；0 处 UNSUPPORTED**；证据项 81 → **84**（新增 3 条补强证据）。`highlights.json` 仍为合法 JSON（count=24）。

---

## 一、WRONG_LINE 重定位（23 项，行号旧→新）

| 亮点#证据 | 文件 | 旧行 → 新行 | 理由 |
|---|---|---|---|
| H01#0 | 六稿 `最小可行形态计划（六稿）.md` | 115 → **117** | L115 只是标题「### 2.1 一句话本质」；原文在 L117 |
| H01#1 | `00_abstract.tex` | 6 → **8** | 「真正的分水岭」在 L6、「治理不是能力的枷锁…」在 L8；原 quote 跨两行拼接，改为 L8 正文 |
| H03#0 | 六稿 | 140 → **142** | 三支柱表在 L142-146；L140 是引导句 |
| H03#1 | 六稿 | 330 → **334** | 「四域各自独立 / 权限编译收敛 Madoka」在 L334-335；L330 是 Prop 6.1 标题句 |
| H04#2 | `03_ac_definition.tex` | 44 → **47** | 三类结构约束枚举在 L47-49；L44 是引导句 |
| H05#0 | 六稿 | 437 → **439** | L437 是小节标题「### 5.5 GN-004 的隔离」；原文在 L439 |
| H06#1 | 六稿 | 410 → **424** | 三层权限管线在 L424-430；L410 是小节标题「5.4 Subagent 治理」 |
| H09#2 | `current-note.md` | 614 → **616** | 614 是根因（delta_sink 默认 OFF）；「首可见 ~0.84s」结果在 616 |
| H10#1 | `current-note.md` | 337 → **338** | 338 是「核侧自组装」修复段；337 是诊断结论 |
| H11#0 | 六稿 | 306 → **308** | 三条低耦合规则在 L308-310；L306 是引导句 |
| H12#0 | 六稿 | 884 → **888** | 「运行时绑定改造 ~240 行」在 L888 表；L884 是小节标题 9.2 |
| H12#1 | 六稿 | 893 → **897** | EC-7 结构化请示渲染精确在 L897；L893 是小节标题 |
| H13#0 | `R0_CONTRACT.md` | 21 → **18** | 「nullable 语义显式」在 L18 标题（「无源=null/禁止伪造」注释在 L34）；L21 仅 interface 声明 |
| H16#1 | 模块10 `AGENTS.md` | 41 → **45** | 「shared 零 Electron/Node」L45、「双向 depDag」L47、「反向 allowlist」L44；L41 是小节标题 3.2 |
| H17#1 | 模块14 `README.md` | 6 → **10** | 「默认运行 start_dev 拉起 producer」在 L10（fail-closed S0 L13、可观测文件 L14）；L6 仅首项 |
| H18#1 | `03_ac_definition.tex` | 44 → **47** | 三类约束枚举在 L47-49；L44 是引导句 |
| H18#2 | 六稿 | 942 → **938** | 「每个关键设计均可追溯到论文具体章节」在 L938（标题 L936）；L942 是表格数据行 |
| H20#1 | `current-note.md` | 1 → **4** | status_now/closed/open 在 frontmatter L4/5/6；L1 是 `---` |
| H20#2 | `current-note.md` | 291 → **295** | 七字段条目在 L295-301；L291 是小节标题 |
| H23#2 | `OFFSET_REGISTRY.md` | 1 → **3** | 「运行期事实面 = runtime_ports*.json + 实际监听 owner」在 L3；L1 是标题 |
| H24#0 | `current-note.md` | 55 → **58** | prewarm 6818ms 在 L58-59；L55 是第一波 8332ms |
| H24#1 | `current-note.md` | 281 → **4** | f43 数字在首屏 status_now L4；L281 是证据清单 |
| H24#3 | `current-note.md` | 614 → **616** | 「首可见 ~0.84s / 答案受模型 reasoning 约束」在 L616；L614 是根因 |

---

## 二、WEAK 补强（3 项，采用审计 strengthened_evidence）

| 亮点#证据 | 原证据 | 补强后 | 理由 |
|---|---|---|---|
| **H08#0** | `event/store.py:66` 一条 quote 同时声称错误码 + `fencing_token` 必填 | ①`event/store.py:66`（错误码 EUREKA_FENCING_STALE/LEASE_HELD，L64-73）**+ 新增** ②`event/ddl.sql:8`（`fencing_token INTEGER NOT NULL DEFAULT 1 CHECK (fencing_token >= 1)`） | `fencing_token` 必填不在 store.py；拆分为 store 错误码 + ddl NOT NULL 两证据 |
| **H21#0** | `.opencode/skills/G0.../SKILL.md`（line=null）声称「拓扑前提/信息集」 | ①G0 SKILL（保留，quote 收窄为「独立核对自建产物」）**+ 新增** ②`.opencode/rules/rules-7-b.md:44`（「二、拓扑前提与两句判据」） | 「拓扑前提/信息集」定义在 rules-7-b §四，单靠 G0 skill 不足以支撑 |
| **H24#2** | `R18_REPORT.md:11` 一条 quote 合并 root PASS + child FAIL | ①`R18_REPORT.md:7`（root 811.4/976.0 PASS）**+ 新增** ②`R18_REPORT.md:11`（child p50 209.8/p95 2049.1 FAIL） | root 在 L7、child 在 L11；拆成两条避免跨行合并 |

> 附带修正（审计标 VALID 但措辞偏差）：**H04#0** quote 与 theory 的「HC-2 任务分解」按原文改为「**HC-2 检查点分解**」（`04_design.tex:32`）。语义不变，仅对齐原文用词。

---

## 三、证据项计数变化（81 → 84）

新增 3 条均为审计给出的补强证据：
1. `modules/模块i_EurekaProkaryon/event/ddl.sql:8`（H08）
2. `.opencode/rules/rules-7-b.md:44`（H21）
3. `test_reports/r18/R18_REPORT.md:11`（H24，child FAIL 独立成条；原 H24#2 改为 root L7）

其余 81 项保持，24 条亮点未增删。

---

## 四、REPORT.md 证据指针同步

已同步修正的 `§三` 行号（与 `highlights.json` 对齐）：

- H01：`:115-119` → `:117-119`；`00_abstract.tex:6` → `:6,8`
- H03：`:140-146` → `:142-146`；`:330-339` → `:334-339`
- H04：`03_ac_definition.tex:44-52` → `:47-52`；表格 theory「任务分解」→「检查点分解」
- H05：`:437-478` → `:439-478`
- H06：`:410-436` → `:424-436`
- H08：`store.py:66-98` → `store.py:66-70` + 新增 `event/ddl.sql:8`
- H09：`:614-616` → `:614,616`（根因/结果分开标注）
- H10：`:337-340` → `:338-340`
- H11：`:306-310` → `:308-310`
- H12：`:884-891` → `:888-891`；`:893-899` → `:897-899`
- H13：`R0_CONTRACT.md:21-46` → `:18-46`
- H16：`AGENTS.md:41-47` → `:44-47`
- H17：`README.md:6-22` → `:10-22`
- H18：`03_ac_definition.tex:44-52` → `:47-52`；`:942-968` → `:936-968`
- H20：`:1-6` → `:4-6`；`:291-301` → `:295-301`
- H23：`OFFSET_REGISTRY.md:1-10` → `:3-10`
- H24：`:55-66` → `:58-66`；`:281-284` → `:4`；`R18_REPORT.md:11-13` → `:7,11`；首可见 `:614-616` → `:616`
- 未变（审计 VALID）：H02/H07/H14/H15/H19/H22 全部；H09 前两条；H10#0/#2；H20#0/#3 等

---

## 五、存疑 / 未闭合状态（不变）

- 审计判定 **0 UNSUPPORTED / 0 NOT_FOUND**：本轮无需降级或替换任何亮点。
- 原 `REPORT.md` §四「当前不可判定 / 存疑清单」Q1–Q12（打包 defer、真实模型未验、FC13 BLOCKED、R18 child p95 FAIL 等）**全部保持**，不受本次行号回填影响。
- 本次仅回填证据链，**不宣称任何亮点结论（价值判断）变更**；亮点分层与条数不变。

---

## 六、自检

- [x] `highlights.json` 合法 JSON（`json.load` 通过；count=24；evidence_items_total=84）
- [x] 23 WRONG_LINE 全部按审计 correct_line 重定位
- [x] 3 WEAK 全部采用 strengthened_evidence（H08/H21/H24）
- [x] REPORT.md 证据行号同步，无残留旧行号（已 grep 复核）
- [x] 24 条结构不变；未新增/删除亮点
- [x] 唯一写面 = `test_reports/promo_research/q1_highlights/`
