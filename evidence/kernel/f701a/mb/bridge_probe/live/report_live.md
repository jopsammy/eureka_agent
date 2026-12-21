# MB-3-live — 桥只读探针 live 臂报告（F701-a-MB / MB-3-live）

- 日期：2026-11-15（UTC）
- 叶：MB-3-live（向 MB lead 汇报）
- 性质：对既有 MB-3 产物的 **live 增量**（复用 `probe_bridge.py` 与冻结 schema，不重做 fixture）
- 写面：仅 `test_reports/f701a/mb/bridge_probe/live/**` 与 `test_reports/f701a/mb/runs/**` 本轮证据目录
- 未重启/未停止共享桥（8770）/共享核（4096）；未触碰人类 Cherry（23333）；未创建会话、未发 prompt；全部 GET 只读

---

## 0. 环境快照（执行时刻）

| 资源 | 观测 | 证据 |
|---|---|---|
| 共享桥 8770 | `GET /healthz` → 200，version `EurekaU0Bridge/1.0`，pid 13364 | 本报告 §6 复算命令 |
| 8770 listener owner | `127.0.0.1:8770` → pid 13364（`Get-NetTCPConnection -State Listen`） | 同上 |
| 共享核 4096 | pid 13844 在场；`GET :4096/session` → 200（100 sessions） | 同上 |
| 人类 Cherry 23333 | pid 27940（**禁止触碰**，仅记录） | 任务给定 |
| env_id | `483ce87b`（冻结 env_manifest，`test_reports/f701a/mb/env/env_manifest.json`） | 冻结基线 |

> 冻结 `env_manifest.json` 内 `facts.bridge_reachable=false` / `kernel_reachable=false` 是 07:22 采集的**过期事实**（当时 DOWN）。本轮未修改冻结基线；env_id 沿用 `483ce87b`。此过期项是未闭合项（见 §7）。

---

## 1. 执行记录（唯一入口 = F40 适配器）

| # | 脚本 | case-id | 证据目录 | 适配器结果 | 墙 |
|---|---|---|---|---|---|
| A | `test_reports/f701a/mb/bridge_probe/probe_bridge.py`（冻结探针） | `mb3_live_bridge` | `test_reports/f701a/mb/runs/20261115T095757Z_mb3_live_bridge/` | PASS / exit 0 / natural | actual 5.828s ≤ 120s |
| B | `test_reports/f701a/mb/bridge_probe/live/sse_and_endpoints_live.py`（**补充只读观察器**，见 §5） | `mb3_live_sse_supp` | `test_reports/f701a/mb/runs/20261115T095859Z_mb3_live_sse_supp/` | PASS / exit 0 / natural | actual 33.959s ≤ 120s |

两轮均带 `--approved-overrun --approval-ref human-20261115-MB-live-300`（300s 墙人类授权已给），未触发 STALL / TIMEOUT / resource / orphan。九件套（`result.json`/`time_wall.json`/`preflight.json`/`cmd.json`/`stdout.log`/`stderr.log`/`progress.txt`/`resources.json`/`orphans.json`）逐 case 齐全（见对应 evidence 目录）。

产物：
- 冻结探针产物：`test_reports/f701a/mb/bridge_probe/live/bridge_probe.json`（+ `live/raw/**`、`live/bridge_probe.meta.json`）
- 补充观察器产物：`test_reports/f701a/mb/bridge_probe/live/sse_and_endpoints_live.json`
- schema 校验：`SCHEMA_VALID`（`bridge_probe.json` 对 `schema/bridge_probe.schema.json`，jsonschema 实测通过）

---

## 2. 五类探针结论（三态，逐类）

> 三态定义：`可用` / `不可用`（附 http 状态码 / 字段缺失 / 代码 file:line）/ `需确认`（超时且无独立确证）。**第三态不并入不可用。**

| 探针 | 冻结探针三态 | 关键证据（live + 代码） | 补充观察器交叉确证 |
|---|---|---|---|
| `state` | **不可用** | `GET /state` → **HTTP 404**；body `{"error":{"name":"ValueError","message":"桥接未暴露端点 GET /state"}}`（81B, sha `bb025dba…`）；任务口径的 `GET /api/session/{sid}/state` 亦 **404**。静态路由表 `u0_http_bridge.py:3032-3143` 无 `/state` 路由；冻结探针 `static_route_scan.route_/state.found=false` | `live/sse_and_endpoints_live.json#endpoints[0]`：`/state` 404；`#endpoints[1]`：`/api/session/{sid}/state` 404 |
| `terminal_fields` | **不可用** | 依赖 `state` 载荷，而 `state` 端点不存在（404）；全仓静态扫描 `terminal_reason` / `terminal_event_id` / `confirmed_at` / `fencing_token` 均 **found=false**（`probe_bridge.json#static_route_scan.tokens`）。**无法区分「字段缺失」vs「字段存在但 null」——因为承载这些字段的端点根本不存在** | 同上（state 载荷不可得） |
| `sse_replay` | **需确认** | 冻结探针：`transport_error:OSError: cannot read from timed out object`（lat 5056ms；见 §5 器械缺陷说明）→ need_confirm。补充观察器：`/api/event` → **HTTP/1.1 200 OK**，但 10s 窗口内仅 1 帧 `server.connected`（无 `id:`），phase2 带 `Last-Event-ID:0` + `?after_seq=0` 亦仅 1 帧 `server.connected` → **零 id 帧，重放不可度量**。静态：`_handle_sse`（`u0_http_bridge.py:4579`；docstring `:4589` 明言「SSE 实时流不重放」）只读取 `session_id`，**不读 `Last-Event-ID`、不读 `after_seq`** → 重放机制未实现 | `live/sse_and_endpoints_live.json#sse`（phase1/phase2 status 200、frames=1、ids=[]、replay.gapless_measurable=false） |
| `message_after_seq` | **不可用** | `GET /api/session/{sid}/message?after_seq=0` → **HTTP 200**，返回 `{"data":[...]}`，但**无 `after_seq` 字段**（`field_missing:after_seq`）。关键对照：`after_seq=0` 与 `after_seq=999999` 返回**逐字节相同**（bytes=10791，sha256 均 `79ae07153f6de689c5fa8ce4965e4da56e16a08f24f0f0e7378c197ee41e0dff`）→ `after_seq` 被忽略。代码：`_handle_fetch_session_messages`（`u0_http_bridge.py:4067-4091`）**完全不读 query**，仅以 `sid` 调 `fetch_session_messages(session_id)` | 端点自身 200 可用，但 **`after_seq` 过滤语义不可用** |
| `active_set` | **不可用** | `GET /state` → 404；任务口径的 `GET /api/session/active` → **404**（body `桥接未暴露端点 GET /api/session/active`，94B, sha `8e177a3b…`）。静态 `active_set` token 全仓 **found=false**。桥的 `/api/session/status` → 200 `{"data":[]}` 返回的是 **busy-id 全集**（`_handle_session_status`，`u0_http_bridge.py:3410-3428`），**不是 `active_set`** | `live/sse_and_endpoints_live.json#endpoints[2]=404`、`#endpoints[3]=200 {"data":[]}` |

### 2.1 会话上下文来源（如实披露）
本轮需为 `message_after_seq` 取真实 `session_id`。桥侧 fallback 均不可用：`GET /api/session/active` → 404；`GET /api/session` → 404（桥仅注册 `POST /api/session`，`u0_http_bridge.py:3032`）；`GET /api/session/status` → `{"data":[]}`（无 busy 会话）。故按 AGENTS §4.14 只读真相源口径，用 **`GET http://127.0.0.1:4096/session`（核真相，只读）** 取一个真实 id `ses_e2c3af26dffel63Jwt3vTYZTkT` 供桥的 message 端点只读查询。**未创建会话、未发 prompt、未终止任何会话。**

---

## 3. 冻结产物的 artifact 级 status 缺陷（必须上报，勿直接采信）

`live/bridge_probe.json` 的 `status="BLOCKED"` / `reason="BLOCKED(bridge_unreachable)"` **与事实不符**：桥 8770 全程可达（healthz 200；4 个探针拿到确定性 HTTP 响应 404/200；SSE 200）。

根因（冻结探针 roll-up 逻辑缺陷，D-T1 判据缺陷，`probe_bridge.py:1118-1144`）：
- `transport_fail` 把子串 `transport_error` 计入「桥不可达」证据（`:1120-1134`）；
- `sse_replay` 因**器械读超时缺陷**（§5）产生 `reason="transport_error:..."`；
- 于是 `not any_available and transport_fail` 成立 → `BLOCKED(bridge_unreachable)`（`:1135-1137`）。

**结论**：artifact 级 status 不得作为「桥不可达」采信；**以 §2 的逐探针三态为准**。修正该 roll-up 或改写 `sse_replay` reason 属下一迭代（本叶未擅自改冻结探针，避免污染基线）。

---

## 4. 器械自检（每探针「请求确实发生」）

冻结探针 `instrument_self_check.observed=true`，逐探针 `attempts>=1 且 latency_ms 非空 且（raw_sha256 或 raw_error）存在`：

| 探针 | attempts | http | latency_ms | raw 文件 | raw bytes | sha256（前 12） |
|---|---|---|---|---|---|---|
| state | 1 | 404 | 11.253 | `live/raw/state.attempt1.response.bin` | 81 | `bb025dba5be7` |
| terminal_fields | 1 | 404 | 2.529 | `live/raw/terminal_fields.attempt1.response.bin` | 81 | `bb025dba5be7` |
| sse_replay | 1 | (见 §5) | 5056.675 | `live/raw/sse_replay.attempt1.frames.json` | 65 | `04504c30a27c` |
| message_after_seq | 1 | 200 | 25.457 | `live/raw/message_after_seq.attempt1.response.bin` | 10791 | `79ae07153f6d` |
| active_set | 1 | 404 | 2.14 | `live/raw/active_set.attempt1.response.bin` | 81 | `bb025dba5be7` |

补充观察器 `instrument_self_check.observed=true`：4 个端点 GET 均记录 `http_status + latency_ms + bytes + sha256`；SSE phase1/phase2 均读到真实 `HTTP/1.1 200 OK` 状态行与字节（`live/sse_and_endpoints_live.json#instrument_self_check.checks`）。

> 说明：payload 原样落盘（`live/raw/`），错误原文亦落盘（`raw_error`）。未用「已检查」代替证据。

---

## 5. 器械缺陷登记（D-T2 器械缺陷，不转写成产品红/绿）

1. **冻结探针 SSE 读取在首个 idle 读超时后中止**：`sse_collect()` 仅在 `resp.readline()` 处捕获 `(socket.timeout, TimeoutError)`（`probe_bridge.py:506-510`），但 `http.client` 在超时后的**下一次**读会抛 `OSError: cannot read from timed out object`，被外层 `except Exception`（`:555`）吞为 `kind="error"`，导致：10s 窗口未真正跑满、`http_status` 丢失、`reason` 被写成 `transport_error`。
   - 影响：`sse_replay` 的冻结结论 `need_confirm` **仍然成立**（确实无独立确证），但**其 reason 文本误导**（并非桥不可达）。
   - 缓解：补充观察器改用 raw socket + 1s recv 超时循环，跑满 10s+10s，实测 phase1/phase2 均 200（见 §2 `sse_replay` 行）。
2. **artifact roll-up 误判**：见 §3。
3. **`message_after_seq` 的 `after_seq` 字段假设**：探针要求响应含 `after_seq` 字段，而现桥返回 `{"data":[...]}` 且不实现过滤。这不是探针读错，而是探针假定的响应契约在现桥不存在——**结论仍为不可用**，但归因应记在「桥未实现 after_seq」，而非「探针坏」。

> 以上 3 项均已用「live 实测 + 静态代码 file:line」双源确证；补充观察器为**新增独立只读器械**，仅作交叉确证，不替代冻结产物。

---

## 6. 复算命令

```powershell
# 桥健康 + 三源对账（只读）
Invoke-WebRequest -Uri "http://127.0.0.1:8770/healthz" -TimeoutSec 5 -UseBasicParsing | % { $_.StatusCode; $_.Content }
Get-NetTCPConnection -LocalPort 8770 -State Listen | Select-Object LocalAddress,LocalPort,OwningProcess
Get-Process -Id 13364,13844,27940 -ErrorAction SilentlyContinue | Select-Object Id,ProcessName

# 冻结探针（唯一入口；300s 墙已授权）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/bridge_probe/probe_bridge.py --script-arg --session-id --script-arg ses_e2c3af26dffel63Jwt3vTYZTkT --script-arg --out-dir --script-arg test_reports/f701a/mb/bridge_probe/live --case-id mb3_live_bridge --evidence-dir test_reports/f701a/mb/runs/<ts>_mb3_live_bridge --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref human-20261115-MB-live-300

# 补充只读观察器（唯一入口）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/bridge_probe/live/sse_and_endpoints_live.py --script-arg --session-id --script-arg ses_e2c3af26dffel63Jwt3vTYZTkT --script-arg --out-dir --script-arg test_reports/f701a/mb/bridge_probe/live --case-id mb3_live_sse_supp --evidence-dir test_reports/f701a/mb/runs/<ts>_mb3_live_sse_supp --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref human-20261115-MB-live-300

# schema 校验
python -c "import json,jsonschema; a=json.load(open(r'test_reports/f701a/mb/bridge_probe/live/bridge_probe.json',encoding='utf-8')); s=json.load(open(r'test_reports/f701a/mb/schema/bridge_probe.schema.json',encoding='utf-8')); jsonschema.validate(a,s); print('SCHEMA_VALID')"

# after_seq 忽略的字节级确证（只读；两条响应 sha256 应相同 = 79ae0715...）
#   GET http://127.0.0.1:8770/api/session/ses_e2c3af26dffel63Jwt3vTYZTkT/message?after_seq=0
#   GET http://127.0.0.1:8770/api/session/ses_e2c3af26dffel63Jwt3vTYZTkT/message?after_seq=999999
```

---

## 7. 与上一轮的对照 + 未闭合项

### 7.1 与上一轮 `BLOCKED(bridge_unreachable)` 对照

| 项 | 上一轮（07:52:47Z） | 本轮（09:57:57Z live） |
|---|---|---|
| 桥 8770 | 实际 DOWN（5 探针均 `connection_refused` WinError 10061；listener listening=false） | UP（healthz 200，pid 13364） |
| 顶层 status | `BLOCKED` / `BLOCKED(bridge_unreachable)`（**当时正确**） | 冻结产物仍写 `BLOCKED(bridge_unreachable)`，**但本轮是 roll-up 缺陷、事实不成立**（§3） |
| state/terminal/active | 不可达 → unavailable | **404 明确不存在**（端点未暴露） |
| sse_replay | 不可达 → unavailable | **需确认**（200 可达但只有 `server.connected`，零 id 帧，重放不可度量） |
| message_after_seq | 无 session id（placeholder）；不可达 | 200 可达，但 `after_seq` 被忽略 → 能力不可用 |

> 上一轮 `static_route_scan` 已预示：`route_/state`、`after_seq`、`last_event_id`、`active_set`、`terminal_*` 均 `found=false`。本轮 live 把这些静态预判逐条落实为 404 / 200-but-ignored 的实测证据。

### 7.2 未闭合项 / 阻塞门

1. **MB-3 未闭合**：五类探针的 live 三态虽已齐（FC-MB-3 可机判），但其中 4 类暴露「探针假定的契约面在现桥不存在」——`state` 端点、`terminal_*` 字段、`active_set`、`message_after_seq` 的 `after_seq` 语义。需要 lead 裁决方向：(a) 修桥补端点/参数（改产品，非本叶写面）；(b) 修探针改为对接现桥真实只读面（`/api/session/status`、`/api/session/{sid}/message` 全量、`/api/event` live）；(c) 把「假定契约面不存在」作为本阶段结论收口。
2. **`sse_replay` 重放能力不可度量**：现桥明确不实现 Last-Event-ID/after_seq 重放（代码 + live 双证）。若 MB-3 目标是验证「重放不丢帧」，则该目标在当前桥上**当前不可判定**（不是产品红/绿）。
3. **冻结 artifact roll-up 缺陷未修**：`probe_bridge.py:1118-1144` 的 BLOCKED 判定 + `sse_collect` idle 读缺陷（`:503-555`）。本叶按「不重写 fixture」纪律未改；建议下一迭代由 owner 修并重跑红先证。
4. **冻结 env_manifest 过期**：`bridge_reachable=false` / `kernel_reachable=false`（07:22 采集）与现状不符；env_id 仍为 `483ce87b`。是否刷新属 lead/owner 决策。

### 7.3 红先证（复用，未重跑）

`fixtures/offline_result.json` 的 `red_first` 仍有效（本轮未改动该夹具，未重跑）：
- `RF-MB-3a` closed_port：断言 `need_confirm` → 实际 `unavailable` → **RED_CONFIRMED**；`RF-MB-3b` 正向 `unavailable` → **GREEN_CONFIRMED**。
- `RF-MB-3c` silent_accept：断言 `unavailable` → 实际 `need_confirm` → **RED_CONFIRMED**；`RF-MB-3d` 正向 `need_confirm` → **GREEN_CONFIRMED**。
- 即 RF-MB-3「超时 ≠ 不存在」的判别力仍成立，本轮 `sse_replay` 的 `need_confirm` 与之同口径（超时/无独立确证）。

---

## 8. 明确声明

- **MB-3 未闭合**：见 §7.2。
- **不是 gate**：本报告是 live 增量证据，不作为阶段闭合闸门。
- **不写产品红/绿**：4 类「不可用」是**探针能力 vs 现桥契约面**的缺口 + 器械/roll-up 缺陷，均已标注归因；`sse_replay` 为 `需确认`（当前不可判定），未偷换为产品红/绿。
- **未重启共享面**：8770 / 4096 全程未重启/停止；23333 未触碰。
- **未越界写**：仅写 `bridge_probe/live/**` 与 `runs/**`；未覆盖上一轮 fixture 证据（根级 `bridge_probe.json`、`raw/` 未动）。

---

## 9. env2 修正（2026-11-15 10:31Z）——supersedes §3/§8 中「artifact 顶层 BLOCKED」的描述

> 本轮按 lead 指令做两件修正：(1) 用 live env manifest（`env_id=594cc592`）重跑；(2) 修 roll-up 顶层 status + 新增显式字段。**逐探针三态与上一轮一致（不变）**。

### 9.1 产物与证据
- **新 artifact（现行）**：`test_reports/f701a/mb/bridge_probe/live/bridge_probe.json`，`env_id=594cc592`，schema `SCHEMA_VALID`。
- **旧 artifact 保留**：`live/bridge_probe.env483ce87b.json`（+ `.meta.json`、`raw_env483ce87b/**`），未删。
- **env2 九件套**：`test_reports/f701a/mb/runs/20261115T103125Z_mb3_live_env2/mb3_live_env2/`（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans 齐；adapter PASS, 5.705s, orphans `[]`）。
- 唯一入口 + 300s 授权参数同前（`--approved-overrun --approval-ref human-20261115-MB-live-300`）；只读 GET、5s 超时、≤2 重试不变。

### 9.2 新 artifact 顶层字段
| 字段 | 值 |
|---|---|
| `env_id` | `594cc592` |
| `status` | `PASS` |
| `reason` | `arm completed; availability conclusions only; NOT product red/green` |
| `bridge_reachable` | `true` |
| `not_product_verdict` | `true` |
| `conclusion_summary` | `{"available":0,"unavailable":4,"need_confirm":1}` |

### 9.3 五类三态（与上一轮一致，不变）
`state`→不可用(404)；`terminal_fields`→不可用(404)；`sse_replay`→需确认(transport 200 但零 id 帧/重放不可度量，器械 idle 读超时)；`message_after_seq`→不可用(200 但 after_seq 被忽略)；`active_set`→不可用(404)。file:line 证据同 §2，未变。

### 9.4 roll-up 修改（最小）
- `probe_bridge.py` env 适配：`--env-manifest` 缺 `facts.bridge_base_url` 时回退 `facts.bridge_port` → `http://127.0.0.1:8770`。
- roll-up：删除 `BLOCKED(bridge_unreachable)` 分支；改为「有真实传输响应（任意 HTTP status）或独立 no-LISTEN 确证 → `PASS`(arm completed)，否则 `UNDECIDABLE`」；新增 `conclusion_summary` / `not_product_verdict` / `bridge_reachable`。
- **注意**：`sse_replay` 的 `reason="transport_error:OSError..."` 仍是冻结 `sse_collect` 的 idle 读器械缺陷（§5），本轮为遵守最小改动未修其读取逻辑；其结论仍为 `need_confirm`（正确，未并入不可用）。
