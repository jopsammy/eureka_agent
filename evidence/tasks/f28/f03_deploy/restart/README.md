# restart/ · 重启记录与器械说明

本目录记录 2026-11-09 00:51 F03-DEPLOY 受控重启 8770 的过程。

- `restart_result.json` —— 机器记录。其顶层 `verdict="FAIL"` 的**唯一原因**是就绪判据写成「45s 内 `kernelChannel=="up"`」，而 `kernelChannel` 在**首次核路由前恒为 `unknown`**（`u0_kernel_adapter.KERNEL_CHANNEL_STATE` 初始值）。属**器械判据过严（D-T1）**，非产品红。
- 实际事实（同文件内已记录）：旧桥 14904 / children [15424,12636] 精确停止（排除 kernel 21340 / guardian 13600）；端口 free；新桥 launcher 7544 起来；`kernel_4096_pid_after_stop == 21340`、`kernel_pid_alive_after == true`、`guard_pid_alive_after == true`。
- 权威复核：`../f40_verify/` + `../verify/verify_result.json` —— **全核心 PASS**（一次路由读后 `kernelChannel=up`）。
- `bridge_stdout.log` / `bridge_stderr.log` —— 新桥标准输出/错误；stderr 显示正常接线（U1/U3/U6/B7、投影冷重建 9752 事件、实例归属件 dev-default/8770）。

结论：**重启成功；`restart_result.json.verdict` 是就绪门槛口径缺陷，不作为产品判定。**
