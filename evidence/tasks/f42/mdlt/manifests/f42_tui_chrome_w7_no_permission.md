# manifest · f42_tui_chrome_w7_no_permission v1.0.0（W7 7E-2 · CH-018 由 BLOCKED(Phase2) 改为「无 permission 面」正向断言）

> 结构登记（2026-11-27，f42 支线 7E-2 叶）。复用已注册 recipe_id `f42_tui_chrome`（v1.0.0，`recipes.yaml` 未改动）。
> 人类裁决（2026-11-27）：permission 语义在产品中不存在（已切除）。旧 CH-018 以「Phase2 producer 501 导致无计数」解释缺失；新口径 = 状态栏**本就不存在 permission 面**，以正向断言验证（footer 面在 + 无权限计数/文案）。

```yaml
manifest:
  recipe_id: f42_tui_chrome
  version: 1.0.0
  applies_to: 'W7 7E-2 refactor · chrome no-permission-face (CH-018 realigned; footer face present, zero permission surface) · cases: w7.chrome_no_permission_face'
  phases:
    P0:
      steps:
      - 实例归属：记录本次 TUI 的 ConPTY pid；dead bridge(127.0.0.1:1) 隔离全局 SSE
      - 端口三源对账：无 dev 栈、无固定端口；不得连 baseline 8770
      - 输入口：必须为真实控制台；harness 在脚本内部起 headless ConPTY（winpty）
      - 承载：ConPTY 驱动在 runner 脚本内部完成，test_entry_adapter 以 --script 承载
      - 资源门：free_mb>=6144 且 probe_rss_mb<1024；单案<=120s；任一不过 -> BLOCKED
      evidence:
      - preflight.json
      - cmd.json
      - progress.txt
      - phases.jsonl
      pass_criteria:
      - preflight.json.verdict == PASS 且 checks 全 true
      - 'input_surface: conpty（否则 BLOCKED(input_not_console)）'
      - 'resource: free_mb>=6144 且 probe_rss_mb<1024'
    P1:
      steps:
      - 经 harness/runner.py 执行 wait/observe（140x40 首屏）
      - 读回 VT 网格：footer 锚点（eureka_agent·main / idle·dark / Enter 发送）与零 permission 面
      - 'cases: w7.chrome_no_permission_face'
      evidence:
      - progress.txt
      - stdout.log
      - stderr.log
      - scenes.json
      - phases.jsonl
      pass_criteria:
      - 至少 1 个显示断言 + 1 个功能/反馈断言
      - step_timeout 计数 == 0（或记 UNDECIDABLE，不得 PASS）
    P2:
      steps:
      - 器械自检：VT 网格锚点命中>0 且 PTY bytes_read>0
      - 逐断言判定；四值顺序：P0 不满足->BLOCKED；自检不成立->UNDECIDABLE；全满足->PASS；自检成立且某环不满足->FAIL
      - 红先证两跑：RED 断言「权限」必须出现（反事实）-> FAIL；GREEN 正向通过
      evidence:
      - result.json
      - selfcheck.json
      - red_first.json
      - phases.jsonl
      pass_criteria:
      - selfcheck.json.ok == true
      - result.json.verdict ∈ {PASS,FAIL,BLOCKED,UNDECIDABLE}
      - 'red_first.json: RED>=1 且 GREEN 全 ok'
    P3:
      steps:
      - 确认 run-scoped 证据目录唯一：test_reports/f42/mdlt/runs/<run_id>/chrome/<case_id>/
      - 写代码级墙实际值（单案<=120s / 整轮<=300s / 单步<=30s / stall=30s）
      - 精确清理：仅按本次 ConPTY pid；不按名、不碰共享核桥/他人实例/人类 Cherry
      evidence:
      - time_wall.json
      - orphans.json
      - resources.json
      - phases.jsonl
      - result.json
      pass_criteria:
      - 'time_wall.json: step_s<=30 且 case_s<=120 且 whole_s<=300 且 stall_s==30'
      - orphans.json.orphans == []
      - 'resources.json 末次: free_mb>=6144 且 probe_rss_mb<1024'
      - phases.jsonl 四阶段齐且 t1>=t0
  evidence:
    preflight.json:
      phase: P0
      purpose: 前置门机判
    cmd.json:
      phase: P0
      purpose: 适配器命令与 rc
    selfcheck.json:
      phase: P2
      purpose: 器械自检
    result.json:
      phase: P2
      purpose: 四值 verdict + 断言明细
    red_first.json:
      phase: P2
      purpose: 红先证两跑
    progress.txt:
      phase: P1
      purpose: 心跳
    stdout.log:
      phase: P1
      purpose: stdout
    stderr.log:
      phase: P1
      purpose: stderr
    scenes.json:
      phase: P1
      purpose: 屏幕快照索引
    resources.json:
      phase: P3
      purpose: RSS/avail
    orphans.json:
      phase: P3
      purpose: 孤儿清单
    phases.jsonl:
      phase: P3
      purpose: P0-P3 账本
    time_wall.json:
      phase: P3
      purpose: 代码级墙
```
