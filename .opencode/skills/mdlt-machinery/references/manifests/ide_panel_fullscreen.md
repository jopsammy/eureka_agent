# manifest · ide_panel_fullscreen v1.0.0

> recipe 契约版本须与 `references/recipes.yaml` 及本文件 `version` 逐字一致（1.0.0）。
> 场景：IDE 面板编辑器/终端全屏按钮（模块8 fs1）。全屏 = IDE 面板覆盖整个 Electron 内容区（应用内 overlay，非 OS 原生全屏）。
> 判据以 `.trae/specs/ide-panel-fullscreen/spec.md` §三/§四冻结基线为准；本文件只把判据映射到 P0–P3 与证据。
> 只读纪律：driver 只连 CDP、不 spawn 进程、不重启栈；退出时只关闭 CDP 连接。
> 资源门口径（AGENTS §4.16）：资源门 = **spawn 前基线**。叶 D 执行时应传 `--avail-baseline-mb <spawn 前 avail>`（如 7000）；
> 传入后 P0 resource 以基线 >=6144 判定（目标 8192 提示），运行期 avail 仅记 `avail_runtime_mb` informational——live dev 实例自身 ≈2.6GB 足迹属 DUT 场景负载，不判装置违规。未传则退回运行期 avail 口径（兼容独立使用）。

```yaml
manifest:
  recipe_id: "ide_panel_fullscreen"
  version: "1.0.0"
  applies_to: "在隔离 dev 实例（EUREKA_SPECTRUM_OFFSET=322，端口以 runtime/runtime_ports_dev-<offset>.json 为准）上，经真实 CDP 指针事件点击 IDE 面板编辑器/终端全屏按钮，验证面板覆盖整个 Electron 内容区、退出回侧栏、终端体/tabs/编辑器挂载保持、五轴互斥与脏组合零容忍"
  phases:
    P0:
      steps:
        - "实例身份/offset：显式 --offset 或 env EUREKA_SPECTRUM_OFFSET（缺省 322）；端口从 runtime/runtime_ports_dev-<offset>.json 的 ports.{vite,cdp,api} 解析，缺失回退 5173+N/9333+N/23333+N；不使用 9333 baseline"
        - "端口三源对账：runtime_ports 投影 == 渲染层 store.runtime.apiServerActualPort == 主进程 window.api.apiServer.getStatus().config.port == 实际 LISTEN owner（缺失源记 source_missing，不单独判失配；仅明确冲突 fail；api/vite/cdp 必要源 LISTEN owner 非空）"
        - "CDP target：GET http://127.0.0.1:<cdp>/json，存在 type=page 且 URL 含 vite 口的目标；连上后 Runtime.enable / Page.enable"
        - "agent API：GET /health == 200 且 GET /v1/agents == 200（带 x-api-key；key 只从渲染层 getStatus 或 userData api-server-config-cache.json 读取，不打印不落盘；401/403 -> BLOCKED(agent_api_unauthorized)，key 不可得 -> BLOCKED(agent_api_key_missing)；/api/health 404 不计失败）"
        - "eureka 状态：window.store.getState().settings.madokaEnabled == true（若为 false 经真实 UI 点击 [data-madoka-switch] 后回读，超时 -> BLOCKED(eureka_off)）"
        - "路由：location.hash 含 /agents（不在则置 hash 导航并等待；仍不在 -> BLOCKED(route_agents)）"
        - "provider/model：/v1/agents 的 eureka agent 存在且 model 非空且含 deepseek（真实 provider 固定 deepseek-flash）；否则 BLOCKED(agent_unbound/provider_absent)"
        - "输入口：可见 textarea>0 且 send button enabled>0 且无 error toast；否则 BLOCKED(ui_not_ready)"
        - "资源门（§4.16=spawn 前基线）：传 --avail-baseline-mb 时以 baseline>=6144MB（目标 8192 提示）判定，运行期 avail 记 avail_runtime_mb informational（DUT 自身足迹不算装置违规）；未传基线则退回运行期 avail>=6144MB；probe 进程 RSS<1024MB；否则 BLOCKED(resource)"
        - "任一项不成立 -> preflight.json.verdict=BLOCKED(reason)，不注入、不进 P1"
      evidence: ["preflight.json", "cmd.json", "resources.json"]
      pass_criteria:
        - "preflight.json.verdict == PASS"
        - "preflight.json.checks 中 target_identity / port_reconcile / agent_api / route_agents / provider_model_input / resource 六项 ok 全为 true"
        - "preflight.json.checks.resource.ok 以 avail_basis 判定：传 --avail-baseline-mb 时 avail_basis==spawn_baseline 且 avail_baseline_mb>=6144；未传时 avail_basis==runtime_avail 且 avail_runtime_mb>=6144（DUT 足迹不计违规）"
        - "preflight.json.ports.cdp == 实际连接口 且 port_reconcile.actual_listen_owners 非空"
      failure_classification:
        - "instance/offset/端口不满足 -> BLOCKED(port_mismatch|target_unidentified)"
        - "CDP 连不上 / 读不到页面 -> UNDECIDABLE(device_cdp_unreachable)"
        - "agent API / eureka / route / provider / input / resource 不满足 -> BLOCKED(对应 reason)"
        - "超资源门 / 超时 -> BLOCKED(resource) 或 UNDECIDABLE(device_timeout)"
    P1:
      steps:
        - "导航 #/agents 并等待 eureka 会话壳（textarea 或 [data-testid=ide-panel-toggle] 挂载）"
        - "确保活动 eureka 会话：若 [data-testid=ide-panel-toggle] 不存在，best-effort 经真实指针点击「添加会话」按钮；仍不存在 -> BLOCKED(ui_dock_absent)"
        - "打开 IDE 面板：经真实指针点击 [data-testid=ide-panel-toggle]，等待 [data-testid=ide-panel] 可见；记录 baseline（data-fullscreen / rect / terminal tabCount / 宽度）"
        - "编辑器全屏：真实指针点击 [data-testid=ide-panel-editor-fullscreen]；动作后立即读回 DOM/computed/rect"
        - "退出编辑器全屏：再次真实指针点击同按钮；等待回侧栏宽度"
        - "终端全屏：真实指针点击 [data-testid=ide-panel-terminal-fullscreen]；动作后立即读回"
        - "退出终端全屏：再次点击同按钮；等待回侧栏宽度"
        - "每个真实点击落 trusted 证据（元素捕获监听记录 isTrusted 事件，count>=1）与 screenshot"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "screenshots/", "detail.json"]
      pass_criteria:
        - "每个被测量的点击 trusted_n >= 1 且 hit 命中目标元素（elementFromPoint 落在目标或其后代）"
        - "IDE 面板已打开（[data-testid=ide-panel] present 且 visible）"
        - "所需锚点存在：ide-panel、ide-panel-editor-fullscreen、ide-panel-terminal-fullscreen、ide-panel-toggle"
        - "无 step_timeout（每个 readback 在窗口内出现预期变化）"
        - "screenshots/ 至少含 editor_fullscreen.png 与 terminal_fullscreen.png 且非空"
      failure_classification:
        - "锚点缺失（按钮/testid 不存在）-> 该环 FAIL(required_anchor_missing)"
        - "真实点击后无预期 DOM 变化 -> FAIL(no_state_change)，带环名与实测值"
        - "trusted 事件为 0 / 观测未发生 -> UNDECIDABLE(observation_not_occurred)"
        - "dock 无法出现 -> BLOCKED(ui_dock_absent)"
    P2:
      steps:
        - "器械自检：trusted 点击计数 / DOM 锚点命中 / rect 读回非空有限 / screenshot 已写；任一不成立 -> UNDECIDABLE"
        - "环 editor_fullscreen：data-fullscreen==editor、BodySplit data-editor-fullscreen==true、computed position=fixed、z-index>=1000、rect 覆盖 window（±2 CSS px，记录 deviceScaleFactor）、按钮 title/aria 切退出文案"
        - "环 editor_exit：data-fullscreen 回 none、BodySplit 两全屏轴 false、rect 回侧栏宽度（< viewport 宽）"
        - "环 terminal_fullscreen：data-fullscreen==terminal、data-terminal-fullscreen==true、rect 覆盖窗口、终端体可见且 height>0（若无终端 tab 则先 best-effort 建一个，仍无则此子项 UNDECIDABLE）、tab 数 == baseline tab 数、编辑器仍在 DOM 且隐藏（data-hidden=true 或不可见）"
        - "环 terminal_exit：同 editor_exit 口径回侧栏"
        - "环 mutual_exclusion：editor 全屏时 terminalFullscreen/terminalMaximized/diffMaximized 均 false 且 editorMaximized true；terminal 全屏时 editorFullscreen/editorMaximized/diffMaximized 均 false 且 terminalMaximized true"
        - "环 dirty_combo：editor 全屏中点 editor maximize -> data-fullscreen 必须清为 none（不得 fullscreen=true 且 maximized=false）；maximize 后点 fullscreen -> fullscreen 生效且互斥"
        - "红先证两跑：干净（非全屏）状态下用同一全屏判据断言，期望抛 AssertionError（RED）；正常操作下同一判据通过（GREEN）；落 red_first.json"
        - "四值归并：BLOCKED=前置不满足；UNDECIDABLE=自检不成立/观测未发生/终端 tab 缺失致子项不可判；PASS=所有环全 true；FAIL=自检成立且某环判据不满足"
      evidence: ["result.json", "case_result.json", "selfcheck.json", "red_first.json", "detail.json"]
      pass_criteria:
        - "selfcheck.json.ok == true 且 observation_occurred == true"
        - "result.json.status ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "verdict==PASS 时 rings 全 true：editor_fullscreen / editor_exit / terminal_fullscreen / terminal_exit / mutual_exclusion / dirty_combo"
        - "verdict==PASS 时 editor_fullscreen.rect_covers == true 且 computed position==fixed 且 z_index>=1000"
        - "verdict==PASS 时 terminal_fullscreen.body_height>0 且 tab_count_preserved==true 且 editor_hidden_in_dom==true"
        - "red_first.json red_ok == true（每条 RED error_type==AssertionError）且 green_ok == true"
      failure_classification:
        - "自检不成立 / 观测未发生 -> UNDECIDABLE(observation_not_occurred)"
        - "某环判据不满足 -> FAIL(<ring>: 实测值)"
        - "终端无 tab 致 body 高度不可判 -> UNDECIDABLE(terminal_tabs_absent)（不写产品红绿）"
        - "红对照未重现（不点击却通过）-> UNDECIDABLE(red_not_reproduced)：判据可能恒真/器械失效"
        - "适配器 rc 与四值冲突 -> 以 result.json 为准并并列记录（B-106）"
    P3:
      steps:
        - "代码级墙：result.json.wall 记录 step_s<=30 / case_s<=120 / stall_s==30 / actual_elapsed / overrun；适配器另写 time_wall.json"
        - "证据目录 run-scoped 唯一（evidence/ide_panel_fullscreen/mdlt/runs/<UTC>/<case>/）；同 run 不覆盖（适配器 evidence_dir_not_unique 拒绝）"
        - "本 driver 连接式（connect-only）：不 spawn 进程、不重启栈、不杀进程；仅 finally 关闭 CDP 连接；无自管 PID 树"
        - "共享核 23336 / 共享桥 8770 / dev-default 不触碰；连接只连本实例 cdp 口"
        - "残差/未做项写入 detail.json / README，不以空值或 PASS 掩盖"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json step_timeout_s <= 30 且 case_timeout_s <= 120 且 stall_s == 30"
        - "time_wall.json wall_violation == false（或审批参数齐备）"
        - "证据目录 result.json 唯一（同 run 未被覆盖）"
        - "orphans.json.orphans == []（driver 不 spawn，仅可能残留 CDP 连接，非进程）"
        - "phases.jsonl 含 P0/P1/P2/P3 且时间单调"
      failure_classification:
        - "超墙未获批 -> P0 事故：停手、落 partial、上报（不改写 FAIL）"
        - "证据缺失（无 time_wall.json / red_first.json / result.json）-> 不得 PASS"
        - "清理后本实例仍有自管孤儿 -> 器械未收口 -> UNDECIDABLE"
  evidence:
    preflight.json: {phase: "P0", purpose: "前置门六项机判（target_identity/port_reconcile/agent_api/route_agents/provider_model_input/resource）与 verdict"}
    cmd.json: {phase: "P0", purpose: "适配器实际命令与 rc（不作四值）"}
    result.json: {phase: "P2", purpose: "适配器聚合四值（status/reason/adapter_status/case_verdict/verdict_conflict/evidence/phases）"}
    case_result.json: {phase: "P2", purpose: "driver 写出的四值 case_verdict（供适配器读回合并）；含 mode 与 rings 摘要"}
    detail.json: {phase: "P2", purpose: "逐环判据实测值、trusted 点击证据、rect/computed、baseline、red/green 明细"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（trusted 点击 / DOM 锚点命中 / rect 读回 / screenshot / 观测动作发生性）"}
    red_first.json: {phase: "P2", purpose: "红先证 RED（期望 AssertionError）/ GREEN（通过）两跑记录"}
    phases.jsonl: {phase: "P3", purpose: "P0-P3 阶段账本（适配器 append/写）"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值与超墙登记（适配器写）"}
    progress.txt: {phase: "P1", purpose: "心跳与逐动作进度（适配器采集；driver 每 3s 写心跳防 STALL）"}
    stdout.log: {phase: "P1", purpose: "脚本标准输出（适配器采集）"}
    stderr.log: {phase: "P1", purpose: "脚本错误输出（适配器采集）"}
    resources.json: {phase: "P3", purpose: "RSS / avail 读数序列（适配器写）"}
    orphans.json: {phase: "P3", purpose: "清理后孤儿清单（适配器写；driver connect-only 无 spawn）"}
    "screenshots/": {phase: "P1", purpose: "关键状态截图（baseline/editor_fullscreen/terminal_fullscreen/exit）"}
```
