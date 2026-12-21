# ⚠️ 器械假阴性 / 历史（SB-B）— 本目录结论不可采信

GN-004 v2 指出本目录（`20261210_offset350_real`）证据链自相矛盾（SB-B）：

- `result.json` 保留 `verdict=FAIL`、`final_done=false`；
- 派生的 `e2e_result.json` 声称 `final_assistant_text:"DONE | DONE"`、`done_in_assistant=true`、`verdict=PASS`；
- 但 `outputs/messages_attempt1..3.json` 全部是 `EUREKA_BAD_REQUEST: limit 必须在 1..200` 错误体；
- `outputs/sse_attempt1.txt` 无 DONE 文本事件（捕获在工具结果后即停，未等 turn 终态）。

结论：DONE 子判据的 **raw 证据缺失**，`e2e_result.json` 的 PASS 属器械派生，**不得作为通过凭据**。

- 根因（器械，非产品）：①消息拉取用了非法 `limit=300`（契约 1..200）导致原始响应为错误体；②prompt 文本本身含 “DONE”，早期检测把 user 文本误当结果；③SSE 捕获在工具结果出现即停，未等待 terminal（session.status idle / 最终 assistant）。
- 处置：本目录**保留为历史**；重跑证据见同级 `../20261210_offset350_real_r2/`（正确 limit=200、只认 role=assistant、等待终态、落盘原始响应、单一 verdict）。

本目录内容不构成任何 PASS 声明。
