# 事件组级台账（task_id ledger）

> group lead 维护。每叶 task_id 由**拉起方**（本组 lead）从 `task` 工具结果逐字捕获后立即写入。
> 状态：待启动 / 进行中 / 已闭合 / 未闭合 / 当前不可判定 / 失败。

| 波次 | 叶 | 角色 | subagent_type | task_id（逐字） | 状态 | 产物 / 第二落点 | 失败回退点 |
|---|---|---|---|---|---|---|---|
| W0 | V0 隔离基线 | 叶 | general | `ses_dbe3a4632ffedIzeFIpiutcfg8` | 已闭合 | `test_reports/instances/incident_eureka_death/baseline/RESULT.md` + `baseline.json` | — |
| W1 | K1 内核扇出 | 叶 | general | `ses_dbe2f94b0ffeoEwwomf4HXi0gQ` | 已闭合（叶级；R-1 回炉已修） | `.trae/documents/20261204_模块i_Eureka会话假死内核状态扇出修复.md` + `incident_eureka_death/k1/` | V0 基线 |
| W1 | B1 桥饥饿 | 叶 | general | `ses_dbe2f6321ffeht0ojk8bhe7p7C` | 已闭合（叶级；R-2 回炉已修） | `.trae/documents/20261204_模块0_Eureka会话假死桥接线程饥饿修复.md` + `incident_eureka_death/b1/` | 旧 bridge 行为（env 回退） |
| W1 | B7 跨实例锁 | 叶 | general | `ses_dbe2f2221ffeiZGtHScilJ7FzS` | 已闭合（叶级；R-4 v2 回炉已修） | `.trae/documents/20261204_模块0_B7跨实例锁争用修复.md` + `incident_eureka_death/b7/` | 保守方案 + 残差 |
| W1 | C1 轮询分析 | 叶 | general | `ses_dbe2ef75bffeGRFM6sfmtdVk8K` | 已闭合（只读分析） | `.trae/documents/20261204_模块0_Eureka状态轮询风暴分析.md` + `incident_eureka_death/c1/` | — |

## 记录

- 2026-12-04 ~23:59 断面：group lead 完成只读复核（确认 http_api.py:201-239 / router.py:1196-1217,1360-1463 / u0_http_bridge.py:10230,7099,8081 / u0_kernel_adapter.py:642 / b7_protocol.py:1034-1100 / b7_worker.py:962-964；确认 data/b7/shard.lock 被 dev-236 pid=29936 持有）。
- 2026-12-05 00:0x：V0 叶闭合。隔离端口 23990，DB 副本 rm_session=1101 一致；`/session?limit=1` p50=906.8ms p95=1833.4ms；`/session/status` 3/3 超时（复现事故）；进程/端口清零，共享面未触碰。
- 2026-12-05 01:0x：W1 四叶首轮闭合 + group lead 整合（K1 23 / B1 5+12 / B7 55 passed；py_compile OK）。
- 2026-12-05 01:0x：独立复核叶 `verify/VERIFY_REPORT.md` 出报告：总体可复算成立，提出 R-1/R-2/R-4 + 措辞不一致。
- 2026-12-05 01:1x（第二轮回炉，**原 task_id 续接**）：
  - K1 续接（同 `ses_dbe2f94b0ffeoEwwomf4HXi0gQ`）：R-1 改为 `active_session_ids()->(busy, complete)` + 不完整 → `EUREKA_NOT_READY/503` fail-closed（不 legacy）；组级复跑 **28 passed**；1101 副本 p95 冷 601.2/暖 97.9ms。
  - B1 续接（同 `ses_dbe2f6321ffeht0ojk8bhe7p7C`）：R-2 新增 `cached_only`，healthz 纯缓存不联网；组级复跑 **8 passed**；`/healthz` 0.007s/unknown/0 探针。`u0_kernel_adapter.py` 本轮首次实际改（更正上轮误记）。
  - B7 续接（同 `ses_dbe2f2221ffeiZGtHScilJ7FzS`）：R-4 v2 改路径确定性守卫 + 归因感知指纹；组级独立复跑 **58 passed**；真实 `data/b7/shard.lock` pid 37608 前后不变；8770 owner 38020 不变。
  - `py_compile` 全部改动文件 → OK。
- 2026-12-05 01:30 live-state（用户/Cherry 重启共享栈，非本组授权动作）：kernel 37500（23336，01:30:29）/ HSG 39180 / bridge 38020（8770，01:33:09）/ B7 worker 37608；修复文件 mtime 01:17–01:19 **早于**进程启动 ⇒ 当前栈运行修复后代码。
- 2026-12-05 01:40 有界活观测：`/session/status`（核）200/76ms/51795B；桥 `/api/session/status` 200/191ms、`/api/session/active` 200/24ms、`/healthz` 200/24ms（单样本、n_busy=0；非受控 MDLT）。
- 2026-12-05 01:32 **组 lead 误操作披露**：误将产品 bridge `9880`（父=cherry electron 38252）+ B7 worker `24204` 当作测试遗留 `Stop-Process`；Cherry 于 01:33:09 重拉 `38020`+`37608`，栈恢复健康。净影响=产品桥短暂中断 ~1.5min，无持久损坏；根因为误判。详见 `GROUP_REPORT.md §7`。
- 共享 `data/b7/shard.lock` 口径更正：00:33 写=B7 首轮恢复写（“0 写入”不成立）；01:30/01:33 写=产品 worker 24204→37608 正常写；当前 pid 37608 产品态；v2 测试路径隔离，组级复跑未改该锁。
- 共享核原 pid 5504 失联归因 = **UNDECIDABLE**（不计“已证明非本组”）。
