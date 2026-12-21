eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T21:14:02.982Z
主进程 uptime: 00:07:34
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=503ms，T_path_ok=1500ms，判定时刻 2026-10-05T21:14:02.982Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T21:14:02.979Z（reportAge=3ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 503ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 317 次，最长 461ms，p50=121ms p99=443ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T21:08:43.602Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T21:14:02.978Z
链位 2 核 KRL: ACTIVE，末次应答 28ms，asOf 2026-10-05T21:14:02.475Z
链位 3 桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-05T21:14:02.978Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T21:14:02.978Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T21:14:02.475Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T21:14:02.978Z
核 KRL: ACTIVE，末次应答 28ms，asOf 2026-10-05T21:14:02.475Z
桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-05T21:14:02.978Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T21:14:02.978Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T21:14:02.475Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 3ms，asOf 2026-10-05T21:08:40.413Z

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
M8: IDLE，末次活动 2026-10-05T21:14:02.979Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（runtime_param_unresolved）
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 10 条，采样口径=recent_main_fallback
  - 核=ses_ef217489effezbEjGQkAPSbm8m 行=session_1791234721196_cecoq666d 统计modules目录py文件数/delegation/succeeded
  - 核=ses_ef2166e17ffeXkZoVlFn3M0Aqw 行=session_1791234773597_6curhaxsn 统计modules目录py文件数/delegation/succeeded
  - 核=ses_ef215fb29ffeq3HY90hzB7wpLx 行=session_1791234803024_9puc5f236 统计modules目录py文件数/delegation/succeeded
  - 核=ses_ef57fe893ffeZTNW2eCYXXk3To 行=session_1791234411462_mmlg7n0bc F20R1-model-pin-test/delegation/idle
  - 核=ses_ef5878472ffeUGqEp54MUqQJhE 行=session_1791234411470_rwi2u4vm2 F20R1-FI3-无委派块-F20R1-1791176991/delegation/idle
  - 核=ses_ef587a4d6ffeG2NX93IobqOjRm 行=session_1791234411488_0no6kla14 F20R1-B (@general subagent)/delegation/idle
  - 核=ses_ef587a59affeukINcIwqz505wJ 行=session_1791234411495_2qnfk1u15 F20R1-A (@general subagent)/delegation/idle
  - 核=ses_ef57ca669ffeepRx6yu4ah6vd6 行=session_1791234411446_77zmginf9 F20R1-A (@general subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 9 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef217f5d5ffetzRv48vEQwMeyd#2 ses=ses_ef217f5d5ffetzRv48vEQwMeyd admitted=1791234691498 送模型=1791234691755 差=257ms step=1 首工具=null end=1791234698603(stop)
  - ses_ef217f5d5ffetzRv48vEQwMeyd#3 ses=ses_ef217f5d5ffetzRv48vEQwMeyd admitted=1791234716484 送模型=1791234716681 差=197ms step=2 首工具=1791234721091 end=1791234741264(stop)
  - ses_ef217489effezbEjGQkAPSbm8m#4 ses=ses_ef217489effezbEjGQkAPSbm8m admitted=1791234721466 送模型=1791234721652 差=186ms step=3 首工具=1791234724366 end=1791234728951(stop)
  - ses_ef217f5d5ffetzRv48vEQwMeyd#5 ses=ses_ef217f5d5ffetzRv48vEQwMeyd admitted=1791234772629 送模型=1791234772856 差=227ms step=2 首工具=1791234773364 end=1791234782234(stop)
  - ses_ef2166e17ffeXkZoVlFn3M0Aqw#6 ses=ses_ef2166e17ffeXkZoVlFn3M0Aqw admitted=1791234773858 送模型=1791234774228 差=370ms step=2 首工具=1791234776846 end=1791234778241(stop)
  - ses_ef217f5d5ffetzRv48vEQwMeyd#7 ses=ses_ef217f5d5ffetzRv48vEQwMeyd admitted=1791234802032 送模型=1791234802248 差=216ms step=2 首工具=1791234802794 end=1791234815163(stop)
  - ses_ef215fb29ffeq3HY90hzB7wpLx#8 ses=ses_ef215fb29ffeq3HY90hzB7wpLx admitted=1791234803288 送模型=1791234803782 差=494ms step=2 首工具=1791234806959 end=1791234811094(stop)
  - ses_ef217f5d5ffetzRv48vEQwMeyd#9 ses=ses_ef217f5d5ffetzRv48vEQwMeyd admitted=1791234836158 送模型=1791234836351 差=193ms step=1 首工具=null end=1791234837961(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/766（截断 702），根 30 个，深度不可判（孤儿/环）0 个
  -  session_1791234660476_pti8tznnm 核=ses_ef217f5d5ffetzRv48vEQwMeyd origin=user status=idle name=未命名
  - # session_1791234803024_9puc5f236 核=ses_ef215fb29ffeq3HY90hzB7wpLx origin=delegation status=succeeded name=统计modules目录py文件数
  - # session_1791234773597_6curhaxsn 核=ses_ef2166e17ffeXkZoVlFn3M0Aqw origin=delegation status=succeeded name=统计modules目录py文件数
  - # session_1791234721196_cecoq666d 核=ses_ef217489effezbEjGQkAPSbm8m origin=delegation status=succeeded name=统计modules目录py文件数
  -  session_1791234651401_4czdejo6a 核= origin=user status=idle name=未命名
  -  session_1791234642333_p01ehjgbi 核= origin=user status=idle name=未命名
  -  session_1791234637268_rv2830d0v 核= origin=user status=idle name=未命名
  -  session_1791234550097_pbapv9nxj 核= origin=user status=idle name=未命名
  -  session_1791234541012_njgo8y8g2 核= origin=user status=idle name=未命名
  -  session_1791234531942_ykej8iynt 核= origin=user status=idle name=未命名
  -  session_1791234526173_qq3g9leiq 核= origin=user status=idle name=未命名
  - # session_1791234411540_ux83r86ru 核=ses_ef903d22cffdMw4Kks0KR5K7J6 origin=governance status=idle name=Homura
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 24 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef217f5d5ffetzRv48vEQwMeyd [kernel] idle→busy @1791234802248（session.status）
  - ses_ef215fb29ffeq3HY90hzB7wpLx [lifecycle] null→spawned @1791234803022（subagent-start）
  - ses_ef215fb29ffeq3HY90hzB7wpLx [kernel] null→busy @1791234803782（session.status）
  - ses_ef215fb29ffeq3HY90hzB7wpLx [lifecycle] spawned→finished @1791234811300（subagent-finish）
  - ses_ef215fb29ffeq3HY90hzB7wpLx [kernel] busy→idle @1791234811302（session.status）
  - ses_ef217f5d5ffetzRv48vEQwMeyd [kernel] busy→idle @1791234815463（session.status）
  - ses_ef217f5d5ffetzRv48vEQwMeyd [kernel] idle→busy @1791234836351（session.status）
  - ses_ef217f5d5ffetzRv48vEQwMeyd [kernel] busy→idle @1791234837971（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=4 min=615 p50=622 p99=624 max=624 B
  - message.updated: n=82 min=365 p50=571 p99=649 max=649 B
  - session.next.text.started: n=18 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=38 min=615 p50=691 p99=779 max=779 B
  - session.status: n=59 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=25 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=16 min=243 p50=243 p99=243 max=243 B
事件总数 1004
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=3 p50=228ms p95=232ms max=232ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 9
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791234411060_7kc0b3yfw 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791234411060_7kc0b3yfw 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791234411060_7kc0b3yfw 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791234411060_7kc0b3yfw 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791234411060_7kc0b3yfw 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791234411060_7kc0b3yfw 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 302，首行 seq 9，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 145 / 聚合 699（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 508ms
核 KRL: ACTIVE，就绪耗时 508ms
桥 BRG: UNKNOWN，就绪耗时 —（全程未获就绪判定）
渲 RND: ACTIVE，就绪耗时 508ms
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
