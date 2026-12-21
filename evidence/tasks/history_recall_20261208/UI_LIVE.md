# UI LIVE — 重启后历史会话点击渲染（2026-12-08）

- 结论：**PASS**（UI 实机点击，非子代理自述）。
- 运行栈：Cherry renderer `http://127.0.0.1:5173/#/agents`（CDP 9333）；kernel 23336（pid 26020，启于 15:48:37）；bridge 8770（pid 21524，启于 15:48:50）。两者启动时间均晚于源文件 mtime（router.py 15:46:08 / u0_kernel_adapter.py 15:43:50）⇒ 修复已部署生效。
- 点击对象：Cherry `session_1796712656114_zpdbskox0` ↔ kernel `ses_stoj5bnniesvawpdxjpmjhig`（truth DB `rm_message` 67 条：12 user + 55 assistant）。
- 取证方式：`Runtime.evaluate` 读取 `window.store.getState().messages` / `messageBlocks`（L1 store），不是 DOM 目测。

## 结果（点击后）

| 指标 | 值 |
|---|---|
| 合并后消息数 | 24（12 user + 12 assistant） |
| 历史 user 消息有 main_text 文本 | **12 / 12** |
| main_text 块 | 64 |
| thinking 块 | 55 |
| tool 块 | 65 |

- firstUsers：`介绍一下你自己`、`列出你的完整上下文给我看看。主要是系统提示词部分。我要确定agent架构现在是否符合意图`
- lastUsers：`用同样的手法，再独立写个md到documents里，作为另一份报告`、`如果你想给我看命令壳失败模式与规避手册，你应该怎么展示？…`
- 说明：历史 user 文本、thinking、tool 卡片均在场；不是「只剩最后一轮」。

## 子会话（桥只读）

- kernel `ses_k5vb244ak6ipmdpngnffkhyy`（child）via bridge `/api/session/<sid>/message`：total 26，user 1 / user_with_text 1，tool parts 41。⇒ 子会话同链路同修复。

## 复算

- 脚本：`test_reports/history_recall_20261208/ui_probe.js`（Node + ws，CDP Runtime.evaluate；硬超时 15s/步）+ `ui_probe_run.py`（Python subprocess 启动 node）。
- 运行：`python test_reports/history_recall_20261208/ui_probe_run.py`
- 环境约束：CDP connect 经 Node `ws` 完成（playwright `connect_over_cdp` 5s 超时，已放弃该路径）；只读 evaluate + 点击会话项，未发送消息、未改配置。
