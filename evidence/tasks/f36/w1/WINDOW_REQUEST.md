# f36 · W6 合规窗口申请单（C-f36-6/7/8/10 + A-19d，一页）

> **状态：未执行。** 本单由 GL-S5-W1-INFRA / f36 叶于 2026-11-02 全离线产出：未启 dev、未连 CDP、未连 4096/8770、未启停或杀任何核/桥/guard、未 git 写、未跑 live。**等待 D5 第二段授权**；执行责任人 = **GL-S5-W1-INFRA 派出的执行叶**。
> 判据正本：`spec.md §三` + `checklist.md §三/§十二` + `ledger/D15_canonical_lease_ports.md`；逐案完整脚本 = `W6_MIN_WINDOW_PLAN.md §二`。本单只组织取证，**不改判据**。

## 1. 申请对象 / 窗口类型 / 现状

| 项 | 内容 |
|---|---|
| 申请对象 | **共享核 4096 段（4096/4097/4098）** + **共享 guard**（可停/可起，仅按自有 PID）+ 2 个 offset 实例（A/B） |
| 桥 8770 | **只观测，不重启/不替换/不停止**（红线）；仅在 R0/R8 读 owner 做「未被牵连」对账 |
| 窗口类型 | **只读观测 + attach + lease 切换（guard 重启产生新 leaseId/generation）**；**核 exe 不替换** |
| 现状（2026-11-02 20:1x 只读） | 4096 owner **34132**（`0.0.0-dev-202610240406`）；lease `state=ready`/`actualPort=4096`/`guardPid=8348`/`generation=2`；桥 owner **12320**；**4097/4098 FREE**；offset 24（5197/9357/23557）与 26（5199/9359/23559）FREE；**offset 25 被未登记实例占用**（owner 34368/33068）→ **改用 24 / 26**；avail ≈ **10497MB** |

## 2. 前置（缺一不开窗）

| # | 前置 | 机判 | 现状 |
|---|---|---|---|
| P-1 | **B7 稳定门结论或人类显式豁免** | 五判据结论 JSON 在案，或人类书面豁免引用 | **未满足**（W0：5 判据 0/5，③ CPU 峰值 43.7% > 30%，110s 超时）⇒ **须人类豁免** |
| P-2/P-3 | 核/桥 owner + 版本确认 | `owners(4096)` 去重==1 ∧ `lease.actualPort=4096` ∧ `lease.state=ready`；`owners(8770)` 去重==1 | 满足（以执行时重采为准） |
| P-4 | offset 实例（非 baseline） | 三口实测 FREE ∧ 登记行在案 ∧ CDP≠9333 | 24/26 FREE，未登记 |
| P-5 | B-04 补齐 | 本工程核计数 == 1 ∧ B 实例解析口 == `lease.actualPort` | 方案在案，证据缺 |
| P-6 | 单轮 ≤5min / 有界装置 | 每轮脚本内建 deadline；无无界循环 | 已内建 |
| P-7 | 器械自检 + 红先证 | owner 命中数>0（IPv4+IPv6 去重，禁 `-First 1`）；每案先 RED（期望 `AssertionError`）后 GREEN | 未跑 |
| P-8 | 资源门 | spawn 前 `avail ≥6144MB`；串行启动；RSS<1GB | 满足（10497MB；起 A 后约 7.9GB） |

## 3. 逐案：命令骨架 / 机判 / 回滚 / 证据（`$OUT=test_reports/f36/w1`）

> 通用：`owners(p)` = `Get-NetTCPConnection -LocalPort p` ∪ `netstat -ano`，**按 PID 去重（IPv4+IPv6 全收）**；「本工程核」= `name=opencode.exe` ∧ cmdline 含 `D:\eureka_agent\opencode\packages\opencode\dist\` ∧ `serve --port <p>` ∧ `/api/health` 200；杀进程**只按单 PID**。

| 案 | 命令骨架 | 机判（等值/计数/结构） | 回滚 |
|---|---|---|---|
| **R0 基线** | 读 lease + guard status + `owners(4096/8770)` + `avail`；三份哈希入库 | `lease.kind=="kernel_lease"` ∧ `state=="ready"` ∧ `actualPort==4096` ∧ `owners(4096)` 去重==1 ∧ `owners(8770)` 去重==1 ∧ `avail>=6144` | 无动作（纯读） |
| **R0b / B-04** | `start_dev --offset 24` → 调 `resolveInstanceKernelPort()` + `/api/health`；再 `--offset 26` 同检 | A/B 就绪标记==true；解析口 **均==4096**；`healthz(4096)==200`；**本工程核计数==1**；B 日志无 `spawn kernel`/`ensureRunning` 成功行 | 按各自 launcher PID `/T` 停自有实例（不碰 4096/8770） |
| **C-f36-6（R1）** | 保持 canonical 空闲 + guard 在跑；读 lease；`/api/health` | `lease.actualPort==4096` ∧ `canonicalPort==4096` ∧ `fallback.used==false` ∧ `fallback.reason==null` ∧ `owners(4096)`==1 且 `pid==lease.pid` 且 `ppid==guardPid` ∧ `owners(4097..4115)` 本工程核计数==0 ∧ `healthz==200` | 无停机动作；异常 ⇒ 转 R2 记录或 fail-loud 停手 |
| **C-f36-7（R2→4097）** | 承 R6 ③（dummy 占 4096、核在 4097）；调 `resolve_live_shared_kernel_port()` | `owners(4096)`==1 且 `pid==dummy` 且 cmdline 含 `--bind 127.0.0.1 4096`；`lease.actualPort==4097`；`fallback.used==true`；`fallback.reason=="canonical_occupied_by_non_kernel"`；`owners(4097)`==1 且 `pid==lease.pid`；解析口==`(4097,"lease")`；核计数==1；`healthz(4097)==200`；`owners(4098)==[]` | 停 guard（单 PID）→ 停 dummy → 起 guard 复原 4096 |
| **C-f36-7（R3→4098）** | 承 R2 → 停 guard → 起 dummy2 占 4097 → 起 guard | `owners(4096)==[dummy1]` ∧ `owners(4097)==[dummy2]`；`lease.actualPort==4098`；`fallback.used==true`；`owners(4098)`==1 且 `pid==lease.pid`；核计数==1；`healthz(4098)==200` | 停 dummy2 → 停 guard → 停 dummy → 起 guard 复原 |
| **C-f36-8（R4 陈旧租约）** | 读 lease → `Stop-Process -Id <lease.pid>`（仅此单 PID）→ 轮询 ≤3×≈15s | 新 `leaseId != 旧` ∧ 新 `pid != 旧` ∧ `state=="ready"` ∧ `owners(actualPort)`==1 ∧ `pid==新 lease.pid` ∧ 核计数==1 ∧ `healthz==200` ∧ **guard pid 不变** | 15s 未重建 → 延至 ≤60s；仍无 ⇒ 判失败停手；核计数==2 ⇒ 立即停手上报 |
| **C-f36-8（R5 ours_unhealthy）** | `psutil.Process(<kernel_pid>).suspend()` → 每 poll 读 guard status ≥3 次 → 必要时 `resume()` | 第 1/2 次判定==`fail_loud` 且 kernel pid 不变；第 3 次==`reclaim`；此后 `leaseId` 变、kernel pid 变、核计数==1、`healthz==200`、suspended pid 不存活 | 未自动回收 ⇒ `resume()` 后停手上报；`suspend()` 不可用 ⇒ **该分支当前不可判定**（不得 fake pid 冒充） |
| **C-f36-8（R6 adopt）+ C-f36-10（核数=1）** | 停 guard → dummy 占 4096 → 起 guard（应 4097）→ 记录 kernel pid → 停 guard **并删 lease** → 起 guard → 读 lease | ③ 后 `actualPort==4097` ∧ `fallback.used==true` ∧ `reason=="canonical_occupied_by_non_kernel"`；⑥ 后 `adopted==true` ∧ `actualPort==4097` ∧ `kernelPid==⑤ 前记录值` ∧ 核计数==1 ∧ `owners(4098)==[]` ∧ 新 `leaseId!=旧` ∧ guard pid 前后不等 | 出现在 4098 spawn 第二核 ⇒ 产品红 + 立即清理自身第二核；dummy 绑定失败 ⇒ 当前不可判定 |
| **C-f36-10（R7 单 guard）+ A-19d 二核真机** | ① 复原 canonical（停 guard + 停 dummy → 起 guard，等 `actualPort==4096`）；② 并发拉第二 guard，观察退出/拒绝；③ 手工在 4097 起第二个本工程核（同 exe/独立 PID）→ 记 t0 → 轮询 guard events 至 t0+120s → 单 PID 清理 | ② 锁持有者 `pid==第一 guard pid` ∧ 第二进程退出码≠0 或 status 报 `locked` ∧ 核计数仍==1；③ ≤120s 内 events 出现 **`multi_kernel_anomaly`**（≥1 条）∧ 事件前后 `leaseId`/`actualPort`/`pid` **三项逐字相同** ∧ 第二核事件后仍存活 ∧ 第一 guard pid 不变 | 120s 无 anomaly ⇒ 标「负载敏感」，连续 ≥2 次隔离复跑仍无 ⇒ 产品红；guard 若杀第二核/改 lease ⇒ 产品红；单 PID 清理第二核 |
| **R8 复原对账** | 停自身全部测试进程（guard → 按 lease 核 → dummy）→ 起 guard 复原 → 复核 | `lease.actualPort==4096` ∧ `owners(4096)`==1 ∧ `owners(4097..4115)` 本工程核计数==0 ∧ **`owners(8770)` pid == R0 记录值** ∧ `avail>=6144` ∧ 自身残留进程==0 | 桥 owner 变 / 4096 未复原 ⇒ **立即停手上报**（共享面受损），不得静默离场 |

**证据落点（逐案，均 `test_reports/f36/w1/`）**：R0→`R0_baseline.json/.log`｜R0b→`B-04_attach_B.json`｜R1→`A-15_canonical.json`｜R4→`A-17_stale_reclaim.json`｜R5→`A-17b_ours_unhealthy_real.json`｜R6→`B-12_adopt_fallback.json`｜R2→`A-16_fallback4097.json`｜R3→`A-16b_fallback4098.json`｜R7→`A-19a_single_guard_live.json` + `A-19d_multi_kernel_live.json`｜R8→`R8_restore.json` + `test_reports/f36/pre/window.md` 收尾条目。

## 4. 时长与停机预算

| 项 | 值 |
|---|---|
| 单轮上限 | **≤5min/轮**（超时即中止该轮、留证、判「当前不可判定」） |
| 总时长 | R0 3 + R0b 4 + R1 3 + R4 3 + R5 5 + R6 4 + R2 4 + R3 5 + R7 5 + R8 3 = **≈39min**；**申请 45min**（含 6min 缓冲） |
| **共享面停机次数** | **4 次**（R6 两次、R3 一次、R7 前复原一次）；R2 复用 R6 状态不额外停机；**桥 8770 停机 0 次** |
| 序列 | R0 → R0b → R1 → R4 → R5 → R6 → R2 → R3 → R7 → R8（R2 依赖 R6 状态；中断重开需重跑 R6） |

## 5. lease 切换风险与复原

| 风险 | 判据监测 | 复原步骤 |
|---|---|---|
| guard 重启导致 `leaseId`/`generation` 变化、旧核成孤儿 | `owners(4097..4115)` 本工程核计数（必须==1）；旧 kernel pid 是否存活 | 停 guard（单 PID）→ 按旧 pid 精确停孤儿核 → 起 guard → 复核 `actualPort==4096` ∧ `owners(4096)`==1 |
| lease 文件陈旧（`asOf` 超 5min）被误读 | `lease.asOf` 与当前时刻差 | 以端口 owner 为事实面；重读 lease；必要时 R4 路径回收 |
| 4096/4097/4098 被他路真实核占用 | 谓词判「本工程核」 | **停手 + 协同**，禁杀他路；改期或换空口（升序首个空闲） |
| 桥被牵连 | `owners(8770)` pid 前后逐字比对 | 变化 ⇒ 立即上报 + 走 X-7 独立协同；**不得自行重启桥** |

## 6. 协同要求

- **必须**走 `cross-branch-coordination`：先落协同锚点（涉争面 = 共享核 4096 段 + 共享 guard；桥只观测）→ 逐级请示 → 取得 **f27 R9 / f34 T2/T3** 显式 ack → 错峰（同窗只允许一方持有共享面）。
- **先写后做**：开窗前在 `test_reports/f36/pre/window.md` 追加条目（起止 / 动作清单 / 复原承诺）；结束追加复原核对结论。无条目 = 流程违规，结果不得采纳。
- 清场纪律：只按自身 PID / 自身端口 owner 定位；禁按名、禁树杀共享面；连带杀 launcher 会断 stdout 管道（EPIPE）。
- 装置纪律：spawn 带无窗旗标（`creationflags=0x08000000`）；脚本内建 deadline/迭代上限；RSS>1GB 或 `avail<6GB` ⇒ 停手上报。

## 7. 不执行声明

本单**未执行**任何窗口动作（未起 dev/guard、未连接 4096/8770、未停杀任何进程、未跑 live、未改产品代码）。执行须**先获 D5 第二段授权**，由 **GL-S5-W1-INFRA 派出的执行叶**按本单与 `W6_MIN_WINDOW_PLAN.md §二` 落地；台账 `actual agent id` 由**拉起方**从 `task` 结果捕获回填。

> 本单不宣称 `C-f36-6/7/8/10` 通过、不宣称 W6 完成或 f36 闭合；`b10_b12_full` 仍为**辅助证据**，不得单独判闭合。
