# manifest · eureka_toggle_live v1.0.0

```yaml
manifest:
  recipe_id: "eureka_toggle_live"
  version: "1.0.0"
  applies_to: "验证 eureka（Madoka）开关经真实 UI 点击启用后状态与路由成立，且输入口可用（配置/状态前置门 + 动作读回）"
  phases:
    P0:
      steps:
        - "目标身份：kernel_instance.json pid/actualPort == LISTEN owner == bridge kernelBaseUrl 端口（B-101）"
        - "端口四源对账：runtime_ports / 渲染层 apiServerActualPort / 主进程 getStatus / 实际 LISTEN owner（B-88）"
        - "GET /health 与 /v1/agents 均 200；provider apiKey present 且 eureka agent 存在（B-103）"
        - "记录 before 状态：settings.madokaEnabled、[data-madoka-switch] 的 data-madoka-state/phase、location.hash"
        - "输入口：可见 textarea>0、send enabled>0、无 error toast；记录 free_mb 与 probe_rss_mb"
        - "禁止以改 localStorage / store 伪造 eureka 或路由（B-86）"
      evidence: ["preflight.json", "selfcheck.json", "cmd.json", "progress.txt", "resources.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\" 且 target_identity / port_reconcile / agent_api / provider_model_input / resource 五项全 true"
        - "before 状态三项齐备（madokaEnabled 布尔、switch state 字符串、hash 字符串）"
        - "provider：apiKey_present == true 且 agent.model 非空"
        - "资源：free_mb >= 6144 且 probe_rss_mb < 1024"
        - 投影缺失（`runtime_ports*.json` 的 null）记 `source_missing`，二源一致即可通过；仅明确冲突判 fail（同 runbook §P0 · `port_reconcile`）。
    P1:
      steps:
        - "bring_to_front；关闭 ant-modal 遮挡（Escape）"
        - "若 madokaEnabled 已为 true：记录 method=already_on 并直接进入 P2（不得重复点击）"
        - "否则定位可见 [data-madoka-switch]，点击其内 [role=switch]（不是外层 wrap）"
        - "点击后每 1s 读回：settings.madokaEnabled / switch data-madoka-state / data-madoka-phase / location.hash / error toast；窗口 <=90s"
        - "出现 error toast 或 phase==error 且已过 8s -> 早停并记录现场（不继续等）"
        - "记录 click_detail（found/tag/role/class 前缀）与 elapsed_s"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "click_detail.found == true（already_on 时允许 skipped_click == true）"
        - "readback 次数 >= 1 且每次含 madokaEnabled 布尔与 hash 字符串"
        - "step_timeout 计数 == 0；总等待时长 <= 90s"
        - "progress.txt 行数 >= 3 且每行含时间戳与 elapsed"
    P2:
      steps:
        - "器械自检：点击动作发生性 = before/after 状态差分 + click_detail 命中（不得只凭 after 为 true 就判点击发生）"
        - "判 madokaEnabled 最终为 true；route 含 /agents"
        - "判开关状态非 error；无阻塞 toast"
        - "注入后环境校验：textarea 可见>0、send enabled>0（engage 完成后重新读回）"
        - "四值归并：观测未发生 / 器械自检不成立 -> UNDECIDABLE；开关真实失败 -> FAIL；前置不足 -> BLOCKED"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过，落 red_first.json"
      evidence: ["result.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "selfcheck.json.ok == true 且 action_observed == true（before != after 或 already_on）"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "final.madokaEnabled == true"
        - "final.hash 包含 \"/agents\""
        - "final.switch_phase != \"error\" 且 toast_error == []"
        - "final.textareas_visible > 0 且 send_enabled > 0"
        - "red_first.json：RED >= 1 且 error_type == \"AssertionError\"；GREEN >= 1 且全 ok == true"
    P3:
      steps:
        - "对账：桥 /healthz 与核 /health 未见异常（记录即可，不作产品判据）"
        - "确认证据目录 run-scoped 唯一；before/after 现场均落盘"
        - "写 time_wall 实际值（含 engage 等待分段耗时）"
        - "精确清理：按本实例 PID / 端口 owner；不按名、不树杀、不碰共享核与桥（B-87）"
        - "落 orphans.json / resources.json 收尾读数"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s <= 30 且 case_s <= 120 且 whole_s <= 300 且 stall_s == 30 且 actual_elapsed <= case_s"
        - "orphans.json.orphans == []"
        - "P1 等待分段耗时 <= 90s 已记录（engage_elapsed_s）"
        - "phases.jsonl 四行齐且 t1 >= t0"
        - "清理后本实例端口 owner 为空或属本实例记录集"
  evidence:
    result.json: {phase: "P2", purpose: "四值 + before/after 与开关判定"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值"}
    preflight.json: {phase: "P0", purpose: "前置门与 before 状态"}
    cmd.json: {phase: "P0", purpose: "适配器实际命令与 rc（不作四值）"}
    stdout.log: {phase: "P1", purpose: "脚本标准输出"}
    stderr.log: {phase: "P1", purpose: "脚本错误输出"}
    progress.txt: {phase: "P1", purpose: "心跳与逐动作进度"}
    resources.json: {phase: "P3", purpose: "RSS / avail 读数"}
    orphans.json: {phase: "P3", purpose: "清理后孤儿清单"}
    phases.jsonl: {phase: "P3", purpose: "P0–P3 阶段账本"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（动作发生性）"}
    red_first.json: {phase: "P2", purpose: "红先证两跑"}
```
