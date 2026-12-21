# manifest · prewarm_timing v1.0.0

> 登记（2026-12-04，人类批准「补 MDLT」第四波）：为 prewarm 计时建立正式 MDLT recipe。
> 脚本 = `evidence/prewarm_opt/mdlt/measure_prewarm_mdlt.py`；正式执行经
> `.opencode/skills/mdlt-machinery/scripts/mdlt_runner.py --recipe prewarm_timing`（默认 hard + 本 manifest 成对）。
> 验证状态：**未执行 live**（本波只做设计 + dry-run/selftest；独立验证叶在静默窗跑）。

```yaml
manifest:
  recipe_id: "prewarm_timing"
  version: "1.0.0"
  applies_to: "真实冷/暖启动的 prewarm 计时与并发结构核验：起隔离实例 → 读本实例 runtime JSONL → 判 prewarm 总时长 / kernel 段 / bridge 段 / kernel-bridge 区间是否重叠（并发结构）/ 无 resource_gate-degraded-skipped"
  phases:
    P0:
      steps:
        - "实例归属：offset N（EUREKA_SPECTRUM_OFFSET=N，读 runtime/runtime_ports_dev-N.json 仅作参考）；冷机 tag=dev-N / warm tag=dev-default；不得连 baseline 5173/9333"
        - "端口前置：目标 vite(5173+N) 与 cdp(9333+N) 空闲（cold）；warm 用 offset 0"
        - "资源门：avail >= 6144MB；不足 -> BLOCKED(resource_avail_low) 且不起实例"
        - "env：EUREKA_LAZY_RUNTIME=1 / EUREKA_PREWARM=1 / EUREKA_TARGET=chatbox；冷机另 EUREKA_ISOLATION=full"
        - "共享面：绝不重启/杀共享核 23336 / 共享桥 8770；冷机用隔离 offset 自有核桥"
        - "逐项 check 落 preflight.json；任一不过 -> BLOCKED 且不进入被测路径"
      evidence: ["preflight.json", "cmd.json"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\" 且 checks 中 avail_ok/ports_free/env_ok 全 true"
        - "avail_mb >= 6144"
        - "目标端口（cold: 5173+N / 9333+N）空闲；冲突 -> BLOCKED(target_ports_busy)"
    P1:
      steps:
        - "起实例：python start_dev.py --json（cwd=工程根，带 P0 env）；父进程返回 ports_ready 后 Electron 继续 prewarm"
        - "读本实例 runtime：runtime/instances/<tag>/runtime/main@*.jsonl（起跑前快照旧文件，取新增者；或读 current.json 的 run_id/events）"
        - "轮询至出现 prewarm_done 或代码级 deadline（单轮 <=120s）"
        - "提取 prewarm_started / kernel / bridge / prewarm_done 的 elapsed_ms 与 duration_ms；计算 kernel/bridge 区间 [end-duration, end]"
        - "冷启动/等待期每 2–5s 周期写 progress/heartbeat（时间戳+阶段行），使 adapter 默认 --stall-s 30 不误判；**不得以关闭 stall 或放宽墙替代**（B-3/B-86）"
        - "每步后立即读回事件；30s 无新事件判 STALL 并早停（B-3/B-86）"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "rows.jsonl"]
      pass_criteria:
        - "rows.jsonl 行数 >= 1 且每行含 round/verdict/metrics/selfcheck"
        - "progress.txt 含周期 heartbeat（间隔 <=5s）且每行含时间戳；行数 >= 2"
        - "单轮 observed_wall_ms <= 120000"
    P2:
      steps:
        - "器械自检：seq 连续 + run_id 恒定 + 事件文件为该轮新增（run-scoped）；不成立 -> UNDECIDABLE"
        - "逐环判定：prewarm_done.status==ok / kernel.status==ok / bridge.status==ok / kernel-bridge 区间重叠 / 无 resource_gate-degraded-skipped"
        - "四值判定顺序：P0 不满足 -> BLOCKED；自检不成立/事件缺失 -> UNDECIDABLE；逐环全满足 -> PASS；自检成立且某环不满足 -> FAIL"
        - "红先证两跑：合成串行（无重叠）-> FAIL(RED)；合成并发（重叠）-> PASS(GREEN)；落 red_first.json（fixture-only，不作产品证据）"
      evidence: ["result.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "selfcheck.json.ok == true 且每轮 seq_ok == true"
        - "result.json.case_verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "PASS 时每轮 metrics.overlap == true 且 kernel_status==bridge_status==ok 且 prewarm_done ok 且 resource_gate==degraded==skipped==false"
        - "red_first.json：RED.verdict == \"FAIL\" 且 GREEN.verdict == \"PASS\" 且 ok == true"
    P3:
      steps:
        - "对账：每轮 stop 后目标端口 residual_ports 为空；本实例 PID 精确清理"
        - "确认证据目录 run-scoped 唯一（<evidence-dir>/<case-id>/），同 run 内无覆盖"
        - "写 time_wall 实际值（round/whole/actual_elapsed）"
        - "精确清理：只按本实例 PID / start_dev.py --stop；不按名、不树杀、不碰共享核 23336/桥 8770/他人实例/人类 Cherry"
      evidence: ["resources.json", "orphans.json", "phases.jsonl", "time_wall.json"]
      pass_criteria:
        - "time_wall.json：case_s <= 120 且 whole_s <= 300 且 actual_elapsed <= case_s（超墙须 --approved-overrun 人类授权）"
        - "orphans.json.orphans == []"
        - "resources.json 末次：avail_mb >= 6144"
        - "每轮 stop.residual_ports == []"
  evidence:
    preflight.json: {phase: "P0", purpose: "前置门（avail/端口/env）与 verdict"}
    cmd.json: {phase: "P0", purpose: "适配器实际命令与 rc（不作四值）"}
    progress.txt: {phase: "P1", purpose: "心跳与逐轮进度"}
    stdout.log: {phase: "P1", purpose: "脚本标准输出"}
    stderr.log: {phase: "P1", purpose: "脚本错误输出"}
    rows.jsonl: {phase: "P1", purpose: "逐轮测量行（metrics/selfcheck/verdict）"}
    result.json: {phase: "P2", purpose: "四值 case_verdict + 逐轮 rows"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（seq/run_id）"}
    red_first.json: {phase: "P2", purpose: "红先证 RED/GREEN 两跑（overlap 判据）"}
    resources.json: {phase: "P3", purpose: "RSS/avail 读数序列"}
    orphans.json: {phase: "P3", purpose: "清理后孤儿清单"}
    phases.jsonl: {phase: "P3", purpose: "P0-P3 阶段账本"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值"}
```
