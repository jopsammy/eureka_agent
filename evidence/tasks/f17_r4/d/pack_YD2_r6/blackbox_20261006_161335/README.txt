eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T08:13:35.350Z
主进程 uptime: 00:09:33
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=58e400e8b82bd83071d6cf1cd746a55f

链与链线
--------
链线形态: continuous（PULSE AGE=616ms，T_path_ok=1500ms，判定时刻 2026-10-06T08:13:35.350Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T08:13:34.318Z（reportAge=1032ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 616ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 278 次，最长 429ms，p50=113ms p99=381ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T08:06:18.633Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T08:13:34.318Z
链位 2 核 KRL: ACTIVE，末次应答 241ms，asOf 2026-10-06T08:13:34.318Z
链位 3 桥 BRG: ACTIVE，末次应答 705ms，asOf 2026-10-06T08:13:34.318Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T08:13:34.318Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T08:13:34.318Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T08:13:34.318Z
核 KRL: ACTIVE，末次应答 241ms，asOf 2026-10-06T08:13:34.318Z
桥 BRG: ACTIVE，末次应答 705ms，asOf 2026-10-06T08:13:34.318Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T08:13:34.318Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T08:13:34.318Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-06T08:06:14.537Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-06T08:06:13.759Z
U1: IDLE，末次活动 2026-10-06T07:53:38.129Z
U2: IDLE，末次活动 2026-10-06T08:06:14.506Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T08:13:34.318Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=65899s
委派子会话: 共 16 条，采样口径=recent_main_fallback
  - 核=ses_f0f95e53dffe2LUF6XisNItKVt 行=session_1790739880777_s3h7s0hdf Web search OpenAI release/delegation/idle
  - 核=ses_f0f26c108ffedKSGF8X6zF3J0I 行=session_1790747164473_eoiluyio9 Count py files in modules/delegation/idle
  - 核=ses_f0f26bfbdffe0UxSkcH8ZIaXsc 行=session_1790747164791_f5dacjw3q Count py files in test_reports/delegation/idle
  - 核=ses_eefbe411bffe4eZP1oq53QgW56 行=session_1791274107926_r06wd8nhd 统计modules顶层py文件/delegation/succeeded
  - 核=ses_eefbd706bffeQZvPbI86eOmtik 行=session_1791274160752_0vj46idad 统计modules顶层py文件/delegation/succeeded
  - 核=ses_eefbbcc21ffeArrlD6jO8onkO0 行=session_1791274355781_vcx4rxqd4 统计modules顶层py文件/delegation/succeeded
  - 核=ses_ef30d075affeo2vWblwKWUzwvb 行=session_1791273865824_wxug2qe4p PONG-S8 test (@general subagent)/delegation/idle
  - 核=ses_ef311ee7effedDEB5sWB2fQS2h 行=session_1791273865845_r7lnhxu79 PONG-S8 test (@general subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 9 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_f0f968ad3ffe8fQQt199wieJjn#2 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791274081008 送模型=1791274081305 差=297ms step=1 首工具=null end=1791274087580(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#3 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791274105195 送模型=1791274105439 差=244ms step=2 首工具=1791274107832 end=1791274147657(stop)
  - ses_eefbe411bffe4eZP1oq53QgW56#4 ses=ses_eefbe411bffe4eZP1oq53QgW56 admitted=1791274108096 送模型=1791274108332 差=236ms step=4 首工具=1791274120403 end=1791274142402(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#5 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791274158686 送模型=1791274158997 差=311ms step=2 首工具=1791274160679 end=1791274353911(stop)
  - ses_eefbd706bffeQZvPbI86eOmtik#6 ses=ses_eefbd706bffeQZvPbI86eOmtik admitted=1791274161031 送模型=1791274161480 差=449ms step=5 首工具=1791274174899 end=1791274348170(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#7 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791274354954 送模型=1791274355194 差=240ms step=2 首工具=1791274355717 end=1791274379282(stop)
  - ses_eefbbcc21ffeArrlD6jO8onkO0#8 ses=ses_eefbbcc21ffeArrlD6jO8onkO0 admitted=1791274356051 送模型=1791274356414 差=363ms step=3 首工具=1791274362973 end=1791274372986(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#9 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791274397047 送模型=1791274397300 差=253ms step=1 首工具=null end=1791274404885(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/758（截断 694），根 41 个，深度不可判（孤儿/环）0 个
  -  session_1790739802504_oy505msi7 核=ses_f0f968ad3ffe8fQQt199wieJjn origin=user status=idle name=未命名
  - # session_1791274355781_vcx4rxqd4 核=ses_eefbbcc21ffeArrlD6jO8onkO0 origin=delegation status=succeeded name=统计modules顶层py文件
  - # session_1791274160752_0vj46idad 核=ses_eefbd706bffeQZvPbI86eOmtik origin=delegation status=succeeded name=统计modules顶层py文件
  - # session_1791274107926_r06wd8nhd 核=ses_eefbe411bffe4eZP1oq53QgW56 origin=delegation status=succeeded name=统计modules顶层py文件
  -  session_1791273865987_da0wa4t7n 核=ses_ef9044980ffeDIKULw7m6purms origin=user status=idle name=并发委派 subagent 测试系统通畅性
  -  session_1791273865976_kwxrva9nd 核=ses_ef9069aa3ffeBHvNa6OvHLrT1f origin=user status=idle name=委派subagent测试系统并发通畅性
  - # session_1791273865967_gvg4b8lh4 核=ses_ef31b3624ffecaCPML7R27jWbg origin=delegation status=idle name=PONG-R1 test (@general subagent)
  -  session_1791273865958_b6je53wdo 核=ses_ef31b1216ffenB4NGnT6Y6JE0X origin=user status=idle name=F19E6C-R1 状态锚点写入
  - # session_1791273865949_1ait8kezd 核=ses_ef3160cf7ffeWyQMMopKgfD2g6 origin=delegation status=idle name=PONG-R2 test (@general subagent)
  - # session_1791273865938_5r3h9swrf 核=ses_ef3160c2dffeeE1rkqctFrnB6r origin=delegation status=idle name=PONG-R3 test (@general subagent)
  -  session_1791273865929_ttciugbji 核=ses_ef315f1d8ffeSi8BM7m5fo2d5y origin=user status=idle name=写入状态锚点 F19E6C-R3:步1
  -  session_1791273865916_dcw0w0etp 核=ses_ef315ff9affeK4qHow1Q3JLxXb origin=user status=idle name=状态锚点写入 F19E6C-R2:步1
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 26 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eefbbcc21ffeArrlD6jO8onkO0 [lifecycle] null→spawned @1791274355779（subagent-start）
  - ses_eefbbcc21ffeArrlD6jO8onkO0 [kernel] null→busy @1791274356414（session.status）
  - ses_eefbd706bffeQZvPbI86eOmtik [coordinator] running→succeeded @1791274359979（coordinator.diff）
  - ses_eefbbcc21ffeArrlD6jO8onkO0 [lifecycle] spawned→finished @1791274373429（subagent-finish）
  - ses_eefbbcc21ffeArrlD6jO8onkO0 [kernel] busy→idle @1791274373429（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791274379484（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791274397300（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791274405135（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - message.updated: n=102 min=365 p50=573 p99=651 max=651 B
  - session.next.text.started: n=18 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=42 min=685 p50=708 p99=779 max=779 B
  - session.status: n=69 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=30 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=21 min=243 p50=243 p99=243 max=243 B
  - session.next.text.delta: n=305 min=237 p50=239 p99=245 max=248 B
事件总数 3561
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=3 p50=71ms p95=92ms max=92ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 2
  - [orphan] parent_not_in_nodes: parentId=session_1791273865328_0c1ut7r9l 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791273865328_0c1ut7r9l 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 373，首行 seq 99，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 174 / 聚合 3166（使 seq 洞可解释）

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
