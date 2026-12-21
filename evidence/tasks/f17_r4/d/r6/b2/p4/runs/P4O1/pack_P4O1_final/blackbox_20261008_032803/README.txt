eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T19:28:03.954Z
实例标识: P4O1（mode=dev，offset=0）
主进程 uptime: 00:15:49
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=eb70a5aa9a04d30758c40739e2835c7e

链与链线
--------
链线形态: continuous（PULSE AGE=510ms，T_path_ok=1500ms，判定时刻 2026-10-07T19:28:03.954Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T19:28:03.127Z（reportAge=827ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 510ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 1892 次，最长 168ms，p50=85ms p99=152ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T19:14:30.544Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=8 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T19:28:03.639Z
链位 2 核 KRL: FAILED，末次应答 1ms，asOf 2026-10-07T19:28:03.639Z
链位 3 桥 BRG: IDLE，末次应答 31ms，asOf 2026-10-07T19:28:03.639Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T19:28:03.639Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T19:28:03.639Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T19:28:03.639Z
核 KRL: FAILED，末次应答 1ms，asOf 2026-10-07T19:28:03.639Z
桥 BRG: IDLE，末次应答 31ms，asOf 2026-10-07T19:28:03.639Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T19:28:03.639Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T19:28:03.639Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 0ms，asOf 2026-10-07T19:14:26.165Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T19:14:25.965Z
U1: IDLE，末次活动 2026-10-07T19:12:06.195Z
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T19:28:03.127Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_f0f95e53dffe2LUF6XisNItKVt 行=session_1790739880777_s3h7s0hdf Web search OpenAI release/delegation/idle
  - 核=ses_f0f26c108ffedKSGF8X6zF3J0I 行=session_1790747164473_eoiluyio9 Count py files in modules/delegation/idle
  - 核=ses_f0f26bfbdffe0UxSkcH8ZIaXsc 行=session_1790747164791_f5dacjw3q Count py files in test_reports/delegation/idle
  - 核=ses_ee9c522a5ffenKMD2YMhHG8ia8 行=session_1791400467845_65doxfwz7 统计modules下py文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee9ba196affeBhy5q2RjqPleoF 行=session_1791400467832_z0v9tzeof 统计 modules 顶层 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee9b45887ffe5MY5KsaipSbzAm 行=session_1791400467814_qlwgzi4dg 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_f0f968ad3ffe8fQQt199wieJjn#1 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791400555909 送模型=1791400555920 差=11ms step=null 首工具=null end=进行中
  - ses_f0f968ad3ffe8fQQt199wieJjn#2 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791400571858 送模型=1791400571900 差=42ms step=1 首工具=null end=1791400592464(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#3 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791400616021 送模型=1791400616137 差=116ms step=1 首工具=null end=1791400707867(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#4 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791400951511 送模型=1791400951563 差=52ms step=1 首工具=null end=1791400959951(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#5 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791400979880 送模型=1791400980009 差=129ms step=null 首工具=null end=进行中
  - ses_f0f968ad3ffe8fQQt199wieJjn#6 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791400993145 送模型=1791400993324 差=179ms step=1 首工具=null end=1791401071376(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#7 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791401108894 送模型=1791401108987 差=93ms step=1 首工具=null end=1791401166125(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#8 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791401205738 送模型=1791401205893 差=155ms step=1 首工具=null end=1791401250498(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/755（截断 691），根 20 个，深度不可判（孤儿/环）0 个
  -  session_1790739802504_oy505msi7 核=ses_f0f968ad3ffe8fQQt199wieJjn origin=user status=idle name=未命名
  -  session_1791400467853_z279rflhg 核=ses_ee9d1d35afferz5k4PVpQEGlW9 origin=user status=idle name=New session - 2026-10-07T11:44:47.269Z
  - # session_1791400467845_65doxfwz7 核=ses_ee9c522a5ffenKMD2YMhHG8ia8 origin=delegation status=idle name=统计modules下py文件数 (@explore subagent)
  -  session_1791400467838_m3zvfwsss 核=ses_ee9c5aae2ffeVzMaHH2qgo5rt2 origin=user status=idle name=New session - 2026-10-07T11:58:04.061Z
  - # session_1791400467832_z0v9tzeof 核=ses_ee9ba196affeBhy5q2RjqPleoF origin=delegation status=idle name=统计 modules 顶层 py 文件数 (@explore subagent)
  -  session_1791400467823_sba6fw5qx 核=ses_ee9baa456ffeWHoM5RgIbNoZLs origin=user status=idle name=New session - 2026-10-07T12:10:06.633Z
  - # session_1791400467814_qlwgzi4dg 核=ses_ee9b45887ffe5MY5KsaipSbzAm origin=delegation status=idle name=统计 modules 目录 py 文件数 (@explore subagent)
  -  session_1791400467807_t5w1avew8 核=ses_ee9b4e0caffeqG6tM932RLWIhz origin=user status=idle name=New session - 2026-10-07T12:16:24.373Z
  - # session_1791400467799_3nqksja37 核=ses_ee961384fffeR15LbtY9e6b1Z0 origin=delegation status=idle name=Count py files in modules (@explore subagent)
  -  session_1791400467792_20avtbhif 核=ses_ee961cf2fffefWr1lzNypKThzh origin=user status=idle name=New session - 2026-10-07T13:47:08.368Z
  - # session_1791400467785_u5p1nox97 核=ses_ee956e4bbffepJOStMHr4WkQKx origin=delegation status=idle name=统计modules下.py文件数 (@explore subagent)
  -  session_1791400467778_o78ndv487 核=ses_ee957a89affevocR9ha2uepb6I origin=user status=idle name=New session - 2026-10-07T13:58:13.605Z
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 16 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791400980009（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791400980082（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791400993324（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791401071496（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791401108987（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791401166304（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791401205893（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791401250633（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=8 min=80 p50=80 p99=80 max=80 B
  - message.updated: n=38 min=365 p50=391 p99=648 max=648 B
  - session.next.text.started: n=14 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=20 min=685 p50=686 p99=686 max=686 B
  - session.status: n=36 min=141 p50=141 p99=141 max=141 B
  - session.error: n=4 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=12 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=270 min=87 p50=93 p99=108 max=108 B
事件总数 12409
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 1
  - [orphan] parent_not_in_nodes: parentId=session_1791400467366_rbs4tg2on 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 574，首行 seq 67，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 340 / 聚合 11961（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 502ms
核 KRL: FAILED，就绪耗时 502ms
桥 BRG: IDLE，就绪耗时 502ms
渲 RND: ACTIVE，就绪耗时 502ms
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
