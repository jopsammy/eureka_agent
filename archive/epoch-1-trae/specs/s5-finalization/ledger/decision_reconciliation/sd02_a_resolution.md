# SD-02-A · f26 共享核二次裁决 A 落账档（裁决 / 影响 / 验收 / 残余）

> **角色**：SD-02-A（f26 共享核二次裁决落账叶）。
> **日期**：2026-11-08。
> **性质**：**落账档**——把人类对 `second_decision/SD-02_f26_shared_kernel.md` 的二次裁决写回 f26 材料；**不是裁决卷、不是闭合声明、不是签收**。
> **四锚已读（重入闸门）**：2026-11-08 逐份读原文——`f26-mode-switch-system/spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`；另读 `ledger/w5_c5_live_brief.md` / `ledger/w4m1c_c5_brief.md`、`second_decision/SD-02_f26_shared_kernel.md`、`DECISION_ALIGNMENT.md`。
> **task_id**：由**拉起方**从 task 工具结果捕获并回填（本叶不自证、不猜写）；登记位置 = `task_id_ledger.md` / 本档 §六。
> **写面边界（严格遵守）**：未写 `current-note.md`（G2/Homura）、未改 `DECISION_SHEET.md`、未改产品码、未改 `public/`、未跑 live / 未起 dev、未重启共享核/桥。

---

## 一、裁决（原文口径）

> **人类 2026-11-08 二次裁决 = A（功能关闭即可）**。
>
> **收窄后语义 = 行为 / 直投关闭；核内部配置残余接受。**

具体：保留共享核 4096 的 eureka 全局配置（`agent.eureka` + 三族 Geass/Homura/GN-004 + prompts + eureka permission 面）；「关 = 关 Madoka」的正式判据止于**用户可感知面 / 执行面（可达性）**：

- eureka 路由被拒（`#/agents` → `#/`）；
- 主进程直投被拒（`MadokaInactiveError{capability=eureka-agent-routing, code=madoka_inactive}`）；
- UI 特有面全 0（modeTool / instanceBadge / spawn / cluster-tree / ide-panel / width-stage / plan-entry / align-entry / agentRow / agentSidePanel；`[data-u6-global-mount=off]`）；
- 事件轨迹无 eureka；
- 普通 chat 仍可用。

共享核 `/config` 内部配置残留 = **人类显式接受的架构残余**，不改共享核（单方剥离违反 §4.15，且可能破坏他路 attach 实例）。

---

## 二、影响（改了什么 / 没改什么）

### 2.1 已写文件（全部为材料/锚点口径，无产品行为变化）

| # | 文件 | 改动 |
|---:|---|---|
| 1 | `second_decision/SD-02_f26_shared_kernel.md` | **卷头追加**人类裁决 2026-11-08 = A；收窄后语义 = 行为/直投关闭、核内部配置残余接受；正文选项/推荐/风险原文保真。 |
| 2 | `f26-mode-switch-system/ledger/w5_c5_live_brief.md` | 头部追加裁决回写；9 项 **BLOCKED → `ACCEPTED-RESIDUAL（人类 A）`**（§〇 / §三 / §五 R1 / §七）；注明**不宣称核内部彻底关闭**；原始矩阵证据保持 BLOCKED（证据不可改）。 |
| 3 | `f26-mode-switch-system/note.md` | append **§三十三**：C5 产品语义 = 行为/直投关闭；共享核 `/config` 残留 = 人类接受架构残余；C5 不因此自动闭合。 |
| 4 | `f26-mode-switch-system/tasks.md` | append **§二十三**：同上落账 + SD-02-A 台账行。 |
| 5 | `f26-mode-switch-system/checklist.md` | append **§二十九**：裁决后口径证据面（4 行三值表）。 |
| 6 | `DECISION_ALIGNMENT.md` | **§六**追加二次裁决已裁段；**§九**追加第 14 条口径变更。 |
| 7 | `second_decision/00_README_zero_R.md` | 顶部追加现行状态「**SD-1 / SD-02 已裁**」；原文 `R=0` 结论保留为历史时点记录。 |
| 8 | `sd02_a_resolution.md` | 本档（裁决 / 影响 / 验收 / 残余）。 |

### 2.2 明确未改

- `current-note.md`（G2 归主线程 / Homura，本叶只读不写）；
- 用户 `DECISION_SHEET.md`；
- 任何产品代码（cherry / opencode / modules）与 `public/`；
- `spec.md` / `topology.md`（本次指令的 append 列表只含 note/tasks/checklist；如需同步由对应 owner 按 rules-5 执行）；
- `test_reports/f26/w5_c5/matrix.*` 等机器证据（原始测量保持 BLOCKED，仅状态口径回写）；
- 共享核 4096 / 共享桥 8770 / 人类 Cherry 23333（未重启、未替换）。

---

## 三、9 项状态回写（逐项）

| # | id | 原状态（测量时点） | 裁决后状态 |
|---:|---|---|---|
| 3 | `kernel-agent-config` | BLOCKED（共享核跨实例） | **`ACCEPTED-RESIDUAL（人类 A）`** |
| 5 | `geass-registration` | BLOCKED（共享核跨实例） | **`ACCEPTED-RESIDUAL（人类 A）`** |
| 6 | `homura-registration` | BLOCKED（共享核跨实例） | **`ACCEPTED-RESIDUAL（人类 A）`** |
| 7 | `gn004-registration` | BLOCKED（共享核跨实例） | **`ACCEPTED-RESIDUAL（人类 A）`** |
| 8 | `madoka-permission-compile` | BLOCKED（共享核跨实例） | **`ACCEPTED-RESIDUAL（人类 A）`** |
| 17 | `eureka-system-prompt` | BLOCKED（共享核跨实例） | **`ACCEPTED-RESIDUAL（人类 A）`** |
| 18 | `homura-prompt` | BLOCKED（共享核跨实例） | **`ACCEPTED-RESIDUAL（人类 A）`** |
| 19 | `gn004-prompt` | BLOCKED（共享核跨实例） | **`ACCEPTED-RESIDUAL（人类 A）`** |
| 20 | `geass-prompt` | BLOCKED（共享核跨实例） | **`ACCEPTED-RESIDUAL（人类 A）`** |

> 口径：BLOCKED 的含义原为「该判据在共享核上无法单方满足」，**不是「功能没关」**；裁决 A 后登记为「残留在共享核内部配置面，已由可达性门控关闭；人类接受为架构残余」。

---

## 四、验收（本落账叶）

| 验收项 | 判据 | 状态 |
|---|---|---|
| SD-02 卷头含裁决 A + 收窄语义 | 文本存在且与人类裁决逐字一致 | **通过（文本）** |
| brief 9 项改为 ACCEPTED-RESIDUAL | grep `#3/5/6/7/8/17/18/19/20` 相关行；含「不宣称核内部彻底关闭」 | **通过（文本）** |
| note/tasks/checklist append | 新段存在（§三十三 / §二十三 / §二十九） | **通过（文本）** |
| DECISION_ALIGNMENT §六/§九 | 二次裁决段 + 第 14 条存在 | **通过（文本）** |
| 00_README 现状态 | 顶部含「SD-1 / SD-02 已裁」 | **通过（文本）** |
| 未越界写 | `git status`/文件清单核对：无 current-note / DECISION_SHEET / 产品码 / public 改动 | **通过（见 §六）** |
| 不宣称闭合 | 各档均含非声明；C5/f26 仍开 | **通过** |

> 本档为**文本落账**，不构成任何机器测试 PASS；原始 live 证据引用 W5-C5（F40 适配器，`test_reports/f26/w5_c5/**`），本叶未复跑。

---

## 五、残余（显式三值）

| # | 残余 | 三值 |
|---:|---|---|
| R1 | 共享核 `/config` 的 eureka 配置残留（`#3/5/6/7/8/17/18/19/20`） | **`ACCEPTED-RESIDUAL（人类 A）`**——人类接受为架构残余；**不宣称核内部彻底关闭** |
| R2 | **C5 / f26 / 坐签①** | **未闭合 / 未签收**——裁决只收窄语义边界，不自动闭合；f26 整体仍需 C3 / C9 / 契约 / 签收等门项 |
| R3 | `spec.md` / `topology.md` 未同步本次裁决 | **未改（本叶写面外）**——如需同步由对应 owner 按 rules-5 执行 |
| R4 | 原始测量证据仍显示 BLOCKED | **有意保真**——证据不可改写；状态口径回写为 ACCEPTED-RESIDUAL |
| R5 | `current-note.md` 未更新 | **未写（G2/Homura）**——主线程 closeout 时对齐；未过 G2 不得宣称全局闭合 |

---

## 六、task_id 与落点

- **subagent_type**：`general`（落账叶；由主线程拉起）。
- **actual_agent_id**：**由拉起方从 task 工具结果捕获并逐字回填**（本叶不自证；缺失时由拉起方写 `当前不可判定`）。
- **第二落点**：本档 + `f26-mode-switch-system/ledger/w5_c5_live_brief.md` + `DECISION_ALIGNMENT.md`。
- **状态**：`已落账 / C5 未闭合`。

---

## 七、不宣称

- 本档**不宣称** C5 / f26 / C1–C9 / 坐签① 闭合，**不宣称**任何产品 PASS。
- **接受 ≠ 闭合；暂缓 ≠ 拒绝；条件通过 ≠ 终态。**
- A 裁决的含义 = 可达面零残留 + 核内部面登记为人类接受残余；**不得**据此宣称「核内部彻底关闭」。
