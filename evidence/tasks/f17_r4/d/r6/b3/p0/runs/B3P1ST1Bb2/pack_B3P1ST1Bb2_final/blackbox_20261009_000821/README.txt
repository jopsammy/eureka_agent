eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T16:08:21.286Z
实例标识: B3P1ST1Bb2（mode=dev，offset=0）
主进程 uptime: 00:06:17
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=4c09c2cf44a68b22bb6f248cacab24c8

链与链线
--------
链线形态: continuous（PULSE AGE=502ms，T_path_ok=1500ms，判定时刻 2026-10-08T16:08:21.286Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T16:08:20.334Z（reportAge=952ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 502ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 721 次，最长 344ms，p50=112ms p99=204ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T16:04:00.617Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=2 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T16:08:20.839Z
链位 2 核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-08T16:08:20.839Z
链位 3 桥 BRG: IDLE，末次应答 30ms，asOf 2026-10-08T16:08:20.839Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T16:08:20.839Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T16:08:20.839Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T16:08:20.839Z
核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-08T16:08:20.839Z
桥 BRG: IDLE，末次应答 30ms，asOf 2026-10-08T16:08:20.839Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T16:08:20.839Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T16:08:20.839Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-08T16:03:55.828Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T16:03:55.370Z
U1: IDLE，末次活动 2026-10-08T16:01:55.348Z
U2: IDLE，末次活动 2026-10-08T16:02:26.157Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T16:08:20.334Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 8 条，采样口径=recent_main_fallback
  - 核=ses_ee47ef452ffeGcL4hUJH10iBEp 行=session_1791475437906_l0mfwxosy 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee47efdc2ffe8joC62DnthltpZ 行=session_1791475437892_rkw9clegd f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee47ee646ffe0GQObersUf4nJb 行=session_1791475437899_153eb3qhs GN-004/governance/idle
  - 核=ses_ee47efc47ffenvIdxrE75cH1kP 行=session_1791475437931_mifkmum3i f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee476e5d6ffeXw41YsTTtboxDK 行=session_1791475437853_oxkdvw477 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee476fbe6ffeZq7sWQsC5mh9X9 行=session_1791475437837_qjhaaufrw f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee476dcb6ffePcMSpKl9g0l63o 行=session_1791475437846_zo6c1wg41 GN-004/governance/idle
  - 核=ses_ee476f5f2ffe7QqUPpeyJUjjkw 行=session_1791475437877_507ssb420 f20b63-sleep-b (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 2 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee3bcc756ffe74sqhBdiR8Lrf4#1 ses=ses_ee3bcc756ffe74sqhBdiR8Lrf4 admitted=1791475533539 送模型=1791475533559 差=20ms step=1 首工具=null end=1791475550360(stop)
  - ses_ee3bcc756ffe74sqhBdiR8Lrf4#2 ses=ses_ee3bcc756ffe74sqhBdiR8Lrf4 admitted=1791475572580 送模型=1791475572734 差=154ms step=1 首工具=null end=1791475666322(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/757（截断 693），根 23 个，深度不可判（孤儿/环）0 个
  -  session_1791475448424_5g1kuyvqx 核=ses_ee3bcc756ffe74sqhBdiR8Lrf4 origin=user status=idle name=未命名
  -  session_1791475437961_hdo4dn236 核=ses_ee4d28291ffezRQ7M0vJnnMu6I origin=user status=idle name=分布式一致性模型与共识算法长文撰写
  -  session_1791475437953_1e7esiu2y 核=ses_ee4cd9fbeffeuJayA5upIn4Luc origin=user status=idle name=分布式系统一致性模型与共识算法
  -  session_1791475437946_c0enmmae0 核=ses_ee4a73e17ffeSF1E7x0RgFHE0b origin=user status=idle name=Sandbox 创建带时间戳 md 文件
  -  session_1791475437939_4tv4247hy 核=ses_ee491cfdeffe7VA6tgXBIF3Epv origin=user status=idle name=New session - 2026-10-08T12:12:48.545Z
  - # session_1791475437931_mifkmum3i 核=ses_ee47efc47ffenvIdxrE75cH1kP origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - # session_1791475437892_rkw9clegd 核=ses_ee47efdc2ffe8joC62DnthltpZ origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791475437899_153eb3qhs 核=ses_ee47ee646ffe0GQObersUf4nJb origin=governance status=idle name=GN-004
  -  session_1791475437914_75j3i8x3b 核=ses_ee47f1a90ffeT9gt5AK4Pw0vgt origin=user status=idle name=F20B63 嵌套子代理执行 sleep 任务
  - ## session_1791475437906_l0mfwxosy 核=ses_ee47ef452ffeGcL4hUJH10iBEp origin=delegation status=idle name=执行任务U (@eureka subagent)
  -  session_1791475437884_2d0m3sl2x 核=ses_ee47df62bffeWysMPLFD9In6Q5 origin=user status=idle name=两个 eureka 子代理顺序执行休眠任务
  - # session_1791475437877_507ssb420 核=ses_ee476f5f2ffe7QqUPpeyJUjjkw origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 4 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee3bcc756ffe74sqhBdiR8Lrf4 [kernel] null→busy @1791475533559（session.status）
  - ses_ee3bcc756ffe74sqhBdiR8Lrf4 [kernel] busy→idle @1791475550379（session.status）
  - ses_ee3bcc756ffe74sqhBdiR8Lrf4 [kernel] idle→busy @1791475572734（session.status）
  - ses_ee3bcc756ffe74sqhBdiR8Lrf4 [kernel] busy→idle @1791475666506（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=2 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=614 p50=614 p99=614 max=614 B
  - message.updated: n=12 min=365 p50=571 p99=644 max=644 B
  - session.next.text.started: n=4 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=7 min=614 p50=689 p99=690 max=690 B
  - session.status: n=10 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=4 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=2 min=243 p50=243 p99=243 max=243 B
事件总数 4669
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 4
  - [orphan] parent_not_in_nodes: parentId=session_1791475437390_myh8zjvox 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791475437390_myh8zjvox 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791475437375_7ovk0hbng 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791475437375_7ovk0hbng 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 157 条，seq 游标 170，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 23 / 聚合 4621（使 seq 洞可解释）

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
