# P2 红先证台账（R9 W1-β · P-PROBE）

> 日期：2026-10-28。范围：`test_reports/f27/r9/t3t5/probes/**`。
> **未跑 live；未启停 dev/核/桥；未连 9333；未改产品/测试/锚点。**
> 每条判据均以 `cdp_common.red_green_proof(name, green, red)` **真实两跑**：
> **GREEN = 正例必须通过；RED = 反事实断言必须抛 `AssertionError`**；两者同时成立 ⇒ 判据非恒真。

---

## 一、复算命令

```powershell
cd D:\eureka_agent\test_reports\f27\r9\t3t5\probes
python -m py_compile p2_common.py v2a_probe.py v2b_probe.py v3_probe.py v4_probe.py

python v2a_probe.py --selftest-judge --out out\_selftest_v2a_p2.json
python v2b_probe.py --selftest-judge --out-dir out
python v3_probe.py --selftest-judge --out out\_selftest_v3_p2.json
python v4_probe.py --selftest-judge --out out\_selftest_v4_p2.json

# 结果汇总（应全部 ok:true / failed:[]）
python -c "import json;[print(f, json.load(open('out/'+f,encoding='utf-8'))['ok'], len(json.load(open('out/'+f,encoding='utf-8'))['proofs'])) for f in ['_selftest_v2a_p2.json','_selftest_v2b_p2.json','_selftest_v3_p2.json','_selftest_v4_p2.json']]"
```

负路径（无页面接触）：

```powershell
$env:R9_CDP_PORT="9333"; python v2a_probe.py --deadline 2
$env:R9_CDP_PORT="9333"; python v2b_probe.py --case replacement --deadline 2 --out-dir out
$env:R9_CDP_PORT="9333"; python v3_probe.py --deadline 2
$env:R9_CDP_PORT="9333"; python v4_probe.py --case gov_terminate_p0 --deadline 2
# 期望：refused=true / baseline_port_forbidden / rc=2；不得连接页面。
```

---

## 二、共享判据（`p2_common.selftest_common()`，13 项）

> 每个探针的 `--selftest-judge` 都会并入这 13 项（因此 v2a=20、v2b=19、v3=22、v4=40 项总量）。

| # | 判据名 | GREEN | RED | 证据 |
|---|---|---|---|---|
| 1 | `common.phase_source_topic_loading` | preparing + agent-working 同窗 ⇒ `source_verified=true` | 无 preparing ⇒ 不得为 verified | `_selftest_*_p2.json → common.proofs` |
| 2 | `common.panel_mode_applicability` | open⇒applicable / closed⇒n/a | closed 却 applicable | 同上 |
| 3 | `common.new_turn_required` | nonce + user delta≥1 | 无 nonce / delta=0 | 同上 |
| 4 | `common.v3_selfcheck_all_required` | 七项全 true | 任一 false（usage anchor） | 同上 |
| 5 | `common.usage_instance_origin` | `reuse:<oldturn>:<child>` | instanceId==childSessionId | 同上 |
| 6 | `common.archive_no_throw` | scene=archive/alert=0/无 error | current/alert>0 | 同上 |
| 7 | `common.jump_real_session_not_instance` | active=真实 child | active=instanceId | 同上 |
| 8 | `common.terminal_record_frame` | cancelled+frameId | frameId=null | 同上 |
| 9 | `common.subtree_terminal` | 全后代终态+flag | 后代 running | 同上 |
| 10 | `common.parent_zero_user_message` | parent/root delta=0 | parent delta=1 | 同上 |
| 11 | `common.concurrency_each_replaced` | 2 start ↔ 2 新真实节点 | 仅 1 个映射 | 同上 |
| 12 | `common.start_hold_labelled` | injected+hold_ms>0 | injected 但 hold=0 | 同上 |
| 13 | `common.evidence_schema` | product_verdict=not_evaluated + 结构完整 | product_verdict=observed | 同上 |

---

## 三、V2a（7 项自有）

| 判据名 | GREEN | RED（必须 AssertionError） |
|---|---|---|
| `v2a_p2.phase_source_topic_loading` | preparing 与 agentWorking 同窗 | 无真实 topic-loading 证据却判 verified |
| `v2a_p2.panel_mode_applicability` | open 节点可判 / closed n/a | closed 仍判节点 applicable |
| `v2a_p2.composer_gate` | idle+空输入框 | 非 idle / 有残留文本 |
| `v2a_p2.injection_readback` | DOM 或核 nonce 命中 | 两者皆无却判 retrievable |
| `v2a_p2.baseline_pre_injection` | 预存节点被 baseline 排除 | 把预存节点算 new |
| `v2a_p2.hmr_bundle` | 指纹稳定、无 HMR | timeOrigin 变化 / `?t=` / 资源集变化 |
| `v2a_p2.timing_insufficient` | n<2 ⇒ null+insufficient | n<2 却给 P50/P95 或判绿 |

证据：`out/_selftest_v2a_p2.json`（7/7 + common 13/13）。

---

## 四、V2b（6 项自有）

| 判据名 | GREEN | RED |
|---|---|---|
| `v2b_p2.new_turn_required` | nonce 核侧命中 + user delta≥1 | 无 nonce / delta=0 仍判通过 |
| `v2b_p2.each_start_replaced` | 两个 start childSessionId 各有不同新真实节点 | 两个 start 映射同一节点 |
| `v2b_p2.restored_real_required` | 真实 `restored=true` start | 无 restored start 仍判 observed |
| `v2b_p2.governance_real_required` | gov 证据 + 新增治理子会话 | 仅 dock / 仅 ledger 无子会话 |
| `v2b_p2.seam_label` | start-hold 有 injected+hold_ms | 注入但 hold=0 / 未标注 |
| `v2b_p2.real_delta_expected` | 各例 real delta 符合预期（concurrency=2） | 期望 1 却 0 / 期望 2 却 1 |

证据：`out/_selftest_v2b_p2.json`（6/6 + common 13/13）。另复用既有 `v2b_ghost_cases` 的 24 项纯判据（其自身 selftest 仍为 24/24；本文件不重复计入 P2 自有项）。

---

## 五、V3（9 项自有）

| 判据名 | GREEN | RED |
|---|---|---|
| `v3_p2.selfcheck_all_required` | 七项全 true | 任一 false（usage anchor） |
| `v3_p2.two_resume` | 两轮均 child 增长 + occ 增长 + ≥2 消息 | 仅一轮 / 无增长 |
| `v3_p2.two_resume_distinct_messages` | ≥2 条不同 message 的 task part | 同一消息两次 |
| `v3_p2.instance_distinct` | instanceId≠childSessionId | 相等 |
| ~~`v3_p2.origin_kept`~~ | **R2 历史错误假设（已被 R3 取代）**：曾要求两次 origin 相同 | 不适用于 CP-V S6 |
| ~~`v3_p2.parse_origin`~~ | **R2 历史（已被 `parse_reuse_instance` 取代）** | — |
| `v3_p2.jump_real` | redux-persist active id 或真实 child title | instanceId / 其他 session |
| `v3_p2.archive` | archive scene + 0 alert/error | current / alert |
| `v3_p2.hud_work_usage_or_null` | 缺失=null 或 ≠ stale created_at span | 等于 stale span |

证据：`out/_selftest_v3_p2.json`（9/9 + common 13/13）。

---

## 六、V4（27 项自有）

| 组 | 判据名（全部 GREEN+RED） |
|---|---|
| E2 | `e2_subtree_descendants_terminal`、`e2_subtree_succeeded_flag_relaxation_explicit`、`terminal_events_subtree_coverage`、`terminal_events_require_frame`、`node_terminal_requires_cancelled` |
| E4 | `e4_redelegate_requires_distinct_id`、`e4_redelegate_requires_running`、`terminal_feedback_any_channel` |
| f34 T2 | `f34_t2_zero_user_delta`、`f34_t2_zero_root_user_delta`、`f34_t2_h2e_frame_required`、`f34_t2_h2e_node_scope`、`f34_t2_h2e_human_actor`、`f34_t2_h4a_no_synthetic_continuation`、`f34_t2_h4a_root_delta_zero` |
| f34 T3 | `f34_t3_descendants_also_terminal`、`f34_t3_missing_descendant_not_matched` |
| gov P0 | `no_crash_requires_zero_alerts`、`no_crash_requires_live_page`、`no_crash_requires_cdp_alive`、`gov_member_terminated_or_removed`、`gov_terminal_event_requires_frame`、`page_alive_requires_two_ticks` |
| 框架 | `precondition_undecidable`、`self_check_failure_undecidable`、`required_failure_is_partial_not_pass`、`payload_schema` |

证据：`out/_selftest_v4_p2.json`（27/27 + common 13/13）。

---

## 七、仍未完成的红先证义务（不得冒充）

1. **Live load-bearing proof（V-A 义务）**：RED → GREEN → ablation back to red → restore green。本台账只证明**判据函数**非恒真；不证明 live 观测动作发生、不证明产品行为。
2. **器械自检证据**：每轮 live 仍需提交 `cdp_connected / anchor_hit / composer_ready / session_selected / kernel_reachable / child_node_present / usage_anchor_present / injection_readback` 的实际值；任一不成立 ⇒ `undecidable`，不得报产品红/绿。
3. **锚点命中 0**：一律 `undecidable`，不得报“渲染缺陷”。
4. **外因变化**：live 窗口内 HMR / 产品写入 / 共享核桥漂移 ⇒ 本轮证据作废，重跑门。

---

## 八、声明

- 本台账**未执行任何 live**；所有 payload `product_verdict = not_evaluated`。
- 不宣称 V2a/V2b/V3/V4 live 通过，不宣称 R9 / W1-β 闭合。
- 未改产品 / 测试 / `public/` / `.trae/` / 锚点 / 既有 probes。\n
---

# 二轮追加（2026-10-28，L2-LIVE 前；P2-PROBE R2）

> 范围：`test_reports/f27/r9/t3t5/probes/**`。**未跑 live、未启 dev/核/桥、未改产品/锚点。**
> 所有新增/修改判据均 `C.red_green_proof` 真实两跑；RED 必须是反事实 `AssertionError`，GREEN 是正例通过。

## R2-1 权威身份（替换 resource 指纹判据）

| 判据 | GREEN | RED |
|---|---|---|
| `common.identity_source_stable` | 前后源文件 SHA 相同 ⇒ observed | 源文件 SHA 变化仍判 observed ⇒ AssertionError |
| `common.identity_served_stable` | 服务端双取相同 ⇒ observed | 双取不等仍判 observed ⇒ AssertionError |
| `common.identity_expect_match` | 与 `R9_EXPECT_IDENTITY` 相同 ⇒ observed | 期望不匹配仍判 observed ⇒ AssertionError |
| `common.resource_aux_not_authoritative` | resource aux=undecidable、identity 稳定 ⇒ observed | 把 resource aux 当权威 ⇒ AssertionError |
| `prelive_identity.authoritative_source` | source+served identity 稳定 ⇒ observed | 源变化仍判 observed ⇒ AssertionError |
| `prelive_identity.resource_aux_only` | resource 指纹抖动不影响 verdict | 把 resource 当 authoritative ⇒ AssertionError |

**为何**：L-LIVE 实测 resource timing buffer≈250 + 200 截断导致每次 reload 指纹变；源码/服务端模块 SHA 全等。**resource timing 只作辅助，不参与 required。**

## R2-2 V2a 批量聚合

| 判据 | GREEN | RED |
|---|---|---|
| `v2a_batch.exclude_start_hold_rounds` | start_hold seam 轮单列并从产品时延排除 | seam 轮仍计入 ⇒ AssertionError |
| `v2a_batch.raw_sample_percentiles_not_average` | 原始样本聚合 P50/P95 | 用每轮 P50 平均冒充 ⇒ AssertionError |
| `v2a_batch.insufficient_samples_not_green` | n<2 ⇒ null + insufficient | n<2 仍 observed ⇒ AssertionError |
| `v2a_batch.per_round_selfcheck_required` | 8 项自检全 true 才 eligible | 缺项仍 eligible ⇒ AssertionError |
| `v2a_batch.group_size_and_deadline` | 8–10 轮且组 ≤280s | 超组/超总 deadline ⇒ AssertionError |

## R2-3 V2b restored（受控 reload）

| 判据 | GREEN | RED |
|---|---|---|
| `v2b_restored.reload_window_intent_without_start` | intent 已现、start 未消费 ⇒ reload 窗口成立 | start 已消费仍算窗口 ⇒ AssertionError |
| `v2b_restored.time_origin_must_change` | timeOrigin 变化 ⇒ reload observed | timeOrigin 不变仍 observed ⇒ AssertionError |
| `v2b_restored.restored_requires_real_flag` | ring 中真实 `restored=true` + `startAt` | 无 restored/仅 flag ⇒ AssertionError |
| `v2b_restored.ghost_zero_real_one` | 最终 ghost/pending=0 且目标 child real=1 | 残留/real≠1 仍通过 ⇒ AssertionError |
| `v2b_restored.attempt_limit_two` | 最多 2 次尝试 | 无界重试 ⇒ AssertionError |
| `v2b_restored.structural_reason_not_fake_green` | 两次失败 ⇒ undecidable + 结构性原因 | 失败仍 observed ⇒ AssertionError |

## R2-4 V3 late fill / late usage

| 判据 | GREEN | RED |
|---|---|---|
| `v3_p2.late_task_fill_waits` | 初始 occ=0、等待后 1 且 child 增长 ⇒ 通过 | 不等待直接判 0 ⇒ AssertionError |
| `v3_p2.late_usage_waits` | usageTotal 0→1 且 child 入树/row ⇒ 通过 | 初始 0 直接判失败 ⇒ AssertionError |
| `v3_p2.late_fill_does_not_fake_zero` | late fill 后 occ≥1 | 把未填参数当 0 通过 ⇒ AssertionError |

## R2-5 V4 f34_t3 depth

| 判据 | GREEN | RED |
|---|---|---|
| `depth3.kernel_precondition` | 内核 depth≥3 | 无链仍判可见 ⇒ AssertionError |
| `depth3.visible_observed` | DOM depth≥3 且映射内核链 ⇒ observed | depth≤2 仍 observed ⇒ AssertionError |
| `depth3.absent_with_filter_is_probe_obscured` | 过滤/非 current/视口外 ⇒ probe_obscured | 判成产品候选 ⇒ AssertionError |
| `depth3.absent_current_no_filter_is_product_candidate` | current+无过滤+祖先在 DOM+无 alert ⇒ candidate | 判成 observed ⇒ AssertionError |
| `depth3.id_space_unresolved_not_product` | id join 失败 ⇒ id_space_unresolved | 判成产品红/绿 ⇒ AssertionError |
| `depth3.no_chain_undecidable` | 无 3 层链 ⇒ undecidable | 判 observed ⇒ AssertionError |
| `depth3.attempts_bounded` | 尝试 ≤20 | 无界尝试 ⇒ AssertionError |

## R2 复算命令

```powershell
cd D:\eureka_agent\test_reports\f27\r9\t3t5\probes
python prelive_identity.py --selftest-judge --out out\_r2_prelive_identity.json
python v2a_probe.py --selftest-judge --out out\_r2_v2a.json
python v2a_batch.py --selftest-judge --out out\_r2_v2a_batch.json
python v2b_probe.py --selftest-judge --out-dir out
python v2b_restored_probe.py --selftest-judge --out out\_r2_v2b_restored.json
python v3_probe.py --selftest-judge --out out\_r2_v3.json
python v4_probe.py --selftest-judge --out out\_r2_v4.json
python v4_depth_probe.py --selftest-judge --out out\_r2_v4_depth.json
```

结果（全部 `ok:true`，失败项 `[]`）：prelive 2+17、v2a 7+17、batch 5+17、v2b 7+17、restored 6+17、v3 14+17、v4 28+17、depth 7+17。**common 17 为全资产共享。**

## R2 未完成义务

- 本追加仍只证明**判据函数**非恒真；live load-bearing proof（RED→GREEN→ablation→restore）与真实观测动作仍属 V-A/L2-LIVE。
- restored / V3 late usage / f34_t3 depth 的 live 可达性：**当前不可判定**；不得以静态绿冒充 live。\n
---

# 三轮追加（2026-10-28 G2-FIX 后；V3 CP-V S6 口径修正）

> 范围：`test_reports/f27/r9/t3t5/probes/**`。**未跑 live、未启 dev/核/桥、未改产品/锚点。**
> G2-FIX 已完成：V3 usage 源头修复（metadata 路径 + late task_id fill）；
> CP-V S6 裁决：**不改 H3/HD3**，`reuse` 实例 id = `reuse:<本次使用回合 origin>:<child>`；
> 创建 origin 实例保留在旧回合（`instanceId=childSessionId`）。
> 旧 R2 台账中的 `v3_p2.origin_kept` / `v3_p2.parse_origin` 为**历史错误假设**，已被本追加取代。

## R3-1 V3 判据替换（逐项）

| 判据 | GREEN | RED |
|---|---|---|
| `v3_p2.creation_origin_instance_kept` | 旧回合 archive 保留 creation-origin 行 + 真实 childSessionId 节点；origin 实例 id = childSessionId | 无旧回合行 / 无 child 节点 / archive 出现 reuse id 仍判通过 ⇒ AssertionError |
| `v3_p2.usage_origin_per_turn` | B/C 各自 `reuse:<该回合 origin>:<child>`，`data-r9-usage-origin` == 该回合 origin；**前缀不同仍通过** | 两轮前缀相同（旧假设）/ `data-r9-usage-origin` 错误 / instanceId==sessionId ⇒ AssertionError |
| `v3_p2.parse_reuse_instance` | 正确解析 `reuse:<usageTurnOrigin>:<child>`；非 reuse 返回 false | 把普通 childSessionId 解析成 reuse ⇒ AssertionError |
| `v3_p2.instance_distinct` | 每轮 instanceId != childSessionId | 相等仍通过 ⇒ AssertionError |
| `v3_p2.late_task_fill_waits` | 初始 occ=0，等待后 1 且 child 核消息增长 | 不等待直接判 0 ⇒ AssertionError |
| `v3_p2.late_usage_waits` | usageTotal 0→1 且 child 入树/row | 初始 0 直接判失败 ⇒ AssertionError |
| `v3_p2.late_fill_does_not_fake_zero` | late fill 后 occ≥1 | 未填参数当 0 通过 ⇒ AssertionError |

**显式删除的错误假设**：不再要求两次 resume 的 `reuse` 前缀相同，也不再要求
`origin` 必须是“旧回合且两次相同”。两次前缀**允许不同**；创建 origin 只由旧回合
archive 的 `childSessionId` 节点 + origin 实例 id 证明。

## R3-2 新锚点覆盖

`p2_common.P2_OBSERVE_JS` 已采集：
`data-r9-usage-instance` / `-origin` / `-reuse` / `-badge`、
`data-r9-usage-unassigned`、`data-archive-m1[data-origin-id]`、`data-archive-m2[data-origin-id]`、
`data-cluster-render-node`。`usage_total` / badge 来自 late task_id fill 后的当前回合 DOM；
B 的 usage 等待在注入 C 之前完成（否则 B 不再是当前回合、注记消失）。

## R3-3 复算

```powershell
cd D:\eureka_agent\test_reports\f27\r9\t3t5\probes
python -m py_compile p2_common.py v3_probe.py prelive_identity.py
python v3_probe.py --selftest-judge --out out\_g2fix_v3.json
```

结果：`v3_probe` **own 15 + common 17 = 32**，`ok:true`，失败项 `[]`。
证据：`probes/out/_g2fix_v3.json`。

## R3-4 V3 L2-LIVE 命令

```powershell
cd D:\eureka_agent\test_reports\f27\r9\t3t5\probes
$env:R9_CDP_PORT="9347"; $env:R9_VITE_PORT="5187"
$env:R9_EXPECT_IDENTITY="<identity>"
$env:R9_CHERRY_DB="D:\eureka_agent\test_reports\instances\dev-14\userData\Data\agents.db"

python v3_probe.py --deadline 280 --interval 0.075 --task-fill-wait 20 --usage-wait 20
```

**读取顺序**：`self_checks` 7 项全 true → `two_real_task_id_resumes.ok` →
`creation_origin_instance_kept` / `usage_origin_per_turn` / `instance_id_distinct` /
`usage_total_gt_0` → jump/archive/HUD。任一 required 不可判 ⇒ `undecidable`；
可判但不匹配 ⇒ `observed_partial`（非通过，不判产品红）。`product_verdict=not_evaluated`。

## R3-5 未完成义务

- 本追加仍只证明**判据函数**非红；V3 live 的 `child_node_present` / `usage_anchor_present` /
  两次真实 resume / origin/usage 实机结果仍属 L2-LIVE。
- 不宣称 G2-FIX 已 live 验证，不宣称 R9 闭合。
