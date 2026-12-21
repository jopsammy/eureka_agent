# F17 R4 Batch C —— 检查点 STATUS · 更新 @05:20

> 本文件 = `C_STATUS.md` 的续页（05:20 后以本页+主文档回写为准）。

- **C1 复现绿 ×2**：XG1（D_div@respawn+3.3s）+ **XG3（kill 提前至 ~8s；D_div@respawn+2.02s）**；均 error 终态 + 收敛文案 DOM 在场 + 0 次 success 谎报 + 模块/桥自检全过。DOM 直接证据（XG3 收敛态）：refreshLike=0（收敛错误态无重试入口）——**重试子项红（产品缺口）**。
- **C2 回红成立（XA2）**：turnSentinel=off（读回 off + isTurnSentinelEnabled=false）；同注入（kill@+8.13）→ r4 悬挂 348s 超时、终态 processing、无收敛文案；主进程 watchdog reconcile「turn completed」后消息仍未收口（pre-fix 形态复现）。判读 = 红=期望。
- **XG2/XA1 = 注入未命中**（turn 于 kill@11.5s 前 3.0/4.3s 收口；POST 11.0/9.5s）——非修复失败；已由 kill 提前（+8s）修正命中率（XG3/XA2 命中）。
- **C3（YG1）= 绿**：3 饱和窗，2s≥200帧 ↔ 装饰≥4s 时窗重合率 **1.0/1.0/1.0**；降频轮 2/3/4/5，r1/r6 无误伤；fps 前后对照在案（r3 103→54、r4 107→22、r5 120→115）。
- **C4（YG1）= 部分绿**：fpd_burst 5/6 轮 ≥0.2（0.73~2.42，r6=0.85）；**极端 clump 形态 r1=0.041 未达成**（75 text deltas/450ms 分 4 簇到达；rAF 合并致每簇 1 提交 ≈ 4 帧）；lt 全轮 0（提交轻活 ✓）。**YOFF（deltaForceCommit=off）对照跑中**。
- **V-2 更正**：down 窗内 939 帧证明浏览器存活；「CDP 无响应」= 驱动端注入 sleep 窗内无观测动作（器械口径伪影）。
- I7 全程共享栈 PID 恒定（pre/mid/post 全 GREEN）；own 口每次收尾全 free。
- 产物：run_XG1/XG2/XG3/XA1/XA2/YG1.json + `_c1_*.json`/`_c5_*.json`/`_c2_*.json`/`_c34_YG1.json` + `_redfirst_r4c.json` + `c7_sample_kd.log` + bridge/dev 日志全族。
