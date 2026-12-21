# anyaforger-full-wiring · 结构面（topology.md）

```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "anyaforger-full-wiring",
  "claims": [
    {
      "id": "anyaforger-full-wiring.doc.topology",
      "subject": {
        "kind": "document",
        "id": ".eureka/.anchors/specs/anyaforger-full-wiring/topology.md"
      },
      "claim_type": "closure",
      "asserted_status": "已闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "Homura"
      },
      "asserted_at": "2026-12-19T17:51:28+08:00",
      "generation": 3,
      "supersedes": "anyaforger-full-wiring.doc.topology",
      "status": "closed",
      "body_hash": "sha256:53de64f24e32f4676fd98d03d09235cd5d94d5796a86f0bca28e0a6cc6a0141c",
      "evidence": [
        {
          "kind": "file",
          "ref": ".eureka/specs/_draft-archive/anyaforger-full-wiring/topology.md",
          "hash": "sha256:53de64f24e32f4676fd98d03d09235cd5d94d5796a86f0bca28e0a6cc6a0141c"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "human",
        "decided_at": "2026-12-19T17:51:28+08:00"
      },
      "valid_until": {
        "dependency": "sha256:53de64f24e32f4676fd98d03d09235cd5d94d5796a86f0bca28e0a6cc6a0141c"
      },
      "provenance": "declared"
    }
  ]
}
```
## 〇、单元定位

本单元把模块17 `anyaforger-system` 从 Phase1 旁路桩接成生产 canonical 状态/防呆统一层，并让核、模块0、Cherry、UI 的旧判死与旧状态读面按人类裁决的四轴 canonical 重核统一；是一个跨层重构整体方案，不能拆成零散补丁各自发版。

## 一、工作图总览

- **根**：`anyaforger-full-wiring`
- **分支（闭包单元）**：契约面（P0）｜模块17 本体（M1）｜内核 canonical（K1a/K1b/K2）｜模块0 通信与守护（G1/G2）｜Cherry 主进程状态机（C1）｜UI/模块12/10（U1）｜独立验证（V1）｜文档与锚点收口（D1）
- **当前工作包层**：**11 个**（P0, M1, K1a, K1b, K2, G1, G2, C1, U1, V1, D1）；其中 C1/U1 可由所属中层继续拆叶（C1a/C1b、U1a/U1b），不改变本层计数。

```mermaid
flowchart TD
  P0["P0 契约与授权"]
  M1["M1 模块17 core"]
  K1a["K1a 内核状态emit/router/api"]
  K1b["K1b readmodel/rewind/契约对齐"]
  K2["K2 内核执行器policy"]
  G1["G1 模块0 U0/桥/comm/healthz"]
  G2["G2 模块0 守护统一"]
  C1["C1 Cherry 主进程状态机"]
  U1["U1 UI/模块12/模块10"]
  V1["V1 独立验证/双通道"]
  D1["D1 文档/锚点收口"]
  P0 --> M1
  M1 --> K1a
  M1 --> K1b
  M1 --> G1
  M1 --> G2
  M1 --> C1
  M1 --> U1
  K1a --> K2
  K1a -.接口.-> K1b
  K1a -.接口.-> G1
  G1 -.接口.-> C1
  G1 -.接口.-> U1
  K1a --> V1
  K1b --> V1
  K2 --> V1
  G1 --> V1
  G2 --> V1
  C1 --> V1
  U1 --> V1
  V1 --> D1
```

**拟委派树清单**：

```
根 anyaforger-full-wiring（主线程：全局调度/人类信号/最终验收）
 ├─ P0 契约与授权（Geass/s0601 + 写面补登）
 ├─ M1 模块17 core（单中层/叶，先冻结 module17 API）
 ├─ 内核分支（中层 group lead；写面 modules/模块i/**）
 │    ├─ K1a 状态emit/router/http_api
 │    ├─ K1b readmodel/rewind/contract
 │    └─ K2 执行器policy（串行在 K1a 后）
 ├─ 模块0分支（中层 group lead；写面 modules/模块0/** + start_dev.py）
 │    ├─ G1 U0/桥/comm/healthz
 │    └─ G2 守护统一/f34退役/start_dev
 ├─ Cherry 分支（中层 group lead；cherry 受控写面 + 模块12/10）
 │    ├─ C1 主进程/watchdog/registry
 │    └─ U1 渲染/模块12/模块10
 ├─ V1 独立验证（独立叶/GN-004：不信自述）
 └─ D1 文档/锚点收口（文档叶 + 主线程 closeout/Homura）
```

## 二、从交付物反推拆点

| 交付物 | 候选点 |
|---|---|
| public schema 更新 + CHANGELOG + Geass 事务 + cherry-write-surface 补登 | P0 |
| 模块17 canonical envelope/decision/exemption/threshold/transport + 单测 | M1 |
| 核 live/durable 四轴同形 + router 补轴 + 三态/run_id + shadow 退役 | K1a |
| rm_session/rm_terminal/rewind/event 契约/迁移/测试 | K1b |
| 核 reclaim/V1/V2/V3/读面只观察/阈值单源 | K2 |
| U0 透传 axes、桥列表/status、comm_health 采样、healthz 单真 | G1 |
| f34e terminate 退役、bridge_guardian no-kill、kernel_guardian、start_dev chatbox 覆盖 | G2 |
| cherry 主进程 watchdog/reconcile/task truth/channels/ChildSessionCoordinator/BridgeProcessManager+renderer/模块12/10 对齐四轴 | C1（main）+ U1a/U1b（renderer/模块12/10） |
| cherry renderer/模块12/模块10 状态消费统一 | U1 |
| 独立复核报告、通道 A/B 证据、审计重核对账 | V1 |
| 文档 superseded 指针 + 变更档收尾 + 四锚/current-note/Homura | D1 |

**粒度双界**：`L_min` = 可独立判定并独立回退的单模块语义单元（如一个分支内的一个文件族+测试）；`S` = 单子代理一上下文可稳定完成量（≤~8 文件 + 对应测试）。P0/M1/K1a/K1b/K2/G1/G2/C1/U1 落在界内；若某叶>8 文件，由其中层/叶自行再拆下层叶（允许）。

## 三、点级矩阵（六列）

| 点 | 写面（文件/区段） | 装置 | 依赖 | 验证批次 | 上下文 | 独立闭合判据 |
|---|---|---|---|---|---|---|
| **P0** | **经 Geass/s0601 落盘**：`public/schema/terminal/session_state_view.schema.json`（1.4.0 新增 optional canonical `axes`、tri-state/`run_id` pattern 收紧、B04）、`public/schema/session/{session_lifecycle,rm_session_columns,rm_terminal_columns}.schema.json`（`run_start_seq`/`rm_terminal_quarantine` 补齐；`rm_terminal_columns` required `resumable/error_code/fencing_token` 与 projector DDL/INSERT 冲突二选一对齐；`terminal_resumable` 三态/null 语义）、`public/schema/prokaryon/event_envelope.schema.json`（`run_start_seq`/quarantine 补齐）、新增 `public/schema/module17/state_envelope.schema.json`（canonical 四轴 + transport A 轴 + `observer/coverage/progress/isolation/generation/last_action/reason_code/terminal` 引用）、`public/interface_stub/anyaforger_api.pyi`（模块17 对外接口/port 注入契约）、`public/schema/CHANGELOG.md` + `public/schema/session/CHANGELOG.md` + `public/schema/terminal/CHANGELOG.md` 与 pin；**非 public 逐文件追加 surface 表**：本次需写（`EurekaAgentService.ts`、`ChildSessionCoordinator.ts`、`channels/subagentState.ts`、`BridgeProcessManager.ts`、`useSessionStatusView.ts`、`AgentSessionMessages.tsx`、renderer `subagentState.ts`、`terminalFacts.ts`、`subagentCallbacks.ts`、`useRunningDelegatedSessions.ts`、`useSubagentRunning.ts`、`blackbox/index.ts`）；历史已改未列名回溯（`transportHealthz.ts`、`SelfIterationTrigger.tsx`、`SpawnInstanceButton.tsx`、`EurekaTuiLauncher.ts`、`electron.vite.config.ts`、`vitest.config.ts`、`tsconfig.web.json`、已知回归测试 `EurekaAgentService.watchdogAwaitingHuman.test.ts`/`EurekaAgentService.m17StalledNoDeath.test.ts`/`EurekaAgentService.phase0WatchdogReclaim.test.ts`/`EurekaAgentService.stateIdempotency.redteam.test.ts`/`EurekaAgentService.p3SlowIsUnknown.test.ts`/`EurekaAgentService.w5WatchdogTreeExempt.test.ts`/`useSessionStatusView.anyaforger.test.ts`）；实施新增测试文件由 P0 在写前按叶提交名单逐文件追加（**不得通配授权；未登记者不得写**）；变更档 `.trae/documents/20261215_模块17_anyaforger全面接线.md` | 无（契约/文档） | V4 人类 [V]；Geass/governance_submit；cherry 授权（已给） | VB-0 | 隔离 | 当 Geass 落盘后，schema/interface_stub 版本/CHANGELOG/pin 齐，`validate_contract` 通过；cherry 实改文件全部在 surface 表有对应行；可复算 |
| **M1** | `modules/模块17_anyaforger-system/**`（新包/state_envelope 重写/decision/exemption/threshold/transport adapters/测试） | 无（纯策略/契约测试） | P0 接口；消费方接口表 | VB-1 | 隔离 | 当 pytest 跑模块17 测试（红先证两跑），生产接口无 `NotImplementedError`，canonical envelope 由四轴+transport 派生、决策函数覆盖不杀/可豁/阈值单源，可复算 |
| **K1a** | `modules/模块i_EurekaProkaryon/session/execution.py`（状态帧/轴生成处）、`session/router.py`（SessionMeta/_sync/frame/list_row/state）、`session/http_api.py`（_axis_fields/state/status）、`session/state_axes_shadow.py`（退役/改投影，如涉及）、对应 `session/test_*` | 隔离 pytest（临时 DB） | P0 schema；M1 API | VB-2 | 隔离 | 当 live `/state` 与 durable `/state` 同形且含 liveness/suspend_kind/run_id/terminal_resumable 三态；列表/status 读面默认无 reclaim；旧锁轴测试更新并红先证；可复算 |
| **K1b** | `modules/模块i_EurekaProkaryon/readmodel/projector.py`、`readmodel/query.py`、`event/rewind.py`、`event/store.py`（如需）、迁移脚本/测试 | 隔离 pytest（临时 DB） | P0 schema；M1 语义；K1a 接口（字段定义） | VB-2 | 隔离 | 当投影/rewind/query 对四轴、terminal_resumable 三态、run 身份/复合键与 schema 一致，新增契约测试红先证转绿，既有回归不新增失败；可复算 |
| **K2** | `modules/模块i_EurekaProkaryon/session/execution.py`（lease/reclaim/V1V2V3/读面只观察处，K1a 之后串行）、`session/config.py`（阈值读 module17 单源）、`builtin_tools.py`（**必须**：task_status/await_child_terminal 消费 module17 StateEnvelope/await_child_outcome，父接口生产调用点）、对应测试 | 隔离 pytest（临时 DB；可选故障注入） | K1a 完成；M1 policy | VB-3 | 隔离 | 当 reclaim/V1/V2/V3/lease 的判死处置全部经 module17 policy/独立证据，P3 自动续跑验证，读面（state/list/status）无 reclaim 副作用，父接口消费 module17 有测试，旧注释/矛盾修复并有红先证测试；可复算 |
| **G1** | `modules/模块0_核适配层/u0_kernel_adapter.py`、`u0_http_bridge.py`、`comm_health.py`、相关测试；**生产调用动作：`u0_kernel_adapter`/`u0_http_bridge` 消费 module17 公开契约（`anyaforger_api.pyi`）做 canonical `axes` envelope 映射/校验；`comm_health` 消费 module17 transport 映射/校验（A 轴）** | 隔离 pytest + 本地 mini bridge/HTTP stub（不动活栈） | P0 schema/interface_stub；M1 | VB-3 | 隔离 | 当 U0 compat/native 真实透传 canonical `axes`（含 `session_state_view` 1.4.0 校验）且存在 module17 生产调用点，桥 `/api/session`/`status` carry 轴，comm_health 五通道真实/显式 unknown 且 `/healthz` 单真不覆盖，测试红先证转绿；可复算 |
| **G2** | `modules/模块0_核适配层/f34_eureka_guard.py`、`f34_hang_guard.py`（terminate 退役）、`f34_guard_supervisor.py`、`bridge_guardian.py`、`kernel_guardian.py`、`guardian_config.py`、`start_dev.py`（chatbox ensure 分支）、`u0_aux_guardian.py`（辅助 HSG/CUI 守护逐项处置：对齐不杀原则或显式登记保留/退役）、对应测试 | 隔离 pytest；可起隔离 stub/owned 临时进程 | M1 policy；P0（如需新契约） | VB-3 | 隔离 | 当 f34e 旧 terminate 路径物理/逻辑退役（无调用可达，测试断言 terminate_calls=0 在所有默认/rootStrict 场景）、bridge_guardian 健康 miss 不再杀自有桥（仅独立死亡证据重启）、kernel_guardian 同原则、辅助守护有逐项处置+测试、chatbox ensure 覆盖有测试；可复算 |
| **C1** | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（K/AY/BA/BB 等相关区段）、`src/main/services/agents/services/channels/ChildSessionCoordinator.ts`、`src/main/services/agents/services/channels/subagentState.ts`、`src/main/services/BridgeProcessManager.ts`（packaged 形态处置/对齐登记；见 B 报告 #6）、相关测试（含 `EurekaAgentService.watchdogAwaitingHuman.test.ts`/`m17StalledNoDeath.test.ts`/`phase0WatchdogReclaim.test.ts`/`EurekaAgentService.stateIdempotency.redteam.test.ts` 等，须 P0 逐文件补登） | 隔离 vitest/node（不重启活 Cherry） | P0 schema + P0 surface 补登；M1 语义 | VB-4 | 隔离 | 当 `interrupted(resumable=true)` 不触发 failed/abort、lease_expired 不作死亡证据、reclaimed 旧路径对齐、watchdog/awaiting-human/task truth/registry 契约测试红先证转绿且无新增失败、BridgeProcessManager 有处置结论；可复算 |
| **U1** | **由 Cherry lead 强制拆两子叶（各自≤8文件、独立闭合、台账分行）**：**U1a** = cherry renderer `src/renderer/src/pages/agents/hooks/useSessionStatusView.ts`、`src/renderer/src/pages/agents/components/AgentSessionMessages.tsx`、`src/renderer/src/services/subagent/subagentState.ts`、`terminalFacts.ts`、`src/renderer/src/services/messageStreaming/callbacks/subagentCallbacks.ts`、`src/renderer/src/hooks/agents/useRunningDelegatedSessions.ts`、`useSubagentRunning.ts`、`src/main/services/blackbox/index.ts`（词汇对齐，仅观察）；**U1b** = 模块12 `src/domain/sessionStatusView.ts`、`src/view/SessionStatusStrip.tsx`、`src/view/ClusterTreeCardModel.ts` + 模块10 `src/ui/panelModel.ts`、`src/collector/orchestrator.ts`、`src/collector/types.ts`、`src/shared/types.ts`；两子叶各自对应测试 | 隔离 vitest/tsc（不启 GUI） | P0 schema；M1 语义；G1 payload 接口 | VB-4 | 隔离 | 当所有状态展示消费 canonical 轴/axes（suspended/stalled/awaiting/可续 tri-state），旧 legacy 并集无矛盾、黑盒仅观察不做判死且词汇有映射、两子叶测试红先证转绿且 tsc/相关套件通过；可复算 |
| **V1** | `test_reports/anyaforger_full_wiring/**`（verify.md、audit_reconciliation.md、runs/）；不改产品代码（发现问题返修，不自行闭合） | 适配器执行、临时实例/隔离端口（资源门用） | 全部实现点完成 | VB-5 | 独立（不见实施方结论） | 当独立验证叶对 FC1–FC10 逐条复算、通道 A 套件经适配器 PASS（或列 BLOCKED 原因）、通道 B 隔离活测 PASS/BLOCKED 有据、发现均返修/登记；可复算 |
| **D1** | `.trae/documents/20261215_*.md`（变更档收尾 + superseded 指针）、`test_reports/anyaforger_full_wiring/**`；主线程写 `current-note.md`；Homura 固定/续更 | 无 | V1 PASS；全部实现 | VB-5 | 隔离 | 当所有变更档四章/最终结果齐、旧档 superseded 指针齐、audit_reconciliation 逐项无遗漏、四锚三值更新、current-note G2 closeout 同步、Homura 锚点 sync 完成；可复算 |

## 四、冲突图（边型四分类）

| 关系 | 点对 | 边型 | 处理 |
|---|---|---|---|
| 严格依赖 | P0 → M1 | 串行边 | P0 契约冻结后再 M1 |
| 严格依赖 | M1 → K1a/K1b/G1/G2/C1/U1 | 串行边 | M1 API 冻结后再并行 |
| 共享写面 `execution.py` | K1a ↔ K2 | 串行边 | K1a 完成后 K2 |
| 同目录不同文件 | K1a ↔ K1b | 并行边（接口风险） | 字段/语义以 P0+M1 契约为准，禁各自改名 |
| 同目录不同文件 | G1 ↔ G2 | 并行边 | 写面文件不相交：G1=u0_kernel_adapter/u0_http_bridge/comm_health；G2=f34*/bridge_guardian/kernel_guardian/guardian_config/start_dev |
| 同目录不同文件 | C1 ↔ U1 | 并行边 | 写面不相交；cherry-write-surface 逐文件授权，写前核对无并发改同文件 |
| 接口依赖 | K1a/K1b → G1 → C1/U1 | 弱接口边 | 以 schema `axes` 字段与示例帧为准（P0 冻结）；实现可并行但集成测试后置 |
| 共享文档目录 | P0/D1 ↔ 所有叶 | 调度边 | 每叶先写自己的变更档（文件名按变更主题，不相交）；D1 最后汇总；避免同文件并发 |
| 无关系 | K2 ↔ G1/G2/C1/U1；G2 ↔ C1/U1；K1b ↔ G2 | 并行边 | 进入独立集 |
| 共享活栈/核/桥 | 所有测试 ↔ 现状活栈 | 调度边 | 禁止动活栈；隔离临时目录/端口/DB；资源门 |
| 模块12 `src/domain/**`（f27 独占） | U1 ↔ 模块12 owner | 调度边 | 改前向 f27/owner 取得 ack/令牌，仅改指明区段，不碰他支线区段 |
| `start_dev.py` 并发任务改面 | G2 ↔ 其他并发任务 | 调度边 | 写前/写后记录文件 hash；发现并发漂移先协调/静默窗，不覆盖他方 hunk |
| cherry 多支线共享文件区段（`EurekaAgentService.ts` 等） | C1/U1 ↔ 其他支线 | 调度边 | 逐文件/区段令牌；同一文件同时只一个叶写；写前读最新原文按区段替换 |

## 五、最大独立集（MIS）+ 宽度声明

```
MIS-0 = { P0 }                                  （1 点，契约门）
MIS-1 = { M1 }                                  （1 点，API 门）
MIS-2 = { K1a, K1b, G1, G2, C1, U1 }            （6 点）
MIS-3 = { K2 }                                  （K1a 后；可与尚未收尾的 G1/G2/C1/U1 并行，若其完成则并入）
MIS-4 = { V1 }                                  （1 点，全部完成后）
MIS-5 = { D1 }                                  （1 点）
```

- **逐对复算**：MIS-2 六点写面逐对不相交（见 §三）；无内部严格依赖；装置均为隔离 pytest/vitest/tsc，可共存；共享接口以 P0+M1 冻结点约束。
- **B4 取最大核对**：6 点为结构机会；实际宽度受主线程注意力/资源门约束可收窄（资源紧张时减宽不删层）。
- **宽度声明**：结构可并行宽 = `6` 工作包（MIS-2）/ `7` 执行叶（U1 强制拆 U1a/U1b）；按工作包复算与按执行叶复算口径在此统一；实际宽度按资源/注意力动态调度。

## 六、调度设计（共享装置 / 共享写面）

| 共享面/装置 | 调度设计 |
|---|---|
| `public/schema` 契约 | P0 单点串行：由 Geass/s0601 一次性落全部所需变更（或按依赖顺序提交），M1 与各叶只读消费并 pin 版本 |
| `execution.py` | 令牌：K1a 先完成状态帧/读面区段 → K2 再改 lease/reclaim/安全阀/读面调用 |
| `cherry-write-surface.md` | P0 追加逐文件行后，各 cherry 叶写前核对；同文件不同区段若需多叶则串行令牌 |
| 活栈（核 23336/桥 8770/Cherry GUI） | 本次**不启停、不杀**；测试用隔离 pytest 临时 DB、vitest、临时 HTTP/进程；活测用隔离 offset 实例（资源门通过才起），失败/资源不足→BLOCKED |
| 文档/变更档 | 各叶按主题写独立 `.trae/documents/20261215_模块N_*.md`；D1 只补收尾/汇总不与实施叶同文件 |
| 独立验证 | V1 不使用实施方自述；由独立叶执行/复算，证据落 `test_reports/anyaforger_full_wiring/` |

## 七、委派结构与深度

| 分支 | ① 闭包证据 | ② 接口证据 | ③ 净收益 | 结论 |
|---|---|---|---|---|
| P0 | schema/授权表独立闭合 | 接口=schema 版本与字段冻结 | 避免下游各自造字段 | 叶/Geass |
| M1 | module17 包独立测试闭合 | 接口=canonical envelope/decision API | 先冻结后并行 | 叶/中层 |
| 内核分支 | K1a/K1b/K2 各自测试闭合 | 写面跨 execution.py/router/projector | 统一调度串并行（K1a→K2） | 建中层 group lead（子代理承载） |
| 模块0分支 | G1/G2 各自测试闭合 | 写面 start_dev/f34/bridge/comm | 文件级隔离 + 统一验收 | 建中层 group lead |
| Cherry 分支 | C1/U1 各自测试闭合 | cherry-write-surface 逐文件 + 模块12/10 | 统一授权/写前核对 | 建中层 group lead |
| V1 | 独立验证报告 | 读全部产物/证据 | 独立性价值 | 独立叶 |
| D1 | 文档/锚点收口 | 汇总 | 主线程 closeout 义务 | 主线程 + 文档叶 |

**深度**：根 → 3 个模块分支中层 → 叶（最深 3 层，允许中层自行再拆若单点>上下文上界）；V1/D1 直派。每加一层均过闭包/接口/净收益三问。

**中层组级收口包（每分支 lead 必须返回，消费者=主线程/V1）**：① 本组工作包逐点三值与证据路径；② 组级契约/接口变更摘要（含 schema pin/字段）；③ 红先证两跑记录与回归结果（含既有失败清单）；④ 残差/未闭合项（显式）；⑤ task_id 台账（含自建下级叶）；⑥ 写面清单与 hash 前后（逐文件）。**强制子叶拆分（不条件触发）**：Cherry lead 必须将 U1 拆为 **U1a（cherry renderer 7 文件 + `blackbox/index.ts`）与 U1b（模块12 3 文件 + 模块10 4 文件）** 两个子叶，各自独立闭合与台账；C1 若单叶>8 文件/上下文上界，须拆 C1a（`EurekaAgentService.ts`）/C1b（`ChildSessionCoordinator.ts`+`channels/subagentState.ts`+`BridgeProcessManager.ts`）并登记台账（写面边界按文件族拆，禁止通配）。

**审查密度声明（SP-09）**：契约（P0）→ GN-004/Geass + 人类裁决；每个实现叶 → 红先证两跑 + 相关回归；跨叶集成 → V1 独立验证叶全量复算；高风险/不可逆面（f34e 退役、bridge_guardian 杀策略、Cherry abort 语义、读面副作用）→ 额外对抗用例 + 独立复算。依据：契约/跨进程状态错误漂移风险高、影响面跨核/模块0/Cherry/UI；纯文档收尾点不增配。

## 八、逐点委派就绪 brief（摘要，派发时展开为七项契约）

- **P0**：边界=public schema/interface_stub via Geass + cherry-write-surface 逐文件追加 + 变更档；接口=提供冻结后的 schema 版本/字段清单/API stub 给所有叶；判据=FC1；禁区=不得直写 public、不得改未授权 cherry 源码。
- **M1**：边界=`modules/模块17_anyaforger-system/**`；接口=按 `public/interface_stub/anyaforger_api.pyi` 实现公开导出（`AnyAForgerProvider` 协议 + `create_provider(config)->AnyAForgerProvider` 工厂 + canonical envelope/decision/exemption/threshold/transport 函数），冻结装载方式（适配层经公开工厂/公开入口构造，不触私有实现）；判据=FC2；禁区=不得 import 核内部实现，不得依赖活栈。
- **K1a**：边界=`session/execution.py` 状态帧区/`session/router.py`/`session/http_api.py`/`state_axes_shadow.py` + tests；接口=消费 P0 schema + M1 契约；判据=FC2/FC3；禁区=不得改 readmodel/event 文件（K1b 写面）。
- **K1b**：边界=`readmodel/projector.py`/`query.py`/`event/rewind.py`/`event/store.py`（如需）+ tests/迁移；接口=消费 K1a 字段契约；判据=FC3；禁区=不重叠 K1a。
- **K2**：边界=K1a 后 `execution.py` lease/reclaim/V1-V3/读面调用/`config.py`/`builtin_tools.py`（**父接口 task_status/await_child_terminal 消费 module17**）+ tests；接口=M1 policy；判据=FC2/FC3/FC4。
- **G1**：边界=`u0_kernel_adapter.py`/`u0_http_bridge.py`/`comm_health.py`+tests；接口=P0 schema/`anyaforger_api.pyi`+M1；**装配入口：`u0_kernel_adapter.py` 初始化处与 `u0_http_bridge.py` 启动装配处调用 `create_provider(config)` 并注入，`comm_health.py` 经公开映射函数/适配器调用；生产动作=三文件消费 module17 公开契约做 canonical axes envelope 映射校验 + comm transport 映射**；判据=FC2/FC5。
- **G2**：边界=`f34_eureka_guard.py`/`f34_hang_guard.py`/`f34_guard_supervisor.py`/`bridge_guardian.py`/`kernel_guardian.py`/`guardian_config.py`/`start_dev.py`/`u0_aux_guardian.py`+tests；接口=M1 policy；判据=FC4。
- **C1**：边界=cherry 主进程 `EurekaAgentService.ts`/`ChildSessionCoordinator.ts`/`channels/subagentState.ts`/`BridgeProcessManager.ts` 及 P0 名单内相关测试；接口=P0 schema+M1+桥 payload；判据=FC4/FC6。
- **U1（母包，强制拆两子叶）**：**U1a** 边界=cherry renderer `useSessionStatusView.ts`/`AgentSessionMessages.tsx`/`subagentState.ts`/`terminalFacts.ts`/`subagentCallbacks.ts`/`useRunningDelegatedSessions.ts`/`useSubagentRunning.ts` + `src/main/services/blackbox/index.ts`（词汇对齐）+ tests；**U1b** 边界=模块12（`sessionStatusView.ts`/`SessionStatusStrip.tsx`/`ClusterTreeCardModel.ts`）+模块10（`panelModel.ts`/`orchestrator.ts`/`types.ts`）+ tests；接口=canonical payload；判据=FC4/FC7。**`terminalFacts.ts` 仅 renderer 文件归 U1a，C1 不写。**
- **V1**：边界=只写 `test_reports/anyaforger_full_wiring/**`；读全部产物；判据=FC9；独立、不采信实施自述。
- **D1**：边界=变更档收尾/superseded 指针/对账报告；主线程 closeout；判据=FC8/FC10。

**证据落点（双落点）**：各叶主落点 = 各自测试/实现文件；第二落点 = `tasks.md` 台账 + `test_reports/anyaforger_full_wiring/`；主线程写入 `note.md`。

## 九、接口表（跨界边）

| 相邻单元 | 我产出 | 我依赖 | 共享面 |
|---|---|---|---|
| P0 ↔ 所有 | 冻结 schema 版本/字段/permission 表 | 人类授权、Geass | public schema / surface 文档 |
| M1 ↔ 核/模块0/Cherry | module17 canonical envelope/decision API | P0 schema | 模块17 包 + 契约 |
| K1a/K1b ↔ G1 | canonical `/state` payload + docs | P0 schema | kernel↔bridge HTTP |
| G1 ↔ C1/U1 | `axes` payload + `/healthz.comm` + list/status 轴 | P0 schema | bridge API / healthz |
| G2 ↔ K2/M1 | policy decision 语义 | M1 policy | 阈值/决策契约 |
| C1 ↔ U1 | state parsing/registry 语义 | canonical payload | cherry main/renderer IPC |
| V1 ↔ 所有 | 验证结论/返修项 | 产物+证据 | 证据域 |
| D1 ↔ 主线程/GN-004/Homura | 汇总结论/锚点 | V1 | 文档/锚点 |

## 十、失败回退锚点

| 点 | 回退锚点 |
|---|---|
| P0 | 未落盘/被驳回→保持旧 schema，停止依赖点 |
| M1 | 只回退模块17包内文件到变更前快照；不触其它模块 |
| K1a/K1b/K2 | 回退该叶写前快照（变更档记录文件清单/hash） |
| G1/G2 | 同上；不动活栈 |
| C1/U1 | 同上；cherry 文件回退需与主线程核对 |
| V1 | 发现缺陷→返回对应叶修复并重跑（不闭合） |
| 单元级 | 若核心方向被证伪（如 schema 无法落盘）→ 停下、回 V2/V4 请示人类 |

## 十一、树级自检（A–F）

- A 结构完整：每点有独立闭合判据且双向覆盖（见 spec §三核对）；矩阵六列填满；边已标型。
- B 并行合理：MIS-2 六对逐对写面不相交；K1a→K2 是唯一硬串行；未缩宽（结构宽=6）。
- C 调度：public schema 由 P0 单写；execution.py K1a→K2 串行；活栈禁动；文档分文件。
- D 可复算：矩阵/冲突/MIS 可按文件路径复算；假设清单单列。
- E 风险：各点有回退；重开条件在 §十三；J8/J10 约束证据与闭合声明；审查密度声明见 §七。
- F 树级：中层只做组级协调不越级闭合；V1 独立；D1/current-note 归主线程。

## 十二、假设清单（推断项不得用于合并/拆分）

**已验证**：四份勘察报告 A/B/C/D 的 file:line 证据；四条旧机制/两套词表/多处矛盾；现状活栈进程清单；schema 版本；cherry-write-surface 现状；用户三项裁决。
**推断（需在实施点验证，不得当作已成立）**：Geass 可落所需 schema 变更（流程可能需人类逐项批准）；部分测试套件可全部隔离跑通（可能有既有失败）；通道 B 可在资源门通过时起隔离实例；模块17 与核/模块0 的边界可按 `public/interface_stub/anyaforger_api.pyi` 契约 + 启动/适配层 provider 注入实现（P0 落 stub → M1 实现 factory → K1a/K2/G1 在各自装配点注入；不 import 模块17 私有实现）。

## 十三、重开条件

| 触发 | 动作 |
|---|---|
| 人类拒绝某 schema/授权 | 重评 P0 及其下游（M1/各叶是否可降级为内部接线） |
| 发现新设计分叉（如四轴字段不能承载某语义） | 暂停相关点，回主线程 question；不自行改 canonical |
| 活栈/资源门导致无法验证 | 调低宽度或转隔离验证；不删层；必要时登记 BLOCKED + 停点 |
| 实现叶发现勘察假设错误（file:line 不成立） | 更新 topology 该点写面/回退，向主线程报告 |

## 十四、变更区（append-only）

> v1（2026-12-15）：初版四锚拓扑。
> v2（2026-12-15）：按 GN-004 二轮反馈：C1/U1 写面彻底互斥（renderer 归 U1a、模块12/10 归 U1b）；G1 增 module17 生产调用动作；P0 surface 逐文件显式；K2 父接口去"如需"；强制 U1a/U1b 拆分；假设清单改 contract+provider 注入。
> v3（2026-12-15）：按 GN-004 三轮反馈：清 C1/terminalFacts 残留归属；schema 字段枚举统一；宽度口径 6 工作包/7 执行叶；G1 装配点写清文件入口。

## 十五、交接（三段，强制）

- (1) 工程过程：勘察 A/B/C/D → 人类裁决 V1–V3 → 落盘 `spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md`。
- (2) 交接状态：CP0 规划产物已落盘，**待 GN-004 审查 + 人类 [V]（V4）** · 三值 = **未闭合**。
- (3) 最终结果：拓扑 11 工作包、MIS 宽 6、写面/接口表/回退齐备；接续 = GN-004 → 人类 [V] → Homura 固定 → P0 开工。
