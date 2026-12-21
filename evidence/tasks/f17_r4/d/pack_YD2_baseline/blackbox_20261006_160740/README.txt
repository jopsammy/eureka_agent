eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T08:07:40.354Z
主进程 uptime: 00:03:38
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=58e400e8b82bd83071d6cf1cd746a55f

链与链线
--------
链线形态: continuous（PULSE AGE=512ms，T_path_ok=1500ms，判定时刻 2026-10-06T08:07:40.354Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T08:07:39.376Z（reportAge=978ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 512ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 8 次，最长 224ms，p50=87ms p99=224ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T08:06:18.633Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T08:07:39.887Z
链位 2 核 KRL: ACTIVE，末次应答 12ms，asOf 2026-10-06T08:07:39.887Z
链位 3 桥 BRG: IDLE，末次应答 95ms，asOf 2026-10-06T08:07:39.887Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T08:07:39.887Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T08:07:39.887Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T08:07:39.887Z
核 KRL: ACTIVE，末次应答 12ms，asOf 2026-10-06T08:07:39.887Z
桥 BRG: IDLE，末次应答 95ms，asOf 2026-10-06T08:07:39.887Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T08:07:39.887Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T08:07:39.887Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-06T08:06:14.537Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-06T08:06:13.759Z
U1: IDLE，末次活动 2026-10-06T07:53:38.129Z
U2: IDLE，末次活动 2026-10-06T08:06:14.506Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T08:07:39.376Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=65544s
委派子会话: 共 11 条，采样口径=recent_main_fallback
  - 核=ses_ef30d075affeo2vWblwKWUzwvb 行=session_1791273865824_wxug2qe4p PONG-S8 test (@general subagent)/delegation/idle
  - 核=ses_ef311ee7effedDEB5sWB2fQS2h 行=session_1791273865845_r7lnhxu79 PONG-S8 test (@general subagent)/delegation/idle
  - 核=ses_ef3149ba7ffeVmL7SSz3E7kfSW 行=session_1791273865877_xxhjcg4aj PONG-R6 test (@general subagent)/delegation/idle
  - 核=ses_ef314e3deffetxC7qwTCzh3QBV 行=session_1791273865896_hgb5lhzzf PONG-R5 test (@general subagent)/delegation/idle
  - 核=ses_ef31540c6ffeRE30PUBuWHbsqy 行=session_1791273865906_113i5aw2t PONG-R4 test (@general subagent)/delegation/idle
  - 核=ses_ef3160c2dffeeE1rkqctFrnB6r 行=session_1791273865938_5r3h9swrf PONG-R3 test (@general subagent)/delegation/idle
  - 核=ses_ef3160cf7ffeWyQMMopKgfD2g6 行=session_1791273865949_1ait8kezd PONG-R2 test (@general subagent)/delegation/idle
  - 核=ses_ef31b3624ffecaCPML7R27jWbg 行=session_1791273865967_gvg4b8lh4 PONG-R1 test (@general subagent)/delegation/idle

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/755（截断 691），根 41 个，深度不可判（孤儿/环）0 个
  -  session_1791273865987_da0wa4t7n 核=ses_ef9044980ffeDIKULw7m6purms origin=user status=idle name=并发委派 subagent 测试系统通畅性
  -  session_1791273865976_kwxrva9nd 核=ses_ef9069aa3ffeBHvNa6OvHLrT1f origin=user status=idle name=委派subagent测试系统并发通畅性
  - # session_1791273865967_gvg4b8lh4 核=ses_ef31b3624ffecaCPML7R27jWbg origin=delegation status=idle name=PONG-R1 test (@general subagent)
  -  session_1791273865958_b6je53wdo 核=ses_ef31b1216ffenB4NGnT6Y6JE0X origin=user status=idle name=F19E6C-R1 状态锚点写入
  - # session_1791273865949_1ait8kezd 核=ses_ef3160cf7ffeWyQMMopKgfD2g6 origin=delegation status=idle name=PONG-R2 test (@general subagent)
  - # session_1791273865938_5r3h9swrf 核=ses_ef3160c2dffeeE1rkqctFrnB6r origin=delegation status=idle name=PONG-R3 test (@general subagent)
  -  session_1791273865929_ttciugbji 核=ses_ef315f1d8ffeSi8BM7m5fo2d5y origin=user status=idle name=写入状态锚点 F19E6C-R3:步1
  -  session_1791273865916_dcw0w0etp 核=ses_ef315ff9affeK4qHow1Q3JLxXb origin=user status=idle name=状态锚点写入 F19E6C-R2:步1
  - # session_1791273865906_113i5aw2t 核=ses_ef31540c6ffeRE30PUBuWHbsqy origin=delegation status=idle name=PONG-R4 test (@general subagent)
  - # session_1791273865896_hgb5lhzzf 核=ses_ef314e3deffetxC7qwTCzh3QBV origin=delegation status=idle name=PONG-R5 test (@general subagent)
  -  session_1791273865886_sf5hnltq5 核=ses_ef315374affeY26wIycMbYBXtQ origin=user status=idle name=无法执行：当前环境没有可用写文件工具，未写入该锚点文件。
  - # session_1791273865877_xxhjcg4aj 核=ses_ef3149ba7ffeVmL7SSz3E7kfSW origin=delegation status=idle name=PONG-R6 test (@general subagent)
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
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 2
  - [orphan] parent_not_in_nodes: parentId=session_1791273865284_0p7uhs8zf 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791273865284_0p7uhs8zf 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 1 条，seq 游标 0，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 0 / 聚合 0（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 506ms
核 KRL: ACTIVE，就绪耗时 506ms
桥 BRG: IDLE，就绪耗时 506ms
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
