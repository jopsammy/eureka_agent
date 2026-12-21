# manifest · ui_stop_idempotent_double v0.0.0

```yaml
manifest:
  recipe_id: "ui_stop_idempotent_double"
  version: "0.0.0"
  applies_to: "真实 dev UI 输入栏终止按钮幂等（症状①④）：注入长跑任务产生真实 run -> composer pause 出现 -> 连点 pause 2 次 -> 硬判据核 session.terminal 恰 1 + root TerminalRecord 恰 1 + DOM 终态 flip 恰一次。DOM .click() 仅作独立对照 case，不构成用户路径 PASS"
  phases:
    P0:
      steps:
        - "前置门：被测实例身份（runtime_ports* + 本实例 offset 的 vite/cdp/api 口）、CDP 可连、核 healthz 200、桥 healthz kernelChannel=up 且 kernelBaseUrl 端口匹配、provider deepseek-flash 绑定、eureka 态、输入口存在、avail>=6144、rss<2048"
        - "复核实例归属：只连本实例端口，不连 baseline 9333、不连他路；不重启共享核/桥"
        - "只读纪律：不写产品/核/桥/public；只读证据；不按进程名清场"
        - "任一不成立 -> BLOCKED(<reason>)，不注入、不判产品红绿（尤其 cdp/vite 不可用 = BLOCKED(no_live_dev_ui)）"
      evidence: ["preflight.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.ok == true 且 missing == []"
        - "preflight.json.cdp_reachable == true 且 preflight.json.provider.model_id 含 deepseek-flash"
        - "preflight.json.avail_mb >= 6144 且 rss_mb < 2048"
    P1:
      steps:
        - "新建会话；注入唯一 nonce 长跑提示词（如 ping -n 30 127.0.0.1），原生 setter + Enter；回读 composer"
        - "等待 composer pause（snap().pause.present 且 enabled != false，<=20s 每 0.2s 读回）"
        - "解析本轮 kernel 会话（核真值 DB，非 DOM）"
        - "连点臂：对同一 pause 控件做两次真实指针 click（间隔 <=800ms），记录 t_first/t_second；pointer_mode=real|dom 分字段"
        - "同目标双触发约束：pointer-mode=both 不允许；real/dom 拆两个 case id"
      evidence: ["progress.txt", "phases.jsonl", "stdout.log", "stderr.log"]
      pass_criteria:
        - "injection_verified == true 且 pause_seen == true"
        - "real 臂：two_click.trusted.n == 2；每次 hit.inAnchor == true"
        - "dom 臂：counts_for_user_path == false（仅 OBSERVED_ONLY）"
      failure_classification:
        - "注入后解析不到 kernel 会话/user_msgs 未落 -> UNDECIDABLE(injection_not_verified)"
        - "pause 未出现且无进展 -> UNDECIDABLE(model_not_started)"
        - "trusted 事件 < 2 -> UNDECIDABLE(pointer_trusted_evidence_missing)"
    P2:
      steps:
        - "器械自检：pause_seen / kernel_session_resolved / two_click.trusted.n / record_queryable 逐项落 selfcheck.json"
        - "硬判据：核 session.terminal(该 run) 恰 1；root TerminalRecord(该 run/stopKey) 恰 1；DOM pause->send flip 恰一次"
        - "观测值（不作红绿）：/interrupt HTTP 次数（1 或 2，核幂等吸收）；stopSessionCascade 内部次数；**terminal 事件 raw 投递次数**（落 `diagnostics.raw_terminal_events`，仅观测，非产品判据——同一 record 经 cluster/session 双事件派发与多监听会重复投递）"
        - "硬判据计数口径（冻结）：terminal 事件按 (id,state,runId) **去重后** distinct==1；click 用**本场景** actual_click_count==2（每场景开始前 reset 计数，禁止跨轮累计）；DOM flip==1；send-window 另需 run_completed_full_60s==false ∧ time_to_terminal_s<10"
        - "反事实：pause 消失单独不得判停止；自然完成 reason∈{completed} 不得判停止；DOM flip>1 次 = FAIL；raw 投递次数 >1 **不** 判 FAIL（去重后仍是 1 条）"
        - "四值归并：PASS=三项硬判据全满足且自检成立；FAIL=自检成立但任一硬判据不满足；BLOCKED=前置；UNDECIDABLE=自检不成立/观测未发生"
        - "红先证两跑落 red_first.json：RED 期望 AssertionError（变异：把双 record/flip>1 当通过），GREEN 全 ok"
      evidence: ["result.json", "selfcheck.json", "red_first.json", "phases.jsonl"]
      pass_criteria:
        - "selfcheck.observation_occurred == true 且 selfcheck.pause_seen == true"
        - "result.hard.session_terminal_count == 1"
        - "result.hard.root_record_count == 1"
        - "result.hard.dom_flip_count == 1"
        - "result.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "red_first.json：red_ok == true（error_type == AssertionError）且 green_ok == true"
    P3:
      steps:
        - "代码级墙：result.json / time_wall.json 记录 step<=30s、case<=120s、stall=30s、actual_elapsed 与 overrun"
        - "证据目录 run-scoped 唯一；拒绝复用已有 result.json 的目录"
        - "本 case 不自起 dev 栈；仅关闭自身 CDP 连接；禁止按名/端口模糊杀共享核与桥；如起过自管子进程按自身 PID 精确清理"
        - "残差与未做项写入 result.json / README，不得以空值或 PASS 掩盖"
      evidence: ["time_wall.json", "result.json", "phases.jsonl"]
      pass_criteria:
        - "time_wall.step_s <= 30 且 case_s <= 120 且 stall_s == 30"
        - "time_wall.overrun == false（或 approved_exception 非空且有授权引用）"
        - "evidence 目录内 result.json 唯一"
        - "无自管孤儿进程"
  evidence:
    result.json: {phase: "P2", purpose: "四值 + 三项硬判据 + 观测值 + cycles"}
    preflight.json: {phase: "P0", purpose: "前置门 blocking checks 与 verdict"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值与超墙登记"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（观测动作发生性）"}
    red_first.json: {phase: "P2", purpose: "红先证 RED / GREEN 两跑"}
    phases.jsonl: {phase: "P3", purpose: "P0-P3 阶段账本（append-only）"}
    progress.txt: {phase: "P1", purpose: "心跳与逐动作进度（适配器采集）"}
    stdout.log: {phase: "P1", purpose: "脚本标准输出（适配器采集）"}
    stderr.log: {phase: "P1", purpose: "脚本错误输出（适配器采集）"}
```
