eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T15:21:03.858Z
主进程 uptime: 00:09:33
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=1031ms，T_path_ok=1500ms，判定时刻 2026-10-05T15:21:03.858Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T15:21:03.706Z（reportAge=152ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1031ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 297 次，最长 1071ms，p50=234ms p99=941ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T15:13:53.608Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T15:21:02.171Z
链位 2 核 KRL: ACTIVE，末次应答 405ms，asOf 2026-10-05T15:21:02.171Z
链位 3 桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-05T15:21:02.171Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T15:21:02.171Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T15:21:02.171Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T15:21:02.171Z
核 KRL: ACTIVE，末次应答 405ms，asOf 2026-10-05T15:21:02.171Z
桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-05T15:21:02.171Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T15:21:02.171Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T15:21:02.171Z，启用条件: watcher_host_enabled===true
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
M8: IDLE，末次活动 2026-10-05T15:21:03.706Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_ef35bac3fffeVDqSW7b9kMUBiM 行=session_1791213465390_mdhdi97b9 统计模块目录py文件数/delegation/succeeded
  - 核=ses_ef35ac6aeffeFFbf6tDZo6r394 行=session_1791213520794_qnoqf6r2r 统计模块目录py文件数/delegation/succeeded
  - 核=ses_ef359cc47ffeT1fqprUVMi4kOT 行=session_1791213582450_ovde4s1ba 统计模块目录py文件数/delegation/succeeded
  - 核=ses_efd0ded00ffezpyJPy2R3LUsaw 行=session_1791213114111_s3fy2xuzs Geass/governance/idle
  - 核=ses_efd0d9d85ffeyyxFigvobzRoRP 行=session_1791213114086_g5v8j3gsv Homura/governance/idle
  - 核=ses_efd0d33afffebIGtweMUz6I6o7 行=session_1791213114053_dg584z4tr GN-004/governance/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 9 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef35cc084ffevpDTghPNoGTttx#2 ses=ses_ef35cc084ffevpDTghPNoGTttx admitted=1791213431614 送模型=1791213431819 差=205ms step=1 首工具=null end=1791213437057(stop)
  - ses_ef35cc084ffevpDTghPNoGTttx#3 ses=ses_ef35cc084ffevpDTghPNoGTttx admitted=1791213457014 送模型=1791213457314 差=300ms step=2 首工具=1791213465319 end=1791213481580(stop)
  - ses_ef35bac3fffeVDqSW7b9kMUBiM#4 ses=ses_ef35bac3fffeVDqSW7b9kMUBiM admitted=1791213465616 送模型=1791213466008 差=392ms step=3 首工具=1791213469390 end=1791213477060(stop)
  - ses_ef35cc084ffevpDTghPNoGTttx#5 ses=ses_ef35cc084ffevpDTghPNoGTttx admitted=1791213515767 送模型=1791213516022 差=255ms step=2 首工具=1791213520714 end=1791213545550(stop)
  - ses_ef35ac6aeffeFFbf6tDZo6r394#6 ses=ses_ef35ac6aeffeFFbf6tDZo6r394 admitted=1791213520978 送模型=1791213521259 差=281ms step=3 首工具=1791213524545 end=1791213541180(stop)
  - ses_ef35cc084ffevpDTghPNoGTttx#7 ses=ses_ef35cc084ffevpDTghPNoGTttx admitted=1791213580477 送模型=1791213580672 差=195ms step=2 首工具=1791213582400 end=1791213608523(stop)
  - ses_ef359cc47ffeT1fqprUVMi4kOT#8 ses=ses_ef359cc47ffeT1fqprUVMi4kOT admitted=1791213582702 送模型=1791213583043 差=341ms step=3 首工具=1791213588684 end=1791213603976(stop)
  - ses_ef35cc084ffevpDTghPNoGTttx#9 ses=ses_ef35cc084ffevpDTghPNoGTttx admitted=1791213646815 送模型=1791213647001 差=186ms step=1 首工具=null end=1791213653151(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/766（截断 702），根 52 个，深度不可判（孤儿/环）0 个
  -  session_1791213374034_8mfkxdnfg 核=ses_ef35cc084ffevpDTghPNoGTttx origin=user status=idle name=未命名
  - # session_1791213582450_ovde4s1ba 核=ses_ef359cc47ffeT1fqprUVMi4kOT origin=delegation status=succeeded name=统计模块目录py文件数
  - # session_1791213520794_qnoqf6r2r 核=ses_ef35ac6aeffeFFbf6tDZo6r394 origin=delegation status=succeeded name=统计模块目录py文件数
  - # session_1791213465390_mdhdi97b9 核=ses_ef35bac3fffeVDqSW7b9kMUBiM origin=delegation status=succeeded name=统计模块目录py文件数
  -  session_1791213364891_ienro387l 核= origin=user status=idle name=未命名
  -  session_1791213355709_fk4bgtf3c 核= origin=user status=idle name=未命名
  -  session_1791213350080_2x5k5xgfu 核= origin=user status=idle name=未命名
  -  session_1791213262216_9urdyl93k 核= origin=user status=idle name=未命名
  -  session_1791213253069_ii97rximf 核= origin=user status=idle name=未命名
  -  session_1791213243926_81j3lb7q6 核= origin=user status=idle name=未命名
  -  session_1791213237729_6zk3b6n03 核= origin=user status=idle name=未命名
  -  session_1791213114434_s1lo21xpd 核=ses_efd224faaffeWh9HC96dTL2o05 origin=user status=idle name=New session - 2026-10-03T17:44:05.463Z
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 24 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef35cc084ffevpDTghPNoGTttx [kernel] idle→busy @1791213580672（session.status）
  - ses_ef359cc47ffeT1fqprUVMi4kOT [lifecycle] null→spawned @1791213582448（subagent-start）
  - ses_ef359cc47ffeT1fqprUVMi4kOT [kernel] null→busy @1791213583043（session.status）
  - ses_ef359cc47ffeT1fqprUVMi4kOT [lifecycle] spawned→finished @1791213604244（subagent-finish）
  - ses_ef359cc47ffeT1fqprUVMi4kOT [kernel] busy→idle @1791213604246（session.status）
  - ses_ef35cc084ffevpDTghPNoGTttx [kernel] busy→idle @1791213608875（session.status）
  - ses_ef35cc084ffevpDTghPNoGTttx [kernel] idle→busy @1791213647001（session.status）
  - ses_ef35cc084ffevpDTghPNoGTttx [kernel] busy→idle @1791213653517（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=4 min=613 p50=677 p99=677 max=677 B
  - message.updated: n=90 min=365 p50=573 p99=651 max=651 B
  - session.next.text.started: n=18 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=40 min=613 p50=689 p99=836 max=836 B
  - session.status: n=63 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=27 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=18 min=243 p50=243 p99=243 max=243 B
事件总数 1287
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=3 p50=68ms p95=77ms max=77ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 332，首行 seq 38，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 157 / 聚合 949（使 seq 洞可解释）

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
