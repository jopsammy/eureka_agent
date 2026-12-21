# f31 · CP6 残余收口决策包（DECISION_PACKAGE · 2026-11-16）

> **叶身份**：f31（架构审计）支线执行叶 —— CP6 残余收口**决策材料**（不建下级、不做清理、不跑 live）。
> **写面（实际）**：`test_reports/f31/cp6_closeout_20261116/**` + `.trae/specs/f31-architecture-audit/{note.md,tasks.md}`（append-only）。
> **未写**：`opencode/**`、`cherry-studio-v1.9/**`（未列名）、`modules/**`、`public/**`、`.eureka/**`、`current-note.md`、rules、根 `AGENTS.md`；未删除任何文件。
> 〔口径限定〕以上未写/未删陈述为 **2026-11-16 决策叶**口径；**2026-11-17 删除批另立**（见头部追补，写面 = 6 个列名文件 + `test_reports/f31/**` + `note.md`/`tasks.md`）。
> **动作边界**：未启 dev、未跑 live / MDLT / CDP、未碰共享核 4096 / 桥 8770 / 23333、未按名杀进程。
> **口径（最高优先）**：`register_no_action` = **登记无动作**（非已关、非删除授权）；**技术可关 ≠ CP6 已关**；**可静态关闭 ≠ 签收**；**接受 ≠ 闭合**；本叶**不代人类裁决、不宣称 f31 / CP6 / P1 67 闭合**。
> **四锚已读（2026-11-16，逐份原文）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`。

> 🟥 **2026-11-17 执行追补（本批新增，原文保留）**：人类裁决 **2026-11-16「H1–H5 全部切干净、不保留」** 已执行 → **H1–H5 已删除**（逐文件列名 6 个文件，快照+sha256 校验）；`P1-B-082` 经 `git` 追溯一次，无批次归属 → 记 **`resolved_deleted_unattributed`（已删干净（归因未留痕））**。
> 计数：**53 accepted + 5 deleted + 1 resolved_deleted = 59**；**CP6 静态残余归零，live 门未过**。
> 证据：`test_reports/f31/deletions_20261116/**`（`manifest.json` / `d9_trace.json` / `leaf1_delete.json` / `leaf2_delete.json` / `instrument_selfcheck.json` / `runs/**`）；变更档：`.trae/documents/20261116_模块0_f31残余H1-H5清除.md`。本批**未**改 `opencode/**` 其他文件、未改 `public/**` / `.eureka/**` / rules / 根 `AGENTS.md`。
> ⚠️ **追认项**：H5 删除 = 由人类裁决**解除** `AGENTS §4.2 / §4.2.1 禁止项-1`（`run()` L950 永久禁止触碰）。`AGENTS.md` 与 `.trae/specs/s5-finalization/cherry-write-surface.md` 对应条款已成为历史约束，**待人类追认后单独修订**（本叶无该写面）。

---

## 一、结论首发

| 项 | 值 |
|---|---|
| CP6 残余总账 | **59** = **53** `candidate_static` + **5** `needs_human` + **1** `void` |
| 53 项性质 | **53/53 位于 `opencode/**` 禁写面**（AGENTS §4.2 基线零改动）→ 唯一合法处置 = 登记无动作 |
| 53 项人类动作 | **已聚合接受（D7=A，2026-11-16，`human_accepted_no_action` 53）**；**不构成删除授权** |
| D8 / D9 | **仍待裁**（本批不处置 H1–H5 / `P1-B-082`） |
| 5 项人类 | H1–H4 删/留（授权类）+ H5（SD-2 终裁，4 选项） |
| 1 项 void | `P1-B-082`（对象不在盘，归因无留痕）——**记录项，非裁决** |
| batch2 运行期冒烟 | **未执行**（不属 59，单列 CP6 live 门） |
| 计数三源 | **一致**（见 §六.3）：res59 59 / brief 43+11+5 / matrix 53+5+1；**59 = 53 + 5 + 1** |
| 本叶交付 | **执行级完成**；**CP6 / f31 未闭合** |

> **一句话**：53 项的**技术命题**均能由静态证据唯一确定（存在性 / 静态可达性 / 通道暴露 / 构建输入 / 落位），**不欠 live、不欠逐项裁决**；它们停在 `opencode/**` 禁写面，**只能登记、不能执行**。本包交付的是**可交人类勾选的决策材料**，不是签收。

---

## 二、53 项登记包（`case_id → path → 证据 → disposition → 理由`）

**判据组图例**：`BI` = 活动构建输入/工作区依赖（**不可删**）；`NE` = 代码级静态无暴露（`modules/**` import=0，**保留**）；`BL` = §4.2 基线内（域外文档/演示物/品牌/非活跃包，**保留登记、无动作**）。
**逐项完整理由**（`static_basis` / `residual_risk` / `evidence_refs`）见 `matrix.json#items`；下表每行均可按 `res59#<ID>` 复算。

### 2.1 G2 聚合接受（已裁决：D7=A）

> **裁决**：`D7 = A`（2026-11-16，人类）→ **53 项已聚合接受**。
> `[x] ① 聚合接受（保留 / 无动作 / 不可删）` —— `matrix.json` 中 53 项 `disposition=human_accepted_no_action`、`decided_by=human`、`decision_ref="2026-11-16 D7=A"`；原 `register_no_action` 证据字段保留（`prior_disposition` + `evidence` 不变）。
> `[ ] ② 不接受 / 要求重审` —— **未采纳**；若日后重审，按指定 ID 另批（本批不重开）。
> **口径**：**53 项已聚合接受；不构成删除授权；CP6 未闭合**。D8/D9 仍待裁；H1–H5 / `P1-B-082` 本批不处置。
> **标注**：53 项全部为 `opencode/**` 禁写面；**技术可关 ≠ 已关**；**接受 ≠ 闭合**。

### 2.2 53 条逐项登记（53/53 可寻址）

| case_id | path（repo 相对） | 组 | disposition | 证据 / 理由 |
|---|---|---|---|---|
| P1-A-015 | opencode/artifacts | BL | register_no_action | res59#P1-A-015 |
| P1-A-033 | opencode/README.ar.md | BL | register_no_action | res59#P1-A-033 |
| P1-A-034 | opencode/README.bn.md | BL | register_no_action | res59#P1-A-034 |
| P1-A-035 | opencode/README.br.md | BL | register_no_action | res59#P1-A-035 |
| P1-A-036 | opencode/README.bs.md | BL | register_no_action | res59#P1-A-036 |
| P1-A-037 | opencode/README.da.md | BL | register_no_action | res59#P1-A-037 |
| P1-A-038 | opencode/README.de.md | BL | register_no_action | res59#P1-A-038 |
| P1-A-039 | opencode/README.es.md | BL | register_no_action | res59#P1-A-039 |
| P1-A-040 | opencode/README.fr.md | BL | register_no_action | res59#P1-A-040 |
| P1-A-041 | opencode/README.gr.md | BL | register_no_action | res59#P1-A-041 |
| P1-A-042 | opencode/README.it.md | BL | register_no_action | res59#P1-A-042 |
| P1-A-043 | opencode/README.ja.md | BL | register_no_action | res59#P1-A-043 |
| P1-A-044 | opencode/README.ko.md | BL | register_no_action | res59#P1-A-044 |
| P1-A-045 | opencode/README.md | BL | register_no_action | res59#P1-A-045 |
| P1-A-046 | opencode/README.no.md | BL | register_no_action | res59#P1-A-046 |
| P1-A-047 | opencode/README.pl.md | BL | register_no_action | res59#P1-A-047 |
| P1-A-048 | opencode/README.ru.md | BL | register_no_action | res59#P1-A-048 |
| P1-A-049 | opencode/README.th.md | BL | register_no_action | res59#P1-A-049 |
| P1-A-050 | opencode/README.tr.md | BL | register_no_action | res59#P1-A-050 |
| P1-A-051 | opencode/README.uk.md | BL | register_no_action | res59#P1-A-051 |
| P1-A-052 | opencode/README.vi.md | BL | register_no_action | res59#P1-A-052 |
| P1-A-053 | opencode/README.zh.md | BL | register_no_action | res59#P1-A-053 |
| P1-A-054 | opencode/README.zht.md | BL | register_no_action | res59#P1-A-054 |
| P1-A-055 | opencode/screenshot-uk.png | BL | register_no_action | res59#P1-A-055 |
| P1-A-057 | opencode/sdks | BL | register_no_action | res59#P1-A-057 |
| P1-A-065 | opencode/packages/app | BI | register_no_action | res59#P1-A-065；build.ts:26 嵌入 app → 不可删 |
| P1-A-066 | opencode/packages/cli | BL | register_no_action | res59#P1-A-066 |
| P1-A-067 | opencode/packages/client | BL | register_no_action | res59#P1-A-067 |
| P1-A-069 | opencode/packages/console | BL | register_no_action | res59#P1-A-069 |
| P1-A-072 | opencode/packages/desktop | BL | register_no_action | res59#P1-A-072 |
| P1-A-073 | opencode/packages/docs | BL | register_no_action | res59#P1-A-073 |
| P1-A-075 | opencode/packages/effect-sqlite-node | BI | register_no_action | res59#P1-A-075；core 依赖声明 → 保留 |
| P1-A-076 | opencode/packages/enterprise | BL | register_no_action | res59#P1-A-076 |
| P1-A-077 | opencode/packages/function | BL | register_no_action | res59#P1-A-077 |
| P1-A-080 | opencode/packages/identity | BL | register_no_action | res59#P1-A-080 |
| P1-A-090 | opencode/packages/session-ui | NE | register_no_action | res59#P1-A-090 |
| P1-A-091 | opencode/packages/slack | NE | register_no_action | res59#P1-A-091 |
| P1-A-092 | opencode/packages/stats | NE | register_no_action | res59#P1-A-092 |
| P1-A-093 | opencode/packages/storybook | NE | register_no_action | res59#P1-A-093 |
| P1-A-094 | opencode/packages/tui | BI | register_no_action | res59#P1-A-094；workspace:* + import → 不可删 |
| P1-A-095 | opencode/packages/ui | NE | register_no_action | res59#P1-A-095 |
| P1-A-096 | opencode/packages/web | NE | register_no_action | res59#P1-A-096 |
| P1-A-097 | opencode/packages/protocol/src/groups/agent.ts | NE | register_no_action | res59#P1-A-097 |
| P1-A-098 | opencode/packages/protocol/src/groups/command.ts | NE | register_no_action | res59#P1-A-098 |
| P1-A-099 | opencode/packages/protocol/src/groups/credential.ts | NE | register_no_action | res59#P1-A-099 |
| P1-A-101 | opencode/packages/protocol/src/groups/fs.ts | NE | register_no_action | res59#P1-A-101 |
| P1-A-103 | opencode/packages/protocol/src/groups/integration.ts | NE | register_no_action | res59#P1-A-103 |
| P1-A-104 | opencode/packages/protocol/src/groups/location.ts | NE | register_no_action | res59#P1-A-104 |
| P1-A-108 | opencode/packages/protocol/src/groups/project-copy.ts | NE | register_no_action | res59#P1-A-108 |
| P1-A-110 | opencode/packages/protocol/src/groups/pty.ts | NE | register_no_action | res59#P1-A-110 |
| P1-A-112 | opencode/packages/protocol/src/groups/reference.ts | NE | register_no_action | res59#P1-A-112 |
| P1-A-114 | opencode/packages/protocol/src/groups/skill.ts | NE | register_no_action | res59#P1-A-114 |
| P1-A-068 | opencode/packages/codemode | BI | register_no_action | res59#P1-A-068；code-mode.ts:4 import → 不可删源码 |

小计：**BI 4 / NE 16 / BL 33 = 53**；`register_no_action` 53 / `needs_human` 0 / `void` 0（范围内）。

---

## 三、5 项人类选择题（H1–H5；本叶不裁决）

> 每项机器面判定已完成（在盘/挂载 0/通道 0）；待决的是**授权与取舍**。**建议 ≠ 裁决**。

**执行结果（2026-11-17）：H1–H5 已删除**（下表为裁决前材料，保留原文）

| # | ID | 删除对象（逐文件列名） | 状态 | 快照 | 删除时间 |
|---|---|---|---|---|---|
| H1 | `P1-A-020` | `opencode/dist_backup_20260925/edit.ts.debugstub.bak`（+ 空目录） | **已删除** | `deletions_20261116/snapshots/opencode/...` | 2026-11-17T09:10:45+08:00 |
| H2 | `P1-B-086` | `…/pages/home/Messages/PermissionModeDisplay.tsx` | **已删除** | `snapshots/cherry-studio-v1.9/src/renderer/src/pages/home/Messages/…` | 2026-11-17 |
| H3 | `P1-B-089` | `…/components/Eureka/EurekaQuickStartButton.tsx` | **已删除** | `snapshots/cherry-studio-v1.9/src/renderer/src/components/Eureka/…` | 2026-11-17 |
| H4 | `P1-B-098` | `…/pages/home/components/UpdateAppButton.tsx` | **已删除** | `snapshots/cherry-studio-v1.9/src/renderer/src/pages/home/components/…` | 2026-11-17 |
| H5 | `P1-B-091` | `…/main/services/CodeToolsService.ts` + `__tests__/CodeToolsService.test.ts` | **已删除** | `snapshots/cherry-studio-v1.9/src/main/services/…` | 2026-11-17 |

> H5 说明：本项删除**等价于**原选项 D「解 `run()` 红线后彻底删除」——由人类 2026-11-16 裁决直接解除，不再走「先解红线→再删」两段。裁决前建议（B 接受残余）**未被采纳**，保留作历史。

| # | ID | 对象 | 选项（2–4） | 影响面 | 回退 | 默认建议（供参考） |
|---|---|---|---|---|---|---|
| H1 | `P1-A-020` | `opencode/dist_backup_20260925/` | ①保留 ②授权删除 | `opencode/**` + §4.2 红线；删除需 G-f31-1 快照 + §4.2 授权；跨支线无直接写面 | 不做清理=保留；失败由快照恢复 | **①保留**（零写面） |
| H2 | `P1-B-086` | `PermissionModeDisplay.tsx` | ①保留 ②授权删除 | cherry 未列名单文件；f30/f26/f25 协调；typecheck 回归 | 保留现状；快照恢复 | **①保留**（死挂载 0，性价比低） |
| H3 | `P1-B-089` | `EurekaQuickStartButton.tsx` | ①保留 ②授权删除 | cherry 未列名单文件；f25（TabContainer:367 挂点）/f26 | 保留现状；快照恢复 | **①保留** |
| H4 | `P1-B-098` | `UpdateAppButton.tsx` | ①保留 ②授权删除 | cherry 未列名单文件；f30 协调 | 保留现状；快照恢复 | **①保留** |
| H5 | `P1-B-091` | `CodeToolsService.ts` claude 残余 | A 继续退役 / B 接受残余 / C 分阶段 / D 解红线彻底删 | IPC/preload/main 引用已 0/0/0；`run()` L950 永久红线；A/D 需解红线 + 逐文件授权 | 选 B = 保留现状 | **B 接受残余**（上游 SD-2 推荐，非已裁） |

- **H5 选项口径**（`second_decision_f31_rem.md §三/§四`）：A 触红线段；B 零写面；C 先清 R5–R7 死映射（仍需逐文件授权）；D 推翻既有最高优先级裁决、不可逆性最高。
- 逐项 4 字段（label / impact / preconditions / risk）完整版见 `matrix.json#items`（`class` 保留原值 `needs_human`；`disposition` 已改 `deleted`；`prior_disposition` / `prior_authorization_class` 留痕）。

---

## 四、`P1-B-082` void 归因（3 选项；记录项，非裁决）

| 项 | 值 |
|---|---|
| 对象 | `cherry-studio-v1.9/src/renderer/src/pages/settings/SkillsSettings/` |
| 现盘 | **不存在**（`res59.json#missing`；`on_disk=false`） |
| 时间线 | 2026-11-08 W3-G = 在盘（空壳，0 文件）；2026-11-10 起不在盘；**无删除留痕** |

| 选项 | 内容 | 后果 | 前置 |
|---|---|---|---|
| **V-1 记 void** | 对象已不在盘，无剩余技术含义 | 计数保持 53+5+1；标注「归因未留痕」 | 主线程确认 |
| **V-2 记已消解** | 视同他批删除已发生 | **须指出消解批与证据**；无留痕则不得写成「已消解」（防假消解） | 消解批 + 证据 |
| **V-3 继续挂起** | 保持待归因 | CP6 材料保留 1 项开放记录；不影响 53/5 处置 | 主线程确认 |

> **默认建议**：**V-1**（诚实记 void，不冒充已消解）。**建议 ≠ 裁决**。

**裁决与执行（2026-11-16 D9 / 2026-11-17 执行）：`resolved_deleted_unattributed` = 已删干净（归因未留痕）**

| 项 | 值 |
|---|---|
| 追溯命令 | `git rev-parse --verify HEAD`、`git ls-files <path>`、`git cat-file -e HEAD:<path>`、`git status --porcelain -- <path>`、`git log --all [--diff-filter=D] -- <path>`（cwd = `cherry-studio-v1.9`；根仓无 commit） |
| 追溯发现 | 对象在 **HEAD `da22fb7973`（v1.9.13）** 中受跟踪（blob 存在）；工作区显示**未提交删除**（` D` 状态）；`--diff-filter=D` 唯一命中 `53a3577389`（上游 renderer flatten 提交，与 HEAD 互不为祖先 → 不是本次工作区删除的来源） |
| 归因 | **无批次归属**：工作区相对 v1.9.13 有 **153 条未提交删除**，无提交/文档/账本把这两个文件归到某一批 |
| 结论 | `resolved_deleted_unattributed`：**对象已不在盘；追溯无批次归属记录；按人类裁决记已删干净（归因未留痕）** |
| 未采纳 | V-2「记已消解」——要求指出消解批与证据；本追溯未找到批次 → 不得写成「已消解」 |
| 证据 | `test_reports/f31/deletions_20261116/d9_trace.json` + `d9_trace_raw.txt` |

---

## 五、授权矩阵（三类 + void，合计 59）

| 类 | 计数 | 逐项 ID / 路径 |
|---|---|---|
| **① 可立即执行（无需人类）** | **0** | 无——59 项无一满足「明确 + 低风险 + 有授权 + 非破坏性」 |
| **② 需逐文件授权（cherry 未列名）** | **3** | `P1-B-086` `…/pages/home/Messages/PermissionModeDisplay.tsx`；`P1-B-089` `…/components/Eureka/EurekaQuickStartButton.tsx`；`P1-B-098` `…/pages/home/components/UpdateAppButton.tsx` |
| **③ 永久禁触（`opencode/**` / `run()` L950）** | **55** | `opencode/**` = 53 静态项 + `P1-A-020`（54）；`CodeToolsService.ts` `run()` L950 = `P1-B-091`（1） |
| — void（无对象可执行） | 1 | `P1-B-082`（不在盘） |

> 判据：②=处置需在 `cherry-studio-v1.9/**` 内写**未列入 `cherry-write-surface.md`** 的文件；③=处置落在 §4.2 核基线或 `run()` 永久红线内，须人类先解红线。**本矩阵不构成任何写授权。**

**执行后授权矩阵（2026-11-17，53 + 5 + 1 = 59）**

| 类 | 计数 | 逐项 ID |
|---|---|---|
| **① 已聚合接受、保留无动作** | **53** | 全部 `candidate_static`（`opencode/**` 域外文档/演示/非活跃包 + BI 4 / NE 16 / BL 33） |
| **② 人类授权删除，已执行** | **5** | `P1-A-020`（H1）· `P1-B-086`（H2）· `P1-B-089`（H3）· `P1-B-098`（H4）· `P1-B-091`（H5，含其专属测试） |
| **③ 已归因记录（无对象可执行）** | **1** | `P1-B-082` → `resolved_deleted_unattributed` |
| **④ 仍未闭合（非 59 项）** | — | CP6 live 门（batch2 运行期冒烟）；`AGENTS §4.2.1` 条款追认（H5 解红线留痕） |

> 原矩阵（`可立即执行 0 / 需逐文件授权 3 / 永久禁触 55 / void 1`）为 D8/D9 裁决前口径，保留作历史；`matrix.json` 中 `prior_counts` / `prior_authorization_counts` 亦留原值。

---

## 六、无写入取证

> 〔范围限定〕本节为 **2026-11-16 决策叶**的取证（53 项 `candidate_static` 无写入）；**2026-11-17 删除批**的取证见 `test_reports/f31/deletions_20261116/**`（snapshot manifest / 删除后 Test-Path / 残留引用 / typecheck / 批次 GREEN+RED）。

### 6.1 方法

- 对象集 = 53 `candidate_static`；**文件对象**比 `sha256 + size + mtime_ns`，**目录对象**比递归 `(relpath|size|mtime_ns)` 指纹；另比 `git status --porcelain` 摘要（root 与 `opencode/` 两处）。
- T0 = `test_reports/f31/cp6_closeout_20261116/snapshot_t0.json`（批开始，2026-11-16）；T1 = `snapshot_t1.json`（批末，由核验器生成）。

### 6.2 结果

| 项 | 值 |
|---|---|
| 对象数 | 53 |
| changed | **0** |
| git 摘要（root / opencode） | **T0 == T1** |
| `opencode/**` 写操作 | **0** |
| 结论 | **PASS**（`no_write_verify.json#conclusion`） |

### 6.3 计数三源

| 源 | 计数 |
|---|---|
| `res59.json` | 59 = static 53 + human 5 + void 1；核侧 54 + 渲染侧 5 |
| `candidates.json` | 53（needs_human 0 / invalid 0） |
| `f31_rem_brief.md` | §3.1 43 + §3.2 11 = 54 核侧；§3.3 5 渲染侧 |
| `matrix.json` | 53 + 5 + 1 = 59 |

> 3 处口径/路径差异（D1 证据路径简写 / D2「58」≠ static / D3 行数末行口径）**已在前批登记、不改数**（承 `cp6_static_20261110`、`f31_closeout`）。

---

## 七、batch2 live 冒烟（不属 59；单列 CP6 live 门）

| 项 | 值 |
|---|---|
| 内容 | 2026-11-09 batch2：注销 IPC / 收窄 preload / 删 store reducer / migrate no-op |
| 机器面 | 仅 `typecheck:web` + `typecheck:node` exit 0 |
| 运行期冒烟 | **未执行 / 待 CP6 live 门** |
| 归属 | **不冲抵 59 项任何一条**；建议 CP6 主线程在 live 批次单列（应用启动/初始化不回归） |

---

## 八、未闭合与三值

| # | 未闭合项 | 性质 | 入口 |
|---|---|---|---|
| U1 | 53 项 **已聚合接受（D7=A）**；D8/D9 仍待裁 | 部分裁决 | 本包 §2.1 |
| U2 | ~~H1–H5 五项未裁（本批不处置）~~ → **已裁决并执行：H1–H5 已删除（2026-11-17）** | 已闭合（删除动作） | §三「执行结果」 |
| U3 | ~~`P1-B-082` 归因未留痕~~ → **已追认为 `resolved_deleted_unattributed`（已删干净（归因未留痕））** | 已闭合（记录项） | §四「裁决与执行」 |
| U6 | `AGENTS §4.2 / §4.2.1 禁止项-1`（`run()` L950 永久禁止）因 H5 删除而失效，条款未修订 | **待人类追认**（本叶无 rules 写面） | 本包头部追认项；`deletions_20261116/apply_h1h5.py` |
| U7 | 2 条**前置 stale 测试失败**（与本次删除无关，控制实验已证） | 测试缺陷（D-T5），另批 | `deletions_20261116/runs/{affected_tests_r2,control_restored}/**` |
| U4 | batch2 运行期冒烟未做 | **非 59**，CP6 live 门 | §七 |
| U5 | 跨支线协调（f30/f26/f25）未发起 | 执行前置 | 选②/③类时另批 |

| 对象 | 三值 |
|---|---|
| **本叶交付（执行级）** | **完成** |
| **CP6** | **未闭合** |
| **f31** | **未闭合**（审计闭合 C-f31-1~8 ≠ f31 全闭合） |

---

## 九、证据与复算

```powershell
python test_reports\_harness\test_entry_adapter.py --script test_reports\f31\cp6_closeout_20261116\verify_decision_package.py --script-arg=--green --case-timeout-s 120 --whole-timeout-s 300 --stall-s 30 --evidence-dir test_reports\f31\cp6_closeout_20261116\runs\green
python test_reports\_harness\test_entry_adapter.py --script test_reports\f31\cp6_closeout_20261116\verify_decision_package.py --script-arg=--red --case-timeout-s 120 --whole-timeout-s 300 --stall-s 30 --evidence-dir test_reports\f31\cp6_closeout_20261116\runs\red
```

| 内容 | 路径 |
|---|---|
| 决策包（本件） | `test_reports/f31/cp6_closeout_20261116/DECISION_PACKAGE.md` |
| 61→59 项矩阵（`id/path/class/disposition/options/impact/fallback/evidence`） | `matrix.json` |
| 无写入取证（T0/T1 + git + 结论） | `no_write_verify.json` + `snapshot_t0.json` / `snapshot_t1.json` |
| 生成器 / 核验器 | `build_package.py` / `apply_d7.py`（D7=A 状态写入）/ `verify_decision_package.py` |
| 上游证据 | `cp6_residual_20261112/{REPORT.md,res59.json}`；`s5_global_20261113/f31_cp6_static_candidates/{candidates.json,REPORT.md}`；`s5_parallel_20261113/f31_closeout/{disposition.json,counts_check.json,human_items.md}` |
| 台账 | `.trae/specs/f31-architecture-audit/note.md §⑮` + `tasks.md §六`（append） |

> **time_wall**：单步 ≤30s / 单案 ≤120s / 整轮 ≤300s / stall 30s；资源门 avail ≥6144MB、本进程 RSS <1GB；异常 finally 清理；超墙 = P0 停手上报。
> **器械自检**：GREEN/RED 均真实 spawn（`cmd.json` 有 argv、`stdout.log` 有 `CHECK n ... PASS` / `RED_CAPTURED`）；`orphans=[]`；无可见窗（适配器默认 `CREATE_NO_WINDOW`）。
> **不宣称**：f31 / CP6 / P1 67 整体闭合；**已修对象实体 = 0**；**accept ≠ closed**。
