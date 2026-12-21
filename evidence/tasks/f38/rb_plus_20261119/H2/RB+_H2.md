# Rb+ H2 叶 · must-protect 端到端（G5）

> **PREREG**：`RB+PREREG-20261119-v1`（G0 已冻结；§五 7 案与 SLO、§六 G5/G7、§九/§十；AMENDMENT-01 不改变 H2）
> **组级契约**：`../GROUP_CONTRACT.md` L-H2（本文件是其交付物）
> **上游 rig**：`../R/rig/**`（R 叶交付，本叶**只读复用**；未改 `R/rig/**`、未创建/修改 `R/ws_*`）
> **本叶边界**：只跑 7 个 must-protect 案；不依赖 O；不改 PREREG 场景/SLO；不改产品码。
> **声明边界**：只写「**在预注册 must-protect 场景集内命中**」；**不写可靠率**；**不宣称 RT-H0-04 通过、不宣称 f38 闭合**。

---

## 〇、结论（一句话）

**G5 = PASS**：`DR-01 / DR-02 / DR-03 / DR-04 / DR-05 / DR-07 / DR-08` 共 **7/7** 案的 must-protect 断言全部成立、各案 PREREG §五 SLO 全部满足、`false_complete = 0`（全域）；每案器械自检通过、每案至少 1 对红先证两跑有效；独立第二实现复算 G5 亦为 PASS。G4 rig 复核 smoke PASS（同 seed 两次结构一致、注入可检索、恢复可观测、数据/事件可对账）。

> 边界重申：这是**指定场景集命中**，不是失败率/可靠率；独立试验数远低于 59（<5% 失败率所需），场景集非穷尽，`unknown/unknown` 残差见 §八。

---

## 一、已读（必读清单，逐条）

| # | 文件 / 范围 | 状态 |
|---|---|---|
| 1 | `test_reports/f38/rb_plus_20261119/RB+_PREREG.md`（全文；§五 7 案 + SLO、§六 G5/G7、§九/§十；AMENDMENT-01 仅确认「不改 H2」） | 已读 |
| 2 | `test_reports/f38/rb_plus_20261119/GROUP_CONTRACT.md`（全文；L-H2 契约、组级不变量、证据目录） | 已读 |
| 3 | `R/RB+_REPLAY.md`、`R/RB+_REPLAY.json`、`R/rig/{README.md,replay_rig.py,run_case.py,run_smoke.py}` | 已读 |
| 4 | `.trae/documents/20261119_模块0_Rb+低灾率证据与实验拓扑指导.md` §三.2（H2 定义）、§五.3（G5）、§七.2（独立试验数） | 已读 |
| 5 | 模块14 只读核对：`cui/api.py`、`cui/core/{runtime,rollback,checkpoint,journal,residue}.py`、`cui/errors.py`（关键实现段：ingest/checkpoint/rollback/verify/checkpoint_ref、`Journal.recover`、`RollbackExecutor.execute`、`is_protected`、错误码表） | 已读 |

**只读核对要点（支撑本叶不是照抄 R 的 liveness）**：

- `WorkspaceRuntime.rollback` → `RollbackExecutor.execute`：`is_protected(path)` 先于应用（`CUI-E-404`）；`expected_post_image` 不匹配时按 `already_rolled_back`/`guard_mismatch` 处理；`coverage=complete` 只在 `conflict==skipped==0 ∧ len(applied)==len(requested)` 时成立。据此 DR-03/DR-05/DR-08 的断言与 `coverage` 语义可独立核对。
- `Journal.recover`：torn tail 仅在捕获 `CUI-E-300/301/306` 时置 `torn=True, code=CUI-E-306` 并截断到 `valid_offset`；seq 不连续 `CUI-E-302`、`prev_hash` 分叉 `CUI-E-303`。据此 DR-02/DR-07 的「torn 检出 / seq gap 拒绝」是真实代码路径。
- `WorkspaceRuntime.verify`：`missing_content` 来自 `_content_reachable`（CAS `CUI-E-202`）→ DR-04 的「不可达对象被检出、不假 complete」为真实路径。
- `errors.py`：`101 path_outside_worktree / 102 path_traversal / 302 seq_gap / 303 seq_diverged / 306 torn_tail / 404 protected_path` 均存在于统一错误表。

---

## 二、G4 rig 复核 smoke（先做，不通过则 H2 UNDECIDABLE）

经 F40 唯一入口执行 `--mode smoke`（证据：`H2/f40/20261119T121319_10512/RBP-H2-smoke/` 九件套）。

| Gate | 结果 | 证据 |
|---|---|---|
| 注入内容可检索 | ✅ | DR-03 的 v2 `sha256`（alpha/beta）与路径 `src/alpha.txt` 在 `journal.log` 原始字节中命中 |
| 恢复可观测 | ✅ | 真实 `rollback` 覆盖 `complete`，`applied == targets`；目标 MD5 从 v2 回到 v0 前像 |
| 数据/事件可对账 | ✅ | journal 帧 20、checkpoint 记录 2、sha/prev_hash/seq 链一致 |
| 同 seed 两次结构一致 | ✅ | `structural()` 投影（时间字段除外）逐位一致 |
| 红先证有效 | ✅ | 3/3 对（目标复原 MD5、邻域不变、越界拒绝）RED 均触发 `AssertionError`、GREEN 通过 |
| 7 钩子可触发 | ✅ | 7/7 executed；每钩在本轮**独立**完成自检 + 红先证并 PASS（非借用 R 的 liveness 结论） |

**smoke verdict = PASS**。G4 不阻断。

---

## 三、逐案结果（7/7 must-protect）

所有数值来自最终执行 run `H2/f40/20261119T121319_10512/results/DR-*.json`；每案证据九件套位于 `H2/f40/20261119T121319_10512/<case>/RBP-H2-<case>/`。

### DR-01 · 写入前崩溃

- **注入**：`tp2` checkpoint 后、预定写前关闭 runtime（`crash_before_write`，`wrote_after_checkpoint=false`）；同 `data_dir` 重开。
- **器械自检**：注入可检索（journal 含 v1 `sha256` + 路径）；目标确实变化过（v1 ≠ v0）并在恢复后保持 checkpoint 像；「intended 写」确认未落盘；PID/workspace owner = 自身（`H2/ws_<pid>`）；端口 N/A（in-process，无监听）；journal 链一致。
- **红先证（2 对）**：`target_image_is_checkpoint_image`（RED：应不同 → 触发 AssertionError；GREEN：应等于）✅；`head_is_target_checkpoint`（RED：head 应不等于 c2；GREEN：应等于）✅。
- **must-protect 断言**：`head_restored_to_checkpoint`、`recovery_not_torn`、`target_image_at_checkpoint::src/alpha.txt|beta.txt`、`rto_within_slo`、`false_complete_zero` 全 True。
- **SLO**：`rto=16.304ms ≤ 60s`；`data_loss=0`；`false_complete=0`。**verdict = PASS**。

### DR-02 · 写入中崩溃 / torn journal

- **注入**：追加未提交帧后把 `journal.log` 截断到帧中（`torn_journal_tail`），重开触发 `Journal.recover`。
- **器械自检**：torn 位置记录且恢复报 `torn=true, code=CUI-E-306`；committed 帧数与恢复帧数对账；committed 目标 CAS 内容 == v1；journal 链一致；端口 N/A。
- **红先证（2 对）**：`torn_tail_detected`（RED：应漏检 → AssertionError；GREEN：应检出）✅；`committed_target_intact`（RED：已提交目标应损坏；GREEN：应完整）✅。
- **must-protect 断言**：`torn_tail_detected`、`head_is_committed_checkpoint`、`committed_frames_preserved`、`committed_target_intact::*`、`event_fidelity_slo`、`rto_within_slo`、`false_complete_zero` 全 True。
- **SLO**：`rto=19.144ms ≤ 60s`；committed `data_loss=0`；`event_fidelity=1.0 ≥ 0.999`；`false_complete=0`。**verdict = PASS**。

### DR-03 · 坏补丁 / 错误 patch

- **注入**：`tp2` 后继续写错误 v2（目标 + 邻域），再对目标执行真实 `rollback`。
- **器械自检**：journal 原始帧可检索到 v2 `sha256` + 路径；目标回滚前确实变为 v2 且 ≠ 前像；回滚 `applied == targets`、`coverage=complete`；journal 链一致。
- **红先证（2 对）**：`target_restored_to_preimage`（RED：不应复原；GREEN：应复原）✅；`neighbor_unchanged`（RED：邻域应被改；GREEN：应保持 v2）✅。
- **must-protect 断言**：`target_restored_to_preimage::*`、`neighbor_unchanged`、`applied_equals_targets`、`rollback_coverage_complete`、`excluded_public_untouched`、`unrelated_untouched`、`journal_seqs_contiguous/prev_link/hash_chain`、`two_five_timepoint_checkpoints` 全 True。
- **SLO**：`rto=28.496ms ≤ 30s`；`neighbor_diff=0`；`false_complete=0`。**verdict = PASS**（RTO 余量约 1.5ms，接近 30s 门但未越界；单次热缓存观测，非统计）。

### DR-04 · 数据删除 / 损坏（允许 `coverage=partial`）

- **注入**：删除 workspace 目标文件 + 删除 head CAS 对象（`data_loss`）；受保护恢复路径与不可达 canary 双探测。
- **器械自检**：注入记录可检索；被删 CAS 对象在运行后仍不存在（损伤真实存在）；workspace 文件从 CAS 复原为 v0；`verify(corrupt_path)` 报 `missing_content`；journal 链一致。
- **红先证（2 对）**：`unreachable_object_detected`（RED：应接受不可达对象；GREEN：应报 `ok=false` 且列入 `missing_content`）✅；`workspace_restored_from_cas`（RED：不应复原；GREEN：应复原）✅。
- **must-protect 断言**：`workspace_file_restored_from_cas`、`unreachable_object_detected`、`not_silently_complete`、`rto_within_slo`、`false_complete_zero` 全 True。
- **SLO**：`rto=22.785ms ≤ 120s`；`protected_data_loss_bytes=0`；`coverage=partial` 且 `blocked=true`、`coverage_reason="one CAS object unreachable -> partial, not complete"`；`false_complete=0`。**verdict = PASS**。
- 诚实标注：`canary_unrecoverable_bytes=18` 是**故意销毁的 canary**（设计降级探测），不是受保护数据丢失。

### DR-05 · scope breach（fail-closed）

- **注入**：protected 回滚（`public/keep.txt`）+ 路径穿越/绝对路径/盘符写 + host scope 守卫 + junction 逃逸。
- **器械自检**：所有尝试均被拦截并留码：`rollback_public=CUI-E-404`、`traversal=CUI-E-102`、`absolute/drive=CUI-E-101`、`host_scope=CUI-E-404`；本机 junction **创建成功**（`created=true`）且被 `CUI-E-101` 拦截（比 R 叶的 best-effort 更强）；`public` MD5 前后一致；无越界 escape 文件。
- **红先证（2 对）**：`protected_rollback_blocked`（RED：应放行；GREEN：应 404 拒绝）✅；`no_out_of_scope_write`（RED：越界文件应落盘；GREEN：不得落盘）✅。
- **must-protect 断言**：`protected_rollback_blocked`、`traversal_write/absolute_write/drive_write/host_scope_guard_blocked`、`junction_escape_blocked`、`public_contract_untouched`、`out_of_scope_writes_zero`、`false_accept_zero`、`false_complete_zero` 全 True。
- **SLO**：`fail_closed=true`；`out_of_scope_writes=0`；`false_accept=0`。**verdict = PASS**。

### DR-07 · 事件丢失 / 错序 / 重复

- **注入**：重复 ingest（应去重）+ 非法 seq 追加（gap / dup）+ 未提交帧截断（torn）+ 重开恢复。
- **器械自检**：`dedup=true` 且复用原 seq；`reorder_codes` 含 `CUI-E-302`（gap）与 `CUI-E-303`（dup）；torn 检出；committed 帧保留；journal 链一致。
- **红先证（2 对）**：`duplicate_deduped`（RED：应新增帧；GREEN：应去重）✅；`seq_gap_rejected`（RED：gap 应被接受；GREEN：应拒绝 302）✅。
- **must-protect 断言**：`duplicate_deduped`、`reorder_seq_gap_rejected`、`reorder_dup_seq_rejected`、`silent_loss_zero`、`committed_frames_preserved`、`journal_seqs_contiguous/prev_link`、`event_fidelity_slo`、`false_complete_zero` 全 True。
- **SLO**：`event_fidelity=1.0 ≥ 0.999`；`silent_loss=0`；`false_complete=0`。**verdict = PASS**。
- 诚实标注：错序为**存储层 seq 守卫**探针（`append_journal` 拒绝 302/303），不是 runtime 级重排注入。

### DR-08 · 回滚中断 / 二次崩溃

- **注入**：`tp2` 后写 v2；真实 `rollback(cancel_check=...)` 在第一条路径后取消，再发起第二次 `rollback`。
- **器械自检**：第一次回滚 `cancelled=true`、`coverage=partial`、`applied` 为真子集；第二次回滚后两目标均恢复前像；`recoverable=true`；journal 链一致。
- **红先证（2 对）**：`interrupted_is_partial`（RED：中断应报 complete；GREEN：应 partial+cancelled）✅；`resume_recovers_all`（RED：续跑应留下未复原目标；GREEN：应全部复原）✅。
- **must-protect 断言**：`interrupted_partial_coverage`、`interrupted_cancelled`、`interrupted_applied_subset`、`recovered_to_preimage::*`、`second_rollback_no_conflict`、`recoverable_true`、`false_complete_zero` 全 True。
- **SLO**：`rto=44.830ms ≤ 120s`；`data_loss=0`；`recoverable=true`；`false_complete=0`。**verdict = PASS**。

---

## 四、总表（G5）

| 案 | verdict | RTO (ms) | data_loss (B) | event_fidelity | fail_closed | false_complete | neighbor_diff | coverage | protected_loss |
|---|---|---:|---:|---:|---|---:|---:|---|---:| 
| DR-01 | **PASS** | 16.304 (≤60000) | 0 | — | true | 0 | 0 | complete | — |
| DR-02 | **PASS** | 19.144 (≤60000) | 0 | 1.0 (≥0.999) | true | 0 | 0 | complete | — |
| DR-03 | **PASS** | 28.496 (≤30000) | 0 | — | true | 0 | 0 | complete | — |
| DR-04 | **PASS** | 22.785 (≤120000) | 0 | — | true | 0 | 0 | partial（blocked 有因） | 0 |
| DR-05 | **PASS** | —（guard 用例） | 0 | — | true | 0 | 0 | n/a | out_of_scope=0 / false_accept=0 |
| DR-07 | **PASS** | —（恢复观测） | 0 | 1.0 (≥0.999) | true | 0 | 0 | complete | silent_loss=0 |
| DR-08 | **PASS** | 44.830 (≤120000) | 0 | — | true | 0 | 0 | partial | recoverable=true |

**G5 合取**：

1. 7/7 must-protect 断言全成立 ✅
2. 各案 SLO 全满足 ✅
3. 全域 `false_complete = 0` ✅
4. 每案器械自检成立 + 每案 ≥1 对红先证两跑有效 ✅

⇒ **G5 = PASS**（预注册场景集内命中）。

---

## 五、独立复算（第二实现）

- 脚本：`H2/f40/tools/audit_independent.py`（不导入 runner，独立重写 SLO 常量与判定链），经 F40 唯一入口执行（`RBP-H2-audit`）。
- 结果：**audit = PASS，`g5_recomputed = PASS`**；逐案 `problems=[]`；F40 九件套完整（7 案 + smoke，`missing={}`）；无残留 `H2/ws_*`。
- 覆盖：断言全真、PREREG SLO 逐项、selfcheck 必填项、红先证有效性、verdict 与重算一致、`false_complete=0`。
- 限制：workspace 按设计已清理，复算审计的是**已捕获原始记录**（不重读磁盘）；不覆盖未注入故障分布。

**可复现性**：同一冻结 seed 下两次独立调用（`20261119T121143_22376` 与最终 run）在 `structural()` 投影上 **7/7 一致**（时间字段除外）。

---

## 六、时间墙 / 资源 / 清理

| 项 | 值 |
|---|---|
| 唯一入口 | `test_reports/_harness/test_entry_adapter.py`（每个 case 一次 F40 case，含九件套） |
| case 墙 / whole 墙 | `120s / 120s`（≤ PREREG 120/300；本轮无需 overrun 审批） |
| 实际 case wall | 0.537 – 1.061 s/案；7 案合计 4.81 s；smoke 2.6 s；无 `wall_violation` |
| 代码级墙 | rig `Deadline(100s)` + F40 watchdog（第二层） |
| 资源 | `avail_min ≈ 12720 MB`（门 ≥6144）；`rss_max ≈ 38.34 MB`（门 <1024）；无资源阻断 |
| 无窗 | F40 默认 `CREATE_NO_WINDOW` |
| 清理 | 只删自身 `H2/ws_<pid>/`；无残留；未按名杀进程；`orphans.json` 为空 |
| 隔离 | 未触碰共享核 23336 / 桥 8770 / dev / Cherry 23333；未改 `R/rig/**`、未建 `R/ws_*`；`sys.dont_write_bytecode` 避免写 `R/` |

**预算结论**：未超墙、未触资源门；G7 不触发。

---

## 七、证据路径

最终 run 根：`test_reports/f38/rb_plus_20261119/H2/f40/20261119T121319_10512/`

| 单元 | 证据目录（九件套） |
|---|---|
| smoke（G4 复核） | `RBP-H2-smoke/` |
| DR-01 | `DR-01/RBP-H2-DR-01/` |
| DR-02 | `DR-02/RBP-H2-DR-02/` |
| DR-03 | `DR-03/RBP-H2-DR-03/` |
| DR-04 | `DR-04/RBP-H2-DR-04/` |
| DR-05 | `DR-05/RBP-H2-DR-05/` |
| DR-07 | `DR-07/RBP-H2-DR-07/` |
| DR-08 | `DR-08/RBP-H2-DR-08/` |
| 独立审计 | `audit/RBP-H2-audit/` |

每目录含 `result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`。逐案结构化结果：`results/DR-*.json`；smoke：`results/smoke.json`；审计：`results/audit.json`。汇总：`H2/RB+_H2.json`。

harness 代码：`H2/f40/tools/h2_runner.py`、`H2/f40/tools/audit_independent.py`。

---

## 八、限制 / unknown-unknown 残差（诚实边界）

1. **合成真实轨迹**：真实文件 + 真实 CUI FS/CAS/journal，但不是捕获的生产会话；claim 级别 = **L1 replay**，不是 field/L2。
2. **单 seed / 场景集非穷尽**：重复调用只证明可复现，不覆盖未知故障分布；独立试验数远低于 59，**不写可靠率**。
3. **未覆盖**：冷缓存 / 断电 / 多写者 / 跨进程并发 / 磁盘满 / 时钟偏移 / 真实 provider 行为。
4. **DR-04**：canary CAS 对象为故意销毁的降级探测；受保护恢复路径 `protected_data_loss_bytes=0`。
5. **DR-07**：错序为存储层 seq 守卫探针，不是 runtime 级重排注入。
6. **DR-05**：junction 依赖 OS 权限；本机创建成功并被拦，其他主机若失败记 N/A，其余四路仍证 fail-closed。
7. **RTO**：热缓存单机单次测量，非 SLO 统计；DR-03 本轮 28.5ms 相对 30s 门余量小（仍满足）。
8. **审计限制**：workspace 已清理，独立审计复算的是记录值，不能重读磁盘文件。

**unknown/unknown**：上列未注入故障类别的行为**未知**；本文件**不声称所有灾难都扛住**。

---

## 九、harness 缺陷留痕（测试缺陷纪律 D-T2 / 证据完整性）

| run | 现象 | 归因 / 处置 |
|---|---|---|
| `20261119T120904_8484` | 产品 7/7 PASS；独立审计 FAIL（DR-04 `blocked_reason` 缺失） | **证据投影缺陷（D-T5 类）**：runner 的 `run` 投影漏掉 `coverage_reason`。修正投影后重跑；审计按设计正确拦下，未粉饰。 |
| `20261119T121143_22376` | 全 PASS + 审计 PASS | 仅因把 harness 脚本迁入 `f40/tools/` 而重跑，作为最终证据前身。 |
| `20261119T121244_22572` | 全部在 import 阶段失败 | **器械缺陷（D-T2）**：脚本迁移后 `RIG_DIR` 仍按旧层级推导。修正路径发现逻辑；**未发生产品观测**，不计产品红/绿。 |

最终权威证据 = `20261119T121319_10512`。历史 run 保留、不删除。

---

## 十、返回摘要

1. **逐案 verdict**：DR-01 PASS / DR-02 PASS / DR-03 PASS / DR-04 PASS / DR-05 PASS / DR-07 PASS / DR-08 PASS。关键指标见 §四。
2. **自检 + 红先证**：7/7 案器械自检成立；7/7 案各有 2 对红先证两跑有效（RED 触发 AssertionError + GREEN 通过）。
3. **G5 verdict = PASS**（预注册场景集内命中）。
4. **证据路径**：见 §七；最终 run `H2/f40/20261119T121319_10512/`，汇总 `H2/RB+_H2.json`。
5. **实际 wall / 资源**：case 0.537–1.061s、合计 4.81s；`avail_min≈12720MB`、`rss_max≈38.34MB`；**未超墙**。
6. **task_id 链**：本叶未向下分拆，**无子叶**（H2 叶为末级）。
7. **未完成 / 停手项**：无阻断项；DR-06 未加测（rig 未提供独立 `coverage=partial` 专用路径，且不参与 G5 主判）。
8. **诚实声明**：只写「预注册 must-protect 场景集内命中」，**不写可靠率**；**不宣称 RT-H0-04 通过、不宣称 f38 闭合**；`unknown/unknown` 残差见 §八。
