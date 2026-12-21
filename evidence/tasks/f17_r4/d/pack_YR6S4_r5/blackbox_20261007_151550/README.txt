eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T07:15:50.572Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:08:04
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=1016ms，T_path_ok=1500ms，判定时刻 2026-10-07T07:15:50.572Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T07:15:50.003Z（reportAge=569ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1016ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 185 次，最长 1161ms，p50=312ms p99=1009ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T07:10:13.092Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=5 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:15:50.002Z
链位 2 核 KRL: ACTIVE，末次应答 2ms，asOf 2026-10-07T07:15:50.002Z
链位 3 桥 BRG: UNKNOWN，末次应答 300ms，asOf 2026-10-07T07:15:50.002Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:15:50.002Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T07:15:50.002Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:15:50.002Z
核 KRL: ACTIVE，末次应答 2ms，asOf 2026-10-07T07:15:50.002Z
桥 BRG: UNKNOWN，末次应答 300ms，asOf 2026-10-07T07:15:50.002Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:15:50.002Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T07:15:50.002Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-07T07:10:03.694Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T07:10:03.084Z
U1: IDLE，末次活动 2026-10-07T06:56:06.308Z
U2: IDLE，末次活动 2026-10-07T07:10:03.729Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T07:15:50.003Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=148834s
委派子会话: 共 10 条，采样口径=recent_main_fallback
  - 核=ses_eeaca7cf4ffeUllPx5HBRoyeW6 行=session_1791357191019_z3hb4o1d0 统计 py 文件数/delegation/succeeded
  - 核=ses_eeac94387ffeRRQrLDW1N3Wce3 行=session_1791357271471_i2qfzes3j 统计 py 文件数/delegation/succeeded
  - 核=ses_eeac88c76ffeP753t8kBT8kG4f 行=session_1791357318102_lxmbj9a5x 统计 py 文件数/delegation/succeeded
  - 核=ses_eee36d1a7ffeoBDpiusLmGPMhp 行=session_1791356891296_791ch1u4b f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eee36d7abfferjtvTke1FAo0df 行=session_1791356891310_n9ncexkyl f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eee36dcc0ffevshTYZkHjaJAZm 行=session_1791356891324_j2bdbx1gt f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eee190066ffepP7prpUm8DwppL 行=session_1791356891263_mg3xd5z5d b6-nat-a (@eureka subagent)/delegation/idle
  - 核=ses_eee0dc51effeVeS2AUKqhiucar 行=session_1791356891202_j5zs5ddxm b6-fg-c (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eeacbb543ffe7bJ1eeLQFTKubg#1 ses=ses_eeacbb543ffe7bJ1eeLQFTKubg admitted=1791357115568 送模型=1791357115846 差=278ms step=1 首工具=null end=1791357124880(stop)
  - ses_eeacbb543ffe7bJ1eeLQFTKubg#2 ses=ses_eeacbb543ffe7bJ1eeLQFTKubg admitted=1791357155876 送模型=1791357156109 差=233ms step=1 首工具=null end=1791357162575(stop)
  - ses_eeacbb543ffe7bJ1eeLQFTKubg#3 ses=ses_eeacbb543ffe7bJ1eeLQFTKubg admitted=1791357189158 送模型=1791357189351 差=193ms step=2 首工具=1791357195681 end=1791357234878(stop)
  - ses_eeaca7cf4ffeUllPx5HBRoyeW6#4 ses=ses_eeaca7cf4ffeUllPx5HBRoyeW6 admitted=1791357195928 送模型=1791357196179 差=251ms step=3 首工具=1791357200301 end=1791357230562(stop)
  - ses_eeacbb543ffe7bJ1eeLQFTKubg#5 ses=ses_eeacbb543ffe7bJ1eeLQFTKubg admitted=1791357269711 送模型=1791357269988 差=277ms step=2 首工具=1791357272417 end=1791357281676(stop)
  - ses_eeac94387ffeRRQrLDW1N3Wce3#6 ses=ses_eeac94387ffeRRQrLDW1N3Wce3 admitted=1791357272793 送模型=1791357273098 差=305ms step=2 首工具=1791357275731 end=1791357276789(stop)
  - ses_eeacbb543ffe7bJ1eeLQFTKubg#7 ses=ses_eeacbb543ffe7bJ1eeLQFTKubg admitted=1791357316303 送模型=1791357316552 差=249ms step=2 首工具=1791357317788 end=1791357330204(stop)
  - ses_eeac88c76ffeP753t8kBT8kG4f#8 ses=ses_eeac88c76ffeP753t8kBT8kG4f admitted=1791357318391 送模型=1791357318698 差=307ms step=2 首工具=1791357321679 end=1791357324293(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/760（截断 696），根 33 个，深度不可判（孤儿/环）0 个
  -  session_1791357025734_1lvlcx9us 核=ses_eeacbb543ffe7bJ1eeLQFTKubg origin=user status=idle name=未命名
  - # session_1791357318102_lxmbj9a5x 核=ses_eeac88c76ffeP753t8kBT8kG4f origin=delegation status=succeeded name=统计 py 文件数
  - # session_1791357271471_i2qfzes3j 核=ses_eeac94387ffeRRQrLDW1N3Wce3 origin=delegation status=succeeded name=统计 py 文件数
  - # session_1791357191019_z3hb4o1d0 核=ses_eeaca7cf4ffeUllPx5HBRoyeW6 origin=delegation status=succeeded name=统计 py 文件数
  -  session_1791357019781_dejhj0f3d 核= origin=user status=idle name=未命名
  -  session_1791356891335_g2ui8ak50 核=ses_eee370ce2ffe32yaZmKCfem5eZ origin=user status=idle name=E9R3B redline probe nonce test
  - # session_1791356891324_j2bdbx1gt 核=ses_eee36dcc0ffevshTYZkHjaJAZm origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791356891310_n9ncexkyl 核=ses_eee36d7abfferjtvTke1FAo0df origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791356891296_791ch1u4b 核=ses_eee36d1a7ffeoBDpiusLmGPMhp origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791356891286_jx4qxkjfm 核=ses_eee36f7b5ffe69ornMdsAMG1Da origin=user status=idle name=三步顺序子代理任务与结果报告
  -  session_1791356891274_w3p8c8bk1 核=ses_eee2dbdb1ffem3M3sidocbqHgq origin=user status=idle name=分布式一致性模型与共识算法权衡
  - # session_1791356891263_mg3xd5z5d 核=ses_eee190066ffepP7prpUm8DwppL origin=delegation status=idle name=b6-nat-a (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 23 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eeac94387ffeRRQrLDW1N3Wce3 [kernel] busy→idle @1791357277065（session.status）
  - ses_eeacbb543ffe7bJ1eeLQFTKubg [kernel] busy→idle @1791357281908（session.status）
  - ses_eeacbb543ffe7bJ1eeLQFTKubg [kernel] idle→busy @1791357316552（session.status）
  - ses_eeac88c76ffeP753t8kBT8kG4f [lifecycle] null→spawned @1791357318099（subagent-start）
  - ses_eeac88c76ffeP753t8kBT8kG4f [kernel] null→busy @1791357318698（session.status）
  - ses_eeac88c76ffeP753t8kBT8kG4f [lifecycle] spawned→finished @1791357324705（subagent-finish）
  - ses_eeac88c76ffeP753t8kBT8kG4f [kernel] busy→idle @1791357324720（session.status）
  - ses_eeacbb543ffe7bJ1eeLQFTKubg [kernel] busy→idle @1791357330514（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=4 min=611 p50=613 p99=614 max=614 B
  - message.updated: n=76 min=365 p50=571 p99=651 max=651 B
  - session.next.text.started: n=16 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=35 min=613 p50=694 p99=770 max=770 B
  - session.status: n=54 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=23 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=15 min=243 p50=243 p99=243 max=243 B
事件总数 1033
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=3 p50=138ms p95=311ms max=311ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 193 条，seq 游标 282，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 134 / 聚合 749（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 516ms
核 KRL: ACTIVE，就绪耗时 516ms
桥 BRG: IDLE，就绪耗时 516ms
渲 RND: ACTIVE，就绪耗时 516ms
监 WCH: UNKNOWN，就绪耗时 —（全程未获就绪判定）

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
