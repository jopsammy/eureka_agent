# .eureka/ —— eureka 产品侧体系根

> **本目录 = eureka 产品侧体系**（人类 2026-10-16 裁决：「直接落 .eureka 构造 eureka 形态。要直接包含 GN-004、Geass、Homura」）。
> 本阶段（S5 · f23 落地批）构造 = **AC 全谱的 eureka 形态**（rules / skills / agents 三线）。
> **开发侧（`.trae/` / `.opencode/`）保持现状**（零改动面；唯一例外 = 密钥安全项定点处理，见 `redirect_20261016.md` §三）。
> **留痕**：`.trae/specs/f23-ac-paradigm-migration/ledger/redirect_20261016.md`（方向修正与执行记录）。

## 结构

| 目录 | 内容 | 本阶段状态 |
|---|---|---|
| `rules/` | AC 规则全谱（eureka 形态；单本正本） | **9 本落齐**（0~8） |
| `skills/` | AC skill 体系（eureka 形态） | **16 件落位**（2 件待后续批次） |
| `agents/` | 治理三族（GN-004 / Geass / Homura；融汇后提示词） | **3 族落齐** |
| `specs/` `documents/` `config/` … | 规划体系 / 留痕 / 配置等 | 留待 f25 / f29（不在本阶段） |

## rules/（9 本）

- **改造版**（重审 → eureka 形态）：
  - `rules-0` —— trae 特有全清（28 条）/ 泛栈化重写 / §四-7.2 治理补口（`governance_submit`）/ 四件套字样
  - `rules-1` —— 检查点类推进秩序泛化（8 阶段+断裂来源+承载条件）+ 分形复现 + 新 skill 涵盖
  - `rules-2` —— 锚点草稿区（`.anchor-drafts/`：起草 → question 提呈 → 人类批准 → Homura 冻结+指纹复核）
  - `rules-5` —— 四件套 + documents / question 通道（§4.4）/ README 人类可读性硬要求 / 二级锚点（HISTORY·ANCHORSHISTORY，§1.3）
  - `rules-6` —— 变更档限定 / 去 commit 化对账键 / 历史谱系注
  - `rules-7` —— 集群假设（§〇 性能投影前提）/ 类型三轨（执行族·审查族·治理族）/ 调度逻辑（§七）/ 治理接口（§八）
- **维持版**：`rules-3` / `rules-4` / `rules-8`（D1 维持，逐字节保持）
- 全谱特征：无 trae 残留词；路径指向 eureka 体系；单本正本形态。

## skills/（16 件落位）

- **点名 skill（无 description——特定召回）**：`G1-geass-contract-forge`（契约锻造手册：格式卡/替身卡/变更适配卡）、`G2-homura-agentsmd-forge`（工程仓自我认知手册：生成规范/三查/稽核）
- **升级版**：`S5-multi-evidence-closure`（三重闸门 → 多证据源闭合方法论；前端实例章）
- **投影版（D3，头部「f23 投影标注」）**：`s0201` / `S2-generating-stable-mocks` / `s0301` / `S4-safe-file-writing` / `S7-adapting-contract-changes`
- **改写/修复版**：`S3-topology-based-module-splitting`（并行上限残留清理）、`M4-tenstoneheartslaws`（description 1311→1009）、`X2-acp-skill-creator`（D2 全目录适配：死链/Trae 残留/密钥占位符/无窗旗标）
- **维持版**：`S7-scanning-technical-debt` / `M1-popper-sword` / `M3-popper-sword-agent` / `M2-popper-sword-coding` / `X1-anchor-purification`
- **待后续批次**（不在本阶段）：
  - `s0101` / `s0102` / `s0103` —— D4 泛化（集群协同段），归 **f25 C1** 落地
  - `trae-to-opencode-migration` 升级态 —— `eureka-migration`，归 **f29 WP3** 派生新器

## agents/（治理三族）

- `Geass/prompt.md` —— 契约管理者（83 行：三层格式底线/异常契约/一致性互核/首轮冻结 vs 变更适配判别 + 点名加载句 + 影响登记口径 + 编排移交声明）
- `Homura/prompt.md` —— 状态管理者（126 行：工程仓自我认知职责 + 点名加载 + 写前判定扩展 + 锚点草稿冻结职责〔指纹复核〕）
- `GN-004/prompt.md` —— 独立审查宪法（171 行：四件套审查对象 / `question` / 判据镜像声明 / 多证据源衔接；**宪法核心（13 条件/六原则/T1-T3/三值/六字段）未动**）
- **双落点**：本目录 = eureka 形态留痕；现行提示词文件（`modules/模块2,3` agent_config + `.trae/documents/AC核文件/words.md`）= 运行时接入面。
- `config/` 声明形态待定——运行时三载体（file / 核内 / 派发）收敛归 f26 / f28。

## 后续（本批次之外）

- **E4** —— MDLT / 波普尔剧本行为验证（rules / skills / 三族；剧本设计稿落 `test_reports/f23/live/`）
- **E5** —— 最终审查（含三族提示词呈人类审查）
- **f25 / f29** —— 规划体系与运行时配置（消费本目录；`.eureka/` 结构的独立构造由人类主导、f29 init 骨架承接）
