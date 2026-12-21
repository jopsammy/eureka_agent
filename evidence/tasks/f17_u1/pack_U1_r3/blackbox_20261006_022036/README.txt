eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T18:20:36.495Z
主进程 uptime: 00:06:07
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=512ms，T_path_ok=1500ms，判定时刻 2026-10-05T18:20:36.495Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T18:20:36.275Z（reportAge=220ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 512ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 147 次，最长 479ms，p50=124ms p99=385ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T18:16:44.809Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=3 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T18:20:36.274Z
链位 2 核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-05T18:20:36.274Z
链位 3 桥 BRG: ACTIVE，末次应答 2ms，asOf 2026-10-05T18:20:36.274Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T18:20:36.274Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T18:20:36.274Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T18:20:36.274Z
核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-05T18:20:36.274Z
桥 BRG: ACTIVE，末次应答 2ms，asOf 2026-10-05T18:20:36.274Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T18:20:36.274Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T18:20:36.274Z，启用条件: watcher_host_enabled===true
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
M8: IDLE，末次活动 2026-10-05T18:20:36.275Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=15920s
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_ef2b58304ffed2T9Tf2Ym2NFjS 行=session_1791224367950_7g65q4hps 统计modules目录py文件数/delegation/succeeded
  - 核=ses_ef2b58d36ffek8LRXfjdpnX1hE 行=session_1791224355122_dnqkcwtu0 f20-l3 gn004 probe (@general subagent)/delegation/idle
  - 核=ses_ef2b5d4e5ffexzuM8637lqeGpM 行=session_1791224330649_u96xfxvp4 f20-l3 nested probe (@general subagent)/delegation/idle
  - 核=ses_ef2b6193affefzsvUvvxSpvwG5 行=session_1791224311411_kj8ic0hi2 f20-l3 probe c1a (@general subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 14 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef2b5d4e5ffexzuM8637lqeGpM#7 ses=ses_ef2b5d4e5ffexzuM8637lqeGpM admitted=1791224330935 送模型=1791224331045 差=110ms step=1 首工具=null end=1791224333839(stop)
  - ses_ef2b596a7ffeXs3BqjbGg0IKPk#8 ses=ses_ef2b596a7ffeXs3BqjbGg0IKPk admitted=1791224343095 送模型=1791224343607 差=512ms step=2 首工具=1791224355114 end=1791224378526(stop)
  - ses_ef2b58d36ffek8LRXfjdpnX1hE#9 ses=ses_ef2b58d36ffek8LRXfjdpnX1hE admitted=1791224355301 送模型=1791224355488 差=187ms step=1 首工具=null end=1791224361162(stop)
  - ses_ef2b66198ffeI0HvvqcpgryVZw#10 ses=ses_ef2b66198ffeI0HvvqcpgryVZw admitted=1791224355936 送模型=1791224356169 差=233ms step=2 首工具=1791224367847 end=1791224402803(stop)
  - ses_ef2b58304ffed2T9Tf2Ym2NFjS#11 ses=ses_ef2b58304ffed2T9Tf2Ym2NFjS admitted=1791224368149 送模型=1791224368318 差=169ms step=3 首工具=1791224381146 end=1791224398309(stop)
  - ses_ef2b55275ffezYTnnRtDeAHfV6#12 ses=ses_ef2b55275ffezYTnnRtDeAHfV6 admitted=1791224403636 送模型=1791224403992 差=356ms step=2 首工具=1791224409688 end=1791224414819(stop)
  - ses_ef2b51a3effevmPY2Wx7xU9SmI#13 ses=ses_ef2b51a3effevmPY2Wx7xU9SmI admitted=1791224415553 送模型=1791224415773 差=220ms step=2 首工具=1791224419783 end=1791224422490(stop)
  - ses_ef2b4e1d2fferC4irK3pwy5nMM#14 ses=ses_ef2b4e1d2fferC4irK3pwy5nMM admitted=1791224423353 送模型=1791224423613 差=260ms step=2 首工具=1791224435257 end=1791224435257(tool-calls)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/766（截断 702），根 28 个，深度不可判（孤儿/环）0 个
  -  session_1791224423212_gf0hrc5jq 核=ses_ef2b4e1d2fferC4irK3pwy5nMM origin=user status=idle name=New session - 2026-10-05T18:19:49.165Z
  -  session_1791224415369_lqjekkxpd 核=ses_ef2b51a3effevmPY2Wx7xU9SmI origin=user status=idle name=New session - 2026-10-05T18:19:34.721Z
  -  session_1791224403493_dhf7gqucc 核=ses_ef2b55275ffezYTnnRtDeAHfV6 origin=user status=idle name=New session - 2026-10-05T18:19:20.330Z
  -  session_1791224209438_z3s9u97bd 核=ses_ef2b66198ffeI0HvvqcpgryVZw origin=user status=idle name=未命名
  - # session_1791224367950_7g65q4hps 核=ses_ef2b58304ffed2T9Tf2Ym2NFjS origin=delegation status=succeeded name=统计modules目录py文件数
  - # session_1791224355122_dnqkcwtu0 核=ses_ef2b58d36ffek8LRXfjdpnX1hE origin=delegation status=idle name=f20-l3 gn004 probe (@general subagent)
  -  session_1791224343060_qtcw2hdr9 核=ses_ef2b596a7ffeXs3BqjbGg0IKPk origin=user status=idle name=New session - 2026-10-05T18:19:02.872Z
  - ## session_1791224330649_u96xfxvp4 核=ses_ef2b5d4e5ffexzuM8637lqeGpM origin=delegation status=idle name=f20-l3 nested probe (@general subagent)
  - # session_1791224311411_kj8ic0hi2 核=ses_ef2b6193affefzsvUvvxSpvwG5 origin=delegation status=idle name=f20-l3 probe c1a (@general subagent)
  -  session_1791224308042_hi27pd5fh 核=ses_ef2b61f1affe5uDDwvRDL9IKPp origin=user status=idle name=New session - 2026-10-05T18:18:27.941Z
  -  session_1791224261820_ia2f1xrus 核=ses_ef2b6d352ffeHtXuJOZGWGeGro origin=user status=idle name=New session - 2026-10-05T18:17:41.805Z
  - # session_1791224092389_m4kbi0lzr 核=ses_efd0d9d85ffeyyxFigvobzRoRP origin=governance status=idle name=Homura
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 35 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef2b58304ffed2T9Tf2Ym2NFjS [lifecycle] spawned→finished @1791224398605（subagent-finish）
  - ses_ef2b58304ffed2T9Tf2Ym2NFjS [kernel] busy→idle @1791224398615（session.status）
  - ses_ef2b66198ffeI0HvvqcpgryVZw [kernel] busy→idle @1791224403101（session.status）
  - ses_ef2b55275ffezYTnnRtDeAHfV6 [kernel] null→busy @1791224403992（session.status）
  - ses_ef2b55275ffezYTnnRtDeAHfV6 [kernel] busy→idle @1791224415160（session.status）
  - ses_ef2b51a3effevmPY2Wx7xU9SmI [kernel] null→busy @1791224415773（session.status）
  - ses_ef2b51a3effevmPY2Wx7xU9SmI [kernel] busy→idle @1791224422805（session.status）
  - ses_ef2b4e1d2fferC4irK3pwy5nMM [kernel] null→busy @1791224423613（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=11 min=543 p50=546 p99=624 max=624 B
  - session.updated: n=68 min=611 p50=693 p99=783 max=783 B
  - message.updated: n=121 min=364 p50=571 p99=650 max=650 B
  - session.next.text.started: n=27 min=225 p50=225 p99=225 max=225 B
  - session.status: n=87 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=37 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=24 min=243 p50=243 p99=243 max=243 B
事件总数 2031
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=4 p50=101ms p95=140ms max=140ms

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
  - [orphan] parent_not_in_nodes: parentId=session_1791224091933_wsc9kfhwz 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 502，首行 seq 213，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 226 / 聚合 1553（使 seq 洞可解释）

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
