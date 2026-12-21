# MDLT 收口 · R76-A（dev-78）· 2026-11-20 20:48 CST

> 定性：通道 B（MDLT）单案正式执行；唯一入口 `test_reports/_harness/test_entry_adapter.py`（经 `.opencode/skills/mdlt-machinery/scripts/mdlt_runner.py`，缺省 `--mdlt-gate hard`）。
> 四值不压扁；`rc` 不作四值；`needle>0` 不作绿证。

## 0. 声明

| 项 | 值 |
|---|---|
| instanceTag / offset | `dev-78` / 78 |
| `recipe_id` | `eureka_toggle_live` |
| `recipe_version` | `1.0.0`（与 `references/recipes.yaml` 逐字一致） |
| manifest | `.opencode/skills/mdlt-machinery/references/manifests/eureka_toggle_live.md` |
| 闸门 | `hard`（`manifest_validation.ok=true`, `recipe_hit=true`, `phases=[P0,P1,P2,P3]`） |
| runbook | `1.2.0`（`source=runbook_head`） |
| 证据目录 | 本目录（run-scoped 唯一；`evidence_dir_policy.first_use=true`） |
| 通道 | `MDLT` |

复算命令（本次实际执行）：

```powershell
python .opencode\skills\mdlt-machinery\scripts\mdlt_runner.py --recipe eureka_toggle_live ^
  --script test_reports\f41\adoption\scripts\mdlt_toggle_case.py ^
  --script-arg=--case-id --script-arg=R76-A --script-arg=--offset --script-arg=78 ^
  --case-id R76-A --case-timeout-s 120 --whole-timeout-s 120 --runbook-version= ^
  --evidence-dir test_reports\f41\accept78\run-20261120T124830Z ^
  --json-out test_reports\f41\accept78\run-20261120T124830Z\summary.json
```

## 1. P0 preflight（六项全 true → PASS）

| check | 值 |
|---|---|
| `target_identity` | true（13 项子断言全 true：runtime/parent 端口一致、vite/cdp/api owner 齐、api owner = runtime pid 36972、owner 属本实例、instance pid alive） |
| `port_reconcile` | true（`runtime_ports_api=23411` = `renderer_apiServerActualPort=23411` = `main_getStatus_cache_port=23411` = `actual_listen_port=23411`，owner `[36972]`） |
| `agent_api` | true（`/health`=200，`/v1/agents`=200，`auth_header_sent=true`，agents_count=1） |
| `route_agents` | true（真实 UI 读回；before `hash="#/"` + `ui_reachable=true`，P2 终态要求 `#/agents` 已另行满足） |
| `provider_model_input` | true（apiKey present；`deepseekapi.md` modelid=`deepseek-flash`；eureka agent 1；`effective_model=deepseek-flash`；textarea=2；send enabled=1；输入口探针 `value_len=1/send_enabled_after=1/cleared`） |
| `resource` | true（`free_mb=10525`，`probe_rss_mb=46.4`） |

before 状态三项齐备：`madokaEnabled=false`、`switch_state="chatbox"`、`switch_phase="idle"`、`hash="#/"`、`toast_error=0`。

## 2. P1 drive（真实 UI 动作 + 真实注入）

- 动作：`[data-madoka-switch]` 内 `span[role=switch]` **真实点击**（`found=true`，`method=inner.click`）；`off → on` **状态差分 observed=true，耗时 6.65s**；终态 `switch_state="eureka" / phase="idle" / madoka=true / hash="#/agents"`。
- 会话：真实点击「添加会话」（`method=clicked_add_session`），避免 composer Enter 被吞。
- 注入：JS focus + `Input.insertText` + 三帧 Enter（无 store/localStorage 伪造）；`found=true`, `readback=true`；needle `GD-W22-A-204847`。

## 3. P2 judge（逐环 + 独立复算）

| 环 | 判据 | 实测 |
|---|---|---|
| 注入环 | UI 回读 + 核侧 needle | readback=true；`message.user` 含 needle（truth DB rowid 3056） |
| 模型环 | `message.assistant.http_status==200` 且 `model==deepseek-flash` | 200 / `deepseek-flash` / latency 644ms / text `ok` / `tool_calls=[]` / `ttft_ms=607` |
| 终态环 | `session.terminal` | `reason="completed"`（terminal_seq=5） |
| 会话环 | 新建会话 | `ses_55dxn2m5vzkdfsmvvtgvenj2`（`session.created.model_id=deepseek-flash`） |
| 器械自检 | ≥1 类发生性成立 | `port_owner=true, ui_action_diff=true, kernel_needle=true` |
| 红先证 | RED=AssertionError / GREEN 通过 | `red_first.ok=true` |
| 终态 UI | madoka / route / phase / input | `true` / `#/agents` / `idle`+`toast_error=0` / textarea=2 + send probe=1 |

独立复算（不采信脚本自述，直接查 truth DB `modules/模块i_EurekaProkaryon/data/truth_eureka.db`）：

```
3055 session.created  ses_55dx...  model_id=deepseek-flash
3056 message.user     ses_55dx...  text="GD-W22-A-204847 只回复一个词 ok，不要调用任何工具。"
3057 session.status   busy
3058 message.assistant http_status=200 model=deepseek-flash text="ok"
3059 part.text        "ok"
3060 session.terminal reason=completed
```

## 4. P3 closeout

- 代码级墙：`case_timeout_s=120` / `whole_timeout_s=120` / `step_timeout_s=30` / `stall_s=30`；`wall_actual=19.135s`，`wall_violation=false`，`wall_trigger=natural_exit`。
- 资源：adapter RSS max 32.6MB / child RSS max 129.0MB（<1024）；avail min 10057.8MB（≥6144）；收尾 avail 10761MB。
- 孤儿：`orphans.json.orphans=[]`；`recorded_pids=[22788]`（已自然退出）。
- P3 对账（记录用，不作产品判据）：核 `/healthz` 200 ready=true pid=30760；桥 `/healthz` 200 `kernelChannel=up` `kernel_backend.state=up` pid=31192；Cherry 登记簿 `userData/Data/agents.db` sessions 共 4 行，`agent_session_id=ses_55dxn2m5vzkdfsmvvtgvenj2` **已登记（1 行）**。
- **共享面未动**：核 30760 / 桥 31192 / HSG 20780 / 实例 vite 36252 / api+cdp 36972 owner 前后一致；未重启、未杀任何进程。

## 5. 测试产生的会话登记（无法清理，留痕）

| session_id | 创建者 | 状态 | 清理 |
|---|---|---|---|
| `ses_55dxn2m5vzkdfsmvvtgvenj2` | 本 run（点击「添加会话」） | `terminal / completed` | **不可清理**：核 `DELETE /session/<id>` → **501 Not Implemented**（已实测）；已登记于本目录与 Cherry 登记簿 |

## 6. 偏差 / 残余（诚实登记）

1. **`lib_preflight` 偏差 2 项**（`lib_deviations=lib_preflight_failed:route_agents,provider_model_input`）：lib 要求 `agent.model` 非空，而运行期 `/v1/agents` 的 eureka agent `model=""`（**既有条件，非本 run 引入**）。本案按 manifest 以 `provider 文件 modelid=deepseek-flash` 等效，且**由真实 assistant `model=deepseek-flash`/200 反证模型链成立**。
2. **P0 `route_agents` 取 lenient 口径**：before 为 chatbox（`hash="#/"`）属合法初始态，manifest P0 只要求 before 三项齐备；`#/agents` 为 P2 终态判据（已满足）。
3. **`red_first.json` 为通用反事实**（`false must raise` / `true` 通过），满足清单字面但强度偏弱；判据级红证由 `checks` 各环实测值承担。
4. **首次调用被闸门拒绝**（`run-20261120T124823Z`，`BLOCKED(approval_required)`）：`--whole-timeout-s 180 > 120` 未带 `--approved-overrun`。属**调用参数错误**（器械侧），非产品判定；已改为 120s 重跑，未复用该目录。
5. `agents.db` 另有 1 行 `agent_session_id=''`（已知占位形态，非本 run 产生）。

## 7. 结论

`case_verdict = PASS`（`adapter_status=PASS`、`case_verdict=PASS`、`verdict_conflict=false`、`exit_code=0`，四值不压扁）。

一句话依据：真实 UI 点击由 chatbox→eureka 后经 UI 注入 needle，核 truth DB 出现同一 needle 的 `message.user`，并收到 `http_status=200 / model=deepseek-flash / text="ok"` 的 `message.assistant` 与 `session.terminal(reason=completed)` —— agent 端到端在真实运行路径上成立。
