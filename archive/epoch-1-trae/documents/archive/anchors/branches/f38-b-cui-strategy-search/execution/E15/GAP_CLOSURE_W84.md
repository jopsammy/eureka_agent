# E15 · GAP_CLOSURE_W84 — 产品化查漏补缺（就地修复）

> **角色**：W84 中层（查漏补缺 + 就地修）。**性质 / claim 上限**：`model-conditional`；真实代码 + 受控自检 / 回归。**不宣称**产品可用 / 已闭合。
> 三值口径：**已确认 / 未闭合 / 当前不可判定**（逐项标注，不压扁）。
>
> **召回（逐字遵守）**：`G0-zero-mask-meta-discipline-ritual`（已显式调用，中层 ref）＋ `M4-ringofamphoreus`（本支线授权写模块0/14；涉共享核/桥只读、不重启）＋ `cross-branch-coordination`（TSL：共享面只读）。
>
> **上游**：`cui-panguan手写笔记.md §117–130`、`E15/B4_ROLLOUT_W81.md`、`E15/CA_RT_B4_W82.md`、`E15/MDLT_PERF_B4_W83.md`、`E14/REDTEAM_V2_W78.md`、`E14/DEFAULT_ON_W76.md`。
>
> **唯一入口纪律**：本文的 pytest / redteam-dev / `w82_run_case` 直跑为**回归与自检**，**不是**正式 adapter 取证；正式通道 A/B 证据仍以 W82/W83 的 adapter 证据为准（`rc ≠ 结论` 不变）。

---

## §0 交接摘要（三段）

- **(1) 工程过程**：读六份锚 + 五处源码 → 冻结组级口径（B4 决策进程 + 独立学习进程；产品默认 `arm=F1-v2 / arch=b4`）→ 逐项实现 5 个就地修复 + 1 个自发现修复 → 新增 `tests/test_f38b_w84_gap_closure.py`（**11 个测试**；其中真正的 red-first 对 = **1 对**，见 `redfirst.json`，其余为正向断言/含 RED 注释的检查）→ 红队增 E2B/E3B → 回归（pytest 关键套件 / 红队 dev / 通道 A L1·L2 直接 oracle）。
- **(2) 交接状态**：`未闭合`（机器可验部分全绿；**人类闭环 / 产品侧最终验收未做**；UI/Cherry 与跨会话密度为 `当前不可判定/待解锁`，见 §4）。
- **(3) 最终结果**：缺口 10 项 = **修复 6**（含自发现 1）+ **登记 4**；测试 **11/11**（red-first 对 = 1）、红队 dev **26/26 PASS**、pytest 关键 **54 passed**、pytest 附加 **67 passed (57 subtests)**、通道 A L1 **10/10** / L2 **3/3**；证据 `test_reports/f38/f38b_w84_gap/20261202T032938Z/`。

---

## §1 缺口表（现状 / 影响 / 处置）

| # | 缺口 | 现状 | 影响 | 处置 |
|---|---|---|---|---|
| 1 | `verified/counted` 盘上为 `null` | checkpoint 行在 publish 前写 `null`（verify 是 publish 后回读），权威值只在内存 `PublishResult` | 下游误把 `null` 当「已验证」 | **修复**：publish 后写旁路 `attestations.jsonl` + `attestation_for()` join 契约 |
| 2 | S6 依赖 `error_text` 含 `"public"` | 文案耦合，本地化/改词即漏检 | S6/deny_retry 漏记 | **修复**：优先 permission 的 `decision/resource/target` + 工具 input 目标路径 + 权限 token；保留文案回退，信号带 `detector` |
| 3 | 无内建信号抑制 / seq-gap 审计（A2） | 仅 harness 比对「received vs recorded」 | 上游/内部静默吞信号不自知 | **修复**：`SignalAudit`（per-session，错误帧 vs S2/S6、seq 连续性、去重），触发 `f1_v2_signal_gap` |
| 4 | 红队 E2/E3 仍用 B3 原语 | `LiveLearner` / 进程内 `SPSCRing` | 未以 B4 原生验证 | **修复**：新增 `E2B`/`E3B`（真实 B4 学习进程 + 跨进程 `SharedRing` 溢出 / 进程被杀回退） |
| 5 | B4 q 滞后 / 弱内存序 | 仅文档「≤1 唤醒周期」；无强一致读取 API | 调用方无栅栏可用；seed 可被误读 | **修复+登记**：`MAX_LAG_WAKE_CYCLES=1` 契约 + `wait_for_version` / `wait_for_publish` + `write(barrier=)` 显式栅栏；弱内存序移植仍**登记** |
| 6 | UI / Cherry 链路未验 | 未起 electron 渲染层实例 | 端到端 UI 未知 | **登记 `BLOCKED`**（原因/解锁见 §4） |
| 7 | 跨会话密度 / 人类回合起点固定点 | `session.idle` 本轮未转发；单会话外推未证 | 密度与回合级固定点结论不可得 | **登记 `UNDECIDABLE`**（解锁见 §4） |
| 8a | （自发现）B4 seed 快照 `version()=1` 但 `published=0` | seed 缓冲 version≥1，易被当成「已学习快照」 | fail-closed / 就绪判定误读 | **修复**：`version()` 未发布返回 0；就绪只认 `published()/is_ready()` |
| 8b | （自发现）B4 重启丢失未落盘学习进度 | 重启优先载入落盘快照，否则回初始快照（q 缓冲保留最近值） | 重启后收敛速率未量化 | **登记**（既有残余，W82 §5-3 同源） |
| 8c | （自发现）attestation 无轮转/保留策略 | append-only 随发布增长 | 长期磁盘占用 | **登记**（当前单条很小；保留策略待定） |

**计数**：缺口 10 = 已修 6（#1/#2/#3/#4/#5部分/#8a）+ 登记 4（#5弱内存序/#6/#7/#8b/#8c 中的登记面；#5 为「修复+登记」双态）。

---

## §2 每项修复要点与测试

### §2.1 #1 `verified/counted` 旁路 attestation
- `cui/producer.py`：新增 `ATTESTATION_FILE="attestations.jsonl"`、`ATTESTATION_SCHEMA_VERSION`、`append_attestation/read_attestations/attestation_for`；`_publish` 在 verify 回读后 append（失败只 `attestation_write_failed`，**不改变发布决定**）。
- **语义 / 读取契约**：checkpoint 行 `verified=counted=null` = 未知占位；权威真值以 `attestation_for(data_dir, trigger_id=...)`（或 `root`/`seq`）join 得到；`None` = 无 attestation（不得当已验证）。
- 测试：`test_join_contract_and_null_placeholder`（RED=null 当 verified 必败）、`test_producer_writes_attestation_after_verify`（真实 producer 发布后 attestation 与 `PublishResult` 逐字段一致）。

### §2.2 #2 结构化 S6
- `cui/producer.py`：`_extract_permission`（从 raw/payload/part/state/metadata 提取 `decision/resource/target`）、`_event_target_path`（write/edit `input.filePath` 等）、`_is_public_target`、`classify_public_deny`：
  1. 显式 `decision ∈ deny*` + public `resource/target` → `structured`；
  2. `status=error` + public 目标路径 + 权限 token（rule which prevents / permission / denied / forbidden / …，**不依赖 "public" 词**）→ `structured`；
  3. 仍保留 `error_text` 含 `public` / `rule which prevents` 的 `text` 回退。
- 信号 detail 增 `detector`（`structured`/`text`）与 `signal_id`/`seq`。
- 测试：`test_structured_deny_without_public_text`（结构化 permission / 工具路径两路均 `detector=structured`；非 public deny 不触发；文案回退仍 `text`）。

### §2.3 #3 内建信号审计（A2）
- 新增 `cui/f1/signal_audit.py`：`SignalAudit` 记 `received_error_frames` / `recorded_error_signals`（仅 S2/S6）/ `signal_seq_gaps` / `duplicate_signal_ids`；`suppressed=received-recorded`。
- `producer._v2_observe_tool`：每个错误帧 `observe_error_frame()`，每个 S2/S6 `record()`；`clean()==False` 时发一次 `f1_v2_signal_gap`（会话内去抖）；`snapshot()["sessions"][sid]["v2_signal_audit"]` 暴露计数。
- **诚实边界**：只查「producer **看见**却未转成信号」的内部缺口与内部 seq；**看不到**上游在到达前就丢弃的帧（外部残余仍属 A2）。
- 测试：`test_suppression_and_seq_gap_red_first`（RED 3 收 1 记 → suppressed=2；seq 跳号检出；GREEN 1:1 clean）、`test_producer_audit_clean_on_real_frames`。

### §2.4 #4 B4 原生红队 E2/E3
- `tests/redteam_v2/rtv2_cases.py`：新增 `case_E2B`（真实 `ProcessLearner` + `B4PolicyView` 并发决策，值有限、errors=0、published）、`case_E3B`（真实跨进程 `SharedRing(8)` 13 推 → 8 recovered + 5 dropped = 13；`simulate_crash()` 后读到最后已发布快照）；注册 `E2B`/`E3B`。
- `rtv2_common.bash_frame` 增 `permission=`/`input_map=`（结构化帧构造）。
- 测试：`test_case_e2b` / `test_case_e3b`；红队 dev 现 **26/26 PASS**（24 原案 + 2 原生案）。

### §2.5 #5 B4 q 滞后 / 版本栅栏（修复部分）
- `q_snapshot.py`：`MAX_LAG_WAKE_CYCLES = 1`（文档化「≤1 唤醒周期」）；`write(q, barrier=...)` 在「数据写完」与「版本/active 发布」之间放显式栅栏点（`threading.Barrier` 测试钩子）；`wait_for_version(min, timeout)` 强一致升级（超时 `TimeoutError`，不返回陈旧值当新鲜）。
- `process_learner.py`：`wait_for_publish(min_version)` 包装；`b4/__init__` 导出 `MAX_LAG_WAKE_CYCLES`。
- 测试：`test_lag_contract_constant`、`test_version_fence_never_returns_mixed_buffer`（writer/reader 双线程 barrier 交错 50 轮，无混合缓冲/无 Torn）、`test_wait_for_version`、`test_seed_is_not_published`。

### §2.6 #8a seed version 陷阱
- `q_snapshot.version()`：`published==0` 时返回 0；就绪判定只认 `published()/is_ready()`。测试见 `test_seed_is_not_published`。

---

## §3 回归结果（本机直跑，非正式 adapter）

> 命令与原始输出见 `test_reports/f38/f38b_w84_gap/20261202T032938Z/`。全部在单人本机、无共享核/桥重启、无 electron 实例。

| 套件 | 结果 |
|---|---|
| `tests/test_f38b_w84_gap_closure.py`（新增 11 个测试；red-first 对 = 1） | **11/11 OK** |
| pytest 关键：`test_f38b_w81_b4` / `w84_gap` / `test_cui_producer` / `wiring_s0_regression` / `wiring_f1` / `w76_default_on` / `test_f1_v2_policy` | **54 passed** |
| pytest 附加：`test_cui_redteam` / `test_cui_anti_disaster` / `wiring_strategy` / `window_semantics` / `test_cui_storage_native` | **67 passed, 57 subtests passed** |
| 红队 dev `rtv2_run_all`（24+2） | **26 PASS / 0 FAIL / 0 BLOCKED / 0 UNDECIDABLE**（8.85s） |
| 通道 A L1（`w82_run_case --layer L1`） | **10 PASS / 0 / 0 / 0**（含 L1.7–L1.10 B4） |
| 通道 A L2（`w82_run_case --layer L2`） | **3 PASS / 0 / 0 / 0**（producer↔B4 learner / q 对等 / 固定点不减） |

**语义不变量**：S0 路径 byte-for-byte（`test_f38b_wiring_s0_regression` 绿）；S2/S3/F1 既有语义未变（`wiring_f1`/`wiring_strategy`/`redteam` 绿）。

---

## §4 仍开放项与解锁条件（不伪装）

| 项 | 当前状态 | 原因 | 解锁条件 |
|---|---|---|---|
| **#6 UI / Cherry 全链路** | `BLOCKED` | 本轮未起 electron 渲染层实例（仅产品 producer/核/桥路径）；不冒名 UI PASS | `avail ≥ 6144MB`（目标 8192）+ 领用并登记 `EUREKA_SPECTRUM_OFFSET` 独立槽位 + TSL 协同通告后起自身实例；按 §4.13 双通道 + 人类活测收口 |
| **#7 跨会话叠加密度** | `UNDECIDABLE` | 单会话外推未证；真实密度属 W74 O5 离线判据 | 多会话真实回合采集 + 离线 `run_v2_eval` O5 口径复算 |
| **#7 人类回合起点固定点** | `UNDECIDABLE` | 共享核全局流本轮未转发 `session.idle`（W76/W81/W83 同口径） | 核/桥转发 `session.idle`（或改用可观测的回合边界事件）后重跑固定点对照 |
| **#5 弱内存序可移植性** | `未闭合（登记）` | `SharedRing`/`QSnapshot` 发布序依赖 x86-64 TSO | 移植非 x86 时替换为 release/acquire 或 `mp.Queue`（`E15/B4_ROLLOUT_W81.md §3`） |
| **#8b B4 重启学习收敛速率** | `未闭合（登记）` | 只验证「能重启/回退」，未量化收敛速率 | 长会话 + 强制重启注入的收敛实验 |
| **#8c attestation 轮转** | `未闭合（登记）` | append-only 无保留策略 | 按 data_dir 体积/条数定义保留窗口（后续变更档） |
| **人类闭环 / 产品最终验收** | `未闭合` | 归上级/人类 | 人类 [V] 签收 |

---

## §5 证据 / 代码清单

**证据根**：`test_reports/f38/f38b_w84_gap/20261202T032938Z/`
- `gap_tests.txt`（11 个测试；真正的 red-first 对 = 1，`redfirst.json`）、`pytest_key.txt`（54）、`pytest_extra.txt`（67+57）。
- `redteam_dev.txt` + `redteam_dev.json`（26 PASS）、`w82_L1.txt/json`（10 PASS）、`w82_L2.txt/json`（3 PASS）、`meta.txt`。

**新增**：
- `modules/模块14_崔判官系统/cui/f1/signal_audit.py`
- `modules/模块14_崔判官系统/tests/test_f38b_w84_gap_closure.py`
- `.trae/documents/20261202_模块14_W84产品化查漏补缺.md`
- 本文件 + 上述证据目录

**修改**：
- `modules/模块14_崔判官系统/cui/producer.py`（attestation / 结构化 permission / S6 分类 / SignalAudit / snapshot）
- `modules/模块14_崔判官系统/cui/f1/concurrency/b4/q_snapshot.py`（lag 常量 / barrier / wait_for_version / version 契约）
- `modules/模块14_崔判官系统/cui/f1/concurrency/b4/process_learner.py`（wait_for_publish）
- `modules/模块14_崔判官系统/cui/f1/concurrency/b4/__init__.py`（导出）
- `modules/模块14_崔判官系统/tests/redteam_v2/rtv2_cases.py`（E2B/E3B）
- `modules/模块14_崔判官系统/tests/redteam_v2/rtv2_common.py`（`bash_frame` permission/input）

**未触碰**：`public/**`、`.eureka/**`、共享核/桥（只读）、任何他路实例；未重启/未 kill 非自身 PID。

---

## §6 task_id 台账（rules-7-a §四）

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 本会话（W84 中层） | —（内联执行，未起 subagent） | **当前不可判定**——本会话为被拉起方，未见自身 `task` 工具返回的 `ses_…`；由拉起方（主线程）捕获回填 | 本文件 + 6 项修复 + 测试 + 证据 | 不宣称闭合 |
| 下级 subagent | — | 未拉起（5 项修复共享 `producer.py` 单一写面，拆分会写冲突；按「共享写面不直派叶」内联收口） | — | N/A |
