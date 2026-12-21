eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T13:22:34.764Z
主进程 uptime: 00:13:58
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=339ms，T_path_ok=1500ms，判定时刻 2026-10-05T13:22:34.764Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T13:22:34.643Z（reportAge=121ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 339ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 288 次，最长 2384ms，p50=270ms p99=1138ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T13:11:07.080Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=7 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T13:22:34.616Z
链位 2 核 KRL: ACTIVE，末次应答 16ms，asOf 2026-10-05T13:22:34.104Z
链位 3 桥 BRG: ACTIVE，末次应答 31ms，asOf 2026-10-05T13:22:34.616Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T13:22:34.616Z
链位 5 监 WCH: ACTIVE，末次应答 0ms，asOf 2026-10-05T13:22:34.104Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T13:22:34.616Z
核 KRL: ACTIVE，末次应答 16ms，asOf 2026-10-05T13:22:34.104Z
桥 BRG: ACTIVE，末次应答 31ms，asOf 2026-10-05T13:22:34.616Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T13:22:34.616Z
监 WCH: ACTIVE，末次应答 0ms，asOf 2026-10-05T13:22:34.104Z
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-05T13:11:16.714Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-05T13:11:16.900Z
U1: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U2: IDLE，末次活动 2026-10-05T13:11:08.441Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: IDLE，末次活动 2026-10-05T13:14:59.068Z
M8: ACTIVE，末次活动 2026-10-05T13:22:33.613Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_ef3cfc9afffetmiGEXCrZJYEHN 行=session_1791205855818_a7jyj99ok Child session - 2026-10-05T13:10:48.656Z/delegation/idle
  - 核=ses_ef3cfc9e0ffe0NMz2j9D47MRYz 行=session_1791205855835_ipjldy62p Child session - 2026-10-05T13:10:48.607Z/delegation/idle
  - 核=ses_ef3d088bcffeBPbFtbgZiCWNtB 行=session_1791205840038_36ro8m7xx f20r1-bg-a/delegation/succeeded
  - 核=ses_ef3d07c2bffenhp1duojeAef3Y 行=session_1791205855889_fac5mwbg6 f20r1-fg-c (@eureka subagent)/delegation/succeeded
  - 核=ses_ef3d082edffeQI8jPPaPNkpSmD 行=session_1791205855903_k9buwiwj6 f20r1-bg-b (@eureka subagent)/delegation/running
  - 核=ses_ef5974859ffeebIGRJu9QIDERH 行=session_1791205740910_bahbtf0vy GN-004/governance/idle

watcher 自激对照（watcherAudit，1.7.0 E50-d）
------------------------------------------
监听根对照: 期望 2 个 / 实际 0 个，missing=2 extra=0（extra>0 = 整仓被观测信号；自激强度见下方 aggregatedCount）
  缺失（期望有实际无）: eurekasubaddtest | eureka_agent
畸形根标注: 0 条
watcher 帧聚合累计（自激强度，源 eventTail.aggregatedCount）: 1079

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef3d0a6a1ffewXBa7Y4eSuWBrD#1 ses=ses_ef3d0a6a1ffewXBa7Y4eSuWBrD admitted=1791205797693 送模型=1791205798431 差=738ms step=2 首工具=1791205839749 end=1791205841506(tool-calls)
  - ses_ef3d088bcffeBPbFtbgZiCWNtB#2 ses=ses_ef3d088bcffeBPbFtbgZiCWNtB admitted=1791205840777 送模型=1791205842660 差=1883ms step=1 首工具=null end=进行中
  - ses_ef3ce01aeffetvJDZmoaVuNeRl#3 ses=ses_ef3ce01aeffetvJDZmoaVuNeRl admitted=1791205969836 送模型=1791205969887 差=51ms step=1 首工具=null end=1791205972181(stop)
  - ses_ef3ce01aeffetvJDZmoaVuNeRl#4 ses=ses_ef3ce01aeffetvJDZmoaVuNeRl admitted=1791205990898 送模型=1791205991200 差=302ms step=1 首工具=null end=1791205996608(stop)
  - ses_ef3ce01aeffetvJDZmoaVuNeRl#5 ses=ses_ef3ce01aeffetvJDZmoaVuNeRl admitted=1791206074810 送模型=1791206075105 差=295ms step=1 首工具=null end=1791206081104(stop)
  - ses_ef3ce01aeffetvJDZmoaVuNeRl#6 ses=ses_ef3ce01aeffetvJDZmoaVuNeRl admitted=1791206490445 送模型=1791206490470 差=25ms step=1 首工具=null end=1791206493724(stop)
  - ses_ef3ce01aeffetvJDZmoaVuNeRl#7 ses=ses_ef3ce01aeffetvJDZmoaVuNeRl admitted=1791206510917 送模型=1791206511176 差=259ms step=1 首工具=null end=1791206518726(stop)
  - ses_ef3ce01aeffetvJDZmoaVuNeRl#8 ses=ses_ef3ce01aeffetvJDZmoaVuNeRl admitted=1791206539332 送模型=1791206539526 差=194ms step=1 首工具=null end=1791206543771(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/768（截断 704），根 9 个，深度不可判（孤儿/环）0 个
  -  session_1791205879429_buo4cf5zh 核=ses_ef3ce01aeffetvJDZmoaVuNeRl origin=user status=idle name=未命名
  - # session_1791206508836_7wi0inat5 核=ses_ef3c5ec71ffeWqGr8zK6OEwhro origin=delegation status=idle name=F21 通道B-B2：K5/K6 端到端 (@general subagent)
  - # session_1791206489108_rs2vsm7ha 核=ses_ef3c7aa53ffeKlqRkJZZqf9meW origin=governance status=idle name=GN-004
  - # session_1791206489096_sf4abfjgy 核=ses_ef3c6f257ffeAQbP0F6f6B8Ah1 origin=delegation status=idle name=L1 r8c 重跑复验 (@general subagent)
  - # session_1791206114228_oqv1kgn4e 核=ses_ef3cbcd23ffeeTd7YQ6MVrhl7T origin=governance status=idle name=GN-004
  - # session_1791205855903_k9buwiwj6 核=ses_ef3d082edffeQI8jPPaPNkpSmD origin=delegation status=running name=f20r1-bg-b (@eureka subagent)
  - # session_1791205855889_fac5mwbg6 核=ses_ef3d07c2bffenhp1duojeAef3Y origin=delegation status=succeeded name=f20r1-fg-c (@eureka subagent)
  - # session_1791205855835_ipjldy62p 核=ses_ef3cfc9e0ffe0NMz2j9D47MRYz origin=delegation status=idle name=Child session - 2026-10-05T13:10:48.607Z
  -  session_1791205855860_yrt9k05lw 核=ses_ef3cfca12ffeNZMxpJ8SLveiPL origin=user status=idle name=New session - 2026-10-05T13:10:48.557Z
  - ## session_1791205855818_a7jyj99ok 核=ses_ef3cfc9afffetmiGEXCrZJYEHN origin=delegation status=idle name=Child session - 2026-10-05T13:10:48.656Z
  - # session_1791205840038_36ro8m7xx 核=ses_ef3d088bcffeBPbFtbgZiCWNtB origin=delegation status=succeeded name=f20r1-bg-a
  -  session_1791205786247_zug2cxon8 核=ses_ef3d0a6a1ffewXBa7Y4eSuWBrD origin=user status=idle name=未命名
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 18 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef3ce01aeffetvJDZmoaVuNeRl [kernel] busy→idle @1791206081466（session.status）
  - ses_ef3d0a6a1ffewXBa7Y4eSuWBrD [kernel] busy→idle @1791206235888（session.status）
  - ses_ef3ce01aeffetvJDZmoaVuNeRl [kernel] idle→busy @1791206490470（session.status）
  - ses_ef3ce01aeffetvJDZmoaVuNeRl [kernel] busy→idle @1791206493739（session.status）
  - ses_ef3ce01aeffetvJDZmoaVuNeRl [kernel] idle→busy @1791206511176（session.status）
  - ses_ef3ce01aeffetvJDZmoaVuNeRl [kernel] busy→idle @1791206519082（session.status）
  - ses_ef3ce01aeffetvJDZmoaVuNeRl [kernel] idle→busy @1791206539526（session.status）
  - ses_ef3ce01aeffetvJDZmoaVuNeRl [kernel] busy→idle @1791206544420（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=3 min=80 p50=80 p99=80 max=80 B
  - session.created: n=3 min=598 p50=599 p99=644 max=644 B
  - message.updated: n=46 min=365 p50=571 p99=649 max=649 B
  - session.next.text.started: n=14 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=25 min=598 p50=672 p99=791 max=791 B
  - session.status: n=40 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=15 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=9 min=243 p50=243 p99=243 max=243 B
事件总数 760
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=286ms p95=286ms max=286ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 22
  - [orphan] parent_not_in_nodes: parentId=session_1791205739734_vimqlfz0h 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791205739707_v6cbqmjy8 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791205739773_g41b5nat5 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791205739635_1cit4z33k 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791205739926_otw0d85ml 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791205739707_v6cbqmjy8 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791205739622_ik2kejp7v 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791205739926_otw0d85ml 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791205739773_g41b5nat5 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791205739707_v6cbqmjy8 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 193 条，seq 游标 241，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 86 / 聚合 1079（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 501ms
核 KRL: ACTIVE，就绪耗时 501ms
桥 BRG: IDLE，就绪耗时 501ms
渲 RND: ACTIVE，就绪耗时 501ms
监 WCH: ACTIVE，就绪耗时 118939ms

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
