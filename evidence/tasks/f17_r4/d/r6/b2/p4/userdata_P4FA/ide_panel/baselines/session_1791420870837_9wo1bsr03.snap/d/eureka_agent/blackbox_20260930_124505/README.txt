eureka 黑盒诊断导出包
====================
导出时刻: 2026-09-30T04:45:05.904Z
主进程 uptime: 01:46:18
schema 版本: snapshot 1.6.0 / ipc 1.2.1
dist md5: blackbox=269c6bde2c31e9aa5f9cf7edeef9bda0 idePanel=af9122b72c3307dd851ef5e666a3a36a

链与链线
--------
链线形态: continuous（PULSE AGE=515ms，T_path_ok=1500ms，判定时刻 2026-09-30T04:45:05.904Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-09-30T04:45:05.100Z（reportAge=804ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 515ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 2599 次，最长 503ms，p50=77ms p99=361ms（长任务时长分位口径）
hydration 时刻: 2026-09-30T02:59:02.176Z
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-09-30T04:45:05.611Z
链位 2 核 KRL: ACTIVE，末次应答 0ms，asOf 2026-09-30T04:45:05.611Z
链位 3 桥 BRG: IDLE，末次应答 3ms，asOf 2026-09-30T04:45:05.611Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-09-30T04:45:05.611Z
链位 5 监 WCH: ACTIVE，末次应答 0ms，asOf 2026-09-30T04:45:05.611Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-09-30T04:45:05.611Z
核 KRL: ACTIVE，末次应答 0ms，asOf 2026-09-30T04:45:05.611Z
桥 BRG: IDLE，末次应答 3ms，asOf 2026-09-30T04:45:05.611Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-09-30T04:45:05.611Z
监 WCH: ACTIVE，末次应答 0ms，asOf 2026-09-30T04:45:05.611Z
启 DEV: ACTIVE，末次应答 0ms，asOf 2026-09-30T04:45:05.454Z

模块活跃矩阵
------------
U0: ACTIVE，末次活动 2026-09-30T04:45:04.963Z
U1: IDLE，末次活动 2026-09-30T03:44:40.214Z
U2: IDLE，末次活动 2026-09-30T04:41:41.148Z
U3: IDLE，末次活动 2026-09-30T03:44:40.149Z
U6: IDLE，末次活动 2026-09-30T03:34:28.065Z
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: ACTIVE，末次活动 2026-09-30T04:45:05.781Z
M8: ACTIVE，末次活动 2026-09-30T04:45:05.067Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: eurekasubaddtest（sessions）
最近治理事件摘要: permission_裁决 allow
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 0 条（no_active_parent）

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 12 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_f0fa90aa2ffdRKKp8JiEl6LLgj#5 ses=ses_f0fa90aa2ffdRKKp8JiEl6LLgj admitted=1790738625937 送模型=1790738625939 差=2ms step=3 首工具=1790738627277 end=1790738763951(stop)
  - ses_f0f9f742dffesZuXM9nzuTcqcj#6 ses=ses_f0f9f742dffesZuXM9nzuTcqcj admitted=1790739256385 送模型=1790739256393 差=8ms step=5 首工具=1790739260266 end=1790739308807(stop)
  - ses_f0f9f742dffesZuXM9nzuTcqcj#7 ses=ses_f0f9f742dffesZuXM9nzuTcqcj admitted=1790739334504 送模型=1790739334647 差=143ms step=2 首工具=1790739358104 end=1790739389143(stop)
  - ses_f0f9ddc0effdx1X96YCrgSrZh5#8 ses=ses_f0f9ddc0effdx1X96YCrgSrZh5 admitted=1790739358942 送模型=1790739359106 差=164ms step=1 首工具=null end=1790739371048(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#9 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1790739840852 送模型=1790739840990 差=138ms step=2 首工具=1790739880003 end=1790739972118(stop)
  - ses_f0f95e53dffe2LUF6XisNItKVt#10 ses=ses_f0f95e53dffe2LUF6XisNItKVt admitted=1790739880795 送模型=1790739880959 差=164ms step=3 首工具=1790739886124 end=1790739963583(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#11 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1790740067512 送模型=1790740067605 差=93ms step=1 首工具=null end=进行中
  - ses_f0f968ad3ffe8fQQt199wieJjn#12 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1790740094805 送模型=1790740094947 差=142ms step=3 首工具=1790740098338 end=1790740235179(stop)

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 906，首行 seq 667，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 297 / 聚合 32490（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 515ms
核 KRL: FAILED，就绪耗时 515ms
桥 BRG: IDLE，就绪耗时 515ms
渲 RND: ACTIVE，就绪耗时 515ms
监 WCH: ACTIVE，就绪耗时 254563ms

阈值配置快照（probes.schema.json @1.1.0）
------------------------------------
T_min=1200ms T_idle=10000ms T_path_ok=1500ms pulse=500ms chain=500ms panel=500ms

隐私口径（#9 裁决）
----------------
路径只保留末段文件名: 是
提示词片段进入导出包: 否

能力边界（本导出不覆盖的面，结构性——非缺陷）
--------------------------------------------
内容层（消息文本 / 提示词正文 / 工具入参）: 不覆盖——隐私口径 #9 结构性排除（设计档 §2.4）
仓外工具层 / 非版本控制依赖（如 ~/.config/opencode/tool/*.ts 工具文件与其入参/内容）: 不覆盖——属仓库外依赖 + 隐私口径 #9 内容层排除，非本导出职能（OB-33/E22 面）
测试基建（vitest / CI 运行态）: 不覆盖——非运行态，不属黑盒观测域
