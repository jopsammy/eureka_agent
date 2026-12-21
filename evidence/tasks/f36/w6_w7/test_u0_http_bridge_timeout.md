# W6 证据：`test_u0_http_bridge.py` 单次运行超时（当前不可判定）

- 命令：`python -m pytest modules/模块0_核适配层/test_u0_http_bridge.py -q --tb=short`
- cwd：`D:\eureka_agent`
- 结果：**subprocess.TimeoutExpired after 290s**（脚本 deadline；AGENTS §4.16 单次 ≤5min，超限即停）。
- 处置：**未复跑**（避免重复超时装置）；本项记为**当前不可判定**，不判产品红。
- 旁证：同一消费面的窄测试已绿——`test_u0_kernel_reanchor.py` / `test_u0_bridge_standalone.py` / `test_u0_kernel_guardian.py` = 52 passed（`pytest_u0_bridge.log`）；W8 lease 用例 15 passed（`pytest_w8_lease_ports.excluded.log`）+ hermetic 补测 8 passed（`test_w6_integration.py`）。
- 背景事实：W8 报告记录该文件曾 59 passed / ≈50s；本次运行期间共享核/桥/guard 均在跑（只读观测：lease state=ready actualPort=4096，`/api/health` 200），不排除负载/活体交互导致的挂起。
- 归因状态：**未归因**（不做第二次复跑即下结论）；建议在主线程收口时于隔离窗口复跑一次并记录墙钟。
