eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T19:50:49.177Z
主进程 uptime: 00:07:51
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=9f55b22a509b260d8f8e449f8780747f

链与链线
--------
链线形态: continuous（PULSE AGE=515ms，T_path_ok=1500ms，判定时刻 2026-10-06T19:50:49.177Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T19:50:48.183Z（reportAge=994ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 515ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 390 次，最长 499ms，p50=164ms p99=332ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T19:45:21.721Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T19:50:48.691Z
链位 2 核 KRL: ACTIVE，末次应答 26ms，asOf 2026-10-06T19:50:48.691Z
链位 3 桥 BRG: FAILED，末次应答 1ms，asOf 2026-10-06T19:50:48.691Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T19:50:48.691Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T19:50:48.691Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T19:50:48.691Z
核 KRL: ACTIVE，末次应答 26ms，asOf 2026-10-06T19:50:48.691Z
桥 BRG: FAILED，末次应答 1ms，asOf 2026-10-06T19:50:48.691Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T19:50:48.691Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T19:50:48.691Z，启用条件: watcher_host_enabled===true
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
M8: IDLE，末次活动 2026-10-06T19:50:48.183Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 9 条，采样口径=recent_main_fallback
  - 核=ses_eed3df3eaffeIrWslQ2jcfZzds 行=session_1791316069699_0y6r8swo1 计数 modules 顶层 py 文件/delegation/succeeded
  - 核=ses_eed3c9cfcffe7cBtYTr8zFRDz5 行=session_1791316157329_lh8a4d3nw 计数 modules 顶层 py 文件/delegation/succeeded
  - 核=ses_eef02a44dffehEjQOsZzSFGUha 行=session_1791315918801_b106x7tke f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef16cffepWf8SNC2syBzPg 行=session_1791315918751_f99yj0lau f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef8c1ffeCDF3i84fR2DfDK 行=session_1791315918759_lg6fm4mn9 f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef777ffebz5UNQJFOwRc8U 行=session_1791315918767_megqth4hy f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee64baeffem2mR3aRy4ymzNd 行=session_1791315918700_dfy2x7fe4 f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee65397ffe6dH5357au0VhTu 行=session_1791315918709_nbbu33tsc f20w6-bg-a (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eed3ed7a5ffem5gtdD397m2B0k#1 ses=ses_eed3ed7a5ffem5gtdD397m2B0k admitted=1791316015275 送模型=1791316015289 差=14ms step=null 首工具=null end=进行中
  - ses_eed3ed7a5ffem5gtdD397m2B0k#2 ses=ses_eed3ed7a5ffem5gtdD397m2B0k admitted=1791316029637 送模型=1791316029685 差=48ms step=1 首工具=null end=1791316032493(stop)
  - ses_eed3ed7a5ffem5gtdD397m2B0k#3 ses=ses_eed3ed7a5ffem5gtdD397m2B0k admitted=1791316050282 送模型=1791316050434 差=152ms step=null 首工具=null end=进行中
  - ses_eed3ed7a5ffem5gtdD397m2B0k#4 ses=ses_eed3ed7a5ffem5gtdD397m2B0k admitted=1791316065767 送模型=1791316066093 差=326ms step=2 首工具=1791316093791 end=1791316130663(stop)
  - ses_eed3df3eaffeIrWslQ2jcfZzds#5 ses=ses_eed3df3eaffeIrWslQ2jcfZzds admitted=1791316094087 送模型=1791316094319 差=232ms step=3 首工具=1791316103135 end=1791316121795(stop)
  - ses_eed3ed7a5ffem5gtdD397m2B0k#6 ses=ses_eed3ed7a5ffem5gtdD397m2B0k admitted=1791316154482 送模型=1791316154799 差=317ms step=2 首工具=1791316168639 end=1791316200432(stop)
  - ses_eed3c9cfcffe7cBtYTr8zFRDz5#7 ses=ses_eed3c9cfcffe7cBtYTr8zFRDz5 admitted=1791316168959 送模型=1791316169097 差=138ms step=3 首工具=1791316171567 end=1791316196193(stop)
  - ses_eed3ed7a5ffem5gtdD397m2B0k#8 ses=ses_eed3ed7a5ffem5gtdD397m2B0k admitted=1791316216060 送模型=1791316216476 差=416ms step=1 首工具=null end=1791316232008(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/758（截断 694），根 28 个，深度不可判（孤儿/环）0 个
  -  session_1791315929415_ktz0ck2z5 核=ses_eed3ed7a5ffem5gtdD397m2B0k origin=user status=idle name=未命名
  - # session_1791316157329_lh8a4d3nw 核=ses_eed3c9cfcffe7cBtYTr8zFRDz5 origin=delegation status=succeeded name=计数 modules 顶层 py 文件
  - # session_1791316069699_0y6r8swo1 核=ses_eed3df3eaffeIrWslQ2jcfZzds origin=delegation status=succeeded name=计数 modules 顶层 py 文件
  - # session_1791315918801_b106x7tke 核=ses_eef02a44dffehEjQOsZzSFGUha origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791315918791_86hv7ce53 核=ses_eef02ca6bffe1W63I6Bk7fZ3L2 origin=user status=idle name=三步顺序输出 1-29000 整数并回报
  -  session_1791315918783_y6bd1ssd9 核=ses_eeefd8e48ffeaKHy6ALd17D9LE origin=user status=idle name=Title request with no content
  -  session_1791315918775_dv4frhv4m 核=ses_eeef14776ffeihQr6P0L3bdyvs origin=user status=idle name=l7pong
  - # session_1791315918767_megqth4hy 核=ses_eeeeef777ffebz5UNQJFOwRc8U origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791315918759_lg6fm4mn9 核=ses_eeeeef8c1ffeCDF3i84fR2DfDK origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791315918751_f99yj0lau 核=ses_eeeeef16cffepWf8SNC2syBzPg origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791315918743_byqm1pagp 核=ses_eeeef1058ffelKCLYkkQnQgMqb origin=user status=idle name=三步子代理输出 1-29000 整数
  -  session_1791315918736_5bk3nnj3w 核=ses_eeeeaa5d2ffereEWlmRsE8Jn5b origin=user status=idle name=分布式一致性模型与共识算法讨论
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 22 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eed3c9cfcffe7cBtYTr8zFRDz5 [lifecycle] null→spawned @1791316168731（subagent-start）
  - ses_eed3c9cfcffe7cBtYTr8zFRDz5 [kernel] null→busy @1791316169097（session.status）
  - ses_eed3c9cfcffe7cBtYTr8zFRDz5 [lifecycle] spawned→finished @1791316196518（subagent-finish）
  - ses_eed3c9cfcffe7cBtYTr8zFRDz5 [kernel] busy→idle @1791316196530（session.status）
  - ses_eed3ed7a5ffem5gtdD397m2B0k [kernel] busy→idle @1791316200718（session.status）
  - ses_eed3c9cfcffe7cBtYTr8zFRDz5 [coordinator] running→succeeded @1791316205662（coordinator.diff）
  - ses_eed3ed7a5ffem5gtdD397m2B0k [kernel] idle→busy @1791316216476（session.status）
  - ses_eed3ed7a5ffem5gtdD397m2B0k [kernel] busy→idle @1791316232273（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=6 min=80 p50=80 p99=80 max=80 B
  - session.created: n=3 min=614 p50=622 p99=624 max=624 B
  - message.updated: n=62 min=365 p50=571 p99=651 max=651 B
  - session.next.text.started: n=14 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=28 min=614 p50=684 p99=783 max=783 B
  - session.status: n=48 min=141 p50=141 p99=141 max=141 B
  - session.error: n=4 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=18 min=133 p50=133 p99=133 max=133 B
事件总数 2070
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=2 p50=92ms p95=92ms max=92ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1791315918244_lxrqcf78e 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791315918244_lxrqcf78e 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791315918244_lxrqcf78e 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 542，首行 seq 95，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 288 / 聚合 1627（使 seq 洞可解释）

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
