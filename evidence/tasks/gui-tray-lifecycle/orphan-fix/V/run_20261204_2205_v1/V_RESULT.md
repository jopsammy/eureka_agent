# Leaf V 验收报告 — AEP shard 孤儿泄露根治（独立复核 + 红队 live）

> 角色：Leaf V（验收叶，独立验证主体，不采信 Leaf A/B 自述数字）。
> run_id: `run_20261204_2205_v1`；日期：2026-12-04。
> 边界声明：本报告是**红队脚本化 live 验证**，**不是**登记过的 MDLT recipe 正式证据
> （`recipes.yaml` 无 orphan/shard/sweep 相关 recipe/manifest），**不得冒充 MDLT 正式 PASS**。
> 未越级宣称 f48 全局闭合。

## 0. 环境纪律核对
- 外部共享核 pid **13200**（端口 23336）/ 其 shard pid **17812**：运行前、V2 后、V3 后、
  最终四次快照**均存活**，未被触碰（未停止/重启/占用 23336）。
- 资源门：运行前 avail ≈ 17470MB ≥ 6144MB。所有等待均带 deadline；单案/整轮在时限内。
- 隔离：自起 server 用空闲端口 **10685** + 临时 DB（本 run 目录 `truth.db`），**不碰共享 DB**。
- 清理：只按自己记录的 PID 精确 `taskkill /PID /F`；**未按名/端口模糊杀**。
  收尾后自起进程全部死亡、机器级死父孤儿 shard 计数 = 0。

## 1. V1 — 通道 A 独立重跑（亲眼所见真数）
| 命令 | passed | failed | skipped | 耗时 |
|---|---|---|---|---|
| `pytest modules\模块i_EurekaProkaryon\aep\test_job_object.py -q` | **6** | 0 | 0 | 7.15s |
| `pytest test_reports\...\A\test_sweep_dead_parent_shards.py -q` | **5** | 0 | 0 | 14.69s |
| `pytest aep\test_pool_concurrent_spawn.py aep\test_capacity.py aep\test_autoscaler.py -q` | **24** | 0 | 0 | 5.63s |

结论：**PASS**（三命令 exit 0，无 failed/skipped）。原始输出：`v1_*.txt`。

## 2. V2 — 红队 live：真实核 + 真实 shard + 强杀父 → 子随死
- server pid：**28680**（真实 `session/server.py --port 10685 --db <run>/truth.db`）。
- healthz：`state=ready`，`pool.shards` 数 = **7**。
- shard pids（healthz `pool.shards[].pid` 与 psutil `ppid==server.pid` 双通道一致）：
  **15184, 32200, 14044, 22304, 23556, 7724, 32404**（7 个，强杀前全部 alive）。
- 强杀父：`taskkill /PID 28680 /F`（**不带 /T**）→ parent killed=True。
- 强杀后（≤15s 有界轮询）：**7 个 shard 全部不再存活**（all_dead=True）。
- 反事实臂（证明器械能红）：无 job 的父 python spawn `sleep(120)` 子；强杀父（非 /T）→
  **子仍存活**（parent=24204 killed=True, child=19192 alive_after=True）。
- 结论：**PASS**（"强杀父→shard 随死"真实成立；反事实臂证明这不是 taskkill /T 的假象）。

## 3. V3 — 红队 live：死父 shard → `start_dev --stop` sweep；活 shard 不动
- offset=997（无 state → not_running 路径仍 sweep），`python start_dev.py --stop --json` rc=0，5.39s。
- 死父臂：父 34180 被 /F（非 /T）强杀 → 子 **25808** 成孤儿（sweep 前 alive=True）。
- 活父臂：父 16764 存活，子 **28948** alive（sweep 前 alive=True）。
- payload：`status=not_running`，`swept_orphan_shards=[{pid:25808, ppid:34180, reason:parent_missing}]`。
- sweep 后：死父子 25808 **死亡**；活父 16764 与活父子 28948 **均存活**。
- 外部 13200/17812 sweep 前后均存活。
- 结论：**PASS**（死父清 / 活父不动 / 外部不触碰）。

## 4. 四值判定汇总
| 项 | 判定 | 依据 |
|---|---|---|
| V1 通道 A 独立重跑 | **PASS** | 6+5+24 passed, 0 failed, 0 skipped |
| V2 B 端到端（强杀父→shard 随死） | **PASS** | 7/7 shard 随死 + 反事实臂子存活 |
| V3 A 端到端（死父清/活父不动） | **PASS** | 25808 清、28948 存活、payload 命中 |
| 外部 13200/17812 未触碰 | **PASS** | 四次快照均存活 |

## 5. 红先证纪律
- V2 反事实臂（无 job 子存活）证明「child 应死」判据**能红**（无 job 时 child_died=False）。
- V3 活父臂（活父 shard 必须保留）证明「死父才清」判据**能区分**：naive cmdline-only 会误杀活父
  （A 叶 `test_counterfactual_naive_kill_all_has_teeth` 已证），真实实现保留活父。

## 6. 结论
- **B 真正消除"强杀父→shard 随死"**：真实核 + 7 真实 shard，强杀父（非 /T）后全部随死；
  反事实臂确认机制来源是 Job Object 而非 taskkill 连带。**PASS**。
- **A 真正"死父清/活父不动"**：真实 `--stop --json` sweep 精确命中死父孤儿（reason=parent_missing），
  活父 shard 保留，外部活 shard 未触碰。**PASS**。
- 未发现回归/反例；V1 回归 24 passed 未破。

## 7. 残余 / 风险（如实）
- **平台**：Job Object 为 Windows-only；非 Windows 为 no-op（进程组/atexit 兜底），本报告未覆盖非 Windows。
- **job 嵌套**：核若已在祖先 job 内，依赖 Windows 8+ 嵌套 job 或 BREAKAWAY_OK 降级；本环境验证通过，
  但旧系统 / 祖先 job 禁 breakaway 的 assign 失败路径仅由单测覆盖（降级计数、spawn 不破）。
- **外部 churn**：sweep 为机器级扫描，仅动死父；若运行期外部栈剧烈 churn 可能影响观测时点，本 run 无此干扰。
- **MDLT recipe 缺失**：无注册 recipe/manifest，本报告不构成 MDLT 正式证据；若需正式 MDLT，须先登记 recipe。
- **PID 复用**：sweep 用 create_time 校验防误杀；极短窗口内的 PID 复用理论上仍属边界，本次未触发。

## 8. 证据清单（本 run 目录）
`v1_test_job_object.txt` / `v1_test_sweep_A.txt` / `v1_regression.txt` /
`v2_driver.py` / `v2_summary.json` / `v2_console.log` / `server_stdout.log` / `server_stderr.log` /
`v3_driver.py` / `v3_summary.json` / `v3_console.log` / `v3_stop_stdout.txt` / `v3_stop_stderr.txt` /
`external_before.txt` / `external_after.txt` / `truth.db*` / `logs/kernel.log`。
