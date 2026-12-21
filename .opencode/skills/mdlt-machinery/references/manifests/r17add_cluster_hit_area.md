# manifest · r17add_cluster_hit_area v1.1.0

```yaml
manifest:
  recipe_id: "r17add_cluster_hit_area"
  version: "1.1.0"
  applies_to: "集群树节点命中面积 + 终止四步（F701-a 前端修复后口径）：ownRect 为真实 box（非 0×0）、真实指针四步全 PASS、confirm 后核 session.terminal reason=interrupted；只读 probe 模式保留作形态观测"
  phases:
    P0:
      steps:
        - "目标身份三问：runtime_ports_dev-77.json 的 cdp/vite/api/kernel/bridge 端口 == 实际 LISTEN owner（B-101）；kernel pid 以 /api/health.pid 为准"
        - "GET /api/health == 200 且 healthy/ready；bridge /healthz kernelChannel == up 且 kernelBaseUrl 端口与 LISTEN owner 一致"
        - "route 含 /agents、madokaEnabled == true（真实 UI 读回）"
        - "provider/model 三级绑定，model 固定 deepseek-flash（B-103）"
        - "资源门：avail >= 6144MB 且 RSS < 1024MB"
        - "任一项不成立 -> BLOCKED，不注入、不判产品红绿"
      evidence: ["preflight.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.ok == true"
        - "checks 中 page_url_ok / kernel_healthy / bridge_up / bridge_kernel_matches / provider_model_bound / model_is_deepseek_flash / textarea_present / textarea_enabled / eureka_state / avail_ge_6144 / rss_lt_1024 全为 true"
    P1:
      steps:
        - "打开集群面板（真实指针点 [data-cluster-tree-trigger]；已开则复用）"
        - "gate 轮询：root 存在 + 非 root busy child >= 1 且该 child 在核侧未终态（DOM busy 可能滞后，须第二证据源）"
        - "选定 target（--target 指定或最后一个 live busy child）；记录 ownRect / hit.inAnchor / trusted 事件"
        - "四步真实指针：step1 节点点击 -> step2 [data-cluster-action=terminate] 点击 -> step3 modal open -> step4 confirm 点击"
        - "每步动作后立即读回；任一步缺失即早停，按四值归并（未进入 = BLOCKED/UNDECIDABLE，不写产品红）"
      evidence: ["progress.txt", "selfcheck.json", "phases.jsonl"]
      pass_criteria:
        - "gate.reached == true"
        - "target ownRect 的 w>0 或 h>0（真实 box）"
        - "target hit.inAnchor == true"
        - "step1/step2/step4 verdict == PASS 且 step3 modal.open == true"
        - "step1 pointer_mode == real_pointer 且 trusted.n >= 1"
    P2:
      steps:
        - "器械自检：真实指针 trusted 事件 >0（无 trusted -> UNDECIDABLE），ownRect 可读"
        - "t_decide = confirm 的页面时钟（performance.timeOrigin+performance.now）"
        - "目标 child 核 truth DB session.terminal：reason 必须为 interrupted，且 interrupt_id 保留（V2 字段）"
        - "终态时序：terminal.appended_at_ms >= t_decide-1500（不得早于点击）"
        - "四值归并：ownRect=0 -> FAIL(own_rect_zero_after_fix)；hit 不在锚点 -> FAIL；四步缺 -> BLOCKED；非真实指针 -> UNDECIDABLE；全满足 -> PASS"
        - "DOM 对照：本 case 为破坏性流程，不跑 DOM 臂；DOM 结果若存在只能 OBSERVED_ONLY"
      evidence: ["result.json", "hit_area.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "selfcheck.json.observation_occurred == true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "PASS 时 result.json.basis == \"real_pointer\" 且 checks 六项全 true"
        - "PASS 时 kernel_terminal.terminal.reason == \"interrupted\" 且 interrupt_id 非空"
        - "red_first.json：RED >= 1（error_type=AssertionError）且 GREEN >= 1 全 ok"
    P3:
      steps:
        - "证据目录 run-scoped 唯一（r17add_lib.require_clean_out_dir）"
        - "写代码级墙实际值：step<=30 / case<=120 / whole<=300 / stall==30"
        - "只读运行：无 spawn 的栈进程需清理；不得停共享核/桥、不得碰他路实例"
        - "残差登记：ownRect 形态（真实 box）与四步时序（t_decide → kernel terminal → DOM terminal）逐项落盘"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s<=30 且 case_s<=120 且 stall_s==30 且实际耗时 <= case_s"
        - "orphans.json.orphans == []"
        - "phases.jsonl 含 P0/P1/P2/P3（早停时须在 result.reason 说明）"
  evidence:
    preflight.json: {phase: "P0", purpose: "前置门（端口/核桥/路由/provider/输入口/资源）"}
    result.json: {phase: "P2", purpose: "四值 + 四步 + ownRect/hit + kernel interrupted"}
    hit_area.json: {phase: "P2", purpose: "逐节点 ownRect/hit 与四步判定载荷"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（trusted / ownRect / modal / terminal）"}
    red_first.json: {phase: "P2", purpose: "RED/GREEN 两跑"}
    phases.jsonl: {phase: "P3", purpose: "P0-P3 阶段账本"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值"}
    orphans.json: {phase: "P3", purpose: "清理后孤儿清单"}
    resources.json: {phase: "P3", purpose: "RSS / avail 读数"}
    progress.txt: {phase: "P1", purpose: "逐动作进度"}
```
