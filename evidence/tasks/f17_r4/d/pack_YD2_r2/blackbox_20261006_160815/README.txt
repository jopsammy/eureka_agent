eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T08:08:15.818Z
主进程 uptime: 00:04:13
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=58e400e8b82bd83071d6cf1cd746a55f

链与链线
--------
链线形态: continuous（PULSE AGE=513ms，T_path_ok=1500ms，判定时刻 2026-10-06T08:08:15.818Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T08:08:14.675Z（reportAge=1143ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 513ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 62 次，最长 470ms，p50=77ms p99=470ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T08:06:18.633Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=2 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T08:08:15.324Z
链位 2 核 KRL: ACTIVE，末次应答 14ms，asOf 2026-10-06T08:08:15.324Z
链位 3 桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-06T08:08:15.324Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T08:08:15.324Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T08:08:15.324Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T08:08:15.324Z
核 KRL: ACTIVE，末次应答 14ms，asOf 2026-10-06T08:08:15.324Z
桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-06T08:08:15.324Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T08:08:15.324Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T08:08:15.324Z，启用条件: watcher_host_enabled===true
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
M8: IDLE，末次活动 2026-10-06T08:08:14.675Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=65579s
委派子会话: 共 13 条，采样口径=recent_main_fallback
  - 核=ses_f0f95e53dffe2LUF6XisNItKVt 行=session_1790739880777_s3h7s0hdf Web search OpenAI release/delegation/idle
  - 核=ses_f0f26c108ffedKSGF8X6zF3J0I 行=session_1790747164473_eoiluyio9 Count py files in modules/delegation/idle
  - 核=ses_f0f26bfbdffe0UxSkcH8ZIaXsc 行=session_1790747164791_f5dacjw3q Count py files in test_reports/delegation/idle
  - 核=ses_ef30d075affeo2vWblwKWUzwvb 行=session_1791273865824_wxug2qe4p PONG-S8 test (@general subagent)/delegation/idle
  - 核=ses_ef311ee7effedDEB5sWB2fQS2h 行=session_1791273865845_r7lnhxu79 PONG-S8 test (@general subagent)/delegation/idle
  - 核=ses_ef3149ba7ffeVmL7SSz3E7kfSW 行=session_1791273865877_xxhjcg4aj PONG-R6 test (@general subagent)/delegation/idle
  - 核=ses_ef314e3deffetxC7qwTCzh3QBV 行=session_1791273865896_hgb5lhzzf PONG-R5 test (@general subagent)/delegation/idle
  - 核=ses_ef31540c6ffeRE30PUBuWHbsqy 行=session_1791273865906_113i5aw2t PONG-R4 test (@general subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 2 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_f0f968ad3ffe8fQQt199wieJjn#1 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791274063469 送模型=1791274063576 差=107ms step=1 首工具=null end=1791274065231(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#2 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791274081008 送模型=1791274081305 差=297ms step=1 首工具=null end=1791274087580(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/755（截断 691），根 42 个，深度不可判（孤儿/环）0 个
  -  session_1790739802504_oy505msi7 核=ses_f0f968ad3ffe8fQQt199wieJjn origin=user status=idle name=未命名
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
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 4 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] null→busy @1791274063576（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791274065259（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791274081305（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791274087868（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - message.updated: n=12 min=365 p50=571 p99=642 max=642 B
  - session.next.text.started: n=4 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=6 min=685 p50=685 p99=685 max=685 B
  - session.status: n=10 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=4 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=2 min=243 p50=243 p99=243 max=243 B
  - session.next.text.delta: n=125 min=237 p50=242 p99=245 max=248 B
事件总数 168
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 1
  - [orphan] parent_not_in_nodes: parentId=session_1791273865284_0p7uhs8zf 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 33 条，seq 游标 42，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 22 / 聚合 125（使 seq 洞可解释）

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
