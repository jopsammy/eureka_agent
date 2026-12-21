# f36 · 核独立看护 · 证据面（checklist.md）

> **W1-β 重排覆盖（2026-10-23）**：W6/W7 未闭合；W5 真机批为已有证据，不得把“W5 未执行”或“B2 可启动”当作现状。共享核/桥窗口须协同。见 [W1-β 波次重排](file:///d:/eureka_agent/.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md)。

> **锚位**：f36 四锚之「证据面」；判据 ↔ 工作包**双向覆盖**（无漏无余）。
> **依据**：`spec.md` v7（C-f36-1~10）+ `ledger/B0_design.md` v7 + `topology.md` v7 + `tasks.md` v7 + `ledger/D15_canonical_lease_ports.md`（**D15 已确认；v6/v7 修订**）。
> **批号**：**v7**（与 `spec.md` / `topology.md` / `tasks.md` / `note.md` / `ledger/B0_design.md` / `ledger/D15_canonical_lease_ports.md` 同批号；v5 = D15 确认并入批，v6 = D15 观察项修补批，v7 = 呈裁前观察项 O-1~O-14 文本补丁批）。
> **纪律**：所有新判据先红后绿；每案提交器械自检；单案 ≤5min。
> **v2（2026-10-20 第一次阻断修正）**：新增 **W8**（F1/F2 端口单源）；A-10 增 baseline 分支；B-02/B-03 增 owner 前置断言（O-1）；A-12/B-02/B-03 RED 纳入协同窗口（O-2）；新增 B-09（O-3）；blind artifact 落点（O-4）；映射统一（O-5）；B 组逐案红先证（O-8）。
> **v3（2026-10-20 第二次阻断修正）**：新增 **CP-f36-2a / B2-0 前置 RED**（N-2，未落盘禁止 B2 改码）；A-10a 补 D14=A 分支、A-10c 补「核未运行/无 owner → 当前不可判定」（N-4/N-5）；A-11/B-06 freshness 改**互斥三段**（N-10）；B 组多开口径按 §4.15 + §4.16 v31（N-6）；批号统一 v3（N-8）。
> **v4（2026-10-20，人类裁定）**：D1=A / D8=A / D9=B / cherry 授权；D2/D14 不批准 → D15（当时待确认）；D4 基线 attach-only；D5 42 次有界。
> **v5（2026-10-20，D15 确认并入）**：新增 **C-f36-6~10** 机判与红先证（A-15~A-19 / B-10 / B-11）；新增 **A-10e**（start_dev 静态/动态判据，OB-1）；A-11 补 **`d==2×/3×` 边界**并钉死 **asOf 唯一源 = guard heartbeat**（OB-2）；新增 **A-20 D5 42 次重试机判**、**A-21 D4 语义（MDLT 不依赖基线）**；W8 改 D15 实现口径；批号统一 v5。
> **v6（2026-10-20，D15 观察项修补）**：新增 **A-22/B-12**（guard 重启 + 核活于回退口 → 全区间收养，核数=1，W-1）；**A-06** 改 D5 42 次；**A-10** 静态断言范围扩至 `resolveSharedKernelPort()`（W-2，含两个既有测试文件）；**A-19** 补第三分支「不可判定占用者 → fail-closed + undecidable 红信号」（W-6）；**A-20** 补快速间隔 0/2/5/10/30s + 持续告警机判（W-9）；**A-21** 静态扫描面钉死（W-7）；窗口证据统一 `pre/window.md`、契约名/kind/锁名/审查轮次命名统一（W-8）；批号统一 v6。
> **v7（2026-10-20，呈裁前观察项 O-1~O-14）**：**O-1** A-10e 静态判据改正则 `range\(\s*base\s*,\s*base\s*\+\s*scan_limit` + `scan_limit`/`base_fallback`/`SOURCE=scan` 三 token 零命中 + 红先证「改前必须命中 1」；**O-4** 协同窗口清单扩至 A-15/A-16/A-22/B-10/B-12（另 A-17 视实现方式）；**O-5** 所有权谓词操作化（指向 B0 §4.9，三态矩阵）；**O-6** 回退统一「升序首个空闲」，A-16 红先证改「跳过首个空闲口」；**O-7** A-20 快间隔统一严格序列 `[0,2,5,10,30]`；**O-8** A-19 增可达分支 d（有效 lease 下第二核 ≤2 周期检出）；**O-9** B-01 字段统一 `lease.actualPort`；**O-10** 审查轮次命名（D15 并入复审（非 T3）／审查 T3 = 本次交付前审查）；**O-11** A-10c 单一出口（`actualPort` 或 `null`+WARN）；**O-14** A-21 补证据力（静态=弱证据，动态=承重）。

---

## 一、闭合判据 ↔ 工作包（正向）

| 判据 | 内容 | 证据形态 | 承载 WP | 独立闭合信号 |
|---|---|---|---|---|
| **C-f36-1** | 停任一 offset 实例（含基线），共享核/桥 owner PID 不变；改前 RED 必死、改后 GREEN 存活 | 前后 PID/端口 owner 对比 + **owner 前置断言**（RED：`kernel.ParentProcessId == 被测实例 electron pid`；GREEN：`== guard pid`）+ 红先证两跑 + 器械自检 | W2/W3/W5 | `test_reports/f36/pre/**`（**B2-0 RED**，协同窗口内）+ `test_reports/f36/b*/B-02,B-03` + `A-12`（GREEN） |
| **C-f36-2** | 共享核独立看护：guard + healthz + **有界 respawn（D5 42 次）** + lease + freshness + 单实例互斥 | 单测 + guard events + lease/heartbeat | W2/W4/W5 | `A-01~A-06,A-10,A-11,A-20` 全绿 + `--status` 证据 |
| **C-f36-3** | 启动链兼容：GUI `ensureReady` attach-only、start_dev 不托管核、U0 桥寻址不退化、F4 reload 生效、**端口解析单源（含 `start_dev` 不自算，N-1）** | 集成测试 + 静态断言 + 日志 + 端口一致性 | W3/W4/W6/**W8** | `B-01,B-04,B-07` + `A-07,A-08` + **`A-10a,A-10b,A-10c,A-10e,A-10f`** |
| **C-f36-4** | 锚点登记 + 加入 W1-β 列车 | 四锚 diff + current-note / 协同锚点 | W1/W7 | 锚点 diff + 登记行 |
| **C-f36-5** | 无回归：**会话创建**/配置 reload/桥 `kernelChannel` 恢复；资源护栏与无窗成立 | 集成/资源/窗口证据 + 会话对账 | W5/W6 | `B-05,B-07,B-08,B-09` + `A-13,A-14` |
| **C-f36-6** | **canonical 优先**：4096 空闲时核绑 4096；lease `actualPort=4096` / `canonicalPort=4096` / `fallback.used=false` | 端口 owner + lease 字段 + 消费方解析值 | W2/W8/W5 | `A-15` + `B-10`（空闲分支） |
| **C-f36-7** | **非核占用时升序回退**：canonical 被非核进程占用 → 核仍启动；按 4096→4115 **升序取首个空闲口**（O-6）；lease 记录 actualPort + `fallback.reason`；消费方读 lease 连通 | 占用前后 owner/lease 对比 + 消费方连通 | W2/W8/W5 | `A-16` + `B-10` |
| **C-f36-8** | **陈旧租约回收**：lease pid 死 / healthz 失败 → guardian 回收并重建，不产生第二核；`leaseId` 变化。**含 guard 重启 + lease 丢失 + 核活于回退口（4097）→ 全候选区间归属探测收养，核数=1**（W-1） | 进程数 + owner + leaseId 前后 + `adopted/actualPort` | W2/W4/W5 | `A-17` + **`A-22`/`B-12`** |
| **C-f36-9** | **篡改投影仍按 lease 连通**：`runtime_ports.json` 写 4097/null 时消费方仍按 lease.actualPort 连通 | 篡改前后连通性 + 解析值 | W8/W5 | `A-18` + `B-11` |
| **C-f36-10** | **单核单 guard**：最多 1 核 + 1 guardian（跨进程锁）；所有权谓词不误认非本工程进程（**§4.9 操作化 + 三态矩阵，O-5**）；**不可判定占用者 → fail-closed + `undecidable`；多个本工程核 → `multi_kernel_anomaly`**（W-6）；**持有效 lease 时由周期区间扫描检出第二核**（O-8，A-19d） | 进程/owner 计数 + 锁持有 | W2/W5 | `A-19` + `A-03/A-04` + **`A-22`** |

## 二、工作包 ↔ 闭合判据（反向）

| WP | 覆盖判据 | 证据落点 | 备注 |
|---|---|---|---|
| W1 设计与审查 | C-f36-4（**设计面**；不替代 C-f36-1~3 / C-f36-6~10 的运行期证据） | `f36/**` + `test_reports/f36/b0/**` | B0 未闭合 |
| W2 看护本体 | C-f36-1 / C-f36-2 / **C-f36-6~8 / C-f36-10** | `test_reports/f36/b*/` + guard events + lease/heartbeat | 核心；lease 唯一写方；**全候选区间归属探测/收养（含回退口，W-1）** |
| W3 启动链改造 | C-f36-1 / C-f36-3 | 单测/集成 + 日志 | 含基线 attach-only |
| W4 运行时契约 | C-f36-2 / C-f36-3 / **C-f36-8** | lease/契约测试 | D9 决定落位 |
| W5 双通道 | C-f36-1 / C-f36-2 / C-f36-5 / **C-f36-6~10** | `test_reports/f36/**` | 两跑制；**A 22 / B 12** |
| W6 集成兼容 | C-f36-3 / C-f36-5 | 集成证据 | GUI/桥/F4 |
| **W8 端口解析单源（D15 消费面）** | **C-f36-3 / C-f36-6~9**（兼 C-f36-1 前置） | `A-10a/A-10b/A-10c/A-10e/A-10f/A-15~A-19/A-22` + `port_spectrum.json` 声明核对 + **`resolveSharedKernelPort()` 静态/动态处置（W-2）** + `B-10/B-11/B-12` | v2 新增；v3 补 `start_dev` 降级（N-1）；**v5 改 D15 口径**（lease 优先 / canonical 单次探测 / 不扫描）；**v6 补残留消费方 + 两个测试文件** |
| **W2 lease 写方**（D15 授权层） | **C-f36-6~8 / C-f36-10** | lease 文件 + guard heartbeat + events + `A-15~A-17/A-19/**A-22**` | v5 新增：租约唯一写方 + 跨进程锁 + 回退/收养；**v6 补全区间收养（W-1）** |
| **B2-0 前置 RED 采集**（非 WP，批次首步） | **C-f36-1（RED 侧证据）** | `test_reports/f36/pre/{A-12,B-02,B-03}_red.json` + `pre/window.md` + `pre/instrumentation_selfcheck.json` | v3 新增（N-2）；**未落盘禁止 B2 改码** |
| W7 收口 | C-f36-4 | 锚点 + current-note | 未闭合前不登记闭合 |

> **无余项检查**：C-f36-1~10 均至少被一个 WP 承载；每个 WP 至少服务一个判据。**W1 只承载 C-f36-4，其设计产出不作 C-f36-1~3 的运行期证据。** 映射与 `topology.md` §二/§三、`spec.md` §三、`ledger/B0_design.md` §十一逐字一致（O-5）。

---

## 三、测试矩阵（判据 ↔ 用例 ↔ 证据）

### 3.1 通道 A（受控机械化）

| ID | 判据 | 红先证（反事实） | 器械自检 | 证据路径 |
|---|---|---|---|---|
| A-01 | guard env 消毒 | 注入 `EUREKA_SPECTRUM_OFFSET` 仍出现 → 红 | fake spawn 捕获实际 env | `test_reports/f36/a/A-01_env.json` |
| A-02 | sidecar 原子写读 | 坏 JSON 返回对象 → 红 | 文件存在 + 内容哈希 | `.../A-02_sidecar.txt` |
| A-03 | 单 guard（锁 + pidfile） | 双 guard → 双核 → 红 | 进程计数 + 锁持有 | `.../A-03_single.txt` |
| A-04 | attach 不 spawn | 强制 spawn → 核数=2 → 红 | 端口 owner + 子进程计数 | `.../A-04_attach.txt` |
| A-05 | respawn 阈值 | 2 次即重起 / 永不重起 → 红 | 事件序列计数 | `.../A-05_respawn.txt` |
| A-06 | quiesce 有界：**D5 42 次（5 快 + 37 慢）耗尽后**停手 + ERROR + 持续告警 | 无界重起 / 42 次前停手 → 红 | 事件计数 + 进程数 + `quiesced` 标志 | `.../A-06_quiesce.txt` |
| A-07 | manager 不 spawn/kill | 仍调用 → 红 | grep + mock 调用记录 | `.../A-07_no_spawn.txt` |
| A-08 | 基线走 reload | 基线触发 spawnKernel → 红 | mock 调用记录 | `.../A-08_baseline_reload.txt` |
| A-09 | 缺失 fail-loud | 静默/兜底 spawn → 红 | 错误文本 + 无新进程 | `.../A-09_failloud.txt` |
| A-10 | 发现链（**D15：lease 优先，含 baseline / offset 分支**）：**A-10a offset≠0 解析**——读 lease.actualPort（不是 runtime_ports）；**A-10b baseline（offset=0）与 offset 同一入口**——核在 4096 监听时解析 4096（不得 4097）；**A-10c（v7/O-11 单一出口）`buildRuntimePorts().ports.kernel` 只认两个可判结果——①`== lease.actualPort`，②lease 不可用 ⇒ 必须 `null` + WARN（`null` 是确定输出，不是跳过）；核未运行同样期望 `null`（可判）；「当前不可判定」仅限器械自检失败（观测动作未发生）且须留证**；**A-10d stale lease（pid≠owner / healthz 失败）不采用，进入 canonical 单次探测（附身份谓词）**；**A-10e `start_dev` 单源判据（见下）**；**A-10f（W-2）静态断言范围扩至 `resolveSharedKernelPort()`**：不得无健康/身份校验直读 `runtime_ports`；`portSpectrum.r8c.test.ts` / `OpenCodeKernelManager.u4b.test.ts` 的旧 4097 期望必须随 D15 更新（残留旧期望 = 红） | ①采用 stale lease pid → 红；②baseline 返回 4097 → 红；③lease 有效却返回 4097 → 红；④监听 4096 而写 4097 → 红；⑤消费方扫描 → 红；⑥`resolveSharedKernelPort` 仍无健康校验直读 `runtime_ports` → 红；⑦两个测试仍断言 4097 → 红；⑧lease 不可用却既未写 `null` 也未报错（静默跳过）→ 红 | lease pid vs 端口 owner；直调 `resolveInstanceKernelPort()` + `resolveSharedKernelPort()` + `buildRuntimePorts()` vs `Get-NetTCPConnection` 全 owner 去重；grep 测试期望值；器械自检失败时记「当前不可判定」并留证 | `.../A-10_resolve.txt`（含 A-10f grep 证据） |
| **A-10e** | **start_dev 侧 D15 单源消费（OB-1；O-1 v7 改正则）**：**静态**——kernel 解析路径无端口段枚举：正则 **`range\(\s*base\s*,\s*base\s*\+\s*scan_limit`** 命中 **0**；**`scan_limit` / `base_fallback` / `SOURCE=scan` 三 token 命中均 0**（`Select-String` **大小写不敏感**）；`EUREKA_KERNEL_PORT_SOURCE` 值域 = `{lease, canonical, absent}`（不得出现 `scan`/`base_fallback`/`runtime_ports`）。**动态**——lease 有效 ⇒ 注入 lease.actualPort + `SOURCE=lease`；lease 缺失且 canonical 活 ⇒ 注入 4096 + `SOURCE=canonical`；两者皆无 ⇒ **不注入** `EUREKA_KERNEL_PORT` / `EUREKA_KERNEL_BASE_URL` + `SOURCE=absent` | **①红先证（静态两跑）**：**改前同一正则必须命中 1**（实测 `start_dev.py:357` `for cand in range(base, base + scan_limit):`）→ **改后 0**；「改前也 0」= 判据恒真，不得采纳。②lease 缺失 + canonical 死仍注入 → 红；③lease 有效却注入 canonical → 红；④改后命中 `SOURCE=scan` / `base_fallback` / `scan_limit` → 红 | grep **两跑记录**（改前 1 / 改后 0，正则 + 三 token 各一行）+ 捕获实际注入 env + 目标文件存在性 | `.../A-10e_startdev.txt` |
| A-11 | freshness（**互斥三段，N-10**）：`d <= 2×poll` = fresh / `2× < d <= 3×` = stale_warn / `d > 3×` = blind（红）。**边界**：`d==2×` 归 **fresh**；`d==3×` 归 **stale_warn**（OB-2）。**asOf 唯一源 = guard heartbeat 文件**；`sidecar.asOf` 仅作核健康参考，**不参与 blind 判定**；heartbeat 缺失 ⇒ **blind**（不得判 fresh） | ①恒判新鲜 → 红；②`d=2.5×` 判 fresh → 红；③`d=3.5×` 判非 blind → 红；④`d=2×` 判 stale_warn → 红；⑤`d=3×` 判 fresh 或 blind → 红；⑥`sidecar.asOf` 新鲜但 heartbeat 陈旧却判 fresh → 红 | 注入三档旧 `asOf`（1.5× / 2.5× / 3.5×）+ 边界（2× / 3×）；heartbeat/sidecar 双源注入对照；核对 verdict | `.../A-11_freshness.txt` |
| **A-12** | **停实例不杀核（核心 RED；RED 采集 = B2-0，见 `tasks.md` / B0 §9.2.1）** | **改前树杀 → 核死（RED）；若改后仍死 → 红** | 核 pid/owner 前后 + kill 确实发生 | `test_reports/f36/pre/A-12_red.json`（RED）+ `.../A-12_red_green.txt`（GREEN） |
| A-13 | 无窗 | 出现窗口 → 红 | 窗口枚举/启动日志 | `.../A-13_nowindow.txt` |
| A-14 | 资源/deadline | 去掉 deadline 仍通过 → 红 | 注入 avail/超时 | `.../A-14_resource.txt` |
| **A-15** | **canonical 优先（C-f36-6）**：canonical 4096 空闲 → 核绑 4096；lease `actualPort=4096` / `canonicalPort=4096` / `fallback.used=false` | 断言 `lease.actualPort==4097` 或 `fallback.used==true` ⇒ AssertionError | 端口 owner = 4096 + lease 文件命中 | `.../A-15_canonical_priority.txt` |
| **A-16** | **非核占用回退（C-f36-7；O-6 唯一语义）**：先由非核进程占 4096 → 启动 guard → 核绑 **4096 之后升序首个空闲口**（4097 空闲即 4097；4097 亦被非核占用则 4098）；lease `actualPort=N` / `fallback.used=true` / `reason=canonical_occupied_by_non_kernel`；消费方解析 = N | ①断言核未启动 / `fallback.used=false` → AssertionError；②断言**跳过首个空闲口**（4097 空闲却绑 4099）→ AssertionError；③断言逆序（绑 4096 之前的口）→ AssertionError | 占用进程 owner 命中 + 核 owner 命中 + lease 字段（4096/4097/4098 全 owner 去重） | `.../A-16_fallback.txt` |
| **A-17** | **陈旧租约回收（C-f36-8）**：lease pid 人为置死 → guardian 回收并重建；核数仍 = 1；`leaseId` 变化 | 断言旧 lease 被沿用（pid 未更新）或核数 = 2 ⇒ AssertionError | 旧/新 leaseId 对比 + 进程计数 | `.../A-17_stale_lease.txt` |
| **A-18** | **篡改投影仍按 lease 连通（C-f36-9）**：`runtime_ports.json.kernel` 改为 4097/null → 消费方仍按 lease.actualPort 连通 | 断言消费方改用 4097 / 502 ⇒ AssertionError | 篡改前后解析值 + healthz/请求结果 | `.../A-18_projection_tamper.txt` |
| **A-19** | **单核单 guard（C-f36-10）**：**a** 并发启动第二个 guard → 被锁拒绝；**b** 非本工程进程占 4096 时不得被收养；**c**（W-6）占用者**不可判定** → **fail-closed**（不 spawn、不收养）+ `undecidable` 红信号；**d（v7/O-8 可达分支）** **有效 lease 在场**（4096 主核健康、`lease.actualPort=4096`）时手工在 4097 起第二个本工程核 → 周期区间扫描须在 **≤2 个扫描周期（≈120s）**内报 `multi_kernel_anomaly`，且 **lease 不变、不收养、不杀** | ①断言第二个 guard 成功启动 → AssertionError；②断言外来进程被 adopt 写 lease → AssertionError；③断言不可判定占用者被 spawn/adopt → AssertionError；④断言**有效 lease 下第二核未被发现（无 anomaly 事件）或 lease 被改 / 第二核被 adopt 或被杀** → AssertionError | 锁持有 + 进程计数 + lease.guardPid + `undecidable`/`multi_kernel_anomaly` 事件 + 4096/4097 全 owner 去重 + 扫描周期计时 | `.../A-19_single_guard.txt` |
| **A-20** | **D5 42 次有界重试**：前 **5** 次快速（**严格序列 `[0,2,5,10,30]` 秒**，不指数、不重算）→ 后 **37** 次每 **5min** → 第 42 次后 **quiesce**（`/healthz quiesced=true`，不再重试）；核连续健康 **10min** → 计数归零。**持续告警（W-9）**：quiesce 后**每个 poll 周期**持续产出 `quiesced_alert` 事件（或等价持续信号），不得只告警一次 | ①快重试 6 次或慢重试 36/38 次 → 红；②快速间隔序列 ≠ `[0,2,5,10,30]`s 或呈指数增长 → 红；③第 42 次后仍 respawn → 红；④健康 9min 即重置 → 红；⑤总次数 ≠42 → 红；⑥quiesce 后告警停止（仅一次）→ 红 | fake clock + 事件时间差序列 + 第 42 后进程数不变 + 重置点前后计数 + quiesce 后连续 poll 告警计数 | `.../A-20_retry_budget.txt` |
| **A-21** | **D4 语义：MDLT 不依赖基线**：**静态扫描面钉死（W-7）** = `test_reports/f36/**` + 相关 `.trae/specs/**` 中标注 MDLT/机械活测的段落（含 `f36/**`、`f30/**`、`f31/**` 等涉及 B-09/B-10/B-12 的 MDLT 计划）；不得以基线（offset=0）为执行载体或前置门；动态 —— 基线不在场时 offset 实例上的 MDLT 仍通过。**证据力（v7/O-14）**：静态扫描是**弱证据**（只能证明文本不含「以基线为载体/前置门」的表述，**不能证明实际不依赖基线**）；**承重证据 = 动态部分**；报告须并列两者，不得以静态命中 0 替代动态通过 | ①断言 MDLT 需基线就绪（应失败）⇒ AssertionError；②断言测试以 offset=0 运行 ⇒ AssertionError；③扫描面外泄（未覆盖 `test_reports/f36/**` 或相关 specs MDLT 段）⇒ 红；④只报静态 0 而无动态证据 ⇒ 红 | 静态命中（应 0）+ 扫描面清单落盘 + offset 实例 env/owner + 基线进程不在场 | `.../A-21_d4_semantics.txt` |
| **A-22** | **guard 重启 + 回退口收养（W-1；C-f36-8/C-f36-10）**：先由非核进程占 4096 → guard 起核于 4097 并写 lease → 杀 guard（模拟重启）+ 删除/损坏 lease → 重启 guard → **全区间归属探测命中 4097 → 收养**（`adopted=true`、`actualPort=4097`、新 `leaseId`）；**核数=1**，4098 无新 listener | ①断言 guard 在 4098 spawn 第二核 / 核数=2 ⇒ AssertionError；②断言 `adopted=false` 或 `actualPort=4096` ⇒ AssertionError；③断言 4098 出现 listener ⇒ AssertionError | 旧/新 leaseId、`adopted`、`actualPort`、全 owner 去重（4096/4097/4098）、核进程计数、`adopt` 事件 | `.../A-22_adopt_fallback.txt` |

### 3.2 通道 B（真实多开；**每案 RED 反事实 + GREEN 正向**）

| ID | 判据 | 机判（禁开放描述） | 红先证（反事实，期望 `AssertionError`） | 器械自检 | 证据路径 |
|---|---|---|---|---|---|
| B-01 | guard + 基线 + offset A 就绪 | 核 healthz 200；lease `state=ready`；A attach；**`lease.actualPort=4096`**（O-9：字段名统一 `actualPort`，无 `kernelPort`） | 断言 `lease.actualPort==4097` | 端口 owner 命中数 >0（IPv4/IPv6 全 owner 去重） | `test_reports/f36/b/B-01_boot.json` |
| B-02 | **停 A（vite owner `/T`）**；RED 需协同窗口 | **RED 前置（改前）**：`kernel.ParentProcessId == A 的 electron pid`（证明 A 是核 owner、RED 有区分力；不成立 ⇒ 该案 RED「当前不可判定」）。**GREEN（改后）**：`kernel.ParentProcessId == guard pid`（核已脱离 A 树）；A 三端口释放；核 4096 / 桥 8770 owner **PID 不变** | ①断言 A 端口未释放；②断言核 owner PID 变化；③断言改后核 parent 仍是 A（防「green 只是没杀到」） | kill 前后 owner 均非空；A 端口确实释放；两条 parent 断言均命中 | `.../B-02_stop_A.json` |
| B-03 | **停基线（5173 树）**；RED 需协同窗口 | **RED 前置（改前）**：`kernel.ParentProcessId == 基线 electron pid`。**GREEN（改后）**：`kernel.ParentProcessId == guard pid`；核/桥 owner PID 不变 | 断言改前基线 electron pid ≠ 核 parent（RED 场景不成立 → 不可判定）或 owner 变化 | 同上 | `.../B-03_stop_baseline.json` |
| B-04 | 启 offset B attach | B 就绪；核数仍=1 | 断言核进程数 == 2 | 核进程计数 | `.../B-04_attach_B.json` |
| B-05 | 单杀核 → respawn（需窗口） | 阈值内 healthz 200；核 pid **确实变化**；桥 `kernelChannel=up` | 断言核 pid 未变化 | 核 pid 前后对比 | `.../B-05_respawn.json` |
| B-06 | 单杀 guard → 失明信号 | 核仍活；supervision **blind** 红信号落 artifact。**freshness（N-10）**：`d<=2×`=fresh / `2×~3×`=stale_warn（**非 blind**）/ `d>3×`=blind；本案 `d>3×` 落 `verdict=blind` | 断言「未报 blind 且 guard 已死」 | guard pid 变化确实发生 | `.../B-06_blind.json` + **`.../B-06_blind_signal.json`** |
| B-07 | 设置面板改 provider/key → reload | 核 pid 不变；`/config` 出现新值 | 断言新值未出现 | 改前/改后 `/config` 采样 | `.../B-07_reload.json` |
| B-08 | 无窗 + 资源 | 2min 无新窗口；guard RSS/avail 在护栏 | 断言窗口计数 > 0（人为造窗） | 窗口计数 + RSS 采样 | `.../B-08_window_resource.txt` |
| **B-09** | **会话创建（MDLT 提示词注入）** | 注入提示词 → 核侧 `session` 出现 + 消息落库；cherry 登记簿 ↔ 核侧 **K2C=0** | 断言「会话数增量为 0」 | 注入内容在核侧可检索 + 会话计数 | `.../B-09_session_create.json` |
| **B-10** | **canonical / 回退双分支（C-f36-6/7）** | 分支①canonical 空闲：核 owner=4096，lease.actualPort=4096，实例 attach 成功；分支②非核进程占 4096：guard 按**升序首个空闲**回退至 4097（O-6），lease.actualPort=4097 + fallback 理由，实例/桥均按 lease 连通，核数=1 | ①断言回退分支 `actualPort=4096` → AssertionError；②断言消费方仍连 4096（失败）→ AssertionError | 占用进程与核 owner 均命中（全 owner 去重）+ lease 字段 | `.../B-10_canonical_fallback.json` |
| **B-11** | **投影篡改（C-f36-9）** | 手工把 `runtime_ports.json.kernel` 改为 4097/null → 重启实例（不重启核）→ 实例按 lease.actualPort 连通；核/桥 owner 不变 | 断言实例改为连接 4097 或启动失败 ⇒ AssertionError | 篡改文件内容命中 + 实例解析值 + 核 healthz | `.../B-11_projection_tamper.json` |
| **B-12** | **guard 重启 + 回退口收养（W-1）** | 非核进程占 4096 → 核在 4097；单杀 guard + 删除/损坏 lease → 重启 guard → 收养 4097；`lease.adopted=true` / `actualPort=4097`；**核进程数=1**；4098 无 listener；实例按 lease 连通 | ①断言 4098 出现第二核 / 核数=2 ⇒ AssertionError；②断言 `actualPort=4096` 或 `adopted=false` ⇒ AssertionError | 杀 guard 前后 guard pid 确实变化；4096/4097/4098 全 owner 去重；lease 前后；核进程计数 | `.../B-12_adopt_fallback.json` |

> **B 组多开（N-6）**：**3 个 dev 实例（基线 + A + B）**按 §4.15（offset 领用 / 串行启动 / 默认并行不互阻）执行；被测实例是 **DUT**，按 §4.16 **v31 适用范围**不受「单一重栈」限；**不豁免** spawn 门（avail ≥ 6144MB）与单案 ≤5min。算式 3×2.6GB + 核 1GB + 桥/guard ≈ 9GB（B0 §八）。
>
> **RED 归属（N-2）**：B-02/B-03 的 RED 在 **B2-0** 采集（旧路径），证据落 `test_reports/f36/pre/`；B3 表格中的 RED 列指「反事实期望」，其**执行证据引用 B2-0**，不重复跑。

---

## 四、检查点

| CP | 内容 | 三值 |
|---|---|---|
| CP-f36-0 | B0 设计产出 + 四锚齐（本批） | **未闭合**（待 GN-004 + 人类） |
| CP-f36-1 | GN-004 **审查 T3（本次交付前审查）**（含 D15 并入面与 O-1~O-14 核销）+ 人类裁定确认（D1/D4/D5/D8/D9/D15 已确认；C-f36-1 批准待） | 未开始（裁定项已回执；审查 T3 未做） |
| CP-f36-2 | W2 guard + **lease 写方**落地 + A-01~A-06/A-10/A-11/A-15/A-17/A-19/A-20/**A-22** 绿 | 未开始 |
| **CP-f36-2a** | **B2-0 前置 RED 采集**（旧路径 A-12 / B-02 / B-03）：协同窗口 + owner 前置 + 红先证 + 器械自检落盘 | 未开始（**B2 首步阻断门：未落盘禁止任何写面改动**） |
| **CP-f36-2b** | **W8 D15 消费面落地**（`portSpectrum`（含 `resolveSharedKernelPort` 处置）/ `port_spectrum.json` / `start_dev` / manager / bridge/U0 消费方 + 两个既有测试文件）+ **A-10a/A-10b/A-10c/A-10e/A-10f/A-16/A-18** 绿（W3/W4 前置） | 未开始（依赖 W2 lease writer） |
| CP-f36-3 | W3/W4 启动链 + 契约落地（含 `kernel_sidecar.schema.json`） | 未开始 |
| CP-f36-4 | A-12 + B-02/B-03 核心红先证双绿；**B-10/B-11/B-12** 绿 | 未开始 |
| CP-f36-5 | 双通道全绿（含 C-f36-6~10 + **A-22/B-12**）+ GN-004 收口审查 | 未开始 |
| CP-f36-final | 锚点登记 + 加入 W1-β | 未开始 |

> **CP 表口径（2026-10-23）**：本节为旧启动计划表，未按 §十一 证据逐行回写；§十一 的 `C-f36-* = GREEN` **不等于 CP 已闭合**（CP 仍需 GN-004 T3 + 人类 final + W1-β 联合收口）。W1-β 以 §十一 证据表 + `tasks.md` W6/W7 串行 infra train 为准，不据此表宣称已完成。

---

## 五、红先证与器械自检（强制）

- **核心 RED（= B2-0，N-2）**：在**任何 B2 写面改动之前**、旧路径（核为实例子进程）下执行停实例树 → 断言核 owner 消失。必须留存核 pid、端口 owner、kill 命令、时间、恢复动作；证据落 `test_reports/f36/pre/`。**B2 落地后旧路径消失 ⇒ 不得在 B3 补做 RED**（补做即流程违规）。
- **O-2（v2）协同窗口（硬前置）**：A-12 / B-02 / B-03 的 RED **语义 = 杀共享核**（改前必死）。执行前必须：①按 `cross-branch-coordination` 发通告（涉争面 = 共享核 4096）；②取得他路 ack + 避让窗口并记录锚点引用与窗口起止；③窗口内完成 RED + 恢复；④复原后核对核/桥 owner 与 healthz 再释放窗口。**无窗口执行 = 流程违规**（结果不得采纳）。
- **O-4 窗口清单扩面（v7）**：判据 = **该用例是否需要停 / 杀 / 占用共享核 4096**；命中即纳入窗口。**扩充清单**：**A-15**（起核占 4096）、**A-16**（外部进程占 4096）、**A-22**（杀 guard + 删 lease + 占 4096）、**B-10**（canonical / 回退双分支）、**B-12**（guard 重启 + 回退口收养）；**按同一规则登记** B-05（单杀核）与 **A-17**（若以真实核执行；若用 fake pid 模拟则免窗口，须在案卷注明实现方式）。窗口记录统一落 `test_reports/f36/pre/window.md`（W-8）。
- **O-1（v2）owner 前置（RED/GREEN 双侧）**：
  - **RED（改前）**：必须断言 `kernel.ParentProcessId == 被测实例（A / 基线）的 electron pid`——不成立即该案 RED「**当前不可判定**」，不得报红/绿（器械自检纪律 §4.13）。
  - **GREEN（改后）**：必须断言 `kernel.ParentProcessId == guard pid`（证明核已脱离实例树）；仍等于实例 electron pid 说明改动未生效，不得报绿。
- **O-8（v2）逐案红先证**：通道 B 每案（B-01~**B-12**）均须 RED 反事实 + GREEN 正向两跑落盘；**例外**：B-02/B-03（及 A-12）的核心 RED 由 **B2-0** 采集（`test_reports/f36/pre/`），B3 只做 GREEN 并引用该 RED 证据。
- **GREEN**：改动后同法 → 核/桥 owner 不变。
- **器械自检**（每案报结论前）：
  - DOM/文件类：目标锚点 `querySelector`/`Get-Content` 命中数 >0；
  - 进程/端口类：目标 PID/端口 owner 与预期一致（IPv4/IPv6 全 owner 去重，禁 `Select -First 1`）；**无 owner / 核未运行 ⇒ 「当前不可判定」，不得报红/绿**（N-5）；
  - 注入类：注入内容在核/桥侧可检索；
  - 杀进程类：kill 前后目标 pid 确实变化（证明动作发生）。
- **freshness 判据（N-10 + OB-2）**：`d = now - asOf`；`d <= 2×poll` = fresh（含 `d==2×`）/ `2× < d <= 3×` = stale_warn（含 `d==3×`）/ `d > 3×` = blind（红）。三段互斥，不得以 `<=3×` 判 fresh。**`asOf` 唯一源 = guard heartbeat 文件**（`test_reports/kernel_standalone_guard.json` 的心跳字段）；`sidecar.asOf` **仅作核健康参考，不参与 blind 判定**；heartbeat 缺失/不可读 ⇒ **blind**（fail-closed，不得判 fresh）。
- **D15 租约判据（C-f36-6~10）**：
  - lease 必须同时满足 `state=ready` ∧ lease.pid 存活 ∧ healthz 200 才可被消费；任一不成立 = 租约失效（不得 read-through 到 runtime_ports）。
  - 回退必须取**升序首个空闲口**（4096→4097→…→4115；O-6 唯一语义）；**跳过首个空闲口** / 逆序 / 并发抢口 = 红。**作废保真**：旧表述「必须顺序 +1」作废（4097 已被非核占用时 4098 为合法）。
  - 收养必须通过所有权谓词——**字段级取法与不可得三态矩阵 = `ledger/B0_design.md` §4.9（O-5）**；**归属探测覆盖 4096→4115 全区间且先判归属、再判空闲（W-1）**；guard 重启 + lease 丢失 + 核活于回退口 ⇒ 必须收养该口（跳过并在更高口 spawn = 红）；不可判定 ⇒ fail-closed + `undecidable` 红信号，**不得 spawn**；多本工程核 ⇒ `multi_kernel_anomaly` 红信号。
  - **持有效 lease 时仍须检测区间第二核（O-8）**：每 12 poll（≈60s）单次 `netstat -ano` 快照 + 同一谓词；判「本工程核」⇒ `multi_kernel_anomaly`（不杀/不收养/不改 lease）；判「非本工程」⇒ 仅记录；判「不可判定」⇒ WARN 不升 anomaly。检查力边界：检出延迟 ≤2 周期（≈120s），须在案卷明示。
  - 消费方出现任何扫描（**正则 `range\(\s*base\s*,\s*base\s*\+\s*scan_limit`** / 端口段枚举；`scan_limit` / `base_fallback` / `SOURCE=scan` 三 token 零命中、大小写不敏感）或 `runtime_ports` 反向覆盖 = 红；**静态判据红先证：改前必须命中 1、改后 0（O-1）**；**`resolveSharedKernelPort()` 无健康/身份校验直读 `runtime_ports` 亦为红（W-2）**。
  - **canonical 单次探测必须附身份谓词（W-6）**：healthz 200 但身份不可判定 ⇒ 不采用（fail-closed）。
- **D4 语义判据（A-21）**：MDLT 计划/脚本不得以基线（offset=0）为执行载体或前置门；基线不在场时 offset MDLT 必须仍通过。**静态扫描面（W-7）** = `test_reports/f36/**` + 相关 `.trae/specs/**` 中标注 MDLT/机械活测的段落。**证据力（O-14）**：静态 = **弱证据**（只证明文本不含禁止形），动态 = **承重证据**；缺动态证据不得判绿。
- **命名与证据口径（W-8）**：协同窗口证据统一落 **`test_reports/f36/pre/window.md`**；**契约名 = `kernel_sidecar`**（schema `public/schema/kernel/kernel_sidecar.schema.json`），**运行时 lease 文件 = `kernel_instance.json`**，`kind:"kernel_lease"`；锁名 = **`test_reports/kernel_shared.lock`**（不带固定 4096）；审查轮次写作 **「审查 T1/审查 T2/审查 T3」**（GN-004 轮次，非宪法触发类型）；**轮次口径（O-10）**：「**D15 并入复审（非 T3）**」= 中间复审轮（警示放行，W-1~W-9 来源）；「**审查 T3**」= **本次交付前审查**；**不得以「T3 已过」指代 D15 并入复审**。列车写作 **「W1-β 内核列车」**。
- **判据非恒真**：新增/修改判据必须 RED（反事实断言触发 `AssertionError`）+ GREEN（正向通过）两跑。

---

## 六、证据清单（落盘要求）

| 证据 | 路径 | 形态 |
|---|---|---|
| B0 只读勘察 | `test_reports/f36/b0/readonly_survey.md` | 已落 |
| 运行时采样 | 同上 §二 | 已落（只读） |
| **B2-0 前置 RED（旧路径）** | `test_reports/f36/pre/{A-12,B-02,B-03}_red.json` + `pre/window.md` + `pre/instrumentation_selfcheck.json` | 待 B2-0（N-2；**阻断门**） |
| 通道 A 原始输出 | `test_reports/f36/a/*` | 待 B3 |
| 通道 B 原始输出 | `test_reports/f36/b/*` | 待 B3 |
| **blind 红信号 artifact** | `test_reports/f36/b/B-06_blind_signal.json` | 待 B3（O-4） |
| **端口单源一致性** | `test_reports/f36/a/A-10_resolve.txt`（A-10b/A-10c）+ `A-10e_startdev.txt` | 待 B3 |
| **D15 canonical / 回退** | `test_reports/f36/a/A-15_canonical_priority.txt` + `A-16_fallback.txt` + `b/B-10_canonical_fallback.json` | 待 B3 |
| **D15 陈旧租约 / 投影篡改 / 单 guard** | `test_reports/f36/a/A-17_stale_lease.txt` + `A-18_projection_tamper.txt` + `A-19_single_guard.txt` + **`A-22_adopt_fallback.txt`** + `b/B-11_projection_tamper.json` + **`b/B-12_adopt_fallback.json`** | 待 B3 |
| **D5 42 次重试 / D4 语义** | `test_reports/f36/a/A-20_retry_budget.txt` + `A-21_d4_semantics.txt` | 待 B3 |
| **OB-2 freshness 双源对照** | `test_reports/f36/a/A-11_freshness.txt` + `b/B-06_blind_signal.json`（含 heartbeat/sidecar 双源） | 待 B3 |
| 协同窗口记录 | **`test_reports/f36/pre/window.md`**（唯一路径，W-8；旧分散路径作废） | 待 B2-0/B3（O-2） |
| 红先证/器械自检 | `test_reports/f36/**/red_green*` | 待 B3 |
| guard events | `test_reports/kernel_standalone_events.log` | 待 B2 |
| **kernel lease / heartbeat** | `modules/模块0_核适配层/data/logs/kernel_instance.json`（含 `leaseSchemaRev`）+ `test_reports/kernel_standalone_guard.json` | 待 B2 |
| **所有权出生证（O-5）** | `test_reports/kernel_birth/<pid>.json`（`pid/createdAtMs/exePath/configPath/xdgRoots/configHash/leaseId`） | 待 B2 |
| **v7 自检（本批）** | `test_reports/f36/b0/v7_selfcheck.md` | 已落（设计面自检，**非审查结论**） |
| 变更档/快照 | `.trae/documents/YYYYMMDD_模块0_*.md` + 快照 | 待 B2 |

---

## 七、未闭合/不可判定

- 本 B0/v7 批：**未闭合**（设计产出 + D15 观察项修补 + 呈裁前 O-1~O-14 文本补丁；GN-004 审查 T1/T2 阻断已修正、**D15 并入复审（非 T3）**= 警示放行且 W-1~W-9 已处置，**审查 T3（本次交付前审查）仍待**；C-f36-1 人类批准仍待）。
- D1/D4/D5/D8/D9/**D15**：**已确认**（2026-10-20）；D2/D14 已由 D15 取代（已确认），不再挂起。
- cherry 参考资产三处改动授权：**已取得**（2026-10-20）；B2 变更档须登记原文 + 日期 + 改动清单；**W-2 追加两个既有测试文件**（同属 cherry 参考资产，随三文件授权批次留痕）。
- **OB-1/OB-2/OB-3 文本补丁**：**已落**（`ledger/B0_design.md` §9.4）；**实现与机测未做**。
- **W-1/W-2/W-6/W-7/W-8/W-9**：设计面已收口（v6），**实现/机测未做**（A-22/B-12、A-10f、A-19 a/b/c、A-20 间隔/告警、A-21 扫描面）。
- **O-1~O-14（v7）**：判据/文本面已收口（本批），**实现与机测未做**——O-1 的「改前命中 1」须在 B2 改码**前**实测留证；O-5 出生证 + 三态矩阵、O-8 周期二核检测、O-6 升序首个空闲、O-7 严格序列随 W2 落地；O-14 的 runbook `PYTHONPATH` 随 `STARTUP.md`（W8）落地。**均不构成审查通过。**
- **B2-0 前置 RED 能否建立**：**当前不可判定**（现网核 10012 为孤儿、parent 已消失；需由实例重启核建立归属）——B2-0 首步实测，不成立即该案不可判定并上报，**不得跳过、不得在 B2 后补做**。
- A-12/B-02/B-03 的 GREEN 尚未执行：**当前不可判定**（无运行期证据，不得以设计推断代替）。
- **C-f36-6~10 全部未验证**：设计已并入、机判已定义，但无运行期证据（不得以设计推断代替）；**W-1 新增 A-22/B-12 亦未执行**。
- detached 躲 `/T`、`serve` 文件重定向稳定性、核子进程残留：**当前不可判定**（见 `ledger/B0_design.md` §十四）。
- **已判定（红）不在此列**：`runtime_ports` 写方按 free_scan 写 4097（`ledger/B0_design.md` §14.1 P-1）——已判定事项，不得回写成「不可判定」；D15 下该值降为**投影错误**（不影响消费方按 lease 寻址，C-f36-9 负责验证）。

---

*文件：`checklist.md`｜2026-10-20 v7（呈裁前 O-1~O-14：正则判据 + 三 token 零命中 + 窗口扩面 + 谓词操作化/三态矩阵 + 升序首个空闲 + 严格退避序列 + 有效 lease 下二核检测 + 轮次命名 + A-10c 单一出口 + A-21 证据力）*


---

## 十、B2/B3 执行结果（2026-10-21，以本节为准）

| 判据 | 状态 | 证据 |
|---|---|---|
| C-f36-1（停实例核/桥存活） | **GREEN 侧成立 / RED 未采 → 未闭合**（B2-0 缺失） | `test_reports/f36/b01_b02_b03_instances.json` |
| C-f36-2（guard/lease/freshness/D5） | **部分**（A-03 仅同进程双 lock；真实双进程未测） | `test_f36_w5a_gaps.py` 51P |
| C-f36-3（启动链 / 端口单源 / F4 reload） | **部分**：B-05/B-07 + A-10e 静态绿；B-09 未跑 | `b05_kernel_respawn.json` / reload 200 |
| C-f36-6（canonical 优先） | **GREEN** | B-10 归位 4096 |
| C-f36-7（非核占用回退） | **GREEN**（4097） | B-10 |
| C-f36-8（陈旧/不健康租约回收重建） | **GREEN（A 类）**；真机分支未复现 | `test_A17_ours_unhealthy_is_reclaimed_not_fail_loud` |
| C-f36-9（投影篡改） | **未执行** | B-11 |
| C-f36-10（单核单 guard / 二核检测） | **GREEN（A 类）**；B-12 收养绿 | `b10_b12_fallback_adoption.json` |
| C-f36-4（锚点登记） | 本节 + tasks §十一 + 变更档 | — |
| C-f36-5（会话创建 / 桥恢复 / 无回归） | **部分**：B-05 桥恢复绿；B-09 未跑 | `b05_kernel_respawn.json` |
| 前置 RED（B2-0） | **未采 / 当前不可判定** | 见 tasks §十一 |


### 补记（2026-10-21 02:15）

| 判据 | 状态 | 证据 |
|---|---|---|
| C-f36-3 B-07（F4 reload 新值可见） | **GREEN** | `b07_config_reload.json` |
| C-f36-5 B-08（125s/资源/无探测窗） | **GREEN** | `b08_2min_resource.json` |
| C-f36-9 B-11（投影篡改） | **GREEN**（start_dev 消费面） | `b11_projection_tamper.json` |
| C-f36-5 B-09（会话创建 MDLT） | **GREEN**（eureka 模式 + DeepSeek；核会话 + 登记 + 响应） | `b09_mdlt_session.json` / `b09_provider_ready.log` |

---

## 十一、W5b 执行结果（2026-10-21，以本节为准）

> 人类裁决 C-1（重建旧路径 RED）、C-2（直接做）、C-3-C（阈值 3）后执行；本节覆盖 §十 的未闭合/部分项。

| 判据 | 状态 | 证据 |
|---|---|---|
| **B2-0 / A-12 核心 RED** | **GREEN（旧路径重建）**：kernel pid 32440 parent electron 26096；kill tree 后 803ms 内核死、4124 空；4096/8770 owner 不变 | `test_reports/f36/pre/A-12_red.json` + `instrumentation_selfcheck.json` + `window.md` |
| **B-02/B-03 RED** | 同一 B2-0 实验派生引用（不重复执行） | `pre/B-02_red.json` / `pre/B-03_red.json` |
| **C-f36-1** | **GREEN 双侧** | A-12 + `b01_b02_b03_instances.json` |
| **C-f36-2** | **GREEN（真实双进程）**：A 持锁时 B=false；A 退出后 C=true | `test_reports/f36/c2_dual/c2_dual.json` |
| **C-f36-6/7** | **GREEN（全量）**：4096 dummy → 核 4097；4096..4115 owner 全枚举；核数=1；归位 4096 | `test_reports/f36/b10_b12_full/b10_b12_full.json` |
| **C-f36-8** | **GREEN（阈值 3）**：1/2 次 fail_loud、第 3 次 reclaim；恢复/变化清零 | `test_reports/f36/c3c/REPORT.md` + `red_first.json` |
| **C-f36-9** | **GREEN（严格同实例）**：篡改 offset41 自己的投影为 4097，重启后回 4096；核/桥 owner 不变 | `test_reports/f36/b11_strict/b11_strict.json` |
| **C-f36-10** | **GREEN**：adopt 4097、`adopted=true`、kernel pid 不变、4098 空、核数=1；双进程锁 | `b10_b12_full.json` + `c2_dual.json` + A-19 |
| **C-f36-3/5** | **部分**：B-05/B-07/B-08/B-09 + A-12 有证据；**B-04 产物缺失，不得称 GREEN**（补齐或改判后再闭合） | 既有 + 本批 |
| **C-f36-4** | 本批变更档 + current-note | `.trae/documents/20261021_模块0_f36_W5b_B2-0与全证据.md` |

**未闭合**：GN-004 审查 T3（需纳入本批证据）+ W1-β 联合收口（F34/F27）。

---

## 十二、2026-11-01 人类批#2 裁决 #4：T3 P0-2 追认登记（append-only）

> 依据：`.trae/documents/20261101_模块0_S5W1启动与批2裁决.md:36`（裁决 #4 逐字）+ `.trae/documents/20261101_模块0_f36_T3P0-2追认.md`（本批变更档）。
> **性质**：**追认 ≠ 判据闭合**。本节只改「流程合规性认定 + 证据等级 + 最终依据落点」，**不产出任何新运行期证据**，**不覆盖 §十 / §十一 任何已记结论**（原文保留）。

### ① 追认 2026-10-21 C-2 直接授权为等价替代

- **追认对象**：2026-10-21 人类裁决 C-2 =「同理，直接做。没有任何障碍。」原文出处 = `.trae/documents/20261021_模块0_W1β裁决回执与C5统一模型.md:26`（前置口径同档 `:24`「隔壁 W1 已批准闭合；当前不存在任何阻碍」）。
- **适用边界（必须一并引用，禁单独引用）**：
  1. 追认范围**仅限**「`b10_b12_full` 批停杀共享核/guard 的**窗口流程合规性**」——即该批虽无 `pre/window.md` 条目，但已获人类**直接授权立即执行真机项**，故不按 `B0_design.md:715`「无窗口执行 = 流程违规，结果不得采纳」判为**整体作废**。
  2. 追认**不改变判据内容**：`spec.md §三` C-f36-6~10 的措辞、机判、红先证要求**逐字不变**。
  3. 追认**不构成形式要件补齐**：该批**无** `cross-branch-coordination` 通告锚点引用 / 他路 ack / 窗口起止时间——此三项**仍缺**，后续 W6 新证据**必须**补齐。
  4. 追认**不适用于** C-f36-9（其问题为 P1-4 判据级超范围，另案）与 `C-f36-4`（P0-1 另案）。

### ② `b10_b12_full` 证据降级为「辅助」

| 证据 | 原等级（§十一 记法） | 本批等级 | 允许用法 | 禁止用法 |
|---|---|---|---|---|
| `test_reports/f36/b10_b12_full/b10_b12_full.json`（+ `run.log`） | 判据级 GREEN（§十一 `C-f36-6/7/8/10` 行） | **辅助（auxiliary）** | 旁证、行为指纹、回归对照、与本批复核事实（桥 owner 14816 未变 / 核复原 4096）交叉引用 | **单独判 `C-f36-6/7/8/10` 闭合**；作为 W6 live 的替代；作为 A-15/A-16/A-17/A-22/B-10/B-12 的最终证据 |
| `test_reports/f36/b10_b12_fallback_adoption.json`（早期同族批） | 同上（`tasks.md §十一` 记「核心 GREEN / 计数面部分」） | **辅助** | 同上 | 同上 |
| `test_reports/f36/c3c/**`（阈值 3） | 判据级（`C-f36-8` 条件化） | 保留（通道 A 语义证据，非本批降级对象） | 阈值语义 | 不得替代 `ours_unhealthy` **真机**分支 |

> 事实登记（不美化）：`run.log` 首轮 `ok=False`（`:6-9`：`opencode count != 1` / `4096 not listening before test`），**仅第二轮 `ok=True`**（`:21`）。可用部分 = 第二轮。

### ③ `C-f36-6/7/8/10` 最终依据 = W6 合规窗口新证据

- **最终判据门（单一）**：`C-f36-6/7/8/10` 的闭合只能由 **W6 合规窗口新证据**判定——须同时满足：① `pre/window.md`（或 W6 指定窗口记录）有对应条目（含起止）；② `cross-branch-coordination` 通告 + 他路 ack 留痕；③ 逐案器械自检 + 红先证两跑；④ 单轮 ≤5min；⑤ 复原核对（核 4096 / 桥 8770 owner）。
- **现有辅助证据不得单独判闭合**（辅助证据的唯一作用是降低 W6 复跑时的预期不确定性）。
- **W6 最小取证清单（不执行，仅成文）** = `test_reports/f36/w1/W6_MIN_WINDOW_PLAN.md`。

### ④ 偏差登记（如实，不视为无偏差）

| # | 偏差 | 事实（本叶只读复核 2026-11-01） |
|---|---|---|
| D-1 | 窗口记录缺失 | `test_reports/f36/pre/window.md` **全文 7 行，只有 B2-0 一条**（`2026-10-21T18:43:02+08:00`），且该条明写「不触碰共享核 4096 / 桥 8770 / guard」；`b10_b12_full` 批**未追加任何窗口条目** |
| D-2 | 破坏性动作实际发生 | `run.log` **`kernelKilled=true` 3 次**（`18:55:12` / `18:55:46` / `18:55:50`）+ **单杀 guard 1 次**（`18:55:48`）⇒ **guard 停杀共 4 次，其中 3 次为 guard+kernel 完整停杀**；首停 pid = `guard 22600 / kernel 3924`，与同日呈报「现网核 3924 / guard 22600」逐字一致 |
| D-3 | 形式要件缺位 | 未见该批协同通告锚点引用 / 他路 ack / 窗口起止时间 |
| D-4 | 结果面收敛 | 桥 8770 owner **全程 14816 未变**；核**已复原 4096**（均从 `b10_b12_full.json` preconditions/final 独立复核） |

> **结论**：偏差**已由人类追认**，但**不视为「无偏差」**；W6 若重犯 D-1/D-3，新证据同样不得采纳。

### ⑤ 各 C 判据三值重述（本批后，最终）

| 判据 | 三值 | 一句话依据 |
|---|---|---|
| C-f36-1 | **未闭合** | GREEN 双侧在案；RED 为改码后重建旧路径 + 对象替换（P1-5）；W6 未覆盖 |
| C-f36-2 | **未闭合** | 通道 A + 双进程锁在案；无单一证据包；D5 真机未跑 |
| C-f36-3 | **未闭合** | B-05/B-07 + A-10e 静态在案；**B-04 缺失** |
| C-f36-4 | **未闭合** | P0-1：四锚状态行 + `current-note` 七字段④ 登记未做 |
| C-f36-5 | **未闭合** | B-05/B-07/B-08/B-09 在案；B-09 K2C 口径收窄；A-13 artifact 缺 |
| **C-f36-6** | **未闭合（部分达成 / 辅助证据）** | `b10_b12_full` 降级为辅助；最终判据待 W6 新证据（`actualPort=4096` / `fallback.used=false` 分支） |
| **C-f36-7** | **未闭合（部分达成 / 辅助证据）** | 同上；**4098 分支未实测** |
| **C-f36-8** | **未闭合（部分达成 / 辅助证据）** | `c3c` 阈值 3 + adopt 在案；**`ours_unhealthy` 真机分支未复现** |
| C-f36-9 | **未闭合** | P1-4 判据级超范围；`kernel=null` 分支未测；不在追认范围 |
| **C-f36-10** | **未闭合（部分达成 / 辅助证据）** | 核数=1 + 双进程锁在案；**A-19d 真机未做** |

> **§十一 原文保留**：§十一 的 `C-f36-6/7/8/10 = GREEN` 为 **W5b 时点口径**，本批**不改写**；其证据等级按本节降至「辅助」，闭合结论一律以本节 ⑤ 为准（两处并存时以本节为准，§十一 降为历史引文）。

---

## 十三、2026-11-02 GL-S5-W1-INFRA · 窗口申请单登记（append-only）

> 本叶 = GL-S5-W1-INFRA / f36「窗口申请单」叶；**全离线**（未启 dev、未连 CDP、未连 4096/8770、未启停或杀任何核/桥/guard、未跑 live、未 git 写）。变更档 = `.trae/documents/20261102_模块0_f34f36_W6窗口申请.md`。
> **性质**：本节只登记「**申请单已成文、待授权**」，**不产出任何运行期证据**，**不改 §十 / §十一 / §十二 任何已记结论**。

### 13.1 产出路径

| 件 | 路径 | 性质 |
|---|---|---|
| W6 窗口申请单（一页） | `test_reports/f36/w1/WINDOW_REQUEST.md` | **未执行**；逐案命令/判据/回滚/证据 + 停机次数与时长预算 + lease 切换风险与复原 |
| 既有最小窗口方案 | `test_reports/f36/w1/W6_MIN_WINDOW_PLAN.md` | 方案（不执行，原样保留） |
| 协同窗口记录（唯一路径） | `test_reports/f36/pre/window.md` | 开窗时**先写后做**；本轮未追加 |

### 13.2 申请范围

- **申请对象**：共享核 4096 段（4096/4097/4098）+ 共享 guard；2 个 offset 实例（A/B）。
- **桥 8770**：**只观测，不重启/不替换/不停止**。
- **窗口类型**：只读观测 + attach + **lease 切换**（guard 重启产生新 `leaseId`/`generation`）；**核 exe 不替换**。
- **四案 + A-19d**：`C-f36-6`（canonical 优先）、`C-f36-7`（4097/4098 回退）、`C-f36-8`（陈旧租约回收 / `ours_unhealthy` 阈值 3 / adopt）、`C-f36-10`（单 guard + 核数=1）、`A-19d`（有效 lease 下二核 → ≤120s `multi_kernel_anomaly`，lease 不变、不收养、不杀）。
- **时长/停机**：单轮 ≤5min；总 ≈39min（申请 45min）；**共享面停机 4 次**（R6 两次 / R3 一次 / R7 前复原一次）；**桥停机 0 次**。

### 13.3 开窗前置现状（2026-11-02 20:1x 只读）

| # | 前置 | 现状 |
|---|---|---|
| P-1 | B7 稳定门结论或人类豁免 | **未满足**（W0：5 判据 0/5；③ CPU 峰值 43.7% > 30%、110s 超时）⇒ **须人类显式豁免** |
| P-2 | 核 owner + 版本 | 满足：4096 owner **34132**；构建 **`0.0.0-dev-202610240406`**；lease `state=ready`/`actualPort=4096`/`generation=2` |
| P-3 | 桥 owner | 满足：8770 owner **12320**（只观测） |
| P-4 | offset（非 baseline） | offset **24 / 26 三口 FREE**；**25 被未登记实例占用**（owner 34368/33068）⇒ 用 24/26 |
| P-5 | B-04 补齐 | 方案在案，证据缺 |
| P-6 | 单轮 ≤5min | 已内建 |
| P-7 | 器械自检 + 红先证 | 未跑（窗口内） |
| P-8 | 资源门 | 满足：`avail ≈ 10497MB` |

### 13.4 授权与执行责任

- **待 D5 第二段授权**；未获授权不得开窗（且 P-1 还需人类豁免）。
- 执行责任人 = **GL-S5-W1-INFRA 派出的执行叶**；`actual agent id` 由**拉起方**从 `task` 结果捕获回填。
- 门位成立要件不变（`topology.md §九 9.1` 五要件）：窗口记录 + 协同通告与 ack + 器械自检与红先证 + 单轮 ≤5min + 复原核对。

### 13.5 三值（不变）

| 判据 | 三值 |
|---|---|
| `C-f36-6` / `C-f36-7` / `C-f36-8` / `C-f36-10` | **未闭合（部分达成 / 辅助证据）** |
| `W6` | **未闭合**（live 端到端 = **当前不可判定**） |
| `C-f36-1/2/3/4/5/9` | **未闭合**（本节不改） |
| f36 整支 | **未闭合** |

> 本登记**不宣称 W6 完成、不宣称 f36 闭合**；`b10_b12_full` 仍为**辅助证据**，不得单独判闭合。
