eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T15:16:03.039Z
实例标识: B3P1ON（mode=dev，offset=0）
主进程 uptime: 00:06:01
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=93f136eb224296ec80f54a4b6bfc4576

链与链线
--------
链线形态: continuous（PULSE AGE=502ms，T_path_ok=1500ms，判定时刻 2026-10-08T15:16:03.039Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T15:16:02.701Z（reportAge=338ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 502ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 410 次，最长 471ms，p50=142ms p99=373ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T15:11:59.659Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=2 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T15:16:02.701Z
链位 2 核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-08T15:16:02.701Z
链位 3 桥 BRG: IDLE，末次应答 30ms，asOf 2026-10-08T15:16:02.701Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T15:16:02.701Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T15:16:02.701Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T15:16:02.701Z
核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-08T15:16:02.701Z
桥 BRG: IDLE，末次应答 30ms，asOf 2026-10-08T15:16:02.701Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T15:16:02.701Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T15:16:02.701Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 0ms，asOf 2026-10-08T15:11:52.480Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T15:11:52.016Z
U1: IDLE，末次活动 2026-10-08T15:09:52.104Z
U2: IDLE，末次活动 2026-10-08T15:10:24.219Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T15:16:02.701Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_ee4dcf772ffe5SCbEC3XrkIUEN 行=session_1791472316637_cp2c2qig4 执行一条bash命令 (@general subagent)/delegation/idle
  - 核=ses_ee4d8530effeBJ0HzWjVTYcBYJ 行=session_1791472316584_pcbwr2mfu 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee4d85b78ffe4n73Ag0RuZbdYs 行=session_1791472316554_iwmfqixou f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee4d842c5ffeQmOjE4sUUlQrkL 行=session_1791472316562_jvo8zetc1 GN-004/governance/idle
  - 核=ses_ee4d859edffefsuFynXySx5a5y 行=session_1791472316595_688u9crea f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee4d6fd99ffehlVMyq9J0f9YYl 行=session_1791472316490_umflovc3w Execute task U sleep 600 (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 2 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee3ec63e8ffewHkTaP8hcbGpMN#1 ses=ses_ee3ec63e8ffewHkTaP8hcbGpMN admitted=1791472417983 送模型=1791472418137 差=154ms step=1 首工具=null end=1791472431915(stop)
  - ses_ee3ec63e8ffewHkTaP8hcbGpMN#2 ses=ses_ee3ec63e8ffewHkTaP8hcbGpMN admitted=1791472457404 送模型=1791472457605 差=201ms step=1 首工具=null end=1791472523483(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/757（截断 693），根 31 个，深度不可判（孤儿/环）0 个
  -  session_1791472327260_4g2bau47t 核=ses_ee3ec63e8ffewHkTaP8hcbGpMN origin=user status=idle name=未命名
  -  session_1791472316705_18g67p272 核=ses_ee4ee3cabffezQJ6tHOyIV2CyI origin=governance status=idle name=GN-004
  -  session_1791472316696_3lzf55stf 核=ses_ee4eef32bffexijFxBYgXuDotB origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  -  session_1791472316687_rhi5vk6x6 核=ses_ee4ebb32dffevZvwRkZZchQSmD origin=user status=idle name=New session - 2026-10-08T10:34:37.650Z
  -  session_1791472316679_6tzwqsksv 核=ses_ee4eb831effeh5xQFZ5a4N4Nvi origin=user status=idle name=New session - 2026-10-08T10:34:49.954Z
  -  session_1791472316671_06fexxxgt 核=ses_ee4e45e55ffeMrEaeOq6rNQsuj origin=user status=idle name=New session - 2026-10-08T10:42:38.122Z
  -  session_1791472316664_mm1jfoszg 核=ses_ee4e45818ffem7dDsCM4rClei9 origin=user status=idle name=New session - 2026-10-08T10:42:39.719Z
  -  session_1791472316654_4wlwtuli4 核=ses_ee4df8e96ffeXOvJaMaADCtME1 origin=user status=idle name=运行 Python 打印命令
  -  session_1791472316646_3zg7upea1 核=ses_ee4e42308ffeNrHROjx9LEW5yz origin=user status=idle name=New session - 2026-10-08T10:42:53.303Z
  - # session_1791472316637_cp2c2qig4 核=ses_ee4dcf772ffe5SCbEC3XrkIUEN origin=delegation status=idle name=执行一条bash命令 (@general subagent)
  -  session_1791472316628_e1mso69et 核=ses_ee4dd35d6ffeOKwvmxuuB2T1MN origin=user status=idle name=分两步执行命令与子代理收口
  -  session_1791472316620_dm3k562jt 核=ses_ee4dcff1cffef4OOEt4p2Hdnkx origin=user status=idle name=S2:步1 状态锚点写入
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 4 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee3ec63e8ffewHkTaP8hcbGpMN [kernel] null→busy @1791472418137（session.status）
  - ses_ee3ec63e8ffewHkTaP8hcbGpMN [kernel] busy→idle @1791472431943（session.status）
  - ses_ee3ec63e8ffewHkTaP8hcbGpMN [kernel] idle→busy @1791472457605（session.status）
  - ses_ee3ec63e8ffewHkTaP8hcbGpMN [kernel] busy→idle @1791472523607（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=616 p50=616 p99=616 max=616 B
  - message.updated: n=12 min=365 p50=571 p99=644 max=644 B
  - session.next.text.started: n=4 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=7 min=616 p50=691 p99=692 max=692 B
  - session.status: n=10 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=4 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
事件总数 3756
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 161 条，seq 游标 218，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 68 / 聚合 3660（使 seq 洞可解释）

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
