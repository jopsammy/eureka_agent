# E0-M2-DIAG · Q1 输入等价性（input_diff.md）

- generated_at: `2026-11-10T21:47:29`

## 结论（列表化）

**等价面**
- 注入脚本 / N / 注入完成度（同 probe_m2.inject_sessions；N=100；100/100）
- prompt 文本与模板（同一模板字面量）

**不等价面**
- 事件源语义（opencode 广播镜像 vs 原生 durable 账本）
- 模型配置（有 fake 模型 vs 无模型）
- chunk 时序（2×5ms + title 流 vs 3×20ms）
- 权限/工具面（deny 的工具面 vs 无工具面）
- prompt 线形（parts 数组 vs data.text）与下游消费路径
- case 墙钟（24.1s vs 18.1s / 17.6s）

**BLOCKED（原证据不可得）**
- treatment M2 逐条 prompt 文本落账核验（DB 已被后续 case 覆盖）
- treatment M2 逐类事件计数（同上）

## 逐面读数

| 面 | 判定 | 范围 |
|---|---|---|
| `A1_prompt_text_and_parts` 同一 prompt 文本 / parts | `EQUIVALENT` | prompt 文本与注入源等价（同一函数、同一模板、同一 N） |
| `A2_permission_config` 权限配置（baseline permission deny vs 处理臂无工具面） | `NOT_EQUIVALENT` | 一侧有「被 deny 的工具面」，另一侧根本没有工具面；权限语义不可比 |
| `A3_model_config` 模型配置（baseline fake/real vs 处理臂无模型） | `NOT_EQUIVALENT` | 一侧有（fake）模型输出，另一侧没有模型；内容面根本不同源 |
| `A4_chunk_timing` chunk 时序（fake: 2 chunk/5ms；处理臂固定 step 间隔） | `NOT_EQUIVALENT` | chunk 数与时序都不同（2×5ms vs 3×20ms），且一侧额外有 title 流 |
| `A5_injection_script_N_duration` 注入脚本 / N / 时长 | `EQUIVALENT` | 注入脚本与 N 等价（同一 probe_m2.inject_sessions，N=100，100/100 完成） |
| `A6_event_source_semantics` 事件源语义（镜像 opencode 广播 vs 原生 durable 账本） | `NOT_EQUIVALENT` | 两边「一条事件」的定义不同；基线含大量状态帧/流式 churn，处理臂只写真相面事实 |

### A1_prompt_text_and_parts · 同一 prompt 文本 / parts

```json
{
  "baseline": {
    "injector": "metrics/probe_m2.py::inject_sessions（同一文件）",
    "text_template": "f\"[{run_tag}] 逐条核对第 {index + 1} 组候选条目并追加结论。\"",
    "parts_field": "None（探针显式传 parts=None）",
    "delivery": "steer",
    "adapter_translation": "baseline_adapter.prompt: text -> parts=[{type:'text',text}] -> opencode prompt_async",
    "db_prompt_text_hits": 100
  },
  "treatment": {
    "injector": "metrics/probe_m2.py::inject_sessions（同一文件）",
    "text_template": "f\"[{run_tag}] 逐条核对第 {index + 1} 组候选条目并追加结论。\"",
    "parts_field": "None",
    "delivery": "steer",
    "receiver": "session/execution.py::prompt -> Envelope(type='message.user', data.text=text)",
    "db_prompt_text_hits": "BLOCKED（M2 treatment.db 已被后续 case 覆盖）"
  }
}
```

> 注：线上形状不同：baseline 把 text 展开为 parts 数组再交给 opencode；treatment 以 data.text 原样落账。语义等价、线形不等价。

### A2_permission_config · 权限配置（baseline permission deny vs 处理臂无工具面）

```json
{
  "baseline": {
    "permission": {
      "bash": "deny",
      "edit": "deny",
      "write": "deny",
      "webfetch": "deny",
      "task": "deny"
    },
    "source": "arms/arm_env.py::start_baseline 写入隔离 opencode.json",
    "db_tool_events": 0,
    "db_permission_events": 0
  },
  "treatment": {
    "permission": "不存在：执行面不暴露工具，也没有 permission 裁决事件",
    "db_tool_events_at_window_end": "BLOCKED（快照已被覆盖）",
    "db_permission_events_at_window_end": "BLOCKED（快照已被覆盖）",
    "leftover_db_tool_events": 0,
    "leftover_db_permission_events": 0,
    "code_evidence": "session/execution.py 只 append message.user / part.text.delta / session.terminal"
  }
}
```

### A3_model_config · 模型配置（baseline fake/real vs 处理臂无模型）

```json
{
  "baseline": {
    "provider_model": "f701-fake / fake-1（small_model=fake-title）",
    "endpoint": "本地 fake_openai_server（OpenAI 兼容，无网络、无密钥）",
    "fake_chunks": 2,
    "fake_chunk_delay_ms": 5,
    "db_rows_mentioning_model": 593,
    "db_rows_with_fake_text": 162
  },
  "treatment": {
    "provider_model": "create_session 只收 metadata {'provider':'probe','model_id':'probe'}；不发起推理",
    "model_inference": "无",
    "assistant_text_source": "execution.py::_run_turn 本地合成 f'step-{index}'",
    "db_rows_mentioning_model": "BLOCKED（M2 快照丢失）",
    "db_rows_with_fake_text": "BLOCKED（M2 快照丢失）"
  }
}
```

### A4_chunk_timing · chunk 时序（fake: 2 chunk/5ms；处理臂固定 step 间隔）

```json
{
  "baseline": {
    "fake_chunks": 2,
    "fake_chunk_delay_ms": 5,
    "title_stream": "small_model 走独立短流（FAKE_TITLE_CHUNKS=2 / 5ms）",
    "mirror_poll_ms": 5.0,
    "timing_note": "事件时间戳 = mirror 观测时刻（5ms 轮询偏置），非核原始写入时刻"
  },
  "treatment": {
    "turn_steps": 3,
    "turn_step_ms": 20,
    "basis": "shard worker 用 ExecConfig 默认（pool 不传递 EUREKA_TURN_STEPS）；实测窗口末 events/session=5 与 1+3+1 构成一致",
    "events_per_session_at_window_end": {
      "fixed": 5.0,
      "adaptive": 5.0
    }
  }
}
```

### A5_injection_script_N_duration · 注入脚本 / N / 时长

```json
{
  "baseline": {
    "script": "probe_m2.inject_sessions",
    "n_declared": 100,
    "sessions_created": 100,
    "prompts_admitted": 100,
    "case_elapsed_s": 24.134,
    "steady_window_s": 5.066
  },
  "treatment": {
    "script": "probe_m2.inject_sessions（同一函数）",
    "fixed": {
      "n_declared": 100,
      "sessions_created": 100,
      "prompts_admitted": 100,
      "case_elapsed_s": 18.058,
      "steady_window_s": 5.077
    },
    "adaptive": {
      "n_declared": 100,
      "sessions_created": 100,
      "prompts_admitted": 100,
      "case_elapsed_s": 17.62,
      "steady_window_s": 5.063
    }
  }
}
```

> 注：case 墙钟不同（baseline 24.1s vs fixed 18.1s / adaptive 17.6s），不是同一时长剖面。

### A6_event_source_semantics · 事件源语义（镜像 opencode 广播 vs 原生 durable 账本）

```json
{
  "baseline": {
    "source": "mirror.py 5ms 轮询 opencode `event` 表 → sidecar arm.db",
    "event_meaning": "opencode 内部广播（含 session.updated / message.updated / message.part.updated 流式增量）",
    "types_observed": [
      "message.part.updated.1",
      "message.updated.1",
      "session.created.1",
      "session.updated.1"
    ],
    "terminal_events": 0
  },
  "treatment": {
    "source": "WriteGateway EventStore（append-only durable 账本）",
    "event_meaning": "真相面语义事件（message.user / part.text.delta / session.terminal）",
    "types_observed_leftover": [
      "session.terminal"
    ],
    "terminal_events_at_window_end": "BLOCKED（快照丢失）；派生 = 每会话 1"
  }
}
```

## real 证据：`NOT_YET_AVAILABLE_FOR_M2`

- {'arm': 'baseline', 'path': 'D:\\eureka_agent\\test_reports\\f701_eureka_prokaryon\\run_0\\real_baseline\\M1_real_run1\\events_dump.json', 'readable': True, 'case_ids': ['M1_real_run1', 'M1_real_run1', 'M1_real_run1', 'M1_real_run1', 'M1_real_run1', 'M1_real_run1', 'M1_real_run1', 'M1_real_run1', 'M1_real_run1', 'M1_real_run1'], 'arm_declared': 'baseline', 'events': 84, 'data_complete': False, 'data_shape': 'data_head', 'metric_hint': None}
- {'arm': 'baseline', 'path': 'D:\\eureka_agent\\test_reports\\f701_eureka_prokaryon\\run_0\\real_baseline\\M1_real_run2\\events_dump.json', 'readable': True, 'case_ids': ['M1_real_run2', 'M1_real_run2', 'M1_real_run2', 'M1_real_run2', 'M1_real_run2', 'M1_real_run2', 'M1_real_run2', 'M1_real_run2', 'M1_real_run2', 'M1_real_run2'], 'arm_declared': 'baseline', 'events': 85, 'data_complete': False, 'data_shape': 'data_head', 'metric_hint': None}
- {'arm': 'baseline', 'path': 'D:\\eureka_agent\\test_reports\\f701_eureka_prokaryon\\run_0\\real_baseline\\M2_real_run1\\events_dump.json', 'readable': True, 'case_ids': ['M2_real_run1', 'M2_real_run1', 'M2_real_run1', 'M2_real_run1', 'M2_real_run1', 'M2_real_run1', 'M2_real_run1', 'M2_real_run1', 'M2_real_run1', 'M2_real_run1', 'M2_real_run1', 'M2_real_run1', 'M2_real_run1', 'M2_real_run1', 'M2_real_run1', 'M2_real_run1', 'M2_real_run1', 'M2_real_run1', 'M2_real_run1', 'M2_real_run1'], 'arm_declared': 'baseline', 'events': 226, 'data_complete': False, 'data_shape': 'data_head', 'metric_hint': 'M2'}
- {'arm': 'baseline', 'path': 'D:\\eureka_agent\\test_reports\\f701_eureka_prokaryon\\run_0\\real_baseline\\M2_real_run2\\events_dump.json', 'readable': True, 'case_ids': ['M2_real_run2', 'M2_real_run2', 'M2_real_run2', 'M2_real_run2', 'M2_real_run2', 'M2_real_run2', 'M2_real_run2', 'M2_real_run2', 'M2_real_run2', 'M2_real_run2', 'M2_real_run2', 'M2_real_run2', 'M2_real_run2', 'M2_real_run2', 'M2_real_run2', 'M2_real_run2', 'M2_real_run2', 'M2_real_run2', 'M2_real_run2', 'M2_real_run2'], 'arm_declared': 'baseline', 'events': 239, 'data_complete': False, 'data_shape': 'data_head', 'metric_hint': 'M2'}
- {'arm': 'baseline', 'path': 'D:\\eureka_agent\\test_reports\\f701_eureka_prokaryon\\run_0\\real_baseline\\M3_real_run1\\events_dump.json', 'readable': True, 'case_ids': ['M3_real_run1', 'M3_real_run1', 'M3_real_run1', 'M3_real_run1', 'M3_real_run1', 'M3_real_run1', 'M3_real_run1', 'M3_real_run1', 'M3_real_run1', 'M3_real_run1'], 'arm_declared': 'baseline', 'events': 10, 'data_complete': False, 'data_shape': 'data_head', 'metric_hint': None}
- {'arm': 'baseline', 'path': 'D:\\eureka_agent\\test_reports\\f701_eureka_prokaryon\\run_0\\real_baseline\\_smoke\\M1_smoke\\events_dump.json', 'readable': True, 'case_ids': ['M1_smoke'], 'arm_declared': 'baseline', 'events': 9, 'data_complete': False, 'data_shape': 'data_head', 'metric_hint': None}
- {'arm': 'treatment', 'path': 'D:\\eureka_agent\\test_reports\\f701_eureka_prokaryon\\run_0\\real_treatment\\M1_real_run1\\events_dump.json', 'readable': True, 'case_ids': ['M1_real_run1', 'M1_real_run1', 'M1_real_run1', 'M1_real_run1', 'M1_real_run1', 'M1_real_run1', 'M1_real_run1', 'M1_real_run1', 'M1_real_run1', 'M1_real_run1'], 'arm_declared': 'fixed', 'events': 29, 'data_complete': False, 'data_shape': 'data_head', 'metric_hint': None}

