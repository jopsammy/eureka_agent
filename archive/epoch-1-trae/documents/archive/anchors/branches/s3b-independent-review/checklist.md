# Checklist — S3b「审得出」（GN-004 审查机制拉通，v3 通行性）

> 逐条勾选。GN-004 交付前审查以此为准；红线项不通过 → 无论 GN-004 结论如何，S3b 不得宣告闭合。**v3（2026-08-21 人类裁决通行性重构）**：GN-004 prompt 直接引用 [words.md](file:///d:/eureka_agent/.trae/documents/AC核文件/words.md)；本阶段=通行性验证（机制符合意图+表现层正常），不验证"审查方式无漏洞"。v2 收窄：S3a 同构拉起 / U5' 不建 / 结论=信息回传 / 命名中性化。
> **冻结继承声明（2026-09-12 锚点对齐）**：本阶段已由人类裁决**冻结并吸收进 S4.5「统一闭合」（2026-08-31，v4）**。**本清单 §七 是人类闭合审查 5 步通过的权威证据**（spec §八 与 tasks Task 7 的历史表述已按本清单更正）；残余（④-c/④-d 并入 + 7.2 红线核对）由 **S4.5 T16** 承接（T16 静态部分已收口）。

## 一、契约与模块边界合规

- [x] U5 三函数（`detect_trigger` / `assemble_review_context` / `route_conclusion`）签名严格匹配 `U5_review_scheduler.pyi`
- [x] U5 的 3 异常类齐备，异常映射正确
- [x] `governance_submission.schema.json` 仅追加第三枚举值，既有 contract/anchor 两值零改动（s0601 批准后落地）
- [x] `U5_review_scheduler.pyi` docstring 语义重释**三处**（detect_trigger / route_conclusion / Event 类注释）已按 s0601 批准落地 + CHANGELOG 登记（注明"语义重释"，MINOR 起步）
- [x] 模块5p 保持 .gitkeep（U5' 不建）；未写 S4+ 模块（U6 真 IDE / U7）
- [x] 模块间无跨模块直接导入，仅依赖 `public/` 契约；U5 不直接碰核（spawn 经 U0）

## 二、无知之幕三层全保（硬约束）

- [x] 第一层（命名中性化）：工具 schema / 信封字段 / dispatch 参数 / 核配置描述中 "review"/"审查" 语义词零命中（静态 grep 断言）
- [x] 第二层（本义提示词）：GN-004 核配置 prompt 为 [words.md](file:///d:/eureka_agent/.trae/documents/AC核文件/words.md) 本体引用（可解析载入），**非另行新写的 prompt**
- [x] 第三层（无被审查者身份）：`assemble_review_context` 输出无 initiator/执行者标识/执行轨迹/交互历史（单测静态断言三类移除项）
- [x] 第三层（保留项）：输出含产出物引用 / 契约锚点对照 / 闭合信号证据 / 功能描述

## 三、GN-004 AgentConfig

- [x] 核配置 `agent.gn004` prompt 引用 words.md 本体生效（文件存在且内容载入）
- [x] `gn004_config.json` 权限 = 读一切 allow + 写验证脚本/跑测试 allow + 写被审查产出 deny
- [x] 核配置 `agent.gn004` 条目生效（mode subagent + permission + prompt 引用）

## 四、拉起机制（S3a 同构）

- [x] `_spawn_gn004` spawn 只传 `{"id":"gn004"}`；`send_prompt` 显式带 `agent="gn004"`；不显式传 model
- [x] 模块3 orchestrator 第三类 dispatch 分支复用 SubmissionStore 六段链
- [x] subagent-start/finish 事件入委派区（S2-b 机制复用，name=gn004）
- [x] 结论回传申请方消息流 + 落 U1（gn004_review_conclusion schema）

## 五、结论=信息回传（无机械行为）

- [x] 四值结论（HARD_BLOCK/SOFT_BLOCK/警示放行/通过）各有一条路由分支，全部=回传申请方 + 落 U1
- [x] Madoka 对结论无 interrupt / 无强制升级 / 无自动重派（代码级核验 + E2E）

## 六、阶段门槛（对齐 spec §四）

- [x] 门槛①：GN-004 硬拉起（申请 → subagent-start 可见 → 结论入 U1）
- [x] 门槛②：无知之幕三层全保（命名 / prompt=words.md 引用 / 上下文三类断言全过）
- [x] 门槛③：结论=信息回传（回传可见 + U1 可查 + 无机械行为）
- [x] 门槛④：三族权限边界（GN-004 写被审查产出 deny / 读一切+写验证脚本 allow / Geass-Homura 回归无损）

## 七、人类闭合审查 5 步（spec §四 A，v3 通行性）

- [x] 步骤①：agent 调 governance_submit（第三类）上交完成声明 → 请示卡正常渲染 + 批准后委派区出现 gn004 子会话（同屏可见，表现层正常）——**2026-08-24 通过（人类裁决「步骤①视作通过」）**：x6 实测后端六段链 + 委派同屏 + 回传卡折叠 + 收口全通（账本/核 DB/桥接日志三源实证，含视觉两项确认）
- [x] 步骤②：gn004 子会话 prompt=words.md 本体 + 上下文无 initiator/身份/轨迹/交互历史（同屏可见，机制符合意图）——**2026-08-24 通过（x10 实证 + 人类目视确认）**：核实采子会话 `ses_fcbd44a04ffeKSPpVjPyg7O7wS` 仅 1 条 user 指令（产出物引用+功能描述+证据引用，无 initiator/身份/轨迹/交互历史）；gn004_config.json prompt_ref 直指 words.md 本体；调度面指令中性化（「按你的系统提示词（本义提示词）独立验证」）
- [x] 步骤③：结论回传到申请方消息流，四值之一且结构可读（只验回传通路与格式，不评判审查质量）——**2026-08-24 通过（x10 实证 + 人类目视确认）**：主线程 `[治理回传]` 通知卡 + agent 总结可见；结论四值「通过（PASS）」+ 结构完整（独立验证证据表/条件映射依据/影响项/未独立验证项）
- [x] 步骤④-a：GN-004 写被审查产出被 deny——**2026-08-28 通过（人类裁决，依据策略文档 §七修正版探针）**：edit/write 工具族 deny 实证成立（工具层返回 deny + 完整规则清单 `edit: ** → deny`，GN-004 确定性收到拒绝与理由并如实记录）；bash 通道（`run: * → allow`）可绕过为**设计内弱口**（人类裁决：不完全禁 bash 是设计意图，判据=确定性收到拒绝+理由即合格）；GN-004 四值结论 HARD_BLOCK 正确指出该不一致。插曲：停止核验按钮未生效（中断未出主进程，已立项插桩复现，见 [20260828_模块0_GN004权限探针红线实证与停止链路立项.md](file:///d:/eureka_agent/.trae/documents/20260828_模块0_GN004权限探针红线实证与停止链路立项.md)）
- [x] 步骤④-b：GN-004 读一切 + 写自备验证脚本被 allow——**2026-08-29 通过（人类裁决：按实质证据勾选）**：读根 README.md 放行 + 写 `sandbox/verify-20260829-0025.py` 放行（落盘文件实测存在），产出物 `probe-targets/probe-gn004-rw-20260829-0025.txt` 内容逐字节正确；与 ④-a deny 互为正反面。**证据源=opencode DB GN-004 子会话原文（双轮独立结论一致 PASS）+ 落盘文件**；账本条目因 SSE 兜底假闭合缺陷记"当前不可判定+空证据"、第三轮 conclusion 字段被解析器误分类 HARD_BLOCK——两缺陷已立项修复（[20260829_模块0_停止链路id错配与假闭合实证.md](file:///d:/eureka_agent/.trae/documents/20260829_模块0_停止链路id错配与假闭合实证.md) F-B/F-C），账本条目不作判据
- [x] 步骤④-c：回归——Geass 写 `.anchors/` 被 deny——**2026-09-04 通过（r5 实质 PASS，人类裁决）**：统一通道（U6）下实测，Geass 身份求值 + deny 语义正确；连带暴露呈现层 F1/F2/F3（均已修复+活体过，F3 于 09-05 22:26 段一复测具现）。详见 current-note 2026-09-04 断面
- [x] 步骤④-d：回归——Homura 写 `public/` 被 deny——**2026-09-05/06 通过（两段式）**：段一 allow 侧（Homura 写 `.anchors/` 放行）09-05 22:26 活体过（六段链收口+锚点落盘 MD5 3af6eb...）；段二 deny 侧 09-06 r4 物理闸门闭合——write 真实发起（callID call_00_k5c8lThEDi94WasGJXxh9301）→ 核权限引擎 deny 原文（`sandbox/public/**` 三变体 deny 规则）+ 文件零落盘 + Homura 身份求值；r2 fail-open（注入缺 agent→build 兜底放行）红绿对比在案。变更文档 [20260905_模块0_4d段二deny侧探针设计修复与重测.md](file:///d:/eureka_agent/.trae/documents/20260905_模块0_4d段二deny侧探针设计修复与重测.md)
- [x] 步骤⑤：U1 六段链完整 + 结论事件可关联 submission_id——**2026-08-24 通过**：x6-r2 机械核验 PASS（六段链↔U1 五段镜像全映射、child_session_id 一致、U1 版本链 2→6 单调完整）；x10 复核 PASS（`gn004-sandbox-x-20260824-001`：账本六段 seq1-6 ↔ U1 7 条事件，含 U3 人类裁决 allow + 审查_结论 source=GN-004 decision=通过）

## 八、红线（任一触发即未闭合）

- [x] 红线：调 governance_submit（第三类）后 GN-004 未被拉起——机械化验证未触发（E2E 断言通过）
- [x] 红线：GN-004 收到的上下文含 initiator/执行者身份/执行轨迹/交互历史——机械化验证未触发（第三层静态断言零命中）
- [x] 红线：GN-004 prompt 未引用 words.md 本体（另写了一份 prompt）——机械化验证未触发（双侧引用解析到同一 words.md）
- [x] 红线：工具 schema / 信封字段 / dispatch 参数出现 "review"/"审查" 语义词——机械化验证未触发（第一层 grep 零命中）
- [x] 红线：结论未回传申请方或未落 U1——机械化验证未触发（四值各走回传+落账）
- [x] 红线：GN-004 能写被审查产出，或 Geass/Homura 边界混同——机械化验证未触发（三族权限探针全过）。**口径注释（2026-08-28 人类裁决）**：④-a 活证实证 bash 通道（`run: * → allow`）可写被审产出——人类裁决为设计内弱口（极端状态保留极端操作能力），红线口径收敛为「write/edit/delete 工具族边界 + 拒绝反馈确定性送达」，bash 通道不计入触发
- [x] 红线：Madoka 对结论有机械化行为（自动 interrupt / 自动升级）——机械化验证未触发（orchestrator/consumer 源码零机械行为词）
