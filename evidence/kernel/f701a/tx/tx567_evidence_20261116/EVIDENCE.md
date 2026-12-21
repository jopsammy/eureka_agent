# TX-567-EVIDENCE · 复核 SOFT 收口证据（2026-11-16）

> 叶：TX-567-EVIDENCE（W11 第 2 项）。写面：仅测试/证据；**未触碰**产品码 / `public/**` / bridge / dev / live / 共享面。
> 上游复核：TX-567 `ses_e1ba4dba7ffeDi1pfg7UdPnhOp`（PASS_WITH_RESIDUALS；HARD 0）。
> 权威报告：`../tx567_20261116/REPORT.md`（已同步修订）。

## 1. F40 唯一入口 run

```
run_id  = 20261116T130439Z_18680
counts  = PASS=5 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0
exit    = 0 ; total_wall = 67.087s
walls   = case 120s / whole 300s / step 30s / stall 30s
approval= --approved-overrun --approval-ref TX567-EVIDENCE-20261116-whole300
evid    = run_final_v2/**   (首跑 run_final 保留供复算)
```

| case | 结果 | RED/GREEN | code_wall | 备注 |
|---|---|---:|---|---|
| TX5-EVIDENCE | PASS | 8/8 · 9/9 | armed=true / 110s | boundaries |
| TX6-EVIDENCE | PASS | 8/8 · 6/6 | armed=true / 110s | split_threads_observed=16 |
| TX7-MODULEI | PASS | 7/7 · 5/5 | armed=true / 110s | fc_tx_7_2=UNDECIDABLE |
| U0-TX7-ADAPTER | PASS | 7/7 · 5/5 | armed=true / 110s | fc_tx_7_2=UNDECIDABLE |
| TX567-MODULEI-REGRESSION | PASS | — | — | `pytest -q` 348 passed in 53.17s |

## 2. 逐项收口

| 复核项 | 处置 | 证据 |
|---|---|---|
| TX-6 `split_threads_observed` 8 vs 16 | **修**：计 16（old 8 failed / new 8 ok / thread_errors=0）；RED(==8)→GREEN(==16) | `run_final/TX6-EVIDENCE/assertions.json` |
| FC-TX-7.2 IS 仅 confirmed+verified 显示终止 | **UNDECIDABLE**（IS 不在写面；无 live/通道 B；契约测试不冒充） | `FC-TX-7.2_UNDECIDABLE.json` + 两份 assertions `fc_tx_7_2` |
| TX-5 gap 仅首窗 | **登记 + 测试**（中途空洞 `[0,1,3]`→200 未标） | `BOUNDARIES_TX5.json` |
| TX-5 LEI 锚点扫描 5000 | **登记**（超窗误报 400；StubService 未覆盖） | `BOUNDARIES_TX5.json` |
| TX-5 StubService 仅 http_api 层 | **登记** | `BOUNDARIES_TX5.json` |
| 无代码级 watchdog | **修**：四脚本 ≤110s `threading.Timer`+`os._exit` | 各 assertions `code_wall`；`SOFT_RESIDUALS.json` |
| TX-6 旧 token commit 间接 | **登记**（append 拒绝已覆盖） | `SOFT_RESIDUALS.json` |
| `_assert_replay_window` 副作用 | **登记未证明** | `BOUNDARIES_TX5.json` / `SOFT_RESIDUALS.json` |

## 3. 残余

- FC-TX-7.2 需 IS owner / live 通道 B 才能闭合；本叶不宣称闭合。
- 通道 B（live）未跑（叶边界禁止）。
- rules-6 变更档与 TX 子支线台账本叶无写权，由 M2/PL 落盘。
