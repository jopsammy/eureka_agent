# 模块17 anyaforger 核心链路只读勘察（叶 A）

> 范围：`modules/模块17_anyaforger-system/`、核三轴 shadow（`state_axes_shadow.py` / `execution.py` / `config.py`）、桥/U0 投影（`u0_kernel_adapter.py` / `comm_health.py` / `u0_http_bridge.py`）、`public/schema/`、指定设计文档。
> 方式：只读源码/契约/文档；除本报告外未修改任何文件。结论仅基于静态勘察，不宣称闭合。

## ① 一页结论

1. **模块17 生产面目前只有一份契约/纯函数文件 `state_envelope.py`，没有任何生产模块 import 它**。目录中生产文件仅 `state_envelope.py`；`get_child_state` / `subscribe_child_state` / `await_child_outcome` 三入口全部 `NotImplementedError`（`state_envelope.py:388-412`）。全仓检索 `state_envelope|StateEnvelope`：生产代码无导入，只有自身测试 `test_state_envelope_stub.py` 与文档/注释引用；`comm_health.py:593` 仅注释声称供其消费。
2. **核三轴 shadow 已实现且以 additive 方式挂在 `frame()` / `list_row()` 上，但开关默认关闭且本仓无任何注入**：`EUREKA_STATE_AXES_SHADOW` 只在 `state_axes_shadow.py:40,70-80` 读取；全仓检索该变量仅命中代码定义/使用、模块17 报错文案与文档，`start_dev.py` 无设置。关闭时 `axes_shadow` 键不存在（test: `test_state_axes_shadow.py:107-117`）。
3. **`axes_shadow` 只算不判、也没有生产消费者**：`execution.py:1258-1262` 明确“只计算、不消费”；`u0_kernel_adapter.py:5204-5246` 的 compat 投影按显式白名单重建，**不读取也不透传 `axes_shadow`**；native 分支 `:5004-5010` 会对未知键报错（若未来 native `/state` 携带 `axes_shadow` 而未加白名单，将触发 `TX_UNAVAILABLE` 503 风险）。模块17 `state_envelope.from_frame` 要求 `frame["axes_shadow"]`（`state_envelope.py:325-329`），但无生产调用方。
4. **当前实际在生产贯通的，是另一套「四轴 reducer」而非 shadow 三轴信封**：核 `frame()` 顶层直接带 `lifecycle/liveness/suspend_kind/run_id/terminal_resumable`（`execution.py:1245-1256`），经 readmodel reducer（`projector.py:1189-1295`）、`/session/status` 的 `_axis_fields`（`http_api.py:275-305`）、`/session/:id` 补 `terminal_resumable`（`http_api.py:1592-1613`）、U0 六个 optional 白名单（`u0_kernel_adapter.py:4007-4015,5235-5246`）、cherry/module12 UI 消费。**注意同名异义**：四轴 `lifecycle` 取 `starting/running/completed/failed/interrupted`，shadow `lifecycle` 取 `active/closed`；四轴 `liveness` 取 `active/suspended/stalled`，shadow `liveness` 取 `alive/unknown/dead`。
5. **`public/schema/` 中没有 `anyaforger` / `StateEnvelope` / `axes_shadow` / `transport_health` 契约**；没有 `public/schema/module17/` 目录。相关既有契约：`session/session_lifecycle.schema.json` **2.0.0**（四轴）、`session/rm_session_columns.schema.json` **1.1.0**、`terminal/session_state_view.schema.json` **1.3.0**（六个 optional 状态轴键，**无 axes**）、`prokaryon/event_envelope.schema.json` **1.3.0**（terminal `run_id`）。双轴 schema 仅停留在设计草案（`20261212_模块17_波动非死亡_连接韧性架构.md:320-349`）。
6. **分阶段对照**：Phase0 止血已在核/cherry 落地；Phase1 shadow 三轴 + 模块17 桩已落但默认关/未接消费；Phase2 只有“四轴 reducer + API/UI 部分贯通”，shadow 三轴消费激活/kill switch/isolation/requeue 未落；Phase3 薄策略层（Decision/Exemption/PaceContract/threshold_version）无实现；Phase4（读写分离 + `synchronous=NORMAL`）无实现（`event/store.py:452-479` 仍是单连接 WAL 形态；设计文档 `20261211_模块17_anyaforger-system_设计立项.md:141` 亦自述未做）。
7. **A 轴（TransportHealth）**：`comm_health` 的 `transport_health_view()` / `healthz_block()` 已实现，F34 守卫和桥 `/healthz.comm` 在使用，cherry UI 经 `/healthz.comm` 聚合为传输标签；但 `state_envelope.transport_health` 仍只靠参数注入，无生产调用方。**B 轴（SessionLifecycle）**：`state_envelope.derive_session_lifecycle()` 是纯函数，无生产调用；实际运行期 B 轴走四轴 reducer/事件路径。
8. **结论性缺口**：模块17 真正生产接线至少还缺：生产消费者/传输实现（`get_child_state`/`subscribe_child_state`/`await_child_outcome`）、shadow 开关打开与 U0/契约透传、`StateEnvelope`/双轴公共 schema、isolation/generation/requeue 数据源、Phase3 薄策略层统一阈值、以及 `/api/session` 列表与 `/api/session/status` 的轴字段补齐。

## ② 现状表

| 组件 | 文件:行 | 状态（已实现/桩/未接线） | 证据 |
|---|---|---|---|
| 模块17 目录组成 | `modules/模块17_anyaforger-system/` | 仅 `state_envelope.py` + `test_state_envelope_stub.py`（另有缓存目录）；无 `__init__.py`、无其他生产文件 | 目录遍历结果；`state_envelope.py:1-412`；测试 26 个 `def test_` |
| 模块17 信封类型 | `modules/模块17_anyaforger-system/state_envelope.py:127-165` | 已实现（TypedDict 契约） | `StateEnvelope` 含三轴 + 观测四问 + `transport_health` + `session_lifecycle`；`StateDelta`/`ChildOutcome` 定义 |
| 模块17 `from_frame` | `state_envelope.py:303-376` | 已实现（纯派生） | 缺 `axes_shadow` 抛 `ShadowNotAvailable`（`:325-329`）；`generation` 取 `last_action.generation`（`:337`）；`terminal=None` 不合成（`:372`）；A/B 轴派生 `:339-357` |
| 模块17 双轴纯函数 | `state_envelope.py:196-300` | 已实现（纯函数） | `transport_health_from_view`（`:196-232`）、`apply_transport_to_lifecycle`（B1 不变式，`:235-246`）、`derive_session_lifecycle`（`:249-300`） |
| 模块17 旧代 delta 判定 | `state_envelope.py:379-384` | 已实现 | `is_stale_delta` 比较 `envelope.generation` |
| 模块17 传输接口桩 | `state_envelope.py:387-412` | **桩（NotImplementedError）** | `get_child_state`、`subscribe_child_state`、`await_child_outcome` 均直接 raise（`:390,401,412`） |
| 模块17 生产消费者 | 全仓检索 | **未接线** | `state_envelope`/`StateEnvelope` 在 `modules/` 内仅命中模块17自身；`comm_health.py:593` 是注释；`modules/模块17_anyaforger-system/test_state_envelope_stub.py:23` 为唯一 import |
| 核 shadow 开关 | `modules/模块i_EurekaProkaryon/session/state_axes_shadow.py:40,70-80` | 已实现、**默认关闭** | truthy 集合 `{1,true,yes,on}`；`os.environ.get(ENV_STATE_AXES_SHADOW, "")` |
| 核 shadow 计算内核 | `state_axes_shadow.py:83-282` | 已实现（纯函数） | `_derive_liveness`（`:83-117`）：`lease_expired/lease_fenced/lease_unknown -> unknown`；`_derive_lifecycle`（`:120-122`）；`isolation` 恒 `attached`（`:125-131`）；`coverage` 依 `age_ms`（`:238-252`）；`compute_axes`（`:186-282`） |
| 核 frame 生成点 | `modules/模块i_EurekaProkaryon/session/execution.py:1203-1263` | 已实现（flag 门控 additive） | `if axes_shadow_enabled(): frame["axes_shadow"] = self._axes_shadow_frame()`（`:1261-1262`）；`_axes_shadow_frame`（`:1265-1279`） |
| 核 list_row 生成点 | `execution.py:1353-1387` | 已实现（同构门控） | `if axes_shadow_enabled(): row["axes_shadow"] = ...`（`:1385-1386`） |
| 核顶层四轴（另一套） | `execution.py:1245-1256` | 已实现、已生产透出 | `lifecycle`/`liveness`/`suspend_kind`/`run_id`/`terminal_resumable`；`_lifecycle_value`（`:1281-1287`）、`_terminal_resumable_value`（`:1289-1297`） |
| 核 SessionState 字段 | `execution.py:1043-1201` | 已实现 | `lease_fenced`/`lease_deferred_since_mono`（`:1063-1068`）、`terminal_pending`/`interrupted_resumable`（`:1084-1090`）、`activity_epoch`/`liveness_state`（`:1183-1199`） |
| 核 stall-aware 租约 | `execution.py:338-397,3503-3884` | 已实现 | `LEASE_RENEW_MAX_ATTEMPTS=5` / backoff（`:338-345`）；`classify_renew_failure`（`:379-397`）；renew→reacquire（`:3503-3535`）；有界退避/顺延 `_renew_with_backoff`/`_renew_defer`（`:3781-3884`）；`lease_fenced` 守卫回收（`:6712-6721`） |
| 核 liveness/suspend/安全阀 | `execution.py:3921-4092` | 已实现 | `_emit_liveness_locked`（`:3921-3940`）、`_suspend_begin/end`（`:3942-3990`）、`_start_safety_watchdog` V1/V2/V3 及 `liveness_state=stalled`（`:4001-4092`） |
| 核 terminal 收口 | `execution.py:4094-4159,6654-6808` | 已实现（四轴语义） | `_ensure_turn_terminal`：V1/V2→`interrupted(resumable=True)`（`:4115-4142`）；fail→`terminal_pending`（`:4143-4158`）；reclaim→`request_terminal(interrupted,resumable=True)`（`:6762-6808`） |
| 核配置阈值 | `modules/模块i_EurekaProkaryon/session/config.py:146-175,251-259,285-304` | 已实现 | `lease_ttl_ms=30000`、`lease_defer_max_s=120.0`；V1=300s、V2=7200s、RSS=4096MB、avail=1024MB、interval=5s；env 覆盖见 `:251-259,285-304` |
| 启动/环境注入 shadow | `start_dev.py` + 全仓 `EUREKA_STATE_AXES_SHADOW` 检索 | **未设置** | 全仓仅 7 处命中（`state_axes_shadow.py:40,75`、`execution.py:1261`/`:1385` 附近注释、`模块17/state_envelope.py:328`、两份文档）；`start_dev.py` 0 命中 |
| U0 状态视图白名单/校验 | `modules/模块0_核适配层/u0_kernel_adapter.py:4007-4015,5004-5053` | 已实现（无 axes） | optional 键仅 `run_start_seq/lifecycle/liveness/suspend_kind/terminal_resumable/run_id/resumable`；未知键 `:5008-5010` 拒绝；四轴值域校验 `:5024-5046` |
| U0 compat 投影 | `u0_kernel_adapter.py:5173-5250` | 已实现；**丢弃 `axes_shadow`** | 显式重建 view `:5204-5223`；仅透传 `run_start_seq` + 6 个四轴键 `:5231-5246`；无 `axes_shadow`/`axes` 处理 |
| U0 `/state` 分流 | `u0_kernel_adapter.py:5473-5514` | 已实现 | native markers 命中走 `dict(body)` + `_tx_validate_state_view`（`:5491-5512`）；否则 compat（`:5514`） |
| 桥 `/api/session/:id/state` | `u0_http_bridge.py:9380-9415` | 已实现（透传 `fetch_session_state`） | 调 `_kernel_cfg.fetch_session_state`（`:9389-9390`）；`_bp2_state_view_problem` 只验必填字段，不拒绝 optional（`:5353-5395`） |
| 桥 `/api/session` 列表投影 | `u0_http_bridge.py:5275-5297` | 已实现；**白名单丢弃轴字段/axes** | 只返回 `id/session_id/title/parent/created/updated/state/agent`（`:5287-5297`） |
| 桥 `/api/session/status` | `u0_http_bridge.py:7967-8009` | 已实现 busy-id 路径 | 调 `fetch_busy_session_ids()`（`:7985-7987`），不是四轴状态表 |
| 桥 `/healthz.comm` | `u0_http_bridge.py:4380-4426,10116-10128` | 已实现 | `comm_healthz_block` 调 `comm_health.healthz_block()`（`:4426`）；healthz 注入 `payload["comm"]`（`:10119-10121`） |
| comm_health TransportHealth | `modules/模块0_核适配层/comm_health.py:184-250,589-601,773-775` | 已实现（A 轴源） | 四态→TransportHealth 确定性映射（`:237-250`）；`transport_health_map` 纯缓存读（`:589-601`）；`transport_health_view` 包装（`:773-775`） |
| comm_health 采样器 | `comm_health.py:643-692`；`f34_eureka_guard.py:1853-1883,1897-1915`；`kernel_guardian.py:2060-2102,2126-2146` | 部分接线 | 采样器桩 `NotImplementedError`（`comm_health.py:643-664`）；`wire_samplers` 接点（`:672-692`）；F34 接 `f34_to_kernel` 并读 `transport_health_view`；guardian 上报 `guardian_to_kernel`；桥 healthz 注入 `bridge_to_kernel`（`u0_http_bridge.py:4397-4410`） |
| 核 `/session/:id/state` | `modules/模块i_EurekaProkaryon/session/http_api.py:1565-1568`；`execution.py:7367-7377` | 已实现（返回 `sess.frame()`） | `/state` → `app.service.state()`（`:1567`）；`state()` 返回 `sess.frame()`（`:7376-7377`） |
| 核 `/session/:id` 与 `/session/status` | `http_api.py:275-305,1570-1613` | 已实现四轴透出 | `_axis_fields` 仅当源含 `lifecycle` 时产出 `lifecycle/liveness/suspend_kind/terminal_resumable`（`:275-305`）；`/session/status` 调 `_opencode_session_status`（`:1577-1578`）；`/session/:id` 补 `terminal_resumable`（`:1592-1613`） |
| readmodel 四轴 reducer | `modules/模块i_EurekaProkaryon/readmodel/projector.py:109-120,1189-1295,1418-1446` | 已实现 | `session.status` → lifecycle/liveness/suspend_kind（`:1189-1295`）；终态锁存/拒绝回退（`:1263-1272`）；`message.user` 解锁新 run（`:1424-1446`）；`transport` 不落 rm_session（`:110-111`） |
| cherry 四轴消费 | `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useSessionStatusView.ts:8,107-118,209-215` | 已实现（部分贯通） | `lifecycleFromKernelState` 读核 `lifecycle/liveness/suspend_kind/terminal_resumable`；transport 从 `/healthz.comm` 读；主进程 `EurekaAgentService.ts:7117-7128` 调桥 `/api/session/:id/state`；`parseKernelSessionStateData` `:7005-7035` 保留额外键 |
| 模块12 UI 四轴 | `modules/模块12_集群树可视化/src/domain/sessionStatusView.ts:156-240`；`src/view/SessionStatusStrip.tsx:26-68` | 已实现 | `computeSessionStatusView` 消费 lifecycle/liveness/suspendKind/resumable/transport；组件已接 liveness/suspendKind |
| 模块17 双轴/三轴公共 schema | `public/schema/`（全目录） | **缺失** | 无 `anyaforger`/`StateEnvelope`/`axes_shadow`/`transport_health` JSON；无 `public/schema/module17/` 目录；仅设计稿草案 `20261212_...:320-349` |
| 既有相关 schema（非模块17信封） | `public/schema/session/session_lifecycle.schema.json:1-20,81-125`；`session/rm_session_columns.schema.json:1-20,27-99`；`terminal/session_state_view.schema.json:1-5,48-111`；`prokaryon/event_envelope.schema.json:3-7,682-694` | 已落盘 | 四轴 2.0.0；rm 列 1.1.0；state view 1.3.0（optional 6 键）；event_envelope 1.3.0（terminal optional `run_id`） |

## ③ 设计目标对照表（设计文档 → 仓库实际位置）

> 说明：文档存在时间滞后；下表按“文档目标行”对“当前代码事实行”给结论。

| 阶段 / 目标 | 设计目标（文档 file:line） | 仓库实际位置与状态（file:line） | 判定 |
|---|---|---|---|
| Phase0 止血/契约修复 | 设计立项 `:112-114`：watchdog 探树、reclaim 移锁、读路径只观察、state view 暴露 `last_status_reason` | `execution.py:307-332,6654-6820`：reclaim 改为 `interrupted(resumable=true)` 且锁解耦；`execution.py:7367-7377` 读路径默认只观察；`state_axes_shadow` 的 `lease_expired->unknown`（`:107-113`）；`execution.state` 仍是 compat 原帧 | 基本落地（代码级）；未见 Phase0 文档所称全部 cherry 验收证据在此报告范围内独立复算 |
| Phase1 shadow 地基 | Phase1 文档 `:21,44-86`：canonical=核 `sess.frame()`；三轴 additive shadow；模块17 StateEnvelope/Delta 桩 | `state_axes_shadow.py:186-282`；`execution.py:1261-1262,1385-1386`；`state_envelope.py:127-165,303-376`；`test_state_axes_shadow.py` 19 tests、`test_state_envelope_stub.py` 26 tests（本地） | **已实现但未激活**：`EUREKA_STATE_AXES_SHADOW` 默认关且无注入（`state_axes_shadow.py:70-80`；全仓 grep） |
| Phase1 → 父接口消费 | 设计立项 `:100-110`、Phase1 文档 `:180-183`：`get_child_state/subscribe_child_state/await_child_outcome` | `state_envelope.py:387-412` 三函数全部 `NotImplementedError`；全仓生产无 import | **未接线**；`StateDelta` 无 producer、`state_rev` 仅调用方传参（`state_envelope.py:306`） |
| Phase1 → public 契约 | Phase1 文档 `:117-178`：建议 `session_state_view` 增 optional `axes`，U0 白名单加 `axes`，桥映射 `axes_shadow→axes` | `session_state_view.schema.json` 当前 1.3.0 只有 6 个四轴 optional 键（`:48-111`），**无 axes**；`u0_kernel_adapter.py:4007-4015` 无 axes；compat `:5204-5246` 不映射 | **未落盘**（仅草案）；public/** 受保护 |
| Phase2 激活（shadow 三轴/双轴） | 设计立项 `:115-116,133`：三轴判死激活带 kill switch、父接口兼容、UI 消费；Phase1 文档 `:199` 列未闭合项 | shadow `axes_shadow` 仍只算不判（`execution.py:1258-1262`）；`u0_kernel_adapter.py:5204-5246` 丢弃；无 kill switch；`isolation` 恒 attached（`state_axes_shadow.py:125-131`）；`quarantine_requeue` 无生产实现（grep 无模块内实现命中） | **部分落（仅四轴 reducer/API/UI），shadow 双轴激活未落** |
| Phase2 替代线：四轴状态机 reducer | 设计 `20261213_...reducer设计.md:24-33,35-43,45-57,59-68`；组级包 `:21-65`；红队 `:31-57` | `execution.py:1245-1256` 四轴顶层字段；`projector.py:1189-1295` reducer；`http_api.py:275-305,1592-1613` API 透出；`u0_kernel_adapter.py:4007-4015,5231-5246` U0 透传；`useSessionStatusView.ts:107-118` + `sessionStatusView.ts:156-240` UI 消费；schema `session_lifecycle` 2.0.0 | **已实现并部分贯通**；仍存在 residual（模块12 `SessionStatusStrip` 以外的旧 NodeLifecycle/SubagentState 词汇、transport 数据源范围，见组级包 `:93-99` 与接线文档 `:47-52`） |
| Phase2 双轴 A 轴 | `20261212_...连接韧性架构.md:69-103,266-280`：comm_health→TransportHealth；桥 healthz comm；F34/guardian 接采样；UI 双态 | `comm_health.py:237-250,589-601,773-775`；`f34_eureka_guard.py:1853-1883,1897-1915`；`kernel_guardian.py:2060-2102,2126-2146`；`u0_http_bridge.py:4380-4426,10116-10128`；cherry `useSessionStatusView.ts:209-215` + `transportHealthz.ts:47`；`comm_health` 其它通道仍可能未接真实采样器（`comm_health.py:643-664` 桩） | **A 轴已有独立健康链与 UI 消费**；但未接入 `state_envelope.transport_health`（`state_envelope.py:303-357` 无生产调用） |
| Phase2 B 轴 | `20261212_...:105-148`：SessionLifecycle 由核 authoritative，终态仅 run 显式事件 | 实际由四轴 reducer/事件实现：`projector.py:1189-1295`；`execution.py:6762-6808` 等；`state_envelope.py:249-300` 是纯派生辅助但无调用方 | **B 轴逻辑在四轴线已落；在模块17信封线未接** |
| Phase2 schema 落位 | `20261212_...:320-349` 草案 `transport_health.schema.json` / `session_lifecycle.schema.json`；G-3 `:351-360` | `public/schema/` 无 `module17/`；有四轴 `session/session_lifecycle.schema.json` 2.0.0（`:1-20`）与 `session_state_view` 1.3.0（无 axes） | **双轴 schema 未落**；G-3 仍只有草案文本 |
| Phase3 薄策略层 | 设计立项 `:63,68,117`：模块17 `Decision`/`Exemption`/`PaceContract` + executor adapters + `threshold_version`；`:141` 自述未做 | `modules/模块17_anyaforger-system/` 只有 `state_envelope.py`（纯类型/纯函数/桩）；无策略/豁免/起搏实现；`comm_health.THRESHOLD_VERSION`（`comm_health.py:122`）与 kernel config 阈值（`config.py:146-175`）分离 | **未实现** |
| Phase4 写平面独立 | 设计立项 `:65,118,141`：读写分离 + `synchronous=NORMAL` + shard stderr | `event/store.py:452-479` 仍是单连接 WAL + busy_timeout；无 `synchronous=NORMAL`/读写分离开关；`execution.py:349-362` 注释仍保持单连接串行/FULL 语义 | **未实现**（不属模块17当前代码） |
| 模块17 接口被谁消费（现状汇总） | 设计立项 `:100-110`：父 agent 拿信封、U2/6/8/12 适配 | `StateEnvelope`/`StateDelta`/`ChildOutcome`：无生产消费者；`axes_shadow`：核 frame/list_row 产出、U0 丢弃、无其他消费者；四轴顶层字段：`http_api` → U0 → 桥 `/api/session/:id/state` → cherry/module12；`comm`：F34/guardian/桥 healthz → cherry hook | **模块17 信封接口仍为空转契约** |
| 文档自身持续项 | 组级包 `:93-99,112-113,160,185`；红队 `:78-109`；接线文档 `:9-11,47-52` | 组级包自述未闭合：真实运行期活测、模块12 组件接线、transport 数据源；红队残差 R-A/R-rewind 等；接线文档标“分析中”且其 API/UI 缺口在后续代码已部分补齐 | 文档状态需以代码复核，不能直接将旧文档当现状 |

## ④ 缺口与影响面

### 4.1 实现“模块17 真正生产接线”的缺口清单

1. **无生产消费者 / 模块17 不是包**：无任何生产模块 import `state_envelope.py`；目录无 `__init__.py`。即使 `from_frame` 正确，也没有调用方。影响：模块17 只有自测，所有语义不进入运行期。触达：`modules/模块17_anyaforger-system/state_envelope.py`、潜在调用方 `modules/模块0_核适配层/` / 父 agent `task`/`await_child` 路径 / `modules/模块2_状态投影引擎/`（U2 未消费）。
2. **传输层三入口是桩**：`get_child_state` / `subscribe_child_state` / `await_child_outcome` 均 `NotImplementedError`（`state_envelope.py:388-412`）；`StateDelta` 无 producer、无 `state_rev` 单调存储/变更检测；`terminal` 永远 `None`（`:372`）；`await` 超时返回最后完整信封等不变量未实现。影响：父 agent 无法获取/订阅子状态，无法做 `unknown` 有界等待。触达：`state_envelope.py`（非 protected 模块源码）；如需契约落位则触达 `public/schema/**`（protected）。
3. **shadow 开关默认关闭且本仓无启动注入**：`EUREKA_STATE_AXES_SHADOW` 未在 `start_dev.py`、`.eureka/config` 配置（全仓 grep 无启动设置）；只有代码读取。影响：生产核默认 `frame()`/`list_row()` 不含 `axes_shadow`，模块17 `from_frame` 一调用即抛 `ShadowNotAvailable`（`state_envelope.py:325-329`）。触达：`modules/模块i_EurekaProkaryon/session/state_axes_shadow.py`、`start_dev.py`（非 public，但需启动/环境纪律）；若产品配置写入则可能触达 `.eureka/config/**`（需 f29 白名单授权）。
4. **U0 compat 投影丢弃 `axes_shadow`**：`u0_kernel_adapter.py:5204-5246` 白名单无 `axes_shadow/axes`；native 分支未知键检验 `:5004-5010` 会拒绝未知键；`fetch_session_state` native 分支会直接校验 `dict(body)`（`:5499-5512`）。影响：即使打开核 shadow，桥 `/api/session/:id/state` 也看不到；若未来切 native 视图且未加白名单，存在 `TX_UNAVAILABLE`（503）风险。触达：`u0_kernel_adapter.py`（模块源码）；若定义公共读模型字段则 `public/schema/terminal/session_state_view.schema.json`（**protected: public/**，需 s0601/Geass/人类批准）。
5. **无 `StateEnvelope`/双轴公共 schema；三轴 `axes` 未入 `session_state_view`**：`public/schema/` 无 `anyaforger`/`StateEnvelope`/`axes`/`transport_health`；`session_state_view` 1.3.0 的 6 个 optional 键是四轴顶层字段而非 `axes_shadow`；`session_lifecycle` 2.0.0 虽含 `transport` 轴但仍是四轴事件投影契约，不是模块17信封。影响：跨模块契约无唯一真相源；U0/UI/父 agent 不能采用统一 schema 锁定。触达：`public/schema/terminal/session_state_view.schema.json`、`public/schema/session/session_lifecycle.schema.json`、新 `public/schema/module17/*`（均 **protected: public/**；不可直接编辑）。
6. **双轴 A/B 的模块17侧未接线**：`state_envelope.py:303-357` 的 `transport_health_view` 只从参数或 `frame["transport_health..."]` 读取；`comm_health.transport_health_view()` 已在 F34/桥 healthz 使用，但无生产调用把它注入 `from_frame`；`derive_session_lifecycle()` 无生产调用方。影响：模块17 信封的 `transport_health`/`session_lifecycle` 不会真实产生；UI 当前用 `/healthz.comm` + 四轴顶层字段自行组合，存在“双份语义源”风险。触达：`comm_health.py`、`u0_http_bridge.py`、`state_envelope.py`、潜在 consumer；`public/schema/module17`（protected public/**）。
7. **isolation / generation / requeue 数据源缺失**：`state_axes_shadow.py:125-131` `_derive_isolation` 恒 `attached`（注释明确 Phase2 待补）；生产代码无 `quarantine_requeue` 实现（`grep` 模块仅在文档/测试/其他域概念出现）；`last_action.generation` 复用 `fencing_token`，没有独立 `generation/requeue` 事实。影响：`StateEnvelope` 无法真实表达 `isolated/superseded`，无法支撑 `quarantine_requeue` 的父 side 判定。触达：`state_axes_shadow.py`、`execution.py`（需要新增事件/字段时还要 `public/schema/session/**` 或 `prokaryon/event_envelope.schema.json`，protected public/**）。
8. **桥列表/状态接口缺口**：`u0_http_bridge.py:5275-5297` `/api/session` 列表白名单丢弃 `lifecycle/liveness/suspend_kind/terminal_resumable/axes_shadow`；`/api/session/status` 只返回 busy ids（`:7967-8009`）；仅 `/api/session/:id/state` 通过 `fetch_session_state` 透传 6 个四轴 optional 键。影响：需要列表级/批量轴字段的消费者（模块12 集群树、父 agent 等）拿不到四轴/axes；UI 单会话 `/state` 可用但列表不一致。触达：`u0_http_bridge.py`；若要扩公共读模型则 `session_state_view`/列表契约（protected public/**）。
9. **Phase3 薄策略层不存在**：无模块17 `Decision`/`Exemption`/`PaceContract` 实现；阈值仍分在 `comm_health`（`THRESHOLD_VERSION="comm-health/1"`，`comm_health.py:122,149-157`）与 kernel config（`config.py:146-175`）；无统一豁免登记/起搏契约接入 `state_envelope` 或治理层。影响：模块17 仍是“类型+桩”，不是统一防呆策略层；对“真正生产接线”而言，消费方即使接了信封，也没有统一仲裁/处置入口。触达：`modules/模块17_anyaforger-system/`（新增文件）、可能需要 `modules/模块0_核适配层/` / 模块i 配置；若契约化则 public/**。
10. **Phase4 写平面独立未实现**：`event/store.py:452-479` 仍单连接、WAL、无读写分离/NORMAL 配置；`execution.py:349-362` 说明保持单连接串行。影响：虽非模块17信封接线本身，但设计目标中 Phase4 未到，写平面停顿仍是全局风险；与报告范围相关的是没有 `threshold_version`/策略层统一承载。触达：`modules/模块i_EurekaProkaryon/event/store.py`（非 public/非 cherry）；若改为 NORMAL 属契约级耐久裁决，需人类裁决。
11. **测试覆盖缺口（仅供影响判断）**：模块17 仅有本地 stub 测试（26 个），核 shadow 19 个测试（`test_state_axes_shadow.py`）；全仓无 `state_envelope` 与 U0/核 flag=on 的集成测试（检索无其他 import/call）。影响：接线后需要新增跨层契约/集成测试（尤其 axes_shadow→U0→bridge→consumer 与 dual-axis `transport_health` 注入）。触达：`modules/模块17_anyaforger-system/test_state_envelope_stub.py`、`modules/模块0_核适配层/test_u0_compat_state_axes_passthrough.py` 等测试面（非 protected；但执行需遵守 MDLT/测试纪律）。

### 4.2 影响面 / protected 标记

| 路径 | 触达缺口 | protected 标记 |
|---|---|---|
| `public/schema/terminal/session_state_view.schema.json` | 若要透传三轴 `axes` / 扩展信封字段（Phase1 草案 `:117-178`） | **protected: public/**（s0601/Geass + 人类批准；当前只读，未改） |
| `public/schema/session/session_lifecycle.schema.json` | 四轴语义已 2.0.0；若双轴/信封统一或修订需变更 | **protected: public/** |
| `public/schema/session/rm_session_columns.schema.json` / `rm_terminal_columns.schema.json` / `public/schema/prokaryon/event_envelope.schema.json` | 若新增 requeue/generation/信封事件字段会影响这些契约 | **protected: public/** |
| `public/schema/module17/*`（尚不存在） | 双轴/`transport_health`/`StateEnvelope` 契约落位（G-3 未决） | **protected: public/**（新建公共契约仍须 s0601） |
| `modules/模块17_anyaforger-system/state_envelope.py` | 传输桩、消费接线、双轴注入、isolation/terminal 语义补全 | 非 protected（模块源码；但属模块17策略/契约层） |
| `modules/模块i_EurekaProkaryon/session/state_axes_shadow.py` / `execution.py` / `config.py` | shadow 开关/输出、isolation/requeue、阈值/策略配合 | 非 protected（模块i 源码） |
| `modules/模块0_核适配层/u0_kernel_adapter.py` / `u0_http_bridge.py` / `comm_health.py` | compat/native 透传 `axes`、列表/状态字段、comm→信封注入 | 非 protected（模块0 源码） |
| `cherry-studio-v1.9/src/renderer/.../useSessionStatusView.ts` / 其调用组件（如 `AgentSessionMessages.tsx`） | 若 UI 改消费 `StateEnvelope`/双轴字段或新增展示字段 | **protected: cherry/**（S5 受控定向写面，逐文件授权见 §4.2.1 `cherry-write-surface.md`；本报告未改） |
| `.eureka/**` | 本缺口不需直接写；若把模块17产品侧四锚/锚点记录落盘，需走 `.eureka/specs/**` 或 Homura 锚点流程 | **protected/受控: .eureka/**（白名单外只读；正式锚点归 Homura） |
| `test_reports/anyaforger_audit/A_core.md` | 本报告唯一写入 | 允许（任务授权路径） |

## ⑤ 不确定项

1. **运行期是否有人工/外部注入 `EUREKA_STATE_AXES_SHADOW=1`**：静态全仓检索未发现 `start_dev.py` 或配置文件设置；但未探测正在运行的进程环境。若外部已注入，核 `frame/list_row` 会多出 `axes_shadow`，但 U0 compat 仍丢弃（结论不变）。
2. **`comm_health` 五通道采样器真实接线完整性**：代码能确认 F34 接 `f34_to_kernel`、guardian 上报 `guardian_to_kernel`、桥 healthz 注入 `bridge_to_kernel`；其余 canonical 通道（`cherry_to_bridge` / `sse` 等）是否有生产采样器未逐一实跑核实（`comm_health.py:643-664` 仍提供桩，`unwired_channels` 可观测 `:695-698`）。
3. **模块17 未来消费者归属未定**：文档说父 agent/U2/U6/8/12（设计立项 `:100-110`），但仓库无生产调用/适配；究竟是 U2 还是 `task`/`await_child` 直接调用 `StateEnvelope`，本次无法由代码确认。
4. **`StateEnvelope` 的 `terminal` 字段语义**：当前 `from_frame` 永远 `terminal=None`（`state_envelope.py:372`），依赖 `detail_ref` 下钻；若父 agent 期望完整 terminal 对象，需另立契约/接线，不能从当前代码推断。
5. **双轴 vs 四轴命名冲突的运行时消费方**：U0/contract 1.3.0 的 `lifecycle/liveness` 是四轴值域；shadow `axes_shadow.lifecycle/liveness` 是三轴值域。若后续有人把 `axes_shadow` 直接扁平合并到 `session_state_view`，会与现有四轴字段冲突；本次未发现现有冲突（因为 `axes_shadow` 当前被丢弃）。
6. **文档滞后**：`20261213_模块17_状态机联动点与接线改造.md` 标“分析中”且部分结论（API/UI 未透出）已被后续代码实现；本报告以当前源码为准，文档只用于目标/残留对照。
7. **未做 live/MDLT 验证**：本报告是静态只读勘察，未运行测试、未起实例、未验证真实 `/state` 响应中是否含 `axes_shadow`（受开关默认关影响）。

---

### 关键证据速查（file:line）

- 模块17 桩/无生产 import：`modules/模块17_anyaforger-system/state_envelope.py:127-165,303-412`；`test_state_envelope_stub.py:23`；全仓检索仅自身/文档；`comm_health.py:593` 仅注释。
- shadow 开关与计算：`modules/模块i_EurekaProkaryon/session/state_axes_shadow.py:40,70-80,83-282`；`execution.py:1258-1279,1384-1386`；全仓 `EUREKA_STATE_AXES_SHADOW` 无启动注入。
- 核租约/存活/终态：`execution.py:338-397,3503-3884,3921-4159,6654-6808`；`config.py:146-175,251-259,285-304`。
- U0 丢弃 axes_shadow / 白名单：`u0_kernel_adapter.py:4007-4015,5004-5053,5173-5250,5473-5514`。
- comm/双轴/桥：`comm_health.py:184-250,589-601,643-692,773-775`；`f34_eureka_guard.py:1853-1883,1897-1915`；`kernel_guardian.py:2060-2102,2126-2146`；`u0_http_bridge.py:4380-4426,5275-5297,7967-8009,9380-9415,10116-10128`。
- 四轴现有生产链：`execution.py:1245-1256`；`projector.py:109-120,1189-1295,1418-1446`；`http_api.py:275-305,1565-1613`；`useSessionStatusView.ts:8,107-118,209-215`；`sessionStatusView.ts:156-240`。
- 契约：`public/schema/terminal/session_state_view.schema.json:1-5,48-111`（1.3.0 无 axes）；`session/session_lifecycle.schema.json:1-20,81-125`（2.0.0 四轴）；`session/rm_session_columns.schema.json:1-20,27-99`（1.1.0）；`prokaryon/event_envelope.schema.json:3-7,682-694`（1.3.0）；无 `public/schema/module17/`。
