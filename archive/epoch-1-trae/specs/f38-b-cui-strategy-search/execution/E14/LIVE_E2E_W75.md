# LIVE_E2E_W75 — v2 活体学习线程接进 producer + 真实 agent 回合端到端

> **性质 / claim 上限**：`model-conditional`。**不宣称**产品可用 / 九成 / causal / 已闭合。三值口径：已确认 / 未闭合 / 当前不可判定。
> **召回（逐字）**：`G0-zero-mask-meta-discipline-ritual`（显式调用，中层 ref）＋ `M4-ringofamphoreus`（本支线执行面可写；涉共享核/桥只读、不重启；冲突返回闸门包）＋ `cross-branch-coordination`（TSL：共享面只读）。
> **权威证据**：`test_reports/f38/f38b_w75_live/20261201T091758Z/`（`summary.json` / `report_f1v2.json` / `raw_f1v2.jsonl` / `preflight.json` / `redfirst.json` / `density.json` / `data_f1v2/` / `data_s0/`）。
> **代码**：`cui/f1/live_learning.py`（新）· `cui/f1_strategy.py`（v2 模块发现）· `cui/producer.py`（normalize 增补 + v2 路径 + 学习线程生命周期）· `modules/模块0_核适配层/u0_cui_producer.py`（`--f1-v2` / `--capture-raw`）· 本 harness `w75_live_e2e.py`。

---

## §1 前置门（任一不满足 ⇒ BLOCKED）

| 门 | 结果 | 判定 |
|---|---|---|
| 空闲内存 `avail ≥ 6144`（目标 8192） | **10699–10703MB** | `PASS` |
| 共享桥健康 | `GET :8770/healthz` = **200**（pid 39292，kernelChannel up） | `PASS` |
| 共享核健康 | `GET :23336/healthz` = **200**（prokaryon executor pid 22860） | `PASS` |
| provider / model | `Cherry-deepseek / deepseek-v4-flash`（provider 实际模型 `deepseek-flash`，密钥只读注入、未打印） | `PASS` |
| 他人实例冲突窗 | 5287(off114)/5295·9455(off122)/23336/8770 属他路，**未触碰** | `PASS` |
| 自有 offset dev 实例 | **未起（scope 选择，非资源阻塞）** | 见下 |

> **自有 offset 实例说明（诚实更正）**：本次 `avail=10703MB ≥ 8192` 软目标，资源充足。**未起 Cherry dev 栈**是因为三项验证（信号 / q 在线更新 / 打点密度+性能）都不需要渲染层 UI；真实 agent 回合与 producer 广度订阅跑在**共享核/桥只读 attach** 上（不重启、不影响）。故「自有 offset 实例」项 = **范围未启用**，不是被资源门拦下。全程未 start/stop 任何共享面，也未领用/改 offset 登记表。

---

## §2 活体线程形态：**B3（双线程无锁环，事件驱动）**

`cui/f1/live_learning.py::LiveLearner`：
- 预分配 SPSC 无锁环（复用 `cui/f1/concurrency/ring.py`，容量 8192，`try_push(int)` 热路径零锁零分配）；
- 观测编码 = `bucket_id*2 + hit`（60 桶），学习线程用**预建只读特征表**还原（`bucket_key_v2` 逐桶自校验一致）；
- **事件驱动**：`Event.wait(0.05)` 阻塞等唤醒（释放 GIL），批量 `pop_batch(32)` 后调 `arm.observe`，**禁忙循环**（W69 反例：忙循环吞吐腰斩、p999 14.6ms）；
- 打点侧 `p()` 与学习侧 `observe` 并发（GIL 下 dict 读/写不撕裂，只可能读到陈旧桶 = 最终一致，登记于 §7）。

**接线点**：`producer._v2_observe_tool` 在**所有** completed/error 工具上喂 `FeatureAccumulatorV2`（S2 exit≠0 / dur_anom / deny_retry）；每完成的可逆写（step）取 v2 特征 `decide_f1`，并把「上一步特征 + 区间内是否含 Tier-1」作为 `(features,hit)` 推入学习环（lag-1 因果标签，严格过去）；turn/window close 时补标最后一步。开关 `--arm F1 --f1-v2`（默认 off，S0 路径 byte-for-byte 不变）。

---

## §3 真实回合证据

- **会话**：`ses_ojrdxtnlgxcbsqhfbfccexat`（新建，via 共享桥 `POST /api/session`，agent=`eureka`）。
- **提示词**：一次回复内真实执行 3×`write`（`sandbox/undo_turn_e2e/f38_w75_live/w75_{a,b,c}.txt`）＋ `bash "python -c \"import time,sys;time.sleep(3);sys.exit(1)\""`（预期非零）＋ 1×`read`。
- **真实事件（raw 捕获 50 fed 帧）**：`tool.call`×5 / `tool.result`×5 —— 3 write **全 ok 落盘**（各 5B）、1 bash `ok:false error_code=bash_failed content.exit_code=1`、1 read。
- **producer 退出**：`stop_file`（自身 PID 精确停止），`exit_reason=eof` 前的 disconnect 已完成收口。
- **对照**：同会话 50 帧经 S0 producer 在**临时工作区**忠实回放（tool.call→tool.result 之间物化真实 after 内容，`mark_disconnected` 与 F1 同为窗口收口语义）。

---

## §4 三项验证

### ① 信号被真实观测
- 实际捕获：**`S2_exit_nonzero`**（tool=bash，exit=1），1 条，写入 `f1_v2_signal` 事件（history）。
- **dur_anom = 当前不可判定**：prokaryon `tool.result` 不含 `time.start/end`（duration_ms=0），在线无法判定工具时长；离线 p95 口径不可用 ⇒ 未触发（诚实边界，非缺失实现）。
- **S6 = 0**：本轮无 `public/` 写尝试（刻意不碰 public/ 保护）；不伪报。
- **S3/S4/S5 = 0**：v2 明令禁用，未使用（守卫 `assert_no_s3_features` 仍在）。

### ② q 在线更新
- 学习线程 `observed=2`（batches=2 / snapshots=3 / dropped=0 / `cpu_s≈0.28s` / 线程 join 后退出）。
- `global_counts` **`[40,1960] → [40,1962]`**（在线两样本，hit=0；`q` 参数确实变化）。
- 决策 propensity 记录为真实 `p`：`0.02048 / 0.02048 / 0.01949`（≈2% 基率；见 §5 稀疏）。
- **快照可持久化与恢复**：`snapshot_after` 经 `load_f1_policy(use_v2=True)` 载入，`restore_ok=true`（快照全等）；v2 快照经 v1 路径载入 fail-closed（`F1Unavailable`）。

### ③ 打点密度 / 固定点 / 可回滚
- **决策 3 次，step 打点 0 次**（emit_rate 0.0）——打点稀疏（p≈2% 下的 3 次抽样未命中）。
- **固定点不减**：F1 输出 `turn:...:1` 与 S0 对照输出 `turn:...:1` **集合相同**（`fixed_points_preserved=true`）；`assert_fixed_points_not_reduced` 红先证：删一个必抛 `F1InvariantError`，超集通过。
- **可回滚**：不传 `--f1-v2` 即回 v1/off；S0 `data_s0/` 与 F1 `data_f1v2/` 各自独立可复算。

---

## §5 对照（同会话 F1-v2 vs S0，同 50 帧）

| 项 | S0 | F1-v2 | 判读 |
|---|---|---|---|
| turn/window 固定点 | 1（`turn:…:1`） | 1（`turn:…:1`） | **不减（集合相同）** |
| step 打点 | 0 | 0 | F1 未额外增点（稀疏） |
| 决策点数 | — | 3 | 每完成可逆写一次 `p()`+roll |
| 固定点集合 | ⊆ F1 | ⊇ S0 | `fixed_points_preserved=true` |

---

## §6 清理

- producer 由**自身 PID** 精确停止（`stop_file` → `proc.wait`），无按名/树杀；无孤儿 `u0_cui_producer`。
- **共享核 23336 / 桥 8770 全程未重启**（本支线未发出任何 start/stop/kill）；退出后 `GET /healthz` 仍 200。桥 owner 不变（8770=39292）；核监听 owner 在采样期内出现变化（22860→36360）——属**共享核自身 shard 伸缩/self-heal**（此前观察到一次 `EUREKA_SHARD_DOWN shard-3` 瞬断），**非本次操作**，如实登记。
- 仅产生测试件：`sandbox/undo_turn_e2e/f38_w75_live/w75_{a,b,c}.txt`（5B，治理允许前缀内）；证据全落 `test_reports/f38/f38b_w75_live/20261201T091758Z/`。
- 未领用/未释放 offset（未起实例）；未改他人行。

---

## §7 边界（三值不压扁；不宣称闭合）

1. **perf 口径**：核/桥用 `/healthz` RTT 代理（变 454 样本）：bridge p50 **4.80ms** / p99 **20.82ms**；kernel p50 **10.22ms** / p99 **42.35ms**（单次 max 523.96ms 为瞬时尖峰）。**核步级 p99 无对应端点** ⇒ "核步 p99 与无学习对照"=`当前不可判定`（以核/桥响应代理替代，跨窗同比有意义）。producer RSS 采样为空（psutil 未取到）⇒ `当前不可判定`。
2. **学习线程 CPU**：`cpu_s≈0.28s`（进程 CPU 时间，全程 ~30–155s 墙钟）；事件驱动、无忙循环；dropped=0。
3. **dur_anom / S6 本轮未观测**（理由见 §4①）；S1/S4/S5 无数据。**不是**"信号层只支持 S2"，是**本轮真实回合**只产生 S2。
4. **dur_anom 在线为 3000ms 固定地板代理**（离线 p95 预扫在线不可得）——已文档化，非离线口径。
5. **turn 固定点来源**：本核全局流本轮未转发 `session.idle`，F1 的 `turn:…:1` 由 **producer disconnect 窗口收口**产生（非人类回合起点）；S0 对照施加同一收口语义，故比较公平。人类回合起点级固定点 = `当前不可判定`。
6. **q 更新样本少**：`observed=2`，仅证明"在线更新发生且可持久化/恢复"，**不**证明标定质量（那属 W74 O5 的离线判据）。
7. **共享核/桥影响**：并发采样期间健康 200、err=0；是否对共享面**因果无损**= `当前不可判定`（短窗，非 A/B 因果设计）。
8. **S0 对照为回放重建**（临时工作区物化真实 after 内容）；真实 S0 并发同轮未跑。
9. **未宣称闭合**：本文件为 `model-conditional` 的真实回合端到端自检；正式 MDLT（通道 A/B 经 `test_entry_adapter.py`）与人类闭环未做。

---

## task_id 台账（rules-7-a §四）

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 本会话（W75 中层） | —（直接会话执行） | `当前不可判定`（未见 `task` 工具返回的 `ses_…`；若由拉起方分发请回填） | 本文件 + 代码 + 证据 | 不宣称闭合 |
