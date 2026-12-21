# Eureka Agent 核心亮点调研 · 定稿（Q1 最终）

> 调研截止日：2026-12-05。性质：**只读调研定稿**；未修改任何产品代码/契约/规则/锚点。
> 构成：**原 24 条 + 补充 7 条 = 31 条**（`source=original|supplement`）。原始 24 条已按证据审计修正；补充 7 条经逐条证据核验（见 `INTEGRATION.md`）。
> 唯一权威现状仍为 `current-note.md` 首屏七字段；本文件是宣发支撑目录，不替代状态真相。
> 交付物：本文件 + `highlights_final.json`（结构化）+ `INTEGRATION.md`（7 条纳入决定）+ `CORRECTIONS.md`（原 24 条回填）。

---

## 一、亮点分层图（31 条）

```text
Eureka Agent（带独立治理层的长程实践 Agent 运行时）
│
├─ L1 治理层与理论（9 条）
│      H01 独立治理层 Eukaryon
│      H02 治理=环境约束而非过滤器（Madoka）
│      H03 三支柱 + 状态-权力不可互代
│      H04 13 条件 HC/SC/EC 编码体系
│      H05 GN-004 无知之幕独立审查 + T1/T2/T3
│      H06 三族分工 + 提交-验证-接受 + 三层权限管线
│    ★ S01 形式化锚点契约（Homura-s-gun，模块13）
│    ★ S02 治理档位：贤者 / 指挥 / 疯狂
│    ★ S03 机向人信号协议（U6 人机信号网关，EC-6/EC-7）
├─ L2 自建核与运行时（7 条）
│      H07 Prokaryon clean-room 自建核（AEP + Job Object）
│      H08 事件账本 + lease/fencing + 可重建读模型
│      H09 delta-sink 流式投影
│      H10 per-session 根 + 逐轮热加载
│      H11 U0 唯一碰核 + 桥/SSE 透明代理
│    ★ S04 本地模型运行时（f44 F44-A）
│    ★ S05 状态投影引擎（U2）
├─ L3 表现层与交互（6 条）
│      H12 Cherry 1.9.13 定向改造
│      H13 集群树可视化（模块12）
│      H14 IDE 协同面（模块8）
│      H15 TUI 终端面（模块16）
│      H16 黑盒真相感知（模块10）
│      H17 锚点星轨 + 崔判官 CUI
├─ L4 工程方法论与测试体系（6 条）
│      H18 AC 范式（锚点契约人机协同）
│      H19 双通道机测 + test_entry_adapter 唯一入口
│      H20 锚点体系四级 + current-note G2
│      H21 元纪律 lelouch + 委派契约 + 跨支线协同 + 红队
│    ★ S06 锚点净化方法（anchor-purification）
│    ★ S07 人类控制面二次切分（X5 + X4 规划锻造）
├─ L5 长程实践工艺（3 条）
│      H22 幂等对账 + 可恢复性
│      H23 多开并行纪律 + 资源护栏 + 孤儿根因治理
│      H24 性能基线（prewarm / R18 / 首可见）
```

> ★ = 补充条（本轮新增 7 条）；其余为原 24 条。分层定义：L1 治理层与理论 / L2 自建核与运行时 / L3 表现层与交互 / L4 工程方法论与测试体系 / L5 长程实践工艺。

---

## 二、亮点详表（31 条）

> 字段：标题｜一句话价值｜核心理论/设计思想｜宣发钩子｜来源。证据指针见 §三。

### L1 治理层与理论（9 条）

| # | 标题 | 一句话价值 | 核心理论 / 设计思想 | 宣发钩子 | 来源 |
|---|---|---|---|---|---|
| **H01** | 独立治理层 Eukaryon | 把裁判权从执行者手里物理剥离，agent 不是自己行为的裁判 | 长程论文离散本质 thesis：长程是一串会被中断/遗忘/偏航的离散断面；能力层 Prokaryon 已高度收敛无差异化，治理层 Eukaryon 才是唯一不可替代的差异化层。 | 它不是更强的 agent，而是给 agent 装了一套独立司法系统。 | 原 |
| **H02** | 治理=环境约束而非过滤器（Madoka） | agent 不调用/穿越治理，只在其约束中运行 | Madoka = 罩着 eureka 的一切的抽象层 = eureka 相对 chatbox 的差异总和；确定性策略编译只是其治理子部分。Madoka 类比物理定律：agent 被约束但不与它交互。 | 治理不是 agent 要过的关卡，而是 agent 头顶的物理定律。 | 原 |
| **H03** | 三支柱 + 状态-权力不可互代 | 连续性 / 权力治理 / 独立评测各自独立闭环 | 三支柱分别对抗遗忘断裂/滥权堆积/自我认证；长程论文 Prop 6.1 证明状态与权力不可互代，故四治理域各自持判定与阻断，只在权限声明编译处收敛到 Madoka。 | 记忆、权力、审查——三件事不能互相代理，就像不能用一个法官同时当运动员。 | 原 |
| **H04** | 13 条件 HC/SC/EC 编码体系 | 把长程到底缺什么拆成可执行、可审查的条件 | AC 技术报告：HC-1 目的闭合 / HC-2 检查点分解 / HC-3 状态传递；SC-1 价值闭合 / SC-2 顺序约束 / SC-3 未闭合标记；EC-1~7 工程补偿。把长程理论落成可机械核查结构的编码契约。 | 把长程会崩拆成 13 个可复算的检查项，而不是一句口号。 | 原 |
| **H05** | GN-004 无知之幕独立审查 + T1/T2/T3 | 执行者自称完成，独立审查者看不到它是谁，也能判没做完并拦停 | GN-004 隔离=身份/上下文/产出隔离，不是能力阉割；T1计划审查/T2关键检查点/T3交付前闭合三类强制触发由 U5 观测输出流拉起，agent 感知不到阈值。它只提供观察与反馈，不发放通过。 | 它会审查你，但它连是你在交作业都不知道——这才是公平。 | 原 |
| **H06** | 三族分工 + 提交-验证-接受 + 三层权限管线 | 写契约、写状态、独立审查三权分立 | Geass(契约)/Homura(状态)/GN-004(审查)架构相同(都是 subagent)、治理配置不同，非三套代码。核心不变量：执行者只能提交产出，无权自写主状态；写入权归治理运行时，判定权归独立 agent。三层权限管线=工具可见性/审批/执行隔离。 | 写契约的、写状态的、审你的，是三拨人——而且都管不到彼此的权限。 | 原 |
| **S01** | 形式化锚点契约（Homura-s-gun，模块13） | 把『做到哪了』从散文升级为带 Merkle 承诺、状态向量折叠、能力令牌、回滚纪元的正式契约，且由不判语义的机械校验器兜底 | AnchorLeaf 内容寻址 + StateVector(intact/valid/complete/settled) join/fold + MerkleDAG 统一根算法 + CapabilityToken(可委托/可撤销/quorum) + RollbackEpoch(回滚把受影响 claim 置 UNKNOWN、新 generation+supersedes) + ValidUntil(seq/time/dependency)。校验器只查机制合法性、不判语义真值、永不产出 SUPPORTED。 | 它不只记得你做到哪，还能证明这一步没被改过、能定位谁动了哪一步、能一键撤销并留下新世代。 | 补充★ |
| **S02** | 治理档位：贤者 / 指挥 / 疯狂 | 三档正交配置，最激进的『疯狂』不是关掉治理，而是把决策权换成人类预授权，治理法庭仍全程在岗 | f26-Q1 冻结语义：治理在岗(review_court_active) ≠ 人类批准，二者正交；常规/指挥档 decision_source=human_approved / human_approval_required=True；狂奔档 decision_source=preauthorized（人类预授权，语义上不等于人类批准）、human_approval_required=False，且 review_court_active 仍为 True；配置缺失时按保守方向归一。 | 贤者、指挥、疯狂——哪怕调到最野，治理也没被拔掉，只是把签字权提前给了你。 | 补充★ |
| **S03** | 机向人信号协议（U6 人机信号网关，EC-6/EC-7） | 治理的唯一出口不是日志，是结构化选择题：四类 UI 信号 + 真阻塞式请示 + 幂等回执 + 投递失败分级 fail-closed | publish 深拷贝→入口生成 signal_id/question_id→七字段+分形 payload 校验→幂等去重→落账 U1→非阻塞投递；ask_user 真阻塞(Event.wait，默认 300s 超时降级 deferred/SUBMISSION_PENDING_TIMEOUT)；resolve 彻底幂等空操作(无匹配/已 resolve 零副作用不写 U1)；四类 question_card/awaiting_human/notification/governance_status 对应契约 2.0.0。 | 治理不往你屏幕上倒日志，它只给你一道能点、能回执、不会重复打扰的选择题。 | 补充★ |

### L2 自建核与运行时（7 条）

| # | 标题 | 一句话价值 | 核心理论 / 设计思想 | 宣发钩子 | 来源 |
|---|---|---|---|---|---|
| **H07** | Prokaryon clean-room 自建核（AEP + Job Object） | 默认核从 OpenCode 载体切换到自建核，带执行分片池且无孤儿 | F701：从 legacy OpenCode carrier 演进到默认自建 Prokaryon，保留兼容接口。核不是 HTTP 转发层：7 shard 并发 spawn、资源门、失败 shutdown、spawn_timings_ms 可观测；Job Object KILL_ON_JOB_CLOSE 保证核被强杀时分片随死。 | 它有自己的心脏——而且心脏停跳时，所有泵一起停，不会漏血。 | 原 |
| **H08** | 事件账本 + lease/fencing + 可重建读模型 | 执行事实可回放、会话租约防脑裂、状态可从事件重建 | Prokaryon 事件账本回答执行中发生了什么；fencing_token 去重冲突 + LEASE_HELD/FENCING_STALE；readmodel 从事件投影可重建只读视图。与 U1 治理事件语义分离，不混称日志。 | 事实账、治理账、运行核——三本账各记各的，谁也篡改不了谁。 | 原 |
| **H09** | delta-sink 流式投影 | 首个可见 token 从整段生成后 dump 变成约 0.84s 流出 | 核侧 EUREKA_DELTA_SINK 把一次生成投影为 part.text.started → delta* → ended；修复 delta flush 120→20ms、reasoning 帧映射、per-turn system 装配缓存 42.5→5ms。 | 别人等一整段答案，它在你读第一个字时就已经在写第二个字。 | 原 |
| **H10** | per-session 根 + 逐轮热加载 | 同一会话可切工程仓；rules/skills 下一回合自动生效，回合内不变 | f29 W6：Cherry workdir = 会话可访问路径 → 核 SessionState.repo_root → prompt_assembly 双根；指纹含 rules + **/SKILL.md 的 path/mtime/size，下轮重算。体现回合内稳定、跨回合可热更的边界。 | 改一条规则，不用重启；下一句话它就换了脑子。 | 原 |
| **H11** | U0 唯一碰核 + 桥/SSE 透明代理 | 核 API 变动只波及一处；桥做透明翻译而非业务真相 | U0 是唯一允许碰核的 Unit，核 V2 重构风险收敛到一处。桥是透明代理（工具帧重映射、SSE 池、healthz counters），不持有业务真相；容量参数单点定义。 | 换发动机只拆一个舱门，不用把整台车拆了。 | 原 |
| **S04** | 本地模型运行时（f44 F44-A） | 没有网络和 API key，eureka 也能跑：Q3_K_M 本地降级 + CPU/Vulkan live + eureka-local 兜底 + 降级横幅 + degraded 审计 | F44-A 本地模型运行时（Q3_K_M ≈1.41GB，三后端 cpu/cuda/vulkan，GPU 优先 CUDA→Vulkan→CPU）；无标准 provider 时注入 eureka-local，全局 ModelFallbackBanner 提示降级；工具 degraded=true 审计记录 best-effort 全开仅警告；FC1 独立复跑 49+18、CPU 53.14 t/s。 | 断网、没 key，它照样能干活——只是会老实告诉你『我现在是降级模式』。 | 补充★ |
| **S05** | 状态投影引擎（U2） | 把治理事件投影成『做到哪了』的语义状态，并提供 checkpoint 边界形式化检测与从 U1 回放重建 | StateProjectionProjector 把 GovernanceEvent 投影为 checkpoint 状态(id/status/evidence_ref/handover_sections)，落 stage_seam_contract.schema.json；rebuild_history 从 U1 回放重建；detect_spec_plan_start / detect_plan_step_complete 把『开始规划/完成第 N 步』识别为形式化 checkpoint 边界；三值闭合校验 + 写前判定作为独立测试面。 | 它读的不是聊天记录，而是一条条治理事实——然后告诉你，现在到底站在哪一步。 | 补充★ |

### L3 表现层与交互（6 条）

| # | 标题 | 一句话价值 | 核心理论 / 设计思想 | 宣发钩子 | 来源 |
|---|---|---|---|---|---|
| **H12** | Cherry 1.9.13 定向改造 | 约 240 行运行时绑定把成熟聊天客户端变成治理运行时前端 | 表现层基底=Cherry 1.9.13，EurekaAgentService 实现 AgentServiceInterface + SessionMessageService registry 化；流适配零改动；EC-7 结构化请示渲染现成可用。 | 不是重写一个 IDE，而是用 240 行把成熟客户端接上自己的大脑。 | 原 |
| **H13** | 集群树可视化（模块12） | 多级 subagent 委派变成可看、可终止、可留言的树 | 模块12 @eureka/cluster-tree 经 Host Port 消费 Cherry 状态，domain 不反向 import @renderer；VM v2 字段 nullable 显式（无源=null，禁止 0/—伪造）；治理族 subagent 一律 turnKind=governance-continuation。 | 一群 agent 在干活，你能像看族谱一样看清谁生谁、谁卡住。 | 原 |
| **H14** | IDE 协同面（模块8） | 编辑器/diff/文件树/终端/状态条独立成库，monaco/xterm 不污染基底 | 模块8 @eureka/ide-panel 独立 vite 库模式构建，react/react-dom externalize 防双实例；cherry 渲染层仅 vite alias + Dock 入口薄挂点消费 dist。 | 工作台该有的它都有，但主程序一点没被撑胖。 | 原 |
| **H15** | TUI 终端面（模块16） | Rust 单文件全保真终端 + node-pty 零依赖现代终端弹窗 | 模块16 Rust 单文件（对标 opencode TUI 除 eureka GUI 特有外），桥显示投影 + 后端口；安装版点 TUI 弹独立 BrowserWindow（xterm.js + node-pty/ConPTY），不弹旧 conhost，不载整个应用。 | 终端党的尊严：一个零依赖的现代终端，点一下就出来。 | 原 |
| **H16** | 黑盒真相感知（模块10） | 系统的生命体征必须是真相，不是装饰 | 五条红线：I1 一像素一真相 / I2 动即真动 / I3 未知即未知 / I4 三面词表一致 / I5 通路不可伪造；shared 零 Electron/Node，collector 依赖注入，双向 depDag 断言机械化钉死不得进关键路径。 | 它不美化自己——没活就是没活，未知就是未知。 | 原 |
| **H17** | 锚点星轨 + 崔判官 CUI | 长程状态可视化 + 后台稀疏检查点治理/回滚 | 锚点星轨=HSG 服务链路的 UI 表达；崔判官 CUI 围绕写入观测/检查点生产/校验/保留/受守卫回滚，F1-v2 Hawkes 信号 + 有界 H=3 稀疏、固定时点不可减、fail-closed 回 S0；GUI/TUI 撤销统一走 CUI。 | 它记得每一步、也敢撤销每一步——而且知道哪些步不能省。 | 原 |

### L4 工程方法论与测试体系（6 条）

| # | 标题 | 一句话价值 | 核心理论 / 设计思想 | 宣发钩子 | 来源 |
|---|---|---|---|---|---|
| **H18** | AC 范式（锚点契约人机协同） | 把人+LLM+工具当成一个联合有限智能体来组织 | AC 技术报告：对象是 agent 工具环境中的有限智能体协同；三条结构边界=契约连续性/状态连续性/评测独立性。锚点承担跨断面状态，契约承担跨角色不变约束。 | 它不假设模型自觉，而是把做到哪、不能变什么、谁来验外置成文件。 | 原 |
| **H19** | 双通道机测 + test_entry_adapter 唯一入口 | 代码对不对（通道A）+ 真实运行到底发生什么（通道B）双保险 | 通道 A 过饱和机械化（L0–L5，L6 模型行为层不做）；通道 B MDLT 以机器模拟真人注入提示词→端到端行为链→逐环机判为通过标准。一切正式执行经 test_entry_adapter.py，判定值 PASS/FAIL/BLOCKED/UNDECIDABLE 冻结。 | 它不只会跑单测，还会模拟真人把整个系统点一遍，并留下时间墙和证据。 | 原 |
| **H20** | 锚点体系四级 + current-note G2 | 任何时候都能独立确认做到哪、边界在哪、凭什么 | 四级锚点：永久规范性（六稿/论文/AGENTS）/永久结构性（四锚+public契约+拓扑）/当前执行性（current-note七字段+任务四锚）/实现工艺（工艺锚点族）。重入闸门强制读四锚原文；G2 全局锚点同步是全局闭合前置。 | 它有自己的记忆宫殿：哪怕换个人接手，读几个文件就知道现在站哪。 | 原 |
| **H21** | 元纪律 lelouch + 委派契约 + 跨支线协同 + 红队 | 让自己审自己退场：独立核对、先红后绿、协同先落锚点 | 元纪律（G0 lelouch）每节点复问当前拓扑是否仍最优、独立核对自建结论；委派契约 rules-7-a/b 七项写清才派活；跨支线协同 TSL/M4 先落协同锚点再停手协商；popper-sword 以对抗用例诱导假闭合、红先证判据必须能先红。 | 它连我是不是在自欺都设了独立审计——连红队都写成了可复用方法。 | 原 |
| **S06** | 锚点净化方法（anchor-purification） | 让锚点体系长期不腐化：先量化判断值不值得净化、按档位收敛、改前快照+归档路由、任务族结构折叠 | anchor-purification 对越写越长越乱的长寿文档（current-note/spec/AGENTS/README/锚点族）做四件事：①量化判断值不值得净化（不值得也是结论，硬压可能损失大于收益）；②保守/激进档位由人类选定；③动手前强制改前快照 + 归档路由登记；④结构收敛（闭合任务族折叠）+ 历史中枢归置。 | 它的记忆宫殿会自己打扫——先算清值不值得扫，扫之前先留底，扫完把闭掉的故事收进历史馆。 | 补充★ |
| **S07** | 人类控制面二次切分（X5 + X4 规划锻造） | 把一份全局规划落成人类能直接指挥的 3–5 个终端：每面一个 leader + 锚点篮子，照着开终端并行驱动一群 agent | X4(kongming) 把任务拉进规划态，按规划五问/九步产出四锚到 .eureka/specs/<task>/，以 L0–L2 分级防流程膨胀；X5(zhongda) 在全局规划完成后二次切分成 3–5 个语义面/可观察窗，产出一页人类控制面 md（60 秒内可照着开终端+做选择）与每面派生的锚点篮子（索引 + 面锚点包，与 md 同源），阶段边界用断面四产物闭合。 | 它把一份厚厚的规划，折成 5 个你能亲手指挥的窗口——你开终端，它调集群。 | 补充★ |

### L5 长程实践工艺（3 条）

| # | 标题 | 一句话价值 | 核心理论 / 设计思想 | 宣发钩子 | 来源 |
|---|---|---|---|---|---|
| **H22** | 幂等对账 + 可恢复性 | 后台跑了但界面没出现能用三通道 python 探针当场判 | cherry↔核幂等对账（核真值/blackbox 会话环/cherry 登记簿），K2C 应为 0、非 0 必须逐条归因；lease 心跳修复使长阻塞 turn 42s 不被误回收。 | 界面少一条会话，不用肉眼翻屏——三路一对账，立刻知道是谁丢了。 | 原 |
| **H23** | 多开并行纪律 + 资源护栏 + 孤儿根因治理 | 多支线并行不互阻，也不把机器跑崩，关机不留孤儿 | offset 谱系 + OFFSET_REGISTRY 登记；真阻塞口径（avail<6144MB/端口占用/共享资源不可用/显式锁）；单测≤5min、RSS/avail 硬门。aep shard 孤儿根因=普通 Popen 无 Job/进程组，已用 Job Object + 死父扫描根治。 | 开五个实例互不打架，关机也不会留一地孤儿进程。 | 原 |
| **H24** | 性能基线（prewarm / R18 / 首可见） | 冷启约 6.8s、root p50 811ms、首可见约 0.84s，且数字有置信区间 | prebuilt 冷启 prewarm n=3 p50 6818ms、人路径 n=100 p50 2.35s；R18 root p50/p95=811.4/976.0ms vs 旧核 993.5/1144.8ms；首可见约 0.84s。child p95 2049ms=FAIL 如实保留（一个维度不能替其他维度下结论）。 | 从点开到能用 2 秒级，从发消息到看见思考不到 1 秒——而且数字有置信区间。 | 原 |

---

## 三、逐条证据指针

> 格式：`路径:行`（行号以 2026-12-05 为准）或工件/目录；`source` 标注原始/补充。补充条证据均已独立核验（VALID；详见 INTEGRATION.md）。

### L1 治理层与理论

#### H01 独立治理层 Eukaryon（原）
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:117` — Eukaryon = 以治理事件日志为脊梁、以三支柱（连续性 / 权力治理 / 独立评测）为组织框架、以控制面（非旁路）为架构形态、以混合执行模型为执行骨架的治理运行时
- `理论基础/从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界/CN/sections/00_abstract.tex:8` — 更深一层：治理的进步无法来自自动优化……治理不是能力的枷锁，而是释放LLM智能潜力的结构性前提。
- `EVALUATION.md:44` — Eukaryon 的三支柱是连续性、权力治理、独立评测；其中状态与权力不可互代
- `AGENTS.md` — §〇 理论锚链：离散本质 thesis / Eukaryon 中间治理层 / 13 条件

#### H02 治理=环境约束而非过滤器（Madoka）（原）
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:195` — Madoka System = 确定性代码治理系统。它是治理层的环境约束，不是 agent 需要穿越的关卡
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:208` — agent 不主动调用 Madoka…它只是在治理层的环境约束中运行——正如你感知不到重力
- `EVALUATION.md:44` — Madoka 是覆盖 Eureka 与 chatbox 差异总和的上位抽象；确定性策略编译与治理派发只是它的治理子部分
- `AGENTS.md` — §5.4 核心抽象：Madoka（eureka 模式抽象）

#### H03 三支柱 + 状态-权力不可互代（原）
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:142` — 三支柱表：连续性 / 权力治理 / 独立评测，各自对抗的长程失败（L142-146）
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:334` — 治理域的判定与阻断 = 四域各自独立；论文 Prop 6.1：状态/契约/评测/受保护四域不可互代
- `EVALUATION.md:44` — 状态与权力不可互代；检查点状态的写入权本身又属于权力边界

#### H04 13 条件 HC/SC/EC 编码体系（原）
- `理论基础/AC技术报告/CN/sections/04_design.tex:32` — HC（硬断裂条件）：HC-1（目的闭合）、HC-2（检查点分解）、HC-3（状态传递）
- `理论基础/AC技术报告/CN/sections/04_design.tex:33` — SC（软条件）SC-1价值闭合/SC-2顺序约束/SC-3未闭合标记
- `理论基础/AC技术报告/CN/sections/03_ac_definition.tex:47` — 契约连续性：跨检查点的不可变约束不能被执行过程的便利性侵蚀……
- `.opencode/rules/rules-0.md:4` — condition_mapping: HC-1/HC-2/HC-3/SC-1/SC-2/SC-3/EC-1/EC-2/EC-3/EC-4/EC-5/EC-6/EC-7

#### H05 GN-004 无知之幕独立审查 + T1/T2/T3（原）
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:439` — GN-004 的隔离是"身份与产出隔离"，不是"能力阉割"：
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:521` — GN-004 强制触发检测 T1/T2/T3；U5 直接观测 agent 输出流拉起
- `EVALUATION.md:52` — GN-004 的独立性来自身份、审查上下文、权限和产出责任的分离，不要求更换底座模型

#### H06 三族分工 + 提交-验证-接受 + 三层权限管线（原）
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:193` — 三个治理系统/族：Madoka / Geass / Homura / GN-004 的定义
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:424` — 三层权限管线（长程论文 Ch6 L141-L151）：工具可见性 / 权限审批 / 执行隔离（L424-430）
- `.trae/specs/工程目录拓扑.md:88` — 三族架构相同、治理配置不同；配置位与写入权约束

#### S01 形式化锚点契约（Homura-s-gun，模块13）（补充★）
- `modules/模块13_Homura-s-gun锚点契约/core/INTERFACES.md:24` — 共享类型 L24-31（AnchorLeaf / StateVector(intact,valid,complete,settled) / CapabilityToken / RollbackEpoch / ValidUntil）+ 协议 L33-43
- `modules/模块13_Homura-s-gun锚点契约/validators/README.md:3` — Mechanical legality checker … Local only, no network, no LLM. It does not judge semantic truth and never produces SUPPORTED.
- `modules/模块13_Homura-s-gun锚点契约/validators/README.md:68` — L-01..L-08 机械规则 + 归档豁免边界（naked L68-88）
- `EVALUATION.md:66` — 模块13 的 validator 机械检查结构、scope 和证据引用，但不判语义真值

#### S02 治理档位：贤者 / 指挥 / 疯狂（补充★）
- `modules/模块7_档位配置器/u7_mode_configurator.py:21` — f26-Q1 语义：治理在岗(review_court_active) ≠ 人类批准，二者正交；狂奔档 decision_source=preauthorized ≠ 人类批准；review_court_active 仍 True（L21-28）
- `modules/模块7_档位配置器/u7_mode_configurator.py:52` — DISPLAY_TO_PRESET：贤者→常规档 / 指挥→指挥档 / 疯狂→狂奔档（L52-65）
- `.trae/specs/工程目录拓扑.md:114` — U7：常规/狂奔、行动/工作台正交配置；狂奔 = 治理权委托非治理关闭

#### S03 机向人信号协议（U6 人机信号网关，EC-6/EC-7）（补充★）
- `modules/模块6_人机信号网关/u6_human_signal_gateway.py:2` — EC-6/EC-7 信号唯一出口 + 四类 UI 信号（question_card / awaiting_human / notification / governance_status）
- `modules/模块6_人机信号网关/u6_human_signal_gateway.py:24` — ask_user 真阻塞（Event.wait timeout，默认 300s；超时降级）；resolve 幂等路由（L24-33）
- `modules/模块6_人机信号网关/u6_human_signal_gateway.py:52` — SignalType 四类枚举 + 契约 2.0.0（L52-67）

### L2 自建核与运行时

#### H07 Prokaryon clean-room 自建核（AEP + Job Object）（原）
- `EVALUATION.md:58` — F701 让工程从 OpenCode carrier 架构演进到默认自建 clean-room Prokaryon，并保留兼容接口
- `modules/模块i_EurekaProkaryon/aep/pool.py:546` — _spawn_shards_concurrent：ThreadPoolExecutor 并发 spawn；spawn_timings_ms 可观测
- `modules/模块i_EurekaProkaryon/aep/pool.py:28` — from job_object import assign_process, close_job, create_kill_on_close_job
- `AGENTS.md` — §4.4 默认核=自建 Eureka Prokaryon，端口 23336，健康 GET /healthz 200

#### H08 事件账本 + lease/fencing + 可重建读模型（原）
- `modules/模块i_EurekaProkaryon/event/store.py:66` — EUREKA_FENCING_STALE（L66）/ EUREKA_LEASE_HELD（L70）错误码（ERROR_CODES L64-73）
- `modules/模块i_EurekaProkaryon/event/ddl.sql:8` — fencing_token  INTEGER NOT NULL DEFAULT 1 CHECK (fencing_token >= 1)
- `EVALUATION.md:60` — Prokaryon 有执行分片、真相热面写入网关、append-only 事件账本、session lease 与 fencing、可重建读模型
- `EVALUATION.md:62` — 多个相邻但不同的账：Prokaryon 事件账 / U1 治理事件 / U2 读模型 / Homura-Geass 状态契约

#### H09 delta-sink 流式投影（原）
- `modules/模块i_EurekaProkaryon/session/execution.py:145` — delta_sink 三段式投影 part.text.started → part.text.delta → part.text.ended
- `modules/模块i_EurekaProkaryon/session/execution.py:148` — ENV_DELTA_SINK = EUREKA_DELTA_SINK
- `current-note.md:616` — 结果：首可见 核思考 ~0.84s / GUI 思考首现 cold p50 ~0.9–1.9s、warm ~1.55s；答案正文首字 ~1.4–2.8s = 模型 reasoning 约束。

#### H10 per-session 根 + 逐轮热加载（原）
- `current-note.md:225` — execution.py turn 开始一次装配，tool 循环不重建；prompt_assembly 指纹含 rules + SKILL.md path/mtime/size
- `current-note.md:338` — 修复（核侧自组装）：新增 session/prompt_assembly.py（system=…→<available_skills>）、session/skills.py；builtin_tools 增 skill 工具。
- `current-note.md:394` — f29 W6-A 工程仓穿透：repo_root、双根、同会话切仓下一轮换根

#### H11 U0 唯一碰核 + 桥/SSE 透明代理（原）
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:308` — 只有 U0 碰核。核的任何变动，波及面止于 U0。（L308-310 三条低耦合规则）
- `AGENTS.md` — §4.4 U0 经核 HTTP API 接入：GET /event、POST /session、prompt、status
- `AGENTS.md` — §4.15 桥容量单点定义 worker 24 / SSE 48 / HTTP 32 / backlog 128

#### S04 本地模型运行时（f44 F44-A）（补充★）
- `current-note.md:4` — f44 FC1–FC6：Q3_K_M 本地降级、CPU/Vulkan live、chatbox/eureka、降级横幅、工具 degraded 审计、22 skill 一般化
- `current-note.md:434` — F44-A 本地模型运行时：Q3_K_M + cpu/cuda/vulkan 三后端；无标准 provider 注入 eureka-local；ModelFallbackBanner 全局；工具 degraded=true 审计
- `current-note.md:437` — FC1 PASS（49+18 独立复跑；CPU/Vulkan live；默认 eureka-local）；benchmark 自测 PASS（CPU 53.14 t/s）

#### S05 状态投影引擎（U2）（补充★）
- `modules/模块2_状态投影引擎/u2_state_projection.py:2` — U2 状态投影引擎——投影器注册表 + 状态断面投影 + rebuild_history（从 U1 回放重建）
- `modules/模块2_状态投影引擎/u2_checkpoint_detection.py:2` — U2 checkpoint 边界显式检测（B2）：spec_plan_start / plan_step_complete
- `modules/模块2_状态投影引擎/test_u2_b3b5.py:2` — U2 三值闭合判定（B3）+ 三段交接校验（B5）自测
- `modules/模块2_状态投影引擎/test_u2_write_before_decision.py:2` — test_u2_write_before_decision.py：写前判定（write-before-decision）测试面

### L3 表现层与交互

#### H12 Cherry 1.9.13 定向改造（原）
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:888` — Cherry 1.9.13（表现层基底）：运行时绑定改造 ~240 行（EurekaAgentService + SessionMessageService registry 化）；流适配零改动
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:897` — EC-7 结构化请示渲染：已就绪——ToolPermissionRequestCard + AskUserQuestionCard
- `README.md:3` — 表现层基于 Cherry 1.9.13 定向改造

#### H13 集群树可视化（模块12）（原）
- `modules/模块12_集群树可视化/R0_CONTRACT.md:18` — ## 2. VM v2 字段（冻结名，nullable 语义显式）；无源=null，禁止 0/—伪造（L34 注释）
- `modules/模块12_集群树可视化/R0_CONTRACT.md:48` — Host port（渲染层内部，不升 public）；domain 不读 cherry store
- `EVALUATION.md:66` — 模块12 通过 Host Port 消费 Cherry 状态，而不让其 domain 反向依赖 Cherry store

#### H14 IDE 协同面（模块8）（原）
- `.trae/specs/工程目录拓扑.md:48` — 模块8：IDE 面板全部前端资产，独立 vite 库模式构建；monaco/xterm 随本模块
- `.trae/specs/工程目录拓扑.md:115` — react/react-dom externalize 防双实例；仅 dist + vite alias 薄挂点
- `AGENTS.md` — §4.2 T14.5 资产归属：eureka 前端 UI 资产归属模块8_IDE协同面

#### H15 TUI 终端面（模块16）（原）
- `current-note.md:500` — 模块16 Rust 单文件，release exe，cargo test 327 passed，surface_protocol 1.0.0
- `current-note.md:588` — 安装版点 TUI → 独立 BrowserWindow + xterm.js + node-pty/ConPTY，不弹旧 conhost
- `.trae/specs/工程目录拓扑.md:81` — 模块16 Rust 单文件全保真终端；src/{bridge,ui,surface,decision,glue}

#### H16 黑盒真相感知（模块10）（原）
- `modules/模块10_黑盒真相感知/AGENTS.md:12` — 核心红线 I1 一像素一真相 / I2 动即真动 / I3 未知即未知 / I4 三面词表一致 / I5 通路不可伪造
- `modules/模块10_黑盒真相感知/AGENTS.md:45` — shared/ 零 Electron、零 Node 特有 API（node:fs/node:path/process/Buffer 等均禁）；双向 depDag 断言；反向 allowlist（L44-47）
- `modules/模块10_黑盒真相感知/AGENTS.md:62` — 黑盒不得进关键路径；不新增 fs watcher

#### H17 锚点星轨 + 崔判官 CUI（原）
- `current-note.md:100` — 锚点星轨 chatbox 托管修复：HSG 服务链路
- `modules/模块14_崔判官系统/README.md:10` — 默认运行：start_dev 默认拉起 u0_cui_producer --arm F1-v2 --f1-arch b4。（L10-14：producer/fail-closed S0/可观测文件）
- `EVALUATION.md:70` — CUI 围绕写入观测、检查点生产、校验、保留和受守卫的回滚；五固定时点不可被稀疏预算移除

### L4 工程方法论与测试体系

#### H18 AC 范式（锚点契约人机协同）（原）
- `理论基础/AC技术报告/CN/sections/03_ac_definition.tex:4` — AC=锚点契约式人机协同工程范式；锚点承担状态，契约承担约束
- `理论基础/AC技术报告/CN/sections/03_ac_definition.tex:47` — 契约连续性：跨检查点的不可变约束不能被执行过程的便利性侵蚀……（L47-49 三类结构边界）
- `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md:938` — 本文档每个关键设计均可追溯到三篇论文的具体章节：

#### H19 双通道机测 + test_entry_adapter 唯一入口（原）
- `AGENTS.md` — §4.10 通道 A 过饱和机械化 L0–L5；L6 不做；三硬约束
- `AGENTS.md` — §4.13 通道 B MDLT；双通道闸门；四判定值冻结；唯一入口
- `test_reports/_harness/test_entry_adapter.py` — 唯一入口，可执行时间墙/资源门/证据契约
- `.opencode/rules/rules-MDLT.md` — 义务层：四阶段 P0–P3、manifest 字段、时间墙

#### H20 锚点体系四级 + current-note G2（原）
- `AGENTS.md` — §4.3 锚点体系四级：永久规范性/永久结构性/当前执行性/实现工艺
- `current-note.md:4` — status_now: "2026-12-03 断面：f29 W6 + f44-runtime-bundle 均已 program-level 收口（不宣称技术全绿/打包完成）……"
- `current-note.md:295` — 1. 做到哪里：f29 W6（工程仓穿透/初始化/热加载）program-level 收口：FC11/FC12/FC14 PASS……
- `.opencode/rules/rules-5.md` — 任务四锚 + 重入闸门 + current-note G2

#### H21 元纪律 lelouch + 委派契约 + 跨支线协同 + 红队（原）
- `.opencode/skills/G0-zero-mask-meta-discipline-ritual/SKILL.md` — 元纪律：独立核对自建产物（SKILL 正文 L14/L49）
- `.opencode/rules/rules-7-b.md:44` — 二、拓扑前提与两句判据（信息集：预期子任务/依赖与可并行性/共享资源与写面/未知与风险/预期工作量）
- `.opencode/rules/rules-7-b.md` — K1 抽象原则；拓扑五要点；§十二 元纪律
- `.opencode/rules/rules-7-a.md` — 委派契约七项；task_id；失败处理
- `.opencode/skills/popper-sword/SKILL.md` — 对抗性验证、红先证、假闭合诱导

#### S06 锚点净化方法（anchor-purification）（补充★）
- `.opencode/skills/anchor-purification/SKILL.md:3` — 量化判断值不值得净化 + 保守/激进档 + 改前快照/归档路由 + 结构收敛/历史中枢
- `current-note.md:498` — C4 锚点净化后续：三波已闭合（current-note −75.5% / AGENTS 状态段 / 任务族折叠 14 族 53 件 sha 全对账）
- `ANCHORSHISTORY.md:27` — 锚点折叠台账（第1+第2a+第3）：14 类 / 53 件文档 / 52 指针桩；2026-11-24 Wave3 批1/batch2a/批3

#### S07 人类控制面二次切分（X5 + X4 规划锻造）（补充★）
- `.opencode/skills/X4-kongming-spec-forge/SKILL.md:3` — 规划五问/九步/四锚，L0-L2 分级防流程膨胀
- `.opencode/skills/X5-zhongda-control-surface/SKILL.md:3` — 全局规划二次切分为 3-5 个人类可观察控制面 + 每面锚点篮子 + 阶段断面闭合
- `.eureka/specs/F702-kernel-potential-release/zhongda/` — zhongda/ 下 01-gate-preflight…05-acceptance-release + F702-control-surface.md；含 face-spec/face-topology/face-tasks

### L5 长程实践工艺

#### H22 幂等对账 + 可恢复性（原）
- `AGENTS.md` — §4.14 cherry↔核三方证据通道；K2C 应为 0；非 0 必须逐条归因
- `current-note.md:462` — B9 租约心跳修复：长阻塞 42.2s→completed、lease_expired=0
- `EVALUATION.md:62` — 三类账语义分离，避免都叫日志丢掉权威来源

#### H23 多开并行纪律 + 资源护栏 + 孤儿根因治理（原）
- `AGENTS.md` — §4.15 offset 谱系、OFFSET_REGISTRY、真阻塞口径、默认并行
- `AGENTS.md` — §4.16 七条硬约束：spawn 资源门/RSS/deadline/收尾即清/崩溃即停
- `test_reports/instances/OFFSET_REGISTRY.md:3` — 运行期事实面 = test_reports/runtime_ports*.json + 实际监听 owner，冲突时以事实面为准
- `current-note.md:94` — aep shard 孤儿根因=普通 Popen 无 Job/进程组；Job Object + 死父扫描根治；真核强杀 7/7 shard 随死

#### H24 性能基线（prewarm / R18 / 首可见）（原）
- `current-note.md:58` — MDLT 正式案卷（第六波）：prewarm_timing v1.0.0 冷机 3/3 PASS——total p50 6818ms、kernel p50 6802、bridge p50 4836（L58-59）
- `current-note.md:4` — status_now: 2026-12-03 断面……f43 n=21 p50 6.75s/p95 9.05s（n=100 p50 2.35s/p95 2.64s）……
- `test_reports/r18/R18_REPORT.md:7` — root-stop（R18_FIX_ROOT, n=21）：修复后 811.4 / 976.0（p50/p95, ms），mean 823.2，verdict PASS，product_anomaly_n=0
- `test_reports/r18/R18_REPORT.md:11` — child-stop（n=21）：p50 209.8 / p95 2049.1（ms）；verdict FAIL(p95>300)（尾部回归）
- `current-note.md:616` — 结果：首可见 核思考 ~0.84s……答案正文首字 ~1.4–2.8s = 模型 reasoning 约束（L616）。

---

## 四、当前不可判定 / 存疑清单（显式登记，不静默）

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

> 说明：上述含原 24 条的 Q1–Q12 与补充条新增 QS1–QS6。补充条纳入不改变这些存疑状态；『已纳入亮点』≠『该能力已全绿/已人类签收』。

---

## 五、覆盖与来源自检

- **总数**：31 条（原 24 + 补充 7）。
- **分层**：L1:9 ｜ L2:7 ｜ L3:6 ｜ L4:6 ｜ L5:3。
- **无重复标题**：是（合并时断言通过）。
- **每条至少 1 个有效证据**：是（证据项总数 107）。
- **补充条证据核验**：7 条全部逐条核对 path:line:quote；修正 6 处行号/路径（S04/S05/S06/S07），未发现捏造。
- **JSON 合法**：`highlights_final.json` 可 `json.load`，含 `source` 字段区分 original/supplement。
- **唯一写面**：`test_reports/promo_research/q1_highlights/`。

> 收敛建议：31 条为研究目录（catalog），非最终文案。若宣发需收敛到 ~20 条，优先裁剪重叠度最高的 **S05（状态投影）** 与 **S06（锚点净化）**，其次 S04；S01/S02/S03 为核心差异化，建议保留。
