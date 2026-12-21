eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T13:19:53.335Z
实例标识: B3ATTR（mode=dev，offset=0）
主进程 uptime: 00:17:49
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=eb70a5aa9a04d30758c40739e2835c7e

链与链线
--------
链线形态: continuous（PULSE AGE=502ms，T_path_ok=1500ms，判定时刻 2026-10-08T13:19:53.335Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T13:19:52.752Z（reportAge=583ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 502ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 193 次，最长 1582ms，p50=150ms p99=1335ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T13:03:55.782Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=4 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T13:19:52.752Z
链位 2 核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-08T13:19:52.752Z
链位 3 桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-08T13:19:52.752Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T13:19:52.752Z
链位 5 监 WCH: ACTIVE，末次应答 0ms，asOf 2026-10-08T13:19:52.752Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T13:19:52.752Z
核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-08T13:19:52.752Z
桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-08T13:19:52.752Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T13:19:52.752Z
监 WCH: ACTIVE，末次应答 0ms，asOf 2026-10-08T13:19:52.752Z
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-08T13:03:50.970Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T13:03:50.512Z
U1: IDLE，末次活动 2026-10-08T13:01:56.101Z
U2: IDLE，末次活动 2026-10-08T13:02:25.254Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: ACTIVE，末次活动 2026-10-08T13:19:52.875Z
M8: ACTIVE，末次活动 2026-10-08T13:19:51.581Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: eurekasubaddtest（source_unavailable）
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 0 条，采样口径=active_turns

watcher 自激对照（watcherAudit，1.7.0 E50-d）
------------------------------------------
监听根对照: 期望 2 个 / 实际 2 个，missing=0 extra=0（extra>0 = 整仓被观测信号；自激强度见下方 aggregatedCount）
畸形根标注: 0 条
watcher 帧聚合累计（自激强度，源 eventTail.aggregatedCount）: 8901

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 12 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee45bd3a0ffecul0a1O70t72F7#5 ses=ses_ee45bd3a0ffecul0a1O70t72F7 admitted=1791465106638 送模型=1791465106713 差=75ms step=2 首工具=1791465111891 end=1791465499803(tool-calls)
  - ses_ee45bcddbffeW0mi5Kxfad4w7T#6 ses=ses_ee45bcddbffeW0mi5Kxfad4w7T admitted=1791465112166 送模型=1791465112562 差=396ms step=1 首工具=null end=进行中
  - ses_ee45bcd4effeAIEUz4w4DV2FcZ#7 ses=ses_ee45bcd4effeAIEUz4w4DV2FcZ admitted=1791465112934 送模型=1791465113231 差=297ms step=1 首工具=null end=1791465499427(stop)
  - ses_ee45bc18dffe73NxCtEJ0T8Zp7#8 ses=ses_ee45bc18dffe73NxCtEJ0T8Zp7 admitted=1791465177406 送模型=1791465178214 差=808ms step=3 首工具=1791465231252 end=1791465431861(tool-calls)
  - ses_ee4557ac3ffe3drv48rxX6Ntlx#9 ses=ses_ee4557ac3ffe3drv48rxX6Ntlx admitted=1791465557622 送模型=1791465557713 差=91ms step=1 首工具=null end=进行中
  - ses_ee4554cecffenGnU0eQZVu3Lu8#10 ses=ses_ee4554cecffenGnU0eQZVu3Lu8 admitted=1791465560062 送模型=1791465559286 差=-776ms step=null 首工具=null end=进行中
  - ses_ee4557ac3ffe3drv48rxX6Ntlx#11 ses=ses_ee4557ac3ffe3drv48rxX6Ntlx admitted=1791465559634 送模型=null 差=— step=null 首工具=null end=进行中
  - ses_ee454f2bdffelrzT3ydiT03qfc#12 ses=ses_ee454f2bdffelrzT3ydiT03qfc admitted=1791465586750 送模型=1791465587394 差=644ms step=null 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/767（截断 703），根 26 个，深度不可判（孤儿/环）0 个
  - # session_1791465586691_ssglmbq77 核=ses_ee454f2bdffelrzT3ydiT03qfc origin=governance status=idle name=GN-004
  - # session_1791465559941_xm6j7raho 核=ses_ee4554cecffenGnU0eQZVu3Lu8 origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  -  session_1791465557517_qrqbs4izi 核=ses_ee4557ac3ffe3drv48rxX6Ntlx origin=user status=idle name=F20B63B 嵌套子代理并发终止测试
  -  session_1791465341613_rsd3l6k97 核=ses_ee45a11abffeZNrjm2VJnVmTN2 origin=user status=idle name=F20B63B-R2-a1 受控并发终止测试
  - # session_1791465169353_ufp9d7aj0 核=ses_ee45bc18dffe73NxCtEJ0T8Zp7 origin=governance status=idle name=GN-004
  - ## session_1791465112810_0gvkl8fyl 核=ses_ee45bcd4effeAIEUz4w4DV2FcZ origin=delegation status=idle name=执行任务U受控阻塞测试 (@eureka subagent)
  - # session_1791465111986_eqruoi9u6 核=ses_ee45bcddbffeW0mi5Kxfad4w7T origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - # session_1791465106630_zwl5svsqk 核=ses_ee45bd3a0ffecul0a1O70t72F7 origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  -  session_1791465077323_fzl49t3zn 核=ses_ee45c45c1ffezy3pIsGLEBoSLS origin=user status=idle name=New session - 2026-10-08T13:11:17.310Z
  -  session_1791465058613_dpx6g28aa 核=ses_ee460f41cffezI3H58Gf8kdv0I origin=user status=idle name=F20B63 sleep 任务并发终止测试
  -  session_1791464644326_s4fbbgahe 核=ses_ee461a0eaffeLl14ViwBmS6kBI origin=user status=running name=未命名
  - # session_1791464633154_uxuu8cwbd 核=ses_ee58757bcffeGi4xAgecMglHr7 origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 19 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee45bc18dffe73NxCtEJ0T8Zp7 [kernel] null→busy @1791465178214（session.status）
  - ses_ee45bcd4effeAIEUz4w4DV2FcZ [lifecycle] spawned→finished @1791465499601（subagent-finish）
  - ses_ee45bcd4effeAIEUz4w4DV2FcZ [kernel] busy→idle @1791465499627（session.status）
  - ses_ee4557ac3ffe3drv48rxX6Ntlx [kernel] null→busy @1791465557713（session.status）
  - ses_ee4554cecffenGnU0eQZVu3Lu8 [kernel] null→busy @1791465559286（session.status）
  - ses_ee4554cecffenGnU0eQZVu3Lu8 [kernel] busy→idle @1791465559498（session.status）
  - ses_ee4554cecffenGnU0eQZVu3Lu8 [lifecycle] null→spawned @1791465559912（subagent-start）
  - ses_ee454f2bdffelrzT3ydiT03qfc [kernel] null→busy @1791465587394（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=4 min=80 p50=80 p99=80 max=80 B
  - session.created: n=6 min=545 p50=603 p99=622 max=622 B
  - message.updated: n=61 min=365 p50=571 p99=649 max=649 B
  - session.next.text.started: n=20 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=37 min=614 p50=695 p99=780 max=780 B
  - session.status: n=41 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=19 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=14 min=243 p50=243 p99=243 max=243 B
事件总数 8070
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=3 p50=895ms p95=1020ms max=1020ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 2
  - [orphan] parent_not_in_nodes: parentId=session_1791464632679_kd3632n1p 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791464632679_kd3632n1p 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 610，首行 seq 387，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 207 / 聚合 8901（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 515ms
核 KRL: ACTIVE，就绪耗时 515ms
桥 BRG: IDLE，就绪耗时 515ms
渲 RND: ACTIVE，就绪耗时 515ms
监 WCH: ACTIVE，就绪耗时 697369ms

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
