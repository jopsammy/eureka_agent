# GN-004 R4 窄复审 · WP-05 · B-1（全部隔离出口授权 + flag/classify）

- 日期：2026-11-16
- 审查对象：`landing/GL_A/WP05/**` 的 B-1 修复与证据；对照 `GROUP_CONTRACT_STRICT.md` §1.2 / §2 / §2b 原文；产品 `cui/core/freshness.py`（只读）
- 审查边界：**不修改产品/契约**；本轮只写 `gn004/WP05_R4/**`
- **O1 加载判定**：审查对象 = 实现叶产物 + 其证据（B-1 行为面）；f37 四锚仅作**基线判据**读取，非审查对象本体 ⇒ 未加载 `G3-gn004-eurekaspec-review`（按 `AGENTS §6.1 O1`：按对象判定，不按 T1/T2/T3 标签）

## 1. 结论

**警示放行（CAUTION-PASS）**。B-1 的三项硬要求在本轮独立复测中全部成立；但发现 1 项**未覆盖构造下的契约不变量失配**（O-1）与 3 项登记/证据面观察项（O-2..O-4），须在人类 `[V]` 前处理或显式定性。

- 无 HARD；未触发 SB-A/SB-B/SB-C。
- `can_close_wp05` 仍应保持 `false`（本轮不改变该结论）。

## 2. 读取实体（独立读取，非摘要）

| 类别 | 路径 |
|---|---|
| 组包 | `landing/GL_A/WP05/{GROUP_CONTRACT_STRICT.md, STRICT_RESULTS.md, CLOSEOUT.md, RESULTS.md, ledger.json}` |
| 证据 | `landing/GL_A/WP05/strict_evidence_20261116_b1_final/summary.json`、`...b1_final/b1_capture_1e4/stdout.log`、`...b1_final/b1_f38/stdout.log` |
| 证据 | `landing/GL_A/WP05/strict_evidence_20261116_b1_independent_final/{summary.json, VERIFY_B1_INDEPENDENT_FINAL.md, b1_unit_facts.json, b1_f38_facts.json, b1_capture_1e4_facts.json, b1_independent_observations.json}` |
| 探针 | `landing/GL_A/WP05/probes/b1_independent/{probe_quarantined_exits.py, probe_capture_1e4.py}`（只读核对其构造） |
| 变更档 | `.trae/documents/20261115_模块14_WP05_八态迁移扩展.md`（§6.2 B-1 / §6.3） |
| 四锚 | `.trae/specs/f37-anchor-discovery/tasks.md`（§2 WP-05 行、§3.2 WP-05 行）、`checklist.md` §1（C-AD-8/9/12 行） |
| 产品 | `modules/模块14_崔判官系统/cui/core/freshness.py`（`transition` 520-601、`_record_blocked` 603-624、`classify` 260-309 / 669-672、`on_repair` 1079-1122、`on_draining` 1061-1077、`on_close` 780-788、`_recompute` 1337-1367） |
| 测试 | `modules/模块14_崔判官系统/tests/test_cui_freshness_lifecycle.py`（`QuarantinedAllExitsAuthTest` 等） |
| 本轮自建证据 | `gn004/WP05_R4/probe_gn004_wp05_r4.py`、`gn004/WP05_R4/evidence/**`（adapter run `20261116T051748Z_20132`、`20261116T051823Z_18552`） |

## 3. 核心证据（实体证据，逐项条件标注）

### 3.1 器械自检（先于任何红/绿判定）

- 产品指纹实测 `sha256 1ae7419ebe3d1a4f8a0bb8b6420f5367d3d7599057b3227365cfcbdd9613ca28 / size 55069` = ledger `code_fingerprint` = `strict.product_sha256` = 独立叶报告所记指纹（**三方一致**，`EC-3`）。
- 测试文件实测 `sha256 a75bcd4e95aa28f71895791c5341d4bb1267088cccd06797c96b2495e4a2a58f / size 24235` = ledger 记录。
- 被测模块解析路径 = 该产品文件（probe `selfcheck_module_path=true`）。
- 构造命中：`build(QUARANTINED)` 后 `state=QUARANTINED`、`quarantine_flag=true`（`selfcheck_builders=true`，8/8 态构造全部命中）。
- 红先证 3/3 成立（`red_first_established=true`）：未授权出口误期望 INITIALIZING 必红（实测 `QUARANTINED`）；分类器误期望 FRESH=DRAINING 必红；对未布防构造误期望 `classify==state` 必红。

### 3.2 B-1 三项硬要求（本轮独立复测，18/18 gated checks PASS）

| 要求 | 判据 | 实测 | 条件 |
|---|---|---|---|
| 全部 `QUARANTINED→*` 出口须 `authorized_by` | `REBUILDING/INITIALIZING/DRAINING` 无授权 → blocked `authorized_by_required`，`flag/integrity/op` 不变 | 3/3 blocked；空串/空白/非字符串/`None`/缺 mapping 5 型 × 3 出口全 blocked；`op_in_progress` 保持 `none` | `HC-1` `HC-2` `EC-3` |
| 授权后 `quarantine_flag` 清、`classify()==state` | 三出口有授权 → 落态 + 清 `_quarantine_flag`/`_integrity` + 置对应 op + `classify()==target` | 3/3 成立（`REBUILDING/rebaseline`、`INITIALIZING/cold_init`、`DRAINING/drain`）；`integrity=corrupt` 变体同样成立 | `HC-1` `SC-2` |
| 未授权 blocked / flag 不变 | `_record_blocked` 审计含 evidence；不清任何隔离标记 | 成立（审计 `from/to/reason` + evidence 全量） | `SC-3` |
| `on_repair` 不绕过 | 无授权 blocked；非隔离 blocked `repair_requires_quarantined`；有授权 → REBUILDING + 清标记 | 3/3 成立 | `SC-2` |
| `on_draining` 不绕过 | 隔离态无授权 blocked 且**不先改** op；有授权 → DRAINING；非隔离保持旧行为 | 3/3 成立（blocked 时 `op=none`） | `SC-2` |
| 表不变 | 8 态 / 56 对 / 40 合法全落 / 16 非法全 blocked `illegal` | 8/40/16/56；40/40 落地；16/16 blocked | `C-AD-9` |
| 唯一写入口 | 全文件仅 `__init__` 与 `transition` 直接写 `_state` | 成立（`freshness.py:431/582`） | `EC-2` |
| 1e4 捕获 | tracker `expect(10000)` + `observe_event` ×1e4 | `expected/observed=10000/10000`、`ratio=1.0`、`add=10000` | `HC-3` |
| 40 tests | 测试文件 `def test_` 计数 + 复跑 | 40 个；adapter `r4_unit` **40 passed**（`20261116T051823Z_18552`） | `EC-3` |
| f38 | 四文件回归 | adapter `r4_f38` **103 passed + 37 subtests**（同上 run_id，wall 11.856s，orphans `[]`） | `EC-3` |

> 三条证据链独立：① 产品代码静态路径（`previous == QUARANTINED` 的 gate 在 `_LEGAL_PAIRS` 判定之后、状态写入之前，`freshness.py:558-580`）；② 本轮新探针（不复用实现叶/L4/独立叶任何断言）；③ 实现叶/独立叶既有 F40 证据。

### 3.3 既有证据复核（非自述）

- `strict_evidence_20261116_b1_final/summary.json`：run `20261116T050029Z_22668`，`PASS=2/FAIL=0`，`avail=11259.2MB`，`no_window=true`。
- `strict_evidence_20261116_b1_independent_final/summary.json`：run `20261116T050555Z_7732`，`PASS=5/FAIL=0/BLOCKED=0/UNDECIDABLE=0/STALL=0/TIMEOUT=0`，`wall_actual_total=15.109s`（"独立 5/5" 成立）。
- 该目录 `b1_unit_facts.json`=`40 passed`；`b1_f38_facts.json`=`103 passed, 37 subtests`；`b1_capture_1e4_facts.json`=`10000/10000 ratio 1.0 add 10000`（均带 output_tail 与机判 checks）。
- `b1_independent_observations.json`：`selfcheck.observed_target_object=true`、26 checks 全 true、`legal_pairs_landed=40`、`illegal_pairs_blocked=16`。

### 3.4 B-2：tasks §3.2 task_id 回填（`HC-3`）

- `tasks.md:225` WP-05 行已逐字登记：B-1 L1 `ses_e1d524781ffe3kXeEGknONX3kH`、独立 `ses_e1d4c1ec3ffeinQOnSmzJPj4z5`、strict L1 `ses_e1d826980ffejgIKCCRHvcdVMD`、L3 `ses_e1d7a0320ffeo0wlnQY40DZCjs`、基线 `ses_e2080d840ffeV3qVl8oqA3muYM`、L4 `ses_e2069485cffeuWA06GAHM3Lisf`。
- `ledger.json` 对应条目逐字一致（含 `leaves[]` 四处）。**B-2 成立**。

### 3.5 观察项（非阻断）

**O-1（`SC-3` `EC-1` `HC-1`）未布防 QUARANTINED 构造下，B-1 声明的"落态与 classify() 一致"不成立。**
复现（公开 API，无私有写）：`FreshnessTracker()` → `signal("integrity","corrupt")`（未 `on_attach`，`armed=false`）→ 落 `QUARANTINED`；随后授权出口实测：

| 动作 | 实测 | 契约声明 |
|---|---|---|
| `transition(INITIALIZING, {"authorized_by":"…"})` | `state=INITIALIZING`，`quarantine_flag=false`，`integrity=null`，`op=cold_init`，**`classify()=UNKNOWN`** | `state == classify() == target` |
| `transition(REBUILDING, …)` | `state=REBUILDING`，`op=rebaseline`，**`classify()=UNKNOWN`** | 同上 |
| `on_repair(authorized_by=…)` | 返回 `QUARANTINED`（末条 blocked `illegal`），但**标记已被清除**：`quarantine_flag=false`、`integrity=null`、`op=rebaseline`；`classify()=UNKNOWN` | §2「有授权才清标记并`经 transition(REBUILDING)` 写状态」 |

- 根因（静态）：`classify()` 在 `drain` 之后、`cold_init`/`rebaseline` 之前先判 `closed/armed/source_kind`（`freshness.py:280-288`）；`on_repair` 在 `_recompute`→`transition` **之前**清标记（`1115-1121`），落态失败时标记已不可逆清除。
- 可达性：`Runtime.freshness_signal` 对 `integrity` 开放；`on_close()` 后 tracker 为 `UNKNOWN/unarmed`，此后的迟到 integrity 信号即构造该态（关闭/重开竞态、启动期 attach 前完整性检查）。
- 影响面：**不构成未授权放行**（`previous==QUARANTINED` 仍强制 `authorized_by`）；影响为 (a) `state`/`classify()` 双源不一致、(b) `on_repair` 在落态失败时丢失 `integrity` 隔离证据、(c) 该构造可停留于 `QUARANTINED+op=rebaseline` 直至再次授权出口或重新 attach。
- 覆盖面证据：实现叶单测 `QuarantinedAllExitsAuthTest` 全部经 `make_quarantined_corrupt()`（`on_attach{armed:true}`）；独立叶探针构造同样 `on_attach({"source":"persistent","armed":True})`（`probe_quarantined_exits.py:80/150/157`）⇒ **未布防构造在两支证据中均未覆盖**。
- 定性：契约陈述的**全称量词超出已验证构造**（claim > evidence），非伪造证据。

**O-2（`HC-3` `SC-3`）checklist 证据表未同步。** `checklist.md:35/39/40/42/43` 的 C-AD-4/8/9/11/12 仍为「未测」，而 `tasks.md:60` 与 WP-05 组包已声明覆盖（C-AD-8/9/12）。二者并存会削弱 LAND 阶段闭合力；建议至少在 checklist 标注「WP-05 状态层已验 / 真实 D1–D8 归 WP-08」。

**O-3（`EC-3`）实证范围差异。** `b1_final/b1_capture_1e4/stdout.log` 只打印 `phase_mode/overall_status`，不含计数器；该 run 的 `10000/10000` 仅见于 ledger/结果文本。计数器事实由独立叶 facts JSON 与本轮 tracker 级复测支撑。建议 capture 探针统一打印 `expected/observed/ratio`。

**O-4（`HC-3`）台账卫生。** `tasks.md:221` 的 `GL-A lead` 行仍为「待回填（WP-01 后）」，而同文件 `:224` 已给出 GL-A `ses_e2a4c9f89ffeS4EFuhR8gGecXY`；与 B-2（WP-05 行）无关，但属同表一致性瑕疵。

## 4. 结论等级

| 项 | 判定 |
|---|---|
| 结论 | **警示放行（CAUTION-PASS）** |
| HARD | 0 |
| SOFT_BLOCK | 0（O-1 为覆盖不足导致的契约过宽陈述，非伪造闭合证据；不存在授权绕过） |
| 观察项 | O-1（需处理或显式缩窄契约）、O-2、O-3、O-4 |
| `can_close_wp05` | `false`（维持；终裁归人类 `[V]`） |

## 5. 未独立验证项（仅基于声明/他方证据，本轮未自测）

1. **runtime 级** 1e4 `accepted/observed`（经 `ingest.observe_event` 的端到端路径）——本轮只复测 tracker 级 1e4；runtime 级取 GL-A/独立叶 facts JSON。
2. 独立叶 run `20261116T045823Z_10120`（26/26 首轮）与 `20261116T050555Z_7732` 的**执行**未由我复跑，仅核对其落盘证据（summary/facts/observations）与命令记录。
3. `impl/wp05/**` 旧 8 态探针（`probe_wp05_8state.py` / `verify_ext_wp05_8state.py`）的旧假设更新情况未逐行复核——本轮判据不依赖其输出。
4. 本轮探针 `rss_mb()` 返回 `-1.0`（psapi 取值失败），**探针内 RSS 断言未生效**；资源门以 adapter `resources.json` 为准（`child_rss_mb_max=96.5MB`、`avail_min=10986.9MB`、`orphans=[]`）。
5. 真实业务链路中「attach 前/close 后 integrity 信号」是否会发生——未跑 dev/live（按指令未跑）；O-1 的可达性为代码路径推断，未做实机注入。

## 6. 后续动作

1. **O-1 处理（人类 `[V]` 前）**，二选一：
   - (a) 实现侧修复：把 `on_repair` 的标记清除移到「落态成功后」，或对未布防构造显式定态（需产品语义裁决）；并补一条 `armed=false` 构造的单测；
   - (b) 契约侧缩窄：`GROUP_CONTRACT_STRICT` §1.2 与 `STRICT_RESULTS` §7 明确 `state==classify()==target` 的**前提**（armed / 正常 attach 流程），并登记该构造为已知边界（交 WP-08 或后续）。
2. **O-2**：同步 `checklist.md` C-AD-8/9/12 状态（含「状态层已验 / 真实恢复归 WP-08」的边界表述），避免 LAND 阶段证据表与 tasks 声明冲突。
3. **O-3/O-4**：capture 探针统一打印计数器；清理台账 GL-A lead 行。
4. 本轮结论不改变 `can_close_wp05=false`；B-1 行为面可通过，整体闭合仍待人类 `[V]`。

## 7. 本轮 task_id / 证据

- 本审查（GN-004 R4）会话由主线程拉起；`task_id` 由拉起方从 `task` 工具结果逐字捕获（本文件不自填）。
- 自建证据：`gn004/WP05_R4/evidence/gn004_wp05_r4/**`（run `20261116T051748Z_20132`，18/18 checks + 3/3 红先证）、`gn004/WP05_R4/evidence/r4_unit/**`、`r4_f38/**`（run `20261116T051823Z_18552`）。
