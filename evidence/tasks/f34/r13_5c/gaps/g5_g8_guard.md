# R13.5c · G5 / G8 / guard — 可观测面与边界

> 纪律：无观测 ⇒ 写缺口，**不得写 0 / 绿**；F40 case PASS 是执行状态，**不是器械自检**。

## 1. guard 面（probe judge）—— 结构性不可用，非器械故障

| 事实 | 证据 |
|---|---|
| probe judge 的 guard 定义 = `t_record is not None`（terminal record） | `harness/probe_r13_5b.py:652` |
| prokaryon truth DB 表 = `event_sequence, event, aep_lease, outbox`；`db_has_part_table=false` | `timeline.json` → `kernel_face` |
| `record_src = no_terminal_record_table:prokaryon_truth_db` | `timeline.json` → `record_src` |
| 本批 `t_record = null`（21/21）⇒ judge `UNDECIDABLE(guard_face_not_established)` 21/21 | `timeline.json` → `judge` |

**判定**：`guard = UNDECIDABLE(face_not_applicable_on_prokaryon)`（**边界**）。
**器械自检的合法面**：`kernel=true`、`ui=true`、`clock=true`、`identity=true`（21/21）；这四项才是本批器械健康证据。
**禁止**：把「21/21 F40 执行 PASS」写成「21/21 器械自检 PASS」；把 guard 的 false 写成「产品红」或「产品绿」。

**最小补观测（设计就绪）**：定义 prokaryon-native guard = truth terminal event（`t_kernel` 存在、`source=truth.event.session.terminal`、reason ∈ 冻结词表），或补 terminal_record 投影；红先证：移除 terminal event ⇒ guard false（RED），存在 ⇒ true（GREEN）。未落地前保持 UNDECIDABLE。

## 2. G5 —— 桥 `/api/session/status` 端点

| 子断言 | 判定 | 依据 |
|---|---|---|
| 桥端点（原表述） | `UNDECIDABLE(零观测)` | 唯一观测打的是**核** `GET /session/status`（`p10_child_check.py:234`）；桥端点带 500 ms 读合并 TTL（`u0_capacity_params.py:149`）未被直接观 |
| 核端点 | `UNDECIDABLE(矛盾观测)` | P10 smoke n=1 false；R13.5b n=21 `busy_pre` true |
| G5 作为「A_main 不可测」的成因 | **FAIL（不成立）** | R13.5b 21/21 `A_main` 可观测、`child_cherry` 非空 |

**最小补观测**：独立实例 + prokaryon；child busy / 终态后 +0 s / +2 s 三点各连续 3 次、间隔 600 ms（> 500 ms TTL）；同时打桥与核端点，记录 `child ∈ ids` 与 `len(ids)`、桥 `readCoalesceCacheHits`。判据：三时点两端都在 ⇒ 成立；任一端任一已定义时点缺失且另一端在场 ⇒ `FAIL(分叉)`；不可采 ⇒ `BLOCKED`。红先证：伪造 sid 必须被断言为「在集合内」并抛 `AssertionError`（RED），真实 child 在集合内（GREEN）。

## 3. G8 —— truth → synth replay 的 start+finish

| 子断言 | 判定 | 依据 |
|---|---|---|
| truth 侧 start + finish(terminal) 存在 | **PASS（有观测）** | `t_kernel` 非空 + `kernel_src.source="truth.event.session.terminal"` + `reason="interrupted"` + `tree_wait.nonce_sessions`（timeline.json；**注意**：`child_created_in_truth`/`child_terminal_present` 并非本批字段，勿引） |
| synth replay 能重建 start+finish | `UNDECIDABLE` | 探针无 replay/synth 代码；timeline 无 replay 字段；无 synthesizer 入口调用/产物/判据 |
| 「G8=false」可复算 | `UNDECIDABLE` | 仅人工结论文字，无样本/命令 |

**最小补观测**：冻结 finish 词表（`terminal.reason` 中哪些算 finish）；取真实 child 的 truth `event` 序列；离线喂给**同一个** synthesizer（桥 `_map_v1_event` / cherry 合成器，不另写旁路）；断言 start/finish 均存在、parentID 一致、finish ∈ 词表。红先证：从序列移除 terminal 行 ⇒ 断言缺失（RED），完整序列 ⇒ 通过（GREEN）；反恒真：finish 不得只判 `is not None`。

## 4. 汇总

| 项 | 判定 |
|---|---|
| guard 面 | `UNDECIDABLE(face_not_applicable_on_prokaryon)`；合法自检面 kernel/ui/clock/identity = 4/4 true |
| G5 桥端点 | `UNDECIDABLE(零观测)` |
| G5 核端点 | `UNDECIDABLE(矛盾观测)` |
| G5 作为 A_main 成因 | `FAIL（不成立）` |
| G8 truth start+finish | `PASS` |
| G8 synth replay | `UNDECIDABLE` |
| 「G8=false」 | `UNDECIDABLE` |
