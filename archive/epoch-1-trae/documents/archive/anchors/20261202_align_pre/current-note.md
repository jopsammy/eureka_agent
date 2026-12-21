---
timestamp: "2026-11-27"
issue_id: "S2-20260813-02（S2 时代 id，历史保留；现行断面见 status_now）"
status_now: "2026-11-27 断面：**F702 面-E 在飞**（F1 21/21 PASS / F2 UNDECIDABLE 缺 5 段器械 / F4 BLOCKED prereg 未冻结）；面-B 已闭合（11-26 人类签收）、面-C 已收口、面-D 待签收（D6/D7/D8 实质 PASS）。三线锚点（F34/F701/F701-a）program-level 闭合并接受残余；R18 root 811.4/976.0 显著优于旧核 993.5/1144.8（n=21），child p95 2049.1 FAIL；磁盘止血 ≈139GB→≈70.0GB；F41 MDLT 闭合。S5 阶段 E·W1 全局未闭合。锚点净化三波（11-24）已闭合 + 第四波（2026-11-27 F702 状态对齐）；残余 6 族与 22 条待裁项见 `.trae/documents/20261124_模块0_锚点净化.md`。**2026-11-26 增补：f42-tui-surface Phase 1 执行收束——P1.0 / P1.5–P1.9 点级已闭合，P1.1 / P1.2 / P1.3 / P1.4 未闭合（残余 R1–R5，R4 = 上游无 permission 生产者）；单元整体未闭合；Phase 2 入口门 BLOCKED。详见本文件「f42-tui-surface 断面登记」。**2026-11-27 增补：TUI 语义对标复刻六波完成——七域 227 案 / 218 PASS / 0 FAIL / 8 BLOCKED(Phase2) / 1 UNDECIDABLE，P0 覆盖 81/98，已修 23 项缺陷，215 tests；挡用残余仅 3 项（历史水合 + 真实审批/提问，均 Phase 2）；单元仍未闭合，待人类试用。** **2026-11-29 增补：新核 prokaryon rules+skill 能力已补齐并双通道验证 PASS（通道A 114 用例 / MDLT eureka_kernel_rules_skill_live@1.0.0：J1 rules 注入、J2 skill 工具、J3 skill 真实执行）；断点在核侧，桥/GUI/TUI 零改动；详见本文件「2026-11-29 增补 · 新核 rules+skill」段。** **2026-11-30 增补：新核→GUI 显示链路（思考链/token/时间戳/工具入参）已修复并双通道 PASS（通道A 197 用例 / MDLT eureka_kernel_reasoning_token_live@1.0.0 J1–J4）；cherry 渲染层需重建后实测。**"
status_closed: "F34 / F701 / F701-a（program-level，human directive 2026-11-24）；磁盘止血与写面治理（程序级）；F41 MDLT 12/12（人类签收）；锚点净化三波（程序级：current-note 激进档 + AGENTS 状态段 + 任务族折叠 14/20 族）；S0–S4.5；**F702 面-B（2026-11-26 人类签收）/ 面-C（全栈 live 收口）**。明细 → 本文件「当前基线」。"
status_open: "R18 child p95 尾部 + B_bridge 残差；**F702 面-E 在飞（F1 PASS / F2 UNDECIDABLE / F4 BLOCKED；面-D 待签收）**；HSG / H-14f 签收；F35 / G20；MDLT 8 项；磁盘 6 项；**f42 Phase 1 残余 R1–R5**（thinking 帧未观测 / manual 追新 UNDECIDABLE / 真机粘贴+IME / root 真实裁决 BLOCKED / TX4 真帧+SSE 续读）。明细 → 本文件「未闭合项」+「f42-tui-surface 断面登记」。**f42 语义复刻残余**：P0 81/98，挡用 3（SS-013 历史水合 / SS-053·055 真实审批·提问，均 Phase 2），其余 GAP 见 `test_reports/f42/mdlt/FINAL_REPORT.md`。"
---

# Eureka Agent 跨阶段 current-note

> **2026-11-24 锚点净化（激进档，人类授权）**：本文件现状层只留「此刻有效」；历史断面 / 过程叙事 / 更正链已**原文逐字**迁入 [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md) **§四-11 ~ §四-20**（来源 = 净化前快照 sha256:`c21e423b51be45e0e512fa831a357486033d18a6a6b9213285b903fb20034a17`）。**本文件不再内联承载历史登记**，历史块一律按 §四 分区回溯。

## 全局判断（一句话）

**三线锚点已按人类 2026-11-24 指令 program-level 闭合（接受残余、不伪填、不宣称技术全绿）；root 路径新核已显著优于旧核，但 child p95 尾部仍 FAIL；F702 已 program-level 收口（面-A 门/B 核心/C 能力/E 验收收口，面-D 机制 PASS 待签收；面-E FC6 测量完成、整机会话状态完整性 clean-env 全绿）；S5 全局未闭合；f42 TUI 表面 Phase 1 已执行收束（6/10 点闭合、4 点残余、单元未闭合、Phase 2 门 BLOCKED）；f42 语义对标复刻六波完成（227 案 0 FAIL、P0 81/98），待人类试用。**

## F702 收口对齐登记（2026-11-28，人类指令；主线程 G2 时并此）

> **F702 program-level 收口**（人类指令「F702 整体收口，后续人类接手进入座签装修」）。**不宣称技术全绿**，接受残余。权威对齐档 = `test_reports/f702/F702_CLOSURE_ALIGNMENT_20261128.md`；F702 控制面 / 面-E 锚点包已同步为收口态。**后续人类接手座签+装修。**

- **已收口（program-level）**：面-A 门/预检；面-B 核心（人类签收 2026-11-26，带随签残差）；面-C 能力（全栈 live）；面-E 验收。
- **面-E 机械可验到极限**：FC6 测量完成（F1 21/21 / F2 八段 Σ−D=0 / F4 基线 v1 n=31·6格 数据层 / F5 四指标 全 PASS；**F4 发布显著性待人类[V]**）；黄金基线 638（GUI176/TUI193/桥134/核135）枚举 + 单元补绿；真机逐按钮审计 → 3 真 bug 已修（档位 HTTP500 / IDE diff / TUI `?` 帮助）+ 1 假阴性（复制菜单产品本身好）；4-01 子集 3 FAIL 均「口径过时」，已对齐复绿（产品零改）。
- **结构性反思 + 治根**：测试体系缺「整机会话状态完整性」层 → Stage0 止血（桥默认路径账本回注 / 历史死指针 `session-gone` / 裁决按 session 隔离）+ Stage1 建缺层（clean-env 默认路径硬门 + L4-G 整机 e2e + 会话不变量 INV-1..5）+ Stage2 治根（BP-1 核重启丢会话 readmodel durable / BP-2 实例索引 / D2 账本跨进程锁）；**gate/e2e/inv/restart 在 clean-env 默认路径全 PASS**（演进 162131Z FAIL → 171107Z 全绿）。
- **面-D**：机制 PASS（D6/D7/D8），B5/G20 渲染缺口已修（真机 F1 21/21 复现），面级待签收。
- **残余（不技术全绿）**：架构细化（readmodel 增量水位 / shard durable / lease / D2 时序）；产品广面（TUI Phase2 9 / WP7 / WP9 / BRG-116）；人签（3-03 四项 / 3-05 真人UI / 3-09 CP4 / HSG / 3-01 restricted 5）；跨面（3-08 面-B / F35 F34-E）；136 案 28/136；随签残差（B9 pool / D5 DOM / R-4c / R-9 / F35）；BP-2 `workspaceSessionDirectory.ts` 写面登记。
- **交接**：人类可重试 dev——历史加载且重启仍在、裁决按 session 分开、桥默认路径在线（无需 LEGACY_GUARD）、多会话隔离。

## 七字段（接续第一落点 · 2026-11-27 断面）

> **口径更正登记（2026-11-24 锚点净化）**：本节取代原 L208–L216「2026-11-07 09:xx 历史状态」块——旧块标题自称历史、实为全文唯一七字段（C-05）；旧文原文已逐字迁入 ANCHORSHISTORY §四-19，旧表述保留于此登记。
> 1. **做到哪里**：S5 阶段 E · W1 进行中（判据口径待裁，见风险 D5）；三线锚点 F34/F701/F701-a = program-level 已闭合；R18 主线报告已出；磁盘止血与写面治理已闭合（程序级）；F41 MDLT 已闭合（人类签收）；**F702 面-E 在飞（F1 21/21 PASS / F2 UNDECIDABLE / F4 BLOCKED）**。**2026-11-27 GUI 档位坏按钮修复已闭合**：`eureka:apply-tier` 500 根因 = 桥档位事务内 `reload_config_light` 对 prokaryon 恒 404 → 整事务回滚；修 = reload 移出致命事务改 best-effort；通道 A 33P/6S + 红先证 AssertionError，通道 B full 隔离 dev-82 真机点击 sage→command PASS（无 500、持久化+审计一致）。
> 2. **为什么**：人类 2026-11-24 直接指令闭合三线并接受残余（不伪填 accepted residual）；R18 以同桥同 n=21 口径证明 root 改善可归因；磁盘止血是继续推进的资源前提。
> 3. **已闭合**：见「当前基线 A1/A2/A4」+「活跃支线路由」中标注已闭合的支线（f13 / f14 / f23 / f32 / f24 条件闭合 / f30 / f31 / f33）。**+ f38-b 阶段 1–3（阶段 3 = G3 限定闭合，2026-11-27；限定见其 `note §五十六`）** + **F702 面-B（11-26 签收）/ 面-C（收口）**。
> 4. **未闭合 / 残余**：见「未闭合项 B1–B9」（R18 child p95 尾 / F702 面-E / HSG 签收 / F35 / G20 / MDLT 8 项 / 磁盘 6 项 / D7-D8 暂缓）。**+ f38-b：阶段 4–7 未开始（迭代 0 轮）；S1 `BLOCKED(producer T7)`；S4 条件外；阶段 3 限定项（① 弱认证 95% 上界 .1840；③ S3 n=28/30）** + **F702：面-E 在飞（F2 缺 5 段器械 / F4 prereg 未冻结）、面-D 待签收**。
> 5. **当前不可判定**：W1-β 定义与验收入口（本文件与 spec 均无定义，C-13 断链）；F41 签收治理锚点的 target 路径不可解析（C-14）；S5 阶段 E·W1 口径（唯一来源为 2026-11-04 口径）。
> 6. **下一步**：见「下一步 C1–C4」（R18 尾部归因 → PKG-U 待批〔consent 2026-11-27〕→ **F702 面-E：F2 补 5 段器械 / F4 冻结 prereg；面-D 人类签收** → 锚点净化三波已闭合、残余见 C4）。**+ f38-b：下一步 = 阶段 4（q 校准 + Pareto 搜索），交接包 `execution/E4/STAGE4_HANDOFF.md`；复盘 `execution/E3/RETRO_STAGE3.md`（仪器返工 57.1% / 产品缺陷 14.3% / 真实测量 28.6%）；启动须人类指示**。
> 7. **失败回退点**：**V=0**（git `main` 无 commit）⇒ 一切回退 = **快照文件级重建**；本轮净化快照 = `.trae/documents/archive/anchors/purification_20261127/current-note_pre-purification.md`（sha256 `EB9C8568…CF544`）；上一轮（2026-11-24）= `purification_20261124/current-note_pre-purification.md`（sha256 `C21E423B…34A17`）。

### 2026-11-28 增补 · Stage0 止血：桥默认路径账本回注（D1）闭合

> 独立闭合 owner；依据 `test_reports/f702/f/_recon/REFLECTION_test_system_structural.md` §A-3 + `_reflect/symptom_bridge.md`。元纪律 Zero/lelouch + mdlt-machinery 已逐节点召回。

- **根因（已确证）**：默认路径 `sanitize_launcher_env`/`sanitize_bridge_env` 剥账本 env（`EUREKA_SUBMISSION_LEDGER_PATH`/`EUREKA_LEDGER_PATH`/`EUREKA_INSTANCE_TAG`）无回注 → 隔离实例桥回落**隐式全局**账本 → 全局账本 dup seq（2026-11-27）+ 旧严格加载器 → 桥死 → `bridge_healthz_timeout`；只能靠 `EUREKA_LEGACY_BRIDGE_GUARD=1` 绕。
- **D1 已修**：`u0_bridge_standalone.resolve_ledger_env`（full/self-iteration→回注本实例账本；shared→不回注）+ `launch_detached`/`start_dev.ensure_bridge_standalone` 合并进 `env_extra`（`--env` 透传）。改动档 `.trae/documents/20261128_模块0_桥默认路径账本回注修复.md`。
- **D3 到位（确认）**：`SubmissionStore(strict=False)` 容错加载 + `run_bridge` 兜 `governance_settle_recovery` → 降级启动。
- **clean-env 真机复验 PASS**（关键）：offset 150 / `EUREKA_ISOLATION=full` / **无 LEGACY_GUARD** / 默认路径 → 桥 `/healthz` 200、`governance.eventsPath == test_reports/instances/dev-150/submission_events.jsonl`、`degraded=false`、dup=0；adapter PASS wall 14.149s / orphans[] / avail_min 11063MB；全局账本 4382 行 dup0 **未写穿**。证据 `test_reports/f702/f/_stage0/run-20261128T144805Z/`。
- **D2**：本阶段以隔离/单写者化挡掉多写者（full→每实例单写者；shared→全局单写者）；**跨进程写锁完整解留 Stage2**。

### 2026-11-28 增补 · Stage0 止血：GUI 历史不加载修复（死指针 session-gone + mirror 可见）闭合

> 独立闭合 owner；依据 `test_reports/f702/f/_recon/REFLECTION_test_system_structural.md` §A-1 + `_reflect/symptom_history.md`。元纪律 Zero/lelouch + mdlt-machinery 已逐节点召回。变更档 `.trae/documents/20261128_模块0_历史不加载修复.md`。

- **根因（已确证，含真机新证据）**：① `agents.db.sessions.agent_session_id` 跨重启存活的死指针 → 核会话不存在；**真机桥把内核 404 包装成 HTTP 502（KernelConnectionError，body 含 `EUREKA_SESSION_NOT_FOUND`/`HTTP 404`）**，主进程只认 `status===404` 会把死指针误判 `fetch-error`（「历史加载失败」）；② 真有大数据的 11-25 会话是 `configuration.mirror=true / kind='kernel-mirror'` 根行，被主列表与 workspace 目录双重排除，用户点不到。
- **修复**：主进程 `fetchKernelSessionMessages` 读非 2xx body 识别 `EUREKA_SESSION_NOT_FOUND`/`HTTP 404` → `KernelMessageFetchErrorInfo.sessionGone` → 信封 `reason='session-gone'`（`EurekaAgentService.ts`）；渲染层 reason 加 `session-gone`，文案「该会话的核侧历史已不存在（内核中已找不到该会话）」且**不显重试钮**、仍禁 REPLACE（`AgentMessageDataSource.ts` / `newMessage.ts` / `AgentSessionMessages.tsx`）；mirror 准入收窄为「根 kernel-mirror（kind 缺省/kernel-mirror + 无 parentKernelId/parentCherryId）」放行、治理/委派子镜像继续排除（`SessionService.ts` / `workspaceSessionDirectory.ts`）。
- **真机复验 PASS（adapter hard manifest，rc=0）**：dev-122（shared kernel 23336 / bridge 8770，无 LEGACY_GUARD）→ A 有效非镜像会话历史 4 anchors + `DONE`；B kernel-mirror 根会话可见 + `Hello` 渲染；C 死指针 `session-gone` banner + 无重试钮 + store reason=session-gone + 无重试增长；红先证 red/green 成立。证据 `test_reports/f702/f/stage0_history/run-20261128T151810Z/`。回归：main 4 文件 53→54 例全绿；renderer threeValue + e19Banner 全绿。
- **残余**：`workspace_key=NULL` 的根镜像行归属「首个触发 backfill 的 workspace」（Stage0 接受，跨仓理论污染登记）；dev-122 已 release，own 5295/9455/23455/23456 FREE。

### 2026-11-29 增补 · 新核 prokaryon rules+skill 能力补齐（本支线 program-level 闭合，双通道 PASS）

> 主线程 G2 closeout；独立验证叶（≠实现者）经唯一入口取证。本段为人类 2026-11-29 指令「新核完全没有 skill 能力、也没有常驻加载 `.eureka/rules` 的能力，全面诊断核/桥/gui/tui，再整体修复，双通道验证后交验收」的闭合登记。

- **诊断结论（四域）**：断点在**核侧**——`execution.py::_model_messages` 只拼 user、无 system、无 assistant/tool 历史回放；无 `.eureka/rules` 加载、无 `skill` 工具/发现、agent 人设缺失、`active.md` 未消费。**桥=透明代理**（唯一孤儿 `active.md` 只写无消费者、档位 reload 对核 no-op）；**GUI=透传**（prokaryon 下 `ensureReady` 短路不写 config）；**TUI=透传**。另确证 `.eureka/rules` 旧核也未真正接线（`.eureka/config/opencode.eureka.json` 仅 `skills.paths`、无 `instructions`）。
- **修复（核侧自组装，桥/GUI/TUI 零改动）**：新增 `session/prompt_assembly.py`（system=agent 人设→`.eureka/rules/*.md`(`Instructions from:`)→`active.md`→`<available_skills>`，仅进模型请求不落盘）、`session/skills.py`（发现+格式化）、`session/prompts/eureka_system.md`；`execution.py` 修 `_model_messages` 多轮回放 + `_run_turn_model` 前置 system；`builtin_tools.py` 增 `skill` 工具（返回 `<skill_content>`+base dir+files，全 agent 只读）；`config.py` 增 env 覆盖配置。变更档 `.trae/documents/20261129_模块i_新核rules与skill能力补齐.md`。
- **通道 A（适配器）**：**PASS**，114 用例全绿 + 红先证 RED→GREEN；证据 `test_reports/channelA_krs_20261129/`（4 run，avail≥9608MB / RSS≤159MB / orphans=[]）。
- **通道 B（MDLT hard）**：**PASS**，`eureka_kernel_rules_skill_live@1.0.0`；真实核驱动捕获请求 90,658 chars system 含 10 条 `.eureka/rules` + 23 项 skills，`tools` 含 `skill`，第二次请求 `role=tool` 含 `<skill_content>` 探针；证据 `test_reports/mdlt_kernel_rules_skill_20261129/run-20261128T171823Z__kernel_rules_skill_live/kernel_rules_skill_live`；manifest `.opencode/skills/mdlt-machinery/references/manifests/eureka_kernel_rules_skill_live.md`。
- **task_id 台账（拉起链）**：诊断 K=`ses_ddcf5880dffepTwlQPNQ9hgPvM` / B=`ses_ddcf56adfffez6XChsDuyLWWDh` / G=`ses_ddcf55194ffe7ZyvYfzrKP0buq` / T=`ses_ddcf131d1ffe22rBqMN2d4SdtY`；修复=`ses_ddcedac85ffepTFvCXryj1Szdj`；通道A=`ses_ddce2a447ffemgaQKwxj8yaupS`；MDLT=`ses_ddcdd9f30ffechUs5kH3ovUkwv`。
- **残余（交人类验收关注）**：① system 体积/token 成本（10 rules + 22 skills 全量每 turn 装配，未加缓存）；② MDLT 模型侧为确定性 fake 上游（验证核真实路径，**不**验证真实模型规则服从/工具选择 → 人类实测）；③ 隔离实例自定义 `EUREKA_PROMPT_SEGMENT_PATH` 的核侧 env 透传未单独断言（默认路径已通）；④ Gateway keep-alive `ConnectionResetError` 未静音（工艺性，非功能缺陷）。

## 2026-11-30 增补 · 新核搜索能力（核/桥/GUI/TUI）——待人类验收

> 独立闭合 owner = 特别权威支线（搜索能力修复主线程）；元纪律 Zero/lelouch + mdlt-machinery 逐节点召回。实现档 `.trae/documents/20261130_模块i_新核搜索能力补齐.md`；诊断档 `.trae/documents/20261129_模块i_新核搜索能力缺陷诊断与修复设计.md`。

- **已修（四层）**：核新增 `grep/glob/list/websearch/webfetch/attach_file`（有界/权限/子进程硬超时/字节预算/RFC5987 multipart/桥址多级解析）；桥新增 `_DurableToolMapper`（工具帧带 `input`）+ `/api/files` 代理 + 历史补参；GUI 工具卡小写归一化 + traceKind 扩列 + 设置页「搜索与文件」+ 上传工具 + 主进程文件服务；TUI 工具参数/合并保真/净化/图标；`architecture_contract@1` 口径修正。
- **通道 A**（adapter 唯一入口，18 run）：**PASS 16 / FAIL 1(既有基线 `test_u0_http_bridge` 替身缺 `.server`) / 0 BLOCKED / 0 UNDECIDABLE**；**802 passed / 1 failed / 1 ignored**。证据 `test_reports/search_capability/channelA/SUMMARY.md`。
- **通道 B**（`eureka_search_live@1.0.0`，hard gate）：**S1 grep / S2 glob / S3 webfetch / S4 websearch(provider=deepseek) / S5 attach_file 全 PASS**；S5 file_id 实证 + 核解析 base=本实例桥（非 8770）。证据 `test_reports/search_capability/mdlt/run-20261130T085016Z__search_live/` 与 `run-20261130T090144Z__search_live/`。
- **共享桥**：8770 已于 2026-11-30 受控重载为新构（`/api/files` 200、guard PID 40180、桥 PID 39292）；核 23336 / cherry 5173 未动。通告 `test_reports/search_capability/COORD_bridge_reload.md`。
- **共享核 + dev 栈已受控重载（人类 2026-11-30 授权）**：核 46108 → **49732**（加载 reclaim 修复；`/healthz` ready）、dev 栈 32644 → **20136**（加载主进程新代码）；桥 39292 / HSG 27472 未动；收口证据 `test_reports/search_capability/dev_restart/`。共享桥 8770 实测 `GET /api/files` 200 + `bridgeCounters.files` 在位。
- **TUI 已重建 release**：`modules/模块16_TUI终端面/target/release/eureka-tui.exe`（2026-12-01 12:30，2,638,336 B，sha256 `A02E1FC3…07B35`）。
- **未闭合**：① 两个 s0601 契约待人类裁决（`search-cap-idepane-tracekind-20261129-01` / `search-cap-eventenvelope-20261129-02`）；② cherry 主进程改动需重启 dev 生效（**已重启**，2026-12-01 断面生效）；③ 人类实测签收未发生。

### 2026-11-30 增补 · 新核→GUI 显示链路修复（思考链 / token / 时间戳 / 工具入参；双通道 PASS）

> 主线程 G2 closeout；独立验证叶（≠实现者）经唯一入口取证。承接人类 2026-11-30 指令「检查新核后 GUI 思考链/工具/命令/token/时间戳是否异常」。

- **诊断（已证）**：断点在「核不发 / 桥不译」，非 cherry 渲染能力——① 思考链：`model_runner` 只取 `delta.content`，从不读 `reasoning_content`，`execution` 无 reasoning 事件，桥无 durable reasoning mapper；② token：核 `message.assistant.usage` 非 opencode `tokens` 形、桥无 `usage→tokens` 翻译/无 `message.assistant→step.ended`，cherry 主进程 `finish` 无 `totalUsage` 且渲染层 `finish-step` 不读 `providerMetadata.opencode.tokens` → 落估算；③ 时间戳：compat `/event` 丢 `appended_at_ms`、durable 帧无 time；④ 工具：帧无 time、success 无 input、别名表缺 `skill` 等。
- **修复（三面）**：核（`model_runner.py` 捕获 reasoning_content；`execution.py` 发 `part.reasoning.*`/`part.reasoning`；`http_api.py` compat 保留 `appended_at_ms`/`seq`）；桥（`u0_http_bridge.py` 新增 `_DurableReasoningMapper`、text/tool 帧补 time、tool success 补 input、DELTA 加 `part.reasoning.delta`；`u0_kernel_adapter.py` `message.assistant→session.next.step.ended` 带 `tokens:{input,output,reasoning,cache}`/`finish`/`time.completed`，history `usage→info.tokens`）；cherry 渲染层 W/X 授权区（`AiSdkToChunkAdapter.ts` `finish-step` 读 `providerMetadata.opencode.tokens`→`finish` 兜底 usage；`MessageAgentTools/types.ts` 补 8 个工具别名）。**未改 cherry 主进程 `EurekaAgentService.ts`**。
- **通道 A（适配器）**：**PASS**，197 用例全绿 + 红先证；证据 `test_reports/anchor_reasoning_gui_verify/`（含 cherry renderer 35 经 python→node 托管；avail_min≥7155MB / orphans=0）。
- **通道 B（MDLT hard）**：**PASS**，`eureka_kernel_reasoning_token_live@1.0.0`；真实核+真分片子进程+真实桥 mapper，17 帧，J1 reasoning 文本非空 / J2 `step.ended.tokens{in:11,out:3,reasoning:7,cache.read:5}` 与 usage 吻合 / J3 text/tool time 源一致 / J4 tool.called+success 带 input；证据 `test_reports/f702/reasoning_token_live/runs/run-20261130T091322Z__rt_live/`；manifest `.opencode/skills/mdlt-machinery/references/manifests/eureka_kernel_reasoning_token_live.md`。
- **变更档**：`.trae/documents/20261129_模块0_新核GUI显示链路修复.md`、`.trae/documents/20261129_模块8_GUI渲染层token与工具别名修复.md`。
- **task_id**：诊断 M=`ses_dd4925283ffepHujn8AfZylhWU` / C=`ses_dd49239fdffeeOTQ6xAlsRI9xN`；修复核+桥=`ses_dd4739609ffeE3WsMs9rfj2gRO`（子 K=`ses_dd46631d8ffeA5rY8FTHCy0VDT` / B1=`ses_dd465dd28ffezNNgWuXgrTI5Xz` / B2=`ses_dd465dcb3ffeIbWHszDeSjinIM`）；修复 cherry=`ses_dd4736e4bffeyDjq2MpjrHtGTI`；通道A=`ses_dd4519dc5ffek4h6RtGLHS267u`；MDLT=`ses_dd4517ac3ffezHL6GdZF6ndnw4`。
- **残余（交人类验收关注）**：① **cherry 渲染层已改源码，GUI 需重新构建**后才可见 token/别名修复；② MDLT 模型侧为确定性 fake（验证核发射+桥映射帧形状，**不**验证真实模型是否产出 reasoning/工具 → 人类实测）；③ 思考链仅当模型返回 `reasoning_content` 时出现（`deepseek-flash` 是否产出交实测）；④ 多 step token 取最后一次 step（非累加）；⑤ `test_u0_http_bridge.py` 5 项 **改前既有** 环境失败（governance 503 / 测试宿主缺 `.server`）未纳入本批判定，待干净基线复跑坐实；⑥ `_map_assistant_message` 的 sessionID 建议后续加 `aggregate_id` 兜底（低风险观察）。

### 2026-12-01 增补 · GUI 8 问题诊断与修复（本批 program-level 收口）

> 主线程（Lelouch/指挥档）G2 closeout；逐节点召回 G0-zero-mask-meta-discipline-ritual。诊断 6 叶 + 修复 7 叶 + 验证 1 叶。用户 2026-12-01 GUI 测试报告。

- **止血**：4 个无窗口残留 eureka-tui（20868/21056/27044/42928）已精确清除。核=新核 prokaryon(23336，已重启加载修复)/桥=8770 共享，确为新核新桥未误连旧核 4096。
- **逐项（代码+单测+CDP 机测 dev-122）**：
  - P1 TUI 无窗口=**不处理**（用户裁交其他支线）。诊断：`EurekaTuiLauncher` spawn `stdio:'ignore'`→std NUL 黑屏 + Node 无 CREATE_NEW_CONSOLE；修向=PowerShell `Start-Process -PassThru`。
  - P2 blackbox「桥不明」=实为链第2点「核 KRL」写死旧核 4096。修=探针运行期参数化(模块10+dist 重建+cherry bridgeRuntimeParams)；public `blackbox-krl-probe-param-20261201` awaiting_human。CDP 第2点核实心 ACTIVE/桥实心→**PASS**。
  - P3 遮挡=贤者复合按钮溢出压邻→`permissionModeTool` 纯图标化；CDP rect30px/无文字/overlap=false→**PASS**。
  - P3b 图标=被遮挡实为「斜杠命令」Terminal 撞 TUI→`SlashCommandsButton`→SquareSlash；CDP `lucide-square-slash`→**PASS**。
  - P4 TUI 按钮中文=删可见 span 保留 aria；CDP 文本空/aria 在→**PASS**。
  - P5 无思考链+无回复+停=①核 `projector.py` 不投影 `part.reasoning` ②`task` 默认异步父回合不等结果即收口。修=projector 加 reasoning + `execution` 两遍式异步等待合成(保留 fan-out)。CDP 思考链显示+最终回复非空→**核心 PASS**；工具块肉眼 UNDECIDABLE(数据层完好/全库渲染失败=0)。
  - P6 工具块渲染失败=核 dict result→`truncateOutput` `output.slice` TypeError。修=coerceToDisplayString 归一+renderTool 守卫。红先证绿；live UNDECIDABLE(眼见)。
  - P7 多开供应商=CLI seed 硬编码单 provider + importLlmSeed 整体替换。修=start_dev seed 遍历全 Cherry-* + `llm.ts importLlmSeed` 按 id 合并。CDP providers=**61 条**(merge 生效)+deepseek enabled 有 key→**PASS**。
  - P8 默认提示词=非 rules(预期内)，是 `eureka_system.md`(含 EUREKA-4096)活注入。修=删人设+`prompt_assembly` 对 eureka 不注入(治理由 rules-0 兜底)。单测 system 无 EUREKA-4096/You are Eureka、仍含 rules/skills；live 探问 UNDECIDABLE(404)旁证 rules 保留无身份。
- **变更档**：`.trae/documents/20261201_模块i_异步子代理结果合成与思考链投影.md`、`20261201_模块10_核探针运行期参数化.md`、`20261201_模块i_清理eureka默认人设提示词.md`、`20261201_模块8_GUI顶栏输入栏UI修复.md`、`20261201_模块8_工具块渲染失败修复.md`、`20261201_模块0_多开供应商配置seed修复.md`、`20261201_模块8_importLlmSeed合并语义修复.md`。
- **验收实例**：dev-122（offset122，vite5295/cdp9455/api23455/kernel23336/bridge8770/hsg8779，provider present，healthy）。`EUREKA_SPECTRUM_OFFSET=122 python start_dev.py --stop` 释放。
- **残余/待裁**：① P2 public contract 已由 Geass 按人类 2026-12-01 直接授权落盘（`public/schema/blackbox/{probes.registry,probes.schema}.json` 1.2.0→1.3.0、CHANGELOG 1.3.0；`registry.contract.test.ts` **15/15 绿**、Draft7 校验 0 errors；治理事务 snapshot `blackbox-krl-probe-param-20261201` 仍 awaiting_human 供审计，可补裁）；② P8 legacy 副本**已清**（`OpenCodeKernelManager.ts` eureka.prompt 删、`~/.config/opencode/opencode.json` agent.eureka.prompt 删〔key 未动未打印〕、`AgentService.ts`/`useEurekaEngage.ts` instructions→中性；单测 40+10 绿、grep 无活跃 EUREKA-4096；`out-*` **43 个编译残留**含 EUREKA-4096 字符串，下次 build 自动覆盖，未删）；③ `ConfigSeedService.f21r4b.test.ts` 2 处旧断言已更新为合并语义（7/7 绿）；④ P5②/P6/P8 live 眼见项需「新开活跃 kernel 会话」复测(dev-122 UI 会话绑 terminal 会话致 prompt 404)。
- **task_id**：诊断 D1-D6=`ses_dcfa9c74…`/`ses_dcfa98b1…`/`ses_dcfa9659…`/`ses_dcf99a81…`/`ses_dcf99458…`/`ses_dcf990ca…`；修复 核=`ses_dcf82b9f…`/blackbox=`ses_dcf828a7…`/P8=`ses_dcf71ac3…`/UI=`ses_dcf717e8…`/工具块=`ses_dcf715e6…`/供应商=`ses_dcf7131b…`/merge=`ses_dcf5e80f…`；验证=`ses_dcf4df77…`；legacy清理=`ses_dcef3377…`；Geass落盘=`ses_dceea45e…`（task_id 全值见本回对话台账）。
- **回退**：V=0 无 commit；各修复回退点见各自变更档。

## 2026-12-02 增补 · f29 W6 工程仓初始化 + 逐轮热加载（主线程 G2）

> 人类 2026-12-02 授权 f29 权威支线；四项裁决（工程仓=会话工作区+触核 / 初始化复制 rules+skills+agents、只新增不覆盖但模板覆盖刷新 / “不再提醒”勾选 / 独立初始化演出）。变更档 `.trae/documents/20261202_模块0_f29工程仓初始化与热加载.md`；四锚 append（spec §十五 / topology §十四 v7 / tasks §六 v23 / checklist §二十九 / note §二十八）。

- **已实现**：
  - **W6-A 工程仓穿透（触核，add-only）**：Cherry workdir = `session.accessible_paths[0] || EUREKA_PROJECT_ROOT`；`location.directory` 全链透传（Cherry→U0→核 create/prompt）；核 `SessionState.repo_root`；`prompt_assembly` 双根（工程仓 rules/skills，应用根治理人设/segment，且治理人设/缺省段 app-first）；`builtin_tools` contextvar；`task` 子会话继承根；**同会话切仓下一轮换根**。
  - **W6-B 初始化核心（主进程）**：`EurekaProjectInitService`（probe / 六对标物 init / 模板复制 rules+skills+agents / force 只刷新模板内文件 / 防破坏 / 决策记忆 userData）；6 个字面量 IPC；preload `window.api.eurekaProject.*`。
  - **W6-C UI**：`useEurekaProjectInit`（off→on / 切仓两时机）；`EurekaProjectInitDialog`（“不再提醒”）；`EurekaProjectInitPerformance`（scanning→lighting→assembling→done，reduced-motion 降级）；`EurekaForceInitButton`（rail/tab 右侧）。
- **独立验证（W6-D，非实现者）**：**FC11 PASS**（pytest 57 + 真核/真桥 live A→B 切根、非法 400）；**FC12 PASS**（12 单测 + 真实服务类 32/32 + 防破坏 RED/GREEN）；**FC14 PASS**（直连核 / 真桥 / **真实 TUI 二进制 ConPTY 无窗** 三面两轮 system 可检索 + 会话连续）；**FC13 通道 A 11/11 + 红先证 PASS，UI 注入 `BLOCKED`**（无隔离可注入 dev；禁触人类 Cherry 23333 / 共享核 23336 / 桥 8770）。
- **残余 / 待人类活测**：FC13 UI 注入（点 eureka / 切仓 → 弹框 → 初始化落盘 / 已存在不弹）需人类在 Cherry 实测或另起隔离 dev 补 CDP；读面显示工程仓根可另取 `session.created.data.workspace_root`；旧 `EurekaProbeButton/useEurekaProbe`（8 目录口径）建议删除/改指向；**流程残余**：FC11/FC14 live 为自建隔离 harness，未走 `test_entry_adapter.py`（适配器无该 recipe），正式 MDLT 证据链建议补 recipe。
- **task_id**：W6-A 父 `ses_dcacddaceffehWnkcxgDyxHUYk`（K=`ses_dcabf2a66ffejmSies2K0lJYNe` / U=`ses_dcabf0af7ffe0UrDCZoA4YMgL2` / C=`ses_dcabf0ab3ffeuc2mcsQFa4ucBF` / A3=`ses_dcaa95d4bffeCx7nf4gpbBo5RV`）；W6-D FC12=`ses_dcab36a04ffeqeCpZ0rorC6QPw` / FC13=`ses_dcab3412dffeHZfcQ7XI82ewIR`；W6-B/C 执行叶缺失（未获 task_id，不编造）。

## 2026-12-02 增补 · f44-runtime-bundle W1（主线程 G2）

> 人类裁决：Q3_K_M 焊入、仅本地无网络兜底、GPU 优先 CUDA→Vulkan→CPU、eureka 工具 best-effort 全开仅警告、打包后置、22 skill 全一般化。四锚 `.trae/specs/f44-runtime-bundle/`；变更档 `.trae/documents/20261202_模块0_f44-runtime-bundle.md`。

- **W1 三叶完成**：
  - **F44-A 本地模型运行时**：`resources/runtime/**`（Q3_K_M + cpu/cuda/vulkan 三后端，≈1.41GB，gitignore）；`EurekaLocalModelService`；CPU/Vulkan 真机 live（`/health` 200、`/v1/chat/completions` 200；Vulkan `-ngl 99`、`layer 0 assigned to Vulkan0`；CUDA `--list-devices=none`）；49 测试 + FC1/2/3 红先证；无标准 provider 注入 `eureka-local`；`ModelFallbackBanner` 全局；工具 `degraded=true` 审计。
  - **F44-B 三层根/Resolver**：`ledger/runtime_architecture.md` + `runtime-manifest.example.json` + `runtimePaths.ts`；18 测试 + 变异体红先证；`.nodejs/...-win-x64/` 解压不完整（无 node.exe）已登记。
  - **F44-C 技能一般化**：22/22 扫描 PASS（105/105 文件），9 改（G2/G3/X1/eureka-migration/M4-ring/M4-ten/S5/X2/X4），13 复核未改；RED 双跑 + 独立复核。
- **W2 F44-D 独立验证**：FC1 PASS（49+18 独立复跑；CPU/Vulkan live；真 dev-250 主进程 `running vulkan@11822`；默认 `eureka-local` + 端点 200 中文）；FC2 PASS（live DOM 双态互逆）；FC4 PASS；FC5 PASS（22/22 + 独立 RED）；**FC3 PASS（单元+代码）/ live BLOCKED**；**FC6 BLOCKED**（FC3 live + 热加载 live 未全绿）；f29 W6 回归 39/39；benchmark 自测 PASS（CPU 53.14 t/s）。UI chatbox/eureka 实际回合 = UNDECIDABLE（dev-250 assistant-model 绑定错误）。task_id D=`ses_dc9fd0b69ffebslkVv24gAzwKA`。
- **W3 补口**：**F44-A2** 修 hydration 竞态（provider-settled gate；18 tests + 红先证；task_id `ses_dc9e59fe0ffeg0Vuprxho18vcJ`）；**F44-D2** 真 eureka `read` 工具审计 `degraded=true`（成功/失败两路、失败不阻断）→ **FC3 live PASS**；chatbox 真回复「我是Qwen…」→ PASS；R5 PASS；**F44-D3** 全隔离私有核（新代码）临时仓 `.eureka/rules` A→B 第二轮生效 + 同会话 `location=B` 逐轮切根 + RED 无 location 回主仓 → **热加载 live PASS、FC6 PASS**。D2 的失败根因 = 共享核 23336 旧代码，非产品缺陷。
- **三值**：FC1/FC2/FC3/FC4/FC5/FC6 = **PASS**；f44 = **程序级闭合（packaging defer）**；不宣称打包/目标机数据完成。
- **F44-E 打包设计**：`ledger/packaging_plan.md`（packaged 布局 / extraResources / before-pack 九步 / 三层根 / 平台矩阵 / 干净机验收）；**设计完成、执行 defer**。
- **task_id**：A 父 `ses_dca2a2d32ffeDDSC4rzRK7056f`（A1/A2/A3/A4 见 tasks）；C 父 `ses_dca29d54fffenZYdhZ0z1Q30bf`（四叶 + 复核见 tasks）；B 单闭包缺失；D=`ses_dc9fd0b69ffebslkVv24gAzwKA`；A2=`ses_dc9e59fe0ffeg0Vuprxho18vcJ`。
- **残余（accepted）**：F44-E 打包设计 defer；i5/E3 目标机真机数据；字面 UI `/agents` 点击入口未驱动；X1 T1 有界化；manifest TODO；`.nodejs` 解压不完整；audit 路径打包后 userData；traceAggregator 既有类型错误。

## 2026-12-02 增补 · GUI 可用性修复（人类 12 项；主线程 G2）

> 人类 2026-12-02 指令「授权你对界面可用性进行修复」+ 1–12 逐项。变更档 = `.trae/documents/20261202_模块8_GUI可用性修复.md`；写面 = `cherry-write-surface.md` **Y 组**（逐文件列名）；每节点显式召回 G0-zero-mask-meta-discipline-ritual（Zero/lelouch）。

- **P0 运行面（已修并真机验证）**：
  - **首启 apiKey 分叉**：renderer store key ≠ 主进程 config key → `/v1/agents`、`/v1/models` 全 403、engage 失败。修 = 主进程 config 为权威 + `init.ts` rehydrate 后对账回写 + `useAgentClient` 优先权威 key（不新增 IPC）。真机 dev-231：`/v1/agents`/`/v1/models` **200**，eureka engage **成功进入 /agents**。
  - **provider seed 未落 store**：修 = seed 在 rehydrate 后应用 + 回读校验 + 幂等再应用 + `persistor.flush()`。真机：`deepseek` enabled/key 35、`defaultModel=deepseek-flash`，聊天页 banner 消失，chatbox 真回复 `OK`（Tokens 62/137/125）。
  - **输出不完整**：修 `thinking_callbacks` 丢块竞态 + `textCallbacks` 的 `TEXT_COMPLETE` 无块丢弃与空文本覆盖。真机干净 eureka 回合：`EUREKA-OK` + thinking 块，无 `chunk_dropped`/`text_complete_without_block` 报错。
- **GUI 面（通道 A 全绿 + 部分真机）**：
  - **3 工具折叠**：按工具名相邻折叠；纯同名组折叠头显示「工具名 ×N」（`bash→执行命令`、`read→读取文件`、`list→列出文件`、`write→写入文件`），思考/文本打断；混合组保持「N 个工具调用」。
  - **5 标签 x**：`HorizontalScrollContainer` 滚动按钮不可见时 `pointer-events:none` + CloseButton pointerdown 阻断；真机点击 Eureka 标签 x → tab 数 2→1、回 `#/`。
  - **6/7/8 规划/整理进展**：规划按钮 armed 凹入（`aria-pressed=true` + inset shadow）+ 输入框「规划模式」chip；发送后 MAIN_TEXT 内 marker + metadata，消息气泡折叠显示「规划模式」可展开，模型收到 prompt（真机模型按 X4 规划协议回应）；「锚点净化」改名「整理进展」+ 人类给定 tooltip；点击走 runtime pending auto-send（不清 session；无 session 先建默认会话）。**未真机触发自动发送**（避免 Homura 改写共享锚点；通道 A 覆盖）。
  - **9 重复按钮**：删聊天流上方隐藏侧栏与右侧伸缩/侧栏重复按钮（保留页面级）。
  - **10 强制初始化**：位置不变；`FolderCog` + 警示色/徽标 + 全文 tooltip + 二次确认（不再像普通刷新）。
  - **11 搜索**：恢复聊天流右上搜索按钮并接既有 `ContentSearch`；真机点击出现「搜索」输入。
  - **12 顶栏**：删 eureka、session 名；保留星、模型、工程仓名；真机显示 `deepseek-flash | Cherry-deepseek` + `eureka_agent`。
  - **4 左侧 Agent 身份行**：溯源结论 = 「多 agent 切换/新建/编辑/删除」是 **cherry v1.9.13 原生**、eureka 单 agent 不需要；AgentRow 本身是 f30 B6 D5b 的身份行。已**删掉 cherry 管理菜单**（含 +/切换/新建/编辑/删除），保留静态星+名称（f30 语义）；编辑仍可从星头像点击 `AgentSettingsPopup`。
- **验证**：通道 A 合并 11 文件 **71 passed** + main config **2 passed**；WP3/WP6b/WP1a/WP1b 各自 RED→GREEN；i18n check 通过；本批文件 tsgo 零错误。真机 dev-231（offset 231，vite 5404 / cdp 9564 / api 23564 / 共享核 23336 / 桥 8770）**保持运行供人类试用**。
- **task_id**：侦察 R1 `ses_dca16d25affeBu262RY8zew61l` / R2 `ses_dca16b294ffe9bseU8fSvgadN0` / R3 `ses_dca16904affeTNoViMyRKWRHC5` / R4 `ses_dca166484ffes8OJB7lX31jmnA`；WP6 溯源 `ses_dc9fe6d71ffeGkMFyKBtpcEHFy`；WP6b `ses_dc9da4168ffeQeQfSokrKOkjm7`；WP1a `ses_dc9fe42f6ffeji32kabk6LIJse`；WP1b `ses_dc9fe2833ffewijHuysbFCaUhd`；GUI lead `ses_dc9fdd87dffeNEZeThuUTu62KT`（L-Shell `ses_dc9f32731ffed8sxYpMpTshxKj` / L-Tools `ses_dc9f31c45ffeoYrYRTTE03NE0Q`（已续接 WP3b）/ L-Plan `ses_dc9f313dfffeaxWcJZZYx94dB4` / L-Search `ses_dc9f30cfbffeM64Yg0VwV8IIad`）。
- **残余**：① 整理进展自动发送未真机触发（治理副作用；需人类试用确认）；② 工具折叠头 live 仅见修复前 `list ×3`，WP3b 后以单测为准，需人类肉眼复核；③ 全局跨 agent 历史搜索不在本批（仅聊天流内）；④ 主进程配置修复需重启生效（已重启 dev-231）；⑤ `upcLiveProjection` 2 个既有失败与本次无关（还原后同样失败）。

## 当前基线（磁盘可证）

| # | 基线 | 证据 |
|---|---|---|
| **A1** | **三线锚点 program-level 闭合**（非技术全绿）：F34 四锚 append `已闭合（program-level, human directive 2026-11-24）`；F701 gen18 FIXED `sha256:f2a67af398cbbbbbf599c02377f7aa6d3d02624284580939ae478b0a3cd8d823`；F701-a gen9 FIXED `sha256:21d64ef08fa1b085ef9251370d6ccaebf40e9ecaedc72934b656bc68a570439d` | 变更档 `.trae/documents/20261124_模块0_F34_F701_F701a闭合.md`；`.trae/specs/f34-subagent-hang-guard/` 四锚；`test_reports/homura_closure_20261124/gen18_sha256.txt` / `gen9_sha256.txt` |
| **A2** | `anchor_validate` verdict=PASS / **block=0** / warn=2（`AH-MISSING`×2，F701-a legacy 头）；F701-a ledger 原值 `52/25` + `STILL_NOT_ELIGIBLE` 保留、未伪填 | `test_reports/homura_closure_20261124/integrity.json` |
| **A3** | **R18 性能基线（n=21，唯一权威口径）**：root p50/p95 = **811.4 / 976.0ms** vs 旧核同新桥 **993.5 / 1144.8ms**（Δp50 −182.1，95% CI[−286.6,−98.2]）；分段 B_bridge 629.1→481.0；child p50 **209.8** / p95 **2049.1 = FAIL(p95>300)**（R17 P5 为 207.3 / 258.6） | `test_reports/r18/R18_REPORT.{html,md}`；变更档 `.trae/documents/20261124_模块0_R18停止时延内核join异步化.md` |
| **A4** | **磁盘止血（程序级闭合）**：工程 ≈139GB → **≈70.0GB**（test_reports 112.3→**57.32GB**）；F1–F8 + R1/R2 修复；通道 A 五案全 PASS（207 例） | 变更档 `.trae/documents/20261121_模块0_磁盘空间止血与写面治理.md`；`test_reports/f40_test_adapter/runs/20261124T0236*` |
| **A5** | **运行栈**：以 `test_reports/runtime_ports*.json` + 实际监听 owner 为准（`status_20261123_mdlt` 的「23336 / 8770 未运行」已被磁盘实测反证：四端口 LISTEN；C-02 登记于 ANCHORSHISTORY §四-14） | 端口实测 |
| **A6** | **GUI-116「会话改动」diff 修复（2026-11-27）**：根因 = 2000 文件窗口被 `test_reports`（≈486k）/`sandbox` 吃光 ⇒ 生产 manifest `modules=0`，深层源码改动不可见；修 = 分档优先级 + 12000 窗口 + `target/out-offset-*` 跳过 + 低优先目录不击穿缓存 + added 空前态全新增 diff。真机 dev-96：`diffNodes=22/24`、弹层出现、深层 modified/added 均出 diff | 变更档 `.trae/documents/20261127_模块8_GUI116会话改动diff修复.md`；`test_reports/gui116/`（closeout + run-scoped measure/截图） |
| **A7** | **GUI-003/004 档位坏按钮修复（2026-11-27 已闭合）**：根因 = 桥 `_handle_apply_mode` 致命事务内 `reload_config_light()` 对 prokaryon 恒 `POST /config/reload` 404 → 整事务回滚 → 500 → 渲染层回滚档位（sage→sage）。修 = reload 移出致命事务改提交后 best-effort（失败仅 WARNING，对齐 `/api/madoka/state`），persist+audit 仍原子；`prompt_segment_reloaded` 如实。通道 A `test_u0_mode_control.py` 33P/6S + 红先证 AssertionError；通道 B full 隔离 dev-82 真机点击 `sage→command` PASS（桥 tier=command / `bridge_mode.json`=指挥档 / 审计 常规档→指挥档 / `http500_seen=false`）；残余 = MDLT 正式 recipe 待 G-B 注册（`--mdlt-gate warn`） | 变更档 `.trae/documents/20261127_模块0_档位切换reload致命回滚修复.md`；证据 `test_reports/f702/f/tier_fix_live_retry_20261127T152837Z/evidence/eureka_tier_live/`；manifest `.opencode/skills/mdlt-machinery/references/manifests/eureka_tier_live.md` |

## 未闭合项（接续必须带走）

- **B1 R18 尾部**：child p95 尾部（同 target 3 尾 392.3 / 2049.1 / 2814.1，跨进程分裂 + 低 avail 带）；B_bridge 残差（仍高于旧核 300.3）；Delta 队头 / 停止确证未量化。
- **B2 F702 执行门已开（2026-11-25）**：门 = **R15 收口（program-level，人类签收）+ F701-a 形式校验（17/17）**；V2(G07)=批准 / V5(G19)=A 已裁。**面-A 交接完成**（`test_reports/f702/gate/GATE_RECORD.md`、`test_reports/f702/r15/CLOSURE_RECORD.md`、锚点 v2.2 gen2）。**面-B 已闭合（11-26 人类签收）、面-C 已收口；面-E 在飞（F1 PASS / F2 UNDECIDABLE / F4 BLOCKED）、面-D 待签收**。面-A 余项：1-01a 规范门红（模块12 TS6133，他线）、1-01c SSE 绿侧、1-01e 签名 accepted residual（OSS 免费通道）、FC12 38 项待裁、R15 残差 R-1/R-2。
- **B3 HSG / H-14f 人类签收未发生**；三镜 OI-1（历史死代码）/ OI-2（`public/schema` active 枚举，s0601 候选）/ OI-3（serve 动态活测）仍 open。
- **B4 F35 未全局闭合**（V4 已批准全冻结 + 代码级接线完成，`root_pacing` 生产者缺位）；原七字段残余清单漏列，本清单已补。
- **B5 G20 无关闭记录**：新核 SSE `part.text` / `message.assistant` 未被桥 `DELTA_EVENT_TYPES` 与主进程 `TYPE_MAPPERS` 识别，H1/H2 BLOCKED；此后无一处声明已修。
- **B6 MDLT 未闭合 8 项**：U2 陈旧映射 404 / U3 `sessions.index.db` 跨实例 / U4 `madokaEnabled=false` / U5 seed 明文 / 核健康根修 / `input_ok` 抖动 / `parallel_pairing_full` 未演练 / 多栈 guardian 抢绑。
- **B7 磁盘残余 6 项**：r15 / r16 / f17_r4 ≈8GB 判据证据未动；dev70 / 77 stdout ≈6.4GB（被引用）；baselines `.json` 无配额；cold 归档 20GiB 仅告警；整房箱创建者未定位；正式取证未覆盖 `kernel_guardian` 侧。
- **B8 已裁暂缓 / 未起**：启动面 D7（f34 挂起守卫入复活链）/ D8（OS 自启）经人类裁决暂不纳入；R17 dedicated 8781 / 23342 未起。
- **B9（2026-11-27 新增 · 已加固与实机验证）prokaryon 租约心跳**：缺陷 = 活跃 turn 在检查点之间阻塞 >TTL 时租约仍过期（`lease_expired` 回收杀在飞 turn，f38-b 空窗根因）；根因 = 心跳 cadence 与续租 margin 不自洽（默认 TTL 30s 下 beat 全落在续租窗口外、到期点 renew 得 STALE → 首次即静默停跳）。**修复链**：①`execution.py::lease_heartbeat_interval_s`（`interval=min(10, ttl/3, margin/2)`，默认 ⇒ 2.5s）+ 连续失败可见化；②加固 R1–R4（FENCING_STALE→fail-closed `lease_lost_reason` 不 re-acquire / 心跳锁 `acquire(timeout=interval)` + `lease_heartbeat_lock_timeouts` / legacy 也起心跳 / 墙钟与 TTL 错配仅可观测）；③第四轮窗口内退避重试（`LEASE_RENEW_MAX_ATTEMPTS=5`，0.2/0.4/0.8/0.8s，锁外 sleep）⇒ renew 连续失败 k≤4 可恢复；④shard exec `/healthz` 新增三只读计数。**默认 TTL / fencing / `expires_at<=now` 判定均未改**。**进程级实机证据（红队，真 provider `deepseek-flash`）**：B1 长阻塞 42.2s→completed、lease span≈42s、`lease_expired=0`；B5 并发两会话各终态正确；B6 隔离 dev 栈 2/2 completed（`drive=kernel-http`，CDP 未达）；C2 k=1..4 恢复 / k=5 可见过期；C3 B1/B2 回归通过；C4 shard 计数出现且递增。**GN-004 三轮，最终「警示放行」**（核心 FIXED 采纳；指出口径与漏项，已第六轮补全）。**契约级 open → 已裁并落地（人类 2026-11-27：G1=A / G2=B）**：G1 接受 `idle+reason=lease_expired` 为收口语义（不改 `TERMINAL_REASONS`），桥侧仅 add-only 透传 `reason`（`u0_kernel_adapter._map_v1_event`），桥与 cherry 早已把 idle 当终态；渲染侧 follow-up R1–R3 已登记（只读审计，未越权写 cherry），见 `.trae/documents/20261127_模块0_租约过期收口语义.md` + `test_reports/f701a/g1_consumer_20261127T061656Z/`。G2 router `/healthz.lease` 后台聚合（TTL 2s / 单 shard ≤500ms / 并发≤8 / 上限 32 / 请求路径只读缓存；不可达→`null`+`partial`/`unavailable`，**不假 0**），契约 `execution_contract@0` 0.2.0→0.3.0（additive MINOR），并把测试闸门回钉 `>=0.3.0`（防版本回退），见 `.trae/documents/20261127_模块i_router租约计数聚合.md` + `test_reports/f701a/g2_router_healthz_20261127_141453/`。**GN-004 复审二（G1/G2 落地）**：事务 `gn004-prokaryon-lease-heartbeat-20261127-04` 已提交（等待终态；前三次观察均已有实质结论，其中最终一次「警示放行」的 4 处口径问题已第六轮补全）。**残余**：k≥5 按设计过期（可见）；回收依赖读路径（`state()`/`list_sessions` 触发，心跳死亡后任何 GET 仍杀 turn）；UI/CDP e2e `BLOCKED`（CDP 握手超时 + 既有 G20/H1/H2 渲染缺口，不与租约混判）；死常量 `LEASE_HEARTBEAT_MAX_CONSECUTIVE_FAILURES` 待清理；环境债 70+ 个 2026-11-26 起 `shard_worker --port 0` 孤儿（非本轮、未按名清理）；f38-b note「跨模块待修」登记已过期，待该支线 owner 回执。**证据**：`.trae/documents/20261127_模块i_租约心跳默认TTL修复.md`（§补记一~六）、`test_reports/f701a/lease_final_20261127/FINAL.md`、`test_reports/f701a/lease_redteam_20261127T114213Z/{phaseB,phaseC}/`、`test_reports/f701a/lease_hardening_20261127T050637Z/round4/`、`test_reports/f701a/lease_heartbeat_indep_20261126T164535Z/round2/`。**最终 sha**：`execution.py`=`3eafe81d6575af3d10a16c73c246eb9217702f513c354a4b2216eaa7dd301059`。

## 下一步

- **C1 R18 后续**：child p95 尾因归因（跨进程分裂 / 低 avail 带）、B_bridge 残差收敛、Delta 队头量化。
- **C2 PKG-U 待人类批**：Rd 刺探轮唯一行动 = PKG-U 生产规模 G1 定向 trace；**consent expiry 2026-11-27**。
- **C3 F702 面-E 在飞（2026-11-27）** → 已做：F1 21/21 PASS（dev-16 full 栈，已清理）；待做：F2 补 main/bridge-recv/kernel-recv/store/commit 5 段器械后重跑、F4 leader 冻结 metric_defs/bc_distribution 后采 n=31；面-D 待人类签收；证据 [FACE_E_SUMMARY.md](file:///d:/eureka_agent/test_reports/f702/f/run-20261127T040439Z/FACE_E_SUMMARY.md)。
- **C4 锚点净化后续**：三波已闭合（current-note −75.5% / AGENTS 状态段 / 任务族折叠 14 族 53 件 sha 全对账）。**残余**：① 未折叠 6 族（f30 / f9 / f32 / f31 / f23 / s3a）待 owner 回执；② 22 条待裁项（R-01..R-22，含 F702 门 vs R18 已改产品码、双 HSG root、W1-β 口径、AH §四-11~§四-20 结构位置）；③ `ANCHORSHISTORY.md` 255,004 B 触发按域拆分评估（本轮不拆）。**第四波（2026-11-27）**：current-note F702 状态对齐（面-E 在飞）+ 新增 F702 路由行；入口 = `.trae/documents/20261127_模块0_锚点净化第四波.md`。

## 风险

- **D1 密钥**：R18 早前误打印 `opencode.json` 泄露 DeepSeek key，已脱敏 20 处、残留 0，**建议轮换该 key**（清单 `.trae/documents/20261124_模块0_R18密钥脱敏清单.json`）。**2026-11-26 f42 主线程再次误回显同一文件（`ConvertFrom-Json` 失败）⇒ D1 复发；强烈建议立即轮换该 key。**
- **D2 运行链 P0 设计缺陷未修**（prokaryon 无看护 / lease 无 TTL / 桥 `kernelChannel` 读缓存且半死不置 down / `counters()` 吞异常造假绿 / 多栈竞抢共享桥）→ **故障会复发**。**（2026-11-27 更新：其中「lease 硬 TTL / 活跃 turn 不续租」一项已修——心跳 cadence 与续租 margin 不自洽致默认 TTL 下零成功续租；修复已由独立复核判 FIXED，见 `.trae/documents/20261127_模块i_租约心跳默认TTL修复.md` 与 B9；本行其余项仍 open。）**
- **D3 写者冲突**：current-note 在 2026-11-24 盘点窗口内曾被并发改写一次（139,260 → 143,228 B）；Wave1 落笔前已重算 sha256 比对一致。
- **D4 七字段陈旧**（本轮已修）：原七字段停在 2026-11-07 且被标为「历史」（C-05）→ 已按 11-24 断面重写，旧文原文见 ANCHORSHISTORY §四-19。
- **D5 S5 阶段 E·W1 口径**：current-note 内无 ≤2026-11-24 的更新，唯一来源为 2026-11-04 口径（`.trae/specs/s5-finalization/spec.md:17`）→ **待人类裁定**。

## 现行约束（非进度、仍生效；原文 → ANCHORSHISTORY §四-17 / §四-19 / §四-20 与归档 `03`）

- **F702 规划基线**（**v2.2 / gen2 已固定**；四锚 + FOLLOWUP sha 6/6，`anchor_validate` rc=0 / block=0）：36 点 / 6 波次 / 9 个 [P] 组（含 P-EF-1）/ MIS=12 / 令牌 25 / 覆盖 29/29；人类 [V]：V1=A（`interrupt()` 接 TX4 14 字段）、V2=批准（G07 MINOR）、V3=完整开放 shell + `public/` OS 级只读（无审批门 / 无沙箱）、V4=B（`task` 默认异步 + 同步兼容开关）、V5=A（tool_intent 默认给工具）、V7–V11 已裁、V12 取消、V6 预注册；**执行门 = R15 收口 + F701-a 形式校验 → 2026-11-25 已 OPEN**。
- **N 口径**（2026-11-15 裁决）：**N 不设产品硬上限**；本阶段实验 / 验收基线最高 **160**，N 档 `10/20/50/100/160`（每档 21），**N=200 不做**。160 为阈值设计语义（防无界过度工程），非产品上限；`MAX_SUBTREE_NODES` 已降为可配置采集安全界（默认 256 + 时间预算 + 显式截断）。FPS 目标 60fps（`p95 frame_time ≤16.7ms`）/ 底线 30fps（`p99 ≤33.3ms`），不锁 60。
- **档位语义**（f26）：狂奔档 = 指挥档关闭人类干涉版（禁止 question / 对齐、未闭合不得终止 / 暂停）；治理权委托边界：资源自主处置不骚扰人类 / 契约变更视作预授权 / `public/` 保护全局生效 / 一级事故写档不上报 / GN-004·Homura·Geass 生效但关人类裁决；**指挥 / 疯狂档均强制显式调用 `G0-zero-mask-meta-discipline-ritual`**。

## 口径更正登记（2026-11-24 锚点净化）

> **frontmatter 去重（C-01）**：原 `status`（L10）与 `status_20261107`（L11）两键同文、均停在 2026-11-07，原文为「2026-11-07 现状对齐：S5 阶段 E · W1 进行中……**当前先做锚点净化，不跑测试**」——该「现状」已过期 17 天。现折叠为 `status_now` / `status_closed` / `status_open`；旧两键与其余 21 个历史 `status_*` 键原文逐字存 ANCHORSHISTORY §四-20 / §四-11~§四-20。
> **七字段（C-05）**：见「七字段」节首口径更正登记（旧块标题「2026-11-07 09:xx 历史状态」）。
> **共享栈运行态（C-02）**：`status_20261123_mdlt` 的「共享核 23336 / 桥 8770 当前未运行（仅 8779 / 23333 在听）」被磁盘实测反证（23336 / 8770 / 8779 / 23333 四端口均 LISTEN）；现行以 `test_reports/runtime_ports*.json` + 实测 owner 为准，原文存 ANCHORSHISTORY §四-14。
> **F702 门状态对齐（2026-11-25）**：按人类指令「检查。对齐现状，更新锚点」，由 F702 面-A 权威主线程回写 `status_open` / 七字段 6 / B2 / C3 / 现行约束 F702 行。**改动依据** = `test_reports/f702/gate/GATE_RECORD.md`（门 OPEN）+ `test_reports/f702/r15/CLOSURE_RECORD.md`（R15 program-level 签收）+ `.eureka/.anchors/specs/F702-kernel-potential-release/FIXED.json`（v2.2 gen2→gen3）。**旧文原文（保留可回溯）**：①`status_open` 原含「F702 执行门（R15 未收口）」；②七字段 6 原为「F702 两裁 + R15 收口」；③B2 原为「F702 未闭合：执行门 = F701-a 闭合 + R15 收口……R15 无任何闭合记录；V2/V5 待裁」；④C3 原为「F702 两裁 + R15 收口 → 未过不得发生产品改动」；⑤现行约束 F702 行原为「v1.4……V2/V5 待裁；执行门 = F701-a 闭合 + R15 收口」。
> **REMINDER-C-START 已按约删除（C 已启动，2026-11-26）**：人类 2026-11-26 确认「批准，授权 live 窗口；我去隔壁启动面-C」，按提醒块删除条件同步删除 `AGENTS.md` §六 与 `current-note.md` 两处提醒块；三锁证据保留于 `test_reports/f702/b/b1/SAFETY_VALVE_BASELINE.md` / `test_reports/f702/b/b3/VERDICT.md` / 面-C 写面 mtime 记录。

> **F702 状态对齐（2026-11-27）**：`status_now/status_closed/status_open`、全局判断、七字段 1/3/4/6、B2、C3 原写「面-B/面-C 可起 / 面-C 等 B1」（2026-11-25 门开口径），已被磁盘反证（面-B 11-26 签收、面-C 收口、面-E 在飞）；旧文原文逐字存 [ARCHIVE_current_note_F702_status_old.md](file:///d:/eureka_agent/.trae/documents/archive/anchors/purification_20261127/ARCHIVE_current_note_F702_status_old.md)（快照 [pre-purification](file:///d:/eureka_agent/.trae/documents/archive/anchors/purification_20261127/current-note_pre-purification.md)）。同批已按人类授权回刷 `zhongda/INDEX.md` + `F702-control-surface.md` 面-E 状态（快照 `purification_20261127/F702_zhongda_pre/`）。

## f42-tui-surface 断面登记（2026-11-27 · 主线程 G2）

> **权威四锚** = `.eureka/.anchors/specs/f42-tui-surface/`（FIXED **v2.3 gen7**）；**Phase 1 证据** = `test_reports/f42/phase1/PHASE1_CLOSURE.md` + `EVIDENCE_INDEX.md`（71/71）；**语义复刻** = `test_reports/f42/semantics/**`（511 项）；**接线与全量** = `test_reports/f42/wiring/**` + `test_reports/f42/mdlt/WAVES/W8_FINAL3.md`（251 案）+ `LEDGER_ROBUSTNESS.md`；**主线程台账** = `test_reports/f42/_ledger/MAIN_THREAD_LEDGER.md`。

- **已交付**：`modules/模块16_TUI终端面/`（Rust 单文件，release exe **2,550,272 B** / sha256 `15DAE565…CF0F67`，`cargo test` **327 passed**）；`public/schema/surface/surface_protocol.schema.json` **1.0.0**；cherry **8 文件**（深链 / 起源令牌 / 一键拉起 / 协议注册）；MDLT `f42_p11`–`f42_p19` 升 **1.0.0**；语义清单 511 项；MDLT 全量 **251 案**；桥 **add-only** `GET /api/session`；账本重复序列鲁棒性（tolerant 折叠 + fail-soft + `/healthz.governance`）。
- **点级三值**：**已闭合** = P1.0 / P1.5 / P1.6 / P1.7 / P1.8 / P1.9；**未闭合** = P1.1 / P1.2 / P1.3 / P1.4；**单元整体 = 未闭合**。
- **追加批 2（语义复刻，2026-11-27）**：七域 227 案 = 218 PASS / 0 FAIL / 8 BLOCKED(Phase 2) / 1 UNDECIDABLE(platform)（当时口径；已被追加批 3 取代）。
- **追加批 3（接线 + 全量 MDLT，2026-11-27）**：**251 案 = 249 PASS / 0 FAIL / 0 BLOCKED / 2 UNDECIDABLE(platform IME)**（raw 247/2，2 例 flaky 经 2 轮重跑全 PASS；空帧 0 / 零断言 0）。接线内容：桥 add-only 会话列表、历史水合、question_card 真链路（`governance/submit`→SSE→回执）、`@` 补全（50k 查询 p95 4.97ms）、静态模型/agent。**permission/授权语义按人类裁决彻底切除**（仅保留治理问询卡）。账本事故：`submission_events.jsonl` 重复 seq 致桥启动崩 → 定点修复 + 一般性 tolerant 折叠/fail-soft（9 单测 + 971 事务交叉校验全等）。三值 = **未闭合**（CP6 待人类试用签收）。
- **残余**：**R1** thinking 帧未观测（模型未发，非缺陷）；**R2** manual 态追新未直接观测（UNDECIDABLE）；**R3** 真机粘贴 UNDECIDABLE（ConPTY 无法注入 CSI paste，代码已修 + 单测绿）+ IME 组合态 BLOCKED(platform)；**R4** root 真实裁决 BLOCKED（prokaryon 无 permission 生产者、桥 reply 较验前拒）；**R5** TX4 14 字段真帧 / SSE 断线续读未单独取证。
- **判定口径（2026-11-26 人类裁决）**：SurfaceMode = **起源判定**——终端直起 / GUI 人点 = `root`（TUI 内 question 框可裁）；命令信号 / TUI 内命令 / 管道 / SSH = `spawned`（无裁决，只上行）；agent 完全模拟人类启动不在防护范围。
- **Phase 2**：入口门 **BLOCKED**（T1 面-C 工具注册 / T2 1-01b launcher / T3 3-09 无头 init 均未满足；[V2] 未发生；C1/C2/C3 未记录；且 P1.4 未闭合）。
- **回退**：V=0（无 commit）⇒ 删 `modules/模块16_TUI终端面/` + 撤销 `public/schema/surface/`（并回滚根 CHANGELOG 条目）+ cherry 逐文件快照恢复。
- **装置**：`dev-11`（offset 11；桥 8770 / 核 23336 / vite 5184 / cdp 9344 / api 23344）**仍在运行**，停止命令见 `test_reports/f42/phase1/_LIVE/DEVICE_STATE.md §四`。

## 活跃支线路由（一跳可达族入口）

> **2026-11-24 口径更正登记**：表内 **f34 / f41** 两行状态为 2026-10-19 / 11-03 时点快照（原文保真、未改写）；**现行**——f34 = program-level 已闭合（人类 2026-11-24 指令，见基线 A1）；f41 = 已闭合（人类签收；治理锚点 `F41-MDLT-STATE-20261123-03`）。其余行仍为各自时点状态。

| 支线 | 状态 | 族入口（唯一进度源） |
|------|------|---------------------|
| **F702**（核潜力释放 · 5 控制面） | **面-E 在飞（2026-11-27）**——F1 21/21 PASS / F2 UNDECIDABLE（缺 5 段器械）/ F4 BLOCKED（prereg 未冻结）；面-B ✅ 11-26 签收、面-C ✅ 收口、面-D 🟡 待签收、面-A 余项 FC10/FC12；整体未闭合 | [FACE_E_SUMMARY.md](file:///d:/eureka_agent/test_reports/f702/f/run-20261127T040439Z/FACE_E_SUMMARY.md) / [zhongda INDEX](file:///d:/eureka_agent/.eureka/specs/F702-kernel-potential-release/zhongda/INDEX.md) / [控制面](file:///d:/eureka_agent/.eureka/specs/F702-kernel-potential-release/zhongda/F702-control-surface.md) |
| **f42-tui-surface**（TUI 终端表面 · 模块16） | **接线完成 + 全量 MDLT 通过（2026-11-27，单元未闭合）**——251 案 = **249 PASS / 0 FAIL / 0 BLOCKED / 2 UNDECIDABLE(平台 IME)**；历史水合、会话列表、question_card 真链路、`@` 补全、静态模型/agent 已接；permission 语义按人类裁决切除；账本鲁棒性落地；`cargo test` 327；**待人类试用签收**；Phase 2 门仍 BLOCKED | [W8_FINAL3.md](file:///d:/eureka_agent/test_reports/f42/mdlt/WAVES/W8_FINAL3.md) / [wiring](file:///d:/eureka_agent/test_reports/f42/wiring/CAPABILITY_MATRIX.md) / [FIXED 四锚](file:///d:/eureka_agent/.eureka/.anchors/specs/f42-tui-surface/spec.md) |
| **f13-infra-sweep**（T17 增强执行体 · 基建全谱扫测） | **已闭合**（2026-09-30）——B0~B7.5 全闭合 + T9 收尾扩展批（E1~E30）+ T9-N 全批收口 + **T10′（E31~E37）七项全闭合** + **T8⑤ H2 人类终审签收**（2026-09-30「认可并批准」）+ ⑥ 上游承接回写 + ⑦ 支线闭合登记；**GN-004 终审 = 警示放行无 `[SOFT_BLOCK]`（`ledger/48`）**；**呈人类项 7 条**（O-47-11 复核 / E31 残留 / E33 桥增强建议 / E34 多开寻址边界 / E35 实例接线 / 旧 `.log.N` 处置 / O-48-3·6）待终验。旧 append-log → `archive/anchors/note/20`。 | [note/00_支线总纲与进度.md](file:///d:/eureka_agent/.trae/documents/f13-infra-sweep/note/00_支线总纲与进度.md) |
| **f14-session-abstraction**（会话层抽象与子会话呈现统一） | **已闭合**（2026-10-04 人类批准闭合）——F14 主体（E38~E58）+ F14d 追加批（E59~E62 + E51 重定位）全闭合；**E51 整体 = 已闭合**（V-1 四项判据落定）；**E51-b（OB-36/OB-51）= 当前不可判定**（人类裁决挂起、不影响闭合）；**I9-#4 真实打包 = 当前不可判定**（结构性）；F15（调度器/集群编排/可视化治理面板）= 预定·未启动。旧 append-log → `archive/anchors/note/20`。 | [note/00_支线总纲与进度.md](file:///d:/eureka_agent/.trae/documents/f14-session-abstraction/note/00_支线总纲与进度.md) |
| **f23-ac-paradigm-migration**（AC 范式全谱融汇迁移 · S5 阶段 E · W0 基座） | **已闭合**（2026-10-17 人类批准「批准F23正式闭合」）——B0~B1-R + E/E4/E5/E5b/E5c 全链；GN-004 全链警示放行或通过；产出 `.eureka/` 全形态（rules 9 / skills 落位 16 件〔E5c 后 13 活性 + 归档 3；E6 +3 → 现 16 活性〕/ 三族 / `.anchors/`）；闭合登记 = `ledger/closure_20261017.md`。**→ 2026-10-18 重开：E6 更正批（S0/S1 三件就地转化 + f25 定向修订；二级对齐事故更正）→ E6b 复核微调批**（人类复核四点：S0 结构对齐检查 / S1-gen 维度决策分层 / S1-merge 分层+TSL 协同态合流 / M4 描述补「TSL＝协同纪律缩写」；双通道全绿 + GN-004 警示放行〔F1/O3 修正已落〕；见 `ledger/E6_s0s1_conversion.md §十`）**——E6/E6b = 2026-10-18 人类批准「批准批核」，双批闭合**。** | [f23 spec](file:///d:/eureka_agent/.trae/specs/f23-ac-paradigm-migration/spec.md) |
| **f32-guidance-reconciliation**（规则载体一致性与误导治理 · 一级事故整改） | **已闭合（2026-10-18 人类批准「批准F32闭合」）**——事故档 + 四锚 + 补丁 + lint/sync/probe 落盘；T1 四轮 + T3 第四次 = 警示放行；V-f32-1/2 授权；P0 传染源清除批 + 二次更正批 + 元污染清污批已落；闭合批 = `ledger/closure.md §六`。 | [f32 spec](file:///d:/eureka_agent/.trae/specs/f32-guidance-reconciliation/spec.md) |
| **f24-dual-channel-suite**（全局双通道测试套装 + 语义映射表 · S5 W1） | **包圆攻坚 + P4/P5 修复批（2026-10-19）**——人类裁「要求包圆」→ 攻坚批：假阳性实证（黑盒 9F / GN-004 7F 族）、**b 类 8 项全授权落地（W1~W8 全绿）**、P1（测试侧；产品源已 fail-close）、P3 同步 E3、P2 草案在案（s0601 待上交）、CG-C1 5/5 + CG-C2 部分 + **CG-C3 SI 双 PASS（L5-c 转绿）**、CG-C4 待资源窗；**新发现 P4（治理红线·GN-004 write sandbox/public 双侧 allow）/ P5（Homura 闸门倒挂）** → 人类裁「按 A 修复」+ GN-004 审=警示放行（必改 F3/F8）→ **修复批：P4 代码阶段完成（A3 deny + module3 333 + module5 115）；P4 内核 config 阶段卡死（case C）未完成；P5 未开始**。known_diffs 24 条。 **→ 2026-10-19 P4 修复落地：阶段1（a3_declaration GN-004 组补 write sandbox/public deny 后置；module3 333P/module5 115P）+ 阶段2（内核 config canonical 整键重建 + 幂等 True；静/动复核 PASS）+ 核 4096 受控重启 live `/config` 键序已核（pid→21676）；残余 P5 待 GN-004+人类、CG-C4 待资源窗。**→ W1 条件闭合（2026-10-21）**：T3 六审警示放行 + SB-A′；CP-f24-0/1/final 已闭合；V-f24-1/2/4 批准；R-04 写入 AGENTS v39；f28-G3 = `IDEM-CAP-01`；**F24-β 预留**（S5 全部支线闭合后、分发前再冻结）；残余 B-07b / G2 UI / P5 R3/R5/R9。 | [f24 spec](file:///d:/eureka_agent/.trae/specs/f24-dual-channel-suite/spec.md) |
| **f24-beta-final-freeze**（F24-β · 分发前最终基线复跑/再冻结） | **预留（未启动）**——S5 全部支线闭合后、分发前执行；最终复跑通道 A/B、刷新 R-00b、对照当前冻结基线，零劣化后再次冻结；闭合 = 人类 [V] + GN-004 T3 + 冻结快照。**未执行前不得宣称分发基线最终冻结**。 | [F24-β spec](file:///d:/eureka_agent/.trae/specs/f24-beta-final-freeze/spec.md) |
| **f26-mode-switch-system**（模式与启闭体系 · S5 W1） | **F3-A 机器面 + 加固 + 受控 contract live + 8770 token gate 已闭合**（GN-004 final2 = 警示放行，无 SOFT_BLOCK）；**未闭合**：human Cherry UI live / b7 `persistentInconsistencies=13` / 生产 8770 正向令牌路径 UNDECIDABLE；8770 最终 pid **24132**（无 guardian，需恢复看护）。 | [f26 spec](file:///d:/eureka_agent/.trae/specs/f26-mode-switch-system/spec.md) |
| **f27-agent-cluster-tree**（agent 集群树 · S5 W1） | **已移交 W1-β（2026-10-19 人类裁决：f27 挂起 + 隔壁线程；F34+F27 并列运行）**——原线程退出；contract 裁决 / IS2 / F34 联动（D1~D3）均由 W1-β 承接；移交锚点 = `20261019_模块0_F34F27_集群树仲裁联动协同.md`。原状态（2026-10-17）：——B0 契约冻结（C1/C2/C3）完成 + B1/IS1 两叶完成（WP-A 纯函数层 29 绿 / WP-D 终止+留言 main 22+browser 9+preload 6 绿；回归 657 绿）；**IPC 落位已裁 = b 正式契约化（s0601 链上：草案 `subagent_cluster_actions` 1.0.0 + 适配包 GN-004 警示放行 `ses_eb64cbec0ffek6NYoI5O5I1o66` → contract 已受理〔`awaiting_human`，`f27-cluster-ipc-v1.0.0-20261017`〕）；IS2 待落定**。 | [f27 spec](file:///d:/eureka_agent/.trae/specs/f27-agent-cluster-tree/spec.md) |
| **f30-brand-presentation**（品牌与表现层统一 · S5 W1） | **收尾推进（2026-10-19）**——配色定稿 **03 Ember 暖橙** + D5a-r2 整体批准 + 动效通过（GN-004 审=警示放行）→ D5b 全实施（α→δ：Madoka 开关 + 清理面 + AgentRow；通道 A 26/26 + 通道 B J1~J6 red-green-ok）+ B2 定稿（Ember 全套 + 转曲）+ **字体换 Inter（OFL）重转曲** + **B3 置换 18/18** + B4 更新铲除（UPDATES_DISABLED + publish 移除）+ i18n D8~D10（scan 436→244；sidebar_title=Eureka）+ **残余清除批**（品牌面/死键 13/i18n:check 修复/resources/配置三件）；未决项已登记（保守保留项/法律文本/功能标识迁移/托盘观感一瞥）。**→ H1 终裁：已闭合（2026-10-21）**；品牌资产归档 `modules/模块11_品牌资产/`（28 文件 / MANIFEST 0 不符）；U15 推荐包（⑥保留/⑦自用声明/⑧兼容别名/⑨另批/⑩排序修复 i18n:check 0/⑪转 f26 W2）。 | [f30 spec](file:///d:/eureka_agent/.trae/specs/f30-brand-presentation/spec.md) |
| **f31-architecture-audit**（架构审计与清理 · S5 W1） | **执行与收口推进（2026-10-19）**——B1/C-01/C-02 全完成（CP-f31-1 闭合；G-f31-2 全裁含 Q3/Q9/C02-054 重裁）；**T6-A 执行**（cherry-studio/ 仅 .git；v1.9 完好）+ **D2 引导切除**（Router 引导门已切；RED/GREEN + 核侧命中；GN-004 检查点审=警示放行）+ **P1-A1/B1 两叶完成**（product_*.md 43789B/44278B；台账已回填）；**原 L1 两次卡死（case A/B）→ 已弃用（R4）**；新会话接续批：D3-A 半成品（seed_instance.py + assert_provider_ready.py 在案）、会话异常终止待续（验证 battery / 手册候选 / C-03 / GN-004 T2/T3）。**→ W1 审计闭合（2026-10-21 人类终裁）**：M4 确认；P1-C1 **216 = 可切 67 / 需适配 7 / 保留 142 / 不可判定 0**（3 探针已执行）；D3-A 最小修复追认、C-f31-6 条件解除；F4 共享核 `POST /config/reload` 200 已验证（no restart）；残余 = 执行期清理 / D3 agent 行·UI 门 / P1 67 项执行 / F4 正式替换（可选）。 | [f31 spec](file:///d:/eureka_agent/.trae/specs/f31-architecture-audit/spec.md) |
| **f33-cherry-skill-harvest**（上游技能清收转化 · 追加支线） | **收口（2026-10-19）**——B1 转化 3 件（demand-first-review / code-review / react-best-practices → `.opencode/skills/`）；B2~B4 删除（95+102 件 + scripts/CI/引用面；对账 0 残留；协同通告在案）；**GN-004=警示放行**（`ses_ead3c3145ffefwoB59Jdf4zp0Y`）；**H1 已批准闭合（2026-10-21）**；G6 产品面孤儿（24 件）/D1/D2/D7 收口后残余登记；v2 副本随 T6-A 删除（可逆）。 | [f33 spec](file:///d:/eureka_agent/.trae/specs/f33-cherry-skill-harvest/spec.md) |
| **f34-subagent-hang-guard**（subagent 无响应仲裁 · 追加支线，人类 10-18 立项） | **已立项（2026-10-19）**——机制：会话窗口（默认 15min）无活动 → 强制终止 + 上级「疑似卡死」上报（判「无活动」非总时长；特批参数可放宽；全类型全覆盖）；case 0/1/C 三形态已登记；**2026-10-19：已补「嵌套委派级联分析」至 note ⑦⑧⑨ + spec §七**（缺陷定位已清晰 = 引擎层 task/bash 挂起或 error 后父会话不恢复，case C 单 task 亦卡 → 非并行/bash 专属；子/孙/多重嵌套级联同源，仲裁须覆盖**每层会话** + **逐层解链** R-a~R-e）；待 B0 设计 → GN-004+人类批 → 实现 → 双通道（含多级嵌套用例）。**2026-10-19 规划批准（人类「F34 涵盖本工程+eureka，支线下分两条独立支线」；「W1∥ 并行启动 F34 B0 设计」）→ B0 机制设计 v2 已产（`ledger/B0_design.md`，F34-E/F34-D 双支线，含树级活动豁免/只 abort+确认/活动白名单/决策点①~⑭）；**GN-004 一审+二审均「阻断」**（引擎级约束：abort 必然级联取消后代 task job / 「疑似卡死」无信号承载+被阻塞父收不到 / 信号源词表错配）→ **人类 2026-10-19 裁决：F34 = 定向改核**（奠基期核心命题；以「委派 subagent 深度嵌套集群运行」为前提；该动核/桥/渲染层即动；**联动 f27 集群树可视化**；父等待=不算/树级豁免）→ **v6 定稿**（单一权威 + 人类决策并入 + 五审处置；4 件取证 `ledger/v3/**`）；**GN-004 一~六审均「阻断」**（六审根因 = **锚点集未同步**：spec/tasks/tests/f27_iface 仍旧口径）→ **v7 = 全锚点集整合 + 安全修正（D2/D4/D6/D7/D8/D9）+ 新裁（SB-A 以 B0 为准 / N6 retry 算无活动 / N7 特批允许自填+留痕）→ 七~十二审逐轮修正 → 十三审 = 警示放行（无硬阻断/无 SOFT_BLOCK，明确「可进入人类批准 C-f34-1」）**；四锚齐 + 人类决策①~⑰（含 N6/N7/起搏 42 次/两档续跑）全并入。**当前 = 待人类批准（C-f34-1）→ 即可启 W2 拓扑推进；F27 IS2 不受阻可并行。** **〔2026-10-22 更新：B2 已实现并部署（核 `0.0.0-dev-202610211805`）；真机 T1/T8 通过；T2/T3 旧口径通过、V10.3 未通过（父 fallback 违规，待 R2-4；T2 双叶静默终止/活跃存活、T3 depth2 多级解链，见 `test_reports/f34/f34e/b6_live/REPORT.md` §8/§9 + 本支线 `tasks.md` §十一 / `checklist.md` §六）；**root auto-repacing 真实仍 = 当前不可判定**；C-f34-3 双通道全绿未达成，**f34 未闭合**〕** | [f34 spec](file:///d:/eureka_agent/.trae/specs/f34-subagent-hang-guard/spec.md) |
| **f35-ux-soundscape**（关键行为音效系统 · 追加支线，人类 10-18 立项） | **V4 已批准全冻结 + 代码级接线完成（2026-11-09）**——V1~V4 四版保留；catalog 22 音全指 V4；question_asked 接通；settings v2+212；root_pacing 三段代码路径已验证。12:45 整机意外关机（Kernel-Power 41）/12:52 重启；**当前共享栈由他方恢复（核 4096=20004 + guardian 8988、桥 8770=3084，新路由在线）**；**F34-E guard 仍未运行 → root_pacing 生产者缺位**；5173/23333 FREE；W9 人类全量批准；typecheck:web BLOCKED(resource)；F35 未全局闭合。 | [f35 spec](file:///d:/eureka_agent/.trae/specs/f35-ux-soundscape/spec.md) |
| **S4.5 支线（F16~F22 · 含主控伞）** | **已闭合 · 冷藏收纳（2026-10-13）**——支线三件套+note 31 档移入冻结区 `archive/anchors/branches/**`（原文保真，旧路径留指针桩）；子 task 台账 → [converge-s45-unified/spec.md §九](file:///d:/eureka_agent/.trae/specs/converge-s45-unified/spec.md)；残余 → 本文件七字段④；路由 → ANCHORSHISTORY §三。 | [S4.5 主干 spec](file:///d:/eureka_agent/.trae/specs/converge-s45-unified/spec.md) |
| **f37-homura-s-gun**（Homura-s-gun System · 锚点契约与信号系统 · 活跃主线） | **W1 已闭合 + W2 已闭合（2026-10-30，均 CAUTION-PASS 级；P0=0、P1=0）；W3 已闭合（CAUTION-PASS；P0=0、P1=0）；W4 已闭合（CAUTION-PASS）；W5 机器闭环 + T3 接受（警示放行）；W6/H-13 P0 产品 dev 验证通过（archive 86；待人类观感）；**S5 模块0 四边界接线 = 已接线（机器面，2026-11-04；cherry 未写）**；F37 未最终闭合**——W1：H-00 模块13 拓扑登记（15）、H-01 schema（`asserted_at`/14 字段/L-07/L-04/L-08 豁免）、H-04 scope（14/37）、H-05 legacy 86（62/12/12=86）；W2：P2-1~P2-3 清障 + H-02 `anchor_validate`（L-01~L-08/批量/必终止/legacy 0 violations）+ H-06 提取 L0–L3（L2/L3 永不 SUPPORTED）；**Homura/Geass/GN-004 保留完整工具能力**；H1 四项已裁；W3 建议先并入 P2 小修 | [f37-homura-s-gun spec](file:///d:/eureka_agent/.trae/specs/f37-homura-s-gun/spec.md) |
| **f37-b7-reconcile-overhaul**（B7 对账重构 · 前身/冻结） | **已冻结为 predecessor（2026-10-30）**——W1–W6/W7-02/W7-03 为历史基线；B7 未闭合；其 5 项稳定门不足以证明“锚点说对了”；不再新增 W1–W7 工作；R9 L2-LIVE 继续暂停 | [f37-b7 spec](file:///d:/eureka_agent/.trae/specs/f37-b7-reconcile-overhaul/spec.md) |
| **f37-anchor-discovery**（Homura's Gun 锚点发现落地 · S5 新增支线） | **落地包 [V] 已接受（2026-11-16，带残差）；LAND-GN004 R2 CAUTION-PASS；LAND-G2 done；current-note 已同步；不宣称全包闭合**——WP-04 当前 `15EA17B3` PASS / WP-06 生产接线 / WP-08 P0 20/0/1 / WP-09 pack on；残差见 spec §13 / checklist §11。 | [f37-anchor-discovery spec](file:///d:/eureka_agent/.trae/specs/f37-anchor-discovery/spec.md) |
| **f38-cui-panguan-system**（崔判官系统 · S5 W1 独立支线） | **已立项（2026-11-03）**——规划产物齐备（四件套 + 四锚 00/01/02/03 + 05 双轨 + 06 工程规格 + 04 测试/红队 + scenarios 70 案 + 07 自检 + 08/09 GN-004）；**GN-004 T1/R2/R3 均 HARD=0（CAUTION-PASS，无硬阻断）**；**未闭合；V1（spec 冻结）待人类裁决**；Track A/B 未实现、550k 未授权。 | [f38 spec](file:///d:/eureka_agent/.trae/specs/f38-cui-panguan-system/spec.md) |
| **f38-b-cui-strategy-search**（稀疏策略搜索与产品化 · f38 子支线） | **阶段 1–3 已闭合（阶段 3 = G3 限定闭合，2026-11-27）；阶段 4–7 未开始；迭代轮次 0**。**〔W45 复核 2026-11-27：阶段 3 数字属「旧度量专属」——度量是存在性而非丢失量、画布有 15 空窗断档 + 10.6% s2k3 混入；RPO 忠实度量下三放置差 ≤2.5pp、达 .90 需 ~k=3/窗；q/S4 不可识别（标签恒 1、AUC .5055）；产品 producer 从未被产品栈拉起（`start_dev.py` 零引用）〕**。① 阶段1 E1 四件 + H1 批准推荐包 H；② 阶段2 J 冻结（body sha `4d78a70f…de571`）；③ 阶段3 实验台 + 真实 trace + 首轮消融 + G3：SPLIT_V9 可复现 100%；① 弱认证 n=47（p=.5830/TVD=.0563/95% 上界 .1840）；② 排序 PASS；③ S2k3 PASS（v6.12 同画布 \|Δ\|=0）、S3 `n_limited 28/30`（\|Δ\|=.0449 带内）；④ 6/6；validity CB-4 PASS；dense `NOT_APPLICABLE`；fake 自阶段 4 起仅筛查。**产品级硬结论：稀疏不免费（90% 稠密覆盖需 ~64% 密度、95% ~85%、21% 密度仅 67%）**。**本阶段真实产品修复 4 项**：silent_corruption fail-open（CAS blob 内容哈希）、producer 多窗核算 3 缺陷、模块0 producer arm 接线；**共享面修复 1 项**：模块3 上报账本重复 seq6 隔离。prokaryon 租约见 B9（env 接线已由 r17 W10 闭合；本支线仅用 `EUREKA_LEASE_TTL_MS` 规避）。claim `model-conditional`；**未闭合**：阶段 4–7、S1 `BLOCKED(producer T7)`、S4 条件外。**→ 2026-12-01 终态（依人类手记）**：`F1-v2` **默认开**（Hawkes + Tier-1 剪枝 + 有界 H=3，`p≈2%` 稀疏、固定点不减、fail-closed 回 S0）；**验收尺 = O5**（v2 相对结构表 **+51.4% / +62.0%** @L=1e4/1e5）；真实通道 A PASS、红队 **24/24**；两 bug 已修（`--baseline-prefix` 缺失、桥全局事件未归一化）；终版报告 `execution/E15/FINAL_REPORT_W80.html`。**→ 2026-12-02：架构切 B4（独立进程学习）+ 默认开 F1-v2；通道 A 28/28、红队 24/24、MDLT PASS（p99 合并 1.11× 原生）；GN-004 三项整改完成（陈旧 q 上界/坏快照隔离/文档归位）；终版报告 `E15/FINAL_REPORT_W86.html`。**→ 2026-12-02 收口（`E15/CLOSEOUT_W94.md`，supersedes W90）：UI 回滚已真可用（Cherry 两补丁：人类路径 `allowPartial` + `proxyGate`；真实 Electron 撤销 `applied`、probeB 删/probeA 留）；共享路径 `turn_start` PASS；消费契约无陷阱（修 bench 一处）；S6 结构化 0/2→2/2；`STALE_MAX` 标定；soak 9 块 39.8min：无泄漏/重启/零孤儿 PASS，p99 `UNDECIDABLE(env)`；真实数据 O5 `UNDECIDABLE(n=10, n_writes≤3<d)`。九项：1–4/6/7/8/9 ✅、5 ⚠️（样本不足）。** 残余：真实长程会话不足、干净窗口 p99、共享核/桥 flap、ARM 弱内存序。 | [f38-b spec](file:///d:/eureka_agent/.trae/specs/f38-b-cui-strategy-search/spec.md) |
| **f41-mdlt-acceleration**（MDLT 体系升级 · 开发侧支线） | **执行态：10/12 WP 闭合、任务未闭合**——语义层/作业卡/预制件/结构闸门已落地；WP-2.4 `BLOCKED`(资源门)、FC11 不可判定；GN-004 #2 6 HARD（3 已整改，2 待人：V 留痕 / 密钥轮换）。 | [f41 spec](file:///d:/eureka_agent/.trae/specs/f41-mdlt-acceleration/spec.md) |

> f13 承接原 T17 四场坐签（机判部分）+ T16 残余归零 + f8 遗留复验；spec 三件套 = [.trae/specs/f13-infra-sweep/](file:///d:/eureka_agent/.trae/specs/f13-infra-sweep/spec.md)。人类裁决（2026-09-23）：除 spec 计划内关键裁决（H1~H6）外一路冲到 T8，不额外请示。**T17 人类终验 = f13 的 H2 [V]**。

## 下一断面接续：额外必读文件（除基本锚点外）

> 基本锚点见 [AGENTS.md](file:///d:/eureka_agent/AGENTS.md) §4.3。

**P0（最小闭集）**：⓪ **★ [renderer OOM 排查与插桩](file:///d:/eureka_agent/.trae/documents/20260913_模块0_渲染进程OOM排查与插桩.md)（已于 2026-09-14 01:40 闭合——保留为回退/归因依据；含现象/排除清单/E1-E2 实测/消融/插桩清单）**；① **[F7 支线融合定稿 v3](file:///d:/eureka_agent/.trae/documents/20260906_模块0_F7支线融合定稿v3_watcher极致优化.md)**（F7 设计真相源）；② [F7 故障分析](file:///d:/eureka_agent/.trae/documents/20260906_模块0_IDE面板watcher卡死主进程级联死亡.md)（输入契约，冻结）；③ [S4.5 spec 三件套](file:///d:/eureka_agent/.trae/specs/converge-s45-unified/spec.md)（§四 A 活测指引 + §七 审查记录）；④ [STARTUP.md](file:///d:/eureka_agent/STARTUP.md)（重启 dev/桥接唯一最短路径）；⑤ [IDE 集成设计书 v2](file:///d:/eureka_agent/.trae/documents/20260902_模块0_IDE集成设计书_v2.md)（T13-T15 冻结基线，F7 越界清单对照对象）。

**P1+（机器活测 / 对账专用——动手前必读）**：**★ [10_机器活测与对账手册.md](file:///d:/eureka_agent/.trae/documents/工艺锚点族/10_机器活测与对账手册.md)**（**族实例**（本类独立收纳点 = `.trae/documents/工艺锚点族/`）——〔口径更正登记（F12 T6.1/T6.2，2026-09-22）〕原表述「**永久锚点** · 2026-09-22 冻结」；原根级件 2026-09-22 冻结后由 F12 迁入族收纳点，**根级件本体已按人类 `V4` 批准于 T6.2 删除**；本册即该类**唯一权威与唯一扩写落点**）——含通道与环境事实 / 既有探针资产清单（复用勿重写）/ UI 级机械化手法 / **已知陷阱** / 三方证据通道取法 / 首战案例 + **§B-增补（T9 二次判断迁移 4 条实现内通用手法与陷阱）**；`AGENTS.md` §4.13·§4.14 为其**规则性摘要 + 指针**（新增手法一律追加至该手册）；**总纲指针**：★ [00_核心理论_锚点分析与分类理论.md](file:///d:/eureka_agent/.trae/documents/理论存档_锚点体系/00_核心理论_锚点分析与分类理论.md)（**锚点分析与分类理论总纲** · 研究笔记姿态 · 关键理论存档点）。

**P1+ 补（F12 锚点体系建立 · 2026-09-22）**：★ [rules-8.md](file:///d:/eureka_agent/.trae/rules/rules-8.md)（**实现工艺锚点类规则** · AC 范式下一代规则能力初版 · 含过渡期声明）+ [00_核心理论_锚点分析与分类理论.md](file:///d:/eureka_agent/.trae/documents/理论存档_锚点体系/00_核心理论_锚点分析与分类理论.md)（**锚点分析与分类理论总纲** · 研究笔记姿态 · 关键理论存档点）。

**P1（按需）**：F7 支线支撑档（[立项档](file:///d:/eureka_agent/.trae/documents/20260906_模块0_F7支线立项_watcher第一性原理优化.md) + [增强A](file:///d:/eureka_agent/.trae/documents/20260906_模块0_F7支线增强A_基线与性能框架.md)/[B](file:///d:/eureka_agent/.trae/documents/20260906_模块0_F7支线增强B_承诺契约与鲁棒性.md)/[C](file:///d:/eureka_agent/.trae/documents/20260906_模块0_F7支线增强C_模块化与解耦.md)，四方案 α/β/γ/δ 文档）；T15/T14.5 变更文档（20260903 系列）；`archive/anchors/note/` 历史档案（回溯用）。

## 工程根与资产边界（Task 1 冻结，不重新裁决）

- 工程根：`d:\eureka_agent`；自建资产落点：根级 `public/`、`.trae/specs/`、`modules/`、`.trae/documents/`、根级 `AGENTS.md`/`README.md`/`current-note.md`、根级 `ANCHORSHISTORY.md`（2026-10-13 人类授权——留痕与路由中枢）
- 参考资产：`opencode/`（基线零改动 + S1 定向修复：edit/write 错误映射透传 `CorrectedError.feedback`，2026-08-08 人类裁决）、`cherry-studio-v1.9/`（S1 定向改造 + claudecode 彻底铲除 + S2 经 U0 桥接收敛）、`vscode/`
- 施工依据：`工程预思考/`（第一轮 + 第二轮）

## 历史归档指针（原位保留，一行一跳）

> **2026-11-04 旧七字段 / 历史状态块索引 / 状态传递口径** → 已抽离至 [note/30](file:///d:/eureka_agent/.trae/documents/archive/anchors/note/30_current-note_20261104_旧七字段与状态块索引.md)（原文保真；现行状态只以上方 2026-11-07 块为准）。

> **2026-09-24 人类指令增强（两批，已落锚点）**：① **两条机测纪律**——`I7 器械自检（观测动作发生性断言）` + `I8 红先证全案强制`，落 f13 spec §四 / §6.2 每案必备七要素 / checklist §六 + 根级 `AGENTS.md` **§4.13（v21）**；② **新增 `T7.5/B7.5`「设计性决策逐个裁决批」（spec §七 + §11.4 **H7** + tasks T7.5 + note/00 §六 决策点台账）**——把「已查出但属设计决策」的项（D-3b/F6-γ、D-B6-D、D-B6-G、D-B4-A、D-4、D-B5-2、OB-9、OB-16、f8①④、D-B6-C bash 开始帧、craft C-1·C-2）**从 H2 批量呈报中剥离**，**B7 收口后逐个呈递、逐个裁决（人话五段，不打包），决策完再进 T8**。**原「呈报清单 + craft H4 全部并入 T8/H2 批量呈报」的安排已由 H7 取代。** 留痕 = `.trae/documents/20260924_模块0_f13纪律增强与设计决策批.md`；改前快照 = `.trae/documents/archive/assets/{entry,spec}/20260924_f13纪律增强_改前快照/`。

## 历史留痕与路由（2026-10-13 迁移至 ANCHORSHISTORY）

> 归档路由表（note 00~25 / spec 01~15 / 技能治理证据路由 / 快照索引）原文 + 本批新增 spec 收敛归档 08~15 登记 → [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md) §三。

## 七字段（历史 · 2026-10-13 口径，原文已归档）

> 旧七字段（2026-10-13 S4.5 收口口径 + 2026-10-23/28/29 增量）原文已逐字保真迁入 [note/27](file:///d:/eureka_agent/.trae/documents/archive/anchors/note/27_current-note_20261104_旧七字段.md)。**现行七字段 = 本文件首屏 §七字段**；本段仅作历史回溯，不得据以接续。

## GN-004 审查记录（索引）

> 历史审查记录全文（S1~S3b + 锚点对齐 ×2）→ 归档 06；S4.5 / F7 / 净化批审查索引与原文 → [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md) §四-2；S4.5 权威落点 = [spec §七](file:///d:/eureka_agent/.trae/specs/converge-s45-unified/spec.md)（本批收口 T3 = 合并交付前审查：**警示放行（无 `[SOFT_BLOCK]`）**，task_id = `ses_eca74f9b0ffeZQyp6AwtbQIWsS`——见收口登记档 §8）。

## 历史断面带（已归档）

> 2026-09-03 ~ 09-06 共 7 个断面带原文 → [archive/anchors/note/08_历史断面带_20260903-0906.md](file:///d:/eureka_agent/.trae/documents/archive/anchors/note/08_历史断面带_20260903-0906.md)（原文保真）；路由 → ANCHORSHISTORY §三。**不得据历史断面带接续**——现行状态一律以本文件七字段为准。

## 闭合登记索引（F20 / F21 / F22 / S4.5）

> 全文（F20 支线闭合登记 + F20RT 运行态修复批追加 + G1 边界总账 + F21 R17 lane B1 登记 + F21 支线闭合登记 + S4.5 闭合登记 2026-10-13）→ [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md) §四-3（2026-10-13 迁移，原文保真）。

> **2026-10-25 ~ 2026-11-05 append-only 历史** → 已抽离至 [note/31](file:///d:/eureka_agent/.trae/documents/archive/anchors/note/31_current-note_20261105_append-only历史.md)（原文保真；接续不读）。


### 2026-12-01 增补 · f42「包安装后点 TUI → 零依赖现代终端弹窗」实现+机器验证（program-level，待人类活测）

> 主线程 G2；元纪律 Zero/lelouch 逐节点召回。变更档 `.trae/documents/20261201_模块0_f42TUI现代终端窗口.md`；四锚 `.trae/specs/f42-tui-terminal-window/`。

- **检查结论**：原系统**不满足**「打包安装后点 TUI 弹现代命令行模拟器」——① 按钮 dev-only（安装版无入口）；② `eureka-tui.exe` 未随包、launcher 用 `getProjectRoot()` 安装目录必回退硬编码 `D:\eureka_agent`；③ 旧实现 spawn console 子进程 → 弹旧 conhost（无 WT 时永远 conhost），非现代终端、非零依赖。
- **方案（人类裁决「独立弹窗」）**：最小化独立 BrowserWindow（`tuiTerminal.html`，只装 xterm.js，不载整个应用）+ node-pty(ConPTY/forkpty) 起 eureka-tui，窗口内 xterm 渲染；懒创建/关闭销毁杀 PTY；PTY 输出 12ms 合批；**不改 module16 渲染逻辑**（TUI 本体不掉速）。跨平台：node-pty 三平台 + xterm 跨平台 + eureka-tui 各平台 cargo build。非 Electron 原生终端方案已评估否决（重/易碎/破零依赖）。
- **改动（cherry 写面，逐文件）**：`EurekaTuiLauncher.ts`（重构 spawn=开窗+PTY）、`preload/index.ts`(+input/resize/onData/onExit)、`LaunchTuiButton.tsx`（去 dev-only；packaged 恒显）、`electron.vite.config.ts`（+tuiTerminal 入口 + addon-fit alias）、新增 `src/renderer/tuiTerminal.html`+`src/renderer/src/tuiTerminal/**`、`electron-builder.yml`（extraResources resources/eureka-tui）、`scripts/before-pack.js`（暂存 eureka-tui 二进制 + node-pty 原生件 fail-loud 守卫）。
- **机器可判 PASS**：① 机制红先证——无控制台管道 → 精确复现 `enable_raw_mode 句柄无效(os error 6)`(29ms)；node-pty(ConPTY) → raw-mode 成功、7328B ANSI(备用屏+真彩色+中文「会话」)⇒ 真渲染。② `electron-vite build`(offset21) rc=0，产物含 `tuiTerminal.html`+`xterm-*.js/css`；main↔preload 7 通道字面量一致性 GREEN+RED。③ node-pty win32 原生件已补齐（根因：本机安装期 prebuild-install 未拉、包 files 仅随 linux prebuild；独立复验 `require`+`spawn echo` 收 GOT_OK）；before-pack 守卫红先证 PASS。证据 `test_reports/f42-tui-terminal-window/{live_pty_probe,run-20261201-native}/`。
- **未闭合/残余（不宣称技术全绿）**：R3 真实**安装版人类活测**（打包→安装→点 TUI，机器不可替代）；R1 mac/linux 原生件与 eureka-tui 须**目标 OS** 各自 build/prebuild-install；R5 node-pty 为 N-API，Electron 内加载为预期但未在 Electron 进程内单独取 electron-ABI 证据；conpty/ 两件 provenance=同版本完整 build 副本。
- **task_id**：group lead `ses_dcf9bace3ffe5P4Y0LshGaj1gQ`；叶 M `ses_dcf8ad017ffem70dKJH4jMALfL` / R `ses_dcf8a7dcbfferKiF1r9NiZhGA0` / P `ses_dcf8a7d56ffeomygxES6fn6Z2y` / 验证 `ses_dcf83687affeqplsvXt8aQSkjz`；PTY 取证 `ses_dcf633038ffe5bWovhYnTrJ1zl`；原生件收口 `ses_dcf414371ffe30Vpea82y1wzDW`。

### 2026-12-01 增补 · 共享核 idle-flap 语义修复落地（本支线 program-level，独立验证 PASS · 人类签收待）

> 主线程 G2；元纪律 Zero/lelouch 逐节点召回。变更档 `.trae/documents/20261201_模块0_核看护idle-flap语义修复.md`；协同锚点 `test_reports/perf_resp_20261130/COORD_restart.md` 第2轮段。

- **根因（已确证，双因缺一不可）**：① guardian `ProkaryonBackendStrategy.write_plane_ok` 把 `event_append_lag_ms`（= now-last_append 的**空闲时长**，gateway.py:281，非写积压）当写滞后，>30s 即 half_dead→respawn；② 加 depth-gate 后活体仍 flap，根因为 `queue_depth` 被「读取 counters 的请求自身」`counters.enter()` 顶到恒≥1，致 depth-gate 恒成立。实测 events 已 3080+ 次 `event_append_lag_ms_exceeded`→respawn→偶发 `spawn_gate_denied`(avail<6144)→lease_pid_dead 短暂 down。
- **修复（双修，缺一不可）**：guardian 仅当 lag>30s **且** queue_depth>0（真实写在途积压）判 half_dead；空闲不判、depth 缺失保守判、truth_db/ready 检查保留。gateway 把 enter/exit 从 `_serve` 收窄到 `_op_append`/`_op_terminal`（queue_depth=事件写在途，读不自计）。**未改** `DEFAULT_WRITE_LAG_MS_MAX`(30000) / opencode 后端 / provider / public / .eureka。
- **验证**：红先证 RED→GREEN（gateway idle HTTP queue_depth 1→0；guardian idle 用例 FAIL→PASS）；三段回归 gateway 19 / healthz 2 / guardian 70；活体（部署 guardian 42844 / 核 20916；独立验证叶自行观测）idle lag 246851→454019ms 单调增长、depth=0、60s 无 half_dead/respawn、核 pid 稳定 → **PASS**。
- **残余（不宣称技术全绿）**：① fail-fast 写故障（DB 可访问但 append 快速失败、depth→0、lag 增长）不被 lag 判据检出（覆盖收缩，另案）；② 活体卡死注入未做（检出=单元组合逻辑）；③ `event/README.md`+`_freeze` 旧语义待同步；④ 人类活体终验/签收未发生。
- **回滚**：还原 gateway `_serve` enter/exit + guardian `write_plane_ok` + `u0_kernel_standalone --restart`。
- **task_id 台账**：修复 `ses_dcea0e6d2ffeRb01YS3owB1grt`(iter1) / `ses_dce89b6dbffe702bUb4KtRNUbF`(iter2)；部署 `ses_dce993586ffeHFN8S5xmxoLIMU`；独立验证 `ses_dce98f12dffeB6xgQtVmxXDJA8`。

### 2026-12-02 增补 · 响应延迟极致调优（核/桥/UI/TUI；本支线 program-level，独立验证 PASS · 人类活测待）

> 主线程 G2；元纪律 Zero/lelouch 逐节点召回。承接人类 2026-12-01 指令「测现有响应速度 → 波普尔之剑 + 充分插桩 → 核/桥/UI 极致调优逼近 API」。变更档 `.trae/documents/20261201_*`（6 份）+ `20261202_模块8_GUI思考首现延迟修复.md`；证据 `test_reports/perf_resp_20261130/`（GROUP_NOTE / COORD / 各 wave）。

- **根因（基线实测 n=10）**：① 核 `delta_sink` 默认 OFF → 首可见=整段生成（长答 8.18s 空白后 dump），是"响应极慢"主因；② GUI `ThinkingBlock.tsx:57` / `AgentSessionMessages.tsx:846` 对流式 reasoning 误施 200 字符近空门 → 思考 <200 字符不渲染（≈3s 后才现/短思考永不现）。链路本身非主因（模型占 85–90%）。
- **修复（逐项独立验证 PASS）**：① 核端到端流式（`kernel_guardian.prepare_env` 注入 `EUREKA_DELTA_SINK=1`；修复 `_spawn_and_bind` spawn 死代码）；② delta flush 120→20ms（核交付 p50 152→42、桥 207→76）；③ 每轮 47k token system 装配缓存（42.5→5ms，rules/skills 仍全加载）；④ subagent 发现 0.5→0.15s；⑤ TUI 发送异步化（UI 线程阻塞 1007ms→0.16ms，重建 exe）；⑥ reasoning 帧映射修复（原被 TYPE_MAPPERS 丢弃）；⑦ GUI 发送路径缓存（人类 2026-12-01 授权；≈126ms 非瓶颈）；⑧ 渲染近空门修复（流式思考即时渲染，HMR 生效）。
- **结果**：首可见 核思考 ~0.84s / GUI 思考首现 cold p50 ~0.9–1.9s、warm ~1.55s（改前 ~3.6s 或==答案）；思考增量渲染 PASS；答案正文首字 ~1.4–2.8s = 模型 reasoning 约束（直链 API 同，属模型非链路）。核/桥链路额外开销仅 ~40–80ms。
- **附带**：清 211 孤儿 shard_worker（父进程已死，~506MB，kill=0 fail，活核 20916 / 桥 / 端口无损）。
- **未闭合（不宣称技术全绿）**：① warm 连续 ≥10 轮 BLOCKED（共享核/桥 `fetch failed` 周期波 + 终态偶发丢失，环境非本改；有效轮可达 10）；② `step.ended` 新核不落 event/SSE（pre-existing）；③ 桥 coalesce 20→10 未在共享部署（~10ms，待桥重启）；④ 工具/委派往返=模型主导（2×TTFT）无链路热点；⑤ idle-flap fail-fast 写故障盲区（另案）；⑥ GUI 停止按钮 / TUI 交互 Esc 机器 UNDECIDABLE/BLOCKED（无 aria/TTY）；⑦ **人类活测签收未发生**。
- **环境**：offset-0 GUI 恢复（vite 5173 / cdp 9333 / api **23334**；23333 被人类真实 Cherry Studio 占用未动）；核 23336(20916) / 桥 8770。
- **回滚**：各变更档内列；核心 = 删 guardian prepare_env 的 `EUREKA_DELTA_SINK`/flush → 重启核 + 还原 renderer `_snapshot/*.bak` → reload。
- **task_id 台账（主控）**：测量 `ses_dcf9b77edffePGoeEEi371BO1a`；核桥 P0 `ses_dcf7aa235ffeVt7c8TmGNuPuE6`；工具/委派+P1a `ses_dcf3fd605ffedsIwc3x22qLg3E`；GUI+TUI `ses_dceee6589ffeMOCEzUOsUqP3fZ`；idle-flap `ses_dcea72507ffeU2Yf4BDC2YbxHL`；GUI 冷温 `ses_dce72fe59ffeMqdUI0yq8W5T0e`；渲染路径 `ses_dcd60fdf9ffeP0N9rWYVE0rzhR`。
