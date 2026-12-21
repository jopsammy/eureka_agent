# R13.5 叶 P6+P7 · single-tier 因果账本（causal ledger）

> 预注册：`harness/CAMPAIGN.md`。本账本只做 single tier；不改产品；不跑 7 tier。

## 1. 臂状态

| arm | status | n | 说明 |
|---|---|---:|---|
| B-old | PASS | 21 (ok 21) | A_main / B_render / 4 段可测 |
| B-new (F34 A_main) | UNDECIDABLE | 2 probe smoke | f34_a_main_unmeasurable:no_delegated_child_on_prokaryon(no_task_tool) |
| B-new (A_main_kernel) | PASS | 21 | 独立指标，不与 F34 A_main 混 |
| B-new-nplus | SKIPPED(condition) | 0 | 条件不成立（B-new F34 A_main 不可测） |
| A0-static | BLOCKED | 0 | 缺忠实静态夹具 |
| A1-frame-only | BLOCKED | 0 | 缺只发终态帧的忠实开关 |
| A2-quiescent | BLOCKED | 0 | 缺静默开关 |

## 2. B-old 段分解（OK 样本，p50 / p95 / max）

| 段 | n | p50 | p95 | max |
|---|---:|---:|---:|---:|
| frame→store (frame_to_stream) | 21 | 3.0 | 8.7 | 359.0 |
| store→store (stream_to_store) | 21 | 0.3 | 0.7 | 1.0 |
| store→commit (store_to_commit) | 21 | 165.5 | 204.9 | 207.5 |
| commit→UI (commit_to_ui) | 21 | 52.9 | 380.1 | 425.3 |
| B_render | 21 | 260.2 | 534.4 | 598.8 |
| A_main | 21 | 131.9 | 184.2 | 214.2 |
| D_commit | 21 | 165.5 | 204.9 | 207.5 |
| D_DOM | 21 | 52.9 | 380.1 | 425.3 |

恒等式（逐样本）：`B_render = f2s + s2st + s2c + c2u`；最大绝对误差 = 0.0 ms（n=21，不可评估 0）；未归属阈值 30ms ⇒ 超限=False。

## 3. A_main_kernel 与 F34 A_main 分离

- B-old：F34 `A_main` = 131.9 / p95 184.2；`A_main_kernel` = null（旧桥 8770 无 kernel_timing）。
- B-new：F34 `A_main` = **UNDECIDABLE**（f34_a_main_unmeasurable:no_delegated_child_on_prokaryon(no_task_tool)）；`A_main_kernel` = p50 6.7 / p95 8.3 / n 21（bridge 8771 healthz，真实 interrupt）。
- **P7 观测面已修复并活证**：probe kernel base/db/backend 可 env 覆盖（`F34_KERNEL_BASE/DB/BACKEND`，默认 4096 + opencode-dev.db 逐字不变）；prokaryon 活证 sid 200 / 旧核 404、truth DB `session.terminal` t_kernel 非空。
- **F34 A_main 仍不可测的真实原因（P7 归因）**：single tier 终止的是 **delegated child**；prokaryon 只挂 `f701_echo`（无 task/bash），模型明确回复无可用的 task 工具，truth DB 对 single-tier prompt 显示 **0 子会话**（root=ses_otpmpwm7eknw7x2qolxocjsb）。
- **二者不混**：A_main_kernel 不参与 B-new-nplus 条件判定。

## 4. 段 → 归属 → 证据 → 置信 → R14 动作

| 段 | 实测（B-old p50/p95） | 归属假设 | 证据 | 置信 | R14 动作 |
|---|---|---|---|---|---|
| frame→store | 3.0 / 8.7 | H1/H8/H4 | R13.5 probe 逐样本 4 段；核侧 A_main_kernel 单独计量 | 位置=高，原因=受 B-new 不可测限制 | 待 H4 修复后，用新核可观测面复测 frame→store |
| store→commit | 165.5 / 204.9 | H2/H6/H10 | 同上 | 位置=高，成分=UNDECIDABLE（A0/A1/A2 BLOCKED） | R14 先补静态/feature-off 忠实器械，再做 commit/layout 归因 |
| commit→DOM | 52.9 / 380.1 | H3/H9/H4 | 同上；慢簇位置（R13）落在此段 | 位置=高，原因=UNDECIDABLE（quiescent/trace 不可跑） | R14 先补 quiescent/trace 器械，再做 observer/paint 归因 |
| A_main | 131.9 / 184.2 | H7/H8 | F34 语义；A_main_kernel 单独 | 位置=中（P7：观测面 PASS，B-new 缺 delegated child=产品能力缺口） | R14 先补 prokaryon task/bash 工具（或治理子会话路径），再用已修复的 F34 面复测 H7/H8 |

**未归属结论**：B-old 逐样本 4 段和恒等于 B_render，最大误差 0.0 ms；`>30ms` ⇒ 未触发。B-new F34 A_main / 段分解仍不可测（**产品能力缺口**：prokaryon 无 task 工具 ⇒ 无 delegated child；P7 已把观测面与归因分开证清）⇒ **跨臂因果（H7/H8）UNDECIDABLE**，R13.5 不得据此进入 R14 优化。

## 5. A0-static / A1-frame-only / A2-quiescent

- A0-static：**BLOCKED** —— 无 headless-Chromium 静态单 SVG 夹具；不存在不改产品的忠实渲染面。
- A1-frame-only：**BLOCKED** —— 无只发终态帧/抑制流式 token 的产品开关；`--terminal-channel` 只切终态路由；`f34_hang_guard --no-stream` 只关看护自身 SSE。
- A2-quiescent：**BLOCKED** —— 无停止 post-commit 流式/observer 的忠实开关。
- 因此慢模式阈值 = **null**（不以 200ms 顶替）；快/慢只作描述，不作判据。

## 6. 红先证 / 器械自检

- 红侧：`arm=b_old` + base 23336 ⇒ AssertionError；frame/turn id 不配对 ⇒ AssertionError；frame 早于 decide ⇒ AssertionError。
- 绿侧：正确 arm / 正确 pairing fixture ⇒ PASS（判据非恒真）。
- 器械自检：B-old CDP 全部 9384；样本 21 ok / 0 non-ok 如实；B-new AMK 自检 PASS。

## 7. 叶 P7 · 可配置核观测面（kernel face）

| 项 | 结果 | 证据 |
|---|---|---|
| 旧核默认不变 | PASS | `F34_KERNEL_*` 未设 ⇒ 4096 + opencode-dev.db（selfcheck） |
| prokaryon 活证 | PASS（10/10 checks ok） | D:\eureka_agent\test_reports\f34\r13_5\f40\b_new2_p7_live\p7_live_kernel_face.json |
| sid 200/404 对比 | PASS | prokaryon=200 / 旧核=404（同一 ses id） |
| t_kernel 锚（completed/interrupted） | 1794539056298 / 1794539056714 | truth `session.terminal.appended_at_ms`（truth.event.session.terminal） |
| delegated child | n=0 | single-tier prompt 后 truth DB 无子会话；root 回复="无法执行：当前环境只提供 `f701_echo`（回显文本）这一个工具，没有 `task` 工具，也没有 bash/ping 执行能力，因此第 1 步无法真实发起。\n\n请确认是否要改用可用工具（例如用 `f701_echo` 回显该 pro" |
| dev-stack smoke（渲染面） | BLOCKED | D:\eureka_agent\test_reports\f34\r13_5\f40\r13_5_b_new_1\01_probe_round13.py |

dev-stack smoke 说明：两次尝试均被 F40 适配器资源门 `resource_avail_low` 拦下（attempt 1 avail_min=6126.1 MB；attempt 2 avail_min=6099.5 MB，后者证据保留；floor=6144 MB）；按 §4.16 立即停手、未叠加负载、清理 PASS。dev 实例本体常驻后系统余量仅 ~6.3GB，本机当前无法在 floor 之上跑完该 case。

## 8. P10 · B-new / B-new-nplus / A1 / A2 正式重跑（2026-11-13）

> 慢阈值 = A0-static d_dom p99 **65.73ms + 30ms = 95.73ms**（预注册，A2 p99 并列记录不静默改判据）。缺失 = null，不填 0。

### 8.1 臂状态

| arm | 实例/栈 | 状态 | n | 证据 |
|---|---|---|---:|---|
| B-new | dev-51 → bridge 8771 → prokaryon 23336 | **UNDECIDABLE**（F34 面缺失） | 7 attempts / 0 valid | `raw/b_new_p10/**`、`f40/p10_b_new_p10_*` |
| B-new smoke | 同上 | **PASS（字面门）**：child 在 truth DB（nonce 命中）+ terminal (interrupted) | 1 | `f40/p10_b_new_p10_smoke_check/smoke_child_check.json` |
| B-new-nplus | 未起栈 | **SKIPPED(condition)**：B-new A_main p50=null | 0 | `harness/p10/run_b_new_nplus.json` |
| A1-frame-only | B-new 栈 | **UNDECIDABLE**（无 UI 可终止 child；filter 0 chunk） | 2 attempts / 0 valid | `raw/a1_frame_only_p10/**` |
| A2-quiescent | B-new 栈 | **BLOCKED**（无 UI 目标 + `resource_avail_low` ×2） | 0 | `f40/p10_a2_quiescent_p10_*/summary.json` |
| A0-static | P9 headless Chromium | PASS（复用 n=100，不重跑） | 100 | `harness/p9_final_summary.json` |

**A_main_kernel（分列，不与 F34 A_main 混）**：P6 n=21 **PASS**，p50 6.7 / p95 8.3ms（bridge 8771 `/healthz.kernel_timing`，真实 interrupt）；P10 未重跑（P10 的问题是 F34 单层目标面，不是 A_main_kernel）。

### 8.2 关键归因（B-new 为什么仍不可测）

1. **child 已真实存在**：smoke 的 truth DB 扫描（按 nonce）找到 child `ses_5svut3rxjhjxmwf2ph4k4n7u`，其 user 文本含 `OK-S-<nonce>`，`session.terminal.reason=interrupted`；红先证（伪造 child/nonce 必须 AssertionError）PASS。
2. **但 F34 观测面缺失**：`GET /session/status` 仅有 **1** 条（router 的 `_meta` 不含 shard 内 task 创建的 child）；`child_in_router_status=False`；`child_in_cherry_sessions=none`。⇒ probe 无 `child_cherry`、无 DOM 锚点、无终止帧 ⇒ F34 `A_main` 不可测。
3. **不是 P8 的回退**：P8 的 `task/bash` 使 child 出生（truth 面已证），P10 的新缺口是 **出生后的跨层登记/可见性**（bridge 合成器要求 `info.parentID` + `(@<agent> subagent)` title；prokaryon `session.created` 两者皆无；router 状态也不含 shard 内 child）。
4. **n=21 不可达**：blocked 样本每例吃掉 55s stall 窗口，108s case deadline 只容 1 样本（7/7 case `TIMEOUT_PARTIAL`）；不是放弃，而是该面下不可达。

### 8.3 段 / 归属 / 证据 / 置信 / R14

| 段 | P10 实测 | 归属 | 证据 | 置信 | R14 |
|---|---|---|---|---|---|
| F34 A_main（B-new） | null（7/7 无 OK 样本） | H7/H8 | truth child 存在但 router/cherry 不可见 | 位置=高；值=UNDECIDABLE | 先补 child 登记 + router 可见性，再复测 |
| frame→store（B-new） | null | H1 | 无终止帧 ⇒ 无 t_frame_emit | UNDECIDABLE | 同上 |
| store→commit（B-old 参考） | p50 165.5 / p95 204.9（P6 n=21） | H2/H6/H10 | A0 d_commit p50 16.85 / p99 60.20 ⇒ 非单次 commit | 位置=高；成分=UNDECIDABLE | feature-off/Profiler 仍缺 |
| commit→DOM（B-old 参考） | p50 52.9 / p95 380.1（P6）；慢簇 ~270ms | H3/H9 | P9 A2 n=3 quiescent 后仍 338/283ms，dom_stable=false | 位置=高；原因=UNDECIDABLE | 补 observer/二次 commit/paint trace |

**未归属**：B-old 逐样本恒等式 max err **0.0ms**（n=21，>30ms 未触发）；B-new 无 OK 样本 ⇒ null（非 0）。慢阈值 **95.73ms**；A2 并列 p99 = 337.1（n=3，含慢簇，不作底噪）。

**七段恒等式（P9 A1/A2 n=3，逐样本；缺失=null 不填 0）**：A1 `A_main+B_render=D_total` max err 0.0 ms（n=3，不可评估 0）；四段和=B_render max err 0.0 ms；A2 `A_main+B_render=D_total` max err 0.0 ms（n=3，不可评估 0）；四段和=B_render max err 0.0 ms。

### 8.4 H1–H10

| H | 判定 | 证据 |
|---|---|---|
| H7 | WIRING_PASS / A_MAIN_TRANSFER_UNDECIDABLE | A0-wiring W-A..W-E PASS; B-new child exists in truth DB (nonce hit + terminal) but is absent from router /session/status (n=1) and from cherry agents.db -> no F34 single-tier target |
| H1 | FALSIFIED_FOR_OLD_170MS / UNDECIDABLE_ON_B_NEW | P6 B-old frame->stream p50 3.0ms, flat; B-new frame->store unmeasurable (no termination frame) |
| H8 | DIRECT_FALSIFIED / INDIRECT_UNDECIDABLE | P6 per-sample identity exact (max 0.0ms); new-kernel A_main comparison lacks a measurable B-new A_main |
| H2 | LOCATION_STORE_TO_COMMIT / COMPOSITION_UNDECIDABLE | P6 B-old store->commit p50 165.5ms vs A0-static d_commit p50 16.85ms / p99 60.20ms -> not a single React commit; feature-off arms not run |
| H10 | UNDECIDABLE | labels/rails/camera feature-off not run |
| H3 | FALSIFIED_AS_SOLE_CAUSE(P9 n=3) / P10_N21_UNDECIDABLE | P9 A2 n=3 after stopping post-commit chunks + CSS: D_DOM 338.2/21.8/282.7ms, dom_stable=false; the slow cluster survives quiescence, so post-commit chunk/CSS is not the driver |
| H9 | UNDECIDABLE_NARROWED | remaining non-chunk commit path (observer/second commit/paint/GC) survives quiescence; no trace/periodogram instrumentation |
| H4 | DEVICE_PASS / CROSS_ARM_UNDECIDABLE | red-first oracles (arm consistency, frame pairing, duplicate/old frames) two-run PASS; B-old identity max abs err 0.0ms; B-new unattributed unevaluable (null, never 0) |
| H5 | SKIPPED(condition) | B-new F34 A_main p50 null -> pre-registered N++ condition unmet |
| H6 | NOT_RUN | dev vs production build not in P10 scope |

### 8.5 R14

R14 must first restore a measurable F34 single-tier target on prokaryon: (1) register task children in cherry with parent/title (bridge synthesizer needs info.parentID + the '(@<agent> subagent)' title signature) AND (2) make child sessions visible to the router status map; then rerun B-new n>=21. (3) rerun A1/A2 n>=21 on a faithful live renderer stack under the memory floor. No renderer optimization from current data; do not change the N++ default.




## 9. P12 · child 登记验证 + 正式臂（2026-11-13）

> 结论：**child 登记 = REGISTERED_LIVE**（truth + cherry `agents.db` 双面实测）；**B-new / B-new-nplus /
> A1 / A2 = BLOCKED(resource_avail_low)**（n=0）。不据 null 数据做 renderer 判断；未改 N++ 默认。
<!-- P12-FINALIZE -->

| 环 | 值 | 判定 |
|---|---|---|
| truth child | `ses_ld6esh6ndkys26gyyqf6jcp6` parent `ses_hg4v4ecqsfoxzwk6joro7ib3`；title `F02S-F02SI1794551073_0 (@general subagent)`；parentID/info.parentID 一致；nonce `F02SI1794551073_0` 命中 | PASS |
| truth terminal | child `session.terminal` = `failed`（栈拆除/中断后结算） | 记录 |
| cherry `agents.db` | child 行 `session_1794551076083_qzx06t1ki`，`agent_session_id=ses_ld6esh6ndkys26gyyqf6jcp6`，`parent_session_id=session_1794551059633_8iddmgbgn` → 父行 `agent_session_id=ses_hg4v4ecqsfoxzwk6joro7ib3` | **PASS** |
| synthesizer | `agents.db` 行只能由 cherry `handleSubagentStart` 写入 ⇒ start 帧已投递并被消费 | 隐含 PASS（P11 23 单测 + 绿回放佐证） |
| bridge `/session/status` / kernel 投影 | 本会话未复查（栈已拆）；P11 live 已 PASS | 前证 |

- 采样证据：`task_bash/p12/evidence_child_registration.json`、`f40/p12_smoke_*`。
- **注意**：该 agents.db 行是**资源 BLOCKED 案例**的持久化副作用；F40 case 本身 = BLOCKED（非 PASS）。
- 门器械自检：`f40/p12_gate_selftest` 全绿（8/8，红先证两跑制：伪 child/伪 nonce 必 AssertionError）。
- 段/未归属：无 OK 样本 ⇒ 全 null（不是 0）；`>30ms` 判据不适用。
- 资源实测：dev 栈稳态 avail 6.33–6.86GB，F40 地板 6144MB；案例运行中下探 6069–6140MB。


## 10. P13 · B-new n=21（资源窗口 trim）+ A1 / A2 n=21（2026-11-13）
<!-- P13-FINALIZE -->

> 结论：**B-new 在 trim 后的资源窗口内跑满 n=21**；identity 逐样本 0.0ms；**B-new A_main p50
> 183.0ms 未低于 131.9 ⇒ B-new-nplus = SKIPPED(condition)**；A1 / A2 各 n=21
> （器械 live_arms verdict PASS 7/7）。不改产品 / public / cherry / U0 / r12_equiv3 / F701 freeze /
> N++ 默认。

### 10.1 资源门（实测）

| 项 | 值 |
|---|---|
| 预注册地板 | **6144.0 MB（未降；CLI 传更低值直接 rc=2 拒绝）** |
| spawn 前 trim | `11409 → 12087 MB`（trim 记录 `task_bash/p13/trim_once.json`） |
| 35 个 F40 case 的 `avail_before` | min **8913.2 MB** / max 12126.6 MB |
| 案例内 `avail_mb_min` | min **8124.2 MB** |
| 低于地板 case 数 | **0** |
| 单 case 最大 wall | 110.5 s（墙 120s / whole 120s / step 30s / stall 30s） |
| trim 次数 / 累计回收 / 单次峰值 | 47 / 30260 MB / 1527 MB |

### 10.2 臂状态与样本量

| arm | 实例/栈 | 状态 | n(OK) | 备注 |
|---|---|---|---:|---|
| B-new（N++ off） | prokaryon 23336 → bridge 8771 → dev-51 | **RUN** | **21** | 7×3 案例中每案例第 2/3 样本 `sample_wall_44s` TIMEOUT（共 7 条），另 14×1 补足 |
| B-new-nplus | 未起 | **SKIPPED(condition)** | 0 | A_main p50 183.0 ≥ 131.9（条件不成立） |
| A1-frame-only | dev-51 → 旧 bridge 8770 → 4096 | **RUN** | 21 | `frame: PASS` 7/7 |
| A2-quiescent | 同上 | **RUN** | 21 | `quiescent: PASS` 7/7 |
| A0-static | P9 headless n=100 复用 | PASS | 100 | 慢阈值 95.73ms 不变 |

- **口径说明（器械，不改产品）**：`harness/run_r13_5.py` 的 `arm_b_new` 只支持 probe-only + 7×AMK，
  且无 trim / 每 case 硬门；P13 在 `task_bash/p13/run_p13.py` 复用其原语（`dev_env` /
  `bridge_snapshot` / `kernel_sidechannel` / `sample_line`）并补齐「每 case trim + avail≥6144 硬门」，
  以任务口令 `--arm b_new --tier single --samples 3 --count 7` 等价执行。属测试器械脚手架，
  不触碰产品 / 契约 / 默认开关。
- **样本构成（H4 注意）**：B-new 前 7 例为 `samples=3` 的**首个样本**（第 2/3 样本 44s
  `sample_wall` TIMEOUT），后 14 例为 `samples=1`；两者都是 fresh-mount 单样本，但**案例内位置
  不同**，故 B-new 与 B-old 的 p50 对比仍带「跨栈 + 跨时段 + 构成不同」的口径限制（H4=UNDECIDABLE）。

### 10.3 七段 / 指标（p50 / p95，n=21）

| 指标 | B-new | A1-frame-only | A2-quiescent | B-old 参考（P6） |
|---|---:|---:|---:|---:|
| A_main | 183.0 / 1360.8 | 128.9 / 174.5 | 122.2 / 163.0 | 131.9 / 184.2 |
| A_main_kernel（分列） | 23.0 / 39.1 | —（旧核无） | —（旧核无） | — |
| frame→stream | 2.3 / 395.7 | 4.0 / 387.0 | 5.0 / 384.6 | 3.0 / 8.7 |
| stream→store | 0.6 / 1.0 | 0.3 / 0.8 | 0.4 / 0.7 | 0.3 / 0.7 |
| store→commit | 136.2 / 172.6 | 140.2 / 174.9 | 143.9 / 174.8 | 165.5 / 204.9 |
| commit→UI(D_DOM) | 40.3 / 312.9 | 39.4 / 325.0 | 41.6 / 51.4 | 52.9 / 380.1 |
| B_render | 188.9 / 554.3 | 207.4 / 583.0 | 199.6 / 510.2 | 260.2 / 534.4 |
| D_total | 392.2 / 1782.4 | 343.3 / 766.3 | 320.2 / 649.7 | 417.6 / 692.8 |
| slow（D_DOM>95.73） | 5/21 | 3/21 | 1/21 | 7/21 |

- **逐样本恒等式**：B_render = 四段和，B-new / A1 / A2 均 **max abs err 0.0 ms（n=21，不可评估 0）**；
  `D_total = A_main + B_render` 同为 0.0 ms。⇒ **未归属 max = 0.0 ms < 30ms**，不触发 UNDECIDABLE。
- **A_main 与 A_main_kernel 分离**：B-new A_main_kernel p50 23.0 / p95 39.1；
  A_main p50 183.0 / p95 1360.8；**主侧 gap（A_main − A_main_kernel）
  p50 152.1 ms，min 34.9 / max 1354.2**；4/21 样本 A_main > 800ms（1360.8 / 1368.4 / 1284.2 / 855.8），
  同期 kernel 仅 12.5–47.9 ms ⇒ **热段在主进程/桥 frame 路径，不在核队列**。
- **D_DOM 慢簇**：B-old 7/21 → A1 3/21 → **A2 1/21**，p95 380.1 → 325.0 → **51.4 ms**
  （A2 `quiescent: PASS` 7/7 器械已介入）⇒ post-commit 流式/CSS 是慢簇的主因（H3，n=21），
  仍余 1 条 303.7ms 未解释（非唯一原因）。

### 10.4 child 登记（复核）

- G1–G4 / G6 / G7 **全真**（truth child + `session.terminal` + cherry `agents.db` 行，nonce 命中）；
  两次 checkpoint（case 1 / case 8）一致 ⇒ **登记字面成立**。
- **G5**（bridge `/api/session/status` 内 child）= false（`router_status_n=0`）；
  **G8**（truth 事件上 synth replay 的 start+finish）= false（terminal=`interrupted`）。
  两者记为 **UNDECIDABLE（时序/回放面）**，不作为屏蔽 B-new 的门——A_main 已端到端测到。

### 10.5 H1–H10（P13 更新）

| H | P13 判定 | 证据 |
|---|---|---|
| H1 | **FALSIFIED**（frame→store/IPC/SSE/队列） | B-new frame→stream p50 2.3 / stream→store 0.6；A1 terminal-only 未降该段；identity 0.0 |
| H2 | 位置=store→commit（p50 136.2–143.9）；成分 **UNDECIDABLE** | 三臂 store→commit 均为主段；A0 d_commit p50 16.85 说明非单次 commit；feature-off 未跑 |
| H3 | **SUPPORTED（n=21，非唯一）** | A2 quiescent：D_DOM 慢簇 7/21→1/21，p95 380.1→51.4；残 1 条 303.7 |
| H4 | 器械 **PASS**；跨臂 **UNDECIDABLE** | 恒等 0.0、clock skew −0.2ms、selftest 6/6；B-new 与 A1/A2 不同栈/时段 |
| H5 | **SKIPPED(condition)** | A_main p50 183.0 ≥ 131.9 |
| H6 | **NOT_RUN** | dev vs production 不在 P13 范围 |
| H7 | 接线 PASS；A_main 转移 **FAIL（未改善）** | bridge strict prokaryon 读回全真；A_main p50 183.0 > 131.9（n=21；去 4 条 tail 后中位仍 170.6） |
| H8 | direct **FALSIFIED**；indirect **FALSIFIED/弱** | identity 0.0；A_main_kernel 23ms 不解释 A_main 183ms；主侧 gap p50 152ms 在 frame-emit 前 |
| H9 | **UNDECIDABLE（收窄至残余 1 条）** | A2 后仅 1/21 慢；无 trace/periodogram |
| H10 | **UNDECIDABLE** | labels/rails/camera feature-off 未跑 |

### 10.6 R14 决策（主决策 + 不做什么）

1. **先修主进程/桥 frame 路径**：A_main − A_main_kernel = p50 152ms、tail 1.3s（4/21），而 kernel 仅
   12.5–47.9ms、frame→store 仅 2.3ms ⇒ R14 的第一杠杆在 **frame emit 前的桥/主进程**，不是核、也不是 commit。
2. **再解 store→commit 成分**（p50 136–144ms）：需 feature-off（labels/rails/camera/USAGE/actions）+ Profiler；
   现有证据只能定位、不能归因到具体 DOM。
3. **D_DOM 慢簇走终态串行化 / observer 隔离**（H3 n=21 支持；A2 器械已证 7→1）。
4. **不做**：不因 A_main p50 183 就判 F701 更差（跨栈/跨时段，H4 未闭合）；不叠 N++（条件未达）；
   不起 renderer 微优化（memo）项目。
