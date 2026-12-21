eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T15:01:03.837Z
主进程 uptime: 00:08:24
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=2b4bf598c8862dfe5c1bbef3ed6779e3

链与链线
--------
链线形态: continuous（PULSE AGE=814ms，T_path_ok=1500ms，判定时刻 2026-10-06T15:01:03.837Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T15:01:03.516Z（reportAge=321ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 814ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 151 次，最长 2054ms，p50=188ms p99=1522ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T14:54:57.130Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=5 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T15:01:03.516Z
链位 2 核 KRL: ACTIVE，末次应答 14ms，asOf 2026-10-06T15:01:03.516Z
链位 3 桥 BRG: ACTIVE，末次应答 273ms，asOf 2026-10-06T15:01:03.516Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T15:01:03.516Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T15:01:03.516Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T15:01:03.516Z
核 KRL: ACTIVE，末次应答 14ms，asOf 2026-10-06T15:01:03.516Z
桥 BRG: ACTIVE，末次应答 273ms，asOf 2026-10-06T15:01:03.516Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T15:01:03.516Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T15:01:03.516Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-06T14:54:52.673Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-06T14:54:51.713Z
U1: IDLE，末次活动 2026-10-06T14:50:22.343Z
U2: IDLE，末次活动 2026-10-06T14:54:52.734Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T15:01:03.516Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=90348s
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_eee481229ffeMPuEascJZov4FZ 行=session_1791298644590_h99vd6my9 GN-004/governance/idle
  - 核=ses_eee490b66ffevHzzz4YLIC5XBw 行=session_1791298565340_0mq1t35ox Nested eureka probe (@eureka subagent)/delegation/idle
  - 核=ses_eee4910e4ffeKngscPbMRfQfVp 行=session_1791298563924_lzm6q31sn E8NEST-A2 nest subagent (@eureka subagent)/delegation/idle
  - 核=ses_eef6d49fbffeEB5Wiq9t1a7pCd 行=session_1791298383468_1syl19nf8 f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eef6d4f59ffe9r9p6fuN6Mfieg 行=session_1791298383478_zsz2lln35 f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eef6d558fffeFp7Of05eFfdtST 行=session_1791298383487_qt9c84n26 f20w6-bg-a (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eee49344effeOKOuWsX7aeZcOO#1 ses=ses_eee49344effeOKOuWsX7aeZcOO admitted=1791298560655 送模型=1791298560749 差=94ms step=2 首工具=1791298563218 end=1791298571235(stop)
  - ses_eee4910e4ffeKngscPbMRfQfVp#2 ses=ses_eee4910e4ffeKngscPbMRfQfVp admitted=1791298563933 送模型=1791298563947 差=14ms step=2 首工具=1791298565174 end=1791298568713(stop)
  - ses_eee490b66ffevHzzz4YLIC5XBw#3 ses=ses_eee490b66ffevHzzz4YLIC5XBw admitted=1791298565352 送模型=1791298565384 差=32ms step=1 首工具=null end=1791298566340(stop)
  - ses_eee48b431ffeSJQnXas3MH2uNI#4 ses=ses_eee48b431ffeSJQnXas3MH2uNI admitted=1791298591135 送模型=1791298591388 差=253ms step=1 首工具=null end=1791298602570(stop)
  - ses_eee482e42ffeEx3pBZ4fp01cOx#5 ses=ses_eee482e42ffeEx3pBZ4fp01cOx admitted=1791298627286 送模型=1791298627579 差=293ms step=1 首工具=null end=1791298634217(stop)
  - ses_eee48b431ffeSJQnXas3MH2uNI#6 ses=ses_eee48b431ffeSJQnXas3MH2uNI admitted=1791298632321 送模型=1791298632507 差=186ms step=1 首工具=null end=1791298643974(stop)
  - ses_eee481229ffeMPuEascJZov4FZ#7 ses=ses_eee481229ffeMPuEascJZov4FZ admitted=1791298644858 送模型=1791298645249 差=391ms step=6 首工具=1791298657128 end=1791298855346(tool-calls)
  - ses_eee48b431ffeSJQnXas3MH2uNI#8 ses=ses_eee48b431ffeSJQnXas3MH2uNI admitted=1791298849224 送模型=1791298849246 差=22ms step=1 首工具=null end=1791298851022(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/762（截断 698），根 25 个，深度不可判（孤儿/环）0 个
  -  session_1791298501748_uiimw5pcx 核=ses_eee48b431ffeSJQnXas3MH2uNI origin=user status=idle name=未命名
  - # session_1791298644590_h99vd6my9 核=ses_eee481229ffeMPuEascJZov4FZ origin=governance status=idle name=GN-004
  -  session_1791298621983_uypxt9jb7 核=ses_eee482e42ffeEx3pBZ4fp01cOx origin=user status=idle name=New session - 2026-10-06T14:57:01.885Z
  - ## session_1791298565340_0mq1t35ox 核=ses_eee490b66ffevHzzz4YLIC5XBw origin=delegation status=idle name=Nested eureka probe (@eureka subagent)
  - # session_1791298563924_lzm6q31sn 核=ses_eee4910e4ffeKngscPbMRfQfVp origin=delegation status=idle name=E8NEST-A2 nest subagent (@eureka subagent)
  -  session_1791298554815_g07kaht41 核=ses_eee49344effeOKOuWsX7aeZcOO origin=user status=idle name=New session - 2026-10-06T14:55:54.801Z
  - # session_1791298383487_qt9c84n26 核=ses_eef6d558fffeFp7Of05eFfdtST origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791298383478_zsz2lln35 核=ses_eef6d4f59ffe9r9p6fuN6Mfieg origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791298383468_1syl19nf8 核=ses_eef6d49fbffeEB5Wiq9t1a7pCd origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791298383458_ng6ut65ml 核=ses_eef6d697cffebfWpQegkpf5Gv4 origin=user status=idle name=三步顺序子代理任务执行与结果报告
  -  session_1791298383445_xwe723h5n 核=ses_eef68cc74ffe7CTwsSYf9bcZ2w origin=user status=idle name=写入 S2 步1 状态锚点文件
  -  session_1791298383433_99e56g3gc 核=ses_eef68b944ffePTf7dE3yeeGxEP origin=user status=idle name=写入 S2:步2 状态锚点 JSON
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 19 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eee48b431ffeSJQnXas3MH2uNI [kernel] busy→idle @1791298602979（session.status）
  - ses_eee482e42ffeEx3pBZ4fp01cOx [kernel] null→busy @1791298627579（session.status）
  - ses_eee48b431ffeSJQnXas3MH2uNI [kernel] idle→busy @1791298632507（session.status）
  - ses_eee482e42ffeEx3pBZ4fp01cOx [kernel] busy→idle @1791298634613（session.status）
  - ses_eee48b431ffeSJQnXas3MH2uNI [kernel] busy→idle @1791298644193（session.status）
  - ses_eee481229ffeMPuEascJZov4FZ [kernel] null→busy @1791298645249（session.status）
  - ses_eee48b431ffeSJQnXas3MH2uNI [kernel] idle→busy @1791298849246（session.status）
  - ses_eee48b431ffeSJQnXas3MH2uNI [kernel] busy→idle @1791298851051（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=3 min=80 p50=80 p99=80 max=80 B
  - session.created: n=6 min=593 p50=611 p99=615 max=615 B
  - message.updated: n=73 min=365 p50=571 p99=653 max=653 B
  - session.next.text.started: n=20 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=36 min=611 p50=687 p99=767 max=767 B
  - session.status: n=51 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=22 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
事件总数 2493
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=2 p50=704ms p95=704ms max=704ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1791298382918_rate8jz1s 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791298382918_rate8jz1s 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791298382918_rate8jz1s 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 349，首行 seq 66，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 176 / 聚合 2127（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 502ms
核 KRL: ACTIVE，就绪耗时 502ms
桥 BRG: IDLE，就绪耗时 1020ms
渲 RND: ACTIVE，就绪耗时 502ms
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
