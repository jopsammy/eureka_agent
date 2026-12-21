# anyaforger-full-wiring · 执行面（tasks.md）

```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "anyaforger-full-wiring",
  "claims": [
    {
      "id": "anyaforger-full-wiring.doc.tasks",
      "subject": {
        "kind": "document",
        "id": ".eureka/.anchors/specs/anyaforger-full-wiring/tasks.md"
      },
      "claim_type": "closure",
      "asserted_status": "已闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "Homura"
      },
      "asserted_at": "2026-12-19T17:51:28+08:00",
      "generation": 3,
      "supersedes": "anyaforger-full-wiring.doc.tasks",
      "status": "closed",
      "body_hash": "sha256:c9bcbf205b7544ae3533d2322e369e9af3b08c140f480148c689a5ace7479ffc",
      "evidence": [
        {
          "kind": "file",
          "ref": ".eureka/specs/_draft-archive/anyaforger-full-wiring/tasks.md",
          "hash": "sha256:c9bcbf205b7544ae3533d2322e369e9af3b08c140f480148c689a5ace7479ffc"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "human",
        "decided_at": "2026-12-19T17:51:28+08:00"
      },
      "valid_until": {
        "dependency": "sha256:c9bcbf205b7544ae3533d2322e369e9af3b08c140f480148c689a5ace7479ffc"
      },
      "provenance": "declared"
    }
  ]
}
```
## 〇、状态标记约定

- 三值：`已闭合` / `未闭合` / `当前不可判定`；批次级：`未开始` / `进行中` / `阻塞` / `已完成`。
- 禁止把「未开始」写成「已完成」，把「不可判定」写成「未闭合」/已完成。

## 一、任务总览（波次 / 批次）

| 波次 | [P]组 | 成员 | 装置 / 约束 |
|---|---|---|---|
| **W0** | P0 | P0 契约与授权 | Geass/s0601 + cherry-write-surface 追加；串行门 |
| **W1** | M1 | M1 模块17 core | 隔离 pytest；冻结 module17 API |
| **W2** | C1 | K1a, K1b, G1, G2, C1, U1(U1a/U1b) | 写面两两不相交（见 topology §三）；6 工作包/7 执行叶；隔离 pytest/vitest/tsc；不触活栈 |
| **W3** | K2 | K2 内核执行器 policy | 串行在 K1a 后；隔离 pytest |
| **W4** | V1 | V1 独立验证/双通道 | 证书独立叶；适配器；隔离实例（资源门） |
| **W5** | D1 | D1 文档/锚点收口 | 主线程 closeout + Homura |

**分配核对**：`W0=1 + W1=1 + W2=6 + W3=1 + W4=1 + W5=1 = 11` = topology 总点数 11；W2 执行子叶 = 7（K1a、K1b、G1、G2、C1、U1a、U1b；U1 母包拆两子叶）。

## 二、工作包任务清单（逐点勾选）

### 波次 W0

- [ ] **P0**：人类 [V]（V4）→ Homura 固定后，提交 Geass/s0601 落盘契约：`session_state_view` 1.4.0（optional canonical `axes`、tri-state、`run_id` pattern 收紧/B04）；新增 `public/schema/module17/state_envelope.schema.json` + `public/interface_stub/anyaforger_api.pyi`；补齐 `session_lifecycle`/`rm_session_columns`/`rm_terminal_columns`/`event_envelope` 漂移（`run_start_seq`/`rm_terminal_quarantine`；`rm_terminal_columns` required `resumable/error_code/fencing_token` 与 projector DDL/INSERT 二选一对齐）；更新 `public/schema/CHANGELOG.md` + `public/schema/session/CHANGELOG.md` + `public/schema/terminal/CHANGELOG.md` 与 pin；逐文件追加 `cherry-write-surface.md`（本次需写 12 文件：`EurekaAgentService.ts`/`ChildSessionCoordinator.ts`/`channels/subagentState.ts`/`BridgeProcessManager.ts`/`useSessionStatusView.ts`/`AgentSessionMessages.tsx`/renderer `subagentState.ts`/`terminalFacts.ts`/`subagentCallbacks.ts`/`useRunningDelegatedSessions.ts`/`useSubagentRunning.ts`/`blackbox/index.ts`；历史回溯：`transportHealthz.ts`/`SelfIterationTrigger.tsx`/`SpawnInstanceButton.tsx`/`EurekaTuiLauncher.ts`/`electron.vite.config.ts`/`vitest.config.ts`/`tsconfig.web.json` + 已知回归测试 7 文件；各叶新增测试由 P0 写前按名单逐文件追加，未登记不得写）；写变更档（已建 `.trae/documents/20261215_模块17_anyaforger全面接线.md`）。依赖：V4；判据 FC1；回退：保持旧 schema 并停下依赖点。

### 波次 W1

- [ ] **M1**：`modules/模块17_anyaforger-system/` 建包与实现：canonical envelope（四轴 + transport A 轴 + observer/coverage/progress/isolation/generation/last_action/reason_code/terminal_ref）+ `Decision/Exemption/PaceContract/threshold_version` 单点 + transport adapters（get_child_state/subscribe_child_state/await_child_outcome，经注入 kernel/client，无生产桩）+ 测试（红先证）。依赖：P0 接口；判据 FC2；回退：模块17包快照。

### 波次 W2（[P] 6 工作包 / 7 执行子叶并行）

- [ ] **K1a**：内核状态 emit / router / http_api 四轴 canonical：`SessionMeta` 补 `liveness/suspend_kind/run_id`（live/durable 同形）；`terminal_resumable` 三态（legacy null）；**`run_id` 跨层语义单源说明与映射表**（frame `rs<seq>` vs readmodel 整数/`run_start_seq`）；`axes_shadow` 退役/改投影并更新相关测试；`http_api` 轴字段；核消费 module17 契约（import/port）；改测试锁死旧形状的 `test_state_idempotency_redteam.py`。依赖 P0/M1；判据 FC2/FC3；回退：该叶文件快照。
- [ ] **K1b**：readmodel/projector/query/rewind/event 契约对齐：四轴列/迁移/run 身份/复合键/terminal_resumable null；*rewind 与 projector 语义同源或对拍测试*；契约测试。依赖 P0/M1；判据 FC3。
- [ ] **G1**：模块0 U0/桥/comm：**生产消费 module17 公开契约（`anyaforger_api.pyi`），装配点显式**——`u0_kernel_adapter.py` 启动/适配入口按 stub 构造注入 provider，`u0_kernel_adapter` 用 module17 做 canonical `axes` envelope 映射/校验并 compat+native 透传；`u0_http_bridge.py` 启动装配注入 provider + `/api/session`/`status` 轴透出 + `comm_health` 用 module17 transport 映射/校验真实采样/显式 unknown + healthz comm 真值（不覆盖真实采样）；schema pin 同步。依赖 P0/M1；判据 FC2/FC5。
- [ ] **G2**：模块0 守护统一：f34e terminate 路径退役（含 `f34_hang_guard` 旧 terminate、过时文案/开关）、rootStrict 只升级等待人类；`f34_guard_supervisor` 核对对齐；`bridge_guardian` 不再 health-miss 杀自有桥（仅独立死亡证据重启）；`kernel_guardian` 同原则核对/统一；`u0_aux_guardian.py`（辅助 HSG/CUI 守护）逐项处置（对齐不杀原则或显式保留/退役登记 + 测试）；`start_dev` chatbox 形态 ensure 覆盖（核/f34/桥）补齐或明确外部托管检测；阈值接 module17 policy/单源登记。依赖 M1；判据 FC4。
- [ ] **C1**：Cherry 主进程状态机（**仅 main 进程文件，不碰 renderer**）：`EurekaAgentService` watchdog/reconcile 读四轴+`terminal_resumable`（可续中断不 abort）；`reclaimed` 旧路径对齐核 v2；`lease_expired` 不作死亡证据；awaiting-human；task truth/parse axes；`channels/subagentState`/`ChildSessionCoordinator`；`BridgeProcessManager.ts`（packaged 形态）逐项处置（对齐/显式登记残余）；测试更新。依赖 P0/M1（surface 已补登）；判据 FC4/FC6。
- [ ] **U1**（**强制两子叶，独立闭合/台账**）：
  - [ ] **U1a**：cherry renderer + blackbox main：`useSessionStatusView`/`AgentSessionMessages`/renderer `subagentState`/`terminalFacts`/`subagentCallbacks`/`useRunningDelegatedSessions`/`useSubagentRunning` + `src/main/services/blackbox/index.ts`（词汇对齐，仅观察）；消费 canonical 轴（interrupted 可续语义/unknown 边界）；清理 legacy 并集矛盾；测试/tsc。依赖 P0/M1；判据 FC4/FC7。
  - [ ] **U1b**：模块12 + 模块10：`sessionStatusView`/`SessionStatusStrip`/`ClusterTreeCardModel` + `panelModel`/`orchestrator`/`types`；消费 canonical 轴展示 suspended/stalled/等待/可续；黑盒仅观察不判死声明/映射；测试/tsc。依赖 P0/M1；判据 FC4/FC7。

### 波次 W3

- [ ] **K2**：内核执行器 policy 统一（K1a 后串行改 `execution.py`）：lease/reclaim/V1/V2/V3 判死处置经 module17 policy + 独立证据；**`enqueue_resume`/自动续跑 P3 测试（可续中断自动续跑承担切呆）**；`list_sessions`/`list_sessions_start` 读面默认不 reclaim；`config.py` 阈值单点/`threshold_version`；修 stale 自愈注释矛盾、defer/reclaim 口径；**父接口：`builtin_tools.py` task_status/await_child_terminal 消费 module17 StateEnvelope/await_child_outcome**；测试红先证。依赖 K1a + M1；判据 FC2/FC3/FC4。

### 波次 W4

- [ ] **V1**：独立验证（非实施者）：逐条复算 FC1–FC10；通道 A 目标套件经 `test_entry_adapter.py`；通道 B 隔离活测（真实内核+桥+关键链路：`/state` 四轴+axes、question awaiting、interrupt/resumable、reclaim 可续、health miss 不杀、f34 无 terminate；资源门/窗口不足→BLOCKED 并出人类活测清单）；输出 `test_reports/anyaforger_full_wiring/verify.md` + `audit_reconciliation.md`（`O1–O8`/`S1–S11`/`B-C1..B-C13`/`C-C1..C-C10` + D 报告 §⑤ 潜在冲突表全部条目的消歧全集对账）；发现返修。依赖 W0–W3；判据 FC8/FC9。

### 波次 W5

- [ ] **D1**：文档/锚点收口：各变更档最终结果与四章齐；旧档 superseded 追加指针；四锚三值更新；主线程写 `current-note.md` G2 closeout；关键进展调度 Homura 固定/续更；交付前完整性校验；核对 cherry-write-surface 台账与实际改动一致。依赖 V1；判据 FC8/FC10。

> 勾选至多表示动作完成；闭合须证据（checklist.md）。

## 三、[P] 并行合法性依据（可复算）

| 组 | 依据 |
|---|---|
| P0 | 单点契约门；不同并行。 |
| M1 | 单点 API 门。 |
| W2（K1a/K1b/G1/G2/C1/U1a/U1b） | 写面逐对不相交：K1a=`session/{execution 状态帧,router,http_api,state_axes_shadow}`；K1b=`readmodel/{projector,query}`+`event/{rewind,store}`；G1=`u0_kernel_adapter`/`u0_http_bridge`/`comm_health`；G2=`f34*`/`bridge_guardian`/`kernel_guardian`/`guardian_config`/`start_dev`/`u0_aux_guardian`；C1=cherry main `EurekaAgentService.ts`/`ChildSessionCoordinator.ts`/`channels/subagentState.ts`/`BridgeProcessManager.ts`；U1a=cherry **renderer** 7 文件+`src/main/services/blackbox/index.ts`；U1b=模块12 3 文件+模块10 4 文件（terminalFacts.ts 仅 renderer，归 U1a）。无内部严格依赖（接口由 P0+M1 冻结）；装置均为隔离测试；→ 逐对复算通过。 |
| K2 | 与 K1a 共享 `execution.py` → 串行，不进 W2 并行集。 |
| V1/D1 | 单点串行。 |

## 四、逐次委派台账（逐次委派一行，字段不可删减）

> 实际 agent id 由拉起方从 task 工具返回捕获并逐字回填；禁止填状态描述/编造。未启动时保持「待启动」。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| 勘察A | — | general | anyaforger核心只读勘察 | 只读；报告路径 | `test_reports/anyaforger_audit/A_core.md` | 本 note | — | `ses_d86b69066ffedpGDc3MURp7b14` | 已完成 |
| 勘察B | — | general | 旧防呆执行器勘察 | 只读；报告路径 | `test_reports/anyaforger_audit/B_guardians.md` | 本 note | — | `ses_d86b6786affetKiEFHWYPMfceQ` | 已完成 |
| 勘察C | — | general | 会话状态机依赖链勘察 | 只读；报告路径 | `test_reports/anyaforger_audit/C_statemachine.md` | 本 note | — | `ses_d86b656abffeKzvz65oZBDMCq5` | 已完成 |
| 勘察D | — | general | 文档盘点与写面约束 | 只读；报告路径 | `test_reports/anyaforger_audit/D_docs_surface.md` | 本 note | — | `ses_d86b6376effe99yCeCwHzfqiM3` | 已完成 |
| P0 | P0 | general | 契约与授权（Geass 另经 governance_submit(contract) 派发） | topology §八 P0 | schema/interface_stub/CHANGELOG/surface（逐文件） | note/tasks | 旧 schema 保持 | 待启动 | 未开始 |
| M1 | M1 | general | 模块17 core | topology §八 M1 | 模块17 包+测试 | 报告 | 包快照 | 待启动 | 未开始 |
| 内核 lead | W2/W3 | general | 内核分支 group lead（含K1a/K1b/K2） | topology §七/§八 | K1a/K1b/K2 产物 | note | 各叶快照 | 待启动 | 未开始 |
| K1a | W2 | general | 内核状态 emit/router/http_api | topology §八 K1a | K1a 产物+测试 | 组收口包 | 叶快照 | 待启动 | 未开始 |
| K1b | W2 | general | readmodel/rewind/contract | topology §八 K1b | K1b 产物+测试 | 组收口包 | 叶快照 | 待启动 | 未开始 |
| K2 | W3 | general | 内核执行器 policy | topology §八 K2 | K2 产物+测试 | 组收口包 | 叶快照 | 待启动 | 未开始 |
| 模块0 lead | W2 | general | 模块0分支 group lead（含G1/G2） | topology §七/§八 | G1/G2 产物 | note | 各叶快照 | 待启动 | 未开始 |
| G1 | W2 | general | U0/桥/comm/healthz + module17 生产消费 | topology §八 G1 | G1 产物+测试 | 组收口包 | 叶快照 | 待启动 | 未开始 |
| G2 | W2 | general | 守护统一/f34退役/start_dev/辅助守护 | topology §八 G2 | G2 产物+测试 | 组收口包 | 叶快照 | 待启动 | 未开始 |
| Cherry lead | W2 | general | Cherry分支 group lead（含C1/U1a/U1b） | topology §七/§八 | C1/U1 产物 | note | 各叶快照 | 待启动 | 未开始 |
| C1 | W2 | general | Cherry 主进程状态机/channels/BridgeProcessManager | topology §八 C1 | C1 产物+测试 | 组收口包 | 叶快照 | 待启动 | 未开始 |
| U1a | W2 | general | cherry renderer + blackbox/index.ts | topology §八 U1 | U1a 产物+测试 | 组收口包 | 叶快照 | 待启动 | 未开始 |
| U1b | W2 | general | 模块12 + 模块10 状态消费 | topology §八 U1 | U1b 产物+测试 | 组收口包 | 叶快照 | 待启动 | 未开始 |
| V1 | W4 | general | 独立验证与双通道 | topology §八 V1 | verify/audit 报告 | checklist | 返修对应叶 | 待启动 | 未开始 |
| D1 | W5 | general | 文档收尾（四锚/current-note/Homura 由主线程执行） | topology §八 D1 | 变更档/对账 | current-note | 保留草稿 | 待启动 | 未开始 |

> 中层 group lead 自行向下创建叶时，须在新行按同一字段登记其 `task_id`（由其拉起方捕获并经中层逐字上交）。

## 五、任务依赖

- 外部：人类 [V]（V4）→ Homura 固定 → P0；Geass/s0601 人类裁决（V5）；资源门（通道 B 隔离实例）。
- 严格链：P0 → M1 → W2(MIS-2) → K1a → K2 → V1 → D1。
- 门：V4 人类锚点批准；V5 契约逐项；V6 人类活测（非本实现闭合前提，但属停点 ③）。
- 三段交接：spec §十 + note.md。

## 六、双通道测试计划（缺通道 B = 计划不完整，不得执行）

| 工作包/波次 | 通道 A（过饱和机械化） | 通道 B（提示词注入 → 端到端逐环机判） | 证据落点 |
|---|---|---|---|
| P0 | schema validate/合同测试（双向：合法载荷双通过/非法双拒绝）；pin 检查 | N/A（纯契约）；契约生效由 V1 在通道 B 间接验证 | `test_reports/anyaforger_full_wiring/` |
| M1 | pytest：envelope/decision/transport 红先证两跑；无 NotImplementedError | 由 V1 通道 B 经真实核帧/桥读取触发模块17 路径，机判 envelope 字段 | 模块17 测试 + V1 |
| K1a/K1b/K2 | pytest 临时 DB：四轴/三态/live-durable 同形/读面无 reclaim/reclaim→resumable；红先证 | 隔离实例注入 prompt 触发 turn 结束/interrupt/等待 question/租约回收→机判 `/state` 与事件终态/续跑 | `_harness/runs/` + V1 |
| G1 | pytest：U0 透传/校验、桥列表/status axes、comm/healthz 真值 | 隔离实例真实桥 `/healthz`、`/api/session/:id/state` 返回 axes；机判字段 | V1 |
| G2 | pytest 对抗：f34e 无 terminate 可达、bridge_guardian health miss 不杀、进程死才重启；红先证 | 隔离实例/子进程注入：停桥 health 不杀、kill 自有桥才重启；机判动作计数 | V1 |
| C1 | vitest/node：watchdog/reconcile 对 interrupted(resumable) 不 abort、lease_expired 非死亡、awaiting-human；红先证 | 隔离实例注入 question 挂起/中断/续跑事件，驱动 main 状态机机判不误杀 | V1 |
| U1 | vitest/tsc：四轴/axes 消费、suspended/stalled/等待/可续展示、旧并集清理 | 纯 UI 形态类验证可 UI 手法/组件挂载 + canonical payload 注入机判（不冒充行为系统） | V1 |
| V1 | 汇总复算；适配器执行 | 隔离 dev 实例（offset 领用、资源门 ≥6144MB）真实核+桥+HSG；若资源门/窗口不足→`BLOCKED(资源门)` 并出人类活测清单 | `test_reports/anyaforger_full_wiring/verify.md` |

**红线**：器械自检（reload/timeOrigin、锚点命中、注入可检索、PID/端口 owner）；新增/改判据红先证两跑；行为系统走提示词注入；BLOCKED 不写成产品红绿；单次 ≤5min。
**正式执行口径**：通道 A 目标套件与通道 B 活测经 `test_reports/_harness/test_entry_adapter.py`；通道 B 在 `mdlt-machinery` 下声明 `recipe_id=anyaforger_full_wiring_live@v1` + manifest 字段（`recipe_id/version/applies_to/phases{P0,P1,P2,P3}/evidence`），由 V1 落 `references/manifests/` 或 job 目录；缺 manifest → `BLOCKED`，不得静默降档。通道 A 单测可先用 pytest/vitest 快速迭代，最终取证复跑须过适配器。

## 七、追加批（append-only）

| 批次 | 内容 | 前置门 | 产物/证据 |
|---|---|---|---|
| 实现后遗留（如有） | V1 发现返修 / 人类活测反馈后追加批 | V1 报告/人类反馈 | 新批次行 + 证据 |

## 八、交接（三段，强制）

- (1) 工程过程：勘察四叶（task_id 已登）→ 人类裁决 → 四锚落盘 v1。
- (2) 交接状态：CP0 待 GN-004 + V4 人类 [V]；P0 未开始 · 三值 = **未闭合**。
- (3) 最终结果：11 工作包/3 中层/6 并行宽（MIS-2）；接续 = GN-004 → V4 → Homura 固定 → P0。
