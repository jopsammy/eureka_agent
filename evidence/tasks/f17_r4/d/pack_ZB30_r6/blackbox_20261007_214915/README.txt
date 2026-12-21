eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T13:49:15.385Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:06:52
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=544ms，T_path_ok=1500ms，判定时刻 2026-10-07T13:49:15.385Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T13:49:15.162Z（reportAge=223ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 544ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 211 次，最长 508ms，p50=126ms p99=484ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T13:44:38.461Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T13:49:15.160Z
链位 2 核 KRL: ACTIVE，末次应答 14ms，asOf 2026-10-07T13:49:15.160Z
链位 3 桥 BRG: ACTIVE，末次应答 144ms，asOf 2026-10-07T13:49:15.160Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T13:49:15.160Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T13:49:15.160Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T13:49:15.160Z
核 KRL: ACTIVE，末次应答 14ms，asOf 2026-10-07T13:49:15.160Z
桥 BRG: ACTIVE，末次应答 144ms，asOf 2026-10-07T13:49:15.160Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T13:49:15.160Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T13:49:15.160Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-07T13:44:33.803Z

模块活跃矩阵
------------
U0: UNKNOWN，末次活动 null，原因: tcp_timeout（超时未应答）
U1: UNKNOWN，末次活动 null，原因: tcp_timeout（超时未应答）
U2: UNKNOWN，末次活动 null，原因: tcp_timeout（超时未应答）
U3: UNKNOWN，末次活动 null，原因: tcp_timeout（超时未应答）
U6: UNKNOWN，末次活动 null，原因: tcp_timeout（超时未应答）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T13:49:15.162Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_timeout（超时未应答））
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 7 条，采样口径=recent_main_fallback
  - 核=ses_ee961384fffeR15LbtY9e6b1Z0 行=session_1791380867639_rs3lnzzzz Count py files in modules/delegation/succeeded
  - 核=ses_eeae60be9ffeYYj8pjwbaM1Wfz 行=session_1791380675979_7hslircv1 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_eeae61d22ffe2jEyo0qs6wE2XD 行=session_1791380675949_1iziga25n f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_eeae30269ffexv36xweMhTI4fj 行=session_1791380675960_h8t4kxd83 GN-004/governance/idle
  - 核=ses_eeae61bc7ffeaospBs0dTAaHOZ 行=session_1791380676003_jclcnqtd4 f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_eeae7d038ffe9Vj9CjoFQ94UaH 行=session_1791380676021_uykh39h5j 统计modules目录py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eeae9578dffesMpyVh8s6LxdMV 行=session_1791380676032_nkomzj4z9 统计modules目录py文件数 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 7 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee961cf2fffefWr1lzNypKThzh#1 ses=ses_ee961cf2fffefWr1lzNypKThzh admitted=1791380830279 送模型=1791380830288 差=9ms step=null 首工具=null end=进行中
  - ses_ee961cf2fffefWr1lzNypKThzh#2 ses=ses_ee961cf2fffefWr1lzNypKThzh admitted=1791380845384 送模型=1791380845425 差=41ms step=1 首工具=null end=1791380847839(stop)
  - ses_ee961cf2fffefWr1lzNypKThzh#3 ses=ses_ee961cf2fffefWr1lzNypKThzh admitted=1791380862522 送模型=1791380862573 差=51ms step=2 首工具=1791380870026 end=1791380878635(stop)
  - ses_ee961384fffeR15LbtY9e6b1Z0#4 ses=ses_ee961384fffeR15LbtY9e6b1Z0 admitted=1791380870105 送模型=1791380870197 差=92ms step=2 首工具=1791380871050 end=1791380873662(stop)
  - ses_ee961cf2fffefWr1lzNypKThzh#5 ses=ses_ee961cf2fffefWr1lzNypKThzh admitted=1791380906150 送模型=1791380906335 差=185ms step=1 首工具=null end=1791380909757(stop)
  - ses_ee961cf2fffefWr1lzNypKThzh#6 ses=ses_ee961cf2fffefWr1lzNypKThzh admitted=1791380925725 送模型=1791380925885 差=160ms step=1 首工具=null end=1791380929142(stop)
  - ses_ee961cf2fffefWr1lzNypKThzh#7 ses=ses_ee961cf2fffefWr1lzNypKThzh admitted=1791380944953 送模型=1791380945131 差=178ms step=1 首工具=null end=1791380948477(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/764（截断 700），根 31 个，深度不可判（孤儿/环）0 个
  -  session_1791380815648_9fn27shr4 核=ses_ee961cf2fffefWr1lzNypKThzh origin=user status=idle name=未命名
  - # session_1791380867639_rs3lnzzzz 核=ses_ee961384fffeR15LbtY9e6b1Z0 origin=delegation status=succeeded name=Count py files in modules
  -  session_1791380806576_nnd52k2y7 核= origin=user status=idle name=未命名
  -  session_1791380797506_87igaiqbc 核= origin=user status=idle name=未命名
  -  session_1791380792450_0y1g5x22v 核= origin=user status=idle name=未命名
  -  session_1791380704765_22rp90rax 核= origin=user status=idle name=未命名
  -  session_1791380695692_v1tzfvcd6 核= origin=user status=idle name=未命名
  -  session_1791380686616_a5ban2zly 核= origin=user status=idle name=未命名
  -  session_1791380681029_htktujlbf 核= origin=user status=idle name=未命名
  -  session_1791380676042_b1zpcwhe3 核=ses_eeaeaa4e7ffezbu1cv9jLb7J2k origin=user status=idle name=写入 S2:步4 状态锚点 JSON 文件
  - # session_1791380676032_nkomzj4z9 核=ses_eeae9578dffesMpyVh8s6LxdMV origin=delegation status=idle name=统计modules目录py文件数 (@explore subagent)
  - # session_1791380676021_uykh39h5j 核=ses_eeae7d038ffe9Vj9CjoFQ94UaH origin=delegation status=idle name=统计modules目录py文件数 (@explore subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 16 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee961384fffeR15LbtY9e6b1Z0 [kernel] busy→idle @1791380873747（session.status）
  - ses_ee961cf2fffefWr1lzNypKThzh [kernel] busy→idle @1791380878711（session.status）
  - ses_ee961cf2fffefWr1lzNypKThzh [kernel] idle→busy @1791380906335（session.status）
  - ses_ee961cf2fffefWr1lzNypKThzh [kernel] busy→idle @1791380909833（session.status）
  - ses_ee961cf2fffefWr1lzNypKThzh [kernel] idle→busy @1791380925885（session.status）
  - ses_ee961cf2fffefWr1lzNypKThzh [kernel] busy→idle @1791380929232（session.status）
  - ses_ee961cf2fffefWr1lzNypKThzh [kernel] idle→busy @1791380945131（session.status）
  - ses_ee961cf2fffefWr1lzNypKThzh [kernel] busy→idle @1791380948523（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=6 min=80 p50=80 p99=80 max=80 B
  - plugin.added: n=270 min=87 p50=93 p99=108 max=108 B
  - catalog.updated: n=12 min=79 p50=79 p99=79 max=79 B
  - reference.updated: n=6 min=81 p50=81 p99=81 max=81 B
  - integration.updated: n=6 min=83 p50=83 p99=83 max=83 B
  - session.created: n=2 min=613 p50=616 p99=616 max=616 B
  - message.updated: n=45 min=365 p50=571 p99=649 max=649 B
  - session.next.text.started: n=13 min=225 p50=225 p99=225 max=225 B
事件总数 1650
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=15ms p95=15ms max=15ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 1
  - [orphan] parent_not_in_nodes: parentId=session_1791380675474_559z0qq4c 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 580，首行 seq 108，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 351 / 聚合 1182（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 516ms
核 KRL: FAILED，就绪耗时 516ms
桥 BRG: IDLE，就绪耗时 516ms
渲 RND: ACTIVE，就绪耗时 516ms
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
