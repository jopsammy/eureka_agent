# E4b 安全补丁差异清单（相对 e4b_repro.py / e4b_repro2.py）

> 补丁日期：2026-11-16 · 叶：E4b 安全补丁叶 · 汇报：F701-a-PL
> 基线（**未修改**）：`test_reports/f701a/p0/e4b_repro_20261116/e4b_repro.py`（R0）、
> `.../e4b_repro2_20261116/e4b_repro2.py`（R2）
> 补丁副本：`test_reports/f701a/p0/e4b_safe_20261116/runner/e4b_safe_runner.py`
> 依据：`test_reports/f701a/ops/crash_20261116/CRASH_REVIEW.md` §四 D1–D7、§6.2 P0-1..P0-4

## 0. 文件清单

| 文件 | 性质 | 说明 |
|---|---|---|
| `runner/e4b_safe_runner.py` | R2 的加固副本 | 保留原 phase 结构与产物名；新增 `--phase run` 单进程流程 |
| `runner/hardening.py` | 新增 | 全部加固原语（哨兵/资源门/熔断/停滞/清理/锁/共享面），可注入时钟与探针，纯逻辑可静态测 |
| `runner/dev_watchdog_launcher.py` | 新增 | dev 侧父-PID 看护者：父死 → 按精确 PID 杀 dev 树 |
| `selftest/run_selftest.py` | 新增 | 12 案 RED/GREEN + 器械自检，唯一入口经 F40（case_stall / case_dev_lock 含 R2-1 / R2-2 扩展） |
| `selftest/fake_dev.py` | 新增 | 假 dev 进程树（父 + 子），仅用于静态自测 |
| `rev_r2_1/run_embedded_selftest.py` | 新增 | 内嵌 `--phase selftest` 的写重定向包装（仅测试卫生，不含产品逻辑） |
| `rev_r2_1/f40_full/**`、`rev_r2_1/f40_embedded/**`、`rev_r2_1/embedded_base/**` | 证据 | R2-1 修订轮 F40 证据（见 RESULT.md §三） |
| `selftest/evidence/**`、`selftest/f40_run/**` | 证据 | 见 RESULT.md |

**未改动**：R0 / R2 原文件、`start_dev.py`、`e4b_arm.py`、`public/**`、`.eureka/**`、
`current-note.md`、任何产品代码。

## 1. P0-1 父死看护（D4 + D5）

| 落点 | 原实现 | 补丁 |
|---|---|---|
| R2:614-620（R0:502-508）`Popen([... E.INNER_LAUNCH ...])` + `helper.wait(20)` | 中间层 spawn dev 后立即退出，dev 完全脱离；父死无人管 | `e4b_safe_runner.py:797` 改为 spawn `dev_watchdog_launcher.py`（detached）。看护者 `dev_watchdog_launcher.py:150-159` 每秒校验父 PID + 创建时间（防 PID 复用），父死即 `_kill_tree_exact(dev.pid)`（`taskkill /PID <exact> /T /F` + 残余 pid 逐个精确清理），并写 `dev57_watchdog.json`（`parent_dead/exit_reason/killed`） |
| 无 | 无 dev 树记录 | `e4b_safe_runner.py:168-200` 新增 `_dev_roots/_sentinel_state/gate_now`；boot 记录 `launcher_pid / dev_root_pid / dev_pids[/create_time]` 到 `boot.json` |
| R2:1615-1630 cleanup 只杀 launcher+main | 未记录后代；launcher 用 `/T` 可能连带共享桥 | `e4b_safe_runner.py:1885` 重写：先各 dev root `/T`，再按记录的后代 pid 精确 `/F`，**launcher 不带 `/T`**（避免拖拽共享面）；清理后复核 `residual_alive` |
| 无 | 单 phase 进程 spawn 后退出（D4 形态） | `e4b_safe_runner.py:2102` 起：`--phase boot/panel_observe` 单独运行 → `BLOCKED(detached_phase_not_permitted_use_--phase_run)`；`--allow-detached-phases` **被拒绝**（只打印 `WARNING: ... REFUSED`，不再打开旁路）；唯一支持形态 = `--phase run`（`_run_all_phases`，try/finally 必跑 cleanup） |

## 2. P0-2 崩溃哨兵（D10 + D5）

| 落点 | 补丁 |
|---|---|
| `e4b_safe_runner.py:162` `start_sentinel()` | 运行期每 1s 写 `sentinel.json`：ts / runner pid(+create_time) / dev roots / dev pids / avail_mb / dev_tree_rss_mb；`--phase run` 内常驻 |
| `dev_watchdog_launcher.py:146` | dev 侧每 1s 写 `sentinel_dev.json`（父死时仍能记录 dev 树存活） |
| `hardening.py:270` `sentinel_verdict()` | preflight 判定：哨兵 ts > cleanup.cleaned_at_epoch（或 cleanup 缺失）→ `BLOCKED(prev_uncleaned)`；哨兵内 dev pid 仍存活 → `BLOCKED(prev_uncleaned_dev_alive)`；正常（cleanup 更新更晚且无存活 dev）→ 放行。`ignore_runner_pid` 忽略本进程自己的在写哨兵（`--phase run` 在 preflight 前即启动哨兵写线程） |
| `e4b_safe_runner.py:599`（preflight）、`:724`（boot 前二次校验） | 任一命中 → 拒绝 spawn，不消耗 single-boot |
| cleanup 末尾 | `H.close_sentinel()` 把哨兵改名为 `.closed`；cleanup.json 记 `cleaned_at_epoch` |

## 3. P0-3 资源门补 dev 树（D7）

| 落点 | 原实现 | 补丁 |
|---|---|---|
| 门限 | `MIN_AVAIL_MB=6144`；只读 adapter/child RSS（27.5/38.0MB） | `e4b_safe_runner.py:74-76`：`MIN_AVAIL_MB=8192`、`DEV_TREE_RSS_LIMIT_MB=2048`；`hardening.py:330 resource_gate()`：`avail<8192` → `BLOCKED(resource_avail_below_8192)`；`dev_tree_rss>2048` → `BLOCKED(dev_tree_rss_high)` |
| 测量 | 无 dev 树 | `hardening.py:84-123 tree_rss_mb()`：psutil 递归子进程，按 (pid,create_time) 记录；`resources.json` 增 `dev_tree_rss_mb / dev_pids / avail_mb / avail_floor_mb / dev_tree_rss_limit_mb`（preflight 写全 + boot/observe 经 `H.append_resource_sample` **追加**，见 §9-3）；不可测输入 fail-closed（`resource_avail_unmeasurable` / `dev_tree_rss_unmeasurable`） |
| 运行期 | `R2:1372-1380` 只看 self RSS + avail<6144 | `e4b_safe_runner.py:1600-1647` 每 10s 采样 dev 树 RSS + avail + 熔断状态，任一不满足立即停止并落 `resource_block` |
| boot | 只有 9500MB 单门 | `:735-752` 先 single-dev 锁，再 8192 + dev 树门，再 **8192 前置门**（统一口径，见 §9-3），全过才 spawn |

## 4. P0-4 HTTP 熔断（D2 + D3）

| 落点 | 原实现 | 补丁 |
|---|---|---|
| 常量 | 1s cadence / 15s timeout / cap 16（`R2:67-69`） | `e4b_safe_runner.py:79-84`：cadence 2s / timeout 5s / 并发 2 / 连续 6 次 timeout 即停 |
| 实现 | `R2:812-848` 每 1s 起线程、cap 16、无熔断 | `hardening.py:358 CircuitBreakerProbe`：固定 2 worker + **有界队列**（`max_concurrency*4`，阻塞 put 带 0.2s 超时）；连续 timeout 计数 ≥6 → `stopped=True`、`stop_reason=BLOCKED(api_hung)`、停止入队；`import` 前探针（`:1079`）与观测窗探针（`:1501`）同用 |
| 产物 | `http_samples_pre.json` / `http_samples.json` | 保持原 schema，追加 `breaker_streak / breaker / breaker_tripped / inflight_cap`；`max_concurrency_seen` 可复核 |
| 运行期 | — | 熔断触发 → `resource_block=BLOCKED(api_hung)` 并停止观测窗（`:1623-1647`） |

## 5. 循环硬 deadline + stall（D1）

| 落点 | 原实现 | 补丁 |
|---|---|---|
| 观测主循环 `R2:1358 while True` | 有 `obs_deadline`，无 stall | `e4b_safe_runner.py:1594-1621`（R2-1 后行号见 §9-6）：`H.StallGuard(30s)`，进展签名 = **纯系统侧状态**（`H.obs_progress_signature`：`last_http_state` / `http_timeout_active`（有界布尔，**不取**增长的 streak）/ `log_last_write` / `last_eval_ok_ts` / `dom_hash` / `panel_open`），**签名变化才刷新时钟**，30s 无变化 → `STALL(stall_no_progress:30.0s)`；**任何随采样 tick 无条件增长的计数**（`len(http_samples)` / `len(evaluate_samples)` / `len(dom_samples)` / `len(log_activity)`）均已从签名剔除（R2-1）；另加 `H.Deadline(CASE_INTERNAL_DEADLINE_S)` |
| boot 等待 | `while time.time()-t1<90` 无 stall | `:836-848` 加 `StallGuard`（listener 状态为签名，签名不变 30s → `BLOCKED(stall_no_progress)`）+ 资源门 |
| 全部工具循环 | — | `hardening.py:534-560` `Deadline/StallGuard` 统一实现；清理等待为有界 25s |

## 6. cleanup 强制 / 单 dev 锁 / 共享面（D5、P2-1、P2-2）

| 项 | 补丁 |
|---|---|
| cleanup 必写 | `e4b_safe_runner.py:1885` 在任何路径（含异常）都写 `cleanup.json`（先 dev 目录、再 BASE，最后二次写带 `sentinel_closed`）；`cleanup_ok` 由「端口清空 + 共享面 owner 不变 + 无残余 pid」三项共同决定 |
| 完成判定 | `hardening.py:590 completion_allowed()`：`status=PASS` **且** `cleanup_ok` **且** cleanup.json 存在；`_run_all_phases` 的 `run_result.json` 带 `cleanup_ok`，cleanup 失败即把 PASS 降为 FAIL |
| 单 dev 锁 | `hardening.py:656 acquire_dev_lock()`（`dev_lock.json`，含 owner pid + create_time + **offset + runtime_ports_dev-57 路径/pid**）；boot 前检查，持有者存活 → `BLOCKED(dev_lock_held)`；cleanup 释放 |
| 共享面 | `hardening.py:182 shared_owner_guard()`：运行前后快照 4096/8770/23333 owner；变更 → boot 判 `BLOCKED(shared_owner_changed)`，cleanup 判 `cleanup_ok=false` |

## 7. 保留（与基线一致）

- 单 boot 策略（`boot_attempted` 状态）、tri-source 端口对账、shared_snapshot 读只、
  `taskkill /PID` 精确清理（无按名杀）、F40 入口、证据产物命名（`preflight.json` / `boot.json` /
  `result.json` / `http_samples*.json` / `log_activity.json` / `cleanup.json` / `orphans.json`）。
- 观测判据（panel_open / renderer silence / http streak / verdict）保持不变，仅把
  `resource_block` 的来源扩展到新门限。

## 8. 尚未做的（不属本补丁）

- 未改 `test_entry_adapter.py`（P0-3 在适配器侧的镜像采样另批；本补丁在 runner 侧已给出
  `dev_tree_rss_mb`，可供适配器后续消费）。
- 未实施 P1-3 日志滚动上限、P2-2 的「崩溃后核对上一次 owner」（当前快照前后对账已覆盖运行期）。

## 9. 复核后修订（2026-11-16，E4b 安全补丁修订叶；依据 `verify_20261116/VERIFY_REPORT_20261116.md`）

### 9-1 D1 StallGuard 语义（中-高）

| before | after |
|---|---|
| `beat()` **无条件**刷新 `self.last`（`hardening.py:562-566` 旧版），`key` 只记录不参与判定；两处调用点每轮 beat（boot 每 2s / obs 每 0.2s）→ `silent_for()` 永不达 30s，STALL 恒不触发 | `beat()` 仅在 **progress 签名变化**时刷新：`last_key is None` 或 `key != last_key` → 刷新并返回 True；`key is None` 永不刷新（`hardening.py:612-655`）。obs 调用点（`runner:1608-1615`）的签名同时**剔除心跳计数**（不取 `len(log_activity)/len(evaluate_samples)/len(dom_samples)`，改取「实际 changed 日志 / 成功 eval / 真实 DOM 快照」），否则每 tick 增长的样本数会再次使签名恒变；boot 调用点（`runner:836-848`）增加 `except StallDetected → BLOCKED(stall_no_progress)` |
| RED 载体 = `simulate_legacy_loop`（常量模型，恒红；只测「不 beat」形态，覆盖盲区） | RED 载体 = `_LegacyStallGuard`（无条件刷新旧语义），**同 key 40s 零进展 → 断言其必须 STALL** → 旧语义必红；GREEN = 同 key 40s 必 STALL + 签名变化刷新 + Deadline 有界（`selftest/run_selftest.py` case 6） |

### 9-2 case-1 GREEN 承重性（中）

| before | after |
|---|---|
| `selftest/run_selftest.py` 旧 `green_fn` 只把 `gone/child_gone/parent_dead/exit_reason/killed` 放进 `detail` **返回**，无断言 → 看护失效仍 PASS | 补 9 条断言：root/child 均消失、watchdog `parent_dead=true`、`exit_reason=parent_dead`、`killed[0]` 为 root `/T` 且 ok、**pre-kill 记录**含 root+child、`dev_pids_after=[]`、事后复核无 pre-kill pid 存活、sentinel source=`watchdog_launcher` |

### 9-3 9500/8192 口径统一（中）

| before | after |
|---|---|
| `runner:79` 常量已 8192，但 `boot_precondition_ok` docstring 与内嵌 selftest 仍 9500/9499.9 → `--phase selftest` 必 FAIL；`PATCH_DIFF §3` 的「9500 前置门」不存在 | docstring 改 8192；内嵌 selftest 改 `GREEN_precondition_8192_allows_boot` / `RED_precondition_8191_9_blocks_boot`；`boot_precondition_ok` 下沉到 `hardening.boot_precondition_ok(floor=AVAIL_FLOOR_MB)`，live 路径与静态测试共用同一 8192 边界；`PATCH_DIFF §3` 更正 |

### 9-4 其它子项（低-中）

| # | before | after |
|---|---|---|
| ① `--allow-detached-phases` 旁路 | `runner:2099-2105` 打开 detached 单 phase（不启 sentinel、无 finally cleanup）；`runner:2116` 条件放行 | `hardening.detached_phase_decision()`：boot/panel_observe **一律 BLOCKED**；flag 仅产生 `WARNING: ... REFUSED` 并记 `allow_detached_phases_ignored=true`，不再打开旁路（`runner:2099-2120`） |
| ② watchdog 先取树再杀 | `dev_watchdog_launcher.py:62` 在 root 已死后才 `pids_in_tree(root)` → 恒空；`dev_pids_after` 恒 `[]` | `_kill_tree_exact` **先快照** `pre = pids_in_tree(root)` 再杀；逐个精确 `/F` 残余；`post_alive` = pre-kill 记录中仍存活者。report 新增 `pre_kill_pids`，`dev_pids_after` = `post_alive`（真实复核） |
| ③ resources.json 采样接线 | `runner:194 _append_resource_sample` 死代码；观测字段只落 `resources_obs.json` | `hardening.append_resource_sample()` 为单写者；boot（每 2s gate）与 observe（每 10s gate）均追加到 `resources.json`（samples 上限 200）；`resources_obs.json` 保留为汇总 |
| ④ sentinel stop→close 顺序 | `phase_cleanup` 先 `close_sentinel`（`:2008`），`_run_all_phases` 之后才 `stop_sentinel`（`:2074`）→ 写线程可能在 `.closed` 后重建，靠 2s grace 侥幸放行 | `phase_cleanup` 在 `close_sentinel` **之前**调用 `stop_sentinel()`（`runner:2008`）；`_run_all_phases` 的 `stop_sentinel()` 变为幂等 no-op |
| ⑤ None/采样异常 fail-closed | `resource_gate(None, ...)` 跳过 avail；`tree_rss=None` 跳过；`listening()` 异常 → 各端口空列表 → before==after==[] 判 ok | `resource_gate`：`avail is None` → `BLOCKED(resource_avail_unmeasurable)`；`dev_tree_rss is None` → `BLOCKED(dev_tree_rss_unmeasurable)`。`shared_owner_snapshot` 透传 `_error`，`shared_owner_guard` 任一侧 `_error` → `shared_owner_unobservable`（NOT ok） |
| ⑥ 队列有界 | `hardening.py:380 queue.Queue()` 无 maxsize | `queue.Queue(maxsize=max_concurrency*4)`；spawner `put(timeout=0.2)`，`queue.Full` 时跳过本轮不阻塞（`hardening.py:433-434, 495-513`） |
| ⑦ dev_lock 口径 | 锁只含 owner pid/create_time，固定 `BASE` | `acquire_dev_lock(..., runtime_ports_path=RT_PORTS)`：锁记录 `offset` + `runtime_ports_path/pid/tag`；阻塞结果返回 `owner_offset/owner_runtime_ports_path`；boot 以 `runtime_ports_dev-57.json` 口径登记（`runner:726`） |

### 9-5 修订后静态回归

| 轮次 | 对象 | run_id | 结果 |
|---|---|---|---|
| 复核 1 修订后 | `run_selftest.py`（12 案） | `20261116T043750Z_26188` | `PASS`，12/12，wall 12.67s，`orphans=[]` |
| 复核 1 修订后 | 内嵌 `--phase selftest`（13 checks） | `20261116T043803Z_24820` | `PASS`，13/13 |
| **R2-1 收口（本轮终版）** | `run_selftest.py`（12 案，含扩展） | `20261116T050155Z_24916` | `PASS`，12/12，wall 12.941s，`orphans=[]`，avail_min 10711.8MB，child_rss_max 126.562MB |
| **R2-1 收口（本轮终版）** | 内嵌 `--phase selftest`（16 checks） | `20261116T050213Z_23016` | `PASS`，16/16，wall 0.528s，`orphans=[]` |
| **R2-1 收口（本轮终版）** | F40 适配器 `--self-test` | `20261116T045728Z_20612` | `SELF_TEST_ALL_PASSED=True`（S1–S12，9.653s） |

- 证据：`rev_r2_1/f40_full_v2/**`、`rev_r2_1/f40_embedded_v2/**`、`rev_r2_1/embedded_base/selftest/selftest.json`。
- 更早同轮（preflight/boot reason 文案微调前）：`rev_r2_1/f40_full/**`（`20261116T045640Z_19140`）、`rev_r2_1/f40_embedded/**`（`20261116T045716Z_22556`），同样全 PASS；终版以 v2 为准。
- 复核 1 修订后证据：`selftest/f40_run_rev2/**`、`selftest/f40_embedded_selftest_rev2/**`。

### 9-6 R2-1 obs progress 签名剔除无条件计数（中，复核 2 唯一必改残留）

| before（复核 2 判定：部分关闭） | after（本轮） |
|---|---|
| `runner:1608-1614` 签名仍含 `len(http_samples)`（每个探针节拍 2s 无条件 +1，超时样本也算）→ 观测窗内 40s 零进展 `raised=null`，30s STALL **不可达**（CF1b） | 签名改由 `hardening.obs_progress_signature()` 生成（`hardening.py:688-719`；`http_state_tag:655` / `dom_state_hash:673`），**只含系统侧状态 / 状态变化**：`last_http_state`（最近探针结果标签 `ok:<status>`/`timeout`/`error`；相同结果重复不算进展）、`http_timeout_active`（`bool(streak>0)` 有界布尔，**刻意不取**增长的 `timeout_streak`——它在悬挂时单调增长，会再次破坏守卫）、`log_last_write`（最后一次真实日志写 epoch）、`last_eval_ok_ts`（最后一次**成功** evaluate）、`dom_hash`（DOM 快照内容 sha256 前 16 位）、`panel_open`（一次性迁移布尔） |
| 无条件计数：`len(http_samples)` / `len(evaluate_samples)` / `len(dom_samples)` / `len(log_activity)` | **全部剔除**；`dom_samples` 取 `[-1].markers` 的内容哈希而非快照个数；调用点改为 `runner:1693-1706`（`last_eval_ok_ts` 于 `:1674` 初始化、`:1755` 仅成功后更新） |
| RED 载体只有 `_LegacyStallGuard`（无条件刷新旧语义） | RED 新增「原始样本计数签名」：同一守卫 + `key=(len(samples),)`，42s 零进展 → 不 STALL → 断言「必须 STALL」失败（`AssertionError`，实测 `raw_sample_counter=None`）；GREEN 新增「状态签名 42s 零进展 → 30.0s 必 STALL（`distinct_states=1`）」+ 四类真进展刷新（eval 成功 / 日志写 / DOM 变化 / HTTP 状态变化）+ 「相同 timeout 重复不算进展」 |
| `RESULT.md §七` / `PATCH_DIFF §5` 曾声称「每 tick 无条件增长计数已剔除」（过度声明） | 本轮回正：§5 口径已与实际一致；§9-6 记录复核 2 的 `raised=null` 实测；本轮 GREEN 实测 `stall_no_progress:30.0s` |

### 9-7 R2-2 dev_lock 以 runtime_ports owner 存活参与拒绝（低，可选已做）

| before（复核 2：部分关闭） | after（本轮） |
|---|---|
| `acquire_dev_lock` 只判 `dev_lock.json` 的 owner 存活；`runtime_ports_dev-57.json` 的 pid 只登记不参与拒绝（半死实例若跳过锁且不占口则漏） | 抽出纯判定 `hardening.dev_lock_conflict(existing, rp, owner_pid, alive_fn)`（`hardening.py:828-853`）：①锁 owner 存活 → `dev_lock_held`；②**无锁但 `runtime_ports.pid` 存活且非本进程** → `runtime_ports_owner_alive`（回传 `owner_runtime_ports_pid` / `owner_runtime_ports_path`）。`acquire_dev_lock`（`:855` 起）复用该判定 |
| 炮制风险 | 纯函数零 IO，可离线 red-first；真实落盘路径在 `case_dev_lock` 用真 sleeper 端到端验证（`runtime_ports_live_owner` 断言）；boot 命中时既有路径返回 `BLOCKED(dev_lock_held)`（reason 由返回体决定，`runner:725-735`） |
