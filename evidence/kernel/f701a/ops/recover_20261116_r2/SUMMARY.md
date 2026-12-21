# F701-a 共享核恢复 r2 — 证据摘要（2026-11-16）

verdict: PASS（受控恢复成功；**不代表支线闭合**）

## 1 新代码确认
- kernel_guardian.py sha256 = 3A5D060C0DAC40C8C81D2802D3597C1052B9A415960951C43DA164718E66CA22
- size = 106598 bytes; mtime = 2026-11-16 09:14:45
- 策略常量（file:line）: HEALTH_PROBE_POLICY_VERSION="u31-probe/2" (L105);
  DEFAULT_PROBE_WINDOW_S=30.0 (L106); PROBE_INTERVAL_S=0.75 (L108);
  FINAL_CONFIRM_ATTEMPTS=2 (L109); FINAL_CONFIRM_TIMEOUT_S=3.0 (L110)
- 旧 guard 30236 creationdate = 2026-11-15 17:11:08（< mtime ⇒ 运行的是旧代码，实证）

## 2 停止旧 guard（模块 CLI --stop）
- rc=0, elapsed 2202ms
- {"stopped": true, "guardPid": 30236, "guardKilled": true, "kernelPid": null,
   "kernelKilled": false, "leaseRemoved": true, "leaseOwnedByGuard": true}
- 停后：30236 DEAD_CONFIRMED；lease 文件不存在；guard record 不存在；4096 NO_LISTEN

## 3 新 guard 启动（一次，无窗 detached，stdout/stderr 重定向文件）
- launcher rc=0 elapsed 1884ms；{"launched": true, "reason": "spawned_detached", "guardPid": 30380}
- 轮询（probe_ready.py；deadline 120s / 单步 5s+2s / stall 45s 标定 / avail≥6144）
  t=0.0  lease=null guardState=starting
  t=5.05 lease=ready kernelPid=26108 alive=true healthCode=200
- READY 时刻 = 启动后 5.05s；guard seq 3（首轮即 ready；retry 0/42）

## 4 三源核验（逐字）
- lease: state=ready, actualPort=4096, pid=kernelPid=26108, guardPid=30380,
  generation=1, leaseId=ea28271a-26ed-422b-a643-f6da5cf6ce91,
  startedAt=2026-11-16T09:25:36.611422+08:00, asOf=2026-11-16T09:25:46.660801+08:00
- LISTEN 4096: netstat `TCP 127.0.0.1:4096 0.0.0.0:0 LISTENING 26108`
  （仅 IPv4 单条 LISTEN；无 IPv6 LISTEN owner，去重后 owner 唯一 = 26108）
- health: 4096 /api/health → 200 {"healthy":true}；
  8770 /healthz → 200, data.kernelChannel="up", data.kernelBaseUrl="http://127.0.0.1:4096"
  （注：kernelCheckedAtMs=1794736605039 为桥上次自检时间，早于本次重启；桥未主动重检，
   属投影时效注记，不判红、不在本轮范围）
- 血缘: kernel 26108 cmd=`...\opencode.exe serve --port 4096` parent=30380；
  lease.guardPid=30380；kernel_standalone_guard.json.pid=30380 ⇒ 三者一致
- guard record: pid=30380 state=ready seq=3（15s 后 seq=14，retry=0，heartbeat age 199ms）
- runtime_ports.json（只记）: kernel=4096, bridge=8770, api=23333, instanceTag=dev-default,
  pid=27360, asOf=2026-10-30T19:30:06.625Z（陈旧投影，与本轮事实不冲突）

## 5 副作用 / 边界
- 23333: owner 27940（Cherry）前后不变
- 8770: owner 13364（bridge）前后不变
- 5173–5299: 前后均 NO_DEV_LISTEN（未起 dev）
- 新 guard pid=30380；新 kernel pid=26108
- 未按名杀；仅 taskkill /PID 30236 /F（stop_flow 精确单 PID，无 /T）

## 6 日志取证（U-31 生效实证）
- 09:25:35,849 health_probe_fail attempt=1 windowS=30.0 policy="u31-probe/2"（探测窗口生效）
- 09:25:36,613 spawn_ok pid=26108 leaseId=ea28271a-...
- 最后一次 spawn_fail = 09:21:25（旧 guard 旧代码）；重启后 spawn_fail = 0
- 09:24:06 后旧 probe_miss 停止（旧 guard 已死）
- guard stdout 仅一行「共享核看护就绪 pid=30380 canonical=4096」；guard stderr 空

## 7 时间/资源
- 关键步骤：stop 2.202s；launch 1.884s；ready 5.05s（轮询总 5.05s）
- 单步最长 = stop 2.202s（≤60s）；无 stall
- avail 最低 = 11402MB（≥6144）；guard RSS 45.6MB，kernel RSS 321.4MB
- 总墙：≤300s 预算内（本轮工具链实测 <190s）

## 8 六值
PASS — lease ready + kernelPid 活 + 4096 health 200 + 三源/血缘一致，一次成功未重试。

## 9 task_id 链
本轮未拉起任何 subagent；本叶自身 task_id 未在本会话上下文中出现 ⇒ 当前不可判定。
