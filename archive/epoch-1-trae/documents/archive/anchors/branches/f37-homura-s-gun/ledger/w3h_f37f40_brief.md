# W3-H · f37/f40 文档/口径批 · 交付 brief（f37 侧）

```yaml
timestamp: "2026-11-08"
issue_id: "W3H-f37-f40-doc-alignment"
status: "已完成（文档/口径提案与落账；不含 live / 不含人类签收）"
role: "W3-H 文档/口径批叶"
scope: "只写 .trae/specs/f37-homura-s-gun/** + .trae/specs/f40-test-entry-adapter/** + f38 01 §2.2 勘误；不跑 live / 不起 dev / 不跑 F40；不改 current-note / public / 用户 DECISION_SHEET / 产品码 / rules / 根 AGENTS"
related_files:
  - "d:/eureka_agent/.trae/specs/f37-homura-s-gun/spec.md"
  - "d:/eureka_agent/.trae/specs/f37-homura-s-gun/topology.md"
  - "d:/eureka_agent/.trae/specs/f37-homura-s-gun/tasks.md"
  - "d:/eureka_agent/.trae/specs/f37-homura-s-gun/checklist.md"
  - "d:/eureka_agent/.trae/specs/f37-homura-s-gun/note.md"
  - "d:/eureka_agent/.trae/specs/f37-homura-s-gun/ledger/w3h_f37f40_brief.md"
  - "d:/eureka_agent/.trae/specs/f40-test-entry-adapter/spec.md"
  - "d:/eureka_agent/.trae/specs/f40-test-entry-adapter/topology.md"
  - "d:/eureka_agent/.trae/specs/f40-test-entry-adapter/tasks.md"
  - "d:/eureka_agent/.trae/specs/f40-test-entry-adapter/checklist.md"
  - "d:/eureka_agent/.trae/specs/f40-test-entry-adapter/ledger/w3h_f40_brief.md"
  - "d:/eureka_agent/.trae/specs/f38-cui-panguan-system/01_理论推导.md"
affected_modules: ["f37-homura-s-gun", "f40-test-entry-adapter", "f38-cui-panguan-system"]
```

> **性质**：W3-H 是 `S5_REPLAN_v2 §二 W3-H`（f37/F40 文档/口径批）的**静态叶**。本文件是**交付 brief / 口径提案 / 排期登记**，**不宣称任何支线/基线/S5 闭合**，**不代签人类裁决**。
> **四锚已读**：`f37-homura-s-gun/{spec,topology,tasks,checklist}.md` + `note.md` + `ledger/s_b1_h14f_package.md` + `ledger/s_b1_static_evidence/**`；`f40-test-entry-adapter/{spec,topology,tasks,checklist}.md` + `note.md` + `ledger/s_b3_closeout_package.md`（2026-11-08 本批，逐份原文）。
> **输入**：`s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2,volume_04_alignment,W0_anchor_update}.md`、`s5-finalization/ledger/branch_gap_audit.md`、`human_review/DECISION_SHEET.md`（只读）、f38 `ledger/w2d_full_scope_brief.md`。

---

## 〇、首屏结论

1. **F37-3（B）= 已判定为「窗口/人类面」动作**：T3 全量验收绑定**真实封存窗口 + H2 人类签收**，本叶**只排 W7-1**，**不伪跑 T3、不伪签 H2**。
2. **F37-6 = 双列已落口径**：**94 裁决基线 / 86 封存对象**；封存执行对象恒为 **86 legacy**，不得把 94 写成封存数。**实测漂移（诚实标注）**：2026-11-08 本叶只读实测 `.anchors` = **99 JSON**（86 legacy + 13 非 legacy），相对 94 漂移 **+5**（新增非 legacy，均不进封存范围）；需在 F37-4/F37-7 窗口前重绑 as-of。
3. **F37-7 = 设计已给**：活跃集窗口 + 活性样例可靠性检验（场景/前置/判据/证据/红先证/停止回退）；**未执行**（`.anchors` 写权归 Homura，本叶只设计）。
4. **F37-8 = 已确认**：`f37/note.md` 已落盘（追加前 10350B，2026-11-07 10:48）；补建者 = **2026-11-07 S-E1 静态记账叶**；含三段交接 + 五字段。
5. **F37-2/4/5 = 口径已落**：86 id 集（62/12/12；74/8/4；8 非 legacy 显式排除）；封存/回滚**窗口提案**（不真删/不移/不覆盖）；根级扁平 1.0.0 与目录 1.1.0 并存接受。
6. **D-10 勘误已落 f38 `01 §2.2`**：W2-D 报「9.9 二次确认记录未命中（记录缺失）」，加「记录缺失/双层标签」勘误，**不臆造记录**。
7. **W0 文本 diff 验证**：D9/D11 **一致**；V6 **语义一致（§十七 supersede）但存在未加指针的旧序文本**；V3 **不一致（陈旧文本仍在）**。不一致项**只补提案**，未改 s5 锚点。
8. **未宣称**：H-14f / C-HSG-6 / C-HSG-12 / F37 最终闭合 / G7 / 人类签收 —— 全部保持「未闭合 / 待人类」。

---

## 一、F37 逐项

### F37-2 · legacy 86 分类批准（D；86 id 集口径）

- **86 id 集** = `62 legacy_placeholder + 12 legacy_unbacked + 12 legacy_open = 86`；与 `status 74 当前不可判定 / 8 未闭合 / 4 已闭合` 相容。
- **8 非 legacy 显式排除**（`94 − 86 = 8`）：`S2_步10.json`、`S2_步11.json`、`S5_state_alignment_20261104.json`、`WP2_步1.json`、`WP2_步11.json`、`current-note.md.json`、`f25_K6_dualprobe_20261104.json`、`现状对齐与锚点更新：…json`。这些是后续运行态锚点，**不属于 legacy 封存范围**。
- **as-of 绑定**：分类基线 2026-10-30（或复跑日）；**裁决时点** `.anchors` = **94 JSON**（86 legacy + 8 非 legacy）。封存对象按 `h05/legacy_classification.json.rows[].file` 的 **86 id 集**锁定。
- **2026-11-08 实测漂移（只读）**：`.anchors` = **99 JSON**（86 legacy + **13** 非 legacy），相对 94 **+5**；新增非 legacy = `F13_B4_case20-a-5663480.json`、`F13_B4_case22-2398621-1.json`、`F13_B4_case22-2398621-2.json`、`F13_B4_case22-6035493-1.json`、`F13_B4_case22-6035493-2.json`（mtime 2026-11-07）。**这些不进封存范围**；94/99 均不得写成封存数；窗口前须重绑 as-of。
- **证据入口**：`test_reports/f37/hsg/h05/legacy_classification.json`、`legacy-86.anchor.draft.md`（86 claims / 0 violations）、`ledger/s_b1_h14f_package.md §五.3/§六`。
- **状态**：分类证据具备；**人类复核（C-HSG-6）未发生** → 不闭合。

### F37-3 · C-HSG-12 重跑 T3（B；排 W7-1，不伪跑）

- **人类裁决**：B = 重跑 T3（否定 A「接受既有 T3」）。
- **旧 T3 事实**：G-HSG-2 T3 = 接受（警示放行；r3 P0=0、P1=0、P2=7），时点 2026-10-30，`task_id = ses_e734bc5eeffe0V0OkBTnhh4Dk1`；**未覆盖后续证据**：C-HSG-16 live（2026-11-04）、S5 模块0 接线、CH-HSG-1/2 落位。
- **B 的验收**：新 T3（P0/P1/P2）+ **覆盖上述后续证据**；真实封存窗口后做 **H2 人类签收**；**不得用旧 T3 代新证据**。
- **可执行性判定**：T3 本体是 GN-004 静态审查（四锚全文 + documents + note 不限读；通过/警示放行），**不需要 dev/live**；但其**验收绑定真实封存窗口（F37-4）与 H2 人类签收**。F37-4 本批**仅授权+提案**，未执行真实写；H2 只能由人类在窗口后签。⇒ **F37-3 全量不可在本静态叶诚实闭合**。
- **处置**：**排 W7-1（f37 终闭）**；本叶**不跑 T3、不伪造审查、不代签 H2**。
- **W7-1 前置（逐条）**：
  1. F37-4 真实封存/回滚窗口执行（或至少证据面冻结并取得窗口 token）；
  2. C-HSG-6 legacy 分类表人类复核/批准；
  3. T3 覆盖清单：C-HSG-16 live / S5 模块0 接线 / CH-HSG-1/2 / legacy 86 分类 / `.anchors` 94 裁决基线（实测 99，+5）− 86 = 8/13 非 legacy；
  4. H2 人类签收（人类发生，非 agent 代签）。
- **证据入口**：`test_reports/f37/hsg/h12/{REPORT.md,evidence_matrix.md,migration_dryrun.json,integrity_before.json,integrity_after.json}`、`test_reports/f37/hsg/live_20261104/**`、`test_reports/f37/hsg/s5_wiring/**`、`test_reports/f37/hsg/ch1/**`、`test_reports/f37/hsg/ch2/**`。
- **状态**：**已排期（W7-1）；未执行；不伪跑**。

### F37-4 · 封存/回滚窗口（授权；本批只提案，不真删）

- **授权 ≠ 已执行**。授权范围：窗口内对 **legacy 86** 做 `tombstone + 只读 ACL`；**不删 / 不移 / 不覆盖 / 不改写字节**。
- **窗口提案（不执行）**：
  - 窗口 token：`HW-YYYYMMDD-XXXXXX`（单次写授权，人类发放）；
  - 写权：`.anchors/**` 正式化归 **Homura**；账本 `events.jsonl` 由 **U1 单写者** append-only；
  - 前置门：① C-HSG-6 人类复核/批准 86 id 集；② 窗口 token；③ U1 在场并确认事件 schema；④ 基线快照 SHA256 与 `h05/integrity_before.json` 一致；⑤ 资源门 `avail ≥ 6144MB`、无 dev/live、不重启共享核 4096 / 桥 8770；⑥ 仅 86 legacy，非 legacy 显式排除（as-of 94 为 8；实测 99 为 13）。
  - 执行顺序（摘要）：`classify_legacy.py` 复算 → H-01/`validate_draft` 校验 + 红先证 → `seal_anchors.py` dry-run → 生成 86 tombstone 载荷 → U1 append `anchor.archived` → `.anchors` 只读化（不移动）→ 封存后 SHA256 对照 → `.trae/documents/` 变更档。
  - 回滚预案：字节级恢复已由 H-12 dry-run 证明（86/86，byte-restore equal）；**generation-2 reopen 块故意不通过 H-01（258 violations）**——真实重入必须补新证据 + human/gn004 权威，不得用 dry-run 绕过。
- **本批动作**：**只提案，未执行**；未对 `.anchors` 做任何写/删/移。
- **状态**：授权在案；窗口未开；封存未执行。

### F37-5 · 根级扁平 contract 接受（D）

- 接受**根级扁平 `public/schema/governance_event_log.schema.json` 1.0.0** 与**目录 `governance_event_log/` 1.1.0** 并存登记（双源）。
- **删除需单独 public 授权**（本卷不裁、本叶不做）；此接受登记**不含删除动作**。
- 证据入口：`ledger/s_b1_h14f_package.md`、`test_reports/f37/hsg/h14/e/checkpoint/CP-F37-SYS.md §九 残余`。

### F37-6 · 94 为新基线（D；口径双列）

- **双列（本批已落）**：
  - **94 = 裁决基线**（F37 决议时点 `.anchors` JSON 总数；86 legacy + 8 非 legacy）；
  - **86 = 封存对象**（F37-2 已批的 legacy id 集）。
- **实测漂移（诚实标注）**：2026-11-08 本叶只读实测 `.anchors` = **99 JSON**（86 legacy + 13 非 legacy），相对 94 **+5**；新增 5 个非 legacy（`F13_B4_case20-a-5663480` / `case22-2398621-1/2` / `case22-6035493-1/2`，mtime 2026-11-07）**不进封存范围**。**94 与 99 都不得写成封存数**；窗口前须重绑 as-of（不改变封存对象 86）。
- **硬口径**：封存执行对象 = **86**；**不得把 94（或 99）写成封存数**；两口径必须并列。
- **条件升级**：若执行方要把**封存对象**也改为 94（或 99，归档范围不可逆）→ 条件升 R（`DECISION_ALIGNMENT §六`）；本叶不触发、不改归档范围。
- **口径依据**：`volume_04 §二 F37-6`、`ledger/s_b1_h14f_package §五.3/§六`；漂移实测 = 本叶只读 `.anchors` 计数。

### F37-7 · 活跃集窗口 + 活性样例（X；设计，未执行）

> 用户原话：「造活跃集窗口，立刻视作一个活性样例，检验系统可靠性」。**真跑才算证据；不得以空态/dry-run 替代。**

**设计（W7-1 / f37+Homura 执行用）**：

| 项 | 设计 |
|---|---|
| 目标 | 造一个真实活跃的 `anchor/v1` 窗口（不再是四卡 OK 空态），立刻作为**活性样例**跑一轮系统可靠性检验 |
| 写权 | `.anchors/**` 写归 **Homura**（G2）；f37 提供场景与判据，不代写 |
| 前置 | ① 人类窗口 token；② 基线快照（94 / 86）与 as-of 记录；③ 与 F37-4 封存窗口**分开或显式排序**（避免同窗竞争）；④ 资源门 `avail ≥ 6144MB`、无 dev/live |
| 造窗 | 选 **1–3 个有真实任务语义**的 checkpoint（非空壳、非纯测试壳），以 `anchor/v1` 最小合法字段写入 `.anchors/` |
| 活性样例 | 至少触发 1 次真实信号（`pre_closure` 或 `pre_high_risk`），观察卡 `meaning/action`；条件允许时跑 1 个真实产品回合 |
| 可靠性判据（机判，逐环） | ① 活跃 `anchor/v1` 数 > 0；② `anchor_validate` 通过；③ readback / fold == replay；④ UI 五视图反映新活跃集；⑤ 受保护面（`public/` / ui dist / snapshot）无漂移；⑥ 精确清理、无残留实例 |
| 红先证（每判据） | 必须先证明判据**能红**：如空态应使 ① 失败、篡改字段应使 ② 失败、差异注入应使 ③ 失败；RED=`AssertionError` + GREEN=PASS 两跑制 |
| 证据 | 活跃窗口文件清单 + state + validate JSON + readback/replay + UI 快照 + cleanup；不得用「四卡空态」或 dry-run 冒充 |
| 明确非目标 | 不是补一个空壳锚点；不把 `.anchors` 当产品代码；不改 `public/` |

- **本批动作**：只给设计；**未造窗、未跑活性样例**（无 live、无 Homura 写权窗口）。
- **状态**：设计就绪；执行排 W7-1（与 F37-3/F37-4 同终闭批次，顺序按窗口协调）。

### F37-8 · 补建 note（X；已确认）

- **文件存在**：`D:\eureka_agent\.trae\specs\f37-homura-s-gun\note.md`，**本叶追加 §七 前 10350 B，mtime 2026-11-07 10:48**（追加后 mtime 更新为 2026-11-08，属本叶追加）。
- **补建者登记**：note 头部原文「本文件为 **2026-11-07 S-E1 静态记账叶补建**（此前 f37 目录无 `note.md`；S-B1 包已登记为结构缺口 G-5）」→ **补建者 = S-E1 静态记账叶（2026-11-07）**；按人类裁决「主线程或权威中层均可补，未必要主线程」，该补建合规。
- **内容核验**：含三段交接（工程过程 / 交接状态（三值）/ 最终结果）+ 五字段（做到哪了 / 为什么 / 未闭合项 / 接续入口 / 四锚读取）；**不以 current-note 替代**。
- **S-B1 包旧描述**：包内（2026-11-07 09:3x）仍写 note 缺失；实际 10:48 已补建 → 以磁盘为准，包内旧描述按「已过时」处理。
- **状态**：**已确认（note 落盘 + 补建者登记）**；不增加任何闭合声明。

---

## 二、W0 文本 diff 验证（V3 / D9 / D11 / V6）与提案

> 只读验证；**不一致项只补提案，未改 s5 锚点**（W3-H 写面为 f37/f40 + f38 勘误）。

| 项 | W0 / 权威要求 | 实测 | 结论 |
|---|---|---|---|
| **D9/D11** | 三处一致：`tasks §7.3` / `spec §三 C2b` / `spec §七.1`；`note §十二.4` | 三处均写「A（从严，含 f33–f37；只锁范围不触发）」；note §十二.4 同义 | **一致 ✅** |
| **V6** | V6 后置；`F37-SYS → f24-β → T3 → 人类活测 → 新问题回归 → V6 → G2`；原「活测前 V6」作废 | spec §二 V6 行 / §七.1、checklist §八、note §十二、topology §17.1 均为新序；无「活测前 V6」正向表述 | **语义一致 ✅（但有旧序残留，见提案）** |
| **V3** | 确认签发 + 关 2 快照 + 改陈旧文本（`s5/spec.md:165`、`f26/spec.md §四/§十三` 同步）；快照关闭由人类/Cherry | `s5/spec.md L185` 仍写「V3 上交已受理（`awaiting_human`…）、**未签发**」；`f26/spec.md L245` / `L324` 仍写「2 快照仍 `awaiting_human`」 | **不一致 ❌ → 提案** |

### 2.1 V3 提案（未执行，交 owner）

- `s5-finalization/spec.md` L185：把「…`awaiting_human`，`s5-v3-f26-three-tier-20261101-r2`）、**未签发**」改为：
  「…`awaiting_human`，`s5-v3-f26-three-tier-20261101-r2`）；**2026-11-07 人类裁决 V3=A：确认签发 + 关闭 2 条治理快照**（快照关闭由人类/Cherry 执行，实体字节不变）」。
- `f26-mode-switch-system/spec.md §十四` CP1 行与「Q9/V3」行：追加「；**2026-11-07 V3=A：确认签发 + 关 2 快照（人类/Cherry；字节不变）**」。
- **理由**：DECISION_ALIGNMENT §九-6；W0 回执未列 V3 文本落账。**本叶不写 s5/f26 锚点，仅提案。**

### 2.2 V6 旧序残留提案（未执行，交 owner）

- 残留位置：`s5-finalization/topology.md L315`（§15.2 W3 总门）、`L424`（§16.5 关键路径）仍写 `F37-SYS → f24-β → T3 → V6`；`tasks.md L161`（§7.2 W3-TOTAL）仍写 `… → S5 GN-004 T3 → V6`。
- **现状**：`topology §十七` supersede 句已声明冲突处以 §十七 为准（W0 §四-5/6/7 已显式登记），故**不算语义冲突**；但缺一跳指针，易误读。
- **提案**：在 `topology §16.5` 与 `tasks §7.2 W3-TOTAL` 各加一行指针「V6 位置以 §十七 / §7.21 为准（人类活测后总冻结）」，**不改判据、不改历史台账**。**本叶不执行。**

---

## 三、D-10 勘误（f38 `01 §2.2`；已落）

- **背景**：W2-D（`f38/ledger/w2d_full_scope_brief.md §9.1/§R`）报「专门委派 subagent 对 9.9 恒等性做口径二次确认」的独立留痕**未定位 = 记录缺失（未命中）**。
- **本批动作**：在 `f38-cui-panguan-system/01_理论推导.md §2.2` 追加「记录缺失 / 双层标签」勘误块（**只追加，不改原推导文本**）：
  - 第一层：`NINE_NINE = 9.912` = **口径命名常数**（由命名值反算 `α_ret` ⇒ `α_ret·H·100/2 = 9.912` 是同义反复）。
  - 第二层：若称「经验拟合恒等式」→ 必须**独立测量 `α_ret` 并给 95% CI**；当前**记录未取到** → 标 `[未实测 / 记录缺失]`，**不得写成既成事实**。
  - **不臆造**：不补造 subagent 记录、不伪造 authority、不把「未命中」写成「已确认」。
  - 二次检索路径（若后续命中则回填）：`.trae/documents/`、`test_reports/investigation/cui_theory_20261102/`、`modules/模块14_崔判官系统/evidence/{wp1_*,cui_perf/*}`、全仓 grep `9.912|NINE_NINE|口径命名常数|恒等性`。
- **状态**：勘误已落；记录仍「缺失/当前不可判定」，等待后续召回或人类裁决。

---

## 四、本批改动文件（f37 侧）

| 文件 | 动作 | 内容 |
|---|---|---|
| `f37-homura-s-gun/spec.md` | append §二十 | F37-2..8 口径定形（86/94、双列、T3=B 排期、封存提案、活跃集设计、note 确认） |
| `f37-homura-s-gun/topology.md` | append §十九 | F37-7 活跃集窗口 / F37-4 封存窗口 / F37-3 W7-1 排期的结构面 |
| `f37-homura-s-gun/tasks.md` | append §二十二 | F37-2..8 落账 + W7-1 排期 + 三值 |
| `f37-homura-s-gun/checklist.md` | append §十二 | F37-2..8 判据 → 证据映射 |
| `f37-homura-s-gun/note.md` | append 段 | F37-8 确认 + 补建者登记（不改原三段） |
| `f37-homura-s-gun/ledger/w3h_f37f40_brief.md` | 新建 | 本文件 |
| `f40-test-entry-adapter/{spec,topology,tasks,checklist}.md` | append | H-1..H-8 裁决对齐（见 `f40/ledger/w3h_f40_brief.md`） |
| `f40-test-entry-adapter/ledger/w3h_f40_brief.md` | 新建 | f40 侧 brief |
| `f38-cui-panguan-system/01_理论推导.md` | append §2.2 勘误块 | D-10 记录缺失/双层标签 |

---

## 五、未落 / 待人类 / 待其他 owner

1. **F37-3 T3 重跑 + H2 签收**：未执行；排 W7-1；需真实封存窗口 + 人类。
2. **F37-4 真实封存**：未执行；只提案；需人类窗口 token + U1 + 分类批准。
3. **F37-7 活跃集窗口**：未执行；只设计；需 Homura 写权窗口。
4. **C-HSG-6 人类复核 86 id 集**：未发生。
5. **H-14f 人类审阅**：未发生（`REVIEW_PACKAGE §五` 未填）。
6. **F37 最终签收**：未发生。
7. **W0 V3 / V6 旧序**：只提案，未改 s5/f26 锚点。
8. **G7 / 人类签收（f40）**：未代签（见 f40 brief）。

---

## 六、纪律与 wall

- **未跑 live / 未起 dev / 未接核桥 Cherry / 未跑 F40**；本轮为纯静态文档/口径。
- **未写** `current-note.md` / `public/**` / 用户 `DECISION_SHEET.md` / 产品码 / rules / 根 `AGENTS.md` / `.anchors/**` / `.eureka/**`。
- **无删除 / 移动 / 覆盖** 任何受保护资源；F37-4 只提案。
- **wall**：本叶为文档批，无长循环、无子进程等待；所有读写一次性完成；**无 >5min 操作、无 STALL/TIMEOUT 语义**。`time_wall` 记录：单次文件读写秒级；整批文档操作 < 5min。
- **s0401 写前闸门判定**：目标 = 工程交接锚点（`.trae/specs/` 四锚 + ledger + f38 勘误追加）；路径未命中 `public/` / `.trae/rules/` / 根 `AGENTS.md` / 入口文件 / current-note；命名与格式合规 → **ALLOWED**。

---

## 七、不宣称

本文件**不宣称** H-14f / C-HSG-6 / C-HSG-12 / F37 最终闭合、**不宣称** G7 或任何人类签收已完成、**不宣称** F37-3 T3 已重跑、**不宣称** F37-4 已封存、**不宣称** F37-7 活性样例已跑、**不宣称**任何基线/S5 闭合。接受 ≠ 闭合；授权 ≠ 执行；提案 ≠ 已落锚。
