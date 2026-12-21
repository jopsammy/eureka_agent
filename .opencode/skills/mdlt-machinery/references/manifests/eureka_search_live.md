# manifest · eureka_search_live v1.0.0（新核搜索/文件能力通道 B 真机活测）

> 场景：在**真实运行的新核 prokaryon + 真实 U0 桥 + 真实 provider（deepseek-flash）** 上，
> 经桥 HTTP API（`POST /api/session` / `/api/session/:sid/prompt` / SSE `GET /api/event`）
> 机械驱动真实回合，逐环验证搜索/文件能力工具：`grep` / `glob`（或 `list`）/ `webfetch` /
> `websearch` / `attach_file`。属通道 B（MDLT）。
>
> 双证据面：**核原始 durable 事件**（核 `GET /api/event` 的 `tool.call` / `tool.result`）
> 与 **桥映射帧**（桥 `GET /api/event` 的 `session.next.tool.called`（带 `input`）/ `session.next.tool.success`）。
> 桥帧必须真的出现（本轮关键修复），用 SSE 原始帧 jsonl 佐证。
>
> 执行：`python .opencode/skills/mdlt-machinery/scripts/mdlt_runner.py --recipe eureka_search_live
> --script evidence/search_capability/mdlt/_probe/search_live_probe.py --script-arg <s1..s5>
> --case-id <s1..s5> --evidence-dir <run-scoped-dir>/<case>`（`--mdlt-gate hard` 缺省；
> 若 recipe 尚未在 recipes.yaml 注册，则以 `--mdlt-gate warn --allow-gate-override <reason>` 运行并在案卷登记）。

```yaml
manifest:
  recipe_id: "eureka_search_live"
  version: "1.0.0"
  applies_to: "真实运行新核 prokaryon + U0 桥 + 真实 provider（deepseek-flash）上，经桥 HTTP API 机械驱动真实回合，逐环验证 grep/glob(list)/webfetch/websearch/attach_file 工具真实调用与结果（核 tool.call/tool.result + 桥 session.next.tool.called 带 input），通道 B / MDLT"
  phases:
    P0:
      steps:
        - "实例归属：offset 180 full 隔离；vite 5353 / cdp 9513 / api 23513(+23514) / kernel 23516 / bridge 8950 / hsg 8959；启动前实测 TCP FREE 并登记 OFFSET_REGISTRY"
        - "桥 /healthz 200 且 kernelChannel==up 且非 degraded（degraded 缺失按未降级，governance.degraded 亦然）"
        - "核 /healthz 200"
        - "provider 有 key（存在性判定，不打印值；读核进程 env 的 DEEPSEEK_API_KEY 存在性）"
        - "资源门：avail>=6144MB 且探针 RSS<1024MB"
        - "任一不过 -> BLOCKED，不注入"
      evidence: ["preflight.json", "case_result.json", "judge.json", "phases.jsonl"]
      pass_criteria:
        - "case_result.json.status == \"PASS\"（P0 专用探针原生四值）"
        - "judge.json.detail.checks.port_ownership == true 且 bridge_healthz_200 == true 且 bridge_kernel_channel_up == true 且 kernel_healthz_200 == true 且 provider_key_present == true 且 resource_ok == true"
    P1:
      steps:
        - "先开核 SSE 与桥 SSE（GET /api/event）并等 200（就绪屏障），再 POST /api/session {agent:eureka} 建会话"
        - "POST /api/session/:sid/prompt 注入含工具名与目标的提示词（真实 provider deepseek-flash）"
        - "轮询核 GET /session/:sid/state 至 terminal（窗口 <=95s；30s 零进展判 STALL 早停）"
        - "每动作后立即读回（会话 id / 提示受理 / 终态 / 帧增量）；全程原始帧落 run-scoped raw_frames jsonl"
        - "单案 case<=118s 代码级墙，超墙 UNDECIDABLE 并落盘"
      evidence: ["case_result.json", "judge.json", "progress.txt", "stdout.log", "stderr.log", "phases.jsonl", "raw_frames"]
      pass_criteria:
        - "judge.json.detail.ctx.create_status in {200,201} 且 session_id 非空"
        - "judge.json.detail.ctx.prompt_status in {200,202}"
        - "judge.json.detail.ctx.terminal_ok == true"
        - "progress.txt 至少含 start 与 persist 两行"
    P2:
      steps:
        - "器械自检：核 SSE 或桥 SSE 返回 200（观测动作发生）+ 终态到达"
        - "S1 grep：核 tool.call.name==grep；tool.result.ok==true 且 matches 含 modules/模块16_TUI终端面/src 真实路径；桥 session.next.tool.called.tool==grep 且 input 非空；最终回答含路径/tool_param_summary"
        - "S2 glob/list：核 tool.call.name in {glob,list}；结果 paths 含 public/schema/ 前缀；桥帧 tool in {glob,list} 且 input 非空"
        - "S3 webfetch：核 tool.call.name==webfetch；tool.result.ok==true；桥帧 tool==webfetch 且 input 非空；回答含联网搜索/文件等关键词之一"
        - "S4 websearch：核 tool.call.name==websearch；tool.result.ok==true 且 content.results 非空；桥帧 tool==websearch 且 input 非空；provider 字段记录；无 key -> BLOCKED(provider_unavailable) 不记 FAIL"
        - "S5 attach_file：先确保 fixture 存在（唯一 marker）；核 tool.call.name==attach_file；tool.result.ok==true 且 content.file_id 形如 file-api-…；桥帧 tool==attach_file 且 input 非空；最终回答 marker 情况如实记录"
        - "四值判定：P0 不过->BLOCKED；自检不成立->UNDECIDABLE；工具被调用且终态-> 逐环全满足 PASS / 某环不满足 FAIL；工具未被调用（模型行为）-> UNDECIDABLE，不误判产品红"
      evidence: ["case_result.json", "judge.json", "raw_frames", "phases.jsonl"]
      pass_criteria:
        - "case_result.json.status ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "case_result.json.checks.tool_call_grep|tool_call_glob_or_list|tool_call_webfetch|tool_call_websearch|tool_call_attach_file 对应案为 true（PASS 时）"
        - "PASS 时各案 tool_result_ok、bridge_called_with_input、bridge_success_frame 均为 true"
        - "S1 result_real_path==true；S2 result_has_public_schema==true；S4 content_results_nonempty==true 且 provider 非空；S5 result_has_file_id==true"
    P3:
      steps:
        - "确认证据目录 run-scoped 唯一（<run_id>/<case>/），无跨 run 覆盖"
        - "写代码级墙实际值（case 墙 118s；adapter case<=120/whole<=120）"
        - "精确清理：经 start_dev --stop 只停本实例（offset 180）自有进程；不按名、不树杀他路、不碰共享面"
        - "OFFSET_REGISTRY 追加 RELEASED 行（含端口实测 FREE、共享口未动）"
      evidence: ["time_wall.json", "result.json", "phases.jsonl"]
      pass_criteria:
        - "adapter time_wall.json.wall_violation == false 且 wall_limit <= 120"
        - "adapter result.json.status ∈ 四值"
        - "phases.jsonl 含 P0/P1/P2/P3 四阶段记录"
        - "释放后本实例内核/桥/hsg 口 FREE，共享口未动（OFFSET_REGISTRY 记录）"
  evidence:
    preflight.json: {phase: "P0", purpose: "适配器资源门/前置门"}
    time_wall.json: {phase: "P3", purpose: "适配器代码级墙实际值与超墙登记"}
    result.json: {phase: "P2", purpose: "适配器四值/进程状态"}
    case_result.json: {phase: "P2", purpose: "探针原生四值 + checks"}
    judge.json: {phase: "P2", purpose: "逐环判定明细（核 tool.call/tool.result + 桥帧 + 回答）"}
    progress.txt: {phase: "P1", purpose: "心跳与逐动作进度"}
    stdout.log: {phase: "P1", purpose: "探针标准输出"}
    stderr.log: {phase: "P1", purpose: "探针错误输出"}
    phases.jsonl: {phase: "P3", purpose: "P0–P3 阶段账本"}
    raw_frames: {phase: "P1", purpose: "核/桥 SSE 原始帧 jsonl（tool.call 与 session.next.tool.called 佐证）"}
```

---

## 判据口径（与探针实现一致）

- **核原始事件**：核 `GET /api/event` durable 流的 `tool.call`（`data.name` + `data.arguments`）与
  `tool.result`（`data.ok` + `data.content` + `data.error_code`）。
- **桥映射帧**：桥 `GET /api/event` 的 `session.next.tool.called`（`data.tool` + `data.input`，
  由 `_DurableToolMapper` 从 durable `tool.call` 映射）与 `session.next.tool.success`（`data.result`）。
  桥帧必须真实出现且有非空 `input`（本轮关键修复）。
- **终态**：核 `GET /session/:sid/state` 的 `state ∈ {terminal,error,completed}`，或观测到 busy 后转非 busy。
- **模型行为 vs 产品缺陷**：工具被真实调用且终态 → 产品级判定（逐环全满足 PASS，某环不满足 FAIL）；
  工具从未被调用 → `UNDECIDABLE`（模型行为层，不判产品红）；搜索 provider 无 key →
  `BLOCKED(provider_unavailable)`，不记 FAIL。

## 与真实 provider 的边界（诚实声明）

本 recipe 用**真实 provider deepseek-flash**（非 fake）。若模型拒绝调用工具，判 `UNDECIDABLE`
（模型行为，非核/桥缺陷）；若工具被调用但其 provider 端点（如 DeepSeek `/v1/tools/search`）返回
非 2xx 或解析失败，则按产品/配置缺陷判 `FAIL` 并保留最小复现证据。
