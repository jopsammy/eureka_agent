# f23 · S-09 · 判定条目（s0402-frontend-triple-gate）

> 作业依据：B1_judge_protocol.md ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象

- 路径：`.opencode/skills/s0402-frontend-triple-gate/SKILL.md`（**f23 对象面 = `.opencode` 单侧**，对齐 f23 spec I2 写面与 checklist §二 S-01..S-18 行的单侧断言口径）；旁参 = `.trae/skills/s0402-frontend-triple-gate/SKILL.md`（Trae canonical，迁移规范定为只读，仅作 pair 对照）。
- 现状摘要（① skill 本体；② 在 eureka 的现行制度地位与文本错位）：

**① skill 本体（体量与合规）**

- 单文件 `SKILL.md`（144 行，无 references/scripts 子件）；frontmatter `name: s0402-frontend-triple-gate`（合规正则 `^[a-z0-9]+(-[a-z0-9]+)*$`）。
- `port_check.py scan` = **GREEN**（0 hard / 0 soft / 0 waived，files scanned: 1 text / 1 SKILL.md）；`port_check.py pair`（trae 源 → opencode 副本）= **GREEN**，3 hunks 全为 Trae→opencode 工具名映射（`AskUserQuestion`→`question`、`TodoWrite`→`todowrite`、`Read/Grep/Glob`→`read/grep/glob`、「TRAE 特化命令」→「opencode 工具约定」）＝协议 §二-2 设计内差异。
- 语义核心：前端改动（UI/渲染）的**顺序化阻断式质量闸门**——Test1 单测 → Test2 E2E → Test3 Mock 回归（顺序固定、不可跳关）+ 证据落盘（固定四文件 + `summary.json` + 结构化成功/失败契约）+ 三值状态（已闭合/未闭合/当前不可判定）+ 失败/缺失即阻断"完成·审查·合流"宣告。

**② 在 eureka 的现行制度地位（活载体）与文本错位**

- **是现行在册制度**（规则体系三处指名引用）：根 `.trae/rules/rules-0.md` 与 `.opencode/rules/rules-0.md` §二-5 同文「三重测试保证：…（顺序固定：单测→E2E→Mock回归，**以s0402为准**，不可跳关）」；双本 rules-1 §阶段→Skill 映射「S5 契约校验 … s0402｜前端变更追加三重测试闸门」+「前端变更**必须通过 s0402 三重闸门**」；模块级 `modules/模块9_IDE监视宿主/AGENTS.md` L58、`modules/模块10_黑盒真相感知/AGENTS.md` L61「前端/UI 触点…走 s0402 三重闸门（单测 → E2E → Mock 回归，顺序固定）」。
- **有连续执行先例与证据目录**：S4.5 期 `test_reports/frontend_gate_T14_20260903/`、`frontend_gate_T15_20260903/`；F7 `test_reports/frontend_gate_G7a_20260913/`；f8 `test_reports/frontend_gate_f8O4_20260914/`；`.trae/documents/test_reports/frontend_gate_T8/T9/T10/T13/…/20260921~20260924` 等。
- **运行口径已被项目修正（但修正不在 skill 正文）**：GN-004 T1 修-3（2026-09-04）「s0402 闸门三视图口径统一（T13/T14 **适用部分**过闸门 + 证据落盘）」；G7a `summary.json` scope_note「本工程 UI 载体为 cherry renderer + 模块8 IDE 面板（**非 Streamlit**）；s0402 按 GN-004 T1 修-3 统一口径执行适用部分：Test1=定向单测…Test2=renderer 全量回归（jsdom），Test3=renderer-browser 全量（playwright chromium 真渲染）+ Mock/dist 消费回归」；T14 `test1_streamlit.log` 槽位内写「[注] 本项目无 Streamlit 前端；Test1 按项目实际执行入口 = vitest 单测…」。
- **文本与现实的三处错位**（改写触发点）：(a) 触发词与固定文件名含 eureka 不存在之物——「Streamlit 页面」「`test1_streamlit.log`」；(b) 证据根 `.trae/documents/test_reports/frontend_gate_…` 与现行证据域惯例（根 `test_reports/**`；AGENTS.md §4.7/§4.15、f24 spec L-I9、f23 tasks §3.3 均以根 `test_reports/` 为准）分歧，实践两处混用；(c) Test2/Test3 槽位语义未映射至 eureka 测试链、未声明与根 AGENTS.md §4.8/§4.9/§4.10/§4.13 的关系——各批次各自解释（T14：Test2=jsdom 全量、Test3=browser+mock；2026-09-21 批：Test2=MDLT 实机探针、Test3=build+消费链），「适用部分」口径仅存于归档文档。

## 二、判定

- **处置码**：**D2（改写）**——语义保留、内容改写以适配 eureka（单文件）；落地方案见 §三（执行期落）。
- **理由**：

  1. **能力定性 = 保留对象（非退役）**：s0402 的三重闸门程序在 eureka 是**规则体系指名引用 + 多批次持续执行**的活制度（§一-②证据链）；S-00 intake 退役核查 0 例、本对象不在 11 非 AC 外源清单 ⇒ 排除 D5/D7；非 `public/**`/`.anchors/**` 锁死面 ⇒ 排除 D6；非集群协同语义 ⇒ 排除 D4。

  2. **D3 检验不成立（对任务要点「测试体系是否已承载三重闸门语义」的完整回答 = 部分承载，且承载物为互补规范而非替代机制）**：
     - **运行时层无承载**：madoka 侧 `modules/模块3_控制面闸门/madoka_compiler.py` 职责 = 资源边界声明 → per-agent permission ruleset 编译（自述「声明解析 + per-agent permission 编译」），**无任何测试门禁机制**；Homura = `.anchors/**` 状态写入；eureka agent 全局 prompt（`~/.config/opencode/opencode.json` → `agent.eureka.prompt`）内容为治理上交/锚点协议，**不含前端闸门内容**。⇒ 「固化进 madoka/homura 运行时机制」无事实基础。
     - **AGENTS.md 方法论层为互补而非替代**：§4.8（渲染层环境事实与 mock 三行为差异）/§4.9（主进程 alias 替身）/§4.10（L0–L5 过饱和策略）/§4.13（双通道闸门：通道 A + 通道 B）管的是**全工程测试环境方法论与饱和度/机测闸门**；s0402 管的是**前端触点的有序闸门程序与证据格式**（单测→E2E→Mock 顺序固定、四固定证据、三值状态、阻断"完成·审查·合流"宣告）——AGENTS.md 未写出该程序；且现行规则体系**反向指名**「以 s0402 为准」（rules-0 §二-5）/「必须通过 s0402 三重闸门」（rules-1）——即规则对 skill 是**指向性依赖**，若判 D3「降级为投影或退役」将使这些引用悬空、前端证据格式与槽位契约失去载体。⇒ 无「固化 + 投影/退役」成立条件。
     - **部分承载的实证**：Test1/Test2/Test3 的**执行链**已由 eureka 基建承载（cherry vitest `main`/`renderer-browser` 等 project、modules 模块8·9·10 vitest、cherry `test:e2e`（Playwright）在册），此即「改写映射段」的依据（§三 变更 E），但不构成 D3。

  3. **D1 检验不成立（非 micro-fix 级）**：文本与现实的三处错位均为**内容级**（触发词 L3/L15、固定文件名 L46-49/L57-61/L86/L122/L132、证据根 4 处、缺 eureka 测试链映射段与 §4.8/§4.13 关系声明）；且运行口径（修-3「适用部分」）**只存于 `.trae/documents/` 归档**、不在 skill 正文（单点依赖）。「语义已适配、原样保留 + 必要 micro-fix」不满足 ⇒ 唯一择一后余码逐一排除（见理由 1/2/4）⇒ 落 **D2**。

  4. **改写保留清单（语义核心不动）**：顺序固定/不可跳关；任一闸门失败·缺失·无法运行即阻断"完成 / 审查 / 合流"宣告；四槽位证据缺一不可、禁等价证据替代；三值状态协议与 `PASSED/FAILED/当前不可判定` 映射；结构化成功/失败输出契约字段；GN-004 touchpoints；fallback/escalation（缺测试不得解释为自动通过）。

  5. **改写适配方向（eureka 化）**：(a) 载体词表 Streamlit → eureka 前端载体（cherry 渲染层 / 模块8 IDE 面板 / 模块9·10 前端触点）；(b) 证据域 → 根 `test_reports/frontend_gate_<批次tag>_YYYYMMDD_HHMMSS/`（现行证据域惯例；历史 `.trae/documents/test_reports/` 存量**不迁移、不改写**）；(c) 四固定文件改为槽位语义名（`test1_unit.log`/`test2_e2e.log`/`test3_mock_checklist.md`/`summary.json`，多套件原始日志作附加文件）；(d) 显式映射 eureka 测试链（Test1=vitest 定向/全量〔cherry main、renderer-browser、modules 模块8·9·10〕；Test2=真渲染 E2E〔renderer-browser 真实 Chromium = 本工程 E2E 层——T15/G7a 口径；具备 cherry `test:e2e` 覆盖时首选独立 e2e〕；Test3=Mock 回归〔§4.9 alias 替身 + 模块8 dist/alias 消费清单〕）；(e) **指针式**声明与 §4.8（renderer 测试只走 renderer-browser；jsdom 数字不得作闸门证据〔模块10 AGENTS.md 先例〕）、§4.9、§4.10、§4.13（本 skill = 前端触点机械闸门〔通道 A 前端子集〕，涉行为系统时追加通道 B MDLT，两闸门叠加、不替代）、§4.16（单次测试与装置时限）的关系——**只加指针、不复制正文**（防两点漂移）；(f) 把修-3「适用部分」口径与 f8/f9 先例写进正文（消解"口径只在归档"的单点依赖）。

  6. **与 AGENTS.md 方法论是否重复（任务特问）**：**不重复、不冲突**——分工为「§4.8/4.9/4.10：全工程测试环境与方法论/饱和策略」×「s0402：前端触点的闸门程序与证据格式」；现行的交叉引用（模块10 AGENTS.md「走 s0402 三重闸门」×「jsdom 数字不得当闸门证据（§4.8）」）即分工在案之证。改写须**保持该分工**（指针式引用），不得把 §4.8-§4.13 正文搬入 → 改写稿按此执行。

- **证据**：
  - S-00 intake `skill_intake.md` §2.1 第 9 行（s0402 = AC·s矩阵；正文引用 `.trae/documents/` 证据落盘规范）。
  - topology §3.2 S-09 行（「当对 s0402 作唯一处置（前端三重闸门），应落地」）；tasks.md 台账 L3-S-09 行（L81）。
  - `rules-0` 双本 L25（§二-5「以s0402为准」）；`rules-1` 双本 L38/L42（S5 映射「前端变更必须通过 s0402 三重闸门」）。
  - `modules/模块9_IDE监视宿主/AGENTS.md` L58；`modules/模块10_黑盒真相感知/AGENTS.md` L61（jsdom 数字不得当闸门证据）。
  - `.trae/documents/20260904_模块0_S4.5GN004审查记录归档.md` L16（修-3：「s0402 闸门三视图口径统一（T13/T14 适用部分过闸门 + 证据落盘）」）。
  - `test_reports/frontend_gate_G7a_20260913/summary.json`（scope_note：非 Streamlit；适用部分三闸映射；「顺序 Test1→Test2→Test3 未跳关」）；`test_reports/frontend_gate_T14_20260903/test1_streamlit.log`（「本项目无 Streamlit 前端」）与 `summary.json`（Test2/Test3 槽位映射）；`.trae/documents/test_reports/frontend_gate_20260921_195700/summary.json`（Test2=MDLT 实机探针 / Test3=build+消费链的另一映射先例）。
  - `.trae/specs/f8-delegation-presentation/spec.md` L77/L104（闸门 2 无条件「如实登记未跑、不得伪装」）；`.trae/specs/f9-blackbox/checklist.md` L66-67（T8 同口径）。
  - 本次实测（2026-10-16）：`port_check.py scan` = GREEN；`pair` = GREEN（3 hunks 全映射）；对象目录递归枚举 = 1 文件。
  - 反证（D3 排除）：`modules/模块3_控制面闸门/madoka_compiler.py` 文件头（permission 编译职责）；`~/.config/opencode/opencode.json` agent.eureka/GN-004/Geass/Homura 段（prompt 与 permission，无关测试门禁）。
  - 承载面清单：`cherry-studio-v1.9/vitest.config.ts`（projects：main / renderer / renderer-browser / scripts / aiCore / shared…）；`cherry-studio-v1.9/package.json` scripts（`test:e2e` = `pnpm playwright test`）；`modules/模块8_IDE协同面/vitest.config.ts`、`modules/模块9_IDE监视宿主/vitest.config.ts`、`modules/模块10_黑盒真相感知/vitest.config.ts`。
  - 根 `AGENTS.md` §4.8/§4.9/§4.10/§4.13/§4.16（方法论与双通道闸门）；f24 spec §6.2 L1（模块8·9·10 + cherry + renderer-browser）、L-I9（证据域 `test_reports/**`）。

## 三、落地计划（草案 · 本任务不执行）

- **动作**：**改写**（D2；单文件；执行期由主线在 V-f23-4 授权后落地）。
- **拟写文件清单**：`.opencode/skills/s0402-frontend-triple-gate/SKILL.md`（唯一；`.trae/skills/` 侧不在 f23 写面，见 §五-1）。
- **变更内容（diff 级）**：

  **变更 A｜frontmatter description（L3）**
  - old：`…当任务触碰 UI、前端渲染、Streamlit 页面、终端展示或 Mock 交互路径，…`
  - new：`…当任务触碰 UI、前端渲染（IDE 面板 / Electron 渲染层）、终端展示或 Mock 交互路径，…`（其余逐字保留；四因子召回结构不动）

  **变更 B｜Trigger（L15）**
  - old：`- 当前变更涉及 Streamlit 页面、Tab、渲染逻辑、终端输出渲染、状态代理或 Mock 模式路径。`
  - new：`- 当前变更涉及 eureka 前端载体（cherry 渲染层 / 模块8 IDE 面板 / 模块9·10 前端触点）：Tab、monaco/xterm 交互、渲染逻辑、终端输出渲染、状态代理或 Mock 模式路径。`

  **变更 C｜证据根（L21 / L32 / L57 / L85 共 4 处）**
  - old（token）：`.trae/documents/test_reports/frontend_gate_YYYYMMDD_HHMMSS/`
  - new（token）：`test_reports/frontend_gate_<批次tag>_YYYYMMDD_HHMMSS/`（工程根证据域；命名兼容既有先例 `frontend_gate_T14_20260903` / `frontend_gate_G7a_20260913`）

  **变更 D｜四固定文件 → 槽位语义名（L45-49 / L57-61 / L86 / L132；另 L122 触发语义词表）**
  - old：`test1_streamlit.log`、`test2_playwright.log`、`test3_mock_checklist.md`、`summary.json`
  - new：`test1_unit.log`、`test2_e2e.log`、`test3_mock_checklist.md`、`summary.json`
  - 同段落增补半句：多套件原始日志以附加文件并列（如 `test1_<suite>.log`），**不得**以附加文件替代四槽位；缺任一槽位（或槽位无「不适用/未跑 + 判据」登记）仍直接判未闭合。
  - L122：`'前端 / UI / Streamlit / Playwright / Mock 回归 / 三重闸'` → `'前端 / UI / IDE 面板 / Playwright / Mock 回归 / 三重闸'`。

  **变更 E｜新增「eureka 适配」内容（Context 段追加 3 条 bullet + fallback_and_escalation 追加 1 条）**
  - 追加①（Context）：`- **eureka 测试链映射**：Test1 = vitest 单测（cherry \`main\` / \`renderer-browser\` 与 modules 模块8·9·10 各 project 定向或全量）；Test2 = 真渲染 E2E（renderer-browser 真实 Chromium 即本工程 E2E 层〔T15/G7a 口径〕；情景具备 cherry \`test:e2e\`（Playwright）覆盖时首选独立 e2e）；Test3 = Mock 回归（AGENTS.md §4.9 alias 替身 + 模块8 dist/alias 消费清单）。`
  - 追加②（Context）：`- **证据规范与双通道关系**：renderer 测试以 renderer-browser 为准、jsdom 数字不得作闸门证据（根 AGENTS.md §4.8；模块10 AGENTS.md 先例）；本 Skill = 前端触点的机械闸门（通道 A 前端子集）——触点涉行为系统（agent/会话/治理/黑盒）时，按根 AGENTS.md §4.13 追加通道 B 机械活测，两闸门叠加、本 Skill 不替代通道 B；单次测试与装置按 §4.16 资源护栏。`
  - 追加③（Context）：`- **本工程先例**：闸门与证据按「适用部分」执行（GN-004 T1 修-3，2026-09-04；T13/T14/T15/G7a 先例）。`
  - 追加④（fallback_and_escalation 末条）：`- **适用部分口径**：某闸门在本工程结构性不适用或无可控条件时，如实登记「不适用 / 未跑 + 判据」，并在 \`summary.json\` 与承接清单显式联动（交人类活测或更高层准入；先例 f8/f9 T8）；伪造槽位、留空或用等价证据替代固定槽位，仍直接判未闭合。`

  **变更 F｜其他引用同步**：L30（Context 三重闸定义句）「Mock 回归」后加括注 `（eureka 映射见下）`；其余段落（State Protocol / hc3_handoff / ec7_trigger_gate / ec6_minimum_explanation / gn004_touchpoints / installability_validation / validation_record_format）语义不变，仅随变更 C/D 的 token 同步。

- **执行前置**：
  1. **改前快照**（topology §八 S-01..S-18 行：回退 = 现行对应 skill）：现态落 `test_reports/f23/snapshots/`（建议含 SHA256）。
  2. **V-f23-4**（受保护写面写前授权）：本对象写面 = 受保护写面（`.opencode/skills/**`，f23 三写面之一）；按 B1 协议 §四「落地在 V-f23-4 授权后由主线统一调度」→ `ec7_action_gate` → L3 授权后执行。
  3. **s0401 写前闸门**判定 + 落地留痕（rules-6 变更档或 f23 批次留痕）。
  4. **同批无冲突**：本 WP 写面 = 单文件；S 路其余 WP 各写各目录（topology §四 E7 并行边）。

## 四、复算方式

```powershell
# ① 现状复算（只读；本次实测 2026-10-16）
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py scan .opencode/skills/s0402-frontend-triple-gate    # 期望 GREEN（0 hard/0 soft/0 waived）
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py pair .trae/skills/s0402-frontend-triple-gate .opencode/skills/s0402-frontend-triple-gate    # 期望 GREEN（hunks 全为映射类）
Get-ChildItem .opencode/skills/s0402-frontend-triple-gate -Recurse -File    # 期望 = 1（SKILL.md）

# ② frontmatter 合规（checklist C-f23-3）
Select-String -LiteralPath .opencode/skills/s0402-frontend-triple-gate/SKILL.md -Pattern "^name: s0402-frontend-triple-gate$"    # 期望 1 命中

# ③ 落地后复算（执行期）
Select-String -LiteralPath .opencode/skills/s0402-frontend-triple-gate/SKILL.md -Pattern "Streamlit|test1_streamlit|\.trae/documents/test_reports"    # 期望 0 命中
Select-String -LiteralPath .opencode/skills/s0402-frontend-triple-gate/SKILL.md -Pattern "renderer-browser|test_reports/frontend_gate"    # 期望 ≥1 命中（映射段在案）
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py scan .opencode/skills/s0402-frontend-triple-gate    # 期望仍 GREEN

# ④ 引用完整性（落地后；本对象名称未改）
Select-String -LiteralPath .opencode/rules/rules-0.md -Pattern "s0402"    # 期望 ≥1（§二-5 引用仍有效）
Select-String -LiteralPath .opencode/rules/rules-1.md -Pattern "s0402"    # 期望 ≥1（S5 映射仍有效）
```

- **闭合信号对账（checklist §二 2.2 S-01..S-18 行）**：「每 skill：1 条唯一处置 ∈ {D1..D7}」= 本条 D2（唯一）✅；「frontmatter 合规 + 无残留」= ①② 现状已证 GREEN ✅；「落地」= §三 草案（执行期落，复算 ③）。
- **独立闭合判据对账（topology §3.2 S-09 行原文）**：「当对 s0402 作唯一处置（前端三重闸门），应落地，以便按判定项复算核对」——处置 = D2（唯一）；落地 = 单文件改写（§三，执行期）；复算 = ③ ✅。

## 五、遗留与观察

1. **skills 两侧问题（`.trae` canonical / `.opencode` 派生；供主线知悉）**：本对象在 `.trae/skills/` 亦有同源体（27 件之一；迁移规范 §0 定 `.trae/**` canonical 只读、改写只发生在 `.opencode` 派生副本）。D2 落地后两侧差异 = 工具名映射 + eureka 适配（新增类差）。f23 S 路对象面 = `.opencode` 单侧（f23 I2 写面），**本 WP 不动 `.trae` 侧**；若上游要求 skills 两侧语义对齐（类比 rules I6 双本），须另批裁决（不在本 WP 写面）。
2. **`acp-skill-creator-6-1` 四因子指南样例引用（供 S-17 知悉）**：`references/description-four-factor-guide.md` 以 s0402 description 为 F1 正例（引「前端/UI/**Streamlit**/Playwright/Mock回归/三重闸」）。变更 A 落地后该引例的技术栈词与现稿不一致（principle 不变、样例词更新）——属 S-17 对象面事项，本 WP 只登记不处置。
3. **证据根标准化选择（供 f24/主线核对）**：变更 C 取「根 `test_reports/`」为现行证据域（对齐 AGENTS.md §4.7/§4.15、f24 L-I9、f23 tasks §3.3）；历史 `.trae/documents/test_reports/` 存量不迁移不改写（原文保真）。该选择为改写稿的落地方向；若主线裁示保留 `.trae/documents/test_reports/`，将变更 C 的 new token 回替即可（其余 diff 不受影响）。
4. **历史口径差异登记（供 f24 映射消费）**：同一槽位存在多种历史映射（T14：Test2=jsdom 全量 / Test3=browser+mock；2026-09-21 批：Test2=MDLT 实机探针 / Test3=build+消费链）；且 G7a 以 jsdom renderer 全量作过 Test2 证据，与模块10 AGENTS.md（现行）「jsdom 数字不得当闸门证据」相抵——改写后按**现行规范**（§4.8/模块10 先例）收敛；历史证据不重写，供 f24 映射表「动作/坑」条目参考。
5. **与 f24（全局双通道测试套装）交界标注**：① f24 通道 A 基线覆盖的 L1 层「modules + 模块8·9·10 + cherry main/scripts/shared/aiCore + renderer-browser」＝本 skill Test1/Test2/Test3 的实际执行链——改写后口径应与 f24 判据一致（jsdom 证据禁令、证据域根）；② f24 映射表「所有人类和 MDLT 做过的动作」可含 s0402 闸门历史（T13/T14/T15/G7a/f8-f9 证据目录）作来源条目；③ 本 skill = 通道 A 前端子集，f24 通道 B（MDLT）与其叠加关系已在改写稿（变更 E 追加②）声明——供 f24 C-f24-5 复用索引与协调边界声明参照。
6. **V 门挂载与悬空项**：非 D4/D5 ⇒ 不挂 V-f23-2 / V-f23-3；落地挂 **V-f23-4**（受保护写面写前授权，逐次触发）+ s0401。悬空请示 = 无；非阻断级方向选项 = §五-3（已给推荐与回替路径）。
