eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T06:50:41.076Z
主进程 uptime: 00:04:43
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=9f55b22a509b260d8f8e449f8780747f

链与链线
--------
链线形态: continuous（PULSE AGE=512ms，T_path_ok=1500ms，判定时刻 2026-10-07T06:50:41.076Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T06:50:40.845Z（reportAge=231ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 512ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 45 次，最长 644ms，p50=166ms p99=644ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T06:48:39.378Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T06:50:40.844Z
链位 2 核 KRL: ACTIVE，末次应答 23ms，asOf 2026-10-07T06:50:40.844Z
链位 3 桥 BRG: ACTIVE，末次应答 101ms，asOf 2026-10-07T06:50:40.844Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T06:50:40.844Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T06:50:40.844Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T06:50:40.844Z
核 KRL: ACTIVE，末次应答 23ms，asOf 2026-10-07T06:50:40.844Z
桥 BRG: ACTIVE，末次应答 101ms，asOf 2026-10-07T06:50:40.844Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T06:50:40.844Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T06:50:40.844Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 3ms，asOf 2026-10-07T06:48:29.302Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T06:48:28.297Z
U1: IDLE，末次活动 2026-10-07T06:47:10.841Z
U2: IDLE，末次活动 2026-10-07T06:48:29.200Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T06:50:40.845Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=147325s
委派子会话: 共 7 条，采样口径=recent_main_fallback
  - 核=ses_eeae1acbaffeu5tQRXFcBD0ukB 行=session_1791355713480_uamwury3x 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_eeae1b6b1ffe1cHBPgYZg87fZB 行=session_1791355713512_woz209xcl f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_eeae1b7b9ffeOSfuHOo1hYgXaC 行=session_1791355713527_2c7i1ahic f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_eee3a73fcffeQO3gM5jzyo3m4A 行=session_1791355584365_tcbtyvs54 f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eee3a7df5ffebP5UsTOOMWLRqy 行=session_1791355584379_xl8aeij9b f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eee3a8e84ffeOZfbWFYh8hNthO 行=session_1791355584406_fybz41o1b f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eee39ea96ffeWUGxWK8xfNitFY 行=session_1791355584341_hffaecncg E9R3B-red-explore-write-probe (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 3 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eeae30269ffexv36xweMhTI4fj#1 ses=ses_eeae30269ffexv36xweMhTI4fj admitted=1791355586134 送模型=1791355586765 差=631ms step=1 首工具=null end=进行中
  - ses_eeae61d22ffe2jEyo0qs6wE2XD#2 ses=ses_eeae61d22ffe2jEyo0qs6wE2XD admitted=1791355644468 送模型=1791355644020 差=-448ms step=null 首工具=null end=进行中
  - ses_eeae7b4bfffeI35lfrIgLm2b0k#3 ses=ses_eeae7b4bfffeI35lfrIgLm2b0k admitted=1791355647595 送模型=1791355647124 差=-471ms step=1 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/764（截断 700），根 35 个，深度不可判（孤儿/环）0 个
  -  session_1791355749997_8nuu5varq 核= origin=user status=idle name=未命名
  -  session_1791355740810_1jawoavgy 核= origin=user status=idle name=未命名
  -  session_1791355730850_47kvknfbl 核= origin=user status=idle name=未命名
  -  session_1791355724358_dzsbp9pit 核= origin=user status=idle name=未命名
  - ## session_1791355713480_uamwury3x 核=ses_eeae1acbaffeu5tQRXFcBD0ukB origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791355713527_2c7i1ahic 核=ses_eeae1b7b9ffeOSfuHOo1hYgXaC origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791355713512_woz209xcl 核=ses_eeae1b6b1ffe1cHBPgYZg87fZB origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  -  session_1791355713500_oaxg5d7wa 核=ses_eeae1e060ffec0ghaa8A8ZF0Ma origin=user status=idle name=F20B63-R3-1791355629 两步顺序任务
  - # session_1791355584427_jjj5ij5vu 核=ses_eeae30269ffexv36xweMhTI4fj origin=governance status=idle name=GN-004
  - # session_1791355584406_fybz41o1b 核=ses_eee3a8e84ffeOZfbWFYh8hNthO origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  -  session_1791355584390_en7nl0rmk 核=ses_eee3a9a6efferCjCFzx7Mw5pLi origin=user status=idle name=Testing exact reply PING_OK
  - # session_1791355584379_xl8aeij9b 核=ses_eee3a7df5ffebP5UsTOOMWLRqy origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 9 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eeae30269ffexv36xweMhTI4fj [kernel] busy→idle @1791355641247（session.status）
  - ses_eeae61bc7ffeaospBs0dTAaHOZ [lifecycle] null→finished @1791355642241（subagent-finish）
  - ses_eeae61bc7ffeaospBs0dTAaHOZ [kernel] null→idle @1791355642242（session.status）
  - ses_eeae60be9ffeYYj8pjwbaM1Wfz [kernel] null→idle @1791355643178（session.status）
  - ses_eeae61d22ffe2jEyo0qs6wE2XD [kernel] null→busy @1791355644020（session.status）
  - ses_eeae61d22ffe2jEyo0qs6wE2XD [lifecycle] null→finished @1791355645461（subagent-finish）
  - ses_eeae61d22ffe2jEyo0qs6wE2XD [kernel] busy→idle @1791355645534（session.status）
  - ses_eeae7b4bfffeI35lfrIgLm2b0k [kernel] null→busy @1791355647124（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=593 p50=593 p99=593 max=593 B
  - session.updated: n=5 min=683 p50=740 p99=758 max=758 B
  - message.updated: n=15 min=365 p50=648 p99=673 max=673 B
  - session.next.text.started: n=1 min=225 p50=225 p99=225 max=225 B
  - session.status: n=23 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=3 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=2 min=243 p50=243 p99=243 max=243 B
事件总数 1903
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 4
  - [orphan] parent_not_in_nodes: parentId=session_1791355583132_ta1w8qbrp 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791355583660_vzl4xpcge 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791355583660_vzl4xpcge 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791355583660_vzl4xpcge 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 43 条，seq 游标 66，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 23 / 聚合 1848（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 502ms
核 KRL: ACTIVE，就绪耗时 502ms
桥 BRG: IDLE，就绪耗时 502ms
渲 RND: ACTIVE，就绪耗时 502ms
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
