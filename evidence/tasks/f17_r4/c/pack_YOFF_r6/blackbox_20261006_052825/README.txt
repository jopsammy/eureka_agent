eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T21:28:25.158Z
主进程 uptime: 00:08:15
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=857ms，T_path_ok=1500ms，判定时刻 2026-10-05T21:28:25.158Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T21:28:24.953Z（reportAge=205ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 857ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 370 次，最长 480ms，p50=123ms p99=227ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T21:22:24.992Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T21:28:24.953Z
链位 2 核 KRL: ACTIVE，末次应答 17ms，asOf 2026-10-05T21:28:24.953Z
链位 3 桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-05T21:28:24.953Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T21:28:24.953Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T21:28:24.953Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T21:28:24.953Z
核 KRL: ACTIVE，末次应答 17ms，asOf 2026-10-05T21:28:24.953Z
桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-05T21:28:24.953Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T21:28:24.953Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T21:28:24.953Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-05T21:22:21.827Z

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
M8: IDLE，末次活动 2026-10-05T21:28:24.953Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（runtime_param_unresolved）
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 10 条，采样口径=recent_main_fallback
  - 核=ses_ef20ad0aaffeIOQbjnIP6kyKlI 行=session_1791235540511_kwxq9ftxh 统计modules目录py文件数/delegation/succeeded
  - 核=ses_ef209ff9bffea5tK7cWpQSxYmq 行=session_1791235592369_valclsvqx 统计modules目录py文件数/delegation/succeeded
  - 核=ses_ef2096426ffeTyawsvh4vW9fCH 行=session_1791235629146_dyb64eus8 统计modules目录py文件数/delegation/succeeded
  - 核=ses_ef57fe893ffeZTNW2eCYXXk3To 行=session_1791235232924_7r8mhi4pm F20R1-model-pin-test/delegation/idle
  - 核=ses_ef5878472ffeUGqEp54MUqQJhE 行=session_1791235232932_4l7xb11eq F20R1-FI3-无委派块-F20R1-1791176991/delegation/idle
  - 核=ses_ef587a4d6ffeG2NX93IobqOjRm 行=session_1791235232953_7w7lvmks2 F20R1-B (@general subagent)/delegation/idle
  - 核=ses_ef587a59affeukINcIwqz505wJ 行=session_1791235232961_im8j9mt98 F20R1-A (@general subagent)/delegation/idle
  - 核=ses_ef57ca669ffeepRx6yu4ah6vd6 行=session_1791235232911_28lxpos9s F20R1-A (@general subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 9 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef20b6c84ffeC3Uxfy711w29m3#2 ses=ses_ef20b6c84ffeC3Uxfy711w29m3 admitted=1791235513038 送模型=1791235513263 差=225ms step=1 首工具=null end=1791235517827(stop)
  - ses_ef20b6c84ffeC3Uxfy711w29m3#3 ses=ses_ef20b6c84ffeC3Uxfy711w29m3 admitted=1791235533438 送模型=1791235533595 差=157ms step=2 首工具=1791235540417 end=1791235577518(stop)
  - ses_ef20ad0aaffeIOQbjnIP6kyKlI#4 ses=ses_ef20ad0aaffeIOQbjnIP6kyKlI admitted=1791235540725 送模型=1791235540973 差=248ms step=3 首工具=1791235544808 end=1791235570146(stop)
  - ses_ef20b6c84ffeC3Uxfy711w29m3#5 ses=ses_ef20b6c84ffeC3Uxfy711w29m3 admitted=1791235587188 送模型=1791235587396 差=208ms step=2 首工具=1791235592278 end=1791235604876(stop)
  - ses_ef209ff9bffea5tK7cWpQSxYmq#6 ses=ses_ef209ff9bffea5tK7cWpQSxYmq admitted=1791235592660 送模型=1791235593059 差=399ms step=2 首工具=1791235598763 end=1791235600022(stop)
  - ses_ef20b6c84ffeC3Uxfy711w29m3#7 ses=ses_ef20b6c84ffeC3Uxfy711w29m3 admitted=1791235627162 送模型=1791235627368 差=206ms step=2 首工具=1791235629068 end=1791235657599(stop)
  - ses_ef2096426ffeTyawsvh4vW9fCH#8 ses=ses_ef2096426ffeTyawsvh4vW9fCH admitted=1791235629475 送模型=1791235629820 差=345ms step=3 首工具=1791235633650 end=1791235645332(stop)
  - ses_ef20b6c84ffeC3Uxfy711w29m3#9 ses=ses_ef20b6c84ffeC3Uxfy711w29m3 admitted=1791235690057 送模型=1791235690296 差=239ms step=1 首工具=null end=1791235696119(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/766（截断 702），根 33 个，深度不可判（孤儿/环）0 个
  -  session_1791235481998_ki9iunuue 核=ses_ef20b6c84ffeC3Uxfy711w29m3 origin=user status=idle name=未命名
  - # session_1791235629146_dyb64eus8 核=ses_ef2096426ffeTyawsvh4vW9fCH origin=delegation status=succeeded name=统计modules目录py文件数
  - # session_1791235592369_valclsvqx 核=ses_ef209ff9bffea5tK7cWpQSxYmq origin=delegation status=succeeded name=统计modules目录py文件数
  - # session_1791235540511_kwxq9ftxh 核=ses_ef20ad0aaffeIOQbjnIP6kyKlI origin=delegation status=succeeded name=统计modules目录py文件数
  -  session_1791235472903_nperds671 核= origin=user status=idle name=未命名
  -  session_1791235463817_j8xqpgv1w 核= origin=user status=idle name=未命名
  -  session_1791235458763_ai0jdso8h 核= origin=user status=idle name=未命名
  -  session_1791235371543_m8v3s0x1n 核= origin=user status=idle name=未命名
  -  session_1791235362464_fnvyz2tlx 核= origin=user status=idle name=未命名
  -  session_1791235353395_a0hudbnaz 核= origin=user status=idle name=未命名
  -  session_1791235347563_5xpdp3er3 核= origin=user status=idle name=未命名
  - # session_1791235232978_ymkm8fskb 核=ses_ef903454cffefaZnUTJLf5t1aI origin=governance status=idle name=Homura
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 25 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef2096426ffeTyawsvh4vW9fCH [lifecycle] null→spawned @1791235629145（subagent-start）
  - ses_ef2096426ffeTyawsvh4vW9fCH [kernel] null→busy @1791235629820（session.status）
  - ses_ef2096426ffeTyawsvh4vW9fCH [lifecycle] spawned→finished @1791235645701（subagent-finish）
  - ses_ef2096426ffeTyawsvh4vW9fCH [kernel] busy→idle @1791235645712（session.status）
  - ses_ef20b6c84ffeC3Uxfy711w29m3 [kernel] busy→idle @1791235657759（session.status）
  - ses_ef2096426ffeTyawsvh4vW9fCH [coordinator] running→succeeded @1791235666923（coordinator.diff）
  - ses_ef20b6c84ffeC3Uxfy711w29m3 [kernel] idle→busy @1791235690296（session.status）
  - ses_ef20b6c84ffeC3Uxfy711w29m3 [kernel] busy→idle @1791235696457（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=4 min=613 p50=622 p99=623 max=623 B
  - message.updated: n=86 min=365 p50=571 p99=651 max=651 B
  - session.next.text.started: n=18 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=39 min=613 p50=689 p99=782 max=782 B
  - session.status: n=61 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=26 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=17 min=243 p50=243 p99=243 max=243 B
事件总数 1594
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=3 p50=90ms p95=92ms max=92ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 10
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791235232529_x4pgwx604 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791235232529_x4pgwx604 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791235232529_x4pgwx604 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791235232529_x4pgwx604 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791235232529_x4pgwx604 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791235232529_x4pgwx604 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791235232529_x4pgwx604 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 328，首行 seq 38，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 151 / 聚合 1263（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 508ms
核 KRL: ACTIVE，就绪耗时 508ms
桥 BRG: UNKNOWN，就绪耗时 —（全程未获就绪判定）
渲 RND: ACTIVE，就绪耗时 508ms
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
