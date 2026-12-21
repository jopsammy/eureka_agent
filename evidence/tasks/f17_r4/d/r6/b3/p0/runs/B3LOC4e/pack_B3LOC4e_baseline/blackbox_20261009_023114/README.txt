eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T18:31:13.969Z
实例标识: B3LOC4e（mode=dev，offset=0）
主进程 uptime: 00:03:20
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b08b399b709f0f720b1906ae82abc770

链与链线
--------
链线形态: continuous（PULSE AGE=500ms，T_path_ok=1500ms，判定时刻 2026-10-08T18:31:13.969Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T18:31:13.714Z（reportAge=255ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 500ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 19 次，最长 731ms，p50=93ms p99=731ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T18:29:45.954Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T18:31:13.761Z
链位 2 核 KRL: ACTIVE，末次应答 11ms，asOf 2026-10-08T18:31:13.761Z
链位 3 桥 BRG: IDLE，末次应答 2ms，asOf 2026-10-08T18:31:13.761Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T18:31:13.761Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T18:31:13.761Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T18:31:13.761Z
核 KRL: ACTIVE，末次应答 11ms，asOf 2026-10-08T18:31:13.761Z
桥 BRG: IDLE，末次应答 2ms，asOf 2026-10-08T18:31:13.761Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T18:31:13.761Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T18:31:13.761Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 0ms，asOf 2026-10-08T18:29:40.509Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T18:29:39.765Z
U1: IDLE，末次活动 2026-10-08T18:27:44.760Z
U2: IDLE，末次活动 2026-10-08T18:28:14.939Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T18:31:13.714Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 8 条，采样口径=recent_main_fallback
  - 核=ses_ee45bcd4effeAIEUz4w4DV2FcZ 行=session_1791484182972_mimy2k4z3 执行任务U受控阻塞测试 (@eureka subagent)/delegation/idle
  - 核=ses_ee45bcddbffeW0mi5Kxfad4w7T 行=session_1791484182943_j5fifcn0l f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee45bc18dffe73NxCtEJ0T8Zp7 行=session_1791484182952_9e0dpevu4 GN-004/governance/idle
  - 核=ses_ee45bd3a0ffecul0a1O70t72F7 行=session_1791484182960_odakvg4hm f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee4553e8fffeMUc6HuCZsDrH8W 行=session_1791484182918_dmra6gewy 执行任务U受控阻塞 (@eureka subagent)/delegation/idle
  - 核=ses_ee454f2bdffelrzT3ydiT03qfc 行=session_1791484182889_sy5akasg1 GN-004/governance/idle
  - 核=ses_ee4554cecffenGnU0eQZVu3Lu8 行=session_1791484182897_1ixol6sis f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee45545f2ffesSH8xxp3os0DY4 行=session_1791484182908_jm4cifb76 f20b63-sleep-b (@eureka subagent)/delegation/idle

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/757（截断 693），根 24 个，深度不可判（孤儿/环）0 个
  -  session_1791484194481_kvmz6tzkp 核= origin=user status=idle name=未命名
  -  session_1791484182997_uim2fpng4 核=ses_ee46531ccffeQ2c9AxffPU99vO origin=user status=idle name=F20B63 嵌套子代理阻塞并发测试
  -  session_1791484182988_e4fk18jyg 核=ses_ee460f41cffezI3H58Gf8kdv0I origin=user status=idle name=F20B63 sleep 任务并发终止测试
  -  session_1791484182980_utrri121n 核=ses_ee461a0eaffeLl14ViwBmS6kBI origin=user status=idle name=分布式系统一致性模型与共识算法长文
  - ## session_1791484182972_mimy2k4z3 核=ses_ee45bcd4effeAIEUz4w4DV2FcZ origin=delegation status=idle name=执行任务U受控阻塞测试 (@eureka subagent)
  - # session_1791484182960_odakvg4hm 核=ses_ee45bd3a0ffecul0a1O70t72F7 origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791484182952_9e0dpevu4 核=ses_ee45bc18dffe73NxCtEJ0T8Zp7 origin=governance status=idle name=GN-004
  - # session_1791484182943_j5fifcn0l 核=ses_ee45bcddbffeW0mi5Kxfad4w7T origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  -  session_1791484182934_78y11vur8 核=ses_ee45c45c1ffezy3pIsGLEBoSLS origin=user status=idle name=F20B63 并发终止语义测试场景
  -  session_1791484182926_fs0nyu8bn 核=ses_ee45a11abffeZNrjm2VJnVmTN2 origin=user status=idle name=F20B63B-R2-a1 受控并发终止测试
  - ## session_1791484182918_dmra6gewy 核=ses_ee4553e8fffeMUc6HuCZsDrH8W origin=delegation status=idle name=执行任务U受控阻塞 (@eureka subagent)
  - # session_1791484182908_jm4cifb76 核=ses_ee45545f2ffesSH8xxp3os0DY4 origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 0 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
事件总数 1
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1791484182441_rv04woa2g 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791484182441_rv04woa2g 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791484182441_rv04woa2g 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 121 条，seq 游标 120，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 0 / 聚合 0（使 seq 洞可解释）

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
