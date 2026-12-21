# R13.5b · G5 / G8 可执行缺口（有观测给证据，无观测写缺口）

> 纪律：**不得把「无观测」写成 0 / 绿**。以下逐项给出「已观测到什么（含端点身份）」「缺什么」「最小补观测步骤」。
> 定义来源：`test_reports/f34/r13_5/analysis/causal_ledger.md:222-225`、`.../decision.md:214`、`.../report.md:95`、`.../task_bash/p12/REPORT.md:49`。

---

## G5 —— 「bridge `/api/session/status` 含 child」

### G5-1 已观测到什么（含**端点身份更正**）

| 观测 | 端点（实际） | 结果 | 证据 |
|---|---|---|---|
| P10 smoke（prokaryon B-new 栈，n=1） | **核** `GET {kernel}/session/status`（**不是桥端点**） | `router_status_code=200`、`router_status_n=1`、`child_in_router_status=false`、`child_in_cherry_sessions=null`、`f34_a_main_observable=false` | `r13_5/f40/p10_b_new_p10_smoke_check/smoke_child_check.json:44-47` |
| 同 smoke 的 child 事实 | truth DB | `child_found_by_nonce=true`、`child_created_in_truth=true`、`nonce_in_child_text=true`、`child_terminal_present=true`（reason=`interrupted`） | 同文件 `checks` 段 |
| 探针实参 | — | `probe_sample_status=TIMEOUT`、`probe_sample_reason=sample_wall_48.1s`、`probe_child_cherry=null` | 同文件 `measurement_face` 邻域 |
| 释义文本 | — | 「`GET /session/status` 只有 **1** 条…`child_in_router_status=false`；`child_in_cherry_sessions=null`（`agents.db` 0 行）⇒ F34 `A_main` 不可测」 | `r13_5/harness/p10/README.md:40` |
| 端点代码 | — | `p10_child_check.py:234` 用 `a.kernel + "/session/status"` | 同文件 |

**更正**：G5 的原始表述为「bridge `/api/session/status`」，但**唯一观测打的是核端点**。
桥端点（`u0_http_bridge.py:3410-3428`，且带 **500ms** 读合并 TTL：`u0_capacity_params.py:149`）
**从未被直接观测过**。⇒ 按原表述，G5 **无观测**。

### G5-2 反向观测（与 G5 冲突）

R13.5b 正式 21 例（prokaryon B-new，`child_cherry` 均存在）在 **confirm 前**取核 `GET /session/status`：

| 观测 | 结果 | 证据 |
|---|---|---|
| child 是否在核 status 映射中为 busy | **21/21 命中**（另 1 smoke 例亦命中） | `out/p10_b_new_r135b_*/timeline.json` → `samples[0].busy_pre`；复算 `analysis/marks_recompute.json`（`busy_child_in_status: 21/21`） |
| 采集点 | `st_pre = L.kernel_map_status()`（无参 = 全表），随后 `busy_pre = [child] ∩ busy` | `harness/probe_r13_5b.py:1403-1406`；`kernel_map_status` 实现 `f34/r11/harness/f02deep_common_r11.py:379`（prokaryon 分支：`GET /session/status`） |
| 两例 `child_cherry` | 均非空（如 `session_1794589163079_6fmsbabu8`） | `timeline.json` `child_cherry` |

⇒ 同一后端、不同**时序**（P10 smoke 在 `probe TIMEOUT` 之后采样；R13.5b 在 child busy 且 confirm 之前采样）
得到相反结论 ⇒ **不是稳定缺陷，是时点/注册面敏感**。

### G5-3 判定

| 子断言 | 判定 | 理由 |
|---|---|---|
| 「桥 `/api/session/status` 不含 child」 | **UNDECIDABLE** | 桥端点**零观测**（观测打的是核端点）；且桥有 500ms 读合并，需绕/等 TTL |
| 「核 `/session/status` 不含 child」 | **UNDECIDABLE（矛盾观测）** | P10 smoke n=1 为 false（且 `router_status_n=1`）；R13.5b n=21 为 true（busy_pre） |
| 把 G5 当作 F34 `A_main` 不可测的成因 | **FAIL（不成立/未证）** | R13.5b 21/21 有 `child_cherry` 且 `A_main` 全部可观测（`r13_metrics.A_main` 非 null） |

### G5-4 最小补观测步骤（可执行）

1. **前置**：独立实例（非共享核/桥），`kernel_backend=prokaryon`；记录 `healthz.kernel_timing.backend` 与 `/healthz` role。
2. **触发**：经 cherry task 拉起一个长任务 child（≥60s），拿到 `child_kernel`（`ses_*`）与 `child_cherry`。
3. **采样（每点连续 3 次，间隔 600ms > 桥 TTL 500ms）**，三个时点：①child busy ②child 终态后 +0s ③+2s：
   - 桥 `GET {bridge}/api/session/status` → `bridge_ids` / `bridge_n`
   - 核 `GET {kernel}/session/status` → `kernel_ids` / `kernel_n`
   - 记录两端的 `child ∈ ids`、`len(ids)`，以及桥 `/healthz.bridgeCounters.readCoalesceCacheHits`（桥缓存命中会解释陈旧）
4. **判据（窗口化）**：三个时点各 `child ∈ bridge_ids` **且** `child ∈ kernel_ids` ⇒ G5 成立；
   任一端点在**任一**已定义时点缺失且另一端点在场 ⇒ 分叉，落 `FAIL(分叉:端点在…时点缺失)`；采样不可得 ⇒ `BLOCKED`。
5. **红先证（两跑制）**：伪造 sid（`ses_0000…`）查询 ⇒ 断言「伪造 sid 必须在集合内」必须抛 `AssertionError`（RED）；
   真实 `child` 必须在集合内（GREEN）。二者同时成立才证明判据有区分力。
6. **器械自检**：两次端点 HTTP 200、`len(kernel_ids) >= 2`（根 + child）、桥 `bridgeCounters` 可读。

---

## G8 —— 「truth 事件 → synth replay 的 start+finish」

### G8-1 已观测到什么

| 观测 | 结果 | 证据 |
|---|---|---|
| 定性记录 | 「**G8**：truth 事件上 synth replay 的 start+finish = false（terminal=`interrupted`）」 | `r13_5/analysis/causal_ledger.md:225` |
| 定性记录（P12） | 「`G8_synth_declared_live_only`：G8 仍只由 live 回放覆盖（P11 23 单测 + 绿回放），本离线测试不重复证明」 | `r13_5/task_bash/p12/REPORT.md:49` |
| 汇总 | G5/G8 记 `UNDECIDABLE` | `r13_5/report.md:95`、`r13_5/decision.md:214` |
| 探针代码 | **r13_5 / r13_5b 的探针均无 replay / synth 相关代码**（`replay|synth` 于 `harness/probe_*.py` 零命中） | 本次复算 |
| timeline 字段 | 21 例 `timeline.json` 无任何 `replay`/`synth` 字段 | 同上 |

⇒ G8 **在 R13.5/13.5b 的机器证据里没有对应观测量**；`causal_ledger.md:225` 的 `false` 是**人工/旁证**结论
（依据 terminal=`interrupted`），不是探针判读。按纪律，**不得记 0，也不得记绿**。

### G8-2 判定

| 子断言 | 判定 | 理由 |
|---|---|---|
| truth 侧存在 start 事件与 finish(=terminal) 事件 | **PASS（有观测）** | `child_created_in_truth=true` + `child_terminal_present=true`（reason=`interrupted`）：`smoke_child_check.json:checks` |
| truth → **synth replay** 能重建 start+finish 对 | **UNDECIDABLE** | 无 synthesizer 入口调用、无 replay 产物、无判据代码 |
| 「G8=false」是否可复算 | **UNDECIDABLE** | 只有结论文字，无样本/无命令 |

### G8-3 最小补观测步骤（可执行）

1. **定义 synthesizer 入口**（唯一真相）：`prokaryon` truth `session.created` / `session.terminal`
   → 桥合成条件（`session.created.info.parentID` + title 签名 `(@<agent> subagent)`，见 `r13_5/harness/p10/README.md:41`）
   → cherry `handleSubagentStart` 写 `agents.db`（`causal_ledger.md:146`「synthesizer」行）。**补观测前先冻结「finish」词表**
   （`terminal.reason ∈ {completed, interrupted, failed, …}` 中哪些算 finish）。
2. **取一条真实 child 的 truth 事件序列**（只读 sqlite：`SELECT * FROM event WHERE aggregate_id=? ORDER BY seq`）。
3. **离线 replay**：把该序列喂给**同一个** synthesizer（桥 `_map_v1_event` / cherry 合成器；不另写旁路实现），
   产出 `synth_start` 与 `synth_finish` 两个帧；断言：两者都存在、`parentID` 一致、`finish.state ∈ 词表`。
4. **判据**：`start 存在 ∧ finish 存在 ∧ finish 可被 cherry 消费` ⇒ G8 成立；
   只有 start 无 finish（或 finish 词表外）⇒ `FAIL(缺 finish)`；synthesizer 不可调用 ⇒ `BLOCKED`。
5. **红先证（两跑制）**：把 terminal 行从序列中移除 ⇒ 断言「start+finish 齐全」必须抛 `AssertionError`（RED）；
   完整序列 ⇒ 通过（GREEN）。另加反恒真检查：`finish` 断言不得只判 `is not None`（须判 `state ∈ 词表`）。
6. **器械自检**：`event` 表存在、`seq` 单调、源 session == 目标 child、replay 输入条数 > 0（防空序列假绿）。
7. **不得**用「terminal=`interrupted`」直接推 `G8=false`：那是**词表判定**，须显式化并红先证。

---

## 汇总

| 项 | 判定 |
|---|---|
| G5（桥端点，按原表述） | **UNDECIDABLE**（零观测；观测误打在核端点） |
| G5（核端点） | **UNDECIDABLE**（矛盾观测：P10 n=1 false / R13.5b n=21 true） |
| G5 作为「F34 A_main 不可测」的成因 | **FAIL（不成立）**：R13.5b `A_main` 21/21 可观测 |
| G8（truth start+finish） | **PASS**（有观测） |
| G8（synth replay 重建） | **UNDECIDABLE**（无入口调用/无产物/无判据） |
| 「G8=false」 | **UNDECIDABLE**（无样本可复算） |
| r13_5b 侧 G5 smoke 重观测试图 | **BLOCKED**（`f40/p10_b_new_r135b_smoke_check/01_p10_child_check.py/result.json`：`status=BLOCKED`,`reason=script_not_found`,`wall_trigger=preflight`） |
