eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T23:27:06.395Z
实例标识: P4FPB（mode=dev，offset=0）
主进程 uptime: 00:07:24
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=eb70a5aa9a04d30758c40739e2835c7e

链与链线
--------
链线形态: continuous（PULSE AGE=501ms，T_path_ok=1500ms，判定时刻 2026-10-07T23:27:06.395Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T23:27:06.016Z（reportAge=379ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 501ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 437 次，最长 369ms，p50=92ms p99=320ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T23:22:01.275Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=4 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T23:27:06.015Z
链位 2 核 KRL: FAILED，末次应答 71ms，asOf 2026-10-07T23:27:06.015Z
链位 3 桥 BRG: ACTIVE，末次应答 46ms，asOf 2026-10-07T23:27:06.015Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T23:27:06.015Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T23:27:06.015Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T23:27:06.015Z
核 KRL: FAILED，末次应答 71ms，asOf 2026-10-07T23:27:06.015Z
桥 BRG: ACTIVE，末次应答 46ms，asOf 2026-10-07T23:27:06.015Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T23:27:06.015Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T23:27:06.015Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 2ms，asOf 2026-10-07T23:21:54.997Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T23:21:54.302Z
U1: IDLE，末次活动 2026-10-07T23:19:35.533Z
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T23:27:06.016Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_ee9444539ffe15ehxcOob5Ajon 行=session_1791415319175_5bdcgyy83 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee92cacbaffeyCeA7K3uxX6fbv 行=session_1791415319162_se5ndbjh9 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee91e462cffebnP9Dn2L3cFUMm 行=session_1791415319131_li1r8hidd 统计 modules 下 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee8dbc688ffeCGn7U8vyPY8zXr 行=session_1791415319105_quf29aumg 执行任务U (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 6 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee7512fb1ffeRGZ2XTuUYE1aNk#1 ses=ses_ee7512fb1ffeRGZ2XTuUYE1aNk admitted=1791415489279 送模型=1791415489279 差=0ms step=null 首工具=null end=进行中
  - ses_ee7512fb1ffeRGZ2XTuUYE1aNk#2 ses=ses_ee7512fb1ffeRGZ2XTuUYE1aNk admitted=1791415507533 送模型=1791415507644 差=111ms step=1 首工具=null end=进行中
  - ses_f0f968ad3ffe8fQQt199wieJjn#3 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791415555787 送模型=1791415555570 差=-217ms step=null 首工具=null end=进行中
  - ses_f0f968ad3ffe8fQQt199wieJjn#4 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791415569626 送模型=1791415569732 差=106ms step=null 首工具=null end=进行中
  - ses_ee7512fb1ffeRGZ2XTuUYE1aNk#5 ses=ses_ee7512fb1ffeRGZ2XTuUYE1aNk admitted=1791415603590 送模型=1791415603711 差=121ms step=null 首工具=null end=进行中
  - ses_ee7512fb1ffeRGZ2XTuUYE1aNk#6 ses=ses_ee7512fb1ffeRGZ2XTuUYE1aNk admitted=1791415620466 送模型=1791415620572 差=106ms step=null 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/763（截断 699），根 22 个，深度不可判（孤儿/环）0 个
  -  session_1791415458075_ai0933awj 核=ses_ee7512fb1ffeRGZ2XTuUYE1aNk origin=user status=idle name=未命名
  -  session_1791415449014_4tvh1njz9 核= origin=user status=idle name=未命名
  -  session_1791415439948_n8qrjct7t 核= origin=user status=idle name=未命名
  -  session_1791415434861_yfg83cssr 核= origin=user status=idle name=未命名
  -  session_1791415347116_1gm58ctw1 核= origin=user status=idle name=未命名
  -  session_1791415338035_bfqpwfxwb 核= origin=user status=idle name=未命名
  -  session_1791415328966_ws304dlsl 核= origin=user status=idle name=未命名
  -  session_1791415323811_vaffugbwq 核= origin=user status=idle name=未命名
  -  session_1791415319181_kvmysdsvw 核=ses_ee957a89affevocR9ha2uepb6I origin=user status=idle name=New session - 2026-10-07T13:58:13.605Z
  - # session_1791415319175_5bdcgyy83 核=ses_ee9444539ffe15ehxcOob5Ajon origin=delegation status=idle name=统计 modules 目录 py 文件数 (@explore subagent)
  -  session_1791415319169_mdc34rrql 核=ses_ee9451d59ffen8j1h8NWk9yCiB origin=user status=idle name=New session - 2026-10-07T14:18:28.902Z
  - # session_1791415319162_se5ndbjh9 核=ses_ee92cacbaffeyCeA7K3uxX6fbv origin=delegation status=idle name=统计 modules 目录 py 文件数 (@explore subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 10 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee7512fb1ffeRGZ2XTuUYE1aNk [kernel] idle→busy @1791415507644（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] null→busy @1791415555570（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791415555604（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791415569732（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791415569798（session.status）
  - ses_ee7512fb1ffeRGZ2XTuUYE1aNk [kernel] busy→idle @1791415603764（session.status）
  - ses_ee7512fb1ffeRGZ2XTuUYE1aNk [kernel] idle→busy @1791415620572（session.status）
  - ses_ee7512fb1ffeRGZ2XTuUYE1aNk [kernel] busy→idle @1791415620666（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=5 min=80 p50=80 p99=80 max=80 B
  - session.updated: n=8 min=675 p50=687 p99=687 max=687 B
  - session.next.reasoning.ended: n=2 min=468 p50=1498 p99=1498 max=1498 B
  - session.next.text.started: n=6 min=225 p50=225 p99=225 max=225 B
  - session.next.text.delta: n=512 min=237 p50=242 p99=246 max=248 B
  - session.next.text.ended: n=2 min=6525 p50=10173 p99=10173 max=10173 B
  - session.next.step.ended: n=2 min=366 p50=368 p99=368 max=368 B
  - message.updated: n=12 min=365 p50=391 p99=646 max=646 B
事件总数 3126
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1791415318740_xzub1pt7m 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791415318757_1rrdirjqt 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791415318748_fzjw4v4kb 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 170 条，seq 游标 183，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 23 / 聚合 3066（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 506ms
核 KRL: FAILED，就绪耗时 506ms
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
