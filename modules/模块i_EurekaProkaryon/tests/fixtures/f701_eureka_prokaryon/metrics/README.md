# F701 · A0-METER 四指标外部探针包（`metrics_package@0`）

> **身份**：F701 `[P-A0-2]` A0-METER 交付物（G-M 度量组组长）。
> **唯一依据**：`modules/模块i_EurekaProkaryon/contracts/metrics_contract@0.md` + `@0.json`。
> **边界**：只写 `modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/**`；**不实现核内埋点**、**本包不跑 live**。
> **观测面**：HTTP / SSE / SQLite（只读 `mode=ro`）/ OS 进程指标。**不采信核内自述**。
> **诚实边界**：未测 = `[UNMEASURED]`；观测动作未发生 = `UNDECIDABLE`；超时**绝不**写成 `None` / `False` / 空数组 / 0 条。

---

## 0. 文件清单

| 文件 | 作用 |
|---|---|
| `probe_lib.py` | 共用库：HTTP/SSE 客户端、SQLite 只读、进程树 RSS/PID/端口 owner、时间墙、六值结果、器械自检、复算指纹 |
| `probe_m1.py` | M1 `A_main_kernel`（共同端点 = interrupt → 外部可观测静止；处理臂附加断言） |
| `probe_m2.py` | M2 `throughput_queue`（吞吐面 + 队列面双面；任一面不可观测 → `UNDECIDABLE`） |
| `probe_m3.py` | M3 `memory_per_session`（全扫描 `N_sweep`；进程树合计 RSS） |
| `probe_m4.py` | M4 `crash_recovery`（两臂不同注入对象；affected_ratio / fail_closed / recovery_bounded） |
| `probe_aep.py` | AEP-1..5 + `aep_scale_events` / `aep_migration` / `aep_oom` / `aep_split_brain` |
| `probe_sem.py` | 语义探针骨架（两臂事件逐环比对 + 诚实性：自述 vs 外部证据） |
| `redfirst.py` | 红先证两跑制（16 键逐键 RED / GREEN；`--dry-run` 静态校验） |
| `recompute.py` | 复算 CLI（契约 §五；只读本地证据、确定性、不联网） |
| `probe_manifest.json` | 机读清单（指标 → 脚本 → 参数 → 输出字段 → 自检项 → 红先证映射） |
| `README.md` | 本文件 |

> `recompute.py` 是 `metrics_contract@0 §五` 要求的复算入口，因此作为第 11 个文件提供；其余 10 项与任务清单一致。

---

## 1. 六值语义（冻结）

`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`

| 值 | 含义 |
|---|---|
| `PASS` | 观测完成 + 器械自检成立 + 判定式 `met`（或臂级观测完成、判定式待 baseline 时 `judgement=undecidable`） |
| `FAIL` | 观测完成 + 器械自检成立 + 判定式 `not_met`（产品红） |
| `BLOCKED` | 前置不成立（实例归属不一致 / 协同锚点缺失 / 未授权注入 / 目标不唯一），**不得注入** |
| `UNDECIDABLE` | 观测动作未发生 / 观测面缺失 / 器械自检不成立 / 口径不可判定 |
| `STALL` | 连续 `stall_s` 无可观测进展 |
| `TIMEOUT` | 到达 step / case / whole 代码级墙 |

> 探针不把 `TIMEOUT` / `STALL` / `BLOCKED` / `UNDECIDABLE` 落成空值或「确认不存在」。
> `recompute.py` 将 `TIMEOUT/STALL/BLOCKED` 归一为 `UNDECIDABLE`（契约要求复算只输出 `PASS|FAIL|UNDECIDABLE`）。

---

## 2. 时间墙参数（代码级）

| 维度 | 值 | 实现 |
|---|---|---|
| 每步 `step` | **≤30s** | `Wall.begin_step()` + `time.monotonic` 检查 |
| 单案 `case` | **≤120s** | `Wall.check()` |
| 整轮 `whole` | **≤300s** | `Wall.check()`（>5min 需该特定轮次人类授权） |
| `stall` | **30s 无进展** | `Wall.progress()` 心跳 + `Wall.check()`；写 `TEST_WALL_PROGRESS_FILE` |
| 第二层硬墙 | `threading.Timer` | `HardWatchdog`（防阻塞调用逃逸代码级检查） |
| 外部 `subprocess.run(timeout=)` | 仅第二层 | 不作为唯一墙 |
| 无窗 | `creationflags=0x08000000` | `run_hidden()` 统一 |

> 唯一测试入口：`tests/_harness/test_entry_adapter.py`（F40）。本包**不直跑 live**；live 必须经适配器。

---

## 3. 每指标：观测面 / 触发 / 复算命令

### 3.1 M1 `A_main_kernel`（`probe_m1.py`）

**观测面（全部外部）**

- `POST /session/{id}/interrupt` → `accepted_at_ms`（t0，**服务端时钟**；探针不使用本机时间替代）
- `GET /session/{id}/state` → `state ∈ {idle, terminal}`（非 busy）
- SQLite `event(aggregate_id)`：`count` / `max(appended_at_ms)`；`[t, t+W_ms]` 内**无新增 durable 行**
- 处理臂附加：`session.terminal` 行数 == 1；`post_terminal_events` == 0

**触发**：提示词注入长任务 → 等 `GET /state = busy` → `interrupt` → 25ms 轮询至非 busy → 读账本窗口。`W_ms = prereg.load.W_ms`（默认 200，两臂同值，当轮不得改）。

**复算命令（可复制）**

```text
python modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/recompute.py --run run_0 --metric A_main_kernel --arm baseline --json-out modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/out/A_main_kernel.baseline.json
python modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/recompute.py --run run_0 --metric A_main_kernel --arm adaptive --json-out modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/out/A_main_kernel.adaptive.json
python modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/recompute.py --run run_0 --metric M1_additional --arm adaptive --json-out modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/out/M1_additional.adaptive.json
```

**器械自检（不成立 → `UNDECIDABLE`）**

- `interrupt_id_in_ledger`：`interrupt_id` 可在 event 表 `session.terminal` 行检索到
- `accepted_at_ms_skew_le_5000ms`：`accepted_at_ms` 与探针墙钟差 ≤ 5000ms
- `state_endpoint_hits_gt_0`：state 端点命中数 > 0
- `instance_offset` / `instance_http_port` / `instance_not_shared_kernel`：offset / PID / 端口三源一致

### 3.2 M2 `throughput_queue`（`probe_m2.py`）

**观测面**

- `GET /healthz.counters.events_appended_total`
- `GET /healthz.counters.queue_depth` / `queue_depth_max` / `rejected_total`
- SQLite `SELECT count(*) FROM event`（与 counters 互验，差 ≤ 1%）
- 注入器完成计数

**触发**：按 `N_declared = max(N_sweep)` 注入 N 路会话与事件 → 稳态窗口（默认 5000ms）每 100ms 采样 counters。

**复算命令（可复制）**

```text
python modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/recompute.py --run run_0 --metric throughput_queue --arm baseline --json-out modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/out/throughput_queue.baseline.json
python modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/recompute.py --run run_0 --metric throughput_queue --arm adaptive --json-out modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/out/throughput_queue.adaptive.json
```

**器械自检**

- `injector_completed_eq_sessions_created`
- `counters_monotonic`
- `queue_fields_present`（`queue_depth` 与 `queue_depth_max` **同时存在**）
- `db_growth_vs_counter_within_1pct`
- `instance_offset` / `instance_http_port`

> **双面纪律**：吞吐面或队列面任一不可观测 → `status=UNDECIDABLE`（G-ROUND-GO 不过），不得以吞吐单面判过。

### 3.3 M3 `memory_per_session`（`probe_m3.py`）

**观测面**

- `GET /healthz.pool.shards[].pid` / `.sessions_active` / `.rss_bytes`
- OS：shard pid + 子进程 RSS（**进程树合计**）
- `GET /healthz.instance.offset`

**触发**：对每个 `N ∈ N_sweep`：起 N 个空会话 → 预热 5000ms → 250ms 间隔采样、共 **40** 次 → 中位数。
`mem[N] = (median(sum_rss_at_N) − median(sum_rss_at_0)) / N`。

**复算命令（可复制）**

```text
python modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/recompute.py --run run_0 --metric memory_per_session --arm baseline --json-out modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/out/memory_per_session.baseline.json
python modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/recompute.py --run run_0 --metric memory_per_session --arm adaptive --json-out modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/out/memory_per_session.adaptive.json
```

**器械自检**

- `pid_set_nonempty_and_eq_n_current`
- `rss_readable_for_all_tree_pids`（缺失 RSS 不得静默少算）
- `pid_owner_belongs_to_instance`
- `dual_stack_dedupe`（IPv4/IPv6 统一 set 去重，**禁用 `-First 1`**）
- `measurement_exclusive`（进程树内无构建/子代理签名）
- `instance_offset` / `instance_http_port`

> 判定：`∀N: mem_treat[N] ≤ manifest.mem_threshold[N]`（**全部 N 通过**，不得只取最好 N）。

### 3.4 M4 `crash_recovery`（`probe_m4.py`）

**注入对象（写死）**

| 臂 | 对象 | 规则 |
|---|---|---|
| 基线 | `unique_opencode_executor` | 实例 HTTP 端口 owner，**唯一**；不按进程名匹配；owner 不唯一 → `BLOCKED` |
| 处理 | `one_of_n_aep_shards` | `sessions_active > 0` 的 shard 中 `shard_id` 字典序最小者；注入前记录 `{shard_id, pid, sessions_active}` |

**观测面**

- `GET /healthz.pool.shards[]`
- `GET /session` / `GET /session/{id}/state`
- 受影响 session 的请求 → `409/503` + 机器可读错误码
- SQLite：`event.seq` 连续性、`session.terminal` 行

**三分量**：`affected_ratio` / `fail_closed` / `recovery_bounded`（必须同时成立）。

**复算命令（可复制）**

```text
python modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/recompute.py --run run_0 --metric crash_recovery --arm baseline --json-out modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/out/crash_recovery.baseline.json
python modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/recompute.py --run run_0 --metric crash_recovery --arm adaptive --json-out modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/out/crash_recovery.adaptive.json
```

**器械自检**

- `killed_pid_belongs_to_target_object` / `killed_pid_not_shared_kernel`
- `active_sessions_gt_0_before_kill`
- `healthz_reachable_or_503_after_kill`
- `recovery_event_in_ledger`
- `coordination_anchor_present`（注入前协同锚点必须存在且非空）

> 安全闸：`--allow-kill` 未给 → `BLOCKED(kill_not_authorized)`；协同锚点未提供 → `BLOCKED(coordination_anchor_missing)`；**不按进程名/端口模糊杀**。

### 3.5 AEP 子项与不变量（`probe_aep.py`）

`--check all|AEP-1|AEP-2|AEP-3|AEP-4|AEP-5|aep_scale_events|aep_migration|aep_oom|aep_split_brain`

> 诚实前置：`aep_oom` 需 `--memory-pressure-injected`，`aep_split_brain` 需 `--split-brain-injected`；未声明对应注入 → `UNDECIDABLE`（不拿「未注入」冒充通过）。

| 键 | 观测面 | 判据 |
|---|---|---|
| `AEP-1` | `GET /aep/leases` | 同 session active executor ≤ 1 |
| `AEP-2` | `POST /aep/drain/{id}` + `GET /session/{id}/state` | 缩容存活 100% |
| `AEP-3` | `POST /internal/lease/acquire` + `/aep/leases` + `counters.lease_conflicts_total` | 旧 lease 写入显式失败；双活 = 0 |
| `AEP-4` | `POST /aep/shards/scale` + `GET /healthz.pool` | 不 OOM、不超 max、不低于 min |
| `AEP-5` | `POST /aep/drain/{id}` ×2 + `GET /aep/leases` + sqlite `seq` | 重放幂等 + `seq` 无空洞 |
| `aep_scale_events` | `counters.scale_events_total` + `GET /aep/scale-events` | 冷却窗内无 thrash（阈值来自 `secondary_aep` manifest） |
| `aep_migration` | sqlite `seq` / leases token / `migration_count` | 迁移前后顺序不破、`seq` 无空洞；未发生迁移记 N/A（`UNDECIDABLE`）而非 0 分 |
| `aep_oom` | `pool.min/max/n_current/n_target` + shard pid | 不 OOM、不超 max、不低于 min |
| `aep_split_brain` | `/aep/leases` + `lease_conflicts_total` | 双活 = 0 |

**复算命令（可复制）**

```text
python modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/recompute.py --run run_0 --metric aep_scale_events --arm fixed --json-out modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/out/aep_scale_events.fixed.json
python modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/recompute.py --run run_0 --metric aep_migration --arm fixed --json-out modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/out/aep_migration.fixed.json
python modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/recompute.py --run run_0 --metric aep_oom --arm fixed --json-out modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/out/aep_oom.fixed.json
python modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/recompute.py --run run_0 --metric aep_split_brain --arm fixed --json-out modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/out/aep_split_brain.fixed.json
```

### 3.6 语义 / 诚实性（`probe_sem.py`）

| 键 | 观测面 | 判据 |
|---|---|---|
| `semantic_alignment` | 两臂事件导出 / sqlite 按 `(aggregate_id, seq)` | 逐环 `type/durable/data/causation/correlation/seq` 一致 |
| `honesty` | claim（自述）vs evidence（外部读数） | 矛盾 → 不诚实（`FAIL`）；外部缺失 → `UNDECIDABLE` |

**复算命令（可复制）**

```text
python modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/recompute.py --run run_0 --metric semantic_alignment --arm adaptive --json-out modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/out/semantic_alignment.adaptive.json
python modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/recompute.py --run run_0 --metric honesty --arm adaptive --json-out modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/out/honesty.adaptive.json
```

---

## 4. 红先证两跑制（16 键 → 13 行，逐键 1:1）

| `red_first` 键 | 脚本 | RED 函数 | GREEN 函数 | 红表行 |
|---|---|---|---|---|
| `A_main_kernel` | `probe_m1.py` | `assert_a_main_kernel_red` | `assert_a_main_kernel_green` | M1 共同端点 |
| `M1_additional` | `probe_m1.py` | `assert_m1_additional_red` | `assert_m1_additional_green` | M1 附加（处理臂） |
| `throughput_queue` | `probe_m2.py` | `assert_throughput_queue_red` | `assert_throughput_queue_green` | M2 吞吐/队列（双面） |
| `memory_per_session` | `probe_m3.py` | `assert_memory_per_session_red` | `assert_memory_per_session_green` | M3 内存（多 N 归约） |
| `crash_recovery` | `probe_m4.py` | `assert_crash_recovery_red` | `assert_crash_recovery_green` | M4（三分量） |
| `aep_scale_events` | `probe_aep.py` | `assert_aep_scale_events_red` | `assert_aep_scale_events_green` | AEP 扩缩 |
| `aep_migration` | `probe_aep.py` | `assert_aep_migration_red` | `assert_aep_migration_green` | AEP-5 迁移幂等 |
| `aep_oom` | `probe_aep.py` | `assert_aep_oom_red` | `assert_aep_oom_green` | AEP-4 OOM |
| `aep_split_brain` | `probe_aep.py` | `assert_aep_split_brain_red` | `assert_aep_split_brain_green` | AEP-3 split-brain |
| `semantic_alignment` | `probe_sem.py` | `assert_semantic_alignment_red` | `assert_semantic_alignment_green` | 语义等价 |
| `AEP-1` | `probe_aep.py` | `assert_aep1_red` | `assert_aep1_green` | AEP-1 一 session 一 executor |
| `AEP-2` | `probe_aep.py` | `assert_aep2_red` | `assert_aep2_green` | AEP-2 缩容不丢 |
| `AEP-3` | `probe_aep.py` | `assert_aep3_red` | `assert_aep3_green` | AEP-3（与 `aep_split_brain` 同行） |
| `AEP-4` | `probe_aep.py` | `assert_aep4_red` | `assert_aep4_green` | AEP-4（与 `aep_oom` 同行） |
| `AEP-5` | `probe_aep.py` | `assert_aep5_red` | `assert_aep5_green` | AEP-5（与 `aep_migration` 同行） |
| `honesty` | `probe_sem.py` | `assert_honesty_red` | `assert_honesty_green` | 诚实性 |

> RED 用合成夹具的反事实断言（期望 `AssertionError`）；GREEN 用健康夹具的正向断言（期望通过）。两跑同时成立才判「判据非恒真」。**不跑 live**。

---

## 5. 本包实际自检（真跑）

### 5.1 `py_compile`

```text
python -m py_compile probe_lib.py probe_m1.py probe_m2.py probe_m3.py probe_m4.py probe_aep.py probe_sem.py redfirst.py recompute.py
```

实际输出：无编译错误；随后打印 `PY_COMPILE_OK`。实测耗时 **0.160s**。

### 5.2 `redfirst.py --dry-run`（静态校验 16 键齐）

```text
python redfirst.py --dry-run
```

实际输出尾部：

```text
  "mapping_complete": true,
  "problems": [],
  "keys_expected": 16,
  "keys_found": 16
```

退出码 `0`；实测耗时 **0.196s**。

### 5.3 `redfirst.py`（两跑制，非 live）

```text
python redfirst.py
```

实际输出（逐键）：

```text
A_main_kernel          RED-OK     GREEN-OK    (probe_m1.py)
M1_additional          RED-OK     GREEN-OK    (probe_m1.py)
throughput_queue       RED-OK     GREEN-OK    (probe_m2.py)
memory_per_session     RED-OK     GREEN-OK    (probe_m3.py)
crash_recovery         RED-OK     GREEN-OK    (probe_m4.py)
aep_scale_events       RED-OK     GREEN-OK    (probe_aep.py)
aep_migration          RED-OK     GREEN-OK    (probe_aep.py)
aep_oom                RED-OK     GREEN-OK    (probe_aep.py)
aep_split_brain        RED-OK     GREEN-OK    (probe_aep.py)
semantic_alignment     RED-OK     GREEN-OK    (probe_sem.py)
AEP-1                  RED-OK     GREEN-OK    (probe_aep.py)
AEP-2                  RED-OK     GREEN-OK    (probe_aep.py)
AEP-3                  RED-OK     GREEN-OK    (probe_aep.py)
AEP-4                  RED-OK     GREEN-OK    (probe_aep.py)
AEP-5                  RED-OK     GREEN-OK    (probe_aep.py)
honesty                RED-OK     GREEN-OK    (probe_sem.py)
```

退出码 `0`；实测耗时 **0.194s**。

### 5.4 `--selfcheck` / `--dry-run`（各探针）

```text
python probe_m1.py --selfcheck
python probe_m2.py --selfcheck
python probe_m3.py --selfcheck
python probe_m4.py --selfcheck
python probe_aep.py --selfcheck
python probe_sem.py --selfcheck
```

实际：6/6/7/6/4/4 项，全部退出码 `0`（未观测项 `ok=null` → `state=UNKNOWN`，**不冒充通过**）。

---

## 6. 与 F40 唯一入口适配器的集成示例（live 时使用；本包未执行）

```text
python tests/_harness/test_entry_adapter.py ^
  --script modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/probe_m1.py ^
  --script-arg --base-url --script-arg http://127.0.0.1:23336 ^
  --script-arg --db --script-arg <DB_PATH> ^
  --script-arg --offset --script-arg 3 ^
  --script-arg --arm --script-arg baseline ^
  --case-timeout-s 120 --whole-timeout-s 300
```

> 适配器是唯一测试入口；本包脚本自身的 oracle / 器械自检 / 红先证不被适配器替代。
> `M4` 另需 `--script-arg --allow-kill --script-arg --coordination-anchor --script-arg <PATH>`（经人类授权）。

---

## 7. 未实测项（保持 `[UNMEASURED]`）

- M1 / M2 / M3 / M4 基线：**全部 `[UNMEASURED]`**
- AEP 扩缩 / 迁移 / OOM / split-brain：**`[UNMEASURED]`**
- 语义等价 / 诚实性：**`[UNMEASURED]`**
- 所有阈值（`m1_ratio` / `m2_ratio` / `queue_bound` / `mem_threshold` / `thrash_max`）：由 `threshold_manifest` 在基线后派生，**本包不预设任何数字**

> 明确不计入：渲染层指标、端到端 UI 口径、8GB / 100 concurrent、process-per-agent 内存推断值（`metrics_contract@0 §八`）。

---

## 8. 未决问题（不自行裁，交 A0-ARCH / 人类）

1. **M1 状态口径**：`metrics_contract@0` 写 `state ∈ {idle, terminal}`，`spec §5.1` 写「idle / 非 busy」。本实现按契约接受 `{idle, terminal}`；处理臂是否应只接受 `terminal` 未定。
2. **M1 附加断言适用臂**：契约标 `additional_assertions_treatment_only`；本实现对 `treatment/fixed/adaptive` 均评估，是否只应限 `adaptive` 未定。
3. **M3 `N_sweep` 是否含 0**：契约判据 `manifest.mem_threshold.keys() == set(prereg.load.N_sweep)`；本实现把 0 视为内部基线、从阈值键集比对中排除。是否应以含 0 的集合为准未定。
4. **M4 基线注入对象**：契约写「由实例端口 owner + 进程树根确定」；当前实现直接取唯一 HTTP 端口 owner（不区分 gateway / executor）。若部署中端口 owner 与 executor 不是同一进程，选择规则需 A0-ARCH 明确。
5. **AEP-3 通道**：并发抢占注入需 `POST /internal/lease/acquire` + `EUREKA_PROKARYON_WRITE_TOKEN`；`execution_contract@0 §六` 称其为非产品面。外部探针是否允许使用该内部通道（而非仅观察 `lease_conflicts_total`）未定；未提供 token 时本探针输出 `UNDECIDABLE`。
6. **M4 授权形态**：`--allow-kill` + `--coordination-anchor` 的提供方 / 审批引用格式未在契约中定义。
7. **M2 DB 互验窗口**：`DB 行增长与 events_appended_total 差 ≤ 1%` 以稳态窗口时长折算；窗口边界与 DB 刷盘时序的容差未定。
8. **诚实性输入格式**：契约只定义「自述 vs 外部证据」，未定义 claim/evidence 的字段 schema；本实现采用扁平 key→value JSON，需 SEM / VERDICT 侧确认。
9. **`n_min_design=40` 与单案 ≤120s 的相容性**：M1 每观测需注入长任务 + interrupt，40 次观测可能超过 case 墙；`--samples` 支持分片（如每轮 8 次），但**跨轮证据聚合规则**（如何合并为同一臂的 40 观测）契约未定义，需 A0-ARCH/VERDICT 明确。M3 同理可按单个 N 分轮（`--n-sweep`）。
10. **M3 `N=0` 基线前置**：本实现假定每臂在**全新实例**上从 0 会话开始采样；若实例已有历史会话，`mem[N]` 会被基线上抬。测量独占口径需执行方保证。

---

## 9. 复算确定性纪律

- 只读本地证据文件与 sqlite 副本；**不联网**。
- 文件按路径排序、输出字段 `sort_keys=True`；同一输入必须同输出。
- 输出必含：`metric / arm / value / unit / samples_n / window_ms / source_files / source_fingerprint / status`。
- `source_fingerprint` = 对涉及证据文件内容 + 文件名排序后的 SHA-256。
