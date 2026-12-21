eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T06:39:11.261Z
主进程 uptime: 00:06:36
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=9f55b22a509b260d8f8e449f8780747f

链与链线
--------
链线形态: continuous（PULSE AGE=1001ms，T_path_ok=1500ms，判定时刻 2026-10-07T06:39:11.261Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T06:39:10.261Z（reportAge=1000ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1001ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 88 次，最长 1171ms，p50=259ms p99=1171ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T06:35:06.121Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=3 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T06:39:10.882Z
链位 2 核 KRL: ACTIVE，末次应答 8ms，asOf 2026-10-07T06:39:10.882Z
链位 3 桥 BRG: ACTIVE，末次应答 157ms，asOf 2026-10-07T06:39:10.882Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T06:39:10.882Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T06:39:10.882Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T06:39:10.882Z
核 KRL: ACTIVE，末次应答 8ms，asOf 2026-10-07T06:39:10.882Z
桥 BRG: ACTIVE，末次应答 157ms，asOf 2026-10-07T06:39:10.882Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T06:39:10.882Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T06:39:10.882Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-07T06:34:58.481Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T06:34:58.239Z
U1: IDLE，末次活动 2026-10-07T06:28:39.550Z
U2: IDLE，末次活动 2026-10-07T06:34:58.430Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T06:39:10.261Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=146635s
委派子会话: 共 5 条，采样口径=recent_main_fallback
  - 核=ses_eeaeacd53ffeXzDD2AkfL215X9 行=session_1791355149923_14mlzmgtt Execute task U (@eureka subagent)/delegation/idle
  - 核=ses_eeaeaf9fdffe3CbTXxWteS8O9b 行=session_1791355062543_e4c9t3qd9 统计modules目录py文件数/delegation/succeeded
  - 核=ses_eeaead594ffev9T486S7m8pr58 行=session_1791355132232_3ml8q9ore f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_eeaeacf65ffeh1OtcJiysn2rAR 行=session_1791355147208_5gip8upwc f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_eee490b66ffevHzzz4YLIC5XBw 行=session_1791354780860_ium1ze4vp Nested eureka probe (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 9 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eeaebe9dcffe6x7FhFnLJV3kb8#2 ses=ses_eeaebe9dcffe6x7FhFnLJV3kb8 admitted=1791355027182 送模型=1791355027605 差=423ms step=1 首工具=null end=1791355037464(stop)
  - ses_eeaeb63a6ffeR50G6ijZpaGE0N#3 ses=ses_eeaeb63a6ffeR50G6ijZpaGE0N admitted=1791355038965 送模型=1791355039149 差=184ms step=2 首工具=1791355043901 end=1791355046225(stop)
  - ses_eeaebe9dcffe6x7FhFnLJV3kb8#4 ses=ses_eeaebe9dcffe6x7FhFnLJV3kb8 admitted=1791355059857 送模型=1791355060230 差=373ms step=2 首工具=1791355066617 end=1791355102708(stop)
  - ses_eeaeaf9fdffe3CbTXxWteS8O9b#5 ses=ses_eeaeaf9fdffe3CbTXxWteS8O9b admitted=1791355067068 送模型=1791355067421 差=353ms step=3 首工具=1791355074530 end=1791355096009(stop)
  - ses_eeaeaf76affeL64E2Ej8sMytvx#6 ses=ses_eeaeaf76affeL64E2Ej8sMytvx admitted=1791355098294 送模型=1791355098641 差=347ms step=3 首工具=1791355132161 end=1791355148248(tool-calls)
  - ses_eeaead594ffev9T486S7m8pr58#7 ses=ses_eeaead594ffev9T486S7m8pr58 admitted=1791355132594 送模型=1791355133721 差=1127ms step=1 首工具=1791355148076 end=进行中
  - ses_eeaeacf65ffeh1OtcJiysn2rAR#8 ses=ses_eeaeacf65ffeh1OtcJiysn2rAR admitted=1791355147831 送模型=1791355148869 差=1038ms step=1 首工具=null end=进行中
  - ses_eeaeacd53ffeXzDD2AkfL215X9#9 ses=ses_eeaeacd53ffeXzDD2AkfL215X9 admitted=1791355150306 送模型=1791355150517 差=211ms step=null 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/762（截断 698），根 40 个，深度不可判（孤儿/环）0 个
  - ## session_1791355149923_14mlzmgtt 核=ses_eeaeacd53ffeXzDD2AkfL215X9 origin=delegation status=idle name=Execute task U (@eureka subagent)
  - # session_1791355147208_5gip8upwc 核=ses_eeaeacf65ffeh1OtcJiysn2rAR origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - # session_1791355132232_3ml8q9ore 核=ses_eeaead594ffev9T486S7m8pr58 origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  -  session_1791354916388_wsezj8946 核=ses_eeaebe9dcffe6x7FhFnLJV3kb8 origin=user status=idle name=未命名
  -  session_1791355068165_9s0pu135j 核=ses_eeaeaf76affeL64E2Ej8sMytvx origin=user status=idle name=New session - 2026-10-07T06:37:42.422Z
  - # session_1791355062543_e4c9t3qd9 核=ses_eeaeaf9fdffe3CbTXxWteS8O9b origin=delegation status=succeeded name=统计modules目录py文件数
  -  session_1791355038756_u2qtn2kw4 核=ses_eeaeb63a6ffeR50G6ijZpaGE0N origin=user status=idle name=New session - 2026-10-07T06:37:14.713Z
  -  session_1791354780876_h4xel48mi 核=ses_eee57bf1cffeYayyQovgc2xnaR origin=user status=idle name=单行ACK回复指令 F20W3-1791297582
  - ## session_1791354780860_ium1ze4vp 核=ses_eee490b66ffevHzzz4YLIC5XBw origin=delegation status=idle name=Nested eureka probe (@eureka subagent)
  - # session_1791354780840_01duo114j 核=ses_eee4910e4ffeKngscPbMRfQfVp origin=delegation status=idle name=E8NEST-A2 nest subagent (@eureka subagent)
  -  session_1791354780820_b92e7sn6d 核=ses_eee49344effeOKOuWsX7aeZcOO origin=user status=idle name=嵌套eureka子代理返回NEEDLE-E8NEST-L2
  - # session_1791354780799_gr9h8zvl4 核=ses_eee481229ffeMPuEascJZov4FZ origin=governance status=idle name=GN-004
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 20 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eeaeaf76affeL64E2Ej8sMytvx [kernel] null→busy @1791355098641（session.status）
  - ses_eeaebe9dcffe6x7FhFnLJV3kb8 [kernel] busy→idle @1791355103235（session.status）
  - ses_eeaead594ffev9T486S7m8pr58 [lifecycle] null→spawned @1791355132223（subagent-start）
  - ses_eeaead594ffev9T486S7m8pr58 [kernel] null→busy @1791355133721（session.status）
  - ses_eeaeacf65ffeh1OtcJiysn2rAR [lifecycle] null→spawned @1791355147206（subagent-start）
  - ses_eeaeacf65ffeh1OtcJiysn2rAR [kernel] null→busy @1791355148869（session.status）
  - ses_eeaeacd53ffeXzDD2AkfL215X9 [lifecycle] null→spawned @1791355149920（subagent-start）
  - ses_eeaeacd53ffeXzDD2AkfL215X9 [kernel] null→busy @1791355150517（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=7 min=544 p50=603 p99=619 max=619 B
  - message.updated: n=66 min=365 p50=571 p99=651 max=651 B
  - session.next.text.started: n=16 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=38 min=613 p50=692 p99=779 max=779 B
  - session.status: n=45 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=20 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=14 min=243 p50=243 p99=243 max=243 B
事件总数 1034
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=4 p50=1844ms p95=10409ms max=10409ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 186 条，seq 游标 262，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 124 / 聚合 771（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 506ms
核 KRL: ACTIVE，就绪耗时 506ms
桥 BRG: IDLE，就绪耗时 506ms
渲 RND: ACTIVE，就绪耗时 506ms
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
