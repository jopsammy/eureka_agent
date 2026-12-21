eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T15:35:47.534Z
实例标识: B3P1ABc（mode=dev，offset=0）
主进程 uptime: 00:06:00
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=93f136eb224296ec80f54a4b6bfc4576

链与链线
--------
链线形态: continuous（PULSE AGE=511ms，T_path_ok=1500ms，判定时刻 2026-10-08T15:35:47.534Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T15:35:46.685Z（reportAge=849ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 511ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 35 次，最长 675ms，p50=99ms p99=675ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T15:31:44.487Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=2 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T15:35:47.206Z
链位 2 核 KRL: ACTIVE，末次应答 7ms，asOf 2026-10-08T15:35:47.206Z
链位 3 桥 BRG: ACTIVE，末次应答 81ms，asOf 2026-10-08T15:35:47.206Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T15:35:47.206Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T15:35:47.206Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T15:35:47.206Z
核 KRL: ACTIVE，末次应答 7ms，asOf 2026-10-08T15:35:47.206Z
桥 BRG: ACTIVE，末次应答 81ms，asOf 2026-10-08T15:35:47.206Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T15:35:47.206Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T15:35:47.206Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-08T15:31:39.315Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T15:31:38.379Z
U1: IDLE，末次活动 2026-10-08T15:29:34.496Z
U2: IDLE，末次活动 2026-10-08T15:31:39.297Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T15:35:46.685Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_ee4dcf772ffe5SCbEC3XrkIUEN 行=session_1791473501370_tabrtv00h 执行一条bash命令 (@general subagent)/delegation/idle
  - 核=ses_ee4d8530effeBJ0HzWjVTYcBYJ 行=session_1791473501319_nx0tve4e5 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee4d85b78ffe4n73Ag0RuZbdYs 行=session_1791473501288_29ncjvjdb f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee4d842c5ffeQmOjE4sUUlQrkL 行=session_1791473501298_0for4kcnm GN-004/governance/idle
  - 核=ses_ee4d859edffefsuFynXySx5a5y 行=session_1791473501328_k1oiaqczo f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee4d6fd99ffehlVMyq9J0f9YYl 行=session_1791473501221_5xytl26va Execute task U sleep 600 (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 5 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee3dd7865ffejrNghMGMoT1Xfm#1 ses=ses_ee3dd7865ffejrNghMGMoT1Xfm admitted=1791473415005 送模型=1791473414958 差=-47ms step=1 首工具=null end=1791473465923(stop)
  - ses_ee3df1752ffe8FE4atavKppjTy#2 ses=ses_ee3df1752ffe8FE4atavKppjTy admitted=1791473467256 送模型=1791473466298 差=-958ms step=1 首工具=null end=1791473530691(stop)
  - ses_ee3df763affeZTHhgSIDyDLUh4#3 ses=ses_ee3df763affeZTHhgSIDyDLUh4 admitted=1791473530948 送模型=1791473531397 差=449ms step=1 首工具=null end=1791473593433(stop)
  - ses_ee3da41e1fferZyDA2SLT6kx1m#4 ses=ses_ee3da41e1fferZyDA2SLT6kx1m admitted=1791473739351 送模型=1791473739100 差=-251ms step=null 首工具=null end=进行中
  - ses_ee3d87631ffe2GUoN6LokRk090#5 ses=ses_ee3d87631ffe2GUoN6LokRk090 admitted=1791473742291 送模型=1791473742399 差=108ms step=1 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/759（截断 695），根 27 个，深度不可判（孤儿/环）0 个
  -  session_1791473515674_argnqn5al 核=ses_ee3da41e1fferZyDA2SLT6kx1m origin=user status=idle name=未命名
  -  session_1791473721568_ry0n5242h 核=ses_ee3d87631ffe2GUoN6LokRk090 origin=user status=idle name=New session - 2026-10-08T15:35:15.662Z
  -  session_1791473509590_4b20i556j 核= origin=user status=idle name=未命名
  - # session_1791473501370_tabrtv00h 核=ses_ee4dcf772ffe5SCbEC3XrkIUEN origin=delegation status=idle name=执行一条bash命令 (@general subagent)
  -  session_1791473501362_ywgxv5mw5 核=ses_ee4dd35d6ffeOKwvmxuuB2T1MN origin=user status=idle name=分两步执行命令与子代理收口
  -  session_1791473501354_re0k3u8cj 核=ses_ee4dcff1cffef4OOEt4p2Hdnkx origin=user status=idle name=S2:步1 状态锚点写入
  -  session_1791473501347_zcn0y9eqv 核=ses_ee4dce7f0ffe7pvkr3lbJJEucg origin=user status=idle name=写入 S2:步2 状态锚点
  -  session_1791473501339_229dbx4z6 核=ses_ee4dbbef2ffezaJLuTi19XH44X origin=user status=idle name=运行 Python 打印命令并回复已完成
  - # session_1791473501328_k1oiaqczo 核=ses_ee4d859edffefsuFynXySx5a5y origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - ## session_1791473501319_nx0tve4e5 核=ses_ee4d8530effeBJ0HzWjVTYcBYJ origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791473501288_29ncjvjdb 核=ses_ee4d85b78ffe4n73Ag0RuZbdYs origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791473501298_0for4kcnm 核=ses_ee4d842c5ffeQmOjE4sUUlQrkL origin=governance status=idle name=GN-004
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 15 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee3df1752ffe8FE4atavKppjTy [coordinator] null→idle @1791473515634（coordinator.diff）
  - ses_ee3df1752ffe8FE4atavKppjTy [lifecycle] spawned→finished @1791473530862（subagent-finish）
  - ses_ee3df1752ffe8FE4atavKppjTy [kernel] busy→idle @1791473530886（session.status）
  - ses_ee3df763affeZTHhgSIDyDLUh4 [kernel] null→busy @1791473531397（session.status）
  - ses_ee3df763affeZTHhgSIDyDLUh4 [kernel] busy→idle @1791473593654（session.status）
  - ses_ee3da41e1fferZyDA2SLT6kx1m [kernel] null→busy @1791473739100（session.status）
  - ses_ee3da41e1fferZyDA2SLT6kx1m [kernel] busy→idle @1791473739148（session.status）
  - ses_ee3d87631ffe2GUoN6LokRk090 [kernel] null→busy @1791473742399（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=2 min=80 p50=80 p99=80 max=80 B
  - session.next.step.started: n=5 min=243 p50=243 p99=243 max=243 B
  - session.next.reasoning.started: n=5 min=235 p50=235 p99=235 max=235 B
  - session.next.reasoning.delta: n=512 min=242 p50=245 p99=252 max=256 B
  - session.next.tool.success: n=2 min=2452 p50=4250 p99=4250 max=4250 B
  - session.next.step.ended: n=6 min=364 p50=366 p99=373 max=373 B
  - message.updated: n=26 min=365 p50=642 p99=651 max=651 B
  - session.status: n=20 min=141 p50=141 p99=141 max=141 B
事件总数 8554
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1791473500793_213krc1li 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791473500793_213krc1li 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791473500793_213krc1li 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 174 条，seq 游标 205，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 45 / 聚合 8457（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 509ms
核 KRL: ACTIVE，就绪耗时 509ms
桥 BRG: IDLE，就绪耗时 509ms
渲 RND: ACTIVE，就绪耗时 509ms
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
