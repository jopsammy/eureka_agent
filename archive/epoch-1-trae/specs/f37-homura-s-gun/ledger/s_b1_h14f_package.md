# S-B1 · f37 收口准备叶交付包（H-14f / legacy 86 / `.anchors` 归档）

> **叶**：S-B1（f37 收口准备叶；只读/静态，不跑 live、不改产品码）。
> **产出时刻**：2026-11-07（本地 +08:00）。
> **写面**：`.trae/specs/f37-homura-s-gun/ledger/**`（本文件）+（可选）f37 `note.md` append。
> **性质**：**审查包 / 方案 / 命令清单**。**不宣称 H-14、f37、C-HSG-6、C-HSG-12 闭合**；不替代人类签收与 GN-004。
> **未写**：`current-note.md`、`public/**`、产品码、rules、根 `AGENTS.md`、`.eureka/.anchors/**`、`.anchors/**`；未删除/移动/改写任何受保护文件；未 git。

---

## 〇、必读原文与「四锚已读」记录

### 0.1 已读路径（原文）

| 项 | 路径 | 状态 |
|---|---|---|
| 四锚 spec | `.trae/specs/f37-homura-s-gun/spec.md` | 已读全文（649 行） |
| 四锚 topology | `.trae/specs/f37-homura-s-gun/topology.md` | 已读全文（354 行） |
| 四锚 tasks | `.trae/specs/f37-homura-s-gun/tasks.md` | 已读全文（803 行） |
| 四锚 checklist | `.trae/specs/f37-homura-s-gun/checklist.md` | 已读全文（324 行） |
| f37 note | `.trae/specs/f37-homura-s-gun/note.md` | **不存在（当前不可判定）** |
| f37 段（缺口审计） | `.trae/specs/s5-finalization/ledger/branch_gap_audit.md` §二 #17 / §3.4 / §五 | 已读原文 |
| current-note f37 段（只读） | `current-note.md` 行 44–45 及七字段 | 已读（只读，未写） |
| legacy 证据 | `test_reports/f37/hsg/h05/**`（REPORT / ARCHIVE_PLAN / legacy_classification / draft / seal_anchors.py） | 已读 |
| H-14 证据 | `test_reports/f37/hsg/h14/{c,d,e,f}/**`（REVIEW_PACKAGE / SHORTEST_PATH_3 / CP-F37-SYS / machine_inputs） | 已读 |
| CH-HSG-2 落地 | `test_reports/f37/hsg/ch2/{submission,landing}/**`；`public/schema/anchor/`（6 文件，只读盘点） | 已读 |
| CD-HSG-12 证据 | `test_reports/f37/hsg/h12/**`（migration_dryrun / evidence_matrix / LEDGER） | 已读 |

**四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（2026-11-07T09:3x+08:00，路径见上表）。
**note.md 说明**：f37 任务目录**没有 `note.md`**（`spec/topology/tasks/checklist` 四件套存在，目录内仅 4 个 md）。按规则 note 不是第五锚，但其缺失使「跨断面交接」缺少任务级 note；本叶**不创建**新 note（append 前置文件不存在，创建属结构变更），改以本 ledger 包 + `s5-finalization/note.md`（f37 段）承担交接。**建议主线程后续补建 f37 note 或在 current-note 明确其替代关系**（登记为本批观察项，不代裁）。

---

## 一、三段交接

### (1) 工程过程

1. 逐份读 f37 四锚原文；读 branch_gap_audit #17（f37）/ §3.4、current-note f37 段（只读）。
2. 读 H-14c/d/e/f 证据与 CP-F37-SYS；核对 44 文档（30 closure + 13 evidence + 1 deferred）逐项表。
3. 读 H-05 legacy 86 分类/归档方案/封存脚本；读 H-12 迁移 dry-run 与 C-HSG 矩阵。
4. 盘点 `.anchors` 当前状态（94 JSON + `.gitkeep`）与 `public/schema/anchor/`（6 文件，CH-HSG-2 已落）。
5. 经 F40 唯一入口做**只读静态复算**（44/30/13/1；legacy 62/12/12=86；94−86=8；public 6；C-HSG 计数），PASS。
6. 形成本包：H-14f 定性/缺口/处置、44 文档逐项映射、legacy 封存方案与命令、`.anchors` 归档归置、C-HSG-6/12 残余与人类签收项。

### (2) 交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| **H-14f** | **未闭合（人类门未发生）** | 审阅包已交付（`h14/f/REVIEW_PACKAGE.md`）；人类判定未填 |
| **H-14 整体** | **未闭合** | H-14f 未过；spec §15.6 / §18.6 |
| **f37 最终闭合** | **未闭合（不得宣称）** | tasks §18.6 / checklist §11.1 |
| legacy 86 分类 | **证据具备，待人类复核** | 62/12/12=86；74/8/4；draft 86 claims / 0 violations |
| legacy 86 物理封存 / U1 tombstone | **未执行（方案就绪）** | `seal_anchors.py` dry-run 就绪；apply 未跑 |
| `.anchors` 归档 | **未执行（方案就绪）** | 本包 §四 |
| C-HSG-6 | **未闭合（人类复核未发生）** | h05 证据；h12 矩阵 |
| C-HSG-12 | **未闭合（人类签收/真实迁移窗口未发生）** | G-HSG-2 T3 警示放行；h12 dry-run |
| F37-SYS 软门（CP） | **绿（机器 15/15 + 语义已裁；public as-of 2026-11-03T08:03:01）** | CP-F37-SYS §九 |

### (3) 最终结果（本批）

- 本文件（唯一新增实体；写面 `ledger/**`）。
- 只读静态复算 PASS（0.632s；见 §六）。
- **无产品改动、无 live、无 `.anchors`/账本/public 写入、无删除/移动、无契约改动；未宣称任何闭合。**

---

## 二、H-14f 定性、证据、缺口、判据、处置

### 2.1 它是什么

**H-14f = 真实 `.trae` task 锚点（H-14c 的 44 篇）的人类审阅门**。判据不是机器再算一遍，而是：**人类能从一篇真实 task 锚点打开四锚/证据，并说出「为什么可信 / 为什么不可信」**（spec §15.5 末条；REVIEW_PACKAGE §二 四问 Q1–Q4）。

H-14f 是 **H-14 的最后一环**，也是 f37 最终闭合的四个残余之一（H-14f / legacy 封存 / `.anchors` 归档 / C-HSG-6·C-HSG-12·人类签收）。

### 2.2 当前证据（已存在、可复核）

| 证据 | 内容 | 状态 |
|---|---|---|
| `h14/documents/*.md` | 44 篇真实 task 锚点文档（1 block / 1 claim / 逐文档 body_hash） | 已产出 |
| `h14/f/REVIEW_PACKAGE.md` | 审阅入口 + 四问判据 + 44 行机器预填台账 + 12 条抽查集 | 已交付 |
| `h14/f/SHORTEST_PATH_3.md` | 只抽 3 条（f35-ux-soundscape / converge-s45-render-alignment / s0-preparation） | 已交付 |
| `h14/e/checkpoint/CP-F37-SYS.md` | 软门判词绿（机器 15/15 + D4=A 语义已裁） | 已出 |
| `h14/e/checkpoint/machine_inputs.json` | 15 项机判，全 pass；docs 44/30/13/1 | 已复核 |
| `h14/e/sample/index.html` | 真实实践五视图样张（source=h14，无 legacy 冒充） | 已交付 |
| `h14/d/recheck_after_ruling.json` | 44/44 / H-01 0 / H-02 0 / coverage 44/44 / fold A/B true | 已出 |
| `public/schema/anchor/` | CH-HSG-2 已落 6 文件（2026-11-03） | 只读确认存在 |

### 2.3 缺口（为什么现在还不能判过）

| # | 缺口 | 性质 | 处置建议 |
|---:|---|---|---|
| G-1 | **人类审阅未发生**（REVIEW_PACKAGE §五 记录表为空） | 人类门 | 必须人类填；agent 不代填 |
| G-2 | **REVIEW_PACKAGE §六 仍写「0 violations 仅对 H-01 draft 成立」**，但 CP §九 已登记 CH-HSG-2 于 2026-11-03 落 `public/`（6 文件确认存在） | 文档口径滞后 | **审阅前轻量修**：把 §六/§七 的边界改为「对 public 契约成立（as-of 2026-11-03T08:03:01）」，并保留 draft 历史 |
| G-3 | **as-of 漂移**：审阅包 as-of 2026-11-02；此后 f37 四锚 append（§十七/§十八/§十九…）会自致 evidence 漂移 | 持续性风险 | **审阅前跑一次** `recheck_after_ruling.py --refresh-on-drift`，绑新 as-of |
| G-4 | H-14f 通过与否**没有机器判据**（只能人类判） | 门禁性质 | 接受；不得以 CP 绿代替 H-14f |
| G-5 | **f37 note.md 缺失**（交接观察） | 结构面 | 主线程补建或明确替代；不阻断 H-14f |

### 2.4 验收判据（供人类）

**通过 = 下列同时成立：**

1. 从任一真实 task 锚点能打开四锚/证据（缺失项显式列出，如 topology 缺失）。
2. Q1 状态有原文 `文件:行号` 依据；Q2 权威有原文依据（human/human+gn004/gn004/none 不升格）；Q3 证据 sha256 可复算；Q4 残余显式。
3. 0 伪 closure、0 伪造 authority（CP 已机判 0；人类抽查复核）。
4. 人类在 `REVIEW_PACKAGE.md §五` 填写至少 3 条（建议 12 条）判定：`可信 / 不可信 / 需澄清`。
5. 结论能回答：「系统是否诚实、可回溯；UI 是否符合意图」。

**未过 = H-14 不得闭合、f37 不得宣称闭合。**

### 2.5 推荐处置（修 / 接受 / 暂缓）

> **推荐 =「暂缓（送人类审阅）+ 审阅前轻量修」**，不是「接受为闭合」，也不是「大修」。

- **轻量修（审阅前，约 1 个静态轮次）**：刷新 as-of 漂移（G-3）+ 校正 REVIEW_PACKAGE §六/§七 的 draft→public 口径（G-2）。不动 44 篇 claim 数值。
- **暂缓**：H-14f 只能由人类过；机器侧已就绪，等待人类用 `SHORTEST_PATH_3.md`（5 分钟）或 12 条抽查集判定。
- **不做**：不重生成 44 篇（数值未变）；不以 CP 绿/UI 样张代替人类审阅；不补填审阅记录。

### 2.6 影响面 / owner / 回退

| 项 | 内容 |
|---|---|
| **影响面** | H-14 → f37 最终闭合；S5 C7/C8（可引用 CP-F37-SYS，但必须登记 H-14f 残余）；f24-β 触发前置（F37-SYS 软门已绿，但 f37 未终闭） |
| **owner（执行/刷新）** | GL-S5-F37 / f37 主线程（H-14f 材料与 as-of 刷新）；本 S-B1 只交包 |
| **owner（裁决）** | **人类**（H-14f 审阅门）；可选 GN-004 `G-HSG-H14`（未启动） |
| **不接受时的回退** | 保留本包与证据；按人类意见修文档/证据引用 → 重跑 H-14d 复算 → 重新送审；**不删除审阅包、不改历史判定** |
| **回退点** | 44 篇文档与 `h14/d` 复算均可重跑；`current-note`/账本/public 不受影响 |

### 2.7 给人类的选择题（EC-7）

**H-14f 审阅方式（请择一）：**

- **A（推荐·最快）**：只读 `SHORTEST_PATH_3.md` 3 条（f35 / converge-s45-render-alignment / s0）→ 30 分钟内可判。
- **B（推荐·更稳）**：读 `REVIEW_PACKAGE.md` 12 条抽查集（覆盖 authority=none / 终态处置 / gn004 单侧 / deferred / 前置/活跃并列）。
- **C（保守）**：44 篇全看（成本最高，通常不必要）。
- **判定回填**：`REVIEW_PACKAGE.md §五`（agent 不代填）。

---

## 三、44 文档 F37-SYS 软门逐项映射（30 closure + 13 evidence + 1 deferred）

### 3.1 软门机判基线（已复核）

| 判据 | 期望 | 实测（本叶只读复算） | 结论 |
|---|---|---|---|
| 文档总数 | 44 | 44 | ✅ |
| closure | 30 | 30 | ✅ |
| evidence | 13 | 13 | ✅ |
| deferred | 1 | 1 | ✅ |
| machine_inputs 15 项 | 全 pass | 15/15 pass | ✅ |
| REVIEW_PACKAGE 44 行台账 | 44 行、kind 计数 30/13/1 | 44 行；30/13/1 | ✅ |
| public anchor 契约 | 6 文件 | 6 文件 | ✅ |
| CP-F37-SYS | 绿（机器 15/15 + 语义已裁） | 绿（public as-of 2026-11-03T08:03:01） | ✅ |

> 映射口径：`kind` 即 F37-SYS 软门的 claim 分类。`closure` 行计入 30；`evidence` 行计入 13；`deferred` 行计入 1。`support` 为 H-14b 口径（human/human+gn004→supported；gn004 单侧→asserted；none→none），**不等于**软门计数。

### 3.2 逐项映射表（44 行，源 = `h14/f/REVIEW_PACKAGE.md §三`，本叶机验行数/计数一致）

| # | task | kind（软门归属） | family | claim_type | status | authority | support | 证据数 | 缺失锚 | open |
|---:|---|---|---|---|---|---|---|---:|---|---:|
| 1 | `converge-s3a-runtime` | closure | state | closure | closed | human+gn004 | supported | 3 | topology | 2 |
| 2 | `converge-s45-render-alignment` | closure | state | closure | closed | human | supported | 3 | topology | 1 |
| 3 | `converge-s45-unified` | closure | state | closure | closed | human+gn004 | supported | 3 | topology | 1 |
| 4 | `f10-website-progress-tree` | closure | state | closure | closed | human | supported | 3 | topology、tasks、checklist | 1 |
| 5 | `f12-anchor-system` | closure | structural | closure | closed | human+gn004 | supported | 4 | topology | 1 |
| 6 | `f13-infra-sweep` | closure | state | closure | closed | human+gn004 | supported | 3 | topology | 3 |
| 7 | `f14-session-abstraction` | closure | state | closure | closed | human+gn004 | supported | 4 | topology | 2 |
| 8 | `f16-human-viewpoint-livetest` | closure | craft | closure | closed | human | supported | 3 | topology | 1 |
| 9 | `f17-core-render-consistency` | closure | state | closure | closed | human+gn004 | supported | 3 | topology | 1 |
| 10 | `f18-delegation-area-presentation` | closure | state | closure | closed | human+gn004 | supported | 3 | topology | 1 |
| 11 | `f19-delegation-state-lifecycle` | closure | craft | closure | closed | human+gn004 | supported | 3 | topology | 3 |
| 12 | `f20-abort-and-subagent-tooling` | closure | state | closure | closed | human | supported | 3 | topology | 2 |
| 13 | `f21-ide-workbench` | closure | state | closure | closed | human | supported | 3 | topology | 1 |
| 14 | `f22-cross-branch-coordination` | closure | craft | closure | closed | human | supported | 3 | topology | 2 |
| 15 | `f23-ac-paradigm-migration` | closure | structural | closure | closed | human+gn004 | supported | 3 | — | 4 |
| 16 | `f24-beta-final-freeze` | **deferred** | state | evidence | unverified | human | supported | 3 | — | 2 |
| 17 | `f24-dual-channel-suite` | closure | state | closure | closed | human+gn004 | supported | 3 | — | 3 |
| 18 | `f25-eureka-planning-system` | evidence | state | evidence | declared | gn004 | asserted | 3 | — | 4 |
| 19 | `f26-mode-switch-system` | evidence | state | evidence | declared | gn004 | asserted | 3 | — | 4 |
| 20 | `f27-agent-cluster-tree` | evidence | state | evidence | declared | gn004 | asserted | 3 | — | 4 |
| 21 | `f28-capability-fusion` | evidence | state | evidence | declared | gn004 | asserted | 3 | — | 4 |
| 22 | `f29-runtime-config` | evidence | state | evidence | declared | gn004 | asserted | 3 | — | 4 |
| 23 | `f30-brand-presentation` | closure | state | closure | closed | human | supported | 3 | — | 1 |
| 24 | `f31-architecture-audit` | closure | state | closure | closed | human+gn004 | supported | 3 | — | 1 |
| 25 | `f32-guidance-reconciliation` | closure | state | closure | closed | human+gn004 | supported | 4 | — | 1 |
| 26 | `f33-cherry-skill-harvest` | closure | state | closure | closed | human+gn004 | supported | 4 | topology | 1 |
| 27 | `f34-subagent-hang-guard` | evidence | state | evidence | declared | human+gn004 | supported | 4 | — | 3 |
| 28 | `f35-ux-soundscape` | evidence | state | evidence | declared | none | none | 3 | topology、checklist | 1 |
| 29 | `f36-kernel-independence` | evidence | state | evidence | declared | human+gn004 | supported | 4 | — | 3 |
| 30 | `f37-b7-reconcile-overhaul` | evidence | state | evidence | declared | human+gn004 | supported | 3 | — | 6 |
| 31 | `f37-homura-s-gun` | evidence | state | evidence | declared | human+gn004 | supported | 4 | — | 9 |
| 32 | `f7-watcher-optimization` | closure | state | closure | closed | human | supported | 3 | topology | 3 |
| 33 | `f8-delegation-presentation` | closure | state | closure | closed | gn004 | asserted | 4 | topology | 3 |
| 34 | `f9-blackbox` | closure | state | closure | closed | human+gn004 | supported | 3 | topology | 1 |
| 35 | `popper-sword` | closure | craft | closure | declared | gn004 | asserted | 3 | topology | 2 |
| 36 | `s0-preparation` | closure | structural | closure | closed | human+gn004 | supported | 3 | topology | 0 |
| 37 | `s1-activation` | closure | state | closure | closed | human+gn004 | supported | 3 | topology | 3 |
| 38 | `s2-b-delegation` | closure | state | closure | closed | human | supported | 3 | topology | 1 |
| 39 | `s2-continuity` | closure | state | closure | closed | human | supported | 3 | topology | 0 |
| 40 | `s3a-power-control` | closure | state | closure | closed | human+gn004 | supported | 3 | topology | 3 |
| 41 | `s3b-idempotency-branch` | evidence | state | evidence | closed | human | supported | 3 | topology | 2 |
| 42 | `s3b-independent-review` | closure | state | closure | closed | human | supported | 3 | topology | 1 |
| 43 | `s5-finalization` | evidence | state | evidence | declared | human+gn004 | supported | 3 | — | 3 |
| 44 | `unfreeze-tune-anchor-purification` | evidence | craft | evidence | declared | gn004 | asserted | 3 | topology | 3 |

### 3.3 计数守恒断言（本叶机验）

```text
closure = 30  (rows: 1-15,17,23-26,32-36,37-40,42)  -> 30
evidence = 13 (rows: 18-22,27-31,41,43,44)          -> 13
deferred = 1  (row: 16)                              -> 1
total    = 44                                        -> 44
```

- 与 `machine_inputs.docs_44`（44/30/13/1）一致；与 CP-F37-SYS §二 #1 一致。
- `support` 分布（机判）：supported 35 / asserted 8 / none 1；`authority`：human 35 / gn004 8 / none 1（CP §二 #5/#6）。

> **H-14f 审阅建议优先看**：`f35`（authority=none，敢不敢说没有）、`converge-s45-render-alignment`（终态处置原文保留）、`f23`（多轮重开）、`f8`/`popper-sword`（gn004 单侧不升格）、`s1-activation`（文件级权威）、`f24-beta-final-freeze`（deferred 不伪造 closure）、`f37`/`f37-b7`（并列不越权裁定）。

---

## 四、legacy 86 物理封存 / U1 tombstone 可执行方案（只出方案与命令，不执行）

> **硬约束**：**不删除、不改写、不移动 `.anchors` 任何文件**；封存 = tombstone 状态声明 + 目录只读化，不是删除/搬迁。本叶**未执行**任何写模式。

### 4.1 不变量

| 项 | 约定 |
|---|---|
| I11 | 不重写账本、不删历史；legacy 只做一次性分类/隔离 |
| 写权 | `.anchors/**` 归档写 = **人类授权窗口内单次写**；账本 = **U1 单写者** |
| 三桶 | 62 `legacy_placeholder` + 12 `legacy_unbacked` + 12 `legacy_open`(8 未闭+4 已闭) = 86 |
| status 相容 | 74 当前不可判定 / 8 未闭合 / 4 已闭合 |
| 物理动作 | 仅 tombstone 事件 + 只读 ACL；**无 rm / mv / 覆盖** |

### 4.2 前置门（任一不过即不进入封存窗口）

1. **人类复核/批准分类表 + `legacy-86.anchor.draft.md`**（C-HSG-6 / A-C5-01）——未批不封存。
2. **人类窗口 token** `HW-YYYYMMDD-XXXXXX`（单次写授权）。
3. **U1 单写者在场**，确认 `events.jsonl` 追加路径与事件 schema。
4. **资源门**：`avail ≥ 6144MB`；无 dev/live；不重启共享核 4096 / 桥 8770。
5. **基线快照**：`.anchors/*.json` + `events.jsonl` 的 SHA256 与 `h05/integrity_before.json` 一致（不一致 → 先复算/刷新，不得直接封存）。
6. **legacy 子集身份确认**：当前 `.anchors` = 94 JSON（86 legacy + 8 非 legacy）；封存对象**仅 86 legacy**（按 `legacy_classification.json.rows[].file` 的 id 集），**8 个非 legacy 运行态锚点不封存**。

### 4.3 步骤与命令清单（按序；★ = 需人类窗口）

| # | 动作 | 命令 / 操作 | 预期 |
|---:|---|---|---|
| S1 | 只读分类复算 | `python test_reports/f37/hsg/h05/tools/classify_legacy.py` | 62/12/12=86；74/8/4；`integrity_unchanged=true` |
| S2 | H-01 草案校验 | `python test_reports/f37/hsg/h01/tools/check_h01.py --files test_reports/f37/hsg/h05/legacy-86.anchor.draft.md` | `violations=0`，exit 0 |
| S3 | 草案结构校验 | `python test_reports/f37/hsg/h05/tools/validate_draft.py` | `claims=86 / 14 fields=86 / PASS` |
| S4 | 红先证复跑 | `python test_reports/f37/hsg/h05/tools/validate_draft.py --red` | 改 `archived→active` 被拒（L-04/L-08） |
| S5 | 封存脚本 dry-run | `python test_reports/f37/hsg/h05/tools/seal_anchors.py --human-window DRYRUN-NOT-AUTHORITATIVE` | 86 planned tombstones；`deletes=false`；`writes_protected_paths=false` |
| S6★ | 生成 tombstone 事件载荷 | `python test_reports/f37/hsg/h05/tools/seal_anchors.py --human-window HW-YYYYMMDD-XXXXXX --apply --allow-write --out-dir test_reports/f37/hsg/h05/tmp` | 仅写 `h05/tmp/seal_tombstone_events.jsonl`（86 行）；**脚本仍不碰 `.anchors`/账本** |
| S7★ | **U1 单写追加 86 条 tombstone** | 由 U1 在窗口内把 S6 的 86 条 `anchor.archived` 事件 append 到 `events.jsonl`（append-only） | 账本 +86 行；旧行不改 |
| S8★ | `.anchors` 只读化 | 人类窗口对 `.anchors/` 施加只读 ACL/属性（**不移动/不改名/不删除**） | 文件内容哈希不变；仅属性变化 |
| S9 | 封存后快照 | 重取 `.anchors/*.json` + `events.jsonl` SHA256 | 86 文件内容哈希 = S1 前；账本仅追加 |
| S10 | 留痕 | 把 S1–S9 结果写入 `.trae/documents/` 变更档（rules-6） | 可回溯、可恢复 |

### 4.4 tombstone 事件形状（U1 追加）

```json
{
  "event_type": "anchor.archived",
  "anchor_id": "<anchor id>",
  "source_file": ".anchors/<file>.json",
  "file_sha256": "<sha256>",
  "tombstone": true
}
```

- `anchor.archived` 是**状态迁移声明**，不是删除；文件中数据仍可读。
- 由 U1 单写者 append-only 追加；**不重写历史行**。

### 4.5 恢复（reopen）与可恢复性

```text
archived --(anchor.reopened + 新 generation + supersedes + 回放事件 + anchor_validate)--> active
```

1. 从归档文档级块（`.trae/documents/archive/anchors/legacy-86.anchor.md`）与 `.anchors/*.json` 原文重读。
2. U1 追加 `anchor.reopened`（指明 anchor_id / generation / 原因 / 授权人）。
3. 新 `generation+1`，`supersedes` 指向被 archived 的 generation；禁止覆盖旧世代。
4. 回放封存期间冻结事件；重新 `anchor_validate` 通过且 `authority ∈ {human, gn004}` 才可回活跃集。

> **诚实边界（H-12 dry-run 实证）**：字节级恢复已证明（86/86、byte-restore equal）；但 generation-2 reopen 块**故意不通过** H-01（`H01-BODYHASH` / `L-04` / `L-08`，258 violations）。**真实重入必须补新证据 + human/gn004 权威**，不得用 dry-run 绕过。

### 4.6 回退与禁止事项

| 阶段 | 回退 |
|---|---|
| 分类/校验 | 只读，无副作用；删 h05 输出即可（不删历史证据） |
| 人类未批 | 不进入窗口；`.anchors` 原样 |
| S6 失败 | 未写受保护路径；重试或放弃 |
| S7 失败 | tombstone 未落账；`.anchors` 未改；可重试 |
| S8/S9 异常 | 移除只读属性（人类窗口）；内容哈希不变即可回退 |

**禁止**：删除/移动/覆盖 `.anchors`；无 token 运行 apply；把 `legacy-86.anchor.draft.md` 当已生效声明；宣称 940/995 已治愈；重写账本行。

---

## 五、`.anchors` 只追加 / 可回溯归置方案

### 5.1 归置总表（谁写、谁只读）

| 对象 | 归置 | 写者 | 本叶/常规读者 | 可回溯性 |
|---|---|---|---|---|
| `.anchors/*.json`（legacy 86） | **原位封存**（不移动/不删除） | **Homura**（tombstone/reopened 正式化）；账本由 **U1** 单写 | **只读**（封存后目录只读） | 文件哈希 + tombstone 事件 + 文档级归档块 三方独立复算 |
| `.anchors/*.json`（非 legacy 8） | **保持活跃运行态**（不封存、不进 legacy 块） | **Homura**（运行期维护） | 只读消费 | 运行态世代链 |
| `.trae/documents/archive/anchors/legacy-86.anchor.md` | **文档级归档块**（1 block / 86 claims；`scope=f37/b7`、`status=archived`、`provenance=structured`、`authority.kind=none`） | **Homura 正式化**（人类窗口） | **只读历史归档** | 只追加；旧版本不覆写 |
| `.trae/documents/archive/anchors/legacy/**`（既有归档副本） | 历史归档 | 过去已写；本轮**不写** | **只读** | 只读 |
| `test_reports/f37/hsg/h05/legacy-86.anchor.draft.md` | staging 草案 | H-05（已写） | **只读**（本轮不改） | 草案 + 校验结果 |
| `test_reports/f37/hsg/h05/legacy_classification.{json,csv}` | 分类证据 | H-05（已写） | **只读** | 可复算 |
| `test_reports/f37/hsg/h12/tmp/{archive,anchors_sim,archived_sim,backup}/**` | 迁移演练产物 | H-12（已写） | **只读** | 演练证据 |
| `test_reports/f37/hsg/h05/tmp/seal_tombstone_events.jsonl` | S6 生成的待追加载荷 | 窗口内脚本（只写此文件） | **只读** | 86 行事件源 |
| 本文件 | S-B1 交付包 | S-B1（已写） | **只读** | 追加式留痕 |

### 5.2 归置规则（只追加/可回溯）

1. **不移动、不删除、不改名**任何 `.anchors` 文件；封存靠 tombstone + 只读 ACL 表达。
2. **归档块只追加**：`legacy-86.anchor.md` 写作一次后进入只读历史；后续修订走新 generation + `supersedes`，不覆写旧块。
3. **双源可回溯**：每条 archived claim 的 `evidence.ref = .anchors/<file>`、`evidence.hash = 真实 sha256`、`valid_until.dependency = 同 hash`；恢复靠「归档块 + 账本事件 + tombstone/reopened」三方复算。
4. **legacy 与非 legacy 分离**：8 个非 legacy 运行态锚点**不得**混入 legacy 块（否则伪造归档范围）。
5. **Homura 独占写**：`.anchors/**` 与 legacy 归档块的正式化归 Homura；本叶与其它执行者**只读**。
6. **U1 独占账本写**：tombstone/reopened 事件由 U1 append-only 写入；禁止旁路写 `events.jsonl`。

### 5.3 当前盘点（静态复算，2026-11-07）

| 项 | 值 |
|---|---|
| `.anchors` JSON 文件 | **94** |
| 非 JSON | `.gitkeep`（1） |
| legacy 86（分类 rows） | **86**，`legacy_missing_files = []`（全部仍在原位） |
| 非 legacy（94 − 86） | **8**：`S2_步10.json`、`S2_步11.json`、`S5_state_alignment_20261104.json`、`WP2_步1.json`、`WP2_步11.json`、`current-note.md.json`、`f25_K6_dualprobe_20261104.json`、`现状对齐与锚点更新：…json` |

> **结论**：legacy 86 仍有**精确 id 集**可封存；8 个非 legacy 是后来运行态锚点（含 1 个治理管线生成空壳锚点，S5 对账已登记待裁），**不属于 legacy 封存范围**。

---

## 六、C-HSG-6 / C-HSG-12 残余与人类签收项

### 6.1 C-HSG-6（legacy 86 分类守恒 + 人类复核）

**证据（已有）**

- `h05/legacy_classification.json`：三桶 62 + 12 + 12 = 86；status 74/8/4；`integrity_unchanged=true`。
- `h05/legacy-86.anchor.draft.md`：1 block / 86 claims / 14 fields / 0 violations（H-01 与 `validate_draft` 双 PASS）。
- 红先证：改 `archived→active` 被 L-04/L-08 拒绝。
- 本叶复算：86 / 62-12-12 / 74-8-4 / draft claims 86 / legacy_missing=[] 全一致。

**缺口**

1. **人类复核/批准分类表未发生**（A-C5-01 / C-HSG-6）。
2. **基线 as-of 漂移**：分类基线 2026-10-30（当时 `.anchors` 86）；当前 `.anchors` 94（+8 非 legacy）。必须明确「C-HSG-6 守恒对象 = 86 legacy id 集，不是当前全部 94」。
3. 若人类要求「对当前目录重新守恒」，需复跑分类并重新批准。

**选项**

- **A（推荐）**：人类批准 `legacy_classification.json.rows[]` 的 **86 id 集**为封存对象；8 个非 legacy 显式排除；as-of 绑定 2026-10-30（或复跑日）。
- **B（更稳）**：复跑 `classify_legacy.py` 对当前 `.anchors` 过滤 legacy id → 出刷新表 → 人类批准（成本 +1 静态轮次）。
- **C（批处理）**：与 C-HSG-12 / 真实封存窗口合并一次人类签收（减少往返）。

**通过判据**：三桶并集 = 86 且与 status 74/8/4 相容；人类签收；账本不变；封存可恢复。

### 6.2 C-HSG-12（GN-004 T3 + 人类签收 + 迁移/回滚演练）

**证据（已有）**

- **G-HSG-2 T3 = 接受（警示放行；r3 P0=0、P1=0、P2=7）**（2026-10-30；`ses_e734bc5eeffe0V0OkBTnhh4Dk1`）。
- `h12/migration_dryrun.json`：86 tombstone / 86 reopen / byte-restore equal / `.anchors` 与账本不变 / seal 未 `--apply`。
- `h12/evidence_matrix.md`：19 判据 14 通过 / 1 部分 / 1 未执行 / 3 未闭合（该矩阵时点早于后续 live/wiring）。
- CP-F37-SYS 绿；CH-HSG-2 于 2026-11-03 落 `public/`（6 文件确认）；C-HSG-16 后续 live + S5 模块0 接线已闭合（机器面）。

**缺口**

1. **人类最终签收 H2 未发生**（迁移分类表批准 + 档 C 收口）。
2. **真实迁移/封存/回滚未在人类窗口执行**（仅 dry-run）。
3. **T3 覆盖时点较早**：G-HSG-2 T3 在 W5（2026-10-30），未覆盖后续 C-HSG-16 live、S5 模块0 接线、CH-HSG-1/2 落位；是否重跑 T3 需人类裁。
4. h12 矩阵的 C-HSG-16/CH-HSG-1/2 状态已过时（本包已按后续证据更新，但矩阵原文未重生成）。

**选项**

- **A（推荐）**：接受 G-HSG-2 T3 警示放行 + 登记 P2=7 残余；在**真实封存窗口**完成后做 H2 人类签收；不强制重跑 T3。
- **B（更强）**：对 2026-11-04 之后的证据（C-HSG-16 live / S5 wiring / CH landing）**重跑 GN-004 T3**，再签收（+1 审查周期）。
- **C（批处理）**：与 f24-β / 分发前总签合并（减少人类往返，但 f37 终闭更晚）。

**通过判据**：GN-004 T3 通过/警示放行（无 `SOFT_BLOCK`）+ 人类签收 + 真实迁移/回滚可恢复；未过不得宣称 C-HSG-12 / f37 闭合。

### 6.3 人类签收项清单（汇总）

| # | 签收项 | 机器面状态 | 证据入口 | 选项 |
|---:|---|---|---|---|
| 1 | **H-14f 真实 task 锚点审阅** | 审阅包就绪；未审 | `h14/f/REVIEW_PACKAGE.md` + `SHORTEST_PATH_3.md` | A 3 条 / B 12 条 / C 44 条 |
| 2 | **C-HSG-6 legacy 86 分类表批准** | 62/12/12 守恒；未复核 | `h05/legacy_classification.json` | A 批 86 id 集 / B 复跑 / C 批处理 |
| 3 | **C-HSG-12 H2 最终签收** | T3 警示放行；真实窗口未执行 | `h12/**` + `h14/e/checkpoint/CP-F37-SYS.md` | A 接受 T3 / B 重跑 T3 / C 合并 |
| 4 | **真实封存/回滚窗口授权** | 方案+脚本就绪；未执行 | `h05/ARCHIVE_PLAN.md` + `seal_anchors.py` | 授权窗口 / 暂缓 |
| 5 | **根级扁平 `public/schema/governance_event_log.schema.json`（1.0.0）去留** | 与 `governance_event_log/` 1.1.0 双源并存 | CP §九 残余 | 接受登记 / 授权删除（public 变更需单独授权）/ 暂缓 |
| 6 | **`.anchors` 94 vs snapshot 86 as-of 漂移** | 已如实登记 | 本包 §五.3 | 以 94 为新基线 / 以 legacy 86 为封存基线 |
| 7 | **真实活跃 `anchor/v1` = 0（四卡 OK 空态）** | 已知；非四边界触发阻断 | `live_20261104/` | 知悉 / 造活跃集窗口 |
| 8 | **f37 note.md 缺失** | 结构缺失 | 本包 §〇 | 主线程补建 / 明确以 current-note 替代 |

### 6.4 其它必须随结论一起写的边界

1. **0 violations 现对 `public/schema/anchor/`（CH-HSG-2 已落，as-of 2026-11-03T08:03:01）成立**；`REVIEW_PACKAGE.md §六` 的 draft 口径为历史，**审阅前应校正**（不影响 44 篇 claim 数值）。
2. **as-of 漂移是持续风险**：`.trae/specs/**` 并行写 + f37 四锚 append 会自致漂移；分发前必须 `--refresh-on-drift` 重跑并换 as-of。
3. **legacy 封存是非删除**：tombstone + 只读 ACL；任何“已删除/已迁移”表述均不成立。
4. **未执行**：真实 `.anchors` 封存、U1 账本追加、只读 ACL、真实回滚演练、人类签收、H-14f 审阅。

---

## 七、静态复算（经 F40 唯一入口；只读）

### 7.1 执行

```text
python test_reports/_harness/test_entry_adapter.py \
  --script "C:\Users\jopsa\AppData\Local\Temp\opencode\s_b1_static_recompute.py" \
  --case-id s_b1_static \
  --case-timeout-s 120 --whole-timeout-s 120 --stall-s 30 \
  --evidence-dir "C:\Users\jopsa\AppData\Local\Temp\opencode\s_b1_evidence3"
```

### 7.2 结果

| 项 | 值 |
|---|---|
| 状态 | **PASS**（exit 0；counts PASS 1 / 其它 0） |
| `wall_actual` | **0.576s**（总 0.632s；**≤5min**） |
| 资源门 | `avail 12535.6MB ≥ 6144MB`；`rss_limit 1024MB` 未触发 |
| 审批门 | `case=120s / whole=120s`，无越级，无需特批 |
| 窗口 | `no_window=true`（无可见窗） |
| 脚本 SHA256 | `D2E3229824D84AEE9B706E0AFF843CBADCBEADF8A7193A00C35A07044EB8E9CE` |
| summary SHA256 | `A051D7053C47A7B563057D3A7395B28DDA7EDCFFC281708285382028A6D916BA` |
| 证据目录（原始） | `C:\Users\jopsa\AppData\Local\Temp\opencode\s_b1_evidence3\`（`summary.json` / `s_b1_static/{result,time_wall,preflight,cmd,stdout,stderr,progress,resources,orphans}.json|log`） |
| 证据副本（durable） | `.trae/specs/f37-homura-s-gun/ledger/s_b1_static_evidence/**`（同一批文件逐字复制；写面 `ledger/**`） |

### 7.3 复算项与值（`stdout.log`）

| 复算项 | 值 |
|---|---|
| `machine_inputs` | 15 项，全 pass |
| docs | 44 / closure 30 / evidence 13 / deferred 1 |
| REVIEW_PACKAGE 行 | 44；kind = closure 30 / evidence 13 / deferred 1 |
| legacy | total 86；62 / 12 / 12；status 74 / 8 / 4；draft claims 86 |
| `.anchors` | 94 JSON + `.gitkeep`；legacy rows 86；`legacy_missing_files=[]`；非 legacy 8 |
| `public/schema/anchor/` | 6 文件 |
| f37 note / ledger | note **不存在**；ledger 目录本批新建（本文件所在） |
| `problems` | **[]** |

### 7.4 复算脚本（内嵌，可重建；只读，不写仓库）

> 脚本原文已写至临时目录；以下为其核心逻辑（供复算者重建，不写仓库资产）：

```python
# 读取并断言：machine_inputs 15/15、docs 44/30/13/1、
# REVIEW_PACKAGE §三 表 kind 计数 30/13/1、legacy 86/62-12-12/74-8-4、
# legacy draft claims 86、.anchors 94 JSON、public/schema/anchor 6 文件、
# legacy_missing=[]、非 legacy=8。任一不符 -> 非零退出。
```

> 说明：本静态复算只证明**计数/结构/证据文件存在性**，**不构成** H-14f 语义判定、C-HSG-6 人类复核或 C-HSG-12 签收。

---

## 八、待人类裁决汇总（选择题，EC-7）

1. **H-14f**：A 3 条最短路径（推荐）/ B 12 条 / C 44 条；判定回填 `REVIEW_PACKAGE.md §五`。
2. **C-HSG-6**：A 批准 86 legacy id 集（推荐）/ B 复跑分类再批 / C 与 C-HSG-12 合并。
3. **C-HSG-12**：A 接受 T3 警示放行 + 窗口后 H2 签收（推荐）/ B 重跑 T3 / C 合并 f24-β。
4. **封存窗口**：授权（给 `HW-YYYYMMDD-XXXXXX`）/ 暂缓。
5. **根级扁平 governance_event_log 1.0.0**：接受登记 / 授权删除 / 暂缓。
6. **`.anchors` 基线**：94 新基线 / 86 legacy 封存基线。
7. **f37 note.md**：主线程补建 / 明确替代。

---

## 九、边界与声明

1. **本包不宣称任何闭合**：H-14 / H-14f / C-HSG-6 / C-HSG-12 / f37 **均未闭合**。
2. **无越界写**：未写 `current-note.md`、`public/**`、产品码、rules、根 `AGENTS.md`、`.eureka/.anchors/**`；未改冻结契约；未删除/移动任何 `.anchors` 文件。
3. **note.md**：f37 无 note.md；本叶未创建（append 前置不存在），交接由本包承担；建议主线程补齐。
4. **四锚已读**：`spec.md / topology.md / tasks.md / checklist.md`（2026-11-07，见 §〇）。
5. **后续接续入口**：
   - H-14f：`test_reports/f37/hsg/h14/f/REVIEW_PACKAGE.md` + `SHORTEST_PATH_3.md`；人类判定后回填。
   - legacy 封存：本包 §四 + `test_reports/f37/hsg/h05/ARCHIVE_PLAN.md` + `seal_anchors.py`。
   - 归档归置：本包 §五。
   - C-HSG-6/12：本包 §六。
6. **复算**：F40 入口 PASS（0.632s；证据原始 `s_b1_evidence3`，durable 副本 `ledger/s_b1_static_evidence/`）；`problems=[]`。

---

## 十、2026-11-08 W3-H 勘误补记（append-only；不改上文）

> **性质**：S5 裁决对齐批 `W3-H` 对本包两处**时点漂移**的补记。**不宣称闭合、不改封存对象。** 详见 `ledger/w3h_f37f40_brief.md`。

1. **note.md（F37-8）**：包内 §九-3 / §三「f37 无 note.md」为 2026-11-07 09:3x 时点描述，**已过时**。实际 `note.md` 已于 **2026-11-07 10:48** 由 **S-E1 静态记账叶**补建（追加前 10350 B；含三段交接 + 五字段）。以磁盘为准。
2. **`.anchors` 计数漂移（F37-6）**：本包 §五.3「94 JSON」为 2026-11-04 时点。**2026-11-08 本叶只读实测 = 99 JSON**（86 legacy + 13 非 legacy，+5）。新增 5 个非 legacy（`F13_B4_case20-a-5663480` / `case22-2398621-1/2` / `case22-6035493-1/2`，mtime 2026-11-07）**不进封存范围**。
3. **不变项**：**封存对象仍 = 86 legacy**（F37-2 已批 id 集）；94 / 99 **均不得写成封存数**；窗口前须重绑 as-of。
