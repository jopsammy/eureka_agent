# manifest · eureka_kernel_rules_skill_live v1.0.0（新核 rules/skill 通道 B 活测）

> 场景：在**真实运行的新核 prokaryon** 上，机械驱动一次真实回合并捕获「核实际发往 provider 的请求体」，
> 验证 system prompt 装配（`.eureka/rules` + `<available_skills>`）、`skill` 工具对模型可见、以及
> `skill` 工具被真实执行且结果以 `role=="tool"` 回传。属通道 B（MDLT）。
>
> provider：**确定性 fake 上游（平台）**——本测验证的是**核的装配与工具执行真实路径**，不是真实 provider
> 的规则遵守。模型侧由 fake 确定性发出 `skill` tool_call，核必须真实执行并回传。
>
> 执行：`python .opencode/skills/mdlt-machinery/scripts/mdlt_runner.py --recipe eureka_kernel_rules_skill_live
> --script evidence/mdlt_kernel_rules_skill_20261129/probe_kernel_rules_skill.py --case-id kernel_rules_skill_live
> --evidence-dir <run-scoped>`（`--mdlt-gate hard` 缺省）。

```yaml
manifest:
  recipe_id: "eureka_kernel_rules_skill_live"
  version: "1.0.0"
  applies_to: "真实运行新核 prokaryon（WriteGateway + managed shard + RouterService + HTTP）在隔离临时端口上，机械驱动一次真实回合并捕获核发往 provider 的请求体，逐环验证 J1 system rules/available_skills 注入、J2 skill 工具对模型可见、J3 skill 工具真实执行与 role=tool 回传（通道 B / MDLT；provider=确定性 fake 上游）"
  phases:
    P0:
      steps:
        - "资源门：系统 avail>=6144MB 且本探针 RSS<1024MB"
        - "provider/model 绑定：ModelRunner.from_env 的 credential_present 且 model 非空 且 blocked_reason is None"
        - "核就绪：真实 gateway 起写通道、managed shard 子进程 ready、HTTP GET /healthz==200、端口 owner=本探针"
        - "输入就绪：探针 skill 临时目录 + 真实 .eureka/skills + 真实 .eureka/rules/*.md（不写 .eureka）"
        - "逐项 check 落 selfcheck.json.preflight；任一不过 → BLOCKED，不注入"
      evidence: ["preflight.json", "selfcheck.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.blocked == false（适配器资源门）"
        - "selfcheck.json.preflight.verdict == \"PASS\""
        - "selfcheck.json.preflight.checks 的 resource / provider_model / kernel_ready / shard_ready 四键全为 true"
        - "selfcheck.json.preflight.port 非空 且 shard_pids 非空 且 healthz.status == 200"
    P1:
      steps:
        - "HTTP POST /session 建会话（agent=eureka）→ 201 且返回 session_id"
        - "HTTP POST /session/<id>/prompt 注入含 skill 名的提示词 → 202"
        - "轮询 GET /session/<id>/state 至 terminal（窗口 ≤30s；30s 无进展记 STALL 并早停）"
        - "fake 上游捕获核实际发出的请求体（每次请求一条），作 J1/J2/J3 证据面"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "capture.json", "probe_summary.json", "phases.jsonl"]
      pass_criteria:
        - "probe_summary.json.drive.create_session.status == 201"
        - "probe_summary.json.drive.prompt.status == 202"
        - "selfcheck.json.observations.provider_request_count >= 1（核确实调用到 provider）"
        - "selfcheck.json.observations.terminal_reached == true"
        - "progress.txt 含 start / runtime ready / prompt admitted 至少三行"
    P2:
      steps:
        - "器械自检：观测动作发生性（provider_request_count>=1 且 terminal 到达）成立"
        - "J1：首个请求 messages 含 role==system；system 含 'Instructions from:' 且路径指向 .eureka/rules；含 <available_skills> 且索引内有探针 skill 与至少一个真实 .eureka/skills skill"
        - "J2：首个请求 tools 含 function.name == 'skill'"
        - "J3：存在 role==tool 结果消息，内容含 <skill_content 与唯一 marker，且同请求 assistant tool_calls 名为 skill"
        - "红先证两跑：对真实捕获体做确定性变异（去 system / 去 tools / 去 tool 结果 / 抹 marker），期望 AssertionError；真实体 GREEN"
      evidence: ["selfcheck.json", "capture.json", "red_first.json", "phases.jsonl"]
      pass_criteria:
        - "selfcheck.json.ok == true"
        - "capture.json.request_count >= 2（首轮 tool_call + 次轮带 tool 结果）"
        - "case_result.json.checks.J1.has_system == true 且 instructions_from_eureka_rules == true 且 available_skills_block == true 且 probe_skill_in_index == true 且 real_skill_in_index == true"
        - "case_result.json.checks.J2.skill_tool_present == true"
        - "case_result.json.checks.J3.tool_role_present == true 且 skill_content_present == true 且 probe_marker_in_result == true 且 skill_call_name == true"
        - "red_first.json：RED 条数 >= 1 且每条 ok==true 且 error_type==AssertionError；GREEN 条数 >= 1 且全 ok"
    P3:
      steps:
        - "证据目录 run-scoped 唯一（<evidence_root>/<case-id>/），无跨 run 覆盖"
        - "写代码级墙实际值 step/case/whole/stall/actual_elapsed/overrun/approved_exception"
        - "精确清理：按本探针 PID 树停 shard（pool.shutdown）；不按名、不树杀他路、不碰共享核/桥/他人实例"
        - "落 orphans/resources 收尾读数"
      evidence: ["time_wall.json", "resources.json", "orphans.json", "phases.jsonl"]
      pass_criteria:
        - "time_wall.json.wall_violation == false 且 wall_actual <= wall_limit 且 wall_limit <= 120 且 stall_s == 30"
        - "orphans.json.orphans == []"
        - "resources.json.avail_mb_min >= 6144 且 adapter_rss_mb_max < 1024 且 child_rss_mb_max < 1024"
        - "phases.jsonl 含 P0/P1/P2/P3 四阶段记录"
  evidence:
    preflight.json: {phase: "P0", purpose: "适配器资源门/前置门"}
    selfcheck.json: {phase: "P2", purpose: "探针前置门 + 器械自检（观测发生性）"}
    capture.json: {phase: "P2", purpose: "核发往 provider 的请求体脱敏摘要（J1/J2/J3 证据面）"}
    probe_summary.json: {phase: "P1", purpose: "探针全过程摘要（drive/preflight/resources 明细）"}
    red_first.json: {phase: "P2", purpose: "红先证 RED/GREEN 两跑"}
    progress.txt: {phase: "P1", purpose: "心跳与逐动作进度"}
    stdout.log: {phase: "P1", purpose: "探针标准输出"}
    stderr.log: {phase: "P1", purpose: "探针错误输出"}
    phases.jsonl: {phase: "P3", purpose: "P0–P3 阶段账本"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值"}
    resources.json: {phase: "P3", purpose: "RSS/avail 读数序列"}
    orphans.json: {phase: "P3", purpose: "清理后孤儿清单"}
    cmd.json: {phase: "P0", purpose: "适配器实际命令与 rc"}
```

---

## 判据口径（与探针实现一致）

- **J1 system 注入**：核 `prompt_assembly.build_system_text` 产出的 system 只进模型请求、不落 durable/`/message` 投影。
  `Instructions from:` 的绝对路径必须落在 `.eureka/rules/`；`<available_skills>` 至少同时含探针 skill
  （来自 `EUREKA_SKILLS_DIRS` 的临时目录）与一个真实 `.eureka/skills` 下 skill。
- **J2 工具可见**：`tools` 由 `builtin_tools.TOOL_SPECS` 全量提供（V5=A 默认给工具，除非纯空白文本）；
  必须含 `skill`。
- **J3 工具真实执行**：fake 首轮返回 `skill` tool_call（name=探针 skill）；执行面 `dispatch_tool('skill', …)`
  经 `builtin_tools._run_skill` 读临时目录 `SKILL.md`，返回 `<skill_content>` + marker；执行面把结果作为
  `role=="tool"` 追加进下一轮请求；fake 见 tool 后返回终态文本，回合 terminal。

## 与真实 provider 的边界（诚实声明）

本 recipe 使用**确定性 fake 上游**：它验证「核是否把 rules/skill 装配进请求 + 是否把 skill 工具交给模型 +
模型调用 skill 时核是否真实执行并回传」。它**不**验证真实模型的规则遵守 / 工具选择行为——那属模型行为层，
非核缺陷；若换真实 `deepseek-flash` 而模型不配合调用 skill，应判 `UNDECIDABLE`（模型行为），不判核 FAIL。
