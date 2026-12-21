eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T18:40:08.274Z
主进程 uptime: 00:11:43
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=2b4bf598c8862dfe5c1bbef3ed6779e3

链与链线
--------
链线形态: continuous（PULSE AGE=1ms，T_path_ok=1500ms，判定时刻 2026-10-06T18:40:08.274Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T18:40:07.756Z（reportAge=518ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 0 次，最长 nullms，p50=nullms p99=nullms（长任务时长分位口径）
hydration 时刻: 2026-10-06T18:31:04.523Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T18:40:08.262Z
链位 2 核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-06T18:40:08.262Z
链位 3 桥 BRG: FAILED，末次应答 0ms，asOf 2026-10-06T18:40:08.262Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T18:40:08.262Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T18:40:08.262Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T18:40:08.262Z
核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-06T18:40:08.262Z
桥 BRG: FAILED，末次应答 0ms，asOf 2026-10-06T18:40:08.262Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T18:40:08.262Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T18:40:08.262Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 3ms，asOf 2026-10-06T18:30:57.596Z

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
M8: IDLE，末次活动 2026-10-06T18:40:07.756Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 11 条，采样口径=recent_main_fallback
  - 核=ses_eef02a44dffehEjQOsZzSFGUha 行=session_1791311460727_uic01259v f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eef02aa88ffeRgcX4QtOElWr0k 行=session_1791311460737_d30toc1r9 f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef16cffepWf8SNC2syBzPg 行=session_1791311460679_pye2fhgua f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef8c1ffeCDF3i84fR2DfDK 行=session_1791311460686_vquhv9zm5 f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef777ffebz5UNQJFOwRc8U 行=session_1791311460693_is8sr9d14 f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee64baeffem2mR3aRy4ymzNd 行=session_1791311460627_6253a0ho5 f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee65397ffe6dH5357au0VhTu 行=session_1791311460638_zcvyto0hw f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeee6452dffeuczdxqxF7vAORz 行=session_1791311460645_ek9gt8kq2 f20w6-fg-c (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 6 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eed82e8eeffeM0NbPOkQCgUTID#1 ses=ses_eed82e8eeffeM0NbPOkQCgUTID admitted=1791311554152 送模型=1791311554162 差=10ms step=null 首工具=null end=进行中
  - ses_eed82e8eeffeM0NbPOkQCgUTID#2 ses=ses_eed82e8eeffeM0NbPOkQCgUTID admitted=1791311568377 送模型=1791311568424 差=47ms step=1 首工具=null end=1791311571472(stop)
  - ses_eed82e8eeffeM0NbPOkQCgUTID#3 ses=ses_eed82e8eeffeM0NbPOkQCgUTID admitted=1791311589583 送模型=1791311589848 差=265ms step=null 首工具=null end=进行中
  - ses_eed82e8eeffeM0NbPOkQCgUTID#4 ses=ses_eed82e8eeffeM0NbPOkQCgUTID admitted=1791311604801 送模型=1791311605236 差=435ms step=null 首工具=null end=进行中
  - ses_eed82e8eeffeM0NbPOkQCgUTID#5 ses=ses_eed82e8eeffeM0NbPOkQCgUTID admitted=1791311655911 送模型=1791311655920 差=9ms step=null 首工具=null end=进行中
  - ses_eed82e8eeffeM0NbPOkQCgUTID#6 ses=ses_eed82e8eeffeM0NbPOkQCgUTID admitted=1791311673278 送模型=1791311673313 差=35ms step=1 首工具=null end=1791311675741(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/756（截断 692），根 29 个，深度不可判（孤儿/环）0 个
  -  session_1791311468240_n0ctmdxip 核=ses_eed82e8eeffeM0NbPOkQCgUTID origin=user status=idle name=未命名
  - # session_1791311460737_d30toc1r9 核=ses_eef02aa88ffeRgcX4QtOElWr0k origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791311460727_uic01259v 核=ses_eef02a44dffehEjQOsZzSFGUha origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791311460719_gdrxfy8bc 核=ses_eef02ca6bffe1W63I6Bk7fZ3L2 origin=user status=idle name=三步顺序输出 1-29000 整数并回报
  -  session_1791311460709_en720irup 核=ses_eeefd8e48ffeaKHy6ALd17D9LE origin=user status=idle name=Title request with no content
  -  session_1791311460701_p1awuh0j0 核=ses_eeef14776ffeihQr6P0L3bdyvs origin=user status=idle name=l7pong
  - # session_1791311460693_is8sr9d14 核=ses_eeeeef777ffebz5UNQJFOwRc8U origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791311460686_vquhv9zm5 核=ses_eeeeef8c1ffeCDF3i84fR2DfDK origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791311460679_pye2fhgua 核=ses_eeeeef16cffepWf8SNC2syBzPg origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791311460669_68k2atwiv 核=ses_eeeef1058ffelKCLYkkQnQgMqb origin=user status=idle name=三步子代理输出 1-29000 整数
  -  session_1791311460660_u172sllbt 核=ses_eeeeaa5d2ffereEWlmRsE8Jn5b origin=user status=idle name=分布式一致性模型与共识算法讨论
  -  session_1791311460653_w6bahd9y4 核=ses_eeee7568effebcAHsS2blIR2Ud origin=user status=idle name=写入 health_check 状态锚点
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 10 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eed82e8eeffeM0NbPOkQCgUTID [kernel] idle→busy @1791311568424（session.status）
  - ses_eed82e8eeffeM0NbPOkQCgUTID [kernel] busy→idle @1791311571485（session.status）
  - ses_eed82e8eeffeM0NbPOkQCgUTID [kernel] idle→busy @1791311589848（session.status）
  - ses_eed82e8eeffeM0NbPOkQCgUTID [kernel] busy→idle @1791311590085（session.status）
  - ses_eed82e8eeffeM0NbPOkQCgUTID [kernel] idle→busy @1791311605236（session.status）
  - ses_eed82e8eeffeM0NbPOkQCgUTID [kernel] busy→idle @1791311655923（session.status）
  - ses_eed82e8eeffeM0NbPOkQCgUTID [kernel] idle→busy @1791311673313（session.status）
  - ses_eed82e8eeffeM0NbPOkQCgUTID [kernel] busy→idle @1791311675754（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=7 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=611 p50=611 p99=611 max=611 B
  - message.updated: n=18 min=365 p50=391 p99=642 max=642 B
  - session.next.text.started: n=8 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=11 min=611 p50=677 p99=679 max=679 B
  - session.status: n=20 min=141 p50=141 p99=141 max=141 B
  - session.error: n=6 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=5 min=133 p50=133 p99=133 max=133 B
事件总数 481
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 174 条，seq 游标 283，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 126 / 聚合 302（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 506ms
核 KRL: FAILED，就绪耗时 506ms
桥 BRG: FAILED，就绪耗时 506ms
渲 RND: ACTIVE，就绪耗时 506ms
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
