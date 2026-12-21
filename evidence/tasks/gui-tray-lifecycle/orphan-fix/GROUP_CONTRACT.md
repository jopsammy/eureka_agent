# AEP shard 孤儿泄露根治 — 组级契约（group lead）

> 角色：本组 = 中层（group lead）。A/B 为独立叶，V 为验收叶。组级收口由本中层整合，最终验收归上级/人类；不越级宣称 f48 全局闭合。

## 0. 根因（已确认，组级基线）
- `modules/模块i_EurekaProkaryon/aep/pool.py` `_spawn_shard_proc`（~:469）用普通 `subprocess.Popen(..., creationflags=CREATE_NO_WINDOW)` 起 `python -m aep.shard_worker`。
- 仅 `pool.shutdown()`（:1251，经 `router.py:2466` ← `http_api.py:483 app.stop()` ← `server.py:295`）优雅退出才 reap。
- 核被强杀/崩溃时（`taskkill /F` 不带 `/T`）→ Windows 子进程不随父死 → 孤儿 shard。

## 1. 组级交付物 / 消费者 / 验收
| 交付物 | owner | 消费者 | 验收 |
|---|---|---|---|
| B：核内 Job Object 绑定（`job_object.py` + `pool.py` + `server.py`） | Leaf B | 核运行时 / V 活测 | 强杀父→子随死；池复用不破；既有 pool/server 测试绿 |
| A：`start_dev.py --stop` 死父 shard 扫描（`sweep_dead_parent_aep_shards`） | Leaf A | `cmd_stop` / 运维 | 死父→清；活父→不动；`--json.swept_orphan_shards` |
| V：通道 A 回归 + 红队 live + 证据 | Leaf V | 中层/上级 | 四值归并 + run-scoped 证据 |

## 2. 共享基线（所有叶必须遵守）
- 证据根：`test_reports/gui-tray-lifecycle/orphan-fix/`；每叶用独立子目录（B→`B/`、A→`A/`、V→`V/`），run-scoped，禁跨 run 覆盖。
- 变更档（rules-6）：`.trae/documents/20261204_模块0_aep-shard孤儿泄露根治.md`（中层建立，各叶补结果）。
- 写边界：A 只写 `start_dev.py`（+ 测试文件）；B 只写 `aep/job_object.py`(新)/`aep/pool.py`/`session/server.py`（+ 测试文件）；**不写 public/、.eureka/、current-note**；不写对方文件。
- 红先证：新增判据必须先证明能红（反事实断言失败）再绿；两跑记录。
- 时间墙：单案 ≤30s（模块 conftest 已内建），单轮 ≤120s；资源门 avail≥6144MB；禁无界循环。
- 清理：只按**自己 spawn** 的 PID/PID 树精确清理；**禁按名 kill / 按端口模糊杀**。

## 3. 外部在跑栈（禁碰）
- 共享核：pid **13200**（`session/server.py --port 23336`，`Get-NetTCPConnection 23336` owner=13200）。
- 其 shard：pid **17812**（父=13200，活父）——**这是「活 shard 不应被 sweep/误杀」的天然对照**。
- 规则：不重启、不停止、不占 23336；只读观测可。

## 4. 失败回退
- B：job 创建/assign 失败 → 记录/降级（spawn 仍可用），不抛；但需 fail-closed 记录计数器。
- A：sweep 任一异常 → WARN，不影响 `_stop_instance` 结果与退出码。
- 任一叶失败 → 该叶未闭合；中层接管该闭合并重派/续接，不留悬空。

## 5. task_id 台账
| 节点 | subagent_type | actual_agent_id | 状态 |
|---|---|---|---|
| Leaf B | general | ses_dbeb119cbffe6TDp17neR3I7ey | 已完成（通道 A 6 passed + V2 端到端 PASS） |
| Leaf A | general | ses_dbeb0ee8fffePU7eggmxbQTayV | 已完成（通道 A 5 passed + V3 live PASS） |
| Leaf V | general | ses_dbea33c32ffemregvDT7aTIPao | 已完成（独立重跑 + 红队 live，全 PASS） |

## 6. 收口结论（group lead）
- **B 根因修复成立**：真实隔离核 7 shard，强杀核（非 /T）→ 7/7 随死；反事实无 job 子存活 → 判据非恒真。
- **A 安全网成立**：真实 `--stop` 清除死父孤儿（parent_missing），活父 shard 保留。
- **独立复核**：group lead 亲自复跑 `test_job_object` 6 passed、`test_sweep` 5 passed、`test_server_system_hint` 2 passed、py_compile OK；V 回归 24 passed。
- **外部栈**：13200/17812/23336 全程存活未变；终态无本组遗留孤儿。
- **边界**：Windows-only job；非 Windows no-op；无注册 MDLT recipe（V 为红队脚本化 live，非 MDLT 正式证据）。**不宣称 f48 全局闭合。**
- 证据：`A/`、`B/`、`V/run_20261204_2205_v1/`；变更档 `.trae/documents/20261204_模块0_aep-shard孤儿泄露根治.md`（status=已完成）。
