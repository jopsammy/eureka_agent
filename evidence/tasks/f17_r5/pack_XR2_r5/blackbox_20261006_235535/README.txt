eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T15:55:35.403Z
主进程 uptime: 00:08:45
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=2b4bf598c8862dfe5c1bbef3ed6779e3

链与链线
--------
链线形态: continuous（PULSE AGE=595ms，T_path_ok=1500ms，判定时刻 2026-10-06T15:55:35.403Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T15:55:35.354Z（reportAge=49ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 595ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 227 次，最长 583ms，p50=152ms p99=535ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T15:49:12.292Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=5 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T15:55:34.758Z
链位 2 核 KRL: ACTIVE，末次应答 112ms，asOf 2026-10-06T15:55:34.758Z
链位 3 桥 BRG: ACTIVE，末次应答 175ms，asOf 2026-10-06T15:55:34.758Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T15:55:34.758Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T15:55:34.758Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T15:55:34.758Z
核 KRL: ACTIVE，末次应答 112ms，asOf 2026-10-06T15:55:34.758Z
桥 BRG: ACTIVE，末次应答 175ms，asOf 2026-10-06T15:55:34.758Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T15:55:34.758Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T15:55:34.758Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-06T15:49:06.532Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-06T15:49:06.314Z
U1: IDLE，末次活动 2026-10-06T15:01:07.289Z
U2: IDLE，末次活动 2026-10-06T15:49:06.548Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T15:55:35.354Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=93619s
委派子会话: 共 10 条，采样口径=recent_main_fallback
  - 核=ses_eee190066ffepP7prpUm8DwppL 行=session_1791301713889_83nwl7q4o b6-nat-a (@eureka subagent)/delegation/idle
  - 核=ses_eef33b41affePd1AQwxYQ1WpIb 行=session_1791301633510_u1m446rql f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eef33b9c6ffeFovULrgnbkhYdj 行=session_1791301633519_1hgd1t4pr f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eef33ae67ffeXsOdJ32TOfY08f 行=session_1791301633537_82981wgkm f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eef2e951effestT08KusOyX1G4 行=session_1791301633474_k0vvbuzxc f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eef2e9b19ffeoVLwXC9HVoRz99 行=session_1791301633483_hyzewuppq f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eef2ea191ffesKClwBE9KB4WVV 行=session_1791301633491_16yxld0u7 f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eef162309ffef5m8Y4uHjhi70w 行=session_1791301633384_fozprdtn8 f20w6-fg-c (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eee191a24ffepk4yXqd8UiKOEO#1 ses=ses_eee191a24ffepk4yXqd8UiKOEO admitted=1791301712345 送模型=1791301712421 差=76ms step=2 首工具=1791301713457 end=1791301731535(stop)
  - ses_eee190066ffepP7prpUm8DwppL#2 ses=ses_eee190066ffepP7prpUm8DwppL admitted=1791301713897 送模型=1791301713917 差=20ms step=2 首工具=1791301718359 end=1791301744344(stop)
  - ses_eee191a24ffepk4yXqd8UiKOEO#3 ses=ses_eee191a24ffepk4yXqd8UiKOEO admitted=1791301745989 送模型=1791301746461 差=472ms step=1 首工具=null end=1791301766798(stop)
  - ses_eee1613f8ffe9u9BPfC1hqgFCn#4 ses=ses_eee1613f8ffe9u9BPfC1hqgFCn admitted=1791301908612 送模型=1791301908814 差=202ms step=1 首工具=null end=1791301918193(stop)
  - ses_eee1613f8ffe9u9BPfC1hqgFCn#5 ses=ses_eee1613f8ffe9u9BPfC1hqgFCn admitted=1791301940462 送模型=1791301940758 差=296ms step=1 首工具=null end=1791301943580(stop)
  - ses_eee1613f8ffe9u9BPfC1hqgFCn#6 ses=ses_eee1613f8ffe9u9BPfC1hqgFCn admitted=1791301960867 送模型=1791301961130 差=263ms step=1 首工具=null end=1791301970407(stop)
  - ses_eee1613f8ffe9u9BPfC1hqgFCn#7 ses=ses_eee1613f8ffe9u9BPfC1hqgFCn admitted=1791301993607 送模型=1791301993891 差=284ms step=1 首工具=null end=进行中
  - ses_eee1613f8ffe9u9BPfC1hqgFCn#8 ses=ses_eee1613f8ffe9u9BPfC1hqgFCn admitted=1791302127396 送模型=1791302127415 差=19ms step=1 首工具=null end=1791302128897(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/765（截断 701），根 31 个，深度不可判（孤儿/环）0 个
  -  session_1791301891946_xmd24olho 核=ses_eee1613f8ffe9u9BPfC1hqgFCn origin=user status=idle name=未命名
  -  session_1791301882839_hswnapb0y 核= origin=user status=idle name=未命名
  -  session_1791301873738_zeypk6l37 核= origin=user status=idle name=未命名
  -  session_1791301868095_4sn7fh7vb 核= origin=user status=idle name=未命名
  -  session_1791301780369_km992g8e7 核= origin=user status=idle name=未命名
  -  session_1791301771276_ahw32g8xe 核= origin=user status=idle name=未命名
  -  session_1791301762194_8131frf6c 核= origin=user status=idle name=未命名
  -  session_1791301756264_gnlzy2o7z 核= origin=user status=idle name=未命名
  - # session_1791301713889_83nwl7q4o 核=ses_eee190066ffepP7prpUm8DwppL origin=delegation status=idle name=b6-nat-a (@eureka subagent)
  -  session_1791301707236_thhl5k8jt 核=ses_eee191a24ffepk4yXqd8UiKOEO origin=user status=idle name=New session - 2026-10-06T15:48:27.227Z
  - # session_1791301633537_82981wgkm 核=ses_eef33ae67ffeXsOdJ32TOfY08f origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791301633529_ea3l0e8u7 核=ses_eef332891ffeNINawo6MjrGbJZ origin=user status=idle name=分布式系统一致性模型与共识算法讨论
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 16 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eee1613f8ffe9u9BPfC1hqgFCn [kernel] null→busy @1791301908814（session.status）
  - ses_eee1613f8ffe9u9BPfC1hqgFCn [kernel] busy→idle @1791301918519（session.status）
  - ses_eee1613f8ffe9u9BPfC1hqgFCn [kernel] idle→busy @1791301940758（session.status）
  - ses_eee1613f8ffe9u9BPfC1hqgFCn [kernel] busy→idle @1791301943592（session.status）
  - ses_eee1613f8ffe9u9BPfC1hqgFCn [kernel] idle→busy @1791301961130（session.status）
  - ses_eee1613f8ffe9u9BPfC1hqgFCn [kernel] busy→idle @1791301970766（session.status）
  - ses_eee1613f8ffe9u9BPfC1hqgFCn [kernel] idle→busy @1791301993891（session.status）
  - ses_eee1613f8ffe9u9BPfC1hqgFCn [kernel] busy→idle @1791302128912（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=2 min=80 p50=80 p99=80 max=80 B
  - session.created: n=3 min=547 p50=598 p99=612 max=612 B
  - session.updated: n=29 min=612 p50=692 p99=755 max=755 B
  - message.updated: n=53 min=365 p50=571 p99=648 max=648 B
  - session.next.text.started: n=15 min=225 p50=225 p99=225 max=225 B
  - session.status: n=41 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=17 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=10 min=243 p50=243 p99=243 max=243 B
事件总数 1126
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=430ms p95=430ms max=430ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 1
  - [orphan] parent_not_in_nodes: parentId=session_1791301633014_4y5825kuj 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 144 条，seq 游标 206，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 99 / 聚合 926（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 505ms
核 KRL: ACTIVE，就绪耗时 505ms
桥 BRG: IDLE，就绪耗时 505ms
渲 RND: ACTIVE，就绪耗时 505ms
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
