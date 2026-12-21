# B7 跨实例锁争用 / 日志风暴修复 —— 叶级结果（B7 叶）

> 角色 = B7 叶（group lead 委派 W1）。**不宣称全局闭合**；以下为叶自测证据，待 group lead 整合 + 主线程独立复算。
> 变更档：`.trae/documents/20261204_模块0_B7跨实例锁争用修复.md`
> 写面：`b7_protocol.py` / `b7_worker.py` / `u0_bridge_standalone.py` + `test_b7_lock_contention.py`；**未改 `u0_http_bridge.py`（B1 单写）**。
> 未触碰真实 `data/b7` 与事故 pid 29936；全部测试用临时目录 + 伪造/临时 PID。

## 1. 结论（叶级）

- **采用**：保守修复（必做）+ 优先方案可落地部分（每实例目录派生）。
  1. **start_time 校验**：`is_shard_lock_stale()` 由「仅 pid 存活」升级为「pid 死 → stale；pid 活但活进程创建时刻晚于锁记录 start_time+容差 → PID 复用 → stale」，单侧方向，正常活锁不误抢。
  2. **有界等待/退避**：异分片活锁时 worker 进程内**有界重试**（`--lock-wait-s`/`EUREKA_B7_LOCK_WAIT_S`，缺省 5s），窗口内解除即接管，超窗才 `exit 4`；同分片 `ShardLockHeld` 保持立即 `exit 4`。
  3. **每实例 B7 目录派生**：`EUREKA_INSTANCE_TAG`/`EUREKA_SPECTRUM_OFFSET` → `b7-<token>`，仅独占隔离（`EUREKA_ISOLATION=full` / `EUREKA_SELF_ITERATION=1`）生效，默认共享逐字兼容；standalone 双通道注入（guard env + bridge `--env`）。
- **残差**：bridge 进程内 worker 的每实例隔离若**不**经 env，仍需 B1 改 `u0_http_bridge.b7_dir_path()`；本叶给出 env/launcher 契约（见 §4）。

## 2. 测试结果

| 测试 | 命令（workdir=`D:\eureka_agent`） | 结果 | 证据（第 2 次回炉） |
|---|---|---|---|
| 叶级验收（守卫 v2 + 红先证） | `D:\miniconda3\python.exe -m pytest modules/模块0_核适配层/test_b7_lock_contention.py -q -s` | **10 passed**（~3s） | `rerun3_lock_contention.log` |
| 协议 + worker 回归 | `... test_b7_protocol.py test_b7_worker.py -q` | **48 passed**（~25s） | `rerun3_protocol_worker.log` |
| 集成 + standalone（真实子进程） | `... test_b7_bridge_integration.py test_u0_bridge_standalone.py -q` | **26 passed**（~31s） | `rerun3_integration_standalone.log` |
| standalone 单跑（传播证据） | `... test_u0_bridge_standalone.py -q -s` | **14 passed**（~27s） | `rerun3_bridge_standalone.log`（含 `[I7-b7] S5 bridge-hosted worker status in tmp b7: pid=23020 ...`） |
| lock + guard 逻辑 + detach + healthz | `... test_b7_lock_contention.py test_u0_b7_guard_logic.py test_u0_bridge_standalone_detach.py test_u0_b7_guard_healthz.py -q` | **74 passed, 34 subtests**（~6s） | `rerun3_guard_healthz_lock.log` |

**产品栈在线复跑（未触碰）**：8770 owner=**38020**、23336 owner=**37500**、8779 owner=**39180**、产品 B7 worker **37608** alive；四组复跑前后真实 `data/b7/shard.lock` **pid=37608 / mtime_ns=1796405590699045000 / sha256=d6f3d179…ea28（不变，kind=unchanged）**。全程**未绑定 8770/23336/8779**、未停/重启/杀产品进程。

**守卫 v2（第 2 次回炉，替代 v1）——修正 v1 误报**：
- **v1 问题（组 lead 复现）**：v1「测试前后对真实锁做全局快照、teardown 断言未变」会误报——用户 Cherry 01:30 重启共享栈，产品 worker（pid 24204→37608）正常写了真实 `data/b7/shard.lock`，被 v1 判成“测试写入”。**在产品可并发重启的机器上，“全局锁未变”不可靠**。
- **v2 主判据 = 路径确定性（硬失败，不依赖产品是否重启）**：测试夹具在 spawn 前/解析时断言任何 `b7_path` **绝不等于**真实 `modules/模块0_核适配层/data/b7` 且**必须位于测试 tmp 根下**。实现：`b7_shared_guard.assert_isolated()` / `assert_spawn_isolated()` / `guarded_resolver()`；接入点：`test_b7_lock_contention._spawn`、`test_b7_worker._spawn`、`test_b7_bridge_integration`（`bridge.b7_dir_path()`）、`test_u0_bridge_standalone.test_s5_smoke`（`_launch` argv + `b7_dir`）。
- **v2 次级 = 归因感知指纹（可选）**：保留真实锁快照；teardown 若变化，读新锁 `pid`：**pid ∉ 本测试登记 PID ⇒ external（记录不失败）**；**pid ∈ 本测试登记 PID ⇒ 失败**；无可读 pid ⇒ unknown（不失败，主判据兜底）。测试 spawn 时 `record_test_pid()` 登记。
- **红先证**：`test_path_guard_rejects_real_b7`（真实目录/spawn/resolver 三路必被拒，tmp 放行）；`test_attribution_guard_external_vs_test`（external pid 37608→不失败；测试 pid 5555→必失败；未变→unchanged）。
- **复跑前后真实锁指纹（未变）**：pid=37608 / mtime_ns=1796405590699045000 / sha256=d6f3d179…ea28，四组 before==after（kind=unchanged；本轮窗口无 external）。

**写入史（如实更正）**：
- **00:33 的写 = 本叶上一轮的一次“恢复写”**（把事故锁写回 pid=29936 原文）——上一轮「data/b7 写入=0」不成立，已如实登记。
- **01:30 / 01:33 的写 = 用户 Cherry 重启共享栈时产品 worker 的正常写**（pid 24204→37608），**非测试**，不应判红。
- **本轮只读、不写/不恢复共享面**（真实锁现归产品 worker 37608 所有，保持产品态）。
- **不改 `GROUP_REPORT.md`**（由组 lead 统一更正口径）。

## 3. 关键证据（测试输出摘要，原文见对应 log）

- 死 pid 陈旧锁接管：
  `[EVIDENCE] b7_dead_pid {"dead_pid": 999999, "stale": true, "taken_pid": 33376}`
- PID 复用（同 pid、活进程、start_time 不符）：
  `[EVIDENCE] b7_pid_reuse {"alive_pid": 33376, "old_epoch": 1796397963.108, "real_creation": 1796401560.149, "stale_on_reuse": true, "not_stale_normal": true}`
  （`real_creation` = Windows `GetProcessTimes` 实测；`stale_on_reuse=true` = 判复用可接管；`not_stale_normal=true` = 正常活锁不误抢。）
- 双 shard key 共目录、第二个 worker 有界等待不热循环：
  `[EVIDENCE] b7_two_shards {"second_rc": 4, "second_error": "shard_lock_conflict", "second_elapsed_s": 3.578, "lock_pid_after": 29424, "status_pid_after": 29424, "holder_alive_during_wait": true}`
  → 第二个 worker rc=4 且 **耗时 ~3.6s（含启动 + 1.5s 有界等待）**，非立即退出；锁未被抢占（仍属 first_pid）、status 未被覆盖、持有者全程存活。

- **真实事故工件只读复核（历史，上一轮）**（`incident_lock_start_time_check.log`，**只读、未接管**）：当时（恢复态）`data/b7/shard.lock`（pid=29936，start_time=2026-12-04T14:14:50.945Z）：
  - `pid_alive=true`；
  - 该 pid **实际创建于锁写入之后 272.709s**（creation_epoch−lock_epoch）；
  - `is_shard_lock_stale=true`（容差 5.0s）→ **确证为 Windows PID 复用**（活进程不是锁写入者）。
  → 修复后默认 worker 会判其 stale 并接管，而非旧逻辑的 `ShardLockConflict` 热循环。此为根因假设（PID 复用）的实证闭环。
  → **现真实锁为产品态 pid=37608**（产品 worker 正常持有），本叶不再读写/恢复共享面。

## 4. 残差 / env-launcher 契约（不可由本叶完成）

- **R1（bridge 单写）**：默认 bridge 宿主模式下，bridge 与 worker 要读同一隔离目录：
  - **env 契约（无需改 bridge）**：隔离实例启动 bridge 进程时设 `EUREKA_B7_DIR=<模块0>/data/b7-<tag>`；`b7_dir_path()` 已优先读它，`_b7_worker_env()` 随之传给 worker。建议 owner = **B1**（确认/落 start_dev）与 **start_dev / f29**（设置 env）。
  - **standalone 已落地**：`EUREKA_ISOLATION=full` / `EUREKA_SELF_ITERATION=1` 时，`u0_bridge_standalone` 自动派生 `b7-<tag>` 并同时注入 guard env 与 bridge 子进程 env；standalone 看护路径无需人工配置。
- **R2（start_dev）**：每实例 bridge 启动处设置 `EUREKA_B7_DIR`（建议 owner = start_dev / f29 侧）。
- **R3**：`process_start_time_epoch` 不可得（权限/非 Windows 且缺 psutil）→ 退化为「不据 start_time 判 stale」（保守不误抢）；该情形 PID 复用防护依赖 pid 存活判定。

## 5. `healthz status_stale` 去重建议（交 B1，本叶未改 `u0_http_bridge.py`）

- 现象源：`u0_http_bridge.py:2720-2734 _b7_downgrade_if_stale()`，命中 stale 每次 healthz 都 `logger.warning(...)`（实际 WARN 在 `:2728-2731`），无去重。
- 判据源：`u0_http_bridge.py:2704-2717 _b7_status_stale_reason()`（返回 `pid_dead` / `status_stale` / 空串）。
- 建议：模块级 `_B7_STALE_WARN_STATE` 按 `(reason, pid)` 去重 + 最小间隔（如 60s）再 WARN；`state` 降级与 healthz 返回形状不变（W5 契约 C2/C3 不变）。B1 已并行实现，此为交叉核对。

## 6. 回炉补证（2026-12-05）：写入路径审计 / 守卫 / 归属 / 默认兼容

### 6.1 真实 `data/b7` 写入路径审计（逐一验证，非臆测）

| 候选 | 结论 | 证据 |
|---|---|---|
| `test_b7_worker.py`（逐一核对所有 `_spawn`/`_run_cli`） | **干净**：每个拉起均带 `--b7-dir <tmp>/b7`（`_run_once_eval` 亦然）；`_resolve_b7` 优先 `--b7-dir` | L281/753/809/827/860/867/888/905/924/961/992/1024 均含 `--b7-dir` |
| `test_b7_lock_contention.py` | **干净**：`_spawn` 强制 `env.pop("EUREKA_B7_DIR")` 且必带 `--b7-dir`；单测无真实写 | `_spawn` 内 pop + 各调用带 `--b7-dir` |
| `test_u0_bridge_standalone.py::test_s5_smoke` | **曾是真凶（已修 + v2 加强）**：真实桥→B7 worker，原无 b7 目录 → 缺省 `data/b7` | v2：临时空闲端口（`_free_port()`，非 8770）+ `--b7-dir <tmp>/b7` + spawn/路径断言 + **断言 `<tmp>/b7/status.json` 出现（证明 EUREKA_B7_DIR 传播到桥→worker）** + 按 PID 精确清理 guard/bridge/worker |
| `test_b7_bridge_integration.py::test_worker_host_spawn_and_stop_only_own_pid` | **干净**：`EUREKA_B7_DIR=<tmp>/b7_host` + 假命令 `python -c sleep` + `bridge.b7_dir_path()` 路径断言 | L926/L930/L941 |
| 上轮“真实事故工件只读复核”脚本 | **只读**：仅 `read_shard_lock`/`is_shard_lock_stale`/`process_start_time_epoch`；**恢复动作**用 `atomic_write_json` 写回事故原文一次（历史，已登记） | `incident_lock_start_time_check.log`；恢复命令见 §2 |

结论：唯一真实写路径（历史）= `test_s5_smoke`（已修）+ 事故锁原文**恢复写一次**（有意、内容一致）；01:30/01:33 的写为**产品重启**（pid 24204→37608），非测试。现测试为路径确定性守卫 + 归因感知指纹，**不再写共享面**。

### 6.2 `data/b7-dev-322/` 归属（不删他支线产物）

- 判定 = **dev-322 实例（别支线 MDLT full-isolation）产物**，**非本组测试派生**，**不清理**。
- 证据：`test_reports/instances/OFFSET_REGISTRY.md` 记录 `dev-322 (EUREKA_ISOLATION=full; private kernel 23658 / bridge 9092 / HSG 9101) IN USE`，其 full bring-up 时间 16:24/16:37Z 与 `b7-dev-322/logs/b7.log` 两条「B7 worker 已拉起 pid=34760 / pid=2732」一致；本组改动代码/测试**无** `dev-322` 标识（已改中性 `dev-shared`），且从不把 `EUREKA_B7_DIR` 指向该目录。

### 6.3 默认兼容复核

- 非隔离默认仍共享 `data/b7`：`resolve_b7_dir(None, env={}) == DEFAULT_B7_DIR`；`resolve_b7_dir(None, env={"EUREKA_INSTANCE_TAG":"dev-shared"}) == DEFAULT_B7_DIR`（无 isolation 不派生）。
- `resolve_b7_env({"EUREKA_INSTANCE_TAG":...}) == {}`（共享不回注）；仅 `EUREKA_ISOLATION=full` / `EUREKA_SELF_ITERATION=1` 才派生 `b7-<tag|offset-N>` 并回注。
- 断言见 `test_b7_lock_contention.py::test_instance_b7_dir_derivation_default_compatible`（通过）。

### 6.4 守卫 v2 红先证（产品在线可复算）

- 路径确定性（主判据）：`test_path_guard_rejects_real_b7` →
  `[EVIDENCE] b7_path_guard {"real_b7_dir":"...\\data\\b7","real_rejected":true,"tmp_accepted":true,...}`
  （真实目录 / spawn 指向真实 / instrument resolver 返回真实，三路均 AssertionError；tmp 放行）。
- 归因感知（次级）：`test_attribution_guard_external_vs_test` →
  `[EVIDENCE] b7_attribution_guard {"external_kind":"external","external_pid":37608,"unknown_kind":"unknown","test_fails":true}`
  （外部 pid 37608 → external 不失败；测试 pid 5555 → 失败；删除/无可读 pid → unknown 不失败）。
- 模块 teardown 归因输出：`[GUARD] b7_shared {"after_pid":37608,"before_pid":37608,"kind":"unchanged"}`（四组复跑）。
- instrument 三解析点（绿/红）：`test_resolve_instrumentation_red_green` →
  `[EVIDENCE] b7_resolve_instrument {"worker":"tmp_ok/default_reject","standalone":"tmp_ok/default_reject","bridge":"tmp_ok/default_reject",...}`
  （`b7_worker._resolve_b7` / `u0_bridge_standalone.resolve_b7_dir` / `u0_http_bridge.b7_dir_path` 显式 tmp 放行；默认解析到真实/非 tmp 必被拒）。
- S5 桥→worker 传播证据（临时端口 + 临时 b7）：
  `[I7-b7] S5 bridge-hosted worker status in tmp b7: pid=23020 dir=C:\Users\...\Temp\w10_5_s5_edk8ciel\b7 (EUREKA_B7_DIR propagation OK)`
  —— 桥宿主的 B7 worker 实际把 status 写入**临时** b7，证明 `EUREKA_B7_DIR` 传播到桥→worker；`--stop` 后按 PID 精确清理（log `rerun3_bridge_standalone.log`）。

## 7. 复算命令

```powershell
# 叶级验收（含双 shard / PID 复用 / 死锁接管 / 守卫红先证）
D:\miniconda3\python.exe -m pytest modules/模块0_核适配层/test_b7_lock_contention.py -q -s

# 回归（含守卫）
D:\miniconda3\python.exe -m pytest modules/模块0_核适配层/test_b7_protocol.py modules/模块0_核适配层/test_b7_worker.py -q
D:\miniconda3\python.exe -m pytest modules/模块0_核适配层/test_b7_bridge_integration.py modules/模块0_核适配层/test_u0_bridge_standalone.py -q
D:\miniconda3\python.exe -m pytest modules/模块0_核适配层/test_b7_lock_contention.py modules/模块0_核适配层/test_u0_b7_guard_logic.py modules/模块0_核适配层/test_u0_bridge_standalone_detach.py modules/模块0_核适配层/test_u0_b7_guard_healthz.py -q

# 真实共享锁指纹（只读；复跑前后应完全一致）
D:\miniconda3\python.exe -c "import sys,json;sys.path.insert(0,'modules');from 模块0_核适配层 import b7_shared_guard as g;print(json.dumps(g.fingerprint(g.shared_lock_path()),ensure_ascii=False))"

# 派生/创建时刻直查
D:\miniconda3\python.exe -c "import sys;sys.path.insert(0,'modules');import 模块0_核适配层.b7_protocol as p,os;print(p.process_start_time_epoch(os.getpid()));print(p.instance_b7_dirname(p.default_b7_dir(),{'EUREKA_INSTANCE_TAG':'dev-236'}))"
```
