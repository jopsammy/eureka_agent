eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T20:15:16.807Z
主进程 uptime: 00:08:56
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=955ms，T_path_ok=1500ms，判定时刻 2026-10-05T20:15:16.807Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T20:15:16.019Z（reportAge=788ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 955ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 352 次，最长 473ms，p50=114ms p99=467ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T20:08:35.407Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T20:15:16.656Z
链位 2 核 KRL: ACTIVE，末次应答 8ms，asOf 2026-10-05T20:15:16.656Z
链位 3 桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-05T20:15:16.656Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T20:15:16.656Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T20:15:16.656Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T20:15:16.656Z
核 KRL: ACTIVE，末次应答 8ms，asOf 2026-10-05T20:15:16.656Z
桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-05T20:15:16.656Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T20:15:16.656Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T20:15:16.656Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 2ms，asOf 2026-10-05T20:08:32.662Z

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
M8: IDLE，末次活动 2026-10-05T20:15:16.019Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（runtime_param_unresolved）
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 9 条，采样口径=recent_main_fallback
  - 核=ses_ef9086816ffeCjMBMNyWVbC64m 行=session_1791230803242_no4y61osu 顶层A委派2个写md (@general subagent)/delegation/idle
  - 核=ses_ef9086601ffdY5iOWl9kLye0t3 行=session_1791230803248_csohsrum5 顶层C委派2个写md (@general subagent)/delegation/idle
  - 核=ses_ef57fe893ffeZTNW2eCYXXk3To 行=session_1791230803143_m415kjcsm F20R1-model-pin-test/delegation/idle
  - 核=ses_ef5878472ffeUGqEp54MUqQJhE 行=session_1791230803150_5fdqs4ape F20R1-FI3-无委派块-F20R1-1791176991/delegation/idle
  - 核=ses_ef587a4d6ffeG2NX93IobqOjRm 行=session_1791230803172_ammsvmq19 F20R1-B (@general subagent)/delegation/idle
  - 核=ses_ef587a59affeukINcIwqz505wJ 行=session_1791230803182_j5tr6qyhy F20R1-A (@general subagent)/delegation/idle
  - 核=ses_ef57ca669ffeepRx6yu4ah6vd6 行=session_1791230803128_37r5fj7n7 F20R1-A (@general subagent)/delegation/idle
  - 核=ses_ef57ca5a5ffePIAqW1GKTtuA97 行=session_1791230803135_rmmdz3vqx F20R1-B (@general subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 6 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef24f064dffeoeviYmjC0PylEd#1 ses=ses_ef24f064dffeoeviYmjC0PylEd admitted=1791231066885 送模型=1791231066910 差=25ms step=1 首工具=null end=1791231068689(stop)
  - ses_ef24f064dffeoeviYmjC0PylEd#2 ses=ses_ef24f064dffeoeviYmjC0PylEd admitted=1791231082767 送模型=1791231082984 差=217ms step=1 首工具=null end=1791231091496(stop)
  - ses_ef24f064dffeoeviYmjC0PylEd#3 ses=ses_ef24f064dffeoeviYmjC0PylEd admitted=1791231110626 送模型=1791231110797 差=171ms step=1 首工具=null end=1791231119697(stop)
  - ses_ef24f064dffeoeviYmjC0PylEd#4 ses=ses_ef24f064dffeoeviYmjC0PylEd admitted=1791231139413 送模型=1791231139609 差=196ms step=1 首工具=null end=进行中
  - ses_ef24f064dffeoeviYmjC0PylEd#5 ses=ses_ef24f064dffeoeviYmjC0PylEd admitted=1791231279541 送模型=1791231279557 差=16ms step=1 首工具=null end=1791231281202(stop)
  - ses_ef24f064dffeoeviYmjC0PylEd#6 ses=ses_ef24f064dffeoeviYmjC0PylEd admitted=1791231295321 送模型=1791231295491 差=170ms step=1 首工具=null end=1791231305260(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/763（截断 699），根 31 个，深度不可判（孤儿/环）0 个
  -  session_1791231051737_uuz8k5eoo 核=ses_ef24f064dffeoeviYmjC0PylEd origin=user status=idle name=未命名
  -  session_1791231042660_bdsbrz1gf 核= origin=user status=idle name=未命名
  -  session_1791231033606_a4nvnbtt1 核= origin=user status=idle name=未命名
  -  session_1791231028551_01zynzdc0 核= origin=user status=idle name=未命名
  -  session_1791230941344_o83mq2zma 核= origin=user status=idle name=未命名
  -  session_1791230932265_w4tm91v0b 核= origin=user status=idle name=未命名
  -  session_1791230923181_z29g0dk6x 核= origin=user status=idle name=未命名
  -  session_1791230917807_kecwh3vwe 核= origin=user status=idle name=未命名
  - # session_1791230803248_csohsrum5 核=ses_ef9086601ffdY5iOWl9kLye0t3 origin=delegation status=idle name=顶层C委派2个写md (@general subagent)
  - # session_1791230803242_no4y61osu 核=ses_ef9086816ffeCjMBMNyWVbC64m origin=delegation status=idle name=顶层A委派2个写md (@general subagent)
  -  session_1791230803236_t92xlclvv 核=ses_ef90d1f7bffeJq4Uefk31VKYIp origin=user status=idle name=验证裁决模块是否正常
  - # session_1791230803229_s6iom2myk 核=ses_ef903d22cffdMw4Kks0KR5K7J6 origin=governance status=idle name=Homura
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 10 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef24f064dffeoeviYmjC0PylEd [kernel] idle→busy @1791231082984（session.status）
  - ses_ef24f064dffeoeviYmjC0PylEd [kernel] busy→idle @1791231091811（session.status）
  - ses_ef24f064dffeoeviYmjC0PylEd [kernel] idle→busy @1791231110797（session.status）
  - ses_ef24f064dffeoeviYmjC0PylEd [kernel] busy→idle @1791231120023（session.status）
  - ses_ef24f064dffeoeviYmjC0PylEd [kernel] idle→busy @1791231139609（session.status）
  - ses_ef24f064dffeoeviYmjC0PylEd [kernel] busy→idle @1791231281214（session.status）
  - ses_ef24f064dffeoeviYmjC0PylEd [kernel] idle→busy @1791231295491（session.status）
  - ses_ef24f064dffeoeviYmjC0PylEd [kernel] busy→idle @1791231305612（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=2 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=613 p50=613 p99=613 max=613 B
  - message.updated: n=33 min=365 p50=391 p99=642 max=642 B
  - session.next.text.started: n=12 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=18 min=613 p50=688 p99=688 max=688 B
  - session.status: n=27 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=11 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
事件总数 823
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 9
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791230802743_h890im024 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791230802743_h890im024 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791230802743_h890im024 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791230802743_h890im024 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791230802743_h890im024 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791230802743_h890im024 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 93 条，seq 游标 174，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 107 / 聚合 655（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 509ms
核 KRL: ACTIVE，就绪耗时 509ms
桥 BRG: UNKNOWN，就绪耗时 —（全程未获就绪判定）
渲 RND: ACTIVE，就绪耗时 509ms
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
