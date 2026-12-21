# F40 测试入口适配器 —— GN-004 独立审查（R2 终审）

> **触发类型**：T3 交付前闭合审查 / R2 最终独立审查（含 W3 trial 证据纳入 C10）。
> **审查者角色**：独立审查者（与 writer 叶 / group lead / trial 叶隔离）。**未修改任何代码 / 四锚 / note / 变更文档**；本文件为本次唯一写入物（写面 `test_reports/f40_test_adapter/gn004/**` 已授权）。
> **审查方式**：**完整独立重审**（非只看 R1b 新增项）：四锚 + note + 变更文档 + 代码全文 + R1/R1b 记录 + R1c 自测 + O5 定向 + W3 trial + group lead 验收，全部独立读取并实体复算。
> **判据正本**：本审查宪法（GN-004）+ `spec.md` §四 H1–H12 / §五 CLI 与审批 / §六 证据契约 / §七 时间墙语义与 §7.3 S1–S12 / §九 红线 / §十 C1–C12。

---

## 1. 审查对象（六字段 1）

| 类别 | 路径 |
|---|---|
| 定形面 | `.trae/specs/f40-test-entry-adapter/spec.md`（339 行） |
| 结构面 | `.trae/specs/f40-test-entry-adapter/topology.md`（213 行，含 §七 状态 / §八 假设清单 + 重开条件） |
| 执行面 | `.trae/specs/f40-test-entry-adapter/tasks.md`（92 行，含台账） |
| 证据面 | `.trae/specs/f40-test-entry-adapter/checklist.md`（182 行，含 C1–C12 / §九 soft 关闭映射 / 残差） |
| 交接件 | `.trae/specs/f40-test-entry-adapter/note.md`（182 行） |
| 变更记录 | `.trae/documents/20261107_模块0_测试入口适配器.md`（121 行） |
| 被测实现 | `test_reports/_harness/test_entry_adapter.py`（总 1800 / 非空 1679 行，SHA256 `E7DC5DA8…8BD69E67C1`）；`test_reports/_harness/README.md`（总 207 / 非空 153 行，SHA256 `0BFE8505…B53A38D`） |
| R1/R1b 记录 | `test_reports/f40_test_adapter/gn004/{R1_review,R1b_review}.md` |
| R1c 自测 | `test_reports/f40_test_adapter/self_test/20261106T172321Z_28704/**` |
| O5 定向 | `test_reports/f40_test_adapter/self_test/_r1b_o5_check2/**` |
| W3 trial | `test_reports/f40_test_adapter/trial/{T1_python_ok,T2_existing_script,T3_parallel}/**` |
| group lead 验收 | `test_reports/f40_test_adapter/group_lead_acceptance/{ACCEPTANCE.md,cli_help.txt,param_checks.txt}` |
| 历史 run | `.../self_test/{170337Z_8180,170439Z_28936,171617Z_11940,171712Z_30396,172244Z_30780,_r1b_o5_check,_r1b_o5_check2}` |

---

## 2. 读取实体（六字段 2｜独立读取，逐条列名）

**四锚 + note + 变更文档**：上述 6 份**全部读原文**（非摘要）。

**代码（全文逐段读）**：
- `test_reports/_harness/test_entry_adapter.py` 1–1800（分 5 段：1–400 / 401–850 / 851–1300 / 1301–1800）
- `test_reports/_harness/README.md` 1–207

**证据（逐份打开）**：
- R1c 自测 `20261106T172321Z_28704/{summary.json,time_wall.json,self_test.log}`；13 个 `result.json` 程序化聚合
- `S12_runtime_rss_block/evidence/01_s12_silent_sleep.py/{result,cmd,preflight,orphans,resources}.json`
- `S10a_fail/evidence/01_python.exe/result.json`、`S11_blocked_resource/evidence/01_python.exe/{result,cmd,preflight}.json`
- `S2_timeout` / `S3_stall` / `S5_approval_reject` 的 `result.json` + `preflight.json`（复核 O1/O2/O3）
- `S4_parallel/evidence` 目录清单（3 独立子目录）
- O5 定向 `_r1b_o5_check2/{summary.json,01_python/{result,cmd,preflight,orphans}.json}`
- W3 trial：`T1/T2/T3 summary.json`、4 个 `result.json`、4 个 `cmd.json`、4 个 `orphans.json`、`stdout.log`
- `group_lead_acceptance/{ACCEPTANCE.md,cli_help.txt,param_checks.txt}`
- R1/R1b 记录全文

**实体计算 / 复算（由本审查独立执行，非采信声明）**：
- SHA256：adapter = `E7DC5DA88DF0ED33881FE0694304EE966ADABC595F67B4A7463F7D8BD69E67C1`（与声明一致）；README = `0BFE85055FE0BB2885A9557E64D4F585FA5703BBE5783B7B58BBE6941B53A38D`（一致）
- 行数：adapter **1800 / 非空 1679**；README **207 / 非空 153**（与声明一致）
- 当前 `--help` 实跑：`EXIT=0`，含 `--self-test` = “run built-in S1-S12 self-test”
- 源码定向计数：`stdout=PIPE`=0 / `stderr=PIPE`=0 / `PIPE`=0 / `subprocess.run(`=0 / `shell=True`=0；`taskkill` 调用仅 L354 `["taskkill","/PID",str(pid),"/T","/F"]`
- R1c 13 case 聚合：`total_cases=13, nonEmptyOrphans=0`；状态 = `PASS×6 / FAIL×1 / BLOCKED×4 / TIMEOUT×1 / STALL×1`
- trial 4 case 聚合：全部 `status=PASS / exit_code=0 / wall_violation=false / orphans=[]`；`resolved_kind` = `exe`（T1、T3-01）+ `python`（T2、T3-02）
- 历史 run 存在性：`8180 / 28936 / 11940 / 30396 / 30780 / 28704 / _r1b_o5_check / _r1b_o5_check2` **全部存在**
- 写面窗口扫描（2026-11-07 00:40–01:40 本地）：`public/`、`opencode/packages`、`cherry-studio-v1.9/src`、`.trae/rules`、`.opencode/rules`、`.eureka/rules`、`.eureka/agents`、`.eureka/config` **零 F40 归属写入**；`AGENTS.md`（11-06 23:48:01）/ `current-note.md`（11-06 21:13:34）**均早于 F40 窗口**
- O8 器械自检：`.eureka/skills` 3 个窗口内文件内容检索 `F40` / `test_entry_adapter` / `_harness` = **0/0/0**；正控 `kongming` = **1 / 2 / 1**（证明扫描非恒零）

**未读（明示）**：f39/f24 产品代码（除作为只读 trial 目标的 `check_independent_set.py`，已读全文确认只读）、cherry 产品代码、opencode 源码——本审查对象不涉及，且属禁写面。

---

## 3. 核心证据（六字段 3｜每发现标注条件编号）

### 3.1 H1–H12 逐项

| # | 需求 | 判定 | 实体证据 |
|---|---|---|---|
| **H1** | 唯一入口文件存在、Py3/Windows 可运行 | **成立** | 文件存在；SHA256/行数复核一致；`--help` rc=0 【HC-1】 |
| **H2** | CLI 参数齐备、语义一致 | **成立** | 当前 `--help` rc=0 列出全部 20 项（19 H2 + `--allow-window`）；`cli_help.txt` + `param_checks.txt`（3 例 rc=2）【HC-1/EC-3】 |
| **H3** | `Popen` + 自有 watchdog（`time.monotonic`）为第一层墙；非 `subprocess.run(timeout=)` | **成立** | `Popen` L535；watchdog L592–628；`_start_mono` L533；deadline L609–618；全源 `subprocess.run(`=0 【HC-1/SC-2】 |
| **H4** | stdout/stderr 重定向文件，无 `PIPE` | **成立** | L528–529 / L535–543 文件句柄重定向；`PIPE` 检索 0 【EC-3】 |
| **H5** | `TEST_WALL_PROGRESS_FILE` + 文件增长计 heartbeat；无 heartbeat 超 `stall_s` → STALL | **成立** | env 注入 L531；`_progress_signature` L114–119；heartbeat L597–604；STALL L617–619；S3 实测 `STALL`/`stall_no_heartbeat:1.0s` 【HC-1】 |
| **H6** | 精确终止：仅自记录 PID 树 `taskkill /PID <pid> /T /F` | **成立** | 唯一调用点 L354；无 `/IM`/进程名/端口/路径模糊杀；S12 `kill_method=taskkill` 【SC-2/EC-2】 |
| **H7** | 超时/异常/BLOCKED/STALL 清理；`orphans` 列表；自测断言无 orphan | **成立（行为等价；O12 记观察）** | `_finalize` L714–847 覆盖所有路径；`_collect_orphans` L687–712；13/13 self-test + 4/4 trial `orphans=[]`；S7 `token_hits=[]` 【HC-1/EC-3】 |
| **H8** | `result.json` 六值 + 墙字段；聚合 `summary.json` | **成立（UNDECIDABLE 为纯函数样本，符合 §7.3 S10）** | result L828–846（含 status/reason/exit_code/wall_actual/wall_limit/wall_violation/evidence/resource/orphans）；S9 `problem_count=0`；S10a FAIL e2e；S10b 内部→3/非内部→1 【HC-1/EC-3】 |
| **H9** | 资源门：spawn 前 avail；运行中 RSS/avail；psutil + ctypes 兜底 | **成立** | preflight L516–524；runtime L605–608；`evaluate_resources` L198–205；`_avail_mb_ctypes` L138–161；**S11 preflight + S12 runtime 双 e2e** 【HC-1/EC-3】 |
| **H10** | `--parallel`/`--max-concurrency`；独立墙/证据；资源不足降并发不删墙 | **成立** | `run_cases` L981–1012；`cap_concurrency` L211–228；S4 requested=effective=3 + 3 独立目录；T3 requested=effective=2 + 2 独立目录 【SC-2/HC-2】 |
| **H11** | `--self-test` <60s，覆盖 S1–S12 | **成立** | `all_passed=true`、`wall_actual_total=9.567s`、`expected_total=15`、15/15 passed 【HC-1/EC-3】 |
| **H12** | README 六项 | **成立** | README §1 纪律 / §2 CLI / §3 证据 / §4 迁移 / §5 失效 / §6 残余 / §7 自测；另含“适配器不是 oracle” §6.6 【HC-3】 |

### 3.2 C1–C12 逐项（C10 基于 trial 实体证据）

| # | 判据 | 结论 | 依据 / 缺口 |
|---|---|---|---|
| **C1** | CLI 契约完整 | **成立** | 当前 `--help` rc=0 + `cli_help.txt` + `param_checks.txt`（3×rc=2）。**低观察**：`cli_help.txt` 为 R1c 前生成，仍写 `S1-S9`（参数列表不受影响） 【HC-1】 |
| **C2** | 代码级墙成立 | **成立** | `Popen` L535 + watchdog L592–628 + `time.monotonic`；S2 TIMEOUT / S3 STALL 【SC-2】 |
| **C3** | 无 PIPE | **成立** | `stdout=PIPE`=0 / `stderr=PIPE`=0 / `PIPE`=0 【EC-3】 |
| **C4** | 资源门成立 | **成立** | S8 合成 + **S11 preflight `BLOCKED(resource)` 未 spawn（pid=null）** + **S12 runtime `BLOCKED(resource_rss_high)` 已 spawn 后 kill（pid=12660）** 【HC-1/EC-3】 |
| **C5** | 并行 / 多发成立 | **成立** | S4 3×PASS + 3 独立子目录 + `degraded=false`；T3 2×PASS + 2 独立子目录 【HC-2】 |
| **C6** | 审批门成立 | **成立** | S5 拒绝（rc2/未 spawn/marker 未生成）、S6a overrun PASS、S6b human PASS、S6c 缺 human 拒绝（rc2）【SC-2/EC-3】 |
| **C7** | 清理无 orphan | **成立** | R1c 13 case `nonEmptyOrphans=0`；trial 4 case `orphans=[]`；S7 `token_hits=[]` 【EC-1/EC-3】 |
| **C8** | 六值 + 墙字段完整 | **成立（附口径）** | S9 `problem_count=0`；S10a `FAIL/exit 7/wall_violation=false`；S10b UNDECIDABLE 纯函数内部→3/非内部→1。**UNDECIDABLE 无真实 result.json e2e**，符合 §7.3 S10 “不制造真实内部故障”口径 【HC-1/SC-3】 |
| **C9** | README 完整 | **成立** | 六项齐 + 残余风险 + “非 oracle” 【HC-3】 |
| **C10** | 真实试用 | **成立（2026-11-07，trial 实体复核）** | T1 `python -c print('ok')` → **PASS** / exit 0 / `resolved_kind=exe` / stdout `ok` / `orphans=[]` / `wall_violation=false`；T2 `check_independent_set.py --check-order` → **PASS** / exit 0 / `resolved_kind=python` / stdout `COVERAGE: PASS / STRICT_ORDER: 19 edges / RESULT: PASS` / `orphans=[]` / `wall_violation=false`；T3 `--parallel 2` → **2×PASS** / `requested=effective=2` / `degraded=false` / 独立子目录 `01_python`、`02_check_independent_set.py` / `orphans=[]` / `wall_violation=false` 【HC-1/EC-3】 |
| **C11** | GN-004 无 HARD / SOFT_BLOCK | **成立** | R1 警示放行（无 HARD/SOFT_BLOCK）；R1b 警示放行（无 HARD/SOFT_BLOCK）；本 R2 结论见 §4 【HC-1】 |
| **C12** | 写面合规 | **成立（F40 归属）** | F40 写入全部落授权面（`.trae/specs/f40…`、`test_reports/_harness`、`test_reports/f40_test_adapter`、变更文档）；`AGENTS.md`/`current-note.md` 窗口内零写入；`.eureka/skills` 3 文件窗口内 mtime 但内容 0 F40 引用（O8，非 F40 归属）；`modules/模块0_控制面/data/**` 窗口内为外部并发 dev 运行数据（非 F40）【EC-2/EC-6】 |

### 3.3 §九 红线 8 条逐条

| # | 红线 | 判定 | 证据 |
|---|---|---|---|
| 1 | 禁止 `stdout=PIPE` / `stderr=PIPE` | **0 命中** | 检索 0/0 |
| 2 | 禁止 `subprocess.run(timeout=)` 作唯一/主墙 | **0 命中** | `subprocess.run(`=0；主墙 = Popen+watchdog |
| 3 | 禁止按进程名/端口/路径模糊杀 | **0 命中** | `taskkill` 仅 `/PID`；fallback 从 root PID 树 |
| 4 | 禁止 `>120s`/`>300s` 缺审批 spawn | **0 命中** | S5 marker 未生成 + pid=null；S6c rc2 |
| 5 | 禁止把 TIMEOUT/STALL/BLOCKED/UNDECIDABLE 落空/False/空数组 | **0 命中** | 各 result `status`/`reason`/`wall_violation` 实体非空且语义正确 |
| 6 | 禁改现有测试脚本；禁写 AGENTS/current-note/public/opencode/.eureka/产品代码 | **0 命中（F40 归属）** | `check_independent_set.py` mtime 2026-11-06 03:49:22 / SHA `D83C490E…8DB9AA`（trial 前），源码只读 `edges.json`；AGENTS/current-note 窗口前；O8 非 F40 |
| 7 | 禁止证据缺失宣称 PASS；禁止 group lead/叶宣称整体闭合 | **0 命中** | trial 证据实体齐；四锚/note 均写“未闭合” |
| 8 | 禁止把自测/试用包装成“已闭合” | **0 命中** | 全文只出现“可进入主线程 AGENTS 强化”/“未闭合 + 残差”口径 |

### 3.4 必须特别裁决的四项

| 裁决项 | 结论 | 实体证据 |
|---|---|---|
| **trial 是否足以证明 C10** | **足以** | T1/T2/T3 覆盖 exe 入口、现有 `.py` 兼容入口、并行 2；4 case 全 PASS、exit 0、`orphans=[]`、`wall_violation=false`、独立证据子目录；`resolved_kind` 覆盖 `exe`+`python` 【HC-1/EC-3】 |
| **T2 是否确实未修改现有脚本（只读 edges.json）** | **成立** | `check_independent_set.py` mtime `2026-11-06 03:49:22`（trial 17:24:54 之前）；源码 `load_edges()` 仅 `open(...,'r')`，无写操作；T2 stdout 为脚本正常输出 【EC-2/EC-3】 |
| **S12 运行时 RSS `BLOCKED` 是否确为已 spawn 后资源断言** | **成立（非 preflight 冒充）** | `preflight.json`: `blocked=false / resource_ok=true`；`cmd.json.pid=12660`；`result`: `status=BLOCKED / reason=resource_rss_high / exit_code=1 / wall_violation=true / wall_trigger=resource / wall_actual=0.396`；`resources`: adapter 27.363MB > limit 1MB；`orphans.json.kill_method=taskkill`；`orphans=[]` 【HC-1/EC-3】 |
| **`_r1b_o5_check2` 是否确为 pre-spawn whole 阻断（未 spawn）** | **成立** | `preflight.json`: `blocked=false`（preflight 通过）；`result`: `reason=whole_deadline_exceeded_before_spawn / wall_actual=0.0 / exit_code=null`；`cmd.json.pid=null`；`orphans.json.recorded_pids=[]`；stdout/stderr 均 0 B 【HC-1/EC-1】 |

### 3.5 O8 归因（`.eureka/skills/**`）

| 检查项 | 实体结果 |
|---|---|
| mtime 是否在 F40 窗口 | **是**：3 文件 mtime `2026-11-07 01:04:16–17`，落在 F40 窗口（约 00:50–01:30） |
| 内容是否有 F40 引用 | **否**：`F40` / `test_entry_adapter` / `_harness` 均 **0**；正控 `kongming` = 1/2/1（扫描有效） |
| F40 写面是否排除 `.eureka/**` | **是**：spec §写边界与禁写均列 `.eureka/**` |
| 归因结论 | **接受为非 F40 归属的外部并发写入；具体写者当前不可判定（V=0 无 git 历史）**；已登记、不阻断，转主线程知悉 【EC-6/SC-3】 |

### 3.6 代码级墙 / 清理 / 运行细节复核

| 项 | 结论 | 证据 |
|---|---|---|
| 代码级墙 | **成立** | `Popen` L535；watchdog 线程 L455–456/592–628；`time.monotonic` L533/609–615；`_wait_done` 安全网 L668–677 有界 |
| 无 `stdout=PIPE`/`stderr=PIPE` | **成立** | 检索 0 |
| 无 `subprocess.run(` | **成立** | 检索 0 |
| `taskkill` 仅 `/PID` | **成立** | L354 唯一调用 |
| PID 树终止 | **成立** | `taskkill /T`；psutil fallback 从 root PID 树 |
| 清理 / orphan | **成立（行为等价）** | `_finalize` L714–847 覆盖正常/异常/preflight/timeout/stall/resource 路径；13+4 case orphan 空。**O12**：`CaseRunner.run` 用 `try/except(BaseException)+_finalize` 而非字面 `finally`（字面 `finally` 仅出现在 `run_self_test` L1754） |
| 审批门 | **成立** | `check_approval` L285–302；S5/S6a/S6b/S6c |
| 资源门（preflight + runtime） | **成立** | preflight L516–524；runtime L605–608；S11/S12 |
| 并行 | **成立** | S4 / T3；每 case 独立 `_start_mono` / 证据子目录 |
| 六值 | **成立** | `STATUSES` L38；S9/S10a/S10b；真实 case 覆盖 5 值，UNDECIDABLE 为纯函数样本（§7.3 允许） |
| 证据字段 | **成立** | S9 `problem_count=0`；result/summary 字段齐 |
| 退出码 0/1/2/3 | **成立** | S1/S4/S6a/S6b=0；S2/S3/S10a/S12=1；S5/S6c/S11=2；S10b 内部=3；`classify_exit` L250–270 |

### 3.7 自测 S1–S12

| 项 | 结论 | 证据 |
|---|---|---|
| 覆盖 | **成立** | `expected_ids` = S1,S2,S3,S4,S5,S6a,S6b,S6c,S7,S8,S9,S10a,S10b,S11,S12（15 项） |
| 总墙 <60s | **成立** | `wall_actual_total=9.567s`；`time_wall.under_budget=true` |
| `all_passed=true` | **成立** | `counts{passed:15,failed:0}, all_passed=true, aborted=false` |
| orphans 全空 | **成立** | 13 case `nonEmptyOrphans=0`；S7 `token_hits=[]` |
| S10a | **成立** | FAIL / exit 7 / wall_violation false / reason `nonzero_exit:7` |
| S10b | **成立** | 内部 trigger→3、内部 reason→3、非内部→1、schema `[]` |
| S11 | **成立** | preflight `resource_avail_low` / blocked / pid null / stdout 空 / exit 2 |
| S12 | **成立** | 已 spawn / `resource_rss_high` / wall_violation true / exit 1 / taskkill / orphans `[]` |

### 3.8 R1b N-1~N-4 与既有观察

| 项 | 结论 | 证据 |
|---|---|---|
| **N-1** topology B6 | **已收口** | `topology.md:202` 写 `S11（preflight）+ S12（runtime RSS）均通过` |
| **N-2** `--help`/README 文案 | **已收口（代码/README）** | 代码 L898 `S1-S12`；README L50/L203/L206 `S1–S12`；当前 `--help` 实跑 `S1-S12`。**低观察**：`cli_help.txt` 证据文件仍 `S1-S9`（生成于 R1c 前） |
| **N-3** 双 run 引用 | **已收口** | checklist §八 同时保留 `172244Z_30780` 与 `172321Z_28704` |
| **N-4** 运行时 RSS e2e | **已收口** | S12 实体证据见 §3.4 |

**R1b 观察逐条裁决（O1/O2/O3/O4/O6/O9/O11/O12）**：

| # | 观察 | R2 裁决 | 是否阻断 | 理由 |
|---|---|---|---|---|
| **O1** | 审批短路 preflight 把“未评估”写成 `script_ok=false`/`resource_ok=false`/`avail_mb=null` | **接受（观察，建议后续补 `skipped` 三值字段）** | 否 | 顶层 `status=BLOCKED`/`reason=approval_required` 正确；仅诊断子字段塌二值（S5 实证） |
| **O2** | STALL `wall_limit` 记 case 墙 8.0 而非 stall 1.0 | **接受（观察）** | 否 | `status/reason/wall_violation` 语义正确；`time_wall.stall_s` 可查（S3 实证） |
| **O3** | TIMEOUT/STALL `exit_code=1` 与自然 FAIL 同形 | **接受（观察）** | 否 | `status` 区分；`exit_code` 为被杀子进程 rc（S2/S3 实证） |
| **O4** | root 自然退出但后代滞留：只上报不清理 | **接受为残余风险（建议后续对已记录后代做 kill sweep）** | 否 | H7 明列的触发路径（超时/异常/BLOCKED/STALL）均在 root 存活时 kill；自然退出的后代滞留属额外边界，已由 `orphans` 明示（README §6.1）；本批 13+4 case 无 orphan |
| **O6** | `avail=None` 时资源门 fail-open | **接受为残余风险（建议未知即 `BLOCKED(resource_unverifiable)`）** | 否 | 本机 psutil 在位；README §5 已声明无 psutil 不得当绿；仅双读数均失败时触发 |
| **O9** | `--max-concurrency` 覆盖 `--parallel` 未写入冻结 spec §5.1 | **接受（文档观察）** | 否 | README §2 已写覆盖语义；实现 L1025 一致 |
| **O11** | `finalize_error` 兜底不落 `result.json` | **接受（极端路径观察）** | 否 | 仅 `_finalize` 自身异常时触发；summary 仍记 `UNDECIDABLE` |
| **O12** | 用 `try/except(BaseException)` 替代字面 `finally` | **接受（行为等价观察）** | 否 | 所有路径均调 `_finalize`；异常路径 kill+finalize+兜底；清理与孤儿核验实证成立 |

---

## 4. 结论等级（六字段 4）

# 结论：**警示放行（CAUTION-PASS）**

| 项 | 内容 |
|---|---|
| **HARD_BLOCK** | **无** |
| **SOFT_BLOCK** | **无**（未命中 SB-A 方向显著偏离 / SB-B 假闭合证据 / SB-C 批量模板化） |
| 红线（spec §九 8 条） | **0 命中**（逐条见 §3.3） |
| H1–H12 | **全部成立** |
| C1–C12 | **全部成立**（C10 基于 trial 实体证据；C8 附 §7.3 S10 口径） |
| R1b N-1~N-4 | **全部收口**（N-2 证据文件 `cli_help.txt` 有陈旧文案，见 §5 新观察） |
| R1b O1/O2/O3/O4/O6/O9/O11/O12 | **全部接受/登记为观察或残余风险；均不阻断** |

**分级理由**：H1–H12 与 C1–C12 均以实体证据成立；红线 0 命中；C10 的 trial 证据（4 case 全 PASS、`orphans=[]`、`wall_violation=false`、`resolved_kind` 覆盖 `exe`+`python`）已独立复核；S12 为已 spawn 后运行时资源断言；O5 定向为 pre-spawn whole 阻断。存在若干**文档/诊断字段级观察**与**已声明的残余风险**，不构成 HARD/SOFT_BLOCK，故判 **警示放行**；整体**未闭合**。

---

## 5. 新发现（R2 引入或残留）

| # | 级别 | 位置 | 描述 | 修复建议 |
|---|---|---|---|---|
| **R2-N1** | 低（证据文件陈旧） | `group_lead_acceptance/cli_help.txt` | 该文件生成于 R1c 之前，`--self-test` 文案仍为 `S1-S9`；当前 `--help` 已是 `S1-S12`。C1 参数完整性不受影响 | W5 重新生成 `cli_help.txt`（或在 ACCEPTANCE 注明“该文件为 R1c 前快照，当前以实跑为准”） |
| **R2-N2** | 低（文档待回填） | `.trae/documents/20261107_模块0_测试入口适配器.md` | `status: 分析中`；§五“实际修改 / 测试结果 / 经验教训”仍为“待回填” | 本批未闭合，暂不回填属可接受；**主线程完成 AGENTS 强化/闭合时须按 rules-6 回填**，否则合流校验不过 |
| **R2-N3** | 信息（非 F40） | `.eureka/skills/**`（3 文件）+ `modules/模块0_控制面/data/{b7/status.json,logs/kernel_instance.json}` | F40 窗口内存在禁写面 mtime：`.eureka/skills` 3 文件（内容 0 F40 引用；正控有效）；`modules/…/data/**` 为外部并发 dev 运行数据（无 F40 引用）。二者均**非 F40 归属** | 主线程知悉即可；`.eureka/skills` 具体写者 V=0 下 `当前不可判定`，不阻断 F40 |

---

## 6. 未独立验证项（六字段 5｜仅基于声明的判断）

| 项 | 原因 | 当前状态 |
|---|---|---|
| UNDECIDABLE 的**真实** result.json e2e | spec §7.3 S10 明确“不制造真实内部故障”，仅纯函数合成样本 | **设计内未做**（字段完整性由 S10b 合成样本验证） |
| 无 `psutil` 降级路径（S7 不可用、资源仅 ctypes） | 本机 psutil 在位，未卸载验证 | 未验证（README §5 已声明“不得当绿”） |
| detached / 跨用户孙进程逃逸 | 未构造 `DETACHED_PROCESS` | 未验证（README §6.1 已声明已知残余） |
| 真实 MDLT / 红队剧本经适配器运行 | 本批显式不做（checklist §二） | 不适用（已声明不替代） |
| `.eureka/skills/**` 01:04 具体写者 | V=0 无 git 历史；内容 0 F40 引用 | `当前不可判定`（已登记，非 F40 归属） |
| 非 Windows 移植 | 明确 Windows-only | 不适用 |

---

## 7. 后续动作（六字段 6）

**R2 放行条件（已满足）**：无 HARD_BLOCK、无 SOFT_BLOCK、红线 0 命中、C1–C12 成立 → **可进入主线程 AGENTS 强化**。

**W5 / 主线程必须注意（不阻断本次放行）**：
1. **不得宣称整体闭合**；本支线仍为“未闭合 + 残差”。
2. `AGENTS.md` 强化由主线程在 GN-004 后另行授权执行；本审查未写、也未授权写 `AGENTS.md` / `current-note.md`。
3. O4 / O6 为已声明残余风险：后续若将适配器用于真实长任务 / 后台孙进程脚本，须补“自然退出后已记录后代 kill sweep”与“资源读数未知时 fail-closed 或显式 `resource_unverifiable`”。
4. O1/O2/O3/O9/O11/O12 为诊断/文档口径观察，建议下一次适配器迭代统一收口。
5. R2-N1（`cli_help.txt` 陈旧）与 R2-N2（变更文档 §五待回填）在 W5/闭环节点处理。
6. `.eureka/skills/**` 01:04 写入归因为**非 F40 外部并发**；具体写者 `当前不可判定`，请主线程知悉（不沉默）。
7. 现有脚本迁移、CI 强制拦截、非 Windows 移植仍为本批范围外（另批）。

**不得**：以本 R2 放行宣称“已闭合”；不得据此写 `AGENTS.md` / `current-note.md`；不得把“警示放行”表述为“通过”。

---

## 附：本审查复算命令（供后续审查者复现同结论）

```powershell
# 1) 哈希与行数
Get-FileHash test_reports/_harness/test_entry_adapter.py -Algorithm SHA256   # E7DC5DA8...8BD69E67C1
Get-FileHash test_reports/_harness/README.md -Algorithm SHA256              # 0BFE8505...B53A38D
# 2) 当前 CLI（应 rc=0 且 --self-test 为 S1-S12）
python test_reports/_harness/test_entry_adapter.py --help
# 3) 红线文本计数（应 PIPE/subprocess.run/shell=True = 0；taskkill 仅 /PID）
python -c "s=open(r'test_reports\_harness\test_entry_adapter.py',encoding='utf-8').read(); [print(p,s.count(p)) for p in ['stdout=PIPE','stderr=PIPE','subprocess.run(','shell=True','taskkill']]"
# 4) R1c 13 case 聚合（应 nonEmptyOrphans=0）
# 5) trial 4 case（应全 PASS / exit 0 / wall_violation=false / orphans=[]）
# 6) S12 preflight blocked=false + pid!=null + resource_rss_high + wall_violation=true
# 7) _r1b_o5_check2：whole_deadline_exceeded_before_spawn + pid=null + wall_actual=0.0
# 8) check_independent_set.py mtime/hash（应 2026-11-06 03:49:22 / D83C490E...8DB9AA）
# 9) 历史 run 存在性（8180/28936/11940/30396/30780/28704/_r1b_o5_check/_r1b_o5_check2）
```

---

> **本文件只追加事实与判定，不修改被审对象。** R2 结论：**警示放行（无 HARD / 无 SOFT_BLOCK）**；C1–C12 成立；C10 以 trial 实体证据成立；整体**未闭合**。最终一句：**可进入主线程 AGENTS 强化**。
