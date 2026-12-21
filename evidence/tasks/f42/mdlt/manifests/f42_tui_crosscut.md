# manifest · f42_tui_crosscut v1.0.0（W6 横切：resize / CJK / 断线 / 多开 / 性能 / 降级 / 鼠标 / 挂起 / 剩余 P0 SV-050）

> 结构登记（2026-11-27，W6 横切波次中层）。判据面 = headless ConPTY + VT 网格断言（功能/显示/反馈）。
> 诚实边界：NO_COLOR / 挂起恢复 / 外部编辑器 / 鼠标文本选择 未实现 → 用例只断言「不崩且可继续」，能力缺口在 FINAL_REPORT 显式登记；Phase2 数据依赖仍按 BLOCKED，不伪绿。

```yaml
manifest:
  recipe_id: f42_tui_crosscut
  version: 1.0.0
  applies_to: 'f42 TUI 横切（resize / CJK / 断线 / 多开 / 性能 / 降级 / 鼠标 / 挂起 / SV-050）· cases: cc.resize_startup, cc.resize_streaming, cc.resize_modal, cc.resize_scroll_cjk, cc.cjk_mixed_input, cc.cjk_wrap_align, cc.disconnect_visible, cc.disconnect_actionable, cc.multi_isolation, cc.long_output_follow, cc.stream_frame_motion, cc.rapid_input, cc.narrow_40, cc.no_color, cc.mouse_wheel, cc.mouse_click, cc.suspend_ctrl_z, cc.external_editor, cc.line_scroll_keys'
  phases:
    P0:
      steps:
      - 实例归属：记录本实例 TUI 的 ConPTY pid + --bridge URL；纯 UI 用 dead bridge(127.0.0.1:1) 隔离全局 SSE；真实帧用 replay(127.0.0.1:0)
      - 多开用例：两个独立 ConPTY + 两个独立 replay 源；不共享端口/终端；只按各自 pid 收尸
      - 端口三源对账：无 dev 栈、无固定端口（全部临时端口/回环）；不得连 baseline 端口
      - 输入口：必须为真实控制台；本 recipe 由 harness 在脚本内部起 headless ConPTY（winpty），纯管道 stdin 不可用
      - 资源门：free_mb>=6144 且 probe_rss_mb<1024；单案<=120s；任一不过 -> BLOCKED，不注入
      evidence:
      - preflight.json
      - cmd.json
      - progress.txt
      - phases.jsonl
      pass_criteria:
      - preflight.json.verdict == PASS 且六项 checks 全 true
      - 'input_surface: conpty（否则 BLOCKED(input_not_console)）'
      - 'resource: free_mb>=6144 且 probe_rss_mb<1024'
    P1:
      steps:
      - 由 harness/runner.py 逐 case 执行 steps（spawn/spawn_second/resize/observe/send_mouse/send_raw…）
      - 纯 UI 用例 bridge=dead；真实帧用例 replay=scenarios/cc_*.json；多开用例 replay+replay2
      - 每动作后立即读回 VT 网格（文本/坐标/SGR）；无预期变化即早停
      - 滚轮注入 SGR ESC[<64;x;yM；键盘 PageUp/End/Ctrl-J；逐行滚动用 raw ESC+0x19 / ESC+0x05（Ctrl+Alt+Y/E）
      - 'cases: cc.*（见 applies_to）'
      evidence:
      - progress.txt
      - stdout.log
      - stderr.log
      - scenes.json
      - phases.jsonl
      pass_criteria:
      - 每 case 至少 1 个功能性断言 + 1 个显示/反馈断言
      - step_timeout 计数 == 0（或记 UNDECIDABLE，不得 PASS）
    P2:
      steps:
      - 器械自检：VT 网格锚点命中>0 且 PTY bytes_read>0
      - 逐 case 逐断言判定；四值顺序：P0 不满足->BLOCKED；自检不成立->UNDECIDABLE；全满足->PASS；自检成立且某环不满足->FAIL
      - 未实现能力（NO_COLOR/挂起/外部编辑器/鼠标选择）只断言「不崩且可继续」，能力缺口显式登记，不判假通过
      - 红先证两跑：RED 期望 AssertionError + GREEN 通过
      evidence:
      - result.json
      - selfcheck.json
      - red_first.json
      - phases.jsonl
      pass_criteria:
      - selfcheck.json.ok == true
      - result.json.verdict ∈ {PASS,FAIL,BLOCKED,UNDECIDABLE}
      - BLOCKED(Phase2) 项 verdict==BLOCKED 且不得为 PASS
      - 'red_first.json: RED>=1 且 GREEN ok'
    P3:
      steps:
      - 确认 run-scoped 证据目录唯一：test_reports/f42/mdlt/runs/<run_id>/<case_id>/
      - 写代码级墙实际值（单案<=120s / 整轮<=300s / 单步<=30s / stall=30s）
      - 精确清理：仅按本实例 ConPTY pid（多开 = 两个自有 pid）；不按名、不碰共享核桥/他人实例/人类 Cherry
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
  evidence:
    preflight.json:
      phase: P0
      purpose: 前置门机判（实例/端口/输入口/资源门）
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
