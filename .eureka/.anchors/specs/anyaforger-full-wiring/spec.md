# anyaforger-full-wiring · 定形面（spec.md）

```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "anyaforger-full-wiring",
  "claims": [
    {
      "id": "anyaforger-full-wiring.doc.spec",
      "subject": {
        "kind": "document",
        "id": ".eureka/.anchors/specs/anyaforger-full-wiring/spec.md"
      },
      "claim_type": "closure",
      "asserted_status": "已闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "Homura"
      },
      "asserted_at": "2026-12-19T17:51:28+08:00",
      "generation": 3,
      "supersedes": "anyaforger-full-wiring.doc.spec",
      "status": "closed",
      "body_hash": "sha256:a70497da814482cbac840723bb4f59115db708aaad51b715375d4291790d5009",
      "evidence": [
        {
          "kind": "file",
          "ref": ".eureka/specs/_draft-archive/anyaforger-full-wiring/spec.md",
          "hash": "sha256:a70497da814482cbac840723bb4f59115db708aaad51b715375d4291790d5009"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "human",
        "decided_at": "2026-12-19T17:51:28+08:00"
      },
      "valid_until": {
        "dependency": "sha256:a70497da814482cbac840723bb4f59115db708aaad51b715375d4291790d5009"
      },
      "provenance": "declared"
    }
  ]
}
```
## 〇、元信息

| 字段 | 值 |
|---|---|
| 任务标识 | `anyaforger-full-wiring` |
| 分级 | `L2` |
| 版本 | `v1` |
| 建立日期 | `2026-12-15` |
| 三值状态 | `未闭合` |
| 规划执行者 | 主线程（集群根） |
| 独立审查 | GN-004 首轮阻断（HARD×5）→ 二轮阻断（HARD×2）→ 三轮阻断（HARD×1 写面残留）→ 已逐项修正待四轮完整重审 |

## 一、Why（目的与价值）

- **目的**：把 2026-12-11 立项的模块17 `anyaforger-system` 从「只有 `state_envelope.py` 类型/纯函数/桩、无生产 consumer」的旁路，真正接成运行时防呆与状态语义的统一承接层；同时把散落在核/模块0/Cherry/UI 的旧防呆、旧状态读面与旧修复按人类 2026-12-15 裁决的 canonical 统一过一次，消除多判死源、同名异义词表与读写路径矛盾。
- **人类已裁决（2026-12-15，本轮 question 答复）**：
  1. **四轴为 canonical**：`lifecycle`(starting/running/completed/failed/interrupted) × `liveness`(active/suspended/stalled) × `suspend_kind`(task/question/io/phase) × `transport`(normal/reconnecting/abnormal/disconnected_confirmed) + `terminal_resumable`（true/false/null 三态）为唯一会话/run 状态真相；模块17 重建为统一策略/决策/信封/阈值单点并**真实生产接线**；12-11 的 shadow 三轴（alive/unknown/dead、active/closed）退役为兼容投影或迁入 canonical，不再与四轴同台判死。
  2. **授权 s0601 + cherry 逐文件列入**：授权按 s0601 流程经 Geass 落盘所需 `public/schema` 变更；授权将本次所需已/未列名 cherry 文件逐条补入 `cherry-write-surface.md` 后写入（逐文件、不泛化），`.eureka/.anchors` 仍归 Homura。
  3. **f34e 统一不杀、退役旧 terminate**：无独立死亡证据永不 terminate；rootStrict 到期只升级/等待人类；由核 V1/V2 可续中断 + 自动续跑承担切呆；物理删除/关死旧 terminate 路径与过时文案。
- **价值判据**：
  1. 运行时每个防呆执行器（lease/reclaim、V1/V2/V3、kernel_guardian、f34e、bridge_guardian、Cherry watchdog）都能指出唯一 canonical oracle，且不存在「slow/unknown/health-miss 直接杀」的自造判死；
  2. 模块17 有真实生产 import/调用链与契约（不再是自测岛），`state_envelope` 不再有 `NotImplementedError` 生产桩；
  3. 12-13～12-15 关于会话状态机的修复全部按四轴 canonical + anyaforger 策略层重核/重跑，审计报告 C 报告的 `C-C1..C-C10` 与 B 报告 `B-C1..B-C13` 冲突全部关闭或有据处置；
  4. 所有修改经通道 A 红先证/回归与通道 B 隔离活测（或如实登记 BLOCKED + 人类活测清单），独立复核 PASS。

## 二、不变量（基线，少变）

| # | 不变量 | 理由 |
|---|---|---|
| J1 | **四轴 canonical 单源**：`lifecycle/liveness/suspend_kind/transport/terminal_resumable` 为唯一状态真相；不再存在与大模型并行的第二套判死 oracle；模块17 是策略/决策/阈值/信封的统一承接层。 | 多判死源与同名异义是本次事故与状态漂移的根因；两套 liveness 并存必然误判。 |
| J2 | **unknown≠dead / slow≠dead / transport-never-terminal / closed≠dead**：传输/健康 miss/沉默/旧租约 fencing 永不直接终止或判死；`dead` 只来自独立死亡证据（进程退出/独立终态）；`lease_expired` 只是 fencing。 | 12-11/12-12 anyaforger 冻结原则；旧桥守护 health-miss 杀、Cherry lease_expired 当死亡证据均违反。 |
| J3 | **事件账本唯一真相 + 终态单调锁存 + 终态恰一次**：终态只由 run 显式 terminal 事件写；非投影器不得直写；恢复路径只 append 事件；`interrupted` 必须带 `resumable` 三态（legacy 缺省 `null`，不得臆测 false）。 | 12-13 四轴设计硬不变量。 |
| J4 | **读路径只观察**：`/state`、列表首屏、`/session/status` 等读面不得产生 reclaim/终态副作用；维护/回收走显式路径。 | 12-11 Phase0 K2；B 报告 C6 证明列表首屏仍 sweep，须修。 |
| J5 | **模块17 必须是生产参与者**：生产链路（核/模块0/桥/UI/父接口至少各一条）真实 import 或经契约消费模块17；生产桩清零；`StateEnvelope` 有 public schema 契约。 | 用户核心诉求；当前模块17 只是 stub。 |
| J6 | **受保护面纪律**：`public/**` 只经 s0601/Geass + 人类裁决；cherry 仅逐文件列名区段；`.eureka/.anchors` 归 Homura；不得直写 rules/AGENTS 等保护面。 | AGENTS §4.1/4.1.1/4.2.1/4.5；本轮已获授权但不豁免流程与逐文件边界。 |
| J7 | **共享资源安全**：不按名/端口模糊杀；共享核/桥/guardian 重启须协同；只清理自起 PID/实例；测试用隔离实例/临时 DB。 | AGENTS §4.15/§4.16；当前有人类活栈在跑。 |
| J8 | **证据纪律**：新增/修改判据必须红先证两跑；证据经 `test_entry_adapter.py`（正式执行/复算）；不得以自述/自审闭合；独立复核外置。 | rules-MDLT + G0。 |
| J9 | **旧机制可追溯退役**：被替代的旧判据/阈值/flag 要么迁移到模块17 policy，要么显式退役并写明替代；不得保留互相矛盾的注释/开关/文档；旧变更档追加 superseded 指针（不改写原文）。 | 用户要求「全面把旧防呆机制修干净」；B/C/D 报告列出多处假退役/文档矛盾。 |
| J10 | **不自称全局闭合**：实现+通道 A + 独立复核可判 program-level；通道 B 隔离活测/D 人类 GUI 活测未做时须如实登记未闭合与停点。 | rules-0/5/7-a；人类活测是停点 ③。 |

### 2.1 [V] 价值判断节点

| # | [V] 节点 | 触发时机 | 状态 |
|---|---|---|---|
| V1 | canonical 模型选择（四轴 vs 三轴）与范围 | 规划前 | **已过**（人类 2026-12-15 答：四轴为 canonical） |
| V2 | 受保护写面授权（public s0601 / cherry 逐文件） | 规划前 | **已过**（人类 2026-12-15 答：授权 s0601 + cherry 逐文件列入） |
| V3 | f34e rootStrict 终止语义 | 规划前 | **已过**（人类 2026-12-15 答：统一不杀、退役旧 terminate） |
| V4 | 四锚定稿人类批准（L2 第二闸门） | 本锚点落盘 + GN-004 无 HARD 后 | **待过** |
| V5 | s0601 契约变更逐项人类裁决（按治理流程） | P0 提交 Geass 时 | **未开始** |
| V6 | 人类活测签收（重启后通道 B/GUI） | 实现+隔离测试后 | **未开始**（停点 ③） |

## 三、闭合判据（每条挂独立证据，见 checklist.md）

| # | 闭合判据 | 承载工作包 | 证据形态 |
|---|---|---|---|
| FC1 | 公共契约落盘且无漂移：`session_state_view` 新增 canonical `axes`（optional）与 tri-state/run_id 收紧、`module17/state_envelope.schema.json`（**canonical 四轴 + transport A 轴 + observer/coverage/progress/isolation/generation/last_action/reason_code/terminal 引用**；不恢复 12-12 已被四轴取代的 `SessionLifecycle.abnormal` 枚举）、`public/interface_stub/anyaforger_api.pyi`（模块17 对核/模块0 公开接口契约，含 transport port 注入）；**显式补齐 D 报告已知漂移**：`rm_session_columns`/`rm_terminal_columns`/`event_envelope` 的 `run_start_seq`/`rm_terminal_quarantine`，`rm_terminal_columns` required `resumable/error_code/fencing_token` 与 projector DDL/INSERT 的冲突二选一对齐，`session_lifecycle` 的 `terminal_resumable` 三态/null 语义，B04 `run_id` pattern 尾随换行收紧；Geass/s0601 CHANGELOG（统一登记 `public/schema/CHANGELOG.md` + 对应域 `session/CHANGELOG.md`、`terminal/CHANGELOG.md`）与版本 pin 齐 | P0 | schema/interface_stub 文件 + CHANGELOG + Geass 事务 + validate_contract 测试输出 |
| FC2 | 模块17 真实生产接线：`modules/模块17_anyaforger-system/` 成为包（canonical envelope/decision/exemption/threshold 单点/transport adapters），传输接口无生产桩；**核（K1a/K2 经 `anyaforger_api.pyi` 契约消费）、模块0（G1：`u0_kernel_adapter`/`u0_http_bridge` 用 module17 envelope 映射/校验 canonical `axes`，`comm_health` 用 module17 transport 映射/校验）、桥（G1：`/api/session/:id/state` 与列表/status 输出 canonical axes）、父接口（K2：`builtin_tools` task_status/await_child_terminal 消费 StateEnvelope/await_child_outcome）至少各一生产调用点**；无生产模块 import 的旧状态清零（可有证据） | M1, K1a, K2, G1 | 代码 file:line + grep 生产 import 记录 + 集成测试两跑 |
| FC3 | 内核四轴 canonical 单真：live 与 durable `/state` 同形（含 liveness/suspend_kind/run_id）；`terminal_resumable` 三态（legacy→null）；`run_id` 跨层语义有**单源说明与映射表**（核 frame `rs<seq>` vs readmodel 整数 run 计数/`run_start_seq`）；readmodel/rewind 同步；列表/状态读路径默认无 reclaim 副作用；`axes_shadow` 双轨退役/改投影；旧锁死缺轴的测试已改并红先证 | K1a, K1b, K2 | pytest 套件 + 红先证两跑记录 + 实测 `/state` vs `/session/status` 对拍 |
| FC4 | 旧防呆执行器**全部**统一到模块17政策或显式退役/保留登记：reclaim/V1/V2/V3（含 `enqueue_resume`/自动续跑 P3 校验）、`kernel_guardian`、`f34e`（含 `f34_guard_supervisor`）、`bridge_guardian`、Cherry `EurekaAgentService` watchdog、Cherry `BridgeProcessManager`、**辅助 HSG/CUI 守护（`u0_aux_guardian.py` 等）**、黑盒探针（仅观察/不杀，仅做词汇映射与非关键路径声明）；判死/处置只来自 canonical 证据 + module17 policy；f34e terminate 路径退役；bridge_guardian 不再 health-miss 杀自有桥（仅独立死亡证据重启）；阈值集中/`threshold_version` 单源或明确登记；注释/文档矛盾清零 | K2, G2, C1, U1 | 执行器逐项处置表 + 单测/对抗测试（红先证）+ grep 无旧路径残留证据 |
| FC5 | 通信/桥健康面统一：`comm_health` 真实采样器/显式 unwired→unknown；f34e/guardian/bridge 采样与 `/healthz` 一致（不覆盖真实采样）；U0 compat/native 透传 canonical axes（不再丢弃）；桥 `/api/session` 列表/`/api/session/status` 含 canonical 轴或统一批量状态入口；schema pin 更新 | G1 | pytest 套件 + 真实 healthz 读面对拍 + 适配器执行记录 |
| FC6 | Cherry 主进程状态机对齐：`EurekaAgentService` watchdog/reconcile 读 canonical 四轴+`terminal_resumable`，`interrupted(resumable=true)` 不 abort；`reclaimed` 旧路径对齐核 v2；`lease_expired` 不再当死亡证据；awaiting-human；task truth/parse axes；`channels/subagentState`/`ChildSessionCoordinator`；`BridgeProcessManager` 处置；相关测试更新并通过 | C1 | vitest/node 套件 + 红先证 + 独立复跑 |
| FC7 | UI/委派渲染状态对齐：cherry renderer `useSessionStatusView`/`AgentSessionMessages`/`subagentState`/`terminalFacts`/`subagentCallbacks`/`useRunningDelegatedSessions`/`useSubagentRunning`、模块12 `sessionStatusView`/`SessionStatusStrip`/`ClusterTreeCardModel`、模块10 黑盒面板（`panelModel`/`orchestrator`/`types`）+`blackbox/index.ts` 词汇对齐消费 canonical 轴/展示 suspended/stalled/可续/等待；旧 legacy 并集与第三/四套词汇不构成判死源（黑盒仅观察）；测试通过 | U1 | vitest/tsc 输出 + 映射表 |
| FC8 | 旧修复重核清单：**命名消歧后的全集** = D 报告旧防呆修复 `O1–O8` + 状态机修复 `S1–S11` + B 报告矛盾/冗余 `B-C1..B-C13`（含 B-C11 `start_dev` chatbox 覆盖差异、B-C12 辅助 HSG/CUI 守护、B-C13 blackbox 无共享）+ C 报告冲突 `C-C1..C-C10` + D 报告 §⑤ 潜在冲突表全部条目；逐项给出「已修/已迁移/已退役/原有据保留」结论与证据（含文档 superseded 追加指针）；无未归因冲突 | P0, M1, K1a, K1b, K2, G1, G2, C1, U1, D1 | 对账表 `test_reports/anyaforger_full_wiring/audit_reconciliation.md` + 变更档 |
| FC9 | 验证双通道与独立复核：通道 A 目标套件经适配器 PASS（或逐项如实 BLOCKED+原因）；通道 B 隔离活测（真实内核+桥+模块17路径/关键状态链路）执行 PASS 或资源门 BLOCKED 登记；独立复核叶（非实施者）PASS/条件 PASS；无伪造 PASS | V1(验证叶), D1 | `test_reports/_harness` run 记录 + `test_reports/anyaforger_full_wiring/verify.md` |
| FC10 | 锚点与文档收口：四锚/note 三值更新；交付前校验清单；change docs 四章完整状态合理；current-note 主线程 G2 closeout；关键进展 Homura 对齐（fixed 锚点/星轨）；cherry-write-surface 登记录与实改文件一致；无越界写 | D1（主线程 closeout） | git/文件 hash + 台账 + Homura 事务/skill 记录 |

**双向覆盖核对**：FC1→P0；FC2→M1,K1a,K2,G1；FC3→K1a,K1b,K2；FC4→K2,G2,C1,U1；FC5→G1；FC6→C1；FC7→U1；FC8→P0,M1,K1a,K1b,K2,G1,G2,C1,U1,D1；FC9→V1,D1；FC10→D1。每个工作包至少覆盖 1 条：P0→FC1,FC8；M1→FC2,FC8；K1a→FC2,FC3,FC8；K1b→FC3,FC8；K2→FC2,FC3,FC4,FC8；G1→FC2,FC5,FC8；G2→FC4,FC8；C1→FC4,FC6,FC8；U1→FC4,FC7,FC8；V1→FC9；D1→FC8,FC9,FC10。

**模块17 装配责任（关闭 H3 歧义）**：P0 落 `public/interface_stub/anyaforger_api.pyi`（契约，冻结公开导出：`AnyAForgerProvider` 协议、`create_provider(config)->AnyAForgerProvider` 工厂签名、envelope/decision/transport 公开函数/类型）；M1 提供实现并实现该公开工厂（provider 装载方式在 P0 stub/M1 实现中固定：适配层通过公开工厂/公开模块入口构造，不 import 模块17 私有实现）；K1a/K2 在 `session/execution.py` / `builtin_tools.py` 的入口构造/注入 kernel-local provider；G1 在 `u0_kernel_adapter.py` / `u0_http_bridge.py` 启动/适配入口按 `anyaforger_api.pyi` 构造并注入 provider（`comm_health.py` 经公开映射函数/适配器）；该装配点在各叶 brief/契约测试中显式断言。

## 四、输入契约

| # | 输入 | 来源 | 稳定性 | 不可用降级 |
|---|---|---|---|---|
| 1 | 四份只读勘察报告 | `test_reports/anyaforger_audit/{A_core,B_guardians,C_statemachine,D_docs_surface}.md` | 稳定 | 阻断该点，需补勘 |
| 2 | 12-13 四轴 reducer 设计 / schema 2.0.0 | `.trae/documents/20261213_...reducer设计.md` + `public/schema/session/*` | 稳定（canonical） | 阻断 |
| 3 | 12-12 连接韧性架构（A 轴/波动≠死亡） | `.trae/documents/20261212_...连接韧性架构.md` | 稳定（B 轴旧 abnormal 词表以 12-13 四轴取代，保留原则） | 阻断相关点 |
| 4 | 人类 2026-12-15 三项裁决 | 本会话 question 答复 | 稳定 | 已记录于本档 |
| 5 | s0601/Geass 契约流程与写面授权 | AGENTS §4.5 / §4.2.1 / cherry-write-surface.md | 流程波动（需人类裁决） | 无法落契约时 P0 局部阻塞并回报 |
| 6 | 运行态/资源门 | 当前活栈（核 23336 / 桥 8770 / f34e / Cherry） | 波动；不得擅停 | 活测用隔离实例或 BLOCKED |

## 五、输出契约

| # | 产出 | 消费方 | 闭合判据 | 载体 |
|---|---|---|---|---|
| 1 | 契约变更（schema/interface_stub/CHANGELOG/pin） | 核/模块0/桥/Cherry/模块12/父接口 | FC1 | `public/schema/**`、`public/interface_stub/anyaforger_api.pyi`（Geass）、`public/schema/CHANGELOG.md` + `session/CHANGELOG.md` + `terminal/CHANGELOG.md` |
| 2 | 模块17 canonical/策略/传输实现 + 契约测试 | 核/模块0/Cherry 等 | FC2 | `modules/模块17_anyaforger-system/**` |
| 3 | 核/桥/Cherry/UI 统一状态实现 | 运行栈 | FC3–FC7 | 各模块源码/测试 |
| 4 | 审计重核与验证报告 | 主线程/人类/GN-004 | FC8,FC9 | `test_reports/anyaforger_full_wiring/**` |
| 5 | 变更档/锚点/current-note | 工程接续 | FC10 | `.trae/documents/**, .eureka/specs, current-note.md` |

## 六、与相邻单元的接口

| 相邻单元 | 我依赖 | 我产出 | 共享面 | 边型 |
|---|---|---|---|---|
| 模块17 | 无（策略层） | canonical envelope/decision API + schema | 模块17 包 / public schema | 接口 |
| 模块i 内核 | 模块17 API + schema | 四轴事件/读面 canonical、执行器 policy 调用 | kernel 源码/事件账本 | 严格顺序 + 共享写面（核内分叶串行） |
| 模块0 | 模块17 API + schema | U0 透传/comm/healthz/守护统一 | module0 源码/start_dev | 接口 + 共享写面（分叶） |
| Cherry | schema + 模块17 语义 | watchdog/registry/UI canonical 消费 | cherry 受控写面 + 模块12/10 | 接口 + 逐文件授权 |
| 模块12/10 | canonical 四轴+axes payload | 渲染/面板统一 | 模块12/10 写面 | 接口 |
| GN-004/Homura | 四锚/变更证据 | 审查反馈/锚点固定 | `.eureka/.anchors` | 治理面 |

## 七、红线（写边界与禁止操作）

- **允许写**：`.eureka/specs/anyaforger-full-wiring/**`（本规划草案）；`modules/模块17_anyaforger-system/**`；`modules/模块i_EurekaProkaryon/**`（与本次直接相关文件，写前变更档）；`modules/模块0_核适配层/**`、`start_dev.py`（变更档）；`modules/模块12_集群树可视化/**`、`modules/模块10_黑盒真相感知/**`；`cherry-studio-v1.9/**` 仅 `cherry-write-surface.md` 逐文件列名区段（P0 补登后）；`test_reports/anyaforger_full_wiring/**`；`.trae/documents/20261215_*.md`（先写后改）；`.trae/specs/s5-finalization/cherry-write-surface.md`（逐文件补登，仅追加行）。
- **受保护且须流程**：`public/**` 仅通过 s0601/Geass（人类授权已给，仍走流程与留痕）；`.eureka/.anchors/**` 仅 Homura；`.eureka/rules/**`、`.eureka/agents/**`、`.opencode/rules/**`、`.trae/rules/**`、根 `AGENTS.md` 本轮**不写**（如确需，单独请示）。
- **禁止动作**：直接编辑 public；未列名 cherry 文件写入；修改参考仓 `opencode/**`/`vscode/**`/`工程预思考/**`；按名杀进程/清共享核桥/动人类活栈；把 `BLOCKED` 写成产品红/绿；伪造测试 PASS 或跳过红先证；把模块17 产物反向依赖核内部实现（应经 contract/port injection）。

## 八、风险与降级

| 风险 | 缓解 |
|---|---|
| 改动面跨核/模块0/Cherry/模块12，契约版本连锁漂移 | P0 先冻结 schema/pin；每叶只改自身写面；跨叶接口表 + 独立集成验证；契约测试钉死双方向 |
| Cherry 写面授权/并发任务改同文件 | 逐文件列入 + 写前 hash/区段核对 + 串行令牌 + 独立复核 |
| 活栈在跑（人类 GUI），重启/活测会打断 | 不杀活栈；用隔离 offset 实例/临时 DB 做通道 B；人类活测留停点 ③ 并给清单 |
| 旧修复重核遗漏（O1–O8/S1–S11/B-C1..B-C13/C-C1..C-C10 + D §⑤ 数十项） | 以 D/B/C 报告清单+D §⑤ 为对账基准，逐项给处置与证据；不静默跳过 |
| 模块17 直接 import 核内部违反模块边界 | 模块17 只定义 canonical 语义/纯策略/transport adapters（依赖注入 kernel client/health view），对外接口以 `public/interface_stub/anyaforger_api.pyi` 契约声明（P0 落盘）；核/模块0 仅依赖该公开契约/port 注入，不 import 模块17 私有实现；如需具体实现装配，由启动/适配层注入 provider |
| 测试套件既有失败混淆判断 | 认基线既有失败清单；新增/改动失败必须红先证后转绿；不新增失败 |

## 九、独立审查记录

- GN-004：首轮（`ses_d869b39b6ffe1Omd8SKfLL0C8q`）阻断 HARD×5/SOFT×10；修正后二轮阻断 HARD×2（C1/U1 写面冲突、G1 生产调用点缺失）+ SOFT；已按二轮修正待三轮完整重审；仍不宣称通过。
- 独立验证叶：待启动（实现后）。

## 十、交接状态（三段，强制）

- **(1) 工程过程**：已完成四叶只读勘察（A/B/C/D）→ 主线程综合 → 人类三问裁决 → 四锚落盘（v1→v2→v3，含 GN-004 四轮修订）。
- **(2) 交接状态**：`CP0`（规划产物齐备+GN-004 警示放行） · 三值 = **未闭合**（V4 人类 [V] 待过）。
- **(3) 最终结果**：四锚 v1 完成；未闭合项 = GN-004 审查、人类 [V]、Homura 固定、全部实现/验证。

## 十一、失败回退点

| 触发 | 回退到 |
|---|---|
| schema/契约被人类驳回或 Geass 不可用 | 停止 P0 后续依赖点，改为最小内部接线 + 回报人类选项 |
| 某叶引入回归/破坏 | 回退该叶分支（仅该叶文件集合）+ 修复或重派；不污染其它已闭合叶 |
| 活测资源不足/活栈不可动 | 登记 `BLOCKED`/当前不可判定，输出人类活测清单，不停推静态/隔离测试 |
| 发现新设计分叉 | 停下相关点，返回主线程发起 question，不自行裁决 |

## 十二、证据落点

| 判据 / 工作包 | 主落点 | 第二落点 |
|---|---|---|
| FC1 | `public/schema/**` + CHANGELOG + Geass 事务号 | 本档 note / tasks 台账 |
| FC2–FC7 | 各模块测试输出（adapter run） | `test_reports/anyaforger_full_wiring/` |
| FC8 | `test_reports/anyaforger_full_wiring/audit_reconciliation.md` | 变更档 |
| FC9 | `test_reports/anyaforger_full_wiring/verify.md` + `_harness/runs/...` | note |
| FC10 | `.eureka/.anchors/specs/anyaforger-full-wiring/`、`current-note.md` | ANCHORSHISTORY |

## 十三、变更区（append-only）

> v1（2026-12-15）：初版；依据 2026-12-15 四叶勘察 + 人类三项裁决。
> v2（2026-12-15）：按 GN-004 首轮/二轮反馈修订：FC1/FC2/FC4/FC6/FC7/FC8 对齐消歧；P0 增接口 stub 与 backlog；K2 父接口强制；C1/U1 写面拆分；D 报告 §⑤ 纳入 FC8。
> v3（2026-12-15）：按 GN-004 三轮反馈修订：C1 仅 main（terminalFacts 归 U1a）；CHANGELOG 三处/输出载体/字段枚举统一；装配点具体到文件入口；D §⑤ 贯通 V1/交付校验；宽度口径 6 工作包/7 执行叶。
