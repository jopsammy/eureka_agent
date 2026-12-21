eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T15:18:25.390Z
主进程 uptime: 00:06:54
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=1037ms，T_path_ok=1500ms，判定时刻 2026-10-05T15:18:25.390Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T15:18:25.166Z（reportAge=224ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1037ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 205 次，最长 941ms，p50=212ms p99=714ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T15:13:53.608Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=3 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T15:18:25.165Z
链位 2 核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-05T15:18:25.165Z
链位 3 桥 BRG: IDLE，末次应答 159ms，asOf 2026-10-05T15:18:25.165Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T15:18:25.165Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T15:18:25.165Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T15:18:25.165Z
核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-05T15:18:25.165Z
桥 BRG: IDLE，末次应答 159ms，asOf 2026-10-05T15:18:25.165Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T15:18:25.165Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T15:18:25.165Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-05T15:14:02.675Z

模块活跃矩阵
------------
U0: UNKNOWN，末次活动 null，原因: tcp_timeout（超时未应答）
U1: UNKNOWN，末次活动 null，原因: tcp_timeout（超时未应答）
U2: UNKNOWN，末次活动 null，原因: tcp_timeout（超时未应答）
U3: UNKNOWN，末次活动 null，原因: tcp_timeout（超时未应答）
U6: UNKNOWN，末次活动 null，原因: tcp_timeout（超时未应答）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T15:18:25.166Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_ef35bac3fffeVDqSW7b9kMUBiM 行=session_1791213465390_mdhdi97b9 统计模块目录py文件数/delegation/succeeded
  - 核=ses_efd0ded00ffezpyJPy2R3LUsaw 行=session_1791213114111_s3fy2xuzs Geass/governance/idle
  - 核=ses_efd0d9d85ffeyyxFigvobzRoRP 行=session_1791213114086_g5v8j3gsv Homura/governance/idle
  - 核=ses_efd0d33afffebIGtweMUz6I6o7 行=session_1791213114053_dg584z4tr GN-004/governance/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 4 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef35cc084ffevpDTghPNoGTttx#1 ses=ses_ef35cc084ffevpDTghPNoGTttx admitted=1791213392158 送模型=1791213392391 差=233ms step=1 首工具=null end=1791213403769(stop)
  - ses_ef35cc084ffevpDTghPNoGTttx#2 ses=ses_ef35cc084ffevpDTghPNoGTttx admitted=1791213431614 送模型=1791213431819 差=205ms step=1 首工具=null end=1791213437057(stop)
  - ses_ef35cc084ffevpDTghPNoGTttx#3 ses=ses_ef35cc084ffevpDTghPNoGTttx admitted=1791213457014 送模型=1791213457314 差=300ms step=2 首工具=1791213465319 end=1791213481580(stop)
  - ses_ef35bac3fffeVDqSW7b9kMUBiM#4 ses=ses_ef35bac3fffeVDqSW7b9kMUBiM admitted=1791213465616 送模型=1791213466008 差=392ms step=3 首工具=1791213469390 end=1791213477060(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/764（截断 700），根 52 个，深度不可判（孤儿/环）0 个
  -  session_1791213374034_8mfkxdnfg 核=ses_ef35cc084ffevpDTghPNoGTttx origin=user status=idle name=未命名
  - # session_1791213465390_mdhdi97b9 核=ses_ef35bac3fffeVDqSW7b9kMUBiM origin=delegation status=succeeded name=统计模块目录py文件数
  -  session_1791213364891_ienro387l 核= origin=user status=idle name=未命名
  -  session_1791213355709_fk4bgtf3c 核= origin=user status=idle name=未命名
  -  session_1791213350080_2x5k5xgfu 核= origin=user status=idle name=未命名
  -  session_1791213262216_9urdyl93k 核= origin=user status=idle name=未命名
  -  session_1791213253069_ii97rximf 核= origin=user status=idle name=未命名
  -  session_1791213243926_81j3lb7q6 核= origin=user status=idle name=未命名
  -  session_1791213237729_6zk3b6n03 核= origin=user status=idle name=未命名
  -  session_1791213114434_s1lo21xpd 核=ses_efd224faaffeWh9HC96dTL2o05 origin=user status=idle name=New session - 2026-10-03T17:44:05.463Z
  -  session_1791213114424_b5ey5v7rz 核=ses_efd224fa4ffewkbE60BkpHF7gg origin=user status=idle name=New session - 2026-10-03T17:44:05.468Z
  -  session_1791213114414_olfo6gnvv 核=ses_efd224f80ffeT5kkI1t1Nm3ToN origin=user status=idle name=New session - 2026-10-03T17:44:05.505Z
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 10 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef35cc084ffevpDTghPNoGTttx [kernel] idle→busy @1791213431819（session.status）
  - ses_ef35cc084ffevpDTghPNoGTttx [kernel] busy→idle @1791213437355（session.status）
  - ses_ef35cc084ffevpDTghPNoGTttx [kernel] idle→busy @1791213457314（session.status）
  - ses_ef35bac3fffeVDqSW7b9kMUBiM [lifecycle] null→spawned @1791213465387（subagent-start）
  - ses_ef35bac3fffeVDqSW7b9kMUBiM [kernel] null→busy @1791213466008（session.status）
  - ses_ef35bac3fffeVDqSW7b9kMUBiM [lifecycle] spawned→finished @1791213477410（subagent-finish）
  - ses_ef35bac3fffeVDqSW7b9kMUBiM [kernel] busy→idle @1791213477412（session.status）
  - ses_ef35cc084ffevpDTghPNoGTttx [kernel] busy→idle @1791213481949（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=613 p50=676 p99=676 max=676 B
  - message.updated: n=36 min=365 p50=571 p99=649 max=649 B
  - session.next.text.started: n=8 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=17 min=613 p50=686 p99=833 max=833 B
  - session.status: n=26 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=11 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=7 min=243 p50=243 p99=243 max=243 B
事件总数 517
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=68ms p95=68ms max=68ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 2
  - [orphan] parent_not_in_nodes: parentId=session_1791213113797_8sxmlxogy 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791213113797_8sxmlxogy 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 93 条，seq 游标 135，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 64 / 聚合 381（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 517ms
核 KRL: ACTIVE，就绪耗时 517ms
桥 BRG: IDLE，就绪耗时 517ms
渲 RND: ACTIVE，就绪耗时 517ms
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
