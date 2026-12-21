eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T18:38:52.820Z
主进程 uptime: 00:05:56
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=534ms，T_path_ok=1500ms，判定时刻 2026-10-05T18:38:52.820Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T18:38:52.134Z（reportAge=686ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 534ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 236 次，最长 496ms，p50=122ms p99=417ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T18:35:11.906Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T18:38:52.716Z
链位 2 核 KRL: ACTIVE，末次应答 8ms，asOf 2026-10-05T18:38:52.716Z
链位 3 桥 BRG: ACTIVE，末次应答 3ms，asOf 2026-10-05T18:38:52.716Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T18:38:52.716Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T18:38:52.716Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T18:38:52.716Z
核 KRL: ACTIVE，末次应答 8ms，asOf 2026-10-05T18:38:52.716Z
桥 BRG: ACTIVE，末次应答 3ms，asOf 2026-10-05T18:38:52.716Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T18:38:52.716Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T18:38:52.716Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-05T18:35:08.469Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-05T18:35:07.999Z
U1: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T18:38:52.134Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=17016s
委派子会话: 共 18 条，采样口径=recent_main_fallback
  - 核=ses_f0f95e53dffe2LUF6XisNItKVt 行=session_1790739880777_s3h7s0hdf Web search OpenAI release/delegation/idle
  - 核=ses_f0f26c108ffedKSGF8X6zF3J0I 行=session_1790747164473_eoiluyio9 Count py files in modules/delegation/idle
  - 核=ses_f0f26bfbdffe0UxSkcH8ZIaXsc 行=session_1790747164791_f5dacjw3q Count py files in test_reports/delegation/idle
  - 核=ses_ef363b441ffeja1offcs2ZjV5G 行=session_1791225199484_auvmdg9l4 统计modules顶层py文件 (@explore subagent)/delegation/succeeded
  - 核=ses_ef364ca67ffe0bFSiQUKcjtnvk 行=session_1791225199492_7f3jdryb3 统计modules顶层py文件 (@explore subagent)/delegation/succeeded
  - 核=ses_ef365c622ffepCc1ZwfKDCagGH 行=session_1791225199500_qy3idicxs 统计modules顶层py文件 (@explore subagent)/delegation/succeeded
  - 核=ses_ef9086816ffeCjMBMNyWVbC64m 行=session_1791225199806_3d4465ql0 顶层A委派2个写md (@general subagent)/delegation/idle
  - 核=ses_ef9086601ffdY5iOWl9kLye0t3 行=session_1791225199813_hknupp2nh 顶层C委派2个写md (@general subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 6 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_f0f968ad3ffe8fQQt199wieJjn#1 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791225396585 送模型=1791225396647 差=62ms step=1 首工具=null end=1791225398718(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#2 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791225417509 送模型=1791225417721 差=212ms step=1 首工具=null end=1791225423727(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#3 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791225442553 送模型=1791225442830 差=277ms step=1 首工具=null end=1791225448732(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#4 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791225466049 送模型=1791225466121 差=72ms step=1 首工具=null end=1791225472549(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#5 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791225490467 送模型=1791225490682 差=215ms step=1 首工具=null end=1791225498195(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#6 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791225517212 送模型=1791225517470 差=258ms step=1 首工具=null end=1791225524052(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/755（截断 691），根 27 个，深度不可判（孤儿/环）0 个
  -  session_1790739802504_oy505msi7 核=ses_f0f968ad3ffe8fQQt199wieJjn origin=user status=idle name=未命名
  -  session_1791225199853_rl9s07hof 核=ses_ef9190258ffeg4URzpCAn0vMOz origin=user status=idle name=Subagent 委派写 md 并验证 sha256 拼接
  - # session_1791225199845_5fyo6ry0b 核=ses_ef90ad1a1ffe1xH2zKKvAMPRxM origin=delegation status=idle name=写md并回传sha256 A (@general subagent)
  - # session_1791225199835_g2ia5zgn4 核=ses_ef90acff8ffeKsco2ufkXEYX85 origin=delegation status=idle name=写md并回传sha256 B (@general subagent)
  - # session_1791225199828_kyik0a123 核=ses_ef90acedeffd077158gZBUyW2P origin=delegation status=idle name=写md并回传sha256 C (@general subagent)
  - # session_1791225199820_djg03v7jl 核=ses_ef9086795ffdWbdDpQ2LdiKy5e origin=delegation status=idle name=顶层B委派2个写md (@general subagent)
  - # session_1791225199813_hknupp2nh 核=ses_ef9086601ffdY5iOWl9kLye0t3 origin=delegation status=idle name=顶层C委派2个写md (@general subagent)
  - # session_1791225199806_3d4465ql0 核=ses_ef9086816ffeCjMBMNyWVbC64m origin=delegation status=idle name=顶层A委派2个写md (@general subagent)
  -  session_1791225199799_6wjdz6oij 核=ses_ef90d1f7bffeJq4Uefk31VKYIp origin=user status=idle name=验证裁决模块是否正常
  - # session_1791225199793_jrc62sgbo 核=ses_ef903d22cffdMw4Kks0KR5K7J6 origin=governance status=idle name=Homura
  - # session_1791225199783_w2ran2007 核=ses_ef903cea5ffdWoWvtfAXswb03C origin=governance status=idle name=GN-004
  - # session_1791225199775_wfvnhs0f2 核=ses_ef903d440ffej0n9Ib1LfFQBV4 origin=governance status=idle name=Geass
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 15 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791225442830（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791225449020（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791225466121（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791225472860（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791225490682（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791225498618（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791225517470（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791225524353（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - message.updated: n=36 min=365 p50=571 p99=643 max=643 B
  - session.next.text.started: n=12 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=18 min=685 p50=685 p99=685 max=685 B
  - session.status: n=30 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=12 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=6 min=243 p50=243 p99=243 max=243 B
  - session.next.text.delta: n=448 min=237 p50=242 p99=245 max=248 B
事件总数 575
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 6
  - [orphan] parent_not_in_nodes: parentId=session_1791225199286_26morqilv 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791225199286_26morqilv 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791225199286_26morqilv 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791225199286_26morqilv 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791225199286_26morqilv 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791225199286_26morqilv 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 108 条，seq 游标 149，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 66 / 聚合 454（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 509ms
核 KRL: ACTIVE，就绪耗时 509ms
桥 BRG: IDLE，就绪耗时 509ms
渲 RND: ACTIVE，就绪耗时 509ms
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
