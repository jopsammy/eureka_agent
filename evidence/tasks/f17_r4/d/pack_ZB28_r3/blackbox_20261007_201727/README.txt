eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T12:17:27.674Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:04:41
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=716ms，T_path_ok=1500ms，判定时刻 2026-10-07T12:17:27.674Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T12:17:26.839Z（reportAge=835ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 716ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 171 次，最长 153ms，p50=76ms p99=148ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T12:14:59.966Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=3 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T12:17:27.466Z
链位 2 核 KRL: ACTIVE，末次应答 8ms，asOf 2026-10-07T12:17:27.466Z
链位 3 桥 BRG: IDLE，末次应答 4ms，asOf 2026-10-07T12:17:27.466Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T12:17:27.466Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T12:17:27.466Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T12:17:27.466Z
核 KRL: ACTIVE，末次应答 8ms，asOf 2026-10-07T12:17:27.466Z
桥 BRG: IDLE，末次应答 4ms，asOf 2026-10-07T12:17:27.466Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T12:17:27.466Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T12:17:27.466Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 0ms，asOf 2026-10-07T12:14:56.131Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T12:14:55.740Z
U1: IDLE，末次活动 2026-10-07T08:12:57.953Z
U2: IDLE，末次活动 2026-10-07T12:10:47.554Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T12:17:26.839Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_ee9b45887ffe5MY5KsaipSbzAm 行=session_1791375420124_w31d72ks5 统计 modules 目录 py 文件数/delegation/succeeded
  - 核=ses_eeaeacd53ffeXzDD2AkfL215X9 行=session_1791375298028_vnaq52jrh Execute task U (@eureka subagent)/delegation/idle
  - 核=ses_eeae60be9ffeYYj8pjwbaM1Wfz 行=session_1791375297979_c6065v80g 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_eeae61d22ffe2jEyo0qs6wE2XD 行=session_1791375297959_bvqt052pf f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_eeae30269ffexv36xweMhTI4fj 行=session_1791375297966_i9onawi4d GN-004/governance/idle
  - 核=ses_eeae61bc7ffeaospBs0dTAaHOZ 行=session_1791375297996_ybzdunaoa f20b63-sleep-b (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 4 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee9b4e0caffeqG6tM932RLWIhz#1 ses=ses_ee9b4e0caffeqG6tM932RLWIhz admitted=1791375386100 送模型=1791375386110 差=10ms step=null 首工具=null end=进行中
  - ses_ee9b4e0caffeqG6tM932RLWIhz#2 ses=ses_ee9b4e0caffeqG6tM932RLWIhz admitted=1791375400647 送模型=1791375400784 差=137ms step=1 首工具=null end=1791375403493(stop)
  - ses_ee9b4e0caffeqG6tM932RLWIhz#3 ses=ses_ee9b4e0caffeqG6tM932RLWIhz admitted=1791375416697 送模型=1791375416860 差=163ms step=2 首工具=1791375425684 end=1791375433551(stop)
  - ses_ee9b45887ffe5MY5KsaipSbzAm#4 ses=ses_ee9b45887ffe5MY5KsaipSbzAm admitted=1791375425795 送模型=1791375425881 差=86ms step=2 首工具=1791375426965 end=1791375428594(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/757（截断 693），根 27 个，深度不可判（孤儿/环）0 个
  -  session_1791375303118_8urynr3as 核=ses_ee9b4e0caffeqG6tM932RLWIhz origin=user status=idle name=未命名
  - # session_1791375420124_w31d72ks5 核=ses_ee9b45887ffe5MY5KsaipSbzAm origin=delegation status=succeeded name=统计 modules 目录 py 文件数
  - # session_1791375298034_fvbzthd08 核=ses_eeaeacf65ffeh1OtcJiysn2rAR origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - ## session_1791375298028_vnaq52jrh 核=ses_eeaeacd53ffeXzDD2AkfL215X9 origin=delegation status=idle name=Execute task U (@eureka subagent)
  -  session_1791375298023_74cu5038s 核=ses_eeaeaa4e7ffezbu1cv9jLb7J2k origin=user status=idle name=写入 S2:步4 状态锚点 JSON 文件
  - # session_1791375298016_pfm2o9zx8 核=ses_eeae9578dffesMpyVh8s6LxdMV origin=delegation status=idle name=统计modules目录py文件数 (@explore subagent)
  - # session_1791375298009_axp6atwq7 核=ses_eeae7d038ffe9Vj9CjoFQ94UaH origin=delegation status=idle name=统计modules目录py文件数 (@explore subagent)
  - # session_1791375298003_41k1l1x4a 核=ses_eeaead594ffev9T486S7m8pr58 origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791375297996_ybzdunaoa 核=ses_eeae61bc7ffeaospBs0dTAaHOZ origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - # session_1791375297959_bvqt052pf 核=ses_eeae61d22ffe2jEyo0qs6wE2XD origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791375297966_i9onawi4d 核=ses_eeae30269ffexv36xweMhTI4fj origin=governance status=idle name=GN-004
  -  session_1791375297984_fc2rgt5wj 核=ses_eeae65277ffeBndEgLzEeVwBEv origin=user status=idle name=F20B63 两步 eureka 子代理任务执行
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 10 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee9b4e0caffeqG6tM932RLWIhz [kernel] idle→busy @1791375400784（session.status）
  - ses_ee9b4e0caffeqG6tM932RLWIhz [kernel] busy→idle @1791375403503（session.status）
  - ses_ee9b4e0caffeqG6tM932RLWIhz [kernel] idle→busy @1791375416860（session.status）
  - ses_ee9b45887ffe5MY5KsaipSbzAm [lifecycle] null→spawned @1791375425704（subagent-start）
  - ses_ee9b45887ffe5MY5KsaipSbzAm [kernel] null→busy @1791375425881（session.status）
  - ses_ee9b45887ffe5MY5KsaipSbzAm [lifecycle] spawned→finished @1791375428777（subagent-finish）
  - ses_ee9b45887ffe5MY5KsaipSbzAm [kernel] busy→idle @1791375428791（session.status）
  - ses_ee9b4e0caffeqG6tM932RLWIhz [kernel] busy→idle @1791375433682（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=3 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=613 p50=624 p99=624 max=624 B
  - message.updated: n=27 min=365 p50=571 p99=649 max=649 B
  - session.next.text.started: n=7 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=13 min=613 p50=681 p99=780 max=780 B
  - session.status: n=22 min=141 p50=141 p99=141 max=141 B
  - session.error: n=2 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=8 min=133 p50=133 p99=133 max=133 B
事件总数 800
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=20ms p95=20ms max=20ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 199 条，seq 游标 318，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 138 / 聚合 591（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 534ms
核 KRL: FAILED，就绪耗时 534ms
桥 BRG: IDLE，就绪耗时 534ms
渲 RND: ACTIVE，就绪耗时 534ms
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
