# Eureka 会话假死事故 · 组级整合报告（group lead）

- 断面：2026-12-05 01:40（第二轮回炉后）
- 角色：中层语义层 / group lead
- 性质：组级整合报告；**不宣称全局闭合**；最终验收归主线程 / 人类
- 三值口径：已闭合 / 未闭合 / 当前不可判定

## 1. 组级结论（一句话）

根因假设（核 `/session/status` O(全部会话) 扇出 + 桥读合流 300s 占满 24 worker + B7 跨实例锁/PID 复用）**已由四叶独立复核并实证**；第一轮独立复核提出的 R-1（分片静默漏 busy）、R-2（healthz 仍可能同步探核）、R-4（B7 测试写共享面）**已在第二轮同 task_id 回炉修复并经组级整合复跑**（K1 28 passed / B1 8 passed / B7 58 passed / py_compile OK）；**真实共享栈已由用户/Cherry 于 01:30 重启并运行修复后代码**，组级有界活观测到 `/session/status` 200/76ms（核）、`/api/session/status` 200/191ms、`/api/session/active` 200/24ms（桥）——由“未验证”升为**有界活观测成立（非受控 busy 会话 MDLT）**。仍存 readmodel 全扫、B7 每实例 launcher 落地、受控 busy E2E 等残差。

## 2. 逐叶结果（含第二轮回炉）

| 叶 | task_id（逐字） | 状态 | 改动文件 | 组级复跑（第二轮） | 证据 |
|---|---|---|---|---|---|
| V0 隔离基线 | `ses_dbe3a4632ffedIzeFIpiutcfg8` | 已闭合 | 无（只读/live） | 复现：status 3/3 超时；list p50 906.8/p95 1833.4ms | `baseline/RESULT.md`、`baseline/baseline.json` |
| K1 内核扇出 | `ses_dbe2f94b0ffeoEwwomf4HXi0gQ` | 已闭合（叶级，R-1 已修） | `http_api.py`、`router.py`、`execution.py`、`test_session_status_scale.py` | **28 passed**；1101 副本 p95 冷 **601.2ms**/暖 **97.9ms** | `k1/RESULT.md`、`k1/CHANGES.md`、`k1/pytest_r1.log` |
| B1 桥饥饿 | `ses_dbe2f6321ffeht0ojk8bhe7p7C` | 已闭合（叶级，R-2 已修） | `u0_http_bridge.py`、`u0_capacity_params.py`、`u0_kernel_adapter.py`（本轮首次实际改）、`test_u0_bridge_status_starvation.py` | **8 passed**；sleep-5s 探针下 `/healthz` **0.007s / state=unknown / probe_calls=0** | `b1/05b_r2_measure.txt`、`b1/03_diff_summary.md` |
| B7 跨实例锁 | `ses_dbe2f2221ffeiZGtHScilJ7FzS` | 已闭合（叶级，R-4 v2 已修） | `b7_protocol.py`、`b7_worker.py`、`u0_bridge_standalone.py`、`b7_shared_guard.py`（v2）、b7 测试 | **58 passed**（组级独立复跑）；共享锁 pid 37608 前后不变；8770 owner 38020 不变 | `b7/RESULT.md`、`b7/DIFF_SUMMARY.md`、`b7/rerun3_*.log` |
| C1 轮询风暴 | `ses_dbe2ef75bffeGRFM6sfmtdVk8K` | 已闭合（只读分析） | 仅文档/证据 | 调用方表 + 并发数学 + 两条文案 file:line | `.trae/documents/20261204_模块0_Eureka状态轮询风暴分析.md`、`c1/` |

### R-1 / R-2 / R-4 修复要点（第二轮）

- **R-1（K1）**：`router.active_session_ids()` 改为返回 `(busy_set, complete: bool)`；任一存活分片失败/超时/截断 → `complete=False`。`_collect_busy_ids` 三态：无 callable → legacy；完整 → set；**callable 抛错/不完整 → `ExecutionError(EUREKA_NOT_READY, 503)`（闭集码，未新增；不 legacy）**。`http_api.py:915` 路由在 `try`/`except ExecutionError`（:965）内 → 503 结构化信封无 traceback。新增测试覆盖 scan 异常/不完整 → 503 且不调 legacy、超时分片 busy 不报 idle。
- **R-2（B1）**：`kernel_backend_info(refresh=False, cached_only=False)` 新增 `cached_only`；`kernel_backend_healthz_block()` 传 `cached_only=True` → 纯缓存读，绝不网络探测（含缓存过期时）；缓存缺失 → `state="unknown"/health=None`。刷新策略选 (b)（接受 unknown 直到下一次非 healthz 有界路径刷新，不建后台线程）。测试：sleep-5s 探针下 `/healthz` 0.007s / unknown / 0 探针。
- **R-4（B7）**：**改为路径确定性守卫**（`assert_isolated` / `assert_spawn_isolated` / `guarded_resolver`：任何测试解析的 b7_path 必须在 tmp 下、绝不为真实 `data/b7`）+ 归因感知指纹（变化时按新锁 pid 归属：外部/产品 pid 记 external 不失败；测试 pid 才失败）。`test_s5_smoke` 改临时端口 + 临时 b7，并证实桥宿主 worker 收到 `EUREKA_B7_DIR`（传播 OK）、精确清理。

## 3. 跨叶一致性检查（含更正）

- **`u0_http_bridge.py` 单写者：满足**。仅 B1 修改；B7 明确未改（其 diff 自证；status_stale 去重为行号建议，B1 已实现）。
- **接口/语义保持**：`/session/status` 形状 `{sid:{"type":"busy"|"idle"}}` 与 busy 语义不变；`/api/session/active|status` 契约不变（B1 仅加有界失败/专用并发上限）。
- **`public/` 写入 = 0**：`public/` 下无 > 2026-12-04 23:30 的文件。
- **共享运行期 DB 写入 = 0**：真相库/副本隔离。
- **共享 `data/b7/shard.lock`（更正）**：
  - 00:33:03 的写 = B7 叶上一轮**一次“恢复原文”写**（故第一轮“0 写入”表述**不成立**，已更正）。
  - 01:30:29 / 01:33:10 的写 = **用户/Cherry 于 01:30 重启共享栈时产品 worker 的正常写**（pid 24204→37608，ledger=模块1/data/events.jsonl），**非测试写入**。
  - 当前 `shard.lock` = pid **37608**（产品态，归产品进程）；B7 v2 测试已路径隔离，组级复跑前后该锁 pid/mtime/hash **不变**（`d6f3d179…`）。
- **`u0_kernel_adapter.py`（更正）**：第一轮**未实际改动**（mtime 2026-12-03）；**第二轮 R-2 首次实际改动**（`cached_only`）。
- 非预期面：K1 额外只读辅助 `execution.py`；B1 额外 `_stream_events` metrics 容错（低风险）。

## 4. 未闭合 / 残差

1. **受控 busy 会话端到端未做**：\(\*\) 01:40 有界活观测为单样本且当前 `n_busy=0`；真实 busy 回合下 `/session/status`→桥→UI 全链需做受控 MDLT（需真实 provider/授权）。
2. **readmodel `catch_up()` 仍 O(全部事件) 全扫（≈0.6s）**：K1 冷态首请求剩余主因；`readmodel/projector` 超出 K1 写面 → 增量投影独立支线。
3. **B7 每实例 B7 目录隔离需 launcher 落地**：bridge-hosted worker 需 `start_dev`/f29 设 `EUREKA_B7_DIR`；当前保守修复（有界等待 + start_time 校验 + v2 测试隔离）已止 crash-loop/刷屏。
4. **域外既存失败（非本组引入）**：`test_u0_b7_guard_telemetry::test_t2_rotation_preserves_rows`（13!=20）；`test_u0_connection_pool_limits` 对 `EUREKA_KERNEL_BACKEND=prokaryon` 全局敏感，须按文件隔离跑。
5. `data/b7-dev-322/` 归属 = **dev-322 实例（别支线 full-isolation）产物**，非本组测试派生，**未删除**。
6. **共享核 down 归因 = 当前不可判定（UNDECIDABLE）**：原 pid 5504/guardian 17360 于 ~00:20 失联；时间线与脚本审计支持“修复叶未定向杀核”，但**不足以排除外部 stop/自崩**。不计为“已证明非本组”。
7. **统计功效**：V0/K1 隔离复测样本量小（3/6）；C1 并发为下界。以主线程独立复核叶复算为准。

## 5. 供主线程独立复核叶的输入

- 基线 JSON：`test_reports/instances/incident_eureka_death/baseline/baseline.json`（+ `RESULT.md`、`measure.py`）
- diff 摘要：`k1/CHANGES.md`、`b1/03_diff_summary.md`、`b7/DIFF_SUMMARY.md`
- 隔离启动复算：`python test_reports/instances/incident_eureka_death/k1/measure_k1.py`
- 测试命令：
  - K1：`python -m pytest modules/模块i_EurekaProkaryon/session/test_session_status_scale.py modules/模块i_EurekaProkaryon/session/test_w3_session_status.py modules/模块i_EurekaProkaryon/session/test_router_lease_healthz.py -q`（repo root）
  - B1：`python -m pytest modules/模块0_核适配层/test_u0_bridge_status_starvation.py -q`
  - B7：`python -m pytest modules/模块0_核适配层/test_b7_lock_contention.py modules/模块0_核适配层/test_b7_protocol.py modules/模块0_核适配层/test_b7_worker.py -q`
- 回退开关：`EUREKA_SESSION_STATUS_FAST=0`；`EUREKA_BRIDGE_SESSION_STATUS_MAX_CONCURRENCY=0` + `..._TIMEOUT_S=300`；`EUREKA_B7_LOCK_WAIT_S`。

## 6. 边界声明

- 本报告为组级整合结论，**不是全局闭合，不是上线**。
- 未写 `public/`、未写共享运行期 DB；未重启/停止共享核/桥/HSG/用户 electron（一处误操作见 §7，已恢复）。
- 真实受控端到端活测与最终签收由主线程/人类执行。

## 7. 第二轮回炉与更正（含组 lead 误操作披露）

- **用户/Cherry 重启共享栈**：Cherry electron（pid 38252，01:30:17 启动）于 01:30 重启栈——kernel `37500`（23336，01:30:29）、HSG `39180`（01:30:41）、bridge `38020`（8770，01:33:09）、B7 worker `37608`。修复文件 mtime（http_api 01:18:20 / router 01:17:58 / u0_http_bridge 01:19:50 / u0_kernel_adapter 01:19:40）**早于**进程启动 ⇒ **当前共享栈运行修复后代码**。此前“桥 23:31 未热加载 / bridge.log 504 为旧代码”的结论**仅适用于旧桥 34824**，现栈已热加载。
- **组 lead 误操作（如实披露）**：01:32 左右，我在整合复跑时见 `test_b7_worker` 守卫报“共享锁被写”，误把 `pid 9880`（bridge）与 `pid 24204`（B7 worker）当作测试遗留进程 `Stop-Process` 清理。事后核对其父进程为 **cherry electron（38252）**，即**产品自身桥/worker**（01:30 重启产物），并非测试进程。Cherry/guardian 于 01:33:09 重新拉起 bridge `38020` + worker `37608`，栈恢复健康（23336/8770/8779 均 200）。**净影响**：产品桥短暂中断约 1.5 分钟，无持久损坏；根因是我的误判，非测试代码缺陷。今后只对**可证明父链为本组测试进程**的 PID 精确清理。
- **B7 守卫按其触发行为修正**：该次“守卫红”实为**产品并发重启写锁**导致的**误报**，暴露了“全局锁未变”硬断言的竞态缺陷；第二轮已改为路径确定性主判据 + 归因感知指纹（外部/产品写不判红）。
- **共享核 down（原 5504）归因**：**UNDECIDABLE**（按纪律不臆断；无证据指向修复叶，亦不足以排除外部）。
