# prewarm 第三波（W1+W2+W3）— 独立验证叶终验报告（四值）

- 角色：独立验证叶（read-only audit + independent rerun + real measurement）；上级=主线程（Lelouch/Zero）
- 时间：2026-12-04 ~21:36（窗口内他路活跃，见「环境噪声」）
- 同源基线 = 本叶上一轮（同验证叶，不同窗口）：冷机 total p50 8332 / kernel p50 8290 / bridge p50 6387，overlap 3/3
- 证据根：`test_reports/prewarm_opt/verify/wave3/**`、`verify/SUMMARY_WAVE3.json`
- 机器可读：`verify/wave3/{rows.jsonl,w1_shard.json,w3_lifecycle.json}`、`verify/wave3/{w1_pool_tests.txt,w2_healthz_tests.txt,w3_kernel_provider_tests.txt}`

## 一句话结论

**W2/W3 达标可交付；W1 代码与单测正确、且确在热路径，但「kernel 从 ~8s 降到 ~3–4s」的真实收益在本窗口未能复现（kernel p50 ~7.44s，仅比同源基线 ~8.29s 低 ~10%；窗口内有他路 CPU/磁盘争用）→ W1 真实净收益判 UNDECIDABLE，非代码缺陷。** 三项叠加后冷机 prewarm total p50 **7469ms**、overlap 3/3、无 gate/degraded/skipped、下一轮可重复真冷启。

## 逐项四值

| 项 | 值 | 说明 / 证据 |
|---|---|---|
| W1 代码 | **PASS** | `pool.py:398-407,447-565`：锁内只分配 ID，`_spawn_shard_proc` 的 `Popen+_await_ready` 在锁外；`ThreadPoolExecutor` 并发；统一 `wait_ready`；失败 `_kill_proc` 全部+重抛→`__init__` `shutdown()`；`spawn_timeout_s=25s` 保持；`_spawn_concurrency` 低于 floor→串行/上限；`spawn_timings_ms` 可观测 |
| W1 测试 | **PASS** | `aep/test_pool_concurrent_spawn.py` **5 passed**（并发 max_in_flight≥2、失败清理、资源门降串行、并发上限、timings）；串行下 `max_in_flight==1` 可红 |
| W1 冷机 kernel 段 | **UNDECIDABLE** | kernel p50 7440ms（vs 同源基线 8290，仅 −10%），**未复现 3–4s**；结构并发见 `peak_shards=7`（idx1/idx3 观测）；窗口他路争用+autoscaler 使 shard 数在 7→1 间变化 |
| W2 代码 | **PASS** | `u0_http_bridge.py:8759-8775`：`/healthz` 不再 `wait_prewarm_ready`；即时读 `prewarm_healthz_block()`，`prewarm_incomplete` 保留；后台 `_prewarm_shared_client` 不变；N1=200、异常不 5xx |
| W2 测试 | **PASS** | `test_w2_healthz_prewarm_decouple.py` **5 passed**（warming 不调 wait、incomplete 可观测、complete、异常仍 200） |
| W2 冷机 bridge 段 | **PASS** | bridge p50 4828ms（cross n=3；含 W3 两轮全样本 p50 5123）vs 同源基线 6387 → **−1.3~1.6s（≈−20~25%）**，方向与预期一致 |
| W2 消费方语义 | **PASS** | `BridgeRuntimeProvider`（`/healthz` 200+pid 判 attach/spawn）、`start_dev.bridge_health_ok`（2xx/4xx 宽容）、`EurekaRuntimeManager` 均不读 prewarm-complete；提前 200 不破就绪语义 |
| W3 代码 | **PASS** | `KernelRuntimeProvider.ts:492-510` 目标分支 `--guard-path==guardRecordPath`、`--lease==resolveLeasePath`；全隔离开启 `EUREKA_KERNEL_BASE_URL`→target 分支即真实路径；`disposeOwned` expected/current 仍读同一 `guardRecordPath` |
| W3 测试 | **PASS** | `KernelRuntimeProvider.test.ts` **12 passed**（含 `--guard-path/--lease` 同源、`defaultStopOwned --stop` 同值） |
| W3 隔离 live | **PASS** | 见下表：stop 后 clean 无 respawn、次轮真冷启、root guard pid 恒 18008（未占用） |
| 跨项合并冷机 n=3 | **PASS** | total p50 7469、overlap 3/3、seq+run_id 3/3、无 resource_gate/degraded/skipped、残差端口 [] |
| MDLT | **BLOCKED** | 无 prewarm/startup 计时 recipe/manifest；live 证据=产品遥测，**非正式 MDLT PASS** |

## 独立冷机测量表（offset 236，full 隔离，LAZY/PREWARM/chatbox）

| run | total | kernel | bridge | overlap | gate/degraded/skipped | peak_shards | peak_rss | min_avail | chatbox_ready* |
|---|---|---|---|---|---|---|---|---|---|
| idx1 | 7557 | 7531 | 5123 | ✅ | 无/无/无 | 7 | 375.5MB | 8948 | 24950 |
| idx2 | 7469 | 7440 | 4632 | ✅ | 无/无/无 | 1* | 126.7MB | 11403 | 18029 |
| idx3 | 6910 | 6886 | 4828 | ✅ | 无/无/无 | 7 | 375.1MB | 10993 | 26482 |
| W3-r1 | 8804 | 8766 | 5995 | ✅ | 无/无/无 | — | — | — | — |
| W3-r2 | 7150 | 7127 | 5216 | ✅ | 无/无/无 | — | — | — | — |

\* idx2 peak_shards=1 为采样时序抖动（autoscaler 生成后缩容）；idx1/idx3 观测到 7 并发。
\* chatbox_ready 用 renderer=dev、且窗口他路争用，与本叶上轮/中层 bat(prebuilt) 不可比。

## W3 隔离 live 细节（决定性）

| round | kernel_ms | 真冷启 | stop 后 clean | respawn | root_pid before/during/after | root 被本实例占用 | 需 reclaim |
|---|---|---|---|---|---|---|---|
| 1 | 8766 | ✅ | ✅ | False | 18008/18008/18008 | False | [] |
| 2 | 7127 | ✅（非 14ms attach） | ✅ | False | 18008/18008/18008 | False | [] |

→ `start_dev --stop` **单独**即清掉 guardian（无需本叶 reclaim），二轮为真冷启，root 共享 guard 记录（shared kernel pid 18008/23336）全程未被 dev-236 篡改。**上一轮记录的泄漏已修复。**

## 与同源基线对比（同验证叶，不同窗口）

| 指标 | 上一轮基线 p50 | 本轮 p50 | Δ |
|---|---|---|---|
| total | 8332 | 7469 | −863ms（−10%） |
| kernel | 8290 | 7440 | −850ms（−10%，**未达 3–4s**） |
| bridge | 6387 | 4828（cross n=3）/5123（n=5） | −1.3~1.6s（−20~25%） |

噪声声明：本轮窗口**他路活跃**（见下），CPU/磁盘争用会压低并行收益的绝对幅度；故 bridge 的下降方向稳健，W1 的「3–4s」幅度不可据本窗口判死。

## 环境噪声（不得写成产品红/绿）

- 共享核 23336 **UP**（pid 13200）、共享桥 8770 **UP**（pid 18240）→ 他路/人类实例在跑，机器级 CPU/磁盘争用。
- 本叶窗口内他路改动：`start_dev.py` mtime **21:33:26**（我部分 run 期间变更）、`modules/模块0_核适配层/{u0_cui_standalone,u0_bridge_standalone,u0_gb2_endpoints}.py` 21:15–21:34。
- 三个被测文件本身稳定（pool.py 21:05 / u0_http_bridge.py 20:59 / KernelRuntimeProvider.ts 21:00，均早于本叶 run 且窗口内未变）→ 代码读取有效。
- 本叶全程用 offset 236 私端口（23572/9006/9015），未碰共享 23336/8770。

## 缺陷 / 风险（不自行修）

1. **W1 真实收益未达宣称（非代码缺陷，测量/环境项）**：kernel 段本窗口 ~7.44s，未复现 ~3–4s。可能原因：他路争用 + 冷 FS + autoscaler 使 shard 数在 7/1 间波动（生成 7 后快速缩容）。建议：静默窗（无他路）复测；可考虑把 `pool.spawn_timings_ms` 暴露到 kernel `/healthz`（现仅进程内属性）以便独立核验每 shard spawn 耗时。
2. **采样侧注意事项**：`/healthz.pool` 事后读取会因 autoscaler 缩容只见少量 shard；est 结构并发需在 spawn 窗口采样（本叶 idx1/idx3 观测到 peak_shards=7）。
3. 无 W2/W3 产品缺陷。

## 可交付性

- **可交付人类活测**：W2（bridge 就绪降 ~1.3–1.6s，消费方语义安全）、W3（泄漏已修、次轮真冷启）达标；W1 代码/单测正确且结构并发成立，但**真实 kernel 收益幅度建议静默窗复测后再对外宣称 3–4s**。
- 卡点：MDLT 正式案卷 BLOCKED（recipe 缺口）；W1 真实幅度 UNDECIDABLE（非阻塞，属未闭合测量项）。

## recipe_id / manifest

无（recipe 缺口 → MDLT=BLOCKED）；C/live 为产品遥测、**非正式 MDLT PASS**。
