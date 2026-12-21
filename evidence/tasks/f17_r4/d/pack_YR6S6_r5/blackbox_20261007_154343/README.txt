eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T07:43:43.943Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:09:57
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=726ms，T_path_ok=1500ms，判定时刻 2026-10-07T07:43:43.943Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T07:43:42.970Z（reportAge=973ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 726ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 342 次，最长 1006ms，p50=263ms p99=985ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T07:36:08.564Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=5 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:43:43.480Z
链位 2 核 KRL: ACTIVE，末次应答 3ms，asOf 2026-10-07T07:43:43.480Z
链位 3 桥 BRG: ACTIVE，末次应答 17ms，asOf 2026-10-07T07:43:43.480Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:43:43.480Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T07:43:43.480Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:43:43.480Z
核 KRL: ACTIVE，末次应答 3ms，asOf 2026-10-07T07:43:43.480Z
桥 BRG: ACTIVE，末次应答 17ms，asOf 2026-10-07T07:43:43.480Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:43:43.480Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T07:43:43.480Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 2ms，asOf 2026-10-07T07:36:02.148Z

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
M8: IDLE，末次活动 2026-10-07T07:43:42.970Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 3 条，采样口径=active_turns
  - 核=ses_eeab1af46ffehN3S5MOYvE6BEJ 行=session_1791358816629_3cefecync 统计modules下py文件数/delegation/succeeded
  - 核=ses_eeab07527ffetZea3wa8VK3AlH 行=session_1791358897333_v0frgp61k 统计modules下py文件数/delegation/succeeded
  - 核=ses_eeaaf5154ffeYKqeYjpnIzwgU8 行=session_1791358972432_sktwhdn1w 统计modules下py文件数/delegation/running

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 9 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eeab31efcffesGToxKulQfe4g2#2 ses=ses_eeab31efcffesGToxKulQfe4g2 admitted=1791358772387 送模型=1791358772863 差=476ms step=1 首工具=null end=1791358786569(stop)
  - ses_eeab31efcffesGToxKulQfe4g2#3 ses=ses_eeab31efcffesGToxKulQfe4g2 admitted=1791358814975 送模型=1791358815303 差=328ms step=2 首工具=1791358822042 end=1791358867309(stop)
  - ses_eeab1af46ffehN3S5MOYvE6BEJ#4 ses=ses_eeab1af46ffehN3S5MOYvE6BEJ admitted=1791358822511 送模型=1791358822788 差=277ms step=4 首工具=1791358833020 end=1791358860161(stop)
  - ses_eeab31efcffesGToxKulQfe4g2#5 ses=ses_eeab31efcffesGToxKulQfe4g2 admitted=1791358895643 送模型=1791358896025 差=382ms step=2 首工具=1791358900873 end=1791358956362(stop)
  - ses_eeab07527ffetZea3wa8VK3AlH#6 ses=ses_eeab07527ffetZea3wa8VK3AlH admitted=1791358901369 送模型=1791358901693 差=324ms step=3 首工具=1791358908785 end=1791358950663(stop)
  - ses_eeaafe399ffeg1Jny2hJ7VNxtR#7 ses=ses_eeaafe399ffeg1Jny2hJ7VNxtR admitted=1791358958736 送模型=1791358959123 差=387ms step=2 首工具=1791358964632 end=1791358967571(tool-calls)
  - ses_eeaafc731ffeX8erlicW7F4Ow2#8 ses=ses_eeaafc731ffeX8erlicW7F4Ow2 admitted=1791358965156 送模型=1791358965855 差=699ms step=1 首工具=1791358995882 end=进行中
  - ses_eeaafc55bffe0vFxYkI2EEg6Fn#9 ses=ses_eeaafc55bffe0vFxYkI2EEg6Fn admitted=1791358967086 送模型=1791358968113 差=1027ms step=1 首工具=1791358994355 end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/771（截断 707），根 33 个，深度不可判（孤儿/环）0 个
  - # session_1791358972432_sktwhdn1w 核=ses_eeaaf5154ffeYKqeYjpnIzwgU8 origin=delegation status=running name=统计modules下py文件数
  - ## session_1791358967713_r2qec4mr6 核=ses_eeaafbc34ffev2qa7oopdFXnLy origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791358967699_woq6o9juj 核=ses_eeaafb378ffeKBYG3CPGrl379G origin=governance status=idle name=GN-004
  - # session_1791358966631_w50kyzxku 核=ses_eeaafc55bffe0vFxYkI2EEg6Fn origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - # session_1791358964770_4zalvy2hw 核=ses_eeaafc731ffeX8erlicW7F4Ow2 origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  -  session_1791358958531_s9qkqc45u 核=ses_eeaafe399ffeg1Jny2hJ7VNxtR origin=user status=idle name=New session - 2026-10-07T07:42:14.118Z
  -  session_1791358708898_ac7lxz3pa 核=ses_eeab31efcffesGToxKulQfe4g2 origin=user status=running name=未命名
  - # session_1791358897333_v0frgp61k 核=ses_eeab07527ffetZea3wa8VK3AlH origin=delegation status=succeeded name=统计modules下py文件数
  - # session_1791358816629_3cefecync 核=ses_eeab1af46ffehN3S5MOYvE6BEJ origin=delegation status=succeeded name=统计modules下py文件数
  -  session_1791358699766_bo1x5ah9a 核= origin=user status=idle name=未命名
  -  session_1791358690652_6ebr6ickn 核= origin=user status=idle name=未命名
  -  session_1791358685554_kvax36jgt 核= origin=user status=idle name=未命名
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 23 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eeab07527ffetZea3wa8VK3AlH [kernel] busy→idle @1791358951200（session.status）
  - ses_eeab07527ffetZea3wa8VK3AlH [coordinator] running→succeeded @1791358954503（coordinator.diff）
  - ses_eeab31efcffesGToxKulQfe4g2 [kernel] busy→idle @1791358956904（session.status）
  - ses_eeaafe399ffeg1Jny2hJ7VNxtR [kernel] null→busy @1791358959123（session.status）
  - ses_eeaafc731ffeX8erlicW7F4Ow2 [lifecycle] null→spawned @1791358964723（subagent-start）
  - ses_eeaafc731ffeX8erlicW7F4Ow2 [kernel] null→busy @1791358965855（session.status）
  - ses_eeaafc55bffe0vFxYkI2EEg6Fn [lifecycle] null→spawned @1791358966611（subagent-start）
  - ses_eeaafc55bffe0vFxYkI2EEg6Fn [kernel] null→busy @1791358968113（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=6 min=603 p50=614 p99=619 max=619 B
  - message.updated: n=77 min=365 p50=571 p99=651 max=651 B
  - session.next.text.started: n=16 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=38 min=613 p50=693 p99=778 max=778 B
  - session.status: n=52 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=23 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=17 min=243 p50=243 p99=243 max=243 B
事件总数 1860
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=4 p50=119ms p95=896ms max=896ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 309，首行 seq 28，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 138 / 聚合 1552（使 seq 洞可解释）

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
