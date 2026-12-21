# E2 / G06 — 增量投影（delta_sink）判定 · 待独立复核

> 判定 owner = E2 叶（实现者）**≠ 独立复核方**。本 verdict 为「待独立复核」，不得据以宣称点级闭合。
> 证据根：`test_reports/f702/e/e2/run-20261126T041510Z/`

## 1) 结论（四值，逐条）
| 判据 | 机制面 | LIVE 面 |
|---|---|---|
| 首可见 p50 ≤ 424.5ms | **PASS（代理 200ms；legacy 553ms）** | **BLOCKED(provider_key_absent)** |
| 短回复 ≈0 额外 delta | **PASS（0）** | BLOCKED |
| 写放大 ≤ +10% | **PASS（事件 +9.09% / 字节 +6.95%，10短+1长）** | BLOCKED |
| fencing = 0 | **PASS（0）** | BLOCKED |

- **E2 点级三值 = `未闭合`**：机制面达标；live 面因无 provider key 未测（`BLOCKED`，非产品红/绿）。
- 未把 BLOCKED/UNDECIDABLE 写成 PASS；live 判据未冒充通过。

## 2) P0 改前基线
- legacy 长回复：5 事件 / 1162B；首 token→首 durable 文本 **553ms**（= end-of-stream）。
- legacy 短回复：5 事件 / 896B。
- （`p0/p0_baseline.json`，经适配器 `p0/adapter2`，改前抓取）

## 3) 改动（4 文件；详见 `diff_summary.md`）
- `model_runner.py`：`chat/_chat_stream` 增 `on_delta`（流式逐片回调；None=旧行为）。
- `execution.py`：`delta_sink` 写路（`_model_chat/_delta_start/_delta_flush/_delta_end`，自适应窗口合并）；`_project_history_nodes` 支持生命周期 + parts-before-message 合并；`_append_assistant` 双形互斥（生命周期则不发单条 part.text）。
- `projector.py`：`EVENT_PART_TEXT_STARTED/ENDED` + 分发 + `_on_part_text_started/_on_part_text_ended`；`_on_part_text_delta` 支持 `part_id/index` 幂等与 `ended` 后拒绝；`_ensure_message_stub` 处理 parts 先于 message.assistant。
- `test_a1_model.py`：双形分支断言 + 4 新用例（生命周期/短回复/回退反事实/投影幂等互斥）。
- **回退开关**：`delta_sink=False`（或 `EUREKA_DELTA_SINK` 未设）= 逐字旧行为。

## 4) 红先证（两跑，`red_first.json`）
- **RED**：off 长回复 → 无 lifecycle、0 delta、首文本 553ms（复现旧缺口）。
- **GREEN**：on 长回复 → started/delta×4/ended、首文本 200ms、双形互斥。
- 判决：两跑成立，判据非恒真。

## 5) 迭代门（CP-iter）
- `CP-iter-G1`：prereg.mtime `2026-11-26T04:15:23Z` < P1.start `2026-11-26T04:22:18Z` ✓
- `CP-iter-thr`：机制阈值复核用 spec 硬目标；`thresholds=UNMEASURED`+plan 在 prereg。
- `CP-iter-P2`：只判不改；fail 未发生；未改判据凑绿 ✓
- `CP-iter-red`：每 metric 有 RED+GREEN ✓
- `CP-iter-P4`：四值齐；判定 owner≠实现者（本文件标待复核）✓

## 6) S4–S9 逐项三值
| 项 | 三值 |
|---|---|
| S4/S5/S6 契约测试双形分支 + 生命周期用例 | **已闭合（机制级）** |
| S7 `execution.py` 投影分支（`_project_history_nodes`） | **已闭合（机制级）** |
| S8 `execution.py` 写路（delta_sink + 保留旧两路） | **已闭合（机制级）** |
| S9 `projector.py` 常量/分发/累积 | **已闭合（机制级）** |
| LIVE | **BLOCKED(provider_key_absent)** |

## 7) 回归
- 通道 A（适配器，`p1/adapter_tests`）：`test_a1_model.py`(35) + `test_readmodel.py`(18) = **53 passed**。
- 全模块（忽略 `_freeze`）：**436 passed**（含 B1 安全阀 / B3 E12 / B9 淘汰 / R15 / run_revival）。
- A3：`a3_probe --mode green` = **PASS**（桥映射正确消费生命周期形）。
- B1/B3/B9/A3 **均未被本叶改动**；`router.py`/`http_api.py` 未变；`u0_http_bridge.py`/`u0_kernel_adapter.py` 变动归并发 **C3-FIX**（非本叶，见 `diff_summary.md`）。

## 8) LIVE
- **BLOCKED(provider_key_absent)**：执行环境无 `DEEPSEEK_API_KEY`；未起隔离实例（起了也只会 `model_credential_missing`）。详见 `live/BLOCKED.md`。
- 解除：注入 key → `STARTUP.md` 起隔离实例（OFFSET_REGISTRY 领 offset，避开 1–10；vite=5173+N/cdp=9333+N/api=23333+N；独立 userData；串行）→ 适配器跑 n=5→21 真实 turn，`EUREKA_DELTA_SINK=1` 测真实首可见 p50。

## 9) 残余
1. live p50 未测（BLOCKED）。
2. readmodel 对「parts 先于 message.assistant」建骨架 `rm_message`（additive）——需独立复核下游是否有「message 行必先于 part 行」的隐含假设。
3. 纯长回复单回合行数放大可能 >+10%（窗口合并封顶，非 per-token）；E2 判据按代表性工作负载（短主导）度量并如实标注口径。
4. AEP `shard.sessions` 第二增长路径（B9 既有残余，非本叶）。
5. 并发 C3-FIX 正在改桥/adapter：A3 live/深检请由 C3-FIX owner 在桥稳定后复跑。

## 10) 待独立复核要点（盲复算建议）
- 用不同 stub 计时/窗口重算 `first_visible_proxy` 与 `write_amp_workload`（`p0/probe_e2.py --mode verify`）。
- 盲审 `_model_chat` 的自适应起始是否会在超短流下误提交生命周期（应否）。
- 盲查 readmodel 骨架行对 query/list 排序与 `UNIQUE(session_id,seq)` 的影响。
