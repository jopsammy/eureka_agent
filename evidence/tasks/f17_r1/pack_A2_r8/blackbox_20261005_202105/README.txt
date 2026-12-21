eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T12:21:05.737Z
主进程 uptime: 00:07:37
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=570ms，T_path_ok=1500ms，判定时刻 2026-10-05T12:21:05.737Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T12:21:05.128Z（reportAge=609ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 570ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 380 次，最长 439ms，p50=138ms p99=424ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T12:15:42.458Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=8 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:21:05.645Z
链位 2 核 KRL: ACTIVE，末次应答 7ms，asOf 2026-10-05T12:21:05.645Z
链位 3 桥 BRG: ACTIVE，末次应答 51ms，asOf 2026-10-05T12:21:05.645Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:21:05.645Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T12:21:05.645Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:21:05.645Z
核 KRL: ACTIVE，末次应答 7ms，asOf 2026-10-05T12:21:05.645Z
桥 BRG: ACTIVE，末次应答 51ms，asOf 2026-10-05T12:21:05.645Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:21:05.645Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T12:21:05.645Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-05T12:15:37.831Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-05T12:15:37.176Z
U1: IDLE，末次活动 2026-10-05T11:56:34.454Z
U2: IDLE，末次活动 2026-10-05T12:13:45.612Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T12:21:05.128Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_ef5974859ffeebIGRJu9QIDERH 行=session_1791202430800_naiegx169 GN-004/governance/idle
  - 核=ses_ef5465176ffeAyAwQe0BzqAUax 行=session_1791202430594_538wey9zb nested eureka subagent test (@eureka subagent)/delegation/idle
  - 核=ses_ef5316ea8ffe1dYMiOgXClPGcC 行=session_1791202430549_uchwx210k 三层嵌套链第3层任务 (@general subagent)/delegation/idle
  - 核=ses_ef5318095ffeMpphUG1txQW40x 行=session_1791202430540_m0rn33iqb 第2层 general 嵌套委派 (@general subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef3fff223ffeWQARGLZCMa4w4o#1 ses=ses_ef3fff223ffeWQARGLZCMa4w4o admitted=1791202695214 送模型=1791202695398 差=184ms step=1 首工具=null end=1791202701120(stop)
  - ses_ef3fff223ffeWQARGLZCMa4w4o#2 ses=ses_ef3fff223ffeWQARGLZCMa4w4o admitted=1791202716717 送模型=1791202716934 差=217ms step=1 首工具=null end=1791202722929(stop)
  - ses_ef3fff223ffeWQARGLZCMa4w4o#3 ses=ses_ef3fff223ffeWQARGLZCMa4w4o admitted=1791202738609 送模型=1791202738820 差=211ms step=1 首工具=null end=1791202744620(stop)
  - ses_ef3fff223ffeWQARGLZCMa4w4o#4 ses=ses_ef3fff223ffeWQARGLZCMa4w4o admitted=1791202760161 送模型=1791202760407 差=246ms step=1 首工具=null end=1791202766517(stop)
  - ses_ef3fff223ffeWQARGLZCMa4w4o#5 ses=ses_ef3fff223ffeWQARGLZCMa4w4o admitted=1791202782963 送模型=1791202783209 差=246ms step=1 首工具=null end=1791202789552(stop)
  - ses_ef3fff223ffeWQARGLZCMa4w4o#6 ses=ses_ef3fff223ffeWQARGLZCMa4w4o admitted=1791202805611 送模型=1791202805783 差=172ms step=1 首工具=null end=1791202812011(stop)
  - ses_ef3fff223ffeWQARGLZCMa4w4o#7 ses=ses_ef3fff223ffeWQARGLZCMa4w4o admitted=1791202828030 送模型=1791202828225 差=195ms step=1 首工具=null end=1791202833844(stop)
  - ses_ef3fff223ffeWQARGLZCMa4w4o#8 ses=ses_ef3fff223ffeWQARGLZCMa4w4o admitted=1791202849749 送模型=1791202849959 差=210ms step=1 首工具=null end=1791202856640(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/763（截断 699），根 10 个，深度不可判（孤儿/环）0 个
  -  session_1791202679339_3w5olz9qj 核=ses_ef3fff223ffeWQARGLZCMa4w4o origin=user status=idle name=未命名
  -  session_1791202670252_yndk005ut 核= origin=user status=idle name=未命名
  -  session_1791202661160_1k8uvt2r7 核= origin=user status=idle name=未命名
  -  session_1791202655788_qaid6s7gz 核= origin=user status=idle name=未命名
  -  session_1791202568420_1yqih2vlv 核= origin=user status=idle name=未命名
  -  session_1791202559334_2jbtkuuql 核= origin=user status=idle name=未命名
  -  session_1791202550252_na9wwiq1w 核= origin=user status=idle name=未命名
  -  session_1791202430898_fy8e8jciu 核=ses_ef5b277b3ffeo941jLrw3fbQzG origin=user status=idle name=New session - 2026-10-05T04:23:35.756Z
  - # session_1791202430889_ox3avhfp4 核=ses_ef5ac3a81ffeUAQcVuX5SyPiUa origin=delegation status=idle name=F17 Task1 E2 opencode对标 (@general subagent)
  - # session_1791202430880_cmiq6fzj6 核=ses_ef5a7395affeCS8LnGTXY8qA2g origin=delegation status=idle name=F21 E2 调研：monaco 默认面治理 (@general subagent)
  - # session_1791202430872_on6ypamwy 核=ses_ef5ac74f5ffe6FYiyKP6NpEkOP origin=delegation status=idle name=F17 Task0+6 基线与二次规划 (@general subagent)
  - # session_1791202430864_d6lkanj9w 核=ses_ef5a6b937ffeSRHCyByeBm1DuS origin=delegation status=idle name=F21 E3 调研：终端可读性 (@general subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 16 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef3fff223ffeWQARGLZCMa4w4o [kernel] idle→busy @1791202783209（session.status）
  - ses_ef3fff223ffeWQARGLZCMa4w4o [kernel] busy→idle @1791202789803（session.status）
  - ses_ef3fff223ffeWQARGLZCMa4w4o [kernel] idle→busy @1791202805783（session.status）
  - ses_ef3fff223ffeWQARGLZCMa4w4o [kernel] busy→idle @1791202812160（session.status）
  - ses_ef3fff223ffeWQARGLZCMa4w4o [kernel] idle→busy @1791202828225（session.status）
  - ses_ef3fff223ffeWQARGLZCMa4w4o [kernel] busy→idle @1791202834146（session.status）
  - ses_ef3fff223ffeWQARGLZCMa4w4o [kernel] idle→busy @1791202849959（session.status）
  - ses_ef3fff223ffeWQARGLZCMa4w4o [kernel] busy→idle @1791202856905（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=598 p50=598 p99=598 max=598 B
  - message.updated: n=48 min=365 p50=571 p99=641 max=641 B
  - session.next.text.started: n=16 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=25 min=598 p50=679 p99=679 max=679 B
  - session.status: n=40 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=16 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=8 min=243 p50=243 p99=243 max=243 B
事件总数 842
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 40
  - [orphan] parent_not_in_nodes: parentId=session_1791202430025_4ailgw8fk 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791202430340_wliggkk09 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791202430025_4ailgw8fk 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791202430340_wliggkk09 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791202430340_wliggkk09 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791202430379_otlr5skl8 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791202430207_tx2247cuf 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791202430043_qsusrsicn 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791202430207_tx2247cuf 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791202430340_wliggkk09 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 119 条，seq 游标 175，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 89 / 聚合 675（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 515ms
核 KRL: ACTIVE，就绪耗时 515ms
桥 BRG: IDLE，就绪耗时 515ms
渲 RND: ACTIVE，就绪耗时 515ms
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
