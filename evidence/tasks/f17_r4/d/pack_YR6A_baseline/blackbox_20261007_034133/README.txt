eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T19:41:33.232Z
主进程 uptime: 00:03:42
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=9f55b22a509b260d8f8e449f8780747f

链与链线
--------
链线形态: continuous（PULSE AGE=512ms，T_path_ok=1500ms，判定时刻 2026-10-06T19:41:33.232Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T19:41:32.603Z（reportAge=629ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 512ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 13 次，最长 451ms，p50=102ms p99=451ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T19:40:10.775Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T19:41:33.110Z
链位 2 核 KRL: ACTIVE，末次应答 3ms，asOf 2026-10-06T19:41:33.110Z
链位 3 桥 BRG: FAILED，末次应答 1ms，asOf 2026-10-06T19:41:33.110Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T19:41:33.110Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T19:41:33.110Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T19:41:33.110Z
核 KRL: ACTIVE，末次应答 3ms，asOf 2026-10-06T19:41:33.110Z
桥 BRG: FAILED，末次应答 1ms，asOf 2026-10-06T19:41:33.110Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T19:41:33.110Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T19:41:33.110Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 1ms，asOf 2026-10-06T19:40:05.598Z

模块活跃矩阵
------------
U0: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U1: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U2: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U3: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U6: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T19:41:32.603Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 10 条，采样口径=recent_main_fallback
  - 核=ses_eef02a44dffehEjQOsZzSFGUha 行=session_1791315607933_spx393jfk f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef16cffepWf8SNC2syBzPg 行=session_1791315607861_cd9awjjpl f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef8c1ffeCDF3i84fR2DfDK 行=session_1791315607874_j6vp2ij0z f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef777ffebz5UNQJFOwRc8U 行=session_1791315607886_csq78kszd f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee64baeffem2mR3aRy4ymzNd 行=session_1791315607783_b56p7smkg f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee65397ffe6dH5357au0VhTu 行=session_1791315607796_nx6ka2cny f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeee6452dffeuczdxqxF7vAORz 行=session_1791315607810_75enj07wx f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeede193effe1p81Qb2tkoCUgL 行=session_1791315607734_xyarh8274 f20w6-fg-c (@eureka subagent)/delegation/idle

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/755（截断 691），根 29 个，深度不可判（孤儿/环）0 个
  - # session_1791315607933_spx393jfk 核=ses_eef02a44dffehEjQOsZzSFGUha origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791315607922_je4lls6st 核=ses_eef02ca6bffe1W63I6Bk7fZ3L2 origin=user status=idle name=三步顺序输出 1-29000 整数并回报
  -  session_1791315607909_uz0sxxcf6 核=ses_eeefd8e48ffeaKHy6ALd17D9LE origin=user status=idle name=Title request with no content
  -  session_1791315607897_vn9bp4d9j 核=ses_eeef14776ffeihQr6P0L3bdyvs origin=user status=idle name=l7pong
  - # session_1791315607886_csq78kszd 核=ses_eeeeef777ffebz5UNQJFOwRc8U origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791315607874_j6vp2ij0z 核=ses_eeeeef8c1ffeCDF3i84fR2DfDK origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791315607861_cd9awjjpl 核=ses_eeeeef16cffepWf8SNC2syBzPg origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791315607849_sju8jzj78 核=ses_eeeef1058ffelKCLYkkQnQgMqb origin=user status=idle name=三步子代理输出 1-29000 整数
  -  session_1791315607837_4rq9y7s7t 核=ses_eeeeaa5d2ffereEWlmRsE8Jn5b origin=user status=idle name=分布式一致性模型与共识算法讨论
  -  session_1791315607825_numnb2fli 核=ses_eeee7568effebcAHsS2blIR2Ud origin=user status=idle name=写入 health_check 状态锚点
  - # session_1791315607810_75enj07wx 核=ses_eeee6452dffeuczdxqxF7vAORz origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  - # session_1791315607796_nx6ka2cny 核=ses_eeee65397ffe6dH5357au0VhTu origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 0 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
  - catalog.updated: n=2 min=79 p50=79 p99=79 max=79 B
  - reference.updated: n=1 min=81 p50=81 p99=81 max=81 B
  - integration.updated: n=1 min=83 p50=83 p99=83 max=83 B
事件总数 50
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 106 条，seq 游标 148，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 45 / 聚合 0（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 508ms
核 KRL: FAILED，就绪耗时 508ms
桥 BRG: FAILED，就绪耗时 508ms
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
