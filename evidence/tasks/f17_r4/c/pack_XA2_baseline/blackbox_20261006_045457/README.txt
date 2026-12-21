eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T20:54:57.439Z
主进程 uptime: 00:03:36
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=501ms，T_path_ok=1500ms，判定时刻 2026-10-05T20:54:57.439Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T20:54:57.153Z（reportAge=286ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 501ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 10 次，最长 412ms，p50=79ms p99=412ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T20:53:35.819Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T20:54:57.152Z
链位 2 核 KRL: ACTIVE，末次应答 8ms，asOf 2026-10-05T20:54:57.152Z
链位 3 桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-05T20:54:57.152Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T20:54:57.152Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T20:54:57.152Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T20:54:57.152Z
核 KRL: ACTIVE，末次应答 8ms，asOf 2026-10-05T20:54:57.152Z
桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-05T20:54:57.152Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T20:54:57.152Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T20:54:57.152Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-05T20:53:32.899Z

模块活跃矩阵
------------
U0: UNKNOWN，末次活动 null，原因: runtime_param_unresolved
U1: UNKNOWN，末次活动 null，原因: runtime_param_unresolved
U2: UNKNOWN，末次活动 null，原因: runtime_param_unresolved
U3: UNKNOWN，末次活动 null，原因: runtime_param_unresolved
U6: UNKNOWN，末次活动 null，原因: runtime_param_unresolved
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T20:54:57.153Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（runtime_param_unresolved）
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 8 条，采样口径=recent_main_fallback
  - 核=ses_ef57fe893ffeZTNW2eCYXXk3To 行=session_1791233503776_ktvth98t6 F20R1-model-pin-test/delegation/idle
  - 核=ses_ef5878472ffeUGqEp54MUqQJhE 行=session_1791233503784_l6fa3axyr F20R1-FI3-无委派块-F20R1-1791176991/delegation/idle
  - 核=ses_ef587a4d6ffeG2NX93IobqOjRm 行=session_1791233503808_af0x9mst0 F20R1-B (@general subagent)/delegation/idle
  - 核=ses_ef587a59affeukINcIwqz505wJ 行=session_1791233503815_qu74qcvhi F20R1-A (@general subagent)/delegation/idle
  - 核=ses_ef57ca669ffeepRx6yu4ah6vd6 行=session_1791233503761_06vxso79f F20R1-A (@general subagent)/delegation/idle
  - 核=ses_ef57ca5a5ffePIAqW1GKTtuA97 行=session_1791233503768_nte7w2r6j F20R1-B (@general subagent)/delegation/idle
  - 核=ses_ef51f580cffevS5Ztgix16Q3oy 行=session_1791233503713_1qbwauin2 Child session - 2026-10-05T07:04:17.651Z/delegation/idle
  - 核=ses_ef4d2a110ffeToKs26vqjGcI3w 行=session_1791233503661_z18moc3qh Child session - 2026-10-05T08:28:05.231Z/delegation/idle

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/755（截断 691），根 30 个，深度不可判（孤儿/环）0 个
  - # session_1791233503864_xkbf6c1mo 核=ses_ef903d22cffdMw4Kks0KR5K7J6 origin=governance status=idle name=Homura
  - # session_1791233503853_ekilbbmpj 核=ses_ef903cea5ffdWoWvtfAXswb03C origin=governance status=idle name=GN-004
  - # session_1791233503845_7ic6l45m4 核=ses_ef903d440ffej0n9Ib1LfFQBV4 origin=governance status=idle name=Geass
  - # session_1791233503838_vgfjici64 核=ses_ef9034704ffer5qs4HcXhsfjWa origin=governance status=idle name=Geass
  - # session_1791233503830_sh8fougr8 核=ses_ef903454cffefaZnUTJLf5t1aI origin=governance status=idle name=Homura
  - # session_1791233503822_y7820kkmn 核=ses_ef903412bffd5xVx6x4yVbZcDx origin=governance status=idle name=GN-004
  - # session_1791233503815_qu74qcvhi 核=ses_ef587a59affeukINcIwqz505wJ origin=delegation status=idle name=F20R1-A (@general subagent)
  - # session_1791233503808_af0x9mst0 核=ses_ef587a4d6ffeG2NX93IobqOjRm origin=delegation status=idle name=F20R1-B (@general subagent)
  - # session_1791233503776_ktvth98t6 核=ses_ef57fe893ffeZTNW2eCYXXk3To origin=delegation status=idle name=F20R1-model-pin-test
  - # session_1791233503784_l6fa3axyr 核=ses_ef5878472ffeUGqEp54MUqQJhE origin=delegation status=idle name=F20R1-FI3-无委派块-F20R1-1791176991
  -  session_1791233503793_cmphhrh4z 核=ses_ef587f67dffe1CXxyUjHQdF2u4 origin=user status=idle name=停止链路机械活测注入
  - # session_1791233503768_nte7w2r6j 核=ses_ef57ca5a5ffePIAqW1GKTtuA97 origin=delegation status=idle name=F20R1-B (@general subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 0 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
事件总数 1
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 4
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791233503307_omuzmx2e2 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 1 条，seq 游标 0，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 0 / 聚合 0（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 501ms
核 KRL: ACTIVE，就绪耗时 501ms
桥 BRG: UNKNOWN，就绪耗时 —（全程未获就绪判定）
渲 RND: ACTIVE，就绪耗时 501ms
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
