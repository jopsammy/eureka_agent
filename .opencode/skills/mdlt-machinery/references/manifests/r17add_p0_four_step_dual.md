# manifest · r17add_p0_four_step_dual v1.0.0

> Status: **registered in manifest form only**. `recipes.yaml` is out of the F701-a
> leaf write surface (frozen by the group lead); until the lead adds the registry
> entry, `--mdlt-gate hard` will report `recipe_unknown` and BLOCK. See the work
> card `evidence/r17_add_r17_01/README.md` for the exact registry line.
>
> Dual-path: `real_pointer` is the only user path; `dom_click` is a contrast arm
> (case verdict cap = OBSERVED_ONLY). `both` is refused for this destructive flow.

```yaml
manifest:
  recipe_id: "r17add_p0_four_step_dual"
  version: "1.0.0"
  applies_to: "真实 dev 栈上集群面板四步 terminate 流程的双路径 MDLT：新建树 -> gate -> 面板 -> 非 root busy child -> 节点点击/terminate/modal/confirm（real trusted pointer 为用户路径，DOM 点击为独立对照）；target child 终态以 DOM + 核 truth DB 双证据收口，root 终态不得替代 child"
  phases:
    P0:
      steps:
        - "P0 preflight 由 r17add_lib.run_preflight 机判：页面 URL / 核 /api/health / bridge /healthz kernelChannel=up / bridge.kernelBaseUrl 端口 / provider 三级绑定 / deepseek-flash / textarea / eureka 态 / avail / rss"
        - "eureka 未开时经真实 UI 点击 [data-madoka-switch] [role=switch] 回读 state=eureka 且 phase=idle"
        - "provider/model 固定 deepseek-flash；不得以 provider 文件兜底判过"
        - "资源门：free_mb >= 6144 且 probe_rss_mb < 1024"
        - "任一项不成立 -> BLOCKED，不注入、不判产品红绿"
      evidence: ["preflight.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.ok == true"
        - "checks.page_url_ok / kernel_healthy / bridge_up / bridge_kernel_matches / provider_model_bound / model_is_deepseek_flash / textarea_present / textarea_enabled / eureka_state 全为 true"
        - "checks.avail_ge_6144 == true 且 checks.rss_lt_1024 == true"
        - "phases.jsonl 含 P0 行且 status ∈ {PASS, BLOCKED}"
    P1:
      steps:
        - "新建会话并注入唯一 nonce 建树提示词（3 个 general 子代理并发 + root bash，复用 r17f_case.build_tree_prompt 写法）"
        - "gate 轮询：node_count >= 2（root + 至少 1 子）且 root 存在且非 root busy child >= 1；gate 预算 = max(20, min(92, case_wall-50)) 秒；gate 窗口截断 -> UNDECIDABLE（未进入四步，不判产品红）"
        - "ensure_panel：[data-cluster-tree-trigger] 打开集群面板"
        - "target 选择：从 gate 快照取非 root、state/activity ∈ {running,busy,writing,working,streaming} 且 data-cluster-terminated != true 的 busy child；记录 busy_at_click"
        - "step1 节点点击（real pointer）：记录 ownRect 与 hit.inAnchor 与 trusted 事件；DOM 对照臂单独 case"
        - "step2 [data-cluster-action=terminate][data-cluster-action-target=<id>] 点击"
        - "step3 modal open 读回 [data-terminate-modal=true]（预算 9s）"
        - "step4 confirm 点击 [data-terminate-confirm=true], [data-terminate-entry=true]"
        - "每步动作后立即读回；t_decide = confirm 的页面时刻（performance.timeOrigin+performance.now()，取 t_page_action/t_action），禁止墙钟"
      evidence: ["selfcheck.json", "phases.jsonl"]
      pass_criteria:
        - "gate.reached == true 且 gate.node_count >= 2 且 gate.root_present == true 且 gate.busy_n >= 1"
        - "target 非 root 且 busy_at_click == true"
        - "flow.step1_ok == true 且 flow.step2_ok == true 且 flow.step3_modal.open == true 且 flow.step4_ok == true"
        - "t_decide 非空且来源为页面时钟（t_decide_source ∈ {page_clock.t_page_action, page_clock.t_action}）"
        - "selfcheck.json.observation_occurred == true"
    P2:
      steps:
        - "器械自检：real 模式 trusted 事件总数 >= 1（无 trusted -> UNDECIDABLE）；DOM/aid 锚点命中 / 注入核侧可检索 / 终态观测任一成立"
        - "逐臂 verdict 分字段记录：pointer_mode / real_pointer / dom_click / arms / basis / ownRect / hit / trusted"
        - "终态双证据（target 作用域）：DOM data-cluster-terminated=true 或 detail termination；核 truth DB kernel_terminal(kid).terminal.appended_at_ms >= t_decide-1500"
        - "root 终态不得替代 child 终态；kid 由 cherry_row(target) 取得，缺失即 UNDECIDABLE(kernel_mapping_missing)"
        - "四值归并：前置不满足 -> BLOCKED；自检不成立/窗口未观测 -> UNDECIDABLE；四步+双证据齐全 -> PASS；自检成立且某环不满足 -> FAIL"
        - "DOM 对照 case：--pointer-mode dom 的 case verdict 只能 OBSERVED_ONLY"
        - "红先证（静态契约）：RED = DOM-only 不得成为 case PASS（期望 AssertionError）；GREEN = real PASS / DOM OBSERVED_ONLY / same-target guard 生效"
      evidence: ["result.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE, OBSERVED_ONLY}"
        - "PASS 时 result.json.basis == \"real_pointer\"；OBSERVED_ONLY 仅出现在 dom 模式"
        - "PASS 时 flow 四步全 true 且 t_decide 为页面时钟且 termination.dom_terminated == true 且 termination.kernel_terminal_after_decide == true"
        - "PASS 时 target_mapping.kernel 非空且 kernel_terminal.terminal.appended_at_ms >= t_decide-1500"
        - "selfcheck.json.observation_occurred == true"
        - "red_first.json.red_ok == true 且 green_ok == true"
    P3:
      steps:
        - "证据目录 run-scoped 唯一（r17add_lib.require_clean_out_dir 拒绝复用已有 result.json 的目录）"
        - "写代码级墙实际值：step<=30 / case<=120 / whole<=300 / stall==30 / actual_elapsed / overrun"
        - "只读运行：无 spawn 的栈进程需清理；不得停共享核/桥、不得碰他路实例"
        - "phases.jsonl 落 P0/P1/P2/P3 行；result.json 与 case_result.json（适配器 env 回写）同源"
        - "残差登记：n>1 需多次独立 run（本 case 单 target 单样本）；recipe 注册缺口记入作业卡"
      evidence: ["time_wall.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s <= 30 且 case_s <= 120 且 stall_s == 30 且 actual_elapsed_s 为有限值"
        - "actual_elapsed_s <= case_s，或 overrun == true 且 approved_exception 非空"
        - "phases.jsonl 含 P0/P1/P2/P3 阶段行（或按早停只含可达阶段并在 result.reason 说明）"
        - "证据目录内 result.json / time_wall.json / preflight.json 三件核心证据存在（P0 BLOCKED 时 result.json 仍由 envelope 落盘）"
  evidence:
    preflight.json: {phase: "P0", purpose: "前置门机判（页面/核/桥/provider/输入口/资源）"}
    time_wall.json: {phase: "P3", purpose: "代码级时间墙实际值与超墙登记"}
    result.json: {phase: "P2", purpose: "四值 + 四步流程 + 双路径字段 + 终态双证据"}
    phases.jsonl: {phase: "P3", purpose: "P0-P3 阶段账本（append-only）"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（trusted 事件 / 锚点命中 / 终态观测）"}
    red_first.json: {phase: "P2", purpose: "静态契约红先证（RED / GREEN）"}
```
