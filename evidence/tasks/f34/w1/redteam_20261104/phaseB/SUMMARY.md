# 最终 run 摘要（run_165637）

## 结论

**root-auto 严格级 = PASS（受控 provider 边界）**：真实核/桥/guard 上完成
`root strict 判定 → 终止 → 桥起搏 → 根恢复`，零裸 prompt、父 user delta=0。

## 关键数字

| 项 | 值 |
|---|---|
| session | `ses_e5a39afcfffeYm4SZvovihWYry` |
| window / strict | 3000ms / 9000ms（3×window） |
| tick / blind 阈值 | 5000ms / 15000ms（3×tick） |
| busy 首次观测 | t=0.54s（attack POST 后） |
| in-flight 采样 | 27 次，**全部为空** |
| 挂起上游请求 | 2 次（均无响应） |
| `root_strict_pending` | t≈? treeSilence=5079ms（<9000，门未达） |
| `root_arbitration` | treeSilence=**10152ms** ≥9000，terminated=true，attempt=1 |
| 终止 | attempt=1，confirmed=true，`terminatedBy=f34d_hang_guard` |
| cancelReason | `{reason:"hung", source:"arbiter", silenceMs:10152, owner:{agent:"eureka"}}` |
| attack POST 返回 | 200，assistant `error.name=MessageAbortedError`（t=14.99s） |
| 起搏 | attempt=1，delivered=true，httpStatus=200，bridge=`127.0.0.1:8770`，`syntheticContinuation=true` |
| 续跑上游 | 1 次（`CONTINUATION_TEXT` → 合法 SSE） |
| 根恢复 | assistant 文本 `F34-RT-RECOVERED` |
| 用户消息 | 2 条 = 攻击 1 + 起搏续跑 1；`bare_prompt_count=0` |
| 父 user delta | 0（根无父） |
| 耗时 | 18.9s |

## 判定

| 项 | 值 |
|---|---|
| root-auto 四值 | **PASS** |
| C-f34-3 | **未闭合（root-auto 子项已清；主行动/Cherry + TerminalRecord 路径未覆盖）** |
| CP-f34-2 | **未闭合** |
| CP-f34-final | **未闭合** |

## 边界

- 唯一受控件：provider 上游 + 临时可用性注入（已精确还原）。
- 终止传输：kernel-direct（`--no-main-action`）；未产生 main-action `TerminalRecord`。
- 未起 Cherry dev 实例；未触碰人类 Cherry 23333。

## 证据

- `result.json`（全字段）
- `run_165637/guard/events.jsonl` / `heartbeat.json` / `guard.log`
- `../red_first.json`（RED/GREEN/selfcheck）
- `../../phaseA/probe_*.json`（失败归因）
