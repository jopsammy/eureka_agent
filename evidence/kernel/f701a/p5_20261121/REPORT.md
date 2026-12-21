# P5 历史 child-stop n≥21 · 执行报告（dev-77，2026-11-21）

> 角色：P5 KPI 执行 lead。纪律：G0（lelouch）→ popper-sword / popper-sword-coding →
> mdlt-machinery；F40 唯一入口；`--mdlt-gate hard`；四值；run-scoped。
> 证据根：`test_reports/f701a/p5_20261121/`（`samples.jsonl` = 唯一追加流）。
> 未改产品代码；未重启 kernel/bridge/vite/Cherry。

## 0. 前置（只读核对）

| 项 | 值 |
|---|---|
| kernel | `/api/health` 200；pid/uptime 在窗口内多次变化（35536 → 8884 → 19948，guardian churn） |
| bridge | 35800，`kernelChannel=up`，`kernelBaseUrl=http://127.0.0.1:23349` |
| vite / CDP / API | 5250 / 9410 / 23410（34184 / 17304） |
| avail | 8572MB（≥6144）；单进程 RSS 远低于 1GB |
| recipe | `r17add_dtotal_child_stop_n21` v1.0.0（manifest 结构闸门 ok） |
| 仪器自检 | `--static-selftest` PASS（RED all AssertionError / GREEN all ok / pair ok） |

## 1. harness 修正（本支线；非产品）

1. **samples 追加 bug**：原循环用 `writes` 集合，导致每个 batch 只把**第一个**样本写入
   `samples.jsonl`。已改为每个样本同时追加到共享流与 case 副本。
2. **多批模式** `--batch-samples N (1..20)`：KPI 门（valid_n≥21）只在整条流/finalize 生效；
   单独的 partial batch 永不宣称 KPI。
3. **add-session 门 + 恢复**：`[data-cluster-node]`/「添加会话」在选中会话 running 时禁用；
   batch 间上一棵树 root 仍跑 ping → 新会话建不了。新增：先选非运行会话；仍禁用则
   `Page.reload` 重同步渲染层（非栈重启），逐次心跳。
4. **跨批树复用安全性**：guardian churn 后旧树 runtime 会话消失，terminate/modal 静默失败。
   复用前检查 root kernel 是否在当前 runtime，否则重建。
5. **建树健壮性**：`--tree-children`（默认 6）、`--tree-gate-s`（默认 20s）、`--tree-retries`
   （默认 1）；注入回读 + 核侧 `user_msgs` 校验后才 gate。
6. **心跳**：reload/选择会话等待循环均写 progress，避免 stall 误判。

> 采样最终采用 `--tree-children 3`（6 子会让内核只写 1 个 `tool.call`，见 §4）。

## 2. 逐批结果（严格串行，各自 F40 run）

| 批 | 目标 n | 实际样本 | valid | 说明 |
|---|---|---|---|---|
| b1 | 10 | 10 | **9** | 6 子树；1 例 `target_terminal_count_ne_1(0)` |
| b2 | 10 | 4 | 0 | 跨批复用旧树 + 6 子调度异常（已修复用检查） |
| b3 | 10 | 5 | **4** | 含 287.6 / 283.9 |
| b4 | 10 | 4 | **2** | 951.2 / 324.5 |
| b5 | 10 | 4 | **3** | 457.6 / 346.6 / 295.7 |
| b6 | 6 | 2 | 0 | 6 子 `tool.call` 只落 1 个（见 §4） |
| b7 | 6 | 4 | **2** | 429.3 / 385.9 |
| b8 | 3 | 3 | **2** | 1139.7 / 399.3 |
| **合计** | — | **36** | **22** | `valid_n=22 ≥ 21`，KPI 可判 |

## 3. 终局（`--finalize`，F40 hard）

```
verdict = FAIL
reason  = threshold_exceeded(p50=385.9, p95=951.2, threshold=300ms)
valid_n = 22   invalid_n = 14   samples_total = 36   duplicates_dropped = 0
D_total(ms): n=22 min=283.9 p50=385.9 p95=951.2 max=1139.7  (<300 计数 = 3)
percentile = nearest-rank(inclusive)
root-stop excluded = 0（本批无 root 样本；结构上不入分母）
identity: 22/22 ok（|D_total-(A_main+B_render)| ≤ 2ms）
t_main 来源: eureka:cluster-terminal.endedAt（22/22）
```

**P5 KPI 判定：FAIL。** `D_total<300ms` 未达成（p50/p95 均超阈），不是 `UNDECIDABLE`：
22 个样本四步真实指针 + trusted + 目标核 terminal==1 + identity 全成立。

## 4. 产品异常候选（另案，闸门包）

**6 并行 task_calls 调度未完整落账**：assistant 消息 `tool_calls_n=6`（全为 `task`），
但核只写 **1 个** `tool.call`，无 `tool.result`、无子会话、无 `session.terminal`。
实例（同窗口 4 次）：`ses_32uxggc5…`、`ses_kfgxziv4…`、`ses_p4tourc…`、`ses_fbabuvh…`。
3 并行（F 场景）正常（3 call + 3 result + terminal）。影响：树构建失败 → 样本作废
（b2/b6 全无 valid 的直接原因）。建议另立修复支线，不在本 KPI 支线处理。

## 5. 是否满足「可再次重跑 R17」的 P5 条件

**不满足。** P5 条件要求 `valid_n≥21` 且 `p50<300 且 p95<300`；本次 `p50=385.9 / p95=951.2`
⇒ FAIL。R17 重跑门不放行；该结论可复现（同一 harness/recipe 重跑即可得到同量级分布）。

## 6. 复算

```powershell
# 单批（示例）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/r17_add_r17/_harness/r17add_case_child_stop.py `
  --script-arg --out-dir --script-arg test_reports/f701a/p5_20261121/runs/<b>/p5-<b> `
  --script-arg --batch-samples --script-arg 10 --script-arg --batch-id --script-arg <b> `
  --script-arg --samples-file --script-arg test_reports/f701a/p5_20261121/samples.jsonl `
  --script-arg --tree-children --script-arg 3 --script-arg --tree-gate-s --script-arg 18 `
  --script-arg --sample-budget-s --script-arg 16 `
  --case-id p5-<b> --evidence-dir test_reports/f701a/p5_20261121/runs/<b> `
  --case-timeout-s 110 --whole-timeout-s 120 --mdlt-gate hard `
  --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_dtotal_child_stop_n21.md

# 终局
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/r17_add_r17/_harness/r17add_case_child_stop.py `
  --script-arg --out-dir --script-arg test_reports/f701a/p5_20261121/finalize/p5-final `
  --script-arg --finalize --script-arg --samples-file --script-arg test_reports/f701a/p5_20261121/samples.jsonl `
  --case-id p5-final --evidence-dir test_reports/f701a/p5_20261121/finalize `
  --case-timeout-s 110 --whole-timeout-s 120 --mdlt-gate hard `
  --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_dtotal_child_stop_n21.md
```

## 7. 中途作废的流（仪器缺陷，不计入 KPI）

| 文件 | 原因 |
|---|---|
| `samples_b1_buggy_20261121T132743.jsonl` | 追加 bug（仅写首样本） |
| `samples_b1_adddisabled_20261121T133129.jsonl` | add-session 禁用（未修前） |
| `samples_b1_kstate_20261121T133220.jsonl` | 以核 state 选会话失效（churn 后 /state 404） |
| `samples_b1_addsticky_20261121T133433.jsonl` | add 禁用 + stall（reload 无心跳） |
| `runs/b1-20261121T133511` | stall 中止，无样本 |
