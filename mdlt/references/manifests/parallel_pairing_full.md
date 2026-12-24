# manifest · parallel_pairing_full v1.0.0

```yaml
manifest:
  recipe_id: "parallel_pairing_full"
  version: "1.0.0"
  applies_to: "两套 full 隔离实例并行跑同一 case 对，做配对非劣测量（按实例归因的 MDLT 吞吐验证）"
  phases:
    P0:
      steps:
        - "选两 offset N/N'：按已知 offset 的 12 口（六口 × shared/full）实测空闲，含跨模式碰撞检查（N = M+3 时 api 23333+M 撞 kernel 23336+N）"
        - "两实例均以 EUREKA_ISOLATION=full 启动（EUREKA_SPECTRUM_OFFSET=N / EUREKA_INSTANCE_TAG=dev-N），串行启动、逐台 --status 就绪"
        - "端口对账：两实例各自 runtime_ports_dev-N.json 的 vite/cdp/api/kernel/bridge + start_dev_state.json.hsg；full 下 kernel=23336+N、bridge=8770+N、hsg=8779+N"
        - "核 API：两实例各自 kernel 口 GET /health 与 /v1/agents（带 x-api-key）；401/403 或 key 不可得 → BLOCKED"
        - "eureka/route/输入口：两实例各自真实 UI 回读（#/agents、madokaEnabled、textarea/send）"
        - "会话互不串自检（硬闸门）：A POST /session 取 id；B GET /session 列表不得含该 id（含 → BLOCKED(session_bleed)，停手）"
        - "资源：avail >= 6144MB；按 full 预算 3.7GB/台复核台数；两实例 RSS 记录（DUT 不作门判据）"
      evidence: ["preflight.json", "selfcheck.json", "cmd.json", "progress.txt", "resources.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\" 且两实例 target_identity / port_reconcile / agent_api / route_agents / provider_model_input / resource 六项全 true"
        - "port_reconcile：六口（vite/cdp/api/kernel/bridge/hsg）均属本实例记录集；且 `cross_mode_ports_checked == true`（12 口实测留痕）"
        - "isolation：两实例 `isolation_mode == \"full\"` 且 `status_state == \"ready\"`"
        - "session_isolation：`a_session_id not in b_session_ids` 且 `b_session_id not in a_session_ids`"
        - "provider_model_input：apiKey_present == true 且 agent.model 非空 且 textarea>0 且 send_enabled>0（两实例各自）"
        - "资源：free_mb >= 6144 且 台数按 floor((avail-6144)/3789) 复核通过"
        - "投影缺失（`runtime_ports*.json` 的 null）记 `source_missing`，二源一致即可通过；仅明确冲突判 fail（同 runbook §P0 · `port_reconcile`）。"
    P1:
      steps:
        - "两实例各自按 case 脚本注入同一 case（同一提示词/同一参数），注入后立即读回（textarea==prompt + 核侧 needle）"
        - "每动作后立即读回；10s 无预期变化记 step_timeout 并早停；两实例各自 progress 心跳"
        - "配对定义：同一 case_id 在 A/B 各跑一次为 1 对；顺序可按 A→B 或交错，但同对必须同参数、同 case 版本"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "两实例注入环：{found:true, readback:true} 且 step_timeout == 0"
        - "核侧 needle 在各自 truth DB 命中 >= 1（A 的 needle 不出现在 B 的 DB）"
        - "配对账本 pairs.jsonl 每行含 pair_id / case_id / arm(A|B) / verdict / duration_s"
    P2:
      steps:
        - "逐对计算指标（如端到端耗时或认证判定），记录 arm A / arm B 与差值"
        - "按预注册样本量做配对 bootstrap，取差值置信下界（非劣判据）"
        - "器械自检 + 红先证两跑（RED 期望 AssertionError / GREEN 通过）"
        - "样本量不足 / 对不完整 → UNDECIDABLE(insufficient_pairs)，不得判绿"
      evidence: ["result.json", "selfcheck.json", "red_first.json", "pairs.json", "noninf.json"]
      pass_criteria:
        - "pairs.json.pairs_total == prereg_n 且每对两臂齐（A/B 各 1）"
        - "noninf.json.lower_bound_pp >= -5.0（非劣下界 ≥ −5pp）"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}；样本不足 → UNDECIDABLE(insufficient_pairs)"
        - "selfcheck.json.ok == true（两实例观测动作均发生）"
        - "red_first.json：RED >= 1 且 error_type == \"AssertionError\"；GREEN >= 1 且全 ok == true"
    P3:
      steps:
        - "按实例归因对账：A/B 各自会话集合、truth DB、桥/HSG 日志；确认无跨实例串扰"
        - "确认证据目录 run-scoped 唯一；pairs.jsonl 可复算"
        - "写 time_wall 实际值（含两实例串行启动耗时）"
        - "带相同 env 逐台 start_dev.py --stop --json；共享面 owner 前后一致；投影删除；registry 释放行"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s <= 30 且 case_s <= 120 且 whole_s <= 300 且 stall_s == 30"
        - "orphans.json.orphans == []"
        - "两实例投影 runtime_ports_dev-N.json 均已删除；OFFSET_REGISTRY.md 有两条释放行（原领用行保留）"
        - "生产 23336 / 8770 / 8779 owner 与开工前一致"
        - "phases.jsonl 四行齐且 t1 >= t0"
  evidence:
    result.json: {phase: "P2", purpose: "四值 + 配对指标汇总"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值"}
    preflight.json: {phase: "P0", purpose: "两实例六项机判 + isolation + session 互不串"}
    cmd.json: {phase: "P0", purpose: "适配器实际命令与 rc（不作四值）"}
    stdout.log: {phase: "P1", purpose: "脚本标准输出"}
    stderr.log: {phase: "P1", purpose: "脚本错误输出"}
    progress.txt: {phase: "P1", purpose: "心跳与逐动作进度"}
    resources.json: {phase: "P3", purpose: "RSS / avail 读数"}
    orphans.json: {phase: "P3", purpose: "清理后孤儿清单"}
    phases.jsonl: {phase: "P3", purpose: "P0–P3 阶段账本"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（两实例观测动作发生性）"}
    red_first.json: {phase: "P2", purpose: "红先证两跑"}
    pairs.json: {phase: "P2", purpose: "配对账本（pair_id / arm / verdict / duration）"}
    noninf.json: {phase: "P2", purpose: "配对 bootstrap 下界与非劣判定"}
```
