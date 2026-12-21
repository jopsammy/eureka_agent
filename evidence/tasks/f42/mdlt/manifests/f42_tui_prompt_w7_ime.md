# manifest · f42_tui_prompt_w7_ime v1.0.0（W7 · PR-052 IME 拆分：C1 机测可判 + C2 组合态 UNDECIDABLE(platform)）

> 结构登记（2026-11-27，f42 支线 7C-3 叶）。复用已注册 recipe_id `f42_tui_prompt`（v1.0.0，recipes.yaml 已登记，未改动注册表），仅以独立 manifest 承载 W7 IME 子集。
> 判据面 = headless ConPTY + VT 网格断言（功能/显示/反馈）。
> 诚实边界：C1 = 已提交多字节/宽字符上屏文本（落盘结果），机测可判；C2 = 实时 IME 组合态（预编辑/候选窗），ConPTY 不投递组合事件 → `UNDECIDABLE(platform)`，交人类真终端试用；不得把 C2 写成红/绿。

```yaml
manifest:
  recipe_id: f42_tui_prompt
  version: 1.0.0
  applies_to: 'W7 IME split (PR-052) · C1 machine-judgeable committed multibyte text; C2 composition state = UNDECIDABLE(platform) · cases: ime.c1_cjk_typed, ime.c1_multibyte_mixed, ime.c1_cjk_not_command, ime.c1_cjk_cursor_edit, ime.c1_cjk_backspace_buffer, ime.c1_emoji_wide_render, ime.c2_composition_platform'
  phases:
    P0:
      steps:
      - 实例归属：记录本次 TUI 的 ConPTY pid 与 --bridge URL；纯 UI 用例用 dead bridge(127.0.0.1:1) 隔离全局 SSE；宽字符渲染用例用 replay(127.0.0.1:0)
      - 端口三源对账：无 dev 栈、无固定端口（全部临时端口/回环）；不得连 baseline 端口
      - 输入口：必须为真实控制台；本 recipe 由 harness 在脚本内部起 headless ConPTY（winpty），纯管道 stdin 不可用
      - 承载：ConPTY 驱动在 runner 脚本内部完成，test_entry_adapter 以 --script 承载（时间墙/资源门/证据结构由适配器负责）
      - 资源门：free_mb>=6144 且 probe_rss_mb<1024；单案<=120s；任一不过 -> BLOCKED，不注入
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
      - 经 harness/runner.py 逐 case 执行 steps（send_text CJK/emoji、send_key Left/Backspace、wait、observe）
      - C1 纯 UI 用例 bridge=dead；C1 emoji 宽字渲染用例 replay=scenarios/cc_emoji.json；C2 bridge=dead
      - 每动作后立即读回 VT 网格（文本/坐标）；无预期变化即早停
      - 'cases: ime.c1_cjk_typed, ime.c1_multibyte_mixed, ime.c1_cjk_not_command, ime.c1_cjk_cursor_edit, ime.c1_cjk_backspace_buffer, ime.c1_emoji_wide_render, ime.c2_composition_platform'
      evidence:
      - progress.txt
      - stdout.log
      - stderr.log
      - scenes.json
      - phases.jsonl
      pass_criteria:
      - 每 case 至少 1 个功能断言 + 1 个显示/反馈断言
      - step_timeout 计数 == 0（或记 UNDECIDABLE，不得 PASS）
    P2:
      steps:
      - 器械自检：VT 网格锚点命中>0 且 PTY bytes_read>0
      - 逐 case 逐断言判定；四值顺序：P0 不满足->BLOCKED；自检不成立->UNDECIDABLE；全满足->PASS；自检成立且某环不满足->FAIL
      - C2 组合态：expected.status=UNDECIDABLE(platform)+undecidable_if 命中 -> UNDECIDABLE，禁止当 PASS/FAIL
      - 红先证两跑：RED 期望断言失败（反事实文本）+ GREEN 正向通过
      evidence:
      - result.json
      - selfcheck.json
      - red_first.json
      - phases.jsonl
      pass_criteria:
      - selfcheck.json.ok == true
      - result.json.verdict ∈ {PASS,FAIL,BLOCKED,UNDECIDABLE}
      - C2 verdict==UNDECIDABLE 且 reason 含 'ConPTY has no IME composition'
      - 'red_first.json: RED>=1 且 GREEN 全 ok'
    P3:
      steps:
      - 确认 run-scoped 证据目录唯一：test_reports/f42/mdlt/runs/<run_id>/<case_id>/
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
      purpose: 红先证两跑（反事实 RED + 正向 GREEN）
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
