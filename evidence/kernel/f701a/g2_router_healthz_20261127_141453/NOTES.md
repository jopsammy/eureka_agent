# G2=B · router `/healthz` 租约计数聚合 · 证据索引

> 采集日：2026-11-27。唯一正式入口：`test_reports/_harness/test_entry_adapter.py`。
> 被测模块：`modules/模块i_EurekaProkaryon`。实例：本地 pytest 进程 + 隔离真进程 shard
> （非共享核/桥；未触碰 23336）。

## 一、结论

| 运行 | 目录 | 结论 | exit | wall(s) | avail_min(MB) | child_rss_max(MB) |
|---|---|---|---|---|---|---|
| RED（旧实现） | `red_c/g2_red_aggregate` | FAIL（符合预期 RED） | 1 | 7.313 | 11725.2 | 72.4 |
| GREEN（新实现 + 故障注入） | `green/g2_green_new` | PASS（5/5） | 0 | 6.320 | 10801.7 | 133.4 |
| 回归 session 两文件 | `green/g2_regress_session` | PASS | 0 | 4.777 | 10965.2 | 151.6 |
| 回归 aep 三文件 | `green/g2_regress_aep` | PASS（37） | 0 | 16.869 | 10912.3 | 190.8 |
| 回归 healthz 接触面 | `green_extra/g2_regress_healthz_surface` | PASS（88） | 0 | 13.688 | 10878.5 | 140.6 |
| 回归契约/兼容（闸门回钉后） | `contract_regress/gate_regress_contract` | PASS（30） | 0 | 7.411 | — | — |
| 闸门 RED（回退假契约） | `contract_gate/gate_red_rollback` | PASS（检出） | 0 | 2.646 | — | — |
| 闸门 GREEN（真实契约） | `contract_gate/gate_green_real` | PASS | 0 | 2.646 | — | — |

- 回归合计：**170 PASS**（新 5 + 目标 10 + aep 37 + healthz 接触面 88 + 契约/兼容 30），0 FAIL。
- 闸门回钉：`test_r15_run_contract.py` 由 5 增至 7（+RED/GREEN），契约/兼容子集 28 → 30。

- RED 原文：`red_c/g2_red_aggregate/stdout.log` —— 旧实现 `healthz.lease` 为 `None`，
  `AssertionError: healthz 缺 lease 聚合块`。
- `red_a` / `red_b` 为早期采集器 `sys.path` 配置失败（`ModuleNotFoundError` / pytest
  usage error），保留以追溯；**不是产品红**，不计入 RED 判据。

## 二、故障注入结果（`green/g2_green_new`，5 用例全 PASS）

1. `test_lease_aggregate_sums_multiple_shards`：两 shard 计数 (2,1,0)+(3,4,1)
   → 聚合 (5,5,1)，`status=ok`，`shards={ok:2,total:2}`。
2. `test_lease_aggregate_all_unreachable_is_null_not_zero`：全部不可达
   → `status=unavailable`，三项求和均为 `null`（**不假 0**）。
3. `test_lease_aggregate_partial_when_one_shard_down`：单 shard 不可达
   → `status=partial`，`shards.ok=1/total=2`，失败 shard 带 `error`。
4. `test_slow_shard_does_not_block_healthz_request`：慢 shard sleep 1.0s、
   单 shard 超时 200ms → 聚合降级 `partial`；连续 20 次 `/healthz` 请求
   `max < 0.2s`（缓存只读，不阻塞请求路径）。
5. `test_real_shards_aggregate_matches_each_shard_and_degrades_on_kill`：真实 2 进程
   shard，聚合值逐键等于各 shard 自身 `/healthz.counters` 之和；kill 本实例
   `shard-1` 后 → `status=partial`、`shards.ok=1`、单次 `/healthz` wall < 1s。

## 三、文件与指纹

- `SHA256SUMS.txt`：代码、契约、变更档、各 run 的 `result.json` / `stdout.log` /
  `resources.json` 的 sha256。
- 每个 adapter case 目录含标准证据：`result.json` / `time_wall.json` /
  `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` /
  `resources.json` / `orphans.json`。

## 四、边界声明

- 未改 `public/**`、`.opencode/**`、`.eureka/**`、`.trae/rules/**`、其他 modules。
- 未重启/杀共享核桥；故障注入只 kill 本测试栈自起的隔离 shard（按 `proc.kill()`，
  非按名清场）。
- 无 >5min 单轮；adapter 全部 case ≤120s / whole ≤120s。
