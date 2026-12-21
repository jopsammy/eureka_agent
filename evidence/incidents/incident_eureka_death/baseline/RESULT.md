# V0 隔离基线测量结果

> **隔离实验，非正式 MDLT 证据。** 本报告为 K1 修复叶与主线程独立复核叶输入，不代表全局闭合。

- 生成时间（elapsed）: 302.9 s
- 运行状态: `measured`
- 全局 deadline 触发: `False`

## 一、环境事实

| 项 | 值 |
|---|---|
| 隔离端口 | 23990 |
| 端口探测 | [{"port": 23990, "listening": false}] |
| 启动命令 | `D:\miniconda3\python.exe D:\eureka_agent\modules\模块i_EurekaProkaryon\session\server.py --host 127.0.0.1 --port 23990 --db D:\eureka_agent\test_reports\instances\incident_eureka_death\baseline\db\truth_copy.db` |
| cwd | `D:\eureka_agent` |
| 真相库副本 | `D:\eureka_agent\test_reports\instances\incident_eureka_death\baseline\db\truth_copy.db` |
| 快照方式 | sqlite3 read-only backup（fallback_error=None） |
| 副本大小(bytes) | 110661632 |
| integrity_check | ok |
| snapshot_ms | 7115.0 |
| server PID | 23280 |
| shard PIDs (Get-CimInstance 递归) | [2476, 29048, 36796] |
| shard PIDs (psutil 交叉核对) | [2476, 29048, 36796] |
| 后代层级 (child:parent) | {"36796": 23280, "2476": 23280, "29048": 2476} |
| healthz ready | True（attempts=1, elapsed_ms=1746.0） |

### 环境变量（隔离）

- `EUREKA_TRUTH_DB` = `D:\eureka_agent\test_reports\instances\incident_eureka_death\baseline\db\truth_copy.db`
- `EUREKA_READMODEL_DB` = `D:\eureka_agent\test_reports\instances\incident_eureka_death\baseline\db\truth_copy.db`
- `EUREKA_AEP_MODE=fixed` / `MIN=1` / `MAX=1` / `TARGET=1`
- 已清除: `['EUREKA_GATEWAY_WRITE_URL', 'EUREKA_WRITE_TOKEN', 'EUREKA_PROKARYON_WRITE_TOKEN']`

### 副本 DB 计数

| 表 | 计数 |
|---|---|
| rm_session | 1101 |
| event | 24594 |
| rm_part | 10381 |
| rm_message | 4449 |

> 主线程断面参考值：rm_session=1101 / event=24594 / rm_part=10381 / rm_message=4449。

## 二、原始测量数据（每端点 3 次，无预热）

### GET /session?limit=1

| round | client_timeout_s | ms | HTTP | bytes | timeout | error |
|---|---|---|---|---|---|---|
| 1 | 30.0 | 861.9 | 200 | 279 | False | — |
| 2 | 30.0 | 906.8 | 200 | 279 | False | — |
| 3 | 30.0 | 1936.4 | 200 | 279 | False | — |

统计：samples=3 success=3 timeouts=0 errors=0 min=861.9 max=1936.4 p50=906.8 p95=1833.4 avg_bytes=279.0

### GET /session/status

| round | client_timeout_s | ms | HTTP | bytes | timeout | error |
|---|---|---|---|---|---|---|
| 1 | 120.0 | 120013.6 | — | 0 | True | socket.timeout |
| 2 | 120.0 | 120017.0 | — | 0 | True | socket.timeout |
| 3 | 39.75 | 39759.3 | — | 0 | True | socket.timeout |

统计：samples=3 success=0 timeouts=3 errors=0 min=— max=— p50=— p95=— avg_bytes=—

### server 进程 RSS / 线程数（每次测量后）

| round | endpoint | server pid | rss_mb | threads |
|---|---|---|---|---|
| 1 | session_limit1 | 23280 | 86.2 | 12 |
| 1 | session_status | 23280 | 133.54 | 12 |
| 2 | session_limit1 | 23280 | 104.92 | 12 |
| 2 | session_status | 23280 | 111.22 | 11 |
| 3 | session_limit1 | 23280 | 106.71 | 11 |
| 3 | session_status | 23280 | 115.02 | 13 |

## 三、结论

- `/session?limit=1`：未复现超时；p95=1833.4ms
- `/session/status`：复现超时（timeouts=3）

## 四、清理记录

- 端口 23990 清理后仍在监听: `False`
- 清理的 PID：

- pid=36796 stopped=True method=Stop-Process -Force
- pid=29048 stopped=True method=Stop-Process -Force
- pid=2476 stopped=True method=Stop-Process -Force
- pid=23280 stopped=True method=Stop-Process -Force

## 五、验收自检

- **共享 23336/8770 是否未被触碰**：是。本实例只用隔离端口 23990；未向 23336/8770 发请求，未启动/停止任何共享核/桥进程（仅按本脚本记录 PID 清理）。
- **本叶启动的进程是否全部按 PID 清理且端口清零**：见上节；port_still_listening=`False`；PID 列表 server=23280, shards=[2476, 29048, 36796]。
- **数据是否可复算**：是，见下节复算命令。
- **是否复现 `/session/status` 慢/超时**：复现超时（timeouts=3）。

## 六、复算命令

```powershell
& "D:\miniconda3\python.exe" "D:\eureka_agent\test_reports\instances\incident_eureka_death\baseline\measure.py"
```

产物：`measure.log` / `server.stdout.log` / `server.stderr.log` / `baseline.json` / `RESULT.md`。

## 七、异常与局限

- 本测量为单实例冷启动后**首屏**路径，未做多次进程重启的重复实验；3 样本 p95≈max，统计功效有限。
- 副本为只读快照；测量期间的写入落在副本，不影响源真相库。
- 未触发全局 deadline。
- 任何 `SKIPPED_DEADLINE` 样本不参与 p50/p95。
- `/session/status` 第 3 轮因触及 300s 预算，客户端 timeout 被收缩为约 39.8s（非 120s）；前两轮为完整 120s 超时。测量阶段于约 297s 结束，302.9s 含 finally 清理耗时。
- 冷面消费者（`[cold]`）在隔离副本上并发回放 24594 条事件（cursor→24594），为生产默认行为，未关闭。
- 后代 PID 中仅 shard-1 (2476) 出现在 `/healthz.pool`；29048、36796 为递归枚举到的后代进程（29048 父=2476，36796 父=23280），均已按 PID 清理。
