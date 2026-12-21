# f23 · S-06 · 判定条目（s0203 拓扑化模块拆分 skill）

> 作业依据：B1_judge_protocol.md ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象

- 路径：`.opencode/skills/s0203-topology-based-module-splitting/SKILL.md`（单文件目录，1 文件；trae 源侧 `.trae/skills/s0203-topology-based-module-splitting/` 为迁移对照源、**不在 f23 S 路写面**）
- 现状摘要（**skill 功能定位与体量**）：AC · s 矩阵组件（S3「模块化拆分」阶段→skill 在册，rules-1 映射 s0203）——「模块拆分与编排」方法论 skill：模块边界 / 依赖 DAG / 并行分组 / 串行顺序 / 失败回退锚点 / 命名与 `public/` 边界。**136 行 / 10182 B**；sha256 = `4D42A59C…AF84C`（本 WP 实测）。
  - 平台形态：**已是 opencode 原生**（`question` / `todowrite` / `task` 子代理 / `subagent_type` 统一 `general`）；`port_check scan` = **GREEN**（0 hard / 0 soft / 0 waived；frontmatter 合规）。
  - **语义非对齐点（本判定核心）**：正文含 **5 处「≤2 / ≤3」并行上限残留**（L37 / L56 / L84 / L126 / L133；`MAX_PARALLEL_*` 字面 0 命中——残留为纯叙述句），且落在**规范位置**（Context 策略句 / Action Flow 指令 / **Closure Signals** / validation_record_format 核对字段 / fallback_and_escalation 升级触发）——与现行生效口径相抵（§二-理由 2）。
  - 迁移对照（`port_check pair` trae→opencode）：**GREEN**；hunk = expected-ish ×1（工具词表映射块）+ review ×4（全为残留句内 `parallel-sub-agent`→`task` 子代理的 token 替换，语义未变）——映射类属设计内差异（零写）。

## 二、判定

- **处置码**：**D2（改写）**——语义保留（拓扑化模块拆分/编排方法论），内容改写以适配现行并行口径：**5 处并行上限残留改写为「不设固定并行上限 + 资源余量」**（§三 diff 草案；落地在协议 §四统一授权后由主线执行）。
- **理由**：
  1. **对象性质与活跃性（非退役/非锁死/非外源）**：AC s 矩阵组件（skill intake §2.1 行 6）；**活跃在用**——f27 spec §134 以「s0203 拆分编排」为其产出四锚的编排方法（实测引用）、`工程目录拓扑.md` §二/§214 引用其跨模块协作与并行约束语义（R-02 §五 已核对「无越册引用、无矛盾」）；不在 `public/**` / `.anchors/**` 锁死面 ⇒ 排除 D5/D6/D7。
  2. **语义对齐检验（协议 §二-3）——不等价成立，须处置**：5 处残留为**规范性内容**（closure signal L84 要求「显式写出上限」、validation 字段 L126 要求核对「≤2/≤3 是否写入」、escalation L133 以上限突破为降级触发）——与现行生效口径正面相抵：
     - **(a) 最新人类授权**：2026-10-05 解锁「不再有并行最大数的限制」（`rules-0 §四-4` opencode 侧解锁注记；变更档 `.trae/documents/20261005_模块0_opencode并行上限解锁.md`，实测存在）；
     - **(b) 项目级现行口径**：根 `AGENTS.md` §4.16-3（2026-10-11 修正）：资源护栏**不构成并行度上限**、**不设固定并行数自限**、「能分点即分点」——trae 旧上限之残留与之相抵；
     - **(c) 下位取代注册（三处）**：s5-finalization topology §133 / f24 topology §290 / f27 topology §130 均明载「**s0203 的 ≤2/≤3 一律被 §4.16 取代**」——残留已被工程实践判为过时（此前为调度级登记；f23 拥有 `.opencode/skills/**` 写面，现予载体级对齐）。
  3. **收敛方向仲裁（协议 §二-4）**：「不设固定并行上限」为单方向可定案（解锁 = 生效态）；反方向（保留上限）直接违反 2026-10-05 授权与 §4.16。R-01（同批先例）已就同型「策略状态刷新型」内容判 D2 并确立该方向为 S 路一致性锚点（R-01 §五-3：s0102 L36/L60、s0203 残留「处置（改写 / 保留）应以『不设固定并行上限』口径为准」——**本条判「改写」**，理由见 4）。
  4. **排他性检验（D1 / D3 / D4 排除；D2 唯一落点）**：
     - 非 **D1 零写**：残留非零语义 micro-fix（R-07 之 micro-fix 先例 = 拼写级零语义）——本条若原样保留，skill 的 closure signal / validation / escalation 三条规范机制将与现行规则持续相抵（违反 spec §一 价值判据 2「不存在同一能力两份互相打架的载体」与不变量 I4），且 5 处散落 5 个节，属「策略状态刷新型内容改写」（R-01 同型定性）；
     - 非 **D3**：无 madoka / homura / Geass 运行时机制承载「模块拆分与编排」能力（无固化载体证据）；
     - 非 **D4**：非集群协同语义（承 5）——开发侧单执行者流程方法论；f25 泛化范围明确 = s0101/0102/0103（f25 spec §三 K8 / §七 C1），f23→f25 接口（topology §九）**不含本对象**；与 f25 为方法论邻接而非泛化对象（交界标注 → §五-4）；
     - 非 D5/D6/D7：见理由 1。
  5. **平台形态差异登记（协议 §二-2；零写）**：对象已 opencode 原生，工具名残留 = 0（scan GREEN）；相对 trae 源的全部差异 = 工具词表映射（设计内差异，不要求字节统一）：`AskUserQuestion`→`question`、`TodoWrite`→`todowrite`、`Read/Grep/Glob/SearchCodebase`→`read/grep/glob`、`TRAE 特化命令`→`opencode 工具约定`、`parallel-sub-agent`/`general_purpose_task`→`task` 子代理（统一 `general`）。**本判定不改写任何工具名词**。
- **证据**：
  - skill intake §2.1 行 6（分类 = AC·s矩阵）；R-01 verdict §五-3（S-02/S-06 对象面指引 + 一致性锚点方向）。
  - 本 WP 独立实测（2026-10-16）：
    - `port_check.py scan` → **GREEN**（0/0/0）；`scan` 自带 frontmatter 核验 [ OK ]；
    - `port_check.py pair .trae/skills/s0203-* .opencode/skills/s0203-*` → **RESULT: GREEN**；hunks = expected-ish 1 / review 4（4 个 review 全为残留句内 token 替换）；
    - `port_check.py --selftest` → **13/13 PASS**（器械自检：红/绿双跑夹具全过）；
    - 残留枚举（`最多|上限|不超过|单批|突破|放行`）→ **5 命中 = L37/L56/L84/L126/L133**；`MAX_PARALLEL` → 0 命中；
    - 物理量：10182 B / 136 行 / sha256 `4D42A59CCA52154628552EDA6A310A1DD533E4721E96F8577F3BA7F968BAF84C`。
  - 现行口径件：`.trae/documents/20261005_模块0_opencode并行上限解锁.md`（Test-Path=True）；`rules-0 §四-4` 解锁注记（opencode 侧）；根 `AGENTS.md` §4.16-3；下位注册 = s5-finalization topology §133 / f24 topology §290 / f27 topology §130。
  - 活跃性旁证：f27 spec §134（「→ s0203 拆分编排 → 产出四锚 + note」）；`工程目录拓扑.md` §94/§214（引用在册）。

## 三、落地计划（草案 · 本任务不执行）

- **动作**：**改写**（`.opencode/skills/s0203-topology-based-module-splitting/SKILL.md` 单文件、5 处行级改写；其余零写；**不改工具名**）。D2 **不触发** V-f23-2 / V-f23-3。
- **拟写文件清单**：
  1. `.opencode/skills/s0203-topology-based-module-splitting/SKILL.md`（唯一改写对象）
  2. `.trae/documents/<YYYYMMDD>_模块0_<变更简述>.md`（rules-6 变更档；执行期落，命名由主线定，建议 `20261016_模块0_f23-s0203并行上限残留改写.md`）
  3. `test_reports/f23/snapshots/`（改前快照；执行期落）
- **变更内容（diff 级）**（old = 现文原文；new = 改写草案，语义方向固定、措辞可由主线微调）：

  **① L37（Context）**
  - old：
    ```text
    - 当前 spec 下，后续执行并行默认最多只放行 2 个 `task` 子代理分支；若再细分，也不得突破全局单批并行上限 3。
    ```
  - new：
    ```text
    - 并行不设固定上限（2026-10-05 人类授权解锁；原「默认最多 2 个 `task` 子代理分支、全局不超过 3 个并行分支」上限已移除，见 `rules-0 §四-4` 解锁注记）：能分点即分点、并行最大化利用；实际并行度按资源余量确定（资源护栏见 `AGENTS.md §4.16`）。
    ```

  **② L56（Action Flow #4 首句）**
  - old：
    ```text
    4. 构建依赖 DAG 或等价顺序说明，识别哪些可以并行、哪些必须串行，并把当前默认"最多 2 个 `task` 子代理分支、全局不超过 3 个并行分支"的上限写入编排结果。调度约束：
    ```
  - new：
    ```text
    4. 构建依赖 DAG 或等价顺序说明，识别哪些可以并行、哪些必须串行，并把并行组划分与资源约束（不设固定并行上限；按资源余量取舍，见 `AGENTS.md §4.16`）写入编排结果。调度约束：
    ```
  - （#4 下三条子约束「subagent_type 显式要求 / actual agent id 回填 / 未保护上下文隔离」**保持原样**——现行有效，不改。）

  **③ L84（Closure Signals）**
  - old：
    ```text
    - 并行编排结果显式写出当前默认最多 2 个 `task` 子代理分支，且任何细分不突破全局上限 3。
    ```
  - new：
    ```text
    - 并行编排结果显式写出并行组划分与资源余量依据（不设固定并行上限）。
    ```

  **④ L126（validation_record_format · `依赖与并行核对`）**
  - old：
    ```text
    - `依赖与并行核对`：记录模块命名、`public/` 边界、依赖顺序、回退锚点，以及"默认最多 2 个 `task` 子代理、全局不超过 3"是否被显式写入。
    ```
  - new：
    ```text
    - `依赖与并行核对`：记录模块命名、`public/` 边界、依赖顺序、回退锚点，以及"并行组划分 + 不设固定并行上限（按资源余量）"是否被显式写入。
    ```

  **⑤ L133（fallback_and_escalation）**
  - old：
    ```text
    - 若拆分结果要求超过 2 个 `task` 子代理才能成立，或任何设计突破全局单批上限 3，必须先降级为更小并行组或串行，再决定是否请示。
    ```
  - new：
    ```text
    - 若并行编排将超出资源余量（spawn 门不满足 / 资源趋势恶化，见 `AGENTS.md §4.16`），先缩小并行范围或串行化，再决定是否请示。
    ```

- **执行前置**（全部为执行期要件；本任务不执行）：
  1. **改前快照**：现对象落 `test_reports/f23/snapshots/`（记录 sha256 `4D42A59C…AF84C` / 10182 B / 136 行）；
  2. **统一落地授权**：按协议 §四「落地在 V-f23-4 授权后由主线统一调度」执行；`.opencode/skills/**` 系 spec §七 受保护写面，落地前过 `ec7_action_gate` + s0401 写前闸门；
  3. **rules-6 变更档**：落地留痕（关联文件清单 + 实际 diff + 落地后 sha256/行数回填）；
  4. **落地后复算**：§四 ①③ 复跑（scan 仍 GREEN；残留断言 0 命中）；pair 复核（4 个残留句 token hunk 将因行改写变为内容差异——属本次改写的预期变化，登记即可）；
  5. **同批并行**：与本 WP 同批他项仅 E7 并行边；本 WP 写面 = 单文件，无并发写冲突。

## 四、复算方式

（对齐 checklist §二「S-01..S-18」行：每 skill = 1 条唯一处置 + 落地 + frontmatter 合规 + 无残留；均本次实测口径，落地后复跑）

```powershell
# ① 官方闭合信号命令：scan（frontmatter + 工具名残留；期望 GREEN）
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py scan .opencode/skills/s0203-topology-based-module-splitting
#   实测（2026-10-16）：GREEN（0 hard / 0 soft / 0 waived）；frontmatter [ OK ]

# ② 迁移对照：pair（trae 源 → opencode 副本；期望 GREEN）
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py pair .trae/skills/s0203-topology-based-module-splitting .opencode/skills/s0203-topology-based-module-splitting
#   实测（2026-10-16）：GREEN；hunks: expected-ish=1 review=4（4 review 均为残留句内 token 替换）

# ③ 并行上限残留清零断言（落地后；期望 0）
python -X utf8 -c "import re; t=open(r'.opencode/skills/s0203-topology-based-module-splitting/SKILL.md',encoding='utf-8').read(); print(len([l for l in t.splitlines() if re.search(r'最多|上限|不超过|单批|突破|放行', l)]))"
#   实测（2026-10-16，落地前）：5（L37/L56/L84/L126/L133）——天然红侧：断言 ==0 当前为假，判据可红已证

# ④ 器械自检（红/绿双跑夹具；期望 13/13 PASS）
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py --selftest

# ⑤ 物理量基准（现状；落地后用于变更档回填）
python -X utf8 -c "import hashlib; b=open(r'.opencode/skills/s0203-topology-based-module-splitting/SKILL.md','rb').read(); print(len(b), hashlib.sha256(b).hexdigest())"
#   实测（2026-10-16）：10182 4d42a59cca52154628552eda6a310a1dd533e4721e96f8577f3ba7f968baf84c
```

- **闭合信号对账**（checklist §二 S-01..S-18 行）：唯一处置 = **D2** ✓ ｜ 落地 = 上述 5 处改写（执行期）｜ frontmatter 合规 = scan [ OK ] ✓ ｜ 无残留 = scan GREEN（工具名 0）+ 残留断言落地后 0（§四③）✓。
- **独立闭合判据对账**（topology §3.2 S-06 行原文）：「对 s0203 作唯一处置（拓扑拆分），应落地，以便按判定项复算核对」——唯一处置 = D2；落地 = §三 5 处；复算 = 上式 ✓。
- **红先证（两跑制）**：③ 之断言——RED（落地前实跑 = 5，≠0）已实证可红；GREEN（落地后复跑 = 0）待执行期。**器械自检**：④ 13/13 PASS + ①/② 实跑输出（观测动作确实发生）。

## 五、遗留与观察

1. **S-02 一致性锚点联动**：s0102 同型残留（R-01 §五-3 引 L36/L60）属 S-02 对象面——本条判定确立方向（**D2 改写至「不设固定并行上限 + 资源余量」**）为其一致性锚点；若 S-02 判定与本文不一致，**B1 收口（CP-f23-1）须对账归因**（I4 无未归因分歧）。
2. **P-05 连带残留（格式件 · B2 批）**：实测同型残留另见 2 处（均在 P-05 写面）——`S阶段_spec模板.md` L30、`工程目录拓扑.md` L214（「单批上限 2、全局上限 3」句式；`S阶段缝接表.md` = 0 命中）。**不在 S-06 落地范围**，供 P-05 按同口径处置（否则收敛后格式件与 skill 口径再度分叉）。
3. **trae 源侧同残留（写面外）**：`.trae/skills/s0203-*/SKILL.md` 同 5 处残留（pair 的 4 个 review hunk 即其镜像）；f23 S 路写面 = `.opencode/skills/**`（spec §五 产出 3 / checklist §二 单侧断言口径）⇒ **trae 源侧不在本落地范围**；供 S-18（迁移器）与终检知悉——若未来重跑迁移，须避免旧残留回流。
4. **f25 交界标注（供 f25 参考 · 任务要点）**：
   - **无接口边**：f25 输入契约（f25 spec §五）不含 s0203；K8 泛化范围明确 = s0101/0102/0103；f23→f25 接口（f23 topology §九）不含本对象 ⇒ **不判 D4**。
   - **方法论邻接（有交界）**：f25 K1（`kongming-spec-forge`）P2 深页 `references/拆点与拓扑.md`（f25 topology §三 P2 行）与本对象同域（拆点 / 依赖编排 / 并行分组）——但分属两线（产品侧 `.eureka` ↔ 开发侧 `.opencode`，J1 正交），其方法论来源 = `02_*总纲` §4.6/4.7/4.8，非本对象搬运。
   - **建议**：f25 P2「拆点与拓扑」页若承载并行分组指导，须用现行口径（不设固定上限 / 资源余量为约束），**不得复述 ≤2/≤3 旧残留**；本判定改写后的 s0203 可作 dev 侧现行形态参照。
5. **s402 谱系注记（旁证 · 不阻断）**：L32「本 Skill 吸收旧 `s402` 的依赖意识」为历史谱系注记（现行注册名无 `s402`），与 R-07 观察 3（rules-6 `s302` 注记）同族——非时效缺陷，供全谱终检统一评估该类历史注记存留口径。
6. **无其他遗留**：不触 V-f23-2 / V-f23-3；无悬空请示；5 处残留全部归因并附改写草案，无沉默搁置项。
