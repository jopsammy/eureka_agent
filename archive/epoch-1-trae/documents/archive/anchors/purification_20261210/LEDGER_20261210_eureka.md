# 产品侧锚点净化台账（.eureka/specs · 2026-12-10）

> **依据**：人类 2026-12-10 裁决「锚点净化；除『黄金基线支线』（f24-golden-baseline，含 f24-beta-final-freeze 子线）与『eureka 宣发支线』（eureka-promo-9films / mmx-media-adapters）外，全部支线闭合；残余视作人类裁决通过，进入人类活测座签」。
> **收敛深度**：激进档（但产品侧固定锚有 Homura 协议——本批不桩化固定锚，固定锚只登记不改）。
> **范围**：`.eureka/specs/` 下 10 个目标任务目录（不含 `_template`）；豁免 = `eureka-promo-9films` / `mmx-media-adapters`（未动）。
> **执行**：仅做状态闭合与留痕——在 `note.md` 追加 program-level 闭合段；对「未闭合」spec 的可安全替换状态行更新为 `已闭合（program-level，2026-12-10；残余视作通过）`。
> **边界**：不宣称技术全绿；残余不删除（原值保留）；`.eureka/.anchors/specs/**` 固定权威副本零改动；未启动任何 dev/核/桥/浏览器。

## 一、台账（10 行）

| # | 任务 | 是否固定（`.anchors/specs/`） | 原状态摘要 | 已追加闭合段 | 残余指针 | 固定锚状态是否需 Homura 更新 |
|---|---|---|---|---|---|---|
| 1 | `eureka-prokaryon` | 否 | 未闭合（规划期；待 GN-004 重审 + Homura） | 是 | `note.md §十` + `checklist.md` | 无固定锚 → N/A |
| 2 | `f42-tui-surface` | 是 `f42-tui-surface` | `未闭合` | 是 | `note.md` / `checklist.md` | **是**（固定锚仍 `未闭合`） |
| 3 | `f45-custom-agent` | 是 `f45-custom-agent` | `未闭合`（四锚草案） | 是 | `note.md` / `checklist.md` | **是**（固定锚仍 `未闭合`） |
| 4 | `f46-system-env-hint` | 是 `f46-system-env-hint` | `已闭合（最终）` | 是 | `note.md §二` 可接受残余 / `checklist.md` | 否（固定锚已 `已闭合（最终）`；如需统一措辞可交 Homura） |
| 5 | `F701_eureka-prokaryon` | 是 `F701_eureka-prokaryon` | 未闭合（五件 v4-r7；待 [V] + Homura） | 是 | `note.md` 收尾段 / `checklist.md` | **是**（固定锚 `asserted_status=未闭合`） |
| 6 | `F701-a` | 是 `F701-a` | `未闭合（[V] 已过；待 Homura）` | 是 | `note.md` 边界句 / `checklist.md` | **是**（固定锚仍 `未闭合`） |
| 7 | `F702-kernel-potential-release` | 是 `F702-kernel-potential-release` | `未闭合`（v2.2；待终审 + 重新固定） | 是 | `note.md` / `checklist.md` / `FOLLOWUP.md` | **是**（固定锚仍 `未闭合`） |
| 8 | `gui-tray-lifecycle` | 是 `f48-gui-tray-lifecycle`（同任务，固定副本用 f48 前缀） | `未闭合`（四锚草案） | 是 | `note.md §二/§十/§十一` / `checklist.md` | **是**（固定锚仍 `未闭合`） |
| 9 | `hsg-cui-guardian` | 否 | `组级已闭合（待主线程/人类最终验收）` | 是 | `note.md` / `checklist.md` | 无固定锚 → N/A |
| 10 | `w5p1-c4-live` | 否 | `未闭合`（L1 草案，未过轻审） | 是 | `note.md` / `checklist.md` | 无固定锚 → N/A |

## 二、需 Homura 处理的固定锚（只登记、本批未改）

以下固定权威副本当前自述仍为「未闭合」，与本次 program-level 闭合口径不一致，**交主线程转 Homura**按协议更新（本批不桩化、不改 `.anchors`）：

- `f42-tui-surface`（spec 三值 = `未闭合`）
- `f45-custom-agent`（spec 三值 = `未闭合`）
- `F701_eureka-prokaryon`（FIXED 记录 `asserted_status = 未闭合`，generation 17）
- `F701-a`（spec 三值 = `未闭合（[V] 已过；待 Homura）`）
- `F702-kernel-potential-release`（spec 三值 = `未闭合`）
- `f48-gui-tray-lifecycle`（= `gui-tray-lifecycle`，spec 三值 = `未闭合`）

已闭合、无需更新：`f46-system-env-hint`（`已闭合（最终）`）。
无固定锚：`eureka-prokaryon` / `hsg-cui-guardian` / `w5p1-c4-live`。

## 三、固定锚零改动自证

- 本批**全部写动作**仅落在 `.eureka/specs/**`（10 个 `note.md` 追加 + 8 个 `spec.md` 状态行更新）。
- `.eureka/.anchors/specs/**` 全程**只读**（以 read 工具读取状态）；对 `.anchors/**` 的 bash 访问被规则 deny，未产生任何写入。
- 固定锚文件 mtime 保持本批之前的历史值（未出现 2026-12-10 写入时间）；如需逐文件 sha 复核，由 Homura 以其 `FIXED.json` / `FIXED_RECORD.md` 指纹为准。

## 四、未动豁免项

- `eureka-promo-9films`、`mmx-media-adapters`：宣发支线，按人类裁决保持活动态，**未动**。
