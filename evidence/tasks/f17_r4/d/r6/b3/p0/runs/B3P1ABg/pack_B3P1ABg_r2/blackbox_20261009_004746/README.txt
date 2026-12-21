eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T16:47:46.807Z
实例标识: B3P1ABg（mode=dev，offset=0）
主进程 uptime: 00:06:24
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=4c09c2cf44a68b22bb6f248cacab24c8

链与链线
--------
链线形态: continuous（PULSE AGE=1347ms，T_path_ok=1500ms，判定时刻 2026-10-08T16:47:46.807Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T16:47:46.329Z（reportAge=478ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1347ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 213 次，最长 350ms，p50=154ms p99=231ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T16:46:26.151Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T16:47:46.328Z
链位 2 核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-08T16:47:46.328Z
链位 3 桥 BRG: IDLE，末次应答 57ms，asOf 2026-10-08T16:47:46.328Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T16:47:46.328Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T16:47:46.328Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T16:47:46.328Z
核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-08T16:47:46.328Z
桥 BRG: IDLE，末次应答 57ms，asOf 2026-10-08T16:47:46.328Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T16:47:46.328Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T16:47:46.328Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-08T16:43:10.383Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T16:43:09.912Z
U1: IDLE，末次活动 2026-10-08T16:41:12.825Z
U2: IDLE，末次活动 2026-10-08T16:42:22.776Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T16:47:46.329Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_ee46dc592ffe9To4vI167rYbW4 行=session_1791477792179_2t511vrhr GN-004/governance/idle
  - 核=ses_ee46c9511ffeE4CjF8LMitLRAz 行=session_1791477792162_jexsuw15o 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee46c848fffarkthDMDrBjnFoB 行=session_1791477792144_9ldffivqo GN-004/governance/idle
  - 核=ses_ee46c9bc2ffe8KDxKMt8s3QzOV 行=session_1791477792153_skrs4vmwf f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee46c9755ffeZotsYj6YeWRSK4 行=session_1791477792172_bglg6s483 f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee45bcd4effeAIEUz4w4DV2FcZ 行=session_1791477792107_4b30dz7c4 执行任务U受控阻塞测试 (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 2 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee398ca69ffe2TFD222NYv3tRz#1 ses=ses_ee398ca69ffe2TFD222NYv3tRz admitted=1791477894775 送模型=1791477894989 差=214ms step=1 首工具=null end=1791477912262(stop)
  - ses_ee398ca69ffe2TFD222NYv3tRz#2 ses=ses_ee398ca69ffe2TFD222NYv3tRz admitted=1791477929286 送模型=1791477929427 差=141ms step=1 首工具=null end=1791478030315(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/758（截断 694），根 27 个，深度不可判（孤儿/环）0 个
  -  session_1791477804613_tmvmkc1mi 核=ses_ee398ca69ffe2TFD222NYv3tRz origin=user status=idle name=未命名
  -  session_1791477881836_ihgks8w6t 核=ses_ee398e423ffeYqgwRfHwVIdqu8 origin=user status=idle name=New session - 2026-10-08T16:44:41.820Z
  - # session_1791477792179_2t511vrhr 核=ses_ee46dc592ffe9To4vI167rYbW4 origin=governance status=idle name=GN-004
  -  session_1791477792196_fl5av72hd 核=ses_ee46dec96ffe27xS6RxC8ZgCf0 origin=user status=idle name=F20B63 nested subagent sleep task test
  -  session_1791477792188_mdc3fw2us 核=ses_ee46dc7bdffeQwYZWynJ721mZD origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791477792172_bglg6s483 核=ses_ee46c9755ffeZotsYj6YeWRSK4 origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - ## session_1791477792162_jexsuw15o 核=ses_ee46c9511ffeE4CjF8LMitLRAz origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791477792153_skrs4vmwf 核=ses_ee46c9bc2ffe8KDxKMt8s3QzOV origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791477792144_9ldffivqo 核=ses_ee46c848fffarkthDMDrBjnFoB origin=governance status=idle name=GN-004
  -  session_1791477792136_7vnln6xyv 核=ses_ee46cb56bffePM2iszfX309fgT origin=user status=idle name=Eureka 子代理嵌套 sleep 任务
  -  session_1791477792129_i5q6bbfsx 核=ses_ee46531ccffeQ2c9AxffPU99vO origin=user status=idle name=F20B63 嵌套子代理阻塞并发测试
  -  session_1791477792122_dfsd6peqf 核=ses_ee460f41cffezI3H58Gf8kdv0I origin=user status=idle name=F20B63 sleep 任务并发终止测试
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 4 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee398ca69ffe2TFD222NYv3tRz [kernel] null→busy @1791477894989（session.status）
  - ses_ee398ca69ffe2TFD222NYv3tRz [kernel] busy→idle @1791477912293（session.status）
  - ses_ee398ca69ffe2TFD222NYv3tRz [kernel] idle→busy @1791477929427（session.status）
  - ses_ee398ca69ffe2TFD222NYv3tRz [kernel] busy→idle @1791478030493（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=2 min=80 p50=80 p99=80 max=80 B
  - session.created: n=3 min=546 p50=546 p99=612 max=612 B
  - message.updated: n=12 min=365 p50=571 p99=644 max=644 B
  - session.next.text.started: n=4 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=7 min=612 p50=687 p99=688 max=688 B
  - session.status: n=12 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=4 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
事件总数 4763
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 166 条，seq 游标 224，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 68 / 聚合 4663（使 seq 洞可解释）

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
