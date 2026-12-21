# 响应延迟基线报告（2026-12-01）

> 测量主控叶（general）· 只测量取证，**未修改**核/桥/UI 产品代码。
> 证据目录：`test_reports/perf_resp_20261130/`；运行目录 `run-baseline_20261201/`。
> 模型固定 `deepseek-flash`（provider `Cherry-deepseek`），密钥只读不落盘。

## 0. 环境与方法

- 核：`127.0.0.1:23336`（`session/server.py`，pid 30268，shard-1 pid 33088）；桥：`127.0.0.1:8770`（kernelBaseUrl=23336）；内存 avail≈15.9GB。
- prompt：`用一句话回答：1+1=? 只给出结果。`；n=10/组；单组 code-level deadline 90s。
- 时间基准：客户端 `t_send_epoch` + 服务端事件 `appended_at_ms`（同机 epoch ms，可比）。逐跳归因以**核 truth DB（只读）**的 `event.appended_at_ms` 为准（`D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db`，`mode=ro`）。
- 直链：`https://api.deepseek.com/v1/chat/completions`，`stream=true`，`max_tokens=64,temperature=0`。
- 结论三值：**已证实 / 推断 / 当前不可判定**，见各节标注。

## 1. delta_sink 判定：**OFF（非流式投影）** —— 已证实

判定方法（避免短答案阈值混淆）：用**较长回答**触发 delta 生命周期阈值（`start_ms=180`、`start_chars=48`、`flush_bytes=256`），观察是否出现 `part.text.started/part.text.delta`。

决定性证据（经桥发起的会话实际由核执行，事件即核投影；会话 `ses_djhb24uvtwne6of5npfdumu3`，DB 事件时序，+ms 相对 session.created）：

| seq | type | appended | 关键字段 |
|---|---|---|---|
| 0 | session.created | +0 | — |
| 1 | message.user | +104 | — |
| 2 | session.status | +117 | busy |
| 3 | message.assistant | +8174 | ttft=753 lat=7975 chunks=**1071** reasoning_tokens=**930** |
| 4 | part.reasoning | +8178 | len=3035（**单条**） |
| 5 | part.text | +8181 | len=220（**单条**） |
| 6 | session.terminal | +8207 | run_completed |

- 模型内部**确实流式**：`stream=true`、`chunks=1071`、`ttft_ms=753 < latency_ms=7975`。
- 但投影层**只有一条整段 `part.text`（+8181ms）与一条 `part.reasoning`**，**无** `part.text.started/delta`（200 字 > start_chars=48、8s > start_ms=180，若 delta_sink 开必然出现 started/delta）。
- ⇒ **delta_sink=OFF 已证实**；**首帧可见文本 ≈ 整段生成时长**（此例 8.18s ≈ 模型 7.98s）。
- 对照：20 个短回答（1 字）turn 全部 `streaming=false / text_frames=1`（`analysis.json` `delta_any=false`）；短答案因阈值不足以触发，故不作为决定性证据，只作一致佐证。

判定器红先证：`measure.py selftest`（合成 OFF 序列→`streaming=false`；ON 序列→`streaming=true`）PASS，见 `summary.json.meta.detector_selftest`。

## 2. 四组时延表（n=10，单位 ms）

| 组 | 口径 | p50 | p95 | mean | 备注 |
|---|---|---|---|---|---|
| 直链 direct | TTFT(首 token，含 reasoning) | 1020.4 | 1352.7 | 1110.0 | 首 chunk=reasoning |
| 直链 direct | TTFT(first content) | 1464.2 | 1762.8 | 1488.6 | 需先吐 reasoning |
| 直链 direct | total([DONE]) | 1466.3 | 1764.6 | 1491.1 | reasoning 35–60 tok |
| 核 kernel | 首可见文本(server) | 1006.8 | 1220.6 | 967.9 | =part.text appended |
| 核 kernel | 完成(server terminal) | 1011.2 | 1224.1 | 972.0 | |
| 核 kernel | 完成(客户端轮询) | 1038.5 | 1238.9 | 1004.0 | +轮询/网络 |
| 核 kernel | 模型 TTFT / total | 894.5 / 907.5 | 1087.0 / 1102.2 | 838.9 / 852.8 | 模型内计时 |
| 桥 bridge | 首可见文本(server) | 923.0 | 1822.1 | 1075.0 | |
| 桥 bridge | 完成(server terminal) | 928.5 | 1825.1 | 1083.3 | |
| 桥 bridge | 完成(客户端轮询) | 973.6 | 1856.5 | 1112.1 | |
| 桥 bridge | 模型 TTFT / total | 750.0 / 766.5 | 1683.2 / 1701.4 | 925.8 / 939.8 | |

> 说明：bridge 与 kernel 是**独立会话的不同轮次**，其 `model_*` 差异属模型侧运行方差（bridge 本轮恰好更快），**不得读作桥的开销**。桥开销用「桥自身 pre-prompt / 交付差」衡量（见 §3）。

## 3. 逐跳归因（p50，ms）

**核路径（n=10）**，端到端 ≈ t_send → 首可见文本 = 1006.8：

| 段 | 值 | 来源 |
|---|---|---|
| HTTP+admit（t_send→message.user） | 22.0 | message.user appended |
| system 装配（message.user→模型调用起） | 84.5 | assistant_appended − latency − user |
| **模型调用（ttft→done）** | **907.5** | latency_ms（ttft 894.5） |
| 落 part.text | 4.0 | part.text − assistant |
| 首可见文本 | 1006.8 | |
| 落 terminal | +3.5 | terminal − last_text |
| 客户端可见完成 | 1038.5 | 轮询量化+网络 |

**桥路径（n=10）**：HTTP+admit 39.4（比核多 ~17：HSG `prepare_prompt` 注入 + 发前 `/state` 往返）；装配 81.0；模型 766.5；落 part.text 3.0；首可见 923.0；terminal 928.5；客户端 973.6。桥交付侧（客户端−terminal）≈45 vs 核 27，**桥 SSE 合并/轮询约 +18ms**。

**结论（推断，证据充分）**：端到端延迟由 **模型 TTFT+生成（≈0.75–0.91s）主导（约 85–90%）**；核内非模型开销 ≈ HTTP 22 + 装配 85 + 落账 ~8 ≈ 115ms；桥额外 ≈ 35ms（pre-prompt 17 + 交付 18）。直链 TTFT(首 token)≈1.02s 与核模型 TTFT≈0.89s 同量级——**provider 基础 TTFT ≈0.9–1.0s**，核/桥/SSE 都不是主因。
- 直链 total 1.47s > 核模型 0.91s，主因 **直链本轮产生 35–60 reasoning tokens，而核内该轮 reasoning_tokens=0**（模型行为差异，非链路开销）；比较链路时只取 TTFT/模型计时。

## 4. 可疑点排序（按对"响应延迟体感"影响）

1. **[已证实·最高] delta_sink=OFF：首可见文本=整段生成**。短答 ~1s 尚可；长答整段空白 8s（§1）。开启后预期：依 `start_ms=180/start_chars=48`，首 delta 约在 `ttft+~180ms`（此例 ≈0.93s），可把长答首字从 8.18s 降到 ~0.9s 量级（**仅预期，未开启、未改代码**）。
2. **[已证实·高] 核模型超时约 20s**：同一长 prompt 一次核轮次 `session.terminal cause=model_timeout（+21200ms, latency=21056ms）`失败；而经桥的同 prompt 8s 成功。长/高 reasoning 回答存在被 20s 超时打断的风险（`ses_gokixvnami5kqmlxevxt2ri6`）。
3. **[已证实·中] 每轮装配 ~47k token system prompt**：`prompt_tokens=47287`（cache read 47104，装配 ~85ms）。缓存命中使 prefill 未成瓶颈，但样本/失效时风险大。
4. **[当前不可判定·中] 核 `/api/event` replay 的 `session.terminal` 数据行投递异常**：`after_seq=-1` 回放时观察到 `id:`/`event: session.terminal` 两行但 `data:` 行未达（DB 中数据完整，`after_seq=term-1` 亦可达）。根因未定；可能影响终端消费方。
5. **[已证实·低] SSE 量化**：核 `EUREKA_SSE_POLL_MS=50`、桥 `COALESCE_FLUSH_MS=20` → 交付量化 ≤~70ms，远小于模型段。
6. **[推断·低] 桥 pre-prompt ~17ms**：HSG 注入 + 发前 `/state` 往返，可忽略但可优化。

## 5. 证据目录与复算命令

- 脚本：`measure.py`（direct/kernel/bridge/selftest，含 detector 红先证）、`delta_probe.py`、`analyze.py`。
- 原始：`run-baseline_20261201/{direct,kernel,bridge,delta_probe,analysis}.json`、`summary.json`。

```powershell
$env:PYTHONIOENCODING="utf-8"
D:\miniconda3\python.exe D:\eureka_agent\test_reports\perf_resp_20261130\measure.py selftest
D:\miniconda3\python.exe D:\eureka_agent\test_reports\perf_resp_20261130\measure.py direct --n 10 --deadline-s 90 --run-id re_direct
D:\miniconda3\python.exe D:\eureka_agent\test_reports\perf_resp_20261130\measure.py kernel --n 10 --deadline-s 90 --run-id re_kernel
D:\miniconda3\python.exe D:\eureka_agent\test_reports\perf_resp_20261130\measure.py bridge --n 10 --deadline-s 90 --run-id re_bridge
D:\miniconda3\python.exe D:\eureka_agent\test_reports\perf_resp_20261130\delta_probe.py   # 决定性 delta 判定
# 归因（需先有 run-baseline_20261201/*.json；只读核 DB）
D:\miniconda3\python.exe D:\eureka_agent\test_reports\perf_resp_20261130\analyze.py
```

> 复算注意：`analyze.py` 的 DB 路径与 `RUN` 目录为常量，复跑到新 run-id 时改 `RUN`。

## 6. 独立复核（盲复算）

独立 general 子代理（task_id=`ses_dcf7f46fcffet95T3TE6g7XcEb`，只读）在不采信本报告结论的前提下，仅从 `direct/kernel/bridge/delta_probe.json` + 核 truth DB 重算，逐值一致：
- direct TTFT/total、kernel/bridge 首可见文本/完成/模型 ttft/latency 的 n、p50、p95 **与 §2 完全一致**。
- 全库校验：`event` 表 8671 条事件中 `part.text.started`/`part.text.delta` 总数为 **0**；`part.text` 668 条均为整段帧（max len 6171）——**全局无反例**，delta_sink 非流式投影已证实。
- 非 completed：仅 delta_probe 的 `ses_gokixvnami5kqmlxevxt2ri6` → `reason=failed / error_code=model_timeout (latency 21056ms)`；20 个基线会话全部 completed。
- 字段名注记：terminal data 的失败字段为 `reason`/`error_code`（`cause` 亦见，二者一致）。

## 7. 三值结论

- delta_sink=OFF：**已证实**。
- 延迟主导=模型段、核内装配 ~85ms、桥额外 ~35ms：**已证实/推断（数字已证实，占比为推断口径）**。
- 核 `/api/event` terminal 数据行投递异常根因、20s 超时是否产品预期阈值：**当前不可判定**（未读配置/未改代码）。
