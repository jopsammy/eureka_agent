# S5-PARALLEL · R13.5 live 窗口旁路静态收口批（2026-11-13）· 组级契约

> **角色**：group lead（中层）。本组只做「不抢 R13.5 live 窗口」的静态 / 收口材料。
> **性质**：执行级证据 + 归因 + 候选登记 + 人类门材料。**不含任何闭合声明**；三值以各支线四锚 / note 原文为准。
> **组级契约冻结时间**：2026-11-13 07:39:38（本机）。叶不得自行放宽本节任一条。

---

## 〇、硬约束（违反即停手，不得自裁放宽）

1. **不启 dev / 不跑 live / 不跑 CDP / 不跑 550k / 不占 R13.5 实例端口段（51 号 offset：5224/9384/23384，且当前实测 FREE，仅表示未占用，不代表可领用）**。
2. **不碰共享核 4096 / 共享桥 8770 / 人类 Cherry 23333**：只读快照允许，禁止重启 / 停止 / 替换 / 写 `/config`。
3. **不改** F34 产物、`r12_equiv3/**`、任何 `_freeze/**`。
4. **不直写** `public/**`；V2 五件保持 `awaiting_human`，只读复核治理状态。
5. **不改** `modules/**` 产品代码、`.trae/specs/**` 四锚正文、`.eureka/**`、`current-note.md`、rules、根 `AGENTS.md`。
6. **一切测试执行（含静态 pytest / 脚本复算）必须经唯一入口** `test_reports/_harness/test_entry_adapter.py`；禁止直跑探针产生闭合 / 归因证据。
7. **代码级时间墙**：单案 ≤120s、整轮 ≤300s、单步 ≤30s、stall ≤30s、RSS ≤1024MB（重载例外须人类审批，本组不申请）、avail ≥6144MB；超墙 = 第一等工程事故，停手留证上报。
8. **写面**：仅 `test_reports/s5_parallel_20261113/**`；支线 `note.md` append 由**组 lead 统一执行**（叶不得直接写 note）。
9. **不宣称**任何支线 / 检查点 / S5 闭合；不得以「接受 / 知悉」替代「闭合」。

---

## 一、组级共享基线与口径

| 项 | 冻结值 |
|---|---|
| 三值（闭合态） | `已闭合` / `未闭合` / `当前不可判定` |
| 四值（机测结论） | `PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`（`BLOCKED`/`UNDECIDABLE` 不得写成产品红/绿） |
| 器械自检 | 每案须证明「观测动作确实发生」（锚点命中 >0 / 进程或端口 owner / 注入可检索） |
| 红先证 | 新增或修改判据必须两跑制：RED=期望 AssertionError，GREEN=正向通过；记录可复算命令 |
| 归因分类 | `D-T1` 判据 oracle 缺陷 · `D-T2` 器械缺陷 · `D-T3` fixture/环境 · `D-T4` flake/负载 · `D-T5` stale/契约漂移 · `P-*` 真实产品缺陷 |
| 证据粒度 | 最小连续 `file:line` / `log:line` / 产物路径；禁「可能 / 疑似」式结论（证实 / 证伪 / 当前不可判定三选一） |
| 上游材料 | 2026-11-13 04:00 批 `test_reports/s5_global_20261113/**` 为**待复核声明**，不是基线真值；本组须独立重导出 |
| 环境快照 | `environment.json`（组 lead 采集；叶不得沿用旧 PID，如需新窗口须重采） |

---

## 二、叶与交付物（写面隔离）

| 叶 | 任务 | 写面 | 必交产物 | 验收 |
|---|---|---|---|---|
| E1 f38 扩张分析 | 84 registry 全量分类；28→可扩张项；0 新增的根因与解锁条件 | `f38_expansion/**` | `REPORT.md`、`registry_matrix.json`、`expandable.json`、`verify.log` | 84 全可寻址；RT-H0-04 判定未变；无 probe→fixture 冒充 |
| E2 f24 归因 | 独立重导出 31 条静态执行；2 FAIL / 4 BLOCKED 归因（器械/判据/源码漂移）；CS-14 不放宽 | `f24_attribution/**` | `REPORT.md`、`attribution.json`、`redfirst.json`、`f40_*/**` | 先盲复算后比对上游；6 条逐条有证据；无产品红 |
| E3 f31 收口材料 | 53 candidate_static 逐项处置表；计数三源；「技术可关 ≠ CP6 已关」 | `f31_closeout/**` | `REPORT.md`、`disposition.json`、`counts_check.json` | 53 全可寻址；0 写 `opencode/**`；不代签收 |
| E4 人类门 + V2 | 44 项/129 选项材料刷新与校正；V2 五件治理状态只读复核 | `human_gates/**`、`v2_state/**` | `DECISION_SHEET.md`、`manifest.json`、`v2_state.json`、`v2_query.log` | 每项 2–4 选项 + 证据；stale 校正显式；不代裁 |

---

## 三、失败回退

- 叶失败：回到本契约 §〇 检查点；组 lead 接管或重派，不留悬空。
- 证据不足：该条标 `当前不可判定` 并登记，不得外推。
- 触碰硬约束：立即停手、保留 partial 证据、上报组 lead。
- 组回退点：删除本批目录不影响任何支线四锚（note append 为组 lead 单独步骤）。

---

## 四、不宣称

- 本组任何产物均不构成闭合 / 签收 / 裁决。
- 未执行项（live 72 / restricted 5 / 550k / f36 窗口 / f29 WP8 live / f39 WP3-5 / URSL live）维持原三值。
