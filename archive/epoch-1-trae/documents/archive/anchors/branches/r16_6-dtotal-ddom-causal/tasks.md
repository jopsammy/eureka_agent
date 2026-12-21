---
task: r16_6-dtotal-ddom-causal
type: tasks（执行面：批次/[P]组/三值状态/台账/顺序/回退点）
created: "2026-11-19"
---

# R16.6 · tasks

## 任务表

| 任务 | 节点 | 内容 | [P]组 | 状态 |
|---|---|---|---|---|
| A0 | lead | 四锚 + H-2/H-5/H-T/H-8/H-O/H-6/H-C2 登记 + offset 69 领用 + 组级口径冻结 | — | 已完成（bridge 改 8780 并登记修正） |
| A1 | N-harness | harness 改造：`r16_5/_harness` → `r16_6/_harness`（offset 69 / tag dev-69 / arm roots / PAINT-IND + INSTR 插桩 / B1a·B1c·B1d·B1e·storm 编排）+ redfirst + selftest | [P-A] | 已完成（redfirst/selftest/fixture_arm_selftest 全 ok） |
| A2 | N-c2 | C2 default-OFF 实现（3 文件指定区段）+ 逐文件登记 + 单行回滚 + 类型检查 | [P-A] | 已完成（readback 7/7；typecheck 新增错误 0） |
| A3 | N-fixture | 代表树 fixture（产品实际多子会话树；`label_count>1`/`node_count≥10`；三元指纹）+ 2-node 对照 | [P-A] | 已完成（rep: 6 子/12 节点/depth3；micro: 2 节点） |
| B0 | lead | 共享 owner 前后核对 + 资源门 + stack provision/start | — | 已完成（隔离栈可启动；共享 23336/8770 崩溃后 DOWN，未启动） |
| B1a-p | lead | 2-node micro 7+7 pilot（验器） | — | 已完成：attempted 21 / valid 14（OFF 7 / ON 7）；identity max 0.0ms |
| B1a | lead | C0-OFF vs C0-ON，代表树 21+21，交错 + `order_index` | — | **BLOCKED**：5 attempted / 0 valid（representative_tree_anchor_ui_zero） |
| B1b | lead | 代表树 C0-OFF n≥21；与 2-node 差 ≤10% 或声明外推边界 | — | **UNDECIDABLE**（无代表树 valid；H-T 门 PASS：node 12 / label 6） |
| B1c | lead | invalid 分层 | — | 部分：micro pilot 7 invalid 已分层；代表树无 invalid |
| B1d | lead | PAINT-IND（C0-OFF 21）；H-A/H-B；post-MO 224.7 | — | **NOT_RUN**（依赖代表树链）；pilot post-MO gap ≈227.6ms 仅观察 |
| B1e | lead | C2 vs C0 paired（7→21） | — | **NOT_RUN** |
| B1f | lead | INSTR（随 B1a/B1e） | — | **NOT_RUN**（instr_off 语义证据仅有） |
| ST | lead | C0 storm 21（独立池） | — | **NOT_RUN** |
| A4 | lead | REPORT/BASELINE/DECOMP/CAUSAL/GATE + 实施记录 | — | 已完成（GATE=UNDECIDABLE，R17=NO_GO） |
| A5 | GN-004 | 独立观察（输入，非闸门） | — | 未启动（无代表树有效产物可观察） |

## subagent 执行台账

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包/owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| A1 | [P-A] | general | `test_reports/r16_6/_harness/**` + redfirst.json + selftest | `ses_e0e0dc574ffeiXgG1KwF8thIa1` | 本 tasks.md + note.md + `r16_6/_harness/README.md` | harness 契约（lead 冻结） | A0 | 已完成（含续接：fixture 臂 rep/micro） |
| A2 | [P-A] | general | C2 default-OFF 三文件 + 登记表 + 回滚说明 + typecheck | `ses_e0def0e80ffeeXOBgaAVRNKNGe` | 本 tasks.md + note.md + `r16_6/arms/C2/impl_registry.md` | C2 契约（lead 冻结） | A0（降级 trace + UNDECIDABLE） | 已完成（未采样） |
| A3 | [P-A] | general | fixture 数据 + 三元指纹 + `fixture/README.md` | `ses_e0de0e927ffe3bAsqas3Je4aDI` | 本 tasks.md + note.md | fixture 契约（lead 冻结） | A0（B1b BLOCKED） | 已完成（真实树，非合成） |
| A5 | — | GN-004 | 独立观察反馈 | 待回填（未启动：无 live 产物可观察） | note.md 审查记录区 | — | — | 未启动（BLOCKED） |

> 台账纪律：`actual agent id` 只填 task 工具返回的 `task_id`（`ses_...`）；禁止状态描述替代；缺失写「缺失 + 原因」；主线程内联任务写「主线程（非 subagent）」。

## 顺序与依赖

1. A0 完成 → [A1 ∥ A2 ∥ A3]。
2. A1 完成 → B0（provision/start/preflight）→ B1a-p（micro pilot）。
3. A3 完成 → B1b（代表树）。
4. A1 + A3 → B1a（C0-OFF/C0-ON 21+21 交错）。
5. B1a 门（paired ≤15ms）→ B1d（PAINT-IND 21）→ 门（≤15ms/≤5%，≥90%）。
6. B1d 门 + A2 → B1e pilot 7 对 → gate 预检 → 21 对 clean。
7. B1c 在全部 invalid 定型后执行（只读分析）。
8. ST（storm）独立池，在 B1e 之后或并行于分析（不与 clean 混算）。
9. A4 → A5 → 残差登记。

## 三值/四值状态口径

- 每个采样点：`PASS / FAIL / BLOCKED / UNDECIDABLE`。
- 器械自检不成立（MO 命中 0 / commit 未观测 / terminal ingress 0 / owner 不一致）→ 该案只能 `UNDECIDABLE`，不得报产品红/绿。
- `BLOCKED` 必须带 reason（approval / resource / ownership / fixture / shared_owner_drift）。
- invalid 不计入分母；报告 attempted/valid；不 retry 同号。

## 停手点

- A1 redfirst 红不成立（判据恒真）→ 停，修判据。
- A2 开关 OFF 非零语义差 → 停 C2。
- B1a paired 差 >15ms → OFF 为产品基线，ON 只作对照（不失败，但断言口径改写并留痕）。
- B1d 失败 → paint 标 `UNDECIDABLE`；post-MO 只作嫌疑。
- 资源门 / 共享 owner 漂移 → `BLOCKED` + 清场。
- 任何 >5min 单轮未获人类授权 → P0 停手上报。
