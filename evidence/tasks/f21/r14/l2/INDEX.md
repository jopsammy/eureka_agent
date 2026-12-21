# R14-L2 案5 证据索引（test_reports/f21/r14/l2/）

## 主报告
- `REPORT.md` — 调查结论（≤800 中文字）

## 复现（场景 α HIT / β 负对照）
- `repro_dself.py` — v7 复现脚本（受控等值注入：探针拒绝→合成恢复→busy）
- `repro_live.json` / `repro_live_stdout.txt` — v7 全程：13:13:59 落 D_self 错误块，同刻核 busy
- `repro_v7_detail.txt` — statusCalls 逐调用明细（reject→recover→busy 三段）
- `aftermath_check.txt` — 事后态：消息终态 success + 错误块残留 + 核 13:14:30 正常完成

## 人类实例取证
- `probe_store_errors.json` / `_stdout.txt` — 人类会话错误块（D_self 文案 / created 12:17:04.154 / 消息 success 残留）
- `kernel_db_timeline.json` / `kernel_db_timeline.txt` — 核 DB 时间线（回合 12:14:52→12:21:45；步 12:15:56→12:17:58 等子代理）
- `kernel_parts_window.txt` — 主会话/子会话部件窗口（静默窗 = 等待委派子代理）
- `timeline_session.json` / `timeline_session_stdout.txt` — 主进程日志时间线（12:19:52 看门狗 / 12:19:54 M7 合成 finish）
- `scan_cherry_logs.json` / `scan_cherry_logs_stdout.txt` — 主进程日志全量扫描
- `bridge_session_status.txt` / `bridge_kernel_session_window.txt` / `bridge_window_full.txt` / `bridge_kernel_session_window.txt` — 桥接侧窗口（12:16:20-33 风暴；12:16:41-50 静默）
- `scan_kernel_status.py/.txt` — 内核会话与状态端点扫描

## 哨兵机制实证（探针唯一调用者 + 失败率）
- `cleanup2.txt` — 全栈证据：唯一调用者 = TurnConvergenceSentinel.tick→probeKernelBusyFromBridge；自然运行 6×TimeoutError + 2×仅头 200
- `hang_run_full.json` — 自然运行（无注入）8 次探针 + interval 触发节拍（交替跳拍=探针恒 ≥5s 超时）
- `diag_callers.json` / `diag_callers_stdout.txt` — 闲置期页面调用 = 0（排除外部常驻轮询）
- `check_flags.txt` — featureFlag 全默认（哨兵启用）

## 环境侧
- `scan_bridge_1304_out.txt` / `bridge_1247_full.txt` / `bridge_1256_full.txt` — 桥接 /api/session/status 洪峰（十几次/秒外源 + 大量 abort/500）
- `find_kernel_id.txt` — 测试会话内核 id（ses_ed6b0fb06ffe…）
- `check_injection_target.txt` — 注入目标定位（消息落测试会话）

## 辅助
- `scan_bridge_window.py` / `filter_sentinel_trace.py` / `timeline_session.py` / `kernel_db_timeline.py` / `kernel_parts_window.py` / `check_bridge_v5.py` / `scan_bridge_1247.py` / `scan_kernel_status.py` / `scan_main_events.py` — 取证脚本
