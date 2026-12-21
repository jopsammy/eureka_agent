# R13.5 叶 P6 · 运行日志（wall / 证据路径 / 清理）

> 预注册 = `CAMPAIGN.md`（先写后跑）。只跑 single tier。

## 1. 命令

```powershell
python test_reports/f34/r13_5/harness/run_r13_5.py --arm b_old
python test_reports/f34/r13_5/harness/run_r13_5.py --arm b_new
python test_reports/f34/r13_5/harness/run_r13_5.py --arm b_new_nplus --nplus on
python test_reports/f34/r13_5/analyze_arms.py
```

## 2. 墙与结果

| 阶段 | wall | 结果 |
|---|---:|---|
| B-old 起栈 + 7 F40 cases × 3 samples + 清理 | 566.9 s | 7/7 F40 PASS；21/21 样本 OK；cleanup PASS |
| B-new 起栈 + 1 probe smoke + 7 F40 AMK cases × 3 | 198.9 s | probe smoke F40 TIMEOUT(120.7s，2 样本 UNDECIDABLE)；AMK 7/7 PASS；21/21；cleanup PASS |
| B-new-nplus 条件检查（不起栈） | <1 s | SKIPPED(condition)：B-old A_main p50=131.9；B-new F34 A_main p50=null |
| 分析 | <1 s | `analysis/arms.json` + `analysis/causal_ledger.md` + redfirst 追加 |

单 case 上限 120s / whole 120s / step 30s / stall 30s；全部经
`test_reports/_harness/test_entry_adapter.py`。总 campaign ≈ 13 min（≤60 min）。

## 3. 栈与隔离

- B-old：dev-51（offset 51：5224/9384/23384）→ 共享旧桥 8770 → 旧核 4096。不设 prokaryon env。
- B-new：B-old 栈完全停止后**独立起栈**：prokaryon 23336（provider contract + key 只读注入）
  → bridge 8771（backend=prokaryon，strict，readback gate PASS）
  → dev-51（`EUREKA_BRIDGE_PORT=8771` + backend/base）。
- 未在同一实例切换 arm；未跑 7 tier；未改产品/public/cherry/U0/N++ 默认。
- key 只进子进程 env；argv/证据中无 key（未打印、未落盘）。

## 4. 关键证据路径

- 预注册：`test_reports/f34/r13_5/harness/CAMPAIGN.md`
- 每 arm 状态：`test_reports/f34/r13_5/harness/run_b_old.json` / `run_b_new.json` /
  `run_b_new_nplus.json`、`campaign_state.json`
- 逐样本 raw：`test_reports/f34/r13_5/raw/b_old/*.jsonl`（21 行）、
  `raw/b_new/*.jsonl`（21 AMK + 2 probe smoke）
- 帧日志增量（审计）：`raw/<arm>/<case>.frame_delta.log`
- F40 证据：`test_reports/f34/r13_5/f40/<case>/**`（含 `kernel_sidechannel.json`、
  `amain_kernel_result.json`）
- 分析：`test_reports/f34/r13_5/analysis/arms.json`、`analysis/causal_ledger.md`
- 红先证/器械自检：`test_reports/f34/r13_5/redfirst.json` → `p6_campaign`

## 5. 清理

- 只按本 arm 记录的 PID 树清理（launcher tree + 端口 owner + 自起 bridge/prokaryon）；
  未按进程名、未触碰共享面。
- 结束态：5224/9384/23384/8771/23336 全部 FREE；4096(pid 29028)/8770(pid 17960)/
  23333(pid 32184) owner 不变；记录的 prokaryon/bridge/dev_launcher 均 `alive=false`；
  cleanup verdict = PASS。
- 未写 `test_reports/instances/OFFSET_REGISTRY.md`（本叶写边界限定 `r13_5/**`）；
  offset 领用/释放记录在 `harness/offset_claim_b_old.json` / `offset_claim_b_new.json`。

## 6. 已知器械事实（写进结论）

1. `probe_round13.py` 的核侧观测面硬编码旧核：`f02deep_common_r11.KERNEL = 4096`，
   `read_t_record_anywhere` 读 `opencode-dev.db`；prokaryon 会话/记录不在其中。
2. 因此 B-new 的 F34 `A_main`/`B_render`/4 段 = `BLOCKED(no_faithful_instrumentation)`；
   probe smoke 的 2 个样本为 `UNDECIDABLE(no_active_root_binding)`（F40 TIMEOUT）。
3. B-new 唯一可忠实测量的是 `A_main_kernel`（bridge 8771 `/healthz.kernel_timing`，真实
   session/prompt/interrupt，21 样本）；**不与 F34 A_main 混**，也不用于 B-new-nplus 条件。
4. A0-static / A1-frame-only / A2-quiescent 均无忠实开关 ⇒ `BLOCKED`；慢模式阈值 = `null`。
