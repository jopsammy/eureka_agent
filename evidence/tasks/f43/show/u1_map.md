# f43 · U1 播报/阶段 ↔ 事件 seq 映射（MOCK ok 场景）

> 阶段行的顺序与 seq 直接来自真实事件（引擎快照），UI 不自编阶段。

| # | phase_id | 标签 | started seq | terminal seq | 状态 | 当前播报（真实 detail 投影）|
|---|---|---|---|---|---|---|
| 1 | boot | 唤醒启动器 | 2 | 3 | ok | ✓ 唤醒启动器：进程已起 pid=40001 |
| 2 | config_seed | 播种配置 | 4 | 5 | ok | ✓ 播种配置：若无 seed 需要则跳过；配置就绪 |
| 3 | preflight | 预检模型凭据 | 6 | 7 | ok | ✓ 预检模型凭据：provider=present（不打印凭据） |
| 4 | disk_gate | 检查磁盘余量 | 8 | 9 | ok | ✓ 检查磁盘余量：free_mb=52000 warn_mb=12000 hard_mb=6000 |
| 5 | kernel | 唤醒/复用内核 | 10 | 11 | ok | ✓ 唤醒/复用内核：prokaryon 核已就绪 port=23336 pid=40002 owned=false reused=true |
| 6 | bridge | 接通事件桥 | 12 | 13 | ok | ✓ 接通事件桥：attach 共享桥 port=8770 pid=40003 mode=shared-standalone-attach |
| 7 | dev_spawn | 拉起桌面端 | 14 | 15 | ok | ✓ 拉起桌面端：dev 已拉起 pid=40004 |
| 8 | vite | 启动渲染层服务 | 16 | 17 | ok | ✓ 启动渲染层服务：vite LISTENING port=5173 owner=child |
| 9 | api | 启动 API 服务 | 18 | 19 | ok | ✓ 启动 API 服务：api LISTENING port=23333 owner=child |
| 10 | runtime_ports | 对齐运行端口 | 20 | 21 | ok | ✓ 对齐运行端口：runtime_ports_mock-0.json 已写 |
| 11 | hsg | 点亮星轨 | 22 | 23 | ok | ✓ 点亮星轨：星轨 attach/启动 ok |
| 12 | ports_ready | 三端口贯通 | 24 | 25 | ok | ✓ 三端口贯通：vite+api+bridge 三端口 LISTENING |
| 13 | renderer_interactive | 首屏可交互 | 26 | 27 | ok | ✓ 首屏可交互：module-top 已出现，首屏可交互 |

progress = 13/13 = 100%; last_seq = 28
