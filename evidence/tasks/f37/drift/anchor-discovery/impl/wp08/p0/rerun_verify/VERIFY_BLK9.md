# GL-C / BLK-9 独立核验叶（Leaf-V）报告

- 日期：2026-11-16
- 角色：叶（Leaf-V）——**不采信重跑叶自述**，自写/自跑独立 harness 复核 BLK-9；**不判产品 PASS/FAIL、不宣称闭合**。
- 召回：已加载 `G0-zero-mask-meta-discipline-ritual`（叶档）；结论外置（本报告 + `independent_result.json` + 原始证据）。
- 入口：F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`；重活持锁 `heavy_case_lock.py run --owner GL-C-BLK9-VERIFY`。

## 0. 结论先行（仅「可复现/一致/是否单一全绿/UNDECIDABLE」）

- **可复现 / 一致**：三态（PENDING_ARBITRATION / REJECTED / ALLOWED）、指纹、f38 数字与重跑叶逐项一致，**无实质性矛盾**。
- **f38 = 单一全绿批次**：一次 pytest 调用 `103 passed / 37 subtests passed`，rc=0，`test_a_rto` PASS（无 FAIL）。
- **无 UNDECIDABLE**：本叶结论均在观测动作确证的前提下成立。
- 记录 **D-T4 残余风险信号**（RTO full-section p50 余量薄 + max 偶超 500），但本轮全绿、未触发隔离 ≥3 复跑分支。
- **不判产品 PASS/FAIL。**

## 1. 指纹（自己算，运行前后各一次）

| 文件 | sha256 | size | mtime |
|---|---|---|---|
| `cui/core/runtime.py` | `3cc29712bce38df9efdaa7c4e20ec967e8e04bca5498bcdd6972deecf7a8af07` | 109910 | 2026-11-16T16:58:52.501046 |
| `cui/compat.py` | `80efc429a6cf0d4ef8f49c86d32512ac0bd8a8584b7dcb6788694fcfc43eb6a0` | 25367 | 2026-11-16T16:59:52.784102 |

- 预期 `runtime 3CC29712…` / `compat 80EFC429…` → **匹配**，且与重跑叶报告逐字一致。
- **重跑后再次采集 sha256 + mtime 逐字不变**（前后无变化）。
- 证据：`rerun_verify/fingerprint_verify.json`。

## 2. B-HOM 三态（自己跑，1e4）

命令（摘要，经重活锁）：`heavy_case_lock.py run --owner GL-C-BLK9-VERIFY --timeout 300 -- python test_entry_adapter.py --script <independent_wiring.py> --script-arg {homura_down|pending|allowed|reg_f38} --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref GL_C_BLK9_VERIFY --evidence-dir rerun_verify/evidence_f40 --cwd D:\eureka_agent`。

| case | adapter 状态 | wall(s) | 实测关键点（本叶独立） |
|---|---|---|---|
| `homura_down` | PASS | 1.064 | gate=`PENDING_ARBITRATION / homura_not_fresh / closure_relevant=true`；checkpoint `CUI-E-403` `details.state=PENDING_ARBITRATION`；`.anchors` 前/后 `{exists:false,count:0}` 零写；红先证 2/2 抛 `AssertionError`；corpus=10000 |
| `pending` | PASS | 1.063 | gate=`REJECTED / pending_candidates / pending_count=1 / closure_relevant=true`；checkpoint `CUI-E-403`；provider 抛错 → fail-closed `REJECTED / pending_unavailable`；pending deepcopy 前后逐字相等；`.anchors` 零写；红先证 1/1 |
| `allowed` | PASS | 1.063 | gate=`ALLOWED / ok / closure_relevant=false`；checkpoint `published seq=1`；`on_homura_stop` 后 → `PENDING_ARBITRATION`；`resume` 后恢复 ALLOWED 且 `seq=2` |
| `reg_f38` | PASS | 21.52 | 见 §3 |

- 断言全部满足：Homura down→`PENDING_ARBITRATION`+`CUI-E-403`；pending→`REJECTED/pending_count>=1`；allowed→成功；`.anchors` 零写、pending 不变。
- 明细：`evidence_f40/<case>/result.json` + `verify2/_case_results/{homura_down,pending,allowed}.json`。

## 3. f38（自己跑）与 RTO

### 3.1 单一全绿批次

- **一次 pytest 调用（4 文件定向）**：rc=0，`103 passed, 37 subtests passed in 19.28s`（harness `duration_s=21.11`，adapter wall=21.52）。
- **`test_a_rto` 本轮 PASS**（无 FAIL）；`rto_flake_D_T4=false` → **单一全绿批次成立**。
- 证据：`evidence_f40/reg_f38/result.json`、`verify2/_case_results/reg_f38.json`。

### 3.2 本轮 `rto.json`（本叶运行生成，10:24:18Z；阈值 full p50≤500ms）

| 段 | n | p50(ms) | p95(ms) | min(ms) | max(ms) | pass |
|---|---:|---:|---:|---:|---:|---|
| full-section | 20 | **456.8222** | 538.809 | 392.0584 | **575.0004** | true |
| single-path | 24 | 0.1122 | 0.1311 | 0.1004 | 0.1348 | true |

- full-section p50=456.8ms < 500ms（余 ~43.2ms）；max=575ms > 500ms（**阈值仅判 p50**）。
- 快照：`rerun_verify/rto_verify.json`。

## 4. 与重跑叶交叉比对（逐项，不挑选）

| 项 | 重跑叶（只读） | 本叶独立 | 结论 |
|---|---|---|---|
| 指纹 | runtime 3cc29712 / compat 80efc429 | 同左（前后不变） | 一致 |
| homura_down | PENDING_ARBITRATION / homura_not_fresh / CUI-E-403 / .anchors 零写 | 同左 | 一致 |
| pending | REJECTED / pending_candidates / pending_count=1 / fail-closed / pending 不变 | 同左 | 一致 |
| allowed | ALLOWED/ok；seq=1→stop 阻断→resume seq=2 | 同左 | 一致 |
| f38 | 主跑 103/37 rc0；独立 103/37 | 本叶 103/37 rc0 | 一致（跨 3 次跑全绿） |
| F40 六值 | 主跑 4 PASS / 独立 1 PASS | 定版 4 PASS（首次 1 PASS+3 BLOCKED 环境，复跑全 PASS） | 一致（差异仅环境资源瞬降） |
| RTO full p50/max | 主跑 463.7/554.2；独立 403.0/484.6 | 456.8/575.0 | 均 p50<500；max 偶超 500（D-T4 面） |

- **矛盾处：无实质性矛盾。** 唯一差异是本叶首次批次因 `avail<6144MB` 触发 3 个 `BLOCKED(resource_avail_low)`，avail 回升后复跑全 PASS；属环境（D-T3 类）而非产品红绿。

## 5. D-T 反检查

- **D-T4（RTO 薄余量）**：full-section p50=456.8/500（余 43.2ms），且 max 575>500；跨 3 次跑 p50 均 <500、max 波动（484.6 / 554.2 / 575.0）→ 与「负载/页缓存敏感」一致。本轮 f38 全绿，按任务口径**未触发**隔离 ≥3 复跑；**记 D-T4 风险信号**，不改 tests、不放宽。
- **`rto.json` 覆盖**：单写文件；磁盘当前值 = 本叶运行。重跑叶主跑的精确 rto 仅存于其报告文本（未另存 JSON）→ 沿用其 `R-PRIMARY-RTO` 残余。
- **重活锁等待**：本轮 `heavy_case_lock status` 前后均 `held:false`，preflight 仅见本叶 owner 锁，**未见 `GL-B-WP04-VERIFY` 持锁、无外部等待**，未影响计时。
- **规模**：**1e4 only**（N=10000）；未跑 1e6 / dev / live。

## 6. F40 六值与证据

| 运行 | PASS | FAIL | BLOCKED | UNDECIDABLE | STALL | TIMEOUT | exit | wall_total(s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 定版（4 case） | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 24.771 |
| 首次尝试（存档） | 1 | 0 | 3 | 0 | 0 | 0 | 2 | 2.158 |

- 首次尝试存档：`evidence_f40_attempt1_blocked/`（`BLOCKED(resource_avail_low)`，heavy preflight avail 6586.8→6131.6MB；avail 回升至 7655MB 后复跑全 PASS）。
- 定版证据：`evidence_f40/`，每 case **9 文件齐**（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans），`orphans=[]`、`ignored_os_helpers=[]`、`kill_method=null`（自然退出）。
- 参数：`case=120 / whole=300 / step=30 / stall=30 / parallel=1 / rss=1024MB / avail_floor=6144MB / approved_overrun=true / approval_ref=GL_C_BLK9_VERIFY / no_window=true`。
- 资源：reg_f38 child_rss_max=128.3MB、avail_min=7005.3MB；全程无资源断言触发。

## 7. 残差

| ID | 项 | 说明 |
|---|---|---|
| V-RTO-DT4 | full-section RTO p50 余量薄 + max 偶超 500 | 本轮全绿；D-T4 负载/页缓存敏感面仍在 |
| V-PRIMARY-RTO | `rto.json` 单写被后跑覆盖 | 当前盘为本叶数值；重跑叶主跑仅报告文本 |
| V-ENV-AVAIL | 首次批次 3 BLOCKED(resource_avail_low) | 环境瞬降，复跑全 PASS，证据留档 |
| V-1E6 | 仅 1e4 | 未跑 1e6/dev/live |

## 8. 实际写过的路径（仅本叶写面）

- `test_reports/f37/drift/anchor-discovery/impl/wp08/p0/rerun_verify/VERIFY_BLK9.md`（本报告）
- `.../rerun_verify/independent_result.json`、`fingerprint_verify.json`、`rto_verify.json`
- `.../rerun_verify/evidence_f40/**`、`.../rerun_verify/evidence_f40_attempt1_blocked/**`
- 调用既有 harness 产生的自身产物（只调用、未改 harness）：`verify2/_case_results/{homura_down,pending,allowed,reg_f38}.json`、模块14 `evidence/cui_anti_disaster/rto.json`（测试自写）、`_harness/heavy_case_last_run.json`（锁 run 自写）。
- **未改**产品代码 / `tests/**` / `scenarios/**` / `public/**` / `.trae/**` / `.anchors/**` / `.eureka/**` / cherry / 根锚点；未改既有 harness。

不判产品 PASS/FAIL。
