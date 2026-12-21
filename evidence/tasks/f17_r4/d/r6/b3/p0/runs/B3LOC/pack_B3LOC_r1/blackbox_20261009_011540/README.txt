eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T17:15:40.685Z
实例标识: B3LOC（mode=dev，offset=0）
主进程 uptime: 00:05:04
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b08b399b709f0f720b1906ae82abc770

链与链线
--------
链线形态: continuous（PULSE AGE=932ms，T_path_ok=1500ms，判定时刻 2026-10-08T17:15:40.685Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T17:15:39.384Z（reportAge=1301ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 932ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 149 次，最长 575ms，p50=149ms p99=539ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T17:12:36.501Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=1 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T17:15:39.383Z
链位 2 核 KRL: ACTIVE，末次应答 297ms，asOf 2026-10-08T17:15:39.383Z
链位 3 桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-08T17:15:39.383Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T17:15:39.383Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T17:15:39.383Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T17:15:39.383Z
核 KRL: ACTIVE，末次应答 297ms，asOf 2026-10-08T17:15:39.383Z
桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-08T17:15:39.383Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T17:15:39.383Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T17:15:39.383Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-08T17:12:29.991Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T17:12:29.178Z
U1: IDLE，末次活动 2026-10-08T17:10:22.021Z
U2: IDLE，末次活动 2026-10-08T17:10:59.381Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T17:15:39.384Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 8 条，采样口径=recent_main_fallback
  - 核=ses_ee46c9511ffeE4CjF8LMitLRAz 行=session_1791479552803_hv2pv9t8q 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee46c848fffarkthDMDrBjnFoB 行=session_1791479552782_066s3a2zu GN-004/governance/idle
  - 核=ses_ee46c9bc2ffe8KDxKMt8s3QzOV 行=session_1791479552791_012ujmu26 f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee46c9755ffeZotsYj6YeWRSK4 行=session_1791479552811_an3dnajzb f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee45bcd4effeAIEUz4w4DV2FcZ 行=session_1791479552737_q7htbw7qv 执行任务U受控阻塞测试 (@eureka subagent)/delegation/idle
  - 核=ses_ee45bcddbffeW0mi5Kxfad4w7T 行=session_1791479552707_ibce1hspa f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee45bc18dffe73NxCtEJ0T8Zp7 行=session_1791479552717_cutyr0w7m GN-004/governance/idle
  - 核=ses_ee45bd3a0ffecul0a1O70t72F7 行=session_1791479552726_2fe8kf5av f20b63-nest-a (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 1 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee37d06e5ffeDd92szKMSMPiVP#1 ses=ses_ee37d06e5ffeDd92szKMSMPiVP admitted=1791479713374 送模型=1791479713405 差=31ms step=1 首工具=null end=1791479727641(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/764（截断 700），根 29 个，深度不可判（孤儿/环）0 个
  -  session_1791479695181_vrkiazeu7 核=ses_ee37d06e5ffeDd92szKMSMPiVP origin=user status=idle name=未命名
  -  session_1791479686045_8kv0mvt45 核= origin=user status=idle name=未命名
  -  session_1791479676970_awogszyub 核= origin=user status=idle name=未命名
  -  session_1791479671870_4ynayuh0t 核= origin=user status=idle name=未命名
  -  session_1791479584363_ijkv733mx 核= origin=user status=idle name=未命名
  -  session_1791479575265_8koxi6rn1 核= origin=user status=idle name=未命名
  -  session_1791479566189_v1yu2jee5 核= origin=user status=idle name=未命名
  -  session_1791479560517_5ieqluwft 核= origin=user status=idle name=未命名
  -  session_1791479552819_qk5w8mgg4 核=ses_ee46dc592ffe9To4vI167rYbW4 origin=governance status=idle name=GN-004
  - # session_1791479552811_an3dnajzb 核=ses_ee46c9755ffeZotsYj6YeWRSK4 origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - ## session_1791479552803_hv2pv9t8q 核=ses_ee46c9511ffeE4CjF8LMitLRAz origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791479552791_012ujmu26 核=ses_ee46c9bc2ffe8KDxKMt8s3QzOV origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 2 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee37d06e5ffeDd92szKMSMPiVP [kernel] null→busy @1791479713405（session.status）
  - ses_ee37d06e5ffeDd92szKMSMPiVP [kernel] busy→idle @1791479727661（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=616 p50=616 p99=616 max=616 B
  - message.updated: n=6 min=365 p50=571 p99=644 max=644 B
  - session.next.text.started: n=2 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=4 min=616 p50=680 p99=691 max=691 B
  - session.status: n=5 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=2 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=1 min=243 p50=243 p99=243 max=243 B
事件总数 2326
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 2
  - [orphan] parent_not_in_nodes: parentId=session_1791479552305_pydoy6wro 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791479552305_pydoy6wro 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 140 条，seq 游标 146，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 12 / 聚合 2301（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 504ms
核 KRL: ACTIVE，就绪耗时 504ms
桥 BRG: IDLE，就绪耗时 504ms
渲 RND: ACTIVE，就绪耗时 504ms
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
