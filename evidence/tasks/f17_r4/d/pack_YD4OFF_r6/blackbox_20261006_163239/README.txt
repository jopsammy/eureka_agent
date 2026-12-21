eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T08:32:39.755Z
主进程 uptime: 00:08:41
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=58e400e8b82bd83071d6cf1cd746a55f

链与链线
--------
链线形态: continuous（PULSE AGE=1485ms，T_path_ok=1500ms，判定时刻 2026-10-06T08:32:39.755Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T08:32:38.902Z（reportAge=853ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1485ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 313 次，最长 1323ms，p50=379ms p99=1056ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T08:26:21.316Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T08:32:38.900Z
链位 2 核 KRL: ACTIVE，末次应答 14ms，asOf 2026-10-06T08:32:38.900Z
链位 3 桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-06T08:32:38.900Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T08:32:38.900Z
链位 5 监 WCH: ACTIVE，末次应答 0ms，asOf 2026-10-06T08:32:38.900Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T08:32:38.900Z
核 KRL: ACTIVE，末次应答 14ms，asOf 2026-10-06T08:32:38.900Z
桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-06T08:32:38.900Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T08:32:38.900Z
监 WCH: ACTIVE，末次应答 0ms，asOf 2026-10-06T08:32:38.900Z
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-06T08:26:12.549Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-06T08:26:12.351Z
U1: IDLE，末次活动 2026-10-06T07:53:38.129Z
U2: IDLE，末次活动 2026-10-06T08:22:39.149Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: ACTIVE，末次活动 2026-10-06T08:32:39.606Z
M8: ACTIVE，末次活动 2026-10-06T08:32:39.598Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: eurekasubaddtest（source_unavailable）
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=67043s
委派子会话: 共 12 条，采样口径=recent_main_fallback
  - 核=ses_eefabaaf6ffeIhgNyxYS6Kw5QB 行=session_1791275333063_uga5rrlzy 统计 modules 顶层 py 文件数/delegation/succeeded
  - 核=ses_eefaabf87ffex26iFBOS8bU1Mq 行=session_1791275394172_92u1uunx0 统计 modules 顶层 py 文件数/delegation/succeeded
  - 核=ses_eefa9b45bffe5kQD9GBPdh5XDM 行=session_1791275466367_hyj8vp6ej 统计 modules 顶层 py 文件数/delegation/succeeded
  - 核=ses_ef30d075affeo2vWblwKWUzwvb 行=session_1791275062561_cn7euf837 PONG-S8 test (@general subagent)/delegation/idle
  - 核=ses_ef311ee7effedDEB5sWB2fQS2h 行=session_1791275062588_7pbmv9qxg PONG-S8 test (@general subagent)/delegation/idle
  - 核=ses_ef3149ba7ffeVmL7SSz3E7kfSW 行=session_1791275062623_hmzl9hv7p PONG-R6 test (@general subagent)/delegation/idle
  - 核=ses_ef314e3deffetxC7qwTCzh3QBV 行=session_1791275062647_vfnyepmxz PONG-R5 test (@general subagent)/delegation/idle
  - 核=ses_ef31540c6ffeRE30PUBuWHbsqy 行=session_1791275062661_7d0z6sc4o PONG-R4 test (@general subagent)/delegation/idle

watcher 自激对照（watcherAudit，1.7.0 E50-d）
------------------------------------------
监听根对照: 期望 2 个 / 实际 2 个，missing=0 extra=0（extra>0 = 整仓被观测信号；自激强度见下方 aggregatedCount）
畸形根标注: 0 条
watcher 帧聚合累计（自激强度，源 eventTail.aggregatedCount）: 1005

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 9 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eefac7995ffePP3ktDwBxx3Nzo#2 ses=ses_eefac7995ffePP3ktDwBxx3Nzo admitted=1791275295288 送模型=1791275295538 差=250ms step=1 首工具=null end=1791275301914(stop)
  - ses_eefac7995ffePP3ktDwBxx3Nzo#3 ses=ses_eefac7995ffePP3ktDwBxx3Nzo admitted=1791275321753 送模型=1791275322136 差=383ms step=2 首工具=1791275332998 end=1791275348154(stop)
  - ses_eefabaaf6ffeIhgNyxYS6Kw5QB#4 ses=ses_eefabaaf6ffeIhgNyxYS6Kw5QB admitted=1791275333353 送模型=1791275333755 差=402ms step=2 首工具=1791275336744 end=1791275338304(stop)
  - ses_eefac7995ffePP3ktDwBxx3Nzo#5 ses=ses_eefac7995ffePP3ktDwBxx3Nzo admitted=1791275382669 送模型=1791275382976 差=307ms step=2 首工具=1791275394090 end=1791275413662(stop)
  - ses_eefaabf87ffex26iFBOS8bU1Mq#6 ses=ses_eefaabf87ffex26iFBOS8bU1Mq admitted=1791275394575 送模型=1791275394942 差=367ms step=2 首工具=1791275398659 end=1791275408148(stop)
  - ses_eefac7995ffePP3ktDwBxx3Nzo#7 ses=ses_eefac7995ffePP3ktDwBxx3Nzo admitted=1791275449954 送模型=1791275450448 差=494ms step=2 首工具=1791275466172 end=1791275479745(stop)
  - ses_eefa9b45bffe5kQD9GBPdh5XDM#8 ses=ses_eefa9b45bffe5kQD9GBPdh5XDM admitted=1791275466732 送模型=1791275467245 差=513ms step=2 首工具=1791275469218 end=1791275471162(stop)
  - ses_eefac7995ffePP3ktDwBxx3Nzo#9 ses=ses_eefac7995ffePP3ktDwBxx3Nzo admitted=1791275522657 送模型=1791275522983 差=326ms step=1 首工具=null end=1791275536427(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/759（截断 695），根 40 个，深度不可判（孤儿/环）0 个
  -  session_1791275190031_nb6eiy822 核=ses_eefac7995ffePP3ktDwBxx3Nzo origin=user status=idle name=未命名
  - # session_1791275466367_hyj8vp6ej 核=ses_eefa9b45bffe5kQD9GBPdh5XDM origin=delegation status=succeeded name=统计 modules 顶层 py 文件数
  - # session_1791275394172_92u1uunx0 核=ses_eefaabf87ffex26iFBOS8bU1Mq origin=delegation status=succeeded name=统计 modules 顶层 py 文件数
  - # session_1791275333063_uga5rrlzy 核=ses_eefabaaf6ffeIhgNyxYS6Kw5QB origin=delegation status=succeeded name=统计 modules 顶层 py 文件数
  -  session_1791275062727_bcavni3ow 核=ses_ef31b1216ffenB4NGnT6Y6JE0X origin=user status=idle name=F19E6C-R1 状态锚点写入
  - # session_1791275062716_dcx1dmcx8 核=ses_ef3160cf7ffeWyQMMopKgfD2g6 origin=delegation status=idle name=PONG-R2 test (@general subagent)
  - # session_1791275062703_6wrdfka3y 核=ses_ef3160c2dffeeE1rkqctFrnB6r origin=delegation status=idle name=PONG-R3 test (@general subagent)
  -  session_1791275062689_s97twlv2z 核=ses_ef315f1d8ffeSi8BM7m5fo2d5y origin=user status=idle name=写入状态锚点 F19E6C-R3:步1
  -  session_1791275062676_njg968gl4 核=ses_ef315ff9affeK4qHow1Q3JLxXb origin=user status=idle name=状态锚点写入 F19E6C-R2:步1
  - # session_1791275062661_7d0z6sc4o 核=ses_ef31540c6ffeRE30PUBuWHbsqy origin=delegation status=idle name=PONG-R4 test (@general subagent)
  - # session_1791275062647_vfnyepmxz 核=ses_ef314e3deffetxC7qwTCzh3QBV origin=delegation status=idle name=PONG-R5 test (@general subagent)
  -  session_1791275062634_gv6u7uyt0 核=ses_ef315374affeY26wIycMbYBXtQ origin=user status=idle name=无法执行：当前环境没有可用写文件工具，未写入该锚点文件。
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 24 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eefac7995ffePP3ktDwBxx3Nzo [kernel] idle→busy @1791275450448（session.status）
  - ses_eefa9b45bffe5kQD9GBPdh5XDM [lifecycle] null→spawned @1791275466364（subagent-start）
  - ses_eefa9b45bffe5kQD9GBPdh5XDM [kernel] null→busy @1791275467245（session.status）
  - ses_eefa9b45bffe5kQD9GBPdh5XDM [lifecycle] spawned→finished @1791275471639（subagent-finish）
  - ses_eefa9b45bffe5kQD9GBPdh5XDM [kernel] busy→idle @1791275471671（session.status）
  - ses_eefac7995ffePP3ktDwBxx3Nzo [kernel] busy→idle @1791275480174（session.status）
  - ses_eefac7995ffePP3ktDwBxx3Nzo [kernel] idle→busy @1791275522983（session.status）
  - ses_eefac7995ffePP3ktDwBxx3Nzo [kernel] busy→idle @1791275536808（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=4 min=614 p50=626 p99=627 max=627 B
  - message.updated: n=78 min=365 p50=571 p99=649 max=649 B
  - session.next.text.started: n=18 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=37 min=614 p50=690 p99=781 max=781 B
  - session.status: n=57 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=24 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=15 min=243 p50=243 p99=243 max=243 B
事件总数 1156
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=3 p50=80ms p95=192ms max=192ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 1
  - [orphan] parent_not_in_nodes: parentId=session_1791275061922_4tex4mqog 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 304，首行 seq 45，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 139 / 聚合 1005（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 505ms
核 KRL: ACTIVE，就绪耗时 505ms
桥 BRG: IDLE，就绪耗时 505ms
渲 RND: ACTIVE，就绪耗时 505ms
监 WCH: ACTIVE，就绪耗时 449014ms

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
