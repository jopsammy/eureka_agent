# manifest · f45_tui_agent_cmd v1.0.0（DRAFT · 结构已登记，判据待执行）

> 状态：P14 基座草案。结构可解析；未执行 ⇒ `UNDECIDABLE`（未跑 ≠ PASS/FAIL）。
> 复用：`test_reports/f42/mdlt/harness/{pty_driver.py,runner.py}`（ConPTY 真控制台）。

```yaml
manifest:
  recipe_id: "f45_tui_agent_cmd"
  version: "1.0.0"
  applies_to: "验证 TUI /agent 命令族（info/list/set/off）+ 输入栏右侧 badge + 发送 body 携带 agent + 回合进行中命令冻结（V3）；ConPTY 真机每 case 功能+显示+反馈三断言"
  phases:
    P0:
      steps:
        - "桥/核可达：桥 /healthz 200 + 核 /health 200；provider/model 绑定（B-103）"
        - "被测 TUI exe 存在（模块16 release）且版本可执行；pywinpty 可用（ConPTY）"
        - "以 winpty.PTY(cols,rows,backend=ConPTY) 起真控制台；首帧 prewarm 至非空（避免空帧误判）"
        - "最小 workspace fixture（run-scoped）与 EUREKA_SURFACE_LISTEN_FILE / REJECT_FILE 注入"
        - "资源门：free_mb>=6144 且 probe_rss_mb<1024"
      evidence: ["preflight.json", "tui_agent.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\""
        - "ConPTY spawn_ok==true 且首帧非空"
        - "resource：free_mb >= 6144 且 probe_rss_mb < 1024"
    P1:
      steps:
        - "输入 /agent info 与 /agent list；读回屏锚点与后端口证据"
        - "输入 /agent set <id>；读回右侧 badge 文本 == id"
        - "输入提示词并发送；读回桥/核侧 session.agent == id"
        - "输入 /agent off；读回 badge 消失且 session.agent 回 eureka"
        - "回合进行中输入 /agent set/off；读回冻结提示且不切换（V3）"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "每命令后屏锚点/后端口证据至少一类读回成功"
        - "无固定长等待；等待均有 deadline"
        - "step_timeout 计数 == 0"
    P2:
      steps:
        - "器械自检：PTY.pid 与 owner 一致 + exit code 可取 + 屏/文件锚点命中（>=1 类）"
        - "每 case 功能+显示+反馈三断言；发送 body 以桥/核侧为准"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过，落 red_first.json"
      evidence: ["result.json", "selfcheck.json", "red_first.json", "tui_agent.json"]
      pass_criteria:
        - "selfcheck.json.ok == true 且动作发生性 >= 1 类为 true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "/agent list 含可运行 agent；set 后 badge==id；发送 body.agent==id；off 后回 eureka"
        - "回合中命令冻结生效（返回理由且未切换）"
        - "red_first.json：RED>=1（AssertionError）且 GREEN>=1 且全 ok"
    P3:
      steps:
        - "证据 run-scoped 唯一；写代码级墙实际值"
        - "按本 PTY PID 精确关闭（ctrl_c -> terminate_pid），不按名/端口（B-87）"
        - "落 orphans.json / resources.json；确认无残留子进程"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s<=30 且 case_s<=120 且 whole_s<=300 且 stall_s==30"
        - "orphans.json.orphans == [] 且 PTY pid 已终止"
  evidence:
    preflight.json: {phase: "P0", purpose: "前置门与 ConPTY 可用性"}
    tui_agent.json: {phase: "P1/P2", purpose: "命令/屏锚点/后端口/发送体证据"}
    result.json: {phase: "P2", purpose: "四值 verdict/checks"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（PTY pid/exit/锚点）"}
    red_first.json: {phase: "P2", purpose: "红先证两跑"}
    phases.jsonl: {phase: "P3", purpose: "P0–P3 账本"}
    progress.txt: {phase: "P1", purpose: "心跳"}
    stdout.log: {phase: "P1", purpose: "stdout"}
    stderr.log: {phase: "P1", purpose: "stderr"}
    time_wall.json: {phase: "P3", purpose: "代码级墙"}
    orphans.json: {phase: "P3", purpose: "孤儿清单"}
    resources.json: {phase: "P3", purpose: "RSS/avail"}
```
