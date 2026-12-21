# MDLT · 治理入口（governance_submit advisory.bind_agent）三族收纳 — dev-58

> 结论一句话：**接纳进来的治理子族 parent 全部 == 当前主会话根（无 `parent_not_current_root`）；
> 但三族无法在一轮内全部拉起 —— §5.3 并发预算（`maxParallelPerBatch=2` 干净批 / `maxParallelGlobal=3`）
> 把第 3 个（Homura）以 `<budget-rejected>` fail-loud 拒绝，故左栏无法集齐三族。四值 = FAIL（环不齐），
> 归因 = 并发预算，**不是** parent 归属缺陷。**

## 0. G0 / MDLT 前置

- G0-zero-mask-meta-discipline-ritual：已显式召回（主线程角色），每个节点继续召回。
- `craft_read_1` / `craft_read_2`（本会话两次阅读，落盘见 `mdlt_run.json.craft_reads`）：
  - `10_机器活测与对账手册.md` L1580-1620 (B-85~B-89) / L1641-1750 (B-90~B-94) / L1887-1966 (B-101~B-108)（读两遍）。
  - `AGENTS.md` §4.13（MDLT v2 / F40 / v46 时间墙 / 四值）+ §4.16（读两遍）。

## 1. 环境（dev-58）

- CDP 9391 / vite 5231 / api 23391 / kernel 4096；preflight 全 PASS（三源相等、agent API 200、
  `deepseek:deepseek-v4-flash` 非空、madokaEnabled=true、route `#/agents`、textarea/send OK、
  free 12.2GB、harness RSS 43MB）。
- 注入：真实 UI「添加会话」→ 原生 setter + input + Enter；readback=true。
- 唯一入口：`test_reports/_harness/test_entry_adapter.py`（case 120s / whole 120s / step 30s / stall 30s）。

## 2. 注入内容（本轮实际）

`GOV-MDLT-225615 只做观测，不写文件。请连续调用 governance_submit 三次，submission_type 都为 advisory，
bind_agent 分别为 GN-004、Geass、Homura，skip_human_review=true。每次 target 用 GOV-MDLT-225615-<族>，
what/why 只写一行观测，excluded_alternatives 写 ["无"]。三次都提交后只回复 done。`

核侧确认：父会话 `ses_e1b241d79ffefQraI0nF4PrEN2` 内 `governance_submit` 工具被调用 **3 次**
（GN-004 / Geass / Homura，均 `status=completed`）。

## 3. 三层观测（本轮 root）

- 新 root 核：`ses_e1b241d79ffefQraI0nF4PrEN2`
- 新 root cherry：`session_1794840975372_wajbchpe2`（root 来源 = children_parent_consensus）
- 三族 child（本地 agents.db）：
  | 族 | gateway 结果 | 核 child | 本地 child | `parent_session_id` | == 新 root? | governanceType |
  |---|---|---|---|---|---|---|
  | GN-004 | dispatch OK | `ses_e1b240ce3ffeyUA9w49I5Uvjj8` | `session_1794840982350_46msps79j` | `session_1794840975372_wajbchpe2` | ✅ | GN-004 |
  | Geass | **budget-rejected** | — | — | — | — | — |
  | Homura | **budget-rejected** | — | — | — | — | — |
- 左栏 DOM（`[data-delegation-family]`）：`["gn004"]`；`data-delegation-key=session_1794840982350_46msps79j`，
  `data-delegation-role=reviewer`，badge `GN-004`。

## 4. 四值判定

- **verdict = FAIL**（`ring_missing: geass, homura`）——器械自检成立（cdp/inject readback/kernel needle/DOM 命中）；
  三族未集齐 ⇒ 不满足 PASS；也**不是** `parent_not_current_root`（已接纳者 parent 全对）。
- `parent_not_current_root = false`。
- 红先证：注入前三族断言 = False（空委派），red 期望 `AssertionError` 已触发（有区分力）；
  注入后因预算仅到 GN-004，三族断言仍 False —— 这是 FAIL 的结果，不是 oracle 缺陷。
- elapsed 33.6s；**未超墙**（overrun=false）。

## 5. 关键：D-T3 污染说明 + 跨轮独立取证

本轮（225614）的全局并发池被**我前几次探索跑残留的 2 个仍 `execution_started` 的 GN-004 advisory**
占用，导致 `active=3 >= maxParallelGlobal=3`，Geass/Homura 均被拒。这是**测试夹具污染（D-T3）**，
非纯产品红。**干净批的确定性约束来自第 1 次跑（新会话、无批内残留）**：
- 第 1 次（干净批）：GN-004 + Geass 成功接纳、parent 均为当轮 root；**Homura 被 `maxParallelPerBatch=2` 拒绝**。
- 代码默认：`DEFAULT_LIMITS = {maxParallelPerBatch:2, maxParallelGlobal:3}`（`u0_subagent_batch.py`）。

跨轮 parent 归属（独立 DB 复核，详见 `independent_verification.md`）：
**凡成功接纳的治理子族，其本地 `parent_session_id` 均 == 该轮新建主会话根；零例 `parent_not_current_root`。**

## 6. 闸门包（不自行修）

- 根因：治理入口并发派发受 §5.3 预算约束，**单批上限 2、全局 3**；第 3 个三族派发被 `<budget-rejected>` fail-loud，
  不产生子会话 ⇒ 左栏天然无法集齐三族。
- 可选修法（供人类裁决，非本测试执行）：
  1. 为治理入口三族派发提供 ≥3 的批/全局额度（或专用额度），保持 fail-loud 语义；
  2. 治理派发改「串行 + 等待上一个结算再派下一个」，避免同批撞额；
  3. 明确「三族不同批」为设计预期，并在 UI/文档告知「同轮最多 2 个治理子族」。
- 另需注意：advisory GN-004 长时间停留 `execution_started`（未结算）会占用全局槽位，可能造成预算泄漏/饥饿。

## 7. 证据路径

`D:\eureka_agent\test_reports\session_paging_fix\mdlt_gov_entry\20261116_225614\gov_entry\`
（含 `result.json / time_wall.json / preflight.json / preflight_mdlt.json / cmd.json / stdout.log /
stderr.log / progress.txt / resources.json / orphans.json / selfcheck.json / red_first.json /
script_result.json / mdlt_run.json / independent_verification.md`）。
