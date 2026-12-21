# blackbox 契约 CHANGELOG（public/schema/blackbox/）

> 依据 rules-3 §六（契约版本化规则）：每条变更登记四要素 = 版本号 / 变更内容 / 变更原因 / 影响范围。
> 语义版本：MAJOR（字段删除、类型变更、必填性反转）/ MINOR（新增可选字段、新增节、新增 IPC channel）/ PATCH（描述修正、默认值调整）。
> 2026-09-29 前的版本记录原文见各契约文件头部 `$comment`（本文件为集中登记面，历史条目自 $comment 回溯摘录）。

---

## snapshot.schema.json

### 1.10.0 — 2026-12-04（MINOR，经 s0601，人类契约授权〔主线程裁决 A：版本 1.9.0 已被既有变更占用，本次按下一 MINOR 记为 1.10.0；顺带修正陈旧 $comment 头 1.8.0→1.10.0〕）

- **变更内容**：`moduleMatrix.cells.items.properties.unitId` 枚举末尾新增 `"HSG"`、`"CUI"`（既有 11 值 U0/U1/U2/U3/U4/U5/U5p/U6/U7/M8/M9 全部保留、顺序与值不变）；`unitId.description` 补充 HSG = 模块13 锚点星轨 serve.py 存活、CUI = 模块0/14 崔判官 CUI producer 存活（用于 madoka 子部分存活观测）；`$comment` 头部 `@version 1.8.0` → `1.10.0`；`meta.schemaVersion` const `1.9.0` → `1.10.0`。**add-only，既有 11 个单元语义零变更，其余属性/required/additionalProperties/definitions 零改动。**
- **变更原因**：为 madoka 子系统提供黑盒模块矩阵/导出面的存活观测位——锚点星轨 HSG（模块13 ui/serve.py）与崔判官 CUI producer（模块0 u0_cui_producer → 模块14）此前不在 `unitId` 枚举内，无法在模块矩阵/导出中显示其存活状态。
- **影响范围**：MINOR（纯 add-only：枚举值追加 + 描述补注 + 版本号推进）；消费方零破坏——旧消费者忽略新枚举值即降级；模块10 投影/渲染层如需展示两单元须后续同步（不在本批 public 写面）。
- **留痕**：本文件本节；人类契约授权 + 主线程裁决 A（1.10.0）。改前 SHA256 = `snapshot=99935BBF75A02B22382F59BFF2B283692B90B6CD8CC8474C435855E7111948AD`。

### 1.9.0 — 2026-10-24（MINOR，人类 2026-10-24 显式批准「A：s0601 MINOR 宽化」；`governance_submit` `blackbox-snapshot-cancelled-1.9.0-20261024` 已受理但治理 UI 未决 → 按人类显式授权直接写入并留痕，同 M13 1.1.0 先例）

- **变更内容**：`sessionRing.sessions[].status` 枚举新增 `"cancelled"`（七态 → 八态）；`status` 描述同步「八态（1.9.0 增 cancelled = 人类/治理终止的非失败终态，H1=A）」；`stateTimeline.scope` 描述 coordinator 列表同步 `cancelled`；`meta.schemaVersion` const `1.8.0` → `1.9.0`。**add-only，既有字段/required/结构零变更。**
- **变更原因**：R2-5 / H1=A 已把人类终止的主进程协调器终态改为 `cancelled + human_terminated`；模块10 `orchestrator.childStatus` 原值透传进 `snapshot.sessionRing.sessions[].status`，但快照闭枚举无 `cancelled` → 运行时产生契约外值，违反黑盒「真相不可伪造/未知即未知」（I1/I3）。
- **影响范围**：通知级；消费方零破坏——旧消费方遇未知值需按 1.9.0 升级（`cancelled` 为合法终态，不等同 `failed`）；模块10 `SessionStatus` 与 dist 同步宽化；cherry blackbox 适配器去掉 `as SessionStatus` 断言。frames/ipc 仅 `$ref`，无自身版本常量。
- **留痕**：`.trae/documents/20261024_模块10_黑盒快照cancelled契约宽化.md`；改前快照 + 校验证据 = `test_reports/f36/kernel_m13/blackbox_1_9_0/**`；s0601 受理记录 = `blackbox-snapshot-cancelled-1.9.0-20261024`（awaiting_human；本写入按人类显式授权，不冒充 Geass 执行）。

### 1.8.0 — 2026-10-01（MINOR，经 s0601，人类显式授权〔H3 裁决 2026-10-01：public/schema/blackbox/** MINOR add-only，note/00 §五.8 人类四项裁决①〕，批 E57「blackbox 语义化导出与诊断」（人类 2026-09-30 调优 #3 重点项））

- **变更内容**：新增四个可选节——① `tree`（会话树重建：`nodes[{id(cherry 行 id), kernelSessionId, parentId, depth, rootId, origin, agentName, status, updatedAtMs}]` 上界 64 + `totalCount/truncatedCount/reason/asOfMs`；边空间 = cherry 行 id（parent_session_id 真实载体）；孤儿/环节点 depth/rootId=null 显式不静默挂根；`role/authority/batchId` 为 F14a E53 四轴契约位——注册表落地前一律缺席不冒充）；② `stateTimeline`（状态转移时间线：`transitions[{sessionId, scope(kernel|coordinator|lifecycle), from, to, asOfMs, evidence}]` 环形 256/投影 128 + droppedTransitions）；③ `envelopeMetrics`（信封度量：`byteMetric.byType` 按 `python_json_dumps_utf8_bytes` 口径——与 SB0 M1 基线复算口径逐字一致同表可对比 + `spawnLatency`（basis=`task_tool_to_subagent_start`，**窄于 M3 L-A 端到端口径、不含 LLM 决策耗时，对照只比相对漂移不冒充等价**）+ `baselineRef` 回链）；④ `anomalies`（异常检出：items.kind 封闭枚举 `unknown_form|orphan|cycle|depth_mismatch|unauthorized_parent_claim|swallowed_request` + detectors 三值状态 `{state: evaluated|absent, absentReasons[]}`——数据源缺席 = absent 不当作无异常；swallowed_request 的 routeTrace 一致性（I6.2 全口径）依赖 E58 `subagent_signal.schema.json` → absentReasons 常注 `route_trace_absent`）。`meta.schemaVersion` const 同步 `1.8.0`。**全部 add-only，既有字段/required/结构零变更**。
- **变更原因**：人类 2026-09-30 调优 #3（plans-01 §7.5 原话：「导出 log 不应该完全没有对应策略与计划。甚至这应该是重点之一」）——E50 闭环后导出包仍为平面视图：无会话树（N 路 M 层并行不可一眼判）、无状态时间线（迁移只有事件流文本摘要）、无信封度量（SB0 M1 基线无运行期对照锚，膨胀要等拉起变慢才被感知）、无异常检出（孤儿/环/越权/请示被吞须人工翻 JSON）。
- **影响范围**：通知级；消费方零破坏——四节全部 optional，旧导出包/旧快照（无新节）继续通过校验（降级容忍由模块10 e57 契约用例钉死）。渲染帧剥离四节（runPanelTier——v2 节计入 getSnapshot/ring/导出面，渲染帧不计入，48KB 哨兵零增量）。实现连带 = 模块10 eventPolicy/types/orchestrator + cherry blackbox index/export（本批同步）；**不触碰 agents/**、渲染层 pages/**、watcher 本体。
- **留痕**：`.trae/documents/20261001_模块10_blackbox语义化导出E57.md`（改前 SHA256 = `evidence/SB7+/e57/presnap_sha256.txt`：snapshot `BFEF2FE3…`；红先证 = 同目录 `red_contract_e57.txt`〔契约红〕/ `red_m10_e57.txt`〔模块10 行为红 29 failed〕）。

### 1.7.0 — 2026-10-01（MINOR，经 s0601，人类显式授权〔H3 裁决 2026-10-01：public/schema/blackbox/** MINOR add-only，note/00 §五.8 人类四项裁决①〕，批 E50「blackbox 导出增强四缺口」/ OB-55）

- **变更内容**：① `delegation` 节新增可选字段 `sampledFrom`（`active_turns | recent_main_fallback | null`）——委派采样口径显式标注：active 为空时回退「最近活跃（updated_at 倒序，最近 4 个）有子会话的主会话」采样，不冒充 active；null/缺席 = 回退后仍无子会话（与 reason=no_active_parent 互证）或旧生产者。② 新增可选节 `watcherAudit`——watcher 自激对照顶层化：`desiredRoots` / `watchedRoots` / `rootsDiff{missing,extra}` / `malformedRoots[{root,issue(missing_separator|not_absolute|empty),scope(desired|watched)}]`（maxItems 32，判定于脱敏前）/ `watchedCount` / `reason` / `asOfMs`；数据源 = 宿主 m8 真相面，源不可达各 null 不伪造。`meta.schemaVersion` const 同步 `1.7.0`。**全部 add-only，既有字段/required/结构零变更**（E50-b README promptSubmit 行与 E50-c app_log_tail 去噪为纯导出模板/过滤逻辑改动，不触 schema）。
- **变更原因**：OB-55 四缺口之 ①④——SA0 实证 `delegation.children` 恒 `[]` + `reason=no_active_parent`（根因 = `listActiveKernelSessionIds()` 返回 `[...activeTurns]` 瞬时集，与「导出天然发生在空闲窗口」时序错配，委派观测面实际不可用）；`aggregatedCount 32490` + `d:sandbox` 畸形根 + 整仓被观测（OB-15/OB-35 G6 同族）在导出面无顶层对照、畸形根无机械标注（对照埋在 WCH 探针行 detail 内且 SA0 已实证漏判）。
- **影响范围**：通知级；消费方零破坏——新字段/新节全部 optional，旧消费者忽略即降级到现状（降级容忍由模块10 e50 契约用例 + cherry export.e50 消费侧测试双向钉死）。实现连带 = 模块10 types/orchestrator + cherry blackbox index/export（本批同步）；**不触碰 agents/** 与 watcher 本体（回退采样在 blackbox 服务自身闭包内实现）。
- **留痕**：`.trae/documents/20261001_模块10_blackbox导出增强E50.md`（改前 SHA256 = `evidence/SB7+/e50/presnap_sha256.txt`：snapshot `DADF3A1B…`；红先证 = 同目录 `red_*.txt` + `e50c_noise_baseline.txt`〔噪声 88% 实测〕）。

### 1.6.0 — 2026-09-30（MINOR，经 s0601，人类显式授权〔裁决③ public/schema/blackbox/* MINOR 全量授权 + 2026-09-30 批准 E31 立项，ledger/33 §十.10 E31 行〕）

- **变更内容**：`rendererProbe` 新增可选节 `promptSubmit`——prompt 提交意图/结果三值观测面：`{intent, accepted(boolean|null), error(类别词|null, maxLength 32), atMs, submitCount, failCount}`。三值判读：未提交 = 本节缺席/null（或 submitCount=0）；提交失败 = accepted=false + error（类别词 api_disabled|http_\<status\>|no_body|network|aborted|build_error|stream_error）；提交成功 = accepted=true, error=null；在途 = accepted=null（诚实中间态）。`meta.schemaVersion` const 同步 `1.6.0`。**全部 add-only，既有字段/required/结构零变更。**
- **变更原因**：E24 复验 OB-30（prompt 提交后静默）判「当前不可判定」——导出包对「UI 是否提交 prompt、结果如何」零观测面（`20260929_模块8_E24复验与prompt提交静默.md` 残留①）；补面后下一次同类静默可由导出包独立回答「UI 是否提交、内核是否接受、失败类别」（OB-30 残留收口前置，语义 = 下次发生时可判，不重开 E24）。
- **影响范围**：通知级；消费方零破坏——新节 optional，旧消费者忽略即降级到现状（降级容忍由模块10 rendererReporter 降级用例 + cherry export.e31 消费侧测试双向钉死；主进程 ingestRendererReport 透传无白名单，天然兼容）。
- **留痕**：`.trae/documents/20260931_模块8_E31prompt提交观测面.md`（改前 SHA256 = `evidence/T9N/e31/presnap_sha256.json`；红先证 = 同目录 `red1_before.txt`/`red2_before.txt` + `red_attribution.md`）。

### 1.5.0 — 2026-09-30（MINOR，经 s0601，人类显式授权〔并入 T9-N，批 E29-β/T9-N6d「E29 回放矩阵可达项补面」〕）

- **变更内容**：`rendererProbe` 新增两可选字段——① `historyUnavailableBannerPresent`（boolean|null：会话历史不可用提示条 **DOM 在场真值**，data-testid=history-unavailable-banner 存在性；false=新会话确证无历史不误报，true=真丢失场景）；② `u6Card`（object|null：U6 裁决卡卡态 `{present, sessionId, level(dot|bar|panel|hidden|null), hidden, pendingCount}`——present/hidden/level 取渲染层 DOM 真值，sessionId/pendingCount 取 u6Adjudication store 同口径）。`meta.schemaVersion` const 同步 `1.5.0`。**全部 add-only，既有字段/required/结构零变更。**
- **变更原因**：OB-29（新建会话误报「会话映射缺失」）与 OB-32（裁决卡滞留·切会话仍显示·无法最小化）在导出包内**无观测面**——把这两个可达项从「不能定根因」抬至「部分/可判」（设计档 §四逐项目标；人类 2026-09-29 裁定 R2「属接线/补面工作，直接做」）。
- **影响范围**：通知级；消费方零破坏——新字段全部 optional，旧消费者忽略即降级到现状。
- **留痕**：`.trae/documents/20260930_模块8_blackbox渲染层埋点二批.md`（改前 SHA256 = `evidence/T9N/e29/beta/t9n6d_public_presnap_sha256.json`）。

### 1.4.0-patch1 — 2026-09-29（PATCH，经 s0601，批 E29-β/T9-N6b，「描述修正」）

- **变更内容**：`turnTrace` 节 description 及 `promptAdmittedAtMs`/`promptModelVisibleAtMs` 两字段 description 补注——**值由核 V1 等价信号派生（近似）**（`message.updated(role=user)` → admitted、`session.status(busy)` → prompted），**非内核 `session.next.prompt.*` 事件原义**；缺失 = null 诚实（不伪造）。头部 `$comment` 增 PATCH-1 注记。**字段/required/const/结构零变更**（`meta.schemaVersion` const 保持 `1.4.0`——纯描述修正，无结构语义变更）。
- **变更原因**：内核 legacy `GET /event` 路径不发 `session.next.prompt.admitted`/`prompted`（E29-β T9-N6c 三端探针实证，`kernel_v2_probe.json`）；模块10 已改由 V1 等价信号派生 turn 边界，契约描述须与实现真相同步，避免复算者按「内核原义」误读。
- **影响范围**：通知级（纯注释/描述；无 schema 语义变更，消费方零影响）。
- **留痕**：`.trae/documents/20260929_模块8_blackbox渲染层埋点.md`（T9-N6b 变更档）。

### 1.4.0 — 2026-09-29（MINOR，经 s0601，人类显式授权〔并入 T9-N，批 E29-β「blackbox 导出补面 P1+P2」〕）

- **变更内容**：① 新增可选节 `turnTrace`（回合作用域，环形最近 N=32 回合：`turnId/sessionId/promptAdmittedAtMs/promptModelVisibleAtMs/firstToolAtMs/stepCount/endedAtMs/endReason`，字段可 null——`promptAdmittedAtMs`（内核收到）与 `promptModelVisibleAtMs`（送模型可见）必须可分）；② `eventTail` 新增可选四字段 `firstSeq`/`droppedCount`/`suppressedCount`/`aggregatedCount`（事件环丢弃语义显式化）；③ `rendererProbe` 新增可选五字段 `revealRequests`/`treeNodesLoaded`/`editorOpenCount`/`lastRevealPathTail`/`lastRevealSource`（P0-B M8 真相面契约位，本批只写契约，埋点实现在 T9-N6b）；④ `processBus` 行 `detail` 键名显式声明（WCH 行 `desiredRoots`/`rootsDiff`；APP〔N5〕行 `apiPort`/`apiHost`；detail 本身 additionalProperties:true，键名经 description 回链探针 id）；⑤ `delegation` 节 description 钉死多 active 并集口径。`meta.schemaVersion` const 同步 1.4.0。全部 add-only，既有字段/required 零变更。
- **变更原因**：OB-35 补面 P1/P2——回合静默（OB-30）不可在回合内定位、事件 seq 洞无解释、监视根漂移不可判、端口号不可见（OB-27）（设计档 `20260929_模块10_blackbox导出覆盖度荟萃与补面设计.md` §2.3 P1/P2/P0-B）。
- **影响范围**：通知级；消费方零破坏——新字段全部 optional，旧消费者忽略即降级到现状。
- **留痕**：`.trae/documents/20260929_模块10_blackbox补面P1P2.md`。

### 1.3.0 — 2026-09-29（MINOR，经 s0601，人类显式授权，批 E29-α「blackbox 导出补面 P0」）

- **变更内容**：① 新增可选节 `rendererProbe`（渲染层健康上报：visibility / longTask 事件循环阻塞采样 / elDelay p50/p99 / 渲染层本地 PULSE AGE 真值 / blankSuspected 等；子字段可空——未采样面 null 诚实）；② 新增可选节 `delegation`（active 主会话的委派子会话明细，双 id 空间显式并排：核 `ses_*` 与 cherry `session_*`）；③ `governance` 新增可选字段 `pendingList`（待裁决明细，与 `pendingCount` 同源同 48h 新鲜窗；**`pendingCount` 保留不删**）；④ `sessionRing.sessions[]` 行新增可选字段 `source`。`chainLine.pulseAgeMs` 语义增强：由渲染层上报值填充（消解恒 null），null = 渲染层未上报 fail-closed 原语义不变。`meta.schemaVersion` const 同步 1.3.0。全部 add-only，既有字段/required 零变更。
- **变更原因**：OB-35 补面——导出包对表现层（C10/C11）、IDE 面板（C13）零观测面，治理/委派（C7/C9）只有计数无明细（设计档 `20260929_模块10_blackbox导出覆盖度荟萃与补面设计.md` §2.3 P0）。
- **影响范围**：通知级；消费方零破坏——新字段全部 optional，旧消费者忽略即降级到现状（降级容忍由契约测试钉死）。
- **留痕**：`.trae/documents/20260929_模块10_blackbox补面P0.md`。

### 1.2.0 — 2026-09-21（MINOR，经 s0601，人类显式授权）

- **变更内容**：新增可选节 `activityHistogram`（30 桶 × 10s 独立活动直方图）；`meta.schemaVersion` const 同步。
- **变更原因**：事件缓冲驱逐导致 TIMELINE「恒一根柱」；直方图与驱逐解耦。
- **影响范围**：通知级（新节可选）。
- **留痕**：`.trae/documents/20260921_模块10_事件流与面板四区归因分析.md`。

### 1.1.0 — 2026-09-20（MINOR，经 s0601，人类显式授权）

- **变更内容**：`sessionRing` 活跃分层有界化；新增可选三计数 `totalCount`/`activeCount`/`omittedCount`。
- **变更原因**：会话环无界增长击穿单帧 8KB 预算（176 条会话吃 23.2KB 实证）。
- **影响范围**：通知级。
- **留痕**：`.trae/documents/20260920_模块10_黑盒快照帧超预算归因.md`。

### 1.0.0 — 2026-09-18（P0 冻结）

- 真相源 = 融合稿 §六（面板五区）/ §二（真相台账）。

---

## ipc.schema.json

### 1.2.1 — 2026-09-29（PATCH，经 s0601，批 E29-β；登记项 O-44-4）

- **变更内容**：头部 `$comment` 的 `@version` 由失真值 `1.1.0` 更正为实际内容版本 `1.2.0`（`blackbox:renderReport` 已随 E29-α 在场），并补全 `invokeHandlers` description 含 `blackbox:renderReport`。`channel` 枚举 / `pushChannels` / `errorCodes` / 全部结构零变更（纯描述修正；本批 ipc 无新增 handler）。
- **变更原因**：GN-004 `ledger/44` 观察项 O-44-4——头部版本注释失真，误导复算者。
- **影响范围**：通知级（纯注释/描述；无 schema 语义变更）。
- **留痕**：`.trae/documents/20260929_模块10_blackbox补面P1P2.md`。

### 1.2.0 — 2026-09-29（MINOR，经 s0601，人类显式授权，批 E29-α「blackbox 导出补面 P0」）

- **变更内容**：追加 invoke handler `blackbox:renderReport`（渲染层 → 主进程健康上报；载荷 `{report}`，report 形状 = snapshot.schema.json 1.3.0 `rendererProbe` 节；响应 `{accepted:true}`）。渲染层 1Hz 节流异步上报——不得成为新卡顿源，失败即弃。既有 3 handler + 4 推送通道零变更。
- **变更原因**：snapshot 1.3.0 `rendererProbe` 节的上报通道（P0-A 渲染层观测面）；`chainLine.pulseAgeMs` 真值来源。
- **影响范围**：通知级；新增 channel 纯向后兼容。
- **留痕**：`.trae/documents/20260929_模块10_blackbox补面P0.md`。

### 1.1.0 — 2026-09-18（MINOR，经 s0601，人类显式授权）

- **变更内容**：追加 invoke handler `blackbox:panelVisibility`（载荷 `{open:boolean}`）。
- **变更原因**：P0 冻结漏项——「面板收起停采」需主进程知晓面板开合。

### 1.0.0 — 2026-09-18（P0 冻结）

- 初始：2 invoke handler + 4 推送通道 + 4 错误码。

---

## probes.schema.json / probes.registry.json / frames.schema.json

- probes.registry.json / probes.schema.json：**1.4.0（2026-12-04 MINOR，经 s0601，人类契约授权〔主线程裁决 A：覆盖 definitions 必要机械扩展〕）** ——
  - **变更内容**：registry `version` 1.3.0→1.4.0，`probes` 11→13，追加两条非链探针——**HSG-HEALTH**（http，`GET http://127.0.0.1:8779/api/summary`，timeout 300ms，enabledWhen always，phase「HSG READY」，chainSegment null，cadenceTier 3，verdictRules tcp_refused/tcp_timeout/http_5xx/probe_self_failure）与 **CUI-PRODUCER**（internal，endpoint null，timeout 50ms，enabledWhen always，phase「CUI PRODUCER」，chainSegment null，cadenceTier 3，verdictRules probe_self_failure/field_missing）；schema `version.const` 1.3.0→1.4.0、`probes.minItems/maxItems` 11→13、`probes.allOf` 追加上述两条逐字段 `contains`；**add-only** 扩展 `definitions.Probe.id.enum`（+`HSG-HEALTH`/`CUI-PRODUCER`）与 `definitions.Probe.phase.enum`（+`HSG READY`/`CUI PRODUCER`）；`probes.description`「恰 11 条」→「恰 13 条」；头部 `$comment` 增 1.4.0 条目。**既有 11 探针、5 链段、verdictRuleSet、presentation、structuralWhitelist、multiInstance、runtimeParams 与其它 definitions 字段零变更。**
  - **变更原因**：为 madoka 子部分提供黑盒观测面——锚点星轨 HSG（模块13 ui/serve.py）健康与崔判官 CUI checkpoint producer（模块0 u0_cui_producer → 模块14）存活/状态此前无探针覆盖；两探针 `chainSegment=null` 不进入生命链，仅面板观测，不改变链语义与呈现词表。
  - **影响范围**：MINOR（纯 add-only：新增探针 + 实例校验面宽化）；既有消费方零破坏——旧消费者忽略新 id 即降级。模块10 `probesRegistry.ts` 只读投影与 cherry 执行体如需展示两探针须后续同步（不在本批 public 写面）。降级容忍：新探针未实现时按既有 enabledWhen / 判定规则 fail-closed。
  - **留痕**：本文件本节；人类契约授权 + 主线程裁决 A（允许 `definitions.Probe.id/phase` 枚举必要机械扩展）。改前 SHA256 = `registry=0D08A4230DECED8F5670AA1C00CFDA2E17C2D00D0A83FBAD0B6BFE787EE70D9C` / `schema=FD226DF21EE18B14F48E2E0F2D945773235DF6C4ECD60F468828D1440A5AB9F7`。

- probes.registry.json：**1.3.0（2026-12-01 MINOR，经 s0601，人类 2026-12-01 显式直接授权〔submission `blackbox-krl-probe-param-20261201`；写入时治理快照 = awaiting_human，按人类显式授权直接写入并留痕，同 snapshot 1.9.0 先例〕，F-1 续「黑盒核口运行期参数化」）** ——
  - **变更内容**：`KRL-HEALTH` 探针由写死旧核 `4096` 改为运行期参数化（复用 1.1.0 既有 `runtimeParams` 机制）：① `endpoint` `"GET http://127.0.0.1:4096/api/health"` → **null**，新增 `endpointTemplate` `"GET {kernelBase}/api/health"` 与 `params` `[{name:"kernelBase", source:"runtime.kernelActualBase", required:true, description:"本实例核实际 base URL（读 sidecar kernelBaseUrl；缺席/未就绪 → 不可解析 → not_instrumented）"}]`；② `target` 文案同步去写死旧核（「opencode 核 4096 健康…」→「opencode 核健康…1.3.0 核口运行期参数化…禁字面旧核 4096」）；③ `chainSegments` KRL 段 `label`「核 4096」→「核」；④ `version` 常量 1.2.0→1.3.0。**probes 11 条在册数不变；verdictRuleSet 冻结六条 / thresholds / presentation / structuralWhitelist / multiInstance / `runtimeParams`（保持与投影 `RUNTIME_PARAMS` 逐字一致）/ 其余十探针零变更。**
  - **变更原因**：当前运行核为 prokaryon 新核（`GET http://127.0.0.1:23336/api/health` → 200，sidecar `kernelBaseUrl` 同），旧核 4096 未运行；`KRL-HEALTH` 写死 4096 永久探空 → 黑盒生命链第 2 点「核」恒 UNKNOWN「不明」，与实际相反（违反 I1/I3）。核口是运行期绑定事实，不得静态烤入契约。
  - **影响范围**：**MINOR（语义参数化 + 追加 `runtime.kernelActualBase` 词值，不删探针；`endpoint` 字符串→null 属既有「`endpointTemplate` 在场 ⇒ `endpoint` 恒 null」契约语义，非必填性反转）→ 通知依赖模块，不阻断**。消费方连带已同步：模块10 `src/shared/probesRegistry.ts`（`REGISTRY_VERSION` 1.3.0 + KRL `endpointTemplate/params` + `ProbeParamDecl.source` union + `CHAIN_SEGMENTS` label + dist 重建）、cherry `src/main/services/blackbox/bridgeRuntimeParams.ts`（`runtime.kernelActualBase`：env `EUREKA_KERNEL_BASE_URL` > `readBridgeSidecar().kernelBaseUrl`，去尾斜杠，缺席→null fail-closed）。**降级容忍**：宿主未注入 `runtime.kernelActualBase` → 该探针 `not_instrumented` → UNKNOWN（fail-closed，不误报）；其余探针行为与 1.2.0 逐字一致。
  - **留痕**：`.trae/documents/20261201_模块10_核探针运行期参数化.md`；改前 SHA256 = `registry=1137299E…A0B5FA` / `schema=51154350…412305`（`Get-FileHash -Algorithm SHA256`；改前副本 = `C:\Users\jopsa\AppData\Local\Temp\opencode\blackbox_presnap_20261201\`）；红先证 = `f1KernelParam.test.ts` 6/6 failed → 6 passed。
- probes.schema.json：**1.3.0（2026-12-01 MINOR，经 s0601，人类 2026-12-01 显式直接授权，同上 submission）** ——
  - **变更内容**：`probes.schema.json` 与同批 registry 1.3.0 对齐：① `version` const 1.2.0→1.3.0；② `KRL-HEALTH` per-instance `allOf/contains`：`endpoint` const 由字面 `GET http://127.0.0.1:4096/api/health` 改为 `null`、新增 `endpointTemplate` const（`GET {kernelBase}/api/health`）与 `params` const（`name=kernelBase` / `source=runtime.kernelActualBase` / `required=true` / `description` 同 registry），`required` 同步追加 `endpointTemplate`/`params`/`T_idle_ms`；③ `definitions.Probe.params.source` 词表追加 `runtime.kernelActualBase`；④ `chainSegments` KRL 段 `label` const「核 4096」→「核」；⑤ `$comment` 追加 1.3.0 条目；⑥ 相关 description（`Probe.endpointTemplate` / `Probe.params.source` / `probes` 清单 / `ChainSegment.member`·`label` 的 4096 表述）同步。**probes 11 条在册数 / verdictRuleSet 冻结六条 / thresholds / chainSegments 结构 / presentation / structuralWhitelist / multiInstance / 其余十探针逐字段 const 零变更。**
  - **变更原因**：同 registry 1.3.0——消除「registry 说运行期解析、schema 说必须 4096」的契约自相矛盾（1.2.0 桥口先例的核口对应面）。
  - **影响范围**：通知级；schema 仅作校验面，消费方零破坏。契约自证 = 模块10 `registry.contract.test.ts`（version / per-instance const / chainSegments label / `params.source` 词表一致性断言）。
  - **留痕**：`.trae/documents/20261201_模块10_核探针运行期参数化.md`；改前 SHA256 = `schema=51154350…412305`（同上副本目录）。
- probes.registry.json：**1.2.0（2026-10-03 MINOR，经 s0601，人类显式授权〔U-2b 2026-10-03：批准授权 + 走 s0601〕，F14d/SB8·F-1 批3'（D8）「黑盒探针桥口运行期参数化」）** ——
  - **变更内容**：把 `probes.registry.json` 中被**硬编码**的桥口 `http://127.0.0.1:8770` 改为**运行期参数化端点**，复用该契约 1.1.0 既有的 `runtimeParams` 机制（`endpointTemplate` + `params` + 宿主绑定）：① 六条桥口寻址探针（N1/N2/N3/N4/BRG-HIST-ERRSEM/BRG-ABORT-ERRSEM）的 `endpoint` 由字面 `8770` 端点改为 **null**，新增 `endpointTemplate`（如 `GET {bridgeBase}/healthz`）与 `params`（`[{name:"bridgeBase", source:"runtime.bridgeActualBase", required:true}]`）——运行期由宿主探针层（cherry 主进程）经 `runtime.bridgeActualBase`（读绑定者 sidecar `bridge_instance.json`，`resolveBridgeActualBase()` / `discover_bridge()`）注入**本实例实际桥口**，绑定产物只存在于宿主内存、**永不回写本文件**；② 顶层 `runtimeParams.sources` 追加 `runtime.bridgeActualBase` 词条（语义：多开/自迭代 offset≠0 下磁盘期望口与谱观察值均非实际口，桥口寻址探针禁用任何字面端口；sidecar 缺席/未就绪 → 不可解析 → `not_instrumented` → UNKNOWN，**绝不静默回落静态默认口**）；③ `chainSegments` BRG 段 `label` 由「桥接 8770」改为「桥接」（去写死端口）；④ N1 `target` 文案去写死端口（「U0 治理桥接 8770 自身死活」→「U0 治理桥接（本实例实际口）自身死活」）；⑤ `version` 常量 1.1.0→1.2.0。**probes 11 条在册数不变；verdictRuleSet 冻结六条 / thresholds / presentation / structuralWhitelist / multiInstance 零变更；六条以外探针（N5/N6/N7/KRL-HEALTH/WCH-HEARTBEAT）零变更。**
  - **变更原因**：F14d/SB8·F-1（桥口寻址真相源统一）—— GN-004 `ledger/F14a_66` O-1a（软阻断级）定谳：该公共契约 6 端点 + chainSegments 标签**硬编码 `http://127.0.0.1:8770`**，经模块10 `probesRegistry.ts` 只读投影、由 cherry `services/blackbox/executors.ts` 对 endpoint 直 fetch 消费；offset≠0 实例（dev-10 / self-iteration-20000）下黑盒 BRG 链节点将探 8770（错口/疑似串实例）。属 E59/F-1「桥实际口 → 消费方」第二条寻址链的**第三条（不经端口谱、直消费 public 契约字面口）**缺口。人类 2026-10-03 裁决 U-2b：批准授权 + 走 s0601。
  - **影响范围**：**MINOR（语义参数化 + 追加可选字段，不删端点、不删探针；六条桥口探针 `endpoint` 由字符串变 null 属既有 `endpointTemplate 在场 ⇒ endpoint 恒 null` 契约语义内的合法形态，非必填性反转）→ 通知依赖模块，不阻断**。消费方连带（本批同步）：模块10 `src/shared/probesRegistry.ts` 只读投影（REGISTRY_VERSION 1.2.0 + 六探针 `endpointTemplate/params` + `CHAIN_SEGMENTS` label + `RUNTIME_PARAMS.sources`）；模块10 `src/collector/{types,orchestrator}.ts`（宿主注入面 `runtimeParams` + 执行时 `resolveEndpointTemplate` fail-closed 解析 → `not_instrumented`）；cherry `src/main/services/blackbox/index.ts`（`buildBlackboxHost` 增 `runtimeParams`，`runtime.bridgeActualBase` ← `portSpectrum.resolveBridgeActualBase()`）。**降级容忍**：无 `runtimeParams` 注入的宿主（旧装配）→ 该六探针恒 `not_instrumented` → UNKNOWN（fail-closed，不误报 ACTIVE/FAILED）；未声明 `endpointTemplate` 的其余五探针行为与 1.1.0 逐字一致。
  - **未闭合（显式登记，非沉默）**：`probes.schema.json` 的 `version` const 与 per-instance `allOf/contains` 逐字段 `const` 仍钉死字面 8770 端点（O2-B 实例层钉死）——**其同步不在本批授权白名单（限 registry + CHANGELOG）内**，故本批只改 registry；schema 与 registry 1.2.0 的**一致性同步登记为未闭合**，待人类显式授权后单独补一轮（**→ 已于批3'' 2026-10-03 授权并同步闭合，见本段紧随其后的 `probes.schema.json` 1.2.0 条目**）。
  - **留痕**：`.trae/documents/20261003_模块10_黑盒探针桥口参数化.md`（改前 SHA256 = `registry=3A66E49D…85B595`，见 `evidence/SB8/L1_e59_f1/batch3p/raw/presnap_sha256.txt`；红先证 = 同目录 `raw/red_f1_vitest.txt`〔5 failed〕）。
- probes.schema.json：**1.2.0（2026-10-03 MINOR，经 s0601，人类显式授权〔U-2b 2026-10-03：批准授权 + 走 s0601（本批扩展至 schema）〕，F14d/SB8·F-1 批3''（D8）「黑盒探针桥口运行期参数化·schema 同步」）** ——
  - **变更内容**：`probes.schema.json` 与同批 registry 1.2.0 对齐，消除「registry 说运行期解析、schema 说必须 8770」的契约自相矛盾——① 六条桥口寻址探针（N1/N2/N3/N4/BRG-HIST-ERRSEM/BRG-ABORT-ERRSEM）per-instance `allOf/contains`：`endpoint` const 由字面 `http://127.0.0.1:8770/...` 改为 `null`、新增 `endpointTemplate` const（`{bridgeBase}` 占位）与 `params` const（`source=runtime.bridgeActualBase`、`required=true`），`required` 同步追加 `endpointTemplate`/`params`；② `chainSegments` BRG 段 `label` const「桥接 8770」→「桥接」；③ `definitions.Probe.params.source` 词表追加 `runtime.bridgeActualBase`；④ `version` const 1.1.0→1.2.0；⑤ `$comment` 追加 1.2.0 条目；⑥ 相关 description（`runtimeParams.sources` / `endpointTemplate` / `probes` 清单）同步去 8770 表述。**probes 11 条在册数 / verdictRuleSet 冻结六条 / thresholds / chainSegments 结构 / presentation / structuralWhitelist / multiInstance / 其余五探针逐字段 const 零变更。**
  - **变更原因**：批3' 已把 registry 六桥口探针 `endpoint` 改 `null` + `endpointTemplate` + `params`（`source=runtime.bridgeActualBase`）并 `version`→1.2.0，但 schema 的 `version` const 与 per-instance `allOf/contains` 逐字段 `const` 仍钉死字面 8770 端点 / 「桥接 8770」label / source 词表缺 `runtime.bridgeActualBase`——**同一契约包内 schema 与 registry 自相矛盾**（registry 1.2.0 过不了 schema 1.1.0 的实例层校验：Draft7 校验实报 35 处不一致）。批3' 因 schema 超授权白名单登记未闭合；人类 2026-10-03 追加授权后本批（批3''）补齐。
  - **影响范围**：**MINOR（与 registry 1.2.0 对齐：语义参数化 + 追加可选字段的 schema 侧同步，不删探针、不删端点；`endpoint` 字符串→null 属既有契约语义「`endpointTemplate` 在场 ⇒ `endpoint` 恒 null」，非必填性反转）→ 通知依赖模块，不阻断**。消费方零破坏：schema 仅作校验面；模块10 只读投影批3' 已同步 1.2.0（本批仅新增 schema↔registry 一致性持久断言，`registry.contract.test.ts` 11→15 tests）；cherry 执行体零改动。降级容忍：其余五探针（N5/N6/N7/KRL-HEALTH/WCH-HEARTBEAT）逐字段 const 与 1.1.0 逐字一致。
  - **留痕**：`.trae/documents/20261003_模块10_黑盒探针桥口参数化.md`（批3'' schema 同步段）；改前/改后 SHA256 + 一致性自证（`verify_schema_registry_consistency.py`：红 35 处 → 绿 0）+ 契约测试（module10 406 passed / cherry blackbox 110 passed）+ 消融四步 = `evidence/SB8/L1_e59_f1/batch3p/`。
- probes.schema.json / probes.registry.json：**1.1.0（2026-09-30 MINOR，经 s0601，批 E35〔ledger/33 §十.10 E35 行，人类 2026-09-30 批准原表 E「做好计划，做干净」；依赖 E33/E34 已闭合——本批吸收其观测需求一次性扩探针，避免契约二次 MINOR〕）**——
  - **变更内容**：① 新增两条静态错误语义探针 **BRG-HIST-ERRSEM** / **BRG-ABORT-ERRSEM**（probes 9→11；无效 id 哨兵 `e35-errsem-invalid`〔核 ses_* 命名空间之外，永不撞真实会话〕分别探桥历史端点 `GET /api/session/:id/message` 与 abort 端点 `POST /api/session/:id/interrupt`→核 `/session/:id/abort` 的**错误语义分支**——D-T9B-1 面；非链成员、cadenceTier 3、expectStatus `[502,504]`；**既有九条 allOf/contains 逐字段 const 钉死项一字不动**）；② Probe 定义新增四**可选**字段——`expectStatus`（错误语义分支期望态：在场时本探针 HTTP 状态码判读 = ∈ expectStatus → ACTIVE〔分支确证存活/fail-closed〕/ 2xx〔含 200-空〕→ FAILED〔fail-open 复辟信号〕/ 其余沿冻结六条；约束 expectStatus 在场 ⇒ verdictRules 不含 http_5xx）/ `endpointTemplate`（运行期参数化端点模板，在场时 endpoint 恒 null）/ `params`（参数声明；source 词表 = runtime.activeKernelSessionId / runtime.apiActualPort〔E34〕）/ `discipline`（sse_streaming——E33 SSE 客户端纪律契约位）；③ 新增顶层可选节 `runtimeParams`（policy / sources / sseDiscipline / staticLimitation——运行期参数化机制登记 + 「为何静态无法承载真实会话有/空语义」契约内短文）；④ `endpoint` description 补 METHOD ∈ {GET, POST} 白名单（abort 探针所需，POST 无 payload）。version 常量 1.0.3→1.1.0 三处同步（schema const + registry version + 模块10 `REGISTRY_VERSION`）。**verdictRuleSet 冻结六条 / thresholds / chainSegments / presentation / structuralWhitelist / multiInstance 零变更；既有九探针条目零变更。**
  - **变更原因**：B-E29β-1 能力边界（`ledger/20` 行 107）——桥历史端点（区分 200-empty vs 502）/ abort 端点此前零探针覆盖（D-T9B-1 修定的错误语义若桥侧回归失效，黑盒面零信号）；其「运行期 session-id 参数化」部分经 E35 立项拆解为「静态可做部分（无效 id → 错误语义分支，本批落地）+ 运行期参数化机制（本批契约承载与设计登记，不伪装静态闭合——有/空语义要求运行期绑定真实会话且可被独立源对账，静态结构性不可承载，理由全文 = registry.runtimeParams.staticLimitation）」。
  - **影响范围**：通知级；消费方零破坏——新字段/新节全部 optional，旧消费者忽略即降级到 1.0.x 行为（降级容忍由模块10 registry.contract 契约测试〔旧九条逐字段不变〕+ e35errsem「旧消费者降级」回归锚钉死）；cherry 执行体连带（http method 白名单 GET→{GET,POST} + ProbeOutcome 可选 status 回填——services/blackbox 面，spec §九 eureka 定向改造范围）。
  - **留痕**：`.trae/documents/20260930_模块10_E35端点探活扩面.md`（改前 SHA256 = `evidence/T9N/e35/presnap_sha256.json`：registry `8f289a87…` / probes.schema `0ea9bdb8…`；红先证 = 同目录 `red_m10_e35.txt`〔18 failed〕/ `red_cherry_e35.txt`〔3 failed〕+ `red_attribution_anchor.md`）。
- probes.schema.json / probes.registry.json：**1.0.3（2026-09-30 PATCH，经 s0601，批 E34〔ledger/33 §十.10 E34 行，人类 2026-09-30 批准原表 D〕）**——N5 `target` 文案「API 23334 LISTENING」→「API server 实际监听口 LISTENING」（端口动态化表述校正）；apiPort 取值源同步改 `server.address()` 真实绑定值（cherry 侧 F3 连带——导出包如实反映本实例真实端口，多开顺延态与 owner pid 对账一致）；version 常量 1.0.2→1.0.3 同步（probes.schema const + registry version + 模块10 投影 `REGISTRY_VERSION` 三处一致）；判定规则/结构/阈值/端点零变更。
  - **变更原因**：E34 运行时取证定论——OB-27「23334 内外视角分叉」实为外部表述失真（近 10 次启动实际监听 23333，`source:'disk-cache'`；ring 实拍 `apiPort:23333`；23334 系 2026-08-07 顺延写穿的失真表述，start_dev.py 硬探 23334 连续 13 次超时 +190s 白等）。
  - **影响范围**：通知级（纯描述文本 + 取值源修正，无 schema 结构变更，消费方零影响；snapshot.schema.json 零改动——`:316` apiPort 描述本为中性「不能取证时 null 不伪造」）。
  - **留痕**：`.trae/documents/20260930_模块0_E34端口分叉与多开鲁棒性.md`（改前 SHA256 = 该档 §五 presnap 登记：registry `6d5a64f3…` / probes.schema `cda7df47…`）。
- probes.schema.json / probes.registry.json：**1.0.2（2026-09-29 PATCH，经 s0601，批 E29-β）**——N5 `target` 描述文本补「detail 增 `apiPort`/`apiHost`（消解 OB-27 端口号不可见）」；version 常量 1.0.1→1.0.2 同步（probes.schema const + registry version + 模块10 投影 `REGISTRY_VERSION` 三处一致）；判定规则/结构/阈值/端点零变更。**P2-C 端点探活扩面（桥 `/api/session/:id/message` 区分 200-empty vs 502、abort 端点）未在本批落地**——须运行期 session id 参数化，非静态 registry http 探针可表达，登记为边界（见变更档未闭合项）；`GET /api/blackbox/{pending,ledger-tail}` 已在 N4/N3 在场。
- probes.schema.json：1.0.1（阈值标定修订）；1.0.0（2026-09-18 P0 冻结）。
- probes.registry.json：1.0.1（2026-09-18 P0 冻结后 PATCH）；1.0.0（2026-09-18 P0 冻结）。
- frames.schema.json：1.0.0（2026-09-18 P0 冻结；E29-α/E29-β 均未变更——renderReport 为 invoke 非 push channel，本批无新帧通道）。
