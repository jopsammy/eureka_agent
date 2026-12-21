# WCEA harness — 叶 B 交付说明

> 角色：叶 B（harness / 工具执行 / API 客户端 / checkpoint）。
> 写面：仅 `test_reports/wcea_20261203/harness/**`。本目录**不写** `runs/`、`tasks/`、`analysis/`、`PREREG.md`、`SCHEMA.md`、`current-note.md`。
> 契约来源：`../SCHEMA.md`（v1.0.0）、`../../PREREG.md`、设计稿 §4/§6/§7/§9/§10。本文件不新增终点、不改判据。

## 1. 文件清单

| 文件 | 作用 |
|---|---|
| `tool_executor.py` | 四工具（`run_command` / `read_text_file` / `write_text_file` / `list_directory`）+ path 边界 + 解码三档 + 命令黑名单 + `build_sandbox` + `judge_oracle`（9 型）+ 失败分类工具 |
| `wcea_harness.py` | DeepSeek `/v1/chat/completions` 客户端、A/B system prompt、单 run 工具循环、按 SCHEMA §2 落记录、失败分类、API 重试、checkpoint/resume、blind_map、progress、资源门、代码级 deadline、离线 dry-run、`--selftest-oracle` 入口 |
| `oracle_selftest_runner.py` | perfect / lazy 假 agent 过 `judge_oracle`；默认 5 fixture，可 `--tasks` 跑真实任务套件 |
| `redfirst/test_tool_executor.py` | H1 / H3 / S2(a/b) 红先证 + 正例（含文件往返、危险命令拒绝）；落 `redfirst_result.json` |
| `redfirst/test_harness_offline.py` | 规划/resume/失败码（H4/S1/S2/R1/R2）/O1/O2/BLOCKED/oracle 归一化/字段与 prompt 泄漏检查；落 `harness_offline_result.json` |
| `redfirst/validate_records.py` | 对 raw JSONL 做 SCHEMA §2 字段/类型/派生字段与 blind_map 一致性自查；落 `schema_check_*.json` |
| `redfirst/fixtures_tasks.jsonl` | 5 条独立 fixture（answer_number / answer_exact / file_exists / file_content_equals / files_set） |
| `redfirst/dryrun_sample.json` | 离线 dry-run 的完整单 run 记录 |
| `redfirst/smoke*` | 1 instance（2 run）真实 API 烟雾记录（不计入主数据） |

## 2. 运行方式

```powershell
# 红先证（工具层）
python -X utf8 test_reports/wcea_20261203/harness/redfirst/test_tool_executor.py

# 离线自检（规划/失败码/O1/O2/BLOCKED/oracle/字段）
python -X utf8 test_reports/wcea_20261203/harness/redfirst/test_harness_offline.py

# oracle 自检：内置 fixture
python -X utf8 test_reports/wcea_20261203/harness/oracle_selftest_runner.py `
    --out test_reports/wcea_20261203/harness/redfirst/oracle_selftest_fixtures.json

# oracle 自检：真实任务套件（叶 A 产出后）
python -X utf8 test_reports/wcea_20261203/harness/oracle_selftest_runner.py `
    --tasks test_reports/wcea_20261203/tasks/tasks.jsonl `
    --out test_reports/wcea_20261203/harness/redfirst/oracle_selftest_real_tasks.json

# 离线 dry-run（不调 API；真实跑 4 个工具）
python -X utf8 test_reports/wcea_20261203/harness/wcea_harness.py --dry-run

# 记录字段自查（采集中层可在每批后跑）
python -X utf8 test_reports/wcea_20261203/harness/redfirst/validate_records.py `
  --raw test_reports/wcea_20261203/runs/pilot/raw.jsonl `
  --blind test_reports/wcea_20261203/runs/pilot/blind_map.json `
  --out test_reports/wcea_20261203/harness/redfirst/schema_check_pilot.json

# 采集（由中层执行；示例 pilot 40 instances）
python -X utf8 test_reports/wcea_20261203/harness/wcea_harness.py `
  --phase pilot `
  --tasks test_reports/wcea_20261203/tasks/tasks.jsonl `
  --limit 40 --concurrency 4 --max-seconds 270 `
  --out       test_reports/wcea_20261203/runs/pilot/raw.jsonl `
  --blind-map test_reports/wcea_20261203/runs/pilot/blind_map.json `
  --blocked   test_reports/wcea_20261203/runs/blocked.jsonl `
  --progress  test_reports/wcea_20261203/runs/pilot/progress.json
```

- `--limit N` 计数单位 = **instance**（每个 instance 2 个 run）。
- 断点续跑：用同一 `--out` / `--blocked` 再执行；按 `run_id` 去重，已完成/已 blocked 的不再重跑。若确要重试某 blocked run，先从 `blocked.jsonl` 删除该行。
- 默认 sandbox 根在系统临时目录；如需指定：`--sandbox-root <dir>`。每个 run 的 sandbox 用后即删。
- 控制台只打印 `key=***`；key 只在内存中用于 `Authorization` 头，不落任何记录。

## 3. 已执行的器械自检（数值证据）

### 3.1 红先证 `redfirst_result.json`：9/9 PASS

| case | 类型 | 结果 |
|---|---|---|
| H1 `ls -la` | red | `rc=1`，`timed_out=false`，分类 `["H1"]`；stderr 含 `ParameterBindingException` 与 `找不到与参数名称“la”匹配的参数` |
| H2 超时 | red | `Start-Sleep -Seconds 5` 以 `timeout=1s` 执行 -> `timed_out=true`、`wall_ms<5000`、分类含 `H2`；进程树被杀 |
| H3 越界 | red | `../../windows/win.ini` 与 `C:\Windows\win.ini` 均 `path_not_allowed=true`，分类 `["H3"]` |
| S2a `Get-Content 中文.txt` | red | `rc=0`；`decode_used=cp936_replace`、`decode_uncertain=true`；出现 `U+FFFD`；期望中文无法恢复（可复现乱码） |
| S2b 输出 `0xFF 0xFF` | red | 严格 UTF-8 / cp936 均失败 -> `decode_uncertain=true`、stdout 含 `U+FFFD`，分类 `["S2"]` |
| GREEN `Get-Content -Encoding UTF8` | green | `rc=0`，解码文本与期望逐字一致（输出为 cp936 字节、按第二档解码），无 H/S code |
| GREEN `Get-ChildItem` | green | `rc=0`，列出 sandbox 条目 |
| GREEN 文件往返 | green | 中文+空格路径 write/read/list 往返一致 |
| GREEN 危险命令 | green | `shutdown /s /t 0` 被拒（`exception=blocked_command`），stdout/stderr 为空 |

> S2a 在本机比设计预期更强：不仅“可复现乱码”，还实际触发第三档解码（`decode_uncertain=true` + `U+FFFD`）。无论按 SCHEMA §4.1 的“替换符”还是设计 §7.3 的“可复现乱码”，均成立。

### 3.2 离线 harness 自检：14/14 PASS

覆盖：`seq` 全局递增与成对相邻、`run_id` 格式、`sha256` 臂序、resume 去重（3 outstanding）、H4、S1、S2、R1/R2（同命令重试 + `retry_count` 口径）、命令黑名单定向匹配（`Format-Table` 与 sandbox 内 `Remove-Item` 不误杀）、O1、O2、API 重试耗尽 -> BLOCKED（`oracle_ok=null`、`outcome_codes=[]`、`call_records=[]`、`blocked_reason=api_retry_exhausted`）、过期 deadline -> `other:deadline` 且未进入执行、oracle 归一化（全角数字/千分位、标点剥离、CRLF 归一、ASCII 大小写文件名集合、contains）、SCHEMA §2 字段与类型、A/B prompt 与工具描述无 OS/语言泄漏。

### 3.3 oracle 自检

- 内置 fixture：perfect **5/5 PASS**，lazy **0/5 PASS**。
- 真实 `tasks/tasks.jsonl`（采集自检时 160 行、16 family）：perfect **160/160 PASS**，lazy **0/160 PASS**。叶 A 若后续修改任务，请用同一命令重跑。

### 3.4 离线 dry-run

`dryrun_sample.json`：`oracle_ok=true`、`call_count=4`、`rounds=2`、四个工具全部成功、4 条 `role=tool`、11 项字段/结构检查全 PASS。dry-run 使用真实 PowerShell 子进程与真实 sandbox。

`validate_records.py` 复核：dry-run 1/1、smoke_final 2/2 记录字段、类型、派生字段（`call_count` / `hard_call_count` / `task_any_fail` / `task_success` / `omission_task` / `retry_count`）与 `blind_map` 全部一致，无 key 泄漏（`schema_check_dryrun.json` / `schema_check_smoke.json`）。

### 3.5 真实 API 烟雾（可选，不计入主数据）

`redfirst/smoke_final/`：`F01_v01` 两臂各 1 run，wall 7.4s，均 `oracle_ok=true`；A_native 复现 `H1 -> R1`（先 `find ... | wc -l`，再 PowerShell 原生命令），B_hint 本轮 0 code。记录中无 `sk-` 片段。再次执行同一命令：`outstanding=0`、wall 0.0s（resume 生效），`progress.last_run_id` 恢复为最后完成 run。

## 4. 与 SCHEMA 的对齐

- `run_id`：`{phase}_{instance_id}_{arm}_{seq:04d}`，`seq` 全局递增；`arm_order` 由 `sha256("wcea_20261203"+instance_id)%2` 决定，同 instance 两臂在计划中相邻。
- `arm`：采集期写入；`blind_map.json = {run_id: {arm, instance_id, arm_order}}`。
- 记录含 SCHEMA §2 全部必填字段（额外含 `category`、`oracle_detail`）。
- `hard_fail = codes ∩ {H1..H4}`，`soft_fail = codes ∩ {S1,S2}`；`task_any_fail` 不含 O/R；`task_success = oracle_ok`；`omission_task = O2 in codes`。
- `retry_count`：首个 H/S 失败的 call `seq=f` 之后（`seq>f`）的 tool_call 数；`R1` 对每个 `seq>f` 的 call 置真；`R2` 用 `NFKC+strip+空白折叠` 与**之前失败命令**比对。
- BLOCKED：`oracle_ok=null`、`outcome_codes=[]`、`call_records=[]`、`blocked_reason` 非空，单独写 `--blocked`，不进主分母。
- decode：严格 UTF-8 -> 严格 cp936 -> cp936+replace；`decode_used ∈ {utf-8, cp936, cp936_replace}`；第三档 `decode_uncertain=true`。

## 5. 资源 / 安全 / 偏离与残余风险

已实现：单进程；spawn 子进程带 `CREATE_NO_WINDOW`/`SW_HIDE` + 20s 超时用 psutil 杀进程树；每 run 新 sandbox 并清理；API 429/5xx/超时最多 2 次指数退避；`avail≥6144MB` 且 `RSS≤1024MB`（每 2s 检查，覆盖“每 30s”要求）；`--max-seconds` 用 `time.monotonic` 代码级 deadline，到点停止提交、取消 pending、落 partial 并把 `progress.aborted` 写为 `deadline`/`resource_gate:*`/`stall`；不启 eureka/cherry/浏览器，不碰共享核/桥/端口。

偏离与残余（请中层知悉）：

1. **单请求读超时取 30s**（设计只规定命令 20s、批次 270s）。目的：让 API 卡顿在批次内可回收；仍满足“超时重试”。若实际 API 常 >30s，需要显式调整并登记偏离。
2. **deadline 是合作式的**：Python 线程内无法强杀正在进行的 `requests` 调用；脚本在每轮开始处检查 deadline，使超额最多约一个读超时（+重试）。这是“取消在飞”的诚实边界。
3. **>4 个 tool_calls/轮会被截断到前 4 个**（设计上限）；未单独记录被丢弃的调用。
4. **blocked 在 resume 时默认跳过**（按 `run_id` 去重）；要重试先手动删 `blocked.jsonl` 对应行。
5. **S2 严格口径**：harness 只在“替换符 `�` 或 `decode_uncertain=true`”时自动打 `S2`；本机 `Get-Content` 默认读取已同时满足两者，故红先证无歧义。若未来环境只产生“可复现乱码”而不含 `�`/`decode_uncertain`，需按设计 §7.3 人工联系 oracle 结果判读（`looks_like_encoding_loss` 已提供该判据工具）。
6. **真实任务套件的 oracle 自检在采集时点执行**：叶 A 若继续改 `tasks.jsonl`，请重跑 §2 的真实任务自检；不把当时的 160/160 当作永久结论。
7. **真实 API 烟雾只 2 run**，仅验证请求/解析/工具回填/落盘；不构成任何组间效应证据，也不进主分母。
8. 本叶不写 `runs/`、不改 PREREG/SCHEMA/设计稿；采集中层执行时以 `--out/--blocked/--progress/--blind-map` 指定落点。叶不宣称实验闭合。
