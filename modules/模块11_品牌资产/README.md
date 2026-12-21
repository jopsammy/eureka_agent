# 模块11_品牌资产

> **模块定位**：Eureka Agent 品牌资产的唯一归档点。
> **状态**：f30 收口归档（2026-10-21，人类批准 f30 闭合）。
> **性质**：纯资产模块，不含运行时代码、不参与构建、不被其他模块直接导入。

## 一、模块定位

本模块归档 Eureka Agent 已定稿的品牌资产原件，作为后续消费方（打包、渲染层、文档、发布物）的只读来源。资产与证据分离：本模块保存可复用资产，`test_reports/f30/` 保存生成过程与验证证据。

## 二、来源

| 来源 | 路径 | 说明 |
|---|---|---|
| f30 B2 定稿 | `test_reports/f30/b2_logo/final/` | 03 Ember 暖橙；lockup / mark / mono / 小尺寸变体 / PNG 套件 / `icon.ico` / `icon.icns`；Inter v4.001（OFL-1.1）转曲 |
| f30 B3 生成件 | `test_reports/f30/b3_assets/generated/` | 托盘图标三态：`tray_icon.png` / `tray_icon_dark.png` / `tray_icon_light.png` |
| f30 上游锚点 | `.trae/specs/f30-brand-presentation/` | 工作包 B2（logo 定稿）与 B3（资源置换）的约束与证据入口 |

复制口径：保留 `brand_assets/`、`fonts/`、`icons/` 目录结构；`FINAL_README.md` 原文保真归档。B2 的生成脚本与 `evidence/` 未复制，仍留 `test_reports/f30/b2_logo/final/`。

托盘三件与 `icons/` 无重复：三件 SHA256 均不等于任一 `icons/icon_*.png`，故全部保留。`generated/cherry-text-logo.svg` 未归档——该文件在 f30 R4 已由 `eureka-text-logo.svg` 取代，不属于本次品牌资产集。

## 三、资产清单

| 路径 | 数量 | 说明 |
|---|---:|---|
| `brand_assets/` | 5 | `logo-mark-ember.svg` / `logo-mono-ember.svg` / `logo-lockup-ember-curves.svg` / `mark_16.svg` / `mark_24.svg` |
| `fonts/` | 4 | `Inter-Bold.ttf` / `Inter-Light.ttf` / `LICENSE.txt`（SIL OFL-1.1）/ `FONT_INFO.md` |
| `icons/` | 9 | `icon_16.png` / `icon_24.png` / `icon_32.png` / `icon_48.png` / `icon_64.png` / `icon_128.png` / `icon_256.png` / `icon_512.png` / `icon_1024.png` |
| `icon.ico` | 1 | Windows 多尺寸图标（7 档 PNG 条目） |
| `icon.icns` | 1 | macOS 多尺寸图标（11 条目） |
| `tray_icon*.png` | 3 | Win/Linux 主托盘、macOS 深色/浅色系统托盘 |
| `FINAL_README.md` | 1 | B2 终稿说明原文（源路径以该文件内文为准） |
| `README.md` / `LEGAL_SELF_BUILD.md` / `AGENTS.md` / `MANIFEST.md` | 4 | 模块说明、法务声明、模块规则、逐文件清单 |

逐文件路径、字节数与 SHA256 见 `MANIFEST.md`。

## 四、使用规则

1. **只读消费**：消费方从本模块复制或引用资产，不得在本模块内就地改写。
2. **变更须人类授权**：任何资产替换、删除、移动、重命名均须人类显式授权；授权后按新批次更新 `MANIFEST.md`，并保留旧版可回溯记录。
3. **不改 `public/`**：本模块不承载契约；`public/` 保护规则不因本模块而改变。
4. **证据不在此**：生成脚本、红绿证据、V5 裁决记录仍在 `test_reports/f30/`，本模块不替代证据链。
5. **不对外分发承诺**：使用边界见 `LEGAL_SELF_BUILD.md`。

## 五、与 f30 spec 的关系

- f30 是资产的生产支线与裁决来源；本模块是**消费侧归档点**，不改变 f30 的闭合判据与证据结论。
- B2 的定稿裁决（03 Ember）记录在 `test_reports/f30/b2_logo/V5_decision.md`；B3 置换证据在 `test_reports/f30/b3_assets/`。
- U15 ⑦ 的“自用构建声明”落为本模块 `LEGAL_SELF_BUILD.md`；PrivacyPopup 入口保留在 cherry 渲染层，本模块不触碰。
- f30 收口后，本模块资产即为归档基线；后续变更须新授权，不以“f30 已闭合”为由直接修改。

## 六、模块规则

`AGENTS.md` 由 s0301 模板生成（2026-10-21），约束本模块的读写边界与验证要求。
