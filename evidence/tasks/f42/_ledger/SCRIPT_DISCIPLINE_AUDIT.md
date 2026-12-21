# f42 脚本纪律审计（SCRIPT_DISCIPLINE_AUDIT）

> 2026-11-27 · f42 支线 7D-1（脚本纪律改造叶）。
> 依据：`_ledger/SCRIPT_DISCIPLINE.md`（7C-1 事故后立）+ AGENTS §4.16「代码级时间墙」。
> 只读审计 + 最小侵入改造；本任务只写 `test_reports/f42/**`，未改产品代码。

## 一、审计统计

| 指标 | 数值 |
|---|---|
| 扫描 .py 总数 | **90**（仓内 f42=84 + `%TEMP%\opencode\f42_*.py`=6） |
| 有墙(代码级) | 16 |
| 有墙(协作式) | 1 |
| 仅外部 timeout（=不足） | 40 |
| 无墙 | 23 |
| N/A（库/被导入模块） | 10 |
| 风险高 / 中 | 0 / 10 |
| 本任务已改造 | **11**（10 个 MDLT 适配器 + harness/runner 入口） |

> 判定口径：`有墙(代码级)` = 线程/Timer/watchdog/`run_with_wall`；`仅外部timeout` = 只有 `subprocess.run(timeout=)`/`Popen.wait(timeout)`（按纪律不得单独作为时间墙）；`无墙` = 皆无；`协作式` = deadline 变量 + 每轮 check。

## 二、审计表（逐文件）

> `WALL = 有墙(代码级)` / `COOP = 有墙(协作式)`；本表由 `_harness/audit_scripts.py` 静态生成，「缺什么」按 summary 字段（deadline_s/wall_ms/iterations）、无界 while/迭代上限、finally 清理三类判定。

| 文件 | 类型 | 墙判定 | 缺什么 | 风险 |
|---|---|---|---|---|
| `mdlt/run_baseline_via_adapter.py` | adapter | 有墙(代码级·已改造) | —（已改造：watchdog+summary；子进程由 subprocess.run(timeout) 自终止） | 低 |
| `mdlt/w1_prompt_adapter.py` | adapter | 有墙(代码级·已改造) | —（已改造：watchdog+summary；子进程由 subprocess.run(timeout) 自终止） | 低 |
| `mdlt/w2_stream_sync_adapter.py` | adapter | 有墙(代码级·已改造) | —（已改造：watchdog+summary；子进程由 subprocess.run(timeout) 自终止） | 低 |
| `mdlt/w3_session_view_adapter.py` | adapter | 有墙(代码级·已改造) | —（已改造：watchdog+summary；子进程由 subprocess.run(timeout) 自终止） | 低 |
| `mdlt/w3_session_view_rerun.py` | adapter | 有墙(代码级·已改造) | —（已改造：watchdog+summary；子进程由 subprocess.run(timeout) 自终止） | 低 |
| `mdlt/w4_chrome_adapter.py` | adapter | 有墙(代码级·已改造) | —（已改造：watchdog+summary；子进程由 subprocess.run(timeout) 自终止） | 低 |
| `mdlt/w4_shell_adapter.py` | adapter | 有墙(代码级·已改造) | —（已改造：watchdog+summary；子进程由 subprocess.run(timeout) 自终止） | 低 |
| `mdlt/w5_dialog_adapter.py` | adapter | 有墙(代码级·已改造) | —（已改造：watchdog+summary；子进程由 subprocess.run(timeout) 自终止） | 低 |
| `mdlt/w6_crosscut_adapter.py` | adapter | 有墙(代码级·已改造) | —（已改造：watchdog+summary；子进程由 subprocess.run(timeout) 自终止） | 低 |
| `mdlt/w7_ime_adapter.py` | adapter | 有墙(代码级·已改造) | —（已改造：watchdog+summary；子进程由 subprocess.run(timeout) 自终止） | 低 |
| `mdlt/harness/runner.py` | harness | 有墙(代码级·已改造) | —（已改造：watchdog+summary；子进程由 subprocess.run(timeout) 自终止） | 低 |
| `_harness/audit_scripts.py` | lib | 有墙(代码级·基建) | —（本任务基建：静态审计扫描，外层 run_with_wall(90)） | 低 |
| `_harness/deadline.py` | lib | 有墙(代码级·基建) | —（本任务基建：Deadline/watchdog/run_with_wall，自带硬墙） | 低 |
| `_harness/render_audit_doc.py` | lib | 有墙(代码级·基建) | —（本任务基建：文档渲染，外层 run_with_wall(60)） | 低 |
| `<TEMP>/f42_bridge_8774.py` | script | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 高（本次事故脚本） |
| `<TEMP>/f42_gen_manifests.py` | script | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 中 |
| `<TEMP>/f42_probe.py` | script | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `<TEMP>/f42_probe2.py` | script | 有墙(协作式) | finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `<TEMP>/f42_probe3.py` | script | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `<TEMP>/f42_probe4.py` | script | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `mdlt/_w2_update_defects.py` | script | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `mdlt/build_coverage.py` | script | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `mdlt/build_reports.py` | script | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 中 |
| `mdlt/recipes/scenarios/_gen_scenarios.py` | script | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `tier1_ablation/setup_and_measure.py` | script | 仅外部timeout | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `semantics/_gen_gaps.py` | generator | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_CHERRY/BTN_after.py` | probe | 仅外部timeout | 代码级watchdog、无界while/迭代上限、finally清理、summary(deadline_s/wall_ms/iterations) | 中 |
| `phase1/_CHERRY/BTN_click_confirm.py` | probe | 仅外部timeout | 代码级watchdog、无界while/迭代上限、finally清理、summary(deadline_s/wall_ms/iterations) | 中 |
| `phase1/_CHERRY/BTN_leave_open.py` | probe | 仅外部timeout | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 中 |
| `phase1/_CHERRY/BTN_probe.py` | probe | 仅外部timeout | 代码级watchdog、无界while/迭代上限、finally清理、summary(deadline_s/wall_ms/iterations) | 中 |
| `phase1/_CHERRY/e5_console_probe.py` | probe | 仅外部timeout | 代码级watchdog、无界while/迭代上限、summary(deadline_s/wall_ms/iterations) | 中 |
| `phase1/_CHERRY/e5_console_run.py` | probe | 仅外部timeout | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_CHERRY/run_build_11.py` | probe | 仅外部timeout | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_CHERRY/run_f42_tests.py` | probe | 仅外部timeout | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_CHERRY/run_typecheck.py` | probe | 仅外部timeout | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_GROUP/_gate_check.py` | probe | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 中 |
| `phase1/_LIVE/tools/b1_bridge_probe.py` | probe | 有墙(代码级) | finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/b1_tui_stream.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/b2_input_latency.py` | probe | 无墙 | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 中 |
| `phase1/_LIVE/tools/b5_retarget.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/conpty_drive.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/d3_d4_probe.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/inspect_dom.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/l1_backport.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/l2_deeplink.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/l2b_second_instance.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/l3_spawn.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/p18_dom2.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/p18_dom3.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/p18_dom4.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/p18_e2e.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/p18_e2e2.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/p18_e2e3.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/p18_final.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/r1_build.py` | probe | 仅外部timeout | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/r2_registry.py` | probe | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/r3_cmd_escape.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/r3_os_deeplink.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/r3_os_shellexecute.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/r3_spawn_diag.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/r4_tree.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/s2_registry.py` | probe | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/s3_os_clean.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/s3_os_deeplink.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/s3_os_diag2.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/s4_origin_matrix.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/s5_spawn_gui.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/v1_tool_frames.py` | probe | 有墙(代码级) | summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/v2_paste_ime.py` | probe | 无墙 | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/_LIVE/tools/v3_scroll.py` | probe | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/p1_0/verify_p1_0.py` | probe | 仅外部timeout | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/p1_5/consistency_lock.py` | probe | 有墙(代码级) | finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/p1_5/landing/_meta_check.py` | probe | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/p1_5/landing/validate_landed_surface_schema.py` | probe | 有墙(代码级) | finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `phase1/p1_5/validate_surface_schema.py` | probe | 有墙(代码级) | finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `evidence/_inspect.py` | evidence | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `evidence/p0_drive.py` | evidence | 仅外部timeout | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 低 |
| `evidence/ui_snapshot_conpty.py` | evidence | 无墙 | 代码级watchdog、summary(deadline_s/wall_ms/iterations) | 中 |
| `mdlt/runs/indep_w3_verify_20261126_234000/_scan_writes.py` | historical-run | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `mdlt/runs/indep_w3_verify_20261126_234000/_scan_writes2.py` | historical-run | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `mdlt/runs/indep_w4_shell_20261127_002027/build_report.py` | historical-run | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `mdlt/runs/indep_w4_shell_20261127_002027/compare.py` | historical-run | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `mdlt/runs/w1_update_defects.py` | historical-run | 无墙 | 代码级watchdog、finally清理、summary(deadline_s/wall_ms/iterations) | 低 |
| `_harness/__init__.py` | lib | N/A(库) | — | 低 |
| `mdlt/harness/__init__.py` | lib | N/A(库) | — | 低 |
| `mdlt/harness/assertions.py` | lib | N/A(库) | — | 低 |
| `mdlt/harness/pty_driver.py` | lib | N/A(库) | — | 低 |
| `mdlt/harness/replay_server.py` | lib | N/A(库) | — | 低 |
| `mdlt/harness/screen.py` | lib | N/A(库) | — | 低 |
| `mdlt/harness/vt.py` | lib | N/A(库) | — | 低 |

## 三、改造清单

| 文件 | WALL_S 默认 | iterations 字段 | 改动 |
|---|---|---|---|
| `mdlt/w1_prompt_adapter.py` | 400 | `len(rows)` | 加 `run_with_wall(main, WALL_S)` + `--self-test` 分支；写 summary 前 `agg.update(deadline_s/iterations/wall_ms)`；`WALL_S` 可由 env `F42_WALL_S` 覆盖 |
| `mdlt/w2_stream_sync_adapter.py` | 400 | `len(rows)` | 加 `run_with_wall(main, WALL_S)` + `--self-test` 分支；写 summary 前 `agg.update(deadline_s/iterations/wall_ms)`；`WALL_S` 可由 env `F42_WALL_S` 覆盖 |
| `mdlt/w3_session_view_adapter.py` | 2400 | `len(rows)` | 加 `run_with_wall(main, WALL_S)` + `--self-test` 分支；写 summary 前 `agg.update(deadline_s/iterations/wall_ms)`；`WALL_S` 可由 env `F42_WALL_S` 覆盖 |
| `mdlt/w3_session_view_rerun.py` | 2400 | `len(out)` | 加 `run_with_wall(main, WALL_S)` + `--self-test` 分支；写 summary 前 `agg.update(deadline_s/iterations/wall_ms)`；`WALL_S` 可由 env `F42_WALL_S` 覆盖 |
| `mdlt/w4_chrome_adapter.py` | 2400 | `len(rows)` | 加 `run_with_wall(main, WALL_S)` + `--self-test` 分支；写 summary 前 `agg.update(deadline_s/iterations/wall_ms)`；`WALL_S` 可由 env `F42_WALL_S` 覆盖 |
| `mdlt/w4_shell_adapter.py` | 2400 | `len(rows)` | 加 `run_with_wall(main, WALL_S)` + `--self-test` 分支；写 summary 前 `agg.update(deadline_s/iterations/wall_ms)`；`WALL_S` 可由 env `F42_WALL_S` 覆盖 |
| `mdlt/w5_dialog_adapter.py` | 2400 | `len(rows)` | 加 `run_with_wall(main, WALL_S)` + `--self-test` 分支；写 summary 前 `agg.update(deadline_s/iterations/wall_ms)`；`WALL_S` 可由 env `F42_WALL_S` 覆盖 |
| `mdlt/w6_crosscut_adapter.py` | 2400 | `len(rows)` | 加 `run_with_wall(main, WALL_S)` + `--self-test` 分支；写 summary 前 `agg.update(deadline_s/iterations/wall_ms)`；`WALL_S` 可由 env `F42_WALL_S` 覆盖 |
| `mdlt/w7_ime_adapter.py` | 700 | `len(rows)` | 加 `run_with_wall(main, WALL_S)` + `--self-test` 分支；写 summary 前 `agg.update(deadline_s/iterations/wall_ms)`；`WALL_S` 可由 env `F42_WALL_S` 覆盖 |
| `mdlt/run_baseline_via_adapter.py` | 2400 | `len(flat)` | 加 `run_with_wall(main, WALL_S)` + `--self-test` 分支；写 summary 前 `agg.update(deadline_s/iterations/wall_ms)`；`WALL_S` 可由 env `F42_WALL_S` 覆盖 |
| `mdlt/harness/runner.py` | 300* | `len(results)` | `main` 外层 `run_with_wall(..., RUNNER_WALL)`；summary 加 `deadline_s/iterations/wall_ms/runner_wall_s`；`--self-test`；`RUNNER_WALL=env F42_WALL_S or F42_RUNNER_WALL_S` |
| `_harness/deadline.py` | — | — | 新建共享助手（Deadline/watchdog/run_with_wall/supervise + 自测） |
| `_harness/audit_scripts.py` | 90 | — | 新建静态审计扫描（本表中数据来源） |
| `_harness/render_audit_doc.py` | 60 | — | 新建本文档渲染器 |

> 设计取舍：适配器多为「批量编排 + `subprocess.run(timeout=)`」形态，外部 timeout 已在超时**杀掉子进程**（不产生孤儿）。本轮最小侵入做法 = 在 `main()` 外层加**整体硬墙**（`run_with_wall` 用 daemon `threading.Timer`，超时 `os._exit(124)`），并让每个适配器支持 `--self-test`（不驱动 TUI，仅证明墙）与 `F42_WALL_S` 覆盖（供 1ms 红先证）。单轮真正的墙仍是`subprocess.run(timeout=)` + runner 的 per-case deadline（≤120s）；整体硬墙是**防挂死上限**（多批聚合脚本整轮本就 >300s，pre-existing `--approved-overrun`）。

## 四、验证证据

### 4.1 共享助手自测（红先证，`_harness/deadline.py`）

命令：`python test_reports/f42/_harness/deadline.py`

```
[green] no false raise: iterations=3 wall_ms=31.4
[red-coop] DeadlineExceeded after wall_ms=54.3
[red-hard] child rc=124 wall_ms=2074.7 -> OK
{"selftest": "PASS", "wall_ms": 2160.4, "deadline_s": 5.0}
```

- GREEN：正常短任务不误抛。
- RED-coop：0.05s 协作式墙，忙轮询 `check()` 必抛 `DeadlineExceeded`。
- RED-hard：子进程内 `time.sleep(10)` 套 2s 硬墙 → 子进程 rc=124、约 2.07s 退出（阻塞 sleep 无法被协作中断时，Timer 硬墙生效）。

### 4.2 三个代表脚本 · 绿灯自测（不驱动 TUI）

命令：`python <script> --self-test`（w1 适配器 / w4_shell 批量适配器 / harness runner）

```
{"self_test": "PASS", "deadline_s": 400.0, "iterations": 0, "wall_ms": 51.2}
{"self_test": "PASS", "deadline_s": 2400.0, "iterations": 0, "wall_ms": 51.1}
{"self_test": "PASS", "deadline_s": 300.0, "iterations": 0, "wall_ms": 51.5}
GREEN rc=(0,0,0) total_ms=524
```

### 4.3 红先证：把墙人为设成 1ms（`F42_WALL_S=0.001`）必须 fail-fast

```
[wall] self-test exceeded 0.001s -> hard exit(124)   # w1_prompt_adapter
[wall] self-test exceeded 0.001s -> hard exit(124)   # w4_shell_adapter
RED-1ms rc=(124,124,0) ms=(128,114,204)
# runner 首跑因读 F42_RUNNER_WALL_S 未命中 -> 补 F42_WALL_S 回退后复测：
[wall] self-test exceeded 0.001s -> hard exit(124)
RED-1ms runner rc=124 ms=140
```

结论：墙为 1ms 时三脚本全部在 ~0.1–0.2s 内以 rc=124 fail-fast，未挂死；正常默认墙下自测 rc=0。红先证成立。

## 五、未改造项及理由

最低覆盖范围（`mdlt/**` 全部适配器 + `harness` 入口 + `wiring/**` 全部脚本）已全部完成：

- `mdlt/*_adapter.py`（w1–w7）、`run_baseline_via_adapter.py`、`w3_session_view_rerun.py`：10 个适配器已加墙+summary。
- `mdlt/harness/runner.py`：harness 入口已加整体硬墙+summary（其 per-case deadline 与 `PtyDriver` 墙已存在）。
- `wiring/**`：**无 .py 脚本**（仅 .md/.json 与 evidence 子目录），故「wiring 全部脚本」为空集，无需改造。

其余未改造项（按目录归类，理由如下）：

| 范围 | 数量 | 现状 | 未改造理由 / 处置 |
|---|---|---|---|
| `phase1/**` 探针（_CHERRY / _LIVE / _GROUP / p1_0） | 49 | 40 仅外部timeout、9 无墙 | Phase1 期一次性历史探索探针（回放/诊断/构建），非 `mdlt` 适配器/harness 入口；多为一次性已执行。**重跑前须先套 `_harness/deadline.py`**；本轮不逐一改写以免扰动历史证据。 |
| `mdlt/build_coverage.py` / `build_reports.py` / `_w2_update_defects.py` | 3 | 无墙（纯文件 IO，无子进程/无循环） | 报告/清单生成器，挂死风险低；非适配器/harness 入口。 |
| `mdlt/recipes/scenarios/_gen_scenarios.py` | 1 | 无墙 | 剧本生成器，一次性。 |
| `mdlt/runs/**` 内脚本 | 5 | 无墙 | run-scoped 历史证据产物，应保持原样（证据不可变）。 |
| `evidence/**` | 3 | 1 仅外部timeout、2 无墙 | 历史证据采集脚本。 |
| `semantics/_gen_gaps.py` | 1 | 无墙 | 一次性 gap 生成器。 |
| `tier1_ablation/setup_and_measure.py` | 1 | 仅外部timeout | 单次测量脚本。 |
| `%TEMP%\opencode\f42_*.py` | 6 | 5 无墙、1 协作式 | 仓外一次性临时探针，不入仓、不改写。其中 **`f42_bridge_8774.py` = 本次违规事故脚本**（无墙 server，任务取消后滞留 8774，已由主线程按 PID 清除）；**建议不再复用并删除**。 |

## 六、其它潜在挂死点（勘察结论）

1. **适配器外部 timeout 语义**：`subprocess.run(timeout=320/330/340)` 已在超时杀子进程，但它是「第二层」。本轮已加整体硬墙覆盖非子进程 hang；未把 `subprocess.run` 替换为 `supervise()`（Timer 杀子）——因 `subprocess.run` 自身已杀子且孤儿风险低，列为可选强化项。
2. **无墙探针**：`phase1/_GROUP/_gate_check.py`、`_LIVE/tools/b2_input_latency.py`、`r2_registry.py`、`s2_registry.py`、`v2_paste_ime.py`、`p1_5/landing/_meta_check.py` 等**无墙**；若被重跑可能挂，已要求重跑前套 `deadline.py`。
3. **有界但长**：`w3_session_view_rerun.py` 的 `for attempt in range(6)` + `while a < FLOOR+300 and waited < 20` 均有界（已确认）。
4. **PTY / replay**：`PtyDriver.close()` 的 grace 循环有界；`ReplayServer` gate 等待上限 20s、keepalive 由 `_stop` 终止——均非无界。
5. **网络调用**：f42 内仅 `evidence/p0_drive.py` 用 `urlopen(..., timeout=15)`；**未发现 httpx / requests 无超时调用**。
6. **多批聚合脚本整轮 >300s**：为设计使然（每批 `--whole-timeout-s 290`、per-case 90–120s，`--approved-overrun` 既有授权）；整体硬墙仅作防挂死上限，非单轮时限。

## 七、未闭合 / 边界

- 本审计为**静态扫描**（`audit_scripts.py`）；未对每个脚本做真实驱动复跑（避免并发起多实例/端口冲突，且多数为历史一次性件）。改造脚本的「真跑」行为不变（仅在入口外包墙），已用 `--self-test` + 1ms 红先证证明墙生效。
- `rg` 级「无限重试 / 无超时 httpx」检索未命中（见 §六-5）。
- 本任务自身脚本（deadline/audit/render）均带代码级墙，单条命令 ≤120s、整轮 ≤300s，临时进程按 PID 清理（本次 red-first 不产生子进程孤儿）。

## 八、复算命令

```
python test_reports/f42/_harness/deadline.py
python test_reports/f42/_harness/audit_scripts.py
python test_reports/f42/_harness/render_audit_doc.py
python test_reports/f42/mdlt/w1_prompt_adapter.py --self-test
$env:F42_WALL_S="0.001"; python test_reports/f42/mdlt/w1_prompt_adapter.py --self-test  # expect rc=124
```
