# Eureka Agent 核心亮点调研 · V2（人类校准后重构）

> 调研截止日：2026-12-05。性质：只读调研重构（事实校准，非宣发）。
> 输入：`highlights_final.json`（31 条）+ 人类 7 条校准反馈。输出：**30 条**（原 31 → 合并 1 / 删除 1 / 改写 3 / 新增 1）。
> 双维：`tier`（L1–L5 语义层）+ `type`（T1–T4 亮点类型）。证据均可点开；改动后已重新核验行号。

---

## 一、4 类型 × 5 层 矩阵

| 类型 \ 层 | L1 治理层与理论 | L2 自建核与运行时 | L3 表现层与交互 | L4 工程方法论与测试体系 | L5 长程实践工艺 | 合计 |
|---|---|---|---|---|---|---|
| **T1 理论级 / 架构级** | 7（H01 H02 H03 H04 H05 H06 S01） | 1（H07） | 0 | 5（H18 H19 H20 H21 S06） | 0 | 13 |
| **T2 产品性能** | 0 | 1（H09） | 0 | 0 | 3（H22 H23 H24） | 4 |
| **T3 功能 / 智能** | 0 | 3（H10 H11 S05） | 5（H13 H14 H15 H16 C01） | 0 | 0 | 8 |
| **T4 交互友好 / 降低人机摩擦** | 2（S02 S03） | 0 | 2（H12 H17） | 1（S07） | 0 | 5 |
| **合计** | 9 | 5 | 7 | 6 | 3 | 30 |

> 读法：横看层（治理/核/表现/方法/工艺），纵看类型（理论/性能/功能/交互）。类型分布：T1=13｜T2=4｜T3=8｜T4=5。

---

## 二、按 T1–T4 分类详表

### T1 理论级 / 架构级（13 条）

| # | 层 | 标题 | 一句话价值 | 核心理论 / 设计思想 | 宣发钩子 | 变更 | 来源 |
|---|---|---|---|---|---|---|---|
| **H01** | L1 | 独立治理层 Eukaryon | 把裁判权从执行者手里物理剥离，agent 不是自己行为的裁判 | 长程论文离散本质 thesis：长程是一串会被中断/遗忘/偏航的离散断面；能力层 Prokaryon 已高度收敛无差异化，治理层 Eukaryon 才是唯一不可替代的差异化层。 | 它不是更强的 agent，而是给 agent 装了一套独立司法系统。 | keep | 原 |
| **H02** | L1 | 治理=环境约束而非过滤器（Madoka） | agent 不调用/穿越治理，只在其约束中运行 | Madoka = 罩着 eureka 的一切的抽象层 = eureka 相对 chatbox 的差异总和；确定性策略编译只是其治理子部分。Madoka 类比物理定律：agent 被约束但不与它交互。 | 治理不是 agent 要过的关卡，而是 agent 头顶的物理定律。 | keep | 原 |
| **H03** | L1 | 三支柱 + 状态-权力不可互代 | 连续性 / 权力治理 / 独立评测各自独立闭环 | 三支柱分别对抗遗忘断裂/滥权堆积/自我认证；长程论文 Prop 6.1 证明状态与权力不可互代，故四治理域各自持判定与阻断，只在权限声明编译处收敛到 Madoka。 | 记忆、权力、审查——三件事不能互相代理，就像不能用一个法官同时当运动员。 | keep | 原 |
| **H04** | L1 | 13 条件 HC/SC/EC 编码体系 | 把长程到底缺什么拆成可执行、可审查的条件 | AC 技术报告：HC-1 目的闭合 / HC-2 检查点分解 / HC-3 状态传递；SC-1 价值闭合 / SC-2 顺序约束 / SC-3 未闭合标记；EC-1~7 工程补偿。把长程理论落成可机械核查结构的编码契约。 | 把长程会崩拆成 13 个可复算的检查项，而不是一句口号。 | keep | 原 |
| **H05** | L1 | GN-004 无知之幕独立审查 + T1/T2/T3 | 执行者自称完成，独立审查者看不到它是谁，也能判没做完并拦停 | GN-004 隔离=身份/上下文/产出隔离，不是能力阉割；T1计划审查/T2关键检查点/T3交付前闭合三类强制触发由 U5 观测输出流拉起，agent 感知不到阈值。它只提供观察与反馈，不发放通过。 | 它会审查你，但它连是你在交作业都不知道——这才是公平。 | keep | 原 |
| **H06** | L1 | 三族分工 + 提交-验证-接受 + 三层权限管线 | 写契约、写状态、独立审查三权分立 | Geass(契约)/Homura(状态)/GN-004(审查)架构相同(都是 subagent)、治理配置不同，非三套代码。核心不变量：执行者只能提交产出，无权自写主状态；写入权归治理运行时，判定权归独立 agent。三层权限管线=工具可见性/审批/执行隔离。 | 写契约的、写状态的、审你的，是三拨人——而且都管不到彼此的权限。 | keep | 原 |
| **H07** | L2 | 双原核四平面运行时架构 | 能力核 Prokaryon 与治理核 Eukaryon 分工；执行面只发事实，真相热面单写留痕，真相冷面异步对账裁决，读模型只读可重建 | 双原核四平面（工程推论，不是论文四层）：①执行面（Prokaryon 技术核）session-affine，调模型→用工具→结果回注，只发事实、不写裁决/终态/闭合，租约内执行（lease/fencing）；②真相热面 append-only 单写账本，per-session seq、event_id 去重、fencing、ack、outbox；③真相冷面（Eukaryon 对账/裁决）异步消费日志做对账/闭合/锚点/GN-004/K2C/审计，可并行可重放且不阻塞执行；④读模型（message/tree/archive/search/blackbox/renderer）只读可重建、不作权威。双核 = 能力核 Prokaryon + 治理核 Eukaryon。守护进程/Job Object 仅鲁棒性细节，不作主体。 | 执行只负责把事实写下来，裁决发生在另一条时间线上——所以它既跑得快，也不会自己给自己盖章。 | rewrite | 原 |
| **H18** | L4 | AC 范式（锚点契约人机协同） | 把人+LLM+工具当成一个联合有限智能体来组织 | AC 技术报告：对象是 agent 工具环境中的有限智能体协同；三条结构边界=契约连续性/状态连续性/评测独立性。锚点承担跨断面状态，契约承担跨角色不变约束。 | 它不假设模型自觉，而是把做到哪、不能变什么、谁来验外置成文件。 | keep | 原 |
| **H19** | L4 | 双通道机测 + test_entry_adapter 唯一入口 | 代码对不对（通道A）+ 真实运行到底发生什么（通道B）双保险 | 通道 A 过饱和机械化（L0–L5，L6 模型行为层不做）；通道 B MDLT 以机器模拟真人注入提示词→端到端行为链→逐环机判为通过标准。一切正式执行经 test_entry_adapter.py，判定值 PASS/FAIL/BLOCKED/UNDECIDABLE 冻结。 | 它不只会跑单测，还会模拟真人把整个系统点一遍，并留下时间墙和证据。 | keep | 原 |
| **H20** | L4 | 锚点体系四级 + current-note G2 | 任何时候都能独立确认做到哪、边界在哪、凭什么 | 四级锚点：永久规范性（六稿/论文/AGENTS）/永久结构性（四锚+public契约+拓扑）/当前执行性（current-note七字段+任务四锚）/实现工艺（工艺锚点族）。重入闸门强制读四锚原文；G2 全局锚点同步是全局闭合前置。 | 它有自己的记忆宫殿：哪怕换个人接手，读几个文件就知道现在站哪。 | keep | 原 |
| **H21** | L4 | 元纪律 lelouch + 委派契约 + 跨支线协同 + 红队 | 让自己审自己退场：独立核对、先红后绿、协同先落锚点 | 元纪律（G0 lelouch）每节点复问当前拓扑是否仍最优、独立核对自建结论；委派契约 rules-7-a/b 七项写清才派活；跨支线协同 TSL/M4 先落协同锚点再停手协商；popper-sword 以对抗用例诱导假闭合、红先证判据必须能先红。 | 它连我是不是在自欺都设了独立审计——连红队都写成了可复用方法。 | keep | 原 |
| **S01** | L1 | 形式化锚点契约（Homura-s-gun，模块13） | 把『做到哪了』从散文升级为带 Merkle 承诺、状态向量折叠、能力令牌、回滚纪元的正式契约，且由不判语义的机械校验器兜底 | AnchorLeaf 内容寻址 + StateVector(intact/valid/complete/settled) join/fold + MerkleDAG 统一根算法 + CapabilityToken(可委托/可撤销/quorum) + RollbackEpoch(回滚把受影响 claim 置 UNKNOWN、新 generation+supersedes) + ValidUntil(seq/time/dependency)。校验器只查机制合法性、不判语义真值、永不产出 SUPPORTED。 | 它不只记得你做到哪，还能证明这一步没被改过、能定位谁动了哪一步、能一键撤销并留下新世代。 | keep | 补充 |
| **S06** | L4 | 锚点净化方法（anchor-purification） | 让锚点体系长期不腐化：先量化判断值不值得净化、按档位收敛、改前快照+归档路由、任务族结构折叠 | anchor-purification 对越写越长越乱的长寿文档（current-note/spec/AGENTS/README/锚点族）做四件事：①量化判断值不值得净化（不值得也是结论，硬压可能损失大于收益）；②保守/激进档位由人类选定；③动手前强制改前快照 + 归档路由登记；④结构收敛（闭合任务族折叠）+ 历史中枢归置。 | 它的记忆宫殿会自己打扫——先算清值不值得扫，扫之前先留底，扫完把闭掉的故事收进历史馆。 | keep | 补充 |

### T2 产品性能（4 条）

| # | 层 | 标题 | 一句话价值 | 核心理论 / 设计思想 | 宣发钩子 | 变更 | 来源 |
|---|---|---|---|---|---|---|---|
| **H09** | L2 | delta-sink 流式投影 | 首个可见 token 从整段生成后 dump 变成约 0.84s 流出 | 核侧 EUREKA_DELTA_SINK 把一次生成投影为 part.text.started → delta* → ended；修复 delta flush 120→20ms、reasoning 帧映射、per-turn system 装配缓存 42.5→5ms。 | 别人等一整段答案，它在你读第一个字时就已经在写第二个字。 | keep | 原 |
| **H22** | L5 | 幂等对账 + 可恢复性 | 后台跑了但界面没出现能用三通道 python 探针当场判 | cherry↔核幂等对账（核真值/blackbox 会话环/cherry 登记簿），K2C 应为 0、非 0 必须逐条归因；lease 心跳修复使长阻塞 turn 42s 不被误回收。 | 界面少一条会话，不用肉眼翻屏——三路一对账，立刻知道是谁丢了。 | keep | 原 |
| **H23** | L5 | 多开并行纪律 + 资源护栏 + 孤儿根因治理 | 多支线并行不互阻，也不把机器跑崩，关机不留孤儿 | offset 谱系 + OFFSET_REGISTRY 登记；真阻塞口径（avail<6144MB/端口占用/共享资源不可用/显式锁）；单测≤5min、RSS/avail 硬门。aep shard 孤儿根因=普通 Popen 无 Job/进程组，已用 Job Object + 死父扫描根治。 | 开五个实例互不打架，关机也不会留一地孤儿进程。 | keep | 原 |
| **H24** | L5 | 性能基线（prewarm / R18 / 首可见） | 冷启约 6.8s、root p50 811ms、首可见约 0.84s，且数字有置信区间 | prebuilt 冷启 prewarm n=3 p50 6818ms、人路径 n=100 p50 2.35s；R18 root p50/p95=811.4/976.0ms vs 旧核 993.5/1144.8ms；首可见约 0.84s。child p95 2049ms=FAIL 如实保留（一个维度不能替其他维度下结论）。 | 从点开到能用 2 秒级，从发消息到看见思考不到 1 秒——而且数字有置信区间。 | keep | 原 |

### T3 功能 / 智能（8 条）

| # | 层 | 标题 | 一句话价值 | 核心理论 / 设计思想 | 宣发钩子 | 变更 | 来源 |
|---|---|---|---|---|---|---|---|
| **H10** | L2 | per-session 根 + 逐轮热加载 | 同一会话可切工程仓；rules/skills 下一回合自动生效，回合内不变 | f29 W6：Cherry workdir = 会话可访问路径 → 核 SessionState.repo_root → prompt_assembly 双根；指纹含 rules + **/SKILL.md 的 path/mtime/size，下轮重算。体现回合内稳定、跨回合可热更的边界。 | 改一条规则，不用重启；下一句话它就换了脑子。 | keep | 原 |
| **H11** | L2 | U0 唯一碰核 + 桥/SSE 透明代理 | 核 API 变动只波及一处；桥做透明翻译而非业务真相 | U0 是唯一允许碰核的 Unit，核 V2 重构风险收敛到一处。桥是透明代理（工具帧重映射、SSE 池、healthz counters），不持有业务真相；容量参数单点定义。 | 换发动机只拆一个舱门，不用把整台车拆了。 | keep | 原 |
| **H13** | L3 | 集群树可视化（模块12） | 多级 subagent 委派变成可看、可终止、可留言的树 | 模块12 @eureka/cluster-tree 经 Host Port 消费 Cherry 状态，domain 不反向 import @renderer；VM v2 字段 nullable 显式（无源=null，禁止 0/—伪造）；治理族 subagent 一律 turnKind=governance-continuation。 | 一群 agent 在干活，你能像看族谱一样看清谁生谁、谁卡住。 | keep | 原 |
| **H14** | L3 | IDE 协同面（模块8） | 编辑器/diff/文件树/终端/状态条独立成库，monaco/xterm 不污染基底 | 模块8 @eureka/ide-panel 独立 vite 库模式构建，react/react-dom externalize 防双实例；cherry 渲染层仅 vite alias + Dock 入口薄挂点消费 dist。 | 工作台该有的它都有，但主程序一点没被撑胖。 | keep | 原 |
| **H15** | L3 | TUI 终端面（模块16） | Rust 单文件全保真终端 + node-pty 零依赖现代终端弹窗 | 模块16 Rust 单文件（对标 opencode TUI 除 eureka GUI 特有外），桥显示投影 + 后端口；安装版点 TUI 弹独立 BrowserWindow（xterm.js + node-pty/ConPTY），不弹旧 conhost，不载整个应用。 | 终端党的尊严：一个零依赖的现代终端，点一下就出来。 | keep | 原 |
| **H16** | L3 | 黑盒真相感知（模块10） | 系统的生命体征必须是真相，不是装饰 | 五条红线：I1 一像素一真相 / I2 动即真动 / I3 未知即未知 / I4 三面词表一致 / I5 通路不可伪造；shared 零 Electron/Node，collector 依赖注入，双向 depDag 断言机械化钉死不得进关键路径。 | 它不美化自己——没活就是没活，未知就是未知。 | keep | 原 |
| **S05** | L2 | 状态投影引擎（U2） | 把治理事件投影成『做到哪了』的语义状态，并提供 checkpoint 边界形式化检测与从 U1 回放重建 | StateProjectionProjector 把 GovernanceEvent 投影为 checkpoint 状态(id/status/evidence_ref/handover_sections)，落 stage_seam_contract.schema.json；rebuild_history 从 U1 回放重建；detect_spec_plan_start / detect_plan_step_complete 把『开始规划/完成第 N 步』识别为形式化 checkpoint 边界；三值闭合校验 + 写前判定作为独立测试面。 | 它读的不是聊天记录，而是一条条治理事实——然后告诉你，现在到底站在哪一步。 | keep | 补充 |
| **C01** | L3 | 崔判官系统（CUI）：后台机械化治理与受守卫回滚 | 后台自动生产/校验/保留检查点，并在受守卫的前提下把长程状态回滚到安全点 | CUI 是 Madoka 抽象下的后台机械化治理子系统：写入观测→检查点生产→校验→保留→受守卫回滚；F1-v2 稀疏信号 + 固定时点不可减 + fail-closed 回 S0；GUI/TUI 撤销统一走 CUI。价值 = 把『记得每一步、能撤销每一步』做成后台机械机制，而非人工操作。 | 它记得每一步，也敢撤销每一步——而且知道哪些步不能省。 | add | 原 |

### T4 交互友好 / 降低人机摩擦（5 条）

| # | 层 | 标题 | 一句话价值 | 核心理论 / 设计思想 | 宣发钩子 | 变更 | 来源 |
|---|---|---|---|---|---|---|---|
| **H12** | L3 | 用户交互友好：成熟聊天客户端形态 | 治理运行时接在用户熟悉的聊天客户端上——不换工具、低迁移成本、低操作摩擦 | 表现层以成熟聊天客户端为交互形态（Cherry 1.9.13 为载体），用户无需学习新界面；约 240 行运行时绑定把治理接入既有对话流，EC-7 结构化请示复用现成卡片。价值 = 交互摩擦低 / 迁移成本低，而非某个客户端本身。 | 你不用学一个新工具——聊天框还是那个聊天框，只是它开始替你把该问的问清楚。 | rewrite | 原 |
| **H17** | L3 | 长程状态的全局感知（锚点星轨） | 让人类以合理方式看见全局：现在走到哪、哪些还悬着、哪些已闭合——而不是只给一张流程图 | 长程实践是离散断面序列；人类要在关键节点做有依据的裁决，必须先建立全局判断。锚点星轨把检查点/未闭合项/阶段状态表达为可感知的全局视图（只读投影，不写状态），目标是可见性/可理解性——让人类合理感知全局，而非逐条翻日志。 | 它不把日志倒给你，而是让你一眼看见：我们在哪、还差什么、哪一步已经稳了。 | rewrite | 原 |
| **S02** | L1 | 治理档位：贤者 / 指挥 / 疯狂 | 三档正交配置，最激进的『疯狂』不是关掉治理，而是把决策权换成人类预授权，治理法庭仍全程在岗 | f26-Q1 冻结语义：治理在岗(review_court_active) ≠ 人类批准，二者正交；常规/指挥档 decision_source=human_approved / human_approval_required=True；狂奔档 decision_source=preauthorized（人类预授权，语义上不等于人类批准）、human_approval_required=False，且 review_court_active 仍为 True；配置缺失时按保守方向归一。 | 贤者、指挥、疯狂——哪怕调到最野，治理也没被拔掉，只是把签字权提前给了你。 | keep | 补充 |
| **S03** | L1 | 机向人信号协议（U6 人机信号网关，EC-6/EC-7） | 治理的唯一出口不是日志，是结构化选择题：四类 UI 信号 + 真阻塞式请示 + 幂等回执 + 投递失败分级 fail-closed | publish 深拷贝→入口生成 signal_id/question_id→七字段+分形 payload 校验→幂等去重→落账 U1→非阻塞投递；ask_user 真阻塞(Event.wait，默认 300s 超时降级 deferred/SUBMISSION_PENDING_TIMEOUT)；resolve 彻底幂等空操作(无匹配/已 resolve 零副作用不写 U1)；四类 question_card/awaiting_human/notification/governance_status 对应契约 2.0.0。 | 治理不往你屏幕上倒日志，它只给你一道能点、能回执、不会重复打扰的选择题。 | keep | 补充 |
| **S07** | L4 | 人类控制面二次切分（X5 + X4 规划锻造） | 把一份全局规划落成人类能直接指挥的 3–5 个终端：每面一个 leader + 锚点篮子，照着开终端并行驱动一群 agent | X4(kongming) 把任务拉进规划态，按规划五问/九步产出四锚到 .eureka/specs/<task>/，以 L0–L2 分级防流程膨胀；X5(zhongda) 在全局规划完成后二次切分成 3–5 个语义面/可观察窗，产出一页人类控制面 md（60 秒内可照着开终端+做选择）与每面派生的锚点篮子（索引 + 面锚点包，与 md 同源），阶段边界用断面四产物闭合。 | 它把一份厚厚的规划，折成 5 个你能亲手指挥的窗口——你开终端，它调集群。 | keep | 补充 |

---

## 三、逐条证据指针

> 格式：`路径:行`；`line=null` 为工件/目录/节引用。改写/新增条目证据已重新核验。

### T1 理论级 / 架构级

#### H01 独立治理层 Eukaryon（keep）
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:117` — Eukaryon = 以治理事件日志为脊梁、以三支柱（连续性 / 权力治理 / 独立评测）为组织框架、以控制面（非旁路）为架构形态、以混合执行模型为执行骨架的治理运行时
- `理论基础/从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界/CN/sections/00_abstract.tex:8` — 更深一层：治理的进步无法来自自动优化……治理不是能力的枷锁，而是释放LLM智能潜力的结构性前提。
- `EVALUATION.md:44` — Eukaryon 的三支柱是连续性、权力治理、独立评测；其中状态与权力不可互代
- `AGENTS.md` — §〇 理论锚链：离散本质 thesis / Eukaryon 中间治理层 / 13 条件

#### H02 治理=环境约束而非过滤器（Madoka）（keep）
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:195` — Madoka System = 确定性代码治理系统。它是治理层的环境约束，不是 agent 需要穿越的关卡
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:208` — agent 不主动调用 Madoka…它只是在治理层的环境约束中运行——正如你感知不到重力
- `EVALUATION.md:44` — Madoka 是覆盖 Eureka 与 chatbox 差异总和的上位抽象；确定性策略编译与治理派发只是它的治理子部分
- `AGENTS.md` — §5.4 核心抽象：Madoka（eureka 模式抽象）

#### H03 三支柱 + 状态-权力不可互代（keep）
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:142` — 三支柱表：连续性 / 权力治理 / 独立评测，各自对抗的长程失败（L142-146）
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:334` — 治理域的判定与阻断 = 四域各自独立；论文 Prop 6.1：状态/契约/评测/受保护四域不可互代
- `EVALUATION.md:44` — 状态与权力不可互代；检查点状态的写入权本身又属于权力边界

#### H04 13 条件 HC/SC/EC 编码体系（keep）
- `理论基础/AC技术报告/CN/sections/04_design.tex:32` — HC（硬断裂条件）：HC-1（目的闭合）、HC-2（检查点分解）、HC-3（状态传递）
- `理论基础/AC技术报告/CN/sections/04_design.tex:33` — SC（软条件）SC-1价值闭合/SC-2顺序约束/SC-3未闭合标记
- `理论基础/AC技术报告/CN/sections/03_ac_definition.tex:47` — 契约连续性：跨检查点的不可变约束不能被执行过程的便利性侵蚀……
- `.opencode/rules/rules-0.md:4` — condition_mapping: HC-1/HC-2/HC-3/SC-1/SC-2/SC-3/EC-1/EC-2/EC-3/EC-4/EC-5/EC-6/EC-7

#### H05 GN-004 无知之幕独立审查 + T1/T2/T3（keep）
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:439` — GN-004 的隔离是"身份与产出隔离"，不是"能力阉割"：
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:521` — GN-004 强制触发检测 T1/T2/T3；U5 直接观测 agent 输出流拉起
- `EVALUATION.md:52` — GN-004 的独立性来自身份、审查上下文、权限和产出责任的分离，不要求更换底座模型

#### H06 三族分工 + 提交-验证-接受 + 三层权限管线（keep）
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:193` — 三个治理系统/族：Madoka / Geass / Homura / GN-004 的定义
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:424` — 三层权限管线（长程论文 Ch6 L141-L151）：工具可见性 / 权限审批 / 执行隔离（L424-430）
- `.trae/specs/工程目录拓扑.md:88` — 三族架构相同、治理配置不同；配置位与写入权约束

#### H07 双原核四平面运行时架构（rewrite）
- `.eureka/specs/eureka-prokaryon/spec.md:134` — 架构基线：双原核四平面（L134-149）——执行面 / 真相热面 / 真相冷面 / 读模型
- `.eureka/specs/eureka-prokaryon/spec.md:136` — 四平面是工程推论，不是论文四层
- `modules/模块i_EurekaProkaryon/A0_ARCH_PACKAGE.md:25` — 四平面最小切片：执行面(AEP) / 真相热面 / 真相冷面(N/A) / 读模型（L25-30）
- `modules/模块i_EurekaProkaryon/contracts/architecture_contract@0.md:10` — 四平面一句话定义：执行面只发事实、不写裁决/终态/闭合；热面单写 append-only；冷面异步不阻塞；读模型只读可重建（L10-15）
- `modules/模块i_EurekaProkaryon/aep/pool.py:546` — _spawn_shards_concurrent：执行面 AEP 并发分片；spawn_timings_ms 可观测
- `modules/模块i_EurekaProkaryon/event/store.py:66` — 真相热面 fencing 错误码 EUREKA_FENCING_STALE / EUREKA_LEASE_HELD；fencing_token NOT NULL 见 event/ddl.sql:8

#### H18 AC 范式（锚点契约人机协同）（keep）
- `理论基础/AC技术报告/CN/sections/03_ac_definition.tex:4` — AC=锚点契约式人机协同工程范式；锚点承担状态，契约承担约束
- `理论基础/AC技术报告/CN/sections/03_ac_definition.tex:47` — 契约连续性：跨检查点的不可变约束不能被执行过程的便利性侵蚀……（L47-49 三类结构边界）
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:938` — 本文档每个关键设计均可追溯到三篇论文的具体章节：

#### H19 双通道机测 + test_entry_adapter 唯一入口（keep）
- `AGENTS.md` — §4.10 通道 A 过饱和机械化 L0–L5；L6 不做；三硬约束
- `AGENTS.md` — §4.13 通道 B MDLT；双通道闸门；四判定值冻结；唯一入口
- `test_reports/_harness/test_entry_adapter.py` — 唯一入口，可执行时间墙/资源门/证据契约
- `.opencode/rules/rules-MDLT.md` — 义务层：四阶段 P0–P3、manifest 字段、时间墙

#### H20 锚点体系四级 + current-note G2（keep）
- `AGENTS.md` — §4.3 锚点体系四级：永久规范性/永久结构性/当前执行性/实现工艺
- `current-note.md:4` — status_now: "2026-12-03 断面：f29 W6 + f44-runtime-bundle 均已 program-level 收口（不宣称技术全绿/打包完成）……"
- `current-note.md:295` — 1. 做到哪里：f29 W6（工程仓穿透/初始化/热加载）program-level 收口：FC11/FC12/FC14 PASS……
- `.opencode/rules/rules-5.md` — 任务四锚 + 重入闸门 + current-note G2

#### H21 元纪律 lelouch + 委派契约 + 跨支线协同 + 红队（keep）
- `.opencode/skills/G0-zero-mask-meta-discipline-ritual/SKILL.md` — 元纪律：独立核对自建产物（SKILL 正文 L14/L49）
- `.opencode/rules/rules-7-b.md:44` — 二、拓扑前提与两句判据（信息集：预期子任务/依赖与可并行性/共享资源与写面/未知与风险/预期工作量）
- `.opencode/rules/rules-7-b.md` — K1 抽象原则；拓扑五要点；§十二 元纪律
- `.opencode/rules/rules-7-a.md` — 委派契约七项；task_id；失败处理
- `.opencode/skills/popper-sword/SKILL.md` — 对抗性验证、红先证、假闭合诱导

#### S01 形式化锚点契约（Homura-s-gun，模块13）（keep）
- `modules/模块13_Homura-s-gun锚点契约/core/INTERFACES.md:24` — 共享类型 L24-31（AnchorLeaf / StateVector(intact,valid,complete,settled) / CapabilityToken / RollbackEpoch / ValidUntil）+ 协议 L33-43
- `modules/模块13_Homura-s-gun锚点契约/validators/README.md:3` — Mechanical legality checker … Local only, no network, no LLM. It does not judge semantic truth and never produces SUPPORTED.
- `modules/模块13_Homura-s-gun锚点契约/validators/README.md:68` — L-01..L-08 机械规则 + 归档豁免边界（naked L68-88）
- `EVALUATION.md:66` — 模块13 的 validator 机械检查结构、scope 和证据引用，但不判语义真值

#### S06 锚点净化方法（anchor-purification）（keep）
- `.opencode/skills/anchor-purification/SKILL.md:3` — 量化判断值不值得净化 + 保守/激进档 + 改前快照/归档路由 + 结构收敛/历史中枢
- `current-note.md:498` — C4 锚点净化后续：三波已闭合（current-note −75.5% / AGENTS 状态段 / 任务族折叠 14 族 53 件 sha 全对账）
- `ANCHORSHISTORY.md:27` — 锚点折叠台账（第1+第2a+第3）：14 类 / 53 件文档 / 52 指针桩；2026-11-24 Wave3 批1/batch2a/批3

### T2 产品性能

#### H09 delta-sink 流式投影（keep）
- `modules/模块i_EurekaProkaryon/session/execution.py:145` — delta_sink 三段式投影 part.text.started → part.text.delta → part.text.ended
- `modules/模块i_EurekaProkaryon/session/execution.py:148` — ENV_DELTA_SINK = EUREKA_DELTA_SINK
- `current-note.md:616` — 结果：首可见 核思考 ~0.84s / GUI 思考首现 cold p50 ~0.9–1.9s、warm ~1.55s；答案正文首字 ~1.4–2.8s = 模型 reasoning 约束。

#### H22 幂等对账 + 可恢复性（keep）
- `AGENTS.md` — §4.14 cherry↔核三方证据通道；K2C 应为 0；非 0 必须逐条归因
- `current-note.md:462` — B9 租约心跳修复：长阻塞 42.2s→completed、lease_expired=0
- `EVALUATION.md:62` — 三类账语义分离，避免都叫日志丢掉权威来源

#### H23 多开并行纪律 + 资源护栏 + 孤儿根因治理（keep）
- `AGENTS.md` — §4.15 offset 谱系、OFFSET_REGISTRY、真阻塞口径、默认并行
- `AGENTS.md` — §4.16 七条硬约束：spawn 资源门/RSS/deadline/收尾即清/崩溃即停
- `test_reports/instances/OFFSET_REGISTRY.md:3` — 运行期事实面 = test_reports/runtime_ports*.json + 实际监听 owner，冲突时以事实面为准
- `current-note.md:94` — aep shard 孤儿根因=普通 Popen 无 Job/进程组；Job Object + 死父扫描根治；真核强杀 7/7 shard 随死

#### H24 性能基线（prewarm / R18 / 首可见）（keep）
- `current-note.md:58` — MDLT 正式案卷（第六波）：prewarm_timing v1.0.0 冷机 3/3 PASS——total p50 6818ms、kernel p50 6802、bridge p50 4836（L58-59）
- `current-note.md:4` — status_now: 2026-12-03 断面……f43 n=21 p50 6.75s/p95 9.05s（n=100 p50 2.35s/p95 2.64s）……
- `test_reports/r18/R18_REPORT.md:7` — root-stop（R18_FIX_ROOT, n=21）：修复后 811.4 / 976.0（p50/p95, ms），mean 823.2，verdict PASS，product_anomaly_n=0
- `test_reports/r18/R18_REPORT.md:11` — child-stop（n=21）：p50 209.8 / p95 2049.1（ms）；verdict FAIL(p95>300)（尾部回归）
- `current-note.md:616` — 结果：首可见 核思考 ~0.84s……答案正文首字 ~1.4–2.8s = 模型 reasoning 约束（L616）。

### T3 功能 / 智能

#### H10 per-session 根 + 逐轮热加载（keep）
- `current-note.md:225` — execution.py turn 开始一次装配，tool 循环不重建；prompt_assembly 指纹含 rules + SKILL.md path/mtime/size
- `current-note.md:338` — 修复（核侧自组装）：新增 session/prompt_assembly.py（system=…→<available_skills>）、session/skills.py；builtin_tools 增 skill 工具。
- `current-note.md:394` — f29 W6-A 工程仓穿透：repo_root、双根、同会话切仓下一轮换根

#### H11 U0 唯一碰核 + 桥/SSE 透明代理（keep）
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:308` — 只有 U0 碰核。核的任何变动，波及面止于 U0。（L308-310 三条低耦合规则）
- `AGENTS.md` — §4.4 U0 经核 HTTP API 接入：GET /event、POST /session、prompt、status
- `AGENTS.md` — §4.15 桥容量单点定义 worker 24 / SSE 48 / HTTP 32 / backlog 128

#### H13 集群树可视化（模块12）（keep）
- `modules/模块12_集群树可视化/R0_CONTRACT.md:18` — ## 2. VM v2 字段（冻结名，nullable 语义显式）；无源=null，禁止 0/—伪造（L34 注释）
- `modules/模块12_集群树可视化/R0_CONTRACT.md:48` — Host port（渲染层内部，不升 public）；domain 不读 cherry store
- `EVALUATION.md:66` — 模块12 通过 Host Port 消费 Cherry 状态，而不让其 domain 反向依赖 Cherry store

#### H14 IDE 协同面（模块8）（keep）
- `.trae/specs/工程目录拓扑.md:48` — 模块8：IDE 面板全部前端资产，独立 vite 库模式构建；monaco/xterm 随本模块
- `.trae/specs/工程目录拓扑.md:115` — react/react-dom externalize 防双实例；仅 dist + vite alias 薄挂点
- `AGENTS.md` — §4.2 T14.5 资产归属：eureka 前端 UI 资产归属模块8_IDE协同面

#### H15 TUI 终端面（模块16）（keep）
- `current-note.md:500` — 模块16 Rust 单文件，release exe，cargo test 327 passed，surface_protocol 1.0.0
- `current-note.md:588` — 安装版点 TUI → 独立 BrowserWindow + xterm.js + node-pty/ConPTY，不弹旧 conhost
- `.trae/specs/工程目录拓扑.md:81` — 模块16 Rust 单文件全保真终端；src/{bridge,ui,surface,decision,glue}

#### H16 黑盒真相感知（模块10）（keep）
- `modules/模块10_黑盒真相感知/AGENTS.md:12` — 核心红线 I1 一像素一真相 / I2 动即真动 / I3 未知即未知 / I4 三面词表一致 / I5 通路不可伪造
- `modules/模块10_黑盒真相感知/AGENTS.md:45` — shared/ 零 Electron、零 Node 特有 API（node:fs/node:path/process/Buffer 等均禁）；双向 depDag 断言；反向 allowlist（L44-47）
- `modules/模块10_黑盒真相感知/AGENTS.md:62` — 黑盒不得进关键路径；不新增 fs watcher

#### S05 状态投影引擎（U2）（keep）
- `modules/模块2_状态投影引擎/u2_state_projection.py:2` — U2 状态投影引擎——投影器注册表 + 状态断面投影 + rebuild_history（从 U1 回放重建）
- `modules/模块2_状态投影引擎/u2_checkpoint_detection.py:2` — U2 checkpoint 边界显式检测（B2）：spec_plan_start / plan_step_complete
- `modules/模块2_状态投影引擎/test_u2_b3b5.py:2` — U2 三值闭合判定（B3）+ 三段交接校验（B5）自测
- `modules/模块2_状态投影引擎/test_u2_write_before_decision.py:2` — test_u2_write_before_decision.py：写前判定（write-before-decision）测试面

#### C01 崔判官系统（CUI）：后台机械化治理与受守卫回滚（add）
- `modules/模块14_崔判官系统/README.md:10` — 默认运行：start_dev 默认拉起 u0_cui_producer --arm F1-v2 --f1-arch b4（fail-closed S0 / 可观测文件见 L10-14）
- `EVALUATION.md:70` — CUI 围绕写入观测、检查点生产、校验、保留和受守卫的回滚；五固定时点不可被稀疏预算移除
- `current-note.md:597` — F1-v2 默认开（Hawkes + Tier-1 剪枝 + 有界 H=3、固定点不减、fail-closed 回 S0）；GUI/TUI 撤销统一：TUI /undo、Revert 已改接 cui

### T4 交互友好 / 降低人机摩擦

#### H12 用户交互友好：成熟聊天客户端形态（rewrite）
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:888` — Cherry 1.9.13（表现层基底）：运行时绑定改造 ~240 行；流适配零改动
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:897` — EC-7 结构化请示渲染已就绪：ToolPermissionRequestCard + AskUserQuestionCard
- `README.md:3` — 表现层基于 Cherry 1.9.13 定向改造

#### H17 长程状态的全局感知（锚点星轨）（rewrite）
- `modules/模块13_Homura-s-gun锚点契约/ui/README.md:1` — Homura-s-gun · 全局进展锚点星轨图（只读投影，不写公共契约/锚点状态）
- `modules/模块13_Homura-s-gun锚点契约/views/constellation.py:1` — H-09 · Constellation projection (default gem view, graph-ready). Clusters are stars, anchors are gems: color = state severity, impact = member count, brightness = coverage（H-08 core.fold 提供集合，本模块不重算）
- `current-note.md:100` — 星轨 chatbox 托管修复：HSG 服务链路（锚点星轨入口）

#### S02 治理档位：贤者 / 指挥 / 疯狂（keep）
- `modules/模块7_档位配置器/u7_mode_configurator.py:21` — f26-Q1 语义：治理在岗(review_court_active) ≠ 人类批准，二者正交；狂奔档 decision_source=preauthorized ≠ 人类批准；review_court_active 仍 True（L21-28）
- `modules/模块7_档位配置器/u7_mode_configurator.py:52` — DISPLAY_TO_PRESET：贤者→常规档 / 指挥→指挥档 / 疯狂→狂奔档（L52-65）
- `.trae/specs/工程目录拓扑.md:114` — U7：常规/狂奔、行动/工作台正交配置；狂奔 = 治理权委托非治理关闭

#### S03 机向人信号协议（U6 人机信号网关，EC-6/EC-7）（keep）
- `modules/模块6_人机信号网关/u6_human_signal_gateway.py:2` — EC-6/EC-7 信号唯一出口 + 四类 UI 信号（question_card / awaiting_human / notification / governance_status）
- `modules/模块6_人机信号网关/u6_human_signal_gateway.py:24` — ask_user 真阻塞（Event.wait timeout，默认 300s；超时降级）；resolve 幂等路由（L24-33）
- `modules/模块6_人机信号网关/u6_human_signal_gateway.py:52` — SignalType 四类枚举 + 契约 2.0.0（L52-67）

#### S07 人类控制面二次切分（X5 + X4 规划锻造）（keep）
- `.opencode/skills/X4-kongming-spec-forge/SKILL.md:3` — 规划五问/九步/四锚，L0-L2 分级防流程膨胀
- `.opencode/skills/X5-zhongda-control-surface/SKILL.md:3` — 全局规划二次切分为 3-5 个人类可观察控制面 + 每面锚点篮子 + 阶段断面闭合
- `.eureka/specs/F702-kernel-potential-release/zhongda/` — zhongda/ 下 01-gate-preflight…05-acceptance-release + F702-control-surface.md；含 face-spec/face-topology/face-tasks

---

## 四、校准说明（7 条反馈 → 落实）

| # | 人类反馈 | 落实结果 |
|---|---|---|
| 1 | Prokaryon 价值不能写成『从 opencode 切换』 | H07 改写为『双原核四平面』：执行面/真相热面/真相冷面/读模型；双核=能力核 Prokaryon+治理核 Eukaryon；标注『四平面是工程推论，非论文四层』 |
| 2 | #8 事件账本+lease/fencing 疑似旧物 | **并入 H07**（作为真相热面+执行面实现细节），不单列；不再作为独立亮点 |
| 3 | #28 本地模型运行时不算亮点 | **移除 S04**，降为『附录 A · 工程细节』；不作亮点 |
| 4 | #12 Cherry 定向改造本末倒置 | H12 改写为『用户交互友好』：成熟客户端形态、低迁移成本、低摩擦；Cherry 仅载体 |
| 5 | #5 锚点星轨不应只说可视化 | H17 改写为『让人类以合理方式感知全局』：可见性/可理解性，而非画图 |
| 6 | 崔判官应单独列出 | **新增 C01 崔判官系统（CUI）**，与锚点星轨分离 |
| 7 | 追加 T1–T4 类型正交维度 | 每条打 `type` 标签；产出 4×5 矩阵（§一）；`highlights_v2.json` schema 增 `type`/`change`/`change_reason` |

> 逐条证据见 `CALIBRATION.md`。

---

## 五、变更日志（原 31 → V2 30）

- **合并**：H08 事件账本+lease/fencing → 并入 H07（`change=merge`）。
- **删除**：S04 本地模型运行时 → 附录 A 工程细节（`change=remove`）。
- **改写**：H07（双原核四平面）、H12（用户交互友好）、H17（全局感知）；`change=rewrite`。
- **新增**：C01 崔判官系统（CUI）；`change=add`。
- **保持**：其余 26 条 `change=keep`。

---

## 六、当前不可判定 / 存疑清单

| # | 项 / 边界 |
|---|---|
| 1 | Q1 打包/安装版：F44-E 设计完成执行 defer；packaged 真机 live BLOCKED，不能把 dev 活测当打包交付。 |
| 2 | Q2 真实模型对 rules/skill 的服从与工具选择：MDLT 模型侧多为确定性 fake 上游，未验证真实模型行为。 |
| 3 | Q3 f29 FC13 初始化 UI 活测：无隔离可注入 dev，BLOCKED，并入 F44-O。 |
| 4 | Q4 R18 child p95 2049.1ms > 300ms = FAIL，尾部未收敛；root 改善不代表 child。 |
| 5 | Q5 HSG / H-14f 人类签收未发生；F35/G20 无关闭记录。 |
| 6 | Q6 W1-β 定义/验收入口：current-note 与 spec 均无定义（C-13 断链）。 |
| 7 | Q7 目标机 benchmark（i5-8265U / E3-1230 v3）未做；性能结论仅限本机口径。 |
| 8 | Q8 黑盒 HSG/CUI 探针待 s0601（public/schema/blackbox 冻结契约变更）。 |
| 9 | Q9 15min 守卫窗为受控 provider 边界；真实模型 1200s 静默命令拒跑属模型策略，不是产品绿。 |
| 10 | Q10 热加载 live 只测 rule 未测新增 skill；证据缺口待补或收窄判据。 |
| 11 | Q11 13 条件运行时落地覆盖率仅抽样取证，未逐条机械强制验证。 |
| 12 | Q12 Popper-sword/M4 等方法论的效果为有界主张，需对照实验回答，不能凭存在即宣称有效。 |
| 13 | QS1 打包/安装版：F44-E defer，packaged 真机 live BLOCKED；S04 本地模型为 dev 隔离 live，不等同安装版交付。 |
| 14 | QS2 模块13 正式化：S01 的 Merkle/状态向量/令牌契约有实现与机械校验器，但『每条 claim 的语义真值』不在校验器职责内（分权设计，不是缺陷）。 |
| 15 | QS3 档位：S02 三档语义已冻结（f26-Q1）并有代码；人类 Cherry UI live 级联验收仍未发生（见 current-note 未闭合）。 |
| 16 | QS4 信号网关：S03 幂等/阻塞/失败分级有代码与阶段测试；真实 UI 回执链路的端到端人类验收仍属未闭合面。 |
| 17 | QS5 锚点净化：S06 三波程序级闭合；『值不值得净化』的量化判定仍是方法而非自动阈值。 |
| 18 | QS6 控制面切分：S07 有 F702 zhongda 实例，但 X4/X5 是方法论 skill，不是运行时保证。 |
| 19 | QV1 双原核四平面是工程推论，不是三篇论文已论证的四层；不得在宣发中写成论文结论。 |
| 20 | QV2 真相冷面首轮 A0 为 N/A（只定义异步消费界面）；『异步对账/裁决』的完整实现属后续，四平面是架构基线而非全绿事实。 |
| 21 | QV3 S04 本地模型运行时降为附录工程细节；若需作为能力亮点，须另证其在目标安装版的可用性（F44-E defer）。 |
| 22 | QV4 锚点星轨/CUI 均为只读/后台投影；其『人类观感验收』仍未签收（HSG/H-14f）。 |

> 标注：『已纳入亮点』不表示该能力已全绿或已人类签收；四平面是架构基线（冷面首轮 N/A）。

---

## 七、自检

- **条数**：30（原 31 − 合并 1 − 删除 1 + 新增 1）。
- **层分布**：L1:9 ｜ L2:5 ｜ L3:7 ｜ L4:6 ｜ L5:3。
- **类型分布**：T1:13 ｜ T2:4 ｜ T3:8 ｜ T4:5。
- **无重复标题**：是。**每条 ≥1 证据**：是（证据项 105）。
- **Prokaryon**：已改为双原核四平面，未出现『从 opencode 切换』表述。
- **CUI**：独立成条（C01）。
- **JSON 合法**：`highlights_v2.json` 可 `json.load`。唯一写面 = 本目录。

---

## 附录 A · 工程细节（不作亮点）

- **本地模型运行时（原 S04，f44 F44-A）**：Q3_K_M 本地降级 + CPU/Vulkan + `eureka-local` + 降级横幅 + `degraded=true` 审计。人类判定：不算亮点，只是『不让人一拿到就被告知阻断』的小巧思；保留为工程细节。证据：`current-note.md:4` / `:434` / `:437`。
- **守护进程 / Job Object（原 H07 附带）**：仅系统鲁棒性设计的一部分，不作亮点主体。
