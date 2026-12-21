eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T12:30:07.017Z
主进程 uptime: 00:08:13
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=575ms，T_path_ok=1500ms，判定时刻 2026-10-05T12:30:07.017Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T12:30:06.732Z（reportAge=285ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 575ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 309 次，最长 562ms，p50=160ms p99=493ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T12:24:13.287Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=8 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:30:06.156Z
链位 2 核 KRL: ACTIVE，末次应答 111ms，asOf 2026-10-05T12:30:06.156Z
链位 3 桥 BRG: ACTIVE，末次应答 84ms，asOf 2026-10-05T12:30:06.156Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:30:06.156Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T12:30:06.156Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:30:06.156Z
核 KRL: ACTIVE，末次应答 111ms，asOf 2026-10-05T12:30:06.156Z
桥 BRG: ACTIVE，末次应答 84ms，asOf 2026-10-05T12:30:06.156Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:30:06.156Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T12:30:06.156Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-05T12:24:08.666Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-05T12:24:08.055Z
U1: IDLE，末次活动 2026-10-05T11:56:34.454Z
U2: IDLE，末次活动 2026-10-05T12:22:11.338Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T12:30:06.732Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_ef3f77db7ffeN05DFLy64K3XmC 行=session_1791203249480_k5x0dil1f 统计 modules 顶层 .py 数量/delegation/succeeded
  - 核=ses_ef5974859ffeebIGRJu9QIDERH 行=session_1791202936480_3mx28s9sd GN-004/governance/idle
  - 核=ses_ef5465176ffeAyAwQe0BzqAUax 行=session_1791202936285_28ja82pao nested eureka subagent test (@eureka subagent)/delegation/idle
  - 核=ses_ef5316ea8ffe1dYMiOgXClPGcC 行=session_1791202936239_8tij05n86 三层嵌套链第3层任务 (@general subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 9 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef3f8262cffeO4gH3oXXjV1ZlP#2 ses=ses_ef3f8262cffeO4gH3oXXjV1ZlP admitted=1791203224225 送模型=1791203224455 差=230ms step=1 首工具=null end=1791203229752(stop)
  - ses_ef3f8262cffeO4gH3oXXjV1ZlP#3 ses=ses_ef3f8262cffeO4gH3oXXjV1ZlP admitted=1791203245073 送模型=1791203245256 差=183ms step=2 首工具=1791203249303 end=1791203284236(stop)
  - ses_ef3f77db7ffeN05DFLy64K3XmC#4 ses=ses_ef3f77db7ffeN05DFLy64K3XmC admitted=1791203249681 送模型=1791203250071 差=390ms step=3 首工具=1791203255476 end=1791203274337(stop)
  - ses_ef3f8262cffeO4gH3oXXjV1ZlP#5 ses=ses_ef3f8262cffeO4gH3oXXjV1ZlP admitted=1791203324480 送模型=1791203324707 差=227ms step=1 首工具=null end=1791203328671(stop)
  - ses_ef3f8262cffeO4gH3oXXjV1ZlP#6 ses=ses_ef3f8262cffeO4gH3oXXjV1ZlP admitted=1791203343251 送模型=1791203343355 差=104ms step=1 首工具=null end=1791203345080(stop)
  - ses_ef3f8262cffeO4gH3oXXjV1ZlP#7 ses=ses_ef3f8262cffeO4gH3oXXjV1ZlP admitted=1791203359036 送模型=1791203359194 差=158ms step=1 首工具=null end=1791203363095(stop)
  - ses_ef3f8262cffeO4gH3oXXjV1ZlP#8 ses=ses_ef3f8262cffeO4gH3oXXjV1ZlP admitted=1791203378109 送模型=1791203378254 差=145ms step=1 首工具=null end=1791203381872(stop)
  - ses_ef3f8262cffeO4gH3oXXjV1ZlP#9 ses=ses_ef3f8262cffeO4gH3oXXjV1ZlP admitted=1791203396289 送模型=1791203396462 差=173ms step=1 首工具=null end=1791203400123(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/764（截断 700），根 9 个，深度不可判（孤儿/环）0 个
  -  session_1791203190384_52oi9dn2g 核=ses_ef3f8262cffeO4gH3oXXjV1ZlP origin=user status=idle name=未命名
  - # session_1791203249480_k5x0dil1f 核=ses_ef3f77db7ffeN05DFLy64K3XmC origin=delegation status=succeeded name=统计 modules 顶层 .py 数量
  -  session_1791203181301_isznotxkj 核= origin=user status=idle name=未命名
  -  session_1791203172222_81bvvo4am 核= origin=user status=idle name=未命名
  -  session_1791203166877_544uiyj13 核= origin=user status=idle name=未命名
  -  session_1791203079514_pg58fqbdl 核= origin=user status=idle name=未命名
  -  session_1791203070421_oaebv0rrs 核= origin=user status=idle name=未命名
  -  session_1791203061333_b7m1i5vxv 核= origin=user status=idle name=未命名
  - # session_1791202936563_ix4qh3nz0 核=ses_ef5ac3a81ffeUAQcVuX5SyPiUa origin=delegation status=idle name=F17 Task1 E2 opencode对标 (@general subagent)
  - # session_1791202936556_timsctunp 核=ses_ef5a7395affeCS8LnGTXY8qA2g origin=delegation status=idle name=F21 E2 调研：monaco 默认面治理 (@general subagent)
  - # session_1791202936546_rw5uxyzjg 核=ses_ef5ac74f5ffe6FYiyKP6NpEkOP origin=delegation status=idle name=F17 Task0+6 基线与二次规划 (@general subagent)
  - # session_1791202936537_rv7p59066 核=ses_ef5a6b937ffeSRHCyByeBm1DuS origin=delegation status=idle name=F21 E3 调研：终端可读性 (@general subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 21 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef3f8262cffeO4gH3oXXjV1ZlP [kernel] idle→busy @1791203343355（session.status）
  - ses_ef3f8262cffeO4gH3oXXjV1ZlP [kernel] busy→idle @1791203345091（session.status）
  - ses_ef3f8262cffeO4gH3oXXjV1ZlP [kernel] idle→busy @1791203359194（session.status）
  - ses_ef3f8262cffeO4gH3oXXjV1ZlP [kernel] busy→idle @1791203363290（session.status）
  - ses_ef3f8262cffeO4gH3oXXjV1ZlP [kernel] idle→busy @1791203378254（session.status）
  - ses_ef3f8262cffeO4gH3oXXjV1ZlP [kernel] busy→idle @1791203382120（session.status）
  - ses_ef3f8262cffeO4gH3oXXjV1ZlP [kernel] idle→busy @1791203396462（session.status）
  - ses_ef3f8262cffeO4gH3oXXjV1ZlP [kernel] busy→idle @1791203400372（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=598 p50=727 p99=727 max=727 B
  - message.updated: n=66 min=365 p50=571 p99=651 max=651 B
  - session.next.text.started: n=18 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=32 min=598 p50=674 p99=886 max=886 B
  - session.status: n=51 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=21 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=12 min=243 p50=243 p99=243 max=243 B
事件总数 1119
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=175ms p95=175ms max=175ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 40
  - [orphan] parent_not_in_nodes: parentId=session_1791202935754_jd86xlevz 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791202936045_x4kllnz8a 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791202935754_jd86xlevz 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791202936045_x4kllnz8a 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791202936045_x4kllnz8a 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791202936077_uh6arbalh 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791202935926_0u4dnoryy 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791202935773_ia6gzr79z 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791202935926_0u4dnoryy 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791202936045_x4kllnz8a 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 165 条，seq 游标 241，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 119 / 聚合 883（使 seq 洞可解释）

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
