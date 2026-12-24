# manifest · eureka_kernel_reasoning_token_live v1.0.0

```yaml
manifest:
  recipe_id: "eureka_kernel_reasoning_token_live"
  version: "1.0.0"
  applies_to: "真实新核（Prokaryon gateway + 真分片子进程 + active ModelRunner）以确定性 fake 上游产出 reasoning/tool/assistant durable 事实，经真实桥 mapper（_DurableReasoningMapper/_DurableToolMapper/_DurableTextMapper + _map_v1_event）产出 cherry 帧，逐环验证 J1 思考链 / J2 token / J3 时间戳 / J4 工具入参（核发射 + 桥映射 + 帧形状真实路径）"
  phases:
    P0:
      steps:
        - "资源门：系统 avail >= 6144MB 且本脚本树 RSS < 1024MB（适配器 watchdog 同口径，B-85）"
        - "确定性 fake 上游就绪：本地 OpenAI 兼容 server 绑定 127.0.0.1:0，首轮返回 reasoning_content + 一次 bash tool_call，次轮（last role=tool）返回 reasoning + 终态文本（平台声明：模型=fake）"
        - "真实核栈就绪：e2e_harness.start_gateway（真 WriteGateway）+ start_exec(shards=1, worker_env EUREKA_MODEL_RUNNER=active, DEEPSEEK_API_KEY=test-key, F701_MODEL_BASE=<fake>)；分片为独立 OS 子进程（pid != 本脚本 pid）"
        - "会话创建 POST /session（agent=eureka）返回 201；prompt POST /session/{sid}/prompt 返回 202（B-95 唯一入口由适配器承担）"
        - "逐项 check 落 preflight.json；任一不满足即 BLOCKED，不进入 P1"
      evidence: ["preflight.json", "selfcheck.json", "cmd.json", "progress.txt", "resources.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.verdict == \"PASS\" 且 fake_ready / stack_ready / shard_subprocess / session_created / prompt_admitted / resource 全 true"
        - "shard_pid 存在且 != 本脚本 pid（真实分片子进程，不是进程内合成路径）"
        - "resource：avail_mb >= 6144 且 rss_mb < 1024"
    P1:
      steps:
        - "等待会话终态 GET /session/{sid}/state state==terminal（<=40s；stall 30s 零进展判 STALL）"
        - "从真实 gateway fetch_events(session_id=sid) 捕获 durable 原始事件（含 part.reasoning/part.text/tool.call/tool.result/message.assistant）"
        - "对每条原始行应用真实 compat 投影 _opencode_event_payload -> _normalize_event -> _map_v1_event（真实适配链，不手搓事件）"
        - "把映射后事件流喂入真实 _BridgeHandler._stream_events（脚本化 handle + fake wfile），解析 SSE data 帧"
        - "每步写 progress（时间戳 + elapsed）；动作后立即读回，无预期变化即早停（B-86）"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl", "raw_events.json"]
      pass_criteria:
        - "terminal 到达且 exit_reason 非 failed"
        - "raw_events 含 part.reasoning（或生命周期形）>=1 且 message.assistant>=1 且 tool.call>=1 且 tool.result>=1"
        - "frames 非空（_stream_events 确实写出 data 帧）"
        - "step_timeout 计数 == 0；progress 行含时间戳与 elapsed"
    P2:
      steps:
        - "器械自检：fake 请求数>=2（provider 真被调用）/ 帧数>0 / shard_pid 非本进程 / raw 必备事件类型齐（B-89）"
        - "J1 思考链：输出帧含 session.next.reasoning.started/delta/ended 且 delta/ended 文本非空"
        - "J2 token：输出帧含 session.next.step.ended 且 data.tokens.input/output 为数值、与 raw message.assistant.usage.prompt_tokens/completion_tokens 对应、data.time.completed 为整数"
        - "J3 时间戳：session.next.text.* 帧 data.time 来自 part.text.appended_at_ms；tool.called time.start / tool.success time.end 来自 tool.call/tool.result.appended_at_ms"
        - "J4 工具入参：session.next.tool.called data.input 为解析后 dict（== {\"command\": ...}）；tool.success data.input 存在且带 time.end"
        - "红先证两跑：RED 各臂（去 reasoning / 归零 tokens / 抹 input / 去 time）期望 AssertionError；GREEN 真实帧通过；落 red_first.json"
        - "四值归并：前置不足 BLOCKED；观测未发生 UNDECIDABLE；器械成立且某环不满足 FAIL；四环全满足 PASS"
      evidence: ["result.json", "selfcheck.json", "red_first.json", "j1_j4_checks.json", "frames_capture.json"]
      pass_criteria:
        - "selfcheck.ok == true 且 fake_requests>=2 且 frames>0 且 shard_is_subprocess==true"
        - "j1 == true 且 j2 == true 且 j3 == true 且 j4 == true"
        - "result.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "red_first.json：RED >= 1 且每条 error_type == \"AssertionError\"；GREEN >= 1 且全 ok == true"
    P3:
      steps:
        - "确认证据目录 run-scoped 唯一（适配器 evidence_dir 政策）"
        - "写 time_wall 实际值（脚本内部代码级墙 + 适配器墙双层）"
        - "精确清理：stop_exec（分片 PID）/ gateway.stop / fake.stop / 删临时 db；只按自身起栈清理（B-87）"
        - "落 orphans.json / resources.json 收尾读数"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s <= 30 且 case_s <= 120 且 whole_s <= 300 且 stall_s == 30 且 wall_actual <= case_s（未超墙）"
        - "orphans.json.orphans == []"
        - "resources.json 末次读数 avail_mb >= 6144 且 child_rss_mb < 1024"
        - "phases.jsonl 含 P0/P1/P2/P3 四行且 t1 >= t0"
  evidence:
    result.json: {phase: "P2", purpose: "适配器四值 verdict / reason / 双层 verdict"}
    case_result.json: {phase: "P2", purpose: "脚本写入的四值语义 verdict（适配器读取）"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值与超墙登记"}
    preflight.json: {phase: "P0", purpose: "前置门机判与 verdict"}
    cmd.json: {phase: "P0", purpose: "适配器实际命令与 rc（不作四值）"}
    stdout.log: {phase: "P1", purpose: "脚本标准输出"}
    stderr.log: {phase: "P1", purpose: "脚本错误输出"}
    progress.txt: {phase: "P1", purpose: "心跳与逐动作进度"}
    resources.json: {phase: "P3", purpose: "RSS / avail 读数序列"}
    orphans.json: {phase: "P3", purpose: "清理后孤儿清单"}
    phases.jsonl: {phase: "P3", purpose: "P0–P3 阶段账本"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（fake 请求 / 帧 / 子进程 / raw 事件类型）"}
    red_first.json: {phase: "P2", purpose: "红先证 RED / GREEN 两跑"}
    j1_j4_checks.json: {phase: "P2", purpose: "J1-J4 逐环判定与证据摘要"}
    raw_events.json: {phase: "P1", purpose: "核 durable 原始事件捕获（瘦身摘要）"}
    frames_capture.json: {phase: "P2", purpose: "桥产出 cherry 帧摘要（帧形状证据）"}
```
