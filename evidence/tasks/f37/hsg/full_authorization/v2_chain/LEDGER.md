# v2_chain LEDGER（subagent 执行台账）

> 【强制召回块】本节点已逐字召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）skill；继续向下传递，未召回不得执行。
>
> 规则：`actual_agent_id` 只填 task 工具返回的**逐字 `task_id`**；缺失写 `missing/当前不可判定`。第二落点 = 本目录对应证据文件。

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包 / 组级 owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| V2-A declaration | P1 | general | extractor v1/v2 双读 + validator v2 校验 + L-10 + 测试 | ses_e0dcb6e82ffeXUFEQQvYl7S0rK | `v2_chain/evidence/A/**` | `GROUP_CONTRACT.md §1` / GL-V2 | v1 字节兼容基线（44 篇） | 已完成（叶闭合） |
| V2-A2 schema pointer | P2 | general（续接 A） | 未知/缺失 schema → `AH-SCHEMA` + `/schema` + 回归 | ses_e0dcb6e82ffeXUFEQQvYl7S0rK | `v2_chain/evidence/A/f40_*_a2/**` | `GROUP_CONTRACT.md §1.A.3` / GL-V2 | A 基线（23 案） | 已完成（叶闭合） |
| V2-B producer+views | P1 | general | real_snapshot v1/v2 双读 + claim 修复 + relations 块 + constellation 边 + 测试 | ses_e0dcb13b0ffeTEih9r57o72y7x | `v2_chain/evidence/B/**` | `GROUP_CONTRACT.md §2` / GL-V2 | `h14/g` 快照等价（oracle drift 0） | 已完成（叶闭合） |
| V2-B2 producer 收敛 | P2 | general（续接 B） | 单一来源 extractor API + 重复 supersedes / target 形态拒绝 + 复测 | ses_e0dcb13b0ffeTEih9r57o72y7x | `v2_chain/evidence/B/f40_*_b2/**` | `GROUP_CONTRACT.md §2.B.4` / GL-V2 | B 基线（oracle drift 0） | 已完成（叶闭合） |
| V2-C UI model+page | P1 | general | real_model v2 relations + 卷宗/统计真实关系 + 测试 | ses_e0dcacccdffe0g1o3kehYe8R13 | `v2_chain/evidence/C/**` | `GROUP_CONTRACT.md §3` / GL-V2 | V3.2 基线（现有 node/DOM 测试全绿） | 已完成（叶闭合） |
| V2-C2 V3.2 F40 | P2 | general（续接 C） | V3.2 组件测试经 F40 + DOM 未执行状态标注 | ses_e0dcacccdffe0g1o3kehYe8R13 | `v2_chain/evidence/C/f40_v3/**`、`C/v3_status.json` | `GROUP_CONTRACT.md §3 / §7` / GL-V2 | C 基线（66 tests） | 已完成（叶闭合） |
| V2-D fixture/audit | P1 | general | 3 篇 staging v2 + 非法 fixture + 审计前基线 | ses_e0dca7c0affeZHvCgQcmtxU7a7 | `v2_chain/fixtures/**`、`v2_chain/evidence/D/**` | `GROUP_CONTRACT.md §4` / GL-V2 | 44 篇只读基线（hash/root 记录） | 已完成（D1 闭合） |
| V2-D2 evidence run | P2 | general（续接 D） | E1–E8 端到端矩阵 + 红先证 + 迁移后审计 diff | ses_e0dca7c0affeZHvCgQcmtxU7a7 | `v2_chain/evidence/D2/**` | 同上 / GL-V2 | D1 基线 | 已完成（叶闭合） |
| V2-D3 matrix 口径 | P3 | general（续接 D） | `adapter_counts` / `judgement_counts` 分栏 + 自检 | ses_e0dca7c0affeZHvCgQcmtxU7a7 | `v2_chain/evidence/D2/MATRIX.json`、`f40_matrix_*` | `GROUP_CONTRACT.md §7` / GL-V2 | D2 证据（只读） | 已完成（叶闭合） |
| GN-004 独立观察 | — | GN-004 | v2_chain 独立观察与反馈 | ses_e0dad32e6ffedV2c6XB2d6XMWy | 本文件 + `REPORT.md §3.7` | — | — | 已完成（CAUTION-PASS；2 SOFT_BLOCK + CAUTION） |
| GL-V2 收口 | — | 主线程/lead | 独立复算 + REPORT + 四值 | — | `v2_chain/REPORT.md` | — | 各叶证据 | 证据齐备；待人类裁决 |

## 变更记录

- 2026-11-19：契约 v0 冻结；四叶并行派发并返回。
- 2026-11-19：B2 收敛（A 的单一来源 + producer 关系闸门补全）；契约 §2.B.4 补登。
- 2026-11-19 D2：E1–E8 矩阵 32 案；lead 独立复算 23/23。
- 2026-11-19 GN-004：CAUTION-PASS；SB-1（MATRIX 计数口径）/ SB-2（V3.2 直跑）经 D3/C2 收敛；C-1/C-2/C-3/C-4/C-5 登记（见 `REPORT.md §3.7`）。
- 2026-11-19 A2：未知/缺失 schema → `AH-SCHEMA` + `/schema`；lead 复算 26/26（含新 pointer）。
- 2026-11-19：既有语料漂移 `f31-architecture-audit`（evidence note.md mtime 2026-11-17、实测 `62c3…cb07` ≠ 声明 `4c58…`）登记为条件闭合；未修、未伪装。
