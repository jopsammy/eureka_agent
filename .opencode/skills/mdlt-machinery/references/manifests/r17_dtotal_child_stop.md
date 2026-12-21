# manifest · r17_dtotal_child_stop v1.0.0

```yaml
manifest:
  recipe_id: "r17_dtotal_child_stop"
  version: "1.0.0"
  applies_to: "真实 dev 栈上集群子节点 terminate 的 D_total 测量（confirm 点击 -> 目标 child 终态 DOM）；单臂 child-stop，不混 root-stop"
  phases:
    P0:
      steps:
        - "目标身份三问：核 pid/实际 LISTEN 口 == 栈投影端口 == bridge kernelBaseUrl 端口（B-101）"
        - "端口族对账：runtime_ports_dev-<N>.json / 渲染层 / 主进程 / LISTEN owner（B-88）"
        - "核 /api/health == 200；bridge /healthz kernelChannel == up；agent API 可达"
        - "eureka 态：route 含 #/agents 且 madokaEnabled == true（真实 UI 读回）"
        - "provider/model 三级绑定：seed -> 运行期 agent.model 非空 -> probe（B-103）；model 固定 deepseek-flash"
        - "lease 前置：隔离核由带 EUREKA_LEASE_TTL_MS=180000 的 guardian spawn；开跑后 /aep/leases max_ttl_ms > 30000 为通过（否则 BLOCKED(lease_window_absent)）"
        - "输入口：可见 textarea>0、send enabled>0、无 error toast；记录 free_mb 与 probe_rss_mb"
        - "任一项不成立 -> BLOCKED，不注入、不判产品红绿"
      evidence: ["preflight.json", "selfcheck.json", "cmd.json", "progress.txt", "resources.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == PASS"
        - "target_identity / port_reconcile / agent_api / route_agents / provider_model_input / resource 六键全 true"
        - "lease_window_ttl_ms > 30000（实测，不采信自述）"
        - "free_mb >= 6144 且 probe_rss_mb < 1024"
    P1:
      steps:
        - "注入唯一 nonce 树提示词；回读 textarea 清空 + 核 DB user part 可检索"
        - "轮询 gate：node_count>=4 且 root_busy 且 busy_n>=1；整树构建窗口 <=100s"
        - "目标选择：排除 root，取仍 running/busy/writing 的子节点；记录 busy_candidates 与 target"
        - "四步流程逐项 live 可见：(a) 目标节点点击（选中）-> (b) [data-cluster-action=terminate] 点击 -> (c) terminateModalOpen==true -> (d) [data-terminate-confirm=true] 点击"
        - "每一步动作后立即读回；任一步缺失即早停并记 step_timeout（B-86）"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "inject_readback == true 且 kernel_user_needle >= 1"
        - "gate.reached == true 且 gate.node_count >= 4 且 root_busy == true"
        - "flow.node_click == true 且 flow.terminate_click == true 且 flow.modal_open == true 且 flow.confirm_click == true"
        - "step_timeout 计数 == 0"
    P2:
      steps:
        - "器械自检：观测动作发生性 >=1 类（注入回读 / DOM 锚点命中 / 核侧可检索 / 端口 owner）"
        - "t_decide = confirm 点击时刻（页面 performance.timeOrigin+now，非渲染代理）"
        - "t_ui = 目标 child 终态 DOM flip（watch_id = target，不接受 root flip 替代）"
        - "D_total = t_ui - t_decide；A_main = t_main - t_decide；B_render = t_ui - t_main；identity |D_total-(A_main+B_render)| <= 2ms"
        - "target session.terminal count == 1（核 truth DB，目标作用域，不查 root 作用域）"
        - "C2 默认 ON（产品默认，不注入 C0 覆盖）；D_commit / D_DOM 有则记录、无则 null，不伪造 0"
        - "四值归并：前置/流程缺失 -> BLOCKED；自检不成立 -> UNDECIDABLE；逐环全满足 -> PASS；自检成立且某环不满足 -> FAIL"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过，落 red_first.json"
      evidence: ["result.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "selfcheck.ok == true 且 observation_occurred == true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "flow 四步全 true 且 t_decide == confirm.decide"
        - "target_terminal_count == 1 且 identity.ok == true 且 D_total 为有限数值"
        - "red_first.json：RED >=1 且 error_type == AssertionError；GREEN >=1 且全 ok == true"
    P3:
      steps:
        - "n>=21 valid 判定：valid = 四步齐 + target terminal==1 + t_decide/t_ui 有限 + identity 成立；invalid 不计分母、不重试同号"
        - "统计 D_total n/min/p50/p95/max；<300ms 判定（p50 与 p95 均判，不四舍五入掩盖）"
        - "同栈同树串行；树状态耗尽时重置树并文档化树型一致性（node/label/busy 区间）"
        - "确认证据目录 run-scoped 唯一（<evidence-dir>/<case-id>/）"
        - "写代码级墙实际值：step<=30 / case<=120 / whole<=300 / stall==30"
        - "精确清理：按本实例 PID/端口 owner；不按名、不碰共享核桥、不碰 offset-59"
        - "落 orphans.json / resources.json 收尾读数"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "valid_n >= 21"
        - "time_wall：step_s<=30 且 case_s<=120 且 whole_s<=300 且 stall_s==30"
        - "orphans.json.orphans == []"
        - "D_total 统计含 p50/p95 且 <300ms 结论逐字记录（未达即 FAIL，不美化）"
  evidence:
    result.json: {phase: "P2", purpose: "四值 + 四步流程 + D_total/A_main/B_render/identity"}
    preflight.json: {phase: "P0", purpose: "前置门六项 + lease 窗口实测"}
    cmd.json: {phase: "P0", purpose: "适配器实际命令与 rc（不作四值）"}
    stdout.log: {phase: "P1", purpose: "脚本标准输出"}
    stderr.log: {phase: "P1", purpose: "脚本错误输出"}
    progress.txt: {phase: "P1", purpose: "心跳与逐动作进度"}
    resources.json: {phase: "P3", purpose: "RSS / avail 读数序列"}
    orphans.json: {phase: "P3", purpose: "清理后孤儿清单"}
    phases.jsonl: {phase: "P3", purpose: "P0-P3 阶段账本（append-only）"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（观测动作发生性）"}
    red_first.json: {phase: "P2", purpose: "红先证 RED / GREEN 两跑"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值与超墙登记"}
```
