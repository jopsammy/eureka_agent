eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T14:52:05.808Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:12:15
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=556ms，T_path_ok=1500ms，判定时刻 2026-10-07T14:52:05.808Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T14:52:05.362Z（reportAge=446ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 556ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 111 次，最长 490ms，p50=123ms p99=422ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T14:42:06.155Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T14:52:05.361Z
链位 2 核 KRL: ACTIVE，末次应答 11ms，asOf 2026-10-07T14:52:05.361Z
链位 3 桥 BRG: ACTIVE，末次应答 370ms，asOf 2026-10-07T14:52:05.361Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T14:52:05.361Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T14:52:05.361Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T14:52:05.361Z
核 KRL: ACTIVE，末次应答 11ms，asOf 2026-10-07T14:52:05.361Z
桥 BRG: ACTIVE，末次应答 370ms，asOf 2026-10-07T14:52:05.361Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T14:52:05.361Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T14:52:05.361Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 2ms，asOf 2026-10-07T14:42:02.072Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T14:42:01.599Z
U1: IDLE，末次活动 2026-10-07T14:35:01.960Z
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T14:52:05.362Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 共 1 条（列前 8 条）
  - ADV-E-COORD-T36-001-B-L2-BLOCK awaiting_human age=26565s
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_ee92cacbaffeyCeA7K3uxX6fbv 行=session_1791384311165_f03nw5c2j 统计 modules 目录 py 文件数/delegation/running
  - 核=ses_eeae60be9ffeYYj8pjwbaM1Wfz 行=session_1791384123878_mg1hneb4f 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_eeae7b4bfffeI35lfrIgLm2b0k 行=session_1791384123851_f3970x5i3 GN-004/governance/idle
  - 核=ses_eeae1acbaffeu5tQRXFcBD0ukB 行=session_1791384123821_hi2gn5anc 执行任务U (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 5 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee92d3411ffegO3SXkXZjPvPsi#1 ses=ses_ee92d3411ffegO3SXkXZjPvPsi admitted=1791384277928 送模型=1791384277940 差=12ms step=null 首工具=null end=进行中
  - ses_ee92d3411ffegO3SXkXZjPvPsi#2 ses=ses_ee92d3411ffegO3SXkXZjPvPsi admitted=1791384292889 送模型=1791384292901 差=12ms step=null 首工具=null end=进行中
  - ses_ee92d3411ffegO3SXkXZjPvPsi#3 ses=ses_ee92d3411ffegO3SXkXZjPvPsi admitted=1791384676606 送模型=1791384676637 差=31ms step=1 首工具=null end=1791384679199(stop)
  - ses_ee92d3411ffegO3SXkXZjPvPsi#4 ses=ses_ee92d3411ffegO3SXkXZjPvPsi admitted=1791384695392 送模型=1791384695557 差=165ms step=1 首工具=null end=1791384698696(stop)
  - ses_ee92d3411ffegO3SXkXZjPvPsi#5 ses=ses_ee92d3411ffegO3SXkXZjPvPsi admitted=1791384714691 送模型=1791384714836 差=145ms step=1 首工具=null end=1791384718437(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/764（截断 700），根 34 个，深度不可判（孤儿/环）0 个
  -  session_1791384263200_rzxq2phyg 核=ses_ee92d3411ffegO3SXkXZjPvPsi origin=user status=idle name=未命名
  - # session_1791384311165_f03nw5c2j 核=ses_ee92cacbaffeyCeA7K3uxX6fbv origin=delegation status=running name=统计 modules 目录 py 文件数
  -  session_1791384254118_863u0j42s 核= origin=user status=idle name=未命名
  -  session_1791384245038_94en4lmzc 核= origin=user status=idle name=未命名
  -  session_1791384239958_gzjzre30i 核= origin=user status=idle name=未命名
  -  session_1791384152306_uq8mltdam 核= origin=user status=idle name=未命名
  -  session_1791384143208_hhkdomp6i 核= origin=user status=idle name=未命名
  -  session_1791384134131_psr6tt9mx 核= origin=user status=idle name=未命名
  -  session_1791384128730_lff7vpc5g 核= origin=user status=idle name=未命名
  - # session_1791384123878_mg1hneb4f 核=ses_eeae60be9ffeYYj8pjwbaM1Wfz origin=delegation status=idle name=执行任务U (@eureka subagent)
  -  session_1791384123871_0efpv1wha 核=ses_eeaebe9dcffe6x7FhFnLJV3kb8 origin=user status=idle name=分布式一致性模型与共识算法讨论
  -  session_1791384123864_6fjnitzto 核=ses_eeae30269ffexv36xweMhTI4fj origin=governance status=idle name=GN-004
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 10 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee92d3411ffegO3SXkXZjPvPsi [kernel] idle→busy @1791384292901（session.status）
  - ses_ee92d3411ffegO3SXkXZjPvPsi [kernel] busy→idle @1791384292902（session.status）
  - ses_ee92d3411ffegO3SXkXZjPvPsi [kernel] idle→busy @1791384676637（session.status）
  - ses_ee92d3411ffegO3SXkXZjPvPsi [kernel] busy→idle @1791384679210（session.status）
  - ses_ee92d3411ffegO3SXkXZjPvPsi [kernel] idle→busy @1791384695557（session.status）
  - ses_ee92d3411ffegO3SXkXZjPvPsi [kernel] busy→idle @1791384698766（session.status）
  - ses_ee92d3411ffegO3SXkXZjPvPsi [kernel] idle→busy @1791384714836（session.status）
  - ses_ee92d3411ffegO3SXkXZjPvPsi [kernel] busy→idle @1791384718513（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=6 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=614 p50=614 p99=614 max=614 B
  - message.updated: n=20 min=365 p50=391 p99=640 max=640 B
  - session.next.text.started: n=8 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=11 min=614 p50=681 p99=682 max=682 B
  - session.status: n=21 min=141 p50=141 p99=141 max=141 B
  - session.error: n=4 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=6 min=133 p50=133 p99=133 max=133 B
事件总数 451
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 1
  - [orphan] parent_not_in_nodes: parentId=session_1791384123465_kumby2mh7 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 199 条，seq 游标 353，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 172 / 聚合 223（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 504ms
核 KRL: FAILED，就绪耗时 504ms
桥 BRG: IDLE，就绪耗时 504ms
渲 RND: ACTIVE，就绪耗时 504ms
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
