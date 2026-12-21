# manifest · gov_skill_visibility v1.0.0

```yaml
manifest:
  recipe_id: "gov_skill_visibility"
  version: "1.0.0"
  applies_to: "验证 agent 能否经真实 UI 注入拉起治理子代理，并在其会话内加载指定 skill（技能可见性 / 子代理能力面验收）"
  phases:
    P0:
      steps:
        - "目标身份三问：kernel_instance.json 的 pid/actualPort == LISTEN owner == bridge_instance.json.kernelBaseUrl 端口（B-101）"
        - "端口四源对账：runtime_ports_<tag>.json / 渲染层 apiServerActualPort / 主进程 getStatus.config.port / 实际 LISTEN owner（B-88）"
        - "GET /health 与 /v1/agents（带 x-api-key）；/api/health 404 属设计内，仅记录"
        - "读 settings.madokaEnabled 与 route；未开则真实 UI 点击 [data-madoka-switch] span[role=switch] 后回读"
        - "provider/model：apiKey present + eureka agent 存在 + agent.model 非空（B-103）；offset 新 userData 先 provider bootstrap（B-104）"
        - "输入口：可见 textarea>0、send enabled>0、无 error toast；记录 free_mb 与 probe_rss_mb"
        - "逐项 check 落 preflight.json；任一项不过即 BLOCKED 且不注入"
      evidence: ["preflight.json", "selfcheck.json", "cmd.json", "progress.txt", "resources.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\" 且 checks 中 target_identity / port_reconcile / agent_api / route_agents / provider_model_input / resource 六键全为 true"
        - "port_reconcile：runtime_ports_api == renderer_apiServerActualPort == main_getStatus_port == actual_listen_port 且 actual_listen_owners 非空"
        - "agent_api：/health.status == 200 且 /v1/agents.status == 200"
        - "route_agents：route.hash 包含 \"/agents\" 且 settings.madokaEnabled == true"
        - "provider_model_input：apiKey_present == true 且 len(eureka_agents) >= 1 且 all(a.model 非空) 且 textareas_visible > 0 且 send_buttons_enabled > 0 且 toast_error == []"
        - "resource：free_mb >= 6144 且 probe_rss_mb < 1024"
        - 投影缺失（`runtime_ports*.json` 的 null）记 `source_missing`，二源一致即可通过；仅明确冲突判 fail（同 runbook §P0 · `port_reconcile`）。
    P1:
      steps:
        - "bring_to_front 前置窗口；导航 #/agents 并清理 ant-modal 遮挡"
        - "UI 新建会话（『添加会话』）后定位可见输入框"
        - "原生 setter + input 事件写入含唯一 needle 的 prompt，派发 Enter；回读 textarea == prompt（F21-B-72）"
        - "每个 UI 动作后立即读回 DOM/store/DB；10s 内无预期变化记 step_timeout 并早停（B-86）"
        - "按窗口等待子会话：user<=15s / tool<=45s / assistant<=90s；stall 30s 零进展即 STALL（B-3）"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "step inject：{found:true, readback:true}"
        - "step_timeout 计数 == 0"
        - "核 DB needle 命中的 user part 数 >= 1"
        - "progress.txt 行数 >= 3 且每行含时间戳与 elapsed"
    P2:
      steps:
        - "器械自检：观测动作发生性至少一类成立（注入回读 / DOM 锚点命中>0 / 核侧可检索 / 端口 owner 一致）"
        - "逐环记录：注入环 -> 委派环 -> 工具面环，各环 checks 值落盘"
        - "委派环：核 DB session.parent_id == 父会话；目标 subagent_type 各 >= 1"
        - "工具面环：子会话 part.data 中 tool==skill 且 state.input.name == 目标名 且 state.status == completed（B-107）"
        - "红对照：同 agent 传不存在 skill 名，期望 status==error 且文本含 not found"
        - "窗口化：未终态或无观测 -> UNDECIDABLE，不写产品红绿（B-89）"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过，落 red_first.json"
      evidence: ["result.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "selfcheck.json.ok == true 且观测动作发生性至少 1 类为 true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "注入环：checks.inject_readback == true 且 checks.kernel_user_needle == true"
        - "委派环：len(children) == 3 且 agent 集合 == {GN-004, Geass, Homura}"
        - "工具面环：三子会话 skill_name 与期望名逐字相等 且 status == \"completed\""
        - "红对照：control 结果 status == \"error\" 且该 skill 名不在 registry"
        - "red_first.json：RED 条数 >= 1 且每条 error_type == \"AssertionError\"；GREEN 条数 >= 1 且全 ok == true"
    P3:
      steps:
        - "三方对账：核 /health、Cherry 登记簿 agents.db sessions、会话环计数按同一口径比对"
        - "确认证据目录 run-scoped 唯一（<evidence-dir>/<case-id>/），同 run 内无覆盖"
        - "写代码级墙实际值：step/case/whole/stall/actual_elapsed/overrun/approved_exception"
        - "精确清理：按本实例 PID / 端口 owner 终止；不按名、不树杀他路、不碰共享核与桥（B-87）"
        - "落 orphans.json / resources.json 收尾读数并写回账本"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s <= 30 且 case_s <= 120 且 whole_s <= 300 且 stall_s == 30 且 actual_elapsed <= case_s（overrun==true 时 approved_exception 非空）"
        - "orphans.json.orphans == []"
        - "resources.json 末次读数：free_mb >= 6144 且 probe_rss_mb < 1024"
        - "phases.jsonl 含 P0/P1/P2/P3 四行且每行 t1 >= t0"
        - "清理后本实例端口 owner 为空 或 owner PID 属于本实例记录集"
  evidence:
    result.json: {phase: "P2", purpose: "脚本四值 verdict / reason / checks"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值与超墙登记"}
    preflight.json: {phase: "P0", purpose: "前置门六项机判与 verdict"}
    cmd.json: {phase: "P0", purpose: "适配器实际命令与 rc（不作四值）"}
    stdout.log: {phase: "P1", purpose: "脚本标准输出"}
    stderr.log: {phase: "P1", purpose: "脚本错误输出"}
    progress.txt: {phase: "P1", purpose: "心跳与逐动作进度"}
    resources.json: {phase: "P3", purpose: "RSS / avail 读数序列"}
    orphans.json: {phase: "P3", purpose: "清理后孤儿清单"}
    phases.jsonl: {phase: "P3", purpose: "P0–P3 阶段账本（append-only）"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（观测动作发生性）"}
    red_first.json: {phase: "P2", purpose: "红先证 RED / GREEN 两跑"}
```
