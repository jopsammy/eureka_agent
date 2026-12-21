# 叶 B1 发现卡 · 能力上限与工具循环（core: A1 / A2 / A3 / A4 / C3）

> 叶：**B1**（隶属「深度定位中层 B（能力上限与读面）」）。本文件只做本叶闭合，不越级宣称闭合。
> 证据根：`test_reports/kernel_potential_audit/wave2_deepdive/capability_read/leaf_b1/**`（只写此处）。
> 核源码（只读）：`modules/模块i_EurekaProkaryon/session/`；旧核（只读参考）：`opencode/dist/.../opencode.exe`。
> 模型：新核 `F701_MODEL=deepseek-flash`；旧核 provider 仅暴露 `deepseek-v4-flash`/`deepseek-v4-pro`，**只用 flash 变体，未用 pro**（v47 纪律，配置面约束，非自行换模型）。密钥只读注入，未落盘未打印。
> 一切正式执行经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`。

---

## 0. 一句话结论

新核每轮工具循环的上限是**硬截断**：`max_tool_rounds=3` / `max_model_calls=4`（默认值），第 4 次模型调用再要工具即 `_fail_model(TOOL_ROUND_LIMIT)` → 终态 `failed`，本 turn 无法完成 5 次工具调用；把上限提到 8/9 后同一提示词稳定 5/5 完成。
wave1 B8「p50 tool=0 / 44/53 no_terminal」**不是单一产品缺陷**：53 个 B8 会话在账本里 **53/53 都有 `session.terminal`（最慢 8.17s）**，而探针等 16s 仍未见 → 那 44 条 no_terminal 属**SSE 投递/观测面缺失（器械假象）**；p50=0 的真实构成是 **47%(25/53) 模型合法拒绝调 `bash`（工具面只允许 loopback ping）+ 36%(19/53) 被 3 轮上限截断 + 2 条瞬时失败**，`tool.call`/`tool.result` **64/64 逐条配对，无一条漏记**。

---

## 1. 方法、器械与自检（可复算）

| 项 | 内容 |
|---|---|
| 第一证据源（账本） | wave1 新核 `truth.db` + `-wal` + `-shm` **三件只读拷贝**到 `evidence/ledger/truth_wave1.db*` 后打开（原库零写入） |
| 第二证据源（live） | 自起隔离实例：旧核 `:4100`（pid 28184）、新核默认 `:23400`（pid 27528）、新核提升上限 `:23403`（pid 41760）；各自独立 DB/XDG/日志于本叶 `evidence/rig/**` |
| 为什么不用 wave1 的 `rig.py` 直接起 | 该脚本把 db/XDG/logs **硬编码在 wave1 基线目录内**，直接跑会写他支线证据根（违反本叶「只写自己证据根」）。故用 `rig_b1.py` **复制同一启动/停止语义**（无窗 + 精确 PID 树），只能算**偏差登记**，`rig.py` 本身未改 |
| 探针 | `probe_b1_ledger.py`（账本对账）、`probe_b1_timing.py`（时序归因）、`probe_b1_arm.py`（单样本能力上限）、`probe_b1_livecheck.py`（SSE 未观测样本的账本反查）、`probe_b1_sql.py`（只读 SQL）、`probe_b1_aggregate.py`（聚合） |
| 时间墙（实测，均由 adapter 代码级执行） | 单 case 最大 wall = **28.316s**（arm 样本，上限 110s）；整轮最大 = **44.964s**（旧核 3 样本，上限 280s）；账本/聚合类 case ≤ 0.6s；**无一次超墙、无 STALL/TIMEOUT**；单轮全部 ≤5min |
| 资源门 | spawn 前 avail 8945–9661MB ≥6144；adapter 记录 child RSS ≤ 数十 MB；`avail_min` 全程 ≥8827MB |
| 器械自检（观测动作确实发生） | ① 账本事件行 **1228** 条（session.created 231 + session.terminal 180 + session.status 180 + message.user 180 + message.assistant 169 + part.text 160 + tool.call 64 + tool.result 64），类型直方图非空；② B8 会话按提示词命中 53 条；③ 三个 arm 都有真实 `session.terminal`/`session.idle` 与工具事件；④ 端口 owner 前后一致（见 `cleanup_b1.json`） |
| 账本计数口径（防误读） | `session.created` 231 vs **被 prompt 过的 distinct 会话 160** ⇒ 71 个从未 prompt 的会话（wave1 B1 建会话 21 + B5 建空会话 50），**不是缺终态**；`message.user` 180 条（少数会话多轮，如 B2） |
| run 级 PASS ≠ 样本级 PASS | adapter 的 PASS/FAIL 由**进程退出码**判定（只能证明"探针正常跑完"）。`arm_new_default` s2 样本的**样本级**判定是 `UNDECIDABLE`（SSE 25s 无进展），已用账本反查（`livecheck_new_default.json`）澄清为 3 tool + `failed/TOOL_ROUND_LIMIT`，故该 arm 的截断率按账本记为 **3/3**，不按"2/3 观测"记 |
| 红先证 | 5 组判据各 RED（反事实必 `AssertionError`）+ GREEN（正向通过）全过：`caliber` / `truncation` / `terminal_recorded_100pct` / `within_failfast`（时序）/ `cap_is_binding`（三 arm）；证据见各 `adapter/<run>/**/stdout.log` 的 `redfirst` 段与 `aggregate_b1.json.redfirst` |
| 清理 | 只按 `rig_b1.py` 记录的精确 PID `taskkill /PID <pid> /T /F`；共享核 23336(9712)/共享桥 8770(28480)/Cherry 23333(19856) **owner 前后一致**，`forbidden_touched=false` |

---

## 2. 发现卡总表

| ID | 机制 | 判定类型 | 代码定位 | 可信度 |
|---|---|---|---|---|
| B1-A1-01 | 每 turn 工具轮 = 3 的**硬截断**（非软预算） | 配置未启用 | `session/config.py:94-95`、`:146-153`；`session/execution.py:41-43`、`:746-751`、`:769-772` | 高 |
| B1-A1-02 | 截断走 `failed` 终态，无"预算耗尽收尾"，模型不可知、本 turn 无文本产出 | 能力缺失 | `session/execution.py:767-772`、`:959-976`、`:1014-1042` | 高 |
| B1-A1-03 | `tool_intent` 硬门：本轮文本无工具意图 ⇒ `tools=None`（上限之外的独立闸门） | 投影策略 | `session/execution.py:743-745`；`session/tool_intent.py:76-80` | 高 |
| B1-A2-01 | `bash` 工具面只允许 `ping -n <n> 127.0.0.1`，`echo` 类任务必然被模型合法拒绝 | 能力缺失 | `session/builtin_tools.py:90-106`；`dispatch_tool` 参数面 `:535-598` | 高 |
| B1-A2-02 | 3 轮上限使"5 次工具"任务**结构性不可能**（全库 0 个 ≥5 工具样本） | 配置未启用 | `session/execution.py:769-772`、`:784` | 高 |
| B1-A2-03 | wave1「44/53 no_terminal」= **SSE 投递缺失**（账本 53/53 有终态，max 8.17s < 16s fail_fast） | 器械假象 | 观测面：`session/http_api.py:641-798`；账本真相：`session/execution.py:1014-1042` | 高 |
| B1-A2-04 | 探针计数口径 `"tool" in type.lower()` 对 `tool.call`/`tool.result` **命中**（排除口径假象） | 器械假象（排除） | `session/execution.py:926`、`:940`；`event/event_port.py:38`、`:54-67` | 高 |
| B1-A3-01 | 三 arm 量化：旧核 5/5、新核默认 3/3 截断、新核提升 8/9 后 5/5 | 配置未启用 | 同 A1-01 | 高 |
| B1-A4-01 | 修复面矩阵（默认值 / 生产 env / per-run 预算），public **零触碰**（除"把截断码升为公共契约"才需 s0601） | 配置未启用 | `session/config.py:146-153`；`public/schema/terminal/*` | 中 |
| B1-C3-01 | `aep_lease` **终态不释放**（231/231 与 live 4/4、3/3 全 `active`，0 条 `released`；reclaim 只覆盖 busy） | 能力缺失 | `session/execution.py:1014-1042`、`:1162-1176`、`:431`+`:476-483` | 高 |
| B1-C3-02 | `_sessions` 无淘汰、无会话数上限（子会话/嵌套常驻内存） | 能力缺失 | `session/execution.py:288`、`:453`、`:1453`、`:1268-1287` | 中 |
| B1-C3-03 | `task` 的 child state 读取失败分支 **不 interrupt child** ⇒ 孤儿 run 未释放点 | 能力缺失 | `session/builtin_tools.py:721-726`（对比 `:715-717`、`:741-746`） | 中 |
| B1-C3-04 | 嵌套深度默认 **2**、`task` 同步阻塞父 worker 至多 **600s**（容量/时延约束） | 配置未启用 | `session/builtin_tools.py:244-249`、`:719-747` | 高 |

---

## 3. 发现卡明细（严格字段）

### B1-A1-01 · 每 turn 工具轮 = 3 的硬截断

- **机制**：`while True` 模型-工具循环中，`tool_rounds` 与 `model_calls` 双计数；第 4 次 `chat()` 返回带 `tool_calls` 时命中 `tool_rounds + 1 > max_tool_rounds`（3+1>3）→ 直接 `_fail_model(TOOL_ROUND_LIMIT)`。**判定发生在追加 assistant/tool 事实之前**，因此不存在"软预算/降级收尾"，是**硬截断**。
- **判定类型**：`配置未启用`（覆盖机制 = env `EUREKA_MAX_TOOL_ROUNDS`/`EUREKA_MAX_MODEL_CALLS` 已存在，但默认值未启用足额轮次；触发形态是硬截断）
- **语义依据**：执行面把"轮次预算"实现为**失败**而非"提示模型收缩范围"。语义上等于声明"本 turn 最多 3 次工具"，与"agent 可多步完成任务"的能力承诺冲突（长任务必然多轮）。
- **策略依据**：AGENTS §4.13（能力 vs 治理分离；能力上限必须可量化）/ §4.10（每边界契约须可钉）；本叶任务 A1 要求判定"硬截断还是软预算"。
- **代码定位**：`session/execution.py:755-772`（循环与两处上限判定）、`:784`（`tool_rounds += 1`）、`:41-43`（默认常量与 `TOOL_ROUND_LIMIT_CODE`）；`session/config.py:94-95`（默认 3/4）、`:146-153`（env 覆盖）。
- **证据**：
  - 账本（53 样本）：`evidence/ledger/ledger_report.json` → `b8_agg_all.sessions_3_tools=19`、`error_TOOL_ROUND_LIMIT=19`、`sessions_5plus_tools=0`、`tool_call_events_sum=64`
  - live（默认 arm，n=3）：`evidence/arm_new_default_s0.json`（3 次 tool.call → `terminal_reason=failed`、`terminal_error=TOOL_ROUND_LIMIT`、`terminal_ms=4056`）、`_s1.json`（同 3 次 4432ms）、`_s2.json`（SSE 未见终态，账本反查 `evidence/livecheck_new_default.json` 显示 `tool_calls=3`、`terminal_error=TOOL_ROUND_LIMIT`、4693ms）
  - adapter 九件：`evidence/adapter/arm_new_default/**`、`evidence/adapter/livecheck_new_default/**`
- **最小复现**：起新核默认配置 → `POST /session` → `/api/event?session_id=` 订阅 → `prompt_async`："Call the f701_echo tool exactly 5 times, one at a time …" → 观察恰好 3 次 `tool.call` 后 `session.terminal{reason:failed,error_code:TOOL_ROUND_LIMIT}`。
- **影响**：任何需要 >3 次工具调用的单 turn 任务必然失败（受治理/桥/前端同一上限）；长任务被迫拆成多次用户 turn，且截断轮无产出。
- **修复面**：`session/config.py:94-95`（默认值）；或生产启动注入 env；或 per-run 预算参数化（见 B1-A4-01）。**不触碰 `public/`**。
- **预估收益**：默认 3→8/9 后可完成 5 次工具任务（live 3/3 = 100%），是当前收益最高、改动面最小的一项。
- **风险**：提高上限放大单 turn 模型调用成本与失败窗口（TOOL_ROUND_LIMIT 的"防失控"护栏被放宽）；建议同时给 per-turn token/时长预算。
- **可信度**：**高**（静态代码 + 53 样本账本 + 4 个 live 默认样本 + 三 arm 对照，含 1 个 UNDECIDABLE 经账本反查澄清）

### B1-A1-02 · 截断无"预算耗尽收尾"，模型不可知、本 turn 零文本

- **机制**：命中上限时 `_fail_model` → `_terminate_locked(reason="failed", error_code="TOOL_ROUND_LIMIT")`；**没有**给模型追加"预算已耗尽，请基于现有结果作答"的 tool/assistant 消息，也**没有** `part.text` 收尾 → 客户端拿到一条无文本的 failed turn；模型侧永远不知道自己被截断（下次可开新 run 继续，`_reopen_run_locked` 允许同 session 新 prompt，见 `:526-528`、`:535-563`）。
- **判定类型**：`能力缺失`（缺"预算耗尽自愈/降级收尾"能力）
- **语义依据**："显式失败优于静默截断"（代码注释自述意图）成立，但**失败语义未闭环**：失败原因只落 `session.terminal.error_code`，模型与用户拿不到可行动信息（"少做一步再回答"）。
- **策略依据**：AGENTS §4.13「拒绝必须带理由 / 反馈可行动」；§4.7.2 红线 7（拒绝反馈不可行动）。
- **代码定位**：`session/execution.py:767-772`（超限即失败，不追加）、`:959-976`（`_fail_model` 只写计数器与终态）、`:1014-1042`（`_terminate_locked` 仅 `request_terminal`）、`:526-528`/`:535-563`（新 prompt 才开新 run）。
- **证据**：`evidence/arm_new_default_s0.json`（`terminal_error=TOOL_ROUND_LIMIT` 且 `assistant_text_len` 空/`part.text` 计数 0）；账本 19 条 `TOOL_ROUND_LIMIT` 会话的末条 assistant `text` 为空（`evidence/ledger/ledger_report.json` → `b8_sessions[*]`）。
- **最小复现**：同 A1-01；观察 terminal 前最后一条 `message.assistant` 的 `text` 为空、且无任何 `part.text`。
- **影响**：用户看到"失败"但无解释；模型无法在下一轮自我修正（必须新 run 重跑，重复消耗）；桥/读面只能靠 error_code 分流（该码未进公共契约，见 A4）。
- **修复面**：`session/execution.py:769-772` 增加"最后一次模型调用禁止工具 / 追加收尾消息"的降级分支；不改契约即可实现。
- **预估收益**：把"整轮失败"降级为"部分完成 + 说明"，直接提升可用完成率；也让模型可续。
- **风险**：降级收尾会改变 `TOOL_ROUND_LIMIT` 的现有语义（读面/测试若按 failed 判据会受影响），需同步登记。
- **可信度**：**高**（代码 + live 空文本证据 + 账本 19 条）

### B1-A1-03 · `tool_intent` 硬门（本轮无工具意图 ⇒ 不提供工具）

- **机制**：`has_tool_intent(本轮 user 文本)` 为假时 `tools=None`——模型连工具都看不到。判定是**确定性正则**（工具名从 `TOOL_SPECS` 提取 + 少量通用中英短语）。
- **判定类型**：`投影策略`（有意设计的"工具可见性"策略，不是缺陷）
- **语义依据**：降低无工具语境下的工具幻觉/误用；代价是**工具名/短语未命中即能力归零**（例如只说"执行 5 次 echo"而不出现 `bash`/`使用工具` 等词）。
- **策略依据**：AGENTS §4.13（能力面须可观测）；本叶 A1 要求给出"截断之外是否还有别的门"。
- **代码定位**：`session/execution.py:743-745`；`session/tool_intent.py:19-73`（模式构造）、`:76-80`（入口）。
- **证据**：wave1 B8 提示词含 `bash` → 命中；账本 `message.assistant.tool_intent` 全为 `true`（`evidence/ledger/ledger_report.json` → `b8_sessions[*].model_intent_flag`），说明该门**不是** B8 零工具的成因（重要排除项）。
- **最小复现**：`prompt_async`："请跑 5 次环回检查"（不含工具名/工具短语）→ 模型收到 `tools=None`，无法调用。
- **影响**：能力随措辞波动（同一意图不同措辞可用性不同），对"自然语言任务"是隐性上限。
- **修复面**：`session/tool_intent.py` 词表/判定；或改为"默认提供工具 + 由模型自行决定"（策略面变更，需人类裁决）。不改 `public/`。
- **预估收益**：消除措辞敏感导致的隐性零能力；但会提高误用/成本。
- **风险**：默认可视工具会提升工具幻觉与成本；属策略取舍，按 §4.11 应人类裁决。
- **可信度**：**高**（代码 + 账本 `tool_intent` 标记），但"影响面"为**静态推断**（未做措辞对照实验）。

### B1-A2-01 · `bash` 工具面只允许 loopback ping

- **机制**：`bash` 的 `description` 与执行体都把命令**限定为** `ping -n <count> 127.0.0.1`（count 1..180）；`echo stepN` 一类命令被参数面/执行面拒绝。
- **判定类型**：`能力缺失`（工具面能力缺失，而非模型能力缺失）
- **语义依据**：这不是"模型不调工具"，而是"任务要求的动作在工具面不存在"。wave1 B8 prompt 要求 `echo step1..5`，模型读到工具说明后**合法拒绝**并给出替代（或改用 `f701_echo`）。
- **策略依据**：AGENTS §4.13「能力 vs 治理分离」——把安全限制实现为**能力削减**会让"能力上限"评估失真（wave1 把它读成"模型不调工具"）。
- **代码定位**：`session/builtin_tools.py:90-106`（工具 spec）；`:535-598`（`_run_bash` 实际校验）；`:49`（允许工具名单）。
- **证据**（25/53 零工具的原文，节选）：
  - `evidence/ledger/timing_report.json` → `zero_tool_completed[*].first_assistant_text`：`"I can't do that as specified … The bash tool here is locked down. Its only permitted invocation is the exact form ping -n <count> 127.0.0.1 … Any other command — including echo step1 — is rejected"`（多条同义）
  - 反例（证明工具可用时模型就会调）：同批 19 条改用 `f701_echo` 的样本 `tool_names=["f701_echo"]`（`evidence/ledger/ledger_report.json` → `b8_sessions[*].tool_names`）
- **最小复现**：`prompt_async`："Use the bash tool exactly 5 times … echo step1 …" → 模型回复拒绝说明（0 tool.call），terminal `completed`。
- **影响**：wave1 B8 的 p50=0 有近一半来自此项；任何依赖 `bash` 的既有能力在 prokaryon 侧**不可用**（与旧核 5/5 成功形成对照）。
- **修复面**：`session/builtin_tools.py:90-106` / `:535-598`（放宽为受治理的 shell，或明确提供 echo 类工具）；治理侧（权限裁决）应承载"能不能跑"，而不是把工具做成 ping-only。**属能力面设计，按 §4.11 需人类裁决**；不改 `public/`。
- **预估收益**：恢复旧核已具备的 shell 能力；使"每轮工具次数"测量不再被工具面混入。
- **风险**：放开 shell 直接放大风险面（治理必须同步：可见性/审批/隔离）；改动大、需独立审查。
- **可信度**：**高**（25 条原文 + 同批 19 条反例 + 旧核 5/5 对照）

### B1-A2-02 · 3 轮上限使"5 次工具"任务结构性不可能

- **机制**：见 A1-01。53 个 B8 样本中，**26 个调了工具，其中 19 个恰好 3 次并终止于 `TOOL_ROUND_LIMIT`，0 个达到 ≥5**。
- **判定类型**：`配置未启用`
- **语义依据**：上限使"完成任务所需步数 > 3"的任务在单 turn 内**无解**，与"任务完成率"直接冲突（不是概率问题，是结构问题）。
- **策略依据**：AGENTS §4.10（契约级测试须钉消费方）；本叶 A2/A3 要求量化截断率。
- **代码定位**：`session/execution.py:769-772`、`:784`；`session/config.py:94-95`。
- **证据**：`evidence/ledger/ledger_report.json` → `b8_agg_all`（`sessions_3_tools=19`、`sessions_5plus_tools=0`、`error_TOOL_ROUND_LIMIT=19`）；全库 `terminal_error_code_hist={"None":156,"model_network_error":5,"TOOL_ROUND_LIMIT":19}`。
- **最小复现**：同 A1-01。
- **影响**：B8 类任务完成率 0%（默认）；截断率 36%（19/53）。
- **修复面**：同 A1-01。
- **预估收益**：同 A1-01（提升上限后 5/5 完成，3/3 live）。
- **风险**：同 A1-01。
- **可信度**：**高**（账本 53 + live 1/1 提升后反证）

### B1-A2-03 · wave1「44/53 no_terminal」= SSE 投递/观测面缺失（器械假象）

- **机制**：wave1 B8 探针在 16s `fail_fast` 内没看到 `session.terminal` 就判 `no_terminal`。账本反查显示 **53/53 会话都有 `session.terminal`**，且 `terminal - message.user` 延迟 **min 40ms / p50 4596ms / p90 6569ms / max 8167ms，全部 ≤16s**。⇒ 终态**已落账**，只是**没送到 SSE 订阅方**。本叶 live 亦**独立复现**：`arm_new_default_s2` 在 SSE 上 25s 无进展（`stall_no_progress`），账本反查同 session `tool_calls=3`、`terminal after 4693ms`。
- **判定类型**：`器械假象`（针对 wave1 B8 的"新核缺终态"读法）
- **语义依据**：核 `session.terminal` 是 durable 真相（`request_terminal` 成功才置终态，否则 fail-closed 到 stderr）；观测面若丢帧，**不得**据此判产品红（AGENTS §4.13 器械自检/四值判据）。
- **策略依据**：AGENTS §4.13 MDLT v2「四值判据 / 器械自检 / 前置门」；§4.14（第二证据源对账）。
- **代码定位**：真相侧 `session/execution.py:1014-1042`；投递侧 `session/http_api.py:749-798`（每 50ms 拉取 → 写帧 → 心跳；`socket.timeout`/`BrokenPipe` 即断流），compat 映射 `session/http_api.py:57`（`session.terminal → session.idle`）。
- **证据**：
  - `evidence/ledger/timing_report.json` → `terminal_latency_ms`（53/53 ≤16s，`gt_16s=0`）+ `redfirst.within_failfast`（RED/GREEN 双过）
  - `evidence/ledger/ledger_report.json` → `b8_agg_all.with_terminal=53`、`no_terminal=0`
  - live 复现：`evidence/arm_new_default_s2.json`（`status=UNDECIDABLE, note=stall_no_progress, frames=3`）+ `evidence/livecheck_new_default.json`（同 session 账本有 terminal、3 tool、4693ms）
  - 兄弟支线独立观测（**只作旁证，不并入本叶判据**）：`evidence/refs/ref_A1A4.md:42`（21/21 valid 独立订阅中 `session.terminal` 帧 = 0）、`evidence/refs/ref_A2A3.md:29-36`
- **最小复现**：任一新核实例 → 订阅 `/api/event?session_id=<sid>` → prompt → 在探针侧长时间无帧，但 `sqlite3 truth.db "select type,appended_at_ms from event where aggregate_id=<sid>"` 可见 `session.terminal`。
- **影响**：**wave1 的 B8 结论（"新核事件面在工具轮次上放大缺陷 / p50=0"）需按器械假象重判**；真实产品问题只剩"上限过低"与"投递面缺失"两项，二者性质不同（后者属读面/桥域，B2 深化）。
- **修复面**：投递面（SSE 拉取/写帧/断流恢复）——**归属 B2（读面）**；本叶只提供归因证据与判据，不在此修复。
- **预估收益**：避免把观测面缺陷写成"核缺终态"的红，防止误修方向（改核写终态）与误关单。
- **风险**：若把投递面缺陷轻描淡写，会掩盖真实新核交付缺陷（terminal 送不到 UI，用户仍"看不到结束"）——故必须**两块都报**。
- **可信度**：**高**（账本 53/53 + 时序全 ≤16s + 本叶 live 独立复现 1 例 + 兄弟支线旁证）

### B1-A2-04 · 探针计数口径自检（排除口径假象）

- **机制**：wave1 的口径是 `("tool" in rec["type"].lower()) or rec["part_type"] in ("tool","tool-call","tool-invocation")`。新核实际事件类型是 `tool.call` / `tool.result`（点号小写，符合 `event_port.py:38` 的 `_TYPE_RE`），两者都含 `"tool"` ⇒ **命中**。
- **判定类型**：`器械假象（排除）`——即"计数口径本身不是假象来源"。
- **语义依据**：若口径漏命中，则"p50=0"会是纯器械假象；实测命中，故 p50=0 必须用别的解释（A2-01/A2-02）。
- **策略依据**：AGENTS §4.13「器械自检：DOM/事件类须证明观测动作发生」。
- **代码定位**：`session/execution.py:926`（`tool.call`）、`:940`（`tool.result`）；`event/event_port.py:38`、`:54-67`（行内 `type` 原样透传）；`session/http_api.py:770-774`（帧 `event: <row['type']>`）。
- **证据**：`evidence/ledger/ledger_report.json` → `checks.D3_wave1_caliber_hits = {"tool.call": true, "tool.result": true, 其余 false}`；`evidence/ledger/ledger_report.json` → `redfirst.caliber`（RED 断言"所有类型都不含 tool" 必抛错、GREEN 通过）。
- **附带发现（口径精度）**：wave1 `B8_new.jsonl` 的 `tool_events` 取值集合只有 `{0,3}`，而 `tool.call`+`tool.result` 各 3 条——说明该口径在同 id 去重下计的是"工具次数"而非"事件条数"，本次**未产生双计**；但它是**按 id 去重的实现**，若某事件缺失 `tool_call_id` 会退化成分帧计数（口径脆性，登记即可）。
- **最小复现**：对账本任一 `tool.call` 行套用该布尔表达式 → `True`。
- **影响**：确认"p50=0"不是计数口径造成的，避免把器械问题写成产品问题（也避免反向掩盖产品问题）。
- **修复面**：无（探针口径无需改；若要长期复用，建议改为显式白名单 `{"tool.call","tool.result"}` 并断言未知类型）。
- **预估收益**：后续 B8 类评估不再被口径争论拖住。
- **风险**：无。
- **可信度**：**高**（类型直方图 + 真值表 + 红先证）

### B1-A3-01 · 可量化能力差距（三 arm）

- **机制**：同一"5 次工具"语义，三个 arm 用同一探针与同一计数口径：
  - `old-nocap`（旧核 opencode serve，无 turn 工具轮上限，prompt=原 wave1 B8 的 bash 版）
  - `new-default`（新核，`max_tool_rounds=3/max_model_calls=4`，prompt=`f701_echo`×5）
  - `new-hi-8-9`（新核，`EUREKA_MAX_TOOL_ROUNDS=8`、`EUREKA_MAX_MODEL_CALLS=9`，prompt 同 `new-default`）
- **判定类型**：`配置未启用`
- **语义依据**：prompt 面差异已声明（旧核无 `f701_echo`，新核 `bash` 受限），因此对照的是**每 turn 工具次数上限**这一机制，而非模型"更会/更不会用工具"。
- **策略依据**：AGENTS §4.13（可量化、可机判）；§4.10（每边界最低层钉一次）。
- **代码定位**：`session/config.py:94-95`、`:146-153`；`session/execution.py:746-751`、`:769-772`。
- **证据**：`evidence/aggregate_b1.json` → `arms`；单样本 `evidence/arm_old_s{0,1,2}.json`、`arm_new_default_s{0,1,2}.json`、`arm_new_hi_s{0,1,2}.json`；adapter 九件 `evidence/adapter/arm_{old_nocap,new_default,new_hi}/**`。

| arm | n | 每 turn 工具次数 | 达到 5 次 | 截断率 | 终态 |
|---|---|---|---|---|---|
| old-nocap | 3 | 5 / 5 / 5 | **3/3 = 100%** | 0% | `session.idle`（3/3） |
| new-default | 3 | 3 / 3 / 0（SSE 未见，账本=3） | **0/3 = 0%** | **2/3 = 67%**（另 1 例 SSE 未观测，账本同为 3 次截断 ⇒ 实际 3/3） | `failed(TOOL_ROUND_LIMIT)` |
| new-hi-8-9 | 3 | 5 / 5 / 5 | **3/3 = 100%** | 0% | `completed`（3/3） |

- **最小复现**：`python test_reports/_harness/test_entry_adapter.py --script probe_b1_arm.py --script-arg …`（三个 arm 各 3 样本，见本文件 §1 与各 `evidence/adapter/**/cmd.json`）。
- **影响**：新核默认相对旧核在"单 turn 多步任务"上是**能力回退**（100% → 0%），且回退可由一个 env 消除——即**不是架构必然**，是默认配置取舍。
- **修复面**：三选一（见 A4）。
- **预估收益**：默认值调整即可把该类任务完成率从 0% 恢复到 100%（live 实测），无需改契约。
- **风险**：见 A1-01。
- **可信度**：**高**（3+3+3 live，1 例 UNDECIDABLE 已账本反查；含 RED/GREEN `cap_is_binding`）

### B1-A4-01 · 修复面矩阵（三路线）

- **机制**：三条可选路线及其影响面。
- **判定类型**：`配置未启用`
- **语义依据**：默认值是"策略取舍"，不是契约；因此首选**不改契约**的路线。
- **策略依据**：AGENTS §4.5（public/ 变更须 s0601）、§4.11（奠基性构筑权衡：通道/契约级取舍须人类裁决）、§4.12（schema 落位）。
- **代码定位**：`session/config.py:94-95`（默认值）、`:146-153`（env 读取）、`:103-168`（`from_env`，支持 `--config` JSON）；`session/server.py:127-137`（`--config`/`EUREKA_EXEC_CONFIG` 入口）。

| 路线 | 具体动作 | 影响面（文件/契约/文档） | 触碰 `public/`？ | 评价 |
|---|---|---|---|---|
| ① 改默认值 | `config.py:94-95` 3/4 → 8/9 | `session/config.py`；`session/test_a1_model.py`/`test_task_bash.py` 等按旧默认值的断言（须同步）；`.trae/documents/` 变更档 | **否** | 一行改动、全局生效；但改变所有实例行为，需回归 |
| ② 生产注入 env | 启动处加 `EUREKA_MAX_TOOL_ROUNDS=8` / `EUREKA_MAX_MODEL_CALLS=9` | 生产启动脚本/launcher（本叶未见 prokaryon 生产启动器；`20261117_模块0_start_dev默认核后端或核参数.md` 是相邻决策档，需与之对齐）；运维配置 | **否** | 零代码改动、可灰度；缺点是"默认值仍是陷阱" |
| ③ per-run 预算参数化 | 在 `ExecConfig` 之外引入按任务/按 run 的预算（prompt body 或 session metadata），循环内读取 | `session/config.py` + `session/execution.py`（循环入参）+ `session/http_api.py`（若从请求体取）+ 契约（若从 API 暴露 ⇒ `public/schema/**` 需新增字段） | **可能 是**（若经 API 暴露请求字段 ⇒ **需 s0601**） | 语义最正确（预算随任务），但改动面最大、需契约评审 |

- **附带发现（契约口径）**：执行面写入的 `error_code` 取值含 `TOOL_ROUND_LIMIT` / `model_network_error` / `model_internal_error`，而 `public/schema/terminal/terminal_event.schema.json:86-92` 规定 `error_code` 匹配 `^TX_[A-Z_]+$`，`public/schema/terminal/terminal_error_codes.json:1-147` 仅登记 `TX_*`。该 schema 自述为"**契约草案（V2 待批，未冻结）**"，故**是否构成违规当前不可判定**；但一旦要把截断码作为**公共可消费契约**（UI/桥按码分流），就必须走 **s0601**。
- **证据**：上表代码定位；`evidence/aggregate_b1.json`（提升上限 3/3 完成，证明路线收益）；契约侧 `public/schema/terminal/terminal_event.schema.json:86-92`、`public/schema/terminal/terminal_error_codes.json:1-147`（只读查阅，未修改）。
- **最小复现**：不适用（方案评估）；可复算部分 = 路线 ② 的收益，已由 `new-hi-8-9` arm 证明。
- **影响**：决定"改一处默认值"还是"建预算体系"。
- **修复面**：见表格。
- **预估收益**：路线 ①/② 立即可得（5 次工具任务 0%→100%）；路线 ③ 为长期正解。
- **风险**：路线 ③ 若经 API 暴露会触发 s0601 与下游适配；路线 ② 需与 start_dev 决策档对齐，避免两处默认值分叉。
- **可信度**：**中**（路线收益有 live 证据；"生产启动器在何处注入 env"未在本叶取证到唯一落点，标 `UNDECIDABLE`：缺"生产 prokaryon 启动点"的直接证据文件）

### B1-C3-01 · `aep_lease` 终态不释放（未释放点 #1）

- **机制**：会话终态只做 `pool.mark_state(_TERMINAL)`，**不 release lease**；`_release_lease_quietly` 唯一调用点在 create 失败路径（`:431`）。`reclaim_expired_leases` 的判据要求 `state == busy`（`:1168`），终态会话**永远不会**被回收。结果：每会话一行 `aep_lease{state='active'}` 永久留存。
- **判定类型**：`能力缺失`（缺"终态释放/回收"能力）
- **语义依据**：lease 是"执行权租约"，run 结束即应归还；不归还使 `aep_lease` 成为**只增不减的伪容量账本**，且让"过期但 active"的行与"真在跑"的行不可区分（这正是兄弟支线在共享核上踩到的 18 个"过期仍 busy"的前置条件）。
- **策略依据**：AGENTS §4.15（资源护栏/容量事实面）、§4.16（禁无界增长）。
- **代码定位**：`session/execution.py:1014-1042`（终态无 release）、`:476-483`+`:431`（release 唯一调用点）、`:1162-1176`（reclaim 仅 busy）、`:1256`/`:1263`（按需触发）；表定义 `event/ddl.sql:54-63`。
- **证据**：
  - wave1 账本：`evidence/ledger/ledger_report.json` → `aep_lease_state_hist={"active":231}`、`aep_lease_total=231`、`aep_lease_not_released`（前 50 条 id）
  - 本叶 live：`evidence/sql_lease_new.json`（4 会话 / 4 terminal / **4 active / 0 released**）、`evidence/sql_lease_newhi.json`（3 会话 / 3 terminal / **3 active**）
  - 兄弟支线旁证（只作旁证）：`evidence/refs/ref_A2A3.md:126-128`（共享核 15 个"lease 过期但仍 busy"会话，abort=409 `EUREKA_FENCING_STALE`，不可自清）
- **最小复现**：起新核 → 跑任意 1 个会话至终态 → `select state,count(*) from aep_lease group by state` → 全 `active`，无 `released`。
- **影响**：① `aep_lease` 无界增长；② "active" 不再等于"在跑"，任何按 lease 计容量/判健康的消费方会被幽灵行误导；③ 与 reclaim 组合后仍**不回收终态行**（reclaim 只看 busy）。
- **修复面**：`session/execution.py:1014-1042` 在终态后 release（需注意 fencing 语义：release 后同 session 新 run 需重新 acquire，`_reopen_run_locked` 已 renew/acquire，可兼容）；或新增"终态 lease 清理"有界 sweep。不改 `public/`。
- **预估收益**：消除枯竭型泄漏；让 lease 表可作为容量事实面。
- **风险**：release 时机若早于最后一条事实写入会触发 `EUREKA_FENCING_STALE`（必须严格在 `request_terminal` 之后）；需独立审查 + 回归。
- **可信度**：**高**（代码 + 两库 live + wave1 231 行 + 兄弟支线独立观测）

### B1-C3-02 · `_sessions` 无淘汰、无会话上限（未释放点 #2）

- **机制**：`_sessions: dict[str, SessionState]` 只增不删（无 `pop`/无 TTL/无上限）；`list_sessions` 全量物化后排序分页。子会话（`task`）与嵌套子会话同样进该字典。
- **判定类型**：`能力缺失`
- **语义依据**：会话是不可回收的资源单元，但内存态没有回收语义；"分页"只是读面切片，不减少常驻。
- **策略依据**：AGENTS §4.16（禁无界集合/无界增长）。
- **代码定位**：`session/execution.py:288`（dict）、`:453`/`:1453`（插入）、`:307-314`（读取）、`:1268-1287`（全量 list）；无删除点（全文检索 `_sessions` 已确认）。
- **证据**：静态检索（`session/execution.py` 中 `self._sessions` 的 11 处引用，无删除）；wave1 账本 231 会话、`GET /session/status` 返回全量（`wave1_baseline/README.md` §3 B5 行：新核返回全部会话 72 条）。**无 live 压测**，故影响量级未测。
- **最小复现**：不适用（需长跑/压测才能量化）；可静态复算：任何 `create_session` 后 `_sessions` 增长且无删除路径。
- **影响**：长寿命实例（dev/生产常驻）会话数单调增长 → 内存与 `status` 枚举成本线性上升；`task` 嵌套会放大。
- **修复面**：`session/execution.py` 增加有界淘汰（终态 + 空闲 + 超时 → 卸出内存，读面回落账本）；不改 `public/`（须确认读面契约不依赖"内存全量"）。
- **预估收益**：把会话数与内存解耦，防止长跑崩坏。
- **风险**：淘汰后 `GET /session/<id>` 需从账本重建（可能改变读面时延/行为），属读面契约面，须与 B2 协同。
- **可信度**：**中**（代码确定，但影响量级未 live 取证；缺什么：长跑会话数/RSS 曲线）

### B1-C3-03 · `task` 的 child state 读取失败分支不 interrupt child（未释放点 #3）

- **机制**：`_run_task` 的等待循环里，`service.state(child_sid)` 抛异常时**直接 return error**，既不 `_safe_interrupt` 也不清理；而其他失败分支（prompt 失败 `:715-717`、父取消 `:741-743`、超时 `:744-746`）都会 interrupt。
- **判定类型**：`能力缺失`
- **语义依据**：父侧已判定失败，却把 child 留在运行态——违反"失败关闭"（三选一不变量中的 (b)：失败必须显式收口且不泄漏）。
- **策略依据**：`popper-sword-coding` 三选一不变量（自愈/失败关闭/对账收口；静默永久错误判 FAIL）；AGENTS §4.16（禁泄漏）。
- **代码定位**：`session/builtin_tools.py:721-726`（state 读取异常 → `return _error(...)`）、对照 `:713-717`、`:741-746`、`:699-708`；`_safe_interrupt` 定义 `:602-606`。
- **证据**：静态代码（分支对比）；**无 live 复现**（需注入 `service.state` 故障）。缺什么：一次受控故障注入（monkeypatch `service.state` 抛异常 → 观察 child 仍 busy/lease 仍 active）。
- **最小复现**：不适用（需故障注入）；静态复算 = 对比四个失败分支的收口动作。
- **影响**：child 会话成为孤儿 run（继续消耗模型调用与 lease），父侧却已报错；与 C3-01 叠加后孤儿 lease 永不回收。
- **修复面**：`session/builtin_tools.py:721-726` 补 `_safe_interrupt(service, child_sid)`（与其他分支一致）；不改 `public/`。
- **预估收益**：消除一类孤儿子会话；改动 3 行。
- **风险**：interrupt 本身可能失败（需 `_safe_interrupt` 的尽力而为语义已覆盖）；无契约影响。
- **可信度**：**中**（静态确定，缺故障注入 live 证据）

### B1-C3-04 · 嵌套深度默认 2 + `task` 同步阻塞父 worker 至多 600s

- **机制**：`task` 通过 `create_session(parentID=父, metadata.task_depth=父+1)` 拉起 child，深度超 `EUREKA_TASK_MAX_DEPTH`（默认 **2**）即 `task_depth_exceeded`；父在**同一 worker 线程**里轮询 child 至终态，默认超时 **600s**（`EUREKA_TASK_TIMEOUT_S`），轮询间隔 0.05s→1.0s。
- **判定类型**：`配置未启用`（深度上限）＋容量/时延约束
- **语义依据**：深度限制是显式策略（可 env 覆盖），不是缺陷；但同步阻塞意味着"父 turn 的墙钟 = child 全生命周期"，且父 worker 线程被占满期间不能做别的工具调用。
- **策略依据**：AGENTS §3.1 `rules-7-a` K1「嵌套深度自定、不设上限」——**规则层要求"不设上限（深度自定）"，而实现默认 2**，二者口径需人类裁决（这是产品侧与规则侧的显式不一致，登记而非擅自改）。
- **代码定位**：`session/builtin_tools.py:244-249`（常量 `TASK_ALLOWED_SUBAGENTS`/`TASK_POLL_S=0.05`/`DEFAULT_TASK_TIMEOUT_S=600`/`DEFAULT_TASK_MAX_DEPTH=2`）、`:664-672`（深度判定）、`:699-706`（child create 带 parentID/metadata）、`:719-747`（同步等待循环）。
- **证据**：静态代码 + 常量值；child 副作用面（`session.created` 带 `parentID`/`info.metadata`）见 `session/execution.py:402-428`。**无 live 嵌套样本**（本叶未跑 task 链）。
- **最小复现**：`prompt_async` 让 agent 连续 `task` 三次（链式 depth 3）→ 第 3 层返回 `task_depth_exceeded`。
- **影响**：多级委派受阻（默认 2 层）；长 child（如 600s）把父 turn 拖到超时/用户以为卡死；并发扇出受限（同步串行执行同一轮的多 tool_calls）。
- **修复面**：`session/builtin_tools.py:247`（默认深度）/`:246`（超时）——或生产 env 覆盖（`EUREKA_TASK_MAX_DEPTH`/`EUREKA_TASK_TIMEOUT_S`）；同步→异步属架构面（§4.11 需人类裁决）。不改 `public/`。
- **预估收益**：放开深度即恢复多层委派；调小超时可避免父 turn 长时间无响应。
- **风险**：深度放开会放大并发/资源消耗（每 child 一 worker + 一 lease）；与 C3-01/02 叠加会加速资源枯竭 —— **建议先修回收，再放开深度**。
- **可信度**：**高**（常量与分支确定）；但"与 rules-7-a 口径不一致"的处置需人类裁决，不属本叶可闭环项

---

## 4. A2 归因结论（三选一，逐条闭合）

| 归因分支 | 结论 | 数量（/53） | 证据 |
|---|---|---|---|
| **(a) 模型没调工具** | **成立，但原因不是"模型不会"**：`bash` 工具面只允许 loopback ping，任务要求的 `echo` 无法执行 → 模型合法拒绝 | **25**（另 2 条为瞬时失败，0 assistant 0 tool） | `evidence/ledger/timing_report.json` → `zero_tool_completed`（原文拒绝说明）；A2-01 |
| **(b) 工具调了但事件没记/没送** | **"没记" = 0**（`tool.call` 64 / `tool.result` 64 逐条配对）；**"没送" = 成立**（SSE 侧丢帧，terminal 亦丢） | 记账 0 / 投递 44 | `evidence/ledger/ledger_report.json`、`evidence/ledger/timing_report.json`、`evidence/livecheck_new_default.json` |
| **(c) 被 3 轮上限提前截断** | **成立**：恰好 3 次工具后 `failed(TOOL_ROUND_LIMIT)`；全库 0 个 ≥5 工具样本 | **19** | `evidence/ledger/ledger_report.json`、`evidence/aggregate_b1.json` |

补充：`p50 tool=0` 直接来源 = 探针只有 9/53 观测到终态，而这 9 个里多数落在 (a) 的零工具完成样本；**噪声来自观测面选择偏差**，不是"工具没被执行"。

---

## 5. 未闭合项（本叶如实登记）

1. **A4 生产注入落点 `UNDECIDABLE`**：未在本叶取证到"生产 prokaryon 实例由哪个启动器注入 EUREKA_* env"的唯一权威文件；缺 `start_dev`/生产 launcher 的 prokaryon 分支实证（相邻决策档 `20261117_模块0_start_dev默认核后端或核参数.md` 未逐字读取全文）。
2. **C3-02 / C3-03 无 live 证据**：需长跑会话数/RSS 曲线；需一次 `service.state` 故障注入。均按 `popper-sword-coding` 标 `UNDECIDABLE`，不写成产品红。
3. **SSE 投递缺失的根因未定**：本叶只证明"账本有、SSE 没送到"（并 live 复现 1 例），**未**定位到具体断点（拉取/写帧/断流重连/心跳）。按分工归 B2 深化；本叶不越界。
4. **`error_code` 与 public 草案的错配**：`terminal_event.schema.json` 自述未冻结，故不判违规，仅登记为"若升为公共契约需 s0601"。
5. **旧核 arm 的模型 ID 偏差**：旧核 provider 仅暴露 `deepseek-v4-flash`/`deepseek-v4-pro`，本叶只用 flash 变体（未用 pro），但**不是**新核的 `deepseek-flash` 字面值——属配置面约束，已声明。

---

## 6. 证据索引（相对 `leaf_b1/`）

```
probe_b1_ledger.py / probe_b1_timing.py / probe_b1_arm.py / probe_b1_livecheck.py
probe_b1_sql.py / probe_b1_aggregate.py / rig_b1.py
evidence/ledger/truth_wave1.db{,-wal,-shm}    # wave1 真相库三件只读拷贝
evidence/ledger/ledger_report.json            # A2 账本对账 + 4 组红先证
evidence/ledger/timing_report.json            # 53/53 终态时序 + 零工具样本原文
evidence/arm_old_s{0,1,2}.json                # 旧核 arm（5/5/5）
evidence/arm_new_default_s{0,1,2}.json        # 默认 arm（3/3/账本反查 3）
evidence/arm_new_hi_s{0,1,2}.json             # 提升上限 arm（5/5/5）
evidence/arm_smoke.json / arm_old_smoke.json  # 正式取数前的预检样本（不并入 n，不参与聚合）
evidence/sql_sanity.json                      # 账本计数口径核对（231 created / 160 distinct prompted / 180 user 事件）
evidence/livecheck_new_default.json           # SSE 未观测样本的账本反查（red/green 双过）
evidence/sql_lease_new.json / sql_lease_newhi.json   # lease 全 active / 0 released
evidence/aggregate_b1.json                    # 三 arm 聚合 + cap_is_binding 红先证
evidence/adapter/<run>/**                     # F40 九件（每 run 一套）
evidence/rig/db/{new,newhi}.db                # 本叶 live 真相库
evidence/rig/logs/**                          # 本叶实例日志（含 env/kernel 输出）
evidence/refs/**                              # 兄弟支线/相邻档只读拷贝（旁证，不并入判据）
cleanup_b1.json                               # 端口/PID 前后对照，forbidden_touched=false
```
