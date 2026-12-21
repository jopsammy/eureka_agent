eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T10:41:35.013Z
主进程 uptime: 00:04:16
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=534ms，T_path_ok=1500ms，判定时刻 2026-10-05T10:41:35.013Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T10:41:34.953Z（reportAge=60ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 534ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 44 次，最长 361ms，p50=117ms p99=361ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T10:39:39.082Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T10:41:34.953Z
链位 2 核 KRL: ACTIVE，末次应答 9ms，asOf 2026-10-05T10:41:34.953Z
链位 3 桥 BRG: IDLE，末次应答 34ms，asOf 2026-10-05T10:41:34.953Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T10:41:34.953Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T10:41:34.953Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T10:41:34.953Z
核 KRL: ACTIVE，末次应答 9ms，asOf 2026-10-05T10:41:34.953Z
桥 BRG: IDLE，末次应答 34ms，asOf 2026-10-05T10:41:34.953Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T10:41:34.953Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T10:41:34.953Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-05T10:39:33.055Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-05T10:39:32.589Z
U1: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T10:41:34.953Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 7 条，采样口径=recent_main_fallback
  - 核=ses_ef5cd8d69ffeQ4NOXiLcQlw9LR 行=session_1791196663169_x5q2vyl3k GN-004/governance/idle
  - 核=ses_ef5d9021bffeYFkHFpgg3NGWBk 行=session_1791196663179_6j7q36jc9 GN-004/governance/idle
  - 核=ses_ef5f887d5ffeeZ2RBXBlrDSg0H 行=session_1791196663189_1fpoc0soi playwright 攻坚：打通 dev 活测手法 (@general subagent)/delegation/idle
  - 核=ses_ef78a96c6ffeR8OClSsncZHTDF 行=session_1791196663159_kyqu6xawm GN-004/governance/idle
  - 核=ses_ef5974859ffeebIGRJu9QIDERH 行=session_1791196663021_7cb9s5lvi GN-004/governance/idle
  - 核=ses_ef769872cffe1HildnJ5WbgRDG 行=session_1791196663218_l4ik9akzo GN-004/governance/idle
  - 核=ses_ef5465176ffeAyAwQe0BzqAUax 行=session_1791196662815_i875yq3e9 nested eureka subagent test (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 2 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef45b1db9ffezOEQwCZ1uj51tA#1 ses=ses_ef45b1db9ffezOEQwCZ1uj51tA admitted=1791196718696 送模型=1791196718762 差=66ms step=null 首工具=null end=进行中
  - ses_ef45b1876ffeRE13ARPMIjfi5P#2 ses=ses_ef45b1876ffeRE13ARPMIjfi5P admitted=1791196720057 送模型=1791196720119 差=62ms step=null 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/763（截断 699），根 13 个，深度不可判（孤儿/环）0 个
  -  session_1791196807295_wns75mkz7 核= origin=user status=idle name=未命名
  -  session_1791196798189_v6esjd0wu 核= origin=user status=idle name=未命名
  -  session_1791196789083_hs4h3c9w2 核= origin=user status=idle name=未命名
  -  session_1791196783267_9mpizxpv6 核= origin=user status=idle name=未命名
  - # session_1791196775194_gvtxrn24g 核=ses_ef45a835dffeXi33V87QfzqLD6 origin=delegation status=idle name=F19 Task6 真值采集对账 (@general subagent)
  -  session_1791196720004_xn4vhc1mi 核=ses_ef45b1876ffeRE13ARPMIjfi5P origin=user status=idle name=New session - 2026-10-05T10:38:38.985Z
  -  session_1791196717652_dxu3joqrz 核=ses_ef45b1db9ffezOEQwCZ1uj51tA origin=user status=idle name=New session - 2026-10-05T10:38:37.638Z
  - # session_1791196663218_l4ik9akzo 核=ses_ef769872cffe1HildnJ5WbgRDG origin=governance status=idle name=GN-004
  -  session_1791196663209_k01yhcnjt 核=ses_ef5f195b6ffecU4HvKL04lVdR2 origin=user status=idle name=本机并发约束是否解除
  -  session_1791196663201_u4r0ldgz1 核=ses_ef5f1b740ffePZlap5i3Eqes1z origin=user status=idle name=本机并发约束是否解除
  - # session_1791196663189_1fpoc0soi 核=ses_ef5f887d5ffeeZ2RBXBlrDSg0H origin=delegation status=idle name=playwright 攻坚：打通 dev 活测手法 (@general subagent)
  - # session_1791196663179_6j7q36jc9 核=ses_ef5d9021bffeYFkHFpgg3NGWBk origin=governance status=idle name=GN-004
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 25 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef45b1db9ffezOEQwCZ1uj51tA [kernel] retry→busy @1791196753579（session.status）
  - ses_ef45b1db9ffezOEQwCZ1uj51tA [kernel] busy→retry @1791196753775（session.status）
  - ses_ef45b1876ffeRE13ARPMIjfi5P [kernel] retry→busy @1791196755129（session.status）
  - ses_ef45b1876ffeRE13ARPMIjfi5P [kernel] busy→retry @1791196755296（session.status）
  - ses_ef45b1db9ffezOEQwCZ1uj51tA [kernel] retry→busy @1791196789603（session.status）
  - ses_ef45b1db9ffezOEQwCZ1uj51tA [kernel] busy→idle @1791196789796（session.status）
  - ses_ef45b1876ffeRE13ARPMIjfi5P [kernel] retry→busy @1791196790227（session.status）
  - ses_ef45b1876ffeRE13ARPMIjfi5P [kernel] busy→idle @1791196790435（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=2 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=530 p50=530 p99=530 max=530 B
  - session.updated: n=6 min=615 p50=615 p99=672 max=672 B
  - message.updated: n=8 min=360 p50=566 p99=1655 max=1655 B
  - session.next.text.started: n=2 min=225 p50=225 p99=225 max=225 B
  - session.status: n=32 min=141 p50=141 p99=142 max=142 B
  - session.diff: n=2 min=133 p50=133 p99=133 max=133 B
  - subagent-start: n=1 min=221 p50=221 p99=221 max=221 B
事件总数 58
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 38
  - [orphan] parent_not_in_nodes: parentId=session_1791196662237_kbiu1orbs 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791196662260_rll36xyak 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791196662530_0d8djjy5f 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791196662260_rll36xyak 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791196662530_0d8djjy5f 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791196662530_0d8djjy5f 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791196662572_ijkz3nl46 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791196662335_hz3j0x4ed 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791196662373_1hcx3vadd 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791196662335_hz3j0x4ed 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 69 条，seq 游标 80，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 16 / 聚合 4（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 502ms
核 KRL: ACTIVE，就绪耗时 502ms
桥 BRG: IDLE，就绪耗时 502ms
渲 RND: ACTIVE，就绪耗时 502ms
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
