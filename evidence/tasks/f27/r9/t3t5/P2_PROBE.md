---
timestamp: "2026-10-28 00:45:00"
issue_id: "模块0-20261028-R9-P2"
status: "静态交付完成；live 未执行；不宣称 R9 闭合"
related_files:
  - "d:/eureka_agent/test_reports/f27/r9/t3t5/probes/p2_common.py"
  - "d:/eureka_agent/test_reports/f27/r9/t3t5/probes/P2_EVIDENCE_SCHEMA.json"
  - "d:/eureka_agent/test_reports/f27/r9/t3t5/probes/v2a_probe.py"
  - "d:/eureka_agent/test_reports/f27/r9/t3t5/probes/v2b_probe.py"
  - "d:/eureka_agent/test_reports/f27/r9/t3t5/probes/v3_probe.py"
  - "d:/eureka_agent/test_reports/f27/r9/t3t5/probes/v4_probe.py"
  - "d:/eureka_agent/test_reports/f27/r9/t3t5/probes/P2_REDFIRST.md"
  - "d:/eureka_agent/test_reports/f27/r9/t3t5/probes/out/"
affected_modules: ["模块0", "模块12"]
---

# R9 W1-β · P-PROBE（组级 lead）交付：P2 硬化探针与判据

> **二轮更新（2026-10-28）**：本文件为**第一轮**交付（计数/命令为历史值）。L-LIVE 后的二轮硬化——权威源码/服务端身份、V2a batch、V2b restored、V3 late fill/usage、V4 f34_t3 depth——见 [P2_PROBE2.md](file:///d:/eureka_agent/test_reports/f27/r9/t3t5/P2_PROBE2.md)；判据已扩为 93 条（common 17）。

> **一句话**：V2a / V2b / V3 / V4 的 live 探针已按审计要求硬化，离线 RED/GREEN 全绿（**62 个判据定义**，含 shared 13）；**但没有任何 live 运行**，所有 payload 的 `product_verdict` 恒为 `not_evaluated`。本文件**不宣称 live 通过、不宣称 R9/W1-β 闭合**。闭合权仍属 V-A / GN-004 / 人类。
>
> **写面**：仅 `test_reports/f27/r9/t3t5/probes/**`。未改产品代码 / 测试 / `public/` / `.trae/` / 锚点 / 既有 `test_reports/f27/r9/probes/**`；未启停 dev / 核 / 桥；未 build；未连 baseline 9333；未跑 live。

---

## 〇、交付物与指纹

| 文件 | 行数 | bytes | MD5 |
|---|---:|---:|---|
| `p2_common.py` | 1249 | 49021 | `BDC7FEF53F458D9A83DE5F4B896B8D24` |
| `P2_EVIDENCE_SCHEMA.json` | 102 | 3448 | `610CC046B2838ECFF78CCCA7F79FFFBA` |
| `v2a_probe.py` | 1020 | 43266 | `DC1F1D75A7B4965BB731C6D88D928E51` |
| `v2b_probe.py` | 1065 | 45603 | `43A516583861A2E43A0210C6A09C719F` |
| `v3_probe.py` | 1320 | 53857 | `CF42A8C8EEF2B246F0C2BD0BCD91B587` |
| `v4_probe.py` | 2541 | 102258 | `65105861C232EB20906CF480B3E07E64` |
| `P2_REDFIRST.md` | — | — | 红先证台账（配套） |

- 共享基础：`test_reports/f27/r9/probes/cdp_common.py`（只读复用；每个 payload 写入 `base_layer.sha256`，基础层一旦变化在证据里可见）。
- 既有纯判据：`v2b_ghost_cases.py` 的 `judge_*` 被 `v2b_probe.py` 只读 import；**未修改**。
- 所有脚本默认 CDP **9347**；**9333 硬拒**（`cdp_common.baseline_guard`；实测四探针 `rc=2`、`refused=true`、未接触页面）。

---

## 一、统一证据 schema

机器可校验文件：`P2_EVIDENCE_SCHEMA.json`；运行时结构校验：`P2.validate_evidence(payload)`。

每个 payload 必含：

| 字段 | 语义 |
|---|---|
| `schema_version` | 固定 `p2-probe/1.0` |
| `probe` / `case` / `mode` | `v2a_p2` / `v2b_p2` / `v3_p2` / `v4_p2`；案例与模式 |
| `generated_at` / `cdp_port` / `vite_port` / `kernel_base` | 证据可复算的环境事实 |
| `product_verdict` | **恒 `not_evaluated`**（schema `const`） |
| `verdict` 或 `status` | 仅 `observed` / `observed_partial` / `undecidable` / `no_dev` |
| `self_checks` | 逐项布尔；`self_check_report.ok=false` ⇒ `undecidable` |
| `criteria[]` | `name / expectation / actual / evaluable / matched / required / precondition / basis` |
| `criteria_failed[]` | `observed_partial` 时必列失败 required 判据 |
| `test_seam` | `start_hold {injected, hold_ms}` / `ghost_reveal_delay {injected, delay_ms}` |
| `injected` | **仅**在确实注入了提示词时为 true |
| `red_first` | 离线两跑证据（每探针 `--selftest-judge`） |
| `base_layer` | 基础层路径 + sha256（防静默漂移） |

**三值口径**（与既有 probes 一致）：

- `observed`：全部 required matched —— **仅器械级**，不是产品通过；
- `observed_partial`：全部可判但有 required 未匹配 —— **明确不是通过**；
- `undecidable`：任一自检失败 / required 不可判 / 前置条件未产生；
- `no_dev`：无观测。

---

## 二、自检矩阵（每案必须先过自检，否则 `undecidable`）

| 自检 | V2a | V2b | V3 | V4 |
|---|:--:|:--:|:--:|:--:|
| `cdp_connected` | ✅ | ✅ | ✅ | ✅ |
| `anchor_hit`（r9 core >0） | ✅ | ✅ | ✅ | ✅ |
| `session_selected` | ✅ | ✅（lead 补入） | —（由 composer/session 链路覆盖） | ✅ |
| `composer_ready`（idle + 空输入框） | ✅ | ✅ | ✅ | ✅ |
| `injection_readback` | ✅ | ✅ | ✅ | ✅（gov 案显式 n/a，不伪造） |
| `time_origin_stable` | ✅ | ✅ | ✅ | ✅ |
| `bundle_stable`（无 HMR/资源集变更） | ✅ | ✅ | ✅ | ✅ |
| `panel_open` | open 模式 | ✅ | ✅ | ✅ |
| `kernel_reachable` | — | —（读回失败只影响 new_turn） | ✅ | — |
| `child_node_present` | — | — | ✅ | — |
| `usage_anchor_present` | — | — | ✅ | — |

**V3 强自检（任务书七项，全 true 才可判）**：`cdp_connected + composer_ready + anchor_hit + kernel_reachable + child_node_present + usage_anchor_present + injection_readback`。另加 `panel_open / time_origin_stable / bundle_stable` 三个硬门（同一 `self_check_report` 机制）。

---

## 三、V2a 标定探针

### 3.1 两种模式

| 模式 | 行为 | 相位取数 | 真实节点 |
|---|---|---|---|
| `open` | 确保面板打开 | `[data-cluster-panel-root][data-r9-root-phase]`（另读 chip 交叉验证） | `[data-cluster-node]` / `[data-r9-session-id]`，与**注入前 baseline** 差 |
| `closed` | **不打开**面板 | 仅 `[data-r9-entry-phase]` / `[data-r9-entry-pending]` | **`not_applicable`**（不是 0/hong） |
| `auto` | 按启动时面板状态落 open/closed | 同上 | 同上 |

### 3.2 触发链（顺序）

`find_page → install_watchers → bundle_snapshot(before) → 首 tick 自检（r9 core / session / timeOrigin）→ 模式落定 →（open）ensure_panel → wait_for_idle → 注入前 baseline + timing ring snapshot@注入时刻 → pre_injection_clean（残留 ghost/pending 或非 idle ⇒ undecidable，不注入）→ 注入中文 prompt → 50–100ms 采样 → **采样窗口之后** DOM echo / 核 nonce 回读 → bundle_snapshot(after) → scope ring → 判据`。

### 3.3 判据

| 判据 | required | 说明 |
|---|:--:|---|
| `phase_preparing_seen` | ✅ | 相位序列出现 `preparing` |
| `phase_preparing_verified` | ✅ | **必须**与 `[data-agent-working="true"]`（topic loading 同源）同窗；只出现字符串但无真实回合证据 ⇒ undecidable（不得用 `generating` 假源） |
| `phase_working_seen` | ✅ | 出现 `working` |
| `phase_idle_seen` | ✅ | 出现 `idle` |
| `injection_retrievable` | ✅ | 采样后 DOM 或核侧可检索 nonce |
| `panel_mode` | ✅ | open ⇒ 面板开 + 节点可判；closed ⇒ 面板关 + 节点 n/a |
| `real_node_new` | open ✅ / closed n/a | 注入前 baseline 差 ≥1 |
| `ghost_seen` | support | DOM ghost 或 entry pending chip |
| `timing_ring_present` | ✅ precondition | 宿主 `window.__R9_INTENT_TIMINGS__` 可读 |
| `timing_ring` | support | `intent→start` / `start→DOM` P50/P95；n<2 ⇒ `null + insufficient_samples`（绝不判绿） |

时间窗不可稳定时：`--reveal-delay-ms <n>` 注入并写 `test_seam.ghost_reveal_delay={injected:true,delay_ms:n}`；默认 0 = 产品自然窗口。

---

## 四、V2b 六例

> 每例：**新回合**（唯一 nonce + 核侧 user delta ≥1，required precondition）、注入前 baseline/ring scope、残留 ghost ⇒ undecidable、**回读在采样之后**、`ghost=0/real=预期`、`start-hold` 逐例标 `injected+holdMs`。

| 例 | 入口 / 注入 | required 判据（全 matched 才 `observed`） | 已知陷阱 |
|---|---|---|---|
| `replacement` | reveal delay 800ms；默认 start-hold **1600ms**（test seam） | V2B 5 项（intent/ghost visible/ghost cleared 非 timeout/real present/real↔start child）+ `new_turn` + `real_delta=1` + `seam_label_ok` | timeout/cancel 移除 ≠ 替换；ghost 活过 startAt+tol 不算；注入前 ghost key 必须排除 |
| `start_before_reveal` | reveal delay **3000ms** | `intent_observed`、`start_before_reveal`（start−intent<3000）、`ghost_never_in_dom`（DOM+pending=0 且无 removal）、`ghost_zero_dom_and_pending`、`new_turn`、`real_delta=1` | hidden ghost 不入 DOM；pending 必为 0；有 removal 即不成立 |
| `timeout` | `GHOST_TIMEOUT_MS=1200`；默认 hold **2200ms** | `timeout_injected`、`ghost_revealed`、`ghost_gone_after_timeout`、`timeout_attribution`（start 可知且窗口内 0 新 start + 存活 ≥1200−tol + 无 cancel）+ `new_turn` + `real_delta`（已出现则 required=1；未出现但归因成立 ⇒ support） | start 不可知 ⇒ undecidable；短存活/cancel 证据 ⇒ 不 matched |
| `restored` | 自然 `restored=true` start；**不制造 reload** | `restored_start_observed`（precondition：本 scope 内真实 restored start）+ `ghost_cleared_for_restored` + `new_turn` + `real_delta=1` | 无真实 restored start ⇒ **undecidable**，绝不假绿；reload 会改 `timeOrigin` |
| `governance` | 治理族提示词 | `governance_observed`（gov DOM/ledger 增量 **且** `new_governance_sessions` 非空）+ `ghost_always_zero`；support `no_new_intent_frames` | 仅 dock 在场不算证据；治理子代理可能不进主树；新增治理子会话缺失 ⇒ precondition_not_met ⇒ undecidable |
| `concurrency2` | 一条提示词要求并行 2 个；默认 hold **1800ms** | `two_concurrent_ghosts`（DOM≥2）、`both_replaced_to_zero`（≥2 start + final 0 + 非 timeout）、`each_start_replaced`（两个 start 的 childSessionId 各映射到**不同**新真实节点）、`real_delta=2`；support `ring_two_intents`、`pending_equals_ghost` | 环 ≥2 不能替代 DOM；chip/DOM 不等仅 support；串行委派 ⇒ 条件未产生 ⇒ undecidable |

**seam 标注**：每例 payload 必含 `test_seam.start_hold={injected,hold_ms}` 与 `ghost_vars_injected/restored`；`injected` 顶层布尔仅表示**提示词是否真的注入**。默认 hold 值来自 `v2b_ghost_cases.DEFAULT_START_HOLD_MS`（replacement 1600 / timeout 2200 / concurrency2 1800），可用 `--start-hold-ms` 覆写。

---

## 五、V3 强自检（跨回合 usage）

### 5.1 场景

1. 优先复用本页 ring 中已有 `childKernelSessionId + childSessionId` 的 child；无则 turn A 委派创建；
2. **turn B + turn C 两次真实 `task_id` resume**（均注入 `task_id="<childKernelSessionId>"`）；
3. 每轮：用户消息增量、child 核消息增长、该 task_id 的 task 工具 part 增长。

### 5.2 强自检（全部 true）

`cdp_connected / composer_ready / anchor_hit / kernel_reachable / child_node_present / usage_anchor_present / injection_readback`，另加 `panel_open / time_origin_stable / bundle_stable`。任一 false ⇒ `undecidable`，不得判红/绿。

### 5.3 判据

| 判据 | 说明 |
|---|---|
| `two_real_task_id_resumes` | 核侧同一 child 的 target task_id 出现 ≥2 次、≥2 条不同消息；且**两次** resume 后 child 核消息均增长 |
| `usage_total_gt_0` | `[data-r9-usage-total] >= 1` |
| `instance_id_distinct` | `instanceId != childSessionId`（SUP-R9-06：instanceId 不是 node id） |
| `origin_kept` | `instanceId = reuse:<originInputId>:<childSessionId>`；origin 两次相同、不是当前 resume 回合的 user id、不是 child session |
| `jump_real_session` | 点 `[data-jump-session]` 后：优先 redux-persist `activeSessionIdMap` 精确命中真实 child；DOM title 仅兜底；instanceId 命中不算 |
| `archive_no_throw` | 归档 tab：`scene=archive`、`alert=0`、无新增 `error/unhandledrejection` |
| `hud_work_usage_or_null` | `[data-cluster-turn-work]` 缺失 = null（允许）；存在则不得等于 child `created_at` 推算的 stale span（tol 5s） |

---

## 六、V4 五案（E2 / E4 / f34 T2/T3 / 治理 P0）

通用：`find_page → install_watchers → bundle(before) → 首 tick 自检 → ensure_panel → wait_for_idle → 内核 before → 注入 nonce → 等真实节点 → UI 终止（节点→卡片→终止→弹层→scope→确认）→ after → bundle(after)`。终止证据优先取 `window` CustomEvent `eureka:cluster-terminal`（detail 含 `id/state/frameId/actor/scope`）；`eureka:cluster-terminal-unmapped` 必须为空（support）。

| 案 | 前置 | required 判据 | 陷阱 |
|---|---|---|---|
| `e2_subtree` | 真实 ≥2 层嵌套；内核后代 ≥2 且在 DOM | `target_terminal_cancelled`、`all_descendants_terminal`（终态 + terminated 标记；succeeded 的 flag 单独显式放宽）、`terminal_events_cover_subtree`（每后代有 frameId） | 后代集合取内核 `session_descendants`；DOM id 先内核后 cherry join，未解析不猜；`data-cluster-terminated` 对 succeeded 天然 false（只此一例放宽） |
| `e4_redelegate` | 存在 running child | `child_terminal_cancelled`、`terminal_feedback_observed`（事件 / 卡片 termination / action notice 三通道）、`redelegate_new_child_running`（**不同 id** + 运行态）、`new_turn_evidenced` | 再注入前快照 `ids_pre_redelegate`，防父级自动 retry 冒充；feedback notice 是隐藏 `role=status`、TTL 6s |
| `f34_t2` | running child，内核父/root 可读 | `zero_parent_root_user_delta`、`h2_e_original_terminal_frame`（state=cancelled + frameId + actor=human + **scope=node**）、`h4_a_no_root_continuation_prompt`；support `no_parent_message_input` | before/after 跨 confirm 点击；parent==root 时显式标注；内核不可读 ⇒ undecidable，不判红 |
| `f34_t3` | running、depth≥2 且有后代 | 同 T2 + `descendants_also_terminal` | scope 固定 node；后代缺行即红（已红先证） |
| `gov_terminate_p0` | `[data-gov-dock]` 挂载 + ≥1 非终态成员含 `[data-gov-action=terminate]` | `gov_terminal_event`（cancelled/failed + frameId）、`no_crash`（alert=0、无新 error/rejection、bodyLen>0、CDP 仍活）、`gov_member_removed_or_terminal`、`page_still_alive`（2 ticks）；support `unknown_count_not_increased` | dock 仅 open 时挂载；治理成员不在主树，弹层由 Panel 级 NodeActionPanel 承载；`[data-terminate-error]` 本身 role=alert，原始文案另存；本案不注入 prompt，`injection_readback` 显式 **n/a**（不伪造 true） |

---

## 七、离线红先证（已执行；详见 `probes/P2_REDFIRST.md`）

```
cd D:\eureka_agent\test_reports\f27\r9\t3t5\probes
python -m py_compile p2_common.py v2a_probe.py v2b_probe.py v3_probe.py v4_probe.py   # rc=0
python v2a_probe.py --selftest-judge --out out\_selftest_v2a_p2.json                  # 7 + common 13 = 20
python v2b_probe.py --selftest-judge --out-dir out                                    # 6 + common 13 = 19
python v3_probe.py --selftest-judge --out out\_selftest_v3_p2.json                    # 9 + common 13 = 22
python v4_probe.py --selftest-judge --out out\_selftest_v4_p2.json                    # 27 + common 13 = 40
```

结果：**全部 `ok:true`，失败项 `[]`**。RED = 反事实断言必须抛 `AssertionError`；GREEN = 正例通过。证据文件：`out/_selftest_v2a_p2.json` / `_selftest_v2b_p2.json` / `_selftest_v3_p2.json` / `_selftest_v4_p2.json`。

负路径（离线，无页面接触）：

```
$env:R9_CDP_PORT="9333"; python v2a_probe.py --deadline 2    # refused=true, rc=2
$env:R9_CDP_PORT="9333"; python v2b_probe.py --case replacement --deadline 2  # rc=2
$env:R9_CDP_PORT="9333"; python v3_probe.py --deadline 2    # rc=2
$env:R9_CDP_PORT="9333"; python v4_probe.py --case gov_terminate_p0 --deadline 2 # rc=2
```

---

## 八、L-LIVE 可直接执行的逐案命令清单

> **前置硬门（缺一不得开始）**
> 1. **G-T2b r5 已覆盖当前 bundle**：本次 P-PROBE 会话期间检测到**外部并发产品写入**（非本叶）：`AgentSessionMessages.tsx` 2026-10-28 00:33:33、相关测试 00:32–00:35、`EurekaAgentService.R9BusContract.test.ts` 23:40:12。**L-LIVE 前必须确认 G-T2b r5 覆盖这些改动或已回退**；否则 live 证据不对应已复审代码。
> 2. dev-14 就绪：vite **5187** / CDP **9347** / api **23347**（`test_reports/runtime_ports*.json` 为运行期唯一权威）；核/桥为共享面，不随 offset。
> 3. 受控 reload 后跑 HMR 门（只读）：`python ..\..\probes\prelive_gate.py --observe 10` → `observed`；本轮 bundle 指纹写入证据。
> 4. 同一时刻只跑一个 conductor；每轮 ≤5 min；`--deadline` ≤295；不得在 live 窗口内改产品/前端；出现 HMR/`timeOrigin` 变化即 `undecidable`，停轮重来。
> 5. 失败/红不得以“重跑直到绿”掩盖；`observed` 仅器械级，不是产品通过。

```powershell
cd D:\eureka_agent\test_reports\f27\r9\t3t5\probes
$env:R9_CDP_PORT="9347"          # 绝不使用 9333
$env:R9_KERNEL_BASE="http://127.0.0.1:4096"   # 若运行期权威显示 4097，以实际为准

# 0) 离线准入（任何 live 之前；每条均应 ok:true）
python -m py_compile p2_common.py v2a_probe.py v2b_probe.py v3_probe.py v4_probe.py
python v2a_probe.py --selftest-judge --out out\_selftest_v2a_p2.json
python v2b_probe.py --selftest-judge --out-dir out
python v3_probe.py --selftest-judge --out out\_selftest_v3_p2.json
python v4_probe.py --selftest-judge --out out\_selftest_v4_p2.json

# 0.5) HMR / bundle 门（只读，先受控 reload）
python ..\..\probes\prelive_gate.py --observe 10

# 1) V2a：open 模式（真实节点）——先标定相位
python v2a_probe.py --mode open --deadline 240 --interval 0.075

# 2) V2a：closed 模式（只读相位/chip；节点判据 n/a）
#    前置：面板必须已关闭；若已打开，先手动关闭（否则探针判 undecidable，不猜）
python v2a_probe.py --mode closed --deadline 120 --interval 0.075

# 2b) 若自然 ghost 窗口（40–200ms）反复错过：注入 reveal delay 并保留注入标记
python v2a_probe.py --mode open --deadline 180 --interval 0.075 --reveal-delay-ms 800

# 3) V2b 六例（逐例；例间等入口 idle；不要 --case all 作为首次运行）
python v2b_probe.py --case replacement        --delay-ms 800  --start-hold-ms 1600 --case-window 30 --deadline 60
python v2b_probe.py --case start_before_reveal --delay-ms 3000 --case-window 40 --deadline 60
python v2b_probe.py --case timeout            --timeout-ms 1200 --start-hold-ms 2200 --case-window 25 --deadline 60
python v2b_probe.py --case restored           --case-window 35 --deadline 60
python v2b_probe.py --case governance         --case-window 40 --deadline 70
python v2b_probe.py --case concurrency2       --delay-ms 800  --start-hold-ms 1800 --case-window 35 --deadline 70

# 4) V3：两次真实 task_id resume + usage/instance/origin/jump/archive/HUD
python v3_probe.py --deadline 280 --interval 0.075

# 5) V4 逐案（UI 真实终止路径；每案独立）
python v4_probe.py --case e2_subtree       --deadline 110 --case-window 60
python v4_probe.py --case e4_redelegate    --deadline 110 --case-window 60
python v4_probe.py --case f34_t2          --deadline 80  --case-window 45
python v4_probe.py --case f34_t3          --deadline 110 --case-window 45
python v4_probe.py --case gov_terminate_p0 --deadline 70 --case-window 40
```

**读取顺序**：先 `verdict_reason / self_check_report.failed`，再看 `criteria_failed`；任何 `self_checks` 非 true 时**只看 `undecidable`**，不得把 `criteria` 当产品红/绿。`product_verdict` 永远是 `not_evaluated`。

**偏移实例**：若 9347 被占，领用新 offset 并显式 `$env:R9_CDP_PORT=9333+N`、`$env:R9_VITE_PORT=5173+N`；不得改脚本默认值。

---

## 九、已知陷阱（本轮新增/重申）

1. **start-hold 是测试 seam**：replacement/timeout/concurrency2 默认启用；必须读 `test_seam.start_hold`，不得把 seam 下的 `observed` 当作纯自然路径证据。
2. **`preparing` 假源**：相位字符串出现不等于真实回合；必须与 `[data-agent-working="true"]` 同窗（V2a `phase_preparing_verified`）。`runtime.generating` 永不作为证据。
3. **restored 不得造假**：无真实 `restored=true` start ⇒ `undecidable`；探针不制造 reload。
4. **governance 不得只看 dock**：必须同时有 gov DOM/ledger 增量 **和** 新增治理子会话；否则前置未满足。
5. **面板关闭**：节点/ghost DOM 判据 n/a，不是 0/红；`[data-r9-root-phase]` 也挂 TriggerShell，不是面板开启证据。
6. **HMR/`timeOrigin`**：每轮首尾 bundle 指纹；窗口内变化 ⇒ `undecidable`；`?t=` 归一化不能自证历史 HMR，live 前必须受控 reload。
7. **9333**：硬拒；`--allow-baseline` 仅在人类显式授权时使用（R9 offset 14 不需要）。
8. **单次 ≤5min**：所有探针内层 cap 295s、外层 `wait_for(300)`；超时即停，不叠加负载。
9. **DOM 文本无分隔 / rAF 失焦节流**：只用计数/属性/事件；不据动画时间判红。
10. **V4 终止弹层是 body portal**：`[data-terminate-modal="true"]` 全局选择器；scope 每次打开重置为 node，点 subtree 必须在弹层打开后。
11. **V4 治理成员不在主树**：终止弹层由 Panel 级 NodeActionPanel 承载；`[data-terminate-error]` 本身是 `role=alert`，归因看 `alert_texts`。
12. **V3 jump**：优先 redux-persist `activeSessionIdMap` 精确 id；DOM title 仅兜底；`instanceId` 命中真实 session id 不算通过。
13. **V3 HUD**：`[data-cluster-turn-work]` 缺失 = null 合法；存在时不得等于 child `created_at` stale span。
14. **外部并发写入**：live 前重跑 G-T2b r5 / bundle 门；本文件的静态自检不代表当前产品代码已复审。

---

## 十、三值残余（未闭合 / 当前不可判定）

| 项 | 三值 | 说明 |
|---|---|---|
| V2a live（open/closed） | **未执行** | 依赖 dev-14 + G-T2b r5 + HMR 门 |
| V2b 六例 live | **未执行** | 依赖真实回合；restored/governance/concurrency 条件可能不产生 |
| V3 live | **未执行** | 依赖两次真实 resume、usage 宿主装配、jump/detail 可达 |
| V4 五案 live | **未执行** | 依赖真实嵌套/再委派/治理成员 |
| `restored` 真实 start | **当前不可判定** | 无 live；无真实 restored ⇒ 设计内 undecidable |
| `governance` 新增治理子会话 | **当前不可判定** | 依赖核 `/session` 的 agent 字段与真实治理触发 |
| `concurrency2` 双并发 | **当前不可判定** | 模型串行时条件未产生 |
| V4 e2 多层嵌套 / e4 再委派 / gov 成员 | **当前不可判定** | 依赖真实模型行为 |
| 任何产品判定 | **`not_evaluated`** | 闭合权 = V-A / GN-004 / 人类 |

---

## 十一、子叶与 task_id（逐字）

| 子叶 | 写面 | task_id（原文） |
|---|---|---|
| P-V23 | `v2a_probe.py` / `v2b_probe.py` / `v3_probe.py` | `ses_e82037e44ffeVCypgRErPwVb1Z` |
| P-V4 | `v4_probe.py` | `ses_e82035cedffejcvlTHLC1gt6tq` |

Lead 复核（本会话）：对两叶文件执行 `py_compile` + 四探针 `--selftest-judge` 全量复跑，均 `ok:true`；并修正/加固：
- V2b `session_selected` 纳入 required 自检并落盘；
- V2b 治理 ledger baseline 移到注入前（原实现会结构性 delta≈0）；
- V4 治理案 `injection_readback` 由伪 `True` 改为显式 n/a + 从 required 自检排除；
- V3 jump 增加 redux-persist 精确 active session id（DOM title 仅兜底）；
- 四探针内层 cap 295s / 外层 300s，避免越过 ≤5min。

---

## 十二、声明

- **未跑 live**；未启停 dev / 核 / 桥；未 build；未连 9333；未改产品代码 / 测试 / `public/` / `.trae/` / 锚点 / 既有 probes。
- **不宣称 V2a/V2b/V3/V4 live 通过，不宣称 R9 / W1-β 闭合。**
- 所有脚本输出 `product_verdict = not_evaluated`；`observed` 仅器械级。
- 外部并发产品写入（00:32–00:35）未由本叶产生；L-LIVE 前必须重新确认 G-T2b r5 / bundle 门。
