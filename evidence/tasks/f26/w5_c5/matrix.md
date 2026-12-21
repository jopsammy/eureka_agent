# W5-C5 · f26 C5 23 项门控 live 矩阵（eureka 可达 / chatbox 不可达）

| # | id | layer | eureka 态 | eureka 证据 | chatbox 态 | chatbox 证据 | 备注 |
|---:|---|---|---|---|---|---|---|
| 1 | eureka-agent-routing | cherry main/registration | **PASS** | 真实 eureka 回合：kernel user part（session=ses_e4c0bdbfdffeuyjCAsP2EZdz52）+ assistant `nonce-OK`；bridge accepted +4 | **PASS** | API 直投 eureka agent/session → SSE error + 主进程日志 `MadokaInactiveError{capability=eureka-agent-routing, code=madoka_inactive}`；无 kernel trace/无新 eureka 会话 | 主门控（SessionMessageService.startSessionMessageStream） |
| 2 | eureka-agent-service | cherry main/process | **PASS** | 同一真实回合经 EurekaAgentService.invoke → 桥 → kernel（bridge accepted 增长） | **PASS** | 同一 API 投递在路由门即被拒（防御纵深 invoke 门为静态已落，live 由路由门先触发） | invoke 入口门控（防御纵深） |
| 3 | kernel-agent-config | kernel/registration | **PASS** | kernel GET /config: agent.eureka present, prompt_len=2917 | **BLOCKED** | 共享核 /config 仍含 agent.eureka（kernel_config_retains_eureka=true）；W4-M1c SI 投影仅自迭代实例剥离（跨实例安全） | SI 投影 / 共享核 BLOCKED（行为不可达由路由层保证） |
| 4 | kernel-ensureready | cherry main/process | **PASS** | kernel /api/health healthy=true（engage 链 ensureReady 结果） | **PASS** | chat 回合 kernel eureka trace=0；无新 eureka 会话（结构门：ensureReady 唯一调用链在 enter 内） | 结构门控 |
| 5 | geass-registration | kernel/registration | **PASS** | kernel /config: Geass present prompt_len=2505 | **BLOCKED** | 共享核 /config 仍含 Geass（设计：SI-only 剥离） | SI 投影 / 共享 BLOCKED |
| 6 | homura-registration | kernel/registration | **PASS** | kernel /config: Homura present prompt_len=7194 | **BLOCKED** | 共享核 /config 仍含 Homura（设计：SI-only 剥离） | SI 投影 / 共享 BLOCKED |
| 7 | gn004-registration | kernel/registration | **PASS** | kernel /config: GN-004 present prompt_len=4724 | **BLOCKED** | 共享核 /config 仍含 GN-004（设计：SI-only 剥离） | SI 投影 / 共享 BLOCKED |
| 8 | madoka-permission-compile | kernel/permission | **PASS** | agent.eureka.permission deny 计数={"edit": 12, "bash": 12, "task": 0, "write": 12, "delete": 12}（public/.anchors/sandbox 受保护路径） | **BLOCKED** | 共享核仍注入 eureka 权限产物（设计：SI-only 早退） | SI 投影 / 共享 BLOCKED |
| 9 | a3-boundary | cherry main/permission | **PASS** | 设计豁免：A3 为 public/ 全局安全边界（code-agent 同样生效；W4-M1c 分类=设计豁免） | **N/A(设计豁免)** | 非 eureka 特有面；按 madoka 关会削弱全局 public 保护 | 设计豁免 |
| 13 | ide-capability | cherry main/process | **PASS** | eureka /agents 会话 UI: [data-testid=ide-panel-toggle]=1, width-stage=1 | **PASS** | chatbox: ideToggle=0 / ideStage=0；/agents 被路由守卫重定向至 #/ | 传递门控（/agents route guard） |
| 15 | multi-instance | cherry main/process | **PASS** | eureka: instance-badge=1, spawn-instance-button=1 | **PASS** | chatbox: instance-badge=0 / spawn-button=0（无 /agents 挂载） | 主门控（spawnInstance chat ⇒ EUREKA_SPAWN_MADOKA_INACTIVE，静态已落） |
| 16 | delegation-forest | cherry main/process | **PASS** | eureka: [data-cluster-tree-trigger]=1 | **PASS** | chatbox: cluster-tree-trigger=0 / cluster-tree-panel=0 | 传递门控（委派森林仅在 eureka 会话/路由） |
| 17 | eureka-system-prompt | cherry main/prompt | **PASS** | agent.eureka.prompt_len=2917（含 eureka 系统提示 + active.md 段装配） | **BLOCKED** | 共享核 prompt 仍含 eureka 系统提示（设计：SI-only 剥离） | SI 投影 / 共享 BLOCKED |
| 18 | homura-prompt | cherry main/prompt | **PASS** | Homura prompt_len=7194 | **BLOCKED** | 共享核 prompt 仍含 Homura（设计：SI-only 剥离） | SI 投影 / 共享 BLOCKED |
| 19 | gn004-prompt | cherry main/prompt | **PASS** | GN-004 prompt_len=4724 | **BLOCKED** | 共享核 prompt 仍含 GN-004（设计：SI-only 剥离） | SI 投影 / 共享 BLOCKED |
| 20 | geass-prompt | cherry main/prompt | **PASS** | Geass prompt_len=2505 | **BLOCKED** | 共享核 prompt 仍含 Geass（设计：SI-only 剥离） | SI 投影 / 共享 BLOCKED |
| 23 | cwd-anchor | cherry main/process | **PASS** | kernel pid=9892 cwd=D:\eureka_agent | **N/A(设计豁免)** | 共享 cwd 仍为 D:\eureka_agent（设计豁免：关会改 chat 工作目录） | 设计豁免 |
| 25 | topic-position-left | renderer/dom | **PASS** | renderer store settings.topicPosition=left | **N/A(设计豁免)** | chatbox 同样 topicPosition=left（布局持久化默认，非能力门） | 设计豁免 |
| 26 | u6-signal-part | cherry main/registration | **PASS** | App [data-u6-global-mount=on]=1（U6AwaitingGlobalMount 在挂）；本窗口无 U6 事件，part 发射未触发 | **PASS** | chatbox [data-u6-global-mount=off]=1；chat 回合 nonce-scoped kernel eureka part=0 | 传递门控（mount 面）；part 级发射未触发 |
| 27 | kernel-mirror-session | cherry main/registration | **PASS** | agents.db eureka sessions=4264 / 已镜像 kernel session=4261 | **PASS** | chat 回合 eureka session delta=0；无 nonce kernel eureka trace | 传递门控（chat 委派共享登记路径不硬关） |
| 28 | bridge-watchdog | bridge/process | **PASS** | 共享桥 /healthz pid=24132, b7.state=running（uptime 在岗） | **N/A(设计豁免)** | 共享桥 pid 前后不变（全机共享资源，不随单实例 madoka 生灭） | 设计豁免（共享面） |
| 29 | dev-only-entry | renderer/dom | **PASS** | eureka: dev-only spawn-instance-button=1（import.meta.env.DEV 门内）；SelfIterationTrigger 藏钮需 blackbox 面板，未开面板（入口共享 DEV 门） | **PASS** | chatbox: spawn-button=0 / self-iteration-hidden-button=0；/agents 不可达 | 设计豁免 + 传递门控；藏钮 UI 未直接观测（残余） |
| 30 | self-iteration-instance | cherry main/process | **PASS** | eureka: 同一 spawnInstance IPC 的 dev 多开入口可见=1；self-iteration mode 门为静态已落（EUREKA_SPAWN_MADOKA_INACTIVE） | **PASS** | chatbox: 入口 0；spawnInstance chat 门 = EUREKA_SPAWN_MADOKA_INACTIVE（静态） | 主门控（静态已落）；自迭代藏钮 UI 未直接观测（残余） |

## 小计

- eureka 态可达：**23/23 PASS**
- chatbox 不可达：**行为层 PASS 10**；**核配置层 BLOCKED 9**（共享核跨实例安全）；**设计豁免 4**（非能力门）；FAIL 0

> 非声明：23 项证据成立，但 **C5 / f26 / 坐签未签收**；SI 核配置 9 项共享 BLOCKED；设计豁免 4 项非 eureka 能力门。
