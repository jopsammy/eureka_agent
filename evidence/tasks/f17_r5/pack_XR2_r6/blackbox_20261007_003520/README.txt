eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T16:35:20.781Z
主进程 uptime: 00:06:17
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=2b4bf598c8862dfe5c1bbef3ed6779e3

链与链线
--------
链线形态: continuous（PULSE AGE=1080ms，T_path_ok=1500ms，判定时刻 2026-10-06T16:35:20.781Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T16:35:20.426Z（reportAge=355ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1080ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 183 次，最长 668ms，p50=221ms p99=605ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T16:31:20.662Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T16:35:20.425Z
链位 2 核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-06T16:35:20.425Z
链位 3 桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-06T16:35:20.425Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T16:35:20.425Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T16:35:20.425Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T16:35:20.425Z
核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-06T16:35:20.425Z
桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-06T16:35:20.425Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T16:35:20.425Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T16:35:20.425Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-06T16:31:15.065Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-06T16:31:14.702Z
U1: IDLE，末次活动 2026-10-06T15:01:07.289Z
U2: IDLE，末次活动 2026-10-06T16:30:43.779Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T16:35:20.426Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=96004s
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_eef0c41d5ffey8T4dj8Z90uFvN 行=session_1791304166491_kttspqc1h 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_eef0c4a4affebkjm1XWCY5B4Gr 行=session_1791304166483_azmb3r7tw 执行任务T (@eureka subagent)/delegation/idle
  - 核=ses_eef03dc2effef8hkLdmTLgGyJJ 行=session_1791304166466_83u8xeq0x E8 nested probe (@eureka subagent)/delegation/idle
  - 核=ses_eef03e22effeXtDGjT20uveecF 行=session_1791304166459_17p40hdnb E8NEST-A2 nested task (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 6 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eedf063eefferADS10tjaUJEKz#1 ses=ses_eedf063eefferADS10tjaUJEKz admitted=1791304378219 送模型=1791304378240 差=21ms step=1 首工具=null end=1791304379989(stop)
  - ses_eedf063eefferADS10tjaUJEKz#2 ses=ses_eedf063eefferADS10tjaUJEKz admitted=1791304396488 送模型=1791304396686 差=198ms step=1 首工具=null end=1791304403253(stop)
  - ses_eedf063eefferADS10tjaUJEKz#3 ses=ses_eedf063eefferADS10tjaUJEKz admitted=1791304422453 送模型=1791304422632 差=179ms step=1 首工具=null end=1791304429174(stop)
  - ses_eedf063eefferADS10tjaUJEKz#4 ses=ses_eedf063eefferADS10tjaUJEKz admitted=1791304449325 送模型=1791304449578 差=253ms step=1 首工具=null end=1791304455905(stop)
  - ses_eedf063eefferADS10tjaUJEKz#5 ses=ses_eedf063eefferADS10tjaUJEKz admitted=1791304472780 送模型=1791304473008 差=228ms step=1 首工具=null end=1791304480095(stop)
  - ses_eedf063eefferADS10tjaUJEKz#6 ses=ses_eedf063eefferADS10tjaUJEKz admitted=1791304500937 送模型=1791304501240 差=303ms step=1 首工具=null end=1791304508652(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/756（截断 692），根 27 个，深度不可判（孤儿/环）0 个
  -  session_1791304290388_7964aw838 核=ses_eedf063eefferADS10tjaUJEKz origin=user status=idle name=未命名
  - ## session_1791304166491_kttspqc1h 核=ses_eef0c41d5ffey8T4dj8Z90uFvN origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791304166483_azmb3r7tw 核=ses_eef0c4a4affebkjm1XWCY5B4Gr origin=delegation status=idle name=执行任务T (@eureka subagent)
  -  session_1791304166474_btg0917hk 核=ses_eef0c5d9cffefFSvaRa6Jf92Zm origin=user status=idle name=委派 eureka 子代理执行嵌套任务
  - ## session_1791304166466_83u8xeq0x 核=ses_eef03dc2effef8hkLdmTLgGyJJ origin=delegation status=idle name=E8 nested probe (@eureka subagent)
  - # session_1791304166459_17p40hdnb 核=ses_eef03e22effeXtDGjT20uveecF origin=delegation status=idle name=E8NEST-A2 nested task (@eureka subagent)
  -  session_1791304166451_zrb9ja2zm 核=ses_eef03f741ffe6FfdyB7GgVG6cG origin=user status=idle name=嵌套 eureka 子代理返回 NEEDLE-E8NEST-L2
  - # session_1791304166444_8vow0qbss 核=ses_eef02afb8ffe14XE81d3j90QqZ origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791304166437_kqunoj6fa 核=ses_eef02aa88ffeRgcX4QtOElWr0k origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791304166427_sy8dev20k 核=ses_eef02a44dffehEjQOsZzSFGUha origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791304166419_615wg7txk 核=ses_eef02ca6bffe1W63I6Bk7fZ3L2 origin=user status=idle name=三步顺序输出 1-29000 整数并回报
  -  session_1791304166411_mbj1bdsbf 核=ses_eeefd8e48ffeaKHy6ALd17D9LE origin=user status=idle name=Title request with no content
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 12 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eedf063eefferADS10tjaUJEKz [kernel] idle→busy @1791304422632（session.status）
  - ses_eedf063eefferADS10tjaUJEKz [kernel] busy→idle @1791304429526（session.status）
  - ses_eedf063eefferADS10tjaUJEKz [kernel] idle→busy @1791304449578（session.status）
  - ses_eedf063eefferADS10tjaUJEKz [kernel] busy→idle @1791304455916（session.status）
  - ses_eedf063eefferADS10tjaUJEKz [kernel] idle→busy @1791304473008（session.status）
  - ses_eedf063eefferADS10tjaUJEKz [kernel] busy→idle @1791304480412（session.status）
  - ses_eedf063eefferADS10tjaUJEKz [kernel] idle→busy @1791304501240（session.status）
  - ses_eedf063eefferADS10tjaUJEKz [kernel] busy→idle @1791304508960（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=2 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=613 p50=613 p99=613 max=613 B
  - message.updated: n=36 min=365 p50=571 p99=643 max=643 B
  - session.next.text.started: n=11 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=19 min=613 p50=693 p99=696 max=696 B
  - session.status: n=30 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=12 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=6 min=243 p50=243 p99=243 max=243 B
事件总数 543
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 91 条，seq 游标 132，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 67 / 聚合 417（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 504ms
核 KRL: ACTIVE，就绪耗时 504ms
桥 BRG: FAILED，就绪耗时 504ms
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
