# 冻结记录：f13-infra-sweep

- **族名**：`f13-infra-sweep`
- **冻结日期**：2026-11-24
- **授权**：人类 2026-11-24 锚点净化 Wave3（批3 · 组级语义层 lead 执行 · 叶 C2 落地）
- **来源路径**：`d:/eureka_agent/.trae/specs/f13-infra-sweep/`
- **冻结区（本区）**：`d:/eureka_agent/.trae/documents/archive/anchors/branches/f13-infra-sweep/`
- **配套清单**：`_SHA256_manifest.json`（本目录）

## 证据域声明（原位保留 · 未迁未改）

`.trae/documents/f13-infra-sweep/**`（实测 **1,538 文件 / 112,488,334 B ≈ 107 MB**）**不随本族 spec 折叠**，**原位保留、未迁未改、未加注**。该树为 B0~B8 证据/note/ledger/craft 实体域，与本族 `spec.md` / `tasks.md` / `checklist.md` 三件的折叠互不影响。

> 与 L3 记录的「约 312 文件」差异说明：L3 的 312 = *引用该族的文件数*，**非**证据树规模；本叶实测 = 1,538 文件 / 112,488,334 B（与组级契约 §0-B1 预期逐值相等）。差异已记录，**未因此停族、未动该树**。

## 冻结件清单（3 件 · 逐字节复制 · sha256 逐件复核一致）

| # | 文件 | sha256 | bytes |
|---|------|--------|-------|
| 1 | `spec.md` | `B7C32263CCA3B78553586D1AB3DEFDF7038FB08299269511D82C7F58A28027E1` | 68022 |
| 2 | `tasks.md` | `166AE5458ADC1B29E85E3BF723D6796A364A8C7E44CFFD29253F08653EB22EBF` | 30688 |
| 3 | `checklist.md` | `49B2C96036B8582B147D55A6348744F1DDB2812ADA2902BFE7F53E218D4C59C8` | 37230 |

合计 135,940 B。

## 路由（活力登记）

- 子 task 台账 → `anchor-purification/W3_ledger_fragment_batch3_C2.md`（待 Homura 合并进 ANCHORSHISTORY）
- 残余 / 挂起 → 同片段 §二
- 迁移路由 → `ANCHORSHISTORY.md §三`（归档路由总表）
- 族级指针桩 → `.trae/specs/f13-infra-sweep/README.md`（族级说明 + 原文件清单与 sha256）
- 映射表引用 → `f24-dual-channel-suite/ledger/semantic_map.md` 29 处 `f13-infra-sweep` 命中（28 指向本族证据树 + 1 散文），**目标未移动 ⇒ `new = old`，零改指**（semantic_map 受 f24-golden 20+ 处 sha pin，禁改，详见台账片段 §三）

## 回退

从本区逐字节复制回原位即完成回退：`branches/f13-infra-sweep/<file>` → `.trae/specs/f13-infra-sweep/<file>`；指针桩（3 同名桩 + `README.md`）删除即还原。

## 说明

- 原文保真：本区 3 件为源文件逐字节副本，sha256 逐件复核一致（见上表与 `_SHA256_manifest.json`），读回二遍一致。
- 冻结顺序：复制 → sha256 逐件对账（3/3 OK）→ 复核读回（第二遍 sha + 逐字节比对一致）→ 再盖指针桩。
- **证据域不折**：`documents/f13-infra-sweep/**` 原位保留、未迁未改、未加注；`f24-dual-channel-suite/ledger/semantic_map.md` 零字节改动（事后 sha 断言 == `5D26E63D794705D4FF2EA6A96BD0CB385AFBE473F02BDF4F926D829CACDC4B0A`）。
