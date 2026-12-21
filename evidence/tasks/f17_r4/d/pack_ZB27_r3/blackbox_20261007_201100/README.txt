eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T12:11:00.476Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:04:37
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=538ms，T_path_ok=1500ms，判定时刻 2026-10-07T12:11:00.476Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T12:10:59.411Z（reportAge=1065ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 538ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 78 次，最长 438ms，p50=90ms p99=438ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T12:08:37.289Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=3 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T12:11:00.097Z
链位 2 核 KRL: ACTIVE，末次应答 7ms，asOf 2026-10-07T12:11:00.097Z
链位 3 桥 BRG: ACTIVE，末次应答 4ms，asOf 2026-10-07T12:11:00.097Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T12:11:00.097Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T12:11:00.097Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T12:11:00.097Z
核 KRL: ACTIVE，末次应答 7ms，asOf 2026-10-07T12:11:00.097Z
桥 BRG: ACTIVE，末次应答 4ms，asOf 2026-10-07T12:11:00.097Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T12:11:00.097Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T12:11:00.097Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 0ms，asOf 2026-10-07T12:08:33.215Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T12:08:32.521Z
U1: IDLE，末次活动 2026-10-07T08:12:57.953Z
U2: IDLE，末次活动 2026-10-07T11:58:46.052Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T12:10:59.411Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_ee9ba196affeBhy5q2RjqPleoF 行=session_1791375042986_nt4fn0qpd 统计 modules 顶层 py 文件数/delegation/succeeded
  - 核=ses_eeaeacd53ffeXzDD2AkfL215X9 行=session_1791374915234_b8z9ywbmq Execute task U (@eureka subagent)/delegation/idle
  - 核=ses_eeae60be9ffeYYj8pjwbaM1Wfz 行=session_1791374915155_yxsi00ee3 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_eeae61d22ffe2jEyo0qs6wE2XD 行=session_1791374915127_rny2q8y8f f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_eeae30269ffexv36xweMhTI4fj 行=session_1791374915137_itwcqs9sk GN-004/governance/idle
  - 核=ses_eeae61bc7ffeaospBs0dTAaHOZ 行=session_1791374915180_ym5x8tyws f20b63-sleep-b (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 4 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee9baa456ffeWHoM5RgIbNoZLs#1 ses=ses_ee9baa456ffeWHoM5RgIbNoZLs admitted=1791375008283 送模型=1791375008296 差=13ms step=null 首工具=null end=进行中
  - ses_ee9baa456ffeWHoM5RgIbNoZLs#2 ses=ses_ee9baa456ffeWHoM5RgIbNoZLs admitted=1791375023087 送模型=1791375023115 差=28ms step=1 首工具=null end=1791375026242(stop)
  - ses_ee9baa456ffeWHoM5RgIbNoZLs#3 ses=ses_ee9baa456ffeWHoM5RgIbNoZLs admitted=1791375039778 送模型=1791375039962 差=184ms step=2 首工具=1791375042954 end=1791375050730(stop)
  - ses_ee9ba196affeBhy5q2RjqPleoF#4 ses=ses_ee9ba196affeBhy5q2RjqPleoF admitted=1791375043123 送模型=1791375043331 差=208ms step=3 首工具=1791375045884 end=1791375048975(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/758（截断 694），根 27 个，深度不可判（孤儿/环）0 个
  -  session_1791374925355_4xjv72wwd 核=ses_ee9baa456ffeWHoM5RgIbNoZLs origin=user status=idle name=未命名
  - # session_1791375042986_nt4fn0qpd 核=ses_ee9ba196affeBhy5q2RjqPleoF origin=delegation status=succeeded name=统计 modules 顶层 py 文件数
  -  session_1791374919966_riynp3tso 核= origin=user status=idle name=未命名
  -  session_1791374915258_ywbvunsd3 核=ses_eeaeb63a6ffeR50G6ijZpaGE0N origin=user status=idle name=写入 S2:步3 状态锚点 JSON 文件
  - # session_1791374915251_8d9z7af8e 核=ses_eeaeaf9fdffe3CbTXxWteS8O9b origin=delegation status=idle name=统计modules目录py文件数 (@explore subagent)
  - # session_1791374915243_os5xmmaua 核=ses_eeaeacf65ffeh1OtcJiysn2rAR origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - ## session_1791374915234_b8z9ywbmq 核=ses_eeaeacd53ffeXzDD2AkfL215X9 origin=delegation status=idle name=Execute task U (@eureka subagent)
  -  session_1791374915225_zulg7mmqw 核=ses_eeaeaa4e7ffezbu1cv9jLb7J2k origin=user status=idle name=写入 S2:步4 状态锚点 JSON 文件
  - # session_1791374915216_p3wnx88q0 核=ses_eeae9578dffesMpyVh8s6LxdMV origin=delegation status=idle name=统计modules目录py文件数 (@explore subagent)
  - # session_1791374915207_90jc3imh1 核=ses_eeae7d038ffe9Vj9CjoFQ94UaH origin=delegation status=idle name=统计modules目录py文件数 (@explore subagent)
  - # session_1791374915190_rv16avp5d 核=ses_eeaead594ffev9T486S7m8pr58 origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791374915180_ym5x8tyws 核=ses_eeae61bc7ffeaospBs0dTAaHOZ origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 10 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee9baa456ffeWHoM5RgIbNoZLs [kernel] idle→busy @1791375023115（session.status）
  - ses_ee9baa456ffeWHoM5RgIbNoZLs [kernel] busy→idle @1791375026251（session.status）
  - ses_ee9baa456ffeWHoM5RgIbNoZLs [kernel] idle→busy @1791375039962（session.status）
  - ses_ee9ba196affeBhy5q2RjqPleoF [lifecycle] null→spawned @1791375042984（subagent-start）
  - ses_ee9ba196affeBhy5q2RjqPleoF [kernel] null→busy @1791375043331（session.status）
  - ses_ee9ba196affeBhy5q2RjqPleoF [lifecycle] spawned→finished @1791375049077（subagent-finish）
  - ses_ee9ba196affeBhy5q2RjqPleoF [kernel] busy→idle @1791375049092（session.status）
  - ses_ee9baa456ffeWHoM5RgIbNoZLs [kernel] busy→idle @1791375050841（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=3 min=80 p50=80 p99=80 max=80 B
  - plugin.added: n=135 min=87 p50=93 p99=108 max=108 B
  - catalog.updated: n=6 min=79 p50=79 p99=79 max=79 B
  - reference.updated: n=3 min=81 p50=81 p99=81 max=81 B
  - integration.updated: n=3 min=83 p50=83 p99=83 max=83 B
  - session.created: n=2 min=612 p50=625 p99=625 max=625 B
  - message.updated: n=31 min=365 p50=571 p99=649 max=649 B
  - session.next.text.started: n=7 min=225 p50=225 p99=225 max=225 B
事件总数 711
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=30ms p95=30ms max=30ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 1
  - [orphan] parent_not_in_nodes: parentId=session_1791374914678_99rydfpe9 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 376，首行 seq 46，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 189 / 聚合 442（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 511ms
核 KRL: FAILED，就绪耗时 511ms
桥 BRG: IDLE，就绪耗时 511ms
渲 RND: ACTIVE，就绪耗时 511ms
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
