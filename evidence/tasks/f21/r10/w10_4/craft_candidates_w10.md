# W10-4a craft 候选草案 —— 多开并行 MDLT 纪律（拟 §B-增补12 · F21-B-65 ~ B-76；W10-4a2 修订）

> 批：F21 R10 W10-4a（草拟）→ **W10-4a2（草稿修订，2026-10-08 晚）**。工作目录 d:\eureka_agent。
> 状态：**只草拟、未入册**——本报告为 craft 候选原稿，未经 GN-004 通道审查与 H4 人类批准，**不得直接追加**族手册；正式追加由主线程在 GN-004 后执行（spec §11.3 通道：候选报告 → GN-004 → H4 人类批准 → s0401 → 追加）。
> **修订（W10-4a2）**：增量并入 **W10-5 结果**（桥 listen backlog 128 / `EUREKA_BRIDGE_LISTEN_BACKLOG` 回退口 / healthz `bridgeCounters` / 独立桥看护 launcher + runbook；RED 8f/2p → GREEN 10/10 + 13/13；反事实 6/6）· **F20×F21 两 episode 共识**（episode A `20261008_模块0_F20F21_桥容量与停止链收敛协同.md`；episode B `20261008_模块0_F21F20_多开共存与清场纪律协同.md` §9.3/§9.4/§10/§11/§12）· **2026-10-08 17:13 意外关机事件取证**（Kernel-Power 41；预防性护栏依据）。**B-65~B-74 编号与正文不动**；**B-68 增量更新**；**新增 B-75 / B-76**（总数 10 → 12）。
> 来源 = W10 全链：W10-1（`test_reports/f21/r10/w10_1/`）· W10-2（`test_reports/f21/r10/w10_2/` + `.trae/documents/20261008_模块0_桥容量参数化增强.md`）· W10-3（`test_reports/f21/r10/w10_3/`）· **W10-5（`test_reports/f21/r10/w10_5/` + `.trae/documents/20261008_模块0_桥backlog与独立看护收敛.md`）** · 蓝窗事件（`.trae/documents/20261008_模块0_蓝窗风暴再发与F20轮询源抑制.md`）· W10 立案档（`.trae/documents/20261008_模块0_多开并行活测能力落实.md`）· 两 episode 协同锚点（见上）。
> 编号假设：族手册当前至 §B-增补11 / F21-B-64（2026-10-07 实测 213,661B / 1388 行）⇒ 本批拟 **§B-增补12 = F21-B-65 ~ F21-B-76（12 条）**；主线程/GN-004 可重排或裁剪。
> 格式映射说明：本草案逐条按任务口径给「标题 / 作用域标签 / 做法 / 判据 / 证据 / 日期 / 失效条件」；入册时依族册体例合并为「**内容** = 做法 + 判据」两段（含去重声明后按 §B-增补11 同型格式排版）。
> 纪律声明：本草案全部写面 = `test_reports/f21/r10/w10_4/`；未 spawn 任何实例/核/桥；未触碰 AGENTS.md / 族手册 / public / rules / current-note.md / f17 / f20_live / cross_branch / snapshot_rollup；subprocess 全程 `creationflags=0x08000000`；PowerShell 5.1；无 emoji。

---

## 〇、总览表

| # | 编号（拟） | 标题 | 证据主路径 |
|---|-----------|------|-----------|
| 1 | F21-B-65 | 多开阻塞归因口径——策略因 vs 物理因分离（「他路在场即阻塞」禁止化） | `w10_1/w10_1_report.md` §一 + `attribution.json` |
| 2 | F21-B-66 | offset 领用与端口段避让（含登记机制与运行期权威交界） | `w10_1/parallel_plan.md` §一 + `w10_3/rounds/port_owner_check.json` |
| 3 | F21-B-67 | 单实例 footprint 与 N 实例预算表（2.6GB/实例；N=3~4；串行 + 6144 门） | `w10_1/budget.json` + `snapshots/tree_steady.json` |
| 4 | F21-B-68 | 桥容量单点定义（24/48/32 + backlog 128 + 计数器 + 独立看护；W10-5 增量） | `20261008_模块0_桥容量参数化增强.md` + `w10_2/logs/{red,green}_w10_2.txt` + `w10_5/` 档 |
| 5 | F21-B-69 | 跨支线清场禁忌——禁按名匹配杀 `start_dev`；连带断管 → EPIPE 降级 | `w10_3/w10_3_report.md` §一事件B/§七 N-A + `memory_timeline.md` |
| 6 | F21-B-70 | 核口漂移与 `runtime_ports` 运行期权威（多栈共存；4096→4097） | `w10_3/w10_3_report.md` §七 N-B + `w10_3/rounds/kernel_launch.json` |
| 7 | F21-B-71 | 测试装置禁可见窗（蓝窗再发处置 + 看护闸兜底边界 + 源侧 hand-off） | `20261008_模块0_蓝窗风暴再发与F20轮询源抑制.md` + `test_reports/f21/r10/ps_guard.log` |
| 8 | F21-B-72 | MDLT 注入配方硬化（bring_to_front + JS focus 回退 + 回读校验 + insert_text/native-setter 回退链） | `w10_3/scripts/turn_probe.py` + `w10_3/rounds/r*_turn_*.json` |
| 9 | F21-B-73 | 桥 SSE 冷启头延迟观测口径（0.9~2.0s 随并发缓增；回落基线 + 对照设计） | `w10_3/bridge/burst_n{8,16,18}.json` + `w10_3/bridge/bridge_log_excerpt.txt` |
| 10 | F21-B-74 | 治理对账冷路径拖慢退出（测试时间 vs 退出耗时背离指纹；T-17 最小复现） | `w10_2/logs/finish_diag_{repro,noreconcile}.txt` + `diag_finish_stall_r3_threads.txt` |
| 11 | F21-B-75（新） | 桥 backlog 饱和的客户端分型判据（三态混叠 → 结构性确定性口径） | `w10_5/scripts/probe_client_diff.py` + `w10_5/logs/probe_client_diff_calibration.txt` |
| 12 | F21-B-76（新） | 压测/批量任务的资源护栏（≤256 / RSS 1GB / avail 6GB / join 超时） | `w10_5/logs/*.txt`（`[I7-res]` 行）+ `w10_4/crash_evidence_20261008.md` |

---

## 一、候选条目

### F21-B-65 · 多开阻塞归因口径——策略因 vs 物理因分离（「他路在场即阻塞」禁止化）

- **作用域标签**：`[实现内通用]`（多支线/多进程共享环境下的活测阻塞判定与归因；一切「他路在跑我就等」类门禁）
- **做法**：对每一个「无法继续/推迟」事件做**逐案归因**，三类分账——**策略因**（为单实例时代自设的门禁/静默窗/单实例假设，如「任一 dev 实例在场即锁」）· **混合**（策略窗叠加资源抢跑）· **物理·技术因**（资源耗尽、共享栈缺陷、会话隔离缺陷）。归因须量化双比例：**案例级**（本批 11 例：纯策略 8 / 混合 1 / 纯物理·技术 2 ⇒ 策略相关 **9/11 ≈ 82%**）与**单门禁检查级**（f17 门禁 16 次阻塞：进程数因 **16/16 = 100%**、内存伴因 6/16 = 37.5%、端口因 **0/16**——其自证「门禁口径=任一 dev 实例在场即锁；非端口/内存瓶颈」）。凡门禁以「进程名/cmdline 匹配（`npm run dev`/`electron-vite`）」或「任一同族实例在场」为条件 = **策略因伪阻塞**，判定收窄为真阻塞五类（见判据）。
- **判据**：① 判「阻塞」必须落到**真阻塞五类**之一：空闲内存 < 6144MB（目标 8192MB）/ 目标实例端口段被占 / 测试所需共享核·桥不可用（含核缺 `OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS=true`）/ 显式独占锁被持有（仅 baseline 目标测试的 `cdp_run.lock`）/ 本实例自管槽位口段被占；② 「他路 dev 进程存在」「他路文件 mtime 活动」「他路常规 CPU 活动」= **降级观察项**（记录、不构成等待理由）；③ 门禁实现不得以进程名/任一同族进程在场为阻塞判据——该形态本身即「策略因阻塞现场」，应按缺陷登记；④ 归因结论逐案带证据路径且可复算（比例数字可从 `attribution.json` 重算）。
- **证据**：`test_reports/f21/r10/w10_1/w10_1_report.md`（§一归因 + §六.4/5/6）· `test_reports/f21/r10/w10_1/attribution.json`（16 检查明细 + 11 案例表 + quantification）· f17 门禁证据 `test_reports/f17_r4/d/r6/b2/p4/gate_blocked_evidence.json` + `test_reports/f17_r4/d/r6/b2/p4/gate_wait_log.jsonl`（只读引用）· F20 quiet-gate 双向失效（「文件静默≠同核会话静默」，见 `w10_1_report.md` §六.5 与 F20 note，只读引用）· 判读反例 = F20 B6-3 第 2 轮「同核 F21 GN-004 会话并发污染」（物理/技术因的真实样例，同上 §1.2 案例 10）。**日期**：2026-10-08。**失效条件**：共享核/桥改为每实例隔离、或跨支线资源仲裁自动化后，「共享面竞争」与策略门禁退场（归因口径保留方法价值，降为历史案例）。
- **去重/关系**：与 **F21-B-38**（多实例连锁失败归因——全体同时失效先查 OS 资源与上游链路、后判产品缺陷）同族但不同面：B-38 管「机器级连锁失效」的归因次序，本条管「他路在场即锁」类**策略因伪阻塞**的分账与收窄；不重复。

### F21-B-66 · offset 领用与端口段避让（含登记机制与运行期权威交界）

- **作用域标签**：`[实现内通用]`（多实例 dev 并行活测的端口/offset 分配与防撞号；一切 `EUREKA_SPECTRUM_OFFSET` 用法）
- **做法**：每实例以 `EUREKA_SPECTRUM_OFFSET=<N>` 领用唯一 offset，端口谱 vite = 5173+N / cdp = 9333+N / api = 23333+N；选前**双避让**——① 避 F17 保留段（offset 1~10 会撞 5175-5183 / 9334-9343 / 23335-23344；另 4100-4113 / 8772-8779 为其自管槽）；② 避近期已用槽（100/120/140/160/180/200/220/240/260/300/400/500 等，见 `test_reports/instances/` 目录与 `test_reports/runtime_ports_*.json`）。CDP 一律连**本实例口**（9333+N）免除 baseline 9333 单点。**领用登记机制（提案，落点待人类裁决）**：开前登记、关闭后标记释放（append 式、保留行不删）；登记表 = 计划面，冲突时以运行期事实面（`runtime_ports*.json` + 实际监听 owner）为准。
- **判据**：① 目标端口族（vite/cdp/api）启动前全空、启动后 owner **一一属于本实例树**（双栈 owner 去重核对，禁 `Select -First 1`）；② 三实例稳态 9 端口各单 owner（本批 11/11 单 owner）；③ 跨实例不串证 = 各实例 DOM 只含本实例 needle 且不含他实例 needle；④ 撞号（目标段被占）为真阻塞五类之一，换 offset 即可化解——不得因他路占用**不相交**口段而等待。
- **证据**：`test_reports/f21/r10/w10_1/parallel_plan.md` §一（offset 选取建议 320/340/360 + 留期建议）· `test_reports/f21/r10/w10_3/w10_3_report.md` §二/§五 + `test_reports/f21/r10/w10_3/rounds/port_owner_check.json`（前/后 11/11 单 owner）+ `test_reports/f21/r10/w10_3/snapshots/steady_3i.json`（9 端口单 owner）· 实例目录证据 `test_reports/instances/dev-{220,240,260}/` + `test_reports/runtime_ports_dev-{220,240,260}.json`。**日期**：2026-10-08。**失效条件**：端口分配改为动态注册/预留机制（登记表与避让段退役，改以注册服务为准）。
- **去重/关系**：与 **F21-B-40**（offset 路径漂移缺陷族——代码内 offset 路径拼接缺陷）不同面：本条管运行期端口分配与进程/端口核对；与 §B-增补11 B-52 的「族口集合」为同域不同用途（B-52 判弹窗，本条判占用）。

### F21-B-67 · 单实例 footprint 与 N 实例预算表（2.6GB/实例；N=3~4；串行 + 6144 门）

- **作用域标签**：`[实现内通用]`（同机多开 dev 实例的容量预算与 spawn 门；本机/近同配机器）
- **做法**：以 WS 总和控制台实测单实例分量（**15 进程 / ≈2642MB**；大头 = vite 构建链 1597MB，其中 **electron-vite node 单进程 1434.5MB = 单实例 54%**）；双口径记录：名义 WS 2641.7MB / 净增量（avail 差）稳态 ~1575MB、启动峰值 ~2897MB；boot ≈80.6s（无活核时另有核口扫描前置 ~41s）。预算公式：`remaining = avail_prelaunch − N×单实例 − 核(~1024MB 估) − 桥(~56MB)`，floor = 6144MB；输出 N 表（安全 3 / 推荐 4 / 边界 5 / 超 6）。启动管理 = **串行** + **spawn 前 avail 门**。
- **判据**：① 当前背景（本机 27.7GB 总、测量前 avail 15318MB、4 agent 宿主 ~4.3GB）安全 **N=3**（严格 WS 口径贴线）、推荐 **N=4**（边际口径）；② spawn 前 **avail ≥6144MB（硬）/ ≥8192MB（软）**，不满足先受控关闭自有冗余实例或等待/协调，不得盲启；③ **实例串行启动**（单实例启动峰值 ~2.9GB，同启即瞬时叠加）；④ 背景变化（宿主数/系统负载）时按公式重算，不得沿用旧表；⑤ 实测对照：W10-3 三实例就绪前 avail 7123/9450/7939、稳态 6414（≥硬门）——与预算表 N=3 边际口径（~9.5GB 余）偏差因背景不同，登记为「预算表绑定测量时点背景」。
- **证据**：`test_reports/f21/r10/w10_1/budget.json`（machine/single_instance/budget_table/basis）· `test_reports/f21/r10/w10_1/w10_1_report.md` §二/§三 · `test_reports/f21/r10/w10_1/snapshots/{env_before,prelaunch,mid,steady,after,final,post_check}.json` + `snapshots/tree_steady.json`（15 进程逐条）+ `snapshots/measure_220.log` · `test_reports/f21/r10/w10_3/memory_timeline.md`（三实例实测 avail 时间线 + spawn 门记录，含 260 首启 5600<6144 受阻未盲启）。**日期**：2026-10-08。**失效条件**：机器更换/内存扩容；或 vite 链内存大头（1434.5MB）被优化治理后须重测。
- **去重/关系**：与 **F21-B-45**（多实例默认检查单）互补——B-45 是 R8 期检查单，本条补实测数字与预算公式；与 **F21-B-38** 的「spawn 预算 + 串行」为量化升级（B-38 提纪律，本条给数字与门槛）。

### F21-B-68 · 桥容量单点定义（24/48/32 + backlog 128 + 前缀统一 + SSE=2×worker 关系式；W10-5 增量）

- **作用域标签**：`[实现内通用]`（本工程共享桥容量参数的读改与多开容量评估）
- **做法**：桥容量三参数收敛到单点定义 `modules/模块0_核适配层/u0_capacity_params.py`（env 解析 + 缺省值 + 关系式，仅依赖标准库，被 `u0_http_bridge.py` / `u0_kernel_adapter.py` 单向接入）；缺省 **worker=24 / SSE 池=48 / HTTP 池=32**（SSE = 2×worker，关系式在单点内表达）；env 前缀统一 `EUREKA_BRIDGE_`（新规范名 `EUREKA_BRIDGE_SSE_MAX_CONNECTIONS` / `EUREKA_BRIDGE_HTTP_MAX_CONNECTIONS`），旧名 `U0_*` 保留兼容读取（**新名优先**；实现注记：已设置但非法 → 回退缺省、不再读旧名）；keepalive 10 / GOV_QUEUE 4096 / W8 心跳超时维持；槽满语义保持 **accept 阻塞排队（不拒绝、不 5xx）**。
- **做法增量（W10-5）**：① **第四参数 listen backlog**：`request_queue_size` 缺省 5 → **128**，入同一单点（`BRIDGE_LISTEN_BACKLOG` / env `EUREKA_BRIDGE_LISTEN_BACKLOG`；**置 5 = 逐字节旧行为回退**；实例级注入先于 `listen()` 生效）；② **连接层计数器可观测**：`/healthz` 增量 `bridgeCounters`（add-only：accepted / rejected / queueDepth / queueDepthMax / workerBusy / workerCapacity / listenBacklog）——饱和归因不再只能靠客户端 `fetch failed` 反推（内核 backlog 溢出拒连服务端不可见 = 诚实边界，`rejected` 只承载服务端可见失败）；③ **独立桥看护（方案 (b)）**：`u0_bridge_standalone.py` launcher（复用 `bridge_guardian.SharedBridgeSupervisor`，env 消毒 + guard pidfile + `--status`/`--stop` 精确单 PID 防误杀他栈桥；miss_threshold=2）＋受控过渡 runbook（`w10_5/runbook_transition.md`，本批不执行）——桥脱离任一 `start_dev` 树，不再随栈生灭连带全体 attach 实例（episode B §10.2-3 共识 (b)，回退 (a)）。
- **判据**：① 缺省值断言（旧码跑新判据必红：16/32/20 ≠ 24/48/32）；② env 矩阵（新旧名/优先级/非法回退）以子进程独立导入验证；③ 关系式 `SSE = 2 × worker` 恒成立（改一个忘一个 = 新瓶颈）；④ live 面判据 = n16 档并发 SSE=21（> 旧上限 16）全数 200 ⇒ 升档生效；n18 档 23/24 贴线仍全绿；⑤ **越容量档（≥25 > worker 24）为队列语义未实测**（标注）；⑥ **W10-5 backlog 判据组**：C1 缺省 128（实例级先于 listen）/ C2 env 矩阵（含置 5 回退）/ C3 healthz 增量与向后兼容 / C4 饱和红绿（小 backlog 拒连 vs 128 零拒连）/ C5 队列语义回归钉；⑦ **W10-5 红绿/反事实**：RED 8f/2p（standalone 1 collection error = 新能力缺席的如实红）→ GREEN backlog 10/10 + standalone 13/13；反事实 6/6 如期 `AssertionError`；⑧ **独立看护 live 面**（留协同窗口）：过渡后 `bridgeCounters.rejected == 0` + 零连接级拒连 + sidecar pid 对账一致。
- **证据**：`.trae/documents/20261008_模块0_桥容量参数化增强.md`（方案 + 结果 §2 RED 7f/4p → GREEN 11p）· `test_reports/f21/r10/w10_2/logs/red_w10_2.txt` / `green_w10_2.txt` / `finish_capacity_new.txt` · `test_reports/f21/r10/w10_2/sha256_final.json` + `pre_snapshot/` · live 交叉 `test_reports/f21/r10/w10_3/bridge/burst_n{8,16,18}.json`（§四 判定 GREEN）。**W10-5 增量证据**：`.trae/documents/20261008_模块0_桥backlog与独立看护收敛.md`（§结果：RED→GREEN + C4 标定段 + §7 资源护栏）· `test_reports/f21/r10/w10_5/sha256_final.json`（`u0_http_bridge.py` = `CFB5205D…` / `u0_capacity_params.py` = `C113823B…` / `u0_bridge_standalone.py` = `68448B1B…`）· `w10_5/logs/{red_backlog_run2,green_backlog_run2,green_standalone_run2}.txt` · `w10_5/logs/counterfactual_w10_5.txt`（6/6）· `w10_5/logs/demo_bridge_counters.txt`（accepted 1→3→4 单调）· `w10_5/runbook_transition.md` · 共识引用：episode A §3.1/§7（F2 让位、backlog 未覆盖定谳）+ episode B §9.4/§10.4/§11.1/§12（F20 反请求 → F21 纳入、共识 7/7、过渡方案 ack）。**日期**：2026-10-08。**失效条件**：容量参数改由运行期配置中心/自动伸缩接管后，单点常量定义退役；独立看护 live 过渡完成后过渡期条目转历史；env 置 5 即逐字节回退 backlog 行为。

### F21-B-69 · 跨支线清场禁忌——禁按名匹配杀 `start_dev`；连带断管 → EPIPE 降级

- **作用域标签**：`[实现内通用]`（多支线共存期的受控重载/清场脚本设计；一切「替换自己的栈」的运维动作）
- **做法**：清场/受控重载**只许按自己启动的 PID 树或其端口 owner 定位**；**禁止按进程名（如 `start_dev`）全局匹配终止**——同名进程属于他路时会被连带杀，被连带的一方 stdout 断管进入 **EPIPE 降级**态：进程树存活、CDP 挂起、注入失效（「看似在跑、实则降级」）。健康度判据须补 **stdout/日志活性**（app 日志 EPIPE 行计数）+ CDP 可连性，不只看进程存在；发现降级 ⇒ 受控重启自身实例（新 launcher），**不复用降级实例**。归因纪律：清场方口径未取证时如实登记为**跨支线清场口径问题**（现象级证据在档），不硬指任何一方产品缺陷。
- **判据**：① 降级指纹 = 实例 app 日志 EPIPE 行数激增（本批 dev-220 实测 **10455 行**）+ CDP/注入失效 + 进程树存活三者同现；② 复核手段 = `applog_check.py` 式速查（逐实例输出行数/EPIPE 计数/last_ts）；③ 对照 = 重启链路（全新 launcher）后同配方全绿 ⇒ 降级态可恢复；④ 本批受控重载双方（F20 新栈 vs 我方实例）各自零 kill 他路的纪律下仍发生连带——证明**仅自律不足、须按 PID 白名单**。
- **证据**：`test_reports/f21/r10/w10_3/w10_3_report.md` §一事件 B（16:03:39 连带：我方 launcher 24940/28708 被杀 → 断管 → EPIPE）+ §六.2（清场口径未取证登记）+ §七 N-A · `test_reports/f21/r10/w10_3/memory_timeline.md` §注 · `test_reports/f21/r10/w10_3/snapshots/ps_tree_now.json` · `test_reports/f21/r10/w10_3/scripts/applog_check.py` · 原始日志 `test_reports/instances/dev-2xx/userData/logs/app.*.log`（EPIPE 行计数）。**日期**：2026-10-08。**失效条件**：启动器改为作业对象/进程组隔离（可按会话回收整树）后，「按 PID」可放宽为「按进程组」；或跨支线清场协同协议（见 §4.15 协调触发）落地并普及后。
- **去重/关系**：§B-增补3 B-6 注记（进程安全纪律：只按自建 PID 终止、禁按镜像名 taskkill、共享进程零触碰）的**增补**——B-6 管「自己不该杀谁」，本条补「被误杀后的降级形态、检测指纹与恢复路径」。

### F21-B-70 · 核口漂移与 `runtime_ports` 运行期权威（多栈共存；4096→4097）

- **作用域标签**：`[实现内通用]`（多栈共存下共享核端口的判定与引用；一切写死「核=4096」的探针/脚本）
- **做法**：多栈共存时新起 dev-default 的 free_scan 在 4096 被占后**漂移至 4097**（本批 F20 新栈实证）；「共享核 = 4096」是**默认值而非事实**——运行期唯一权威 = `test_reports/runtime_ports*.json`（各实例自写）+ 实际监听 owner。实例/桥解析口必须运行期校验（`bridge_instance.json.kernelBaseUrl` = 实际口）；探针连核前先读 runtime_ports 并验端口 owner（双栈去重）。
- **判据**：① 桥 `kernelBaseUrl` 与实例核口解析一致（本批三实例 + 桥全部解析为 4096 ✓）；② 「计划口 ≠ 运行口」时以运行口为准，并在 note 登记漂移事件（本批 4096/4097 双源并存）；③ 端口 owner 判定含 IPv4/IPv6 全 owner 去重（禁 `Select -First 1`）；④ 核重启/替换后必须重新解析（不得沿用缓存口）。
- **证据**：`test_reports/f21/r10/w10_3/w10_3_report.md` §一事件 B + §七 N-B · `test_reports/f21/r10/w10_3/rounds/kernel_launch.json` + `snapshots/kernel_up.json` · `test_reports/f21/r10/w10_3/scripts/port_owner_check.py` · `test_reports/runtime_ports_dev-{220,240,260}.json` + `test_reports/runtime_ports.json`（2026-08-25 起既有口径）。**日期**：2026-10-08。**失效条件**：核口固定分配或引入端口注册中心后退役。

### F21-B-71 · 测试装置禁可见窗（蓝窗再发处置 + 看护闸兜底边界 + 源侧 hand-off）

- **作用域标签**：`[实现内通用]`（一切会 spawn 子进程的测试装置/探针/轮询/守护；人类桌面观感红线）
- **做法**：三条链——① **源侧**：一切装置 spawn 子进程必须带无窗旗标（py `creationflags=0x08000000`；node `windowsHide`），含「**历史一次性装置复用前先补**」；② **应急**：ctypes 看护闸（`ps_burst_guard.py`：psutil 枚举 + `EnumWindows` + 窄签名匹配 + `ShowWindow(SW_HIDE)` + 记账归属，0.12s 轮询，零 spawn）仅作**兜底**，不替代源侧根修、不 kill 进程；③ **分工与 hand-off**：根修在装置归属方（本批 = F20 live 110s 轮询装置补旗标）；根修完成前看护闸在岗，人类观感红线优先于他支线在飞实验（只隐藏、不打断）。
- **判据**：① 零窗验收仍须**停看护后生拍**（承接 B-50「看护在岗时零窗判据须生拍」）——看护日志零归属 ≠ 零窗；② 看护日志（HIDE 事件 + 归属表）可对账；③ 红先证：本批「构造可见窗 → 应被 HIDE」的现场红证因人类「不允许再出现弹窗」指令**豁免**（如实登记，以逻辑审查 + 下一轮真实活动期观测替代）；④ 反例定性 = 未加旗标的周期性装置（110s 节奏 = 「不断弹」）在桌面持续产生可见 console 窗。
- **证据**：`.trae/documents/20261008_模块0_蓝窗风暴再发与F20轮询源抑制.md`（源定位 + guard 重臂 + 观察窗验证 + 红先证豁免登记）· `test_reports/f21/r10/ps_burst_guard.py` + `test_reports/f21/r10/ps_guard.log` · F20 活动时间线（只读）`test_reports/f20_live/wave/b63d_*.json`。**日期**：2026-10-08。**失效条件**：全仓 spawn 统一封装（封装自带旗标）且历史装置清理完毕后，看护闸退役；「禁可见窗」纪律保留。
- **去重/关系**：**F21-B-46**（spawn 无窗旗标全链检查单）与 **F21-B-63**（ctypes 看护闸手法）的**再发案例与增量**：新增面 = ①「历史装置复用未补旗标」的复发路径；②源侧/兜底分工与人类红线链路；③红先证豁免的登记先例。

### F21-B-72 · MDLT 注入配方硬化（bring_to_front + JS focus 回退 + 回读校验 + insert_text/native-setter 回退链）

- **作用域标签**：`[实现内通用]`（CDP/Playwright 驱动真实键入的 MDLT 注入；失焦窗与降级实例场景）
- **做法**：注入四段硬化（turn_probe.py 已实现）：`bring_to_front`（窗口前置）→（click actionability 失败则 **JS focus 回退**）→ 键盘注入（真实键事件）→ **回读校验**（textarea value == prompt 才算注入发生）；失败再走 `insert_text` / native-setter 回退链。配套认知：① 失焦窗 rAF ~1Hz 节流会让 Playwright click actionability 超时（族册「已知陷阱⑰」的配方化处置）；② 对降级实例（EPIPE 态）注入恒失败是**器械区分的正常信号**（不是配方失效），该实例结论只能「当前不可判定」，不得报产品通/红。
- **判据**：① 回读通过为「注入发生」自检前置（本批 relaunch 后全走 keyboard_type 直通，**回退链未触发——登记为「未触发」**）；② 终判仍为核侧 needle 可检索（承接 B-47：DOM 只作过程观测，核侧持久化为终判）；③ 四环断言（注入环/执行环/事件环/呈现环）逐环机判，呈现环含跨实例互斥（只含本实例 needle）。
- **证据**：`test_reports/f21/r10/w10_3/w10_3_report.md` §七 N-C + §五自检表 · `test_reports/f21/r10/w10_3/scripts/turn_probe.py` · `test_reports/f21/r10/w10_3/rounds/r2_2i_turn_{220,240}.json` + `r3_3i_turn_{220,240,260}.json`（含 posts/DOM/DB/注入回读）· `test_reports/f21/r10/w10_3/rounds/db_excerpt.json`。**日期**：2026-10-08。**失效条件**：输入框组件重构/焦点语义变化；或失焦节流机制被产品侧解除。
- **去重/关系**：F16-E2-7/8/9（playwright 真实输入主轨）与 B-47（JS 派发静默失效）的配方化累积；本条增量 = **回退链完整形态 + 回读校验前置 + 降级实例判读**。

### F21-B-73 · 桥 SSE 冷启头延迟观测口径（0.9~2.0s 随并发缓增；回落基线 + 对照设计）

- **作用域标签**：`[实现内通用]`（桥/网关类 SSE 端点的并发订阅观测与「无池饱和」判据）
- **做法**：裸 socket 并发订阅 `GET /api/event`，测**头延迟 / 首字节**双口径；hold 后关闭，核对桥→核 ESTABLISHED **回落基线**（泄漏判据）+ CLOSE_WAIT=0；期间 healthz 采样 + 核直连对照（分流「桥问题 vs 核问题」）。本批基线数字（并发档）：**头延迟 n8=0.94s / n16=1.53s / n18=1.65s（随并发大致线性缓增），首字节 max 分别为 1.07 / 1.78 / 1.99s——并发 18 仍 <2s，无池饱和**。
- **判据**：① 全档 200（8/16/18）；② 客户端关闭后桥→核连接数回落基线 5（= 3 实例 GES + F20 新栈 1 + 余 1）且 CLOSE_WAIT=0 ⇒ 零泄漏；③ 核直连对照恒 200（排除核侧故障）；④ 器械自检：扫描器对不存在路径 404（判别有区分力）+ **器械假红修复留档**（首轮 `http.client` sock 缺陷误报 8×None → 修复后 8×200，两跑对照）；⑤ n18=23/24 贴线仍全绿；越容量档未实测（标注）。
- **证据**：`test_reports/f21/r10/w10_3/w10_3_report.md` §四 · `test_reports/f21/r10/w10_3/bridge/burst_n8.json` / `burst_n16.json` / `burst_n18.json` · `test_reports/f21/r10/w10_3/bridge/bridge_log_excerpt.txt` · `test_reports/f21/r10/w10_3/bridge/instrument_false_red_n8.txt`（器械假红两跑留档）· `test_reports/f21/r10/w10_3/scripts/burst_probe.py`。**日期**：2026-10-08。**失效条件**：桥连接模型更换（线程池 → asyncio 等）或上游池语义变化后须重标定。
- **去重/关系**：W8 池缺陷修复（`20261008_模块0_桥SSE池缺陷修复.md`）的通道 B 复验手段之一；本条增量 = 头延迟基线数字 + 「对照 + 回落基线」判据组 + 器械假红案例。

### F21-B-74 · 治理对账冷路径拖慢退出（测试时间 vs 退出耗时背离指纹；T-17 最小复现）

- **作用域标签**：`[实现内通用]`（本工程治理栈在位时的测试卫生排查；「合并跑停滞/套件莫名慢」类问题）
- **做法**：遇合并跑停滞或套件异常慢，**先看进程退出耗时**（pytest 摘要的「测试时间」会掩盖 reconcile 线程 join 的分钟级延迟）；用最低成本**对照实验**定因果（patch `_RECONCILE_EXECUTOR.submit` = no-op 的 `noreconcile` 对照）；对「停滞」读窗口内连接建立峰值（**peak=0 = 连接零建立** ⇒ 不是同机竞争，是同进程副作用）。本批机制：T-17 fake `session.next.step.ended` → 桥治理消费 `reconcile_all` → 对本工程真实数据（`events.jsonl` 1.29MB + `.anchors/` 76 文件）冷路径对账（jsonschema/referencing 慢路径，分钟级）→ 测试进程事件循环饥饿 + `server.stop()` 等待半开连接 + 非 daemon 对账线程解释器退出 join。
- **判据**：① **背离指纹**：测试 1.37s / 进程 208.87s（timing）、47.87s / 201.37s（http_bridge）；② 对照：noreconcile 同 19 案 **2.40s 全绿且 R3 peak=32** vs repro **64s 停滞 + 线程转储**；③ 归因边界：发生于任何池槽使用之前（peak=0）⇒ 非被测变更引入（W10-2 diff 仅常量/导入）；④ 最小复现 = `python -m pytest modules/模块0_核适配层/test_u0_timing.py modules/模块0_核适配层/test_u0_connection_pool_limits.py -v`（停滞于 pool-R3）；⑤ 建议修复（未代改）：T-17/桥夹具隔离 `_RECONCILE_EXECUTOR`/`reconcile_all` 或 R3 加超时护栏。
- **证据**：`.trae/documents/20261008_模块0_桥容量参数化增强.md` §4（停滞前缀与 diag 判定）+ §5（经验教训）· `test_reports/f21/r10/w10_2/logs/finish_diag_repro.txt` / `finish_diag_noreconcile.txt` · `test_reports/f21/r10/w10_2/logs/diag_finish_stall_r3_threads.txt` · `test_reports/f21/r10/w10_2/logs/finish_timing.txt` / `finish_http_bridge.txt` · `test_reports/f21/r10/w10_2/scripts/diag_w10_2_stall_r3.py`。**日期**：2026-10-08。**失效条件**：T-17/桥夹具完成 reconcile 隔离后缺陷消失（背离指纹排法保留）；「referencing native access violation」单次不可稳定复现，是否需产品级防御未判定。
- **去重/关系**：与 **F21-B-43**（R8 器械缺陷案例集 M1~M11）精神续——「测试慢 ≠ 被测慢」的新形态（同进程副作用版）；与 W8 §四同签名停滞先例（timing 后 pool 恰在 ~第 72 案停滞）互证。C-2 类器械自检/红先证在测试卫生域的再具体化。

### F21-B-75 · 桥 backlog 饱和的客户端分型判据（三态混叠 → 结构性确定性口径）

- **作用域标签**：`[实现内通用]`（Windows listen backlog 饱和的复现/标定与「连接级即拒」判据设计；一切饱和类压测判据）
- **做法**：Windows backlog 饱和时客户端呈**三态混叠**——RST（立即拒）/ SYN 丢弃（connect 超时）/ 队列排空后 SYN 重试**偷渡**（延迟成功）；首版判据（connect 15s 超时 + 1.2s 占槽窗口）在红轮实测 0 拒连（`{'ok':39,'break':1}`）——溢出 SYN 被丢后，槽位释放后的重试在 15s 窗内偷渡成功 ⇒ **分型不稳定（flaky）**。确定性口径 = **连接超时 1.5s < 占槽窗口 4s**（把「窗口内必败」写进判据结构），失败分型**聚合为「非 ok」**；服务端计数器只作对照（内核拒连服务端不可见——`rejected` 只承载服务端可见拒绝/失败）。
- **判据**：① 结构性条件「connect timeout < hold window」必须显式写入判据（禁只依赖 RST 分型）；② **三源标定互证**——首版 `probe_backlog_saturation.py`（`logs/probe_backlog_saturation.txt`）、clean 复跑（`logs/probe_backlog_saturation_clean.txt`）、确定性口径 3×3 标定（`probe_client_diff.py` → `logs/probe_client_diff_calibration.txt`）：**backlog=5 ⇒ 6~7 ok / 33~34 fail；backlog=128 ⇒ 40/40 ok**；③ 判据可红（RED 轮改前码下 128 档亦 34 fail = 有区分力）；④ 分型聚合口径（非 ok 合计）而非逐态断言。
- **证据**：`test_reports/f21/r10/w10_5/scripts/probe_client_diff.py` + `scripts/probe_backlog_saturation.py` + `logs/probe_backlog_saturation.txt` + `logs/probe_backlog_saturation_clean.txt` + `logs/probe_client_diff_calibration.txt` · 变更档 `.trae/documents/20261008_模块0_桥backlog与独立看护收敛.md` §2 标定段。**日期**：2026-10-08。**失效条件**：桥连接模型更换（线程池 → asyncio 等）或 Windows backlog 语义变化后须重标定；「连接超时 < 占槽窗口」结构式判据保留方法价值。
- **去重/关系**：与 **F21-B-73**（桥 SSE 冷启头延迟）同为「桥饱和/容量观测口径」族——B-73 管无池饱和（订阅吞吐头延迟），本条管 listen backlog 饱和（accept 层拒连）的判据稳定性；不同层，互不替代。

### F21-B-76 · 压测/批量任务的资源护栏（并发 ≤256 / RSS 1GB / avail 6GB / join 超时）

- **作用域标签**：`[实现内通用]`（一切压测/批量/循环/饱和类测试装置；本机资源安全与进程卫生）
- **做法**：压测/批量任务内置**资源护栏硬约束**——① 并发上限：设计 **≤256**（W10-5 实际 ≤40）；② 所有连接**带超时且必关闭**；③ 每步记录本进程 RSS / 系统 avail（`[I7-res]` 行）；④ **单进程 RSS >1GB 或系统 avail <6GB ⇒ 即断言停手上报**（不停手不继续）；⑤ **禁无界循环 / 无界集合**（计数器只增整数、无容器累积——W10-5 `_BridgeServerMetrics` 自查）；⑥ 测试进程 **join 全部设超时**（承 W10-2 停滞教训：reconcile 线程 join 分钟级拖慢进程退出，见 B-74；W10-5 实证 holder.join(30) / th.join(45) / t.join(15) / guard.wait(15)）。
- **判据**：① W10-5 执行**零告警**——RSS 峰值 ≤77.6MB（<1GB 线）、系统 avail 最低 15.03GB（>6GB 线），逐步可复算（`logs/*.txt` 的 `[I7-res]` 行 + `probe_backlog_saturation_clean.txt` pre/post）；② **2026-10-08 17:13:01 非正常关机事件**（Kernel-Power 41 于 17:14:27；无 BugCheck 1001 / 无 minidump / 无 MEMORY.DMP）——**归因未定**，护栏为**预防性硬约束**（不作为归因结论）；③ 「停手上报」必须真实触发（断言式）而非只记日志；④ 阈值可随机器/规模标定，但不得取消停手动作。
- **证据**：`test_reports/f21/r10/w10_5/logs/*.txt`（`[I7-res]` 行；full 例：`red_backlog_run2.txt` / `green_backlog_run2.txt` / `finish_standalone.txt`）· `logs/probe_backlog_saturation_clean.txt`（pre/post rssMB/sysAvailGB）· 变更档 `.trae/documents/20261008_模块0_桥backlog与独立看护收敛.md` §7 资源护栏记录 · 崩溃取证 `test_reports/f21/r10/w10_4/crash_evidence_20261008.md` + `crash_evidence_20261008_raw.json`（Get-WinEvent 41/6008/6005/6013；无 1001/1074；无 minidump）。**日期**：2026-10-08。**失效条件**：机器更换 / 资源治理变化后重标阈值；「停手上报 + join 超时」纪律保留。
- **去重/关系**：与 **F21-B-67**（N 实例预算表）互补——B-67 管「多开多少台/预算」，本条管「单装置自身怎么压才不把机器拖穿」；与 **B-74**（退出 join 拖慢）互补——B-74 管排查指纹，本条的 join 超时为同类问题预防项。

---

## 二、§C 晋升候选评估（本批建议）

- **本批建议新增 §C 候选 = 0 条**。
- **B-65 与既有 §C 候选 B-38 同族**（多实例连锁失效归因 / 策略因 vs 物理因），建议**合并评估**而非重复登记（B-38 已在上批以「k3 疑似」登记待评估）。
- 其余条目（原 9 条 + 新增 B-75 / B-76，共 11 条）均为**实现剖面内操作性/环境事实**（数字、配方、禁忌、指纹、护栏），未过 k3 判定，不列 §C。
- （若 GN-004/主线程认为「默认并行 + 真阻塞收窄」具范式潜力，可另议；本草案不主动升格。）

## 三、入册流程提示（供主线程）

1. **体量评估（rules-8 §5.6⑥）**：族册 2026-10-07 实测 213,661B（已超 ~150KB 软线；上批评估结论 = 不拆分 + 再拆预案）。本批 12 条同域（多开并行 MDLT，与 §B-增补9/10/11 连续）——**入册前须复核按域拆分评估并留痕**（是否触发「再拆预案」由主线程/GN-004 裁量）。
2. **流程**：本候选报告 → GN-004 通道审查 → H4 人类批准 → s0401 写前闸门（追加式）→ 追加至族手册新节 `§B-增补12`（并补族册头 (c) 索引行 + 文末增强入口索引）。
3. **与 AGENTS.md v28 的咬合**：B-65/66/67/69/71 对应 §4.15 规则语义的明细支撑；**W10-4a2 增量后**：B-68（backlog/计数器/独立看护）对应 §4.15 桥容量条款、B-76 对应 §4.15 资源护栏条款、B-69 对应「跨线重载/清场前协同通告 + 清场禁忌」；§4.15 只承载规则语义 + 一跳路由（本草案文件 `agents_v28_draft.md`）。
4. **修订说明（W10-4a2）**：B-68 增量与 B-75/B-76 新增均来自 **W10-5（代码已落 = 实测沉淀）** + 两 episode 共识；若主线程已按 W10-4a 原稿推进任何步骤，以本修订稿为准（原 B-65~B-74 正文未动，回退即原稿）。
