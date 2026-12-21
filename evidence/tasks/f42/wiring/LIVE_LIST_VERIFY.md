# f42 7D-4 · 会话列表 live 验证（新代码桥 → 核 23336 → TUI `/sessions`）

- 日期：2026-11-27
- 支线 / 叶：f42 支线 7D-4（live 验证，只写证据与验证脚本）
- 桥路由：`modules/模块0_核适配层/u0_http_bridge.py:6280`（`^/api/session$` GET）→ handler `:7448 _handle_session_list` → 投影 `:4371 _session_list_row` / 拉取 `:4396 _fetch_session_list`
- 被测核：`http://127.0.0.1:23336`（prokaryon executor，lease `modules/模块0_核适配层/data/logs/kernel_instance.json` 确认）
- 独立桥端口：**8774**（不触碰 8770）
- TUI 二进制：`modules/模块16_TUI终端面/target/release/eureka-tui.exe`（构建 2026-11-27 02:12）

## 一、四值判定

| 判定 | 值 |
|---|---|
| **live 真实链路（新代码桥 8774 → 核 23336 → TUI `/sessions`）** | **`PASS`**（12/12 checks） |
| 补充·非空行渲染（shipped TUI 解析新桥 envelope） | `PASS`（1/1 check） |

> 说明：live 核当前 **0 会话**，故真实链路本轮只覆盖「空列表」路径（`data.sessions=[]`，不伪造）；非空行路径由补充组件检查（同 envelope、shipped exe）覆盖，结论 `PASS`。两者合起来覆盖了本次新增 `/api/session` 路由的空/非空两种投影。**未发现产品缺陷。**

## 二、隔离设计（为何 8774 可独立、不共享 guard/state）

`u0_bridge_standalone.py` 的所有状态落点均可经 CLI/env 重定向（`--guard-path / --sidecar / --log-dir / --stderr / --events / --env`；见 `u0_bridge_standalone.py:430-535 / :1336-1354`）。本轮全部写入 run-scoped 证据目录 `…/isolation/`：

| 共享面 | 缺省落点 | 本轮重定向到 | 证据 |
|---|---|---|---|
| guard pidfile | `test_reports/bridge_standalone_guard.json` | `isolation/guard.json` | `isolation/guard.json` |
| sidecar | `<模块0>/data/logs/bridge_instance.json` | `isolation/sidecar.json` | `isolation/sidecar.json`（instanceTag=f42live8774） |
| 桥日志 | `<模块0>/data/logs/bridge.log` | `isolation/logs/bridge.log` | 见 bridge.log |
| 桥 stderr | `test_reports/bridge_stderr.log` | `isolation/bridge_stderr.log` | 0 字节 |
| guard 事件 | `test_reports/bridge_standalone_events.log` | `isolation/guard_events.log` | respawn/respawn_ok/sidecar_ok |
| supervisor 锁 | `test_reports/bridge_shared_8774.lock` | `isolation/bridge_shared_8774.lock`（`EUREKA_BRIDGE_SHARED_LOCK`） | 隔离目录内 |
| U1 ledger | `EUREKA_LEDGER_PATH` | `isolation/ledger.jsonl` + `ledger.manifest.json` | 隔离目录内 |
| submission 账本 | `EUREKA_SUBMISSION_LEDGER_PATH` | `isolation/submission_events.jsonl` | 隔离目录内 |
| anchor 索引 | `EUREKA_ANCHOR_INDEX_DIR` | `isolation/anchor_index/`（SQLite 生成于此） | 隔离目录内 |
| anchors | `EUREKA_BRIDGE_ANCHORS_DIR` | `isolation/anchors/` | 隔离目录内 |

**共享面零污染实测**（本轮运行后 mtime 均未变）：

| 文件 | 运行后 mtime | 结论 |
|---|---|---|
| `modules/模块0_核适配层/data/logs/bridge_instance.json` | 2026-11-26 18:28:31 | 未触碰 |
| `modules/模块0_核适配层/data/logs/bridge_mode_token` | 2026-11-07 09:28:32 | 未触碰 |
| `test_reports/runtime_ports.json` | 2026-11-26 18:28:45 | 未触碰 |
| `.eureka/config/mode_switch.jsonl` | 2026-11-08 10:14:06 | 未触碰 |
| `modules/模块1_治理事件日志/data/events.jsonl` | 2026-11-27 14:49:15 | 未触碰 |
| `modules/模块3_控制面闸门/data/submission_events.jsonl` | 2026-11-27 14:49:15 | 未触碰 |
| 预存 `test_reports/bridge_shared_8774.lock` | 2026-11-18 18:00:55（历史遗留） | 未触碰（本轮用隔离锁） |

→ 结论：**8774 可独立起新代码桥，guard / sidecar / 日志 / 账本 / 锚点索引均不与他人共享**；未进入 `BLOCKED`。

## 三、证据路径（run-scoped，唯一目录）

### A. 真实链路（主）

`test_reports/f42/wiring/evidence/live_list_verify_20261127_165626/`

| 文件 | 内容 |
|---|---|
| `result.json` | 12 项检查 + 四值判定 + pid 清理记录 + 时间墙 |
| `api_session.json` | `GET /api/session?limit=200` 原始应答 |
| `api_active.json` | `GET /api/session/active` 原始应答 |
| `kernel_session.json` | 核 `GET /session?limit=200` 对照原始应答 |
| `frames/tui_00_baseline.txt` | `/sessions` 注入前 TUI 帧 |
| `frames/tui_01_after_sessions.txt` | `/sessions` 后 TUI 帧（列表弹窗 + 空态） |
| `frames/tui_after_sessions.raw.txt` | TUI 原始输出尾部（40KB） |
| `isolation/logs/bridge.log` | 桥请求日志（含 TUI `GET /api/session 200`） |
| `isolation/guard_events.log` | guard respawn / sidecar_ok |
| `isolation/sidecar.json` / `guard.json` | 隔离状态件 |
| `guard_stdout.log` / `guard_stderr.log` | guard 自身输出 |

### B. 补充·非空行渲染（组件级，同 envelope）

`test_reports/f42/wiring/evidence/live_list_nonempty_20261127_165841/`

| 文件 | 内容 |
|---|---|
| `result.json` | 判定 PASS + 帧命中坐标 |
| `frames/nonempty_after_sessions.txt` | 渲染出 `1. F42RAWMARK` 的帧 |

## 四、检查项结果（主·真实链路）

| # | 检查 | 结果 | 关键证据 |
|---|---|---|---|
| 1 | preflight 内存 `avail>=6144MB` | ✅ | 12174.4 MB |
| 2 | preflight 端口 8774 空闲 | ✅ | listening=false |
| 3 | preflight 核 23336 健康 | ✅ | `/healthz` 200 |
| 4 | preflight TUI exe 存在 | ✅ | release/eureka-tui.exe |
| 5 | guard 启动（打印 pid） | ✅ | guard pid=38384 |
| 6 | `/healthz` 就绪（≤20s/200ms/上限） | ✅ | pid=28680，kernelBaseUrl=23336，iterations=10 |
| 7 | post-start 内存复核 | ✅ | 12159.4 MB |
| 8 | `GET /api/session` | ✅ | 200，`data.sessions=[]`，`truncated=false`，`next_cursor=null`，`source=kernel:/session` |
| 9 | `GET /api/session/active` | ✅ | 200，`data.session_ids=[]`，`source=kernel` |
| 10 | 核 `/session` 计数对账 | ✅ | kernel=0 == bridge=0（空列表不伪造） |
| 11 | TUI spawn | ✅ | TUI pid=35932 |
| 12 | TUI `/sessions` 列表弹窗 | ✅ | 命中「会话列表」「尚无会话」「发送消息即可创建」；无错误标记 |

TUI 帧摘要（`frames/tui_01_after_sessions.txt`，节选）：

```
00|┌ eureka-tui ─…─┐┌ 会话 (0) ─…┌ 提示 ─…┐
01|│              ││（无会话） │ROOT · 可裁决 │
18|│   ┌ 信息 · Enter/Esc 关闭 ──────────────────────────────┐
19|│   │会话列表[本地会话索引(SSE)]（/switch <编号|id> 切换）: │
20|│   │  （空：尚无会话，发送消息即可创建）                    │
21|│   └──────────────────────────────────────────────────────┘
```

桥日志（`isolation/logs/bridge.log`，节选，证明 TUI 命中的是新路由）：

```
16:56:37,851 HTTP Request: GET http://127.0.0.1:23336/session?limit=200 200 OK
16:56:37,852 "GET /api/session?limit=200 HTTP/1.1" 200 -      # 直接探针
16:56:37,874 HTTP Request: GET http://127.0.0.1:23336/session/status 200 OK
16:56:37,876 "GET /api/session/active HTTP/1.1" 200 -         # active
16:56:39,797 HTTP Request: GET http://127.0.0.1:23336/session?limit=200 200 OK
16:56:39,798 "GET /api/session HTTP/1.1" 200 -                # TUI /sessions
```

## 五、列表字段实测形状（截断 300 字）

**live 空列表**（`api_session.json`，桥投影后的真实应答）：

```
{"data":{"sessions":[],"next_cursor":null,"truncated":false,"source":"kernel:/session"}}
```

核直连对照（`kernel_session.json`）：`{"sessions":[],"next_cursor":null}`

**非空行·新桥 envelope**（补充检查喂给 shipped TUI 的载荷；字段 = `_session_list_row` 白名单 `u0_http_bridge.py:4383-4393`）：

```
{"data":{"sessions":[{"id":"ses_f42probe","session_id":"ses_f42probe","title":"F42RAWMARK","parent_id":null,"parentID":null,"created_at":1795760000000,"updated_at":1795760001000,"state":"idle","agent":"eureka"}],"next_cursor":null,"truncated":false,"source":"kernel:/session"}}
```

非空渲染帧（`frames/nonempty_after_sessions.txt`，节选）：

```
00|┌ eureka-tui ─…─┐┌ 会话 (1) ─…┐
01|│ ┌ 会话列表 · ↑↓ 选择 · Enter/Esc 关闭 ─…┐
02|│ │会话列表[桥]（↑↓ 选择 · Enter/Esc 关闭 · 输入搜索）
04|│ │▸  1. F42RAWMARK
```

→ shipped release TUI **能解析新桥 `data.sessions` 投影并渲染 `id/title`**；`created_at/updated_at` 在 `_session_list_row` 中为 epoch-ms（缺失→null，不伪造），键恒存在。

## 六、时间墙 / 资源 / 清理证据

脚本纪律：`test_reports/f42/_harness/deadline.py` 的 `Deadline`（协作墙 + 迭代上限）+ `run_with_wall`（硬墙 `os._exit(124)` + `on_timeout` 急清）。

| 项 | 主·真实链路 | 补充·非空 |
|---|---|---|
| 硬墙 deadline_s | 120.0 | 90.0 |
| 实际 wall_ms | **15580.3** | **3741.0** |
| healthz 轮询 iterations | 10（每 200ms，上限 115） | — |
| 自检（红先证） | `--self-test`：`red_raised=true`、`green_iterations=3` | — |
| avail 启动前 / 启动后 | 12174.4 / 12159.4 MB | — |

**pid 清理（全部按精确单 PID，禁名/树杀）**：

| 进程 | pid | 处置 | 结果 |
|---|---|---|---|
| TUI | 35932 | `close` ctrl-c + `TerminateProcess` | dead |
| 桥 | 28680 | 精确终止 | dead |
| guard | 38384 | 精确终止 | dead |
| 桥内 B7 worker | 16292（bridge.log `workerPid`） | 随桥退出 | dead |
| 补充 TUI / 合成 server | 7844 / 18140（脚本自身，线程内 server） | 关闭 + 退出 | dead |

运行后：端口 8774 无监听；8770 仍为原 pid **28544**（未触碰）；8770 的 B7 worker 11072（父 28544）保持存活（未触碰）。核 23336 仍健康。

## 七、产品缺陷

**无。** 新增 `GET /api/session` 路由与 TUI 列表在真实链路上工作正常（空列表不伪造；非空行按白名单投影渲染）。

需向人类如实交代的**非缺陷**观察：

1. **shipped TUI exe 早于当前源码**：release 构建 2026-11-27 02:12，源码最后修改 16:45。运行帧的空态标签为 `[本地会话索引(SSE)]`（旧版），而当前源码为 `[桥+本地索引]`（`app.rs:647-651`）；旧版亦无 `EUREKA_TUI_HYDRATE_SESSIONS` 启动水合开关（`app.rs:1318`）。二者均为**标签/启动水合**差异，不影响列表功能。是否重建 exe 由人类/主线决定（重建不在本叶权限内）。
2. 桥日志有一次 `[ERROR] 桥接处理异常 GET /healthz: ConnectionAbortedError 10053`（16:56:37,842）——健康探针客户端主动断连所致，不影响功能；随后所有 `/api/session*` 均 200。
3. 首屏 `/healthz` 报 `kernelChannel=unknown`（首次探针时尚未有一次核成功请求）；`/api/session` 首调后核上游 200，通道即工作。

## 八、如需重启 8770 供人类试用（最小协调窗口建议）

运行中的 8770 仍是旧代码（`GET /api/session` 返回 404，实测），人类要在真实 UI/桥看到新列表，**须以新代码重启 8770**。本叶**未执行**（遵循禁令）。

- **最小协调窗口建议：预留 30s，实际桥下线 ≈ 3–8s**（本轮 8774 从 spawn 到 `/healthz` 就绪 ≈ 2.8s spawn + 首批探针；含 guard 冷启 ≈ 11s 端到端，但共享面「桥不可用」窗口仅为桥重启段）。
- 流程要点（须走 §4.15 跨线协同 / TSL，先通告取 ack）：
  1. 协同通告所有 attach 8770 的支线，取避让 ack；
  2. `python -m 模块0_核适配层.u0_bridge_standalone --stop`（仅停其 guard + 自有桥，精确 PID）；
  3. 以新代码重新拉起 8770（`launch_detached` 或 `u0_bridge_standalone --port 8770`），`/healthz` 就绪后放行；
  4. 复核 `GET http://127.0.0.1:8770/api/session` 返回 200 + `data.sessions`；
  5. 受影响的 attach 实例按需重连 SSE（桥重启会断流）。
- 风险：8770 重启影响全部 attach 支线的 SSE 流（会话数据不丢，仅连接面重置）。

## 九、复算命令

```powershell
# 主·真实链路（硬墙 120s；自动清 TUI/桥/guard）
python test_reports\f42\wiring\live_list_verify.py

# 脚本自检（红先证：协作墙必红 + 绿通过）
python test_reports\f42\wiring\live_list_verify.py --self-test

# 补充·非空行渲染（合成 envelope，硬墙 90s）
python test_reports\f42\wiring\live_list_verify_nonempty.py
```

## 十、接续入口

- 本叶闭合：产物 = 本 MD + `live_list_verify.py` + `live_list_verify_nonempty.py` + 两份 run-scoped 证据目录。
- 未闭合（转主线/人类）：① 是否重建 TUI release exe（当前 exe 早于源码，功能不受影响）；② 8770 以新代码重启的人类协同窗口（需 §4.15/TSL 通告）。
- 回退点：8774 桥与证据均为 run-scoped，删除证据目录即无残留；8770/核未改动。
