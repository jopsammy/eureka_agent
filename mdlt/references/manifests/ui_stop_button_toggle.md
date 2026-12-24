# manifest · ui_stop_button_toggle v0.0.0

```yaml
manifest:
  recipe_id: "ui_stop_button_toggle"
  version: "0.0.0"
  applies_to: "真实 dev UI 输入栏按钮三态（症状③）：发送后按钮即时出现 send->pause；stop 点击进入 stopping；终态 fact 后收回 stopping->send。历史快照 loading 打开但无真实 run 时不得出现 pause。DOM .click() 仅作独立对照 case"
  phases:
    P0:
      steps:
        - "前置门：本实例身份（vite/cdp/api 口）、CDP 可连、核 healthz 200、桥 kernelChannel=up、provider deepseek-flash 绑定、eureka 态、输入口存在、avail>=6144、rss<2048"
        - "只连本实例端口，不连 baseline / 他路；不重启共享核/桥"
        - "只读纪律：不写产品/核/桥/public；不按进程名清场"
        - "任一不成立 -> BLOCKED(<reason>)；cdp/vite 不可用 = BLOCKED(no_live_dev_ui)"
      evidence: ["preflight.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.ok == true 且 missing == []"
        - "preflight.json.cdp_reachable == true 且 provider.model_id 含 deepseek-flash"
        - "preflight.json.avail_mb >= 6144 且 rss_mb < 2048"
    P1:
      steps:
        - "新建会话；注入唯一 nonce 长跑提示词；读回 composer 基线（初始 send 图标）"
        - "发送后即时读回：SVG 锚 svg.lucide-circle-pause 出现（pause），记录 t_send/t_pause"
        - "真实指针点击 pause -> 读回 stopping 态（buttonMode=stopping / 停止中视觉，按冻结口径：本轮 InputbarCore 不改，isLoading 延续 CirclePause）"
        - "等待终态 fact 到达 -> 读回 svg.lucide-send 回落（send）"
        - "快照对照臂：loadAgentSessionMessagesThunk 打开历史快照（loading=true，非真实 run）-> 断言不出现 pause"
      evidence: ["progress.txt", "phases.jsonl", "stdout.log", "stderr.log"]
      pass_criteria:
        - "toggle.send_to_pause == true 且 toggle.pause_to_stopping == true 且 toggle.stopping_to_send == true"
        - "snapshot_arm.pause_present == false（历史快照不得点亮停止键）"
        - "real 臂 trusted.n >= 1 且 hit.inAnchor == true"
      failure_classification:
        - "发送后 pause 未出现且已有 token/tool 进展 -> FAIL(send_to_pause_missing)"
        - "发送后 pause 未出现且无进展 -> UNDECIDABLE(model_not_started)"
        - "快照臂出现 pause -> FAIL(snapshot_false_positive)"
        - "trusted 事件为 0 -> UNDECIDABLE(pointer_trusted_evidence_missing)"
    P2:
      steps:
        - "器械自检：三态读回点（DOM 锚命中数>0）、trusted.n、snapshot loading 观测点逐项落 selfcheck.json"
        - "硬判据：三态各自成立 + 快照臂 pause 缺席"
        - "四值归并：PASS=三态+快照臂全满足且自检成立；FAIL=自检成立但任一不满足；BLOCKED=前置；UNDECIDABLE=自检不成立/观测未发生"
        - "红先证两跑落 red_first.json：RED 期望 AssertionError（变异：send 后不等 pause 直接判通过 / 快照误显当通过），GREEN 全 ok"
      evidence: ["result.json", "selfcheck.json", "red_first.json", "phases.jsonl"]
      pass_criteria:
        - "selfcheck.observation_occurred == true 且 selfcheck.dom_anchor_hits > 0"
        - "result.hard.send_to_pause == true 且 pause_to_stopping == true 且 stopping_to_send == true"
        - "result.hard.snapshot_pause_present == false"
        - "result.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "red_first.json：red_ok == true（error_type == AssertionError）且 green_ok == true"
    P3:
      steps:
        - "代码级墙：step<=30s、case<=120s、stall=30s、actual_elapsed 与 overrun 落 result.json / time_wall.json"
        - "证据目录 run-scoped 唯一；拒绝复用"
        - "不自起 dev 栈；仅关闭自身 CDP 连接；禁止按名/端口模糊杀共享核与桥；自管子进程按自身 PID 精确清理"
        - "残差写入 result.json / README，不得掩盖"
      evidence: ["time_wall.json", "result.json", "phases.jsonl"]
      pass_criteria:
        - "time_wall.step_s <= 30 且 case_s <= 120 且 stall_s == 30"
        - "time_wall.overrun == false（或有授权引用）"
        - "evidence 目录内 result.json 唯一"
        - "无自管孤儿进程"
  evidence:
    result.json: {phase: "P2", purpose: "四值 + 三态硬判据 + 快照臂"}
    preflight.json: {phase: "P0", purpose: "前置门 blocking checks 与 verdict"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值与超墙登记"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（DOM 锚命中 / 观测发生性）"}
    red_first.json: {phase: "P2", purpose: "红先证 RED / GREEN 两跑"}
    phases.jsonl: {phase: "P3", purpose: "P0-P3 阶段账本（append-only）"}
    progress.txt: {phase: "P1", purpose: "心跳与逐动作进度（适配器采集）"}
    stdout.log: {phase: "P1", purpose: "脚本标准输出（适配器采集）"}
    stderr.log: {phase: "P1", purpose: "脚本错误输出（适配器采集）"}
```
