eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-25T10:03:13.736Z
实例标识: dev-default（mode=dev，offset=0）
主进程 uptime: 00:11:55
schema 版本: snapshot 1.9.0 / ipc 1.2.1
dist md5: blackbox=0d23b3cc374c309e746881a61383db30 idePanel=df5d7509653519ce33e107483ec13c30

链与链线
--------
链线形态: continuous（PULSE AGE=513ms，T_path_ok=1500ms，判定时刻 2026-10-25T10:03:13.736Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-25T10:03:12.841Z（reportAge=895ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 513ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 15 次，最长 352ms，p50=100ms p99=352ms（长任务时长分位口径）
hydration 时刻: 2026-10-25T09:51:30.392Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=2 fail=0
集群树 UI（clusterTree）: 面板关闭（present=false）trigger=idle 根=null 节点=0 运行=0 终止=0 选中=null
  终止事实（UI 投影）=0 归档快照=0 状态桶: running=0 blocked=0 requested=0 completed=0 terminated=0 unknown=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-25T10:03:13.385Z
链位 2 核 KRL: ACTIVE，末次应答 9ms，asOf 2026-10-25T10:03:13.385Z
链位 3 桥 BRG: IDLE，末次应答 30ms，asOf 2026-10-25T10:03:13.385Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-25T10:03:13.385Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-25T10:03:13.385Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-25T10:03:13.385Z
核 KRL: ACTIVE，末次应答 9ms，asOf 2026-10-25T10:03:13.385Z
桥 BRG: IDLE，末次应答 30ms，asOf 2026-10-25T10:03:13.385Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-25T10:03:13.385Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-25T10:03:13.385Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-25T09:51:35.695Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-25T09:51:35.337Z
U1: IDLE，末次活动 2026-10-25T09:51:12.635Z
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-25T10:03:12.841Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 共 1 条（列前 8 条）
  - blackbox-snapshot-cancelled-1.9.0-20261024 awaiting_human age=109081s
委派子会话: 共 9 条，采样口径=recent_main_fallback
  - 核=ses_e8d862111ffe33Y6GMC7JaPiZS 行=session_1792921952021_igdwdbtvq delegation/succeeded
  - 核=ses_e8d853730ffeNe6wRJsx3pqvNs 行=session_1792922011988_ace3p2zrr delegation/cancelled
  - 核=ses_e8d8e1b2effeHiaYCrLamvDmrt 行=session_1792921429501_9zi0yo6kg delegation/idle
  - 核=ses_e8d8e184fffeHoST81Y5UGBEAJ 行=session_1792921430632_91z0bqyih delegation/idle
  - 核=ses_e8dbd79e3ffedJP7ta9cxejhmm 行=session_1792918324832_lxu0t9qmx delegation/idle
  - 核=ses_e8dbd789fffefY8J6T9FnfHyjT 行=session_1792918325148_6d0706uxi delegation/idle
  - 核=ses_e8dbd73baffeNLbP9Shu3QVqkC 行=session_1792918326518_39fa1wkli delegation/idle
  - 核=ses_e8dbd68b2ffe8icvzGfK56KH8l 行=session_1792918329298_y1volee59 delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 4 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_e8d86396fffeTgcEACHk07B5ey#1 ses=ses_e8d86396fffeTgcEACHk07B5ey admitted=1792921945969 送模型=1792921946030 差=61ms step=2 首工具=1792921955193 end=1792921996090(stop)
  - ses_e8d862111ffe33Y6GMC7JaPiZS#2 ses=ses_e8d862111ffe33Y6GMC7JaPiZS admitted=1792921952018 送模型=1792921952018 差=0ms step=1 首工具=null end=1792921970353(stop)
  - ses_e8d86396fffeTgcEACHk07B5ey#3 ses=ses_e8d86396fffeTgcEACHk07B5ey admitted=1792922002606 送模型=1792922002646 差=40ms step=2 首工具=1792922015145 end=1792922080893(stop)
  - ses_e8d853730ffeNe6wRJsx3pqvNs#4 ses=ses_e8d853730ffeNe6wRJsx3pqvNs admitted=1792922012043 送模型=1792922012044 差=1ms step=1 首工具=1792922027584 end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/3538（截断 3474），根 5 个，深度不可判（孤儿/环）0 个
  -  session_1792918935408_lx31ni7z1 核=ses_e8d86396fffeTgcEACHk07B5ey origin=user status=idle name=未命名
  - # session_1792922011988_ace3p2zrr 核=ses_e8d853730ffeNe6wRJsx3pqvNs origin=delegation status=cancelled name=GN-004 sleep 300s
  - # session_1792921952021_igdwdbtvq 核=ses_e8d862111ffe33Y6GMC7JaPiZS origin=delegation status=succeeded name=GN-004 name only
  -  session_1792591630859_7s4l2vok5 核=ses_ea1366652ffe2v5B7WR1KwaZx9 origin=user status=idle name=未命名
  - # session_1792921430632_91z0bqyih 核=ses_e8d8e184fffeHoST81Y5UGBEAJ origin=delegation status=idle name=运行 print ok 命令
  - # session_1792921429501_9zi0yo6kg 核=ses_e8d8e1b2effeHiaYCrLamvDmrt origin=delegation status=idle name=运行 sleep 120 命令
  -  session_1792918261940_xww5cfuei 核=ses_e8dbd994dffeX1VjjzEIGb0b0d origin=user status=idle name=未命名
  - ### session_1792918406567_0a08621zn 核=ses_e8dbc3b10ffe6HWprSCjPb0z8O origin=delegation status=idle name=叶4 sleep 180秒测试
  - ### session_1792918399830_67unpzjcc 核=ses_e8dbc5548ffeboYlwXnZNLO87X origin=delegation status=idle name=叶3 身份回报
  - ## session_1792918350984_kcy9jt7pp 核=ses_e8dbd13b7ffepkQFUBwos5x7HM origin=delegation status=idle name=M4 中层委派叶4 sleep180
  - ## session_1792918349374_y82ytq6xj 核=ses_e8dbd1a39ffe84RDHtMKa3FeXQ origin=delegation status=idle name=M3 中层委派叶3
  - ## session_1792918348161_33e7l9p5o 核=ses_e8dbd1f09ffe5xutPfP4HYRor1 origin=delegation status=idle name=叶2 报名字
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 13 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_e8d86396fffeTgcEACHk07B5ey [kernel] busy→idle @1792921996092（session.status）
  - ses_e8d86396fffeTgcEACHk07B5ey [kernel] idle→busy @1792922002646（session.status）
  - ses_e8d853730ffeNe6wRJsx3pqvNs [lifecycle] null→spawned @1792922011984（subagent-start）
  - ses_e8d853730ffeNe6wRJsx3pqvNs [kernel] null→busy @1792922012044（session.status）
  - ses_e8d853730ffeNe6wRJsx3pqvNs [lifecycle] spawned→finished @1792922052628（subagent-finish）
  - ses_e8d853730ffeNe6wRJsx3pqvNs [kernel] busy→idle @1792922052630（session.status）
  - ses_e8d853730ffeNe6wRJsx3pqvNs [coordinator] running→cancelled @1792922061158（coordinator.diff）
  - ses_e8d86396fffeTgcEACHk07B5ey [kernel] busy→idle @1792922080895（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=3 min=594 p50=595 p99=602 max=602 B
  - message.updated: n=30 min=365 p50=586 p99=688 max=688 B
  - session.next.text.started: n=7 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=16 min=597 p50=665 p99=747 max=747 B
  - session.status: n=25 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=9 min=133 p50=133 p99=133 max=133 B
  - subagent-start: n=2 min=319 p50=320 p99=320 max=320 B
事件总数 984
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=41629ms p95=41629ms max=41629ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 112 条，seq 游标 145，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 55 / 聚合 861（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 514ms
核 KRL: ACTIVE，就绪耗时 514ms
桥 BRG: IDLE，就绪耗时 514ms
渲 RND: ACTIVE，就绪耗时 514ms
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
