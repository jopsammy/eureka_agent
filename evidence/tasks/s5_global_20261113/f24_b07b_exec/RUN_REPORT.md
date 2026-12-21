# f24 B-07b 静态切片执行 · RUN REPORT（2026-11-13 本地）

> **结论先看**：31 条「可立即静态执行」**已逐条实际执行/复核**，三值 = **PASS 25 / FAIL 2 / BLOCKED 4 / UNDECIDABLE 0**。
> **本报告不宣称 B-07b 闭合，也不宣称 f24 闭合，不改 `C-f24-3` 状态。** **live 72 条与 restricted 5 条未执行。**
> 叶：f24 B-07b 静态切片执行叶（独立闭合，无下级、无子代理，故无 task_id 链）。

## 一、执行口径（硬纪律遵守）

| 项 | 值 |
|---|---|
| 唯一测试入口 | `test_reports/_harness/test_entry_adapter.py`（31 条 + 红先证 1 轮全部经此） |
| 墙 | case 120s / whole 120s / step 30s / stall 30s / **rss 1024MB** / avail 6144MB / `--parallel 1` / `--no-window` |
| 说明 | whole 取 120s（适配器审批门：>120s 需 `--approved-overrun`，本叶无人类特批，故收紧而非申请） |
| 禁触面 | 未跑 live、未启 dev/CDP、未连/未杀共享核 4096 与桥 8770/23333；未改产品码、`public/**`、`.trae/specs/**`、`.eureka/**`、`current-note.md`、rules、根 AGENTS、f34、`_freeze`、`r12_equiv3` |
| 写面 | 仅 `test_reports/s5_global_20261113/f24_b07b_exec/**`；**未发生越界写**（recalc 重定向证明见 §四） |
| 实际耗时 | 4 个 shard：read 9.92s / src 2.08s / test 26.45s / recalc 7.17s；红先证 2.64s；逐案 wall 合计 45.6s（全部远低于单轮 5min） |

## 二、三值汇总

| 三值 | 条数 | 明细 |
|---|---:|---|
| **PASS** | **25** | S-test 8（CS-05/07/08/09/11/16/17/18）+ S-read 15（D-B6-B、OB-3/6/7/11/20/25/26/28、D-T9C-2、T17-2/3/4、case35、case47）+ S-recalc 2（case22、case23） |
| **FAIL** | **2** | `CS-15`（D-T5 夹具漂移）；`case20`（**D-T1 复算 oracle 缺陷**，product_red=false） |
| **BLOCKED** | **4** | `CS-14`（resource_rss_limit）；`OB-31` / `OB-32` / `OB-33`（**src_drift**，行号漂移） |
| **UNDECIDABLE** | **0** | — |
| 合计 | **31** | — |

子型计数（按台账原分型）：S-test 10 → 8P/1F/1B；S-read 15 → 15P；S-src 3 → 3B；S-recalc 3 → 2P/1F。

## 三、关键 FAIL / BLOCKED 与归因

### 3.1 `OB-31` / `OB-32` / `OB-33` — **BLOCKED(src_drift)**（S-src 规则强制：行号漂移即停手）

| id | 台账窗口 | 实际内容 | 现源码中的对应位置（只读定位） |
|---|---|---|---|
| OB-31 | `IdeFileTree.tsx:62-76`「前斜杠严格前缀匹配」 | 62-76 为 `reveal` prop 与 F21 模块级 affected 代码 | 前缀匹配 `115`；反斜杠归一 `140-141`；盘符大小写 `158-170`；`ideTreeAncestorChain` `186`；`toPosix` 在本文件**不存在** |
| OB-32 | `U6AdjudicationCenter.tsx:300/337-339`「全局 selector 无 session 维」 | 300-339 为 styled-components 与 `isDeadlinePassed` | 组件已接收 `sessionId` prop（361）、按会话过滤（380）、`centerLevelBySessionId` 按会话存 level（371/393）；`AgentChat.tsx:1035` 已传 `sessionId={activeSessionId}` → **原登记缺陷已由 E26 修复** |
| OB-33 | `OpenCodeKernelManager.ts:207-238`「工具 enum 仅三族、无 advisory」 | 207-238 为 canonical model 读取与 kernelPort | `GOVERNANCE_AGENT_NAMES` 在 `174`；`advisory` / `skip_human_review` 已出现在治理提示词文本（413、421-427）→ **登记语义已过期** |

**归因 = D-T5（stale anchor：行号/语义漂移，测试侧台账缺陷，非产品红）**。按叶纪律「行号漂移 → BLOCKED(src_drift)，不得改产品码」，未改任何源码；定位结果已写入 `exec_logs/src_OB-*.json` 供上层重建锚点。

### 3.2 `case20` — **FAIL（D-T1 复算 oracle 缺陷；product_red = false）**

- 真实离线复算（**已重定向**，见 §四）跑出的脚本自身 aggregate verdict = **失败**，两条原因均属 oracle/器械：
  1. `len(matrix) >= 6` **结构性不可满足**：matrix 键按「轮次英文标签」而非「类型×形态」聚合，实际恒为 5 键（`direct:contract/anchor/GN-004` + `prompt:prompt(首跑)` + `prompt:prompt(补跑)`）；
  2. `chain_final_now_consistent=False`：把**归档证据的终态**与**当前账本终态**比较，历史 round（`direct:contract` 的 `execution_failed` 为 D-B4-A 已知设计内形态）必然不等。
- 另含 **9 轮 UI 注入丢失**（`final=unknown`），台账/脚本已登记为器械层（D-T2），非被测面。
- **判据级复算（不依赖该 script 的 verdict）全部通过（5/5）**：有效轮 ≥6；信封 schema 对齐（全有效轮）；状态机段序单调（`seq_monotonic`+`segment_order_ok`）；awaiting 恰 1 + 裁决后消散；**三型 × 两触发形态 6/6 覆盖**（cells=`direct:contract/anchor/GN-004` + `prompt:contract/anchor/GN-004`）。
- ⇒ 该条按「脚本 oracle 未能给出可信 verdict」记 FAIL+D-T1，**不记产品红**；建议上层把 `case20_recalc.py` 的 matrix 键与 chain 终态比较口径列入测试缺陷修复（不在本叶写面）。

### 3.3 `CS-15` — **FAIL（D-T5 测试夹具漂移）**

`modules/模块0_核适配层/test_u0_timing.py` = **8 passed / 8 failed**，全部失败同一根因：
`AttributeError: '_SubmitHandlerHost' object has no attribute '_reject_if_madoka_off'` —— 失败发生在测试自建的 fake host 内（产品 handler 调用了新增方法，fake 未同步）。
**产品红未由此单测成立**；属测试夹具/契约漂移，建议上层补 fake 方法或改成契约生成 mock（D-T5）。

### 3.4 `CS-14` — **BLOCKED(resource_rss_limit)**

`python test_reports/f13_run_suite.py module --dir modules/模块9_IDE监视宿主 run src/host/__tests__/stress/concurrency.6a4.test.ts`
F40 适配器在 2.5s 处按资源门终止：`child_rss_mb_max = 1102.66 > 1024`（采样 13.9→176→251→921→1102MB），`status=BLOCKED / reason=resource_rss_high`，`orphans=[]`（已清理）。
**未擅自放宽**：AGENTS §4.13「重载测试运行器例外」允许经**人类审批**后以 `--rss-limit-mb 1536 --approval-ref <ref>` 复跑；本叶无审批，故维持 BLOCKED，**不写成 PASS**。

## 四、写面纪律与 recalc 重定向证明（关键陷阱）

- 台账已预警：`f13_b4_*_recalc.py` 的 `save()` 默认落 `.trae/documents/f13-infra-sweep/evidence/**`（**超出 f24 写面**）。
- 处理方式：**未改产品码、未改 test_reports 脚本**；在本叶 runner（`gen_recalc.py`）中把库模块全局 `EV_ROOT` 重定向到 `test_reports/s5_global_20261113/f24_b07b_exec/recalc_out` 后再调用 `main()`（`f13_b4_lib` / `f13_b5_lib` 的 `save()` 在调用时读模块全局，故重定向生效）。
- **越界写证明**：四个 recalc 均对被读案卷目录做执行前后 (size, mtime_ns) 快照，结果 `outside_writes = []`（case20/case22/case23/case35 全为 `[]`）。
- 全程未写 `public/**`、`.trae/specs/**`、`.eureka/**`、`current-note.md`、rules、根 AGENTS、`modules/**`、cherry 源码。

## 五、器械自检 + 红先证（两跑制）

| 判据类 | RED（篡改输入，期望拒绝） | GREEN（原始输入） | 有区分力 |
|---|---|---|---|
| S-read JSON（OB-6） | FAIL | PASS | ✅ |
| S-read 文本（D-B6-B） | FAIL（去掉 `4666`） | PASS | ✅ |
| S-read 清单解析（T17-2） | FAIL（取消 ②-2 勾） | PASS | ✅ |
| S-src 窗口检测（OB-31） | PASS（合成文件把锚点放进 62-76） | BLOCKED（原文件漂移） | ✅ |
| S-recalc 判据（case20） | FAIL（改 `envelope_check.pass=false`） | PASS（criterion-level） | ✅ |
| pytest wrapper | FAIL（CS-15：8 failed） | PASS（CS-05/07 等 62 passed） | ✅ |

记录：`redfirst.json` + `f40_redfirst/REDFIRST/`（适配器 PASS，2.64s）。另：`f40_smoke/SMOKE/` 为入口连通性自检。
器械自检另有：每案证据目录含 `result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`；所有案 `orphans` 为空、`avail` 全程 ≥12.3GB。

## 六、证据完整性限制（诚实标注，未判为红/绿）

以下台账判据的子数值**无法从所引证据产物复算**，本叶只对可复算部分判绿，不做外推：

| id | 已复核 | 未能从所引产物复算（仅登记，不判 FAIL） |
|---|---|---|
| OB-6 | 复现侧 `first_page_miss_n=5`；fresh restart `5/5` 零缺席 | 汇总口径「2/11 复现 / 累计 2/16」 |
| OB-11 | `env_prep.json` 两快照 `monacoReady=0`（29→81 树节点） | 「恒 90s+」时长与「`/@fs/` 拒绝 ×10+」计数（log 中 40 条 `FORBIDDEN` 实为 §5.5 subagent 越权，不相关） |
| OB-25 | `B1-B4 全 PASS`、`165` 镜像行污染 | 「`main 1376p/8s`」不在 `j3_mdlt_result.md` |
| OB-7 | attempt1 `execution_failed` + 锚点未写；重试 `execution_succeeded`；summary 记 OB-7「空完结」 | 「无最终回复」非显式字段（未过度声称） |
| T17-2/3/4 | `converge-s45-unified/checklist.md §三` 勾签计数：场②2/4、场③2/3、场④7/11，与判据一致 | 属**文档级**复核（S-read 范围），不代表重跑底层行为 |

## 七、逐条台账

完整 31 行（子型 / 判据 / 执行方式 / 三值 / 证据路径 / wall / 归因）→ **`three_value_exec.md`**；机器可读 → **`three_value_exec.json`**；逐案原始 shard → `exec_shard_{read,src,test,recalc}.json`；逐案证据 → `f40_*/<id>/`。

## 八、未宣称 / 未执行 / 回退

- **不宣称 B-07b 闭合；不宣称 f24 闭合；不改 `C-f24-3`。**
- **live 72 条未执行**（等 R13 窗口）；**restricted 5 条（OB-12 / D-T9B-1 / D-T9H-1 / case50 / case51）未执行**，未改判。
- 回退点：本叶全部产物位于 `test_reports/s5_global_20261113/f24_b07b_exec/**`，回退 = 删除该目录（无其他写面）。
- 交上层处置的建议项：① 重建 OB-31/32/33 的 S-src 锚点（源码已演进）；② 修 `f13_b4_case20_recalc.py` 的 matrix/chain oracle（D-T1）；③ 修 `test_u0_timing.py` fake host（D-T5）；④ CS-14 需人类审批后以 1536MB 复跑（§4.13 重载运行器例外）。

## 九、产物清单

| 文件 | 用途 |
|---|---|
| `RUN_REPORT.md` | 本报告 |
| `three_value_exec.json` / `.md` | 31 条三值执行台账（机读 / 人读） |
| `exec_shard_{read,src,test,recalc}.json` | 四 shard 原始结果（含 payload / rc / wall / 证据路径） |
| `redfirst.json` + `f40_redfirst/**` | 红先证两跑制（5 类判据） |
| `f40_{read,src,test,recalc,redfirst,smoke}/**` | 适配器逐案证据（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans） |
| `gen_check_read.py` / `gen_check_src.py` / `gen_recalc.py` / `gen_run_pytest.py` / `gen_redfirst.py` / `gen_orchestrate.py` / `gen_aggregate.py` / `gen_smoke.py` | 生成器与复核器（内建 deadline / 无窗 / 只读或重定向写） |
| `exec_logs/**` / `recalc_out/**` | 逐条明细与重定向后的复算产物 |
