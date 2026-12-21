eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T16:33:17.965Z
实例标识: B3P1ABf（mode=dev，offset=0）
主进程 uptime: 00:05:38
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=4c09c2cf44a68b22bb6f248cacab24c8

链与链线
--------
链线形态: continuous（PULSE AGE=509ms，T_path_ok=1500ms，判定时刻 2026-10-08T16:33:17.965Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T16:33:17.125Z（reportAge=840ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 509ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 31 次，最长 887ms，p50=95ms p99=887ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T16:29:35.950Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=1 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T16:33:17.639Z
链位 2 核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-08T16:33:17.639Z
链位 3 桥 BRG: ACTIVE，末次应答 47ms，asOf 2026-10-08T16:33:17.639Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T16:33:17.639Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T16:33:17.639Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T16:33:17.639Z
核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-08T16:33:17.639Z
桥 BRG: ACTIVE，末次应答 47ms，asOf 2026-10-08T16:33:17.639Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T16:33:17.639Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T16:33:17.639Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-08T16:29:27.995Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T16:29:26.971Z
U1: IDLE，末次活动 2026-10-08T16:27:31.240Z
U2: IDLE，末次活动 2026-10-08T16:29:27.933Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T16:33:17.125Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 8 条，采样口径=recent_main_fallback
  - 核=ses_ee46dc7bdffeQwYZWynJ721mZD 行=session_1791476972535_6427rvknl 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee46dc592ffe9To4vI167rYbW4 行=session_1791476972526_6wnnvnfbm GN-004/governance/idle
  - 核=ses_ee46dcf4bffevpQIOso0UUS6wV 行=session_1791476972561_m0tekb7np f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee46dd0cbffezptnptDzRttSHM 行=session_1791476972681_gy09e8x88 f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee46c9511ffeE4CjF8LMitLRAz 行=session_1791476972508_5elnwriwz 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee46c848fffarkthDMDrBjnFoB 行=session_1791476972488_tntsopivr GN-004/governance/idle
  - 核=ses_ee46c9bc2ffe8KDxKMt8s3QzOV 行=session_1791476972496_qzyoodl1a f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee46c9755ffeZotsYj6YeWRSK4 行=session_1791476972516_jp65mb89a f20b63-sleep-b (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee3a86ce0ffeS3rjCSrQxlyQYa#1 ses=ses_ee3a86ce0ffeS3rjCSrQxlyQYa admitted=null 送模型=1791476883352 差=— step=1 首工具=1791476887065 end=1791476888120(tool-calls)
  - ses_ee3a80e2affejLLHP2WCjVWUzR#2 ses=ses_ee3a80e2affejLLHP2WCjVWUzR admitted=1791476888120 送模型=1791476888190 差=70ms step=2 首工具=1791476916229 end=1791477060743(stop)
  - ses_ee3a86ce0ffeS3rjCSrQxlyQYa#3 ses=ses_ee3a86ce0ffeS3rjCSrQxlyQYa admitted=1791476888378 送模型=1791476888609 差=231ms step=2 首工具=1791476892683 end=1791476928413(stop)
  - ses_ee3a80752ffeye60vSmDZJ5s52#4 ses=ses_ee3a80752ffeye60vSmDZJ5s52 admitted=1791476897662 送模型=1791476898520 差=858ms step=1 首工具=null end=1791477154991(stop)
  - ses_ee3a80041ffezVzpEogWfebAVZ#5 ses=ses_ee3a80041ffezVzpEogWfebAVZ admitted=1791476930707 送模型=1791476931384 差=677ms step=1 首工具=null end=1791477027461(stop)
  - ses_ee3a86ce0ffeS3rjCSrQxlyQYa#6 ses=ses_ee3a86ce0ffeS3rjCSrQxlyQYa admitted=1791477060775 送模型=1791477060782 差=7ms step=1 首工具=null end=1791477111419(stop)
  - ses_ee3a86ce0ffeS3rjCSrQxlyQYa#7 ses=ses_ee3a86ce0ffeS3rjCSrQxlyQYa admitted=1791477155148 送模型=1791477155209 差=61ms step=1 首工具=null end=1791477191590(stop)
  - ses_ee3a7b1a3ffecZznviP2V752rE#8 ses=ses_ee3a7b1a3ffecZznviP2V752rE admitted=1791477192039 送模型=1791477192153 差=114ms step=1 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/758（截断 694），根 24 个，深度不可判（孤儿/环）0 个
  -  session_1791476986781_teuwf3kcb 核=ses_ee3a54844ffe2p460geHru9d24 origin=user status=idle name=未命名
  -  session_1791476980692_vgjcmj3we 核= origin=user status=idle name=未命名
  - ## session_1791476972535_6427rvknl 核=ses_ee46dc7bdffeQwYZWynJ721mZD origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791476972681_gy09e8x88 核=ses_ee46dd0cbffezptnptDzRttSHM origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791476972561_m0tekb7np 核=ses_ee46dcf4bffevpQIOso0UUS6wV origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - # session_1791476972526_6wnnvnfbm 核=ses_ee46dc592ffe9To4vI167rYbW4 origin=governance status=idle name=GN-004
  -  session_1791476972545_f4sztli7f 核=ses_ee46dec96ffe27xS6RxC8ZgCf0 origin=user status=idle name=F20B63 nested subagent sleep task test
  - # session_1791476972516_jp65mb89a 核=ses_ee46c9755ffeZotsYj6YeWRSK4 origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - ## session_1791476972508_5elnwriwz 核=ses_ee46c9511ffeE4CjF8LMitLRAz origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791476972496_qzyoodl1a 核=ses_ee46c9bc2ffe8KDxKMt8s3QzOV origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791476972488_tntsopivr 核=ses_ee46c848fffarkthDMDrBjnFoB origin=governance status=idle name=GN-004
  -  session_1791476972479_sem0y6too 核=ses_ee46cb56bffePM2iszfX309fgT origin=user status=idle name=Eureka 子代理嵌套 sleep 任务
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 19 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee3a80e2affejLLHP2WCjVWUzR [kernel] busy→idle @1791477060774（session.status）
  - ses_ee3a86ce0ffeS3rjCSrQxlyQYa [kernel] idle→busy @1791477060782（session.status）
  - ses_ee3a86ce0ffeS3rjCSrQxlyQYa [kernel] busy→idle @1791477111619（session.status）
  - ses_ee3a80752ffeye60vSmDZJ5s52 [lifecycle] spawned→finished @1791477155146（subagent-finish）
  - ses_ee3a80752ffeye60vSmDZJ5s52 [kernel] busy→idle @1791477155147（session.status）
  - ses_ee3a86ce0ffeS3rjCSrQxlyQYa [kernel] idle→busy @1791477155209（session.status）
  - ses_ee3a86ce0ffeS3rjCSrQxlyQYa [kernel] busy→idle @1791477191750（session.status）
  - ses_ee3a7b1a3ffecZznviP2V752rE [kernel] null→busy @1791477192153（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.status: n=37 min=141 p50=141 p99=141 max=141 B
  - integration.updated: n=1 min=83 p50=83 p99=83 max=83 B
  - catalog.updated: n=1 min=79 p50=79 p99=79 max=79 B
  - session.next.step.started: n=10 min=243 p50=243 p99=243 max=243 B
  - session.next.reasoning.started: n=10 min=235 p50=235 p99=235 max=235 B
  - session.next.reasoning.delta: n=512 min=242 p50=245 p99=253 max=255 B
  - session.next.reasoning.ended: n=9 min=312 p50=674 p99=13117 max=13117 B
事件总数 8321
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=3 p50=4808ms p95=14318ms max=14318ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 301，首行 seq 51，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 88 / 聚合 8120（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 508ms
核 KRL: ACTIVE，就绪耗时 508ms
桥 BRG: IDLE，就绪耗时 508ms
渲 RND: ACTIVE，就绪耗时 508ms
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
