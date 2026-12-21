# E0-REAL-ARM（真实 provider 基线臂）

> 定位：`arms/` 的**真实 provider 臂**装配说明 + 本轮 real 实测证据索引。
> 不替代正式 `threshold_manifest`；本目录仍是观测装配层，不改探针 / manifest / 既有 verdict。

## 1. 新增/改动

| 文件 | 作用 |
|---|---|
| `arms/arm_env_real.py`（新增） | `start_baseline_real(run_dir, offset, model="deepseek/deepseek-v4-pro", port=0, small_model="deepseek/deepseek-v4-flash")`：隔离 XDG + catalog seed + 内存密钥 env 注入 + 真实 provider opencode serve；mirror / `baseline_adapter` **原样复用**；`stop()` 直接复用 `arm_env.stop` |
| `arms/run_case.py`（扩参） | 新增 `--provider {fake,real}`（默认 `fake`，向后兼容）与 `--case-id`；real 仅对基线臂生效（处理臂无模型）。新增 `events_dump.json`（每案事件导出，`data_head` 截断 200）与 `secret_check.json`（仅 real 基线：auth.json 副本数 / 密钥子串落盘扫描） |

`baseline_adapter.py` / `mirror.py` / `metrics/**` / `run_0/{baseline,treatment_*,analysis}/**` / `verdict.json` **零改动**。

## 2. 密钥纪律（零落盘）

- 只读 `~/.local/share/opencode/auth.json` → `["deepseek"]["key"]` **进内存**；
- 仅通过 opencode **子进程 env** `DEEPSEEK_API_KEY` 注入；配置 `opencode.json` 内**不含密钥**；
- 不写任何 auth.json 副本 / 凭据文件；
- 每案结束时 `secret_disk_check()` 扫描整棵隔离 root（全部文本文件 <32MB）：
  `auth_json_copy_count == 0` 且 `key_substring_hits == []`。

零落盘证明（本轮实际命令与结果）：

```powershell
Get-ChildItem -Recurse "D:\eureka_agent\evidence\kernel\f701_eureka_prokaryon\run_0\real_baseline","D:\eureka_agent\evidence\kernel\f701_eureka_prokaryon\run_0\real_treatment" -Filter auth.json | Measure-Object
# Count : 0
```

6 份 `secret_check.json`（5 正式案 + 1 冒烟案）均 `ok: true`。

## 3. 如何跑（经 F40 唯一入口）

基线（real）：

```powershell
python tests/_harness/test_entry_adapter.py `
  --script modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/arms/run_case.py `
  --script-arg=--arm --script-arg=baseline `
  --script-arg=--metric --script-arg=M1 `
  --script-arg=--run-dir --script-arg=<evidence-dir>/<case-id> `
  --script-arg=--samples --script-arg=10 `
  --script-arg=--offset --script-arg=49 `
  --script-arg=--provider --script-arg=real `
  --script-arg=--case-id --script-arg=<case-id> `
  --evidence-dir <evidence-dir> --case-id <case-id> `
  --case-timeout-s 120 --whole-timeout-s 120 --rss-limit-mb 1536
```

处理臂（无模型，`--provider` 不参与）：

```powershell
... --script-arg=--arm --script-arg=fixed --script-arg=--metric --script-arg=M2 `
    --script-arg=--run-dir --script-arg=<evidence-dir>/<case-id> `
    --script-arg=--n-sweep --script-arg=20 --script-arg=--offset --script-arg=50 ...
```

口径说明：

- `--rss-limit-mb 1536`：opencode 子进程树实测 ≈1.05GB（> 默认 1024MB 门）。沿用既有 baseline 证据的 `1536` 口径（F40「重载运行器例外」，仍受 `avail ≥ 6144MB` 与每案独立 preflight 约束）；**该例外尚未经本轮人类显式签认**，见 §8 未决项 1。
- 每案墙 120s（run_case 内墙 110s）；本轮实测最大 54.6s，无 OVERRUN_REQUEST。
- 端口：offset 49 → opencode 优先 23382；offset 50 → 23383；adapter 随机口。共享核 4096 / 桥 8770 / Cherry 23333 未触碰。

## 4. 本轮 real 实测（2026-11-10）

`run_0/real_baseline/`：M1 ×2（`--samples 10`）、M2 ×2（`--n-sweep 20`）、M3 ×1（`--n-sweep 1,10`）
`run_0/real_treatment/`：同形（`--arm fixed`）

| 臂 | 案 | 适配器 | probe | 数值 | samples_n | 墙(s) |
|---|---|---|---|---|---|---|
| baseline | M1_real_run1 | PASS | met | p50 **397.5ms** / p95 506.7ms | 10 | 17.181 |
| baseline | M1_real_run2 | PASS | met | p50 **410.5ms** / p95 561.5ms | 10 | 17.197 |
| baseline | M2_real_run1 | PASS | met | eps **11.909** / qmax **1** / 注入 **20/20** | 34 | 17.209 |
| baseline | M2_real_run2 | PASS | met | eps **13.859** / qmax **1** / 注入 **20/20** | 34 | 16.676 |
| baseline | M3_real_run1 | PASS | met | N=1 **-0.268MB/s**、N=10 **0.201MB/s** | 80 | 54.558 |
| fixed | M1_real_run1 | PASS | met | p50 **42.5ms** / p95 70.75ms | 10 | 9.916 |
| fixed | M1_real_run2 | PASS | met | p50 **37.5ms** / p95 72.8ms | 10 | 9.368 |
| fixed | M2_real_run1 | PASS | met | eps **1.377** / qmax **4** / 注入 **20/20** | 48 | 12.994 |
| fixed | M2_real_run2 | PASS | met | eps **1.379** / qmax **3** / 注入 **20/20** | 48 | 12.453 |
| fixed | M3_real_run1 | PASS | met | N=1 **2.711MB/s**、N=10 **0.546MB/s** | 80 | 48.339 |

- 全部案 `blocking selfcheck = []`；`wall_violation=false`；`alive_after[].alive=false`；端口全释放。
- 每案 `events_dump.json` 已落（基线读 mirror `arm.db`；处理臂读 gateway `treatment.db`）。
- 冒烟案：`run_0/real_baseline/_smoke/M1_smoke`（M1 `--samples 1`，PASS / p50 556ms）。

## 5. 费用 / 限流观察

**请求计数口径**：opencode 隔离日志 `baseline_root/data/opencode/log/opencode.log` 中
`message=stream` 行数 = 实际发生的 provider 流请求数（每行一次 `llm.stream`）。

| 案 | stream 请求 | ERROR | 429 / rate |
|---|---|---|---|
| baseline M1_run1 | 10 | 0 | 0 |
| baseline M1_run2 | 10 | 0 | 0 |
| baseline M2_run1 | 33 | 0 | 0 |
| baseline M2_run2 | 34 | 0 | 0 |
| baseline M3_run1 | 0 | 0 | 0 |
| fixed（全部） | 0 | 0 | 0 |

- **合计 87 次真实 provider 流请求**（M1 20、M2 67、M3 0；处理臂 0）。
- 未遇 429 / 限流 / 超时重试（`level=ERROR` 0 行）。
- 总耗时（10 案墙之和）：**≈215.9s**（不含冒烟 11.5s）；单案最长 54.6s（M3，80 个 RSS 样本）。
- 模型：`deepseek/deepseek-v4-pro`；config 另设 `small_model=deepseek/deepseek-v4-flash`（标题通路）。

## 6. 事件导出形状（`events_dump.json`）

```json
{"arm":"baseline","provider":"real","metric":"M1","case_id":"M1_real_run1",
 "cases":[{"case_id":"M1_real_run1","session_id":"ses_...","events":[
   {"event_id":"...","aggregate_id":"ses_...","seq":0,"type":"session.created.1",
    "data_head":"…(≤200 chars)…","appended_at_ms":1794...}]}],
 "counts_by_type":{"session.updated.1":…},"events_total":…,"sessions_total":…}
```

- 一个 case 内多会话时，`cases` 为**每会话一条**（`case_id` 相同、`session_id` 不同），保证事件不丢。
- 处理臂 `provider` 记为 `none`（无模型）。

## 7. 已知口径 / 偏置（必须随结论一起读）

1. **M1 real 实际中断的是 title 流**：opencode 在首个 user message 后先跑 `agent=title`（日志
   `small=true agent=title`）再进主 turn；真实 provider 下 title 耗时 > 探针的 busy→abort 窗口，
   故 M1 的 `interrupt → 静止` 落在 **title 流**上，长任务主 turn 被 abort 取消。
   fake 臂通过“极短 fake title”让中断落在主 turn（README §5-7 / §8），real 臂无此夹具。
   本报告的 M1 数值是**真实 provider 流的中断-静止时延**，但**不是**“长任务主 turn 的中断时延”。
2. **`small_model` 未生效**：日志显示 title 仍用 `deepseek-v4-pro`（配置 `small_model=deepseek/deepseek-v4-flash`）。
   费用按 pro 计；未擅自改内核，仅在文档登记。
3. **M2 队列面**：`queue_depth` = 适配器在途 prompt 请求数（已受理未完成），不是核内队列；
   real 下 `qmax` 1（基线）/ 3–4（处理臂），阈值 1000 远未触及。
4. **M3 不产生 provider 请求**：仅创建空会话测进程树 RSS；real/fake 的差别只在 opencode 进程基线内存。
5. **mirror `appended_at_ms` = 观察时刻**（≤5ms 轮询偏置），与 fake 臂同口径。
6. 本目录阈值仍为 **plumbing-only harness 阈值**，不得据此作正式结论判定。
7. **M3 事件导出为空是真实结果**：M3 只创建**空会话**（不注入 prompt）。基线 mirror 只映到
   `session.created.1`（10 行）；处理臂 gateway 对该路径不落事件（`events_total=0`）。这不是导出失败。

## 8. 未决（交人类裁决，不自行处置）

1. `--rss-limit-mb 1536` 的「重载运行器例外」是否对本轮 real 案**追认**（默认 1024MB 会 BLOCKED 全部基线 real 案）。
2. M1 real 的 title-stream 偏置是否需要在后续轮次用**本地 fake title + 真实主模型**夹具消除
   （该夹具会引入第二个本地 provider，属于“real 臂”口径变更，需人类裁定）。
3. `small_model` 未生效是否影响正式费用/时延口径的接受度（是否要求下一轮改用 agent 级 `title.model` 覆盖）。
