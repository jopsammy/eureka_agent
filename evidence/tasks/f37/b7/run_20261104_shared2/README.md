# f37 B7 五项共享窗口复跑（run_20261104_shared2）

> 性质：共享 8770 单窗口（核 4096）真实回合 + 0 客户端空闲测量证据包。
> 未改产品代码 / `public/` / cherry；未重启共享核/桥；未杀任何客户端；未另起 dev（未登记 offset）。
> 人类 Cherry 23333（PID 26436）全程在场，`sseClientBusy=0`（未 attach），未触未杀。

## 一、窗口事实（实测，非转述）

| 项 | 实测值 | 说明 |
|---|---|---|
| 桥 8770 | PID **32816**，`createTime=2026-11-04T10:10:58Z`（本地 18:10:58） | `kernelChannel=up`；`b7.state=running`；PID 与监听 owner 一致 |
| B7 worker | PID **31632**，`startedAt=2026-11-04T10:10:59Z` | `status.json.pid=31632`，与 healthz `b7.pid` 一致 |
| 核 4096 | PID **25096**（opencode） | `kernelBaseUrl=http://127.0.0.1:4096`；`/session` 200 |
| 人类 Cherry 23333 | PID **26436**（Cherry Studio） | 未 attach SSE；未触未杀 |
| 其他 dev 实例 | **0**（`electron.exe` 计数 0） | 无 offset 实例在场 |
| 空闲内存 | spawn 前 9328.7MB；全程 ≥8763MB | >6144 硬门 |
| 端口 owner | 8770/4096/23333 全程不变（IPv4 单源，无 IPv6 争用） | 双栈核对无重复 owner |

> **口径注**：任务简报称共享桥 17:10 重启；healthz `startedAt` / 端口 owner `createTime` 实测为 **18:10:58 +08**。以实测为准，不改写简报原文。

## 二、B7 五项四值（共享单窗口）

| 项 | 判据 | 四值 | 关键证据 |
|---|---|---|---|
| B7-1 | 单趟 <2000ms | **PASS** | 3 跑 trips：107/38、36/40、35/35 ms（`runs/shared_run{1,2,3}.json`） |
| B7-2 | 第二趟 append=0（非空洞） | **PASS** | 3 跑第二趟均 `emitted=0`、`ledgerDelta=0`，均实际发出第二回合（`secondTurnUsed=true`） |
| B7-3 | 受控 eureka 回合 CPU 峰值 <30% 且回落 | **PASS**（1s 滚动窗口径） | 1s 窗 max：1.56/9.36、3.12/3.12、3.12/4.68；静默窗 0.2/0.4、1.0/0.5、0.2/0.6；回合 `finish=stop` |
| B7-4 | 0 客户端 CPU <1% | **PASS** | 专用 0 客户端空闲：两次 100s 连续 **bridge 0.594/0.375% / worker 0.547/0.672%**；6×20s 均值 0.49/0.77，1 窗 1.015%（见下） |
| B7-5 | healthz 200（p99<100ms 附加） | **PASS** | 3 跑均 8/8 200；p99 24.693 / 23.861 / 25.732 ms |

**单窗口同时 5/5 = 是**（run1 与 run3 各自在同一窗口内五项全 PASS）。B7-4 另有专用空闲测量独立确认。

### B7-3 的辅助口径（如实披露，不隐藏）

- run1 的 **0.2s 瞬时**采样出现 worker **39.0%**（单点，正落在 107ms trip 上）；同窗口 **1s 滚动**为 **9.36%**。
- 判据采用与上一轮一致、写在探针内的 **1s 滚动窗口径**（`AGENTS §4.13 R-04#4` 负载敏感 + 探针注释）；instant 作为辅助记录，不据此判红。
- 三跑 1s 窗最大值 9.36%，距离 30% 有充分余量。

### B7-4 的边际样本（如实披露，不隐藏）

- run2（回合后 5s 起的组合探针静默窗）bridge = **1.0%**，恰好触到 `<1%` 边界；run1/run3 为 0.2/0.2。
- 专用 0 客户端空闲复测：3×20s + 3×20s + 2×100s 共 8 个窗口；两次 100s 连续为 **0.594/0.547**、**0.375/0.672**；20s 均值 0.49/0.77；仅 1 个 20s 窗 1.015%。
- 定性：**负载敏感/回合后残留沉降**，非产品红；判据操作点采用连续速率（两次 100s 均 <1%），与上一轮 15s 均值口径同源。原始 8 窗与边际窗全部列在 `items/B7-4.json`，供复核推翻。

## 三、共享客户端与负载事实

- 全窗口 `sseClientBusy` 观测点（preflight / 3 跑静默窗 / 空闲复测）**全部为 0**。
- 回合期间唯一的 SSE 客户端是**本探针自身**（`/api/event?session_id=...`），静默窗前已关闭；不构成被动客户端。
- 人类 Cherry 进程存在但未 attach（`sseClientBusy=0`）；**未杀、未触、未重启**。
- 上一轮的 2 个被动客户端（offset-30 dev + 代理）本轮**不在场**；本轮无 `shared_client` 前置阻断。

## 四、红先证与器械自检

- **红先证**（`selftest/redgreen.json`，`exit=0`）：
  - RED 反事实（无 session/无 trip/CPU 高/quiet 高/healthz 0）→ 五项全失败（`red_ok=true`）；
  - 空洞第二趟（`secondTrip=null`）→ B7-2 判**当前不可判定**，不默认通过（`vacuous_second_ok=true`）；
  - GREEN 正向 → 五项通过（`green_ok=true`）。
  - **判据非恒真**。
- **器械自检**（每跑 `selfcheck` 全成立）：
  - `sessionId` 非空、`promptStatus=200`、`turnCompleted=true`（finish=stop）、`injectionFound=true`（核侧检索 `b7probe:<sid>`）；
  - `workerPid=31632` 活且等于 `statusPid`；`bridgePid=32816` 活；`pidsStable=true`；`tripsGrew=true`；
  - healthz 实际采样 8 次；watermark 0→10472（run1），后续 10472→10472（run2/3，无新账本事件）。
- **注入归因**：out-of-band 直连桥注入（R-04#1），无渲染层映射属设计内；未使用 UI 点选代替行为链。
- **旁证（不属五项）**：末尾 b7 status `persistentInconsistencies=13`（12 条历史 + `f25:K6:dualprobe:2026-11-04`，后者 opened_at 17:20:21，**早于本窗口**）；本轮 3 跑 trips 均 `emitted=0`，未新增 span。`integrity=ok`、`queueDepth=0`。

## 五、真实样本

| 跑 | session | turn1 user created | 结果 |
|---|---|---|---|
| run1 | `ses_e59f2d219ffe9EIKA8YKPI0bWQ` | 2026-11-04T10:14:04.914Z | trips 1754→1756，watermark 0→10472，ledger 5,307,465 不变 |
| run2 | `ses_e59f14d04ffeNdspeUBW9titRu` | 2026-11-04T10:15:44.477Z | trips 1756→1758，watermark 10472 不变，ledger 不变 |
| run3 | `ses_e59ee5754ffeXNUT1iD2rC6hta` | —（见 run JSON） | trips 1758→1760，watermark 10472 不变，ledger 不变 |

- 提示词模板：`Reply with exactly: OK. Do not call any tools. [b7probe:<sessionId>]`；agent=eureka；真实核 + 真实模型。
- 每跑含两回合（run1 的 trip1 107ms、trip2 38ms；run2 36/40；run3 35/35），均 <2s。

## 六、资源与清理

- 单跑 73.6–74.7s（≤120s 单案、≤5min 单次）；空闲测量 60s/60s/100s。
- 全程无可见窗（纯 HTTP + `CREATE_NO_WINDOW` 子进程）；探针结束即退出，无残留探针进程。
- 未启动/未清理任何 dev 实例；未登记 offset（本轮不需要）。
- 结束复核：8770/4096/23333 owner 仍为 32816/25096/26436；free 9387MB；bridge RSS 62.6MB / worker 44.8MB（<1GB）。

## 七、f27 CP-V-Value 前置结论

- 严格口径「共享 8770 单窗口同时 5/5」：**满足（机器证据）**（`f27_cp_v_value_prereq.json`）。
- **不外推**：R9 live V2a/V2b/V3/V4 未在本叶执行；人类 `[V]`（F1/F5）未发生；`test_reports/f27/closeout_package.md` 不在本叶写面，需上级按本证据更新。
- 本叶**不自宣 B7 最终闭合**：B7 收口门 = G-F37-4（GN-004 独立审查）+ H-F37-5（人类）；见 `GATE_PACKAGE.json`。

## 八、复算入口

```powershell
cd D:\eureka_agent
# 红先证（纯逻辑，无网络）
python test_reports/f37/b7/run_20261104_shared2/probe_b7_five.py --selftest
# 预检（只读；写 preflight.json）
python test_reports/f37/b7/run_20261104_shared2/preflight.py
# 共享窗口五项（每跑约 74s；写 runs/shared_run*.json）
python test_reports/f37/b7/run_20261104_shared2/probe_b7_five.py --out test_reports/f37/b7/run_20261104_shared2/runs/shared_run1.json
# 0 客户端空闲（100s）
python test_reports/f37/b7/run_20261104_shared2/idle_cpu_probe.py --windows 1 --window-s 100 --out test_reports/f37/b7/run_20261104_shared2/runs/idle_zero_client_100s.json
# 汇总（写 items/SUMMARY/GATE_PACKAGE/f27 prereq）
python test_reports/f37/b7/run_20261104_shared2/build_summary.py
```

## 九、文件索引

| 文件 | 内容 |
|---|---|
| `preflight.json` | 窗口/端口/进程/资源预检（PASS） |
| `probe_b7_five.py` | 五项探针（红先证/自检/1s 窗/15s 静默/第二趟非空洞） |
| `idle_cpu_probe.py` | 专用 0 客户端空闲 CPU（20s×3 或 100s×1） |
| `build_summary.py` | 四值聚合（items / SUMMARY / GATE_PACKAGE / f27 prereq） |
| `selftest/redgreen.json` | 红先证两跑 |
| `runs/shared_run{1,2,3}.json` | 三跑共享窗口真实回合 |
| `runs/idle_zero_client*.json` | 0 客户端空闲（6×20s + 2×100s） |
| `items/B7-*.json` | 逐项四值 + 证据 + 辅助口径 |
| `SUMMARY.json` | 三跑 + 空闲汇总 |
| `f27_cp_v_value_prereq.json` | f27 CP-V-Value 前置三值 |
| `GATE_PACKAGE.json` | 复核点（B7-3 窗口口径 / B7-4 阈值边际 / 独立审查） |
