# f23 · S-02 · 判定条目（s0102-generating-multiple-schemes）

> 作业依据：B1_judge_protocol.md ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象

- 路径：`.opencode/skills/s0102-generating-multiple-schemes/`（单文件 `SKILL.md`；无 `references/`、`scripts/` 子目录）
- 现状摘要：
  - **功能定位**（S-00 intake §2.1 行 2，分类「AC · s矩阵」）：AC v6 规划链 s 矩阵组件——「多方案强行分叉」：在隔离上下文中并行调度多个子代理生成 ≥3 条倾向性明显不同的方案，防止单上下文线性脑补与伪分叉；为下游 `s0103`（方案融合）提供可比较、可审查输入。Action Flow 7 步（分叉维度确认 → 人类认可门 → 隔离并行分叉 → 汇报/差异表 → 融合入口请示 → `todowrite` 回填 → 提醒主线程拉起 GN-004）。
  - **体量/物理量**：`SKILL.md` 145 行 / 10706 字节（UTF-8 / LF）；sha256 = `7F983744B60C9522D3C25C02E39F2BB2F2D11E199247F5B3A042BE9554F25F70`（本次实测）。
  - **合规基线**：`port_check.py scan` = **GREEN**（frontmatter 合规，0 hard / 0 soft / 0 waived；本次实测）。trae 侧有同族源（`.trae/skills/s0102-generating-multiple-schemes/`），`pair` 对照 = GREEN——差异全部为平台映射类（`parallel-sub-agent`→`task`、`AskUserQuestion`→`question`、`TodoWrite`→`todowrite`、`TRAE 特化命令`→`opencode 工具约定`、`Read|Grep|Glob|SearchCodebase`→`read|grep|glob`、`general_purpose_task`→`general` 等）；review=5 为措辞级分类器边缘（逐条核对无语义变化，见 §五-5）。
  - **残留核查（本 WP 特有要点，R-01 §五-3 移交核对）**：正文含**旧口径并行上限复述残留**——L36「并发上限遵循 `rules-0 §四-4`：单批并行 ≤2，全局并行 ≤3。若需 ≥4 个 subagent，分两批串行启动。」＋ L59-61「并发约束」块（L60「单批 ≤ `MAX_PARALLEL_PER_BATCH`（2），全局 ≤ `MAX_PARALLEL_GLOBAL`（3）」；L61「若需要 ≥4 个 subagent，分两批：第1批启动2个，闭合后启动第2批」）。解锁批变更档 L57 残留登记① 载「L36 + L60」（本 WP 实测补充连带行 L61 与块头 L59 同区块）。该残留引用的 `rules-0 §四-4` 在 opencode 侧已按 2026-10-05 人类授权解锁（常量与批断言移除、代以解锁注记），残留文本对其引用已失实。
  - **旁证**：trae 侧同族副本含**相同残留**（相同行号 L36/L60/L61，本次实测）——登记供主线路由（见 §五-2）。

## 二、判定

- **处置码**：**D4（泛化移交）**——**须过 V-f23-3**（人类确认泛化边界）；f23 只出「判定 + 落点建议」，实际落地归 f25 C1（不写 `.eureka/`，守 I9）。
- **理由**：
  1. **人类例先声（指定对象）**：《人类S5前备忘笔记》备忘点 0 原文「例如 s101、s102、s103 应该泛化为某种集群下的行为」；spec §六 D4 行人类例明列「s0101/0102/0103」；topology §3.2 S-02 行闭合判据直书「当对 s0102 作判定（D4 泛化）」。本对象 = 三泛化对象之一。
  2. **D4 判据满足（能力属集群协同语义、非单 agent 流程）**：s0102 的"真实分叉"在成立条件上**已前置依赖子代理集群**——每条方案必须由隔离上下文中独立调度的子代理生成（各自持不同设计倾向），单上下文线性脑补被明文排除（Context 节「同一上下文中线性脑补的多方案…不视为真实分叉」）。在 eureka 集群假设下（主线程 + subagent 集群 + 治理三族在岗），该行为应上升为**集群级规划/协同行为**，与 Geass/Homura 行为整体对齐（备忘 7「要整个 eureka 从规划、到行为上整体的对齐、自洽、闭环」；f25 K8/FC9），而非继续作为单 skill 文本流程平行停留。
  3. **排他性检验（D1/D2/D3/D5/D6/D7 逐一不成立）**：
     - 非 **D1**：并非「已适配 eureka 后最小对齐保留」——人类裁决要求泛化（集群语义升级），其行为语义将从单 skill 文本形态迁往集群协同体系；
     - 非 **D2**：并非「在对象文件内改写适配」——落地载体 = `.eureka/` 集群协同 skill/rules 段（f25 C1 写面），正合 D4 定义（泛化判定 + 落点建议；实际落地归 f25 C1）；
     - 非 **D3**：无 madoka/homura 运行时物理承载「多方案分叉」能力本体（治理运行时承载契约/状态/评测，不承载规划分叉）；本对象亦非「应固化进运行时」的候选（其救济点在集群行为语义，而非机制固化）；
     - 非 **D5**：现行有效组件（S-00 退役核查 0 例），无退役依据；
     - 非 **D6**：不在 `public/**` / `.anchors/**` 锁死面；
     - 非 **D7**：AC 内源（s 矩阵组件），非外源工具。
  4. **残留核对结论（S-02 特有要点）**：旧上限口径**不得沿用**——以「不设固定并行上限」为现行语义锚点（2026-10-05 人类授权解锁 ＋ 根 `AGENTS.md §4.16-3`「不设固定并行数自限」＋ R-01 判定方向「解锁 = 生效态」）。据此：①泛化产物（f25 C1）不得携带 ≤2/≤3 口径；②现文本残留（L36/L59-61）字面处置 = **清除（改写）**，不得保留——执行载体见 §三（随泛化落地链处置；本 WP 零写）。
     - 口径说明：该残留**非平台词表 token**——`port_check scan` 恒 GREEN 不覆盖此类；其判据源 = 解锁批变更档 L57 登记 ＋ R-01 §五-3 移交（策略状态陈旧类语义残留）。
- **证据**：
  - S-00 intake（`skill_intake.md`）§2.1 行 2：「AC · s矩阵（多方案强行分叉）；正文显式引用 `rules-0 §四-4`（并行上限口径）」。
  - topology §3.2 S-02 行（闭合判据原文）＋ §3.2 边界对账注（F5/F9：只出判定/落点建议，落地归 f25 C1）＋ §〇′-2（落点倾向 eureka rules 段；待 V-f23-3）。
  - spec §六 D4 行（判据/落地原文）＋ §2.2 V-f23-3 行。
  - `人类S5前备忘笔记.md` 备忘点 0 / 备忘 7（集群化假设原文）。
  - f25 spec §三 K8 / §四 FC9 / §七（「只消费 f23 收敛产物、不独立重定义」）；f25 topology C1 brief（严格依赖 f23 泛化口径；禁区「不作为只看 spec 行为的单点对齐」）。
  - 变更档 `.trae/documents/20261005_模块0_opencode并行上限解锁.md`：授权原文（L14）、残留登记①（L57）、交接（L64）。
  - R-01 verdict §二（方向链 a~d：授权 / 项目级口径 / 债务同步 / 对象性质）＋ §五-3（一致性锚点移交）。
  - 本 WP 独立复算（§四，2026-10-16 实测：sha256 / 行号定位 / `scan` GREEN / `pair` GREEN）。

## 三、落地计划（草案 · 本任务不执行）

- **动作**：**泛化移交**（D4；**须过 V-f23-3**；f23 本批**零写**——只出判定 + 落点建议；实际落地归 **f25 C1**）。
- **拟写文件清单**：
  - f23 本批：**无**（零写）。
  - 落地面（f25 C1，供消费）：`.eureka/` 集群协同 skill/rules 段（**建议** = eureka rules 段；承 topology §〇′-2 倾向；具体路径 f25 C1 定）。
  - 残留清理候选写面（执行载体待 V-f23-3 随泛化边界确认）：`.opencode/skills/s0102-generating-multiple-schemes/SKILL.md`（L36 / L59-61）。
- **变更内容（diff 级）**：
  - **(1) 泛化规格要点（落点建议 · 供 f25 C1 消费；要点级，非完整设计）**：
    - 语义内核保留 =「**强制真实分叉**」（防"未比较前假装选定方向"）：≥3 条非同质方案、每条由隔离上下文中独立子代理生成（独立设计倾向）、差异表/覆盖度/风险齐、向融合环节（s0103 泛化件）交接、GN-004 可审查（伪分叉检查）。
    - 集群化改写要点 = ①调度语义由"单 agent 流程"升为"**集群假设下规划分叉行为**"（子代理即集群成员；启动即回填台账 lineage）；②人机门与治理对齐（维度确认门 / 融合入口请示门 ↔ `question` 治理信号；伪分叉审查 ↔ 治理评测族；须与 Geass/Homura 行为对账［FC9］，禁"只看 spec 行为的单点对齐"［f25 C1 禁区原文］）；③与规划体系咬合（三问钩子 / 规划态 / 四锚的**集群行为段**装配，供 P-04 段栈承接［E3c］）。
    - **明确不沿用**：固定并行上限（≤2/≤3）——以「不设固定并行上限」为锚点（2026-10-05 解锁 ＋ `AGENTS.md §4.16-3`）。
  - **(2) 残留清除草案（条件性执行 · old → new；执行载体确认后适用）**：
    - 残留①（L36）：
      - old：
        ```
        - 并发上限遵循 `rules-0 §四-4`：单批并行 ≤2，全局并行 ≤3。若需 ≥4 个 subagent，分两批串行启动。
        ```
      - new（建议）：
        ```
        - 并行调度不设固定上限（2026-10-05 人类授权解锁；对齐 rules-0 §四-4 生效态）；资源护栏（§4.16）照常执行，不再分批硬限。
        ```
    - 残留②（L59-61 块）：
      - old：
        ```
          并发约束：
          - 单批 ≤ `MAX_PARALLEL_PER_BATCH`（2），全局 ≤ `MAX_PARALLEL_GLOBAL`（3）
          - 若需要 ≥4 个 subagent，分两批：第1批启动2个，闭合后启动第2批
        ```
      - new（建议）：
        ```
          并发约束：
          - 并行调度不设固定上限；按资源护栏与依赖关系编排
        ```
      - （其后 L62「启动后立即将 `actual agent id` 回填台账」保留不动。）
  - **(3) 设计内差异登记（零写 · 协议 §二-2）**：平台词表 / 调用形态映射——`parallel-sub-agent`→`task`、`AskUserQuestion`→`question`、`TodoWrite`→`todowrite`、`TRAE 特化命令`→`opencode 工具约定`、检索工具小写化、`general_purpose_task`→`general` 等——语义同一，要求零写、不做字节统一（pair 报告佐证）。
- **执行前置**：
  1. **V-f23-3**（D4 必挂）：L3 `question` 呈人类确认**泛化边界**（协议 §二-6：未裁决前不执行移交落地）；残留清除的**执行载体**（三选一，见 §五-1）建议一并于该门确认；
  2. **f25 C1 严格依赖**：C1 以本判定为泛化口径输入（f25 只消费、不重定义）；
  3. **改前快照**（若任何写发生：对 `.opencode/skills/s0102-*/**` 或 `.eureka/` 落地前，按 topology §八 纪律落 `test_reports/f23/snapshots/` 或变更链快照）；
  4. 写前闸门：执行期对 `.opencode/skills/**` 的写经 `ec7_action_gate` + s0401 判定；本 WP 零写 ⇒ 本批不触 V-f23-2 / V-f23-4。

## 四、复算方式

> 全部本次实测（2026-10-16，只读）。

```powershell
# ① 对象物理量（sha256 / 行数；PS 读取须加 -Encoding UTF8——默认编码下 CJK 行会误数）
Get-FileHash -LiteralPath "d:\eureka_agent\.opencode\skills\s0102-generating-multiple-schemes\SKILL.md" -Algorithm SHA256   # 7F983744…F25F70
(Get-Content -LiteralPath "d:\eureka_agent\.opencode\skills\s0102-generating-multiple-schemes\SKILL.md" -Encoding UTF8).Count # 145

# ② 残留定位（旧上限口径；期望命中 L36 / L60 / L61）
Select-String -LiteralPath "d:\eureka_agent\.opencode\skills\s0102-generating-multiple-schemes\SKILL.md" -Pattern "MAX_PARALLEL|≤2|≤3|分两批" -Encoding UTF8

# ③ port_check 单侧断言（checklist §二 S-01..S-18 行规范命令；期望 GREEN）
python d:\eureka_agent\.opencode\skills\trae-to-opencode-migration\scripts\port_check.py scan d:\eureka_agent\.opencode\skills\s0102-generating-multiple-schemes

# ④ port_check pair 对照（trae 源存在 ⇒ 适用；期望 GREEN，review 均为措辞级）
python d:\eureka_agent\.opencode\skills\trae-to-opencode-migration\scripts\port_check.py pair d:\eureka_agent\.trae\skills\s0102-generating-multiple-schemes d:\eureka_agent\.opencode\skills\s0102-generating-multiple-schemes
```

- **闭合信号对账（checklist §二 S-01..S-18 行）**：「每 skill：1 条唯一处置 ∈ {D1..D7}」= 本条（D4 唯一）✓；「frontmatter 合规 + 无残留」= ③ GREEN ✓（注：③ 的"残留"指平台词表 token；旧上限口径残留为语义类，见 §二-4，其清除归落地链）。
- **独立闭合判据对账（topology §3.2 S-02 行原文）**：「当对 s0102 作判定（D4 泛化），应只出判定/落点建议（落地归 f25 C1）」= §二 判定 + §三 落点建议齐备、本批零写 ✓。
- **V 门对账**：D4 ⇒ **须过 V-f23-3**（未裁决前不执行移交落地）✓。

## 五、遗留与观察

1. **残留清除执行载体（方向已定 · 载体待确认）**：残留**不得保留**（方向由 §二-4 覆盖）；其清除载体三选一，建议随 **V-f23-3** 一并确认：① f25 C1 泛化落地批同步清扫（若届时原文件保留为源/投影）；② f23 执行期主线统一调度微修（`.opencode/skills/s0102-*/**` 为 S-02 声明的执行期写面）；③ 随原文件去向（投影/移出/退役）消灭。**非沉默搁置**（已登记，待 V-f23-3 随泛化边界确认）。
2. **trae 侧同族副本连带观察（超出本 WP 写面）**：`.trae/skills/s0102-generating-multiple-schemes/SKILL.md` 含**相同残留**（同 L36/L60/L61，本次实测）。`.trae/skills` **不在 f23 写面清单**（I2：`.trae/rules` / `.opencode/rules` / `.opencode/skills`）→ 归属待主线定（建议随 S 路收口残扫或 `.trae` 侧清理断面一并处置）；本判定仅登记，不动作。
3. **泛化边界与兄弟对象一致性（供 V-f23-3 / P-04 / f25 C1 参考）**：s0102 与 S-01 / S-03 同族泛化，三者的「集群行为段」由 P-04 段栈承接（E3c）——建议三项判定收口时对「集群行为段」语义做一次一致性核对（本条已把内核保留项与集群化要点写明，供对账）。
4. **原文件去向未定**（泛化后 `.opencode/skills/s0102` 本身：保留为源参照 / 降级投影 / 移出退役）：与 f25 spec §七「边界待对账」项同源，建议 CP-f23-1 / V-f23-3 一并定；该去向与遗留 1（残留载体）联动。
5. **pair review=5 清单**（措辞级，非语义差异；供抽查）：`src:1`（description 措辞）/ `src:7` / `src:80` / `src:112` / `src:120`——均为平台映射类改写的分类器边缘（归一化未完全对齐导致落 review），已逐条核对无语义变化。
6. **无其他遗留**：不触 V-f23-2（无删除）/ V-f23-4（本批零写、不涉 `.trae/rules`）；无悬空请示。
