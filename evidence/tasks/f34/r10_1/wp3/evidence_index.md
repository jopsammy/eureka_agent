# R10.1 WP3 — 证据索引（结论 → 字段/代码/命令）

> 配套：`test_reports/f34/r10_1/wp3/report.md`。
> 口径：`[实测]` = 本次 `env_snapshot.json` / `derived_models.json`；`[代码事实]` = 源码/配置可复核；`[推断]` = 外推；`[UNMEASURED]` = 未测。
> 本索引只读；未起 dev 实例、未重启共享核/桥、未改产品/public/核。

---

## 0. 证据源清单

| 源 | 路径 | 用途 |
|---|---|---|
| 环境快照 | `test_reports/f34/r10_1/evidence/env_snapshot.json` | 进程 WS/private、端口 owner、核 DB 计数、self_check |
| 派生模型 | `test_reports/f34/r10_1/evidence/derived_models.json` | 内存公式、sensitivity_ws、feasibility、0.9GB 校正 |
| 绿色自检 | `test_reports/f34/r10_1/evidence/env_green.txt`、`models_green.txt` | 采集/派生自检摘要 |
| 启动与端口 | `STARTUP.md` | 核 lease/4096..4115、API 动态 +1、offset、共享核/桥 |
| 多开登记 | `test_reports/instances/OFFSET_REGISTRY.md` | 真实故障事件、端口漂移、共享配置/模型绑定 |
| 桥容量单点 | `modules/模块0_核适配层/u0_capacity_params.py` | worker 24 / SSE 48 / HTTP 32 / backlog 128 / SSE 客户端 8 |
| 桥实现 | `modules/模块0_核适配层/u0_http_bridge.py` | 单全局 loop、每客户端上游、全量事件、SSE token、重连 |
| 核适配 | `modules/模块0_核适配层/u0_kernel_adapter.py` | `connect_event_stream()` / `/event` / 重连预算 |
| 客户端 SSE | `cherry-studio-v1.9/src/main/services/agents/services/channels/GlobalEventStream.ts` | 每主进程 1 条 SSE + 内存 Map 分发 |
| 核事件路由 | `opencode/packages/protocol/src/groups/event.ts`、`opencode/packages/opencode/src/server/routes/instance/httpapi/groups/event.ts` | `/api/event` / `/event` 单流 |
| 核单进程/clustering | `opencode/packages/opencode/AGENTS.md` §V2 Session Core | local Session drains process-local until clustering is implemented |
| 治理单文件 | `modules/模块0_核适配层/u0_mode_control.py` | mode audit/state 默认单路径 |
| 资源门 | `AGENTS.md` §4.15/§4.16 | avail ≥6144MB、RSS >1GB、共享核/桥容量 |

---

## 1. 结论 → 证据映射

| ID | 结论（report 节） | 证据字段 / 代码 | 复算/检查 | 强度 | 反事实（什么会推翻它） |
|---|---|---|---|---|---|
| C1 | 核是单进程，:4096 owner 是它；桥是单进程，:8770 owner 是它 | `env_snapshot.json.processes["20004"]`（opencode, ws 321.9/priv 971.6）、`["3084"]`（python, ws 5.4/priv 76.5）、`self_check.kernel_pid_present=true`、`port_4096_owner_is_kernel=true`、`port_8770_owner_is_bridge=true`（report §2.1） | 见 §3 命令 K1 | `[实测]` | 若发现第二个核/桥进程或端口 owner 不是它们 |
| C2 | 每实例 1 条 GES SSE；客户端连接数 O(1) per main process | `GlobalEventStream.ts:1-9`（"唯一一条到桥接 /api/event 的 SSE 连接"）、`:235`（`fetch(\`${bridgeBaseUrl}/api/event\`)`） | 见 §3 命令 K3 | `[代码事实]` | 若 Cherry 主进程按 session 建多条 SSE |
| C3 | 桥对每条 SSE 客户端建 1 条核上游；不是桥内单上游 | `u0_http_bridge.py:4517-4536`（`_handle_sse` → `_sse_flow`）、`:4582`（`handle = await connect_event_stream()`）、`:4686`（重连再建） | 见 §3 命令 K2 | `[代码事实]` | 若桥有 singleton upstream handle 被多客户端复用 |
| C4 | 核事件全量透传，不按 session 过滤 | `u0_http_bridge.py:4520-4523`（"事件一律全局透传，不再按 session 过滤"；`session_id` 仅治理定向注册）；`GlobalEventStream.ts:4-9`（客户端按 sessionID 分发） | K2 | `[代码事实]` | 若桥/核在 SSE 路径上做 session filter |
| C5 | 桥所有 SSE/HTTP 共用一个常驻 event loop | `u0_http_bridge.py:261-283`（`_global_loop` 单例 + `run_forever`）、`:286-293`（`_run_async` 提交同一 loop） | K2 | `[代码事实]` | 若 SSE 流各自跑独立 loop |
| C6 | SSE 客户端默认上限 8；第 9 条 503，不建核订阅 | `u0_capacity_params.py:138-141`（注释 N=6 GES+2 探针；`BRIDGE_SSE_CLIENT_MAX=8`）；`u0_http_bridge.py:4557-4576`（acquire 失败 503+Retry-After）、`:5328`（`BoundedSemaphore(8)`） | K4 | `[代码事实]` | 若默认值不是 8 / 无 semaphore / 满了仍建上游 |
| C7 | worker 24 / SSE 上游池 48 / HTTP 32 / backlog 128 是全局单点 | `u0_capacity_params.py:84`（worker 24）、`:93`（backlog 128）、`:97`（SSE 48=2×worker）、`:105`（HTTP 32）；`AGENTS.md:471`（共享 1 核+1 桥，参数单点） | K4 | `[代码事实]` | 若存在 per-tenant 池/配额 |
| C8 | 无 per-tenant 配额/权重/优先级；全局 semaphore 先到先占 | `u0_http_bridge.py:5326`（`threading.BoundedSemaphore(BRIDGE_MAX_WORKERS)`）、`:5328`（SSE slot）、`:5344`（连接上限）；无 tenant 维度 | K2/K4 | `[代码事实]` | 若发现按 instanceTag/tenant 的配额或 WFQ |
| C9 | 资源门只看 avail/RSS，不看 commit/private/配额 | `AGENTS.md:455`（真阻塞 = avail <6144 等）、`:467`（spawn 前 avail）、`:491`（RSS >1GB / avail <6GB 停手）、`:510`（spawn 门 avail）、`:515`（崩溃停止） | 见 §3 命令 K5 | `[代码事实]` | 若门里读 Committed Bytes/Commit Limit 或 per-instance lease |
| C10 | 实测多个 agent 宿主 private 合计 5999.8MB，avail 仍 14020MB | `env_snapshot.json.memory`（free_mb 14020 / total 28357）、`processes` 9280/25268/30484；`derived_models.json.memory.measured_now.agent_priv_total_mb=5999.8`、`agent_ws_total_mb=3443.5` | K1 | `[实测]` | 若快照进程不是 agent 宿主或数值读错 |
| C11 | `0.9GB/subagent` 是口径混淆；它是独立 agent 宿主量级，不是核内 session 边际 | `derived_models.json.memory.correction_0_9gb`（"0.9GB matches the order of a separate agent process"；"active-session marginal NOT measured"）；实测 agent WS 923–1456 / priv 1312–2609 | K1 | `[实测+已校正]` | 若隔离核实验测出 in-process session 边际 ≈0.9GB |
| C12 | 共享核/桥是真实单点故障，故障波及全部 attach 实例 | `OFFSET_REGISTRY.md:90-92`（4096 degraded / guardian 自愈）、`:94`（avail 2927 → 旧核死亡，guardian 5 次 spawn gate 拒）、`:95`（32628→40016 gen4）、`:48`（桥 8770 DOWN）、`:58-59`（4096/8770 closed 外部波动） | K6 | `[实测/历史登记]` | 若这些事件与本支线无关或 owner 证明未波及 |
| C13 | 端口漂移：API 动态 +1、核 4096..4115 回退、CDP 可能落保留段/被占 | `STARTUP.md:9-10`（API 动态 +1）、`:14`（核 4096..4115）、`:72`（fallback）、`:100`（端口谱+实际口）、`:243`（API 实值三源）；`OFFSET_REGISTRY.md:42`（offset 30 vite 5203 EACCES/10013）、`:88`（offset 23 cdp 9356 被 gsupservice.exe 占）、`:81`（dev-24 计划 23557/实际 23357） | K6 | `[实测/文档]` | 若所有实例每次都能在计划口绑定 |
| C14 | 共享配置/模型绑定不隔离：per-instance key 写可能不生效；共享 DB 绑定影响所有实例 | `OFFSET_REGISTRY.md:50`（f31 D3 key-only L2 FAIL，"provider 写入 per-instance 死文件且 shared 跳重启"）、`:97`（f26 在共享 DB 绑定 `eureka.model`，备份 DB） | K6 | `[实测/历史登记]` | 若存在 per-instance 核/DB 或配置热同步 |
| C15 | 治理键互覆：模式审计/状态单文件；锚点单命名空间；无 tenant 维度 | `u0_mode_control.py:66-68`（`_DEFAULT_AUDIT_PATH = <root>/.eureka/config/mode_switch.jsonl`；`_DEFAULT_MODE_STATE_PATH = data/logs/bridge_mode.json`）；实测 `.eureka/config/mode_switch.jsonl` 单文件 4855B（只读目录列举） | K7 | `[代码事实+文件事实]` | 若存在 per-instance 路径或 tenant 命名空间 |
| C16 | 当前无 dev 实例；367.3MB 是 UI 树，不含 vite/dev stack | `env_snapshot.json.ports`：`"5173": ""`、`"9333": ""`、`"23334": ""`；`processes` 无 node/vite 行；`derived_models.memory.measured_now.cherry_tree_ws_mb=367.3` | K1 | `[实测]` | 若采集时 dev 端口实际在听 |
| C17 | 核 DB 7634 sessions / 2532 eureka / 29282 messages / 81369 parts / max children 72 | `env_snapshot.json.kernel_db`（大小 1235.9MB） | K1 | `[实测]` | 若 DB 路径不是真相源或计数口径错 |
| C18 | 8G/16G 场景表是推断，不是实测 | `derived_models.memory.sensitivity_ws`（9 行，H=8/16/100 × m=10/20/50）、`feasibility`（"private/commit is the tighter budget"）、`formula.m_session_status="UNMEASURED"`；report §6.2 算术 | K8 | `[推断]` | 若 live 测出表外结果（必须重算，不改本表为绿） |
| C19 | 100 concurrent 在 8G 不可行；100 resident 需 cold snapshot | `derived_models.feasibility`（"100 concurrently active does NOT fit at 4GB"；"100 concurrent streaming subagents on 8G is infeasible; 100 resident with 8-16 hot + cold snapshots is the target"）；`env_snapshot.kernel_db.max_children_per_parent=72` | K8 | `[推断+实测边界]` | 若 live 100 concurrent 在 8G 通过（需人类批准+资源计划） |
| C20 | 推荐 P1=A+D+E，P2=B+C，P3=G，F 不做 | report §5.3 / §7；A/D/E 在人类支付意愿（plan §8：Worker/队列/多实例薄化/核热池可付；Canvas/GPU/1000 暂不） | — | `[判断]` | 若人类裁决改动支付边界或 R11 实测证明单核 loop 是 100 的硬瓶颈 |

---

## 2. 关键数字复算（可手算）

### 2.1 共享基线

```
UI WS        = 367.3
Kernel WS    = 321.9
Bridge WS    =   5.4
Base WS      = 694.6

UI priv      = 1107.3
Kernel priv  =  971.6
Bridge priv  =   76.5
Base priv    = 2155.4
```

### 2.2 N 实例（共享核/桥，H 个 hot × m MB）

```
M_shared(N,H,m) = (321.9 + 5.4) + N × (367.3 + H×m)
```

| H | m | N=1 | N=2 | N=3 | N=4 | N=6 |
|---:|---:|---:|---:|---:|---:|---:|
| 8 | 20 | 854.6 | 1381.9 | 1909.2 | 2436.5 | 3491.1 |
| 16 | 20 | 1014.6 | 1701.9 | 2389.2 | 3076.5 | 4451.1 |
| 100 | 20 | 2694.6 | 5061.9 | 7429.2 | 9796.5 | 14531.1 |

**反事实**：naive `N × 854.6` @ N=4 = 3418.4；修正 = 2436.5；差 981.9 = 3×321.9 + 3×5.4（多算 3 份核+桥）。见 report §0。

### 2.3 private 下界（不含 per-session private，未测）

```
N=1: 1107.3 + 971.6 + 76.5 = 2155.4
N=2: 2×1107.3 + 971.6 + 76.5 = 3262.7
N=3: 3×1107.3 + 971.6 + 76.5 = 4370.0
N=4: 4×1107.3 + 971.6 + 76.5 = 5477.3
N=6: 6×1107.3 + 971.6 + 76.5 = 7691.9
```

> private 是下界：per-session private 未测；实测 Cherry private/WS ≈3×，核 ≈3×，所以真实 commit 可能更高。不要把 WS 表当 commit 表。

### 2.4 sensitivity_ws 原表（`derived_models.json`）

| H | m | instance_ws_mb | 校验 |
|---:|---:|---:|---|
| 8 | 10 | 774.6 | 694.6+80 |
| 8 | 20 | 854.6 | 694.6+160 |
| 8 | 50 | 1094.6 | 694.6+400 |
| 16 | 10 | 854.6 | 694.6+160 |
| 16 | 20 | 1014.6 | 694.6+320 |
| 16 | 50 | 1494.6 | 694.6+800 |
| 100 | 10 | 1694.6 | 694.6+1000 |
| 100 | 20 | 2694.6 | 694.6+2000 |
| 100 | 50 | 5694.6 | 694.6+5000 |

> H=16,m=10 与 H=8,m=20 同值，因为总 hot 内存相同；这不是重复行错误。

---

## 3. 复算命令（只读）

> 说明：以下命令不改文件、不起进程、不重启共享面。若 PowerShell 引号冲突，用单引号包 Python 代码或改双引号。

### K1：读环境快照/派生模型

```powershell
python -c "import json; d=json.load(open(r'D:\eureka_agent\test_reports\f34\r10_1\evidence\env_snapshot.json',encoding='utf-8')); print(d['self_check']); print(d['memory']); print(d['kernel_db']); print({k:v for k,v in d['processes'].items() if v['name'] in ('opencode','python')})"
```

```powershell
python -c "import json; d=json.load(open(r'D:\eureka_agent\test_reports\f34\r10_1\evidence\derived_models.json',encoding='utf-8')); print(d['memory']['measured_now']); print(d['memory']['correction_0_9gb']); print(d['memory']['formula']); print(d['memory']['feasibility'])"
```

### K2：桥 SSE/单 loop/全量事件/上游

```powershell
Select-String -Path 'D:\eureka_agent\modules\模块0_核适配层\u0_http_bridge.py' -Pattern '_global_loop|def _run_async|def _handle_sse|def _sse_flow|connect_event_stream\(\)|事件一律全局透传|_sse_slot'
```

```powershell
Select-String -Path 'D:\eureka_agent\modules\模块0_核适配层\u0_kernel_adapter.py' -Pattern 'def connect_event_stream|GET /event|MAX_RECONNECT_ATTEMPTS'
```

### K3：客户端单 SSE + 内存 Map

```powershell
Select-String -Path 'D:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\channels\GlobalEventStream.ts' -Pattern '唯一一条|连接数 O\(1\)|fetch\(|listeners|tapListeners'
```

### K4：容量参数与 SSE token

```powershell
Select-String -Path 'D:\eureka_agent\modules\模块0_核适配层\u0_capacity_params.py' -Pattern 'BRIDGE_MAX_WORKERS|BRIDGE_LISTEN_BACKLOG|SSE_MAX_CONNECTIONS|HTTP_MAX_CONNECTIONS|BRIDGE_SSE_CLIENT_MAX|BRIDGE_MAX_CONNECTIONS'
```

```powershell
Select-String -Path 'D:\eureka_agent\modules\模块0_核适配层\u0_http_bridge.py' -Pattern 'BoundedSemaphore\(|BRIDGE_SSE_CLIENT_MAX|Retry-After|sseClientBusy'
```

### K5：资源门文本

```powershell
Select-String -Path 'D:\eureka_agent\AGENTS.md' -Pattern '^### 4\.15|^### 4\.16|6144MB|单进程 RSS|空闲内存|spawn 前'
```

### K6：多开故障/端口/配置事件

```powershell
Select-String -Path 'D:\eureka_agent\test_reports\instances\OFFSET_REGISTRY.md' -Pattern '2927|40016|32628|8770 DOWN|key-only|EACCES|9356|23557|23357|eureka\.model'
```

```powershell
Select-String -Path 'D:\eureka_agent\STARTUP.md' -Pattern '动态|顺延|4096\.\.4115|offset|浅隔离|共享核|共享桥'
```

### K7：治理单文件路径

```powershell
Select-String -Path 'D:\eureka_agent\modules\模块0_核适配层\u0_mode_control.py' -Pattern '_DEFAULT_AUDIT_PATH|_DEFAULT_MODE_STATE_PATH|resolve_audit_path|resolve_mode_state_path'
```

```powershell
Get-ChildItem -LiteralPath 'D:\eureka_agent\.eureka\config' -Filter 'mode_switch.jsonl' | Select-Object FullName,Length,LastWriteTime
```

> 只列举文件元数据，不读 `.anchors` 内容（受保护路径，只读观测也不越权）。

### K8：公式复算（本地算术，不读产品）

```powershell
python -c "ui=367.3; ker=321.9; br=5.4; base=ui+ker+br; print('base',base); [print('H',H,'m',m,'N4',(ker+br)+4*(ui+H*m)) for H,m in [(8,20),(16,20),(100,20)]]"
```

### K9：端口/进程只读核对（可选）

```powershell
Get-NetTCPConnection -State Listen -LocalPort 4096,8770,5173,9333,23334 -ErrorAction SilentlyContinue | Select-Object LocalPort,OwningProcess
```

```powershell
Get-Process -Id 20004,3084 -ErrorAction SilentlyContinue | Select-Object Id,ProcessName,WorkingSet64,PrivateMemorySize64
```

### K10：核 DB 计数（只读；表名以 schema 为准）

```powershell
python -c "import sqlite3,os; p=os.path.expanduser('~/.local/share/opencode/opencode-dev.db'); c=sqlite3.connect('file:'+p+'?mode=ro',uri=True); print(c.execute('select count(*) from session').fetchone()); print(c.execute('select count(*) from message').fetchone()); print(c.execute('select count(*) from part').fetchone())"
```

> `max_children_per_parent` 复算需按 parent/session 关系分组；`env_snapshot.json.kernel_db.max_children_per_parent=72` 已由采集脚本计算，复算 SQL 取决于当前 schema，未在本 WP 重写。

---

## 4. 红先证 / 反事实边界

本 WP **未新增机测判据**，因此不适用"新增判据先红后绿"。为避免把推断写成实测，列出关键反事实：

| 断言 | 反事实（会推翻） | 当前证据 |
|---|---|---|
| 每客户端 1 条上游 | 桥存在跨客户端复用的 singleton upstream handle | `u0_http_bridge.py:4582` 在 `_sse_flow` 内建；无共享 handle |
| 全量事件 | 桥/核在 SSE 路径按 session 过滤 | `u0_http_bridge.py:4520-4523` 明示不过滤 |
| 单 loop | SSE 流各自独立 loop | `u0_http_bridge.py:261-283` 单例 |
| SSE 默认 8 | 默认值非 8 / 无 semaphore / 满仍建上游 | `u0_capacity_params.py:141`；`u0_http_bridge.py:5328` |
| 无公平配额 | 存在 tenant 维度配额/权重 | grep 未见；只有全局 semaphore |
| 资源门只看 avail | 门读 commit/lease | `AGENTS.md:455,467,491,510,515` |
| 治理单文件 | 存在 per-instance 路径 | `u0_mode_control.py:66-68` |
| 8G/16G 表 | live 测出表外结果 | 当前只有 sensitivity 推断；`m_session` UNMEASURED |

**未做的 live 观测（不得写成红/绿）**：N=2/4/6 实例、第 9 条 SSE 503、单租户风暴下他租户 p95、100 resident/concurrent。需要 group lead 协同 + F40 适配器 + 资源门。

---

## 5. 器械自检记录

- `env_snapshot.json.self_check`：`process_rows_observed=11`、`kernel_pid_present=true`、`port_4096_owner_is_kernel=true`、`db_counts_positive=true`。→ 观测动作发生，采集非空。
- `derived_models.json.self_check`：`baseline_is_measured_363_4=true`、`amdahl_rows=6`、`sensitivity_rows=9`、`agent_processes_measured=true`。→ 派生模型确实基于实测。
- 本 WP 的分析动作：只读文件 + `Select-String` + 本地算术；未 spawn 进程、未起 dev、未重启核/桥。`[实测]` 标注的数字均来自上述两个 JSON；`[代码事实]` 均给出文件:行。

---

## 6. 未测项索引（与 report §8 对应）

| ID | 未测项 | 证据缺口 | 下一步 |
|---|---|---|---|
| U1 | N 实例 live | 无 2/4/6 实例数据 | group lead 协同 + offset + F40 |
| U2 | `m_session` / per-session private | `formula.m_session_status=UNMEASURED` | WP4 隔离核 + synthetic |
| U3 | 实际 SSE 客户端/上游数/事件率 | 无 dev 实例 | 1 实例读 `/healthz bridgeCounters` |
| U4 | 核/桥 loop CPU 饱和 | 无 profiler | R11 画像 |
| U5 | 公平性 p95 | 无风暴实验 | R11 A/B |
| U6 | 治理键冲突频率 | 无两实例并发写 | 受控实验 + 审计对账 |
| U7 | 100 subagent live | DB max children 72；未跑 100 | WP4/WP6 synthetic + 递进 live |
| U8 | 今天 dev stack 内存 | 5173/9333 为空 | 起 1 dev 实例（需协同） |
| U9 | 4G 上限口径（RSS vs commit） | 约束未写明；数据不足 | 人类/WP4 先钉口径 |

---

## 7. 交接备注

- 本文是 **WP3 叶交付**；不是 R10.1 组级收口，也不是 GN-004 审查结论。
- 若组级/独立复核发现证据映射错误，以复核为准；不得把本文的 `[推断]` 直接升级为 R11 的实测基线。
- 未触碰：`public/`、产品源码、核、根 `AGENTS.md`、共享核/桥进程；未起 dev 实例。
