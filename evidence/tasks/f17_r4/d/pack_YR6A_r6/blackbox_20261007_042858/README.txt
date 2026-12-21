eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T20:28:58.197Z
主进程 uptime: 00:09:12
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=9f55b22a509b260d8f8e449f8780747f

链与链线
--------
链线形态: continuous（PULSE AGE=649ms，T_path_ok=1500ms，判定时刻 2026-10-06T20:28:58.197Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T20:28:58.061Z（reportAge=136ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 649ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 393 次，最长 811ms，p50=222ms p99=804ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T20:22:04.239Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T20:28:57.411Z
链位 2 核 KRL: ACTIVE，末次应答 13ms，asOf 2026-10-06T20:28:57.411Z
链位 3 桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-06T20:28:57.411Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T20:28:57.411Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T20:28:57.411Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T20:28:57.411Z
核 KRL: ACTIVE，末次应答 13ms，asOf 2026-10-06T20:28:57.411Z
桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-06T20:28:57.411Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T20:28:57.411Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T20:28:57.411Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 0ms，asOf 2026-10-06T20:21:57.848Z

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
M8: IDLE，末次活动 2026-10-06T20:28:58.061Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 10 条，采样口径=recent_main_fallback
  - 核=ses_eed1baa53ffe2hm87oz2sP2Fps 行=session_1791318316867_bg4jueuu2 统计modules顶层py文件数/delegation/succeeded
  - 核=ses_eed1ab556ffehkbtoPmhLC1bF8 行=session_1791318379776_z41derc56 统计modules顶层py文件数/delegation/succeeded
  - 核=ses_eed19b6c1ffetpcHr3H6YN96ex 行=session_1791318444796_mw58t2nnn 统计modules顶层py文件数/delegation/succeeded
  - 核=ses_eeeeef16cffepWf8SNC2syBzPg 行=session_1791318121671_vxvqsl9uc f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeee64baeffem2mR3aRy4ymzNd 行=session_1791318121624_3e8kchwxe f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee65397ffe6dH5357au0VhTu 行=session_1791318121631_s70m1tu99 f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeee6452dffeuczdxqxF7vAORz 行=session_1791318121640_ccqh7qk5d f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeede193effe1p81Qb2tkoCUgL 行=session_1791318121595_9azgsqqfy f20w6-fg-c (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 9 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eed1c50f9ffeqqxmHUPAMNSsj8#2 ses=ses_eed1c50f9ffeqqxmHUPAMNSsj8 admitted=1791318290968 送模型=1791318291002 差=34ms step=1 首工具=null end=1791318293975(stop)
  - ses_eed1c50f9ffeqqxmHUPAMNSsj8#3 ses=ses_eed1c50f9ffeqqxmHUPAMNSsj8 admitted=1791318313668 送模型=1791318313862 差=194ms step=2 首工具=1791318328389 end=1791318343834(stop)
  - ses_eed1baa53ffe2hm87oz2sP2Fps#4 ses=ses_eed1baa53ffe2hm87oz2sP2Fps admitted=1791318328747 送模型=1791318328916 差=169ms step=2 首工具=1791318338166 end=1791318339237(stop)
  - ses_eed1c50f9ffeqqxmHUPAMNSsj8#5 ses=ses_eed1c50f9ffeqqxmHUPAMNSsj8 admitted=1791318376686 送模型=1791318376973 差=287ms step=2 首工具=1791318394972 end=1791318405658(stop)
  - ses_eed1ab556ffehkbtoPmhLC1bF8#6 ses=ses_eed1ab556ffehkbtoPmhLC1bF8 admitted=1791318395368 送模型=1791318395696 差=328ms step=2 首工具=1791318399141 end=1791318400548(stop)
  - ses_eed1c50f9ffeqqxmHUPAMNSsj8#7 ses=ses_eed1c50f9ffeqqxmHUPAMNSsj8 admitted=1791318441980 送模型=1791318442320 差=340ms step=2 首工具=1791318449227 end=1791318472423(stop)
  - ses_eed19b6c1ffetpcHr3H6YN96ex#8 ses=ses_eed19b6c1ffetpcHr3H6YN96ex admitted=1791318449610 送模型=1791318449740 差=130ms step=3 首工具=1791318459187 end=1791318472257(stop)
  - ses_eed1c50f9ffeqqxmHUPAMNSsj8#9 ses=ses_eed1c50f9ffeqqxmHUPAMNSsj8 admitted=1791318505039 送模型=1791318505337 差=298ms step=1 首工具=null end=1791318520152(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/766（截断 702），根 32 个，深度不可判（孤儿/环）0 个
  -  session_1791318261101_v3qqqc96w 核=ses_eed1c50f9ffeqqxmHUPAMNSsj8 origin=user status=idle name=未命名
  - # session_1791318444796_mw58t2nnn 核=ses_eed19b6c1ffetpcHr3H6YN96ex origin=delegation status=succeeded name=统计modules顶层py文件数
  - # session_1791318379776_z41derc56 核=ses_eed1ab556ffehkbtoPmhLC1bF8 origin=delegation status=succeeded name=统计modules顶层py文件数
  - # session_1791318316867_bg4jueuu2 核=ses_eed1baa53ffe2hm87oz2sP2Fps origin=delegation status=succeeded name=统计modules顶层py文件数
  -  session_1791318252031_mls5ur7zg 核= origin=user status=idle name=未命名
  -  session_1791318242962_5l53pr6np 核= origin=user status=idle name=未命名
  -  session_1791318237911_515t1ugqx 核= origin=user status=idle name=未命名
  -  session_1791318150680_i5i0xah17 核= origin=user status=idle name=未命名
  -  session_1791318141606_571qon6xg 核= origin=user status=idle name=未命名
  -  session_1791318132549_xqqc4mnvj 核= origin=user status=idle name=未命名
  -  session_1791318126825_ft5iuyw65 核= origin=user status=idle name=未命名
  - # session_1791318121671_vxvqsl9uc 核=ses_eeeeef16cffepWf8SNC2syBzPg origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 26 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eed1c50f9ffeqqxmHUPAMNSsj8 [kernel] idle→busy @1791318442320（session.status）
  - ses_eed19b6c1ffetpcHr3H6YN96ex [lifecycle] null→spawned @1791318449348（subagent-start）
  - ses_eed19b6c1ffetpcHr3H6YN96ex [kernel] null→busy @1791318449740（session.status）
  - ses_eed19b6c1ffetpcHr3H6YN96ex [lifecycle] spawned→finished @1791318472268（subagent-finish）
  - ses_eed19b6c1ffetpcHr3H6YN96ex [kernel] busy→idle @1791318472269（session.status）
  - ses_eed1c50f9ffeqqxmHUPAMNSsj8 [kernel] busy→idle @1791318472435（session.status）
  - ses_eed1c50f9ffeqqxmHUPAMNSsj8 [kernel] idle→busy @1791318505337（session.status）
  - ses_eed1c50f9ffeqqxmHUPAMNSsj8 [kernel] busy→idle @1791318520420（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=6 min=80 p50=80 p99=80 max=80 B
  - session.created: n=4 min=612 p50=622 p99=622 max=622 B
  - message.updated: n=77 min=365 p50=571 p99=650 max=650 B
  - session.next.text.started: n=17 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=35 min=612 p50=681 p99=780 max=780 B
  - session.status: n=57 min=141 p50=141 p99=141 max=141 B
  - session.error: n=2 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=23 min=133 p50=133 p99=133 max=133 B
事件总数 1674
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=3 p50=121ms p95=131ms max=131ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 1
  - [orphan] parent_not_in_nodes: parentId=session_1791318121254_v3v8abw2w 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 641，首行 seq 183，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 360 / 聚合 1132（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 500ms
核 KRL: FAILED，就绪耗时 500ms
桥 BRG: FAILED，就绪耗时 500ms
渲 RND: ACTIVE，就绪耗时 500ms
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
