# R2 · 启动「演出 + 真实进度播报」语义与载体调研（只读 recon）

> 角色：f43 只读 recon 叶 R2。**本轮未改任何代码 / 配置 / 进程**；只读源码、状态件、日志、spec。
> 召回：`G0-zero-mask-meta-discipline-ritual` / `X4-kongming-spec-forge` / `popper-sword` 已显式加载。
> 目标：为「启动时一边动画演出、一边念念有词播报**真实**启动阶段（禁止假进度）」提供语义、事件契约、载体取舍与端到端验证设计。
> 结论状态：**未闭合（recon）**；载体与若干口径标为 **待人类裁决**。

---

## 1. blackbox bringup 语义提炼（为什么它让人感觉「后台在干活」）

来源：`cherry-studio-v1.9/src/main/services/blackbox/export.ts`。

| 语义要素 | blackbox 做法 | 可复用点（对 f43） |
|---|---|---|
| **真实阶段** | `BringupEntry{member,state,readyAtMs,sinceStartMs}`，首个「非 UNKNOWN 判定」才记为就绪（`export.ts:59-65, 92-103`） | 每个阶段只在**真实判定**发生时落一条；不预设、不填占位 |
| **时间线 / 真实耗时** | `readyAtMs` + `sinceStartMs`；导出 `bringup.log` 逐项「阶段名 + 态 + 耗时」(`454-474`) | 事件带 `ts` + `elapsed_ms`；UI 只显示真实耗时，不编造 |
| **状态诚实（含失败）** | 「FAILED 也是真实判定，诚实记录」(`59`);未就绪成员显式补 `UNKNOWN / null` 行(`463-470`) | 失败就是 `status=fail`；缺失就是「未发生」，不得补绿 |
| **有界、零副作用观测** | 首就绪表按成员键控 O(5)，帧摘要环 64 FIFO；零定时器/零 fs watcher/零业务写(`74-112`) | 观测层只读、有界；不反向驱动业务 |
| **人读呈现** | README「启动演出（bringup）」逐成员 `状态，就绪耗时 Xms`，未就绪显式 `—（全程未获就绪判定）`(`742-752`) | 播报 = 真实事件的「人类措辞投影」，不是另一套真相 |

**提炼出的 5 条可复用语义**：①只播真实判定；②每阶段带时间与耗时；③未发生=显式缺席（不补绿）；④失败照样入时间线；⑤观演层只消费、不生产真相。
**不照抄**：blackbox 是「链成员」固定 5 段的诊断缓冲；f43 是「启动阶段」更长、更早、含 dev/桥/HSG/渲染层，阶段集合与判定源不同。

---

## 2. 现状：`start_dev.py` 真实可观测的启动阶段

### 2.1 当前状态面（关键缺口）

- 唯一状态件：`test_reports/instances/<tag>/start_dev_state.json`（`ServiceState`，schema `eureka-start-dev-state/v1`）。
- 写入方式：**整份原子覆盖快照**（`start_dev.py:481-485`），只保留 `updatedAt`，**不保留各阶段起始时刻 / 历史**；心跳每 10s 覆盖一次(`STATE_HEARTBEAT_S=10.0`, `176`; `511-521`)。
- 因此：**当前没有「启动时间线」这件事**——只有最后一帧，历史只能在日志里找回（`test_reports/start_dev_<tag>.log`，含 `(+Xs)` 相对耗时，但混入大量 dev 噪声、非机器稳定格式）。
- `phase` 枚举（现状）：`init → preflight → kernel → dev → hsg → ports_ready → done`，另有 `preflight_stop`（测试钩子）与 `runtime_ports`（无 state 时从投影回填）。**`bridge` / `disk` / `provider` / `renderer_interactive` 都不是独立 phase**（见 `4156,4255,4271,4632,4668,4763,506` 与 `_state_from_runtime_ports:3658-3685`）。
- 另：`test_reports/instances/<tag>/events.jsonl` 是桥/U1 治理事件，**不是**启动阶段事件，不可混用。

### 2.2 阶段清单（真实判据来源）

> 「当前 phase」列表示该阶段发生时 state 快照里的 `phase` 值——可见多处真实阶段被压在同一个 phase 下，这是需要新增事件流的核心原因。

| # | 提议 phase_id | 语义 | 真实判据来源（file:line / 字段 / 探针） | 当前 phase | 失败/缺席语义 |
|---|---|---|---|---|---|
| 0 | `boot` | 进程起、解析参数/隔离/日志落点 | `ServiceState.__init__` `465`; `resolve_isolation` `4161` | `init` | 参数非法→`failed` |
| 1 | `config_seed` | 多开/SI 首启播种 llm 配置（基线跳过） | `4283-4307`；成功 `state.configSeed` | `kernel`（提前置位） | fail-open→`warn`，非 fail |
| 2 | `preflight` | provider 预检（默认 fail-closed） | `4156` 置位；`4206-4258`；`state.provider.status` | `preflight` | `provider_absent/invalid`→`failed` `4222` |
| 3 | `disk_gate` | 磁盘水位门 | `evaluate_disk_gate` `820`；`4324-4330` | `preflight` | `disk_full`→`failed` `4329` |
| 4 | `kernel` | prokaryon 自起/复用健康，或旧核 guard 探测 | `4340-4371`；`state.kernel.status=ready` `4362`；`prokaryon_health_ok` `1995`,`4724-4728`；侧车 `test_reports/logs/prokaryon_kernel_<tag>.json` | `kernel` | 默认 fail-loud `4358`；仅 opt-in 无凭据冷启失败→`warn`+继续 `4351` |
| 5 | `bridge` | 独立桥守护 ensure + attach/spawn + `/healthz` 屏障 | `ensure_bridge_standalone` `4415`；`probe_shared_bridge` `4421`; `state.bridge{port,owned,pid,mode}` `4564/4573/4584/4611`；`bridge_health_ok` `1134`,`4655`；sidecar `bridge_instance.json` | **`kernel`/`dev`（无独立 phase）** | 不可用/非健康/口被占→`failed` `4419/4425/4430/4581/4608`；健康屏障失败→ERROR 但可能继续 `4660` |
| 6 | `dev_spawn` | 拉起 Cherry dev（electron-vite direct） | `4632` 置 `phase=dev`；`4639-4646`; `state.dev{pid,owned}` | `dev` | 进程早退→`failed(dev_bringup)` `4685` |
| 7 | `vite` | 渲染层 dev server 端口 LISTENING | `wait_port(...'渲染层 dev server')` `4648` | `dev` | 超时→core ports 不全→`failed` `4755` |
| 8 | `api` | API Server 实际口就绪 | `wait_api_ready` `1055`,`4650`; 实际口 `state.ports.api` `4751` | `dev` | 同上 |
| 9 | `runtime_ports` | electron 写投影 + prokaryon 核口回填 | `refresh_runtime_ports_kernel` `4675`；`runtime_ports_<tag>.json` | `dev`/`hsg` | WARN 不阻断 |
| 10 | `hsg` | HSG 星轨 attach/启动 | `4668-4670`；`finalize_hsg` `4748`；`state.hsg.status`；`instances/hsg_<port>.json` | `hsg` | fail/disabled→**degraded**（不写 dev failed）`4757-4762` |
| 11 | `ports_ready` | 三端口全链路就绪（vite+api+bridge） | `4742-4743`; `4763` 置 `status=ready|degraded, phase=ports_ready` | `ports_ready` | 不全→`failed` `4755` |
| 12 | `renderer_interactive` | 首屏 `module-top` 出现（人类可交互） | `4768-4772`；`module_top.wait(180)` | **仍 `ports_ready`（晚于 ready）** | 超时→ERROR，但**状态已是 ready**（假就绪风险点） |
| — | `done/stopped/failed` | 终态 | `finish` `503-509`；父结果 `start_dev_parent_result.json` schema `eureka-start-dev-parent-result/v1` `168,235` | `done` | 终态 |

**关键事实（供设计决策）**

1. **「ready」早于「人类可交互」**：`4763` 先写 `status=ready/phase=ports_ready`，`4768-4771` 才等 `module-top`。若演出以 `ports_ready` 为「关闭信号」，会在渲染层真正可点前关闭。→ 建议终端关闭信号用 `renderer_interactive`。
2. **bridge 没有独立 phase**：桥逻辑（`4402-4665`）跨在 `kernel→dev` 之间，UI 若只读 `state.phase` 会把「等桥」误报成「等核/等 dev」。
3. **detached 父就绪口径**已存在且诚实：`child alive + status∈{ready,degraded} + core_healthy + state.pid==child_pid + vite/api owner∈child 树`（`STARTUP.md:123-128`）——可作为 `ready` 事件的第二证据源之一。
4. **degraded 是真实存在的中间态**（HSG 失败 / provider opt-in），演出必须能表达「绿中带黄」，不能压成纯绿或纯红。

---

## 3. `bringup` 事件契约草案（orchestrator 侧，单一真相源）

### 3.1 定位

- **生产者 = 启动编排器**：dev 下 = `start_dev.py`；打包 exe 下 = 打包 launcher/编排器（同一语义，不另造第二套）。
- **载体 = append-only 事件流**：`<instance_dir>/bringup_events.jsonl`（run-scoped，一次启动一组；建议同目录保留 `run_id`）。
- **规则：UI 只读、绝不写、绝不自编阶段。** 演出动画是「事件的视觉包装」，阶段名/状态/耗时/成败**全部来自事件**；无事件时只能显示「等待/无进展」，不得前进假进度条。

### 3.2 最小字段（任务要求） + 建议增补

| 字段 | 必需 | 说明 |
|---|---|---|
| `phase_id` | ✅ | 稳定枚举（见 §2.2） |
| `ts` | ✅ | 事件发生时刻，ISO8601 带毫秒 + 时区 |
| `status` | ✅ | `started` / `ok` / `fail` / `skip` 四值（冻结，不扩第五值） |
| `detail` | ✅ | 人类可读真实细节（端口/pid/owned/reused/mode/原因），供「念念有词」播报 |
| `evidence_ref` | ✅ | 真实来源锚：状态字段路径 / 文件路径 / HTTP 探针描述（一项或多项） |
| `seq` | 建议 | run 内单调递增整数；缺口=UNDECIDABLE（UI 显示「事件缺口」，不猜） |
| `run_id` | 建议 | `<tag>@<startedAt>`；UI 拒收异 run 事件 |
| `schema` | 建议 | `eureka-bringup-event/v1` |
| `elapsed_ms` | 建议 | 相对启动的耗时（真实，来自编排器时钟） |
| `error_code` | 建议 | 失败结构化码（`provider_absent`/`dev_bringup`/`bridge_unhealthy`…） |
| `degraded` | 建议 | bool；`status=ok` 但链路降级（HSG 失败/opt-in）时 = true |
| `terminal` | 建议 | bool；标记 run 终态事件（ready/degraded/fail/stopped） |

### 3.3 示例（dev，成功）

```json
{"schema":"eureka-bringup-event/v1","run_id":"dev-11@2026-11-26T13:28:25+08:00","seq":5,"phase_id":"bridge","ts":"2026-11-26T13:28:44.812+08:00","elapsed_ms":19400,"status":"ok","detail":"attach 共享桥 port=8770 pid=22052 mode=shared-standalone-attach","evidence_ref":"state.bridge.port=8770; GET http://127.0.0.1:8770/healthz -> 200","error_code":null,"degraded":false,"terminal":false}
```

失败示例：

```json
{"schema":"eureka-bringup-event/v1","run_id":"dev-121@2026-12-01T16:14:34+08:00","seq":8,"phase_id":"dev_spawn","ts":"2026-12-01T16:15:05+08:00","status":"fail","detail":"dev 进程启动期退出 exit=1","evidence_ref":"state.error=dev_bringup: dev exited during startup (exit=1); start_dev_dev-121.log 尾窗","error_code":"dev_bringup","terminal":true}
```

### 3.4 如何成为单一真相源（硬规则）

1. **唯一写者**：仅编排器写 `bringup_events.jsonl`；观演载体（A/B/C）**只读**。
2. **事件驱动渲染**：每个可见阶段行 ⇔ 一条事件；UI 不得插入未收到的阶段行，不得改写状态。
3. **进度百分比（若需要）**：= 已完成事件数 / 声明阶段清单数（清单本身随 `run` 元事件下发），**不得**用定时器自行推进。
4. **缺口 / 乱序**：按 `seq` 排序、去重；`seq` 缺口 → 显示「事件缺口（不可判定）」，不得补绿。
5. **终态关闭**：仅当收到 `terminal && status=ok && phase_id=renderer_interactive`（或显式 `ready`）才允许自动关闭；`fail`/`degraded` 不自动以绿色收场。
6. **失败可见**：`status=fail` 必须携带 `error_code + detail + evidence_ref` 并在 UI 常驻（建议失败不自动关闭，或关闭前必须显示失败摘要；见未决点）。

### 3.5 传输（载体无关）

- **持久真相**：JSONL 文件（dev 写 `test_reports/instances/<tag>/`；打包写 userData/实例目录）。
- **低延迟（可选）**：编排器在 localhost 开一个只读 SSE/HTTP（`GET /bringup/events`）供实时观演；文件仍是可复算真相。
- **Cherry 内嵌（若选 C）**：主进程 `fs.watch` → IPC → 渲染层；**不得**由渲染层自行计时生成阶段。

---

## 4. 演出载体选项与取舍

| 维度 | A 独立轻量窗口（Python/Tk 或等效） | B bat / 控制台 ANSI | C 集成 Cherry-Electron 启动屏 |
|---|---|---|---|
| 覆盖完整时间线 | ✅ 可在 kernel/bridge/dev **之前**出现 | ✅ 由编排器直接输出，天然最早 | ❌ Cherry 尚未起来，最早阶段只能空白或造假；只能覆盖 dev 之后 |
| dev bat 可用 | ✅ 由 bat 拉起 | ✅ 原生 | ⚠️ 需 dev 起来后才有 |
| 未来打包 exe | ⚠️ 需随包 Python/冻结（PyInstaller 等）或改用等效宿主 | ❌ exe 默认无控制台；弹控制台=可见黑框回归 | ✅ 天然随 Electron |
| 观感 / 动画 | ⚠️ Tk 观感偏旧、DPI/CJK 需调；可做但成本高 | ⚠️ 纯文本；Windows Terminal 尚可，legacy conhost/重定向易崩 | ✅ 最佳（web 动画、GSAP、字体/布局可控） |
| 实现风险 | 中（新进程/打包/窗口生命周期/无窗旗标） | 低（无新依赖）但**与既有「消黑框」成果冲突**（start_dev 已用无窗旗标；f42 用 xterm 子窗口替代外置终端，见 `20261201_模块0_f42TUI…`） | 中高（需在 Cherry 主/渲染层加启动屏；触及 S5 受控写面清单；且覆盖不到早期阶段） |
| 跨平台 | ✅ 大体可（Tk 随 Python） | ⚠️ ANSI 支持依终端而异 | ✅ Electron 跨平台 |
| 无窗 / 资源护栏 | 窗口是产品可见物（非测试装置）；需明确「可见窗」与 AGENTS §4.15 测试装置禁可见窗不冲突；Tk 进程 ~几十 MB | 会新开控制台窗，**人类观感红线**（历史 R9-5 黑框事故） | 额外窗口 ~100MB 级；启动早期资源紧张 |
| 自动关闭 | ✅ 可控（收到终态事件后销毁窗口） | ⚠️ 控制台关闭语义差、易留窗/闪退 | ✅ 可控 |
| 与 f42 TUI 关系 | 独立 | 独立 | 可复用 f42 的「子 BrowserWindow + xterm/PTY」先例做宿主 |

**推荐候选（待人类裁决）**：**A 为主**（唯一能覆盖「kernel/bridge 之前」的早期真实阶段，且 dev/exe 同一套观演逻辑）；**C 作为后续「Cherry 内嵌观演面」复用同一事件流**（Cherry 起来后接管显示，早期由 A 承载）；**B 仅作无依赖兜底/调试**（不作产品主形态，避免黑框回归）。
> 若人类更看重「不新增运行时/打包复杂度」，可改推 **B 为 dev + C 为 exe** 的组合，但会牺牲早期阶段观演完整性——**最终选择 = 待人类裁决**（架构分叉，按 AGENTS §4.11 呈裁）。

---

## 5. 端到端验证设计（popper-sword 式：观测层 + 判定层）

### 5.1 断言（待证命题）

- **C1**：UI 显示的每个阶段 == 编排器真实事件（顺序、状态、耗时一致）。
- **C2**：就绪后自动关闭（且只在真实可交互就绪后关闭）。
- **C3**：失败可见且不假绿；degraded 不被显示成纯绿。

### 5.2 观测面与参照通道（先建观测，再判定）

| 通道 | 内容 | 用途 |
|---|---|---|
| **O1 生产真相** | `bringup_events.jsonl`（含 `seq`） | 声称的启动时间线 |
| **O2 状态/侧车** | `start_dev_state.json`、`bridge_instance.json`、`prokaryon_kernel_<tag>.json`、`runtime_ports_<tag>.json`、`start_dev_parent_result.json` | 独立于事件流的第二真相 |
| **O3 真实探针** | TCP LISTENING owner（vite/api/bridge/kernel）、`GET /healthz`、vite HTTP、`module-top` DOM(CDP) | 第三真相（物理事实） |
| **O4 UI 观测** | A：窗口文本快照 / 可访问性；C：CDP DOM（`[data-bringup-phase]` 锚点） | 观演实际显示 |
| **参照基线** | §2.2 阶段清单 + `STARTUP.md:123-128` 就绪口径 | 「应该有哪些阶段」的标尺 |

**三路对账**：`O4(UI) == O1(事件) == O2/O3(独立事实)`；任一路不符即缺陷（差=信号）。

### 5.3 逐环判据（P0–P3 映射）

- **J1 事件完整性**：`seq` 单调无缺口；每个 `started` 有对应 `ok/fail/skip`；`run_id` 一致；终态唯一。
- **J2 UI⇔事件**：UI 阶段行集合与事件集合**双向相等**（无多余行、无缺行）；顺序==`seq`；状态/耗时逐项相等。
- **J3 事件⇔真实**：每个 `status=ok` 均有 O3 探针成立（端口 owner/HTTP/DB）；`ok` 但探针不成立 = **假绿 FAIL**。
- **J4 自动关闭**：收到 `renderer_interactive ok` 后窗口在 grace（如 800ms）内消失；关闭后无新事件；**关闭前不得是 fail/degraded**。
- **J5 失败可见**：注入失败 → 出现 `status=fail` 且 UI 红显 `error_code+detail`；无 `ready` 绿；不以绿色收场。
- **J6 degraded 诚实**：HSG fail/disabled 或 provider opt-in → `degraded=true` 黄色可见；不显示为纯 ok。
- **J7 无假进度**：任一时刻 UI 显示的「当前阶段」必须是已收到事件的阶段；禁止定时器驱动前进。

### 5.4 器械自检（结论前必交）

1. **timeOrigin / 渲染纪元**：C 侧读 `performance.timeOrigin`（或注入 `render_epoch`）并对比前后 reload 变化，证明观演确实加载；A 侧记录窗口创建/首帧时间戳。
2. **锚点命中**：DOM/文本中 `[data-bringup-phase]`（或窗口标题/控件）命中数 > 0，且至少命中当前阶段名。
3. **核侧可检索**：就绪后经桥/核做一次无害读（prokaryon：`GET /healthz` 200 + 一次 session/健康读；旧核：`GET /api/health` + sqlite 可查），证明「功能可交互就绪」非仅端口 LISTENING。
4. **生产者一致**：`state.pid/child_pid`、端口 owner、`run_id` 三者一致；证据文件 mtime 落在本轮 run 窗口内。
5. 任一自检不成立 → `UNDECIDABLE`，不得算 PASS。

### 5.5 红先证（两跑制，证明判据能红）

- **红**：向观演喂一条**伪造事件**（UI 多显示一个未被编排器发出的阶段 / 提前显示 ok）→ **J2 必须 FAIL**；或把 `ok` 事件对应探针指向死端口 → **J3 必须 FAIL**。
- **绿**：移除伪造、真实运行 → 全判据 PASS。
- 两跑并排留档；若伪造也 PASS，判据恒真、作废重做。

### 5.6 故障注入矩阵（结构性触发，非碰概率）

| 用例 | 注入方式（已有钩子） | 期望 |
|---|---|---|
| provider 缺失 | 指向坏的 provider 配置 / 空 key（`EUREKA_PROVIDER_CONFIG_PATH`） | `preflight fail(provider_absent)`；UI 红；无 ready |
| dev 早退 | `EUREKA_START_DEV_TEST_FAIL_DEV=1`（`4634-4636`） | `dev_spawn fail(dev_bringup)`；UI 红 |
| 桥不健康 | 抢占桥口放非健康监听 | `bridge fail`；UI 红；不 attach |
| 磁盘门 | 触发 `evaluate_disk_gate` 失败路径（只读构造） | `disk_gate fail`；不 spawn |
| HSG 降级 | `EUREKA_HSG_DISABLE=1` / 令 HSG 失败 | `hsg skip/ok+degraded`；UI 黄；ready 标 degraded，非纯绿 |
| 渲染层不就绪 | 阻断 module-top（受控） | `renderer_interactive` 超时 → 不得自动关闭为绿 |

### 5.7 时间墙与卫生

- 单案 ≤120s、整轮 ≤300s、单步 ≤30s；代码级 watchdog + 可中断等待 + finally 清理（承 `rules-MDLT` / AGENTS §4.16）。
- 一切探针进程无窗旗标（py `creationflags=0x08000000` / node `windowsHide`）；按自身 PID/端口精确清理，不动共享核/桥/他人实例。
- 正式执行须经 `test_reports/_harness/test_entry_adapter.py`；直跑探针不构成证据。

---

## 6. 未决点（需人类裁决 / 后续实现）

1. **载体最终选择**（A/B/C/混合）——架构分叉，**待人类裁决**；尤其「A 新增运行时/打包成本」vs「C 覆盖不到早期阶段」。
2. **「就绪」定义**：自动关闭信号用 `ports_ready` 还是 `renderer_interactive`（建议后者；现状 `4763` 早于 `4768`）。
3. **事件落点**：dev 写 `test_reports/instances/<tag>/`，打包写 userData/实例目录——打包布局需定。
4. **失败/降级收场策略**：`fail` 是否自动关闭、`degraded` 是否允许自动关闭（建议：fail 不自动关闭或必须显示失败摘要；degraded 黄色可关闭并留痕）。
5. **是否给 `start_dev_state.json` 增补独立 phase（bridge/disk/provider/renderer）**，还是**只新增事件流、state 保持兼容**（建议后者：state 是快照兼容面，事件流是新真相）。
6. **打包 exe 的编排顺序**：若要先出演出窗，需 launcher 先于 Cherry；是否调整启动拓扑（奠基性，§4.11）。
7. **是否复用 f42 子 BrowserWindow + xterm 先例作 C 宿主**，还是新窗口；若动 cherry，需逐文件列名（§4.2.1 S5 受控写面）。
8. **新模块归属**：演出载体落 `模块0` / 新模块 / `.eureka` 子路径；涉 §4.1 资产边界与 s0401 判定。
9. **事件缺口/stall 语义**：缺 `seq` 或超 stall 窗口时 UI 显示「不可判定」的具体交互。
10. **CJK / DPI / legacy conhost** 在 A/B 下的实测口径（需机器活测，非本 recon 结论）。

---

## 7. 只读声明

本轮仅读取：`cherry-studio-v1.9/src/main/services/blackbox/export.ts`、`start_dev.py`、`STARTUP.md`、`test_reports/instances/*`（state/日志样例）、`test_reports/lib/runtime_ports.py`、`.eureka/specs/f42-tui-surface/*`、`.trae/specs/f42-tui-terminal-window/*`、`sandbox/demo{1,2,3}_*.ps1`、`current-note.md`（只读）。
**未修改任何代码/配置，未启停任何进程。** 唯一写入 = 本报告。
