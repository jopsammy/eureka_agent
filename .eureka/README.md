# .eureka/ —— eureka 产品侧体系根

> **本目录 = eureka 产品侧体系**（人类 2026-10-16 裁决：直接落 `.eureka/` 构造 eureka 形态，直接包含 GN-004、Geass、Homura）。
> **开发侧**（`.trae/` / `.opencode/`）保持现状（零改动面；唯一例外 = 密钥安全项定点处理）。
> **留痕**：历史迁移留痕原在 `.trae/specs/f23-ac-paradigm-migration/`（已随 `.trae` 整体迁入 `archive/epoch-1-trae/specs/f23-ac-paradigm-migration/`）；历史沿革与本目录清扫记录见 `archive/epoch-3-eureka/HISTORY.md`（原 `HISTORY.md` 已迁出）。

## 结构

| 目录 | 内容 |
|---|---|
| `rules/` | AC 规则全谱（eureka 形态；9 本，0~8；单本正本） |
| `skills/` | AC skill 体系（eureka 形态；**20 件活性**） |
| `agents/` | 治理三族（GN-004 / Geass / Homura——系统提示词） |
| `.anchors/` | 锚点主收纳（`specs/` = 固定正式副本 / `documents/` / `state/` = Homura 写域 / `craft/` / `.anchor-drafts/`；分区与路由见其内 `README.md`） |
| `archive/` | 归档区（融合归档 2 件 + 退役归档 1 件；原样保留可回溯） |
| `HISTORY.md` | 历史中枢（版本沿革 / 授权事件 / 旧名别名 / 暂名 / 清扫登记） |
| `specs/` `documents/` `config/` … | 规划体系（`.eureka/specs` = 四锚草案；人类 `[V]` 后由 Homura 固定到 `.eureka/.anchors/specs`）/ AC 变更档与过程留痕（`.eureka/documents/`）/ 配置等——归 f25 / f29（不在本阶段）；`.eureka/.anchors/documents/` = 锚点文档 / 冻结文档，**不是 AC 变更档落点** |

## skills/（20 件活性）

- **阶段工艺系**：`S0-requirement-closure-structuring` · `S1-generating-multiple-schemes` · `S1-merging-schemes`（三件 = f23 E6 更正批就地转化；通用形态 + 集群升级层）· `S2-generating-stable-mocks` · `S3-topology-based-module-splitting` · `S5-multi-evidence-closure` · `S7-adapting-contract-changes` · `S7-scanning-technical-debt`
- **治理系**：`G0-zero-mask-meta-discipline-ritual`（元纪律仪式）· `G1-geass-contract-forge` · `G2-homura-agentsmd-forge`（点名 instrument，无 description）· `G3-gn004-eurekaspec-review`（GN-004 规划审查仪器，点名 instrument，无 description）
- **迁移系**：`eureka-migration`（开发侧 → eureka 形态迁移工具）
- **方法系**：`M1-popper-sword` · `M2-popper-sword-coding` · `M3-popper-sword-agent` · `M4-tenstoneheartslaws`（石心十人之律；缩写 TSL，即「协同纪律」的缩写）
- **元技能系**：`X1-anchor-purification` · `X2-acp-skill-creator` · `X4-kongming-spec-forge`（规划锻造程序骨架）
- **归档**（`archive/skills/`）：`s0201-generating-global-contracts` · `s0301-generating-agent-rules`（残余并入 G1/G2）· `S4-safe-file-writing`（退役——残余归 rules：写前闸门 = rules-0 §四-7.2；契约通道 = rules-0 §四-10；变更档 = rules-6）
- **未迁件**（另行落地）：`X3-*` 预留（迁移工具）〔原 `S0-*` / `S1-*` 未迁项已于 2026-10-18 f23 E6 更正批归位——见上「阶段工艺系」；G3 已于 2026-11-04 由 E1 归位为规划审查仪器〕

> 编号体系（四系）与历史对照见 f23 `ledger/renumber_map.md`；各批清扫与 S4 退役记录见 HISTORY §五。

## rules/（9 本）

AC 规则全谱 eureka 形态（单本正本）；改造详情见 HISTORY §五 与 f23 ledger 各批记录。

## agents/（治理三族）

- **双落点**：本目录 = eureka 形态；现行运行时接入面 = `modules/模块2,3` agent_config + `.trae/documents/AC核文件/words.md`。
- `config/` 声明形态收敛归 f26 / f28。

## 后续

- **f25**：规划体系（消费本目录；装配 S0-*/S1-*〔E6 已交付〕、规划链件定名）。
- **f29**：迁移工具与运行时配置（init 骨架承接）。
- **f25 W1 A 批（2026-11-01，追加）**：`skills/X4-kongming-spec-forge/`（规划程序骨架 + 4 深页）、`skills/G3-gn004-eurekaspec-review/`（GN-004 规划审查仪器，无 description）已落位（活性 16→18；2026-11-04 由 E0/E1 更名归位）；`specs/_template/` 五模板与 `documents/.gitkeep` 已建。A 批未闭合项（C1 装配正文、通道 B）见 f25 `note.md §八`。

## 迁移说明（2026-12-22 · W4 开仓卫生）

- **历史文档 / spec 已迁至归档块 `archive/epoch-3-eureka/`**：
  - 原 `.eureka/specs/` 下所有任务子目录（除 `_template`、`_draft-archive`）→ `archive/epoch-3-eureka/specs/`；
  - 原 `.eureka/specs/_draft-archive/` 内容（`anyaforger-full-wiring`）→ `archive/epoch-3-eureka/specs/_draft-archive/`（本目录保留空 `_draft-archive/.gitkeep`）；
  - 原 `.eureka/documents/` 全部变更档 → `archive/epoch-3-eureka/documents/`（本目录保留空 `documents/.gitkeep`）；
  - 原 `.eureka/archive/` → `archive/epoch-3-eureka/archive/`；
  - 原 `.eureka/HISTORY.md` → `archive/epoch-3-eureka/HISTORY.md`。
- 运行时状态（`sessions.index*`、`instances/`）已外置至 `D:\eureka_agent_archive_20261222\external\eureka-state\`（不在仓库内）。
- **现行活性面仍在本目录**：`rules/`、`skills/`、`agents/`、`config/`、`config_template/`、`schema/`、`interface_stub/`、`pre_generated_mock/`、`global_mock/`、`dependencies/`、`test_cases/`、`.anchors/`（含 `specs/` 固定锚点、`state/` 等现行治理状态）与 `specs/_template/`。`.eureka/specs/` 仍为规划草案工作区（新建草案落此）。
- 原开发侧 `.trae/` 已整体迁入 `archive/epoch-1-trae/`；现行开发侧加载面为 `.opencode/`（rules/skills/agents/tool）。总入口见 `archive/README.md`。
