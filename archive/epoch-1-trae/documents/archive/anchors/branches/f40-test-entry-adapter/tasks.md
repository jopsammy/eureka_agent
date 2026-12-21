# F40 测试入口适配器 —— 执行面（tasks.md）

> **锚点**：任务四锚之执行面。执行 = 批次 / `[P]` 组 / 三值状态 / 台账 / 顺序 / 回退点；结构与契约见 `topology.md` / `spec.md`，证据映射见 `checklist.md`。
> **层级**：group lead（中层）维护；叶不越级宣称闭合。
> **状态**：未闭合。

---

## 一、批次计划

| 批次 | 节点 | 角色 | 动作 | 依赖 | `[P]`组 | 时限 | 产出 |
|---|---|---|---|---|---|---|---|
| **T0** | W0 | group lead | 冻结四锚 + note + 变更文档 + s0401 闸门 | — | — | — | `.trae/specs/f40-test-entry-adapter/*`、`.trae/documents/20261107_模块0_测试入口适配器.md` |
| **T1** | W1 | writer 叶（`general`） | 实现 `test_entry_adapter.py` + `README.md`；跑 `--self-test` | T0 | — | 自测 <60s | `test_reports/_harness/**`、`test_reports/f40_test_adapter/self_test/**` |
| **T2** | W2 | GN-004 | 独立审四锚原文 + 代码 + 自测证据 | T1 | — | 只读 | `test_reports/f40_test_adapter/gn004/**` |
| **T3** | W1b → W2b | writer 叶 + GN-004 | 若有 HARD/SOFT_BLOCK：修复 → 重审 | T2 | — | 修复后自测 <60s | 同上 |
| **T4** | W3 | trial 叶（`general`） | 用 adapter 跑 T1/T2 试用；落证据 | T2（无硬阻断） | — | 单次 ≤300s | `test_reports/f40_test_adapter/trial/**` |
| **T5** | W4 | GN-004 | 终审（含 trial 证据） | T4 | — | 只读 | `test_reports/f40_test_adapter/gn004/**` |
| **T6** | W5 | group lead | 验收整合、残差、台账、汇报（不宣称闭合） | T5 | — | — | 本目录 + 汇报 |

> **串并行结论**：全链路**串行**。理由：单一核心 artifact（adapter）+ 审查/试用消费同一版本 + 修复回路改变 artifact；并行 trial 会在待修版本上产生无效证据。无 `[P]` 组。
> **资源纪律**：适配器自身 spawn 前 `avail >= 6144MB`；运行中 RSS ≤1024MB；单次自测/试用 ≤300s；无进展 30s 停；超墙/卡死 = 停手 + 保留 partial + 返回闸门包。

---

## 二、三值状态

| 节点 | 状态 | 备注 |
|---|---|---|
| T0 | 已完成 | 四锚 + note + 变更文档已落盘；s0401 = ALLOWED |
| T1 | 已完成 | writer 交付；group lead bootstrap 验收通过（自测 7.312s，无 orphan） |
| T2 | 已完成（警示放行） | GN-004 R1 无 HARD/SOFT_BLOCK；8 soft + O5 转 R1b |
| T3 | 已完成（R1b 复核通过；R1c 补 S12） | FIX-1~5 + R1 soft + O5 + N-1~N-4 已收口；self-test 9.567s / 15 场景 |
| T4 | 已完成（待 R2 终审） | trial 3 runs / 4 cases 全 PASS；证据 `trial/**` |
| T5 | 已完成（警示放行） | R2 无 HARD/SOFT_BLOCK；C1–C12 成立 |
| T6 | 已完成（汇报） | group lead 汇总；不宣称闭合；待主线程 AGENTS 强化 |

---

## 三、Subagent 执行台账（rules-0 §四-11）

| 阶段标签 | `[P]`组 | `subagent_type` | 预期产物 | `actual agent id` | 第二落点 | 组级包 / 组级 owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| T1-W1-writer | — | `general` | adapter + README + self_test 证据 | `ses_e4e38dbd2ffegchHeHSxNJjG5n` | `test_reports/f40_test_adapter/self_test/**` | 组级契约 = 四锚；owner = group lead | R1：回到 T0 契约，group lead 重派/接管 | 已完成（group lead 验收通过） |
| T2-W2-gn004 | — | `GN-004` | GN-004 R1 审查结论 | `ses_e4e2d66e5ffeKFWstXFgHq0mkh` | `test_reports/f40_test_adapter/gn004/R1_review.md` | 组级包 = 四锚 + 代码 + 自测证据 + group lead 验收；owner = group lead | R2：HARD/SOFT_BLOCK → T3 | 已完成（R1 警示放行；无 HARD/SOFT_BLOCK） |
| T3-W1b-writer | — | `general` | 修复后的 adapter + 自测证据 | `ses_e4e38dbd2ffegchHeHSxNJjG5n`（同会话续接；`retry_count=1`，`failure_reason=group lead acceptance FIX-1~5`） | `test_reports/f40_test_adapter/self_test/**` | 组级包 = group lead 验收 FIX 清单；owner = group lead | R1 | 已完成（FIX-1~5，自测 7.312s） |
| T3b-W1c-writer | — | `general` | R1 soft + O5 修复 + 自测 | `ses_e4e38dbd2ffegchHeHSxNJjG5n`（同会话续接；`retry_count=2`，`failure_reason=GN-004 R1 soft findings + O5`） | `test_reports/f40_test_adapter/self_test/20261106T171712Z_30396/**` | 组级包 = `checklist.md §九`；owner = group lead | R2 | 已完成（S10a/S10b/S11 + O5；8.934s） |
| T3c-W2c-gn004 | — | `GN-004` | R1b 复验结论 | `ses_e4e21ca2bffePuwLh9puOtSxrG` | `test_reports/f40_test_adapter/gn004/R1b_review.md` | 组级包 = R1 soft 关闭证据；owner = group lead | R2 | 已完成（R1b 警示放行；8 soft + O5 全关闭） |
| T3d-W1d-writer | — | `general` | S12 + N-2 文案 + N-1/N-3 文档 | `ses_e4e38dbd2ffegchHeHSxNJjG5n`（同会话续接；`retry_count=3`，`failure_reason=R1b N-1~N-4`） | `test_reports/f40_test_adapter/self_test/20261106T172321Z_28704/**` | 组级包 = N-1~N-4；owner = group lead | R2 | 已完成（S12；9.567s / 15 场景） |
| T3-W2b-gn004 | — | `GN-004` | 硬阻断重审结论（条件触发） | 待回填（启动后填入真实拉起ID） | `test_reports/f40_test_adapter/gn004/**` | 组级包 = 修复证据；owner = group lead | R2 | 未开始（条件触发） |
| T4-W3-trial | — | `general` | trial 证据 | `ses_e4e1c01d4ffewPa7Jd4qZ4a47g` | `test_reports/f40_test_adapter/trial/**` | 组级包 = adapter v_final + 自测证据；owner = group lead | R3：回 T3 修复 → T2b 重审 | 已完成（T1/T2/T3 全 PASS；4 case） |
| T5-W4-gn004 | — | `GN-004` | 终审结论（含 trial） | `ses_e4e1a9f3effeFVNa8Nd6xtjbs0` | `test_reports/f40_test_adapter/gn004/R2_review.md` | 组级包 = 自测 + trial 证据；owner = group lead | R2 | 已完成（警示放行；C1–C12 成立） |
| T0/T6 内联 | — | 主线程（非subagent） | 四锚 / 验收 / 汇报 | — | `.trae/specs/f40-test-entry-adapter/**` | — | — | 已完成（汇报；不宣称闭合） |

> **lineage 规则**：同阶段重开时，新 `actual agent id` 必须保留前驱 ID 作为 `previous_id`，并追加 `retry_count` / `failure_reason`。
> **回填时机**：首次看到 `task` 工具返回的 `task_id` → 立即逐字回填本表 + note。

---

## 四、执行顺序与检查点

1. **CP0**：T0 四锚 + note + 变更文档落盘；s0401 判定 `ALLOWED`。
2. **CP1**：T1 writer 交付；group lead 做 bootstrap 验收（`python -m py_compile` / `--help` / 自测 summary / 证据目录齐备 / 无 PIPE 检索）。
3. **CP2**：T2 GN-004 结论；有 HARD/SOFT_BLOCK → T3，否则进 T4。
4. **CP3**：T3 修复后重审通过（若触发）。
5. **CP4**：T4 trial PASS；检查 `orphans = []`、`wall_violation=false`、写面合规。
6. **CP5**：T5 终审无硬阻断。
7. **CP6**：T6 group lead 汇总；只报「可进入主线程 AGENTS 强化」或「未闭合 + 残差」。

---

## 五、失败与回退

| 情形 | 处置 |
|---|---|
| writer 实现失败 / 自测红 | 回到 T0 契约；group lead 重派 writer（记录 lineage）或接管（留痕）；不得放宽自测 |
| GN-004 HARD/SOFT_BLOCK | 修复 → 重审，直至无硬阻断；不得自行判定 SOFT_BLOCK 无效 |
| GN-004 不可用 | rules-0 §8 降级：人类知悉 + 人工 checklist + 文档标注；不得伪装已执行 |
| trial 失败 | 回 writer 修复 → GN-004 重审 → 重试 trial |
| 超墙 / 卡死 / 资源门失败 | 立即停手、保留 partial 证据、返回闸门包；不得硬等 |
| 写面越界 | 立即停手；该产物作废；按 §4.2 / §4.1 边界纠正 |

---

## 六、时间墙（对本次工作自身）

| 任务 | 墙 | 判据 |
|---|---|---|
| writer `--self-test` | 总时长 <60s（用户硬要求） | `summary.json` + `time_wall.json` |
| 单次 adapter 运行（自测/试用） | ≤300s | `result.json.wall_actual` + `wall_violation` |
| 无进展 | `stall_s`（自测缩小值 / 正式默认 30s） | `status=STALL` 落证据 |
| 超墙 / 卡死 | 立即停手 + partial + 闸门包 | 汇报中显式标注 |

---

## 七、2026-11-08 H 裁决登记与 W7-5 残余排期（append-only）

> **性质**：执行面登记。**不跑 live / 不跑测试 / 不改根 AGENTS/current-note**。口径见 `spec.md §十四`；结构见 `topology.md §九`；证据映射见 `checklist.md §十`。

### 7.1 H-1..H-8 落账

| ID | 裁决 | 本批动作 | 三值 |
|---|---|---|---|
| **H-1** | 接受签收 | G1–G6 **接受**；**G7 签收记录待**（不代签） | G1–G6 已接受 / G7 待人类 |
| **H-2** | 签收，全局强制 | 登记 §4.10/§4.13/§4.16 条款正式全局强制；文本已上提；不改根 AGENTS | 已登记 |
| **H-3** | A | 只阻一级事故（集群卡死）；root 只报告、不自动清扫；不实现 B/C | 已定形 |
| **H-4** | C | 默认 `BLOCKED(resource_unverifiable)`；`--allow-unknown-avail`→`degraded=true`；随 N3 | 已定形 |
| **H-5** | A | **不设全局 B0/B1 迁移批次门**；各 owner 就地适配；F40 不扩权 | 已定形 |
| **H-6** | N0 | N0 立即；Windows-only；非 Windows = `BLOCKED/UNDECIDABLE`；N1–N3 后置 | 已定形 |
| **H-7** | R2 非 F40 | `.eureka/skills/**` mtime 非 F40；写者不可判定；不假装坐实 | 已登记残余 |
| **H-8** | 统一更新 | **待主线程 closeout**（`173336Z_31060`=8.635s；根 AGENTS `9.567→8.635`；R2-N2 终态；只改引用） | 待主线程 |

### 7.2 W7-5 残余排期

| 项 | 口径 | 排期 | 状态 |
|---|---|---|---|
| 现有脚本迁移 | H-5 就地适配 | W7-5（按支线） | 未开始 |
| CI 强制拦截 | 未裁决 | W7-5 / 后续 | 未开始 |
| 非 Windows（N1–N3） | H-6 N0 立即；N1–N3 后置 | 后续按需 | 后置 |
| O4 | H-3=A 只保一级事故 | W7-5 按需 | 残余（R2 接受） |
| O6 | H-4=C 默认 BLOCKED / 显式覆盖 | 随 N3 | 残余（R2 接受） |
| O8 | H-7 非 F40 | 另立取证（如需） | 残余 |

### 7.3 未落 / 不宣称

- **G7 人类签收记录**、**H-8 主线程 closeout**、**H-2 根 AGENTS 正式强制落盘**均待人类/主线程；本叶不改。
- **不宣称** F40 全局闭合、不宣称 G7 已签收、不宣称迁移/CI/非 Windows/O4/O6 已完成。
- 接受 ≠ 闭合；签收意图 ≠ 已落签收记录；残余登记 ≠ 残余关闭。
