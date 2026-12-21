# F40 测试入口适配器 —— 定形面（spec.md）

> **锚点**：任务四锚（四件套）。定形 = `spec.md` / 结构 = `topology.md` / 执行 = `tasks.md` / 证据 = `checklist.md`；`note.md` 同族同目录（**note 不是第五锚**）。
> **层级**：**组级支线 f40**；本文件由 group lead（中层语义层 owner）冻结组级契约。
> **价值状态**：**未闭合**。本文件只冻结契约与判据；闭合权归上级 / 人类，group lead / 叶均不得自行宣称闭合。
> **写边界（人类授权，2026-11-07）**：允许 `.trae/specs/f40-test-entry-adapter/**`、`test_reports/_harness/**`、`test_reports/f40_test_adapter/**`、`.trae/documents/20261107_模块0_测试入口适配器.md`。
> **禁写**：根 `AGENTS.md`（待 GN-004 后由主线程授权强化）、`current-note.md`、`public/**`、`opencode/**`、`.eureka/**`、f39/f24 产品代码、共享核 / 桥、人类 Cherry。
> **s0401 写前闸门**：目标 = 工程交接锚点（`.trae/specs/` + `.trae/documents/`），命名合规、元数据齐备、人类已显式授权写面 → 判定 `ALLOWED`；`AGENTS.md` / `current-note.md` 不在本次放行面。

---

## 〇、一句话

做一个**所有过饱和机械化测试（通道 A）/ MDLT（通道 B）/ 红队（RT）剧本的唯一入口适配器**；入口的唯一功能 = **代码级时间墙固定**——用参数控制脚本、墙值、并行与资源门，任何测试都经它运行，墙由适配器自身的 watchdog 执行，**不依赖外部 shell timeout**。

---

## 一、Why（要解决的真实缺陷）

| 现状缺陷 | 后果 | 本适配器如何消除 |
|---|---|---|
| 各测试脚本各自为政，墙值散落（有的只有外部 `subprocess.run(timeout=)`，有的固定长轮询，有的无墙） | 无界循环 / 挂跑 / 呆滞；违反 AGENTS §4.13 v46 / §4.16「代码级时间墙」 | 唯一入口统一解析墙值；`Popen` + 适配器 watchdog 线程（`time.monotonic`）为**第一层墙**；外部 timeout 至多第二层 |
| `PIPE` 读输出易死锁；输出被缓冲看不到 | 子进程卡住、适配器假等 | stdout/stderr **重定向到文件**；文件增长即 heartbeat |
| 超时/异常后进程残留、误杀 dev / 核 / 桥 | 资源污染、跨支线事故 | 只按适配器自己拉起的 PID + `taskkill /PID <pid> /T /F` 精确终止；`finally` 清理 + orphan 核验 |
| 超时被写成 `None` / `False` / 空数组，与「确认不存在」同形 | 三值语义塌陷，红绿误判 | 结果固定六值 + `wall_actual` / `wall_violation` / `exit_code` / `evidence`；超时绝不写空 |
| `>2min` / `>5min` 特批靠人肉记忆 | 违规长跑 | `>120s` 必须 `--approved-overrun` + `--approval-ref`；`>300s` 必须 `--human-approved` + `--approval-ref`；缺省拒绝运行 |
| 多 case 并行时资源与证据混乱 | 资源崩溃、证据串台 | `--parallel N` + 每 case 独立墙 / 独立证据子目录 + spawn 前资源门 + 运行中资源断言 |

---

## 二、范围

### 2.1 In scope

1. `test_reports/_harness/test_entry_adapter.py`（Python 3 / Windows）——唯一入口。
2. `test_reports/_harness/README.md`——唯一入口纪律、CLI、参数、证据契约、迁移方式、失效条件。
3. `test_reports/f40_test_adapter/**`——自测证据、试用证据、GN-004 审查落痕。
4. 四锚 + note + 变更文档。

### 2.2 Out of scope

- **不修改任何现有测试脚本**（先做兼容入口；后续迁移另批）。
- 不替代脚本自身的判据 / oracle；适配器只管墙、资源、证据、状态封装（**适配器不是 oracle**）。
- 不接 dev / 核 / 桥 / Cherry；不跑 f39 live；不写产品代码。
- 不把现有脚本强制改造为 adapter-native（迁移是后续批次）。

---

## 三、术语与状态（冻结）

| 术语 | 定义 |
|---|---|
| **case wall** | 单个 case 的最大墙钟时长；默认 `120s`；不含 spawn 前 preflight 时间 |
| **whole wall** | 一次适配器运行（含所有 case / 并行）的总墙钟；默认 `300s` |
| **step wall** | 单次观测 / 等待步骤的上限；默认 `30s`；watchdog 轮询粒度取其小值 |
| **stall wall** | 无可观测进展（stdout/stderr 文件增长、progress 文件变化均无）的最长容忍；默认 `30s` |
| **heartbeat** | 下列任一发生：子进程 stdout 文件 size 增长、stderr 文件 size 增长、`TEST_WALL_PROGRESS_FILE` 内容 / size / mtime 变化 |
| **preflight** | spawn 前的机判门（审批、脚本存在、资源、证据目录、并行可行性）；不通过**不得 spawn** |
| **orphan** | 适配器拉起且已记录、但运行结束后仍存活的 PID / 后代 |

### 3.1 结果状态（六值，冻结）

| 状态 | 含义 | `wall_violation` |
|---|---|---|
| `PASS` | 子进程在 case / whole / stall 墙内自然结束且 `exit_code == 0` | `false` |
| `FAIL` | 子进程在墙内自然结束且 `exit_code != 0` | `false` |
| `TIMEOUT` | 到达 case 或 whole deadline，适配器主动终止 | `true` |
| `STALL` | 未到 deadline，但连续 `stall_s` 无 heartbeat，适配器主动终止 | `true` |
| `BLOCKED` | preflight 拒绝（审批 / 资源 / 脚本不存在等）或运行中资源断言触发，适配器主动终止 | preflight 拒绝 = `false`（未 spawn）；运行中资源终止 = `true` |
| `UNDECIDABLE` | 适配器自身无法建立有效观测（spawn 异常、证据写失败、内部异常） | `false`；必须带 `reason`，**不得**写成 PASS/FAIL |

> **禁止**：把 `TIMEOUT` / `STALL` / `BLOCKED` 写成空、`None`、`False`、空数组或 0 条；不得把它们与「确认不存在」同形。

---

## 四、硬需求（H1–H12，验收判据）

| # | 需求 | 判据 |
|---|---|---|
| **H1** | 唯一入口文件存在 | `test_reports/_harness/test_entry_adapter.py`，Python 3，Windows 可运行 |
| **H2** | CLI 至少支持：`--script` / `--script-arg`（可多次）/ `--cwd` / `--case-id` / `--evidence-dir` / `--json-out` / `--case-timeout-s`(120) / `--whole-timeout-s`(300) / `--step-timeout-s`(30) / `--stall-s`(30) / `--approved-overrun` + `--approval-ref` / `--human-approved` + `--approval-ref` / `--parallel N`(1) / `--max-concurrency` / `--rss-limit-mb`(1024) / `--avail-floor-mb`(6144) / `--self-test` / `--no-window`（默认开） | `--help` 全列出；参数语义与本文一致 |
| **H3** | 代码级墙 | `Popen` + 自有 watchdog 线程（`time.monotonic`）；**禁止**把 `subprocess.run(timeout=)` 当唯一墙；watchdog 同时判 case / whole / stall / 资源 |
| **H4** | 输出重定向 | 子进程 stdout/stderr 全部写文件，**代码中不得出现 `stdout=PIPE` / `stderr=PIPE`** |
| **H5** | progress 文件 | 通过 env `TEST_WALL_PROGRESS_FILE` 传给脚本；脚本写 `PROGRESS <json>` 或更新文件均计 heartbeat；无 heartbeat 超 `stall_s` → `STALL` |
| **H6** | 精确终止 | 到 case / whole deadline 或 stall / 资源触发 → 只终止适配器自己拉起的 PID 树（`taskkill /PID <pid> /T /F`，仅该 PID）；**不得**按进程名 / 端口 / 路径模糊杀 |
| **H7** | 清理与 orphan | 超时 / 异常 / `BLOCKED` / `STALL` 均 `finally` 清理；结果含 `orphans` 列表；自测断言无 orphan |
| **H8** | 结果 JSON | 每 case 结果含 `status`（六值）/ `wall_actual` / `wall_limit` / `wall_violation` / `exit_code` / `evidence` / `reason` / `resource` / `orphans`；聚合 `summary.json` |
| **H9** | 资源门 | spawn 前：`avail >= --avail-floor-mb`；运行中：适配器 + 子进程树 RSS > `--rss-limit-mb` 或 `avail < floor` → kill + `BLOCKED(resource)`。`psutil` 可用时用；`ctypes.GlobalMemoryStatusEx` 兜底 |
| **H10** | 并行 / 多发 | `--parallel` / `--max-concurrency` 同时跑多 case；每 case 独立墙 / 独立证据子目录；聚合 summary；资源不足时降并发或串行，**不得删除墙** |
| **H11** | 自测 | `--self-test` 总时长 `< 60s`，用缩小参数（如 case=2s / stall=1s），覆盖 **§7.3 的 S1–S12**；证据落 `test_reports/f40_test_adapter/self_test/**` |
| **H12** | 文档 | `test_reports/_harness/README.md` 含唯一入口纪律 / CLI / 参数 / 证据契约 / 迁移方式 / 失效条件 |

---

## 五、CLI 契约（冻结）

### 5.1 基本形

```text
python test_reports/_harness/test_entry_adapter.py \
  --script <path-or-executable> [--script-arg ARG ...] \
  [--script <path> [--script-arg ARG ...] ...] \
  [--cwd DIR] [--case-id ID ...] \
  [--evidence-dir DIR] [--json-out FILE] \
  [--case-timeout-s 120] [--whole-timeout-s 300] \
  [--step-timeout-s 30] [--stall-s 30] \
  [--approved-overrun --approval-ref REF] \
  [--human-approved] \
  [--parallel N] [--max-concurrency N] \
  [--rss-limit-mb 1024] [--avail-floor-mb 6144] \
  [--no-window | --allow-window]
```

### 5.2 多 case 绑定规则（冻结）

- `--script` **可重复**；每次出现开一个新 case。
- `--script-arg` **可重复**，绑定到**最近一次** `--script`；若此前无 `--script` → 参数错误（exit 2）。
- `--case-id` **可重复**：
  - 省略（推荐）→ 由脚本 basename + 序号自动生成（去重、文件系统安全字符）。
  - 个数 == case 数 → 按出现顺序一一配对。
  - 其它个数（含 1 个但多 case）→ 参数错误（exit 2），避免歧义。
- `--json-out` 省略 → `<evidence-dir>/summary.json`。
- `--evidence-dir` 省略 → `test_reports/f40_test_adapter/runs/<UTC时间戳>_<pid>/`。
- 每 case 证据子目录 = `<evidence-dir>/<case-id>/`。

### 5.3 脚本解析规则（冻结）

1. 若 `--script` 指向**已存在的 `.py` 文件**（相对路径按 `--cwd` 优先解析）→ argv = `[sys.executable, <abs script>, *script_args]`。
2. 否则若 `shutil.which(script)` 命中可执行文件 → argv = `[<resolved exe>, *script_args]`。
3. 否则 → preflight `BLOCKED(script_not_found)`，**不 spawn**。
4. `--cwd` 只影响子进程工作目录与相对路径解析，不改变证据目录。

### 5.4 审批门（冻结，优先级最高）

| 生效 case wall（及 whole wall） | 必须具备 | 缺省行为 |
|---|---|---|
| `<= 120s` | 无 | 允许 |
| `> 120s` 且 `<= 300s` | `--approved-overrun` **且** 非空 `--approval-ref` | 拒绝运行（exit 2，`status=BLOCKED(reason=approval_required)`，**不 spawn**） |
| `> 300s` | `--human-approved` **且** 非空 `--approval-ref` | 拒绝运行（exit 2，`BLOCKED(reason=human_approval_required)`，**不 spawn**） |

- `case_timeout_s` 与 `whole_timeout_s` **分别**按上表校验；任一越级缺审批 → 整轮拒绝。
- `--human-approved` 覆盖 `>300s` 情形；`>300s` 不要求再给 `--approved-overrun`（human 为更高阶特批）。
- 审批信息（flag + ref + 生效值）写入每 case 的 `time_wall.json` 与聚合 summary，供留痕。

### 5.5 退出码（冻结）

| 退出码 | 含义 |
|---|---|
| `0` | 所有 case `PASS` |
| `1` | 存在非 `PASS` 的 case，且不属于适配器内部错误（`FAIL/TIMEOUT/STALL/BLOCKED(runtime)` 及非内部原因的 `UNDECIDABLE`） |
| `2` | 参数 / 审批 / preflight 拒绝（整轮未 spawn 或部分 case 未 spawn） |
| `3` | 适配器内部错误（`internal_error` / `watchdog_error` / `worker_error` / `finalize_error` / `watchdog_no_response`，或 `wall_trigger=internal` 的 `UNDECIDABLE`） |

> **口径**：`UNDECIDABLE` 若属适配器内部错误 → exit 3；否则按非 PASS → exit 1。`BLOCKED` 若发生在 preflight → exit 2；若发生在运行中资源断言 → exit 1。

> **批内修订留痕（2026-11-07，group lead）**：本节原文为「`1` | 存在非 `PASS` 的 case（`FAIL/TIMEOUT/STALL/BLOCKED/UNDECIDABLE`）；`3` | 适配器内部错误（证据写失败、无法建立观测等）」。现文明确三分：内部错误的 `UNDECIDABLE` → exit 3；preflight `BLOCKED` → exit 2；运行中资源 `BLOCKED` → exit 1。理由：与实现 `main()` 的既有映射对齐并消除歧义；依据：GN-004 R1 观察 S4；该修改在 R1 后、R1b 前完成，待 R1b 复核。

---

## 六、证据契约（冻结）

### 6.1 目录与文件

```text
<evidence-dir>/
  summary.json                  # 聚合：run_id / args / preflight / cases / wall / 退出码
  adapter.log                   # 适配器自身日志（含 watchdog 决策）
  <case-id>/
    result.json                 # 单 case 六值结果（H8 字段）
    time_wall.json              # 墙值与审批留痕、wall_actual、wall_violation
    preflight.json              # spawn 前机判结果
    cmd.json                    # argv / cwd / env(白名单) / pid / creationflags
    stdout.log                  # 子进程 stdout（重定向，非 PIPE）
    stderr.log                  # 子进程 stderr（重定向，非 PIPE）
    progress.txt                # TEST_WALL_PROGRESS_FILE（若脚本写）
    resources.json              # 运行中资源采样（avail / rss / 峰值）
    orphans.json                # 结束后 orphan 核验
```

### 6.2 `result.json` 必填字段

```json
{
  "case_id": "string",
  "script": "string",
  "argv": ["..."],
  "cwd": "string",
  "status": "PASS|FAIL|BLOCKED|UNDECIDABLE|STALL|TIMEOUT",
  "reason": "string",
  "exit_code": 0,
  "wall_actual": 1.23,
  "wall_limit": 120.0,
  "wall_violation": false,
  "started_at": "ISO8601",
  "finished_at": "ISO8601",
  "evidence": {
    "dir": "...",
    "result_json": "...",
    "time_wall": "...",
    "preflight": "...",
    "cmd": "...",
    "stdout": "...",
    "stderr": "...",
    "progress": "...",
    "resources": "...",
    "orphans": "..."
  },
  "resource": {
    "avail_mb_before": 0.0,
    "avail_mb_min": 0.0,
    "adapter_rss_mb_max": 0.0,
    "child_rss_mb_max": 0.0,
    "rss_limit_mb": 1024.0,
    "avail_floor_mb": 6144.0,
    "blocked_reason": null
  },
  "orphans": []
}
```

> `reason` 对非 PASS 必须非空；`TIMEOUT/STALL` 必须带触发的墙类别与当时 `wall_actual`；`BLOCKED` 必须带 `approval_required` / `human_approval_required` / `resource` / `script_not_found` 之一。

### 6.3 `summary.json` 必填字段

`run_id` / `generated_at` / `args_effective`（含审批与并行）/ `preflight`（聚合）/ `cases`（每 case 摘要：id / status / wall_actual / exit_code / reason）/ `counts`（六值计数）/ `exit_code` / `whole_wall` / `wall_actual_total`。

---

## 七、时间墙语义（冻结）

### 7.1 判定优先级

1. **preflight 拒绝** → `BLOCKED`，不 spawn（审批 / 资源 / 脚本不存在）。
2. spawn 后每次 watchdog tick 依次判：
   - 资源断言触发（RSS / avail）→ 杀树 → `BLOCKED(resource)`（`wall_violation=true`）。
   - `now - start >= case_deadline` 或 `now - run_start >= whole_deadline` → 杀树 → `TIMEOUT`。
   - `now - last_heartbeat >= stall_s` 且未到 deadline → 杀树 → `STALL`。
   - 子进程已退出 → 按 `exit_code` → `PASS` / `FAIL`。
3. 同一 tick 同时满足 deadline 与 stall → **deadline 优先**（`TIMEOUT`）。
4. 适配器内部异常 → `UNDECIDABLE`（必须带 `reason` 与已落证据），不得吞掉。

### 7.2 代码级墙硬约束

- 主墙必须是适配器内 **watchdog 线程**（`threading.Thread` / `time.monotonic`）；`Popen.wait(timeout=...)` 仅用于清理期短等待。
- 单个观测 / 等待步骤必须有显式上限（`step_timeout_s`），不得出现无上限 `join()` / `wait()` / 轮询。
- 所有等待必须可中断（watchdog 置终止标志 + 短 tick），不得 `sleep` 到总 deadline 才反应。
- `finally` 必须：关闭文件句柄、杀残留 PID 树、落 `orphans.json`、写 `result.json`（即使异常）。

### 7.3 自测场景（S1–S12，冻结）

| ID | 场景 | 缩小参数 | 期望 |
|---|---|---|---|
| **S1** | 快脚本 PASS | case=2s / stall=5s | `PASS` |
| **S2** | 超 case 墙 | case=1.5s / stall=5s / whole=20s | `TIMEOUT`，`wall_violation=true` |
| **S3** | 无 heartbeat | case=8s / stall=1s / whole=20s | `STALL`，`wall_violation=true` |
| **S4** | 并行 3 快脚本 | `--parallel 3` / case=2s | 3×`PASS` + 3 独立证据子目录；`effective_concurrency` 透出 |
| **S5** | `>120s` 无特批拒绝 | case=121s / whole=121s，无审批 flag | exit 2，`BLOCKED`，**未 spawn**，`wall_actual=0.0` |
| **S6a** | 121s overrun 特批可用 | case=121s / whole=121s + `--approved-overrun` + ref | `PASS`，审批留痕 |
| **S6b** | 301s human 特批可用 | case=301s / whole=301s + `--human-approved` + ref | `PASS`，审批留痕 |
| **S6c** | 301s 缺 human 拒绝 | case=301s / whole=301s + 仅 overrun | exit 2，`BLOCKED(human_approval_required)` |
| **S7** | 无 orphan | 全部场景后 token 扫描 + 每 case `orphans.json` | 0 命中 / 全空 |
| **S8** | 资源合成 + 并发 cap | 纯函数注入 | avail 低/高/RSS 判定；`cap_concurrency` 高/低/1/未知四组 |
| **S9** | schema 断言 | 读取已生成 `result.json` | 六值合法；必填字段齐全；TIMEOUT/STALL `wall_violation=true`；S5 语义成立 |
| **S10** | FAIL + UNDECIDABLE 样本 | 快脚本 `exit 7` → `FAIL`；内部错误映射纯函数 → `UNDECIDABLE`/exit 3 | 覆盖六值中未演练的两值；不制造真实内部故障 |
| **S11** | `BLOCKED(resource)` 端到端（preflight） | `--avail-floor-mb` 设不可能值 + 快脚本 | preflight `BLOCKED(resource)`，exit 2，**未 spawn**，`blocked_reason` 含 `resource` |
| **S12** | `BLOCKED(resource)` 端到端（运行中 RSS） | `--rss-limit-mb 1`（1MB）+ 静默 sleep 脚本；case=5s / stall=5s / whole=15s | 已 spawn 后 watchdog 采样触发 `resource_rss_high` → kill + `BLOCKED`，exit 1，`wall_violation=true`，`blocked_reason` 含 `resource_rss_high`，无 orphan |

> 总墙 **<60s**；证据落 `test_reports/f40_test_adapter/self_test/<run>/`；自测自身亦守「文件重定向、无 PIPE、有界等待、finally 清理、不递归 `--self-test`」。

---

## 八、A / B / RT 全覆盖

| 通道 | 适配器角色 | 不得替代 |
|---|---|---|
| **A 过饱和机械化测试** | 运行单测 / 测试脚本 / 探针，统一墙、资源、证据、退出码 | 不替代 per-test 断言与覆盖审计 |
| **B MDLT** | 运行 MDLT 探针脚本，提供外层代码级墙 + 资源门 + 证据契约；脚本自身仍必须实现 AGENTS §4.13 MDLT v2 前置门 / 四值判据 | 不替代 MDLT 前置门、器械自检、红先证、四值语义 |
| **RT 红队** | 运行红队剧本，统一墙与证据；支持 `--parallel` 多发 | 不替代红队判据与对抗设计 |

> **口径**：适配器是**入口与墙的执行者**，不是判据的生产者；A/B/RT 的 oracle 仍在各自脚本 / 人类签收。

---

## 九、红线（任一违规 = 不通过）

1. 禁止 `stdout=PIPE` / `stderr=PIPE`（管道死锁）。
2. 禁止把 `subprocess.run(timeout=)` 作为唯一墙 / 主墙。
3. 禁止按进程名、端口、路径模糊匹配杀进程；只能按适配器记录的 PID 树。
4. 禁止在 `>120s` / `>300s` 缺审批时 spawn。
5. 禁止把 `TIMEOUT/STALL/BLOCKED/UNDECIDABLE` 落成空 / `False` / 空数组。
6. 禁止修改任何现有测试脚本；禁止写 `AGENTS.md` / `current-note.md` / `public/**` / `opencode/**` / `.eureka/**` / 产品代码。
7. 禁止在证据缺失时宣称 PASS；禁止 group lead / 叶自行宣称整体闭合。
8. 禁止把自测 / 试用包装成「已闭合」——结论只能是「可进入主线程 AGENTS 强化」或「未闭合 + 残差」。

---

## 十、闭合标准（交 GN-004 / 上级）

| # | 判据 | 证据 |
|---|---|---|
| C1 | CLI 契约完整 | `--help` 输出 + 参数解析用例 |
| C2 | 代码级墙成立 | 源码（Popen + watchdog + monotonic）+ 自测 S2/S3 |
| C3 | 无 PIPE | 源码 / 文本检索无 `stdout=PIPE` / `stderr=PIPE` |
| C4 | 资源门成立 | 合成资源用例 + `resources.json` |
| C5 | 并行 / 多发成立 | 自测 S4（3 并行全 PASS）+ 独立证据子目录 |
| C6 | 审批门成立 | 自测 S5/S6（拒绝 + 特批可用） |
| C7 | 清理无 orphan | 自测 S7 + `orphans.json` |
| C8 | 六值 + 墙字段完整 | 自测 S9 schema 断言 |
| C9 | README 完整 | 文件含六项必备内容 |
| C10 | 真实试用 | `trial/`：`python -c print('ok')` PASS + 现有短脚本 PASS |
| C11 | GN-004 无 HARD / SOFT_BLOCK | GN-004 审查记录 |
| C12 | 写面合规 | 变更文件清单全部落在授权写面内 |

---

## 十一、失效条件

- 平台：非 Windows 时 `CREATE_NO_WINDOW` / `taskkill` 语义不成立 → 需移植（当前仅 Windows 支持）。
- Python < 3.8（`subprocess` / `psutil` 兼容性）/ 无 `psutil` 时降级为 `ctypes` 资源读数。
- 脚本依赖交互式 stdin / TTY → 适配器不提供（stdin = DEVNULL）。
- 脚本自行 `DETACHED_PROCESS` 或跨用户拉起孙进程 → 可能逃出 PID 树终止；属**已知残余风险**，须在 README 与结果 `orphans` 中显式标注，不静默。
- 脚本把输出写成二进制大文件 / 不写 progress → heartbeat 仅靠 stdout/stderr 文件增长，可能被 `stall` 误判；脚本应写 `PROGRESS` 行。
- 后续若引入 CI 强制拦截（禁止绕过适配器直跑），需另立迁移批；本批只提供入口纪律 + README。

---

## 十二、G2 与全局

- **G2 = N/A**（理由：本支线为组级工具支线，不改 `current-note.md`、不改全局现状；`AGENTS.md` 强化由主线程在 GN-004 后另行授权执行）。
- 本文件**不宣告闭合**；最终由主线程 / 人类裁决。

---

## 十三、变更与留痕

- 变更文档：`.trae/documents/20261107_模块0_测试入口适配器.md`（rules-6 s302 模板）。
- 四锚：本目录 `spec.md` / `topology.md` / `tasks.md` / `checklist.md`。
- note：本目录 `note.md`。
- 证据：`test_reports/f40_test_adapter/{self_test,trial,gn004}/**`。

---

## 十四、2026-11-08 H 裁决对齐（H-1..H-8；append-only）

> **性质**：S5 全量裁决对齐批 `W3-H` 对 f40 的**口径定形**。**不宣称 F40 全局闭合、不代签人类裁决、不跑 live/测试**。逐项与证据见 `ledger/w3h_f40_brief.md`。
> **输入**：`s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,volume_04_alignment}.md` + `human_review/DECISION_SHEET.md`（只读）。

### 14.1 G1–G7 状态（H-1 基础）

| # | 判据 | 既有证据 | 判定 |
|---|---|---|---|
| G1 | self-test 15/15 | `self_test/20261106T173336Z_31060`（8.635s）/ `20261106T172321Z_28704`（9.567s） | 接受 |
| G2 | trial 4/4 | `trial/{T1_python_ok,T2_existing_script,T3_parallel}/**` | 接受（范围受限：非 MDLT） |
| G3 | GN-004 R1/R1b/R2 | `gn004/{R1,R1b,R2}_review.md` 均警示放行 | 接受（≠闭合） |
| G4 | 四锚 + note | 本目录 | 接受 |
| G5 | 证据齐备 | self-test / trial 目录 | 接受（静态抽检） |
| G6 | AGENTS 上提（文本） | 根 `AGENTS.md` v46 §4.10/§4.13/§4.16 | 接受（文本） |
| G7 | 人类签收 / 全局闭合 | 无 f40 证据面签收记录 | **待人类（不代签）** |

- **H-1 口径**：人类裁决「接受签收」→ **G1–G6 接受**；**G7 签收记录待**（本叶不伪造、不写「已签收」）。签收的是适配器自身 G1–G7，不是所有残余完成。
- **H-2 口径**：§4.10 / §4.13 / §4.16 的 F40 条款**正式全局强制**；绕过适配器 = 违规；后续修改走 GN-004 + 人类。根 AGENTS 文本已上提，本叶**不改根 AGENTS**。

### 14.2 H-3..H-8 定形

| ID | 裁决 | 定形口径 |
|---|---|---|
| **H-3** | A | 维持 **A**：root 自然退出只报告、不自动清扫；唯一硬底线 = **不得因残留导致集群卡死（一级事故）**；`PASS` 不因 orphan 自动改；其他归因下沉；detached 红先证只证该底线；不实现 B/C 清扫。 |
| **H-4** | C | 默认 `BLOCKED(resource_unverifiable)`；`--allow-unknown-avail` → 放行并 `degraded=true`；随 **N3**；CI/闭合门更严口径按支线另定。 |
| **H-5** | A | **不设全局 B0/B1 迁移批次门**；各支线 owner 就地适配并留痕；F40 只保「唯一入口 + 墙执行」，不扩权、不代改他支线脚本。 |
| **H-6** | N0 | **N0 立即**：Windows-only；非 Windows 结果只能 `BLOCKED`/`UNDECIDABLE`；N1–N3 后置。 |
| **H-7** | R2 非 F40 | `.eureka/skills/**` mtime 非 F40；具体写者**当前不可判定**；不假装坐实；如需追查另立取证。 |
| **H-8** | 统一更新 | **主线程 closeout** 统一文档引用：`173336Z_31060` = 8.635s；根 AGENTS `9.567→8.635`；R2-N2 终态；**只改引用、不改判据、不是 current-note**。本叶不改。 |

### 14.3 残余（W7-5）

- 迁移 / CI / 非 Windows / O4 / O6：本批只登记口径与排期，**未执行**（详见 `tasks.md §七` / `topology.md §九`）。
- **不宣称**：F40 全局闭合 / G7 签收完成 / 迁移完成 / CI 强制 / 非 Windows 移植 / O4·O6 关闭。
