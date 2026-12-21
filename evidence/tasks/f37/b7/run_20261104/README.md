# f37 B7 五项活测（run_20261104）

> 性质：真实回合活测证据包。未改产品代码、未改 `public/`、未改 cherry、未 git 提交。
> 共享核 4096（25096）/ 共享桥 8770（14112）/ 人类 Cherry 23333（26436）**未重启、未触**。
> 私面隔离桥 28772 由本包 `start_private_bridge.py` 启动，结束后按 PID 精确清理（bridge 32560 / worker 30348 已 stopped）。

## 一、B7-1..5 三值表

| 项 | 判据 | 共享 8770 单窗口 | 私面隔离窗口 | 组合 |
|---|---|---|---|---|
| B7-1 | 单趟 <2000ms | **已闭合**（89/44/72/48ms） | **已闭合**（45/35ms 暖；冷启 471ms） | **已闭合** |
| B7-2 | 第二趟 append=0 | **已闭合**（44ms, emitted=0, ledgerDelta=0） | **已闭合**（42/35ms, emitted=0） | **已闭合** |
| B7-3 | 回合 CPU 峰值 <30% 且回落 | **当前不可判定**（bridge 1s 31.2% 仅比 20.3% 空闲基线高 10.9pp，归属 2 被动客户端；worker 9.36%） | **已闭合**（1s: 3.12/6.24%；instant: 7.8/15.6%；quiet 0.6/0.7） | **已闭合（私面）** |
| B7-4 | 0 客户端 CPU <1% | **当前不可判定**（sseClientBusy=2；bridge idle 20.3%） | **已闭合**（0 客户端；15s: bridge 0.5% / worker 0.3%） | **已闭合（私面）** |
| B7-5 | healthz 200（p99<100ms） | **已闭合**（8/8, p99 24.841ms） | **已闭合**（8/8, p99 18.191ms） | **已闭合** |

**结论**：B7 技术面 **5/5 均有真实绿样本**；共享 8770 单窗口 **3/5 绿 + 2 当前不可判定**（环境前置不满足，不判产品红）。f27 CP-V-Value 前置按严格「共享单窗口同时 5/5」口径 = **未满足**；见 `GATE_PACKAGE.json`（选项 A/B/C）。

## 二、真实样本与器械自检

- 真实提示词：`Reply with exactly: OK. Do not call any tools. [b7probe:<sessionId>]`，经桥 `/api/session` + `/prompt` 注入，agent=eureka；**out-of-band 直连桥注入**（R-04#1 显式归因，无渲染层映射属设计内）。
- 共享 run1：session `ses_e5cd5f254ffe5rMG5b9yLdvsbS`，kernel turn completed finish=stop，trips 1531→1535，watermark 10416→10418。
- 私面 run1（冷启）：session `ses_e5ccf84c2ffewbYsIr5oVeAguB`，trip1 **471ms/emitted=12/dirtyRefs=1088**，trip2 **63ms/emitted=0**（canonical 首次 span + 第二趟去重）。
- 私面 run2（暖）：session `ses_e5ccd76ecffeOv7MnaKc7I45b9`，trips 2→4，两趟 46/42ms emitted=0。
- 私面 run3（暖，最终）：session `ses_e5ccc149dffeKiglk4dBxhruPr`，trips 4→6，45/35ms emitted=0；healthz 8/8 200。
- 器械自检（各 run 内 `selfcheck`）：sessionId / promptStatus=200 / turnCompleted / injectionFound（核侧检索 `b7probe:<sid>`）/ worker & bridge PID 活且与 status 一致 / pidsStable / tripsGrew / healthz 采样 ≥5。全部成立。

## 三、红先证（两跑制）

`selftest/redgreen.json`：
- RED 反事实（无 session/无 trip/CPU 高/quiet 高/healthz 0）→ `ok=false`，五项全失败；
- 空洞第二趟（`secondTrip=null`）→ B7-2 判 **当前不可判定**，不得默认通过；
- GREEN 正向（session/trip/second emit=0/CPU 低/0 客户端/healthz 8/8）→ `ok=true`。
`selftest_exit=0`；判据非恒真。

## 四、环境与资源

- 共享 8770 时刻 `sseClientBusy=2`（PID 10480 offset-30 electron dev + 代理 FlClashCore），bridge 8s 空闲基线 **20.3%**；因此共享窗口的 B7-3/B7-4 前置不成立 → 当前不可判定（不判红）。
- 私面隔离桥 28772：连接共享核 4096（只读），私有 ledger/anchors 副本（`private_surface/`），启动 0 SSE 客户端；bridge 15s idle 0.5% / worker 0.3%。
- 运行期 avail 最低 **13419MB**（均 >6144 停手门；spawn 前 13299–14246MB）；单次运行 17–73s（≤5min）；无可见窗（Python 探针 + `CREATE_NO_WINDOW`）。
- 结束清理：私面 bridge 32560 + worker 30348 + conhost 11432/30500 按 PID 精确终止（`stopped.json`）；共享 4096/8770/23333 owner 前后一致。
- **共享面 moving-target**：`u0_http_bridge.py` 运行期被他支线修改（04:43 `7D5B8D3F…` → 04:54 `00B96B79…`，长度不变）；共享桥 PID 14112 启动于 00:59:16，**不是当前源码 head**。本叶未写/未重启/未 kill 共享面；shared 结论按运行态与 build caveat 解读。详见 `snapshots/CONCURRENCY_NOTE.md`。

## 五、复算入口

```powershell
cd D:\eureka_agent
python test_reports/f37/b7/run_20261104/probe_b7_five.py --selftest
# shared (needs 8770/4096 up; may be contaminated by passive clients)
python test_reports/f37/b7/run_20261104/probe_b7_five.py --out test_reports/f37/b7/run_20261104/runs/run1.json
# private isolated (start/stop scripts in this dir)
python test_reports/f37/b7/run_20261104/start_private_bridge.py --port 28772
python test_reports/f37/b7/run_20261104/probe_b7_five.py --base http://127.0.0.1:28772 --b7-dir test_reports/f37/b7/run_20261104/private_surface/b7 --ledger test_reports/f37/b7/run_20261104/private_surface/events.jsonl --out test_reports/f37/b7/run_20261104/runs/private_run3.json
python test_reports/f37/b7/run_20261104/stop_private_bridge.py
```

## 六、文件索引

| 文件 | 内容 |
|---|---|
| `probe_b7_five.py` | 五项探针（红先证/自检/1s 窗口/15s 静默长窗/第二趟非空洞） |
| `selftest/redgreen.json` | 红先证两跑 |
| `runs/run1.json` | 共享 8770 真实回合（B7-1/2/5 绿） |
| `runs/shared_run1_rejudge.json` | 共享窗口 B7-3/4 环境前置不成立的复判 |
| `runs/idle_baseline.json` | 共享 bridge/worker 空闲基线（20.3%/1.4%，2 客户端） |
| `runs/private_run1.json` | 私面冷启（trip1 12 注记 + trip2 0） |
| `runs/private_run2.json` | 私面暖跑（B7-3 双口径 <30%） |
| `runs/private_run3.json` | 私面暖跑最终（五项全绿） |
| `runs/private_idle_15s.json` | 私面 0 客户端 15s 空闲（0.5%/0.3%） |
| `items/B7-*.json` | 逐项证据（shared/private/红先证/自检） |
| `SUMMARY.json` | 五项汇总 |
| `f27_cp_v_value_prereq.json` | f27 前置三值 |
| `GATE_PACKAGE.json` | 闸门包（A/B/C） |
