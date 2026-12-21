eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T12:03:45.940Z
主进程 uptime: 00:07:04
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=711ms，T_path_ok=1500ms，判定时刻 2026-10-05T12:03:45.940Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T12:03:45.665Z（reportAge=275ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 711ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 241 次，最长 442ms，p50=141ms p99=442ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T11:58:57.705Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=8 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:03:45.664Z
链位 2 核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-05T12:03:44.953Z
链位 3 桥 BRG: ACTIVE，末次应答 253ms，asOf 2026-10-05T12:03:45.664Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:03:45.664Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T12:03:44.953Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:03:45.664Z
核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-05T12:03:44.953Z
桥 BRG: ACTIVE，末次应答 253ms，asOf 2026-10-05T12:03:45.664Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:03:45.664Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T12:03:44.953Z，启用条件: watcher_host_enabled===true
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
M8: IDLE，末次活动 2026-10-05T12:03:45.665Z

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

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef40f4bb8ffeuSRRBbG2dHZ9iP#1 ses=ses_ef40f4bb8ffeuSRRBbG2dHZ9iP admitted=1791201688893 送模型=1791201688915 差=22ms step=1 首工具=null end=1791201690225(stop)
  - ses_ef40f4bb8ffeuSRRBbG2dHZ9iP#2 ses=ses_ef40f4bb8ffeuSRRBbG2dHZ9iP admitted=1791201703565 送模型=1791201703718 差=153ms step=1 首工具=null end=1791201707983(stop)
  - ses_ef40f4bb8ffeuSRRBbG2dHZ9iP#3 ses=ses_ef40f4bb8ffeuSRRBbG2dHZ9iP admitted=1791201722528 送模型=1791201722703 差=175ms step=1 首工具=null end=1791201727200(stop)
  - ses_ef40f4bb8ffeuSRRBbG2dHZ9iP#4 ses=ses_ef40f4bb8ffeuSRRBbG2dHZ9iP admitted=1791201741689 送模型=1791201741879 差=190ms step=1 首工具=null end=1791201746080(stop)
  - ses_ef40f4bb8ffeuSRRBbG2dHZ9iP#5 ses=ses_ef40f4bb8ffeuSRRBbG2dHZ9iP admitted=1791201760596 送模型=1791201760791 差=195ms step=1 首工具=null end=1791201764648(stop)
  - ses_ef40f4bb8ffeuSRRBbG2dHZ9iP#6 ses=ses_ef40f4bb8ffeuSRRBbG2dHZ9iP admitted=1791201779690 送模型=1791201779872 差=182ms step=1 首工具=null end=1791201783658(stop)
  - ses_ef40f4bb8ffeuSRRBbG2dHZ9iP#7 ses=ses_ef40f4bb8ffeuSRRBbG2dHZ9iP admitted=1791201797945 送模型=1791201798117 差=172ms step=1 首工具=null end=1791201801614(stop)
  - ses_ef40f4bb8ffeuSRRBbG2dHZ9iP#8 ses=ses_ef40f4bb8ffeuSRRBbG2dHZ9iP admitted=1791201815736 送模型=1791201815780 差=44ms step=1 首工具=null end=1791201819368(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/763（截断 699），根 13 个，深度不可判（孤儿/环）0 个
  -  session_1791201673866_70nkf4zt7 核=ses_ef40f4bb8ffeuSRRBbG2dHZ9iP origin=user status=idle name=未命名
  -  session_1791201664772_ctg62t8u8 核= origin=user status=idle name=未命名
  -  session_1791201655703_p310l7lfv 核= origin=user status=idle name=未命名
  -  session_1791201650660_exx42bm0c 核= origin=user status=idle name=未命名
  -  session_1791201563348_r5xaroeyi 核= origin=user status=idle name=未命名
  -  session_1791201554268_za61ulvwc 核= origin=user status=idle name=未命名
  -  session_1791201545191_szln8kol4 核= origin=user status=idle name=未命名
  -  session_1791201424401_o4y1trl8n 核=ses_ef7db1be5ffeK9XAekeBC9D9XC origin=user status=idle name=F16支线启动与subagent调度策略
  -  session_1791201424393_08rmzlmj7 核=ses_ef79c282affexdal4a2X7Ji8NV origin=user status=idle name=进展树数据保鲜 Skill 说明
  -  session_1791201424383_vxz7iyik6 核=ses_ef5b39850ffeeWU7mUPVS1yU4c origin=user status=idle name=New session - 2026-10-05T04:22:21.871Z
  -  session_1791201424376_qqq27j9st 核=ses_ef5b277b3ffeo941jLrw3fbQzG origin=user status=idle name=New session - 2026-10-05T04:23:35.756Z
  - # session_1791201424369_yb9xspg3b 核=ses_ef5ac3a81ffeUAQcVuX5SyPiUa origin=delegation status=idle name=F17 Task1 E2 opencode对标 (@general subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 16 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef40f4bb8ffeuSRRBbG2dHZ9iP [kernel] idle→busy @1791201760791（session.status）
  - ses_ef40f4bb8ffeuSRRBbG2dHZ9iP [kernel] busy→idle @1791201764919（session.status）
  - ses_ef40f4bb8ffeuSRRBbG2dHZ9iP [kernel] idle→busy @1791201779872（session.status）
  - ses_ef40f4bb8ffeuSRRBbG2dHZ9iP [kernel] busy→idle @1791201783975（session.status）
  - ses_ef40f4bb8ffeuSRRBbG2dHZ9iP [kernel] idle→busy @1791201798117（session.status）
  - ses_ef40f4bb8ffeuSRRBbG2dHZ9iP [kernel] busy→idle @1791201801897（session.status）
  - ses_ef40f4bb8ffeuSRRBbG2dHZ9iP [kernel] idle→busy @1791201815780（session.status）
  - ses_ef40f4bb8ffeuSRRBbG2dHZ9iP [kernel] busy→idle @1791201819555（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=596 p50=596 p99=596 max=596 B
  - message.updated: n=48 min=365 p50=571 p99=641 max=641 B
  - session.next.text.started: n=16 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=25 min=596 p50=665 p99=665 max=665 B
  - session.status: n=40 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=16 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=8 min=243 p50=243 p99=243 max=243 B
事件总数 560
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 37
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
本包事件 138 条，seq 游标 193，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 89 / 聚合 395（使 seq 洞可解释）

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
