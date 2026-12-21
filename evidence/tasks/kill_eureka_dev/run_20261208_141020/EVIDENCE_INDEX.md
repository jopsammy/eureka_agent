# kill_eureka_dev 增强 — 证据索引（run_20261208_141020）

补强轮（复核后）结论：
- 完整性：沙箱 **15/15 PASS（`SANDBOX_ALL_PASS=True`）**——链 A（深度2）/链 B（非解释器 wscript）后代被杀；对照全活；shell 未牵连。
- 未触碰 live：本轮两段「harness 前/后」快照 diff 均 `identical:true`（`live_diff2.json`/`live_diff3.json`）。
- 静态：`taskkill` 仅 `/PID`（无 `/IM`/`Stop-Process`/`pkill`）。
- 性能（诚实口径）：本机当前负载 dry-run 中位 **258.7ms（245.1–268.9，22.11×）**；独立复核重载 **~1220ms（~4.69×）**；均 <1500ms。**219ms/3ms 为 favorable-window，不作代表值**；成本随解释器数增长。

| 类别 | 文件 | 说明 |
|---|---|---|
| 改前计时 | `baseline_timing.txt` / `baseline_dryrun_1..3.json` | 5718.9ms 中位（改前全量 psutil） |
| 改后计时（本机） | `after2_timing.txt` / `after2_1..5.json` | 258.7ms 中位（5 次，245–269） |
| 性能汇总 | `perf_summary2.json` | 本机 22.11× / 重载 ~4.69×；含“成本随解释器数增长”注记 |
| 沙箱断言（15） | `sandbox_result.json` / `sandbox_harness.py` | 链 A/B + 对照 + shell；SANDBOX_ALL_PASS=True |
| 残留检查 | `leftover_check.json` | LINGERING_SANDBOX_PROCS=[] |
| live 快照/diff | `snapshot_pretest2.json` `snapshot_posttest2.json` `live_diff2.json`；`snapshot_pretest3.json` `snapshot_posttest3.json` `live_diff3.json` | 两轮 harness 前后窗口 diff 均空 |
| 静态断言 | `static_assertions.json` | ok=true（仅 taskkill /PID） |
| 生产 dry-run（补强后） | `after2_prod_dryrun.json` | 证明新逻辑纳入非 shell 后代、无 shell/conhost |
| 枚举插桩 | `_probe_toolhelp.py` 输出 | toolhelp≈11ms + 定向 exe/cmdline（随解释器数/负载增长） |
| 回滚快照 | `kill_eureka_dev.py.before` | 改前原文（回滚用） |
| 支撑脚本 | `snapshot_livestack.py` / `diff_snapshots.py` / `_update_perf_static.py` / `_leftover_check.py` | 取证 |

live 口径：补强期间外部另有真实测试在跑（会起/停 dev UI），故端口 owner 集合跨时刻自然变化；判据严格限定为**每次 harness 前后同一时间窗 diff 为空**（证明本 harness 未触碰共享面）。沙箱以唯一随机 TOKEN + `--sandbox-only` 逐 PID 复核硬隔离，逻辑上无法触达无 TOKEN 的 live 进程。

---

## 硬化轮（graceful 默认关 + taskkill 失败可见 + 有界轮询）

结论：
- `RESPAWN_ALL_PASS=True`（11 断言）：带重生者合成栈（guardian 重生 kernel；K1→主动杀→K2 重生自证）最终被多轮收敛清干净，ok=True / remaining=[] / kill_failures=[]；对照存活、无残留。
- `SANDBOX_ALL_PASS=True`（15 断言）：既有功能/误杀回归仍全绿（链 A 深度2 / 链 B 非解释器 wscript / 对照 / shell 抑制）。
- `GRACEFUL_FAILURE_ALL_PASS=True`（10 断言）：默认不调用 graceful（calls=0），`--graceful` 才调用；对不存在 PID taskkill 记录 rc=128+stderr；失败桩下 report 含 kill_failures + 残留 last_kill。
- 计时（5 次）：本轮 dry-run 中位 **210.0ms（204.9–214.2，27.23×）**；重载 ~1220ms（~4.69×）；均 <1500ms。
- live 未触碰：`snapshot_pretest4`↔`snapshot_posttest4` diff `identical:true`（期间外部另起真实 dev 栈，`would_kill≈23` 仅列出未杀，无 shell）。

| 类别 | 文件 | 说明 |
|---|---|---|
| 重生者 harness | `respawn_harness.py` / `respawn_result.json` | guardian 重生 kernel→多轮收敛；11 断言全 PASS |
| graceful+失败证明 | `test_graceful_and_failure.py` / `graceful_failure_result.json` | 默认跳过 graceful / opt-in 调用 / rc+stderr 记录 / kill_failures+last_kill；10 断言全 PASS |
| 硬化后计时 | `hardened_timing.txt` / `hardened_1..5.json` | 210.0ms 中位（27.23×） |
| 性能汇总 | `perf_summary3.json` | 本机 27.23× / 重载 ~4.69×；均 <1500ms |
| 生产 dry-run（硬化后） | `hardened_prod_dryrun.json` | 23 候选（live 栈），无 shell，仅列出未杀 |
| live 快照/diff | `snapshot_pretest4.json` `snapshot_posttest4.json` `live_diff4.json` | harness 前后窗口 diff 为空 |
| 残留检查 | `leftover_check.json` | 两轮 harness TOKEN 均无残留（[]） |

