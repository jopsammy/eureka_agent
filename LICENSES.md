# 许可分层 / Licensing

Copyright (c) 2026 Sammy Zeng（Eureka Agent · Eukaryon Project）

本仓采用**分层许可**：不同层适用不同许可。本文件是分层映射的唯一汇总；某目录另有 `LICENSE` 时，以该目录的 `LICENSE` 为准。本文件不构成法律意见。

## 分层表

| 层 | 路径 | 许可 | 说明 |
|---|---|---|---|
| **代码层（默认）** | `modules/**`、`cherry-studio-v1.9/**`、`tools/**`、`tests/**`、`release/**`、`evidence/**`、`assets/**`、`promo_plan/00_宣发基线.md` 及其余未单列路径 | **AGPL-3.0**（根 [`LICENSE`](./LICENSE)） | 任何分发衍生作品须继续开源并提供完整对应源码；`cherry-studio-v1.9/**` 上游同为 AGPL-3.0 |
| **方法论层** | `.eureka/rules/**`、`.eureka/skills/**`、`.eureka/agents/**`、`.eureka/README.md`、`AGENTS.md`、`mdlt/**` | **AGPL-3.0**（根 [`LICENSE`](./LICENSE)；`mdlt/LICENSE` 同文副本） | AC 范式 / 治理方法论 / 治理提示词 / MDLT 机器活测方法论与预制件；与代码层同许可，但独立成层、单列声明 |
| **契约层** | `public/**` | **MIT**（[`public/LICENSE`](./public/LICENSE)） | 三层契约（`schema/` / `interface_stub/` / `config_template/`）；允许任何人自由实现与再分发 |
| **论文 / 文本层（MITNC）** | `理论基础/**`、`工程预思考/**`、`eureka规划前置思考与资料/**`、`archive/**` | **MITNC-1.0**（[`理论基础/LICENSE`](./理论基础/LICENSE) / [`工程预思考/LICENSE`](./工程预思考/LICENSE) / [`eureka规划前置思考与资料/LICENSE`](./eureka规划前置思考与资料/LICENSE) / [`archive/LICENSE`](./archive/LICENSE)） | 论文、架构纲领、规划前置思考与历史过程档案；MIT + 排除 Anthropic PBC 及其关联方/管道，并保留 TDM 权利 |
| **第三方** | 内嵌 / 依赖 / 复用资产 | **各自原许可** | 见 [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)；各目录内 `LICENSE*` / `NOTICE*` 保留原文 |

## 说明

- **`.eureka/**` 的其余目录**（`schema/`、`interface_stub/`、`config_template/`、`pre_generated_mock/`、`global_mock/`、`test_cases/`、`dependencies/`、`config/`、`specs/`、`documents/`、`.anchors/` 等）按**代码层 AGPL-3.0** 处理；`.eureka` 下的契约投影不适用契约层 MIT（契约层 MIT 仅覆盖 `public/**`）。
- **`cherry-studio-v1.9/**`** 是 Cherry Studio 1.9.13（AGPL-3.0）的修改版，原许可与版权声明保留在 `cherry-studio-v1.9/LICENSE`；修改由 Eureka Agent 完成。
- **`.opencode/**`** 为本地开发脚手架，不在公开仓库内（已从 git 移除并忽略）。
- **`mdlt/**`** 为 MDLT（机器活测）公开正本：方法论 + 预制件，按**方法论层 AGPL-3.0**（与代码层同许可，`mdlt/LICENSE` 为根 `LICENSE` 同文副本）。`.opencode/skills/mdlt-machinery/**` 已迁至 `mdlt/`，不再作为正本。
- **根级新增文档 / 配置**（`PORTING-Linux.md`、`PORTING-macOS.md`、`.github/**`、`.gitattributes` 等）未在分层表单列 → 按代码层 **AGPL-3.0** 默认处理。
- **`理论基础/**`、`工程预思考/**`、`eureka规划前置思考与资料/**`、`archive/**`** 是独立文本/档案作品，与代码不构成组合作品；MITNC-1.0 覆盖这些目录中由 Eureka Agent 原创的作品。`archive/**` 中随仓的 Cherry Studio 上游文件仍保留其 AGPL-3.0（见 `cherry-studio-v1.9/LICENSE`）。
- **`evidence/**`** 按代码层 AGPL-3.0 处理；其中的第三方产物（如 `cherry-studio/license.html`）保留原许可。
- **第三方资产**（Python embed、site-packages、Electron/Chromium/Node、CUDA runtime、第三方 skill 等）保留各自原许可；其许可文本随目录保留，汇总见 [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)。
- 未在本表列出的路径，默认按**代码层 AGPL-3.0** 处理。
