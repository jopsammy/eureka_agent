eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T10:52:35.590Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:04:48
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=1293ms，T_path_ok=1500ms，判定时刻 2026-10-07T10:52:35.590Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T10:52:35.182Z（reportAge=408ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1293ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 145 次，最长 431ms，p50=78ms p99=232ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T10:50:00.855Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=3 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T10:52:35.180Z
链位 2 核 KRL: ACTIVE，末次应答 7ms，asOf 2026-10-07T10:52:35.180Z
链位 3 桥 BRG: IDLE，末次应答 65ms，asOf 2026-10-07T10:52:35.180Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T10:52:35.180Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T10:52:35.180Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T10:52:35.180Z
核 KRL: ACTIVE，末次应答 7ms，asOf 2026-10-07T10:52:35.180Z
桥 BRG: IDLE，末次应答 65ms，asOf 2026-10-07T10:52:35.180Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T10:52:35.180Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T10:52:35.180Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-07T10:49:57.104Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T10:49:56.399Z
U1: IDLE，末次活动 2026-10-07T08:12:57.953Z
U2: IDLE，末次活动 2026-10-07T10:38:25.771Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T10:52:35.182Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_eea022356ffegbzv4TtKkGzMMj 行=session_1791370321470_cnbhrqlyk Count .py files non-recursive/delegation/succeeded
  - 核=ses_eeaffb21fffeYpudqiN5310YlC 行=session_1791370199032_sl0lb5gdq F20B63-NEST sleep task (@eureka subagent)/delegation/idle
  - 核=ses_eeafdd388ffeacEy1Q2oiRDihK 行=session_1791370199017_hbr2l5mud GN-004/governance/idle
  - 核=ses_eeaffbdaeffep63JISIGtkyGA4 行=session_1791370199024_2jux99mjl f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_eeaffbc0affeMy5LuTGDwgOqe5 行=session_1791370199038_eszucmez6 f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_eeafa998dffeR22py63lXcOFB6 行=session_1791370198992_8z22g4fvc Execute sleep command (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 4 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eea02aea2ffesqrd1gAga14NaT#1 ses=ses_eea02aea2ffesqrd1gAga14NaT admitted=1791370287102 送模型=1791370287112 差=10ms step=null 首工具=null end=进行中
  - ses_eea02aea2ffesqrd1gAga14NaT#2 ses=ses_eea02aea2ffesqrd1gAga14NaT admitted=1791370301696 送模型=1791370301840 差=144ms step=1 首工具=null end=1791370304599(stop)
  - ses_eea02aea2ffesqrd1gAga14NaT#3 ses=ses_eea02aea2ffesqrd1gAga14NaT admitted=1791370318054 送模型=1791370318172 差=118ms step=2 首工具=1791370327084 end=1791370340952(stop)
  - ses_eea022356ffegbzv4TtKkGzMMj#4 ses=ses_eea022356ffegbzv4TtKkGzMMj admitted=1791370327224 送模型=1791370327316 差=92ms step=4 首工具=1791370330569 end=1791370338664(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/757（截断 693），根 26 个，深度不可判（孤儿/环）0 个
  -  session_1791370204105_jxh6q5082 核=ses_eea02aea2ffesqrd1gAga14NaT origin=user status=idle name=未命名
  - # session_1791370321470_cnbhrqlyk 核=ses_eea022356ffegbzv4TtKkGzMMj origin=delegation status=succeeded name=Count .py files non-recursive
  - # session_1791370199038_eszucmez6 核=ses_eeaffbc0affeMy5LuTGDwgOqe5 origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - ## session_1791370199032_sl0lb5gdq 核=ses_eeaffb21fffeYpudqiN5310YlC origin=delegation status=idle name=F20B63-NEST sleep task (@eureka subagent)
  - # session_1791370199024_2jux99mjl 核=ses_eeaffbdaeffep63JISIGtkyGA4 origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791370199017_hbr2l5mud 核=ses_eeafdd388ffeacEy1Q2oiRDihK origin=governance status=idle name=GN-004
  -  session_1791370199011_kzn39zhdt 核=ses_eeaffd316ffeHKenX0ipvbd9Ug origin=user status=idle name=两步后台任务执行 f20b63r1353692
  -  session_1791370199005_ou2c3rld1 核=ses_eeafb5f27ffeZyfn5Eu0Jatglt origin=user status=idle name=并行打开三个终端测试显示效果
  - # session_1791370198999_t8ssx99i4 核=ses_eeafaa39cffewnJ7Mik8Q1Fz03 origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - ## session_1791370198992_8z22g4fvc 核=ses_eeafa998dffeR22py63lXcOFB6 origin=delegation status=idle name=Execute sleep command (@eureka subagent)
  - # session_1791370198986_cuu3mdt7d 核=ses_eeafaa4fcffeI6yUgEAu8gvlqq origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  -  session_1791370198980_87qpzqk2x 核=ses_eeaf586b2ffecHCDttyJzhzpi6 origin=user status=idle name=并行打开三个终端测试显示效果
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 10 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eea02aea2ffesqrd1gAga14NaT [kernel] idle→busy @1791370301840（session.status）
  - ses_eea02aea2ffesqrd1gAga14NaT [kernel] busy→idle @1791370304608（session.status）
  - ses_eea02aea2ffesqrd1gAga14NaT [kernel] idle→busy @1791370318172（session.status）
  - ses_eea022356ffegbzv4TtKkGzMMj [lifecycle] null→spawned @1791370327105（subagent-start）
  - ses_eea022356ffegbzv4TtKkGzMMj [kernel] null→busy @1791370327316（session.status）
  - ses_eea022356ffegbzv4TtKkGzMMj [lifecycle] spawned→finished @1791370338767（subagent-finish）
  - ses_eea022356ffegbzv4TtKkGzMMj [kernel] busy→idle @1791370338782（session.status）
  - ses_eea02aea2ffesqrd1gAga14NaT [kernel] busy→idle @1791370341045（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=3 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=614 p50=622 p99=622 max=622 B
  - message.updated: n=35 min=365 p50=573 p99=650 max=650 B
  - session.next.text.started: n=7 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=15 min=614 p50=682 p99=781 max=781 B
  - session.status: n=26 min=141 p50=141 p99=141 max=141 B
  - session.error: n=2 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=10 min=133 p50=133 p99=133 max=133 B
事件总数 994
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=21ms p95=21ms max=21ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 4
  - [orphan] parent_not_in_nodes: parentId=session_1791370198609_k4e6t8dy7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791370198609_k4e6t8dy7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791370198596_0g4a0adom 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791370198596_0g4a0adom 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 344，首行 seq 17，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 150 / 聚合 755（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 501ms
核 KRL: FAILED，就绪耗时 501ms
桥 BRG: IDLE，就绪耗时 501ms
渲 RND: ACTIVE，就绪耗时 501ms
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
