eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T18:18:24.311Z
主进程 uptime: 00:03:55
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=508ms，T_path_ok=1500ms，判定时刻 2026-10-05T18:18:24.311Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T18:18:23.649Z（reportAge=662ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 508ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 41 次，最长 478ms，p50=102ms p99=478ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T18:16:44.809Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=1 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T18:18:24.204Z
链位 2 核 KRL: ACTIVE，末次应答 9ms，asOf 2026-10-05T18:18:24.204Z
链位 3 桥 BRG: ACTIVE，末次应答 48ms，asOf 2026-10-05T18:18:24.204Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T18:18:24.204Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T18:18:24.204Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T18:18:24.204Z
核 KRL: ACTIVE，末次应答 9ms，asOf 2026-10-05T18:18:24.204Z
桥 BRG: ACTIVE，末次应答 48ms，asOf 2026-10-05T18:18:24.204Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T18:18:24.204Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T18:18:24.204Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-05T18:16:40.872Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-05T18:16:40.396Z
U1: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T18:18:23.649Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=15788s
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_efd0d9d85ffeyyxFigvobzRoRP 行=session_1791224092389_m4kbi0lzr Homura/governance/idle
  - 核=ses_efd0d33afffebIGtweMUz6I6o7 行=session_1791224092365_1zohczt4k GN-004/governance/idle
  - 核=ses_efd0998c6ffejFhbiAfzNoFeDm 行=session_1791224092329_qxzk0vcpd GN-004/governance/idle
  - 核=ses_efd062b77ffeUE1DOx7dClKsdb 行=session_1791224092295_7s4vzly7e GN-004/governance/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 2 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef2b6d352ffeHtXuJOZGWGeGro#1 ses=ses_ef2b6d352ffeHtXuJOZGWGeGro admitted=1791224261886 送模型=1791224261936 差=50ms step=2 首工具=1791224264028 end=1791224275846(stop)
  - ses_ef2b66198ffeI0HvvqcpgryVZw#2 ses=ses_ef2b66198ffeI0HvvqcpgryVZw admitted=1791224293829 送模型=1791224294155 差=326ms step=1 首工具=null end=1791224298009(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/757（截断 693），根 28 个，深度不可判（孤儿/环）0 个
  -  session_1791224209438_z3s9u97bd 核=ses_ef2b66198ffeI0HvvqcpgryVZw origin=user status=idle name=未命名
  -  session_1791224261820_ia2f1xrus 核=ses_ef2b6d352ffeHtXuJOZGWGeGro origin=user status=idle name=New session - 2026-10-05T18:17:41.805Z
  - # session_1791224092389_m4kbi0lzr 核=ses_efd0d9d85ffeyyxFigvobzRoRP origin=governance status=idle name=Homura
  -  session_1791224092381_yro9vapam 核=ses_efd0d3772ffezBQoQz0RPA6cdL origin=user status=idle name=New session - 2026-10-03T18:07:07.917Z
  -  session_1791224092373_l6smcflv3 核=ses_efd0d9dcfffeEuofInH7rlY32U origin=user status=idle name=治理回传 anchor 执行失败：目标文件不存在（itest-anchor-905cc824）
  - # session_1791224092365_1zohczt4k 核=ses_efd0d33afffebIGtweMUz6I6o7 origin=governance status=idle name=GN-004
  -  session_1791224092352_lqzpngd9d 核=ses_efd09d711ffeuaX0bjWnRuhK6J origin=user status=idle name=New session - 2026-10-03T18:10:49.198Z
  -  session_1791224092346_ensbvu1c2 核=ses_efd09aff0ffeZM7uJ98UMZi3p5 origin=user status=idle name=New session - 2026-10-03T18:10:59.215Z
  -  session_1791224092337_7akbqnovy 核=ses_efd0d3778ffeFiDPTXLeVVaIwi origin=user status=idle name=GN-004独立验证完成：SOFT_BLOCK
  - # session_1791224092329_qxzk0vcpd 核=ses_efd0998c6ffejFhbiAfzNoFeDm origin=governance status=idle name=GN-004
  -  session_1791224092321_um2phrpgo 核=ses_efd06dc6dffeRaJ9fXvIdXOi0S origin=user status=idle name=记住暗语 f13-b2-marker-7c4a
  -  session_1791224092315_c4fdomu1o 核=ses_efd0998e4ffey2RceJcGPUKs1E origin=user status=idle name=GN-004 独立验证警示放行结论（itest-gn004-d763d59a）
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 4 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef2b6d352ffeHtXuJOZGWGeGro [kernel] null→busy @1791224261936（session.status）
  - ses_ef2b6d352ffeHtXuJOZGWGeGro [kernel] busy→idle @1791224276049（session.status）
  - ses_ef2b66198ffeI0HvvqcpgryVZw [kernel] null→busy @1791224294155（session.status）
  - ses_ef2b66198ffeI0HvvqcpgryVZw [kernel] busy→idle @1791224298259（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=546 p50=611 p99=611 max=611 B
  - session.updated: n=10 min=611 p50=688 p99=702 max=702 B
  - message.updated: n=16 min=365 p50=571 p99=648 max=648 B
  - session.next.text.started: n=4 min=225 p50=225 p99=225 max=225 B
  - session.status: n=12 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=5 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=3 min=243 p50=243 p99=243 max=243 B
事件总数 403
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 9
  - [orphan] parent_not_in_nodes: parentId=session_1791224091822_ws6sk69wf 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791224091822_ws6sk69wf 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791224091822_ws6sk69wf 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791224091830_y8r772y6c 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791224091830_y8r772y6c 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791224091830_y8r772y6c 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 65 条，seq 游标 84，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 31 / 聚合 340（使 seq 洞可解释）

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
