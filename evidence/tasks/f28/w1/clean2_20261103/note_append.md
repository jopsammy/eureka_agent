
## 二十二、clean2 接力（2026-11-04）

- **做到哪了**：C3 生产桥 9 handler 经 `_build_capability_request` 消费 `CAPABILITY_ROUTES`（12 矩阵 / 9 handler / 11 有核路径 / 10 唯一 method+path）；真机 200/403；C6 dev-26 真实 UI fork 头取证（同 key 同 child + 旧桥两 child 红先证）；C8 渲染面 MDLT + 回退演练修正（drill verdict=true，但 **C8 回退判据未达成**）；C7 public 与 11-03 快照一致。
- **为什么**：C3 残余是「生产不消费路由表」，本轮把路径构造收敛到唯一函数；C6 残余是「UI 头未取证」，本轮用 CDP Fetch 捕获并改写至新码桥；C8 上一轮 drill 存在 `routes_removed` 假绿，本轮改为非自指判定并登记。
- **未闭合项**：C1（WP0 收口） / C2（模块3 令牌与运行时幂等） / C4（C4-e 归 f29） / C5（项集合/reload/f29） / C6（账本失效边、跨层其余能力） / C7（无 pre-f28 基线；git 无 commit） / C8（回退判据未达成；他车道 i18n 红）。**C3 = 未闭合（机器面达成，待 T3）**；C6 = 未闭合（fork 子项达成，限新码桥测试面）；C8 = 未闭合（通道 B 渲染面达成）。
- **接续入口**：`test_reports/f28/w1/clean2_20261103/README.md` / `gate_package.md`；GN-004 首轮 clean2 = **阻断**（H-1 回退假达成、H-2 C3 越级/全量口径、H-3 测试不钉 handler、H-4 I4 跨模块 import），已按 H-1/H-2/H-3 修正、H-4 登记待裁；下一步 = 人类 Q1–Q6 + GN-004 复审。
- **偏差**：`test_f28_capability_ledger.py` 未做改前快照（测试断言，生产无变更）；UI 能力请求经 CDP Fetch 改写至 28770（测试装置，不落盘）；`probe_c3_routes` 的 `mode_restore` 首次 500，随后 `probe_c3_parts` 以默认 preset 恢复 200。
- **副作用**：MDLT 向 f34 测试会话 `ses_e5dbcc9a…` 追加 1 轮 user/assistant 并 revert→unrevert 恢复；未删其历史；建议通知 f34 归属方。
- **证据**：`c3_routes_live.json` / `c3_parts_live.json` / `route_coverage.json` / `mdlt_dev26.json` / `red_first_verified.json` / `rollback_drill.json` / `c7_fingerprint.json` / `pytest_green.txt` / `pytest_red_first.txt` / `pytest_u0_http_bridge*.txt`。
