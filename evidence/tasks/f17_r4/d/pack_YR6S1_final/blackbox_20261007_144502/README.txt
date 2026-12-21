eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T06:45:02.281Z
主进程 uptime: 00:12:27
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=9f55b22a509b260d8f8e449f8780747f

链与链线
--------
链线形态: continuous（PULSE AGE=1001ms，T_path_ok=1500ms，判定时刻 2026-10-07T06:45:02.281Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T06:45:01.265Z（reportAge=1016ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1001ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 144 次，最长 1522ms，p50=318ms p99=1501ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T06:35:06.121Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T06:45:01.661Z
链位 2 核 KRL: ACTIVE，末次应答 11ms，asOf 2026-10-07T06:45:01.661Z
链位 3 桥 BRG: ACTIVE，末次应答 97ms，asOf 2026-10-07T06:45:01.661Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T06:45:01.661Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T06:45:01.661Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T06:45:01.661Z
核 KRL: ACTIVE，末次应答 11ms，asOf 2026-10-07T06:45:01.661Z
桥 BRG: ACTIVE，末次应答 97ms，asOf 2026-10-07T06:45:01.661Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T06:45:01.661Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T06:45:01.661Z，启用条件: watcher_host_enabled===true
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
M8: IDLE，末次活动 2026-10-07T06:45:01.265Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=146986s
委派子会话: 共 7 条，采样口径=recent_main_fallback
  - 核=ses_eeaeaf9fdffe3CbTXxWteS8O9b 行=session_1791355062543_e4c9t3qd9 统计modules目录py文件数/delegation/succeeded
  - 核=ses_eeae9578dffesMpyVh8s6LxdMV 行=session_1791355169021_q9qoqljqr 统计modules目录py文件数/delegation/succeeded
  - 核=ses_eeae7d038ffe9Vj9CjoFQ94UaH 行=session_1791355269339_xr9pfkhf6 统计modules目录py文件数/delegation/succeeded
  - 核=ses_eeae60be9ffeYYj8pjwbaM1Wfz 行=session_1791355388632_tqvpgqmy3 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_eeae61bc7ffeaospBs0dTAaHOZ 行=session_1791355388658_bwhghgn66 f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_eeae61d22ffe2jEyo0qs6wE2XD 行=session_1791355388671_lim3ai6tm f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_eeaeacd53ffeXzDD2AkfL215X9 行=session_1791355149923_14mlzmgtt Execute task U (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 18 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eeaebe9dcffe6x7FhFnLJV3kb8#11 ses=ses_eeaebe9dcffe6x7FhFnLJV3kb8 admitted=1791355251740 送模型=1791355252137 差=397ms step=2 首工具=1791355257257 end=1791355322282(stop)
  - ses_eeae9578dffesMpyVh8s6LxdMV#12 ses=ses_eeae9578dffesMpyVh8s6LxdMV admitted=1791355257645 送模型=1791355258022 差=377ms step=4 首工具=1791355262219 end=1791355316341(stop)
  - ses_eeaebe9dcffe6x7FhFnLJV3kb8#13 ses=ses_eeaebe9dcffe6x7FhFnLJV3kb8 admitted=1791355323414 送模型=1791355323711 差=297ms step=2 首工具=1791355330164 end=1791355379008(stop)
  - ses_eeae7d038ffe9Vj9CjoFQ94UaH#14 ses=ses_eeae7d038ffe9Vj9CjoFQ94UaH admitted=1791355330757 送模型=1791355331173 差=416ms step=3 首工具=1791355337111 end=1791355371717(stop)
  - ses_eeae7b4bfffeI35lfrIgLm2b0k#15 ses=ses_eeae7b4bfffeI35lfrIgLm2b0k admitted=1791355380942 送模型=1791355381184 差=242ms step=4 首工具=1791355408023 end=1791355419198(tool-calls)
  - ses_eeae65277ffeBndEgLzEeVwBEv#16 ses=ses_eeae65277ffeBndEgLzEeVwBEv admitted=1791355458831 送模型=1791355459184 差=353ms step=2 首工具=1791355478707 end=1791355480608(tool-calls)
  - ses_eeae61d22ffe2jEyo0qs6wE2XD#17 ses=ses_eeae61d22ffe2jEyo0qs6wE2XD admitted=1791355479188 送模型=1791355481235 差=2047ms step=1 首工具=1791355495680 end=进行中
  - ses_eeae61bc7ffeaospBs0dTAaHOZ#18 ses=ses_eeae61bc7ffeaospBs0dTAaHOZ admitted=1791355480193 送模型=1791355481424 差=1231ms step=1 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/770（截断 706），根 34 个，深度不可判（孤儿/环）0 个
  -  session_1791354916388_wsezj8946 核=ses_eeaebe9dcffe6x7FhFnLJV3kb8 origin=user status=idle name=未命名
  - ## session_1791355388632_tqvpgqmy3 核=ses_eeae60be9ffeYYj8pjwbaM1Wfz origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791355388671_lim3ai6tm 核=ses_eeae61d22ffe2jEyo0qs6wE2XD origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791355388658_bwhghgn66 核=ses_eeae61bc7ffeaospBs0dTAaHOZ origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  -  session_1791355388646_bb7cdzv3r 核=ses_eeae65277ffeBndEgLzEeVwBEv origin=user status=idle name=F20B63 两步 eureka 子代理任务执行
  - # session_1791355380637_qm4iqjb2f 核=ses_eeae7b4bfffeI35lfrIgLm2b0k origin=governance status=idle name=GN-004
  - # session_1791355269339_xr9pfkhf6 核=ses_eeae7d038ffe9Vj9CjoFQ94UaH origin=delegation status=succeeded name=统计modules目录py文件数
  - # session_1791355169021_q9qoqljqr 核=ses_eeae9578dffesMpyVh8s6LxdMV origin=delegation status=succeeded name=统计modules目录py文件数
  -  session_1791355165428_1xdo3arij 核=ses_eeaeaa4e7ffezbu1cv9jLb7J2k origin=user status=idle name=写入 S2:步4 状态锚点 JSON 文件
  - ## session_1791355149923_14mlzmgtt 核=ses_eeaeacd53ffeXzDD2AkfL215X9 origin=delegation status=idle name=Execute task U (@eureka subagent)
  - # session_1791355147208_5gip8upwc 核=ses_eeaeacf65ffeh1OtcJiysn2rAR origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - # session_1791355132232_3ml8q9ore 核=ses_eeaead594ffev9T486S7m8pr58 origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 49 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eeaead594ffev9T486S7m8pr58 [kernel] busy→idle @1791355456985（session.status）
  - ses_eeaeacf65ffeh1OtcJiysn2rAR [lifecycle] spawned→finished @1791355457869（subagent-finish）
  - ses_eeaeacf65ffeh1OtcJiysn2rAR [kernel] busy→idle @1791355457888（session.status）
  - ses_eeae65277ffeBndEgLzEeVwBEv [kernel] null→busy @1791355459184（session.status）
  - ses_eeae61d22ffe2jEyo0qs6wE2XD [lifecycle] null→spawned @1791355478769（subagent-start）
  - ses_eeae61bc7ffeaospBs0dTAaHOZ [lifecycle] null→spawned @1791355479705（subagent-start）
  - ses_eeae61d22ffe2jEyo0qs6wE2XD [kernel] null→busy @1791355481235（session.status）
  - ses_eeae61bc7ffeaospBs0dTAaHOZ [kernel] null→busy @1791355481424（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=14 min=544 p50=604 p99=622 max=622 B
  - message.updated: n=170 min=365 p50=571 p99=673 max=673 B
  - session.next.text.started: n=34 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=84 min=613 p50=694 p99=781 max=781 B
  - session.status: n=125 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=49 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=37 min=243 p50=243 p99=243 max=243 B
事件总数 3870
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=8 p50=110ms p95=10409ms max=10409ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 688，首行 seq 402，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 303 / 聚合 3171（使 seq 洞可解释）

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
