# E15 · B4_ROLLOUT_W81 — 架构改为 B4（独立进程学习）· 产品落地接线

> **性质 / claim 上限**：`model-conditional`，真实产品路径实测。**不宣称**产品可用 / 已闭合。
> 三值口径：**已确认 / 未闭合 / 当前不可判定**（逐项标注，不压扁）。
>
> **召回（逐字）**：`G0-zero-mask-meta-discipline-ritual`（显式调用，中层 ref）＋ `M4-ringofamphoreus`（本支线授权写模块0/14 + `start_dev.py`；涉共享核/桥只读、不重启）＋ `cross-branch-coordination`（TSL：共享面只读；起自身实例前登记）。
>
> **人类裁决（2026-12-02，W81）**：架构改为 **B4（独立进程学习）**，产品全面落地接线。
>
> **上游**：`E14/THREAD_ARCH_W72E.md`（B4 bench 设计与数据）、`E14/DEFAULT_ON_W76.md`（默认 F1-v2）、`E14/FIX_BASELINE_PREFIX_W79.md`（step 打点前缀）、`E12/WIRING_F1_W64.md`（F1 接线）、`E14/LIVE_E2E_W75.md`（B3 活体线程）。
>
> **唯一入口**：`test_reports/_harness/test_entry_adapter.py`（`rc ≠ 结论`；run-scoped 证据）。

---

## §0 交接摘要（三段）

- **(1) 工程过程**：读五份上游 → 新增 B4 包（共享内存环 + 双缓冲 q 快照 + 学习进程 + 看护）→ `producer` 增 `f1_arch`（b4/b3/inline）并默认产品 b4 → `u0_cui_producer --f1-arch`（默认 b4）→ `start_dev` 默认 b4 + `--cui-arch` 透传 → 11 对单元红先证 → 真实栈 adapter 正式取证（`PASS`，42.18s）→ 8/8 红先证。
- **(2) 交接状态**：`未闭合`（实现 + 自检 + 真实栈 adapter PASS；**人类闭环 / 产品侧最终验收未做**；三值残余见 §9）。
- **(3) 最终结果**：产品默认 `arm=F1-v2 / arch=b4`；真实 agent 回合产生 **3 次决策 + 3 个 `step:` 打点**（`arm_id=F1-v2`）；B4 学习进程 `published=true / errors=0 / snapshot_version=6`；固定点不减；adapter `PASS`（`case_verdict=PASS`，无 conflict）。证据 `test_reports/f38/f38b_w81_b4/20261201T182110Z/`。

---

## §1 目标架构（B4）

```
[决策进程: producer / 模块0]                 [学习进程: cui learner / 模块14]
  每核步: 读 q 快照(双缓冲,版本栅栏) → p → Bernoulli
  热路径: 零锁(数据面) / O(1)                消费特征事件(SharedRing, IPC)
  写特征事件 → 共享内存环                     更新 Hawkes / Beta 后验
                                             发布 q 快照(版本+原子指针)
```

B4 = W72-E 四维打分推荐架构（`E14/THREAD_ARCH_W72E.md §4.1`：解耦架构中唯一同时拿到最高有效决策吞吐 + 100% 学习覆盖的形态，因为它把学习放到另一进程/另一核，真正绕过 GIL）。本任务把它从 bench 器械产品化。

---

## §2 B4 包（新目录 `cui/f1/concurrency/b4/`）

| 模块 | 职责 |
|---|---|
| `shared_ring.py` | 跨进程 SPSC 无锁环：`RawArray('i')` 载荷 + `RawValue('q')` head/tail；**先存载荷后发布 head**。数据面 push 零 Python 锁。 |
| `q_snapshot.py` | 双缓冲 q 表（两个 `RawArray('d', 60)`）+ 每缓冲单调版本 + 原子 `active` 指针 + 全局 `seq` + `published` 标记。**写非活动缓冲 → 写版本 → 翻转 active**；读侧版本栅栏，失败重试，超限抛 `TornSnapshotError`。 |
| `codec.py` | 观测编码 `code = bucket_id*2 + hit`；`bucket_id_from_features` 不建字符串/元组（O(1)）；`feature_for_bucket` 复用冻结只读特征表。 |
| `learner_process.py` | 子进程入口 `run_learner`：阻塞等 OS 管道唤醒（有界超时），批量 drain → `policy.observe` → 全桶重算 q → 发布快照；心跳计数 + 错误计数；停机时最终 drain + 落盘策略快照。 |
| `process_learner.py` | 决策侧 `ProcessLearner`（spawn / 心跳 / 崩溃重启 / 关闭 / 读 q）+ `B4PolicyView`（冻结接口形状，`p()` 读 q 快照）+ 错误族。 |

**q 一致性**：`q[bucket] == policy.p(该桶代表特征)`（`compute_q_table`），决策侧 `B4PolicyView.p(features)` 用同一 `bucket_id_from_features` 索引 —— 两侧对同一桶的 `p` 逐点相等（`§8 Pair1` 编码对账；真栈 `learner errors=0`）。

---

## §3 内存序 / 可移植性（诚实边界）

- 环的「先存载荷后发布 head」与双缓冲「先写缓冲后翻转指针」依赖 **x86-64 TSO 的 store-store 顺序**（`RawArray`/`RawValue` 自然对齐读写原子）。
- **不可移植**：ARM/POWER 等弱内存序需显式 release/acquire 屏障，或退回 `multiprocessing.Queue`（安全但更慢）。移植到非 x86 主机**必须**替换 `shared_ring.py`/`q_snapshot.py` 的发布原语。
- 语义上仍非强一致：决策侧读到的是「最近一次已发布快照」；学习侧按唤醒周期（默认 50ms）重发布，故 q 最多滞后一个唤醒周期。对缓慢变化的 Beta-Bernoulli 后验可接受，**非逐步强一致**。

---

## §4 进程看护（spawn / 心跳 / 崩溃重启 / 关闭）

- **spawn**：`ProcessLearner.__init__` 创建共享原语后立即 `mp.Process(daemon=True)`；Windows spawn 复用父 `sys.path`，子进程按模块名重导入 `run_learner`。
- **心跳**：子进程每循环 `heartbeat += 1`（`RawValue('q')`）；父侧 `_ensure_alive` 检测心跳陈旧（默认 `heartbeat_timeout_s=10`）或进程死 → 受控重启（`max_restarts` 默认 3）。
- **崩溃安全唤醒**：唤醒用**单向 `multiprocessing.Pipe`** + `RawValue('b')` stop 标志，**不用 `multiprocessing.Event`**——硬 `terminate()` 子进程可能留下 semaphore 未释放，会让父侧 `Event.set()` 永久阻塞（本轮实测踩到并已根修）。
- **禁忙循环**：子进程阻塞在 `Pipe.poll(timeout)`（有界 50ms），有数据才 `pop_batch(32)` 批量更新；无数据时 CPU 空闲。
- **关闭**：`close()` 置 stop 标志 + 唤醒 + `join`；超时再 `terminate` 自身子进程；只按自身 `mp.Process` 句柄，**不按名/树杀**。
- **重启恢复**：重启优先载入 `b4_learner_snapshot.json`（子进程周期性落盘，默认每 2048 更新 + 正常停机），否则用初始快照；共享 q 缓冲跨重启保留最近发布值。

---

## §5 回退 / fail-closed

| 状态 | 决策侧行为 | 判据 |
|---|---|---|
| 子进程存活 | 读当前（最新）q | `is_ready=True` |
| 子进程死 + 存在**学习侧发布过**的快照 | **回退到最近快照**继续决策（不崩、不读半写） | `published=True`；`read_q()` 版本/值 == 崩溃前 |
| 子进程死 + **从未**发布快照 | `is_ready=False`；读 q 抛 `LearnerUnavailable` → **S0 fail-closed** | producer `_f1_learner_available()` 返回 False，不产 step，保留固定点 |
| 运行期 `p()` 异常 | 该步跳过 + `f1_decision_failed`，不中断整轮（W64 既有） | — |

> **种子 ≠ 快照**：决策侧为可用性把冷启动 q 种入缓冲，但 `published=0`；只有学习进程发布过才 `published=1`。故「死 + 未发布」仍判 S0，不把种子当已学习快照。

---

## §6 接线

| 文件 | 改动 |
|---|---|
| `cui/f1_strategy.py` | 新增 `F1_ARCH_ENV="EUREKA_F1_ARCH"`、`F1_ARCH_B4/B3/INLINE`、`DEFAULT_F1_ARCH="b4"`、`normalize_f1_arch` / `resolve_f1_arch`（显式 arg > env > default）。 |
| `cui/producer.py` | `__init__` 增 `f1_arch="b3"`（**库默认 b3 保测试/回归**，产品入口显式 b4）；`_start_learner` 按 arch 分派（b4 → `ProcessLearner` + `B4PolicyView`；b3 → `LiveLearner`；inline → 同步 observe）；`_submit_observation` 统一观测路由；`_f1_learner_available()` b4 fail-closed 闸门；`snapshot()` 增 `f1_arch`。 |
| `modules/模块0_核适配层/u0_cui_producer.py` | 新增 `--f1-arch {b4,b3,inline}`（**默认 b4**）并透传；`f1_arm_state.json` 增 `f1_arch`。 |
| `start_dev.py` | 新增 `CUI_DEFAULT_ARCH='b4'`、`_resolve_cui_arch`（`EUREKA_CUI_F1_ARCH` > `EUREKA_F1_ARCH` > b4）、`--cui-arch`；`_spawn_cui_producer(... f1_arch=)` 追加 `--f1-arch`；`state.cui.arch` 记录。producer 仍为无窗 spawn（`CREATE_NO_WINDOW` + `STARTUPINFO SW_HIDE` + `stdin=DEVNULL`），学习进程由 producer 拉起、随 producer 自身 PID 树清理。 |

**默认语义（关键）**：产品入口（`u0_cui_producer` / `start_dev`）默认 `arm=F1-v2 + arch=b4`；库入口 `CheckpointProducer` 默认 `arm=S0 + arch=b3`（S0 byte-for-byte 回归与既有测试不变）。`b4` 要求 v2；v1 请求 b4 时降级 b3 并留痕（`f1_b4_start_failed` → `b3`）。

---

## §7 真实栈验证（正式 adapter 唯一入口）

**证据根**：`test_reports/f38/f38b_w81_b4/20261201T182110Z/`（`adapter/W81-B4-E2E/{result,resources,phases,case_result}.json` + `harness/{summary,preflight,redfirst}.json`）。

| 环 | 结果 | 判读 |
|---|---|---|
| **产品 spawn**（`start_dev._spawn_cui_producer` 真路径） | marker `arm=F1-v2, strategy_active=true, f1_v2=true, f1_arch=b4, f1_version=f1-policy-v2/2.0.0+b4-q` | **已确认** 默认臂/默认架构 |
| **真实 agent 回合**（`POST /api/session` + `/prompt`，3×write + 非零 bash + read） | `prompt_status=200`，`tool_results_seen=5`；决策 **3**（全 `arm_id=F1-v2`）；**`step:` 打点 3** | **已确认** 真实回合产生 step 打点 |
| **学习进程存活** | `form=B4-process, spawn_count=1, published=true, snapshot_version=6, heartbeat=481, errors=0, dropped=0` | **已确认** 学习进程真实运行且发布 q |
| **固定点不减** | 同批真实帧 S0 回放 turn `{turn:…:1}` ⊆ sparse-B4 回放 turn `{turn:…:1}`；`fixed_points_preserved=true` | **已确认** |
| **adapter 结论** | `status=PASS / adapter_status=PASS / case_verdict=PASS / verdict_conflict=false`；`wall_actual=42.18s`；`avail_min=6320MB`；`child_rss_max=210MB`；`orphans=[]` | **PASS**（model-conditional） |
| **红先证** | `redfirst n=8 all_ok=true` | **全绿** |

> **诚实披露**：① live 用 **dense v2 快照夹具**（`global_prior=(1000,1e-6)`）把 ~6% 基率下的 step 事件在单回合内**确定性**暴露；臂仍是产品默认 `F1-v2`、学习仍是 B4 进程。② live 回合 `boundaries=0`（共享核全局流本轮未转发 `session.idle`），dense 下 step 清空 pending 致 turn 点为空（W64 §7 已知 S2/S3/F1 行为）；固定点用同批帧的 **sparse-B4 回放**（p≈0）对照 S0 证明不减。③ 中途共享桥 8770 曾短暂失联（≈18:17，owner 进程消失、端口 stale），**本支线未重启/未 kill 共享桥**；由共享面自身 guardian 恢复后重跑，preflight `bridge=9.3ms / kernel=8.02ms`；**本次 PASS 取证后桥再次独立 flap 掉线（外部现象，核 23336 仍 200）**，非本支线操作。④ 本轮正式 adapter 前有一次同桥直跑 `PASS`（`test_reports/f38/f38b_w81_b4_dry/20261201T181040Z/`），作旁证，不作正式证据。

---

## §8 红先证（≥6 对；≤`test_f38b_w81_b4.py` 11 对 + harness 8 对）

**单元（`tests/test_f38b_w81_b4.py`，11/11 OK，10.7s）**：

1. `codec_consistent`：RED=错误映射必抛；GREEN=编码与 v2 桶一致。
2. `ring_publish_order`：RED=发布前载荷泄漏必抛；GREEN=发布后才可见且恰好一次。
3. `torn_snapshot_rejected`（**强制**）：RED=接受半写快照必抛；GREEN=强制版本翻转 → `TornSnapshotError`。
4. `learner_process_learns`：RED=冻结学习者必抛；GREEN=真实 B4 子进程 q 上升。
5. `dead_learner_falls_back_to_snapshot`（**强制**）：RED=死进程不回退必抛；GREEN=崩溃后仍读到最后快照。
6. `no_snapshot_failclosed_s0`：RED=无快照却报 ready 必抛；GREEN=无快照 → `LearnerUnavailable`（S0）。
7. `producer_failclosed_gate`：RED=未就绪却放行必抛；GREEN=producer `f1_b4_failclosed` 后返 False。
8. `producer_b4_steps_and_fixed_points`：RED=削减固定点必抛；GREEN=sparse 不减 / dense 追加 step。
9. `crash_restart`：RED=崩溃后不重启必抛；GREEN=看护重启（`spawn_count=2`）。
10. `start_dev_spawns_b4`：RED=默认非 b4 必抛；GREEN=argv 含 `--f1-arch b4` + 无窗 + own-PID 清理。
11. `arch_and_view`：arch 归一 + `B4PolicyView` 冻结接口。

**真实栈 harness（`E15/w81_b4_e2e.py::red_first_pairs` 8/8）**：codec / ring / torn / dead-fallback / no-snapshot-S0 / learner-learns / fixed-points / arch。

---

## §9 三值状态 / 残余（不压扁、不宣称闭合）

- **已确认（model-conditional）**：B4 包（环/快照/进程/看护/回退）；产品默认 `arm=F1-v2 + arch=b4`；真实 agent 回合 3 决策 + 3 step（`arm_id=F1-v2`）；学习进程存活（`published=true/errors=0`）；固定点不减；adapter `PASS`（42.18s / avail_min 6320MB / orphans 0）；11 对单元 + 8 对 harness 红先证全绿。
- **未闭合**：人类闭环 / 产品侧最终验收；全 electron `start_dev` 实例启动（本轮用真实 bridge/kernel + producer 产品 spawn 路径，未起 electron 渲染层）；step 密度结论（真密度属 W74 O5 离线判据，本轮 dense 夹具仅为可观测性）。
- **当前不可判定**：全 electron 栈 UI/Cherry 链路；人类回合起点级固定点（`session.idle` 本轮未转发）；跨多会话叠加密度；B4 子进程 CPU% 定量（`cpu_times` 累计可读但未做校准基准）。
- **残余 / 注意**：① 弱内存序不可移植（§3，已标注）；② 决策侧 q 最多滞后一个唤醒周期（非强一致）；③ 资源门边界：`avail` 在 6.1–6.6GB 区间时，producer+B4 子进程（≈210MB）叠加他路实例可能短时触及 6144 硬门（本轮一次 `BLOCKED(resource)` 即此因，非代码缺陷）；④ 学习进程重启默认从落盘检查点恢复，未落盘则回到初始快照（学习进度丢失，q 缓冲仍保留最近值）；⑤ 本会话为被拉起方，**不写 current-note**（G2 归主线程）。

---

## §10 文件清单 / task_id 台账

**新增**：
- `modules/模块14_崔判官系统/cui/f1/concurrency/b4/__init__.py`
- `modules/模块14_崔判官系统/cui/f1/concurrency/b4/shared_ring.py`
- `modules/模块14_崔判官系统/cui/f1/concurrency/b4/q_snapshot.py`
- `modules/模块14_崔判官系统/cui/f1/concurrency/b4/codec.py`
- `modules/模块14_崔判官系统/cui/f1/concurrency/b4/learner_process.py`
- `modules/模块14_崔判官系统/cui/f1/concurrency/b4/process_learner.py`
- `modules/模块14_崔判官系统/tests/test_f38b_w81_b4.py`
- `.trae/specs/f38-b-cui-strategy-search/execution/E15/w81_b4_e2e.py`
- 本文件 + 证据 `test_reports/f38/f38b_w81_b4/20261201T182110Z/`

**修改**：
- `modules/模块14_崔判官系统/cui/f1_strategy.py`（arch 解析）
- `modules/模块14_崔判官系统/cui/producer.py`（f1_arch / 分派 / fail-closed 闸门 / 观测路由）
- `modules/模块0_核适配层/u0_cui_producer.py`（`--f1-arch` 默认 b4）
- `start_dev.py`（默认 b4 + `--cui-arch` + spawn 透传 + state）

未触碰：`public/**`、`.eureka/**`、共享核/桥（只读 attach，未重启）、任何他路实例。

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 本会话（W81 中层） | —（直接执行，未起 subagent） | `当前不可判定`（本会话未见自身 `task` 工具返回的 `ses_…`；由拉起方主线程捕获回填） | 本文件 + B4 代码 + 测试 + 证据 | 不宣称闭合 |
| 下级 subagent | — | 未拉起（单中层内联收口；B4 子进程属被测装置，非委派） | — | N/A |
