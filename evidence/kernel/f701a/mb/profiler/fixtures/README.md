# MB-2 fixtures —— 合成 Profiler trace（`measurement_scope="fixture"`）

> 定位：live 装置窗口缺失时，仍能让**段归属判据**可执行、可复算、可红先证。
> **不是** live 证据；任何消费方不得把本目录数据当产品或环境结论。
> 三份文件：`terminal.trace.json` / `state_only.trace.json` / `noop.trace.json`。

## 1. 生成方式（可复算）

```text
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f701a/mb/profiler/analyze_trace.py \
  --script-arg --gen-fixtures --script-arg --seed --script-arg 701 \
  --cwd D:\eureka_agent --case-id mb2_gen_fixtures \
  --evidence-dir test_reports/f701a/mb/runs/<utc>_mb2_gen \
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

- **seed = 701**（固定；换 seed = 换样本，必须新目录、旧样本不覆盖）。
- 基准时钟 `FIXTURE_BASE_EPOCH_MS = 1794476378000.000`（epoch ms，合成基准，非真实捕获）。
- 时间戳 = 基准 + 逐 mark 累积 delta；delta 由脚本内 **LCG** 生成：
  `x ← (1103515245·x + 12345) mod 2^31`；`delta = lo + (x mod 1000)/1000 × (hi − lo)`，保留 3 位小数。
- 每个 mark 的 `(lo, hi)` 区间见 `analyze_trace.py::FIXTURE_DELTAS`；区间即「合成口径」，不声称真实分布。

## 2. 三类事件的口径

| 事件 | marks | commit_count | 含义 |
|---|---|---|---|
| `terminal` | 11/11 全 | 1 | 终止事件：完整段分解样本 |
| `state_only` | 11/11 全 | 1 | 单节点状态 tick：完整段分解样本（量级更小） |
| `noop` | 11 个 mark **键全在、值全空**（`{}`）| 0 | 无变化对照：只校验 `commit_count == 0`，不做段分解 |

> **noop 的 mark 语义澄清（显式偏差登记）**：spec §3.1b 的「缺任一 mark → 该 trace 不可用于段分解」针对**用于段分解的 trace**。
> `noop` 在物理上不产生 commit/paint，若伪造 mark 值即等于伪造观测。故本目录的 `noop` 保留**完整 mark 键**（`marks.<stage> = {}`，`mark_counts` 全 0，`marks_absent_by_design` 显式列名），
> 分析器对 `noop` 只执行 `commit_count == 0` 断言；若 commit 出现即 `UNDECIDABLE(state_tick_leak)`。

## 3. 时间戳与段值（seed=701，实生成后回读，可复算）

`terminal`（target `fixture-terminal-701`）：

| mark | epoch ms | delta (ms) |
|---|---|---|
| frame_emit | 1794476378000.000 | — |
| stream | 1794476378029.050 | 29.050 |
| store_pre | 1794476378029.331 | 0.281 |
| store_post | 1794476378029.403 | 0.072 |
| render_start | 1794476378043.958 | 14.555 |
| render_end | 1794476378045.109 | 1.151 |
| label_end | 1794476378046.441 | 1.332 |
| label_layout | 1794476378047.841 | 1.400 |
| iso | 1794476378049.698 | 1.857 |
| commit | 1794476378051.386 | 1.688 |
| paint | 1794476378058.408 | 7.022 |

段：`render=1.332 / label=1.400 / iso=1.857 / layout=1.688 / paint=7.022`；
`sum = render+label+iso+layout = 6.277`，`total = commit − render_end = 6.277`，`abs_err = 0.000`。

`state_only`（target `fixture-state_only-701`）：span 13.351ms；
`render=0.325 / label=0.900 / iso=1.014 / layout=0.805 / paint=3.022`，`abs_err = 0.000`。

## 4. 完整性 / 校验

- `noop.trace.json` 的 `commit_count = 0` 且 `commit_events = []`。
- 三份文件 `sha256` 见各次 `--gen-fixtures` 的 `stdout.log`（`FIXTURES_OK` 行）与 `profiler_*.json` 的 `trace_sha256`。
- 复算段值：

```text
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f701a/mb/profiler/analyze_trace.py \
  --script-arg --trace --script-arg test_reports/f701a/mb/profiler/fixtures/terminal.trace.json \
  --script-arg --event --script-arg terminal \
  --cwd D:\eureka_agent --case-id mb2_green_terminal \
  --evidence-dir test_reports/f701a/mb/runs/<utc>_mb2_green \
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```
