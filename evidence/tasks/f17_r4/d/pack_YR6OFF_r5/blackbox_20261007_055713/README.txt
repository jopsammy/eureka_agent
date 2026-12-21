eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T21:57:13.332Z
主进程 uptime: 00:06:31
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=9f55b22a509b260d8f8e449f8780747f

链与链线
--------
链线形态: continuous（PULSE AGE=541ms，T_path_ok=1500ms，判定时刻 2026-10-06T21:57:13.332Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T21:57:12.807Z（reportAge=525ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 541ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 181 次，最长 347ms，p50=105ms p99=333ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T21:53:21.796Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=5 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T21:57:13.321Z
链位 2 核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-06T21:57:13.321Z
链位 3 桥 BRG: FAILED，末次应答 1ms，asOf 2026-10-06T21:57:13.321Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T21:57:13.321Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T21:57:13.321Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T21:57:13.321Z
核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-06T21:57:13.321Z
桥 BRG: FAILED，末次应答 1ms，asOf 2026-10-06T21:57:13.321Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T21:57:13.321Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T21:57:13.321Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-06T21:53:01.497Z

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
M8: IDLE，末次活动 2026-10-06T21:57:12.807Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 14 条，采样口径=recent_main_fallback
  - 核=ses_f0f95e53dffe2LUF6XisNItKVt 行=session_1790739880777_s3h7s0hdf Web search OpenAI release/delegation/idle
  - 核=ses_f0f26c108ffedKSGF8X6zF3J0I 行=session_1790747164473_eoiluyio9 Count py files in modules/delegation/idle
  - 核=ses_f0f26bfbdffe0UxSkcH8ZIaXsc 行=session_1790747164791_f5dacjw3q Count py files in test_reports/delegation/idle
  - 核=ses_eecc91844ffeFjEe7neTUrzkhL 行=session_1791323728744_lgydd2ijq 统计modules顶层py文件/delegation/succeeded
  - 核=ses_eecc888faffeKMk3ZSW8SMK0OO 行=session_1791323764652_quqexm0st 统计modules顶层py文件/delegation/succeeded
  - 核=ses_eecc7d73affeCEa7e7tsYBHcSD 行=session_1791323810160_98scrq3x8 统计modules顶层py文件/delegation/succeeded
  - 核=ses_eeeb70188ffeaNskoooS4arU5G 行=session_1791323583851_73t5pxjaj f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeeb70639ffe1RnEZOTnGNpgGh 行=session_1791323583857_ssprane6m f20w6-bg-b (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_f0f968ad3ffe8fQQt199wieJjn#1 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791323676792 送模型=1791323676999 差=207ms step=null 首工具=null end=进行中
  - ses_f0f968ad3ffe8fQQt199wieJjn#2 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791323693677 送模型=1791323693915 差=238ms step=1 首工具=null end=1791323705685(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#3 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791323725596 送模型=1791323725825 差=229ms step=2 首工具=1791323729998 end=1791323741815(stop)
  - ses_eecc91844ffeFjEe7neTUrzkhL#4 ses=ses_eecc91844ffeFjEe7neTUrzkhL admitted=1791323730280 送模型=1791323730456 差=176ms step=3 首工具=1791323732548 end=1791323737972(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#5 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791323762476 送模型=1791323762687 差=211ms step=2 首工具=1791323766842 end=1791323787882(stop)
  - ses_eecc888faffeKMk3ZSW8SMK0OO#6 ses=ses_eecc888faffeKMk3ZSW8SMK0OO admitted=1791323767242 送模型=1791323767427 差=185ms step=3 首工具=1791323775244 end=1791323784440(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#7 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791323808062 送模型=1791323808265 差=203ms step=2 首工具=1791323812376 end=1791323822934(stop)
  - ses_eecc7d73affeCEa7e7tsYBHcSD#8 ses=ses_eecc7d73affeCEa7e7tsYBHcSD admitted=1791323812678 送模型=1791323812963 差=285ms step=3 首工具=1791323815034 end=1791323819171(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/758（截断 694），根 28 个，深度不可判（孤儿/环）0 个
  -  session_1790739802504_oy505msi7 核=ses_f0f968ad3ffe8fQQt199wieJjn origin=user status=idle name=未命名
  - # session_1791323810160_98scrq3x8 核=ses_eecc7d73affeCEa7e7tsYBHcSD origin=delegation status=succeeded name=统计modules顶层py文件
  - # session_1791323764652_quqexm0st 核=ses_eecc888faffeKMk3ZSW8SMK0OO origin=delegation status=succeeded name=统计modules顶层py文件
  - # session_1791323728744_lgydd2ijq 核=ses_eecc91844ffeFjEe7neTUrzkhL origin=delegation status=succeeded name=统计modules顶层py文件
  - # session_1791323583857_ssprane6m 核=ses_eeeb70639ffe1RnEZOTnGNpgGh origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791323583851_73t5pxjaj 核=ses_eeeb70188ffeaNskoooS4arU5G origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791323583841_tw9st8pi6 核=ses_eeeb71b46ffeTzlyNPyc2hc4Hu origin=user status=idle name=F20W6 三步顺序子代理执行验证
  -  session_1791323583833_7k9gy2mmp 核=ses_eee66004affe3hEjR8toc0fvJ5 origin=user status=idle name=写入 health_check 状态锚点文件
  - # session_1791323583826_kb06qkqvf 核=ses_eee63be92ffevvekHw0uUvH6W2 origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791323583819_hsj38inl8 核=ses_eee63b7f1ffePB6MJP4krfFNfZ origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791323583812_vylj737jc 核=ses_eee63b102ffewEtEmZEKaL9ZVk origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791323583806_v5p0kwyjp 核=ses_eee63d4dfffeVSE1rOrlWcsELQ origin=user status=idle name=三步顺序执行 task 子任务并报告结果
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 23 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791323788193（session.status）
  - ses_eecc888faffeKMk3ZSW8SMK0OO [coordinator] running→succeeded @1791323798236（coordinator.diff）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791323808265（session.status）
  - ses_eecc7d73affeCEa7e7tsYBHcSD [lifecycle] null→spawned @1791323812445（subagent-start）
  - ses_eecc7d73affeCEa7e7tsYBHcSD [kernel] null→busy @1791323812963（session.status）
  - ses_eecc7d73affeCEa7e7tsYBHcSD [lifecycle] spawned→finished @1791323819375（subagent-finish）
  - ses_eecc7d73affeCEa7e7tsYBHcSD [kernel] busy→idle @1791323819397（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791323823167（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=5 min=80 p50=80 p99=80 max=80 B
  - message.updated: n=79 min=365 p50=573 p99=650 max=650 B
  - session.next.text.started: n=15 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=34 min=685 p50=709 p99=777 max=777 B
  - session.status: n=56 min=141 p50=141 p99=141 max=141 B
  - session.error: n=2 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=23 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=180 min=87 p50=93 p99=108 max=108 B
事件总数 1069
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=3 p50=77ms p95=147ms max=147ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1791323583393_eml53xb4v 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791323583393_eml53xb4v 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791323583393_eml53xb4v 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 587，首行 seq 168，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 316 / 聚合 574（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 510ms
核 KRL: FAILED，就绪耗时 510ms
桥 BRG: FAILED，就绪耗时 510ms
渲 RND: ACTIVE，就绪耗时 510ms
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
