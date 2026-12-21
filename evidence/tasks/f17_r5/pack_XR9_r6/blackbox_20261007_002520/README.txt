eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T16:25:20.433Z
主进程 uptime: 00:07:57
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=2b4bf598c8862dfe5c1bbef3ed6779e3

链与链线
--------
链线形态: continuous（PULSE AGE=617ms，T_path_ok=1500ms，判定时刻 2026-10-06T16:25:20.433Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T16:25:20.008Z（reportAge=425ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 617ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 171 次，最长 613ms，p50=189ms p99=601ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T16:19:38.986Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T16:25:19.391Z
链位 2 核 KRL: ACTIVE，末次应答 343ms，asOf 2026-10-06T16:25:19.391Z
链位 3 桥 BRG: ACTIVE，末次应答 615ms，asOf 2026-10-06T16:25:19.391Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T16:25:19.391Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T16:25:19.391Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T16:25:19.391Z
核 KRL: ACTIVE，末次应答 343ms，asOf 2026-10-06T16:25:19.391Z
桥 BRG: ACTIVE，末次应答 615ms，asOf 2026-10-06T16:25:19.391Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T16:25:19.391Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T16:25:19.391Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 0ms，asOf 2026-10-06T16:19:34.975Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-06T16:19:34.660Z
U1: IDLE，末次活动 2026-10-06T15:01:07.289Z
U2: IDLE，末次活动 2026-10-06T16:19:05.583Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T16:25:20.008Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=95404s
委派子会话: 共 5 条，采样口径=recent_main_fallback
  - 核=ses_eef162309ffef5m8Y4uHjhi70w 行=session_1791303466222_s9u5ju8eo f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eef16294affe9rYeX5kyC3JVHO 行=session_1791303466231_5x5ygnm51 f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eef0c41d5ffey8T4dj8Z90uFvN 行=session_1791303466206_ekf73wa5p 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_eef0c4a4affebkjm1XWCY5B4Gr 行=session_1791303466198_5p6emxdmo 执行任务T (@eureka subagent)/delegation/idle
  - 核=ses_eef03dc2effef8hkLdmTLgGyJJ 行=session_1791303466183_n2npjypki E8 nested probe (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 6 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eedfb2bc5ffeY6L4iUrwrd6Jcc#1 ses=ses_eedfb2bc5ffeY6L4iUrwrd6Jcc admitted=1791303671687 送模型=1791303671939 差=252ms step=1 首工具=null end=1791303680293(stop)
  - ses_eedfb2bc5ffeY6L4iUrwrd6Jcc#2 ses=ses_eedfb2bc5ffeY6L4iUrwrd6Jcc admitted=1791303703751 送模型=1791303704047 差=296ms step=1 首工具=null end=1791303708087(stop)
  - ses_eedfb2bc5ffeY6L4iUrwrd6Jcc#3 ses=ses_eedfb2bc5ffeY6L4iUrwrd6Jcc admitted=1791303726534 送模型=1791303726780 差=246ms step=1 首工具=null end=1791303732779(stop)
  - ses_eedfb2bc5ffeY6L4iUrwrd6Jcc#4 ses=ses_eedfb2bc5ffeY6L4iUrwrd6Jcc admitted=1791303752029 送模型=1791303752246 差=217ms step=1 首工具=null end=进行中
  - ses_eedfb2bc5ffeY6L4iUrwrd6Jcc#5 ses=ses_eedfb2bc5ffeY6L4iUrwrd6Jcc admitted=1791303889829 送模型=1791303889850 差=21ms step=1 首工具=null end=1791303890858(stop)
  - ses_eedfb2bc5ffeY6L4iUrwrd6Jcc#6 ses=ses_eedfb2bc5ffeY6L4iUrwrd6Jcc admitted=1791303906850 送模型=1791303907054 差=204ms step=1 首工具=null end=1791303911643(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/756（截断 692），根 25 个，深度不可判（孤儿/环）0 个
  -  session_1791303587106_geap930m6 核=ses_eedfb2bc5ffeY6L4iUrwrd6Jcc origin=user status=idle name=未命名
  - # session_1791303466231_5x5ygnm51 核=ses_eef16294affe9rYeX5kyC3JVHO origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791303466222_s9u5ju8eo 核=ses_eef162309ffef5m8Y4uHjhi70w origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791303466214_yiixo6klv 核=ses_eef1642f9ffeev5QlXgNxiQOsw origin=user status=idle name=三步顺序发起 eureka 子代理数字输出任务
  - ## session_1791303466206_ekf73wa5p 核=ses_eef0c41d5ffey8T4dj8Z90uFvN origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791303466198_5p6emxdmo 核=ses_eef0c4a4affebkjm1XWCY5B4Gr origin=delegation status=idle name=执行任务T (@eureka subagent)
  -  session_1791303466190_gpebzw44n 核=ses_eef0c5d9cffefFSvaRa6Jf92Zm origin=user status=idle name=委派 eureka 子代理执行嵌套任务
  - ## session_1791303466183_n2npjypki 核=ses_eef03dc2effef8hkLdmTLgGyJJ origin=delegation status=idle name=E8 nested probe (@eureka subagent)
  - # session_1791303466175_r33ihqx0s 核=ses_eef03e22effeXtDGjT20uveecF origin=delegation status=idle name=E8NEST-A2 nested task (@eureka subagent)
  -  session_1791303466167_tpd87zful 核=ses_eef03f741ffe6FfdyB7GgVG6cG origin=user status=idle name=嵌套 eureka 子代理返回 NEEDLE-E8NEST-L2
  - # session_1791303466157_lov05fk7o 核=ses_eef02afb8ffe14XE81d3j90QqZ origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791303466148_aldkbq2at 核=ses_eef02aa88ffeRgcX4QtOElWr0k origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 10 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eedfb2bc5ffeY6L4iUrwrd6Jcc [kernel] idle→busy @1791303704047（session.status）
  - ses_eedfb2bc5ffeY6L4iUrwrd6Jcc [kernel] busy→idle @1791303708395（session.status）
  - ses_eedfb2bc5ffeY6L4iUrwrd6Jcc [kernel] idle→busy @1791303726780（session.status）
  - ses_eedfb2bc5ffeY6L4iUrwrd6Jcc [kernel] busy→idle @1791303733278（session.status）
  - ses_eedfb2bc5ffeY6L4iUrwrd6Jcc [kernel] idle→busy @1791303752246（session.status）
  - ses_eedfb2bc5ffeY6L4iUrwrd6Jcc [kernel] busy→idle @1791303890870（session.status）
  - ses_eedfb2bc5ffeY6L4iUrwrd6Jcc [kernel] idle→busy @1791303907054（session.status）
  - ses_eedfb2bc5ffeY6L4iUrwrd6Jcc [kernel] busy→idle @1791303912023（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=2 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=612 p50=612 p99=612 max=612 B
  - message.updated: n=33 min=365 p50=391 p99=641 max=641 B
  - session.next.text.started: n=12 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=18 min=612 p50=686 p99=687 max=687 B
  - session.status: n=27 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=11 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=6 min=243 p50=243 p99=243 max=243 B
事件总数 418
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 1
  - [orphan] parent_not_in_nodes: parentId=session_1791303465707_z3py84rd5 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 85 条，seq 游标 123，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 62 / 聚合 301（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 517ms
核 KRL: ACTIVE，就绪耗时 517ms
桥 BRG: IDLE，就绪耗时 517ms
渲 RND: ACTIVE，就绪耗时 517ms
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
