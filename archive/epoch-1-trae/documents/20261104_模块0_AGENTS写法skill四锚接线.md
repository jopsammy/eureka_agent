---
timestamp: "2026-11-04 21:10:00"
issue_id: "模块0-20261104-02"
status: "已完成"
related_files:
  - "d:/eureka_agent/.trae/documents/20261104_模块0_AGENTS写法skill四锚接线.md"
  - "d:/eureka_agent/.opencode/rules/rules-6.md"
  - "d:/eureka_agent/.opencode/skills/s0301-generating-agent-rules/SKILL.md"
affected_modules: ["模块0"]
---

# 20261104 模块0 AGENTS 写法 skill 四锚接线（eureka_agent 开发侧）

> **范围声明**：本变更只改 `d:\eureka_agent` 的**开发侧**（`.opencode/`）。不改 `.trae/rules/` 规则本体、不改 `.eureka/` 产品侧（由产品侧变更档承载）、不改 `public/`、不改 cherry/opencode 源码。不 git、不启 dev、不跑 GN-004。

## 四位置总表（本次全量修复的落点）

| # | 位置 | 侧 | 变更档 canonical |
|---|---|---|---|
| 1 | `D:\eureka_agent\.opencode` | 开发侧 | 本仓 `.trae/documents/` |
| 2 | `D:\eureka_agent\.eureka` | 产品侧 | `.eureka/documents/` |
| 3 | `D:\机械化内存整理\.opencode` | 开发侧 | 该仓 `.trae/documents/` |
| 4 | `D:\opencode与deepseek原生输出测试\.opencode` | 开发侧 | 该仓 `.trae/documents/` |

## 第一章：问题分析

### 问题现象

1. **s0301 缺四锚 / current-note 接线**：`D:\eureka_agent\.opencode\skills\s0301-generating-agent-rules\SKILL.md` 生成 AGENTS.md 模板宏时，强制部分只覆盖优先级声明 / 上下文保留 / 通用约束 / 层级专属，未强制包含「任务四锚（spec.md / topology.md / tasks.md / checklist.md）+ current-note 全局关键机制 / G2」的指针段。
2. **变更档路径存在被误改指的风险**：开发侧 canonical 是 `.trae/documents/`；若不显式写死，后续执行者可能按产品侧口径把本仓变更档误指到 `.eureka/documents/`。
3. **`.opencode/rules-6` 无防漂移注**：规则正文路径正确（`.trae/documents/`），但未声明「开发侧生效面 = `.opencode`；历史锚点 / 变更档 = `.trae`；不得改指 `.eureka/documents`（未来迁移另批）」。

### 影响范围

- 本仓开发侧 AGENTS.md 生成工艺（s0301）；
- 本仓变更追踪规则的路径防漂移口径（rules-6）；
- 不影响 `.trae/rules/` 本体、`public/`、cherry/opencode 源码。

### 根因分析

- 产品侧把「AC 变更档」从 `.anchors/documents/` 统一到 `.eureka/documents/` 时，开发侧位置（历史过渡：锚点全部在 `.trae`）若无显式防漂移声明，容易被同类口径误伤。
- s0301 未随「spec 三件套 → 任务四锚（四件套）」与「current-note 全局关键状态机制 / G2 closeout」的规则演进同步。

## 第二章：修复方案

### 方案描述

1. **s0301（本仓）**：新增「四锚 + current-note 强制接线」段，引用 `rules-5 §1.2 / §1.4` 与 `rules-0 §1`（不复制全文）；明确**开发侧变更档 = 本仓 `.trae/documents/`**，**不得改指 `.eureka/documents/`**；current-note 写明「子代理只读 / 主线程 G2 closeout / note 不替代」。
2. **rules-6（本仓）**：路径不改（继续 `.trae/documents`），仅在头部/目录段加防漂移注；明确本仓历史过渡「锚点全部在 `.trae`」。
3. 本变更档自身落在 **`.trae/documents/`**（开发侧 canonical）。

### 替代方案

- 把本仓变更档也改指 `.eureka/documents/`：否决——本仓锚点全部在 `.trae`，属历史过渡的正确指向；改指会切断开发侧过程留痕。
- 改 `.trae/rules/` 本体：否决——历史规则本体只作对照，本批只改开发侧活性面 `.opencode`。

### 风险评估

- 风险：s0301 三处镜像语义不一致。缓解：三处按同一语义段落地，各自保留基线风格（机械化基线与另两处略有差异）。
- 风险：防漂移注中出现 `.eureka/documents` 字样被误判为路径。缓解：该字样只出现在「不得改指」禁止句中，验收时按语义区分。

## 第三章：实现步骤

- [ ] 1. 写本变更档（`.trae/documents/20261104_模块0_AGENTS写法skill四锚接线.md`）。
- [ ] 2. 叶 B1：`s0301-generating-agent-rules/SKILL.md` 加四锚 + current-note G2 强制接线段与 `.trae/documents` 路径声明。
- [ ] 3. 叶 C：`.opencode/rules/rules-6.md` 头部/目录段加防漂移注（路径不改）。
- [ ] 4. 组级验收：grep 路径口径、四锚/current-note 命中、范围核查、SHA256。

## 第四章：预期效果

### 验证方式

1. `s0301` 含「任务四锚（spec.md / topology.md / tasks.md / checklist.md）」「current-note」「G2」「子代理只读」「note 不替代」。
2. `s0301` 明确 `.trae/documents` 且写明不得改指 `.eureka/documents`。
3. `.opencode/rules/rules-6.md` 路径仍为 `.trae/documents`，新增防漂移注。
4. 范围核查：本仓改动仅 `.opencode/rules/rules-6.md`、`.opencode/skills/s0301.../SKILL.md`、本变更档；无 `public/`、cherry/opencode 源码改动。

### 回滚方案

- 按本档 `related_files` 逐文件回退到改前内容（改前快照 / 文件哈希对照）。不启 git。

## 实际结果

### 已完成（2026-11-04 组级验收）

- 叶 B1 task_id（三仓 s0301 同批）：`ses_e5337593fffeaDFDXGRpbrNR9q`
- 叶 C task_id（三仓 rules-6 同批）：`ses_e53373c73ffejqibHCwkJWz562`
- `.opencode/skills/s0301-generating-agent-rules/SKILL.md`：新增「四锚与 current-note 强制接线」段（L38-45）、Closure Signal（L90）、validation 记录行（L134）；变更档路径写死本仓 `.trae/documents/`，明确不得改指 `.eureka/documents/`；本仓注脚「历史过渡：锚点全部在 .trae」。
- `.opencode/rules/rules-6.md`：L25 新增防漂移注；既有 `.trae/documents` 路径全部保留。
- grep：`.eureka/documents` 仅出现在 s0301 的「不得改指」禁止句（L44/L90）；`rules-6` 的防漂移注已按 2026-11-04 新指令删除，正文 `.trae/documents` 保留；`spec 三件套` 0 命中。
- SHA256：`rules-6.md` = `8C567179C15A161EDD79ED9E43E788B39D84F7852E1F550DDFC273462C8DB8D8`；`s0301/SKILL.md` = `ECEB29986DCCFA8FE529A42679E91E068784DE2C142E24563D5EC4DF8A186667`。
- s0401：场景归类 = 核心资产（`.opencode/rules` 活性面）+ 技能载体；结果 `ALLOWED`（人类任务书逐文件授权）；仅改列名文件。
- 未 git、未启 dev、未跑 GN-004；未改 `.trae/**` / `public/**` / `.eureka/**` / 其他 skill。

## 残余修复批（2026-11-04 人类新指令）

> 本节取代前文「新增防漂移注」相关表述：该注已按新指令删除。

### A. 去掉防漂移注
- `.opencode/rules/rules-6.md` L25 的「🧭 防漂移注（本仓）……」整段已删除；正文 `.trae/documents` 路径 8 处全部保留。
- 新 SHA256：`8C567179C15A161EDD79ED9E43E788B39D84F7852E1F550DDFC273462C8DB8D8`；grep：`防漂移注` 0 命中。

### B. 机械化 s0301 GN-004 基线对齐（跨仓，记此备查）
- `D:\机械化内存整理\...\s0301...\SKILL.md` L118 已与 eurekaagent/native 一致；本仓 s0301 未改（`ECEB2998…` 不变）。
