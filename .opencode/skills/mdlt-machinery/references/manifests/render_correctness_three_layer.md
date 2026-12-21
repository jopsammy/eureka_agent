# manifest · render_correctness_three_layer v1.0.0

```yaml
manifest:
  recipe_id: "render_correctness_three_layer"
  version: "1.0.0"
  applies_to: "以核真值为标准尺，对会话渲染正确性做核 DB -> store -> DOM 三层对账（主会话视图与子会话下钻）"
  phases:
    P0:
      steps:
        - "目标身份：kernel_instance.json pid/actualPort == LISTEN owner == bridge kernelBaseUrl 端口（B-101）"
        - "端口四源对账：runtime_ports / 渲染层 apiServerActualPort / 主进程 getStatus / 实际 LISTEN owner（B-88）"
        - "GET /health 与 /v1/agents 均 200；记录 eureka agent 的 model 非空（B-103）"
        - "eureka 状态与路由：#/agents 由真实 UI 动作达成并回读（可复用已开实例，但须读回而非假设）"
        - "输入口与资源门：textarea>0、send enabled>0、无 error toast；free_mb>=6144、probe_rss_mb<1024"
        - "记录目标会话 id（主会话或子会话）并确认核 DB 可只读打开（sqlite mode=ro）"
      evidence: ["preflight.json", "selfcheck.json", "cmd.json", "progress.txt", "resources.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\" 且六项 check（target_identity/port_reconcile/agent_api/route_agents/provider_model_input/resource）全 true"
        - "route.hash 包含 \"/agents\" 且 settings.madokaEnabled == true"
        - "sqlite 只读连接成功且 SELECT count(*) FROM part WHERE session_id=? >= 1"
        - "资源：free_mb >= 6144 且 probe_rss_mb < 1024"
        - 投影缺失（`runtime_ports*.json` 的 null）记 `source_missing`，二源一致即可通过；仅明确冲突判 fail（同 runbook §P0 · `port_reconcile`）。
    P1:
      steps:
        - "bring_to_front；导航到目标会话（主会话列表点选，或从委派区下钻子会话）"
        - "等消息容器 #messages 挂载；对虚拟化/分页长会话按需真实滚轮上滚（有界 <=30 轮）以加载历史（B-3）"
        - "每步动作后立即读回：DOM 消息锚点数、store.messages 长度、核 DB 行数；无变化即早停（B-86）"
        - "记录页面 reload/导航发生性（performance.timeOrigin 变化）与 DOM 锚点命中数，作为器械自检输入"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "DOM 锚点命中数 > 0（[id^=\"message-\"]:not([id^=\"message-group-\"])）"
        - "store.messages（或等价 slice）长度 >= 1 且与 DOM 命中数同阶（差值可解释）"
        - "step_timeout 计数 == 0；滚动轮数 <= 30"
        - "progress.txt 行数 >= 3 且每行含时间戳与 elapsed"
    P2:
      steps:
        - "L0 核真值：sqlite 按 ORDER BY rowid 取目标会话消息与块；要求 data.time.completed 存在且 finish ∈ {stop,length,tool-calls,content-filter}"
        - "L1 store：window.store.getState() 取同一会话的消息/块序列"
        - "L2 DOM：#messages -> [id^=\"message-\"]:not([id^=\"message-group-\"]) -> .message-content-container > .block-wrapper"
        - "六族断言：A1 完整性（三层计数/集合相等）/ A2 顺序（rowid 与 DOM y 序单调一致）/ A3 正确性（归一化文本逐条相等）/ A4 无重复（id 集合无重复）/ A5 二重渲染（同一消息无重复 block-wrapper）/ A6 尾部阶段（末条消息阶段与核侧一致）"
        - "FAIL 项必须带差分归因（缺失层 = 核 / store / DOM），不得只报红"
        - "器械自检 + 红先证两跑（RED 期望 AssertionError、GREEN 通过）落盘"
      evidence: ["result.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "A1-A6 六族断言全部 true（每族在 result.json.checks 有独立布尔）"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "selfcheck.json.ok == true 且 {dom_anchor_hits>0, db_rows>0} 均成立"
        - "任一族为 false 时 result.json.attribution ∈ {core, store, dom, unknown} 且非空"
        - "red_first.json：RED >= 1 且 error_type == \"AssertionError\"；GREEN >= 1 且全 ok == true"
        - "子会话下钻样本：parent_id 与下钻对象一致（session.parent_id == 目标父会话）"
    P3:
      steps:
        - "三层计数对账：核 DB 块数 / store 块数 / DOM block-wrapper 数（允许已归因的窗口化差异）"
        - "确认证据目录 run-scoped 唯一；无跨 run 覆盖"
        - "写 time_wall 实际值（step/case/whole/stall/actual_elapsed/overrun/approved_exception）"
        - "精确清理：按本实例 PID / 端口 owner；不按名、不树杀、不碰共享核与桥（B-87）"
        - "落 orphans.json / resources.json 收尾读数"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s <= 30 且 case_s <= 120 且 whole_s <= 300 且 stall_s == 30 且 actual_elapsed <= case_s"
        - "orphans.json.orphans == []"
        - "三层计数差全部在 result.json.window_attribution 中有归因条目"
        - "phases.jsonl 四行齐且 t1 >= t0"
        - "清理后本实例端口 owner 为空或属本实例记录集"
  evidence:
    result.json: {phase: "P2", purpose: "六族断言 / 差分归因 / 四值"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值"}
    preflight.json: {phase: "P0", purpose: "前置门六项机判"}
    cmd.json: {phase: "P0", purpose: "适配器实际命令与 rc（不作四值）"}
    stdout.log: {phase: "P1", purpose: "脚本标准输出"}
    stderr.log: {phase: "P1", purpose: "脚本错误输出"}
    progress.txt: {phase: "P1", purpose: "心跳与逐动作进度"}
    resources.json: {phase: "P3", purpose: "RSS / avail 读数"}
    orphans.json: {phase: "P3", purpose: "清理后孤儿清单"}
    phases.jsonl: {phase: "P3", purpose: "P0–P3 阶段账本"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（DOM/DB/reload）"}
    red_first.json: {phase: "P2", purpose: "红先证两跑"}
```
