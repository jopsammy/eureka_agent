---
timestamp: "2026-10-27 15:25:00"
issue_id: "模块0-20261027-R9-P"
status: "已完成（探针编写 + 离线自检；live 未执行）"
related_files:
  - "d:/eureka_agent/test_reports/f27/r9/probes/cdp_common.py"
  - "d:/eureka_agent/test_reports/f27/r9/probes/intent_timeline.py"
  - "d:/eureka_agent/test_reports/f27/r9/probes/v2a_calibration.py"
  - "d:/eureka_agent/test_reports/f27/r9/probes/v2b_ghost_cases.py"
  - "d:/eureka_agent/test_reports/f27/r9/probes/README.md"
  - "d:/eureka_agent/test_reports/f27/r9/probes/SELFTEST.md"
affected_modules: ["模块12", "模块0"]
---

# R9 T3–T5 · P 叶报告（探针 owner）

> **写面**：仅 `test_reports/f27/r9/probes/**` 与 `test_reports/f27/r9/t3t5/P_REPORT.md`。
> **未写**：产品代码 / 测试 / 锚点 / `public/` / `.trae/`。**未启停 dev / 核 / 桥**，**未 build**，
> **未向真实会话发提示词**（dev-14 按任务书尚未就绪）。所有 live 结论 = **未执行**。
> **不宣称 V2a / V2b 闭合**：本叶产出的是探针与其离线判据证明；`product_verdict` 恒为
> `not_evaluated`。
>
> **G-T2b 修正批（2026-10-27）**：GN-004 `ses_e8350b1b0ffeN233wTTf5OmSwE` 判「V2b live 门
> BLOCK / V2a 有条件允许」；本轮 10 条整改已落地并**追加于 §十二**。**§四 的 6 例判据表与
> §三/§六 的 verdict 口径以 §十二 为准**（旧文保留为历史）。live 仍未执行。

---

## 一、交付物

| # | 文件 | 性质 | 大小 | MD5 |
|---|---|---|---|---|
| 1 | `probes/cdp_common.py` | **修改**：新增长时限 `Deadline`/`clamp`（默认行为不变）、`percentile`/`distribution`、`pick_phase`/`phase_cross_check`/`timings_derived`、早停 `bounded_poll_until`、共享 `OBSERVE_R9_JS` / `READ_TIMINGS_JS` / 注入 JS | 28511 | `FEE443C93DD39AF06C80D25A019DC7E6` |
| 2 | `probes/intent_timeline.py` | **校正**：两模式相位 + `phase_source` + 面板关闭 `not_applicable` + r9 专属 `anchor_hit` + timing 环读取与 P50/P95 | 25211 | `5F297B42B3CAAA67D15B7B0644E8A18E` |
| 3 | `probes/v2a_calibration.py` | **新建**：V2a 单轮标定 conductor（≤5 min，硬上限 300 s） | 25667 | `DD455656E6D2A4B445C42EFBDBC43384` |
| 4 | `probes/v2b_ghost_cases.py` | **新建**：V2b 6 例 conductor（逐例独立 / `all` 串行 ≤290 s；逐例延迟默认值 800/3000/0/0/0/800） | 60205 | `9BCE05FAFBDF28E4FB687A65F991F47C` |
| 5 | `probes/README.md` | **更新**：新增 §4/§5 + R9-P 修订说明 + 陷阱 ⑨~⑫ | 15622 | `E0BCD99056D8F7534B2C2D2F0995CC16` |
| 6 | `probes/SELFTEST.md` | **更新**：新资产表（保留旧 MD5 引文）+ 新判据红先证表 + 负路径 + 未跑项 | 10794 | `5AA68C03A770DA67F6984AC9BF345915` |
| 7 | `probes/out/_selftest_intent.json` | 红先证证据（7 judges，全 ok） | — | — |
| 8 | `probes/out/_selftest_v2a.json` | 红先证证据（4 judges，全 ok） | — | — |
| 9 | `probes/out/_selftest_v2b.json` | 红先证证据（8 judges，全 ok）+ 6 个 synthetic payload（标注 `live:false`） | — | — |
| 10 | `probes/out/_neg_*` / `out/v2b_*` | 负路径输出样例（全部 `no_dev`，无 product red/green） | — | — |

`delay_injection.py` / `cross_turn_probe.py` **零改动**（`41E1B050…` / `1D1ECE69…`）。

---

## 二、`intent_timeline.py` + `cdp_common.py` 校正

### 2.1 两模式相位取数（同一 payload 交叉验证）

| 面板 | 取数 | `phase_source` |
|---|---|---|
| 关闭 | `[data-r9-entry-phase]`（入口 chip 常驻） | `entry_chip` |
| 打开 | `[data-cluster-panel-root][data-r9-root-phase]` | `panel_root` |
| 打开且两者都读到 | 两者都写进同一 tick，另出 `phase_cross_check`（`compared_ticks` / `mismatch_ticks` / `consistent`） | — |
| 都没有 | 回退可读文本（`准备中` / `接入中`） | `readable_text_fallback` |

**关键事实**：`[data-r9-root-phase]` 也挂在 TriggerShell 上（P-4），**不能**用它判断面板是否打开；
面板存在性只认 `[data-cluster-panel-root]`。这是本轮新增的陷阱 ⑨。

### 2.2 面板关闭 ⇒ 节点 / ghost 判据 `not_applicable`

- tick 记录 `panelOpen`；汇总出 `panel_open_any` / `panel_open_ticks` / `panel_first_open_rel_ms`。
- `applicability`：`ghost_dom` / `real_node` 在面板从未打开时 = `not_applicable`；
  `anchors.ghost.applicability` / `anchors.real_node.applicability` 同步标注。
- `per_delegation_cube_appeared` 在面板从未打开时 = `null`（不再可能是 `false`）。
- 常驻 chip 的 `[data-r9-entry-pending]` 单独记 `entry_pending_timeline` / `entry_pending_max`；
  若它是唯一 ghost 证据，`ghost_ever_seen_basis = entry_pending_chip`，**不冒充 DOM 计数**。

### 2.3 器械自检

- `cdp_connected`；`injection_retrievable`（探针 nonce 回读）；`time_origin_stable`；
- **`anchor_hit` 改为「至少一个 r9 锚点 > 0」**（`r9Hits`）。旧口径保留引文：
  > 旧文：「`status = undecidable` if CDP/page not reachable, injection readback ≠ nonce,
  > **all anchor universe hits = 0**, or `performance.timeOrigin` changed mid-run」
  旧 `universeHits` 含常驻的 legacy trigger，故 r9 全 0 的页面也可能判绿；本轮把
  `anchor_hit` 收紧到 r9 专属锚点（`data-r9-entry-chip` / `-entry-phase` / `-root-phase` /
  `-ghost` / `-intent-key` / `-node-id` / `-pending-intents` / `data-cluster-node`）。
- 每 tick 另记 `phase_source` / `panelOpen` / `r9Hits` / `universeHits`（add-only）。

### 2.4 timing 环（宿主契约，缺失即降级）

- 只读读取 `window.__R9_INTENT_TIMINGS__`（`Array` 判定、`slice(-50)`、字段白名单、数值校验）；
- 输出 `timings`：`ring_present` / `ring_count` / `intent_frames` / `start_frames` /
  `restored_starts` / `items`；
- `intent_to_start_ms` = `startAt - intentAt` 的 P50/P95；`start_to_dom_ms` = `startAt` →
  首个含同 `childKernelSessionId` 节点的 DOM tick（`basis=kernel_attr`，否则落
  `start_to_dom_unpaired_ms` 并标 `basis=unpaired`）；
- 样本 < 2 ⇒ `p50/p95 = null` + `reason = insufficient_samples`；**环缺失 ⇒ 相关判据
  `undecidable`，绝不判绿**。

---

## 三、V2a 标定探针（`v2a_calibration.py`）

### 3.1 触发路径（逐步骤）

1. `find_page()`：仅本实例（默认 CDP **9347** / vite **5187**，`R9_*` 可覆写；**不连 9333**）。
2. 器械自检：r9 锚点命中 > 0、记录 `performance.timeOrigin` / `navType` / `entry_chip_present`。
   命中 0 ⇒ 立即 `undecidable / r9_anchor_zero`（不继续注入）。
3. 打开面板：读 `[data-cluster-panel-root]`；关闭则点 `[data-cluster-tree-trigger]` 并以
   bounded poll（≤4 s）复核；记 `opened_by_probe`。
4. 注入：`textarea` 原生 setter → `input` → `Enter`（keydown+keyup，`keyCode=13`）；
   350 ms 后若输入框未清空则回退点 `.icon-ic_send`；`injection.path ∈ {enter, send_button,
   failed}`。提示词默认：
   「请用 task 工具并行委派 1 个子代理，让它回答 18，然后汇总。」+ 唯一标记 `r9p<10hex>`。
5. 注入回读：DOM 文本含标记 **或** 核侧 `/session` → `/session/{id}/message` 命中标记
   （只读、最多 5 个最近会话、带超时）；两者皆无 ⇒ `injection_retrievable=false` ⇒
   `undecidable`。
6. 采样：50–100 ms（`--interval` 夹在 0.05–0.10），记录 `data-r9-entry-phase` 序列、
   `[data-r9-root-phase]`（面板开）、`[data-r9-ghost]`、`[data-r9-entry-pending]`、
   `[data-cluster-node]`（面板开）、timing 环。
7. 输出：相位转移序列（T0 相对 ms）、`preparing/working/idle` 各自是否出现、ghost 首现 ms、
   真实节点首现 ms、`intent→start` / `start→DOM` P50/P95、四元组自检、
   `reload_or_hmr_detected`、`injection_retrievable`、`samples`（≤150 条，压缩）。

### 3.2 判据与三值

| 字段 | 取值 |
|---|---|
| `product_verdict` | 恒 `not_evaluated` |
| `status` | `observed` / `undecidable` / `no_dev` |
| 触发 `undecidable` | 无 tick、`timeOrigin` 变化、注入不可回读、r9 锚点 0、自检缺项 |

时限：`--deadline` 默认 240 s，**硬上限 300 s**；外层 `wait_for(320 s)`；每个子 poll 独立 deadline。

---

## 四、V2b 六例判据表

> **统一约定**：`verdict` = **器械状态**（`observed` / `undecidable` / `no_dev`）；
> `criteria[].matched` = 观测与期望是否一致（`true/false/null`），**不是产品通过**；
> `criteria[].evaluable` = 该判据本次是否具备可判条件。任一 required 判据不可判 ⇒
> 该例 `undecidable`。**`criteria[].precondition=true` 的判据若 `matched=false`（条件根本
> 未产生，例如治理未真发生、只产生 1 个并发 ghost、start 未早于 reveal），同样判
> `undecidable`**（`verdict_reason = precondition_not_met:<name>`），绝不判产品红或绿。
> 所有例都带 `injected: true` 与注入变量原值恢复记录。

| # | 例 | 注入 / 触发 | 必判判据（required） |
|---|---|---|---|
| 1 | `replacement` | reveal delay **800 ms** + 一条委派提示词 | `intent_observed`、`ghost_visible_before_replacement`、`ghost_cleared_after_start`（ghost=0 且 pending=0）、`real_node_present`（real≥1）、`real_matches_start_child`（节点↔start 帧 `childKernelSessionId`） |
| 2 | `start_before_reveal` | delay **3000 ms** + 一条委派提示词 | `intent_observed`、`start_before_reveal`（start−intent < 3000 ms）、`ghost_never_in_dom`（ghost DOM=0 **且** pending=0） |
| 3 | `timeout` | delay 0 + `GHOST_TIMEOUT_MS=1200` | `timeout_injected`（回读）、`ghost_revealed`、`ghost_gone_after_timeout`、`timeout_attribution`（无 start，或 ghost 消失早于 start ≥200 ms；若由 start 移除 ⇒ 不可判） |
| 4 | `restored` | 依赖自然出现的 `restored=true` start | `restored_start_observed`（环内 `restored=true` 且 `startAt`）、`ghost_cleared_for_restored`（restored start 之后无 ghost 且 pending=0） |
| 5 | `governance` | 治理族提示词（触发治理上交，不产生 intent 帧） | `governance_observed`（gov DOM 锚点或 submission ledger 增量 >0）、`ghost_always_zero`；`no_intent_frames_from_governance` 为**支撑项**（非 required） |
| 6 | `concurrency2` | 一条提示词要求**并行 2 个**子代理 | `two_concurrent_ghosts`（ghost DOM ≥2）、`pending_equals_ghost`（`data-r9-pending-intents` 与 `[data-r9-ghost]` 逐 tick 相等）、`both_replaced_to_zero` |

### 4.1 逐例说明（不可判条件）

1. **replacement**：配对优先看节点 kernel 属性，其次只读 cherry DB
   （`sessions.id → agent_session_id`）；两者都不可用 ⇒ `real_matches_start_child`
   不可判 ⇒ 整例 `undecidable`（不猜）。
2. **start_before_reveal**：无 timing 环 ⇒ `start_before_reveal` 不可判（ghost 未出现本身
   不足以证明「start 先到」，也可能是未触发）。
3. **timeout**：无法人为阻断 start；若 start 在 1200 ms 内到达并移除 ghost，归因不成立 ⇒
   `undecidable`。允许 `--timeout-ms` 覆写；提示词不产生委派时亦不可判。
4. **restored**：正常流程不产生 restored start；本叶不制造 reload（会改 `timeOrigin`）。
   无 restored 帧 ⇒ `undecidable`（这是设计内的三值，不是产品红）。
5. **governance**：治理证据 = `[data-gov-dock]` / `[data-gov-member]` /
   `[data-gov-family-of-member]` **或** `modules/模块3_控制面闸门/data/submission_events.jsonl`
   字节增量；无证据 ⇒ `undecidable`。提示词只要求说明需上交，不要求真的写 `public/`。
6. **concurrency2**：模型串行委派时 ghost max = 1 ⇒ 条件未产生 ⇒ `undecidable`
   （`two_concurrent_ghosts.matched=false` 仍会记录）。`data-r9-pending-intents` 缺失时
   该判据不可判。

### 4.2 注入与恢复

- 注入变量：`__R9_GHOST_REVEAL_DELAY_MS__`（replacement / start_before_reveal / concurrency2）、
  `__R9_GHOST_TIMEOUT_MS__`（timeout 例 = 1200）、`__R9_GHOST_MIN_DWELL_MS__`（`--dwell-ms` 可选）。
  **产品只认正值**（`useClusterIntentBridge.ts` L53-62 的 `positive()`），故 `delay 0` = 不注入，
  使用产品默认 150 ms；`restored` / `governance` 不注入延时。
- 每例结束：原本不存在的变量 `delete`；原本存在且为数值的写回原值；非数值仅记录不覆盖
  （`restored:false` + note）。结果写 `ghost_vars_original` / `ghost_vars_injected` /
  `ghost_vars_restored`。
- 每例先 bounded 等待入口 `idle`（默认 ≤15 s，找到即返回），否则
  `composer_not_idle_before_injection` ⇒ `undecidable`（防跨例污染）。

---

## 五、每案器械自检项（清单）

| 自检项 | 判据 | 失败结果 |
|---|---|---|
| `cdp_connected` | 本实例 CDP 页面可连 | `no_dev` / `undecidable` |
| `anchor_hit` | `r9Hits > 0`（r9 锚点至少一个） | `undecidable` |
| `injection_retrievable` | 注入标记可在 DOM 或核侧检索到 | `undecidable` |
| `time_origin_stable` | 全程 `performance.timeOrigin` 不变 | `undecidable`（`reload_or_hmr_detected=true`） |
| `panel_open` | 面板根存在（ghost/node 观测前提） | 相关 DOM 判据 `evaluable=false` |
| `composer_ready` | 注入前入口为 `idle` | `undecidable` |
| `injected_ok` | `__R9_GHOST_*` 写入回读一致 | 该例 `undecidable` |
| `ring_present` | `__R9_INTENT_TIMINGS__` 为数组 | 环依赖判据不可判 |
| `precondition` | 场景条件确已产生（intent / ghost / start 早于 reveal / 治理真发生 / 两个并发 ghost） | `undecidable`（`precondition_not_met`） |

---

## 六、红先证证据（离线两跑制）

```
python intent_timeline.py --selftest-judge      -> ok:true (7 judges)
python v2a_calibration.py --selftest-judge      -> ok:true (4 judges)
python v2b_ghost_cases.py --selftest-judge      -> ok:true (8 judges)
```

| Probe | 判据名 | GREEN | RED | ok |
|---|---|---|---|---|
| intent_timeline | `classify` | pass | pass | true |
| intent_timeline | `summarize` | pass | pass | true |
| intent_timeline | `panel_closed_not_applicable` | pass | pass | true |
| intent_timeline | `cdp_common.pick_phase` | pass | pass | true |
| intent_timeline | `cdp_common.distribution` | pass | pass | true |
| intent_timeline | `cdp_common.timings_derived` | pass | pass | true |
| intent_timeline | `cdp_common.timings_missing_ring` | pass | pass | true |
| v2a | `phase_transitions` | pass | pass | true |
| v2a | `summarize_dom` | pass | pass | true |
| v2a | `panel_closed_not_applicable` | pass | pass | true |
| v2a | `classify` | pass | pass | true |
| v2b | `replacement_judge` | pass | pass | true |
| v2b | `replacement_pairing` | pass | pass | true |
| v2b | `start_before_reveal_judge` | pass | pass | true |
| v2b | `timeout_judge` | pass | pass | true |
| v2b | `restored_judge` | pass | pass | true |
| v2b | `governance_judge` | pass | pass | true |
| v2b | `concurrency2_judge` | pass | pass | true |
| v2b | `finish_case_guards` | pass | pass | true |

**RED 定义**（逐条实现在代码里，非纸面）：对同一判据做**反事实断言**，期望抛
`AssertionError`；GREEN 为合成正例，期望通过。两者同时成立 ⇒ 判据非恒真。
例如：`replacement_judge` 的 RED = `assert ghost_dom_max == 0`（正例是 1）；
`panel_closed_not_applicable` 的 RED = `assert ghost_dom_applicability == "applicable"`
（面板全关时必须 `not_applicable`）；`timings_missing_ring` 的 RED =
`assert ring_present is True`（环缺失时必须 false）。

证据文件：`out/_selftest_intent.json`、`out/_selftest_v2a.json`、`out/_selftest_v2b.json`。
`_selftest_v2b.json` 另含 6 个 **synthetic payload**（`synthetic_fixture:true` / `live:false`），
只用于展示每例 JSON 形状与 `criteria[].matched/evaluable/basis`，**不是产品证据**。

---

## 七、静态自检与纪律（已执行）

| 项 | 命令 | 结果 |
|---|---|---|
| 语法编译 | `python -m py_compile cdp_common.py intent_timeline.py delay_injection.py cross_turn_probe.py v2a_calibration.py v2b_ghost_cases.py` | `rc=0` |
| 三个 `--selftest-judge` | 见 §六 | 全部 `ok:true` |
| `while True` | `Select-String -Path *.py -Pattern "while True"` | 仅 2 处，均在 `cdp_common.py`（CDP reader / `bounded_poll`），受 `HARD_TICK_CAP` + cancel 约束；**新 conductor 无新增** |
| 无窗 spawn | `Select-String -Path *.py -Pattern "subprocess\.|creationflags|0x08000000"` | 仅 `cdp_common.spawn_py`（`creationflags=CREATE_NO_WINDOW`）；新探针**不 spawn 任何子进程** |
| deadline | 代码审计 + grep | 35 处 `Deadline|HARD_TICK_CAP|remaining()`；V2a 240/300 s，V2b 45/290/300 s |
| 连接关闭 | 代码审计 | CDP `__aexit__` cancel+close；`requests.Session.close()`/`sqlite3.con.close()` 在 `finally` |
| 负路径（未碰 dev） | `R9_CDP_PORT=9399` 跑三个探针 | 全部 `no_dev`，无 `observed`/无 product red/green |
| UTF-8 | `python -c` 读回 | 无 `\ufffd`，中文完整 |
| 端口纪律 | 代码 | 默认 `R9_CDP_PORT=9347`、`vite=5187`；**不连 baseline 9333** |

负路径输出样例：`out/_neg_intent_no_dev_r9p.json`、`out/_neg_v2a_no_dev.json`、
`out/v2b_<case>_<ts>.json`（六例 `no_dev`）、`out/v2b_summary_<ts>.json`。

---

## 八、已知陷阱规避

| 陷阱 | 规避 |
|---|---|
| ⑦ 面板关闭时节点/ghost 恒 0 | 记录 `panelOpen`，关闭时判据 `not_applicable`；ghost 另用常驻 chip `entry_pending` 佐证 |
| ghost 自然窗口 40–200 ms | 一律注入 `__R9_GHOST_REVEAL_DELAY_MS__` 并在输出标 `injected:true` |
| `runtime.generating` 不置 true | 相位只读 chip / panel 根锚点；`generating` 不参与判据 |
| `[data-r9-root-phase]` 常驻于 TriggerShell | 面板存在性只认 `[data-cluster-panel-root]`（陷阱 ⑨） |
| 点击链会 toggle 面板 | 先读状态，仅关闭时点一次，随后 bounded poll 复核 |
| DOM 文本无分隔 | 只用计数与属性相等，不做拼接文本正则 |
| HMR / reload | 每 tick 查 `timeOrigin`，变化即 `undecidable` |
| 高负载时序抖动 | 采样 50–100 ms；P50/P95 只在样本 ≥2 时给出；时序结论均标观察值 |
| 锚点 0 误判产品红 | r9 `anchor_hit` + `evaluable` 双门；0 命中只出 `undecidable` |
| 注入变量污染后续 | 每例 finally 恢复原值（含 delete 不存在者） |

---

## 九、未跑项与三值残余（未执行 / 不可判定）

| 项 | 状态 | 说明 |
|---|---|---|
| V2a live（真实提示词 → 相位序列） | **未执行** | dev-14 未就绪；只完成代码 + 离线判据 |
| V2b 6 例 live | **未执行** | 同上；每例均未产生真实 `verdict` |
| ghost 替换配对（真实节点↔start 帧） | **当前不可判定（依赖 live + DB/属性）** | 无节点 kernel 属性且 cherry DB 不可读时保持不可判 |
| timeout 归因（start vs 超时） | **当前不可判定（设计内）** | 无法阻断 start；由判据区分，不猜 |
| restored 例 | **当前不可判定（设计内）** | 正常流程无 `restored=true` start；不制造 reload |
| concurrency2 的「并行」条件 | **当前不可判定（取决于模型行为）** | 串行委派时条件未产生，记 `matched=false` + 不可判 |
| timing 环 P50/P95 | **未执行（环尚不存在）** | 宿主尚未实现 `__R9_INTENT_TIMINGS__`（grep 0 命中）；探针已按契约实现，缺失即降级 |
| G-T2b（live 前 GN-004 审查） | 未由本叶执行 | 属 G 叶 |

**三值口径**：本叶所有 live 相关结论 = **未执行**；探针在缺环 / 缺 DB / 缺治理证据 /
非 idle 时一律 **当前不可判定**；无任何**已闭合**的产品结论。

---

## 十、dev-14 就绪后 lead 的执行顺序（命令原文）

> 前置：G-T2b 无 P0；dev-14（5187/9347/23347）就绪、bundle 指纹已记、窗口内无 HMR；
> 同一时刻只跑一个 conductor；每次运行 ≤5 min。

```powershell
cd D:\eureka_agent\test_reports\f27\r9\probes

# 0) 离线准入（任何 live 之前）
python -m py_compile cdp_common.py intent_timeline.py delay_injection.py cross_turn_probe.py v2a_calibration.py v2b_ghost_cases.py
python intent_timeline.py --selftest-judge
python v2a_calibration.py --selftest-judge
python v2b_ghost_cases.py --selftest-judge

# 1) V2a 标定（一条真实委派；先标定相位，再跑 V2b）
python v2a_calibration.py --deadline 240 --interval 0.075
#    通过关注：status=observed；phase.values_seen.preparing/working 均为 true；
#    ghost/real 的 applicability 与 panel_open 一致；injection_retrievable=true。

# 2) 相位时间线复核（可选，独立探针）
python intent_timeline.py --deadline 60 --interval 0.05

# 3) V2b 逐例（推荐逐例跑，例间留出上一回合结束时间）
python v2b_ghost_cases.py --case replacement      --delay-ms 800  --case-window 30
python v2b_ghost_cases.py --case start_before_reveal --delay-ms 3000 --case-window 40
python v2b_ghost_cases.py --case timeout          --timeout-ms 1200 --case-window 20
python v2b_ghost_cases.py --case restored         --case-window 30
python v2b_ghost_cases.py --case governance       --case-window 30
python v2b_ghost_cases.py --case concurrency2     --delay-ms 800  --case-window 30

# 4) 串行全跑（仅在例间可保证 idle 时使用；总 deadline 290 s）
#    各例使用自己的默认 reveal delay（800 / 3000 / 0 / 0 / 0 / 800），无需再传 --delay-ms
python v2b_ghost_cases.py --case all --deadline 290 --case-window 25

# 5) 汇总（每例 JSON + summary；product_verdict 恒 not_evaluated）
Get-ChildItem out\v2b_*.json | Sort-Object LastWriteTime | Select-Object Name,Length,LastWriteTime
```

**读取顺序建议**：`v2b_replacement` → `start_before_reveal` → `timeout` → `concurrency2`
→ `restored` → `governance`（前四例不依赖治理/复用路径，先验证基础 ghost 协议）。
**不得**把 `verdict=observed` 当作产品通过；闭合判定归 V-A / GN-004 / 人类。

---

## 十一、三段交接

- **(1) 工程过程**：读 `PLAN.md`（C-4）/ `probes/README.md` / `SELFTEST.md` / 四个既有探针 /
  `live/v2a_phase.py` + `v2a_result.json`（`generating` 恒 false、面板关时节点恒 0 的器械缺陷）/
  `p4/REPORT.md` DOM 锚点表 / `cp_v/CP_V_ERRATA.md` SUP-R9-07 → 核对产品实际锚点（grep）→
  扩展 `cdp_common`（长 deadline、分布、相位选择、共享观察/注入 JS）→ 校正 `intent_timeline`
  （两模式 + 面板适用性 + r9 anchor + timing 环）→ 新建 `v2a_calibration` / `v2b_ghost_cases`
  → 逐判据红先证 → 负路径（9399）→ 更新 README / SELFTEST → 本报告。
- **(2) 交接状态**：**未闭合**（P 叶静态交付完成；V2a/V2b live 未执行；G-T2b、dev-14 就绪、
  宿主 timing 环均未就位）。三值：live = 未执行；环/配对/归因/restored/并发 = 当前不可判定
  （设计内降级）；无任何已闭合项。
- **(3) 最终结果**：6 个探针文件 + 3 份 `--selftest-judge` 全绿证据 + 6 例判据表 + 负路径
  `no_dev` 样例；所有 payload `product_verdict = not_evaluated`；live 结论全部未执行。

---

## 十二、G-T2b 修正批（2026-10-27 追加；GN-004 `ses_e8350b1b0ffeN233wTTf5OmSwE`）

> **口径**：本节是 GN-004 判定后的整改记录。§一~§十一 为**批前原文**（保留）；凡与本批冲突处
> 以本节为准。**live 仍未执行**；dev-14 就绪与否、是否放行 live 均由 main/lead 决定。
> **写面**：仅 `probes/**` + 本报告；未触碰产品/测试/锚点/`public/`/`.trae`；未启停 dev/核/桥；
> 未 build；未发提示词。

### 12.1 逐条处置（问题 → 改动 file:line → 红先证）

| # | GN 问题 | 处置（file:line） | 红先证（GREEN+RED） |
|---|---|---|---|
| 1 | **P0-2 证据作用域跨用例泄漏**（阻断） | `cdp_common.py:635` `make_ring_snapshot`（count + intentKey/childKernel 集合 + t0）、`:659` `scope_ring`（只保留本用例新增；旧的 `intentAt` 在合并条目里清空）、`:722` `timings_derived`（`excluded_stale`/`ring_raw_count`）；`intent_timeline.py:622-624,639,644`（快照→scope→`ring_scope`）；`v2b_ghost_cases.py:944-952,1005,1039`（每例开始快照） | `cdp_common.scope_ring_stale`、`cdp_common.scope_ring_old_intent_new_start`（intent selftest）；`v2b.ring_scope_stale_entries`（陈旧条目不满足本用例 ⇒ 必需判据 matched=false ⇒ `undecidable`，RED 断言其不得为 `observed`） |
| 2 | **P1-1 baseline 时点错位** | `v2a_calibration.py:99,138`（`baseline_basis=pre_injection`）、`:403-407`（注入时刻 T0）、`:465`（ghost/real 均相对注入 T0）；`v2b_ghost_cases.py:208/224/264`、`:945-950`（开面板后、注入前抓 baseline）、`:968-972`（注入 T0） | `v2a.baseline_pre_injection`（预存节点不得算 new）、`v2b.replacement_judge`（`baseline_basis` 断言）；RED：把预存节点当 new 必须失败 |
| 3 | **P1-2 `pending_equals_ghost` 恒真** | `v2b_ghost_cases.py:641-690`：改为比 **entry chip `data-r9-entry-pending`** 与 DOM `[data-r9-ghost]`（仅面板打开、ghost>0 的 tick）；无成对样本 ⇒ 不可判 | `v2b.pending_equals_ghost_mismatch`（构造 1 vs 2 ⇒ matched=false ⇒ `observed_partial`；RED 断言不得 `observed`） |
| 4 | **P1-3 `two_concurrent_ghosts` 被环替代** | `v2b_ghost_cases.py:641-680`：required = **DOM ghost ≥2**；环 intents ≥2 降为 `ring_two_intents`（support，`required=false`） | `v2b.concurrency2_dom_required_ring_support_only`（1 DOM ghost + 2 环 intents ⇒ support=true、required=false ⇒ `undecidable`/非 `observed`；RED 断言不得 `observed`） |
| 5 | **P1-4 `ghost_cleared_after_start` 归因隔离** | `v2b_ghost_cases.py:354-435`：matched 需「final ghost/pending=0 + `timeout` 不在 `removal_seen` + 最后 ghost ≤ startAt+tol」；`dom_series` 采集 `data-r9-ghost-removal`（`:227-278`） | `v2b.replacement_timeout_removal_not_matched`、`v2b.replacement_late_ghost_not_matched`（超时移除 / ghost 活过 start+tol ⇒ matched=false；RED 断言不得 `observed`） |
| 6 | **P1-5 `timeout_attribution`** | `v2b_ghost_cases.py:481-555`：`start_known = ring present`；matched 需「start 可知且窗口内 0 新 start + 存活 ≥ timeout−tol + 无 `cancelled` 证据」；存活优先 `intentAt→last_ghost`，否则 `reveal span + delay` | `v2b.timeout_start_unknown_not_matched`（无环 ⇒ 不可判，不得 matched）、`v2b.timeout_short_survival_not_matched`、`v2b.timeout_cancel_evidence_not_matched`（RED 均断言不得 `observed`） |
| 7 | **P1-6 `verdict` 语义** | `v2b_ghost_cases.py:155-205`：`observed` 仅当**全部 required matched**；否则 `observed_partial` + `criteria_failed`（明确非通过）；instrument/前置条件失败 ⇒ `undecidable` | `v2b.finish_case_guards`（required false ⇒ `observed_partial` 且列出 failed；非可判/自检失败 ⇒ `undecidable`；RED 断言不得 `observed`） |
| 8 | **P1-10 baseline 9333 硬拒** | `cdp_common.py:42-64` `baseline_guard`/`guard_ports`、`:126` `find_page` 强制 guard；`v2a:637` / `v2b:1590` / `prelive_gate:275` `--allow-baseline`；拒绝时 `refused=true` + exit 2；payload 记 `cdp_port` | `cdp_common.baseline_guard`（9333 ⇒ False；allow ⇒ True；RED 断言 9333 不得放行）+ 离线 CLI：四个探针 CDP=9333 全部 `rc=2 / refused=true`，未连页面 |
| 9 | **P1-13 live 门能力** | 新增只读 `prelive_gate.py`：`bundle_fingerprint`:98（JS 资源 path + query shape（`?t=` 归一）+ encoded/decoded + `document.scripts`，sha256）、`classify_gate`:127（timeOrigin 变 / HMR URL / 资源集变 ⇒ `undecidable`） | `prelive_gate.classify_gate`、`diff_resources`、`fingerprint_empty`（RED：timeOrigin 变化必须不得 observed） |
| 10 | **字段名校正** | `cdp_common.py:367` ghost key = `data-r9-intent-key`；`:374` state = `data-state` 优先、`data-cluster-state` 兜底；`:376` node id = `data-r9-session-id` 优先、`data-cluster-node` 兜底；`:433` `nodeAttrProbe` 记录实测属性；`:457` ring 增读 `childSessionId`；配对按其优先（`v2b:297-330`） | `v2b.replacement_judge`（配对 basis=`ring_child_session_id`）；`nodeAttrProbe` 在 payload 留证。**live 未执行 ⇒ 属性名未实测**，探针兼容两种并记录实际命中 |

### 12.2 最终 6 例判据表（required / support 分列）

| 例 | required 判据（全 matched 才 `observed`） | support（不参与 verdict，仅记录） |
|---|---|---|
| `replacement` | `intent_observed`（本用例环或 chip）、`ghost_visible_before_replacement`、`ghost_cleared_after_start`（非 timeout + last ghost ≤ startAt+tol）、`real_node_present`（pre-injection baseline 差）、`real_matches_start_child`（ring `childSessionId` 优先） | — |
| `start_before_reveal` | `intent_observed`、`start_before_reveal`（start−intent < 3000 ms）、`ghost_never_in_dom`（DOM+pending=0 且无 removal 证据） | — |
| `timeout` | `timeout_injected`（回读）、`ghost_revealed`、`ghost_gone_after_timeout`、`timeout_attribution`（start 可知且 0 新 start + 存活 ≥1200−tol + 无 cancel） | — |
| `restored` | `restored_start_observed`（本用例 `restored=true`）、`ghost_cleared_for_restored`（start 之后无 ghost + pending=0 + 非 timeout） | — |
| `governance` | `governance_observed`（gov DOM 或 ledger 增量）、`ghost_always_zero` | `no_new_intent_frames_from_governance`（环 scope 0 新 intent） |
| `concurrency2` | `two_concurrent_ghosts`（**DOM ≥2**）、`pending_equals_ghost`（chip vs DOM）、`both_replaced_to_zero`（≥2 start + final 0 + 非 timeout） | `ring_two_intents`（环 ≥2） |

统一语义：`observed` = 全部 required matched；`observed_partial` = 全部可判但有 required 未 matched（**非通过**，`criteria_failed` 列出）；`undecidable` = 判据不可判/前置条件未产生/器械自检失败；`no_dev` = 无观测。`product_verdict` 恒 `not_evaluated`。

### 12.3 离线自检（本批执行，live 未执行）

| 项 | 命令 | 结果 |
|---|---|---|
| 编译 | `python -m py_compile cdp_common.py intent_timeline.py delay_injection.py cross_turn_probe.py v2a_calibration.py v2b_ghost_cases.py prelive_gate.py` | `rc=0` |
| intent | `python intent_timeline.py --selftest-judge` | **10/10** judges `ok:true`（证据 `out/_selftest_intent_timeline.json`） |
| v2a | `python v2a_calibration.py --selftest-judge` | **5/5** `ok:true`（`out/_selftest_v2a_calibration.json`） |
| v2b | `python v2b_ghost_cases.py --selftest-judge` | **18/18** `ok:true`（`out/_selftest_v2b_ghost_cases.json` + 6 synthetic payload） |
| gate | `python prelive_gate.py --selftest-judge` | **3/3** `ok:true`（`out/_selftest_prelive_gate.json`） |
| delay / cross | 两个既有 selftest | 仍 `ok:true`（未改动） |
| 负路径 | CDP 9399 | 四探针全部 `no_dev`，无 `observed` |
| 9333 硬拒 | `R9_CDP_PORT=9333` + 四探针 | 全部 `refused=true / baseline_port_forbidden`，**exit 2**，未连页面 |
| 静态 | `while True` 仅 `cdp_common:200/249`；无窗 spawn 仅 `cdp_common.spawn_py`；deadline/cap 37 处 | 通过 |

### 12.4 本批文件指纹（替换 §一 旧表；旧值保留在 §一/SELFTEST）

| 文件 | 大小 | MD5 |
|---|---|---|
| `probes/cdp_common.py` | 34755 | `64E1893D786B94AFA3F4C31FA2937D19` |
| `probes/intent_timeline.py` | 29527 | `1B0BA988E64D8F753AA0D3828A6C54C5` |
| `probes/v2a_calibration.py` | 29594 | `A0B1BAB4E7BE3A47FD80FD62EFFA307B` |
| `probes/v2b_ghost_cases.py` | 81714 | `B5B1BDE0859BEB30810044CC4FF46C5F` |
| `probes/prelive_gate.py` | 13340 | `475E2652B24542F9FB4E7A76377BFAFC` |
| `probes/README.md` | 20586 | `C3652B61CED262C81B4EA17494847894` |
| `probes/SELFTEST.md` | 14284 | `40666FEC1B6BBFE4F5D9425B71A18F96` |
| `probes/delay_injection.py` / `cross_turn_probe.py` | 14829 / 16661 | 未改动（`41E1B050…` / `1D1ECE69…`） |

### 12.5 残余与三值（**live 未执行**）

| 项 | 状态 |
|---|---|
| V2a live（相位序列 / 注入 / 环） | **未执行** |
| V2b 6 例 live | **未执行**（GN 阻断未由本叶解除；解除权在 GN-004/人类） |
| prelive gate live（bundle 指纹 / HMR） | **未执行**（能力就绪 + 离线红先证） |
| 节点 `data-r9-session-id` | V 叶待落；未落时探针用 `data-cluster-node`，配对退回 ring `childSessionId`/kernel/DB |
| 节点状态属性名实测 | **未实测（无 live）**；探针 `data-state` 优先 + `data-cluster-state` 兜底，`nodeAttrProbe` 记录 |
| timeout 归因 / restored / 并发条件 | 仍依赖 live 实际条件；不可判时按三值记录，不猜 |
| 观察值 P50/P95 | 环已存在；实际数值待 live。样本 <2 ⇒ `null + insufficient_samples` |

### 12.6 三段交接（本批）

- **(1) 工程过程**：读 GN-004 判定与产品新事实（ring/childSessionId/start-only/ghost key）→ 在 `cdp_common` 增 ring snapshot/scope、baseline guard、字段兼容、`childSessionId` → 校正 intent/v2a/v2b → 新增 prelive gate → 逐判据补 RED/GREEN（新增 11 个 v2b judge、2 个 intent judge、1 个 v2a judge、3 个 gate judge）→ 9333 离线拒连验证 → 更新 README/SELFTEST → 本节。
- **(2) 交接状态**：**P 叶静态整改完成；V2b live 门仍未由本叶放行**。三值：live 全部未执行；属性名/真实时序/治理与并发条件当前不可判定；无已闭合项。
- **(3) 最终结果**：10 条整改全部落地 + 红先证全绿（intent 10 / v2a 5 / v2b 18 / gate 3）+ 9399 负路径 no_dev + 9333 硬拒 exit 2；`product_verdict` 恒 `not_evaluated`。

---

## 十三、G-T2b r2 修正批（P0-3 / P1-14 / P1-15 / P1-16 / P1-19；2026-10-27 追加）

> **范围**：仅 `probes/**` + 本报告。未碰产品/测试/锚点/`public/`/`.trae`；未启停 dev/核/桥；
> 未 build；**live 未执行**（只做离线自检 + 只读端口核对）。§十二 为批前原文，保留。

### 13.1 P0-3（阻断）：证据窗口起点

**问题（原样）**：`v2b` 在 `enable_panel` 之后、`wait_for_idle` 与注入之前取「环快照 + 节点
baseline」；`scope_ring` 的「新 key/新 child」分支不受 t0 约束 ⇒ idle 期间上一回合的
intent/start 落进本用例 scope；节点 baseline 早于 idle ⇒ idle 期间真实节点被当 new；DOM ghost
无注入前 baseline ⇒ 残留 ghost 污染 series。

**修复后的顺序（v2b `run_case`）**：
`probe_start → anchor(core) → enable_panel → wait_for_idle → set ghost vars → pre_tick（节点/ghost
baseline）→ ring_before → inject_probe（注入前一刻 t0）→ ring snapshot(t0=注入时刻) →
pre_injection_clean 断言（残留 ⇒ `undecidable`，不注入）→ inject → 立即采样 → 窗口后 echo/kernel
回读 → ring_after scope → series(排除注入前 ghost key) → judge`。

| 环节 | file:line |
|---|---|
| idle 等待在快照之前 | `v2b_ghost_cases.py:977` |
| 注入前 baseline（节点 + ghost keys + pending） | `v2b:992-1010`（`pre_tick`、`inject_probe`、`snapshot = C.make_ring_snapshot(ring_before, inject_date)`） |
| 残留 ghost/pending/面板未开 ⇒ undecidable、不注入 | `v2b:1014-1028` + `pre_injection_clean` `v2b:208-217` |
| 注入 → 立即采样 | `v2b:1031,1048` |
| 回读移到采样窗口之后（P1-19） | `v2b:1056-1061` |
| series 排除注入前 ghost key | `v2b:220-282`（`exclude_ghost_keys`、`pending_contaminated`）+ 调用 `v2b:1069` |
| 环快照 t0 = 注入时刻 | `v2b:1001`（`inject_date`） |

**红先证（P0-3 专项）**：
| 判据 | GREEN | RED |
|---|---|---|
| `v2b.stray_start_after_idle_not_scoped`（上一例残留 start + 本用例无新帧 ⇒ 不得 `observed`） | 陈旧 start 被 scope 排除，`start_frames=0`，verdict `undecidable` | 若把 stale start 计入 ⇒ 断言 `observed` 抛错 |
| `v2b.stray_ghost_excluded_from_series`（残留 ghost 不计入 series / 不充当已出现） | 排除后 `ghost_dom_max=0`、`pending_max=0`、`ghost_visible.matched=false` | 若不排除 ⇒ `matched=true` 抛错 |
| `v2b.idle_node_not_new`（idle 期间新建节点不得算 new） | baseline 含 n1 ⇒ `new_real_ids=[]`、`real_first_ms=null` | 若算 new ⇒ 断言 `["n1"]` 抛错 |
| `v2b.pre_injection_clean`（注入前 ghost 残留 ⇒ undecidable） | ghost/pending/面板关闭三种残留均 `(False, reason)` | 残留判 `True` 抛错 |
| 既有 `ring_scope_stale_entries` / `scope_ring_stale` | 陈旧条目被排除 | 计入即失败 |

### 13.2 P1-14 / P1-15 / P1-16 / P1-19

| # | 处置 | file:line | 红先证 |
|---|---|---|---|
| **P1-14** anchor 硬门 | 新增 `r9CoreHits`（`data-r9-entry-chip` / `-entry-phase` / `-root-phase` 至少 1）；`anchor_hit` 与 `finish_case` 只看 core；`[data-cluster-node]` 单独不得通过 | `cdp_common.py:398-400,442`；`intent_timeline.py` classify（`r9CoreHits` 优先）；`v2b:finish_case`（`r9CoreHits` 优先）、`v2b:960-966`；`v2a` 首 tick | `intent_timeline.anchor_core_only_undecidable`、`v2b.anchor_core_only_undecidable`（cluster-only ⇒ `undecidable`；RED 断言其不得 `observed`） |
| **P1-15** V2a idle + composer_ready | V2a 注入前 bounded idle 等待；`composer_ready` 进 `classify`（False ⇒ undecidable）；baseline/快照移到 idle 后、注入前 | `v2a:283-292,422-438,451-467`；`classify` `v2a:153+` | `v2a.composer_ready_gate`、`v2a.pre_injection_clean`（RED：非 idle/残留不得 `observed`） |
| **P1-16** pending 判据降级 | `pending_equals_ghost` 改 `required=false`（support）；DOM 无锚点而 chip 有已揭示 ghost ⇒ `evaluable=false / matched=null`（not_applicable）；mismatch 仍记录 matched=false | `v2b:judge_concurrency2`（`required=False`、evaluable 需 `ghost_dom_max>0`） | `v2b.pending_equals_ghost_mismatch_support`、`v2b.pending_no_dom_anchor_not_applicable`（RED：mismatch 判 true / 无锚点判 evaluable） |
| **P1-19** 回读后置 | echo + kernel nonce 从采样前移到采样窗口之后；`injection_retrievable` 仍为必需自检，`readback_after_sampling=true` | `v2b:1050-1063`；`v2a:495-512` | 既有 `injection_retrievable` 自检 + selftest（判据未改；顺序为代码审计项） |

**P2（gate）**：`prelive_gate` payload 显式 `hmr_history_not_self_proving: true`（`?t=` 归一化
掩盖历史 HMR；要求调用方先做受控 reload）；`classify_gate`/`diff_resources`/`fingerprint_empty`
三判据不变。`prelive_gate.py:44,127+`。

### 13.3 离线验证（本批）

| 项 | 结果 |
|---|---|
| `py_compile`（7 文件） | `rc=0` |
| `intent_timeline --selftest-judge` | **11/11** `ok:true`（新增 `anchor_core_only_undecidable`） |
| `v2a_calibration --selftest-judge` | **7/7** `ok:true`（新增 `composer_ready_gate`、`pre_injection_clean`） |
| `v2b_ghost_cases --selftest-judge` | **24/24** `ok:true`（新增 6 个 P0-3/P1-14/P1-16 judge） |
| `prelive_gate --selftest-judge` | **3/3** `ok:true` |
| 9333 硬拒 | 四探针全部 `refused=true / baseline_port_forbidden`，`rc=2` |
| 9399 负路径 | 四探针全部 `no_dev`（`out/_neg_*_r3.json`） |
| `while True` | 仍仅 `cdp_common.py:200/249`（无新增） |
| 无窗 spawn | 仍仅 `cdp_common.spawn_py`（`creationflags=0x08000000`） |

**judges 计数只增不减**：intent 10→11、v2a 5→7、v2b 18→24、gate 3→3。

### 13.4 本批文件指纹（替换 §12.4；更早值保留在 §12/SELFTEST）

| 文件 | 大小 | MD5 |
|---|---|---|
| `probes/cdp_common.py` | 34954 | `805B12CFA55117F03EA3B996812C6706` |
| `probes/intent_timeline.py` | 30630 | `30EAEFC3DE517164393542FB38407831` |
| `probes/v2a_calibration.py` | 34397 | `D7D7F7CF6C32436A383EBF59057A491F` |
| `probes/v2b_ghost_cases.py` | 91471 | `5A2A8F685F39D25EF58C977BFF374963` |
| `probes/prelive_gate.py` | 13916 | `2B4225EB24C02DD132A4923083FF8AA7` |
| `probes/delay_injection.py` / `cross_turn_probe.py` | 14829 / 16661 | 未改动（`41E1B050…` / `1D1ECE69…`） |

### 13.5 残余（三值；live 未执行）

| 项 | 状态 |
|---|---|
| V2a / V2b / gate live | **未执行** |
| P0-3 真实效果（idle 期间上一回合落地） | 代码顺序 + 离线反事实已证；**真实时序未执行** |
| 节点 `data-r9-session-id` / `data-state` 实测 | **未实测（无 live）**；探针兼容并记录 `nodeAttrProbe` |
| pending chip vs DOM（P1-16） | support；无 DOM 锚点 ⇒ **当前不可判定（not_applicable）**，不判假 |
| 隐藏期 ghost（设计内不可见） | 注入前 DOM 只能看到已揭示 ghost；若上一回合留下 hidden ghost，探针无法在注入前发现（由 idle + ring scope + 本回合 intentKey 去重缓解），**live 需确认** |
| HMR 历史 | `hmr_history_not_self_proving=true`；历史 HMR 无法自证，需受控 reload |
| timeout/restored/并发条件 | 依赖 live 实际条件；不可判时按三值记录 |

### 13.6 自评与仍需 GN-004 复核

- **P0-3**：从代码与离线反事实看**已消除**（窗口起点 = 注入时刻；残留 ghost 直接 undecidable；
  series 排除注入前 key；P1-19 回读后置）。
- **V2a**：可在 dev-14 就绪 + G-T2b 条件满足时跑（P1-15/P0-3 同步已落地）。
- **V2b**：本叶**不自行放行、不宣称闭合**。建议 GN-004 r3 复核三点：① `pre_injection_clean`
  的 undecidable 口径是否接受；② `pending_equals_ghost` 降为 support/not_applicable 是否接受；
  ③ `hmr_history_not_self_proving` 的受控 reload 前置是否接受。三者通过后，再由 lead 按
  `prelive_gate → V2a → V2b 逐例` 执行。

**本叶未执行任何 live；所有 `product_verdict = not_evaluated`。**


