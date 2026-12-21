eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T12:53:11.509Z
主进程 uptime: 00:04:14
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=513ms，T_path_ok=1500ms，判定时刻 2026-10-05T12:53:11.509Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T12:53:10.712Z（reportAge=797ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 513ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 37 次，最长 374ms，p50=87ms p99=374ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T12:51:15.805Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:53:11.226Z
链位 2 核 KRL: ACTIVE，末次应答 3ms，asOf 2026-10-05T12:53:11.226Z
链位 3 桥 BRG: IDLE，末次应答 96ms，asOf 2026-10-05T12:53:11.226Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:53:11.226Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T12:53:11.226Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:53:11.226Z
核 KRL: ACTIVE，末次应答 3ms，asOf 2026-10-05T12:53:11.226Z
桥 BRG: IDLE，末次应答 96ms，asOf 2026-10-05T12:53:11.226Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:53:11.226Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T12:53:11.226Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-05T12:51:09.907Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-05T12:51:09.288Z
U1: IDLE，末次活动 2026-10-05T11:56:34.454Z
U2: IDLE，末次活动 2026-10-05T12:49:15.854Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T12:53:10.712Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_ef5974859ffeebIGRJu9QIDERH 行=session_1791204561202_6qpfd8h00 GN-004/governance/idle
  - 核=ses_ef5465176ffeAyAwQe0BzqAUax 行=session_1791204560981_w7gs8f2ic nested eureka subagent test (@eureka subagent)/delegation/idle
  - 核=ses_ef5316ea8ffe1dYMiOgXClPGcC 行=session_1791204560934_d7ohunwge 三层嵌套链第3层任务 (@general subagent)/delegation/idle
  - 核=ses_ef5318095ffeMpphUG1txQW40x 行=session_1791204560925_udccihyp2 第2层 general 嵌套委派 (@general subagent)/delegation/idle

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/760（截断 696），根 10 个，深度不可判（孤儿/环）0 个
  -  session_1791204704341_67wudfc19 核= origin=user status=idle name=未命名
  -  session_1791204695254_cb0t8wgci 核= origin=user status=idle name=未命名
  -  session_1791204686175_kh8hak7dq 核= origin=user status=idle name=未命名
  -  session_1791204680338_n8t6phlgl 核= origin=user status=idle name=未命名
  - # session_1791204561246_389iaotrg 核=ses_ef5a9f1f4ffe5k4OH7A6Q23bff origin=delegation status=idle name=F19批次0 Task0基线复核 (@general subagent)
  - # session_1791204561238_0lis71gx3 核=ses_ef59ac808ffeudIVTOiezjrKNL origin=delegation status=idle name=F18-A4 E4纯函数聚合接线 (@general subagent)
  - # session_1791204561230_dk76euiki 核=ses_ef5a104eeffeuuBehHwHfnkfIe origin=delegation status=idle name=F20-E3 工具面静态对账 (@general subagent)
  - # session_1791204561222_xc62elth5 核=ses_ef59b3befffeGWfs5yeWxu7Ifk origin=delegation status=idle name=F18-A1 删除死按钮 (@general subagent)
  - # session_1791204561212_jdhq1mryq 核=ses_ef594e6d1ffe1207ha3QVqUFiO origin=delegation status=idle name=F21 E4 调研：多开产品内入口 (@general subagent)
  - # session_1791204561202_6qpfd8h00 核=ses_ef5974859ffeebIGRJu9QIDERH origin=governance status=idle name=GN-004
  - # session_1791204561193_577gwauao 核=ses_ef593b152ffe9ujA8PrcQirhoH origin=delegation status=idle name=F17 Task2 E1图景骨架 (@general subagent)
  - # session_1791204561183_wrj1yrhqd 核=ses_ef589d39fffe3XQCcrC44732ku origin=delegation status=idle name=F21 E5 调研：自迭代模式入口 (@general subagent)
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
异常条目: 24
  - [orphan] parent_not_in_nodes: parentId=session_1791204560578_tm46zr64k 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791204560427_583czyuek 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791204560578_tm46zr64k 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791204560408_vei4ozf7a 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791204560578_tm46zr64k 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791204560427_583czyuek 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791204560408_vei4ozf7a 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791204560309_5ilab39fd 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791204560578_tm46zr64k 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791204560408_vei4ozf7a 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 1 条，seq 游标 0，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 0 / 聚合 0（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 503ms
核 KRL: ACTIVE，就绪耗时 503ms
桥 BRG: IDLE，就绪耗时 503ms
渲 RND: ACTIVE，就绪耗时 503ms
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
