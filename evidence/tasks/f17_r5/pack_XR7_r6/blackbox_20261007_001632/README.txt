eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T16:16:32.902Z
主进程 uptime: 00:06:46
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=2b4bf598c8862dfe5c1bbef3ed6779e3

链与链线
--------
链线形态: continuous（PULSE AGE=727ms，T_path_ok=1500ms，判定时刻 2026-10-06T16:16:32.902Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T16:16:32.142Z（reportAge=760ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 727ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 283 次，最长 489ms，p50=135ms p99=458ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T16:12:03.476Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T16:16:32.773Z
链位 2 核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-06T16:16:32.773Z
链位 3 桥 BRG: ACTIVE，末次应答 46ms，asOf 2026-10-06T16:16:32.773Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T16:16:32.773Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T16:16:32.773Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T16:16:32.773Z
核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-06T16:16:32.773Z
桥 BRG: ACTIVE，末次应答 46ms，asOf 2026-10-06T16:16:32.773Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T16:16:32.773Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T16:16:32.773Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-06T16:11:58.856Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-06T16:11:58.504Z
U1: IDLE，末次活动 2026-10-06T15:01:07.289Z
U2: IDLE，末次活动 2026-10-06T16:11:00.956Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T16:16:32.142Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=94877s
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_eef162309ffef5m8Y4uHjhi70w 行=session_1791303010677_m57hmpp8y f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eef16294affe9rYeX5kyC3JVHO 行=session_1791303010685_7vr0hm3uf f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eef163031ffe3YJOg3EV6U9F1c 行=session_1791303010692_m40kilztk f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eef0c41d5ffey8T4dj8Z90uFvN 行=session_1791303010662_t5qtc8zx2 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_eef0c4a4affebkjm1XWCY5B4Gr 行=session_1791303010651_16tbkmtua 执行任务T (@eureka subagent)/delegation/idle
  - 核=ses_eef03dc2effef8hkLdmTLgGyJJ 行=session_1791303010635_sbb0sh8rd E8 nested probe (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eee021e2dffepai0ZuIggakbSW#1 ses=ses_eee021e2dffepai0ZuIggakbSW admitted=1791303216508 送模型=1791303216714 差=206ms step=1 首工具=null end=1791303228311(stop)
  - ses_eee021e2dffepai0ZuIggakbSW#2 ses=ses_eee021e2dffepai0ZuIggakbSW admitted=1791303253480 送模型=1791303253678 差=198ms step=1 首工具=null end=1791303261791(stop)
  - ses_eee021e2dffepai0ZuIggakbSW#3 ses=ses_eee021e2dffepai0ZuIggakbSW admitted=1791303282176 送模型=1791303282375 差=199ms step=1 首工具=null end=1791303283630(stop)
  - ses_eee021e2dffepai0ZuIggakbSW#4 ses=ses_eee021e2dffepai0ZuIggakbSW admitted=1791303297871 送模型=1791303298135 差=264ms step=1 首工具=null end=进行中
  - ses_eee0a5ac4ffeIxSyaqV1Vual24#5 ses=ses_eee0a5ac4ffeIxSyaqV1Vual24 admitted=1791303298895 送模型=1791303299211 差=316ms step=1 首工具=null end=进行中
  - ses_eee089a8cffeSwjeYusa5Pi1XM#6 ses=ses_eee089a8cffeSwjeYusa5Pi1XM admitted=1791303334313 送模型=1791303334380 差=67ms step=2 首工具=1791303335318 end=1791303336842(stop)
  - ses_eee021e2dffepai0ZuIggakbSW#7 ses=ses_eee021e2dffepai0ZuIggakbSW admitted=1791303348156 送模型=1791303348444 差=288ms step=1 首工具=null end=1791303355099(stop)
  - ses_eee021e2dffepai0ZuIggakbSW#8 ses=ses_eee021e2dffepai0ZuIggakbSW admitted=1791303375163 送模型=1791303375402 差=239ms step=1 首工具=null end=1791303382448(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/756（截断 692），根 25 个，深度不可判（孤儿/环）0 个
  -  session_1791303131550_te0gsgwv7 核=ses_eee021e2dffepai0ZuIggakbSW origin=user status=idle name=未命名
  - # session_1791303010692_m40kilztk 核=ses_eef163031ffe3YJOg3EV6U9F1c origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791303010685_7vr0hm3uf 核=ses_eef16294affe9rYeX5kyC3JVHO origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791303010677_m57hmpp8y 核=ses_eef162309ffef5m8Y4uHjhi70w origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791303010669_126k28s39 核=ses_eef1642f9ffeev5QlXgNxiQOsw origin=user status=idle name=三步顺序发起 eureka 子代理数字输出任务
  - ## session_1791303010662_t5qtc8zx2 核=ses_eef0c41d5ffey8T4dj8Z90uFvN origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791303010651_16tbkmtua 核=ses_eef0c4a4affebkjm1XWCY5B4Gr origin=delegation status=idle name=执行任务T (@eureka subagent)
  -  session_1791303010643_qb54ilsr7 核=ses_eef0c5d9cffefFSvaRa6Jf92Zm origin=user status=idle name=委派 eureka 子代理执行嵌套任务
  - ## session_1791303010635_sbb0sh8rd 核=ses_eef03dc2effef8hkLdmTLgGyJJ origin=delegation status=idle name=E8 nested probe (@eureka subagent)
  - # session_1791303010627_a8jz1tj9a 核=ses_eef03e22effeXtDGjT20uveecF origin=delegation status=idle name=E8NEST-A2 nested task (@eureka subagent)
  -  session_1791303010619_pzo6hwj1j 核=ses_eef03f741ffe6FfdyB7GgVG6cG origin=user status=idle name=嵌套 eureka 子代理返回 NEEDLE-E8NEST-L2
  - # session_1791303010612_bja787qqw 核=ses_eef02afb8ffe14XE81d3j90QqZ origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 13 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eee021e2dffepai0ZuIggakbSW [kernel] busy→idle @1791303283640（session.status）
  - ses_eee021e2dffepai0ZuIggakbSW [kernel] idle→busy @1791303298135（session.status）
  - ses_eee0a5ac4ffeIxSyaqV1Vual24 [kernel] null→busy @1791303299211（session.status）
  - ses_eee089a8cffeSwjeYusa5Pi1XM [kernel] null→busy @1791303334380（session.status）
  - ses_eee089a8cffeSwjeYusa5Pi1XM [kernel] busy→idle @1791303337187（session.status）
  - ses_eee021e2dffepai0ZuIggakbSW [kernel] busy→idle @1791303355463（session.status）
  - ses_eee021e2dffepai0ZuIggakbSW [kernel] idle→busy @1791303375402（session.status）
  - ses_eee021e2dffepai0ZuIggakbSW [kernel] busy→idle @1791303382733（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=3 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=616 p50=616 p99=616 max=616 B
  - message.updated: n=46 min=365 p50=571 p99=650 max=650 B
  - session.next.text.started: n=14 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=24 min=616 p50=696 p99=699 max=699 B
  - session.status: n=36 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=15 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=9 min=243 p50=243 p99=243 max=243 B
事件总数 615
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 1
  - [orphan] parent_not_in_nodes: parentId=session_1791303010129_gjwmp3daq 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 119 条，seq 游标 170，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 85 / 聚合 450（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 502ms
核 KRL: ACTIVE，就绪耗时 502ms
桥 BRG: IDLE，就绪耗时 502ms
渲 RND: ACTIVE，就绪耗时 502ms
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
