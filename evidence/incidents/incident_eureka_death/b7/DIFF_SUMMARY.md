# 改动 diff 摘要（B7 叶）

> 本仓对应文件为**未跟踪文件**（`git status` 显示 `??`），无法用 `git diff` 取历史差异；
> 以下按「文件 / 符号 / 行为变化 / 当前位置」列出改动，供 group lead 交叉核对。

## 1. `modules/模块0_核适配层/b7_protocol.py`

| 位置 | 新增/改动 | 行为 |
|---|---|---|
| L67-69 | `PROCESS_START_TIME_TOLERANCE_S = 5.0` | PID 复用判定的容差（秒）。 |
| L220-224 | `default_b7_dir()` | `<模块0>/data/b7`，与 bridge/standalone 缺省同源。 |
| L225-235 | `_sanitize_instance_token()` | 实例标识 → 目录安全 token（防路径穿越）。 |
| L236-246 | `instance_isolation_active(env)` | `EUREKA_ISOLATION=full` / `EUREKA_SELF_ITERATION=1` 判定。 |
| L247-270 | `instance_b7_dirname(base, env)` | tag 优先 / offset 次之 → `b7-<token>`；无标识返回空串（默认兼容）。 |
| L1083-1092 | `parse_iso_epoch()` | ISO-8601 → epoch；不可解析 None。 |
| L1093-1154 | `process_start_time_epoch(pid)` | Windows `GetProcessTimes` / psutil 兜底；不可得 None。 |
| L1155-1187 | `is_shard_lock_stale(lock, *, creation_time_fn, tolerance_s)` | **旧**：仅 `not pid_alive`。**新**：pid 死→stale；pid 活但活进程创建时刻 > start_time+容差→stale（PID 复用）；其余非 stale（单侧，不误抢活锁）。 |
| L1188-1280 | `acquire_shard_lock(..., creation_time_fn, tolerance_s)` | 活锁判定统一走 `is_shard_lock_stale()`（含 O_EXCL 重试分支）；支持注入创建时刻解析器。 |
| `__all__` | 新增导出 | 上述新符号。 |

## 2. `modules/模块0_核适配层/b7_worker.py`

| 位置 | 新增/改动 | 行为 |
|---|---|---|
| L57-65 | `LOCK_WAIT_ENV` / `DEFAULT_LOCK_WAIT_S=5.0` / `_LOCK_WAIT_SLEEP_S=0.25` | 有界等待参数。 |
| L83 | `WorkerConfig.lock_wait_s` | 配置项。 |
| L849-851 | CLI `--lock-wait-s` | 覆盖缺省。 |
| L891-909 | `_resolve_b7()` | **旧**：无 dir/env 时回落 `cwd/events.jsonl`（与 ledger 缺省不一致）。**新**：隔离实例按 tag/offset 派生；回落到 `_default_ledger_path()`（与 cfg.ledger 同源）。 |
| L911-943 | `_acquire_lock_with_wait()` | 异分片 `ShardLockConflict` 进程内有界重试（代码级 deadline），窗口内解除→接管；超窗→原样抛。同分片 `ShardLockHeld` 不等待。 |
| L1012 | `main()` | 取锁改走 `_acquire_lock_with_wait(cfg)`。 |
| L~938 | `_config_from_args()` | 解析 `lock_wait_s`（args 优先，env 次之，缺省）。 |

## 3. `modules/模块0_核适配层/u0_bridge_standalone.py`

| 位置 | 新增/改动 | 行为 |
|---|---|---|
| L74-81 | `import b7_protocol` | 与 worker 同源派生规则，避免双套漂移。 |
| L638-656 | `resolve_b7_dir()` | **旧**：explicit → `EUREKA_B7_DIR` → DEFAULT。**新**：+ 独占隔离派生（默认共享不变）。 |
| L657-678 | `resolve_b7_env()` | 隔离实例回注 `{"EUREKA_B7_DIR": b7-<token>}`；已有显式/共享 → `{}`。 |
| L523-528 | `launch_detached()` | `effective_extra` 合并 `resolve_b7_env`（→ 桥 `--env`）。 |
| L564-568 | `launch_detached()` | guard 进程 env 也注入 `resolve_b7_env`（sanitize 剥 tag/offset 后回注派生值）。 |
| L1420-1426 | `run_guard()` | 合并 `os.environ + env_extra` 解析 `b7_root`，并强制 `child_env["EUREKA_B7_DIR"]=b7_root`，保证 guard/bridge/bridge-hosted worker 同目录。 |

## 4. 新增 `modules/模块0_核适配层/test_b7_lock_contention.py`

7 用例：死 pid 接管 / PID 复用判定 / 同分片 Held·异分片 Conflict / 有界等待（接管 + 超窗）/ 双 shard 共目录第二个 worker 有界等待不热循环 / 每实例目录派生默认兼容 / 证据覆盖闸门。

## 4b. `modules/模块0_核适配层/test_u0_bridge_standalone.py`（测试卫生 + v2）

| 位置 | 改动 | 行为 |
|---|---|---|
| `test_s5_smoke` | 临时空闲端口（`_free_port()`，**非 8770**）+ `--b7-dir <tmp>/b7` + spawn/路径断言 | 真实桥宿主 B7 worker 全程用临时 b7，杜绝污染共享面。 |
| `test_s5_smoke` | 断言 `<tmp>/b7/status.json` 出现并读 pid | 证明 `EUREKA_B7_DIR` 传播到桥→worker（桥/worker 同用 temp b7）。 |
| `test_s5_smoke` `finally` | 按 PID 精确清理 guard/bridge/worker（含从 tmp status 读 worker pid） | 不遗留测试进程；不树杀/不碰产品进程。 |
| 模块级 `setup_module`/`teardown_module` | 归因感知守卫钩子 | 外部/产品写入记 external 不失败；测试 PID 写入才失败。 |

## 4c. `modules/模块0_核适配层/b7_shared_guard.py`（守卫 v2）+ 各 b7 测试钩子

| 文件 | 改动 | 行为 |
|---|---|---|
| `b7_shared_guard.py` | **主判据**：`assert_isolated()` / `assert_spawn_isolated()` / `guarded_resolver()` | 断言测试 b7_path **绝不等于真实 data/b7** 且在 tmp 根下；spawn 前硬失败 |
| `b7_shared_guard.py` | **次级**：`fingerprint()` / `attribute_change()` / `evaluate_attributed_change()` / `module_guard_hooks()` | 真实锁快照；变化按新锁 pid 归因：外部 pid→external（不失败）、测试 pid→失败、无可读→unknown（不失败，主判据兜底） |
| `test_b7_lock_contention.py` | `_spawn` 接入 `assert_spawn_isolated`+`record_test_pid`；红先证 `test_path_guard_rejects_real_b7` / `test_attribution_guard_external_vs_test` | 路径守卫三路必拒；external 不失败、测试 pid 失败 |
| `test_b7_worker.py` | `_spawn` 接入 `assert_spawn_isolated`+`record_test_pid`；模块钩子 | 每次拉起前硬断言 tmp b7 |
| `test_b7_bridge_integration.py` | `bridge.b7_dir_path()` 路径断言 + `record_test_pid(worker pid)`；模块钩子 | 桥 b7 目录必须在 tmp |

## 5. 未改动（单写边界）

- `u0_http_bridge.py`：**未改**。`status_stale` 去重以行号建议交 B1（见 `RESULT.md §5`：`_b7_downgrade_if_stale` L2720-2734 / warning L2728-2731；`_b7_status_stale_reason` L2704-2717）。
