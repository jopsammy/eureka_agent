# W10-4a/W10-4a2 证据索引 —— craft 候选（§B-增补12 拟）与 AGENTS.md v28 草案用证

> 批：F21 R10 W10-4a（草拟）→ **W10-4a2（草稿修订，2026-10-08 晚）**。产出落点 = `test_reports/f21/r10/w10_4/`。
> 用途：为 `craft_candidates_w10.md` 与 `agents_v28_draft.md` 的全部引用提供**逐条证据路径 + 证明对象**；供 GN-004 通道审查与主线程落盘时核验。
> **修订（W10-4a2）**：增补 **W10-5 证据树**（§一-7）· **两 episode 协同锚点**（§一-8）· **2026-10-08 17:13 崩溃事件取证**（§一-9 + `crash_evidence_20261008.md` / `crash_evidence_20261008_raw.json`）；原 W10-1~3 各表保留不动。
> 纪律：全部引用为**只读**；除本目录草案/取证文件外未写任何工程资产（未触碰 AGENTS.md / 族手册 / public / rules / current-note.md）。

---

## 一、主证据表（按来源档）

### 1. W10-1（归因 + 预算；`test_reports/f21/r10/w10_1/`）

| 证据路径 | 证明什么 | 用于 |
|---|---|---|
| `w10_1/w10_1_report.md` | 阻塞归因（11 案例 8/1/2；策略相关 9/11≈82%）· f17 门禁 16/16 进程因、6/16 内存伴因、0 端口因 · 单实例实测方法（受控、零残留、核未拉起）· N 预算与瓶颈序 · 收窄口径 | B-65 / B-67 / AGENTS §4.15（默认并行、真阻塞、预算） |
| `w10_1/attribution.json` | 16 检查明细（四窗口）+ 11 案例表 + quantification（policy_ratio=0.82 等）+ narrowing_proposal（真阻塞五类） | B-65（可复算数字源） |
| `w10_1/budget.json` | machine（total 28356 / prelaunch 15318 / 背景 4 agent 宿主 ~4.3GB）· single_instance（2641.7MB / 15 进程 / vite 链 1597 / electron-vite node 1434.5 / 稳态 1575 / 峰值 2897 / boot 80.6s）· budget_table N=1~6 · recommendations（24/48/32）· floors（6144/8192） | B-67 / B-68 / AGENTS §4.15（预算与 spawn 门、桥参数） |
| `w10_1/parallel_plan.md` | W10-3 配方（offset 选取避让段与建议 320/340/360 · Gate A 五检 · 注入四环断言 · 器械自检 · 收窄口径 · F17 并存观测纪律） | B-66 / B-72 / AGENTS §4.15（offset 领用、真阻塞） |
| `w10_1/snapshots/{env_before,prelaunch,mid,steady,after,final,post_check}.json` | 内存/进程前后快照时间线（avail 15318→12421→13743→15908→16206） | B-67（净增量复算） |
| `w10_1/snapshots/tree_steady.json` | 15 进程逐条（PID/PPID/WS/cmdline）——单实例分量拆分依据 | B-67（分量与归属） |
| `w10_1/snapshots/measure_220.log` / `start_dev_220.log` | 受控测量与关闭记录（零残留复核） | B-67（器械自检） |

### 2. W10-2（桥容量 + 停滞归因；`test_reports/f21/r10/w10_2/` + 变更档）

| 证据路径 | 证明什么 | 用于 |
|---|---|---|
| `.trae/documents/20261008_模块0_桥容量参数化增强.md` | 单点定义方案（24/48/32 + `EUREKA_BRIDGE_` 前缀统一 + 旧名兼容 + SSE=2×worker）· 结果（RED 7f/4p→GREEN 11p）· §4 停滞七次复现归因 + noreconcile 对照 + T-17 最小复现 · §7 残余（offset 领用移交 W10-4） | B-68 / B-74 / AGENTS §4.15（桥参数、协调触发来源） |
| `w10_2/logs/red_w10_2.txt` / `green_w10_2.txt` / `finish_capacity_new.txt` | 红先证两跑（旧码 × 新判据 7 failed；产线 11 passed） | B-68（判据可红） |
| `w10_2/sha256_final.json` / `pre_snapshot/` | 5 文件终版哈希 + 3 文件改前快照（回滚依据） | B-68（可回滚） |
| `w10_2/logs/finish_diag_repro.txt` / `finish_diag_noreconcile.txt` | 停滞对照实验：repro 64s 停滞 vs noreconcile 2.40s 全绿（R3 peak=32） | B-74（因果定谳） |
| `w10_2/logs/diag_finish_stall_r3_threads.txt` | R3 停滞期线程转储（7 条半开连接 handler 卡住） | B-74 |
| `w10_2/logs/finish_timing.txt` / `finish_http_bridge.txt` | 背离指纹：测试 1.37s / 进程 208.87s；47.87s / 201.37s | B-74 |
| `w10_2/scripts/diag_w10_2_stall_r3.py` | 停滞复现器（repro / noreconcile 两模式，可复算） | B-74 |

### 3. W10-3（并行实测；`test_reports/f21/r10/w10_3/`）

| 证据路径 | 证明什么 | 用于 |
|---|---|---|
| `w10_3/w10_3_report.md` | 验收六项全达成 · 事件 A（260 首启 5600<6144 受阻未盲启）· 事件 B（16:03:39 F20 受控重载连带）· 并发回合四环（r2/r3）· 通道 B 三档 · 自检/红先证（20/20）· §六残余 · §七 N-A~N-E | 全部候选 + AGENTS §4.15 |
| `w10_3/memory_timeline.md` | avail 时间线（9409→…→6414 稳态；spawn 门记录 7123/9450/7939）· 事件 B 连带注（launcher 24940/28708 被杀 → 断管 EPIPE） | B-67 / B-69 / AGENTS §4.15（预算门、清场禁忌） |
| `w10_3/rounds/r2_2i_summary.json` + `r2_2i_turn_{220,240}.json` · `r3_3i_summary.json` + `r3_3i_turn_{220,240,260}.json` | 并发真实回合：t_enter 差 0.06s / 1.02s；DB 三件套；POST len=54 含 needle；DOM 互斥 | B-66 / B-72 |
| `w10_3/rounds/db_excerpt.json` | 5 needle × 三件套（user/tool/asst）逐行——会话隔离、无跨实例串证 | B-66 / B-72 |
| `w10_3/rounds/port_owner_check.json`（前/后） | 11/11 端口单 owner + 树归属对应；关闭后全释放 | B-66 |
| `w10_3/snapshots/steady_3i.json` | 三实例稳态 9 端口各单 owner + avail 6414≥6144 | B-66 / B-67 |
| `w10_3/snapshots/ps_tree_now.json` | 事件 B 后进程树现状（连带证据） | B-69 |
| `w10_3/snapshots/gate_recheck_260.json` | 260 首启受阻登记（5600<6144 未盲启） | B-67（spawn 门执行样本） |
| `w10_3/scripts/applog_check.py` | EPIPE 状态速查器（app 日志行数/EPIPE 计数/last_ts）——降级指纹复核工具 | B-69 |
| `test_reports/instances/dev-2xx/userData/logs/app.*.log` | EPIPE 原始行计数（dev-220 风暴 10455 行） | B-69 |
| `w10_3/scripts/turn_probe.py` | 注入配方硬化实现（bring_to_front + JS focus 回退 + 回读 + insert_text/native-setter 回退链） | B-72 |
| `w10_3/redfirst/redfirst_w10_3.json` | 红先证 20/20 有区分力（RED=AssertionError + GREEN） | B-72 / B-73（判据可红） |
| `w10_3/bridge/burst_n{8,16,18}.json` | 并发订阅三档：200×N、头延迟 0.94/1.53/1.65s、首字节 1.07/1.78/1.99s、回落基线 5、CLOSE_WAIT=0 | B-68 / B-73 |
| `w10_3/bridge/bridge_log_excerpt.txt` | 桥日志逐条 GET /api/event 200（16:29~16:34 全档） | B-73 |
| `w10_3/bridge/instrument_false_red_n8.txt` | 器械假红两跑留档（http.client 缺陷 8×None → 修复后 8×200） | B-73 |
| `w10_3/rounds/kernel_launch.json` | 核 4096 拉起记录（含 bg env） | B-70 |
| `w10_3/snapshots/kernel_up.json` | 核就绪快照（核口解析） | B-70 |
| `w10_3/frames/dev-{220,240,260}_rounds.png` | 呈现层证据帧（含各实例 needle） | B-72（呈现环） |
| `w10_3/frames/setup_dev-2xx.json` | 实例 setup/onboarding 记录 | 器械自检（reload 类） |

### 4. 蓝窗事件（装置禁可见窗）

| 证据路径 | 证明什么 | 用于 |
|---|---|---|
| `.trae/documents/20261008_模块0_蓝窗风暴再发与F20轮询源抑制.md` | 弹窗源定位（F20 live 110s 轮询 powershell 无旗标）· guard 重臂（pid 26596 @15:46:24）· 签名与防误伤边界 · 观察窗验证 · **红先证豁免登记** | B-71 / AGENTS §4.15（禁可见窗、兜底） |
| `test_reports/f21/r10/ps_burst_guard.py` | 看护闸实现（psutil + ctypes EnumWindows + SW_HIDE + 记账 + 0.12s 轮询 + STOP 文件） | B-71 |
| `test_reports/f21/r10/ps_guard.log` | guard 启停与 HIDE 记账证据 | B-71 |
| `test_reports/f20_live/wave/b63d_*.json`（只读引用） | F20 活动时间线（15:42~15:47 与轮询节奏吻合） | B-71（源侧 hand-off 依据） |

### 5. F17 / F19 hand-off 面（对账边界；`test_reports/f21/r10/w2_render/`）

| 证据路径 | 证明什么 | 用于 |
|---|---|---|
| `w2_render/w2_report.md` | 2026-10-08 凌晨 dev-100 事件：投递链积压（时延 3m28s~8m24s）+ 配对表跨回合失配（非 F21 引入；F17 主修 / F19 补强）· U1 积压段位未定位（候选含共享桥吞吐）· U3 峰值规模阈值未标定 | **边界声明**：多开预算（B-67）只管 dev 实例 footprint；共享桥在超高峰值（12-16 并行子会话）下的投递吞吐风险仍开放（F17 域）；多开协调（§4.15）与投递积压归因**不混账** |
| `w2_render/fix_proposal.md`（引用） | F17/F19 修复提案与回归配方设计 | 同上（非本批采纳，仅边界） |

### 6. 立案 / 纪律 / 基线档

| 证据路径 | 证明什么 | 用于 |
|---|---|---|
| `.trae/documents/20261008_模块0_多开并行活测能力落实.md` | W10 立案（人类指令语义保真 + W10-1~4 工作流 + 验收/回滚） | AGENTS v28 条目来源 |
| `.trae/documents/20261008_模块0_F21五轮不通过问题登记与R10策略.md` §「追加批 W10」 | R10 策略与 W10 立案表述 | 同上 |
| `.trae/specs/f21-ide-workbench/tasks.md` L150-153 / `note.md` R10 行 / `checklist.md` L141 | W10-1~4 状态台账（W10-4 = craft + AGENTS.md v28） | 交付口径 |
| `AGENTS.md`（v27，本草案基线） | §4.3 第四级结构 · §4.13/§4.14 体例 · 修订记录体例 · §六 接续入口 | agents_v28_draft 的直接依据（未修改） |
| `.trae/documents/工艺锚点族/10_机器活测与对账手册.md`（至 §B-增补11 / B-64 = 213,661B / 1388 行） | 拟入册格式（§B-增补11 同型）· 去重基线 · 体量阈值评估依据 | craft 候选入册格式 |
| `test_reports/f17_r4/d/r6/b2/p4/gate_blocked_evidence.json` / `gate_wait_log.jsonl`（只读） | f17 门禁 16 次阻塞原始证据（进程数因/内存/端口字段） | B-65 |

### 7. W10-5（桥 backlog + 计数器 + 独立看护；`test_reports/f21/r10/w10_5/` + 变更档；2026-10-08 晚）

| 证据路径 | 证明什么 | 用于 |
|---|---|---|
| `.trae/documents/20261008_模块0_桥backlog与独立看护收敛.md` | backlog 128 方案与结果 · RED 8f/2p → GREEN 10/10 + 13/13 · C4 标定段（首版 flaky → 确定性口径）· §7 资源护栏记录 | B-68 更新 / B-75 / B-76 / AGENTS §4.15 |
| `w10_5/runbook_transition.md` | 受控过渡操作单（独立看护接管 8770；本批不执行；精确单 PID；回退 (a)） | B-68 更新 / AGENTS（独立桥看护） |
| `w10_5/sha256_pre.json` / `sha256_final.json` | 改前/终版哈希（回滚依据；5 文件 + 3 脚本） | B-68 更新 |
| `w10_5/pre_snapshot/` / `red_env/` | 改前原文 +「改前码 × 新判据」RED 环境副本 | B-68 更新 |
| `w10_5/scripts/probe_client_diff.py` | 确定性口径标定探针（conn 1.5s < hold 4s；3×3 重复） | B-75 |
| `w10_5/scripts/probe_backlog_saturation.py` | 首版分型探针（flaky 证据源） | B-75 |
| `w10_5/scripts/counterfactual_w10_5.py` | 反事实 6 项（新码 × 旧断言全 `AssertionError`） | B-68 更新 |
| `w10_5/scripts/demo_bridge_counters.py` | 计数器演示（accepted 1→3→4 单调递增） | B-68 更新 |
| `w10_5/logs/probe_backlog_saturation.txt` + `_clean.txt` | 首版/clean 饱和结果（backlog=5 ⇒ 6 ok / 34 fail；128 ⇒ 40/40） | B-75 |
| `w10_5/logs/probe_client_diff_calibration.txt` | 3×3 标定（5 ⇒ 33~34 timeout / 6~7 ok；128 ⇒ 40/40 ×3） | B-75 |
| `w10_5/logs/demo_bridge_counters.txt` | healthz `bridgeCounters` 增量演示（listenBacklog=128 / workerCapacity=24） | B-68 更新 |
| `w10_5/logs/red_backlog_run2.txt` / `green_backlog_run2.txt` / `green_standalone_run2.txt` | 红绿两跑：8 failed/2 passed → 10 passed + 13 passed | B-68 更新 |
| `w10_5/logs/red_standalone_run1.txt` | 新能力缺席的如实红（1 collection error） | B-68 更新 |
| `w10_5/logs/counterfactual_w10_5.txt` + `counterfactual_result.json` | 反事实 6/6 红（`counterfactual_red: true`） | B-68 更新 |
| `w10_5/logs/*.txt`（`[I7-res]` 行） | 资源护栏逐步记录（RSS 峰值 ≤77.6MB；avail 最低 15.03GB；零告警） | B-76 |
| `w10_5/logs/regress_*.txt`（9 套件） | 回归矩阵（capacity/SSE/http_bridge/timing/blackbox 等；1 项已知陈旧） | B-68 更新（边界） |

### 8. 两 episode 协同锚点（F20×F21；仅在飞无本批写）

| 证据路径 | 证明什么 | 用于 |
|---|---|---|
| `.trae/documents/20261008_模块0_F20F21_桥容量与停止链收敛协同.md`（episode A） | F2 让位 F21 桥容量域 · W10-2 未覆盖 backlog 定谳 · G1 红/P1' v3 · 未决 #1~#4 答复与收束登记 | B-68 更新 / B-75 / AGENTS §4.15 |
| `.trae/documents/20261008_模块0_F21F20_多开共存与清场纪律协同.md`（episode B） | E1~E3 确认 · F20 §9 承诺（无窗旗标 / 清场 PID 白名单 / 独立桥看护 (b)）· §9.3 两条 v28 建议 · §9.4 backlog+计数器反请求 · §10 F21 答复（全采纳）· §11.1 共识 7/7 · §12 F20 ack + 双方解冻 | B-68 更新 / B-69 / B-71 / B-75 / B-76 / AGENTS §4.15 |

### 9. 崩溃事件取证（2026-10-08 17:13 意外关机；本目录新增）

| 证据路径 | 证明什么 | 用于 |
|---|---|---|
| `w10_4/crash_evidence_20261008.md` | 取证记录：Kernel-Power 41 @17:14:27（RecordId 51451）· 6008「上一次系统在 17:13:01 的关闭是意外的」· 6013 启动 12s · 无 1001 BugCheck / 无 1074 干净关机 · 无 minidump / 无 MEMORY.DMP · 归因未定（预防性护栏依据） | B-76 / AGENTS 资源护栏 |
| `w10_4/crash_evidence_20261008_raw.json` | Get-WinEvent 原始导出（41/6008/6005/6013 四事件全文与属性；可复算） | 同上 |

---

## 二、关键数字速查（含源）

| 数字 | 值 | 源 |
|---|---|---|
| 策略相关占比（案例级） | 9/11 ≈ 82%（纯策略 8 / 混合 1 / 纯物理·技术 2） | w10_1/attribution.json |
| f17 门禁检查级 | 进程数因 16/16；内存伴因 6/16（37.5%）；端口 0/16；推迟 ~3h43m | w10_1/attribution.json + w10_1_report §1.1 |
| 单实例 footprint | ≈2642MB / 15 进程；vite 链 1597（electron-vite node 1434.5 = 54%）；稳态净增 ~1575MB；启动峰值 ~2897MB；boot 80.6s | w10_1/budget.json |
| N 预算 | 安全 3 / 推荐 4 / 边界 5 / 超 6；floor 6144（软 8192） | w10_1/budget.json |
| spawn 门实测 | 7123 / 9450 / 7939（重启链路）；稳态 6414；受阻样本 5600（未盲启） | w10_3/memory_timeline.md |
| 桥容量 | worker 24 / SSE 池 48 / HTTP 池 32；SSE=2×worker；RED 7f/4p→GREEN 11p | w10_2 档 + logs |
| 并发订阅 | n8/n16/n18 全 200；头延迟 0.94/1.53/1.65s；首字节 max 1.07/1.78/1.99s；回落基线 5；CLOSE_WAIT=0 | w10_3/bridge/burst_*.json |
| 并发回合 | r2 t_enter 差 0.06s；r3 差 1.02s；5/5 PASS；DOM 互斥 | w10_3/rounds/*_summary.json |
| EPIPE 降级 | dev-220 app 日志 10455 行；CDP 挂起 + 注入失效 | w10_3 报告 §一 + applog_check.py |
| 停滞背离指纹 | 1.37s/208.87s；47.87s/201.37s；repro 64s vs noreconcile 2.40s | w10_2/logs |
| 桥 backlog 标定（W10-5） | 5 ⇒ 6~7 ok / 33~34 fail；128 ⇒ 40/40 ok（3×3） | w10_5/logs/probe_client_diff_calibration.txt |
| W10-5 RED→GREEN | red 8f/2p（+standalone 1 collection error）→ green 10/10 + 13/13；反事实 6/6 | w10_5/logs |
| 资源护栏实测（W10-5） | RSS 峰值 ≤77.6MB；avail 最低 15.03GB；零告警 | w10_5/logs `[I7-res]` 行 |
| 桥参数终态（W10-5） | workers 24 / SSE 48 / HTTP 32 / backlog 128；healthz `bridgeCounters` | w10_5/sha256_final.json + 变更档 |
| 崩溃事件 | 非正常关机 2026-10-08 17:13:01；41 @17:14:27；无 minidump | w10_4/crash_evidence_20261008.md |

---

## 三、复算命令（供 GN-004 抽查）

```powershell
# 归因数字复算
python -c "import json;d=json.load(open(r'test_reports/f21/r10/w10_1/attribution.json',encoding='utf-8'));print(d['quantification'])"

# 预算表复算
python -c "import json;d=json.load(open(r'test_reports/f21/r10/w10_1/budget.json',encoding='utf-8'));print(d['single_instance']['headline']);print(d['budget_table'])"

# 并发订阅三档复算
python -c "import json;[print(n,json.load(open(f'test_reports/f21/r10/w10_3/bridge/burst_n{n}.json',encoding='utf-8'))) for n in (8,16,18)]"

# 降级指纹复核（EPIPE 计数；只读）
python test_reports/f21/r10/w10_3/scripts/applog_check.py 220 240

# 端口 owner 复核（脚本参数以源文件为准）
python test_reports/f21/r10/w10_3/scripts/port_owner_check.py

# W10-5：确定性口径标定复算（隔离随机口；自带资源护栏）
python test_reports/f21/r10/w10_5/scripts/probe_client_diff.py

# W10-5 证据解码（UTF-16 日志）
python -c "print(open(r'test_reports/f21/r10/w10_5/logs/probe_client_diff_calibration.txt','rb').read().decode('utf-16'))"
python -c "print(open(r'test_reports/f21/r10/w10_5/logs/probe_backlog_saturation_clean.txt','rb').read().decode('utf-16'))"

# 崩溃事件重新取证（只读）
Get-WinEvent -FilterHashtable @{LogName='System'; ID=41,6008,6005,6013,1074,1001; StartTime=(Get-Date '2026-10-08 16:50:00')} -ErrorAction SilentlyContinue | Sort-Object TimeCreated | Format-List Id,ProviderName,TimeCreated,RecordId
Get-ChildItem 'C:\Windows\Minidump' -ErrorAction SilentlyContinue; Test-Path 'C:\Windows\MEMORY.DMP'
```

---

## 四、残余 / 不可判定（本批如实登记）

1. **F20 清场口径未取证**：哪条脚本/什么匹配规则杀掉 `start_dev` 同名进程——现象级证据在档（`ps_tree_now.json` + 断点 16:03:35 + EPIPE 首现），归因于 F20 侧受控重载连带；**精确因果当前不可判定**（w10_3 §六.2）。
2. **旧实例输入异常与 EPIPE 降级的精确因果**：高置信（重启后同配方全绿），但无降解态的受控复现 ⇒ **当前不可判定**（w10_3 §六.3）。
3. **越容量档（n≥25 > worker 24）未实测**：不扰 F20 + 超设计容量；队列语义（不丢/排队）按代码记录为未实测（w10_3 §六.4）。
4. **核内存未实测**：W10-1 记为估计值（840~1536MB 区间，预算取 1024）；W10-3 未补测（w10_1 §七.1）。
5. **桥 worker 上限压测未做**：N≈8~10 上限为推算非实测（w10_1 §七.2）。
6. **CPU 维度未测**：以内存为主（w10_1 §七.3）。
7. **预算表绑定测量时点背景**：背景变化须按公式重算（w10_1 §七.6/7）。
8. **offset 登记机制未裁决**：落点 A/B 为提案（本草案 §四）；连带 **test_reports 治理归类问题** 待人类确认。
9. **红先证豁免登记**：看护闸「构造可见窗→HIDE」现场红证因人类禁令豁免（以逻辑审查 + 下轮真实活动期观测替代）——豁免事实已入档（蓝窗档 §四）。
10. **W10-3 器械假红修复后重跑**：burst 首轮 8×None 系脚本 sock 缺陷，修复后 8×200——影响面已注明（B-73 器械自检项）。
11. **referencing native access violation**（W10-2）：单次、不可稳定复现；是否需产品级防御未判定（w10_2 §7.1）。
12. **共享桥投递积压风险（F17 域）**：W2 报告 U1（积压段位未定位，候选含共享桥吞吐）+ U3（峰值规模阈值未标定）——多开预算不覆盖此风险，边界已在 §一-5 声明。

**W10-5 增量残余（2026-10-08 晚）**：

13. **W10-5 live 过渡未执行（按计划）**：独立看护接管 8770 + backlog live 生效判据（`bridgeCounters.rejected==0` + 零连接级拒连 + 各栈 GES 重连）待协同窗口；runbook 已备（本批不执行）。
14. **多守护竞速未 live 验证**：`miss_threshold=2` 先于栈内 supervisor 3 连失的「优先拿锁」为推理时序 + 既有「锁内 healthz 二次确认 + 端口占用跳过」双保护兜底；未在真实多守护同时在场下验证。
15. **独立看护 `--stop` 首启窗口边角**：guard 恰在 spawn 成功后 / sidecar 落盘前被强杀 → 可能残留孤儿桥（概率极低；runbook §3.3 有孤儿口核查兜底）。
16. **supervisor 生命周期本体未新增测试**（复用既有测试族，不重造）；launcher attach 分支（现桥在场→收养）未在隔离冒烟显式走（留 live 过渡首步观察）。
17. **内核 backlog 溢出拒连对服务端不可见**（诚实边界）：`rejected` 只承载服务端可见失败；内核拒连由 C4 客户端分型取证（B-75）。
18. **17:13 意外关机归因未定**（无 BugCheck 1001 / 无 minidump / 无 MEMORY.DMP）：不作为任何被测变更的因果证据；资源护栏（B-76）为预防性硬约束。

---

## 五、新发现（供主线程 / 主控）

1. **N-A~N-E**（W10-3 §七）：launcher 脆弱单点 / 核口漂移 / 注入配方硬化 / 桥冷启头延迟 / 未绑定模型不阻断——已全部转为本批候选或 §4.15 要点。
2. **族手册 §一 CDP 单点条目的失效条件已触发**（跨批一致性观察）：手册 §一 2026-10-01 增补记「CDP 9333 硬编码、多实例间结构性串行」；实测现状 = `cherry-studio-v1.9/src/main/index.ts:118-126` 已 env/offset 解析（E59·F14d/SB8，2026-10-02：「`EUREKA_CDP_PORT` > offset + base（9333）free_scan」），W10-3 三实例各持本实例 CDP（9333+N）全绿 ⇒ 该条 **失效条件「源码环境变量化改口落地」已满足**，建议随本批入册时**修订该行**（或在 §B-增补12 加互指针）。**未在本草案 12 条候选内单列**，供主线程/GN-004 裁量。
3. **§B 体量已超软线**：族册当前 213,661B（2026-10-07 实测）；本批 12 条同域入册前须按 rules-8 §5.6⑥ 复核拆分评估（上批「再拆预案」登记线：再增同域条目 ≥8 条即评估——本批触发）。
4. **蓝窗再发证明「一次性历史装置」是检查单盲区**：B-46 检查单覆盖「新工具/探针」，本次复发源是 F20 既有一轮性装置（未回溯补旗标）——AGENTS §4.15 已把「历史一次性装置复用前先补旗标」写成规则语义。
5. **多支线共存下「仅自律不足」**：F20 与 F21 两侧均声明零 kill 他路，仍因按名清场连带（或接近连带）——跨支线清场须机制化（PID 白名单/进程组），单靠纪律声明不足（B-69 判据 ④）。
6. **W10-5 落地完成（静态 + mock）**：backlog 128 + `EUREKA_BRIDGE_LISTEN_BACKLOG` 回退口 + healthz `bridgeCounters` + 独立桥看护 launcher（(b) 方案）；live 过渡延协同窗口（episode B §10.2-3/§11.2/§12）。
7. **两 episode 收束**：episode A 经 episode B §11.1 共识 7/7 + §12 F20 ack 收束；F20 待办 = 桥重载后 b63e 错峰复跑（先取净收益数）。
8. **17:13 整机意外关机（Kernel-Power 41；归因未定）**：已转为 §4.15 资源护栏条款素材（B-76）——「测试基础资源安全」成为显式纪律（并发/内存/join 超时）。
9. **C4 判据标定的红轮二次用途**：红轮当场暴露「新判据自身 flaky」——「连接超时 < 占槽窗口」结构式判据由此而来（B-75；「红先证对器械和产品同时有效」）。
