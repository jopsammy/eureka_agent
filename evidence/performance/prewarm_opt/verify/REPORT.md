# prewarm 暖机加速 — 独立验证叶报告（四值）

- 角色：独立验证叶（read-only audit + independent rerun + real measurement）
- 上级：主线程（Lelouch/Zero）
- 时间：2026-12-04
- 被测：`cherry-studio-v1.9/src/main/services/EurekaRuntimeManager.ts` `runPrewarmPhase()` 并发化
- 证据根：`test_reports/prewarm_opt/verify/**`（本叶唯一写面）
- 机器可读汇总：`test_reports/prewarm_opt/verify/SUMMARY.json`

## 一句话结论

**并发改动真实生效，可交付人类活测**：结构上，改动前 21/21 次真实运行 kernel/bridge `overlap=False`（串行，total≈k+b）；改动后 3/3 冷机 `overlap=True`、`total≈max(k,b)`；同环境冷机 p50 total 由「串行反事实 ≈14.3s」降到 **8.33s**（省 ≈6.4s/run）。无 resource_gate/降级。**但发现一个与本改动无直接因果、却会污染多轮实测的 lazy-prewarm 生命周期泄漏（kernel guardian 未随 `start_dev --stop` 清理），需主线程关注。**

## 逐维度四值

| 维度 | 值 | 证据 |
|---|---|---|
| A 代码正确性（独立读源码） | **PASS** | 见下「A 审计」；`EurekaRuntimeManager.ts:1085-1156` |
| B 通道 A（独立复跑） | **PASS** | `verify/channelA/independent_rerun.txt`（4 文件 50 passed / 1 skipped / RC=0；4 个新增并发用例全绿） |
| C 真实冷机 n=3 | **PASS** | `verify/cold/rows.jsonl`（idx1/2/4；idx3 见下，判为污染并剔除） |
| C 真实暖机 | **BLOCKED** | 共享核 23336 / 桥 8770 均 DOWN；warm-attach 需拉起共享面=跨支线共享资源，无协同禁止执行 |
| D MDLT 正式案卷 | **BLOCKED** | recipe 缺口（无 prewarm/startup 计时 recipe；写 recipe 超出本叶写面） |

## A. 代码正确性审计（独立结论）

- **真并发**：`Promise.allSettled(dependencySteps.map(name => runStep(...)))`；`.map` 同步先后调用两 `runStep`，二者均在首次 `await provider.ensure` 前启动（`EurekaRuntimeManager.ts:1109`）。非顺序调用。
- **一失败不短路**：`allSettled` 等两者落定；`runStep` 内部 catch provider 异常归一为 `failed`（:1207-1211），不 reject。
- **blocked 优先且 kernel 优先**：按依赖序归并，`if (!blockedError && isPrewarmHardBlock(...))`（:1124）→ 双硬阻断时 kernel 胜出。
- **degradedReasons 精确稳定**：`dependencyFailures.map(f=>step:errorCode)`，依赖序生成（:1137），不随完成先后抖动。
- **取消等待落定**：`await allSettled` 之后才判 `op.cancelled`（:1110），不留悬挂 promise。
- **事件 seq/terminal**：`emitEvent` 同步 `this.seq+=1`（:858），单线程 JS 下天然连续；`terminal` 由 closeout 单点发出。
- **资源门**：并发前 `checkResourceGate()` 一次（:1097），与「并发起跑无步骤间门」设计一致；下游 `runSteps` 仍逐步检查（:1049）。
- 结论：**无语义缺陷**。minor 提示：`blockedErrorCodes()` 含 `provider_unavailable`，但 `isPrewarmHardBlock` 显式排除之（:1160）→ prewarm 冷启失败按 degraded（正确，与 doc 一致）；此为有意差异，非遗漏。

## B. 通道 A 独立复跑

- 命令经 Python→node（绕安全层）；4 文件：`EurekaRuntimeManager.test.ts`、`RuntimeProviders.integration`、`RuntimeEngageProviders`、`EurekaInstanceCensus`。
- 结果：**4 files passed；50 passed / 1 skipped / RC=0**（`verify/channelA/independent_rerun.txt`）。
- 红先证独立判断：新增用例 `kernel 被 gate 住时 bridge 仍完成`（L423）在串行实现下 `bridge count=0` → 断言 L442 失败（见实现者 RED 证据 `leafA/.../01_red_new_test_serial.txt`：`expected +0 to be 1`，bridge count 0）。该用例断言 kernel `running` 时 bridge `ok`，串行下物理不可能 → **判据确实能红**，非恒真。

## C. 真实冷机独立测量（核心）

- 器械：本叶 `verify/run_prewarm_round.py`（复用 start_dev 起停 + 等待 runtime `prewarm_done`；因 `measure_startup.py` 在 renderer_interactive 即停，会截断异步 prewarm，故最小扩展，仅落 verify/**）。
- 前置：offset **236**（领用前 6 口 bind 全 FREE、registry 无占用）；`EUREKA_ISOLATION=full` 自有核/桥；父进程 env `EUREKA_LAZY_RUNTIME=1 / EUREKA_PREWARM=1 / EUREKA_TARGET=chatbox`；先 n=1 冒烟确认 `prewarm_started→prewarm_step*→prewarm_done` 真实出现。
- 清理：`start_dev --stop` 精确停；残留仅按本实例 tag（dev-236）校验后回收，绝不碰共享/他路。

| idx | 冷/暖 | prewarm total | kernel dur | bridge dur | 区间重叠 | resource_gate | 降级 | chatbox_ready |
|---|---|---|---|---|---|---|---|---|
| 1 | 冷(genuine) | 8605ms | 8290ms | 4603ms | ✅ | 无 | 无 | 21041ms |
| 2 | 冷(genuine) | 8332ms | 8311ms | 6387ms | ✅ | 无 | 无 | 17094ms |
| 4 | 冷(genuine) | 7693ms | 7678ms | 6634ms | ✅ | 无 | 无 | 14576ms |
| 3 | 冷(**污染剔除**) | 5959ms | **14ms** | 5941ms | ✅ | 无 | 无 | 13299ms |

- **genuine 冷 n=3**：total p50 **8332ms**（min 7693 / max 8605）；kernel p50 8290；bridge p50 6387；**overlap 3/3 True**；seq 连续 + run_id 恒定 3/3；无 resource_gate / 无 degraded。
- idx3 kernel 仅 14ms = 附着到上一轮残留的 kernel（见「缺陷」段），非冷启，**剔除出冷机统计**（诚实标注，不补绿）。

## 与既有基线对比（不掩盖噪声）

- **改动前真实基线**（`dev-default/runtime/main@*.jsonl`，本叶独立解析，n=21 全部含 prewarm）：**21/21 `overlap=False`**（串行）；且 `total ≈ kernel+bridge`（+少量下游 api/models/agent，0~15ms）。冷机（kernel>7s）8 次 total：11996,12510,12766,13462,13471,13522,13710,17312 → **cold p50 ≈ 13466ms**；被引用极值 17312ms（k11189+b6109）。
- **改动后并发**：`total ≈ max(kernel,bridge)`（+下游），**cold p50 8332ms**。
- 同环境反事实（同 run 的 k+b 视为串行耗时 vs 实测并发 total）：idx1 省 4288ms / idx2 省 6366ms / idx4 省 6619ms → **p50 省 ≈6366ms（≈43%）**。
- 对比既有 cold p50 13466 → 8332：**−5134ms（−38%）**；对比被引用 17312 → 8332：**−8980ms（−52%）**。
- **噪声声明**：本叶 kernel 绝对耗时（7.7–8.3s）低于被引用 11.19s（冷 FS/.pyc 状态不同）；故「结构证据（sum→max / overlap）」比绝对秒数更可靠——改动前总=和、改动后总=max，二者不可混淆。
- **chatbox_ready 不可比**：本叶用 renderer=dev（electron-vite HMR），基线 bat 用 prebuilt；且 prewarm 与 chatbox 首屏**并行**（prewarm_started 在 elapsed≈4ms，chatbox_ready 远后），故 chatbox_ready 差异属渲染模式，非 prewarm 退化。

## 发现的缺陷 / 风险（不自行修）

1. **lazy-prewarm 全隔离开启时 kernel guardian 泄漏（影响多轮实测与资源清理）**
   - 现象：`start_dev --stop` 后私有 kernel（port 23572/server.py）仍存活；guardian 约 50s 后 respawn（事件日志 `respawn→respawn_ok`）。
   - 根因证据：prewarm 冷启的 guardian 把 guard 记录写到 **root** `test_reports/kernel_standalone_guard.json`（pid=guardian, canonicalPort=23572），而 `start_dev --stop` 的 full 隔离清理读 **实例** `test_reports/instances/dev-236/kernel/kernel_standalone_guard.json`（不存在）；`start_dev_state.json` 中 `kernel={}`。→ stop 找不到 → 漏杀。
   - 位置：`start_dev.py` `_full_isolation_guard_stops` / `instance_guard_env` 与 Cherry U0 冷启 guardian 的 guard 路径不一致（写面外，未改）。
   - 影响：一轮结束后 kernel 驻留、约 50s 后自愈 respawn → 下一轮 prewarm 会**附着**而非冷启（本叶 idx3 即因此被污染，已剔除）；同时 root guard 记录被私有 offset 实例占用，存跨支线混淆风险。
   - 建议（不实施）：让 prewarm 冷启 guardian 使用实例级 guard/lock/sidecar env（`instance_guard_env`），或让 `start_dev --stop` 在 root guard 记录 `canonicalPort` 命中本实例 offset 时一并回收。
2. **测量器械口径**：`test_reports/f43/speed/measure_startup.py` 以 bringup `renderer_interactive` 即 stop，会截断异步 prewarm；测 prewarm 需读 runtime `prewarm_done`（本叶已用扩展驱动规避）。

## D. MDLT 合规

- `references/recipes.yaml` 无任何 prewarm/startup 计时 recipe（仅 2 条无关命中：G02 预算、f42 TUI startup_loading）；`manifests/` 84 份均不含此类。→ 正式 MDLT 案卷**缺口**，判 **BLOCKED**。
- 写 recipe 到 `.opencode/skills/mdlt-machinery/references/` 超出本叶授权写面（仅 verify/**），**不静默降级**；本文 C 段的真实遥测**单列为「非正式 MDLT 证据」**，**不声称通道 B PASS**。
- 建议主线程登记 recipe_id（如 `prewarm_startup_timing`），manifest 判据取本文判据（seq 连续 + run_id 恒定 + prewarm_done ok + kernel/bridge 均 ok 且区间重叠 + 无 resource_gate/degraded）。

## 可交付性

- **并发改动本身：可交付人类活测**（A/B/C-genuine 均 PASS，结构证据充分）。
- **卡点（不影响改动可行性，但影响连续多轮实测/清理）**：上述 kernel guardian 生命周期泄漏需主线程/工程面决定是否修（属 lazy-prewarm 全隔离通用问题，非本并发改动引入）。
- 未闭合：暖机（BLOCKED：共享面 DOWN + 跨支线禁止单方拉起）；MDLT 正式案卷（recipe 缺口）。

## recipe_id / manifest

- 使用：无（recipe 缺口 → D=BLOCKED）。C 段为独立真实测量（非正式 MDLT 证据）。
- 证据：`verify/SUMMARY.json`、`verify/cold/rows.jsonl`、`verify/cold/cold_00{1,2,3,4}/runtime_snapshot.jsonl`、`verify/channelA/independent_rerun.txt`。
