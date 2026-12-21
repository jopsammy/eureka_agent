eureka 黑盒诊断导出包
====================
导出时刻: 2026-11-07T02:14:48.114Z
实例标识: dev-47（mode=dev，offset=47）
主进程 uptime: 00:37:51
schema 版本: snapshot 1.9.0 / ipc 1.2.1
dist md5: blackbox=null idePanel=null

链与链线
--------
链线形态: continuous（PULSE AGE=510ms，T_path_ok=1500ms，判定时刻 2026-11-07T02:14:48.114Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-11-07T02:14:47.371Z（reportAge=743ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 510ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 117 次，最长 1328ms，p50=123ms p99=661ms（长任务时长分位口径）
hydration 时刻: 2026-11-07T02:12:45.591Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
集群树 UI（clusterTree）: 面板关闭（present=false）trigger=idle 根=null 节点=0 运行=0 终止=0 选中=null
  终止事实（UI 投影）=0 归档快照=0 状态桶: running=0 blocked=0 requested=0 completed=0 terminated=0 unknown=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-11-07T02:14:47.884Z
链位 2 核 KRL: ACTIVE，末次应答 6ms，asOf 2026-11-07T02:14:47.884Z
链位 3 桥 BRG: ACTIVE，末次应答 2ms，asOf 2026-11-07T02:14:47.884Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-11-07T02:14:47.884Z
链位 5 监 WCH: ACTIVE，末次应答 0ms，asOf 2026-11-07T02:14:47.884Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-11-07T02:14:47.884Z
核 KRL: ACTIVE，末次应答 6ms，asOf 2026-11-07T02:14:47.884Z
桥 BRG: ACTIVE，末次应答 2ms，asOf 2026-11-07T02:14:47.884Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-11-07T02:14:47.884Z
监 WCH: ACTIVE，末次应答 0ms，asOf 2026-11-07T02:14:47.884Z
启 DEV: FAILED，末次应答 3ms，asOf 2026-11-07T01:38:11.156Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-11-07T01:38:10.874Z
U1: IDLE，末次活动 2026-11-07T00:48:05.495Z
U2: IDLE，末次活动 2026-11-07T01:37:17.822Z
U3: IDLE，末次活动 2026-11-07T01:21:11.260Z
U6: IDLE，末次活动 2026-11-07T00:48:05.471Z
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: ACTIVE，末次活动 2026-11-07T02:14:48.056Z
M8: ACTIVE，末次活动 2026-11-07T02:14:47.108Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 5 项
锁定根: eureka_agent（source_unavailable）
最近治理事件摘要: permission_裁决 accepted:awaiting_human
待裁决明细: 共 5 条（列前 8 条）
  - f28-i4-capability-semantics-20261104-r2 awaiting_human age=48789s
  - f34-g5-subagent-limits-grace-confirm-20261105 awaiting_human age=48787s
  - f39-v1-cluster-actions-2.0.0-20261105 awaiting_human age=47143s
  - f39-v2-kernel-affected-ids-20261105 awaiting_human age=47141s
  - sub-f13-b4-probe-anchor-2956277 awaiting_human age=5203s
委派子会话: 共 14 条，采样口径=recent_main_fallback
  - 核=ses_e4c5278feffeuNKZ78dil7hdse 行=session_1794015856454_ra5welzh1 governance/running
  - 核=ses_e4c526214ffeYtD7u6Dpj5EX58 行=session_1794015862310_lwcp3i5wf Homura/governance/running
  - 核=ses_e4c524edeffe1awCk8l8lcgTBJ 行=session_1794015867233_or99rccgi Homura/governance/running
  - 核=ses_e4c4abec9ffeKGaffTpt7Nc72h 行=session_1794016362933_zwzumxudx GN-004/governance/succeeded
  - 核=ses_e4c4a6131ffePwksg5Fh8azNDl 行=session_1794016386891_0q3n1dyfh GN-004/governance/succeeded
  - 核=ses_e4c47da23ffeY5Jg5HJHOXBhWo 行=session_1794016553154_x7rhqv4a5 delegation/succeeded
  - 核=ses_e4c462c34ffeMBdxGJAOASUJPo 行=session_1794016662589_ye3ieekpz delegation/succeeded
  - 核=ses_e4c3994acffeIupYinzMP6XsCB 行=session_1794017487728_ospj17by8 governance/succeeded

watcher 自激对照（watcherAudit，1.7.0 E50-d）
------------------------------------------
监听根对照: 期望 1 个 / 实际 1 个，missing=0 extra=0（extra>0 = 整仓被观测信号；自激强度见下方 aggregatedCount）
畸形根标注: 0 条
watcher 帧聚合累计（自激强度，源 eventTail.aggregatedCount）: 73910

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 32 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_e4c8f3654ffevJDL7XGx25zRMZ#42 ses=ses_e4c8f3654ffevJDL7XGx25zRMZ admitted=1794017482028 送模型=1794017482091 差=63ms step=5 首工具=1794017486315 end=1794017493208(stop)
  - ses_e4c3994acffeIupYinzMP6XsCB#43 ses=ses_e4c3994acffeIupYinzMP6XsCB admitted=1794017487745 送模型=1794017487858 差=113ms step=7 首工具=1794017497169 end=1794017662460(stop)
  - ses_e4c398523ffe5oeqxUnDz06v2i#44 ses=ses_e4c398523ffe5oeqxUnDz06v2i admitted=1794017491820 送模型=1794017491863 差=43ms step=4 首工具=1794017499794 end=1794017517942(stop)
  - ses_e4c8f3654ffevJDL7XGx25zRMZ#45 ses=ses_e4c8f3654ffevJDL7XGx25zRMZ admitted=1794017510534 送模型=1794017510617 差=83ms step=1 首工具=null end=1794017514651(stop)
  - ses_e4c8f3654ffevJDL7XGx25zRMZ#46 ses=ses_e4c8f3654ffevJDL7XGx25zRMZ admitted=1794017525339 送模型=1794017525430 差=91ms step=2 首工具=1794017528925 end=1794017528989(stop)
  - ses_e4c8f3654ffevJDL7XGx25zRMZ#47 ses=ses_e4c8f3654ffevJDL7XGx25zRMZ admitted=1794017542259 送模型=1794017542320 差=61ms step=5 首工具=1794017545643 end=1794017550183(stop)
  - ses_e4c38b4ecffeYb3si2IXWZMLAT#48 ses=ses_e4c38b4ecffeYb3si2IXWZMLAT admitted=1794017545732 送模型=1794017545805 差=73ms step=13 首工具=1794017558755 end=1794017667592(tool-calls)
  - ses_e4c38a6e2ffePscVBNKJ0KDPV7#49 ses=ses_e4c38a6e2ffePscVBNKJ0KDPV7 admitted=1794017548705 送模型=1794017548809 差=104ms step=9 首工具=1794017557835 end=1794017627603(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/4169（截断 4105），根 49 个，深度不可判（孤儿/环）0 个
  -  session_1794011167977_mbubbth38 核=ses_e4c8f3654ffevJDL7XGx25zRMZ origin=user status=idle name=eureka
  - # session_1794017548600_q6cgg2efd 核=ses_e4c38a6e2ffePscVBNKJ0KDPV7 origin=governance status=succeeded name=New session - 2026-11-07T02:12:28.573Z
  -  session_1794017545876_nivhmod8e 核=ses_e4c38b4ecffeYb3si2IXWZMLAT origin=user status=idle name=New session - 2026-11-07T02:12:24.979Z
  - # session_1794017491706_ybvdjsmsj 核=ses_e4c398523ffe5oeqxUnDz06v2i origin=governance status=succeeded name=New session - 2026-11-07T02:11:31.676Z
  - # session_1794017487728_ospj17by8 核=ses_e4c3994acffeIupYinzMP6XsCB origin=governance status=succeeded name=New session - 2026-11-07T02:11:27.699Z
  - ### session_1794017340695_k5nezo63l 核=ses_e4c3bd32fffeqK2qvN3YlTamnc origin=delegation status=idle name=读 STARTUP 第1行 (@eureka subagent)
  - ## session_1794017339068_adpgrgpkq 核=ses_e4c3bd978ffe0WMfr9F4osi82X origin=delegation status=idle name=f13-c57 委派传达 (@eureka subagent)
  - # session_1794017044698_6yb8uldmt 核=ses_e4c405758ffedHRPSOHV6qMPFD origin=delegation status=idle name=子代理anchor上交并等裁决 (@eureka subagent)
  - # session_1794016796516_owxjoxo5u 核=ses_e4c4420cfffe5L2NTbqfy7qFxA origin=delegation status=idle name=回显二 (@eureka subagent)
  - # session_1794016794759_w8vfhebkk 核=ses_e4c4427b7ffePJCpU5YqKMMFIz origin=delegation status=idle name=回显一 (@eureka subagent)
  -  session_1794016786079_a56lhxege 核=ses_e4c444a43ffeSuwsh2NBUUE8Tu origin=user status=idle name=New session - 2026-11-07T01:59:45.852Z
  -  session_1794016785857_dfmbvbjr4 核=ses_e4c444a89ffeNa9Xkl1f6vVyq9 origin=user status=idle name=New session - 2026-11-07T01:59:45.782Z
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 124 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_e4c38b4ecffeYb3si2IXWZMLAT [kernel] null→busy @1794017545805（session.status）
  - ses_e4c38a6e2ffePscVBNKJ0KDPV7 [lifecycle] null→spawned @1794017548593（subagent-start）
  - ses_e4c38a6e2ffePscVBNKJ0KDPV7 [kernel] null→busy @1794017548809（session.status）
  - ses_e4c8f3654ffevJDL7XGx25zRMZ [kernel] busy→idle @1794017550252（session.status）
  - ses_e4c38a6e2ffePscVBNKJ0KDPV7 [kernel] busy→idle @1794017627606（session.status）
  - ses_e4c38a6e2ffePscVBNKJ0KDPV7 [coordinator] running→succeeded @1794017628548（coordinator.diff）
  - ses_e4c3994acffeIupYinzMP6XsCB [kernel] busy→idle @1794017662482（session.status）
  - ses_e4c3994acffeIupYinzMP6XsCB [coordinator] running→succeeded @1794017685960（coordinator.diff）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=5 min=80 p50=80 p99=80 max=80 B
  - message.updated: n=512 min=365 p50=657 p99=667 max=668 B
  - session.next.text.started: n=120 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=290 min=620 p50=684 p99=767 max=769 B
  - session.status: n=459 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=208 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=164 min=243 p50=243 p99=243 max=243 B
  - session.next.tool.called: n=329 min=299 p50=333 p99=1862 max=2028 B
事件总数 70720
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=8 p50=401ms p95=824194ms max=824194ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 1
  - [orphan] parent_not_in_nodes: parentId=session_1794011201878_qfh9ht9nz 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 2832，首行 seq 2590，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 199 / 抑制 1077 / 聚合 73910（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 517ms
核 KRL: ACTIVE，就绪耗时 517ms
桥 BRG: IDLE，就绪耗时 517ms
渲 RND: ACTIVE，就绪耗时 517ms
监 WCH: ACTIVE，就绪耗时 1506693ms

阈值配置快照（probes.schema.json @1.1.0）
------------------------------------
T_min=1200ms T_idle=10000ms T_path_ok=1500ms pulse=500ms chain=500ms panel=500ms

隐私口径（#9 裁决）
----------------
路径只保留末段文件名: 是
提示词片段进入导出包: 否

帧预算口径（1.8.0 E57）
--------------------
v2 四节（tree/stateTimeline/envelopeMetrics/anomalies）计入: getSnapshot（IPC 按需）/ ring 崩溃前落盘 / 导出包
渲染帧（runPanelTier 500ms 周期帧）: 剥离四节不计入——48KB 渲染帧哨兵对 v2 节零增量（契约四节 optional，帧内缺席合法）

能力边界（本导出不覆盖的面，结构性——非缺陷）
--------------------------------------------
内容层（消息文本 / 提示词正文 / 工具入参）: 不覆盖——隐私口径 #9 结构性排除（设计档 §2.4）
仓外工具层 / 非版本控制依赖（如 ~/.config/opencode/tool/*.ts 工具文件与其入参/内容）: 不覆盖——属仓库外依赖 + 隐私口径 #9 内容层排除，非本导出职能（OB-33/E22 面）
测试基建（vitest / CI 运行态）: 不覆盖——非运行态，不属黑盒观测域
