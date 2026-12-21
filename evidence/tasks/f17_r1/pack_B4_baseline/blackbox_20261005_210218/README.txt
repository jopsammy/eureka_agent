eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T13:02:18.308Z
主进程 uptime: 00:04:31
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=513ms，T_path_ok=1500ms，判定时刻 2026-10-05T13:02:18.308Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T13:02:17.722Z（reportAge=586ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 513ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 47 次，最长 659ms，p50=150ms p99=659ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T13:00:19.256Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T13:02:17.721Z
链位 2 核 KRL: ACTIVE，末次应答 5ms，asOf 2026-10-05T13:02:17.721Z
链位 3 桥 BRG: IDLE，末次应答 65ms，asOf 2026-10-05T13:02:17.721Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T13:02:17.721Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T13:02:17.721Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T13:02:17.721Z
核 KRL: ACTIVE，末次应答 5ms，asOf 2026-10-05T13:02:17.721Z
桥 BRG: IDLE，末次应答 65ms，asOf 2026-10-05T13:02:17.721Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T13:02:17.721Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T13:02:17.721Z，启用条件: watcher_host_enabled===true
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
M8: IDLE，末次活动 2026-10-05T13:02:17.722Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_ef5974859ffeebIGRJu9QIDERH 行=session_1791205094031_5n063alr4 GN-004/governance/idle
  - 核=ses_ef5465176ffeAyAwQe0BzqAUax 行=session_1791205093706_0wfckrw4r nested eureka subagent test (@eureka subagent)/delegation/idle
  - 核=ses_ef5316ea8ffe1dYMiOgXClPGcC 行=session_1791205093634_qkj20mxd9 三层嵌套链第3层任务 (@general subagent)/delegation/idle
  - 核=ses_ef5318095ffeMpphUG1txQW40x 行=session_1791205093621_od3zovtlv 第2层 general 嵌套委派 (@general subagent)/delegation/idle

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/760（截断 696），根 10 个，深度不可判（孤儿/环）0 个
  -  session_1791205250266_j7tclkhq6 核= origin=user status=idle name=未命名
  -  session_1791205241101_ckbewuttq 核= origin=user status=idle name=未命名
  -  session_1791205231618_m1049xdcv 核= origin=user status=idle name=未命名
  -  session_1791205224872_hja9l6anz 核= origin=user status=idle name=未命名
  - # session_1791205094070_zymjvljlb 核=ses_ef59b3befffeGWfs5yeWxu7Ifk origin=delegation status=idle name=F18-A1 删除死按钮 (@general subagent)
  - # session_1791205094051_29pwlmxdi 核=ses_ef594e6d1ffe1207ha3QVqUFiO origin=delegation status=idle name=F21 E4 调研：多开产品内入口 (@general subagent)
  - # session_1791205094031_5n063alr4 核=ses_ef5974859ffeebIGRJu9QIDERH origin=governance status=idle name=GN-004
  - # session_1791205094015_crvyi3cvy 核=ses_ef593b152ffe9ujA8PrcQirhoH origin=delegation status=idle name=F17 Task2 E1图景骨架 (@general subagent)
  - # session_1791205093994_yt856z8hf 核=ses_ef589d39fffe3XQCcrC44732ku origin=delegation status=idle name=F21 E5 调研：自迭代模式入口 (@general subagent)
  -  session_1791205093977_i21425e86 核=ses_ef78dd840ffeCwaWjWBOsyxkIr origin=user status=idle name=山鲁佐德套件task22.7与波普尔之剑
  - # session_1791205093960_y8nt6drv8 核=ses_ef57e55abffe9aaDYJdI4Ryh05 origin=governance status=idle name=GN-004
  - # session_1791205093947_ysv4tb9yp 核=ses_ef58e1edcffe0OQtcs5PEVgyYU origin=delegation status=idle name=F18-A3.2 数据源口径统一 (@general subagent)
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
异常条目: 25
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
本包事件 1 条，seq 游标 0，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 0 / 聚合 0（使 seq 洞可解释）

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
