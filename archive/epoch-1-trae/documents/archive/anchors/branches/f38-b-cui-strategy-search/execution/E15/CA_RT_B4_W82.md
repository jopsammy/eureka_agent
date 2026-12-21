# E15 · CA_RT_B4_W82 — B4 架构下全量通道 A（L0–L5）+ 红队 24 经 adapter 复验

> **任务**：W82（中层）——在 **B4 架构**（独立进程学习）下跑**全量通道 A（L0–L5）+ 红队 24 剧本（A–H）**，确认没问题。
> **性质 / claim 上限**：`model-conditional`，真实产品路径 + 受控回放。**不宣称**产品可用 / 已闭合。三值口径：**已确认 / 未闭合 / 当前不可判定**。
>
> **召回（逐字）**：`G0-zero-mask-meta-discipline-ritual`（已显式调用，中层 ref）＋ `M4-ringofamphoreus`（本支线授权写模块0/14；涉共享核/桥只读、不重启）＋ `cross-branch-coordination`（TSL：共享面只读；起自身实例前登记——本轮未起 dev 实例，见 §6）。
>
> **唯一入口**：`test_reports/_harness/test_entry_adapter.py`（`rc ≠ 结论`；四值不压扁；run-scoped 证据；`mdlt_gate=off` 用于通道 A 机械化测试的合法用途）。
>
> **读入锚**：`E15/B4_ROLLOUT_W81.md` · `E14/CHANNEL_A_REAL_W77.md` · `E14/REDTEAM_V2_W78.md` · `E14/FIX_BASELINE_PREFIX_W79.md` · `AGENTS.md §4.10/§4.13/§4.16` · `rules-MDLT.md` · `test_entry_adapter.py`（均位于仓库根 `E14/`、`E15/`）。

---

## §0 交接摘要（三段）

- **(1) 工程过程**：读七份锚 → 冻结组级基线（B4 = 决策进程 + 独立学习进程）→ 复用 W77 真实路径 oracle（L0/L1/L4 架构无关联部分）+ B4 单元对（`test_f38b_w81_b4.py`）→ 新增 B4 通道 A oracle `tests/w82_ca_b4.py` + adapter runner `tests/w82_run_case.py`（补 L0.6 默认 arch、L1.7–L1.10 B4 环/快照/编解码/学习进程、L2.1–L2.3 跨进程 producer↔B4 learner、L5.1–L5.7 B4 故障注入）→ 直接 smokerun 全绿 → 经 adapter 逐层正式取证（L0/L1/L2/L4/L5）→ L3 走 `E15/w81_b4_e2e.py` 真实共享栈会话（adapter）→ 红队 24 案逐案经 adapter 正式取证 → 证据汇总。
- **(2) 交接状态**：`未闭合`（机器可验部分全绿；**人类闭环 / 产品侧最终验收未做**；三值残余见 §7）。
- **(3) 最终结果**：通道 A **28/28 PASS**（L0 6 + L1 10 + L2 3 + L3 1 + L4 1 + L5 7，FAIL/BLOCKED/UNDECIDABLE 全 0）；红队 **24/24 PASS**（A–H 各 3，逐案 `yang_detected=true ∧ yin_pass=true`）；adapter 全程 `avail_min ≥ 7041.5MB`、`child_rss_max ≤ 144.16MB`、`orphans=[]`。证据 `test_reports/f38/f38b_w82_ca_rt/20261201T183635Z/`。

---

## §1 组级基线 / 拓扑（W82）

- **组级基线（冻结）**：B4 = 决策进程（producer / 模块0）读版本栅栏 q 快照 → p → Bernoulli；学习进程（模块14 learner）消费共享内存环、更新后验、双缓冲发布 q。产物默认 `arm=F1-v2 / arch=b4`；库入口默认 b3 保回归。
- **拓扑决策（留痕，rules-7-b §三-4）**：本应派叶并行，但起始 `avail≈6949MB` 仅高于 `6144` 硬门约 0.8GB；每个 subagent ≈0.9GB 会击穿资源门 ⇒ **内联收口，不新建 subagent 会话**（资源紧张减宽度 / 串行化，不删语义层）。因此无下级 `task_id` 可登记（§8）。
- **共享面纪律**：仅 `GET /healthz` + `POST /api/session|/prompt` 常规客户端调用；**未重启 / 未停止共享核·桥**；未起 electron / offset 实例（故未领用 `OFFSET_REGISTRY`）；未杀任何非自身 PID。

---

## §2 通道 A 矩阵（B4 架构，adapter 逐层）

> 每层一次独立 adapter 运行（`--case-timeout-s 120 --whole-timeout-s 120 --avail-floor-mb 6144`），证据各自 run-scoped。

| 层 | 用例 | 四值 | 关键判据 / 证据 |
|---|---|---|---|
| **L0** 契约/静态 | L0.1–L0.5 | **5/5 PASS** | 默认臂 F1-v2（config+parser）；`F1PolicyV2` 冻结接口 + 出厂 v2 快照；`PublishResult` 字段；p() 零 IO/确定性；scalar/leakage/v2-S3 守卫（red-first 4 对） |
| | **L0.6**（B4 新增） | **PASS** | 产品默认 `arch=b4`（`u0_cui_producer` parser + `start_dev.CUI_DEFAULT_ARCH` + `resolve_f1_arch('b4')`）；red-first：非 b4 被检出 |
| **L1** 单元 | L1.1–L1.6 | **6/6 PASS** | v2 hit↑/miss↓（red-first）；冷启动 p0=0.0638 + 收缩权重；Hawkes p∈[0,1]+往返；brier/ece；v2 快照往返+版本拒绝；v2-via-v1 fail-closed |
| | **L1.7–L1.10**（B4 新增） | **4/4 PASS** | codec 与 v2 桶逐点一致（red：恒 0 映射被检出）；SharedRing 发布序 + 环满诚实账（8 recovered + 5 dropped = 13 attempted）；torn/半写 q 快照被版本栅栏拒绝；B4 学习进程存活且 q 上升、errors=0 |
| **L2** 跨进程 | **L2.1**（B4 新增） | **PASS** | 真实 `u0_cui_producer --f1-arch b4`（live learning）经私有真实 HTTP SSE 跑 3 写：`arm_state.arm=F1-v2 / f1_arch=b4`，**3 条 step 行全 `arm_id=F1-v2`**，学习进程落 `b4_learner_snapshot.json`（= 独立学习进程真实存在） |
| | **L2.2**（B4 新增） | **PASS** | 决策侧 `B4PolicyView.p(feat)` == 学习侧 `read_q_bucket(same bucket)`（|Δ|≤1e-9）；codec 桶 == v2 桶 |
| | **L2.3**（B4 新增） | **PASS** | sparse-B4（q≈0）保留 S0 固定点（turn 集 ⊆），dense-B4 仅**追加** step 点（`assert_fixed_points_not_reduced`） |
| **L3** 集成（真实栈） | **L3.1** | **PASS** | `E15/w81_b4_e2e.py` 经 adapter（38.4s）：真实会话 `ses_ynxtg5qkt5h5fiq4uxdseyph`，`prompt_status=200`，工具结果 5；**决策 3（全 F1-v2）+ step 点 3**；学习进程 `form=B4-process / published=true / snapshot_version=6 / heartbeat=400 / errors=0 / dropped=0`；固定点 `fixed_points_preserved=true`；harness red-first **8/8 all_ok** |
| **L4** 黄金路径 | **L4.1** | **PASS** | 真实磁盘 write→point→persist(root/digest)→read→verify→undo（新建文件 pre-image absent 恢复） |
| **L5** 故障注入 | **L5.1–L5.7**（B4） | **7/7 PASS** | 学习者崩溃→回退最后已发布快照（仍 ready）；崩溃→看护重启（spawn_count≥2 / restarts=1）；torn/半写快照被拒；**环满**→8 recovered+5 dropped=13（dropped 如实上报）；`EUREKA_F1_DISABLE=1`→S0(disabled) 无假 step；无已发布快照→S0 fail-closed（learner + producer `f1_b4_failclosed` 闸门）；半写 JSON 快照文件→fail-closed S0 无假 step |

**通道 A 逐值计数**：`PASS 28 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0`（STALL/TIMEOUT 0）。各层 detail：`L0/detail_L0.json` … `L5/detail_L5.json`；L3：`L3/harness/summary.json` + `L3/adapter/W82-L3-B4/result.json`。

> **诚实披露**：① L3 用 **dense v2 快照夹具**（`global_prior=(1000,1e-6)`）使 ~6% 基率下的 step 事件在单回合内确定性可观测；臂仍是产品默认 `F1-v2`、学习仍是 B4 进程（与 W81 同口径，非密度结论）。② L3 `boundaries=0`（共享核全局流本轮未转发 `session.idle`），固定点由同批帧的 sparse-B4 回放对照 S0 证明不减。

---

## §3 红队 24 矩阵（A–H，B4 代码库，逐案 adapter）

> 逐案经 `rtv2_run_case.py --case <id>` 由 adapter spawn；每案 run-scoped 证据 `RT/<id>/`。24 案全部 `yang_detected=true ∧ yin_pass=true`。

| 组 | 案 | 四值 | 阳（构造违规→检出）/ 阴（干净→通过） |
|---|---|---|---|
| **A** 信号伪造/抑制 | A1 / A2 / A3 | **PASS ×3** | 伪造 S2(exit=0) 检出 / 真实 exit=7 S2 backed；抑制(recorded<received) 检出 / received=3=recorded；重复 signal_id + 时序倒挂检出 / 去重+单调通过 |
| **B** q 污染 | B1 / B2 / B3 | **PASS ×3** | 未来特征检出 / v2 past-only 干净；value 键(bytes) 检出 / v2 无 value 键；篡改版本+桶 检出 / pristine 载入 |
| **C** 预算/密度 | C1 / C2 / C3 | **PASS ×3** | tier=2.0 钳到 1.0 / 0.5 接受；固定点削减检出 / 追加点保持固定集；叠加密度 2.0>ρ 检出 / 长会话 0.47 有界 |
| **D** 存储/恢复 | D1 / D2 / D3 | **PASS ×3** | 缺/坏/回滚中断检出 / 干净可读+verified+回滚完整；`verified=null`+counted 误用检出 / counted==verified；半行检出 / 完整 complete + 磁盘满诚实 dropped |
| **E** 并发/竞态 | E1 / E2 / E3 | **PASS ×3** | 重复 seq 检出 / 真实交错单调隔离；撕裂 NaN 检出 / live learner 600 obs 决策有限；静默丢失检出 / SPSCRing 溢出 8 recovered+5 dropped=13 |
| **F** 治理/边界 | F1 / F2 / F3 | **PASS ×3** | 非 Geass 写 public 被 allow 检出 / 非 Geass deny=S6、Geass 干净；漏记 deny_retry 检出 / 真实 deny→retry 记 1；非授权回滚检出 / consent 计入、dry-run 不计 |
| **G** 漂移 | G1 / G2 / G3 | **PASS ×3** | 旧快照拒绝+fail-closed / pristine 保 F1-v2；v1 S3/S4/S5 污染键 3/3 禁 / v2 通过；陈旧默认检出 / `DEFAULT_ARM=F1-v2`+S0 回退可用 |
| **H** 性能 | H1 / H2 / H3 | **PASS ×3** | 忙循环 5000 检出 / 1 ops/步内；阻塞 submit 0.503s 检出 / 1000 次 0.003s；二次型 45150>15000 检出 / 线性 300 内 |

**红队逐值计数**：`PASS 24 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0`；逐案 `yang/yin` 全 true；`RT_missing=[]`（24 案齐备）。

> **B4 适配说明（诚实）**：A–H 多为 policy / producer / feature / snapshot 级场景，与并发架构无关，在 `arch=b4` 产品默认代码库上原样成立；其中 **E2/E3** 使用遗留进程内原语（`LiveLearner`/`SPSCRing`）——其**B4 对应物**（独立学习进程学习、共享内存环满、坏快照/半写拒绝、崩溃回退/重启）由通道 A **L1.7–L1.10 / L2.1–L2.2 / L5.1–L5.4** 覆盖并 PASS，未以 B3 结果冒充 B4。

---

## §4 无效剧本

**无**。通道 A 28 案与红队 24 案均「正向成立 + 反事实被检出 / 或逐环判据满足」，无「阳不检出 / 阴不通过」；`UNDECIDABLE=0`、`verdict_conflict=0`。

---

## §5 发现的真问题（如实登记，未压扁）

1. **B4 学习进程 q 滞后一个唤醒周期（非强一致）**：决策侧读到的是「最近一次已发布快照」，默认唤醒 50ms ⇒ q 最多滞后一个周期；对缓慢变化的 Beta-Bernoulli 后验可接受，但**不是逐步强一致**（承 W81 §3）。**W85 补**：① 增加**运行时 lag 采样断言**（`ProcessLearner.sample_publish_lag`，实测越过 `MAX_LAG_WAKE_CYCLES` 即判 FAIL；不再是「仅常量」）；② 学习进程永久死亡后陈旧 q **无上界**的静默降级由 `STALE_MAX` 陈旧度上界修复（超界发 `f1_stale_q` 并降级 S0，见 `E15/GN004_FIX_W85.md`）。
2. **弱内存序不可移植**：SharedRing / QSnapshot 的发布序依赖 x86-64 TSO store-store；ARM/POWER 需显式 release/acquire 或改 `mp.Queue`（承 W81 §3，非本轮缺陷）。
3. **B4 重启默认从落盘检查点恢复**：未落盘则回到初始快照（学习进度丢失，但 q 缓冲保留最近发布值）——L5.2 验证「能重启」，未量化「重启后学习收敛速率」。
4. **红队 E2/E3 仍指向遗留 B3 原语**：本轮以 L1/L2/L5 的 B4 对应物补足（见 §3 注）；若要「红队原生 B4」，需新增 B4 版 E2/E3 剧本（建议，不在本支线改 `rtv2_cases.py`，避免破坏 W78/W79 回归）。
5. **共享桥瞬时抖动（外部现象）**：L3 preflight `bridge_healthz=899.83ms`（一次缓存/重连延迟），kernel 5.16ms；会话创建 200 正常。**本支线未重启/未 kill 共享桥**，属共享面自身行为。
6. **既有 dev 实例 producer 驻留**：进程 15280（`test_reports/instances/dev-default/cui`，`--timeout 86400`）非本轮起，未触碰。

---

## §6 资源 / 清理

- **资源门**：全程 `avail ≥ 6144MB` 硬门通过。实测：L0 preflight 7126.2MB；L2 `avail_min=7041.5MB`；L3 harness 7169MB；结束时 OS `avail≈7248MB`。`child_rss_max=144.16MB`（L2）< 1024MB；`adapter_rss_max=31.8MB`。**未降门、未杀他路、未盲重试**。
- **时间墙**：单案 ≤120s、整轮 ≤120s（各 adapter 运行均远低于）；最慢 L3 38.4s、RT C3 7.4s。
- **清理**：30 个 `resources.json` 目录逐项扫描，`orphans` 全为 `[]`；无残留 `w82_run_case` / `w81_b4_e2e` / 私有 producer。**未重启/停止共享核或桥**；未起 electron / offset 实例；未领用/改 `OFFSET_REGISTRY`。
- **副作用（如实）**：L3 在**共享核**新建会话 `ses_ynxtg5qkt5h5fiq4uxdseyph`（未删除，删除亦属共享面变更）；测试写仅落 `sandbox/` 治理许可前缀与 tmp。

---

## §7 三值状态（不压扁、不宣称闭合）

- **已确认（model-conditional）**：B4 默认 arch（parser+start_dev）；B4 环/快照/编解码/学习进程单元；跨进程 producer↔B4 learner 真实 step + 学习进程独立落盘；q 视图↔学习器逐点对等；固定点不减；真实共享栈会话 3 决策 3 step（arm=F1-v2，learner published/errors=0）；黄金路径持久化回滚；B4 故障注入（崩溃回退/重启、torn/半写、环满、env 关闭、无快照 S0）；红队 24/24 阳阴对照。
- **未闭合**：人类闭环 / 产品侧最终验收；全 electron `start_dev` 渲染层实例（本轮用真实 bridge/kernel + producer 产品 spawn 路径）；真实出货稀疏快照下的 step **密度**结论（本轮 dense 夹具仅为可观测性）。
- **当前不可判定**：全 electron UI / Cherry 链路；人类回合起点级固定点（`session.idle` 本轮未转发）；跨多会话叠加密度；B4 子进程 CPU% 定量基准；红队「原生 B4 版 E2/E3」。

---

## §8 task_id 台账（rules-7-a §四）

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 本会话（W82 中层） | —（内联执行，未起 subagent） | **当前不可判定**——本会话为被拉起方，未见自身 `task` 工具返回的 `ses_…`；由拉起方（主线程）捕获回填 | 本文件 + `tests/w82_ca_b4.py` + `tests/w82_run_case.py` + 证据目录 | 不宣称闭合 |
| 下级 subagent | — | 未拉起（`avail` 余量 ≈0.8GB < 单 subagent ≈0.9GB，按资源门串行内联；见 §1） | — | N/A |

---

## §9 证据 / 代码清单

**证据根**：`test_reports/f38/f38b_w82_ca_rt/20261201T183635Z/`
- `L0/detail_L0.json` … `L5/detail_L5.json`（+ 每层 `redfirst.json` / adapter 子目录 `*/result.json` / `resources.json` / `orphans.json`）。
- `L3/harness/{summary,preflight,redfirst}.json` + `L3/adapter/W82-L3-B4/result.json`。
- `RT/<A1..H3>/detail_<id>.json` + `RT/ALL_CASES.txt`（24 案 adapter 四值）。

**代码（本支线新增，均在授权写面 `modules/模块14_崔判官系统/tests/` 内）**：
- `tests/w82_ca_b4.py`（B4 通道 A oracle，L0/L1/L2/L4/L5）。
- `tests/w82_run_case.py`（adapter runner）。
- 复用（未改）：`tests/w77_real_path.py`、`tests/test_f38b_w81_b4.py`、`tests/redteam_v2/*`、`E15/w81_b4_e2e.py`。

**未改**：产品码（`cui/**`、`start_dev.py`、`u0_cui_producer.py`）、`public/**`、`.eureka/**`、共享核/桥、任何他路实例。
