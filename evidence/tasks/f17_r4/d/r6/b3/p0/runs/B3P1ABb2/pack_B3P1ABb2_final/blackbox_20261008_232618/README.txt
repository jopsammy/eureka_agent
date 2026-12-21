eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T15:26:17.995Z
实例标识: B3P1ABb2（mode=dev，offset=0）
主进程 uptime: 00:06:18
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=93f136eb224296ec80f54a4b6bfc4576

链与链线
--------
链线形态: continuous（PULSE AGE=504ms，T_path_ok=1500ms，判定时刻 2026-10-08T15:26:17.995Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T15:26:17.415Z（reportAge=580ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 504ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 566 次，最长 450ms，p50=146ms p99=229ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T15:21:52.073Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=2 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T15:26:17.915Z
链位 2 核 KRL: ACTIVE，末次应答 7ms，asOf 2026-10-08T15:26:17.915Z
链位 3 桥 BRG: IDLE，末次应答 32ms，asOf 2026-10-08T15:26:17.915Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T15:26:17.915Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T15:26:17.915Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T15:26:17.915Z
核 KRL: ACTIVE，末次应答 7ms，asOf 2026-10-08T15:26:17.915Z
桥 BRG: IDLE，末次应答 32ms，asOf 2026-10-08T15:26:17.915Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T15:26:17.915Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T15:26:17.915Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-08T15:21:46.323Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T15:21:45.554Z
U1: IDLE，末次活动 2026-10-08T15:19:51.047Z
U2: IDLE，末次活动 2026-10-08T15:20:28.745Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T15:26:17.415Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_ee4dcf772ffe5SCbEC3XrkIUEN 行=session_1791472908804_mgx2y80er 执行一条bash命令 (@general subagent)/delegation/idle
  - 核=ses_ee4d8530effeBJ0HzWjVTYcBYJ 行=session_1791472908753_w51b16lax 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee4d85b78ffe4n73Ag0RuZbdYs 行=session_1791472908722_c6twiowys f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee4d842c5ffeQmOjE4sUUlQrkL 行=session_1791472908731_eimvi0uil GN-004/governance/idle
  - 核=ses_ee4d859edffefsuFynXySx5a5y 行=session_1791472908761_pnv9vrl0b f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee4d6fd99ffehlVMyq9J0f9YYl 行=session_1791472908651_595xy7949 Execute task U sleep 600 (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 2 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee3e35024ffeou8RoJW890y5sj#1 ses=ses_ee3e35024ffeou8RoJW890y5sj admitted=1791473012680 送模型=1791473012769 差=89ms step=1 首工具=null end=1791473032529(stop)
  - ses_ee3e35024ffeou8RoJW890y5sj#2 ses=ses_ee3e35024ffeou8RoJW890y5sj admitted=1791473059265 送模型=1791473059387 差=122ms step=1 首工具=null end=1791473134284(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/758（截断 694），根 31 个，深度不可判（孤儿/环）0 个
  -  session_1791472922402_y7j8l7vui 核=ses_ee3e35024ffeou8RoJW890y5sj origin=user status=idle name=未命名
  -  session_1791472916745_j0lo20tv6 核= origin=user status=idle name=未命名
  -  session_1791472908878_cnsmmoq03 核=ses_ee4eef32bffexijFxBYgXuDotB origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  -  session_1791472908866_3o6mn59gc 核=ses_ee4ebb32dffevZvwRkZZchQSmD origin=user status=idle name=New session - 2026-10-08T10:34:37.650Z
  -  session_1791472908856_s4gsux0gf 核=ses_ee4eb831effeh5xQFZ5a4N4Nvi origin=user status=idle name=New session - 2026-10-08T10:34:49.954Z
  -  session_1791472908844_pfcui9bc9 核=ses_ee4e45e55ffeMrEaeOq6rNQsuj origin=user status=idle name=New session - 2026-10-08T10:42:38.122Z
  -  session_1791472908834_q83wgjs94 核=ses_ee4e45818ffem7dDsCM4rClei9 origin=user status=idle name=New session - 2026-10-08T10:42:39.719Z
  -  session_1791472908823_jh4as3c1t 核=ses_ee4df8e96ffeXOvJaMaADCtME1 origin=user status=idle name=运行 Python 打印命令
  -  session_1791472908813_pletf30rw 核=ses_ee4e42308ffeNrHROjx9LEW5yz origin=user status=idle name=New session - 2026-10-08T10:42:53.303Z
  - # session_1791472908804_mgx2y80er 核=ses_ee4dcf772ffe5SCbEC3XrkIUEN origin=delegation status=idle name=执行一条bash命令 (@general subagent)
  -  session_1791472908796_u2ngs3ifi 核=ses_ee4dd35d6ffeOKwvmxuuB2T1MN origin=user status=idle name=分两步执行命令与子代理收口
  -  session_1791472908789_xezr5pxnp 核=ses_ee4dcff1cffef4OOEt4p2Hdnkx origin=user status=idle name=S2:步1 状态锚点写入
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 4 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee3e35024ffeou8RoJW890y5sj [kernel] null→busy @1791473012769（session.status）
  - ses_ee3e35024ffeou8RoJW890y5sj [kernel] busy→idle @1791473032548（session.status）
  - ses_ee3e35024ffeou8RoJW890y5sj [kernel] idle→busy @1791473059387（session.status）
  - ses_ee3e35024ffeou8RoJW890y5sj [kernel] busy→idle @1791473134400（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=2 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=614 p50=614 p99=614 max=614 B
  - message.updated: n=12 min=365 p50=571 p99=645 max=645 B
  - session.next.text.started: n=4 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=7 min=614 p50=696 p99=697 max=697 B
  - session.status: n=10 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=4 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=2 min=243 p50=243 p99=243 max=243 B
事件总数 3797
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 157 条，seq 游标 170，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 23 / 聚合 3749（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 504ms
核 KRL: ACTIVE，就绪耗时 504ms
桥 BRG: IDLE，就绪耗时 504ms
渲 RND: ACTIVE，就绪耗时 504ms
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
