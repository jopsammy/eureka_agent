eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T15:28:12.642Z
主进程 uptime: 00:06:14
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=2b4bf598c8862dfe5c1bbef3ed6779e3

链与链线
--------
链线形态: continuous（PULSE AGE=500ms，T_path_ok=1500ms，判定时刻 2026-10-06T15:28:12.642Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T15:28:12.446Z（reportAge=196ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 500ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 186 次，最长 625ms，p50=191ms p99=595ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T15:24:22.132Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T15:28:12.445Z
链位 2 核 KRL: ACTIVE，末次应答 15ms，asOf 2026-10-06T15:28:12.445Z
链位 3 桥 BRG: IDLE，末次应答 73ms，asOf 2026-10-06T15:28:12.445Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T15:28:12.445Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T15:28:12.445Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T15:28:12.445Z
核 KRL: ACTIVE，末次应答 15ms，asOf 2026-10-06T15:28:12.445Z
桥 BRG: IDLE，末次应答 73ms，asOf 2026-10-06T15:28:12.445Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T15:28:12.445Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T15:28:12.445Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-06T15:24:16.106Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-06T15:24:15.531Z
U1: IDLE，末次活动 2026-10-06T15:01:07.289Z
U2: IDLE，末次活动 2026-10-06T15:22:59.984Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T15:28:12.446Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=91976s
委派子会话: 共 10 条，采样口径=recent_main_fallback
  - 核=ses_eef391428ffepjAbo5nKpGJgn1 行=session_1791300142229_wzki86yx3 E9R3 chain3 todowrite probe (@general subagent)/delegation/idle
  - 核=ses_eef33b41affePd1AQwxYQ1WpIb 行=session_1791300142187_fvd7utlo3 f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eef33b9c6ffeFovULrgnbkhYdj 行=session_1791300142195_p894lbc5e f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eef33ae67ffeXsOdJ32TOfY08f 行=session_1791300142212_1k1gp8sne f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eef2e951effestT08KusOyX1G4 行=session_1791300142153_brbr8k4z2 f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eef2e9b19ffeoVLwXC9HVoRz99 行=session_1791300142162_g90y6rhjj f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eef2ea191ffesKClwBE9KB4WVV 行=session_1791300142170_t4llwmaqz f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eef162309ffef5m8Y4uHjhi70w 行=session_1791300142073_jydlthagz f20w6-fg-c (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 6 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eee2dbdb1ffem3M3sidocbqHgq#1 ses=ses_eee2dbdb1ffem3M3sidocbqHgq admitted=1791300357575 送模型=1791300357596 差=21ms step=1 首工具=null end=1791300359203(stop)
  - ses_eee2dbdb1ffem3M3sidocbqHgq#2 ses=ses_eee2dbdb1ffem3M3sidocbqHgq admitted=1791300374970 送模型=1791300375181 差=211ms step=1 首工具=null end=1791300380144(stop)
  - ses_eee2dbdb1ffem3M3sidocbqHgq#3 ses=ses_eee2dbdb1ffem3M3sidocbqHgq admitted=1791300398325 送模型=1791300398595 差=270ms step=1 首工具=null end=1791300403919(stop)
  - ses_eee2dbdb1ffem3M3sidocbqHgq#4 ses=ses_eee2dbdb1ffem3M3sidocbqHgq admitted=1791300422765 送模型=1791300422935 差=170ms step=1 首工具=null end=1791300427676(stop)
  - ses_eee2dbdb1ffem3M3sidocbqHgq#5 ses=ses_eee2dbdb1ffem3M3sidocbqHgq admitted=1791300446176 送模型=1791300446384 差=208ms step=1 首工具=null end=1791300452495(stop)
  - ses_eee2dbdb1ffem3M3sidocbqHgq#6 ses=ses_eee2dbdb1ffem3M3sidocbqHgq admitted=1791300472130 送模型=1791300472366 差=236ms step=1 首工具=null end=1791300478060(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/757（截断 693），根 26 个，深度不可判（孤儿/环）0 个
  -  session_1791300272227_3osifuwmg 核=ses_eee2dbdb1ffem3M3sidocbqHgq origin=user status=idle name=未命名
  - # session_1791300142229_wzki86yx3 核=ses_eef391428ffepjAbo5nKpGJgn1 origin=delegation status=idle name=E9R3 chain3 todowrite probe (@general subagent)
  -  session_1791300142220_fja7h2ta0 核=ses_eef39291affe4dLVGrxRw8UTcI origin=user status=idle name=E9R3 chain3 job instructions execution
  - # session_1791300142212_1k1gp8sne 核=ses_eef33ae67ffeXsOdJ32TOfY08f origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791300142203_wtn8b90z6 核=ses_eef332891ffeNINawo6MjrGbJZ origin=user status=idle name=分布式系统一致性模型与共识算法讨论
  - # session_1791300142195_p894lbc5e 核=ses_eef33b9c6ffeFovULrgnbkhYdj origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791300142187_fvd7utlo3 核=ses_eef33b41affePd1AQwxYQ1WpIb origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  -  session_1791300142180_vnj6drcxb 核=ses_eef33cfacffe4K7ptcTaPdtLA2 origin=user status=idle name=顺序执行三次 eureka 子任务输出数字序列
  - # session_1791300142170_t4llwmaqz 核=ses_eef2ea191ffesKClwBE9KB4WVV origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791300142162_g90y6rhjj 核=ses_eef2e9b19ffeoVLwXC9HVoRz99 origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791300142153_brbr8k4z2 核=ses_eef2e951effestT08KusOyX1G4 origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791300142144_t3skpgqin 核=ses_eef2eb69dffe6XnOuWp9o9lTjI origin=user status=idle name=三步顺序调度子代理输出数字序列
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 12 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eee2dbdb1ffem3M3sidocbqHgq [kernel] idle→busy @1791300398595（session.status）
  - ses_eee2dbdb1ffem3M3sidocbqHgq [kernel] busy→idle @1791300404198（session.status）
  - ses_eee2dbdb1ffem3M3sidocbqHgq [kernel] idle→busy @1791300422935（session.status）
  - ses_eee2dbdb1ffem3M3sidocbqHgq [kernel] busy→idle @1791300427987（session.status）
  - ses_eee2dbdb1ffem3M3sidocbqHgq [kernel] idle→busy @1791300446384（session.status）
  - ses_eee2dbdb1ffem3M3sidocbqHgq [kernel] busy→idle @1791300452865（session.status）
  - ses_eee2dbdb1ffem3M3sidocbqHgq [kernel] idle→busy @1791300472366（session.status）
  - ses_eee2dbdb1ffem3M3sidocbqHgq [kernel] busy→idle @1791300478397（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=611 p50=611 p99=611 max=611 B
  - message.updated: n=36 min=365 p50=571 p99=641 max=641 B
  - session.next.text.started: n=12 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=19 min=611 p50=685 p99=686 max=686 B
  - session.status: n=30 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=12 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=6 min=243 p50=243 p99=243 max=243 B
事件总数 471
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 89 条，seq 游标 131，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 67 / 聚合 346（使 seq 洞可解释）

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
