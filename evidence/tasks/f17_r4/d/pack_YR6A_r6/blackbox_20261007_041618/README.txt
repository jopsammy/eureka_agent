eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T20:16:18.961Z
主进程 uptime: 00:14:08
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=9f55b22a509b260d8f8e449f8780747f

链与链线
--------
链线形态: continuous（PULSE AGE=845ms，T_path_ok=1500ms，判定时刻 2026-10-06T20:16:18.961Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T20:16:18.475Z（reportAge=486ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 845ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 379 次，最长 544ms，p50=160ms p99=440ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T20:04:26.938Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T20:16:18.473Z
链位 2 核 KRL: ACTIVE，末次应答 3ms，asOf 2026-10-06T20:16:18.473Z
链位 3 桥 BRG: FAILED，末次应答 355ms，asOf 2026-10-06T20:16:18.473Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T20:16:18.473Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T20:16:18.473Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T20:16:18.473Z
核 KRL: ACTIVE，末次应答 3ms，asOf 2026-10-06T20:16:18.473Z
桥 BRG: FAILED，末次应答 355ms，asOf 2026-10-06T20:16:18.473Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T20:16:18.473Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T20:16:18.473Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 2ms，asOf 2026-10-06T20:04:22.853Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-06T20:04:22.377Z
U1: IDLE，末次活动 2026-10-06T19:53:31.140Z
U2: IDLE，末次活动 2026-10-06T19:56:18.234Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T20:16:18.475Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=109263s
委派子会话: 共 11 条，采样口径=recent_main_fallback
  - 核=ses_eed2bbb1bffepSjH1HeylG9ynK 行=session_1791317263834_u6nu7bk8e 统计py文件数/delegation/succeeded
  - 核=ses_eed2539d2ffeUlb9wiA117OZiD 行=session_1791317690698_xd77bihl7 统计py文件数/delegation/succeeded
  - 核=ses_eeeeef16cffepWf8SNC2syBzPg 行=session_1791317064618_nj4teszrk f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef8c1ffeCDF3i84fR2DfDK 行=session_1791317064624_uotk1wuu1 f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef777ffebz5UNQJFOwRc8U 行=session_1791317064632_y2186ezf3 f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee64baeffem2mR3aRy4ymzNd 行=session_1791317064572_1a1y49mih f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee65397ffe6dH5357au0VhTu 行=session_1791317064580_h6825s7ms f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeee6452dffeuczdxqxF7vAORz 行=session_1791317064587_di5ifqhc9 f20w6-fg-c (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 7 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eed2c722cffeeyszQv38ZRTY2z#1 ses=ses_eed2c722cffeeyszQv38ZRTY2z admitted=1791317219895 送模型=1791317219912 差=17ms step=null 首工具=null end=进行中
  - ses_eed2c722cffeeyszQv38ZRTY2z#2 ses=ses_eed2c722cffeeyszQv38ZRTY2z admitted=1791317235760 送模型=1791317235831 差=71ms step=1 首工具=null end=1791317238831(stop)
  - ses_eed2c722cffeeyszQv38ZRTY2z#3 ses=ses_eed2c722cffeeyszQv38ZRTY2z admitted=1791317260243 送模型=1791317260603 差=360ms step=2 首工具=1791317280540 end=1791317295677(stop)
  - ses_eed2bbb1bffepSjH1HeylG9ynK#4 ses=ses_eed2bbb1bffepSjH1HeylG9ynK admitted=1791317280962 送模型=1791317281158 差=196ms step=2 首工具=1791317284272 end=1791317285273(stop)
  - ses_eed2c722cffeeyszQv38ZRTY2z#5 ses=ses_eed2c722cffeeyszQv38ZRTY2z admitted=1791317686807 送模型=1791317687122 差=315ms step=2 首工具=1791317704414 end=1791317717564(stop)
  - ses_eed2539d2ffeUlb9wiA117OZiD#6 ses=ses_eed2539d2ffeUlb9wiA117OZiD admitted=1791317704764 送模型=1791317705011 差=247ms step=2 首工具=1791317706743 end=1791317708162(stop)
  - ses_eed2c722cffeeyszQv38ZRTY2z#7 ses=ses_eed2c722cffeeyszQv38ZRTY2z admitted=1791317755359 送模型=1791317755606 差=247ms step=1 首工具=null end=1791317768470(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/765（截断 701），根 32 个，深度不可判（孤儿/环）0 个
  -  session_1791317203971_xrqhhkdso 核=ses_eed2c722cffeeyszQv38ZRTY2z origin=user status=idle name=未命名
  - # session_1791317690698_xd77bihl7 核=ses_eed2539d2ffeUlb9wiA117OZiD origin=delegation status=succeeded name=统计py文件数
  - # session_1791317263834_u6nu7bk8e 核=ses_eed2bbb1bffepSjH1HeylG9ynK origin=delegation status=succeeded name=统计py文件数
  -  session_1791317194893_kfip6l5ux 核= origin=user status=idle name=未命名
  -  session_1791317185816_owu2t5fms 核= origin=user status=idle name=未命名
  -  session_1791317180762_8mqoazajs 核= origin=user status=idle name=未命名
  -  session_1791317093558_y5qfo20t7 核= origin=user status=idle name=未命名
  -  session_1791317084483_5880ju4ku 核= origin=user status=idle name=未命名
  -  session_1791317075422_lq999wwn8 核= origin=user status=idle name=未命名
  -  session_1791317069500_d7gwn6m8c 核= origin=user status=idle name=未命名
  -  session_1791317064640_tpvtemtck 核=ses_eeef14776ffeihQr6P0L3bdyvs origin=user status=idle name=l7pong
  - # session_1791317064632_y2186ezf3 核=ses_eeeeef777ffebz5UNQJFOwRc8U origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 19 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eed2c722cffeeyszQv38ZRTY2z [kernel] idle→busy @1791317687122（session.status）
  - ses_eed2539d2ffeUlb9wiA117OZiD [lifecycle] null→spawned @1791317704484（subagent-start）
  - ses_eed2539d2ffeUlb9wiA117OZiD [kernel] null→busy @1791317705011（session.status）
  - ses_eed2539d2ffeUlb9wiA117OZiD [lifecycle] spawned→finished @1791317708390（subagent-finish）
  - ses_eed2539d2ffeUlb9wiA117OZiD [kernel] busy→idle @1791317708427（session.status）
  - ses_eed2c722cffeeyszQv38ZRTY2z [kernel] busy→idle @1791317717879（session.status）
  - ses_eed2c722cffeeyszQv38ZRTY2z [kernel] idle→busy @1791317755606（session.status）
  - ses_eed2c722cffeeyszQv38ZRTY2z [kernel] busy→idle @1791317768769（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=6 min=80 p50=80 p99=80 max=80 B
  - session.created: n=3 min=608 p50=608 p99=612 max=612 B
  - message.updated: n=53 min=365 p50=571 p99=649 max=649 B
  - session.next.text.started: n=13 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=25 min=612 p50=681 p99=764 max=764 B
  - session.status: n=41 min=141 p50=141 p99=141 max=141 B
  - session.error: n=2 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=16 min=133 p50=133 p99=133 max=133 B
事件总数 1252
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=2 p50=123ms p95=123ms max=123ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 527，首行 seq 89，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 274 / 聚合 846（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 516ms
核 KRL: FAILED，就绪耗时 516ms
桥 BRG: IDLE，就绪耗时 516ms
渲 RND: ACTIVE，就绪耗时 516ms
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
