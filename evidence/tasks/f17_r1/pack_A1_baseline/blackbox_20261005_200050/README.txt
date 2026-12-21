eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T12:00:50.577Z
主进程 uptime: 00:04:09
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=512ms，T_path_ok=1500ms，判定时刻 2026-10-05T12:00:50.577Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T12:00:49.926Z（reportAge=651ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 512ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 31 次，最长 293ms，p50=82ms p99=293ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T11:58:57.705Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:00:50.434Z
链位 2 核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-05T12:00:50.434Z
链位 3 桥 BRG: IDLE，末次应答 6ms，asOf 2026-10-05T12:00:50.434Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:00:50.434Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T12:00:50.434Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:00:50.434Z
核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-05T12:00:50.434Z
桥 BRG: IDLE，末次应答 6ms，asOf 2026-10-05T12:00:50.434Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:00:50.434Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T12:00:50.434Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 0ms，asOf 2026-10-05T11:58:50.922Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-05T11:58:50.434Z
U1: IDLE，末次活动 2026-10-05T11:56:34.454Z
U2: IDLE，末次活动 2026-10-05T11:56:59.444Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T12:00:49.926Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_ef5974859ffeebIGRJu9QIDERH 行=session_1791201424287_98tlgqexi GN-004/governance/idle
  - 核=ses_ef5465176ffeAyAwQe0BzqAUax 行=session_1791201424094_d8gar7c1x nested eureka subagent test (@eureka subagent)/delegation/idle
  - 核=ses_ef5316ea8ffe1dYMiOgXClPGcC 行=session_1791201424053_8derjv64s 三层嵌套链第3层任务 (@general subagent)/delegation/idle
  - 核=ses_ef5318095ffeMpphUG1txQW40x 行=session_1791201424045_w15xnnz9l 第2层 general 嵌套委派 (@general subagent)/delegation/idle

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/759（截断 695），根 9 个，深度不可判（孤儿/环）0 个
  -  session_1791201563348_r5xaroeyi 核= origin=user status=idle name=未命名
  -  session_1791201554268_za61ulvwc 核= origin=user status=idle name=未命名
  -  session_1791201545191_szln8kol4 核= origin=user status=idle name=未命名
  -  session_1791201424401_o4y1trl8n 核=ses_ef7db1be5ffeK9XAekeBC9D9XC origin=user status=idle name=F16支线启动与subagent调度策略
  -  session_1791201424393_08rmzlmj7 核=ses_ef79c282affexdal4a2X7Ji8NV origin=user status=idle name=进展树数据保鲜 Skill 说明
  -  session_1791201424383_vxz7iyik6 核=ses_ef5b39850ffeeWU7mUPVS1yU4c origin=user status=idle name=New session - 2026-10-05T04:22:21.871Z
  -  session_1791201424376_qqq27j9st 核=ses_ef5b277b3ffeo941jLrw3fbQzG origin=user status=idle name=New session - 2026-10-05T04:23:35.756Z
  - # session_1791201424369_yb9xspg3b 核=ses_ef5ac3a81ffeUAQcVuX5SyPiUa origin=delegation status=idle name=F17 Task1 E2 opencode对标 (@general subagent)
  - # session_1791201424362_fib2p4toz 核=ses_ef5a7395affeCS8LnGTXY8qA2g origin=delegation status=idle name=F21 E2 调研：monaco 默认面治理 (@general subagent)
  - # session_1791201424354_6j0jfh8wp 核=ses_ef5ac74f5ffe6FYiyKP6NpEkOP origin=delegation status=idle name=F17 Task0+6 基线与二次规划 (@general subagent)
  - # session_1791201424344_qc47imyle 核=ses_ef5a6b937ffeSRHCyByeBm1DuS origin=delegation status=idle name=F21 E3 调研：终端可读性 (@general subagent)
  - # session_1791201424336_1h6udc3gp 核=ses_ef5a7cef3ffeUWSterN6DMIojX origin=delegation status=idle name=F21 E1 调研：markdown/mermaid 渲染注入 (@general subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 0 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
事件总数 1
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 41
  - [orphan] parent_not_in_nodes: parentId=session_1791201423545_x7xusuldw 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791201423866_di24b8emr 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791201423545_x7xusuldw 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791201423866_di24b8emr 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791201423866_di24b8emr 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791201423899_dbbmar4bk 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791201423734_2xunxl19s 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791201423570_n5fnob7zz 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791201423734_2xunxl19s 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791201423866_di24b8emr 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 21 条，seq 游标 20，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 0 / 聚合 0（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 507ms
核 KRL: ACTIVE，就绪耗时 507ms
桥 BRG: IDLE，就绪耗时 507ms
渲 RND: ACTIVE，就绪耗时 507ms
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
