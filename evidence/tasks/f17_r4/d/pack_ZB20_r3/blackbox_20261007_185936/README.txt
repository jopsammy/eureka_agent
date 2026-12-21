eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T10:59:36.414Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:05:46
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=511ms，T_path_ok=1500ms，判定时刻 2026-10-07T10:59:36.414Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T10:59:35.208Z（reportAge=1206ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 511ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 178 次，最长 393ms，p50=79ms p99=259ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T10:56:05.733Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=3 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T10:59:35.936Z
链位 2 核 KRL: ACTIVE，末次应答 2ms，asOf 2026-10-07T10:59:35.936Z
链位 3 桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-07T10:59:35.936Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T10:59:35.936Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T10:59:35.936Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T10:59:35.936Z
核 KRL: ACTIVE，末次应答 2ms，asOf 2026-10-07T10:59:35.936Z
桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-07T10:59:35.936Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T10:59:35.936Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T10:59:35.936Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 0ms，asOf 2026-10-07T10:56:00.013Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T10:55:59.780Z
U1: IDLE，末次活动 2026-10-07T08:12:57.953Z
U2: IDLE，末次活动 2026-10-07T10:52:08.641Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T10:59:35.208Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 7 条，采样口径=recent_main_fallback
  - 核=ses_ee9fb715affey44SFSn5ri8jiU 行=session_1791370760681_5wgsakj7y 统计modules目录py文件数/delegation/succeeded
  - 核=ses_eeafdd388ffeacEy1Q2oiRDihK 行=session_1791370563579_e2q2ya79e GN-004/governance/idle
  - 核=ses_eeaffbdaeffep63JISIGtkyGA4 行=session_1791370563587_9rm8k56m5 f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_eeafa998dffeR22py63lXcOFB6 行=session_1791370563551_rot2sur7i Execute sleep command (@eureka subagent)/delegation/idle
  - 核=ses_eeaf8beb3ffesM5AqiUww4aFeE 行=session_1791370563527_xz53uexy2 GN-004/governance/idle
  - 核=ses_eeafaa4fcffeI6yUgEAu8gvlqq 行=session_1791370563541_8z5iyutdp f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_eeafaa39cffewnJ7Mik8Q1Fz03 行=session_1791370563559_ub9vs64tf f20b63-sleep-b (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 4 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee9fc1d5effeoU3kfmUyN4R5ue#1 ses=ses_ee9fc1d5effeoU3kfmUyN4R5ue admitted=1791370717785 送模型=1791370717892 差=107ms step=null 首工具=null end=进行中
  - ses_ee9fc1d5effeoU3kfmUyN4R5ue#2 ses=ses_ee9fc1d5effeoU3kfmUyN4R5ue admitted=1791370732591 送模型=1791370732738 差=147ms step=1 首工具=null end=1791370740575(stop)
  - ses_ee9fc1d5effeoU3kfmUyN4R5ue#3 ses=ses_ee9fc1d5effeoU3kfmUyN4R5ue admitted=1791370757249 送模型=1791370757399 差=150ms step=2 首工具=1791370761350 end=1791370767415(stop)
  - ses_ee9fb715affey44SFSn5ri8jiU#4 ses=ses_ee9fb715affey44SFSn5ri8jiU admitted=1791370761355 送模型=1791370761356 差=1ms step=3 首工具=1791370761379 end=1791370765136(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/764（截断 700），根 33 个，深度不可判（孤儿/环）0 个
  -  session_1791370702901_906soe2m9 核=ses_ee9fc1d5effeoU3kfmUyN4R5ue origin=user status=idle name=未命名
  - # session_1791370760681_5wgsakj7y 核=ses_ee9fb715affey44SFSn5ri8jiU origin=delegation status=succeeded name=统计modules目录py文件数
  -  session_1791370693815_pobxdpoku 核= origin=user status=idle name=未命名
  -  session_1791370684755_gdzvsn5pi 核= origin=user status=idle name=未命名
  -  session_1791370679695_jddmcdwas 核= origin=user status=idle name=未命名
  -  session_1791370592154_73liguc9p 核= origin=user status=idle name=未命名
  -  session_1791370583096_gafrxz5ab 核= origin=user status=idle name=未命名
  -  session_1791370574033_0u8l61xxh 核= origin=user status=idle name=未命名
  -  session_1791370568385_6n3juh4nw 核= origin=user status=idle name=未命名
  - # session_1791370563587_9rm8k56m5 核=ses_eeaffbdaeffep63JISIGtkyGA4 origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791370563579_e2q2ya79e 核=ses_eeafdd388ffeacEy1Q2oiRDihK origin=governance status=idle name=GN-004
  -  session_1791370563573_k2hg476hs 核=ses_eeaffd316ffeHKenX0ipvbd9Ug origin=user status=idle name=两步后台任务执行 f20b63r1353692
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 10 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee9fc1d5effeoU3kfmUyN4R5ue [kernel] idle→busy @1791370732738（session.status）
  - ses_ee9fc1d5effeoU3kfmUyN4R5ue [kernel] busy→idle @1791370740702（session.status）
  - ses_ee9fc1d5effeoU3kfmUyN4R5ue [kernel] idle→busy @1791370757399（session.status）
  - ses_ee9fb715affey44SFSn5ri8jiU [lifecycle] null→spawned @1791370761351（subagent-start）
  - ses_ee9fb715affey44SFSn5ri8jiU [kernel] null→busy @1791370761356（session.status）
  - ses_ee9fb715affey44SFSn5ri8jiU [lifecycle] spawned→finished @1791370765254（subagent-finish）
  - ses_ee9fb715affey44SFSn5ri8jiU [kernel] busy→idle @1791370765285（session.status）
  - ses_ee9fc1d5effeoU3kfmUyN4R5ue [kernel] busy→idle @1791370767517（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=3 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=615 p50=620 p99=620 max=620 B
  - message.updated: n=31 min=365 p50=571 p99=649 max=649 B
  - session.next.text.started: n=7 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=14 min=615 p50=683 p99=777 max=777 B
  - session.status: n=24 min=141 p50=141 p99=141 max=141 B
  - session.error: n=2 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=9 min=133 p50=133 p99=133 max=133 B
事件总数 602
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=1ms p95=1ms max=1ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 331，首行 seq 9，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 144 / 聚合 378（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 517ms
核 KRL: FAILED，就绪耗时 517ms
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
