eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T10:40:12.979Z
主进程 uptime: 00:03:50
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=10947bf943509ea13d6d033be1a5b0aa

链与链线
--------
链线形态: continuous（PULSE AGE=515ms，T_path_ok=1500ms，判定时刻 2026-10-06T10:40:12.979Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T10:40:12.542Z（reportAge=437ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 515ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 16 次，最长 273ms，p50=94ms p99=273ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T10:38:46.004Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T10:40:12.541Z
链位 2 核 KRL: ACTIVE，末次应答 40ms，asOf 2026-10-06T10:40:12.541Z
链位 3 桥 BRG: FAILED，末次应答 3ms，asOf 2026-10-06T10:40:12.541Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T10:40:12.541Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T10:40:12.541Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T10:40:12.541Z
核 KRL: ACTIVE，末次应答 40ms，asOf 2026-10-06T10:40:12.541Z
桥 BRG: FAILED，末次应答 3ms，asOf 2026-10-06T10:40:12.541Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T10:40:12.541Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T10:40:12.541Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-06T10:38:42.111Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-06T10:38:41.674Z
U1: IDLE，末次活动 2026-10-06T10:07:29.170Z
U2: IDLE，末次活动 2026-10-06T10:37:35.844Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T10:40:12.542Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=74697s
委派子会话: 共 9 条，采样口径=recent_main_fallback
  - 核=ses_eef33b9c6ffeFovULrgnbkhYdj 行=session_1791283185306_kn0rioc8t f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eef33b41affePd1AQwxYQ1WpIb 行=session_1791283195173_4f35wvorn f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eefed1af7ffeSh5FGOUD4Kd9ur 行=session_1791283007029_w7pyywik7 f20w1-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eefed308cffem5N93ot8vmcgeN 行=session_1791283007041_w6gec5hr3 f20w1-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eefed3a12ffe61mIW6NE6MOAzh 行=session_1791283007054_of2hx6fn1 f20w1-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eefdc64f0ffePsyuzWkyirrUCN 行=session_1791283006985_s2lwancq4 f20w4-long (@eureka subagent)/delegation/idle
  - 核=ses_eefdc7beeffe9SFKgxlEU5uSgU 行=session_1791283007000_t9ypl7sku f20w4-short (@eureka subagent)/delegation/idle
  - 核=ses_eefd2aa3effewavZmwcbq3DgP6 行=session_1791283006936_fvfajtnp9 f20w4-long (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 3 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eef33cfacffe4K7ptcTaPdtLA2#1 ses=ses_eef33cfacffe4K7ptcTaPdtLA2 admitted=1791283182917 送模型=1791283182947 差=30ms step=3 首工具=1791283185196 end=1791283196712(tool-calls)
  - ses_eef33b9c6ffeFovULrgnbkhYdj#2 ses=ses_eef33b9c6ffeFovULrgnbkhYdj admitted=1791283185315 送模型=1791283185493 差=178ms step=1 首工具=null end=进行中
  - ses_eef33b41affePd1AQwxYQ1WpIb#3 ses=ses_eef33b41affePd1AQwxYQ1WpIb admitted=1791283195586 送模型=1791283197358 差=1772ms step=1 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/759（截断 695），根 25 个，深度不可判（孤儿/环）0 个
  - # session_1791283195173_4f35wvorn 核=ses_eef33b41affePd1AQwxYQ1WpIb origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791283185306_kn0rioc8t 核=ses_eef33b9c6ffeFovULrgnbkhYdj origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  -  session_1791283179624_apdxr2o55 核=ses_eef33cfacffe4K7ptcTaPdtLA2 origin=user status=idle name=New session - 2026-10-06T10:39:39.603Z
  -  session_1791283130843_csisli9kg 核= origin=user status=idle name=未命名
  -  session_1791283007136_punmbqoi8 核=ses_ef20b6c84ffeC3Uxfy711w29m3 origin=user status=idle name=分布式一致性模型与共识算法讨论
  -  session_1791283007125_d2u310wbz 核=ses_ef009df17ffe4j8dbAvm11ginE origin=user status=idle name=终端运行Python可视化演示程序
  -  session_1791283007116_l7528a90s 核=ses_ef007867bffeeeF9phwIkal82f origin=user status=idle name=New session - 2026-10-06T06:48:24.708Z
  -  session_1791283007103_76x13f9k3 核=ses_ef0067a1effeVyOdpkDzXaGaZ7 origin=user status=idle name=New session - 2026-10-06T06:49:33.409Z
  -  session_1791283007092_vxkjm5p1c 核=ses_ef0061e7dffemxMRyMM4FLYhYf origin=user status=idle name=New session - 2026-10-06T06:49:56.866Z
  -  session_1791283007080_kthso40x1 核=ses_ef001c6f0ffe04qS2SrkxwKWxp origin=user status=idle name=New session - 2026-10-06T06:54:41.423Z
  -  session_1791283007069_tjjq8cgvt 核=ses_eeff91aeeffeHEBkQmNWVHfvC1 origin=user status=idle name=New session - 2026-10-06T07:04:09.745Z
  - # session_1791283007054_of2hx6fn1 核=ses_eefed3a12ffe61mIW6NE6MOAzh origin=delegation status=idle name=f20w1-bg-a (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 5 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eef33cfacffe4K7ptcTaPdtLA2 [kernel] null→busy @1791283182947（session.status）
  - ses_eef33b9c6ffeFovULrgnbkhYdj [lifecycle] null→spawned @1791283185303（subagent-start）
  - ses_eef33b9c6ffeFovULrgnbkhYdj [kernel] null→busy @1791283185493（session.status）
  - ses_eef33b41affePd1AQwxYQ1WpIb [lifecycle] null→spawned @1791283195158（subagent-start）
  - ses_eef33b41affePd1AQwxYQ1WpIb [kernel] null→busy @1791283197358（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=3 min=597 p50=600 p99=612 max=612 B
  - message.updated: n=17 min=365 p50=571 p99=649 max=649 B
  - session.next.text.started: n=3 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=11 min=612 p50=690 p99=747 max=747 B
  - session.status: n=10 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=5 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=5 min=243 p50=243 p99=243 max=243 B
事件总数 543
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=2 p50=5148ms p95=5148ms max=5148ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 6
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791283006496_nyp19hram 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791283006496_nyp19hram 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791283006496_nyp19hram 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 72 条，seq 游标 89，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 33 / 聚合 473（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 517ms
核 KRL: ACTIVE，就绪耗时 517ms
桥 BRG: IDLE，就绪耗时 517ms
渲 RND: ACTIVE，就绪耗时 517ms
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
