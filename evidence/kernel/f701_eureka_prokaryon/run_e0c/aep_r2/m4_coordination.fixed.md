# F701 E0-M4 coordination anchor (fixed arm · aep_r2)

- scope: 仅本隔离实例（`EUREKA_SPECTRUM_OFFSET` 对应端口谱，offset=50）内的一个 AEP/M4 注入 shard。
- 共享面避让（红线）：**不触碰**共享核 `4096`、桥 `8770`、Cherry `23333`；不使用这些端口，不向其发送任何请求。
- 终止纪律：仅按本实例 run_case / arm_env **记录的 PID** 精确终止（记录 PID 树 / `taskkill /PID <pid> /T /F`）；**禁止**按进程名 / 端口 / 路径模糊杀。
- 清理归属：只清理本实例自身拉起的 shard / gateway / fake 进程；他路 dev / 共享核 / 桥 / Cherry 一律不动。
- 证据落点：`test_reports/f701_eureka_prokaryon/run_e0c/aep_r2/_evidence/m4_fixed/**`。
