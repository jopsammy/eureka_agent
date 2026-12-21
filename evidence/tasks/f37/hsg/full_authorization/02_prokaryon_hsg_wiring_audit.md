# Prokaryon / Homura's Gun 生产接线审计

> 日期：2026-11-19  
> 角色：lelouch/Zero 全面授权支线 · Prokaryon/HSG 只读审计叶  
> 唯一文件写面：本报告。未修改模块0、模块i、模块13、Cherry、IDE、`public/`、`.eureka/`、`.anchors/`、四锚或 `current-note.md`；未重启/终止共享进程；未向 Prokaryon 发真实 session/prompt/model 回合；未跑 live/测试。报告落盘后按 G0 叶节点责任提交了一笔 GN-004 观察事务（详见 §10），并触发一次 U0 `pre_closure` 观察；该治理事务是本轮唯一非 GET 运行期副作用。  
> 判定边界：端点“接线”只表示源码/route/consumer 链存在，不等价于当前部署已执行；历史 live 证据不替代本次当前实例观测。本文不宣称任何闭合。

## 0. 审计基线

已逐份读取以下四锚与同族 note 原文：

- `.trae/specs/f37-homura-s-gun/{spec,topology,tasks,checklist,note}.md`
- `.trae/specs/f37-anchor-discovery/{spec,topology,tasks,checklist,note}.md`
- 根 `current-note.md` 中最新 F701、f37 与核接线状态段

相关冻结判据：

- f37 四边界（session start/resume、pre-closure、pre-high-risk）由模块0观察器触发；push 卡由模块13 `signal_api.push` 生成；模块0不重算 fold。历史 S5 evidence 是 12/12 测试、6/6 红绿与私桥/mock 核集成；2026-11-04 有共享 bridge + offset 37 的四边界真实 dev 记录。
- f37-anchor-discovery 的 public `ChangeRecord` / `AnchorRecord` / `PendingCandidate` / `InjectionSegment` / `ShardManifest` 已于 2026-11-13 落 `public/schema/anchor/`；LAND-GN004 R2 与人类 [V] 已接受带残差，但四锚仍列有 A-B07 `UNDECIDABLE`、C-AD-13 `PARTIAL`、C-AD-16 `PARTIAL`、通道 B 仅最小 MDLT 等残余，不作全包闭合。
- UI README 标记 V3.2（2026-11-18）；`anchor-header/v2`、`relations[]`、44 篇迁移与 V2b 仍未闭合，本报告不把它们当成已批准契约。

状态取值：`已接线` = 源码有明确 producer→consumer；`只读存在` = 有读端点/库，但没有生产消费者；`未接线` = consumer、数据源或 route 缺失；`当前不可判定` = 本轮观测面或运行前置不足。带“静态”表示本轮没有触发生产写操作或真实模型回合。

### 0.1 对端假设与观测面（只读探测模式）

| 可证伪假设 | 观测面 / 参照基线 | 本轮结果 |
|---|---|---|
| H1：Prokaryon 本身声明了 HSG discovery/push/pull/closure-preflight HTTP route | `session/http_api.py` 路由表 + F701 `wire/MANIFEST.json` 17 route owner；与 U0 bridge route 表对照 | **静态证伪**：Prokaryon manifest 无 HSG route；HSG endpoints 在 U0 8770，closure gate 在 module14 CUI |
| H2：Prokaryon durable `tool.result` 会进入 D2 变更消费者 | Prokaryon `ExecutionService._append_tool` 的事实 event shape vs U0 `_map_v1_event` 与 D2 `KERNEL_CHANGE_TYPES`/`FILE_EVENT_OPS`；对照当前 `/healthz.anchorD2` | **静态证伪 + runtime 残差一致**：`tool.result` 未映射到 D2 接受词表；当前 `ingested=0,rows=0`，但本轮没有触发文件写，运行期因果未作红证 |
| H3：U0 四边界 push 使用生产 anchor 数据，而非空叶 | `u0_http_bridge.run_bridge` 的实际 `configure` 参数 + `_get_leaf_provider` 缺省；对照 2026-11-04 live 四卡记录 | **静态证伪**：生产 composition 未设置 leaf provider；历史真实四卡亦是 `leaves=()` 的 OK 空卡 |
| H4：V3.2 UI 从 Prokaryon/U0 runtime 读 snapshot | HsgEntry/`constellation.js` URL 与 `ui/real_snapshot.py` source；对照当前 8779 `/api/summary` | **静态证伪**：snapshot 由本地 H-14 文档 producer 生成；UI 调 8779，不调 23336/8770 |
| H5：CUI closure gate 已消费 HSG D2 pending | 全仓 `set_closure_pending_provider` / `closure_preflight` caller scan + B-HOM-01 wiring record | **静态证伪**：gate 接入 CUI checkpoint，但 pending provider 只有定义、无生产注册；不能算 HSG preflight 接线 |

三选一安全不变量采用“显式失败关闭或独立对账”，不以空响应证明无锚点。本轮未结构性触发 Prokaryon 写/拒绝、未打 refresh POST、未跑模型，因此上述静态发现不伪装成红先证或生产故障复现；有关运行行为仍按矩阵四态标记。

## 1. 端点矩阵

| 端点 / 方法 | 生产 owner | 当前 port | 调用方 | 返回契约 / 实际形状 | 证据 | 状态 |
|---|---|---:|---|---|---|---|
| `GET /api/health` | Prokaryon `session/http_api.py` | 23336 | U0 strict-backend 探活；当前 bridge 的 base 也指向 23336 | `/healthz` 指标块 + `healthy` 投影；本轮 `200`, `ready=true`, 一片存活 | `modules/模块i_EurekaProkaryon/session/http_api.py:354-356,563-588`; `modules/模块0_核适配层/u0_kernel_adapter.py:276-287,894-923`; 当前 GET 记录 §5 | 已接线；backend 身份配置不一致 |
| `GET /healthz` | Prokaryon `session/http_api.py` / `ExecutionService.healthz` | 23336 | Prokaryon 运维与 F701 `wire/u0_client.healthz` | `{ok,role,ready,pool,counters,instance}`；本轮 `200`, ready | `modules/模块i_EurekaProkaryon/session/http_api.py:357-359,550-561`; `modules/模块i_EurekaProkaryon/session/router.py:1180-1222`; `modules/模块i_EurekaProkaryon/wire/MANIFEST.json:14-22`; 当前 GET 记录 §5 | 已接线 |
| `POST /session` | Prokaryon execution API | 23336 | U0 `create_session`; HSG start observer 在 bridge 创建会话成功后调用 | 新 session 投影 `id/session_id/...`；201/200 或 typed 4xx/5xx | `modules/模块i_EurekaProkaryon/session/http_api.py:383-387`; `modules/模块0_核适配层/u0_kernel_adapter.py:1159-1209`; `modules/模块0_核适配层/u0_http_bridge.py:5214-5235`; `modules/模块i_EurekaProkaryon/wire/MANIFEST.json:25-33` | 已接线（本轮未 POST） |
| `POST /session/{id}/prompt` / `POST /session/{id}/prompt_async` | Prokaryon execution API | 23336 | U0 `send_prompt` 调 `prompt_async`; bridge 先调用 `prepare_prompt` | Prokaryon 原生 202/错误体；opencode 兼容 async alias 成功 204 | `modules/模块i_EurekaProkaryon/session/http_api.py:395-409`; `modules/模块0_核适配层/u0_kernel_adapter.py:1217-1261`; `modules/模块0_核适配层/u0_http_bridge.py:5267-5317`; `modules/模块i_EurekaProkaryon/wire/MANIFEST.json:47-55` | 已接线（HSG 注入受空数据源限制） |
| `GET /session/status` / `GET /session/{id}/state` | Prokaryon session router | 23336 | U0 busy/session-state readback | busy map 或 session 状态对象；本轮 `/session/status` 返回 `{}` | `modules/模块i_EurekaProkaryon/session/http_api.py:443-459`; `modules/模块0_核适配层/u0_kernel_adapter.py:1821-1843,4371`; 当前 GET 记录 §5 | 已接线 |
| `GET /session/{id}/message` | Prokaryon message read API | 23336 | U0 `fetch_session_messages`、Cherry 历史消息 read path | Prokaryon `{session_id,messages,next_cursor}` 对象；U0 有真实字段投影成 legacy message list | `modules/模块i_EurekaProkaryon/session/http_api.py:460-465`; `modules/模块0_核适配层/u0_kernel_adapter.py:1603-1609,1730`; `modules/模块i_EurekaProkaryon/wire/MANIFEST.json:80-88` | 已接线（本轮只查 health/status） |
| `GET /session` | Prokaryon paged list | 23336 | U0 session list / `/api/session/children` 派生 | `{sessions:[...],next_cursor}`；U0 children 按 `parentID` 派生，不是 Prokaryon HSG API | `modules/模块i_EurekaProkaryon/session/http_api.py:466-471`; `modules/模块0_核适配层/u0_gb2_endpoints.py:15-17`; `modules/模块0_核适配层/u0_http_bridge.py:4954-4966` | 已接线（children 为 bridge 派生） |
| `GET /api/event` SSE | Prokaryon durable event API | 23336 | U0 SSE pump / `subscribe_events`; bridge 投入有界 governance queue | Durable `{id,type,data}` 事件；U0 归一 `properties→data` 并只映射列入白名单的 V1 类型 | `modules/模块i_EurekaProkaryon/session/http_api.py:472-478`; `modules/模块0_核适配层/u0_kernel_adapter.py:2114-2209,2863-2940`; `modules/模块0_核适配层/u0_http_bridge.py:7303-7310`; `modules/模块i_EurekaProkaryon/wire/MANIFEST.json:179-187` | 已接线（通用 SSE；HSG D2 子链未接通） |
| Prokaryon `tool.call` / `tool.result` → HSG D2 | Prokaryon `ExecutionService` event writer | 23336 → U0 8770 consumer | U0 `_consume_governance_event` → `u0_anchor_d2.observe_kernel_event` | Prokaryon result 载 `name/ok/content/error_code`；D2 当前识别 `session.next.tool.success`、`message.part.updated`、显式 `*.change`/`file.*`，不识别 Prokaryon `tool.result` | `modules/模块i_EurekaProkaryon/session/execution.py:918-954`; `modules/模块0_核适配层/u0_kernel_adapter.py:2863-2940`; `modules/模块0_核适配层/u0_anchor_d2.py:891-905,1039-1132`; 当前 `GET /healthz.anchorD2` | 未接线 |
| `POST /permission/{requestID}/reply`, `POST /question/{requestID}/reply` | Prokaryon 明确无 reply 能力 | 23336 | U0 adapter reply API | Prokaryon 显式 501 `EUREKA_CAPABILITY_MISSING`，不得假装成功 | `modules/模块i_EurekaProkaryon/session/http_api.py:360-366,590-600`; `modules/模块0_核适配层/u0_kernel_adapter.py:1275-1307,1332-1371` | 未接线 |
| `POST /api/governance/submit`（不是 Prokaryon 核 route） | U0 bridge + 模块3 governance consumer | 8770 | Prokaryon `builtin_tools._run_governance_submit`；也供 Cherry / agent 工具 | governance transaction status；bridge 在提交前附 `hsg_signal`，终态 wait 也保留 | `modules/模块i_EurekaProkaryon/session/builtin_tools.py:750-832`; `modules/模块0_核适配层/u0_http_bridge.py:6264-6327` | 已接线（本轮 GN-004 观察事务调用一次；未 POST Prokaryon session/prompt） |
| `GET /api/hsg/signal/latest?session_id=` | U0 bridge | 8770 | 仅 probes / 调试；HsgEntry 无此 fetch | `{session_id,card}`；卡为模块13 `PushCard.to_dict()`，不是 public `signal/v1` envelope | `modules/模块0_核适配层/u0_http_bridge.py:4937-4941,6559-6565`; `modules/模块13_Homura-s-gun锚点契约/signal_api/push.py:86-131`; 本轮 GET/历史 `s5_wiring` | 只读存在 |
| `GET /api/hsg/signal/log?limit=` | U0 bridge | 8770 | 仅 probes / 调试；HsgEntry 无此 fetch | 有界进程内 boundary log；当前 GET `entries=[]` | `modules/模块0_核适配层/u0_http_bridge.py:4937-4941,6566-6575`; 当前 GET 记录 §5; `test_reports/f37/hsg/s5_wiring/evidence_index.md` | 只读存在 |
| `GET /api/hsg/header/context?session_id=&scope=` | U0 bridge / HSG D2 reader | 8770 | 仅诊断读取；实际 prompt splice 在 `prepare_prompt` | `{session_id,context:{policy,segment,source,reason,degraded,...}}`; 当前 `scope=""`, `reason=d2_empty`, `degraded=true` | `modules/模块0_核适配层/u0_http_bridge.py:4940-4941,6577-6594`; `modules/模块0_核适配层/u0_hsg_signal.py:708-915`; 当前 GET 记录 §5 | 只读存在 |
| `GET /api/hsg/anchor?session_id=` | U0 bridge handler（不是 Prokaryon route） | 8770 | 无已接线 UI consumer；GB2 probe only | 当前稳定失败体 `503 {error.code:hsg_not_ready,status:on_hold_hsg}`；无空对象假成功 | `modules/模块0_核适配层/u0_http_bridge.py:4954-4967,6619-6661`; `modules/模块0_核适配层/u0_gb2_endpoints.py:48-55`; 本轮 GET 记录 §5 | 未接线 |
| `signal_api.push` | 模块13 library；U0 `u0_hsg_signal` 是唯一 production caller | 进程内；经 U0 SSE / prompt | 四边界 observer | `PushCard`；当前 production composition 不传 `leaf_provider`，默认 `()`，故单行 OK 空卡 | `modules/模块0_核适配层/u0_hsg_signal.py:57-75,109-133,168-226`; `modules/模块0_核适配层/u0_http_bridge.py:8422-8430`; `test_reports/f37/hsg/s5_wiring/production_callers.json` | 已接线（空数据源） |
| `SignalService.pull` / `anchor_view` | 模块13 library | 进程内；无 HTTP port | 未发现生产 caller | `ViewGraph` 五类×depth；仅库函数与测试，无生产 service instance / Prokaryon route | `modules/模块13_Homura-s-gun锚点契约/signal_api/service.py:1-6,30-42,94-114`; `signal_api/pull.py:1-13,47-97`; caller scan `s5_wiring/production_callers.json` | 未接线 |
| `u0_anchor_index` + `u0_injection_formatter.build_segment` | 模块0 libraries | 无 port | 未发现 production composition/root consumer | public `AnchorRecord` / `InjectionSegment` schema shape；当前 D2 独立 memory index，不调用该 formatter | `modules/模块0_核适配层/u0_anchor_index.py:1-15,69-72`; `u0_injection_formatter.py:254-313`; `u0_anchor_d2.py:458-504,646-695` | 未接线 |
| CUI `TrackARuntime.closure_preflight` / `CuiRuntime.checkpoint()` | 模块14 CUI runtime/host | 进程内；无 HTTP port | CUI checkpoint caller；未发现 Prokaryon/U0 D2 pending provider caller | Gate result `ALLOWED/REJECTED/PENDING_ARBITRATION`；deny → `CUI-E-403`; current host provider default `None` | `modules/模块14_崔判官系统/cui/compat.py:68-131,371-422`; `cui/core/runtime.py:452-487,1110-1134`; `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP08/B_HOM_01_WIRING.md:11-31` | 只读存在（CUI 内接线；未接 HSG pending） |
| `GET /api/summary`, `GET /api/refresh`, `POST /api/refresh` | 模块13 `ui/serve.py` | 8779 | `HsgEntry` summary/trigger; `constellation.js` refresh button | `hsg-summary/v1`; refresh job (`running/ok/refused/timeout/failed`); POST 会运行本地 producer | `modules/模块13_Homura-s-gun锚点契约/ui/serve.py:45-53,91-120,374-420`; `ui/react/src/components/HsgEntry.tsx:32-37,119-145`; `ui/src/constellation.js:2192-2318`; 本轮 GET 记录 §5 | 已接线（独立静态管线） |
| `hsg:*` iframe `postMessage` → IDE `requestJump` | Cherry HsgEntry / module8 `idePanelStore` | iframe 8779 → Cherry renderer（23333） | 点击“阅读卷宗” | `hsg:open-document(path,anchor_id)` / result；host 调 `requestJump({path,source:'anchor_doc'})` | `ui/README.md:177-194`; `cherry-studio-v1.9/.../HsgEntry.tsx:22-45`; `modules/模块8_IDE协同面/src/idePanelStore.ts:51-57,864-882` | 已接线（代码）；当前 live 不可判定 |

Prokaryon 路由 inventory 的 F701 证据为 17 个本模块 HTTP route + 2 个 `route_owner=opencode-core` 的 permission/question consumer adaptation；manifest 没有 HSG route。证据：`modules/模块i_EurekaProkaryon/wire/MANIFEST.json`、`test_reports/f701_eureka_prokaryon/full/build_c/manifest_check.json`（17/17 route match、19 个 manifest id、0 mismatch）。

## 2. 数据流图：事实与推断

### 事实（源码/证据直接支持）

```text
Prokaryon Agent（含 Homura agent）
  ├─ builtin write/read：代码权限矩阵；Homura write 只准 .anchors/** / .eureka/.anchors/**
  ├─ builtin governance_submit
  │    └─ HTTP POST U0 bridge :8770/api/governance/submit
  │         ├─ u0_hsg_signal.on_governance_submit（GN-004→pre_closure；contract→pre_high_risk）
  │         ├─ governance_submit → U1/U2 / governance transaction consumer
  │         └─ response.hsg_signal + U0 SSE publish；prompt 下次仅注入 non-OK 卡
  └─ session execution
       ├─ Prokaryon event truth：tool.call → tool.result（含 ok/error_code）
       └─ GET :23336/api/event SSE
            └─ U0 adapter normalize/map → bridge event queue
                 ├─ feed_kernel_event：仅识别治理/plan-step 语义，再按既有规则触发 U1/U2
                 ├─ HSG observe_kernel_event：session.created / permission.*.asked
                 └─ D2 observe_kernel_event：ChangeRecord/header capture

U0 HSG signal path
  └─ signal_api.push(boundary, leaves)
       ├─ production configure 只给 publisher，未给 leaf_provider
       ├─ leaf_provider 默认 () → PushCard 单行 OK
       └─ publisher → SSE /api/hsg/signal/log/latest；非 OK 卡才入下一轮 prompt

UI path（独立于上面 Prokaryon/D2 path）
  H-14 44 task documents + classification.json
    → ui/real_snapshot.py
    → ui/data/real_snapshot.json
    → ui/serve.py :8779 GET /api/summary + static snapshot
    → Cherry @eureka/hsg-ui HsgEntry iframe
    → hsg:open-document → Cherry HsgEntry → idePanelStore.requestJump
```

### 推断（由上述事实组合；不是闭合结论）

- Homura 的 Prokaryon `tool.result` 目前不会变成 D2 `ChangeRecord`：Prokaryon 产 `tool.call/tool.result`，U0 仅映射明确的 OpenCode V1 event types，其余透传；D2 的 recognized set 不含这两种 Prokaryon type。运行时 `anchorD2.events_seen=2, ingested=0, rows=0` 与此相符，但两条事件不是本审计注入，故不能把这三个值解释为产品故障已完整复现。
- `U1/U2` 现有治理消费不是 Prokaryon 全事件账本镜像，也没有被证明消费 HSG `PendingCandidate`。Prokaryon 的 `event/`、Eureka U1、CUI journal 与 module13 fold 是不同的数据所有者；当前没有共享的生产级 join/水位把它们串成一条 HSG 真相链。
- HSG prompt header 是 D2 rows 的只读文字投影；它不等于 `InjectionSegment` public contract，也不经 module13 fold。实时 UI 则来自另一条 44 文档静态 snapshot 管线。
- 因而当前可确认的是“四边界观察卡的局部接线”与“Prokaryon 通用 session/event APIs 接入 U0”；不能推出 Homura capture→持久 discovery→closure gate→fold/push→Cherry UI 已贯通。

## 3. 建设/消费缺口与错误反馈

### 已建设但未被 HSG 生产链消费

| 资产 | 现状 / 证据 | 消费缺口 |
|---|---|---|
| Prokaryon `tool.call/tool.result` durable events | `session/execution.py:918-954` 记录调用与 `ok/error_code` 结果；`GET /api/event` 存在 | D2 不识别 `tool.result`，无 call/result pairing→ChangeRecord；bridge 运行时 D2 rows=0 |
| `u0_anchor_index` SQLite shards / MMR | 持久索引实现已落 | 全模块 production grep 未见实例化/调用；D2 用自己的内存 `AnchorIndex`，两者没有连接 |
| `u0_injection_formatter.build_segment` | 读 public `InjectionSegment` schema 并校验 complete/partial/watermark/truncation | 无 production caller；HSG prompt path 使用字符串 `header_context` |
| `public/schema/anchor/{pending_candidate,anchor_record,change_record,injection_segment,shard_manifest}.schema.json` | 1.0.0 已落地 | Prokaryon endpoints/事件没有以这些 schema 作为消费验证；D2 仅在 candidate/index rows 局部调用 schema validator |
| module13 `anchor_view` / `SignalService.pull` | 库/API 函数存在 | 无生产 instance、无 bridge/Prokaryon GET pull route、HsgEntry 不调用 |
| CUI B-HOM-01 closure gate | `runtime.checkpoint()` 首行调用 closure gate，F40/独立证据存在 | `set_closure_pending_provider` 全仓无生产调用方；module0 D2 PendingStore 未注入；不是 Prokaryon `/session` 或 HSG UI 的 closure preflight |
| U0 HSG `GET /api/hsg/signal/log/latest/header/context` | bridge routes 与 handlers 存在 | 当前 HsgEntry 只请求 `8779/api/summary`；页面没有读 8770 HSG routes |
| U0 `GET /api/hsg/anchor` | handler 与结构化错误码存在 | `anchor_snapshot` 不存在，当前 GET 503 `hsg_not_ready`；不是 Prokaryon route |

### 已消费但没有当前 Prokaryon×HSG live 证据

- U0→Prokaryon `/session`, `/prompt_async`, `/state`, `/message`, `/api/event` 有 adapter/source 和 F701 route manifest；本审计只 GET health/status，没有发 session/prompt、没有跑真实模型回合。
- f37 2026-11-04 四边界 live 是有效历史证据：当时 bridge 8770 PID 23416 指向 kernel 4096 PID 25096、offset 37；四边界各触发一次且卡片有 `meaning/action`。它不覆盖当前 bridge 的 Prokaryon backend identity，也不覆盖 2026-11-16 新增 D2 接线。
- f37 `s5_wiring` 12/12、6/6 RED/GREEN 集成用 mock 核；该证据验证 HSG observer/push contract，不验证 Prokaryon native `tool.result`→D2。
- HSG IDE protocol 的静态 sender/handler/store 调用齐备，但 current Cherry `:23333` GET health/status timeout；README 也明确 IDE live jump `UNDECIDABLE`。本审计不推断 live 成功或失败。

### 拒绝 / 错误反馈链

1. Prokaryon `read/write` 按执行上下文中的 agent 做代码级拒绝，返回 `{ok:false,error_code,name,content.detail?}`；`ExecutionService` 把它写成 durable `tool.result`，再把 `{ok,content,error_code}` 交给模型下一轮。Homura 当前 read/write allowlist 都只含 `.anchors/**` 与 `.eureka/.anchors/**`，不能经 Prokaryon `read` 读取 H-14 的 `test_reports/f37/hsg/h14/documents/**`，也不能在该路径正式化 header。证据：`modules/模块i_EurekaProkaryon/session/builtin_tools.py:418-480,750-778,835-878`。
2. Prokaryon permission/question reply 以 HTTP 501 `EUREKA_CAPABILITY_MISSING` 显式拒绝。当前 bridge runtime 的 `kernel_backend={backend:opencode,strict:false}`，所以 U0 不走 strict 本地 501 code path，而会把上游 501 包进 `PermissionReplyError`；通用 `error_status()` 将此类映射成 502，`_error_payload()` 没有稳定 `error.code`。实际态下 machine-readable refusal chain 未闭合。
3. 若显式启用 `backend=prokaryon`，U0 adapter 会在网络前 fail-closed，带 `error_code=EUREKA_CAPABILITY_MISSING` 并以 501 返回；但当前 sidecar/healthz 没有证明启用该 strict mode。不能把代码中存在的 strict 分支当作部署事实。
4. HSG push/import/publisher 出错会落到进程内 `errors()`/日志；prompt 捕获异常后原文继续发送，错误卡不注入。当前 `/api/hsg/signal/log` 只读 boundary entries，不暴露 HSG errors。故 observer 错误对 UI/agent 的可行动反馈没有端点。
5. `/api/hsg/anchor` 当前以 503 `hsg_not_ready` 失败关闭；这是本轮可验证的清晰错误语义，但没有 snapshot 数据消费者。
6. UI refresh server 能呈现 `refused/timeout/failed` 状态并检查 producer 输出快照；这只覆盖本地 snapshot producer，不代表 Prokaryon/HSG 数据事件的错误已贯通 UI。

## 4. V3.2 剩余生产按钮

| 按钮 / 流程 | 当前接线 | 缺口与状态 |
|---|---|---|
| 星轨入口 `HsgButton` | Cherry `AgentNavbar` 挂 `HsgEntry`；`madokaEnabled===true` 才显示；通过 `GET 127.0.0.1:8779/api/summary` 取待看数并打开 iframe | 固定 8779、serve.py 需另行运行；生产端口发现/打包内页面未做。当前 8779 API 可读，但 Cherry 23333 不可观测，入口 live 当前不可判定 |
| 刷新 | UI `POST /api/refresh` 单飞执行 `ui/real_snapshot.py --quiet`；exit 0 后重新校验 schema/generated_at；当前只读 `GET /api/refresh` 返回 204（无任务） | 这是 H-14 本地文件重新扫描，不触发 Prokaryon/U0/D2/U1/U2 更新；本审计未调用 POST，实际刷新按钮行为未验证 |
| 统计 | `renderStats()` 本地读取 `real_snapshot.json` 与 demo relations 计算项目状态、结构、关系、来源、关键簇 | 无 Prokaryon/U0 runtime statistics consumer；44/32/11/1 反映 snapshot as-of，不是当前 HSG 运行态 |
| 阅读卷宗 → IDE | 页面对 `document_ref` 发 GET 读文档；`hsg:open-document` → Cherry `HsgEntry` → `idePanelStore.isHostActive()` / `requestJump({source:'anchor_doc'})` | 源码静态链完整；当前 Cherry 未响应、README 标 live jump `UNDECIDABLE`；IDE live 成功不可判定 |
| 样例关系替换为真实关系 | V3.2 从 `relations_demo.json` 读 10 条 `demo:true` 关系；真实 anchor↔anchor relation count=0 | 44 篇机械头没有真实 `relations[]`；V2b 及 relations contract 未批准/未闭合。本批不增字段、不改 44 文档、不把样例改标真实 |

V3.2 的页面数据来源事实：`ui/real_snapshot.py` 默认扫描 H-14 44 文档与 classification，生成 `hsg-real-snapshot/v1`；`ui/serve.py` 只从该快照读 `/api/summary`，刷新也是本地 producer。HSG UI 与 Prokaryon 的关系当前是并列挂载，不是同一数据源。

## 5. 最小生产接线波次（建议；本轮不实施）

| 波次 | 文件写面 / owner 建议 | 共享面影响 | 串并行 | 失败回退 | 机器验收判据 |
|---|---|---|---|---|---|
| W0 · 事件/契约基线冻结 | 先由 f37/Prokaryon owner 对齐 `ChangeRecord.source`、Prokaryon `tool.call/tool.result` 语义、`hsg-real-snapshot/v1`、bridge HSG response；若需公共 schema，唯一写者走 s0601→人类→Geass；本报告不改 `public/` | 影响 U0、module13、CUI、Prokaryon event/readmodel 与 Cherry consumer；不得靠私有形状默契衔接 | 必须先于 W1；其余暂停共享 payload 写入 | 维持现有 `d2_empty`/UI snapshot 只读；不输出“确认无锚点” | 合法/非法载荷双通过/双拒绝；字段来源、版本、错误码、消费者/回退全部有唯一 contract ref；V2b 仍不启动 |
| W1 · Prokaryon event→D2 adapter | 模块0 owner：`u0_kernel_adapter.py` / `u0_anchor_d2.py` / `u0_http_bridge.py`；把 Prokaryon `tool.call` 与 `tool.result` 按 `tool_call_id` 配对，识别成功写、失败写、read/write、delete/rename；不改 Prokaryon ledger 语义 | 运行于共享 bridge 8770 + kernel base 23336；不重启核/桥，先用 adapter/fixture 验证；所有读取/事件来源须使用当前 runtime sidecar，不能拿 stale `runtime_ports.json` 作端口真值 | source map 与 D2 单文件测试可在不共享写面时并行；bridge compose/部署接线串行 | `EUREKA_ANCHOR_D2=0` 或 `set_wired(false)`；未识别/未配对事件标 `UNDECIDABLE/DEGRADED`，不制造 absence | Write-success produces one schema-valid ChangeRecord/AnchorRecord；failed write produces none；duplicate/replay idempotent；delete before_hash、rename from、oversize/unreadable 明确；`wire_status.ingested` 对 accepted count 可对账 |
| W2 · index/pending/closure/fold/push | 模块0：将 `u0_anchor_d2` 候选送入持久 `u0_anchor_index` / `u0_injection_formatter`；模块14 host owner：给 CUI closure gate 注入 pending provider；module13 owner：把可信 AnchorRecord 转为 `AnchorLeaf` 并调用既有 fold/push；不得在模块0重写 fold | 触及 D2/HTM1、CUI checkpoint、U1 single-writer、U2 projection；pending 不能直接 `SUPPORTED`，Homura 仍是 formalization owner；任何新增共享字段走 W0 contract | W1 后串行确认 source/watermark；disjoint unit tests 可以并行，但基线/组级契约须先统一 | queue unavailable/provider exception/quarantine → fail closed (`REJECTED`/`PENDING_ARBITRATION`)；索引可重建但旧完整代保留；push 失败原 prompt 不变且观测错误可查询 | PendingCandidate JSONL append-only/redelivery idempotent；preflight 读同一 pending source 并拒绝 closure-relevant null/true；fresh+no pending 才允许；U1→U2 replay 与 fold root 一致；signal payload 按 public schema 校验；4 boundary non-OK 仅在真实数据条件出现 |
| W3 · UI/IDE 生产消费 | module13：确定性 snapshot consumer/summary；Cherry 集成叶（按 `cherry-write-surface.md` 逐文件 token）改 `HsgEntry/HsgButton/hsgHost`；module8 IDE host 已有 `requestJump` | 新 U0 snapshot/refresh route 属共享 API；Cherry iframe port/launcher、23333、8779 生命周期与跨线写面；先协调服务 owner 和真实端口发现 | 等 W0 contract + W2 stable snapshot 才接 UI；UI 静态布局与独立测试可并行，Cherry host adapter 必须单写 | 服务 down → trigger disabled + last snapshot 明示 as-of；不可把 demo relations/缓存读成真实；IDE unavailable → 页面保留并显示失败 | 真正由生产数据更新 `generated_at` 与 anchor IDs；入口/refresh/stats/dossier 四条闭环逐项 machine assertion；IDE postMessage result 与 `idePanelStore.reveal` 对账；demo=true 与 real count 分开且真实关系为 0 时如实显示 |
| W4 · 迁移前全链机器门 | 各 owner 只向各自已授权写面落证据；通道 A/B 由 F40 唯一测试入口执行 | 共享核/bridge 不重启；offset/owners 三源对账；不碰用户 Cherry；资源门与协同门不省略 | W1→W2→W3；独立 verifier 只能在冻结 artifact 后盲核；不得把 serial 依赖压平 | 任一门 `BLOCKED/UNDECIDABLE` 保持旧只读 snapshot、不开写面/迁移 | §7 清单全部 PASS；任一边界没有证据就不进入迁移；H-14/CH-HSG/V2b 等人类门仍独立保留 |

**V2b 明确排除**：本建议只考虑已有 v1/public anchor family 与 Prokaryon 现行 event fields 的 adapter。不得实现 `anchor-header/v2`、`relations[]`、`evidence→sources`、`claim_type=evidence→support`、44 篇机械头迁移或新的关系真值。任何后续提出都需独立的 s0601/Geass/人类流程。

## 6. 公共契约与治理边界

1. **已有且可消费的事实**：`public/schema/anchor/` 已有 ChangeRecord、AnchorRecord、PendingCandidate、InjectionSegment、ShardManifest、anchor-header/v1 与 signal/v1。`ChangeRecord.source` 只允许 `a1/rdcw/usn/git/reconcile`；`signal/v1` 顶层要求 `schema` 与 `kind`；`InjectionSegment` 要求 `version/generated_at/watermark/coverage/items`。
2. **Prokaryon endpoint contract 落位不齐**：当前公开 `public/schema/` 无 `prokaryon/` 子目录；Prokaryon HTTP endpoint body 真相目前主要在 `modules/模块i_EurekaProkaryon/contracts/execution_contract@0.json`（`version=0.2.0`, `frozen=false`）与兼容代码中。若该 HTTP body 是跨模块正式消费契约，按 AGENTS §4.12/§4.5 应走 s0601 + Geass + 人类，不可由本审计直接把它提升为 public。
3. **U0 public interface stub 漂移**：`public/interface_stub/U0_kernel_adapter.pyi` 顶部仍将职责描述为只封装 OpenCode API；runtime 已有 `EUREKA_KERNEL_BACKEND=prokaryon` strict backend 和 Prokaryon path mapping。接口能力/异常形状若要写入 stub 属 public contract change，必须 s0601 + Geass。
4. **signal payload 不同形**：U0 endpoint 返 `{session_id,card:PushCard}` / `{entries:[...]}`；public `signal.schema.json` 定义 `schema="signal/v1" + kind=push|pull` envelope，且 signal status enum 为 `ok/attention/blocker`，当前 PushCard 运行态含 `nominal`。两者目前不是同一序列化契约；在 Cherry/UI 开始消费 bridge HSG endpoint 前，须明确“内部诊断 response”还是 public signal consumer，并锁定适配/validation。
5. **跨模块内部 import**：`u0_hsg_signal.py` 惰性直接导入模块13 `signal_api.push`，不是 public/interface_stub 消费。2026-11-04 GATE_PACKAGE 已登记当时人类指定接线、建议作为短期 composition-root 例外，并提出 CH-HSG-2 落 public 后替换；该例外不自动扩为新 HSG routes/serializer。若新增正式共享接口，走 s0601/Geass。
6. **CUI 与 Prokaryon 不是同一个 closure gate**：B-HOM-01 的 `CuiRuntime.checkpoint()` 读取 host closure policy；但仓内未发现 `set_closure_pending_provider()` 的生产调用，D2 pending 默认也未写持久候选。不能把 CUI checkpoint 的接线证据等价为 Prokaryon session/治理提交 closure preflight 已接线。
7. **V2b 人类门保持原状**：private iframe `hsg:*` protocol 在 UI README 明确为 V2a 形状；relations/schema 正式化待后续裁决。本报告只登记边界与 s0601 route，不触发契约变更。
8. **Prokaryon Geass write gate 边界需复核**：`builtin_tools.py` 将 `write` 授权给 Geass 的 `public/**`，`_run_write` 只按 agent/path/仓库根原子写入；代码中未见它校验对应 `governance_submit(contract)` / s0601 / 人类批准事务；Prokaryon 允许 `task(subagent_type=Geass)`。证据：`builtin_tools.py:49-86,427-480,750-778`、`session/execution.py:743-805`。这与根规则要求 public 契约走 s0601/Geass/人类裁决存在执行面张力；目前只能确认 ACL 路径和缺少本函数内事务绑定，不能据此断言任何实际未授权写已发生。需由治理 owner 决定 Geass tool write 的合法调用前置，并用拒绝/批准两侧机器门钉住。

## 7. 可进入迁移前的机器门清单

以下是迁移前置机门，不是本审计的 PASS 声明。缺任一实证项，结论保持 `未进入迁移`；`BLOCKED/UNDECIDABLE` 不改写为产品红/绿。

- [ ] 当前 runtime authority 对账：`bridge_instance.json`、`test_reports/runtime_ports*.json`、实际监听 owner、bridge `/healthz.kernel_backend` 四者的 port/backend/strict/source 完全一致；本次发现 sidecar→23336、backend=`opencode`, strict=false，尚不满足。
- [ ] Prokaryon route contract 与 U0 adapter 基线逐字段对账；`/api/health` 健康不能代替真实 session/SSE consumer 契约测试。
- [ ] Prokaryon `tool.call/result` 与 U0 D2 的 event mapping 有真实 Prokaryon-shaped RED/GREEN fixture；失败写不会造 AnchorRecord，成功写恰好一条，重复/重放幂等。
- [ ] 生产 D2 `wire_status` 的 `events_seen/ingested/failed/rows/blind` 与第二证据源（Prokaryon durable event ledger + 文件 hash/独立扫描）可对账；当前 runtime `ingested=0/rows=0` 且无 file-write live 证据。
- [ ] `AnchorRecord` / `PendingCandidate` / `InjectionSegment` 均有真实 consumer；schema 双通过/双拒绝、coverage partial/timeout≠空、pending queue-full 显式升级、index 可恢复且 watermarks 可复算。
- [ ] Homura 实际写入范围与 `anchor-header/v1` 生产目标一致；代码级 tool permission 结果可机判，并证明非 Homura 写被拒、Homura authorized write 后可被 D2 观察。当前 Prokaryon Homura 写 allowlist 仅 `.anchors/**` / `.eureka/.anchors/**`。
- [ ] CUI closure gate 的 pending provider 由唯一生产 composition root 注入；closure-relevant pending / provider error / Homura not fresh 均 fail closed；fresh + no blocking pending 才允许 checkpoint；同时证明 Prokaryon governance/closure 使用同一 gate 或明确不是同一条 closure 语义。
- [ ] HSG push 有非空真实 `AnchorLeaf` 来源；四边界各有可观测记录；卡的 `meaning/action`、critical retention、错误反馈与实际 session id 对账；空资料不能伪装“无锚点”。
- [ ] UI refresh 流确实从生产 read API/producer 拉到同一批 anchor IDs / `generated_at`；stats 与 snapshot 同源；demo relation 单独标注；IDE jump 有 Cherry live readback。当前 8779 summary 是 H-14 snapshot，生成时间 `2026-11-18T11:49:09Z`。
- [ ] 任何新增公共 schema/端点/跨进程载荷有 s0601 + Geass/human record；不直接写 `public/`。任何 V2b 字段/44 文档迁移未获批准不得进入本批。
- [ ] 通道 A + 通道 B（MDLT）设计齐备；正式测试只经 F40 adapter；RED/green、自检、资源、清理证据齐全。当前审计未运行测试/live/model。
- [ ] Cherry 23333 与实际 offset owner、8779 UI server/生产 launcher 的端口三源一致；read-only GET 不可代替真实 UI click/refresh/dossier 行为链。

## 8. 本次运行期只读观测

端点观测阶段使用 Python `urllib.request` 逐端 GET，连接/读取超时 0.75–2s。除 health/status 外，为完成用户要求的端点矩阵还读取了 HSG log/context/anchor 与 UI summary/refresh 状态；这些请求均为 GET 且 handler 为只读。若“只 GET health/status”按字面仅允许健康/状态路径，本次这些额外只读 GET 超出该路径子集，作为范围偏差如实登记。该观测阶段没有 POST、模型输入或刷新任务。

| Port / route | 结果 | 判读边界 |
|---|---|---|
| `4096 GET /api/health`, `/session/status` | 2s 超时 | 不记为 404/无服务；与 sidecar 当前 base 23336 不一致，旧共享核状态本轮不可判定 |
| `23336 GET /api/health` | 200；`ready=true`, `healthy=true`, pid 9568, 1 shard | 当前 Prokaryon execution service 存活；不证明 HSG D2/session 真实回合 |
| `23336 GET /healthz` | 200；同 pid/ready/counters | 与 Prokaryon source route 相符 |
| `23336 GET /session/status` | 200 `{}` | 当前没有 busy session；不是“没有 anchors”判据 |
| `8770 GET /healthz` | 200；bridge pid 19076, `kernelChannel=up`, `kernelBaseUrl=23336`；`kernel_backend.backend=opencode`, `strict=false`, `source=canonical`；`anchorD2={wired:true,events_seen:2,ingested:0,failed:0,rows:0,blind:0}` | endpoint reports contradict in identity only: host at 23336 is Prokaryon while adapter labels backend opencode; strict fail-closed guard is not active |
| `8770 GET /api/hsg/signal/log?limit=20` | 200, `entries=[]`（读取早于 §10 GN-004 submit） | 当时 bridge 内存 log 没有 boundary entries；随后独立观察 submit 触发一次 `pre_closure`，故该行不是提交后的 log |
| `8770 GET /api/hsg/header/context` | 200; `scope=""`, `source=d2`, `reason=d2_empty`, `degraded=true`, `segment=""` | 未提供可注入 header；不等价“确认无锚点” |
| `8770 GET /api/hsg/anchor` | 503 `hsg_not_ready`, `status=on_hold_hsg` | 锚点 snapshot endpoint 数据源未接线 |
| `8779 GET /api/summary` | 200; claims 44 / settled 32 / open 11 / unknown 1; generated_at `2026-11-18T11:49:09Z` | local H-14 snapshot service 可读；不是 bridge/Prokaryon runtime view |
| `8779 GET /api/refresh` | 204 | 当前没有 refresh job；未触发 POST producer |
| `23333 GET /health`, `/api/health`, `/status` | 2s 超时 | Cherry live 运行态当前不可判定 |
| `23370 GET /health`, `/api/health`; `9370 GET /json/version` | 0.75s 超时 | 旧 offset 37 instance 当前不可判定；不据此推断产品红 |
| `23391 GET /health` | 200 `{status:ok,...}` | 响应端口为 dev API；最近 runtime snapshot 将其登记为 offset 58，但 snapshot 是 2026-11-17，当前 owner 三源未核实 |

端口事实来源注意：根 `test_reports/runtime_ports.json` 是 2026-10-30 snapshot，不作当前真值；较新的 `runtime_ports_snapshot.json` 记录 dev-58/23391 是 2026-11-17；`bridge_instance.json` 是 2026-11-19，登记 dev-default bridge 8770→base 23336。当前值只取本节 GET 与 sidecar 交叉证据。

## 9. 结论与边界

**现状分级**：Prokaryon 通用 execution API→U0 的静态适配已建设，Prokaryon 23336 与 U0 bridge 8770 本轮健康 GET 可达；HSG 四边界 observer 在 U0 bridge 有历史测试/live 证据，当前 GET 可见观察器初始化。可是 Prokaryon file/tool events→D2→pending/index→HSG fold/push→closure gate→HsgEntry UI 不是一条已验证生产闭环：D2 当前无 ingested rows，HSG push provider 为空，pull/index formatter 无生产 caller，anchor API 返回 503，Closure gate 没接 D2 pending provider，V3.2 UI 走 8779 的 H-14 snapshot。Cherry IDE live jump 与 offset owner当前不可判定。

**最大 5 个生产缺口**：

1. 当前 U0 bridge 将 live 23336 标成 `backend=opencode/strict=false`；Prokaryon reply 缺失的 501 capability error 会走普通 502/error message，绕过已实现的 strict Prokaryon code path。
2. Prokaryon `tool.call/result` 没有映射为 HSG D2 接受的 ChangeRecord，且 public `ChangeRecord.source` 枚举不含 Prokaryon/tool source；D2 当前 `ingested=0/rows=0`，Homura 写文件不能被该 D2 生产 consumer 观察。
3. Homura Prokaryon read/write ACL 不覆盖 H-14 header 文档；D2 默认 in-memory index 且 `PendingStore` 未配置；`u0_anchor_index` / `u0_injection_formatter` 没有生产接线；module13 push 的 `leaf_provider` 为空而形成空 fold/card。
4. CUI `closure_preflight` 只在 CUI checkpoint 内部调用，pending provider 未在生产注入；没有 Prokaryon/HSG closure preflight route 或 UI 消费者。
5. V3.2 UI 的 8779 summary/refresh/dossier 基于 H-14 local snapshot；没有消费 U0 HSG read endpoints；真实关系仍为 0、10 条为 demo；生产端口发现与 Cherry IDE live jump 未验证。

**建议波次**：W0 先锁 endpoint/schema/owner（按需 s0601+Geass/human）；W1 单 owner 接 Prokaryon event→U0/D2 并逐事件对账；W2 串接持久 index/pending→CUI checkpoint gate→module13 fold/push；W3 在稳定 snapshot contract 后接 HsgEntry refresh/stats/dossier/IDE；W4 才过 F40/MDLT 双通道与 migration preflight。全程不扩展 V2b、不给 `DEMO` 关系改真值、不用空数据报 `confirmed empty`。

### 交接三段

1. **工程过程**：已读两组四锚/current-note、U0/Prokaryon/HSG/Cherry/IDE/public schema 与历史证据；完成当前端口 read-only GET。
2. **交接状态**：**未闭合**；本报告是只读审计产物，不是实现证明或迁移批准；Prokaryon×HSG 全链存在上述未接线与不可判项。
3. **最终结果**：端点矩阵、事实/推断数据流、未消费端点、拒绝反馈链、V3.2 按钮缺口、波次/回退/验证判据、契约治理路径及迁移前机器门均已记录。

## 10. G0 独立观察事务（报告落盘后）

- 为满足叶节点“自建结论需独立核对”的 G0 责任，已提交 `submission_type=GN-004`，`submission_id=f37-hsg-prokaryon-wiring-audit-20261119`，`target=test_reports/f37/hsg/full_authorization/02_prokaryon_hsg_wiring_audit.md`。
- `governance_query` 当前返回 `status=decision_approved`、`message=人类已批准，等待治理代理调度`，`session_id=ses_e0ec42dc3ffemrQ7yRLVvhdj55`；尚无 GN-004 执行终态，本报告不引用未完成的独立结论。
- 提交动作触发 bridge 一次 `pre_closure` HSG observer；返回卡为 `ok=true/status=nominal/clusters=0/leaves=0`。它没有触发 Prokaryon session/prompt/model；该空卡与 production `leaf_provider=()` 代码一致，但不作为生产闭环证据。§8 中 signal log 空列表的读取早于此提交。
