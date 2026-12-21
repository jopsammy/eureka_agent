# 组级报告 · 第三波（三项批准实施）

- 时间：2026-12-04 21:1x
- 角色：中层语义层（group lead）；上级 = 主线程（Lelouch/Zero）
- 变更档：`.trae/documents/20261204_模块0_prewarm暖机加速.md`（§六 第三波）
- 叶 task_id：
  - W1 `ses_dbedeba32ffeANk65kE075HrDH`
  - W2 `ses_dbede7846ffeB2q3YPek5XIeX0`
  - W3 `ses_dbede77beffeI7M02q9LjlR7WF`

## 一、一句话结论

三项批准**全部实施并经中层独立复跑通道 A**：W1 kernel shard 并发（热 FS 本段 ≈4.5×）；W2 healthz 解耦（就绪 −≈1.8s，消费方零依赖）；W3 guardian 泄漏修复（全隔离 2 轮真冷启、实例 guard、root 不占用、无 respawn）。均未声称通道 B/人类活测；冷机端到端收益待独立验证叶盲测。

## 二、三项实现 / 测试 / 实测

### W1 · kernel shard 并行（`modules/模块i_EurekaProkaryon/aep/pool.py`）
- 锁粒度：锁内仅 ID 分配/登记；`Popen + _await_ready + _await_serviceable` 锁外并发；完成后回锁登记（双检竞态）。
- 资源门：`_spawn_concurrency`（avail≤6144 → 串行；否则 `(avail-floor)//spawn_shard_mb` 夹 `spawn_concurrency_max`）。
- 失败：任一 shard 失败 → 清理全部已起进程 → `shutdown()` 重抛；`spawn_timeout_s=25s` 不变。
- 可观测：`spawn_timings_ms`（每 shard spawn→可服务）。
- 红先证：RED `test_reports/prewarm_opt/leafW1/red_serial_20261204b/**`（4 failed）；GREEN `.../green_full_aep_final_20261204/**`（42 passed）。
- live n=3（真实 gateway+shard）：串行 2763.6/2733.1/2466.3ms；并发 557.1/615.7/589.9ms（≈4.5×）。
- 中层复跑：`group_w1_pool.txt` **42 passed**。

### W2 · bridge `/healthz` 解耦（`modules/模块0_核适配层/u0_http_bridge.py` 8765–8775）
- 删除 warming 有界等待；立即 200 + `prewarm` 块（`prewarm_incomplete` 可观测）；后台预热线程/N1 不变；异常不 5xx。
- 红先证：RED `leafW2/01_red_old_impl.txt`（2 failed）；GREEN `leafW2/02_green_new_impl.txt`（5 passed）。
- 消费方：`BridgeRuntimeProvider`/`start_dev.bridge_health_ok`/`EurekaBackendHealthService` 等均不依赖「等到 complete」。
- 中层复跑：`group_w2_healthz.txt` **5 passed**。

### W3 · guardian 泄漏（`cherry-studio-v1.9/src/main/services/KernelRuntimeProvider.ts`）
- `buildColdStartArgs` 定向冷启追加 `--guard-path`/`--lease`（与 `guardRecordPath`/`disposeOwned` 同源）。
- 红先证：RED `leafW3/01_red_new_test_pre_fix.txt`（2 failed）；GREEN `leafW3/02_green_new_test_post_fix.txt`（2 passed）。
- 全隔离 live（offset 236，2 轮）：kernel 7377/7453ms 真冷启；实例 guard 写入；root guard pid 25568 不变；stop 后无 respawn/残留；未触共享核桥。
- 中层复跑：`group_ts_tests_wave3.txt`（KernelRuntimeProvider + EurekaRuntimeManager + RuntimeProviders）**35 passed**；typecheck 改动文件零错误。

## 三、中层独立复跑汇总（通道 A）

| 组 | 结果 | 证据 |
|---|---|---|
| W1 python | 42 passed | `test_reports/prewarm_opt/group_w1_pool.txt` |
| W2 python | 5 passed | `test_reports/prewarm_opt/group_w2_healthz.txt` |
| W3 TS | 35 passed | `test_reports/prewarm_opt/group_ts_tests_wave3.txt` |
| py_compile | pool.py / u0_http_bridge.py RC=0 | 控制台 |
| typecheck:node | 改动文件零错误；仅预存在 `traceAggregator.ts(308)`、`blackbox/__tests__/export.test.ts(137)` | `group_typecheck_wave3.txt` |

## 四、合并测量协议（给独立验证叶 · 盲测）

### 4.1 目标与判据
在**真实启动**下验证三波合并收益，判定值 `PASS/FAIL/BLOCKED/UNDECIDABLE`：
- prewarm 总时长（`prewarm_started`→`prewarm_done`）与 kernel/bridge 步骤耗时；
- **kernel/bridge 时间区间重叠**（并发化生效）；
- 冷机 kernel 段下降（目标量级 11.2s→3–4s，允许窗口噪声）；
- 无 `resource_gate`/`prewarm_degraded`；无 OOM；
- **guardian 无残留 respawn**：stop 后本实例 kernel/guard 窗口内退出、下一轮 kernel 步骤**真冷启**（非 14ms attach）、root `test_reports/kernel_standalone_guard.json` 不被私有实例占用。

### 4.2 命令与 env
- 器械：`test_reports/f43/speed/measure_startup.py`（最小扩展只落 `test_reports/prewarm_opt/verify/`）。
- 冷机：`--mode cold --cold-offset <N>`（`EUREKA_ISOLATION=full`，自有核/桥，`--stop` 精确清理；**offset 避开 1~10**；登记 `test_reports/instances/OFFSET_REGISTRY.md`）。
- 父进程 env：`EUREKA_LAZY_RUNTIME=1`、`EUREKA_PREWARM=1`、`EUREKA_TARGET=chatbox`。
- 读 `test_reports/instances/<tag>/runtime/main@*.jsonl`（`EUREKA_RUNTIME_EVENT_DIR` 由 start_dev 设置）。
- 前置：先核实 env 注入生效 + full 隔离下 `EUREKA_TARGET=chatbox` 可共存；n=1 冒烟后批量。

### 4.3 n / 资源 / 证据
- 冷机 n≥3；单次 ≤5min（§4.16）；avail≥6144MB；实例串行启动；禁无界循环（脚本内 deadline）。
- 每轮 run-scoped：`test_reports/prewarm_opt/verify/<mode>_<idx>/`；记录 `prewarm_started/kernel/bridge/prewarm_done` 的 `elapsed_ms`/`duration_ms`、`resource_snapshot.avail_mb`、有无 `resource_gate`/`prewarm_degraded`、kernel/bridge 区间是否重叠、stop 后残留/root guard pid。
- 器械自检：seq 连续 + run_id 恒定；guardian 无 respawn = stop 后 30s 内 kernel 端口不重开 + 无残留进程。

### 4.4 清理
- 只经 `start_dev.py --stop` 按自身 PID 精确清理；**不重启/不杀共享核 23336 / 共享桥 8770**；禁按名/按端口模糊杀。

## 五、残差与风险

1. W1 live 为热 FS；冷机端到端收益待独立验证叶在隔离 offset 冷机复测。
2. W1 `scale()` 扩容仍串行（写面外）。
3. W2 死代码 `_HEALTHZ_PREWARM_MAX_MS`/`_BRIDGE_PREWARM_KICKED`/`_mark_prewarm_kicked` 暂留（窄区段限制），建议后续单批清理；预存在无关失败 `test_f37_bridge_liveness.py::test_d2_...`（写面外）。
4. W3 `!target` 分支仍最小 argv（全隔离经 `EUREKA_KERNEL_BASE_URL` 走 target 分支，已覆盖）；root guard 历史脏记录属一次性环境残渣（需人工确认归属）。
5. 本组不声称通道 B / 人类活测通过；是否可交独立验证 = **可**（协议见 §四）。
