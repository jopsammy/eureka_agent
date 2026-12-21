---
timestamp: "2026-12-09 15:10:00"
issue_id: "模块i-20261209-01"
status: "分析中"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/model_runner.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/builtin_tools.py"
affected_modules: ["模块i_EurekaProkaryon"]
---

# 子代理 model_timeout 导致"无最终输出"现场调查

## 第一章：问题分析

### 问题现象

生产中多次出现：subagent 在"最后要做一个动作"之后，上级没有拿到有效最终输出。本次现场（2026-12-09 06:5x–07:0x）父会话 `ses_awomc6g3b2yuo5aoainonjsk` 并发 spawn 多个 general 子代理，全部在最后一轮收口为 `failed / model_timeout`。

### 取证（原始事件，truth_eureka.db 只读）

| child session | terminal seq | error_code | http_status | latency_ms | ttft_ms | 最后一事件 |
|---|---|---|---|---|---|---|
| ses_5ax4jmervarhhptucfm4i7az | 261 | model_timeout | 200 | 60503 | 1682 | part.text.ended「…现在开始写入规格文件」 |
| ses_22grn2fwcoo6ityonbmsssyc | 336 | model_timeout | 200 | 64437 | 1261 | part.reasoning.ended「Now let me write」 |
| ses_6lum7u47scakh5gq2np7qs2u | 176 | model_timeout | 200 | 60382 | 1699 | part.reasoning.ended「Now write the file」 |
| ses_wuatzl6lajnyphy63tjyxxt6 | 276 | model_timeout | 200 | 60004 | 1257 | part.text.ended「开始写入文件」 |
| ses_h6t2ccskpihhq2miu4gr46w5 | 360 | model_timeout | 200 | 60352 | 1662 | part.reasoning.ended「Let me write the file now」 |

父会话收到 `task.result`：`{"ok":false,"error_code":"task_failed","content":{"detail":"child terminal_reason=failed"}}`。另有一次中层 task 等待 600s 后 `task_timeout`（父 seq 533）。

### 根因

1. `model_runner.py:43` `DEFAULT_TIMEOUT_S = 60.0`；`_chat_stream` 以总时长墙判定（:764, :770-777）——模型仍在正常流式输出（ttft 1.2–1.7s、http 200、reasoning 持续到被切点），到 60s 即由本侧抛 `model_timeout`。
2. `execution.py:3083` `emitted_fn = started or reasoning_started`；`:3141-3144` 已落账任何 reasoning/text 即禁止重试。推理模型必先输出 reasoning ⇒ 超时后直接 `failed`，不重试。
3. 父侧 `builtin_tools.py:3600-3603` 只回传 `child terminal_reason=failed`，丢弃 `error_code`/`error_details`（model_timeout、latency、ttft）⇒ 上级无法归因。

### 排除项

- 不是基座 LLM 提前终止：`http_status=200`、ttft 正常、最后一事件仍为推动中的 reasoning/text。
- 不是"未能正确输出最后一次回复"：系统未拿到最终回复；部分文本已正确落账。
- 不是"没能返回上级"：父确实收到 typed failure，但失败原因被裁剪。

## 第二章：修复方案

待人类裁决，未实施。候选方向（非本档自行决策）：
- A. 模型调用总时长墙可配置并按 provider/模型区分（如推理模型放宽至 300–600s）；
- B. "已产出 reasoning 不重试"规则区分 reasoning 与 text（reasoning-only 可重试），或超时后以 continue 方式续请求；
- C. 父侧透传 child `error_code` 与 `error_details`，消除不可归因；
- D. 父侧 task 等待墙（600s）与子模型墙解耦/分级。

## 第三章：实现步骤

未进入修复。

## 第四章：预期效果

未进入修复。

### 证据与台账

- 独立复核叶 task_id：`ses_da65f816fffeMxktfgLXb23kJn`（仅读，结论与本档一致）。
- 本档为现场诊断留痕；后续已进入修复（批①②③）并完成真实冒烟，见下。

## 修复与最终验证（2026-12-09）

- 设计冻结：`20261209_模块i_呆反呆不呆语义与上下级联动_二次构想.md`（task_id `ses_da6420509ffeVhi1Xf1fREmMDl`）。
- 批① 错误透传：`20261209_模块i_任务错误透传.md`（task_id `ses_da63044a3ffeeCiRmL1Kq3WLXU`）。
- 批② 模型墙：`20261209_模块i_模型墙改造.md`（task_id `ses_da62bee53ffeAV0RQfZ5vXM6Jy`）。
- 批③ 呆墙状态机 + epoch 联动：`20261209_模块i_呆墙状态机与联动.md`（task_id `ses_da619f112ffe9Cag1SVJjT3p7W`）。
- 核受控重启：PID 20408 → 34736（guardian 自动拉起），桥 `kernelChannel=up`。
- **真实冒烟（deepseek-flash，§4.13）**：会话 `ses_soqwyirf4aprkhuocs32dzft`，单次 `message.assistant` `latency_ms=133949 / ttft_ms=756 / chunks=22803 / text_len=24871`，终态 `completed`（旧代码必在 60s 处 `model_timeout`）。证据 `test_reports/wall_smoke_20261209/smoke.json`。⇒ 假阳性端到端修复验证 PASS。
- 残余：`emitted_fn`（reasoning 起首禁重试）待裁；流间隔 120s 待原始 chunk 埋点标定；governance 审批挂起段未单独实现；跨 shard 降级无联动（task 600s 兜底）。
