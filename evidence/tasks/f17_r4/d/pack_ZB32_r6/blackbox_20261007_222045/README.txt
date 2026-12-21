eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T14:20:45.336Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:07:02
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=514ms，T_path_ok=1500ms，判定时刻 2026-10-07T14:20:45.336Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T14:20:44.958Z（reportAge=378ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 514ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 403 次，最长 295ms，p50=70ms p99=254ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T14:15:58.854Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T14:20:44.957Z
链位 2 核 KRL: ACTIVE，末次应答 8ms，asOf 2026-10-07T14:20:44.957Z
链位 3 桥 BRG: FAILED，末次应答 12ms，asOf 2026-10-07T14:20:44.957Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T14:20:44.957Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T14:20:44.957Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T14:20:44.957Z
核 KRL: ACTIVE，末次应答 8ms，asOf 2026-10-07T14:20:44.957Z
桥 BRG: FAILED，末次应答 12ms，asOf 2026-10-07T14:20:44.957Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T14:20:44.957Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T14:20:44.957Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 1ms，asOf 2026-10-07T14:15:52.623Z

模块活跃矩阵
------------
U0: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U1: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U2: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U3: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U6: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T14:20:44.958Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_ee9444539ffe15ehxcOob5Ajon 行=session_1791382764625_774iwums2 统计 modules 目录 py 文件数/delegation/succeeded
  - 核=ses_eeae60be9ffeYYj8pjwbaM1Wfz 行=session_1791382556750_cpfnzgc3h 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_eeae61d22ffe2jEyo0qs6wE2XD 行=session_1791382556729_02nvq4u03 f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_eeae30269ffexv36xweMhTI4fj 行=session_1791382556737_bw2w6wjzz GN-004/governance/idle
  - 核=ses_eeae61bc7ffeaospBs0dTAaHOZ 行=session_1791382556771_a0m7zywqi f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_eeae7b4bfffeI35lfrIgLm2b0k 行=session_1791382556723_eiyffqp1o GN-004/governance/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 7 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee9451d59ffen8j1h8NWk9yCiB#1 ses=ses_ee9451d59ffen8j1h8NWk9yCiB admitted=1791382710715 送模型=1791382710725 差=10ms step=null 首工具=null end=进行中
  - ses_ee9451d59ffen8j1h8NWk9yCiB#2 ses=ses_ee9451d59ffen8j1h8NWk9yCiB admitted=1791382725603 送模型=1791382725629 差=26ms step=1 首工具=null end=1791382728221(stop)
  - ses_ee9451d59ffen8j1h8NWk9yCiB#3 ses=ses_ee9451d59ffen8j1h8NWk9yCiB admitted=1791382744159 送模型=1791382744185 差=26ms step=null 首工具=null end=进行中
  - ses_ee9451d59ffen8j1h8NWk9yCiB#4 ses=ses_ee9451d59ffen8j1h8NWk9yCiB admitted=1791382757330 送模型=1791382757394 差=64ms step=2 首工具=1791382778411 end=1791382790566(stop)
  - ses_ee9444539ffe15ehxcOob5Ajon#5 ses=ses_ee9444539ffe15ehxcOob5Ajon admitted=1791382778531 送模型=1791382778548 差=17ms step=3 首工具=1791382781293 end=1791382785960(stop)
  - ses_ee9451d59ffen8j1h8NWk9yCiB#6 ses=ses_ee9451d59ffen8j1h8NWk9yCiB admitted=1791382825450 送模型=1791382825491 差=41ms step=null 首工具=null end=进行中
  - ses_ee9451d59ffen8j1h8NWk9yCiB#7 ses=ses_ee9451d59ffen8j1h8NWk9yCiB admitted=1791382840331 送模型=1791382840388 差=57ms step=null 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/764（截断 700），根 32 个，深度不可判（孤儿/环）0 个
  -  session_1791382696194_1zlaiuv6b 核=ses_ee9451d59ffen8j1h8NWk9yCiB origin=user status=idle name=未命名
  - # session_1791382764625_774iwums2 核=ses_ee9444539ffe15ehxcOob5Ajon origin=delegation status=succeeded name=统计 modules 目录 py 文件数
  -  session_1791382687124_a0h3gt3b8 核= origin=user status=idle name=未命名
  -  session_1791382678057_mxku23a52 核= origin=user status=idle name=未命名
  -  session_1791382672990_43z2hv6lc 核= origin=user status=idle name=未命名
  -  session_1791382585433_w9poy1s70 核= origin=user status=idle name=未命名
  -  session_1791382576335_tlt94tfkj 核= origin=user status=idle name=未命名
  -  session_1791382567262_620u4w9v6 核= origin=user status=idle name=未命名
  -  session_1791382561428_cx8lgukqh 核= origin=user status=idle name=未命名
  - # session_1791382556771_a0m7zywqi 核=ses_eeae61bc7ffeaospBs0dTAaHOZ origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - # session_1791382556729_02nvq4u03 核=ses_eeae61d22ffe2jEyo0qs6wE2XD origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791382556737_bw2w6wjzz 核=ses_eeae30269ffexv36xweMhTI4fj origin=governance status=idle name=GN-004
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 16 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee9444539ffe15ehxcOob5Ajon [kernel] null→busy @1791382778548（session.status）
  - ses_ee9444539ffe15ehxcOob5Ajon [lifecycle] spawned→finished @1791382786018（subagent-finish）
  - ses_ee9444539ffe15ehxcOob5Ajon [kernel] busy→idle @1791382786019（session.status）
  - ses_ee9451d59ffen8j1h8NWk9yCiB [kernel] busy→idle @1791382790644（session.status）
  - ses_ee9451d59ffen8j1h8NWk9yCiB [kernel] idle→busy @1791382825491（session.status）
  - ses_ee9451d59ffen8j1h8NWk9yCiB [kernel] busy→idle @1791382825535（session.status）
  - ses_ee9451d59ffen8j1h8NWk9yCiB [kernel] idle→busy @1791382840388（session.status）
  - ses_ee9451d59ffen8j1h8NWk9yCiB [kernel] busy→idle @1791382840420（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=6 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=615 p50=626 p99=626 max=626 B
  - message.updated: n=34 min=365 p50=571 p99=651 max=651 B
  - session.next.text.started: n=10 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=17 min=615 p50=685 p99=785 max=785 B
  - session.status: n=33 min=141 p50=141 p99=141 max=141 B
  - session.error: n=8 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=9 min=133 p50=133 p99=133 max=133 B
事件总数 2174
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=34ms p95=34ms max=34ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 1
  - [orphan] parent_not_in_nodes: parentId=session_1791382556372_lujiih26g 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 347，首行 seq 21，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 150 / 聚合 1928（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 503ms
核 KRL: FAILED，就绪耗时 503ms
桥 BRG: FAILED，就绪耗时 503ms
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
