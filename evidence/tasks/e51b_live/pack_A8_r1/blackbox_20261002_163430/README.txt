eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-02T08:34:30.957Z
主进程 uptime: 00:06:04
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=1c616eea79823646fbf3d6a030d83b3e idePanel=7e6a12856e8519deae85516e49958d27

链与链线
--------
链线形态: continuous（PULSE AGE=515ms，T_path_ok=1500ms，判定时刻 2026-10-02T08:34:30.957Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-02T08:34:30.271Z（reportAge=686ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 515ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 24 次，最长 452ms，p50=72ms p99=452ms（长任务时长分位口径）
hydration 时刻: 2026-10-02T08:29:09.517Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=1 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-02T08:34:30.783Z
链位 2 核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-02T08:34:30.783Z
链位 3 桥 BRG: IDLE，末次应答 2ms，asOf 2026-10-02T08:34:30.783Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-02T08:34:30.783Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-02T08:34:30.783Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-02T08:34:30.783Z
核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-02T08:34:30.783Z
桥 BRG: IDLE，末次应答 2ms，asOf 2026-10-02T08:34:30.783Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-02T08:34:30.783Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-02T08:34:30.783Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-02T08:29:06.279Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-02T08:29:05.794Z
U1: IDLE，末次活动 2026-10-02T08:07:43.127Z
U2: IDLE，末次活动 2026-10-02T08:20:49.615Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-02T08:34:30.271Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: permission_裁决 allow
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 12 条，采样口径=recent_main_fallback
  - 核=ses_f0f95e53dffe2LUF6XisNItKVt 行=session_1790739880777_s3h7s0hdf Web search OpenAI release/delegation/running
  - 核=ses_f0f26c108ffedKSGF8X6zF3J0I 行=session_1790747164473_eoiluyio9 Count py files in modules/delegation/running
  - 核=ses_f0f26bfbdffe0UxSkcH8ZIaXsc 行=session_1790747164791_f5dacjw3q Count py files in test_reports/delegation/running
  - 核=ses_f0979a161ffeZw3dPOe6mLW72i 行=session_1790929772204_qxf36ycp3 嵌套委派测试2 (@eureka subagent)/delegation/running
  - 核=ses_f097cdecaffeqS8lPxjXP2NtWw 行=session_1790929772218_wzbtnwaj9 嵌套委派测试 (@eureka subagent)/delegation/running
  - 核=ses_f09803f06ffeJM87ZMT3EqLjpt 行=session_1790929772228_c79xgn3tb 嵌套委派测试 (@eureka subagent)/delegation/running
  - 核=ses_f0982da7bffeIMoh2FOXW5y2XK 行=session_1790929772240_x0njl6aa8 Count py files in test_reports (@explore subagent)/delegation/running
  - 核=ses_f0abc3b98ffel7TgsdOyWUNRMv 行=session_1790929772263_k3wdv3bu9 Count py files in modules (@explore subagent)/delegation/running

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 1 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_f0f968ad3ffe8fQQt199wieJjn#1 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1790929774044 送模型=1790929774073 差=29ms step=1 首工具=null end=1790929776295(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/663（截断 599），根 31 个，深度不可判（孤儿/环）0 个
  -  session_1790739802504_oy505msi7 核=ses_f0f968ad3ffe8fQQt199wieJjn origin=user status=idle name=未命名
  - # session_1790929772275_wap2921hh 核=ses_f0abef095ffeerAdWM1E64bAAE origin=delegation status=running name=Count py files in modules (@explore subagent)
  - # session_1790929772263_k3wdv3bu9 核=ses_f0abc3b98ffel7TgsdOyWUNRMv origin=delegation status=running name=Count py files in modules (@explore subagent)
  -  session_1790929772251_4tbd79enw 核=ses_f09895892ffed04bsQpUD49dqI origin=user status=idle name=状态锚点写入 f14sb4b_health
  - # session_1790929772240_x0njl6aa8 核=ses_f0982da7bffeIMoh2FOXW5y2XK origin=delegation status=running name=Count py files in test_reports (@explore subagent)
  - # session_1790929772228_c79xgn3tb 核=ses_f09803f06ffeJM87ZMT3EqLjpt origin=delegation status=running name=嵌套委派测试 (@eureka subagent)
  - # session_1790929772218_wzbtnwaj9 核=ses_f097cdecaffeqS8lPxjXP2NtWw origin=delegation status=running name=嵌套委派测试 (@eureka subagent)
  - # session_1790929772204_qxf36ycp3 核=ses_f0979a161ffeZw3dPOe6mLW72i origin=delegation status=running name=嵌套委派测试2 (@eureka subagent)
  - # session_1790792838815_ovks4cvqp 核=ses_f0c6edad7ffePEvSzpOl1ARUGU origin=governance status=idle name=Homura
  -  session_1790792836708_ivah5s2qp 核=ses_f0c6eeaabffeFJG5XWYR2gJ4QY origin=user status=idle name=New session - 2026-09-30T18:26:06.804Z
  - # session_1790792834255_nyso8zezq 核=ses_f0c6efdbaffeHOtUTyBwK0bcbz origin=governance status=idle name=Homura
  -  session_1790792832251_j7nlhkuje 核=ses_f0c6f0c27fferjy42VQP4UtLeC origin=user status=idle name=New session - 2026-09-30T18:25:58.232Z
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 5 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] null→busy @1790929774073（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1790929776309（session.status）
  - ses_f0f95e53dffe2LUF6XisNItKVt [coordinator] idle→running @1790929799350（coordinator.diff）
  - ses_f0f26c108ffedKSGF8X6zF3J0I [coordinator] idle→running @1790929799350（coordinator.diff）
  - ses_f0f26bfbdffe0UxSkcH8ZIaXsc [coordinator] idle→running @1790929799350（coordinator.diff）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - message.updated: n=6 min=365 p50=571 p99=640 max=640 B
  - session.next.text.started: n=2 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=3 min=684 p50=684 p99=684 max=684 B
  - session.status: n=5 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=2 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
  - catalog.updated: n=2 min=79 p50=79 p99=79 max=79 B
事件总数 150
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 50 条，seq 游标 100，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 56 / 聚合 80（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 504ms
核 KRL: FAILED，就绪耗时 504ms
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
