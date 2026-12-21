# MB-3 · 桥只读探针 报告（bridge read-only probe）

**AD-1 意图对齐（服务 FC-MB-3）**：本叶回答「桥是否把新核语义暴露给消费方」，用户可观测结果 = `/state`、terminal 字段（`terminal_reason` / `terminal_event_id` / `confirmed_at` / `fencing_token`）、SSE replay、`message` 的 `after_seq`、`active_set` 这五类东西**UI/消费者能不能拿到原生语义**（而不是被压成 idle / 只能拿全量列表）。四问：①回答哪个设计问题 —— 桥是否暴露新核语义（而非内核是否具备）；②服务谁的哪个决策 —— BP 的投影范围（要不要侧门 / 要不要新增原生视图）与 IS 的原生事件接入；③结论翻转会改变什么 —— 若五类全不可用，BP 必须自建原生投影或侧门、IS 只能停在旧 facts；④是否仍是输入而非 gate —— **是**，本叶只出能力/缺口输入，不阻断 TX/BP/IS，不产生产品红绿。

> 本报告只引用 `bridge_probe.json` 的字段与 `raw/manifest.json` 的 sha256，**不手抄 latency 等数值**；数值一律回原文复算。

---

## 1. 结论摘要（三值）

| 项 | 值 |
|---|---|
| artifact `status` | `BLOCKED` |
| artifact `reason` | `BLOCKED(bridge_unreachable)` |
| adapter（F40）case 结论 | `PASS`（exit 0，按设计完成：桥不可达 = 预期内结果，不是脚本失败） |
| 器械自检 `instrument_self_check.observed` | `true`（五类探针 attempts=1、latency 非空、raw_sha256 齐） |
| 三值（MB-3 闭合） | **未闭合**（探针跑通、结论明确；但「桥是否真暴露」在运行期未验证，见 §8） |

`BLOCKED` 是**产物状态**（桥不可达，探针无法取得原生语义），`PASS` 是**装置状态**（脚本按设计完成、观测动作确实发生）。二者不得互相冒充，也不得写成产品红/绿。

## 2. 五类探针结论表

| # | probe_id | 只读端点（GET） | http_status | online | 结论（三态） | 证据（可回原文） |
|---|---|---|---|---|---|---|
| 1 | `state` | `/state` | null | false | **不可用** | `ConnectionRefusedError [WinError 10061]`；`raw/state.attempt1.error.txt` |
| 2 | `terminal_fields` | `/state`（4 字段） | null | false | **不可用** | 同上（传输层拒绝）；字段级不可判定（未取到 200 载荷） |
| 3 | `sse_replay` | `/api/event`（10s → 带 `Last-Event-ID`/`after_seq` 重连 10s） | null | false | **不可用** | 传输层拒绝；`replay.phase2_skipped_reason="phase1_unreachable"`；`raw/sse_replay.attempt1.frames.json` |
| 4 | `message_after_seq` | `/api/session/{probe-nonexistent-session}/message?after_seq=0` | null | false | **不可用** | 同上；`requested_sid=null`（无 dev 实例 ⇒ 无会话 id，用占位 sid 探测端点形状） |
| 5 | `active_set` | `/state`（`active_set`） | null | false | **不可用** | 同上；旁证：候选 `/api/session/status` 返回 busy id 列表，非原生 active set（见 §5） |

- **无 `need_confirm`**：五类均为连接被拒（`ECONNREFUSED / WinError 10061`），属**独立确证**（传输层主动拒绝 = 该端口无监听者），故判 `unavailable` 而非 `need_confirm`。第三态保留给「超时且无独立确证」——本次未出现（判别力由 §4 夹具实测证明）。
- `online=false` 一律表示「传输层确认无对端」，不是「字段为空」。

## 3. 证据与九件套

| 产物 | 路径 | 说明 |
|---|---|---|
| 五类探针记录 | `test_reports/f701a/mb/bridge_probe/bridge_probe.json` | 严格对齐 `schema/bridge_probe.schema.json`（Draft7 校验 0 error，含独立复核） |
| 产物指纹 | `test_reports/f701a/mb/bridge_probe/bridge_probe.meta.json` | sha256 + bytes + status |
| 原始响应/错误副本 | `test_reports/f701a/mb/bridge_probe/raw/*` | 每份带 sha256；清单 `raw/manifest.json` |
| 探针脚本 | `test_reports/f701a/mb/bridge_probe/probe_bridge.py` | 只读 GET；5s 超时；最多 2 次重试；代码级 deadline |
| 夹具矩阵 | `test_reports/f701a/mb/bridge_probe/fixtures/offline_matrix.json` | 三类判别 + 四条红先证声明 |
| 夹具执行/结果 | `.../fixtures/verify_offline.py`、`.../fixtures/offline_result.json` | 与探针共用同一判别函数 |

**九件套**（`test_reports/f701a/mb/runs/20261115T081800Z_mb3_bridge/mb3_bridge/`）：`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json` —— **齐**（`stderr.log` 0 字节 = 无 stderr 输出，不是缺失）。

## 4. 器械自检（含本地夹具三类判别力实测）

**A. 观测发生性**（`bridge_probe.json#instrument_self_check.checks`）：五类探针各 `attempted=true` / `attempts>=1` / `latency_ms` 非空 / `raw_sha256` 非空 / 原始错误文本已落盘。⇒ 请求确实发生，不是「没打就报红」。

**B. 本地夹具判别力**（`fixtures/offline_result.json`，经 F40 入口跑，adapter `PASS`；证据 `runs/20261115T080800Z_mb3_offline/mb3_offline/`）：

| 夹具用例 | 构造 | 观测 | 判别结论 |
|---|---|---|---|
| `ok_listener_200` | 本地真 listener 返回 200 + 8 字段 | `http` / `status=200` / `available` | 正控成立：真应答 → **可用** |
| `closed_port` | 绑定后关闭（端口无监听） | `refused`（`WinError 10061`）/ `unavailable` | 缺席 → **不可用**，**不是** `need_confirm` |
| `silent_accept` | accept 后永不响应 | `timeout` / `attempts=3` / LISTEN=true / `need_confirm` | 超时且有活 listener → **需确认**，**不是** unavailable |

**C. 红先证（两跑制，脚本内自跑，RED 期望 `AssertionError`）**：

| id | 断言 | 期望 | 实际 |
|---|---|---|---|
| `RF-MB-3a` | `closed_port.status == "need_confirm"` | AssertionError | **RED_CONFIRMED** |
| `RF-MB-3b` | `closed_port.status == "unavailable"` | pass | **GREEN_CONFIRMED** |
| `RF-MB-3c` | `silent_accept.status == "unavailable"` | AssertionError | **RED_CONFIRMED** |
| `RF-MB-3d` | `silent_accept.status == "need_confirm"` | pass | **GREEN_CONFIRMED** |

> 判别力核心：`closed_port` 与 `silent_accept` **传输症状可相同（都是超时/拒绝），结论必须相反**。区分依据 = 独立源（`psutil` TCP 表 `status=LISTEN`），不是计时运气。这正是「超时≠不存在」的机判落地。

**D. 器械缺陷发现（如实登记）**：首次夹具跑（`runs/20261115T080400Z_mb3_offline`，adapter `FAIL`）暴露器械缺陷 D-T1：`extract_fields` 把「键存在但值为 null」误判为「字段缺失」，导致 `ok_listener_200` 被误报 `unavailable`。已修（改为**按键存在性**判定，null 记为 present-but-null），复跑转绿。修复前后均留证，未改期望值凑绿。

## 5. 静态代码证据（旁证，非运行期结论）

`bridge_probe.json#static_route_scan`（只读扫描 `modules/模块0_核适配层/u0_http_bridge.py`，仅证明「无显式路由/序列化」，**不排除内核载荷的不透明透传**，也未验证运行期二进制与源码一致）：

| 令牌 | 命中 | 位置 |
|---|---|---|
| `route_/state` | **无** | — |
| `after_seq` | **无**（全文件） | — |
| `last_event_id`（`Last-Event-ID`） | **无** | — |
| `active_set` | **无** | — |
| `terminal_reason` / `terminal_event_id` / `confirmed_at` / `fencing_token`（snake+camel） | **全无** | — |
| `route_/api/event` | 有 | L3046 |
| `route_session_message` | 有 | L3035 |
| `route_session_status` | 有 | L3097 |
| `route_interrupt` | 有 | L3034 |
| `interrupt_accepts_terminal_body`（`body.get("terminal")`） | 有 | L4058 / L4329 |

handler 级扫描（`static_route_scan.handlers`）：

- `_handle_fetch_session_messages`（L4067–4091）：**不读 `_query`**，`after_seq=0` 次命中 ⇒ `?after_seq=` 会被忽略，返回全量投影列表（`after_seq` 语义未实现）。
- `_handle_sse`（L4579–4945）：无 `Last-Event-ID` / 无 `after_seq` ⇒ 无服务端 replay 语义。
- `_handle_session_status`（L3410–3428）：返回 **busy session id 列表**（`busy` 命中 3 次），可作为 active-set 的**弱候选**，但不是核原生 active set。

⇒ 与 F701-a spec §14.2-B「桥未暴露 `/state`、terminal 被压成 idle」一致；并且 `terminal` 只出现在 **interrupt 的 POST body（写入向）**，即「终止语义只进不出」。**运行期结论仍为 `BLOCKED`，静态证据仅作 BP 设计输入。**

## 6. 器械诚实性偏差（必须读者知悉）

1. **本机 unbound 端口表现不稳定**：同一端口在两次采样中分别表现为 `TimeoutError`（约 5s 挂住）与 `ConnectionRefusedError`（约 2s 拒绝）。因此「缺席」不能只靠异常类型判定：判 `unavailable` 的条件是「拒绝」**或**「超时 + 独立无 LISTEN 确证」。本轮真实探针全部落在「拒绝」分支；「超时 + 无 LISTEN」分支由夹具的 `closed_port`（拒绝）与 `silent_accept`（超时+LISTEN）间接覆盖，**但「超时 + 无 LISTEN ⇒ unavailable」这一组合在真机未被直接触发**（登记为残余，见 §8）。
2. **静态扫描的边界**：见 §5 表头。它是「无显式出口」的证据，不是「内核没有该字段」的证据。
3. **`message_after_seq` 用了占位 sid**（`probe-nonexistent-session`）：无 dev 实例 ⇒ 无真实会话 id。传输层已拒绝，故占位不影响本轮结论；但若桥将来可用，此探针需带真实 `--session-id` 才有意义。

## 7. 复算命令

```powershell
# 1) 真实五类探针（预期 artifact=BLOCKED、adapter=PASS、exit 0）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f701a/mb/bridge_probe/probe_bridge.py `
  --case-id mb3_bridge `
  --evidence-dir test_reports/f701a/mb/runs/<utc>_mb3_bridge `
  --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 `
  --step-timeout-s 30 --stall-s 30

# 2) 本地夹具三类判别力 + 四条红先证（预期 PASS，exit 0）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f701a/mb/bridge_probe/fixtures/verify_offline.py `
  --case-id mb3_offline `
  --evidence-dir test_reports/f701a/mb/runs/<utc>_mb3_offline `
  --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 `
  --step-timeout-s 30 --stall-s 30

# 3) schema 校验（Draft7，0 error 才算通过）
python -c "import json,jsonschema,pathlib as p; r=p.Path(r'D:\eureka_agent'); a=json.loads((r/'test_reports/f701a/mb/bridge_probe/bridge_probe.json').read_text(encoding='utf-8')); s=json.loads((r/'test_reports/f701a/mb/schema/bridge_probe.schema.json').read_text(encoding='utf-8')); jsonschema.Draft7Validator(s).validate(a); print('SCHEMA_OK')"

# 4) raw 指纹复算（对照 raw/manifest.json）
python -c "import json,hashlib,pathlib as p; d=p.Path(r'D:\eureka_agent\test_reports/f701a/mb/bridge_probe/raw'); m=json.loads((d/'manifest.json').read_text(encoding='utf-8')); print([(f['file'], hashlib.sha256((d/f['file']).read_bytes()).hexdigest()==f['sha256']) for f in m['files']])"
```

## 8. 未闭合项 / 阻塞门

| # | 项 | 状态 | 说明 |
|---|---|---|---|
| 1 | **`BLOCKED(bridge_unreachable)`** | 阻塞门 | 共享桥 8770 无监听、连接被拒；按 §4.15 **未重启、未替换、未协同动作**；不阻断 TX/BP/IS |
| 2 | 「桥运行期是否真的暴露五类语义」 | **未闭合** | 需桥可用后带真实 `--session-id` 重跑；本轮只有静态旁证 |
| 3 | 「超时 + 无 LISTEN ⇒ unavailable」真机未直接触发 | 残余 | 夹具覆盖了超时与拒绝两个分支，但组合条件未在真机出现；不据此宣称该分支已实证 |
| 4 | `message_after_seq` 占位 sid | 残余 | 无 dev 实例 ⇒ 无真实会话 id；端点形状探测有效，语义不可判 |
| 5 | `terminal_fields` 字段级不可用 | 部分 | 传输层已拒绝（结论成立）；「字段缺失 vs 字段为 null」的区分逻辑已实现但**无运行期载荷验证** |
| 6 | `actual_agent_id` / 第二落点 | 待 lead | `produced_by.task_id=null`（叶不可自报 task_id）；第二落点由 lead 回填 `checklist.md`/`tasks.md` |

## 9. 独立复核（外置，非自审）

由独立 `general` 子代理（`task_id=ses_e21cd9fe6ffeWY2UHrhTju5I07`）**盲复算**（未预先告知期望、未预读 `offline_matrix.json` / `report.md` / `bridge_probe.json`）：

- 夹具三例实际观测：`ok_listener_200=available`、`closed_port=unavailable(refused)`、`silent_accept=need_confirm(timeout, LISTEN=true, attempts=3)`；
- 四条红先证：`RED_CONFIRMED` / `GREEN_CONFIRMED` / `RED_CONFIRMED` / `GREEN_CONFIRMED`；
- `raw/` 五份文件 sha256 **5/5 MATCHED**（对照 `raw/manifest.json`）；
- `bridge_probe.json` 对 `bridge_probe.schema.json` Draft7：**VALID，0 error**；
- 无命令超时，无越界写。

> 复核结论：本轮「结论 + 证据 + 判别力」三者在独立方一致。独立复核**不替代** GN-004 审查。

---

## 附：MB-3 自述（一句话）

**MB-3 未闭合**；产物状态 `BLOCKED(bridge_unreachable)`、装置状态 `PASS`；**不是 gate**，**不写产品红绿**；已交付五类探针的三态结论、原始证据、可复算命令与独立复核。
