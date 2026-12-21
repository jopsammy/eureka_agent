# manifest · eureka_tier_live v1.0.0

```yaml
manifest:
  recipe_id: "eureka_tier_live"
  version: "1.0.0"
  applies_to: "验证 Eureka 三档（贤者/指挥/疯狂）经真实 UI 点击后：IPC eureka:apply-tier 不再 500、桥 tier 真切换、状态持久化、审计落行；用于 GUI-003/GUI-004 档位坏按钮修复回归"
  phases:
    P0:
      steps:
        - "目标身份：本实例 runtime_ports_dev-<tag>.json 的 kernel/bridge/vite/cdp/api 端口，与 kernel_instance 侧车/实际 LISTEN owner 一致（B-101）"
        - "端口对账：vite=5173+N / cdp=9333+N / api=23333+N / kernel=23336+N / bridge=8770+N（EUREKA_ISOLATION=full，六口全隔离）"
        - "桥 /healthz 200 且 kernelBaseUrl 指向本实例核；核 GET /healthz 200"
        - "provider 已绑定（eureka agent 可选）；记录 before：桥 GET /api/governance/mode 的 tier、bridge_mode.json、mode_switch.jsonl 行数"
        - "输入口：进入 #/agents 后存在 [data-eureka-mode-tool] 与内含 [role=switch][aria-label*='档位']（含 data-eureka-tier）"
        - "资源：free_mb >= 6144 且 probe RSS < 1024；禁以改 store/localStorage 伪造档位（B-86）"
      evidence: ["preflight.json", "selfcheck.json", "cmd.json", "progress.txt", "resources.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\" 且 target_identity / port_reconcile / kernel_api / resource 四项全 true"
        - "before 三项齐备（bridge_tier 字符串、persisted_mode 字符串、audit_lines 整数）"
        - "tier_switch_found == true 且 before_tier ∈ {sage, command, madness}"
        - "free_mb >= 6144 且 probe_rss_mb < 1024"
    P1:
      steps:
        - "bring_to_front；进入 #/agents；必要时点 [role=switch][aria-label*='Madoka'] 打开 madoka（madokaEnabled=true）"
        - "记录 before_tier = [data-eureka-mode-tool] 的 data-eureka-tier"
        - "定位 [data-eureka-mode-tool] 内可见 [role=switch][aria-label*='档位']；真实指针点击其中心（Input.dispatchMouseEvent mousePressed/mouseReleased，坐标取 getBoundingClientRect）"
        - "点击后每 1s 读回 [data-eureka-mode-tool] 的 data-eureka-tier / .tier-label / window store tier；窗口 <=60s"
        - "出现 error toast 或 IPC 返回 500 -> 早停并记录现场"
        - "辅助证据：eval window.api.eurekaApplyTier('command') 记录 {available, ok, err}（不替代真实点击）"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "click_detail.found == true 且点击坐标落在 getBoundingClientRect 内"
        - "readback 次数 >= 1 且每次含 tier 字符串"
        - "step_timeout 计数 == 0；总等待时长 <= 60s"
        - "progress.txt 行数 >= 3 且每行含时间戳与 elapsed"
    P2:
      steps:
        - "器械自检：点击发生性 = before_tier != after_tier（或真实 reward：桥 tier 变化）；不得只凭 after 存在就判点击发生"
        - "判 UI：after_tier == expected_next（sage->command / command->madness / madness->sage）"
        - "判后端真值：桥 GET /api/governance/mode.tier == expected_next"
        - "判持久化：本实例 bridge_mode.json.mode == 期望契约键（与 expected_next 对应）"
        - "判审计：mode_switch.jsonl 新增 >= 1 行且最后一行 to == 期望契约键"
        - "判无 500：窗口内主进程/桥日志无 'eureka:apply-tier' EurekaModeControlError / 'HTTP 500' / 'POST /config/reload' 回滚行"
        - "辅助证据：window.api.eurekaApplyTier 返回 ok == true（若执行）"
        - "四值归并：观测未发生 / 器械自检不成立 -> UNDECIDABLE；真实失败 -> FAIL；前置不足 -> BLOCKED"
        - "红先证两跑：RED 断言 after_tier == before_tier（旧坏行为）期望 AssertionError；GREEN 断言 after_tier == expected_next 通过，落 red_first.json"
      evidence: ["result.json", "selfcheck.json", "red_first.json", "tier_switch.json"]
      pass_criteria:
        - "selfcheck.json.ok == true 且 action_observed == true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "after_tier == expected_next 且 bridge_tier_after == expected_next"
        - "persisted_mode_after == 对应契约键 且 audit_appended >= 1"
        - "http500_seen == false（无 eureka:apply-tier 500 / 无 reload 回滚行）"
        - "red_first.json：RED >= 1 且 error_type == \"AssertionError\"；GREEN >= 1 且全 ok == true"
    P3:
      steps:
        - "对账：桥 /healthz 与核 /healthz 未见异常（记录即可，不作产品判据）"
        - "确认证据目录 run-scoped 唯一；before/after 现场均落盘"
        - "写 time_wall 实际值（含点击等待分段耗时）"
        - "精确清理：按本实例 PID / 端口 owner（start_dev --stop，带 offset/tag/isolation）；不按名、不树杀、不碰共享 5173/8770/8779/23333/23336"
        - "落 orphans.json / resources.json 收尾读数；OFFSET_REGISTRY 追加释放行"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s <= 30 且 case_s <= 120 且 whole_s <= 300 且 stall_s == 30 且 actual_elapsed <= case_s"
        - "orphans.json.orphans == []"
        - "点击等待分段耗时 <= 60s 已记录（click_elapsed_s）"
        - "phases.jsonl 四行齐且 t1 >= t0"
        - "清理后本实例六口 owner 为空或属本实例记录集；共享口 owner 不变"
  evidence:
    result.json: {phase: "P2", purpose: "四值 + before/after 与档位真切换判定"}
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
    tier_switch.json: {phase: "P2", purpose: "before/after tier、桥回读、持久化、审计、500 证据"}
```
