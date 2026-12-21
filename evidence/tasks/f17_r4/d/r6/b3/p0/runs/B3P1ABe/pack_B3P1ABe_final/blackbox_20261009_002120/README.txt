eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T16:21:20.512Z
实例标识: B3P1ABe（mode=dev，offset=0）
主进程 uptime: 00:08:32
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=4c09c2cf44a68b22bb6f248cacab24c8

链与链线
--------
链线形态: continuous（PULSE AGE=504ms，T_path_ok=1500ms，判定时刻 2026-10-08T16:21:20.512Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T16:21:19.512Z（reportAge=1000ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 504ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 444 次，最长 370ms，p50=166ms p99=327ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T16:14:41.178Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=2 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T16:21:20.012Z
链位 2 核 KRL: ACTIVE，末次应答 25ms，asOf 2026-10-08T16:21:20.012Z
链位 3 桥 BRG: ACTIVE，末次应答 29ms，asOf 2026-10-08T16:21:20.012Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T16:21:20.012Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T16:21:20.012Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T16:21:20.012Z
核 KRL: ACTIVE，末次应答 25ms，asOf 2026-10-08T16:21:20.012Z
桥 BRG: ACTIVE，末次应答 29ms，asOf 2026-10-08T16:21:20.012Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T16:21:20.012Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T16:21:20.012Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-08T16:14:35.674Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T16:14:35.048Z
U1: IDLE，末次活动 2026-10-08T16:12:37.536Z
U2: IDLE，末次活动 2026-10-08T16:14:35.552Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T16:21:19.512Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 8 条，采样口径=recent_main_fallback
  - 核=ses_ee46f1c1fffekZgfhuhWmSNjhz 行=session_1791476078051_gnre8cbxn 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee46f23a2ffemprF8K29jfnqN1 行=session_1791476078000_zmy7f4g1i f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee46f183fffemA4VUkKieSkHJ5 行=session_1791476078018_64xgig1he GN-004/governance/idle
  - 核=ses_ee46f2243ffe5mws69xVRulq1z 行=session_1791476078043_3fvbncxuh f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee46dc7bdffeQwYZWynJ721mZD 行=session_1791476077941_v4rd3by7c 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee46dc592ffe9To4vI167rYbW4 行=session_1791476077931_njtw6n6f4 GN-004/governance/idle
  - 核=ses_ee46dcf4bffevpQIOso0UUS6wV 行=session_1791476077969_gvi0q8san f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee46dd0cbffezptnptDzRttSHM 行=session_1791476077981_xo9lwzzho f20b63-nest-a (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee3b4dee4ffeXrgj6cn6vOmTGj#1 ses=ses_ee3b4dee4ffeXrgj6cn6vOmTGj admitted=1791476048231 送模型=1791476048254 差=23ms step=2 首工具=1791476051880 end=1791476090110(stop)
  - ses_ee3b4ce6bffee1a7ibxrf44ILV#2 ses=ses_ee3b4ce6bffee1a7ibxrf44ILV admitted=1791476052466 送模型=1791476052466 差=0ms step=1 首工具=1791476146931 end=进行中
  - ses_ee3b4ccf0ffefDVbt1YOpTXk69#3 ses=ses_ee3b4ccf0ffefDVbt1YOpTXk69 admitted=1791476052820 送模型=1791476052834 差=14ms step=1 首工具=null end=1791476287901(stop)
  - ses_ee3b4b812ffeeXv6MbqpnqKEDU#4 ses=ses_ee3b4b812ffeeXv6MbqpnqKEDU admitted=1791476149153 送模型=1791476149444 差=291ms step=1 首工具=1791476217628 end=进行中
  - ses_ee3b4dee4ffeXrgj6cn6vOmTGj#5 ses=ses_ee3b4dee4ffeXrgj6cn6vOmTGj admitted=1791476288215 送模型=1791476288496 差=281ms step=1 首工具=null end=1791476319622(stop)
  - ses_ee3b46d48ffengTLC1tEenmMiq#6 ses=ses_ee3b46d48ffengTLC1tEenmMiq admitted=1791476320100 送模型=1791476320220 差=120ms step=13 首工具=1791476341890 end=1791476478711(tool-calls)
  - ses_ee3b2faf1ffeJdHw7ggPLCjb8P#7 ses=ses_ee3b2faf1ffeJdHw7ggPLCjb8P admitted=1791476393995 送模型=1791476393997 差=2ms step=1 首工具=null end=1791476422406(stop)
  - ses_ee3b2faf1ffeJdHw7ggPLCjb8P#8 ses=ses_ee3b2faf1ffeJdHw7ggPLCjb8P admitted=1791476424401 送模型=1791476424456 差=55ms step=1 首工具=null end=1791476465192(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/758（截断 694），根 23 个，深度不可判（孤儿/环）0 个
  -  session_1791476089251_dld9hd6nb 核=ses_ee3b2faf1ffeJdHw7ggPLCjb8P origin=user status=idle name=未命名
  - # session_1791476110385_392d5b6tg 核=ses_ee3b46d48ffengTLC1tEenmMiq origin=governance status=idle name=GN-004
  -  session_1791476078072_bf809xriq 核=ses_ee476dcb6ffePcMSpKl9g0l63o origin=governance status=idle name=GN-004
  -  session_1791476078061_v3qh5q49l 核=ses_ee476fbe6ffeZq7sWQsC5mh9X9 origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - ## session_1791476078051_gnre8cbxn 核=ses_ee46f1c1fffekZgfhuhWmSNjhz origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791476078043_3fvbncxuh 核=ses_ee46f2243ffe5mws69xVRulq1z origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - # session_1791476078000_zmy7f4g1i 核=ses_ee46f23a2ffemprF8K29jfnqN1 origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791476078018_64xgig1he 核=ses_ee46f183fffemA4VUkKieSkHJ5 origin=governance status=idle name=GN-004
  -  session_1791476078027_b99yizw6r 核=ses_ee46fc449ffe3hpzsm31ZgkxPE origin=user status=idle name=F20B63 嵌套子代理休眠测试执行
  - ## session_1791476077941_v4rd3by7c 核=ses_ee46dc7bdffeQwYZWynJ721mZD origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791476077981_xo9lwzzho 核=ses_ee46dd0cbffezptnptDzRttSHM origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791476077969_gvi0q8san 核=ses_ee46dcf4bffevpQIOso0UUS6wV origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 17 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee3b4ccf0ffefDVbt1YOpTXk69 [kernel] busy→idle @1791476288108（session.status）
  - ses_ee3b4dee4ffeXrgj6cn6vOmTGj [kernel] idle→busy @1791476288496（session.status）
  - ses_ee3b4dee4ffeXrgj6cn6vOmTGj [kernel] busy→idle @1791476319796（session.status）
  - ses_ee3b46d48ffengTLC1tEenmMiq [kernel] null→busy @1791476320220（session.status）
  - ses_ee3b2faf1ffeJdHw7ggPLCjb8P [kernel] null→busy @1791476393997（session.status）
  - ses_ee3b2faf1ffeJdHw7ggPLCjb8P [kernel] busy→idle @1791476422596（session.status）
  - ses_ee3b2faf1ffeJdHw7ggPLCjb8P [kernel] idle→busy @1791476424456（session.status）
  - ses_ee3b2faf1ffeJdHw7ggPLCjb8P [kernel] busy→idle @1791476465253（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=7 min=546 p50=603 p99=613 max=613 B
  - session.updated: n=41 min=613 p50=707 p99=765 max=765 B
  - message.updated: n=91 min=365 p50=642 p99=653 max=653 B
  - session.next.text.started: n=21 min=225 p50=225 p99=225 max=225 B
  - session.status: n=57 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=26 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=21 min=243 p50=243 p99=243 max=243 B
事件总数 13500
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=3 p50=543ms p95=2055ms max=2055ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 4
  - [orphan] parent_not_in_nodes: parentId=session_1791476048161_3cine8xfk 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791476077481_nwjzrs67m 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791476077481_nwjzrs67m 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791476077481_nwjzrs67m 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 469，首行 seq 192，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 158 / 聚合 13093（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 503ms
核 KRL: ACTIVE，就绪耗时 503ms
桥 BRG: IDLE，就绪耗时 503ms
渲 RND: ACTIVE，就绪耗时 503ms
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
