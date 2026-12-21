# B2 sampling index (L-A2B2, offset 45) — 五段链骨架

| case | verdict | 点→路径 | 证据 | 自检 | 红先证 |
|---|---|---|---|---|---|
| B2S-session-core | UNDECIDABLE(D-T3) | B01-G02/B01-G01 单轮会话 → `channelB/live/run_b2_session.py --offset 45` | `b2_sample/b2_session_core/{adapter,adapter_r3,probe,probe_r3}` | probe selfcheck (注入/DOM/端口) | pair_ok 见 probe/adapter |
| B2S-todo-g2 | UNDECIDABLE(D-T3) | B01-G01 → CS-03/case1 (R3 G2 UI) → `channelB/live/run_b2_todo.py --offset 45` | `b2_sample/b2_todo_g2/{adapter,probe}` | probe selfcheck (注入/DOM/端口) | pair_ok 见 probe/adapter |
| B2S-d10-delegate | FAIL(caveated) | B03-D10 (E28 委派链) → `channelB/live/d10_recheck_offset.py --offset 45` | `b2_sample/d10_delegate/{adapter_r2,probe_r2,recon}` | probe selfcheck (注入/DOM/端口) | pair_ok 见 probe/adapter |
| B2S-e12-selfcheck | PASS(instrument only) | B05-E12 (P-N3 大文件) → `channelB/edge/b05_e12_big_file_probe.py` | `b2_sample/e12/{adapter,probe}` | probe selfcheck (注入/DOM/端口) | pair_ok 见 probe/adapter |
| B2S-e13-selfcheck | PASS(instrument only) | B05-E13 (P-N4 账本高频) → `channelB/edge/b05_e13_ledger_burst_probe.py` | `b2_sample/e13/{adapter,probe}` | probe selfcheck (注入/DOM/端口) | pair_ok 见 probe/adapter |
| B2S-e15-selfcheck | UNDECIDABLE(by design) | B05-E15 (处置规程) → `channelB/edge/b05_e15_disposition_probe.py` | `b2_sample/e15/{adapter,probe}` | probe selfcheck (注入/DOM/端口) | pair_ok 见 probe/adapter |

> 8 环机判未完整采集：agent 行为环以上被 X1（instance session 无绑定 model）阻断，故各 agent-turn 点只到「注入环」即 UNDECIDABLE；E12/E13 仅器械自检；D10 走到 8 环但 FAIL(caveated)。
