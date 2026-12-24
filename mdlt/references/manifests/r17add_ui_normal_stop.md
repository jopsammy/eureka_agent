# manifest · r17add_ui_normal_stop v1.0.0

```yaml
manifest:
  recipe_id: "r17add_ui_normal_stop"
  version: "1.0.0"
  applies_to: "普通 UI（非集群树）停止：新建会话 -> 注入长跑 bash 提示词 -> composer pause 控件出现 -> 真实指针点击 pause -> 读回停止证据；DOM .click() 仅作独立对照 case，不构成用户路径 PASS"
  phases:
    P0:
      steps:
        - "前置门由 r17add_lib.main_envelope -> run_preflight 统一执行（页面 URL / 核 health / 桥 healthz kernelChannel=up 且 kernelBaseUrl 端口匹配 / provider deepseek-flash 绑定 / textarea 存在且可用 / eureka 态 / avail>=6144 / rss<1024）"
        - "复核被测实例身份：端口取 runtime/runtime_ports_dev-77.json（cdp/vite/kernel/bridge），不连 baseline，不连 offset-59"
        - "只读纪律：不写产品 / 核 / 桥 / public；不重启栈；不起子进程"
        - "任一项不成立 -> BLOCKED，不注入、不判产品红绿"
      evidence: ["preflight.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.ok == true 且 missing == []"
        - "preflight.json.provider.model_id 含 deepseek-flash"
        - "preflight.json.avail_mb >= 6144 且 rss_mb < 1024"
    P1:
      steps:
        - "F.new_session 新建会话；记录 selectedSidebar 变化"
        - "注入唯一 nonce 的长跑 bash 提示词（ping -n 30 127.0.0.1），F.type_and_enter 原生 setter + Enter；回读 composer 状态"
        - "F.kernel_latest_session(t_send-1500) 解析本轮 kernel 会话（核 truth DB 为准，非 DOM）"
        - "注入验证：核 user_msgs>0 或 last_event_at_ms>=t_send（<=9s 轮询）"
        - "进度门：assistant_msgs>0 或 tool_calls>0（预算 min(45s, case_wall-55s)）；未达时记录 pre-token 状态"
        - "等待 composer pause：snap().pause.present 且 enabled != false（<=20s，每 0.2s 读回）"
        - "指针臂：L.dual_click(real_selector=svg.lucide-circle-pause, mode=real|dom) —— pointer_mode / real_pointer / dom_click 三字段独立"
        - "pointer-mode=both 在同一停止控件上 = 同目标双触发，直接 BLOCKED(same_target_double_action_refused)；real / dom 必须拆成两个 case id"
      evidence: ["progress.txt", "phases.jsonl", "stdout.log", "stderr.log"]
      pass_criteria:
        - "injection.ok == true 且 injection_verified == true"
        - "streaming.pause_seen == true"
        - "real 臂：real_pointer.trusted.n >= 1 且 hit.inAnchor == true；ownRect 与 hit 原文落盘"
        - "dom 臂：dom_click.path_class == contrast_not_user_path 且 counts_for_user_path == false"
      failure_classification:
        - "注入后仍解析不到 kernel 会话 / user_msgs 未落 -> UNDECIDABLE(injection_not_verified)"
        - "pause 未出现且已有 assistant/tool 进展 -> FAIL(streaming_not_observed)"
        - "pause 未出现且无任何进展 -> UNDECIDABLE(model_not_started)"
        - "trusted 事件为 0 -> UNDECIDABLE(pointer_trusted_evidence_missing)"
    P2:
      steps:
        - "器械自检：pause_seen / kernel_session_resolved / injection_verified / trusted_n / abort_observed 逐项落 selfcheck.json"
        - "停止证据（逐项记录，不合并）：核 session.terminal 在点击后追加且 interrupt_id 非空或 reason 不属于 {空, completed}；pause 消失；bodyLen 尾部稳定"
        - "反事实判据：pause 消失单独不得判停止；自然完成 reason=completed 不得判停止；pre-token 窗口中止不可靠 -> UNDECIDABLE"
        - "DOM 对照：dom_click 只按自身字段判，PASS 也只能归 OBSERVED_ONLY"
        - "四值归并：BLOCKED=前置/同目标双触发；UNDECIDABLE=自检不成立或观测未发生；PASS=真实指针 + 核 abort 证据；FAIL=自检成立但停止未生效"
        - "红先证两跑落 red_first.json：RED 期望 AssertionError，GREEN 全 ok"
      evidence: ["result.json", "selfcheck.json", "red_first.json", "phases.jsonl"]
      pass_criteria:
        - "selfcheck.observation_occurred == true 且 selfcheck.pause_seen == true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE, OBSERVED_ONLY}"
        - "verdict == PASS 时 basis == real_pointer；且 cycles[-1].stop_effect.abort == true"
        - "verdict == PASS 时 cycles[-1].real_pointer_evidence.trusted.n >= 1"
        - "verdict == OBSERVED_ONLY 仅出现在 pointer_mode=dom 的独立 case"
        - "red_first.json：red_ok == true（每条 error_type == AssertionError）且 green_ok == true"
    P3:
      steps:
        - "代码级墙：result.json / time_wall.json 记录 step<=30s、case<=120s、stall=30s、actual_elapsed 与 overrun"
        - "证据目录 run-scoped 唯一（<evidence-dir>/<case-id>/）；require_clean_out_dir 拒绝复用已有 result.json 的目录"
        - "本 case 不 spawn 进程、不重启栈：无自管 PID 树；仅关闭 CDP 连接；禁止按名/端口模糊杀共享核与桥"
        - "残差与未做项写入 result.json / README，不得以空值或 PASS 掩盖"
      evidence: ["time_wall.json", "result.json", "phases.jsonl"]
      pass_criteria:
        - "time_wall.step_s <= 30 且 case_s <= 120 且 stall_s == 30"
        - "time_wall.overrun == false（或 approved_exception 非空且有授权引用）"
        - "evidence 目录内 result.json 唯一（同 run 未被覆盖）"
        - "无自管孤儿进程"
  evidence:
    result.json: {phase: "P2", purpose: "四值 + 指针分字段 + 停止证据 + cycles"}
    preflight.json: {phase: "P0", purpose: "前置门 blocking checks 与 verdict"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值与超墙登记"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（观测动作发生性）"}
    red_first.json: {phase: "P2", purpose: "红先证 RED / GREEN 两跑"}
    phases.jsonl: {phase: "P3", purpose: "P0-P3 阶段账本（append-only）"}
    progress.txt: {phase: "P1", purpose: "心跳与逐动作进度（适配器采集）"}
    stdout.log: {phase: "P1", purpose: "脚本标准输出（适配器采集）"}
    stderr.log: {phase: "P1", purpose: "脚本错误输出（适配器采集）"}
```
