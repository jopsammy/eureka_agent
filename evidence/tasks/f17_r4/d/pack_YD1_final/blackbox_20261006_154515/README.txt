eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T07:45:15.666Z
主进程 uptime: 00:13:45
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=58e400e8b82bd83071d6cf1cd746a55f

链与链线
--------
链线形态: continuous（PULSE AGE=511ms，T_path_ok=1500ms，判定时刻 2026-10-06T07:45:15.666Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T07:45:15.400Z（reportAge=266ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 511ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 35 次，最长 320ms，p50=88ms p99=320ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T07:33:54.060Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T07:45:14.888Z
链位 2 核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-06T07:45:14.888Z
链位 3 桥 BRG: FAILED，末次应答 0ms，asOf 2026-10-06T07:45:14.888Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T07:45:14.888Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T07:45:14.888Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T07:45:14.888Z
核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-06T07:45:14.888Z
桥 BRG: FAILED，末次应答 0ms，asOf 2026-10-06T07:45:14.888Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T07:45:14.888Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T07:45:14.888Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-06T07:45:14.886Z

模块活跃矩阵
------------
U0: ACTIVE，末次活动 2026-10-06T07:45:14.493Z
U1: IDLE，末次活动 2026-10-06T07:12:47.292Z
U2: ACTIVE，末次活动 2026-10-06T07:45:15.054Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T07:45:15.400Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_timeout（超时未应答））
锁定根: 无
最近治理事件摘要: 状态_标注 检测到 checkpoint 边界信号：plan_step_complete
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_eefdc7beeffe9SFKgxlEU5uSgU 行=session_1791272125507_21qq7czhx f20w4-short (@eureka subagent)/delegation/idle
  - 核=ses_eefdc64f0ffePsyuzWkyirrUCN 行=session_1791272132666_763gmmlxk f20w4-long (@eureka subagent)/delegation/idle
  - 核=ses_ef4d2a110ffeToKs26vqjGcI3w 行=session_1791271913551_1n8fn03f0 Child session - 2026-10-05T08:28:05.231Z/delegation/idle
  - 核=ses_ef4d254a9ffeVm6Dm3huhig3U8 行=session_1791271913559_ne5jo3lk5 Child session - 2026-10-05T08:28:24.790Z/delegation/idle
  - 核=ses_ef4ae4fe0ffemgXF1Ty6KfNyOW 行=session_1791271913515_w2jfohicm Homura/governance/idle
  - 核=ses_ef4b60554ffe4DVz2RgDGI1JdC 行=session_1791271913544_0i599xt4j f20r1-bg-a (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 9 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eefdc8b16ffedKHsszMGZOk6ZZ#2 ses=ses_eefdc8b16ffedKHsszMGZOk6ZZ admitted=1791272124449 送模型=1791272124516 差=67ms step=null 首工具=null end=进行中
  - ses_eefdc7beeffe9SFKgxlEU5uSgU#3 ses=ses_eefdc7beeffe9SFKgxlEU5uSgU admitted=1791272125580 送模型=1791272125647 差=67ms step=1 首工具=null end=1791272130076(stop)
  - ses_eefdc64f0ffePsyuzWkyirrUCN#4 ses=ses_eefdc64f0ffePsyuzWkyirrUCN admitted=1791272132886 送模型=1791272133027 差=141ms step=1 首工具=null end=1791272584035(stop)
  - ses_eefdc8b16ffedKHsszMGZOk6ZZ#5 ses=ses_eefdc8b16ffedKHsszMGZOk6ZZ admitted=1791272521955 送模型=1791272522014 差=59ms step=null 首工具=null end=进行中
  - ses_eefdc8b16ffedKHsszMGZOk6ZZ#6 ses=ses_eefdc8b16ffedKHsszMGZOk6ZZ admitted=1791272692065 送模型=1791272692276 差=211ms step=null 首工具=null end=进行中
  - ses_eefdc8b16ffedKHsszMGZOk6ZZ#7 ses=ses_eefdc8b16ffedKHsszMGZOk6ZZ admitted=1791272693385 送模型=1791272693616 差=231ms step=null 首工具=null end=进行中
  - ses_eefdc8b16ffedKHsszMGZOk6ZZ#8 ses=ses_eefdc8b16ffedKHsszMGZOk6ZZ admitted=1791272694519 送模型=1791272694730 差=211ms step=null 首工具=null end=进行中
  - ses_eefdc8b16ffedKHsszMGZOk6ZZ#9 ses=ses_eefdc8b16ffedKHsszMGZOk6ZZ admitted=1791272695692 送模型=1791272695782 差=90ms step=null 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/759（截断 695），根 36 个，深度不可判（孤儿/环）0 个
  -  session_1791272039643_8n4hzcuxd 核=ses_eefdc8b16ffedKHsszMGZOk6ZZ origin=user status=idle name=未命名
  - # session_1791272132666_763gmmlxk 核=ses_eefdc64f0ffePsyuzWkyirrUCN origin=delegation status=idle name=f20w4-long (@eureka subagent)
  - # session_1791272125507_21qq7czhx 核=ses_eefdc7beeffe9SFKgxlEU5uSgU origin=delegation status=idle name=f20w4-short (@eureka subagent)
  -  session_1791272121097_qeff4i8ju 核=ses_eefdc8d15ffe2ynWbRpqtKGu1b origin=user status=idle name=New session - 2026-10-06T07:35:21.066Z
  -  session_1791271913591_c0vammf43 核=ses_ef4d31145ffedU29NZP9UtjTMY origin=user status=idle name=New session - 2026-10-05T08:27:36.506Z
  - # session_1791271913551_1n8fn03f0 核=ses_ef4d2a110ffeToKs26vqjGcI3w origin=delegation status=idle name=Child session - 2026-10-05T08:28:05.231Z
  -  session_1791271913578_an0lt8fh3 核=ses_ef4d2a11cffeAPSthYP2dn8iHS origin=user status=idle name=New session - 2026-10-05T08:28:05.219Z
  - # session_1791271913559_ne5jo3lk5 核=ses_ef4d254a9ffeVm6Dm3huhig3U8 origin=delegation status=idle name=Child session - 2026-10-05T08:28:24.790Z
  -  session_1791271913566_a9kd0jpdm 核=ses_ef4d254b1ffeTz1PPsVALol79i origin=user status=idle name=New session - 2026-10-05T08:28:24.782Z
  - # session_1791271913544_0i599xt4j 核=ses_ef4b60554ffe4DVz2RgDGI1JdC origin=delegation status=idle name=f20r1-bg-a (@eureka subagent)
  - # session_1791271913515_w2jfohicm 核=ses_ef4ae4fe0ffemgXF1Ty6KfNyOW origin=governance status=idle name=Homura
  -  session_1791271913529_p20kh7ss5 核=ses_ef4b65413ffeALJXv9MFIRWKS5 origin=user status=idle name=严格按顺序执行三步任务
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 22 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eefdc8b16ffedKHsszMGZOk6ZZ [kernel] idle→busy @1791272692276（session.status）
  - ses_eefdc8b16ffedKHsszMGZOk6ZZ [kernel] busy→idle @1791272692988（session.status）
  - ses_eefdc8b16ffedKHsszMGZOk6ZZ [kernel] idle→busy @1791272693616（session.status）
  - ses_eefdc8b16ffedKHsszMGZOk6ZZ [kernel] busy→idle @1791272694173（session.status）
  - ses_eefdc8b16ffedKHsszMGZOk6ZZ [kernel] idle→busy @1791272694730（session.status）
  - ses_eefdc8b16ffedKHsszMGZOk6ZZ [kernel] busy→idle @1791272695273（session.status）
  - ses_eefdc8b16ffedKHsszMGZOk6ZZ [kernel] idle→busy @1791272695782（session.status）
  - ses_eefdc8b16ffedKHsszMGZOk6ZZ [kernel] busy→idle @1791272696403（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=4 min=546 p50=601 p99=614 max=614 B
  - message.updated: n=58 min=360 p50=571 p99=1669 max=1669 B
  - session.next.text.started: n=13 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=29 min=614 p50=688 p99=760 max=760 B
  - session.status: n=59 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=16 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=7 min=243 p50=243 p99=243 max=243 B
事件总数 33468
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=2 p50=112ms p95=112ms max=112ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 5
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791271913057_h04jqyn2b 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791271913116_jesya1wia 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 186 条，seq 游标 251，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 103 / 聚合 33246（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 512ms
核 KRL: ACTIVE，就绪耗时 512ms
桥 BRG: IDLE，就绪耗时 512ms
渲 RND: ACTIVE，就绪耗时 512ms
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
