eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T07:11:47.390Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:04:01
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=510ms，T_path_ok=1500ms，判定时刻 2026-10-07T07:11:47.390Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T07:11:46.913Z（reportAge=477ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 510ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 34 次，最长 461ms，p50=114ms p99=461ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T07:10:13.092Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:11:46.912Z
链位 2 核 KRL: ACTIVE，末次应答 55ms，asOf 2026-10-07T07:11:46.912Z
链位 3 桥 BRG: IDLE，末次应答 301ms，asOf 2026-10-07T07:11:46.912Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:11:46.912Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T07:11:46.912Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:11:46.912Z
核 KRL: ACTIVE，末次应答 55ms，asOf 2026-10-07T07:11:46.912Z
桥 BRG: IDLE，末次应答 301ms，asOf 2026-10-07T07:11:46.912Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:11:46.912Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T07:11:46.912Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-07T07:10:03.694Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T07:10:03.084Z
U1: IDLE，末次活动 2026-10-07T06:56:06.308Z
U2: IDLE，末次活动 2026-10-07T07:10:03.729Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T07:11:46.913Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=148591s
委派子会话: 共 8 条，采样口径=recent_main_fallback
  - 核=ses_eee36d1a7ffeoBDpiusLmGPMhp 行=session_1791356891296_791ch1u4b f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eee36d7abfferjtvTke1FAo0df 行=session_1791356891310_n9ncexkyl f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eee36dcc0ffevshTYZkHjaJAZm 行=session_1791356891324_j2bdbx1gt f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eee190066ffepP7prpUm8DwppL 行=session_1791356891263_mg3xd5z5d b6-nat-a (@eureka subagent)/delegation/idle
  - 核=ses_eee0dc51effeVeS2AUKqhiucar 行=session_1791356891202_j5zs5ddxm b6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eee0dccb3ffeqqs4tnQwXNqykS 行=session_1791356891214_4im6t6tpl b6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eee0dd2d8ffeC2q87roWK2TYaz 行=session_1791356891226_4ugcw9skz b6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eee0d05feffem2duePTaQzKsWR 行=session_1791356891168_cyg0o8qsy b6-nat-a (@eureka subagent)/delegation/idle

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/757（截断 693），根 34 个，深度不可判（孤儿/环）0 个
  -  session_1791357025734_1lvlcx9us 核= origin=user status=idle name=未命名
  -  session_1791357019781_dejhj0f3d 核= origin=user status=idle name=未命名
  -  session_1791356891335_g2ui8ak50 核=ses_eee370ce2ffe32yaZmKCfem5eZ origin=user status=idle name=E9R3B redline probe nonce test
  - # session_1791356891324_j2bdbx1gt 核=ses_eee36dcc0ffevshTYZkHjaJAZm origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791356891310_n9ncexkyl 核=ses_eee36d7abfferjtvTke1FAo0df origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791356891296_791ch1u4b 核=ses_eee36d1a7ffeoBDpiusLmGPMhp origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791356891286_jx4qxkjfm 核=ses_eee36f7b5ffe69ornMdsAMG1Da origin=user status=idle name=三步顺序子代理任务与结果报告
  -  session_1791356891274_w3p8c8bk1 核=ses_eee2dbdb1ffem3M3sidocbqHgq origin=user status=idle name=分布式一致性模型与共识算法权衡
  - # session_1791356891263_mg3xd5z5d 核=ses_eee190066ffepP7prpUm8DwppL origin=delegation status=idle name=b6-nat-a (@eureka subagent)
  -  session_1791356891252_vxjoeuhvv 核=ses_eee191a24ffepk4yXqd8UiKOEO origin=user status=idle name=发起 eureka 后台子代理任务
  -  session_1791356891238_l0vju5g4s 核=ses_eee1613f8ffe9u9BPfC1hqgFCn origin=user status=idle name=分布式系统一致性模型与共识算法讨论
  - # session_1791356891226_4ugcw9skz 核=ses_eee0dd2d8ffeC2q87roWK2TYaz origin=delegation status=idle name=b6-bg-a (@eureka subagent)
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
异常条目: 5
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791356890540_hubxv5tfs 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791356890568_ftw9h1xmb 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 1 条，seq 游标 0，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 0 / 聚合 0（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 516ms
核 KRL: ACTIVE，就绪耗时 516ms
桥 BRG: IDLE，就绪耗时 516ms
渲 RND: ACTIVE，就绪耗时 516ms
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
