# F701 E0b · M2LOOP closed-loop 压载装置

> 身份：E0b closed-loop 压载装置（`E0B-CLOSED-LOOP`）。
> 目的：把 M2 从「注入完再测尾流」改为 **closed-loop 持续压载**——客户端持续发下一轮，直到稳态窗结束；同一探针可在 `baseline`（opencode adapter）与 `fixed/adaptive`（A0 网关）两臂上跑。
> 唯一入口：`tests/_harness/test_entry_adapter.py`（F40）。本装置不直跑 live。

---

## 1. 文件

| 文件 | 作用 |
|---|---|
| `metrics/probe_m2_loop.py` | M2LOOP 探针（入口 / 器械自检 / 六值 / result 落盘） |
| `metrics/loop_lib.py` | closed-loop 负载引擎（worker / 窗口 / deadline / 指标装配 / effective 规则复用） |
| `metrics/LOOP_README.md` | 本文件 |
| `arms/run_case.py` | 新增 `--metric M2LOOP` 与参数透传（起臂语义未改） |

> 未改：`probe_lib.py` / `probe_m1/m2/m3/m4.py` / `redfirst.py` / `recompute.py` / `probe_manifest.json` / `baseline_adapter.py`。

---

## 2. 负载模型（closed-loop，写死）

```
PROBE (probe_m2_loop)
 ├─ LoopEngine
 │   ├─ worker_0 .. worker_{N-1}           (--n，默认 100)
 │   │     loop until window_deadline:
 │   │       POST /session              → 新会话
 │   │       POST /session/{id}/prompt   → 短 prompt
 │   │       poll GET /session/{id}/state (+ /message for baseline)
 │   │         until 完成判定
 │   │       → 立刻下一轮（新会话）
 │   ├─ health monitor  (每 100ms GET /healthz → queue_depth / queue_depth_max)
 │   └─ 时间轴：warmup → steady(window) → deadline → drain
 └─ 读 DB `event` 表：events_total / events_in_window + effective 规则
```

时间轴：

```
t0 ─────── warmup ─────── window_start ─────── window_deadline ─── drain_deadline
   全部 worker 至少 1 轮            持续发（closed-loop）          不再发起新 turn
   （或 --warmup-ms 到点开窗）      --steady-ms                   在途等待 ≤ --drain-ms
```

- **窗口开始** = 全部 worker 至少完成 1 轮；若 `--warmup-ms`（默认 1000）先到，则到点开窗（warmup 是上限，不无限等慢 worker）。
- **窗口内持续发**：不是「先注入再等」，worker 在窗口内完成一轮就立刻开下一轮（新会话）。
- **截止即停**：`window_deadline` 后不再发起新 turn；在途 turn 可继续到 `drain_deadline`，未完成记 `in_flight_at_end`。

---

## 3. 两臂完成判定（**唯一**臂差异）

同一探针、同一负载；臂差异只允许「完成判定」这一处：

| 臂 | 完成判定 |
|---|---|
| `baseline`（opencode adapter） | `state != busy` **且** `GET /session/{id}/message` 消息数 `>= 2` |
| `fixed` / `adaptive`（A0 网关） | `state == terminal` |

其余（建会话 / 发 prompt / 窗口 / 计数 / effective 规则 / 六值）完全一致。

---

## 4. 指标（原始 + 归一化两套，写入 `value` 与 `evidence.detail`）

原始：

| 指标 | 定义 |
|---|---|
| `completed_sessions` | 完成判定的会话数（closed-loop 下每轮一个新会话，故 = turn 数） |
| `completed_turns` | 完成的 turn 数 |
| `events_total` | 本 case DB `event` 表全量行数 |
| `events_in_window` | `appended_at_ms ∈ [window_start, window_end+grace]` 的行数（grace 默认 250ms，抵消 mirror 观测时延） |
| `window_s` | 实测稳态窗时长（`window_deadline - window_start`） |
| `queue_depth_max` | `max(本地在途峰值, healthz 采样峰值, healthz 累计 max)` |
| `in_flight_at_end` | drain 结束仍在途的 turn 数（**int，含 0；始终记录**） |
| `errors[]` | 建会话 / prompt / turn 失败记录 |

归一化（分母取 `window_s`，除非注明）：

| 指标 | 定义 |
|---|---|
| `completed_sessions_per_s` | `completed_sessions / window_s` |
| `completed_turns_per_s` | `completed_turns / window_s` |
| `events_per_s_window` | `events_in_window / window_s` |
| `events_per_s_total` | `events_total / total_elapsed_s` |
| `events_per_session` | `events_total / completed_sessions` |
| `events_per_turn` | `events_total / completed_turns` |
| **`window_share`** | `events_in_window / events_total`（上一轮 12.9× 的核心解释项，**必须落盘**） |

有效事件（复用 `run_0/diag/diaglib.py` 的 effective 机判规则；只读 import；失败则内联同规则并标 `effective_rule_source=inline_fallback`）：

| 指标 | 定义 |
|---|---|
| `effective_events` | 全量事件的 effective 计数 |
| `invalid_events` | `events_total - effective_events` |
| `effective_per_s` | `effective_events / window_s` |
| `effective_events_in_window` | 窗口内事件的 effective 计数 |
| `effective_rule_source` | `diaglib_import` / `inline_fallback` |

---

## 5. 费用 / API 上限语义（`--max-api-calls`）

- 默认 `0 = 不限`（fake 自测）。
- 计数覆盖 worker 的 `POST /session` / `POST prompt` / `GET state` / `GET message`（health 采样不计）。
- 超限：立刻置 `capped=true`、停止发起新 turn、按 drain 收尾；`value` 与 `detail` 均带 `capped`。
- 另记 `billable_calls` = `POST /session` + `POST prompt`（费用真正来源），供 real 臂估算成本；上限本身按 `api_calls` 执行。
- **real 臂**请用 `--max-api-calls` 设硬费用上限；本包自测全 fake，不打真实 API。

---

## 6. 入口与墙

```
python tests/_harness/test_entry_adapter.py \
  --script modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/arms/run_case.py \
  --script-arg --arm --script-arg {baseline|fixed|adaptive} \
  --script-arg --metric --script-arg M2LOOP \
  --script-arg --run-dir --script-arg <case_dir> \
  --script-arg --n --script-arg 100 \
  --script-arg --steady-ms --script-arg 5000 \
  --evidence-dir <evidence_dir> \
  --case-timeout-s 110 --whole-timeout-s 110
```

`run_case.py` 透传：`--n` / `--steady-ms` / `--warmup-ms` / `--drain-ms` / `--max-api-calls`（另新增 `--min-window-share`）。

代码级墙：

| 维度 | 值 | 实现 |
|---|---|---|
| step | ≤30s | `lib.Wall` + 每 turn 绝对 deadline |
| case | ≤110s | `lib.Wall`（探针内部再 clamp 到 110s） |
| stall | 30s 无进展 | `lib.Wall.progress` 心跳 + `check()` |
| 第二层硬墙 | `threading.Timer` + `os._exit(97)` | `loop_lib.LoopEngine`（`case+2s`） |

六值：`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`。超时 / 不可判定**不写成空值**。

状态口径：

- 器械自检不成立（DB 不可读 / 窗口未开 / effective>total / 实例归属不一致 / `in_flight_at_end` 非 int）→ `UNDECIDABLE`。
- 完成后零会话且有错误 → `UNDECIDABLE`（负载未观测）；零会话且无错误 → `FAIL`。
- `completed_sessions_per_s <= 0` 或 `window_share < --min-window-share` → `FAIL`。
- 其余（负载真实发生 + window_share 达标）→ `PASS`。

复算命令（读已落盘 result，不再发负载）：

```text
python -c "import json;d=json.load(open(r'<run-dir>/M2LOOP.<arm>.json',encoding='utf-8'));print(d['status'],d['value'])"
```

---

## 7. 自测（真跑，经 F40）

命令（两案同形，仅 `--arm` 不同）：

```text
# fake 基线
python tests/_harness/test_entry_adapter.py \
  --script modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/arms/run_case.py \
  --script-arg --arm --script-arg baseline --script-arg --metric --script-arg M2LOOP \
  --script-arg --run-dir --script-arg evidence/kernel/f701_eureka_prokaryon/run_0/loop_selftest/baseline4/case \
  --script-arg --n --script-arg 20 --script-arg --steady-ms --script-arg 3000 \
  --evidence-dir evidence/kernel/f701_eureka_prokaryon/run_0/loop_selftest/baseline4/adapter \
  --rss-limit-mb 1536 --approval-ref f701-e0b-closed-loop-baseline \
  --case-timeout-s 110 --whole-timeout-s 110

# fake A0
python tests/_harness/test_entry_adapter.py \
  --script modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/arms/run_case.py \
  --script-arg --arm --script-arg fixed --script-arg --metric --script-arg M2LOOP \
  --script-arg --run-dir --script-arg evidence/kernel/f701_eureka_prokaryon/run_0/loop_selftest/fixed2/case \
  --script-arg --n --script-arg 20 --script-arg --steady-ms --script-arg 3000 \
  --evidence-dir evidence/kernel/f701_eureka_prokaryon/run_0/loop_selftest/fixed2/adapter \
  --case-timeout-s 110 --whole-timeout-s 110
```

实际结果（`--n 20 --steady-ms 3000`，最终证据 run：`baseline4` / `fixed2`）：

| 项 | baseline | fixed (A0) |
|---|---|---|
| status | PASS | PASS |
| n | 20 | 20 |
| window_s | 3.0 | 3.0 |
| completed_sessions | 6 | 217 |
| completed_turns | 6 | 217 |
| events_total | 209 | 651 |
| events_in_window | 122 | 502 |
| **window_share** | **0.5837（58.37%）** | **0.7711（77.11%）** |
| events_per_s_window | 40.67 | 167.33 |
| effective_events | 114 | 651 |
| queue_depth_max | 20 | 10 |
| in_flight_at_end | 0 | 0 |
| case wall（适配器 `wall_actual`） | 18.236s | 11.977s |
| 是否超墙（≤110s） | 否 | 否 |

**vs 旧尾流口径 ≈ 7%（baseline 7.13% / A0 1.60%）**：

- baseline `window_share=58.37%` ≈ **8.2×** 旧 baseline 尾流（7.13%），≈ **36.5×** 旧 A0。
- fixed `window_share=77.11%` ≈ **10.8×** 旧 baseline 尾流，≈ **48.2×** 旧 A0。
- 两案均满足自测断言：`window_share` 显著 > 7%、`completed_sessions_per_s > 0`、`in_flight_at_end` 有记录（int）、`effective_events ≤ events_total`。

证据落点：

- `evidence/kernel/f701_eureka_prokaryon/run_0/loop_selftest/baseline4/adapter/**`（F40 证据）+ `.../baseline4/case/M2LOOP.baseline.json`
- `evidence/kernel/f701_eureka_prokaryon/run_0/loop_selftest/fixed2/adapter/**` + `.../fixed2/case/M2LOOP.fixed.json`

---

## 8. 器械自检

`db_readable` / `window_opened` / `completed_sessions_gt_0` / `completed_sessions_per_s_gt_0` / `window_share_ge_min` / `effective_le_total` / `in_flight_at_end_recorded` / `instance_offset` / `instance_http_port`。

- 阻塞项（前四项 + `effective_le_total` + 实例归属）不成立 → `UNDECIDABLE`（不得报产品红/绿）。
- 负载闸门（完成率 / window_share）不成立 → `FAIL`。

---

## 9. 未决问题（不自行裁）

1. **baseline 子进程 RSS 门**：opencode serve 在 closed-loop 下会随会话数增长（自测 baseline2 采样峰值 1007MB，触达 F40 默认 1024MB → `BLOCKED(resource)`）；本次按项目既有先例用 `--rss-limit-mb 1536 --approval-ref` 复跑（avail ≥14GB）。是否应把「opencode baseline 重载运行器」纳入 1536 常设例外，或改为按会话数受控清理，交人类裁决。
2. **warmup 语义**：本实现以 `--warmup-ms` 为上限（全 ready 提前开窗，否则到点开窗）。若要求「必须全 worker 完成 1 轮才开窗」，慢 worker 会拉长 warmup 并可能挤占 steady 窗，需明确取舍。
3. **`effective_per_s` 分母**：本实现取 `window_s`；若应取 total elapsed 或「有效事件只计窗口内」，需口径确认。
4. **residual orphan 观察**：本机存在多个无监听端口的 `opencode.exe`（非本装置记录的 PID，父进程为交互 PowerShell）。未按名 / 按端口清理（遵守 §4.15）；是否为历史支线残留需归属方确认。
