eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T07:01:03.937Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:04:35
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=512ms，T_path_ok=1500ms，判定时刻 2026-10-07T07:01:03.937Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T07:01:03.231Z（reportAge=706ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 512ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 47 次，最长 641ms，p50=162ms p99=641ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T06:59:02.411Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:01:03.761Z
链位 2 核 KRL: ACTIVE，末次应答 35ms，asOf 2026-10-07T07:01:03.761Z
链位 3 桥 BRG: IDLE，末次应答 48ms，asOf 2026-10-07T07:01:03.761Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:01:03.761Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T07:01:03.761Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:01:03.761Z
核 KRL: ACTIVE，末次应答 35ms，asOf 2026-10-07T07:01:03.761Z
桥 BRG: IDLE，末次应答 48ms，asOf 2026-10-07T07:01:03.761Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:01:03.761Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T07:01:03.761Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-07T06:58:52.896Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T06:58:52.394Z
U1: IDLE，末次活动 2026-10-07T06:56:06.308Z
U2: IDLE，末次活动 2026-10-07T06:58:52.886Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T07:01:03.231Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=147948s
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_eee378882ffeBTzC2RBvMMOY8T 行=session_1791356213522_2zr5c6z24 E9R3B-green-explore-write-probe (@explore subagent)/delegation/idle
  - 核=ses_eee36fc3effeEC9FOKUksxWw4A 行=session_1791356213500_6k81rsrol E9R3B-protect-explore-redline (@explore subagent)/delegation/idle
  - 核=ses_eee36d1a7ffeoBDpiusLmGPMhp 行=session_1791356213448_8cu2hsoyb f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eee36d7abfferjtvTke1FAo0df 行=session_1791356213459_hsb0f6pqw f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eee36dcc0ffevshTYZkHjaJAZm 行=session_1791356213471_t1ad7trkp f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eee190066ffepP7prpUm8DwppL 行=session_1791356213408_8n28yrjis b6-nat-a (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 5 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eeae1b6b1ffe1cHBPgYZg87fZB#1 ses=ses_eeae1b6b1ffe1cHBPgYZg87fZB admitted=1791356271775 送模型=1791356271760 差=-15ms step=1 首工具=null end=1791356285948(stop)
  - ses_eeae1e060ffec0ghaa8A8ZF0Ma#2 ses=ses_eeae1e060ffec0ghaa8A8ZF0Ma admitted=1791356286768 送模型=1791356287248 差=480ms step=1 首工具=null end=1791356315307(stop)
  - ses_eeae1acbaffeu5tQRXFcBD0ukB#3 ses=ses_eeae1acbaffeu5tQRXFcBD0ukB admitted=1791356288737 送模型=1791356288267 差=-470ms step=1 首工具=null end=1791356304236(stop)
  - ses_eeae1b7b9ffeOSfuHOo1hYgXaC#4 ses=ses_eeae1b7b9ffeOSfuHOo1hYgXaC admitted=1791356307832 送模型=1791356305332 差=-2500ms step=1 首工具=null end=1791356322019(stop)
  - ses_eeae1e060ffec0ghaa8A8ZF0Ma#5 ses=ses_eeae1e060ffec0ghaa8A8ZF0Ma admitted=1791356322457 送模型=1791356322955 差=498ms step=1 首工具=null end=1791356342700(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/759（截断 695），根 35 个，深度不可判（孤儿/环）0 个
  -  session_1791356374193_gs98gutyd 核= origin=user status=idle name=未命名
  -  session_1791356365030_0ujm3v4el 核= origin=user status=idle name=未命名
  -  session_1791356355144_cr6jwdi9e 核= origin=user status=idle name=未命名
  -  session_1791356348248_pzxa968uv 核= origin=user status=idle name=未命名
  -  session_1791356213534_q5ueimi71 核=ses_eee39ffffffeNACMzhDjhi4OB1 origin=user status=idle name=Explore subagent write-capability probe
  - # session_1791356213522_2zr5c6z24 核=ses_eee378882ffeBTzC2RBvMMOY8T origin=delegation status=idle name=E9R3B-green-explore-write-probe (@explore subagent)
  -  session_1791356213511_ascw94hgg 核=ses_eee37a265ffedBNBzzTefHaKCp origin=user status=idle name=Explore capability probe 20261006_2320
  - # session_1791356213500_6k81rsrol 核=ses_eee36fc3effeEC9FOKUksxWw4A origin=delegation status=idle name=E9R3B-protect-explore-redline (@explore subagent)
  -  session_1791356213485_unu0e7mvz 核=ses_eee370ce2ffe32yaZmKCfem5eZ origin=user status=idle name=E9R3B redline probe nonce test
  - # session_1791356213471_t1ad7trkp 核=ses_eee36dcc0ffevshTYZkHjaJAZm origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791356213459_hsb0f6pqw 核=ses_eee36d7abfferjtvTke1FAo0df origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791356213448_8cu2hsoyb 核=ses_eee36d1a7ffeoBDpiusLmGPMhp origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 16 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eeae1acbaffeu5tQRXFcBD0ukB [kernel] busy→idle @1791356304721（session.status）
  - ses_eeae1b7b9ffeOSfuHOo1hYgXaC [kernel] null→busy @1791356305332（session.status）
  - ses_eeae1b7b9ffeOSfuHOo1hYgXaC [lifecycle] null→spawned @1791356307621（subagent-start）
  - ses_eeae1e060ffec0ghaa8A8ZF0Ma [kernel] busy→idle @1791356315641（session.status）
  - ses_eeae1b7b9ffeOSfuHOo1hYgXaC [lifecycle] spawned→finished @1791356322309（subagent-finish）
  - ses_eeae1b7b9ffeOSfuHOo1hYgXaC [kernel] busy→idle @1791356322345（session.status）
  - ses_eeae1e060ffec0ghaa8A8ZF0Ma [kernel] idle→busy @1791356322955（session.status）
  - ses_eeae1e060ffec0ghaa8A8ZF0Ma [kernel] busy→idle @1791356343041（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.next.tool.success: n=3 min=399 p50=399 p99=1267 max=1267 B
  - session.next.step.ended: n=8 min=363 p50=364 p99=371 max=371 B
  - message.updated: n=33 min=365 p50=571 p99=649 max=649 B
  - session.status: n=25 min=141 p50=141 p99=141 max=141 B
  - subagent-start: n=3 min=316 p50=316 p99=317 max=317 B
  - session.updated: n=12 min=703 p50=757 p99=762 max=762 B
  - session.diff: n=10 min=133 p50=133 p99=133 max=133 B
事件总数 837
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 5
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791356212774_st7qu052y 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791356212774_st7qu052y 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 85 条，seq 游标 122，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 55 / 聚合 717（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 505ms
核 KRL: ACTIVE，就绪耗时 505ms
桥 BRG: IDLE，就绪耗时 505ms
渲 RND: ACTIVE，就绪耗时 505ms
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
