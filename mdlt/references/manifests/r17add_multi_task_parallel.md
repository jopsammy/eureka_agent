# manifest · r17add_multi_task_parallel v1.0.0

```yaml
manifest:
  recipe_id: "r17add_multi_task_parallel"
  version: "1.1.0"
  applies_to: "N 个并行 task tool_calls（默认 3，F6 用 6）的调度验收：tool.call 先写/全出现、tool.result 真实齐全、最终 session.terminal、DOM 无 stuck running、添加会话可用；核真值 + DOM 双证据"
  phases:
    P0:
      steps:
        - "目标身份：kernel LISTEN owner == /api/health.pid；bridge /healthz kernelChannel=up 且 kernelBaseUrl 端口一致（B-101）"
        - "route 含 /agents、madokaEnabled=true；provider/model 三级绑定（deepseek-flash）"
        - "输入口：textarea 存在可用；「添加会话」按钮存在且 enabled（上轮 stuck running 的直接前置）"
        - "资源门：avail>=6144MB 且 RSS<1024MB；面板可开"
        - "任一项不成立 -> BLOCKED，不注入"
      evidence: ["preflight.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.ok == true"
        - "checks 十项全 true（含 textarea_present/textarea_enabled）"
    P1:
      steps:
        - "确保集群面板打开（真实指针点 [data-cluster-tree-trigger]）"
        - "真实指针点「添加会话」新建会话（F.new_session）"
        - "原生 setter + Enter 注入唯一 nonce 提示词：要求 3 个并发 task 调用 + root bash ping -n 5"
        - "回读 textarea 清空；kernel_latest_session(t_send-1500) 解析 root kernel"
        - "等待 session.terminal（预算 <=85s；root 等 3 个 ping -n 8 子任务 + 自身 ping -n 5）"
      evidence: ["progress.txt", "selfcheck.json", "phases.jsonl"]
      pass_criteria:
        - "injection.ok == true 且 textarea 回读清空"
        - "root kernel 已解析（kernel_session_resolved == true）"
    P2:
      steps:
        - "核真值事件：tool.call(name=task) 计数与 seq；tool.result(name=task) 计数与 seq"
        - "按 tool_call_id 配对：每个 task call 都有 result（ok 可 true/false，不得缺）"
        - "顺序：call.seq < result.seq（逐对）且 max(call.seq) < min(result.seq)（同批先写）"
        - "最终 session.terminal 存在（reason 不限）"
        - "DOM：terminal 后等待 8s 让渲染收敛，读所有节点 state；不得有任何 running"
        - "DOM：「添加会话」按钮 enabled == true（上轮 stuck running 的可见后果）"
        - "四值：注入失败/前置不过 -> BLOCKED；terminal 窗口内未出现 -> UNDECIDABLE；自检成立且某环不满足 -> FAIL；全满足 -> PASS"
      evidence: ["result.json", "selfcheck.json", "multi_task.json"]
      pass_criteria:
        - "checks.task_calls_ge_n == true 且 checks.task_results_ge_n == true（n = --children，默认 3；F6 用 6）"
        - "checks.every_call_has_result == true 且 checks.call_before_result == true"
        - "checks.batch_first == true 且 checks.session_terminal == true"
        - "checks.no_dom_node_running == true 且 checks.add_button_enabled == true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
    P3:
      steps:
        - "证据目录 run-scoped 唯一"
        - "写代码级墙实际值：step<=30 / case<=120 / whole<=300 / stall==30"
        - "只读运行：不 spawn 栈进程；不按名/端口杀"
        - "残差：child task 的 ok=false 可接受（不要求 3/3 成功），但必须真实落 result"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall：step<=30 且 case<=120 且 stall==30 且实际耗时 <= case_s"
        - "orphans.json.orphans == []"
        - "phases.jsonl 含 P0/P1/P2/P3（早停须在 result.reason 说明）"
  evidence:
    preflight.json: {phase: "P0", purpose: "前置门（端口/核桥/路由/provider/输入口/资源）"}
    result.json: {phase: "P2", purpose: "四值 + 事件序列 + DOM 状态 + checks"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（事件数/terminal/DOM/按钮）"}
    multi_task.json: {phase: "P2", purpose: "事件尾部与判定载荷"}
    phases.jsonl: {phase: "P3", purpose: "P0-P3 阶段账本"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值"}
    orphans.json: {phase: "P3", purpose: "清理后孤儿清单"}
    resources.json: {phase: "P3", purpose: "RSS / avail 读数"}
    progress.txt: {phase: "P1", purpose: "逐动作进度"}
```
