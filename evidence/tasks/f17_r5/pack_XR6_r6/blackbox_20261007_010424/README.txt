eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T17:04:24.745Z
主进程 uptime: 00:07:14
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=2b4bf598c8862dfe5c1bbef3ed6779e3

链与链线
--------
链线形态: continuous（PULSE AGE=606ms，T_path_ok=1500ms，判定时刻 2026-10-06T17:04:24.745Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T17:04:23.551Z（reportAge=1194ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 606ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 222 次，最长 640ms，p50=213ms p99=605ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T16:59:25.844Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T17:04:23.551Z
链位 2 核 KRL: ACTIVE，末次应答 336ms，asOf 2026-10-06T17:04:23.551Z
链位 3 桥 BRG: ACTIVE，末次应答 764ms，asOf 2026-10-06T17:04:23.551Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T17:04:23.551Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T17:04:23.551Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T17:04:23.551Z
核 KRL: ACTIVE，末次应答 336ms，asOf 2026-10-06T17:04:23.551Z
桥 BRG: ACTIVE，末次应答 764ms，asOf 2026-10-06T17:04:23.551Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T17:04:23.551Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T17:04:23.551Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 0ms，asOf 2026-10-06T16:59:32.989Z

模块活跃矩阵
------------
U0: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U1: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U2: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U3: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U6: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T17:04:23.551Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 8 条，采样口径=recent_main_fallback
  - 核=ses_eef03dc2effef8hkLdmTLgGyJJ 行=session_1791305853618_cfuhxo8p0 E8 nested probe (@eureka subagent)/delegation/idle
  - 核=ses_eef03e22effeXtDGjT20uveecF 行=session_1791305853609_rj1gh0g6e E8NEST-A2 nested task (@eureka subagent)/delegation/idle
  - 核=ses_eef02a44dffehEjQOsZzSFGUha 行=session_1791305853572_jzj4vmzn2 f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eef02aa88ffeRgcX4QtOElWr0k 行=session_1791305853582_m6qktx6y3 f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eef02afb8ffe14XE81d3j90QqZ 行=session_1791305853592_le1twd4p1 f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef16cffepWf8SNC2syBzPg 行=session_1791305853512_seg49dgvk f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef8c1ffeCDF3i84fR2DfDK 行=session_1791305853521_dt7cwxfa4 f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef777ffebz5UNQJFOwRc8U 行=session_1791305853533_4aw2b0ubk f20w6-bg-b (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 6 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eedd5d35dffeTtVQ3TXuMc8Ahx#1 ses=ses_eedd5d35dffeTtVQ3TXuMc8Ahx admitted=1791306118913 送模型=1791306118933 差=20ms step=1 首工具=null end=1791306120603(stop)
  - ses_eedd5d35dffeTtVQ3TXuMc8Ahx#2 ses=ses_eedd5d35dffeTtVQ3TXuMc8Ahx admitted=1791306136789 送模型=1791306136988 差=199ms step=1 首工具=null end=1791306140822(stop)
  - ses_eedd5d35dffeTtVQ3TXuMc8Ahx#3 ses=ses_eedd5d35dffeTtVQ3TXuMc8Ahx admitted=1791306157655 送模型=1791306157899 差=244ms step=1 首工具=null end=1791306163474(stop)
  - ses_eedd5d35dffeTtVQ3TXuMc8Ahx#4 ses=ses_eedd5d35dffeTtVQ3TXuMc8Ahx admitted=1791306194633 送模型=1791306194992 差=359ms step=1 首工具=null end=1791306199776(stop)
  - ses_eedd5d35dffeTtVQ3TXuMc8Ahx#5 ses=ses_eedd5d35dffeTtVQ3TXuMc8Ahx admitted=1791306222865 送模型=1791306223148 差=283ms step=1 首工具=null end=1791306229816(stop)
  - ses_eedd5d35dffeTtVQ3TXuMc8Ahx#6 ses=ses_eedd5d35dffeTtVQ3TXuMc8Ahx admitted=1791306249211 送模型=1791306249438 差=227ms step=1 首工具=null end=1791306255581(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/763（截断 699），根 30 个，深度不可判（孤儿/环）0 个
  -  session_1791306103215_nz5hgt5x5 核=ses_eedd5d35dffeTtVQ3TXuMc8Ahx origin=user status=idle name=未命名
  -  session_1791306094111_k0uoh2iqn 核= origin=user status=idle name=未命名
  -  session_1791306084973_0qeefmtif 核= origin=user status=idle name=未命名
  -  session_1791306079889_jbct22tz3 核= origin=user status=idle name=未命名
  -  session_1791305992519_8lzz7af6k 核= origin=user status=idle name=未命名
  -  session_1791305983405_ii439hfrg 核= origin=user status=idle name=未命名
  -  session_1791305974307_m1z8bcm6h 核= origin=user status=idle name=未命名
  -  session_1791305968608_wpw4xwgst 核= origin=user status=idle name=未命名
  - ## session_1791305853618_cfuhxo8p0 核=ses_eef03dc2effef8hkLdmTLgGyJJ origin=delegation status=idle name=E8 nested probe (@eureka subagent)
  - # session_1791305853609_rj1gh0g6e 核=ses_eef03e22effeXtDGjT20uveecF origin=delegation status=idle name=E8NEST-A2 nested task (@eureka subagent)
  -  session_1791305853600_6ptzij4kb 核=ses_eef03f741ffe6FfdyB7GgVG6cG origin=user status=idle name=嵌套 eureka 子代理返回 NEEDLE-E8NEST-L2
  - # session_1791305853592_le1twd4p1 核=ses_eef02afb8ffe14XE81d3j90QqZ origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 12 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eedd5d35dffeTtVQ3TXuMc8Ahx [kernel] idle→busy @1791306157899（session.status）
  - ses_eedd5d35dffeTtVQ3TXuMc8Ahx [kernel] busy→idle @1791306163778（session.status）
  - ses_eedd5d35dffeTtVQ3TXuMc8Ahx [kernel] idle→busy @1791306194992（session.status）
  - ses_eedd5d35dffeTtVQ3TXuMc8Ahx [kernel] busy→idle @1791306200078（session.status）
  - ses_eedd5d35dffeTtVQ3TXuMc8Ahx [kernel] idle→busy @1791306223148（session.status）
  - ses_eedd5d35dffeTtVQ3TXuMc8Ahx [kernel] busy→idle @1791306230126（session.status）
  - ses_eedd5d35dffeTtVQ3TXuMc8Ahx [kernel] idle→busy @1791306249438（session.status）
  - ses_eedd5d35dffeTtVQ3TXuMc8Ahx [kernel] busy→idle @1791306255888（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=2 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=613 p50=613 p99=613 max=613 B
  - message.updated: n=36 min=365 p50=571 p99=641 max=641 B
  - session.next.text.started: n=12 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=19 min=613 p50=693 p99=694 max=694 B
  - session.status: n=30 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=12 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=6 min=243 p50=243 p99=243 max=243 B
事件总数 494
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 1
  - [orphan] parent_not_in_nodes: parentId=session_1791305853138_n6pw07sv1 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 90 条，seq 游标 132，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 67 / 聚合 368（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 501ms
核 KRL: ACTIVE，就绪耗时 501ms
桥 BRG: IDLE，就绪耗时 501ms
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
