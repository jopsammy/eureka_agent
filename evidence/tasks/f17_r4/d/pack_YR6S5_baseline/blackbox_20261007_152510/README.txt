eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T07:25:10.671Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:04:28
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=511ms，T_path_ok=1500ms，判定时刻 2026-10-07T07:25:10.671Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T07:25:10.527Z（reportAge=144ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 511ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 49 次，最长 766ms，p50=155ms p99=766ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T07:23:10.805Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:25:10.526Z
链位 2 核 KRL: ACTIVE，末次应答 13ms，asOf 2026-10-07T07:25:10.526Z
链位 3 桥 BRG: ACTIVE，末次应答 82ms，asOf 2026-10-07T07:25:10.526Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:25:10.526Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T07:25:10.526Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:25:10.526Z
核 KRL: ACTIVE，末次应答 13ms，asOf 2026-10-07T07:25:10.526Z
桥 BRG: ACTIVE，末次应答 82ms，asOf 2026-10-07T07:25:10.526Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:25:10.526Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T07:25:10.526Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-07T07:23:02.078Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T07:23:01.527Z
U1: IDLE，末次活动 2026-10-07T06:56:06.308Z
U2: IDLE，末次活动 2026-10-07T07:23:01.901Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T07:25:10.527Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=149394s
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_eee190066ffepP7prpUm8DwppL 行=session_1791357668898_ivkqcyilw b6-nat-a (@eureka subagent)/delegation/idle
  - 核=ses_eee0dc51effeVeS2AUKqhiucar 行=session_1791357668833_e7qe0z93d b6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eee0dccb3ffeqqs4tnQwXNqykS 行=session_1791357668846_5s6karyf7 b6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eee0dd2d8ffeC2q87roWK2TYaz 行=session_1791357668860_lgfz1ryig b6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eee0d05feffem2duePTaQzKsWR 行=session_1791357668795_gr5k7wq1g b6-nat-a (@eureka subagent)/delegation/idle
  - 核=ses_eedf54221ffe5X697A7VAJ1Jgz 行=session_1791357668694_zkp5nk3u1 E9R3 O3 red todowrite probe (@general subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 3 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eeac1352cffeMo0f6bUoK5qcoP#1 ses=ses_eeac1352cffeMo0f6bUoK5qcoP admitted=1791357801153 送模型=1791357801248 差=95ms step=3 首工具=1791357802362 end=1791357809012(stop)
  - ses_eeac0c343ffeSfxpF0klxDiYst#2 ses=ses_eeac0c343ffeSfxpF0klxDiYst admitted=1791357830215 送模型=1791357830633 差=418ms step=3 首工具=1791357855154 end=1791357861224(stop)
  - ses_eeac0784cffexrv2sP3WWhtqOn#3 ses=ses_eeac0784cffexrv2sP3WWhtqOn admitted=1791357862658 送模型=1791357862878 差=220ms step=1 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/762（截断 698），根 38 个，深度不可判（孤儿/环）0 个
  -  session_1791357862380_0ychpls74 核=ses_eeac0784cffexrv2sP3WWhtqOn origin=user status=idle name=New session - 2026-10-07T07:24:07.475Z
  -  session_1791357828378_3zd40k6la 核=ses_eeac0c343ffeSfxpF0klxDiYst origin=user status=idle name=New session - 2026-10-07T07:23:48.285Z
  -  session_1791357822397_jq5bm7js0 核= origin=user status=idle name=未命名
  -  session_1791357813245_5kthtms5f 核= origin=user status=idle name=未命名
  -  session_1791357803162_o9tijp7g4 核= origin=user status=idle name=未命名
  -  session_1791357799146_5h5cfn8ym 核=ses_eeac1352cffeMo0f6bUoK5qcoP origin=user status=idle name=New session - 2026-10-07T07:23:19.123Z
  -  session_1791357796299_4g8vt1lg9 核= origin=user status=idle name=未命名
  -  session_1791357668923_lhzkimk7e 核=ses_eee36f7b5ffe69ornMdsAMG1Da origin=user status=idle name=三步顺序子代理任务与结果报告
  -  session_1791357668910_ced13gvlc 核=ses_eee2dbdb1ffem3M3sidocbqHgq origin=user status=idle name=分布式一致性模型与共识算法权衡
  - # session_1791357668898_ivkqcyilw 核=ses_eee190066ffepP7prpUm8DwppL origin=delegation status=idle name=b6-nat-a (@eureka subagent)
  -  session_1791357668885_0il46ljsv 核=ses_eee191a24ffepk4yXqd8UiKOEO origin=user status=idle name=发起 eureka 后台子代理任务
  -  session_1791357668873_fxn03og8l 核=ses_eee1613f8ffe9u9BPfC1hqgFCn origin=user status=idle name=分布式系统一致性模型与共识算法讨论
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 5 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eeac1352cffeMo0f6bUoK5qcoP [kernel] null→busy @1791357801248（session.status）
  - ses_eeac1352cffeMo0f6bUoK5qcoP [kernel] busy→idle @1791357809560（session.status）
  - ses_eeac0c343ffeSfxpF0klxDiYst [kernel] null→busy @1791357830633（session.status）
  - ses_eeac0c343ffeSfxpF0klxDiYst [kernel] busy→idle @1791357861698（session.status）
  - ses_eeac0784cffexrv2sP3WWhtqOn [kernel] null→busy @1791357862878（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=3 min=544 p50=545 p99=546 max=546 B
  - session.updated: n=18 min=634 p50=689 p99=706 max=706 B
  - message.updated: n=31 min=365 p50=571 p99=648 max=648 B
  - session.next.text.started: n=6 min=225 p50=225 p99=225 max=225 B
  - session.status: n=20 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=9 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=7 min=243 p50=243 p99=243 max=243 B
事件总数 772
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 4
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791357668166_t3dzciqq1 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 89 条，seq 游标 124，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 58 / 聚合 645（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 509ms
核 KRL: ACTIVE，就绪耗时 509ms
桥 BRG: IDLE，就绪耗时 509ms
渲 RND: ACTIVE，就绪耗时 509ms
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
