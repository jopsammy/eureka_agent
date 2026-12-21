# manifest · r17add_bridge_kernel_state v1.0.0

```yaml
manifest:
  recipe_id: "r17add_bridge_kernel_state"
  version: "1.0.0"
  applies_to: "同一已知会话的桥 / 核 / 登记簿 / 渲染层四层 state 对照：L0 核进程 /session/:id/state、L1 桥 /api/session/:id/state、L2 agents.db sessions 行、L3 渲染层 DOM；存在 / 标识 / 状态必须一致，缺失层显式归因"
  phases:
    P0:
      steps:
        - "前置门由 r17add_lib.main_envelope -> run_preflight 统一执行（页面 URL / 核 health / 桥 healthz / provider deepseek-flash / textarea / eureka 态 / 资源门）"
        - "端口取 runtime/runtime_ports_dev-77.json；L0 核基址与 L1 桥基址来自同一投影，不连 baseline、不连 offset-59"
        - "目标解析：--target=<cherry id>；缺省 auto 取侧栏当前选中会话；两者都取不到 -> BLOCKED(no_target_session)"
        - "只读纪律：GET 只读端点 + 只读 sqlite（mode=ro）；不写产品 / 核 / 桥 / public；不重启栈"
      evidence: ["preflight.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.ok == true 且 missing == []"
        - "preflight.json.bridge.kernelBaseUrl 端口 == preflight.json.ports.kernel"
        - "preflight.json.avail_mb >= 6144 且 rss_mb < 1024"
    P1:
      steps:
        - "目标会话若在侧栏可见 -> L.dual_click 选中（real|dom；both 因选择幂等/非破坏而允许同目标）取得真实指针证据"
        - "采样 n 次（clamp 1..6）：F.cherry_row -> kernel id -> F.kernel_state / F.bridge_state / F.snap + DOM eval"
        - "L0：GET <kernel>/session/<kid>/state（F.kernel_state），记录 code/state/seq/terminal_reason/terminal_event_id/run_start_seq"
        - "L1：GET <bridge>/api/session/<kid>/state（F.bridge_state），记录 code/state/terminal/run_start_seq"
        - "L2：agents.db sessions 行（F.cherry_row），记录 cherry/kernel/parent/created_at/updated_at"
        - "L3：DOM 读回 [data-testid=session-item-<cherry>] 存在/选中、[data-cluster-node=<cherry>] 的 state/terminated/data-r9-session-id、body 是否含『读取失败』"
      evidence: ["progress.txt", "phases.jsonl", "stdout.log", "stderr.log"]
      pass_criteria:
        - "target_cherry 非空且 target_source ∈ {target_arg, sidebar_selected}"
        - "每个 sample 的 l0/l1/l2/l3 observable 标志与 why 落盘"
        - "selection 为 real 时 real_pointer.trusted.n >= 1（供最终 PASS 的 basis 用）"
      failure_classification:
        - "无 --target 且侧栏无选中会话 -> BLOCKED(no_target_session)"
        - "--target 在四层均不存在 -> BLOCKED(target_absent_in_all_layers)"
        - "CDP / 页面不可用 -> UNDECIDABLE(instrument_no_observation)"
    P2:
      steps:
        - "judge_layers 纯函数逐层判（存在 / 标识 / 状态），逐样本 verdict 与全量 diffs 落 result.json"
        - "标识：kernel state session_id、bridge session_id、agents.db kernel、DOM node id / data-r9-session-id 均须与映射 kernel 一致"
        - "状态：kernel state vs bridge state 逐字（小写归一）；terminal_event_id / run_start_seq 精确相等，不设容差窗口"
        - "DOM 状态：渲染节点 terminated 与核 terminal 存在性互证（仅当节点渲染时可比）"
        - "缺失层：layer_missing 逐条带 why 与 code；agents.db 行缺失 / 桥 404 / 核 404 / DOM 无 item&node 均不得静默容差"
        - "无核映射（agents.db agent_session_id 为空）-> UNDECIDABLE(layer_missing:no_kernel_mapping) 并给归因，不直接判产品红"
        - "红先证两跑落 red_first.json：RED 期望 AssertionError（容差掩盖 / 只比存在性），GREEN 全 ok"
      evidence: ["result.json", "selfcheck.json", "red_first.json", "phases.jsonl"]
      pass_criteria:
        - "selfcheck.observation_occurred == true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE, OBSERVED_ONLY}"
        - "verdict == PASS 时 layer_verdict == PASS 且 basis == real_pointer 且 selection trusted.n >= 1"
        - "verdict == FAIL 时 result.json.diffs 或 layer_missing 非空且逐条可归因"
        - "verdict == OBSERVED_ONLY 仅出现在 pointer_mode=dom 的独立 case"
        - "red_first.json：red_ok == true（error_type == AssertionError）且 green_ok == true"
    P3:
      steps:
        - "代码级墙：time_wall.json 记录 step<=30s、case<=120s、stall=30s、actual_elapsed 与 overrun"
        - "证据目录 run-scoped 唯一；不覆盖既有 result.json"
        - "不 spawn 进程、不重启栈；sqlite 全部 mode=ro；禁止按名/端口模糊杀共享核与桥"
        - "对账差分无法归因时保持 UNDECIDABLE 并写残差，不以自述或容差掩盖"
      evidence: ["time_wall.json", "result.json", "phases.jsonl"]
      pass_criteria:
        - "time_wall.step_s <= 30 且 case_s <= 120 且 stall_s == 30"
        - "time_wall.overrun == false（或 approved_exception 非空且有授权引用）"
        - "无自管孤儿进程；共享核 / 桥 owner 在 run 前后未变"
  evidence:
    result.json: {phase: "P2", purpose: "四值 + 四层 facts + judge + diffs + layer_missing"}
    preflight.json: {phase: "P0", purpose: "前置门 blocking checks 与 verdict"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值与超墙登记"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（观测动作发生性）"}
    red_first.json: {phase: "P2", purpose: "红先证 RED / GREEN 两跑"}
    phases.jsonl: {phase: "P3", purpose: "P0-P3 阶段账本（append-only）"}
    progress.txt: {phase: "P1", purpose: "逐样本进度（适配器采集）"}
    stdout.log: {phase: "P1", purpose: "脚本标准输出（适配器采集）"}
    stderr.log: {phase: "P1", purpose: "脚本错误输出（适配器采集）"}
```
