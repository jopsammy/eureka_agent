eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T19:47:35.399Z
主进程 uptime: 00:04:38
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=9f55b22a509b260d8f8e449f8780747f

链与链线
--------
链线形态: continuous（PULSE AGE=551ms，T_path_ok=1500ms，判定时刻 2026-10-06T19:47:35.399Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T19:47:35.287Z（reportAge=112ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 551ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 38 次，最长 678ms，p50=155ms p99=678ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T19:45:21.721Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=3 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T19:47:35.286Z
链位 2 核 KRL: ACTIVE，末次应答 2ms，asOf 2026-10-06T19:47:35.286Z
链位 3 桥 BRG: FAILED，末次应答 78ms，asOf 2026-10-06T19:47:35.286Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T19:47:35.286Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T19:47:35.286Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T19:47:35.286Z
核 KRL: ACTIVE，末次应答 2ms，asOf 2026-10-06T19:47:35.286Z
桥 BRG: FAILED，末次应答 78ms，asOf 2026-10-06T19:47:35.286Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T19:47:35.286Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T19:47:35.286Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 1ms，asOf 2026-10-06T19:45:16.876Z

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
M8: IDLE，末次活动 2026-10-06T19:47:35.287Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 10 条，采样口径=recent_main_fallback
  - 核=ses_eef02a44dffehEjQOsZzSFGUha 行=session_1791315918801_b106x7tke f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef16cffepWf8SNC2syBzPg 行=session_1791315918751_f99yj0lau f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef8c1ffeCDF3i84fR2DfDK 行=session_1791315918759_lg6fm4mn9 f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef777ffebz5UNQJFOwRc8U 行=session_1791315918767_megqth4hy f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee64baeffem2mR3aRy4ymzNd 行=session_1791315918700_dfy2x7fe4 f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee65397ffe6dH5357au0VhTu 行=session_1791315918709_nbbu33tsc f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeee6452dffeuczdxqxF7vAORz 行=session_1791315918718_ln2a63t06 f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeede193effe1p81Qb2tkoCUgL 行=session_1791315918667_4hzgigijv f20w6-fg-c (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 3 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eed3ed7a5ffem5gtdD397m2B0k#1 ses=ses_eed3ed7a5ffem5gtdD397m2B0k admitted=1791316015275 送模型=1791316015289 差=14ms step=null 首工具=null end=进行中
  - ses_eed3ed7a5ffem5gtdD397m2B0k#2 ses=ses_eed3ed7a5ffem5gtdD397m2B0k admitted=1791316029637 送模型=1791316029685 差=48ms step=1 首工具=null end=1791316032493(stop)
  - ses_eed3ed7a5ffem5gtdD397m2B0k#3 ses=ses_eed3ed7a5ffem5gtdD397m2B0k admitted=1791316050282 送模型=1791316050434 差=152ms step=null 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/756（截断 692），根 29 个，深度不可判（孤儿/环）0 个
  -  session_1791315929415_ktz0ck2z5 核=ses_eed3ed7a5ffem5gtdD397m2B0k origin=user status=idle name=未命名
  - # session_1791315918801_b106x7tke 核=ses_eef02a44dffehEjQOsZzSFGUha origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791315918791_86hv7ce53 核=ses_eef02ca6bffe1W63I6Bk7fZ3L2 origin=user status=idle name=三步顺序输出 1-29000 整数并回报
  -  session_1791315918783_y6bd1ssd9 核=ses_eeefd8e48ffeaKHy6ALd17D9LE origin=user status=idle name=Title request with no content
  -  session_1791315918775_dv4frhv4m 核=ses_eeef14776ffeihQr6P0L3bdyvs origin=user status=idle name=l7pong
  - # session_1791315918767_megqth4hy 核=ses_eeeeef777ffebz5UNQJFOwRc8U origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791315918759_lg6fm4mn9 核=ses_eeeeef8c1ffeCDF3i84fR2DfDK origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791315918751_f99yj0lau 核=ses_eeeeef16cffepWf8SNC2syBzPg origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791315918743_byqm1pagp 核=ses_eeeef1058ffelKCLYkkQnQgMqb origin=user status=idle name=三步子代理输出 1-29000 整数
  -  session_1791315918736_5bk3nnj3w 核=ses_eeeeaa5d2ffereEWlmRsE8Jn5b origin=user status=idle name=分布式一致性模型与共识算法讨论
  -  session_1791315918726_zu2yygicg 核=ses_eeee7568effebcAHsS2blIR2Ud origin=user status=idle name=写入 health_check 状态锚点
  - # session_1791315918718_ln2a63t06 核=ses_eeee6452dffeuczdxqxF7vAORz origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 6 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eed3ed7a5ffem5gtdD397m2B0k [kernel] null→busy @1791316015289（session.status）
  - ses_eed3ed7a5ffem5gtdD397m2B0k [kernel] busy→idle @1791316015293（session.status）
  - ses_eed3ed7a5ffem5gtdD397m2B0k [kernel] idle→busy @1791316029685（session.status）
  - ses_eed3ed7a5ffem5gtdD397m2B0k [kernel] busy→idle @1791316032504（session.status）
  - ses_eed3ed7a5ffem5gtdD397m2B0k [kernel] idle→busy @1791316050434（session.status）
  - ses_eed3ed7a5ffem5gtdD397m2B0k [kernel] busy→idle @1791316050673（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=3 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=614 p50=614 p99=614 max=614 B
  - message.updated: n=8 min=365 p50=391 p99=642 max=642 B
  - session.next.text.started: n=4 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=5 min=614 p50=671 p99=680 max=680 B
  - session.status: n=11 min=141 p50=141 p99=141 max=141 B
  - session.error: n=4 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=2 min=133 p50=133 p99=133 max=133 B
事件总数 294
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 1
  - [orphan] parent_not_in_nodes: parentId=session_1791315918228_h0tv3ef6v 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 139 条，seq 游标 191，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 60 / 聚合 205（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 501ms
核 KRL: FAILED，就绪耗时 501ms
桥 BRG: FAILED，就绪耗时 501ms
渲 RND: ACTIVE，就绪耗时 501ms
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
