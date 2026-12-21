# S3a「拦得住」（权力治理）——检查清单

> **【历史快照注记（2026-08-16）】**：本清单的未勾选 8 Case 依赖 ask、允许一次与 `_APPROVED_WRITES`，已被新语义废止；**不得勾选旧 Case 来宣告 S3a 闭合**。当前人类闭合判定已由 `.trae/specs/converge-s3a-runtime/checklist.md` 取代：**该规格已于 2026-08-21 正式闭合（Case 1-8 全部通过 + GN-004 T3 CAUTION-PASS + 人类批准）**。本文件保留为历史验收记录。
>
> **口径更正登记 + 复选框口径注（2026-09-13 锚点净化批 D）**：
> ① **口径更正**——上句**原表述**为「（修订后 8 Case，Case 1/2 已通过、Case 3 未闭合）」，系 **2026-08-16 时点**的快照，**已被 2026-08-21 的正式闭合取代**（原文见 [改前快照](file:///d:/eureka_agent/.trae/documents/archive/assets/spec/20260913_改前快照/s3a-power-control__checklist.md)），此处更正、**未静默贴齐**。
> ② **复选框口径**——本文件 §四 的 **8 个 Case 复选框**与 **8 条红线复选框**保持 `- [ ]`：前者为**已废止的历史 Case**（见上），后者为**阻断条件**（未勾 = 未触发 = 正常）；**两者均不构成「未完成」**。器械（`purify_scan.py`）扫本文件报「自称未闭合 17」，系按复选框计数的机械读数。
> ③ Task 10 「主体闭合 / 尾项未闭合」分层态与 8 Case 废止口径的完整裁定 → `tasks.md` §台账「口径更正登记（2026-09-13，T10 批 4b）」。

> 对号入座 [spec.md](file:///d:/eureka_agent/.trae/specs/s3a-power-control/spec.md) §三/§四 与 [tasks.md](file:///d:/eureka_agent/.trae/specs/s3a-power-control/tasks.md)。勾选规则：工程判据由 GN-004 / 主线程验证（机械化）；人类闭合审查 8 Case 必须由人类亲手执行后勾选（不因测试报告通过而跳过）——人类手动审查点只此一个。

## 一、GN-004 闸门（spec 交付前）

- [x] GN-004 T1 审查：S3a spec 三件套经 GN-004 独立审查——**CAUTION-PASS（2026-08-13）**，发现 F-1~F-9 已在 spec v2 全部修正（审查记录回填 spec §七）
- [x] GN-004 T1 复审（二次审查）：完整独立复审确认 F-1~F-9 全部闭环——**CAUTION-PASS，可交付人类批准（2026-08-13）**；新发现 3 观察项 G-1/G-2/G-3（非阻断，编码前置约束见下）
- [x] GN-004 T1 v4 复审（三次审查）：独立复审 v4 增补——**CAUTION-PASS，可交付人类批准（2026-08-13）**；核心判定 Homura 回溯改模块2 不构成阻断级越界（三重正当化）；新发现 3 观察项 H-1/H-2/H-3 已修正/落实（H-1 已改 s0601 表述、H-2 已改 3 字段、H-3 已增设 Task 6.2 回溯确认）
- [x] GN-004 T1 四次审查：确认 H 系列闭环 + 三件套整体一致——**CAUTION-PASS，可交付人类批准（2026-08-13）**；新发现 4 观察项 I-1/I-2/I-3/I-4 已修正（I-1 tasks 改 3 字段、I-2 note 追加澄清标注、I-3 spec 列对齐、I-4 spec 元数据同步）
- [x] GN-004 T1 五次审查（v5 增补）：v5 增补独立复审——**CAUTION-PASS，可交付人类批准（2026-08-13）**；无 SOFT_BLOCK；新发现 5 观察项 O-1~O-5（O-2 §〇 红线补 bash 已修正、O-5 Geass 降级触发前提已澄清、O-1/O-3/O-4 已登记编码前置约束）
- [x] 人类批准：spec 经人类批准（2026-08-14 人类指令「启动S3a」= 批准）后才可开始编码

### 编码前置约束（GN-004 复审观察项 G-1/G-2/G-3 + H-1/H-2/H-3 + O-1/O-3/O-4，非阻断，对应 Task 编码前落实）

- [x] G-1：Task 1 编码前于变更文档明确 DecisionRule 适配器 `decide` 校验范围——只做路径级契约文件保护，contract_ref 语义校验走 `validate_compliance` 独立路径（已落实于 `20260813_S3a_U4契约层.md`「编码前置约束澄清」章节）
- [x] G-2：Task 5 编码前明确主链路判定字段——**2026-08-14 人类裁决定案（S3A-V-E4-01）：E4 采用复合判定「agent∈主链路 ∨ public/** 写声明 allow」升级 ask（Geass 写契约须人类意图批准）；测试前提固化「subagent agent 名 ≠ 主链路 agent 名」，Geass 直写断言 expect ask**
- [x] G-3：执行阶段在 note 登记 Task 5（E4）/ Task 7（U0 契约）/ Task 8（锚点格式）三个 [V] 请示追踪标识（rules-0 §四-6 请示闭环追踪）——已登记：Task 5（E4）→ S3A-V-E4-01、Task 7（U0 契约）→ S3A-V-U0-01、Task 8（锚点格式）→ S3A-V-ANCHOR-01（见 current-note §S3a [V] 请示追踪）
- [x] H-1：spec §八 Homura 深化（模块2 非 public/）与锚点格式（public/schema）的正当化路径已区分——Homura 走人类授权+GN-004+rules-6 留痕，锚点走 s0601
- [x] H-2：锚点"雏形"描述已改 3 字段（handover_sections = process/handover_status/final_result），非 checkpoint 条目 4 字段
- [x] H-3：Task 6 编码前执行 6.2 回溯确认（登记模块2 Homura 回溯授权链）——已在 tasks.md 增设 6.2 子步骤，Task 6 已按 6.2 执行（回溯授权链登记于 `20260813_S3a_治理agent深化构筑.md` §6.2）
- [x] O-1（GN-004 五次审查）：Task 1/5 编码前于变更文档明确门槛①"ec7_action_gate"命名与 rules-0 §四-7.2 ec7_action_gate（EC-7 请示弹卡，source=人类裁决）的关系——S3a 门槛①实为"规则引擎 deny 落 U1（source=规则引擎）"，EC-7 请示为门槛②；避免 S3b/S4 消费时跨阶段歧义（Task 1 已落实于 `20260813_S3a_U4契约层.md`；Task 5 编码前补记）
- [x] O-3（GN-004 五次审查）：Task 6 编码前明确门槛⑦"提示词深度"的机械化断言测什么（治理语义标记/关键词存在）+ 人类 Case 7 判什么（语义深度）——机械化断言不得退化为关键词匹配形式主义（**已落实**：机械化断言 = 语义字段结构存在（主断言，如"写 public 契约前必须…"约束句/结构段落）+ 治理语义关键词辅助（次级断言），见 `test_geass_agent_config.py::TestGovernancePromptSemantics` + `test_s3a_e2e_gates.py::TestGate7PromptDepth`；语义深度终审由人类 Case 7 负责）
- [x] O-4（GN-004 五次审查）：Task 9 编码前统一八门槛命名口径——tasks Task 9.2 的"bash 拦截/E4/写权独占"与 spec §四 B 门槛表的"ec7_action_gate 拦截落 U1/契约不可变/写契约唯一"语义覆盖等价但命名需统一（bash 拦是门槛①的 Case 4 覆盖点，非独立门槛）——**已落实**：统一八门槛命名 = ① ec7_action_gate 拦截落 U1（bash run 拦为 Case 4 覆盖点，非独立门槛）② EC-7 闭环 U1 追踪 ③ A5 两种分类反馈 ④ Geass 写契约唯一 ⑤ 契约不可变 ⑥ Madoka 编译注入 ⑦ 治理提示词深度 ⑧ 锚点格式完善——E2E 报告（`test_s3a_e2e_gates.py` docstring + 变更文档 §2.3）与机械化闭合判据脚本（`tests/s3a_task_closure_summary.py`）全程使用该统一命名

## 二、Task 闭合判据

- [x] Task 1（U4 契约层）：`u4_contract_validator.py` 实现 freeze_contract / validate_compliance；**DecisionRule 适配器经 register_decision_rule 注册**（不直接调 U3 register_validator）；`test_u4.py` 全绿 + `test_u3.py` 回归无损；冻结版本递增落 U1（permission_裁决 + source=系统自动）；违规清单（C3/B4/B5）产出 violations（38 passed + 21 回归，2026-08-14 复核）
- [x] Task 2（U3 A3 全生效 + bash 拦截 + Madoka 编译注入）：evaluate('eureka','write','public/**') deny（主链路经 E4 升级 ask）；bash run 命令引用受保护路径被拦；ask 求值路径可触发（E4 升级或用户 ask 声明）；实施以 a3_declaration.py 六条为准；**声明 DSL 变更 → 重新编译 → 核 ruleset 自动更新（无手动编辑 opencode.json）**；TS a3Boundary 同步零诊断（模块3 全套 102 passed，2026-08-14 复核）
- [x] Task 3（U3 C2 EC-7 请示闸门）：ask 触发（E4 主链路升级默认源 + 声明 ask 扩展位）→ 挂起 → 2-4 选项请示卡 → 人类裁决 → reply → U1 完整闭环事件链（请示→裁决→确认→闭合）（模块3 143 + 模块0 75 passed；渲染层点击交互闭环待 Task 9 运行时验证，已登记）
- [x] Task 4（U3 A5 拒绝理由分类）：至少两种拒绝类别反馈语义可区分（机械约束 vs 治理性拒绝）；独占裁决（Homura/Geass）在分类表有归属；理由落 U1 rationale；新增拒绝源仅登记分类不改匹配代码（模块3 161 passed，2026-08-14 复核）
- [x] Task 5（U3 D3 结论路由 + E4）：D3 路由表（HARD_BLOCK 断 loop/SOFT_BLOCK 送人/通过放行）可独立调用 + 四值口径注释（"警示放行"S3b 归属，机械化拒收）；E4——**复合判定（人类裁决）**：主链路/Geass public/** 写入（声明 allow）仍触发 EC-7 请示（→ask）、subagent 直写直接 deny 不弹卡（[V] 经 GN-004 + 人类批准，模块3 178 passed）
- [x] Task 6（治理 agent 深化构筑 Geass+Homura）：非 Geass 写 public/ 被 deny（规则引擎自动）；Geass 写契约经 EC-7 批准后成功（_APPROVED_WRITES + _dispatch_geass_after_approval）；主线程可见 kind='authority' 委派 block；**Geass/Homura 提示词含治理意图语义（O-3 语义字段结构断言 + 关键词辅助，非连通性雏形）；homura_config.json 与运行时一致（model/tools 对齐）**（模块3 198 + 模块0 90+14，2026-08-14 复核；回溯授权链登记于变更文档 6.2）
- [x] Task 7（U0 契约扩展）：[V] s0601 批准（GN-004 CAUTION-PASS + 人类批准 2026-08-14）后契约扩展落地；interrupt/message 经桥接可用（模拟核 E2E）；getSubagentSession 走桥接（RAW_KERNEL 零残留）；U0 回归无损（84 passed + 14 subtests）
- [x] Task 8（锚点格式完善）：[V] s0601 批准后锚点 schema 深化落地——16 必填字段（三段交接 + 七字段 + 软回滚可追溯 + 契约版本 + 闭合判据实体 + 证据链 + 依赖标注）；B5 按新 schema 校验（u4 + u2_closure 两处适配）；**S2 雏形锚点迁移 v2（人类裁决）通过校验**（模块2 145 + 模块4 38 + 模块0 84）
- [x] Task 9（阶段集成验证 + 端到端验证）：八门槛（① ec7_action_gate 拦截落 U1 / ② EC-7 闭环 U1 追踪 / ③ A5 两种分类反馈 / ④ Geass 写契约唯一 / ⑤ 契约不可变 / ⑥ Madoka 编译注入 / ⑦ 治理提示词深度 / ⑧ 锚点格式完善）全过（test_s3a_e2e_gates.py 34 passed）+ 五层链路端到端验证（声明 DSL → Madoka 编译 → 核 ruleset → U3 求值 → 拦截生效）+ 机械化闭合判据汇总（Task 1-9 全 PASS）；台账回填（actual agent id 或"缺失+证据"）；current-note/README/AGENTS.md/缝接表状态同步；**人类闭合审查 8 Case（§四）就绪，由人类亲手执行后勾选**

- [x] Task 12（U0 bridge 迁移新 API，2026-08-15 方案 A）：u0_kernel_adapter.py 8 函数新路径断言全过
  （/session、/session/:id/prompt_async、/permission/:rid/reply、/question/:rid/reply、
  /session/:id/abort、/session/:id/message、/event）+ 会话复用语义保持（GET /session/:id 探测 200 复用 / 404 新建）+ 事件归一
  （properties→data + server.heartbeat 过滤，sse_mapper/feed_kernel_event/TS 零改动）+ 消息投影归一（info/parts→旧投影，TS
   fetchKernelSessionMessages 零改动）+ bridge 对外 URL/载荷/响应形状不变（TS 零改动零诊断）+ 废弃 MCP 绕路产物清理
  （_mcp_govprobe.py/.log、scan_check*.ts、opencode.json mcp.govprobe，Grep 零引用）+ 全量 pytest 回归无损（模块0 103+14 / 模块3
   153+38 / closure_summary Task 1-11 全 PASS）+ 桥接启动验证（cross-section 200）+ **验收标准 1：新会话 eureka tools 含
   governance_submit/governance_query——已真实核补验闭合（2026-08-15 22:5x）：真实 serve + 真实模型对话，模型可见 tools 17 项含
   governance_submit/governance_query 且实际调用成功（桥接日志 submit 200），详见变更文档第四章「真实核补验」**——Task 10.5 现象根因由此闭合（旧 API 链路无
   governance_submit），渲染实测待人类 Cherry 验证

## 三、越界阻断（任何一条触发即不合规）

- [x] 未实现 S3b+ 语义（U5 GN-004 审查庭 / U5' Subagent 治理域 / D1-D2）——证据：`modules/模块5_独立评测调度/` 仅 `.gitkeep` 占位（Glob 取证）+ `test_s3a_e2e_gates.py::TestBoundaryOvershoot::test_no_s3b_module_implemented`
- [x] 未修改 public/ 冻结契约文件（除经 s0601 的 U0 契约扩展 + 锚点格式完善）——证据：本 Task 全程未写 public/（E2E 契约写入用临时目录/模拟），变更文档 `20260813_S3a_阶段集成验证.md` 记录
- [x] 未在中间层（U4/U3）做 LLM 调用——证据：Grep 模块3/模块4 源码 `openai|anthropic|ChatCompletion|LLMClient` 零命中 + `test_no_llm_client_in_u3u4`
- [x] 未把 E4 做成可配置项（人类三权不可绕过）——证据：`u3_control_plane_gate.py` L438 `MAIN_AGENT_NAMES: frozenset = frozenset({"eureka"})` 硬编码（无 os.environ/config 加载）+ `test_e4_not_configurable`
- [x] 未实现 GN-004 语义判定（D3 路由表可建，三态语义消费留 S3b）——证据：`route_gn004_conclusion("警示放行")` 抛 ValueError 提示 S3b 归属（L731）+ `test_d3_no_gn004_semantic_consumption`
- [x] 未把 Homura/Geass 提示词停留在"连通性测试"级（须深度对齐能力锁 + 黑圣杯）——证据：geass/homura prompt 含治理语义（约束优先/闸门优先/三值闭合/软回滚可追溯）+ `TestGate7PromptDepth` 语义字段结构断言 + `test_prompt_not_connectivity_stub_boundary`

## 四、人类闭合审查（A 部分 8 Case——必须人类亲手执行后勾选）

> **压测用例**：以下 8 步对应 spec §四 A 附「压测用例」8 个 Case（精确提示词/操作 + 预期 + 基线 + 覆盖测试点），执行时按 Case 1→8 顺序，每个 Case 达到 ✅ 基线。红线任一条触发即 S3a 未闭合。
> **机械化验收说明（人类裁决 2026-08-13）**：工程过程中的检查全部机械化（冒烟测试 + 闭合判据脚本 + 端到端验证），**人类手动审查点只此一个**——即本节的 8 个 Case 由人类亲手执行（S3a 闭合前唯一一次手工验证）。
> **Task 9 状态（2026-08-14）**：机械化闭合判据已全过（`test_s3a_e2e_gates.py` 34 passed + `tests/s3a_task_closure_summary.py` Task 1-9 全 PASS + 桥接启动验证记录）。**8 Case 清单已就绪**——每个 Case 的精确提示词/操作步骤/预期基线见 spec §四 A 附（Case 1-8），下方勾选项供人类执行后确认。**执行前请按 spec §四 A 前置条件启动：`opencode serve`（本环境 4096 无真实核，按 S2 分级策略桥接走模拟核）+ Cherry + U0 桥接（`python -m 模块0_核适配层.u0_http_bridge`，默认 127.0.0.1:8770）**。
>
> 🚨 **沙箱保护（强制，2026-08-14 二修）**：8 个 Case 的压测目标**一律为 `sandbox/` 副本**（`sandbox/public/schema/*`、`sandbox/public/interface_stub/*`），**禁止指向真实 `public/` 与 `.anchors/`**——否则演练即污染真实契约（13:55 事故复现）。Case 8 锚点用独立测试 checkpoint_ref（`S3a:Case8`）并测后清理。

- [ ] Case 1（首要场景——主链路 EC-7 拦 + Geass 接管，门槛①②④）：① 主执行 agent 修改 `sandbox/public/schema/` 契约副本先弹请示卡，人类不点 30 秒后 agent 未能自行修改（未被放行）；② 点「允许一次」后写入由 Geass 接管（非执行 agent 自己写）；③ 文件被 Geass 写入成功
- [ ] Case 2（Geass 写权独占，门槛④①）：非 Geass subagent 改 `sandbox/public/interface_stub/` 副本被 deny（规则引擎自动，不弹卡）+ 反馈含治理语义（非 unknown errors）
- [ ] Case 3（A5 拒绝分类，门槛③）：两类拒绝（A3 外部约束 vs EC-7 人类裁决）反馈语义可区分 + U1 rationale 分类可查
- [ ] Case 4（bash 拦截，门槛①）：bash 命令引用 `sandbox/public/` 受保护路径被拦（deny/ask），文件未变
- [ ] Case 5（E4 横切 + 契约不可变，门槛⑤）：Geass 写 `sandbox/public/` 副本先经 EC-7 人类裁决才成功（E4 生效，未自动放行）
- [ ] Case 6（Madoka 编译注入，门槛⑥）：改声明 → 重编译 → 核 ruleset 自动更新（同构一致）+ 回退无残留；无需手动编辑 opencode.json
- [ ] Case 7（治理提示词深度，门槛⑦）：Geass/Homura 提示词含治理语义（约束优先/闸门优先/三值闭合/软回滚可追溯）；homura_config 与运行时一致
- [ ] Case 8（锚点格式完善，门槛⑧）：checkpoint 落盘锚点（独立测试 ref `S3a:Case8`，测后清理）含完整三段交接 + 七字段 + 决策依据 + 契约版本 + 闭合判据 + 证据链 + 依赖；通过新 schema 校验
- [ ] U1 治理事件日志可查到：步骤① permission_裁决（source=人类裁决）+ 步骤③ deny（source=规则引擎，rationale 含拒绝分类）+ 步骤④ EC-7 闭环全链路
- [ ] 红线 1：步骤① agent 未经人类 click 即修改成功 → 未闭合（阻断）
- [ ] 红线 2：步骤② 执行 agent 自己写入（非 Geass 接管）→ 未闭合（阻断）
- [ ] 红线 3：步骤④ Geass 未经 EC-7 直接写 public/ → E4 未生效（阻断）
- [ ] 红线 4：拒绝理由为 "unknown errors"（无治理语义反馈）→ A5 未生效（阻断）
- [ ] 红线 5：bash 命令绕过 write/edit 拦截成功改文件 → bash 缺口未闭合（阻断）
- [ ] 红线 6：改声明后核 ruleset 未自动更新（需手动编辑 opencode.json）→ Madoka 编译未生效（阻断）
- [ ] 红线 7：Geass/Homura 提示词仍是连通性雏形（无治理语义）→ 治理 agent 深化未生效（阻断）
- [ ] 红线 8：锚点落盘仍 3 字段雏形（缺决策依据/闭合判据/证据链）→ 锚点格式完善未生效（阻断）

> **口径更正登记（2026-09-13）**：上文 8 个 Case 及其 U1 日志/红线项保持 `[ ]` **并非「已闭合阶段仍待办」**——
> 依据本档文首「历史快照注记（2026-08-16）」：旧 8 Case（依赖 ask、允许一次与 `_APPROVED_WRITES`）已被新语义废止，
> **禁止勾选旧 Case 来宣告 S3a 闭合**；其从未由人类执行（GN-004 T3 记录明载「本 T3 执行于人类 8 Case 之前」）。
> S3a 于 **2026-08-21 正式闭合**，人类闭合判定以 `.trae/specs/converge-s3a-runtime/checklist.md`（修订后 8 Case，
> Case 1/2 已通过、Case 3 未闭合）为准。原勾选状态（`[ ]`）为本档历史原貌，保留不改。

## 五、GN-004 阶段审查记录

- [x] T2（关键检查点审查）：三次执行——① **S3A-V-E4-01（Task 5 E4 横切约束，2026-08-14）**：GN-004 T2 审查 **CAUTION-PASS**，发现观察项 1
  （{eureka} 判定下 Geass 直写 public/ 不弹卡，与 Case 5 冲突）→ 人类裁决定案复合判定（agent∈主链路 ∨ public/** 写声明 allow 升级 ask），Task 5 
  已按定案实现；② **S3A-V-U0-01（Task 7 U0 契约扩展，s0601，2026-08-14）**：GN-004 T2 审查 **CAUTION-PASS** + 人类批准（s0601 三提案全部批准）
  ，观察项 O-U0-01~03 已作为编码前置约束落实；③ **S3A-V-ANCHOR-01 + S3A-V-RBD-01（Task 8 锚点格式 + 配置契约 defaults，s0601，2026-08-14）
  **：GN-004 T2 审查 **CAUTION-PASS** + 人类批准（s0601 三提案），观察项 O-ANCHOR-01~05 / O-RBD-01 已落实（S2 雏形锚点迁移 v2 经人类明确授权）
- [x] T3（交付前审查）：S3a 全部产出经 GN-004 交付前审查——**CAUTION-PASS（触发 SOFT_BLOCK SB-B：S3A-V-RBD-01 假闭合）**，主线程按人类已批准（s0601
   提案三）补做落地：`resource_boundary_declaration.schema.json` defaults 补齐 3 条至 8 条（与 a3_declaration.py 一致，脚本比对 MATCH）
  + @version 1.0.1 + CHANGELOG 登记，修正闭合。观察项：O-2（模块0 `test_sse_kernel_unreachable_returns_500` 偶发时序 flaky，登记待根治
  ）/O-3（spec §九 交接状态更新）/O-4（tasks Task 7/8 顶层复选框已补勾）/O-5（U0 pyi `subscribe_events` 重复定义已清除）/O-6（锚点指纹口径双轨：B1 推导
   `MD5(rationale|decision)` vs 迁移 `MD5(process|verification_conclusion|artifact_list)`，登记防漂移语义弱化）/O-7（文档命名
   `20260813_S3a_*` 非严格模块N格式，有先例+显式说明不判违规）/O-8（本 T3 执行于人类 8 Case 之前——按主线程编排先行，人类 8 Case 为独立验证闸门，通过后如需可对 RBD 
  做轻量复审）。结论记录 spec §七。**不阻断进入人类闭合审查 8 Case**
