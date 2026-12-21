eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T07:42:34.503Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:08:47
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=1016ms，T_path_ok=1500ms，判定时刻 2026-10-07T07:42:34.503Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T07:42:33.350Z（reportAge=1153ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1016ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 321 次，最长 1006ms，p50=230ms p99=940ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T07:36:08.564Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=4 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:42:33.861Z
链位 2 核 KRL: ACTIVE，末次应答 2ms，asOf 2026-10-07T07:42:33.861Z
链位 3 桥 BRG: ACTIVE，末次应答 205ms，asOf 2026-10-07T07:42:33.861Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:42:33.861Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T07:42:33.861Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:42:33.861Z
核 KRL: ACTIVE，末次应答 2ms，asOf 2026-10-07T07:42:33.861Z
桥 BRG: ACTIVE，末次应答 205ms，asOf 2026-10-07T07:42:33.861Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:42:33.861Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T07:42:33.861Z，启用条件: watcher_host_enabled===true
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
M8: IDLE，末次活动 2026-10-07T07:42:33.350Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 2 条，采样口径=active_turns
  - 核=ses_eeab1af46ffehN3S5MOYvE6BEJ 行=session_1791358816629_3cefecync 统计modules下py文件数/delegation/succeeded
  - 核=ses_eeab07527ffetZea3wa8VK3AlH 行=session_1791358897333_v0frgp61k 统计modules下py文件数/delegation/succeeded

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 6 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eeab31efcffesGToxKulQfe4g2#1 ses=ses_eeab31efcffesGToxKulQfe4g2 admitted=1791358725756 送模型=1791358726061 差=305ms step=1 首工具=null end=1791358742657(stop)
  - ses_eeab31efcffesGToxKulQfe4g2#2 ses=ses_eeab31efcffesGToxKulQfe4g2 admitted=1791358772387 送模型=1791358772863 差=476ms step=1 首工具=null end=1791358786569(stop)
  - ses_eeab31efcffesGToxKulQfe4g2#3 ses=ses_eeab31efcffesGToxKulQfe4g2 admitted=1791358814975 送模型=1791358815303 差=328ms step=2 首工具=1791358822042 end=1791358867309(stop)
  - ses_eeab1af46ffehN3S5MOYvE6BEJ#4 ses=ses_eeab1af46ffehN3S5MOYvE6BEJ admitted=1791358822511 送模型=1791358822788 差=277ms step=4 首工具=1791358833020 end=1791358860161(stop)
  - ses_eeab31efcffesGToxKulQfe4g2#5 ses=ses_eeab31efcffesGToxKulQfe4g2 admitted=1791358895643 送模型=1791358896025 差=382ms step=2 首工具=1791358900873 end=1791358951202(tool-calls)
  - ses_eeab07527ffetZea3wa8VK3AlH#6 ses=ses_eeab07527ffetZea3wa8VK3AlH admitted=1791358901369 送模型=1791358901693 差=324ms step=3 首工具=1791358908785 end=1791358950663(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/765（截断 701），根 34 个，深度不可判（孤儿/环）0 个
  - # session_1791358897333_v0frgp61k 核=ses_eeab07527ffetZea3wa8VK3AlH origin=delegation status=succeeded name=统计modules下py文件数
  -  session_1791358708898_ac7lxz3pa 核=ses_eeab31efcffesGToxKulQfe4g2 origin=user status=running name=未命名
  - # session_1791358816629_3cefecync 核=ses_eeab1af46ffehN3S5MOYvE6BEJ origin=delegation status=succeeded name=统计modules下py文件数
  -  session_1791358699766_bo1x5ah9a 核= origin=user status=idle name=未命名
  -  session_1791358690652_6ebr6ickn 核= origin=user status=idle name=未命名
  -  session_1791358685554_kvax36jgt 核= origin=user status=idle name=未命名
  -  session_1791358596635_zsbau9uy9 核= origin=user status=idle name=未命名
  -  session_1791358587519_z41dv5onl 核= origin=user status=idle name=未命名
  -  session_1791358578435_ma00soiqf 核= origin=user status=idle name=未命名
  -  session_1791358572352_pxzkgde0z 核= origin=user status=idle name=未命名
  -  session_1791358451200_pckh4z8n2 核=ses_eee0a5ac4ffeIxSyaqV1Vual24 origin=user status=idle name=执行 python 打印 F21D1L-A 字符串命令
  -  session_1791358451191_vjb4j77q9 核=ses_eee089a8cffeSwjeYusa5Pi1XM origin=user status=idle name=单次执行指定 python 打印命令
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 17 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eeab31efcffesGToxKulQfe4g2 [kernel] busy→idle @1791358867693（session.status）
  - ses_eeab1af46ffehN3S5MOYvE6BEJ [coordinator] running→succeeded @1791358882380（coordinator.diff）
  - ses_eeab31efcffesGToxKulQfe4g2 [kernel] idle→busy @1791358896025（session.status）
  - ses_eeab07527ffetZea3wa8VK3AlH [lifecycle] null→spawned @1791358900992（subagent-start）
  - ses_eeab07527ffetZea3wa8VK3AlH [kernel] null→busy @1791358901693（session.status）
  - ses_eeab07527ffetZea3wa8VK3AlH [lifecycle] spawned→finished @1791358951198（subagent-finish）
  - ses_eeab07527ffetZea3wa8VK3AlH [kernel] busy→idle @1791358951200（session.status）
  - ses_eeab07527ffetZea3wa8VK3AlH [coordinator] running→succeeded @1791358954503（coordinator.diff）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=3 min=613 p50=618 p99=619 max=619 B
  - message.updated: n=61 min=365 p50=573 p99=651 max=651 B
  - session.next.text.started: n=12 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=27 min=613 p50=689 p99=778 max=778 B
  - session.status: n=41 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=18 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=13 min=243 p50=243 p99=243 max=243 B
事件总数 1238
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=2 p50=119ms p95=119ms max=119ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 162 条，seq 游标 231，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 106 / 聚合 1003（使 seq 洞可解释）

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
