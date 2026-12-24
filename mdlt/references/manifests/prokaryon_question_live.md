# manifest · prokaryon_question_live v1.0.0（草案，未执行）

> 性质：W3（2026-12-07，Prokaryon 原生 question 运行时）MDLT recipe **草案**。
> 消费者 = 后续独立验证（≠本实现者）。**尚未执行 live，不产出正式 PASS/FAIL**。
> 正式执行一律经 `tests/_harness/test_entry_adapter.py`（`--mdlt-gate hard` + `--manifest` 指向本文件）；
> 直跑探针不构成证据。判据语义以本文件为准；适配器只执行时间墙/资源门/证据结构。
>
> 未跑原因（残差）：本波仅交付核/桥/运行时链路与聚焦单测；起隔离 full dev 栈做 UI 注入
> 需独立实例 offset + 人类资源窗口，按 W3 范围未执行。

```yaml
manifest:
  recipe_id: "prokaryon_question_live"
  version: "1.0.0"
  applies_to: "隔离 full dev 栈上端到端验证 Prokaryon 原生 question：模型调用 question 工具 → 核发射 question.v2.asked（携带 tool.callID）→ Cherry AskUserQuestionCard 呈现选择题 → 人类回复 → 桥转发 → 核 /question/:rid/reply → question_runtime 唤醒 → 模型收到 answers 继续生成；并覆盖 reject 臂与超时臂的 typed 结果。"
  phases:
    P0:
      steps:
        - "实例归属：--offset N 领用隔离 full 实例，只读本实例 runtime_ports_dev-<N>.json；核取本实例 kernel_instance.json.actualPort，桥取本实例 bridge_instance.json.bridgePort"
        - "核健康：GET /api/health == 200 且 backend == prokaryon"
        - "agent API：GET /v1/agents 带 x-api-key == 200（401/403 → BLOCKED(agent_api_unauthorized)）"
        - "eureka 状态：settings.madokaEnabled == true 且路由含 /agents"
        - "provider-model：eureka agent.model 非空且 model_id == deepseek-flash"
        - "输入口：桥 POST /api/session 与 POST /api/session/<id>/prompt 可达；UI 臂另有可见 textarea>0、send enabled>0"
        - "资源门：free_mb >= 6144 且 probe_rss_mb < 1024"
        - "墙体校验：单案 <=120s、整轮 <=300s、单步 <=30s、stall ==30s"
        - "任一项不成立 -> BLOCKED(<reason>)，不注入、不判产品红绿"
      evidence: ["preflight.json", "cmd.json", "resources.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.checks 中 target_identity / kernel_health / agent_api / eureka_state / provider_model / input_surface / resource 全为 true"
        - "provider_model.model_id == deepseek-flash"
        - "resource：free_mb >= 6144 且 probe_rss_mb < 1024"
    P1:
      steps:
        - "经桥 POST /api/session 建 eureka 会话，记 session_id"
        - "注入含唯一 needle 的提示词：要求模型用 question 工具提出一个二选一选择题（继续/停止）"
        - "回读注入：核 sqlite user part 含 needle；桥 POST /prompt 返回值可达"
        - "观察 SSE：捕获 question.v2.asked（type/sessionID/id/data.questions/data.tool.callID）"
        - "UI 臂：AskUserQuestionCard 呈现（tool 名为 question）；选择「继续」并由卡提交（kernelQuestion.answers）"
        - "reject 臂（独立 case）：选择「拒绝回答」出口，期望核侧 question.v2.rejected"
        - "超时臂（独立 case）：不回复，等待 EUREKA_QUESTION_TIMEOUT_S（默认 300s，受控短值可覆盖）到期"
        - "动作后立即读回；10s 内无预期变化记 step_timeout 并早停"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl", "question_events.json", "reply_breakdown.json"]
      pass_criteria:
        - "question_events.json：question.v2.asked 至少 1 条，且 id 前缀 que_、sessionID == 会话 id、data.tool.callID 非空"
        - "reply 臂：桥 POST /api/session/<sid>/question/<rid>/reply 返回 200；核随后发射 question.v2.replied（requestID 一致）"
        - "reject 臂：核发射 question.v2.rejected（reason == rejected），模型继续判断"
        - "超时臂：核发射 question.v2.rejected（reason == timeout），工具返回 typed question_timeout"
        - "step_timeout 计数 == 0"
    P2:
      steps:
        - "器械自检：观测动作发生性 >=1 类（注入回读 / 核侧可检索 / SSE 事件捕获 / 桥请求记账）；任一不成立 → UNDECIDABLE"
        - "核 truth DB：被测会话存在 question 工具调用 part 与对应 tool.result（ok=true）"
        - "事件契约：question.v2.asked/replied/rejected 的字段与 legacy schema（id/sessionID/questions/tool.answers/requestID）一致"
        - "模型继续：reply 后同一 user turn 存在后续 assistant 文本或 step.ended（非停留在 question 等待）"
        - "四值归并：P0 不过 → BLOCKED；自检不成立/观测未发生 → UNDECIDABLE；逐环全满足 → PASS；自检成立且某环不满足 → FAIL"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过，落 red_first.json（fixture-only，不作产品证据）"
      evidence: ["selfcheck.json", "result.json", "red_first.json", "phases.jsonl"]
      pass_criteria:
        - "selfcheck.json.observation_occurred == true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "question tool.result.ok == true（reply 臂）"
        - "事件字段契约逐项满足"
        - "reply 后模型继续（后续 assistant/step.ended 存在）"
    P3:
      steps:
        - "证据落盘：确认证据目录 run-scoped 唯一（<evidence-dir>/<case-id>/），无跨 run 覆盖"
        - "写代码级墙实际值：step/case/whole/stall/actual_elapsed/overrun/approved_exception"
        - "精确清理：只按本实例 PID / 端口 owner 终止；不按进程名、不树杀他路、不碰共享核/桥与人类 Cherry"
        - "残差登记：未执行的 live 臂如实记入 result.json.residual"
      evidence: ["time_wall.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s <= 30 且 case_s <= 120 且 whole_s <= 300 且 stall_s == 30"
        - "resources.json 末次读数：free_mb >= 6144 且 probe_rss_mb < 1024"
        - "phases.jsonl 含 P0/P1/P2/P3 四行且每行 t1 >= t0"
        - "清理后本实例端口 owner 为空或属于本实例记录集；共享核/桥 owner 前后不变"
        - "residual 已登记；未达成臂标 BLOCKED，不计入 PASS"
  evidence:
    preflight.json: {phase: "P0", purpose: "前置门 checks 与 verdict"}
    cmd.json: {phase: "P0", purpose: "适配器与驱动实际命令/端点与 rc（不作四值）"}
    resources.json: {phase: "P0", purpose: "RSS / avail 读数与资源门"}
    progress.txt: {phase: "P1", purpose: "逐动作进度（时间戳 + elapsed）"}
    stdout.log: {phase: "P1", purpose: "脚本标准输出"}
    stderr.log: {phase: "P1", purpose: "脚本错误输出"}
    question_events.json: {phase: "P1", purpose: "question.v2.asked/replied/rejected 捕获与字段核对"}
    reply_breakdown.json: {phase: "P1", purpose: "reply / reject / timeout 三臂路由结果与桥往返"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（观测动作发生性）"}
    result.json: {phase: "P2", purpose: "四值 verdict / 逐环 checks / residual"}
    red_first.json: {phase: "P2", purpose: "红先证 RED/GREEN 两跑（fixture-only）"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值与超墙登记"}
    phases.jsonl: {phase: "P3", purpose: "P0-P3 阶段账本（append-only）"}
```

> 备注：本 manifest 为 W3 结构草案。`evidence` 中每个文件名均被至少一个 `phases.*.evidence[]` 引用；
> 结构闸门只验字段存在性/类型/阶段齐备/recipe_id 可解析/version 与注册表一致，不判判据语义。
