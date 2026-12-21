# GL-C / BLK-9 重跑叶（Leaf-R）报告

- 日期：2026-11-16
- 角色：叶（Leaf-R）；**只做当前代码重跑与取证**，不判产品 PASS/FAIL、不宣称闭合、不改产品 / tests / scenarios / public / 锚点。
- 入口：F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`；重活持锁 `heavy_case_lock.py run`。
- 召回：已加载 `G0-zero-mask-meta-discipline-ritual`（叶档），结论外置（本报告 + 原始证据）。

## 1. 当前指纹（前后一致）

模块根：`D:\eureka_agent\modules\模块14_崔判官系统`（实际目录名在控制台为 GBK 显示，路径按模块14 前缀解析）。

| 文件 | sha256 | mtime | size |
|---|---|---|---|
| `cui/core/runtime.py` | `3cc29712bce38df9efdaa7c4e20ec967e8e04bca5498bcdd6972deecf7a8af07` | 2026-11-16T16:58:52.501046 | 109910 |
| `cui/compat.py` | `80efc429a6cf0d4ef8f49c86d32512ac0bd8a8584b7dcb6788694fcfc43eb6a0` | 2026-11-16T16:59:52.784102 | 25367 |

- 预期 `runtime 3CC29712…` / `compat 80EFC429…` —— **匹配**。
- 重跑后再次采集：runtime / compat 的 sha256 与 mtime **逐字一致**（前后无变化）。
- 证据：`rerun/fingerprint_before.json`、`rerun/fingerprint_after.json`。

## 2. B-HOM 三态（当前代码，1e4；单次 adapter 调用 4 case）

命令（摘要）：`heavy_case_lock.py run --owner GL-C-BLK9-RERUN --timeout 300 --acquire-timeout 300 -- python test_entry_adapter.py --script <LEAF_W_SMOKE.py> --script-arg {homura_down|pending|allowed|reg_f38} --case-id <同名> --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref GL_C_BLK9 --evidence-dir rerun/evidence_f40 --cwd D:\eureka_agent`

| case | 状态 | wall(s) | 实测关键点 |
|---|---|---|---|
| `homura_down` | PASS | 1.062 | gate=`PENDING_ARBITRATION / homura_not_fresh / closure_relevant=true`；checkpoint `CUI-E-403`，`details.state=PENDING_ARBITRATION`；`.anchors` 前/后 `{exists:false,count:0}`；红先证两条均抛 `AssertionError` |
| `pending` | PASS | 0.544 | gate=`REJECTED / pending_candidates / pending_count=1 / closure_relevant=true`；checkpoint `CUI-E-403`；provider 抛错 → fail-closed `REJECTED / pending_unavailable`；pending 深拷贝前后逐字相等；`.anchors` 零写 |
| `allowed` | PASS | 0.546 | gate=`ALLOWED / ok / closure_relevant=false`；checkpoint `published`（seq≥1）；`on_homura_stop` 后 `PENDING_ARBITRATION` 阻断，`resume` 后恢复 ALLOWED 并再次出版 |
| `reg_f38` | PASS | 20.453 | 见 §3 |

- 三态实测 = **PENDING_ARBITRATION / REJECTED / ALLOWED 全部按预期**；`.anchors` 两组触发器均零写；pending 记录未被改动。
- 明细：`rerun/artifacts/LEAF_W_SMOKE_RESULT_{homura_down,pending,allowed}.json`（含 checks / red / anchors / pending 逐字）。

## 3. f38 结果（含 `test_a_rto`）

### 3.1 主跑（同一轮 reg_f38）

- rc=0，`103 passed, 37 subtests passed in 18.43s`（脚本内 `duration_s=20.056`，adapter wall=20.453）。
- **`test_a_rto` 本轮 PASS**（无 FAIL）。
- 本轮 `rto.json`（18:18:19 读取，随后被独立交叉跑覆盖）：`pass=true`；`single n=24 p50=0.1235ms p95=0.1763ms min=0.1120 max=0.2097`；`full n=20 p50=463.7244ms p95=527.0118ms min=384.0497 max=554.1817`（阈值 full p50≤500ms）。
- 证据：`rerun/artifacts/LEAF_W_SMOKE_RESULT_reg_f38.json`。

### 3.2 独立交叉（可选，`independent_wiring.py reg_f38`）

- rc=0，`103 passed, 37 subtests passed in 17.07s`；解析 `passed=103 / failed=None / subtests=37`；`rto_flake_D_T4=false`。
- 交叉跑 `rto.json`：`pass=true`；`single p50=0.1357ms p95=0.1825ms`；`full n=20 p50=403.0221ms p95=457.6096ms min=365.1651 max=484.5766`（p50 与 max 均在 500ms 内）。
- 证据：`rerun/artifacts/independent_reg_f38_case.json`、`rerun/artifacts/rto_after_indep.json`、`rerun/evidence_indep_reg_f38/**`。

### 3.3 判定说明（不做产品结论）

- **本轮存在单一全绿批次**：主跑 103/37 + `test_a_rto` PASS；独立交叉 103/37 亦全绿。按任务口径 **f38 全绿，未触发隔离复跑分支**（未放行/未改断言、未改 tests）。
- 仍记录可复算的 **D-T4 残余风险信号**：主跑 full-section `p50=463.7ms` 距 500ms 阈值仅 ~36ms 余量，且同轮 `max=554.2ms > 500ms`（仅 p50 为阈值判据）；独立跑 p50 降至 403.0ms、max 484.6ms——与「负载/页缓存敏感」一致。历史 `LEAF_W_SMOKE_RESULT_reg_f38.json`（18:18 前一次隔离跑）曾以 `full-section RTO p50 within 500ms` 失败，佐证同一 flake 面。
- 未做隔离 ≥3 次复跑，因为本轮 f38 已全绿（任务仅在 `test_a_rto` FAIL 时要求隔离复跑）。

## 4. F40 六值与资源 / 清理

| 运行 | PASS | FAIL | BLOCKED | UNDECIDABLE | STALL | TIMEOUT | 退出码 | wall_total(s) |
|---|---|---|---|---|---|---|---|---|
| 主跑（4 case） | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 22.658 |
| 独立交叉（1 case） | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 18.901 |

- 参数：`case=120s / whole=300s / step=30s / stall=30s / parallel=1 / rss_limit=1024MB / avail_floor=6144MB / approved_overrun=true / approval_ref=GL_C_BLK9`。
- 资源：主跑各 case `adapter_rss_max≈27.4MB`，`child_rss_max` homura_down=44.4MB、reg_f38=128.1MB；`avail_min` reg_f38=6860.1MB；全程无资源断言触发。
- **`orphans=[]`**（全部 case；`ignored_os_helpers=[]`，`kill_method=null`，自然退出）。
- 证据：`rerun/evidence_f40/summary.json` + 各 case `result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`；`rerun/evidence_indep_reg_f38/**`。

## 5. 重活锁快照

- 主跑：`heavy_case_lock.py run` → **PASS**；elapsed 23.397s，exit 0，timed_out=false；preflight `avail=7212.0MB / disk_free=43.8GB / cpu=52.8% / reasons=[]`；`avail before→after = 7212.0→7151.0MB`；disk_delta `write_bytes=63,150,080 / read_bytes=1,746,944`。
- 独立交叉：`run` → PASS；elapsed≈18.9s（heavy `elapsed_s` 见 `rerun/artifacts/heavy_case_last_run_indep.json`）。
- 运行后 `heavy_case_lock.py status` → `{"held": false}`（已释放，无残留锁）。运行前遇 `GL-B-WP04-VERIFY` 持锁，按纪律**等待获取，未绕过**。

## 6. `.anchors` / pending（harness 输出）

- `homura_down`：`.anchors` `before={exists:false,count:0}`、`after={exists:false,count:0}`（零写）。
- `pending`：`.anchors` 同上零写；pending 列表 `before==after`（逐字相等）。
- 结论仅记录事实，不判定产品。

## 7. 实际写过的路径（仅本叶写面）

- `test_reports/f37/drift/anchor-discovery/impl/wp08/p0/rerun/**`（本报告、指纹 JSON、`evidence_f40/**`、`evidence_indep_reg_f38/**`、`artifacts/**`）。
- 调用既有 harness 产生的自身产物（任务允许，未修改）：`wire/LEAF_W_SMOKE_RESULT_{homura_down,pending,allowed,reg_f38}.json`、`verify2/_case_results/reg_f38.json`、模块14 `evidence/cui_anti_disaster/rto.json`（测试自写）、`_harness/heavy_case_last_run.json`。
- **未改**产品代码 / `tests/**` / `scenarios/**` / `public/**` / `.trae/**` / `.anchors/**` / `.eureka/**` / cherry / 根锚点；未改既有 harness（只调用）。

## 8. 残差

| ID | 项 | 说明 |
|---|---|---|
| R-RTO | `test_a_rto` full-section p50 余量薄（463.7/500，max 554） | 本轮全绿；D-T4 负载/页缓存敏感面仍在，未隔离 3 连跑验证 |
| R-PRIMARY-RTO | 主跑 rto.json 被独立交叉覆盖 | 主跑数值已在 §3.1 逐字记录；现盘 `rto_after_indep.json` 属独立交叉跑 |
| R-1E6 | 仅 1e4 | 未跑 1e6 / dev / live |

不判产品 PASS/FAIL。
