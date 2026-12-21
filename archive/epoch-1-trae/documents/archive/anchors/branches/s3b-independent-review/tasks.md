# Tasks — S3b「审得出」（GN-004 审查机制拉通，v3 通行性）

> 有序、可验证的工作项列表。Task 1-6 对应 spec §三 内部子步骤，Task 7 对应 §四 A 人类闭合审查。并行组 \[P] 受 s0203 / rules-0 §四-4 约束：单批上限 2、全局上限 3。**v3（2026-08-21 人类裁决通行性重构）**：GN-004 prompt 直接引用 [words.md](file:///d:/eureka_agent/.trae/documents/AC核文件/words.md)（不另写）；本阶段=通行性验证（机制符合意图+表现层正常），不验证"审查方式无漏洞"；人类闭合审查 5 步。v2 收窄：拉起路径 S3a 同构（governance\_submit 申请 → Madoka 拉起）；U5' 不建；结论=信息回传无机械行为；命名全用 gn004/中性词。**v4（2026-08-31 人类裁决）：本阶段冻结，残余吸收进 S4.5——Task 1-6 已闭合、Task 7 五步已通过（权威证据 = checklist §七），本文件不据此独立推进；剩余口径变更以 `.trae/specs/converge-s45-unified/` 为准。**

## 任务列表

- [x] **Task 1：GN-004 AgentConfig 落地（模块5/agent\_config/gn004/ + 核配置注入）** ✅ 2026-08-21 闭合（16 passed）
  - [x] 1.1 prompt 引用接入 —— 核配置 `agent.gn004` 的 prompt **直接引用** **[words.md](file:///d:/eureka_agent/.trae/documents/AC核文件/words.md)** **本义提示词**（文件引用/载入机制，**不额外新写 prompt 本体**；2026-08-21 人类裁决 v3）
  - [x] 1.2 `gn004_config.json` —— permission ruleset（读一切 allow + 写验证脚本/跑测试 allow（如 sandbox/ 下）+ 写被审查产出 deny）+ tools（读文件/写临时验证脚本/执行测试）
  - [x] 1.3 核配置注入：`agent.gn004` 条目（mode subagent + permission + prompt 引用），注入路径同 homura/geass 既有机制（`OpenCodeKernelManager.ensureReady`）
  - [x] 1.4 静态断言：prompt 引用可解析载入（words.md 存在且内容载入核配置）；调度面命名全用 gn004/中性词，无 "review"/"审查" 语义词
  - **闭合判据**：✅ 16 passed；核配置 `agent.gn004` 生效且 prompt=words.md 本体
- [x] **Task 2：契约适配 s0601 \[V]（governance\_submission schema 第三类 + U5 pyi 语义重释）** ✅ 2026-08-21 闭合（GN-004 T2 警示放行 + 人类批准）
  - [x] 2.1 s0601 提案：`governance_submission.schema.json` `submission_type` 枚举追加第三值 `gn004`（中性命名，无 "review"/"审查" 语义词）；第三类仅复用核心字段（target/what/why/excluded_alternatives + evidence_refs），不新增 payload 定义；@version 1.0.0 → 1.1.0（MINOR）+ CHANGELOG 登记
  - [x] 2.2 s0601 提案：`U5_review_scheduler.pyi` docstring 语义重释——**三处**：① `detect_trigger`（原"观测核事件流检测完成声明"→「消费 Madoka submission 事件流，检测第三类上交」）；② `route_conclusion`（原"HARD\_BLOCK→阻断、SOFT\_BLOCK→请示；送 U3/U6"→「四值全部=信息回传申请方 + 落 U1，无机械行为」）；③ `Event` 类注释（旧"观测 agent 输出流"语义作废）；`Trigger.boundary_type` 两值契约保留不实现；@version 1.0.0 → 1.1.0（MINOR，注明"语义重释"）+ CHANGELOG 登记
  - [x] 2.3 \[V] 双重闸门：GN-004 T2 审查（警示放行，无 SOFT_BLOCK，5 观察项 O-1~O-5 已落入提案文本）+ 人类批准（2026-08-21）
  - [x] 2.4 **s0601 提案强制议题清单**（GN-004 T1 三审 I-3/I-4/I-7，提案中逐项有着落）：
    - I-3：submission 触发的 `Trigger` 填充口径——`boundary_type` 固定填 `plan_step_complete`、`stage_id`/`step_id` 由 submission `target`/`trace_id` 派生 ✅ 提案 §2.3
    - I-4：schema `allOf` else 分支改写（第三枚举值不得落入 anchor\_payload 强制分支）+ `evidence_refs` 落位（顶层新增可选属性）✅ 提案 §2.1/§2.2
    - I-7：`assemble_review_context` 的"功能描述"为**中性化转述**而非 what/why 原文透传 ✅ 提案 §2.4
  - **闭合判据**：✅ 提案批准 + 两处契约文件按批准内容落地 + CHANGELOG 登记完整 + 强制议题三项在提案中逐项有着落（27 passed 回归无损）
- [x] **Task 3：U5 薄实现（模块5\_独立评测调度 首次启用）** ✅ 2026-08-21 闭合（30 passed）
  - 严格匹配 `public/interface_stub/U5_review_scheduler.pyi` 签名（语义按 Task 2 批准后重释）
  - [x] 3.1 `detect_trigger(event_stream) -> Optional[Trigger]` —— 消费 Madoka submission 事件流，检测第三类上交（submission\_type=gn004）；无触发返回 `None`；事件流中断/解析失败抛 `TriggerDetectionError`
  - [x] 3.2 `assemble_review_context(trigger)` —— 无知之幕组装：剥除 initiator/执行者标识/执行轨迹/交互历史，保留产出物引用/契约锚点对照/功能描述（中性化转述）；材料缺失抛 `ReviewContextAssemblyError`
  - [x] 3.3 `route_conclusion(conclusion)` —— 四值结论（HARD\_BLOCK/SOFT\_BLOCK/警示放行/通过）**全部作为信息回传申请方 + 落 U1**（gn004\_review\_conclusion schema）；**无任何机械行为**；路由目标不可达抛 `ConclusionRoutingError`
  - [x] 3.4 单测 `test_u5.py`：三函数 + 3 异常类 + 四值路由分支 + 组装输出静态断言无身份字段（三类移除项）
  - **闭合判据**：✅ 30 passed；签名严格匹配 pyi
- [x] **Task 4：调度接线（模块0** **`_spawn_gn004`** **+ 模块3 orchestrator dispatch 分支 + 结论回传）** ✅ 2026-08-21 闭合（59+112 passed）
  - [x] 4.1 模块0 `_spawn_gn004` —— 同构 `_spawn_homura`：spawn 只传 `{"id":"gn004"}`；`send_prompt(handle.session_id, <无知之幕上下文>, agent="gn004")` **显式带 agent**（Case6-04 教训）；**不显式传 model**；拉起失败降级路径登记
  - [x] 4.2 模块3 orchestrator 第三类 dispatch 分支 —— 人类批准第三类上交后 dispatch gn004（复用 SubmissionStore 六段链：dispatch\_started/execution\_started/execution\_succeeded）；同步扩展 build_submission_question agent_label + route_submission_decision dispatch_agent
  - [x] 4.3 结论回传申请方 —— GN-004 产出结论经 `route_conclusion` 回传到申请会话消息流 + 落 U1
  - [x] 4.4 S2-b 委派展示复用 —— subagent-start/finish 事件按既有机制入委派区（subagent name=gn004，kind=independent）
  - **闭合判据**：✅ 申请→拉起→回传链路 E2E 通；U1 六段链完整
- [x] **Task 5：三族权限探针（GN-004 两探针 + Geass/Homura 回归两探针）** ✅ 2026-08-21 闭合（22 passed）
  - [x] 5.1 GN-004 写被审查产出 deny（探针）—— write "*" deny + delete "*" deny + sandbox 例外顺序在前命中
  - [x] 5.2 GN-004 读一切 + 写验证脚本（sandbox/ 下）allow（探针）—— read "*" allow + write "sandbox/**" allow + run "*" allow
  - [x] 5.3 回归：Geass 写 `.anchors/` deny、Homura 写 `public/` deny（既有行为不破）
  - **闭合判据**：✅ 22 passed 全过（含核配置注入三族 + 声明层交叉校验）
- [x] **Task 6：阶段集成验证（机械化 E2E + 回归无损）** ✅ 2026-08-21 闭合（E2E 33 项 + 全回归无损）
  - [x] 6.1 `test_s3b_e2e.py` —— 申请（第三类 submit）→ 请示卡 → 批准 → GN-004 拉起（prompt=words.md 本体核验）→ 无知之幕组装核验（GN-004 实收上下文无身份字段）→ 结论回传 + 四值 schema 校验 + U1 链 + 命名静态断言（调度面无 "review"/"审查"）。**通行性定位：不验证审查质量**（v3）
  - [x] 6.2 S3a 既有 E2E 回归（contract/anchor 两类上交不破，模块3 296 passed）+ 六模块回归无损（模块0 134 / 模块1 13 / 模块2 145 / 模块4 38 / 模块6 23 / 模块5 101）
  - **闭合判据**：✅ E2E 全绿 + 回归无损（观察项 O-1：spawn 失败事务悬挂，待人类裁决是否立项修复）
- [x] **Task 7：人类闭合审查（spec §四 A，5 步操作序列）** —— **五步全部通过**（权威证据 = `checklist.md` §七：①②③⑤ 2026-08-21~08-28；**④-a 2026-08-28 / ④-b 2026-08-29 / ④-c 2026-09-04 / ④-d 2026-09-05~06**）；**2026-08-31 人类裁决：本阶段冻结，残余吸收进 S4.5（v4）**，④-c/④-d + 7.2 由 S4.5 T16 承接（T16 静态部分已收口）。**口径更正登记（2026-09-12 锚点对齐）**：原标「进行中／剩步骤④a-d 待跑」，与 `checklist.md` §七 矛盾，按 checklist 更正。
  - [x] 7.1 执行 §四 A 操作序列 ①-⑤（申请+批准+拉起同屏 → 子会话 prompt/上下文核验 → 结论回传 → 权限探针 → U1 全链）——①-⑤ 全部闭环，④a-d 证据见 `checklist.md` §七
  - [x] 7.2 红线全未触发，判据映射全满足（`checklist.md` §八）
  - **步骤①实测发现（2026-08-21）**：后端链路完整（gn004 真实核验+六段链+U1 落账），但两条回传链路缺口——①结论未回传主线程（session_id 未存事务 + route_conclusion_fn 未注入 + 快照无完整结论）；②委派块永不收口（SSE per-invoke 生命周期，finish 帧被丢弃）。人类裁决批准修复（召回制：工具召回+push 双通道），证据：[20260821_模块0_S3b结论回传召回双通道.md](file:///d:/eureka_agent/.trae/documents/20260821_模块0_S3b结论回传召回双通道.md)。
  - **步骤①重跑发现（2026-08-24）**：双通道后端实证成功（push ✅ / 召回 ✅），但人类全程零可见——三缺口：①结论四值分类误判（否定语境命中关键字，SOFT_BLOCK≠正文通过）；②委派块从未被创建（start 帧无订阅被丢弃）；③push 消息不实时渲染。人类裁决：克制修①、②③渲染层轮询方案、按 1→2→3 顺序修。证据：[20260824_模块0_S3b可见性三缺口修复.md](file:///d:/eureka_agent/.trae/documents/20260824_模块0_S3b可见性三缺口修复.md)。
  - **步骤①三跑发现（2026-08-24，x4）**：上轮修复生效（委派条目出现、结论正确「通过」、[治理回传] 实时浮现），但暴露三个新可见性症状——①push 以 user 角色注入被渲染为「我」（设计如此，首次可见）；②子会话视图一次性快照、WRITING 期间进入则永久空；③兜底重拉定时器被同拍委派块合成触发的 effect 重建误清（竞态，核内 242 字回复未拉取）。人类裁决：三个全修（渲染层，主进程/核零改动）。证据：同上文档第七章。
  - **闭合判据**：修复闭合后人类亲手重跑 5 步全过

## 任务依赖

- Task 1（GN-004 AgentConfig）无依赖
- Task 2（契约适配 s0601 \[V]）无依赖
- Task 3（U5 薄实现）依赖 Task 2（语义重释批准后）
- Task 4（调度接线）依赖 Task 1 + Task 2
- Task 5（三族权限探针）依赖 Task 1
- Task 6（集成验证）依赖 Task 1-5 全部
- Task 7（人类审查）依赖 Task 6

## 并行组 \[P]

- **Batch 1 \[P]**：Task 1（GN-004 AgentConfig）‖ Task 2（契约适配 s0601 \[V]）——无硬依赖
- **Batch 2 \[P]**：Task 3（U5 薄实现，依赖 Task 2）‖ Task 4（调度接线，依赖 Task 1+2）——Batch 1 完成后启动
- **Batch 3**：Task 5（三族权限探针，依赖 Task 1）——可在 Batch 2 期间并行（全局在途 ≤3）
- **Batch 4**：Task 6（集成验证）——依赖 Task 1-5
- **Batch 5**：Task 7（人类审查）——依赖 Task 6

## Subagent 调度台账

| 阶段标签   | \[P]组  | subagent\_type         | 预期产物                                           | actual agent id | 第二落点               | 失败回退点           | 状态  |
| ------ | ------ | ---------------------- | ---------------------------------------------- | --------------- | ------------------ | --------------- | --- |
| Task 1 | \[P]-1 | parallel-sub-agent     | gn004\_config.json + 核配置注入（prompt=words.md 引用） | 缺失（平台未暴露 subagent UUID；以 parallel_sub_agent 标注） | `.trae/documents/20260821_模块5_GN004配置落地.md` | S3a（Geass 配置参照） | ✅ 已完成 |
| Task 2 | \[P]-1 | 主线程（\[V] 双重闸门）         | s0601 提案 ×2 + 契约落地 + CHANGELOG                 | 主线程（非subagent）  | `.trae/documents/20260821_模块5_S3b契约适配s0601提案.md` | 契约原文不变          | ✅ 已完成 |
| Task 3 | \[P]-2 | parallel-sub-agent     | 模块5 U5 薄实现 + test\_u5.py                       | 缺失（平台未暴露 subagent UUID） | `.trae/documents/20260821_模块5_U5薄实现.md` | Task 2 批准后契约    | ✅ 已完成 |
| Task 4 | \[P]-2 | parallel-sub-agent     | \_spawn\_gn004 + dispatch 分支 + 结论回传            | 缺失（平台未暴露 subagent UUID） | `.trae/documents/20260821_模块0_S3b调度接线.md` | Task 1+2        | ✅ 已完成 |
| Task 5 | —      | parallel-sub-agent     | 三族权限 4 探针                                      | 缺失（平台未暴露 subagent UUID） | `.trae/documents/20260821_模块5_三族权限探针.md` | Task 1          | ✅ 已完成 |
| Task 6 | —      | general\_purpose\_task | 集成 E2E + 回归                                    | 缺失（平台未暴露 subagent UUID） | `.trae/documents/20260821_模块5_S3b阶段集成验证.md` | Task 1-5        | ✅ 已完成 |
| Task 7 | —      | 主线程（非subagent）         | 5 步操作序列证据                                      | 主线程（非subagent）  | `.trae/documents/` + `checklist.md` §七 | Task 6          | ✅ 已完成（五步全通过；口径更正 2026-09-12：原「进行中」与正文 Task 7 行互斥，按 checklist §七 更正） |



### 步骤①四跑发现（2026-08-24，x5）
- 端到端首次跑通：六段链完整、委派可见收口、通知卡归因正确、兜底重拉生效、子会话静默重拉填入。
- 新增小修：WRITING 期子会话空态改「等待输出」加载态（AgentChat.tsx + 三语言包 delegated.waiting）。
- 观察项 O-3：主线程 wait=false 等待期无指示（30s 空窗观感像终止），属行为调优暂缓。
- 详见 .trae/documents/20260824_模块0_S3b可见性三缺口修复.md §八。

- x5 追加（表现层三反馈）：停止按钮委派期在场 / 回传卡默认折叠 / 空气泡抑制+重拉加密。详见变更文档 §九。

### 步骤①五跑核验（2026-08-24，x6，重启后含全部修复）
- 后端全符预期：`x6-20260824-1800-gn004-r2` 六段链 20:18:35→20:19:04（结论「通过」）；push 单条注入；agent 回复同秒落盘自带正文 text part（空气泡前提不成立）；子会话 4 消息含结论。
- 链路实证：桥接 4s 轮询稳定；75s 兜底重拉按时触发（20:20:22）。
- 另：17:52 有一笔重启前环境中断遗留的 x6 上交，独立闭合无冲突。
- 待人类确认视觉两项（停止按钮在场 / 回传卡折叠）后勾 checklist 步骤①。详见变更文档 §十。


### 步骤⑤机械核验（2026-08-24，x6-r2，PASS）
- 账本六段链 seq1-6（20:18:35→20:19:04）↔ U1 events.jsonl 五段镜像全映射（accepted:awaiting_human / human_decision:decision_approved / dispatch:dispatching / execution_started:executing / execution_result:execution_succeeded）。
- child_session_id 账本=U1=ses_fcc4a929fffetwHK6vSFJfvj2u 一致；U1 版本链 2→6 单调完整。
- U1 审查_结论：decision=通过、source=GN-004，与账本 execution_succeeded payload.conclusion 一致（结论事件可关联 submission_id ✓）。
- U3 人类裁决 allow 事件存在（resource=sandbox/x6_20260824_1800.txt）。

### x9/x10 复测与步骤②③⑤闭合（2026-08-24）
- x9 人类反馈两问题（占位符残留+子会话实时感）→ 修复：投影层零占位（空消息零块由空气泡抑制跳过）+ 子会话 1s 轮询签名去抖。详见变更文档 §十三。
- **x10 全活复测 PASS**（`gn004-sandbox-x-20260824-001`，22:27:46→22:28:17）：六段链完整、U1 7 条镜像、gn004 真实独立核验（Read+Get-FileHash+字节级 dump）、主线程 [治理回传] push+总结、子会话 4 条 reasoning part 数据基础在。
- **步骤②闭合**：子会话仅 1 条 user 指令（产出物引用+功能描述+证据引用，无身份/轨迹/交互历史）；prompt_ref=words.md 本体；调度面中性化。
- **步骤③闭合**：结论四值「通过（PASS）」回传可见、结构完整。
- **步骤⑤闭合**：x6-r2 + x10 双实证。
- 遗留：步骤④a-d 权限探针未跑；停止全停全活路径未经真人按压（机械化验证已过）。
