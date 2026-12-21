# f43 · U0 独立启动窗口（bringup UI）设计与接口草案

> 角色：f43 设计叶 U0（只出设计与接口草案）。
> 召回：`G0-zero-mask-meta-discipline-ritual` / `X4-kongming-spec-forge` / `popper-sword` 已显式加载。
> 人类裁决：**V1 = A（独立轻量启动窗口）**；从双击开始显示动画 + 真实阶段播报，覆盖核/桥启动前阶段；就绪后自动关闭露出 Cherry；dev bat 与未来 exe 共用同一 bringup 事件流。
> 状态：**设计草案 / 未闭合**。本轮**不写生产代码**，**不改** `start_dev.py` / bat / cherry / `public/`；仅写本文件。
> 依据：`test_reports/f43/recon/R2_bringup_ui.md`（13 阶段、语义、E2E）、`start_dev.py` 阶段缝合点、`start_dev_state.json` 样例、blackbox `BringupRecorder`（语义参照，不复刻）。

---

## 0. 结论摘要

| 项 | 结论 |
|---|---|
| **推荐载体** | **Python 标准库 Tkinter + Canvas**（零外部依赖、Windows 优先、可 PyInstaller 冻结、无控制台黑框）；渲染层做接口隔离，未来可换 Win32/GDI+ 或 WebView2 |
| **事件契约** | `eureka-bringup-event/v0.1`，append-only JSONL；UI **只读**、绝不写、绝不自编阶段；`seq` 缺口语义 = UI `UNDECIDABLE`（非产品红/绿） |
| **代码落点** | `modules/模块0_核适配层/bringup_events.py`（生产侧发射器，纯标准库、fail-open）+ `modules/模块0_核适配层/startup_ui/`（消费侧窗口/状态机） |
| **就绪/自动关闭** | 只在收到 `run terminal status=ok` 后关闭，而该事件**必须晚于** `renderer_interactive` 的 `ok`；`ports_ready` **不是**关闭信号 |
| **失败** | 窗口**不自动关**，红显 `error_code + detail + 可行动提示 + 日志路径`；用户手动关闭 |
| **降级** | `degraded=true` 黄色可见；run ok + degraded 可在黄色停留（默认 3s）后自动关闭并留 UI 日志 |
| **最大风险** | `renderer_interactive` 当前只 WARN 不改变状态（`start_dev.py:4768-4772`），把它升为「就绪必要条件」会改变产品语义；需在实现阶段显式确认。 |
| **报告路径** | `D:\eureka_agent\test_reports\f43\design\U0_bringup_ui_design.md` |

---

## 1. 设计目标与非目标

### 1.1 目标

1. **观演层与真相层分离**：启动编排器产出真实事件；窗口只把事件投影成动画与台词。UI 不因动画需要而制造阶段、百分比、耗时或成败。
2. **覆盖完整时间线**：从进程起（boot / preflight / disk / kernel / bridge）到 dev / vite / api / HSG / ports / renderer，全部真实阶段可见。
3. **就绪语义诚实**：以「渲染层可交互」为关闭条件，不以端口 LISTENING 为人类可交互。
4. **失败可见可行动**：失败常驻、给出原因与下一步，不假绿、不静默消失。
5. **dev / exe 同源**：dev bat 与未来打包 launcher 共用同一事件契约与同一 UI；差异只在「谁拉起 UI、事件目录在哪」。
6. **资源与纪律**：零外部依赖、低 RSS、无控制台黑框；测试可 headless replay；遵守 ≤120s/300s 时间墙与 §4.15 无窗旗标。

### 1.2 非目标

- 不在本叶实现生产集成、不写 `start_dev.py` 的 emitter 调用、不改 bat、不碰 cherry 渲染层。
- 不复刻 blackbox 的「固定 5 链成员」模型；f43 是更长的启动阶段集合。
- 不把 Cherry 内嵌启动屏（C）作为 V1 主形态；C 可在后续消费同一事件流。
- 不把控制台/ANSI（B）作为产品主形态（黑框回归红线）。

---

## 2. bringup 事件契约 v0.1（单一真相源）

### 2.1 定位与硬规则

- **生产者（唯一写者）**：dev 下 = `start_dev.py`（经 `bringup_events.py` 发射器）；打包下 = 打包 launcher/编排器。**同一语义，不另造第二套。**
- **载体**：append-only JSONL；一次启动一个 run；每行一个完整 JSON 对象。
- **消费者**：独立启动窗口（本设计）、后续 Cherry 内嵌观演面、诊断导出、端到端校验器。**全部只读。**
- **硬规则（不可协商）**：
  1. UI **不得写入**事件文件、不得改写状态、不得移动/删除事件。
  2. **没有事件就没有阶段行**（唯一例外：`run started` 下发的 `phase_order` 清单可显示为「待启动」占位，不构成进度）。
  3. **进度 = 已终态阶段数 / `phase_order` 长度**；禁止定时器推进，禁止插值提前到达。
  4. 未知 `phase_id`、非法枚举、乱序、`seq` 缺口、`run_id` 不一致 → UI 显示「不可判定（事件异常）」，**不得猜、不得补绿**。
  5. `status` 枚举冻结为四值 `started / ok / fail / skip`，**不扩第五值**；`BLOCKED / UNDECIDABLE` 是测试/UI 判定值，**不得写进事件 status**。
  6. `detail` 不得含 API key / token / 凭据；`evidence_ref` 只放可公开的字段路径、文件路径、探针描述。

### 2.2 传输与文件布局（run-scoped）

推荐**指针 + run 文件**，避免「固定文件被多轮启动覆盖」的竞态：

```
<instance_dir>/bringup/
├─ current.json                     # 原子写；指向当前 run 的 events 文件
├─ <run_id>.jsonl                   # 本 run 事件（append-only）
├─ archive/                         # 旧 run（可选，保留最近 N 个）
└─ ui/                              # UI 自己的诊断（非真相）
   ├─ ui.log
   └─ observation.json              # UI 观测快照（供机测对账，见 §6）
```

- **dev 默认**：`<ROOT>/test_reports/instances/<tag>/bringup/`。
- **exe 默认**：`<userData>/bringup/<tag>/`（或 launcher 实例目录）。
- **env 覆盖**：`EUREKA_BRINGUP_DIR`（目录）、`EUREKA_BRINGUP_EVENTS`（直接指定 events 文件，兼容测试）。
- **`current.json`（`eureka-bringup-run/v0.1`）示例**：

```json
{
  "schema": "eureka-bringup-run/v0.1",
  "run_id": "dev-11@20261202T144501+0800-15876",
  "tag": "dev-11",
  "events": "D:/eureka_agent/test_reports/instances/dev-11/bringup/dev-11@20261202T144501+0800-15876.jsonl",
  "producer_pid": 15876,
  "created_at": "2026-12-02T14:45:01.234+08:00"
}
```

- **run 开始流程**：建目录 → 旧 `current.json` 对应文件移入 `archive/` → 原子写新 `current.json` → 创建新 `.jsonl` → 写 `run started`（`seq=1`）。
- **UI 启动流程**：轮询 `current.json` → 若缺席显示「等待启动器」→ 出现后跟随其 `events`；`run_id` 变化即重置为新 run（见 §5.6）。
- **为什么不是单一固定文件**：固定文件名需要「truncate + 归档」且难以判定读到的是哪一轮；指针文件把「当前真相」与「历史 run」显式分开，重复启动/重启不产生歧义。

### 2.3 字段表

| 字段 | 类型 | 必需 | 约束 / 说明 |
|---|---|---|---|
| `schema` | string | ✅ | 固定 `eureka-bringup-event/v0.1` |
| `run_id` | string | ✅ | 形如 `<tag>@<YYYYMMDDTHHMMSS±HHMM>-<pid>`；整 run 不变；文件名安全（无 `:` `#`） |
| `seq` | integer | ✅ | 从 **1** 起、严格单调 +1；**排序与缺口语义唯一依据**（时间戳可跳变） |
| `ts` | string | ✅ | ISO8601 带毫秒 + 时区，如 `2026-12-02T14:45:01.234+08:00`；人类可读，不用于排序 |
| `elapsed_ms` | integer | ✅ | 相对 run 起的**单调时钟**毫秒（生产者 `time.monotonic()` 差值），≥0；耗时唯一来源 |
| `phase_id` | string | ✅ | 见 §2.4 枚举；`run` 为 run 级元事件保留 id |
| `status` | string | ✅ | 冻结四值：`started` / `ok` / `fail` / `skip` |
| `detail` | string | ✅ | 人类可读真实细节（端口/pid/owned/reused/mode/原因）；空字符串不允许；禁凭据 |
| `evidence_ref` | array[string] | ✅ | ≥1 条；字段路径 / 文件路径 / HTTP/TCP 探针描述；供独立复核 |
| `error_code` | string \| null | 条件 | `status=fail` 时必填非空；`skip` / `ok+degraded` 可用作原因码；其余为 `null` |
| `fatal` | boolean | 否 | 仅 `status=fail` 有意义；缺省 `true`；`false` = 非致命降级（run 仍可能 ok/degraded） |
| `degraded` | boolean | 否 | 缺省 `false`；`true` = 链路降级（HSG 失败、provider opt-in、磁盘 WARN、seed 跳过等） |
| `degraded_reasons` | array[string] | 否 | 降级码列表（`error_code` 风格），仅在 `degraded=true` 时有意义 |
| `terminal` | boolean | ✅ | 仅 `phase_id=run` 的收口事件为 `true`；其余为 `false` |
| `attempt` | integer | 否 | 缺省 `1`；重试阶段（HSG/bridge 重试）递增；同一 phase 以最高 `attempt` + 最高 `seq` 的终态为准 |
| `run` | object | 条件 | `phase_id=run` 时必需；字段见下 |

`run` 对象（仅 `phase_id=run`）：

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `tag` | string | ✅ | 实例 tag |
| `offset` | integer | ✅ | 端口谱 offset |
| `producer_kind` | string | ✅ | `start_dev` \| `launcher` |
| `producer_pid` | integer | ✅ | 事件写入进程 pid（UI 用它判活） |
| `isolation` | string | 否 | `shared` \| `full` |
| `kernel_backend` | string | 否 | `prokaryon` \| `opencode` |
| `phase_order` | array[phase_id] | run started ✅ | 本次 run 声明的阶段顺序（进度分母），必须与 §2.7 一致；未来扩展时 UI 自适应 |

### 2.4 枚举

**`phase_id`（13 个真实阶段 + run 元事件）**：

`run`、`boot`、`config_seed`、`preflight`、`disk_gate`、`kernel`、`bridge`、`dev_spawn`、`vite`、`api`、`runtime_ports`、`hsg`、`ports_ready`、`renderer_interactive`。

**`status`**：`started` / `ok` / `fail` / `skip`（冻结四值）。

**`error_code`（建议集，开放字符串；未知码 UI 原样显示 + 通用提示）**：

`provider_absent`、`provider_invalid`、`provider_absent_by_opt_in`、`disk_full`、`disk_warn`、`disk_unknown`、`kernel_unavailable`、`kernel_contract_missing`、`bridge_unavailable`、`bridge_unhealthy`、`dev_bringup`、`dev_exit_nonzero`、`vite_timeout`、`api_timeout`、`ports_not_ready`、`runtime_ports_write_failed`、`hsg_unavailable`、`hsg_disabled`、`renderer_interactive_timeout`、`config_seed_skipped`、`internal_error`。

### 2.5 事件示例

**run started（seq=1）**：

```json
{"schema":"eureka-bringup-event/v0.1","run_id":"dev-11@20261202T144501+0800-15876","seq":1,"ts":"2026-12-02T14:45:01.234+08:00","elapsed_ms":0,"phase_id":"run","status":"started","detail":"tag=dev-11 offset=11 isolation=shared kernel=prokaryon","evidence_ref":["state.pid=15876","state.startedAt=2026-12-02T14:45:01+08:00"],"error_code":null,"degraded":false,"terminal":false,"run":{"tag":"dev-11","offset":11,"producer_kind":"start_dev","producer_pid":15876,"isolation":"shared","kernel_backend":"prokaryon","phase_order":["boot","config_seed","preflight","disk_gate","kernel","bridge","dev_spawn","vite","api","runtime_ports","hsg","ports_ready","renderer_interactive"]}}
```

**phase started（等待中，给 UI「进行中」）**：

```json
{"schema":"eureka-bringup-event/v0.1","run_id":"dev-11@20261202T144501+0800-15876","seq":12,"ts":"2026-12-02T14:45:22.117+08:00","elapsed_ms":20883,"phase_id":"bridge","status":"started","detail":"ensure 独立桥守护 + attach/spawn","evidence_ref":["state.bridge={}","pending GET /healthz"],"error_code":null,"degraded":false,"terminal":false,"attempt":1}
```

**phase ok（真实细节供「念念有词」）**：

```json
{"schema":"eureka-bringup-event/v0.1","run_id":"dev-11@20261202T144501+0800-15876","seq":13,"ts":"2026-12-02T14:45:23.812+08:00","elapsed_ms":22578,"phase_id":"bridge","status":"ok","detail":"attach 共享桥 port=8770 pid=22052 mode=shared-standalone-attach","evidence_ref":["state.bridge.port=8770","state.bridge.mode=shared-standalone-attach","GET http://127.0.0.1:8770/healthz -> 200"],"error_code":null,"degraded":false,"terminal":false,"attempt":1}
```

**phase fail（致命）**：

```json
{"schema":"eureka-bringup-event/v0.1","run_id":"dev-121@20261201T161434+0800-4404","seq":18,"ts":"2026-12-01T16:15:05.220+08:00","elapsed_ms":31220,"phase_id":"dev_spawn","status":"fail","detail":"dev 进程启动期退出 exit=1","evidence_ref":["state.error=dev_bringup: dev exited during startup (exit=1)","state.dev.pid=28516","file:test_reports/instances/dev-121/detached_child.err.log"],"error_code":"dev_bringup","fatal":true,"degraded":false,"terminal":false,"attempt":1}
```

**phase skip（显式禁用，非失败）**：

```json
{"schema":"eureka-bringup-event/v0.1","run_id":"dev-11@20261202T144501+0800-15876","seq":20,"ts":"2026-12-02T14:45:31.007+08:00","elapsed_ms":29773,"phase_id":"hsg","status":"skip","detail":"EUREKA_HSG_DISABLE=1，显式跳过星轨（dev 不受影响）","evidence_ref":["env:EUREKA_HSG_DISABLE=1","state.hsg.status=disabled"],"error_code":"hsg_disabled","degraded":true,"degraded_reasons":["hsg_disabled"],"terminal":false,"attempt":1}
```

**phase ok + degraded（非致命，绿中带黄）**：

```json
{"schema":"eureka-bringup-event/v0.1","run_id":"dev-11@20261202T144501+0800-15876","seq":19,"ts":"2026-12-02T14:45:30.501+08:00","elapsed_ms":29267,"phase_id":"kernel","status":"ok","detail":"prokaryon 核已就绪 port=23336 pid=25976 owned=false reused=true（provider=absent_by_opt_in）","evidence_ref":["state.kernel.status=ready","GET http://127.0.0.1:23336/healthz -> 200","state.provider.status=absent_by_opt_in"],"error_code":null,"degraded":true,"degraded_reasons":["provider_absent_by_opt_in"],"terminal":false,"attempt":1}
```

**run terminal fail（收口；UI 常驻）**：

```json
{"schema":"eureka-bringup-event/v0.1","run_id":"dev-121@20261201T161434+0800-4404","seq":22,"ts":"2026-12-01T16:15:05.340+08:00","elapsed_ms":31340,"phase_id":"run","status":"fail","detail":"启动失败：dev_bringup（dev 进程启动期退出 exit=1）","evidence_ref":["file:test_reports/instances/dev-121/start_dev_state.json","file:test_reports/instances/dev-121/start_dev_parent_result.json"],"error_code":"dev_bringup","degraded":false,"terminal":true,"run":{"tag":"dev-121","offset":121,"producer_kind":"start_dev","producer_pid":4404}}
```

**run terminal ok（唯一自动关闭触发）**：

```json
{"schema":"eureka-bringup-event/v0.1","run_id":"dev-11@20261202T144501+0800-15876","seq":30,"ts":"2026-12-02T14:45:47.900+08:00","elapsed_ms":46666,"phase_id":"run","status":"ok","detail":"启动完成：渲染层可交互（module-top 已出现）","evidence_ref":["state.status=ready","state.phase=ports_ready","probe:cdp:module-top present","file:test_reports/instances/dev-11/start_dev_parent_result.json"],"error_code":null,"degraded":false,"terminal":true,"run":{"tag":"dev-11","offset":11,"producer_kind":"start_dev","producer_pid":15876}}
```

### 2.6 `seq` / `run_id` / `elapsed_ms` 语义

- **排序**：只认 `seq`。即使 `ts` 回拨（NTP/时区跳变）也不改变顺序；UI 不以 `ts` 重排。
- **缺口**：`seq` 不连续 = 事件丢失/截断；UI 状态立即转 `UNDECIDABLE`，显示「事件缺口（seq N→M）」，冻结进度，**不自动关闭**；不补行、不猜状态。
- **重复**：同 `seq` 重复 = 写入异常；保留首条，标记异常并 `UNDECIDABLE`。
- **异 run**：`run_id` 与当前 run 不一致 = 旧文件/串写；丢弃该行并标记异常。若 `current.json` 指向新 run，则按「新 run」重置（§5.6）。
- **耗时**：`elapsed_ms` 来自生产者单调时钟；UI 不自行计算阶段起点（避免 UI 时钟漂移）。阶段耗时 = 终态 `elapsed_ms` − started `elapsed_ms`。
- **界面时钟**：两次事件之间 UI 可每秒本地推进「已用 Xs」仅作时钟显示；它**不是进度**，不得改变进度条/阶段状态。

### 2.7 事件与 13 阶段的映射表

> 「现状 phase」= 该阶段发生时 `start_dev_state.json` 的 `phase` 值——可见多处真实阶段被压在同一个 phase 下，这正是新增事件流的核心原因。

| # | `phase_id` | UI 标签 | 现状 phase | started 缝合点（现状行） | 终态判据 / 证据 | fail / skip / degraded 码 |
|---|---|---|---|---|---|---|
| — | `run` | 启动会话 | — | `_startup_and_wait` 入口（`4156` 前） | 首个事件；`phase_order` 声明 | 早退如隔离参数非法 → `run fail` |
| 0 | `boot` | 唤醒启动器 | `init` | `ServiceState.__init__`（`465`）/ `_startup_and_wait`（`4156`） | `state.pid`、`state.startedAt`、隔离/日志落点 | 参数非法 → fail |
| 1 | `config_seed` | 播种配置 | `kernel`（提前置位） | seed 前（`4283-4307`） | seed 文件存在 / `state.configSeed` | 无需 seed → `skip`；播种失败 fail-open → `skip`+`degraded`（`config_seed_skipped`） |
| 2 | `preflight` | 预检模型凭据 | `preflight`（`4156`） | provider 预检前（`4206-4258`） | `state.provider.status` / 凭据存在（不打印） | `provider_absent` / `provider_invalid` → fail；`absent_by_opt_in` → ok+degraded |
| 3 | `disk_gate` | 检查磁盘余量 | `preflight` | `evaluate_disk_gate` 前（`4324-4330`） | `free_mb` / `warn_mb` / `hard_mb` | `refuse` → `disk_full` fail；`warn` → ok+degraded；`unknown` → ok+degraded（`disk_unknown`） |
| 4 | `kernel` | 唤醒/复用内核 | `kernel` | `ensure_prokaryon_kernel` 前（`4340`）或旧核 guard 前（`4388`） | `state.kernel.status=ready` + `GET /healthz 200` / 旧核 `/api/health` | 失败且非 opt-in → `kernel_unavailable` fail；opt-in 诊断 → fail(`fatal=false`)+degraded |
| 5 | `bridge` | 接通事件桥 | `kernel`/`dev`（无独立 phase） | `ensure_bridge_standalone` 前（`4415`） | `bridge_instance.json.ready` + `GET /healthz 200` + `state.bridge.port` | 不可用 → `bridge_unavailable` fail；健康屏障失败 → `bridge_unhealthy` fail（后续 ports 收口仍会 fail） |
| 6 | `dev_spawn` | 拉起桌面端 | `dev`（`4632`） | `Popen` 前（`4639`） | `state.dev.pid` 存活 / 早退检查（`4683`） | 早退 → `dev_bringup` fail |
| 7 | `vite` | 启动渲染层服务 | `dev` | `wait_port(vite)` 前（`4648`） | TCP LISTENING + owner 属 child 树 | 超时 / dev 退出 → `vite_timeout` fail |
| 8 | `api` | 启动 API 服务 | `dev` | `wait_api_ready` 前（`4650`） | 实际口 LISTENING（`runtime_ports` 权威） | 超时 / dev 退出 → `api_timeout` fail |
| 9 | `runtime_ports` | 对齐运行端口 | `dev`/`hsg` | `refresh_runtime_ports_kernel` 前（`4675`） | `runtime_ports_<tag>.json` 的 ports/kernel/bridge | 写失败 → ok+degraded（`runtime_ports_write_failed`） |
| 10 | `hsg` | 点亮星轨 | `hsg`（`4668`） | `ensure_hsg_start` 前（`4668`） | `state.hsg.status` / `instances/hsg_<port>.json` / `/api/summary` | 禁用 → `skip`+degraded；失败 → fail(`fatal=false`)+degraded（`hsg_unavailable`） |
| 11 | `ports_ready` | 三端口贯通 | `ports_ready`（`4763`） | 三端口判定前（`4742`） | vite+api+bridge LISTENING + owner | 不全 → `ports_not_ready` fail；**不是关闭信号** |
| 12 | `renderer_interactive` | 首屏可交互 | **仍 `ports_ready`（晚于 ready）** | `module_top.wait` 前（`4768`） | `module-top` 出现（CDP/DOM 实测）+ `state.status` | 超时 → `renderer_interactive_timeout` fail（不假绿） |

**run 终态映射**：

| run 结果 | 条件 | UI 行为 |
|---|---|---|
| `ok`（terminal，degraded=false） | 无 fatal fail；`renderer_interactive ok`；`ports_ready ok` | 绿显「启动完成」→ grace 后自动关闭 |
| `ok`（terminal，degraded=true） | 上述 + 至少一个 degraded 原因（HSG/provider/disk/seed） | 黄显「已启动（降级）」+ 原因 → 默认 3s 停留后自动关闭 |
| `fail`（terminal） | 任一 fatal fail，或 renderer 未 ok，或早退 | 红显 + 常驻不关（§5.3） |
| `stopped`（terminal） | 用户/控制面在启动中停止 | 灰显「已停止」→ 常驻或不自动绿关；由 `stop_reason` 说明 |

`degraded` 是真实中间态：HSG 失败、provider opt-in、磁盘 WARN、seed 跳过。**必须能表达「绿中带黄」**，不得压成纯绿或纯红。

### 2.8 生产侧发射点（设计 seam，不在本叶改代码）

- 只在 `start_dev.py` 现有阶段边界**相邻**位置调用 `BringupEmitter`；不改控制流、不改返回值、不把异常抛回启动主流程。
- 发射器要求：单写、线程安全（HSG 重试线程可能并发）、**fail-open**（任何 I/O 异常只在本进程内停写并记一条 WARN，绝不阻断启动）。
- 每次写入一行 JSON（`ensure_ascii=False`）+ `flush`；行内不得换行；`detail` 截断到合理长度（如 500 字符）。
- **`finally` 收口**：`_startup_and_wait` 的失败/异常路径必须尽力写 `run fail/stopped` terminal；若进程被强杀来不及写，UI 按 producer 死亡规则转 `UNDECIDABLE`（§5.6）。
- 旧 `start_dev_state.json` **保持兼容、不扩 phase**（建议）：快照是兼容面，事件流是新真相。避免双源状态语义打架。

### 2.9 消费侧（UI）契约

- UI 只读 `current.json` + events + 可选 `state`/logs（作为旁证，不作进度）。
- UI 的输出只有两类：**画面投影** 与 **`observation.json` 观测快照**（§6.2）。二者都不得回写事件/状态。
- 任何「台词」只能由**已收到的真实事件**触发；未收到事件时只能显示「等待」类静态文案，不得出现具体阶段名或进度。
- 阶段标签/提示文案是 UI 本地静态表（由 `phase_id` 映射），不是进度真相；未知 `phase_id` 显示原始 id + 「未知阶段（不可判定）」。

### 2.10 Schema 落位建议（不本叶执行）

- 建议最终权威 schema：`public/schema/bringup/bringup_event.schema.json`（`eureka-bringup-event/v0.1`）+ `CHANGELOG.md`，按 §4.12 与 s0601 流程冻结。
- 本叶只在设计期建议；**不写 `public/`**。在 s0601 完成前，草案可放 `test_reports/f43/bringup/` 作为机测资产，**不作为产品契约权威**。

---

## 3. 独立启动窗口技术选型

### 3.1 硬约束

1. 零外部依赖（不引入 Qt/Electron/WebView 运行时）。
2. Windows 优先（当前 dev 链路与 bat 都在 Windows）。
3. 能跨到未来 exe（可随包冻结 / 可被非 Python launcher 以同一事件契约替换）。
4. 资源小（启动早期内存紧张；单进程 RSS 远低于 dev 实例 2.6GB）。
5. **无黑框回归**（不新开控制台；不在无控制台父进程下触发 cmd/conhost）。
6. 能展示：进度条、13 阶段列表（当前/已完成/失败/跳过/降级）、逐条「念念有词」台词、耗时、失败原因与可行动提示。

### 3.2 候选对比

| 方案 | 外部依赖 | 覆盖早期阶段 | 无黑框 | 未来 exe | 观感/动画 | 资源 | 实现成本 | 结论 |
|---|---|---|---|---|---|---|---|---|
| **Tkinter + Canvas（stdlib）** | ✅ 无（CPython 自带） | ✅ 独立进程，早于核/桥 | ✅（`pythonw`/无窗旗标） | ✅ PyInstaller 可冻结 Tcl/Tk | 中（Canvas 可做粒子/渐变；DPI/CJK 需调） | ~30–50MB | 低–中 | **主选** |
| Win32 + GDI/GDI+（ctypes） | ✅ 无 | ✅ | ✅ | ✅ 无额外运行时 | 中上（ClearType、双缓冲） | ~15–25MB | **高**（手工布局/绘制/消息循环） | 备选/升级 |
| WebView2（Edge） | ⚠ 依赖系统 WebView2 运行时 | ✅ | ✅ | ⚠ 需保证运行时 | 高（HTML/CSS/JS） | ~80–120MB | 中 | 不推荐 V1（违背零依赖） |
| Qt / PySide | ❌ 第三方大包 | ✅ | ✅ | ⚠ 打包大 | 高 | 大 | 中 | 不选 |
| Console / ANSI（B） | ✅ 无 | ✅ | ❌ 黑框/ detached 无控制台不可见 | ❌ exe 无控制台 | 低 | 极小 | 低 | 不选（红线） |
| Cherry/Electron 启动屏（C） | 依赖 Cherry 已起 | ❌ 覆盖不到 early | ✅ | ✅ | 高 | ~100MB+ | 中高 | 不选 V1（V1=A） |

### 3.3 推荐与理由

**推荐：Tkinter + Canvas（Python 标准库）作为 V1 主选。**

- **零外部依赖**：`tkinter` 随 CPython；bat 已依赖 Python。若某些 Python 构建缺 Tk，显式降级（§3.4），不阻断启动。
- **最早覆盖**：独立进程，先于 `start_dev` 的 kernel/bridge；可用 `pythonw` 无控制台。
- **未来 exe 可行**：PyInstaller `--noconsole` 可把 Tcl/Tk 一并冻结；事件契约与 UI 宿主解耦，将来若产品改为 Electron/Tauri，只是换消费端，不换真相。
- **资源可控**：RSS 约 30–50MB，动画 30fps、粒子 ≤24、无外部图片资源。
- **实现成本可控**：窗口、Canvas、Text、after 循环全在标准库；无需引入构建链。

同时**强制做渲染层接口隔离**：`render_tk.py` 实现 `Renderer` 接口（`set_phase_list` / `set_progress` / `append_say` / `set_failure` / `set_degraded` / `tick_clock` / `close`）。未来换 Win32/GDI+ 或 WebView2 时，只替换 renderer，不动事件读取与状态机。

### 3.4 降级方案（不可阻断启动）

1. **Tk 不可用**（`import tkinter` 失败 / 无显示环境 / 冻结缺 Tcl）：自动切 `--no-window` 静默观察模式，只写 `ui/observation.json` 与 `ui.log`；**绝不新开控制台**。启动主流程不受影响。
2. **动画异常**：捕获渲染异常 → 切「静态模式」（只更新文本/进度条，不做粒子动画），继续消费事件。
3. **事件目录不可读**：窗口显示「无法读取启动事件（路径…）」，提供日志路径；不猜阶段。
4. **未来 exe 不允许 Python**：保留契约，改用任意宿主实现同一 UI 契约（事件只读 + observation 快照），不重造事件真相。

### 3.5 观感与实现要点

- **DPI**：进程启动即 `SetProcessDpiAwareness(2)`（Per-Monitor v2，ctypes），按 DPI 缩放窗口与字体。
- **CJK**：优先 `Microsoft YaHei UI`，回退 `Microsoft YaHei` / `SimHei`；所有文本 `anchor` 与换行按像素宽度计算。
- **动画**：Canvas 背景渐变（≤64 横带）+ 星点/轨道粒子（≤24，30fps，`after(33ms)`）；进度条平滑仅做 200ms 视觉缓动，**目标值只来自事件**；窗口失焦/终态时停粒子以省 CPU。
- **无黑框**：UI 自身用 `pythonw.exe`（存在时）或 `CREATE_NO_WINDOW` 启动；内部不 spawn 任何带控制台的子进程（打开日志用 `os.startfile`，不是 cmd）。
- **可访问性/可测**：阶段行文本包含稳定标记（如 `[phase:bridge]`），供截图/OCR 或无障碍读取；`observation.json` 提供结构化对账（§6）。
- **窗口形态**：固定/可拖动小窗（约 560×420 @100%），无边框或轻边框；置顶可选（默认不置顶，避免遮挡人类其它窗口）；标题「Eureka Agent · 启动中」。

---

## 4. 代码落点与文件布局草案

### 4.1 归属与理由

建议落 **`modules/模块0_核适配层/startup_ui/`** + **`modules/模块0_核适配层/bringup_events.py`**：

- `start_dev.py` 本身在工程根（F6 一键启动），但它与 U0 的核/桥/端口适配强耦合；`模块0_核适配层` 是它已经在用的落点（`guardian_config`、`u0_*`）。
- 根级新增目录不在 AGENTS §4.1 的 S0-S5 自建白名单内；`modules/**` 合法。
- 发射器与 UI 分离，保证 `start_dev.py` 只 import 纯标准库发射器，**不 import Tk**，避免 GUI 依赖污染启动主链。

### 4.2 文件树（草案）

```
modules/模块0_核适配层/
├─ bringup_events.py           # 生产侧：BringupEmitter（纯 stdlib、append、fail-open、线程安全）
└─ startup_ui/
   ├─ __init__.py              # 空（不得在包导入时 import tkinter）
   ├─ __main__.py              # python -m 模块0_核适配层.startup_ui
   ├─ app.py                   # 入口参数、单实例、Tk 主循环、状态机
   ├─ events.py                # JSONL tail reader：offset/partial line/seq/run_id 校验
   ├─ phases.py                # phase_id ↔ 标签 ↔ 台词模板 ↔ error hint（唯一映射）
   ├─ paths.py                 # tag/instance/bringup 路径解析（复用 runtime_ports 口径）
   ├─ single_instance.py       # Windows named mutex / 锁文件
   ├─ render_tk.py             # Renderer 实现（Canvas/Text/after）
   ├─ observe.py               # observation.json 写出（机测对账）
   └─ tests/
      ├─ test_events_reader.py
      ├─ test_state_machine.py
      ├─ test_phases_mapping.py
      └─ fixtures/*.jsonl
```

### 4.3 模块边界

| 模块 | 可做 | 禁止 |
|---|---|---|
| `bringup_events.py` | 建 run 目录/指针、写事件、flush、fail-open | import tkinter、改 state、写 dev 日志、抛异常打断启动 |
| `events.py` | 只读 tail、解析、校验、产出有序事件 | 写事件、改写文件、猜缺失阶段 |
| `app.py` | 状态机、渲染调度、自动关闭、单实例 | 启动/停止 dev、杀进程、写 state/events |
| `render_tk.py` | Canvas/Text 绘制、动画、DPI/CJK | 决定阶段/进度真相 |
| `observe.py` | 写 `ui/observation.json` + `ui/ui.log` | 把 observation 反馈给产品链路 |

### 4.4 入口与调用方式

**CLI（草案）**：

```
python -m 模块0_核适配层.startup_ui \
  [--tag dev-11] [--bringup-dir ...] [--events ...] \
  [--state ...] [--log ...] \
  [--grace-ms 900] [--degraded-dwell-ms 3000] [--stall-s 45] [--max-s 360] \
  [--replay <events.jsonl>] [--no-window] [--observe-out <path>] [--hold-on-fail] [--hold-degraded]
```

**dev（bat，未来一行改动）**：

1. bat 先算/不传 tag（UI 与 start_dev 共用同一 env 解析：`EUREKA_SPECTRUM_OFFSET` / `EUREKA_INSTANCE_TAG`）。
2. 以 `pythonw.exe`（无控制台）启动 `startup_ui`，不等待。
3. 再启动 `start_dev.py`（现状）。

**dev（直接 `python start_dev.py`）兜底**：

- `start_dev` 在写 `boot` 前检测 `bringup/ui.pid`/单实例并尝试拉起 UI（`CREATE_NO_WINDOW`），拉起失败只 WARN，绝不阻断。
- 这样 bat 未改也能看到窗口；bat 改后由 bat 先拉起，覆盖更早。

**未来 exe**：

- launcher 先拉起 UI（同一契约），再拉起编排器；两者通过 `EUREKA_BRINGUP_DIR` 指向 userData 事件目录。
- 若 exe 无 Python：用打包内的 Python 运行时/冻结的 UI，或用任意宿主消费同一 JSONL；契约不变。

### 4.5 增量读取（不阻塞 start_dev）

- **两个进程**：生产者独立写文件，UI 独立读文件；UI 崩溃/卡顿不影响启动主流程。
- **tail 算法（UI 内，Tk `after` 150–200ms，不用线程）**：
  1. 记录 `byte_offset` 与 `partial` 缓冲；
  2. `stat` 文件大小；若 `size < byte_offset` → 文件被截断/换 run → 重置 `byte_offset=0`、`partial=""`，并按 `run_id` 决定是否重建 UI；
  3. 从 `byte_offset` 读取新增字节；按 `\n` 切分；最后一段无换行 → 存 `partial` 等下次；
  4. 逐行 `json.loads`；失败 → 记 UI 日志 + 标异常，不崩溃；
  5. 校验 `schema/run_id/seq`，投递状态机。
- **延迟**：≤200ms 轮询 + 生产者每事件 flush，用户感知接近实时；无需 named pipe/SSE（后续可选 SSE，文件仍是可复算真相）。
- **CPU**：50ms–200ms 轮询单文件 stat+增量读，开销可忽略；终态后降频/停止。
- **UI 的写**：只写自己的 `ui/ui.log` 与 `observation.json`（每次渲染后原子写）；与事件目录隔离。

### 4.6 打包

- PyInstaller `--noconsole --onedir`（或 `--onefile` 视启动时延），把 `startup_ui` 作为模块/入口；确保 Tcl/Tk 资源随包。
- 打包后 `sys.executable` 是 exe 自身；UI 入口需区分「独立 exe 入口」与「被 start_dev 以 `-m` 拉起」两种形态。
- 事件目录/路径全部走 env 或 CLI，不硬编码 `test_reports`。

---

## 5. 状态机与异常收场

### 5.1 UI 状态机

```
WAITING          无 current.json / 无首个 run 事件（显示「等待启动器」）
  └─(run started)→ RUNNING
RUNNING          跟随事件；阶段 started/ok/fail/skip；进度按终态数
  ├─(run terminal ok, degraded=false)→ READY_CLOSING
  ├─(run terminal ok, degraded=true) → DEGRADED_HOLD → (dwell 到期) READY_CLOSING
  ├─(run terminal fail / stopped)    → FAILED_HOLD
  ├─(seq gap / 非法 / run_id 异常)    → UNDECIDABLE
  └─(producer 死亡且无 terminal)      → UNDECIDABLE
READY_CLOSING    显示完成摘要 + grace（默认 900ms）→ CLOSED
DEGRADED_HOLD    黄显降级原因；默认 3000ms；--hold-degraded 则常驻
FAILED_HOLD      红显失败 + 可行动提示 + 日志路径；常驻，用户手动关
UNDECIDABLE      灰/黄显「不可判定」+ 最后事件 + 诊断路径；常驻，不自作绿关
CLOSED           进程退出
```

**硬约束**：`READY_CLOSING` 的前置只能是 `run terminal ok`（且该 run 的 `renderer_interactive` 终态为 `ok`）；`ports_ready ok`、`elapsed` 计时、state 自称 ready 都**不能**触发关闭。

### 5.2 就绪判定（必须晚于「渲染层可交互」）

- **关闭信号**：`phase_id=run, status=ok, terminal=true`。
- 该事件 **必须** 在 `renderer_interactive ok` 之后发出；生产侧顺序固定：
  `ports_ready ok` → `renderer_interactive started` → `renderer_interactive ok` → `run terminal ok`。
- **`ports_ready` 不是关闭信号**：现状 `4763` 先写 `status=ready/phase=ports_ready`，`4768-4771` 才等 `module-top`；若以 `ports_ready` 关闭，会在人类可点击前消失。
- **`renderer_interactive` 判据**：`module_top.wait` 真实出现（CDP/DOM 实测），并在事件 `evidence_ref` 写明探针；不是「端口 LISTENING」替代。
- **超时**：`module-top` 180s 未出现 → `renderer_interactive fail`（`renderer_interactive_timeout`），run terminal fail；**不得**自动绿关。产品是否把「dev 已起但首屏未就绪」定为 fail 还是 degraded，是需要在实现前确认的产品语义（见 §7 D3）。
- **第二证据源**：`state.status ∈ {ready,degraded}`、`state.pid == child_pid`、端口 owner 属 child 树、`start_dev_parent_result.json` 可作为独立复核；但 UI 的关闭触发仍只认事件 terminal。

### 5.3 失败 / 超时 / 降级

| 情况 | UI 行为 |
|---|---|
| 任一 fatal fail | 红 banner：`阶段 / error_code / detail / 可行动提示 / 日志路径`；`FAILED_HOLD`，永不自动关 |
| 非致命 fail（`fatal=false`） | 阶段行黄红「失败（降级）」；继续跟随后续事件；run 可 ok+degraded |
| `skip` | 阶段行灰「跳过（原因）」；计入终态；不显示为成功绿 |
| `degraded=true` | 黄 banner/徽标；run ok 时默认 3s 停留后关；保留降级原因 |
| 事件 stall（默认 45s 无新事件） | 黄条「暂无新进展（仍在等待）」；**不判失败**；继续等到 max |
| 超过 `max_s`（默认 360s）且无 terminal | `UNDECIDABLE`：显示最后 seq/阶段/耗时/日志路径；常驻，不绿关 |
| 磁盘/UI 自身异常 | UI 日志记录；窗口尽量保留最后状态；不阻断启动 |

**可行动提示表（UI 静态映射，按 `error_code`）**：

| `error_code` | 提示 |
|---|---|
| `provider_absent` / `provider_invalid` | 补 `~/.config/opencode/opencode.json` 的 apiKey；仅诊断可加 `--allow-no-provider` |
| `disk_full` | 清理 `test_reports/` 历史日志/archive/构建缓存，释放到硬门以上 |
| `kernel_unavailable` | 查看核日志/侧车；补 provider 或使用可用核后端；勿杀共享核 |
| `bridge_unavailable` / `bridge_unhealthy` | 查看 `bridge_instance.json` 与桥日志；检查桥口占用/假死 |
| `dev_bringup` / `dev_exit_nonzero` | 查看 `start_dev_<tag>.log` 与 `detached_child.err.log` 尾窗；常见端口/依赖 |
| `vite_timeout` / `api_timeout` / `ports_not_ready` | 检查对应端口 owner 与 dev 日志；确认无外部进程占口 |
| `runtime_ports_write_failed` | 诊断面降级；检查 `test_reports/runtime_ports_<tag>.json` 可写性 |
| `hsg_unavailable` | 可 `EUREKA_HSG_DISABLE=1` 先继续；星轨功能降级 |
| `hsg_disabled` | 已显式禁用；无需处理 |
| `renderer_interactive_timeout` | 渲染层未出首屏；查看 dev 日志/DevTools；端口就绪不等于可交互 |
| `config_seed_skipped` | 自动播种未完成（fail-open）；检查 userData 权限/provider 配置 |
| 未知码 | 原样显示 + 「查看日志」通用提示 |

### 5.4 用户关窗

- 用户点关闭 = **仅销毁 UI 进程**；**不发送停止信号、不杀 dev/桥/核**。
- 若启动仍在进行，无人观演但启动继续；下次双击会再拉起 UI 并从头读取当前 run（已过去的阶段按事件回放显示）。
- 失败窗口没有「自动关闭」，但用户可手动关；关闭后失败仍在 `state`/日志/事件中可查。

### 5.5 重复启动

- **单实例（每 tag）**：Windows named mutex `Local\EurekaBringupUI_<tag>`（或 `bringup/ui.pid` + 存活校验）；第二个 UI 实例直接退出并写一条 UI 日志，避免多窗叠加。
- **重复 `start_dev`**：由实例锁/健康检查拦截；不产生新 run。
  - 若 UI 是新拉起、`current.json` 已有 run 且该 run 已 terminal/state ready，则显示「实例已在运行（未发生新启动）」2s 后关闭——这是**旁证提示**，不是阶段行、不推进进度。
- **`--replace`/`--force` 新 run**：`current.json` 的 `run_id` 变化 → 现有 UI 重置为新 run（清理旧行与进度），并提示「检测到新一次启动」。若旧 UI 处于 `FAILED_HOLD`，也重置（新 run 覆盖展示），旧失败可留 `ui.log`。

### 5.6 窗口与 dev 生命周期解耦

- UI 不是 `start_dev` 的等待子进程；`start_dev` 退出/重启不连带关闭 UI（除 run terminal 事件）。
- **producer 死亡检测**：UI 每 ≥2s 检查 `run.producer_pid`；若进程不存在且 5s grace 内仍无 terminal → `UNDECIDABLE`「启动器已退出（无终态）」；显示最后阶段、最后 seq、日志路径；**不猜测成功/失败**。
- **state 旁证**：若 `state.status` 明确 `failed/ready` 但无 terminal 事件，UI 可显示一行「状态文件显示 X（事件流未收口）」；仍是 `UNDECIDABLE`，不自动绿关。
- UI 自身被杀：不影响启动；下次拉起重新跟随事件文件。

---

## 6. 端到端验证草案（popper-sword：观测层 + 判定层）

### 6.1 待证命题

- **C1**：UI 显示的每个阶段 == 编排器真实事件（集合、顺序、状态、耗时一致）。
- **C2**：就绪后自动关闭，且只在真实「渲染层可交互」后关闭。
- **C3**：失败可见且不假绿；degraded 不被显示成纯绿。
- **C4**：无假进度：进度只在终态事件到达时变化，UI 不自编阶段/百分比。

### 6.2 观测面与参照通道（先建观测，再判定）

| 通道 | 内容 | 用途 |
|---|---|---|
| **O1 生产真相** | `bringup/<run_id>.jsonl`（含 `seq`） | 声称的启动时间线 |
| **O2 独立状态/侧车** | `start_dev_state.json`、`start_dev_parent_result.json`、`bridge_instance.json`、`prokaryon_kernel_<tag>.json`、`runtime_ports_<tag>.json` | 第二真相 |
| **O3 真实探针** | TCP LISTENING owner（vite/api/bridge/kernel）、`GET /healthz`、vite HTTP、`module-top` DOM（CDP） | 第三真相（物理事实） |
| **O4 UI 观测** | `ui/observation.json`（UI 每帧渲染状态的结构化投影）+ 可选窗口截图/文本锚点 | 实际显示 |
| **基线/标尺** | §2.7 13 阶段清单 + `phase_order` + `STARTUP.md:123-128` 就绪口径 | 「应该有哪些阶段 / 什么算就绪」 |

**对账**：`O4(UI) == O1(事件) == O2/O3(独立事实)`；任一路不符即缺陷（差 = 信号）。

### 6.3 逐环判据

| 判据 | 内容 | 失败含义 |
|---|---|---|
| **J1 事件完整性** | `seq` 从 1 连续；`run_id` 恒定；恰一个 `run started`；至多一个 `run terminal`；每个 `phase_order` 阶段有至少一个终态；无未知 `phase_id`；`started` 有对应终态 | 生产端缺陷 |
| **J2 UI⇔事件** | `observation.displayed_phases` 与事件终态集合**双向相等**；顺序 == `phase_order`；状态/耗时逐项相等；`progress == terminal/total`；`last_seq == max(seq)` | UI 自编/漏显/错序 |
| **J3 事件⇔真实** | 每个 `ok` 的 `evidence_ref` 可独立复核（O2/O3）；`ok` 但探针不成立 = **假绿 FAIL** | 生产端撒谎 |
| **J4 自动关闭** | 关闭只在 `run terminal ok` 后 grace 内发生；之前（含 `ports_ready ok`）不关；`fail/degraded?` 按策略；关闭后无新事件 | 提前关/假就绪 |
| **J5 失败可见** | 注入失败 → `fail` + `error_code` + 提示 + 日志路径可见；`FAILED_HOLD` ≥ 观测窗口（如 5s）；无 `ready` 绿；不自动关 | 假绿/静默 |
| **J6 degraded 诚实** | HSG disable / provider opt-in / disk WARN → `degraded=true` 黄色可见；不显示纯 ok；关闭前有可见停留 | 降级被吞 |
| **J7 无假进度** | 多次采样 `observation`：进度增量必须对应新的终态 `seq`；无事件时进度不变；未知/异常事件不产生阶段行 | 定时器假进度 |
| **J8 回放确定性** | 同一事件文件 `--replay` 两次 → 最终 observation 相同（除时钟字段） | 状态机不确定 |

### 6.4 红先证（两跑制，证明判据能红）

| 红用例 | 注入 | 期望 |
|---|---|---|
| **R-a 伪造阶段/提前 ok** | 在事件流插入一个不在 `phase_order` 的 `phase_id`，或对某阶段先发 `ok` 无 `started`/乱序 | **J1/J2 必须 FAIL** |
| **R-b 假绿（死端口）** | 把某 `ok` 事件的 `evidence_ref` 指向死端口，或手工把 `state` 改成 ready 但探针不通 | **J3 必须 FAIL** |
| **R-c 缺口** | 删除中间一行（`seq` 缺口） | UI 必须转 `UNDECIDABLE`；判「无假绿」的用例必须 FAIL（不能 PASS） |
| **R-d 假关闭** | 只发 `ports_ready ok` + `run terminal ok`（无 `renderer_interactive ok`） | **J4 必须 FAIL**（不得关） |
| **R-e 伪造降级为绿** | HSG 失败但事件写 `degraded=false` | **J6 必须 FAIL** |

**绿跑**：移除伪造、真实运行 → 全判据 PASS。红/绿证据并排留档；若伪造也 PASS，判据恒真、作废重做。

### 6.5 器械自检（报结论前必交）

1. **窗口/渲染确实发生**：`observation.render_epoch`（每次进程启动/重置递增）+ `first_render_ts`；文件 mtime 落在 run 窗口内；截图/文本锚点命中数 > 0 且含当前阶段标记。
2. **事件确实被消费**：`last_seq` 等于事件文件最大 `seq`；`displayed_phases` 非空（至少 run started 后）。
3. **生产者一致**：`current.json.producer_pid` / `run.producer_pid` / `state.pid` / 端口 owner 一致；事件文件属于当前 `run_id`。
4. **真实交互就绪**：`renderer_interactive ok` 的 `evidence_ref` 必须能被独立 CDP/状态复核（`module-top` 存在）。
5. 任一自检不成立 → `UNDECIDABLE`，不得算 PASS。

### 6.6 故障注入矩阵（结构性触发，不碰概率）

| 用例 | 注入方式（已有钩子/受控手段） | 期望 |
|---|---|---|
| provider 缺失 | 坏 provider 配置 / 空 key（`EUREKA_PROVIDER_CONFIG_PATH`） | `preflight fail(provider_absent)`；UI 红；无 ready |
| dev 早退 | `EUREKA_START_DEV_TEST_FAIL_DEV=1`（`4634-4636`） | `dev_spawn fail(dev_bringup)`；UI 红常驻 |
| 桥不健康 | 抢占桥口放非健康监听 | `bridge fail`；UI 红；不 attach |
| 磁盘门 | 只读构造 `evaluate_disk_gate` 失败路径 / env 阈值 | `disk_gate fail(disk_full)`；不 spawn |
| HSG 降级 | `EUREKA_HSG_DISABLE=1` / 令 HSG 失败 | `hsg skip/ok+degraded`；UI 黄；run ok+degraded |
| 渲染层不就绪 | 受控阻断 `module-top` | `renderer_interactive fail`；不自动关 |
| 事件缺口 | 受控删除/截断事件行（replay fixture） | UI `UNDECIDABLE`；不绿关 |
| 重复启动 | 启动中再次双击 / 健康实例再次启动 | 单实例；不产生第二个 UI/run；提示已在运行 |

### 6.7 时间墙 / 资源 / 卫生

- **单案 ≤120s、整轮 ≤300s、单步 ≤30s、stall 30s**；代码级 watchdog + 可中断等待 + `finally` 清理（承 `rules-MDLT` / AGENTS §4.16）。真实全绿路径若超过 120s，必须向人类申请该轮显式授权或拆分（本设计不自行放宽）。
- **测试分层**：
  - **通道 A（快、可重复）**：`--replay <fixture> --no-window --observe-out` 跑状态机/判据/红先证；秒级。
  - **通道 B（真实）**：`EUREKA_START_DEV_TEST_STOP_AFTER_PREFLIGHT=1` 覆盖 early phases；真实全链路一条黄金路径；必要时按 MDLT 入口适配器执行。
- **唯一入口**：正式执行/复跑/取证经 `test_reports/_harness/test_entry_adapter.py`；直跑探针不构成证据。
- **无窗旗标**：测试用 `--no-window`/headless，不弹测试窗；真实 UI 窗口是产品可见物（不是测试装置），但测试脚本不得再有额外控制台（py `creationflags=0x08000000`；node `windowsHide`）。
- **清理**：只按自身 PID / 自身实例 tag 精确清理；不动共享核/桥、他人实例、人类 Cherry。
- **资源门**：测试进程 RSS ≤1GB、`avail ≥6144MB`；UI 正常 ~30–50MB；超门停手上报。

---

## 7. 风险与未决点

| # | 风险/未决 | 影响 | 处置建议 |
|---|---|---|---|
| R1 | Tkinter 观感偏旧 / 高 DPI 字体发虚 | 体验 | DPI v2 + YaHei + Canvas 自绘；保留 Win32/GDI+ 升级路径；先做最小可用再迭代 |
| R2 | 某些 Python/冻结环境无 Tk | UI 不可用 | 显式降级 `--no-window` + observation；bat 预检 `import tkinter`；不阻断启动 |
| R3 | 「renderer_interactive 超时」是否算 fail 改变产品语义 | 可能误报失败 | 实现前显式确认（D3）；建议先 fail（诚实），观察真实超时率再调 |
| R4 | 事件与 state 双源漂移 | 对账失败 | state 是兼容快照、事件是新真相；UI 不写；契约测试钉住双方字段 |
| R5 | 早期阶段覆盖依赖拉起时机 | boot/preflight 可能漏看 | launcher-first 为主 + start_dev 兜底；run started 带 `phase_order`，UI 可回放已发生阶段 |
| R6 | 事件文件竞态/部分行 | 解析崩溃 | tail 缓冲 partial line；单写者；失败不崩溃 |
| R7 | 细节泄露密钥 | 安全 | `detail/evidence_ref` 禁 key/token；provider 只写「present/absent」与路径 |
| R8 | 事件 schema 未走 s0601 | 契约不合规 | 设计期草案留 `test_reports/f43/bringup/`；权威化走 s0601；本叶不写 `public/` |
| R9 | 失败窗口常驻可能挡 Cherry | 体验 | 窗口默认不置顶、可拖动/可关闭；失败摘要可复制；不阻塞 dev 窗口 |
| R10 | `module_top.wait` 180s 叠加端口等待 | 总时长可能接近/超过 300s | UI `max_s` 360s；测试申请授权/拆分；实现时复核 STARTUP_DEADLINE 与 renderer 等待叠加 |

**实现前需确认的 5 个具体点（D1–D5）**：

- **D1** 事件落点：`bringup/current.json` + run 文件（推荐）vs 固定 `bringup_events.jsonl`。
- **D2** 载体：Tkinter（推荐）vs Win32/GDI+（观感升级）。
- **D3** `renderer_interactive` 超时：`fail`（推荐，诚实）vs `degraded`（产品更宽容）。
- **D4** degraded 自动关闭停留：默认 3s（推荐）vs 常驻等用户。
- **D5** 事件 schema 何时进 `public/schema/bringup/`（s0601）。

---

## 8. 边界与只读声明

- 本轮**未修改** `start_dev.py`、bat、cherry、`public/`、`.eureka/rules`；**未启停任何进程**。
- 唯一写入 = 本设计文件（`test_reports/f43/design/U0_bringup_ui_design.md`）。
- 本设计中的行号/字段引用基于当前工作区快照（`start_dev.py` 4785 行、`R2` recon、实例 state 样例）；实现前需重新核对（锚点会滞后）。
- 状态：**未闭合（设计草案）**；D1–D5 与「renderer 超时语义」需在实现规划中确认。
