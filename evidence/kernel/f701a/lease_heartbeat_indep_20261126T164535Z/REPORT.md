# F701-a 租约心跳缺陷 · 独立复核 REPORT

- 角色：**独立复核者**（不属于实现方；不采信实现方结论，自行读源码 / 自行跑数值）。
- 时点（UTC）：2026-11-26T16:45:35Z（派发）→ 2026-11-26T17:03:05Z（收口）。avail 起始 11051MB、收口 9862MB（全程 ≥ 6144 硬门）。
- 写面：仅本目录 `test_reports/f701a/lease_heartbeat_indep_20261126T164535Z/`（含 L1/L2/L3 子目录 + 本体）。
- 边界：未改 `execution.py` / 实现方测试 / 变更档；未 git；未重启/杀共享核·桥；未起 dev 实例；未按名清场。单次执行均 ≤5min。
- 元纪律：本复核链每个节点（本体 + L1/L2/L3 三叶）均已显式召回 `G0-zero-mask-meta-discipline-ritual`（别名 Zero/lelouch），召回块逐字随委派下发。
- 复核方法：本体做静态判据 + 对叶产出做**独立复算/重跑**（sim 重跑、case2 重跑、实现方适配器证据直读），综合与最终裁定归本体。
- 标注体系：`[已证实]` / `[推断]` / `[不可判定]`。

---

## 0. 结论（四值 · 双口径）

| 口径 | 四值 | 含义 |
|---|---|---|
| **缺陷是否修好（运行时行为）** | **FIXED** | 长阻塞 turn 期间租约不再按 30s 过期、turn 正常终态。独立证实：静态不变式证明 + 真实 `LeaseStore`（注入时钟）仿真 + 生产装配链路 + **默认 TTL=30s / 32s 阻塞**的进程内真实组件探针（>30s 不丢租约）。 |
| **证据级 / 交付整洁度闭合** | **PARTIAL** | ① 新测试 `case2` 时序竞态 **flaky**（独立观测 1 失败 / 5 次执行，本体复跑 1 次通过）；② **默认 TTL=30s 臂默认被 skip**，且**适配器级证据只覆盖快臂（TTL=18s）**、默认 TTL 臂未入适配器；③ 本轮独立跑**心跳适配器 = BLOCKED（资源门 avail<6144）**；④ 心跳抖动 ≥2.5s 丢窗后**不自愈**（残留，见 §Q6）。 |

> **一句话**：核心缺陷（长 ≤-TTL 阻塞导致在飞 turn 被杀）已**真修好**（FIXED，独立可复算）；但**不宣称证据级闭合**（PARTIAL：flaky + 默认TTL未入适配器 + 抖动不自愈）。建议人工签收前补：修 case2 竞态、把默认TTL慢臂纳入常规/适配器级、加 renew-STALE 自愈或重 acquire。

---

## 1. Q1 —— cadence 不变式（核心）：**成立（新公式）；旧公式确失效**

### 1.1 静态判据（读源码推演）
- 续租触发（`_maybe_renew_locked`，`session/execution.py:1029`）：`if now + margin < expires: return` ⇒ 当 `now >= expires - margin` 才尝试 renew。
- renew 成功判据（`event/lease.py:271`）：`if expires_at_ms <= now: raise stale("lease expired")` ⇒ 成功窗口 = **`[expires - margin, expires)`**（左闭右开）。
- ⇒ 不变式要求：每个 `[expires-margin, expires)` 内至少一次 beat 成功。若 beat 周期 `I` 满足 `I < margin`，任一宽 `margin` 半开窗内必有 beat；本实现 `I = margin/2` 留 2 倍余量。
- 现公式（`execution.py:1165`）：`interval = max(0.2, min(10.0, ttl_ms/3000.0, margin_ms/2000.0))`，`margin_ms=LEASE_RENEW_MARGIN_MS=5000` ⇒ `margin/2000=2.5s` 恒胜出 ⇒ **默认 TTL=30000 与 300000 下 interval 均 = 2.5s**。[已证实]

### 1.2 可执行仿真（本体独立重跑，真实 `LeaseStore` + 注入 `clock_ms`）
命令（本体复跑，cwd=模块目录）：
```powershell
& D:\miniconda3\python.exe "D:\eureka_agent\test_reports\f701a\lease_heartbeat_indep_20261126T164535Z\L1_cadence_wiring\sim.py"
```
引擎 = 真实 `event.lease.LeaseStore`（`clock_ms` 注入，`lease.py:62`），token 轮换 + `expires<=now` 过期判定全走真实代码。**本体重跑输出与 L1 完全一致（SUMMARY 段）**：

| 组 | 公式 | ttl | interval | 首个窗口内成功 renew | 成功次数 | STALE | 过期 |
|---|---|---|---|---|---|---|---|
| A | 旧 `min(10,ttl/3000)` | 30000 | 10.0s | **否** | **0** | 1(在t=30000) | **是** |
| B | 旧 同式 | 300000 | 10.0s | **否** | **0** | 1(在t=300000) | **是** |
| C | 新 | 30000 | 2.5s | **是(t=25000)** | 3 | 0 | 否 |
| D | 新 | 300000 | 2.5s | **是(t=295000)** | 1 | 0 | 否 |
| E/F | 新 + jitter 2.0s/2.6s | 30000 | 2.5s | 是 | 3 | 0 | 否 |
| G/H | 新 + 单拍 stall 5.2s / 恒定 5.0s | 30000 | 2.5s | **否** | 0 | 3 | **是** |

**直接回答人类两问**：
- **旧组合 10s/5s @ TTL=30s**：beats=10/20/30。10s、20s 因 `now+5000<30000` 被跳过；30s 恰=`expires` ⇒ `expires<=now` 判 `EUREKA_FENCING_STALE`。**0 次成功续租、租约过期、心跳死**（旧代码一次失败即 `return`）。[已证实 A]
- **新组合 2.5s/5s @ TTL=30s**：beat 在 **t=25000**（窗口左闭端点）成功 renew（token 2、expires→55000），此后 50s/75s 稳定续租，无 STALE、无过期。[已证实 C]
- 严格论证（本体自证，不照抄实现方注释）：设窗口 `W=[E-m,E)`。`now∈W ⟺ now≥E-m ⟺ 触发 renew`；`now∈W ⇒ now<E ⇒ 成功`。取 `W` 内首个 beat `b=min{beat≥E-m}`，上一 beat `<E-m`、间隔 ≤I ⇒ `b < (E-m)+I = E-m+m/2 = E-m/2 < E` 且 `b≥E-m` ⇒ `b∈W`。故 `I≤m/2 ⇒ W 必含 beat`。∎
- **抖动余量 [已证实 G/H]**：`stop.wait(I)` 只晚醒。安全 ⇔ 相邻 beat 间隔 `< m(5s)`，即每拍额外延迟 `< 2.5s`。单次 ≥2.5s 停顿（GC/GIL/OS）或整拍丢失 ⇒ 丢窗；丢窗后首个 `now≥E` 的 renew 必 STALE、`expires` 停在过去 ⇒ 后续持续 STALE ⇒ 新代码 **3 连败放弃**（`execution.py:1183-1187`），且**不 re-acquire 自愈**。

**仿真局限 [已证实=局限]**：未模拟真实线程调度抖动（仅以 E–H 合成延迟近似）；不替代真机。真实 sqlite/gateway 往返（ms 级）远小于 margin。

---

## 2. Q2 —— 生产装配：**成立**

链路（本体与 L1 双查）：
1. `server.py:141` `Pool(..., manage_processes=True, ...)` → 分片为**子进程**；`aep/pool.py:414-416` worker = `python -m aep.shard_worker`。
2. `aep/shard_worker.py:132` `build_runtime(args.shard_id, config, build_runner())`。
3. `aep/shard_worker.py:91-92` `ExecutionService(..., runner=runner)` —— **生产唯一非测试 `ExecutionService(` 构造点**（repo 全树 grep 确认，其余全在 `test_*.py`）。
4. `build_runner()`（`shard_worker.py:61-82`）默认 `EUREKA_MODEL_RUNNER=active`；`ModelRunner.from_env()` **永不返回 None**（无 key 也返回实例，`blocked_reason="model_credential_missing"`）；`skipped=True` 只表示「走 legacy from_env 路径 / 无显式契约」，**≠ runner 为 None**。[已证实]
5. 心跳启动判据 `execution.py:1113` `if self.runner is not None` ⇒ 生产默认**启动心跳**。[已证实]
6. **margin 一致性**：`LEASE_RENEW_MARGIN_MS=5000`（`execution.py:45`）= `_maybe_renew_locked` 默认（`:1018`）= 心跳内 `margin_ms`（`:1164`）= 心跳传参（`:1175`）—— **四处全 5000，一致**。[已证实]
7. 默认 `lease_ttl_ms=30000`（`config.py:91`）⇒ interval=2.5s（与 §1.2 C 组一致）。[已证实]

**边界**：① 无凭据时 `_run_turn_model` 入口即 `_fail_model`（`execution.py:1360-1364`），turn 极短、心跳随即停，不产生持续续租（正常现象）；② `EUREKA_MODEL_RUNNER=legacy/off/...` ⇒ runner=None ⇒ 不起心跳、走 `_run_turn_legacy` 检查点续租（残留，见 §Q6-4）。

---

## 3. Q3 —— 测试有效性（红先证）：**部分有效 + 有缺陷**

| # | 判据 | 结论 | 证据 |
|---|---|---|---|
| 1 | RED 臂是否真切断心跳 | **消融成立；但「旧公式 RED」不能由现源码单独复现** | `_NoHeartbeatService` 覆盖 `_start_lease_heartbeat→None`（test:154-159），经 `execution.py:1113` 多态调用，心跳线程从未 start ⇒ 等价「无心跳」[已证实]。而「旧 cadence 失败」须**回退公式**（现源码 `:1165` 已是修复式）；实现方 RED 记录来自修复前（`B_tests.md:128-130` 自述切换旧公式 + `logs/red_first_run.txt`）——现源码上必须改码才能重现 [已证实]。 |
| 2 | GREEN 是否走生产路径 / 真实 LeaseStore | **是，可信** | `service.prompt`→`_start_worker`→`_run_turn`→`_run_turn_model`（test:296，execution:1113/1129）[已证实]；`_LeaseStorePort` 委托真实 `LeaseStore`（同 sqlite 行，token +1、`expires<=now` 真实，test:85-129/187-194）[已证实]。小瑕：`_LeaseStorePort.acquire` 丢弃入参 ttl，用构造期 ttl（本测两者一致，不影响）。`FakeEventPort` 只校验 active/token、不校验过期（测试足够，不可外推事件面生产）。 |
| 3 | 恒真断言 / skip 当通过 / 只测私有 | **有 1 flaky + 1 覆盖缺口 + 1 宽松断言；无纯恒真/无只测私有** | ① **默认 TTL 臂默认 skip**（`test:280-284` skipif）——「默认 TTL=30s 有效性」在默认跑**根本没覆盖** [已证实]；② **case2 flaky**（见 Q4）[已证实]；③ **case1 宽松**：仅要求中点 `expires>now & token>基线`（test:319-327），若心跳只续租一次（t≈15s→expires=33s>18.4s）即通过，**不能证明整段持续 beat** [已证实-算术]。 |
| 4 | 器械自检成立 | **成立；基线正确** | token 递增(:324)、expires 推后(:326)、`state_at_mid=busy`(:328，读路径 `state()` 会触发 reclaim，execution:2164，故能区分过期)、`terminal=completed`(:330)；基线取在 prompt 准入后(:298-300)，不把准入 acquire 误当心跳 [已证实]。假绿风险来自 #3 的「单次续租即过」，非基线。 |
| 5 | 快臂 TTL=18000 是否等价默认 TTL=30000 | **同失效机制成立；精确等价不成立** | 旧公式 @18000⇒6s、@30000⇒10s，均 `>margin 5s` ⇒ 同机制 [已证实]；但 margin 是绝对 5000ms 不随 TTL 缩放：快臂 interval/margin=1.2（仅高 1s，1s 抖动即可掩盖）、慢臂=2.0（高 5s）⇒ 快臂更贴阈值、更易偶发假绿 [已证实计算/推断抖动]。新公式两档均 2.5s ⇒ 等价。 |

---

## 4. Q4 —— 独立回跑（命令原文 + 计数）

Python=`D:\miniconda3\python.exe`（pytest 9.0.2），cwd=session，`-q -p no:cacheprovider`。开发迭代直跑如下；证据级经唯一入口 `test_reports/_harness/test_entry_adapter.py`。

| 文件 | passed | failed | skipped | errors | elapsed | 备注 |
|---|---|---|---|---|---|---|
| test_f701a_lease_heartbeat.py（默认，slow skip）run1 | 2 | **1** | 1 | 0 | ~58.5s | **FAIL=case2（terminal≠idle, test:377）flaky** |
| test_f701a_lease_heartbeat.py（默认）run2 | 3 | 0 | 1 | 0 | ~58.3s | 同命令 |
| test_f701a_lease_heartbeat.py（显式 `EUREKA_F701A_SLOW_DEFAULT_TTL=1`） | 4 | 0 | 0 | 0 | ~90s | **含默认 TTL=30s / block=32s 臂，通过** |
| test_f701a … -k ablation（**本体独立复跑**） | 1 | 0 | 0 | — | 18.71s | 本体 1 次通过 ⇒ 与 run1 合证**flaky（1 失败/5 次）** |
| test_r15_e12_lease_reclaim.py | 8 | 0 | 0 | 0 | 1.7s | |
| test_execution.py | 20 | 0 | 0 | 0 | 5.8s | |
| test_a1_model.py | 41 | 0 | 0 | 0 | 6.7s | |
| test_tx6_fencing.py | 1 | 0 | 0 | 0 | 1.8s | |

**适配器（唯一入口）**：`--mdlt-gate off --stall-s 0 --case-timeout-s 120 --whole-timeout-s 120`：
- r15e12 / execution / a1model / tx6（包装器）= **PASS**（rc=0）。
- **heartbeat = BLOCKED（`resource_avail_low`，28s）**——本轮并行叶致 avail 跌破 6144，**非产品红绿**；slow 臂直跑已覆盖（4 passed）。
- 说明：适配器过程码（BLOCKED/STALL/TIMEOUT）≠ 产品结论；产品计数以直跑为准。

**case2 flaky 根因**（本体+L2 一致）：`_reclaim_locked` 先置 `cancel/halt` 且 `state=_IDLE`（`execution.py:2142-2144`），随后 worker `ModelCancelled→_on_model_cancelled→_terminate_locked("interrupted")` 推进到 terminal；断言 `sess.state=="idle"`（test:377）恰取在 idle→terminal 之间 ⇒ 时序竞态。证据：失败轮 `case2_ablation_*.json` 捕获 `state_after_reclaim=idle`，断言随后读到 `terminal`。**产品语义（reclaim 后最终 idle 还是 interrupted-terminal）本身需裁决**，但测试断言对该竞态不稳定。

---

## 5. Q5 —— 历史矛盾复核：**断言1 成立；断言2 PARTIAL；附加审计不要命**

断言1「成功续租 token 增长只在检查点、不在 10s 节拍」→ **成立 [已证实]**：
- 抽样 2 个默认 TTL=30000 的 f38-b run（`w38b2` 47turn/23 reclaim、`w39b` 29turn/17 reclaim，均自带原始 token 序列，选样依据=默认 TTL 臂 + 有逐会话 fencing 序列）。
- 原始 sqlite 逐会话重建 fencing 递增：**15 次「成功续租」（非 prompt、非 reclaim）全部挂 `message.assistant`（检查点），偏移 ~25–30s / ~55–59s；无一次在 +10/+20s 节拍**。示例：`ses_hmx…` t=57.025s (+25.397)、`ses_uaq…` +29.465/+58.979、`ses_5rd…` +25.349。少数≈29.9s 实为 TTL 到期点（非 10/20 节拍）。
- 机制互证：旧心跳 interval=10s、margin=5s ⇒ beat 在 +10/+20 被跳过、+30 命中到期点 STALE ⇒ **结构性无法成功续租**，与账本一致。

断言2「核启动晚于 execution.py mtime、且用 repo 源码非冻结副本」→ **PARTIAL**：
- repo 非冻结副本 **[已证实]**：launcher `driver/w5a_launch_prokaryon.py:27/99/102` 直载 repo `session/server.py`、cwd=repo、8 run `server_sha256` 一致、PID 各异、无 `_freeze` import。
- 「晚于 mtime」**[推断-强/行为反证已证实]**：对**当前** mtime（16:32:06Z，修复后）**不成立**（run 在 12:05–15:22Z 更早）；对 **pre-fix** mtime（实现方记 17:49:23 本地）成立。行为反证：`ses_juyfhl…` 在 busy 后**精确 +30.1s 被杀、无任何 2.5s 级救活** ⇒ 确跑 pre-fix 代码。
- 结论：真实意图「H3 旧实例排除」成立；「晚于 mtime」两半不同值 ⇒ PARTIAL。

附加审计（证据目录名 16:19:50Z 早于 exec mtime 16:32:06Z）→ **不要命**：16:19:50Z 是**派发/命名**时刻；RED 首跑 16:29:13Z、修复 16:32:06Z、GREEN 16:33:16Z+、回归至 16:36:26Z 均在其后 ⇒ **非「REPORT 后偷改码」**；审计期 mtime 未变 ⇒ GREEN 执行字节=当前字节。改进项（非阻断）：证据宜补 `execution.py` sha 快照。

---

## 6. Q6 —— 残留面（仍可能让活跃 turn 租约过期）：produce 结论 **不降级总判定，但列明**

1. **心跳抖动/停顿 ≥~2.5s 丢窗后不自愈** [已证实 G/H+源码]：`stop.wait(I)` 只晚醒；相邻 beat 间隔 ≥5s 即可丢窗；丢窗后 `expires` 停在过去 ⇒ 后续 renew 持续 STALE ⇒ 3 连败放弃（`execution.py:1183-1187`），**不 re-acquire**。触发：GC/stop-the-world、GIL 被 CPU-bound 占、OS 调度抖动、进程短暂冻结。file: `execution.py:1170,1175,1183-1187`；`lease.py:271`。
2. **持 `sess.lock` 的长操作饿死心跳** [已证实-推断]：心跳 renew 在 `with sess.lock`（`:1171`）；任何持锁 >~2.5s 的路径（append 在锁内、gateway HTTP 抖动、磁盘 stall）会延后 beat。当前长阻塞（provider `chat` `:1384`、`dispatch_tool` `:1419`）在锁外，故非主因，但非零。
3. **TTL 配置错配** [推断]：interval 由 `self.config.lease_ttl_ms` 推导（`:1163`），实际 LeaseStore TTL 由 gateway 构造（`server.py:_start_inline_gateway(config.lease_ttl_ms)`）。若走**远程 gateway**（`EUREKA_GATEWAY_WRITE_URL`）且其 TTL < shard config TTL ⇒ interval 偏大可能仍过期。默认两者均 30000，无碍。
4. **`runner is None`（legacy 模式）→ 无心跳** [已证实]：`:1113` 起心跳以 `runner is not None` 为前提；`EUREKA_MODEL_RUNNER=legacy/off/...` 走 `_run_turn_legacy` 仅检查点续租。生产默认 active。
5. **墙钟回拨** [推断]：`lease.py:50/271` 用 wall clock；系统时钟倒退 >margin 会使活跃租约瞬间判过期（既有设计）。
6. **进程挂起/冻结 >TTL** [推断]：SIGSTOP/OS 挂起/长 GC 暂停错过窗口（分布式租约固有边界）。
7. **回收依赖读路径** [已证实]：`state()`(`:2164`)、`list_sessions`(`:2171`) 触发 reclaim；一旦心跳因上述任一原因死亡，任何 GET 都会 reclaim 并杀 turn（缺陷链依旧存在，只是被心跳规避）。

**降级判断**：以上 1 是真实鲁棒性缺口（需 ≥2.5s 抖动且相位命中），2/5/6 为环境/既有设计边界，3/4 为非默认配置。**均不使「正常长调用/长工具阻塞」重新触发原缺陷** ⇒ 运行时判定维持 FIXED；但因 1（不自愈）与 flaky 测试，证据级维持 PARTIAL。

---

## 7. Q7 —— 端到端：**全实例 BLOCKED；诊断级进程内探针 PASSED**

- **全隔离 dev 实例**（独立端口/env + fake provider + CDP，造单回合阻塞 >35s）= **BLOCKED（理由）**：需 dev 栈/CDP（≈2.6GB/台）+ fake provider/arms，启动峰值可能导致单次 >5min、且触及共享面协调风险；本窗（禁重启共享核/桥）不做。**不以「看起来对」补位。**
- **诊断级进程内探针 = PASSED（非正式 MDLT）**：复用真实 `ExecutionService`+真实 `EventStore/LeaseStore`+真实 `AepController`，**默认 TTL=30000、block=32s（>30s）**，GA 臂 4 passed（含 `ttl-30s-default`），观测租约不过期、`terminal=completed`、`idle_reclaim_events=0`。**与正式 MDLT 的区别**：非 CDP/UI、无 recipe/manifest、慢臂未走适配器（实现方适配器 PASS 仅覆盖快臂 TTL=18s；本轮 heartbeat 适配器 BLOCKED）。与缺陷条件（阻塞>TTL）等价，仅 32s vs 35s（同为 >30s）。

---

## 8. 实现方「夸大 / 漏项」判定（独立核读其 `lease_heartbeat_review_20261126T161950Z/`）

- 「**已修复**」—— **实质准确**（核心机制独立证实）。未见编造缺陷：其根因（心跳 cadence 与 margin 不自洽）与人类陈述（观测上「续租只在检查点」）一致——因心跳存在但结构性从不成功，故成功续租只落在检查点；非「另造缺陷」。
- 「**适配器证据级 PASS 1/1**」—— **技术真实但范围夸大**：
  - 其 `adapter_runs/` 实有 **3 次** heartbeat 尝试：`…003316Z` **BLOCKED**（`whole_timeout 300>120` 未带 `--approved-overrun`）、`…003321Z` **STALL**（`stall_s=30` 无输出）、`…003419Z` **PASS**（`stall_s=0`，wall 90.37s）。REPORT 仅引 PASS 那次、未披露前两次 [已证实直读 summary.json]。
  - 该 PASS 跑的是**文件直载（快臂 TTL=18s，3 passed/1 skipped）**；**默认 TTL=30s 臂被 skip、未入适配器** ⇒ 「证据级 PASS」**不含默认 TTL 场景**，而默认 TTL 恰是缺陷场景。属**覆盖范围夸大**（非伪造：PASS 本身 rc=0 真实）。
- 「**GREEN 3 passed / 1 skipped**」—— 真实，但 **skipped 的正是默认 TTL=30s 慢臂**；默认 TTL 另有直跑（slow 4 passed），却未达适配器级。
- **漏项**：未披露 `case2` 时序 flaky（本体独立 1/5 失败）；其 RED 里 case2 恰好通过，故未察觉。Q3 残留清单（legacy/锁/renew 延迟/墙钟/可观性/冻结）其 REPORT 已较诚实列出。

---

## 9. 证据索引（本目录）

| 路径 | 内容 |
|---|---|
| `L1_cadence_wiring/RESULT.md` / `sim.py` / `sim_out.txt` | Q1 静态证明 + 真实 LeaseStore 仿真（本体已复跑一致）；Q2 逐条 file:line |
| `L2_tests/RESULT.md` / `raw_*.txt` / `adapter/` / `wrappers/` | Q4 直跑原始输出与适配器证据；Q3 逐条判定 |
| `L3_history/RESULT.md` | Q5 断言1/2 + 附加审计（原始 sqlite 摘录 + 复算命令） |
| `REPORT.md`（本文件） | 本体综合 + 独立复算结论（§1.2 本体重跑、§4 本体 case2 重跑、§8 本体直读实现方适配器 summary） |

## 10. 复算命令（一跳）

```powershell
# Q1 仿真（本体已重跑，输出一致）
& D:\miniconda3\python.exe "D:\eureka_agent\test_reports\f701a\lease_heartbeat_indep_20261126T164535Z\L1_cadence_wiring\sim.py"
# Q4 新测试（默认；本体已跑）
Push-Location "D:\eureka_agent\modules\模块i_EurekaProkaryon\session"; & D:\miniconda3\python.exe -m pytest "test_f701a_lease_heartbeat.py" -q -p no:cacheprovider; Pop-Location
# Q4 case2 单跑（本体已跑 1 次通过）
& D:\miniconda3\python.exe -m pytest "test_f701a_lease_heartbeat.py" -q -p no:cacheprovider -k "ablation"
# Q4 默认 TTL 慢臂（>30s）
$env:EUREKA_F701A_SLOW_DEFAULT_TTL="1"; & D:\miniconda3\python.exe -m pytest "test_f701a_lease_heartbeat.py" -q -p no:cacheprovider
# Q8 实现方适配器三跑证据
Get-ChildItem "D:\eureka_agent\test_reports\f701a\lease_heartbeat_review_20261126T161950Z\adapter_runs" -Recurse -Filter summary.json | % { "$($_.FullName)"; (Get-Content $_.FullName -Raw | Select-String '"(adapter_status|reason)"\s*:\s*"[^"]+"') }
```

## 11. 三值交接

- **(1) 工程过程**：本体静态判据 → 并行派 L1/Q1Q2、L2/Q4Q3、L3/Q5（召回块逐字下发、各自独立写面）→ 本体独立复算（sim 重跑、case2 重跑、直读实现方适配器 summary）→ 本体做 Q6/Q7 与综合裁决。
- **(2) 交接状态**：Q1–Q5 已给结论；Q6 残留已列；Q7 全实例 BLOCKED/诊断探针 PASSED；Q8 夸大判定完成。
- **(3) 最终结果**：**运行时缺陷 = FIXED（独立可复算）；证据级/交付 = PARTIAL**。不宣称全局闭合；建议人工签收前补 §0 四项。
