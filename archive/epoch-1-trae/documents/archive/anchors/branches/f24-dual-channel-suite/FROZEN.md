# 冻结记录：f24-dual-channel-suite

- **族名**：`f24-dual-channel-suite`
- **冻结日期**：2026-11-24
- **授权**：人类 2026-11-24 锚点净化 Wave3（批3 · 叶 C1 执行；组级契约 `W3_group_contract_batch3.md` §0-A 为最高红线）
- **来源路径**：`d:/eureka_agent/.trae/specs/f24-dual-channel-suite/`
- **冻结区（本区）**：`d:/eureka_agent/.trae/documents/archive/anchors/branches/f24-dual-channel-suite/`
- **配套清单**：`_SHA256_manifest.json`（本目录，15 条）
- **族闭合裁定**：条件闭合（2026-10-21 人类终裁；V-f24-1/V-f24-2/V-f24-4 批准、V-f24-3 批准冻结；T3 五审警示放行 + SB-A′ 知悉；残余挂账 = B-07b / G2 UI / P5 R3/R5/R9）。

## 冻结件清单（15 件 · 逐字节复制 · sha256 逐件复核一致）

| # | 文件 | sha256 | bytes | stubbed |
|---|------|--------|-------|---------|
| 1 | `checklist.md` | `18758559532A988A7800D772B77035CC9E67B4361D28A36CBD18F0779593A5CB` | 18015 | 是 |
| 2 | `note.md` | `F5163056085D01D8634E0AB91764FB62692FC620DAF792B6B48422BE56979294` | 48416 | 是 |
| 3 | `spec.md` | `C6D8193C565B1847AA30BBEC7CDC218925E41DA5C82C6341F0D3429202E668F7` | 31113 | 是 |
| 4 | `tasks.md` | `B3BF8438C380A12EBF00FBB9AF0563B7457CBE97DBB18F3B471187895F399A90` | 34201 | 是 |
| 5 | `topology.md` | `9BF920913BD6F9A07C34374468EBE471678D3D1E9EB3477AB2B5648756D2F383` | 51374 | 是 |
| 6 | `ledger/agents_change_request.md` | `64848C9150D790EF06CDE6571B26480BCFF7C3FF83E7B74E8D5973DFE3CBF1CC` | 6291 | 是 |
| 7 | `ledger/c5_consumer_check.md` | `12430CA16A150A99F8623B92DAA93170B7E07B5B0ABF5678F6FA777E2EBD5609` | 3163 | 是 |
| 8 | `ledger/close_gap_ledger.md` | `1B9FE7138C3AC26E17815DEC707ABDEC50F1B10EE37ED9BBEB435D4EA091FC97` | 46978 | 是 |
| 9 | `ledger/coordination_boundary.md` | `8F909D1A68B7B0B41DB4F408813F0C1029224D6D180A1855FC406352A57164C8` | 19919 | 是 |
| 10 | `ledger/final_check.md` | `19F6606F4C51A33CB1A2A43AABA16588C3CD03C3999027E9DBEC88BBDF4863FC` | 10153 | 是 |
| 11 | `ledger/p2_fv2_contract_patch_draft.md` | `7BA378E8F1A13914A8D688DBC743345C38BD3DCBEE0AE1ED363F40D7E43099CE` | 26363 | 是 |
| 12 | `ledger/p4_p5_review.md` | `6412886B9ADF185C406907322B7F84B1A73114AF6903A66008AEC4500DF8397E` | 13811 | 是 |
| 13 | `ledger/reuse_index.md` | `8E3A0A73262F6A7C14CC58E96503831287462203D059FB4670CD5282AF24E078` | 41805 | 是 |
| 14 | `ledger/t3_review_log.md` | `A3C6976EC12DCA2A848DAEC0FD0C247B90182A53137B3BEF3BDDC1AA70E25C70` | 1567 | 是 |
| 15 | `ledger/semantic_map.md` | `5D26E63D794705D4FF2EA6A96BD0CB385AFBE473F02BDF4F926D829CACDC4B0A` | 104628 | **否（例外·保留原位）** |

## 例外：`ledger/semantic_map.md` 原位保留（不桩化、零字节改动）

- `ledger/semantic_map.md`（104,628 B / SHA-256 `5D26E63D794705D4FF2EA6A96BD0CB385AFBE473F02BDF4F926D829CACDC4B0A`）**不在原路径桩化**，**原位保留、零字节改动**。
- **理由**：该文件是 SHA-256 **pin 消费方**的被固定对象——`f24-golden-baseline/**` 有 **20+ 处** SHA 消费点（`Get-FileHash …/semantic_map.md` 命令 + 显式 `SHA-256 = 5D26E63D…4B0A` 登记，如 `ledger/b1_brief.md:14/139`、`gn004_t1_r2.md:44`、`gn004_t1_r3.md:42`、`gn004_t1_r4.md:42`、`s_a2_brief.md:163/170`、`semantic_map.delta.md:3/6/129/163/316/420/447/470`、`coverage_matrix.md:4/94`、`coverage_brief.md:123`、`intent_alignment.md:109`、`m1_brief.md:101`、`m1_supplement_brief.md:110`、`checklist.md:253` 等），**桩化即改 sha → 全部 pin 当场失配（断链）**。
- **本区存放的 `ledger/semantic_map.md` 仅为冻结快照，供复算/回溯**；权威活跃件仍在原路径 `.trae/specs/f24-dual-channel-suite/ledger/semantic_map.md`。
- **收尾断言**：折叠（盖 14 桩）前后两次 `Get-FileHash` 均 == `5D26E63D…4B0A`（见台账片段 §五）。

## 路由（活力登记）

- 子 task 台账 → `anchor-purification/W3_ledger_fragment_batch3.md`（lead 合并；待 Homura 合并进 `ANCHORSHISTORY.md`）
- 残余 / 挂起 → `W3_ledger_fragment_batch3.md §二`
- 迁移 / 中枢路由 → `ANCHORSHISTORY.md §三`（归档路由总表）

## 回退

从本区逐字节复制回原位即完成回退：`branches/f24-dual-channel-suite/<file>` → `.trae/specs/f24-dual-channel-suite/<file>`；指针桩删除即还原。`semantic_map.md` 从未被改动（例外），无需回退。

## 说明

- 原文保真：本区 15 件为源文件逐字节副本，sha256 逐件复核一致（首跑 + 读回二遍均全 OK），见上表与 `_SHA256_manifest.json`。
- 冻结顺序：复制 → sha256 逐件对账（15/15 OK）→ 复核读回（二遍 0 MISMATCH）→ 再盖指针桩（14 件）。
- 例外件 `semantic_map.md` 全程零字节改动（两次断言 sha 相等）。
