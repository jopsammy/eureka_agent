eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T15:07:52.700Z
主进程 uptime: 00:05:36
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=2b4bf598c8862dfe5c1bbef3ed6779e3

链与链线
--------
链线形态: continuous（PULSE AGE=537ms，T_path_ok=1500ms，判定时刻 2026-10-06T15:07:52.700Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T15:07:52.584Z（reportAge=116ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 537ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 166 次，最长 712ms，p50=220ms p99=686ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T15:04:42.495Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=3 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T15:07:52.045Z
链位 2 核 KRL: ACTIVE，末次应答 12ms，asOf 2026-10-06T15:07:52.045Z
链位 3 桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-06T15:07:52.045Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T15:07:52.045Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T15:07:52.045Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T15:07:52.045Z
核 KRL: ACTIVE，末次应答 12ms，asOf 2026-10-06T15:07:52.045Z
桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-06T15:07:52.045Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T15:07:52.045Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T15:07:52.045Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-06T15:04:35.810Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-06T15:04:35.457Z
U1: IDLE，末次活动 2026-10-06T15:01:07.289Z
U2: IDLE，末次活动 2026-10-06T15:04:35.732Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T15:07:52.584Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=90756s
委派子会话: 共 10 条，采样口径=recent_main_fallback
  - 核=ses_eee41fd47ffe355ACik0AK9n8x 行=session_1791299037737_q9tzgpg5o 回复一行暗号 (@eureka subagent)/delegation/idle
  - 核=ses_eee4202a1ffekyNEnT7mWV4LBJ 行=session_1791299033121_pgng9zbeq E8NEST-A2 nested delegation (@eureka subagent)/delegation/idle
  - 核=ses_eef5d563affe3CU6tPgewzMhOD 行=session_1791298961022_7med7xdhg Homura/governance/idle
  - 核=ses_eef5fd6f8ffefyIZLo5ivk0l2W 行=session_1791298961033_kce5h4x6o Homura/governance/idle
  - 核=ses_eef68af24ffe0ob3yAtF4xv8QC 行=session_1791298961120_b2s2n1s75 f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eef68bfb7ffexMfuMHOlJA7DMC 行=session_1791298961130_m18atr09m f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eef68d2c8ffeU149hzpqwFVvg5 行=session_1791298961141_fvnumc5cg f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eef619a81ffe2Mv8uRc20gbDT1 行=session_1791298961056_fbvhztev7 f20w6-bg-b (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 7 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eee42fd76ffe92I5lCYm75oAVa#1 ses=ses_eee42fd76ffe92I5lCYm75oAVa admitted=1791298967457 送模型=1791298967747 差=290ms step=1 首工具=null end=进行中
  - ses_eee4217cdffeZi0aWb99JRkFFo#2 ses=ses_eee4217cdffeZi0aWb99JRkFFo admitted=1791299024720 送模型=1791299024911 差=191ms step=2 首工具=1791299032969 end=1791299067073(stop)
  - ses_eee4202a1ffekyNEnT7mWV4LBJ#3 ses=ses_eee4202a1ffekyNEnT7mWV4LBJ admitted=1791299033404 送模型=1791299033508 差=104ms step=2 首工具=1791299037626 end=1791299054874(stop)
  - ses_eee41fd47ffe355ACik0AK9n8x#4 ses=ses_eee41fd47ffe355ACik0AK9n8x admitted=1791299037968 送模型=1791299038157 差=189ms step=1 首工具=null end=1791299041672(stop)
  - ses_eee3fbccbffeOX25NN2D8t79zm#5 ses=ses_eee3fbccbffeOX25NN2D8t79zm admitted=1791299178863 送模型=1791299179109 差=246ms step=1 首工具=null end=1791299191212(stop)
  - ses_eee3fbccbffeOX25NN2D8t79zm#6 ses=ses_eee3fbccbffeOX25NN2D8t79zm admitted=1791299217189 送模型=1791299217468 差=279ms step=1 首工具=null end=1791299227144(stop)
  - ses_eee3fbccbffeOX25NN2D8t79zm#7 ses=ses_eee3fbccbffeOX25NN2D8t79zm admitted=1791299249675 送模型=1791299249922 差=247ms step=1 首工具=null end=1791299259520(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/761（截断 697），根 26 个，深度不可判（孤儿/环）0 个
  -  session_1791299091825_7qlb6rsz3 核=ses_eee3fbccbffeOX25NN2D8t79zm origin=user status=idle name=未命名
  - ## session_1791299037737_q9tzgpg5o 核=ses_eee41fd47ffe355ACik0AK9n8x origin=delegation status=idle name=回复一行暗号 (@eureka subagent)
  - # session_1791299033121_pgng9zbeq 核=ses_eee4202a1ffekyNEnT7mWV4LBJ origin=delegation status=idle name=E8NEST-A2 nested delegation (@eureka subagent)
  -  session_1791299020933_jl44p2b8b 核=ses_eee4217cdffeZi0aWb99JRkFFo origin=user status=idle name=New session - 2026-10-06T15:03:40.850Z
  -  session_1791298962162_j9fqs4pge 核=ses_eee42fd76ffe92I5lCYm75oAVa origin=user status=idle name=New session - 2026-10-06T15:02:42.057Z
  - # session_1791298961141_fvnumc5cg 核=ses_eef68d2c8ffeU149hzpqwFVvg5 origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791298961130_m18atr09m 核=ses_eef68bfb7ffexMfuMHOlJA7DMC origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791298961120_b2s2n1s75 核=ses_eef68af24ffe0ob3yAtF4xv8QC origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  - # session_1791298961022_7med7xdhg 核=ses_eef5d563affe3CU6tPgewzMhOD origin=governance status=idle name=Homura
  - # session_1791298961033_kce5h4x6o 核=ses_eef5fd6f8ffefyIZLo5ivk0l2W origin=governance status=idle name=Homura
  -  session_1791298961102_dg79n03x0 核=ses_eef68f869ffefffp2u5ikITchO origin=user status=idle name=三步子任务顺序派发并回报结果
  -  session_1791298961091_wfvepvpjw 核=ses_eef677040ffeIYvw5y8q6HoP0E origin=user status=idle name=写入 S2:步3 状态锚点文件
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 18 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eee4202a1ffekyNEnT7mWV4LBJ [kernel] busy→idle @1791299055147（session.status）
  - ses_eee4217cdffeZi0aWb99JRkFFo [kernel] busy→idle @1791299067413（session.status）
  - ses_eee3fbccbffeOX25NN2D8t79zm [kernel] null→busy @1791299179109（session.status）
  - ses_eee3fbccbffeOX25NN2D8t79zm [kernel] busy→idle @1791299191408（session.status）
  - ses_eee3fbccbffeOX25NN2D8t79zm [kernel] idle→busy @1791299217468（session.status）
  - ses_eee3fbccbffeOX25NN2D8t79zm [kernel] busy→idle @1791299227386（session.status）
  - ses_eee3fbccbffeOX25NN2D8t79zm [kernel] idle→busy @1791299249922（session.status）
  - ses_eee3fbccbffeOX25NN2D8t79zm [kernel] busy→idle @1791299259911（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=5 min=608 p50=614 p99=616 max=616 B
  - message.updated: n=48 min=365 p50=571 p99=673 max=673 B
  - session.next.text.started: n=13 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=27 min=613 p50=689 p99=774 max=774 B
  - session.status: n=40 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=15 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=9 min=243 p50=243 p99=243 max=243 B
事件总数 1352
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=2 p50=130ms p95=130ms max=130ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 138 条，seq 游标 196，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 90 / 聚合 1163（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 521ms
核 KRL: ACTIVE，就绪耗时 521ms
桥 BRG: IDLE，就绪耗时 521ms
渲 RND: ACTIVE，就绪耗时 521ms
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
