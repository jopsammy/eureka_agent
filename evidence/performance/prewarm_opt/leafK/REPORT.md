# 叶 K：核/桥冷启链剖析报告

- 时间：2026-12-04
- 角色：叶 K（核/桥冷启链深挖，独立闭合单元）
- 基线口径：组级 `20261204_模块0_prewarm暖机加速.md`
- 结论摘要：**在「不自行回退既有设计决策」的前提下，本叶写面内无可安全落地的实质收益（>0.3s）**；已量出 2 个最大可削减项，其中 1 个在本叶写面内但属语义回退（需中层/人类裁决），另 1 个在写面外（`pool.py`），均以「可执行升级建议」上报，不自行实施。

---

## 一、方法与安全边界（诚实声明）

- 全部证据来自**已有真实日志**（共享核/桥、dev-268 隔离实例的历史启动）+ **只读/无副作用探针**（`-X` 级导入计时、httpx client 构造、ColdPlane 在 truth db **副本**上启动）。
- **未启动/未重启/未杀**共享核 23336 / 共享桥 8770（核对时二者均未在监听，本叶从未起停它们）。
- **未 spawn** 第二个完整桥/核；`aep.shard_worker` 探针仅用 dummy gateway + 随机口 + 自 PID kill，**不写任何 DB**（结果见 §五，判 UNDECIDABLE）。
- 清理核对：无残留 `aep.shard_worker` / 探针进程；dummy 口 59999 空闲；dev-268 口 9038/23604 空闲。
- 探针为本叶自建（`probe_costs.py` / `probe_coldplane.py` / `probe_shard.py`），按组级协议需独立叶盲复算（见 §七）。

## 二、kernel 冷启链分段（基线：cold 11189ms；warm 数据来自同机真实重启）

| 段 | 值 | 证据 |
|---|---|---|
| provider spawn → launcher（`u0_kernel_standalone`，秒退）→ guardian spawn | ~1.0s 内（guardian spawn 到首个探测失败 = 1 次 1s 超时） | `evidence/kernel_guardian_spawn_events.txt` |
| kernel `server.py` 全依赖导入 | **0.126–0.137s** | `costs_result.json` (kernel_server) |
| 每个 shard worker 导入 | **0.14s** × 7 | `costs_result.json` (shard_worker) |
| **7 个 shard 子进程串行 spawn**（每：py 启动+导入+runner+bind+/healthz 自检） | **冷机主导 ≈剩余 ~9–10s** | `pool.py:382` `for _ in range(n): spawn_shard()` 串行；`evidence/kernel_shards_listening.txt` `shards=7` |
| cold-plane 启动（serve 前，`server.py:278`） | **0.032s** | `probe_coldplane.py` / `coldplane_result.json` |
| **同机 warm 全新核（7 shard）spawn→spawn_ok** | **2.33 / 3.56 / 3.59s**（3 样本） | `evidence/kernel_guardian_spawn_events.txt` |

**关键判读**：冷机 11.19s 与 warm ~2.5–3.6s 的差（≈7.6–8.9s）**主要来自冷文件系统 / `.pyc` 冷缓存**，不是代码逻辑延迟。因此「仅靠微调代码」无法闭合冷机大头；结构性收益只能来自**并行化 7 个串行 shard spawn**。
- kernel 被测就绪 = `server.py` 自身 `/healthz`（KernelRuntimeProvider 定向 23336 直探，**不依赖 guardian 探测节奏**，故 guardian 轮询粒度不影响被测值）。

## 三、bridge 冷启链分段（基线：cold 6109ms / warm 6490ms；bridge 每次均重 spawn）

| 段 | 值 | 证据 |
|---|---|---|
| bridge 模块导入（含 adapter 1.78s） | **1.90s** | `costs_result.json` (bridge=1.903 / adapter=1.784) |
| main 前置（segment seed / mode token / replay persisted / cap migrate）+ bind + sidecar | ~数十 ms | `evidence/bridge_shared_last_startup.txt` 07,972→07,983 |
| wiring（U1/U6/HSG/anchor/U3/governance + B7） | **~0.29s** | 07,983→08,268（含投影冷重建 10365 事件 =152ms，随账本增长） |
| prewarm（strict 健康探针 + 2 个 httpx client 构造 1.02s） | **~2.25s** | 08,268→10,519；`costs_result.json` httpx 1.022s |
| **`/healthz` prewarm 有界闸门** | **最多 +1800ms 加到被测就绪** | `u0_http_bridge.py:8770-8772`；adapter `prewarm_wait_ms()` 缺省 1800，`_HEALTHZ_PREWARM_MAX_MS=5000` → 取 min=1800 |

**关键判读**：生产 backend=prokaryon（strict），prewarm ≈2.2s **> 闸门上限 1800ms** ⇒ 首次 `/healthz` 必在 1800ms 处超时返回、`prewarm_incomplete=true`（该字段本就为超时设计）。父进程单请求 fetch 超时 2000ms > 1800ms，故**闸门被真实走满 → 被测 bridge 就绪被拖长 ~1.8s**（`BridgeRuntimeProvider.ts`：`DEFAULT_HEALTH_TIMEOUT_MS=2000`,`pollMs=250`）。
- 即：该闸门在观测到的冷路径里**未能实现其声明目的（等到预热完成），只净增 ~1.8s 就绪延迟**；且 warm 基线 `eureka_engage_started` 在 prewarm_done 之后约 **78s**（6.5s→84.8s），此 1.8s 延迟对用户端 engage **无可见收益**。

## 四、最大可削减项（评估）

| # | 项 | 实测/估算收益 | 是否本叶写面 | 实施？及理由 |
|---|---|---|---|---|
| 1 | **kernel：7 个 shard 串行 spawn → 并行** | 冷机 kernel 11.19s → 理想 ≈max≈3–4s（省 ≈6–8s，**全组最大项**） | **否**（`aep/pool.py:382`） | **不实施**：写面外，非本叶授权；升级建议见 §六-①。 |
| 2 | **bridge：`/healthz` 与 prewarm 等待解耦**（就绪不再等预热，预热仍后台跑） | bridge 就绪 ≈6.1s → ≈4.3s（省 ≈1.8s） | 是（`u0_http_bridge.py` 就绪闸门窄区段） | **不自行实施**：**回退 2026-11-26 R-4-b（laneG）既定设计决策** → 属需中层/人类签收的语义取舍（AGENTS §4.11）。给出可立即评审的补丁草案见 §六-②。 |
| 3 | bridge：adapter 模块级 eager import 1.78s | 潜在 ≈1.8s | 否（`u0_kernel_adapter.py`） | 不实施：写面外 + 结构性重构风险高。 |
| 4 | kernel：cold-plane 启动移到 serve 后 | **实测仅 32ms** | 是（`server.py`） | 不实施：远低于有意义阈值（对 11s 为 0.3%），「不为改而改」。 |
| 5 | 冷 11.19s 中 ≈7.6–8.9s 属冷 FS/.pyc | — | 否 | 非代码可闭合（除并行 spawn）。 |

## 五、判 UNDECIDABLE / 未闭合

- **单 shard `spawn→ready` 直接耗时：UNDECIDABLE**。dummy gateway 下 `ExecutionApp /healthz` 因事件面不可用恒 503 → shard 走满 10s 自检 deadline 报 `not_ready`（`shard_result.json`：3/3 not_ready@~10.3–10.8s）。为免污染共享 truth db/gateway，**未用真实 gateway** 复测。故 7-shard 串行 → 并行 的收益为**代码+计数+导入实测支撑的估算**，非逐 shard 直接实测。
- 未做全栈 `measure_startup.py --mode cold` 复跑：组级基线已有真实 end-to-end prewarm 事件（11.19/6.11s），本叶聚焦**段内分解**，避免重复起 electron 全栈（资源/时长/弹窗）。

## 六、升级建议（交中层/人类裁决）

**① kernel shard 并行化（写面外，最高优先）**
- 现：`Pool.__init__` `for _ in range(n): self.spawn_shard()`（`pool.py:382`）逐 shard 阻塞等待 ready+healthz。
- 建议：改为并发 spawn（线程池/`concurrent.futures`），全部落定后统一 `wait_ready`；错误语义（任一失败 → shard down + shutdown）保持。预期冷机 kernel 11.19s → ~3–4s，warm ~2.5–3.6s → ~1–1.5s。需分配 `pool.py` 写权。
- 风险：并发拉起 7 个 Python 子进程的瞬时 CPU/内存峰值（≈7×~50–80MB），需资源门；`spawn_timeout_s=25s` 不变。

**② bridge `/healthz` 与 prewarm 解耦（本叶写面内，需签收）**
- 方案：`u0_http_bridge.py:8765-8773` 去掉「warming 则有界等待」的阻塞（或降为仅在预热"接近完成"时短暂等待），改为**立即返回 + 附 `prewarm` 状态块**；`_prewarm_shared_client` 后台线程不变。健康语义（N1=桥自身死活）不变，`prewarm_incomplete` 仍可观测。
- 收益：bridge 就绪 −~1.8s；engage 前有 ~78s 余量，首个真实请求不会落在 prewarm 窗口，**用户端无可感成本**。
- 回退：单函数级还原（`git` 单段）。**须经中层/人类确认**（回退 R-4-b）。
- 备选（若坚持"就绪=预热完成"）：把闸门上限抬到 > 实际 prewarm（≈2500ms），使首次 healthz 真正完成为 complete —— 但那会让就绪 **+~0.4s**，与"加速"相反，故不推荐。

## 七、证据文件清单（均在本目录）
- `costs_result.json`：bridge/adapter/kernel_server/shard_worker 导入 + httpx 双 profile 构造（3 项实测）。
- `coldplane_result.json`：ColdPlaneService.start × 3。
- `shard_result.json`：单 shard dummy-gateway 探针（UNDECIDABLE 记录）。
- `evidence/bridge_shared_last_startup.txt`、`evidence/bridge_dev268_last_startup.txt`、`evidence/kernel_guardian_spawn_events.txt`、`evidence/kernel_shards_listening.txt`。
- `probe_costs.py` / `probe_coldplane.py` / `probe_shard.py`：可复算探针。
- **独立复算请求**：以上探针为本叶自建，请独立验证叶按组级协议盲复算 `costs_result.json`（尤其 bridge 1.90s / adapter 1.78s / httpx 1.02s）与 §二/§三时间线。

## 八、残差与风险
- cold FS/.pyc 贡献未单独剥离（仅由 cold-vs-warm 差推断）；如需精确归因需冷机受控复跑（本叶未做，避免资源/时长/弹窗）。
- bridge prewarm 2.25s 中 strict 健康探针占比未单独剥离（in-面外）。
- 无产品代码改动；无写面越界；未触碰共享核/桥/DB。
