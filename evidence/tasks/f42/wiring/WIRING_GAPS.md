# f42 7A · 接线缺口与决策（WIRING_GAPS）

> 审计中层（7A）产出。输入 = 叶A（桥/核能力）+ 叶B（TUI/MDLT）+ 中层交叉复核（真桥 8770 / 核 23336 实测 + 源码行号）。
> 读者 = 7B（接线执行）、7C（测试）、主线程、人类裁决。
> 只读审计：未重启任何进程、未发写方法、未改产品代码。证据均为 `file:line` 或实测状态码。
> 机器可读行 = `matrix.json`；人读全表 = `CAPABILITY_MATRIX.md`。

---

## 〇、先说结论（7 条）

1. **桥无 `GET /api/session`**；核有 `GET /session` 200（含 `title/parentID/created_at_ms`）。TUI 列表当前靠 SSE 索引兜底，只显示本次运行见过的会话。
2. **`/message` 历史水合是 TUI 侧缺口**：桥已返回可渲染的 text/reasoning/tool parts；TUI 无该方法、切换会话只清空。
3. **permission/question producer 在核侧缺失（不是桥缺）**；核 reply 显式 501。桥的 reply 转发路由存在但没有 ask 事件可答。
4. **F702 面 E 的替代只覆盖 question_card（source=governance_submission）**，不覆盖 permission 语义；但这条路径是**真实的、可产品化**的（`governance/submit` → SSE `u6_signal.v2.published` → submission reply），可让提问类用例真正转 PASS。
5. **models/agents/provider 全无端点**；唯一真实数据源是 prokaryon 的 provider 契约文件（`model_runner.py:249`），需桥新增只读投影或 TUI 显式试用静态表。
6. **8 BLOCKED + 1 UNDECIDABLE 是「自证缺席」用例**（断言里写死 `not_contains`/`未知命令`）。要转 PASS 必须同时「实现能力 + 改写断言」，否则只是改判据、不是通过。
7. **`pr.ime_platform` 在 ConPTY 上原理不可判**；要求「0 BLOCKED」时必须把它留在 `UNDECIDABLE`（需人类确认这一口径）。

---

## Q1 会话列表：桥无 list 路由，TUI 需要标题/时间/父子

**事实（已实测）**
- 桥 `_ROUTES` 只有 `POST /api/session`（`u0_http_bridge.py:5987`）；`_BP2_NATIVE_ROUTES` 无 list（`u0_http_bridge.py:6110-6127`）；注释明写「list 直连核（U0 消费者使用）」`u0_http_bridge.py:6109`。
- 实测：`GET http://127.0.0.1:8770/api/session` → **404**；`GET .../session` → **404**。
- 核：`GET http://127.0.0.1:23336/session` → **200** `{"sessions":[{"session_id","state","version","seq","created_at_ms","updated_at_ms","agent","executor_shard_id","terminal_reason","title","parentID","metadata"}],"next_cursor"}`（`http_api.py:690-707`）。
- TUI：`list_sessions()` 先 `GET /api/session`，失败回落 `GET /session`（`bridge/client.rs:201-204`）；两者在桥 base 均 404 → `app.rs:560` 回落 `view.sessions`（SSE `session.created/updated/deleted` 索引，`event_adapter.rs:90-99,418-458`）。
- 因此 `dg.sessions_list`（`recipes/dialog.yaml:38-44`，`bridge: "real"`）当前 PASS 只证明「本次运行见过的会话」；**历史/他处会话不出现**。

**选项**
| 选项 | 改动 | owner | 最小改动量 | 风险 |
|---|---|---|---|---|
| **(a) 桥加 `GET /api/session` 代理核 `/session`** | `u0_http_bridge.py` 的 `_BP2_NATIVE_ROUTES` 追加 1 条 + handler 透传（add-only，冻结 42 表不动） | **U0 / F702 支线**（f42 J5 明禁写 F702 面，含 `u0_http_bridge.py`） | ~20–40 行（1 regex + 1 handler；TUI `parse_sessions` 已能解析顶层 `sessions[]` 与 `session_id`） | 需跨支线协同（§4.15/TSL）；桥侧测试 `test_u0_gb2_endpoints.py:371` 断言 BP2==8 与当前 11 不同步，须 owner 同步 |
| (b) TUI 读 `/healthz.kernelBaseUrl` 直连核 `/session` | TUI 新增第二 base | TUI（7B） | ~30 行 | **违反 f42 J1/J4**（业务一律走桥、TUI 只认 bridge_url）；形成第二真相入口；不推荐 |
| (c) TUI 用 `/api/session/active` + 别处取标题 | TUI | TUI | ~20 行 | `/api/session/active` 仅返回 busy `session_ids`（实测 `[]`），**无标题/时间/父子**；不满足 |

**推荐：(a)**。若 U0 支线短期不可动：**仅在人类显式批准边界例外时**用 (b) 作临时；默认不做 (c)。
**影响用例**：`dg.sessions_list`、`DG-090/092/098`、`SS-013`（水合需要选会话）、`CH-024`（子会话树）。

---

## Q2 历史水合：`/message` 结构是否满足 TUI 渲染？缺口在哪？

**事实**
- 桥 `GET /api/session/{sid}/message` 实测 **200**：
  - legacy（无参）：`{"data":[{"id","type":"assistant","time","content":[{"type":"text","text","id","messageID"}],"seq","role"}]}`（`u0_http_bridge.py:7126`）。
  - native（带 `?after_seq&limit`）：`{"data":{"session_id","messages":[{"message_id","role","seq","created_at_ms","parts":[{"part_id","type","data"}]}],"next_cursor"}}`（`u0_http_bridge.py:7313`）。
- 投影覆盖 `text / reasoning / tool / step-start / step-finish`，未知类型丢弃（`u0_kernel_adapter.py:1881-1987,2009-2098`）。
- TUI 渲染模型 = `PartKind::{Assistant, Reasoning, Tool}`（`event_adapter.rs:736-787`）。

**结论：后端结构足够**；缺口全在 TUI 侧：
| # | 缺口 | 证据 | 修法 |
|---|---|---|---|
| g1 | 无 `/message` 客户端方法 | `bridge/client.rs` 无；`app.rs:646` 仅清空 | 新增 `fetch_messages(sid, after_seq, limit)` |
| g2 | native part → TUI Part 映射 | part 为 `{part_id,type,data}`；TUI 消费 `PartKind` | 新增适配函数（text/reasoning/tool） |
| g3 | 水合 vs 实时帧去重/合并 | 无 watermark；`event_adapter.rs:266-289` 仅短快照守卫 | 以 `message_id/seq` 去重；空不得覆盖非空；水合期增量优先（SS-021/022/023） |
| g4 | 水合后滚到底 | `app.rs:619` 有 jump_bottom，但水合路径未接 | 水合完成调 `jump_bottom()`（SS-013） |

**推荐**：TUI-only 修复，不改后端。**影响**：`SS-013`（挡用）、`SS-021/022/023`（子项）。

---

## Q3 permission / question：producer 缺失是核缺还是桥缺？F702 替代是否可用？

**定性：核缺（producer），桥不背锅。**
- 核事件常量全集无 permission/question：`readmodel/projector.py:101-117`。
- 核 reply 别名**显式 fail-closed 501**：`http_api.py:584-591` + `_handle_capability_missing` `http_api.py:838-848`（`EUREKA_CAPABILITY_MISSING`）。
- 桥期待核产出 `permission.asked`（`u0_kernel_adapter.py:2725-2750`，调用点 `:3362`）；U1 只落裁决账（`u3_control_plane_gate.py:702-755`），U6 只产 `question_card/awaiting_human/notification/governance_status`（`u6_human_signal_gateway.py:57-75`）。全链无 permission/question producer。
- 桥 SSE 注入 U6 信号 `{"type":"u6_signal.v2.published","data":<UiSignal>}`（`u0_http_bridge.py:3402-3406`）。
- TUI 只按类型串含 `permission|question` 消费（`event_adapter.rs:142-146,460-493`）→ `u6_signal.v2.published` **不命中**，落兜底文本（`event_adapter.rs:504-544`）。
- `question_card` payload 契约：`source=governance_submission → {source, question(submission_id)}`；`source=permission_ask → {source, request_id(per_ 前缀), question}`（`u6_human_signal_gateway.py:121-139`）。

**F702 面 E 替代能力**
| 能力 | 现状 | 证据 |
|---|---|---|
| `POST /api/governance/submit` → `question_card` → SSE | **真实可用** | `u0_http_bridge.py:6007,7418`；`u0_governance_consumer.py:1540-1565`；`_publish_question_card_signal` `u0_governance_consumer.py:1431` |
| 人类回执 | **可用** | `POST /api/governance/submission/{sid}/reply` body `{decision: allow\|deny, rationale?, question_id?}` `u0_http_bridge.py:6009,7507` |
| 由 agent 发起 | **可用** | prokaryon 内置 `governance_submit` tool `builtin_tools.py:163,908,1030` |
| permission_ask 分形 | **空**（依赖核 `permission.asked`） | `u0_governance_consumer.py:1502-1554` |
| `/api/u6/signal` 注入 question_card | **不可**（白名单仅 `notification(root_pacing)`） | `u0_http_bridge.py:7920+` |

**产品侧可行实现（不使用 BLOCKED 搪塞）**
1. **TUI 消费 `u6_signal.v2.published`**：`signal_type=question_card` → `PendingDecision`；`source=governance_submission` 时用 `question.submission_id` 寻址。（TUI `event_adapter.rs` + `app.rs`）
2. **TUI 增加 submission 回执传输**：`POST /api/governance/submission/{sid}/reply` `{decision, rationale, question_id}`；`permission_ask` 卡按 `request_id` 路由到既有 `reply_permission`（若未来核有 producer）。
3. **MDLT 驱动真实卡**：用**真实** `POST /api/governance/submit`（例如 `advisory` / `GN-004`）产生 `question_card`（不是 replay 假帧），TUI 展示 → 回执 → 校验。这条路径**不依赖核 permission producer**。
4. **纯 permission 语义**仍有语义差（`once/always/reject` vs `allow/deny`）。二选一（**人类裁决 HD1**）：
   - (i) **语义重标**：把 permission 类审批统一呈现为 question_card 审批，改判据；无需核改动（推荐，成本最低）。
   - (ii) **核侧实现 permission producer + reply**：内核支线，成本高、跨支线协同、还要修 501。
5. **只读展示 + 明确禁用**：仅在人类接受判据改动时作为兜底；与「全部转 PASS」目标冲突，不推荐。

**推荐**：先落 1+2+3；permission 语义按 HD1 选 (i) 或 (ii)。

---

## Q4 models / agents / provider：真实数据源在哪？无源最小方案

**事实**
- 桥与核**均无** `/config`、`/app`、`/models`、`/model`、`/provider`、`/agents` 等枚举端点：18 条实测全 **404**（桥 `u0_http_bridge.py:6358`；核 `http_api.py:722`）。
- 核 `GET /settings` 仅分片配置 + telemetry（`http_api.py:594-602`），**无模型/provider 清单**。
- 真实来源是 **prokaryon 的 provider 契约文件**：`_load_provider_contract`（`session/model_runner.py:249`）；模型只作为创建会话的**输入**（`http_api.py:100-126`）。
- TUI：创建会话硬编码 `agent:"eureka"`（`client.rs:140`）；模型名仅来自 SSE delta 字段（`event_adapter.rs:291-293`）。无选择器。

**选项**
| 选项 | 内容 | owner | 风险 |
|---|---|---|---|
| **(a) 桥只读目录投影** | `GET /api/models`、`/api/agents`、`/api/providers` 从 provider 契约读（只出 id/name，**绝不出 key**） | U0/F702（协调） | 需脱敏；契约文件路径/形状耦合 |
| (b) TUI 显式试用静态表 | 硬编码但**明确标注 trial**，只用于让对话框可达 | TUI（7B） | 非真实数据；用户可见误导；需文档标注 |
| (c) 改判据 / 砍范围 | 把 DG-120/130/110/140 降级 | 人类 | 需批准；与「全通过」口径冲突 |

**推荐**：(a) 优先；(b) 作为本周期无 U0 支援时的**显式试用兜底**；不选 (c)。
**影响**：`DG-120`、`DG-130`、`DG-110`、`DG-140`；`w5.models_blocked_phase2`、`w5.model_variant_blocked_phase2`、`w5.provider_agent_blocked_phase2`。

---

## Q5 8 个 BLOCKED（+1 UNDECIDABLE）逐条：接什么源能转 PASS

> 关键：这些用例是**自证缺席**（`expected: BLOCKED` + `blocked_if` + `not_contains`/`未知命令`）。「转 PASS」= 实现能力 **且** 改写 `expected/assertions`。只改断言 = 改判据，不是通过。

| # | case（recipe:line） | 依赖 | 转 PASS 路径 | 产品该做? | 需人类裁决 |
|---|---|---|---|---|---|
| 1 | `ss.phase2_permission_blocked`（`stream_sync.yaml:38`） | 核 `permission.asked` + reply 非 501 | 核 producer（HD1-ii）；或语义重标为 question_card 审批（HD1-i） | 是 | **HD1** |
| 2 | `ss.phase2_question_blocked`（`stream_sync_w2.yaml:431`） | 核 `question.asked` + reply | U6 `question_card`（governance_submission）→ TUI 消费 + submission reply（真实路径） | 是 | 否（按 Q3-1/2/3） |
| 3 | `dg.permission_question_blocked`（`dialog.yaml:49`） | 同 1+2 | 同 1/2 | 是 | **HD1** |
| 4 | `ch.b_permission_count_blocked`（`chrome_w4_b.yaml:186`） | permission producer + 有序 pending 列表 + footer 计数 | permission 源 + `view.pending` 改有序列表 + `layout.rs:462-534` 加计数 | 是（非核心阻断） | **HD1**（permission 语义） |
| 5 | `pr.at_completion_blocked`（`prompt.yaml:425`） | fs/agent/reference/MCP 候选源 + `@` 触发 | 桥 `/api/complete?prefix=` 或 TUI 本地文件扫描 + `layout.rs:1401` 弹窗 | 是 | **HD5**（源选择） |
| 6 | `w5.models_blocked_phase2`（`dialog_w5_b.yaml:132`） | 模型目录源 | 桥 `/api/models` 或试用静态表 + `/models` 对话框 | 是 | **HD3** |
| 7 | `w5.model_variant_blocked_phase2`（`dialog_w5_b.yaml:154`） | 变体源 | 同 6 | 是 | **HD3** |
| 8 | `w5.provider_agent_blocked_phase2`（`dialog_w5_b.yaml:176`） | agent/provider 源 | 同 6（`/agents`、`/connect`） | 是 | **HD3** |
| 9 | `pr.ime_platform`（`prompt.yaml:354`，UNDECIDABLE） | crossterm Composition + 真实 IME 宿主 | ConPTY **原理不可判**；接线 `layout.rs:1021-1046` 后仍需真实 IME 判 | 接线 yes / 本平台不可判 | **HD2**（接受 UNDECIDABLE） |

**17 个 P0 缺口**（FINAL §二）：14 Phase2 + 3 非 Phase2；**仅 `SS-013 / SS-053 / SS-055` 挡用**；其余不挡。逐条映射见 `_leafB_tui_mdlt.md §五`。

---

## Q6 通道 A 覆盖：接线后必须新增哪些单测（供 7C 直接用）

> 已有 22 条建议见 `_leafB_tui_mdlt.md §六`（A1–A7 / B1–B8 / C1–C7）。下面是**接线后按端点/事件新增或改写**的补充，全部须**红先证两跑**（rules-MDLT §五）。

### D. 端点/契约级（随接线新增）
| # | 端点/事件 | 测试对象 | 断言点 | 目标 |
|---|---|---|---|---|
| D1 | `GET /api/session`（新代理） | bridge handler | 200；顶层 `sessions[]`；字段 `session_id/title/parentID/created_at_ms` 透传；核不可用 → 显式错误非空表 | `u0_http_bridge.py`（owner） |
| D2 | `GET /api/session/{sid}/message` | `fetch_messages` + 水合合并 | legacy/native 双形解析；空不覆盖非空；`message_id/seq` 去重；水合后滚底 | `client.rs` / `app.rs` |
| D3 | `u6_signal.v2.published` → `PendingDecision` | `event_adapter` | `question_card` 设 pending；`source/submission_id/request_id` 正确映射；`permission` 子串分支不回归 | `event_adapter.rs` |
| D4 | `POST /api/governance/submission/{sid}/reply` | `submit_decision` | body `{decision,rationale,question_id}`；非 allow/deny → Err；成功后清 pending | `client.rs` / `app.rs` |
| D5 | `GET /api/models` `/api/agents` `/api/providers`（若落） | catalogue 解析 | 只出 id/name；**断言不含 key/secret**；空表显式 | `client.rs`（+ bridge owner） |
| D6 | `POST /api/session/{sid}/interrupt`（若接） | `interrupt_session` | 发请求 + 本地 suppressed 协同；失败可见 | `client.rs` / `app.rs` |

### E. MDLT（通道 B）改写
- 8 个 BLOCKED 用例：能力落地后，把 `expected: BLOCKED` 改为行为断言（例：`ss.phase2_question_blocked` → 真实 `governance/submit` 触发卡 → TUI 显示 → 回执 → 卡消失）。
- 新增 real-bridge 用例时**不得带 `replay:` 键**（`harness/runner.py:167-171`：有 `replay` 就起假桥；无则用 `resolve_bridge` → `REAL_BRIDGE=8770` / `--bridge`）。
- `pr.ime_platform` 保持 `UNDECIDABLE(platform)`，不改为 PASS。

---

## 待人类裁决清单（逐条给选项）

| # | 事项 | 选项 | 推荐 |
|---|---|---|---|
| **HD1** | permission 语义如何落地 | (i) 统一用 question_card 审批并改判据；(ii) 核侧实现 permission producer+reply | (i) |
| **HD2** | `pr.ime_platform` 是否接受 `UNDECIDABLE`（而非 BLOCKED） | 接受 / 不接受（则需真实 IME 宿主另测） | 接受 |
| **HD3** | models/agents/provider 数据源 | (a) 桥只读目录；(b) TUI 静态试用表；(c) 砍范围 | (a)，无 U0 则 (b) |
| **HD4** | 是否授权 U0 支线改 `u0_http_bridge.py`（list 代理 + catalogue） | 授权并走 TSL 协同 / 不授权（则 TUI 走边界例外 (b)） | 授权 |
| **HD5** | `@` 补全数据源 | 桥 `/api/complete` / TUI 本地文件扫描 | 桥（与 GUI 一致） |
| **HD6** | 任一 BLOCKED 若判「产品不该实现」 | 改判据（列出 id）/ 保持实现 | 逐条议 |

---

## 残差 / 当前不可判定

1. 核 `/api/event` 直连采样 `OSError`（PARTIAL）；桥同源流 OK。取证：改用核 `/event` 或延长连接重采。
2. 写方法（POST/PATCH/DELETE）未实打，仅代码核对；7C 在受控窗口内实打。
3. `u6_signal.v2.published` 的 TUI 消费缺失是**代码级**结论，未做真实 UI 注入；取证：真实 `governance/submit` 触发后观察 transcript。
4. 桥侧 `test_u0_gb2_endpoints.py:371` 的 BP2==8 断言与当前 11 条不同步（旁证，owner 修）。
5. `pr.ime_platform` 平台不可判（ConPTY）。
6. 本审计未读 `opencode.json`、未打印任何密钥；provider 契约的可用清单属 `当前不可判定`（需部署配置，`model_runner.py:249`）。
