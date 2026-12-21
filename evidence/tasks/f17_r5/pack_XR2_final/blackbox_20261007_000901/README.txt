eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T16:09:01.150Z
主进程 uptime: 00:07:33
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=2b4bf598c8862dfe5c1bbef3ed6779e3

链与链线
--------
链线形态: continuous（PULSE AGE=511ms，T_path_ok=1500ms，判定时刻 2026-10-06T16:09:01.150Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T16:09:00.296Z（reportAge=854ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 511ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 229 次，最长 883ms，p50=196ms p99=637ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T16:05:37.598Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T16:09:00.808Z
链位 2 核 KRL: ACTIVE，末次应答 9ms，asOf 2026-10-06T16:09:00.808Z
链位 3 桥 BRG: ACTIVE，末次应答 247ms，asOf 2026-10-06T16:09:00.808Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T16:09:00.808Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T16:09:00.808Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T16:09:00.808Z
核 KRL: ACTIVE，末次应答 9ms，asOf 2026-10-06T16:09:00.808Z
桥 BRG: ACTIVE，末次应答 247ms，asOf 2026-10-06T16:09:00.808Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T16:09:00.808Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T16:09:00.808Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-06T16:03:40.233Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-06T16:03:39.490Z
U1: IDLE，末次活动 2026-10-06T15:01:07.289Z
U2: IDLE，末次活动 2026-10-06T16:03:39.960Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T16:09:00.296Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=94425s
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_eef162309ffef5m8Y4uHjhi70w 行=session_1791302511411_9jksynd2y f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eef16294affe9rYeX5kyC3JVHO 行=session_1791302511421_7nr0mdhhh f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eef163031ffe3YJOg3EV6U9F1c 行=session_1791302511430_ihzob9eez f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eef0c41d5ffey8T4dj8Z90uFvN 行=session_1791302511391_tsan1w5wc 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_eef0c4a4affebkjm1XWCY5B4Gr 行=session_1791302511381_ntdhwet4l 执行任务T (@eureka subagent)/delegation/idle
  - 核=ses_eef03dc2effef8hkLdmTLgGyJJ 行=session_1791302511361_6v4pn86fc E8 nested probe (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 11 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eee091d6bffentJikHPLb6idI3#4 ses=ses_eee091d6bffentJikHPLb6idI3 admitted=1791302758673 送模型=1791302758916 差=243ms step=1 首工具=null end=1791302771772(stop)
  - ses_eee089a8cffeSwjeYusa5Pi1XM#5 ses=ses_eee089a8cffeSwjeYusa5Pi1XM admitted=1791302793172 送模型=1791302793438 差=266ms step=2 首工具=1791302796267 end=1791302797890(stop)
  - ses_eee091d6bffentJikHPLb6idI3#6 ses=ses_eee091d6bffentJikHPLb6idI3 admitted=1791302803333 送模型=1791302803553 差=220ms step=1 首工具=null end=1791302810896(stop)
  - ses_eee091d6bffentJikHPLb6idI3#7 ses=ses_eee091d6bffentJikHPLb6idI3 admitted=1791302832686 送模型=1791302832970 差=284ms step=1 首工具=null end=1791302841586(stop)
  - ses_eee091d6bffentJikHPLb6idI3#8 ses=ses_eee091d6bffentJikHPLb6idI3 admitted=1791302865363 送模型=1791302865552 差=189ms step=1 首工具=null end=进行中
  - ses_eee091d6bffentJikHPLb6idI3#9 ses=ses_eee091d6bffentJikHPLb6idI3 admitted=1791302895549 送模型=1791302895576 差=27ms step=1 首工具=null end=1791302896816(stop)
  - ses_eee091d6bffentJikHPLb6idI3#10 ses=ses_eee091d6bffentJikHPLb6idI3 admitted=1791302915002 送模型=1791302915308 差=306ms step=1 首工具=null end=1791302923355(stop)
  - ses_eee067076ffePUmwaT7zV4ls9b#11 ses=ses_eee067076ffePUmwaT7zV4ls9b admitted=1791302934936 送模型=1791302934936 差=0ms step=2 首工具=1791302938368 end=1791302939724(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/761（截断 697），根 29 个，深度不可判（孤儿/环）0 个
  -  session_1791302930403_nrc569yhh 核=ses_eee067076ffePUmwaT7zV4ls9b origin=user status=idle name=New session - 2026-10-06T16:08:50.313Z
  -  session_1791302725868_9aa0tvk11 核=ses_eee091d6bffentJikHPLb6idI3 origin=user status=idle name=未命名
  -  session_1791302788544_ekzac0fyw 核=ses_eee089a8cffeSwjeYusa5Pi1XM origin=user status=idle name=New session - 2026-10-06T16:06:28.467Z
  -  session_1791302719787_7z98t2cnz 核= origin=user status=idle name=未命名
  -  session_1791302673806_ov7yug5j7 核=ses_eee0a5ac4ffeIxSyaqV1Vual24 origin=user status=idle name=New session - 2026-10-06T16:04:33.723Z
  -  session_1791302629244_p18qhe3js 核= origin=user status=idle name=未命名
  -  session_1791302511470_zubi87auf 核=ses_eef21c287ffecmzzRzGa2Ra727 origin=user status=idle name=Exact pong reply request
  -  session_1791302511459_ovutumfoy 核=ses_eef2065beffe62Kd1sXoAEEoPy origin=user status=idle name=Reply with exactly: pa
  -  session_1791302511449_wc43tlxek 核=ses_eef205c14ffelUVUA02mnn4Dgd origin=user status=idle name=Request to reply "pb"
  -  session_1791302511440_fjd3m424n 核=ses_eef1d5360ffeCEp4y5FvOY0yrn origin=user status=idle name=Request to reply with exactly p5
  - # session_1791302511430_ihzob9eez 核=ses_eef163031ffe3YJOg3EV6U9F1c origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791302511421_7nr0mdhhh 核=ses_eef16294affe9rYeX5kyC3JVHO origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 22 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eee091d6bffentJikHPLb6idI3 [kernel] idle→busy @1791302832970（session.status）
  - ses_eee091d6bffentJikHPLb6idI3 [kernel] busy→idle @1791302841867（session.status）
  - ses_eee091d6bffentJikHPLb6idI3 [kernel] idle→busy @1791302865552（session.status）
  - ses_eee091d6bffentJikHPLb6idI3 [kernel] busy→idle @1791302896836（session.status）
  - ses_eee091d6bffentJikHPLb6idI3 [kernel] idle→busy @1791302915308（session.status）
  - ses_eee091d6bffentJikHPLb6idI3 [kernel] busy→idle @1791302923613（session.status）
  - ses_eee067076ffePUmwaT7zV4ls9b [kernel] null→busy @1791302934936（session.status）
  - ses_eee067076ffePUmwaT7zV4ls9b [kernel] busy→idle @1791302939976（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=2 min=80 p50=80 p99=80 max=80 B
  - session.next.tool.success: n=4 min=397 p50=409 p99=409 max=409 B
  - session.next.step.ended: n=14 min=361 p50=363 p99=370 max=370 B
  - message.updated: n=76 min=365 p50=571 p99=651 max=651 B
  - session.status: n=60 min=141 p50=141 p99=141 max=141 B
  - subagent-start: n=1 min=311 p50=311 p99=311 max=311 B
  - session.updated: n=38 min=612 p50=688 p99=755 max=755 B
  - session.diff: n=24 min=133 p50=133 p99=133 max=133 B
事件总数 1185
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 2
  - [orphan] parent_not_in_nodes: parentId=session_1791302510870_bj5cisec8 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791302510870_bj5cisec8 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 198 条，seq 游标 284，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 138 / 聚合 909（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 504ms
核 KRL: ACTIVE，就绪耗时 504ms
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
