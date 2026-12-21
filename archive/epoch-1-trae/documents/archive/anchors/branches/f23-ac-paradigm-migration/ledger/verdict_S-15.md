# f23 · S-15 · 判定条目（anchor-purification 锚点净化）

> 作业依据：B1_judge_protocol.md ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象
- 路径：`.opencode/skills/anchor-purification/`（运行时正本）＋ `.trae/skills/anchor-purification/`（镜像——双副本，v7「双副本同步纪律」）。
- 现状摘要：
  - **功能定位**（S-00 intake §2.2 行 13）：锚点净化方法论（AC · 方法论）——五种病态诊断（§一含病态 5 未收敛/结构形态）、净化价值四档判定（§三）、收敛深度档位（§3.5）、任务族折叠（结构收敛）、历史中枢归置（含成立判定）、实现工艺层识别与抽离+接驳（§4.1）、工艺锚点净化双轨/SPF（专册）；器械 ×4：`purify_scan.py` / `verify_routing.py` / `selftest.py` / `craft_audit.py`。
  - **体量**：11 文件；`.opencode` 侧 378,884 B ↔ `.trae` 侧 378,974 B（Δ=90 B = 11×7+13，即平台映射差）；`SKILL.md` 431 行 / 48,255 B（sha256 `AF9BB36F93C8…`）↔ 48,297 B（`DD1EDF69CB8D…`）。
  - **双副本差异 = 12 处，全部为平台映射（设计内）**：11×`AskUserQuestion`↔`question`（SKILL.md ×6 / diagnosis-playbook ×3 / purification-worth-model ×1 / skill-canvas ×1）＋ 1×`general_purpose_task`↔`general`（`selftest.py` 夹具串）——符合 v7「双副本同步纪律」（差异仅许**工具名与夹具串**）；无判定语义差异。
  - **有效性实测**（2026-10-16，本判定亲跑）：`port_check.py scan` = **GREEN**（0 hard / 0 soft / 0 waived，frontmatter 合规）；`pair` = **GREEN**（12 hunks 均上列映射）。

## 二、判定
- **处置码**：**D1（对齐）**
- **理由**：
  1. 语义已适配 eureka（v8 定位声明：「本技能为 AC 系工程（`.trae` 体系）构件」；双副本同步纪律已立；无残留 token）⇒「最小对齐」已达成，无 micro-fix 必要 ⇒ 零写。
  2. 能力在 eureka 中仍以 skill 形态存在且**无重复**：与 rules-8（规范约束正本；skill 只做净化现场的识别动作+接驳）、rules-5（规范应然；skill 是执行侧）、s0602（只扫描分级不执行；skill 是治理执行侧）分工明确（详见 §2.3）。
  3. **Homura 固化点判定 = 无实质固化（D3 前提不成立）**：运行时的锚点治理（Homura/U2）承载的是**运行时锚点（`.anchors/**`）状态写入与一致性**——不是本 skill 的净化能力；本 skill 的净化能力面在机制层无物理承载（§2.1(i)(ii)）。且对净化判断/执行的「可拉起」接口（f25 FC8）而言，D3 的投影/退役形态无机制支撑（投影 = 有名无实；退役 = 接口悬空）。
  4. **活实践载体证据充分**：2026-09-04 起多轮实战（全范围锚点净化、S4.5 收口批等）；产物体系（`ANCHORSHISTORY.md` 中枢 = v7 R2 实践回流；工艺锚点族册 + 理论存档 = F12 接入）；维护史（v7/v8 升级档、幂等性测试、技能治理 spec `unfreeze-tune-anchor-purification` 全闭合）。
  5. **人类例①的满足路径 = 双极结合**：Homura prompt（运行时锚点治理；其文本融汇输入 = S-08 并入清单）＋ **特定 skill = anchor-purification 本体**（净化方法论唯一执行载体，保留原位）——「不平行搬运」在本对象上的落地 = 净化方法论**不得**并入 Homura prompt（§2.2 边界登记）。

### 2.1 Homura 固化点核查（任务要点）

**（i）运行时已承载面（= 运行时锚点 `.anchors/**` 状态治理；非本 skill 能力域）**

| # | 运行时能力 | 承载点 | 证据（文件:行） |
|---|---|---|---|
| 1 | `.anchors/**` 写权独占 + 状态变迁写入 | Homura | `Homura_prompt.md` L18-26（职责边界）；`Homura_config.json` L8-16（write `.anchors/**` = allow） |
| 2 | 写前判定（事件流支撑才可写） | Homura + U2 | `Homura_prompt.md` L40-46；`u2_upgrade_reconcile.py` L456/L490（`produce_write_before_decision`） |
| 3 | 三值闭合 + 七字段 + 三段交接 16 必填字段（B5） | Homura | `Homura_prompt.md` L47-64 |
| 4 | 软回滚可追溯 / 写入即留痕 / 不依赖声称 | Homura | `Homura_prompt.md` L65-69 / L79 |
| 5 | B7 锚点三方对账（锚点/事件流投影/U1 日志） | U2 | `u2_upgrade_reconcile.py` L2-3 / L17-19 / L246 / L370 |
| 6 | B8 不可判定升级 | U2 + Homura | `u2_upgrade_reconcile.py` L2；`Homura_prompt.md` L80-81 |

**（ii）本 skill 能力面 → 运行时承载核查（2026-10-16）= 无**

| 能力面 | 机制核查 | 现有载体 |
|---|---|---|
| 五病态诊断 / 四档净化价值判定 / 收敛深度档位 / 任务族折叠 / 历史中枢 / 归档路由 / 零丢失对账 / 写入安全红线 | `modules/**` 检索 `净化|purif` → **0 命中**（`收敛` 命中均为配置收敛等无关语境，如 `madoka_compiler.py` L306/L583）；`.anchors` 属 madoka 锁死面（f23 I5），净化对象为 `.trae` 开发侧锚点 | 本 skill 本体（11 文件） |
| 器械化量测 / 互打扫描 / 路由校验 / 工艺线索探测 | 无运行时对应（器械属 skill 资产） | `scripts/` ×4 + `selftest.py` |
| 工艺锚点识别与接驳 | 无运行时对应（族册/理论存档为 `.trae` 文档域） | SKILL §4.1 + rules-8 + 族册 |
| 净化触发/判断（「保存进度现状」按钮语义） | **未实现**；人类备忘 9 → 已分配给 **f25**（K7/H3；FC8：判断是否需锚点净化「可拉起 `anchor-purification`」） | f25 规划（接口登记，见 §五-2） |

**（iii）D3 选项分析 = 不采纳**：前提「锚点净化能力部分已由 Homura 治理运行时承载【如锚点更新/收敛】」**不成立**——①「锚点更新」（`.anchors` 写）是 Homura 的既有能力，但**本 skill 从不写 `.anchors`**（其 Guardrail：受保护路径 → 一律阻断转专属流程），该能力不属于本 skill 的能力搬家；②「收敛」在运行时无载体（grep 0）；③结构论据：Homura 写权限只达 `.anchors/**`，净化对象（`.trae` 文档 + 工艺族）在**其可写域外**——并入即不可执行，或需扩权（产品侧机制变更，属 f25/f28 域，非 f23）。

**（iv）D1 选项分析 = 成立**：对象已适配 eureka（v8 定位声明 / 双副本纪律 / scan GREEN）；无重复载体（与 rules-5 / rules-8 / s0602 分工明确）；活载体证据充分（理由 4）。⇒ 唯一择一落 **D1**。

### 2.2 人类例①落入（P-02 视角 · 边界登记）

- **组合结构**（「融汇贯通地与 Homura 提示词 + 特定 skill 结合」的落地形态）：
  - **Homura 提示词侧** = 运行时锚点治理（状态写入/更新/一致性——已由 Homura/U2 承载；其文本融汇输入 = S-08 并入清单〔B1/B2 推荐 + B3 可选〕）；
  - **特定 skill 侧** = **anchor-purification 本体**（净化方法论的唯一执行载体，保留原位）。
- **不平行搬运的落地**：净化方法论（五病态/四档/档位/折叠/中枢/SPF/器械）**不得**并入 Homura prompt；运行时锚点治理（写前判定/三值/16 字段/B7）**不得**在 skill 侧重复宣称（skill 现文本已合规：§八 Guardrail 对受保护路径「一律阻断，走其专属变更流程」）。
- **P-02 输入结论（E3a 消费）**：S-15 → P-02 = **无并入内容（并入清单 = ∅）** + 下表「防重复面」——P-02 据此完成 C-f23-4「无重复段」断言；任何把净化方法论写进 Homura prompt 的动议 = 违反人类例①「不平行搬运」。

**防重复面（P-02 不得并入）**：SKILL §一~§五 方法全体（五病态 / 四档 / §3.5 档位 / 手法表）、§六 Action Flow、§七 写入安全红线、§八 Guardrail、§九 反模式、§十 十二条经验、§4.1 + references 专册、scripts ×4——去向 = 保留 skill 原位（活载体）。

### 2.3 R-06 交界承接核对（任务点名）

R-06 §五-2 提出两点供 P-02/P-06 汇流参考——S-15 侧**承接核对 = 兼容，两点均成立**：

1. **「范式公共骨架 + 项目私有族」口径并置**：rules-5 §一 七类锚点 = 交接职能的**范式公共骨架**；本 skill §3.0/§4.0「锚点不是固定枚举、项目客观存在私有锚点族」= **盘查得出的项目族**（且 skill 明示「不是所有长寿 md 都是锚点」「Skill/模板/脚本等能力资产通常不是常规锚点」）——两者是不同轴（骨架 vs 盘查对象），**互补无冲突**；建议 P-02/P-06 汇流采用双层表述（R-06 原建议）。
2. **依赖方向**：skill 互打诊断以 rules-5 §二「交接状态段 = 接续第一落点」为规范依据（HISTORY §二引）——R-06 D1 零写 + 本判定零写 ⇒ 双方基座稳定，引用可解。

供 P-06 注记：skill 的「锚点族登记表」（SKILL §4.0）属**净化方法论内部表**，**不得**复制入 P-06 格式件（P-06 只做 note/documents 字段断言——与 R-09 §二.4 同构裁定）。

- **证据**：
  - S-00 intake §2.2 行 13；topology §3.2 S-15 行 + §四 E3a；tasks.md §1.3 L3-S-15 行。
  - §2.1 核查证据（Homura_prompt.md / Homura_config.json / u2_upgrade_reconcile.py 逐行；modules 全检索 0 命中）。
  - 本判定亲跑：port_check scan = GREEN；pair = GREEN（12 hunks 全平台映射）。
  - f25 接口佐证：`f25-eureka-planning-system/spec.md` L22（备忘 9）/ L94（K7）/ L114（FC8）；同目录 `topology.md` L165（H3 行）；s5-finalization topology L40（「7/8/9→f25」）。
  - 活载体证据：`ANCHORSHISTORY.md`（净化批登记 L82/L94-97/L152/L156 等）；`.trae/documents/20261013_模块0_锚点净化技能评定与盲点缺口分析.md`、`20261013_模块0_锚点净化技能v7升级.md`、`20261014_模块0_锚点净化技能v8升级.md`、`20261006_模块0_锚点净化技能幂等性测试.md`；`.trae/specs/unfreeze-tune-anchor-purification/`（技能治理 spec）。
  - R-06 §五-2（交界观察原文）。

## 三、落地计划（草案 · 本任务不执行）
- **动作**：**零写**（D1 原样保留；无 micro-fix——已对齐，无任何改写动因）
- **拟写文件清单**：无
- **变更内容（diff 级）**：登记两清单（均为登记、零写）——
  1. **设计内差异清单（双副本，12 处）**：11×`AskUserQuestion`↔`question`（位置：SKILL.md L109/131/240/278/301/371；diagnosis-playbook.md L33/64/196；purification-worth-model.md L107；skill-canvas.md L12）＋ 1×`general_purpose_task`↔`general`（selftest.py L476 夹具串）；符合 v7 双副本同步纪律，不要求字节统一。
  2. **P-02 边界登记（§2.2）**：并入清单 = ∅；防重复面 = skill 方法论全体（保留原位）；组合结构 = Homura prompt + 本 skill 双极。
- **执行前置**：无（零写 ⇒ 无需改前快照；不触 V-f23-2 / V-f23-3 / V-f23-4）。

## 四、复算方式
（对齐 checklist §二「S-01..S-18」行与 §三 复算命令）

```powershell
# ① skill 有效性（单侧断言）——期望 GREEN（0 hard / 0 soft）
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py scan .opencode/skills/anchor-purification

# ② 双副本对照（本对象有 trae 源 → pair 可跑）——期望 GREEN；12 hunks 全平台映射
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py pair .trae/skills/anchor-purification .opencode/skills/anchor-purification

# ③ 双副本体量旁证（期望 48,255 B / 48,297 B；SKILL.md Δ=42 B＝6×7 映射差）
Get-Item .opencode/skills/anchor-purification/SKILL.md | Select-Object Length
Get-Item .trae/skills/anchor-purification/SKILL.md | Select-Object Length

# ④ Homura 固化点核查（期望：承载面仅状态写入域；无净化能力）
#    - modules 检索「净化|purif」→ 0 命中（「收敛」仅配置语境）
#    - Homura 承载点：
Select-String -Path "modules\模块2_状态投影引擎\agent_config\Homura\Homura_prompt.md" -Pattern '写前判定|三值|必填字段|软回滚'

# ⑤ f25 接口佐证（skill 保持「可被拉起」）
Select-String -Path ".trae\specs\f25-eureka-planning-system\spec.md" -Pattern 'anchor-purification'
```

- **闭合信号对账（checklist §二）**：「1 条唯一处置」= 本条（D1）✓；「落地」= 零写（已对齐）✓；「frontmatter 合规 + 无残留」= scan GREEN ✓。
- **特有要点对账（topology §3.2 S-15 行）**：「（锚点相关内容融汇）」的落地形态 = §2.2 双极组合 + 边界登记在案 ✓；「（+ 固化落点：Homura 提示词+特定 skill）」为**条件性写面（若 D3）**——本判定 D1 ⇒ 无写面；S-15 对 P-02 的输入 = 边界登记（零写）。
- 判定条目复算：本文件在 ledger 在案 + 处置码唯一（`Select-String verdict_S-15.md -Pattern "处置码"` → D1）；B1 收口并入 VB-S 批（S 路合并复算）。

## 五、遗留与观察
1. **P-02（E3a）**：S-15 输入 = 无并入 + 防重复面（§2.2）；P-02 不得把净化方法论并入 Homura prompt；P-02 主体融汇输入 = S-08 并入清单。若 P-02 评估认为需要一句「锚点净化由 anchor-purification 承担」的衔接注，属可选低优先——**且不得写入任何净化方法内容**。
2. **f25 接口登记（B1 收口/总表用）**：净化**判断/触发**（按钮语义）→ f25 K7/H3（规划中，含「Homura 固定提示词」设计面）；净化**执行**→ 本 skill（f25 FC8 明示「可拉起 `anchor-purification`」）。f23 **不预写**该功能（避免与 f25 H3「提示词固定」设计冲突/重复）；f25 spec §七 已登记「T2 写面边界待 f23 交付后对账」——本判定与之一致（零写不产生边界占用）。
3. **R-06 承接核对**：已并入 §2.3（兼容成立；建议 P-02/P-06 汇流用「范式公共骨架 + 项目私有族」双层表述；族登记表不得复制入 P-06 格式件）。
4. **触发评测债务（旁证 · 非 f23 范围）**：`HISTORY.md` §八.2/§十八.4 登记「description 运行态召回精度未经触发评测」——维持既有登记，不在 f23 处置。
5. **双副本写面纪律**：f23 I2 写面含 `.opencode/skills/**`（不含 `.trae/skills/**`）；本判定零写 ⇒ 不产生「投影/状态双副本分叉」问题（对照 S-08 §五-3 的同型风险，本对象不发生）。
6. **悬空请示**：无（不触 V 门；无 D4/D5 类触发）。
