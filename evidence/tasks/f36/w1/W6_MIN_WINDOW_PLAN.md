# f36 · W6 重新取证最小窗口方案（**本方案不执行**）

> 性质：**方案文档**。本文件由 f36 叶在 **2026-11-01 全离线批**产出，**未启 dev、未跑 live、未启停/杀 guard·核·桥、未连接共享核 4096 / 桥 8770**。
> 用途：为 `C-f36-6/7/8/10` 提供**合规窗口下的最终判据证据**（起因：`b10_b12_full` 因无窗口记录被降级为辅助，见 `.trae/documents/20261101_模块0_f36_T3P0-2追认.md`）。
> 判据正本：`spec.md §三`（C-f36-6~10）+ `checklist.md §三`（A-15/A-16/A-17/A-18/A-22/B-10/B-11/B-12/A-19）+ `ledger/D15_canonical_lease_ports.md`。本方案**不新增/不改写判据**，只组织取证。
> **执行状态：未执行。** 本文件不是证据，不得引用为任何判据的通过依据。

---

## 一、窗口前置（缺一不开窗）

| # | 前置 | 判定方式（机判） | 当前状态 |
|---|---|---|---|
| P-1 | **B7 稳定门结论或明确豁免** | 取 B7 五判据结论 JSON（含 CPU 峰值 / 110s 超时项）；无结论 ⇒ 必须有**人类显式豁免**书面引用 | **未满足**（W0 记录：共享 8770 五判据 **0/5**；③ 真实回合 CPU 峰值 **43.7% > 30%** 且 110s 超时） |
| P-2 | **共享核 owner + 版本确认** | `owners(4096)` 去重后恰 1 项；`lease.actualPort=4096`、`lease.state=ready`；核 exe 路径 + 版本 + SHA256 落档（W7 记 M13 `0.0.0-dev-202610240406`；pid 会变，**以运行期读数为准**，不引用旧 pid） | 未确认（本批离线，未查询） |
| P-3 | **共享桥 owner 确认（只观测）** | `owners(8770)` 去重后恰 1 项；记录 pid + cmdline + ppid；**本窗口不重启桥** | 未确认（W7 时点：pid 14816；**以运行期读数为准**） |
| P-4 | **offset 实例（非 baseline）** | 实例以 `EUREKA_SPECTRUM_OFFSET=N` 启动（N∉{0}，且避开 f17 保留段 1~10 与近期已用槽）；`OFFSET_REGISTRY.md` 有领用行 | 未领用（建议 **offset 24（A）/ 25（B）**，执行前必须核登记表） |
| P-5 | **B-04 补齐方案** | 见 §二 R0b；机判 = 本工程核计数 **==1** 且 B 实例解析口 **== lease.actualPort** | **方案在案（本文件）**，证据缺失 |
| P-6 | **单轮 ≤5min** | 每轮计时（脚本内 `deadline`），超时即中止该轮并留证 | 已内建（§二 每案「预计耗时」+ §三 预算） |
| P-7 | **器械自检 + 红先证** | 每案先证「观测动作确实发生」（进程/端口类 = owner 命中数 >0，IPv4+IPv6 全 owner 去重，禁 `-First 1`）；每案先跑 **RED 反事实断言（期望 `AssertionError`）** 再跑 GREEN | 每案已列（§二） |
| P-8 | **资源门** | 开窗前后各采一次 `avail`：**≥6144MB**（目标 8192）；本进程 RSS <1GB；实例串行启动 | 未采 |

> **开窗铁律**：P-1~P-8 **全部满足**才允许执行；任一不满足 ⇒ 窗口不开，本轮记为「当前不可判定」，**不得**用「环境难等」放行。
> **破坏性动作清单**（须本次窗口明确覆盖）：停 guard（连带核死）、用 dummy 占 4096/4097、手工在 4097 起第二核、suspend 核进程。**桥 8770 不在本窗口动作范围**。

---

## 二、逐案最小取证清单

> 通用约定：
> - 所有 `owners(port)` = `Get-NetTCPConnection -LocalPort <port>` 的 owner 集合 ∪ `netstat -ano` 结果，**按 PID 去重**（IPv4/IPv6 双栈全收），**禁用 `-First 1`**；
> - 「本工程核」谓词 = `name=opencode.exe` ∧ `cmdline` 含 `D:\eureka_agent\opencode\packages\opencode\dist\` ∧ `serve --port <p>` ∧ `/api/health` 200（三态：本工程 / 非本工程 / 不可判定 → fail-closed）；
> - 每案证据落 `test_reports/f36/w1/<案号>.json` + 同名 `.log`；窗口记录条目追加 `test_reports/f36/pre/window.md`（W-8 唯一路径）；
> - 每案两跑：**RED = 反事实断言，必须 `AssertionError`**；**GREEN = 正向断言，必须通过**；两跑同一脚本同一判据。
> - **杀进程只许单 PID 精确杀**（`Stop-Process -Id <pid>`）；禁止按名杀、禁树杀、禁 `/T` 对共享面。

### R0 · 基线定格与器械自检（≤3min）

- **操作**：读 `lease`（`modules/模块0_核适配层/data/logs/kernel_instance.json`）+ `guard`（`test_reports/kernel_standalone_guard.json`）+ `owners(4096)` + `owners(8770)` + `avail`；记录三份哈希（lease 原文字节、guard 原文字节、核 exe SHA256）。
- **机判（结构/等值/计数）**：`lease.kind=="kernel_lease"`；`lease.state=="ready"`；`lease.actualPort==4096`；`owners(4096)` 去重后 **==1** 且该项 `pid==lease.pid`；`owners(8770)` 去重后 **==1**；`avail>=6144MB`。
- **器械自检**：`owners(4096)` 命中数 **>0**；lease 文件可读且 JSON 解析成功；`avail` 取值非 0。
- **红先证**：RED = 断言 `lease.actualPort==4097`（**期望 AssertionError**）；GREEN = 断言 `==4096`。
- **证据落点**：`w1/R0_baseline.json`、`w1/R0_baseline.log`；`pre/window.md` 追加条目（起止 + 涉争面 + 通告锚点引用 + ack 引用）。
- **失败处置**：任一自检不成立 ⇒ **本轮判「当前不可判定」并停手**（不报产品红/绿）。
- **预计耗时**：≤3min。

### R0b · B-04 补齐（offset B attach，≤4min）

- **操作**：① 起 offset 24（A）实例（`EUREKA_SPECTRUM_OFFSET=24`，串行启动，等 CDP/窗口就绪）；② 起 offset 25（B）实例；③ 各调 `resolveInstanceKernelPort()` 与 `GET /api/health`。
- **机判**：A/B 各自 `windows` 就绪标记 ==true（结构）；`resolveInstanceKernelPort()` **均 ==4096**（等值）；`healthz(4096)==200`；**本工程核进程计数 ==1**（计数）；B 启动日志中 **无** `spawn kernel` / `ensureRunning` 成功记录（结构，grep 命中 0）。
- **器械自检**：两实例 PID 存在且 CDP `timeOrigin` 可读（观测动作发生）；核计数查询非空。
- **红先证**：RED = 断言 `核计数==2`（**期望 AssertionError**）；GREEN = 断言 `==1`。
- **证据落点**：`w1/B-04_attach_B.json`。
- **失败处置**：核计数==2 ⇒ 触发 C-f36-10 红（停手 + 上报，不自行处置）；实例不就绪 ⇒ 该轮不可判定（不记产品红）。
- **预计耗时**：≤4min（串行启动；若 boot >80s ×2 逼近上限 ⇒ 拆成两次 ≤5min 单跑，B-04-a/A 与 B-04-b/B）。

### R1 · C-f36-6 canonical 优先（≤3min）

- **操作**：保持 canonical 空闲、guard 在跑；读 lease；`GET /api/health`。
- **机判（全部等值/计数）**：`lease.actualPort==4096`；`lease.canonicalPort==4096`；`lease.fallback.used==false`；`lease.fallback.reason==null`；`owners(4096)` 去重后 ==1 且 `pid==lease.pid` 且 `ppid==lease.guardPid`（结构）；`owners(4097..4115)` 中「本工程核」计数 **==0**；`healthz(4096)==200`。
- **器械自检**：`owners(4096)` 命中数 >0；核 pid 与 lease.pid 全文比对一致。
- **红先证**：RED = 断言 `lease.fallback.used==true`（**期望 AssertionError**）；GREEN = 断言 `==false`。
- **证据落点**：`w1/A-15_canonical.json`（对 `checklist.md` A-15 / B-10 空闲分支）。
- **失败处置**：4096 被非核占用 ⇒ 本案例**不成立**（转 R2 记录，不判红）；lease 不 ready ⇒ fail-loud 停手。
- **预计耗时**：≤3min。

### R4 · C-f36-8 陈旧租约回收（lease pid 死 → reclaim 重建）（≤3min）

- **操作**：读当前 lease（含 `leaseId` / `pid`）→ `Stop-Process -Id <lease.pid>`（**仅此单 PID**）→ 轮询 ≤3×poll（≈15s）读新 lease。
- **机判**：新 `leaseId != 旧 leaseId`（不等）；新 `lease.pid != 旧 pid`（不等）；`lease.state=="ready"`；`owners(actualPort)` 去重后 ==1 且 `pid==新 lease.pid`；**本工程核计数 ==1**（计数）；`healthz(actualPort)==200`；guard `pid` 不变（等值，证「回收」而非「换 guard」）。
- **器械自检**：杀前后目标 pid 确实变化（证明动作发生）；新 lease 文件 mtime 变化。
- **红先证**：RED = 断言 `新 lease.pid == 旧 pid`（**期望 AssertionError**）；GREEN = 断言不等。
- **证据落点**：`w1/A-17_stale_reclaim.json`。
- **失败处置**：15s 内未重建 ⇒ 延长单次轮询到 ≤60s（仍在 5min 内）仍无 ⇒ 判失败并停手；出现核计数==2 ⇒ 立即停手 + 上报（C-f36-10 红）。
- **预计耗时**：≤3min。

### R5 · C-f36-8 `ours_unhealthy` 真机分支（阈值 3）（≤5min）

- **操作**：用 `psutil.Process(<kernel_pid>).suspend()` 使核「进程活但 `/api/health` 不可达」→ 每 poll 读 guard status/events，共 ≥3 次 → 恢复（若未自动回收则 `resume()` 并停手）。
- **机判**：第 1、2 次采样 guard 判定 == `fail_loud`（等值）且 `新/旧 kernel pid 相同`（等值，即**未杀**）；第 3 次判 `reclaim`（等值）；此后 `lease.leaseId != 原 leaseId`（不等）、`kernel pid != suspended pid`（不等）、**本工程核计数 ==1**（计数）、`healthz==200`；suspended pid **不再存活**（布尔 false）。
- **器械自检**：suspend 前后 `/api/health` 由 200 → 非 200（证明「活体不健康」态确实形成）；三次采样时刻落档（证明计数发生）。
- **红先证**：RED = 断言「第 1 次即 reclaim」（**期望 AssertionError**）；GREEN = 断言「第 1/2 次 fail_loud、第 3 次 reclaim」。
- **证据落点**：`w1/A-17b_ours_unhealthy_real.json`。
- **失败处置**：`suspend()` 在本机不可用 / 无法造成 health 失败 ⇒ **该分支判「当前不可判定」**（不得用 fake pid 冒充真机分支）；若第 1 次即 reclaim ⇒ 产品红（阈值 3 失效）。
- **预计耗时**：≤5min（3×poll≈15s + 重建 + 证据落盘）。

### R6 · C-f36-8 收养 / C-f36-10 单核（adopt 回退口，B-12）（≤4min）

- **操作**：① 停 guard（`--stop`，连带核死；**单 PID 族，按 guard pid 定位**）→ ② 起受控 dummy 占 4096（`python -m http.server 4096 --bind 127.0.0.1`，pid 落档）→ ③ 起 guard，等 lease ready（应在 4097）→ ④ 记录 kernel pid → ⑤ 再 `--stop` guard（连带该核死）**并删除 lease** → ⑥ 起 guard → 等 ready → 读 lease。
- **机判**：③ 后 `lease.actualPort==4097`、`fallback.used==true`、`fallback.reason=="canonical_occupied_by_non_kernel"`（等值）；⑥ 后 `lease.adopted==true`（等值）、`actualPort==4097`（等值）、`lease.kernelPid == ⑤ 前记录的 kernel pid`（等值，证收养未重启）、**本工程核计数 ==1**（计数）、`owners(4098)==[]`（空集）、新 `leaseId != 旧 leaseId`（不等）；guard pid 前后不等（证重启发生）。
- **器械自检**：dummy pid 的 `owners(4096)` 命中（占用成立）；guard 重启前后 pid 确实变化；收养前后 kernel pid 可读。
- **红先证**：RED = 断言 `lease.adopted==false`（**期望 AssertionError**）；GREEN = 断言 `==true`。
- **证据落点**：`w1/B-12_adopt_fallback.json`（同时供 C-f36-8 收养分支 + C-f36-10 核数=1）。
- **失败处置**：若 guard 在 4098 spawn 第二核 ⇒ 产品红（W-1 回归）+ 立即清理 4098 自身核；若 `adopted=false` ⇒ 产品红；若 dummy 绑定失败 ⇒ 该轮不可判定。
- **预计耗时**：≤4min。

### R2 · C-f36-7 非核占用 → 4097（≤4min）

- **操作**：**承 R6 ③ 的状态**（dummy 占 4096、核在 4097）直接取证，不重复停机；另调消费方 `start_dev.resolve_live_shared_kernel_port()`。
- **机判**：`owners(4096)` 去重后 ==1 且 `pid==dummy pid` 且 `cmdline` 含 `--bind 127.0.0.1 4096`（结构）；`lease.actualPort==4097`；`fallback.used==true`；`fallback.reason=="canonical_occupied_by_non_kernel"`；`owners(4097)` 去重后 ==1 且 `pid==lease.pid`；`resolve_live_shared_kernel_port() == (4097, "lease")`（等值）；**本工程核计数 ==1**；`healthz(4097)==200`；`owners(4098)==[]`。
- **器械自检**：dummy 与核 owner 均命中（两处命中数各 >0）。
- **红先证**：RED = 断言 `lease.actualPort==4096`（**期望 AssertionError**）；GREEN = 断言 `==4097`。
- **证据落点**：`w1/A-16_fallback4097.json`（对 `checklist.md` A-16 / B-10 回退分支）。
- **失败处置**：若跳过首个空闲口绑 4099 / 逆序 / 未启动 ⇒ 产品红；若 4097 被他路**真实核**占用（谓词判「本工程核」）⇒ **停手 + 协同**，禁杀他路。
- **预计耗时**：≤4min（复用 R6 状态，不额外停机）。

### R3 · C-f36-7 4098 分支（4096 与 4097 均被非核占用）（≤5min）

- **操作**：承 R2 状态 → ① 停 guard（连带 4097 核死，**按 guard/kernel 单 PID 定位**）→ ② 用**同一个** dummy 之外再起 dummy2 占 4097 → ③ 起 guard → 等 ready → 读 lease。清理：停 dummy2 → 停 guard → 停 dummy。
- **机判**：`owners(4096)==[dummy1]`、`owners(4097)==[dummy2]`（集合等值）；`lease.actualPort==4098`（等值）；`fallback.used==true`；`owners(4098)` 去重后 ==1 且 `pid==lease.pid`；**本工程核计数 ==1**；`healthz(4098)==200`。
- **器械自检**：三个端口 owner 均命中（4096/4097/4098 各 >0）；guard 重启前后 pid 变化。
- **红先证**：RED = 断言 `lease.actualPort==4097`（**期望 AssertionError**）；GREEN = 断言 `==4098`。
- **证据落点**：`w1/A-16b_fallback4098.json`。
- **失败处置**：若在 4097 冲突上失败不启动 ⇒ 产品红（区分力缺失）；若 dummy2 无法绑 4097 ⇒ 该轮不可判定。
- **预计耗时**：≤5min（含两次启停）。

### R7 · C-f36-10 单核单 guard + A-19d 有效 lease 下二核真机（≤5min）

- **操作**：① 复原 canonical：停 guard + 停 dummy（按各自 PID）→ 起 guard → 等 `lease.actualPort==4096`；② **a 分支**：并发拉起第二个 guard（同锁路径），观察其退出/拒绝；③ **d 分支（A-19d）**：手工在 4097 起第二个「本工程核」（同 exe、独立 PID，`serve --port 4097`）→ 记录起点 t0 → 轮询 guard events 至 **t0+120s**（≤2 扫描周期）→ 清理第二核（单 PID）。
- **机判**：② 第二 guard **未持有锁**（`lock holder pid == 第一 guard pid`，等值）且第二进程退出码 `!=0` 或 status 报 `locked`（结构），核计数仍 **==1**；③ 在 ≤120s 内 guard events 出现 **`multi_kernel_anomaly`**（结构，至少 1 条）；事件前后 `lease.leaseId` / `lease.actualPort` / `lease.pid` **三项逐字相同**（等值，证「不收养、不改 lease」）；第二核 pid 在事件后**仍存活**（等值，证「不杀」）；第一 guard pid 不变。
- **器械自检**：第二 guard 进程确实拉起且退出（前后 pid 存在性变化）；第二核 `owners(4097)` 命中（第二核确实在跑）；events 文件在 t0 后确有新增行（mtime/行数变化）。
- **红先证**：RED = 断言「t0+120s 内无 `multi_kernel_anomaly`」（**期望 AssertionError**，即断言事件数==0）；GREEN = 断言事件数 ≥1。
- **证据落点**：`w1/A-19a_single_guard_live.json`、`w1/A-19d_multi_kernel_live.json`。
- **失败处置**：120s 无 anomaly ⇒ **标「负载敏感」**，连续 ≥2 次隔离复跑仍无 ⇒ 产品红；若 guard 杀了第二核或改了 lease ⇒ **产品红**（违反不杀/不收养/不改 lease）；若事件流不可读 ⇒ 不可判定。
- **预计耗时**：≤5min（120s 等待 + 启动/清理）。

### R8 · 复原与对账（≤3min）

- **操作**：停自身全部测试进程（guard → 按 lease 核 → dummy）→ 起 guard 恢复 canonical → 复核。
- **机判**：`lease.actualPort==4096`；`owners(4096)` 去重后 ==1；`owners(4097..4115)` 本工程核计数 ==0；`owners(8770)` **pid 与 R0 记录逐字相同**（等值，证桥未被牵连）；`avail>=6144MB`；自身测试进程残留数 ==0。
- **器械自检**：复原前后 leaseId 变化（证重建发生）；桥 owner 查询命中。
- **证据落点**：`w1/R8_restore.json`；`pre/window.md` 追加窗口结束条目 + 复原核对结论。
- **失败处置**：桥 owner 变化 / 4096 未复原 ⇒ **立即上报**（共享面受损）；不得静默离场。
- **预计耗时**：≤3min。

---

## 三、窗口总时长预算（拆分到 ≤5min 单次）

| 序 | 轮次 | 内容 | 上限 |
|---|---|---|---|
| 1 | R0 | 基线定格 + 器械自检 | 3min |
| 2 | R0b | B-04 补齐（offset A/B attach） | 4min（可拆 2×≤5min） |
| 3 | R1 | C-f36-6 canonical 优先 | 3min |
| 4 | R4 | C-f36-8 陈旧租约回收 | 3min |
| 5 | R5 | C-f36-8 `ours_unhealthy` 真机（阈值 3） | 5min |
| 6 | R6 | C-f36-8 收养 + C-f36-10 核数=1（B-12） | 4min |
| 7 | R2 | C-f36-7 → 4097（承 R6 状态） | 4min |
| 8 | R3 | C-f36-7 → 4098 | 5min |
| 9 | R7 | C-f36-10 单 guard + A-19d（含 120s 检出） | 5min |
| 10 | R8 | 复原 + 对账 | 3min |
| — | **合计** | **单轮全部 ≤5min** | **≈39min** |

- **建议向人类申请 45min 窗口**（≈39min 执行 + 6min 缓冲）；实际连续占用应更短——R0b 可提前在**非破坏性时段**单独做（不占共享面），可把窗口内压到 ≈33min。
- **排布理由（停机次数最少化）**：R6 产生「dummy 占 4096 + 核在 4097」状态后，R2 直接复用取证，**不额外停机**；R3 在此基础上再加一个 dummy；R7 最后复原并做二核检测——**全程停机 4 次**（R6 两次、R3 一次、R7 前复原一次），避免反复抖动共享面。
- **超时纪律**：任何单轮累计 >5min ⇒ **立即中止该轮**、留证、判「当前不可判定」，**不得**以「就差一步」延长。
- **断点续做**：每轮独立脚本 + 独立证据；中断后可从任一轮重开（R2 依赖 R6 状态，重开需重跑 R6）。

---

## 四、共享面协同要求（硬前置）

1. **必须走 `cross-branch-coordination`**（`AGENTS §4.15` + `B0_design.md:706-715` + `checklist.md §五`）：
   - 发起方**先落协同锚点**（episode 文档），写明：涉争面 = **共享核 4096 段（4096/4097/4098）+ 共享 guard**；桥 8770 **只观测不重启**；窗口起止；逐轮动作清单；复原承诺。
   - 逐级请示 → 涉争面冻结 → **取得他路 ack**（沉默 ≠ 同意）→ 开窗。
2. **错峰互斥（同窗只允许一方持有共享面）**：
   - **f27 R9**（依赖 B7 桥稳定 + 共享 8770 单窗口）——与本窗**互斥**；若 f27 同窗占用，本窗顺延。
   - **f34 T2/T3**（同窗 live）——与本窗**互斥**；两方不得并行停/杀核。
   - **f37 / 其他支线**：任何 `guard`/核动作同属共享面；开窗前逐一确认无在飞动作。
3. **通告窗口纪律**：窗口内**只做本方案列明动作**；新增动作 = 重新请示（不得「顺手」）。
4. **清场纪律**：只按**自身 PID / 自身端口 owner** 定位；**禁止**按进程名全局匹配终止；**禁止**树杀共享面；连带杀 launcher 会断 stdout 管道（EPIPE）。
5. **装置纪律**：所有探针 spawn 子进程**带无窗旗标**（`creationflags=0x08000000`）；脚本内建 `deadline` 与迭代上限；**禁无界循环**；单进程 RSS >1GB 或 `avail<6GB` ⇒ 立即停手上报。
6. **窗口记录（P0-2 的根修）**：开窗前**先**在 `test_reports/f36/pre/window.md` 追加条目（**先写后做**，不得事后补记）；窗口结束追加复原核对结论。**无条目的执行 = 流程违规，结果不得采纳**（`B0_design.md:715` 未被废除）。
7. **桥的红线**：本窗口**不重启、不替换、不停止** 8770；仅在 R0/R8 读 owner 做「未被牵连」对账。若某轮意外影响桥 ⇒ 立即停手 + 上报 + 走 X-7 独立协同。

---

## 五、通过判定与失败分层（防假绿/假红）

| 结果 | 判定 |
|---|---|
| 每案 **RED 触发 `AssertionError` + GREEN 通过** + 器械自检成立 + 证据落盘 + 窗口条目在案 | 该案**可判通过** |
| 器械自检不成立（owner 命中 0 / 目标进程不存在 / 事件文件无新增） | 该案**当前不可判定**（不得报产品红/绿） |
| 器械自检成立但 GREEN 断言失败 | 该案**产品红**（记录失败断言 + 落点 + 复算命令） |
| 时序类（A-19d 120s）单次失败 | 标「**负载敏感**」，连续 ≥2 次隔离复跑仍失败 ⇒ 产品红 |
| 窗口中断（资源/协同撤回） | 已完成轮次证据**保留但标「窗口未全程」**；未完成轮次记「当前不可判定」 |

- **过饱和补充（通道 A 侧）**：本窗口只补**运行期真机**证据（通道 B 语义）；通道 A 的单测/静态断言仍以既有 `test_reports/f36/{w2,w3,w5a,w6_w7,w8}/**` 为准，**不因本窗口重跑而失效**。
- **不得**用本窗口证据替代 `C-f36-1/2/3/5/9` 的既有缺口（`C-f36-1` RED 对象替换、`C-f36-2` 单证据包、`C-f36-3` B-04 之外项、`C-f36-9` P1-4 超范围）——那些是另案。

---

## 六、本方案不执行（声明）

- **本文件不执行任何轮次**：本次为**全离线**批（未启 dev / 未跑 live / 未启停或杀 guard·核·桥 / 未连接 4096 或 8770）。
- 本文件**不是证据**：不得引用为 `C-f36-6/7/8/10` 的通过依据，也不得作为 W6 已完成的凭据。
- 本文件**不改判据**：所有机判与 `spec.md §三` / `checklist.md §三` 逐字同源；若执行中发现判据需改 ⇒ 走锚点更新（`rules-5`）+ 必要时 `rules-7 §十一-3` 调优登记，**不得在执行中就地放宽**。
- **执行前置未满足**：P-1（B7 稳定门）当前 **0/5**，本方案在 P-1 满足或取得显式豁免前**不具备开窗条件**。

---

*文件：`test_reports/f36/w1/W6_MIN_WINDOW_PLAN.md`｜2026-11-01｜状态：**方案在案、未执行**｜承接：`.trae/documents/20261101_模块0_f36_T3P0-2追认.md`｜判据正本：`spec.md §三` + `checklist.md §三`*
