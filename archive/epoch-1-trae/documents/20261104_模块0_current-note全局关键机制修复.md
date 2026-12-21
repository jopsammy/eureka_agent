---
timestamp: "2026-11-04 23:55:00"
issue_id: "模块0-20261104-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/AGENTS.md"
  - "d:/eureka_agent/ANCHORSHISTORY.md"
  - "d:/eureka_agent/current-note.md"
  - "d:/opencode与deepseek原生输出测试/.eureka/specs/v4-report-scientific-review/spec.md"
  - "d:/opencode与deepseek原生输出测试/.eureka/specs/v4-report-scientific-review/tasks.md"
  - "d:/opencode与deepseek原生输出测试/.eureka/specs/v4-report-scientific-review/checklist.md"
  - "d:/opencode与deepseek原生输出测试/.eureka/specs/v4-report-scientific-review/topology.md"
  - "d:/opencode与deepseek原生输出测试/.eureka/specs/v4-report-scientific-review/note.md"
  - "d:/opencode与deepseek原生输出测试/.eureka/specs/v4-report-scientific-review/history/changes.md"
  - "d:/eureka_agent/.eureka/skills/kongming-spec-forge/references/四锚规范.md"
  - "d:/opencode与deepseek原生输出测试/.opencode/skills/kongming-spec-forge/references/四锚规范.md"
  - "d:/eureka_agent/.opencode/rules/rules-0.md"
  - "d:/eureka_agent/.opencode/rules/rules-5.md"
  - "d:/eureka_agent/.opencode/rules/rules-1.md"
  - "d:/eureka_agent/.opencode/rules/rules-7-a.md"
  - "d:/eureka_agent/.eureka/rules/rules-0.md"
  - "d:/eureka_agent/.eureka/rules/rules-5.md"
  - "d:/eureka_agent/.eureka/rules/rules-1.md"
  - "d:/eureka_agent/.eureka/rules/rules-7-a.md"
  - "d:/机械化内存整理/.opencode/rules/rules-0.md"
  - "d:/机械化内存整理/.opencode/rules/rules-5.md"
  - "d:/机械化内存整理/.opencode/rules/rules-1.md"
  - "d:/机械化内存整理/.opencode/rules/rules-7-a.md"
  - "d:/opencode与deepseek原生输出测试/.opencode/rules/rules-0.md"
  - "d:/opencode与deepseek原生输出测试/.opencode/rules/rules-5.md"
  - "d:/opencode与deepseek原生输出测试/.opencode/rules/rules-1.md"
  - "d:/opencode与deepseek原生输出测试/.opencode/rules/rules-7-a.md"
affected_modules: ["模块0"]
---

# current-note 全局关键机制修复

## 第一章：问题分析

### 问题现象

人类 2026-11-04 裁决：**current-note 是全局关键机制，必须修**。现行 `v4-report-scientific-review` 新 spec 相对旧 spec 出现以下结构性退化：

1. **写面排除**：新 spec 的 J8 写面只允许写 `.eureka/specs/<task>/`，`C0–C7` 只覆盖 5 件任务产物，**`current-note.md` 被整体排除在写面与闭合判据之外**。
2. **note 取代任务交接**：任务交接仅靠 `note.md`（其 `四锚读取` 只是任务内读记录），**没有跨任务的全局现状同步入口**。
3. **权限与钩子缺失**：子代理被禁止写 `current-note`，但主线程在任务 closeout（人类 `[V]` / 交付后）**没有显式更新 `current-note` 七字段的钩子任务**。
4. **旧 spec 有硬钩子**：旧 spec 在 `checklist.md` / `tasks.md` 中有 current-note 更新义务，新 spec 未继承。

后果：任务产物即使全部闭合，`current-note` 仍是旧断面 → 下一断面读到的全局现状是陈旧/错误的，形成「任务闭合但全局未闭合」的假闭合。

### 影响范围

- 所有新产出的任务 spec（当前直接受影响：`v4-report-scientific-review`）。
- 模板与规则：`kongming-spec-forge` 四锚规范、四仓 rules（`rules-0` / `rules-5` / `rules-1` / `rules-7-a`）。
- 全局现状锚点：`AGENTS.md`、`ANCHORHISTORY.md`、`current-note.md`。

### 根因分析

current-note 被误当作「普通例外 / 可选留痕」，而它实际是**跨任务全局现状的唯一权威源**。任务四锚 + note 的职责边界（本任务闭合）与 current-note 的职责边界（跨任务全局现状）未被显式区分，导致新 spec 在收紧写面时把 current-note 一并排除。

## 第二章：修复方案

### 唯一规范口径（本次修复的裁定依据）

**current-note 是全局关键状态机制，不是普通例外：**

- 任务四锚（`spec.md` / `topology.md` / `tasks.md` / `checklist.md`）+ `note` 管**本任务闭合**；`current-note.md` 管**跨任务全局现状**。
- **子代理只读 current-note，不写**；**主线程**在任务 closeout（人类 `[V]` / 交付后）更新其七字段。
- `note` 是任务交接，**不得替代 current-note**；note 里的 `四锚读取` 只是读记录，不是全局同步。
- 每个任务 spec 必须有 **G2 全局锚点同步**（主线程 closeout gate）：`tasks.md` 有主线程任务，`checklist.md` 有 G2，`topology.md` 有对应节点/写面；未过 G2 不得宣称**全局闭合**。
- 若任务确实不涉及全局现状，`checklist.md` 必须写 `G2=N/A + 理由`，不得静默省略。
- G2 不计入任务自身 `C0–C7`（任务产物闭合），但它是**全局闭合前置**；`C0–C7` 通过 + G2 通过 = 全局闭合。

### 三叶写面（互斥，并行）

| 叶 | 写面 | 内容 |
|---|---|---|
| **Leaf A** | `d:/opencode与deepseek原生输出测试/.eureka/specs/v4-report-scientific-review/` | 修 `spec.md`（§6 G2 段 / §7 J8 例外 / §12 写面分工）、`tasks.md`（T5.1）、`checklist.md`（G2/CP7/C↔N）、`topology.md`（N15）、`note.md`、`history/changes.md` |
| **Leaf B** | 两处 `kongming-spec-forge/references/四锚规范.md` | 加 G2 强制段（两处语义一致、保留各自基线风格） |
| **Leaf C** | 四仓 `rules-0/5/1/7-a` | current-note 提升为全局关键状态机制 + G2 + 子代理只读/主线程写 + note 不替代 |

### 替代方案

- **仅修 v4 spec**：否决。模板与规则不修，后续新 spec 会复发。
- **仅修模板**：否决。现有 v4 spec 仍带缺陷，且规则加载面未接线。
- **把 G2 并入 C0–C7**：否决。C0–C7 是任务产物闭合，G2 是跨任务全局闭合前置，口径不同，混并会污染任务判据。

### 风险评估

- 风险：规则文件跨四仓改动可能引入不一致。缓解：验收阶段逐仓 grep 四项关键词（全局关键状态机制 / G2 / 子代理只读 / note 不替代）。
- 风险：v4 spec 已是 T1 警示放行基線，改动后旧审查结论失效。缓解：在 `history/changes.md` 标注 **T1 需 delta re-review**，不改 v4 产物（`runs/`/`prereg/`/`cpip_v4/`/`public/`）。

## 第三章：实现步骤

- [x] 1. 写本变更档（s302）。
- [x] 2. s0401 判定：`AGENTS.md` = 核心资产 + 人类显式处理 → ALLOWED；`current-note.md` / `.trae/documents/` = 工程交接锚点 → 格式校验后 ALLOWED；`.eureka/specs/` 任务目录 = 规划态 J8 允许；rules/skill = 人类显式授权的规则接线。
- [x] 3. Leaf A 修 v4 spec 六文件（T5.1/G2/CP7/N15/J8 例外/§12）。
- [x] 4. Leaf B 修两处四锚规范（G2 强制段）。
- [x] 5. Leaf C 修四仓 rules（rules-0/5/1/7-a）。
- [x] 6. Group lead 补 `AGENTS.md` v45 段、`ANCHORSHISTORY.md §二` v45 条目、`current-note.md` v45 块。
- [x] 7. 验收（见第五章）。

## 第四章：预期效果

### 验证方式

1. v4 spec 含 T5.1 / G2 / CP7 / N15 / J8 例外 / §12；tasks/checklist/topology/note 口径一致。
2. 两处模板含 G2 强制段，语义一致。
3. 四仓 rules 均含「全局关键状态机制 / G2 / 子代理只读 / note 不替代」；全仓 grep `current-note` 无 note 取代 current-note 的正向表述。
4. `AGENTS.md` / `ANCHORHISTORY.md` / `current-note.md` 已补。
5. 不启 dev、不 git、不改 public/cherry/opencode 源码、不跑 GN-004；标注 v4 spec T1 需 delta re-review。

### 回滚方案

- 改动前保留各文件原文（git 非必需；本仓当前 main 无 commit，按文件级人工回滚）。
- 回滚顺序：rules → 模板 → v4 spec → 全局锚点。
- 本档不删除任何既有结论，仅追加与就地补齐。

## 第五章：实际结果（验收）

### 三叶交付

| 叶 | actual_agent_id | 交付 |
|---|---|---|
| Leaf A（v4 spec） | `ses_e58bf74daffetd1Sj7bJRmId2R` | spec §6 G2 / §7 J8 例外 / §12 写面；tasks T5.1（17 任务）；checklist G2/CP7/C↔N；topology N15；note §12；changes delta re-review |
| Leaf B（模板） | `ses_e58bf643cffefjG7NFKdbotd2V` | 两处 `四锚规范.md` 新增「七点五、全局锚点同步（G2，强制）」，字节级一致 `c2b6a22e…` |
| Leaf C（四仓 rules） | `ses_e58bf4f03ffesCCMK8O4kjtFgJ` | 16 文件接线（rules-0/5/1/7-a × 四仓）；四关键词全覆盖 |

### 机械验收（主线程）

- 42/42 项 PASS：v4 spec 的 T5.1/G2/CP7/N15/J8 例外/§12、两模板 G2 强制段、四仓 16 文件四项关键词、AGENTS/ANCHORHISTORY/current-note 补充、全仓 negative grep（无 note 取代 current-note 的正向表述）均为 0 命中。
- 整合修正：R2 `rules-5.md` 新增 §1.4 编号乱序已修（1.2→1.3→1.4），最终 SHA256 `067944975…`。

### 边界

- 未启 dev、未执行 git、未改 `public/` / `cherry-studio-v1.9/` / `opencode/` 源码、未跑 GN-004。
- v4 spec 的旧 T1 警示放行结论**不自动继承**，需 delta re-review（已在 `history/changes.md` 标注）。

### 残余 / 未闭合

- v4 spec T1 delta re-review 未执行（按人类指令本轮不跑 GN-004）。
- T5.1/G2/N15 在 v4 spec 中状态为「未闭合（待执行）」——本次只完成规划文档与接线，尚未产生 `current-note.md` 更新段（该段只在 v4 任务真正 closeout 时由主线程写）。

## 附：s0401 安全写入判定记录

- **验证对象**：`s0401-safe-file-writing`
- **验证时间**：2026-11-04 23:56:00
- **frontmatter 合规**：通过（timestamp / issue_id / status / related_files / affected_modules 齐备）
- **description 触发命中**：命中「全局 `AGENTS.md` / `.trae/documents/` / `current-note.md` / 规则接线」高危防火墙语义
- **首步独立执行**：可（直接判定场景归类并放行/拦截）
- **场景归类判定**：
  - `AGENTS.md` = 核心资产 → 人类 2026-11-04 显式裁决本任务并授权 group lead 补 v45 段 → **ALLOWED**（同 v45 既往条目口径：核心资产 + 人类显式处理）
  - `ANCHORHISTORY.md` / `current-note.md` / `.trae/documents/**` = 工程交接锚点 → 格式校验（命名 `YYYYMMDD_模块N_变更简述.md`、frontmatter、四章齐备）→ **ALLOWED**
  - `.eureka/specs/v4-report-scientific-review/**` = 任务规划目录（J8 规划态允许写面）→ **ALLOWED**（仅该目录，不触 `runs/`/`prereg/`/`cpip_v4/`/`public/`）
  - 四仓 rules + 两处 skill references = 人类显式裁决的规则/模板接线 → **ALLOWED**（仅列名文件，不泛化）
  - 免检通行区不涉及（无 `modules/`/`tests/`/`global_mock/` 日常开发误触发）
- **闸门结果核对**：`ALLOWED`（全部写入目标均落在人类显式授权范围内；`public/`、`cherry-studio-v1.9/`、`opencode/` 源码不在写面）
- **是否误触发**：否
- **总体结论**：已闭合
- **证据与备注**：本档即留痕；回滚 = 各文件按改前原文文件级回退；未闭合项 = v4 spec T1 需 delta re-review（旧审查结论不自动继承）。

## 附：三叶 task_id 台账

| 叶 | subagent_type | actual_agent_id | 状态 |
|---|---|---|---|
| Leaf A（v4 spec） | general | `ses_e58bf74daffetd1Sj7bJRmId2R` | 已完成 |
| Leaf B（模板） | general | `ses_e58bf643cffefjG7NFKdbotd2V` | 已完成 |
| Leaf C（四仓 rules） | general | `ses_e58bf4f03ffesCCMK8O4kjtFgJ` | 已完成 |

## 附：改动文件 SHA256（叶回报，主线程验收用）

- Leaf A：spec `60775A9E…` / tasks `E72C162A…` / checklist `1FAB0A7C…` / topology `4A14A5AC…` / note `BD177273…` / changes `2E66C810…`
- Leaf B：两处 `四锚规范.md` 均为 `c2b6a22ea144a88f75ae361bc5b7678ce6020619318ddf51d0aa688aa10488cd`
- Leaf C：16 文件 SHA256 见叶回报（R1/R4 同字节；R2 额外就地升级「例外」表述）。**主线程整合修正**：R2 `rules-5.md` 新增 §1.4 原插在 §1.2/§1.3 之间导致编号乱序，已移至 §1.3 之后（现为 1.2→1.3→1.4），最终 SHA256 = `06794497515a7876f9db7c15d826b035a13c00d42c7076e0df931f3b4d139d72`。
