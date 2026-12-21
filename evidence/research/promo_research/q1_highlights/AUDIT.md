# Q1 亮点证据审计（evidence audit）

> 审计时间：2026-12-05｜审计角色：Q1 证据审计叶（leaf）｜范围：`highlights.json` 24 条亮点、81 个证据项
> 纪律：只读产品；唯一写面 = `test_reports/promo_research/q1_highlights/`（仅新增本审计与 `evidence_audit.json`，未改 `highlights.json`/`REPORT.md`）；未 spawn 下级；不宣称亮点结论有效性，只核证据链可信度。

## 一、结论概览

- **24 条亮点 / 81 个证据项**，逐条核验行号与原文、theory 出处。
- 判定分布：**VALID 55** ｜ WRONG_LINE 23 ｜ WEAK 3 ｜ NOT_FOUND 0 ｜ UNSUPPORTED 0。
- 有效率：**严格命中 55/81 = 67.9%**；把可重定位的 WRONG_LINE 计入后 **96.3%**（78/81）。
- **0 条 UNSUPPORTED、0 条 NOT_FOUND**：所有被引用的原文/工件都真实存在，问题集中在**行号漂移**与**概括式 quote**，不存在凭空捏造的证据或理论。
- 证据全命中（全部证据均 VALID）的亮点 **6 条**；其余 18 条存在行号/概括问题，均已在本审计给出正确行号。

## 二、系统性发现

1. **`current-note.md` 锚点净化造成行号大面积漂移（本批最大问题）**：当前 `current-note.md` 仅 650 行（旧稿更长）。凡引用 281/291/337/394/462/500/588/614 等行号的证据（H09/H15/H17/H20/H22/H24），一律落入净化后新行或旧行号区间，需按现文件重定位。
2. **六稿 / tex 行号普遍偏移 2–14 行**：多数情况是「给的是小节标题行，原文在小节下方正文或表格」，属**可修复的行号偏移**，非内容缺失。
3. **部分 quote 为忠实概括或跨行合并**：3 处判 WEAK（H08#0 / H21#0 / H24#2），原文分散在相邻 2–3 行或 2 个文件，已补强。
4. **theory 出处全部真实存在**：`理论基础/`（离散本质论文、AC技术报告、长程实践论文）、六稿、EVALUATION、AGENTS、rules/skills 均核验存在，无虚构理论。唯一措辞问题见问题③。

## 三、最严重的 5 个问题

1. **H24 整条 4 个证据行号全错**（55/281/11/614 → 58/4/7+11/616）——最严重的一条；但均可在现文件重定位，非捏造。
2. **H09#2 / H24#3 引 `current-note.md:614`**：该行只有「delta_sink 默认 OFF 致整段生成」的**根因**，『0.84s』**结果在 L616**；原引用把两行合并成一句。
3. **H01#1 把两处原文拼成一条 quote**：『真正的分水岭是治理基础设施』在 `00_abstract.tex:6`，而『治理不是能力的枷锁…释放LLM智能潜力』在 `00_abstract.tex:8`（亦见 `01_intro.tex:55`）。
4. **H20 七字段定位错**：`H20#1` 引 `current-note.md:1`=「---」（实际 frontmatter 字段在 L4/5/6）；`H20#2` 引 L291 仅为小节标题，七字段条目在 **L295–301**。
5. **H08#0 过度归并**：声称 `event/store.py` 同时含两错误码与 `fencing_token` 必填——其实 `EUREKA_FENCING_STALE` L66、`EUREKA_LEASE_HELD` L70 在同一个 `ERROR_CODES` 块，而 **`fencing_token NOT NULL` 在 `event/ddl.sql:8`**，不在 store.py。

## 四、已补强（WEAK → 更强证据）

- **H08#0**（原 `modules/模块i_EurekaProkaryon/event/store.py:66`）：store.py:66 仅『EUREKA_FENCING_STALE』；『EUREKA_LEASE_HELD』在 store.py:70（ERROR_CODES 元组 L64-73 同块）；『fencing_token 必填』不在 store.py（在 event/ddl.sql:8 NOT NULL）。三分句仅前两分句在本文件
  - 补强 → `modules/模块i_EurekaProkaryon/event/ddl.sql:8`：fencing_token  INTEGER NOT NULL DEFAULT 1 CHECK (fencing_token >= 1)
- **H21#0**（原 `.opencode/skills/G0-zero-mask-meta-discipline-ritual/SKILL.md:None`）：G0 SKILL 支持『独立核对』(L14/49)，但『拓扑前提/信息集』的定义在 rules-7-b §四 L44；原单文件引用不足以支撑『拓扑前提/信息集』
  - 补强 → `.opencode/rules/rules-7-b.md:44`：二、拓扑前提与两句判据
- **H24#2**（原 `test_reports/r18/R18_REPORT.md:11`）：L11 仅 child p50 209.8 / p95 2049.1 = FAIL；root 811.4/976.0 = PASS 在 L7，原引用把两行合并为一句
  - 补强 → `test_reports/r18/R18_REPORT.md:7`：root-stop … 修复后 811.4 / 976.0（p50/p95, ms）… verdict PASS

## 五、逐条修正表（WRONG_LINE，共 23 项）

| 亮点#证据 | 文件 | 原行 → 正确行 | 说明 |
|---|---|---|---|
| H01#0 | `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md` | 115 → **117** | 原文在 L117；原给 L115 只是标题『### 2.1 一句话本质』 |
| H01#1 | `理论基础/从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界/CN/sections/00_abstract.tex` | 6 → **8** | 『真正的分水岭是治理基础设施』在 L6；『治理不是能力的枷锁…释放LLM智能潜力』在 L8（亦见 01_intro.tex:55）。原给 L6 不含后半句 |
| H03#0 | `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md` | 140 → **142** | 三支柱表（连续性/权力治理/独立评测 + 各自对抗的长程失败）在 L142-146；L140 只是引导句 |
| H03#1 | `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md` | 330 → **334** | 『四域各自独立 / 权限声明编译收敛到 Madoka』在 L334-335 表；L330 只是 Prop 6.1 小标题句 |
| H04#2 | `理论基础/AC技术报告/CN/sections/03_ac_definition.tex` | 44 → **47** | 三类结构约束（契约/状态/评测连续性）枚举在 L47-49，L52 收束；L44 只是引导句 |
| H05#0 | `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md` | 437 → **439** | 原文在 L439；L437 只是小节标题『### 5.5 GN-004 的隔离』 |
| H06#1 | `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md` | 410 → **424** | 『三层权限管线（工具可见性/权限审批/执行隔离）』在 L424-430；L410 只是小节标题『5.4 Subagent 治理』 |
| H09#2 | `current-note.md` | 614 → **616** | 『首可见 核思考 ~0.84s』在 L616；L614 是根因（delta_sink 默认 OFF 致整段生成）；两行共同支撑 |
| H10#1 | `current-note.md` | 337 → **338** | 『核侧自组装 prompt_assembly/skills、<available_skills>、skill 工具』在 L338（修复段）；L337 是诊断结论 |
| H11#0 | `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md` | 306 → **308** | 三条低耦合规则（U0 碰核 / U1 被所有人写 / U3 唯一干预口）在 L308-310；L306 只是引导句 |
| H12#0 | `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md` | 884 → **888** | 『运行时绑定改造 ~240 行』在 L888 表；L884 只是小节标题 9.2 |
| H12#1 | `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md` | 893 → **897** | 『EC-7 结构化请示渲染已就绪：ToolPermissionRequestCard + AskUserQuestionCard』精确在 L897；L893 是小节标题 |
| H13#0 | `modules/模块12_集群树可视化/R0_CONTRACT.md` | 21 → **18** | 『nullable 语义显式 / 无源=null，禁止 0/'—'伪造』在 L18 标题 + L34 注释；L21 仅 interface 声明行 |
| H16#1 | `modules/模块10_黑盒真相感知/AGENTS.md` | 41 → **45** | 『shared 零 Electron/Node』L45、『双向 depDag 断言』L47、『反向 allowlist』L44；L41 只是小节标题 3.2 |
| H17#1 | `modules/模块14_崔判官系统/README.md` | 6 → **10** | 『F1-v2+B4 默认开』L6、producer L10/12、fail-closed S0 L13、可观测文件 L14；L6 仅覆盖首项 |
| H18#1 | `理论基础/AC技术报告/CN/sections/03_ac_definition.tex` | 44 → **47** | 三类约束（契约/状态/评测连续性）枚举在 L47-49；L44 只是引导句 |
| H18#2 | `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md` | 942 → **938** | 『论文引用索引 / 每个关键设计可追溯到论文章节』在 L936 标题 + L938；L942 是表格数据行 |
| H20#1 | `current-note.md` | 1 → **4** | status_now/status_closed/status_open 在 frontmatter L4/5/6；L1 只是 '---' |
| H20#2 | `current-note.md` | 291 → **295** | 七字段条目（做到哪里/为什么/已闭合/未闭合/不可判定/下一步/回退点）在 L295-301；L291 只是小节标题 |
| H23#2 | `test_reports/instances/OFFSET_REGISTRY.md` | 1 → **3** | 『运行期事实面=runtime_ports*.json + 实际监听 owner』在 L3；L1 只是标题『计划面登记』 |
| H24#0 | `current-note.md` | 55 → **58** | 『total p50 6818ms / kernel 6802 / bridge 4836 / 约 -54%』在 L58-59；L55 是第一波(8332ms) |
| H24#1 | `current-note.md` | 281 → **4** | 『f43 n=21 p50 6.75s/p95 9.05s；n=100 p50 2.35s/p95 2.64s』在首屏 status_now L4；L281 是证据清单 |
| H24#3 | `current-note.md` | 614 → **616** | 『首可见 核思考 ~0.84s；答案正文受模型 reasoning 约束』在 L616；L614 是根因 |

## 六、逐亮点证据统计

| 亮点 | 标题 | 证据数 | VALID / WRONG / WEAK | 结论 |
|---|---|---|---|---|
| H01 | 独立治理层 Eukaryon | 4 | 2 / 2 / 0 | 部分需修正（已给正确行号） |
| H02 | 治理=环境约束而非过滤器（Madoka） | 4 | 4 / 0 / 0 | 全部命中 |
| H03 | 三支柱 + 状态-权力不可互代 | 3 | 1 / 2 / 0 | 部分需修正（已给正确行号） |
| H04 | 13 条件 HC/SC/EC 编码体系 | 4 | 3 / 1 / 0 | 部分需修正（已给正确行号） |
| H05 | GN-004 无知之幕独立审查 + T1/T2/T3 | 3 | 2 / 1 / 0 | 部分需修正（已给正确行号） |
| H06 | 三族分工 + 提交-验证-接受 + 三层权限管线 | 3 | 2 / 1 / 0 | 部分需修正（已给正确行号） |
| H07 | Prokaryon clean-room 自建核（AEP + Job Object） | 4 | 4 / 0 / 0 | 全部命中 |
| H08 | 事件账本 + lease/fencing + 可重建读模型 | 3 | 2 / 0 / 1 | 部分需修正（已给正确行号） |
| H09 | delta-sink 流式投影 | 3 | 2 / 1 / 0 | 部分需修正（已给正确行号） |
| H10 | per-session 根 + 逐轮热加载 | 3 | 2 / 1 / 0 | 部分需修正（已给正确行号） |
| H11 | U0 唯一碰核 + 桥/SSE 透明代理 | 3 | 2 / 1 / 0 | 部分需修正（已给正确行号） |
| H12 | Cherry 1.9.13 定向改造 | 3 | 1 / 2 / 0 | 部分需修正（已给正确行号） |
| H13 | 集群树可视化（模块12） | 3 | 2 / 1 / 0 | 部分需修正（已给正确行号） |
| H14 | IDE 协同面（模块8） | 3 | 3 / 0 / 0 | 全部命中 |
| H15 | TUI 终端面（模块16） | 3 | 3 / 0 / 0 | 全部命中 |
| H16 | 黑盒真相感知（模块10） | 3 | 2 / 1 / 0 | 部分需修正（已给正确行号） |
| H17 | 锚点星轨 + 崔判官 CUI | 3 | 2 / 1 / 0 | 部分需修正（已给正确行号） |
| H18 | AC 范式（锚点契约人机协同） | 3 | 1 / 2 / 0 | 部分需修正（已给正确行号） |
| H19 | 双通道机测 + test_entry_adapter 唯一入口 | 4 | 4 / 0 / 0 | 全部命中 |
| H20 | 锚点体系四级 + current-note G2 | 4 | 2 / 2 / 0 | 部分需修正（已给正确行号） |
| H21 | 元纪律 lelouch + 委派契约 + 跨支线协同 + 红队 | 4 | 3 / 0 / 1 | 部分需修正（已给正确行号） |
| H22 | 幂等对账 + 可恢复性 | 3 | 3 / 0 / 0 | 全部命中 |
| H23 | 多开并行纪律 + 资源护栏 + 孤儿根因治理 | 4 | 3 / 1 / 0 | 部分需修正（已给正确行号） |
| H24 | 性能基线（prewarm / R18 / 首可见） | 4 | 0 / 3 / 1 | 部分需修正（已给正确行号） |

## 七、theory 出处核验

- `理论基础/从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界` → EXISTS（00_abstract.tex 8 行 / 01_intro.tex 等）
- `理论基础/AC技术报告` → EXISTS（03_ac_definition.tex / 04_design.tex 等）
- `理论基础/长程实践：超越单次能力的结构下限` → EXISTS
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md` → EXISTS（981 行）
- `EVALUATION.md` → EXISTS（102 行）
- `AGENTS.md` → EXISTS（570 行；§〇/§4.2/§4.3/§4.4/§4.10/§4.13/§4.14/§4.15/§4.16/§5.4 均在）
- **结论**：全部 theory 引用文档/源码均真实存在；无理论出处虚构。唯一措辞问题：H01#1 把 abstract L6 与 L8 两句拼成一条 quote。

## 八、纪律与三值

- 只读产品；本审计**仅新增** `evidence_audit.json` 与 `AUDIT.md`；未改动 `highlights.json` / `REPORT.md`；未 spawn subagent。
- 本次审计三值 = **已闭合（程序级）**：81 证据项逐条判定完成，3 项 WEAK 已补强，0 UNSUPPORTED。不宣称亮点结论（价值判断）本身，仅确认其证据链可信。
- 明细（含每项 actual_snippet 与补强原文）见 `evidence_audit.json`。