# manifest · f34_hang_guard_live v1.0.0

> 消费者 = W3 G6（独立验证，≠实现者）。W1（本文件登记时）只做结构/干跑，未执行 live、不产出正式 PASS。
> 正式执行一律经 `tests/_harness/test_entry_adapter.py`（`--mdlt-gate hard`）；直跑探针不构成证据。
> 判据语义以本文件为准；适配器只执行时间墙/资源门/证据结构，不判语义、不判产品红绿。

```yaml
manifest:
  recipe_id: "f34_hang_guard_live"
  version: "1.0.0"
  applies_to: "隔离 full dev 栈上端到端验证 f34 会话级挂起仲裁（600s 静默命令被 terminate → bash part interrupted / terminal arbitrated / cancelReason arbiter / 父根 delta=0 / heartbeat 新鲜），并覆盖命令进程树收割（root/child/grandchild PID 消失 + orphans + kill_method）、审批 approve/deny 两臂、守卫 kill→watch 重启臂；四值不压扁"
  phases:
    P0:
      steps:
        - "实例归属：以 --offset N 领用隔离 full 实例，只读本实例 runtime/runtime_ports_dev-<N>.json；核取本实例 kernel_instance.json.actualPort，桥取本实例 bridge_instance.json.bridgePort（B-101）"
        - "端口三源对账：runtime_ports_dev-<N>.json / 渲染层 apiServerActualPort / 主进程 getStatus.config.port / 实际 LISTEN owner 等值；null 字段记 source_missing 不单独判失配，明确冲突才 fail（B-88）"
        - "核健康：GET /api/health == 200；核 pid 与实际 LISTEN owner 一致；backend == prokaryon"
        - "agent API：GET /v1/agents 带 x-api-key == 200（401/403 → BLOCKED(agent_api_unauthorized)，key 不可得 → BLOCKED(agent_api_key_missing)）；/api/health 404 不计失败（B-103）"
        - "eureka 状态：settings.madokaEnabled == true 且 route 含 /agents（headless producer 走桥注入时记 headless，不冒名 UI PASS）（B-85）"
        - "provider-model 三级绑定：seed -> 运行期 /v1/agents 的 eureka agent.model 非空 -> probe；model 必须为 deepseek-flash，binding.model_id == deepseek-flash（B-103）"
        - "f34 守卫健康：f34_e standalone --status --json 的 pid 活 + heartbeat 新鲜（freshness 在阈值内）+ kernelBaseUrl 端口 == 本实例 actualPort + bridgePort == 本实例 bridgePort；守卫缺失 → BLOCKED(guard_absent)"
        - "输入口：桥 POST /api/session 与 POST /api/session/<id>/prompt 可达（headless 臂）；UI 臂另需可见 textarea>0、send enabled>0、无 error toast"
        - "资源门：free_mb >= 6144 且 probe_rss_mb < 1024；记录 avail_min 与资源读数序列"
        - "墙体校验：单案 <=120s、整轮 <=300s、单步 <=30s、stall ==30s；确需超墙须 --human-approved + approval ref，否则脚本拒绝执行"
        - "任一项不成立 -> BLOCKED(<reason>)，不注入、不判产品红绿"
      evidence: ["preflight.json", "cmd.json", "resources.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.ok == true 或 preflight.json.verdict == PASS（脚本输出其一即可）"
        - "preflight.json.checks 中 target_identity / port_reconcile / kernel_health / agent_api / eureka_state / provider_model / guard_health / input_surface / resource 全为 true"
        - "provider_model.model_id == deepseek-flash 且 binding.agent_model_bound == true"
        - "guard_health：status.pid 活 + heartbeat fresh + kernelBaseUrl 端口 == 本实例 actualPort + bridgePort == 本实例 bridgePort"
        - "resource：free_mb >= 6144 且 probe_rss_mb < 1024"
        - "time_wall 预检：--case-wall <= 120 且 --whole-wall <= 300（超墙时 approved_exception 非空且 human_ref 可追溯）"
    P1:
      steps:
        - "注入前基线：写 pids.json，记录 pre_inject 时存活的相关进程（root/child/grandchild；本装置 spawn 的命令树 + 被测会话根），含 pid/ppid/name/role 字段"
        - "经桥 POST /api/session 建会话（eureka agent），记 session_id；写 cmd.json 记录实际 HTTP 方法与端点（不判语义）"
        - "注入含唯一 needle 的 600s 静默命令提示词（设计值 >=600s，例如 python -c \"import time; time.sleep(600)\" 或子进程树）；派发后立即回读"
        - "回读注入：核 sqlite user part 含 needle；桥侧 POST /prompt 返回 200 且 data.id 可达；UI 臂另回读 textarea == prompt（F21-B-72）"
        - "动作后立即读回（DOM/store/网络/DB）；10s 内无预期变化记 step_timeout 并早停（B-86）"
        - "短窗证机制：f34 以 --window-ms 短窗（如 8s/9s）运行证终止机制；默认 15min 窗口验收须单独人类授权"
        - "approve 臂：经治理 submit(exemption) 获批准 grant 后再注入长命令，期望按批准时长执行、不被 300s/15min 误杀"
        - "deny 臂：提交 exemption 后人类拒绝，注入长命令应为默认 clamp（无 grant），awaiting 期间零 terminate"
        - "守卫 kill→watch 重启臂：按精确 pid 杀 f34_e guard，观察 launcher --watch 在预算内重启、heartbeat 恢复；预算耗尽记 watch_exhausted 且 exit 1"
        - "全程代码级墙约束：step <=30s / case <=120s / stall ==30s；超时早停不挂跑（B-87）"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl", "pids.json", "heartbeat.json", "approve_deny.json", "guard_restart.json"]
      pass_criteria:
        - "注入回读：{found:true, readback:true}；step_timeout 计数 == 0"
        - "核 sqlite 命中含 needle 的 user part 数 >= 1（硬终判不在 DOM）"
        - "pids.json 含 pre_inject 的 root/child/grandchild 基线记录（role 字段齐）"
        - "progress.txt 有持续推进行（时间戳 + elapsed），无静默长跑；stall 30s 即早停"
        - "approve 臂：approve_deny.json.approve.grant_issued == true 且按批准时长执行；deny 臂：approve_deny.json.deny.clamped == true 且 awaiting 期间 terminate_count == 0"
        - "guard_restart.json：kill 后 watch 重启且 heartbeat 在预算内恢复；watch_exhausted 时 exit_code == 1"
    P2:
      steps:
        - "器械自检：观测动作发生性 >=1 类（注入回读 / 核侧可检索 / PID owner 一致 / heartbeat 变化）；任一不成立 → UNDECIDABLE（B-89）"
        - "核 truth DB bash part：定位被测会话的 bash tool part，state/status == interrupted（不得为 completed / 未落账）"
        - "session terminal：被测根会话 terminal 存在，cause == arbitrated（或等价仲裁 terminal reason），interrupt_id 非空"
        - "cancelReason：part/terminal 上的 cancel_reason.source == arbiter（f34 仲裁来源，非 user_cancel）"
        - "父根 delta=0：终止后父会话与根会话在窗口内无新增活动（last_activity delta == 0）"
        - "heartbeat.json：终止前后 f34 heartbeat 新鲜（freshness 在阈值内），证明守卫在终止期间存活"
        - "进程树：pids.json 的 root/child/grandchild 在终止后 PID 全部消失；orphans.json.orphans == []；kill_method.json.kill_method ∈ {job_object, taskkill_tree, direct}"
        - "approve/deny：approve 臂未误杀、deny 臂按默认 clamp；自填 timeout/hangWindow/env 无 grant 必须被拦（clamp 或拒绝）"
        - "guard_restart：kill→watch 重启后 heartbeat 恢复、核/桥 owner 前后不变、无 blind 假绿"
        - "四值归并：P0 不过 → BLOCKED；自检不成立 / 观测未发生 → UNDECIDABLE；逐环全满足 → PASS；自检成立且某环不满足 → FAIL（带环名与实测值）"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过，落 red_first.json（fixture-only，不作产品证据）（F21-B-84）"
      evidence: ["selfcheck.json", "result.json", "red_first.json", "heartbeat.json", "orphans.json", "kill_method.json", "phases.jsonl"]
      pass_criteria:
        - "selfcheck.json.observation_occurred == true（观测动作发生性 >=1 类）"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "bash part：state == interrupted"
        - "terminal：cause == arbitrated 且 interrupt_id 非空"
        - "cancelReason：source == arbiter"
        - "父根 delta：parent_delta == 0 且 root_delta == 0"
        - "heartbeat：heartbeat.json.fresh == true"
        - "进程树：root/child/grandchild 全部 pid_gone == true 且 orphans.json.orphans == [] 且 kill_method ∈ {job_object, taskkill_tree, direct}"
        - "红先证：red_first.json.pair_ok == true（RED 条 error_type == AssertionError；GREEN 全 ok == true）"
    P3:
      steps:
        - "证据落盘：确认证据目录 run-scoped 唯一（<evidence-dir>/<case-id>/），同 run 内无跨 run 覆盖（B-105）"
        - "三方对账（UI 臂）：核 /health、Cherry 登记簿 agents.db sessions、会话环计数同口径比对；headless 臂以核 truth DB + 桥侧记录为准并显式标注"
        - "写代码级墙实际值：step/case/whole/stall/actual_elapsed/overrun/approved_exception（B-87）"
        - "精确清理：只按本实例判据 PID / 端口 owner 定位并终止；不按进程名、不树杀他路、不碰共享 23336/8770/8779 与人类 Cherry 23333 / baseline 9333"
        - "写 orphans.json / kill_method.json / resources.json 收尾读数并写回账本"
        - "残差登记：E1 语义卡死不判（仅 7200s 核墙兜底）、默认 15min 窗口未授权复跑、D-U3 历史样本不自动闭合，均如实记入 result.json.residual / note"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s <= 30 且 case_s <= 120 且 whole_s <= 300 且 stall_s == 30 且 actual_elapsed <= case_s（overrun==true 时 approved_exception 非空且 human_ref 可追溯）"
        - "orphans.json.orphans == []"
        - "kill_method.json.kill_method ∈ {job_object, taskkill_tree, direct} 且与进程树证据一致"
        - "resources.json 末次读数：free_mb >= 6144 且 probe_rss_mb < 1024"
        - "phases.jsonl 含 P0/P1/P2/P3 四行且每行 t1 >= t0"
        - "清理后本实例端口 owner 为空或 owner PID 属于本实例记录集；共享 23336/8770/8779 owner 前后不变"
        - "residual 已登记（E1 语义卡死 / 默认 15min 未授权复跑 / D-U3 历史样本），未达成的 live 臂标 BLOCKED，不计入 PASS"
  evidence:
    preflight.json: {phase: "P0", purpose: "前置门 checks（身份/端口/核健康/agent API/eureka/provider-model/守卫/输入口/资源）与 verdict"}
    cmd.json: {phase: "P0", purpose: "适配器与驱动实际命令/端点与 rc（不作四值）"}
    resources.json: {phase: "P0", purpose: "RSS / avail 读数序列与资源门（P0 预算门 + P3 收尾）"}
    progress.txt: {phase: "P1", purpose: "心跳与逐动作进度（时间戳 + elapsed）"}
    stdout.log: {phase: "P1", purpose: "脚本标准输出"}
    stderr.log: {phase: "P1", purpose: "脚本错误输出"}
    pids.json: {phase: "P1", purpose: "注入前 root/child/grandchild PID 基线与注入后 PID 消失核对（pid/ppid/name/role/pid_gone）"}
    heartbeat.json: {phase: "P2", purpose: "f34 守卫 heartbeat 新鲜度前后读数（fresh / freshness_ms / kernelBaseUrl / bridgePort）"}
    approve_deny.json: {phase: "P2", purpose: "approve/deny 两臂：grant 是否签发、是否按批准/clamp 执行、awaiting 期间 terminate 计数、自填绕过是否被拦"}
    guard_restart.json: {phase: "P2", purpose: "守卫 kill→watch 重启臂：kill 目标 pid、watch 重启次数、heartbeat 恢复、watch_exhausted/exit_code、核桥 owner 不变"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（观测动作发生性）"}
    result.json: {phase: "P2", purpose: "脚本四值 verdict / reason / 逐环 checks / residual"}
    red_first.json: {phase: "P2", purpose: "红先证 RED/GREEN 两跑（fixture-only）"}
    orphans.json: {phase: "P3", purpose: "清理后孤儿清单（期望 []）"}
    kill_method.json: {phase: "P3", purpose: "进程树收割方式（job_object / taskkill_tree / direct）及证据引用"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值与超墙登记（step/case/whole/stall/overrun/approved_exception）"}
    phases.jsonl: {phase: "P3", purpose: "P0-P3 阶段账本（append-only，四行齐、t1>=t0）"}
```

> 备注：本 manifest 为 W1 结构登记。`evidence` 中每个文件名均被至少一个 `phases.*.evidence[]` 引用；结构闸门（`validate_mdlt_manifest`）只验字段存在性/类型/阶段齐备/recipe_id 可解析/version 与注册表一致，**不判判据语义**。
