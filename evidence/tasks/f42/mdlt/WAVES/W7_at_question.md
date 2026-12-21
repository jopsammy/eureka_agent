# W7 · W8 判据补全：governance question_card 真链路 + `@` 补全（7F-2 叶 · 只写 recipe）

> 支线 = f42 · 7F-2 **叶**（判据补全）。人类 2026-11-27 裁决：**弃用 8774 mock 的 `POST /api/u6/signal` 注入**，改走**真实产品路径**；`@` 补全已实现（`src/completion/`，257 tests）需新增机测案。
> 写面 = `test_reports/f42/mdlt/recipes/**`（仅新增）+ `test_reports/f42/mdlt/WAVES/W7_*`。**本叶不跑 live**（不启 TUI / 不碰 8770 / 不改产品代码 / 不改旧 recipe / 不打印密钥）；正式全量重跑交 **7F-3**。
> 脚本纪律：本叶脚本（仅 YAML 结构自检）内建代码级时间墙，使用 `test_reports/f42/_harness/deadline.py`（单步 ≤30s / 单案 ≤120s / 整轮 ≤300s）。

## 一、为什么弃用 u6 注入（问题 → 裁决 → 真实路径）

| 项 | 证据 | 结论 |
|---|---|---|
| 真实桥的 `POST /api/u6/signal` 是**受限注入**端点 | `u0_http_bridge.py:8144-8186`；白名单判定 `signal_type != "notification" or payload.kind != "root_pacing"` → 拒绝（`:8183`） | question_card **不能**经 u6 注入；**不放开白名单**（需改产品） |
| W7 7E-2 用 8774 mock 顶替该端点 | `recipes/dialog_w7_question_chain.yaml` + `WAVES/W7_perm_question_models.md §六-1` | 只测到「SSE→卡片→回执」半段，**producer 段是 mock** |
| 真实 producer 存在且是**治理上交** | `u0_governance_consumer.py:1767-1845`（`submit_governance`）→ `:1809-1811` `_publish_question_card_signal(source="governance_submission")` | 走 `POST /api/governance/submit` 即可由**真实** consumer 发出 question_card |
| 发布形态 | `_publish_question_card_signal` `:1457-1499`：`signal_type=question_card`、`payload.source=governance_submission`、`payload.question` 含 `submission_id` | 与 TUI 消费口径一致 |
| TUI 只认 `governance_submission` 源 | `bridge/event_adapter.rs:647-703`（`source != "governance_submission"` → drop；缺 `submission_id` → drop） | 真实源正好匹配 |
| u6 信号先于会话作用域处理 | `event_adapter.rs:220-226`（`apply_u6_signal` 在 session scoping 之前） | 无会话/合成会话也可弹卡 |
| SSE 全局回落 | `u0_http_bridge.py:2857-2865`（定向无订阅→回落到 `""` 全局 sink）；TUI 订阅 `/api/event`（无 session_id）`client.rs:350` | 合成 session_id 也能送达 TUI |

## 二、真实路径与字段依据（file:line）

链路：`POST /api/governance/submit` → Madoka 校验/组装 → U6 publish → `u6_signal.v2.published` SSE → TUI「治理问询」卡 → `POST /api/governance/submission/{sid}/reply` → `GET .../status`。

| 环节 | 证据 | 关键事实 |
|---|---|---|
| submit 端点 | `u0_http_bridge.py:7642`（`_handle_governance_submit`） | 读 body；**先 pop 顶层 `session_id`**（`:7658-7663`），缺则拒（匿名请示）；`wait` 语义见 `:7643-7657`；`wait=false` 立即返回受理 |
| 信封校验 | `madoka_orchestrator.py:147`（`validate_submission`）+ `public/config_template/governance_submission.schema.json` | `required = [submission_type, submission_id, initiator, target, what, why, excluded_alternatives]`（schema `:8-16`） |
| contract 专属约束 | schema `:96-121`（`contract` payload 必填）；`u0_governance_consumer.py:1717` `_validate_contract_target_domain` | `contract.target` 必须落在 `public/{schema,interface_stub,config_template}`；**本 recipe 不用 contract** |
| 是否弹卡 | `madoka_orchestrator.py:277-320`（`is_human_review_required`） | `contract` 恒 True（非疯狂档）；`advisory` 未带 `skip_human_review=true` 且**非疯狂档** → True（弹卡）；**疯狂档** → False（不弹卡） |
| 组装请示 | `madoka_orchestrator.py:191-272`（`build_submission_question`） | `context_summary = "治理上交[{type}]：{target} —— 改了什么：{what}；为什么：{why}"`；options = `批准（…）` / `拒绝并告知理由` |
| 发布 question_card | `u0_governance_consumer.py:1457-1499` | `signal_type=question_card`、`level=L3`、`payload.source=governance_submission`、`payload.question.submission_id=...` |
| SSE 定向/回落 | `u0_http_bridge.py:2836-2888` | 有会话 sink 定向；无则回落 `""` 全局 sink；再无则入待投队列 |
| TUI 渲染 | `ui/layout.rs:573-616` | 边框标题 `治理问询 #<short question_id>`；正文 `context_summary`；选项 ` · {label}`；footer `裁决: [a/1] 通过   [d/2] 否决   [r] 稍后` |
| TUI 按键 | `ui/layout.rs:1345-1362` | `a/1`→allow，`d/2`→deny，`r`→仅清 pending（无回执）；仅 root 面注册 |
| TUI 回执 | `app.rs:1218-1249` + `bridge/client.rs:192-209` | allow/deny → `POST /api/governance/submission/{sid}/reply` body `{decision, rationale?, question_id?}`；2xx → modal `裁决已提交: 通过/否决` |
| 回执端点 | `u0_http_bridge.py:7731-7760`（`_handle_submission_reply`） | `decision ∈ {allow,deny}`；`governance_resolve_submission_decision(sid, decision, rationale)` |
| 裁决分流 | `u0_governance_consumer.py:1986-2072` | `advisory` 悬空 allow → `verdict=record` → `store.finalize_record`（`:2044-2055`）→ `execution_succeeded`；deny → `rejected` |
| 账本状态机 | `submission_store.py:18-42 / :115-152` | `accepted→submitted→awaiting_human→decision_approved→execution_succeeded`；deny→`rejected`；终态集 `{rejected, execution_succeeded, execution_failed}` |
| status 查询 | `u0_http_bridge.py:7762`（`_handle_submission_status`）→ `query_submission_status` `:2126` | 返回账本投影（含 `status`） |

### 2.1 真实 submit 请求样例（advisory 悬空 · 安全：allow 不写 public/、不拉治理族）

```http
POST http://127.0.0.1:8770/api/governance/submit
Content-Type: application/json

{
  "session_id": "ses_f42w8_allow_probe",
  "submission_type": "advisory",
  "submission_id": "f42-w8-allow-20261127-001",
  "initiator": "f42-w8",
  "target": "W8 governance question allow (真链路)",
  "what": "MDLT 真链路：提交 advisory 上交触发 question_card（allow 分支）",
  "why": "验证 submit→U6→SSE→TUI→reply→status 全链，且不写 public/、不拉起治理族",
  "excluded_alternatives": ["mock 8774 u6 注入：已弃用（真实桥 u6 白名单仅 notification(root_pacing)）"],
  "wait": false
}
```

- 顶层 `session_id` 由桥先 pop（`u0_http_bridge.py:7661-7663`），不进入 schema 校验；其余字段必须过 schema。
- 省略 `advisory` 字段 = 悬空（`advisory_payload` 非必填，`bind_agent` 缺省=悬空；schema `:87-90,122-133`）。
- **响应**（`_send_success` 包 `{"data": ...}`，`u0_http_bridge.py:6455-6462`）：

```json
{"data": {"ok": true, "message": "上交已提交，等待人类裁决", "wait": false,
          "submission_id": "f42-w8-allow-20261127-001", "status": "awaiting_human", "...": "..."}}
```

- **回执**（TUI 按键后由 TUI 发）：`POST /api/governance/submission/{sid}/reply` body `{"decision":"allow","question_id":"<card qid>"}`。
- **状态**：`GET /api/governance/submission/{sid}/status` → `{"data": {"status": "awaiting_human"|"execution_succeeded"|"rejected", ...}}`。

PowerShell 造数示例（7F-3 用；本叶不执行）：

```powershell
$body = @{ session_id="ses_f42w8_allow_probe"; submission_type="advisory";
  submission_id="f42-w8-allow-20261127-001"; initiator="f42-w8";
  target="W8 governance question allow (真链路)"; what="..."; why="...";
  excluded_alternatives=@("mock 8774 u6 注入：已弃用"); wait=$false } | ConvertTo-Json -Depth 6
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8770/api/governance/submit" `
  -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body))
```

## 三、新增 recipe 与断言要点

### 3.1 `recipes/dialog_w8_question_governance.yaml`（recipe_id 复用 `f42_tui_dialog` v1.0.0）

| case | 驱动 | 断言（功能 / 显示 / 反馈） | 回执/状态 |
|---|---|---|---|
| `w8.question_governance_allow` | seed advisory → 等卡 → 按 `a` | `治理问询` + `治理上交[advisory]` + `批准` + `拒绝并告知理由` + `[a/1] 通过`/`[d/2] 否决`/`[r] 稍后`；按 `a` 后 `裁决已提交: 通过`，卡消失，无 `裁决提交失败` | reply allow → `/status=execution_succeeded` |
| `w8.question_governance_deny` | seed advisory → 等卡 → 按 `2` | 卡锚点齐；按数字别名 `2` 后 `裁决已提交: 否决`，卡消失 | reply deny → `/status=rejected` |
| `w8.question_governance_dismiss` | seed advisory → 等卡 → 按 `r` | 卡锚点齐；按 `r` 后卡消失；**无** `裁决已提交`/`裁决提交失败` | **无回执** → `/status=awaiting_human` |

> `seed` / `receipt_expect` / `expected.undecidable_fallback` 是**给 7F-3 驱动读取的元数据**（runner 忽略未知键）；TUI 断言仍由 `harness/runner.py` 直接执行。
> 产卡时序：驱动须在 **SSE 客户端已连接**后 POST（轮询 `GET :8770/healthz` 的 `bridgeCounters`），否则事件入 `session_id` 待投队列、全局 sink 不补投。

### 3.2 `recipes/prompt_w8_at_complete.yaml`（recipe_id 复用 `f42_tui_prompt` v1.0.0）

实现依据：`src/completion/mod.rs:33-72`、`app.rs:497-570 / 1128-1134`、`ui/layout.rs:788-848,416-424`。

| case | 断言要点 | 语义 |
|---|---|---|
| `w8.at_trigger_candidates` | `命令面板` + `项` + `zebra.txt` + `> zebra.txt`（选中）+ `› @zebra` | PR-057/058 触发候选与排序 |
| `w8.at_select_enter_insert` | Down 后 `> zebra_long_name.txt`；Enter 后 `› @zebra_long_name.txt`，面板消失 | PR-059/060/064 ↑↓ 选择 + 插入相对路径 |
| `w8.at_escape_no_insert` | Esc 后 `› @zebra` 保留、无 `zebra_long_name.txt`、无 `命令面板` | PR-062 Esc 不插入 |
| `w8.at_whitespace_quote` | 候选 `my file.rs`；Enter 后 `@"my file.rs"`（双引号转义） | 空格路径转义 |
| `w8.at_cjk_path` | 候选 `文档/说明.md`；Enter 后 `@文档/说明.md`，无 U+FFFD | CJK 路径不丢不变 |
| `w8.at_disabled_env` | `EUREKA_TUI_AT_COMPLETE=0`：`› @zebra` 在、无 `命令面板` | 开关生效 |
| `w8.at_plain_enter_submits` | 输入 `hello world` 有 `› hello world`；Enter 后回显消失、无面板 | 普通 Enter 提交不受影响 |

> **CWD 夹具契约**：`@` 索引根 = TUI 进程 CWD（`app.rs:218-231`）。7F-3 必须建夹具目录（`zebra.txt` / `zebra_long_name.txt` / `alpha.txt` / `my file.rs` / `文档/说明.md`）并用 `test_entry_adapter.py --cwd <fixture>` 起 TUI；否则候选来自仓库根、非确定 → `BLOCKED`。
> 排序确定性：`zebra.txt`=118 > `zebra_long_name.txt`=117（长度罚分），故第二项恒为后者（`index.rs:198-246`）。

## 四、预期四值（冻结，不得压扁）

| 值 | 触发条件（本批） |
|---|---|
| `PASS` | P0 前置成立 + 器械自检成立 + 全部断言满足（卡锚点齐 + 回执 modal 对应 decision + `/status` 命中 `status_after`） |
| `FAIL` | 器械自检成立，但某断言不满足（卡出现却选项/标题/按键行缺失；modal 与 decision 相反；`/status` ≠ 期望终态） |
| `BLOCKED` | 未进入被测路径：8770 不可达 / madoka off（submit 503）/ submit 返回 `ok=false`（schema 或 domain 拒收）/ **疯狂档**（`execution_succeeded` 自动批准且无 `awaiting_human`，无卡可测）/ `@` 夹具未就位 |
| `UNDECIDABLE` | 器械自检不成立：无 PTY 输出 / 用例超时 / **`UNDECIDABLE(producer)`** = submit 成功且 `/status=awaiting_human`，但卡在 `wait_card_ms` 内未渲染（producer→SSE→TUI 未达） |

> 明确纪律：**producer 未送达 = `UNDECIDABLE(producer)`，不得写 `PASS`**；`BLOCKED`/`UNDECIDABLE` 不得写成产品红绿。

## 五、红先证口径（反事实；本叶不跑，交 7F-3）

每个 case 附 `red_first` 元数据：RED 双子把被断言的标题/选项/插入文本改成**不存在的 `__RED__` 后缀**（或 dismiss 断言禁止出现的 `裁决已提交`），RED **必须 FAIL**，GREEN **必须 PASS**，两者同时成立才算判据非恒真（两跑制）。

## 六、风险与诚实边界

1. **疯狂档无卡**：`is_human_review_required` 在疯狂档恒 False（`madoka_orchestrator.py:307-320`），allow 自动批准 → 无 `awaiting_human` → `BLOCKED(mode_madness)`，非产品缺陷。
2. **造数时序**：必须在 TUI SSE 已连接后 POST；否则事件入 `session_id` 待投队列而全局 sink 不补投（`u0_http_bridge.py:2857-2879`）。驱动须轮询 `/healthz` 的 SSE 计数（有界 ≤8s）。
3. **真实桥不可拦截回执路径**：W7 mock 能断言「精确命中 `/submission/{sid}/reply`」；真实桥下等价证据 = TUI modal（仅 `reply_submission` 2xx 才开）+ `/status` 终态迁移。**弱于 mock 的精确路径断言**，如实标注；可选辅证 = 桥访问日志 grep。
4. **advisory allow 的 push**：`_push_advisory_record_outcome` 会向发起会话推一条回传（`u0_governance_consumer.py:2075-2123`）；用合成 `session_id`（不存在）使其 404 降级，避免污染真实用户会话。
5. **长标题裁切**：卡片宽 clamp 24–72（`ui/layout.rs:575`），`context_summary` 可能被横向裁切；断言只取前缀 `治理上交[advisory]`。
6. **`@` 依赖 CWD 夹具与索引预热**：未设 `--cwd` 或索引未就绪 → 候选不确定/为空；驱动须有界重观测，不得以空面板判 PASS。
7. **本叶未跑 live**：以上为判据与结构；真绿由 7F-3 全量重跑产出（`--mdlt-gate hard` + manifest `f42_tui_dialog` / `f42_tui_prompt` v1.0.0）。

## 七、产物

| 项 | 路径 |
|---|---|
| governance question 真链路 recipe（3 案） | `recipes/dialog_w8_question_governance.yaml` |
| `@` 补全 recipe（7 案） | `recipes/prompt_w8_at_complete.yaml` |
| 本档 | `WAVES/W7_at_question.md` |
| YAML 结构自检（带墙） | `WAVES/W7_w8_yaml_selfcheck.py` + `WAVES/W7_w8_yaml_selfcheck.json` |
