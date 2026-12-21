# GN-004 独立审查结论 · S5「实现工艺锚点更新与剪枝」本批

> 审查类型：T3 交付前独立审查（只读；未修改任何被审文件）
> 审查时间：2026-11-04
> 审查者：GN-004 独立审查代理
> 审查对象：`.trae/documents/工艺锚点族/10_机器活测与对账手册.md` 的 §B-增补14（F21-B-78~B-84）+ 本轮剪枝 + 方案/证据目录
> 方法：独立读取原文 + 改前快照逐行对照 + 证据指针逐条 `Test-Path` + 关键 JSON/源码复核 + 独立运行 `craft_audit.py --selftest` 与 `zero_loss_check.py`

---

## 一、六字段审查协议

### 1. 审查对象

本批「实现工艺锚点更新与剪枝」的交付物整体：

- 方案/变更档：`.trae/documents/20261104_模块0_工艺锚点更新与剪枝方案.md`
- 族册（改后）：`.trae/documents/工艺锚点族/10_机器活测与对账手册.md`（1571 行 / 279,105 B）
- 族册改前快照：`test_reports/craft_anchor_review_20261104/pre_snapshot/10_机器活测与对账手册.md`（1491 行 / 262,487 B）
- 证据目录：`test_reports/craft_anchor_review_20261104/`（README / audit.json / audit.md / audit_post_family.json / audit_post_family.md / zero_loss_check.py）
- 规范正本：`.trae/rules/rules-8.md`；工艺专册：`.opencode/skills/anchor-purification/references/craft-anchor-purification.md`

### 2. 读取实体（独立读取，非执行者摘要）

**计划/族册/证据**

- `.trae/documents/20261104_模块0_工艺锚点更新与剪枝方案.md`（全文 120 行）
- `.trae/documents/工艺锚点族/10_机器活测与对账手册.md`：头部 (a)~(f)（L1~L130）、§一（L133~L145）、§二·5（L151~L164）、F18-B-4/B-5（L837~L851）、F21-B-2（L902~L909）、F21-B-36（L1179~L1183）、F21-B-50（L1312~L1316）、F21-B-77 证据行（L1495）、§B-增补14（L1500~L1555）、册内归档区 A-01（L1559~L1571）
- `test_reports/craft_anchor_review_20261104/pre_snapshot/10_机器活测与对账手册.md`（全文逐行对照）
- `test_reports/craft_anchor_review_20261104/README.md`、`audit.json`（解析 summary/clues）、`audit_post_family.json`（解析）、`audit_post_family.md`、`zero_loss_check.py`
- `.trae/rules/rules-8.md` §四效力原理、§五施工准则（5.2/5.6）、§七晋升机制
- `.opencode/skills/anchor-purification/references/craft-anchor-purification.md`（全文）

**源码/运行证据（抽核）**

- `cherry-studio-v1.9/src/main/index.ts`（L115~L134，CDP 端口 env 化）
- `cherry-studio-v1.9/electron.vite.config.ts`（L171~L190，monaco alias）
- `modules/模块3_控制面闸门/submission_store.py`（L286~L292，`_apply` 序列校验）
- `modules/模块0_核适配层/u0_http_bridge.py`（L3783/L3804/L4495，kernelChannel/sseClientBusy）
- `modules/模块3_控制面闸门/data/quarantine/duplicate_20261104_052846.jsonl` + `.bak_20261104_052846`（字节/哈希）
- `test_reports/f26/w1/bridge_restart.json`
- `test_reports/f25/runtime_20261104/README.md`、`channelB_half_live.py`（L270~L347）、`channelB_half_live_r1~r8*.json`、`archive_instrument_premature/`
- `test_reports/f25/k6_channelB_20261103/k6b_run.py`（注入配方标记）
- `test_reports/f25/k6_full_test_20261103/README.md`（L155~L174）
- `test_reports/f28/w1/clean2_20261103/README.md`（L76~L80）、`mdlt_dev26.py`、`mdlt_dev26.json`、`rollback_drill.json`、`rollback_drill2.py`
- `test_reports/f34/w1/t3_strict_20261103/fix_r3_live_strict.json`、`guard_map_strict.json`、`assemble_verdicts.py`
- `.trae/documents/20261103_模块0_f34T3逐层证据与fallback门.md`（L115~L116）
- `.trae/documents/20261104_模块3_提交账本乱序修复与桥重启.md`、`.trae/documents/20261102_模块0_共享桥8770受控重启协同通告.md`
- `current-note.md`（2026-11-04 相关段，Grep 定位）

**运行信号（本次独立执行）**

- `python test_reports/craft_anchor_review_20261104/zero_loss_check.py` → `ARCHIVED_EXACT_PRESENT=True`、`REACT_OLD_BODY_EXACT_PRESENT=True`
- `python .opencode/skills/anchor-purification/scripts/craft_audit.py --selftest` → `结论 OK 断言 16 失败 0`（RC=0）
- SHA256/字节/字符/行数独立复算（见核心证据）

### 3. 核心证据

#### 3.1 剪枝零丢失（对照改前快照）

- 独立复算体量：**PRE** 262,487 B / 145,396 chars / 1491 lines / SHA256 `72BF7FFCBBBA0818CD30F292DEA138D2D1343E40BB290977ACEB42374A5DA2BD`；**POST** 279,105 B / 155,330 chars / 1571 lines / SHA256 `482E6273C006F03AD58E3242A97615E1734B51D05912132BCC28D267C8DAFCA1`。与方案/README 一致。
- **A-01 原文保真**：独立以唯一串检索（`9333 为 `+反引号+`index.ts:117`+反引号+` **硬编码、无环境变量口**——多 dev 实例无法各自持有 CDP 通道`）在 POST 命中；`zero_loss_check.py` 抽取原 bullet 长度 323 并判 `ARCHIVED_EXACT_PRESENT=True`。A-01（L1563~L1571）含原文整行及原「失效条件」尾句。
- **React 19 旧表述保真**：独立抽取 pre L156 的 bullet body（230 chars，含尾句「不得用它收口」）在 POST 命中；POST L158 以「旧表述引文：「…」」完整引用，L159 保留历史现象子条；L160 保留 isSendDisabled 锁。
- **无静默删除**：pre 非空行 1085，逐行精确对照仅 **3 行**不在 POST 逐字出现：pre L155（React 失效面引导句）、pre L156（React 旧 bullet）、pre L1488（F21-B-77 证据行）。三者均有对应处置：L155/L156 由 L158 更正段替代且旧 body 全文引文保留；L1488 在 POST L1495 仅插入「`out/*.json` 相对 `test_reports/f21/r15/m3/`，2026-11-04 补注」，旧剩余串（1146 chars）经独立校验仍完整保留。**无第四处删除/改写**。
- 结论：剪枝层满足 rules-8 §5.6④（失效移册内归档区、原文保留、原位指针）与 §5.6②（改写留旧表述引文）。

#### 3.2 失效判定

- **9333 硬编码条**：`cherry-studio-v1.9/src/main/index.ts` L120~L128 现为 `resolveServicePort('cdp')` + `app.commandLine.appendSwitch('remote-debugging-port', …)`，注释明确「EUREKA_CDP_PORT > offset + base(9333) + free_scan」；E59 变更档 `.trae/documents/20261002_模块0_端口谱集中化与可偏移E59.md` 存在。原条前提确已消失，归档成立。
- **React 19 失效面**：`test_reports/f25/k6_channelB_20261103/k6b_run.py` 明确「L2 注入：原生 setter + input + Enter，注入回读 nonce」；`test_reports/f28/w1/clean2_20261103/mdlt_dev26.py` 存在；f37 注入类证据目录存在。口径更正成立，且未误删 isSendDisabled 失效面②。
- **F21-B-2 漂移注**：`electron.vite.config.ts` 当前键确为 `monaco-editor/languages/definitions/markdown/register.js` / `…/markdown.js`（约 L174~L186），目标文件位于 `modules/模块8_IDE协同面/node_modules/monaco-editor/esm/vs/languages/definitions/markdown/`（`register.js` 269 B、`markdown.js` 6646 B，均存在）；「monaco 已迁入模块8」成立。
- **F18-B-4 / F18-B-5**：POST L843 / L851 已补 `失效条件`（并标注 2026-11-04 补标）；craft_audit post 对族册 L3=0 与此一致。

#### 3.3 证据指针可达性（新条目逐条）

以下指针均 `Test-Path=True`（相对工程根，除注明者）：

- B-78：`.trae/documents/20261104_模块3_提交账本乱序修复与桥重启.md`；`modules/模块3_控制面闸门/data/quarantine/duplicate_20261104_052846.jsonl`；`.bak_20261104_052846`（1,664,996 B / SHA256 `2098261A5DDE7BBA681B1E98C407F1D82D623D50AE9A94D496F8EA375AFF7507`，与条目 `2098261a…7507` 一致）。`submission_store.py:292` 确为 `if event["sequence"] != version + 1:`。
- B-79：`.trae/documents/20261102_模块0_共享桥8770受控重启协同通告.md`（L19 `ESTABLISHED = 0`；L32~L33 PID 12320→39560、`kernelChannel=up`）；`test_reports/f26/w1/bridge_restart.json`（old 12320 / new 39560 / healthz 200 / 首读 `kernelChannel:"unknown"` / owners 4096·23333 不变 / verdict green）；`u0_http_bridge.py:3783/3804/4495`。
- B-80：`test_reports/f25/runtime_20261104/README.md` L97~L100（`step-finish:tool-calls` 非终态、归档 `archive_instrument_premature/`）；`archive_instrument_premature/attempt2_channelB_half_live.json` 存在；`channelB_half_live.py` L34 `_DEADLINE_S=240.0`、L35 `_TERMINAL_REASONS`、L320~L328 `finally` 调 `interrupt_session`；`k6_full_test_20261103/README.md` L158~L161 记 newest-first / `finish=tool-calls` / 180–240s 空等 / 归档。
- B-81：`.trae/documents/20261104_模块2_f25计划落盘运行时触发.md`；`test_reports/f25/runtime_20261104/README.md`；`channelB_half_live_r5_bound.json`~`r8_default_thread.json` 均存在；`r8_default_thread.json` 的 `default_thread=true`、`terminal.reason="stop"`、`analysis.reads` 含 `gn004-eurekaspec-review/SKILL.md`。
- B-82：`.trae/documents/20261103_模块0_f34T3逐层证据与fallback门.md`；`fix_r3_live_strict.json`（`evidence_faces.arbitration/kernel_terminal/projection` 齐备；`T3_4.ok=true`、`mismatch=false`、`record_attribution=["guard","failed"]`）；`red_first_strict.py` / `analyze_t3_strict.py` / `run_regression.py` 均存在。
- B-83：`test_reports/f28/w1/clean2_20261103/mdlt_dev26.py` / `.json` / `README.md`；`ui_headers.fork1 == fork2`（`X-Eureka-Idempotency-Key` 同值）、`rewrite` 为 8770→28770、`ledger_fork.rows=1`、`same_child=true`；`red_first_old_bridge.same_child=false`（旧桥红侧）。
- B-84：`test_reports/f28/w1/clean2_20261103/rollback_drill2.py` / `rollback_drill.json` / `.trae/documents/20261104_模块0_f28干净收口桥幂等与回退.md`；`rollback_drill.json` 的 `verdict=true`、`red.fake_pre_equal_current_ok=false`。

#### 3.4 四要素与「越权效力」形式

- 7 条均带：`作用域标签` + `日期` + `证据` + `失效条件`（L1508~L1553），四要素形式齐备。
- 证据均为指针型（文件/JSON/脚本/源码行），非纯叙述；主要证据可复算（哈希/计数/JSON 字段）。
- 但 7 条普遍使用「必须 / 禁止 / 不得」句式。对照 `craft-anchor-purification.md` §二⑤「越权效力：被当合规判据使用（把描述性写成必须/禁止）」——**形式上命中该病**；实质上未见「违反本条即违规」的合规判据句，且族册 (a) 效力声明（L23）明确「不产生违规判定、不得作为合规判据」。故判「形式风险，非实质违反 rules-8 §四②」。

### 4. 结论等级

**警示放行（CAUTION-PASS）**

- 硬红线：**未触发**（无强制结构缺失；无实体证据文件缺失/为空；无绕过预定义闭合信号）。
- **SOFT_BLOCK：1 项（SB-B）** —— F21-B-81 正文的 GN-004 skill 加载判据与其所引 `r8_default_thread.json` 证据矛盾（详见 §三-1）。
- **交付前必修（非硬阻断）：2 项** —— B-84 引 `verdict=true` 时漏记「C8 回退判据未达成」；方案档结果/状态未回填 + 族册 header 悬空指针（详见 §三-2、§三-3）。
- 其余为观察项（§四）。

### 5. 未独立验证项

- 未重跑 53,266 文件的完整 `craft_audit` 全量扫描；仅独立运行 `--selftest`（16/16 PASS）并解析既有 `audit.json` 的 summary/clues，确认其自报计数自洽（1851+7+6+1=1865）。全量扫描的逐文件覆盖度属执行者自报。
- 未重新执行 f25 / f28 / f34 的真实 live 回合；仅核验其落盘 JSON、脚本源码与文档记录，未复现运行态。
- 未在当前运行态复核共享桥 8770 / 核 4096 的 PID 与 healthz（相关进程可能已变化）；B-79 的运行时事实以 `bridge_restart.json` + 协同通告文档为准。
- 未用 git 基线独立证明 `AGENTS.md` 未被修改（仓库当前无可用提交基线）；仅确认族册 header 仍指向本册、方案声明的写面与本批实际改动一致。
- 未逐字节复核 A-01 之外的全部历史条目（以「pre 非空行逐行精确对照」替代；该方法对删除/整行改写敏感，对行内单字符改写同样敏感，故 3 行之外无遗漏）。
- 未独立验证 f37 的注入成功细节（仅确认 f37 注入类证据目录存在）；React 19 更正主要由 k6b_run.py + f28 mdlt_dev26.py 两条独立证据支撑。
- 未验证 post 全树审计的 L3=0（执行者只扫族目录；pre_snapshot 副本保留旧 L3/L2，属历史副本，见观察项）。

### 6. 后续动作

1. **修正 SOFT_BLOCK（B-81）**：按 §三-1 精确改写判据句；修正后复审该条。
2. **补 B-84 限定**：按 §三-2 追加「C8 未达成」限定。
3. **回填状态与结果**：方案档 `status` 由「修复中」推进、勾选 6~8、补实际结果（post 字节/字符/SHA/行数）；族册 header L13 的「注入后见方案结果回填」改为指向 README §七或直接写数值。
4. **补 §C 候选登记**：B-81 / B-84 的原则层建议登记为 `[范式候选]`（仅登记、不晋升），修正「本批无新增 §C」的绝对表述；B-79 / B-80 对 §4.15 / §4.16 规则层内容改为指针（观察项，可下批）。
5. **拆分**：本轮不拆分可接受；但请修正「拆分须改 AGENTS」的理由，并登记下批执行（最小路径见 §五）。
6. 其余观察项可按 §四选择性处置；不影响本批放行。

---

## 二、逐项判定（1~7）

| # | 判定项 | 结论 | 关键依据（文件 + 唯一串/字段） |
|---|---|---|---|
| 1 | 归属是否错（k3/一次性误入） | **通过（附观察）** | 7 条整体均绑定本实现剖面：B-78 `SubmissionStore._apply`、B-79 `kernelChannel`/8770、B-80 opencode replay、B-82 `evidence_faces`、B-83 `X-Eureka-Idempotency-Key`、B-81 本 runtime 派发链、B-84 f28 `routes_removed`。无整条应归 rules/skills 或一次性留痕者。观察：B-81「生产缺省路径必须实跑」与 B-84「判据不得自指」的原则层疑似过 k3，应登记 §C 候选；B-79「精确 PID/不按名/不树杀」、B-80「deadline」已属 AGENTS §4.15/§4.16 规则层，建议改指针而非复述。 |
| 2 | 是否误删/失真（剪枝层） | **通过** | A-01 原文命中（独立唯一串 + 脚本 323 chars）；React 旧 body 230 chars 命中；pre 1085 非空行仅 3 行非逐字（均有对应保留/补注），无第四处删除或语义改写。 |
| 3 | 证据是否充分（四要素/可达/可复算） | **警示** | 四要素齐备；33 个指针均可达；但 B-81 正文与 r8 证据矛盾（SOFT_BLOCK），B-84 漏 C8 限定；B-80 >240s 样本未入 `archive_instrument_premature/` 且 r3/r4 `verdict=已闭合`（需限定）。 |
| 4 | 失效判定是否成立 | **通过** | `index.ts:120-128` 已 env 化（`resolveServicePort('cdp')`）；`k6b_run.py` 原生 setter+input+Enter+nonce；`electron.vite.config.ts:174-186` monaco 键与目标存在；F18-B-4/B-5 失效条件已补。 |
| 5 | L2 假阳性裁定是否成立 | **通过（附观察）** | B-2：被指串为正文示例，真实证据 `test_reports/f21/e1/research_report.md` + `electron.vite.config.ts` 存在；B-36：`probeDual.d.ts` 为产物名，真实文档存在；B-50：条目自注别名，`test_reports/f21/r9/console/t6a_spawn.json` 存在；B-77：`test_reports/f21/r15/m3/out/check_*.json` 四件均存在且已补基准注。观察：B-36 的 `closeout_prep/summary.md` 未写基准目录（应为 `test_reports/f21/`）。 |
| 6 | 拆分结论是否可接受 | **警示（可接受但理由需修正）** | rules-8 §5.6⑥ 只要求「评估 + 留痕 + 理由」，未强制拆分；本批已留痕。但理由③「拆分须改 AGENTS 路由」不成立：保留 `10` 为唯一 AGENTS 指向的索引+核心即可，11~13 作子册，AGENTS 无需改动。post 279,105 B 已达「~300KB」预案线，建议下批执行。 |
| 7 | 效力越权（写成必须/禁止的合规判据） | **警示（形式层）** | 7 条高频使用「必须/禁止/不得」，形式上命中 `craft-anchor-purification` §二⑤；但无「违反本条即违规」句，且族册 (a) 效力声明（L23）在岗。建议在 §B-增补14 归区小结加一句「本条为手法描述，非合规判据」，或把可改的「必须」改为「若不…则…」。 |

---

## 三、SOFT_BLOCK / 交付前必修（精确位置 + 最小修正）

### 1. SOFT_BLOCK（SB-B）· F21-B-81 正文与 r8 证据矛盾

- **位置**：`.trae/documents/工艺锚点族/10_机器活测与对账手册.md` **L1530**（F21-B-81「内容」段）。
- **原文**：「GN-004「skill 是否加载」的观测面 = …断言读到 `gn004-eurekaspec-review/SKILL.md` + 两张 references；…区分口径：`skill 加载`（1/1）与 `full_instrument`（SKILL + 判据卡 + 探针协议卡三件）是两级判据…」
- **证据矛盾**：所引 `test_reports/f25/runtime_20261104/channelB_half_live_r8_default_thread.json` 的 `analysis.loaded = {"skill_md": true, "judge_card": false, "probe_card": false}`、`skill_loaded=true`、`full_instrument=false`；`analysis.reads` 中 gn004 路径只有 `SKILL.md` 1 条。即 **r8 是「skill 加载 1/1」，不是「SKILL + 两张 references」**。正文第一句把 full_instrument 级判据误写成加载级判据，且与本条紧接着的「1/1 vs 三件」两级口径自相矛盾。
- **最小修正**：将该句改为——
  > 「加载级判据 = 读到 `gn004-eurekaspec-review/SKILL.md`（1/1）；`full_instrument` 级 = SKILL + 判据执行卡 + 探针协议卡三件。r8 实测 `skill_loaded=true` / `full_instrument=false`，报告须写明用哪级。」
- **附加**：`test_reports/f25/runtime_20261104/README.md` L92「读取 SKILL.md + 判据执行卡 + 探针协议卡」与 r8 JSON 不一致，建议同步限定为「full_load 级目标；r8 实际仅 SKILL.md」。
- **性质**：SB-B（测试输出与声明矛盾）；非硬阻断，但须修正后本批方可视为闭合。

### 2. 必修 · F21-B-84 漏记「C8 回退判据未达成」

- **位置**：族册 **L1551**（F21-B-84「内容」段末句「修正后 `verdict=true`」）。
- **证据**：`test_reports/f28/w1/clean2_20261103/rollback_drill.json` 同时含 `"verdict": true` 与 `"c8_rollback_criterion_met": false`、`"renderer_full_rollback_demonstrated": false`、`"scope_note": "...renderer full f28 rollback / post-rollback capability smoke is NOT demonstrated."`；`README.md` L80 亦明确「verdict=true（…；C8 回退判据未达成：渲染层 2/6 文件 pre==current、无回退后能力冒烟）」。
- **最小修正**：句末追加——
  > 「（`verdict=true` 仅指该演练的**非空真判据**；`c8_rollback_criterion_met=false`、渲染层全量回退/回退后能力冒烟仍未演示。）」
- **性质**：证据限定缺失（失真风险），非硬阻断；但本条主题正是「反假绿」，漏记 C8 会自我削弱说服力。

### 3. 必修 · 状态/结果回填与 header 悬空指针

- **位置 A**：`.trae/documents/20261104_模块0_工艺锚点更新与剪枝方案.md` **L4** `status: "修复中"`、**L96~L98** 步骤 6/7/8 仍为 `- [ ]`、全文无「实际结果」段（仅第四章「预期效果」）。
- **位置 B**：族册 **L13** 末句「注入后见方案结果回填」——但方案档并无结果回填，形成悬空指针。
- **最小修正**：
  1. 方案档勾选 6/7/8，补实际结果（POST 279,105 B / 155,330 chars / 1571 lines / SHA256 `482E6273…DAFCA1`；A-01/React 零丢失结论；post 审计 L2=4（全假阳性）/L3=0）。
  2. 族册 L13 改为「注入后 279,105 B / 155,330 chars（SHA256 `482E…DAFCA1`；零丢失对账见 `test_reports/craft_anchor_review_20261104/README.md §七`）」。
  3. 步骤 9（GN-004）可在本审查回填后勾选；步骤 10 回填 note 后勾选。
- **性质**：rules-6 结果填写 + rules-5 三段交接（HC-3/SC-3）；交付前必办。

---

## 四、观察项（非阻断）

1. **§C 晋升候选漏登记（归属簿记）**：§B-增补14 归区小结（L1555）称「§C 晋升候选 = 本批无新增（未提出 k3 候选）」。但 B-81「只测注入点 ≠ 测生产缺省路径」与 B-84「判据不得空真/须先红先证」的原则层，换工程/平台仍成立，按 rules-8 §七应登记为 `[范式候选]`（仅登记、不晋升）。建议补登记，而非移出 §B。
2. **规则层复述**：B-79「按精确 PID 停（不按名/不树杀）」与 AGENTS §4.15「跨支线清场禁忌」重复；B-80「deadline/不得无界循环」与 §4.16 v32 重复。建议改为「见 §4.15 / §4.16」指针，保留桥/装置特有增量（k3 第 2 问：讲的是「约束」而非「做法」时应归规范层）。
3. **B-36 证据基准未写明**：L1183 的 `closeout_prep/summary.md` 实际位于 `test_reports/f21/closeout_prep/summary.md`；本次仅给 B-77 补了相对路径注。建议同批补 B-36（及 B-37 的 `r4seed_report.md` 等）的基准目录注，避免下次审计重复误报。
4. **B-80 >240s 样本归档口径**：`channelB_half_live_r2/r3/r4*.json` 的 `elapsed_s≈242`、`terminal.reason=""`、`idle_no_finish=true`，且 r3/r4 `verdict="已闭合"`；`archive_instrument_premature/` 只含 7.8s 的 attempt2 样本。`channelB_half_live.py` L320~L328 确在 finally 调 `interrupt_session`（「会被 abort」有代码依据），但「>240s 样本已归档」不宜由该目录直接背书；建议在 B-80 ③ 注明「r2/r3/r4 为 deadline 样本，r3/r4 的『已闭合』是旧判据的 idle_no_finish 口径，不得当产品绿」。
5. **全树审计的副本噪声**：post 审计只扫族目录（1 file，L2=4/L3=0）；`pre_snapshot/` 副本保留旧 L3（F18-B-4/B-5/F21-B-2）与旧 L2。未来全树复跑会复现这些线索，属预期。建议 README §一 明示「预快照副本 = `test_reports/f21/r18/craft/pre_snapshot/`；本轮 `pre_snapshot/` 为改前副本，不计 post 线索」。
6. **B-2 行号范围**：漂移注写 `electron.vite.config.ts:174-186`，实际 monaco 键约 L177~L183（含注释 L171 起）；范围较宽但可定位，不构成错误。
7. **操作性证据的稳定性**：B-80/B-84 以 `current-note.md` 的「2026-11-04 段」为首要证据之一，属移动状态锚点；建议保留但降为辅助，主证据仍用 JSON/脚本。
8. **审计 selftest 已独立通过**：`craft_audit.py --selftest` 16/16 PASS（RC=0），夹具非恒真；但夹具只出线索，不改变「L2 假阳性需逐条刺探」的口径。

---

## 五、拆分结论与最小合规路径

### 结论

**本轮不拆分可接受**：rules-8 §5.6⑥ 的强制要求是「体量达到数十 KB 级触发按域拆分**评估**，评估结论须留痕（含『无需拆分』理由）」，本批已留痕；且全部条目确属「机器活测与对账」单域，`(c)`/`(e)` 索引提供渐进式披露。故不判违规。

但两点须修正/跟进：

1. **理由③不成立**：方案与 README 称「拆分须同步 `AGENTS.md` 路由，本轮写面禁止改 AGENTS」。若保留 `10_机器活测与对账手册.md` 作为 **AGENTS 唯一指向的索引 + 核心**，把子域移入 `11/12/13`，则 `AGENTS.md` 无需改动。拆分并非必然触发 AGENTS 写面。
2. **体量已到预案线**：post 279,105 B（≈272.6 KiB），距方案自设「~300KB」仅约 21KB；本批已在 README/方案登记为「下批前置」。建议下批执行，不再顺延。

### 最小合规路径（若下批执行）

1. `10_机器活测与对账手册.md` 保留：族规头部 + `(c)/(e)` 索引 + §一/§二核心 + 册内归档区 + 「分册导航」一跳指针；**`AGENTS.md` 仍只指向 10，无需改动**。
2. 新建同域子册（同目录、同 `NN_` 命名）：
   - `11_机器活测_通道A.md`（§B-增补2/3 + 机械化测试工艺）
   - `12_机器活测_通道B与渲染.md`（§B-增补5/9/11/12/13/14 中通道 B/渲染/装置条目）
   - `13_对账与共享面运维.md`（§三/§四 + 桥/账本/重启/多开/资源护栏）
3. 迁移按「域」而非字数；每条保留四要素；`10` 内保留标题级索引与一跳路径。
4. 拆分同批补：改前快照、SHA256/字节/字符对账、`craft_audit` post 复跑（对每个子册）、`(c)/(e)` 索引更新。
5. 若届时确需改 `AGENTS.md` 路由，再按 §4.11/§4.1.1 走人类批准；但这不是拆分的前置必要条件。

---

## 六、最终结论

**警示放行（CAUTION-PASS）**。

- 剪枝与零丢失：**通过**。A-01 原文与 React 19 旧表述均可独立复现；pre 1085 非空行仅 3 行发生受控变更，无静默删除。
- 新条目归属：**整体成立**（7 条均绑定本实现剖面；无整条应出类者）。
- 证据充分性：**1 项 SOFT_BLOCK（SB-B，B-81 正文与 r8 证据矛盾）+ 2 项交付前必修（B-84 漏 C8 限定；方案/header 状态与结果未回填）**。
- 失效判定、L2 假阳性裁定：**成立**。
- 拆分：**本轮不拆分可接受**，但「须改 AGENTS」的理由不成立，且体量已到预案线，建议下批执行。
- 效力越权：**未构成 rules-8 §四② 实质违规**，但「必须/禁止」句式密度偏高，属形式风险。

修正 §三-1/§三-2/§三-3 后，本批可进入交付；§四观察项可在下批或随修正一并处置。
