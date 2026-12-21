# L1 独立复核 — Q1 cadence 不变式 + Q2 生产装配

- 复核角色：独立 L1 叶（与实现方无关；不采信实现方结论，自行读源码 / 自行跑数字）
- 目标源码：`modules/模块i_EurekaProkaryon/{session/execution.py, event/lease.py, event/store.py, session/model_runner.py, session/server.py, aep/shard_worker.py, aep/pool.py, aep/controller.py}`
- 只读仓库；唯一写入目录 = 本目录。未改 `execution.py` / 实现方测试 / 变更档，未 git，未起实例，未杀进程。
- 判定值：`FIXED` / `PARTIAL` / `NOT_FIXED` / `UNDECIDABLE`（本条为独立复核，最终四值见文末「结论」）。
- 所有断言标注：[已证实] / [推断] / [不可判定]。

---

## 0. 复算命令（原文）

```powershell
# 工作目录: D:\eureka_agent\modules\模块i_EurekaProkaryon
python "D:\eureka_agent\test_reports\f701a\lease_heartbeat_indep_20261126T164535Z\L1_cadence_wiring\sim.py" 2>&1 |
  Out-File -FilePath "D:\eureka_agent\test_reports\f701a\lease_heartbeat_indep_20261126T164535Z\L1_cadence_wiring\sim_out.txt" -Encoding utf8
```

- 原始输出：`sim_out.txt`（本目录，335 行；含每组逐 beat 时间序列 + SUMMARY）。
- 引擎：**真实 `event.lease.LeaseStore` + `event.store.EventStore(':memory:')`，注入 `clock_ms`**（`sim_out.txt` 首行 = `### ENGINE = REAL LeaseStore(clock_ms) (import ok)`）。token / `expires_at_ms` / `expires<=now` 过期判定全部走真实 `lease.py`，**不是**最小替身。
- 代码级时限：脚本内 `DEADLINE_MONO = +60s`，越界即 `SystemExit`；纯 Python，RSS 远低于 1GB，单次 <1s。

### 仿真语义（逐字对齐源码，未自创）

| 环节 | 源码锚点 | 仿真做法 |
|---|---|---|
| 准入 acquire，`expires0 = 0 + ttl` | `event/lease.py:79-80` acquire | 真实 `LeaseStore.acquire`，时钟置 0 |
| 心跳 beat 发生在 `t = k*interval`（`stop.wait(interval)` 周期） | `session/execution.py:1170` | beat 时刻 `round(k*interval*1000)` ms |
| 跳过条件 `now + margin < expires` 才 renew | `session/execution.py:1029` | 逐 verbatim 复刻在 driver |
| renew 成功当且仅当 `now < expires`（严格；`expires<=now` → STALE） | `event/lease.py:136, 271` | 真实 `LeaseStore.renew`（内部 `_assert_holder_token`） |
| 成功 renew：token+1、`expires = now + ttl` | `event/lease.py:137-144` | 真实 LeaseStore 行为 |
| 旧公式 `min(10, ttl/3000)` | 实现方 H1 声称的历史缺陷 | 参数化进 driver |
| 新公式 `max(0.2, min(10, ttl/3000, margin/2000))` | `session/execution.py:1165` | 参数化进 driver |
| stale 后旧代码线程 `return` 死亡 / 新代码计失败≥3 放弃 | `session/execution.py:1183-1187` | `on_stale='die'` / `'failcount'` |

### 仿真替代与局限 [已证实=局限本身]
- 不模拟真实线程调度的**抖动/延迟**（真实 `stop.wait` 只会晚醒、不会早醒）。为覆盖这一点，额外构造 E/E/F/G/H 组：人为加**正**延迟（jitter / 单次 stall），见 §2。
- 不模拟真实 sqlite/gateway HTTP 往返延迟（通常 ms 级，远小于 margin 余量；对结论无实质影响，但**不能替代**真实调度抖动）。
- 时钟为注入的单调量，非墙钟；能证明「公式本身」的 cadence 不变式，不能证明「真实开机后心跳永不掉」。

---

## 1. Q1 — cadence 不变式（数值 + 严格推理）

### 1.1 四组必需组合（`margin_ms=5000`）

**A) 旧公式 `interval=min(10, ttl/3000)=10.0s`，ttl=30000**

| beat | now_ms | action | token | expires_ms |
|---|---|---|---|---|
| 1 | 10000 | skip | 1 | 30000 |
| 2 | 20000 | skip | 1 | 30000 |
| 3 | 30000 | **STALE** | 1 | 30000 |

结论 [已证实]：**第一次 ttl 周期内 0 次成功 renew**；在 t=30000（=`expires`）尝试，`expires<=now` 判 STALE；心跳死亡；租约在无检查点介入下**过期**。

**B) 旧公式 `interval=min(10, ttl/3000)=10.0s`（被 10s 封顶；并非 100s），ttl=300000**

| beat | now_ms | action | token | expires_ms |
|---|---|---|---|---|
| 9 | 90000 | skip | 1 | 300000 |
| … | …(10000…290000 全 skip) | skip | 1 | 300000 |
| 30 | 300000 | **STALE** | 1 | 300000 |

结论 [已证实]：**0 次成功 renew**；续租窗口 `[295000,300000)` 内无 beat（beat 落在 290000 与 300000，300000 被右开排除）；t=300000 STALE；租约过期。
> 注：旧公式 `ttl/3000` 对 ttl=300000 得 100s，但被 `min(10.0, …)` 封顶为 10s；两档 ttl 结果同构（10s 间隔 > 5s margin）。

**C) 新公式 `interval=max(0.2,min(10, ttl/3000, margin/2000))=2.5s`，ttl=30000**

| beat | now_ms | action | token | expires_ms |
|---|---|---|---|---|
| 1–9 | 2500…22500 | skip | 1 | 30000 |
| **10** | **25000** | **ok** | **2** | **55000** |
| 11 | 27500 | skip | 2 | 55000 |
| 12 | 30000 | skip | 2 | 55000 |
| 20 | 50000 | ok | 3 | 80000 |
| 30 | 75000 | ok | 4 | 105000 |

结论 [已证实]：第一窗口 `[25000,30000)` 内 beat10 在 **25000**（左闭端点）成功 renew；此后每 25s 周期稳定续租（`success_times_ms=[25000,50000,75000]`）；无 STALE，过期=False。

**D) 新公式 interval=2.5s，ttl=300000**

| beat | now_ms | action | token | expires_ms |
|---|---|---|---|---|
| 1–117 | 2500…292500 | skip | 1 | 300000 |
| **118** | **295000** | **ok** | **2** | **595000** |
| 119 | 297500 | skip | 2 | 595000 |
| 120 | 300000 | skip | 2 | 595000 |

结论 [已证实]：第一窗口 `[295000,300000)` 内 beat118 在 **295000**（左闭端点）成功 renew；无 STALE，过期=False。

### 1.2 直接回答

> **新公式在 ttl=30000 与 300000 下，是否保证 `[expires-margin, expires)` 内至少一个成功 beat？**
>
> **是（理想时钟下，margin=5000）。** [已证实：源码 + 真实 LeaseStore 仿真]

**严格推理（不照抄实现方注释）：**

设窗口 `W = [a, E)`，`a = E - m`（`m = margin = 5000ms`，`E = expires`）。
- 触发 renew 的充要条件（`execution.py:1029` 取反）：`now + m >= E` ⟺ `now >= a`。
- renew 成功充要条件（`lease.py:271`）：`now < E`。
- ⇒ 一个 beat 在 `W` 内被尝试 ⟺ beat 落在 `W`；且 `W` 内 beat 必成功。故「保证」等价于「任一 `W` 至少含一个 beat」。

设 beat 网格间隔 ≤ `I`（本实现 `I = interval`）。取 `W` 内/其后第一个 beat `b`（即 `b = min{beat ≥ a}`）。上一个 beat 必 `< a`，相邻间隔 ≤ `I` ⇒ `b - a < I`（若 `a` 本身是 beat 则 `b-a=0`）。于是
```
b < a + I ≤ a + m/2 < a + m = E
b ≥ a
⇒ b ∈ [a, E) = W
```
即 `W` 内至少一个 beat，且距窗口左端 `< I = m/2`。∎

- 本实现 `margin_ms/2000.0 = (margin_s)/2` ⇒ `I = m/2 = 2.5s`（对 ttl=30000：`ttl/3000=10s`、`margin/2000=2.5s`，取 min=2.5s；对 ttl=300000：`ttl/3000=100s`、封顶 10s、`2.5s`，取 min=2.5s）[已证实 execution.py:1165 + 输出 interval=2.5]。
- `I = m/2` 满足 `I <= m/2`，且 `I < m` 严格成立 ⇒ 结论成立。
- 续租后重锚定：成功 beat 在 `b`，新 `E' = b + ttl`，新窗口 `[b+ttl-m, b+ttl)`；网格间隔不变仍 ≤ `I`，同一论证对每个窗口成立（且 `ttl >> m`，窗口分离）[已证实 by C/D 多周期续租]。

> 边界说明：实现允许 `I = m/2`（等号）。证明只需 `I < m`，故 `=` 也成立；仿真中 beat10=25000 恰落在左闭端点 `a=E-m` 也成功（`now+m>=E` 为真、`now<E` 为真），证实左闭右开窗口两端语义正确 [已证实]。

### 1.3 抖动 / 调度延迟安全余量（margin=5000, interval=2.5s）

`stop.wait(I)` 只会**晚醒**（`gap >= I`），不会早醒。记相邻 beat 间隔 `g_k = I + δ_k`（`δ_k >= 0` = 处理 + 调度 + sqlite/gateway 延迟）。

**判据（严格）：任一窗口 `[E-m,E)` 至少一个 beat ⟺ 所有相邻 `g_k < m`。**
- 证明：若某 `g_k >= m`，把窗口起点取在该间隙前一个 beat 之后即可构造一个无 beat 的 `m` 宽窗口（右开端点同样可排除）；反之若所有 `g_k < m`，设窗口 `W` 内无 beat，取 `W` 前最后 beat `b_prev`、`W` 后第一 beat `b_next`，则 `b_next - b_prev >= m`，与 `g_k < m` 矛盾。∎

量化（m=5000, I=2500）：
- 每周期延迟预算 `δ < m - I = **2500ms**`；即 **周期 `g < 5000ms`** 才安全。
- 「2 个 beat ≈ 5s」= 窗口跨 2 个 interval，恰可容忍丢掉约 1 个 beat 周期（2.5s）。**单次停顿使某相邻间隔 `g >= 5000ms`（等价于该 beat 额外晚 ≥2500ms，或整拍丢失）即进入不安全区**；具体某窗口是否真丢，取决于相位（见 F vs G/H）。

仿真实证（新公式 + 人为延迟）[已证实]：

| 组 | 延迟模型 | 间隔 g | 结果 | 窗口0 renew |
|---|---|---|---|---|
| E | 恒定 +2.0s/拍 | 4.5s < 5s | 27000 ok，3 次成功 | True |
| F | 恒定 +2.6s/拍 | 5.1s > 5s | 25500 ok（**相位侥幸**，仍 3 次成功） | True |
| G | 单拍 stall：25.0s 拍 +5.2s | 该间隔 7.7s | 30200 STALE→32700→35200，3 连败放弃，**过期** | False |
| H | 恒定 +5.0s/拍 | 7.5s | 30000 STALE→37500→45000，3 连败放弃，**过期** | False |

**何种延迟会击穿：**
1. **恒定/平均**延迟：`δ >= 2500ms/拍`（周期 ≥ 5s）→ 开始出现丢窗；H(g=7.5s) 干净击穿。
2. **单次停顿**：一次 `stop-the-world` / GC / OS 调度 / GIL 被长 CPU-bound 工具占住 ≥ ~2.5s，把窗口内的 beat 推到 `>= E`，即丢窗；G 实证（25s 拍被推 +5.2s 越过 E=30s）。
3. **相位依赖**：`g > m` 不必然每次都丢（F 仍侥幸成功），但**保证已作废**；只要某相位命中无 beat 的 5s 窗口即触发 [已证实]。
4. **不可自愈**：一旦某窗口整段丢失，首个 `now >= E` 的 renew 必 STALE（`expires<=now`，lease.py:271）；此后 `expires_at_ms` 仍在过去，后续 renew **持续 STALE**，新代码 3 连败后放弃（execution.py:1183-1187），心跳**不会**自行 re-acquire ⇒ 单次丢窗即对心跳致命 [已证实 G/H + 源码推理]。

---

## 2. Q2 — 生产装配（逐条 file:line）

### 2.1 链路（谁真正构造生产 `ExecutionService`）

| # | 事实 | file:line | 标签 |
|---|---|---|---|
| 1 | 进程入口 `main` 调 `build_runtime(config, json_data)` | `session/server.py:254` | [已证实] |
| 2 | `build_runtime` 定义；`Pool(pool_config, manage_processes=True, …)` | `session/server.py:114` / `:141` | [已证实] |
| 3 | 进程池 worker 命令 = `python -m aep.shard_worker` | `aep/pool.py:414-416` | [已证实] |
| 4 | 子进程 `Popen` 继承 `os.environ`（转发 `EUREKA_MODEL_RUNNER` / `EUREKA_PROVIDER_CONTRACT` / `DEEPSEEK_API_KEY`） | `aep/pool.py:418-428, 441-451` | [已证实] |
| 5 | shard 入口：`build_runtime(args.shard_id, config, build_runner())` | `aep/shard_worker.py:132` | [已证实] |
| 6 | shard `build_runtime`：`ExecutionService(port=…, controller=…, config=…, runner=runner)` | `aep/shard_worker.py:85-95`（`:91-92`） | [已证实] |
| 7 | 生产唯一的非测试 `ExecutionService(` 构造点 = 上面 `shard_worker.py:91`（其余全在 `test_*.py`） | grep `ExecutionService(` | [已证实] |

⇒ **生产的 `ExecutionService` 在 shard 子进程内，`runner` 来自 `build_runner()`**。

### 2.2 runner 是否非 None（决定心跳是否启动）

| # | 事实 | file:line | 标签 |
|---|---|---|---|
| 8 | `build_runner` 默认 `EUREKA_MODEL_RUNNER=active`；`legacy/off/0/none/disabled` → `return None` | `aep/shard_worker.py:71-73` | [已证实] |
| 9 | 有 `EUREKA_PROVIDER_CONTRACT` → `ModelRunner.from_provider_contract(...)`（非 None） | `aep/shard_worker.py:74-79` | [已证实] |
| 10 | 否则 `ModelRunner.from_env(env)` —— **永不返回 None**（无 key 也返回实例，`api_key=""`） | `aep/shard_worker.py:80`；`session/model_runner.py:291-301` | [已证实] |
| 11 | `from_env` 分支的 `_emit_runner_startup(..., skipped=True)` 中 `skipped=True` 是**硬编码**，含义 = 「走了 legacy `from_env` 路径 / 无显式 provider 契约」，**不表示 runner 为 None** | `aep/shard_worker.py:81`；`model_runner.py:291-301` | [已证实] |
| 12 | 无 key 时 `blocked_reason=getattr property` 返回 `"model_credential_missing"`（对象仍非 None） | `model_runner.py:367-373` | [已证实] |
| 13 | 心跳启动判据 `stop_beat = self._start_lease_heartbeat(sess) if self.runner is not None else None` | `session/execution.py:1113` | [已证实] |

⇒ **默认生产（`active`，无论有无 provider 契约/key）`build_runner()` 返回非 None ⇒ `self.runner is not None` 成立 ⇒ 心跳线程启动** [已证实]。
⚠ 补充（对「生产心跳是否运行」的影响）[已证实]：无凭据时 `_run_turn_model` 在入口即读到 `blocked_reason != None` → `_fail_model` 立即失败返回（`execution.py:1360-1364`），turn 极短 ⇒ 心跳虽启动但几乎立刻被 `stop_beat.set()`（`execution.py:1147-1148`）停掉，**不会产生有意义的持续续租**；只有存在可用凭据、模型调用真正进行（长调用/长工具阻塞）时，心跳才承担持续续租职责。`legacy` 模式（显式 `EUREKA_MODEL_RUNNER=legacy`，官方称仅供生命周期测试）→ runner=None → 不走心跳，走 `_run_turn_legacy` 的检查点续租（`execution.py:1117, 1341`）。

### 2.3 margin 一致性（LEASE_RENEW_MARGIN_MS vs 默认 vs 心跳传参）

| # | 事实 | file:line | 标签 |
|---|---|---|---|
| 14 | `LEASE_RENEW_MARGIN_MS = 5000` | `session/execution.py:45` | [已证实] |
| 15 | `_maybe_renew_locked(self, sess, *, margin_ms: int = LEASE_RENEW_MARGIN_MS)` | `execution.py:1017-1018` | [已证实] |
| 16 | 跳过判据 `now + margin_ms < sess.lease_expires_at_ms` | `execution.py:1029` | [已证实] |
| 17 | 心跳内 `margin_ms = LEASE_RENEW_MARGIN_MS`（=5000） | `execution.py:1164` | [已证实] |
| 18 | 心跳 beat 调 `self._maybe_renew_locked(sess, margin_ms=margin_ms)`（=5000，与默认一致） | `execution.py:1175` | [已证实] |
| 19 | 心跳 interval 用同一 `margin_ms`：`max(0.2,min(10, ttl/3000, margin/2000))` | `execution.py:1165` | [已证实] |
| 20 | `ttl_ms` 取 `config.lease_ttl_ms`（默认 30000） | `execution.py:1163`；`session/config.py:91` | [已证实] |

⇒ **`LEASE_RENEW_MARGIN_MS(5000)` = `_maybe_renew_locked` 默认 margin = 心跳 `margin_ms` = 心跳传参 `margin_ms`，四者完全一致** [已证实]。
⇒ 生产默认 `lease_ttl_ms=30000`、`margin=5000` ⇒ `interval=max(0.2,min(10,10,2.5))=2.5s`，与 Q1 的 C 组一致 [已证实]（`config.py:91` 默认 + `execution.py:1165`）。

---

## 3. 判定汇总

- **Q1 cadence 不变式**：新公式在 `margin=5000`、`ttl=30000/300000` 下，理想时钟内**保证** `[expires-margin, expires)` 至少一个成功 beat —— **成立** [已证实：严格证明 + 真实 `LeaseStore`（注入时钟）仿真 C/D 组]。旧公式（`min(10, ttl/3000)`）在 30s/300k 两档均**0 次成功 renew 且租约过期** [已证实 A/B 组]。
- **Q1 抖动余量**：安全区 = 所有相邻 beat 间隔 `< margin(5s)`，即每周期额外延迟 `< 2.5s`；单次 ≥2.5s 停顿（或整拍丢失）可使间隔 ≥5s 而丢窗，且丢窗后心跳**不可自愈**（3 连败放弃）[已证实 E/F/G/H + 源码]。
- **Q2 生产装配**：生产 `ExecutionService` 在 shard 子进程，`runner=build_runner()` 默认 `active` **恒返回非 None** ⇒ 心跳启动；`skipped=True` 非「runner=None」；四路 margin 全 = 5000 一致；`lease_ttl_ms=30000` ⇒ interval=2.5s [已证实：file:line 8–20]。无凭据时 turn 立即 blocked 失败、心跳短暂无持续续租 [已证实]。

**本叶结论：FIXED**（就 Q1 cadence 不变式与 Q2 生产装配两项的独立复核范围而言）。
- 未覆盖/不宣称：真实线程调度下的长期稳定（不在本轮仿真能力内，[不可判定]）；真实 provider 长调用实测（未起实例，按要求禁止）；`P` 级外部行为闭合（越级，不由本叶宣称）。

---

## 4. 未闭合项 / 回退点

- 未闭合：仿真不覆盖真实 OS 调度抖动与 sqlite/gateway 实际延迟（仅合成延迟 E–H 近似）；真实生产长调用需另做活测（本轮禁止起实例）。
- 回退点：若上级要求「真机抖动实测」，回退到 MDLT 通道 B 真实实例注入（非本叶权限）。
- 证据目录：`test_reports/f701a/lease_heartbeat_indep_20261126T164535Z/L1_cadence_wiring/`（`sim.py` / `sim_out.txt` / `RESULT.md`）。
