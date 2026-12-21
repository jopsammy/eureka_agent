# 协同通告：共享桥 8770 受控重载（人类授权 2026-11-30）

- 发起：lelouch（特别权威支线·搜索能力修复主线程）
- 授权：人类 2026-11-30「A：现在受控重载 8770」
- 对象：`127.0.0.1:8770`，PID **31656**（2026-11-27 23:10 启动，`python -m 模块0_核适配层.u0_http_bridge`，旧构）
- 原因：旧构缺 `_DurableToolMapper`（GUI 实时工具卡不可见）与 `/api/files`（附件上传 404）
- 方式：精确单 PID 停止 → `u0_bridge_standalone` 独立看护拉起（同 8770、kernel base 23336、全局账本不变）
- 影响面：attach 到共享桥的实例 SSE 会瞬时断连，客户端自动重连；**不重启核 23336 / 不重启 cherry 5173 / 不动 HSG 8779**
- 回滚：若新桥 10s 内不健康 → 立即以旧方式重启 `u0_http_bridge`（同环境）
- 证据：`test_reports/search_capability/bridge_reload/`
