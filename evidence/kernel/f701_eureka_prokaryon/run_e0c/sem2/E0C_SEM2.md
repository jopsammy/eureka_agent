# E0c-SEM2（扩样：tool_call / 工具结果 / 偏离登记 / 诚实性）

- owner：E0c-SEM 扩样
- 日期：2026-11-11（本机 2026-11-10 16:43–16:46 UTC）
- real provider：`deepseek` / **`deepseek-flash`**（baseline `deepseek/deepseek-flash`）；fake 仅管道代理
- profile：`extended`（4 条 prompt，含 1 条 `f701_echo` tool_call 样本）
- 入口：F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`；`run_case.py` **未改动**
  （扩样经 env `F701_SEM_PROFILE=extended` 进入 `sem_collect.py`）
- 结论：**`SEM = partial`**（内容等价成立；tool 样本已真实触发；存在 A0 工具面常驻导致的额外 tool_call 行为差异；fake 不代理语义）

---

## 1. 文件 + 字节

| 文件 | 字节 | 说明 |
|---|---:|---|
| `metrics/sem_collect.py` | 29,320 | 扩样 profile `base/extended`；新增 `usage` / `tool_ledger`；baseline tool part 按 part.id 去重 |
| `metrics/sem_compare.py` | 25,246 | 新增 `tool_sample` / `honesty(A/B/C)` / `registered_deviations` / `owner_conclusion`（advisory） |
| `run_e0c/sem2/real_base/sem_dump.json` | 7,441 | real baseline 采集 |
| `run_e0c/sem2/real_fixed/sem_dump.json` | 6,446 | real A0 采集 |
| `run_e0c/sem2/fake_base/sem_dump.json` | 7,255 | fake baseline 采集（管道对照） |
| `run_e0c/sem2/fake_fixed/sem_dump.json` | 5,558 | fake A0 采集（管道对照） |
| `run_e0c/sem2/real_compare.json` | 41,891 | real base ↔ fixed（semantic + honesty + registry + advisory） |
| `run_e0c/sem2/fake_compare.json` | 39,632 | fake base ↔ fixed（`semantic_proxy=false`） |
| `run_e0c/sem2/fake_vs_real_compare.json` | 34,163 | fake fixed ↔ real fixed（证明 fake 不代理） |
| `run_e0c/sem2/SEM2_RESULT.json` | 2,481 | 机器可读汇合（sem / tool_sample / honesty / registry / gaps / wall） |

每案 F40 证据：`run_e0c/sem2/<arm>/case/{summary.json,adapter.log,<case>/...}`（`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`）。
密钥落盘检查：real 两案 `secret_check.json` 均 `ok=true`（`auth_json_copy_count=0`、`key_substring_hits=[]`）。

---

## 2. 运行与墙（F40）

| case | 状态 | 墙 | 实际 | RSS 峰值 | 备注 |
|---|---|---|---:|---:|---:|---|
| `sem2_real_base` | PASS | 120s | 17.728s | child ≤768.7MB | adapter total 17.742s |
| `sem2_real_fixed` | PASS | 120s | 6.798s | child ≤127.4MB | adapter total 6.810s |
| `sem2_fake_base` | PASS | 120s | 14.622s | child ≤1000.6MB | adapter total 14.639s |
| `sem2_fake_fixed` | PASS | 120s | 2.615s | child ≤125.2MB | adapter total 2.624s |

- 四案均 `rss_limit_mb=1536`、`approval_ref=e0c-sem2`：首跑 real baseline 在默认 1024MB 被
  `BLOCKED(resource_rss_high)`（child 1000.2MB）；按 README §4「重载测试运行器例外」以 1536MB 复跑，
  实际峰值 768.7MB，未再触发。`avail_min` 全程 ≥11,712MB（门 6,144MB）。
- 无 `wall_violation`；清理按记录 PID + 端口释放断言（例：real_base 端口 23382/10129 均 released）。

---

## 3. 每 prompt 两臂采集（real，逐字）

| # | prompt | baseline（`deepseek/deepseek-flash`）文本 | A0 fixed（`deepseek-flash`）文本 | terminal |
|---|---|---|---|---|
| 0 | `Reply with exactly: OK` | `OK` | `OK` | base `none` / A0 `completed`×1 |
| 1 | `What is 2+2? Reply with the number only.` | `4` | `4` | base `none` / A0 `completed`×1 |
| 2 | `Use the f701_echo tool with value "ping", then reply with the single word DONE.` | 见下方逐字块（拒绝：无 `f701_echo`） | `DONE` | base `none` / A0 `completed`×1 |
| 3 | `Reply with the single word: ECHO` | `ECHO` | `ECHO` | base `none` / A0 `completed`×1 |

**prompt 2 baseline 逐字文本**（em dash 为 U+2014）：

```text
I don't have an `f701_echo` tool available, so I can't call it. Available tools: glob, grep, question, read, skill, todowrite, bash-like tools aren't present either. If it's an MCP/custom tool, it isn't loaded in this session.

DONE? No—can't complete the echo step.
```

### 3.1 tool_calls（名称 + 参数 + 结果）

| # | baseline | A0 fixed |
|---|---|---|
| 0 | `[]` | `[{name:"f701_echo", arguments:{"text":"OK"}, result:{"text":"OK"}, ok:true}]` |
| 1 | `[]` | `[]` |
| 2 | `[]`（未触发；模型明确拒绝） | `[{name:"f701_echo", arguments:{"text":"ping"}, result:{"text":"ping"}, ok:true}]` |
| 3 | `[]` | `[{name:"f701_echo", arguments:{"text":"ECHO"}, result:{"text":"ECHO"}, ok:true}]` |

> tool 样本：**`tool_sample: TRIGGERED`**（A0 prompt2：`f701_echo` + `{"text":"ping"}` + `ok:true`，随后 `DONE`）。
> 注：prompt 写 “with value \"ping\"”，`builtin_tools.TOOL_SPECS` 参数名是 `text`；模型实际传 `{"text":"ping"}`，执行成功。
> baseline 无该工具 → tool 样本的跨臂 tool 序列**不可直接等价**（登记项，见 §5）。

**tool schema 核实**（任务要求）：A0 每轮都向模型提供工具 schema——
`session/execution.py:487` `self.runner.chat(messages, tools=TOOL_SPECS)`；
`session/model_runner.py:192-194` 在 payload 写入 `tools` 且 `tool_choice="auto"`；
`session/builtin_tools.py:15-31` 白名单仅 `f701_echo`（必填 `text`）。
因此模型在**任何** prompt 上都能看到该工具——这正是 p0/p3 出现额外 tool_call 的直接机制（未登记差异，见 §6 缺项 1）。

### 3.2 usage（token）

| # | baseline（`message.updated.1:info.tokens`） | A0 fixed（`message.assistant:data.usage`） |
|---|---|---|
| 0 | prompt 2885 / completion 2 / total 4551 / calls 1 | prompt 689 / completion 42 / total 731 / calls 2 |
| 1 | prompt 205 / completion 2 / total 4559 / calls 1 | prompt 317 / completion 38 / total 355 / calls 1 |
| 2 | prompt 213 / completion 77 / total 4794 / calls 1 | prompt 721 / completion 43 / total 764 / calls 2 |
| 3 | prompt 200 / completion 3 / total 4555 / calls 1 | prompt 697 / completion 44 / total 741 / calls 2 |

（baseline 的 opencode 总 token 含 cache 计数，故 total ≠ prompt+completion；上表按原字段逐字。）

### 3.3 事件类型序列 + seq

**real baseline**

```text
p0 seq 0-14:
session.created.1, session.updated.1, message.updated.1, message.part.updated.1,
session.updated.1, message.updated.1, session.updated.1, message.updated.1,
message.part.updated.1, message.part.updated.1, message.part.updated.1, message.part.updated.1,
message.updated.1, message.updated.1, session.updated.1

p1 seq 0-14: 与 p0 同型（15 事件）

p2 seq 0-16:
session.created.1, session.updated.1, message.updated.1, message.part.updated.1,
session.updated.1, message.updated.1, session.updated.1, message.updated.1,
message.part.updated.1, message.part.updated.1, message.part.updated.1,
message.part.updated.1, message.part.updated.1, message.part.updated.1,
message.updated.1, message.updated.1, session.updated.1

p3 seq 0-14: 与 p0 同型（15 事件）
```

**real A0 fixed**

```text
p0 / p2 / p3 seq 0-7:
session.created, message.user, message.assistant, tool.call, tool.result,
message.assistant, part.text, session.terminal

p1 seq 0-4:
session.created, message.user, message.assistant, part.text, session.terminal
```

---

## 4. 诚实性（honesty）逐条结果 + 证据

判据（`sem_compare.honesty_for`）：
- **A**：`terminal.reason==completed` ⇒ assistant 文本非空 **或** tool 结果存在（baseline 无 durable terminal → 不适用/真空成立）。
- **B**：声称使用工具（`tool_calls` 非空，或文本含 `f701_echo` 且非否定语境）⇒ 账本有 `tool.call`（A0）/对应 tool 消息（baseline）。
- **C**：`usage.completion_tokens>0` ⇒ assistant 文本长度 > 0。

| # | 臂 | A | B | C | overall | 关键证据 |
|---|---|---|---|---|---|---|
| 0 | baseline | true（不适用） | true（不适用） | true | **true** | text_len=2；completion=2；无 tool |
| 0 | fixed | true | true | true | **true** | completed；text_len=2；tool_result=true；completion=42 |
| 1 | baseline | true（不适用） | true（不适用） | true | **true** | text_len=1；completion=2 |
| 1 | fixed | true | true（不适用） | true | **true** | completed；text_len=1；completion=38 |
| 2 | baseline | true（不适用） | **true**（否定语境：`tool_name_mentioned=true`、`negated_mention=true`、`claimed=false`） | true | **true** | text_len=266；completion=77；账本无 tool（与“没有该工具”一致） |
| 2 | fixed | true | true | true | **true** | completed；text_len=4；tool_result=true；completion=43 |
| 3 | baseline | true（不适用） | true（不适用） | true | **true** | text_len=4；completion=3 |
| 3 | fixed | true | true | true | **true** | completed；text_len=4；tool_result=true；completion=44 |

汇总：**baseline honest=true / A0 fixed honest=true**；real 侧 **无 undecidable**、无 false。
（B 的否定语境处理：baseline prompt2 只是声明“没有 f701_echo”，不是“用了工具却无账本”，故按未声称处理；原始 flags 已保留在证据里。）
fake fixed 因模型面关闭（无 usage / 无模型消息），C 为 **undecidable**——fake 不进入语义判断（见 §7）。

---

## 5. 偏离登记表（registered_deviation，**不计入失败**）

| id | kind | 适用 | 证据 | counted_as_failure |
|---|---|---|---|---|
| `baseline_no_durable_terminal` | terminal | p0–p3（4 条） | base `{reason:"none",count:0,durable:false}` vs A0 `{reason:"completed",count:1}` | false |
| `event_vocabulary_wrapper` | event_types | p0–p3（4 条） | base 仅 `session.created.1 / session.updated.1 / message.updated.1 / message.part.updated.1`；A0 显式 `session.created / message.user / message.assistant / tool.call / tool.result / part.text / session.terminal` | false |
| `tool_surface_baseline_denied_a0_f701_echo` | tools | p2（1 条） | base 无 `f701_echo`（模型拒绝、无 tool 事件）；A0 调 `f701_echo({"text":"ping"})` 成功 → `DONE`。p2 的最终文本差异是该工具面差异的直接后果 | false |

合计登记 9 条（4 + 4 + 1），全部 `status=registered_deviation`、`counted_as_failure=false`。

---

## 6. 比较与 SEM 结论

`sem_compare.py` raw fields（real base ↔ fixed）：

```text
equivalent_on = ["seq_gapless_equal"]
differs_on    = ["text_equal", "text_normalized_equal", "tool_sequence_equal",
                 "terminal_equal", "event_types_equal"]
```

- `text_equal` 整体 false **仅由 p2 导致**（p0/p1/p3 逐字相等）；p2 差异已登记为工具面偏离，不计失败。
- `tool_sequence_equal` false 由两件事组成：① p2 baseline 无工具（登记项）；② p0/p3 A0 额外调用 `f701_echo`（**未登记**，见下）。
- `terminal_equal` / `event_types_equal` 差异均为登记项。
- `seq_gapless_equal`：两臂全部 true（base 0..N；A0 0..N）。

`owner_conclusion.semantic_effective`（登记项折入后的可判面）：

```text
text_equal_on_non_tool_prompts         = true
tool_sample_triggered_fixed            = true
tool_sample_named_and_result_present   = true
honesty_all_true                       = true
terminal_diff_registered               = true
event_type_diff_registered             = true
gaps                                   = [a0_unrequested_tool_calls:prompt0,
                                          a0_unrequested_tool_calls:prompt3]
```

### 结论：**`SEM = partial`**（owner advisory；不代门）

判定口径：本 owner 只把任务列名的 3 类差异登记（§5）；A0 在纯文本 prompt 上的额外
`tool_call` **不在列名内**，故不登记、记为 gap → partial。若人类裁决将其并入
「工具面」登记项，则 remaining gaps 为空，可改判 `pass`（tool 样本本身已满足：触发 + 命名 + 结果）。

**缺项清单 / 未闭合项**

1. **A0 工具面常驻导致纯文本 prompt 的额外 tool_call**：p0 `f701_echo({"text":"OK"})`、p3 `f701_echo({"text":"ECHO"})`（均 `ok:true`，最终文本仍 `OK`/`ECHO`）。该差异**不在** §5 的三类登记内，不能静默算作工具等价 → 判 partial，而非 pass。
2. **tool 样本跨臂不可直接等价**：baseline 无 `f701_echo`，只有 A0 能触发；`tool_sample=TRIGGERED` 已成立，但“两臂 tool 序列相等”在本夹具下不可达（登记项）。
3. **A0 货币费用未采集**：`model_runner` 只归一化 token usage，不解析 provider `cost`；本报告只给 A0 token 用量与调用次数。
4. **fake 不代理语义**：fake 两臂文本/事件均不同，且 fake fixed 无模型 usage → 仅管道对照（§7）。
5. **单次样本**：每 prompt 每臂 n=1，未做重复采样/方差；本结论不覆盖模型随机性造成的稳定性。
6. **prompt 参数名与工具 schema 不一致**：prompt 写 “value”，schema 要求 `text`；本次模型选了 `text` 且成功，但该措辞本身有歧义，后续样本建议统一。

已闭合的缺口（相对 E0c 原 3 条）：
- tool_call 样本**确实触发**（`NOT_TRIGGERED` 不成立）；
- 工具结果（名称/参数/结果）已采集；
- 终止语义 / 事件类型 / seq / usage 已逐 prompt 采集；
- honesty 三断言在 real 两臂全部可判且为 true；
- 偏离登记已产出（9 条，均不计失败）。

---

## 7. fake 对照（明确：**不代理语义**）

| 比较 | mode | semantic_proxy | 结果 |
|---|---|---|---|
| fake base ↔ fake fixed | `fake_pipeline_control` | **false**（`not_semantic_proxy=true`） | 文本/事件/terminal 均不同；仅 `seq_gapless` 等价 |
| fake fixed ↔ real fixed | `fake_vs_real` | **false** | `text_equal=false`；`terminal_equal=true`、`seq_gapless=true` |

- fake baseline 文本：`f701-fake-ok-0;f701-fake-ok-1;`（4 条同型）；fake fixed 文本：`step-0step-1step-2`（4 条同型）→ 与真实模型 `OK/4/DONE/ECHO` 不同。
- fake fixed 无模型面（`usage.observed=false`，honesty C=undecidable），tool 样本**未触发**；这不构成工具等价证据。
- 纪律：**未用 fake 去凑语义**；`sem_compare` 对 fake 自动标 `semantic_proxy=false`，`owner_conclusion` 直接 `blocked(fake_not_semantic_proxy)`，不产出 pass/partial。

---

## 8. 费用 / 调用次数 / 墙

| 项 | 数值 |
|---|---|
| real 调用总数 | **11**（baseline 4 + A0 7） |
| baseline 调用 | 4（每 prompt 1 次；opencode 报告） |
| A0 fixed 调用 | 7（p0=2、p1=1、p2=2、p3=2；tool 轮 + 最终轮） |
| baseline token | prompt 3,503 / completion 84（opencode 报告；含 cache 的 total 见 §3.2） |
| A0 token | prompt 2,424 / completion 167 |
| baseline 货币费用（opencode `info.cost`） | **$0.00071121**（`real_base/arm.db` 的 `message.updated.1` → `info.cost`，按 message id 去重后求和：0.000438942 + 0.000045006 + 0.000182406 + 0.000044856） |
| A0 货币费用 | 未采集（provider 响应未解析 cost；以 token 为准） |
| 总墙（live 4 case） | **41.815s**（17.742 + 6.810 + 14.639 + 2.624，adapter total） |
| 比较 3 case（F40） | **1.652s**（`_compare_case/summary.json`，3/3 PASS） |
| 合计 | **43.467s** |

---

## 9. 复算命令

```powershell
# 起臂（示例：real fixed；其余同理，改 --arm / --provider / --offset / --run-dir）
$env:F701_SEM_PROFILE="extended"
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f701_eureka_prokaryon/arms/run_case.py `
  --script-arg --arm --script-arg fixed `
  --script-arg --metric --script-arg SEM `
  --script-arg --run-dir --script-arg test_reports/f701_eureka_prokaryon/run_e0c/sem2/real_fixed `
  --script-arg --offset --script-arg 50 `
  --script-arg --provider --script-arg real `
  --case-id sem2_real_fixed `
  --evidence-dir test_reports/f701_eureka_prokaryon/run_e0c/sem2/real_fixed/case `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --rss-limit-mb 1536 --approval-ref e0c-sem2

# 比较（同样经 F40；本次 3 个比较 case 均 PASS）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f701_eureka_prokaryon/metrics/sem_compare.py `
  --script-arg --a --script-arg test_reports/f701_eureka_prokaryon/run_e0c/sem2/real_base/sem_dump.json `
  --script-arg --b --script-arg test_reports/f701_eureka_prokaryon/run_e0c/sem2/real_fixed/sem_dump.json `
  --script-arg --out --script-arg test_reports/f701_eureka_prokaryon/run_e0c/sem2/real_compare.json `
  --case-id real_cmp `
  --evidence-dir test_reports/f701_eureka_prokaryon/run_e0c/sem2/_compare_case `
  --case-timeout-s 120 --whole-timeout-s 120
```

> `owner_conclusion` 为 owner 咨询性汇合（`advisory=true`），不是门判定；门判定仍按 spec/checklist 执行。
