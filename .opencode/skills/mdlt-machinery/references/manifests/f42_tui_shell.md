# manifest · f42_tui_shell v1.0.0（shell / 路由 / 命令面板 / leader / help / 启动与退出 / 错误 toast）

> 结构登记 + 基线执行（2026-11-26，W0 验证基建中层）。语义条目：SH-001/002/007/010/020/024/026/027/028/036/049/056。
> 判据面 = headless ConPTY + VT 网格断言（功能/显示/反馈三面）；真实 provider 用例固定 deepseek-flash。
> 诚实边界：Phase2 依赖（permission/question）在当前后端无生产者，按 BLOCKED(Phase2) 断言，未伪绿。

```yaml
manifest:
  recipe_id: f42_tui_shell
  version: 1.0.0
  applies_to: 'f42 TUI 语义 · shell / 路由 / 命令面板 / leader / help / 启动与退出 / 错误 toast · cases: sh.home_shell, sh.startup_loading,
    sh.help_dialog, sh.new_returns_home, sh.command_palette, sh.leader_sequence, sh.slash_completion, sh.esc_safe, sh.exit_ctrlq,
    sh.error_toast'
  phases:
    P0:
      steps:
      - 实例归属：记录本次 TUI 的 ConPTY pid 与 --bridge URL；纯 UI 用 dead bridge(127.0.0.1:1) 隔离全局 SSE 回放，真实帧用 8770
      - 端口三源对账：投影 api/kernel/bridge ↔ LISTEN owner ↔ runtime_ports；不得连 baseline 端口
      - agent API：核 /health 200 + 经桥可达；bridge /healthz 200（真实帧用例要求 ● 连接）
      - eureka 状态：eureka agent 存在且 model=deepseek-flash（真实 provider 用例）
      - 输入口：必须为真实控制台；本 recipe 由 harness 在脚本内部起 headless ConPTY（winpty），纯管道 stdin 不可用
      - 承载说明：ConPTY 驱动在 runner 脚本内部完成，test_entry_adapter 以 --script 承载（时间墙/资源门/证据结构由适配器负责）；直跑脚本不作正式证据
      - 资源门：free_mb>=6144 且 probe_rss_mb<1024；单案<=120s；任一不过 -> BLOCKED，不注入
      evidence:
      - preflight.json
      - cmd.json
      - progress.txt
      - phases.jsonl
      pass_criteria:
      - preflight.json.verdict == PASS 且六项 checks 全 true
      - 'input_surface: conpty（否则 BLOCKED(input_not_console)）'
      - 'provider_model（真实用例）: model==''deepseek-flash'''
      - 'resource: free_mb>=6144 且 probe_rss_mb<1024'
    P1:
      steps:
      - 经 harness/runner.py 逐 case 执行 steps（spawn/resize/wait/send_text/send_key/send_mouse/observe）
      - 纯 UI 用例 bridge=dead；真实帧用例 bridge=real 并驱动一次短 provider 回合
      - 每动作后立即读回 VT 网格（文本/坐标/SGR）；10s 无变化记 step_timeout 早停
      - 滚轮注入 SGR：ESC[<64;x;yM(上)/65(下)；键盘：PageUp/End/Ctrl-J/Ctrl-X/Ctrl-P/Ctrl-B
      - 'cases: sh.home_shell, sh.startup_loading, sh.help_dialog, sh.new_returns_home, sh.command_palette, sh.leader_sequence,
        sh.slash_completion, sh.esc_safe, sh.exit_ctrlq, sh.error_toast'
      evidence:
      - progress.txt
      - stdout.log
      - stderr.log
      - scenes.json
      - phases.jsonl
      pass_criteria:
      - 每 case 至少 1 个显示断言 + 1 个功能/反馈断言
      - step_timeout 计数 == 0（或记 UNDECIDABLE，不判 PASS）
      - scenes.json 覆盖每次 observe 的屏幕快照
    P2:
      steps:
      - 器械自检：VT 网格锚点命中>0 且 PTY bytes_read>0
      - 逐 case 逐断言判定；四值顺序：P0 不满足->BLOCKED；自检不成立->UNDECIDABLE；全满足->PASS；自检成立且某环不满足->FAIL
      - Phase2 依赖项（permission/question 生产 501）以 expected.status=BLOCKED(Phase2)+blocked_if 断言，禁止当 PASS
      - 红先证两跑：RED 期望 AssertionError + GREEN 通过，落 red_first.json
      evidence:
      - result.json
      - selfcheck.json
      - red_first.json
      - phases.jsonl
      pass_criteria:
      - selfcheck.json.ok == true
      - result.json.verdict ∈ {PASS,FAIL,BLOCKED,UNDECIDABLE}
      - BLOCKED(Phase2) 项 verdict==BLOCKED 且不得为 PASS
      - 'red_first.json: RED>=1 且 GREEN 全 ok'
    P3:
      steps:
      - 确认 run-scoped 证据目录唯一：evidence/f42/mdlt/runs/<run_id>/<case_id>/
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
      purpose: 前置门机判（实例/端口/agent/provider/输入口/资源）
    cmd.json:
      phase: P0
      purpose: 适配器命令与 rc
    selfcheck.json:
      phase: P2
      purpose: 器械自检（VT 网格锚点/PTY 输出）
    result.json:
      phase: P2
      purpose: 逐案四值 verdict + 断言明细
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
      purpose: 每次 observe 的屏幕快照索引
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
