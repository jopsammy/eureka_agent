eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T10:17:38.577Z
主进程 uptime: 00:12:14
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=509ms，T_path_ok=1500ms，判定时刻 2026-10-05T10:17:38.577Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T10:17:37.691Z（reportAge=886ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 509ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 86 次，最长 704ms，p50=137ms p99=704ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T10:07:55.161Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=1 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T10:17:38.202Z
链位 2 核 KRL: ACTIVE，末次应答 11ms，asOf 2026-10-05T10:17:38.202Z
链位 3 桥 BRG: IDLE，末次应答 79ms，asOf 2026-10-05T10:17:38.202Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T10:17:38.202Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T10:17:38.202Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T10:17:38.202Z
核 KRL: ACTIVE，末次应答 11ms，asOf 2026-10-05T10:17:38.202Z
桥 BRG: IDLE，末次应答 79ms，asOf 2026-10-05T10:17:38.202Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T10:17:38.202Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T10:17:38.202Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-05T10:07:46.466Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-05T10:07:45.903Z
U1: IDLE，末次活动 2026-10-05T09:07:44.815Z
U2: IDLE，末次活动 2026-10-05T10:05:47.066Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T10:17:37.691Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 9 条，采样口径=recent_main_fallback
  - 核=ses_ef5cd8d69ffeQ4NOXiLcQlw9LR 行=session_1791194752951_egcqvmgd9 GN-004/governance/idle
  - 核=ses_ef5d9021bffeYFkHFpgg3NGWBk 行=session_1791194752964_zmn31wf0i GN-004/governance/idle
  - 核=ses_ef5f887d5ffeeZ2RBXBlrDSg0H 行=session_1791194752978_sxbkismrp playwright 攻坚：打通 dev 活测手法 (@general subagent)/delegation/idle
  - 核=ses_ef7807c2bffevKzluc0hSWK9cG 行=session_1791194753022_rivxbs9oy GN-004/governance/idle
  - 核=ses_ef7a9fa82ffeJgfLTiH0kSdpWQ 行=session_1791194753035_41bshqvs1 F16-E5 渲染层对抗用例集 (@general subagent)/delegation/idle
  - 核=ses_ef78a96c6ffeR8OClSsncZHTDF 行=session_1791194752937_tq6awdcz2 GN-004/governance/idle
  - 核=ses_ef5974859ffeebIGRJu9QIDERH 行=session_1791194752740_c9xjwr88v GN-004/governance/idle
  - 核=ses_ef769872cffe1HildnJ5WbgRDG 行=session_1791194753010_b2kch8hmi GN-004/governance/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 1 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef474d858ffeZuTvVQG4sxx1TO#1 ses=ses_ef474d858ffeZuTvVQG4sxx1TO admitted=1791195036590 送模型=1791195036928 差=338ms step=null 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/764（截断 700），根 15 个，深度不可判（孤儿/环）0 个
  -  session_1791195017925_en1dvsioi 核=ses_ef474d858ffeZuTvVQG4sxx1TO origin=user status=idle name=未命名
  -  session_1791195008813_znzuwef3c 核= origin=user status=idle name=未命名
  -  session_1791194999689_3po9f0joq 核= origin=user status=idle name=未命名
  -  session_1791194994622_enhr6mjq6 核= origin=user status=idle name=未命名
  -  session_1791194906593_vsouh2d9h 核= origin=user status=idle name=未命名
  -  session_1791194897464_jrse8c336 核= origin=user status=idle name=未命名
  -  session_1791194888335_xcrbvsvtg 核= origin=user status=idle name=未命名
  -  session_1791194881936_a1e8gr7qy 核= origin=user status=idle name=未命名
  - # session_1791194753035_41bshqvs1 核=ses_ef7a9fa82ffeJgfLTiH0kSdpWQ origin=delegation status=idle name=F16-E5 渲染层对抗用例集 (@general subagent)
  - # session_1791194753022_rivxbs9oy 核=ses_ef7807c2bffevKzluc0hSWK9cG origin=governance status=idle name=GN-004
  - # session_1791194753010_b2kch8hmi 核=ses_ef769872cffe1HildnJ5WbgRDG origin=governance status=idle name=GN-004
  -  session_1791194752999_2vd6twysl 核=ses_ef5f195b6ffecU4HvKL04lVdR2 origin=user status=idle name=本机并发约束是否解除
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 12 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef474d858ffeZuTvVQG4sxx1TO [kernel] retry→busy @1791195044135（session.status）
  - ses_ef474d858ffeZuTvVQG4sxx1TO [kernel] busy→retry @1791195044256（session.status）
  - ses_ef474d858ffeZuTvVQG4sxx1TO [kernel] retry→busy @1791195052988（session.status）
  - ses_ef474d858ffeZuTvVQG4sxx1TO [kernel] busy→retry @1791195053178（session.status）
  - ses_ef474d858ffeZuTvVQG4sxx1TO [kernel] retry→busy @1791195071724（session.status）
  - ses_ef474d858ffeZuTvVQG4sxx1TO [kernel] busy→retry @1791195071878（session.status）
  - ses_ef474d858ffeZuTvVQG4sxx1TO [kernel] retry→busy @1791195106797（session.status）
  - ses_ef474d858ffeZuTvVQG4sxx1TO [kernel] busy→idle @1791195107124（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=2 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=530 p50=530 p99=530 max=530 B
  - session.updated: n=3 min=615 p50=615 p99=672 max=672 B
  - message.updated: n=4 min=360 p50=566 p99=1654 max=1654 B
  - session.next.text.started: n=1 min=225 p50=225 p99=225 max=225 B
  - session.status: n=16 min=141 p50=141 p99=142 max=142 B
  - session.diff: n=1 min=133 p50=133 p99=133 max=133 B
  - session.error: n=1 min=1182 p50=1182 p99=1182 max=1182 B
事件总数 29
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 37
  - [orphan] parent_not_in_nodes: parentId=session_1791194751759_udbixi8nu 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791194752081_ni0038ru9 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791194751759_udbixi8nu 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791194752081_ni0038ru9 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791194752081_ni0038ru9 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791194752133_op6ov7g08 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791194751773_dsb7ei07j 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791194751869_gga6yoy57 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791194751773_dsb7ei07j 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791194752081_ni0038ru9 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 24 条，seq 游标 29，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 8 / 聚合 2（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 515ms
核 KRL: ACTIVE，就绪耗时 515ms
桥 BRG: IDLE，就绪耗时 515ms
渲 RND: ACTIVE，就绪耗时 515ms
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
