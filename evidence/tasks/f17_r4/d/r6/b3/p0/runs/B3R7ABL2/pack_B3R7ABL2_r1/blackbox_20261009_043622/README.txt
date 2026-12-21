eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T20:36:22.706Z
实例标识: B3R7ABL2（mode=dev，offset=0）
主进程 uptime: 00:03:51
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b08b399b709f0f720b1906ae82abc770

链与链线
--------
链线形态: continuous（PULSE AGE=512ms，T_path_ok=1500ms，判定时刻 2026-10-08T20:36:22.706Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T20:36:22.135Z（reportAge=571ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 512ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 138 次，最长 526ms，p50=88ms p99=305ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T20:34:21.460Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=1 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T20:36:22.643Z
链位 2 核 KRL: ACTIVE，末次应答 7ms，asOf 2026-10-08T20:36:22.134Z
链位 3 桥 BRG: ACTIVE，末次应答 44ms，asOf 2026-10-08T20:36:22.643Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T20:36:22.643Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T20:36:22.134Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T20:36:22.643Z
核 KRL: ACTIVE，末次应答 7ms，asOf 2026-10-08T20:36:22.134Z
桥 BRG: ACTIVE，末次应答 44ms，asOf 2026-10-08T20:36:22.643Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T20:36:22.643Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T20:36:22.134Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-08T20:34:17.431Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T20:34:16.714Z
U1: IDLE，末次活动 2026-10-08T20:32:22.911Z
U2: IDLE，末次活动 2026-10-08T20:32:52.202Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T20:36:22.135Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 8 条，采样口径=recent_main_fallback
  - 核=ses_ee4403a93ffeZIE7a2Hm0UpbR3 行=session_1791491659437_pkj9514cu 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee4401be1ffec4HdcXP5sHlzde 行=session_1791491659414_68n7tuh84 GN-004/governance/idle
  - 核=ses_ee44044e8ffeBVf762BdSc18nS 行=session_1791491659422_y07qgf3ms f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee440465dffeeMMEl126TFNPwE 行=session_1791491659429_i3x0dj2sf f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee439dc52ffeZTgHr35lAawp7a 行=session_1791491659400_1jgagmx1d 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee439f57effenLQYiJb6xSxLDj 行=session_1791491659378_qlvy4np0x f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee439e69affeI3x370wWDi9pMw 行=session_1791491659386_hnujru0iz GN-004/governance/idle
  - 核=ses_ee439f723ffehsIio8HE8cESkw 行=session_1791491659393_iqnbazs71 f20b63-nest-a (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 1 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee2c542e5ffe0k0wkGpcYVFJcu#1 ses=ses_ee2c542e5ffe0k0wkGpcYVFJcu admitted=1791491754777 送模型=1791491754799 差=22ms step=1 首工具=null end=1791491773322(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/758（截断 694），根 26 个，深度不可判（孤儿/环）0 个
  -  session_1791491670190_pibs8pq49 核=ses_ee2c542e5ffe0k0wkGpcYVFJcu origin=user status=idle name=未命名
  -  session_1791491664291_9fjj47ms6 核= origin=user status=idle name=未命名
  -  session_1791491659455_tz86hpl32 核=ses_ee44ede3fffe18Mv4QSaAYufBK origin=user status=idle name=分布式系统一致性模型与共识算法
  -  session_1791491659449_moov72bcq 核=ses_ee448eb0affeHK6Ap1dg9vtYUf origin=user status=idle name=New session - 2026-10-08T13:32:25.718Z
  -  session_1791491659443_kgjm8ba8 核=ses_ee4450521ffe6Xe2y5YGvYvmia origin=user status=idle name=New session - 2026-10-08T13:36:41.182Z
  - ## session_1791491659437_pkj9514cu 核=ses_ee4403a93ffeZIE7a2Hm0UpbR3 origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791491659429_i3x0dj2sf 核=ses_ee440465dffeeMMEl126TFNPwE origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791491659422_y07qgf3ms 核=ses_ee44044e8ffeBVf762BdSc18nS origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - # session_1791491659414_68n7tuh84 核=ses_ee4401be1ffec4HdcXP5sHlzde origin=governance status=idle name=GN-004
  -  session_1791491659408_629ikl2ot 核=ses_ee440c845ffea2A4AjPso64P7r origin=user status=idle name=F20B63 子代理任务编排测试
  - ## session_1791491659400_1jgagmx1d 核=ses_ee439dc52ffeZTgHr35lAawp7a origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791491659393_iqnbazs71 核=ses_ee439f723ffehsIio8HE8cESkw origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 2 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee2c542e5ffe0k0wkGpcYVFJcu [kernel] null→busy @1791491754799（session.status）
  - ses_ee2c542e5ffe0k0wkGpcYVFJcu [kernel] busy→idle @1791491773323（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=612 p50=612 p99=612 max=612 B
  - message.updated: n=6 min=365 p50=571 p99=644 max=644 B
  - session.next.text.started: n=2 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=4 min=612 p50=676 p99=687 max=687 B
  - session.status: n=5 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=2 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=1 min=243 p50=243 p99=243 max=243 B
事件总数 2955
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 2
  - [orphan] parent_not_in_nodes: parentId=session_1791491658987_gfgd1dmbf 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791491658987_gfgd1dmbf 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 140 条，seq 游标 146，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 12 / 聚合 2930（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 511ms
核 KRL: ACTIVE，就绪耗时 511ms
桥 BRG: IDLE，就绪耗时 511ms
渲 RND: ACTIVE，就绪耗时 511ms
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
