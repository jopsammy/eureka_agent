eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T09:39:02.046Z
主进程 uptime: 00:04:13
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=521ms，T_path_ok=1500ms，判定时刻 2026-10-05T09:39:02.046Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T09:39:01.266Z（reportAge=780ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 521ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 40 次，最长 702ms，p50=151ms p99=702ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T09:37:20.732Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T09:39:01.781Z
链位 2 核 KRL: ACTIVE，末次应答 27ms，asOf 2026-10-05T09:39:01.781Z
链位 3 桥 BRG: IDLE，末次应答 32ms，asOf 2026-10-05T09:39:01.781Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T09:39:01.781Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T09:39:01.781Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T09:39:01.781Z
核 KRL: ACTIVE，末次应答 27ms，asOf 2026-10-05T09:39:01.781Z
桥 BRG: IDLE，末次应答 32ms，asOf 2026-10-05T09:39:01.781Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T09:39:01.781Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T09:39:01.781Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 2ms，asOf 2026-10-05T09:37:11.765Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-05T09:37:11.137Z
U1: IDLE，末次活动 2026-10-05T09:07:44.815Z
U2: IDLE，末次活动 2026-10-05T09:37:01.772Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T09:39:01.266Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 9 条，采样口径=recent_main_fallback
  - 核=ses_ef5cd8d69ffeQ4NOXiLcQlw9LR 行=session_1791192916392_rfnmx6iby GN-004/governance/idle
  - 核=ses_ef5d9021bffeYFkHFpgg3NGWBk 行=session_1791192916407_a16vwu5dp GN-004/governance/idle
  - 核=ses_ef5f887d5ffeeZ2RBXBlrDSg0H 行=session_1791192916421_jktvvivqu playwright 攻坚：打通 dev 活测手法 (@general subagent)/delegation/idle
  - 核=ses_ef7807c2bffevKzluc0hSWK9cG 行=session_1791192916474_kq49dat0o GN-004/governance/idle
  - 核=ses_ef7a9fa82ffeJgfLTiH0kSdpWQ 行=session_1791192916487_08bnuqhs0 F16-E5 渲染层对抗用例集 (@general subagent)/delegation/idle
  - 核=ses_ef78a96c6ffeR8OClSsncZHTDF 行=session_1791192916377_8mznk518w GN-004/governance/idle
  - 核=ses_ef5974859ffeebIGRJu9QIDERH 行=session_1791192916181_3vbojk5lo GN-004/governance/idle
  - 核=ses_ef769872cffe1HildnJ5WbgRDG 行=session_1791192916460_vp2yt7ajz GN-004/governance/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 1 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef492a821ffe4D6VDpTJJsutwW#1 ses=ses_ef492a821ffe4D6VDpTJJsutwW admitted=1791193082049 送模型=1791193082522 差=473ms step=2 首工具=1791193098815 end=1791193101153(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/760（截断 696），根 13 个，深度不可判（孤儿/环）0 个
  -  session_1791193077924_qi8jnkmkv 核=ses_ef492a821ffe4D6VDpTJJsutwW origin=user status=idle name=New session - 2026-10-05T09:37:57.726Z
  -  session_1791193061900_we6ns4x94 核= origin=user status=idle name=未命名
  -  session_1791193056772_9q37dlv6z 核= origin=user status=idle name=未命名
  -  session_1791193050887_tesv6rum7 核= origin=user status=idle name=未命名
  -  session_1791192916515_nsahqw9qn 核=ses_ef7b55e6fffep7e9YMdLSkTJvS origin=user status=idle name=trae skills 迁移到 opencode
  -  session_1791192916501_ichv90tkz 核=ses_ef7a29eeeffefQOvFf3J7df2GK origin=user status=idle name=迁移 skill 的 launch( 误报是否硬缺陷
  - # session_1791192916487_08bnuqhs0 核=ses_ef7a9fa82ffeJgfLTiH0kSdpWQ origin=delegation status=idle name=F16-E5 渲染层对抗用例集 (@general subagent)
  - # session_1791192916474_kq49dat0o 核=ses_ef7807c2bffevKzluc0hSWK9cG origin=governance status=idle name=GN-004
  - # session_1791192916460_vp2yt7ajz 核=ses_ef769872cffe1HildnJ5WbgRDG origin=governance status=idle name=GN-004
  -  session_1791192916448_jg1elfwve 核=ses_ef5f195b6ffecU4HvKL04lVdR2 origin=user status=idle name=本机并发约束是否解除
  -  session_1791192916437_y0p7inkq1 核=ses_ef5f1b740ffePZlap5i3Eqes1z origin=user status=idle name=本机并发约束是否解除
  - # session_1791192916421_jktvvivqu 核=ses_ef5f887d5ffeeZ2RBXBlrDSg0H origin=delegation status=idle name=playwright 攻坚：打通 dev 活测手法 (@general subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 2 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef492a821ffe4D6VDpTJJsutwW [kernel] null→busy @1791193082522（session.status）
  - ses_ef492a821ffe4D6VDpTJJsutwW [kernel] busy→idle @1791193101655（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=600 p50=600 p99=600 max=600 B
  - message.updated: n=10 min=365 p50=571 p99=648 max=648 B
  - session.next.text.started: n=2 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=5 min=600 p50=658 p99=668 max=668 B
  - session.status: n=7 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=3 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
事件总数 145
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 37
  - [orphan] parent_not_in_nodes: parentId=session_1791192915220_9ov7ohjw3 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791192915504_w8g2k3b44 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791192915220_9ov7ohjw3 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791192915504_w8g2k3b44 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791192915504_w8g2k3b44 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791192915558_hyjynocqq 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791192915266_jvo79e919 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791192915248_18qwparh8 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791192915266_jvo79e919 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791192915504_w8g2k3b44 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 33 条，seq 游标 86，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 63 / 聚合 58（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 505ms
核 KRL: ACTIVE，就绪耗时 505ms
桥 BRG: IDLE，就绪耗时 505ms
渲 RND: ACTIVE，就绪耗时 505ms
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
