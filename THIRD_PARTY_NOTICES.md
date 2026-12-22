# Third-Party Notices

本仓包含或随发行物分发的第三方组件，其版权与许可归各自权利人所有，并保留各自原许可。本文件为汇总索引；各目录内的 `LICENSE*` / `COPYING*` / `NOTICE*` 为权威原文。

## 1. 表现层基底（修改版）

- **Cherry Studio 1.9.13** — AGPL-3.0
  - 目录：`cherry-studio-v1.9/`
  - 许可原文：`cherry-studio-v1.9/LICENSE`
  - 上游：https://github.com/CherryHQ/cherry-studio
  - 说明：本仓对 Cherry Studio 1.9.13 做了大量修改（表现层 / 主进程 / 构建链等），修改由 Eureka Agent 完成；按 AGPL-3.0 保留原许可与版权声明，修改部分同样以 AGPL-3.0 授权。

## 2. 内嵌运行时与 Python 依赖

- **Python embeddable** — PSF-2.0（Python Software Foundation License）
  - 目录：`assets/build-assets/python-embed/`
  - 许可原文：`assets/build-assets/python-embed/LICENSE.txt`
- **Python site-packages**（各自原许可，许可文本在对应 `*.dist-info/licenses/` 或包内 `LICENSE*`）：
  - anyio 4.16.0（MIT）、attrs 26.1.0（MIT）、certifi 2026.11.20（MPL-2.0）、h11 0.16.0（MIT）、httpcore 1.0.9（BSD-3-Clause）、httpx 0.28.1（BSD-3-Clause）、idna 3.20（BSD-3-Clause）、jsonschema 4.26.0（MIT）、jsonschema-specifications 2025.9.1（MIT）、psutil 7.2.2（BSD-3-Clause）、referencing 0.37.0（MIT）、rpds-py 2026.9.1（MIT）、typing_extensions 4.16.0（PSF-2.0）、zstandard 0.25.0（BSD-3-Clause）
  - 许可原文：`assets/build-assets/python-embed/Lib/site-packages/*.dist-info/licenses/` 及 `LICENSE` 文件

## 3. 桌面发行物中的运行时（构建时打入安装包）

- **Electron** — MIT；**Chromium** — BSD-3-Clause 及其第三方许可；**Node.js** — MIT
  - 构建产物中的许可文本：`LICENSE.electron.txt`、`LICENSES.chromium.html`
  - ⚠️ 合规待办：`cherry-studio-v1.9/scripts/after-pack.js:7-8` 当前会在打包时删除上述两个许可文件；正式对外分发前应保留它们或将其内容纳入安装包内的第三方许可页（MIT / BSD 要求随分发保留版权与许可声明）。
- **CUDA runtime DLL**（随包）
  - 许可：NVIDIA CUDA 相关 EULA / 再分发条款
  - ⚠️ 合规待办：再分发许可核查尚未完成（见 `.opencode/skills/X6-eureka-packaging-intent` 的 P-13；`.opencode` 已不在公开仓内，该记录保留在本地与 `archive/`）。

## 4. 第三方 skill / 复用资产

- **X2-acp-skill-creator** — Apache-2.0（技能衍生/复用资产）
  - 目录：`.eureka/skills/X2-acp-skill-creator/`
  - 许可原文：`.eureka/skills/X2-acp-skill-creator/LICENSE.txt`
  - 历史副本：`archive/epoch-1-trae/.../X2-acp-skill-creator/LICENSE.txt`（`archive/**` 的 MITNC-1.0 仅覆盖 Eureka Agent 自有作品，第三方副本保留原许可）
- **Cherry 内置 skill-creator** — Apache-2.0
  - 目录：`cherry-studio-v1.9/resources/skills/skill-creator/`
  - 许可原文：`cherry-studio-v1.9/resources/skills/skill-creator/LICENSE.txt`

## 5. 其余第三方

- `assets/build-assets/python-embed/` 之外的内嵌二进制 / 依赖（如存在）按各自随附许可处理。
- 构建依赖（npm / pnpm / pip 包）不在本仓逐项枚举；以构建时各自包内的 `LICENSE` 为准。
