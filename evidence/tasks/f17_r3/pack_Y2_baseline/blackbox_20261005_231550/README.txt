eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T15:15:50.009Z
主进程 uptime: 00:04:19
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=508ms，T_path_ok=1500ms，判定时刻 2026-10-05T15:15:50.009Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T15:15:49.983Z（reportAge=26ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 508ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 38 次，最长 498ms，p50=132ms p99=498ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T15:13:53.608Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T15:15:49.475Z
链位 2 核 KRL: ACTIVE，末次应答 2ms，asOf 2026-10-05T15:15:49.475Z
链位 3 桥 BRG: IDLE，末次应答 58ms，asOf 2026-10-05T15:15:49.475Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T15:15:49.475Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T15:15:49.475Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T15:15:49.475Z
核 KRL: ACTIVE，末次应答 2ms，asOf 2026-10-05T15:15:49.475Z
桥 BRG: IDLE，末次应答 58ms，asOf 2026-10-05T15:15:49.475Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T15:15:49.475Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T15:15:49.475Z，启用条件: watcher_host_enabled===true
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
M8: IDLE，末次活动 2026-10-05T15:15:49.983Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_efd0ded00ffezpyJPy2R3LUsaw 行=session_1791213114111_s3fy2xuzs Geass/governance/idle
  - 核=ses_efd0d9d85ffeyyxFigvobzRoRP 行=session_1791213114086_g5v8j3gsv Homura/governance/idle
  - 核=ses_efd0d33afffebIGtweMUz6I6o7 行=session_1791213114053_dg584z4tr GN-004/governance/idle
  - 核=ses_efd0998c6ffejFhbiAfzNoFeDm 行=session_1791213114011_uiy5i7e67 GN-004/governance/idle

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/759（截断 695），根 49 个，深度不可判（孤儿/环）0 个
  -  session_1791213262216_9urdyl93k 核= origin=user status=idle name=未命名
  -  session_1791213253069_ii97rximf 核= origin=user status=idle name=未命名
  -  session_1791213243926_81j3lb7q6 核= origin=user status=idle name=未命名
  -  session_1791213237729_6zk3b6n03 核= origin=user status=idle name=未命名
  -  session_1791213114434_s1lo21xpd 核=ses_efd224faaffeWh9HC96dTL2o05 origin=user status=idle name=New session - 2026-10-03T17:44:05.463Z
  -  session_1791213114424_b5ey5v7rz 核=ses_efd224fa4ffewkbE60BkpHF7gg origin=user status=idle name=New session - 2026-10-03T17:44:05.468Z
  -  session_1791213114414_olfo6gnvv 核=ses_efd224f80ffeT5kkI1t1Nm3ToN origin=user status=idle name=New session - 2026-10-03T17:44:05.505Z
  -  session_1791213114404_cys9gjh2x 核=ses_efd224f79ffe2qJoQQvDc52RFe origin=user status=idle name=New session - 2026-10-03T17:44:05.512Z
  -  session_1791213114395_uw0p4nwys 核=ses_efd224f46ffenvYrXWUtf8bGIU origin=user status=idle name=New session - 2026-10-03T17:44:05.562Z
  -  session_1791213114385_q9kk9frvd 核=ses_efd224f3effezNkuA3ToxnNre9 origin=user status=idle name=New session - 2026-10-03T17:44:05.581Z
  -  session_1791213114375_1nz1d73th 核=ses_efd224f12ffeAwNfeLGbaU4U30 origin=user status=idle name=New session - 2026-10-03T17:44:05.614Z
  -  session_1791213114366_q23nixerq 核=ses_efd224ef9ffeO18qcxm55in90i origin=user status=idle name=New session - 2026-10-03T17:44:05.639Z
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
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 1 条，seq 游标 0，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 0 / 聚合 0（使 seq 洞可解释）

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
