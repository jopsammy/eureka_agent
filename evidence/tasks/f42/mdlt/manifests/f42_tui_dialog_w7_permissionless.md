# manifest · f42_tui_dialog_w7_permissionless v1.0.0（W7 7E-2 · question 真链路 / permission 反证 / models·agents 试用期静态）

> 结构登记（2026-11-27，f42 支线 7E-2 叶）。复用已注册 recipe_id `f42_tui_dialog`（v1.0.0，`recipes.yaml` 未改动），以独立 manifest 承载 7E-2 重构子集（precedent = W7 IME 拆分）。
> 判据面 = headless ConPTY + VT 网格断言（功能/显示/反馈）+ 本地有界 mock bridge（127.0.0.1:8774，非 8770）的回执契约。
> 人类裁决（2026-11-27）：permission/授权语义在产品中不存在（已切除）；question_card 走 `POST /api/u6/signal → SSE u6_signal.v2.published → TUI 治理问询 → POST /api/governance/submission/{sid}/reply` 真链路；models/agents = 静态表 + 「试用期静态」标注。
> 诚实边界：question 链路以 mock bridge 证明「卡片出现 + 选项键 + 回执落到正确 endpoint/key/decision」；不证明真实核/真实 provider 的 U6 投递（另有 7D-3 单测 + 活测覆盖），不在本 manifest 声称为产品全链绿。
>
> **取代关系（2026-11-27 f42 7H-2，append-only 注释）**：`recipes/dialog_w7_question_chain.yaml`（3 案 `w7.question_card_allow_receipt` / `_deny_receipt` / `_dismiss_no_receipt`，mock 8774 注入）已删除；其覆盖并入**真链路** `recipes/dialog_w8_question_governance.yaml`（`w8.question_governance_allow` / `_deny` / `_dismiss`，real bridge 127.0.0.1:8770 → `/api/governance/submit`）。本 manifest 的 8774 段只保留 `w7.permission_legacy_*` 反证与 `w7.models/agents_trial_static_*`；w8 案走各自 recipe 的 real bridge。**冻结注册表 `recipes.yaml` 未改动**（仍为 `f42_tui_dialog` v1.0.0）。

```yaml
manifest:
  recipe_id: f42_tui_dialog
  version: 1.0.0
  applies_to: 'W7 7E-2 + W8 dialog subset · permission counter-proof (no UI/block/receipt) + models+agents trial-static catalogue + governance question_card REAL chain in W8 · cases: w7.permission_legacy_frame_no_ui, w7.permission_legacy_no_receipt, w7.models_trial_static_remember, w7.agents_trial_static_remember, w8.question_governance_allow, w8.question_governance_deny, w8.question_governance_dismiss · SUPERSEDED (2026-11-27 f42 7H-2): w7.question_card_allow_receipt/_deny_receipt/_dismiss_no_receipt (dialog_w7_question_chain.yaml, mock 8774) removed; coverage merged into real-path dialog_w8_question_governance.yaml; frozen recipes.yaml NOT modified'
  phases:
    P0:
      steps:
      - 实例归属：记录本次 TUI 的 ConPTY pid 与 --bridge URL；question/permission 用例连本地有界 mock bridge（127.0.0.1:8774，路径前缀区分场景）；models/agents 用例 dead bridge(127.0.0.1:1)
      - 端口三源对账：8774 必须由本叶 mock 独占（启动前探测空闲；占用 -> BLOCKED(port_8774_busy)）；不得连接 8770 baseline
      - agent API：不要求真实核；mock 仅提供 /healthz、/api/session、/api/event、/api/governance/submission/{sid}/reply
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
      - 经 harness/runner.py 逐 case 执行 steps（wait/send_text/send_key/observe）
      - question 用例：mock 在 SSE 连接后投递严格按 u6_human_signal_gateway.py:104-140 + u0_governance_consumer.py:1466-1479 的 u6_signal.v2.published question_card（source=governance_submission）
      - permission 用例：mock 投递 legacy permission.asked / permission.v2.asked 帧；随后键入普通字符验证输入未被拦截
      - models/agents 用例：桥 dead；/models、/agents 打开静态目录并按 Enter 记忆选择
      - 每动作后立即读回 VT 网格；无预期变化即早停
      - 'cases: w7.permission_legacy_frame_no_ui, w7.permission_legacy_no_receipt, w7.models_trial_static_remember, w7.agents_trial_static_remember, w8.question_governance_allow, w8.question_governance_deny, w8.question_governance_dismiss'
      - '7H-2 取代：w7.question_card_*（dialog_w7_question_chain.yaml, mock 8774）已删除，question_card 覆盖并入 dialog_w8_question_governance.yaml（real bridge 127.0.0.1:8770）'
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
      - 器械自检：VT 网格锚点命中>0 且 PTY bytes_read>0；panic/stderr 错误面为 0
      - 逐 case 逐断言判定；四值顺序：P0 不满足->BLOCKED；自检不成立->UNDECIDABLE；全满足->PASS；自检成立且某环不满足->FAIL
      - 回执契约（driver 侧判定）：allow 用例必须恰有 1 条 POST /api/governance/submission/sub_7e2_allow/reply {decision:allow, question_id:q_7e2_allow}；deny 同理；dismiss/permission 用例必须 0 条；不符 -> 该 case FAIL(receipt_contract_failed)
      - 红先证两跑：RED 期望断言失败（question 错误标题 / permission 反事实「有卡」/ models 错误文案）+ GREEN 正向通过
      evidence:
      - result.json
      - selfcheck.json
      - red_first.json
      - receipts.json
      - phases.jsonl
      pass_criteria:
      - selfcheck.json.ok == true
      - result.json.verdict ∈ {PASS,FAIL,BLOCKED,UNDECIDABLE}
      - 'receipts.json: allow/deny 命中正确 path+decision+question_id；dismiss/permission 0 回执'
      - 'red_first.json: RED>=1 且 GREEN 全 ok'
    P3:
      steps:
      - 确认 run-scoped 证据目录唯一：test_reports/f42/mdlt/runs/<run_id>/dialog/<case_id>/
      - 写代码级墙实际值（单案<=120s / 整轮<=300s / 单步<=30s / stall=30s）
      - 精确清理：仅按本次 ConPTY pid 与本次 mock 监听 socket；不按名、不碰共享核桥/他人实例/人类 Cherry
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
    receipts.json:
      phase: P2
      purpose: mock bridge 回执记录与契约判定（path/decision/question_id）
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
