# 深度定位中层 B · 能力上限与读面（wave2 · capability_read · 收口包）

> 角色：**中层 B（group lead）**——冻结组级基线、派 2 叶、整合与交叉校验；**不由本层宣称上层闭合**。
> 波次：`wave2_deepdive`；证据根：`test_reports/kernel_potential_audit/wave2_deepdive/capability_read/**`。
> 基线与 verdict：新核（prokaryon）= `modules/模块i_EurekaProkaryon/`；旧核 = `opencode/packages/opencode/dist/.../opencode.exe`（零改动）。
> 模型：`deepseek-flash`（v47）。产品代码**零改动**（两个叶均为只读 + live 采样）。
> 时间：2026-11-18 19:54–21:20（本地）；资源门全程 avail ≥6011MB（1 次 `BLOCKED(resource)` 已如实登记，未写成产品红/绿）。

## 0. 叶与台账

| 叶 | 范围 | `task_id` | 第二落点 |
|---|---|---|---|
| B1 | 主线 A（工具轮次/能力上限）+ C3（子会话/嵌套） | `ses_e11713619ffec7dzrpuO3i2hrA` | `leaf_b1/FINDINGS_B1.md` + `findings_b1.json` |
| B2 | 主线 B（读面/状态语义）+ C1 + C2 | `ses_e1170e7c7ffeCSUEiRbHX3X75a` | `leaf_b2/FINDINGS_B2.md` + `findings_b2.json` |

两叶均未向下委派（无子 `task_id`）。清理：各自只按自记 PID 树 `taskkill /PID /T /F`；共享核 23336(9712)/桥 8770(28480)/Cherry 23333(19856) owner 前后一致，`forbidden_touched=false`（详见 `cleanup.json`）。

---

## 1. 三条主线结论（先给答案）

### 主线 A · 工具轮次与能力上限

**A1 是硬截断，不是软预算。** `max_tool_rounds=3 / max_model_calls=4` 在循环内以 `tool_rounds + 1 > max_tool_rounds` 判定，命中即 `_fail_model(TOOL_ROUND_LIMIT)` 直接落 `failed` 终态——**判定发生在追加 assistant/tool 事实之前**，没有"预算耗尽→让模型收尾"的降级分支。
**A2 B8 的 p50=0 是三个原因的混合，且都不是"架构做不到"：**
1. **47%（25/53）= 工具面能力缺失**：`bash` 被限定为 `^ping -n <N> 127.0.0.1$`，B8 要求 `echo step1..5` → 模型读到工具说明后**合法拒绝**并说明原因（账本存原文）。
2. **36%（19/53）= 3 轮上限截断**：26 个调了工具的会话里 19 个恰好 3 次后 `TOOL_ROUND_LIMIT`，全库 **0 个 ≥5**。
3. **记账无丢失**：`tool.call` 64 / `tool.result` 64 逐条配对；探针口径 `"tool" in type.lower()` 对 `tool.call/tool.result` 命中（排除口径假象）。
> 另：wave1「44/53 no_terminal」是**观测判决假象**——wave1 自己的 truth.db 里 **53/53 都有 `session.terminal`（max 8.17s < 探针 16s fail_fast）**。但"账本有、流没送到"本身是**真实产品缺陷**（见 A-06），两件事必须分开报。

**A3 可量化口径（同探针同口径，各 3 样本）**：旧核 `5/5/5`（100% 达成）；新核默认 `3/3/(账本 3)`，**截断 3/3，达成 0%**；注入 `EUREKA_MAX_TOOL_ROUNDS=8 EUREKA_MAX_MODEL_CALLS=9` 后 `5/5/5`、`completed` **100%**。⇒ 这是**默认配置取舍**，不是架构回退。

### 主线 B · 读面与状态语义

**B1 新核全量 `session/status` 不是语义破坏，是"契约内设计 + 成本错配"。** `http_api.py:130-154` 的 docstring 明写：返回全表、`type != "idle"` 即 busy，供 U0 直接消费；8 处消费点（桥/主进程/渲染/治理/hang guard）**全是 busy 谓词/成员判定**，新旧 busy 集合逐字相等（`b1_busy_sets_equal=true`）。真正的问题是**每次单会话 busy 判定都付全表成本**。
**B2 成本斜率**：`47.0 B/会话`、`0.0674 ms/会话`（N=4/13/53/103 实测：189/612/2492/4842 B，1.757/2.161/3.911/8.429 ms）；定向 `GET /session/{id}/state` p50 **1.739 ms / 373 B 恒定**；`GET /session?state=busy` **34 B 恒定但延迟仍 O(N)**（router 先物化全表再过滤）。交点：N=103 时全量贵 **4.85×**；**只判 1 个会话就该走定向**。
**B3 readmodel 是"未接 + 契约缺口"，不是设计上不该接。** `readmodel_contract@0 §五` 规定三端点数据源为 `rm_session/rm_message/rm_part`，实际生产读路径完全不 import readmodel（`/session`←内存 meta、`/state`←分片 RPC、`/message`←分片 RPC 失败回退账本重放）。2000 事件实测：重放 **29–31 ms / 176,000 B**，readmodel 读 **0.10–0.16 ms / 15,264 B**（≈200×/12×），但**首次投影 `catch_up` 3617 ms（逐事件 autocommit）** vs `rebuild_all` 241 ms ⇒ 直接接入会反压执行。
**B4 桥建会话残差 ~46 ms 仍未归因（UNDECIDABLE）**：已排除桥 HTTP 栈+分发（3.36 ms）、adapter+httpx（0.4 ms）、HSG（title 消融 **−11.4 ms 反证**）；剩余落在桥进程内，需桥内分段计时。

### 主线 C · 预检与终止语义

**C1 `run_start_seq` 预读是白付**：核 `/state` **已含 `run_start_seq`**（int，live 12/12），桥不采信而自算并额外预读一次 `/state`；idle 会话 6.82 ms（可忽略），但**终态会话 610 ms 且必然 503**（根因 = C2/bridge 终态形状），桥 `/state` 出口 12/12 仍 `null`；桥 prompt p50 593 ms vs 直连 42 ms。
**C2 中断快是真的，"终态不可达"是投递/观测面。** 三源对照（5 个中断样本）：live SSE 终态 **3/5**、账本 `session.terminal` **5/5**、`/state=terminal` **5/5**、live 有账本无 **0/5**；wave1 自身库 **160/160 已 prompt 会话都有 terminal**。`EUREKA_SHARD_DOWN/WinError 10048/10053` 真实存在（36/11 次）但**不是**终态缺失成因。
**C3 子会话/嵌套（静态）**：深度默认 **2**（`DEFAULT_TASK_MAX_DEPTH`，env 可覆盖），且 `task` **同步阻塞父 worker 最长 600 s**；容量 **16/片 × 8 片 ≈ 128 root 会话**（超出 409 `无空闲执行槽`）。至少 3 个未释放点：终态不释放 lease、`_sessions` 无淘汰、`task` 读 child state 异常分支不 interrupt child。

---

## 2. 发现卡总表（整合后 · 判定类型走 5 值枚举）

| ID | 机制（一行） | 判定类型 | 关键代码定位 | 可信度 |
|---|---|---|---|---|
| A-01 | 每 turn 工具轮 = 3 的**硬截断**（非软预算） | 配置未启用 | `session/execution.py:746-772`、`config.py:94-95`、`:146-153` | 高 |
| A-02 | 截断走 `failed` 终态，无"预算耗尽收尾"，模型不可知、本 turn 零文本 | 能力缺失 | `execution.py:767-772`、`:959-976`、`:1014-1042` | 高 |
| A-03 | `bash` 工具面只允许 `ping -n <n> 127.0.0.1`（`echo` 任务必然被拒） | 能力缺失 | `builtin_tools.py:49`、`:90-106`、`:237`、`:535-598` | 高 |
| A-04 | B8 p50=0 = 工具面拒绝 25 + 3 轮截断 19 + 瞬时 2；记账 0 丢失 | 能力缺失 + 配置未启用 | 同上 | 高 |
| A-05 | wave1「44/53 no_terminal」判决 = 观测假象（账本 53/53 有终态） | 器械假象 | 对照 `probe_cell.py` fail_fast vs 账本 | 高 |
| A-06 | per-session 流**真实丢帧**（账本有、流未投递；wave2 复现 2/5） | 能力缺失 | `http_api.py:749-798`、`router.py:1052-1112` | 中（根因未定） |
| A-07 | `tool_intent` 硬门：本轮文本无工具意图 ⇒ `tools=None` | 投影策略 | `execution.py:743-745`、`tool_intent.py:76-80` | 高 |
| A-08 | `aep_lease` **终态不释放**（231/231、live 7/7 全 active，0 released） | 能力缺失 | `execution.py:431`、`:476-483`、`:1014-1042`、`:1162-1176` | 高 |
| A-09 | `_sessions` 无淘汰、无会话数上限 | 能力缺失 | `execution.py:288`、`:453`、`:1453` | 中 |
| A-10 | `task` 读 child state 异常分支**不 interrupt child**（孤儿 run） | 能力缺失 | `builtin_tools.py:721-726`（对比 `:713-717`/`:741-746`） | 中 |
| A-11 | 嵌套深度默认 2 + `task` 同步阻塞父 worker ≤600 s | 配置未启用 | `builtin_tools.py:244-249`、`:664-672`、`:719-747` | 高 |
| B-01 | `session/status` 全表 = 契约内设计（供 U0 `type!=idle`），非语义破坏 | 投影策略 | `http_api.py:130-154`、`:447-450`、`router.py:1019-1044` | 高 |
| B-02 | 枚举斜率 47 B / 0.0674 ms 每会话；定向 `/state` 1.739 ms/373 B | 投影策略 | `router.py:243-360`、`:946-960` | 高 |
| B-03 | `fetch_session_busy` 实为全量拉取 + 客户端过滤（核无单会话 busy 端点） | 投影策略 | `u0_kernel_adapter.py:1792-1818`、`:1821-1843` | 高 |
| B-04 | readmodel 未接（契约 §五 要求 `rm_*`）；2000 事件重放 30 ms vs 读模型 0.15 ms，但 `catch_up` 3617 ms | 投影策略 | `router.py:1019-1044`、`:946-1016`、`readmodel_contract@0 §五` | 高 |
| B-05 | 桥 create 残差 46 ms 未归因（桥栈/HSG/adapter 已排除） | UNDECIDABLE | `u0_http_bridge.py:5214-5235` | 中 |
| B-06 | 桥 `/api/session/{sid}/state` 在**终态会话** 503 + 566–628 ms（核直连 200 + 2 ms） | 能力缺失 | `event_port.py:242-265`、`execution.py:1014-1042`、`u0_kernel_adapter.py:3026-3069`、`:4371-4412` | 高 |
| B-07 | `run_start_seq` 核已给、桥不采信而预读（终态 610 ms 且失败） | 投影策略 | `u0_http_bridge.py:4738-4809`、`:5289-5303`、`:6055-6060`；`execution.py:237-238` | 高 |
| B-08 | 中断快成立；「终态不可达」是投递面（账本 160/160、live 3/5） | 投影策略 | `execution.py:1024-1042`、`router.py:1052-1112` | 高 |
| B-09 | `/api/event?...&after_seq=-1` 是 SSE 长流非快照（当快照读会产假红） | 器械假象 | `http_api.py:472-478` | 高 |
| B-10 | 容量 16/片 × 8 片 ≈ 128 root 会话（409 `无空闲执行槽`） | 配置未启用 | `aep/pool.py`（`place()` 行号待补） | 中 |

> 逐卡完整字段（机制/语义依据/策略依据/证据/最小复现/影响/修复面/预估收益/风险）见 `leaf_b1/FINDINGS_B1.md` 与 `leaf_b2/FINDINGS_B2.md`；机器可读合并版见 `findings.json`。

---

## 3. 中层交叉校验（不采信叶自述的部分，已独立复核代码原文）

| 被校验断言 | 复核方式 | 结果 |
|---|---|---|
| 硬截断 + 错误码 | 直读 `execution.py:746-772`、`:41-43`；`test_a1_model.py:715-755` | **成立**（`TOOL_ROUND_LIMIT` 为常量，env 覆盖读自 `:146-153`） |
| `bash` ping-only + 工具白名单 6 | 直读 `builtin_tools.py:7/49/90-106/237/535-598`（`ALLOWED_TOOL_NAMES` 恰 6 个） | **成立** |
| `session/status` 全表是契约内设计 | 直读 `http_api.py:130-154`（docstring 明确"取全量…`type != idle` 即 busy"）+ `router.py:1019-1044`（`state_filter` 形参存在但被传 `None`） | **成立**；且确认"一行修"可行（`state_filter="busy"`） |
| 轻量 terminal 仅 6 字段 | 直读 `event_port.py:242-265`（`data` 恰 6 键）+ `execution.py:1024-1032` | **成立** |
| U0 侧 fail-closed 到 `TX_UNAVAILABLE` | 直读 `u0_kernel_adapter.py:2997/3026/3046/3477`（`_TERMINAL_STATE_VIEW_KEYS`/`_TERMINAL_VIEW_KEYS`/`TX_UNAVAILABLE`） | **成立**（V2 14 字段视图与 6 字段写路不齐） |
| 嵌套深度 2 | 直读 `builtin_tools.py:247` `DEFAULT_TASK_MAX_DEPTH = 2`、`:669-672` 判定 | **成立** |
| lease release 唯一调用点 | 全仓 grep `.release(`：生产侧仅 `execution.py:431`（create 失败路径）+ `:476-483` 定义 | **成立**（终态路径无 release） |
| 新旧 busy 集合相等 / 账本 160-160 | 读叶证据原始 JSON（`b1.selfcheck.json`、`wave1_ledger.json`、`aggregate_b1.json`、`c1b.selfcheck.json`）+ 本轮最终端口核对 | **成立**（三 arm 原始计数与红先证均在文件内可复算） |

**一处由中层纠正的口径（叶间不一致的收口）**：B1 把"B8 no_terminal"整卡标为 `器械假象`，B2 把同源现象标为 `投影策略`。二者不矛盾但**不可合并成一句"只是器械问题"**：**判决层**（wave1 用流侧单证据判"核缺终态"）是器械假象；**产品层**（per-session durable 流在订阅晚于落账时确实丢帧，wave2 复现 2/5）是真实缺陷。本收口包**拆成 A-05（器械假象）与 A-06（能力缺失）两卡**，并保留 A-06 的"根因未定"（游标回补 / 订阅时序 / 丢帧三选一未定）。

---

## 4. 未判定项（显式列出，不写成红绿）

1. **A-06 根因**：per-session 流丢帧的机制未定位到代码路径（游标 `after_seq` 回补 / 订阅晚于落账 / 写帧断流三选一）。缺：一次带 `after_seq` 语义的确定性故障注入 + 桥计数器对照。
2. **B-05 残差 46 ms**：桥进程内未分段计时，`UNDECIDABLE`。缺：`_handle_create_session` 各步时间戳或桥侧 profile。
3. **B-10 容量**：`aep/pool.py place()` 的 `file:line` 与自动扩片策略未逐行核（仅 409 原文实测）。
4. **A-09 / A-10**：均为静态确定、**无 live 取证**（分别缺长跑会话数/RSS 曲线；缺 `service.state` 故障注入）。
5. **A-04 路线 ③ 的契约影响**：per-run 预算若经 API 暴露 ⇒ 需 s0601；"生产 prokaryon 启动器在何处注入 EUREKA_* env"未取得唯一权威落点。
6. **`error_code` 与 public 草案错配**：`public/schema/terminal/terminal_event.schema.json:86-92` 要求 `^TX_[A-Z_]+$`，内核写 `TOOL_ROUND_LIMIT`；该 schema 自述"契约草案（V2 待批，未冻结）"⇒ **当前不可判定是否违规**，但升为公共可消费契约时须 s0601。

---

## 5. 修复面收敛（按收益/风险排序，供上层裁决；本轮不改代码）

| 顺位 | 动作 | 触碰 `public/` | 预估收益 | 风险 |
|---|---|---|---|---|
| 1 | `EUREKA_MAX_TOOL_ROUNDS/MAX_MODEL_CALLS` 生产注入（或默认 8/9） | 否 | 单 turn 多步任务 0%→100%（live 3/3） | 放大单 turn 成本与失败窗口；建议同时给 token/时长预算 |
| 2 | `_opencode_session_status` 传 `state_filter="busy"` | 否 | N=103：4842B→34B、8.43→1.74 ms | 低（依赖"缺条目=存活不明"语义的消费点需点查） |
| 3 | 修 B-06（终态形状对齐或 U0 显式降级投影） | **是（s0601 / 人类裁决）** | 桥终态读 600 ms+503 → ~5 ms+200；同时消 C1 预读失败 | 改终态写路影响事务/幂等/租约；或降级投影有 fail-open 风险 |
| 4 | 终态释放 lease（须在 `request_terminal` 之后） | 否 | 消除枯竭型泄漏，lease 表可作容量事实源 | release 早于最后一条事实会触发 `EUREKA_FENCING_STALE` |
| 5 | `task` 异常分支补 `_safe_interrupt` | 否 | 消除孤儿子会话（3 行） | 低 |
| 6 | 放开 `bash` 至受治理 shell | 否 | 恢复旧核已具备能力；B8 类测量不再被工具面污染 | 风险面放大，治理须同步（属 §4.11 需人类裁决） |
| 7 | readmodel 接入读面（先给 `catch_up` 批事务） | 契约措辞（§五） | 消息读 30 ms→0.15 ms | 高（3.6 s 首投影 + 唯一真相源仍为账本） |
| 8 | 嵌套深度 2 → 与 `rules-7-a` K1「不设上限」对齐 | 否 | 恢复多层委派 | **建议先修 4/5 再放开**；且属规则-实现口径不一致，需人类裁决 |

---

## 6. 证据索引

```
capability_read/
  FINDINGS.md / findings.json / cleanup.json          # 本收口包
  leaf_b1/FINDINGS_B1.md + findings_b1.json + cleanup_b1.json
  leaf_b1/evidence/{ledger/,arm_old_s*.json,arm_new_default_s*.json,arm_new_hi_s*.json,
                    sql_lease_new*.json,aggregate_b1.json,adapter/<run>/**,rig/**,refs/**}
  leaf_b2/FINDINGS_B2.md + findings_b2.json + cleanup_b2.json
  leaf_b2/evidence/{raw/**,probe/**,adapter/<case>/**,wave1_db/**}
  leaf_b2/logs/**                                     # 桥/核日志（B-06/B-07 逐次时间戳）
```

复跑入口（两叶一致，经 F40 唯一入口）：`python test_reports\_harness\test_entry_adapter.py --script <leaf probe> --script-arg ... --case-timeout-s 115 --whole-timeout-s 120`。
