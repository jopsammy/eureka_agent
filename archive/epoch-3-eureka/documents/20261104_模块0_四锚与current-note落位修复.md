---
timestamp: "2026-11-04 21:00:00"
issue_id: "模块0-20261104-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/.eureka/documents/20261104_模块0_四锚与current-note落位修复.md"
  - "d:/eureka_agent/.eureka/rules/rules-6.md"
  - "d:/eureka_agent/.eureka/rules/rules-0.md"
  - "d:/eureka_agent/.eureka/rules/rules-5.md"
  - "d:/eureka_agent/.eureka/README.md"
  - "d:/eureka_agent/.eureka/.anchors/README.md"
  - "d:/eureka_agent/.eureka/skills/G2-homura-agentsmd-forge/SKILL.md"
  - "d:/eureka_agent/.eureka/skills/G2-homura-agentsmd-forge/references/自我认知生成规范.md"
  - "d:/eureka_agent/.eureka/skills/G2-homura-agentsmd-forge/references/模板宏骨架卡.md"
  - "d:/eureka_agent/.eureka/skills/G2-homura-agentsmd-forge/references/稽核口径.md"
  - "d:/eureka_agent/.eureka/skills/G2-homura-agentsmd-forge/references/三查清单.md"
  - "d:/eureka_agent/.eureka/skills/G1-geass-contract-forge/references/变更适配卡.md"
  - "d:/eureka_agent/.eureka/skills/S7-adapting-contract-changes/SKILL.md"
  - "d:/eureka_agent/.eureka/skills/S7-scanning-technical-debt/SKILL.md"
  - "d:/eureka_agent/.eureka/skills/M4-tenstoneheartslaws/references/03_anchor-template.md"
  - "d:/eureka_agent/.eureka/skills/X1-anchor-purification/SKILL.md"
  - "d:/eureka_agent/.eureka/skills/X2-acp-skill-creator/SKILL.md"
affected_modules: ["模块0"]
---

# 20261104 模块0 四锚与 current-note 落位修复

> **范围声明**：本变更**只改 `d:\eureka_agent\.eureka\`**（eureka 产品侧）。不改 `.opencode/`（开发侧）、不改 `.trae/`（工程过程历史）、不改 `public/`、不改 cherry/opencode 源码，不 git、不启 dev、不跑 GN-004。native 仓 `.eureka` 只有 specs，机械仓无 `.eureka`，不扩散。

## 第一章：问题分析

### 问题现象

1. **AC 变更档落点写错**：eureka 产品侧 `rules-6.md`（变更追踪闸门）、`rules-0.md`（核心行为）、`rules-5.md`（锚点体系）多处把「AC 变更档 / 过程留痕」的落点写成 `.eureka/.anchors/documents/`。而 `.eureka/.anchors/` 是锚点主收纳，其 `documents/` 分区承载**锚点文档 / 冻结文档**，不应与 rules-6 的 AC 变更档混用。
2. **两份 README 口径分裂**：`.eureka/README.md` 与 `.eureka/.anchors/README.md` 对 `documents/` 的定位不一致；`.anchors/README.md` 仍声称 rules-6 变更留痕落在 `.anchors/documents/`。
3. **AGENTS.md 生成 skill 缺四锚/current-note 接线**：`G2-homura-agentsmd-forge` 多处仍写「spec 三件套」，未要求生成的 AGENTS.md 含「任务四锚（spec/topology/tasks/checklist）+ current-note 全局关键机制 / G2」的指针段，也未要求在稽核时检查四锚 + current-note G2 与变更档路径（`.eureka/documents/` 而非 `.anchors/documents/`）。

### 影响范围

- eureka 产品侧规则正本（rules-6 / rules-0 / rules-5）的变更档路径判据；
- `.eureka` 与 `.eureka/.anchors` 两份 README 的目录定位口径；
- `G2-homura-agentsmd-forge` 生成 / 稽核 AGENTS.md 的强制内容与稽核项。
- 不影响开发侧（`.opencode` / `.trae`）、公共契约（`public/`）、运行时源码。

### 根因分析

- 方向修正后的产品侧迁移把「锚点收纳」与「AC 变更档」并存于 `.anchors/documents/` 名下，造成语义重叠：`.anchors/documents/` 定位应是**锚点文档 / 冻结文档**，而 AC 变更档的 canonical 落点是 `.eureka/documents/`（依 `AGENTS.md §4.1.1`：`.eureka/documents/**` 允许 f25；`.eureka/.anchors/**` 对多数写者只读）。
- AGENTS.md 生成 skill 未随「spec 三件套 → 任务四锚（四件套）」与「current-note 全局关键状态机制 / G2 closeout」的规则演进同步。

## 第二章：修复方案

### 方案描述

1. **唯一 canonical 口径**：
   - **AC 变更档 / 过程留痕 = `.eureka/documents/`**（rules-6；f25 / 变更执行者写）。
   - **`.eureka/.anchors/documents/` = 锚点文档 / 冻结文档**（锚点域；**不是** AC 变更档落点）。
   - `.eureka/.anchors/specs/` = 任务四锚 + note；`.anchors/state/` = Homura 状态。
2. **叶 A**：修正 `.eureka/rules/rules-6.md`、`rules-0.md`、`rules-5.md` 与 `.eureka/README.md`、`.eureka/.anchors/README.md` 的变更档路径与口径；保留 `.anchors/specs/` 四锚路径不变；遇 `.trae` 字样不改。
3. **叶 B**：修正 `G2-homura-agentsmd-forge` 的 `SKILL.md` 与三份 references，加入「任务四锚 + current-note 全局关键机制 / G2」指针要求与稽核项，清除「spec 三件套」表述，明确变更档指向 `.eureka/documents/`。
4. 本变更档自身落在 **`.eureka/documents/`**（即修正后的纪律），不落 `.eureka/.anchors/documents/`。

### 替代方案

- 保留 `.anchors/documents/` 作为变更档落点：否决——与 `AGENTS.md §4.1.1` 白名单和 `.anchors` 只读定位冲突。
- 把两处 documents 合并为一个目录：否决——锚点文档/冻结文档与 AC 变更档性质不同，合并会再次混淆口径。

### 风险评估

- 风险：规则文本机械替换可能误伤 `.anchors/documents/` 作为「锚点文档/冻结文档」的合法说明句。
- 缓解：仅替换「AC 变更档 / 变更留痕」语义处；保留说明句并显式标注「不是 AC 变更档落点」。

## 第三章：实现步骤

- [ ] 1. 写本变更档（`.eureka/documents/20261104_模块0_四锚与current-note落位修复.md`）。
- [ ] 2. 叶 A：`rules-6.md` 变更档路径统一（L47/68/72/133/136/179/186 等）+ 目录树说明。
- [ ] 3. 叶 A：`rules-0.md` L11/57/321/342/376/455 变更档路径（`.anchors/specs/` 保持）。
- [ ] 4. 叶 A：`rules-5.md` L29 / L152 / L239 等口径与路径。
- [ ] 5. 叶 A：`.eureka/README.md` L17 与 `.eureka/.anchors/README.md` L12 口径对齐。
- [ ] 6. 叶 B：`G2-homura-agentsmd-forge` SKILL + references 四锚/current-note 接线。
- [ ] 7. 组级验收：残留检查、口径一致性、范围核查（mtime / diff）。

## 第四章：预期效果

### 验证方式

1. 在 `.eureka/rules-6/0/5` 中检索 `.eureka/.anchors/documents/`：只允许出现在「锚点文档/冻结文档、不是 AC 变更档」说明句。
2. `.eureka/README.md` 与 `.eureka/.anchors/README.md` 口径一致：`.eureka/documents/` = AC 变更档；`.anchors/documents/` = 锚点文档/冻结文档。
3. `G2-homura-agentsmd-forge` 内无「spec 三件套」；含「任务四锚 + current-note G2」与 `.eureka/documents`。
4. 范围核查：改动文件全部位于 `d:\eureka_agent\.eureka\`；无 `.opencode` / `.trae` / `public` / cherry / opencode 源码改动（git 或 mtime/hash 证明）。
5. 本变更档位于 `.eureka/documents/` 而非 `.eureka/.anchors/documents/`。

### 回滚方案

- 各文件改动为文本修正，按本档 related_files 清单逐文件回退到改前内容（改前快照 / git 历史）。若不启 git，则依改前内容快照恢复。

## 实际结果

### 已完成（2026-11-04 组级验收）

- 叶 A task_id：`ses_e533768c8ffeSv7n7ICfUIrJs6`
- 叶 B2 task_id：`ses_e533744f0ffesBEjD6Hgeouyeh`
- `rules-6` / `rules-0` / `rules-5`：AC 变更档 / 过程留痕路径统一 `.eureka/documents/`；`.eureka/.anchors/documents/` 仅作为「锚点文档 / 冻结文档，不是 AC 变更档」说明句（rules-5 L29、rules-6 L25）；`.eureka/.anchors/specs/` 四锚路径未动。
- `.eureka/README.md` L17 已对齐；`G2-homura-agentsmd-forge` 的 `SKILL.md` + 4 个 references 已加四锚 + current-note G2；`spec 三件套` 0 命中。
- 范围：`.eureka/rules`、`.eureka/README.md`、`.eureka/skills/G2-*`、`.eureka/skills/{G1,S7-adapting,S7-scanning,M4,X1,X2}`、`.eureka/documents`；未改 `.opencode` / `.trae` / `public` / cherry / opencode 源码；未 git、未启 dev、未跑 GN-004。

### 未完成 / 残余

- **`.eureka/.anchors/README.md` L12**：初轮 direct edit 被物理闸门 deny；两次 `governance_submit`（advisory + Homura：`eureka-anchors-readme-documents-role-20261104` / `...-r2`）均 `Unable to connect`。**2026-11-04 人类新指令显式授权本批修掉后**，主线程以 edit 修正 L12 为「锚点文档 / 冻结文档（不是 AC 变更档；AC 变更档落 `../documents/`）」；改后 SHA256 `85DDB433794ECAC9A726022085FA87F3BF602E6B6671C41910F2C21E55EBE76C`。留痕：本文档 + 人类显式授权；非 Homura 写入（治理通道不可达）。
- **C 批已修（2026-11-04 人类新指令）**：原范围外旧口径 `G1-geass-contract-forge`、`S7-adapting-contract-changes`、`S7-scanning-technical-debt`、`M4-tenstoneheartslaws`、`X1-anchor-purification`、`X2-acp-skill-creator` 已统一为 `.eureka/documents/`；`.eureka/skills/**` 剩余 `.anchors/documents` 仅 G2 的「锚点文档 / 冻结文档，不是 AC 变更档」说明句。

### 证据

| 文件 | SHA256 |
|---|---|
| `.eureka/rules/rules-6.md` | `6933DA8085082FE4FD4E211702152F0E503CD4A3BDF00BDA1AF8AC61A849A384` |
| `.eureka/rules/rules-0.md` | `7707AAD720145C6326B9CEA8FFE8D376C66BACCDE7896539F6E204A4C5FE87B2` |
| `.eureka/rules/rules-5.md` | `DDC0D98F593469CB66A4232A40B5F4ED6A7EE29F77CA89764E0F9D382C18DD8B` |
| `.eureka/README.md` | `A2FD04F38BCC37FBCF803B0499FD2D9299D619074E20B429D41286B6E169F3FE` |
| `.eureka/.anchors/README.md` | `85DDB433794ECAC9A726022085FA87F3BF602E6B6671C41910F2C21E55EBE76C`（人类显式授权后修正） |
| `G2/SKILL.md` | `CF4F7E1A7CD157C816289BD620E3C74FD19C50361F415A72BA200919F750531C` |
| `G2/自我认知生成规范.md` | `F7F1E26FF6F02A28ED779D782CCD8564B837F89801F2E9C085A26EB56BCE008A` |
| `G2/模板宏骨架卡.md` | `E158F412DCD53EE75F76E043C16BC9BCFB21D3A0DCEBEE7535D2B8FF01549121` |
| `G2/稽核口径.md` | `9B6649A7173A6EA897985A21D457A10E4F164CF1E93E3DBE1D4D40DE451F55C3` |
| `G2/三查清单.md` | `4D835AEB7FA6C8857AD61B1B9BC83CEB4C013A945CC337E3241BC31D2BB9B464` |

### C 批（2026-11-04 人类新指令：产品侧未统一口径）

| 文件 | SHA256 |
|---|---|
| `G1/references/变更适配卡.md` | `3C26A6C7AE00AA015163EA01C40FF5DE2BB3FEF3CB906EFF607173047C7F21B5` |
| `S7-adapting-contract-changes/SKILL.md` | `970389DCB33265519C2C7F26900240FF654A8CB18A1B9D18E4BBC3C13E04D148` |
| `S7-scanning-technical-debt/SKILL.md` | `0DC9792DB44683B9F1CD14153951B47FF9AF3B645C43C218A125306996E216A5` |
| `M4-tenstoneheartslaws/references/03_anchor-template.md` | `DE94D3E6E5732534330888DA35D632C01B560609B507B39081571B69E6B542D7` |
| `X1-anchor-purification/SKILL.md` | `F33767BE745E5D24AD6108481EEE13F91F4C8EDEB7D0B32D66BE09638216B60C` |
| `X2-acp-skill-creator/SKILL.md` | `54F87ADCDA686725B52F2A9E880ED62E3E2A33B52A70F807CC9EF18FC07415D1` |

- grep：`.eureka/skills/**` 的 `.anchors/documents` 仅剩 G2 的 4 处「锚点文档 / 冻结文档，不是 AC 变更档」说明句；AC 变更档 / 变更留痕 / 进度 note 全部指向 `.eureka/documents/`。
- D 治理重试：`governance_submit`（advisory + Homura，submission_id `eureka-anchors-readme-documents-role-20261104-r2`）仍 `Unable to connect`；未绕过、未 bash 写；`.eureka/.anchors/README.md` 保持原样（`EEC15412…`）。

### s0401 判定

- 场景归类：核心资产（`.eureka/rules/**` 产品侧 AC 规则正本、`.eureka/skills/**` skill）+ 工程交接锚点（`.eureka/documents/**`）。
- 结果：`ALLOWED`（人类 2026-11-04 任务书 + 同日新指令逐文件显式授权；变更档先写；仅限列名文件）。
- `.eureka/.anchors/README.md`：初轮 `BLOCKED`（物理闸门）；两次治理提交不可达；**人类 2026-11-04 新指令显式授权后，主线程 edit 修正 L12 并留痕** → `ALLOWED（人类显式授权）`；非 Homura 写入，已在残余/证据段注明。
