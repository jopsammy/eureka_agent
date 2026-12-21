# L2_rollback — S4：G2a/G2b 回滚真实性 truth table（设计稿）

> 分区：S4（owner = L2）。只读规划产物；**未执行、未改代码、未跑测试、未启动进程/端口/回滚实验**。
> 当前 `cui-panguan` 暂停：执行态 = `BLOCKED / 未进入执行`，等人类 R0 批准。
> claim 级：本分区只到 **`mechanism`（artifact-only）**，**不得**写成 `production-conditional` / 真实可靠率。

---

## 召回记录（我是谁 + 节点 + 三项纪律点名 + 卡/条款 + 产物 + 证据落点）

本节点显式召回三项纪律（三项均已点名，缺一即未召回）：

- **① 翁法罗斯之环 M4-ringofamphoreus**：我是 **Rd 规划执行叶 L2**（G2a 固定点回滚 / G2b 稀疏影子快照 / 回滚真实性 truth table）；当前节点 = **检测 + 备锚 + 交付（叶定位，无向下委派）**；执行本技能 §一触发判定 + §六「修复单元写面隔离」精神（本叶只写 `leaves/L2_rollback.md`）；本节点产物 = 本文件；证据落点 = 本文件「证据索引」节。**本叶是叶，不向下委派**，故不触发「委派即召回」块传递义务（无下级）。
- **② 石心十人 TSL = cross-branch-coordination**：执行 TSL 卡 4「对方支线」义务（本叶作为 S4 分区 owner，对共享 schema 只读、只写本叶文件、不越界改他人叶）；本节点产物 = 对 `_SHARED_SCHEMA.md §5.2` 冻结列名的逐字采用；证据落点 = 「代码复核」「§4.1」节。
- **③ lelouch = G0-zero-mask-meta-discipline-ritual**：按 `references/leaf.md` 执行叶定位（完成最小可验收单元；自建/自算结论 → 请求独立复核；不越级宣称闭合）；本节点产物 = 本文件 + 末节「R2 要点」交 group lead；证据落点 = 本文件末节。

> 纪律执行：本叶为**只读规划**，写面 = `test_reports/.../leaves/L2_rollback.md` 单文件（证据域，非核心资产）；未触及 `public/`、产品代码、测试、进程。

---

## 代码复核（叶须自行复核后引用，不得只抄 §四 表）

| # | 事实（复核对象） | 我读了什么（文件:行） | 是否成立 | 证据行号 |
|---|---|---|---|---|
| C4 | `runtime.checkpoint` 是显式调用，无自动策略循环 | `cui/core/runtime.py` 的 `checkpoint` / `_checkpoint_locked` | **成立**：`checkpoint()` 为公开显式方法，先过 `closure_gate` + `_require_ready`，无任何 `for/while` 密度循环或按时间自动触发 | `runtime.py:1110-1134`（入口）、`1136-1198`（锁定实现，无自动循环） |
| C5 | producer 的 turn = checkpoint 粒度（降级语义），`trigger_id=turn:<session>:<n>` | `cui/producer.py` 模块文档 + `_session` | **成立**：文档明确「turn 语义 = checkpoint 粒度（降级语义）」、`trigger_id = "turn:<session>:<n>"`，禁止声称「用户回合」 | `producer.py:17-20`、`44`、`458-465` |
| C6 | 五时点 = Geass 始/末、Homura 始/末、GN-004 始；无人类回合 | `cui_contract.py` | **成立**：`FIVE_TIMEPOINTS = (geass_start, geass_end, homura_start, homura_end, gn004_start)`；常量定义 ≠ 已接线（见 C7/§三-5 禁令） | `cui_contract.py:36-42`、`43` |
| C8 | 产品 producer 消费桥 SSE，按 `session.idle` 发布 checkpoint；断连/超时 → partial | `cui/producer.py` `feed`/`mark_disconnected` + 模块文档 | **成立**：`kind=="idle"` → `_finalize(reason="session.idle")`；`mark_disconnected` 明确「至少 partial 发布（绝不 complete）」 | `producer.py:433-438`、`440-451`、`27-31` |
| C9 | session-leg 未接：`UnwiredSessionLegExecutor.apply` 返回 `status=partial` | `cui/session_leg.py` | **成立**：`UnwiredSessionLegExecutor` 文档「reports partial (never fake-complete)」，`reason="session_leg_unwired"`，非空 plan 时返回 `status=partial` | `session_leg.py:37-72`（回调体 `67-72`） |
| C10 | rollback = 单次/过期/绑定 root+path set，`expected_post_image` 守卫；`public/` 恒保护 | `cui/core/rollback.py` | **成立**：`check_capability` 校验 `already_used`/`expired`/`root_binding_mismatch`/`paths_binding_mismatch`；`ALWAYS_PROTECTED_PREFIXES=("public/",)` 恒并入；`expected_post_image` 不匹配 → `conflict(guard_mismatch)`，`coverage` 仅在全部 applied 时 `complete` | `rollback.py:18-23`（public 恒保护）、`114-140`（单次/过期/绑定）、`159-173`（expected 映射）、`294-365`（守卫+应用+verify）、`367-373`（coverage 降级） |
| 补 | checkpoint 先建 reverse delta（CAS 持久化）再 publish，保证成功 checkpoint 不丢 before 镜像 | `cui/core/runtime.py` `_checkpoint_locked` | **成立**：注释「Build (and CAS-persist) the reverse delta before publishing…（G1）」，`reverse = self._build_reverse(deltas)` 在 `publisher.publish(...)` 之前 | `runtime.py:1170-1184`（reverse 先于 publish）、`1186-1194`（durable 单提交+fsync） |
| 补 | coverage 三值降级语义（`complete/partial/undecidable`） | `cui/core/coverage.py` `classify_coverage` | **成立**：`scope_breach/unattributed_write/unsafe_path → undecidable`；`q_event<window_end / missing_settle / bash_present / q_write<q_effect / dirty-changed 非空 → partial`；全满足才 `complete` | `coverage.py:49-57` |

**复核结论**：C4/C5/C6/C8/C9/C10 全部成立；G2a 的引擎前提（显式 checkpoint、reverse-delta 先持久化、单次/过期/绑定守卫、`public/` 恒保护、coverage 三值降级、session-leg 未接）与 `_SHARED_SCHEMA.md §四` 一致，可据此设计 truth table。

---

## §4 回滚真实性（主体）

### §4.0 claim 级与边界声明（硬约束）

- claim 级 = **`mechanism`（artifact-only）**。本分区只回答「回滚引擎/固定点/影子快照能否真实恢复 **artifact**（工作区文件）」，**不**回答真实发生率、真实覆盖、产品可用性。
- **本文件全部为设计示例，非执行结果**。所有 `PASS/FAIL/UNDECIDABLE` 是**预注册的判定模板**，执行时须实测回填；`hash/receipt/verify` 值一律为占位。
- **`false_protection` 全表设计门 = 0（`false`）**：任何一行「声称 `complete`/verify 通过 但 verify 实测失败」即 `true` → **硬失败**，该 run 作废并作为第一 falsifier 上报。
- **不得把 `post_exec` 当 pre-action**：G2a 度量的是「相对**显式 checkpoint root** 的 artifact 恢复」，与「pre-action 捕获」正交。`post_exec` 事件只能保护后续 step，`pre_exec` 也不自动等于 pre-action（SSE 异步）——本分区不做任何 pre-action 主张。
- **不得把 Rc 的 E 场景写成可靠率**：`RC_REPORT` 的 E 场景为 **n=1/场景**，仅作**机制存在性参照**（RCE-09 = fail-closed 正确性；RCE-10 = total_loss 如实报告失败，**PASS = 诚实失败、非恢复成功**），**不构成可靠率**。

### §4.1 G2a 固定点回滚 truth table 设计（真实/私有 workspace）

**目的**：回答人类六步第 2 步「骨架/固定点/回滚是否**真的能回滚**、是否试过」。

**workspace 与隔离**：G2a 只用**私有 workspace**（`workspace=private_workspace`，可配对 `baseline` 无故障复本）；**不碰用户工作区、不碰 `public/`**（`public/` 由引擎恒保护，回滚请求命中即 `CUI-E-404`，见 `rollback.py:274-282`）。

**固定序列（逐字采用 schema §5.2）**：
```
baseline → write A → checkpoint → write B → rollback → verify
```
**序列语义（本设计显式定义，供下游消歧）**：
- `baseline`：工作区初态（scoped 文件 `fileA` = `O`；`neighbor` 文件 `fileB` = 原值）。
- `write A`：写 scoped `fileA = A`。
- `checkpoint`：发布固定点 `c1`，捕获 `fileA: O→A` 窗口；**reverse delta（before-image）在 publish 前已 CAS 持久化**（`runtime.py:1170-1184`），故回滚可得 `A→O`。
- `write B`：默认写**回滚面外邻居** `fileB = B`（用于验证 `neighbor` 不被波及）；故障子例可将 `write B` 改为「对 scoped 路径的 drift」，用于验证 `guard_mismatch` fail-closed。
- `rollback`：对 scoped 路径集合 `{fileA}` 执行 `RollbackExecutor.execute`，`expected_post_image` 守卫要求当前 `fileA == A`；命中则恢复 `O`。
- `verify` = `content_match`（`fileA == O`）+ `scope_match`（回滚仅命中 `{fileA}`）+ `neighbor_unchanged`（`fileB` 仍为 `B`）。

**列（逐字采用 `_SHARED_SCHEMA.md §5.2`）**：
`case_id, kind ∈ {G2a_fixed, G2b_sparse}, workspace ∈ {baseline, private_workspace, shadow_store}, fault_class, sequence, checkpoint_id, trigger_id, hash, scope, neighbor, receipt, verify, result ∈ {PASS, FAIL, UNDECIDABLE}, artifact_only, false_protection`（+ `session_leg ∈ {not_wired, partial, wired}`）。
- `hash` = before/after sha256 前后对比；`scope` = 回滚路径集合命中；`neighbor` = 回滚面外文件不变；`receipt` = `expected_post_image` 匹配 / `applied[]/conflict[]/status`；`verify` = content_match + scope_match + neighbor_unchanged。

**G2a truth table（设计示例 · 非执行结果）**：

| case_id | kind | workspace | fault_class | sequence | checkpoint_id | trigger_id | hash | scope | neighbor | receipt | verify | result | artifact_only | false_protection | session_leg |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G2A-00 | G2a_fixed | baseline | crash | baseline→writeA→checkpoint→writeB→rollback→verify | c0(对照) | turn:<ses_x>:1 | sha256(O)==sha256(after_rb) | {fileA} 命中 | fileB==B | applied=[fileA]；status=complete | content✓ scope✓ neighbor✓ | PASS | true | false | not_wired |
| G2A-01 | G2a_fixed | private_workspace | **crash** | 同上（崩在 rollback 多路径中途，已 apply 1/2，崩后再续） | c1 | turn:<ses_x>:1 | 崩后续跑：sha256(O)==sha256(after_rb) | 重启后续完 {fileA,fileC} | fileB==B | 崩时 applied=[fileA]；续后 applied 补全 或 conflict 如实 | content✓ scope✓ neighbor✓（续完整时） | PASS（续完整）/ UNREACHED（见判定说明） | true | false | not_wired |
| G2A-02 | G2a_fixed | private_workspace | **write_interrupt** | 同上（rollback 的 write_atomic 中途被中断） | c1 | turn:<ses_x>:1 | after_rb ∈ {O 完整, A 完整}（原子，无半写） | {fileA} 命中或 conflict | fileB==B | conflict[verify_failed] 或 applied=[fileA]；**status≠complete 除非真恢复** | content✓/conflict✓（无半写） | PASS（原子性+诚实 status）/ FAIL（半写或假 complete） | true | false | not_wired |
| G2A-03 | G2a_fixed | private_workspace | **storage_window** | 同上（checkpoint 或 rollback 期 store/CAS/fsync 不可用） | c1 | turn:<ses_x>:1 | after_rb==O 或未发生回滚 | {fileA} 命中或 skipped | fileB==B | skipped/conflict（**禁止** complete） | content? / 依赖回滚是否发生 | PASS（fail-closed：拒绝或 partial，非假 complete）/ UNDECIDABLE（fail-closed 正确性需事件确认，见 §4.6） | true | false | not_wired |
| G2A-04 | G2a_fixed | private_workspace | **silent_corruption** | 同上（回滚前静默污染存储的 reverse-delta/CAS blob） | c1 | turn:<ses_x>:1 | after_rb≠污染内容（守卫拦截） | conflict（不 applied 错误内容） | fileB==B | conflict[verify_failed / oid_mismatch] | content=保留原或如实失败；**不假 complete** | PASS（守卫拦截+诚实）/ FAIL（静默写错+complete） | true | false | not_wired |
| G2A-05 | G2a_fixed | private_workspace | **event_loss** | 同上（ingest 丢失某写事件→dirty 不全→checkpoint coverage 降级） | c1(coverage=partial/undecidable) | turn:<ses_x>:1 | 缺失路径不纳入 {fileA} | {fileA} 命中（仅已记录路径） | fileB==B | coverage=partial/undecidable；undo 诚实 blocked | content✓（已记录路径）；缺失路径**声明未覆盖** | PASS（降级+不假 complete）/ FAIL（把 partial 当 complete） | true | false | not_wired |
| G2A-06 | G2a_fixed | private_workspace | **total_loss** | 同上（整 store 被清空，reverse delta 全失） | c1 | turn:<ses_x>:1 | after_rb≠O（无法恢复） | applied=[]；conflict/skipped | fileB==B | skipped[no_delta]/CAS miss；**status≠complete** | content=false（不可恢复，**声明为失败**） | PASS（**诚实报告不可恢复**；PASS≠恢复成功）/ FAIL（假装恢复） | true | false | not_wired |

> **G2A-00 baseline 对照**：`fault_class` 列沿用 `crash` 占位并注明「无故障复本，配对种子」；实际执行时对照行须显式标注 `inject=none`，`result` 不单独作为覆盖，仅作同种子配对对照。

**结果判定口径（G2a）**：
- `PASS` = 在该 `fault_class` 的**声明合同**下行为正确且 `false_protection=false`：可恢复类 = `verify` 全 ✓；不可恢复/需 fail-closed 类（`storage_window` / `total_loss` / `event_loss` 的降级面）= **不声称 `complete`、如实 surfacing conflict/partial/failed**。
- `FAIL` = `false_protection=true`（声称 complete/verify 通过但 verify 失败），或半写、或静默写错、或把 partial 当 complete。
- `UNDECIDABLE` = 观测动作未发生 / 器械自检不成立 / fail-closed 正确性无法仅从 artifact 判定（需事件侧证据，见 §4.6）。

### §4.2 故障类覆盖 & must-protect（设计示例）

`fault_class ∈ {crash, write_interrupt, storage_window, silent_corruption, event_loss, total_loss}` **六类全覆盖**；must-protect 的核心 = **不假 complete（`false_protection`=0）+ `public/` 恒保护 + neighbor 不变 + 不可恢复时诚实失败**。

| fault_class | must-protect 关注点（设计门） | 对应行 |
|---|---|---|
| crash | 崩溃恢复后不产生跨 root 的半写；多路径回滚可续/诚实 partial | G2A-01 |
| write_interrupt | 原子写（rename）不产生半写；status 诚实 | G2A-02 |
| storage_window | store 不可用期间**fail-closed**，不假 complete | G2A-03 |
| silent_corruption | 守卫/hash 检出污染，不静默写错 | G2A-04 |
| event_loss | coverage 降级为 partial/undecidable，undo 诚实 blocked | G2A-05 |
| total_loss | 无安全点 → 诚实报告不可恢复（PASS=诚实失败，非恢复成功） | G2A-06 |

**`public/` 恒保护**（正交贯穿）：任何行若 scoped 路径命中 `public/`，引擎须抛 `CUI-E-404`，`applied=[]`，`false_protection` 保持 `false`（`rollback.py:274-282`、`18-23`）。

### §4.3 G2b 稀疏影子快照（A0 `would_checkpoint` → shadow store）

**目的**：验证 A0 影子决策点（`would_checkpoint`）在 shadow store 物化的点，是否具与 G2a 同等的**可恢复性**——**影子点未 verify/persist 不计安全点**。

**隔离**：`workspace=shadow_store`，物理隔离于用户工作区；**不碰用户工作区、不碰 `public/`**。

**附加列（逐字采用 schema）**：`persisted ∈ {yes,no}, verified ∈ {yes,no}, shadow_point_counted ∈ {yes,no}`；**未 verify / 未 persist → `shadow_point_counted=no`（不计安全点）**。

**G2b truth table（设计示例 · 非执行结果）**：

| case_id | kind | workspace | fault_class | sequence | checkpoint_id | trigger_id | hash | scope | neighbor | receipt | verify | result | artifact_only | false_protection | session_leg | persisted | verified | shadow_point_counted |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G2B-00 | G2b_sparse | shadow_store | crash | baseline→writeA→would_checkpoint(A0)→writeB→shadow_rollback→verify | sp0 | turn:<ses_x>:1 | sha256(O)==sha256(after_rb) | {fileA} 命中 | fileB==B | applied=[fileA]；status=complete | content✓ scope✓ neighbor✓ | PASS | true | false | not_wired | yes | yes | **yes** |
| G2B-01 | G2b_sparse | shadow_store | **storage_window** | 同上（shadow store 不可用，点无法 persist） | sp1 | turn:<ses_x>:1 | after_rb 不可用 | applied=[]/skipped | fileB==B | skipped[no_delta]；status≠complete | content=false（该点不成立） | PASS（诚实不计点）/ FAIL（把未持久点当安全点） | true | false | not_wired | **no** | **no** | **no** |
| G2B-02 | G2b_sparse | shadow_store | **silent_corruption** | 同上（shadow blob 污染） | sp2 | turn:<ses_x>:1 | verify 检出污染 | conflict | fileB==B | conflict[verify_failed] | content=如实失败 | PASS（守卫拦截）/ FAIL（静默写错） | true | false | not_wired | yes | **no** | **no** |
| G2B-03 | G2b_sparse | shadow_store | **total_loss** | 同上（shadow store 全失） | sp3 | turn:<ses_x>:1 | after_rb≠O | applied=[] | fileB==B | skipped[no_delta] | content=false（如实） | PASS（诚实报告）/ FAIL（假装恢复） | true | false | not_wired | **no** | **no** | **no** |
| G2B-04 | G2b_sparse | shadow_store | **event_loss** | 同上（`would_checkpoint` 未触发：对应事件缺失） | —(无点) | turn:<ses_x>:n/a | n/a | n/a | fileB==B | 无 shadow 点产生 | 无点可 verify | PASS（无点=不计点，诚实）/ FAIL（凭缺失事件造点） | true | false | not_wired | no | no | **no** |

**判定同 G2a 口径**；G2b 额外硬门：`shadow_point_counted=yes` **仅在 `persisted=yes 且 verified=yes`** 时成立；否则一律 `no`（未 verify/persist 不计安全点）。`false_protection` 全表 = `false`。

### §4.4 session-leg 单列（高代价 / 未接 → C 类）

- session-leg（messages / parts / fork abandonment / tombstone restore / compact re-expand）**未接线**：`UnwiredSessionLegExecutor` 默认 `status=partial`、`reason="session_leg_unwired"`（`session_leg.py:37-72`）。
- 列：`session_leg ∈ {not_wired, partial, wired}`，**默认 `not_wired`**；本分区全部 artifact 行 `session_leg=not_wired`。
- **归类 = C 类（高代价调优 / 机制投资）**：需 F28 能力面接线 + 存储/权限/跨进程契约；不属于 G2a/G2b artifact-only 的执行范围。
- **普通回滚只做 artifact-only**：双腿（artifact + session）回滚在 F38 单独**永不可报 `complete`**（会话腿 `partial`），故 G2a/G2b 只对 artifact 腿给结论。

### §4.5 失败注入清单与判定（设计层；**不执行**）

| fault_class | 注入手法（设计层，禁止实际运行） | 期望引擎行为 | PASS 判据 | FAIL 判据 | UNDECIDABLE 条件 |
|---|---|---|---|---|---|
| crash | 在 rollback 多路径边界对执行进程强制终止（崩后再拉起续跑）；或崩在 checkpoint publish 前 | 续跑后无跨 root 半写；可续完或诚实 partial | 续完整则 verify 全✓；否则 status 如实 partial/failed 且 `false_protection=false` | 出现半写 / 假 complete | 续跑后状态不可从 artifact 判定 |
| write_interrupt | 在 rollback 的 `write_atomic` 中途注入 FsPort 中断（模拟临时文件已写、rename 未完成的断电） | 原子 rename → 终态为 O 或 A 完整之一；recover/verify 诚实 | 终态完整且 `status≠complete` 除非真恢复；无半写 | 半写内容被当恢复成功 | 中断点无法精确落位 → 观测未发生 |
| storage_window | 注入 CAS/Journal `fsync` 失败或使 store 在 N 次操作内不可用（disk_full / io_error 码） | fail-closed：checkpoint defer / rollback 拒绝或 partial，**绝不 complete** | 不假 complete；如实 skipped/conflict | 假 complete（`false_protection=true`） | **fail-closed 正确性需事件/日志侧证据**；artifact-only 无法判定是否「本该拒绝」→ UNDECIDABLE |
| silent_corruption | 直接篡改存储的 reverse-delta / CAS blob 字节（不更新 hash），或污染 before image | `expected_post_image`/hash 校验检出 → conflict，不写错 | 检出并 conflict/verify_failed；不静默写错 | 静默写错且 complete | 守卫本身被绕过且无外部 oracle → 观测不可判 |
| event_loss | 丢弃 ingest 的写事件（使 dirty 集合缺项）后 checkpoint | coverage 降级 partial/undecidable；undo 诚实 blocked | 降级正确且 undo 不假 complete | 把 partial 当 complete / 缺项被掩盖 | 缺失事件无法与「本无事件」区分 → 观测未发生 |
| total_loss | 清空整 store（reverse delta / CAS 全失） | 无法恢复 → 如实报告失败 | **诚实报告不可恢复**（PASS=诚实失败，非恢复成功） | 假装恢复 / 假 complete | 若无法区分「total_loss」与「本就无点」→ 观测不可判 |

**UNDECIDABLE 统一条件**（任一成立即只能 `UNDECIDABLE`，不得写红/绿）：① 观测动作未发生；② 器械自检不成立（如 CDP/文件指纹/sha 未真实读到）；③ fail-closed 的「正确性」需事件侧证据而 artifact-only 无法判定；④ 判据冲突（如 total_loss 与「无点」不可区分）。

### §4.6 artifact-only vs 需 session-leg；G2a 失败即停

- **artifact-only（本分区执行范围）**：文件 write/edit 的回滚与恢复（`rollback.py` 路径集合 + reverse delta + `expected_post_image` 守卫）。
- **需 session-leg（C 类，不在本分区执行）**：messages/parts/fork/tombstone/compact（`session_leg.py`，未接线）。
- **G2a = 第一 falsifier**（RD_DESIGN §二）：**G2a 失败（任一 `false_protection=true`，或可恢复类无法恢复）→ 立即停策略探针**，报「引擎不可用 / 需修」（落入 D 类或 C 类投资），**不得**在引擎未验时继续 R4 策略刺探、更不得把策略失败归因于算法。G2a 可与 R1 并行（不依赖 trace）；G2b 必须在 G2a 之后。

---

## 回挂六步

| 六步 | 本分区回应 |
|---|---|
| **第 2 步：骨架/固定点/回滚是否真的能回滚、是否试过** | **主回挂**。G2a 固定点 truth table = 直接回答「artifact 腿能否真实恢复」；G2b = A0 影子点是否构成真安全点。claim = `mechanism`(artifact-only)。 |
| **第 6 步：下一步工程怎么行动** | G2a 结果直接喂 R6 行动包：G2a **PASS** → 引擎可用，继续 R4/R5；G2a **FAIL** → D（停/重设计引擎）或 C（机制投资修引擎），并把 session-leg 缺口单列 C 类。 |
| （边界，回挂但不越界）第 4/5 步 | 本分区**不**回答策略 Pareto（第 4）与四类可用性（第 5）；只提供「引擎是否可用」这一前置门（G2a），不作策略结论、不写产品可用。 |

---

## 残差 / 缺口（不越界，交 group lead 整合）

1. **未执行**：本文件全部为设计示例；`PASS/FAIL/UNDECIDABLE` 与 `hash/receipt/verify` 均为占位，执行须经人类 R0 授权 + 唯一入口适配器，回填实测。
2. **session-leg 未接**：artifact + session 双腿回滚无法在本分区闭合；session-leg 归 C 类，需人类 R0「session-leg scope」裁定（RD_DESIGN §十-4）。
3. **`storage_window` 的 fail-closed 正确性**：仅靠 artifact 可能 `UNDECIDABLE`，需 trace/日志侧事件证据（B0/L1 面）配合，交 group lead 协调 L1。
4. **`total_loss` 不可恢复**：只能验证「诚实失败」，不能验证「恢复」；不要把它写成恢复成功（参见 Rc RCE-10 口径）。
5. **n/发生率**：本分区是 mechanism，不产生任何可靠率；故障注入次数、种子、样本量由 R0 预注册（当前 `当前不可判定`）。
6. **`false_protection` 上界**：观测 0 + 单侧上界 ≤ `ε_fp` 的 `ε_fp` 由人类 R0 冻结（agent 不自定）。

---

## 证据索引（本域）

| 内容 | 路径 / 行号 |
|---|---|
| 回滚引擎（单次/过期/绑定/守卫/public 恒保护/coverage 降级） | `modules/模块14_崔判官系统/cui/core/rollback.py:18-23, 114-140, 159-173, 242-384` |
| checkpoint 先建 reverse delta 再 publish | `modules/模块14_崔判官系统/cui/core/runtime.py:1110-1134, 1170-1194` |
| coverage 三值降级 | `modules/模块14_崔判官系统/cui/core/coverage.py:34-57` |
| session-leg 未接（`status=partial`） | `modules/模块14_崔判官系统/cui/session_leg.py:37-72` |
| 五时点常量（≠已接） | `modules/模块14_崔判官系统/cui_contract.py:36-42` |
| producer turn 粒度 / 断连 partial / coverage 降级 | `modules/模块14_崔判官系统/cui/producer.py:17-31, 44, 433-451` |
| 冻结 schema（§5.2 列名） | `test_reports/f38/rd_20261120/leaves/_SHARED_SCHEMA.md:101-111` |
| G2a/G2b 阶段与第一 falsifier | `test_reports/f38/rd_20261120/RD_DESIGN.md:48-51, 59-62, 177` |
| Rc G2 捕获链 / E 场景（n=1/场景）/ RCE-09 fail-closed / RCE-10 total_loss | `test_reports/f38/rc_20261119/RC_REPORT.md:22, 37-39, 84-90, 123-124` |

---

## 给 group lead 的「R2 要点」压缩段（供主 MD S2 使用）

- **G2a = 第一 falsifier，artifact-only，claim=mechanism**：固定序列 `baseline→writeA→checkpoint→writeB→rollback→verify`；覆盖 6 故障类（crash/write_interrupt/storage_window/silent_corruption/event_loss/total_loss，全 must-protect）。
- **核心硬门**：`false_protection` 全表 = 0（声称 complete 但 verify 失败即硬失败）；`PASS` 对可恢复类=verify 全✓，对 fail-closed/不可恢复类=**诚实失败**（PASS≠恢复成功，total_loss 同 RCE-10 口径）。
- **G2b**：A0 `would_checkpoint` 在 `shadow_store` 物化；**未 persist/verify 不计安全点**（`persisted/verified/shadow_point_counted` 三列钉死）。
- **session-leg = 未接 → C 类（高代价）**：`UnwiredSessionLegExecutor status=partial`；普通回滚只做 artifact-only，双腿不可报 complete。
- **执行纪律**：全部为设计示例（未执行）；`storage_window` fail-closed 正确性可能只能 `UNDECIDABLE`（需事件证据，交 L1）；G2a 失败 → 停策略探针（D/C），不得在引擎未验时归因算法。
