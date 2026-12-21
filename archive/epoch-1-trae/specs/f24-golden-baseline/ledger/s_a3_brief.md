# S-A3 · A1 残余 → V-GB-2 卷宗叶 · brief

> **角色**：S-A3（A1 残余 → V-GB-2 卷宗叶）。**只做静态证据整理与裁决包，不跑 live、不改产品码、不替人类裁决。**
> **日期**：2026-11-07｜**状态**：**未闭合 / 待人类 V-GB-2 逐条裁决**；不宣称 A1 / GB1 / C-GB-1 闭合，不启动 GB2。
> **四锚已读**：`f24-golden-baseline/{spec,topology,tasks,checklist}.md`（2026-11-07，逐份读原文）。
> **规划三问**：Q1=否｜Q2=否（单闭合静态整理）｜Q3=否（只读/追加证据，不改不可逆面）｜定档=L0（按既定 brief 执行）。
> **写面（已守）**：`test_reports/f24gb/channelA/static/final/**` + 本文件；**未写** `current-note.md` / `public/**` / 产品码 / rules / 根 `AGENTS.md`；**未改** `numbers_a1_final.json` 与任何旧证据；**未跑 live/注入/dev**。
> **唯一入口**：静态复算经 F40 `test_reports/_harness/test_entry_adapter.py`；未直跑测试作闭合证据。

---

## (1) 工程过程

1. 读齐四锚原文（spec/topology/tasks/checklist）+ `ledger/a1_final_brief.md` + `final/{numbers_a1_final.json,known_diffs_final.md,reuse_gate.json,gate_selftest.json,env_fingerprint_final.json,contract_hashes.json}` + `ledger/resource_opt_brief.md` + `resource_opt/results.json` + `s5-finalization/topology.md §16`（落地版）+ `ledger/r9_classification.md` + `ledger/wave2_ledger.md` + Fva2B3 测试原文 + s0601 草案头。
2. 编写 `final/vgb2_static_audit.py`（非测试静态复算：重算 totals / 复用门集合 / 门判红先证 / L1-g 135 对账 / 契约 digest / env / typecheck 冷暖 / resource_opt 冷暖与 L1-g 峰值；不判产品红绿）。
3. **经 F40 运行静态复算**：`--script final/vgb2_static_audit.py --case-id vgb2-static-audit --case-timeout-s 60 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30` → **PASS，wall 0.564s，33/33 checks**，证据 `final/vgb2_evidence/**`。
4. 产出 `final/vgb2_dossier_20261107.md`（V-GB-2 逐条裁决包）+ 本 brief。

---

## (2) 交接状态

| 项 | 值 |
|---|---|
| 本叶任务 | **已完成（静态卷宗）** |
| A1 | **未闭合**（2 intentional FAIL + typecheck web 冷构建 BLOCKED + L1-g 口径残余） |
| V-GB-2 | **卷宗就绪，待人类逐条裁决** |
| GB2 | **未启动**（不由本叶启动） |
| 静态复算 | **PASS（33/33）**，wall 0.564s |

**V-GB-2 可裁决条目数 = 6**（主条目 3 + 附属登记 3）：

| # | 条目 | 六值 | 是否阻塞 GB2 live | 推荐（非裁决） |
|---|---|---|---|---|
| VGB2-01 | intentional-red 2（Fva2B3 `FV-2a`/`FV-2b`；s0601 缺 `unknown→running`） | FAIL（known/intentional） | 否 | 接受 known-red 带入 + 启动 s0601 修复 |
| VGB2-02 | typecheck web 冷构建 BLOCKED（暖 PASS） | BLOCKED（冷）/ PASS（暖） | 否 | 暖增量 cache 为主路径 + 冷构建残余接受（不申 2G） |
| VGB2-03 | L1-g 135 未全量重跑（129 复用 + 2 重跑 + 4 R9） | FAIL（1 文件）/ 全覆盖 | 否 | 接受 135 全覆盖口径 |
| VGB2-04 | 复用门 26/26 + 时间戳门（≤6h，约 14:16 过期） | PASS（生成时） | 否 | 接受门判；下一波/V-GB-1 前重跑门判 |
| VGB2-05 | D-T2 adapter exit / STALL 口径（L1-a-3/5/6/7/8） | 测试装置残余 | 否 | 接受（非产品红） |
| VGB2-06 | D-T3/D-T4 卫生（f24 txt 污染；pyguards flake） | 卫生残余 | 否 | 接受并登记 |

> **阻塞口径**：6 条**均不阻塞 GB2 live 执行**；其中 **VGB2-01 / VGB2-02 / VGB2-03 阻塞「A1 静态全绿 / C-GB-1」**——A1 只能以「人类逐条接受残余」口径进入后续，不能以「零红」口径闭合。

---

## (3) 最终结果

### 3.1 三类主残余（详见卷宗 §一–§三）

1. **intentional-red 2**（Fva2B3 `FV-2a`/`FV-2b`）：契约 `subagent_state.schema.json` 缺 `unknown→running` 边；契约层 `isLegalTransition=false`（正确红证据）+ 运行层 `ingestMadokaStatus(running)` 自 unknown 静默 no-op。修复 = **s0601 补边（MINOR add-only）+ 镜像/测试同步**；owner = 模块4/模块0（契约）+ 模块8/渲染层；不修风险 = restored 块运行态在委派区可能显示为非运行态（UX/观测偏差，不涉核执行）。
2. **typecheck web 冷构建 BLOCKED**：冷最好 **1510.5 / 1537.9MB**（总超 1536 约 1.9MB；活集近物理边界）；暖增量 **1056–1269MB PASS**（本轮 L0-e-web 暖跑 1068.8/1096.3，1536 例外 ref `USER-20261107-RSS-1536`）。2G **未获批**（GN-004 D 审查 `ses_e4caaab1cffeZ4JpSmuUGPCLAT` = 警示放行、当前不同意永久 2G）。推荐 **暖 cache 主路径 + 冷构建残余接受**；若冷构建为硬门槛 → 2G 专项（一次性诊断）或分段工程。
3. **L1-g / 复用门残余**：135 = 129 门复用 + 2 重跑（R4/R5）+ 4 经 R9（3 stale 转绿 + 1 intentional 红文件）= **134 PASS / 1 FAIL / 0 BLOCKED**（非全量重跑，但逐文件有归属）；复用门 **26/26 REUSE**（env + 契约 digest `0F18FF24…35EB`（44 files）+ ≤6h + 写面不交叠，门判红先证 4 RED/3 GREEN all_ok）。**时间戳门约 2026-11-07T14:16:49+08:00 过期**，下一波/V-GB-1 前须重跑门判。

### 3.2 数字链（复算确认）

- 34 片/腿 = **32 PASS / 2 FAIL / 0 BLOCKED / 0 UNDECIDABLE / 0 STALL / 0 TIMEOUT**；2 FAIL 同根（Fva2B3 2 intentional）。
- 复用门 26/26 REUSE；契约 44 files / digest 稳定；env fingerprint 与 f24 baseline 一致。

### 3.3 已消解（不计残余，保留失效条件）

R7 / R8（暖）/ L0-a / L2-c-1 / L1-a-1 / L1-e-1 经 A 类修复 + F40 重跑已转 PASS；原 14 BLOCKED 已全部降为非 BLOCKED。

### 3.4 证据索引

- V-GB-2 卷宗：`test_reports/f24gb/channelA/static/final/vgb2_dossier_20261107.md`
- 静态复算结果：`.../final/vgb2_static_audit_result.json`（all_ok=true，33/33）
- F40 复算证据：`.../final/vgb2_evidence/**`（run 级 `summary.json` + case 级 9 件）
- 复算脚本：`.../final/vgb2_static_audit.py`

### 3.5 时间墙

- 静态复算经 F40：case 60s / whole 120s / step 30s / stall 30s；实际 wall **0.564s**；无 STALL/TIMEOUT/超墙；资源门 avail 16780.2MB（≥6144）；适配器 RSS 远低于 1024MB；无 orphan。
- 未跑 live / 注入 / dev；未执行 >5min 操作。

---

## (4) 不宣称 / 待人类

- **不宣称**：A1 闭合、GB1 闭合、C-GB-1 达成、V-GB-2 已裁决、可进人类活测。
- **待人类裁决**：VGB2-01..06 逐条（接受 / 修复 / 暂缓）；2G 是否申请；s0601 是否启动。
- **不替人类裁决**：本 brief 与卷宗只给选项与推荐，最终由人类 V-GB-2 逐条裁定。
