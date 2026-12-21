eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T14:41:16.377Z
主进程 uptime: 00:12:28
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=1152ms，T_path_ok=1500ms，判定时刻 2026-10-05T14:41:16.377Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T14:41:16.222Z（reportAge=155ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1152ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 177 次，最长 605ms，p50=186ms p99=598ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T14:31:17.690Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T14:41:16.221Z
链位 2 核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-05T14:41:16.221Z
链位 3 桥 BRG: IDLE，末次应答 103ms，asOf 2026-10-05T14:41:16.221Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T14:41:16.221Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T14:41:16.221Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T14:41:16.221Z
核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-05T14:41:16.221Z
桥 BRG: IDLE，末次应答 103ms，asOf 2026-10-05T14:41:16.221Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T14:41:16.221Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T14:41:16.221Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-05T14:31:12.984Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-05T14:31:12.520Z
U1: IDLE，末次活动 2026-10-05T13:55:16.742Z
U2: IDLE，末次活动 2026-10-05T14:26:09.244Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: IDLE，末次活动 2026-10-05T13:55:16.514Z
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T14:41:16.222Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=2760s
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_efd0ded00ffezpyJPy2R3LUsaw 行=session_1791210554482_tls8azhkq Geass/governance/idle
  - 核=ses_efd0d9d85ffeyyxFigvobzRoRP 行=session_1791210554461_8q9hcncjk Homura/governance/idle
  - 核=ses_efd0d33afffebIGtweMUz6I6o7 行=session_1791210554425_78pk7gfcj GN-004/governance/idle
  - 核=ses_efd0998c6ffejFhbiAfzNoFeDm 行=session_1791210554364_d0m8cgtj5 GN-004/governance/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 6 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef384b739ffeJo1EQJpDHDa6Hy#1 ses=ses_ef384b739ffeJo1EQJpDHDa6Hy admitted=1791210773211 送模型=1791210773287 差=76ms step=1 首工具=null end=1791210776559(stop)
  - ses_ef384b739ffeJo1EQJpDHDa6Hy#2 ses=ses_ef384b739ffeJo1EQJpDHDa6Hy admitted=1791210795243 送模型=1791210795495 差=252ms step=1 首工具=null end=1791210802354(stop)
  - ses_ef384b739ffeJo1EQJpDHDa6Hy#3 ses=ses_ef384b739ffeJo1EQJpDHDa6Hy admitted=1791210823891 送模型=1791210824241 差=350ms step=1 首工具=null end=1791210831192(stop)
  - ses_ef384b739ffeJo1EQJpDHDa6Hy#4 ses=ses_ef384b739ffeJo1EQJpDHDa6Hy admitted=1791210854383 送模型=1791210854595 差=212ms step=1 首工具=null end=进行中
  - ses_ef384b739ffeJo1EQJpDHDa6Hy#5 ses=ses_ef384b739ffeJo1EQJpDHDa6Hy admitted=1791211231392 送模型=1791211231413 差=21ms step=1 首工具=null end=1791211232957(stop)
  - ses_ef384b739ffeJo1EQJpDHDa6Hy#6 ses=ses_ef384b739ffeJo1EQJpDHDa6Hy admitted=1791211256024 送模型=1791211256224 差=200ms step=1 首工具=null end=1791211264314(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/757（截断 693），根 51 个，深度不可判（孤儿/环）0 个
  -  session_1791210687267_uid9n6jbj 核=ses_ef384b739ffeJo1EQJpDHDa6Hy origin=user status=idle name=未命名
  -  session_1791210554939_c8pq8stuj 核=ses_efd224ff4ffeEuOpPFKXbCQGvo origin=user status=idle name=New session - 2026-10-03T17:44:05.389Z
  -  session_1791210554926_jlpofis2r 核=ses_efd224feeffellebQqzjFlwAyz origin=user status=idle name=New session - 2026-10-03T17:44:05.395Z
  -  session_1791210554916_9a1epyaoq 核=ses_efd224fe2ffeXOndYFyBpAWMpv origin=user status=idle name=New session - 2026-10-03T17:44:05.406Z
  -  session_1791210554906_atzmh98yb 核=ses_efd224fd5ffe1pXBnmzbMy52e7 origin=user status=idle name=New session - 2026-10-03T17:44:05.420Z
  -  session_1791210554897_aw3bru315 核=ses_efd224fcdffeBur60TjII0Gu4b origin=user status=idle name=New session - 2026-10-03T17:44:05.436Z
  -  session_1791210554888_vxw5zf0q4 核=ses_efd224fbbffeUaQZ7ul036kBH0 origin=user status=idle name=New session - 2026-10-03T17:44:05.447Z
  -  session_1791210554878_eu6hdubyv 核=ses_efd224faaffeWh9HC96dTL2o05 origin=user status=idle name=New session - 2026-10-03T17:44:05.463Z
  -  session_1791210554868_rkn4f9kyx 核=ses_efd224fa4ffewkbE60BkpHF7gg origin=user status=idle name=New session - 2026-10-03T17:44:05.468Z
  -  session_1791210554856_2eu7h9q1u 核=ses_efd224f80ffeT5kkI1t1Nm3ToN origin=user status=idle name=New session - 2026-10-03T17:44:05.505Z
  -  session_1791210554846_1x4uo7kqs 核=ses_efd224f79ffe2qJoQQvDc52RFe origin=user status=idle name=New session - 2026-10-03T17:44:05.512Z
  -  session_1791210554836_4yq35x9m1 核=ses_efd224f46ffenvYrXWUtf8bGIU origin=user status=idle name=New session - 2026-10-03T17:44:05.562Z
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 10 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef384b739ffeJo1EQJpDHDa6Hy [kernel] idle→busy @1791210795495（session.status）
  - ses_ef384b739ffeJo1EQJpDHDa6Hy [kernel] busy→idle @1791210802654（session.status）
  - ses_ef384b739ffeJo1EQJpDHDa6Hy [kernel] idle→busy @1791210824241（session.status）
  - ses_ef384b739ffeJo1EQJpDHDa6Hy [kernel] busy→idle @1791210831469（session.status）
  - ses_ef384b739ffeJo1EQJpDHDa6Hy [kernel] idle→busy @1791210854595（session.status）
  - ses_ef384b739ffeJo1EQJpDHDa6Hy [kernel] busy→idle @1791211232971（session.status）
  - ses_ef384b739ffeJo1EQJpDHDa6Hy [kernel] idle→busy @1791211256224（session.status）
  - ses_ef384b739ffeJo1EQJpDHDa6Hy [kernel] busy→idle @1791211264671（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=3 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=612 p50=612 p99=612 max=612 B
  - message.updated: n=33 min=365 p50=391 p99=642 max=642 B
  - session.next.text.started: n=12 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=18 min=612 p50=687 p99=687 max=687 B
  - session.status: n=27 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=11 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
事件总数 594
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 4
  - [orphan] parent_not_in_nodes: parentId=session_1791210554138_3agbtqciy 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791210554138_3agbtqciy 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791210554138_3agbtqciy 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791210554138_3agbtqciy 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 112 条，seq 游标 193，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 107 / 聚合 427（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 733ms
核 KRL: ACTIVE，就绪耗时 733ms
桥 BRG: IDLE，就绪耗时 733ms
渲 RND: ACTIVE，就绪耗时 733ms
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
