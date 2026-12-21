# f34-product-wiring · G6 最终独立验证报告（FINAL_VERDICT）

- 时间：2026-12-02 23:22（断面）
- 角色：G6 最终独立验证组（中层，≠ W1/W2/W3 实现者）；只读 + 跑测试/装置；**未改产品代码 / probe / manifest / 锚点 / current-note**
- 召回：`G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）逐节点显式加载；接手时按中层冻结基线并串行调度 A/B 通道
- 隔离：仅用 full offset **302**（vite 5475 / cdp 9635 / api 23635(+1 23636) / kernel 23638 / bridge 9072 / hsg 9081；领用前实测全 FREE）；未触共享 23336/8770/8779、人类 Cherry 23333、baseline 9333、dev-230/dev-231
- 性质：独立观察与反馈；不宣称由 G6 闭合，最终闭合归主线程/人类

---

## 0. 结论速览（四值）

| 判据 | 四值 | 一句话证据 |
|---|---|---|
| **C1** guard 常驻/心跳/监控本实例 | **PASS** | dev-302 supervisor 28892 + guard 25376（重启后 14724）；heartbeat fresh、kernelBaseUrl=23638、bridge=dev-302、window 8000/tick 1000 |
| **C2** 600s 静默命令 ~8s 终止、父根 delta=0 | **PASS** | e2e silence_ms=8285（run1 8249）；interrupted / arbitrated / cancelReason.source=arbiter；parent_delta=0 / root_delta=0 |
| **C3** 命令树清零 + orphans=[] + kill_method | **PASS（retry）** / run1=UNDECIDABLE（probe 捕获缺口） | retry gone=[7632,34636]、all_gone=true、orphans=[]、job_object tree_kill orphan_count=0；run1 `post_kill=[]`（探针时序，见 §5） |
| **C4** grant approve/deny/clamp/自填绕过 | **PASS（direct ledger）** / 治理端到端 **BLOCKED(awaiting_human)** | approve 600s 单次消费+二次 miss+自填拦截；deny clamp 300 + awaiting terminate=0 |
| **C5** 红队挂起 + 守卫 kill→watch 重启 | **PASS** | e2e 挂起仲裁（同一守卫）；guard_restart kill 25376→14724、heartbeat 恢复、核/桥 owner 不变、watch 未耗尽 |
| **C6** 通道 A 全绿 + 红先证 + 通道 B hard | **PASS** | A：514 passed / 3 skipped / 0 failed；红先证红/绿两跑齐；B：guard PASS、grant PASS、e2e PASS(retry)（run1 为探针缺口，已披露） |
| **C7** 共享单例/隔离/红线零触碰/G2 | **部分 PASS（G2 未同步）** | full 隔离 PASS；共享核 23336/桥 8770 owner 前后不变；23333/9333 全程 FREE；**current-note 无 f34-product-wiring G2 收口（主线程待做）** |

**总判断**：产品接线核心（A 生命期 / B prokaryon 适配 / C 进程树 / D grant ledger / F 端到端）已由独立 G6 经唯一入口双通道复跑验证落地；但**不可无条件宣称「全面产品接线落地」**——exemption 公共契约仍 `awaiting_human`（治理端到端 BLOCKED）、G2 未同步、probe PID 捕获需加固、共享孤儿守卫在启动窗内消失待归因。

---

## 1. 通道 A（开发侧独立复跑，直跑 pytest；不冒充 MDLT 正式证据）

全部经 `python -m pytest -q -p no:cacheprovider`，日志在 `G6_final/channelA_logs/`。

| 批次 | 文件 | 结果 | 日志 |
|---|---|---|---|
| G1 core | test_f34_prokaryon_adapter / hang_guard_logic / hang_guard_integration / eureka_guard / stream_ready_semantics / session_mapping / subagent_limits_timeouts | **135 passed, 1 skipped** | `A_G1_core_20261202_230854.log` |
| command | test_bash_process_tree / test_task_bash / test_governance_entry | **67 passed** | `A_command_20261202_231046.log` |
| governance-1 | test_time_wall_grant / test_u0_governance_exemption / test_u0_governance_consumer / test_u0_governance_submission / test_madoka_orchestrator | **130 passed** | `A_governance1_20261202_231048.log` |
| start_dev | tests/test_f34_eureka_guard_standalone / test_start_dev_guardian_ensure / test_start_dev_w3_w4 | **69 passed** | `A_startdev_20261202_231131.log` |
| governance-2 | submission_store / _robustness / _f702_lock / madoka_compiler / madoka_state / madoka_q1_semantics | **88 passed, 2 skipped** | `A_governance2_20261202_231132.log` |
| kernel | session/test_w3_session_status / test_compat_opencode | **25 passed** | `A_kernel_20261202_231206.log` |
| **合计** | 23 文件 | **514 passed / 3 skipped / 0 failed** | — |

> 通道 A 全绿。失败=0，无 ERROR，无超时；各批 ≤100s。

---

## 2. 通道 B（正式 MDLT，唯一入口 `test_entry_adapter.py --mdlt-gate hard --manifest f34_hang_guard_live.md`）

起栈：`EUREKA_SPECTRUM_OFFSET=302 EUREKA_ISOLATION=full EUREKA_F34_WINDOW_MS=8000 EUREKA_F34_TICK_MS=1000 python start_dev.py --require-f34-guard --no-cui --json` → `status=ready`（46.8s；kernel 23638 / bridge 9072 / hsg 9081；provider present）。`--status` healthy。

| 案 | adapter 证据目录 | probe 原生证据 | adapter 结果 | probe 严格四值 |
|---|---|---|---|---|
| e2e（run1） | `runs/g6_20261202_231728/adapter_e2e/` | `runs/g6_20261202_231728/e2e/` | FAIL (rc=1) | **FAIL**（仅 process_tree_cleared=false，见 §5） |
| guard_restart | `runs/g6_20261202_231728/adapter_guard/` | `runs/g6_20261202_231728/guard/` | **PASS** (rc=0) | **PASS** |
| e2e（唯一一次 retry） | `runs/g6_e2e_retry_20261202_231945/adapter_e2e/` | `runs/g6_e2e_retry_20261202_231945/e2e/` | **PASS** (rc=0) | **PASS** |
| grant（C4 直连账本） | `runs/g6_grant_20261202_232043/adapter_grant/` | `runs/g6_grant_20261202_232043/grant/` | **PASS** (rc=0) | **PASS** |

> 过程说明：首次尝试把两案合并到一次 adapter（whole=300s）被 adapter 自身 `approval_required`（>120s）拦为 BLOCKED（`runs/g6_20261202_231704/`，属过程门非产品结论）；改为每案单独 120s 墙后正常执行。adapter 仅执行时间墙/资源门/证据结构，判据语义由 probe 的四值决定。

### 2.1 e2e retry（权威 PASS）关键实测
- `silence_ms=8285`（≈8s 窗口）；`preflight=PASS`
- checks: bash_part_interrupted=true / terminal_arbitrated=true / cancel_reason_arbiter=true / parent_delta_zero=true / root_delta_zero=true / heartbeat_fresh=true / **process_tree_cleared=true**
- terminal_reason=interrupted；cancelReason.source=arbiter；terminatedBy=cherry_main_action
- pids: gone=[7632,34636]、all_gone=true、root_alive=true（kernel 正常存活）
- kill_method=job_object、tree_kill=true、orphan_count=0、pids=[7632,34636,9156]
- selfcheck.observation_occurred=true（inject_readback / kernel_needle / **pid_owner** / heartbeat_change 全 true）
- red_first_ok=true（RED 期望 AssertionError + GREEN PASS）

### 2.2 guard_restart 关键实测
- killed_pid=25376 → restarts=1 → new_pid=14724；heartbeat_recovered=true；watch_exhausted=false；exit_code=0
- kernel_owner_unchanged=true / bridge_owner_unchanged=true
- preflight=PASS

### 2.3 grant（C4 直连账本）关键实测
- approve：submitted / grant_issued=true / granted_timeout_s=600 / consumed_once=true / second_consume_none=true / executed_within_grant=true / **self_fill_blocked=true**
- deny：grant_issued=false / consume_none=true / **clamped=true clamp 300** / **awaiting_terminate_count=0**
- verdict=PASS（grant_semantics_ok）

---

## 3. 红先证核验（C6 子项）

`test_reports/f34_product_wiring/redgreen/**` 两跑齐备（RED 失败 + GREEN 通过）：

| 变更 | RED | GREEN |
|---|---|---|
| W1 prokaryon adapter | 10 failed（SourceUnavailable / TypeError / AttributeError / activity=False） | 11 passed |
| W3 SSE ready | 5 failed（assert 0>0 / TypeError） | 7 passed |
| W4 terminate requester | 2 failed（HTTP 400 TX_INVALID_SCOPE） | 19 passed |
| W5 cancelReason | 2 failed（KeyError 'reason' / 'terminal'） | 21 passed |
| 回归 | — | W5 103 passed |

> RED 类型包含 AssertionError 及真实异常（TypeError/KeyError/SourceUnavailable/HTTP 400）；live 的 `red_first.json` 使用 `false_check_not_pass`（期望 AssertionError）+ `all_true_pass` 两跑，`pair_ok=true`。红先证成立。

---

## 4. 公共契约状态（task §5）

`governance_query submission_id=f34-time-wall-exemption-20261202` → `status=awaiting_human`（contract 2.1.0→2.2.0，exemption）。
- **exemption 治理端到端 = BLOCKED(awaiting_human)**（不得假 PASS）
- **direct grant ledger 臂 = PASS**（§2.3）

---

## 5. 观察 / 残余 / 待归因（不伪填）

1. **e2e run1 的 process_tree_cleared=false 系探针捕获缺口，非仲裁失败**：`pids.json.pre_inject.root` 恒为 kernel pid（36380，设计如此），真命令树记在 `post_kill`；run1 `post_kill=[]`（`progress.txt` bash_observed `post_tree=0`），故 `gone=[]`、all_gone=false。同 run 的 `bash_kills.jsonl` 已证 job_object tree_kill、orphan_count=0、pids=[19512,26252,23036]，且结束时三 PID 全 GONE、无 `sleep(600)` 残留。retry 正常捕获（gone=[7632,34636]）。**建议**：probe 的 post-inject 进程树捕获改为短轮询（命中命令 cmdline 再定基线），避免模型多 bash 调用时的捕获时序竞态。
2. **共享孤儿 f34 守卫在启动窗内消失**：开头观察到 W1 遗留的 shared guard（supervisor 34288 / guard 21796，shared 23336 路径）；其 heartbeat 最后写入 **23:14:39**（早于我首次注入 23:17:28）。**G6 未对其发任何 kill**——唯一守卫 kill 是 dev-302 pid 25376→14724。共享核 23336(25248)/桥 8770(26840) owner 前后不变。消失原因未归因，登记为环境残余，交主线程。
3. **G2 未同步**：`current-note.md` 无 f34-product-wiring 收口段（该项归主线程）。故 C7 的 G2 子项未闭合。
4. **默认 15min 窗口未复跑**（>120s 需人类授权）：accepted residual；短窗仅证机制。
5. **E1 语义卡死不判**：accepted residual（7200s 核墙兜底）。
6. **快照口径**：`snapshots/20261202_213500_terminal` 是 21:35 断面；W3/W4/W5 后续修复（215439 / 223443 / 225256 为各自改前快照）使当前 `f34_hang_guard.py`/`start_dev.py`/`test_f34_eureka_guard_standalone.py` 哈希晚于该「终态」快照。V=0 回退以各 WP 改前快照为准；如需「终态后快照」由主线程补。
7. **probe 摘要口径**：guard 案 probe `scope=arms_only / recipe_verdict=NOT_EVALUATED:e2e_not_requested`（arms-only 正常标注，非冒充 recipe PASS）。

---

## 6. 共享 / 隔离 / 清理（C7 部分）

| 项 | 启动前 | 结束后 |
|---|---|---|
| 共享核 23336 | pid 25248 | pid 25248（未变） |
| 共享桥 8770 | pid 26840 | pid 26840（未变） |
| 人类 Cherry 23333 / baseline 9333 | FREE | FREE（全程未触） |
| 共享 8779 | FREE | FREE |
| offset 302 七口 5475/9635/23635/23636/23638/9072/9081 | 全 FREE | **全 FREE** |
| dev-302 残留 | — | 无（`start_dev --stop` rc0；killed 5164/27436/31468；guard_stops kernel/bridge/f34 rc0） |
| sleep(600) / f34-23638 残留 | — | 无 |
| avail | 15766MB | 15675MB |

`OFFSET_REGISTRY.md`：已登记 302 **IN USE**（23:14 前后）与 **RELEASED**（23:22）。

---

## 7. 证据索引

- 通道 A 日志：`test_reports/f34_product_wiring/G6_final/channelA_logs/A_*.log`
- 通道 B：
  - `G6_final/runs/g6_20261202_231728/`（e2e run1 FAIL + guard PASS）
  - `G6_final/runs/g6_e2e_retry_20261202_231945/`（e2e retry PASS）
  - `G6_final/runs/g6_grant_20261202_232043/`（grant/C4 PASS）
  - `G6_final/runs/g6_20261202_231704/`（首轮合并 adapter approval BLOCKED，过程门）
- 起/停栈：`G6_final/start_dev_302.log`、`G6_final/stop_dev_302.log`
- 运行脚本（G6 自建，仅调用 adapter）：`G6_final/run_channel_b.py`、`run_e2e_retry.py`、`run_grant.py`、`check_hashes.py`
- 红先证：`test_reports/f34_product_wiring/redgreen/**`
- 共享面惯例：`test_reports/instances/OFFSET_REGISTRY.md`

---

## 8. 最终判断（是否可宣称「产品接线落地」）

- **可宣称**：F34 会话级挂起仲裁**已在产品启动链上真实接线并以隔离 full 栈端到端验证**——守卫随 start_dev 常驻并受 supervisor 看护、真 prokaryon 核上 600s 静默命令在 ~8s 窗口被 terminate、命令树经 JobObject 清零（orphans=[]）、父/根 delta=0、heartbeat 全程新鲜；grant ledger 的 approve/deny/clamp/自填拦截语义独立验证通过；guard kill→watch 重启恢复且核/桥 owner 不变；full 隔离与红线零触碰成立；通道 A 全绿、红先证齐备。
- **不可宣称（完整闭合）**：① exemption 公共契约 `awaiting_human` → 审批式破墙治理端到端 BLOCKED；② current-note G2 未同步（主线程）；③ probe PID 捕获存在时序缺口（retry 已 PASS，建议加固）；④ 共享孤儿守卫消失待归因；⑤ 默认 15min 窗口未授权复跑。

> 一句话：**核心产品接线已验证落地（双通道 + direct grant），但「全面产品接线闭合」尚差 exemption 契约裁决、G2 同步与 probe 加固，暂不可无条件宣称。**
