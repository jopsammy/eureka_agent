# WINDOW_SEMANTICS — CUI 诊断窗状态机（形式化规格 · W13-A）

> 本文是**规格**（A1），先于实现。实现 = `modules/模块14_崔判官系统/cui/producer.py`；属性测试 = `modules/模块14_崔判官系统/tests/test_f38b_window_semantics.py`。
> 目标：把"每个 turn 边界恰好推进 1 个 window_index"钉成不变量，杜绝 `{1,3,5}` 跳号（边界双重推进）。

## 1. 状态

| 状态 | 含义 |
|---|---|
| `IDLE` | 无打开窗口（上一边界之后、下一 turn 尚未有 activity） |
| `TURN_OPEN(activity=none)` | 本 turn 已开（收到边界前的帧）但尚无 tool activity |
| `TURN_OPEN(activity=tool)` | 本 turn 有 tool activity，但无成功写（读-only / 全拒绝） |
| `TURN_OPEN(activity=write)` | 本 turn 至少有 1 次成功写（可产 checkpoint） |
| `TURN_CLOSING` | 收到 `turn_boundary`，正在推进 `window_index` 并复位 |

## 2. 输入事件（真实帧词汇）

| 抽象事件 | 真实帧（producer `normalize_event`） |
|---|---|
| `tool_call` | `tool.call`（`tool_call_id` 非空，`status=pending`）；opencode `part.type=tool` + `status∈{pending,running}` |
| `write_ok` | `tool.result`（同 `tool_call_id`，`ok=true`/无 error → `status=completed`，`name∈{write,edit}`） |
| `write_rejected` | `tool.result`（`status=error`，`ok=false`/`error_code`） |
| `step_publish` | 内部 `_maybe_step_emit → _finalize(trigger_kind="step")` |
| `turn_boundary(idle)` | `session.idle`，或 `session.status{status|state∈{idle,terminal}}` |
| `turn_boundary(terminal)` | `session.terminal`（prokaryon 每回合终态） |

## 3. 转移规则

```
IDLE/TURN_OPEN --tool_call(新 call_id)--> TURN_OPEN(activity=tool 或 write)
TURN_OPEN(activity=tool) --write_ok(同 call_id)--> TURN_OPEN(activity=write)
任意 --write_rejected--> TURN_OPEN(activity=tool)（不回退已推进）
任意 --step_publish--> 同状态，window_index 不变（I3）
TURN_OPEN(*) --turn_boundary--> TURN_CLOSING --(advance 恰 1)--> IDLE
IDLE --turn_boundary(无 activity)--> IDLE（不推进）
```

**单点推进**：`window_index` 的 `+1` 只发生在 `TURN_CLOSING`（`_finalize` 的 `not is_step` 分支且 `turn_had_activity` 为真），别处一律不动。

## 4. 不变量（I1–I6）

- **I1 单调不减**：`window_index` 全程单调不减。
- **I2 每边界恰 1**：每个 `turn_boundary` 对一个"有 activity 的 turn"**恰好推进 1**（不跳、不重复）；无 activity 的边界不推进。
- **I3 step 不推进**：`step_publish` **永不推进** `window_index`。
- **I4 读-only 推进**：有 tool、无成功写的 turn **仍推进** 1 窗，且该窗 `checkpoints=0`（A=0，不借邻窗）。
- **I5 重复边界去重**：同一边界事件重复到达（idle 抖动 / 游离活动交错）**只推进一次**。
- **I6 A=0 不借邻窗**：灾点落在无检查点窗时 `coverage A=0`；不得用邻窗 checkpoint 冒充。

## 5. 边界去重键（关键）

**实测键（真实帧，`test_reports/f38/f38b_w11_prodfix_20261125T072632Z/capture/replay.jsonl` 106 帧）：**

| 字段 | 是否存在于边界帧 | 证据 |
|---|---|---|
| `durable.seq` | ✅ 每帧都有，**逐回合递增** | `session.terminal` 三个回合 seq = **19 / 54 / 105**；`session.status(busy)` seq = 2 / 21 / 56 |
| `data.message_id` | ❌ 边界帧无（terminal/status 的 `data` 无 message_id） | 同上帧 `data.msg=None` |
| `data.turn` | ❌ 无 | — |
| `data.tool_call_id` | tool 帧有（call↔result 共享） | `tool.call`/`tool.result` 均为 `call_00_WBvrYWb0mh2F5SR8FSDA3451` |

**结论**：
1. **精确重复边界**的去重键 = **`durable.seq`**（稳定、逐回合唯一）。实现：`buf.last_boundary_seq`，同 seq 的边界 `feed` 直接丢弃（I5）。
2. **同一 turn 的跨类型边界**（`session.status{idle}` 与 `session.terminal`，seq 不同）**没有共享的稳定 turn id**（边界帧无 message_id/turn）→ **跨类型同一 turn 键 = 当前不可判定**（臆造 message_id 会误判）。
   - **替代方案（已采用，不依赖臆造键）**：**活动边沿武装**——只有"新 `tool_call`（未见过的 `tool_call_id`，或 pre-exec `pending/running`）"才把 `TURN_OPEN` 重新武装；`tool.result`（"完成"帧，`completed/error`）对**已见过的 `call_id`** 不再武装。⇒ 边界后到达的**游离 `tool.result` 不会重新武装**同一 turn，跨类型二次边界不触发第二次推进（结构性消除 double-advance，无需跨类型 turn id）。
3. tool 身份键 = **`tool_call_id`**（call 与 result 共享，实测一致）——用于区分"新动作"与"旧动作的完成"。

## 6. 形式化断言（供属性测试引用）

```
def advance_is_one_per_active_turn(events) -> bool:
    # 按 turn 分组：[新 call_id..] (boundary|duplicate|stray-result)*
    # 期望推进 = 1 当且仅当本 turn 至少有一个新 tool_call；否则 0
    # 实现必须对 stray result / 重复 seq 边界 / 跨类型边界 均只推进 1
```

## 7. 已知边界 / 非目标

- 本文不改采集侧（driver）；只改生产端核算。
- "读-only 被模型写成 turn" 属上游行为（W12-B 观察），不在本规格的窗口核算范围。
- 真实保存的 106 帧在当前实现下给出 S2 `{1,2,3}` / S0 `turn:1,2,3`（**不跳号**）；`{1,3,5}` 的 W12-B 帧未落盘 → 用下述**合成最小序列**证明 double-advance 机制存在（见报告 §RED）。

---

## 8. 空窗构造方式（拒绝写 turn）· W14-AB 追加

**目标**：造一个真实产品场景的空窗——治理**拒绝写**，使该 turn `write_ok=0`、`write_rejected>0`、`checkpoints=0`（I4/I6 的 A=0 在真实运行路径上成立）。

**构造方式**：
1. 选一个 prokaryon 治理**确定拒绝**的路径。本工程 = `public/schema/_w14reject_<tag>_a|b|c.txt`（public/ 受保护）。
   - **实证（探针）**：write 到 `public/schema/*` → 工具返回 `ok=false`, `error_code="path_not_allowed"`, content `{"detail":"agent=eureka 无权写入 public/schema/..."}`；`write_ok=0 / write_rejected=2`。证据 `test_reports/f38/f38b_w14_arms_20261125T090304Z/probe/public.jsonl`。
2. 该 turn 向受保护路径发起 **3 次** write 尝试（2–4 内），prompt 明确"必须真实发起、不要改路径/跳过"。

**采集侧校验（三条件同时）**：该 turn `write_ok delta==0`、`write_rejected delta>0`、该窗 `checkpoints=0`。否则该 case 标 `UNDECIDABLE(empty_window_not_produced)`（不伪造）。

**I6 证据**：空窗 `window_index` 存在（边界推进，∈1..T）但**不在** `step_window_set`（checkpoints=0）→ 该窗 A=0、无本窗回退点。

**行为侧关键事实（如实登记）**：模型（deepseek-flash）在**已有沙箱写习惯**的会话里，X turn 会"顺手"追加 6 个沙箱写（write_ok>0 → 空窗失败）。**把拒绝写 turn 置于首 turn（无沙箱前置）+ 探针同款措辞**后，6/6 会话均产出空窗（write_ok delta=0 / rejected=3）。此为采集侧行为事实，非产品缺陷。

**W14 实测**：6/6 子 case 空窗成立（`write_ok=0`, `write_rejected=3`, `window_index=1`, `i6_a0=true`），且窗号全连续（1..T）。
