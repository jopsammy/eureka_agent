eureka 黑盒诊断导出包
====================
导出时刻: 2026-12-20T13:58:31.307Z
实例标识: dev-default（mode=dev，offset=0）
主进程 uptime: 05:05:18
schema 版本: snapshot 1.10.0 / ipc 1.2.1
dist md5: blackbox=null idePanel=null

链与链线
--------
链线形态: continuous（PULSE AGE=513ms，T_path_ok=1500ms，判定时刻 2026-12-20T13:58:31.307Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-12-20T13:58:30.937Z（reportAge=370ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 513ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 317 次，最长 454ms，p50=68ms p99=434ms（长任务时长分位口径）
hydration 时刻: 2026-12-20T09:03:13.870Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=7 fail=0
集群树 UI（clusterTree）: 面板关闭（present=false）trigger=idle 根=null 节点=0 运行=0 终止=0 选中=null
  终止事实（UI 投影）=0 归档快照=0 状态桶: running=0 blocked=0 requested=0 completed=0 terminated=0 unknown=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-12-20T13:58:30.935Z
链位 2 核 KRL: ACTIVE，末次应答 4ms，asOf 2026-12-20T13:58:30.935Z
链位 3 桥 BRG: IDLE，末次应答 4ms，asOf 2026-12-20T13:58:30.935Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-12-20T13:58:30.935Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-12-20T13:58:30.935Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-12-20T13:58:30.935Z
核 KRL: ACTIVE，末次应答 4ms，asOf 2026-12-20T13:58:30.935Z
桥 BRG: IDLE，末次应答 4ms，asOf 2026-12-20T13:58:30.935Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-12-20T13:58:30.935Z
监 WCH: ABSENT，末次应答 —，asOf 2026-12-20T13:58:30.935Z，启用条件: watcher_host_enabled===true
启 DEV: ABSENT，末次应答 —，asOf 2026-12-20T13:58:31.226Z，启用条件: mode==='dev'

模块活跃矩阵
------------
U0: ACTIVE，末次活动 2026-12-20T13:58:30.722Z
U1: IDLE，末次活动 2026-12-20T08:53:25.993Z
U2: IDLE，末次活动 2026-12-20T13:55:38.553Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-12-20T13:58:30.937Z
HSG: FAILED，末次活动 null，原因: tcp_refused（拒绝连接）
CUI: UNKNOWN，末次活动 null，原因: cui_status_absent

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_y7cladghmdpbvfkuttrw6v3j 行=session_1797773481440_0gi7j952p delegation/succeeded
  - 核=ses_knedusbleqq3y5jp3cjicury 行=session_1797773481441_1903uyv1d delegation/succeeded
  - 核=ses_pru2taxzck6an7oxew6sglsy 行=session_1797773481441_fyjbqtswi delegation/succeeded
  - 核=ses_elim3262hst3idfwk6rfuxhj 行=session_1797773481441_bpwal79li delegation/succeeded
  - 核=ses_ryft2my7m56cta4s6n6qdsto 行=session_1797772195984_7pgb48doo delegation/succeeded
  - 核=ses_cd6b3oaffk2muc4bz52lfkuz 行=session_1797772196003_dvmi2ny7l delegation/succeeded

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 12 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ryft2my7m56cta4s6n6qdsto#5 ses=ses_ryft2my7m56cta4s6n6qdsto admitted=null 送模型=1797772196001 差=— step=null 首工具=1797772200758 end=1797772414099(stop)
  - ses_cd6b3oaffk2muc4bz52lfkuz#6 ses=ses_cd6b3oaffk2muc4bz52lfkuz admitted=null 送模型=1797772196002 差=— step=null 首工具=1797772199442 end=1797772784246(stop)
  - ses_mots46i53tgq4qnxz33ilo6u#7 ses=ses_mots46i53tgq4qnxz33ilo6u admitted=null 送模型=1797773210593 差=— step=null 首工具=1797773216394 end=1797774938554(stop)
  - ses_y7cladghmdpbvfkuttrw6v3j#8 ses=ses_y7cladghmdpbvfkuttrw6v3j admitted=null 送模型=1797773481435 差=— step=null 首工具=1797773487616 end=1797774311845(stop)
  - ses_knedusbleqq3y5jp3cjicury#9 ses=ses_knedusbleqq3y5jp3cjicury admitted=null 送模型=1797773481436 差=— step=null 首工具=1797773486624 end=1797774200215(stop)
  - ses_pru2taxzck6an7oxew6sglsy#10 ses=ses_pru2taxzck6an7oxew6sglsy admitted=null 送模型=1797773481436 差=— step=null 首工具=1797773495886 end=1797774856738(stop)
  - ses_elim3262hst3idfwk6rfuxhj#11 ses=ses_elim3262hst3idfwk6rfuxhj admitted=null 送模型=1797773481436 差=— step=null 首工具=1797773500830 end=1797773618748(stop)
  - ses_ylh5ixhr2o43qcbsok66p744#12 ses=ses_ylh5ixhr2o43qcbsok66p744 admitted=null 送模型=1797774793296 差=— step=null 首工具=1797774794747 end=1797774833706(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 13/13，根 7 个，深度不可判（孤儿/环）0 个
  -  session_1797756802217_3hv8hxwtl 核=ses_btvhcfshphd36al7tngcdp5m origin=user status=idle name=试一下搜索功能
  -  session_1797701631270_zk83z5ii7 核=ses_7m6n7uxcdig3c3de65dqljf3 origin=user status=idle name=试一下搜索功能
  -  session_1797771576848_wsaj1jhpy 核=ses_jjg6vxus3j5cjr4qwzajlfem origin=user status=idle name=单条提示词如下： ```text 任务：生成一份可离线打开的高级 HTML 报告
  -  session_1797772042378_ysv58a1xh 核=ses_3dxy6z6htaki6ia52rd6qy7h origin=user status=idle name=<eureka-plan-mode:v1>单条提示词如下： ```text 任务
  - # session_1797772195984_7pgb48doo 核=ses_ryft2my7m56cta4s6n6qdsto origin=delegation status=succeeded name=环境与工具链侦察（只读）
  - # session_1797772196003_dvmi2ny7l 核=ses_cd6b3oaffk2muc4bz52lfkuz origin=delegation status=succeeded name=公开数据源可达性与基准侦察
  -  session_1797772439133_pj51u8q5w 核= origin=user status=idle name=未命名
  -  session_1797773162531_k0lvvvwar 核=ses_mots46i53tgq4qnxz33ilo6u origin=user status=idle name=想办法检查eurekaagent系统。检查确认，17+i模块是否均正常运作
  - # session_1797773481440_0gi7j952p 核=ses_y7cladghmdpbvfkuttrw6v3j origin=delegation status=succeeded name=核查模块0-7与5p
  - # session_1797773481441_1903uyv1d 核=ses_knedusbleqq3y5jp3cjicury origin=delegation status=succeeded name=核查模块8-16
  - # session_1797773481441_fyjbqtswi 核=ses_pru2taxzck6an7oxew6sglsy origin=delegation status=succeeded name=核查模块17与模块i
  - # session_1797773481441_bpwal79li 核=ses_elim3262hst3idfwk6rfuxhj origin=delegation status=succeeded name=扫描运行期错误日志与守护链
  …（共 13 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 46 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_y7cladghmdpbvfkuttrw6v3j [kernel] busy→idle @1797774311436（session.status）
  - ses_y7cladghmdpbvfkuttrw6v3j [coordinator] running→succeeded @1797774326327（coordinator.diff）
  - ses_pru2taxzck6an7oxew6sglsy [coordinator] failed→running @1797774326327（coordinator.diff）
  - ses_ylh5ixhr2o43qcbsok66p744 [kernel] null→busy @1797774793296（session.status）
  - ses_ylh5ixhr2o43qcbsok66p744 [kernel] busy→idle @1797774833058（session.status）
  - ses_pru2taxzck6an7oxew6sglsy [kernel] busy→idle @1797774856285（session.status）
  - ses_pru2taxzck6an7oxew6sglsy [coordinator] running→succeeded @1797774866426（coordinator.diff）
  - ses_mots46i53tgq4qnxz33ilo6u [kernel] busy→idle @1797774938553（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - hsg_signal.pushed: n=11 min=1197 p50=1197 p99=1199 max=1199 B
  - session.created: n=12 min=655 p50=979 p99=1048 max=1048 B
  - message.user: n=15 min=458 p50=3195 p99=5018 max=5018 B
  - session.status: n=512 min=137 p50=137 p99=879 max=889 B
  - session.idle: n=26 min=1274 p50=1306 p99=3667 max=3667 B
  - session.next.reasoning.started: n=268 min=261 p50=261 p99=261 max=261 B
  - session.next.reasoning.delta: n=512 min=268 p50=369 p99=833 max=880 B
  - session.next.reasoning.ended: n=268 min=294 p50=1462 p99=28904 max=63576 B
事件总数 11752
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=2 p50=61ms p95=61ms max=61ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 2731，首行 seq 2477，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 199 / 抑制 0 / 聚合 9124（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 505ms
核 KRL: FAILED，就绪耗时 505ms
桥 BRG: IDLE，就绪耗时 4031ms
渲 RND: ACTIVE，就绪耗时 505ms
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
