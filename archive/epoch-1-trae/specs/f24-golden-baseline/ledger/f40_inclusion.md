# F40 测试入口适配器 · 黄金基线纳入条目（f40_inclusion.md）

> **结论**：**F40 是黄金基线的内置组件（baseline component），不是外部工具**。A/B/RT 三通道的正式执行、复跑、取证、闭合证据**全部经** `test_reports/_harness/test_entry_adapter.py`；适配器承担代码级时间墙、资源门、审批门与证据契约，但**不生产 oracle**。
> **人类裁决**：全部 S5 + F40 全部纳入（2026-11-07）。本文件只登记「纳入什么、如何纳入、证据在哪」，**不宣称 F40 或基线全局闭合**。
> **写面**：`.trae/specs/f24-golden-baseline/ledger/f40_inclusion.md`。未改四锚 / current-note / public / 产品码 / 规则。

---

## 一、纳入条目总表

| # | 条目 | 纳入内容 | 基线锚 | 证据 |
|---:|---|---|---|---|
| **1** | **GB-I13 唯一入口** | A/B/RT 正式执行/复跑/取证/闭合证据一律以 `test_entry_adapter.py` 为**唯一入口**；禁止直跑 `run_l*.py` / `vitest` / playwright / `probe.py` 产生闭合、委派或审查证据。直跑只可作 `--script` 或非测试静态证据。 | `f24-golden-baseline/spec.md` GB-I13；`AGENTS.md §4.13 F40` | `test_reports/_harness/test_entry_adapter.py`；本文件 |
| **2** | **GB-WALL 证据闸门** | 每案 **run 级 `summary.json` + case 级 9 件 = 10 件**，另加 `selfcheck.json` / `red_first.json` / `defects.json`；**缺一不得 PASS**；**只校 4 件即 PASS = 绕过 F40**。 | `spec.md` C-GB-7 / §5.4；`checklist.md` CP-GB-WALL / §7.4；`topology.md` GE17 | 适配器产物；`test_reports/f24gb/wall/**`（规划落点） |
| **3** | **GB-RUN 入口聚合** | runbook 必须给出适配器调用入口：`--script` / `--script-arg` / `--case-id` / `--parallel` / 审批门；offset 必须写 `--script-arg --offset --script-arg <N>`（适配器**无** `--offset` 参数）。 | `spec.md` §一 输出 6；`topology.md` GB-RUN；`tasks.md` GB-RUN | `test_reports/f24gb/runbook.md`（待产） |
| **4** | **GB-LIVE 调度** | 共享 dev 窗口的**每个 chunk** 必须经适配器；prep/inject 为调度门（不计 MIS）；单窗口串行；共享面用 SI（24096/28770），不碰共享 4096/8770。 | `topology.md` §6.2 / GB-LIVE；`spec.md` §5.2 | `test_reports/f24gb/live_window/**`（规划落点） |
| **5** | **证据契约 10 件** | **run 级**：`summary.json`。**case 级 9 件**：`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`。合计 **10 件**；另加 `selfcheck/red_first/defects` 三件。 | `spec.md` §5.4 / checklist §7.2；`tasks.md` §3.4 | `test_reports/f40_test_adapter/self_test/**`（每 case 9 件可见） |
| **6** | **审批门** | `case/whole >120s ≤300s` 必须 `--approved-overrun --approval-ref <ref>`；`>300s` 必须 `--human-approved --approval-ref <ref>`；缺审批**拒绝且不 spawn**（exit 2）。**适配器参数不替代人类对 >5min 单轮的跑前显式授权**。 | `AGENTS.md §4.13 v46 + F40`；`spec.md` GB-I6 / §5.4 | self-test S5 / S6a / S6b / S6c；`time_wall.json.approval.*` |
| **7** | **1536 重载例外** | 默认 `rss_limit_mb=1024`。**仅 cherry renderer-browser / web typecheck** 因进程树 RSS 超 1024MB 被 `BLOCKED(resource)` 时，可经**人类审批**以 `--rss-limit-mb 1536 --approval-ref <ref>` 复跑；仍须 `avail≥6144MB`、记录实际 RSS 与引用；**不得再高**；**不得把 `BLOCKED` 改写成 PASS**（复跑通过才写 PASS，失败照实写 FAIL/UNDECIDABLE）。 | `AGENTS.md §4.13 F40` 例外条；`spec.md` GB-I6 / §5.4；`checklist.md` §7.2 | `resources.json.rss_limit_mb` / `blocked_reason`；self-test S12 |
| **8** | **六值判据** | `PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`；`SKIP` 仅计划态不计 verdict；`STALL`/`TIMEOUT` **不得**写成空 / `False` / 空数组；六值→三值映射：PASS→已闭合；FAIL→未闭合；其余→当前不可判定。 | `spec.md` GB-I8；`checklist.md` §7.4 | `test_reports/f40_test_adapter/self_test/20261106T172321Z_28704/summary.json`（六值覆盖） |
| **9** | **自测（self-test）** | **15/15 PASS**，总墙 **9.567s**；场景 S1–S12（含 S2 TIMEOUT、S3 STALL、S5 审批拒绝不 spawn、S6a/S6b 审批通过、S6c 拒绝、S10a FAIL、S10b UNDECIDABLE、S11 preflight `BLOCKED(resource)`、S12 运行中 RSS `BLOCKED(resource_rss_high)`）；全部 `orphans=[]`。 | `f40/checklist.md` C1–C9；`ACCEPTANCE.md` §3 | `test_reports/f40_test_adapter/self_test/20261106T172321Z_28704/**`；保留 run `170337Z_8180` / `170439Z_28936` / `171712Z_30396` |
| **10** | **试用（trial）** | T1 `python -c print('ok')` PASS；T2 既有脚本 `check_independent_set.py --check-order` PASS；T3 `--parallel 2` 双 PASS。**4 个 case 全 PASS**，独立证据目录，`orphans=[]`，未改既有脚本。 | `f40/checklist.md` C10；`ACCEPTANCE.md` §6.1 | `test_reports/f40_test_adapter/trial/{T1_python_ok,T2_existing_script,T3_parallel}/**` |
| **11** | **GN-004 审查** | R1 / R1b / R2 均 **CAUTION-PASS（警示放行）**，HARD_BLOCK=0、SOFT_BLOCK=0；C1–C12 成立；R2 结论 = 可进入主线程 AGENTS 强化。 | `f40/checklist.md` C11；`ACCEPTANCE.md` §6/§6.2 | `test_reports/f40_test_adapter/gn004/{R1,R1b,R2}_review.md` |

---

## 二、为什么是「基线组件」而不是「外部工具」

| 判据 | F40 事实 | 结论 |
|---|---|---|
| 是否被基线判据直接引用 | **GB-I13 / GB-I8 / C-GB-7 / CP-GB-WALL / GB-RUN / GB-WALL / GB-LIVE** 均直接绑定适配器 | 内置组件 |
| 是否承载基线硬闸门 | 代码级时间墙、资源门、审批门、证据契约、六值、清理 | 内置组件 |
| 是否可被绕过 | 绕过唯一入口 = **纪律级违规**；缺 10 件证据不得 PASS | 强制组件 |
| 是否生产 oracle | **不生产**；A/B/RT 判据仍归被运行脚本 / 人类 | 入口与墙执行者，**不是 oracle** |
| 是否外部依赖 | 位于 `test_reports/_harness/`，与 A/B/RT 同仓同基线 | 非外部工具 |

> **基线纳入语义**：F40 是「三通道的总入口 + 墙/证据闸门」，与 GB-WALL 同级；**不把 F40 自身计入 A/B/RT 的产品 PASS**。

---

## 三、已落地证据与未落地项（不宣称闭合）

### 3.1 已落地

- 适配器本体：`test_reports/_harness/test_entry_adapter.py`（1800 行 / 1679 非空；SHA-256 `E7DC5DA8…E67C1`，见 ACCEPTANCE）。
- README：`test_reports/_harness/README.md`（SHA-256 `0BFE8505…A38D`）。
- 自测 15/15（9.567s）+ trial 4 case PASS + GN-004 R1/R1b/R2 CAUTION-PASS。
- 已用于本支线 GB-M1 / GB-B1 / GB-RT1 的静态审计（各自 adapter 证据在 `test_reports/f24gb/{m1,channelB/registry,redteam/registry}/**`）。

### 3.2 未落地 / 未闭合

| # | 项 | 状态 | 处置 |
|---:|---|---|---|
| U1 | F40 全局闭合 | 未做 | 待主线程 AGENTS 强化后的人类签收 |
| U2 | 既有测试脚本迁移到 native progress 协议 | 未做（迁移前仍须经适配器兼容入口） | 另批 |
| U3 | `test_reports/f24gb/runbook.md` 的适配器入口模板 | 规划落点，未产 | GB-RUN |
| U4 | `wall/**` 10+3 证据汇总与校验脚本 | 规划落点，未产 | GB-WALL |
| U5 | Windows-only / PID 复用 / detached 孙进程等残余 | 已登记为残余风险，不豁免 | 见 ACCEPTANCE §7 |
| U6 | 适配器作为 oracle | **永不成立** | 判据归脚本 / 人类 |

---

## 四、复算命令

```powershell
# 适配器自测（正式证据；约 10s，<120s 无需审批）
python test_reports/_harness/test_entry_adapter.py --self-test

# 静态审计（本支线，经唯一入口）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/coverage/audit_coverage.py `
  --case-id gb-coverage-static `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f24gb/coverage/evidence/<run>

# 证据契约检查（run 级 summary + case 级 9 件）
Get-ChildItem -Recurse test_reports/f24gb/coverage/evidence/<run> | Select-Object Name

# 审批门（>120s≤300s / >300s；>5min 另需人类跑前授权）
# --approved-overrun --approval-ref <ref>  /  --human-approved --approval-ref <ref>
# 1536 重载例外（仅 cherry renderer-browser / web typecheck，人类审批）
# --rss-limit-mb 1536 --approval-ref <ref>
```

> **纪律**：无时间墙 / 未获批超墙 / 绕过唯一入口 / 缺 10 件证据 / 只校 4 件即 PASS / `STALL`·`TIMEOUT` 写成空 = **纪律级违规或 P0**；本文件不据此宣称任何产品绿。
