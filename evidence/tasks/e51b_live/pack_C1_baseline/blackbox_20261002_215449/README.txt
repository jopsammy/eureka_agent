eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-02T13:54:49.874Z
主进程 uptime: 00:03:25
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=1c616eea79823646fbf3d6a030d83b3e idePanel=7e6a12856e8519deae85516e49958d27

链与链线
--------
链线形态: continuous（PULSE AGE=514ms，T_path_ok=1500ms，判定时刻 2026-10-02T13:54:49.874Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-02T13:54:48.866Z（reportAge=1008ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 514ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 1 次，最长 261ms，p50=261ms p99=261ms（长任务时长分位口径）
hydration 时刻: 2026-10-02T13:52:47.064Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-02T13:54:49.375Z
链位 2 核 KRL: FAILED，末次应答 1ms，asOf 2026-10-02T13:54:49.375Z
链位 3 桥 BRG: FAILED，末次应答 1ms，asOf 2026-10-02T13:54:49.375Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-02T13:54:49.375Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-02T13:54:49.375Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-02T13:54:49.375Z
核 KRL: FAILED，末次应答 1ms，asOf 2026-10-02T13:54:49.375Z
桥 BRG: FAILED，末次应答 1ms，asOf 2026-10-02T13:54:49.375Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-02T13:54:49.375Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-02T13:54:49.375Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 0ms，asOf 2026-10-02T13:52:05.324Z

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
M8: IDLE，末次活动 2026-10-02T13:54:48.866Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_f0c6edad7ffePEvSzpOl1ARUGU 行=session_1790792838815_ovks4cvqp Homura/governance/idle
  - 核=ses_f0c6efdbaffeHOtUTyBwK0bcbz 行=session_1790792834255_nyso8zezq Homura/governance/idle
  - 核=ses_f0c6f1f89ffe01ws1I0xo6e9cP 行=session_1790792822731_8t7lnexm7 Homura/governance/idle
  - 核=ses_f0c6f40ffffeQ0RqQuuk8evpC8 行=session_1790792818410_7lo87xjx3 Homura/governance/idle

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/656（截断 592），根 37 个，深度不可判（孤儿/环）0 个
  - # session_1790792838815_ovks4cvqp 核=ses_f0c6edad7ffePEvSzpOl1ARUGU origin=governance status=idle name=Homura
  -  session_1790792836708_ivah5s2qp 核=ses_f0c6eeaabffeFJG5XWYR2gJ4QY origin=user status=idle name=New session - 2026-09-30T18:26:06.804Z
  - # session_1790792834255_nyso8zezq 核=ses_f0c6efdbaffeHOtUTyBwK0bcbz origin=governance status=idle name=Homura
  -  session_1790792832251_j7nlhkuje 核=ses_f0c6f0c27fferjy42VQP4UtLeC origin=user status=idle name=New session - 2026-09-30T18:25:58.232Z
  - # session_1790792822731_8t7lnexm7 核=ses_f0c6f1f89ffe01ws1I0xo6e9cP origin=governance status=idle name=Homura
  -  session_1790792820880_bz6prgz9u 核=ses_f0c6f2ecdffeh77SPtwQR1y6y0 origin=user status=idle name=New session - 2026-09-30T18:25:49.362Z
  - # session_1790792818410_7lo87xjx3 核=ses_f0c6f40ffffeQ0RqQuuk8evpC8 origin=governance status=idle name=Homura
  -  session_1790792816346_b6xt0pqu1 核=ses_f0c6f5241ffeVU6vshJk2If4Aw origin=user status=idle name=New session - 2026-09-30T18:25:40.286Z
  - # session_1790792802383_9ug0rqm75 核=ses_f0c6f66fbffeepas6o4mqxrHFN origin=governance status=idle name=Homura
  -  session_1790792802351_ci9uh4umh 核=ses_f0c6f76ebffeV4m0WnPaALyYBh origin=user status=idle name=New session - 2026-09-30T18:25:30.900Z
  - # session_1790792789561_heew6qemm 核=ses_f0c6f8a88ffei2rlSN7o3Fi45e origin=governance status=idle name=Homura
  -  session_1790792788006_m1bx7fju2 核=ses_f0c6f9905ffeNgyMu6k1GSun6h origin=user status=idle name=New session - 2026-09-30T18:25:22.170Z
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 0 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
事件总数 0
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 0 条，seq 游标 null，首行 seq null，通道存活 false
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 0 / 聚合 0（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 504ms
核 KRL: FAILED，就绪耗时 504ms
桥 BRG: FAILED，就绪耗时 504ms
渲 RND: ACTIVE，就绪耗时 504ms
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
