eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T12:12:40.200Z
主进程 uptime: 00:08:05
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=514ms，T_path_ok=1500ms，判定时刻 2026-10-05T12:12:40.200Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T12:12:39.686Z（reportAge=514ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 514ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 406 次，最长 511ms，p50=144ms p99=481ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T12:06:49.274Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=8 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:12:39.686Z
链位 2 核 KRL: ACTIVE，末次应答 58ms，asOf 2026-10-05T12:12:39.686Z
链位 3 桥 BRG: ACTIVE，末次应答 59ms，asOf 2026-10-05T12:12:39.686Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:12:39.686Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T12:12:39.686Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:12:39.686Z
核 KRL: ACTIVE，末次应答 58ms，asOf 2026-10-05T12:12:39.686Z
桥 BRG: ACTIVE，末次应答 59ms，asOf 2026-10-05T12:12:39.686Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T12:12:39.686Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T12:12:39.686Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-05T12:06:44.789Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-05T12:06:44.153Z
U1: IDLE，末次活动 2026-10-05T11:56:34.454Z
U2: IDLE，末次活动 2026-10-05T12:04:52.359Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T12:12:39.686Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_ef4074314ffeFluWwfs8le3aPh 行=session_1791202217689_esqzw0xto 统计modules顶层py文件数/delegation/succeeded
  - 核=ses_ef5974859ffeebIGRJu9QIDERH 行=session_1791201897452_d1grbnojt GN-004/governance/idle
  - 核=ses_ef5465176ffeAyAwQe0BzqAUax 行=session_1791201897259_yrgj2zn9c nested eureka subagent test (@eureka subagent)/delegation/idle
  - 核=ses_ef5316ea8ffe1dYMiOgXClPGcC 行=session_1791201897213_vevqaiupu 三层嵌套链第3层任务 (@general subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 9 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef40816b4ffecKqNiobYWXZDIN#2 ses=ses_ef40816b4ffecKqNiobYWXZDIN admitted=1791202191794 送模型=1791202192019 差=225ms step=1 首工具=null end=1791202196992(stop)
  - ses_ef40816b4ffecKqNiobYWXZDIN#3 ses=ses_ef40816b4ffecKqNiobYWXZDIN admitted=1791202211872 送模型=1791202212074 差=202ms step=2 首工具=1791202217613 end=1791202229757(stop)
  - ses_ef4074314ffeFluWwfs8le3aPh#4 ses=ses_ef4074314ffeFluWwfs8le3aPh admitted=1791202217836 送模型=1791202218132 差=296ms step=2 首工具=1791202222557 end=1791202226227(stop)
  - ses_ef40816b4ffecKqNiobYWXZDIN#5 ses=ses_ef40816b4ffecKqNiobYWXZDIN admitted=1791202252426 送模型=1791202252616 差=190ms step=2 首工具=1791202253393 end=1791202264933(stop)
  - ses_ef40816b4ffecKqNiobYWXZDIN#6 ses=ses_ef40816b4ffecKqNiobYWXZDIN admitted=1791202285972 送模型=1791202286265 差=293ms step=1 首工具=null end=1791202294028(stop)
  - ses_ef40816b4ffecKqNiobYWXZDIN#7 ses=ses_ef40816b4ffecKqNiobYWXZDIN admitted=1791202312224 送模型=1791202312412 差=188ms step=1 首工具=null end=1791202317368(stop)
  - ses_ef40816b4ffecKqNiobYWXZDIN#8 ses=ses_ef40816b4ffecKqNiobYWXZDIN admitted=1791202332840 送模型=1791202332981 差=141ms step=1 首工具=null end=1791202337190(stop)
  - ses_ef40816b4ffecKqNiobYWXZDIN#9 ses=ses_ef40816b4ffecKqNiobYWXZDIN admitted=1791202352276 送模型=1791202352474 差=198ms step=1 首工具=null end=1791202353574(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/764（截断 700），根 12 个，深度不可判（孤儿/环）0 个
  -  session_1791202145849_vgsx9i88t 核=ses_ef40816b4ffecKqNiobYWXZDIN origin=user status=idle name=未命名
  - # session_1791202217689_esqzw0xto 核=ses_ef4074314ffeFluWwfs8le3aPh origin=delegation status=succeeded name=统计modules顶层py文件数
  -  session_1791202136739_ajpjapdlc 核= origin=user status=idle name=未命名
  -  session_1791202127661_q7x3ub2vg 核= origin=user status=idle name=未命名
  -  session_1791202122603_4vfbyd4ke 核= origin=user status=idle name=未命名
  -  session_1791202035209_yybbhij9e 核= origin=user status=idle name=未命名
  -  session_1791202026125_hvvf2kgnc 核= origin=user status=idle name=未命名
  -  session_1791202017054_n028sg8q1 核= origin=user status=idle name=未命名
  -  session_1791201897561_zdli272sx 核=ses_ef79c282affexdal4a2X7Ji8NV origin=user status=idle name=进展树数据保鲜 Skill 说明
  -  session_1791201897553_enx1bj8b8 核=ses_ef5b39850ffeeWU7mUPVS1yU4c origin=user status=idle name=New session - 2026-10-05T04:22:21.871Z
  -  session_1791201897545_6f7gzxqdv 核=ses_ef5b277b3ffeo941jLrw3fbQzG origin=user status=idle name=New session - 2026-10-05T04:23:35.756Z
  - # session_1791201897535_o8tlfn4pw 核=ses_ef5ac3a81ffeUAQcVuX5SyPiUa origin=delegation status=idle name=F17 Task1 E2 opencode对标 (@general subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 20 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef40816b4ffecKqNiobYWXZDIN [kernel] idle→busy @1791202286265（session.status）
  - ses_ef40816b4ffecKqNiobYWXZDIN [kernel] busy→idle @1791202294203（session.status）
  - ses_ef40816b4ffecKqNiobYWXZDIN [kernel] idle→busy @1791202312412（session.status）
  - ses_ef40816b4ffecKqNiobYWXZDIN [kernel] busy→idle @1791202317645（session.status）
  - ses_ef40816b4ffecKqNiobYWXZDIN [kernel] idle→busy @1791202332981（session.status）
  - ses_ef40816b4ffecKqNiobYWXZDIN [kernel] busy→idle @1791202337411（session.status）
  - ses_ef40816b4ffecKqNiobYWXZDIN [kernel] idle→busy @1791202352474（session.status）
  - ses_ef40816b4ffecKqNiobYWXZDIN [kernel] busy→idle @1791202353879（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=598 p50=728 p99=728 max=728 B
  - message.updated: n=66 min=365 p50=571 p99=648 max=648 B
  - session.next.text.started: n=18 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=32 min=598 p50=680 p99=886 max=886 B
  - session.status: n=51 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=21 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=12 min=243 p50=243 p99=243 max=243 B
事件总数 1129
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=74ms p95=74ms max=74ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 37
  - [orphan] parent_not_in_nodes: parentId=session_1791201896725_vkum7fach 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791201897025_3jicl3mp4 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791201896725_vkum7fach 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791201897025_3jicl3mp4 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791201897025_3jicl3mp4 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791201897059_mmqcnqttm 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791201896898_iceuob1iz 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791201896743_iv2vv2j4s 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791201896898_iceuob1iz 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791201897025_3jicl3mp4 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 166 条，seq 游标 242，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 119 / 聚合 892（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 506ms
核 KRL: ACTIVE，就绪耗时 506ms
桥 BRG: IDLE，就绪耗时 506ms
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
