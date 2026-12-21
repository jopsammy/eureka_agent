eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T08:00:21.195Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:05:03
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=849ms，T_path_ok=1500ms，判定时刻 2026-10-07T08:00:21.195Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T08:00:20.925Z（reportAge=270ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 849ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 118 次，最长 1178ms，p50=130ms p99=519ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T07:57:34.287Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=3 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:00:20.924Z
链位 2 核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-07T08:00:20.924Z
链位 3 桥 BRG: IDLE，末次应答 98ms，asOf 2026-10-07T08:00:20.924Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:00:20.924Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T08:00:20.924Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:00:20.924Z
核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-07T08:00:20.924Z
桥 BRG: IDLE，末次应答 98ms，asOf 2026-10-07T08:00:20.924Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:00:20.924Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T08:00:20.924Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 0ms，asOf 2026-10-07T07:57:29.452Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T07:57:28.948Z
U1: IDLE，末次活动 2026-10-07T07:44:51.924Z
U2: IDLE，末次活动 2026-10-07T07:52:01.653Z
U3: IDLE，末次活动 2026-10-07T07:51:59.316Z
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T08:00:20.925Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 8 条，采样口径=recent_main_fallback
  - 核=ses_eea9fb339ffe7XLVsa9z25TnQz 行=session_1791359995342_ganmbes5r 统计 modules 顶层 .py 数量/delegation/succeeded
  - 核=ses_eed3c9cfcffe7cBtYTr8zFRDz5 行=session_1791359851572_zws2bi5w0 计数 modules 顶层 py 文件 (@explore subagent)/delegation/idle
  - 核=ses_eed3df3eaffeIrWslQ2jcfZzds 行=session_1791359851580_4kxqsdccn 计数 modules 顶层 py 文件 (@explore subagent)/delegation/idle
  - 核=ses_eed2539d2ffeUlb9wiA117OZiD 行=session_1791359851550_rxmcjznyu 统计py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eed2bbb1bffepSjH1HeylG9ynK 行=session_1791359851557_j5aamtks4 统计py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eed19b6c1ffetpcHr3H6YN96ex 行=session_1791359851463_wbpvtnml5 统计modules顶层py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eed1ab556ffehkbtoPmhLC1bF8 行=session_1791359851475_3pfxc3udt 统计modules顶层py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eed1baa53ffe2hm87oz2sP2Fps 行=session_1791359851487_nsdbodhdl 统计modules顶层py文件数 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 4 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eeaa06f29ffeKw0eqvFQwfykrW#1 ses=ses_eeaa06f29ffeKw0eqvFQwfykrW admitted=1791359951900 送模型=1791359951967 差=67ms step=null 首工具=null end=进行中
  - ses_eeaa06f29ffeKw0eqvFQwfykrW#2 ses=ses_eeaa06f29ffeKw0eqvFQwfykrW admitted=1791359971141 送模型=1791359971180 差=39ms step=1 首工具=null end=1791359974067(stop)
  - ses_eeaa06f29ffeKw0eqvFQwfykrW#3 ses=ses_eeaa06f29ffeKw0eqvFQwfykrW admitted=1791359992074 送模型=1791359992224 差=150ms step=2 首工具=1791359998981 end=1791360007233(stop)
  - ses_eea9fb339ffe7XLVsa9z25TnQz#4 ses=ses_eea9fb339ffe7XLVsa9z25TnQz admitted=1791359999175 送模型=1791359999313 差=138ms step=3 首工具=1791360000731 end=1791360003613(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/758（截断 694），根 26 个，深度不可判（孤儿/环）0 个
  -  session_1791359862850_gbs81qzex 核=ses_eeaa06f29ffeKw0eqvFQwfykrW origin=user status=idle name=未命名
  - # session_1791359995342_ganmbes5r 核=ses_eea9fb339ffe7XLVsa9z25TnQz origin=delegation status=succeeded name=统计 modules 顶层 .py 数量
  -  session_1791359857697_ngqab8oae 核= origin=user status=idle name=未命名
  -  session_1791359851643_vit52asw0 核=ses_eedd5d35dffeTtVQ3TXuMc8Ahx origin=user status=idle name=分布式系统一致性模型与共识算法讨论
  -  session_1791359851632_dw30w2ood 核=ses_eeda83625ffe5sg1TnmQgVEcYc origin=user status=idle name=New session - 2026-10-06T17:51:45.626Z
  -  session_1791359851605_jyxyzohoi 核=ses_eed9a4b9cffe5s9iOV37QrC3Au origin=user status=idle name=New session - 2026-10-06T18:06:57.635Z
  -  session_1791359851596_7rnnpua1f 核=ses_eed932538ffe6Evl7GDxq1qfYW origin=user status=idle name=New session - 2026-10-06T18:14:46.215Z
  -  session_1791359851587_5a7ff5xbn 核=ses_eed82e8eeffeM0NbPOkQCgUTID origin=user status=idle name=New session - 2026-10-06T18:32:30.225Z
  - # session_1791359851580_4kxqsdccn 核=ses_eed3df3eaffeIrWslQ2jcfZzds origin=delegation status=idle name=计数 modules 顶层 py 文件 (@explore subagent)
  - # session_1791359851572_zws2bi5w0 核=ses_eed3c9cfcffe7cBtYTr8zFRDz5 origin=delegation status=idle name=计数 modules 顶层 py 文件 (@explore subagent)
  -  session_1791359851564_ecbqm24m7 核=ses_eed3ed7a5ffem5gtdD397m2B0k origin=user status=idle name=New session - 2026-10-06T19:46:51.098Z
  - # session_1791359851557_j5aamtks4 核=ses_eed2bbb1bffepSjH1HeylG9ynK origin=delegation status=idle name=统计py文件数 (@explore subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 10 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eeaa06f29ffeKw0eqvFQwfykrW [kernel] idle→busy @1791359971180（session.status）
  - ses_eeaa06f29ffeKw0eqvFQwfykrW [kernel] busy→idle @1791359974077（session.status）
  - ses_eeaa06f29ffeKw0eqvFQwfykrW [kernel] idle→busy @1791359992224（session.status）
  - ses_eea9fb339ffe7XLVsa9z25TnQz [lifecycle] null→spawned @1791359999037（subagent-start）
  - ses_eea9fb339ffe7XLVsa9z25TnQz [kernel] null→busy @1791359999313（session.status）
  - ses_eea9fb339ffe7XLVsa9z25TnQz [lifecycle] spawned→finished @1791360003744（subagent-finish）
  - ses_eea9fb339ffe7XLVsa9z25TnQz [kernel] busy→idle @1791360003764（session.status）
  - ses_eeaa06f29ffeKw0eqvFQwfykrW [kernel] busy→idle @1791360007363（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=3 min=80 p50=80 p99=80 max=80 B
  - plugin.added: n=135 min=87 p50=93 p99=108 max=108 B
  - catalog.updated: n=6 min=79 p50=79 p99=79 max=79 B
  - reference.updated: n=3 min=81 p50=81 p99=81 max=81 B
  - integration.updated: n=3 min=83 p50=83 p99=83 max=83 B
  - session.created: n=2 min=613 p50=624 p99=624 max=624 B
  - message.updated: n=31 min=365 p50=571 p99=649 max=649 B
  - session.next.text.started: n=7 min=225 p50=225 p99=225 max=225 B
事件总数 675
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=56ms p95=56ms max=56ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 5
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791359850875_ym9uyl2xl 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791359850875_ym9uyl2xl 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 372，首行 seq 49，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 189 / 聚合 402（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 512ms
核 KRL: FAILED，就绪耗时 512ms
桥 BRG: IDLE，就绪耗时 512ms
渲 RND: ACTIVE，就绪耗时 512ms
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
