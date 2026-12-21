# W0 · 裁决落账（S5_REPLAN_v2 → S5 四锚 + note）· 落锚回执

```yaml
timestamp: "2026-11-07"
issue_id: "W0-anchor-update"
status: "已完成（文本落锚）"
role: "W0 裁决落账叶"
scope: "只做文本落锚；不改产品码 / 不跑 live / 不写 current-note / 不改 DECISION_SHEET/public/rules/根 AGENTS"
related_files:
  - "d:/eureka_agent/.trae/specs/s5-finalization/topology.md"
  - "d:/eureka_agent/.trae/specs/s5-finalization/spec.md"
  - "d:/eureka_agent/.trae/specs/s5-finalization/tasks.md"
  - "d:/eureka_agent/.trae/specs/s5-finalization/checklist.md"
  - "d:/eureka_agent/.trae/specs/s5-finalization/note.md"
  - "d:/eureka_agent/.trae/specs/s5-finalization/ledger/branch_gap_audit.md"
  - "d:/eureka_agent/.trae/specs/s5-finalization/ledger/decision_reconciliation/W0_anchor_update.md"
affected_modules: ["S5-finalization"]
```

> **性质**：W0 裁决落账叶把 118 裁决 + S-DR `S5_REPLAN_v2` 落到 S5 四锚/note 的**文本回执**。**只重排调度/终门语义，不改变 C1–C12 / V1–V6 / CP0–CP6b / 各支线判据**；**不宣称任何闭合**；未跑 live / 未起 dev / 未写 `current-note.md` / 未改 `public/**` / 产品码 / rules / 根 `AGENTS.md` / `DECISION_SHEET.md`。
> **权威输入**：`ledger/human_review/DECISION_SHEET.md`（118）+ `ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2,topology_proposal}.md` + `s5-finalization/{spec,topology,tasks,checklist,note}.md` + `ledger/branch_gap_audit.md`。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + `note.md` + `branch_gap_audit.md`（2026-11-07 本批）。

---

## 一、逐文件 diff 摘要

> 全仓为 untracked（无 git 基线），故以「新增节 / 局部替换」逐文件列明；行号为落锚后静态行号。

### 1. `topology.md`（append-only）

| 项 | 内容 | 位置 |
|---|---|---|
| 新增 `## 十七、2026-11-07 裁决对齐后的调度重排（S5_REPLAN_v2；append-only）` | 直接落 `topology_proposal.md` 建议文（§17.1–§17.11） | §十七（L431 起） |
| 保留 supersede 句 | 「本节 **supersede §15.2 的 W3 终门顺序与 §十六的「车道/窗口」排程**（仅冲突处）；§16.3 宽度公式、§16.5 停止/接手、§4.15/§4.16 资源门继续有效」 | §十七 头 |
| 未改 | §〇–§十六 原文未覆写 | — |

- 关键内容：17.1 V6 后置终门顺序；17.2 W0–W10 + X-M4/X-F35；17.3 波次/宽度（第一波 W1-A ∥ W1-B）；17.4 令牌 TK-11；17.5 关键路径；17.6 f38 D-01/D-04；17.7 H-5；17.8 2G/1536/700s；17.9 R=0 + 条件升级 13 簇；17.10 接手；17.11 不宣称。

### 2. `spec.md`（局部替换 + append `§七.1`）

| 项 | 变更 |
|---|---|
| §七 标题 | `现行详见 topology.md §十五` → `§十七；§十五/§6.1 为历史` |
| §七 首段 | 新增 2026-11-07 指针：现行波次以 `topology.md §十七` 为准；旧 2026-11-01 段加「〔历史口径，原文保真〕」保留 |
| 新增 `### 七.1 裁决对齐后的关键语义（2026-11-07 落锚；append-only）` | 7 条：V6 后置终门顺序、D9/D11=A、2G 无永久、F35 纳入 X-F35、H-5 无全局迁移批次、R=0 + 条件升级 13 簇、G2 = 主线程提交→Homura 更新→主线程验收 |
| §三 C2b 单元格 | 「范围待 D9/D11 裁定；未裁定前按…从严理解」→「**范围 = A（从严，含 f33–f37；2026-11-07 已裁，只锁范围不触发；见 tasks §7.3/§7.21）**」 |
| §二.2 V6 行 | 触发时机「交付前」→「**人类活测后总冻结**（V6 后置；原『交付前』原文保真）」 |

### 3. `tasks.md`（局部替换 + append `§7.21`）

| 项 | 变更 |
|---|---|
| §7.3 f24-β 边界行 | 「待 D9/D11…未裁定前从严」→「**已裁 = A（从严，含 f33–f37，只锁范围不触发）**（2026-11-07；见 §7.21）」；旧口径以「〔原文保真·已 supersede〕」保留 |
| §7.3 F37-SYS 软门行 | 「**W3 第一项**」→「**W8 机器收口门前段**（f24-β/T3 前；仍在人类活测前；§十七 波次；原文保真 = 「W3 第一项」）」 |
| 新增 `### 7.21 2026-11-07 裁决落账（S5_REPLAN_v2；append-only；不改 §7.1–§7.20）` | 终门顺序（V6 后置）、W0–W10 + X-M4/X-F35 工作流表、第一波 W1-A ∥ W1-B（2 静态、0 新 live、0 新 dev）、波次/宽度表、X-M4/X-F35 摘要、R=0 + 条件升级 13 簇、D9/D11 三处一致、不宣称 |
| 未改 | §7.1–§7.20 原文未覆写 |

### 4. `checklist.md`（append-only）

| 项 | 内容 |
|---|---|
| 新增 `## 八、2026-11-07 裁决对齐（append-only；CP6/CP6b/V6/G2 位置；不改 §一–§七 判据）` | 8.1 终门顺序 + CP6b/CP6/V6/f24-β 失效保护位置；8.2 **G2 = 主线程提交 → Homura 更新 → 主线程验收**（主线程不代写 current-note）；8.3 保留项（C1–C12 / §一证据映射 / §二 CP 三值 / §三 双通道不变） |
| CP6b 行（§二） | 时点「W3 第一项（f24-β/T3 前）」→「**W8 机器收口门前段（f24-β/T3 前；仍在人类活测前；§十七 波次；原文保真 = 「W3 第一项」）**」 |
| CP6 行（§二） | 剩余项补「+ 人类活测/新问题回归 + V6；**CP6/V6 位置见 §八**」 |
| 未改 | §一–§七 判据与证据映射原文未覆写 |

### 5. `note.md`（局部替换 + append `§十二`）

| 项 | 变更 |
|---|---|
| §二 字段 6（下一步/接续入口） | 改为「2026-11-07 裁决对齐起，接续入口以 §十二 为准」（旧口径以「原文保真」保留） |
| 新增 `## 十二、2026-11-07 裁决落账 · S5_REPLAN_v2 接续入口（append-only）` | 12.1 先读→再做→不要；12.2 V6 后置；12.3 工作流/第一波/宽度；12.4 R=0/条件升级/D9/D11/2G/H-5/F35；12.5 G2/Homura；12.6 X-F35/X-M4；12.7 不宣称/待人类 |
| 未改 | §一–§十一 原文未覆写（§五 调度顺序由 §十二 supersede，原文保真） |

### 6. `ledger/branch_gap_audit.md`（§四 局部替换 + append `§四.1`）

| 项 | 变更 |
|---|---|
| §四 标题 | 「人类活测前必须满足的硬清单」→「…（机器面；V6/T3/CP6/G2 已移出 → §四.1）」 |
| §四 头 | 增 2026-11-07 对齐说明：V6/T3/CP6/G2 移出 → §四.1；其余判据不变 |
| V6 / GN-004 T3 / G2 三行 | 加删除线 + 「**已移出 → §四.1（活测后总冻结门）**」；原状态以「原文保真」保留 |
| C2b 行 | 「范围 D9/D11 未裁」→「**范围已裁 = A（从严，含 f33–f37，只锁范围不触发）**；原文保真 = 未裁」 |
| 结论行 | 改为「人类活测前（机器面）须满足 C1/C2/C4/C5/C7/C8/C9/C10/C11 + C2b + V3/V4 + V-GB-1/2/3；V6/T3/CP6/G2 已移出 → §四.1」；旧结论「原文保真·已 supersede」保留 |
| 新增 `### 四.1 人类活测后总冻结门（2026-11-07 裁决对齐；V6/T3/CP6/G2 移入）` | 表列 V6 / GN-004 T3 / CP6 / G2 的新位置与语义；不宣称 |

---

## 二、一致性 grep 证据

> 证据命令在 PowerShell / grep 工具执行；范围 = 五锚 + `ledger/branch_gap_audit.md`。**注**：`ledger/decision_reconciliation/**` 为分析输入，按原文保留「原『活测前 V6』作废」等 supersede 引述，不计为残留。

### 2.1 「活测前 V6」无残留（作为现行语义）

- 命中集中在：`spec.md §七.1`（supersede 原「活测前 V6」）、`tasks.md §7.21`（原「活测前 V6」作废）、`checklist.md §八`（原「活测前 V6」作废）、`note.md §十二`（原「活测前 V6」作废）、`topology.md §17.1`（原顺序作废）、`branch_gap_audit §四.1`（移出说明）。
- **判读**：五锚 + audit 内**无任何**把「活测前 V6」当作现行动作的表述；全部为「作废 / supersede / 移出」标注。**无现行语义残留。**

### 2.2 「永久 2G」无新增（且无正向表述）

- 五锚命中：`spec.md §七.1`「**不新增永久 2G**」、`topology.md §17.8`「**不新增永久 2G**」。
- **判读**：无「永久 2G」正向约束；仅保留 §4.16 资源门 + 1536 重载例外 + 审批。

### 2.3 D9/D11 三处一致

| # | 位置 | 文本 | 判读 |
|---|---|---|---|
| 1 | `tasks.md:234`（§7.3） | 「**已裁 = A（从严，含 f33–f37，只锁范围不触发）**」 | ✅ |
| 2 | `spec.md §三 C2b` | 「**范围 = A（从严，含 f33–f37；2026-11-07 已裁，只锁范围不触发）**」 | ✅ |
| 3 | `spec.md §七.1-2` | 「**D9/D11 = A（从严）**：f24-β 范围含 f33–f37；只锁范围，不触发 f24-β」 | ✅ |

- 三处逐字同义；无「静默缩窄为 f23–f31」表述。`tasks §7.21-七` 另设「D9/D11 三处一致」汇总。

### 2.4 新节落位

- `topology.md`：`## 十七`（L431）→ `### 17.11`（L574）。
- `tasks.md`：`### 7.21`（L520）→ 文件末。
- `checklist.md`：`## 八`（L116）→ 文件末。
- `note.md`：`## 十二`（L242）→ 文件末。
- `branch_gap_audit.md`：`### 四.1`（L175）→ 文件末。
- G2 新语义命中：`checklist.md §八.2`、`note.md §十二.5`、`spec.md §七.1-7`、`tasks.md §7.21`（均为「主线程提交 → Homura 更新 → 主线程验收」）。

---

## 三、纪律符合性

| 纪律 | 结果 |
|---|---|
| append / 局部替换 | ✅ 四锚均为 append 或局部替换；未整段覆写 §〇–§十六 / §一–§七 / §7.1–§7.20 / §一–§十一 |
| 历史原文保真 | ✅ 旧口径均以「原文保真 / 已 supersede」标注保留（spec §七、tasks §7.3、note §二、branch_gap_audit §四结论/三行） |
| 不宣称闭合 | ✅ 各新增节均含「不宣称」；未宣称任何支线/基线/S5/V6/T3/CP6/产品 PASS |
| 不写 current-note | ✅ 未写 `current-note.md`（G2 归主线程/Homura） |
| 不改禁改资产 | ✅ 未改 `DECISION_SHEET.md` / `public/**` / 产品码 / rules / 根 `AGENTS.md` |
| 不跑 live / 不起 dev | ✅ 仅静态文本 |

---

## 四、未落实项（显式，不静默）

1. **`branch_gap_audit.md` 非 §四 段落仍保留「D9/D11 未裁」旧口径**（超出本叶 item 6 的「§四」授权范围，未改；需后续 owner 同步）：
   - L52（§二 f24-β 行）「范围 D9/D11 未裁」
   - L133（§三.8 附近）「范围未定：D9/D11 未裁」
   - L217 / L231（§六 关键项/表）「范围 D9/D11」
   > 建议：后续批次将上述各处同步为「已裁 A（含 f33–f37，只锁范围不触发）」。
2. **`spec.md §三 C2b` / `checklist.md §一 C2b`**：本叶只改 spec C2b 口径；`checklist.md §一` C2b 证据行未含 D9/D11 范围文本（原文未提），无需改动；若后续要求「证据口径三处」含 checklist，可另批补。
3. **`topology.md §十七` 17.4 TK-11（X-M4 skill 写面）标注为「新建议」**：属规划建议，未创建目录、未落 skill；需 X-M4 工作流执行时定落点。
4. **本批未做 GN-004 审查**：W0 为落锚叶；是否对本次五锚回填拉起 GN-004 由主线程/owner 决定（本叶不自行宣称通过）。
5. **`topology.md §十六 16.5` 与 §17.1 的「T3 位置」表述差异**：§16.5 关键路径仍写「F37-SYS 软门 → f24-β → T3 → V6」，与 §17.1 新顺序（T3 → 人类活测 → 新问题回归 → V6）在「V6 位置」上冲突；§十七 supersede 句已声明冲突处以 §十七 为准，故本叶未改 §16.5（保留原文）；后续如需彻底消除双表述，建议在 §十六 加一行指针或由 owner 统一。
6. **`topology.md §十六 16.5` 与 §17.5 的「收口」表述**：§16.5 收口仍写 `F37-SYS 软门 → f24-β → T3 → V6`；同上，由 §十七 supersede 句覆盖，未改原文。
7. **`tasks.md §7.2` W3-TOTAL 行**：仍写「F37-SYS 软门检查点（W3 第一项）→ f24 最终处置…」——该行为 2026-11-01 期**历史执行台账**，按 append-only 未改；当前门描述已由 §7.3/§7.21 + `topology.md §十七` 取代。

---

## 五、不宣称

本回执**不宣称**任何支线/基线/S5 闭合、不宣称 V6/T3/CP6 已通过、不宣称任何裁决已执行、不宣称任何产品 PASS；接受 ≠ 闭合；暂缓 ≠ 拒绝；条件通过 ≠ 终态。未跑 live / 未起 dev / 未写 `current-note.md`。
