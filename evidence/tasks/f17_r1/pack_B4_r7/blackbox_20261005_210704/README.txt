eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T13:07:04.148Z
主进程 uptime: 00:09:17
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=812ms，T_path_ok=1500ms，判定时刻 2026-10-05T13:07:04.148Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T13:07:03.842Z（reportAge=306ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 812ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 338 次，最长 1134ms，p50=313ms p99=1105ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T13:00:19.256Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=7 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T13:07:03.840Z
链位 2 核 KRL: ACTIVE，末次应答 68ms，asOf 2026-10-05T13:07:03.840Z
链位 3 桥 BRG: IDLE，末次应答 114ms，asOf 2026-10-05T13:07:03.840Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T13:07:03.840Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T13:07:03.840Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T13:07:03.840Z
核 KRL: ACTIVE，末次应答 68ms，asOf 2026-10-05T13:07:03.840Z
桥 BRG: IDLE，末次应答 114ms，asOf 2026-10-05T13:07:03.840Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T13:07:03.840Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T13:07:03.840Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 2ms，asOf 2026-10-05T13:00:08.478Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-05T13:00:07.825Z
U1: IDLE，末次活动 2026-10-05T11:56:34.454Z
U2: IDLE，末次活动 2026-10-05T12:58:08.298Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T13:07:03.842Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_ef3d5f5f4ffeIvpIiJMfmxsMsE 行=session_1791205449446_g2zv28qdl 统计 modules 目录顶层 .py 文件数/delegation/succeeded
  - 核=ses_ef5974859ffeebIGRJu9QIDERH 行=session_1791205094031_5n063alr4 GN-004/governance/idle
  - 核=ses_ef5465176ffeAyAwQe0BzqAUax 行=session_1791205093706_0wfckrw4r nested eureka subagent test (@eureka subagent)/delegation/idle
  - 核=ses_ef5316ea8ffe1dYMiOgXClPGcC 行=session_1791205093634_qkj20mxd9 三层嵌套链第3层任务 (@general subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef3d70151ffeeDwflw8ykdapna#1 ses=ses_ef3d70151ffeeDwflw8ykdapna admitted=1791205380361 送模型=1791205380566 差=205ms step=1 首工具=null end=1791205390540(stop)
  - ses_ef3d70151ffeeDwflw8ykdapna#2 ses=ses_ef3d70151ffeeDwflw8ykdapna admitted=1791205413519 送模型=1791205413802 差=283ms step=1 首工具=null end=1791205422554(stop)
  - ses_ef3d70151ffeeDwflw8ykdapna#3 ses=ses_ef3d70151ffeeDwflw8ykdapna admitted=1791205442231 送模型=1791205442493 差=262ms step=2 首工具=1791205449363 end=1791205457471(stop)
  - ses_ef3d5f5f4ffeIvpIiJMfmxsMsE#4 ses=ses_ef3d5f5f4ffeIvpIiJMfmxsMsE admitted=1791205449948 送模型=1791205450368 差=420ms step=2 首工具=1791205452227 end=1791205453490(stop)
  - ses_ef3d70151ffeeDwflw8ykdapna#5 ses=ses_ef3d70151ffeeDwflw8ykdapna admitted=1791205485236 送模型=1791205485392 差=156ms step=1 首工具=null end=1791205495529(stop)
  - ses_ef3d70151ffeeDwflw8ykdapna#6 ses=ses_ef3d70151ffeeDwflw8ykdapna admitted=1791205520698 送模型=1791205520962 差=264ms step=1 首工具=null end=1791205531440(stop)
  - ses_ef3d70151ffeeDwflw8ykdapna#7 ses=ses_ef3d70151ffeeDwflw8ykdapna admitted=1791205562305 送模型=1791205562598 差=293ms step=1 首工具=null end=1791205572931(stop)
  - ses_ef3d70151ffeeDwflw8ykdapna#8 ses=ses_ef3d70151ffeeDwflw8ykdapna admitted=1791205599448 送模型=1791205599738 差=290ms step=1 首工具=null end=1791205608989(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/765（截断 701），根 14 个，深度不可判（孤儿/环）0 个
  -  session_1791205361767_uhkrk7vg5 核=ses_ef3d70151ffeeDwflw8ykdapna origin=user status=idle name=未命名
  - # session_1791205449446_g2zv28qdl 核=ses_ef3d5f5f4ffeIvpIiJMfmxsMsE origin=delegation status=succeeded name=统计 modules 目录顶层 .py 文件数
  -  session_1791205352652_u8z3sine7 核= origin=user status=idle name=未命名
  -  session_1791205343538_0c6ta5i0d 核= origin=user status=idle name=未命名
  -  session_1791205338435_5bircynwi 核= origin=user status=idle name=未命名
  -  session_1791205250266_j7tclkhq6 核= origin=user status=idle name=未命名
  -  session_1791205241101_ckbewuttq 核= origin=user status=idle name=未命名
  -  session_1791205231618_m1049xdcv 核= origin=user status=idle name=未命名
  -  session_1791205224872_hja9l6anz 核= origin=user status=idle name=未命名
  - # session_1791205094070_zymjvljlb 核=ses_ef59b3befffeGWfs5yeWxu7Ifk origin=delegation status=idle name=F18-A1 删除死按钮 (@general subagent)
  - # session_1791205094051_29pwlmxdi 核=ses_ef594e6d1ffe1207ha3QVqUFiO origin=delegation status=idle name=F21 E4 调研：多开产品内入口 (@general subagent)
  - # session_1791205094031_5n063alr4 核=ses_ef5974859ffeebIGRJu9QIDERH origin=governance status=idle name=GN-004
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 18 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef3d70151ffeeDwflw8ykdapna [kernel] idle→busy @1791205485392（session.status）
  - ses_ef3d70151ffeeDwflw8ykdapna [kernel] busy→idle @1791205495875（session.status）
  - ses_ef3d70151ffeeDwflw8ykdapna [kernel] idle→busy @1791205520962（session.status）
  - ses_ef3d70151ffeeDwflw8ykdapna [kernel] busy→idle @1791205531780（session.status）
  - ses_ef3d70151ffeeDwflw8ykdapna [kernel] idle→busy @1791205562598（session.status）
  - ses_ef3d70151ffeeDwflw8ykdapna [kernel] busy→idle @1791205573274（session.status）
  - ses_ef3d70151ffeeDwflw8ykdapna [kernel] idle→busy @1791205599738（session.status）
  - ses_ef3d70151ffeeDwflw8ykdapna [kernel] busy→idle @1791205609370（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=598 p50=735 p99=735 max=735 B
  - message.updated: n=56 min=365 p50=571 p99=648 max=648 B
  - session.next.text.started: n=16 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=28 min=598 p50=673 p99=889 max=889 B
  - session.status: n=44 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=18 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=10 min=243 p50=243 p99=243 max=243 B
事件总数 889
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=79ms p95=79ms max=79ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 20
  - [orphan] parent_not_in_nodes: parentId=session_1791205092740_z1ddl6v0e 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791205092909_zgiai0ar6 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791205092740_z1ddl6v0e 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791205092937_rvdonn024 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791205092909_zgiai0ar6 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791205092756_hcwk0rc2a 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791205092740_z1ddl6v0e 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791205092909_zgiai0ar6 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791205092756_hcwk0rc2a 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791205092740_z1ddl6v0e 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 138 条，seq 游标 204，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 102 / 聚合 690（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 514ms
核 KRL: ACTIVE，就绪耗时 514ms
桥 BRG: IDLE，就绪耗时 514ms
渲 RND: ACTIVE，就绪耗时 514ms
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
