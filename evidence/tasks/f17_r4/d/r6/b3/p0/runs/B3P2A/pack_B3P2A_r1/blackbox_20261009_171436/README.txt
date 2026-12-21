eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-09T09:14:36.474Z
实例标识: B3P2A（mode=dev，offset=0）
主进程 uptime: 00:04:21
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b08b399b709f0f720b1906ae82abc770

链与链线
--------
链线形态: continuous（PULSE AGE=502ms，T_path_ok=1500ms，判定时刻 2026-10-09T09:14:36.474Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-09T09:14:35.666Z（reportAge=808ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 502ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 61 次，最长 373ms，p50=77ms p99=373ms（长任务时长分位口径）
hydration 时刻: 2026-10-09T09:11:55.639Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=1 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-09T09:14:36.249Z
链位 2 核 KRL: FAILED，末次应答 2ms，asOf 2026-10-09T09:14:36.249Z
链位 3 桥 BRG: ACTIVE，末次应答 147ms，asOf 2026-10-09T09:14:36.249Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-09T09:14:36.249Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-09T09:14:36.249Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-09T09:14:36.249Z
核 KRL: FAILED，末次应答 2ms，asOf 2026-10-09T09:14:36.249Z
桥 BRG: ACTIVE，末次应答 147ms，asOf 2026-10-09T09:14:36.249Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-09T09:14:36.249Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-09T09:14:36.249Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 1ms，asOf 2026-10-09T09:11:49.666Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-09T09:11:49.179Z
U1: IDLE，末次活动 2026-10-09T09:10:08.718Z
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-09T09:14:35.666Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 8 条，采样口径=recent_main_fallback
  - 核=ses_ee4403a93ffeZIE7a2Hm0UpbR3 行=session_1791537113298_357z3jlov 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee4401be1ffec4HdcXP5sHlzde 行=session_1791537113274_incgu3ki6 GN-004/governance/idle
  - 核=ses_ee44044e8ffeBVf762BdSc18nS 行=session_1791537113283_t751omf93 f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee440465dffeeMMEl126TFNPwE 行=session_1791537113290_odarvegkq f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee439dc52ffeZTgHr35lAawp7a 行=session_1791537113258_le11ly7js 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee439f57effenLQYiJb6xSxLDj 行=session_1791537113233_s1w6lvy5p f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee439e69affeI3x370wWDi9pMw 行=session_1791537113240_29ve4aqsy GN-004/governance/idle
  - 核=ses_ee439f723ffehsIio8HE8cESkw 行=session_1791537113248_ehdw3mbih f20b63-nest-a (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 1 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee00ec3e9ffeuB69lT34AEfd94#1 ses=ses_ee00ec3e9ffeuB69lT34AEfd94 admitted=1791537270791 送模型=1791537270824 差=33ms step=null 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/764（截断 700），根 29 个，深度不可判（孤儿/环）0 个
  -  session_1791537253160_8vfn2a0mz 核=ses_ee00ec3e9ffeuB69lT34AEfd94 origin=user status=idle name=未命名
  -  session_1791537244091_uss3rpfji 核= origin=user status=idle name=未命名
  -  session_1791537235005_f0be9j7eq 核= origin=user status=idle name=未命名
  -  session_1791537229933_q81a85lzo 核= origin=user status=idle name=未命名
  -  session_1791537142070_yu2hfg2pc 核= origin=user status=idle name=未命名
  -  session_1791537132951_q3htx2ldu 核= origin=user status=idle name=未命名
  -  session_1791537123884_3vao2uqoq 核= origin=user status=idle name=未命名
  -  session_1791537118486_jgg9foqs9 核= origin=user status=idle name=未命名
  -  session_1791537113314_uxjtbpwqy 核=ses_ee448eb0affeHK6Ap1dg9vtYUf origin=user status=idle name=New session - 2026-10-08T13:32:25.718Z
  -  session_1791537113305_ueapa7mga 核=ses_ee4450521ffe6Xe2y5YGvYvmia origin=user status=idle name=New session - 2026-10-08T13:36:41.182Z
  - ## session_1791537113298_357z3jlov 核=ses_ee4403a93ffeZIE7a2Hm0UpbR3 origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791537113290_odarvegkq 核=ses_ee440465dffeeMMEl126TFNPwE origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 2 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee00ec3e9ffeuB69lT34AEfd94 [kernel] null→busy @1791537270824（session.status）
  - ses_ee00ec3e9ffeuB69lT34AEfd94 [kernel] busy→idle @1791537270825（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
  - catalog.updated: n=2 min=79 p50=79 p99=79 max=79 B
  - reference.updated: n=1 min=81 p50=81 p99=81 max=81 B
  - integration.updated: n=1 min=83 p50=83 p99=83 max=83 B
  - session.created: n=1 min=611 p50=611 p99=611 max=611 B
  - message.updated: n=1 min=365 p50=365 p99=365 max=365 B
  - session.next.text.started: n=1 min=225 p50=225 p99=225 max=225 B
事件总数 59
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 136 条，seq 游标 179，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 47 / 聚合 1（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 508ms
核 KRL: FAILED，就绪耗时 508ms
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
