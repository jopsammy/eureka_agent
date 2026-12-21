# G6-W1 独立验证报告（≠ 实现者）

- 时间：2026-12-02 21:20（断面）
- 角色：G6-W1 独立验证叶；只读 + 跑测试；不改代码/锚点
- 召回：G0-zero-mask-meta-discipline-ritual（Zero/lelouch）已加载并自查
- 必读已读：`.trae/specs/f34-product-wiring/{spec,topology,tasks,checklist,note}.md` + `test_reports/f34_product_wiring/DESIGN_RECON.md`
- 性质：开发侧独立复跑（直跑 pytest），**不是正式通道 A**（未过 `test_entry_adapter.py`）；不得冒充正式证据

## 0. 四值总结

| 项 | 值 |
|---|---|
| W1 单元/集成回归（6+3+9 文件） | **PASS**（175 passed / 1 skipped；198 passed） |
| 接口一致性（G1↔G4、G3↔G4、G2 CLI、G4↔G3 enum） | **PASS** |
| 改动范围 / 越界 | **PASS**（public/、共享面代码零改；详见 §1） |
| V=0 快照可追溯性 | **未闭合**（20:56–57 终态编辑后无新 SHA256SUMS） |
| 运行环境洁净（共享 23336） | **FAIL/污染**：发现孤儿真实 f34_e 守卫 PID 15896 监控 23336（见 §5） |
| 总体 | **PASS（含 2 项 W2 必修 + 1 项环境处置）**；live/端到端不在 W1 范围 |

## 1. 改动范围核验（对照 snapshots/SHA256SUMS）

已核对 6 个快照目录（203616 / 203800 / 203924 / 203943 / 204217 / 205525 / 205608 / 205610）。

实际 W1 改动/新增（与写面 owner 对照）：

| 组 | 文件 | 类型 |
|---|---|---|
| G1 | `modules/模块0_核适配层/f34_hang_guard.py` | 改 |
| G1 | `modules/模块0_核适配层/f34_prokaryon_adapter.py` | 新 |
| G1 | `modules/模块0_核适配层/test_f34_prokaryon_adapter.py` | 新 |
| G2 | `modules/模块0_核适配层/f34_eureka_guard_standalone.py` | 新 |
| G2 | `modules/模块0_核适配层/guardian_config.py` | 改 |
| G2 | `start_dev.py` | 改 |
| G2 | `tests/test_f34_eureka_guard_standalone.py` | 新 |
| G3 | `modules/模块i_EurekaProkaryon/session/builtin_tools.py` | 改 |
| G3 | `modules/模块i_EurekaProkaryon/session/test_bash_process_tree.py` | 新 |
| G3 | `modules/模块i_EurekaProkaryon/session/test_governance_entry.py` | 改 |
| G4 | `modules/模块0_核适配层/time_wall_grant.py` | 新 |
| G4 | `modules/模块0_核适配层/test_time_wall_grant.py` | 新 |
| G4 | `modules/模块0_核适配层/test_u0_governance_exemption.py` | 新 |
| G4 | `modules/模块0_核适配层/u0_governance_consumer.py` | 改 |
| G4 | `modules/模块3_控制面闸门/madoka_orchestrator.py` | 改 |
| G4 | `modules/模块3_控制面闸门/submission_store.py` | 改 |
| G5 | `.opencode/skills/mdlt-machinery/references/recipes.yaml` | 改 |
| G5 | `.opencode/skills/mdlt-machinery/references/manifests/f34_hang_guard_live.md` | 新 |
| G5 | `test_reports/f34_product_wiring/probe/f34_hang_guard_live_probe.py` | 新 |

未改动确认：
- `public/` 最近写入为 2026-12-01（blackbox schema，与本任务无关）；**W1 无 public/ 改动**（WP-D 仅提案路径）。
- `modules/模块0_核适配层/f34_eureka_guard.py` 未改（哈希 = 203924 快照 `CBA64166…`）。
- 23333/9333/8770 相关代码零改；`start_dev.py` 属 G2 写面（topology §6 授权）。
- 观察（非越界硬判）：`madoka_orchestrator.py` / `submission_store.py` 未在 topology §6 表中逐列，但 DESIGN_RECON §3 WP-D 明列；建议 topology 表补齐以消歧。

终态哈希（2026-12-02 20:56–57 后稳定，21:19 复核一致）：

```
14394C48…1EA22  f34_hang_guard.py (113739)
CBA64166…46BB4  f34_eureka_guard.py (80003, 未改)
293C500D…FD63D  f34_prokaryon_adapter.py (4925)
DED3BAE6…CFF471F f34_eureka_guard_standalone.py (23667)
9233DC1D…543C5300 guardian_config.py (16043)
6E793002…0D78A9  time_wall_grant.py (16731)
2C72473D…80721E7 u0_governance_consumer.py (184043)
81248775…DF6285A builtin_tools.py (158187)
641BB0E9…4EA1A1  madoka_orchestrator.py (19898)
7B51D62E…3D2B68  submission_store.py (34980)
850B07C4…C6632D  start_dev.py (282267)
3BC16FA5…9AAC9   tests/test_f34_eureka_guard_standalone.py (15206)
FFD78384…D640    test_bash_process_tree.py (17209)
E7815CD0…3E1D83  test_governance_entry.py (12520)
```

## 2. 独立复跑结果（直跑 pytest，非正式通道 A）

命令与结果（均为终态文件）：

1. G1 core（6 文件）：
   `test_f34_prokaryon_adapter / test_f34_hang_guard_logic / test_f34_hang_guard_integration / test_f34_eureka_guard / test_f34_session_mapping / test_f34_subagent_limits_timeouts`
   → **118 passed, 1 skipped**（首次）；终态合并复跑见下。
2. G3 进程树：`test_bash_process_tree.py + test_task_bash.py` → **46 passed**
3. G4/治理回归：`test_time_wall_grant + test_u0_governance_exemption + test_u0_governance_consumer + test_u0_governance_submission + test_madoka_orchestrator + test_submission_store` → **136 passed**
4. G2/启动：`tests/test_f34_eureka_guard_standalone + test_start_dev_guardian_ensure + test_start_dev_w3_w4` → **50 passed**
5. 追加治理回归：`test_submission_store_f702_lock + test_submission_store_robustness + test_madoka_compiler + test_madoka_state + test_madoka_q1_semantics` → **82 passed, 2 skipped**
6. 治理入口 schema：`test_governance_entry.py` → **16 passed**
7. 终态合并复跑 A（G1 6 + G2 3 = 9 文件）→ **175 passed, 1 skipped**
8. 终态合并复跑 B（G3 2 + G4/治理 7 = 9 文件）→ **198 passed**

无失败；无 ERROR；无超时（各批 ≤ 95s）。未启真实 dev 栈。

## 3. 接口一致性核验（重点）

1. **G1 `active_grant` ↔ G4 签名**：G4 定义 `active_grant(*, session_id, wall, now_ms=None)`（`time_wall_grant.py:361`）；G1 以关键字调用 `module.active_grant(session_id=…, wall=WALL_HANG, now_ms=…)`（`f34_hang_guard.py:437`）→ **一致**。
2. **f34 窗口真被延长**：`_hang_grant_deadline_ms`（`f34_hang_guard.py:424-448`）读未过期 hang 租约；`_candidate` 在 grant 未过期时返回 `False`（`:1846-1848`）。测试 `test_grant_hook_suppresses_then_expires_in_evaluate`（`test_f34_prokaryon_adapter.py:531-557`）实证：grant 有效→不 terminate，过期→回默认窗口并 terminate。**PASS**。
3. **G3 `consume_grant` ↔ G4 签名**：G3 关键字调用 `consume_grant(session_id=…, wall=WALL_BASH, command_digest=digest)`（`builtin_tools.py:1283-1290`）；digest 用实际命令重算；**一致**。
4. **session_id 来源**：`_session_id_of` 取 `context["session"].session_id`（`builtin_tools.py:589-599`）；该 id 与 prokaryon `SessionState.session_id`（作为 SSE `aggregate_id`、`/session` 的 `session_id`）同源，f34 侧 `normalize_session_row` 把 `session_id→id`（`f34_prokaryon_adapter.py:47-55`）→ **同一命名空间**。
5. **无 grant clamp 300s**：`DEFAULT_BASH_TIMEOUT_S=300.0`（`builtin_tools.py:471`）；`_resolve_bash_timeout` 缺 grant/模块缺失/异常/无 session 均回落 default（`:1273-1298`）；测试 `test_no_grant_clamps_to_default` / `..._missing_grant_module` / `..._grant_module_error` / `..._no_session_id` 覆盖。**PASS**。
6. **G2 `_build_hang_guard_args` 传参**：overrides 含 `lease / canonical_port / kernel_protocol / bridge_sidecar / agents_db / scope`（`start_dev.py:2780-2816`）；`_forwarded_args` 输出 `--lease/--canonical-port/--kernel-protocol/--bridge-sidecar/--agents-db`（`f34_eureka_guard_standalone.py:150-196`）；`test_build_hang_guard_args_kernel_protocol_and_lease` 断言三者。**PASS**。
7. **`ensure_hang_guard` 是否已接入 `main()`**：**已接入**——`start_dev.py:5387` 调用 `_wire_hang_guard(...)`，`tests/test_f34_eureka_guard_standalone.py:374-384` 断言 `_wire_hang_guard(` 存在且位于 `ensure_bridge_standalone(` 之后。**这与 tasks.md 台账“待 W2 main 接线”及任务预期（W1 未接入）矛盾** → 见 §4-①。
8. **G4 exemption consumer ↔ G3 tool 枚举**：G3 `GOVERNANCE_SUBMISSION_TYPES` 含 `exemption`（`builtin_tools.py:505`），exemption 输入 schema `wall.enum=[bash,shell,hang]`；G4 consumer `_EXEMPTION_WALLS={bash,shell,hang}`（`u0_governance_consumer.py:1878-1938`）；madoka `SubmissionType` 含 `exemption`（`madoka_orchestrator.py:48`）→ **一致**。public schema 仍为 `[contract,anchor,GN-004,advisory]`（未含 exemption），consumer 走“schema 不支持→内部业务校验”的提案路径（`:1999-2006`）——**符合 W1 仅提案、s0601 未落地的预期**。

## 4. 必须 W2 处理

1. **台账/预期与代码不一致（协调阻塞）**：`tasks.md:26` 写 G2“待 W2 main 接线”，但代码已接入 `start_dev.py:5387` 且默认启用（`--no-f34-guard` 默认 False，失败默认 WARN）。W2 若再接线会重复；且 W1 就已默认自动拉起 f34_e，与“W1 未接线”预期不符。→ W2 开工前须 reconcile（更新台账 + 明确默认启用的门禁）。
2. **V=0 终态快照缺口**：G1/G2/G3 在 20:56–57 对 `f34_hang_guard.py / start_dev.py / f34_eureka_guard_standalone.py / builtin_tools.py / test_*` 做了终态编辑，晚于最后快照（205525/205608/205610），**终态哈希未进任何 SHA256SUMS**。→ W2 前补一次“终态基线快照”（或至少把 §1 哈希登记）。

## 5. 环境红线（需处置）

**发现孤儿真实守卫进程** `f34_eureka_guard_standalone.py --hold-run` **PID 15896**：
- 创建 2026-12-02 21:00:51，父进程 30340 已退出（孤儿）。
- 参数为 **shared 默认**：`--lease data/logs/kernel_instance.json`、`--canonical-port 23336`、bridge `bridge_instance.json(8770)`、`--scope-directory D:\eureka_agent`、`--window-ms 900000`、`--eureka-agent eureka`。
- 持有 `test_reports/f34/f34e/f34_shared.lock`；heartbeat 新鲜（21:16 仍在写，state=undecidable, sessions=0）；events 21:19 仍在写。
- 与现状审计“当前无 f34 进程”不符 → 系 W1 期间（G2 侧 smoke/ensure）遗留。
- 风险：监控**共享 23336**，若出现 15min 静止 eureka 会话可能被 terminate；且 W2 shared ensure 会把它当“already_running”复用。**违反“不触碰 23336/8770 共享面”红线。**
- 建议：由其 owner / 主线程按精确 PID 处置（`--stop` 或 taskkill /PID 15896 /T /F），处置前按 §4.15 协同通告。G6 不越权 kill 他线进程，仅报告。

## 6. 可选观察（非阻塞）

1. **`auto` 协议定型**：未检测前默认 `opencode`（`f34_hang_guard.py:659-666`）；ingest 每 tick 先 `list_sessions()`（`:1535`）故生产 mitigated；直接调 children/messages 前未 list 会误路由。已有测试显式固化该时序（`test_auto_protocol_fixes_after_list_sessions`）。
2. **grant 模块导入缓存不重试**：G1 `_TIME_WALL_GRANT_TRIED`（`:414-421`）、G3 `_TIME_WALL_GRANT_READY`（`builtin_tools.py:1246-1265`）首次失败即永久 None；模块通常在场，低风险。
3. **JobObject 正常结束清句柄**：`KILL_ON_JOB_CLOSE`（`builtin_tools.py:975,1111`）+ 正常结束 `job.close()`（`:1435`）会杀掉**正常返回后仍在运行的后台后代**。对 `cmd /c "start /b …"` 类命令可能违反 DESIGN_RECON WP-C 验收④“正常命令不受影响”。→ W2/W3 需明确后台后代语义（保留 or 收割）。
4. **watch 非单例窗口**：watch 自身不持 `f34_shared.lock`，重启时 `force=True` 绕过锁检查（`f34_eureka_guard_standalone.py:412-419, 536-561`）；旧锁未释放时新 launcher 会 `ALREADY_RUNNING` 退出并消耗一次重启预算（重试收敛，无并发双活）。
5. **同进程双 `time_wall_grant` 模块实例**：G1 用 `import time_wall_grant`，G3 用 `spec_from_file_location("eureka_time_wall_grant", …)`；跨进程共享文件锁仍串行，若同进程双实例并发则 threading 锁不共享（低概率；实际两组件在不同进程）。
6. **G5 结构**：recipe `f34_hang_guard_live@1.0.0` 在 `recipes.yaml:1417`；manifest 结构与 probe `--self-check`（ok=true, evidence_count=17）自洽；哈希与 W1_G5_STRUCTURE 声明一致。live 体留 W3。
7. **默认 15min 窗口 / live 臂**：W1 未执行，属 W3（且需 >120s 人类授权），不计 PASS。

## 7. 复算命令

```powershell
# 见 §2；示例（终态合并复跑 A）
python -m pytest modules\模块0_核适配层\test_f34_prokaryon_adapter.py `
  modules\模块0_核适配层\test_f34_hang_guard_logic.py `
  modules\模块0_核适配层\test_f34_hang_guard_integration.py `
  modules\模块0_核适配层\test_f34_eureka_guard.py `
  modules\模块0_核适配层\test_f34_session_mapping.py `
  modules\模块0_核适配层\test_f34_subagent_limits_timeouts.py `
  tests\test_f34_eureka_guard_standalone.py `
  tests\test_start_dev_guardian_ensure.py `
  tests\test_start_dev_w3_w4.py -q -p no:cacheprovider
# → 175 passed, 1 skipped
```
