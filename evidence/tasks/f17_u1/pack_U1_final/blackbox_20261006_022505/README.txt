eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T18:25:05.312Z
主进程 uptime: 00:10:36
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=511ms，T_path_ok=1500ms，判定时刻 2026-10-05T18:25:05.312Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T18:25:04.952Z（reportAge=360ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 511ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 341 次，最长 422ms，p50=131ms p99=366ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T18:16:44.809Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T18:25:04.951Z
链位 2 核 KRL: ACTIVE，末次应答 11ms，asOf 2026-10-05T18:25:04.951Z
链位 3 桥 BRG: IDLE，末次应答 2ms，asOf 2026-10-05T18:25:04.951Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T18:25:04.951Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T18:25:04.951Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T18:25:04.951Z
核 KRL: ACTIVE，末次应答 11ms，asOf 2026-10-05T18:25:04.951Z
桥 BRG: IDLE，末次应答 2ms，asOf 2026-10-05T18:25:04.951Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T18:25:04.951Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T18:25:04.951Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-05T18:16:40.872Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-05T18:16:40.396Z
U1: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T18:25:04.952Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=16189s
委派子会话: 共 7 条，采样口径=recent_main_fallback
  - 核=ses_ef2b58304ffed2T9Tf2Ym2NFjS 行=session_1791224367950_7g65q4hps 统计modules目录py文件数/delegation/succeeded
  - 核=ses_ef2b3fdf4ffe2Yflax03YPGuoB 行=session_1791224537704_vgfeh16su 统计modules目录py文件数/delegation/succeeded
  - 核=ses_ef2b1d353ffetYstK67uUim5S3 行=session_1791224600478_g79f5om7k 统计modules目录py文件数/delegation/succeeded
  - 核=ses_ef2b0f2a2ffefMh1Trq3D9revr 行=session_1791224657504_6zac7zeqt 统计modules目录py文件数/delegation/succeeded
  - 核=ses_ef2b58d36ffek8LRXfjdpnX1hE 行=session_1791224355122_dnqkcwtu0 f20-l3 gn004 probe (@general subagent)/delegation/idle
  - 核=ses_ef2b5d4e5ffexzuM8637lqeGpM 行=session_1791224330649_u96xfxvp4 f20-l3 nested probe (@general subagent)/delegation/idle
  - 核=ses_ef2b6193affefzsvUvvxSpvwG5 行=session_1791224311411_kj8ic0hi2 f20-l3 probe c1a (@general subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 29 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef2b61f1affe5uDDwvRDL9IKPp#22 ses=ses_ef2b61f1affe5uDDwvRDL9IKPp admitted=1791224569986 送模型=1791224570203 差=217ms step=2 首工具=1791224572517 end=1791224577035(stop)
  - ses_ef2b61f1affe5uDDwvRDL9IKPp#23 ses=ses_ef2b61f1affe5uDDwvRDL9IKPp admitted=1791224577796 送模型=1791224577979 差=183ms step=2 首工具=1791224579599 end=1791224583057(stop)
  - ses_ef2b41486ffeRR6XIvfBlXcMO8#24 ses=ses_ef2b41486ffeRR6XIvfBlXcMO8 admitted=1791224583638 送模型=1791224584704 差=1066ms step=2 首工具=1791224584704 end=1791224589868(stop)
  - ses_ef2b41486ffeRR6XIvfBlXcMO8#25 ses=ses_ef2b41486ffeRR6XIvfBlXcMO8 admitted=1791224590402 送模型=1791224590600 差=198ms step=2 首工具=1791224591222 end=1791224596976(stop)
  - ses_ef2b66198ffeI0HvvqcpgryVZw#26 ses=ses_ef2b66198ffeI0HvvqcpgryVZw admitted=1791224597810 送模型=1791224598092 差=282ms step=2 首工具=1791224600415 end=1791224617548(stop)
  - ses_ef2b1d353ffetYstK67uUim5S3#27 ses=ses_ef2b1d353ffetYstK67uUim5S3 admitted=1791224600711 送模型=1791224600891 差=180ms step=5 首工具=1791224603513 end=1791224613381(stop)
  - ses_ef2b66198ffeI0HvvqcpgryVZw#28 ses=ses_ef2b66198ffeI0HvvqcpgryVZw admitted=1791224645128 送模型=1791224645372 差=244ms step=2 首工具=1791224657409 end=1791224674438(stop)
  - ses_ef2b0f2a2ffefMh1Trq3D9revr#29 ses=ses_ef2b0f2a2ffefMh1Trq3D9revr admitted=1791224657803 送模型=1791224658202 差=399ms step=2 首工具=1791224666900 end=1791224668652(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/772（截断 708），根 28 个，深度不可判（孤儿/环）0 个
  -  session_1791224209438_z3s9u97bd 核=ses_ef2b66198ffeI0HvvqcpgryVZw origin=user status=idle name=未命名
  - # session_1791224657504_6zac7zeqt 核=ses_ef2b0f2a2ffefMh1Trq3D9revr origin=delegation status=succeeded name=统计modules目录py文件数
  - # session_1791224600478_g79f5om7k 核=ses_ef2b1d353ffetYstK67uUim5S3 origin=delegation status=succeeded name=统计modules目录py文件数
  - # session_1791224537704_vgfeh16su 核=ses_ef2b3fdf4ffe2Yflax03YPGuoB origin=delegation status=succeeded name=统计modules目录py文件数
  -  session_1791224444401_ycf2bsbir 核=ses_ef2b458ceffe1b7a24ON4byhoZ origin=user status=idle name=Permission probe F20L3-c7a-24297
  -  session_1791224444392_z2t5aqnz8 核=ses_ef2b41486ffeRR6XIvfBlXcMO8 origin=user status=idle name=F20-L3 permission probe write test
  -  session_1791224437764_aqj63mz7l 核=ses_ef2b49d5dffe42uJGDauCTUfWq origin=user status=idle name=New session - 2026-10-05T18:20:06.690Z
  -  session_1791224423212_gf0hrc5jq 核=ses_ef2b4e1d2fferC4irK3pwy5nMM origin=user status=idle name=New session - 2026-10-05T18:19:49.165Z
  -  session_1791224415369_lqjekkxpd 核=ses_ef2b51a3effevmPY2Wx7xU9SmI origin=user status=idle name=New session - 2026-10-05T18:19:34.721Z
  -  session_1791224403493_dhf7gqucc 核=ses_ef2b55275ffezYTnnRtDeAHfV6 origin=user status=idle name=New session - 2026-10-05T18:19:20.330Z
  - # session_1791224367950_7g65q4hps 核=ses_ef2b58304ffed2T9Tf2Ym2NFjS origin=delegation status=succeeded name=统计modules目录py文件数
  - # session_1791224355122_dnqkcwtu0 核=ses_ef2b58d36ffek8LRXfjdpnX1hE origin=delegation status=idle name=f20-l3 gn004 probe (@general subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 72 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef2b1d353ffetYstK67uUim5S3 [kernel] busy→idle @1791224613649（session.status）
  - ses_ef2b66198ffeI0HvvqcpgryVZw [kernel] busy→idle @1791224617879（session.status）
  - ses_ef2b66198ffeI0HvvqcpgryVZw [kernel] idle→busy @1791224645372（session.status）
  - ses_ef2b0f2a2ffefMh1Trq3D9revr [lifecycle] null→spawned @1791224657503（subagent-start）
  - ses_ef2b0f2a2ffefMh1Trq3D9revr [kernel] null→busy @1791224658202（session.status）
  - ses_ef2b0f2a2ffefMh1Trq3D9revr [lifecycle] spawned→finished @1791224668981（subagent-finish）
  - ses_ef2b0f2a2ffefMh1Trq3D9revr [kernel] busy→idle @1791224668995（session.status）
  - ses_ef2b66198ffeI0HvvqcpgryVZw [kernel] busy→idle @1791224674664（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=17 min=543 p50=547 p99=624 max=624 B
  - session.updated: n=141 min=611 p50=696 p99=782 max=783 B
  - message.updated: n=286 min=364 p50=571 p99=650 max=650 B
  - session.next.text.started: n=59 min=225 p50=225 p99=225 max=225 B
  - session.status: n=201 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=86 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=57 min=243 p50=243 p99=243 max=243 B
事件总数 5011
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=7 p50=62ms p95=140ms max=140ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 7
  - [orphan] parent_not_in_nodes: parentId=session_1791224091822_ws6sk69wf 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791224091822_ws6sk69wf 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791224091822_ws6sk69wf 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791224091830_y8r772y6c 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791224091830_y8r772y6c 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791224091830_y8r772y6c 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791224092000_y92fnpx5f 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 1101，首行 seq 801，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 513 / 聚合 3919（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 503ms
核 KRL: ACTIVE，就绪耗时 503ms
桥 BRG: IDLE，就绪耗时 503ms
渲 RND: ACTIVE，就绪耗时 503ms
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
