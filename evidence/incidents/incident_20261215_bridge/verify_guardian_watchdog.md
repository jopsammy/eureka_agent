---
timestamp: "2026-12-15 16:10:00"
issue_id: "模块0-20261215-verify-guardian-watchdog"
status: "已完成"
related_files:
  - "d:/eureka_agent/start_dev.py"
  - "d:/eureka_agent/bridge_guardian.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_bridge_standalone.py"
  - "d:/eureka_agent/tests/test_bridge_guardian_owned_hung.py"
  - "d:/eureka_agent/tests/test_start_dev_chatbox_bridge_standalone.py"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.watchdogAwaitingHuman.test.ts"
affected_modules: ["模块0"]
---

# 独立复核报告 V2：叶 G（桥守护活而失联）+ 叶 W（watchdog 等待人类）

> 角色：独立复核叶 V2（对抗性、不采信实施方自述）。**只读生产代码；仅新增/运行 `%TEMP%` 临时校验脚本与测试；未修改任何生产代码/既有断言；未启停任何进程；未访问真实 DB；未写 `public/**` / `.eureka/**`。**
> 规划三问结论：Q1=否｜Q2=是｜Q3=是｜定档=L2（按上级给定叶范围只读复核，不再派发）。
> 复核时刻：2026-12-15 15:55–16:10（现场栈由人类持有，未触碰）。

---

## 一、总结论与三值表

**功能面总判定：G = PASS（有条件）｜W = PASS（有条件）。**
**验收条件（见 §五-1）：G 的交付文件 `start_dev.py` 在复核期间被另一活跃任务并发修改（hunk 未冲突、G 测试仍绿），需主线程协调归属并复验/冻结最终 hash。**

| # | 复核项 | 三值 | 结论摘要 |
|---|---|---|---|
| 1 | chatbox 启动顺序与 `EUREKA_BRIDGE_EXTERNAL` 注入口径 | **PASS** | ensure 在 dispatch 之前；`dev_env=dict(env)` 继承注入；失败/核不匹配不注入且不阻断；仅起桥不 eager 起 kernel/HSG/CUI；端口冲突不双起（attach/fail-loud）；反事实校验 6/6 |
| 2 | owned-hung 判定与安全（SharedBridgeSupervisor / BridgeGuardian） | **PASS（残留低）** | 严格身份排除外桥/他例桥；外来占口不杀；仅精确 proc 句柄 terminate；单次 miss 不动作、2 连 miss 才动作；退避/熔断/stopping/失败非静默保持；opt-in 仅 dedicated 生产分支开启 |
| 3 | W：watchdog 等待人类语义 | **PASS（残留低/中）** | 识别 `/state suspend_kind` + relay 兜底；busyWindows 在事件/reply/reject/awaiting 分支清零；新测试 4/4、既有相关 8 文件 47/47；2 个 timing 失败为既有无关；当前 hash 与 GREEN 一致；`/state`/relay 陈旧误判与 in-flight 竞态为残留 |
| 4 | 保护面 | **PASS（边界）** | `u0_http_bridge.py`/`u0_kernel_adapter.py`/`public/**`/`vitest.config.ts` 在 W/G 编辑窗口未被改；`.eureka/**` 当日改动来自其他任务（Homura 等）；G 零 cherry 改动；W 仅 2 个 cherry 文件（另有并行 SI 任务改其他 cherry 文件） |
| 5 | 测试独立复跑（≤5min/次） | **PASS** | 新增 G 13 passed；新增 W 4 passed；相关既有套件通过；既有失败逐项归因为改前既有/无关（阈值 3 vs 2、HSG 旧期望、detach 顺序依赖、timing logger.error/debug） |
| 6 | 并发写 | **GAP（高，仅流程/验收条件；非功能缺陷）** | `start_dev.py` 在 G 完成后被并发任务修改：15:50:36 `6E966697…` → 16:00:46 `3D83D816…`（+7 行）；G hunk 完好且 13 tests 重跑全绿，但文件级闭合已被并发写破坏，缺 hash 冻结 |

**基线/快照（本复核首见与末见）**：

| 文件 | 首见 mtime / sha256 | 末见 mtime / sha256 | 变化 |
|---|---|---|---|
| `start_dev.py` | 15:50:36 / `6E966697…34530`（377327B） | **16:00:46 / `3D83D816…21C9`（377806B）** | **被并发任务修改（+7 行）** |
| `bridge_guardian.py` | 15:49:58 / `39C45620…09A87` | 同左 | 无 |
| `modules/模块0_核适配层/u0_bridge_standalone.py` | 15:50:40 / `9F3BA2F7…29027` | 同左 | 无 |
| `EurekaAgentService.ts` | 15:41:16 / `3053330D…4F569` | 同左（与 W 变更档声明 GREEN hash 一致） | 无后续覆盖 |
| `u0_http_bridge.py` | 15:03:55 / `6E1BC35F…79A9A` | 同左（早于 G/W 编辑窗口） | 非 G/W 改动 |
| `u0_kernel_adapter.py` | 14:45:13 / `306EFCC6…EFBB9` | 同左（与事故勘察一致） | 无 |
| `vitest.config.ts` | 2026-12-14 20:48:22 / 43265B | 同左 | 无 |

---

## 二、分项证据

### 2.1 G — chatbox 启动顺序与 env 注入口径（PASS）

- **顺序**：`_startup_chatbox`（`start_dev.py:7010` 起）在 `env.setdefault(EUREKA_KERNEL_ALLOW_COLD_START/…EUREKA_BRIDGE_ALLOW_COLD_START/EUREKA_MADOKA_ENABLED)`（`:7027-7034`）之后、`_run_chatbox_prebuilt/_run_chatbox_dev`（dispatch）之前调用 `_ensure_chatbox_bridge_standalone(state, env, ports, log_fn=log)`（`:7038`）。两分支均在 `Popen` 前 `dev_env = dict(env)`（`:7053` dev / `:7452` prebuilt），故 `env` 原地注入被透传到 electron child process env。测试 `test_startup_chatbox_bridge_ensure_before_dispatch_and_injects_env` 断言 `order == ["bridge_ensure","dispatch_prebuilt"]` 且 `captured["env"]["EUREKA_BRIDGE_EXTERNAL"]=="1"`（独立复跑通过）。
- **失败降级**：`_ensure_chatbox_bridge_standalone`（`:6935-7007`）在非 dict/异常/`result.ok=False` 走 `_chatbox_bridge_degrade`（`:6917-6932`）：不设 external、`state.warn('bridge_standalone_unavailable: …')`、返回 ok=False；`_startup_chatbox` 不检查返回值、继续 dispatch（测试 `test_startup_chatbox_bridge_ensure_failure_still_dispatches_degraded` 通过）。kernelBaseUrl 不匹配（`:6982-6997`）记录 ERROR + 同样降级、不注入 external（测试通过）。
- **仅起桥不 eager 起 kernel/HSG/CUI**：`_ensure_chatbox_bridge_standalone` → `ensure_bridge_standalone`（`:2822`）→ `ubridge.launch_detached`（`u0_bridge_standalone.py:488`）→ `run_guard`（`:1387-1520`）只构造 `SharedBridgeSupervisor` + 桥 spawn（`u0_http_bridge`）+ 可选 B7 worker 看护（`b7_guard_is_enabled` 默认关，ensure 未传）；无 kernel/HSG/CUI 调用。相应 `EUREKA_BRIDGE_ALLOW_COLD_START=1`/`EUREKA_KERNEL_ALLOW_COLD_START=1` 已在 ensure 前 `setdefault`（`:7027-7028`），与 lazy/prewarm 语义兼容。
- **端口/他例桥安全**：
  - `launch_detached:540-548`：guard pidfile 存在且 pid 活且 `_looks_like_guard` → `already_running`（不重复起 guard）；陈旧 pidfile 才删；`lock` 互斥（`:550-558`）。
  - `run_guard:1475-1482`：guard 启动先 `health_fn()`，已有健康桥 → `supervisor.attach()`（`_owned_bridge=None`，收养非 owned），否则 `spawn_initial()`；`spawn_initial:1084-1086` 若端口监听但 `/healthz` 不通 → `fail_loud`（不劫持/不复用），不双起。
  - `ensure_bridge_standalone:2864-2875` 有界等待（默认本次 `CHATBOX_BRIDGE_ENSURE_WAIT_S=20.0`，`launch_detached wait_ready_s=6.0`，`health_fn` 单次 5s 超时）→ 失败必在 ~26s 内返回并降级，不无限卡住。
  - 残留（文档已声明）：若端口上是历史 Cherry-spawned 健康桥，guard attach 为非 owned，之后其 hang 走 `skipped_occupied` 不杀（P3 保守）；需重启栈切换为 guard-owned 后才具备 owned-hung 自愈。

### 2.2 G — owned-hung 判定与安全（PASS，残留低）

- **严格身份**：`SharedBridgeSupervisor._owned_hung_identity`（`bridge_guardian.py:854-869`）要求 ∧：`_owned_bridge is not None`、`_proc_is_alive(proc)`（`poll() is None`）、sidecar 为 dict 且 `sidecar.pid == proc.pid`；否则返回 `no_owned_bridge/owned_dead/owned_pid_mismatch`。`_owned_bridge` 仅在 `_restart_once` spawn 成功后赋值（`:1040`）；attach/外部桥恒为 None（`run_guard:1476` attach）。
- **外来占口不杀**：`poll_once:1162-1187` 仅在 identity 成立时走 owned-hung；否则 `detect_occupied_no_health`（WARN，含 `owned=False/owned_pid/sidecar_pid/reason`）并返回 `skipped_occupied`，无 terminate。测试 `test_supervisor_foreign_occupied_never_killed`、`test_supervisor_owned_pid_mismatch_never_killed` 通过。
- **精确终止**：`_terminate_owned_hung_proc:871-873` → `_terminate_proc:362-376` 仅 `proc.terminate()` + `proc.wait(timeout=2.0)`，无按名/端口 kill；随后仅当 sidecar pid == owned pid 时清 sidecar（`:875-885`）。
- **P3 slow≠dead**：`poll_once:1154-1161` 首次/未达阈值只 `probe_miss` 并返回，不清/不杀；健康则 `_consec_miss=0`；`SHARED_MISS_THRESHOLD` 来自单点 `guardian_config.GUARDIAN_THRESHOLDS["bridge"]["miss_threshold"]="2"`（`guardian_config.py:58`，mtime 12-14 22:02，先于本批）。测试 `test_supervisor_single_miss_resets_and_no_action` 通过。`BridgeGuardian.probe_health_once`（`:472-488`）同语义（单 miss 仅 `probe_miss` WARN；健康清零；达阈值且 `_proc_is_alive` 才 True）；`_wait_proc:490-522` 按 `now_fn/sleep_fn` 周期探活，`stopping` 前后检查（`:497,508-509`）。
- **退避/熔断/停机/失败非静默**：`run:568-666` 对 `_OWNED_HUNG` 跳过 dead 归因但保留 env 禁用、`quiesced`（consec_fail≥阈值）、指数退避、`respawn_spawn_error`/`respawn_fail` ERROR 与 `consec_fail` 计数；respawn 失败后终止 failed proc 并 emit stderr tail/exit_code（`_restart_once:1057-1074`）。`stopping` 检查覆盖 `poll_once`/`_restart_once`/`_probe_alive`/`run`。
- **`_restart_once(reason='owned_hung')` 放行占用口检查的竞态审阅**：`_restart_once:1007-1031`：取锁 → `health_fn()` 二次确认（他例已起健康桥 → `already_healthy` + sidecar 修正，不重起）→ `_clear_stale_sidecar()` → `if port_listening_fn() and reason != 'owned_hung': skipped_occupied`。因此**健康外桥会被二次确认拦截**；残留竞态仅在「owned terminate 的 2s wait 超时/端口未即时释放」或「终止后瞬间被外来 HTTP 死进程占口」时，`owned_hung` 放行会尝试 spawn 第二个桥；该 spawn 若绑口失败会走 `respawn_fail` 被 terminate，**未发现会误杀外来进程**（无按名/端口 terminate）。记为残留低。
- **BridgeGuardian opt-in 调用方**：全仓生产调用点仅 `start_dev.py:6333-6336`（dedicated/自迭代分支）显式 `health_poll_interval_s=SHARED_POLL_INTERVAL_S(5.0)`、`miss_threshold=SHARED_MISS_THRESHOLD(2)`；其余唯一调用点是测试 `test_u0_log_bound_rotation.py` 未传新参（缺省 None = 旧行为零变化）。`start()` 单线程、`_start_thread` 单例守卫，无重复 terminate/双 respawn 路径。
- **strict 显式 base 保留**：`resolve_kernel_endpoint:1358-1365` prokaryon 分支返回 `(strict_base,'explicit')` / `(None,'absent')`；测试 `test_standalone_strict_keeps_explicit_base_even_before_kernel_healthy` 通过。

### 2.3 W — watchdog 等待人类语义（PASS，残留低/中）

- **识别可靠性**：`awaitingHumanOfState`（`EurekaAgentService.ts:6245-6249`）读 `/state` 既有可选轴 `suspend_kind==='question'` 或 `awaitingHuman/awaiting_human===true`；`reconcileTurnState:3012-3100` 中 terminal/idle/reclaimed 分支**优先**于 awaiting-human（`:3045-3063,3074-3091`），仅 `running/stopping`（`:3067-3073`）及未知 state（`:3093-3098`）命中 awaiting-human；relay 兜底 `kernelQuestionRelay.hasPendingForSession`（`:1367-1372`）。relay 登记仅 `question.v2.asked` 控制事件（`:3482-3486`），删除仅 reply/reject 成功（`:1479-1480,1501-1502`），并随 turn settle/abort/unsubscribe `clearSession`（`:2486-2489,2510,2519,2830,2979`）。全 main 源码检索未见第二条 question reply 路径（仅 `resolveKernelQuestionDecision`）；`parseKernelSessionStateData:6991-7021` 原样透传 `suspend_kind`。
  - **残留/误判边界**：
    1. 若核 `/state` 的 `suspend_kind=question` 在回答后未及时清除（核侧契约/刷新延迟）或 relay 条目因非 reply/reject 路径残留，`running` 期间会持续按 awaiting-human 抑制 slow 升级（掩盖真 slow）。当前代码路径未见会产生陈旧条目的第二条路径；属契约/边界残留而非已证实缺陷。
    2. `/state` 为 `idle` 且 `suspend_kind=question`（非契约常见形态；契约示例为 `busy/running/liveness=suspended/suspend_kind=question`）会落入 idle→`stalled` 分支，`waitThroughUnknown` 仍会周期性发 `root_pacing`（文案已中性化为“等待人类回答”，不再误称“内核不可观测”，不 kill）；与变更档“无 root_pacing”表述有边界差，记为低。
    3. `/state` 字段缺失且 Cherry 重启后进程内 relay 为空（假阴性）→ 回落原 busy 累计路径；但文案已中性化，不会误称“不可观测”，不 kill。
- **busyWindows 清零覆盖与竞态**：`resetWatchdogCountersOnProgress`（`:2476-2481`）在“任何新事件”（`:2864`）与“question replied/rejected 进程内通知”（`notifyKernelQuestionResolved:1480,1502` → listener `:2482-2485`）清零；awaiting-human 分支显式清零 `busyWindows/unknownStartedAt/unreachableRetries`（`:2768-2779`）；settle/abort/unsubscribe 注销 listener + clearSession（`:2510,2519,2830,2979`）。残留竞态：若 `runWatchdog` 已 await `reconcile/探树`，期间 reply 清零，恢复后 `busyWindows += 1`（`:2787`）可从 0 回升到 1；生产 `MAX_BUSY_WINDOWS=20`（`:150`）下不构成误升级，记为低。
- **文案/日志**：`emitUnknownEscalation:2573-2600` pendingHuman 路径内容“正在等待人类回答（…未卡死/未终止）”、日志“awaiting human answer (pending question)”；非 pending 内容改为“内核仍在运行但暂无新事件”（不再写“不可观测”），保留 `kernel slow/unobservable -> unknown` 日志语义（P3 回归不变）。测试 `watchdogAwaitingHuman` 4/4 与 `p3SlowIsUnknown` 3/3 通过。
- **区段/并发/hash**：当前 sha256 = `3053330D52EAEBFE4AF5F71AFB4F03F1ACB9B00167A1334B5BA51A4330C4F569`，与 W 变更档“改动后 GREEN”一致；mtime 15:41:16，复核期间无后续覆盖。`grep 2026-12-15` 显示 W 的 GAP-04/08 标注区段为 1397/2475/2573/2761/2862/3064/6241/6958，均落 `KernelQuestionRelay` / `subscribeTurn` watchdog / `emitUnknownEscalation` / `runWatchdog` / `reconcileTurnState` / `awaitingHumanOfState` / `ReconcileTurnDetail`，与 AY 授权区一致。**限制**：全仓（`.trae/documents`、`test_reports`）未找到与变更档基线 `858869A0…6629` 一致的快照副本，无法独立做逐行 diff 以绝对排除区段外改动；文件内另见同日 `W1b` 标注（:4565/4697/5319/7293，非本轮 GAP-04/08 标注），属先前/他批改动，无法由本轮基线归因；可独立证明的是 hash 与 W 声明 GREEN 一致、mtime 落在 W 工作窗口、相关回归全绿。记为证据边界。
- **RED 回退窗口**：W 变更档记录 RED 为对生产文件做“受控回退→恢复”，最终 sha 校验匹配 `3053330D…`；本复核当前文件 hash 即此值，且未观察到 RED 窗口遗留污染（测试全绿）。按只读约束本复核未改动生产文件复演 RED；已以静态反事实确认 4 个用例断言均钉真实可观测行为（旧行为下：busyWindows 递增/`busy-max` 发 root_pacing→用例1/2 红；旧文案“不可观测”→用例3/4 红）。
- **并发观察**：复核期间其他任务改动了 cherry 其他文件（`EurekaInstanceLauncher.ts` / `siSpawn.test.ts` 16:01，配置/测试 15:07–15:15）；`EurekaAgentService.ts` 本身未被覆盖。

### 2.4 保护面（PASS，边界）

- `public/**`：15:00 之后新增/修改文件数 = **0**。
- `u0_http_bridge.py`：mtime 15:03:55 / sha `6E1BC35F…`（早于 W 15:39/G 15:49 编辑窗；复核期间未变）；`u0_kernel_adapter.py`：14:45:13 / `306EFCC6…`（与事故勘察一致）。
- `vitest.config.ts`：2026-12-14 20:48:22（未改）。
- `.eureka/**`：15:00 后有 12 个文件被其他任务修改（Homura/anchor 工具与 rules 15:23–15:25、其他任务 anchor state 15:23/15:39、Homura prompt 15:51、anchor-chain closeout 16:07）；**无 G/W 工作窗口（15:39–15:51）内可归因于 G/W 的写入**。
- cherry `src/main`：G 编辑时刻（15:49–15:50）无任何 cherry 文件 mtime 命中 → G“零 cherry 改动”一致；W 仅 `EurekaAgentService.ts` 与新增 `__tests__/EurekaAgentService.watchdogAwaitingHuman.test.ts`（15:39/15:41）；其余 15:07–15:15 / 16:01 的改动来自其他任务（多开/SI 修复与红队测试）。

### 2.5 并发写 GAP（高，仅流程/验收条件）

- 现象：`start_dev.py` 在 G 完成后被另一活跃任务修改：首见 15:50:36 / 377327B / sha `6E966697…34530`；末见 16:00:46 / 377806B / sha `3D83D816…21C9`（+7 行，6944→7593 行差异为行号偏移）。变更档 `.trae/documents/20261215_模块0_黑盒深隔离按钮与启动修复.md`（status 修复中，15:58）把 `start_dev.py` 列为其 related_files，并写明 main() 早期写 `EUREKA_SELF_ITERATION` / SI 相关环境逻辑。
- 影响核验：复核在读到的**新版** `start_dev.py` 上 `py_compile` OK，G 两个新测试 13 passed（1.98s）；G 的 helper 与 `_startup_chatbox` 调用序列、`BridgeGuardian` 构造均在位未被覆盖。
- 判定：**无 hunk 语义冲突**，但 G 的交付文件 hash 在闭合后被改变且变更档未冻结 `start_dev.py` hash → 文件级闭合不可独立成立；主线程需协调 SI 任务与 G 的最终合流，并在双方收口后重跑 G 套件/冻结 hash。按任务约定记 **GAP（高）** 上报。

---

## 三、反事实验证（红先证有效性）

临时脚本：`C:\Users\jopsa\AppData\Local\Temp\opencode\verify_v2_counterfactual.py`（只读生产代码、fake 注入、不占端口不启进程；运行结果 6/6 PASS，exit=0）：

| 检查 | 结果 |
|---|---|
| ensure 成功（核匹配）→ `EUREKA_BRIDGE_EXTERNAL=='1'` | PASS |
| ensure 失败 → 不注入 external + `state.warning` 含 `bridge_standalone_unavailable` | PASS |
| ensure 成功但 kernelBaseUrl 不匹配 → 不注入 external + `bridge_kernel_mismatch` | PASS |
| **反事实**：monkeypatch 关闭 `_ensure_chatbox_bridge_standalone` 调用（模拟改前无 ensure 接线）→ `_startup_chatbox` order 仅 `['dispatch_prebuilt']` → 测试顺序断言失败、env 断言失败 | PASS（证明断言可红） |
| **反事实**：模拟 owned-hung identity 不可用（旧行为）→ 第 2 次 miss 返回 `skipped_occupied`，`terminate_calls==0`、`spawn==0` → `test_supervisor_owned_hung_terminates_and_restarts_once` 必红 | PASS（证明断言可红） |
| W 反事实（静态） | 旧实现：① pending question 下 `busyWindows` 递增达 MAX→发 `root_pacing`（用例1/2 红）；② 事件/reply 不清零（用例2 红）；③ 文案“不可观测”/旧日志（用例3/4 红）。用例断言均非恒真；按只读约束未改生产源码复演 RED。 |

---

## 四、测试独立复跑记录（均 ≤5min；经 `python -m pytest` 或 Python subprocess 调 `node.exe`）

1. **G 新增 + 主要既有套件**（`python -m pytest tests/test_bridge_guardian_owned_hung.py tests/test_start_dev_chatbox_bridge_standalone.py tests/test_bridge_guardian.py tests/test_start_dev_guardian_ensure.py modules/模块0_核适配层/test_bridge_guardian_config.py modules/模块0_核适配层/test_u0_bridge_standalone.py -q`）：
   → **49 passed in 33.77s**（含新增 `owned_hung` 6 例 + `start_dev_chatbox_bridge_standalone` 6 例）。
2. **G 新测试在并发修改后的 `start_dev.py` 上重跑**（同前两文件）：
   → **13 passed in 1.98s**；`py_compile` 三源码 OK。
3. **G 既有失败基线核对**（`tests/test_bridge_supervisor.py tests/test_r93_guardian_strict_bind.py tests/test_start_dev_chatbox_hsg.py modules/模块0_核适配层/test_u0_bridge_standalone_detach.py`）：
   → **34 passed, 8 failed in 6.03s**。失败项与归因：
   - `test_bridge_supervisor.py` ×3（如 `test_lock_busy_loser_backoff_no_spawn` 期望第 2 次 `probe_miss` 实际 `lock_busy`）与 `test_r93_guardian_strict_bind.py` ×2（`test_t1_transient_probe_failures_do_not_spawn` 期望 3 连失、第 2 次仍 `probe_miss`，实际 `restarted`）：测试仍写“3 连失”旧阈值；`guardian_config.py`（mtime 2026-12-14 22:02:25，sha `EEEA3324…F11B`）第 58 行 bridge `miss_threshold=2` → **改前既有失败**。
   - `test_start_dev_chatbox_hsg.py` ×3：仍断言 chatbox 调用旧 `_ensure_chatbox_hsg` helper；代码注释自 2026-12-04 起 chatbox 不再起 HSG → **改前既有失败**。
   - `test_u0_bridge_standalone_detach.py`：本批通过；单跑 `python -m pytest modules/模块0_核适配层/test_u0_bridge_standalone_detach.py -q` → **19 passed in 2.00s**（G 文档中的 1 例失败为合并导入顺序下的双导入函数身份 `is` 断言，属测试顺序依赖既有问题）。
4. **`tests/test_start_dev_startup_defects.py`** → **18 passed, 2 failed in 7.57s**：D1/D6 两例为既有（D6 为测试 lambda 不接受 `exclude_pids` 参数，D1 为 cleanup scope 断言），与 G 改动区（bridge ensure/guardian）无关。
5. **W 新测试 + 相关既有 8 文件**（Python subprocess `node node_modules/vitest/vitest.mjs run --project main --silent=true <8 files>`，含 `watchdogAwaitingHuman` / `p3SlowIsUnknown` / `d3WatchdogStateSource` / `w5WatchdogTreeExempt` / `wp4TerminalReconcile` / `kernelQuestion` / `m17StalledNoDeath` / `phase0WatchdogReclaim`）：
   → **8 files passed / 47 tests passed in 4.33s**（`watchdogAwaitingHuman` 4/4，`p3SlowIsUnknown` 3/3 等）。
6. **W 既有失败套件 `timing.test.ts`**：
   → **31 passed, 2 failed in 13.71s**；失败位于 `EurekaAgentService.timing.test.ts:638/655`，断言 `logger.error` 调用次数（get 0）。源码 `EurekaAgentService.ts:7680` 为 `logger.debug(...)`（注释明确 `wave-2A（2026-12-10）` 降级去噪）；`timing.test.ts` mtime 2026-12-12 11:35:48；W 改动区不含 7680 周边 → **改前既有无关失败**。
7. **新增测试独立结果**：W `EurekaAgentService.watchdogAwaitingHuman.test.ts` 单文件 → **4 passed**（5.2s，退出码 0）。

---

## 五、残余 / 需主线程转裁决或转他组处理

1. **【主线程协调/阻塞验收】`start_dev.py` 并发写**：G 完成后被 `20261215_模块0_黑盒深隔离按钮与启动修复`（status 修复中）于 16:00:46 修改（hash `6E966697…`→`3D83D816…`）。请主线程指定合并顺序，协调 SI 任务 owner，双方收口后重跑 G 新增套件并冻结 `start_dev.py` 最终 hash（当前 G hunk 完好、13 tests green）。
2. **【人类活测/重启后验证（G/W 均声明未做）】**
   - chatbox/lazy 重启后：日志应出现“chatbox 桥独立守护就绪…注入 EUREKA_BRIDGE_EXTERNAL=1”，Cherry app.log 不再“桥进程已 spawn”（仅 attach）；隔离实例注入桥挂起→连续 2×5s miss 后精确 terminate 并由 guard 重启、sidecar 刷新 pid；历史 Cherry-spawned 桥会被 attach 为非 owned，hang 时保守不杀（需重启栈切换 owned）。
   - 真实 pending question 30min+：不再出现 `kernel slow/unobservable -> unknown reason=busy-max` 与误导 toast；回答后 `busyWindows` 从 0 恢复计数。需核对真实 `/state` 是否携带 `suspend_kind='question'`（若缺，依赖 relay；Cherry 重启后 relay 丢失则退化为中性文案不误报）。
3. **【W 证据边界】** `EurekaAgentService.ts` 无基线快照可独立 diff（未找到 `858869A0…` 副本），W “仅 AY 区段”的区段外零改动无法被本复核绝对证明；文件内另有同日 `W1b` 标注区（4565/4697/5319/7293）非本轮 GAP-04/08 标注。如需强证，请 W 组提供基线快照或补 hash 清单。
4. **【G 残留】** owned-hung 重启前依赖 `sidecar.pid == owned pid`；若 hang 时 sidecar 已被删除/被改写，会退回 `skipped_occupied` 不复活（保守偏向不误杀，可接受但需知悉）；`_restart_once(reason='owned_hung')` 放行占口检查存在极窄竞态（terminate 未即时释口/他人 HTTP 死进程瞬时占口 → 一次失败 spawn，不误杀外进程）。
5. **【范围外】** 事故报告 GAP-05（f34e `transportHealth:{}` 永久抑制）另有任务 `20261215_模块0_f34e守卫传输接线与到期终止.md`（15:46）处理，本复核未覆盖；`u0_http_bridge.py` 15:03:55 的改动来自其他任务，本复核仅确认非 G/W 编辑窗口改动。

---

## 六、建议

**建议有条件接受 G 与 W 的功能改动**：
- 条件 1（G）：主线程协调 `start_dev.py` 并发写并在双方收口后复验/冻结最终 hash。
- 条件 2（G/W）：按既定流程做重启后人类活测/通道 B 验证（本复核按约束未启停栈、未跑真实桥/核/DB）。
- W 改动当前 hash 与 GREEN 一致、相关回归通过，可先接受；W 的 `/state suspend_kind` 真实字段与 relay 陈旧条目风险纳入活测观察项。

---

## 七、最终冻结复验（2026-12-15 16:43 本地）

> 角色：独立复核叶 V2（同前约束：只读生产代码、仅跑测试/读文件、不启停栈、不写业务文件）。
> 结论：**G 功能面 PASS（有条件）｜W PASS（有条件）｜GAP（高，并发写/冻结窗口不稳定）延续**。本次复验期间 `start_dev.py` 未再被修改、W 文件未变；但 module0 树仍存在其他活跃任务的并发写（16:34–16:40）。

### 7.1 最终快照（16:43:24 本地；BEFORE/AFTER 测试窗口一致）

| 文件 | mtime | size | sha256（前 16 位 / 完整见下） | 归属/判定 |
|---|---|---|---|---|
| `start_dev.py` | 16:00:46 | 377806 | `3D83D8165A175168…`（完整 `3D83D8165A175168E033D6FCB7FBDCBD2655416BE804EDD76266BFE7442221C9`） | 较上轮 `6E966697…` 已由 SI 任务（16:00:46）改；**本次复验窗口未再变化**；G hunk 完好（见 7.2） |
| `bridge_guardian.py` | 15:49:58 | 56853 | `39C456208F477273AE2EF7A6C829F5A8A2D1FE7CC89715FCD4DB5C371EF09A87` | G 文件未变 |
| `modules/模块0_核适配层/u0_bridge_standalone.py` | **16:37:52** | 68793 | `B3319E82C99D8B482FC38F8B2A33B13BE87FCF05A6ECC853A6B6759AEBFA2FFB` | **外部并发漂移**（上轮 15:50:40 / `9F3BA2F7…` / 1614 行；现 1643 行，+29 行）；G `resolve_kernel_endpoint` strict 显式 base 语义仍完好（见 7.2）；非 G 写入 |
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | 15:41:16 | 647799 | `3053330D52EAEBFE4AF5F71AFB4F03F1ACB9B00167A1334B5BA51A4330C4F569` | **与 W 变更档 GREEN 声明完全一致**；无并发覆盖 |
| `__tests__/EurekaAgentService.watchdogAwaitingHuman.test.ts` | 15:39:49 | 17213 | `73624BB69A971012…`（与 W 变更档 `73624BB6…` 一致） | 未变 |
| `tests/test_bridge_guardian_owned_hung.py` | 15:48:06 | 12683 | `92A2B8F43E4CF27973694795E2A33B0F67EF4E62C938353202087583BDFF196F` | 未变 |
| `tests/test_start_dev_chatbox_bridge_standalone.py` | 15:48:27 | 7306 | `451D846BC4C9CED35EDEB89FE7F5613A780EFC732A8BA2BBC50801C6213F85EA` | 未变 |

### 7.2 叶 G 改动完好性复核（在 `start_dev.py` 当前 hash `3D83D816…` 与 `u0_bridge_standalone.py` 当前 hash `B3319E82…` 上）

- `start_dev.py`：
  - `_ensure_chatbox_bridge_standalone` 定义在 `:6935`；成功条件核 `expected_norm` 匹配后才 `env['EUREKA_BRIDGE_EXTERNAL'] = '1'`（`:6998`）；失败/核不匹配分别走 `_chatbox_bridge_degrade`（`:6917-6932`，`state.warn('bridge_standalone_unavailable: …')`）与 `:6992`（mismatch 同样 warning，不注入 external）。
  - `_startup_chatbox` 在 `:7038` 调用 ensure，早于 `:7039-7042` 的 `_run_chatbox_prebuilt/_run_chatbox_dev` dispatch；两分支仍用 `dev_env = dict(env)`（`:7053` / `:7452`）透传。
  - 与上轮已验证的 `3D83D816…` 版本 hash 一致，语义未被并发改动破坏；本次未发现新改动。
- `u0_bridge_standalone.py`（外部并发漂移文件）：`resolve_kernel_endpoint` 现位于 `:1375-1403`，prokaryon strict 分支仍为 `:1390-1394`（显式 base 即使核未健康也返回 `(strict_base,'explicit')`；缺显式 base 返回 `(None,'absent')`），G 批注释 `:1388` 仍在；函数体与上轮一致；外部新增 29 行不改变该语义。G 新增测试通过（见 7.3）。
- `bridge_guardian.py`（G 另一改动面）hash 与上轮一致，未受外部漂移影响。

### 7.3 本次复跑结果（均 ≤5min）

1. `python -m py_compile start_dev.py bridge_guardian.py modules/模块0_核适配层/u0_bridge_standalone.py` → **OK**。
2. `python -m pytest tests/test_bridge_guardian_owned_hung.py tests/test_start_dev_chatbox_bridge_standalone.py tests/test_bridge_guardian.py tests/test_start_dev_guardian_ensure.py modules/模块0_核适配层/test_bridge_guardian_config.py modules/模块0_核适配层/test_u0_bridge_standalone.py -q`（在 16:39–16:40 漂移窗口内执行）→ **49 passed in 44.87s**（含新增 G 13 例）。
3. 外部漂移后再次聚焦复跑：`python -m pytest tests/test_bridge_guardian_owned_hung.py tests/test_start_dev_chatbox_bridge_standalone.py modules/模块0_核适配层/test_u0_bridge_standalone.py modules/模块0_核适配层/test_bridge_guardian_config.py -q` → **31 passed in 38.73s**（BEFORE/AFTER 快照 hash 一致，无文件漂移）。
4. W：`node node_modules/vitest/vitest.mjs run --project main --silent=true src/main/services/agents/services/__tests__/EurekaAgentService.watchdogAwaitingHuman.test.ts`（经 Python subprocess）→ **1 file passed / 4 tests passed in 2.74s（墙钟 4.6s，退出码 0）**。

### 7.4 外部并发漂移（与本批 G/W 文件无关，未修改，仅记录）

> 16:34–16:40 有一批跨 module0 的并发写（疑似 packaged 路径/根路径或 f34e 支线在收口）；module0 树在复验期间仍活跃，非 G/W 写入。下列文件未由本复核触碰。

| 文件 | 当前 mtime | 当前 sha256 | 上轮/先前基线 | 变更档/归属线索 |
|---|---|---|---|---|
| `modules/模块0_核适配层/u0_http_bridge.py` | **16:36:50** | `09FB24077F999F66DA8AA2D02338E5D269266829CD6F708EF8C1074A2F43D988` | 15:03:55 / `6E1BC35F…` | `.trae/documents/20261215_模块0_f34e守卫传输接线与到期终止.md`（16:37:49）明确记录“外部并发写（非本叶）：`u0_http_bridge.py` 16:36:50 后 `09fb2407…`”；非 G/W |
| `modules/模块0_核适配层/kernel_guardian.py` | **16:35:13** | `13785ABD53B55545B8829158BAB4F830FE5623AFA04C250513423EBB7DCBEF39` | 先前 `91aab524…`（f34e 文档记录） | 同上 f34e 文档记录“外部并发写（非本叶）：16:35:13 后 `13785abd…`”；非 G/W |
| `modules/模块0_核适配层/guardian_config.py` | **16:34:40** | `E46A5BC50E8E3E8FFA55F1C433B6871BD695BFCE8022A44B1C411293A59C6DE1` | 12-14 22:02:25 / `EEEA3324…` | 值域复核：`GUARDIAN_THRESHOLDS["bridge"]` 仍 `miss_threshold=2 / poll_interval_s=5.0`，`kernel=3`（语义未破坏 G）；归属未在近期变更档 related_files 单列（疑似并发打包/路径批）；非 G/W |
| `modules/模块0_核适配层/u0_kernel_adapter.py` | **16:40:31** | `70C29F3B7B291B7A0F4AAC481A8F504532FD5CB6EED9F6B0AF53F6A2DC479ED0` | 14:45:13 / `306EFCC6…` | f34e 文档 16:37 仍写未触碰；16:40:31 漂移发生在其后（外部并发写，非 G/W；本复核未触碰） |
| `modules/模块0_核适配层/f34_hang_guard.py` | 16:40:38 | `0304CE921E9954FC35A8376EF84B71D6551C69407F4E1A285F0894A46B899F73` | f34e 文档 16:37 记录 `70ec3af2…` 未改 | f34e 文档收口后仍被外部并发写（非 G/W，本批范围外） |
| `modules/模块0_核适配层/f34_eureka_guard.py` | 16:40:45 | `BE1E2D03AE890642607EE59FF637C2646891A3B390166418792FFDED51B51F00` | f34e 文档 16:37 记录 `9d026f4b…` | 同上（非 G/W，本批范围外） |
| `cherry-studio-v1.9/vitest.config.ts` | 2026-12-14 20:48:22 | （未变，43265B） | — | 未变 |
| cherry `src/main` 其他文件 | 16:24–16:34 | — | — | `.trae/documents/20261215_模块0_packaged路径与重定向修复.md`（16:38:02）等打包路径批（`bootstrap.ts`/`index.ts`/`portSpectrum.ts`/`BridgeProcessManager.ts` 等），**`EurekaAgentService.ts` 不在其中**（doc 16:37 亦记录其 mtime 外部漂移但 sha 一致，非该叶写入） |

- `public/**` / `.eureka/**` 本次未再扫描写入；上轮已确认 `public/**` 15:00 后零修改，`.eureka/**` 改动来自 Homura 等其他任务。
- 结论：上述外部漂移**不与 G/W 文件及 G/W 功能语义冲突**（G/W 三文件：`start_dev.py`/`bridge_guardian.py`/`EurekaAgentService.ts` 均未再变；`u0_bridge_standalone.py` 虽被外部改但 G hunk 语义与测试通过）；但 **module0 树仍在被并发写，任何“最终冻结”只能在主线程隔离其它活跃任务后成立**。

### 7.5 剩余风险与冻结窗口建议

1. **冻结窗口（可观测）**：本复核 16:41:51–16:43:24 窗口内 G/W 三核心文件 hash 稳定（`start_dev.py 3D83D816…`、`bridge_guardian.py 39C45620…`、`EurekaAgentService.ts 3053330D…`）；但 16:34–16:40 仍有他支线并发写 module0（`u0_http_bridge.py`/`kernel_guardian.py`/`guardian_config.py`/`u0_kernel_adapter.py`/`u0_bridge_standalone.py`/f34 两文件），**无文件锁保证之后不再写**。
2. **建议**：主线程在宣布本批完成前（a）确认并收口 `20261215_模块0_黑盒深隔离按钮与启动修复`（SI，16:00:46 改 `start_dev.py`）与 packaged 路径/f34e 等仍活跃任务；（b）在静默窗口重新执行本轮快照 hash + 两组测试（G 31/49 例、W 4 例）并冻结最终 hash；（c）若 `start_dev.py` 再被改，需重查 G hunk（helper `:6935` / env `:6998` / call `:7038`）并在报告中重签。
3. **对 G 的 `u0_bridge_standalone.py`**：外部 +29 行漂移虽测试通过，仍属 G 声明改后文件被第三方改动；若该支线尚未收口，请以其 owner 的收口结果为准并复核 `resolve_kernel_endpoint` 语义。
4. **原有残留不变**：W 的 `/state suspend_kind` 真实字段/relay 陈旧风险、in-flight `busyWindows` 竞态；G 的 owned-hung `_restart_once` 极窄占口竞态/sidecar 缺失不复活；真实栈活测（重启后）仍待人类/通道 B 执行；W 区段外零改动仍受“无基线快照”证据边界限制。
5. 本复核未触发任何进程启停/DB 访问/业务文件写入；仅新增本报告（§七 追加）与只读 hash/测试命令。
