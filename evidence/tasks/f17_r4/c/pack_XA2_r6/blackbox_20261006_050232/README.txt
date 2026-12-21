eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T21:02:32.105Z
主进程 uptime: 00:11:11
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=515ms，T_path_ok=1500ms，判定时刻 2026-10-05T21:02:32.105Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T21:02:31.053Z（reportAge=1052ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 515ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 198 次，最长 463ms，p50=115ms p99=348ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T20:53:35.819Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T21:02:31.850Z
链位 2 核 KRL: ACTIVE，末次应答 92ms，asOf 2026-10-05T21:02:31.850Z
链位 3 桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-05T21:02:31.850Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T21:02:31.850Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T21:02:31.850Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T21:02:31.850Z
核 KRL: ACTIVE，末次应答 92ms，asOf 2026-10-05T21:02:31.850Z
桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-05T21:02:31.850Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T21:02:31.850Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T21:02:31.850Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-05T20:53:32.899Z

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
M8: IDLE，末次活动 2026-10-05T21:02:31.053Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（runtime_param_unresolved）
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 13 条，采样口径=recent_main_fallback
  - 核=ses_f0f95e53dffe2LUF6XisNItKVt 行=session_1790739880777_s3h7s0hdf Web search OpenAI release/delegation/idle
  - 核=ses_f0f26c108ffedKSGF8X6zF3J0I 行=session_1790747164473_eoiluyio9 Count py files in modules/delegation/idle
  - 核=ses_f0f26bfbdffe0UxSkcH8ZIaXsc 行=session_1790747164791_f5dacjw3q Count py files in test_reports/delegation/idle
  - 核=ses_ef363b441ffeja1offcs2ZjV5G 行=session_1791233503539_xz84x69y7 统计modules顶层py文件 (@explore subagent)/delegation/succeeded
  - 核=ses_ef364ca67ffe0bFSiQUKcjtnvk 行=session_1791233503547_bgl04scun 统计modules顶层py文件 (@explore subagent)/delegation/succeeded
  - 核=ses_ef365c622ffepCc1ZwfKDCagGH 行=session_1791233503554_uvp4pfepx 统计modules顶层py文件 (@explore subagent)/delegation/succeeded
  - 核=ses_ef57fe893ffeZTNW2eCYXXk3To 行=session_1791233503776_ktvth98t6 F20R1-model-pin-test/delegation/idle
  - 核=ses_ef5878472ffeUGqEp54MUqQJhE 行=session_1791233503784_l6fa3axyr F20R1-FI3-无委派块-F20R1-1791176991/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 6 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_f0f968ad3ffe8fQQt199wieJjn#1 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791233700610 送模型=1791233700634 差=24ms step=1 首工具=null end=1791233701864(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#2 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791233717727 送模型=1791233718157 差=430ms step=1 首工具=null end=1791233723697(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#3 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791233741918 送模型=1791233742100 差=182ms step=1 首工具=null end=1791233748184(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#4 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791233765503 送模型=1791233765674 差=171ms step=1 首工具=null end=进行中
  - ses_f0f968ad3ffe8fQQt199wieJjn#5 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791234118328 送模型=1791234118351 差=23ms step=1 首工具=null end=1791234119486(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#6 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791234136679 送模型=1791234136896 差=217ms step=1 首工具=null end=1791234142659(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/755（截断 691），根 31 个，深度不可判（孤儿/环）0 个
  -  session_1790739802504_oy505msi7 核=ses_f0f968ad3ffe8fQQt199wieJjn origin=user status=idle name=未命名
  - # session_1791233503864_xkbf6c1mo 核=ses_ef903d22cffdMw4Kks0KR5K7J6 origin=governance status=idle name=Homura
  - # session_1791233503853_ekilbbmpj 核=ses_ef903cea5ffdWoWvtfAXswb03C origin=governance status=idle name=GN-004
  - # session_1791233503845_7ic6l45m4 核=ses_ef903d440ffej0n9Ib1LfFQBV4 origin=governance status=idle name=Geass
  - # session_1791233503838_vgfjici64 核=ses_ef9034704ffer5qs4HcXhsfjWa origin=governance status=idle name=Geass
  - # session_1791233503830_sh8fougr8 核=ses_ef903454cffefaZnUTJLf5t1aI origin=governance status=idle name=Homura
  - # session_1791233503822_y7820kkmn 核=ses_ef903412bffd5xVx6x4yVbZcDx origin=governance status=idle name=GN-004
  - # session_1791233503815_qu74qcvhi 核=ses_ef587a59affeukINcIwqz505wJ origin=delegation status=idle name=F20R1-A (@general subagent)
  - # session_1791233503808_af0x9mst0 核=ses_ef587a4d6ffeG2NX93IobqOjRm origin=delegation status=idle name=F20R1-B (@general subagent)
  - # session_1791233503776_ktvth98t6 核=ses_ef57fe893ffeZTNW2eCYXXk3To origin=delegation status=idle name=F20R1-model-pin-test
  - # session_1791233503784_l6fa3axyr 核=ses_ef5878472ffeUGqEp54MUqQJhE origin=delegation status=idle name=F20R1-FI3-无委派块-F20R1-1791176991
  -  session_1791233503793_cmphhrh4z 核=ses_ef587f67dffe1CXxyUjHQdF2u4 origin=user status=idle name=停止链路机械活测注入
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 13 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef364ca67ffe0bFSiQUKcjtnvk [coordinator] idle→succeeded @1791233727857（coordinator.diff）
  - ses_ef365c622ffepCc1ZwfKDCagGH [coordinator] idle→succeeded @1791233727857（coordinator.diff）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791233742100（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791233748436（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791233765674（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791234119498（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791234136896（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791234142836（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=3 min=80 p50=80 p99=80 max=80 B
  - message.updated: n=33 min=365 p50=391 p99=642 max=642 B
  - session.next.text.started: n=12 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=17 min=685 p50=685 p99=685 max=685 B
  - session.status: n=27 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=11 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=6 min=243 p50=243 p99=243 max=243 B
  - session.next.text.delta: n=393 min=237 p50=242 p99=245 max=248 B
事件总数 512
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 85 条，seq 游标 122，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 61 / 聚合 398（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 501ms
核 KRL: ACTIVE，就绪耗时 501ms
桥 BRG: UNKNOWN，就绪耗时 —（全程未获就绪判定）
渲 RND: ACTIVE，就绪耗时 501ms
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
