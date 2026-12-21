# Autoscale 中断根因调查报告（只读）

- **timestamp**: 2026-12-08 16:2x
- **issue_id**: 模块i-20261208-01
- **status**: 已完成（诊断结论 + 复现证据 + 方案；不写生产代码、不自闭合）
- **角色**: autoscale 中断只读根因调查叶（第二批④）
- **affected_modules**: ["模块i_EurekaProkaryon"]
- **证据目录**: `test_reports/search_contract/autoscale_interrupt_20261208_162357/`
- **性质声明**: 本报告为**诊断性复现**（isolated gateway + temp DB + 真实分片子进程），**非 MDLT 正式闭合证据**（未走 `test_entry_adapter.py`）。不宣称产品闭合。

---

## 一、结论（根因）

**这是默认配置下的产品缺陷，且影响真实用户，不只是测试。**

默认 adaptive autoscale 启动后：

1. `aep/pool.py:289-304 initial_n()`：adaptive 且 `target_shards=None`（默认）时
   `initial_n = max(min_shards, min(declared_target, max_shards-1)) = max(1, min(8, 7)) = 7`
   ⇒ **每次冷启动 7 个分片**。
2. `session/config.py:156-157`：`autoscale_enabled=True`、`autoscale_interval_ms=1000`
   ⇒ autoscaler **每 ~1s tick 一次**。
3. `session/server.py:167,175-176`：产品入口即
   `Autoscaler(pool, migrator=router.drain)` + `autoscaler.start(1.0)`。
4. 单个 prompt 后，turn 进入 `_BUSY`（`session/execution.py:2090-2110`）。
   tick 时 `active=1, n_current=7, capacity=7*16=112`，`occupancy=1/112≈0.0089 ≤ low_watermark(0.25)`。
5. `aep/autoscaler.py:357-361 evaluate()` ⇒ `scale_down`，`desired = max(1, min(1, 6)) = 1`（一步缩到 1）。
6. `aep/autoscaler.py:185 shrink_to()`：`keep = 前 target 个非 draining 分片`（target=1 ⇒ 只保留 `shard-1`），
   **其余全为 victim**；对 victim 上的每个 session 调 `migrator = router.drain`。
7. `session/router.py:2654-2662 drain()`：**若 `meta.state == _BUSY`，直接 `POST /session/{id}/interrupt`，
   不迁移、不等待、不 defer**，返回 `state=draining, handoff=False`。
8. `session/execution.py:3634-3700 interrupt()` → `_terminate_locked(sess, "interrupted", interrupt_id=...)`
   → `event/store.py:165-171 _terminal_cause()`：`reason=="interrupted"` 且 `interrupt_id` 存在 ⇒ **`cause="user_interrupt"`**。
9. `event/store.py:228-229 _enrich_terminal_v2()`：`executor_shard_id` 取自 `aep_lease` 行 ⇒ **`shard-N`**（N 为 victim 分片）。

**净效果**：冷启动默认 7 分片下，第一个短 prompt 若落在**非 `shard-1` 的分片**（默认 hash 放置，约 6/7 概率），
下一次 tick（≤~1s）触发 7→1 缩容，把该分片当 victim drain，`router.drain` 因 `_BUSY` 立即 interrupt，
产生 `session.terminal cause=user_interrupt / executor_shard_id=shard-N`（无模型调用）。
**且缩容最终以 `suppressed: sessions_remain` 收场，但 interrupt 的副作用已不可逆发生。**

> 一句话：**"安全缩容"（drain→migrate）对在飞 turn 实际是"drain→interrupt"**；
> `shrink_to` 在选 victim 时只看 `state=="terminal"` 走 migrate、其余一律 migrator，
> **没有"busy 则 defer"这一档**，而 `router.drain` 对 busy 的语义就是"立刻打断"。

---

## 二、复现证据

隔离装置：真实 `WriteGateway`（临时 DB）+ 真实 `aep.shard_worker` 子进程（临时端口）+ 合成 turn
（`EUREKA_MODEL_RUNNER=legacy`、`EUREKA_TURN_STEPS=1000/step=20ms`，无需真实 provider/模型）。
不触碰共享核 23336 / 桥。

### 2.1 命中复现（repro2_targeted.py，会话落在 victim 分片）

关键输出（`repro2_run.log`）：

```
initial shards=7 -> ['shard-1',...,'shard-7'] (shrink target=1 keeps shard-1)
  create[0] ses_hz557wjhpox4u2imepxf7ndd -> shard-6
chosen busy session=ses_hz557wjhpox4u2imepxf7ndd on VICTIM shard=shard-6
prompt status=202
state_before_tick=busy active_total=1 shards_now=7
terminal_before_tick=NONE
autoscale_decision: action=scale_down reason=low_watermark desired=1 current=7 occupancy=0.008928...
autoscale_run_once: action=hold applied=False result={"n_previous":7,"n_target":1,"n_current":7,
  "suppressed":true,"reason":"shrink_blocked:sessions_remain","migration_count":1}
state_after=terminal
terminal: {reason:"interrupted", cause:"user_interrupt",
  interrupt_id:"int_4yx4z3xmhsvvvlowfn4mx7cr", executor_shard_id:"shard-6", error_code:null}
```

⇒ **与现场报告一致**：`cause=user_interrupt`、`executor_shard_id=shard-6`（现场为 shard-4），无模型调用。

### 2.2 对照 A（repro.py，会话恰好落在 kept 分片 shard-1）

```
initial shards=7 -> [...]; placed_on=shard-1
state_before_tick=busy
autoscale_run_once: action=scale_down applied=True result={... "removed":6 ...}
state_after=busy  terminal=null
```

⇒ 会话落在 `shard-1`（被 keep 的分片）时**不被打断**——证明缺陷**条件化**：是否中招取决于
session 是否落在 victim 分片。默认 7 分片下约 6/7 会中招。

### 2.3 对照 B（repro.py，fixed 单分片 + 关 autoscale）

```
initial shards=1 -> ['shard-1']; state_before_tick=busy; autoscale skipped
state_after=busy; terminal=null
```

⇒ 固定单分片/关 autoscale 时正常——与现场"固定单分片后正常"一致。

### 2.4 复现脚本（证据目录内）

- `repro.py`：场景 A（默认 adaptive 7 分片）+ 场景 B（fixed 单分片对照）
- `repro2_targeted.py`：定向落在 victim 分片，命中 `user_interrupt`
- `repro_run.log` / `repro2_run.log`：原始运行日志

> 偏差说明：脚本用 `avail_probe=lambda: 20000` 把资源门排除在外，以隔离"占用率缩容"这一变量；
> 真实产品 `avail_probe` 读实际可用内存，但在 `avail≥6144` 时同样走占用率缩容分支、
> `avail<6144` 时走 `resource_guard:avail` 也缩到 min——**两条路都缩容**，缺陷不受此偏差影响。
> 真实产品由 1s 后台 `_loop` 自动 `run_once()`；脚本手动调一次 `run_once()`，语义等价（同一入口）。

---

## 三、影响面

| 维度 | 判断 |
|---|---|
| 默认配置 | **是**（`PoolConfig` 默认 adaptive/min=1/max=8/target=None；`autoscale_enabled=True`；interval=1000ms） |
| 真实用户 | **是**。冷启动即 7 分片；首个短 prompt 落在非 `shard-1` 分片即 ~1s 内被 interrupt。 |
| 触发条件 | 存在 `n_current > 1` 且某个在飞 turn 落在本次缩容的 victim 分片上，且 tick 时占用率 ≤ low_watermark。 |
| 反复性 | 首次 7→1 后稳定在 1 分片不再缩；但**每次扩缩（burst→回落）后再次缩容**都可能重演。 |
| 数据/一致性 | 非数据损坏；但**用户回合被静默打断**（`user_interrupt`），体验/正确性受损；且缩容报 `suppressed` 却已产生不可逆 interrupt，**诊断信号自相矛盾**。 |
| 仅测试？ | **否**。与 provider/模型无关（合成 turn 亦复现），真实模型回合同样会被打断。 |

---

## 四、修复选项（不改代码，只方案；逐文件）

> 根修方向：**缩容不得以"打断在飞 turn"为代价**。三种正交策略：defer（A）/ graceful（B）/ 收缩缩放面（C）。

### 选项 A（推荐主修）：活跃 turn 期间 defer drain/scale-down

- **思路**：`shrink_to` 选 victim 时，若某 victim 上存在 `pool.session_state(sid)=="busy"` 的 session，
  则**本次缩容整体 defer**（返回 `suppressed, reason=shrink_deferred:busy_session`），下一 tick 重试。
- **逐文件**：
  - `modules/模块i_EurekaProkaryon/aep/autoscaler.py` — `shrink_to()`（约 L203-255）：
    在选 `victims` 后、迁移前，遍历 `pool.sessions_on(victim)` 用 `pool.session_state(sid)`，
    命中 `"busy"` 即早返回 defer（不调用 migrator、不 remove）。**唯一必改文件。**
  - （可选）`aep/pool.py` — 若希望显式 API，可加 `has_busy_sessions(shard_id)->bool`（复用 `session_state`）。
  - 影响：`session/settings.py:204,276` 的 `shrink_to(...)` 同样受保护（共用同一函数）。
- **风险**：持续繁忙时缩容被持续推迟（内存/分片数维持高位）——可接受（缩容本为 best-effort）；
  极端长 turn 会推迟缩容，可后续叠加 B 的 grace 上限。
- **测试**：`aep/test_autoscaler.py` 新增：
  ① victim 有 busy session → `shrink_to` 返回 defer 且 **migrator 不被调用**（红先证：旧码会调用→interrupt）；
  ② victim 全 idle/terminal → 正常缩容；
  ③ e2e：busy + tick 后**无** `session.terminal user_interrupt`。
- **回滚**：单文件回退；或加 env `EUREKA_AUTOSCALE_DEFER_BUSY=0` 恢复旧行为。

### 选项 B：drain 前等待 turn terminal/grace（超时再强退）

- **思路**：缩容 drain 时对 busy session 先等待其自然结束（有界 grace，如 5-15s），
  期间 busy→idle 则正常 migrate；超 grace 仍 busy 才 interrupt（或 abort）。
- **逐文件**：
  - `aep/autoscaler.py` — `shrink_to()` 增加 grace 等待（有界 deadline + 可中断，遵守 §4.16 时间墙）。
  - `session/router.py` — `drain()` 增加 `mode="grace"/deadline_ms` 参数：轮询 `meta.state` 至 idle/terminal 或超时；
    默认行为不变（保持显式 admin drain 的即时语义）。
- **风险**：autoscaler 后台线程阻塞变长（须严格有界）；实现更复杂；grace 期间仍占资源。
- **测试**：busy→idle 在 grace 内 → migrate 无 interrupt；永不 idle → 超时后按策略（interrupt/abort）。
- **回滚**：`grace_ms=0` → 退回当前行为。

### 选项 C：默认/会话期固定分片，仅在空闲时 scale

- **思路**：① `evaluate()` 仅在 `active==0`（真正空闲）时允许 scale_down；或
  ② 改默认：`autoscale_enabled=False` 或默认 `min=max=1`（fixed），把弹性作为显式开启项。
- **逐文件**：
  - `aep/autoscaler.py` — `evaluate()` 增加 `if active>0 and action=="scale_down": hold`。
  - 或 `session/config.py:156` 默认 `autoscale_enabled=False`；或 `aep/pool.py initial_n()` adaptive 起始 = min。
- **风险**：丧失负载期弹性（吞吐/资源利用下降）；改默认值属产品行为决策，需人类定夺。
- **测试**：active>0 → hold；active==0 → 允许缩。
- **回滚**：配置/默认值回退。

### 选项 D（其他）

- **D1 选 keep 时优先保留含 busy session 的分片**：在 `shrink_to` 选 `keep` 时把 busy 分片排前，
  让缩容仍可移除纯空分片、避开 busy——可与 A 组合，减少 defer 频率。
- **D2 启动暖机/延迟启用 autoscale**：`server.py` 首轮 idle 后再 `autoscaler.start()`——只缓解冷启动首击，不解决反复缩容。
- **D3 `router.drain` 拆分语义**：新增"autoscale-safe drain"（busy 返回 defer 而非 interrupt），
  显式 admin drain 保持 interrupt——但改 `router.drain` 影响面大于 A，风险更高。

**推荐**：**A 为主修**（最小、单文件、直击根因、同时保护 settings 缩容路径）；
建议**叠加 D1**（keep 优先 busy 分片）降低 defer 频率；若需更强保证再上 **B** 的 grace 上限。
**C 属产品默认值决策**，由人类裁决；不建议作为唯一修复。

---

## 五、授权闸门包（需人类 [V]，逐文件）

> 本叶只读，**不写生产代码、不自闭合**。以下为待授权变更清单。

| # | 文件 | 变更 | 类型 | 验收 | 回滚 |
|---|---|---|---|---|---|
| 1 | `modules/模块i_EurekaProkaryon/aep/autoscaler.py` | `shrink_to()` 增加 busy-defer（victim 含 `session_state=="busy"` ⇒ defer） | 主修(A) | 单测：busy→defer 且 migrator 不被调用；idle→缩；e2e 无 user_interrupt | 单文件回退 / env 开关 |
| 2 | `modules/模块i_EurekaProkaryon/aep/autoscaler.py` | 选 `keep` 时优先 busy 分片（D1，可选） | 优化 | 缩容优先移除空分片 | 回退该项 |
| 3 | `modules/模块i_EurekaProkaryon/aep/test_autoscaler.py` | 新增红先证用例（旧码红、新码绿） | 测试 | 红→绿两跑 | 删用例 |
| 4 | （可选）`modules/模块i_EurekaProkaryon/session/router.py` | `drain()` 加 grace 参数（B） | 增强 | busy 在 grace 内 idle→migrate | `grace_ms=0` |
| 5 | （可选/需产品裁决）`modules/模块i_EurekaProkaryon/session/config.py` / `aep/pool.py` | 默认值调整（C） | 产品决策 | 见选项 C | 配置回退 |

**需人类裁决点**：
- 是否采纳 A 为主修（建议是）。
- 是否叠加 D1。
- 是否需要 B 的 grace（以及 grace 上限值）。
- 是否调整默认（C）——属产品行为变更。

**测试口径**：所有正式测试执行须经 `test_reports/_harness/test_entry_adapter.py`（本报告为诊断复现，非正式闭合）。

---

## 六、清理与边界确认

- 隔离复现自起的 gateway + 分片子进程：`stop_exec`/`pool.shutdown` + Windows Job Object(kill-on-close) 已清理；
  脚本 finally 删除临时 DB（含 -wal/-shm）。
- 复查 `python.exe -m aep.shard_worker`：仅剩 PID 25260，父进程 = 共享核 `server.py --port 23336`（创建于 15:48，早于本次复现 16:2x）
  ⇒ **属共享核，未触碰、未清理**。
- 未重启/未触碰共享核 23336、未触碰桥、未改任何生产代码/public/。

---

## 七、未闭合项 / 局限

1. 本报告为**诊断复现**，未走 MDLT 唯一入口，**不构成正式闭合证据**；正式修复验收需双通道（A 机械化 + B MDLT）经适配器执行。
2. `avail_probe` 在复现中被钉高以隔离占用率变量（已说明真实产品两条缩容路均触发）。
3. TOCTOU 微竞态：即使采用 A，busy 检测与 drain 之间仍有极小窗口；B 的 grace 可进一步收窄（未实测）。
4. 现场报告为 `shard-4`，本次复现为 `shard-6`（victim 取决于 hash 放置）——机制同一。

---

## 八、三项纪律召回记录（本叶逐节点）

- **节点：调查/复现/取证/报告**
- ① 翁法罗斯之环（M4-ringofamphoreus）：本叶为**只读调查叶**（非父中层主持）；按委派契约召回，未主持跨线修复拓扑，产物=本报告，证据=`test_reports/search_contract/autoscale_interrupt_20261208_162357/`。
- ② 石心十人（TSL / cross-branch-coordination）：执行"只读不约束他方资产"边界；未发起跨线停手/共识（本任务为单线只读调查），未触碰共享面。
- ③ lelouch（G0-zero-mask-meta-discipline-ritual）：按叶角色读 `references/leaf.md`；自建复现结论已显式标注为"诊断性、非正式闭合"，不自我宣告闭合，交上级/人类裁决。
