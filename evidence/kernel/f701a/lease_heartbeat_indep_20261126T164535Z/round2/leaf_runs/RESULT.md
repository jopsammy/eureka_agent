# F701-a L2(b) 独立复核叶 — RESULT

- 角色：独立复核 L2(b) 叶（B 新旧 cadence + C 去 flaky 5 次 + E 回归）
- Python：`D:\miniconda3\python.exe`（pytest 9.0.2）
- cwd：`D:\eureka_agent\modules\模块i_EurekaProkaryon\session`
- 测试文件：`test_f701a_lease_heartbeat.py`
- 本叶唯一可写目录：本目录（`round2/leaf_runs/`）；repo 零改动、无 git、无 dev 实例、无杀进程
- 时间口径：单次执行均 ≤120s；本叶 pytest 累计 ≈208s（≤5min）
- 资源：执行前 avail ≥ 11005MB（硬门 6144MB），单例前后见下表

## C —— 默认跑（slow 臂 skip）连续 5 次

命令（每次）：
```
& D:\miniconda3\python.exe -m pytest "test_f701a_lease_heartbeat.py" -q -p no:cacheprovider
```

| run | passed | failed | skipped | 行末耗时 | avail before/after (MB) | 原文 |
|---|---|---|---|---|---|---|
| 1 | 5 | 0 | 1 | 38.46s | 11063.2 / 10918.0 | c_run1.txt |
| 2 | 5 | 0 | 1 | 38.47s | 11119.0 / 11109.0 | c_run2.txt |
| 3 | 5 | 0 | 1 | 38.49s | 11107.0 / 10907.3 | c_run3.txt |
| 4 | 5 | 0 | 1 | 38.45s | 10926.9 / 11005.0 | c_run4.txt |
| 5 | 5 | 0 | 1 | 38.44s | 11005.4 / 11206.1 | c_run5.txt |

结论：**5/5 全绿**，`5 passed, 1 skipped` 稳定复现（skip = `ttl-30s-default` 慢臂，未设 `EUREKA_F701A_SLOW_DEFAULT_TTL`）。**无 flaky**，耗时稳定 38.4–38.5s，无任何失败用例。

## C 补 —— case2 ablation 单跑 ×3（`-k ablation`）

命令：
```
& D:\miniconda3\python.exe -m pytest "test_f701a_lease_heartbeat.py" -q -p no:cacheprovider -k "ablation"
```

| run | 结果 | 耗时 | 原文 |
|---|---|---|---|
| 1 | 1 passed, 5 deselected | 0.24s | c_ablation_run1.txt |
| 2 | 1 passed, 5 deselected | 0.22s | c_ablation_run2.txt |
| 3 | 1 passed, 5 deselected | 0.22s | c_ablation_run3.txt |

结论：case2 已 **ManualClock 化**，3/3 全绿，0.22–0.24s（远低于此前真实时钟阻塞级）。**未再 flaky**；旧两根因（时间原点竞态 + 终态瞬时值竞态）已被可控时钟 + `runner.entered.wait()` + 有界 `worker.join(timeout=10.0)` 消除（test:419-497）。

## B —— 新旧 cadence 亲自跑

命令：
```
& D:\miniconda3\python.exe -m pytest "test_f701a_lease_heartbeat.py" -q -p no:cacheprovider -k "old_cadence"
& D:\miniconda3\python.exe -m pytest "test_f701a_lease_heartbeat.py" -q -p no:cacheprovider -k "production_cadence"
```

| 跑 | 结果 | 耗时 | 原文 |
|---|---|---|---|
| RED（old_cadence） | 1 passed | 0.20s | b_red_cadence.txt |
| GREEN（production_cadence） | 1 passed | 0.20s | b_green_cadence.txt |

说明：old_cadence 用例以「旧 cadence 时刻（10/20/30s）驱动**现源码**的续租判据」，用例断言 `successes==0`/`failures>=1`/过期 —— 它 PASS 即证明「按旧 cadence 计时，真实机制必失效」这一 RED 判据成立（红先证的可红性）。production_cadence 用例 PASS 即证明现生产 cadence 在到期前至少续租一次。

### B 断言有效性判定（file:line）

**old_cadence（test:557-628）**
- 真实 LeaseStore + 真实 AepController：`_make_runtime` 实例化真实 `LeaseStore`（test:268 import / 274）与 `AepController`（test:277），时钟经 `clock_ms` 注入两者共享同一时间原点。
- 真实生产方法驱动：`rt.service._maybe_renew_locked(sess, margin_ms=LEASE_RENEW_MARGIN_MS)`（test:585），非重写。
- 读真实 token/expires：基线 `sess.fencing_token` / `sess.lease_expires_at_ms`（test:570-571），续租判定靠真实 token 前进（test:586），失败靠真实异常（test:595-598），到期靠 `rt.controller.lease(sid)` 真实行（test:602）。
- 判据非恒真、非跳过：断言 `successes==0`（620）/`failures>=1`（621）/token 不变（622）/`expired`（624）/expires 不变（625）均由真实续租结果决定——若机制行为不同（如续租成功）则 620 必红，**可被证伪**。
- 判定：**有效红先证**。其为「旧 cadence 计时 vs 现 margin 窗口」的反事实对照，驱动真实 `_maybe_renew_locked`+真实 `LeaseStore`，无自造数字、无 skip 当通过。

**production_cadence（test:631-694）**
- interval 取真实生产函数 `lease_heartbeat_interval_s(ttl, LEASE_RENEW_MARGIN_MS)`（test:643），并断言 `==2.5` 且 `<= margin/2000`（644-645）。
- 真实 `_maybe_renew_locked` 驱动（test:656），续租由真实 token 前进判定（657）。
- 断言 `successes>=1`（687）/`token>token0`（688）/`expires` 推后（689-690）/未过期（691-692），均为真实值。
- 判定：**有效 GREEN 判据**，无恒真/跳过。

## E —— 回归

命令：
```
& D:\miniconda3\python.exe -m pytest "test_r15_e12_lease_reclaim.py" "test_execution.py" -q -p no:cacheprovider
```

| 结果 | 耗时 | avail before/after (MB) | 原文 |
|---|---|---|---|
| 28 passed, 0 failed | 3.41s | 11140.3 / 11101.5 | e_regression.txt |

结论：E 回归 **28 passed**，无失败，无回归。

## 四值归并

- **C**：PASS（5/5 全绿，1 稳定 skip，无 flaky）；ablation 3/3 PASS，case2 不再 flaky。
- **B**：PASS（RED 1 passed = 红判据可红且驱动真实机制；GREEN 1 passed = 生产 cadence 到期前续租）；断言有效性 = 有效（无恒真/无跳过当通过）。
- **E**：PASS（28 passed）。
- 本叶整体：**PASS**（证据存本目录 11 个原文 + 本 RESULT.md）。
