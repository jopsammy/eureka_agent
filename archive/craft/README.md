# craft —— 实现工艺锚点（第四类锚点）核心资产指针

> 本目录 = 归档块中找到**实现工艺锚点**（Implementation Craft Anchor，第四类锚点）的**一跳入口**。
> 该类锚点是「行动记忆」：描述性、非规范性、仅实证准入（证据 + 日期），**不产生「违规」判定、不得作合规判据**，也不承担 `rules-4` 上下文保留义务。规范正本见 `.opencode/rules/rules-8.md`（开发侧）与 `.eureka/rules/rules-8.md`（产品侧）。

## 核心资产（规模小但重要）

| 类别 | 路径（相对 `archive/`） | 说明 |
|---|---|---|
| 工艺锚点族实例 | `epoch-1-trae/documents/工艺锚点族/10_机器活测与对账手册.md` | 机器活测（MDLT）手法 / 陷阱 / 探针资产 + cherry↔核 幂等性对账用法与案例（族内唯一扩写落点） |
| 工艺锚点族实例 | `epoch-1-trae/documents/工艺锚点族/11_集群树与星座信息设计手册.md` | 集群树与星座信息可复用设计手法 / 陷阱 |
| 锚点分类理论总纲 | `epoch-1-trae/documents/理论存档_锚点体系/00_核心理论_锚点分析与分类理论.md` | 描述性原理正本（覆盖全部锚点；理论原型与后续 paper 的独立存档点；**非第四类族收纳点**） |
| 方法论报告 | `epoch-1-trae/documents/methodology/report_波普尔之剑_对抗性验证方法论.md` | 对抗性验证 / 可信判断方法论报告 |

## 落点说明

- Trae 时代原落点：`.trae/documents/工艺锚点族/`、`.trae/documents/理论存档_锚点体系/`、`.trae/documents/methodology/`；W4 开仓卫生后已随 `.trae` 整体迁入 `archive/epoch-1-trae/documents/`。
- eureka 形态**正式收纳点**：`.eureka/.anchors/craft/`（目前仅 `.gitkeep`；`.eureka/.anchors/craft/README.md` 指针因 W4 写保护拒绝 + 治理通道不可达未能落盘，待 Homura / 后续补齐；实体历史档案待未来迁移 / 同步，不复制正文）。
- 与状态锚点（`.eureka/.anchors/state/`、`specs/`）分区分置，不混置。
