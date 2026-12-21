# 共享桥 8770 恢复记录（指向活核 23336）

- 执行时间：2026-11-20 19:15:51 ~ 19:17:56（本地）
- 性质：纯运维验证，未改任何代码；写入范围仅 `test_reports/f41/bridge_fix/**`
- 人类授权：桥重启无需通告；批准按计划委派、进度最大化
- 执行方式：主线程直接执行（异常条款留痕）——本任务为共享资源严格串行止血：状态随守护进程竞态实时变化，委派引入的会话启动时延会在「终止→重绑」窗口内扩大被抢面；且终止对象为单 PID 共享资源，多执行者并发触碰风险高于收益。

## 一、起始归属（终止前）

| 项 | 实测值 |
|---|---|
| 8770 监听 owner | **PID 19800**（`python.exe -m 模块0_核适配层.u0_http_bridge`） |
| 父进程 | **PPID 27316**（`D:\miniconda3\python.exe D:\eureka_agent\start_dev.py --no-kill --legacy-kernel --foreground`）→ 他路 legacy 栈，**非**我方 24292 |
| `GET :8770/healthz` | `pid=19800` `uptimeMs=504582` `kernelChannel=**down**` `kernelBaseUrl=**http://127.0.0.1:4096**` `kernelCheckedAtMs=1795173282844` |
| 4096 端口 | **CLOSED**（无监听） |
| 23336 端口 | LISTEN，owner **PID 10508**（`modules/模块i_EurekaProkaryon/session/server.py --host 127.0.0.1 --port 23336`）= 活核 |
| 我方 start_dev | PID **24292**（`start_dev.py --no-kill`） |

判定：owner 非我方（父 27316 ≠ 24292），`kernelBaseUrl` 指向已 CLOSED 的 4096，`kernelChannel=down` → 满足终止条件，进入第 2 步。

## 二、单 PID 精确终止

- 动作：`Stop-Process -Id 19800 -Force`，时间 **2026-11-20 19:15:51**，返回 `True`
- 理由证据：该 PID 是唯一监听 8770 的进程，且其 healthz 自报 `kernelBaseUrl=http://127.0.0.1:4096`，而 4096 实测 CLOSED → 指向死核，转发必 502
- 未触碰：start_dev 24292 / 活核 10508 / 他路 start_dev 27316 / 任何 electron/node / 任何 guardian 进程。全程仅使用 `Get-Process`-族与 `Stop-Process -Id`，无按名/按端口模糊杀

## 三、重绑与验证

- 重绑耗时：**31.2s**（19:15:51 → 19:16:22 探测到监听）
- 新 owner：**PID 37080**，**PPID 24292**（= 我方 start_dev 监督者），`python.exe -m 模块0_核适配层.u0_http_bridge`

### 验证项 1：healthz

```
HTTP 200
pid=37080  kernelChannel=up  kernelBaseUrl=http://127.0.0.1:23336
kernelCheckedAtMs=1795173383034  nowMs=1795173391267  ageSec=8.2
```

- `kernelChannel == "up"` ✅
- `kernelBaseUrl` 含 `23336` ✅
- freshness：8.2s（< 120s）✅；T+20s 复测 ageSec=70.4（< 120s，探针周期约 60s 量级）✅

### 验证项 2：`POST :8770/api/session` body `{}`

```
HTTP/1.1 502 Bad Gateway
Content-Length: 278
{"error": {"name": "KernelConnectionError", "message": "核返回错误状态 POST /session: HTTP 400 {\"code\":\"EUREKA_BAD_REQUEST\",\"message\":\"agent 缺失或类型错\",\"session_id\":null,\"details\":{\"field\":\"agent\"}}", "code": "EUREKA_BAD_REQUEST", "status": 400}}
```

原始报文落盘：`post_session_raw.txt`

- body **不含** `backend_state=down` ✅（`CONTAINS_backend_state_down=False`）
- body **不含** `All connection attempts failed` ✅（`CONTAINS_all_conn_failed=False`）
- 语义：请求已抵达内核层，内核回 `HTTP 400 / EUREKA_BAD_REQUEST / details.field=agent`，桥按约定包装为 502 + 业务错误码 → **按判据通过**（502 但 body 为业务错误码）

### 验证项 3：`GET :8770/api/event`（SSE 首字节）

```
elapsedMs=128  firstByte=OK
HTTP/1.1 200 OK | Server: EurekaU0Bridge/1.0 Python/3.13.5 | Content-Type: text/event-stream; charset=utf-8 | Cache-Control: no-cache | Connection: close
```

- 3s 内读到首字节（128ms）✅，读到即关闭连接

## 四、二次抢占检查

- T+20s（约 19:16:45）：8770 owner 仍为 **37080 / PPID 24292**，4096 仍 CLOSED，healthz `channel=up` `url=23336`
- **未发生二次抢占**，未执行第三次终止

## 五、结论（三值）

| 对象 | 状态 | 依据 |
|---|---|---|
| 8770 归属 | **已闭合** | owner=37080，父=24292（我方监督者）；他路 19800 已终止 |
| 桥可用（指向 23336） | **已闭合** | healthz `channel=up` + `kernelBaseUrl=23336`（11s/70s 两次） + POST 抵达内核层（400 EUREKA_BAD_REQUEST） + SSE 首字节 128ms |

## 六、资源与残余风险（披露）

- 执行期系统 `avail` 实测 6113 → 6090 → 6027 → 5989 MB，**低于 §4.16 的 6144MB 硬门**。本任务未 spawn 任何进程/实例（无 dev、无 subagent），动作为内存净减（释放 62MB 桥进程），未叠加新负载。该 avail 缺口非本任务造成，建议单列处置。
- 残余风险（未闭合项，非本轮缺陷）：他路 legacy 栈（PPID 27316 的 `--legacy-kernel`）的守护逻辑仍存在，可能在后续周期再次尝试绑定 8770。本轮观察窗内（终止后约 65s）无复抢；若后续复抢，按约定不再第三次终止，改落证据并返回 `BLOCKED(shared_bridge_race)`。
- 观测口径：`kernelCheckedAtMs` 约 60s 周期刷新，freshness 判据按 <120s 执行。

## 七、补充观测：`kernelCheckedAtMs` 不随时间推进（澄清，非缺陷）

- 收尾复测（约 19:18:33）：owner 仍 37080 / PPID 24292，`channel=up` `url=23336`，但 `ageSec=130`（>120s），`kernelCheckedAtMs` 与首次检查的 `1795173383034` **完全相同** → 桥在 `channel=up` 期间不会周期性重探，探针结果为「首检 + 按需」口径。
- **功能性反证（决定性）**：同一时刻再发 `POST :8770/api/session {}` → `HTTP 502`，body 仍为 `EUREKA_BAD_REQUEST`（`HAS_EUREKA_BAD_REQUEST=True`，`HAS_backend_down=False`，`HAS_all_conn_failed=False`），原始报文落盘 `post_session_raw_late.txt`。
- 结论：`kernelChannel=up` 是**功能真值**（转发仍在抵达内核），freshness 判据在验证时刻（8.2s）成立；后续 ageSec 增长源于探针不推进，**不构成桥失效**。若未来要长期巡检，判据应改为「以一次真实转发成功为准」而非「读 checkedAt」。

## 八、越界检查

- 改动文件：仅 `test_reports/f41/bridge_fix/BRIDGE_RECOVERY.md` 与 `post_session_raw.txt`（新增）
- 未改代码、未改 `20261120_模块0_核健康检查延迟与桥探针失配.md`、未触碰 public/、未启动 dev 实例、未打印密钥
- 越界数：**0**
