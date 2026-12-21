# 共享核恢复 Ops — 2026-11-16 重启后（r3）

授权范围：只恢复 4096 + lease；不启动 dev；不碰 23333；失败一次即停。

## 1. 初始状态（只读预检，12:15:18）
- 4096/8770/23333 LISTEN 计数 = 0（Get-NetTCPConnection，无 -First 截断；器械自检：全机 TOTAL_LISTEN_COUNT=28，控制口 49668 命中 2 条 → 过滤链有效）
- 旧 PID：26108（kernel）DEAD；30380（guard）DEAD
- lease（重启前陈旧原文）：leaseId=ea28271a-26ed-422b-a643-f6da5cf6ce91, guardPid=30380, kernelPid=26108, actualPort=4096, state=ready, generation=1, guardSeq=1482, asOf=2026-11-16T11:30:03.186524+08:00
- guard record 陈旧：pid=30380, state=ready, seq=1481, heartbeatAtMs=1794799798160 (11:29:58), retry.total=0
- `--status`（rc=0, 3.94s）：`{"guardPresent": true, ..., "guard": {"pid": 30380, "alive": false, ...}, "lease": {... "asOf": "2026-11-16T11:30:03.186524+08:00"}, "kernelHealthy": false, "freshness": "blind", "nowMinusHeartbeatMs": 2732468}`
- 文件：preflight_status_before.txt

## 2. 旧 guard stop
- 未执行 `--stop`：30380 精确探活 DEAD（两次：12:15:18 / 12:16:2x）→ 按指令跳过。
- guard 启动时自行清陈旧 lease（events: `stale_lease` leaseId=ea28271a... pid=26108 @12:16:34.960）。

## 3. 启动一次（12:16:31.439）
命令：`python -m 模块0_核适配层.u0_kernel_standalone --guard-stdout <evid>\guard_stdout.log --guard-stderr <evid>\guard_stderr.log --stdout <evid>\kernel_stdout.log --stderr <evid>\kernel_stderr.log --wait-ready 20`
- rc=0，3.67s，`{"launched": true, "reason": "ready", "guardPid": 19112, "ready": true}`
- 新 guard PID = 19112；新 kernel PID = 15880
- lease ready 首证：events `spawn_ok` 12:16:37.119（leaseId=a05f9419-b285-4c9b-8a51-d1d99260632b）；lease.startedAt=12:16:37.118
- 启动期 events：spawn 12:16:35.275 → health_probe_fail(1, urlopen timeout 1.0s) 12:16:36.356 → spawn_ok 12:16:37.119

## 4. 三源 + 血缘 + 投影（12:18:37 / 稳定性复核 12:19:07）
lease：state=ready, leaseId=a05f9419-b285-4c9b-8a51-d1d99260632b, guardPid=19112, kernelPid=15880, actualPort=4096, canonicalPort=4096, generation=1, guardSeq=25→31, adopted=false, fallback.used=false, anomaly=null, asOf=12:19:07.656
LISTEN(4096)：127.0.0.1:4096 owner=15880，去重 owner 数=1（无 IPv6 条目）
HEALTH：GET http://127.0.0.1:4096/api/health → 200 `{"healthy":true}`
血缘：kernel 15880 PPID=19112 == lease.guardPid == guard record pid（三项 True）；guard 19112 PPID=26588（launcher，已 DEAD → 全脱离成立）
guard record：pid=19112, state=ready, seq=31, retry.total=0, quiesced=false
runtime_ports.json（只记）：未更新，LastWrite=2026-10-31 03:30:06, instanceTag=dev-default, pid=27360, ports{kernel:4096, bridge:8770, api:23333, vite:5173}

## 5. 副作用面
23333 LISTEN_COUNT=0；8770 LISTEN_COUNT=0（DOWN，本轮未启动）；5173/5200-5299 LISTEN=0；起 dev 次数 = 0

## 6. 六值结论
**PASS**

## 7. 器械自检 / 红先证
- 监听查询：控制口命中（见 §1）→ 观测动作确实发生
- health 探针：红侧 8770/23333 均抛异常（probe_can_fail=True）；绿侧 4096=200 → 非恒真
- 就绪判据红侧：预检同形判据为 not-ready（陈旧 lease + 死 kernel + 无监听）
- **器械缺陷如实登记（D-T2）**：首轮 poll_ready.ps1 两处缺陷——① 未 `Add-Type System.Net.Http`（HttpClient 类型不可用，health 探测从未真正执行）；② .ps1 内中文路径字面量在 PS 5.1 按 ANSI 读取成乱码 → lease 读不到。该轮 `STALL` 属**器械假红，不是产品红**。修正后复跑 → READY（rc=0）。产品代码未改。
- 路径编码：guard record 磁盘原文 UTF-8 正常（`contains_utf8_模块_bytes=True`）；控制台显示的 `ģ��0_�������` 仅为显示层乱码，非功能缺陷。

## 8. 耗时 / 资源
- 恢复动作（launch→ready）：约 5.7s；验证完成至稳定复核：12:16:31 → 12:19:07 ≈ 156s
- 本次 ops 全程：12:15:18 → 12:19:07 ≈ 229s（≤300s）
- 单步最长：poll 55s 墙（实际 31s）；launch 3.7s（≤60s）
- avail 最低：11286.9MB（起 11286.9 / 末 12475.7；≥6144）

## 9. 证据清单（本目录）
preflight_status_before.txt / launch_result.json / guard_stdout.log / guard_stderr.log / kernel_stdout.log / kernel_stderr.log / poll_iterations.jsonl / verify_threesource.txt / runtime_ports_projection.txt / poll_ready.ps1 / _enc_probe.py / recovery_report.md
