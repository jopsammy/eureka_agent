eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T11:09:35.992Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:04:41
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=514ms，T_path_ok=1500ms，判定时刻 2026-10-07T11:09:35.992Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T11:09:35.461Z（reportAge=531ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 514ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 86 次，最长 414ms，p50=84ms p99=414ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T11:07:08.160Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=3 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T11:09:35.974Z
链位 2 核 KRL: ACTIVE，末次应答 5ms，asOf 2026-10-07T11:09:35.974Z
链位 3 桥 BRG: IDLE，末次应答 2ms，asOf 2026-10-07T11:09:35.974Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T11:09:35.974Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T11:09:35.974Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T11:09:35.974Z
核 KRL: ACTIVE，末次应答 5ms，asOf 2026-10-07T11:09:35.974Z
桥 BRG: IDLE，末次应答 2ms，asOf 2026-10-07T11:09:35.974Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T11:09:35.974Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T11:09:35.974Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-07T11:07:04.371Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T11:07:03.660Z
U1: IDLE，末次活动 2026-10-07T08:12:57.953Z
U2: IDLE，末次活动 2026-10-07T10:59:25.287Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T11:09:35.461Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_ee9f27b66ffeS9M5Hu7T0zG7Gl 行=session_1791371347388_rrs1305yi 统计模块目录py文件数/delegation/succeeded
  - 核=ses_eeafa998dffeR22py63lXcOFB6 行=session_1791371226287_p3vdpj2so Execute sleep command (@eureka subagent)/delegation/idle
  - 核=ses_eeaf8beb3ffesM5AqiUww4aFeE 行=session_1791371226264_n7cegmjq6 GN-004/governance/idle
  - 核=ses_eeafaa4fcffeI6yUgEAu8gvlqq 行=session_1791371226281_1et5zyl76 f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_eeafaa39cffewnJ7Mik8Q1Fz03 行=session_1791371226292_fo2dnq2z2 f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_eeaeacd53ffeXzDD2AkfL215X9 行=session_1791371226216_1dfz0cxzk Execute task U (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 4 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee9f30227ffeUO71DKmo67fKCU#1 ses=ses_ee9f30227ffeUO71DKmo67fKCU admitted=1791371314319 送模型=1791371314330 差=11ms step=null 首工具=null end=进行中
  - ses_ee9f30227ffeUO71DKmo67fKCU#2 ses=ses_ee9f30227ffeUO71DKmo67fKCU admitted=1791371329041 送模型=1791371329071 差=30ms step=1 首工具=null end=1791371331075(stop)
  - ses_ee9f30227ffeUO71DKmo67fKCU#3 ses=ses_ee9f30227ffeUO71DKmo67fKCU admitted=1791371344958 送模型=1791371345121 差=163ms step=2 首工具=1791371348659 end=1791371360297(stop)
  - ses_ee9f27b66ffeS9M5Hu7T0zG7Gl#4 ses=ses_ee9f27b66ffeS9M5Hu7T0zG7Gl admitted=1791371348792 送模型=1791371348902 差=110ms step=5 首工具=1791371350608 end=1791371358137(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/757（截断 693），根 28 个，深度不可判（孤儿/环）0 个
  -  session_1791371231402_pt6og2wkb 核=ses_ee9f30227ffeUO71DKmo67fKCU origin=user status=idle name=未命名
  - # session_1791371347388_rrs1305yi 核=ses_ee9f27b66ffeS9M5Hu7T0zG7Gl origin=delegation status=succeeded name=统计模块目录py文件数
  -  session_1791371226303_tsgd3isos 核=ses_eeaffd316ffeHKenX0ipvbd9Ug origin=user status=idle name=两步后台任务执行 f20b63r1353692
  -  session_1791371226297_ql1yaj3jg 核=ses_eeafb5f27ffeZyfn5Eu0Jatglt origin=user status=idle name=并行打开三个终端测试显示效果
  - # session_1791371226292_fo2dnq2z2 核=ses_eeafaa39cffewnJ7Mik8Q1Fz03 origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - ## session_1791371226287_p3vdpj2so 核=ses_eeafa998dffeR22py63lXcOFB6 origin=delegation status=idle name=Execute sleep command (@eureka subagent)
  - # session_1791371226281_1et5zyl76 核=ses_eeafaa4fcffeI6yUgEAu8gvlqq origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  -  session_1791371226271_tmi3k0oh3 核=ses_eeaf586b2ffecHCDttyJzhzpi6 origin=user status=idle name=并行打开三个终端测试显示效果
  - # session_1791371226264_n7cegmjq6 核=ses_eeaf8beb3ffesM5AqiUww4aFeE origin=governance status=idle name=GN-004
  -  session_1791371226259_wyg6g01cf 核=ses_eeafac4c1ffez4uG77Y4FgBHzt origin=user status=idle name=F20B63 两步嵌套子代理顺序执行
  -  session_1791371226253_ahfgkfat2 核=ses_eeaf005b4ffei8kpL03tHjKKp8 origin=user status=idle name=写入 S2:步1 状态锚点文件
  -  session_1791371226247_ggvoxwtvt 核=ses_eeaeff1e5ffePCBDCR4IZBPK0d origin=user status=idle name=写入 S2:步2 状态锚点 JSON 文件
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 10 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee9f30227ffeUO71DKmo67fKCU [kernel] idle→busy @1791371329071（session.status）
  - ses_ee9f30227ffeUO71DKmo67fKCU [kernel] busy→idle @1791371331084（session.status）
  - ses_ee9f30227ffeUO71DKmo67fKCU [kernel] idle→busy @1791371345121（session.status）
  - ses_ee9f27b66ffeS9M5Hu7T0zG7Gl [lifecycle] null→spawned @1791371348678（subagent-start）
  - ses_ee9f27b66ffeS9M5Hu7T0zG7Gl [kernel] null→busy @1791371348902（session.status）
  - ses_ee9f27b66ffeS9M5Hu7T0zG7Gl [lifecycle] spawned→finished @1791371358246（subagent-finish）
  - ses_ee9f27b66ffeS9M5Hu7T0zG7Gl [kernel] busy→idle @1791371358258（session.status）
  - ses_ee9f30227ffeUO71DKmo67fKCU [kernel] busy→idle @1791371360431（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=3 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=614 p50=622 p99=622 max=622 B
  - message.updated: n=39 min=365 p50=573 p99=651 max=651 B
  - session.next.text.started: n=7 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=16 min=614 p50=712 p99=781 max=781 B
  - session.status: n=28 min=141 p50=141 p99=141 max=141 B
  - session.error: n=2 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=11 min=133 p50=133 p99=133 max=133 B
事件总数 648
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=19ms p95=19ms max=19ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 355，首行 seq 24，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 156 / 聚合 396（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 512ms
核 KRL: FAILED，就绪耗时 512ms
桥 BRG: IDLE，就绪耗时 512ms
渲 RND: ACTIVE，就绪耗时 512ms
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
