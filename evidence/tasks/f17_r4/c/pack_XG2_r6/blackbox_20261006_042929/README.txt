eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T20:29:29.828Z
主进程 uptime: 00:07:22
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=1123ms，T_path_ok=1500ms，判定时刻 2026-10-05T20:29:29.828Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T20:29:29.673Z（reportAge=155ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1123ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 291 次，最长 405ms，p50=115ms p99=373ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T20:24:22.854Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T20:29:29.672Z
链位 2 核 KRL: ACTIVE，末次应答 3ms，asOf 2026-10-05T20:29:29.672Z
链位 3 桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-05T20:29:29.672Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T20:29:29.672Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T20:29:29.672Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T20:29:29.672Z
核 KRL: ACTIVE，末次应答 3ms，asOf 2026-10-05T20:29:29.672Z
桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-05T20:29:29.672Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T20:29:29.672Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T20:29:29.672Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-05T20:24:19.669Z

模块活跃矩阵
------------
U0: UNKNOWN，末次活动 null，原因: runtime_param_unresolved
U1: UNKNOWN，末次活动 null，原因: runtime_param_unresolved
U2: UNKNOWN，末次活动 null，原因: runtime_param_unresolved
U3: UNKNOWN，末次活动 null，原因: runtime_param_unresolved
U6: UNKNOWN，末次活动 null，原因: runtime_param_unresolved
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T20:29:29.673Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（runtime_param_unresolved）
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 8 条，采样口径=recent_main_fallback
  - 核=ses_ef9086816ffeCjMBMNyWVbC64m 行=session_1791231750593_bt1ws9go2 顶层A委派2个写md (@general subagent)/delegation/idle
  - 核=ses_ef57fe893ffeZTNW2eCYXXk3To 行=session_1791231750496_fio40kn9s F20R1-model-pin-test/delegation/idle
  - 核=ses_ef5878472ffeUGqEp54MUqQJhE 行=session_1791231750504_qvqcauwnj F20R1-FI3-无委派块-F20R1-1791176991/delegation/idle
  - 核=ses_ef587a4d6ffeG2NX93IobqOjRm 行=session_1791231750526_imzid4kaq F20R1-B (@general subagent)/delegation/idle
  - 核=ses_ef587a59affeukINcIwqz505wJ 行=session_1791231750533_y4977ey4r F20R1-A (@general subagent)/delegation/idle
  - 核=ses_ef57ca669ffeepRx6yu4ah6vd6 行=session_1791231750482_i4a4bwe4j F20R1-A (@general subagent)/delegation/idle
  - 核=ses_ef57ca5a5ffePIAqW1GKTtuA97 行=session_1791231750489_ykmtdhx9d F20R1-B (@general subagent)/delegation/idle
  - 核=ses_ef51f580cffevS5Ztgix16Q3oy 行=session_1791231750439_4tj677r0o Child session - 2026-10-05T07:04:17.651Z/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 6 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef2408efeffe3en5IYyGsTOxMy#1 ses=ses_ef2408efeffe3en5IYyGsTOxMy admitted=1791232014939 送模型=1791232014962 差=23ms step=1 首工具=null end=1791232016955(stop)
  - ses_ef2408efeffe3en5IYyGsTOxMy#2 ses=ses_ef2408efeffe3en5IYyGsTOxMy admitted=1791232030590 送模型=1791232030726 差=136ms step=1 首工具=null end=1791232037342(stop)
  - ses_ef2408efeffe3en5IYyGsTOxMy#3 ses=ses_ef2408efeffe3en5IYyGsTOxMy admitted=1791232054712 送模型=1791232054918 差=206ms step=1 首工具=null end=1791232061480(stop)
  - ses_ef2408efeffe3en5IYyGsTOxMy#4 ses=ses_ef2408efeffe3en5IYyGsTOxMy admitted=1791232079251 送模型=1791232079503 差=252ms step=1 首工具=null end=1791232086314(stop)
  - ses_ef2408efeffe3en5IYyGsTOxMy#5 ses=ses_ef2408efeffe3en5IYyGsTOxMy admitted=1791232136616 送模型=1791232136634 差=18ms step=1 首工具=null end=1791232137789(stop)
  - ses_ef2408efeffe3en5IYyGsTOxMy#6 ses=ses_ef2408efeffe3en5IYyGsTOxMy admitted=1791232152013 送模型=1791232152259 差=246ms step=1 首工具=null end=1791232160123(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/763（截断 699），根 32 个，深度不可判（孤儿/环）0 个
  -  session_1791231999795_kde5ihyz3 核=ses_ef2408efeffe3en5IYyGsTOxMy origin=user status=idle name=未命名
  -  session_1791231990691_97mx6hn9u 核= origin=user status=idle name=未命名
  -  session_1791231981614_8nf2el0t7 核= origin=user status=idle name=未命名
  -  session_1791231976531_xu6cd8a2b 核= origin=user status=idle name=未命名
  -  session_1791231889430_v3xnkjhpt 核= origin=user status=idle name=未命名
  -  session_1791231880346_jr7ch2rfv 核= origin=user status=idle name=未命名
  -  session_1791231871260_wbpoxc68b 核= origin=user status=idle name=未命名
  -  session_1791231865443_wruhyobtv 核= origin=user status=idle name=未命名
  - # session_1791231750593_bt1ws9go2 核=ses_ef9086816ffeCjMBMNyWVbC64m origin=delegation status=idle name=顶层A委派2个写md (@general subagent)
  -  session_1791231750586_6edsglxrx 核=ses_ef90d1f7bffeJq4Uefk31VKYIp origin=user status=idle name=验证裁决模块是否正常
  - # session_1791231750579_s3gzjw530 核=ses_ef903d22cffdMw4Kks0KR5K7J6 origin=governance status=idle name=Homura
  - # session_1791231750570_300owmpee 核=ses_ef903cea5ffdWoWvtfAXswb03C origin=governance status=idle name=GN-004
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 12 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef2408efeffe3en5IYyGsTOxMy [kernel] idle→busy @1791232054918（session.status）
  - ses_ef2408efeffe3en5IYyGsTOxMy [kernel] busy→idle @1791232061776（session.status）
  - ses_ef2408efeffe3en5IYyGsTOxMy [kernel] idle→busy @1791232079503（session.status）
  - ses_ef2408efeffe3en5IYyGsTOxMy [kernel] busy→idle @1791232086648（session.status）
  - ses_ef2408efeffe3en5IYyGsTOxMy [kernel] idle→busy @1791232136634（session.status）
  - ses_ef2408efeffe3en5IYyGsTOxMy [kernel] busy→idle @1791232137798（session.status）
  - ses_ef2408efeffe3en5IYyGsTOxMy [kernel] idle→busy @1791232152259（session.status）
  - ses_ef2408efeffe3en5IYyGsTOxMy [kernel] busy→idle @1791232160393（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=2 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=613 p50=613 p99=613 max=613 B
  - message.updated: n=36 min=365 p50=571 p99=641 max=641 B
  - session.next.text.started: n=12 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=19 min=613 p50=693 p99=694 max=694 B
  - session.status: n=30 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=12 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=6 min=243 p50=243 p99=243 max=243 B
事件总数 646
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 9
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791231750109_gscdkttjk 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791231750109_gscdkttjk 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791231750109_gscdkttjk 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791231750109_gscdkttjk 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791231750109_gscdkttjk 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791231750109_gscdkttjk 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 90 条，seq 游标 132，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 67 / 聚合 520（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 506ms
核 KRL: ACTIVE，就绪耗时 506ms
桥 BRG: UNKNOWN，就绪耗时 —（全程未获就绪判定）
渲 RND: ACTIVE，就绪耗时 506ms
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
