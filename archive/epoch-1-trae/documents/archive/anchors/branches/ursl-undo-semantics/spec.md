# URSL · 统一撤销语义层 —— 定形面（spec.md）

> **锚位**：本文件是 S5 支线 **ursl-undo-semantics（URSL）** 的**四锚点之「定形面」**（定形=本文件 / 结构=topology.md / 执行=tasks.md / 证据=checklist.md），另有 `note.md`（跨断面接力 + 决策登记）。
> **层级**：**程序级语义契约**（URSL 不是单个模块，而是 F38 底座 / F28 能力语义 / URSL 编译器三层之上的撤销承诺）。P0 只做规划，不做实现。
> **上游权威**：`.trae/documents/20261104_模块0_F28F38撤销语义专项推演.md` §十一（人类 2026-11-04 裁决回灌 = F1–F9 现行意图权威）；`test_reports/f28/f38_undo_design_20261104/SUMMARY.md`；F38 `_contract.md §4/§14`、`spec.md`；F28 `spec.md` 与 `wp0_design/*_frozen.md`。
> **效力来源**：人类 2026-11-04 明确授权推进 URSL（「逐项攻坚、串并行拓扑委派、直至完全闭合或需额外裁决活测」）；F1–F9 人类裁决见上述推演 §十一。**人类裁决优先于推演 §七 的推荐口径**（尤其 F2/F7 原「风险分级/事前阻断」作废）。
> **旧口径失效声明**：推演 §4.5 的 `UndoRequest/UndoPlan/UndoReceipt` 旧字段（`disaster`、`mode=restore`、`irreversible`、`coverage`）与 `SUMMARY.md §3` 的「`X≠∅ ⇒ partial`」「无安全点 ⇒ undecidable」均为**人类 F2/F7 裁决前快照**；自 2026-11-04 起以本 spec §二/§四 为准，旧文本仅作历史对照，不得作为第二真相。
> **三值状态**：**未闭合**。本文件只完成 P0 规划面；P1–P5 未开工，不得写成已实现/已闭合。
> **当前执行态（2026-11-05）**：T2-R6 / P2c / P3.2 执行态完成；URSL 整体未闭合；GN-004 回修批进行中。
> **写边界**：P0 只写 `.trae/specs/ursl-undo-semantics/**` + `.trae/documents/` 规划变更档；**本会话不写**产品代码、`public/`、cherry、F28/F38 既有锚点、`current-note.md`、S5 四锚；不起 dev、不碰共享核 4096 / 桥 8770、不 git。

---

## 〇、Why

### 0.1 一句话

> **撤销 = 让未来不继承过去；不是让过去消失。**
> URSL 把「人类撤销意图」编译为 F38 能执行的 `UndoPlan`，并把执行结果编译回人类可读、可审计、三值诚实的 `UndoReceipt`。

### 0.2 要解决的真实缺口

当前工程已经有两块真实能力，但**缺一层语义编译器**：

| 层 | 已有 | 缺口 |
|---|---|---|
| **F38 / `cui.core`（机制底座）** | journal、checkpoint、root/CAS、守卫式 rollback、coverage、retention、timeline/blame、anti-disaster(FC27 设计已补，`[未实测]`) | G 系列 8 项：G1 反向 delta 仅内存；G2 protected 硬编码；G4 skipped 不降级；G5 OID 表示不一致；G7 checkpoint 单亲；G8 无 residue ledger；G9 无 undo/restore 组合根；G10 keep-set 不含 receipt/open branch |
| **F28（能力语义与用户面）** | revert/unrevert/compact/fork、幂等类、能力矩阵、意图对齐 | U1 revert 只有会话腿、无 artifact 腿统一语义；U2 unrevert 无 UI；U3 compact 无撤销入口；U4 fork 无撤销语义；U5 幂等类未与撤销对齐；U6 receipt/coverage 未呈现 |
| **URSL（本支线）** | — | 没有 `UndoIntent → τ → R/D(R) → comp → residual → supersede → receipt` 的统一编译层；F28 与 F38 各自理解撤销，存在双源风险 |

### 0.3 为什么不是「再建一套回滚」

若 URSL 自己实现存储/哈希/回滚原语，会出现两套状态源、两套幂等键、两套 coverage——UM-3/UM-4 直接违反。**URSL 只做语义编译与收据，不拥有机制。**「一个底座，两个入口，零第二套实现」是本支线的第一原则。

---

## 一、目的与价值

### 1.1 总目的

在**稀疏检查点 + 前向补偿 + 显式残留 + 认知投影**的架构下，让人类以朴素「撤销」表达意图，并保证：

1. 被撤销的因果后承被切断或被显式披露；
2. 原理上不可覆盖的外部副作用**不阻断、不承诺、不伪装**；
3. 系统可在灾难后回到已知安全点（F38 面），且该面与 `undo(intent)` **不混同**。

### 1.2 人类可感价值

- 「我说撤销，系统按我指的范围做，并告诉我到底切断了多少、哪些本来就不在承诺里。」
- 「我不会因为系统可能有外部副作用而被禁止撤销；也不会被一个『已撤销』的假收据骗。」
- 「撤销后还能重做；历史还在，旧分支还在，我能解释为什么回头。」

### 1.3 价值判据（可验收，不写形容词）

- **语义闭环**：任意 `UndoIntent` 都能得到 `UndoPlan` + `UndoReceipt`，或明确 `BlockedOutcome(<reason>)`；不存在无收据的**已完成撤销**（BLOCKED 是独立终态）。
- **承诺诚实**：`COVERED` 必须做到位；`OUT_OF_SCOPE` 单列且不阻断；`UNDECIDABLE` 只登记；`complete` 不得覆盖任何 in-scope 未完成项。
- **零第二套**：F38 仍是唯一机制底座，F28 仍是唯一能力语义面；URSL 不 import/复制它们的存储与回滚原语。
- **可重做**：每次 undo 都保留前像/旧分支/收据；redo 是一等动作。
- **可审计**：历史 append-only；锚点只追加更正；契约只追加更正；不存在删除式撤销。

---

## 二、不变量（基线，少变）

| # | 不变量 | 来源 / 理由 |
|---|---|---|
| **UM-1** | **F38 = 机制底座**：journal / checkpoint / root / CAS / rollback / coverage / retention / timeline / anti-disaster 由 `cui.core` 与 `cui.control` 提供；URSL 不重实现。 | 推演 §4.1 / §8.1；F38 `_contract §4` |
| **UM-2** | **F28 = 能力语义**：revert/unrevert/compact/fork 的用户语义、幂等类（natural/convergent/replay/creative/terminal/local）、机制/桥/渲染三处同源键由 F28 提供；URSL 不另立能力名。 | F28 `spec.md` I2/I5；`capability_matrix_frozen.md §五` |
| **UM-3** | **URSL = 语义编译器**：只做 `intent → τ → R/D(R) → comp → residual → supersede → receipt`；**不存储、不哈希、不直接回滚**。 | 推演 §4.4；本支线核心 |
| **UM-4** | **零第二套回滚实现**：UI 不得自己回滚；URSL 不得自建 journal/CAS/rollback；F38 不得反向 import URSL。 | F28 I5；F38 `_contract §14.2` 依赖规则 |
| **UM-5** | **覆盖承诺分层**：`COVERED`（原理可覆盖→必须做到位）/ `OUT_OF_SCOPE`（原理不可覆盖→不承诺、不阻断、显式单列）/ `UNDECIDABLE`（证据不足→只登记）。**不阻断**。 | 人类 2026-11-04 F2/F7 裁决（推演 §十一） |
| **UM-6** | **历史 append-only**：撤销不删除历史；新 checkpoint `parents=[τ]`、`supersedes=head`；旧分支保留。 | 推演 T1/T3/T14；理论 A3/A6 |
| **UM-7** | **认知回滚有界**：产物 + 对话/决策可回；锚点 `supersede` 需确认；契约**只追加更正**、永不自动撤销。 | 人类 F3/F4 裁决 |
| **UM-8** | **三值诚实**：`UndoReceipt.verdict ∈ {complete, partial, undecidable}` 只描述 `COVERED` 面；`OUT_OF_SCOPE` 永不混入 `partial` 失败；`complete ⇔ conflict=∅ ∧ skipped=∅ ∧ residuals=∅ ∧ undecidable=∅ ∧ cognitive.confirmation ∈ {not_required, confirmed} ∧ legs.session.status=ok ∧ legs.artifact.status=ok ∧ verify_all(R∪D(R))=pass ∧ target.coverage=complete`；`partial` = 非 complete 且非 undecidable；`undecidable` = `target.coverage=undecidable` 或证据缺口（完整规则 = §4.4，单一版本）。`residuals` 仅指 `IN_SCOPE_UNRESOLVED`。 | 推演 T8；SC-3；人类 F7 |
| **UM-9** | **幂等与禁止僵尸**：两级键 `request_intent_key`（前置、稳定）+ `undo_key`（后置、含 `target.root/seq/R`）；同 `request_intent_key` 返回同一逻辑 receipt 的 `noop` 副本，不产生第二次副作用；F28 `cap.*` 能力键不替换、不冒充；被 supersede 的动作禁止静默重放。 | 推演 T4/T15；F28 I2 |
| **UM-10** | **保留与重做**：`undo receipt` / open branch 永不 GC；redo 优先「分支重做」，称重做对称 receipt。 | 人类 F5/F8；推演 T16/T18 |
| **UM-11** | **边界不混同**：i18n = 内容投影规范化（canonicalizer），不是撤销语义；回退演练 = `restore(checkpoint_ref)` 的 disaster-recovery 面，不是 `undo(intent)`。 | 推演 §8.2 P3；SUMMARY §7 |
| **UM-12** | **契约与公共资产**：`public/**` 变更只走 s0601；URSL 契约模板只钉结构，不复制值；跨模块只经契约/协议，不 import 实现。 | AGENTS §4.5/§4.12；rules-0 §四-10 |

---

## 三、闭合判据 U1–U12（P0 预定义，待 GN-004/人类定稿）

> 每条都必须可机判或可复算，且挂独立证据（checklist.md）。判据与工作包双向覆盖（无漏无余）见 `checklist.md §一`。
> **U1 是 P0 文档闭合；U2–U12 是语义能力闭合。** P0 只可宣称 U1 达成（且需 GN-004 + 人类 [V]），U2–U12 全部未闭合。

| # | 闭合判据 | 证据形态 | 承载 WP |
|---|---|---|---|
| **U1** | **四锚 + note 齐备且术语单点**：五档存在；`UndoIntent/UndoPlan/UndoReceipt/Residual/BlockedOutcome/RestoreIntent/RestoreReceipt` 只在本文件定义一次；F1–F9 裁决逐条落入；无第二定义。 | 静态断言（文件存在 + 关键节存在 + 术语 grep 对账） | P0.1–P0.6（P4.1 仅复核，不阻断 P0） |
| **U2** | **语义契约冻结**：DTO 字段、枚举、必填性、版本号（`eureka.undo.intent/1` / `plan/1` / `receipt/1` / `blocked/1` / `eureka.restore.intent/1` / `eureka.restore.receipt/1`）齐备；`OUT_OF_SCOPE` 与 `residuals` 分列；`BLOCKED` 用独立 `BlockedOutcome`（不产 receipt）；`verdict` 与 `target.coverage` 不混名。 | schema 模板 + 字段对账表 + 非法载荷拒绝用例 | P0.1, P1b-1, P4.1, P4.3 |
| **U3** | **意图分类与 τ 选择**：`kind ∈ {action,cognitive,redo,sparse,terminal}`；`scope ∈ {action,turn,checkpoint,selection}`，默认 `turn`；自动 `τ = 最近 c ∈ ancestors(head) s.t. c.seq ≤ lower_bound(I) ∧ safe(c) ∧ dominates(c, W(I))`；显式 checkpoint 可绕过 safe 但必须 dominates；同 seq 异 root 按 branch_id→root 字典序 tie-break；无安全点/不支配/仍歧义 → 对应 `BlockedOutcome`，不产 receipt。 | 性质测试（scope 全档）+ τ/显式/tie-break 真值表 + 三类 Blocked 反例 | P0.1, P2a-1, P2c-1 |
| **U4** | **覆盖承诺分层**：`COVERED` 必做；`OUT_OF_SCOPE` 单列、不阻断、不伪装；`UNDECIDABLE` 只登记；`out_of_scope` 不降级 `verdict`。 | 三值真值表 + 外部副作用场景 + 反例（把 OUT_OF_SCOPE 写成 partial/阻断即红） | P0.1, P1a-4, P2a-1, P2c-1 |
| **U5** | **双腿计划与单一收据**：`revert` = 会话腿 + artifact 腿，一个 `UndoPlan`（含 `legs`）、一个 `UndoReceipt`（含 `legs.session/artifact` 各自 `status`）；两条腿任一失败不得伪报另一腿成功。 | 双腿集成用例 + 单收据断言 + 单腿失败反例 | P2b-1 |
| **U6** | **补偿代数 / 守卫 / verify / 幂等**：逐路径 `expected_post_image`；`applied` 必须 verify；`conflict/skipped` 不阻塞其他路径；补偿动作 append-only；同 key 幂等；capability 单次。 | 守卫冲突用例 + verify 失败用例 + 幂等两跑 + capability 复用拒绝 + journal 追加断言 | P1a-1, P1a-2, P1b-1, P1b-2, P2c-2 |
| **U7** | **残留账本与 OUT_OF_SCOPE 单列**：`Residual.kind ∈ {EXT,COG,OBS,COST,AUDIT}`；`disposition ∈ {OUT_OF_SCOPE, IN_SCOPE_UNRESOLVED}`；receipt 同时呈现 `residuals` 与 `out_of_scope`；不把设计性 AUDIT 说成失败。 | residue 账本用例 + receipt 双字段断言 + 分类对账 | P1a-4, P2a-2, P2c-1, P5.1 |
| **U8** | **认知投影 / supersede**：`cognitive` 同时含 `decision_refs`/`anchor_refs`/`contract_refs`/`superseded_decisions`/`confirmation`；只标 supersede 不删；锚点需人类确认（`pending` → `confirm()` 产生新 `confirmed` receipt；append-only）；契约只追加更正；旧决策仍可查（T3 因果链）。 | 决策+产物 supersede 用例 + 锚点确认用例 + 锚点不重写静态断言 + 契约更正用例 | P2b-3, P2b-4, P2c-1, P4.2, P5.1 |
| **U9** | **append-only 历史与 DAG 分支保留**：新 checkpoint `parents=[τ]`、`supersedes=head`、`branch_id` 可表达；旧分支可查、可重做；无删除历史。 | DAG 结构断言 + 旧分支保留 + 删除式撤销反例 | P1a-3, P1b-2 |
| **U10** | **事务式完成语义**：`complete ⇔ conflict=∅ ∧ skipped=∅ ∧ residuals=∅ ∧ undecidable=∅ ∧ cognitive.confirmation ∈ {not_required, confirmed} ∧ legs.session.status=ok ∧ legs.artifact.status=ok ∧ verify_all(R∪D(R))=pass ∧ target.coverage=complete`；`undecidable ⇔ target.coverage=undecidable ∨ 证据缺口`；`partial` = 其余（含 `target.coverage=partial`、`verify_all≠pass`、conflict/skipped/residuals 非空）；**skipped 必降级**；无安全点 = `BlockedOutcome`（不产 receipt）；`residuals` 仅指 `IN_SCOPE_UNRESOLVED`。 | 三态 verdict 真值表（含 target.partial / verify_fail / confirmation.pending）+ 独立 BlockedOutcome + 全 skipped 反例（不得 complete）+ 红先证 | P1a-2, P1a-3, P1b-2, P2b-1 |
| **U11** | **保留 / GC / redo / compact / fork / terminal 对称**：receipt/open branch 不 GC；redo 一等、对称 receipt 且幂等；compact 撤销 = 摘要 + 原文可重展开；fork 撤销 = `abandoned` 不删除；terminal 删除撤销 = tombstone restore，无 tombstone → `undecidable`；幂等类分派正确（creative 不复用 convergent 键）。 | GC 后 redo 用例 + compact 重展开 + fork abandoned + terminal restore + 幂等类矩阵 | P1a-5, P1b-2, P2a-1, P2b-2, P2b-3, P2b-4, P2c-2, P5.1 |
| **U12** | **边界不混同**：i18n canonicalizer 不在撤销语义判据内；DR drill 走 `restore(checkpoint_ref)`；跨会话/共享面按 F38/TSL capability；未授权跨面禁止；`public/` 未走 s0601 时逐字节不变；**`UndoIntent` 中 `mode=restore`/`kind=disaster` 非法（静态拒绝）**。 | 边界静态断言 + DR/undo 分列证据 + `public/` 指纹 + 跨面拒绝用例 | P3.2, P4.1, P4.2, P4.3（P3.1 仅提供旁路反例，不计 URSL 判据） |

**双向覆盖的唯一真相** = `checklist.md §一`。本节列出的承载 WP 与其逐条一致；若冲突，以 checklist 为准并回改本节。

### 3.1 验收剧本（八场景机测全集 = 7 undo + 1 DR；来自推演 §4.6）

| # | 场景 | `kind` / `scope` | τ 选择 | `COVERED` / `OUT_OF_SCOPE` | receipt 期望 |
|---|---|---|---|---|---|
| 1 | 误输入（打错字/发错消息） | `action` / `action`（或 `turn`） | 动作前安全检查点 | 消息/片段可回；外部未触发则 `OUT_OF_SCOPE=[]` | `verdict=complete` + `status=applied`（重复点击 `status=noop`） |
| 2 | 后悔（选错方案） | `cognitive` / `checkpoint` | 决策前安全检查点 | 产物可回 + 决策 supersede；已宣布决定 `OUT_OF_SCOPE=COG` | `partial`（若 in-scope 残留）或 `complete`（若无可回产物） |
| 3 | 长任务（几十轮后回头） | `action`/`cognitive` / `checkpoint` | 最近安全祖先（非全量快照） | 受影响路径 + `D(R)` 索引/投影 | `complete` 或 `partial` |
| 4 | 分叉（试另一条路） | `action` / `checkpoint` | 分叉点 | 旧分支保留；新分支 | `complete` |
| 5 | 压缩（compact 后想回原文） | `action` / `action`（`ref=compact action_id`） | 压缩前检查点 | 投影重展开；模型上下文旧值 `OUT_OF_SCOPE=OBS/COST` | `complete`（原文在） |
| 6 | 外部副作用（发 API/邮件） | `action` / `action` | 外部调用前检查点 | 本地文件可回；外部调用 `OUT_OF_SCOPE=EXT` | `complete`（仅覆盖面）+ 单列 OUT_OF_SCOPE；**不阻断** |
| 7 | 稀疏恢复（只回几个文件） | `sparse` / `selection` | 覆盖这些路径的最近检查点 | 指定路径 + `D(R)` 邻域；邻域外不变 | `complete` |
| 8 | 崩溃/掉电（**DR 面，非 undo**） | DR 面 / `checkpoint_ref` | 最后可验证检查点（系统选） | journal 可重建路径；崩溃窗口未知 `UNDECIDABLE` | DR receipt：`partial` / `undecidable`；不计 U1–U12 |

**边界场景（登记，不并入八场景；不得静默遗漏）**：

| 场景 | 处置 | 承载 |
|---|---|---|
| 删除会话/消息后后悔 | `kind=terminal`，`scope=action`；tombstone restore；无 tombstone → `undecidable` | U11 / P2b-4 / P1a-5 |
| 跨会话 / 共享面撤销 | 本地自由；跨面 capability + 审批；未授权 → `BlockedOutcome(no_capability)` | U12 / H-5 |
| capability 复用 | 单次消耗；复用 → `BlockedOutcome(capability_used)` | U6 / P1a-2 |
| redo 重复点击 | 同幂等键返回同一 receipt，`status=noop`；不重复执行 | U11 / P2b-2 |

> **注意 1**：场景 6 是 UM-5 的核心反例——旧推演 §3.2.7 的 `X≠∅ ⇒ partial` 对**原理不可覆盖**项不再适用；人类 2026-11-04 裁决优先。`OUT_OF_SCOPE` 必须被醒目呈现（UI 中 `out_of_scope` 非空时渲染项数 > 0），否则仍是「假 complete」。
> **注意 2**：场景 8 是 DR 面，使用独立的 `RestoreIntent`（§4.6），**不属于 `UndoIntent`**；P3.2 执行，判据不计 U1–U12。
> **注意 3**：P5.2 人类六场景 = B-1/2/4/5/6/7（误输入/后悔/分叉/压缩/外部副作用/崩溃）；崩溃场景为 DR 附加观感项，不并入 undo 判据。
> **注意 4（编号映射）**：`B-n` 是 `tasks.md §3.2.3` 的机测编号，**不等于**本表 `#n`：本表 #7=稀疏、#8=DR；tasks B-7=崩溃(DR)、B-8=稀疏。对账时以场景名而非编号为准。

### 3.3 `R` / `D(R)` / `verify_all` 定义（U6/U10 机判底座）

| 符号 | 定义 |
|---|---|
| `Eff_rev` | 本地可逆效果：文件写/删/改名/权限、消息/片段内容、可重建投影 |
| `Eff_irr` | 外部/不可逆效果：已发送、已支付、已发布、人类已批准、已消耗成本 |
| `W(τ, head)` | 当前分支上 `τ` 到 `head` 之间发生变更的对象/路径集合（只取 `scope(I)` 相关） |
| `R` | `(W(τ, head) ∩ scope(I)) ∩ Eff_rev`；**最小可逆集**，不扩大到全树 |
| `D(R)` | `{x | x.content_refs ∩ R ≠ ∅ ∨ x.index_depends_on R} \ R`；依赖闭包（索引/投影/引用） |
| `verify_all(S)` | 对 `x ∈ S`：比较**补偿后当前哈希**与 reverse_delta 的 `result_hash`（无则 `before_hash`）；`expected_post_image` 只是**补偿前守卫**（期望的当前后像），不用于 verify。全部等值=`pass`，任一不等=`fail`（失败项进 `conflict` 或 `residuals`） |

**性质（P2a-1 必须测）**：① `R ⊆ scope(I)`；② `X ∩ R = ∅`；③ `R ∪ D(R)` 对 `R` 单调（R 增则并集不缩；`D(R)` 自身可缩小）；④ `verify_all(R ∪ D(R))` 对同一输入幂等；⑤ 同 `request_intent_key` 重复调用不改变 `R`/`D(R)` 的解析结果。

### 3.2 符号定义（U3 自完备）

| 符号 | 定义 |
|---|---|
| `head` | 当前分支头 checkpoint |
| `lower_bound(I)` | 意图指向的时间下界（动作前/回合起点/检查点/选区前像） |
| `W(I)` | 意图作用域覆盖的对象/路径集（前像域） |
| `X` | `Eff_irr(I)`：原理不可覆盖集，映射为 `out_of_scope` |
| `safe(c)` | `c.coverage = complete`，或人类显式接受 `partial`；`undecidable` 不算安全点 |
| `dominates(c, W(I))` | `c.root` 覆盖 `W(I)` 中每个路径/对象的**前像** |
| `τ(I)` | 自动选择：`argmax_{c ∈ ancestors(head)} c.seq`，满足 `c.seq ≤ lower_bound(I) ∧ safe(c) ∧ dominates(c, W(I))`；不存在 → `BlockedOutcome(no_safe_checkpoint)` |
| `explicit_target(I)` | 人类显式指定 `scope.kind=checkpoint` 且 `ref={seq,root}`：**可绕过 `safe(c)`**（人类接受风险），但必须 `dominates(c, W(I))`；不满足 → `BlockedOutcome(no_scope_dominance)`；其 `target.coverage` 可为 `partial`/`undecidable`，进 receipt 真值表 |
| **τ tie-break** | 同 `seq` 异 `root`（分叉）时：① 优先 `branch_id == head.branch_id`；② 次选 `root` 字典序最小；③ 仍不唯一 → `BlockedOutcome(ambiguous_target)`。**不得任取**。P2a-1 用合成 DAG fixture 验证；真实 DAG 集成证据待 P1a-3 |
| **默认 turn** | `scope.kind=turn` 且 `ref` 缺省时，取请求时刻**最后一个已完成 turn** 的 id；`lower_bound(I)` = 该 turn 起点的检查点 |
| **`verify_all(S)`** | **定义见 §3.3（唯一版本）**；§3.2 不再展开 |

---

## 四、语义对象（设计级 DTO，**不是 public 契约**）

> 下面是 URSL 的**设计级**数据模型。若未来跨模块/跨进程暴露，须走 P4.1 三层投影 + s0601/Geass；**本文件不写 `public/`**。

### 4.1 `UndoIntent`

```python
UndoIntent = {
  "v": "eureka.undo.intent/1",
  "request_id": str,                  # 请求信封 ID；不参与幂等键（见 §4.5）
  "actor": "human" | "agent" | "system",
  "session_id": str,
  "kind": "action" | "cognitive" | "redo" | "sparse" | "terminal",
  "scope": {
    "kind": "action" | "turn" | "checkpoint" | "selection",   # 默认 turn
    "ref": str | {"seq": int, "root": str} | None,  # action/turn=string; checkpoint=object; selection=null
    "paths": list[str] | None
  },
  "policy": {
    "version": str,                       # 必填；幂等键的 policy_version 来源
    "mode": "in_place" | "branch",
    "allow_partial": bool,
    "confirmation": "none" | "on_anchor" | "on_public",
    "max_latency_ms": int
  }
}
```

**约束**：

- `scope` 四值必须全档可用；默认 `turn`（人类 F1）。
- **`disaster` 不在 `UndoIntent` 内**：DR 走独立的 `RestoreIntent`（§4.6），`actor=system`，目标由系统选最后安全点；不得走 `undo(intent)` 口径。**`mode` 不含 `restore`**；`restore` 只属于 `RestoreIntent` 类型本身。
- **能力型动作（compact/fork/regenerate 等，不含删除）不扩展 `kind`**：一律映射为 `kind=action` + `scope.kind=action` + `scope.ref=<capability instance key/action_id>`；能力名与幂等类由 F28 提供。
- **删除类能力（`session.delete`/`message.delete`/`part.delete`）固定映射为 `kind=terminal` + `scope.kind=action` + `ref=<capability instance>`**；不得映射为 `kind=action`（tombstone restore 专属语义）。
- **12 能力 → URSL 映射（P2a-1 唯一真相；逐项无二解）**：

| F28 能力 | 撤销该能力时的 `kind` | `scope.kind` | ref 语义 |
|---|---|---|---|
| `revert` | `redo`（撤销 revert = 重做；revert 本身是 URSL 执行机制，不作为普通目标） | `action` | 上一 revert receipt_id |
| `unrevert` | `action` | `action` | revert capability instance / message set |
| `compact` | `action` | `action` | compact action_id |
| `fork` | `action` | `action` | child session id（abandoned） |
| `title.update` | `action` | `action` | title update action_id |
| `session.delete` | `terminal` | `action` | session id（tombstone） |
| `message.delete` | `terminal` | `action` | message id（tombstone） |
| `part.delete` | `terminal` | `action` | part id（tombstone） |
| `part.update` | `action` | `action` | part update action_id |
| `regenerate` | `action` | `action` | regenerate action_id |
| `branch` | `action` | `action` | branch id（abandoned） |
| `export` | `action` | `action` | `export:<abs_path>`（本地，无核路由） |

> **消歧**：表中列是「**撤销该能力所产生的动作**」的 kind。`unrevert` 作为被撤销目标时 = `action`（再次 revert）；P2b-2 的「unrevert = redo」是**执行 unrevert 能力本身**（撤销一次 revert）的映射，两者不是同一层。`revert` 不作为普通撤销目标；撤销一次 revert = `redo`。
- `redo` 使用 `scope.kind=action`、`scope.ref=<receipt_id>`（**字符串**；redo 专属解释，ref 语义不是 action_id）指向上一 receipt；执行时由编译器解析到该 receipt 的 `redo_ref`；`mode=branch`（分支重做优先）；重复 redo 走同一幂等键。
- `terminal` 用于删除会话/消息后的 tombstone restore；`mode=in_place`；无 tombstone → `undecidable`，不猜。
- `selection` 的 `paths` 必须非空；`action/turn/checkpoint` 的 `paths` 可为空。
- `scope.ref` 为 `checkpoint` 时必须是 `{seq, root}` 对象；为 `action/turn` 时为字符串；为 `selection` 时**必须为 `null`**（唯一真相 = `scope.paths`）。
- **默认 `turn` 边界**：无已完成 turn → `BlockedOutcome(reason=no_previous_turn)`。
- **`action.ref` 缺失** → `BlockedOutcome(reason=no_action_target)`。
- **`redo` 指向不存在 receipt / `redo_ref=null`** → `BlockedOutcome(reason=receipt_not_found)` / `no_redo_target`。
- **显式 checkpoint 边界**：`τ` 必须是 `head` 的祖先；若跨分支，必须 `mode=branch` 且从该 `c` 新建分支（`parents=[c]`，`supersedes=head`）；否则 `BlockedOutcome(cross_branch_requires_branch)`。
- **`allow_partial=true`** = 人类显式接受 `target.coverage=partial`（等价于 `safe(c)` 的 partial 豁免），但仍必须 `dominates`；该豁免要求 `actor=human`，`agent` 不得代人类接受 partial。
- **`confirmation` 映射**：`none → cognitive.confirmation=not_required`；`on_anchor` 且 `anchor_refs` 非空 → `pending`（确认后 `confirmed`）；`anchor_refs=[]` → `not_required`；`on_public` 且 `contract_refs` 非空 → `pending`；`contract_refs=[]` → `not_required`。**`confirmation=none` 与 `anchor_refs`/`contract_refs` 非空共存 = 非法输入 → `BlockedOutcome(invalid_confirmation)`**；契约撤销永不自动，`contract_refs` 非空时必须 `confirmation=on_public`。
- **`max_latency_ms`**：执行器软 deadline；超时立即停止并把未完成项登记为 `IN_SCOPE_UNRESOLVED`；若同时存在 `target.coverage=undecidable` 或证据缺口，按 **undecidable 优先**；否则 `verdict=partial`。**不得**为赶 deadline 报 `complete`。
- **`actor`**：人类显式指定 undecidable/跨分支目标时必须是 `actor=human`；`agent` 不得绕过 `safe(c)`。
- **`kind/scope → 默认 mode`**（人类 F4 混合分叉）：`action`→`in_place`；`cognitive`→`branch`；`redo`→`branch`；`sparse`→`in_place`；`terminal`→`in_place`；fork/regenerate 等 creative 能力（经 `kind=action` 映射）→`branch`。人类可用 `policy.mode` 覆盖，但覆盖须留痕。
- **非路径对象**（决策/锚点/契约）的 `W(I)` 由其 `ref` 构成；`dominates(c, W(I))` 要求 `c` 的 checkpoint 覆盖这些 ref 的**前像**（决策记录/锚点版本/契约版本），不是「文件路径包含」。

### 4.2 `UndoPlan`

```python
UndoPlan = {
  "v": "eureka.undo.plan/1",
  "request_id": str,
  "session_id": str,
  "legs": {
    "session": list[str],            # 会话腿路径/对象
    "artifact": list[str]            # artifact 腿路径/对象
  },
  "target": {
    "seq": int, "root": str,
    "coverage": "complete" | "partial" | "undecidable",
    "reason": str
  },
  "reversible": list[str],            # R：最小可逆集
  "dependencies": list[str],          # D(R)：依赖闭包
  "out_of_scope": list[Residual],     # X：原理不可覆盖，单列
  "expected_post_image": dict[str, str],
  "capability_id": str,
  "mode": "in_place" | "branch",
  "confirmation_required": bool,
  "confirmation_scope": list[str]   # anchor/contract refs；空=不需确认
}
```

> `UndoPlan` **没有 `restore` 模式**；DR 面使用独立的 `RestoreIntent`/`RestoreReceipt`（§4.6），不复用本 DTO。`UndoPlan.out_of_scope` 元素 `disposition` 必须为 `OUT_OF_SCOPE`；`IN_SCOPE_UNRESOLVED` 只能出现在 receipt `residuals`。

### 4.3 `Residual`

```python
Residual = {
  "kind": "EXT" | "COG" | "OBS" | "COST" | "AUDIT",
  "disposition": "OUT_OF_SCOPE" | "IN_SCOPE_UNRESOLVED",
  "ref": str,
  "description": str,
  "compensable": bool,
  "proposed_compensation": dict | None
}
```

- `OUT_OF_SCOPE`：**原理上不可覆盖**（外部发包/已送达/已支付/已批准/审计记录等）；不阻断、不承诺、不伪装成可确认撤销。
- `IN_SCOPE_UNRESOLVED`：**承诺面内未完成**（conflict/skipped/no_delta/verify_failed）；驱动 `partial`。
- `compensable=true` 仅生成**建议**，不自动执行；需人类确认（`policy.confirmation` / EC-7）。
- `AUDIT` 是设计性保留，不是失败；**`AUDIT` 只能 `disposition=OUT_OF_SCOPE`**，不得进入 `IN_SCOPE_UNRESOLVED`/`residuals`。
- **必填性**：`kind/disposition/ref/description/compensable` 恒必填；`ref` 与 `description` 非空；`proposed_compensation` 仅在 `compensable=true` 时可为对象，否则 `null`。

### 4.4 `UndoReceipt`

```python
UndoReceipt = {
  "v": "eureka.undo.receipt/1",
  "receipt_id": str,                # 稳定身份；noop 的 original_receipt_id 指向它
  "request_id": str,
  "request_intent_key": str,
  "undo_key": str,
  "capability_key": str | None,     # F28 能力键；缺失=null + 证据
  "capability_id": str | None,      # F38 capability_id；审计关联
  "session_id": str,
  "target": {"seq": int, "root": str,
             "coverage": "complete" | "partial" | "undecidable"},
  "applied": list[str],
  "conflict": list[dict],
  "skipped": list[dict],
  "legs": {
    "session": {"applied": list[str], "conflict": list[dict],
                "skipped": list[dict], "status": "ok" | "partial" | "failed"},
    "artifact": {"applied": list[str], "conflict": list[dict],
                 "skipped": list[dict], "status": "ok" | "partial" | "failed"}
  },
  "residuals": list[Residual],       # 仅 IN_SCOPE_UNRESOLVED
  "out_of_scope": list[Residual],    # 仅 OUT_OF_SCOPE（单列，永不混入 verdict）
  "undecidable": list[str],
  "verdict": "complete" | "partial" | "undecidable",   # 只描述 COVERED 面；BLOCKED 不产 receipt
  "new_ref": {"root": str, "seq": int} | None,
  "cognitive": {
    "decision_refs": list[str],
    "anchor_refs": list[str],
    "contract_refs": list[str],
    "superseded_decisions": list[str],
    "confirmation": "not_required" | "pending" | "confirmed" | "rejected"
  },
  "redo_ref": {"root": str, "seq": int} | None,
  "status": "applied" | "noop" | "confirmed",
  "confirmation_of": str | None,   # status=confirmed 时指向 pending receipt_id
  "original_receipt_id": str | None,  # status=noop 时指向首次 receipt
  "ts": str
}
```

> **T2 回修扩展**：取消/抢占诚实度字段（`cancelled` / `preempted` / `coverage`）与 verify 失败 residual 语义以 **§13.1 / §13.5** 为准；本段保留基线定义，不重复。

**判定规则（唯一版本；与 UM-8 / U10 一致）**：

```
verdict = complete     ⇔ conflict=∅ ∧ skipped=∅ ∧ residuals=∅ ∧ undecidable=∅
                         ∧ cognitive.confirmation ∈ {not_required, confirmed}
                         ∧ legs.session.status = "ok"
                         ∧ legs.artifact.status = "ok"
                         ∧ verify_all(R ∪ D(R)) = pass ∧ target.coverage = complete
verdict = undecidable  ⇔ target.coverage=undecidable
                         ∨ undecidable 列表非空（证据缺口）
verdict = partial      ⇔ 非 complete 且非 undecidable（**undecidable 优先于 partial**）
                         （即 conflict/skipped/residuals 非空，或 verify_all≠pass，
                           或 target.coverage=partial，
                           或 legs.session.status≠ok，或 legs.artifact.status≠ok）
```

- **无安全点 → `BlockedOutcome(reason=no_safe_checkpoint)`**，**不产出 `UndoReceipt`**（U3）；不得用 `target` 缺失的假 receipt 表示。
- `target.coverage=undecidable` **只能由人类显式指定检查点进入**；自动 τ 选择不会选 `undecidable`（`safe(c)` 排除）。显式指定路径见 §3.2。
- **legs 聚合**：`applied/conflict/skipped = legs.session ∪ legs.artifact` 的对应并集；任一腿 `status ≠ ok` → 顶层 `verdict ≠ complete`。非 revert 能力可令 `legs.artifact = {applied:[],conflict:[],skipped:[],status:"ok"}`；不得省略该腿。
- `verdict` 与 `target.coverage` **不同名不同义**：前者是本次撤销对 COVERED 面的总判定，后者是所选检查点自身的覆盖率。
- `residuals` 仅指 `IN_SCOPE_UNRESOLVED`；`out_of_scope` 不参与 `verdict` 判定（人类 F2/F7），但 receipt 必须同时呈现两者。
- `original_receipt_id` 是**状态相关引用**：`noop` → 首个 applied receipt；`confirmed` → 被确认的 pending receipt。两者不得混用。
- `status=noop` 是幂等命中；返回首次 receipt 字段副本，并覆盖 `receipt_id=<新>`、`request_id=<本次>`、`status=noop`、`original_receipt_id=<首个 status=applied 的 receipt_id>`、`ts=<本次>`；不得产生新副作用。
- **必填性**：`v/receipt_id/request_id/session_id/status/ts/target` 恒必填；`applied/conflict/skipped/residuals/out_of_scope/undecidable` 恒为数组（可为空）；`cognitive` 恒为对象；`residuals` 元素 `disposition` 必须为 `IN_SCOPE_UNRESOLVED`，`out_of_scope` 元素必须为 `OUT_OF_SCOPE`。

### 4.5 幂等键（两级；**不与 F28 能力键竞争**）

```
request_intent_key = H(session_id, kind, scope.kind,
                       resolved_scope_ref, sorted(scope.paths or []),
                       intent.policy.version, intent.policy.mode,
                       intent.policy.allow_partial, intent.policy.confirmation,
                       intent.actor)
undo_key           = H(session_id, target.root, target.seq, sorted(R),
                       request_intent_key)
```

- **`request_intent_key`（前置、稳定）**：`resolved_scope_ref` = 默认 turn 解析后的具体 turn id（不是 `null`）；含 `policy.mode/allow_partial/confirmation`，因此 F4 mode 覆盖不会命中旧收据。不含 τ/R/request_id；重复点击在 τ 选择前命中 receipt 索引，直接返回 `noop`，不会因 head 漂移而 miss。
- **`undo_key`（后置、审计）**：含 `target.root + target.seq + R`；用于同 seq 异 root（G7 分叉）不碰撞，并防实际补偿重复执行。
- **与 F28 能力键的分工**：F28 `cap.<capability>:...` 是**下层能力调用**的幂等键（机制/桥/渲染三处同源）；URSL 不替换它，只在自己的 receipt 中记录 `capability_key`。`request_intent_key` 是**URSL 事务**的幂等键；两者不得互相冒充。
- **`request_id` 不参与键**：重复点击可生成新 `request_id`，但 `request_intent_key` 不变。
- **`policy_version` 来源** = `intent.policy.version`（必填字符串；策略模板版本）。
- 同 `request_intent_key` 第二次调用：返回首次 receipt 字段副本，并覆盖 `receipt_id=<新>`、`request_id=<本次>`、`status=noop`、`original_receipt_id=<首个 status=applied 的 receipt_id>`、`ts=<本次>`；不得再次执行 `comp`。
- 不同 `policy_version` 视为不同意图，但必须各自留痕，不得叠加副作用。
- `redo` 的 `scope.ref` = 上一 receipt 的 `receipt_id`（字符串）；执行时解析到 `redo_ref`；重复 redo 同 `request_intent_key` 返回 `noop`。
- **F28 键缺失**时：`capability_key=null`，URSL 仍可用 `request_intent_key` 防重复，但必须登记 `capability_key_missing` 证据；不得自造 F28 键。

### 4.6 `RestoreIntent`（DR 面，**不是 `UndoIntent`**）

```python
RestoreIntent = {
  "v": "eureka.restore.intent/1",
  "request_id": str,
  "actor": "system",
  "session_id": str | None,
  "checkpoint_ref": {"seq": int, "root": str},
  "policy": {"allow_partial": bool, "max_latency_ms": int}
}
```

- **本类型即 restore，无 `mode` 字段**；不得把 `UndoIntent` 复用于 DR。
- **目标由系统选**（最后可验证安全点），人类只决定是否接受；不表达「撤销某个动作」。
- 成功判据 = 系统不变量：目标 MD5 复原、邻域/排除面不变、`applied == affected`、capability 消耗、tombstone 不复活、journal/ROOT 一致、coverage 诚实。
- **不计 U1–U12**；由 P3.2 独立取证。`undo(intent)` 不得借用 `restore` 的判据，反之亦然。

```python
RestoreReceipt = {
  "v": "eureka.restore.receipt/1",
  "request_id": str,
  "checkpoint_ref": {"seq": int, "root": str},
  "applied": list[str],
  "conflict": list[dict],
  "coverage": "complete" | "partial" | "undecidable",
  "status": "applied" | "failed",
  "ts": str
}
```

> `RestoreReceipt` 与 `UndoReceipt` **类型分离**；无 `verdict/out_of_scope/redo_ref` 字段。
> **T2 回修**：`RestoreReceipt` 新增 `skipped`（MINOR，生产输出实际包含），以 **§13.3 P1-4** 为准。

### 4.7 `BlockedOutcome`（显式终态，**不是 receipt**）

```python
BlockedOutcome = {
  "v": "eureka.undo.blocked/1",
  "request_id": str,
  "session_id": str | None,
  "status": "blocked",
  "reason": "no_safe_checkpoint" | "no_scope_dominance" | "ambiguous_target"
            | "invalid_confirmation" | "no_selection_paths" | "no_previous_turn" | "no_action_target" | "receipt_not_found" | "no_redo_target" | "cross_branch_requires_branch"
            | "no_capability" | "capability_used"
            | "control_version_unsupported",
  "evidence": dict,
  "ts": str
}
```

- `BLOCKED` **不产出 `UndoReceipt`、不产出 `UndoPlan`**；不得用 `verdict=undecidable` 冒充。
- `reason` 必须来自枚举；`evidence` 记录判定所需的最小证据（如候选检查点列表/缺失的 capability/未裁的 H 项）。
- `BlockedOutcome` 也是可审计的 append-only 事件。

### 4.8 必填性总表（U2 机判口径）

| DTO | 恒必填 | 恒为数组/对象（可空） | 条件必填 |
|---|---|---|---|
| `UndoIntent` | `v/request_id/actor/session_id/kind/scope/policy.version` | `scope.paths`（可为 null） | `action.ref` 必填；`turn.ref` 可缺省（默认=最后已完成 turn）；`checkpoint.ref={seq,root}`；`selection.ref=null` 且 `paths` 非空；`policy.mode` 缺省=kind 映射（§4.1），`allow_partial` 缺省=false，`confirmation` 缺省=none，`max_latency_ms` 缺省=0（无 deadline；H-3 另裁） |
| `UndoPlan` | `v/request_id/session_id/legs/target/reversible/dependencies/out_of_scope/expected_post_image/capability_id/mode/confirmation_required/confirmation_scope` | `legs.session/artifact`、`reversible/dependencies/out_of_scope/confirmation_scope` | `target.seq/root/coverage/reason` 四字段齐；`legs.session/artifact` 为 `list[str]`（**无 status**）；`out_of_scope` 元素 `disposition=OUT_OF_SCOPE` |
| `UndoReceipt` | `v/receipt_id/request_id/request_intent_key/undo_key/session_id/target/applied/conflict/skipped/legs/residuals/out_of_scope/undecidable/verdict/cognitive/status/ts` | `applied/conflict/skipped/residuals/out_of_scope/undecidable` | `legs.session/artifact` 的 `applied/conflict/skipped/status` 必填；`cognitive.confirmation` 必填；`status=noop` → `original_receipt_id` = 首个 applied receipt；`status=confirmed` → `confirmation_of` = pending receipt_id、`original_receipt_id` = pending receipt_id；`capability_key/capability_id` 可为 null；`new_ref/redo_ref` 可为 null |
| `Residual` | `kind/disposition/ref/description/compensable` | `proposed_compensation`（可 null） | `compensable=true` 时建议对象 |
| `BlockedOutcome` | `v/request_id/status/reason/evidence/ts` | `session_id`（可 null） | — |
| `RestoreIntent` | `v/request_id/actor/checkpoint_ref/policy` | `session_id`（可 null） | — |
| `RestoreReceipt` | `v/request_id/checkpoint_ref/applied/conflict/coverage/status/ts` | `applied/conflict/skipped` | — |

> **T2 回修字段**：`UndoReceipt.cancelled/preempted/coverage` 与 `RestoreReceipt.skipped` 的必填性/语义以 **§13.1 / §13.3** 为准；本表保留基线口径。

### 4.9 协议信封（`cui.undo/1.0.0`）

- `cui.undo/1.0.0` 是 **URSL 语义信封**：承载 `UndoIntent/UndoPlan/UndoReceipt/BlockedOutcome` 的版本化字段；**不是**第二套存储/回滚协议，也不替代 F38 `cui.control/1.1.0`。
- 与 F38 的关系：URSL 经 `cui.control/1.1.0` 调用机制，产出 `cui.undo/1.0.0` 信封给 UI/审计。
- 1.0.0 内字段变更 = MINOR/PATCH；删除/改类型 = MAJOR；未识别版本 → `BlockedOutcome(control_version_unsupported)`。

### 4.10 `confirm(receipt_id, decision, actor)`（U8 状态机）

- `pending` receipt **不得原地更新**（UM-6 append-only）；确认/拒绝产生**新 receipt**：`status=confirmed`、`confirmation_of=<pending receipt_id>`、`original_receipt_id=<pending receipt_id>`、`receipt_id=<新>`。
- `decision=accept` → `cognitive.confirmation=confirmed`，按当前证据重算 `verdict`；`decision=reject` → `cognitive.confirmation=rejected`；若 `target.coverage=undecidable` 或证据缺口，按 **undecidable 优先**；否则 `verdict=partial`（不得 complete）。
- 确认动作本身 append-only 入 journal；旧 pending receipt 保留可查。
- 无 pending receipt / receipt_id 不存在 → `BlockedOutcome(receipt_not_found)`。

---

## 五、接口边界

### 5.1 我消费什么（输入）

| # | 输入 | 来源 | 形态 | 不可用降级 |
|---|---|---|---|---|
| 1 | journal / checkpoint DAG / root / CAS / rollback / coverage / retention / policy \| F38 `cui.core` 语义（经组合根暴露；不直接 import）+ `cui.control/1.1.0`（方法） | 端口/协议 | 对应 U 判据 `undecidable`；不得自建替代 |
| 2 | 能力语义 / 幂等类 / 三处同源键 | F28 `capability_semantics` + `capability_matrix_frozen.md §五` | 能力键 + 分类 | 不可用 → 门状态 `BLOCKED(f28_semantics_unavailable)`；不得另立能力名 |
| 3 | 会话/消息/片段/turn 结构 | 核经 U0 桥（F28 WP2） | `cui.signals` / 会话 API | 不可用 → 门状态 `BLOCKED(instance_mismatch)`；登记不可判定 |
| 4 | 收据呈现位置与交互 | cherry（F28 H 组） | UI 片段 | 不可用 → 门状态 `BLOCKED(ui_unavailable)`；P2 可先出机器收据 |
| 5 | 保留/GC 策略 + tombstone | F38 `_contract §14` / `policy` / retention | policy + tombstone | 不可用 → U11 GC/terminal 用例 `undecidable`；不得默认永久保留；无 tombstone 时 `terminal` 判 `undecidable` |

### 5.2 我产出什么（输出）

| # | 产出 | 消费方 | 闭合判据 | 载体 |
|---|---|---|---|---|
| 1 | `UndoIntent/Plan/Receipt/Residual` 语义契约 | F38/F28/UI/GN-004 | U2 | 本文件 + P4.1 schema 模板 |
| 2 | `intent → plan → receipt` 编译器（纯语义，无 IO） | F28 桥/UI、P5 | U3–U10 | **P2a-1 单一 owner**（τ/R/D(R)/comp/residual/supersede）；P2b 只做能力接线 |
| 3 | receipt 投影（机器 + 人话字段） | UI、人类 | U7/U8 | P2a-2 |
| 4 | 决策登记（F1–F9 + T1–T18） | 接续者/GN-004 | U1 | `note.md` |
| 5 | 双通道测试计划（A + MDLT v2） | 执行者/GN-004 | U6/U10 | `tasks.md §三` + `checklist.md §四` |

### 5.3 明确不产出（防过度建设）

1. 不建第二套 journal/CAS/rollback/coverage。
2. 不把 F38 改成「任意时刻全量时间旅行机」；默认仍稀疏/抗灾。
3. 不让 UI 直接调核或 `cui.core`；只经桥/URSL。
4. 不重写 journal / 锚点 / 契约；只 append + supersede。
5. 不删除分支/会话来「撤销」；用 tombstone/abandoned。
6. 不在 `coverage` 不完整时声称 `complete`。
7. 不把 i18n 键序当成撤销语义。
8. 不把回退演练当成撤销验收。

### 5.4 URSL 编译器落位（H-2/V-URSL-1）与跨模块传输（P4.3/V-URSL-3）

- **语义编译器**（纯函数/状态机，无 IO）建议落 `modules/模块3_控制面闸门/undo_semantics/`：它属于「能力语义 + 控制面」域，与 F28 `capability_semantics` 同侧；**不 import `cui.core`/`cui.adapters`**。
- **机制调用**只经 `cui.control/1.1.0`（MINOR 新增 undo/restore；F38 G9 组合根）；组合根 `cui.api` 可 import core+adapters（F38 `_contract §14.2`），URSL 不越层。
- **跨模块传输**（in-process facade vs 本地 IPC/HTTP）是**架构分叉**，必须在 P4.3 由人类裁决（见 §七 V-URSL-3）；未裁前不得新建第二通道。
- **F38/F28 既有文件不改**：P0 只提接口；P1/P2 由各自 owner 在其写面内实施。

---

## 六、与 F28 / F38 的契约关系

### 6.1 三层分工（不可互换）

| 层 | 回答的问题 | 拥有 | 不拥有 |
|---|---|---|---|
| **F38 / `cui.core`** | 「怎么安全地回到某个 root、只动哪些路径、覆盖是否完整」 | journal、checkpoint DAG、root/CAS、rollback、coverage、retention、anti-disaster | 用户意图、UI、能力命名 |
| **F28** | 「用户点了什么、这个能力在 eureka 语义下叫什么、幂等键是什么」 | revert/unrevert/compact/fork、幂等类、能力矩阵、三处同源 | 存储/哈希/回滚原语 |
| **URSL** | 「人类意图如何编译成 F38 能执行的计划，并翻译回人话收据」 | `UndoIntent/Plan/Receipt`、τ/R/D/X、补偿编排、残留、supersede | 第二套回滚实现 |

### 6.2 依赖方向

```
UI (cherry) ──intent──▶ URSL ──plan──▶ F28 能力语义 / F38 cui.control
                          │                    │
                          └──── receipt ◀──────┘
```

- **URSL → F38**：只经 `cui.control/1.1.0`（`checkpoint_ref` / `issue_capability` / `verify_capability` / `healthz` / `get_settings` / `put_settings` + G9 新增 `undo/restore`）；语义信封为 `cui.undo/1.0.0`。**1.0.0 服务端不支持 1.1.0 方法时，客户端须降级为 `BlockedOutcome(control_version_unsupported)`，不得静默失败**。
- **URSL → F28**：只消费能力键/幂等类/会话腿语义；不复制值。
- **F38/F28 → URSL**：不得反向 import；收据/编译器是 URSL 的产出。

### 6.3 与 F38 承诺的对齐（人类 F5/F8/F9）

| 项 | URSL 口径 | 不另立 |
|---|---|---|
| 保留 / GC | 按 F38 `retention` + keep-set；**receipt/open branch 不 GC** | 不新建保留策略 |
| 压缩撤销 | 摘要 + 原文可重展开（原文来自 journal）；摘要标 superseded | 不把 compact 当删除 |
| 分叉撤销 | `abandoned`，不删除 | 不新建分支模型 |
| 跨会话 / 共享面 | 本地自由；跨面 capability + 审批；禁止未授权跨面 | 不走 TSL 之外的私了 |
| 抗灾 | `restore(checkpoint_ref)`，系统选目标；FC27 口径 | 不把 DR 写成 undo |

### 6.4 与 F28 现有判据的接口

- URSL 不重写 F28-C2/C3/C4/C5/C6；P2 的验收须**回填/扩展**这些判据（尤其 C2 语义、C3 桥、C4/C5 呈现、C6 跨层幂等）。
- F28 的 `revert` 双腿化（U1 缺口）由 P2b-1 承载；其闭合仍归 f28-C2/C3/C4，不另立 f28 判据。
- F28 的 `unrevert/compact/fork` 撤销语义由 P2b-2/P2b-3/P2b-4 承载；F28 的 U2–U4 缺口须在 P2 闭合。

---

## 七、[V] 节点与需人类裁项

### 7.1 [V] 价值判断节点（双重闸门：GN-004 + 人类）

| # | [V] 节点 | 触发时机 | 说明 |
|---|---|---|---|
| **V-URSL-1** | **P0 语义契约冻结** | 本文件 + topology/tasks/checklist/note 完成 + GN-004 T1 后 | 冻结 `UndoIntent/Plan/Receipt`、U1–U12、F1–F9 映射、`OUT_OF_SCOPE` 首版清单（H-1）、编译器落位（H-2）；批准后方可进入 P1 |
| **V-URSL-2** | **契约边界 / public 暴露** | P4.1 模板完成、P4.2 若需 `public/` | 走 s0601 + Geass + 人类；URSL 不直接编辑 `public/` |
| **V-URSL-3** | **跨模块传输架构分叉** | P4.3 方案对比后、P2b/跨模块接线前 | in-process facade vs 本地 IPC/HTTP；新建通道属架构分叉（AGENTS §4.11） |
| **V-URSL-4** | **一等撤销体验终验** | P5 完成、六场景活测后 | 人类签收；不替代 GN-004 |

### 7.2 需人类裁项（非 [V]，但阻塞对应 WP）

| # | 裁项 | 为什么必须人裁 | 默认建议（未批不得执行） |
|---|---|---|---|
| H-1 | `OUT_OF_SCOPE` 首版清单边界（哪些属「原理不可覆盖」） | 定义产品承诺边界；分类错了会变成过度承诺或过度治理 | 仅外部世界已发生副作用 + 已生效的人类承诺 + 审计记录 + 已消耗成本；其余一律 `COVERED` |
| H-2 | URSL 编译器落位（模块3 vs 新模块）与跨模块传输 | 架构分叉/不可逆路径（§4.11）；**落位子项须在 V-URSL-1 一并裁**，否则 P2a-1 不得启动 | 模块3 纯语义 + `cui.control` 端口；不开新进程通道 |
| H-3 | 撤销 UI 交互延迟目标 | 产品承诺，不与 FC27 抗灾 RTO 混用 | 动作级 <1s、检查点级 <5s；超出显示进度 |
| H-4 | 压缩后「模型上下文丢失」归类 | 语义判断（残留 vs OUT_OF_SCOPE） | `OUT_OF_SCOPE(kind=OBS/COST)`；不伪装可回 |
| H-5 | 跨会话/共享面审批路径细则 | 权力治理；F9 只给方向 | 本地自由；跨面 capability + 审批；禁止自动 |
| H-6 | 撤销是否自动写 `current-note`/锚点 | 锚点纪律 | **不自动**；只追加 receipt 引用，由上层决定 |

> `[V]` 不因 GN-004 通过而免于人类裁决。子代理可在自身委派范围内自行发起并闭环 GN-004；不得越级宣称闭合；越级/人类裁决点返回闸门包 → 上级裁决 → 同一 `task_id` 续接。

---

## 八、红线（写边界与禁止操作）

0. **P0 写边界**：只写 `.trae/specs/ursl-undo-semantics/**` + `.trae/documents/`；**P0 不写 `test_reports/`**（证据由 P1–P5 执行叶写 `test_reports/ursl/**`）。
1. **不改 `public/`**：任何 `public/` 变更只走 s0601；未走时逐字节不变（指纹核对）。
2. **不改 F28/F38 既有锚点**：P0 只读；P1/P2 由其 owner 写。
3. **不建第二套回滚**：URSL 不得自建 journal/CAS/rollback/coverage；UI 不得自己回滚。
4. **不阻断撤销**：不得以「可能有外部副作用」为由禁止撤销；原理不可覆盖项直接 `OUT_OF_SCOPE`。
5. **不伪装 complete**：`skipped/conflict/residuals(IN_SCOPE_UNRESOLVED)` 任一存在即降级；`OUT_OF_SCOPE` 不得被说成「已撤销」。
6. **不删除历史/分支/会话**：append-only；tombstone/abandoned。
7. **不重写锚点/契约**：只追加更正；锚点 supersede 需确认。
8. **不越级宣称闭合**：P0 只可宣称 U1 达成候选；U2–U12 未闭合。
9. **不 git / 不起 dev / 不碰共享核 4096 / 桥 8770**（P0）。

---

## 九、风险与降级

| 风险 | 缓解 |
|---|---|
| URSL 沦为「第二套回滚」 | UM-1/UM-3/UM-4 + P4.1 import 边界静态断言 + GN-004 专问 |
| `OUT_OF_SCOPE` 被滥用成「什么都不承诺」 | H-1 白名单 + U4 反例（把可覆盖项标 OUT_OF_SCOPE 即红）+ receipt 双字段 |
| `complete` 假绿 | U10 六格真值表 + 全 skipped 反例 + 红先证 |
| F38 G1 反向 delta 仅内存导致 fresh-process 撤销失败 | P1a-1 持久化 + 进程重启用例；未修前 U6 = 当前不可判定 |
| F38 G4 skipped 不降级导致收据撒谎 | P1a-2 修复 + 全 skipped 反例 |
| F38 G7 单亲导致重做/分叉不可表达 | P1a-3 DAG 边 + 旧分支保留用例 |
| 双腿 revert 只回会话不回文件 | U5 + P2b-1 单收据断言 + 双腿失败反例 |
| UI 延迟目标与 FC27 抗灾 RTO 混用 | H-3 分开登记；UI 目标不写入 FC27 |
| i18n 被误当撤销语义 | UM-11 + U12 + P3.1 边界声明 |
| 回退演练被误当撤销验收 | UM-11 + U12 + P3.2 分列证据 |
| 跨会话撤销变成「改写别人的历史」 | H-5 + F38/TSL capability；未授权即拒绝 |

> **ACCEPT-RISK（P1-6，2026-11-05）**：**plan 必须来自受信 P2a 编译器**；`transport` / DTO / F38 入口只校验结构（`legs == R ∪ D(R)`、两腿不相交、字段形状），**不校验路径/对象的语义身份**。raw plan 显式把 session 对象放进 `artifact` + `reversible` 属于**未受信输入**，产品路径不使用。当前**不新增编译器/签名机制**；限制性说明与当前行为断言 = `test_reports/ursl/gn004_fix_20261105/ACCEPT_RISK.md` + `accepted_risk_probe.py`。

---

## 十、重开条件

| 触发 | 动作 |
|---|---|
| 人类对 F1–F9 任一裁决变化 | 重评 U3/U4/U8/U11 与 P1/P2 波次 |
| `OUT_OF_SCOPE` 白名单变化 | 重评 U4/U7；重算八场景期望 |
| F38 V1/V1.2 范围变化（G1–G10） | 重评 P1 依赖与 U6/U9/U10 |
| F28 I4 契约边界变化 | 重评 P4 与 P2b-1 双腿契约 |
| 跨模块传输裁决变化 | 重评 V-URSL-3 与 P2/P5 |
| F38/F28 既有判据变化 | 重评 §6.4 接口映射；不另立第二套 |
| 发现 URSL 需自建机制 | **阻断**：回到 UM-1/UM-3，重评是否越界 |

---

## 十一、交接状态（三段）

- **(1) 工程过程**：读推演 §十一 + SUMMARY + F28/F38 锚点 + `模块14/cui` 代码 → 抽出缺口 G1–G10/U1–U6 → 按人类 F1–F9 裁决定 U1–U12 → 产出五档。
- **(2) 交接状态**：**P0 规划面完成候选**；U1 待 GN-004 + 人类 [V]；U2–U12 **未闭合**；P1–P5 未开工。三值 = `未闭合`。
- **(3) 最终结果**：本文件 + topology/tasks/checklist/note；本会话未写产品代码/public/cherry/F28/F38/S5 四锚；`current-note.md` 中的 URSL 状态块（文件 mtime 2026-11-04 23:52）非本会话写入，归属待主线程确认；未起 dev、未碰共享面、未 git。
- **(4) G2 全局锚点同步（主线程 closeout，强制）**：V-URSL-1 通过后由**主线程**更新 `current-note.md` 七字段（新增 URSL 支线状态、未闭合项、接续入口），并登记 P0 闭合；子代理只读 `current-note`。**G2 未完成 → 不得宣称 URSL 全局闭合**（rules-5 §1.4）。

---

## 十二、执行注记（append-only；P2a-1，2026-11-05）

> 本节只登记执行事实，不改写 §二/§三/§四 的语义契约；三值 = `未闭合`（待独立 GN-004 / 上级复核）。

- **落位（H-2 已裁）**：`modules/模块3_控制面闸门/undo_semantics/`。
- **交付**：`dto.py` / `mapping.py` / `compiler.py` / `receipt.py` / `residue.py` / `__init__.py`；测试 5 文件（`test_undo_semantics_{mapping,compiler,receipt,residue,boundary}.py`）。
- **接口**：`compile_intent(intent, capability_matrix, checkpoint_view) -> UndoPlan | BlockedOutcome`；`apply_plan_result(plan, execution_result) -> UndoReceipt`；append-only `ResidueLedger`。
- **能力映射**：12 能力 → `kind/scope/mode/幂等类/可逆性`；幂等类取自 f28 `capability_semantics`，不一致即 `CapabilityMatrixMismatch`（fail-closed）。
- **cognitive refs 来源**：`decision_refs/anchor_refs/contract_refs` 由编译器输入视图 `ChangeRecord` 提供、从目标窗口聚合；`UndoIntent` 不扩展字段（对齐 P4.1 契约 `additionalProperties:false`）。
- **证据**：`test_reports/ursl/p2a_compiler_20261104/`（GREEN 98 passed / 12 skipped；RED 12 failed 按设计；收集 110；模块3 回归 477 passed / 16 skipped）。
- **未闭合残余**：真实 F38 DAG 集成（P1a-3）、F38 签发的 `capability_id`（P1b-1/P2b-1）、`cui.undo/1.0.0` 传输（V-URSL-3）、执行期 verify/守卫（P1/P2b）、从 checkpoint 自动推导 cognitive refs（P2b-3/4）。
- **写边界**：未改 F38 `cui/**`、模块0、cherry、`public/`；未起 dev；未碰共享核/桥；未 git。

















































































---

## 十一、P0 修复与单编译器重构（append-only，2026-11-05）

> **状态：未闭合。** 本节只登记 P0-4 重构与 P0-1/2/3/5/6/7 修复的实现口径与证据；闭合仍待主线程再拉 GN-004 T2。

### 11.1 双语义路线落地（人类 2026-11-04 裁决 A）

```
UndoIntent / RecoveryIntent
        │
        ▼
P2a 编译器内核（模块3 undo_semantics；唯一语义 owner）
  compile_intent / compile_recovery
        │  ExecutionRequest {plan, request_intent_key, undo_key, receipt_id}
        ▼
F38 执行器（cui.api.ControlServer.undo/recovery/restore）
  DAG / per-checkpoint reverse delta / capability / rollback / marker / retention
        │  ExecutionResult
        ▼
P2a 收据编译（apply_plan_result / apply_recovery_result）
        │
        ▼
UndoReceipt / RecoveryReceipt
```

- **P0-4**：删除 F38 `ControlServer.undo` 的 `intent → target → key → receipt` 语义编译；F38 只接受 P2a 产出的 `UndoPlan`/`RecoveryPlan`（经 `to_execution_request()` 信封）并执行。
- **边界**：F38 不 import 模块3；组合根 `undo_semantics/orchestrator.py` 以注入 `PlanExecutor` 的方式编排，不 import `cui.*`。传输（IPC/HTTP）仍待 V-URSL-3，当前 in-process。
- **键统一**：`request_intent_key` / `undo_key` / `recovery_key` 由 P2a 计算并经执行信封传递；F38 不重算。

### 11.2 P0-1 / P0-2 / P0-3（P2a）

| # | 修复 | 判据 |
|---|---|---|
| P0-1 | 显式 `scope.paths` 是作用域上界；`paths=[]` = 无操作；`_window_changes` 始终按解析作用域过滤 | `R ⊆ scope(I)`；空选区不扩大为全窗口 |
| P0-2 | `apply_plan_result` 检查 `applied ⊇ R ∪ D(R)`；缺口登记为 `IN_SCOPE_UNRESOLVED` 残留，verdict 降级 | 空/不完整执行结果不得 `complete` |
| P0-3 | plan 的 `out_of_scope` 与 execution 的 `out_of_scope` 取并集，永不覆盖/清空 | EXECUTION 只能追加 OUT_OF_SCOPE |

### 11.3 Recovery profile（P2a）

- 新增 `RecoveryIntent` / `RecoveryPlan` / `RecoveryReceipt` / `DependencyView`（代码定义在 `undo_semantics/dto.py`；本段为语义唯一说明）。

```python
RecoveryIntent = {
  "v": "eureka.recovery.intent/1",
  "request_id": str, "actor": "system"|"human"|"agent",
  "session_id": str, "reason": "health"|"invariant"|"incident"|"operator",
  "authority": "guard"|"operator"|"agent"|"human",
  "target": "last_safe" | {"seq": int, "root": str},
  "quarantine": bool,
  "policy": {"version": str, "allow_partial": bool, "max_latency_ms": int}
}

RecoveryPlan = {
  "v": "eureka.recovery.plan/1",
  "request_id": str, "session_id": str,
  "legs": {"session": list[str], "artifact": list[str]},
  "target": {"seq": int, "root": str, "coverage": Coverage, "reason": str},
  "reversible": list[str], "dependencies": list[str],
  "out_of_scope": list[Residual], "expected_post_image": dict[str, str],
  "capability_id": str, "mode": "in_place"|"branch",
  "confirmation_required": bool, "confirmation_scope": list[str],
  "recovery": {"reason": str, "authority": str, "quarantine": bool,
               "target_selector": "last_safe"|"checkpoint_ref",
               "rto_target_ms": int|None}
}

RecoveryReceipt = {
  "v": "eureka.recovery.receipt/1",
  "receipt_id": str, "request_id": str,
  "request_intent_key": str, "recovery_key": str, "session_id": str,
  "target": {"seq": int, "root": str, "coverage": Coverage},
  "applied": list[str], "conflict": list[dict], "skipped": list[dict],
  "coverage": Coverage,
  "quarantine": {"applied": bool, "branch_id": str, "checkpoints": list[str]},
  "rto_ms": int|None, "sa": float|None,
  "verdict": "complete"|"partial"|"undecidable",
  "status": "applied"|"noop"|"failed", "ts": str
}
```

- **无风险分级**：以上 DTO 不含 `risk_level`/`risk_class`；触发权威只由 `authority` 表达。
- `compile_recovery(intent, checkpoint_view, dependency_view, safe_oracle)`：
  - `target=last_safe`：沿 DAG 回溯到最近 `safe(τ)`；
  - `target={seq,root}`：显式目标，仍须 `safe(τ)`（人类 `allow_partial` 可显式接受 partial）；
  - scope = 受影响闭包（τ 后变更对象 + 依赖闭包）；
  - `quarantine` 标记随计划传递；**不内置风险分级**（无 `risk_level` 字段）；
  - 无安全点 / 跨分支未隔离 → `BlockedOutcome`，不产 receipt。
- `safe(τ)` oracle 默认实现 = `coverage=complete ∧ invariants_ok ∧ !in_flight ∧ ledger_consistent ∧ coverage_complete ∧ probe_ok`；接受注入 `DependencyView` 或自定义 `safe_oracle`。
- `apply_recovery_result` 产 `RecoveryReceipt`（`coverage / quarantine / rto_ms / sa / verdict / status`）；RTO/SA 按 F38 FC27 口径承载，不另立第二套。

### 11.4 F38 P0-5 / P0-6 / P0-7 + G1

- **P0-5**：同分支判断改为 DAG 祖先关系（同 root 且 seq 更早也算同分支），不再 `root != head.root` 即判 cross-branch；`restore` 支持非 head 安全点（使用 τ 之后的累计 reverse delta）；版本不支持返回 `BlockedOutcome(control_version_unsupported)`。
- **P0-6**：`ResidualLedger.summary_for(root, seq, session_id)`；执行结果只含本次 scope 的残留，不混全局账本。
- **P0-7**：checkpoint marker 写 `receipt_id/open_branch/keep_class/quarantine/undo_key`；`runtime.retention_plan()` 在 undo/recovery 生产中调用。
- **G1**：`runtime.reverse_deltas_for(root,seq)` 按检查点保存；`reverse_deltas_at_target` 对旧 target 使用 τ 之后累计 delta（每个 path 取最早一次），不再复用最新 delta。

### 11.5 git 式保留分级

- `cui/core/retention.py::classify_git_retention`：
  - `linear` 全保留；
  - `fork_small` 标 `cold`（全保留）；
  - `fork_medium` 标 `cold_manifest`（保留 receipt + manifest；`object_drop_roots` 标记可降级对象）；
  - `fork_large` 标 `drop`（保留 tombstone + receipt 引用）；
  - receipt / open branch / pinned 永不 drop；
  - 阈值单点定义 `DEFAULT_GIT_RETENTION`（8 / 16MB；32 / 128MB），可配置。

### 11.6 CUI 命令

- `cui.bridge.ControlServer.recovery(request)`：执行 P2a 编译的 `RecoveryPlan`，agent/human 可调。
- `cui.api.ControlServer.undo(request, priority="normal"|"preempt")`：Recovery 进行中默认返回 `BlockedOutcome(recovery_in_progress)`；`preempt` 抢占并记录 `preempted=True`。
- CLI：`cui undo --plan <file> --priority preempt` / `cui recovery --plan <file>`（F38 只执行编译计划，不编译 intent）。

### 11.7 证据（未闭合）

- 代码：`modules/模块3_控制面闸门/undo_semantics/{dto,compiler,receipt,orchestrator}.py`；`modules/模块14_崔判官系统/cui/{api,cli}.py`、`core/{runtime,residual,retention,checkpoint}.py`。
- 测试：`test_undo_semantics_p0_repair.py`（17）/ `test_undo_semantics_orchestrator.py`（5）/ `tests/test_cui_ursl_p0_repair.py`（18）。
- 证据目录：`test_reports/ursl/p0_repair_20261104/**`。
- 回归：模块3 `499 passed / 16 skipped`；F38 `249 passed / 113 subtests`（P1 231 不回归）。
- **三值**：实现 + 本批证据 = `已闭合（本批执行态）`；P0-1..P0-7、Recovery、URSL 整体 = `未闭合`（待 GN-004 T2）。

### 11.8 单写锁 / 默认阻塞 / 抢占（2026-11-05）

- **单写者**：每 worktree（`<data-dir>/lock.json`）一把跨进程写锁；`lease_ttl_ms` 续租；仅「pid 不存活 + mtime > 2×lease」可 `takeover_stale`；后来者只读，不抢锁、不 kill。
- **覆盖写面**：`ingest / checkpoint / rollback / undo / restore / publish_checkpoint_marker / record_residual` 全部经 `WorkspaceRuntime.write_session` 或写锁守卫；同进程再用 `RLock` 串行。
- **op 账本**：复合写操作 append `op.started` / `op.finished`（`op_id/kind/owner/lease`）；崩溃遗留由 `attach` 补 `op.recovered`；不靠内存布尔。
- **默认阻塞**：`Undo` 在任何副作用前检查 `write_locked` / `recovery_in_progress`；命中返回 `BlockedOutcome(write_locked|recovery_in_progress)`，不产 receipt、不写 journal 副作用。
- **抢占**：`cui.undo --priority=preempt` = 请求取消 + 有界等待安全点；取消只能在 `RollbackExecutor` 每条路径前、marker 发布前触发；不在原子写/verify 中间硬杀。超时 fail-closed 返回 blocked。
- **双向优先级**：Recovery > Undo（恢复可取消进行中的 Undo，Undo 记 `superseded_by_recovery`）；preempt Undo 使 Recovery 在安全点退出并记 `superseded_by_undo`。
- **原因枚举**：`BlockedReason` 新增 `write_locked`（F38 默认阻塞/后来者只读）。
- **证据**：`test_reports/ursl/lock_20261104/**`；新增回归 `tests/test_cui_ursl_lock.py`（15）；F38 264 passed / 113 subtests；模块3 499 passed / 16 skipped；跨进程 3/3；红先证 5/5。
- **三值**：本批执行态完成；URSL 整体 **未闭合**（待独立 GN-004）。

---

## 十三、T2 阻断回修（append-only，2026-11-05）

> GN-004 T2 阻断后回修；本节只登记修复口径与证据，**不宣称闭合**（U2/U3/U4/U6/U7/U10/U11 仍以 checklist 三值为准）。

### 13.1 P0 取消/抢占收据链

- **被抢占的 recovery**（由 `priority=preempt` 的 undo 触发）返回 `ExecutionResult.status="partial"` + `cancelled=True`；P2a `ExecutionResult` 接受 `partial`/`cancelled`，收据映射为 `status="applied"` + `verdict="partial"`（`undecidable` 仍优先）。
- **抢占的 undo** 记录 `preempted=True`，但 `preempted` 是**审计属性**（"本次执行抢占了他人"），**不是 partial 证据**：成功抢占且全部 required 对象 applied + `accept` → `verdict=complete`（P1-2 自然语义）。
- `UndoReceipt` 增 `cancelled` / `preempted` / `coverage`；`RecoveryReceipt` 增 `cancelled` / `preempted`（已有 `coverage`）。
- `coverage ∈ {partial,undecidable}` 是 **partial 证据**，`apply_plan_result` / `confirm_receipt` / `undo_receipt.schema.json` 三处同源；`status="partial"` 必须持久化为 `coverage=partial`（P1-1），否则 `confirm(accept)` 不得翻 `complete`。
- `_compute_verdict` 看取消状态：取消不得抛 `ReceiptError`、不得报 `complete`；`execute_undo` / `execute_recovery` 使用真实 F38 取消结果的端到端用例见 `tests/test_cui_ursl_p0_repair.py::CancellationReceiptChainTests`。

### 13.2 P4.1 证据回写 + validator

- `write_locked` 入 `EXPECTED_BLOCKED_REASONS`（DTO 已含）；invalid reason fixture 改为真实非法值；validator：meta 0 errors / 正 22/22 / 反 44/44 / PASS（**历史快照**；当前基线 positive 25 / negative 45，见 `test_reports/ursl/p2b_20261105/validate_result.json`）。
- 取消字段纳入 `undo_receipt` / `recovery_receipt` schema；`restore_receipt` 增生产实际输出的 `skipped`。
- 文档同步：`p4_1_contracts_20261104/SUMMARY.md`、`alignment_table.md`、`20261105_模块0_URSLP41契约扩展.md`、`p0_repair_20261104/SUMMARY.md`。

### 13.3 P1 修复

| # | 修复 | 判据 / 证据 |
|---|---|---|
| P1-3 | residue 窗口 `(target.seq, head.seq]`（session 维度；不锁 root） | `P06ResidueFilterTests::test_window_includes_residue_recorded_after_target_checkpoint` |
| P1-4 | `RestoreReceipt.skipped` 纳入 DTO/schema（MINOR，非删除） | `RestoreReceiptContractTests`（生产输出对 schema 校验） |
| P1-5 | `policy.priority` 由 compiler 写入 execution envelope，F38/CLI 读取 | `PriorityEnvelopeTests` + `PriorityWiringTests` |
| P1-6 | FC27 实测前 `rto_ms/sa=null` | `CancellationReceiptChainTests` + `self_check.json` |
| P1-7 | retention small/medium 改 OR（≤8 或 ≤16MB；≤32 或 ≤128MB） | `GitRetentionTests::test_small_tier_uses_or_semantics_*` |

### 13.4 证据

- `test_reports/ursl/t2_repair_20261104/**`（validate_result / red_first / self_check / regressions）。
- 模块3 508 passed / 16 skipped；F38 273 passed / 113 subtests；import boundary 0/0/0/0。
- **三值**：本批实现 + 证据 = 已完成（执行态）；未闭合（待 GN-004 T2）。URSL 整体 = **未闭合**。

### 13.5 T2-R3 回修批：confirm 不得翻出假 complete（2026-11-05）

- **缺陷**：`confirm_receipt` 重算 `verdict` 时未传入 `pending.cancelled` / partial 证据；`cancelled=True` 的 pending receipt 在 `accept` 后会被翻成 `verdict=complete`（假完成），且 schema 投影报错。
- **修复（fail-closed）**：`confirm_receipt` 现将 `pending.cancelled` 与 `_has_partial_evidence(pending)`（`coverage∈{partial,undecidable}` / 任一 leg 非 `ok`）传入 `_compute_verdict`；`undecidable` 仍优先。**`preempted` 不参与**（审计属性，见 §13.1）。
- **verify 失败持久化**：`apply_plan_result` 在 `verify_passed=False` 时登记 `OBS / IN_SCOPE_UNRESOLVED / ref=verify_all` residual（spec §4.3 已定义 `verify_failed` 属 `IN_SCOPE_UNRESOLVED`），使 confirm 重算时无法抹掉 verify 证据。
- **反例断言（测试/红先证）**：`cancelled pending + confirm(accept) → verdict=partial`（含 undecidable 优先）；schema 投影 0 errors；`red_first.py::confirm_cancelled_stays_partial`。
- **证据**：T2-R3 回修批 = `test_reports/ursl/t2r4_repair_20261104/**`；T2-R5 终修批（P1-1/P1-2）= `test_reports/ursl/t2r5_repair_20261104/**`。**本批不宣称闭合**，交主线程再拉 GN-004 T2-R4 复审轮。

### 13.6 T2-R5 终修批：P1-1 同类假完成 + P1-2 preempted/coverage 不对称（2026-11-05）

- **P1-1（同类假完成）**：`status="partial"` 且无 `cancelled`/`coverage` 的 pending 仍可 `confirm(accept)` 翻 `complete`。修复：`apply_plan_result` 在 `execution_status ∈ {partial,cancelled}` 或 `coverage ∈ {partial,undecidable}` 时，将 receipt 的 `coverage` 规范化为 `partial`（`coverage` 已是持久化字段），使 confirm 重算可见同一证据；`status="partial"` + `coverage="complete"` 亦降级为 `coverage="partial"`（fail-closed）。
- **P1-2（preempted/coverage 不对称）—自然语义**：`preempted` = **审计属性**（"本次执行抢占了他人"），**不是 partial 证据**；成功抢占 + 全部 applied + `accept` → `complete`。`coverage=partial|undecidable` = **partial 证据**，`apply_plan_result` / `confirm_receipt` / `undo_receipt.schema.json` 三处同源。
- **schema 对齐**：complete 分支新增 `coverage ∈ {complete,null}` 约束、**不约束 `preempted`**；partial 分支的 `not` 完整条件纳入 `coverage=complete`，使 `coverage=partial|undecidable` 可作为 partial 的唯一证据。
- **测试/红先证**：`partial_status_without_cancelled_cannot_confirm_complete`、`successful_preemption_with_accept_is_complete`、`coverage_partial_with_accept_stays_partial`；schema 投影 0 errors；`red_first.py` 7/7。
- **证据**：`test_reports/ursl/t2r5_repair_20261104/**`。**本批不宣称闭合**，交主线程做最终 GN-004 确认与 G2。

---

## 十四、P2b 映射 + V-URSL-3 混合传输（append-only，2026-11-05）

> **人类 2026-11-05 裁决**：V-URSL-3 = **C 混合**（同进程 in-process facade；跨进程/宿主 IPC/HTTP；统一 `ExecutionRequest{plan, request_intent_key, undo_key, receipt_id}` / `ExecutionResult`）。
> 三值：本批实现 + 证据 = 已完成（执行态）；P2b / V-URSL-3 / U2–U12 = **未闭合**（待 GN-004/G2）。

- **P2b 语义（单一编译器内，不建第二编译器）**：`redo`=receipt_id→redo_ref + branch + 重复同键；`compact`=reexpand + 摘要 superseded + OBS/COST `OUT_OF_SCOPE`；`fork/branch`=abandon（不 delete）；`terminal`=tombstone restore，无 tombstone → undecidable；`revert`=session+artifact 双腿、单 plan/单 receipt。
- **传输**：`undo_semantics/transport.py` 提供 `PlanTransport`、`InProcessTransport`、`HttpPlanTransport`/`HttpTransportServer`、`IpcPlanTransport`/`IpcTransportServer`；只搬运信封，不编译/不写语义；F38 不 import 模块3，模块3 不 import `cui.*`。
- **F38 双腿**：`cui/session_leg.py` 注入端口；artifact 腿走 rollback，session 腿走注入执行器；未注入时 `session_leg_unwired` → partial（诚实）。
- **不变量**：`legs.session ∩ legs.artifact = ∅`、`legs 并集 == R ∪ D(R)`、`applied ⊆ R ∪ D(R)`（DTO + transport + receipt 三侧）。
- **证据**：`test_reports/ursl/p2b_20261105/**`（定向 52 passed；模块3 561/16；F38 URSL 78；F38 286/113；红先证 9/9；自检 PASS；import boundary 0/0/0/0）。3 个独立复核叶 `task_id` 见该目录 `SUMMARY.md`。
- **残余**：session 腿默认未接真实 F28；传输未接 UI/真实宿主；统一 receipt store 未做；F5/F8 为 ACCEPT-RISK。
- **本批不宣称闭合**。

---

## 十五、P2c 一等撤销 UI（append-only，2026-11-05）

> 三值：本批实现 + 证据 = 已完成（执行态）；P2c / U3–U8 呈现面 / URSL 整体 = **未闭合**（待桥端点 + GN-004/G2）。

- **入口**（`MessageMenubar.tsx` more-menu）：撤销子菜单 `action/turn/checkpoint/selection`（默认 turn），含 `priority=preempt` 变体；`redo`（上一 receipt）；`recovery`（last_safe）；所有动作先经 `Modal.confirm` 显式确认。机判锚 `data-eureka-undo*` / `data-eureka-recovery*`。
- **收据面板**：呈现 `UndoReceipt`/`RecoveryReceipt` 的 `verdict/status/coverage/cancelled/preempted/applied/conflict/skipped/residuals/out_of_scope/undecidable/target/quarantine/rto_ms/sa`；`OUT_OF_SCOPE` 非空必渲染独立区块（`data-eureka-undo-out-of-scope`），不伪装 complete；`BlockedOutcome` 独立终态面板。
- **接线**（`useMessageOperations.ts`）：`buildUrslUndoIntent` / `buildUrslRecoveryIntent` 只构造 DTO；`callUrslUndo` / `callUrslRecovery` POST `/api/session/:sid/undo|recovery`；`toUrslReceiptView` 只投影、不重算 verdict。无第二编译器、无渲染层回滚。
- **证据**：`test_reports/ursl/p2c_ui_20261105/**`（browser 12 passed；红先证 RED 6 failed / GREEN 12 passed；自检 PASS；P1-4 补齐真实菜单用例后当前计数，原 10/4 = P1-4 前历史快照）。
- **残余/闸门**：桥端点尚未实现（G-P2C-1）；browser include 未登记（G-P2C-2）；live MDLT 前置 BLOCKED，未执行。

---

## 十六、T2-R6 回修：条件性 P1 + RecoveryPlan 对称（append-only，2026-11-05）

> 前置：GN-004 T2（P2b/传输/i18n/f27）= 警示放行（无 SOFT_BLOCK）。本批只修唯一条件性 P1、RecoveryPlan 对称与 P2 证据口径；**不宣称整体闭合**。

- **P1（fallback 绕过）**：`cui/api.py::_plan_paths` 原先把未列入 `legs.session`/`legs.artifact` 的 `reversible`/`dependencies` 隐式追加到 artifact 腿，使 raw plan 可把 session 对象当文件 revert。修复：`_plan_paths` 只读声明腿；新增 `_plan_legs_violation`，在 `undo()` / `recovery()` 入口校验 `legs == R ∪ D(R)` 且两腿不相交，违规返回 `blocked`（`reason=control_version_unsupported` + `evidence.reason=plan_legs_invalid` + `missing/extra/overlap`）。未新增 `BlockedReason`，避免 `public/schema` 变更。
- **RecoveryPlan 对称**：`RecoveryPlan.__post_init__` 增加与 `UndoPlan` 相同的 legs 覆盖/不相交断言；in-process `orchestrator.execute_recovery` 不再存在 DTO 层空白。
- **测试/红先证**：`RawPlanLegBypassTests`（4，含 recovery 入口且不进入 recovery）；`RecoveryPlanLegInvariantTests`（4）；`t2r6_fix_20261105/red_first.json` 7/7 + 7/7；`self_check.json` PASS。
- **证据口径更正**：P2b 能力逐类计数改 5/4/2/4/9（revert=9）；V2 `commands.txt` 13→15；i18n 证据补列 `scripts/tsconfig.cli.json TS5102` 为预存在无关项。
- **证据**：`test_reports/ursl/t2r6_fix_20261105/**`；模块3 565/16；F38 URSL 82；F38 全量 290/113；import boundary 0/0/0/0。
- **本批不宣称闭合**，交主线程最终确认与 G2。

---

## 十七、P3.2 DR drill（append-only，2026-11-05）

> **身份**：DR（disaster recovery）面，使用 `ControlServer.restore(checkpoint_ref)`；**不是** `undo(intent)`，**不计 U1–U12**。**不宣称 FC27 闭合**。

### 17.1 演练形态

- **镜像**：每个场景独立 `<tmp>/worktree + <tmp>/data`；真实 `journal.log` / `checkpoints.jsonl` / 32B `ROOT` / CAS objects；启用单写锁（**不碰共享核/桥**，不起 dev）。
- **安全点选择**：用 P2a `compile_recovery(target=last_safe)`（不建第二编译器/第二安全规则）从 F38 DAG + per-checkpoint reverse delta 投影出 `CheckpointView`；默认 `safe(τ)` = `coverage==complete ∧ dependency_view`。
- **执行**：`ControlServer.restore(checkpoint_ref=τ)`（支持非 head 安全点，P0-5 累计 reverse delta）。
- **场景**：A 坏模型破坏模块（线性、unsafe head）；B 崩溃/掉电（torn journal + torn ROOT → `ROOT.prev` 回退）；C torn journal + torn `checkpoints.jsonl` tail（非 head restore）；D 分支分叉（rogue head）+ quarantine。
- **证据**：`test_reports/ursl/p3_2_dr_20261105/{drill.json,red_first.json,self_check.json,SUMMARY.md}`。

### 17.2 判据（DR 自身，不借用 undo）

目标 MD5 / 模块可用性探针 / 邻域与 `public/` 排除面不变 / `applied==affected` / capability 单次消耗 / tombstone 不复活 / journal-ROOT 一致 / coverage 诚实 / quarantine 保留坏分支 / redo 材料保留 / RTO/SA 为 `null`。4 场景共 53 项检查全 PASS（单案 <120s）。

### 17.3 DR 发现的 P0（已修，模块14 `cui/core/runtime.py`）

- **DR-F1**：`read_preempt()` 无请求时返回 `None`，`cancel_requested` 却把它当 wildcard cancel → 有写锁的 FS 实例上 restore 恒为 `partial/applied=[]`。修复：缺失 `preempt.json` = 未取消。
- **DR-F2**：`reverse_delta` journal 帧的 `seq` 被 `Journal.append` 覆盖为帧序号，fresh process 重放后 per-checkpoint 映射键错位（非 head restore `affected` 为空）。修复：帧内保存 `checkpoint_seq/checkpoint_root`，重放优先使用。

### 17.4 三值

本批实现 + 证据 = **已完成（执行态）**；P3.2/URSL 整体/FC27 = **未闭合**（待独立 GN-004 + 主线程 G2；FC27 RTO/SA 仍 `[未实测]`，不得写成 0/1.0）。

### 17.5 DR-F1/F2 写权追认（append-only，2026-11-05）

- **人类裁决**：2026-11-05 选 A 追认（`.trae/documents/20261105_模块0_S5收尾待裁事项.md` §一）：URSL P3.2 对模块14 `cui/core/runtime.py` 的 DR-F1/F2 修复视为 **F38 owner 授权写面**；**代码保留、不撤不改**。
- **范围**：仅 DR-F1（缺失 `preempt.json` = 未取消）与 DR-F2（`reverse_delta` 帧内保存 `checkpoint_root`/`checkpoint_seq`、重放优先读取）两处最小修复 + 聚焦回归；**不扩大为模块14 全树写权**。
- **证据**：`test_reports/ursl/p3_2_dr_20261105/**`；`.trae/documents/20261105_模块14_DR演练与底座修复.md`；F38 `checklist.md` / `note.md` 同批授权登记；topology T1 令牌表脚注。

---

## 十八、W4-URSL 静态实现执行注记（append-only，2026-11-08）

> **本注记只追加，不改 §一–§十七 任何判据或三值口径。**
> **前置确认**：V-URSL-1 = 已批准（2026-11-04）；V-URSL-3 = 已裁 C 混合（2026-11-05）；H-1~H-6 = 采用。**不重开**。

- **WP**：W4-URSL（U2–U12 静态实现 / 证据）。组级 lead **内联执行**（未拉起子叶；无下级 `task_id`），未超过「最多 2 叶」上限。
- **写面**：模块3 `undo_semantics/{state,bridge,__init__}.py`；`test_reports/ursl/w4_20261108/**`；`.trae/documents/20261108_模块0_URSL_f38契约缺口_s0601_patch.md`；URSL 四锚 + note；`ledger/w4_ursl_brief.md`。
- **静态落地**：
  1. `state.py`：undo/recovery 状态机（`OperationState` / `ALLOWED_TRANSITIONS`）+ append-only `ReceiptIndex`（首次 applied 锚点、`undo_key`/`recovery_key` 唯一、`noop_for`、`confirm` 二次确认拒绝）。
  2. `bridge.py`：P2c 桥路由内核（`POST /api/session/<sid>/undo|recovery`）+ 失败隔离（executor 异常 → 两腿 failed → `partial`，绝不 complete）。
  3. F38 契约缺口 **s0601 patch 文本**（`cui.control/1.1.0` + `cui.undo/1.0.0` 登记；`sa` description PATCH 计划）——**未执行、未写 public**。
- **F40 证据**：GREEN 8/8 PASS（`20261107T234311Z_37592`，0.555s）；RED 6/6 PASS（`20261107T234314Z_32048`，0.552s）；回归 141 passed / 8 skipped（`20261107T234323Z_2512`，3.678s）。均未超 120s case/whole 墙。
- **BLOCKED**：F38 `_contract` 登记（F38 owner）；public `sa` PATCH（V-URSL-2 + Geass + 人类）；module0 桥注册（f28 WP2；模块0 不 import 模块3）；session 腿真实执行器（f28 C3/C4）；live（前置门未过）。
- **三值**：本批静态实现 + 证据 = **已完成（执行态）**；URSL / U2–U12 / P1–P5 = **未闭合**；代码存在 ≠ URSL 闭合。

