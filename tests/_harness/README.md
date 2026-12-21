# F40 测试入口适配器（tests/_harness）

> 唯一入口：`tests/_harness/test_entry_adapter.py`（Python 3 / Windows）。
> 定位：**入口与时间墙 / 资源 / 证据的执行者**，不是判据（oracle）的生产者。
> 本批只做兼容入口；**不改任何现有测试脚本**。

---

## 1. 唯一入口纪律

1. 任何过饱和机械化测试（通道 A）/ MDLT（通道 B）/ 红队（RT）剧本，**必须经本适配器运行**。
2. 时间墙由适配器**自身的 watchdog 线程**（`Popen` + `time.monotonic`）执行，属**第一层墙**。
3. 外部 shell `timeout` / CI timeout / `subprocess.run(timeout=...)` **只能作第二层**，不得作为唯一墙或主墙。
4. 禁止用管道（`PIPE` 常量）读取子进程输出；适配器一律**重定向到文件**，文件增长即 heartbeat。
5. 禁止在缺审批时运行 `>120s` / `>300s` 的墙；缺省拒绝（exit 2，不 spawn）。
6. 适配器**不替代** A/B/RT 的 oracle：脚本自身的断言、MDLT 前置门 / 器械自检 / 红先证 / 四值判据、红队对抗设计仍由各自脚本与人类负责。
7. **case 墙不含 preflight**：case 计时从 `Popen`（spawn）时刻开始，preflight（审批 / 脚本解析 / 资源门 / 证据目录）不计入 case 墙与 `wall_actual`。preflight 拒绝（未 spawn）时 `wall_actual=0.0`；`started_at` 在 spawn 时刷新为 spawn 时刻，preflight-blocked 保留 run 入口时刻并在 `time_wall.json` 标注 `wall_trigger=preflight`。

最小用法：

```text
python tests/_harness/test_entry_adapter.py \
  --script test_reports/xxx/probe.py [--script-arg ARG ...] \
  --case-timeout-s 120 --whole-timeout-s 300
```

---

## 2. CLI 与参数表

| 参数 | 默认 | 语义 |
|---|---|---|
| `--script SCRIPT` | — | 可重复；每次出现开一个 case。已存在 `.py` → `[python, abs_script, *args]`；否则 `shutil.which` 命中可执行文件 → `[exe, *args]`；都不命中 → `BLOCKED(script_not_found)`，不 spawn |
| `--script-arg ARG` | — | 可重复；绑定到**最近一次** `--script`。值以 `-` 开头也支持（适配器会规范化） |
| `--cwd DIR` | 继承当前 | 子进程工作目录，也用于相对 `--script` 解析 |
| `--case-id ID` | 自动 | 可重复；省略 = 脚本 basename + 序号；个数必须为 0 或等于 case 数，否则 exit 2 |
| `--evidence-dir DIR` | `evidence/runs/f40_test_adapter/runs/<utc>_<pid>/` | 证据根目录 |
| `--json-out FILE` | `<evidence-dir>/summary.json` | 聚合摘要路径 |
| `--case-timeout-s` | `120` | 单 case 墙（秒） |
| `--whole-timeout-s` | `300` | 整轮墙（秒） |
| `--step-timeout-s` | `30` | 单次观测 / 清理等待上限（秒） |
| `--stall-s` | `30` | 无 heartbeat 容忍（秒）；`0` 关闭 stall 判定 |
| `--approved-overrun` | 关 | 特批 case/whole 墙落在 `(120, 300]` 秒 |
| `--human-approved` | 关 | 特批 case/whole 墙 `>300s`（高阶特批） |
| `--approval-ref REF` | `""` | 审批引用；配合 overrun / human 时必须非空 |
| `--parallel N` | `1` | 并发 case 数 |
| `--max-concurrency N` | 无 | 并发上限别名；给出时覆盖 `--parallel` |
| `--rss-limit-mb` | `1024` | 适配器 + 子进程树 RSS 上限 |
| `--avail-floor-mb` | `6144` | 系统可用内存下限 |
| `--mem-cleaner PATH` | 关 | 可选 WinMemoryCleaner.exe；启用后在 spawn 前自发内存纾困（非阻断，证据 `mem_cleaner.json`） |
| `--mem-clean-threshold-mb` | `6144` | 触发 `--mem-cleaner` 的 avail 阈值（另：系统内存占用 ≥80% 亦触发） |
| `--mem-clean-target-mb` | `6144` | 清理后 avail 目标；先 `/StandbyListLowPriority`，仍不足再 `/StandbyList` |
| `--self-test` | 关 | 运行内置 S1–S23 自测（26 个 id：S1–S13 共 16 + S14–S17 + S18–S21 + S22/S23）并退出 |
| `--runbook-version VER` | `1.0.0` | 写入每案 `result.json.runbook_version`（F41 FC1 计量字段） |
| `--mdlt-gate {off,warn,hard}` | `off` | MDLT manifest **结构闸门**：`off` 等价旧行为；`warn` 只记录不阻断；`hard` 缺/非法 manifest → `BLOCKED`（退回 2，**不写产品 FAIL**） |
| `--manifest PATH` | — | manifest 文档（`.json` / `.yaml` / 含 fenced yaml 的 `runbook.md`）；仅 `warn` / `hard` 消费 |
| `--allow-existing-evidence-dir` | 关 | 逃生阀（**仅 `--self-test` 自指**）：允许复用非空证据目录；缺省时非空目录 → `BLOCKED(evidence_dir_not_unique)` |
| `--no-window` | 开 | 子进程使用 `CREATE_NO_WINDOW`（默认） |
| `--allow-window` | — | 允许子进程窗口（仅调试） |

审批门（优先级最高）：

| 生效墙 | 必须具备 | 缺省行为 |
|---|---|---|
| `<=120s` | 无 | 允许 |
| `>120s` 且 `<=300s` | `--approved-overrun` + 非空 `--approval-ref` | 拒绝（exit 2，`BLOCKED`，不 spawn） |
| `>300s` | `--human-approved` + 非空 `--approval-ref` | 拒绝（exit 2，`BLOCKED`，不 spawn） |

`case_timeout_s` 与 `whole_timeout_s` **分别**校验；任一越级缺审批 → 整轮拒绝。审批信息写入每 case 的 `time_wall.json` 与聚合 `summary.json`。

---

## 3. 证据契约

### 3.1 目录结构

```text
<evidence-dir>/
  summary.json
  adapter.log
  mem_cleaner.json        # 仅 --mem-cleaner 启用时（run 级，含 triggered/skipped/steps/relieved）
  <case-id>/
    result.json
    time_wall.json
    preflight.json
    cmd.json
    stdout.log
    stderr.log
    progress.txt
    resources.json
    orphans.json
    phases.jsonl            # F41: P0–P3 阶段账本，4 行 {stage,ts,status,detail}
    case_result.json        # F41: 脚本语义判决（env TEST_WALL_CASE_RESULT_FILE）；缺失即 case_verdict=null
    manifest_validation.json # F41: 仅 --mdlt-gate warn|hard 时产出（结构校验报告）
```

> run-scoped 唯一：每次 run 一个新 `<evidence-dir>`，案例目录内的文件名固定但不会跨 run 覆盖。

### 3.2 六值状态（冻结）

`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE` / `STALL` / `TIMEOUT`

- `PASS`：墙内自然结束且 `exit_code == 0`。
- `FAIL`：墙内自然结束且 `exit_code != 0`。
- `TIMEOUT`：到达 case / whole deadline，适配器主动终止；`wall_violation=true`。
- `STALL`：未到 deadline，但连续 `stall_s` 无 heartbeat；`wall_violation=true`。
- `BLOCKED`：preflight 拒绝（审批 / 资源 / 脚本不存在；`wall_violation=false`），或运行中资源断言触发（`wall_violation=true`）。
- `UNDECIDABLE`：适配器无法建立有效观测（内部异常、证据写失败等）；必须带 `reason`。

> **禁止**把 `TIMEOUT` / `STALL` / `BLOCKED` / `UNDECIDABLE` 落成空 / `None` / `False` / 空数组，或与「确认不存在」同形。超时绝不写空。

### 3.3 `result.json` 必填字段

`case_id` / `script` / `argv` / `cwd` / `status` / `reason` / `exit_code` / `wall_actual` / `wall_limit` / `wall_violation` / `started_at` / `finished_at` / `evidence` / `resource` / `orphans`（另附 `wall_trigger`）。

- 非 `PASS` 的 `reason` 必须非空。
- `TIMEOUT` / `STALL` 的 `reason` 必须带触发墙类别（case / whole / stall）。
- `BLOCKED` 的 `reason` 必须含 `approval_required` / `human_approval_required` / `resource_*` / `script_not_found` 之一；`--mdlt-gate hard` 的结构拒绝另加 `manifest_missing` / `recipe_unknown` / `manifest_invalid`（同为 preflight BLOCKED，exit 2）。

**F41 计量字段（只增不改，旧案不要求）**：`phases`（4 项，顺序 `preflight→drive→judge→closeout`）、`run_id`、`runbook_version`、`adapter_status`（六值过程结论）、`case_verdict`（四值语义判定或 `null`）、`verdict_conflict`（bool）；另附 `verdict_source`、`phases_jsonl`、`mdlt_gate`、`manifest_validation`、`runbook_version_source`（`runbook_head` / `fallback_const` / `cli`）。详见 §9。

### 3.4 `summary.json` 字段

`run_id` / `generated_at` / `args_effective`（含审批与并行）/ `preflight` / `cases`（id / status / wall_actual / exit_code / reason）/ `counts`（六值计数）/ `exit_code` / `whole_wall` / `wall_actual_total`。

**F41 增量**：`runbook_version` / `mdlt_gate` / `manifest` / `manifest_validations`（逐案结构报告）/ `counts_adapter_status` / `verdict_conflicts`；`cases[]` 另含 `adapter_status` / `case_verdict` / `verdict_conflict` / `run_id` / `runbook_version` / `phase_count` / `mdlt_gate` / `manifest_ok` / `manifest_reason`。

### 3.5 退出码

| 退出码 | 含义 |
|---|---|
| `0` | 所有 case `PASS` |
| `1` | 存在非 `PASS` 的 case，且**不是**适配器内部错误、也**不是**非内部 `UNDECIDABLE`（`FAIL/TIMEOUT/STALL/BLOCKED(runtime)`） |
| `2` | 参数 / 审批 / preflight 拒绝（整轮或部分 case 未 spawn） |
| `3` | 适配器内部错误（`internal_error` / `watchdog_error` / `worker_error` / `finalize_error` / `watchdog_no_response`，或 `wall_trigger=internal` 的 `UNDECIDABLE`） |
| `4` | **非内部错误的 `UNDECIDABLE`（四值独立）**——观测动作未发生 / 证据不足，不得写成产品红/绿 |

**UNDECIDABLE 口径**：若属适配器内部错误 → exit 3；否则 → **exit 4（独立，不再与 FAIL 共用 exit 1）**。`BLOCKED` 口径：preflight 拒绝 → exit 2；运行中资源断言 → 按非 PASS → exit 1。优先级：审批/preflight（2）> 内部错误（3）> 非内部 UNDECIDABLE（4）> 其他非 PASS（1）> 全 PASS（0）。退出码由纯函数 `classify_exit(results, approval_ok)` 分类。

### 3.6 heartbeat

满足任一即算 heartbeat：`stdout.log` size 增长、`stderr.log` size 增长、`TEST_WALL_PROGRESS_FILE` 指向的 progress 文件 size/mtime 变化。脚本应通过 env `TEST_WALL_PROGRESS_FILE` 写 `PROGRESS <json>` 或更新该文件。

### 3.7 清理

- 到点 / stall / 资源触发时，只按适配器自己记录的 PID 树终止：`taskkill /PID <pid> /T /F`，**不按进程名 / 端口 / 路径模糊杀**。
- `finally` 清理并落 `orphans.json`；`conhost.exe` 等 Windows 控制台辅助进程不计入 orphan（记录在 `ignored_os_helpers`）。

### 3.8 墙计时、并发与看护

- **case wall 起点**：spawn（`Popen`）时刻；preflight 不计入（见 §1 第 7 条）。
- **whole wall 起点**：`run_cases` 入口（`run_start`），覆盖本轮所有 case。
- **watchdog**：正常路径由 watchdog 在 case / whole deadline 处终止。
- **pre-spawn whole 检查（O5）**：preflight 通过后、spawn 前若 whole 已耗尽（`now >= run_start + whole_timeout_s`），不 spawn，直接 `TIMEOUT(whole_deadline_exceeded_before_spawn)`、`wall_violation=true`、`wall_actual=0`、`exit_code=null`。
- **`_wait_done` 安全网**：仅当 watchdog 无响应时，主线程以「whole 剩余时间 + 至多 5s 清理量」为上界（`max(1.0, remaining + min(5.0, max(1.0, step_timeout_s)))`），触发 `UNDECIDABLE(watchdog_no_response)`；正常路径不走此分支。
- **并发降级**：入口按 `EST_CASE_MB=2048`（启发式）调用 `cap_concurrency(requested, avail_mb)`：`avail // 2048` 与 requested 取小，且不低于 1；`avail` 未知时不降。降级写入 `adapter.log` 与 `summary.args_effective`（`requested_concurrency` / `effective_concurrency` / `degraded_by_resource` / `est_case_mb`）。**每 case 仍有独立 preflight 资源门**；墙不因降级而被删除。

---

## 4. 迁移方式（现有脚本如何兼容运行）

本批**不改现有脚本**；现有脚本可按下面方式被 `--script` 兼容运行：

```text
# 1) 现有 .py 探针（自动用当前 python 解释器）
python tests/_harness/test_entry_adapter.py \
  --script test_reports/f39/graph/check_independent_set.py \
  --script-arg --check-order \
  --case-timeout-s 120 --whole-timeout-s 300

# 2) 直接可执行命令（PATH 命中）+ 参数
python tests/_harness/test_entry_adapter.py \
  --script python --script-arg -c --script-arg "print('ok')"

# 3) 多 case / 并行，每 case 独立证据子目录
python tests/_harness/test_entry_adapter.py --parallel 3 \
  --script a.py --script b.py --script c.py
```

参数绑定规则：

- `--script-arg` 绑定到**最近一次** `--script`；若此前无 `--script` → 参数错误（exit 2）。
- `--script-arg` 的值以 `-` 开头（如 `-c`、`--check-order`）时，适配器会先做 `--script-arg=<value>` 规范化，避免被 argparse 当作选项。

后续迁移（**另批**）：

- 建议脚本读取 `TEST_WALL_PROGRESS_FILE` 并周期性写 `PROGRESS <json>`，以提供可靠 heartbeat。
- adapter-native 化（统一退出语义、进度协议）与 CI 强制拦截（禁止绕过适配器直跑）不在本批范围。

---

## 5. 失效条件

- **仅 Windows**：`CREATE_NO_WINDOW` / `taskkill` / `GlobalMemoryStatusEx` 为 Windows 语义；非 Windows 需移植。
- **无 `psutil`**：运行期资源读数降级为 `ctypes.GlobalMemoryStatusEx`；orphan 明细核对与 S7 token 扫描依赖 `psutil`，缺失时相关判据不可用（不得当绿）。
- **不支持交互式 stdin / TTY**：子进程 stdin = `DEVNULL`；需要交互输入的脚本不能经此运行。
- **detached 孙进程可能逃逸**：脚本自行 `DETACHED_PROCESS` 或跨用户拉起孙进程时，可能逃出 PID 树终止；属已知残余风险，须在 `orphans` 与本文档显式标注，不静默。
- **无 progress 可能被 stall 误判**：脚本长时间无输出且不写 progress 时，仅靠 stdout/stderr 文件增长判 heartbeat，可能触发 `STALL`；应写 `PROGRESS` 或调大 `--stall-s`。
- **审批门**：`>120s` / `>300s` 缺审批直接拒绝；这是设计行为，不是缺陷。

---

## 6. 已知残余风险

1. **孙进程逃逸**：`taskkill /T` 依赖 Windows 父子关系；detached / 跨用户 / 已被重新 parent 的进程可能不被终止。适配器会在 `orphans` 中标注仍存活的已记录 PID，但无法保证捕获完全脱离的进程。
2. **PID 复用**：orphan 判定用 `create_time` 容差（±2s）降低复用误判，但极端情况下仍可能误报/漏报。
3. **stall 误判**：静默长 CPU 任务无输出、无 progress 时会被判 `STALL`；属口径限制，脚本应写 progress。
4. **证据写失败**：磁盘满 / 权限问题时，**核心证据**（`result.json` / `time_wall.json` / `preflight.json`）写失败 → 该案 `UNDECIDABLE(evidence_write_failed:<name>)`，不会伪装成 PASS 或 FAIL（F41 U7 裁定，对齐更严口径）；日志类证据（`adapter.log` / `stdout` / `stderr` / `phases.jsonl` 等）尽力写、失败只记日志。
5. **并发资源**：入口按 `EST_CASE_MB=2048` 启发式降并发（不低于 1），且每 case 仍以独立 preflight 资源门为准；可用内存不足时用例会被 `BLOCKED(resource)`，适配器**不会**为了凑并发而删除墙。
6. **适配器不是 oracle**：脚本内部判据 / 覆盖审计 / MDLT 四值 / 红队设计不因适配器运行而成立。
7. **O13 清理耗时**：`wall_actual` 含 kill/reap 清理开销；清理等待受 `step_timeout_s` 约束（`taskkill` 上限取 `step_timeout_s`，`proc.wait` ≤5s）。长清理会抬高 `wall_actual`，但不改变墙判定时刻。

---

## 7. 自测

```text
python tests/_harness/test_entry_adapter.py --self-test
```

- 覆盖 **S1–S23**：`S1` 快脚本 PASS / `S2` TIMEOUT / `S3` STALL / `S4` 并行 3（`effective_concurrency` 透出）/ `S5` `>120s` 无特批拒绝 / `S6a` 121s overrun 特批 / `S6b` 301s human 特批 / `S6c` 301s 缺 human 拒绝 / `S7` 无 orphan / `S8` 资源合成 + `cap_concurrency` 四组 / `S9` schema 断言 / `S10a` `sys.exit(7)` → `FAIL`（`exit_code=7`、`wall_violation=false`、exit 1）/ `S10b` `classify_exit` 纯函数 UNDECIDABLE（内部→3、非内部→4、schema `problems=[]`）/ `S11` `--avail-floor-mb` 不可能值 → preflight `BLOCKED(resource)`、未 spawn、exit 2 / `S12` `--rss-limit-mb 1` + 静默 sleep → 已 spawn 后 watchdog 采样 `resource_rss_high` → kill + `BLOCKED`（exit 1、`wall_trigger=resource`、`wall_violation=true`、无 orphan）/ `S13` 可选内存优化器非阻断语义。/ **F41 新增**：`S14` 缺 manifest → `BLOCKED(manifest_missing)`；`S15` 未知 recipe_id → `BLOCKED(recipe_unknown)`；`S16` phases 缺 P2 → `BLOCKED(manifest_invalid)`（并阳性对照真实 `runbook.md` manifest 通过）；`S17` `phases.*.evidence[]` 引用未定义文件 → `BLOCKED(manifest_invalid)`；`S18` 计量字段+`phases.jsonl`+旧案零行为变化；`S19` `rc=0`+`case_verdict:BLOCKED` → `UNDECIDABLE(verdict_conflict)`（exit 4）；`S20` `rc=1`+BLOCKED → `BLOCKED`（非 FAIL）；`S21` 核心证据写失败 overlay 纯函数；`S22` 非空证据目录 → `BLOCKED(evidence_dir_not_unique)`（exit 2、零写入、不 spawn、哨兵文件不变）；`S23` 空证据目录首次使用 → 允许（`first_use=true`，`summary.evidence_dir_policy` 落盘）。
- 总时长要求 `<60s`；证据落 `evidence/runs/f40_test_adapter/self_test/<utc>_<pid>/`（`summary.json` + `time_wall.json` + 各场景证据）；`summary.json` 含 `expected_ids` / `expected_total`，`counts.total` 应与期望清单一致。
- **证据目录只追加、不删除**：每次 `--self-test` 生成新的 `<utc>_<pid>` run 目录，**不删除任何既有证据目录**，以保可复算。
- 宿主前置：`avail >= 6144MB` 且 `psutil` 可用；不满足时全部自测用例（S1–S23）会因 preflight 资源门而 `BLOCKED`（诚实资源门，不是适配器缺陷）。S13 不需要真实管理员权限或 WinMemoryCleaner 本体（用桩 exe + 注入判据）。
- 自测自身也遵守纪律：spawn 用文件重定向、代码级有界等待、失败即停、`finally` 清理、不递归 `--self-test`。

---

## 8. 全局重活锁（2026-11-15 系统崩溃事故后强制）

> 事故：W3 的 WP-03 1e6 分片构建与 WP-09 microbench 并发，造成重 I/O 争用；`microbench` 在 90s 无进展后触发 STALL，系统随后硬复位。per-process 的 RSS/avail 门不足以防全局资源争用。

### 8.1 强制规则

- 任何 **1e6/1e7** 或 **>30s 磁盘重活**，必须先取得全局锁；**全机同一时刻只允许 1 个重活**。
- 代码改动 / 轻量单测可并行；**重活必须串行**（不同组也不能并发）。
- 锁忙时：等待或返回 `BLOCKED`，**不得绕过锁直接跑**；不得用「写面不相交」作为并发重活的理由。
- 1e5 用于迭代；1e6 只做最终单跑；8 跑仅用于最终方差且必须持锁；每案 `finally` 清理 temp。

### 8.2 命令

```powershell
python tests/_harness/heavy_case_lock.py status
python tests/_harness/heavy_case_lock.py preflight
python tests/_harness/heavy_case_lock.py acquire --owner GL-B-WP03 --timeout 30
python tests/_harness/heavy_case_lock.py release --owner GL-B-WP03

# 推荐：acquire + preflight + Popen（文件/继承输出，无 PIPE）+ 代码级 timeout + finally release
python tests/_harness/heavy_case_lock.py run --owner GL-B-WP03 --timeout 300 -- `
  python tests/_harness/test_entry_adapter.py --script ... 
```

- `run` 结束写 `runtime/heavy_case_last_run.json`（owner/cmd/elapsed/exit/disk_delta/avail）。
- stale 锁：PID 已死或年龄 >3600s 可清除；PID 仍活则**不得抢占**。
- preflight 门槛：`avail≥6144MB`、`D: free≥10GB`、`CPU≤90%`、无其他锁。
- 自测：`python tests/_harness/heavy_case_lock.py --self-test`（只做锁/门，不跑重活）。

---

## 9. F41 计量字段与 MDLT 结构闸门

### 9.1 字段（只增不改）

每案 `result.json` 新增：`phases` / `run_id` / `runbook_version` / `runbook_version_source` / `adapter_status` / `case_verdict` / `verdict_conflict`。`runbook_version` **运行期读** `.opencode/skills/mdlt-machinery/references/runbook.md` 首行 `# MDLT Runbook vX.Y.Z`（版本单点）：读到 → `runbook_version_source=runbook_head`；读不到/不匹配 → 回退常量并记 `fallback_const`（stderr 同时告警，不静默）；显式 `--runbook-version` → `cli`。旧案（无这些键）仍按原 schema 合法，适配器行为不变。
`case_verdict` 为 `null` 表示**脚本未声明**，**`null ≠ PASS`**。

`phases.jsonl`：每行 `{"stage","ts","status","detail"}`；`stage` 逐字为 `preflight` / `drive` / `judge` / `closeout`（另附 `stage_id` = `P0..P3`、`stage_label` = `P0=preflight`）。

### 9.2 脚本判决投递口

子进程环境变量 `TEST_WALL_CASE_RESULT_FILE` 指向 `<case-dir>/case_result.json`。脚本写 `{"status": "<四值>"}`（或 `case_verdict` / `verdict` 键）；缺失或非四值 → `case_verdict=null`，按旧行为处理。

### 9.3 `rc` 与四值分列（B-106 修正）

| `adapter_status` | `case_verdict` | 最终 `status` | `verdict_conflict` |
|---|---|---|---|
| PASS | `null` / PASS | PASS | false |
| PASS | 非 PASS | **UNDECIDABLE** | **true** |
| FAIL | `null` / FAIL | FAIL | false |
| FAIL | BLOCKED / UNDECIDABLE | **取判决值**（绝不写产品 FAIL） | false |
| FAIL | PASS | **UNDECIDABLE** | **true** |
| TIMEOUT / STALL / BLOCKED / UNDECIDABLE | 任意 | 过程值（判决仅记录） | false |

`UNDECIDABLE(verdict_conflict)` 属非内部 → **exit 4**。

### 9.4 核心证据写失败（U7）

`result.json` / `time_wall.json` / `preflight.json` 写失败 → 该案 `UNDECIDABLE(evidence_write_failed:<name>[; prior_reason=…])`；日志类尽力写。

### 9.5 `--mdlt-gate`（结构闸门，默认 `off`）

| 档位 | 行为 |
|---|---|
| `off`（默认） | 完全不校验 manifest；与 F41 前行为一致 |
| `warn` | 校验并落 `manifest_validation.json` + `summary.manifest_validations`；只记录不阻断 |
| `hard` | 校验失败 → preflight `BLOCKED(manifest_missing\|recipe_unknown\|manifest_invalid)`，**不 spawn**，exit 2（不写产品 FAIL） |

**校验项（冻结，只验结构不判语义）**：manifest 存在且可解析（`.json` / `.yaml` / `.md` fenced yaml，取 `manifest` 块）；`recipe_id` 匹配 `^[a-z][a-z0-9_]{2,63}$` 且在 `.opencode/skills/mdlt-machinery/references/recipes.yaml` 命中；`version` 与注册版本逐字一致；`applies_to` 非空；`phases` 必须且仅含 `P0/P1/P2/P3`，每阶段 `steps` / `evidence` / `pass_criteria` 三数组非空；`evidence` 非空且 `phases.*.evidence[]` 每个文件名均在 `evidence` 定义。

**非目标**：不判阶段是否真实发生、不判判据内容、不判 PASS/FAIL 语义——那是脚本 + 独立复核的责任（适配器不是 oracle）。manifest 契约来源：`test_reports/f41/lib/manifest_contract.md`。

**前置依赖**：`.yaml` / `.md`（fenced yaml）manifest 依赖 PyYAML；缺库时该 manifest 按 `manifest_invalid:yaml_unavailable` 处理（`.json` manifest 不受影响）。

### 9.6 自测预算

`--self-test` 现为 **26 个 id**（S1–S13 共 16 + S14–S17 + S18–S23）。

**实测口径（统一）**：24-id 最终值 = **15.669s**（2026-11-20 14:25，证据目录 `evidence/runs/f40_test_adapter/self_test/20261120T062533Z_30276/`）；更早一次 16.336s（13:24）为**同一 24-id 口径下的波动值**，不再作为口径引用。`hard_budget` 55s / 外层墙 60s **未放宽**。
26-id（本波次新增 S22/S23）终值 = **16.464s**（2026-11-21 13:05，`self_test/20261121T050521Z_22276/`，26 id 全绿；`runbook_version` 解析 = `1.3.1` / `runbook_head`）。此前同口径实测 18.103s（11-20 17:11）、18.298s（16:58）与 46.87s（16:43 外部高负载）均为波动值，不作最终口径。

### 9.7 证据目录唯一性（HARD-4 / J4）

**在任何文件写入、`summary.json` 写入或 spawn 之前**判定证据根唯一性（`check_evidence_dir_policy`）：

| 证据目录状态 | `--allow-existing-evidence-dir` | 行为 |
|---|---|---|
| 不存在 | 任意 | 允许；`evidence_dir_policy.first_use=true` |
| 存在且为空 | 任意 | 允许；`first_use=true` |
| 存在且非空 | 关（默认） | **`BLOCKED(evidence_dir_not_unique)`、exit 2、不写任何文件、不 spawn**（仅向 stdout/stderr 打印 `ADAPTER_PREFLIGHT_BLOCKED={...}`） |
| 存在且非空 | 开（self-test 自指） | 允许；`first_use=false`、`allow_existing_evidence_dir=true` 记录进 `result.json` 与 `summary.json` |

- 判定结果写入 `result.json.evidence_dir_policy` 与 `summary.evidence_dir_policy`（`path/exists/is_dir/empty/entries/first_use/allowed/reason/allow_existing_evidence_dir`）。
- **禁止**任何 `write_bytes(b"")` 清空既有日志的路径：stdout/stderr/progress 改为非破坏性 touch（`_create_empty_file`），追加写。
- 默认证据根本身是 run-scoped（`runs/<utc>_<pid>/`），正常调用不会触发本闸门；只有显式 `--evidence-dir` 复用时才会。
