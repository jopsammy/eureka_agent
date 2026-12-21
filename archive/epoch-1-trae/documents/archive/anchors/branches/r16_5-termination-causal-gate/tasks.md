---
task: r16_5-termination-causal-gate
type: tasks（执行面：批次/[P]组/三值状态/台账/顺序/回退点）
created: "2026-11-19"
---

# R16.5 · tasks

## 批次

| 批次 | 节点 | 内容 | [P]组 | 状态 |
|---|---|---|---|---|
| B0 | N0 | 四锚建立 + G1–G5 记录 | — | 已完成 |
| B1 | N1 | 启动共享核 23336 / 桥 8770；记录 owner（4096/8770/23336）；offset 领用登记 | [P-B1] | 已完成 |
| B1 | N2 | 器械改造：三度量 + C4 replay + 红先证 + selftest | [P-B1] | 已完成 |
| B1 | N3 | C1/C2 可行性（只读勘察 + 授权面 default-OFF 开关） | [P-B1] | 已完成 |
| B2 | N4 | C0 clean 21（交错起点） | — | 已完成（35/21） |
| B2 | N4 | C1 clean 21（若可用，否则 UNDECIDABLE） | — | UNDECIDABLE(needs_main_process_write) |
| B2 | N4 | C2 clean 21（若可用，否则 UNDECIDABLE） | — | UNDECIDABLE(needs_unauthorized_write) |
| B2 | N4 | storm C0 21 + storm 最终候选 21（资源不足 → 2×9 sentinel + GATE UNDECIDABLE） | — | 已完成（C0 storm 33/22；最终候选臂不存在→H-6） |
| B3 | N4 | C4 replay n=9 | — | 已完成（9/9） |
| B4 | N5 | BASELINE.csv/.md、CAUSAL.md、GATE.json | — | 已完成 |
| B4 | N5 | REPORT.md/.html + 实施记录（rules-6） | — | 已完成 |
| B5 | N6 | GN-004 独立观察 | — | 已完成（SOFT_BLOCK，见 GATE H-8 / checklist 六） |

## subagent 执行台账

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包/owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| B1-N1 | [P-B1] | 主线程/中层（非 subagent） | 共享 owner 记录 + offset 登记 | — | `.trae/specs/r16_5-termination-causal-gate/note.md` | 组级 owner = group lead | N0 | 待启动 |
| B1-N2 | [P-B1] | general | `test_reports/r16_5/_harness/**` + redfirst.json + selftest | `ses_e0f0cf186ffekJO2iEL3R8CRbd` | 本表 + note + `r16_5/_harness/README.md` | harness 基线（三度量口径） | 重跑红先证 | 已完成（redfirst all_ok；pilot 3/3 valid；cleanup PASS） |
| B1-N3 | [P-B1] | general | C1/C2 可行性结论 + 逐文件登记（若授权面可写） | `ses_e0f0cbd6bffegkd4ySvPm32XXM` | 本表 + note + `r16_5/feasibility/**` | 臂定义冻结 | 闸门包 | 已完成（C1 UNDECIDABLE(main-write)；C2 UNDECIDABLE(unauthorized files)；C4 REPLAYABLE_READONLY） |
| B2-N4a | — | general | C0 clean n=21 证据 + 逐样本 | `ses_e0eff7f9fffeqMTDbB3n3OVhBk` | 本表 + `arms/clean/**` | 采样基线 | 保留 partial | 已完成（attempted 35 / valid 21） |
| B2-N4b | — | general | C1 clean n=21（或 UNDECIDABLE） | — | 本表 + note | 臂定义 | 保留 partial | UNDECIDABLE(needs_main_process_write)（未拉起） |
| B2-N4c | — | general | C2 clean n=21（或 UNDECIDABLE） | — | 本表 + note | 臂定义 | 保留 partial | UNDECIDABLE(needs_unauthorized_write)（未拉起） |
| B2-N4d | — | general | storm C0 + 最终候选 n=21 | 同 N4a 会话（`ses_e0eff7f9fffeqMTDbB3n3OVhBk`） | 本表 + `arms/storm/**` | 采样基线 | sentinel + UNDECIDABLE | 已完成（C0 storm attempted 33 / valid 22；最终候选臂不存在，见 H-6） |
| B3-N4e | — | general | C4 replay n=9 | `ses_e0ea70f3bffeOgitPJc4WrTAWV` | 本表 + `arms/C4/**` | replay 证据 | UNDECIDABLE | 已完成（9/9 valid；`D_DOM_MO` p50 218.9；排除事件词汇） |
| B4-N5 | — | general | BASELINE/CAUSAL/GATE/REPORT/实施记录 | `ses_e0ea6eb6bffed2FIokjSqNM3Li` | 本表 + 交付物 | 交付包 owner | 不补造 | 已完成（C4 段由中层回填） |
| B5-N6 | — | GN-004 | 独立观察反馈 | `ses_e0e8cab3effeoOoRe1FMmbInIZ` | 本表 + note §(4) | — | — | 已完成（SOFT_BLOCK；无 HARD_BLOCK） |

> 台账纪律：`actual agent id` 只填 task 工具返回的 `task_id`（形如 `ses_...`），禁止填状态描述；未拉起保持「待回填」。主线程内联任务注明「主线程（非subagent）」。

## 顺序与依赖

1. B0 → B1（N1 必须先于任何 N4；N2 必须先于 N4）
2. N1 ∥ N2 ∥ N3
3. N4：单实例串行，臂间**交错**（C0→C1→C2→C0…），记录 `order_index`；切换臂先停旧臂再 provision
4. N5 依赖 N4；N6 依赖 N5

## 回退点

- B1-N1 失败 → `BLOCKED(startup)`，不进 B2
- B1-N2 red 不成立 → 修器械，重红先证
- B2 单案 STALL/TIMEOUT → 记 invalid，不 retry 同号，用 `--case-start` 续跑
- 语义不变量失败 → `FAIL(semantic)` 停手
- 单轮 >5min 未获批 → P0 停手上报
