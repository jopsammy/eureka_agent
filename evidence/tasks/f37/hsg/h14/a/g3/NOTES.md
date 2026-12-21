# H-14a · G3 组盘点笔记（12 task · 只读）

> 范围：`.trae/specs/` 下 12 个目录 f20/f21/f22 · f23×2 · f24×3 · f25×2 · f26×2。
> 只读盘点，不宣claim、不判闭合、不改任何 `.trae/**`。产出 = 同目录 `inventory.json`。

## 一、逐条摘要（slug | status_raw | authority | feasibility | 关键 open item）

| # | slug | status_raw | authority | feasibility | 关键 open item |
|---|---|---|---|---|---|
| 1 | f20-abort-and-subagent-tooling | 已闭合（2026-10-10 人类批准闭合〔含协同〕） | human | closure | 残余 = FV-2 活账 / C2b 边界拍 / 冷却粒度 / 未跑面 + F2（归档 spec:7） |
| 2 | f21-ide-workbench | 已闭合（2026-10-12 人类批准「F21批准闭合」） | human | closure | 残余·非阻塞 8 项（legacy maxfs 未接线 / J2 live 观察 / C-2 丢帧链 …；归档 note:288） |
| 3 | f22-cross-branch-coordination | 已闭合（2026-10-08 人类闭合裁决：暂无法证伪 + 基本行为纪律符合基本意图 | human | closure | G-8~G-13 挂起登记（不阻断）；FA-3.6 人类终裁待决 |
| 4 | f23-ac-paradigm-migration | 已闭合（2026-10-17 人类批准「批准F23正式闭合」） | human+gn004 | closure | 契约 pyi（U0 回传载荷 MINOR）待人类批准；4c DOM 环；下波次合并修复 2 项 |
| 5 | f23-rules-reconciliation | 均为空目录，内容已并入现行支线 | none | unmappable | 空壳目录（0 文件），处置 = 删除候补/保留登记 |
| 6 | f24-ac-skill-alignment | 均为空目录，内容已并入现行支线 | none | unmappable | 空壳目录（0 文件，历史立项残留） |
| 7 | f24-beta-final-freeze | 预留 / 未启动（2026-10-21 人类终裁登记） | human | unmappable | 全部执行项未开始；不得宣称已执行 |
| 8 | f24-dual-channel-suite | 条件闭合（2026-10-21 人类终裁） | human+gn004 | closure | 残余挂账 = B-07b / G2 UI / P5 R3/R5/R9；C-f24-3 执行面 28/136 |
| 9 | f25-eureka-planning-system | f25 四锚 = `未闭合`（v2 修正后；T1 已执行 = 警示放行） | gn004 | evidence | 12 工作包未开始；V4 语义冻结未开始；CP1~CP6 全未闭合 |
| 10 | f25-prompt-methodology-unify | 均为空目录，内容已并入现行支线 | none | unmappable | 空壳目录（0 文件） |
| 11 | f26-mode-switch-system | 未闭合（规划期；WP0~WP8 全部「未开始」） | gn004 | evidence | WP0~WP8 未开始；U6 [V] V3 未裁决；CP1~CP6 全未闭合 |
| 12 | f26-s-cluster-generalization | 均为空目录，内容已并入现行支线 | none | unmappable | 空壳目录（0 文件） |

## 二、本节统计

- **覆盖**：12/12（清单逐字一致，顺序一致）。
- **四锚（spec+topology+tasks+checklist）完整数**：**5** —— f23-ac-paradigm-migration / f24-beta-final-freeze / f24-dual-channel-suite / f25-eureka-planning-system / f26-mode-switch-system。
- **缺 topology**：**7** —— f20 / f21 / f22（旧时代三件套，无 topology）+ 4 个空目录。
- **缺 checklist**：**4** —— 4 个空目录（f23-rules-reconciliation / f24-ac-skill-alignment / f25-prompt-methodology-unify / f26-s-cluster-generalization）。
- **缺 ledger**：**9** —— 仅 f23-ac-paradigm-migration（48 件）、f24-dual-channel-suite（11 件）有 ledger。
- **craft_candidates.md**：**0/12**（12 个目录均无该文件）。

### status_raw 值分布

| 值 | 数量 | slug |
|---|---|---|
| 已闭合 | 4 | f20 / f21 / f22 / f23-ac |
| 条件闭合 | 1 | f24-dual |
| 未闭合 | 2 | f25-eureka / f26-mode |
| 预留·未启动 | 1 | f24-beta |
| 空目录·内容已并入现行支线 | 4 | 4 个空目录 |

### authority 分布

| 值 | 数量 | slug |
|---|---|---|
| human | 4 | f20 / f21 / f22 / f24-beta |
| human+gn004 | 2 | f23-ac / f24-dual |
| gn004 | 2 | f25-eureka / f26-mode |
| none | 4 | 4 个空目录 |

### feasibility 分布

| 值 | 数量 | slug |
|---|---|---|
| closure | 5 | f20 / f21 / f22 / f23-ac / f24-dual |
| evidence | 2 | f25-eureka / f26-mode |
| unmappable | 5 | f24-beta + 4 个空目录 |
| craft | 0 | — |

### 不可判定清单

无。12/12 均取得显式原文状态或显式目录事实（空目录有他支线 ledger 与 current-note 原文登记），无 `unknown`。

## 三、风险 / 异常

1. **f23 多轮重开（重点）**：状态非单轮闭合，存在三段轮次，均已原文抄录：
   - 轮次① 闭合：`spec.md:189`「已闭合（2026-10-17 人类批准「批准F23正式闭合」）」+ `ledger/closure_20261017.md:3` 人类裁决原文。
   - 轮次② 重开更正：`ledger/E6_s0s1_conversion.md:3-4`「f23 **重开追加批**（append-only；不覆写既有闭合）」= 二级对齐事故更正（s0101~s0103 → `S0-*`/`S1-*` 三件）。
   - 轮次③ 再闭合：`spec.md:190` / `note.md:122`「E6/E6b = 人类批准（2026-10-18「批准批核」）——重开更正双批闭合」。
   - 另：`ledger/` 含 **27 个 verdict 文件（R-01~09 / S-01~18）+ 4 个 rereview_RG-1~4 + verdict_index**，本轮为清单式核对入口（未逐条抄录 verdict 正文），如需逐 verdict 状态须单开一轮。
2. **f22 状态沿革曲折**：闭合（2026-10-07）→ 撤销（2026-10-08 FA-2 终裁不通过）→ 再闭合（2026-10-08 人类闭合裁决）；note.md:17 明列「〔原文保真：闭合前状态 = 「未闭合·终裁不通过（2026-10-08）」〕」。本轮 status_raw 取终态。
3. **f20/f21/f22 为冷藏桩**：现行目录 spec/tasks/checklist/note 仅 5~7 行桩文（「已于 2026-10-13 冷藏收纳（人类批准）…原文保真以冻结区为准」），全部状态取冻结区 `.trae/documents/archive/anchors/branches/<slug>/`；f20 另有 `evidence/**` 27 件原位保留。
4. **4 个空目录**：`f23-rules-reconciliation` / `f24-ac-skill-alignment` / `f25-prompt-methodology-unify` / `f26-s-cluster-generalization` 经 `Get-ChildItem -Force -Recurse` 实测 **count=0**；他支线已登记为「旧试点空目录…内容已并入现行支线」（`f24-dual-channel-suite/ledger/coordination_boundary.md:90`）、f31 审计列为 D-01/D-B01-004/005（`.trae/specs/f31-architecture-audit/ledger/`）。**注意**：f31 cleanup_list 的裁决是「**全保留（登记）**，若重开须 G-f31-3 协同 + G-f31-1」，与 debt_B01 的「删除（候补）」并存，两处口径不一致，未在本次范围裁定。
5. **f24-beta 归类说明**：四锚存在但均为「最小占位，激活时填充」，状态为人类终裁登记的「预留/未启动」；按 `unmappable`（依据 = 只有占位）归入不可映射清单，而非 closure。
6. **f24 T3 task_id 缺失**：`spec.md:239` 明写「task_id = 当前不可判定（主线程未回填；rules-7 §三…）」，故其 authority 记为 human+gn004（GN-004 结论存在、ID 缺失如实登记）。
7. **f25 / f26 未闭合但非 unmappable**：两者锚点齐备、判据矩阵完整，仅有 GN-004 T1（及 f26 v5 复审）警示放行 + CP0 已闭合，因此归 `evidence` 而非 `closure`；`task_family_candidate` 仍记 `state`。

## 四、自查记录

- `inventory.json` 经 `Get-Content -Raw | ConvertFrom-Json` 解析成功，`Count = 12`，12 个 slug 与派单清单逐字一致、顺序一致。
- 证据行号抽样复核（Read 原文逐行核对，3 条）：
  - `.trae/specs/f24-dual-channel-suite/tasks.md:44` = 「检查点：CP-f24-0 已闭合…CP-f24-final 已闭合（条件闭合…）」✔
  - `.trae/documents/archive/anchors/branches/f22-cross-branch-coordination/spec.md:17` = 「闭合面：skill 包 v1.1→v1.2 谱系（SKILL.md 282 行 / SHA256 23EBC03D…30B2）…」✔
  - `.trae/specs/f31-architecture-audit/ledger/debt_B01_redundant.md:125` = 「D-B01-004 … `.trae/specs/f23-rules-reconciliation/` **0 项** …」✔
- 未修改/新建/删除 `.trae/**` 任何文件；最终仅在本目录留下 `inventory.json` / `NOTES.md`（中途用于规避控制台编码的临时清单文件已删除）。
