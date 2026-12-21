# Eureka Agent 核心亮点调研（Q1 · 亮点线）

> 调研截止日：2026-12-05。性质：**只读调研**，未修改任何产品代码/契约/规则/锚点。
> 统计口径：本报告所有结论均指向可点开的证据（文件路径 + 行号 / 精确目录）。设计意图与运行时事实分开陈述；未证实项显式列入 §四「当前不可判定 / 存疑」。
> 理论出处：三篇核心论文（长程论文 / AC 技术报告 /  Eukaryon 技术报告）+ 六稿纲领 + AGENTS.md。
> 交付物：本文件 + 同目录 `highlights.json`（结构化，24 条）。

---

## 一、亮点分层图

```
Eureka Agent（带独立治理层的长程实践 Agent 运行时）
│
├─ L1 治理层与理论（answer: 为什么必须"能力/治理物理分离"）
│   H01 独立治理层 Eukaryon ── H02 治理=环境约束（Madoka，非过滤器）
│   H03 三支柱 + 状态-权力不可互代 ── H04 13 条件 HC/SC/EC
│   H05 GN-004 无知之幕独立审查 + T1/T2/T3 ── H06 三族分工 + 提交-验证-接受 + 三层权限管线
│
├─ L2 自建核与运行时（answer: 执行怎么产生事实、怎么跨断面连续）
│   H07 Prokaryon clean-room 自建核（AEP 并发分片池 + Job Object 无孤儿）
│   H08 append-only 事件账本 + lease/fencing + 可重建读模型
│   H09 delta-sink 流式投影 ── H10 per-session 根 + 逐轮热加载
│   H11 U0 唯一碰核 + 桥/SSE 透明代理
│
├─ L3 表现层与交互（answer: 人怎么"看到状态、有依据地裁决"）
│   H12 Cherry 1.9.13 定向改造 ── H13 集群树可视化（模块12）
│   H14 IDE 协同面（模块8） ── H15 TUI 终端面（模块16）
│   H16 黑盒真相感知（模块10） ── H17 锚点星轨 + 崔判官 CUI
│
├─ L4 工程方法论与测试体系（answer: 项目怎么用自己检验自己）
│   H18 AC 范式（锚点/契约/评测三层） ── H19 双通道机测 + test_entry_adapter 唯一入口
│   H20 锚点体系四级 + current-note G2 ── H21 元纪律 lelouch + 委派契约 + 跨支线协同 + 红队 popper-sword
│
└─ L5 长程实践工艺（answer: 多天/多实例/长时间下怎么不塌）
    H22 幂等对账 + 可恢复性（lease 心跳 / cherry↔核三方对账）
    H23 多开并行纪律 + 资源护栏 + 孤儿根因治理
    H24 性能基线（prewarm 冷启 ~6.8s / R18 root 811ms / 首可见 ~0.84s）
```

分层原则：L1 是**理论/设计思想**（为什么），L2 是**自建执行体**（怎么产生事实），L3 是**人机界面**（怎么看/怎么裁），L4 是**自检方法论**（怎么证明自己），L5 是**长程运行工艺**（怎么长期不塌）。五层互不重复：同一机制只在其归属层出现。

---

## 二、亮点详表（24 条）

> 字段：`标题｜一句话价值｜核心理论/设计思想｜宣发钩子`。证据指针见 §三（与 `highlights.json` 一一对应）。

### L1 治理层与理论

| # | 标题｜一句话价值 | 核心理论 / 设计思想 | 宣发钩子 |
|---|---|---|---|
| **H01** | 独立治理层 Eukaryon｜把"裁判权"从执行者手里物理剥离，agent 不是自己行为的裁判 | 长程论文「离散本质」thesis：长程实践是一串会被中断/遗忘/偏航的离散断面，对抗它需要独立于能力的治理层。能力层（Prokaryon）已高度收敛、无差异化；治理层（Eukaryon）才是唯一不可替代的差异化层。 | "它不是更强的 agent，而是给 agent 装了一套独立司法系统。" |
| **H02** | 治理=环境约束而非过滤器｜agent 不"调用/穿越"治理，只在其约束中运行 | Madoka 抽象 = eureka 相对 chatbox 的差异总和；确定性策略编译只是其治理子部分。Madoka 类比"物理定律"：agent 被约束，但不与它交互，正如你感知不到重力。 | "治理不是 agent 要过的关卡，而是 agent 头顶的物理定律。" |
| **H03** | 三支柱 + 状态-权力不可互代｜连续性 / 权力治理 / 独立评测各自独立闭环 | Eukaryon 三支柱分别对抗"遗忘断裂 / 滥权堆积 / 自我认证"；长程论文 Prop 6.1 证明状态与权力不可互代，故四治理域各自持判定与阻断，只在权限声明编译处收敛到 Madoka。 | "记忆、权力、审查——三件事不能互相代理，就像不能用一个法官同时当运动员。" |
| **H04** | 13 条件 HC/SC/EC 编码体系｜把"长程到底缺什么"拆成可执行、可审查的条件 | AC 技术报告：硬条件 HC-1 目的闭合 / HC-2 检查点分解 / HC-3 状态传递；软条件 SC-1 价值闭合 / SC-2 顺序约束 / SC-3 未闭合标记；工程补偿 EC-1~7。13 条件是把长程理论落成可机械核查结构的编码契约。 | "把'长程会崩'拆成 13 个可复算的检查项，而不是一句口号。" |
| **H05** | GN-004 无知之幕独立审查｜执行者自称完成，独立审查者看不到它是谁，也能判没做完并拦停 | GN-004 隔离 = 身份/上下文/产出隔离，不是能力阉割；T1 计划审查 / T2 关键检查点 / T3 交付前闭合三类强制触发由 U5 观测输出流拉起，agent 感知不到触发阈值。它只提供观察与反馈，不发放"通过"。 | "它会审查你，但它连'是你在交作业'都不知道——这才是公平。" |
| **H06** | 三族分工 + 提交-验证-接受 + 三层权限管线｜写契约、写状态、独立审查三权分立 | Geass（契约）/ Homura（状态）/ GN-004（审查）架构相同（都是 subagent）、治理配置不同（权限 ruleset + 工具集），非三套代码。核心不变量：执行者只能"提交"产出，无权自写主状态；写入权归治理运行时，判定权归独立 agent。三层权限管线 = 工具可见性 / 审批 / 执行隔离。 | "写契约的、写状态的、审你的，是三拨人——而且都管不到彼此的权限。" |

### L2 自建核与运行时

| # | 标题｜一句话价值 | 核心理论 / 设计思想 | 宣发钩子 |
|---|---|---|---|
| **H07** | Prokaryon clean-room 自建核｜默认核从 OpenCode 载体切换到自建核，带 AEP 执行分片池 | F701：从 legacy OpenCode carrier 演进到默认自建 Prokaryon，保留兼容接口。核不是 HTTP 转发层：有执行分片（7 shard 并发 spawn）、资源门、失败 shutdown、`spawn_timings_ms` 可观测；Job Object（KILL_ON_JOB_CLOSE）保证核被强杀时分片随死、不留孤儿。 | "它有自己的心脏——而且心脏停跳时，所有泵一起停，不会漏血。" |
| **H08** | 事件账本 + lease/fencing + 可重建读模型｜执行事实可回放、会话租约防脑裂、状态可从事件重建 | Prokaryon 事件账本回答"执行中发生了什么"；`fencing_token` 去重冲突 + LEASE_HELD / FENCING_STALE 错误码；readmodel 从事件投影出可重建只读视图。与 U1 治理事件（决策/理由）语义分离，不混称"日志"。 | "事实账、治理账、运行核——三本账各记各的，谁也篡改不了谁。" |
| **H09** | delta-sink 流式投影｜首个可见 token 从"整段生成后 dump"变成 ~0.84s 流出 | 核侧 `EUREKA_DELTA_SINK` 把一次生成投影为 `part.text.started → part.text.delta* → part.text.ended`；修复 delta flush 120→20ms、reasoning 帧映射、per-turn system 装配缓存（42.5→5ms）。 | "别人等一整段答案，它在你读第一个字时就已经在写第二个字。" |
| **H10** | per-session 根 + 逐轮热加载｜同一会话可切工程仓；rules/skills 下一回合自动生效，回合内不变 | f29 W6：Cherry workdir = 会话可访问路径 → 核 `SessionState.repo_root` → `prompt_assembly` 双根（工程仓 rules/skills + 应用根治理人设）；指纹含 rules + `**/SKILL.md` 的 path/mtime/size，下轮重算。体现"回合内稳定、跨回合可热更"的边界。 | "改一条规则，不用重启；下一句话它就换了脑子。" |
| **H11** | U0 唯一碰核 + 桥/SSE 透明代理｜核 API 变动只波及一处；桥做透明翻译而非业务真相 | U0 是唯一允许碰核的 Unit（订阅事件/发 prompt/reply/拉 subagent），核 V2 重构风险收敛到一处。桥是透明代理（工具帧重映射、SSE 池、`/healthz` counters），不持有业务真相；容量参数单点定义（worker 24 / SSE 48 / HTTP 32 / backlog 128）。 | "换发动机只拆一个舱门，不用把整台车拆了。" |

### L3 表现层与交互

| # | 标题｜一句话价值 | 核心理论 / 设计思想 | 宣发钩子 |
|---|---|---|---|
| **H12** | Cherry 1.9.13 定向改造｜~240 行运行时绑定把成熟聊天客户端变成治理运行时前端 | 六稿：表现层基底 = Cherry 1.9.13，`EurekaAgentService` 实现 `AgentServiceInterface` + `SessionMessageService` registry 化（核心 ~65 行 + 服务 ~200 行），流适配零改动。EC-7 结构化请示渲染现成可用（权限卡 + 问询卡）。 | "不是重写一个 IDE，而是用 240 行把成熟客户端接上自己的大脑。" |
| **H13** | 集群树可视化（模块12）｜多级 subagent 委派变成可看、可终止、可留言的树 | 模块12 `@eureka/cluster-tree` 经 Host Port 消费 Cherry 状态，domain 不反向 import `@renderer`；VM v2 字段 nullable 显式（无源=null，禁止 0/— 伪造）；治理族 subagent 一律 `turnKind='governance-continuation'`，不产生新 origin。 | "一群 agent 在干活，你能像看族谱一样看清谁生谁、谁卡住。" |
| **H14** | IDE 协同面（模块8）｜编辑器/diff/文件树/终端/状态条独立成库，monaco/xterm 不污染基底 | 模块8 `@eureka/ide-panel` 独立 vite 库模式构建，react/react-dom externalize 防双实例；cherry 渲染层仅 vite alias + Dock 入口薄挂点消费 dist。 | "工作台该有的它都有，但主程序一点没被撑胖。" |
| **H15** | TUI 终端面（模块16）｜Rust 单文件全保真终端 + node-pty 零依赖现代终端弹窗 | 模块16 Rust 单文件（对标 opencode TUI 除 eureka GUI 特有外），桥显示投影 + 后端口；安装版点 TUI 弹独立 BrowserWindow（xterm.js + node-pty/ConPTY），不弹旧 conhost，不载整个应用。 | "终端党的尊严：一个零依赖的现代终端，点一下就出来。" |
| **H16** | 黑盒真相感知（模块10）｜系统的"生命体征"必须是真相，不是装饰 | 五条红线：I1 一像素一真相 / I2 动即真动 / I3 未知即未知 / I4 三面词表一致 / I5 通路不可伪造；shared 零 Electron/Node，collector 依赖注入，双向 depDag 断言机械化钉死"不得进关键路径"。 | "它不美化自己——没活就是没活，未知就是未知。" |
| **H17** | 锚点星轨 + 崔判官 CUI｜长程状态可视化 + 后台稀疏检查点治理/回滚 | 锚点星轨 = HSG 服务链路的 UI 表达；崔判官 CUI 围绕写入观测/检查点生产/校验/保留/受守卫回滚，F1-v2 Hawkes 信号 + 有界 H=3 稀疏、固定时点不可减、fail-closed 回 S0；GUI/TUI 撤销统一走 CUI。 | "它记得每一步、也敢撤销每一步——而且知道哪些步不能省。" |

### L4 工程方法论与测试体系

| # | 标题｜一句话价值 | 核心理论 / 设计思想 | 宣发钩子 |
|---|---|---|---|
| **H18** | AC 范式（锚点契约人机协同）｜把"人+LLM+工具"当成一个联合有限智能体来组织 | AC 技术报告：对象是 agent 工具环境中的有限智能体协同；三条结构边界 = 契约连续性 / 状态连续性 / 评测独立性。锚点承担跨断面状态，契约承担跨角色不变约束。 | "它不假设模型自觉，而是把'做到哪、不能变什么、谁来验'外置成文件。" |
| **H19** | 双通道机测 + test_entry_adapter 唯一入口｜代码对不对（通道A）+ 真实运行到底发生什么（通道B）双保险 | AGENTS §4.10：通道 A 过饱和机械化（L0–L5，L6 模型行为层不做）；§4.13：通道 B MDLT 以"机器模拟真人注入提示词→端到端行为链→逐环机判"为通过标准。一切正式执行经 `test_reports/_harness/test_entry_adapter.py`，直跑探针不构成证据；判定值 PASS/FAIL/BLOCKED/UNDECIDABLE 冻结。 | "它不只会跑单测，还会模拟真人把整个系统点一遍，并留下时间墙和证据。" |
| **H20** | 锚点体系四级 + current-note G2｜任何时候都能独立确认"做到哪、边界在哪、凭什么" | 四级锚点：永久规范性（六稿/论文/AGENTS）/ 永久结构性（四锚 + public 契约 + 拓扑）/ 当前执行性（current-note 七字段 + 任务四锚）/ 实现工艺（工艺锚点族）。重入闸门强制读四锚原文；G2 全局锚点同步是全局闭合前置。 | "它有自己的记忆宫殿：哪怕换了个人接手，读几个文件就知道现在站哪。" |
| **H21** | 元纪律 lelouch + 委派契约 + 跨支线协同 + 红队 popper-sword｜让"自己审自己"退场 | 元纪律（G0 lelouch）：每节点复问"当前拓扑是否仍最优"、独立核对自建结论；委派契约（rules-7-a/b）要求七项写清才派活；跨支线协同（TSL/M4）先落协同锚点再停手协商；popper-sword 以对抗用例诱导假闭合、红先证（判据必须能先红）。 | "它连'我是不是在自欺'都设了独立审计——连红队都写成了可复用方法。" |

### L5 长程实践工艺

| # | 标题｜一句话价值 | 核心理论 / 设计思想 | 宣发钩子 |
|---|---|---|---|
| **H22** | 幂等对账 + 可恢复性｜"后台跑了但界面没出现"能用三通道 python 探针当场判 | AGENTS §4.14：cherry↔核幂等对账（核真值 / blackbox 会话环 / cherry 登记簿），K2C 应为 0、非 0 必须逐条归因；lease 心跳修复使长阻塞 turn（42s）不被误回收（`lease_expired=0`）。 | "界面少一条会话，不用肉眼翻屏——三路一对账，立刻知道是谁丢了。" |
| **H23** | 多开并行纪律 + 资源护栏 + 孤儿根因治理｜多支线并行不互阻，也不把机器跑崩 | AGENTS §4.15/§4.16：offset 谱系（vite 5173+N / cdp 9333+N / api 23333+N）+ `OFFSET_REGISTRY.md` 登记；真阻塞口径（avail<6144MB / 端口占用 / 共享资源不可用 / 显式锁）；单测 ≤5min、RSS/avail 硬门。aep shard 孤儿根因 = 普通 Popen 无 Job/进程组，已用 Job Object + 死父扫描根治（真核强杀 7/7 shard 随死）。 | "开五个实例互不打架，关机也不会留一地孤儿进程。" |
| **H24** | 性能基线｜冷启 prewarm ~14.3s→~6.8s；R18 root p50 811ms 显著优于旧核 | f43/f44：prebuilt 冷启 prewarm n=3 p50 6818ms（kernel 6802 / bridge 4836），人路径 n=100 p50 2.35s；R18 root p50/p95 = 811.4/976.0ms vs 旧核 993.5/1144.8ms（Δp50 −182.1，95% CI[−286.6,−98.2]）；首可见 ~0.84s（核思考）。**child p95 2049ms = FAIL，如实保留**。 | "从点开到能用 2 秒级，从发消息到看见思考不到 1 秒——而且数字有置信区间。" |

> 说明：H24 的 child p95 FAIL 属**未闭合性能项**，不是亮点包装；把它写进亮点表是为了体现"用一个维度不能替其他维度下结论"的工程诚实（见 §四）。

---

## 三、逐条证据指针

> 格式：`路径:行`（行号以 2026-12-05 读取为准）；章节类证据以 `§` 标注。完整结构化副本见 `highlights.json`。

### H01 独立治理层 Eukaryon
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:117-119`（一句话本质：以治理事件日志为脊梁、三支柱、控制面、混合执行模型）
- `理论基础/从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界/CN/sections/00_abstract.tex:6,8`（L6"真正的分水岭是治理基础设施"；L8"治理不是能力的枷锁，而是释放 LLM 智能潜力的结构性前提"）
- `AGENTS.md §〇`（理论锚链：离散本质 thesis / Eukaryon 中间治理层 / 13 条件）
- `EVALUATION.md:44`（Eukaryon 三支柱；状态与权力不可互代）
- `README.md:3`（项目定义：带独立治理层的长程实践 Agent 运行时）

### H02 治理=环境约束（Madoka）
- `六稿:195`（Madoka System = 确定性代码治理系统，"环境约束，不是 agent 需要穿越的关卡"）
- `六稿:208`（"agent 不主动调用 Madoka…它只是在治理层的环境约束中运行"）
- `AGENTS.md §5.4`（Madoka = "罩着 eureka 的一切"的抽象层 = eureka 相对 chatbox 的差异总和）
- `EVALUATION.md:44`（Madoka 上位抽象；确定性策略编译与治理派发只是治理子部分）

### H03 三支柱 + 状态-权力不可互代
- `六稿:142-146`（三支柱表：连续性 / 权力治理 / 独立评测，对抗的长程失败与 MVP 实证）
- `六稿:334-339`（状态-权力不可互代 Prop 6.1 → 四治理域各自独立判定/阻断，权限编译收敛 Madoka）
- `EVALUATION.md:44`（三支柱；状态与权力不可互代；检查点状态写入权属权力边界）

### H04 13 条件 HC/SC/EC
- `理论基础/AC技术报告/CN/sections/04_design.tex:32-34`（HC-1~3 / SC-1~3 / EC-1~7 名称与性质）
- `理论基础/AC技术报告/CN/sections/03_ac_definition.tex:47-52`（三条结构边界：契约连续性 / 状态连续性 / 评测独立性）
- `.opencode/rules/rules-0.md:4`（condition_mapping: HC-1/2/3·SC-1/2/3·EC-1~7）
- `六稿:144-146`（三支柱 ↔ 13 条件的映射）

### H05 GN-004 无知之幕 + T1/T2/T3
- `六稿:439-478`（GN-004 隔离 = 身份/产出隔离；V7 二层无知；U5 上下文过滤规则）
- `六稿:521-533`（T1/T2/T3 三类强制触发与审查密度）
- `AGENTS.md §5.3`（三族标准名与配置落点）
- `EVALUATION.md:52`（GN-004 独立性来自身份/上下文/权限/产出分离，不要求换底座模型）

### H06 三族 + 提交-验证-接受 + 三层权限管线
- `六稿:193-208`（三个治理系统/族定义；核心不变量：执行者只能提交）
- `六稿:424-436`（Subagent 三原则；三层权限管线 可见性/审批/执行隔离）
- `.trae/specs/工程目录拓扑.md:88-96`（三族配置位与写入权约束；架构相同、配置不同）
- `EVALUATION.md:52`（Geass/Homura/GN-004 分工）

### H07 Prokaryon clean-room 自建核（AEP + Job Object）
- `EVALUATION.md:58-60`（F701 演进；clean-room 含义诚实说明；Prokaryon 不只是转发层）
- `modules/模块i_EurekaProkaryon/aep/pool.py:546-601`（`_spawn_shards_concurrent`、ThreadPoolExecutor、`spawn_timings_ms`）
- `modules/模块i_EurekaProkaryon/aep/pool.py:28`（`from job_object import assign_process, close_job, create_kill_on_close_job`）
- `AGENTS.md §4.4`（默认核 = Prokaryon，端口 23336，`/healthz` 200）

### H08 事件账本 + lease/fencing + 读模型
- `modules/模块i_EurekaProkaryon/event/store.py:66-70`（EUREKA_FENCING_STALE / EUREKA_LEASE_HELD 错误码）；`modules/模块i_EurekaProkaryon/event/ddl.sql:8`（`fencing_token` INTEGER NOT NULL）
- `EVALUATION.md:60`（事件账本、lease/fencing、可重建只读读模型）
- `EVALUATION.md:62`（"多个相邻但不同的账"：Prokaryon 事件账 / U1 治理事件 / U2 读模型 / Homura-Geass 状态契约）
- `modules/模块i_EurekaProkaryon/readmodel/projector.py`（读模型投影）

### H09 delta-sink 流式投影
- `modules/模块i_EurekaProkaryon/session/execution.py:145-148`（delta_sink 三段式投影；`ENV_DELTA_SINK`）
- `modules/模块i_EurekaProkaryon/session/execution.py:780`（`class ExecutionService`）
- `current-note.md:614,616`（根因 at 614；修复结果 首可见 核思考 ~0.84s at 616；per-turn system 缓存 42.5→5ms）

### H10 per-session 根 + 逐轮热加载
- `current-note.md:225`（热加载形态核验：execution 回合开始一次装配；prompt_assembly 指纹含 rules + `**/SKILL.md` path/mtime/size）
- `current-note.md:338-340`（核侧自组装 prompt_assembly / skills；`<available_skills>`；`skill` 工具）
- `current-note.md:394`（f29 W6-A 工程仓穿透：`repo_root`、prompt_assembly 双根、同会话切仓下一轮换根）

### H11 U0 唯一碰核 + 桥/SSE 透明代理
- `六稿:308-310`（三条低耦合规则：只有 U0 碰核 / 只有 U1 被所有人写 / U3 唯一干预口）
- `AGENTS.md §4.4`（U0 经核 HTTP API 接入：`GET /event`、`POST /session`、prompt、status）
- `AGENTS.md §4.15`（桥容量参数单点定义：worker 24 / SSE 48 / HTTP 32 / backlog 128）
- `EVALUATION.md:58`（桥与默认启动路径）

### H12 Cherry 1.9.13 定向改造
- `六稿:888-891`（表现层路径：Cherry 1.9.13 唯一基底；运行时绑定改造 ~240 行）
- `六稿:897-899`（EC-7 结构化请示渲染现成；EC-6 状态面板后工作）
- `README.md:3`（表现层基于 Cherry 1.9.13 定向改造）

### H13 集群树可视化（模块12）
- `modules/模块12_集群树可视化/R0_CONTRACT.md:3`（2026-10-25 人类批准 P0；R5-01..R5-26）
- `modules/模块12_集群树可视化/R0_CONTRACT.md:18-46`（`ClusterTreeNodeVMV2` 字段；nullable 显式；治理族 `turnKind='governance-continuation'`）
- `modules/模块12_集群树可视化/R0_CONTRACT.md:48-60`（Host Port；渲染层内部，不升 public）
- `EVALUATION.md:66`（模块12 经 Host Port 消费 Cherry，domain 不反向依赖）

### H14 IDE 协同面（模块8）
- `.trae/specs/工程目录拓扑.md:48-51`（模块8：IDE 面板全部前端资产，独立 vite 库模式，monaco/xterm 随模块）
- `.trae/specs/工程目录拓扑.md:115`（模块8 所有权行：react externalize 防双实例；仅 dist + vite alias 薄挂点）
- `AGENTS.md §4.2`（T14.5 资产归属：模块8 持有 monaco/xterm，cherry 薄挂点）

### H15 TUI 终端面（模块16）
- `current-note.md:500`（模块16 交付：Rust 单文件、release exe、`cargo test` 327 passed、`surface_protocol` 1.0.0）
- `current-note.md:588-597`（安装版点 TUI → 独立 BrowserWindow + xterm.js + node-pty/ConPTY，不弹旧 conhost）
- `.trae/specs/工程目录拓扑.md:81-83`（模块16 Rust 单文件全保真终端；src/{bridge,ui,surface,decision,glue}）

### H16 黑盒真相感知（模块10）
- `modules/模块10_黑盒真相感知/AGENTS.md:12`（核心红线 I1 一像素一真相 / I2 动即真动 / I3 未知即未知 / I4 三面词表一致 / I5 通路不可伪造）
- `modules/模块10_黑盒真相感知/AGENTS.md:44-47`（shared 零 Electron/Node；双向 depDag 断言；反向 allowlist）
- `modules/模块10_黑盒真相感知/AGENTS.md:62`（黑盒不得进关键路径；不新增 fs watcher）

### H17 锚点星轨 + 崔判官 CUI
- `current-note.md:100-106`（锚点星轨 chatbox 托管修复：HSG 服务链路）
- `modules/模块14_崔判官系统/README.md:10-22`（模块状态：F1-v2 + B4 默认开；producer；可观测文件；fail-closed S0）
- `EVALUATION.md:70-72`（CUI 围绕写入观测/检查点/校验/保留/回滚；五固定时点不可被稀疏预算移除；代理信号≠灾难概率）
- `current-note.md:536`（F1-v2 默认开；有界 H=3；GUI/TUI 撤销统一走 CUI）

### H18 AC 范式
- `理论基础/AC技术报告/CN/sections/03_ac_definition.tex:4`（AC = 锚点契约式人机协同工程范式；锚点承担状态、契约承担约束）
- `理论基础/AC技术报告/CN/sections/03_ac_definition.tex:47-52`（三条结构边界）
- `六稿:936-968`（论文引用索引：每个关键设计的论文章节）

### H19 双通道机测 + test_entry_adapter
- `AGENTS.md §4.10`（通道 A 过饱和机械化 L0–L5；L6 不做；三硬约束）
- `AGENTS.md §4.13`（通道 B MDLT；双通道闸门；四判定值冻结；唯一入口）
- `test_reports/_harness/test_entry_adapter.py`（唯一入口，159KB 可执行适配器）
- `.opencode/rules/rules-MDLT.md`（义务层：四阶段 P0–P3、manifest 字段、时间墙）

### H20 锚点体系四级 + current-note G2
- `AGENTS.md §4.3`（四级锚点：永久规范性 / 永久结构性 / 当前执行性 / 实现工艺）
- `current-note.md:4-6`（首屏七字段：status_now / closed / open）
- `current-note.md:295-301`（现行七字段：做到哪里 / 为什么 / 已闭合 / 未闭合 / 不可判定 / 下一步 / 回退点）
- `.opencode/rules/rules-5.md`（任务四锚 + 重入闸门 + current-note G2）

### H21 元纪律 lelouch + 委派契约 + 跨支线协同 + 红队
- `.opencode/skills/G0-zero-mask-meta-discipline-ritual/SKILL.md`（元纪律：拓扑前提/信息集、独立核对自建产物）
- `.opencode/rules/rules-7-b.md`（K1 抽象原则；拓扑五要点；§十二 元纪律）
- `.opencode/rules/rules-7-a.md`（委派契约七项；task_id；失败处理）
- `.opencode/skills/cross-branch-coordination/SKILL.md` + `.opencode/skills/M4-ringofamphoreus/SKILL.md`（跨支线协同 / TSL）
- `.opencode/skills/popper-sword/SKILL.md` + `popper-sword-coding/SKILL.md`（对抗性验证、红先证、假闭合诱导）

### H22 幂等对账 + 可恢复性
- `AGENTS.md §4.14`（cherry↔核三方证据通道；K2C 应为 0；非 0 必须逐条归因）
- `current-note.md:462`（B9 prokaryon 租约心跳修复：长阻塞 42.2s→completed、`lease_expired=0`）
- `EVALUATION.md:62`（三类账语义分离，避免"都叫日志"丢掉权威来源）

### H23 多开并行 + 资源护栏 + 孤儿根因治理
- `AGENTS.md §4.15`（offset 谱系、`OFFSET_REGISTRY.md`、真阻塞口径、默认并行）
- `AGENTS.md §4.16`（七条硬约束：spawn 资源门 / RSS / 并行委派 / deadline / 收尾即清 / playwright 卫生 / 崩溃即停）
- `test_reports/instances/OFFSET_REGISTRY.md:3-10`（计划面登记；运行期事实面 = `runtime_ports*.json`）
- `current-note.md:94-98`（aep shard 孤儿根因 = 普通 Popen 无 Job/进程组；Job Object + 死父扫描根治；真核强杀 7/7 shard 随死）

### H24 性能基线
- `current-note.md:58-66`（prewarm 冷机 total p50 6818ms / kernel 6802 / bridge 4836；净结果 ~14.3–15.0s → ~6.8s）
- `current-note.md:4`（f43：prebuilt n=21 p50 6.75s/p95 9.05s；n=100 p50 2.35s/p95 2.64s）
- `test_reports/r18/R18_REPORT.md:7,11`（root p50/p95 = 811.4/976.0，PASS；child p50 209.8 / p95 2049.1 = FAIL）
- `current-note.md:616`（首可见：核思考 ~0.84s；答案正文受模型 reasoning 约束；根因 L614）

---

## 四、当前不可判定 / 存疑清单（显式登记，不静默）

| # | 项 | 状态 | 依据 / 边界 |
|---|---|---|---|
| Q1 | **打包 / 安装版** | `未验收 / deferred` | F44-E 打包设计完成、执行 defer；真实安装包/签名/体积未验证；`packaged` 真机 live `BLOCKED(packaged_live)`。不能把 dev 活测当打包交付。 |
| Q2 | **真实模型对 rules/skill 的服从与工具选择** | `当前不可判定` | MDLT 通道 B 的模型侧多为确定性 fake 上游（验证核发射+桥映射帧形状），不验证真实模型行为；需人类实测。 |
| Q3 | **f29 FC13 初始化 UI 活测** | `BLOCKED` | 无隔离可注入 dev，禁触人类 Cherry/共享核/桥；并入 F44-O。 |
| Q4 | **R18 child p95** | `FAIL（未闭合）` | child p95 2049.1ms > 300ms 阈值；尾部（跨进程分裂 + 低 avail 带）未收敛。root 的改善不代表 child 改善。 |
| Q5 | **HSG / H-14f 人类签收** | `未发生` | 三镜 OI-1/OI-2/OI-3 仍 open；F35/G20 无关闭记录。 |
| Q6 | **W1-β 定义 / 验收入口** | `当前不可判定` | current-note 与 spec 均无 W1-β 定义（C-13 断链）。 |
| Q7 | **目标机 benchmark（i5-8265U / E3-1230 v3）** | `未做` | f44 目标机数据未产生；性能结论仅限本机口径。 |
| Q8 | **黑盒 HSG/CUI 探针** | `待 s0601` | 加探针属 `public/schema/blackbox/` 冻结契约变更；当前以 moduleMatrix cell 方式收口，契约变更需人类裁决 + Geass。 |
| Q9 | **15min 守卫窗 / 真实模型 1200s** | `受控边界` | 15min 窗口 PASS 为受控 provider（fake SSE）验证；真实模型对 1200s 静默命令仍拒跑（模型策略），不是产品绿。 |
| Q10 | **热加载只测 rule 未测新增 skill** | `证据缺口` | f29 FC14 / f44 FC6 live 只测 rule；新增 skill 的正式证据待补或收窄判据。 |
| Q11 | **AC 论文 13 条件的运行时落地覆盖率** | `部分可判` | 13 条件作为规则/审查编码存在；其"每一条在运行时都被机械强制"未逐条取证，仅抽样（治理闸门/锚点/审查）有实证。 |
| Q12 | **Popper-sword/M4 等方法论的"效果"** | `有界` | 方法论与红先证可复用；其"是否改善了特定工作结果"需对照实验回答，不能仅凭存在即宣称有效。 |

---

## 五、覆盖自检

- **五层全覆盖**：L1(6) + L2(5) + L3(6) + L4(4) + L5(3) = **24 条**（15–25 目标内）。
- **不重复**：每条只在其归属层出现一次；跨层关联用"→"在分层图体现，不重复计数。
- **证据可点开**：每条至少 2 条证据（文件:行 或 精确目录/章节），无"据说/大概"。
- **设计意图 vs 事实**：理论/设计思想统一标注出处（论文/六稿/AGENTS）；运行时数字标注证据文件；未证实项进 §四。
- **未闭合显式**：Q1–Q12 全部登记，未静默跳过。

---

## 六、备注（调研边界）

- 本报告为 **Wave 1 只读调研**：读全关键锚点（AGENTS / current-note / 六稿 / 三篇论文摘要与关键节 / 模块拓扑 / 代表模块 AGENTS 与源码 / 证据目录），抽样模块/证据；未运行产品、未跑测试、未触碰共享核/桥/人类实例。
- 统计截止日 2026-12-05；所有"当前状态"以 `current-note.md` 首屏七字段为准，本报告不覆盖其权威。
- 唯一写入目录：`test_reports/promo_research/q1_highlights/`。
