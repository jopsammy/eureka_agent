# RD_ACTION — Rd R6 行动决定（唯一决定 + 行动包）

> **Episode**：M4-RD-20261120｜**阶段**：R6（行动包）｜**owner**：Rd R5/R6 收口 lead（中层语义层）｜**输入**：`RD_CLASSIFY.md` + R1–R4 + R2 独立审计
> **性质**：**人类决策输入**。本文件**不自动执行**、不改产品、不跑实验；决定权归人类。
> **写面**：仅 `test_reports/f38/rd_20261120/RD_ACTION.md`。
> **唯一性原则**：本文件只给**一个且仅一个**下一步工程决定（`U` + `PKG-U`）；A/B/C/D 的**未选理由**单列，不构成并列决定。

---

## 0. 召回记录（本节点逐项点名三项纪律）

| 节点 | ① 翁法罗斯之环（M4-ringofamphoreus） | ② 石心十人（TSL = cross-branch-coordination） | ③ lelouch（G0-zero-mask-meta-discipline-ritual） | 产物 / 证据落点 |
|---|---|---|---|---|
| N3 行动包 | 我是 R5/R6 收口 lead（中层）；只出**行动包初稿**，不替父层/人类定产品结论，不建空壳层 | 卡 3 协调者只读整合：I-12 语境下出"谁做什么/依赖/顺序/闭合判据"初稿；未决交人类 | 中层 §二「冻结组级契约」：字段齐备、成本窗口、失败回退；不自闭合 | 本文件 |

> 本节点**未向下委派**（单作者整合，理由同 `RD_CLASSIFY.md §0.1`）。

---

## 1. 唯一决定

> **决定 = `U`（补证据；不进入 A/B/C/D 产品结论）→ 行动包 `PKG-U`，本批具体子项 = 一次"生产规模"定向 live trace，用于判定 G1 是否可对齐；判定前不预注册 `n_main` 为"已成立"。**

- **为什么是 U（而非 A/B/C/D）**：
  - **A** 不成立（G1 未闭合 + 无产品可执行 sparse arm + 无 live coverage）→ 不可选。
  - **B** 条件性且当前不可执行（唯一候选 S2 需 A0→真 checkpoint 接线；G1 未闭合使"硬门差多少"不可测）→ 现在选 B 会跳过接线前置。
  - **C** 是机制投资（C-1..C-5），需人类逐子项 go/no-go 且成本 `>E_low`；在 G1/coverage 未测前立项，等于用投资替代证据缺口 → 不作为当前唯一步。
  - **D** 的 D1（`total_loss`）、D2（回合中点）**已经是已定的有界决定**（不是"下一步执行"）；D3 因 G2a PASS **未触发** → D 无可执行动作。
  - ⇒ **唯一可执行且直接作用于 G5 门的是 U（补证据）**。

### 1.1 若选 U：补什么 / 谁给 / 成本 / 停止条件

| 项 | 内容 |
|---|---|
| **补什么证据** | **G1 可对齐性判定所需的一次"生产规模"定向 live trace**：写内容约 **1.3 KB** 量级（对齐离线 `checkpoint_bytes` 中位 1321 B）、prompt 约 **7 tools/window**（对齐离线 `tools_per_turn` 中位 7.0）、`turn_length`/`write`/`bash` 按 G1 口径记录并显式标注不可对齐理由。**一次 run-scoped 定向 run**（非全量重跑、不覆盖旧 run）。`n_main` 预注册**不并入本动作**——它是 G1 判绿之后的下一道门（见 §2 dependency / rd_after）。 |
| **谁给** | 执行：**R1/B0 叶**（attach-only，不改产品权限、不改 `_WRITE_PREFIXES`、不绕治理）。裁决：**人类**（是否采用"生产规模样本"作为 G1 判据；以及日后 `n_main`/阈值）。整合：group lead。 |
| **成本** | 单轮 ≤ **300s**（整轮）/ 单案 ≤ **120s** / step·stall ≤ 30s；资源门 `avail ≥ 6144MB`、本进程 RSS ≤ 1GB；**不新增产品代码、不新增依赖**；人工成本约 1 个定向批（`E_low` 内）。 |
| **停止条件** | 任一命中即**停手并如实登记**，不再调参：① 生产规模 run 后 G1 仍 `NOT_ALIGNABLE`；② `avail < 6144MB` 或 RSS 超门；③ 共享核 `23342`/桥 `8781` 不可用（`BLOCKED(kernel_unreachable)`）；④ 达 **2 次**同类失败（G1 仍不可对齐）。若判定"G1 结构性不可对齐"→ 转登记"`production-conditional` 不开放、claim 封顶 `model-conditional`"，**不得以调参凑绿**。 |
| **不做** | 不改产品治理权限；不把 `post_exec` 当 pre-action；不把 Rc 数字当 live 结论；不预注册 `n_main` 为已成立；不自动执行。 |

---

## 2. 行动包（字段：task / owner / dependency / write_surface / acceptance / cost / risk / fallback / evidence_refs / rd_in / rd_after）

### PKG-U（**本批唯一决定所对应的行动包**）

| 字段 | 内容 |
|---|---|
| **task** | 做一次"生产规模"定向 live trace（约 1.3KB 写、约 7 tools/window），判定 G1 = core `(tools_per_turn, checkpoint_bytes)` 对齐 + `turn_length`/`write`/`bash` 记录并显式给出排除理由（core 之外三项允许 `NOT_ALIGNABLE`，但须带理由）；产出 G1 三值结论与证据。 |
| **owner** | 执行：R1/B0 叶；裁决：人类；整合：group lead（R5/R6 收口 lead 汇总）。 |
| **dependency** | ① consent 有效（`consent-rd-20261120-01`，expiry 2026-11-27）；② 共享核/桥可用（运行期以 `test_reports/runtime_ports*.json` + 实际监听为准）；③ `avail≥6144MB`；④ 人类确认"生产规模样本"是 G1 的有效输入（含 §6 冲突-2 的基准效力问题）。**`n_main` 预注册是 G1 判绿之后的下一门，不在本动作内。** |
| **write_surface** | 新 run-scoped 目录 `run/trace/run-<UTC>-<runid>/`（不覆盖旧 run）；DUT 写路径限于已特批的 `sandbox/undo_turn_e2e/rd_trace/`；`RD_WIRING.md` / `RD_EVIDENCE_INDEX.md` 仅 append。**禁写**产品代码、`public/`、`.eureka/**`、`current-note.md`、rules、cherry、他支线。 |
| **acceptance** | 产出可判定的 G1 三值（`ALIGNED`/`NOT_ALIGNABLE`/`PARTIAL`）：**core `(tools_per_turn, checkpoint_bytes)` 逐项带 KS/中位比/理由并对齐判定；`turn_length`/`write`/`bash` 逐项记录 + 显式排除理由**；核心指标同轮可判（非"一轮 0 写/另一轮写量 probe-scale"的分裂态）。**口径：live 分母=window / offline=turn；`tools_per_turn` 对齐以 T1（turn↔window）成立为前提，T1 当前不可判定**——不得把 ALIGNED 写成同量纲已证。证据经 `test_entry_adapter.py`（F40 唯一入口）；缺证据 → `UNDECIDABLE`，不伪造。 |
| **cost** | 单定向批 ≤300s 整轮、单案 ≤120s；RSS ≤1GB；无产品改动；人工 ≤ `E_low`（2 engineer-days 占位）。 |
| **risk** | ① 仍不可对齐（则须承认 `model-conditional` 封顶）；② 被误读为"G1 过了 = 产品可用"（禁止）；③ 生产规模内容若触及受保护路径（须用已特批写路径）；④ 资源门/共享栈波动导致 `BLOCKED`。 |
| **fallback** | G1 仍不可对齐 → 登记"结构性不可对齐"并停（不重试第三次）；资源不足 → 停手不叠加负载；核/桥 down → `BLOCKED`，不重启共享面（跨线协同）。 |
| **evidence_refs** | `RD_WIRING.md §八/§十三`；`run/trace/run-20261123T065654Z-rdb0-targeted-89b34a/g1_metrics_corrected.json`（28B/probe-scale 现态；原 `g1_metrics.json` 保留为历史）；`RD_POLICY.md §5.1/§5.3`（live coverage 未测、成本门不可裁定）；`RD_CLASSIFY.md §2`（A 不成立、U 两形态）。 |
| **rd_in** | 是（在 Rd 内、R0 已授权范围内；G5 前的补充证据）。 |
| **rd_after** | 否（本动作在 Rd 内收口；`n_main` 预注册与正式分类在 G1 判绿后另行呈裁）。 |

---

## 3. 未选类的单句理由（不构成并列决定）

| 未选 | 一句理由 | witness |
|---|---|---|
| **A** | A 需"G2a + 七硬门全过 + 无需机制改动 + 仅测试 scope"，今日 G1 未闭合、无产品可执行 sparse arm、无 live coverage → 不成立。 | `RD_CLASSIFY.md §3.1` |
| **B** | B 的唯一候选 S2 仍 `not_wired`（需 A0→真 checkpoint 接线），且 G1 未闭合使"硬门差多少"不可测 → 当前不可执行。 | `RD_POLICY.md §3`；`RD_WIRING.md §七` |
| **C** | C 是机制投资（C-1..C-5），需人类逐子项 go/no-go 且 `>E_low`；在证据缺口未补前立项属"用投资替代证据"，不作为当前唯一步。 | `RD_CLASSIFY.md §3.3`；`RD_THEORY.md §3` |
| **D** | D1/D2 已是**已定的有界决定**（非执行动作）；D3 因 G2a PASS **未触发** → 无可执行动作。 | `RD_CLASSIFY.md §3.4`；`RD_ROLLBACK.md §一` |

> 注：若 G1 判定"结构性不可对齐"（U 的停止条件命中），**下一轮**的候选决定将转为"D（有界：承认 `model-conditional` 封顶、不做生产外推）+ 可能的 C 子项择一"——但那属**新 episode 的重新裁决**，不是本轮第二个决定。

---

## 4. 执行纪律（交执行者，不自动触发）

1. **唯一入口**：正式执行/复跑/取证经 `test_reports/_harness/test_entry_adapter.py`（F40）；直跑探针不构成证据。
2. **时间墙/资源门**：脚本内代码级 watchdog；单案 ≤120s、整轮 ≤300s、step/stall ≤30s；`avail≥6144MB`、RSS ≤1GB；超门即停并落 partial。
3. **清理**：只按适配器记录的自身 PID 树精确清理；不按名/端口模糊杀；不碰共享核/桥、他人实例、人类 Cherry（`23333`）。
4. **证据落点**：每次 run 一个 run-scoped 唯一目录；判据红先证（RED=期望失败 / GREEN=期望通过）。
5. **claim 纪律**：本动作最多产出"G1 是否可对齐"的判定；**不得**借此宣称策略效益、产品可用或生产覆盖。

---

## 5. 口径红线自检（仅列名，均未被主张）

- 未把 G2a/G2b mechanism PASS 写成策略效益 PASS / 产品可用。
- 未把 `model-conditional` 写成真实九成。
- 未以 Rc 数字替代 live 分类。
- 未把 `n_main=PENDING-PILOT` 写成已预注册。
- 未选产品默认 d、未承诺最优密度、未宣称因果。

---

## 6. 证据索引（本域）

| 内容 | 路径 |
|---|---|
| R5 分类（本决定的上游） | `RD_CLASSIFY.md` |
| R1 G1 现态 | `RD_WIRING.md §八/§十三`；两 run 的 `g1_metrics_corrected.json`（`g1_metrics.json` 保留为历史，不以其 D/p 判读） |
| R4 候选/缺口 | `RD_POLICY.md §5/§7/§9`；`run/replay/r4_candidate_points.csv` |
| R2 机制前置 | `RD_ROLLBACK.md`；`run/g2a/audit/AUDIT_REPORT.md` |
| R0 门/阈值/样本 | `RD_PREREG.md §三/§四`；`RD_DECISIONS.md §一` |
| 行动包字段模板 | `leaves/L5_classify_action.md §8`；`RD_FULL_PLAN.md §S8` |
| 执行纪律 | `AGENTS.md §4.13/§4.16`；`.opencode/rules/rules-MDLT.md` |
