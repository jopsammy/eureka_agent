eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T09:29:49.910Z
主进程 uptime: 00:04:30
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=514ms，T_path_ok=1500ms，判定时刻 2026-10-05T09:29:49.910Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T09:29:49.299Z（reportAge=611ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 514ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 29 次，最长 1261ms，p50=189ms p99=1261ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T09:27:48.770Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=1 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T09:29:49.298Z
链位 2 核 KRL: ACTIVE，末次应答 71ms，asOf 2026-10-05T09:29:49.298Z
链位 3 桥 BRG: IDLE，末次应答 152ms，asOf 2026-10-05T09:29:49.298Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T09:29:49.298Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T09:29:49.298Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T09:29:49.298Z
核 KRL: ACTIVE，末次应答 71ms，asOf 2026-10-05T09:29:49.298Z
桥 BRG: IDLE，末次应答 152ms，asOf 2026-10-05T09:29:49.298Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T09:29:49.298Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T09:29:49.298Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 3ms，asOf 2026-10-05T09:27:37.960Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-05T09:27:37.909Z
U1: IDLE，末次活动 2026-10-05T09:07:44.815Z
U2: IDLE，末次活动 2026-10-05T09:27:37.958Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T09:29:49.299Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_efd0ded00ffezpyJPy2R3LUsaw 行=session_1791192344862_p8d5dtw7v Geass/governance/idle
  - 核=ses_efd0d9d85ffeyyxFigvobzRoRP 行=session_1791192344833_6j2om3xr5 Homura/governance/idle
  - 核=ses_efd0d33afffebIGtweMUz6I6o7 行=session_1791192344794_7c7miphxu GN-004/governance/idle
  - 核=ses_efd0998c6ffejFhbiAfzNoFeDm 行=session_1791192344739_yb5m8rxg3 GN-004/governance/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 1 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef49a744affee3zrwN4BzG76Ee#1 ses=ses_ef49a744affee3zrwN4BzG76Ee admitted=1791192572759 送模型=1791192573392 差=633ms step=null 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/757（截断 693），根 52 个，深度不可判（孤儿/环）0 个
  -  session_1791192481785_iwtpxuj0g 核=ses_ef49a744affee3zrwN4BzG76Ee origin=user status=idle name=未命名
  -  session_1791192345421_ntct2lzhv 核=ses_efd225002ffejYILEJGD3k9Hrm origin=user status=idle name=New session - 2026-10-03T17:44:05.374Z
  -  session_1791192345403_z02jakpo9 核=ses_efd224ff4ffeEuOpPFKXbCQGvo origin=user status=idle name=New session - 2026-10-03T17:44:05.389Z
  -  session_1791192345388_gjzf1xfpl 核=ses_efd224feeffellebQqzjFlwAyz origin=user status=idle name=New session - 2026-10-03T17:44:05.395Z
  -  session_1791192345374_f9tdecdin 核=ses_efd224fe2ffeXOndYFyBpAWMpv origin=user status=idle name=New session - 2026-10-03T17:44:05.406Z
  -  session_1791192345362_neno2wu0x 核=ses_efd224fd5ffe1pXBnmzbMy52e7 origin=user status=idle name=New session - 2026-10-03T17:44:05.420Z
  -  session_1791192345347_n4ha4yreq 核=ses_efd224fcdffeBur60TjII0Gu4b origin=user status=idle name=New session - 2026-10-03T17:44:05.436Z
  -  session_1791192345332_kybq4wyob 核=ses_efd224fbbffeUaQZ7ul036kBH0 origin=user status=idle name=New session - 2026-10-03T17:44:05.447Z
  -  session_1791192345320_c5ixxv3oa 核=ses_efd224faaffeWh9HC96dTL2o05 origin=user status=idle name=New session - 2026-10-03T17:44:05.463Z
  -  session_1791192345304_uaxbhdfqg 核=ses_efd224fa4ffewkbE60BkpHF7gg origin=user status=idle name=New session - 2026-10-03T17:44:05.468Z
  -  session_1791192345291_hf8l7m4b2 核=ses_efd224f80ffeT5kkI1t1Nm3ToN origin=user status=idle name=New session - 2026-10-03T17:44:05.505Z
  -  session_1791192345277_ds3c0a7du 核=ses_efd224f79ffe2qJoQQvDc52RFe origin=user status=idle name=New session - 2026-10-03T17:44:05.512Z
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 2 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef49a744affee3zrwN4BzG76Ee [kernel] null→busy @1791192573392（session.status）
  - ses_ef49a744affee3zrwN4BzG76Ee [kernel] busy→idle @1791192574456（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=546 p50=546 p99=546 max=546 B
  - session.updated: n=3 min=631 p50=631 p99=688 max=688 B
  - message.updated: n=4 min=360 p50=566 p99=1655 max=1655 B
  - session.next.text.started: n=1 min=225 p50=225 p99=225 max=225 B
  - session.status: n=6 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=1 min=133 p50=133 p99=133 max=133 B
  - session.error: n=1 min=1183 p50=1183 p99=1183 max=1183 B
事件总数 18
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1791192344496_and4ip2pe 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791192344496_and4ip2pe 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791192344496_and4ip2pe 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 13 条，seq 游标 18，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 8 / 聚合 2（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 517ms
核 KRL: ACTIVE，就绪耗时 517ms
桥 BRG: IDLE，就绪耗时 517ms
渲 RND: ACTIVE，就绪耗时 517ms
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
